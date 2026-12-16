#!/usr/bin/env python3
"""
ops_posture_detect.py

Detects the System / Storage / Network "ops posture" items and appends them to
/athinio/system/system_storage_network_ops.xml.  Keep it in the same folder as
mitre_detect.py (it reuses that file's log parsing and XML helpers).

Every finding gets exactly two tags, same as mitre_attacks.xml:
    <IOC>             what was seen
    <SourceDetected>  where + when,  e.g. "Linux:host01 | 2026-12-16 10:22:01"

<SystemStorageNetworkOps updated="...">
  <Level name="System Level">
    <Attack name="Privilege Escalation Events (sudo/su)" tactic="Privilege Escalation">
      <IOC>user=bob sudo-to-root command=/bin/bash</IOC>
      <SourceDetected>Linux:host01 | 2026-12-16 10:22:01</SourceDetected>
    </Attack>
  </Level>
  <Level name="Storage Level"> ... </Level>
  <Level name="Network Level"> ... </Level>
</SystemStorageNetworkOps>

Attack names match the titles in your $opsPosture array exactly, so the UI can
look them up by title.  Linux checks run on the host; Oracle (RMAN backup + TDE)
runs when ORACLE_USER / ORACLE_PASSWORD / ORACLE_DSN are set.

Examples:
    sudo python3 ops_posture_detect.py --learn          # one-off: remember today's peers as "known"
    sudo python3 ops_posture_detect.py --trusted 10.0.0.0/8 \
        --backup-dir /backup/oracle --nas-path /mnt/nas --agent-service rclient
"""
import argparse
import hashlib
import ipaddress
import json
import math
import os
import platform
import re
import socket
import sys
import subprocess
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta
import time
import xml.etree.ElementTree as ET

try:
    import mitre_detect
    from mitre_detect import (DATE_FMT, LOG_TS, RE_AUD, RE_FAIL, RE_OK, host_label, indent,
                              is_trusted, one_line, parse_log_ts, set_trusted)
except ImportError:
    sys.exit("mitre_detect.py must be in the same folder as ops_posture_detect.py")

XML_PATH = "/athinio/system/system_storage_network_ops.xml"
MAX_PER_LEVEL = 2000
DEFAULT_DATA_PATHS = ["/var/lib/mysql", "/opt/oracle/oradata", "/rationalVault", "/athinio"]

# key -> (level, title exactly as in $opsPosture, tactic)
ITEMS = {
    "priv":      ("System Level",  "Privilege Escalation Events (sudo/su)", "Privilege Escalation"),
    "mfa":       ("System Level",  "MFA Enforcement (PAM/sshd)",            "Credential Access"),
    "tamper":    ("System Level",  "Agent & auditd Tamper Detection",       "Defense Evasion"),
    "backup":    ("Storage Level", "Backup Job & Restore Test Status",      "Impact"),
    "encrypt":   ("Storage Level", "Encryption at Rest (TDE/NAS)",          "Compliance"),
    "nas":       ("Storage Level", "NAS File Activity & Entropy Anomalies", "Impact"),
    "unknownip": ("Network Level", "Unknown IP Connections",                "Suspicious IP"),
    "sshfail":   ("Network Level", "Failed SSH Login Attempts",             "Brute Force"),
    "sshlat":    ("Network Level", "SSH Between Servers",                   "Lateral Movement"),
    "outbound":  ("Network Level", "Large Outbound Data Transfer",          "Data Theft"),
}
LEVELS = ["System Level", "Storage Level", "Network Level"]

SERVER_NETS = []
RANSOM_EXT = {".locked", ".lock", ".encrypted", ".enc", ".crypt", ".crypted", ".crypto", ".lockbit",
              ".ryk", ".conti", ".akira", ".blackcat", ".ransom", ".wncry", ".cerber", ".locky",
              ".basta", ".royal", ".zepto"}
COMPRESSED_EXT = {".zip", ".gz", ".bz2", ".xz", ".zst", ".7z", ".rar", ".tgz", ".jpg", ".jpeg", ".png",
                  ".gif", ".webp", ".mp3", ".mp4", ".mkv", ".avi", ".mov", ".pdf", ".docx", ".xlsx",
                  ".pptx", ".jar", ".war", ".rpm", ".deb", ".iso"}
RE_NOTE = re.compile(r"(decrypt|ransom|recover[_ -]?(your[_ -]?)?files|restore[_ -]?(your[_ -]?)?files)"
                     r"[^/]*\.(txt|html?|hta)$", re.I)


# --------------------------------------------------------------------------- helpers
def run(cmd, timeout=30):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def F(item, ioc, source, when, key=None):
    """key=None -> one-off event (de-duplicated by IOC+time).
    key=<str>  -> ongoing condition, re-reported at most once per --repeat-hours."""
    return {"item": item, "ioc": ioc, "source": source, "when": when, "key": key}


RE_TS = re.compile("^" + LOG_TS)


def read_auth(since):
    p = next((x for x in ("/var/log/secure", "/var/log/auth.log") if os.path.exists(x)), None)
    if not p:
        raise RuntimeError("no /var/log/secure or /var/log/auth.log")
    out = []
    with open(p, errors="replace") as fh:
        for line in fh:
            m = RE_TS.match(line)
            if not m:
                continue
            try:
                t = parse_log_ts(m["ts"])
            except ValueError:
                continue
            if t >= since:
                out.append((t, line))
    return out


def read_audit(since):
    p = "/var/log/audit/audit.log"
    if not os.path.exists(p):
        return []
    se, out = since.timestamp(), []
    with open(p, errors="replace") as fh:
        for line in fh:
            m = RE_AUD.search(line)
            if m and int(m["ts"]) >= se:
                out.append((datetime.fromtimestamp(int(m["ts"])), m["id"], line))
    return out


def split_hp(s):
    host, _, port = s.rpartition(":")
    host = host.strip("[]").split("%")[0]
    try:
        return host, int(port)
    except ValueError:
        return host, 0


def read_conns():
    """Established TCP connections via ss (-p needs root for process names)."""
    conns, cur = [], None
    for line in run(["ss", "-H", "-tinp", "state", "established"]).splitlines():
        if not line.strip():
            continue
        if not line[0].isspace():
            parts = line.split()
            if parts and parts[0].isalpha():          # some iproute2 versions print the state column
                parts = parts[1:]
            if len(parts) < 4:
                cur = None
                continue
            lip, lport = split_hp(parts[2])
            rip, rport = split_hp(parts[3])
            pm = re.search(r'\("([^"]+)",pid=(\d+)', line)
            cur = {"lip": lip, "lport": lport, "rip": rip, "rport": rport, "sent": 0,
                   "proc": "%s(%s)" % (pm[1], pm[2]) if pm else "unknown"}
            conns.append(cur)
        elif cur is not None:
            m = re.search(r"bytes_sent:(\d+)", line)
            if m:
                cur["sent"] = int(m[1])
    return conns


def read_listening():
    ports = set()
    for line in run(["ss", "-H", "-tln"]).splitlines():
        parts = line.split()
        if len(parts) >= 4:
            ports.add(split_hp(parts[-2])[1])
    return ports


def is_server_ip(ip):
    try:
        a = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return False
    if a.is_loopback:
        return False
    return any(a in n for n in SERVER_NETS) if SERVER_NETS else a.is_private


def svc_state(name):
    s = run(["systemctl", "is-active", name]).strip()
    return s or None


# --------------------------------------------------------------------------- System level
RE_SUDO = re.compile(r"\ssudo(?:\[\d+\])?:\s+(?P<u>\S+)\s+:\s+(?P<rest>.*)")
RE_SHELL = re.compile(r"COMMAND=(?:\S*/)?(?:bash|sh|zsh|ksh|csh|tcsh|dash|su|visudo|usermod|useradd|gpasswd|passwd)\b"
                      r"|/etc/sudoers|chmod\s+(?:[ugoa]*\+s|[0-7]?[4-7][0-7]{3})")
RE_SU_OK = re.compile(r"\ssu(?:-l)?(?:\[\d+\])?: pam_unix\(su(?:-l)?:session\): session opened for user "
                      r"(?P<to>[^\s(]+)(?:\(uid=\d+\))? by (?P<by>[^\s(]*)\(uid=\d+\)")
RE_SU_FAIL1 = re.compile(r"FAILED SU \(to (?P<to>\S+)\) (?P<by>\S+)")
RE_SU_FAIL2 = re.compile(r"\ssu(?:-l)?(?:\[\d+\])?: pam_unix\(su(?:-l)?:auth\): authentication failure;"
                         r".*?logname=(?P<by>\S*).*?\suser=(?P<to>\S+)")
RE_GRP1 = re.compile(r"(?:usermod|useradd)(?:\[\d+\])?: add '(?P<u>[^']+)' to (?:shadow )?group "
                     r"'(?P<g>wheel|sudo|admin|root)'")
RE_GRP2 = re.compile(r"gpasswd(?:\[\d+\])?: user (?P<u>\S+) added by (?P<by>\S+) to group "
                     r"(?P<g>wheel|sudo|admin|root)")


def check_priv(ctx):
    item, out = "priv", []
    for t, line in ctx.auth:
        m = RE_SUDO.search(line)
        if m:
            u, rest = m["u"], m["rest"]
            cmd = re.search(r"COMMAND=(.*)$", rest)
            cmd = one_line(cmd[1]) if cmd else "-"
            if "NOT in sudoers" in rest:
                out.append(F(item, "user=%s sudo denied (not in sudoers) command=%s" % (u, cmd), ctx.source, t))
            elif "incorrect password attempt" in rest:
                out.append(F(item, "user=%s sudo failed password attempts command=%s" % (u, cmd), ctx.source, t))
            else:
                tgt = re.search(r"USER=(\S+)", rest)
                if tgt and tgt[1] == "root" and (ctx.args.all_sudo or RE_SHELL.search(rest)):
                    out.append(F(item, "user=%s sudo-to-root command=%s" % (u, cmd), ctx.source, t))
            continue
        m = RE_SU_OK.search(line)
        if m and m["to"] == "root":
            out.append(F(item, "user=%s su to root" % m["by"], ctx.source, t))
            continue
        m = RE_SU_FAIL1.search(line) or RE_SU_FAIL2.search(line)
        if m and m["to"] == "root":
            out.append(F(item, "user=%s failed su to root" % m["by"], ctx.source, t))
            continue
        m = RE_GRP1.search(line)
        if m:
            out.append(F(item, "user=%s added to group %s" % (m["u"], m["g"]), ctx.source, t))
            continue
        m = RE_GRP2.search(line)
        if m:
            out.append(F(item, "user=%s added to group %s by %s" % (m["u"], m["g"], m["by"]), ctx.source, t))

    # sudoers edits: auditctl -w /etc/sudoers -p wa -k sudoers_change ; auditctl -w /etc/sudoers.d -p wa
    recs = defaultdict(lambda: {"t": None, "paths": set(), "exe": "?", "auid": "?"})
    for t, i, line in ctx.audit:
        r = recs[i]
        r["t"] = t
        if line.startswith("type=PATH"):
            n = re.search(r' name="([^"]+)"', line)
            if n:
                r["paths"].add(n.group(1))
        elif line.startswith("type=SYSCALL"):
            e, a = re.search(r' exe="([^"]+)"', line), re.search(r" auid=(\S+)", line)
            r["exe"], r["auid"] = (e.group(1) if e else "?"), (a.group(1) if a else "?")
    for r in recs.values():
        if r["exe"] == "/usr/bin/sudo":
            continue
        for p in r["paths"]:
            if re.match(r"^/etc/sudoers(\.d/.*)?$", p):
                out.append(F(item, "sudoers touched file=%s exe=%s auid=%s" % (p, r["exe"], r["auid"]),
                             ctx.source, r["t"]))
    return out


RE_MFA_PAM = re.compile(r"pam_(google_authenticator|duo|oath|radius_auth|yubico|u2f|otpw|securid)")


def check_mfa(ctx):
    item = "mfa"
    out = run(["/usr/sbin/sshd", "-T"]) or run(["sshd", "-T"])
    if not out:
        raise RuntimeError("could not run 'sshd -T' (needs root)")
    cfg = {}
    for line in out.splitlines():
        k, _, v = line.partition(" ")
        cfg[k] = v.strip()
    methods = cfg.get("authenticationmethods", "any")
    alts = methods.split()
    pam_mfa = False
    try:
        with open("/etc/pam.d/sshd") as fh:
            pam_mfa = any(RE_MFA_PAM.search(l) for l in fh if not l.lstrip().startswith("#"))
    except OSError:
        pass
    multi = methods != "any" and all("," in a for a in alts)
    enforced = multi and (pam_mfa or all("publickey" in a for a in alts))
    if enforced:
        return []
    kbd = cfg.get("kbdinteractiveauthentication", cfg.get("challengeresponseauthentication", "?"))
    ioc = ("MFA not enforced: authenticationmethods=%s passwordauthentication=%s kbdinteractive=%s "
           "usepam=%s pam_mfa_module=%s") % (methods, cfg.get("passwordauthentication", "?"), kbd,
                                            cfg.get("usepam", "?"), "yes" if pam_mfa else "none")
    return [F(item, ioc, ctx.source, ctx.now, key="mfa")]


RE_AUD_FIELDS = re.compile(r'\b(type|op|auid|unit|comm|exe|audit_enabled|res)=("[^"]*"|\S+)')


def check_tamper(ctx):
    item, out = "tamper", []
    for t, _i, line in ctx.audit:
        hit = ((line.startswith("type=CONFIG_CHANGE") and ("op=remove_rule" in line or "audit_enabled=0" in line))
               or line.startswith("type=DAEMON_END")
               or (line.startswith("type=SERVICE_STOP") and "unit=auditd" in line))
        if hit:
            # note: 'augenrules --load' also logs remove_rule, so expect one entry per rule reload
            fields = " ".join("%s=%s" % (k, v.strip('"')) for k, v in RE_AUD_FIELDS.findall(line))
            out.append(F(item, "auditd event: " + fields, ctx.source, t))

    st = svc_state("auditd")
    if st is not None and st != "active":
        out.append(F(item, "auditd service is %s" % st, ctx.source, ctx.now, key="auditd-svc"))
    s = run(["auditctl", "-s"])
    m = re.search(r"enabled\s+(\d)", s)
    if m and m[1] == "0":
        out.append(F(item, "audit system is disabled (auditctl -s: enabled 0)", ctx.source, ctx.now, key="audit-off"))
    elif run(["auditctl", "-l"]).strip().lower().startswith("no rules"):
        out.append(F(item, "auditd is running with no rules loaded", ctx.source, ctx.now, key="audit-norules"))

    for svc in ctx.args.agent_service or []:
        st = svc_state(svc)
        if st is not None and st != "active":
            out.append(F(item, "agent service %s is %s" % (svc, st), ctx.source, ctx.now, key="svc:" + svc))

    hashes = ctx.state.setdefault("agent_hashes", {})
    for p in ctx.args.agent_file or []:
        try:
            with open(p, "rb") as fh:
                h = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            out.append(F(item, "agent file missing: %s" % p, ctx.source, ctx.now, key="missing:" + p))
            continue
        old = hashes.get(p)
        hashes[p] = h
        if old and old != h:
            out.append(F(item, "agent file modified: %s sha256 %s -> %s" % (p, old[:12], h[:12]), ctx.source, ctx.now))
    return out


# --------------------------------------------------------------------------- Storage level
def newest_file(d, cap=200000):
    best, n = (0, None), 0
    for root, _dirs, files in os.walk(d):
        for f in files:
            n += 1
            if n > cap:
                return best
            try:
                mt = os.stat(os.path.join(root, f)).st_mtime
            except OSError:
                continue
            if mt > best[0]:
                best = (mt, os.path.join(root, f))
    return best


RE_BAK_ERR = re.compile(r"\b(ERROR|FAILED|FATAL)\b|ORA-\d+|RMAN-\d+|No space left", re.I)


def check_backup(ctx):
    item, out, a = "backup", [], ctx.args
    max_age = timedelta(hours=a.backup_max_hours)
    for d in a.backup_dir or []:
        if not os.path.isdir(d):
            out.append(F(item, "backup directory missing: %s" % d, ctx.source, ctx.now, key="bdir:" + d))
            continue
        mt, path = newest_file(d)
        if not path:
            out.append(F(item, "no backup files found in %s" % d, ctx.source, ctx.now, key="bempty:" + d))
        else:
            age = ctx.now - datetime.fromtimestamp(mt)
            if age > max_age:
                out.append(F(item, "latest backup in %s is %.0f h old (%s)" % (d, age.total_seconds() / 3600,
                                                                               os.path.basename(path)),
                             ctx.source, ctx.now, key="bstale:" + d))
    for lg in a.backup_log or []:
        try:
            mt = datetime.fromtimestamp(os.stat(lg).st_mtime)
            with open(lg, errors="replace") as fh:
                tail = fh.readlines()[-200:]
        except OSError:
            continue
        errs = [l for l in tail if RE_BAK_ERR.search(l)]
        if errs and ctx.now - mt <= max_age:
            out.append(F(item, "backup log %s reports errors: %s" % (lg, one_line(errs[-1], 160)),
                         ctx.source, mt, key="blog:" + lg))
    # restore test: touch this file after every successful restore test (e.g. at the end of your DR test script)
    rt = a.restore_test_file
    if rt:
        if not os.path.exists(rt):
            out.append(F(item, "no restore test recorded (%s missing)" % rt, ctx.source, ctx.now, key="rtest-none"))
        else:
            age = ctx.now - datetime.fromtimestamp(os.stat(rt).st_mtime)
            if age > timedelta(days=a.restore_test_days):
                out.append(F(item, "restore test overdue: last run %d days ago" % age.days,
                             ctx.source, ctx.now, key="rtest-old"))
    return out


def check_encrypt(ctx):
    """Local volumes: is the device under the data path on LUKS (dm-crypt)?  NAS at-rest encryption is set on
    the appliance and cannot be verified from this host.  Oracle TDE is checked in check_oracle."""
    item, out = "encrypt", []
    for p in ctx.args.data_path or DEFAULT_DATA_PATHS:
        if not os.path.exists(p):
            continue
        src = run(["findmnt", "-n", "-o", "SOURCE", "--target", p]).strip()
        if not src.startswith("/dev/"):
            continue
        types = run(["lsblk", "-s", "-n", "-o", "TYPE", src]).split()
        if types and "crypt" not in types:
            out.append(F(item, "path=%s device=%s is not on an encrypted (LUKS) volume" % (p, src),
                         ctx.source, ctx.now, key="enc:" + p))
    return out


def entropy(path, n=65536):
    with open(path, "rb") as fh:
        data = fh.read(n)
    if len(data) < 4096:
        return None
    ln = len(data)
    return -sum(c / ln * math.log2(c / ln) for c in Counter(data).values())


def scan_recent(path, since_ts, budget_s=120, max_entries=500000):
    out, n, t0, stack = [], 0, time.time(), [path]
    while stack:
        try:
            it = os.scandir(stack.pop())
        except OSError:
            continue
        with it:
            for e in it:
                n += 1
                if n > max_entries or time.time() - t0 > budget_s:
                    return out
                try:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        st = e.stat(follow_symlinks=False)
                        if st.st_mtime >= since_ts:
                            out.append((e.path, st.st_mtime, st.st_size))
                except OSError:
                    pass
    return out


def check_nas(ctx):
    item, out, a = "nas", [], ctx.args
    for p in a.nas_path or []:
        if not os.path.isdir(p):
            continue
        files = scan_recent(p, ctx.since.timestamp())
        if len(files) >= a.nas_mass_files:
            out.append(F(item, "%d files modified in the last %d min under %s (threshold %d)"
                         % (len(files), a.minutes, p, a.nas_mass_files), ctx.source, ctx.now, key="mass:" + p))
        bad = [f for f in files if os.path.splitext(f[0])[1].lower() in RANSOM_EXT]
        if bad:
            ex = ", ".join(os.path.basename(f[0]) for f in bad[:3])
            out.append(F(item, "%d files with ransomware-style extension under %s (e.g. %s)" % (len(bad), p, ex),
                         ctx.source, datetime.fromtimestamp(max(f[1] for f in bad)), key="ext:" + p))
        notes = [f for f in files if RE_NOTE.search(os.path.basename(f[0]))]
        if notes:
            out.append(F(item, "possible ransom note: %s" % notes[0][0], ctx.source,
                         datetime.fromtimestamp(notes[0][1]), key="note:" + p))
        cand = sorted((f for f in files if f[2] >= 4096 and os.path.splitext(f[0])[1].lower() not in COMPRESSED_EXT),
                      key=lambda f: -f[1])[:200]
        ents = []
        for f in cand:
            try:
                e = entropy(f[0])
            except OSError:
                continue
            if e is not None:
                ents.append(e)
        high = sum(1 for e in ents if e >= a.nas_entropy)
        if len(ents) >= 20 and high / len(ents) >= 0.5:
            out.append(F(item, "%d of %d recently modified files have entropy >= %.1f under %s (possible bulk encryption)"
                         % (high, len(ents), a.nas_entropy, p), ctx.source, ctx.now, key="ent:" + p))
    return out


# --------------------------------------------------------------------------- Network level
def check_unknownip(ctx):
    item, out = "unknownip", []
    for c in ctx.conns:
        ip = c["rip"]
        if is_trusted(ip):
            continue
        if c["lport"] in ctx.listening:
            d, port = "inbound", c["lport"]
        else:
            d, port = "outbound", c["rport"]
        out.append(F(item, "remote=%s direction=%s %s_port=%d process=%s"
                     % (ip, d, "local" if d == "inbound" else "remote", port, c["proc"]),
                     ctx.source, ctx.now, key="%s:%s:%d" % (ip, d, port)))
    return out


def check_sshfail(ctx):
    a, by_ip, out = ctx.args, defaultdict(deque), []
    window = timedelta(minutes=a.brute_window)
    for t, line in ctx.auth:
        m = RE_FAIL.search(line)
        if not m:
            continue
        dq = by_ip[m["ip"]]
        dq.append((t, m["u"]))
        while dq and t - dq[0][0] > window:
            dq.popleft()
        if len(dq) >= a.brute_threshold:
            users = ",".join(sorted({u for _, u in dq})[:5])
            out.append(F("sshfail", "ip=%s failed_logins>=%d in %d min users=%s"
                         % (m["ip"], a.brute_threshold, a.brute_window, users), ctx.source, dq[0][0]))
            dq.clear()
    return out


def check_sshlat(ctx):
    item, out = "sshlat", []
    for t, line in ctx.auth:                                   # another server logged in to this one
        m = RE_OK.search(line)
        if m and is_server_ip(m["ip"]):
            out.append(F(item, "inbound ssh from server %s user=%s method=%s" % (m["ip"], m["u"], m["m"]),
                         ctx.source, t))
    for c in ctx.conns:                                        # this server is logged in to another one
        if c["rport"] == ctx.args.ssh_port and c["lport"] not in ctx.listening:
            out.append(F(item, "outbound ssh to %s:%d process=%s" % (c["rip"], c["rport"], c["proc"]),
                         ctx.source, ctx.now, key="out:%s:%s" % (c["rip"], c["proc"])))
    return out


def tx_bytes():
    total = 0
    try:
        with open("/proc/net/dev") as fh:
            for line in fh.readlines()[2:]:
                name, _, rest = line.partition(":")
                if name.strip() != "lo":
                    total += int(rest.split()[8])
    except (OSError, ValueError, IndexError):
        return None
    return total


def check_outbound(ctx):
    a, item, out = ctx.args, "outbound", []
    thr = a.out_conn_mb * 1048576
    for c in ctx.conns:
        if c["sent"] >= thr and not is_trusted(c["rip"]):
            out.append(F(item, "remote=%s:%d sent=%d MB process=%s" % (c["rip"], c["rport"], c["sent"] // 1048576, c["proc"]),
                         ctx.source, ctx.now, key="conn:%s:%d:%s" % (c["rip"], c["rport"], c["proc"])))
    tx = tx_bytes()
    prev = ctx.state.get("net_tx")
    if tx is not None:
        ctx.state["net_tx"] = {"tx": tx, "t": time.time()}
        if prev and tx >= prev["tx"]:
            mb, mins = (tx - prev["tx"]) / 1048576, max((time.time() - prev["t"]) / 60, 0.1)
            if mb >= a.out_iface_mb:
                out.append(F(item, "host sent %.0f MB in %.0f min (%.0f MB/min) across all interfaces" % (mb, mins, mb / mins),
                             ctx.source, ctx.now))
    return out


# --------------------------------------------------------------------------- Oracle (RMAN backup + TDE)
def check_oracle(ctx):
    try:
        import oracledb as drv
    except ImportError:
        import cx_Oracle as drv
    cn = drv.connect(user=os.environ["ORACLE_USER"], password=os.environ["ORACLE_PASSWORD"],
                     dsn=os.environ["ORACLE_DSN"])
    cur = cn.cursor()
    cur.execute("SELECT SYS_CONTEXT('USERENV','DB_NAME') FROM dual")
    src, out = "Oracle:%s" % cur.fetchone()[0], []
    max_age = timedelta(hours=ctx.args.backup_max_hours)

    # RMAN history lives in the control file - run as a user who can see V$RMAN_BACKUP_JOB_DETAILS
    cur.execute("SELECT start_time, status, input_type FROM v$rman_backup_job_details "
                "WHERE start_time >= SYSDATE - 7 ORDER BY start_time")
    last_ok = None
    for st, status, typ in cur.fetchall():
        if status in ("FAILED", "COMPLETED WITH ERRORS"):
            out.append(F("backup", "RMAN %s job status=%s" % (typ, status), src, st))
        if status.startswith("COMPLETED"):
            last_ok = st
    if last_ok is None or datetime.now() - last_ok > max_age:
        out.append(F("backup", "no successful RMAN backup in the last %d h" % ctx.args.backup_max_hours,
                     src, ctx.now, key="rman-stale"))

    cur.execute("SELECT status, wallet_type FROM v$encryption_wallet")
    for status, wtype in cur.fetchall():
        if status != "OPEN":
            out.append(F("encrypt", "TDE wallet status=%s type=%s" % (status, wtype), src, ctx.now, key="tde-wallet"))
    cur.execute("SELECT tablespace_name FROM dba_tablespaces WHERE encrypted = 'NO' AND contents = 'PERMANENT' "
                "AND tablespace_name NOT IN ('SYSTEM','SYSAUX')")
    names = [r[0] for r in cur.fetchall()]
    if names:
        out.append(F("encrypt", "%d unencrypted tablespace(s): %s" % (len(names), ", ".join(names[:10])),
                     src, ctx.now, key="tde-ts"))
    cn.close()
    return out


CHECKS = {"priv": check_priv, "mfa": check_mfa, "tamper": check_tamper, "backup": check_backup,
          "encrypt": check_encrypt, "nas": check_nas, "unknownip": check_unknownip, "sshfail": check_sshfail,
          "sshlat": check_sshlat, "outbound": check_outbound, "oracle": check_oracle}
NEEDS_AUTH = {"priv", "sshfail", "sshlat"}
NEEDS_AUDIT = {"priv", "tamper"}
NEEDS_CONNS = {"unknownip", "sshlat", "outbound"}


# --------------------------------------------------------------------------- XML + state
def update_xml(path, findings):
    existed = os.path.exists(path) and os.path.getsize(path) > 0
    if existed:
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as ex:
            sys.exit("ERROR: %s is not valid XML (%s) - not touching it" % (path, ex))
    else:
        root = ET.Element("SystemStorageNetworkOps")
    levels = {}
    for name in LEVELS:
        el = next((x for x in root.findall("Level") if x.get("name") == name), None)
        levels[name] = el if el is not None else ET.SubElement(root, "Level", name=name)
    seen = {(a.get("name"), a.findtext("IOC"), a.findtext("SourceDetected"))
            for l in root.findall("Level") for a in l.findall("Attack")}
    added = 0
    for f in sorted(findings, key=lambda x: x["when"]):
        level, title, tactic = ITEMS[f["item"]]
        src = "%s | %s" % (f["source"], f["when"].strftime(DATE_FMT))
        k = (title, f["ioc"], src)
        if k in seen:
            continue
        seen.add(k)
        a = ET.SubElement(levels[level], "Attack", name=title, tactic=tactic)
        ET.SubElement(a, "IOC").text = f["ioc"]
        ET.SubElement(a, "SourceDetected").text = src
        added += 1
    if not added and existed:
        return 0
    for l in levels.values():
        for old in list(l)[:max(len(l) - MAX_PER_LEVEL, 0)]:
            l.remove(old)
    root.set("updated", datetime.now().strftime(DATE_FMT))
    indent(root)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    ET.ElementTree(root).write(tmp, encoding="utf-8", xml_declaration=True)
    os.replace(tmp, path)
    return added


def load_state(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def gate(findings, state, now, hours):
    """Ongoing conditions (key set) are re-reported at most once per `hours`."""
    rep, out = state.setdefault("repeat", {}), []
    for f in findings:
        if f["key"] is None:
            out.append(f)
            continue
        k = "%s|%s|%s" % (f["item"], f["source"], f["key"])
        last = rep.get(k)
        if last and now - datetime.strptime(last, DATE_FMT) < timedelta(hours=hours):
            continue
        rep[k] = now.strftime(DATE_FMT)
        out.append(f)
    for k in [k for k, v in rep.items() if now - datetime.strptime(v, DATE_FMT) > timedelta(days=7)]:
        del rep[k]
    return out


class Ctx(object):
    pass


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--minutes", type=int, default=60, help="look-back window for log based checks")
    ap.add_argument("--source-name", default="",
                    help='label for this machine in <SourceDetected>, e.g. "Linux" or "Prod App ({ip})"; '
                         'default is "Linux:<hostname>"')
    ap.add_argument("--only", default="auto", help="auto | comma list of: " + ",".join(CHECKS))
    ap.add_argument("--repeat-hours", type=int, default=24, help="re-report an ongoing condition after N hours")
    ap.add_argument("--trusted", default="", help="comma-separated trusted IPs/CIDRs (peers you recognise)")
    ap.add_argument("--known-file", default=None, help="file of known peer IPs/CIDRs, one per line "
                                                        "(default: known_network_ips.txt next to the XML)")
    ap.add_argument("--learn", action="store_true", help="add all current connection peers to the known file and exit")
    ap.add_argument("--all-sudo", action="store_true", help="report every sudo-to-root, not only shells/admin commands")
    ap.add_argument("--agent-service", action="append", help="agent systemd unit to watch (repeatable)")
    ap.add_argument("--agent-file", action="append", help="agent binary/script to hash-check (repeatable)")
    ap.add_argument("--backup-dir", action="append", help="backup directory to check for fresh files (repeatable)")
    ap.add_argument("--backup-log", action="append", help="backup log to scan for errors (repeatable)")
    ap.add_argument("--backup-max-hours", type=int, default=26)
    ap.add_argument("--restore-test-file", default="/athinio/system/last_restore_test",
                    help="touch this after each successful restore test ('' to disable)")
    ap.add_argument("--restore-test-days", type=int, default=30)
    ap.add_argument("--data-path", action="append", help="data path to check for disk encryption (repeatable)")
    ap.add_argument("--nas-path", action="append", help="NAS/share path to watch (repeatable)")
    ap.add_argument("--nas-mass-files", type=int, default=200)
    ap.add_argument("--nas-entropy", type=float, default=7.5)
    ap.add_argument("--ssh-port", type=int, default=22)
    ap.add_argument("--server-nets", default="", help="CIDRs of your servers (default: any private IP)")
    ap.add_argument("--brute-threshold", type=int, default=5)
    ap.add_argument("--brute-window", type=int, default=10, help="minutes")
    ap.add_argument("--out-conn-mb", type=int, default=100, help="one connection sent >= N MB")
    ap.add_argument("--out-iface-mb", type=int, default=500, help="host sent >= N MB since the last run")
    args = ap.parse_args()
    mitre_detect.SOURCE_NAME = args.source_name

    known = args.known_file or os.path.join(os.path.dirname(os.path.abspath(args.xml)), "known_network_ips.txt")
    set_trusted(args.trusted.split(","))
    set_trusted([socket.gethostname()])
    SERVER_NETS.extend(ipaddress.ip_network(x.strip(), strict=False) for x in args.server_nets.split(",") if x.strip())
    if os.path.exists(known):
        with open(known) as fh:
            set_trusted([l.split("#")[0].strip() for l in fh])

    if args.learn:
        ips = sorted({c["rip"] for c in read_conns() if not is_trusted(c["rip"])})
        with open(known, "a") as fh:
            fh.write("".join(ip + "\n" for ip in ips))
        print("%d peer IPs added to %s" % (len(ips), known))
        return

    if args.only == "auto":
        targets = [k for k in CHECKS if k != "oracle"] if platform.system() == "Linux" else []
        if os.environ.get("ORACLE_DSN"):
            targets.append("oracle")
    else:
        targets = [x.strip() for x in args.only.split(",") if x.strip()]
    if not targets:
        sys.exit("nothing to check (the Linux checks need a Linux host; Oracle needs ORACLE_* env vars)")

    ctx = Ctx()
    ctx.args, ctx.now = args, datetime.now()
    ctx.since = ctx.now - timedelta(minutes=args.minutes)
    ctx.source = host_label("Linux:" + socket.gethostname())
    state_path = args.xml + ".state.json"
    ctx.state = load_state(state_path)
    ctx.auth, ctx.audit, ctx.conns, ctx.listening = [], [], [], set()

    for need, names, reader in ((NEEDS_AUTH, "auth", read_auth), (NEEDS_AUDIT, "audit", read_audit)):
        if need & set(targets):
            try:
                setattr(ctx, names, reader(ctx.since))
            except Exception as ex:
                print("[%s log] unavailable: %s" % (names, ex), file=sys.stderr)
    if NEEDS_CONNS & set(targets):
        ctx.conns, ctx.listening = read_conns(), read_listening()
        if not ctx.conns:
            print("[network] no connections read (is 'ss' installed? run as root for process names)", file=sys.stderr)

    findings = []
    for name in targets:
        if name not in CHECKS:
            print("unknown check:", name, file=sys.stderr)
            continue
        try:
            res = CHECKS[name](ctx)
        except Exception as ex:                      # one broken check must not stop the rest
            print("[%s] skipped: %s" % (name, ex), file=sys.stderr)
            continue
        findings += res
        print("[%s] %d finding(s)" % (name, len(res)))

    findings = gate(findings, ctx.state, ctx.now, args.repeat_hours)
    added = update_xml(args.xml, findings)
    with open(state_path, "w") as fh:
        json.dump(ctx.state, fh)
    print("%d new entries written to %s" % (added, args.xml))


if __name__ == "__main__":
    main()
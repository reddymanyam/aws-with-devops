#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mitre_collector.py - detects 4 MITRE ATT&CK tactics and writes mitre_attack.xml

Tactics covered : Initial Access, Persistence, Privilege Escalation, Credential Access
Platforms       : Linux, Windows, Microsoft SQL Server, Oracle Database
Output          : mitre_attack.xml (merged and de-duplicated on every run)

Usage
    python3 mitre_collector.py --config mitre_collector.json            # loop mode
    python3 mitre_collector.py --config mitre_collector.json --once     # single pass (cron / Task Scheduler)
    python3 mitre_collector.py --once --dry-run                         # print findings, write nothing

Dependencies : standard library only for Linux/Windows.
               pip install pyodbc      (MSSQL)      pip install oracledb   (Oracle)

Prerequisites the script cannot create for you (each one is a data source):
  Linux   readable /var/log/secure or /var/log/auth.log (run as root). Optional auditd rules for credential access:
            -w /etc/shadow  -p r -k rv_cred
            -w /etc/gshadow -p r -k rv_cred
            -w /root/.ssh   -p r -k rv_sshkey
  Windows run as Administrator. Enable auditing:
            auditpol /set /subcategory:"Logon" /success:enable /failure:enable
            auditpol /set /subcategory:"Special Logon" /success:enable
            auditpol /set /subcategory:"Security Group Management" /success:enable
            auditpol /set /subcategory:"User Account Management" /success:enable
            auditpol /set /subcategory:"Other Object Access Events" /success:enable   (scheduled tasks)
            auditpol /set /subcategory:"Kerberos Service Ticket Operations" /success:enable  (domain controllers)
          Sysmon is optional; with it, LSASS access (credential dumping) is detected.
  MSSQL   a read-only login with VIEW SERVER STATE, VIEW ANY DEFINITION and read on msdb.dbo.sysjobs*.
          Server property "Login auditing" = Both failed and successful logins.
  Oracle  12.2+ with unified auditing. A read-only user with SELECT on UNIFIED_AUDIT_TRAIL, DBA_USERS,
          DBA_OBJECTS, DBA_ROLE_PRIVS, DBA_SYS_PRIVS, V$PWFILE_USERS. Enable the policies:
            AUDIT POLICY ORA_LOGON_FAILURES;
            CREATE AUDIT POLICY rv_logon ACTIONS LOGON;  AUDIT POLICY rv_logon WHENEVER SUCCESSFUL;
            CREATE AUDIT POLICY rv_cred  ACTIONS SELECT ON sys.user$, SELECT ON sys.link$;  AUDIT POLICY rv_cred;
  DB credentials are read from environment variables, never from the config file.

Behaviour notes
  * "State" detections (new cron job, new sysadmin member, new SUID file ...) compare against a baseline.
    The first run only records the baseline and reports nothing. Later changes are reported once, then
    become the new baseline.
  * Event detections (logins, sudo, Windows event IDs) read only what is new since the last run.
"""
from __future__ import annotations

import argparse
import copy
import glob
import hashlib
import ipaddress
import json
import os
import platform
import re
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

HOST = socket.gethostname()

TACTICS = [  # (name, id) in attack-lifecycle order, same nine rows as the dashboard
    ("Initial Access", "TA0001"), ("Execution", "TA0002"), ("Persistence", "TA0003"),
    ("Privilege Escalation", "TA0004"), ("Defense Evasion", "TA0005"), ("Credential Access", "TA0006"),
    ("Lateral Movement", "TA0008"), ("Command and Control", "TA0011"), ("Exfiltration", "TA0010"),
]
MONITORED = {"Initial Access", "Persistence", "Privilege Escalation", "Credential Access"}
SEV_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}

DEFAULTS = {
    "xml_path": "mitre_attack.xml",
    "state_path": "mitre_state.json",
    "interval_seconds": 60,
    "first_run_lookback_minutes": 60,
    "retention_days": 30,
    "max_indicators_per_tactic": 500,
    "trusted_networks": ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8"],
    "brute_force_threshold": 10,
    "brute_force_window_minutes": 15,
    "linux": {
        "enabled": True,
        "auth_log": "",                       # auto: /var/log/secure or /var/log/auth.log
        "audit_log": "/var/log/audit/audit.log",
        "privileged_groups": ["root", "wheel", "sudo", "adm", "docker", "disk", "shadow"],
        "sudo_shell_allowed_users": ["root"],
        "cred_access_allowed_exes": ["sshd", "sudo", "su", "passwd", "chage", "chsh", "chfn", "unix_chkpwd",
                                     "useradd", "usermod", "userdel", "groupadd", "vipw", "login",
                                     "systemd-logind", "crond", "pwck", "grpck"],
        "suid_scan_interval_seconds": 3600,
        "suid_scan_paths": ["/usr", "/bin", "/sbin", "/opt", "/home", "/tmp", "/var", "/etc"],
    },
    "windows": {
        "enabled": True,
        "privileged_groups": ["Administrators", "Domain Admins", "Enterprise Admins", "Schema Admins",
                              "Backup Operators", "Account Operators", "Server Operators"],
        "expected_privileged_accounts": ["Administrator"],
        "lsass_allowed_sources": ["MsMpEng.exe", "csrss.exe", "wininit.exe", "services.exe", "lsm.exe",
                                  "svchost.exe", "vmtoolsd.exe", "taskmgr.exe"],
        "kerberoast_threshold": 5,
    },
    "mssql": {"enabled": False, "conn_env": "RV_MSSQL_CONN"},
    "oracle": {"enabled": False, "user_env": "RV_ORA_USER", "password_env": "RV_ORA_PW", "dsn_env": "RV_ORA_DSN"},
}


# ───────────────────────────── helpers ─────────────────────────────
def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def from_epoch(sec) -> datetime:
    return datetime.fromtimestamp(float(sec), timezone.utc).replace(tzinfo=None)


def epoch(dt: datetime) -> float:
    return dt.replace(tzinfo=timezone.utc).timestamp()


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


_XML_BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean(text, limit=500) -> str:
    return _XML_BAD.sub("", str(text))[:limit]


def make_nets(cfg):
    return [ipaddress.ip_network(n, strict=False) for n in cfg["trusted_networks"]]


def is_untrusted(ip, nets) -> bool:
    """True only for a real address outside the trusted networks (unknown/local values are not flagged)."""
    ip = (ip or "").strip().strip("[]")
    if ip in ("", "-", "::1", "<local machine>", "(local)", "local", "LOCAL", "localhost"):
        return False
    try:
        a = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return False
    if a.version == 6 and a.ipv4_mapped:
        a = a.ipv4_mapped
    if a.is_loopback:
        return False
    return not any(a.version == n.version and a in n for n in nets)


@dataclass
class Finding:
    tactic: str
    technique: str
    name: str
    severity: str
    platform: str
    source: str
    detail: str
    subject: str
    ts: datetime

    def key(self) -> str:
        raw = "|".join([HOST, self.platform, self.tactic, self.technique, self.name, self.subject])
        return hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()[:16]


class FailTracker:
    """Failed-login timestamps per source IP inside a sliding window (kept in state between runs)."""

    def __init__(self, state, window_s):
        self.d = state.setdefault("fails", {})
        self.window = window_s

    def add(self, ip, ts):
        lst = self.d.setdefault(ip, [])
        if ts not in lst:
            lst.append(ts)
        self.d[ip] = [t for t in lst if t >= ts - self.window]

    def count(self, ip):
        return len(self.d.get(ip, []))

    def prune(self):
        cutoff = time.time() - self.window
        for ip in list(self.d):
            self.d[ip] = [t for t in self.d[ip] if t >= cutoff]
            if not self.d[ip]:
                del self.d[ip]


def diff_baseline(state, key, current):
    """Return (new_items, first_run). Always stores `current` as the new baseline."""
    cur = set(current)
    base = state.setdefault("baseline", {})
    prev = base.get(key)
    base[key] = sorted(cur)
    if prev is None:
        return set(), True
    return cur - set(prev), False


class Base:
    platform = "generic"
    source = "collector"

    def __init__(self, cfg, state, nets, first_run):
        self.cfg, self.state, self.nets, self.first_run = cfg, state, nets, first_run
        self.thr = cfg["brute_force_threshold"]
        self.fails = FailTracker(state, cfg["brute_force_window_minutes"] * 60)
        self.out: list[Finding] = []
        self.fail_seen: dict[str, set] = {}

    def add(self, tactic, tech, name, sev, source, detail, subject="", ts=None):
        self.out.append(Finding(tactic, tech, name, sev, self.platform, source, clean(detail), clean(subject, 200),
                                ts or utcnow()))

    def login_success(self, ip, user, source, ts, how=""):
        n = self.fails.count(ip) if ip else 0
        if n >= self.thr:
            self.add("Initial Access", "T1110/T1078", "Successful login after repeated failures", "critical", source,
                     f"user={user} from {ip} succeeded after {n} failed attempts {how}", f"{ip}|{user}", ts)
        elif is_untrusted(ip, self.nets):
            sev = "critical" if user.lower() in ("root", "sa", "sys", "system", "administrator") else "high"
            self.add("Initial Access", "T1078", "Login from untrusted IP", sev, source,
                     f"user={user} from {ip} {how}", f"{ip}|{user}", ts)

    def login_failure(self, ip, user, ts):
        if ip:
            self.fails.add(ip, epoch(ts))
            self.fail_seen.setdefault(ip, set()).add(user)

    def flush_bruteforce(self, source):
        for ip, users in self.fail_seen.items():
            n = self.fails.count(ip)
            if n >= self.thr:
                kind = "Password spraying" if len(users) >= 5 else "Brute-force login attempts"
                self.add("Credential Access", "T1110", kind, "high", source,
                         f"{n} failed logins from {ip} in {self.cfg['brute_force_window_minutes']} min; "
                         f"accounts tried: {', '.join(sorted(users)[:8])}", ip)
        self.fails.prune()


# ───────────────────────────── Linux ─────────────────────────────
SYSLOG_TS = re.compile(r"^([A-Z][a-z]{2})\s+(\d{1,2})\s+(\d\d:\d\d:\d\d)")
ISO_TS = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?)")
RE_ACCEPT = re.compile(r"sshd\[\d+\]: Accepted (\w[\w-]*) for (\S+) from (\S+) port")
RE_FAIL = re.compile(r"sshd\[\d+\]: Failed (\w[\w-]*) for (?:invalid user )?(\S+) from (\S+) port")
RE_SUDO = re.compile(r"sudo:\s+(\S+) : (.*)")
RE_SU = re.compile(r"\bsu(?:\[\d+\])?: \(to (\S+)\) (\S+) on")
SHELLS = {"sh", "bash", "zsh", "ksh", "csh", "dash", "fish", "su"}
RISKY_CMDS = ("visudo", "usermod", "useradd", "chmod", "chown", "passwd", "vipw", "setcap")

PERSIST_DIRS = {
    "/etc/cron.d": ("T1053.003", "cron"), "/etc/cron.hourly": ("T1053.003", "cron"),
    "/etc/cron.daily": ("T1053.003", "cron"), "/etc/cron.weekly": ("T1053.003", "cron"),
    "/etc/cron.monthly": ("T1053.003", "cron"), "/var/spool/cron": ("T1053.003", "cron"),
    "/etc/systemd/system": ("T1543.002", "systemd unit"), "/etc/profile.d": ("T1546.004", "shell profile"),
}
PERSIST_FILES = {
    "/etc/crontab": ("T1053.003", "cron"), "/etc/rc.local": ("T1037.004", "rc.local"),
    "/etc/ld.so.preload": ("T1574.006", "ld.so.preload"),
}


def _line_ts(line, now=None):
    m = ISO_TS.match(line)
    if m:
        try:
            d = datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
            return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo else d
        except ValueError:
            pass
    m = SYSLOG_TS.match(line)
    if m:
        try:
            now = now or datetime.now()
            d = datetime.strptime(f"{now.year} {m.group(1)} {m.group(2)} {m.group(3)}", "%Y %b %d %H:%M:%S")
            if d > now + timedelta(days=1):
                d = d.replace(year=d.year - 1)
            return from_epoch(time.mktime(d.timetuple()))
        except ValueError:
            pass
    return utcnow()


class LinuxCollector(Base):
    platform = "linux"

    def __init__(self, *a):
        super().__init__(*a)
        self.c = self.cfg["linux"]

    def run(self, since):
        self.since = since
        self.auth_log()
        self.persistence()
        self.privilege_groups_and_users()
        self.suid_scan()
        self.audit_log()
        self.shadow_permissions()
        return self.out

    def read_new(self, path, key, first_bytes=2_000_000):
        try:
            st = os.stat(path)
        except OSError:
            return []
        offs = self.state.setdefault("offsets", {})
        pos = offs.get(key)
        if pos is None:
            off = max(0, st.st_size - first_bytes)
        elif pos.get("inode") != st.st_ino or st.st_size < pos.get("off", 0):
            off = 0                                  # rotated: read the new file from its start
        else:
            off = pos["off"]
        with open(path, "rb") as f:
            f.seek(off)
            data = f.read()
            end = f.tell()
        offs[key] = {"inode": st.st_ino, "off": end}
        return data.decode("utf-8", "replace").splitlines()

    # --- Initial Access, Privilege Escalation (sudo/su), Credential Access (brute force) ---
    def auth_log(self):
        path = self.c["auth_log"] or next((p for p in ("/var/log/secure", "/var/log/auth.log") if os.path.exists(p)), "")
        if not path:
            raise RuntimeError("no auth log found (/var/log/secure or /var/log/auth.log)")
        src = os.path.basename(path)
        for line in self.read_new(path, "auth"):
            ts = _line_ts(line)
            if self.first_run and ts < self.since:
                continue
            m = RE_FAIL.search(line)
            if m:
                self.login_failure(m.group(3), m.group(2), ts)
                continue
            m = RE_ACCEPT.search(line)
            if m:
                how, user, ip = m.groups()
                self.login_success(ip, user, f"sshd ({src})", ts, f"via {how}")
                if user == "root" and not is_untrusted(ip, self.nets):
                    self.add("Initial Access", "T1078.003", "Direct root SSH login", "medium", f"sshd ({src})",
                             f"root logged in from {ip} via {how}", ip, ts)
                continue
            m = RE_SUDO.search(line)
            if m:
                user, rest = m.groups()
                if "NOT in sudoers" in rest:
                    self.add("Privilege Escalation", "T1548.003", "sudo attempt by non-sudoer", "high", f"sudo ({src})",
                             f"user={user}: {rest[:200]}", user, ts)
                    continue
                cm = re.search(r"COMMAND=(\S+)(.*)", rest)
                if cm and user not in self.c["sudo_shell_allowed_users"]:
                    exe = os.path.basename(cm.group(1))
                    if exe in SHELLS or exe in RISKY_CMDS:
                        self.add("Privilege Escalation", "T1548.003", "sudo used to get a shell or change accounts",
                                 "medium", f"sudo ({src})", f"user={user} ran {cm.group(1)}{cm.group(2)[:120]}",
                                 f"{user}|{exe}", ts)
                continue
            m = RE_SU.search(line)
            if m and m.group(1) == "root" and m.group(2) != "root" and m.group(2) not in self.c["sudo_shell_allowed_users"]:
                self.add("Privilege Escalation", "T1548", "su to root", "medium", f"su ({src})",
                         f"user={m.group(2)} switched to root", m.group(2), ts)
        self.flush_bruteforce(f"sshd ({src})")

    # --- Persistence: cron, systemd, rc.local, ld.so.preload, profile.d, authorized_keys, new users ---
    def _snapshot(self):
        snap = {}

        def add_file(p, meta):
            try:
                if os.path.islink(p):
                    snap[p] = ("link:" + os.readlink(p), meta)
                elif os.path.isfile(p):
                    with open(p, "rb") as f:
                        snap[p] = (hashlib.sha256(f.read(2_000_000)).hexdigest(), meta)
            except OSError:
                pass

        for p, meta in PERSIST_FILES.items():
            add_file(p, meta)
        for d, meta in PERSIST_DIRS.items():
            for root, _, files in os.walk(d):
                for fn in files:
                    add_file(os.path.join(root, fn), meta)
        for p in glob.glob("/root/.ssh/authorized_keys*") + glob.glob("/home/*/.ssh/authorized_keys*"):
            add_file(p, ("T1098.004", "SSH authorized_keys"))
        return snap

    def persistence(self):
        snap = self._snapshot()
        prev = self.state.get("linux_persist")
        self.state["linux_persist"] = {p: h for p, (h, _) in snap.items()}
        if prev is not None:
            for p, (h, (tech, label)) in snap.items():
                if p not in prev or prev[p] != h:
                    verb = "added" if p not in prev else "changed"
                    sev = "critical" if label in ("SSH authorized_keys", "ld.so.preload") else "high"
                    self.add("Persistence", tech, f"{label} {verb}", sev, "file integrity", f"{p} {verb}", p)
        users = []
        try:
            with open("/etc/passwd") as f:
                for line in f:
                    parts = line.strip().split(":")
                    if len(parts) >= 3:
                        users.append(f"{parts[0]}:{parts[2]}")
        except OSError:
            return
        new, first = diff_baseline(self.state, "linux_users", users)
        for u in new:
            name, uid = u.split(":")
            self.add("Persistence", "T1136.001", "New local account", "high", "/etc/passwd", f"user {name} (uid {uid}) created", name)
            if uid == "0":
                self.add("Privilege Escalation", "T1078.003", "New account with UID 0", "critical", "/etc/passwd",
                         f"{name} has uid 0 (root equivalent)", name)

    # --- Privilege Escalation: privileged group membership ---
    def privilege_groups_and_users(self):
        members = []
        try:
            with open("/etc/group") as f:
                for line in f:
                    parts = line.strip().split(":")
                    if len(parts) >= 4 and parts[0] in self.c["privileged_groups"]:
                        members += [f"{parts[0]}:{m}" for m in parts[3].split(",") if m]
        except OSError:
            return
        new, _ = diff_baseline(self.state, "linux_priv_groups", members)
        for m in new:
            g, u = m.split(":")
            self.add("Privilege Escalation", "T1098", "User added to privileged group", "high", "/etc/group",
                     f"{u} added to {g}", m)

    def suid_scan(self):
        last = self.state.get("suid_last", 0)
        if time.time() - last < self.c["suid_scan_interval_seconds"]:
            return
        self.state["suid_last"] = time.time()
        paths = [p for p in self.c["suid_scan_paths"] if os.path.isdir(p)]
        r = subprocess.run(["find", *paths, "-xdev", "-type", "f", "-perm", "-4000"],
                           capture_output=True, text=True, timeout=600)
        files = [l for l in r.stdout.splitlines() if l]
        new, _ = diff_baseline(self.state, "linux_suid", files)
        for p in new:
            self.add("Privilege Escalation", "T1548.001", "New SUID binary", "high", "filesystem scan", f"{p} has the setuid bit", p)

    # --- Credential Access: auditd watches, weak shadow permissions ---
    def audit_log(self):
        path = self.c["audit_log"]
        if not path or not os.path.exists(path):
            return
        for line in self.read_new(path, "audit"):
            if "type=SYSCALL" not in line or "key=" not in line:
                continue
            km = re.search(r'key="(rv_cred|rv_sshkey)"', line)
            if not km:
                continue
            em = re.search(r'exe="([^"]+)"', line)
            exe = em.group(1) if em else "?"
            if os.path.basename(exe) in self.c["cred_access_allowed_exes"]:
                continue
            tm = re.search(r"audit\((\d+)", line)
            ts = from_epoch(tm.group(1)) if tm else utcnow()
            auid = (re.search(r"\bauid=(\d+)", line) or [None, "?"])[1]
            what, tech = (("password hash file", "T1003.008") if km.group(1) == "rv_cred" else ("SSH private keys", "T1552.004"))
            self.add("Credential Access", tech, f"Unexpected read of {what}", "high", "auditd",
                     f"{exe} read {what} (auid={auid})", f"{exe}|{km.group(1)}", ts)

    def shadow_permissions(self):
        try:
            mode = os.stat("/etc/shadow").st_mode & 0o777
        except OSError:
            return
        if mode & 0o006 or mode & 0o020:           # world-readable/writable or group-writable (0640 root:shadow is normal)
            self.add("Credential Access", "T1003.008", "/etc/shadow has unsafe permissions", "high", "permission check",
                     f"/etc/shadow mode is {oct(mode)}", "shadow-mode")


# ───────────────────────────── Windows ─────────────────────────────
EVT_NS = {"e": "http://schemas.microsoft.com/win/2004/08/events/event"}


def wevt(log, ids, since, max_events=3000):
    cond = " or ".join(f"EventID={i}" for i in ids)
    ts = since.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    q = f"*[System[({cond}) and TimeCreated[@SystemTime>='{ts}']]]"
    r = subprocess.run(["wevtutil", "qe", log, f"/q:{q}", "/f:xml", f"/c:{max_events}"],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise RuntimeError(f"{log}: {r.stderr.strip()[:150]}")
    root = ET.fromstring("<Events>" + r.stdout + "</Events>")
    events = []
    for ev in root.iter("{%s}Event" % EVT_NS["e"]):
        sysn = ev.find("e:System", EVT_NS)
        eid = int(sysn.find("e:EventID", EVT_NS).text)
        tc = sysn.find("e:TimeCreated", EVT_NS).get("SystemTime")
        data = {d.get("Name"): (d.text or "") for d in ev.iterfind(".//e:EventData/e:Data", EVT_NS) if d.get("Name")}
        events.append({"id": eid, "time": datetime.fromisoformat(tc[:26].rstrip("Z")), "data": data})
    events.sort(key=lambda x: x["time"])
    return events


class WindowsCollector(Base):
    platform = "windows"

    def __init__(self, *a):
        super().__init__(*a)
        self.c = self.cfg["windows"]

    def run(self, since):
        self.since = since
        self.errors = []
        for fn in (self.logons, self.persistence_events, self.run_keys, self.privilege, self.credential):
            try:
                fn()
            except Exception as e:                   # one missing log must not stop the others
                self.errors.append(f"{fn.__name__}: {e}")
        if self.errors and not self.out:
            raise RuntimeError("; ".join(self.errors)[:300])
        return self.out

    def logons(self):
        for ev in wevt("Security", [4624, 4625], self.since):
            d, ts = ev["data"], ev["time"]
            user, ip = d.get("TargetUserName", ""), d.get("IpAddress", "")
            if user.endswith("$") or user.upper() in ("ANONYMOUS LOGON", "-"):
                continue
            if ev["id"] == 4625:
                self.login_failure(ip, user, ts)
            elif d.get("LogonType") in ("3", "10"):
                how = "via RDP" if d.get("LogonType") == "10" else "over the network"
                self.login_success(ip, user, "Security 4624", ts, how)
        self.flush_bruteforce("Security 4625")

    def persistence_events(self):
        for ev in wevt("Security", [4698, 4720], self.since):
            d, ts = ev["data"], ev["time"]
            if ev["id"] == 4698:
                self.add("Persistence", "T1053.005", "Scheduled task created", "high", "Security 4698",
                         f"task {d.get('TaskName', '?')} by {d.get('SubjectUserName', '?')}", d.get("TaskName", ""), ts)
            else:
                self.add("Persistence", "T1136.001", "New local user account", "high", "Security 4720",
                         f"{d.get('TargetUserName', '?')} created by {d.get('SubjectUserName', '?')}", d.get("TargetUserName", ""), ts)
        for ev in wevt("System", [7045], self.since):
            d = ev["data"]
            self.add("Persistence", "T1543.003", "New service installed", "high", "System 7045",
                     f"{d.get('ServiceName', '?')} -> {d.get('ImagePath', '?')} (account {d.get('AccountName', '?')})",
                     d.get("ServiceName", ""), ev["time"])

    def run_keys(self):
        keys = [r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run", r"HKLM\Software\Microsoft\Windows\CurrentVersion\RunOnce",
                r"HKLM\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"]
        entries = []
        for k in keys:
            r = subprocess.run(["reg", "query", k], capture_output=True, text=True, timeout=30)
            for line in r.stdout.splitlines():
                m = re.match(r"\s+(.+?)\s+REG_\w+\s+(.*)", line)
                if m:
                    entries.append(f"{k}|{m.group(1)}|{m.group(2)}")
        new, _ = diff_baseline(self.state, "win_runkeys", entries)
        for e in new:
            k, name, val = e.split("|", 2)
            self.add("Persistence", "T1547.001", "Autorun registry key added", "high", "registry", f"{name} = {val} in {k}", name)

    def privilege(self):
        for ev in wevt("Security", [4728, 4732, 4756], self.since):
            d = ev["data"]
            grp = d.get("TargetUserName", "")
            if grp in self.c["privileged_groups"]:
                self.add("Privilege Escalation", "T1098", "Member added to privileged group", "critical", f"Security {ev['id']}",
                         f"{d.get('MemberName') or d.get('MemberSid', '?')} added to {grp} by {d.get('SubjectUserName', '?')}",
                         f"{grp}|{d.get('MemberSid', '')}", ev["time"])
        risky = ("SeDebugPrivilege", "SeTcbPrivilege", "SeLoadDriverPrivilege", "SeTakeOwnershipPrivilege")
        ok = {a.lower() for a in self.c["expected_privileged_accounts"]} | {"system", "local service", "network service"}
        for ev in wevt("Security", [4672], self.since):
            d = ev["data"]
            user = d.get("SubjectUserName", "")
            if user.endswith("$") or user.lower() in ok or user.startswith(("DWM-", "UMFD-")):
                continue
            hit = [p for p in risky if p in d.get("PrivilegeList", "")]
            if hit:
                self.add("Privilege Escalation", "T1134", "Sensitive privileges assigned to unexpected account", "medium",
                         "Security 4672", f"{user} got {', '.join(hit)}", user, ev["time"])

    def credential(self):
        try:                                           # Sysmon event 10 = process access (LSASS dumping)
            for ev in wevt("Microsoft-Windows-Sysmon/Operational", [10], self.since):
                d = ev["data"]
                src = os.path.basename(d.get("SourceImage", "").replace("\\", "/"))
                if d.get("TargetImage", "").lower().endswith("lsass.exe") and src.lower() not in \
                        [a.lower() for a in self.c["lsass_allowed_sources"]] and \
                        d.get("GrantedAccess", "").lower() in ("0x1010", "0x1410", "0x1438", "0x143a", "0x1fffff", "0x1f3fff"):
                    self.add("Credential Access", "T1003.001", "LSASS memory access", "critical", "Sysmon 10",
                             f"{d.get('SourceImage', '?')} opened lsass.exe (access {d.get('GrantedAccess')})", src, ev["time"])
        except RuntimeError:
            pass                                       # Sysmon not installed
        counts = {}
        for ev in wevt("Security", [4769], self.since):  # domain controllers only
            d = ev["data"]
            svc, user = d.get("ServiceName", ""), d.get("TargetUserName", "")
            if d.get("TicketEncryptionType", "").lower() == "0x17" and svc.lower() != "krbtgt" and not svc.endswith("$"):
                counts.setdefault(user, []).append(svc)
        for user, svcs in counts.items():
            if len(svcs) >= self.c["kerberoast_threshold"]:
                self.add("Credential Access", "T1558.003", "Kerberoasting pattern", "high", "Security 4769",
                         f"{user} requested {len(svcs)} RC4 service tickets", user)


# ───────────────────────────── Microsoft SQL Server ─────────────────────────────
class MssqlCollector(Base):
    platform = "mssql"
    source = "SQL Server"

    def run(self, since):
        import pyodbc                                  # pip install pyodbc
        conn = pyodbc.connect(os.environ[self.cfg["mssql"]["conn_env"]], timeout=10)
        cur = conn.cursor()
        local_now, utc_now = cur.execute("SELECT GETDATE(), GETUTCDATE()").fetchone()
        s_local = local_now - (utcnow() - since)          # server-local equivalent of `since`
        self.errorlog(cur, s_local, local_now, utc_now)
        self.sessions(cur)
        self.persistence(cur, s_local)
        self.privilege(cur)
        conn.close()
        return self.out

    def _to_utc(self, t, local_now, utc_now):
        return t - (local_now - utc_now) if isinstance(t, datetime) else utcnow()

    def errorlog(self, cur, s_local, local_now, utc_now):
        rx_ip = re.compile(r"\[CLIENT: ([^\]]+)\]")
        rx_user = re.compile(r"for user '([^']+)'")
        rows = []
        for pat in ("Login failed", "Login succeeded"):
            try:
                rows += cur.execute("EXEC sp_readerrorlog 0, 1, ?, NULL, ?, NULL, N'asc'", pat, s_local).fetchall()
            except Exception:
                pass
        for log_date, _proc, text in sorted(rows, key=lambda r: r[0]):
            ip = (rx_ip.search(text) or [None, ""])[1]
            user = (rx_user.search(text) or [None, "?"])[1]
            ts = self._to_utc(log_date, local_now, utc_now)
            if text.startswith("Login failed"):
                self.login_failure(ip, user, ts)
            elif text.startswith("Login succeeded"):
                self.login_success(ip, user, "SQL Server errorlog", ts)
        self.flush_bruteforce("SQL Server errorlog")

    def sessions(self, cur):
        rows = cur.execute("""SELECT s.login_name, c.client_net_address, s.program_name
                              FROM sys.dm_exec_sessions s JOIN sys.dm_exec_connections c ON s.session_id = c.session_id
                              WHERE s.is_user_process = 1 AND c.client_net_address IS NOT NULL""").fetchall()
        for login, ip, prog in rows:
            if is_untrusted(ip, self.nets):
                sev = "critical" if login.lower() == "sa" else "high"
                self.add("Initial Access", "T1078", "Active SQL session from untrusted IP", sev, "dm_exec_sessions",
                         f"login={login} from {ip} program={prog}", f"{ip}|{login}")

    def persistence(self, cur, s_local):
        for name, created, sub, cmd in cur.execute("""
                SELECT j.name, j.date_created, ISNULL(s.subsystem,''), ISNULL(s.command,'')
                FROM msdb.dbo.sysjobs j LEFT JOIN msdb.dbo.sysjobsteps s ON j.job_id = s.job_id
                WHERE j.date_created >= ? OR j.date_modified >= ?""", s_local, s_local).fetchall():
            sev = "high" if sub in ("CmdExec", "PowerShell", "ActiveScripting") else "medium"
            self.add("Persistence", "T1053", "SQL Agent job created or changed", sev, "msdb.sysjobs",
                     f"job {name} step type={sub} cmd={cmd[:150]}", name)
        for name, typ in cur.execute("""SELECT name, type_desc FROM sys.server_principals
                WHERE create_date >= ? AND type IN ('S','U','G') AND name NOT LIKE '##%'""", s_local).fetchall():
            self.add("Persistence", "T1136", "New SQL login", "high", "sys.server_principals", f"login {name} ({typ}) created", name)
        for (name,) in cur.execute("SELECT name FROM sys.server_triggers WHERE create_date >= ? OR modify_date >= ?",
                                   s_local, s_local).fetchall():
            self.add("Persistence", "T1546", "Server-level trigger created or changed", "high", "sys.server_triggers",
                     f"trigger {name}", name)
        procs = [r[0] for r in cur.execute("SELECT name FROM master.sys.procedures WHERE is_auto_executed = 1").fetchall()]
        new, _ = diff_baseline(self.state, "mssql_startup_procs", procs)
        for p in new:
            self.add("Persistence", "T1546", "Startup stored procedure added", "high", "master.sys.procedures", f"{p} runs at startup", p)

    def privilege(self, cur):
        members = [f"{r[0]}:{r[1]}" for r in cur.execute("""
            SELECT r.name, m.name FROM sys.server_role_members rm
            JOIN sys.server_principals r ON r.principal_id = rm.role_principal_id
            JOIN sys.server_principals m ON m.principal_id = rm.member_principal_id
            WHERE r.name IN ('sysadmin','securityadmin','serveradmin','setupadmin')""").fetchall()]
        for m in diff_baseline(self.state, "mssql_roles", members)[0]:
            role, who = m.split(":", 1)
            self.add("Privilege Escalation", "T1098", "Login added to powerful server role", "critical", "sys.server_role_members",
                     f"{who} added to {role}", m)
        perms = [f"{r[0]}:{r[1]}" for r in cur.execute("""
            SELECT pr.name, sp.permission_name FROM sys.server_permissions sp
            JOIN sys.server_principals pr ON sp.grantee_principal_id = pr.principal_id
            WHERE sp.permission_name IN ('CONTROL SERVER','IMPERSONATE ANY LOGIN','ALTER ANY LOGIN','ALTER ANY SERVER ROLE')
              AND sp.state IN ('G','W')""").fetchall()]
        for p in diff_baseline(self.state, "mssql_perms", perms)[0]:
            who, perm = p.split(":", 1)
            self.add("Privilege Escalation", "T1098", "Powerful server permission granted", "high", "sys.server_permissions",
                     f"{who} granted {perm}", p)
        feats = [f"{r[0]}" for r in cur.execute("""SELECT name FROM sys.configurations WHERE value_in_use = 1 AND
                 name IN ('xp_cmdshell','Ole Automation Procedures','clr enabled','Ad Hoc Distributed Queries')""").fetchall()]
        for f in diff_baseline(self.state, "mssql_features", feats)[0]:
            self.add("Privilege Escalation", "T1548", "Dangerous SQL feature enabled", "high", "sys.configurations",
                     f"'{f}' was turned on (gives OS-level reach from SQL)", f)


# ───────────────────────────── Oracle Database ─────────────────────────────
class OracleCollector(Base):
    platform = "oracle"
    source = "Oracle"

    def run(self, since):
        import oracledb                                 # pip install oracledb
        o = self.cfg["oracle"]
        conn = oracledb.connect(user=os.environ[o["user_env"]], password=os.environ[o["password_env"]], dsn=os.environ[o["dsn_env"]])
        cur = conn.cursor()
        db_now, db_utc = cur.execute("SELECT SYSDATE, SYS_EXTRACT_UTC(SYSTIMESTAMP) FROM dual").fetchone()
        lag = utcnow() - since
        s_utc, s_local = db_utc - lag, db_now - lag
        self.logons(cur, s_utc)
        self.persistence(cur, s_local)
        self.privilege(cur)
        self.credential(cur, s_utc)
        conn.close()
        return self.out

    def logons(self, cur, s_utc):
        rows = cur.execute("""SELECT event_timestamp_utc, dbusername, return_code, authentication_type
                              FROM unified_audit_trail WHERE action_name = 'LOGON' AND event_timestamp_utc >= :s
                              ORDER BY event_timestamp_utc""", s=s_utc).fetchall()
        for ts, user, rc, auth in rows:
            ip = (re.search(r"HOST=([^)]+)\)", auth or "") or [None, ""])[1]
            user = user or "?"
            ts = ts if isinstance(ts, datetime) else utcnow()
            if rc == 0:
                self.login_success(ip, user, "unified_audit_trail", ts)
            else:
                self.login_failure(ip, user, ts)
        self.flush_bruteforce("unified_audit_trail")

    def persistence(self, cur, s_local):
        for (u, created) in cur.execute("SELECT username, created FROM dba_users WHERE created >= :s AND oracle_maintained = 'N'", s=s_local):
            self.add("Persistence", "T1136", "New database user", "high", "dba_users", f"user {u} created {created}", u)
        for owner, name, typ in cur.execute("""SELECT owner, object_name, object_type FROM dba_objects
                WHERE created >= :s AND oracle_maintained = 'N' AND object_type IN ('TRIGGER','JOB','LIBRARY')""", s=s_local):
            tech = "T1053" if typ == "JOB" else "T1546"
            self.add("Persistence", tech, f"New {typ.lower()} created", "high", "dba_objects", f"{owner}.{name} ({typ})", f"{owner}.{name}")
        for owner, link, created in cur.execute("SELECT owner, db_link, created FROM dba_db_links WHERE created >= :s", s=s_local):
            self.add("Persistence", "T1136", "New database link", "medium", "dba_db_links", f"{owner}.{link}", f"{owner}.{link}")

    def privilege(self, cur):
        roles = [f"{g}:{r}" for g, r in cur.execute("""SELECT grantee, granted_role FROM dba_role_privs
                WHERE granted_role IN ('DBA','IMP_FULL_DATABASE','EXP_FULL_DATABASE','EXECUTE_CATALOG_ROLE')""")]
        for x in diff_baseline(self.state, "ora_roles", roles)[0]:
            g, r = x.split(":", 1)
            self.add("Privilege Escalation", "T1098", "Powerful role granted", "critical", "dba_role_privs", f"{g} granted {r}", x)
        privs = [f"{g}:{p}" for g, p in cur.execute("""SELECT grantee, privilege FROM dba_sys_privs WHERE privilege IN
                ('GRANT ANY PRIVILEGE','GRANT ANY ROLE','ALTER USER','BECOME USER','CREATE ANY PROCEDURE',
                 'EXECUTE ANY PROCEDURE','ALTER SYSTEM','CREATE ANY TRIGGER','CREATE ANY LIBRARY')""")]
        for x in diff_baseline(self.state, "ora_sysprivs", privs)[0]:
            g, p = x.split(":", 1)
            self.add("Privilege Escalation", "T1098", "Powerful system privilege granted", "high", "dba_sys_privs", f"{g} granted {p}", x)
        pw = [r[0] for r in cur.execute("SELECT username FROM v$pwfile_users WHERE sysdba='TRUE' OR sysoper='TRUE' OR sysasm='TRUE'")]
        for u in diff_baseline(self.state, "ora_pwfile", pw)[0]:
            self.add("Privilege Escalation", "T1098", "User added to the SYSDBA/SYSOPER password file", "critical", "v$pwfile_users", u, u)

    def credential(self, cur, s_utc):
        for ts, user, obj in cur.execute("""SELECT event_timestamp_utc, dbusername, object_name FROM unified_audit_trail
                WHERE action_name = 'SELECT' AND object_schema = 'SYS' AND object_name IN ('USER$','LINK$')
                  AND event_timestamp_utc >= :s AND dbusername <> 'SYS'""", s=s_utc):
            self.add("Credential Access", "T1003", "Read of password-hash table", "high", "unified_audit_trail",
                     f"{user} selected from SYS.{obj}", f"{user}|{obj}", ts if isinstance(ts, datetime) else utcnow())


# ───────────────────────────── XML store ─────────────────────────────
class XmlStore:
    def __init__(self, path, retention_days, cap):
        self.path, self.retention, self.cap = path, retention_days, cap

    def _lock(self):
        lock = self.path + ".lock"
        for _ in range(100):
            try:
                fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return lock
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(lock) > 60:
                        os.remove(lock)               # stale lock from a crashed run
                except OSError:
                    pass
                time.sleep(0.1)
        raise RuntimeError("could not lock " + lock)

    def _load(self):
        if os.path.exists(self.path):
            try:
                return ET.parse(self.path).getroot()
            except ET.ParseError:
                os.replace(self.path, self.path + ".bad")
        return ET.Element("MitreAttack", schema="1")

    def apply(self, findings, collectors, now):
        lock = self._lock()
        try:
            root = self._load()
            root.set("generated", iso(now))
            tactics = {}
            for name, tid in TACTICS:
                el = next((t for t in root.findall("Tactic") if t.get("name") == name), None)
                if el is None:
                    el = ET.SubElement(root, "Tactic", name=name)
                el.set("id", tid)
                tactics[name] = el
            for el in root.findall("Tactic"):          # keep the nine rows in lifecycle order
                root.remove(el)
            for name, _ in TACTICS:
                root.append(tactics[name])
            for name, el in tactics.items():
                el.set("monitored", "true" if name in MONITORED else "false")

            index = {i.get("id"): i for t in tactics.values() for i in t.findall("Indicator")}
            for f in findings:
                k, ts = f.key(), iso(f.ts)
                ind = index.get(k)
                if ind is None:
                    ind = ET.SubElement(tactics[f.tactic], "Indicator", id=k, technique=f.technique, severity=f.severity,
                                        platform=f.platform, host=HOST, source=f.source, count="0", first_seen=ts, last_seen=ts)
                    ET.SubElement(ind, "Name").text = f.name
                    ET.SubElement(ind, "Detail").text = f.detail
                    index[k] = ind
                else:
                    ind.set("last_seen", max(ind.get("last_seen"), ts))
                    ind.find("Detail").text = f.detail
                    if SEV_RANK[f.severity] > SEV_RANK.get(ind.get("severity"), 0):
                        ind.set("severity", f.severity)
                ind.set("count", str(int(ind.get("count")) + 1))

            cutoff = iso(now - timedelta(days=self.retention))
            for el in tactics.values():
                inds = el.findall("Indicator")
                for i in inds:
                    if i.get("last_seen") < cutoff:
                        el.remove(i)
                inds = sorted(el.findall("Indicator"), key=lambda i: i.get("last_seen"), reverse=True)
                for i in inds[self.cap:]:
                    el.remove(i)
                for i in el.findall("Indicator"):
                    el.remove(i)
                for i in sorted(inds[:self.cap], key=lambda i: i.get("last_seen"), reverse=True):
                    el.append(i)

            cols = root.find("Collectors")
            if cols is None:
                cols = ET.SubElement(root, "Collectors")
            for name, status, msg in collectors:       # heartbeat: lets the dashboard tell "quiet" from "dead"
                c = next((c for c in cols.findall("Collector") if c.get("host") == HOST and c.get("name") == name), None)
                if c is None:
                    c = ET.SubElement(cols, "Collector", host=HOST, name=name)
                c.set("last_run", iso(now))
                c.set("status", status)
                c.set("message", clean(msg, 300))

            ET.indent(root)
            tmp = self.path + ".tmp"
            ET.ElementTree(root).write(tmp, encoding="utf-8", xml_declaration=True)
            os.replace(tmp, self.path)                 # atomic: the dashboard never reads a half-written file
        finally:
            try:
                os.remove(lock)
            except OSError:
                pass


# ───────────────────────────── main ─────────────────────────────
def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def run_once(cfg, dry=False):
    now = utcnow()
    state = load_json(cfg["state_path"], {})
    first_run = "last_run" not in state
    since = (parse_iso(state["last_run"]) - timedelta(minutes=2)) if not first_run \
        else now - timedelta(minutes=cfg["first_run_lookback_minutes"])
    nets = make_nets(cfg)

    plan = []
    osname = platform.system()
    if osname == "Linux" and cfg["linux"]["enabled"]:
        plan.append(("linux", LinuxCollector))
    elif osname == "Windows" and cfg["windows"]["enabled"]:
        plan.append(("windows", WindowsCollector))
    if cfg["mssql"]["enabled"]:
        plan.append(("mssql", MssqlCollector))
    if cfg["oracle"]["enabled"]:
        plan.append(("oracle", OracleCollector))

    findings, status = [], []
    for name, cls in plan:
        try:
            col = cls(cfg, state, nets, first_run)
            findings += col.run(since)
            status.append((name, "ok", f"{len(col.out)} findings"))
        except Exception as e:
            status.append((name, "error", f"{type(e).__name__}: {e}"))

    if dry:
        print(json.dumps([{**f.__dict__, "ts": iso(f.ts)} for f in findings], indent=2))
        print(json.dumps(status), file=sys.stderr)
        return findings, status

    XmlStore(cfg["xml_path"], cfg["retention_days"], cfg["max_indicators_per_tactic"]).apply(findings, status, now)
    if any(s[1] == "ok" for s in status):             # only advance the clock when something actually ran
        state["last_run"] = iso(now)
    tmp = cfg["state_path"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, cfg["state_path"])
    return findings, status


def main():
    ap = argparse.ArgumentParser(description="MITRE ATT&CK detector -> mitre_attack.xml")
    ap.add_argument("--config", default="")
    ap.add_argument("--xml", default="")
    ap.add_argument("--once", action="store_true", help="run one pass and exit")
    ap.add_argument("--dry-run", action="store_true", help="print findings, write nothing")
    a = ap.parse_args()
    cfg = deep_merge(DEFAULTS, load_json(a.config, {}) if a.config else {})
    if a.xml:
        cfg["xml_path"] = a.xml
    while True:
        try:
            f, s = run_once(cfg, a.dry_run)
            print(f"{iso(utcnow())} findings={len(f)} " + " ".join(f"{n}={st}" for n, st, _ in s), flush=True)
            for n, st, msg in s:
                if st == "error":
                    print(f"  {n}: {msg}", file=sys.stderr, flush=True)
        except Exception as e:
            print(f"run failed: {e}", file=sys.stderr, flush=True)
        if a.once or a.dry_run:
            break
        time.sleep(cfg["interval_seconds"])


if __name__ == "__main__":
    main()
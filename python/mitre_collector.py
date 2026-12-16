#!/usr/bin/env python3
"""
mitre_detect.py

Detects a few MITRE ATT&CK behaviours on Linux, Windows, MSSQL and Oracle and
appends them to /athinio/system/mitre_attacks.xml.

Every attack gets exactly two tags:
    <IOC>             what was seen (user, ip, file, query ...)
    <SourceDetected>  where it was detected + when,  e.g. "Linux:host01 | 2026-12-16 10:22:01"

Resulting XML:

<MitreAttacks updated="2026-12-16 10:30:00">
  <Tactic name="Privilege Escalation, Initial Access">
    <Attack name="Login from an unknown IP">
      <IOC>user=root ip=203.0.113.9 method=password</IOC>
      <SourceDetected>Linux:host01 | 2026-12-16 10:22:01</SourceDetected>
    </Attack>
  </Tactic>
  <Tactic name="Persistence"> ... </Tactic>
  <Tactic name="Credential Access"> ... </Tactic>
</MitreAttacks>

Usage:
    python3 mitre_detect.py                         # auto: this OS + any DB with env creds set
    python3 mitre_detect.py --only linux,oracle --minutes 30 --trusted 10.0.0.0/8,192.168.1.5

Env vars for the DB checks (keeps passwords off the command line):
    MSSQL_CONN       pyodbc connection string
    ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN
"""
import argparse
import ipaddress
import json
import os
import platform
import re
import socket
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET

# --------------------------------------------------------------------------- config
XML_PATH = "/athinio/system/mitre_attacks.xml"
TRUSTED = []                      # known-good IPs / CIDRs / hostnames, e.g. ["10.0.0.0/8"]
BRUTE_THRESHOLD = 5               # failures before a success = suspicious
BRUTE_WINDOW = timedelta(minutes=30)
MAX_PER_TACTIC = 2000             # oldest entries are pruned beyond this
DATE_FMT = "%Y-%m-%d %H:%M:%S"

# Normal programs that legitimately read /etc/shadow etc. (Linux) / SAM (Windows)
LINUX_NORMAL_EXES = {
    "/usr/sbin/unix_chkpwd", "/usr/sbin/sshd", "/usr/bin/passwd", "/usr/bin/sudo",
    "/usr/bin/su", "/usr/sbin/crond", "/usr/sbin/useradd", "/usr/sbin/usermod",
    "/usr/sbin/userdel", "/usr/sbin/chpasswd", "/usr/bin/login", "/usr/sbin/pwck",
}
WIN_NORMAL_PROCS = {"lsass.exe", "services.exe", "msmpeng.exe", "trustedinstaller.exe", "system"}

T_INIT = "Privilege Escalation, Initial Access"
T_PERSIST = "Persistence"
T_CRED = "Credential Access"
TACTICS = (T_INIT, T_PERSIST, T_CRED)

A_UNKNOWN_IP = "Login from an unknown IP"
A_STOLEN = "Login with a stolen password"
A_BRUTE = "Successful login after many failures"
A_PWCHANGE = "Password change"
A_FILEREAD = "Read of /etc/shadow or key files"
A_DBHASH = "DB password hash query"


# --------------------------------------------------------------------------- helpers
SOURCE_NAME = ""     # label for the machine in <SourceDetected>; {host} and {ip} are filled in


def local_ip():
    try:                                   # UDP "connect" sends nothing, it just picks the outgoing interface
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "unknown"


def host_label(default):
    if not SOURCE_NAME:
        return default
    return SOURCE_NAME.replace("{host}", socket.gethostname()).replace("{ip}", local_ip())


_NETS, _NAMES = [], set()


def set_trusted(items):
    for it in items:
        it = it.strip()
        if not it:
            continue
        try:
            _NETS.append(ipaddress.ip_network(it, strict=False))
        except ValueError:
            _NAMES.add(it.lower())


def is_trusted(ip):
    if not ip or ip in ("-", "::1", "localhost", "<local machine>", "local"):
        return True
    ip = ip.split("%")[0]
    if ip.startswith("::ffff:"):
        ip = ip[7:]
    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_loopback or any(addr in n for n in _NETS)
    except ValueError:
        return ip.lower() in _NAMES


def F(tactic, attack, ioc, source, when):
    return {"tactic": tactic, "attack": attack, "ioc": ioc, "source": source, "when": when}


def one_line(text, n=200):
    return " ".join(str(text or "").split())[:n]


def analyze_logins(events, source, baseline, learn_only):
    """events: dicts {time, user, ip, ok, method}. Returns findings for
    unknown IP / stolen password / success after many failures."""
    out, fails = [], defaultdict(list)
    for ev in sorted(events, key=lambda e: e["time"]):
        t, user, ip = ev["time"], ev["user"], ev["ip"]
        if not ev["ok"]:
            fails[(user, ip)].append(t)
            continue
        recent = [f for f in fails.pop((user, ip), []) if t - f <= BRUTE_WINDOW]
        if len(recent) >= BRUTE_THRESHOLD:
            out.append(F(T_INIT, A_BRUTE,
                         "user=%s ip=%s failures=%d method=%s" % (user, ip, len(recent), ev["method"]),
                         source, t))
        if not is_trusted(ip):
            out.append(F(T_INIT, A_UNKNOWN_IP,
                         "user=%s ip=%s method=%s" % (user, ip, ev["method"]), source, t))
            seen = baseline.setdefault(user, set())
            if ev["method"] == "password" and ip not in seen and not learn_only:
                out.append(F(T_INIT, A_STOLEN,
                             "user=%s ip=%s (password login from an IP never used by this user)" % (user, ip),
                             source, t))
            seen.add(ip)
    return out


# --------------------------------------------------------------------------- Linux
LOG_TS = r"(?P<ts>\d{4}-\d\d-\d\dT\S+|[A-Z][a-z]{2}\s+\d+\s[\d:]{8})"
RE_FAIL = re.compile(LOG_TS + r"\s+\S+\s+sshd\S*: Failed (?P<m>\S+) for (?:invalid user )?(?P<u>\S+) from (?P<ip>\S+)")
RE_OK = re.compile(LOG_TS + r"\s+\S+\s+sshd\S*: Accepted (?P<m>\S+) for (?P<u>\S+) from (?P<ip>\S+)")
RE_PW = re.compile(LOG_TS + r"\s+\S+\s+\S+: pam_unix\(\S+:chauthtok\): password changed for (?P<u>\S+)")
RE_AUD = re.compile(r"msg=audit\((?P<ts>\d+)\.\d+:(?P<id>\d+)\)")
RE_SENS = re.compile(r"^(/etc/g?shadow-?|/etc/ssh/ssh_host_\w+_key|(/root|/home/[^/]+)/\.ssh/id_\w+)$")


def parse_log_ts(s):
    now = datetime.now()
    if s[0].isdigit():                                  # ISO rsyslog format
        dt = datetime.fromisoformat(s)
        return dt.astimezone().replace(tzinfo=None) if dt.tzinfo else dt
    dt = datetime.strptime("%d %s" % (now.year, s), "%Y %b %d %H:%M:%S")
    return dt.replace(year=now.year - 1) if dt > now + timedelta(days=1) else dt


def collect_linux(minutes):
    since = datetime.now() - timedelta(minutes=minutes)
    source = host_label("Linux:" + socket.gethostname())
    events, found = [], []

    log = next((p for p in ("/var/log/secure", "/var/log/auth.log") if os.path.exists(p)), None)
    if not log:
        raise RuntimeError("no /var/log/secure or /var/log/auth.log")
    with open(log, errors="replace") as fh:
        for line in fh:
            for rx, ok in ((RE_FAIL, False), (RE_OK, True)):
                m = rx.search(line)
                if m:
                    t = parse_log_ts(m["ts"])
                    if t >= since:
                        meth = "password" if m["m"] in ("password", "keyboard-interactive/pam") else m["m"]
                        events.append({"time": t, "user": m["u"], "ip": m["ip"], "ok": ok, "method": meth})
                    break
            else:
                m = RE_PW.search(line)
                if m:
                    t = parse_log_ts(m["ts"])
                    if t >= since:
                        found.append(F(T_PERSIST, A_PWCHANGE, "account=%s" % m["u"], source, t))

    # /etc/shadow + key reads: needs auditd rules, e.g.
    #   auditctl -w /etc/shadow -p r -k shadow_read
    #   auditctl -w /root/.ssh -p r -k key_read
    audit = "/var/log/audit/audit.log"
    if os.path.exists(audit):
        since_epoch = since.timestamp()
        recs = {}
        with open(audit, errors="replace") as fh:
            for line in fh:
                m = RE_AUD.search(line)
                if not m or int(m["ts"]) < since_epoch:
                    continue
                ev = recs.setdefault(m["id"], {"ts": int(m["ts"]), "paths": set(), "exe": "?", "auid": "?"})
                if line.startswith("type=PATH"):
                    n = re.search(r' name="([^"]+)"', line)
                    if n:
                        ev["paths"].add(n.group(1))
                elif line.startswith("type=SYSCALL"):
                    e = re.search(r' exe="([^"]+)"', line)
                    a = re.search(r" auid=(\S+)", line)
                    ev["exe"] = e.group(1) if e else "?"
                    ev["auid"] = a.group(1) if a else "?"
        for ev in recs.values():
            if ev["exe"] in LINUX_NORMAL_EXES:
                continue
            for p in ev["paths"]:
                if RE_SENS.match(p):
                    found.append(F(T_CRED, A_FILEREAD, "file=%s exe=%s auid=%s" % (p, ev["exe"], ev["auid"]),
                                   source, datetime.fromtimestamp(ev["ts"])))
    else:
        print("[linux] %s not found - shadow/key read checks skipped" % audit, file=sys.stderr)
    return source, events, found


# --------------------------------------------------------------------------- Windows
PS_SCRIPT = r"""
$ev = Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4624,4625,4723,4724,4663; StartTime=(Get-Date).AddMinutes(-__MIN__)} -ErrorAction SilentlyContinue
$out = foreach ($e in $ev) {
  $x = [xml]$e.ToXml()
  $h = [ordered]@{EventId=$e.Id; Time=$e.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')}
  foreach ($d in $x.Event.EventData.Data) { if ($d.Name) { $h[$d.Name] = [string]$d.'#text' } }
  [pscustomobject]$h
}
@($out) | ConvertTo-Json -Compress -Depth 3
"""
RE_WIN_SENS = re.compile(r"(\\config\\(SAM|SYSTEM|SECURITY)$|ntds\.dit$|\\\.ssh\\id_\w+$|\.pfx$|\.ppk$)", re.I)


def collect_windows(minutes):
    source = host_label("Windows:" + socket.gethostname())
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        PS_SCRIPT.replace("__MIN__", str(minutes))],
                       capture_output=True, text=True, timeout=300)
    if not r.stdout.strip():
        if r.returncode:
            raise RuntimeError(r.stderr.strip()[:200])
        return source, [], []
    data = json.loads(r.stdout)
    if isinstance(data, dict):
        data = [data]
    events, found = [], []
    for e in data or []:
        if not isinstance(e, dict):
            continue
        t = datetime.strptime(e["Time"], DATE_FMT)
        eid = int(e["EventId"])
        if eid in (4624, 4625):
            user = e.get("TargetUserName", "")
            if not user or user.endswith("$") or user.upper() == "ANONYMOUS LOGON":
                continue
            if eid == 4624 and str(e.get("LogonType")) not in ("2", "3", "7", "10", "11"):
                continue
            events.append({"time": t, "user": user, "ip": e.get("IpAddress", "-"),
                           "ok": eid == 4624, "method": "password"})
        elif eid in (4723, 4724):
            found.append(F(T_PERSIST, A_PWCHANGE,
                           "account=%s changed_by=%s event=%d" % (e.get("TargetUserName"), e.get("SubjectUserName"), eid),
                           source, t))
        elif eid == 4663:
            obj, proc = e.get("ObjectName", ""), e.get("ProcessName", "")
            try:
                is_read = int(e.get("AccessMask", "0x0"), 16) & 0x1
            except ValueError:
                is_read = 1
            if is_read and RE_WIN_SENS.search(obj) and os.path.basename(proc.replace("\\", "/")).lower() not in WIN_NORMAL_PROCS:
                found.append(F(T_CRED, A_FILEREAD,
                               "file=%s process=%s user=%s" % (obj, proc, e.get("SubjectUserName")), source, t))
    return source, events, found


# --------------------------------------------------------------------------- MSSQL
RE_MS = re.compile(r"Login (?:failed|succeeded) for user '(?P<u>[^']*)'(?P<rest>.*)", re.S)


def collect_mssql(minutes):
    import pyodbc
    cn = pyodbc.connect(os.environ["MSSQL_CONN"], timeout=15)
    cur = cn.cursor()
    srv = cur.execute("SELECT @@SERVERNAME").fetchone()[0]
    now_db = cur.execute("SELECT GETDATE()").fetchone()[0]
    since = now_db - timedelta(minutes=minutes)
    source = "MSSQL:%s" % srv
    events, found = [], []

    # needs login auditing = "Both failed and successful logins" for the success side
    for pattern, ok in (("Login failed", False), ("Login succeeded", True)):
        cur.execute("EXEC xp_readerrorlog 0, 1, ?", pattern)
        for log_date, _proc, text in cur.fetchall():
            if log_date < since:
                continue
            m = RE_MS.search(text or "")
            if not m:
                continue
            c = re.search(r"\[CLIENT: ([^\]]+)\]", m["rest"])
            events.append({"time": log_date, "user": m["u"], "ip": c.group(1).strip() if c else "-",
                           "ok": ok,
                           "method": "password" if "SQL Server authentication" in (text or "") else "windows-auth"})

    cur.execute("SELECT name, LOGINPROPERTY(name, 'PasswordLastSetTime') FROM sys.sql_logins")
    for name, ts in cur.fetchall():
        if ts and ts >= since:
            found.append(F(T_PERSIST, A_PWCHANGE, "login=%s" % name, source, ts))

    # plan cache = no extra auditing needed, but entries can be evicted
    cur.execute("""
        SELECT TOP 100 qs.last_execution_time, st.text
        FROM sys.dm_exec_query_stats qs CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) st
        WHERE qs.last_execution_time >= ?
          AND (st.text LIKE '%password_hash%' OR st.text LIKE '%sys.sql_logins%'
               OR st.text LIKE '%sys.syslogins%' OR st.text LIKE '%sysxlogins%')
          AND st.text NOT LIKE '%dm_exec_query_stats%'""", since)
    for ts, text in cur.fetchall():
        found.append(F(T_CRED, A_DBHASH, "query=%s" % one_line(text), source, ts))
    cn.close()
    return source, events, found


# --------------------------------------------------------------------------- Oracle
ORA_Q = """
SELECT EVENT_TIMESTAMP, DBUSERNAME, ACTION_NAME, RETURN_CODE, AUTHENTICATION_TYPE,
       USERHOST, OBJECT_NAME, SQL_TEXT
FROM   UNIFIED_AUDIT_TRAIL
WHERE  EVENT_TIMESTAMP >= CAST(SYSTIMESTAMP AS TIMESTAMP) - NUMTODSINTERVAL(:m, 'MINUTE')
  AND (ACTION_NAME IN ('LOGON', 'ALTER USER')
       OR (ACTION_NAME = 'SELECT'
           AND (OBJECT_NAME IN ('USER$', 'USER_HISTORY$', 'LINK$') OR UPPER(SQL_TEXT) LIKE '%SPARE4%')))
ORDER  BY EVENT_TIMESTAMP"""


def collect_oracle(minutes):
    try:
        import oracledb as drv
    except ImportError:
        import cx_Oracle as drv
    cn = drv.connect(user=os.environ["ORACLE_USER"], password=os.environ["ORACLE_PASSWORD"],
                     dsn=os.environ["ORACLE_DSN"])
    cur = cn.cursor()
    cur.execute("SELECT SYS_CONTEXT('USERENV','DB_NAME') FROM dual")
    source = "Oracle:%s" % cur.fetchone()[0]
    events, found = [], []
    cur.execute(ORA_Q, m=minutes)
    for ts, user, action, rc, auth, host, obj, sql in cur.fetchall():
        auth, sql = str(auth or ""), str(sql or "")
        if action == "LOGON":
            h = re.search(r"HOST=([^)]+)", auth)
            events.append({"time": ts, "user": user, "ip": h.group(1) if h else (host or "-"),
                           "ok": (rc or 0) == 0,
                           "method": "password" if "TYPE=(DATABASE)" in auth.upper() else "other"})
        elif action == "ALTER USER" and "IDENTIFIED" in sql.upper():
            # never store the statement itself - it contains the new password
            found.append(F(T_PERSIST, A_PWCHANGE, "changed_by=%s (ALTER USER ... IDENTIFIED)" % user, source, ts))
        elif action == "SELECT":
            found.append(F(T_CRED, A_DBHASH, "user=%s object=%s query=%s" % (user, obj, one_line(sql)), source, ts))
    cn.close()
    return source, events, found


COLLECTORS = {"linux": collect_linux, "windows": collect_windows,
              "mssql": collect_mssql, "oracle": collect_oracle}


# --------------------------------------------------------------------------- XML
def indent(e, level=0):
    pad = "\n" + level * "  "
    if len(e):
        if not (e.text or "").strip():
            e.text = pad + "  "
        for c in e:
            indent(c, level + 1)
        if not (c.tail or "").strip():
            c.tail = pad
    if level and not (e.tail or "").strip():
        e.tail = pad


def load_root(path):
    if os.path.exists(path) and os.path.getsize(path):
        try:
            return ET.parse(path).getroot()
        except ET.ParseError as ex:                     # never overwrite a file we can't read
            sys.exit("ERROR: %s is not valid XML (%s) - not touching it" % (path, ex))
    return ET.Element("MitreAttacks")


def update_xml(path, findings):
    existed = os.path.exists(path)
    root = load_root(path)
    tactics = {}
    for name in TACTICS:
        t = next((x for x in root.findall("Tactic") if x.get("name") == name), None)
        tactics[name] = t if t is not None else ET.SubElement(root, "Tactic", name=name)

    seen = {(a.get("name"), a.findtext("IOC"), a.findtext("SourceDetected"))
            for t in root.findall("Tactic") for a in t.findall("Attack")}
    added = 0
    for f in sorted(findings, key=lambda x: x["when"]):
        src = "%s | %s" % (f["source"], f["when"].strftime(DATE_FMT))
        key = (f["attack"], f["ioc"], src)
        if key in seen:                                 # same event seen in an earlier run
            continue
        seen.add(key)
        a = ET.SubElement(tactics[f["tactic"]], "Attack", name=f["attack"])
        ET.SubElement(a, "IOC").text = f["ioc"]
        ET.SubElement(a, "SourceDetected").text = src
        added += 1

    if not added and existed:
        return 0
    for t in tactics.values():
        for old in list(t)[:max(len(t) - MAX_PER_TACTIC, 0)]:
            t.remove(old)
    root.set("updated", datetime.now().strftime(DATE_FMT))
    indent(root)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    ET.ElementTree(root).write(tmp, encoding="utf-8", xml_declaration=True)
    os.replace(tmp, path)                               # atomic: UI never reads a half-written file
    return added


# --------------------------------------------------------------------------- state (known IPs per user)
def load_state(path):
    try:
        with open(path) as fh:
            raw = json.load(fh)
        return {s: {u: set(ips) for u, ips in users.items()} for s, users in raw.items()}, False
    except (OSError, ValueError):
        return {}, True


def save_state(path, state):
    raw = {s: {u: sorted(ips) for u, ips in users.items()} for s, users in state.items()}
    with open(path, "w") as fh:
        json.dump(raw, fh)


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xml", default=XML_PATH)
    ap.add_argument("--minutes", type=int, default=60, help="look-back window (default 60)")
    ap.add_argument("--trusted", default="", help="comma-separated trusted IPs/CIDRs/hostnames")
    ap.add_argument("--only", default="auto", help="auto | linux,windows,mssql,oracle")
    ap.add_argument("--source-name", default="",
                    help='label for this machine in <SourceDetected>, e.g. "Linux" or "Prod App ({ip})"; '
                         'default is "Linux:<hostname>"')
    args = ap.parse_args()

    global SOURCE_NAME
    SOURCE_NAME = args.source_name
    set_trusted(TRUSTED + args.trusted.split(","))
    set_trusted([socket.gethostname()])

    if args.only == "auto":
        targets = ["windows" if platform.system() == "Windows" else "linux"]
        if os.environ.get("MSSQL_CONN"):
            targets.append("mssql")
        if os.environ.get("ORACLE_DSN"):
            targets.append("oracle")
    else:
        targets = [x.strip() for x in args.only.split(",") if x.strip()]

    state_path = args.xml + ".state.json"
    state, first_run = load_state(state_path)
    findings = []
    for name in targets:
        if name not in COLLECTORS:
            print("unknown target:", name, file=sys.stderr)
            continue
        try:
            source, events, direct = COLLECTORS[name](args.minutes)
        except Exception as ex:                         # one broken source must not stop the others
            print("[%s] skipped: %s" % (name, ex), file=sys.stderr)
            continue
        baseline = state.setdefault(source, {})
        findings += direct + analyze_logins(events, source, baseline, learn_only=first_run)
        print("[%s] %d login events, %d direct findings" % (name, len(events), len(direct)))

    added = update_xml(args.xml, findings)
    save_state(state_path, state)
    print("%d new attack entries written to %s" % (added, args.xml))


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
RationalVault - MSSQL Database Activity Monitoring (DAM) collector
===================================================================

What it does
  1. --setup : creates a SQL Server Audit (file target), a server audit
               specification (logins, DDL, permission/role changes) and, for
               every monitored database, a database audit specification.
               scope="all" (default) records SELECT (incl. joins), INSERT,
               UPDATE, DELETE and EXECUTE on EVERY object of the database;
               scope="selected" limits it to the schemas/tables you list.
  2. --once / --loop : reads NEW records from the audit files with
               sys.fn_get_audit_file and merges them into the sectioned
               events XML (DDL / DML / SELECT / ...) that the UI reads.

Every run is for one CONTEXT ID (2, 3, 4, ...), passed as the first argument.
Input and output live together in /athinio/system/context/<contextid>/ :
    param_cmd_126.xml        input  (read only)
    dam_events_126.xml       output (events for the UI)
    dam_state_126.json       resume point
    dam_collector_126.log    the script's own log

Usage:
    python3 dam_collector.py 2                    # collect once (mode from param file)
    python3 dam_collector.py 2 --setup            # create the audit objects on SQL Server
    python3 dam_collector.py 2 --print-setup-sql  # print the T-SQL only
    python3 dam_collector.py 2 --once | --loop    # override the mode in the param file
"""

import argparse
import hashlib
import json
import logging
import ntpath
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ROOT_TAG = "DamEvents"

SYSTEM_DIR = "/athinio/system"
CMD_ID = "126"
PARAM_NAME = "param_cmd_%s.xml" % CMD_ID
EVENTS_NAME = "dam_events_%s.xml" % CMD_ID
STATE_NAME = "dam_state_%s.json" % CMD_ID
LOG_NAME = "dam_collector_%s.log" % CMD_ID
CONTEXT_RE = re.compile(r"^[A-Za-z0-9-]+$")

# --------------------------------------------------------------------------
# Paths / logging
# --------------------------------------------------------------------------


def setup_logging(log_file, ctx=""):
    handlers = [logging.StreamHandler(sys.stdout)]
    try:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    except OSError:
        pass
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [ctx " + ctx + "] [%(levelname)s] %(message)s",
        handlers=handlers,
    )


# --------------------------------------------------------------------------
# Config (XML)
# --------------------------------------------------------------------------


def _txt(node, path, default=""):
    el = node.find(path)
    if el is None or el.text is None:
        return default
    return el.text.strip()


def load_config(path, ctx):
    root = ET.parse(path).getroot()
    base = os.path.dirname(os.path.abspath(path))

    def rel(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    cfg = {
        "server": _txt(root, "Connection/Server", "localhost"),
        "driver": _txt(root, "Connection/Driver", "ODBC Driver 18 for SQL Server"),
        "port": _txt(root, "Connection/Port", "1433"),
        "auth": _txt(root, "Connection/Auth", "").lower(),
        "username": _txt(root, "Connection/Username"),
        "password": os.environ.get("DAM_DB_PASSWORD") or _txt(root, "Connection/Password"),
        "trust_cert": _txt(root, "Connection/TrustServerCertificate", "yes"),
        "audit_name": _txt(root, "Audit/Name", "RV_DAM_Audit_" + ctx),
        "audit_path": _txt(root, "Audit/FilePath", ""),
        "max_size_mb": int(_txt(root, "Audit/MaxSizeMB", "100")),
        "max_files": int(_txt(root, "Audit/MaxRolloverFiles", "20")),
        "xml_file": rel(_txt(root, "Output/XmlFile", EVENTS_NAME)),
        "state_file": rel(_txt(root, "Output/StateFile", STATE_NAME)),
        "log_file": rel(_txt(root, "Output/LogFile", LOG_NAME)),
        "rotate_mb": int(_txt(root, "Output/RotateAtMB", "50")),
        "mode": _txt(root, "Run/Mode", "once").lower(),
        "include_statement": _txt(root, "Output/IncludeStatement", "dml").lower(),
        "max_stmt": int(_txt(root, "Output/MaxStatementChars", "2000")),
        "include_system": _txt(root, "Collect/IncludeSystemObjects", "no").lower() in ("yes", "true", "1"),
        "all_databases": _txt(root, "Monitored/AllDatabases", "no").lower() in ("yes", "true", "1"),
        "batch": int(_txt(root, "Collect/BatchSize", "5000")),
        "interval": int(_txt(root, "Collect/IntervalSeconds", "30")),
        "lookback_h": int(_txt(root, "Collect/InitialLookbackHours", "24")),
        "databases": [],
    }
    for db in root.findall("Monitored/Database"):
        dml = [e.text.strip() for e in db.findall("DmlSchemas/Schema") if e.text]
        sel = [e.text.strip() for e in db.findall("SelectSchemas/Schema") if e.text]
        sens = [e.text.strip() for e in db.findall("SensitiveTables/Table") if e.text]
        scope = (db.get("scope") or "").lower()
        if scope not in ("all", "selected"):
            scope = "selected" if (dml or sel or sens) else "all"
        cfg["databases"].append(
            {"name": db.get("name"), "scope": scope, "dml_schemas": dml, "select_schemas": sel, "sensitive": sens}
        )
    if not cfg["auth"]:
        cfg["auth"] = "sql" if cfg["username"] else "windows"

    missing = []
    if not _txt(root, "Connection/Server"):
        missing.append("Connection/Server")
    if cfg["auth"] == "sql" and not cfg["username"]:
        missing.append("Connection/Username")
    if cfg["auth"] == "sql" and not cfg["password"]:
        missing.append("Connection/Password (or DAM_DB_PASSWORD env var)")
    if not cfg["databases"] and not cfg["all_databases"]:
        missing.append("Monitored/Database (or Monitored/AllDatabases = yes)")
    if missing:
        sys.exit("Missing required input(s) in %s: %s" % (path, ", ".join(missing)))
    return cfg


# --------------------------------------------------------------------------
# DB connection
# --------------------------------------------------------------------------


def connect(cfg, database=None, autocommit=False):
    import pyodbc  # imported lazily so the XML logic can be tested without it

    parts = [
        "DRIVER={%s}" % cfg["driver"],
        "SERVER=%s" % (cfg["server"] + ("," + cfg["port"] if cfg["port"] else "")),
        "TrustServerCertificate=%s" % cfg["trust_cert"],
    ]
    if database:
        parts.append("DATABASE=%s" % database)
    if cfg["auth"] == "sql":
        parts.append("UID=%s" % cfg["username"])
        parts.append("PWD=%s" % cfg["password"])
    else:
        parts.append("Trusted_Connection=yes")
    return pyodbc.connect(";".join(parts), autocommit=autocommit, timeout=15)


# --------------------------------------------------------------------------
# Setup: SQL Server Audit objects
# --------------------------------------------------------------------------


def resolve_audit_path(cfg):
    """Fill cfg['audit_path'] when the param file leaves it empty.

    1. If the audit already exists, use the folder SQL Server really writes to.
    2. Otherwise use SQL Server's own Log folder (where ERRORLOG lives), where
       the service account already has write permission. Falls back to the
       default database-log folder only if that cannot be read.
    """
    if cfg["audit_path"]:
        return
    conn = connect(cfg, database="master", autocommit=True)
    try:
        cur = conn.cursor()
        cur.execute("SELECT audit_file_path FROM sys.dm_server_audit_status WHERE name = ?", cfg["audit_name"])
        row = cur.fetchone()
        path = ntpath.dirname(row[0]) if row and row[0] else ""
        if not path:
            # Folder holding ERRORLOG (the instance's own Log folder)
            cur.execute("SELECT CAST(SERVERPROPERTY('ErrorLogFileName') AS nvarchar(512))")
            row = cur.fetchone()
            path = ntpath.dirname(row[0]) if row and row[0] else ""
        if not path:
            cur.execute("SELECT CAST(SERVERPROPERTY('InstanceDefaultLogPath') AS nvarchar(512))")
            row = cur.fetchone()
            path = (row[0] or "") if row else ""
    finally:
        conn.close()
    if not path:
        sys.exit("Could not detect an audit folder; set Audit/FilePath in the param file.")
    cfg["audit_path"] = path.rstrip("\\")
    logging.getLogger("setup").info("Using audit folder on the SQL Server host: %s", cfg["audit_path"])


def resolve_databases(cfg):
    """With <AllDatabases>yes</AllDatabases>, add every online, writable user database."""
    if not cfg["all_databases"]:
        return
    conn = connect(cfg, database="master", autocommit=True)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sys.databases WHERE database_id > 4 AND state_desc = 'ONLINE' "
            "AND source_database_id IS NULL AND is_read_only = 0 AND HAS_DBACCESS(name) = 1 ORDER BY name"
        )
        found = [r[0] for r in cur.fetchall()]
    finally:
        conn.close()
    have = set(d["name"] for d in cfg["databases"])
    for name in found:
        if name not in have:
            cfg["databases"].append(
                {"name": name, "scope": "all", "dml_schemas": [], "select_schemas": [], "sensitive": []}
            )
    cfg["all_databases"] = False
    logging.getLogger("setup").info("Monitoring %d database(s): %s", len(cfg["databases"]),
                                    ", ".join(d["name"] for d in cfg["databases"]))


def qn(name):
    """Quote a SQL identifier."""
    return "[" + name.replace("]", "]]") + "]"


def qs(value):
    """Quote a SQL string literal."""
    return "N'" + value.replace("'", "''") + "'"


def split_table(full):
    if "." in full:
        schema, table = full.split(".", 1)
    else:
        schema, table = "dbo", full
    return schema.strip("[]"), table.strip("[]")


def server_setup_sql(cfg):
    a = cfg["audit_name"]
    spec = a + "_Server_Spec"
    path = cfg["audit_path"].rstrip("\\") + "\\"
    return [
        # 1) Server audit (file target). Created only if missing.
        f"""IF NOT EXISTS (SELECT 1 FROM sys.server_audits WHERE name = {qs(a)})
BEGIN
    CREATE SERVER AUDIT {qn(a)}
    TO FILE (FILEPATH = {qs(path)}, MAXSIZE = {cfg['max_size_mb']} MB,
             MAX_ROLLOVER_FILES = {cfg['max_files']}, RESERVE_DISK_SPACE = OFF)
    WITH (QUEUE_DELAY = 1000, ON_FAILURE = CONTINUE);
END""",
        # 2) Server audit specification: recreated on every --setup.
        f"""IF EXISTS (SELECT 1 FROM sys.server_audit_specifications WHERE name = {qs(spec)})
BEGIN
    ALTER SERVER AUDIT SPECIFICATION {qn(spec)} WITH (STATE = OFF);
    DROP SERVER AUDIT SPECIFICATION {qn(spec)};
END""",
        f"""CREATE SERVER AUDIT SPECIFICATION {qn(spec)}
FOR SERVER AUDIT {qn(a)}
    ADD (FAILED_LOGIN_GROUP),
    ADD (SUCCESSFUL_LOGIN_GROUP),
    ADD (SERVER_ROLE_MEMBER_CHANGE_GROUP),
    ADD (SERVER_PERMISSION_CHANGE_GROUP),
    ADD (SERVER_OBJECT_PERMISSION_CHANGE_GROUP),
    ADD (SERVER_PRINCIPAL_CHANGE_GROUP),
    ADD (SERVER_OBJECT_CHANGE_GROUP),
    ADD (DATABASE_CHANGE_GROUP),
    ADD (DATABASE_OBJECT_CHANGE_GROUP),
    ADD (SCHEMA_OBJECT_CHANGE_GROUP),
    ADD (DATABASE_PRINCIPAL_CHANGE_GROUP),
    ADD (DATABASE_ROLE_MEMBER_CHANGE_GROUP),
    ADD (DATABASE_PERMISSION_CHANGE_GROUP),
    ADD (DATABASE_OBJECT_PERMISSION_CHANGE_GROUP),
    ADD (SCHEMA_OBJECT_PERMISSION_CHANGE_GROUP)
WITH (STATE = ON);""",
        # 3) Turn the audit on.
        f"""IF EXISTS (SELECT 1 FROM sys.server_audits WHERE name = {qs(a)} AND is_state_enabled = 0)
    ALTER SERVER AUDIT {qn(a)} WITH (STATE = ON);""",
    ]


def database_setup_sql(cfg, db):
    a = cfg["audit_name"]
    spec = a + "_DB_Spec"
    items = []
    if db.get("scope", "selected") == "all":
        # every object in the database: SELECT (joins included), DML and stored procedures
        items.append(f"ADD (SELECT, INSERT, UPDATE, DELETE, EXECUTE ON DATABASE::{qn(db['name'])} BY [public])")
    else:
        for schema in db["dml_schemas"]:
            items.append(f"ADD (INSERT, UPDATE, DELETE ON SCHEMA::{qn(schema)} BY [public])")
        for schema in db.get("select_schemas", []):
            items.append(f"ADD (SELECT ON SCHEMA::{qn(schema)} BY [public])")
        for t in db["sensitive"]:
            s, n = split_table(t)
            items.append(f"ADD (SELECT ON OBJECT::{qn(s)}.{qn(n)} BY [public])")
    drop = f"""IF EXISTS (SELECT 1 FROM sys.database_audit_specifications WHERE name = {qs(spec)})
BEGIN
    ALTER DATABASE AUDIT SPECIFICATION {qn(spec)} WITH (STATE = OFF);
    DROP DATABASE AUDIT SPECIFICATION {qn(spec)};
END"""
    if not items:
        return [drop]
    create = (
        f"CREATE DATABASE AUDIT SPECIFICATION {qn(spec)}\n"
        f"FOR SERVER AUDIT {qn(a)}\n    " + ",\n    ".join(items) + "\nWITH (STATE = ON);"
    )
    return [drop, create]


def print_setup_sql(cfg):
    try:
        resolve_audit_path(cfg)
    except Exception:
        cfg["audit_path"] = cfg["audit_path"] or r"<SQL Server default Log folder>"
    try:
        resolve_databases(cfg)
    except Exception:
        pass
    print("-- ===== SERVER LEVEL (run in master) =====")
    for s in server_setup_sql(cfg):
        print(s + "\nGO")
    for db in cfg["databases"]:
        print("\n-- ===== DATABASE: %s =====" % db["name"])
        print("USE %s;\nGO" % qn(db["name"]))
        for s in database_setup_sql(cfg, db):
            print(s + "\nGO")


def run_setup(cfg):
    log = logging.getLogger("setup")
    resolve_audit_path(cfg)
    resolve_databases(cfg)
    conn = connect(cfg, database="master", autocommit=True)
    cur = conn.cursor()
    for stmt in server_setup_sql(cfg):
        cur.execute(stmt)
    log.info("Server audit and server audit specification are in place.")
    conn.close()

    failed = []
    for db in cfg["databases"]:
        try:
            c = connect(cfg, database=db["name"], autocommit=True)
            cu = c.cursor()
            for stmt in database_setup_sql(cfg, db):
                cu.execute(stmt)
            c.close()
            log.info("Database audit specification applied for %s.", db["name"])
        except Exception as exc:
            failed.append(db["name"])
            log.error("Could not set up database %s (does it exist, and can the login open it?): %s", db["name"], exc)
    if failed:
        sys.exit("Setup incomplete. Fix these databases and run --setup again: " + ", ".join(failed))
    log.info(
        "Setup complete. Audit files are written to %s on the SQL Server host.",
        cfg["audit_path"],
    )


# --------------------------------------------------------------------------
# Event classification
# --------------------------------------------------------------------------

# action_id -> readable name, used when the name lookup returns nothing.
ACTION_FALLBACK = {
    "LGIS": "LOGIN SUCCEEDED",
    "LGIF": "LOGIN FAILED",
    "LGO": "LOGOUT",
    "SL": "SELECT",
    "IN": "INSERT",
    "UP": "UPDATE",
    "DL": "DELETE",
    "EX": "EXECUTE",
    "CR": "CREATE",
    "AL": "ALTER",
    "DR": "DROP",
    "G": "GRANT",
    "D": "DENY",
    "R": "REVOKE",
    "APRL": "ADD MEMBER",
    "DPRL": "DROP MEMBER",
}


def classify(action_id, action_name):
    n = (action_name or "").upper().strip()
    a = (action_id or "").strip().upper()
    if n.startswith("LOGIN") or a in ("LGIS", "LGIF"):
        return "LOGIN"
    if n in ("ADD MEMBER", "DROP MEMBER") or a in ("APRL", "DPRL"):
        return "PERMISSION"
    if n.startswith(("GRANT", "DENY", "REVOKE")) or a in ("G", "GWG", "D", "DWG", "R", "RWG"):
        return "PERMISSION"
    if n.startswith(("CREATE", "ALTER", "DROP")) or "OWNERSHIP" in n or a in ("CR", "AL", "DR"):
        return "DDL"
    if n in ("INSERT", "UPDATE", "DELETE") or a in ("IN", "UP", "DL"):
        return "DML"
    if n == "SELECT" or a == "SL":
        return "SELECT"
    if n == "EXECUTE" or a == "EX":
        return "EXECUTE"
    return "OTHER"


# --------------------------------------------------------------------------
# XML helpers
# --------------------------------------------------------------------------

_BAD_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def clean(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.hex()
    return _BAD_XML.sub("", str(value))


def iso(dt):
    if isinstance(dt, datetime):
        return dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    return clean(dt)


def _hex(v):
    if isinstance(v, (bytes, bytearray)):
        return bytes(v).hex()
    return clean(v)


def event_key(row):
    """Unique key for one audit record.

    file+offset alone is NOT unique (many records share one write buffer), so
    the record's own sequence_group_id is part of the key.
    """
    base = ntpath.basename(clean(row.get("file_name"))) or "f"
    return "%s:%s:%s:%s:%s:%s" % (
        base,
        row.get("audit_file_offset"),
        _hex(row.get("sequence_group_id")),
        row.get("sequence_number"),
        row.get("session_id"),
        iso(row.get("event_time")),
    )


JOIN_RE = re.compile(r"\bJOIN\b", re.I)
DATA_CATEGORIES = ("SELECT", "DML", "EXECUTE")


def build_event(row, cfg=None):
    action_id = clean(row.get("action_id")).strip()
    action = clean(row.get("action_name")) or ACTION_FALLBACK.get(action_id, action_id)
    category = classify(action_id, action)
    if re.match(r"\s*TRUNCATE\s+TABLE\b", clean(row.get("statement")), re.I):
        category, action = "DDL", "TRUNCATE"
    key = event_key(row)
    ev = ET.Element("Event", {"id": hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]})

    def add(tag, val):
        ET.SubElement(ev, tag).text = clean(val)

    add("EventTime", iso(row.get("event_time")))
    add("Category", category)
    add("Action", action)
    add("ActionId", action_id)
    add("Succeeded", 1 if row.get("succeeded") else 0)
    add("Server", row.get("server_instance_name"))
    add("Database", row.get("database_name"))
    add("Schema", row.get("schema_name"))
    add("Object", row.get("object_name"))
    add("Principal", row.get("server_principal_name"))
    stmt = clean(row.get("statement"))
    if category in DATA_CATEGORIES:
        add("IsJoin", 1 if JOIN_RE.search(stmt) else 0)
    mode = (cfg or {}).get("include_statement", "none")
    if mode == "all" or (mode in ("dml", "select-dml") and category in DATA_CATEGORIES):
        limit = (cfg or {}).get("max_stmt", 0)
        add("Statement", stmt[:limit] + "..." if limit and len(stmt) > limit else stmt)
    return ev


SECTION_ORDER = ["DDL", "DML", "SELECT", "EXECUTE", "PERMISSION", "LOGIN", "OTHER"]
GROUP_ORDER = {
    "DDL": ["CREATE", "ALTER", "DROP", "TRUNCATE"],
    "DML": ["INSERT", "UPDATE", "DELETE"],
    "SELECT": ["SELECT"],
    "EXECUTE": ["EXECUTE"],
    "PERMISSION": ["GRANT", "DENY", "REVOKE", "ADD MEMBER", "DROP MEMBER"],
    "LOGIN": ["LOGIN SUCCEEDED", "LOGIN FAILED"],
}


def _indent(elem, level=0):
    """Pretty-print helper (ET.indent only exists in Python 3.9+)."""
    pad = "\n" + level * "  "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = pad + "  "
        child = None
        for child in elem:
            _indent(child, level + 1)
        if child is not None and (not child.tail or not child.tail.strip()):
            child.tail = pad
    if level and (not elem.tail or not elem.tail.strip()):
        elem.tail = pad


def _load_existing(xml_path):
    """All <Event> nodes already in the file (works for flat or sectioned files)."""
    if not os.path.exists(xml_path) or os.path.getsize(xml_path) == 0:
        return []
    try:
        return list(ET.parse(xml_path).getroot().iter("Event"))
    except ET.ParseError:
        bad = "%s.corrupt_%s" % (xml_path, datetime.now().strftime("%Y%m%d%H%M%S"))
        os.replace(xml_path, bad)
        logging.error("Existing XML could not be parsed; moved to %s and starting a new file", bad)
        return []


def append_events(xml_path, events, rotate_mb):
    """Add events to the sectioned XML file.

    Layout:  <DamEvents> <Summary/> <Section name="DDL"> <Group name="DROP"> <Event/>...
    The file is rebuilt and swapped in atomically (temp file + rename), so the UI
    never reads a half-written file. When it exceeds rotate_mb it is renamed with a
    timestamp and a fresh one is started.
    """
    if not events:
        return
    os.makedirs(os.path.dirname(os.path.abspath(xml_path)), exist_ok=True)

    if os.path.exists(xml_path) and os.path.getsize(xml_path) > rotate_mb * 1024 * 1024:
        stamp = datetime.now().strftime("%Y%m%d%H%M%S")
        root_name, ext = os.path.splitext(xml_path)
        os.replace(xml_path, "%s_%s%s" % (root_name, stamp, ext))
        logging.info("Rotated XML to %s_%s%s", root_name, stamp, ext)

    unique, seen = [], set()
    for e in _load_existing(xml_path) + list(events):
        eid = e.get("id")
        if eid in seen:
            continue
        seen.add(eid)
        unique.append(e)

    groups = {}
    for e in unique:
        cat = (e.findtext("Category") or "OTHER").upper()
        if cat not in SECTION_ORDER:
            cat = "OTHER"
        act = (e.findtext("Action") or "UNKNOWN").upper()
        groups.setdefault(cat, {}).setdefault(act, []).append(e)

    root = ET.Element(ROOT_TAG, {"generated": iso(datetime.now(timezone.utc)), "total": str(len(unique))})
    summary = ET.SubElement(root, "Summary")
    sections = []
    for cat in SECTION_ORDER:
        acts = groups.get(cat, {})
        order = GROUP_ORDER.get(cat, [])
        names = [a for a in order if a in acts] + sorted(a for a in acts if a not in order)
        total = sum(len(v) for v in acts.values())
        ET.SubElement(summary, "Item", {"section": cat, "count": str(total)})
        sec = ET.Element("Section", {"name": cat, "count": str(total)})
        for name in names:
            evs = sorted(
                acts[name],
                key=lambda x: (x.findtext("EventTime") or "", x.get("id") or ""),
                reverse=True,  # newest first
            )
            ET.SubElement(summary, "Item", {"section": cat, "group": name, "count": str(len(evs))})
            grp = ET.SubElement(sec, "Group", {"name": name, "count": str(len(evs))})
            for e in evs:
                grp.append(e)
        sections.append(sec)
    for sec in sections:
        root.append(sec)

    _indent(root)
    tmp = xml_path + ".tmp"
    with open(tmp, "wb") as f:
        ET.ElementTree(root).write(f, encoding="utf-8", xml_declaration=True)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.chmod(tmp, 0o644)  # let the UI (Apache/PHP) read it
    except OSError:
        pass
    os.replace(tmp, xml_path)


# --------------------------------------------------------------------------
# State (resume point)
# --------------------------------------------------------------------------


def load_state(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    tmp = path + ".tmp"
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)


# --------------------------------------------------------------------------
# Collect
# --------------------------------------------------------------------------

AUDIT_QUERY = """
SELECT TOP ({batch}) f.*, a.name AS action_name
FROM sys.fn_get_audit_file(?, DEFAULT, DEFAULT) AS f
LEFT JOIN (SELECT action_id, MIN(name) AS name
           FROM sys.dm_audit_actions GROUP BY action_id) AS a
       ON a.action_id = f.action_id
WHERE f.event_time >= CAST(? AS datetime2)
ORDER BY f.event_time, f.sequence_number
"""


def collect_once(cfg):
    """Return the number of NEW events written during this run."""
    log = logging.getLogger("collect")
    state = load_state(cfg["state_file"])

    if state.get("last_event_time"):
        since = state["last_event_time"]
        seen = set(state.get("seen_keys", []))
    else:
        if cfg["lookback_h"] > 0:
            start = datetime.now(timezone.utc) - timedelta(hours=cfg["lookback_h"])
            since = start.strftime("%Y-%m-%d %H:%M:%S.%f")
        else:
            since = "1900-01-01 00:00:00.000000"
        seen = set()

    resolve_audit_path(cfg)
    pattern = cfg["audit_path"].rstrip("\\") + "\\" + cfg["audit_name"] + "_*.sqlaudit"
    conn = connect(cfg, database="master")
    try:
        cur = conn.cursor()
        cur.execute(AUDIT_QUERY.format(batch=int(cfg["batch"])), pattern, since)
        cols = [c[0].lower() for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        conn.close()

    new_events, last_time, last_keys, skipped = [], since, set(seen), 0
    for row in rows:
        key = event_key(row)
        t = row.get("event_time")
        t_str = t.strftime("%Y-%m-%d %H:%M:%S.%f") if isinstance(t, datetime) else str(t)
        if key in seen:
            continue
        # advance the bookmark for every record, including ones we skip below,
        # otherwise a batch made only of skipped records would never move on
        if t_str != last_time:
            last_time, last_keys = t_str, set()
        last_keys.add(key)
        ev = build_event(row, cfg)
        if (
            not cfg["include_system"]
            and ev.findtext("Category") in DATA_CATEGORIES
            and clean(row.get("schema_name")).lower() in ("sys", "information_schema")
        ):
            skipped += 1  # catalog-view lookups (SSMS, drivers) - not user data
            continue
        new_events.append(ev)

    # Write the XML first, then advance the state: a crash between the two
    # causes a re-read (duplicates are blocked by seen_keys) and never a loss.
    append_events(cfg["xml_file"], new_events, cfg["rotate_mb"])
    save_state(cfg["state_file"], {"last_event_time": last_time, "seen_keys": sorted(last_keys)})
    if skipped:
        log.info("Skipped %d system-object event(s) (sys / INFORMATION_SCHEMA)", skipped)
    if new_events:
        log.info("Wrote %d new event(s) to %s", len(new_events), cfg["xml_file"])
    return len(new_events)


def run_loop(cfg):
    log = logging.getLogger("loop")
    while True:
        try:
            n = collect_once(cfg)
            if n >= cfg["batch"]:  # more waiting, drain without sleeping
                continue
        except Exception as exc:  # keep the agent alive on transient errors
            log.error("Collect failed: %s", exc)
        time.sleep(cfg["interval"])


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser(description="RationalVault MSSQL DAM collector")
    ap.add_argument("context_id", help="context id (2, 3, 4, ...); files live in %s/context/<context_id>/" % SYSTEM_DIR)
    ap.add_argument("--system-dir", default=SYSTEM_DIR, help=argparse.SUPPRESS)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--setup", action="store_true", help="create/refresh audit objects on SQL Server")
    g.add_argument("--print-setup-sql", action="store_true", help="print the T-SQL instead of running it")
    g.add_argument("--once", action="store_true", help="collect new events once and exit")
    g.add_argument("--loop", action="store_true", help="collect continuously")
    args = ap.parse_args()

    ctx = args.context_id
    if not CONTEXT_RE.match(ctx):
        sys.exit("Invalid context id %r (letters, digits and '-' only)" % ctx)
    param = os.path.join(args.system_dir, "context", ctx, PARAM_NAME)
    if not os.path.isfile(param):
        sys.exit("Param file not found: %s" % param)

    cfg = load_config(param, ctx)
    setup_logging(cfg["log_file"], ctx)

    if args.print_setup_sql:
        print_setup_sql(cfg)
    elif args.setup:
        run_setup(cfg)
    elif args.loop or (not args.once and cfg["mode"] == "loop"):
        run_loop(cfg)
    else:
        collect_once(cfg)


if __name__ == "__main__":
    main()
# rv_ext_scan.py  --  extended rule-based scan, shared by
#   rv_log_analysis_lincas.py and rv_log_analysis_winsql.py
# Place next to the scripts (/rationalVault/bin/). Python 2.7 / 3 compatible.
#
# Usage from the scripts' main(), right after analyse_log_files(...):
#   rv_ext_scan.run_extended_scan(base_path, hierarchy_path, error_log_xml_path,
#                                 write_to_xml2, log_message)
#
# base_path      = first script argument  (/rationalVault/data/$compID/$custID) -> rules_xml
# hierarchy_path = second script argument ($rootpath) -> logs, lock, state, <product>_analysis.xml
#
# Every finding (customer message) goes to BOTH
#   <base_path>/ErrLogFile.xml   (same structure LogScanning-lin.py uses)
#   <base_path>/ErrorLogs.xml    (via the script's write_to_xml2)
# If the rule has a <product> tag, the technical record also goes to
# <hierarchy_path>/<product>_analysis.xml  (e.g. windows_analysis.xml).

import os
import re
import json
import time
import fnmatch
import collections
import fcntl
import glob
import hashlib
import xml.etree.ElementTree as ET
from datetime import datetime

EXT_REPEAT_HOURS = 6        # same finding is not alerted again within this time

_EXT_BAD_XML = re.compile(u"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_LOG = [None]               # set by run_extended_scan to the host script's log_message


def ext_txt(v):
    """Clean text (unicode on py2, str on py3), safe for XML."""
    if v is None:
        return u""
    if isinstance(v, bytes):
        v = v.decode("utf-8", "replace")
    else:
        try:
            v = unicode(v)              # python 2
        except NameError:
            v = str(v)                  # python 3
    return _EXT_BAD_XML.sub(u"", v)


def ext_ascii(v):
    """ASCII-only unicode. py2.7: write_to_xml2 uses str.format(), which raises on
    non-ASCII unicode, so everything handed to it is ASCII ('?' replaces the rest)."""
    return ext_txt(v).encode("ascii", "replace").decode("ascii")


def ext_log(msg):
    text = ext_ascii(msg)
    if _LOG[0]:
        _LOG[0](text)
    else:
        print(text)


def ext_load_rules(rules_xml):
    """Every child tag starting with 'Rule' is a rule. Numbering does not matter."""
    rules = []
    if not os.path.isfile(rules_xml):
        return rules
    try:
        root = ET.parse(rules_xml).getroot()
        for r in root:
            if not r.tag.startswith("Rule"):
                continue
            g = lambda tag, d="": (r.findtext(tag) or d).strip()
            try:
                rules.append({
                    "key": g("key", r.tag), "severity": g("severity", "medium"),
                    # product -> file name part: lowercase letters/digits/_ only
                    "product": re.sub(r"[^a-z0-9_]", "", g("product").lower()),
                    "logs": g("logs", "*").split(), "regex": re.compile(g("regex"), re.I),
                    "threshold": int(g("threshold", "1")), "extract": g("extract"),
                    "what": g("what", "{n} matching events were found."),
                    "risk": g("risk"), "todo": g("todo"),
                })
            except Exception as e:
                ext_log("ERROR : EXT rule %s skipped: %s" % (r.tag, e))
    except Exception as e:
        ext_log("ERROR : EXT rules load failed: %s" % e)
    return rules


def ext_state_load(path):
    try:
        with open(path) as f:
            st = json.load(f)
        st.setdefault("offsets", {})
        st.setdefault("reported", {})
        return st
    except Exception:
        return {"offsets": {}, "reported": {}}


def ext_state_save(path, st):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f)
    os.rename(tmp, path)


def ext_context_logs(hierarchy_path):
    """Live collector logs of this context: <hierarchy_path>/var/log/context/<id>/
    <id> = 3rd path segment of hierarchy_path (/rationalVault/data/<id>/...); falls back to any id.
    Takes  *.log  and rotated  *.log_<number>  (e.g. x.log_342) modified in the last 3 days."""
    root = hierarchy_path.rstrip("/")
    parts = root.strip("/").split("/")
    ctx = parts[2] if len(parts) > 2 and parts[2].isdigit() else "*"
    base = root + "/var/log/context/" + ctx
    files = set(glob.glob(base + "/*.log"))
    cutoff = time.time() - 3 * 86400
    for p in glob.glob(base + "/*.log_*"):
        if re.search(r"\.log_[0-9]+$", p) and os.path.getmtime(p) >= cutoff:
            files.add(p)
    return sorted(files)


def ext_log_match(path, globs):
    """Match on file NAME. A pattern starting with ! excludes."""
    base = os.path.basename(path)
    pos = [g for g in globs if not g.startswith("!")]
    neg = [g[1:] for g in globs if g.startswith("!")]
    if any(fnmatch.fnmatch(base, g) for g in neg):
        return False
    return any(fnmatch.fnmatch(base, g) for g in pos) if pos else True


def ext_head(f, n):
    f.seek(0)
    return hashlib.md5(f.read(n)).hexdigest()


def ext_read_new_lines(path, st):
    """Only lines added since last run. Position is remembered per file identity
    (device:inode + hash of the first bytes), not per name, so a log renamed by rotation
    (x.log -> x.log_343) continues where it stopped; truncated/replaced files restart at 0."""
    sb = os.stat(path)
    key = "%d:%d" % (sb.st_dev, sb.st_ino)
    old = st["offsets"].get(key) or st["offsets"].get(path) or {}
    off = old.get("off", 0)
    if old.get("ino") and old.get("ino") != sb.st_ino:      # legacy state format
        off = 0
    with open(path, "rb") as f:
        if off and (sb.st_size < off or
                    (old.get("head") and old["head"] != ext_head(f, min(128, off)))):
            off = 0
        f.seek(off)
        data = f.read()
        cut = data.rfind(b"\n") + 1         # complete lines only
        new_off = off + cut
        head = ext_head(f, min(128, new_off)) if new_off else ""
    st["offsets"].pop(path, None)
    st["offsets"][key] = {"off": new_off, "head": head, "path": path, "t": int(time.time())}
    return data[:cut].decode("utf-8", "replace").splitlines()


def ext_scan(lines, rule):
    n, tops, example = 0, collections.Counter(), None
    ex = re.compile(rule["extract"], re.I) if rule["extract"] else None
    for line in lines:
        if rule["regex"].search(line):
            n += 1
            if example is None:
                example = line.strip()[:250]
            if ex:
                m = ex.search(line)
                if m:
                    tops[m.group(1)] += 1
    top, topn = tops.most_common(1)[0] if tops else (None, 0)
    return n, top, topn, example


def ext_fill(text, n, top):
    return text.replace("{n}", str(n)).replace("{top}", ext_txt(top) or "an unknown source")


def ext_business_message(r, n, top):
    """What the customer sees: what happened + why it matters + what to do."""
    parts = [ext_fill(r["what"], n, top), ext_fill(r["risk"], n, top), ext_fill(r["todo"], n, top)]
    return u" ".join(ext_txt(p).strip() for p in parts if p and p.strip())


def ext_append_product_xml(hierarchy_path, product, recs):
    """Append technical records to <hierarchy_path>/<product>_analysis.xml.
    Same layout as the other error XMLs (log_tag / NoOfErrorEntries / err_details_N).
    Raises on failure so the caller does not save state (next run retries)."""
    path = os.path.join(hierarchy_path, product + "_analysis.xml")
    root = None
    if os.path.isfile(path):
        try:
            root = ET.parse(path).getroot()
            int(root.find("NoOfErrorEntries").text)
        except Exception:
            bad = "%s.corrupt.%d" % (path, int(time.time()))
            os.rename(path, bad)
            ext_log("ERROR : EXT %s unreadable, moved to %s and recreated" % (path, bad))
            root = None
    if root is None:
        root = ET.Element("log_tag")
        ET.SubElement(root, "NoOfErrorEntries").text = "0"

    count_elem = root.find("NoOfErrorEntries")
    count = int(count_elem.text)
    for rec in recs:
        count += 1
        d = ET.SubElement(root, "err_details_%d" % count)
        for tag, val in (("date", rec["date"]),
                         ("rule_key", rec["key"]),
                         ("severity", rec["severity"]),
                         ("count", rec["count"]),
                         ("top_source", rec["top"] or "unknown"),
                         ("example", rec["example"]),
                         ("error", rec["msg"]),
                         ("log_name", rec["log"]),
                         ("product", rec["product"]),
                         ("sys_path", hierarchy_path)):
            ET.SubElement(d, tag).text = ext_ascii(val)
    count_elem.text = str(count)

    tmp = path + ".tmp"
    ET.ElementTree(root).write(tmp, encoding="UTF-8", xml_declaration=True)
    os.rename(tmp, path)


def ext_prodid(hierarchy_path):
    """Same rule the rv scripts use: 6th path segment of hierarchy_path."""
    parts = hierarchy_path.strip("/").split("/")
    return parts[5] if len(parts) >= 6 else ""


def ext_append_errlogfile(base_path, hierarchy_path, recs):
    """Append the customer messages to <base_path>/ErrLogFile.xml in the structure
    LogScanning-lin.py uses (err_details_N: date, error, log, product).
    NoOfEntriesProcessed is never touched (it belongs to whatever consumes the file).
    Raises on failure so the caller does not save state (next run retries)."""
    path = os.path.join(base_path, "ErrLogFile.xml")
    if os.path.isfile(path):
        tree = ET.parse(path)
        root = tree.getroot()
    else:
        root = ET.Element("log_tag")
        ET.SubElement(root, "NoOfErrorEntries").text = "0"
        ET.SubElement(root, "NoOfEntriesProcessed").text = "0"
        tree = ET.ElementTree(root)

    count_elem = root.find("NoOfErrorEntries")
    if count_elem is None:
        count_elem = ET.SubElement(root, "NoOfErrorEntries")
        count_elem.text = "0"
    count = int(count_elem.text)
    prodid = ext_prodid(hierarchy_path)
    for rec in recs:
        count += 1
        d = ET.SubElement(root, "err_details_%d" % count)
        for tag, val in (("date", rec["date"]), ("error", rec["msg"]),
                         ("log", rec["log"]), ("product", prodid)):
            ET.SubElement(d, tag).text = ext_ascii(val)
    count_elem.text = str(count)

    tmp = path + ".ext.tmp"
    tree.write(tmp, encoding="UTF-8", xml_declaration=True)
    os.rename(tmp, path)


def run_extended_scan(base_path, hierarchy_path, error_log_xml_path, write_fn, log_fn):
    """
    base_path           first script argument (contains rules_xml)
    hierarchy_path      second script argument (logs, lock, state, <product>_analysis.xml)
    error_log_xml_path  ErrorLogs.xml
    write_fn            the host script's write_to_xml2(output_xml, {msg: {date, log_file}}, name)
    log_fn              the host script's log_message
    Never raises: failures are logged and the existing scan is unaffected.
    """
    _LOG[0] = log_fn
    lockf = None
    try:
        rules = ext_load_rules(os.path.join(base_path, "rules_xml"))
        if not rules:
            ext_log("INFO : EXT no rules configured, extended scan skipped")
            return

        # lock + state are per context (hierarchy_path); rules are shared (base_path)
        lockf = open(os.path.join(hierarchy_path, "ext.lock"), "w")
        try:
            fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (IOError, OSError):
            ext_log("INFO : EXT another extended scan is running, skipped")
            return

        statef = os.path.join(hierarchy_path, "ext_state.json")
        st = ext_state_load(statef)
        now = int(time.time())
        stamp = datetime.now().strftime("%b %d %H:%M:%S %Y")
        items = []

        files = ext_context_logs(hierarchy_path)
        if not files:
            ext_log("INFO : EXT no logs found under %s/var/log/context/" % hierarchy_path.rstrip("/"))
        for path in files:
            if not os.path.isfile(path):
                continue
            applicable = [r for r in rules if ext_log_match(path, r["logs"])]
            if not applicable:
                continue
            lines = ext_read_new_lines(path, st)
            for r in applicable:
                n, top, topn, example = ext_scan(lines, r)
                if n < r["threshold"]:
                    continue
                fp = u"%s|%s" % (r["key"], ext_txt(top))
                if now - st["reported"].get(fp, 0) < EXT_REPEAT_HOURS * 3600:
                    continue
                st["reported"][fp] = now
                items.append({
                    "msg": ext_business_message(r, n, top), "log": os.path.basename(path),
                    "key": r["key"], "severity": r["severity"], "count": n,
                    "top": top, "example": example, "product": r["product"], "date": stamp,
                })
                ext_log("INFO : EXT FINDING [%s] %s product=%s count=%d top=%s log=%s" %
                        (r["severity"], r["key"], r["product"] or "-", n, ext_txt(top),
                         os.path.basename(path)))

        if items:
            # 1) per-product technical files first: they raise on failure, so state is
            #    not saved and the next run retries cleanly
            by_prod = {}
            for rec in items:
                if rec["product"]:
                    by_prod.setdefault(rec["product"], []).append(rec)
            for prod, recs in by_prod.items():
                ext_append_product_xml(hierarchy_path, prod, recs)

            # 2) customer messages into <base_path>/ErrLogFile.xml (also raises on failure)
            ext_append_errlogfile(base_path, hierarchy_path, items)

            # 3) customer message into ErrorLogs.xml through the existing writer
            entries = {}
            for rec in items:
                entries[ext_ascii(rec["msg"])] = {"date": stamp, "log_file": ext_ascii(rec["log"])}
            write_fn(error_log_xml_path, entries, "extended_scan")

        st["reported"] = dict((k, v) for k, v in st["reported"].items() if now - v < 7 * 86400)
        st["offsets"] = dict((k, v) for k, v in st["offsets"].items() if now - v.get("t", now) < 14 * 86400)
        ext_state_save(statef, st)
        ext_log("INFO : EXT extended scan completed, %d new alert(s)" % len(items))
    except Exception as e:
        ext_log("ERROR : EXT extended scan failed (existing scan unaffected): %s" % e)
    finally:
        if lockf:
            lockf.close()

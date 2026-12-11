import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
import tarfile
import json
import sys
import os
import io
import re
import rv_oslog_scan

debug_log_mode = None
debug_log_path = None

def log_message(msg):
    now = datetime.now()
    time_str = now.strftime("%b %d %Y %H:%M:%S")
    formatted = "{} : {}".format(time_str, msg)
    # if debug_log_mode == "FILE":
    #     try:
    #         with open(debug_log_path, "a") as log_file:
    #             log_file.write(formatted + "\n")
    #     except Exception as e:
    #         print("ERROR: Logging failed: {}".format(str(e)))
    #         sys.exit(7)
    # elif debug_log_mode == "STDOUT":
    print(formatted)

def get_key_values(key, file_path):
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        element = root.find(key)
        return element.text if element is not None else None
    except Exception as e:
        log_message("ERROR : {}".format(str(e)))
        sys.exit(7)

def get_log_files(hierarchy_path, log_xml_path):
    log_message("INFO : In get_log_files {}".format(log_xml_path))
    try:
        tree = ET.parse(log_xml_path)
        root = tree.getroot()
        No_of_log = root.find("NoOfLogs").text
        log_set = set()  # Use set to avoid duplicates
	prev_julian = (datetime.now() - timedelta(days=1)).strftime("%j")
        prev_julian_stripped = str(int(prev_julian))                        
        for l in range(1, int(No_of_log) + 1):
            log = root.find("LogPath_" + str(l)).text

            # Ensure hierarchy_path is prefixed if it's a relative path
            if not log.startswith("/"):
                full_path = os.path.join(hierarchy_path, log)
            else:
                full_path = os.path.join(hierarchy_path, log.lstrip("/"))

            full_path = os.path.normpath(full_path)  # clean up any double slashes

            if full_path.endswith(".log") and os.path.isfile(full_path):
                log_set.add(full_path)
            else:
                log_message("SKIPPED : Not a .log file - {}".format(full_path))

            if full_path.endswith(".log"):
                for julian_suffix in set([prev_julian, prev_julian_stripped]):
                    julian_path = "{}_{}" .format(full_path, julian_suffix)
                    if os.path.isfile(julian_path):
                        log_set.add(julian_path)
                        log_message("INFO : Found Julian-dated log file {}".format(julian_path))
                    else:
                        log_message("SKIPPED : Julian log not found - {}".format(julian_path))
            else:
                log_message("SKIPPED : Not a .log file - {}".format(full_path))

        log_list = list(log_set)
        log_message("INFO : Filtered log files {}".format(log_list))
        return log_list
    except Exception as e:
        log_message("ERROR : {}".format(e))
        sys.exit(7)

def get_err_keywords(error_xml_path):
    log_message("INFO : In get_err_keywords {}".format(error_xml_path))
    try:
        tree = ET.parse(error_xml_path)
        root = tree.getroot()
        count = int(root.find("NoOfErrors").text)
        return [root.find("Err{}_Info".format(i)).text for i in range(1, count + 1)]
    except Exception as e:
        log_message("ERROR : {}".format(str(e)))
        sys.exit(7)

def get_key_keywords(key_xml_path):
    log_message("INFO : In get_key_keywords {}".format(key_xml_path))
    try:
        tree = ET.parse(key_xml_path)
        root = tree.getroot()
        count = int(root.find("NoOfKeywords").text)
        return [root.find("Keyword_{}".format(i)).text for i in range(1, count + 1)]
    except Exception as e:
        log_message("ERROR : {}".format(str(e)))
        sys.exit(7)

def is_broken_symlink(path):
    return os.path.islink(path) and not os.path.exists(path)

def extract_date_from_log(log_line):
    patterns = [
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}",
        r"\d{2}/[A-Za-z]{3}/\d{4}:\d{2}:\d{2}:\d{2}",
        r"\d{2}:\d{2}:\d{2}",
    ]
    for pattern in patterns:
        match = re.search(pattern, log_line)
        if match:
            return match.group(0)
    return "Unknown Date"


def scan_log_file(keywords, path):
    log_entries = {}

    if os.path.isfile(path):
        log_files = [path]
    elif os.path.isdir(path):
        log_files = []
        for root_dir, _, files in os.walk(path):
            for file in files:
                if file.endswith(".log"):
                    log_files.append(os.path.join(root_dir, file))
    else:
        log_message("WARNING : Path not valid - {}".format(path))
        return None

    def extract_full_date(log_line):
        # Match typical full syslog-style date
        match = re.search(r"[A-Z][a-z]{2} \d{1,2} \d{2}:\d{2}:\d{2} \d{4}", log_line)
        return match.group(0) if match else "Unknown Date"

    def remove_date_prefix(log_line):
        # Remove everything up to the first colon and space (e.g., after timestamp)
        parts = log_line.split(": ", 1)
        return parts[1] if len(parts) > 1 else log_line

    def scanLog(item, logScan):
        try:
            with io.open(logScan, 'r', encoding="utf-8") as f:
                for log_line in f:
                    if item in log_line:
                        log_message("INFO : '{}' found in {}".format(item, logScan))
                        return log_line.strip()
            return None
        except IOError as e:
            log_message("ERROR : File read error in {} - {}".format(logScan, str(e)))
        except Exception as e:
            log_message("ERROR : Unexpected error in {} - {}".format(logScan, str(e)))

    for log_path in log_files:
        print("Scanning log file: {}".format(log_path))
        for keyword in keywords:
            matched_line = scanLog(keyword, log_path)
            if matched_line:
                full_date = extract_full_date(matched_line)
                clean_error_msg = remove_date_prefix(matched_line)
                if clean_error_msg not in log_entries:
                    log_entries[clean_error_msg] = {
                        "date": full_date,
                        "log_file": os.path.basename(log_path)
                    }

    return log_entries if log_entries else None


'''
def write_to_xml2(output_xml, log_line, log_filepath):
    try:
        if not isinstance(log_line, dict):
            log_message("WARNING : write_to_xml2 received invalid log_line")
            return

        # Create new root if XML doesn't exist
        if os.path.exists(output_xml):
            tree = ET.parse(output_xml)
            root = tree.getroot()
        else:
            root = ET.Element("log_tag")
            ET.SubElement(root, "NoOfErrorEntries").text = "0"
            tree = ET.ElementTree(root)

        # Collect existing error messages to avoid duplicates
        existing_errors = set()
        for elem in root.findall("./*"):
            err_text = elem.findtext("error")
            if err_text:
                existing_errors.add(err_text.strip())

        # Get current error count
        count_elem = root.find("NoOfErrorEntries")
        count = int(count_elem.text)

        for msg, entry in log_line.items():
            clean_error = msg.strip()
            if clean_error in existing_errors:
                continue  # Skip duplicates

            count += 1
            count_elem.text = str(count)

            err_details = ET.SubElement(root, "err_details_{}".format(count))
            ET.SubElement(err_details, "date").text = entry.get("date", "Unknown Date")
            ET.SubElement(err_details, "error").text = clean_error
            ET.SubElement(err_details, "log_name").text = entry.get("log_file", log_filepath)
            ET.SubElement(err_details, "product").text = str(prodid)

        # Write updated XML
        tree.write(output_xml, encoding="UTF-8", xml_declaration=True)

    except Exception as e:
        log_message("ERROR : write_to_xml2 failed - {}".format(str(e)))
'''

"""
def write_to_xml2(output_xml, log_line, log_filepath):
    try:
        if not isinstance(log_line, dict):
            print("WARNING : write_to_xml2 received invalid log_line")
            return

        if os.path.exists(output_xml):
            tree = ET.parse(output_xml)
            root = tree.getroot()
        else:
            root = ET.Element("log_tag")
            ET.SubElement(root, "NoOfErrorEntries").text = "0"
            tree = ET.ElementTree(root)

        # Collect existing errors and previous dates
        existing_errors = set()
        existing_dates = {}
        for elem in root.findall("./*"):
            err_text = elem.findtext("error")
            if err_text:
                clean_err = err_text.strip()
                existing_errors.add(clean_err)
                existing_dates[clean_err] = elem.findtext("date", default="Unknown")

        count_elem = root.find("NoOfErrorEntries")
        count = int(count_elem.text)

        for msg, entry in log_line.items():
            clean_error = msg.strip()
            prev_date = existing_dates.get(clean_error, "None")

            count += 1
            count_elem.text = str(count)

            err_details = ET.SubElement(root, "err_details_{}".format(count))
            ET.SubElement(err_details, "date").text = entry.get("date", "Unknown")
            ET.SubElement(err_details, "previous_detected_date").text = prev_date
            ET.SubElement(err_details, "error").text = clean_error
            ET.SubElement(err_details, "log_name").text = entry.get("log_file", log_filepath)
            ET.SubElement(err_details, "product").text = str(prodid)
            ET.SubElement(err_details, "sys_path").text = str(hierarchy_path)

        tree.write(output_xml, encoding="UTF-8", xml_declaration=True)

    except Exception as e:
        print("ERROR : write_to_xml2 failed - {}".format(str(e)))
"""

def write_to_xml2(output_xml, log_line, log_filepath):
    try:
        if not isinstance(log_line, dict):
            print("WARNING : write_to_xml2 received invalid log_line")
            return

        # Load or create XML root
        if os.path.exists(output_xml):
            tree = ET.parse(output_xml)
            root = tree.getroot()
        else:
            root = ET.Element("log_tag")
            ET.SubElement(root, "NoOfErrorEntries").text = "0"
            tree = ET.ElementTree(root)

        # Collect existing logs
        existing_entries = []
        existing_dates = {}

        for elem in root.findall("./*"):
            err_text = elem.findtext("error", "").strip()
            date_text = elem.findtext("date", "").strip()
            log_name = elem.findtext("log_name", elem.findtext("log", "")).strip()
            product = elem.findtext("product", "").strip()

            if err_text and date_text:
                existing_entries.append((date_text, err_text, log_name, product))
                existing_dates[err_text] = date_text

        count_elem = root.find("NoOfErrorEntries")
        count = int(count_elem.text)

        for msg, entry in log_line.items():
            clean_error = msg.strip()
            current_date = entry.get("date", "Unknown").strip()
            current_log = entry.get("log_file", log_filepath).strip()
            current_product = str(prodid)
            prev_date = existing_dates.get(clean_error, "None")

            # Skip duplicates (same date + same error + same log + same product)
            if (current_date, clean_error, current_log, current_product) in existing_entries:
                print("[SKIP] Duplicate found -> Date: {}, Error: {}".format(current_date, clean_error))
                continue

            # Skip if same error was seen within the last 24 hours
            if prev_date != "None":
                try:
                    date_fmt = "%b %d %H:%M:%S %Y"
                    prev_dt = datetime.strptime(prev_date, date_fmt)
                    curr_dt = datetime.strptime(current_date, date_fmt)
                    if (curr_dt - prev_dt) < timedelta(hours=24):
                        print("[SKIP] Within 24h of previous occurrence -> Date: {}, Error: {}".format(current_date, clean_error))
                        continue
                except ValueError as ve:
                    print("WARNING : date parsing failed for '{}' or '{}' - {}".format(current_date, prev_date, ve))


            # Add new entry
            count += 1
            count_elem.text = str(count)

            err_details = ET.SubElement(root, "err_details_{}".format(count))
            ET.SubElement(err_details, "date").text = current_date
            ET.SubElement(err_details, "previous_detected_date").text = prev_date
            ET.SubElement(err_details, "error").text = clean_error
            ET.SubElement(err_details, "log_name").text = current_log
            ET.SubElement(err_details, "product").text = current_product
            ET.SubElement(err_details, "sys_path").text = str(hierarchy_path)

            print("[INFO] Added new error log -> Date: {}, Error: {}".format(current_date, clean_error))

        tree.write(output_xml, encoding="UTF-8", xml_declaration=True)

    except Exception as e:
        print("ERROR : write_to_xml2 failed - {}".format(e))

#OLD FUNCTIONS WHICH APPENDS ERROR LOGAS ALSO TO ErrLogFile.xml 
#def analyse_log_files(log_files_list, err_keywords_list, output_xml_path):
#    for log_file_path in log_files_list:
#        log_message("INFO : Analysing {}".format(log_file_path))
#        #if os.path.isfile(log_file_path) and log_file_path.endswith(".log"):
#        result = scan_log_file(err_keywords_list, log_file_path)
#        if result:
#           file = os.path.basename(log_file_path)
#           write_to_xml2(output_xml_path, result, file)
#        #else:
#        #    log_message("SKIPPED : Not a .log file - {}".format(log_file_path))

def analyse_log_files(log_files_list, err_keywords_list, output_xml_path, error_log_xml_path):
    for log_file_path in log_files_list:
        log_message("INFO : Analysing {}".format(log_file_path))
        result = scan_log_file(err_keywords_list, log_file_path)
        if result:
            file = os.path.basename(log_file_path)

            attack_alert_entries = {}
            error_entries = {}

            for msg, entry in result.items():
                if "Alert" in msg or "Attack" in msg:
                    attack_alert_entries[msg] = entry
                else:
                    error_entries[msg] = entry

            if attack_alert_entries:
                write_to_xml2(output_xml_path, attack_alert_entries, file)

            if error_entries:
                write_to_xml2(error_log_xml_path, error_entries, file)


def get_attack_vectors(config_file):
    log_message("INFO : In get_attack_vectors {}".format(config_file))
    try:
        tree = ET.parse(config_file)
        root = tree.getroot()
        grouped = {}
        for group in root.findall("vector_group"):
            name = group.findtext("name", default="Unknown")
            grouped[name] = [v.text for v in group.findall("vector")]
        return grouped
    except Exception as e:
        log_message("ERROR : {}".format(str(e)))
        sys.exit(7)

def get_threat_keys(threat_xml_path):
    try:
        tree = ET.parse(threat_xml_path)
        return [elem.tag for elem in tree.getroot()]
    except Exception as e:
        log_message("ERROR : get_threat_keys - {}".format(str(e)))
        return []

# def update_iav(outputxml, threat_key, grouped_vectors):
#     try:
#         risks = ET.Element("risks")
#         for group_name, vector_set in grouped_vectors.items():
#             threat = ET.SubElement(risks, "threat")
#             ET.SubElement(threat, "name").text = group_name
#             status_elem = ET.SubElement(threat, "status")
#             vector_values = {}
#             if threat_key in vector_set:
#                 for v in vector_set:
#                     vector_values[v] = "0.5"
#             else:
#                 for v in vector_set:
#                     vector_values[v] = "0"
#             total_score = sum(float(v) for v in vector_values.values())
#             status_elem.text = str(round(total_score, 2)) if total_score > 0 else "0.01"
#             for k, v in vector_values.items():
#                 split = ET.SubElement(threat, "split")
#                 ET.SubElement(split, "name").text = k
#                 ET.SubElement(split, "value").text = v
#         tree = ET.ElementTree(risks)
#         tree.write(outputxml, encoding="utf-8", xml_declaration=True)
#     except Exception as e:
#         log_message("ERROR : {}".format(str(e)))
#         sys.exit(7)


def update_iav(outputxml, threat_key, grouped_vectors):
    try:
        risks = ET.Element("risks")

        for group_name, vector_set in grouped_vectors.items():
            threat = ET.SubElement(risks, "threat")
            ET.SubElement(threat, "name").text = group_name
            status_elem = ET.SubElement(threat, "status")

            vector_values = {}
            if threat_key and threat_key in vector_set:
                equal_value = round(1.0 / len(vector_set), 2)
                for v in vector_set:
                    vector_values[v] = str(equal_value)
            else:
                for v in vector_set:
                    vector_values[v] = "0"

            total_score = sum(float(v) for v in vector_values.values())
            status_elem.text = str(round(total_score, 2)) if total_score > 0 else "0.01"

            for vec_name, vec_value in vector_values.items():
                split = ET.SubElement(threat, "split")
                ET.SubElement(split, "name").text = vec_name
                ET.SubElement(split, "value").text = vec_value

        tree = ET.ElementTree(risks)
        tree.write(outputxml, encoding="utf-8", xml_declaration=True)
        log_message("INFO : output.xml written to {}".format(outputxml))

    except Exception as e:
        log_message("ERROR : update_iav failed - {}".format(str(e)))
        sys.exit(7)


def findAttack(output_xml_path, grouped_vectors, threat_key_list,output_threat_xml_path):
    try:
        with open(output_xml_path, 'r') as file:
            for line in file:
                if 'Alert' in line or 'Attack' in line:
                    for threat_key in threat_key_list:
                        if threat_key.replace("_", " ") in line:
                            update_iav(output_threat_xml_path, threat_key, grouped_vectors)
    except Exception as e:
        log_message("ERROR : findAttack failed - {}".format(str(e)))


def check_and_read_file_count(file_path):
    # Check if the file exists
    if not os.path.exists(file_path):
        return 0  # Return 0 if file does not exist

    try:
        # Parse the XML file
        tree = ET.parse(file_path)
        root = tree.getroot()

        # Find the <Count> tag
        count_tag = root.find('Count')

        if count_tag is not None:
            return int(count_tag.text)  # Return the value inside <Count>
        else:
            return 0  # Return 0 if <Count> tag is not present

    except ET.ParseError as e:
        log_message("Error parsing XML file:")
        return 0  # Return 0 in case of any parsing error


def create_previous_xml(file_path):
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        try:
            root = ET.Element("root")
            ET.SubElement(root, "Disk").text = "0"
            ET.SubElement(root, "Ram").text = "0"
            ET.SubElement(root, "Lib").text = "0"
            ET.SubElement(root, "Bin").text = "0"
            ET.SubElement(root, "Process").text = "0"
            ET.SubElement(root, "FileCount").text = "0"
            ET.SubElement(root, "Threshold").text = "1.3"
            tree = ET.ElementTree(root)
            ET.indent(tree, space="  ", level=0)
            tree.write(file_path, encoding="utf-8", xml_declaration=True)
        except Exception as e:
            print("Error: {}".format(e))
            sys.exit(-1)

def get_other_metrics():
    banned_ip_path = os.path.join(hierarchy_path, "var/neridio/banned_ip.xml")
    banned_ip_status = 1 if is_file_empty_or_non_existent(banned_ip_path) else 0

    morefileschange_path = os.path.join(hierarchy_path, "athinio/system/secOpsOutput_58")
    current_filecount = check_and_read_file_count(morefileschange_path)
    prev_filecount = int(get_key_values("fileCount",prev_xml_path))
    morefiles_status = 1 if (current_filecount > prev_filecount) else 0
    update_key_values("fileCount",current_filecount)
    
    malware_path = os.path.join(hierarchy_path, "athinio/system/secOpsOutput_51")
    malware_file_count = check_and_read_file_count(malware_path)
    malware_status = 1 if ( malware_file_count >= 2 ) else 0 

    return banned_ip_status,morefiles_status,malware_status

def get_metrics_values(metric_file):
    try:
        tree = ET.parse(metric_file)
        root = tree.getroot()
        grouped_metrics = {}
        grouped_metrics['Disk'] = root.findtext("Disk_current_value", default=0)
        grouped_metrics['Process'] = root.findtext("Process_current_value", default=0)
        grouped_metrics['Ram'] = root.findtext("RAM_current_value", default=0)
        grouped_metrics['Lib'] = root.findtext("Lib_current_status", default=0)
        grouped_metrics['Bin'] = root.findtext("Bin_current_status", default=0)
        grouped_metrics['Ransom'] = root.findtext("Ransom_current_status", default=0)
        grouped_metrics['Honeypot'] = root.findtext("Honeypot", default=0)
        grouped_metrics['DB_Breach'] = root.findtext("DB_database_status", default=0)
        grouped_metrics['DB_Delete'] = root.findtext("DB_deletion_status", default=0)
        grouped_metrics['DB_Modify'] = root.findtext("DB_modification_status", default=0)
        grouped_metrics['Unbinary'] = root.findtext("Unknown_binary", default=0)
        grouped_metrics['Userbreach'] = root.findtext("User_breach", default=0)
        grouped_metrics["banip"],grouped_metrics["MorefilesChanges"],grouped_metrics["Malware"] = get_other_metrics()
        update_key_values("Lib",grouped_metrics["Lib"])
        update_key_values("Bin",grouped_metrics["Bin"])
        return grouped_metrics
    except Exception as e:
        print("Error: {}".format(e))
        sys.exit(-1)

def is_file_empty_or_non_existent(file_path):
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        return 0
    return 1

def update_key_values(key, value):
    try:
        tree = ET.parse(prev_xml_path)
        root = tree.getroot()
        element = root.find(key)
        if element is not None:
            element.text = str(value)
            tree.write(prev_xml_path)
    except Exception as e:
        print("Error: {}".format(e))
        sys.exit(-1)


def get_iav_values(grouped_vectors, grouped_metrics, prev_xml_path):
    grouped_iav = {}

    threshold_value = float(get_key_values("threshold", prev_xml_path))
    filecount_value = float(get_key_values("fileCount", prev_xml_path))
    print("Threshold: {}".format(threshold_value))
    print("FileCount: {}".format(filecount_value))

    for group_name, vector_keys in grouped_vectors.items():
        set_iav_values = {}

        for vector in vector_keys:
            if vector in grouped_metrics:
                current_value = float(grouped_metrics[vector])
            else:
                current_value = is_file_empty_or_non_existent(vector)

            print("Current {}: {}".format(vector, current_value))

            # Case 1: Threshold-based metrics
            if vector in ["Ram", "Disk", "Process"]:
                previous_value = float(get_key_values(vector, prev_xml_path))
                if previous_value == 0:
                    update_key_values(vector, current_value)
                    continue
                else:
                    average_value = (current_value + previous_value) / 2
                    update_key_values(vector, average_value)
                    multiply_value = previous_value * threshold_value
                    print("Previous {}: {}".format(vector, previous_value))
                    print("{} thresholded: {} * {} = {}".format(vector, previous_value, threshold_value, multiply_value))
                    if current_value > multiply_value:
                        set_iav_values[vector] = "0.5"
                        print("Abnormal found for {}: {}".format(vector, current_value))

            # Case 2: Binary or flag-based metrics
            elif current_value == 1.0:
                set_iav_values[vector] = "0.5"
                print("Flagged abnormal for {}: {}".format(vector, current_value))

        grouped_iav[group_name] = set_iav_values

    return grouped_iav


def update_iav_values(groupped_iav):
    try:
        risks = ET.Element("risks")
        for set_title, inner_dict in groupped_iav.items():
            threat = ET.SubElement(risks, "threat")
            name = ET.SubElement(threat, "name")
            status = ET.SubElement(threat, "status")
            name.text = set_title
            limit = 0.0

            # Use all vector keys (both detected and undetected)
            all_vectors = inner_dict.keys()

            for vector in all_vectors:
                value = inner_dict.get(vector, "0")
                split = ET.SubElement(threat, "split")
                key_elem = ET.SubElement(split, "name")
                key_elem.text = vector
                value_elem = ET.SubElement(split, "value")
                value_elem.text = value
                limit += float(value)

            status.text = str(round(limit, 2)) if limit >= 0.5 else "0.01"

        tree = ET.ElementTree(risks)
        tree.write(output_threat_xml_path, encoding="utf-8", xml_declaration=True)
    except Exception as e:
        print("Error: {}".format(e))
        sys.exit(-1)



def main():
    log_message("INFO : ===== Script Execution Started =====")

    if len(sys.argv) != 3:
        print("ERROR : Please pass the valid arguments (2) to this Log Analysis")
        log_message("ERROR : Invalid number of arguments. Expected 2, got {}".format(len(sys.argv) - 1))
        exit(7)

    base_path = sys.argv[1]
    global hierarchy_path,prodid
    hierarchy_path = sys.argv[2]
    log_message("INFO : base_path = {}".format(base_path))
    log_message("INFO : hierarchy_path = {}".format(hierarchy_path))
    
    parts = hierarchy_path.strip("/").split("/")
    if len(parts) >= 6:
        prodid = parts[5]  

    
    master_xml_path = os.path.join(base_path, "master.xml")
    #master_xml_path = "master.xml"
    threat_xml_path = os.path.join(hierarchy_path, "threat_key.xml")
    #threat_xml_path = "threat_key.xml"
    #output_threat_xml_path="output.xml"
    global output_threat_xml_path 
    output_threat_xml_path = os.path.join(hierarchy_path, "output.xml")
    global error_log_xml_path
    error_log_xml_path = os.path.join(base_path, "ErrorLogs.xml")
    alertlog_xml_path = os.path.join(hierarchy_path, "athinio", "system", "alertlog.xml")
    #alertlog_xml_path = "alertlog.xml"
    global prev_xml_path
    prev_xml_path = os.path.join(hierarchy_path, "Previous_Values.xml")
    #prev_xml_path ="Previous_Values.xml"

    global debug_log_mode, debug_log_path
    debug_log_mode = get_key_values("debug_log_mode", master_xml_path)
    debug_log_path = get_key_values("debug_log_path", master_xml_path)
    log_message("INFO : debug_log_mode = {}".format(debug_log_mode))
    log_message("INFO : debug_log_path = {}".format(debug_log_path))

    product_name = get_key_values("product_name", master_xml_path)
    ioc_xml_path = os.path.join(hierarchy_path, "rv_ioc_lin.xml")
    #ioc_xml_path = get_key_values("ioc_xml_path", master_xml_path)
    log_xml_path = get_key_values("log_xml_path", master_xml_path)
    err_xml_path = get_key_values("err_xml_path", master_xml_path)
    #key_xml_path = get_key_values("key_xml_path", master_xml_path)
    output_xml_path = get_key_values("output_xml_path", master_xml_path)

    log_message("INFO : Loading log files list")
    log_files_list = get_log_files(hierarchy_path, log_xml_path)
    log_message("INFO : log_files_list = {}".format(log_files_list))

    log_message("INFO : Loading error keywords")
    err_keyword_list = get_err_keywords(err_xml_path)
    log_message("INFO : err_keyword_list = {}".format(err_keyword_list))

    # log_message("INFO : Loading key keywords")
    # key_keyword_list = get_key_keywords(key_xml_path)
    # log_message("INFO : key_keyword_list = {}".format(key_keyword_list))

    log_message("INFO : Loading threat keys")
    threat_key_list = get_threat_keys(threat_xml_path)
    log_message("INFO : threat_key_list = {}".format(threat_key_list))

    log_message("INFO : Loading attack vectors")
    grouped_vectors = get_attack_vectors(ioc_xml_path)
    log_message("INFO : grouped_vectors loaded")

    # if product_name == "KubeSec":
    #     log_message("INFO : Analyzing log files using key keywords for product KubeSec")
    #     analyse_log_files(log_files_list, key_keyword_list, output_xml_path)
    # else:
    log_message("INFO : Analyzing log files using error keywords for product {}".format(product_name))
    #analyse_log_files(log_files_list, err_keyword_list, output_xml_path)
    analyse_log_files(log_files_list, err_keyword_list, output_xml_path, error_log_xml_path)
    rv_oslog_scan.run_extended_scan(base_path, hierarchy_path, error_log_xml_path,
                                  write_to_xml2, log_message)
    # Create initial output_threat_xml_path with all vectors and zero values if not present
    if not os.path.exists(output_threat_xml_path):
        log_message("INFO : Creating base output.xml with all grouped vectors and zero splits")
        update_iav(output_threat_xml_path, threat_key=None, grouped_vectors=grouped_vectors)

    log_message("INFO : Running findAttack to check threat keys in logs")
    findAttack(output_xml_path, grouped_vectors, threat_key_list,output_threat_xml_path)

    #now check with alertlog.xml
    create_previous_xml(prev_xml_path)
    grouped_metrics = get_metrics_values(alertlog_xml_path)
    groupped_iav = get_iav_values(grouped_vectors, grouped_metrics,prev_xml_path)
    update_iav_values(groupped_iav)

    log_message("INFO : ===== Script Execution Completed =====")

if __name__ == "__main__":
    main()

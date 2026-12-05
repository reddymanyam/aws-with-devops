#!/bin/bash
# secOpsScript_126_remote
# MSSQL Database Activity Monitoring (DAM) wrapper.
# Same flow as secOpsScript_124_remote, but runs dam_collector.py instead of the Oracle DDL monitor.
CONTEXT_ID="$1"
if [ -z "$CONTEXT_ID" ]; then
    echo "Usage: $0 <context_id>"
    exit 1
fi
CLIENT_BASE="/athinio/system/context/${CONTEXT_ID}"
mkdir -p "$CLIENT_BASE"
mkdir -p "/var/log/context/${CONTEXT_ID}"
XML_FILE="${CLIENT_BASE}/param_cmd_126.xml"
PYTHON="${DAM_PYTHON:-python3.11}"
PY_COLLECTOR="/athinio/bin/dam_collector.py"
FINAL_OUTPUT="${CLIENT_BASE}/secOpsOutput_126"
EVENTS_XML="dam_events_126.xml"
LOG1="/var/log/context/${CONTEXT_ID}/osstatus.log"
LOG2="/rationalVault/log/rationalclient.log"
log_msg() {
    TYPE=$1
    MSG=$2
    LINE="`date +"%b %d %T %Y"` : $TYPE : Context ${CONTEXT_ID} : $MSG"
    echo "$LINE" >> $LOG1
    echo "$LINE" >> $LOG2
}
rm -rf "${CLIENT_BASE}/dam_events_output.tar.gz"
if [ ! -f "$XML_FILE" ]; then
    log_msg ALERT "param_cmd_126.xml not found"
    echo "param_cmd_126.xml not found. Cannot proceed." > $FINAL_OUTPUT
    exit 1
fi
# setup_enabled=1 (set from the UI when the monitored databases/tables change)
# creates/refreshes the SQL Server audit once, then the flag is reset to 0.
SETUP_ENABLED=$(xmlstarlet sel -t -v "/CMD_PARAM/setup_enabled" "$XML_FILE" 2>/dev/null)
if [ -z "$SETUP_ENABLED" ]; then
    SETUP_ENABLED=0
fi
# DB auth is credential-based (from param_cmd_126.xml).
$PYTHON --version >/dev/null 2>&1
if [ $? -ne 0 ]; then
    log_msg Alert "$PYTHON not installed"
    echo "$PYTHON not available. Cannot proceed." > $FINAL_OUTPUT
    exit 1
fi
$PYTHON -c 'import pyodbc' >/dev/null 2>&1
if [ $? -ne 0 ]; then
    log_msg Alert "pyodbc package not installed"
    echo "pyodbc package not available. Cannot proceed." > $FINAL_OUTPUT
    exit 1
fi
$PYTHON -c "import pyodbc,sys; sys.exit(0 if any('SQL Server' in d for d in pyodbc.drivers()) else 1)" >/dev/null 2>&1
if [ $? -ne 0 ]; then
    log_msg Alert "Microsoft ODBC Driver for SQL Server not installed"
    echo "Microsoft ODBC Driver for SQL Server not available. Cannot proceed." > $FINAL_OUTPUT
    exit 1
fi
if [ "$SETUP_ENABLED" -eq 0 ]; then
    log_msg INFO "Executing DAM collector script"
    $PYTHON $PY_COLLECTOR $CONTEXT_ID --once
    RET=$?
    if [ $RET -ne 0 ]; then
        log_msg ALERT "dam_collector.py execution failed with return code $RET"
        echo "DAM collector execution failed." > $FINAL_OUTPUT
        exit 1
    fi
    echo "DAM collector executed successfully. Dashboard will update shortly." > $FINAL_OUTPUT
    log_msg INFO "DAM collector executed successfully"
elif [ "$SETUP_ENABLED" -eq 1 ]; then
    log_msg INFO "Setting up SQL Server audit for DAM"
    $PYTHON $PY_COLLECTOR $CONTEXT_ID --setup
    RET=$?
    if [ $RET -ne 0 ]; then
        log_msg ALERT "dam_collector.py --setup failed with return code $RET"
        echo "DAM audit setup failed." > $FINAL_OUTPUT
        exit 1
    fi
    xmlstarlet ed -L -u "/CMD_PARAM/setup_enabled" -v "0" "$XML_FILE"
    log_msg INFO "Executing DAM collector script after audit setup"
    $PYTHON $PY_COLLECTOR $CONTEXT_ID --once
    RET2=$?
    if [ $RET2 -ne 0 ]; then
        log_msg ALERT "dam_collector.py execution failed after setup with return code $RET2"
        echo "Audit setup completed but DAM collector execution failed." > $FINAL_OUTPUT
        exit 1
    fi
    echo "DAM audit setup completed and monitoring started successfully." > $FINAL_OUTPUT
    log_msg INFO "dam_collector.py executed successfully after setup"
else
    log_msg ALERT "Invalid setup_enabled value in XML"
    echo "Invalid setup_enabled value. Cannot proceed." > $FINAL_OUTPUT
    exit 1
fi
TAR_NAME="dam_events_output.tar.gz"
TAR_PATH="${CLIENT_BASE}/$TAR_NAME"
tar -czf "$TAR_PATH" \
    -C "$CLIENT_BASE" \
    "$EVENTS_XML" \
    >/dev/null 2>&1
if [ -s "$TAR_PATH" ]; then
    b="YES"
    c="$TAR_NAME"
else
    log_msg INFO "No $EVENTS_XML to archive yet"
    b="NO"
    c=""
fi
if [ -f "${CLIENT_BASE}/outputfile.xml" ]; then
    xmlstarlet ed --inplace \
      --update "/outputfile/file_status" --value "$b" \
      "${CLIENT_BASE}/outputfile.xml"
    xmlstarlet ed --inplace \
      --update "/outputfile/filename" --value "$c" \
      "${CLIENT_BASE}/outputfile.xml"
fi
exit 0

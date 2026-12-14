"""
Six Oracle health checks.

Each function receives an oracledb connection and optional thresholds.
Returns a dict:
    {
        "name": str,
        "status": "PASS" | "WARNING" | "CRITICAL",
        "summary": str,
        "details": list[dict]   # rows for the report table
    }
"""

import oracledb


# ---------------------------------------------------------------------------
# 1. Tablespace usage
# ---------------------------------------------------------------------------
def check_tablespace_usage(connection, warn_pct=80, crit_pct=90):
    sql = """
        SELECT df.tablespace_name,
               ROUND(df.total_mb, 1)                          AS total_mb,
               ROUND(df.total_mb - NVL(fs.free_mb, 0), 1)     AS used_mb,
               ROUND((df.total_mb - NVL(fs.free_mb, 0))
                     / df.total_mb * 100, 1)                   AS pct_used
        FROM (SELECT tablespace_name,
                     SUM(bytes) / 1048576 AS total_mb
              FROM   dba_data_files
              GROUP  BY tablespace_name) df
        LEFT JOIN
             (SELECT tablespace_name,
                     SUM(bytes) / 1048576 AS free_mb
              FROM   dba_free_space
              GROUP  BY tablespace_name) fs
        ON df.tablespace_name = fs.tablespace_name
        ORDER BY pct_used DESC
    """
    cursor = connection.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()
    columns = ["tablespace", "total_mb", "used_mb", "pct_used"]

    details = []
    worst_status = "PASS"
    for r in rows:
        pct = r[3]
        row_status = "PASS"
        if pct >= crit_pct:
            row_status = "CRITICAL"
        elif pct >= warn_pct:
            row_status = "WARNING"

        details.append(dict(zip(columns, r)) | {"status": row_status})

        if row_status == "CRITICAL":
            worst_status = "CRITICAL"
        elif row_status == "WARNING" and worst_status != "CRITICAL":
            worst_status = "WARNING"

    return {
        "name": "Tablespace Usage",
        "status": worst_status,
        "summary": f"{len([d for d in details if d['status'] != 'PASS'])}"
                   f" tablespace(s) above threshold",
        "details": details,
    }


# ---------------------------------------------------------------------------
# 2. Long-running sessions
# ---------------------------------------------------------------------------
def check_long_sessions(connection, threshold_minutes=60):
    sql = """
        SELECT s.sid, s.serial#, s.username,
               s.status, s.program,
               ROUND(s.last_call_et / 60, 1) AS minutes_active
        FROM   v$session s
        WHERE  s.type = 'USER'
          AND  s.status = 'ACTIVE'
          AND  s.last_call_et / 60 > :threshold
        ORDER  BY s.last_call_et DESC
    """
    cursor = connection.cursor()
    cursor.execute(sql, {"threshold": threshold_minutes})
    rows = cursor.fetchall()
    columns = ["sid", "serial", "username", "status", "program", "minutes_active"]
    details = [dict(zip(columns, r)) for r in rows]

    status = "WARNING" if details else "PASS"
    return {
        "name": "Long-Running Sessions",
        "status": status,
        "summary": f"{len(details)} session(s) running > {threshold_minutes} min",
        "details": details,
    }


# ---------------------------------------------------------------------------
# 3. Invalid objects
# ---------------------------------------------------------------------------
def check_invalid_objects(connection):
    sql = """
        SELECT owner, object_type, object_name, status
        FROM   dba_objects
        WHERE  status = 'INVALID'
        ORDER  BY owner, object_type, object_name
    """
    cursor = connection.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()
    columns = ["owner", "object_type", "object_name", "status"]
    details = [dict(zip(columns, r)) for r in rows]

    status = "WARNING" if details else "PASS"
    return {
        "name": "Invalid Objects",
        "status": status,
        "summary": f"{len(details)} invalid object(s) found",
        "details": details,
    }


# ---------------------------------------------------------------------------
# 4. RMAN backup status
# ---------------------------------------------------------------------------
def check_backup_status(connection, max_hours_since_backup=25):
    sql = """
        SELECT input_type,
               status,
               TO_CHAR(start_time, 'YYYY-MM-DD HH24:MI') AS start_time,
               TO_CHAR(end_time,   'YYYY-MM-DD HH24:MI') AS end_time,
               ROUND((SYSDATE - end_time) * 24, 1)       AS hours_ago
        FROM   v$rman_backup_job_details
        WHERE  ROWNUM <= 10
        ORDER  BY end_time DESC
    """
    cursor = connection.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()
    columns = ["input_type", "status", "start_time", "end_time", "hours_ago"]
    details = [dict(zip(columns, r)) for r in rows]

    if not details:
        return {
            "name": "RMAN Backup Status",
            "status": "CRITICAL",
            "summary": "No backup records found",
            "details": [],
        }

    latest_hours = details[0].get("hours_ago", 999)
    if latest_hours is None:
        latest_hours = 999
    status = "PASS" if latest_hours <= max_hours_since_backup else "CRITICAL"

    return {
        "name": "RMAN Backup Status",
        "status": status,
        "summary": f"Last backup {latest_hours} hours ago"
                   f" (threshold: {max_hours_since_backup}h)",
        "details": details,
    }


# ---------------------------------------------------------------------------
# 5. Database uptime
# ---------------------------------------------------------------------------
def check_uptime(connection):
    sql = """
        SELECT instance_name,
               host_name,
               TO_CHAR(startup_time, 'YYYY-MM-DD HH24:MI') AS startup_time,
               ROUND(SYSDATE - startup_time, 2)             AS days_up
        FROM   v$instance
    """
    cursor = connection.cursor()
    cursor.execute(sql)
    row = cursor.fetchone()
    columns = ["instance_name", "host_name", "startup_time", "days_up"]
    details = [dict(zip(columns, row))] if row else []

    days_up = row[3] if row else 0
    status = "WARNING" if days_up < 0.04 else "PASS"  # < ~1 hour = just bounced

    return {
        "name": "Database Uptime",
        "status": status,
        "summary": f"Up {days_up} day(s) since {row[2]}" if row else "No data",
        "details": details,
    }


# ---------------------------------------------------------------------------
# 6. Blocking locks
# ---------------------------------------------------------------------------
def check_blocking_locks(connection):
    sql = """
        SELECT s1.sid       AS blocker_sid,
               s1.username  AS blocker_user,
               s1.program   AS blocker_program,
               s2.sid       AS waiter_sid,
               s2.username  AS waiter_user,
               s2.program   AS waiter_program,
               ROUND(w.seconds_in_wait / 60, 1) AS wait_minutes
        FROM   v$lock l1
        JOIN   v$lock l2
               ON  l1.id1 = l2.id1
               AND l1.id2 = l2.id2
               AND l1.block = 1
               AND l2.request > 0
        JOIN   v$session s1 ON s1.sid = l1.sid
        JOIN   v$session s2 ON s2.sid = l2.sid
        JOIN   v$session_wait w ON w.sid = s2.sid
    """
    cursor = connection.cursor()
    cursor.execute(sql)
    rows = cursor.fetchall()
    columns = [
        "blocker_sid", "blocker_user", "blocker_program",
        "waiter_sid", "waiter_user", "waiter_program",
        "wait_minutes",
    ]
    details = [dict(zip(columns, r)) for r in rows]

    status = "CRITICAL" if details else "PASS"
    return {
        "name": "Blocking Locks",
        "status": status,
        "summary": f"{len(details)} blocking lock(s) detected",
        "details": details,
    }

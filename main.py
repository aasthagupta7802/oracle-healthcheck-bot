"""
Oracle Health-Check Bot - Entry Point

Runs all enabled checks, generates an HTML report, and prints a summary.

Usage:
    python main.py                  # run all enabled checks
    python main.py --config my.yaml # use a custom config file
"""

import argparse
import os
import time
import oracledb
from dotenv import load_dotenv

from config_loader import load_config
from checks import (
    check_tablespace_usage,
    check_long_sessions,
    check_invalid_objects,
    check_backup_status,
    check_uptime,
    check_blocking_locks,
)
from report_generator import generate_report

# ---------------------------------------------------------------------------
# Registry: maps config key -> (function, extra-kwargs from config)
# ---------------------------------------------------------------------------
CHECK_REGISTRY = {
    "tablespace_usage": {
        "func": check_tablespace_usage,
        "kwargs_keys": ["warn_pct", "crit_pct"],
    },
    "long_sessions": {
        "func": check_long_sessions,
        "kwargs_keys": ["threshold_minutes"],
    },
    "invalid_objects": {
        "func": check_invalid_objects,
        "kwargs_keys": [],
    },
    "backup_status": {
        "func": check_backup_status,
        "kwargs_keys": ["max_hours_since_backup"],
    },
    "uptime": {
        "func": check_uptime,
        "kwargs_keys": [],
    },
    "blocking_locks": {
        "func": check_blocking_locks,
        "kwargs_keys": [],
    },
}


def main():
    parser = argparse.ArgumentParser(description="Oracle Health-Check Bot")
    parser.add_argument(
        "--config", default="config.yaml", help="Path to YAML config (default: config.yaml)"
    )
    args = parser.parse_args()

    load_dotenv()
    config = load_config(args.config)

    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    dsn = os.getenv("DB_DSN")

    print(f"Connecting as {user} to {dsn} ...")
    connection = oracledb.connect(user=user, password=password, dsn=dsn)
    print("Connected.\n")

    results = []
    start_all = time.time()

    for name, entry in CHECK_REGISTRY.items():
        check_cfg = config["checks"].get(name, {})
        if not check_cfg.get("enabled", True):
            print(f"  SKIP  {name} (disabled in config)")
            continue

        # Build kwargs from config values
        kwargs = {k: check_cfg[k] for k in entry["kwargs_keys"] if k in check_cfg}

        print(f"  RUN   {name} ...", end=" ", flush=True)
        t0 = time.time()
        try:
            result = entry["func"](connection, **kwargs)
        except Exception as exc:
            result = {
                "name": name,
                "status": "CRITICAL",
                "summary": f"Check failed with error: {exc}",
                "details": [],
            }
        elapsed = time.time() - t0
        print(f"{result['status']}  ({elapsed:.2f}s)")
        results.append(result)

    connection.close()
    total_time = time.time() - start_all
    print(f"\nAll checks completed in {total_time:.2f}s")

    # Generate HTML report
    report_path = generate_report(results)
    print(f"Report saved to: {report_path}")

    # Exit code: 2 if any CRITICAL, 1 if any WARNING, else 0
    statuses = [r["status"] for r in results]
    if "CRITICAL" in statuses:
        raise SystemExit(2)
    elif "WARNING" in statuses:
        raise SystemExit(1)
    else:
        raise SystemExit(0)


if __name__ == "__main__":
    main()

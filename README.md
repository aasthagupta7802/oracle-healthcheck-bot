# Oracle Health-Check Bot
![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Oracle](https://img.shields.io/badge/Oracle-26ai_Free-red?logo=oracle&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

## Sample Report

![Health Check Report](assets/demo_report.png)

A Python-based automated health monitoring tool for Oracle databases. It runs six critical health checks, generates a styled HTML report with pass/warning/critical badges, and returns meaningful exit codes for integration with cron jobs or CI/CD pipelines.

---

## Problem Statement

Oracle DBAs spend a significant portion of their day manually running the same diagnostic queries across multiple databases - checking tablespace usage, hunting for blocking locks, verifying backup status, and reviewing long-running sessions. This manual approach has three major issues:

1. **It's slow and repetitive.** Running the same V$ and DBA_ view queries by hand every morning wastes 30-60 minutes that could go toward tuning or architecture work.
2. **It's error-prone.** Copy-pasting SQL into SQL*Plus or SQL Developer means a tired DBA might skip a check, misread a number, or forget to check one database in a multi-instance environment.
3. **There's no historical record.** Without a saved report, there's no way to compare today's tablespace growth against last week's, or prove to an auditor that backups were verified daily.

Commercial monitoring tools like Oracle Enterprise Manager (OEM) or Datadog solve this, but they require dedicated infrastructure, licensing costs, and significant setup time - overkill for a single-instance or development database.

---

## How This Project Solves It

This bot replaces the manual morning check routine with a single command:

```bash
python main.py
```

It connects to the target Oracle database using the lightweight `python-oracledb` thin-mode driver (no Oracle Client installation required), runs all enabled checks in sequence, and produces:

- **A timestamped HTML report** saved to the `reports/` directory with color-coded badges (green for PASS, amber for WARNING, red for CRITICAL) and detailed result tables.
- **A meaningful exit code** (0 = all clear, 1 = at least one warning, 2 = at least one critical finding) so the script can be wired into cron, Task Scheduler, or a CI/CD pipeline that alerts on non-zero exits.
- **Console output** showing each check's name, status, and execution time for quick terminal review.

### The Six Health Checks

| Check | What It Monitors | Why It Matters |
|---|---|---|
| **Tablespace Usage** | Percentage of allocated space consumed per tablespace | A full tablespace crashes inserts and can halt the application |
| **Long-Running Sessions** | Active sessions exceeding a configurable time threshold | Runaway queries consume CPU, hold locks, and degrade performance |
| **Invalid Objects** | Packages, views, triggers, or procedures in INVALID state | Invalid objects cause runtime ORA errors when the application calls them |
| **RMAN Backup Status** | Hours since the last successful RMAN backup completed | A missed backup window means potential data loss in a failure scenario |
| **Database Uptime** | Time since the instance was last started | An unexpected restart signals an ORA crash, OOM kill, or unplanned maintenance |
| **Blocking Locks** | Sessions holding locks that block other sessions from proceeding | Blocking chains freeze transactions, causing application timeouts and user complaints |

### Configuration-Driven

All thresholds are managed through a single `config.yaml` file - no code changes needed to adjust warning levels or disable a check:

```yaml
checks:
  tablespace_usage:
    enabled: true
    warn_pct: 80
    crit_pct: 90
  long_sessions:
    enabled: true
    threshold_minutes: 60
```

---

## Tech Stack

- **Python 3.10+**
- **python-oracledb** (thin mode) - Oracle database connectivity without Oracle Client
- **PyYAML** - configuration file parsing
- **Jinja2** - HTML report templating
- **python-dotenv** - environment variable management for credentials

---

## Project Structure

```
oracle-healthcheck-bot/
├── main.py               # Entry point - orchestrates checks and report generation
├── checks.py             # Six health check functions querying V$ and DBA_ views
├── config_loader.py      # Reads config.yaml with sensible defaults
├── report_generator.py   # Renders Jinja2 HTML report to reports/ directory
├── config.yaml           # Thresholds and enabled/disabled toggles per check
├── requirements.txt      # Python dependencies
├── test_connection.py    # Standalone script to verify database connectivity
├── seed_faults.sql       # SQL to plant known problems for testing
├── .env.example          # Credential template (copy to .env and fill in)
├── .gitignore            # Excludes .env, venv/, __pycache__/, reports/
├── templates/
│   └── report.html       # Jinja2 HTML template with CSS styling
└── reports/              # Generated reports (git-ignored)
```

---

## Quick Start

### Prerequisites

- Python 3.10 or later
- Oracle Database (tested with Oracle 26ai Free, compatible with 19c/21c/23ai)
- A database user with read-only access to V$ and DBA_ views

### 1. Clone and install dependencies

```bash
git clone https://github.com/aasthagupta7802/oracle-healthcheck-bot.git
cd oracle-healthcheck-bot
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
copy .env.example .env       # Windows
# cp .env.example .env       # Linux/Mac
```

Edit `.env` with your database credentials:

```
DB_USER=healthcheck_ro
DB_PASSWORD=your_password_here
DB_DSN=localhost:1521/FREEPDB1
```

### 3. Create the read-only database user (recommended)

```sql
-- Run as SYS or a DBA user
CREATE USER healthcheck_ro IDENTIFIED BY your_password_here;
GRANT CREATE SESSION TO healthcheck_ro;
GRANT SELECT_CATALOG_ROLE TO healthcheck_ro;
```

### 4. Test connectivity

```bash
python test_connection.py
```

### 5. Run the health check

```bash
python main.py
```

The HTML report is saved to the `reports/` directory. Open it in any browser.

---

## Exit Codes

| Code | Meaning |
|---|---|
| 0 | All checks passed |
| 1 | At least one check returned WARNING |
| 2 | At least one check returned CRITICAL |

These exit codes allow integration with scheduling tools. For example, a cron job can send an alert when the script exits non-zero.

---

## Testing with Seed Faults

The `seed_faults.sql` script plants four known problems in the database to verify each check catches real issues:

```bash
sqlplus sys/password@localhost:1521/FREEPDB1 as sysdba
@seed_faults.sql
```

Then re-run `python main.py` and confirm the report flags the planted faults.

---

## Customization

- **Add a new check:** Write a function in `checks.py` that accepts a connection and returns a dict with `status`, `message`, and `details` keys. Register it in the `CHECK_REGISTRY` dict in `main.py`.
- **Change thresholds:** Edit `config.yaml`. No code changes required.
- **Disable a check:** Set `enabled: false` for that check in `config.yaml`.

---

## Inspired By

- [angad777/oracle-health-check](https://github.com/angad777/oracle-health-check) - studied as reference material for Oracle monitoring patterns

---

## License

MIT

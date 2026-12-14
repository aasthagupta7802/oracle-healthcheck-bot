# Oracle Health-Check Bot

A Python CLI tool that connects to an Oracle database, runs six automated health checks, and produces a styled HTML report with pass/fail badges.

## Checks Performed

| # | Check | What it queries | Severity |
|---|-------|-----------------|----------|
| 1 | Tablespace Usage | `DBA_DATA_FILES`, `DBA_FREE_SPACE` | WARNING / CRITICAL |
| 2 | Long-Running Sessions | `V$SESSION` | WARNING |
| 3 | Invalid Objects | `DBA_OBJECTS` | WARNING |
| 4 | RMAN Backup Status | `V$RMAN_BACKUP_JOB_DETAILS` | CRITICAL |
| 5 | Database Uptime | `V$INSTANCE` | WARNING |
| 6 | Blocking Locks | `V$LOCK`, `V$SESSION`, `V$SESSION_WAIT` | CRITICAL |

## Tech Stack

- Python 3.10+
- `oracledb` (thin mode, no Oracle Client install needed)
- Oracle Database 23ai Free (Docker)
- Jinja2 for HTML reports
- YAML for configurable thresholds
- `python-dotenv` for secret management

## Quick Start

### 1. Start Oracle 23ai Free in Docker

```bash
docker run -d --name oracle23ai \
  -p 1521:1521 \
  -e ORACLE_PWD=YourStrongPassword1 \
  container-registry.oracle.com/database/free:latest
```

Wait about 2 minutes for it to become healthy:

```bash
docker logs -f oracle23ai   # look for "DATABASE IS READY TO USE"
```

### 2. Create a read-only user

Connect as SYSTEM and run:

```sql
ALTER SESSION SET CONTAINER = FREEPDB1;

CREATE USER healthcheck_ro IDENTIFIED BY HcBot2024secure;
GRANT CREATE SESSION TO healthcheck_ro;
GRANT SELECT_CATALOG_ROLE TO healthcheck_ro;
GRANT SELECT ANY DICTIONARY TO healthcheck_ro;
```

### 3. Set up the Python project

```bash
git clone https://github.com/aasthagupta7802/oracle-healthcheck-bot.git
cd oracle-healthcheck-bot

python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env with your credentials
```

### 4. Test the connection

```bash
python test_connection.py
```

### 5. Run all checks

```bash
python main.py
```

The report is saved to `reports/healthcheck_YYYYMMDD_HHMMSS.html`.

### 6. (Optional) Seed test faults

```bash
# Connect as SYSTEM and run seed_faults.sql to plant known problems
sqlplus system/YourStrongPassword1@localhost:1521/FREEPDB1 @seed_faults.sql
```

Then re-run `python main.py` to see WARNING / CRITICAL results.

## Configuration

Edit `config.yaml` to adjust thresholds or disable checks:

```yaml
checks:
  tablespace_usage:
    enabled: true
    warn_pct: 80
    crit_pct: 90
  long_sessions:
    enabled: false   # skip this check
```

## Project Structure

```
oracle-healthcheck-bot/
  .env.example        # credential template
  .gitignore
  config.yaml         # check thresholds
  config_loader.py    # YAML reader with defaults
  checks.py           # 6 health-check functions
  main.py             # CLI entry point
  report_generator.py # Jinja2 HTML builder
  seed_faults.sql     # test-fault planting script
  test_connection.py  # connection sanity check
  requirements.txt
  templates/
    report.html       # Jinja2 HTML template
  reports/            # generated reports (git-ignored)
```

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All checks passed |
| 1 | At least one WARNING |
| 2 | At least one CRITICAL |

## Inspired By

- [angad777/oracle-health-check](https://github.com/angad777/oracle-health-check) - studied query patterns for Oracle monitoring
- Oracle documentation for `V$` and `DBA_` views

## Author

**Aastha Gupta** - [GitHub](https://github.com/aasthagupta7802) | [LinkedIn](https://www.linkedin.com/in/aastha-gupta-359ab4212)

## License

MIT

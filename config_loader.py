"""
Reads config.yaml and returns check settings with safe defaults.
"""

import yaml
from pathlib import Path

DEFAULT_CONFIG = {
    "checks": {
        "tablespace_usage": {"enabled": True, "warn_pct": 80, "crit_pct": 90},
        "long_sessions": {"enabled": True, "threshold_minutes": 60},
        "invalid_objects": {"enabled": True},
        "backup_status": {"enabled": True, "max_hours_since_backup": 25},
        "uptime": {"enabled": True},
        "blocking_locks": {"enabled": True},
    }
}


def load_config(path: str = "config.yaml") -> dict:
    """Load YAML config, falling back to defaults for missing keys."""
    config_path = Path(path)
    if config_path.exists():
        with open(config_path, "r") as f:
            user_config = yaml.safe_load(f) or {}
    else:
        user_config = {}

    # Merge: user values override defaults
    merged = DEFAULT_CONFIG.copy()
    user_checks = user_config.get("checks", {})
    for check_name, defaults in DEFAULT_CONFIG["checks"].items():
        if check_name in user_checks:
            merged_check = defaults.copy()
            merged_check.update(user_checks[check_name])
            merged["checks"][check_name] = merged_check
        else:
            merged["checks"][check_name] = defaults

    return merged

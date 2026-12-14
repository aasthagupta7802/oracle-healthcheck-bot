"""
Renders health-check results into an HTML report using Jinja2.
Saves the file to the reports/ directory.
"""

import os
from datetime import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader


def generate_report(results: list[dict], output_dir: str = "reports") -> str:
    """
    Build an HTML report from a list of check-result dicts.
    Returns the path of the saved file.
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("report.html")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filename = f"healthcheck_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    output_path = os.path.join(output_dir, filename)

    overall = "PASS"
    for r in results:
        if r["status"] == "CRITICAL":
            overall = "CRITICAL"
            break
        if r["status"] == "WARNING" and overall != "CRITICAL":
            overall = "WARNING"

    html = template.render(
        timestamp=timestamp,
        overall=overall,
        results=results,
    )

    with open(output_path, "w") as f:
        f.write(html)

    return output_path

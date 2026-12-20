"""Rebuild every generated artefact of the ITT117 video game sales portfolio, in order.

Usage (from the project root):
    python scripts/run_all.py
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent

STEPS = [
    ("clean_data.py", "Clean raw CSV -> data/clean/video_games_clean.csv, cleaning log, removed rows"),
    ("build_database.py", "SQLite schema, CSV imports, query outputs (deliverables/03_SQL)"),
    ("build_sql_emulator.py", "Embed video_games.db for the in-page SQL emulator (assets/js/sql-data.js)"),
    ("make_query_screenshots.py", "Screenshot each SQL query and its result (deliverables/03_SQL/query_screenshots)"),
    ("project_facts.py", "Recompute data/project_facts.json from the cleaned data"),
    ("make_schema.py", "Render deliverables/01_Problem_Definition/04_Schema_Diagram.svg/.png"),
    ("make_charts.py", "Render the two Part 2 chart PNGs"),
    ("build_dashboard.py", "Dashboard HTML and dashboard screenshot"),
    ("build_documents.py", "All DOCX/Markdown reports and evidence CSVs"),
]


def main() -> int:
    for i, (script, label) in enumerate(STEPS, 1):
        path = SCRIPT_DIR / script
        if not path.exists():
            print(f"[{i}/{len(STEPS)}] MISSING {script}", flush=True)
            return 1
        t0 = time.time()
        print(f"[{i}/{len(STEPS)}] {script} - {label}", flush=True)
        res = subprocess.run([sys.executable, str(path)], cwd=str(SCRIPT_DIR.parent))
        if res.returncode != 0:
            print(f"FAILED: {script} (exit code {res.returncode})", flush=True)
            return res.returncode
        print(f"        done in {time.time() - t0:.1f}s", flush=True)
    print(f"All {len(STEPS)} steps completed successfully.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

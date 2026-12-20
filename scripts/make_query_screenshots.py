"""Render one PNG screenshot per SQL query (SQL text + formatted result table) via headless Chrome."""
from __future__ import annotations

import html
import json
import subprocess
from pathlib import Path

from PIL import Image

from common import DELIVERABLES

SQL_DIR = DELIVERABLES / "03_SQL"
OUT = SQL_DIR / "query_screenshots"
OUT.mkdir(parents=True, exist_ok=True)
RESULTS = json.loads((SQL_DIR / "query_outputs" / "_results.json").read_text(encoding="utf-8"))
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
BG = "#eef2f7"

COL_LABELS = {
    "name": "Game", "platform_name": "Platform", "year_of_release": "Year", "genre_name": "Genre",
    "global_sales": "Global (M)", "critic_score": "Critic", "user_score": "User",
    "global_sales_m": "Global (M)", "north_america_m": "N. America (M)", "europe_m": "Europe (M)",
    "japan_m": "Japan (M)", "other_m": "Other (M)",
    "na_share_pct": "NA share", "eu_share_pct": "EU share", "jp_share_pct": "JP share",
    "other_share_pct": "Other share",
    "games": "Games", "games_published": "Games", "games_released": "Games",
    "total_sales_m": "Sales (M)", "avg_sales_m": "Avg / game (M)", "scored_games": "Scored",
    "avg_critic_score": "Avg critic", "avg_user_score": "Avg user", "avg_critic_minus_user": "Critic/10 - user",
    "pct_without_critic": "No critic score", "publisher_name": "Publisher", "market_share_pct": "Share",
    "platform_family": "Platform family", "na_m": "NA (M)", "eu_m": "EU (M)", "jp_m": "JP (M)",
    "sales_tier": "Sales tier", "release_year": "Year", "yoy_change_m": "YoY change (M)",
    "genre_rank": "Rank",
}
PCT_COLS = {"na_share_pct", "eu_share_pct", "jp_share_pct", "other_share_pct", "pct_without_critic",
            "market_share_pct"}
ONE_DEC = {"avg_critic_score", "avg_user_score", "avg_critic_minus_user", "yoy_change_m", "jp_share_pct"}


def fmt_cell(col: str, v) -> str:
    if v is None:
        return "–"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        if col in {"year_of_release", "release_year", "genre_rank"}:
            return str(v)
        return f"{v:,}"
    if isinstance(v, float):
        if col in PCT_COLS:
            return f"{v:.1f}%"
        if col in ONE_DEC:
            return f"{v:,.1f}"
        if abs(v - round(v)) < 1e-9 and abs(v) >= 100:
            return f"{v:,.0f}"
        return f"{v:,.2f}"
    return str(v)


PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:{bg};font-family:"Segoe UI",Arial,sans-serif;color:#1e293b;padding:26px}}
  .card{{width:1148px;background:#fff;border:1px solid #dbe4ee;border-radius:14px;overflow:hidden;box-shadow:0 10px 26px rgba(15,46,84,.10)}}
  .bar{{display:flex;align-items:center;justify-content:space-between;background:#0f2e54;padding:14px 22px}}
  .bar .t{{color:#fff;font-size:18px;font-weight:700;letter-spacing:-.01em}}
  .bar .t span{{color:#9cc1e6;font-weight:600;margin-right:10px}}
  .bar .badge{{font:600 11px Consolas,monospace;color:#cfe0f3;background:#1b4270;border:1px solid #2c5b94;border-radius:20px;padding:4px 12px}}
  .sec{{padding:16px 22px 4px;font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#64748b}}
  pre{{margin:8px 22px 0;background:#f6f9fc;border:1px solid #dbe4ee;border-radius:10px;padding:14px 16px;font:12.5px/1.55 Consolas,"Courier New",monospace;color:#1e293b;white-space:pre}}
  .meta{{display:flex;align-items:center;justify-content:space-between;padding:14px 22px 8px}}
  .meta .l{{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#64748b}}
  .meta .r{{font:600 12px Consolas,monospace;color:#1a4f8c;background:#e3ecf8;border-radius:20px;padding:3px 12px}}
  .tw{{padding:4px 22px 22px}}
  table{{width:100%;border-collapse:collapse;font-size:13px}}
  th{{background:#0f2e54;color:#fff;text-align:left;font-weight:600;padding:8px 10px;white-space:nowrap}}
  td{{padding:7px 10px;border-bottom:1px solid #e6edf5;white-space:nowrap}}
  tr:nth-child(even) td{{background:#f7fafd}}
  td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}
  td.k{{font-weight:600;color:#0f2e54}}
</style></head><body>
<div class="card">
  <div class="bar"><div class="t"><span>{qid}</span>{title}</div><div class="badge">{db}</div></div>
  <div class="sec">SQL query</div>
  <pre>{sql}</pre>
  <div class="meta"><div class="l">Query result</div><div class="r">{n} row{s} returned</div></div>
  <div class="tw"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>
</div>
</body></html>
"""


def render(q) -> Path:
    cols = q["columns"]
    qid = q["id"].upper()
    numeric = {c for c in cols if any(isinstance(r[i], (int, float)) for r in q["rows"][:20] for i, cc in enumerate(cols) if cc == c)}

    def th(i, c):
        cls = ' class="n"' if c in numeric else ""
        return f'<th{cls}>{html.escape(COL_LABELS.get(c, c.replace("_", " ").title()))}</th>'

    def td(r, i, c):
        v = fmt_cell(c, r[i])
        cls = "n" if c in numeric else ""
        if i == 0 and c not in numeric:
            cls = "k"
        if cls:
            return f'<td class="{cls}">{html.escape(v)}</td>'
        return f"<td>{html.escape(v)}</td>"

    head = "".join(th(i, c) for i, c in enumerate(cols))
    body = "".join("<tr>" + "".join(td(r, i, c) for i, c in enumerate(cols)) + "</tr>" for r in q["rows"])
    page = PAGE.format(
        bg=BG, qid=qid, title=html.escape(q["title"]), db="SQLite · video_games.db",
        sql=html.escape(q["sql"].strip()), n=f"{q['row_count']:,}", s="" if q["row_count"] == 1 else "s",
        head=head, body=body,
    )
    slug = q["csv"].removesuffix(".csv")
    html_path = OUT / f"_{qid.lower()}.html"
    png_path = OUT / f"{slug}.png"
    html_path.write_text(page, encoding="utf-8")
    sql_lines = q["sql"].strip().count("\n") + 1
    est_h = 250 + sql_lines * 20 + (q["row_count"] + 1) * 34 + 40
    if not CHROME.exists():
        print("Chrome not found, skipping", png_path.name)
        return png_path
    cmd = [str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--force-device-scale-factor=2", f"--window-size=1200,{max(est_h, 500)}",
           f"--screenshot={png_path}", html_path.resolve().as_uri()]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    html_path.unlink(missing_ok=True)
    if res.returncode != 0 or not png_path.exists():
        print("FAILED", png_path.name, res.returncode, res.stderr[-200:])
        return png_path
    im = Image.open(png_path).convert("RGB")
    bg = im.getpixel((2, 2))
    px = im.load()
    w, h = im.size
    left, top, right, bottom = w, h, 0, 0
    step = 2
    for y in range(0, h, step):
        for x in range(0, w, step):
            p = px[x, y]
            if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > 12:
                if x < left: left = x
                if x > right: right = x
                if y < top: top = y
                if y > bottom: bottom = y
    pad = 16
    box = (max(0, left - pad), max(0, top - pad), min(w, right + pad), min(h, bottom + pad))
    im.crop(box).save(png_path, optimize=True)
    print("wrote", png_path.relative_to(DELIVERABLES.parent).as_posix(), im.crop(box).size)
    return png_path


def main():
    for q in RESULTS["queries"]:
        render(q)


if __name__ == "__main__":
    main()

"""Render the two Part 2 exploratory charts (SVG -> PNG via headless Chrome)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from common import DELIVERABLES

OUT = DELIVERABLES / "02_Excel_Cleaning" / "charts"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
FACTS = json.loads((DELIVERABLES.parent / "data" / "project_facts.json").read_text(encoding="utf-8"))
FONT = "Inter,Segoe UI,Arial,sans-serif"


def render_svg(svg: str, width: int, height: int, name: str):
    svg_path = OUT / f"{name}.svg"
    png_path = OUT / f"{name}.png"
    svg_path.write_text(svg, encoding="utf-8")
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:#ffffff}}'
            f'svg{{display:block}}</style></head><body>{svg}</body></html>')
    tmp = OUT / f"_{name}.html"
    tmp.write_text(html, encoding="utf-8")
    if CHROME.exists():
        cmd = [str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
               "--force-device-scale-factor=2", f"--window-size={width},{height}", f"--screenshot={png_path}", tmp.resolve().as_uri()]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        print(name, "rc", res.returncode, png_path.exists())
    tmp.unlink(missing_ok=True)
    return png_path


def genre_chart():
    W, H = 1000, 600
    genres = list(FACTS["genres"].items())
    pad = {"l": 150, "r": 110, "t": 92, "b": 34}
    maxv = max(v["sales"] for _, v in genres)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="32" y="42" font-size="22" font-weight="700" fill="#111a2b">Global Sales by Genre, 1980&#8211;2016</text>',
         f'<text x="32" y="66" font-size="12.5" fill="#64748b">Total worldwide retail sales in millions of units &#183; 16,717 cleaned game releases</text>']
    row_h = (H - pad["t"] - pad["b"]) / len(genres)
    bw = W - pad["l"] - pad["r"]
    colors = ["#0f2e54", "#143d6e", "#1a4f8c", "#225fa6", "#2f7ac4", "#4b90d1", "#69a7dd", "#86bce7", "#a2cff0", "#b9daf3", "#cbe4f6", "#d9ecf9"]
    for i, (g, v) in enumerate(genres):
        y = pad["t"] + i * row_h
        bh = min(24, row_h * 0.66)
        by = y + (row_h - bh) / 2
        w = v["sales"] / maxv * bw
        p.append(f'<text x="{pad["l"] - 12}" y="{y + row_h / 2 + 4.5}" text-anchor="end" font-size="12.5" font-weight="600" fill="#334155">{escape(g)}</text>')
        p.append(f'<rect x="{pad["l"]}" y="{by:.1f}" width="{bw}" height="{bh:.1f}" rx="4" fill="#f1f5f9"/>')
        p.append(f'<rect x="{pad["l"]}" y="{by:.1f}" width="{w:.1f}" height="{bh:.1f}" rx="4" fill="{colors[i]}"/>')
        p.append(f'<text x="{pad["l"] + w + 9:.1f}" y="{y + row_h / 2 + 4.5}" font-size="12" font-weight="700" fill="#0f2e54">{v["sales"]:,.1f}M</text>')
        p.append(f'<text x="{pad["l"] + w + 68:.1f}" y="{y + row_h / 2 + 4.5}" font-size="10.5" fill="#94a3b8">({v["share_pct"]:.1f}%)</text>')
    p.append(f'<text x="32" y="{H - 12}" font-size="10.5" fill="#94a3b8">Source: Video Game Sales with Ratings (Kaggle / VGChartz) &#183; cleaned in Part 2 &#183; totals are right-skewed, see Outliers tab</text>')
    p.append("</svg>")
    return render_svg("\n".join(p), W, H, "sales_by_genre")


def year_chart():
    W, H = 1000, 560
    yearly = {int(k): v for k, v in FACTS["yearly"].items()}
    years = sorted(yearly)
    pad = {"l": 66, "r": 34, "t": 96, "b": 48}
    maxv = max(v["sales"] for v in yearly.values())
    nice_max = 750
    x0, x1 = pad["l"], W - pad["r"]
    y0, y1 = H - pad["b"], pad["t"]

    def X(y):
        return x0 + (y - years[0]) / (years[-1] - years[0]) * (x1 - x0)

    def Y(v):
        return y0 - v / nice_max * (y0 - y1)

    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="32" y="42" font-size="22" font-weight="700" fill="#111a2b">Global Sales by Release Year, 1980&#8211;2016</text>',
         f'<text x="32" y="66" font-size="12.5" fill="#64748b">Total worldwide retail sales in millions of units &#183; 4 records dated after the 2016 snapshot excluded</text>',
         '<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#2f7ac4" stop-opacity="0.30"/><stop offset="100%" stop-color="#2f7ac4" stop-opacity="0.02"/></linearGradient></defs>']
    for gv in range(0, nice_max + 1, 150):
        gy = Y(gv)
        p.append(f'<line x1="{x0}" x2="{x1}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="#e8eef5" stroke-width="1"/>')
        p.append(f'<text x="{x0 - 10}" y="{gy + 4:.1f}" text-anchor="end" font-size="11" fill="#94a3b8">{gv}</text>')
    pts = [(X(y), Y(yearly[y]["sales"])) for y in years]
    path_d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    area_d = path_d + f" L{pts[-1][0]:.1f},{y0} L{pts[0][0]:.1f},{y0} Z"
    p.append(f'<path d="{area_d}" fill="url(#g)"/>')
    p.append(f'<path d="{path_d}" fill="none" stroke="#1a4f8c" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>')
    for (px, py), y in zip(pts, years):
        peak = y == FACTS["peak_year"]
        p.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{5 if peak else 2.8}" fill="{"#e9a23b" if peak else "#ffffff"}" stroke="{"#b97a14" if peak else "#1a4f8c"}" stroke-width="1.8"/>')
        if y % 4 == 0 or y in (2016,):
            p.append(f'<text x="{px:.1f}" y="{y0 + 20}" text-anchor="middle" font-size="11" fill="#94a3b8">{y}</text>')
    # annotations
    pk = FACTS["peak_year"]
    px, py = X(pk), Y(yearly[pk]["sales"])
    p.append(f'<text x="{px:.1f}" y="{py - 16:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#0f2e54">{pk} peak: {yearly[pk]["sales"]:.1f}M</text>')
    p.append(f'<text x="{px:.1f}" y="{py - 32:.1f}" text-anchor="middle" font-size="10.5" fill="#64748b">{yearly[pk]["games"]:,} titles released that year</text>')
    px2, py2 = X(2016), Y(yearly[2016]["sales"])
    p.append(f'<text x="{px2 - 8:.1f}" y="{py2 + 30:.1f}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0f2e54">2016: {yearly[2016]["sales"]:.1f}M</text>')
    p.append(f'<line x1="{x0}" x2="{x1}" y1="{y0}" y2="{y0}" stroke="#cbd5e1" stroke-width="1"/>')
    p.append(f'<text x="32" y="{H - 10}" font-size="10.5" fill="#94a3b8">Source: Video Game Sales with Ratings (Kaggle / VGChartz) &#183; cleaned in Part 2 &#183; retail only: digital storefront sales are not captured</text>')
    p.append("</svg>")
    return render_svg("\n".join(p), W, H, "sales_by_year")


if __name__ == "__main__":
    print(genre_chart())
    print(year_chart())

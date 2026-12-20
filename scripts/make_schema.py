"""Generate the relational schema diagram (SVG + PNG via headless Chrome)."""
from __future__ import annotations

import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from common import DELIVERABLES

OUT = DELIVERABLES / "01_Problem_Definition"
OUT.mkdir(parents=True, exist_ok=True)
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

W, H = 1240, 830
NAVY = "#0f2e54"
NAVY_ROW = "#1a4f8c"


def badge(x, y, text, kind):
    colors = {
        "PK": ("#fef3c7", "#92400e"),
        "FK": ("#ccfbf1", "#115e59"),
        "UQ": ("#e0e7ff", "#3730a3"),
        "NULL": ("#f1f5f9", "#64748b"),
    }[kind]
    w = 8 + len(text) * 6.2
    return (f'<rect x="{x:.1f}" y="{y - 10:.1f}" width="{w:.1f}" height="15" rx="3.5" fill="{colors[0]}"/>'
            f'<text x="{x + w / 2:.1f}" y="{y + 1.5:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" '
            f'font-family="Consolas,Menlo,monospace" fill="{colors[1]}">{text}</text>')


def box(x, y, w, title, subtitle, cols, footer=None):
    header_h = 34
    row_h = 32
    h = header_h + row_h * len(cols) + (26 if footer else 0)
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2" filter="url(#shadow)"/>']
    parts.append(f'<path d="M{x + 10},{y} H{x + w - 10} Q{x + w},{y} {x + w},{y + 10} V{y + header_h} H{x} V{y + 10} Q{x},{y} {x + 10},{y} Z" fill="{NAVY}"/>')
    parts.append(f'<text x="{x + 14}" y="{y + 22}" font-size="13.5" font-weight="700" font-family="Inter,Segoe UI,Arial,sans-serif" fill="#ffffff">{escape(title)}</text>')
    parts.append(f'<text x="{x + w - 12}" y="{y + 21.5}" text-anchor="end" font-size="10" font-family="Inter,Segoe UI,Arial,sans-serif" fill="#9cc1e6">{escape(subtitle)}</text>')
    for i, (name, typ, keys) in enumerate(cols):
        ry = y + header_h + i * row_h
        if i % 2 == 1:
            parts.append(f'<rect x="{x + 1}" y="{ry}" width="{w - 2}" height="{row_h}" fill="#f8fafc"/>')
        parts.append(f'<text x="{x + 14}" y="{ry + 21}" font-size="11.5" font-weight="600" font-family="Consolas,Menlo,monospace" fill="#111a2b">{escape(name)}</text>')
        # type right side
        parts.append(f'<text x="{x + w - 12}" y="{ry + 21}" text-anchor="end" font-size="9.5" font-family="Consolas,Menlo,monospace" fill="#64748b">{escape(typ)}</text>')
        bx = x + 14 + len(name) * 6.9 + 8
        for k in keys:
            parts.append(badge(bx, ry + 21, k, k))
            bx += 8 + len(k) * 6.2 + 5
    if footer:
        parts.append(f'<text x="{x + 14}" y="{y + h - 9}" font-size="9.5" font-style="italic" font-family="Inter,Segoe UI,Arial,sans-serif" fill="#64748b">{escape(footer)}</text>')
    return "\n".join(parts), h


def diamond(x, y, label, color="#475569"):
    return (f'<rect x="{x - 17}" y="{y - 10}" width="34" height="20" rx="10" fill="#ffffff" stroke="#cbd5e1"/>'
            f'<text x="{x}" y="{y + 3.5}" text-anchor="middle" font-size="9.5" font-weight="700" font-family="ASCII,Consolas,monospace" fill="{color}">{label}</text>')


def build_svg():
    p = []
    p.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Inter,Segoe UI,Arial,sans-serif">')
    p.append('<defs><filter id="shadow" x="-5%" y="-5%" width="110%" height="115%"><feDropShadow dx="0" dy="1.5" stdDeviation="2" flood-color="#0f2e54" flood-opacity="0.08"/></filter>'
             '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#64748b"/></marker></defs>')
    p.append(f'<rect width="{W}" height="{H}" fill="#f4f7fb"/>')
    p.append(f'<text x="40" y="42" font-size="23" font-weight="700" fill="#111a2b" letter-spacing="-0.3">Relational Schema &mdash; video_games.db (SQLite)</text>')
    p.append('<text x="40" y="64" font-size="12.5" fill="#64748b">ITT117 Final Project &middot; Part 1 schema diagram (implemented in Part 3) &middot; 6 related tables, surrogate primary key game_id, 5 foreign keys, 0 orphan rows.</text>')

    # Legend
    p.append(badge(956, 38, "PK", "PK"))
    p.append('<text x="988" y="39.5" font-size="10.5" fill="#475569">Primary key</text>')
    p.append(badge(1060, 38, "FK", "FK"))
    p.append('<text x="1092" y="39.5" font-size="10.5" fill="#475569">Foreign key</text>')
    p.append('<line x1="956" y1="56" x2="994" y2="56" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)"/>')
    p.append('<text x="1002" y="59.5" font-size="10" fill="#64748b">many rows point to one parent row</text>')

    # Boxes
    platforms, _ = box(40, 105, 265, "platforms", "31 rows", [
        ("platform_id", "INTEGER", ["PK"]),
        ("platform_name", "TEXT", ["UQ"]),
        ("platform_family", "TEXT", []),
    ], footer="7 families: Sony PlayStation, Nintendo, ...")
    genres, _ = box(40, 280, 265, "genres", "12 rows", [
        ("genre_id", "INTEGER", ["PK"]),
        ("genre_name", "TEXT", ["UQ"]),
    ])
    publishers, _ = box(40, 420, 265, "publishers", "581 rows", [
        ("publisher_id", "INTEGER", ["PK"]),
        ("publisher_name", "TEXT", ["UQ"]),
    ], footer="580 named + 'Unknown Publisher'")

    games, _ = box(470, 105, 350, "games", "16,717 rows", [
        ("game_id", "TEXT", ["PK"]),
        ("name", "TEXT", []),
        ("platform_id", "INTEGER", ["FK"]),
        ("genre_id", "INTEGER", ["FK"]),
        ("publisher_id", "INTEGER", ["FK"]),
        ("developer", "TEXT", []),
        ("year_of_release", "INTEGER", ["NULL"]),
        ("rating", "TEXT", []),
        ("sales_tier", "TEXT", []),
        ("review_status", "TEXT", []),
    ], footer="one row per game release (G00001 - G16717)")

    sales, _ = box(955, 105, 250, "sales", "16,717 rows", [
        ("game_id", "TEXT", ["PK", "FK"]),
        ("na_sales", "REAL", []),
        ("eu_sales", "REAL", []),
        ("jp_sales", "REAL", []),
        ("other_sales", "REAL", []),
        ("global_sales", "REAL", []),
    ], footer="millions of units, CHECK >= 0")

    reviews, _ = box(955, 440, 250, "reviews", "16,717 rows", [
        ("game_id", "TEXT", ["PK", "FK"]),
        ("critic_score", "INTEGER", ["NULL"]),
        ("critic_count", "INTEGER", []),
        ("user_score", "REAL", ["NULL"]),
        ("user_count", "INTEGER", []),
    ], footer="scores NULL when genuinely missing")

    p += [platforms, genres, publishers, games, sales, reviews]

    # ---- connectors: dimensions -> games (N:1)
    def elbow(x1, y1, x2, y2, cx, label, label_xy):
        return (f'<path d="M{x1},{y1} H{cx} V{y2} H{x2}" fill="none" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)"/>'
                f'<circle cx="{x1 + 7}" cy="{y1}" r="3.2" fill="#64748b"/>' + diamond(label_xy[0], label_xy[1], label))

    # platform_id row center in games: y = 105 + 34 + 2*32 + 16 = 219
    p.append(elbow(305, 172, 470, 219, 372, "N:1", (338, 186)))
    # genre_id: 105 + 34 + 3*32 + 16 = 251
    p.append(elbow(305, 320, 470, 251, 392, "N:1", (346, 300)))
    # publisher_id: 105 + 34 + 4*32 + 16 = 283
    p.append(elbow(305, 452, 470, 283, 354, "N:1", (330, 408)))

    # ---- 1:1 connectors games -> sales / reviews
    p.append('<line x1="820" y1="155" x2="955" y2="155" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)"/>')
    p.append('<circle cx="827" cy="155" r="3.2" fill="#64748b"/>' + diamond(886, 155, "1:1"))
    p.append('<line x1="820" y1="490" x2="955" y2="490" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)"/>')
    p.append('<circle cx="827" cy="490" r="3.2" fill="#64748b"/>' + diamond(886, 490, "1:1"))

    # ---- notes panel
    ny = 685
    p.append(f'<rect x="40" y="{ny}" width="505" height="132" rx="10" fill="#ffffff" stroke="#e2e8f0"/>')
    p.append(f'<text x="58" y="{ny + 25}" font-size="12.5" font-weight="700" fill="{NAVY}">Why a surrogate key?</text>')
    notes1 = [
        "The natural key (Name + Platform + Year_of_Release) is not unique:",
        "Madden NFL 13 (PS3, 2012) appears twice with different sales records",
        "(2.56M and 0.01M), and 269 rows have no release year at all.",
        "Part 2 therefore adds Game_ID (G00001-G16717) as a single-column key;",
        "every fact table joins on it and foreign keys are enforced by SQLite.",
    ]
    for i, t in enumerate(notes1):
        p.append(f'<text x="58" y="{ny + 45 + i * 15.5}" font-size="10.5" fill="#475569">{escape(t)}</text>')

    p.append(f'<rect x="560" y="{ny}" width="645" height="132" rx="10" fill="#ffffff" stroke="#e2e8f0"/>')
    p.append(f'<text x="578" y="{ny + 25}" font-size="12.5" font-weight="700" fill="{NAVY}">Normalisation &amp; integrity</text>')
    notes2 = [
        "3NF design: three dimension tables (platforms, genres, publishers) + one entity table (games)",
        "+ two 1:1 fact tables (sales, reviews). No repeating groups; every non-key column depends on its own key.",
        "Indexes on games(platform_id, genre_id, publisher_id, year_of_release) and platforms(platform_family).",
        "Validation queries: PRAGMA foreign_key_check returned 0 violations; all 16,717 games have 1 sales row and 1 reviews row.",
        "Convenience view vw_game_profile flattens all six tables for ad-hoc SELECTs.",
    ]
    for i, t in enumerate(notes2):
        p.append(f'<text x="578" y="{ny + 45 + i * 15.5}" font-size="10.5" fill="#475569">{escape(t)}</text>')

    p.append('</svg>')
    return "\n".join(p)


def main():
    svg = build_svg()
    svg_path = OUT / "04_Schema_Diagram.svg"
    svg_path.write_text(svg, encoding="utf-8")
    png_path = OUT / "04_Schema_Diagram.png"
    html = f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;padding:0;background:#f4f7fb}}svg{{display:block}}</style></head><body>{svg}</body></html>'
    tmp = OUT / "_schema_preview.html"
    tmp.write_text(html, encoding="utf-8")
    if CHROME.exists():
        cmd = [str(CHROME), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
               "--force-device-scale-factor=2", f"--window-size={W},{H}", f"--screenshot={png_path}", tmp.resolve().as_uri()]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        print("schema png:", res.returncode, png_path.exists())
    tmp.unlink(missing_ok=True)
    print("wrote", svg_path)


if __name__ == "__main__":
    main()

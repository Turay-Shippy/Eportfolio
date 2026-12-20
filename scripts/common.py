"""Shared cleaning rules for the ITT117 video game sales project.

Every deliverable (clean CSV, Excel workbook, SQLite database, dashboard,
portfolio page) reads from `load_clean()` so the numbers stay consistent.
"""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "Video_Games_Sales_as_at_22_Dec_2016.csv"
CLEAN_CSV = ROOT / "data" / "clean" / "video_games_clean.csv"
DELIVERABLES = ROOT / "deliverables"
TODAY = dt.date(2026, 12, 15)  # fixed "today" so every artifact agrees
CUTOFF_YEAR = 2016

RAW_COLUMNS = [
    "Name", "Platform", "Year_of_Release", "Genre", "Publisher",
    "NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales",
    "Critic_Score", "Critic_Count", "User_Score", "User_Count",
    "Developer", "Rating",
]

PLATFORM_FAMILY = {
    "PS": "Sony PlayStation", "PS2": "Sony PlayStation", "PS3": "Sony PlayStation",
    "PS4": "Sony PlayStation", "PSP": "Sony PlayStation", "PSV": "Sony PlayStation",
    "XB": "Microsoft Xbox", "X360": "Microsoft Xbox", "XOne": "Microsoft Xbox",
    "Wii": "Nintendo", "WiiU": "Nintendo", "NES": "Nintendo", "SNES": "Nintendo",
    "N64": "Nintendo", "GC": "Nintendo", "GB": "Nintendo", "GBA": "Nintendo",
    "DS": "Nintendo", "3DS": "Nintendo",
    "GEN": "Sega", "SCD": "Sega", "SAT": "Sega", "DC": "Sega", "GG": "Sega",
    "PC": "PC", "2600": "Atari",
    "NG": "Other / Retro", "WS": "Other / Retro", "3DO": "Other / Retro",
    "TG16": "Other / Retro", "PCFX": "Other / Retro",
}

CLEAN_COLUMNS = [
    "Game_ID", "Name", "Platform", "Platform_Family", "Year_of_Release",
    "Release_Date", "Genre", "Publisher", "Developer", "Rating",
    "NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales",
    "Critic_Score", "Critic_Count", "User_Score", "User_Count",
    "Sales_Tier", "Critic_User_Gap", "JP_Share_Pct", "Years_Since_Release",
    "Review_Status", "Sales_Check", "Duplicate_Flag", "Year_Flag",
]


def _num(value: str):
    value = (value or "").strip()
    if value in ("", "N/A", "tbd"):
        return None
    try:
        f = float(value)
    except ValueError:
        return None
    return int(f) if f.is_integer() else f


def _int_like(value):
    return "" if value is None else int(value)


def _float_like(value):
    return "" if value is None else float(value)


def sales_tier(global_sales: float) -> str:
    if global_sales >= 10:
        return "Blockbuster"
    if global_sales >= 1:
        return "Major"
    if global_sales >= 0.1:
        return "Modest"
    return "Niche"


def review_status(critic_score) -> str:
    if critic_score is None:
        return "Unscored"
    if critic_score >= 75:
        return "Generally Positive"
    if critic_score >= 50:
        return "Mixed"
    return "Generally Negative"


def years_since_release(year, today: dt.date = TODAY):
    if year is None:
        return None
    # DATEDIF(DATE(year,12,31), TODAY(), "Y")
    ref = dt.date(int(year), 12, 31)
    if ref > today:
        return 0
    years = today.year - ref.year - ((today.month, today.day) < (ref.month, ref.day))
    return years


def load_clean():
    """Return (cleaned_rows, stats) applying the documented cleaning rules."""
    with open(RAW_CSV, encoding="utf-8-sig", newline="") as fh:
        raw = list(csv.DictReader(fh))

    stats = {
        "raw_rows": len(raw),
        "raw_cols": len(RAW_COLUMNS),
        "trimmed_cells": 0,
        "trimmed_rows": 0,
        "removed_rows": [],
        "sentinel_year": 0,
        "sentinel_user_tbd": 0,
        "publisher_na": 0,
        "developer_blank": 0,
        "rating_blank": 0,
        "year_anomaly": [],
        "sales_mismatch": [],
        "potential_dupes": [],
        "lowercase_names": 0,
    }

    trimmed = []
    for r in raw:
        if any(r[c] != r[c].strip() for c in RAW_COLUMNS):
            stats["trimmed_rows"] += 1
            stats["trimmed_cells"] += sum(1 for c in RAW_COLUMNS if r[c] != r[c].strip())
        trimmed.append({c: r[c].strip() for c in RAW_COLUMNS})

    kept = []
    for r in trimmed:
        if r["Name"] == "" or r["Genre"] == "":
            stats["removed_rows"].append({
                "Name": r["Name"], "Platform": r["Platform"], "Year_of_Release": r["Year_of_Release"],
                "Genre": r["Genre"], "Publisher": r["Publisher"], "Global_Sales": r["Global_Sales"],
                "Reason": "Missing Name and Genre - unusable record",
            })
            continue
        kept.append(r)

    # duplicate scan on the kept (trimmed) rows
    dup_groups = {}
    for r in kept:
        dup_groups.setdefault((r["Name"], r["Platform"], r["Year_of_Release"]), []).append(r)
    potential_dupe_keys = {k for k, v in dup_groups.items() if len(v) > 1}

    rows = []
    for idx, r in enumerate(kept, start=1):
        year = _num(r["Year_of_Release"])
        year_int = int(year) if year is not None else None
        if r["Year_of_Release"] == "N/A":
            stats["sentinel_year"] += 1
        if r["User_Score"] == "tbd":
            stats["sentinel_user_tbd"] += 1
        publisher = r["Publisher"]
        if publisher in ("", "N/A"):
            stats["publisher_na"] += 1
            publisher = "Unknown Publisher"
        developer = r["Developer"]
        if developer == "":
            stats["developer_blank"] += 1
            developer = "Unknown Developer"
        rating = r["Rating"]
        if rating == "":
            stats["rating_blank"] += 1
            rating = "Unrated"

        na = float(r["NA_Sales"]); eu = float(r["EU_Sales"]); jp = float(r["JP_Sales"])
        other = float(r["Other_Sales"]); glob = float(r["Global_Sales"])
        critic = _num(r["Critic_Score"]); critic_count = _num(r["Critic_Count"])
        user = _num(r["User_Score"]); user_count = _num(r["User_Count"])

        mismatch = round(abs(glob - round(na + eu + jp + other, 2)), 2) >= 0.02
        if mismatch:
            stats["sales_mismatch"].append({
                "Game_ID": f"G{idx:05d}", "Name": r["Name"], "Platform": r["Platform"],
                "Year_of_Release": year_int, "Region_Sum": round(na + eu + jp + other, 2),
                "Global_Sales": glob, "Difference": round(glob - (na + eu + jp + other), 2),
            })

        dup_flag = ""
        if (r["Name"], r["Platform"], r["Year_of_Release"]) in potential_dupe_keys:
            dup_flag = "Review: same title/platform/year"
            stats["potential_dupes"].append({
                "Game_ID": f"G{idx:05d}", "Name": r["Name"], "Platform": r["Platform"],
                "Year_of_Release": year_int, "Global_Sales": glob,
                "Note": "Retained - separate sales record for same title/platform/year",
            })

        year_flag = ""
        if year_int is None:
            year_flag = "Year unknown"
        elif year_int > CUTOFF_YEAR:
            year_flag = "After 2016 cutoff"
            stats["year_anomaly"].append({
                "Game_ID": f"G{idx:05d}", "Name": r["Name"], "Platform": r["Platform"],
                "Year_of_Release": year_int, "Global_Sales": glob,
            })
        else:
            year_flag = "OK"

        gap = None
        if critic is not None and user is not None:
            gap = round(critic / 10 - user, 2)
        jp_share = f"{jp / glob * 100:.1f}%" if glob else ""
        release_date = f"{year_int}-12-31" if year_int is not None else ""

        rows.append({
            "Game_ID": f"G{idx:05d}",
            "Name": r["Name"],
            "Platform": r["Platform"],
            "Platform_Family": PLATFORM_FAMILY.get(r["Platform"], "Other / Retro"),
            "Year_of_Release": year_int,
            "Release_Date": release_date,
            "Genre": r["Genre"],
            "Publisher": publisher,
            "Developer": developer,
            "Rating": rating,
            "NA_Sales": na, "EU_Sales": eu, "JP_Sales": jp, "Other_Sales": other,
            "Global_Sales": glob,
            "Critic_Score": int(critic) if critic is not None else None,
            "Critic_Count": int(critic_count) if critic_count is not None else None,
            "User_Score": float(user) if user is not None else None,
            "User_Count": int(user_count) if user_count is not None else None,
            "Sales_Tier": sales_tier(glob),
            "Critic_User_Gap": gap,
            "JP_Share_Pct": jp_share,
            "Years_Since_Release": years_since_release(year_int),
            "Review_Status": review_status(critic),
            "Sales_Check": "Check: sum differs" if mismatch else "OK",
            "Duplicate_Flag": dup_flag,
            "Year_Flag": year_flag,
        })

    stats["clean_rows"] = len(rows)
    stats["lowercase_names"] = sum(1 for r in rows if r["Name"][:1].islower())
    return rows, stats


def write_clean_csv(rows=None):
    if rows is None:
        rows, _ = load_clean()
    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(CLEAN_CSV, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CLEAN_COLUMNS)
        writer.writeheader()
        for r in rows:
            writer.writerow({c: ("" if r[c] is None else r[c]) for c in CLEAN_COLUMNS})
    return CLEAN_CSV

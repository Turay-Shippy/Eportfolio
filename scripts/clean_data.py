"""Part 2 builder: clean CSV, cleaning log, and the Excel cleaning workbook."""
from __future__ import annotations

import csv
import datetime as dt
import math
import statistics as st
from pathlib import Path

import xlsxwriter

from common import (CLEAN_COLUMNS, CLEAN_CSV, DELIVERABLES, PLATFORM_FAMILY, RAW_COLUMNS,
                    RAW_CSV, TODAY, load_clean, write_clean_csv)

OUT = DELIVERABLES / "02_Excel_Cleaning"
OUT.mkdir(parents=True, exist_ok=True)
CHARTS = OUT / "charts"
CHARTS.mkdir(exist_ok=True)

NAVY = "#0f2e54"
NAVY_LIGHT = "#e3ecf8"
SLATE = "#475569"
LINE = "#cbd5e1"


def fmt_date_serial(year: int) -> int:
    return (dt.date(year, 12, 31) - dt.date(1899, 12, 30)).days


def numeric_summary(values):
    vals = [v for v in values if v is not None]
    n = len(vals)
    s = sorted(vals)
    mean = sum(vals) / n
    sd = st.stdev(vals) if n > 1 else 0.0

    def q(p):
        i = (n - 1) * p
        lo = int(i)
        hi = min(lo + 1, n - 1)
        return s[lo] + (s[hi] - s[lo]) * (i - lo)

    skew = 0.0
    if n > 2 and sd > 0:
        skew = n / ((n - 1) * (n - 2)) * sum(((x - mean) / sd) ** 3 for x in vals)
    return {
        "n": n, "missing": len(values) - n, "mean": mean, "median": q(0.5), "sd": sd,
        "min": s[0], "q1": q(0.25), "q3": q(0.75), "max": s[-1], "iqr": q(0.75) - q(0.25), "skew": skew,
    }


def write_cleaning_log(rows, stats):
    log_rows = [
        ["1", "Load source file", "All", "16,719 raw records x 16 fields read from Video_Games_Sales_as_at_22_Dec_2016.csv (UTF-8).", "Baseline: 16,719 rows"],
        ["2", "Trim whitespace", "Name, Publisher, all text", f"{stats['trimmed_cells']} cells in {stats['trimmed_rows']} rows had leading/trailing spaces.", 'Example: " Fire Emblem Fates" -> "Fire Emblem Fates"; "Square Enix " -> "Square Enix"'],
        ["3", "Remove unusable records", "Name, Genre", f"{len(stats['removed_rows'])} rows removed (blank Name AND blank Genre).", "16,719 -> 16,717 rows. Records copied to 'Removed Rows' tab."],
        ["4", "Standardize missing token", "Year_of_Release", f"{stats['sentinel_year']} rows held the text 'N/A' in a numeric year column.", "Converted 'N/A' -> blank (NULL). Rows kept; Year_Flag = 'Year unknown'; excluded from year comparisons."],
        ["5", "Standardize missing token", "User_Score", f"{stats['sentinel_user_tbd']} rows held the text 'tbd' (to be determined at scrape time).", "Converted 'tbd' -> blank (NULL), NOT zero. 7,590 numeric user scores remain."],
        ["6", "Normalize categorical missing values", "Publisher, Developer, Rating", f"Publisher 'N/A' {stats['publisher_na']} rows; Developer blank {stats['developer_blank']} rows; Rating blank {stats['rating_blank']} rows.", "Replaced with explicit labels: 'Unknown Publisher', 'Unknown Developer', 'Unrated' so category joins keep every game."],
        ["7", "Enforce data types", "Year_of_Release, sales, scores, counts", "All 16,717 rows", "Year -> integer; Sales -> 2-decimal number (millions); Critic_Score / Critic_Count / User_Count -> integer; User_Score -> 1-decimal number (0-10 scale)."],
        ["8", "Duplicate check", "All columns / Name+Platform+Year", "0 exact duplicate rows. 1 potential duplicate group (2 rows) after removals: Madden NFL 13 (PS3, 2012).", "Exact duplicates: none. The Madden pair has different sales (2.56 vs 0.01) so both are retained and flagged 'Review: same title/platform/year'. Same-title different-year games (e.g. Need for Speed: Most Wanted 2005 vs 2012) are distinct titles."],
        ["9", "Cross-field consistency check", "Global_Sales vs NA+EU+JP+Other", f"{len(stats['sales_mismatch'])} rows differ by 0.02 (rounding of regional components).", "Flagged 'Check: sum differs' in Sales_Check; published Global_Sales retained unchanged."],
        ["10", "Domain / range validation", "Sales, Critic_Score, User_Score", "0 negative sales; Critic_Score 13-98 (within 0-100); User_Score 0.0-9.7 (within 0-10).", "All values in range. One User_Score = 0.0 (My Little Pony: Pinkie Pie's Party, DS) kept as an extreme but valid rating."],
        ["11", "Release-year anomaly flag", "Year_of_Release", f"{len(stats['year_anomaly'])} rows dated after the dataset cutoff (22 Dec 2016): 3 x 2017, 1 x 2020.", "Flagged 'After 2016 cutoff' in Year_Flag; retained but excluded from year-trend analysis (valid range 1980-2016)."],
        ["12", "Add calculated columns", "T, U, V, W, X, Y + D, F", "8 formula-driven columns added (see 'Calculated Columns' tab).", "Dynamic formulas using IF, XLOOKUP, DATEDIF, TEXT, DATE, ROUND, ABS, SUM."],
        ["13", "Add surrogate key & audit flags", "Game_ID, Duplicate_Flag, Year_Flag", "16,717 rows", "Game_ID G00001-G16717 is the primary key used by the SQL database (Part 3). Final shape: 16,717 rows x 27 columns."],
    ]
    path = OUT / "01_Cleaning_Log.csv"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Step", "Issue / Rule", "Column(s)", "Rows Affected", "Action Taken / Before -> After"])
        w.writerows(log_rows)
    return log_rows, path


def write_removed_rows(stats):
    path = OUT / "02_Removed_Rows.csv"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        cols = list(stats["removed_rows"][0].keys())
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(stats["removed_rows"])
    return path


def build_workbook(rows, stats, log_rows):
    path = OUT / "Video_Games_Sales_Cleaned_Workbook.xlsx"
    wb = xlsxwriter.Workbook(path, {"nan_inf_to_errors": True})

    F = {}
    base = {"font_name": "Calibri", "font_size": 10}
    F["title"] = wb.add_format({**base, "bold": True, "font_size": 16, "font_color": NAVY})
    F["subtitle"] = wb.add_format({**base, "font_size": 10.5, "font_color": SLATE, "italic": True})
    F["h2"] = wb.add_format({**base, "bold": True, "font_size": 12, "font_color": NAVY})
    F["th"] = wb.add_format({**base, "bold": True, "font_color": "#ffffff", "bg_color": NAVY, "border": 1, "border_color": LINE, "text_wrap": True, "valign": "vcenter"})
    F["th_left"] = wb.add_format({**base, "bold": True, "font_color": "#ffffff", "bg_color": NAVY, "border": 1, "border_color": LINE, "text_wrap": True, "valign": "vcenter", "align": "left"})
    F["cell"] = wb.add_format({**base, "border": 1, "border_color": "#e2e8f0", "valign": "top"})
    F["wrap"] = wb.add_format({**base, "border": 1, "border_color": "#e2e8f0", "valign": "top", "text_wrap": True})
    F["label"] = wb.add_format({**base, "bold": True, "bg_color": NAVY_LIGHT, "border": 1, "border_color": LINE, "valign": "top", "text_wrap": True})
    F["formula"] = wb.add_format({**base, "font_name": "Consolas", "font_size": 9, "border": 1, "border_color": "#e2e8f0", "text_wrap": True, "valign": "top", "bg_color": "#f8fafc"})
    F["note"] = wb.add_format({**base, "italic": True, "font_color": SLATE, "text_wrap": True, "valign": "top"})
    F["mono"] = wb.add_format({**base, "font_name": "Consolas", "font_size": 9})
    F["num2"] = wb.add_format({**base, "num_format": "0.00"})
    F["num3"] = wb.add_format({**base, "num_format": "0.000"})
    F["num4"] = wb.add_format({**base, "num_format": "0.0%"})
    F["int"] = wb.add_format({**base, "num_format": "0"})
    F["date"] = wb.add_format({**base, "num_format": "yyyy-mm-dd"})
    F["txt"] = wb.add_format({**base, "num_format": "@"})
    F["pct"] = wb.add_format({**base, "num_format": "0.0%"})
    F["flag"] = wb.add_format({**base, "bg_color": "#fff7ed", "border": 1, "border_color": "#fed7aa"})
    F["kpi"] = wb.add_format({**base, "bold": True, "font_size": 11, "num_format": "0.00", "border": 1, "border_color": LINE})
    F["kpi_pct"] = wb.add_format({**base, "bold": True, "font_size": 11, "num_format": "0.0%", "border": 1, "border_color": LINE})
    F["kpi_int"] = wb.add_format({**base, "bold": True, "font_size": 11, "num_format": "#,##0", "border": 1, "border_color": LINE})

    # ---------------- README ----------------
    ws = wb.add_worksheet("README")
    ws.hide_gridlines(2)
    ws.set_column("A:A", 26)
    ws.set_column("B:B", 105)
    ws.write("A1", "Video Game Sales with Ratings - Excel Cleaning & Transformation Workbook", F["title"])
    ws.write("A2", "ITT117 Introduction to Data Science and Programming - Final Project, Part 2", F["subtitle"])
    readme = [
        ("Dataset", "Video Game Sales with Ratings (Kaggle, rush4ratio) - scraped from VGChartz, data as at 22 Dec 2016."),
        ("Source file", "data/raw/Video_Games_Sales_as_at_22_Dec_2016.csv (16,719 rows x 16 columns)"),
        ("Cleaned file", "data/clean/video_games_clean.csv (16,717 rows x 27 columns)"),
        ("Units", "All sales figures are in millions of units sold. Critic_Score is 0-100; User_Score is 0-10."),
        ("Result", "16,719 raw rows -> 16,717 cleaned rows (2 unusable records removed). 0 exact duplicates."),
        ("", ""),
        ("SHEET GUIDE", ""),
        ("Raw Data", "Untouched copy of the original CSV for audit and comparison."),
        ("Cleaned Data", "Analysis-ready table with 8 dynamic calculated columns (D, F, T, U, V, W, X, Y are formulas)."),
        ("Cleaning Log", "Every cleaning step, rule applied, rows affected and before/after example."),
        ("Removed Rows", "The 2 records dropped (blank Name and Genre) with the reason."),
        ("Calculated Columns", "Definition and Excel formula of every derived column, with the functions used."),
        ("Lookups", "Platform -> Platform Family lookup table (31 platforms) driven by XLOOKUP."),
        ("Descriptive Stats", "Live Excel formulas: COUNT, AVERAGE, MEDIAN, STDEV.S, QUARTILE.INC, SKEW."),
        ("Outliers", "IQR outlier analysis for Global_Sales with live formulas and the top 15 flagged titles."),
        ("Charts", "Two native Excel exploratory charts (global sales by genre; by release year)."),
        ("Chart Data", "Summary tables that feed the charts (kept as values so charts render everywhere)."),
        ("", ""),
        ("KEY DECISIONS", ""),
        ("'N/A' and 'tbd'", "'tbd' in User_Score and 'N/A' in Year_of_Release are missing-value tokens, not zeros. They became blanks/NULL."),
        ("Categorical missing", "Unknown Publisher / Unknown Developer / Unrated are explicit labels so JOINs in Part 3 never drop games."),
        ("Potential duplicate", "Madden NFL 13 (PS3, 2012) appears twice with different sales - both rows kept and flagged for review."),
        ("Post-cutoff years", "4 rows dated 2017/2020 are flagged 'After 2016 cutoff' and excluded from trend analysis."),
        ("Reproducibility", "Run: python scripts/clean_data.py (rebuilds this workbook, the log and the clean CSV)."),
    ]
    r = 4
    for label, text in readme:
        if label in ("", "SHEET GUIDE", "KEY DECISIONS"):
            if label:
                ws.write(r, 0, label, F["h2"])
            r += 1
            continue
        ws.write(r, 0, label, F["label"])
        ws.write(r, 1, text, F["wrap"])
        ws.set_row(r, 30)
        r += 1

    # ---------------- Raw Data ----------------
    ws_raw = wb.add_worksheet("Raw Data")
    with open(RAW_CSV, encoding="utf-8-sig", newline="") as fh:
        raw_reader = csv.reader(fh)
        raw_header = next(raw_reader)
        for c, name in enumerate(raw_header):
            ws_raw.write(0, c, name, F["th_left"])
        for ri, rec in enumerate(raw_reader, start=1):
            for c, val in enumerate(rec):
                ws_raw.write_string(ri, c, val)
    ws_raw.freeze_panes(1, 0)
    ws_raw.autofilter(0, 0, 16719, len(raw_header) - 1)
    for c, w in enumerate([30, 8, 8, 12, 24, 8, 8, 8, 9, 9, 8, 8, 8, 8, 22, 7]):
        ws_raw.set_column(c, c, w)

    # ---------------- Cleaned Data ----------------
    ws_cd = wb.add_worksheet("Cleaned Data")
    headers = [
        "Game_ID", "Name", "Platform", "Platform_Family", "Year_of_Release", "Release_Date",
        "Genre", "Publisher", "Developer", "Rating", "NA_Sales", "EU_Sales", "JP_Sales",
        "Other_Sales", "Global_Sales", "Critic_Score", "Critic_Count", "User_Score",
        "User_Count", "Sales_Tier", "Critic_User_Gap", "JP_Share_Pct", "Years_Since_Release",
        "Review_Status", "Sales_Check", "Duplicate_Flag", "Year_Flag",
    ]
    ws_cd.write_row(0, 0, headers, F["th_left"])
    ws_cd.freeze_panes(1, 2)
    ws_cd.autofilter(0, 0, len(rows), len(headers) - 1)
    widths = [9, 34, 8, 18, 8, 11, 13, 24, 20, 8, 8, 8, 8, 8, 9, 8, 8, 8, 8, 12, 10, 9, 9, 19, 12, 26, 15]
    for c, w in enumerate(widths):
        ws_cd.set_column(c, c, w)

    for i, d in enumerate(rows):
        r = i + 1
        xr = i + 2  # Excel row number
        ws_cd.write_string(r, 0, d["Game_ID"])
        ws_cd.write_string(r, 1, d["Name"])
        ws_cd.write_string(r, 2, d["Platform"])
        ws_cd.write_formula(r, 3, f'=XLOOKUP($C{xr},Lookups!$A$2:$A$32,Lookups!$B$2:$B$32,"Other / Retro")', None, d["Platform_Family"])
        if d["Year_of_Release"] is None:
            ws_cd.write_blank(r, 4, None, F["int"])
            ws_cd.write_formula(r, 5, f'=IF(ISNUMBER($E{xr}),DATE($E{xr},12,31),"")', F["date"], "")
        else:
            ws_cd.write_number(r, 4, d["Year_of_Release"], F["int"])
            ws_cd.write_formula(r, 5, f'=IF(ISNUMBER($E{xr}),DATE($E{xr},12,31),"")', F["date"], fmt_date_serial(d["Year_of_Release"]))
        ws_cd.write_string(r, 6, d["Genre"])
        ws_cd.write_string(r, 7, d["Publisher"])
        ws_cd.write_string(r, 8, d["Developer"])
        ws_cd.write_string(r, 9, d["Rating"])
        for c, key in [(10, "NA_Sales"), (11, "EU_Sales"), (12, "JP_Sales"), (13, "Other_Sales"), (14, "Global_Sales")]:
            ws_cd.write_number(r, c, d[key], F["num2"])
        for c, key in [(15, "Critic_Score"), (16, "Critic_Count"), (18, "User_Count")]:
            if d[key] is None:
                ws_cd.write_blank(r, c, None, F["int"])
            else:
                ws_cd.write_number(r, c, d[key], F["int"])
        if d["User_Score"] is None:
            ws_cd.write_blank(r, 17, None, F["num2"])
        else:
            ws_cd.write_number(r, 17, d["User_Score"], F["num2"])
        # Calculated columns (formulas + cached values)
        ws_cd.write_formula(r, 19, f'=IF($O{xr}="","Unknown",IF($O{xr}>=10,"Blockbuster",IF($O{xr}>=1,"Major",IF($O{xr}>=0.1,"Modest","Niche"))))', None, d["Sales_Tier"])
        gap_formula = f'=IF(OR($P{xr}="",$R{xr}=""),"",ROUND($P{xr}/10-$R{xr},2))'
        ws_cd.write_formula(r, 20, gap_formula, F["num2"] if d["Critic_User_Gap"] is not None else None, "" if d["Critic_User_Gap"] is None else d["Critic_User_Gap"])
        ws_cd.write_formula(r, 21, f'=IF($O{xr}=0,"",TEXT($M{xr}/$O{xr},"0.0%"))', None, d["JP_Share_Pct"])
        yrs = d["Years_Since_Release"]
        ws_cd.write_formula(r, 22, f'=IF($F{xr}="","",DATEDIF($F{xr},TODAY(),"Y"))', F["int"] if yrs is not None else None, "" if yrs is None else yrs)
        ws_cd.write_formula(r, 23, f'=IF($P{xr}="","Unscored",IF($P{xr}>=75,"Generally Positive",IF($P{xr}>=50,"Mixed","Generally Negative")))', None, d["Review_Status"])
        ws_cd.write_formula(r, 24, f'=IF(ABS($O{xr}-SUM($K{xr}:$N{xr}))>=0.02,"Check: sum differs","OK")', None, d["Sales_Check"])
        if d["Duplicate_Flag"]:
            ws_cd.write_string(r, 25, d["Duplicate_Flag"], F["flag"])
        if d["Year_Flag"] not in ("OK",):
            ws_cd.write_string(r, 26, d["Year_Flag"], F["flag"])

    last = len(rows) + 1  # Excel row of last data row (16718)

    # ---------------- Cleaning Log ----------------
    ws_log = wb.add_worksheet("Cleaning Log")
    ws_log.hide_gridlines(2)
    ws_log.write("A1", "Cleaning Log - Video Game Sales with Ratings", F["title"])
    ws_log.write("A2", "Each step is reproducible via scripts/clean_data.py. Full log also exported as 01_Cleaning_Log.csv.", F["subtitle"])
    log_headers = ["Step", "Issue / Rule", "Column(s)", "Rows Affected", "Action Taken / Before -> After"]
    ws_log.write_row(3, 0, log_headers, F["th_left"])
    for i, lr in enumerate(log_rows, start=4):
        for c, val in enumerate(lr):
            ws_log.write(i, c, val, F["wrap"] if c >= 3 else F["cell"])
        ws_log.set_row(i, 44)
    ws_log.set_column("A:A", 6)
    ws_log.set_column("B:B", 28)
    ws_log.set_column("C:C", 24)
    ws_log.set_column("D:D", 44)
    ws_log.set_column("E:E", 88)

    # ---------------- Removed Rows ----------------
    ws_rm = wb.add_worksheet("Removed Rows")
    ws_rm.write("A1", "Removed Rows", F["title"])
    ws_rm.write("A2", "2 records dropped at Step 3 - missing Name AND Genre, so they cannot be identified or analysed.", F["subtitle"])
    rm_cols = list(stats["removed_rows"][0].keys())
    ws_rm.write_row(3, 0, rm_cols, F["th_left"])
    for i, rec in enumerate(stats["removed_rows"], start=4):
        for c, k in enumerate(rm_cols):
            ws_rm.write(i, c, rec[k], F["wrap"] if k == "Reason" else F["cell"])
    ws_rm.set_column(0, 6, 16)
    ws_rm.set_column(7, 7, 52)

    # ---------------- Calculated Columns ----------------
    ws_calc = wb.add_worksheet("Calculated Columns")
    ws_calc.hide_gridlines(2)
    ws_calc.write("A1", "Calculated Columns", F["title"])
    ws_calc.write("A2", "All formulas live in row 2 of 'Cleaned Data' and fill down to row 16,718.", F["subtitle"])
    calc_headers = ["Column", "Name", "Excel formula (row 2)", "Functions used", "What it does"]
    ws_calc.write_row(3, 0, calc_headers, F["th_left"])
    calc_rows = [
        ["D", "Platform_Family", '=XLOOKUP($C2,Lookups!$A$2:$A$32,Lookups!$B$2:$B$32,"Other / Retro")', "XLOOKUP", "Maps each of the 31 platforms to one of 7 families (Sony PlayStation, Microsoft Xbox, Nintendo, Sega, PC, Atari, Other / Retro)."],
        ["F", "Release_Date", '=IF(ISNUMBER($E2),DATE($E2,12,31),"")', "IF, ISNUMBER, DATE", "Builds a real Excel date (31 Dec of the release year) for DATEDIF; blank when the year is unknown."],
        ["T", "Sales_Tier", '=IF($O2="","Unknown",IF($O2>=10,"Blockbuster",IF($O2>=1,"Major",IF($O2>=0.1,"Modest","Niche"))))', "IF (nested)", "Buckets Global_Sales: Blockbuster >= 10M, Major >= 1M, Modest >= 0.1M, Niche < 0.1M."],
        ["U", "Critic_User_Gap", '=IF(OR($P2="",$R2=""),"",ROUND($P2/10-$R2,2))', "IF, OR, ROUND", "Critic score rescaled to 10 minus User_Score. Positive = critics rated higher; blank (not 0) when either score is missing."],
        ["V", "JP_Share_Pct", '=IF($O2=0,"",TEXT($M2/$O2,"0.0%"))', "IF, TEXT", "Japan share of global sales as a formatted percentage text; blank when Global_Sales is 0."],
        ["W", "Years_Since_Release", '=IF($F2="","",DATEDIF($F2,TODAY(),"Y"))', "IF, DATEDIF, TODAY", "Age of the release as at today's date; recalculates dynamically every day."],
        ["X", "Review_Status", '=IF($P2="","Unscored",IF($P2>=75,"Generally Positive",IF($P2>=50,"Mixed","Generally Negative")))', "IF (nested)", "Rating band from Critic_Score; unscored games are labelled explicitly instead of being binned."],
        ["Y", "Sales_Check", '=IF(ABS($O2-SUM($K2:$N2))>=0.02,"Check: sum differs","OK")', "IF, ABS, SUM", "Audit formula: flags rows where Global_Sales differs from the four regional totals by 0.02 or more."],
    ]
    for i, cr in enumerate(calc_rows, start=4):
        for c, val in enumerate(cr):
            ws_calc.write(i, c, val, F["formula"] if c == 2 else F["wrap"])
        ws_calc.set_row(i, 40)
    ws_calc.set_column("A:A", 8)
    ws_calc.set_column("B:B", 20)
    ws_calc.set_column("C:C", 74)
    ws_calc.set_column("D:D", 20)
    ws_calc.set_column("E:E", 70)

    # ---------------- Lookups ----------------
    # Table starts in row 1 so the XLOOKUP range is exactly Lookups!$A$2:$A$32 / $B$2:$B$32.
    ws_lk = wb.add_worksheet("Lookups")
    ws_lk.write_row(0, 0, ["Platform", "Platform_Family"], F["th_left"])
    platforms = sorted({d["Platform"] for d in rows})
    for i, p in enumerate(platforms, start=1):
        ws_lk.write(i, 0, p, F["cell"])
        ws_lk.write(i, 1, PLATFORM_FAMILY.get(p, "Other / Retro"), F["cell"])
    assert len(platforms) == 31, len(platforms)
    ws_lk.write(len(platforms) + 2, 0, "Source range for Cleaned Data column D: Lookups!$A$2:$A$32 -> Lookups!$B$2:$B$32. Edit a family here and every row updates.", F["note"])
    ws_lk.set_column("A:A", 16)
    ws_lk.set_column("B:B", 24)

    # ---------------- Descriptive Stats ----------------
    ws_ds = wb.add_worksheet("Descriptive Stats")
    ws_ds.hide_gridlines(2)
    ws_ds.write("A1", "Descriptive Statistics - Cleaned Data (n = 16,717)", F["title"])
    ws_ds.write("A2", "Every figure is a live Excel formula over the columns in 'Cleaned Data' (rows 2-16,718). Missing values are blanks, not zeros.", F["subtitle"])
    ds_headers = ["Variable", "N", "Missing", "Mean", "Median", "Std Dev (s)", "Min", "Q1", "Q3", "Max", "IQR", "Skewness"]
    ws_ds.write_row(3, 0, ds_headers, F["th_left"])
    stat_cols = [
        ("NA_Sales (M)", "K", [d["NA_Sales"] for d in rows]),
        ("EU_Sales (M)", "L", [d["EU_Sales"] for d in rows]),
        ("JP_Sales (M)", "M", [d["JP_Sales"] for d in rows]),
        ("Other_Sales (M)", "N", [d["Other_Sales"] for d in rows]),
        ("Global_Sales (M)", "O", [d["Global_Sales"] for d in rows]),
        ("Critic_Score (0-100)", "P", [d["Critic_Score"] for d in rows]),
        ("Critic_Count", "Q", [d["Critic_Count"] for d in rows]),
        ("User_Score (0-10)", "R", [d["User_Score"] for d in rows]),
        ("User_Count", "S", [d["User_Count"] for d in rows]),
        ("Years_Since_Release", "W", [d["Years_Since_Release"] for d in rows]),
    ]
    for i, (label, col, vals) in enumerate(stat_cols, start=4):
        s = numeric_summary(vals)
        rng = f"'Cleaned Data'!${col}$2:${col}${last}"
        xr = i + 1
        ws_ds.write(i, 0, label, F["label"])
        ws_ds.write_formula(i, 1, f"=COUNT({rng})", F["kpi_int"], s["n"])
        ws_ds.write_formula(i, 2, f"=COUNTA('Cleaned Data'!$A$2:$A${last})-COUNT({rng})", F["kpi_int"], s["missing"])
        ws_ds.write_formula(i, 3, f"=AVERAGE({rng})", F["num3"], s["mean"])
        ws_ds.write_formula(i, 4, f"=MEDIAN({rng})", F["num3"], s["median"])
        ws_ds.write_formula(i, 5, f"=STDEV.S({rng})", F["num3"], s["sd"])
        ws_ds.write_formula(i, 6, f"=MIN({rng})", F["num3"], s["min"])
        ws_ds.write_formula(i, 7, f"=QUARTILE.INC({rng},1)", F["num3"], s["q1"])
        ws_ds.write_formula(i, 8, f"=QUARTILE.INC({rng},3)", F["num3"], s["q3"])
        ws_ds.write_formula(i, 9, f"=MAX({rng})", F["num3"], s["max"])
        ws_ds.write_formula(i, 10, f"=I{xr}-H{xr}", F["num3"], s["iqr"])
        ws_ds.write_formula(i, 11, f"=SKEW({rng})", F["num3"], s["skew"])
    ws_ds.set_column("A:A", 22)
    ws_ds.set_column("B:L", 11)
    note_row = 4 + len(stat_cols) + 2
    ws_ds.write(note_row, 0, "Reading notes", F["h2"])
    notes = [
        "Sales are right-skewed: mean Global_Sales (0.534M) is more than 3x the median (0.170M); skewness is about 14.",
        "Critic_Score and User_Score are NOT missing at random: 51.3% and 54.6% of games have no score (see Cleaning Log steps 4-5 and Part 5).",
        "Years_Since_Release uses DATEDIF(Release_Date, TODAY(), 'Y'); it changes every day the workbook is opened.",
        "Std Dev is the sample standard deviation (STDEV.S). Quartiles use QUARTILE.INC (inclusive method, matches Excel's QUARTILE).",
    ]
    for j, n in enumerate(notes, start=1):
        ws_ds.write(note_row + j, 0, n, F["note"])

    # ---------------- Outliers ----------------
    ws_out = wb.add_worksheet("Outliers")
    ws_out.hide_gridlines(2)
    ws_out.write("A1", "Outlier Analysis - Global_Sales (Tukey IQR rule)", F["title"])
    ws_out.write("A2", "Live formulas over Cleaned Data!O2:O16718. A game is an outlier if Global_Sales > Q3 + 1.5 x IQR.", F["subtitle"])
    gs_all = [d["Global_Sales"] for d in rows]
    gs_sorted = sorted(gs_all)
    n = len(gs_sorted)

    def q(p):
        i = (n - 1) * p
        lo = int(i)
        hi = min(lo + 1, n - 1)
        return gs_sorted[lo] + (gs_sorted[hi] - gs_sorted[lo]) * (i - lo)

    q1, q3 = q(0.25), q(0.75)
    iqr = q3 - q1
    lower_f, upper_f = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = [d for d in rows if d["Global_Sales"] > upper_f]
    out_share_games = len(outliers) / len(rows)
    out_share_sales = sum(d["Global_Sales"] for d in outliers) / sum(gs_all)
    max_non_outlier = max(d["Global_Sales"] for d in rows if d["Global_Sales"] <= upper_f)
    rng_o = f"'Cleaned Data'!$O$2:$O${last}"
    param_rows = [
        ("Q1 (25th percentile)", f"=QUARTILE.INC({rng_o},1)", q1, F["kpi"]),
        ("Q3 (75th percentile)", f"=QUARTILE.INC({rng_o},3)", q3, F["kpi"]),
        ("IQR (Q3 - Q1)", "=B6-B5", iqr, F["kpi"]),
        ("Lower fence (Q1 - 1.5 x IQR)", "=B5-1.5*B7", lower_f, F["kpi"]),
        ("Upper fence (Q3 + 1.5 x IQR)", "=B6+1.5*B7", upper_f, F["kpi"]),
        ("Outlier games (above upper fence)", f'=COUNTIF({rng_o},">"&B9)', len(outliers), F["kpi_int"]),
        ("Total games", f"=COUNT({rng_o})", n, F["kpi_int"]),
        ("Outliers as % of games", "=B10/B11", out_share_games, F["kpi_pct"]),
        ("Outliers' share of total Global_Sales", f'=SUMIF({rng_o},">"&B9)/SUM({rng_o})', out_share_sales, F["kpi_pct"]),
    ]
    ws_out.write("A4", "Parameter / Result", F["th_left"])
    ws_out.write("B4", "Value", F["th_left"])
    for i, (label, formula, val, fmt_) in enumerate(param_rows, start=4):
        ws_out.write(i, 0, label, F["label"])
        ws_out.write_formula(i, 1, formula, fmt_, val)
    ws_out.write(14, 0, "Max non-outlier Global_Sales", F["label"])
    ws_out.write_number(14, 1, max_non_outlier, F["kpi"])
    ws_out.write(16, 0, f"Top 15 flagged titles (of {len(outliers)} outlier rows)", F["h2"])
    ws_out.write_row(17, 0, ["Rank", "Game_ID", "Name", "Platform", "Year", "Genre", "Global_Sales (M)", "% of total sales"], F["th_left"])
    top_out = sorted(outliers, key=lambda d: -d["Global_Sales"])[:15]
    total_sales = sum(gs_all)
    for i, d in enumerate(top_out, start=18):
        ws_out.write_number(i, 0, i - 17, F["int"])
        ws_out.write(i, 1, d["Game_ID"], F["cell"])
        ws_out.write(i, 2, d["Name"], F["cell"])
        ws_out.write(i, 3, d["Platform"], F["cell"])
        ws_out.write_number(i, 4, d["Year_of_Release"], F["cell"]) if d["Year_of_Release"] else ws_out.write(i, 4, "", F["cell"])
        ws_out.write(i, 5, d["Genre"], F["cell"])
        ws_out.write_number(i, 6, d["Global_Sales"], F["num2"])
        ws_out.write_number(i, 7, d["Global_Sales"] / total_sales, F["pct"])
    ws_out.set_column("A:A", 34)
    ws_out.set_column("B:B", 13)
    ws_out.set_column("C:C", 34)
    ws_out.set_column("D:G", 11)
    ws_out.set_column("H:H", 16)
    ws_out.write(35, 0, "Outlier notes", F["h2"])
    out_notes = [
        f"{len(outliers):,} games ({out_share_games*100:.1f}%) sit above the upper fence of {upper_f:.3f}M, yet they generate {out_share_sales*100:.1f}% of all global sales.",
        "These are not data-entry errors: they are genuine blockbusters (Wii Sports, Super Mario Bros., Mario Kart Wii, ...). Keep them, but avoid relying on the mean alone.",
        "Recommended reporting: use the median (0.17M) and quartiles for the typical game, and report blockbuster totals separately.",
        "Low-end outliers: the lower fence is negative (sales cannot be negative), so there are no low-side outliers.",
    ]
    for j, t in enumerate(out_notes, start=1):
        ws_out.write(35 + j, 0, t, F["note"])

    # ---------------- Chart Data ----------------
    ws_cdata = wb.add_worksheet("Chart Data")
    ws_cdata.write_row(0, 0, ["Genre", "Games", "Global_Sales (M)", "Avg_Sales (M)"], F["th_left"])
    genre = {}
    for d in rows:
        g = genre.setdefault(d["Genre"], [0, 0.0])
        g[0] += 1
        g[1] += d["Global_Sales"]
    genre_list = sorted(genre.items(), key=lambda kv: -kv[1][1])
    for i, (gname, (cnt, sales)) in enumerate(genre_list, start=1):
        ws_cdata.write(i, 0, gname, F["cell"])
        ws_cdata.write_number(i, 1, cnt, F["int"])
        ws_cdata.write_number(i, 2, round(sales, 2), F["num2"])
        ws_cdata.write_number(i, 3, round(sales / cnt, 3), F["num3"])
    ws_cdata.write_row(0, 6, ["Year", "Games", "Global_Sales (M)"], F["th_left"])
    year = {}
    for d in rows:
        y = d["Year_of_Release"]
        if y is None or d["Year_Flag"] == "After 2016 cutoff":
            continue
        e = year.setdefault(y, [0, 0.0])
        e[0] += 1
        e[1] += d["Global_Sales"]
    year_list = sorted(year.items())
    for i, (y, (cnt, sales)) in enumerate(year_list, start=1):
        ws_cdata.write_number(i, 6, y, F["int"])
        ws_cdata.write_number(i, 7, cnt, F["int"])
        ws_cdata.write_number(i, 8, round(sales, 2), F["num2"])
    ws_cdata.write_row(0, 11, ["Region", "Sales (M)", "Share"], F["th_left"])
    regions = [("North America", "NA_Sales"), ("Europe", "EU_Sales"), ("Japan", "JP_Sales"), ("Other regions", "Other_Sales")]
    gt = sum(gs_all)
    for i, (label, key) in enumerate(regions, start=1):
        v = sum(d[key] for d in rows)
        ws_cdata.write(i, 11, label, F["cell"])
        ws_cdata.write_number(i, 12, round(v, 2), F["num2"])
        ws_cdata.write_number(i, 13, v / gt, F["pct"])
    ws_cdata.set_column("A:D", 16)
    ws_cdata.set_column("G:J", 16)
    ws_cdata.set_column("L:N", 16)

    # ---------------- Charts ----------------
    ws_ch = wb.add_worksheet("Charts")
    ws_ch.hide_gridlines(2)
    ws_ch.write("A1", "Exploratory Charts", F["title"])
    ws_ch.write("A2", "Native Excel charts driven by 'Chart Data'. Global sales in millions of units.", F["subtitle"])
    chart1 = wb.add_chart({"type": "bar"})
    chart1.add_series({
        "name": "Global Sales (M)",
        "categories": "='Chart Data'!$A$2:$A$13",
        "values": "='Chart Data'!$C$2:$C$13",
        "fill": {"color": "#1a4f8c"},
        "border": {"none": True},
        "data_labels": {"value": True, "num_format": "0.0", "font": {"size": 8, "color": "#475569"}},
        "gap": 40,
    })
    chart1.set_title({"name": "Global Sales by Genre (millions)", "name_font": {"size": 12, "bold": True, "color": NAVY}})
    chart1.set_legend({"none": True})
    chart1.set_x_axis({"num_font": {"size": 8}, "major_gridlines": {"visible": True, "line": {"color": "#e2e8f0"}}})
    chart1.set_y_axis({"reverse": True, "num_font": {"size": 8}})
    chart1.set_size({"width": 720, "height": 400})
    chart1.set_style(2)
    ws_ch.insert_chart("A4", chart1)

    chart2 = wb.add_chart({"type": "line"})
    chart2.add_series({
        "name": "Global Sales (M)",
        "categories": "='Chart Data'!$G$2:$G$38",
        "values": "='Chart Data'!$I$2:$I$38",
        "line": {"color": "#1a4f8c", "width": 2.25},
        "marker": {"type": "circle", "size": 4, "fill": {"color": "#ffffff"}, "border": {"color": "#1a4f8c"}},
    })
    chart2.set_title({"name": "Global Sales by Release Year, 1980-2016 (millions)", "name_font": {"size": 12, "bold": True, "color": NAVY}})
    chart2.set_legend({"none": True})
    chart2.set_x_axis({"num_font": {"size": 8}, "interval_unit": 4, "major_gridlines": {"visible": False}})
    chart2.set_y_axis({"num_font": {"size": 8}, "major_gridlines": {"visible": True, "line": {"color": "#e2e8f0"}}})
    chart2.set_size({"width": 720, "height": 360})
    chart2.set_style(2)
    ws_ch.insert_chart("A26", chart2)

    wb.close()
    return path


def main():
    rows, stats = load_clean()
    write_clean_csv(rows)
    log_rows, log_path = write_cleaning_log(rows, stats)
    removed_path = write_removed_rows(stats)
    xlsx_path = build_workbook(rows, stats, log_rows)
    print("clean rows:", stats["clean_rows"], "| removed:", len(stats["removed_rows"]), "| trimmed cells:", stats["trimmed_cells"])
    print("wrote", CLEAN_CSV.relative_to(CLEAN_CSV.parents[2]))
    print("wrote", xlsx_path.relative_to(CLEAN_CSV.parents[2]))
    print("wrote", log_path.relative_to(CLEAN_CSV.parents[2]))
    print("wrote", removed_path.relative_to(CLEAN_CSV.parents[2]))


if __name__ == "__main__":
    main()

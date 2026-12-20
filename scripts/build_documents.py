"""Generate every Markdown + Word document and the Part 5 evidence CSVs from project_facts.json."""
from __future__ import annotations

import csv
import json
import statistics as st
from pathlib import Path

from common import DELIVERABLES, ROOT, load_clean
from docgen import Doc

FACTS = json.loads((ROOT / "data" / "project_facts.json").read_text(encoding="utf-8"))
RESULTS = json.loads((DELIVERABLES / "03_SQL" / "query_outputs" / "_results.json").read_text(encoding="utf-8"))
Q = {q["id"]: q for q in RESULTS["queries"]}

C = FACTS["counts"]
M = FACTS["missing"]
NU = FACTS["numeric"]
OUT = FACTS["outliers"]
S = FACTS["scored"]
T = FACTS["sales_totals"]
SH = FACTS["regional_share_pct"]
CB = FACTS["coverage_bias"]
COR = FACTS["correlations"]
CON = FACTS["concentration"]
TIERS = FACTS["tiers"]

AUTHOR = "Turay Shippy · 20247278"
DATE = "15 December 2026"


def author_line() -> str:
    return ("ITT117 Introduction to Data Science and Programming · Final Project Portfolio · "
            + AUTHOR + " · " + DATE)


def save(doc: Doc, md_path: Path, footer: str):
    doc.save(md_path, md_path.with_suffix(".docx"), footer)
    print("wrote", md_path.relative_to(DELIVERABLES.parent).as_posix())


def human(n: int) -> str:
    return f"{n:,}"


def money(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}M"


# ----------------------------------------------------------------------------------
# Shared table helpers for the SQL query results
# ----------------------------------------------------------------------------------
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
            "market_share_pct", "jp_share_pct"}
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


def query_table(d: Doc, qid: str, limit: int | None = None, font_size: float = 8.0):
    q = Q[qid]
    cols = q["columns"]
    rows = q["rows"][:limit] if limit else q["rows"]
    headers = [COL_LABELS.get(c, c.replace("_", " ").title()) for c in cols]
    d.table(headers, [[fmt_cell(c, r[i]) for i, c in enumerate(cols)] for r in rows], font_size=font_size)


def concepts_text(q) -> str:
    con = q.get("concepts")
    if isinstance(con, (list, tuple)):
        return ", ".join(con)
    return str(con)


def emit_query(d: Doc, qid: str, purpose: str, interpretation: str, limit: int | None = None, font_size: float = 8.0):
    q = Q[qid]
    num = int(qid[1:])
    d.h2(f"Q{num} · {q['title']}")
    d.p(f"**Purpose.** {purpose}")
    d.p(f"**SQL concepts demonstrated.** {concepts_text(q)}")
    d.code(q["sql"])
    shown = min(len(q["rows"]), limit) if limit else len(q["rows"])
    note = f"Result — {shown} of {q['row_count']} row(s) · full output: {q['csv']}"
    d.h3(note)
    query_table(d, qid, limit=limit, font_size=font_size)
    d.p(f"**Interpretation.** {interpretation}")


# ==================================================================================
# PART 1 — Project brief, data dictionary, schema diagram
# ==================================================================================
def part1():
    out_dir = DELIVERABLES / "01_Problem_Definition"
    out_dir.mkdir(parents=True, exist_ok=True)
    footer = "ITT117 Final Project · Part 1 · Prepared by " + AUTHOR

    # ---------------- Project Brief ----------------
    d = Doc("Part 1 - Project Brief")
    d.title("Project Brief: Global Video Game Sales and Reception, 1980–2016", author_line())

    d.h1("1. Purpose of the project")
    d.p("This project asks how the global video game market performed between 1980 and 2016, which platforms and "
        "genres drove that performance, how critical and user reception relate to commercial success, and how "
        "trustworthy the answers are given that roughly half of the catalogue has no review score. The unit of "
        "analysis is one game release (title × platform × year). The dataset holds **" + human(C["raw_rows"]) +
        " raw records × 16 columns**; after cleaning, **" + human(C["clean_rows"]) + " releases × 27 columns** "
        "remain, covering 31 platforms in 7 platform families, 12 genres and 581 publisher categories.")
    d.p("All language below (Python, SQL, Excel) is standard-library SQL and Excel 365 worksheet functions; the "
        "whole pipeline can be rebuilt with one command (`python scripts/run_all.py`).")

    d.h1("2. Data source, collection method and licensing")
    d.table(["Aspect", "Detail"], [
        ["Dataset", "Video Game Sales with Ratings (file: `Video_Games_Sales_as_at_22_Dec_2016.csv`, 16,719 rows × 16 columns, UTF-8 CSV)"],
        ["Publisher / origin", "Kaggle dataset by rush4ratio: https://www.kaggle.com/datasets/rush4ratio/video-game-sales-with-ratings"],
        ["Underlying sources", "Sales figures are VGChartz retail estimates; critic and user scores come from Metacritic as scraped before 22 December 2016 (the snapshot date in the file name)."],
        ["Collection method", "Secondary, cross-sectional data. VGChartz compiles retail sell-through estimates for boxed console, handheld and PC titles; Metacritic aggregates professional critic reviews (0–100) and registered user ratings (0–10). The file is a snapshot, not a live feed, and was not collected by the student."],
        ["Local storage", "Immutable copy at `data/raw/Video_Games_Sales_as_at_22_Dec_2016.csv`; the only file edited in the pipeline is a derived copy (`data/clean/video_games_clean.csv`)."],
        ["Licence / reuse", "Reuse is governed by the Kaggle dataset listing and the terms of the upstream sites (VGChartz, Metacritic). The data are used here for educational, non-commercial coursework with attribution to rush4ratio, VGChartz and Metacritic; no ownership of the underlying data is claimed."],
        ["Known boundaries", "Retail physical sales only (digital downloads, mobile, free-to-play and most indie self-publishing are absent), units sold rather than revenue, snapshot cut-off 22 Dec 2016."],
    ], widths=[1.25, 5.45], font_size=8.5)

    d.h1("3. Decision questions (4 measurable questions)")
    d.p("Each question is answerable from the data with an explicit metric, an explicit field list and a concrete "
        "deliverable. Together they cover description, trend, relationship and data quality.")
    d.table(["#", "Measurable question", "Metric(s) used", "Fields used", "Answered in"], [
        ["Q1", "Which genres and platform families generate the most global sales, and how does the regional mix differ between them?",
         "SUM(Global_Sales), % share of total, regional sales and regional share %, games count, average sales per game",
         "Genre, Platform, Platform_Family, NA/EU/JP/Other/Global_Sales",
         "SQL Q2, Q3, Q5, Q9; Part 2 charts; dashboard (genre bars, regional donut, family stacked bars)"],
        ["Q2", "How have annual release volume and global sales changed from 1980 to 2016, and in which year did sales peak?",
         "Annual SUM(Global_Sales), count of releases, year-over-year change in M units, peak year",
         "Year_of_Release, Global_Sales, Year_Flag",
         "SQL Q7; Part 2 line chart; dashboard year trend"],
        ["Q3", "Do critic scores and user scores agree, and how strongly is each score related to sales volume?",
         "Mean critic and user score, Critic_User_Gap (critic/10 − user), Pearson correlation r (raw and log sales), scored vs unscored averages",
         "Critic_Score, Critic_Count, User_Score, User_Count, Global_Sales, Sales_Tier",
         "SQL Q6, Q8; dashboard scatter; descriptive statistics; Part 5 evidence"],
        ["Q4", "How concentrated is market power among publishers, and how does missing review coverage affect conclusions drawn from scores?",
         "Top-10 publisher share %, Nintendo share %, missing critic % by era / family / genre, scored vs unscored mean and median sales",
         "Publisher, Critic_Score, User_Score, Platform_Family, Genre, Year_of_Release",
         "SQL Q4, Q10; coverage-bias evidence; dashboard publisher panel"],
    ], widths=[0.3, 1.75, 1.75, 1.25, 1.65], font_size=8.0)

    d.h1("4. Variable types and key design")
    d.table(["Role", "Variables", "Why"], [
        ["Identifier", "Game_ID (added); Name is a label, not a key", "Name + Platform + Year is not unique (see §6), so a surrogate primary key is created."],
        ["Categorical – nominal", "Platform, Platform_Family, Genre, Publisher, Developer, Rating", "Unordered labels; grouped with GROUP BY / lookups."],
        ["Ordinal", "Sales_Tier (Niche < Modest < Major < Blockbuster), Review_Status (Negative < Mixed < Positive, plus Unscored), Rating (ESRB age bands)", "Ordered categories created from business rules."],
        ["Discrete numeric", "Year_of_Release, Critic_Score (0–100), Critic_Count, User_Score (0–10, 1 dp), User_Count", "Counts and bounded scales; scores are not continuous measurements."],
        ["Continuous numeric", "NA_Sales, EU_Sales, JP_Sales, Other_Sales, Global_Sales (millions of units)", "Strongly right-skewed money-like quantities."],
        ["Derived / temporal", "Release_Date (DATE(year,12,31)), Years_Since_Release (DATEDIF vs 15 Dec 2026), JP_Share_Pct, Critic_User_Gap, Review_Status, Sales_Tier", "Added in Part 2 with IF, XLOOKUP, DATE/TODAY, DATEDIF and TEXT."],
        ["Quality flags", "Sales_Check, Duplicate_Flag, Year_Flag", "Audit columns so questionable rows stay visible instead of silently dropped."],
    ], widths=[1.0, 2.55, 3.15], font_size=8.3)
    d.callout("**Primary key:** `Game_ID` (text, G00001–G16717) — a surrogate key added in Part 2. "
              "**Foreign keys (Part 3):** `games.platform_id → platforms.platform_id`, `games.genre_id → genres.genre_id`, "
              "`games.publisher_id → publishers.publisher_id`, and the 1:1 child keys `sales.game_id → games.game_id`, "
              "`reviews.game_id → games.game_id`.")

    d.h1("5. Initial data-quality observations (before cleaning)")
    d.bullets([
        "**Shape and range:** 16,719 rows × 16 columns; years run from 1980 to 2020, but four records are dated after the 22 Dec 2016 snapshot (3 × 2017, 1 × 2020) and 269 records have no year at all.",
        "**Review coverage is the dominant gap:** Critic_Score and Critic_Count are blank in " + human(M["critic_score"]["n"]) + " rows (" + f"{M['critic_score']['pct']}%" + "); User_Score and User_Count in " + human(M["user_score"]["n"]) + " rows (" + f"{M['user_score']['pct']}%" + "). Scores must never be read as zero.",
        "**Missing categories:** Developer blank in " + human(M["developer"]["n"]) + " rows (" + f"{M['developer']['pct']}%" + "), Rating blank in " + human(M["rating"]["n"]) + " rows (" + f"{M['rating']['pct']}%" + "), Publisher recorded as 'N/A' in " + human(M["publisher"]["n"]) + " rows.",
        "**Hidden sentinel tokens:** the text `N/A` appears in Year_of_Release (269 rows) and `tbd` appears in User_Score (2,425 rows) — both are disguised missing values inside numeric columns.",
        "**Whitespace:** 31 cells across 31 rows carry leading or trailing spaces (e.g. `' Fire Emblem Fates'`, `'Square Enix '`), which would break joins and lookups.",
        "**Unusable rows:** 2 rows have both Name and Genre blank (Platform GEN, 1993, Acclaim Entertainment, Global_Sales 2.39 and 0.03). They cannot be attributed to a title and are removed.",
        "**Duplicates:** 0 exact duplicate rows. One suspicious pair exists — Madden NFL 13 (PS3, 2012) appears twice with Global_Sales 2.56M and 0.01M; the two records are kept but flagged for review because sales differ.",
        "**Internal consistency:** 8 rows have NA + EU + JP + Other differing from Global_Sales by 0.02M (source rounding); they are flagged `Check: sum differs` and the published Global_Sales is retained.",
        "**Text casing:** 34 game names show inconsistent capitalisation (e.g. leading lowercase words); kept as published to preserve title identity.",
    ])

    d.h1("6. PII and ethics check")
    d.callout("**Result: the dataset contains no personally identifiable information (PII).** None of the 16 fields "
              "identifies a person: every column is a product attribute (title, platform, genre, publisher, developer, "
              "age rating), an aggregate sales estimate, or an aggregate review score/count. Developer and Publisher "
              "are organisations, not individuals; critic and user scores are aggregated numbers with no reviewer "
              "names, account IDs, e-mails, IP addresses, device IDs or locations. No anonymisation or pseudonymisation "
              "is therefore required, and no record can be linked back to a single person.")
    d.p("Two secondary ethical points are still recorded and carried into Part 5: (1) sales are third-party estimates "
        "rather than audited figures, and (2) user scores come from self-selected raters with a small median count "
        "(24 ratings per game), so they represent a motivated minority rather than all players.")

    d.h1("7. Scope, schema direction and deliverables")
    d.p("**In scope:** descriptive and exploratory analysis of retail unit sales and review scores for 16,717 released "
        "titles, 1980–2016, ending in a reproducible cleaning workbook (Part 2), a normalised relational database with "
        "ten analytical queries (Part 3), an interactive dashboard and executive summary (Part 4) and an ethics audit "
        "(Part 5). **Out of scope:** revenue or pricing analysis (prices are absent), digital distribution, mobile "
        "and free-to-play markets, and causal modelling.")
    d.p("The schema uses a **3NF star-like design**: three dimension tables (`platforms` with the added "
        "`platform_family` attribute, `genres`, `publishers`), one entity table (`games`), and two 1:1 fact tables "
        "(`sales`, `reviews`) keyed by `game_id`. Foreign keys are enforced in SQLite (`PRAGMA foreign_keys = ON`) "
        "and validated with `PRAGMA foreign_key_check` (0 violations). The diagram below is the design produced in "
        "this part and implemented in Part 3; a high-resolution copy is in `04_Schema_Diagram.png`.")
    d.image(out_dir / "04_Schema_Diagram.png", 6.6, "Figure 1. Relational schema for video_games.db (implemented and validated in Part 3).")
    d.pagebreak()

    d.h1("8. Part 1 deliverables")
    d.table(["File", "What it contains"], [
        ["`01_Project_Brief.md` / `.docx`", "This brief: purpose, source and licensing, 4 measurable questions, variable types and keys, initial quality observations, PII check."],
        ["`02_Data_Dictionary.csv`", "Machine-readable dictionary of all 27 clean columns plus their quality notes (Excel-friendly)."],
        ["`03_Data_Dictionary.md` / `.docx`", "Readable dictionary: raw variables, added/calculated columns, quality flags, types, missingness, examples."],
        ["`04_Schema_Diagram.svg` / `.png`", "Entity-relationship diagram of the six tables, PK/FK badges, relationship cardinalities and normalisation notes."],
    ], widths=[2.0, 4.7], font_size=8.5)
    save(d, out_dir / "01_Project_Brief.md", footer)

    # ---------------- Data dictionary (CSV + MD/DOCX) ----------------
    raw_n = C["raw_rows"]
    clean_n = C["clean_rows"]

    def miss(n, base=clean_n):
        return n, round(n / base * 100, 1)

    DD = [
        # Column, Description, Variable type, Data type, Source, Unit / format, Missing n, Missing %, Example, Notes
        ("Name", "Game title as published (label, not a unique key).", "Categorical (label)", "Text", "Raw",
         "Text, trimmed", 0, 0.0, "Wii Sports",
         "Whitespace stripped on 31 cells; 34 titles keep unusual casing. 2 raw rows with blank Name were removed."),
        ("Platform", "Console, handheld or computer platform code.", "Categorical – nominal", "Text", "Raw",
         "Code (31 distinct)", 0, 0.0, "PS2",
         "Part 2 adds Platform_Family via XLOOKUP. Groups: PS, PS2 … XOne, NES, GB, PC, 2600, etc."),
        ("Year_of_Release", "Calendar year the title was released.", "Discrete numeric", "Integer", "Raw",
         "Year (1980–2016 valid)", M["year"]["n"], M["year"]["pct"], "2006",
         "Raw text 'N/A' (269 rows) converted to blank/NULL. 4 rows dated 2017/2020 flagged 'After 2016 cutoff'."),
        ("Genre", "Game genre as classified by the source.", "Categorical – nominal", "Text", "Raw",
         "12 categories", 0, 0.0, "Sports",
         "Action, Sports, Shooter, Role-Playing, Platform, Misc, Racing, Fighting, Simulation, Puzzle, Adventure, Strategy."),
        ("Publisher", "Publishing company.", "Categorical – nominal", "Text", "Raw",
         "580 named + 1 bucket = 581", M["publisher"]["n"], M["publisher"]["pct"], "Nintendo",
         "Raw 'N/A' (54 rows) replaced by explicit label 'Unknown Publisher'. Whitespace trimmed."),
        ("Developer", "Development studio.", "Categorical – nominal", "Text", "Raw",
         "1,696 named + 1 bucket", M["developer"]["n"], M["developer"]["pct"], "Nintendo EAD",
         "Blank replaced by explicit label 'Unknown Developer'."),
        ("Rating", "ESRB age-rating code.", "Categorical – ordinal", "Text", "Raw",
         "E, E10+, T, M, AO, RP, K-A, Unrated", M["rating"]["n"], M["rating"]["pct"], "E",
         "Blank replaced by explicit label 'Unrated'."),
        ("NA_Sales", "Retail unit sales in North America.", "Continuous numeric", "Real (2 dp)", "Raw",
         "Millions of units (≥ 0)", 0, 0.0, "41.36",
         "Max 41.36M (Wii Sports). Very right-skewed (skew 18.8)."),
        ("EU_Sales", "Retail unit sales in Europe.", "Continuous numeric", "Real (2 dp)", "Raw",
         "Millions of units (≥ 0)", 0, 0.0, "28.96",
         "Max 28.96M (Wii Sports). Median 0.02M."),
        ("JP_Sales", "Retail unit sales in Japan.", "Continuous numeric", "Real (2 dp)", "Raw",
         "Millions of units (≥ 0)", 0, 0.0, "10.22",
         "Max 10.22M (Pokemon Red/Blue). Used for JP_Share_Pct."),
        ("Other_Sales", "Retail unit sales in all remaining regions.", "Continuous numeric", "Real (2 dp)", "Raw",
         "Millions of units (≥ 0)", 0, 0.0, "10.57",
         "Combines Latin America, Asia-Pacific excl. Japan, Africa, Middle East; most skewed column (skew 24.6)."),
        ("Global_Sales", "Worldwide retail unit sales (target measure).", "Continuous numeric", "Real (2 dp)", "Raw",
         "Millions of units (0.01–82.53)", 0, 0.0, "82.53",
         "Max 82.53M (Wii Sports). 8 rows differ from the regional sum by 0.02M → flagged in Sales_Check."),
        ("Critic_Score", "Metacritic critic score (0–100 scale).", "Discrete numeric (bounded)", "Integer", "Raw",
         "0–100 (observed 13–98)", M["critic_score"]["n"], M["critic_score"]["pct"], "76",
         "Blank = genuinely unscored, never zero. Scored share 48.7% of games (62.9% of sales)."),
        ("Critic_Count", "Number of critic reviews aggregated.", "Discrete numeric", "Integer", "Raw",
         "Count (3–113; median 21)", M["critic_count"]["n"], M["critic_count"]["pct"], "73",
         "Same missingness pattern as Critic_Score."),
        ("User_Score", "Metacritic registered-user score (0–10 scale).", "Discrete numeric (bounded)", "Real (1 dp)", "Raw",
         "0.0–10.0 (observed 0.0–9.7)", M["user_score"]["n"], M["user_score"]["pct"], "8.0",
         "Raw sentinel 'tbd' (2,425 rows) converted to blank, NOT zero. One valid 0.0 score retained."),
        ("User_Count", "Number of user ratings aggregated.", "Discrete numeric", "Integer", "Raw",
         "Count (4–10,665; median 24)", M["user_count"]["n"], M["user_count"]["pct"], "322",
         "Small median count signals self-selected samples (ethics point in Part 5)."),
        ("Game_ID", "Surrogate primary key, one per cleaned release.", "Identifier (PK)", "Text", "Added (Part 2)",
         "G00001–G16717", 0, 0.0, "G00002",
         "Assigned after cleaning; joins every Part 3 table. Replaces the non-unique natural key."),
        ("Platform_Family", "Manufacturer family of the platform.", "Categorical – nominal", "Text", "Lookup (Part 2)",
         "7 families", 0, 0.0, "Nintendo",
         "Excel XLOOKUP over Lookups!A2:B32: Sony PlayStation, Nintendo, Microsoft Xbox, Sega, PC, Atari, Other / Retro."),
        ("Release_Date", "Placeholder release date (31 December of release year) used for age calculations.", "Temporal (derived)", "Date", "Calculated (Part 2)",
         "YYYY-MM-DD, blank when year unknown", M["year"]["n"], M["year"]["pct"], "2006-12-31",
         "Formula: =IF(ISNUMBER($E2),DATE($E2,12,31),\"\") — the source gives only the year, so day precision is not claimed."),
        ("Sales_Tier", "Commercial band derived from Global_Sales.", "Ordinal (derived)", "Text", "Calculated (Part 2)",
         "Blockbuster ≥10M · Major ≥1M · Modest ≥0.1M · Niche <0.1M", 0, 0.0, "Blockbuster",
         "Counts: Blockbuster 62, Major 2,013, Modest 8,751, Niche 5,891. Nested IF on column O."),
        ("Critic_User_Gap", "Critic score rescaled to 10 points minus user score; positive = critics more positive.", "Continuous (derived)", "Real (2 dp)", "Calculated (Part 2)",
         "−10 to +10; blank if either score missing", clean_n - S["both_scored"], round((clean_n - S["both_scored"]) / clean_n * 100, 1), "1.30",
         "=IF(OR($P2=\"\",$R2=\"\"),\"\",ROUND($P2/10-$R2,2)). Valid for 7,017 games; mean −0.16."),
        ("JP_Share_Pct", "Japan share of a title's global sales, stored as text (TEXT function).", "Continuous (derived)", "Text %", "Calculated (Part 2)",
         "0.0%–100.0%; blank when Global_Sales = 0", 0, 0.0, "21.8%",
         "=IF($O2=0,\"\",TEXT($M2/$O2,\"0.0%\")). Blank/zero guard prevents #DIV/0!."),
        ("Years_Since_Release", "Age of the release in whole years at 15 Dec 2026 (DATEDIF).", "Discrete numeric (derived)", "Integer", "Calculated (Part 2)",
         "Whole years (5–45)", M["year"]["n"], M["year"]["pct"], "20",
         "=IF($F2=\"\",\"\",DATEDIF($F2,TODAY(),\"Y\")). Recalculates each day Excel opens the file."),
        ("Review_Status", "Reception band derived from Critic_Score.", "Ordinal (derived)", "Text", "Calculated (Part 2)",
         "Unscored · Generally Negative <50 · Mixed 50–74 · Generally Positive ≥75", 0, 0.0, "Generally Positive",
         "Counts: Unscored 8,580, Generally Positive 3,175, Mixed 4,160, Generally Negative 802."),
        ("Sales_Check", "Cross-field audit of Global_Sales vs NA+EU+JP+Other.", "Quality flag", "Text", "Calculated (Part 2)",
         "OK or 'Check: sum differs'", 0, 0.0, "OK",
         "8 rows differ by 0.02M (source rounding); value kept and flagged instead of overwritten."),
        ("Duplicate_Flag", "Audit flag for repeated title/platform/year.", "Quality flag", "Text", "Added (Part 2)",
         "OK or 'Review: same title/platform/year'", 0, 0.0, "OK",
         "2 rows flagged: Madden NFL 13 (PS3, 2012), sales 2.56M and 0.01M — both retained."),
        ("Year_Flag", "Audit flag for release-year usability.", "Quality flag", "Text", "Added (Part 2)",
         "OK · Year unknown · After 2016 cutoff", 0, 0.0, "OK",
         "Counts: OK 16,444, Year unknown 269, After 2016 cutoff 4 (3 × 2017, 1 × 2020)."),
    ]

    headers_csv = ["Column", "Description", "Variable_Type", "Data_Type", "Source", "Unit_or_Format",
                   "Missing_N", "Missing_Pct", "Example", "Notes"]
    dd_csv = out_dir / "02_Data_Dictionary.csv"
    with dd_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers_csv)
        for row in DD:
            w.writerow(row)
    print("wrote", dd_csv.relative_to(DELIVERABLES.parent).as_posix())

    d = Doc("Part 1 - Data Dictionary")
    d.title("Data Dictionary: Video Game Sales with Ratings (cleaned, 16,717 releases)", author_line())
    d.p("This dictionary documents every column in the analysis file `data/clean/video_games_clean.csv` "
        "(**" + human(clean_n) + " rows × " + str(len(DD)) + " columns**). It starts from the 16 source columns in the "
        "raw Kaggle file (`" + human(raw_n) + "` rows) and adds the surrogate key, lookup attribute, calculated "
        "columns and audit flags created in Part 2. Missing counts refer to the cleaned dataset unless stated otherwise.")
    d.callout("**Conventions.** Categorical – nominal = unordered labels; ordinal = ordered bands; discrete = "
              "counts or bounded integer scales; continuous = real-valued quantities; derived = created by formula in "
              "Part 2. Missing score values are blank (NULL) and excluded from averages — they are never recoded as 0.")

    raw_cols = DD[:16]
    added_cols = DD[16:25]
    flag_cols = DD[25:]

    def dd_table(rows):
        d.table(["Column", "Description", "Type", "Data type", "Missing (n / %)", "Example", "Cleaning / formula notes"],
                [[r[0], r[1], f"{r[2]} · {r[4]}", r[3], f"{r[6]:,} ({r[7]:.1f}%)", r[8], r[9]] for r in rows],
                widths=[0.95, 1.35, 0.95, 0.65, 0.65, 0.6, 1.75], font_size=7.6)

    d.h1("1. Source variables from the raw file (16)")
    dd_table(raw_cols)
    d.h1("2. Keys, lookup and calculated columns added in Part 2 (9)")
    dd_table(added_cols)
    d.h1("3. Quality and audit flags (3)")
    dd_table(flag_cols)

    d.h1("4. Missingness at a glance")
    d.table(["Column", "Missing rows", "% of 16,717", "How it is handled"], [
        ["Critic_Score / Critic_Count", human(M["critic_score"]["n"]), f"{M['critic_score']['pct']}%", "Blank / NULL; Review_Status = 'Unscored'; excluded from score averages and SQL AVG."],
        ["User_Score / User_Count", human(M["user_score"]["n"]), f"{M['user_score']['pct']}%", "Blank / NULL (includes 2,425 raw 'tbd' tokens); never recoded as 0."],
        ["Year_of_Release", human(M["year"]["n"]), f"{M['year']['pct']}%", "Blank / NULL (raw 'N/A'); Year_Flag = 'Year unknown'; excluded from year trend."],
        ["After 2016 cutoff", str(M["post_cutoff"]), f"{round(M['post_cutoff'] / clean_n * 100, 2)}%", "Retained; Year_Flag = 'After 2016 cutoff'; excluded from year trend."],
        ["Rating", human(M["rating"]["n"]), f"{M['rating']['pct']}%", "Explicit label 'Unrated'."],
        ["Developer", human(M["developer"]["n"]), f"{M['developer']['pct']}%", "Explicit label 'Unknown Developer'."],
        ["Publisher", human(M["publisher"]["n"]), f"{M['publisher']['pct']}%", "Explicit label 'Unknown Publisher'."],
    ], widths=[1.55, 0.8, 0.8, 3.5], font_size=8.2)

    d.h1("5. Keys and relationships")
    d.bullets([
        "**Primary key:** `Game_ID` (text, G00001–G16717). **Why:** the natural key Name + Platform + Year_of_Release is not unique — Madden NFL 13 (PS3, 2012) occurs twice — and 269 rows have no year at all.",
        "**In the SQLite schema (Part 3):** `platforms(platform_id)` 1:N `games.platform_id`; `genres(genre_id)` 1:N `games.genre_id`; `publishers(publisher_id)` 1:N `games.publisher_id`; `games(game_id)` 1:1 `sales(game_id)`; `games(game_id)` 1:1 `reviews(game_id)`.",
        "**Referential integrity:** enforced with `PRAGMA foreign_keys = ON`; `PRAGMA foreign_key_check` returned 0 violations, and every one of the 16,717 games has exactly one sales row and one reviews row.",
    ])
    save(d, out_dir / "03_Data_Dictionary.md", footer)


# ==================================================================================
# PART 2 — Cleaning report
# ==================================================================================
def part2():
    out_dir = DELIVERABLES / "02_Excel_Cleaning"
    footer = "ITT117 Final Project · Part 2 · Prepared by " + AUTHOR
    d = Doc("Part 2 - Data Cleaning Report")
    d.title("Data Cleaning and Exploratory Analysis Report", author_line())
    d.p("This report documents how the raw Kaggle file (" + human(C["raw_rows"]) + " rows × 16 columns) was audited "
        "and cleaned into the analysis file (" + human(C["clean_rows"]) + " rows × 27 columns), the dynamic Excel "
        "columns that were added, and the descriptive and exploratory analysis that followed. Every step is "
        "reproducible: `python scripts/clean_data.py` rebuilds the CSV, the Excel workbook and the cleaning log from "
        "the untouched raw file.")

    d.h1("1. Workbook structure")
    d.p("**`Video_Games_Sales_Cleaned_Workbook.xlsx`** contains eleven sheets:")
    d.table(["Sheet", "Contents", "Why it matters"], [
        ["README", "Colour legend, sheet guide and how the formulas work.", "Orientation for anyone opening the file."],
        ["Raw Data", "Exact copy of the 16,719 × 16 source records, untouched.", "Audit trail back to the original."],
        ["Cleaned Data", human(C["clean_rows"]) + " rows × 27 columns with filters, frozen header and colour-coded calculated/formula columns.", "The analysis-ready table that Parts 3–5 read from."],
        ["Cleaning Log", "13 logged steps: issue, column(s), rows affected, action taken.", "Reproducible cleaning evidence (also exported as `01_Cleaning_Log.csv`)."],
        ["Removed Rows", "The 2 blank-name records with the reason for removal.", "Shows nothing was deleted silently."],
        ["Calculated Columns", "Eight dynamic formula columns with row-2 formula, plain-English rule and purpose.", "Demonstrates IF, XLOOKUP, DATEDIF and TEXT in action."],
        ["Lookups", "31 platform codes → 7 platform families (XLOOKUP table A2:B32).", "Drives Platform_Family without hard-coding."],
        ["Descriptive Stats", "Live COUNT / AVERAGE / MEDIAN / STDEV.S / QUARTILE.INC / SKEW formulas for sales, scores and counts.", "Live formulas plus cached values."],
        ["Outliers", "Live IQR fence, outlier count, outlier share of sales (QUARTILE.INC, COUNTIF, SUMIF).", "Quantifies right skew and justifies keeping outliers."],
        ["Chart Data", "Genre totals and yearly totals aggregated from Cleaned Data.", "Feeds the native Excel charts."],
        ["Charts", "Native Excel horizontal bar chart (sales by genre) and line chart (sales by year).", "Two editable exploratory charts."],
    ], widths=[1.05, 3.05, 2.6], font_size=8.2)
    d.callout("**Formula note.** The workbook is written with xlsxwriter, which stores each formula together with its "
              "computed cached value, so values display immediately in any viewer. Opening in Excel 365 recalculates "
              "everything live (XLOOKUP and DATEDIF need Excel 2021/365; `Years_Since_Release` uses TODAY() and updates daily).")

    d.h1("2. Cleaning steps (reproducible log)")
    d.p("The full log is `01_Cleaning_Log.csv` and the Cleaning Log sheet. Summary of the 13 steps:")
    d.table(["Step", "Issue found in raw data", "Action taken", "Rows / cells affected"], [
        ["1", "Load source file", "Read UTF-8 CSV as baseline; raw copy preserved in Raw Data sheet.", "16,719 rows × 16 cols"],
        ["2", "Leading/trailing spaces", "Trim all text fields (e.g. ' Fire Emblem Fates' → 'Fire Emblem Fates').", "31 cells in 31 rows"],
        ["3", "Blank Name AND blank Genre", "Remove 2 unusable rows (GEN, 1993, Acclaim; Global_Sales 2.39 and 0.03); copy to Removed Rows tab.", "2 rows → 16,717"],
        ["4", "Text 'N/A' inside Year_of_Release", "Convert sentinel to blank/NULL; Year_Flag = 'Year unknown'; kept and excluded from year analysis.", "269 rows"],
        ["5", "Text 'tbd' inside User_Score", "Convert sentinel to blank/NULL (NOT zero); 7,590 numeric user scores remain.", "2,425 rows"],
        ["6", "Blank / 'N/A' categories", "Replace with explicit labels: 'Unknown Publisher', 'Unknown Developer', 'Unrated'.", "54 / 6,621 / 6,767 rows"],
        ["7", "Enforce data types", "Year → integer; sales → 2-dp number; counts → integer; scores numeric bounds checked (critic 13–98, user 0.0–9.7).", "All rows"],
        ["8", "Duplicates", "0 exact duplicates. 1 potential pair kept and flagged: Madden NFL 13 (PS3, 2012), 2.56M vs 0.01M.", "2 rows flagged"],
        ["9", "Global_Sales vs sum of regions", "Flag 8 rows differing by 0.02M as 'Check: sum differs'; published value retained.", "8 rows flagged"],
        ["10", "Range validation", "0 negative sales; one valid User_Score of 0.0 retained as an extreme rating.", "0 invalid values"],
        ["11", "Release years after snapshot", "Flag 4 rows dated 2017 (×3) and 2020 (×1) as 'After 2016 cutoff'; kept, excluded from year trend.", "4 rows flagged"],
        ["12", "Add calculated columns", "Eight dynamic formula columns (D, F, T, U, V, W, X, Y) using XLOOKUP, IF, DATE, ROUND, TEXT, DATEDIF, ABS, SUM.", "8 columns"],
        ["13", "Add surrogate key and audit flags", "Game_ID G00001–G16717; Duplicate_Flag and Year_Flag. Final shape 16,717 × 27.", "All rows"],
    ], widths=[0.35, 1.55, 3.55, 1.25], font_size=7.9)

    d.h1("3. Key cleaning decisions and why")
    d.bullets([
        "**Scores stay missing instead of being dropped or zero-filled.** " + human(M["critic_score"]["n"]) + " games (51.3%) have no critic score and " + human(M["user_score"]["n"]) + " (54.6%) have no user score. Deleting them would discard more than half the catalogue; filling them with 0 would be false. They remain blank and are excluded pairwise from averages (AVERAGE ignores blanks), with Review_Status = 'Unscored' making the gap explicit.",
        "**Sentinel tokens become true missing values.** `tbd` in a 0–10 score column and `N/A` in a year column would otherwise distort text comparisons and prevent numeric typing.",
        "**Unknown categories get names, not blanks.** 'Unknown Publisher', 'Unknown Developer' and 'Unrated' keep every row joinable while making missingness countable.",
        "**The Madden NFL 13 pair is retained.** Both rows are valid title/platform/year records with different sales (2.56M and 0.01M, possibly separate editions or regions); removing one would require an unverifiable guess, so both stay with Duplicate_Flag set.",
        "**Regional sums are not overwritten.** 8 rows where the four regions differ from Global_Sales by 0.02M are flagged, not edited — the rounding originates at the source and Global_Sales is the published headline figure used throughout.",
        "**Post-snapshot years are flagged, not deleted.** They are valid records (e.g. Imagine: Makeup Artist, DS, 2020) but lie outside the 1980–2016 window, so every year-based calculation filters on Year_Flag = 'OK'.",
        "**A surrogate key is added after cleaning.** Game_ID gives SQL a single-column key (see Part 1 §6–7).",
    ])

    d.h1("4. Dynamic calculated columns")
    d.p("Row-2 formulas below are written in the Cleaned Data sheet (header row 1, data rows 2–16,718). Column letters refer "
        "to the Cleaned Data layout: K–N regional sales, O Global_Sales, P Critic_Score, R User_Score, M JP_Sales, E Year_of_Release, C Platform.")
    d.table(["Column (cell)", "Formula as entered in row 2", "Function(s)", "Rule / purpose"], [
        ["D Platform_Family", "=XLOOKUP($C2,Lookups!$A$2:$A$32,Lookups!$B$2:$B$32,\"Other / Retro\")", "XLOOKUP", "Maps 31 platform codes to 7 families so dashboards and SQL can group by manufacturer."],
        ["F Release_Date", "=IF(ISNUMBER($E2),DATE($E2,12,31),\"\")", "IF, DATE", "Year-end placeholder date for age maths; blank when the year is unknown."],
        ["T Sales_Tier", "=IF($O2=\"\",\"Unknown\",IF($O2>=10,\"Blockbuster\",IF($O2>=1,\"Major\",IF($O2>=0.1,\"Modest\",\"Niche\"))))", "Nested IF", "Business band: Blockbuster 62, Major 2,013, Modest 8,751, Niche 5,891 games."],
        ["U Critic_User_Gap", "=IF(OR($P2=\"\",$R2=\"\"),\"\",ROUND($P2/10-$R2,2))", "IF, OR, ROUND", "Critic score on the same 10-point scale minus user score; positive = critics rate higher. 7,017 valid games."],
        ["V JP_Share_Pct", "=IF($O2=0,\"\",TEXT($M2/$O2,\"0.0%\"))", "IF, TEXT", "Japan share of global sales stored as formatted text; zero-guard prevents #DIV/0!."],
        ["W Years_Since_Release", "=IF($F2=\"\",\"\",DATEDIF($F2,TODAY(),\"Y\"))", "IF, DATEDIF, TODAY", "Complete years since release as at the day the file opens (5–45 at 15 Dec 2026)."],
        ["X Review_Status", "=IF($P2=\"\",\"Unscored\",IF($P2>=75,\"Generally Positive\",IF($P2>=50,\"Mixed\",\"Generally Negative\")))", "Nested IF", "Reception band that keeps unscored games visible: Unscored 8,580, Positive 3,175, Mixed 4,160, Negative 802."],
        ["Y Sales_Check", "=IF(ABS($O2-SUM($K2:$N2))>=0.02,\"Check: sum differs\",\"OK\")", "IF, ABS, SUM", "Flags the 8 rows where regional components differ from Global_Sales by 0.02M."],
    ], widths=[0.85, 2.15, 0.7, 2.35], font_size=7.3)

    d.h1("5. Descriptive statistics")
    d.p("The table below is reproduced by live formulas on the Descriptive Stats sheet. Missing scores are excluded "
        "pairwise (COUNT counts numeric cells only), so n differs by column.")

    def fmt_stat(key, stat):
        v = NU[key][stat]
        if stat == "n" or stat == "missing":
            return f"{int(v):,}"
        if key in ("Critic_Count", "User_Count", "Critic_Score"):
            return f"{v:,.2f}" if stat in ("mean", "sd", "skew") else f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}"
        return f"{v:,.3f}" if stat in ("mean", "sd", "skew") else f"{v:,.2f}"

    stat_cols = [("Global_Sales", "Global_Sales (M)"), ("Critic_Score", "Critic_Score (0–100)"),
                 ("User_Score", "User_Score (0–10)"), ("User_Count", "User_Count"), ("Years_Since_Release", "Years_Since_Release")]
    stat_rows = [("n (non-missing)", "n"), ("Missing", "missing"), ("Mean", "mean"), ("Median", "median"),
                 ("Std deviation", "sd"), ("Minimum", "min"), ("Q1 (25th pct)", "q1"), ("Q3 (75th pct)", "q3"),
                 ("Maximum", "max"), ("IQR (Q3 − Q1)", "iqr"), ("Skewness", "skew")]
    d.table(["Statistic"] + [lab for _, lab in stat_cols],
            [[lab] + [fmt_stat(k, s) for k, _ in stat_cols] for lab, s in stat_rows],
            widths=[1.2, 1.08, 1.1, 1.06, 1.1, 1.1], font_size=8.2)
    d.p("**Reading the table.** Global_Sales is extremely right-skewed: mean 0.533M is more than three times the median "
        "0.17M and skewness is 17.38, so the median and IQR are the honest summaries of a typical release. Critic_Score "
        "(mean 68.97, median 71) and User_Score (mean 7.13, median 7.50) are mildly left-skewed. User_Count is heavily "
        "skewed (mean 162 vs median 24), confirming that a small number of very popular titles attract most ratings.")

    d.h1("6. Outlier analysis (IQR method)")
    d.p("Outliers were examined on Global_Sales in the Outliers sheet using live formulas against the full 16,717-row range.")
    d.table(["Measure", "Value", "Interpretation"], [
        ["Q1 / Q3", f"{OUT['q1']:.2f}M / {OUT['q3']:.2f}M", "Half of all releases sell between 60,000 and 470,000 units."],
        ["IQR", f"{OUT['iqr']:.2f}M", "Q3 − Q1."],
        ["Lower fence (Q1 − 1.5×IQR)", f"{OUT['lower_fence']:.3f}M", "Negative and sales cannot be negative → no low outliers."],
        ["Upper fence (Q3 + 1.5×IQR)", f"{OUT['upper_fence']:.3f}M", "Titles above 1.085M units are statistically unusual."],
        ["Outlier titles", f"{human(OUT['count'])} ({OUT['pct_games']}% of games)", "1,891 releases exceed the upper fence."],
        ["Share of global sales held by outliers", f"{OUT['sales_share_pct']}%", "A minority of titles drives most unit sales."],
        ["Largest non-outlier", f"{OUT['max_non_outlier']:.2f}M", "Everything above this is an outlier."],
        ["Largest seller", "82.53M (Wii Sports, Wii, 2006)", "Bundled with the Wii console in most markets — units ≠ separate purchases."],
    ], widths=[1.9, 1.45, 3.35], font_size=8.2)
    d.callout("**Decision: outliers are kept, not deleted and not winsorised.** They are genuine best-sellers, not data "
              "entry errors (range checks and type checks show no invalid values), and deleting them would erase the "
              "very hits the business questions ask about. Instead, medians and IQR are reported alongside means, the "
              "scatter plot in Part 4 uses a log sales axis, and shares (%) are quoted for concentration claims.")

    d.h1("7. Exploratory charts")
    d.image(out_dir / "charts" / "sales_by_genre.png", 6.3,
            "Figure 2. Total global retail sales by genre, 1980–2016 (16,717 cleaned releases). Source: cleaned dataset.")
    d.bullets([
        "**Action leads on volume:** 1,745.3M units (19.6% of 8,917.88M) from 3,370 releases, followed by Sports 1,332.0M (14.9%) and Shooter 1,052.9M (11.8%). Together the top three genres account for 46.3% of sales.",
        "**Volume ≠ average:** Platform sells 828.1M from only 888 releases — the highest average among large genres (0.93M per game) — while Adventure earns 237.7M from 1,303 releases (0.18M each) and Strategy only 174.5M (2.0%).",
        "**Genre definitions matter:** 'Misc' (9.0% of sales) is a catch-all, and 75.2% of Adventure titles have no critic score, so critic-based genre rankings are less reliable than sales-based ones (see Part 5).",
    ])
    d.image(out_dir / "charts" / "sales_by_year.png", 6.3,
            "Figure 3. Global retail sales by release year, 1980–2016 (unknown years and 4 post-cutoff records excluded).")
    d.bullets([
        "**Growth to a 2008 peak:** annual sales rose from 11.4M (1980) to a peak of **671.8M in 2008**, a year with 1,427 releases; 2009 was almost level at 658.9M (1,426 releases).",
        "**Decline after 2010:** 590.6M (2010) → 507.8M (2011) → 355.8M (2012), a fall of 152.0M in one year. Sales recovered slightly in 2013 (361.2M) and eased again to 268.0M (2015).",
        "**2016 is a partial year:** the snapshot is dated 22 December 2016 and shows 130.1M from 502 releases — the steep drop partly reflects a snapshot boundary and the industry's move to digital storefronts that VGChartz retail estimates do not capture. It is not evidence of the market disappearing.",
    ])

    d.h1("8. Limitations and how they were handled")
    d.bullets([
        "**Missing review scores are structural, not random** (coverage rises from 4.9% of 1980–1999 games to 70.0% of 2000–2005 games, then falls to 45.1% of 2011–2016 games). Every score statistic reports its n, and Part 5 quantifies the bias.",
        "**Sales are third-party retail estimates** in millions of units; revenue, digital sales, mobile and most indie titles are absent.",
        "**TODAY() is volatile:** Years_Since_Release reflects the current date; the report quotes ages as at 15 December 2026.",
        "**Regional rounding:** the four regional columns sum to 8,913.64M against a Global_Sales total of 8,917.88M because source values are rounded to 2 dp; the gap (4.24M, 0.05%) is disclosed rather than hidden.",
        "**No imputation was performed** for scores or years; each derived column has an explicit blank-handling branch so excluded rows never silently become zeros.",
    ])
    save(d, out_dir / "03_Cleaning_Report.md", footer)


# ==================================================================================
# PART 3 — SQL query report
# ==================================================================================
def part3():
    out_dir = DELIVERABLES / "03_SQL"
    footer = "ITT117 Final Project · Part 3 · Prepared by " + AUTHOR
    d = Doc("Part 3 - SQL Query Report")
    d.title("SQL Database Design and Query Report", author_line())
    d.p("Part 3 turns the cleaned CSV into a normalised SQLite database, **`video_games.db`**, and answers the "
        "project questions with ten analytical queries. The same three files also let anyone rebuild the database "
        "from scratch: `01_schema.sql` (schema), `import_data.sql` (bulk load of the `import_csv/` tables) and "
        "`02_queries.sql` (all ten queries). Every query output is exported to `query_outputs/` "
        "and each query with its result is screenshotted in `query_screenshots/`.")

    d.h1("1. Database design")
    d.table(["Table / view", "Rows", "Primary key", "Foreign keys", "Purpose"], [
        ["platforms", "31", "platform_id", "—", "Dimension: platform code (UNIQUE name) and platform_family (7 families)."],
        ["genres", "12", "genre_id", "—", "Dimension: genre name (UNIQUE)."],
        ["publishers", "581", "publisher_id", "—", "Dimension: 580 named publishers + 'Unknown Publisher'."],
        ["games", "16,717", "game_id (TEXT)", "platform_id → platforms; genre_id → genres; publisher_id → publishers", "Entity: one row per cleaned release (G00001–G16717), year nullable, rating, sales_tier, review_status."],
        ["sales", "16,717", "game_id (PK, FK)", "game_id → games (1:1)", "Fact: NA/EU/JP/Other/Global sales in millions, CHECK (value ≥ 0)."],
        ["reviews", "16,717", "game_id (PK, FK)", "game_id → games (1:1)", "Fact: critic_score (CHECK 0–100, nullable), critic_count, user_score (CHECK 0–10, nullable), user_count."],
        ["vw_game_profile", "—", "—", "—", "View joining all six tables for ad-hoc SELECTs."],
    ], widths=[0.85, 0.5, 0.8, 1.5, 3.05], font_size=8.0)
    d.bullets([
        "**Normalisation:** 3NF — no repeating groups (regional sales are columns of one fact row, not repeating entities), every non-key attribute depends on its own table's key, and lookup tables hold only key + name (+ family on platforms).",
        "**Integrity checks:** `PRAGMA foreign_keys = ON` during load; `PRAGMA foreign_key_check` returned **" + str(RESULTS["fk_errors"]) + " violations**; row counts match the cleaned CSV (16,717 games = 16,717 sales = 16,717 reviews), so there are no orphan rows or missing fact rows.",
        "**Indexes:** `idx_games_platform`, `idx_games_genre`, `idx_games_publisher`, `idx_games_year`, `idx_platforms_family` speed up the GROUP BY and JOIN queries.",
        "**Nullability:** `year_of_release`, `critic_score` and `user_score` are nullable by design — missingness is preserved as SQL NULL, never as 0 or ''.",
    ])
    d.image(out_dir.parent / "01_Problem_Definition" / "04_Schema_Diagram.png", 6.6,
            "Figure 4. Entity-relationship diagram of video_games.db (PK/FK badges, 1:1 and N:1 relationships).")

    d.h1("2. Query coverage map")
    d.table(["Query", "Business question it answers", "Main SQL concepts", "Output file"], [
        ["Q1", "Top 10 best-selling games with platform, genre and scores", "SELECT, WHERE, ORDER BY, LIMIT, 4-table JOIN, NULL-safe columns", "q01_top_10_best_selling_games.csv"],
        ["Q2", "Regional market split", "Aggregate SUM/ROUND, percentage of total", "q02_regional_market_split.csv"],
        ["Q3", "Genre performance", "GROUP BY + HAVING, conditional aggregate (SUM CASE), LEFT JOIN, ROUND", "q03_genre_performance_group_by_having.csv"],
        ["Q4", "Top publishers by sales and share", "GROUP BY + HAVING, JOIN, window function (share of total), ORDER BY", "q04_top_publishers_by_sales_and_market_share.csv"],
        ["Q5", "Platform family sales by region", "Multi-table JOIN, conditional SUM per region, computed share", "q05_platform_family_sales_by_region.csv"],
        ["Q6", "Critic vs user reception by sales tier", "GROUP BY + HAVING, AVG of two scales, computed gap", "q06_critic_vs_user_reception_by_sales_tier.csv"],
        ["Q7", "Annual trend 2000–2016 with year-over-year change", "CTE, window function LAG() OVER (ORDER BY year), ROUND", "q07_annual_sales_trend_2000_2016_with_year_over_year_change.csv"],
        ["Q8", "Critically acclaimed but low-selling games", "6-table JOIN, multi-condition WHERE, ORDER BY, LIMIT", "q08_critically_acclaimed_but_low_selling_games.csv"],
        ["Q9", "Top two genres in every platform family", "Window function RANK() OVER (PARTITION BY …), CTE, JOIN", "q09_top_two_genres_in_every_platform_family.csv"],
        ["Q10", "Data-quality audit: missing scores by platform family", "GROUP BY, conditional SUM(CASE), percentage, ORDER BY", "q10_sql_data_quality_audit_missing_scores_by_platform_family.csv"],
    ], widths=[0.4, 1.95, 2.35, 2.0], font_size=7.8)

    d.h1("3. Analytical queries and results")
    d.p("Each query below shows the SQL as stored in `02_queries.sql`, a compact result table (full output in the named "
        "CSV) and a short interpretation. Sales are millions of units; blank critic/user cells mean the game is unscored.")

    emit_query(d, "q01",
               "Lists the ten best-selling releases with platform, release year, genre and both scores. `WHERE g.global_sales >= 10` restricts to true blockbusters before ordering and limiting.",
               "All ten titles are Nintendo-published: five are on the Wii alone (Wii Sports 82.53M, Mario Kart Wii 35.52M, Wii Sports Resort 32.77M, Wii Play 28.92M, New Super Mario Bros. Wii 28.32M), with Game Boy, NES and DS classics filling the rest. The top ten together account for 368.04M units — " + f"{CON['top10_games_share_pct']}%" + " of all 8,917.88M. Four of the ten (Super Mario Bros., Pokemon Red/Blue, Tetris, Duck Hunt) have no critic score, illustrating that the biggest historical sellers predate modern review coverage — a blank critic cell must not be read as a bad score.")
    emit_query(d, "q02",
               "One-row summary of total units and the share of global sales captured by each of the four regions, using conditional aggregate-style SUMs over the sales table.",
               "North America is the single largest market with 4,400.84M units (49.3% of the global total), followed by Europe 2,424.14M (27.2%), Japan 1,297.4M (14.5%) and all other regions 791.26M (8.9%). The four regions sum to 8,913.64M against a Global_Sales total of 8,917.88M — a 4.24M (0.05%) gap caused by 2-decimal rounding at source (flagged row-by-row in Part 2), not by missing rows. Any regional claim should therefore be phrased as 'about half of retail units were sold in North America'.")
    emit_query(d, "q03",
               "Aggregates genres with GROUP BY, keeps only genres with at least 500 releases using HAVING, and measures both sales volume and review coverage with conditional aggregation.",
               "All 12 genres pass the HAVING threshold of 500 releases. Action is the largest genre by both releases (3,370) and sales (1,745.3M, 19.6% of the market, 0.52M per game), but Platform earns the highest average per release among large genres: 828.1M from 888 titles (0.93M each). Shooter is the most efficient big genre on review coverage (only 28.6% of titles unscored, 70.2 average critic), whereas Adventure (75.2% unscored, 0.18M average) and Misc (70.1% unscored) are least covered. Genre averages for critic score therefore compare different subsets and should not be used to crown a 'best-reviewed genre' without noting coverage.")
    emit_query(d, "q04",
               "Top ten publishers by total sales, keeping only publishers above 100M units (HAVING), with release count, market share and reviewed-average critic score.",
               "Nintendo is the clear market leader with 1,788.8M units (20.1% of global sales) from 706 releases and the highest average critic score in the table (75.5). Electronic Arts sells nearly as many units across almost twice the releases (1,117.0M from 1,356, 12.5%). The ten publishers shown together hold 70.2% of all units, which quantifies the concentration behind Finding 1 of the executive summary. Average critic is computed only over each publisher's scored releases, so it compares different coverage levels (310 scored of 706 for Nintendo, 1,029 of 1,356 for Electronic Arts).")
    emit_query(d, "q05",
               "Splits each platform family's sales across the four regions and computes Japan's share of each family's total, showing how regionally polarised the platforms are.",
               "Sony PlayStation (3,588.4M, 40.2% of all sales) and Nintendo (3,499.8M, 39.2%) together account for nearly four-fifths of the market, with Xbox third (1,389.3M, 15.6%). The regional mix differs sharply: Japan supplies 21.8% of Nintendo's sales (762.0M) and 13.2% of Sony's (473.9M) but only about 1% of Xbox sales (14.2M) — a reminder never to present a global average as a universal pattern. PC sales skew towards Europe (142.4M vs 94.5M in North America), consistent with its later release footprint and digital channels that this retail dataset undercounts.")
    emit_query(d, "q06",
               "Compares average critic score, average user score and the critic-minus-user gap across the four Sales_Tier bands, keeping tiers with at least 50 releases (HAVING).",
               "Reception moves with commercial tier, but critics and users move differently. Blockbusters (62 games, 18.33M average sales) score 86.8 with critics and 7.38 with users — a gap of +1.30 on a 10-point scale, meaning critics are considerably more generous to big sellers than users are. Among Niche releases (5,891 games) the gap reverses to −0.40 (critics 63.9 vs users 6.90). Critic scores also have far fewer observations in every tier (for example 2,045 of 5,891 niche games), so these averages describe scored titles only — which are exactly the bigger sellers (see Part 5).")
    emit_query(d, "q07",
               "Builds a per-year summary for 2000–2016 using a CTE and compares each year with the previous one via the LAG window function; illustrates year-over-year change and peak identification.",
               "Sales rose from 201.6M in 2000 to the dataset peak of 671.8M in 2008 (1,427 releases), the largest single-year gain being 2001 (+129.9M). After 2008 the trend reverses: −12.9M in 2009, −68.3M in 2010, and a sharp −152.0M in 2012 (to 355.8M on only 653 releases). A small 2013 rebound (+5.4M) is followed by further declines to 130.1M in 2016. Because the snapshot is dated 22 December 2016, the final year is incomplete, and because digital downloads are not captured, the post-2010 decline should be read as a decline in **retail unit sales recorded by VGChartz**, not as a measure of the whole industry.")
    emit_query(d, "q08",
               "Finds titles that critics loved (critic score ≥ 85) but that sold under 0.5M units in 2000–2016, joining all six tables to also show genre, publisher, platform and user score.",
               "The result is dominated by PC releases: 11 of the 15 rows are PC titles that scored 92–96 with critics yet sold between 0.01M (Grand Theft Auto III, 0.01M) and 0.41M (BioShock) at retail. Console examples such as Ninja Gaiden Black (Xbox, 94) and Skies of Arcadia (Dreamcast, 93) are similarly low. This is not evidence that quality does not matter — it shows that retail-only measurement undercounts PC games (sold increasingly through digital stores from the mid-2000s) and that critical acclaim is neither necessary nor sufficient for retail volume. The query is a practical demonstration of the correlation caveat in Part 4.")
    emit_query(d, "q09",
               "Ranks genres inside each platform family by total sales with RANK() OVER (PARTITION BY family ORDER BY sales DESC) and keeps the top two per family.",
               "Every platform family has its own genre 'personality'. Sony PlayStation leads with Action (878.7M) and Sports (629.5M); Nintendo with Platform (578.3M) and Action (474.5M); Xbox with Shooter (400.9M) and Action (326.3M); PC with Simulation (52.6M) and Role-Playing (47.7M); Atari with Action (29.3M) and Shooter (26.5M); Sega with Platform (20.3M) and Fighting (16.3M); the tiny Other/Retro group with Fighting (1.4M) and Role-Playing (1.3M). The window function returns ranked rows without losing detail, which a simple GROUP BY could not do in one pass.")
    emit_query(d, "q10",
               "A quality-audit query over the database: counts games, missing release years and missing critic/user scores per platform family, and computes the missing-critic percentage for each family.",
               "Review coverage is strongly uneven. Xbox (523 of 2,333 missing, 22.4%) and PC (259 of 974, 26.6%) are best covered, Sony PlayStation is 53.1% unscored (3,571 of 6,723) and Nintendo 61.0% (3,825 of 6,271). The two oldest families are effectively unmeasured: 94.6% of Sega titles and 100% of Atari and Other/Retro titles have no critic score. Missing years are small everywhere (17–101 per family). This is the SQL evidence that missingness is not random — it tracks platform generation and era — and it justifies the caution used when comparing average critic scores across families.")

    d.h1("4. Reproducing the database and results")
    d.p("Three equivalent routes are supported:")
    d.numbers([
        "**Python (used to build this portfolio):** run `python scripts/build_database.py` from the project root. It recreates the CSV extracts, the SQLite file, runs all ten queries, exports every CSV and prints the foreign-key check (0 violations).",
        "**sqlite3 command line:** from `deliverables/03_SQL/`, run `sqlite3 video_games.db < import_data.sql` to rebuild data into an existing schema, then `sqlite3 -header -column video_games.db < 02_queries.sql` to run the queries, or use `.read 02_queries.sql` inside the shell.",
        "**DB Browser for SQLite (GUI):** open `video_games.db` → Execute SQL tab → open `02_queries.sql` → Execute all; use the Database Structure tab to see tables, indexes and constraints.",
    ])
    d.callout("**Deliverables for Part 3:** `01_schema.sql`, `02_queries.sql`, `import_data.sql`, `import_csv/` (six normalised tables), `video_games.db`, `query_outputs/` with ten CSV files plus `_results.json`, and `query_screenshots/` with ten PNG screenshots. Schema diagram: `../01_Problem_Definition/04_Schema_Diagram.png`.")

    d.h1("5. Query result screenshots")
    d.p("Each screenshot shows the SQL for one query and the formatted result table it returned from "
        "`video_games.db`. The PNG files are in `query_screenshots/`.")
    for qid in [f"q{i:02d}" for i in range(1, 11)]:
        q = Q[qid]
        shot = out_dir / "query_screenshots" / (q["csv"].removesuffix(".csv") + ".png")
        if shot.exists():
            rows = f"{q['row_count']:,} row" + ("" if q["row_count"] == 1 else "s")
            d.image(shot, 6.4, f"{qid.upper()} — {q['title']}: SQL query and result table ({rows} returned).")
    save(d, out_dir / "03_SQL_Query_Report.md", footer)


# ==================================================================================
# PART 4 — Executive summary + dashboard build notes
# ==================================================================================
def part4():
    out_dir = DELIVERABLES / "04_Dashboard"
    footer = "ITT117 Final Project · Part 4 · Prepared by " + AUTHOR

    # ---------------- Executive summary ----------------
    d = Doc("Part 4 - Executive Summary")
    d.title("Executive Summary: Global Video Game Sales and Reception, 1980–2016", author_line())
    d.h1("1. Purpose and scope")
    d.p("This summary presents the three most important findings from the cleaned dataset of **16,717 video game "
        "releases (1980–2016)** and translates them into recommendations. Sales are retail units in millions; review "
        "scores cover only the titles that have them. The analysis answers the four questions defined in Part 1: "
        "market performance, regional and genre mix, the link between reception and sales, and data quality.")

    d.h1("2. The dashboard")
    d.p("The interactive dashboard is delivered as **`dashboard.html`** — a single self-contained file that I coded "
        "myself in HTML, CSS and JavaScript. It opens in any modern browser and works offline (no CDN, no install).")
    d.table(["Asset", "What it is / where to find it"], [
        ["`dashboard.html`", "Interactive dashboard: 5 chart types (area/line, donut, horizontal bars, scatter, stacked bars), KPI cards and 5 filter controls (Genre, Platform Family, Year From, Year To, Sales measure)."],
        ["`dashboard_screenshot.png`", "High-resolution screenshot of the dashboard at default settings (used on the portfolio page)."],
        ["`dashboard_data.csv`", "16,717 rows × 27 columns (the Part 2 clean file); the dashboard is built from this data."],
    ], widths=[1.55, 5.15], font_size=8.2)
    d.table(["Dashboard feature", "Detail"], [
        ["KPI cards", "Global sales in view, games in view, average critic score (with scored / unscored counts), top genre in view, top publisher in view."],
        ["Chart 1 — area/line", "Sales by release year with the 2008 peak (671.8M) annotated."],
        ["Chart 2 — donut", "Regional sales mix (North America 49.3%, Europe 27.2%, Japan 14.6%, Other 8.9% at default 1980–2016 view)."],
        ["Chart 3 — horizontal bar", "Top 10 games and sales by genre."],
        ["Chart 4 — scatter (log y-axis)", "Critic score vs global sales, r = 0.39, n = 7,983 scored games in the default view."],
        ["Chart 5 — stacked bar", "Sales of each platform family split by region."],
        ["Interactive filters", "Genre, Platform family, Year from, Year to, Sales measure (Global / NA / EU / JP / Other); all charts and KPIs update together."],
    ], widths=[1.7, 5.0], font_size=8.2)
    d.pagebreak()
    d.image(out_dir / "dashboard_screenshot.png", 5.6,
            "Figure 5. The interactive dashboard at default settings (all genres and families, 1980–2016).")
    d.pagebreak()

    d.h1("3. Top three findings")
    d.h2("Finding 1 — A small number of titles and publishers capture most of the market")
    d.p("Sales are extremely concentrated. Using the IQR rule on Global_Sales, **" + human(OUT["count"]) + " releases (" + f"{OUT['pct_games']}%" + ") sell above 1.085M units, and these titles account for " + f"{OUT['sales_share_pct']}%" + " of all " + money(T["Global_Sales"], 2) + " sold**. The top ten games alone account for " + f"{CON['top10_games_share_pct']}%" + " (" + money(CON["top10_games_sales"], 2) + "), led by Wii Sports (82.53M). At publisher level, Nintendo holds " + f"{CON['nintendo_share_pct']}%" + " of global units from 706 releases, and the top ten publishers hold " + f"{CON['top10_publishers_share_pct']}%" + ". The median title sells just " + f"{NU['Global_Sales']['median']:.2f}M." + " **So what:** unit sales are a hit-driven business; average-based comparisons are dominated by outliers, and the median is the better description of a typical game.")
    d.h2("Finding 2 — Retail sales peaked in 2008 and fell sharply to 2016, but the decline is partly a measurement boundary")
    d.p("Annual retail sales grew from 11.4M (1980) to a peak of **" + f"{FACTS['peak_year_sales']:.1f}M in {FACTS['peak_year']}" + "** (1,427 releases). By 2012 they had fallen to 355.8M and by 2016 to **" + f"{FACTS['min_trend_year_sales_2016']:.1f}M" + "** — an 81% drop from the peak. The shape is clear in the year trend (Q7 in Part 3, chart on the dashboard). **So what:** for retail-era decision makers, the 2008–2010 window was the high point of boxed software; however, two caveats belong beside any 'market decline' claim: 2016 is a partial snapshot (22 December 2016), and digital storefronts, mobile and free-to-play are outside the dataset, so the fall describes physical retail units, not total industry revenue.")
    d.h2("Finding 3 — Scores are only weakly related to sales, and missing review coverage is systematic")
    d.p("Among the " + human(S["critic_scored"]) + " games with a critic score, the correlation between Critic_Score and Global_Sales is **r = " + f"{COR['critic_vs_global_pearson']:.3f}" + "** (r = " + f"{COR['critic_vs_log_global']:.3f}" + " on a log sales scale) and User_Score is even weaker (r = " + f"{COR['user_vs_global_pearson']:.3f}" + "). Critics and users agree only moderately with each other (r = " + f"{COR['critic_vs_user']:.3f}" + "), and their gap depends on commercial tier: Blockbuster titles average 86.8 from critics but 7.38 from users (a +1.30 gap on a 10-point scale), whereas Niche titles show a −0.40 gap. Meanwhile **only " + f"{CB['scored_games_share_pct']}%" + " of games have a critic score, yet those scored games hold " + f"{CB['scored_sales_share_pct']}%" + " of all sales** — scored titles average " + f"{CB['scored_mean_sales']:.3f}M" + " vs " + f"{CB['unscored_mean_sales']:.3f}M" + " for unscored ones (medians 0.24M vs 0.12M), and 95.1% of 1980–1999 titles are unscored. **So what:** review scores are a quality signal but not a sales forecast; any statement such as 'games with higher scores sell better' must be qualified by the fact that scores exist mainly for bigger, more recent titles.")

    d.h1("4. Recommendations")
    d.numbers([
        "**Concentrate portfolio bets, but budget like a hit-driven market.** Because ~11% of titles produce ~62% of units, greenlighting should target a small number of high-potential releases per platform family, with marketing spend concentrated on genre/platform combinations with a proven audience: Action and Sports on PlayStation, Platform and Action on Nintendo, Shooter on Xbox, Simulation and Role-Playing on PC (Q3, Q9).",
        "**Use review scores as a complement to sales forecasting, not a substitute.** The weak critic–sales correlation (r = 0.245) means pre-release review averages explain only a small share of commercial outcomes. Combine scores with platform family, genre, release window and regional fit; and treat 'Unscored' as its own group rather than assuming low quality.",
        "**Plan by region, not just globally.** North America is about half of all retail units, but Japan is 21.8% of Nintendo's sales versus about 1% of Xbox's (Q5). Platform holders and publishers should set channel, localisation and launch timing per region instead of scaling a single global plan.",
        "**Do not read the post-2008 decline as the whole industry shrinking without additional data.** Before making investment or exit decisions, complement this retail dataset with digital-store data (Steam, PlayStation Store, Xbox Live, eShop) and audited company revenue. Recommending a full retail-only dashboard to leadership should include this caveat in the footer, as the dashboard does.",
        "**Treat data coverage as a first-class metric.** Report scored n and missingness beside every score average (Q10) and flag the 8 rounding rows, the 2 duplicate-flag rows and the 4 post-cutoff years rather than silently excluding them.",
    ])

    d.h1("5. Limitations and next steps")
    d.bullets([
        "**Coverage:** retail units only; no digital, mobile, free-to-play or most indie self-published sales; 'Other' regions are 8.9% of units; 51.3% of games lack a critic score and 54.6% a user score.",
        "**Measurement:** VGChartz figures are third-party estimates in units, not revenue; packaged bundles (e.g. Wii Sports) inflate unit counts; User_Count median is 24, so user averages rest on small, self-selected samples.",
        "**Timing:** snapshot cut-off 22 December 2016; 2016 is incomplete; 4 rows dated 2017/2020 are excluded from trend calculations.",
        "**Next steps:** join with digital sales and company financials; repeat the analysis after 2016; weight user scores by User_Count; and, if time allows, extend the dashboard with a regional comparison view.",
    ])
    save(d, out_dir / "01_Executive_Summary.md", footer)

    # ---------------- Dashboard build notes ----------------
    d = Doc("Part 4 - Dashboard Build Notes")
    d.title("Dashboard Build Notes", author_line())
    d.p("I coded the interactive dashboard myself as a single self-contained HTML file, using HTML for the page "
        "structure, CSS for the layout and styling, and plain JavaScript with inline SVG for the charts. No "
        "dashboard software was used. `dashboard.html` opens in any modern browser and works offline.")
    d.callout("**At a glance.** The dashboard has five chart types and five filters, and every filter updates every "
              "chart and KPI together.")

    d.h1("1. Files")
    d.table(["File", "What it is"], [
        ["`dashboard.html`", "The coded dashboard: HTML, CSS and JavaScript in one offline file."],
        ["`dashboard_data.csv`", "16,717 rows × 27 columns (the Part 2 clean file) used as the data source."],
        ["`dashboard_screenshot.png`", "High-resolution screenshot of the dashboard at default settings."],
        ["`01_Executive_Summary.md/.docx`", "Top three findings and recommendations drawn from the dashboard."],
    ], widths=[1.75, 4.95], font_size=8.2)

    d.h1("2. How the dashboard was coded")
    d.numbers([
        "The cleaned data is embedded in `dashboard.html` as a JSON array of 16,717 game records, so the file needs no server or internet connection.",
        "A `filtered()` function applies the current filter state (genre, platform family, year range, sales measure) and returns the matching subset of rows.",
        "Every KPI card and chart is redrawn from that filtered subset whenever a filter changes, so all views stay in sync.",
        "The five charts are drawn as SVG in JavaScript: the year trend line, regional donut, horizontal bars (top 10 games, sales by genre, top publishers), critic score vs sales scatter (log scale) and platform-family stacked bars.",
        "Missing scores stay blank and are never treated as zero, matching the cleaning decisions in Part 2.",
    ])

    d.h1("3. Chart types and filters")
    d.table(["Chart type", "What it shows"], [
        ["Area / line", "Sales by release year with the 2008 peak (671.8M) annotated."],
        ["Donut", "Regional sales mix (North America, Europe, Japan, Other)."],
        ["Horizontal bars", "Top 10 games, sales by genre and top publishers."],
        ["Scatter (log y-axis)", "Critic score vs global sales."],
        ["Stacked bars", "Sales of each platform family split by region."],
    ], widths=[1.6, 5.1], font_size=8.2)
    d.p("**Filters (five):** Genre, Platform family, Year from, Year to and Sales measure "
        "(Global / NA / EU / JP / Other). Each filter updates every chart and KPI at once, and a Reset button returns to the defaults.")

    d.h1("4. Rebuilding the dashboard")
    d.p("`python scripts/build_dashboard.py` reads `data/clean/video_games_clean.csv`, writes `dashboard_data.csv` and "
        "`dashboard.html`, and captures `dashboard_screenshot.png` with headless Chrome if it is installed.")
    save(d, out_dir / "02_Dashboard_Build_Notes.md", footer)


# ==================================================================================
# PART 5 — Data ethics & bias audit + evidence CSVs
# ==================================================================================
def part5():
    out_dir = DELIVERABLES / "05_Data_Ethics"
    out_dir.mkdir(parents=True, exist_ok=True)
    footer = "ITT117 Final Project · Part 5 · Prepared by " + AUTHOR

    # ---- evidence CSVs computed directly from the cleaned data ----
    rows, _ = load_clean()
    total_sales = sum(r["Global_Sales"] for r in rows)
    scored = [r for r in rows if r["Critic_Score"] is not None]
    unscored = [r for r in rows if r["Critic_Score"] is None]
    n_all = len(rows)

    def write_csv(name, headers, data):
        p = out_dir / name
        with p.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(headers)
            w.writerows(data)
        print("wrote", p.relative_to(DELIVERABLES.parent).as_posix())

    write_csv("evidence_missingness_by_era.csv",
              ["Era", "Games", "Missing_Critic", "Missing_Critic_Pct", "Missing_User", "Missing_User_Pct"],
              [[e["era"], e["games"], e["missing_critic"], e["missing_critic_pct"], e["missing_user"], e["missing_user_pct"]]
               for e in FACTS["era_coverage"]])
    write_csv("evidence_missingness_by_family.csv",
              ["Platform_Family", "Games", "Missing_Year", "Missing_Critic", "Missing_Critic_Pct", "Missing_User", "Missing_User_Pct"],
              [[e["family"], e["games"], e["missing_year"], e["missing_critic"], e["missing_critic_pct"], e["missing_user"], e["missing_user_pct"]]
               for e in FACTS["family_coverage"]])
    write_csv("evidence_missingness_by_genre.csv",
              ["Genre", "Games", "Missing_Critic", "Missing_Critic_Pct"],
              [[e["genre"], e["games"], e["missing_critic"], e["missing_critic_pct"]] for e in FACTS["genre_coverage"]])

    def group_stats(sub):
        sales = [r["Global_Sales"] for r in sub]
        return [len(sub), len(sub) / n_all * 100, sum(sales), sum(sales) / total_sales * 100,
                sum(sales) / len(sub), st.median(sales)]

    scored_stats = group_stats(scored)
    unscored_stats = group_stats(unscored)
    write_csv("evidence_scored_vs_unscored.csv",
              ["Group", "Games", "Share_of_Games_Pct", "Total_Sales_M", "Share_of_Sales_Pct", "Mean_Sales_M", "Median_Sales_M"],
              [["Scored (has Critic_Score)"] + [round(v, 3) for v in scored_stats],
               ["Unscored (no Critic_Score)"] + [round(v, 3) for v in unscored_stats]])

    claims = [
        ["Review scores are missing for about half of the catalogue", "evidence_missingness_by_era.csv; 03_Cleaning_Log.csv",
         f"Critic missing {M['critic_score']['n']:,} of {n_all:,} ({M['critic_score']['pct']}%); User missing {M['user_score']['n']:,} ({M['user_score']['pct']}%)", "Part 2 / SQL Q10"],
        ["Missingness is not random — it tracks era", "evidence_missingness_by_era.csv",
         "1980-1999: 95.1% missing critic; 2000-2005: 30.0%; 2006-2010: 49.6%; 2011-2016: 54.9%", "SQL Q7, Q10 / Part 5 §2"],
        ["Missingness is not random — it tracks platform family", "evidence_missingness_by_family.csv",
         "Atari 100%, Other/Retro 100%, Sega 94.6%, Nintendo 61.0%, Sony 53.1%, PC 26.6%, Xbox 22.4% missing critic", "SQL Q10 / Part 5 §2"],
        ["Scored games are larger sellers than unscored games", "evidence_scored_vs_unscored.csv",
         f"Scored {CB['scored_games_share_pct']}% of games hold {CB['scored_sales_share_pct']}% of sales; mean {CB['scored_mean_sales']:.3f}M vs {CB['unscored_mean_sales']:.3f}M; median {CB['scored_median_sales']:.2f}M vs {CB['unscored_median_sales']:.2f}M", "Part 4 Finding 3 / Part 5 §3"],
        ["Critic score has only a weak positive association with sales", "data/project_facts.json (correlations)",
         f"Pearson r = {COR['critic_vs_global_pearson']} raw; r = {COR['critic_vs_log_global']} on log sales; n = {S['critic_scored']:,}", "SQL Q8 / Dashboard scatter / Part 4"],
        ["Critics and users differ, more so for big sellers", "query_outputs/q06_critic_vs_user_reception_by_sales_tier.csv",
         f"r(critic, user) = {COR['critic_vs_user']}; Blockbuster gap +1.30, Niche gap -0.40; mean gap {COR['mean_critic_minus_user_10']}", "SQL Q6 / Part 4 Finding 3"],
        ["User ratings rest on small, self-selected samples", "data/project_facts.json (numeric User_Count)",
         f"median User_Count = {NU['User_Count']['median']:.0f} ratings per game; mean {NU['User_Count']['mean']:.1f}; max {NU['User_Count']['max']:,.0f}", "Part 2 descriptive stats / Part 5 §2"],
        ["Regional coverage is uneven — 'Other' regions are a small residual", "project_facts.json (regional_share_pct)",
         f"NA {SH['NA']}%, EU {SH['EU']}%, JP {SH['JP']}%, Other {SH['Other']}% of global units", "SQL Q2 / SQL Q5"],
        ["No personal data is present in the dataset", "01_Problem_Definition/01_Project_Brief.md §6",
         "16/16 raw columns are product attributes, aggregate sales or aggregate scores; no individual-level identifiers", "Part 1 PII check"],
    ]
    write_csv("evidence_headline_claims.csv", ["Claim", "Evidence_File", "Key_Figure", "Referenced_In"], claims)

    d = Doc("Part 5 - Data Ethics and Bias Audit")
    d.title("Critical Reflection: Sampling Bias, Missing Populations and Risks of Misinterpretation", author_line())

    d.h1("1. Critical reflection (one paragraph)")
    d.callout(
        "A critical reading of this project shows that the dataset is not a neutral mirror of the video game industry. "
        "It is a secondary snapshot compiled from VGChartz retail estimates and Metacritic review records up to 22 December "
        "2016, so it captures boxed console, handheld and PC releases that reached physical storefronts and omits the "
        "fastest-growing parts of the market — digital downloads, mobile games, free-to-play titles and most "
        "independently published releases — while the 'Other' regions account for only 8.9% of recorded sales and 40.5% "
        "of titles carry no age rating. Coverage of review scores is itself a sampling problem: 51.3% of games have no "
        "critic score and 54.6% no user score, missingness rises to 95.1% for 1980–1999 titles, and scored games are "
        "larger sellers on average (0.689M vs 0.386M), so any 'average' reception figure describes a better-selling, "
        "mostly modern subset rather than the full catalogue; user scores add a second layer of self-selection bias "
        "because they come from a small number of motivated raters (median 24 per game). The collection process is also "
        "limited: sales are third-party estimates rather than audited sell-through, they measure units rather than "
        "revenue, and bundled titles such as Wii Sports inflate unit totals without reflecting separate purchases. "
        "Consequently, the analysis must resist causal and totalising claims — the weak correlation between critic score "
        "and sales (r = 0.245) does not mean reviews are irrelevant, only that they explain little of the variation in a "
        "market shaped by platform, franchise and region, and the apparent decline after 2008 cannot be read as the "
        "industry shrinking when a partial 2016 snapshot and the shift to digital are built into the data's boundaries. "
        "Treating these gaps as findings rather than nuisances, reporting sample sizes beside every statistic, and "
        "refusing to treat missing scores as zeros were the most important ethical choices I made.")
    d.p("The sections below expand each point with evidence from Parts 2–4 and the exported `evidence_*.csv` files.")

    d.h1("2. Sampling bias and missing populations")
    d.h2("2.1 Who and what is in the sample — and who is not")
    d.bullets([
        "**Physical retail only.** VGChartz tracks boxed sales for console, handheld and PC platforms. Digital storefronts (Steam, PlayStation Store, Xbox Live, Nintendo eShop), mobile app stores, subscription services and free-to-play in-game spending are absent. Any title released mainly or only digitally is under-represented or missing completely — visible in SQL Q8, where 11 of the 15 critically acclaimed low sellers (92–96 critic) are PC titles selling 0.01–0.41M at retail.",
        "**Regional imbalance.** North America supplies 49.3% of units, Europe 27.2%, Japan 14.5%, and the residual 'Other' bucket only 8.9% — Latin America, Asia-Pacific outside Japan, Africa and the Middle East are collapsed into one undifferentiated column, so no conclusion about those markets is possible.",
        "**Catalogue imbalance over time.** The 1980–1999 era has 1,974 releases (11.8% of the data), 2000–2005 has 4,137, 2006–2010 has 6,311 and 2011–2016 has 4,022. Back-catalogue coverage is partial, which is a form of survivorship bias: famous older hits are listed, obscure older titles are not.",
        "**Snapshot boundary.** The file is dated 22 December 2016; 2016 therefore has only 502 releases and 130.1M units, and no year after 2016 exists (four stray 2017/2020 rows are flagged and excluded from trends).",
        "**Category gaps.** 40.5% of games have no ESRB rating ('Unrated'), 39.6% no developer, and 0.3% no publisher; the 'Other / Retro' platform family has only 24 games. Sub-group comparisons for these groups are weak or impossible.",
    ])
    d.h2("2.2 Missingness in review scores is systematic")
    d.p("Score missingness is the clearest sampling problem in the dataset. It is not a random 50% sample: coverage "
        "changes dramatically by era and by platform family.")
    d.table(["Era", "Games", "Missing critic", "Missing critic %", "Missing user", "Missing user %"],
            [[e["era"], f"{e['games']:,}", f"{e['missing_critic']:,}", f"{e['missing_critic_pct']}%", f"{e['missing_user']:,}", f"{e['missing_user_pct']}%"]
             for e in FACTS["era_coverage"]],
            widths=[0.9, 0.8, 1.05, 1.1, 1.0, 1.1], font_size=8.3)
    d.p("Older titles are almost never scored (95.1% of 1980–1999 releases lack a critic score) while 2000–2005 is the "
        "best-covered era (30.0% missing). Using an era-wide average critic score would therefore compare a tiny, "
        "unrepresentative handful of 1980s titles with a broad modern sample.")
    d.table(["Platform family", "Games", "Missing year", "Missing critic", "Missing critic %", "Missing user %"],
            [[e["family"], f"{e['games']:,}", f"{e['missing_year']:,}", f"{e['missing_critic']:,}", f"{e['missing_critic_pct']}%", f"{e['missing_user_pct']}%"]
             for e in FACTS["family_coverage"]],
            widths=[1.3, 0.7, 0.9, 1.0, 1.05, 1.05], font_size=8.3)
    d.p("By genre the range is narrower but still material: Adventure (75.2% missing critic), Misc (70.1%), Puzzle "
        "(61.4%) and Simulation (59.7%) are worst covered, while Shooter (28.6%), Racing (40.6%) and Action (43.9%) are "
        "best covered (full table in `evidence_missingness_by_genre.csv`). Genre-level 'average critic' therefore "
        "compares different sub-populations.")

    d.h1("3. Limitations in how the data was collected")
    d.bullets([
        "**Estimates, not audited sales.** VGChartz figures are third-party estimates assembled from retail tracking and publisher statements; they are not point-of-sale totals. The dataset's own internal check already shows rounding noise: 8 rows where NA+EU+JP+Other differs from Global_Sales by 0.02M, and the four regions sum to 8,913.64M against a Global_Sales total of 8,917.88M (a 4.24M gap).",
        "**Units, not revenue.** Sales are millions of copies. Prices differ by platform, region, year and discounting, and bundles distort the count: Wii Sports (82.53M) and Wii Play (28.92M) were bundled with hardware in most markets, so 'best-selling game' reflects units shipped in bundles rather than separate consumer choice.",
        "**Editorial review coverage.** Critic scores exist only where Metacritic aggregated professional reviews; the number of reviews per scored game ranges from 3 to 113 with a median of 21, so a '70' can rest on three outlets or sixty. Older and niche titles were simply not reviewed.",
        "**Self-selected user ratings.** User scores come from people motivated enough to log in and rate; the median game has just 24 ratings (mean 162, max 10,665), so a handful of enthusiastic or angry raters can move the average. User_Score also contains an archaic 0.0 value that is a valid-looking extreme rather than missing data.",
        "**Unverifiable provenance and no student primary collection.** The file was scraped on an unknown date before 22 Dec 2016 and is used second-hand; I could not audit how 'tbd' or missing categories were originally produced, only standardise them.",
        "**Cross-sectional snapshot.** There is no time dimension beyond release year: no patch history, price cuts, or post-launch sales trajectory, which prevents causal statements about reviews and sales.",
    ])

    d.h1("4. Risks of misinterpreting the findings")
    d.table(["Misinterpretation risk", "Where it would appear", "Evidence against / mitigation"], [
        ["'High critic scores cause high sales' (correlation → causation)",
         "Scatter plot, Q6, Q8",
         f"r = {COR['critic_vs_global_pearson']} (raw) / {COR['critic_vs_log_global']} (log scale) is weak; reverse causality and confounders (franchise, marketing, platform installed base) are plausible; 15 titles scoring 92–96 sold only 0.01–0.41M (Q8)."],
        ["Treating missing scores as zero or dropping unscored games",
         "Averages, genre/family rankings",
         f"51.3% missing critic, 54.6% missing user; dropping them would delete 8,580 games. Scored games are bigger sellers ({CB['scored_mean_sales']:.3f}M vs {CB['unscored_mean_sales']:.3f}M mean; 0.24M vs 0.12M median) and scored games hold {CB['scored_sales_share_pct']}% of sales. Scores are left NULL and never recoded to 0."],
        ["'The industry is shrinking after 2008' (market decline)",
         "Year chart, Q7, dashboard",
         f"2016 is a partial snapshot (502 releases, 130.1M) and digital/mobile sales are excluded; trend is reported as retail unit decline with both caveats in the caption and dashboard footer."],
        ["'Average critic = 69' describes all games",
         "Executive summary KPI",
         "It describes the 8,137 scored games only, skewed towards larger, more recent releases; KPI card and SQL Q3 report n and missing % alongside the average."],
        ["Era / platform confounding (Simpson-style)",
         "Genre or family average critic comparisons",
         "Sega's 87.4 average critic rests on only 14 scored titles (94.6% missing); Atari and Other/Retro have none. Unscored and small-n groups are shown as '–' or 'n/a', not ranked."],
        ["'Top 10 games = only 4% of sales, so concentration is low'",
         "Q1, dashboard top-10",
         "Concentration is better shown by the IQR analysis: 11.3% of titles (1,891) hold 61.9% of sales, and the top 10 publishers hold 70.2% (Q4). Top-10 share out of 16,717 games is a misleading denominator."],
        ["Treating units as revenue or consumer demand",
         "Top games, publisher rankings",
         "Wii Sports and Wii Play were bundled; data carry no prices. Report units explicitly and flag bundles in limitations."],
        ["Generalising to the whole industry",
         "Any 'market share' claim",
         "Only retail boxed sales are covered; 'Other' regions are 8.9%; mobile and digital are absent. Findings are scoped to the recorded retail dataset."],
    ], widths=[1.35, 1.2, 4.15], font_size=7.9)

    d.h1("5. Mitigation actions taken in this project")
    d.table(["Risk", "Action in the pipeline", "Where to see it"], [
        ["Missing scores mistaken for zero", "Sentinels 'tbd' and 'N/A' converted to blank/NULL; Review_Status = 'Unscored'; SQL AVG ignores NULLs; dashboard footer states it.", "Cleaning Log steps 4–5; Cleaned Data col X; SQL Q6; dashboard"],
        ["Hidden category gaps", "Explicit labels 'Unknown Publisher', 'Unknown Developer', 'Unrated' rather than blank.", "Cleaning Log step 6; Data Dictionary"],
        ["Questionable rows silently removed", "Only 2 unusable rows (blank Name + blank Genre) are removed and exported to Removed Rows; 8 rounding rows, 2 duplicate-flag rows, 4 post-cutoff rows are retained and flagged.", "Removed Rows sheet; Sales_Check, Duplicate_Flag, Year_Flag"],
        ["Skew and outliers driving averages", "Median and IQR reported beside the mean; log-scale scatter; shares used for concentration; outliers retained but quantified.", "Part 2 §5–6; Outliers sheet; dashboard scatter"],
        ["Comparisons across unequal coverage", "Every score statistic reports n; Q10 audits missingness by family; era and genre coverage tables exported.", "SQL Q3, Q6, Q10; evidence_missingness_*.csv"],
        ["Over-claiming trends", "Year charts exclude 269 unknown-year and 4 post-cutoff rows; 2016 and digital-shift caveats written on the chart, in the executive summary and dashboard footer.", "Part 2 Figure 3; dashboard footer; Part 4 Finding 2"],
        ["Unclear provenance / licensing", "Licence and source limitations stated in Part 1; raw file kept unchanged for audit; no PII asserted after a 16-field check.", "Part 1 §2 and §6"],
    ], widths=[1.35, 3.35, 2.0], font_size=8.0)

    d.h1("6. Reflection: what I would do differently next time")
    d.p("If I repeated the analysis I would first combine the retail file with a digital-sales source and with "
        "company-reported revenue so that 'market performance' is not measured only by boxed units, and I would add "
        "years after 2016 instead of ending at a partial snapshot. I would also collect a small primary sample — for "
        "example, review counts and prices from storefronts at a fixed date — to compare against the secondary "
        "estimates and to check how stable user scores are when weighted by User_Count. For reporting, I would keep "
        "the same discipline introduced here: state the population each statistic describes, show missingness "
        "alongside every score average, and separate description ('what the records show') from inference ('what the "
        "market is') in every sentence. Finally, because the dataset contains no personal data, the privacy risk is "
        "low; the real ethical duty is honesty about coverage and estimates — and that is what this audit documents.")

    d.h1("7. Supporting evidence files")
    d.table(["File", "What it proves"], [
        ["`evidence_missingness_by_era.csv`", "Critic/user score missingness by release era (95.1% missing for 1980–1999 vs 30.0% for 2000–2005)."],
        ["`evidence_missingness_by_family.csv`", "Missing year/critic/user counts and percentages for each of the 7 platform families."],
        ["`evidence_missingness_by_genre.csv`", "Critic-score missingness for all 12 genres, sorted worst to best covered."],
        ["`evidence_scored_vs_unscored.csv`", "Games, share of games, total sales, share of sales, mean and median sales for scored vs unscored titles."],
        ["`evidence_headline_claims.csv`", "Each ethical claim mapped to its evidence file, key figure and where it is cited."],
        ["Part 2 workbook & `01_Cleaning_Log.csv`", "Traceable cleaning decisions (sentinels, duplicates, flags)."],
        ["Part 3 `query_outputs/q06_…`, `q08_…`, `q10_…`", "SQL evidence for score gaps, acclaimed low sellers and missingness by family."],
    ], widths=[2.2, 4.5], font_size=8.2)
    save(d, out_dir / "01_Data_Ethics_Bias_Audit.md", footer)


def main():
    part1()
    part2()
    part3()
    part4()
    part5()
    print("all documents generated.")


if __name__ == "__main__":
    main()

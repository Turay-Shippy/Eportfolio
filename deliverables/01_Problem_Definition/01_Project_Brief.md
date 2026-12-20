# Project Brief: Global Video Game Sales and Reception, 1980–2016

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*


## 1. Purpose of the project

This project asks how the global video game market performed between 1980 and 2016, which platforms and genres drove that performance, how critical and user reception relate to commercial success, and how trustworthy the answers are given that roughly half of the catalogue has no review score. The unit of analysis is one game release (title × platform × year). The dataset holds **16,719 raw records × 16 columns**; after cleaning, **16,717 releases × 27 columns** remain, covering 31 platforms in 7 platform families, 12 genres and 581 publisher categories.

All language below (Python, SQL, Excel) is standard-library SQL and Excel 365 worksheet functions; the whole pipeline can be rebuilt with one command (`python scripts/run_all.py`).


## 2. Data source, collection method and licensing

| Aspect | Detail |
| --- | --- |
| Dataset | Video Game Sales with Ratings (file: `Video_Games_Sales_as_at_22_Dec_2016.csv`, 16,719 rows × 16 columns, UTF-8 CSV) |
| Publisher / origin | Kaggle dataset by rush4ratio: https://www.kaggle.com/datasets/rush4ratio/video-game-sales-with-ratings |
| Underlying sources | Sales figures are VGChartz retail estimates; critic and user scores come from Metacritic as scraped before 22 December 2016 (the snapshot date in the file name). |
| Collection method | Secondary, cross-sectional data. VGChartz compiles retail sell-through estimates for boxed console, handheld and PC titles; Metacritic aggregates professional critic reviews (0–100) and registered user ratings (0–10). The file is a snapshot, not a live feed, and was not collected by the student. |
| Local storage | Immutable copy at `data/raw/Video_Games_Sales_as_at_22_Dec_2016.csv`; the only file edited in the pipeline is a derived copy (`data/clean/video_games_clean.csv`). |
| Licence / reuse | Reuse is governed by the Kaggle dataset listing and the terms of the upstream sites (VGChartz, Metacritic). The data are used here for educational, non-commercial coursework with attribution to rush4ratio, VGChartz and Metacritic; no ownership of the underlying data is claimed. |
| Known boundaries | Retail physical sales only (digital downloads, mobile, free-to-play and most indie self-publishing are absent), units sold rather than revenue, snapshot cut-off 22 Dec 2016. |


## 3. Decision questions (4 measurable questions)

Each question is answerable from the data with an explicit metric, an explicit field list and a concrete deliverable. Together they cover description, trend, relationship and data quality.

| # | Measurable question | Metric(s) used | Fields used | Answered in |
| --- | --- | --- | --- | --- |
| Q1 | Which genres and platform families generate the most global sales, and how does the regional mix differ between them? | SUM(Global_Sales), % share of total, regional sales and regional share %, games count, average sales per game | Genre, Platform, Platform_Family, NA/EU/JP/Other/Global_Sales | SQL Q2, Q3, Q5, Q9; Part 2 charts; dashboard (genre bars, regional donut, family stacked bars) |
| Q2 | How have annual release volume and global sales changed from 1980 to 2016, and in which year did sales peak? | Annual SUM(Global_Sales), count of releases, year-over-year change in M units, peak year | Year_of_Release, Global_Sales, Year_Flag | SQL Q7; Part 2 line chart; dashboard year trend |
| Q3 | Do critic scores and user scores agree, and how strongly is each score related to sales volume? | Mean critic and user score, Critic_User_Gap (critic/10 − user), Pearson correlation r (raw and log sales), scored vs unscored averages | Critic_Score, Critic_Count, User_Score, User_Count, Global_Sales, Sales_Tier | SQL Q6, Q8; dashboard scatter; descriptive statistics; Part 5 evidence |
| Q4 | How concentrated is market power among publishers, and how does missing review coverage affect conclusions drawn from scores? | Top-10 publisher share %, Nintendo share %, missing critic % by era / family / genre, scored vs unscored mean and median sales | Publisher, Critic_Score, User_Score, Platform_Family, Genre, Year_of_Release | SQL Q4, Q10; coverage-bias evidence; dashboard publisher panel |


## 4. Variable types and key design

| Role | Variables | Why |
| --- | --- | --- |
| Identifier | Game_ID (added); Name is a label, not a key | Name + Platform + Year is not unique (see §6), so a surrogate primary key is created. |
| Categorical – nominal | Platform, Platform_Family, Genre, Publisher, Developer, Rating | Unordered labels; grouped with GROUP BY / lookups. |
| Ordinal | Sales_Tier (Niche < Modest < Major < Blockbuster), Review_Status (Negative < Mixed < Positive, plus Unscored), Rating (ESRB age bands) | Ordered categories created from business rules. |
| Discrete numeric | Year_of_Release, Critic_Score (0–100), Critic_Count, User_Score (0–10, 1 dp), User_Count | Counts and bounded scales; scores are not continuous measurements. |
| Continuous numeric | NA_Sales, EU_Sales, JP_Sales, Other_Sales, Global_Sales (millions of units) | Strongly right-skewed money-like quantities. |
| Derived / temporal | Release_Date (DATE(year,12,31)), Years_Since_Release (DATEDIF vs 15 Dec 2026), JP_Share_Pct, Critic_User_Gap, Review_Status, Sales_Tier | Added in Part 2 with IF, XLOOKUP, DATE/TODAY, DATEDIF and TEXT. |
| Quality flags | Sales_Check, Duplicate_Flag, Year_Flag | Audit columns so questionable rows stay visible instead of silently dropped. |

> **Primary key:** `Game_ID` (text, G00001–G16717) — a surrogate key added in Part 2. **Foreign keys (Part 3):** `games.platform_id → platforms.platform_id`, `games.genre_id → genres.genre_id`, `games.publisher_id → publishers.publisher_id`, and the 1:1 child keys `sales.game_id → games.game_id`, `reviews.game_id → games.game_id`.


## 5. Initial data-quality observations (before cleaning)

- **Shape and range:** 16,719 rows × 16 columns; years run from 1980 to 2020, but four records are dated after the 22 Dec 2016 snapshot (3 × 2017, 1 × 2020) and 269 records have no year at all.
- **Review coverage is the dominant gap:** Critic_Score and Critic_Count are blank in 8,580 rows (51.3%); User_Score and User_Count in 9,127 rows (54.6%). Scores must never be read as zero.
- **Missing categories:** Developer blank in 6,621 rows (39.6%), Rating blank in 6,767 rows (40.5%), Publisher recorded as 'N/A' in 54 rows.
- **Hidden sentinel tokens:** the text `N/A` appears in Year_of_Release (269 rows) and `tbd` appears in User_Score (2,425 rows) — both are disguised missing values inside numeric columns.
- **Whitespace:** 31 cells across 31 rows carry leading or trailing spaces (e.g. `' Fire Emblem Fates'`, `'Square Enix '`), which would break joins and lookups.
- **Unusable rows:** 2 rows have both Name and Genre blank (Platform GEN, 1993, Acclaim Entertainment, Global_Sales 2.39 and 0.03). They cannot be attributed to a title and are removed.
- **Duplicates:** 0 exact duplicate rows. One suspicious pair exists — Madden NFL 13 (PS3, 2012) appears twice with Global_Sales 2.56M and 0.01M; the two records are kept but flagged for review because sales differ.
- **Internal consistency:** 8 rows have NA + EU + JP + Other differing from Global_Sales by 0.02M (source rounding); they are flagged `Check: sum differs` and the published Global_Sales is retained.
- **Text casing:** 34 game names show inconsistent capitalisation (e.g. leading lowercase words); kept as published to preserve title identity.


## 6. PII and ethics check

> **Result: the dataset contains no personally identifiable information (PII).** None of the 16 fields identifies a person: every column is a product attribute (title, platform, genre, publisher, developer, age rating), an aggregate sales estimate, or an aggregate review score/count. Developer and Publisher are organisations, not individuals; critic and user scores are aggregated numbers with no reviewer names, account IDs, e-mails, IP addresses, device IDs or locations. No anonymisation or pseudonymisation is therefore required, and no record can be linked back to a single person.

Two secondary ethical points are still recorded and carried into Part 5: (1) sales are third-party estimates rather than audited figures, and (2) user scores come from self-selected raters with a small median count (24 ratings per game), so they represent a motivated minority rather than all players.


## 7. Scope, schema direction and deliverables

**In scope:** descriptive and exploratory analysis of retail unit sales and review scores for 16,717 released titles, 1980–2016, ending in a reproducible cleaning workbook (Part 2), a normalised relational database with ten analytical queries (Part 3), an interactive dashboard and executive summary (Part 4) and an ethics audit (Part 5). **Out of scope:** revenue or pricing analysis (prices are absent), digital distribution, mobile and free-to-play markets, and causal modelling.

The schema uses a **3NF star-like design**: three dimension tables (`platforms` with the added `platform_family` attribute, `genres`, `publishers`), one entity table (`games`), and two 1:1 fact tables (`sales`, `reviews`) keyed by `game_id`. Foreign keys are enforced in SQLite (`PRAGMA foreign_keys = ON`) and validated with `PRAGMA foreign_key_check` (0 violations). The diagram below is the design produced in this part and implemented in Part 3; a high-resolution copy is in `04_Schema_Diagram.png`.

![Figure 1. Relational schema for video_games.db (implemented and validated in Part 3).](04_Schema_Diagram.png)
*Figure 1. Relational schema for video_games.db (implemented and validated in Part 3).*


---


## 8. Part 1 deliverables

| File | What it contains |
| --- | --- |
| `01_Project_Brief.md` / `.docx` | This brief: purpose, source and licensing, 4 measurable questions, variable types and keys, initial quality observations, PII check. |
| `02_Data_Dictionary.csv` | Machine-readable dictionary of all 27 clean columns plus their quality notes (Excel-friendly). |
| `03_Data_Dictionary.md` / `.docx` | Readable dictionary: raw variables, added/calculated columns, quality flags, types, missingness, examples. |
| `04_Schema_Diagram.svg` / `.png` | Entity-relationship diagram of the six tables, PK/FK badges, relationship cardinalities and normalisation notes. |

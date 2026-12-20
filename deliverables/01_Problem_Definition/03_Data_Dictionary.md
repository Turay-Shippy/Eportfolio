# Data Dictionary: Video Game Sales with Ratings (cleaned, 16,717 releases)

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*

This dictionary documents every column in the analysis file `data/clean/video_games_clean.csv` (**16,717 rows × 27 columns**). It starts from the 16 source columns in the raw Kaggle file (`16,719` rows) and adds the surrogate key, lookup attribute, calculated columns and audit flags created in Part 2. Missing counts refer to the cleaned dataset unless stated otherwise.

> **Conventions.** Categorical – nominal = unordered labels; ordinal = ordered bands; discrete = counts or bounded integer scales; continuous = real-valued quantities; derived = created by formula in Part 2. Missing score values are blank (NULL) and excluded from averages — they are never recoded as 0.


## 1. Source variables from the raw file (16)

| Column | Description | Type | Data type | Missing (n / %) | Example | Cleaning / formula notes |
| --- | --- | --- | --- | --- | --- | --- |
| Name | Game title as published (label, not a unique key). | Categorical (label) · Raw | Text | 0 (0.0%) | Wii Sports | Whitespace stripped on 31 cells; 34 titles keep unusual casing. 2 raw rows with blank Name were removed. |
| Platform | Console, handheld or computer platform code. | Categorical – nominal · Raw | Text | 0 (0.0%) | PS2 | Part 2 adds Platform_Family via XLOOKUP. Groups: PS, PS2 … XOne, NES, GB, PC, 2600, etc. |
| Year_of_Release | Calendar year the title was released. | Discrete numeric · Raw | Integer | 269 (1.6%) | 2006 | Raw text 'N/A' (269 rows) converted to blank/NULL. 4 rows dated 2017/2020 flagged 'After 2016 cutoff'. |
| Genre | Game genre as classified by the source. | Categorical – nominal · Raw | Text | 0 (0.0%) | Sports | Action, Sports, Shooter, Role-Playing, Platform, Misc, Racing, Fighting, Simulation, Puzzle, Adventure, Strategy. |
| Publisher | Publishing company. | Categorical – nominal · Raw | Text | 54 (0.3%) | Nintendo | Raw 'N/A' (54 rows) replaced by explicit label 'Unknown Publisher'. Whitespace trimmed. |
| Developer | Development studio. | Categorical – nominal · Raw | Text | 6,621 (39.6%) | Nintendo EAD | Blank replaced by explicit label 'Unknown Developer'. |
| Rating | ESRB age-rating code. | Categorical – ordinal · Raw | Text | 6,767 (40.5%) | E | Blank replaced by explicit label 'Unrated'. |
| NA_Sales | Retail unit sales in North America. | Continuous numeric · Raw | Real (2 dp) | 0 (0.0%) | 41.36 | Max 41.36M (Wii Sports). Very right-skewed (skew 18.8). |
| EU_Sales | Retail unit sales in Europe. | Continuous numeric · Raw | Real (2 dp) | 0 (0.0%) | 28.96 | Max 28.96M (Wii Sports). Median 0.02M. |
| JP_Sales | Retail unit sales in Japan. | Continuous numeric · Raw | Real (2 dp) | 0 (0.0%) | 10.22 | Max 10.22M (Pokemon Red/Blue). Used for JP_Share_Pct. |
| Other_Sales | Retail unit sales in all remaining regions. | Continuous numeric · Raw | Real (2 dp) | 0 (0.0%) | 10.57 | Combines Latin America, Asia-Pacific excl. Japan, Africa, Middle East; most skewed column (skew 24.6). |
| Global_Sales | Worldwide retail unit sales (target measure). | Continuous numeric · Raw | Real (2 dp) | 0 (0.0%) | 82.53 | Max 82.53M (Wii Sports). 8 rows differ from the regional sum by 0.02M → flagged in Sales_Check. |
| Critic_Score | Metacritic critic score (0–100 scale). | Discrete numeric (bounded) · Raw | Integer | 8,580 (51.3%) | 76 | Blank = genuinely unscored, never zero. Scored share 48.7% of games (62.9% of sales). |
| Critic_Count | Number of critic reviews aggregated. | Discrete numeric · Raw | Integer | 8,580 (51.3%) | 73 | Same missingness pattern as Critic_Score. |
| User_Score | Metacritic registered-user score (0–10 scale). | Discrete numeric (bounded) · Raw | Real (1 dp) | 9,127 (54.6%) | 8.0 | Raw sentinel 'tbd' (2,425 rows) converted to blank, NOT zero. One valid 0.0 score retained. |
| User_Count | Number of user ratings aggregated. | Discrete numeric · Raw | Integer | 9,127 (54.6%) | 322 | Small median count signals self-selected samples (ethics point in Part 5). |


## 2. Keys, lookup and calculated columns added in Part 2 (9)

| Column | Description | Type | Data type | Missing (n / %) | Example | Cleaning / formula notes |
| --- | --- | --- | --- | --- | --- | --- |
| Game_ID | Surrogate primary key, one per cleaned release. | Identifier (PK) · Added (Part 2) | Text | 0 (0.0%) | G00002 | Assigned after cleaning; joins every Part 3 table. Replaces the non-unique natural key. |
| Platform_Family | Manufacturer family of the platform. | Categorical – nominal · Lookup (Part 2) | Text | 0 (0.0%) | Nintendo | Excel XLOOKUP over Lookups!A2:B32: Sony PlayStation, Nintendo, Microsoft Xbox, Sega, PC, Atari, Other / Retro. |
| Release_Date | Placeholder release date (31 December of release year) used for age calculations. | Temporal (derived) · Calculated (Part 2) | Date | 269 (1.6%) | 2006-12-31 | Formula: =IF(ISNUMBER($E2),DATE($E2,12,31),"") — the source gives only the year, so day precision is not claimed. |
| Sales_Tier | Commercial band derived from Global_Sales. | Ordinal (derived) · Calculated (Part 2) | Text | 0 (0.0%) | Blockbuster | Counts: Blockbuster 62, Major 2,013, Modest 8,751, Niche 5,891. Nested IF on column O. |
| Critic_User_Gap | Critic score rescaled to 10 points minus user score; positive = critics more positive. | Continuous (derived) · Calculated (Part 2) | Real (2 dp) | 9,700 (58.0%) | 1.30 | =IF(OR($P2="",$R2=""),"",ROUND($P2/10-$R2,2)). Valid for 7,017 games; mean −0.16. |
| JP_Share_Pct | Japan share of a title's global sales, stored as text (TEXT function). | Continuous (derived) · Calculated (Part 2) | Text % | 0 (0.0%) | 21.8% | =IF($O2=0,"",TEXT($M2/$O2,"0.0%")). Blank/zero guard prevents #DIV/0!. |
| Years_Since_Release | Age of the release in whole years at 15 Dec 2026 (DATEDIF). | Discrete numeric (derived) · Calculated (Part 2) | Integer | 269 (1.6%) | 20 | =IF($F2="","",DATEDIF($F2,TODAY(),"Y")). Recalculates each day Excel opens the file. |
| Review_Status | Reception band derived from Critic_Score. | Ordinal (derived) · Calculated (Part 2) | Text | 0 (0.0%) | Generally Positive | Counts: Unscored 8,580, Generally Positive 3,175, Mixed 4,160, Generally Negative 802. |
| Sales_Check | Cross-field audit of Global_Sales vs NA+EU+JP+Other. | Quality flag · Calculated (Part 2) | Text | 0 (0.0%) | OK | 8 rows differ by 0.02M (source rounding); value kept and flagged instead of overwritten. |


## 3. Quality and audit flags (3)

| Column | Description | Type | Data type | Missing (n / %) | Example | Cleaning / formula notes |
| --- | --- | --- | --- | --- | --- | --- |
| Duplicate_Flag | Audit flag for repeated title/platform/year. | Quality flag · Added (Part 2) | Text | 0 (0.0%) | OK | 2 rows flagged: Madden NFL 13 (PS3, 2012), sales 2.56M and 0.01M — both retained. |
| Year_Flag | Audit flag for release-year usability. | Quality flag · Added (Part 2) | Text | 0 (0.0%) | OK | Counts: OK 16,444, Year unknown 269, After 2016 cutoff 4 (3 × 2017, 1 × 2020). |


## 4. Missingness at a glance

| Column | Missing rows | % of 16,717 | How it is handled |
| --- | --- | --- | --- |
| Critic_Score / Critic_Count | 8,580 | 51.3% | Blank / NULL; Review_Status = 'Unscored'; excluded from score averages and SQL AVG. |
| User_Score / User_Count | 9,127 | 54.6% | Blank / NULL (includes 2,425 raw 'tbd' tokens); never recoded as 0. |
| Year_of_Release | 269 | 1.6% | Blank / NULL (raw 'N/A'); Year_Flag = 'Year unknown'; excluded from year trend. |
| After 2016 cutoff | 4 | 0.02% | Retained; Year_Flag = 'After 2016 cutoff'; excluded from year trend. |
| Rating | 6,767 | 40.5% | Explicit label 'Unrated'. |
| Developer | 6,621 | 39.6% | Explicit label 'Unknown Developer'. |
| Publisher | 54 | 0.3% | Explicit label 'Unknown Publisher'. |


## 5. Keys and relationships

- **Primary key:** `Game_ID` (text, G00001–G16717). **Why:** the natural key Name + Platform + Year_of_Release is not unique — Madden NFL 13 (PS3, 2012) occurs twice — and 269 rows have no year at all.
- **In the SQLite schema (Part 3):** `platforms(platform_id)` 1:N `games.platform_id`; `genres(genre_id)` 1:N `games.genre_id`; `publishers(publisher_id)` 1:N `games.publisher_id`; `games(game_id)` 1:1 `sales(game_id)`; `games(game_id)` 1:1 `reviews(game_id)`.
- **Referential integrity:** enforced with `PRAGMA foreign_keys = ON`; `PRAGMA foreign_key_check` returned 0 violations, and every one of the 16,717 games has exactly one sales row and one reviews row.

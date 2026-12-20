# Data Cleaning and Exploratory Analysis Report

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*

This report documents how the raw Kaggle file (16,719 rows × 16 columns) was audited and cleaned into the analysis file (16,717 rows × 27 columns), the dynamic Excel columns that were added, and the descriptive and exploratory analysis that followed. Every step is reproducible: `python scripts/clean_data.py` rebuilds the CSV, the Excel workbook and the cleaning log from the untouched raw file.


## 1. Workbook structure

**`Video_Games_Sales_Cleaned_Workbook.xlsx`** contains eleven sheets:

| Sheet | Contents | Why it matters |
| --- | --- | --- |
| README | Colour legend, sheet guide and how the formulas work. | Orientation for anyone opening the file. |
| Raw Data | Exact copy of the 16,719 × 16 source records, untouched. | Audit trail back to the original. |
| Cleaned Data | 16,717 rows × 27 columns with filters, frozen header and colour-coded calculated/formula columns. | The analysis-ready table that Parts 3–5 read from. |
| Cleaning Log | 13 logged steps: issue, column(s), rows affected, action taken. | Reproducible cleaning evidence (also exported as `01_Cleaning_Log.csv`). |
| Removed Rows | The 2 blank-name records with the reason for removal. | Shows nothing was deleted silently. |
| Calculated Columns | Eight dynamic formula columns with row-2 formula, plain-English rule and purpose. | Demonstrates IF, XLOOKUP, DATEDIF and TEXT in action. |
| Lookups | 31 platform codes → 7 platform families (XLOOKUP table A2:B32). | Drives Platform_Family without hard-coding. |
| Descriptive Stats | Live COUNT / AVERAGE / MEDIAN / STDEV.S / QUARTILE.INC / SKEW formulas for sales, scores and counts. | Live formulas plus cached values. |
| Outliers | Live IQR fence, outlier count, outlier share of sales (QUARTILE.INC, COUNTIF, SUMIF). | Quantifies right skew and justifies keeping outliers. |
| Chart Data | Genre totals and yearly totals aggregated from Cleaned Data. | Feeds the native Excel charts. |
| Charts | Native Excel horizontal bar chart (sales by genre) and line chart (sales by year). | Two editable exploratory charts. |

> **Formula note.** The workbook is written with xlsxwriter, which stores each formula together with its computed cached value, so values display immediately in any viewer. Opening in Excel 365 recalculates everything live (XLOOKUP and DATEDIF need Excel 2021/365; `Years_Since_Release` uses TODAY() and updates daily).


## 2. Cleaning steps (reproducible log)

The full log is `01_Cleaning_Log.csv` and the Cleaning Log sheet. Summary of the 13 steps:

| Step | Issue found in raw data | Action taken | Rows / cells affected |
| --- | --- | --- | --- |
| 1 | Load source file | Read UTF-8 CSV as baseline; raw copy preserved in Raw Data sheet. | 16,719 rows × 16 cols |
| 2 | Leading/trailing spaces | Trim all text fields (e.g. ' Fire Emblem Fates' → 'Fire Emblem Fates'). | 31 cells in 31 rows |
| 3 | Blank Name AND blank Genre | Remove 2 unusable rows (GEN, 1993, Acclaim; Global_Sales 2.39 and 0.03); copy to Removed Rows tab. | 2 rows → 16,717 |
| 4 | Text 'N/A' inside Year_of_Release | Convert sentinel to blank/NULL; Year_Flag = 'Year unknown'; kept and excluded from year analysis. | 269 rows |
| 5 | Text 'tbd' inside User_Score | Convert sentinel to blank/NULL (NOT zero); 7,590 numeric user scores remain. | 2,425 rows |
| 6 | Blank / 'N/A' categories | Replace with explicit labels: 'Unknown Publisher', 'Unknown Developer', 'Unrated'. | 54 / 6,621 / 6,767 rows |
| 7 | Enforce data types | Year → integer; sales → 2-dp number; counts → integer; scores numeric bounds checked (critic 13–98, user 0.0–9.7). | All rows |
| 8 | Duplicates | 0 exact duplicates. 1 potential pair kept and flagged: Madden NFL 13 (PS3, 2012), 2.56M vs 0.01M. | 2 rows flagged |
| 9 | Global_Sales vs sum of regions | Flag 8 rows differing by 0.02M as 'Check: sum differs'; published value retained. | 8 rows flagged |
| 10 | Range validation | 0 negative sales; one valid User_Score of 0.0 retained as an extreme rating. | 0 invalid values |
| 11 | Release years after snapshot | Flag 4 rows dated 2017 (×3) and 2020 (×1) as 'After 2016 cutoff'; kept, excluded from year trend. | 4 rows flagged |
| 12 | Add calculated columns | Eight dynamic formula columns (D, F, T, U, V, W, X, Y) using XLOOKUP, IF, DATE, ROUND, TEXT, DATEDIF, ABS, SUM. | 8 columns |
| 13 | Add surrogate key and audit flags | Game_ID G00001–G16717; Duplicate_Flag and Year_Flag. Final shape 16,717 × 27. | All rows |


## 3. Key cleaning decisions and why

- **Scores stay missing instead of being dropped or zero-filled.** 8,580 games (51.3%) have no critic score and 9,127 (54.6%) have no user score. Deleting them would discard more than half the catalogue; filling them with 0 would be false. They remain blank and are excluded pairwise from averages (AVERAGE ignores blanks), with Review_Status = 'Unscored' making the gap explicit.
- **Sentinel tokens become true missing values.** `tbd` in a 0–10 score column and `N/A` in a year column would otherwise distort text comparisons and prevent numeric typing.
- **Unknown categories get names, not blanks.** 'Unknown Publisher', 'Unknown Developer' and 'Unrated' keep every row joinable while making missingness countable.
- **The Madden NFL 13 pair is retained.** Both rows are valid title/platform/year records with different sales (2.56M and 0.01M, possibly separate editions or regions); removing one would require an unverifiable guess, so both stay with Duplicate_Flag set.
- **Regional sums are not overwritten.** 8 rows where the four regions differ from Global_Sales by 0.02M are flagged, not edited — the rounding originates at the source and Global_Sales is the published headline figure used throughout.
- **Post-snapshot years are flagged, not deleted.** They are valid records (e.g. Imagine: Makeup Artist, DS, 2020) but lie outside the 1980–2016 window, so every year-based calculation filters on Year_Flag = 'OK'.
- **A surrogate key is added after cleaning.** Game_ID gives SQL a single-column key (see Part 1 §6–7).


## 4. Dynamic calculated columns

Row-2 formulas below are written in the Cleaned Data sheet (header row 1, data rows 2–16,718). Column letters refer to the Cleaned Data layout: K–N regional sales, O Global_Sales, P Critic_Score, R User_Score, M JP_Sales, E Year_of_Release, C Platform.

| Column (cell) | Formula as entered in row 2 | Function(s) | Rule / purpose |
| --- | --- | --- | --- |
| D Platform_Family | =XLOOKUP($C2,Lookups!$A$2:$A$32,Lookups!$B$2:$B$32,"Other / Retro") | XLOOKUP | Maps 31 platform codes to 7 families so dashboards and SQL can group by manufacturer. |
| F Release_Date | =IF(ISNUMBER($E2),DATE($E2,12,31),"") | IF, DATE | Year-end placeholder date for age maths; blank when the year is unknown. |
| T Sales_Tier | =IF($O2="","Unknown",IF($O2>=10,"Blockbuster",IF($O2>=1,"Major",IF($O2>=0.1,"Modest","Niche")))) | Nested IF | Business band: Blockbuster 62, Major 2,013, Modest 8,751, Niche 5,891 games. |
| U Critic_User_Gap | =IF(OR($P2="",$R2=""),"",ROUND($P2/10-$R2,2)) | IF, OR, ROUND | Critic score on the same 10-point scale minus user score; positive = critics rate higher. 7,017 valid games. |
| V JP_Share_Pct | =IF($O2=0,"",TEXT($M2/$O2,"0.0%")) | IF, TEXT | Japan share of global sales stored as formatted text; zero-guard prevents #DIV/0!. |
| W Years_Since_Release | =IF($F2="","",DATEDIF($F2,TODAY(),"Y")) | IF, DATEDIF, TODAY | Complete years since release as at the day the file opens (5–45 at 15 Dec 2026). |
| X Review_Status | =IF($P2="","Unscored",IF($P2>=75,"Generally Positive",IF($P2>=50,"Mixed","Generally Negative"))) | Nested IF | Reception band that keeps unscored games visible: Unscored 8,580, Positive 3,175, Mixed 4,160, Negative 802. |
| Y Sales_Check | =IF(ABS($O2-SUM($K2:$N2))>=0.02,"Check: sum differs","OK") | IF, ABS, SUM | Flags the 8 rows where regional components differ from Global_Sales by 0.02M. |


## 5. Descriptive statistics

The table below is reproduced by live formulas on the Descriptive Stats sheet. Missing scores are excluded pairwise (COUNT counts numeric cells only), so n differs by column.

| Statistic | Global_Sales (M) | Critic_Score (0–100) | User_Score (0–10) | User_Count | Years_Since_Release |
| --- | --- | --- | --- | --- | --- |
| n (non-missing) | 16,717 | 8,137 | 7,590 | 7,590 | 16,448 |
| Missing | 0 | 8,580 | 9,127 | 9,127 | 269 |
| Mean | 0.533 | 68.97 | 7.125 | 162.23 | 18.511 |
| Median | 0.17 | 71 | 7.50 | 24 | 18.00 |
| Std deviation | 1.548 | 13.94 | 1.500 | 561.28 | 5.877 |
| Minimum | 0.01 | 13 | 0.00 | 4 | 5.00 |
| Q1 (25th pct) | 0.06 | 60 | 6.40 | 10 | 15.00 |
| Q3 (75th pct) | 0.47 | 79 | 8.20 | 81 | 22.00 |
| Maximum | 82.53 | 98 | 9.70 | 10,665 | 45.00 |
| IQR (Q3 − Q1) | 0.41 | 19 | 1.80 | 71 | 7.00 |
| Skewness | 17.379 | -0.61 | -1.255 | 9.03 | 0.973 |

**Reading the table.** Global_Sales is extremely right-skewed: mean 0.533M is more than three times the median 0.17M and skewness is 17.38, so the median and IQR are the honest summaries of a typical release. Critic_Score (mean 68.97, median 71) and User_Score (mean 7.13, median 7.50) are mildly left-skewed. User_Count is heavily skewed (mean 162 vs median 24), confirming that a small number of very popular titles attract most ratings.


## 6. Outlier analysis (IQR method)

Outliers were examined on Global_Sales in the Outliers sheet using live formulas against the full 16,717-row range.

| Measure | Value | Interpretation |
| --- | --- | --- |
| Q1 / Q3 | 0.06M / 0.47M | Half of all releases sell between 60,000 and 470,000 units. |
| IQR | 0.41M | Q3 − Q1. |
| Lower fence (Q1 − 1.5×IQR) | -0.555M | Negative and sales cannot be negative → no low outliers. |
| Upper fence (Q3 + 1.5×IQR) | 1.085M | Titles above 1.085M units are statistically unusual. |
| Outlier titles | 1,891 (11.3% of games) | 1,891 releases exceed the upper fence. |
| Share of global sales held by outliers | 61.9% | A minority of titles drives most unit sales. |
| Largest non-outlier | 1.08M | Everything above this is an outlier. |
| Largest seller | 82.53M (Wii Sports, Wii, 2006) | Bundled with the Wii console in most markets — units ≠ separate purchases. |

> **Decision: outliers are kept, not deleted and not winsorised.** They are genuine best-sellers, not data entry errors (range checks and type checks show no invalid values), and deleting them would erase the very hits the business questions ask about. Instead, medians and IQR are reported alongside means, the scatter plot in Part 4 uses a log sales axis, and shares (%) are quoted for concentration claims.


## 7. Exploratory charts

![Figure 2. Total global retail sales by genre, 1980–2016 (16,717 cleaned releases). Source: cleaned dataset.](charts/sales_by_genre.png)
*Figure 2. Total global retail sales by genre, 1980–2016 (16,717 cleaned releases). Source: cleaned dataset.*

- **Action leads on volume:** 1,745.3M units (19.6% of 8,917.88M) from 3,370 releases, followed by Sports 1,332.0M (14.9%) and Shooter 1,052.9M (11.8%). Together the top three genres account for 46.3% of sales.
- **Volume ≠ average:** Platform sells 828.1M from only 888 releases — the highest average among large genres (0.93M per game) — while Adventure earns 237.7M from 1,303 releases (0.18M each) and Strategy only 174.5M (2.0%).
- **Genre definitions matter:** 'Misc' (9.0% of sales) is a catch-all, and 75.2% of Adventure titles have no critic score, so critic-based genre rankings are less reliable than sales-based ones (see Part 5).

![Figure 3. Global retail sales by release year, 1980–2016 (unknown years and 4 post-cutoff records excluded).](charts/sales_by_year.png)
*Figure 3. Global retail sales by release year, 1980–2016 (unknown years and 4 post-cutoff records excluded).*

- **Growth to a 2008 peak:** annual sales rose from 11.4M (1980) to a peak of **671.8M in 2008**, a year with 1,427 releases; 2009 was almost level at 658.9M (1,426 releases).
- **Decline after 2010:** 590.6M (2010) → 507.8M (2011) → 355.8M (2012), a fall of 152.0M in one year. Sales recovered slightly in 2013 (361.2M) and eased again to 268.0M (2015).
- **2016 is a partial year:** the snapshot is dated 22 December 2016 and shows 130.1M from 502 releases — the steep drop partly reflects a snapshot boundary and the industry's move to digital storefronts that VGChartz retail estimates do not capture. It is not evidence of the market disappearing.


## 8. Limitations and how they were handled

- **Missing review scores are structural, not random** (coverage rises from 4.9% of 1980–1999 games to 70.0% of 2000–2005 games, then falls to 45.1% of 2011–2016 games). Every score statistic reports its n, and Part 5 quantifies the bias.
- **Sales are third-party retail estimates** in millions of units; revenue, digital sales, mobile and most indie titles are absent.
- **TODAY() is volatile:** Years_Since_Release reflects the current date; the report quotes ages as at 15 December 2026.
- **Regional rounding:** the four regional columns sum to 8,913.64M against a Global_Sales total of 8,917.88M because source values are rounded to 2 dp; the gap (4.24M, 0.05%) is disclosed rather than hidden.
- **No imputation was performed** for scores or years; each derived column has an explicit blank-handling branch so excluded rows never silently become zeros.

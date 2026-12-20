# Critical Reflection: Sampling Bias, Missing Populations and Risks of Misinterpretation

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*


## 1. Critical reflection (one paragraph)

> A critical reading of this project shows that the dataset is not a neutral mirror of the video game industry. It is a secondary snapshot compiled from VGChartz retail estimates and Metacritic review records up to 22 December 2016, so it captures boxed console, handheld and PC releases that reached physical storefronts and omits the fastest-growing parts of the market — digital downloads, mobile games, free-to-play titles and most independently published releases — while the 'Other' regions account for only 8.9% of recorded sales and 40.5% of titles carry no age rating. Coverage of review scores is itself a sampling problem: 51.3% of games have no critic score and 54.6% no user score, missingness rises to 95.1% for 1980–1999 titles, and scored games are larger sellers on average (0.689M vs 0.386M), so any 'average' reception figure describes a better-selling, mostly modern subset rather than the full catalogue; user scores add a second layer of self-selection bias because they come from a small number of motivated raters (median 24 per game). The collection process is also limited: sales are third-party estimates rather than audited sell-through, they measure units rather than revenue, and bundled titles such as Wii Sports inflate unit totals without reflecting separate purchases. Consequently, the analysis must resist causal and totalising claims — the weak correlation between critic score and sales (r = 0.245) does not mean reviews are irrelevant, only that they explain little of the variation in a market shaped by platform, franchise and region, and the apparent decline after 2008 cannot be read as the industry shrinking when a partial 2016 snapshot and the shift to digital are built into the data's boundaries. Treating these gaps as findings rather than nuisances, reporting sample sizes beside every statistic, and refusing to treat missing scores as zeros were the most important ethical choices I made.

The sections below expand each point with evidence from Parts 2–4 and the exported `evidence_*.csv` files.


## 2. Sampling bias and missing populations


### 2.1 Who and what is in the sample — and who is not

- **Physical retail only.** VGChartz tracks boxed sales for console, handheld and PC platforms. Digital storefronts (Steam, PlayStation Store, Xbox Live, Nintendo eShop), mobile app stores, subscription services and free-to-play in-game spending are absent. Any title released mainly or only digitally is under-represented or missing completely — visible in SQL Q8, where 11 of the 15 critically acclaimed low sellers (92–96 critic) are PC titles selling 0.01–0.41M at retail.
- **Regional imbalance.** North America supplies 49.3% of units, Europe 27.2%, Japan 14.5%, and the residual 'Other' bucket only 8.9% — Latin America, Asia-Pacific outside Japan, Africa and the Middle East are collapsed into one undifferentiated column, so no conclusion about those markets is possible.
- **Catalogue imbalance over time.** The 1980–1999 era has 1,974 releases (11.8% of the data), 2000–2005 has 4,137, 2006–2010 has 6,311 and 2011–2016 has 4,022. Back-catalogue coverage is partial, which is a form of survivorship bias: famous older hits are listed, obscure older titles are not.
- **Snapshot boundary.** The file is dated 22 December 2016; 2016 therefore has only 502 releases and 130.1M units, and no year after 2016 exists (four stray 2017/2020 rows are flagged and excluded from trends).
- **Category gaps.** 40.5% of games have no ESRB rating ('Unrated'), 39.6% no developer, and 0.3% no publisher; the 'Other / Retro' platform family has only 24 games. Sub-group comparisons for these groups are weak or impossible.


### 2.2 Missingness in review scores is systematic

Score missingness is the clearest sampling problem in the dataset. It is not a random 50% sample: coverage changes dramatically by era and by platform family.

| Era | Games | Missing critic | Missing critic % | Missing user | Missing user % |
| --- | --- | --- | --- | --- | --- |
| 1980-1999 | 1,974 | 1,878 | 95.1% | 1,882 | 95.3% |
| 2000-2005 | 4,137 | 1,240 | 30.0% | 1,721 | 41.6% |
| 2006-2010 | 6,311 | 3,133 | 49.6% | 3,388 | 53.7% |
| 2011-2016 | 4,022 | 2,210 | 54.9% | 1,990 | 49.5% |

Older titles are almost never scored (95.1% of 1980–1999 releases lack a critic score) while 2000–2005 is the best-covered era (30.0% missing). Using an era-wide average critic score would therefore compare a tiny, unrepresentative handful of 1980s titles with a broad modern sample.

| Platform family | Games | Missing year | Missing critic | Missing critic % | Missing user % |
| --- | --- | --- | --- | --- | --- |
| Sony PlayStation | 6,723 | 83 | 3,571 | 53.1% | 53.9% |
| Nintendo | 6,271 | 101 | 3,825 | 61.0% | 68.6% |
| Microsoft Xbox | 2,333 | 51 | 523 | 22.4% | 25.7% |
| PC | 974 | 17 | 259 | 26.6% | 20.9% |
| Atari | 133 | 17 | 133 | 100.0% | 100.0% |
| Sega | 259 | 0 | 245 | 94.6% | 94.6% |
| Other / Retro | 24 | 0 | 24 | 100.0% | 100.0% |

By genre the range is narrower but still material: Adventure (75.2% missing critic), Misc (70.1%), Puzzle (61.4%) and Simulation (59.7%) are worst covered, while Shooter (28.6%), Racing (40.6%) and Action (43.9%) are best covered (full table in `evidence_missingness_by_genre.csv`). Genre-level 'average critic' therefore compares different sub-populations.


## 3. Limitations in how the data was collected

- **Estimates, not audited sales.** VGChartz figures are third-party estimates assembled from retail tracking and publisher statements; they are not point-of-sale totals. The dataset's own internal check already shows rounding noise: 8 rows where NA+EU+JP+Other differs from Global_Sales by 0.02M, and the four regions sum to 8,913.64M against a Global_Sales total of 8,917.88M (a 4.24M gap).
- **Units, not revenue.** Sales are millions of copies. Prices differ by platform, region, year and discounting, and bundles distort the count: Wii Sports (82.53M) and Wii Play (28.92M) were bundled with hardware in most markets, so 'best-selling game' reflects units shipped in bundles rather than separate consumer choice.
- **Editorial review coverage.** Critic scores exist only where Metacritic aggregated professional reviews; the number of reviews per scored game ranges from 3 to 113 with a median of 21, so a '70' can rest on three outlets or sixty. Older and niche titles were simply not reviewed.
- **Self-selected user ratings.** User scores come from people motivated enough to log in and rate; the median game has just 24 ratings (mean 162, max 10,665), so a handful of enthusiastic or angry raters can move the average. User_Score also contains an archaic 0.0 value that is a valid-looking extreme rather than missing data.
- **Unverifiable provenance and no student primary collection.** The file was scraped on an unknown date before 22 Dec 2016 and is used second-hand; I could not audit how 'tbd' or missing categories were originally produced, only standardise them.
- **Cross-sectional snapshot.** There is no time dimension beyond release year: no patch history, price cuts, or post-launch sales trajectory, which prevents causal statements about reviews and sales.


## 4. Risks of misinterpreting the findings

| Misinterpretation risk | Where it would appear | Evidence against / mitigation |
| --- | --- | --- |
| 'High critic scores cause high sales' (correlation → causation) | Scatter plot, Q6, Q8 | r = 0.245 (raw) / 0.395 (log scale) is weak; reverse causality and confounders (franchise, marketing, platform installed base) are plausible; 15 titles scoring 92–96 sold only 0.01–0.41M (Q8). |
| Treating missing scores as zero or dropping unscored games | Averages, genre/family rankings | 51.3% missing critic, 54.6% missing user; dropping them would delete 8,580 games. Scored games are bigger sellers (0.689M vs 0.386M mean; 0.24M vs 0.12M median) and scored games hold 62.9% of sales. Scores are left NULL and never recoded to 0. |
| 'The industry is shrinking after 2008' (market decline) | Year chart, Q7, dashboard | 2016 is a partial snapshot (502 releases, 130.1M) and digital/mobile sales are excluded; trend is reported as retail unit decline with both caveats in the caption and dashboard footer. |
| 'Average critic = 69' describes all games | Executive summary KPI | It describes the 8,137 scored games only, skewed towards larger, more recent releases; KPI card and SQL Q3 report n and missing % alongside the average. |
| Era / platform confounding (Simpson-style) | Genre or family average critic comparisons | Sega's 87.4 average critic rests on only 14 scored titles (94.6% missing); Atari and Other/Retro have none. Unscored and small-n groups are shown as '–' or 'n/a', not ranked. |
| 'Top 10 games = only 4% of sales, so concentration is low' | Q1, dashboard top-10 | Concentration is better shown by the IQR analysis: 11.3% of titles (1,891) hold 61.9% of sales, and the top 10 publishers hold 70.2% (Q4). Top-10 share out of 16,717 games is a misleading denominator. |
| Treating units as revenue or consumer demand | Top games, publisher rankings | Wii Sports and Wii Play were bundled; data carry no prices. Report units explicitly and flag bundles in limitations. |
| Generalising to the whole industry | Any 'market share' claim | Only retail boxed sales are covered; 'Other' regions are 8.9%; mobile and digital are absent. Findings are scoped to the recorded retail dataset. |


## 5. Mitigation actions taken in this project

| Risk | Action in the pipeline | Where to see it |
| --- | --- | --- |
| Missing scores mistaken for zero | Sentinels 'tbd' and 'N/A' converted to blank/NULL; Review_Status = 'Unscored'; SQL AVG ignores NULLs; dashboard footer states it. | Cleaning Log steps 4–5; Cleaned Data col X; SQL Q6; dashboard |
| Hidden category gaps | Explicit labels 'Unknown Publisher', 'Unknown Developer', 'Unrated' rather than blank. | Cleaning Log step 6; Data Dictionary |
| Questionable rows silently removed | Only 2 unusable rows (blank Name + blank Genre) are removed and exported to Removed Rows; 8 rounding rows, 2 duplicate-flag rows, 4 post-cutoff rows are retained and flagged. | Removed Rows sheet; Sales_Check, Duplicate_Flag, Year_Flag |
| Skew and outliers driving averages | Median and IQR reported beside the mean; log-scale scatter; shares used for concentration; outliers retained but quantified. | Part 2 §5–6; Outliers sheet; dashboard scatter |
| Comparisons across unequal coverage | Every score statistic reports n; Q10 audits missingness by family; era and genre coverage tables exported. | SQL Q3, Q6, Q10; evidence_missingness_*.csv |
| Over-claiming trends | Year charts exclude 269 unknown-year and 4 post-cutoff rows; 2016 and digital-shift caveats written on the chart, in the executive summary and dashboard footer. | Part 2 Figure 3; dashboard footer; Part 4 Finding 2 |
| Unclear provenance / licensing | Licence and source limitations stated in Part 1; raw file kept unchanged for audit; no PII asserted after a 16-field check. | Part 1 §2 and §6 |


## 6. Reflection: what I would do differently next time

If I repeated the analysis I would first combine the retail file with a digital-sales source and with company-reported revenue so that 'market performance' is not measured only by boxed units, and I would add years after 2016 instead of ending at a partial snapshot. I would also collect a small primary sample — for example, review counts and prices from storefronts at a fixed date — to compare against the secondary estimates and to check how stable user scores are when weighted by User_Count. For reporting, I would keep the same discipline introduced here: state the population each statistic describes, show missingness alongside every score average, and separate description ('what the records show') from inference ('what the market is') in every sentence. Finally, because the dataset contains no personal data, the privacy risk is low; the real ethical duty is honesty about coverage and estimates — and that is what this audit documents.


## 7. Supporting evidence files

| File | What it proves |
| --- | --- |
| `evidence_missingness_by_era.csv` | Critic/user score missingness by release era (95.1% missing for 1980–1999 vs 30.0% for 2000–2005). |
| `evidence_missingness_by_family.csv` | Missing year/critic/user counts and percentages for each of the 7 platform families. |
| `evidence_missingness_by_genre.csv` | Critic-score missingness for all 12 genres, sorted worst to best covered. |
| `evidence_scored_vs_unscored.csv` | Games, share of games, total sales, share of sales, mean and median sales for scored vs unscored titles. |
| `evidence_headline_claims.csv` | Each ethical claim mapped to its evidence file, key figure and where it is cited. |
| Part 2 workbook & `01_Cleaning_Log.csv` | Traceable cleaning decisions (sentinels, duplicates, flags). |
| Part 3 `query_outputs/q06_…`, `q08_…`, `q10_…` | SQL evidence for score gaps, acclaimed low sellers and missingness by family. |

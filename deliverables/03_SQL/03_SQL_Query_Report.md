# SQL Database Design and Query Report

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*

Part 3 turns the cleaned CSV into a normalised SQLite database, **`video_games.db`**, and answers the project questions with ten analytical queries. The same three files also let anyone rebuild the database from scratch: `01_schema.sql` (schema), `import_data.sql` (bulk load of the `import_csv/` tables) and `02_queries.sql` (all ten queries). Every query output is exported to `query_outputs/` and each query with its result is screenshotted in `query_screenshots/`.


## 1. Database design

| Table / view | Rows | Primary key | Foreign keys | Purpose |
| --- | --- | --- | --- | --- |
| platforms | 31 | platform_id | — | Dimension: platform code (UNIQUE name) and platform_family (7 families). |
| genres | 12 | genre_id | — | Dimension: genre name (UNIQUE). |
| publishers | 581 | publisher_id | — | Dimension: 580 named publishers + 'Unknown Publisher'. |
| games | 16,717 | game_id (TEXT) | platform_id → platforms; genre_id → genres; publisher_id → publishers | Entity: one row per cleaned release (G00001–G16717), year nullable, rating, sales_tier, review_status. |
| sales | 16,717 | game_id (PK, FK) | game_id → games (1:1) | Fact: NA/EU/JP/Other/Global sales in millions, CHECK (value ≥ 0). |
| reviews | 16,717 | game_id (PK, FK) | game_id → games (1:1) | Fact: critic_score (CHECK 0–100, nullable), critic_count, user_score (CHECK 0–10, nullable), user_count. |
| vw_game_profile | — | — | — | View joining all six tables for ad-hoc SELECTs. |

- **Normalisation:** 3NF — no repeating groups (regional sales are columns of one fact row, not repeating entities), every non-key attribute depends on its own table's key, and lookup tables hold only key + name (+ family on platforms).
- **Integrity checks:** `PRAGMA foreign_keys = ON` during load; `PRAGMA foreign_key_check` returned **0 violations**; row counts match the cleaned CSV (16,717 games = 16,717 sales = 16,717 reviews), so there are no orphan rows or missing fact rows.
- **Indexes:** `idx_games_platform`, `idx_games_genre`, `idx_games_publisher`, `idx_games_year`, `idx_platforms_family` speed up the GROUP BY and JOIN queries.
- **Nullability:** `year_of_release`, `critic_score` and `user_score` are nullable by design — missingness is preserved as SQL NULL, never as 0 or ''.

![Figure 4. Entity-relationship diagram of video_games.db (PK/FK badges, 1:1 and N:1 relationships).](C:/Users/turay/OneDrive/Desktop/E PORTFOLIO/EP QODER/deliverables/01_Problem_Definition/04_Schema_Diagram.png)
*Figure 4. Entity-relationship diagram of video_games.db (PK/FK badges, 1:1 and N:1 relationships).*


## 2. Query coverage map

| Query | Business question it answers | Main SQL concepts | Output file |
| --- | --- | --- | --- |
| Q1 | Top 10 best-selling games with platform, genre and scores | SELECT, WHERE, ORDER BY, LIMIT, 4-table JOIN, NULL-safe columns | q01_top_10_best_selling_games.csv |
| Q2 | Regional market split | Aggregate SUM/ROUND, percentage of total | q02_regional_market_split.csv |
| Q3 | Genre performance | GROUP BY + HAVING, conditional aggregate (SUM CASE), LEFT JOIN, ROUND | q03_genre_performance_group_by_having.csv |
| Q4 | Top publishers by sales and share | GROUP BY + HAVING, JOIN, window function (share of total), ORDER BY | q04_top_publishers_by_sales_and_market_share.csv |
| Q5 | Platform family sales by region | Multi-table JOIN, conditional SUM per region, computed share | q05_platform_family_sales_by_region.csv |
| Q6 | Critic vs user reception by sales tier | GROUP BY + HAVING, AVG of two scales, computed gap | q06_critic_vs_user_reception_by_sales_tier.csv |
| Q7 | Annual trend 2000–2016 with year-over-year change | CTE, window function LAG() OVER (ORDER BY year), ROUND | q07_annual_sales_trend_2000_2016_with_year_over_year_change.csv |
| Q8 | Critically acclaimed but low-selling games | 6-table JOIN, multi-condition WHERE, ORDER BY, LIMIT | q08_critically_acclaimed_but_low_selling_games.csv |
| Q9 | Top two genres in every platform family | Window function RANK() OVER (PARTITION BY …), CTE, JOIN | q09_top_two_genres_in_every_platform_family.csv |
| Q10 | Data-quality audit: missing scores by platform family | GROUP BY, conditional SUM(CASE), percentage, ORDER BY | q10_sql_data_quality_audit_missing_scores_by_platform_family.csv |


## 3. Analytical queries and results

Each query below shows the SQL as stored in `02_queries.sql`, a compact result table (full output in the named CSV) and a short interpretation. Sales are millions of units; blank critic/user cells mean the game is unscored.


### Q1 · Top 10 best-selling games

**Purpose.** Lists the ten best-selling releases with platform, release year, genre and both scores. `WHERE g.global_sales >= 10` restricts to true blockbusters before ordering and limiting.

**SQL concepts demonstrated.** SELECT, WHERE, ORDER BY, LIMIT, 4-table JOIN

```sql
SELECT g.name,
       pl.platform_name,
       g.year_of_release,
       gn.genre_name,
       s.global_sales,
       r.critic_score,
       r.user_score
FROM games g
JOIN platforms pl ON pl.platform_id = g.platform_id
JOIN genres    gn ON gn.genre_id    = g.genre_id
JOIN sales     s  ON s.game_id      = g.game_id
LEFT JOIN reviews r ON r.game_id    = g.game_id
WHERE s.global_sales >= 10          -- blockbusters only (>= 10 million)
ORDER BY s.global_sales DESC
LIMIT 10;
```


#### Result — 10 of 10 row(s) · full output: q01_top_10_best_selling_games.csv

| Game | Platform | Year | Genre | Global (M) | Critic | User |
| --- | --- | --- | --- | --- | --- | --- |
| Wii Sports | Wii | 2006 | Sports | 82.53 | 76 | 8.00 |
| Super Mario Bros. | NES | 1985 | Platform | 40.24 | – | – |
| Mario Kart Wii | Wii | 2008 | Racing | 35.52 | 82 | 8.30 |
| Wii Sports Resort | Wii | 2009 | Sports | 32.77 | 80 | 8.00 |
| Pokemon Red/Pokemon Blue | GB | 1996 | Role-Playing | 31.37 | – | – |
| Tetris | GB | 1989 | Puzzle | 30.26 | – | – |
| New Super Mario Bros. | DS | 2006 | Platform | 29.80 | 89 | 8.50 |
| Wii Play | Wii | 2006 | Misc | 28.92 | 58 | 6.60 |
| New Super Mario Bros. Wii | Wii | 2009 | Platform | 28.32 | 87 | 8.40 |
| Duck Hunt | NES | 1984 | Shooter | 28.31 | – | – |

**Interpretation.** All ten titles are Nintendo-published: five are on the Wii alone (Wii Sports 82.53M, Mario Kart Wii 35.52M, Wii Sports Resort 32.77M, Wii Play 28.92M, New Super Mario Bros. Wii 28.32M), with Game Boy, NES and DS classics filling the rest. The top ten together account for 368.04M units — 4.13% of all 8,917.88M. Four of the ten (Super Mario Bros., Pokemon Red/Blue, Tetris, Duck Hunt) have no critic score, illustrating that the biggest historical sellers predate modern review coverage — a blank critic cell must not be read as a bad score.


### Q2 · Regional market split

**Purpose.** One-row summary of total units and the share of global sales captured by each of the four regions, using conditional aggregate-style SUMs over the sales table.

**SQL concepts demonstrated.** Aggregate functions (SUM, ROUND), calculated share

```sql
SELECT ROUND(SUM(global_sales), 2) AS global_sales_m,
       ROUND(SUM(na_sales), 2)     AS north_america_m,
       ROUND(SUM(eu_sales), 2)     AS europe_m,
       ROUND(SUM(jp_sales), 2)     AS japan_m,
       ROUND(SUM(other_sales), 2)  AS other_m,
       ROUND(SUM(na_sales)    / SUM(global_sales) * 100, 1) AS na_share_pct,
       ROUND(SUM(eu_sales)    / SUM(global_sales) * 100, 1) AS eu_share_pct,
       ROUND(SUM(jp_sales)    / SUM(global_sales) * 100, 1) AS jp_share_pct,
       ROUND(SUM(other_sales) / SUM(global_sales) * 100, 1) AS other_share_pct
FROM sales;
```


#### Result — 1 of 1 row(s) · full output: q02_regional_market_split.csv

| Global (M) | N. America (M) | Europe (M) | Japan (M) | Other (M) | NA share | EU share | JP share | Other share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8,917.88 | 4,400.84 | 2,424.14 | 1,297.40 | 791.26 | 49.3% | 27.2% | 14.5% | 8.9% |

**Interpretation.** North America is the single largest market with 4,400.84M units (49.3% of the global total), followed by Europe 2,424.14M (27.2%), Japan 1,297.4M (14.5%) and all other regions 791.26M (8.9%). The four regions sum to 8,913.64M against a Global_Sales total of 8,917.88M — a 4.24M (0.05%) gap caused by 2-decimal rounding at source (flagged row-by-row in Part 2), not by missing rows. Any regional claim should therefore be phrased as 'about half of retail units were sold in North America'.


### Q3 · Genre performance (GROUP BY + HAVING)

**Purpose.** Aggregates genres with GROUP BY, keeps only genres with at least 500 releases using HAVING, and measures both sales volume and review coverage with conditional aggregation.

**SQL concepts demonstrated.** GROUP BY, HAVING, COUNT, SUM, AVG, CASE, LEFT JOIN

```sql
SELECT gn.genre_name,
       COUNT(*)                                  AS games,
       ROUND(SUM(s.global_sales), 1)             AS total_sales_m,
       ROUND(AVG(s.global_sales), 2)             AS avg_sales_m,
       COUNT(r.critic_score)                     AS scored_games,
       ROUND(AVG(r.critic_score), 1)             AS avg_critic_score,
       ROUND(SUM(CASE WHEN r.critic_score IS NULL THEN 1 ELSE 0 END) * 100.0
             / COUNT(*), 1)                      AS pct_without_critic
FROM games g
JOIN genres gn ON gn.genre_id = g.genre_id
JOIN sales  s  ON s.game_id   = g.game_id
LEFT JOIN reviews r ON r.game_id = g.game_id
GROUP BY gn.genre_id, gn.genre_name
HAVING COUNT(*) >= 500
ORDER BY total_sales_m DESC;
```


#### Result — 12 of 12 row(s) · full output: q03_genre_performance_group_by_having.csv

| Genre | Games | Sales (M) | Avg / game (M) | Scored | Avg critic | No critic score |
| --- | --- | --- | --- | --- | --- | --- |
| Action | 3,370 | 1,745.30 | 0.52 | 1,890 | 66.6 | 43.9% |
| Sports | 2,348 | 1,332 | 0.57 | 1,194 | 72.0 | 49.1% |
| Shooter | 1,323 | 1,052.90 | 0.80 | 944 | 70.2 | 28.6% |
| Role-Playing | 1,500 | 934.40 | 0.62 | 737 | 72.7 | 50.9% |
| Platform | 888 | 828.10 | 0.93 | 497 | 68.1 | 44.0% |
| Misc | 1,750 | 803.20 | 0.46 | 523 | 66.6 | 70.1% |
| Racing | 1,249 | 728.90 | 0.58 | 742 | 68.0 | 40.6% |
| Fighting | 849 | 447.50 | 0.53 | 409 | 69.2 | 51.8% |
| Simulation | 874 | 390.40 | 0.45 | 352 | 68.6 | 59.7% |
| Puzzle | 580 | 243 | 0.42 | 224 | 67.4 | 61.4% |
| Adventure | 1,303 | 237.70 | 0.18 | 323 | 65.3 | 75.2% |
| Strategy | 683 | 174.50 | 0.26 | 302 | 72.1 | 55.8% |

**Interpretation.** All 12 genres pass the HAVING threshold of 500 releases. Action is the largest genre by both releases (3,370) and sales (1,745.3M, 19.6% of the market, 0.52M per game), but Platform earns the highest average per release among large genres: 828.1M from 888 titles (0.93M each). Shooter is the most efficient big genre on review coverage (only 28.6% of titles unscored, 70.2 average critic), whereas Adventure (75.2% unscored, 0.18M average) and Misc (70.1% unscored) are least covered. Genre averages for critic score therefore compare different subsets and should not be used to crown a 'best-reviewed genre' without noting coverage.


### Q4 · Top publishers by sales and market share

**Purpose.** Top ten publishers by total sales, keeping only publishers above 100M units (HAVING), with release count, market share and reviewed-average critic score.

**SQL concepts demonstrated.** 4-table JOIN, GROUP BY, HAVING, scalar subquery, LEFT JOIN

```sql
SELECT pub.publisher_name,
       COUNT(*)                                              AS games_published,
       ROUND(SUM(s.global_sales), 1)                         AS total_sales_m,
       ROUND(SUM(s.global_sales)
             / (SELECT SUM(global_sales) FROM sales) * 100, 1) AS market_share_pct,
       COUNT(r.critic_score)                                 AS scored_games,
       ROUND(AVG(r.critic_score), 1)                         AS avg_critic_score
FROM games g
JOIN publishers pub ON pub.publisher_id = g.publisher_id
JOIN sales      s   ON s.game_id        = g.game_id
LEFT JOIN reviews r ON r.game_id        = g.game_id
WHERE pub.publisher_name <> 'Unknown Publisher'
GROUP BY pub.publisher_id, pub.publisher_name
HAVING SUM(s.global_sales) >= 100
ORDER BY total_sales_m DESC
LIMIT 10;
```


#### Result — 10 of 10 row(s) · full output: q04_top_publishers_by_sales_and_market_share.csv

| Publisher | Games | Sales (M) | Share | Scored | Avg critic |
| --- | --- | --- | --- | --- | --- |
| Nintendo | 706 | 1,788.80 | 20.1% | 310 | 75.5 |
| Electronic Arts | 1,356 | 1,117 | 12.5% | 1,029 | 74.5 |
| Activision | 985 | 731.20 | 8.2% | 569 | 69.7 |
| Sony Computer Entertainment | 687 | 606.50 | 6.8% | 349 | 74.0 |
| Ubisoft | 933 | 471.60 | 5.3% | 558 | 68.5 |
| Take-Two Interactive | 422 | 403.80 | 4.5% | 294 | 75.0 |
| THQ | 715 | 338.40 | 3.8% | 405 | 66.7 |
| Konami Digital Entertainment | 834 | 282.40 | 3.2% | 328 | 68.3 |
| Sega | 638 | 270.40 | 3.0% | 319 | 69.7 |
| Namco Bandai Games | 939 | 254.60 | 2.9% | 279 | 66.4 |

**Interpretation.** Nintendo is the clear market leader with 1,788.8M units (20.1% of global sales) from 706 releases and the highest average critic score in the table (75.5). Electronic Arts sells nearly as many units across almost twice the releases (1,117.0M from 1,356, 12.5%). The ten publishers shown together hold 70.2% of all units, which quantifies the concentration behind Finding 1 of the executive summary. Average critic is computed only over each publisher's scored releases, so it compares different coverage levels (310 scored of 706 for Nintendo, 1,029 of 1,356 for Electronic Arts).


### Q5 · Platform family sales by region

**Purpose.** Splits each platform family's sales across the four regions and computes Japan's share of each family's total, showing how regionally polarised the platforms are.

**SQL concepts demonstrated.** 3-table JOIN, GROUP BY, regional share calculation

```sql
SELECT pl.platform_family,
       COUNT(*)                              AS games,
       ROUND(SUM(s.na_sales), 1)             AS na_m,
       ROUND(SUM(s.eu_sales), 1)             AS eu_m,
       ROUND(SUM(s.jp_sales), 1)             AS jp_m,
       ROUND(SUM(s.other_sales), 1)          AS other_m,
       ROUND(SUM(s.global_sales), 1)         AS total_sales_m,
       ROUND(SUM(s.jp_sales) / SUM(s.global_sales) * 100, 1) AS jp_share_pct
FROM games g
JOIN platforms pl ON pl.platform_id = g.platform_id
JOIN sales     s  ON s.game_id      = g.game_id
GROUP BY pl.platform_family
ORDER BY total_sales_m DESC;
```


#### Result — 7 of 7 row(s) · full output: q05_platform_family_sales_by_region.csv

| Platform family | Games | NA (M) | EU (M) | JP (M) | Other (M) | Sales (M) | JP share |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sony PlayStation | 6,723 | 1,544.30 | 1,104.10 | 473.90 | 466.30 | 3,588.40 | 13.2% |
| Nintendo | 6,271 | 1,762.70 | 780.70 | 762 | 191.70 | 3,499.80 | 21.8% |
| Microsoft Xbox | 2,333 | 882.30 | 383.30 | 14.20 | 108.80 | 1,389.30 | 1.0% |
| PC | 974 | 94.50 | 142.40 | 0.20 | 22.40 | 260.30 | 0.1% |
| Atari | 133 | 90.60 | 5.50 | 0.00 | 0.90 | 97.10 | 0.0% |
| Sega | 259 | 26.40 | 8.10 | 44.00 | 1.30 | 79.80 | 55.1% |
| Other / Retro | 24 | 0.00 | 0.00 | 3.10 | 0.00 | 3.10 | 100.0% |

**Interpretation.** Sony PlayStation (3,588.4M, 40.2% of all sales) and Nintendo (3,499.8M, 39.2%) together account for nearly four-fifths of the market, with Xbox third (1,389.3M, 15.6%). The regional mix differs sharply: Japan supplies 21.8% of Nintendo's sales (762.0M) and 13.2% of Sony's (473.9M) but only about 1% of Xbox sales (14.2M) — a reminder never to present a global average as a universal pattern. PC sales skew towards Europe (142.4M vs 94.5M in North America), consistent with its later release footprint and digital channels that this retail dataset undercounts.


### Q6 · Critic vs user reception by sales tier

**Purpose.** Compares average critic score, average user score and the critic-minus-user gap across the four Sales_Tier bands, keeping tiers with at least 50 releases (HAVING).

**SQL concepts demonstrated.** GROUP BY, HAVING, LEFT JOIN, conditional aggregates

```sql
SELECT g.sales_tier,
       COUNT(*)                                          AS games,
       ROUND(AVG(s.global_sales), 2)                     AS avg_sales_m,
       COUNT(r.critic_score)                             AS scored_games,
       ROUND(AVG(r.critic_score), 1)                     AS avg_critic_score,
       ROUND(AVG(r.user_score), 2)                       AS avg_user_score,
       ROUND(AVG(r.critic_score / 10.0 - r.user_score), 2) AS avg_critic_minus_user
FROM games g
JOIN sales s ON s.game_id = g.game_id
LEFT JOIN reviews r ON r.game_id = g.game_id
GROUP BY g.sales_tier
HAVING COUNT(*) >= 50
ORDER BY avg_sales_m DESC;
```


#### Result — 4 of 4 row(s) · full output: q06_critic_vs_user_reception_by_sales_tier.csv

| Sales tier | Games | Avg / game (M) | Scored | Avg critic | Avg user | Critic/10 - user |
| --- | --- | --- | --- | --- | --- | --- |
| Blockbuster | 62 | 18.33 | 40 | 86.8 | 7.4 | 1.3 |
| Major | 2,013 | 2.27 | 1,318 | 79.0 | 7.5 | 0.3 |
| Modest | 8,751 | 0.34 | 4,734 | 68.2 | 7.1 | -0.2 |
| Niche | 5,891 | 0.04 | 2,045 | 63.9 | 6.9 | -0.4 |

**Interpretation.** Reception moves with commercial tier, but critics and users move differently. Blockbusters (62 games, 18.33M average sales) score 86.8 with critics and 7.38 with users — a gap of +1.30 on a 10-point scale, meaning critics are considerably more generous to big sellers than users are. Among Niche releases (5,891 games) the gap reverses to −0.40 (critics 63.9 vs users 6.90). Critic scores also have far fewer observations in every tier (for example 2,045 of 5,891 niche games), so these averages describe scored titles only — which are exactly the bigger sellers (see Part 5).


### Q7 · Annual sales trend 2000-2016 with year-over-year change

**Purpose.** Builds a per-year summary for 2000–2016 using a CTE and compares each year with the previous one via the LAG window function; illustrates year-over-year change and peak identification.

**SQL concepts demonstrated.** JOIN, GROUP BY, CTE, window function LAG()

```sql
WITH yearly AS (
    SELECT g.year_of_release AS release_year,
           COUNT(*)          AS games_released,
           ROUND(SUM(s.global_sales), 1) AS total_sales_m
    FROM games g
    JOIN sales s ON s.game_id = g.game_id
    WHERE g.year_of_release BETWEEN 2000 AND 2016
    GROUP BY g.year_of_release
)
SELECT release_year,
       games_released,
       total_sales_m,
       ROUND(total_sales_m - LAG(total_sales_m) OVER (ORDER BY release_year), 1) AS yoy_change_m
FROM yearly
ORDER BY release_year;
```


#### Result — 17 of 17 row(s) · full output: q07_annual_sales_trend_2000_2016_with_year_over_year_change.csv

| Year | Games | Sales (M) | YoY change (M) |
| --- | --- | --- | --- |
| 2000 | 350 | 201.60 | – |
| 2001 | 482 | 331.50 | 129.9 |
| 2002 | 829 | 395.50 | 64.0 |
| 2003 | 775 | 357.80 | -37.7 |
| 2004 | 762 | 419.10 | 61.3 |
| 2005 | 939 | 458.30 | 39.2 |
| 2006 | 1,006 | 518.20 | 59.9 |
| 2007 | 1,197 | 605.40 | 87.2 |
| 2008 | 1,427 | 671.80 | 66.4 |
| 2009 | 1,426 | 658.90 | -12.9 |
| 2010 | 1,255 | 590.60 | -68.3 |
| 2011 | 1,136 | 507.80 | -82.8 |
| 2012 | 653 | 355.80 | -152.0 |
| 2013 | 544 | 361.20 | 5.4 |
| 2014 | 581 | 331.50 | -29.7 |
| 2015 | 606 | 268.10 | -63.4 |
| 2016 | 502 | 130.10 | -138.0 |

**Interpretation.** Sales rose from 201.6M in 2000 to the dataset peak of 671.8M in 2008 (1,427 releases), the largest single-year gain being 2001 (+129.9M). After 2008 the trend reverses: −12.9M in 2009, −68.3M in 2010, and a sharp −152.0M in 2012 (to 355.8M on only 653 releases). A small 2013 rebound (+5.4M) is followed by further declines to 130.1M in 2016. Because the snapshot is dated 22 December 2016, the final year is incomplete, and because digital downloads are not captured, the post-2010 decline should be read as a decline in **retail unit sales recorded by VGChartz**, not as a measure of the whole industry.


### Q8 · Critically acclaimed but low-selling games

**Purpose.** Finds titles that critics loved (critic score ≥ 85) but that sold under 0.5M units in 2000–2016, joining all six tables to also show genre, publisher, platform and user score.

**SQL concepts demonstrated.** 6-table JOIN, WHERE filters, ORDER BY two keys, LIMIT

```sql
SELECT g.name,
       pl.platform_name,
       g.year_of_release,
       gn.genre_name,
       pub.publisher_name,
       s.global_sales,
       r.critic_score,
       r.user_score
FROM games g
JOIN platforms  pl  ON pl.platform_id  = g.platform_id
JOIN genres     gn  ON gn.genre_id     = g.genre_id
JOIN publishers pub ON pub.publisher_id = g.publisher_id
JOIN sales      s   ON s.game_id       = g.game_id
JOIN reviews    r   ON r.game_id       = g.game_id
WHERE r.critic_score >= 85
  AND s.global_sales < 0.5
  AND g.year_of_release BETWEEN 2000 AND 2016
ORDER BY r.critic_score DESC, s.global_sales ASC
LIMIT 15;
```


#### Result — 15 of 15 row(s) · full output: q08_critically_acclaimed_but_low_selling_games.csv

| Game | Platform | Year | Genre | Publisher | Global (M) | Critic | User |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The Orange Box | PC | 2007 | Shooter | Electronic Arts | 0.14 | 96 | 9.30 |
| BioShock | PC | 2007 | Shooter | Take-Two Interactive | 0.41 | 96 | 8.50 |
| Grand Theft Auto: Vice City | PC | 2003 | Action | Take-Two Interactive | 0.04 | 94 | 8.80 |
| Ninja Gaiden Black | XB | 2005 | Action | Microsoft Game Studios | 0.09 | 94 | 8.70 |
| Sid Meier's Civilization IV | PC | 2005 | Strategy | Take-Two Interactive | 0.16 | 94 | 8.30 |
| The Elder Scrolls IV: Oblivion | PC | 2006 | Role-Playing | Take-Two Interactive | 0.25 | 94 | 8.10 |
| Mass Effect 2 | PC | 2010 | Role-Playing | Electronic Arts | 0.39 | 94 | 8.80 |
| Grand Theft Auto III | PC | 2002 | Action | Take-Two Interactive | 0.01 | 93 | 8.40 |
| Unreal Tournament 2004 | PC | 2004 | Shooter | Atari | 0.02 | 93 | 8.90 |
| Company of Heroes | PC | 2006 | Strategy | THQ | 0.05 | 93 | 8.80 |
| Skies of Arcadia | DC | 2000 | Role-Playing | Sega | 0.09 | 93 | 9.40 |
| Star Wars: Knights of the Old Republic | PC | 2003 | Role-Playing | LucasArts | 0.14 | 93 | 9.00 |
| Odin Sphere: Leifthrasir | PSV | 2016 | Role-Playing | Nippon Ichi Software | 0.14 | 93 | 7.90 |
| Metal Gear Solid: The Legacy Collection | PS3 | 2013 | Adventure | Konami Digital Entertainment | 0.40 | 93 | 9.00 |
| The Sims Deluxe | PC | 2002 | Simulation | Electronic Arts | 0.04 | 92 | 8.20 |

**Interpretation.** The result is dominated by PC releases: 11 of the 15 rows are PC titles that scored 92–96 with critics yet sold between 0.01M (Grand Theft Auto III, 0.01M) and 0.41M (BioShock) at retail. Console examples such as Ninja Gaiden Black (Xbox, 94) and Skies of Arcadia (Dreamcast, 93) are similarly low. This is not evidence that quality does not matter — it shows that retail-only measurement undercounts PC games (sold increasingly through digital stores from the mid-2000s) and that critical acclaim is neither necessary nor sufficient for retail volume. The query is a practical demonstration of the correlation caveat in Part 4.


### Q9 · Top two genres in every platform family

**Purpose.** Ranks genres inside each platform family by total sales with RANK() OVER (PARTITION BY family ORDER BY sales DESC) and keeps the top two per family.

**SQL concepts demonstrated.** CTE, 4-table JOIN, window function RANK() OVER (PARTITION BY)

```sql
WITH family_genre AS (
    SELECT pl.platform_family,
           gn.genre_name,
           COUNT(*)                      AS games,
           ROUND(SUM(s.global_sales), 1) AS total_sales_m
    FROM games g
    JOIN platforms pl ON pl.platform_id = g.platform_id
    JOIN genres    gn ON gn.genre_id    = g.genre_id
    JOIN sales     s  ON s.game_id      = g.game_id
    GROUP BY pl.platform_family, gn.genre_name
),
ranked AS (
    SELECT family_genre.*,
           RANK() OVER (PARTITION BY platform_family ORDER BY total_sales_m DESC) AS genre_rank
    FROM family_genre
)
SELECT platform_family, genre_rank, genre_name, total_sales_m, games
FROM ranked
WHERE genre_rank <= 2
ORDER BY platform_family, genre_rank;
```


#### Result — 14 of 14 row(s) · full output: q09_top_two_genres_in_every_platform_family.csv

| Platform family | Rank | Genre | Sales (M) | Games |
| --- | --- | --- | --- | --- |
| Atari | 1 | Action | 29.30 | 61 |
| Atari | 2 | Shooter | 26.50 | 24 |
| Microsoft Xbox | 1 | Shooter | 400.90 | 373 |
| Microsoft Xbox | 2 | Action | 326.30 | 563 |
| Nintendo | 1 | Platform | 578.30 | 512 |
| Nintendo | 2 | Action | 474.50 | 1,166 |
| Other / Retro | 1 | Fighting | 1.40 | 11 |
| Other / Retro | 2 | Role-Playing | 1.30 | 5 |
| PC | 1 | Simulation | 52.60 | 120 |
| PC | 2 | Role-Playing | 47.70 | 104 |
| Sega | 1 | Platform | 20.30 | 16 |
| Sega | 2 | Fighting | 16.30 | 48 |
| Sony PlayStation | 1 | Action | 878.70 | 1,401 |
| Sony PlayStation | 2 | Sports | 629.50 | 1,039 |

**Interpretation.** Every platform family has its own genre 'personality'. Sony PlayStation leads with Action (878.7M) and Sports (629.5M); Nintendo with Platform (578.3M) and Action (474.5M); Xbox with Shooter (400.9M) and Action (326.3M); PC with Simulation (52.6M) and Role-Playing (47.7M); Atari with Action (29.3M) and Shooter (26.5M); Sega with Platform (20.3M) and Fighting (16.3M); the tiny Other/Retro group with Fighting (1.4M) and Role-Playing (1.3M). The window function returns ranked rows without losing detail, which a simple GROUP BY could not do in one pass.


### Q10 · SQL data-quality audit: missing scores by platform family

**Purpose.** A quality-audit query over the database: counts games, missing release years and missing critic/user scores per platform family, and computes the missing-critic percentage for each family.

**SQL concepts demonstrated.** LEFT JOIN, conditional SUM, percentage calculation

```sql
SELECT pl.platform_family,
       COUNT(*)                                          AS games,
       SUM(CASE WHEN g.year_of_release IS NULL THEN 1 ELSE 0 END) AS missing_year,
       SUM(CASE WHEN r.critic_score IS NULL THEN 1 ELSE 0 END)    AS missing_critic,
       SUM(CASE WHEN r.user_score   IS NULL THEN 1 ELSE 0 END)    AS missing_user,
       ROUND(SUM(CASE WHEN r.critic_score IS NULL THEN 1 ELSE 0 END) * 100.0
             / COUNT(*), 1)                              AS missing_critic_pct
FROM games g
JOIN platforms pl ON pl.platform_id = g.platform_id
LEFT JOIN reviews r ON r.game_id = g.game_id
GROUP BY pl.platform_family
ORDER BY games DESC;
```


#### Result — 7 of 7 row(s) · full output: q10_sql_data_quality_audit_missing_scores_by_platform_family.csv

| Platform family | Games | Missing Year | Missing Critic | Missing User | Missing Critic Pct |
| --- | --- | --- | --- | --- | --- |
| Sony PlayStation | 6,723 | 83 | 3,571 | 3,622 | 53.10 |
| Nintendo | 6,271 | 101 | 3,825 | 4,300 | 61.00 |
| Microsoft Xbox | 2,333 | 51 | 523 | 599 | 22.40 |
| PC | 974 | 17 | 259 | 204 | 26.60 |
| Sega | 259 | 0 | 245 | 245 | 94.60 |
| Atari | 133 | 17 | 133 | 133 | 100 |
| Other / Retro | 24 | 0 | 24 | 24 | 100 |

**Interpretation.** Review coverage is strongly uneven. Xbox (523 of 2,333 missing, 22.4%) and PC (259 of 974, 26.6%) are best covered, Sony PlayStation is 53.1% unscored (3,571 of 6,723) and Nintendo 61.0% (3,825 of 6,271). The two oldest families are effectively unmeasured: 94.6% of Sega titles and 100% of Atari and Other/Retro titles have no critic score. Missing years are small everywhere (17–101 per family). This is the SQL evidence that missingness is not random — it tracks platform generation and era — and it justifies the caution used when comparing average critic scores across families.


## 4. Reproducing the database and results

Three equivalent routes are supported:

1. **Python (used to build this portfolio):** run `python scripts/build_database.py` from the project root. It recreates the CSV extracts, the SQLite file, runs all ten queries, exports every CSV and prints the foreign-key check (0 violations).
2. **sqlite3 command line:** from `deliverables/03_SQL/`, run `sqlite3 video_games.db < import_data.sql` to rebuild data into an existing schema, then `sqlite3 -header -column video_games.db < 02_queries.sql` to run the queries, or use `.read 02_queries.sql` inside the shell.
3. **DB Browser for SQLite (GUI):** open `video_games.db` → Execute SQL tab → open `02_queries.sql` → Execute all; use the Database Structure tab to see tables, indexes and constraints.

> **Deliverables for Part 3:** `01_schema.sql`, `02_queries.sql`, `import_data.sql`, `import_csv/` (six normalised tables), `video_games.db`, `query_outputs/` with ten CSV files plus `_results.json`, and `query_screenshots/` with ten PNG screenshots. Schema diagram: `../01_Problem_Definition/04_Schema_Diagram.png`.


## 5. Query result screenshots

Each screenshot shows the SQL for one query and the formatted result table it returned from `video_games.db`. The PNG files are in `query_screenshots/`.

![Q01 — Top 10 best-selling games: SQL query and result table (10 rows returned).](query_screenshots/q01_top_10_best_selling_games.png)
*Q01 — Top 10 best-selling games: SQL query and result table (10 rows returned).*

![Q02 — Regional market split: SQL query and result table (1 row returned).](query_screenshots/q02_regional_market_split.png)
*Q02 — Regional market split: SQL query and result table (1 row returned).*

![Q03 — Genre performance (GROUP BY + HAVING): SQL query and result table (12 rows returned).](query_screenshots/q03_genre_performance_group_by_having.png)
*Q03 — Genre performance (GROUP BY + HAVING): SQL query and result table (12 rows returned).*

![Q04 — Top publishers by sales and market share: SQL query and result table (10 rows returned).](query_screenshots/q04_top_publishers_by_sales_and_market_share.png)
*Q04 — Top publishers by sales and market share: SQL query and result table (10 rows returned).*

![Q05 — Platform family sales by region: SQL query and result table (7 rows returned).](query_screenshots/q05_platform_family_sales_by_region.png)
*Q05 — Platform family sales by region: SQL query and result table (7 rows returned).*

![Q06 — Critic vs user reception by sales tier: SQL query and result table (4 rows returned).](query_screenshots/q06_critic_vs_user_reception_by_sales_tier.png)
*Q06 — Critic vs user reception by sales tier: SQL query and result table (4 rows returned).*

![Q07 — Annual sales trend 2000-2016 with year-over-year change: SQL query and result table (17 rows returned).](query_screenshots/q07_annual_sales_trend_2000_2016_with_year_over_year_change.png)
*Q07 — Annual sales trend 2000-2016 with year-over-year change: SQL query and result table (17 rows returned).*

![Q08 — Critically acclaimed but low-selling games: SQL query and result table (15 rows returned).](query_screenshots/q08_critically_acclaimed_but_low_selling_games.png)
*Q08 — Critically acclaimed but low-selling games: SQL query and result table (15 rows returned).*

![Q09 — Top two genres in every platform family: SQL query and result table (14 rows returned).](query_screenshots/q09_top_two_genres_in_every_platform_family.png)
*Q09 — Top two genres in every platform family: SQL query and result table (14 rows returned).*

![Q10 — SQL data-quality audit: missing scores by platform family: SQL query and result table (7 rows returned).](query_screenshots/q10_sql_data_quality_audit_missing_scores_by_platform_family.png)
*Q10 — SQL data-quality audit: missing scores by platform family: SQL query and result table (7 rows returned).*

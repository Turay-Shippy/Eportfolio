-- ============================================================================
-- ITT117 Final Project - Part 3: Analytical Queries (SQLite)
-- Database: video_games.db   Run: sqlite3 video_games.db < 02_queries.sql
-- Each query below is executed by scripts/build_database.py and exported to query_outputs/.
-- ============================================================================

-- Q01 - Top 10 best-selling games  [SELECT, WHERE, ORDER BY, LIMIT, 4-table JOIN]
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

-- Q02 - Regional market split  [Aggregate functions (SUM, ROUND), calculated share]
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

-- Q03 - Genre performance (GROUP BY + HAVING)  [GROUP BY, HAVING, COUNT, SUM, AVG, CASE, LEFT JOIN]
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

-- Q04 - Top publishers by sales and market share  [4-table JOIN, GROUP BY, HAVING, scalar subquery, LEFT JOIN]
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

-- Q05 - Platform family sales by region  [3-table JOIN, GROUP BY, regional share calculation]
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

-- Q06 - Critic vs user reception by sales tier  [GROUP BY, HAVING, LEFT JOIN, conditional aggregates]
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

-- Q07 - Annual sales trend 2000-2016 with year-over-year change  [JOIN, GROUP BY, CTE, window function LAG()]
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

-- Q08 - Critically acclaimed but low-selling games  [6-table JOIN, WHERE filters, ORDER BY two keys, LIMIT]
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

-- Q09 - Top two genres in every platform family  [CTE, 4-table JOIN, window function RANK() OVER (PARTITION BY)]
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

-- Q10 - SQL data-quality audit: missing scores by platform family  [LEFT JOIN, conditional SUM, percentage calculation]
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

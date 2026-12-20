"""Part 3 builder: normalised SQLite database, SQL scripts and query output CSVs."""
from __future__ import annotations

import csv
import json
import re
import sqlite3
from pathlib import Path

from common import DELIVERABLES, load_clean, write_clean_csv

OUT = DELIVERABLES / "03_SQL"
IMPORT = OUT / "import_csv"
QOUT = OUT / "query_outputs"
for d in (OUT, IMPORT, QOUT):
    d.mkdir(parents=True, exist_ok=True)
DB_PATH = OUT / "video_games.db"

SCHEMA_SQL = """-- ============================================================================
-- ITT117 Final Project - Part 3: Relational Schema (SQLite)
-- Database: video_games.db
-- Source : data/clean/video_games_clean.csv (16,717 rows after Part 2 cleaning)
-- Units  : all sales columns are millions of units sold
-- ============================================================================
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS vw_game_profile;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS games;
DROP TABLE IF EXISTS publishers;
DROP TABLE IF EXISTS genres;
DROP TABLE IF EXISTS platforms;

-- Dimension 1: the 31 gaming platforms, grouped into 7 families
CREATE TABLE platforms (
    platform_id     INTEGER PRIMARY KEY,
    platform_name   TEXT    NOT NULL UNIQUE,
    platform_family TEXT    NOT NULL
);

-- Dimension 2: publishers (missing publisher stored as 'Unknown Publisher')
CREATE TABLE publishers (
    publisher_id   INTEGER PRIMARY KEY,
    publisher_name TEXT    NOT NULL UNIQUE
);

-- Dimension 3: the 12 genres
CREATE TABLE genres (
    genre_id   INTEGER PRIMARY KEY,
    genre_name TEXT    NOT NULL UNIQUE
);

-- Fact (entity): one row per game release (surrogate key from Part 2)
CREATE TABLE games (
    game_id         TEXT    PRIMARY KEY,          -- G00001 .. G16717
    name            TEXT    NOT NULL,
    platform_id     INTEGER NOT NULL REFERENCES platforms(platform_id),
    genre_id        INTEGER NOT NULL REFERENCES genres(genre_id),
    publisher_id    INTEGER NOT NULL REFERENCES publishers(publisher_id),
    developer       TEXT    NOT NULL,
    year_of_release INTEGER,                      -- NULL when unknown (269 rows)
    rating          TEXT    NOT NULL,
    sales_tier      TEXT    NOT NULL,             -- Niche / Modest / Major / Blockbuster
    review_status   TEXT    NOT NULL              -- Unscored / Negative / Mixed / Positive
);

-- Fact: sales by region (1-to-1 with games)
CREATE TABLE sales (
    game_id      TEXT    PRIMARY KEY REFERENCES games(game_id),
    na_sales     REAL    NOT NULL CHECK (na_sales    >= 0),
    eu_sales     REAL    NOT NULL CHECK (eu_sales    >= 0),
    jp_sales     REAL    NOT NULL CHECK (jp_sales    >= 0),
    other_sales  REAL    NOT NULL CHECK (other_sales >= 0),
    global_sales REAL    NOT NULL CHECK (global_sales > 0)
);

-- Fact: review scores (1-to-1 with games; NULLs are genuinely missing)
CREATE TABLE reviews (
    game_id      TEXT    PRIMARY KEY REFERENCES games(game_id),
    critic_score INTEGER CHECK (critic_score BETWEEN 0 AND 100),
    critic_count INTEGER,
    user_score   REAL    CHECK (user_score BETWEEN 0 AND 10),
    user_count   INTEGER
);

-- Indexes on the foreign keys used by JOINs and filters
CREATE INDEX idx_games_platform  ON games(platform_id);
CREATE INDEX idx_games_genre     ON games(genre_id);
CREATE INDEX idx_games_publisher ON games(publisher_id);
CREATE INDEX idx_games_year      ON games(year_of_release);
CREATE INDEX idx_platforms_family ON platforms(platform_family);

-- Convenience view: one flat row per game across all six tables
CREATE VIEW vw_game_profile AS
SELECT g.game_id, g.name, pl.platform_name, pl.platform_family, g.year_of_release,
       gn.genre_name, pub.publisher_name, g.developer, g.rating,
       s.na_sales, s.eu_sales, s.jp_sales, s.other_sales, s.global_sales,
       r.critic_score, r.critic_count, r.user_score, r.user_count,
       g.sales_tier, g.review_status
FROM games g
JOIN platforms  pl  ON pl.platform_id  = g.platform_id
JOIN genres     gn  ON gn.genre_id     = g.genre_id
JOIN publishers pub ON pub.publisher_id = g.publisher_id
JOIN sales      s   ON s.game_id       = g.game_id
LEFT JOIN reviews r ON r.game_id       = g.game_id;
"""

QUERIES = [
    {
        "id": "q01", "title": "Top 10 best-selling games",
        "concepts": "SELECT, WHERE, ORDER BY, LIMIT, 4-table JOIN",
        "purpose": "Identify the highest-selling titles and their critic/user reception to anchor the executive summary.",
        "sql": """SELECT g.name,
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
LIMIT 10;""",
    },
    {
        "id": "q02", "title": "Regional market split",
        "concepts": "Aggregate functions (SUM, ROUND), calculated share",
        "purpose": "Quantify how global sales divide across North America, Europe, Japan and the rest of the world.",
        "sql": """SELECT ROUND(SUM(global_sales), 2) AS global_sales_m,
       ROUND(SUM(na_sales), 2)     AS north_america_m,
       ROUND(SUM(eu_sales), 2)     AS europe_m,
       ROUND(SUM(jp_sales), 2)     AS japan_m,
       ROUND(SUM(other_sales), 2)  AS other_m,
       ROUND(SUM(na_sales)    / SUM(global_sales) * 100, 1) AS na_share_pct,
       ROUND(SUM(eu_sales)    / SUM(global_sales) * 100, 1) AS eu_share_pct,
       ROUND(SUM(jp_sales)    / SUM(global_sales) * 100, 1) AS jp_share_pct,
       ROUND(SUM(other_sales) / SUM(global_sales) * 100, 1) AS other_share_pct
FROM sales;""",
    },
    {
        "id": "q03", "title": "Genre performance (GROUP BY + HAVING)",
        "concepts": "GROUP BY, HAVING, COUNT, SUM, AVG, CASE, LEFT JOIN",
        "purpose": "Compare genres on total sales, average title performance and critic scores; keep genres with at least 500 releases.",
        "sql": """SELECT gn.genre_name,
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
ORDER BY total_sales_m DESC;""",
    },
    {
        "id": "q04", "title": "Top publishers by sales and market share",
        "concepts": "4-table JOIN, GROUP BY, HAVING, scalar subquery, LEFT JOIN",
        "purpose": "Rank publishers with at least 100M in sales, showing their portfolio size, market share and average critic score.",
        "sql": """SELECT pub.publisher_name,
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
LIMIT 10;""",
    },
    {
        "id": "q05", "title": "Platform family sales by region",
        "concepts": "3-table JOIN, GROUP BY, regional share calculation",
        "purpose": "Show which platform families dominate each region - especially how differently Japan behaves.",
        "sql": """SELECT pl.platform_family,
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
ORDER BY total_sales_m DESC;""",
    },
    {
        "id": "q06", "title": "Critic vs user reception by sales tier",
        "concepts": "GROUP BY, HAVING, LEFT JOIN, conditional aggregates",
        "purpose": "Test whether blockbusters are rated differently from niche titles by critics and players (tiers with at least 50 releases).",
        "sql": """SELECT g.sales_tier,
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
ORDER BY avg_sales_m DESC;""",
    },
    {
        "id": "q07", "title": "Annual sales trend 2000-2016 with year-over-year change",
        "concepts": "JOIN, GROUP BY, CTE, window function LAG()",
        "purpose": "Track how the retail console market rose to 2008 and then declined.",
        "sql": """WITH yearly AS (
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
ORDER BY release_year;""",
    },
    {
        "id": "q08", "title": "Critically acclaimed but low-selling games",
        "concepts": "6-table JOIN, WHERE filters, ORDER BY two keys, LIMIT",
        "purpose": "Find high-quality titles (critic score >= 85) that sold under 0.5M - potential hidden gems or marketing failures.",
        "sql": """SELECT g.name,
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
LIMIT 15;""",
    },
    {
        "id": "q09", "title": "Top two genres in every platform family",
        "concepts": "CTE, 4-table JOIN, window function RANK() OVER (PARTITION BY)",
        "purpose": "Show how genre leadership differs across the Sony, Nintendo, Microsoft and PC ecosystems.",
        "sql": """WITH family_genre AS (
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
ORDER BY platform_family, genre_rank;""",
    },
    {
        "id": "q10", "title": "SQL data-quality audit: missing scores by platform family",
        "concepts": "LEFT JOIN, conditional SUM, percentage calculation",
        "purpose": "Prove inside SQL that score coverage is uneven across platform families, supporting the Part 5 bias audit.",
        "sql": """SELECT pl.platform_family,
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
ORDER BY games DESC;""",
    },
]


def write_import_csvs(rows):
    platforms = {}
    publishers = {}
    genres = {}
    for d in rows:
        platforms.setdefault((d["Platform"], d["Platform_Family"]), len(platforms) + 1)
        publishers.setdefault(d["Publisher"], len(publishers) + 1)
        genres.setdefault(d["Genre"], len(genres) + 1)

    def dump(name, header, data):
        with open(IMPORT / name, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(data)

    dump("platforms.csv", ["platform_id", "platform_name", "platform_family"],
         [(pid, pname, pfam) for (pname, pfam), pid in sorted(platforms.items(), key=lambda kv: kv[1])])
    dump("publishers.csv", ["publisher_id", "publisher_name"],
         [(pid, pname) for pname, pid in sorted(publishers.items(), key=lambda kv: kv[1])])
    dump("genres.csv", ["genre_id", "genre_name"],
         [(gid, gname) for gname, gid in sorted(genres.items(), key=lambda kv: kv[1])])
    dump("games.csv", ["game_id", "name", "platform_id", "genre_id", "publisher_id", "developer",
                       "year_of_release", "rating", "sales_tier", "review_status"],
         [(d["Game_ID"], d["Name"], platforms[(d["Platform"], d["Platform_Family"])], genres[d["Genre"]],
           publishers[d["Publisher"]], d["Developer"], "" if d["Year_of_Release"] is None else d["Year_of_Release"],
           d["Rating"], d["Sales_Tier"], d["Review_Status"]) for d in rows])
    dump("sales.csv", ["game_id", "na_sales", "eu_sales", "jp_sales", "other_sales", "global_sales"],
         [(d["Game_ID"], d["NA_Sales"], d["EU_Sales"], d["JP_Sales"], d["Other_Sales"], d["Global_Sales"]) for d in rows])
    dump("reviews.csv", ["game_id", "critic_score", "critic_count", "user_score", "user_count"],
         [(d["Game_ID"], "" if d["Critic_Score"] is None else d["Critic_Score"],
           "" if d["Critic_Count"] is None else d["Critic_Count"],
           "" if d["User_Score"] is None else d["User_Score"],
           "" if d["User_Count"] is None else d["User_Count"]) for d in rows])
    return platforms, publishers, genres


def write_sql_files():
    (OUT / "01_schema.sql").write_text(SCHEMA_SQL, encoding="utf-8")
    import_lines = ["-- Optional: import the normalised CSVs with the sqlite3 command-line tool.",
                    "-- Usage (from the 03_SQL folder): sqlite3 video_games.db < 01_schema.sql",
                    "--                                    sqlite3 video_games.db < import_data.sql",
                    ".mode csv", ".headers on", "PRAGMA foreign_keys = ON;"]
    for name, table in [("platforms.csv", "platforms"), ("publishers.csv", "publishers"), ("genres.csv", "genres"),
                        ("games.csv", "games"), ("sales.csv", "sales"), ("reviews.csv", "reviews")]:
        import_lines.append(f".import import_csv/{name} {table}")
    import_lines.append("SELECT 'platforms' AS table_name, COUNT(*) AS rows FROM platforms UNION ALL "
                        "SELECT 'publishers', COUNT(*) FROM publishers UNION ALL SELECT 'genres', COUNT(*) FROM genres UNION ALL "
                        "SELECT 'games', COUNT(*) FROM games UNION ALL SELECT 'sales', COUNT(*) FROM sales UNION ALL "
                        "SELECT 'reviews', COUNT(*) FROM reviews;")
    (OUT / "import_data.sql").write_text("\n".join(import_lines) + "\n", encoding="utf-8")

    lines = ["-- ============================================================================",
             "-- ITT117 Final Project - Part 3: Analytical Queries (SQLite)",
             "-- Database: video_games.db   Run: sqlite3 video_games.db < 02_queries.sql",
             "-- Each query below is executed by scripts/build_database.py and exported to query_outputs/.",
             "-- ============================================================================", ""]
    for q in QUERIES:
        lines += [f"-- {q['id'].upper()} - {q['title']}  [{q['concepts']}]", q["sql"].strip().rstrip(";") + ";", ""]
    (OUT / "02_queries.sql").write_text("\n".join(lines), encoding="utf-8")


def build_database():
    write_clean_csv()
    rows, _ = load_clean()
    write_import_csvs(rows)
    write_sql_files()

    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)

    # Insert from import CSVs so the DB matches the SQL import path exactly.
    int_cols = {"platform_id", "genre_id", "publisher_id", "year_of_release", "critic_score", "critic_count", "user_count"}
    float_cols = {"na_sales", "eu_sales", "jp_sales", "other_sales", "global_sales", "user_score"}
    cur = conn.cursor()
    for name, table in [("platforms.csv", "platforms"), ("publishers.csv", "publishers"), ("genres.csv", "genres"),
                        ("games.csv", "games"), ("sales.csv", "sales"), ("reviews.csv", "reviews")]:
        with open(IMPORT / name, encoding="utf-8", newline="") as fh:
            reader = csv.reader(fh)
            header = next(reader)
            data = []
            for rec in reader:
                converted = []
                for col, v in zip(header, rec):
                    if v == "":
                        converted.append(None)
                    elif col in int_cols:
                        converted.append(int(float(v)))
                    elif col in float_cols:
                        converted.append(float(v))
                    else:
                        converted.append(v)
                data.append(converted)
        placeholders = ",".join("?" for _ in header)
        cur.executemany(f"INSERT INTO {table} ({','.join(header)}) VALUES ({placeholders})", data)
    conn.commit()

    checks = {}
    for t in ["platforms", "publishers", "genres", "games", "sales", "reviews"]:
        checks[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()

    results = {"tables": checks, "fk_errors": len(fk_errors), "queries": []}
    for old in QOUT.glob("q*.csv"):
        old.unlink()
    for q in QUERIES:
        cur = conn.execute(q["sql"])
        cols = [d[0] for d in cur.description]
        out_rows = cur.fetchall()
        slug = re.sub(r"[^a-z0-9]+", "_", q["title"].lower()).strip("_")
        out_path = QOUT / f"{q['id']}_{slug}.csv"
        with open(out_path, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(cols)
            for r in out_rows:
                w.writerow([round(v, 2) if isinstance(v, float) else v for v in r])
        results["queries"].append({
            "id": q["id"], "title": q["title"], "concepts": q["concepts"], "purpose": q["purpose"],
            "sql": q["sql"], "columns": cols, "rows": [[round(v, 2) if isinstance(v, float) else v for v in r] for r in out_rows],
            "csv": out_path.name, "row_count": len(out_rows),
        })
        print(f"{q['id']} {q['title']}: {len(out_rows)} rows -> {out_path.name}")

    conn.close()
    (QOUT / "_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print("tables:", checks, "fk_errors:", len(fk_errors))


if __name__ == "__main__":
    build_database()

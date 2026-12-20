-- ============================================================================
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

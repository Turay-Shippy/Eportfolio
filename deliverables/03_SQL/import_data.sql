-- Optional: import the normalised CSVs with the sqlite3 command-line tool.
-- Usage (from the 03_SQL folder): sqlite3 video_games.db < 01_schema.sql
--                                    sqlite3 video_games.db < import_data.sql
.mode csv
.headers on
PRAGMA foreign_keys = ON;
.import import_csv/platforms.csv platforms
.import import_csv/publishers.csv publishers
.import import_csv/genres.csv genres
.import import_csv/games.csv games
.import import_csv/sales.csv sales
.import import_csv/reviews.csv reviews
SELECT 'platforms' AS table_name, COUNT(*) AS rows FROM platforms UNION ALL SELECT 'publishers', COUNT(*) FROM publishers UNION ALL SELECT 'genres', COUNT(*) FROM genres UNION ALL SELECT 'games', COUNT(*) FROM games UNION ALL SELECT 'sales', COUNT(*) FROM sales UNION ALL SELECT 'reviews', COUNT(*) FROM reviews;

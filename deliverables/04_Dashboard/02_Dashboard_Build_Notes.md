# Dashboard Build Notes

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*

I coded the interactive dashboard myself as a single self-contained HTML file, using HTML for the page structure, CSS for the layout and styling, and plain JavaScript with inline SVG for the charts. No dashboard software was used. `dashboard.html` opens in any modern browser and works offline.

> **At a glance.** The dashboard has five chart types and five filters, and every filter updates every chart and KPI together.


## 1. Files

| File | What it is |
| --- | --- |
| `dashboard.html` | The coded dashboard: HTML, CSS and JavaScript in one offline file. |
| `dashboard_data.csv` | 16,717 rows × 27 columns (the Part 2 clean file) used as the data source. |
| `dashboard_screenshot.png` | High-resolution screenshot of the dashboard at default settings. |
| `01_Executive_Summary.md/.docx` | Top three findings and recommendations drawn from the dashboard. |


## 2. How the dashboard was coded

1. The cleaned data is embedded in `dashboard.html` as a JSON array of 16,717 game records, so the file needs no server or internet connection.
2. A `filtered()` function applies the current filter state (genre, platform family, year range, sales measure) and returns the matching subset of rows.
3. Every KPI card and chart is redrawn from that filtered subset whenever a filter changes, so all views stay in sync.
4. The five charts are drawn as SVG in JavaScript: the year trend line, regional donut, horizontal bars (top 10 games, sales by genre, top publishers), critic score vs sales scatter (log scale) and platform-family stacked bars.
5. Missing scores stay blank and are never treated as zero, matching the cleaning decisions in Part 2.


## 3. Chart types and filters

| Chart type | What it shows |
| --- | --- |
| Area / line | Sales by release year with the 2008 peak (671.8M) annotated. |
| Donut | Regional sales mix (North America, Europe, Japan, Other). |
| Horizontal bars | Top 10 games, sales by genre and top publishers. |
| Scatter (log y-axis) | Critic score vs global sales. |
| Stacked bars | Sales of each platform family split by region. |

**Filters (five):** Genre, Platform family, Year from, Year to and Sales measure (Global / NA / EU / JP / Other). Each filter updates every chart and KPI at once, and a Reset button returns to the defaults.


## 4. Rebuilding the dashboard

`python scripts/build_dashboard.py` reads `data/clean/video_games_clean.csv`, writes `dashboard_data.csv` and `dashboard.html`, and captures `dashboard_screenshot.png` with headless Chrome if it is installed.

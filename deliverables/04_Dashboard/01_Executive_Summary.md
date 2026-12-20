# Executive Summary: Global Video Game Sales and Reception, 1980–2016

*ITT117 Introduction to Data Science and Programming · Final Project Portfolio · Turay Shippy · 20247278 · 15 December 2026*


## 1. Purpose and scope

This summary presents the three most important findings from the cleaned dataset of **16,717 video game releases (1980–2016)** and translates them into recommendations. Sales are retail units in millions; review scores cover only the titles that have them. The analysis answers the four questions defined in Part 1: market performance, regional and genre mix, the link between reception and sales, and data quality.


## 2. The dashboard

The interactive dashboard is delivered as **`dashboard.html`** — a single self-contained file that I coded myself in HTML, CSS and JavaScript. It opens in any modern browser and works offline (no CDN, no install).

| Asset | What it is / where to find it |
| --- | --- |
| `dashboard.html` | Interactive dashboard: 5 chart types (area/line, donut, horizontal bars, scatter, stacked bars), KPI cards and 5 filter controls (Genre, Platform Family, Year From, Year To, Sales measure). |
| `dashboard_screenshot.png` | High-resolution screenshot of the dashboard at default settings (used on the portfolio page). |
| `dashboard_data.csv` | 16,717 rows × 27 columns (the Part 2 clean file); the dashboard is built from this data. |

| Dashboard feature | Detail |
| --- | --- |
| KPI cards | Global sales in view, games in view, average critic score (with scored / unscored counts), top genre in view, top publisher in view. |
| Chart 1 — area/line | Sales by release year with the 2008 peak (671.8M) annotated. |
| Chart 2 — donut | Regional sales mix (North America 49.3%, Europe 27.2%, Japan 14.6%, Other 8.9% at default 1980–2016 view). |
| Chart 3 — horizontal bar | Top 10 games and sales by genre. |
| Chart 4 — scatter (log y-axis) | Critic score vs global sales, r = 0.39, n = 7,983 scored games in the default view. |
| Chart 5 — stacked bar | Sales of each platform family split by region. |
| Interactive filters | Genre, Platform family, Year from, Year to, Sales measure (Global / NA / EU / JP / Other); all charts and KPIs update together. |


---

![Figure 5. The interactive dashboard at default settings (all genres and families, 1980–2016).](dashboard_screenshot.png)
*Figure 5. The interactive dashboard at default settings (all genres and families, 1980–2016).*


---


## 3. Top three findings


### Finding 1 — A small number of titles and publishers capture most of the market

Sales are extremely concentrated. Using the IQR rule on Global_Sales, **1,891 releases (11.3%) sell above 1.085M units, and these titles account for 61.9% of all 8,917.88M sold**. The top ten games alone account for 4.13% (368.04M), led by Wii Sports (82.53M). At publisher level, Nintendo holds 20.1% of global units from 706 releases, and the top ten publishers hold 70.2%. The median title sells just 0.17M. **So what:** unit sales are a hit-driven business; average-based comparisons are dominated by outliers, and the median is the better description of a typical game.


### Finding 2 — Retail sales peaked in 2008 and fell sharply to 2016, but the decline is partly a measurement boundary

Annual retail sales grew from 11.4M (1980) to a peak of **671.8M in 2008** (1,427 releases). By 2012 they had fallen to 355.8M and by 2016 to **130.1M** — an 81% drop from the peak. The shape is clear in the year trend (Q7 in Part 3, chart on the dashboard). **So what:** for retail-era decision makers, the 2008–2010 window was the high point of boxed software; however, two caveats belong beside any 'market decline' claim: 2016 is a partial snapshot (22 December 2016), and digital storefronts, mobile and free-to-play are outside the dataset, so the fall describes physical retail units, not total industry revenue.


### Finding 3 — Scores are only weakly related to sales, and missing review coverage is systematic

Among the 8,137 games with a critic score, the correlation between Critic_Score and Global_Sales is **r = 0.245** (r = 0.395 on a log sales scale) and User_Score is even weaker (r = 0.088). Critics and users agree only moderately with each other (r = 0.581), and their gap depends on commercial tier: Blockbuster titles average 86.8 from critics but 7.38 from users (a +1.30 gap on a 10-point scale), whereas Niche titles show a −0.40 gap. Meanwhile **only 48.7% of games have a critic score, yet those scored games hold 62.9% of all sales** — scored titles average 0.689M vs 0.386M for unscored ones (medians 0.24M vs 0.12M), and 95.1% of 1980–1999 titles are unscored. **So what:** review scores are a quality signal but not a sales forecast; any statement such as 'games with higher scores sell better' must be qualified by the fact that scores exist mainly for bigger, more recent titles.


## 4. Recommendations

1. **Concentrate portfolio bets, but budget like a hit-driven market.** Because ~11% of titles produce ~62% of units, greenlighting should target a small number of high-potential releases per platform family, with marketing spend concentrated on genre/platform combinations with a proven audience: Action and Sports on PlayStation, Platform and Action on Nintendo, Shooter on Xbox, Simulation and Role-Playing on PC (Q3, Q9).
2. **Use review scores as a complement to sales forecasting, not a substitute.** The weak critic–sales correlation (r = 0.245) means pre-release review averages explain only a small share of commercial outcomes. Combine scores with platform family, genre, release window and regional fit; and treat 'Unscored' as its own group rather than assuming low quality.
3. **Plan by region, not just globally.** North America is about half of all retail units, but Japan is 21.8% of Nintendo's sales versus about 1% of Xbox's (Q5). Platform holders and publishers should set channel, localisation and launch timing per region instead of scaling a single global plan.
4. **Do not read the post-2008 decline as the whole industry shrinking without additional data.** Before making investment or exit decisions, complement this retail dataset with digital-store data (Steam, PlayStation Store, Xbox Live, eShop) and audited company revenue. Recommending a full retail-only dashboard to leadership should include this caveat in the footer, as the dashboard does.
5. **Treat data coverage as a first-class metric.** Report scored n and missingness beside every score average (Q10) and flag the 8 rounding rows, the 2 duplicate-flag rows and the 4 post-cutoff years rather than silently excluding them.


## 5. Limitations and next steps

- **Coverage:** retail units only; no digital, mobile, free-to-play or most indie self-published sales; 'Other' regions are 8.9% of units; 51.3% of games lack a critic score and 54.6% a user score.
- **Measurement:** VGChartz figures are third-party estimates in units, not revenue; packaged bundles (e.g. Wii Sports) inflate unit counts; User_Count median is 24, so user averages rest on small, self-selected samples.
- **Timing:** snapshot cut-off 22 December 2016; 2016 is incomplete; 4 rows dated 2017/2020 are excluded from trend calculations.
- **Next steps:** join with digital sales and company financials; repeat the analysis after 2016; weight user scores by User_Count; and, if time allows, extend the dashboard with a regional comparison view.

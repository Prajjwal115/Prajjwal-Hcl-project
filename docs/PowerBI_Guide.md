# Power BI Desktop (`.pbix`) Implementation & DAX Guide

This guide provides click-by-click steps to build the companion Power BI Desktop (`.pbix`) report using the exact same cleaned Star Schema CSVs (`data/clean/`) that power our SQLite database and live GitHub Pages dashboard.

---

## 1. Click-by-Click Data Load & Star Schema Setup
1. Open **Power BI Desktop** -> **Home** -> **Get Data** -> **Text/CSV**.
2. Load the four cleaned tables from `data/clean/`:
   - `movies_clean.csv` (rename query to `fact_movies`)
   - `dim_genre.csv` (rename query to `dim_genre`)
   - `bridge_movie_genre.csv` (rename query to `bridge_movie_genre`)
   - `dim_date.csv` (rename query to `dim_date`)
3. Click **Transform Data** (Power Query Editor) and verify column data types:
   - `budget_usd`, `revenue_usd`, `net_profit_usd`, `roi_pct`, `imdb_rating`, `tmdb_rating`, `weighted_rating` → **Decimal Number**
   - `release_year`, `release_month`, `runtime_min`, `vote_count`, `critic_score`, `budget_imputed_flag`, `zero_revenue_flag` → **Whole Number**
   - `release_date` → **Date**
4. Click **Close & Apply**.
5. Go to **Model View** and verify/create relationships:
   - `dim_date[release_year]` (`1`) ──> `fact_movies[release_year]` (`*`), Single-direction filter.
   - `fact_movies[movie_id]` (`1`) ──> `bridge_movie_genre[movie_id]` (`*`), **Both** cross-filter direction (required so `dim_genre` filters `fact_movies` accurately without double-counting studio totals).
   - `dim_genre[genre_id]` (`1`) ──> `bridge_movie_genre[genre_id]` (`*`), Single-direction filter.
6. **Mark Date Table:** In **Table View**, select `dim_date` (or create a `Calendar` DAX table from `fact_movies[release_date]`) and mark `release_date` / `dim_date` as your primary time dimension under **Table Tools -> Mark as Date Table**.

---

## 2. Core DAX Measures (with 1-Line Explanations)
Create a dedicated `_Measures` table (**Home -> Enter Data**) and add these measures:

```dax
Total Movies = DISTINCTCOUNT(fact_movies[movie_id])
-- Counts unique movies without inflating counts across multi-genre bridge rows.

Total Revenue ($M) = DIVIDE(SUM(fact_movies[revenue_usd]), 1000000, 0)
-- Sums worldwide box-office gross in millions across unique movies in fact_movies.

Total Budget ($M) = DIVIDE(SUM(fact_movies[budget_usd]), 1000000, 0)
-- Sums production budgets in millions across unique movies in fact_movies.

Total Net Profit ($M) = DIVIDE(SUM(fact_movies[net_profit_usd]), 1000000, 0)
-- Computes net box-office profit (Revenue - Budget) in millions.

Portfolio ROI (%) = DIVIDE(SUM(fact_movies[net_profit_usd]), SUM(fact_movies[budget_usd]), 0) * 100
-- Measures overall return on production capital across the filtered selection.

Avg IMDb Rating = AVERAGE(fact_movies[imdb_rating])
-- Calculates mean IMDb audience rating on a 0-10 scale.

Avg Weighted Rating = AVERAGE(fact_movies[weighted_rating])
-- Calculates mean composite rating (0.6 IMDb + 0.4 TMDB).

Zero Revenue Movies = SUM(fact_movies[zero_revenue_flag])
-- Counts releases with zero or unreported theatrical box-office revenue.
```

---

## 3. Recommended 3-Page `.pbix` Report Layout
- **Page 1 — Executive Overview:**
  - **KPI Cards (Top Row):** `Total Movies`, `Total Revenue ($M)`, `Total Net Profit ($M)`, `Portfolio ROI (%)`, `Avg IMDb Rating`.
  - **Visuals:** Line & Clustered Column Chart (`release_year` vs `Total Revenue ($M)` & `Total Net Profit ($M)`); Horizontal Bar Chart (Top 10 `title` by `Total Net Profit ($M)`).
  - **Slicers:** `dim_genre[genre_name]`, `dim_date[release_year]`, `fact_movies[language]`, `fact_movies[mpaa_rating]`.
- **Page 2 — Genre & Rating Deep Dive:**
  - **Visuals:** Clustered Bar Chart (`dim_genre[genre_name]` vs `Total Revenue ($M)` and `Avg IMDb Rating`); Scatter Plot (`Avg Weighted Rating` vs `Total Net Profit ($M)` sized by `Total Budget ($M)`).
  - **Drill-Through:** Configure a **Movie Detail** drill-through page on `fact_movies[title]` showing individual genres, budget imputation flag, and ROI.
- **Page 3 — Data Quality & Budget Risk:**
  - **Visuals:** Matrix of Budget Tiers vs. `Zero Revenue Movies` and unprofitable movie counts; Table visual linking `data/clean/data_quality_log.csv` for live audit transparency.
- **Formatting Tips:** Use Navy (`#1F4E78`) for primary revenue series, Teal (`#0F766E`) for net profit, Amber (`#D97706`) for rating highlights, and subtle gray (`#E2E8F0`) gridlines for clean readability.

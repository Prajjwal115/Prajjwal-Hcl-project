# Project Synopsis: Movie Ratings and Box-Office Analysis

**Project No.:** 22  
**Domain:** Sports and Entertainment  
**Institution:** ABES Engineering College — 2nd Year B.Tech Data Analyst Project (HCL Tech Submission)  

---

## 1. Problem Statement
Film studios, streaming platforms, and distributors invest tens of millions of dollars per title without a unified analytical workflow connecting critical audience ratings (IMDb/TMDB) to net theatrical profitability (`Revenue - Budget`). Raw entertainment datasets frequently suffer from missing or zero production budgets, unreported or zero box-office revenues, duplicate movie IDs, and pipe/comma-delimited multi-genre strings (e.g., `"Action|Adventure|Sci-Fi"`) that distort genre-level averages and double-count studio totals when naively exploded. This project builds an auditable Python, SQL, and interactive dashboard pipeline to clean, reconcile, and visualize movie ratings alongside commercial box-office performance.

---

## 2. Measurable Objectives & KPI Definitions
1. **Unify Metadata & Ratings:** Merge raw movie metadata and ratings datasets cleanly while quarantining orphan records and logging 100% of cleaning rules in `data/clean/data_quality_log.csv`.
2. **Eliminate Multi-Genre Double Counting:** Normalize multi-genre strings into a Star Schema (`fact_movies`, `dim_genre`, `bridge_movie_genre`, `dim_date`) so studio totals never double-count while per-genre aggregates remain exact.
3. **Achieve 100% Python-SQL-Dashboard Parity:** Reconcile studio totals and manually verify `Action`, `Drama`, and `Comedy` averages across Pandas, SQLite/Oracle SQL, and the live web dashboard.
4. **Deliver Executive Profitability Insights:** Rank Top 10 movies by Net Profit (`Revenue - Budget`), evaluate Return on Investment (`ROI %`), and diagnose loss-making budget tiers.

### Core KPI Definitions
| KPI Name | Formula / Definition | Grain / Source Table |
|---|---|---|
| **Total Movies Analyzed** | `COUNT(DISTINCT movie_id)` | `fact_movies` |
| **Total Box-Office Revenue** | `SUM(revenue_usd)` | `fact_movies` (no double-count) |
| **Net Profit (USD)** | `revenue_usd - budget_usd` | `fact_movies` |
| **Return on Investment (ROI %)** | `((revenue_usd - budget_usd) / budget_usd) * 100` | `fact_movies` |
| **Weighted Rating** | `(0.6 * imdb_rating) + (0.4 * tmdb_rating)` | `fact_movies` |
| **Genre Average Rating & Revenue** | `AVG(imdb_rating)`, `SUM(revenue_usd)` via `bridge_movie_genre` | `fact_movies` ⋈ `bridge_movie_genre` ⋈ `dim_genre` |
| **YoY Revenue Growth (%)** | `((Rev_t - Rev_{t-1}) / Rev_{t-1}) * 100` via `LAG()` | `fact_movies` ⋈ `dim_date` |

---

## 3. Scope (In-Scope & Out-of-Scope)
- **In-Scope:**
  - Deterministic generation (`seed=42`) of raw IMDb/TMDB-style metadata and ratings CSVs with injected anomalies.
  - Automated Pandas cleaning, imputation, multi-genre normalization, and `data_quality_log.csv` auditing.
  - Star-schema DDL (`SQLite` + `Oracle` notes) and 7 analytical queries (`JOIN`, `GROUP BY`, `CASE`, `LAG()`).
  - Automated test suite (`tests/test_pipeline.py`), executed Jupyter Notebook (`notebooks/Analysis.ipynb`), static PNG charts, PowerPoint deck (`.pptx`), Power BI guide, and a live GitHub Pages interactive dashboard (`index.html`).
- **Out-of-Scope:**
  - Real-time web scraping of live IMDb/TMDB APIs requiring paid API keys.
  - Predictive machine learning box-office forecasting models or streaming subscriber retention telemetry.

---

## 4. Data Source & Verification Approach
- **Sources:** `data/raw/movies_metadata_raw.csv` and `data/raw/movie_ratings_raw.csv` (reproducible IMDb/TMDB-style datasets generated with fixed `seed=42`).
- **Verification Approach:** Reconcile raw vs. clean row counts, quarantine unmatched orphan ratings, run automated parity checks (`tests/test_pipeline.py`), and manually verify average IMDb rating and revenue for **Action**, **Drama**, and **Comedy** in `reports/genre_verification_log.csv`.

---

## 5. Tools & Technology Stack
- **Data Engineering & Analysis:** Python 3.14, `pandas`, `numpy`, `matplotlib`, `seaborn`, Jupyter Notebook (`nbformat`, `nbclient`)
- **Database & SQL:** SQLite 3 (local execution) & Oracle Database 19c/21c (compatible DDL/DML notes)
- **BI & Visualization:** HTML5 / CSS3 / Vanilla JS + Chart.js 4.4 (GitHub Pages Live Dashboard), Power BI Desktop (`.pbix` Star Schema & DAX guide), `python-pptx`
- **Version Control & Hosting:** Git, GitHub, GitHub Pages (`github.io`)

---

## 6. Deliverables
1. `docs/01_Synopsis.md`, `docs/02_SRS.md`, `docs/03_Report.md`, `docs/Data_Dictionary.md` & `.csv`, `docs/PowerBI_Guide.md`
2. `src/01_generate_data.py` through `src/04_analysis_charts.py`
3. `sql/schema.sql`, `sql/queries.sql`, `sql/er_diagram.md`
4. `tests/test_pipeline.py` & `reports/test_results.csv`
5. `notebooks/Analysis.ipynb` (fully executed with Markdown explanations)
6. `presentation/Movie_Ratings_Box_Office_Analysis.pptx` (10-slide executive deck)
7. Live Interactive Dashboard (`index.html`, `css/style.css`, `js/app.js`, `data/dashboard_data.json`)

---

## 7. 6-Week Execution Plan
| Week | Phase | Key Activities | Primary Output |
|---|---|---|---|
| **Week 1** | Problem Definition & Design | Finalize problem statement, KPI formulas, and SRS | `docs/01_Synopsis.md`, `docs/02_SRS.md` |
| **Week 2** | Dataset & Data Dictionary | Generate raw IMDb/TMDB CSVs (`seed=42`) and document schema | `src/01_generate_data.py`, `docs/Data_Dictionary.*` |
| **Week 3** | Data Cleaning & Normalization | Handle missing budgets, zero revenues, duplicates, multi-genres | `src/02_clean_data.py`, `data/clean/*.csv` |
| **Week 4** | Star Schema & SQL Analytics | Build SQLite/Oracle DDL, ER diagram, and 7 SQL queries | `sql/schema.sql`, `sql/queries.sql`, `src/03_load_sql.py` |
| **Week 5** | EDA, Notebook & Testing | Generate PNG charts, execute notebook, run PASS/FAIL test suite | `notebooks/Analysis.ipynb`, `tests/test_pipeline.py` |
| **Week 6** | Dashboard, PPT & Final Report | Build GitHub Pages dashboard, Power BI guide, PPTX, final report | `index.html`, `.pptx`, `docs/03_Report.md`, `README.md` |

---

## 8. Expected Outcome
An end-to-end, industry-grade analytics portfolio project demonstrating clean data modeling, zero-hallucination verification, cross-tool parity across Python/SQL/Web BI, and clear executive storytelling for ABES Engineering College and HCL Tech evaluation.

# Movie Ratings and Box-Office Analysis (Project No. 22)

**ABES Engineering College** — 2nd Year B.Tech Data Analyst Project (HCL Tech Submission)  
**Domain:** Sports and Entertainment  

[![Live Dashboard](https://img.shields.io/badge/GitHub%20Pages-Live%20Dashboard-1f4e78?style=flat-square)](https://prajjwal115.github.io/Prajjwal-Hcl-project/)
[![Pipeline Tests](https://img.shields.io/badge/Pipeline%20Tests-7%2F7%20PASS-15803d?style=flat-square)](reports/test_results.csv)
[![SQL Parity](https://img.shields.io/badge/Python%20%3D%20SQL%20Parity-100%25-0f766e?style=flat-square)](reports/genre_verification_log.csv)

---

## 1. Problem Statement

Studios and streaming platforms often analyze audience ratings and box-office revenue in disconnected tables. Naive splitting of multi-genre strings (e.g., `"Action|Adventure|Sci-Fi"`) double-counts studio revenue, while missing or zero budgets distort ROI metrics.

This project builds an end-to-end **Python**, **SQLite/Oracle SQL Star Schema**, **automated test suite**, and **live GitHub Pages dashboard** to reconcile movie ratings, production budgets, and net profitability (`Revenue - Budget`) with 100% cross-tool accuracy.

---

## 2. Key Computed Results (Verified Parity)

### Portfolio Summary

| Metric | Value | Notes |
| :--- | :--- | :--- |
| **Catalog Scope** | 1,200 unique movies (2005–2025) | 12 normalized genres, 2,347 movie-genre bridge links |
| **Total Box-Office Revenue** | **$231,381,049,773.72** ($231.38B) | 100% identical in Python & SQL ($0.00 diff) |
| **Total Production Budget** | **$75,259,557,993.73** ($75.26B) | Includes 76 imputed missing/zero budgets |
| **Total Net Profit** | **$156,121,491,779.99** ($156.12B) | 207.44% portfolio ROI |
| **Average IMDb Rating** | **6.93 / 10** | 91.58% of releases profitable (1,099 / 1,200) |
| **#1 Most Profitable Movie** | **The Hidden Horizon: Returns** (`MOV-0373`) | 2020, Sci-Fi — **$1,878.09M** Net Profit (586.90% ROI, IMDb 7.1) |

### Category Leaders

| Category | Winner | Key Figures |
| :--- | :--- | :--- |
| **Top Genre by Revenue** | **Sci-Fi** | $53.75B across 191 films (avg IMDb 7.04) |
| **Top Genre by Rating** | **Drama** | 7.17 avg IMDb across 204 films ($27.56B revenue) |
| **Top Genre by Average ROI** | **Animation** | 222.39% avg ROI across 184 films |

### Manual Genre Reconciliation (Python vs. SQL)

| Genre | Films | Avg IMDb | Total Revenue | Status |
| :--- | :---: | :---: | :---: | :---: |
| **Action** | 190 | 6.81 | $40.02B | PASS (0.00 delta) |
| **Drama** | 204 | 7.17 | $27.56B | PASS (0.00 delta) |
| **Comedy** | 196 | 6.71 | $24.95B | PASS (0.00 delta) |

### Data Quality & Testing Audit

- **Edge Cases Handled (`data/clean/data_quality_log.csv`):** 76 imputed missing/zero budgets, 51 zero-revenue releases, 18 metadata duplicates removed, 14 rating duplicates removed, and 8 orphan ratings quarantined.
- **Automated Test Suite (`tests/test_pipeline.py`):** **7 / 7 PASS** (logged in [`reports/test_results.csv`](reports/test_results.csv)).

---

## 3. Repository Structure

```text
movie-ratings-box-office-analysis/
├── index.html                        # Root entry point for GitHub Pages (github.io)
├── css/style.css                     # Minimalistically optimistic UI styling
├── js/app.js                         # Dynamic Chart.js visuals, slicers & KPI engine
├── data/
│   ├── raw/                          # movies_metadata_raw.csv, movie_ratings_raw.csv
│   ├── clean/                        # movies_clean.csv, dim_genre.csv, bridge_movie_genre.csv, dim_date.csv, data_quality_log.csv
│   ├── movies_analytics.db           # Populated SQLite Star Schema database
│   └── dashboard_data.json           # Pre-computed & filterable JSON for GitHub Pages
├── notebooks/Analysis.ipynb          # Executed Jupyter Notebook with Markdown explanations
├── src/
│   ├── 01_generate_data.py           # Fixed-seed (42) raw data generator with dirty test cases
│   ├── 02_clean_data.py              # Deterministic cleaner + data_quality_log.csv auditor
│   ├── 03_load_sql.py                # SQLite loader & 7 SQL query CSV exporter
│   ├── 04_analysis_charts.py         # KPI computation, PNG charts & dashboard_data.json export
│   └── build_notebook.py             # Generates & executes notebooks/Analysis.ipynb
├── sql/
│   ├── schema.sql                    # Star schema DDL (SQLite + Oracle compatibility notes)
│   ├── queries.sql                   # 7 business SQL queries (JOIN, GROUP BY, CASE, LAG)
│   └── er_diagram.md                 # Mermaid.js ER diagram + draw.io guide
├── tests/test_pipeline.py            # 7 automated PASS/FAIL data & parity tests
├── docs/
│   ├── 01_Synopsis.md                # Problem statement, KPIs & 6-week plan
│   ├── 02_SRS.md                     # FR1..FR10, NFR1..NFR6, Acceptance Criteria & Repo URLs
│   ├── 03_Report.md                  # Comprehensive final technical report
│   ├── Data_Dictionary.md & .csv     # Full raw & star-schema column definitions
│   └── PowerBI_Guide.md              # Click-by-click Power BI .pbix & DAX guide
├── presentation/
│   ├── generate_ppt.py               # python-pptx executive deck builder
│   └── Movie_Ratings_Box_Office_Analysis.pptx
├── reports/
│   ├── kpis.json                     # Verified KPI summary JSON
│   ├── test_results.csv              # Automated test suite results
│   ├── genre_verification_log.csv    # Manual Action/Drama/Comedy reconciliation log
│   ├── sql_results/                  # CSV outputs for Q1..Q7
│   └── charts/                       # 4 high-resolution PNG charts
└── requirements.txt
```

---

## 4. How to Run in 5 Steps

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Generate raw data and clean into Star Schema:**
   ```bash
   python src/01_generate_data.py
   python src/02_clean_data.py
   ```

3. **Load SQLite database and execute all 7 SQL queries:**
   ```bash
   python src/03_load_sql.py
   ```

4. **Run analysis, charts, automated tests, notebook, and presentation builder:**
   ```bash
   python src/04_analysis_charts.py
   python tests/test_pipeline.py
   python src/build_notebook.py
   python presentation/generate_ppt.py
   ```

5. **Preview the live interactive dashboard locally:**
   ```bash
   python -m http.server 8000
   ```
   Open `http://localhost:8000` in your browser, or push to GitHub and enable **Settings → Pages → Deploy from `main` / root**.

---

## 5. Data Source & Key Assumptions

- **Data Source:** Synthetic IMDb/TMDB-style raw CSV datasets (`data/raw/movies_metadata_raw.csv` and `data/raw/movie_ratings_raw.csv`) generated deterministically with `SEED = 42`.
- **No Double Counting:** Studio totals aggregate over unique `movie_id` rows in `fact_movies` (`movies_clean.csv`).
- **Genre Normalization:** Genre aggregates join `fact_movies` through `bridge_movie_genre` and `dim_genre`.
- **Imputation & Flagging:**
  - Missing, zero, or negative budgets (76 rows) are imputed using the primary-genre median valid budget and flagged (`budget_imputed_flag = 1`).
  - Missing or zero revenues (51 rows) are standardized to `0.0` and flagged (`zero_revenue_flag = 1`).

---

## 6. AI Usage & Verification Statement

AI assistance was used to accelerate boilerplate scaffolding for Python ETL scripts, SQL DDL/queries, dashboard UI styling, and documentation formatting. Every metric, table, chart, SQL output, notebook execution, PowerPoint slide, and test assertion was **executed locally in Python/SQLite** and verified against `tests/test_pipeline.py` (7/7 PASS) and `reports/genre_verification_log.csv` (0.00 Python-vs-SQL delta) with zero fabricated numbers.

---

## 7. Demo & Submission Links

- **GitHub Repository:** `https://github.com/<username>/movie-ratings-box-office-analysis`
- **Live GitHub Pages Dashboard:** `https://<username>.github.io/movie-ratings-box-office-analysis/`
- **Executive Presentation:** [`presentation/Movie_Ratings_Box_Office_Analysis.pptx`](presentation/Movie_Ratings_Box_Office_Analysis.pptx)
- **Executed Notebook:** [`notebooks/Analysis.ipynb`](notebooks/Analysis.ipynb)

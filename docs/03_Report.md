# Final Project Report: Movie Ratings and Box-Office Analysis

**Project No.:** 22  
**Domain:** Sports and Entertainment  
**Institution:** ABES Engineering College — 2nd Year B.Tech Data Analyst Project (HCL Tech Submission)  
**GitHub Repository:** `https://github.com/<username>/movie-ratings-box-office-analysis`  
**Live Interactive Dashboard:** `https://<username>.github.io/movie-ratings-box-office-analysis/`  

---

## 1. Abstract
This report documents the end-to-end design, engineering, verification, and business insights of Project No. 22 (**Movie Ratings and Box-Office Analysis**). Using a reproducible IMDb/TMDB-style dataset (`seed=42`) spanning `1,200` unique films released between `2005` and `2025`, we resolve multi-genre normalization, missing production budgets, zero box-office revenues, and duplicate/orphan records through a deterministic Python ETL pipeline and a 4-table Star Schema (`fact_movies`, `dim_genre`, `bridge_movie_genre`, `dim_date`). Across `1,200` movies, total studio box-office revenue reached **\$231.38B** against **\$75.26B** in production budgets, generating **\$156.12B** in net profit (**207.44%** portfolio ROI) with an average IMDb rating of **6.93**. All metrics reconcile at **100% parity** (`$0.00` discrepancy) across Python Pandas, SQLite/Oracle SQL views, automated tests (`7/7 PASS`), an executed Jupyter Notebook, a 10-slide PowerPoint deck, and a live GitHub Pages dashboard.

---

## 2. Problem Statement
Entertainment studios and streaming executives face three analytical blind spots when evaluating film slates:
1. **Fragmented Data Sources:** Audience ratings (`movie_ratings_raw.csv`) and financial metadata (`movies_metadata_raw.csv`) reside in separate tables with duplicate keys and unmatched orphan rows.
2. **Multi-Genre Double Counting:** Films tagged with multiple genres (e.g., `"Action|Adventure|Sci-Fi"`) inflate total studio revenue if naively exploded inside a flat table.
3. **Dirty Financial Edge Cases:** Missing or zero budgets (`0`, `<0`, `NaN`) cause division-by-zero ROI failures, while zero/missing revenues distort aggregate sums if left as nulls.

---

## 3. Data and Cleaning Audit Log
Raw data generation (`src/01_generate_data.py`, `seed=42`) produced **1,218** metadata rows and **1,222** rating rows. Cleaning (`src/02_clean_data.py`) reconciled these into **1,200** clean `fact_movies` rows, **12** normalized genres (`dim_genre`), **2,347** movie-genre links (`bridge_movie_genre`), and **21** year records (`dim_date`) with **zero silent drops**.

| Data Issue Detected | Deterministic Rule Applied | Rows Affected |
|---|---|---:|
| Duplicate `movie_id` in metadata | Removed exact duplicate `movie_id` records keeping the first deterministic entry. | 18 |
| Duplicate `movie_id` in ratings | Removed duplicate `movie_id` rating rows keeping the first deterministic entry. | 14 |
| Orphan ratings without matching `movie_id` | Quarantined unmatched rating rows into `orphan_ratings_log.csv` prior to inner join. | 8 |
| Leading/trailing whitespace in movie titles | Stripped leading and trailing whitespace from all movie titles. | 51 |
| Inconsistent casing/whitespace in `language` | Trimmed whitespace and standardized language names to Title Case. | 51 |
| Inconsistent casing in `audience_sentiment` | Standardized `audience_sentiment` labels to Title Case (`Positive`/`Mixed`/`Negative`). | 45 |
| Mixed date formats or missing `release_date` | Parsed `DD/MM/YYYY` and missing dates into ISO `YYYY-MM-DD` (defaulting missing to June 15 of `release_year`). | 135 |
| Mixed multi-genre delimiters and casing | Normalized pipe/comma delimiters and casing into canonical `genres_list` and exploded into `bridge_movie_genre`. | 327 |
| Missing or non-positive `runtime_min` | Imputed missing or `<=0` runtime values with the median valid runtime across movies. | 16 |
| Missing, zero, or negative `budget_usd` | Flagged `budget_imputed_flag=1` and imputed invalid budgets using the `primary_genre` median valid budget. | 76 |
| Zero, negative, or missing `revenue_usd` | Standardized `NaN`/negative revenues to `0.0` and set `zero_revenue_flag=1` for reconciliation without null sums. | 51 |
| Out-of-range (`>10` or `<0`) or missing `imdb_rating` | Replaced invalid or missing IMDb ratings with the `primary_genre` median valid rating. | 29 |
| Missing or out-of-range `tmdb_rating` | Filled missing TMDB ratings using the cleaned IMDb rating for the same movie. | 22 |
| Negative or missing `vote_count` | Imputed negative or missing vote counts with the median valid vote count. | 14 |
| Missing or invalid `critic_score` | Imputed missing critic scores as `imdb_rating * 10`. | 28 |

---

## 4. System Design & Star Schema Architecture
To guarantee accurate studio-level sums and multi-genre aggregations simultaneously, the warehouse implements a Kimball Star Schema (`sql/schema.sql`, `sql/er_diagram.md`):
- **`fact_movies` (`1,200` rows):** Strict grain of 1 row per unique `movie_id`. Stores cleaned financials (`budget_usd`, `revenue_usd`, `net_profit_usd`, `roi_pct`), ratings (`imdb_rating`, `tmdb_rating`, `weighted_rating`), and quality flags (`budget_imputed_flag`, `zero_revenue_flag`).
- **`dim_genre` (`12` rows):** Canonical genre lookup (`GEN-01` .. `GEN-12`).
- **`bridge_movie_genre` (`2,347` rows):** Many-to-many bridge linking `fact_movies` and `dim_genre` (`is_primary_genre` indicator).
- **`dim_date` (`21` rows):** Release year (`2005–2025`), decade, and industry era labels.

---

## 5. Implementation Summary
1. **Python ETL & Charts (`src/01`–`04`):** Deterministic generation, cleaning, SQLite loading, KPI computation (`reports/kpis.json`), 4 high-resolution PNG charts (`reports/charts/`), and `data/dashboard_data.json`.
2. **SQL Analytics (`sql/queries.sql`):** 7 analytical queries using `JOIN`, `GROUP BY`, `CASE`, and `LAG() OVER (ORDER BY release_year)` executed via `src/03_load_sql.py` into `reports/sql_results/`. Oracle 19c/21c differences are documented inline.
3. **Interactive Web Dashboard (`index.html`, `css/style.css`, `js/app.js`):** Responsive Chart.js dashboard with dynamic slicers (Genre, Year Range, Language, MPAA, Title Search), Movie Explorer, and SQL/Data Quality Audit tab, ready for GitHub Pages (`github.io`).
4. **Power BI & Executive Deliverables:** `docs/PowerBI_Guide.md` (Star Schema + DAX), executed `notebooks/Analysis.ipynb`, and 10-slide `presentation/Movie_Ratings_Box_Office_Analysis.pptx`.

---

## 6. Results & Verification Tables

### 6.1 Portfolio-Level KPIs (Fact Grain — No Double-Counting)
| Metric | Computed Value |
|---|---:|
| **Total Unique Movies** | 1,200 (`2005–2025`) |
| **Total Production Budget** | \$75,259,557,993.73 (`$75.26B`) |
| **Total Box-Office Revenue (Python & SQL)** | \$231,381,049,773.72 (`$231.38B`) |
| **Total Net Profit (`Revenue - Budget`)** | \$156,121,491,779.99 (`$156.12B`) |
| **Overall Portfolio ROI / Avg Movie ROI** | 207.44% / 193.56% |
| **Average IMDb / Weighted Rating** | 6.93 / 6.93 |
| **Profitable Movies** | 1,099 / 1,200 (91.58%) |
| **Peak Box-Office Year** | 2024 (`$16.18B` revenue, 61 releases, `+50.98%` YoY) |

### 6.2 Manual Genre Verification Log (`Action`, `Drama`, `Comedy`)
| Genre | Movies (Py / SQL) | Py Avg IMDb | SQL Avg IMDb | Py Total Revenue (USD) | SQL Total Revenue (USD) | Delta | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| **Action** | 190 / 190 | 6.81 | 6.81 | \$40,024,739,808.61 | \$40,024,739,808.61 | \$0.00 | **PASS** |
| **Drama** | 204 / 204 | 7.17 | 7.17 | \$27,561,757,135.40 | \$27,561,757,135.40 | \$0.00 | **PASS** |
| **Comedy** | 196 / 196 | 6.71 | 6.71 | \$24,953,010,713.94 | \$24,953,010,713.94 | \$0.00 | **PASS** |

### 6.3 Top 10 Movies by Net Profit (`Revenue - Budget`)
| Rank | Movie ID | Title | Year | Genres | Budget (\$M) | Revenue (\$M) | Net Profit (\$M) | ROI (%) | IMDb |
|---:|---|---|---:|---|---:|---:|---:|---:|---:|
| 1 | `MOV-0373` | The Hidden Horizon: Returns | 2020 | `Sci-Fi` | 320.00 | 2,198.09 | **1,878.09** | 586.90% | 7.1 |
| 2 | `MOV-0910` | The Quantum Solstice: II | 2017 | `Action` | 244.51 | 1,990.38 | **1,745.87** | 714.02% | 8.0 |
| 3 | `MOV-0028` | The Secret Paradox | 2005 | `Sci-Fi\|Thriller` | 243.40 | 1,928.96 | **1,685.56** | 692.50% | 8.3 |
| 4 | `MOV-0614` | Savage Paradox: Aftermath | 2006 | `Action\|Adventure\|Romance` | 156.49 | 1,732.60 | **1,576.11** | 1,007.17% | 7.9 |
| 5 | `MOV-0163` | The Golden Protocol | 2024 | `Fantasy\|Romance\|Comedy` | 241.58 | 1,778.78 | **1,537.20** | 636.31% | 8.3 |
| 6 | `MOV-0958` | The Phantom Matrix: Origins | 2017 | `Animation\|Thriller` | 320.00 | 1,830.75 | **1,510.75** | 472.11% | 8.4 |
| 7 | `MOV-0346` | The Final Mirage: Unbound | 2025 | `Animation\|Romance` | 169.62 | 1,652.53 | **1,482.91** | 874.27% | 8.0 |
| 8 | `MOV-0595` | The Fallen Matrix | 2022 | `Sci-Fi\|Mystery` | 320.00 | 1,760.02 | **1,440.02** | 450.01% | 8.3 |
| 9 | `MOV-0841` | The Silent Drift | 2024 | `Fantasy` | 241.63 | 1,603.31 | **1,361.68** | 563.54% | 6.1 |
| 10 | `MOV-0575` | Bright Echo: Unbound | 2022 | `Animation\|Thriller` | 245.69 | 1,503.05 | **1,257.36** | 511.77% | 7.8 |

---

## 7. Insights and Recommendations
1. **Quality Strongly Drives Commercial Return (SQL Q5):** Acclaimed films (`weighted_rating >= 8.0`, `145` titles) averaged **\$255.62M** in net profit and **326.96% ROI**, compared to just **\$19.84M** net profit and **44.74% ROI** for below-average films (`<5.5`, `65` titles). *Recommendation:* Enforce script and test-screening quality gates targeting `7.0+` IMDb before greenlighting tentpole budgets.
2. **Genre Specialization: Scale vs. Capital Efficiency (SQL Q2):** **Sci-Fi** leads gross genre revenue (**\$53.75B** across `191` films), **Drama** leads audience acclaim (**7.17** avg IMDb across `204` films), and **Animation** achieves the highest average ROI (**222.39%** across `184` films). *Recommendation:* Blend `Animation` or `Adventure` (`219.75%` ROI) with `Sci-Fi` world-building for balanced risk-adjusted returns.
3. **Mid-Budget Exposure & Zero-Revenue Risk (SQL Q6):** Out of `101` unprofitable/zero-profit films (`8.42%`), `50` occurred in the **Mid-Budget (\$20M–\$60M)** tier (`570` films, including `25` zero-revenue releases). *Recommendation:* Audit distribution pipelines for mid-budget releases to prevent unreported or zero-theatrical write-offs.

---

## 8. Testing & Quality Assurance
Executed `tests/test_pipeline.py` against the cleaned CSVs and SQLite database (`reports/test_results.csv`):
- **TC01 (No Duplicate Primary Keys):** PASS (`fact=0, genre=0, date=0, bridge=0`)
- **TC02 (No Missing Required Fields):** PASS (`null_fact=0, null_genre=0, null_bridge=0`)
- **TC03 (Valid Value Ranges & Profit Formula):** PASS (`bad_imdb=0, bad_tmdb=0, bad_budget=0, bad_rev=0, max_profit_delta=0.0000`)
- **TC04 (Python Total Equals SQL Total):** PASS (`py_rev=231,381,049,773.72` vs `sql_rev=231,381,049,773.72`; `count=1200`)
- **TC05 (Referential & Foreign Key Integrity):** PASS (`0` orphan years or bridge keys)
- **TC06 (Multi-Genre Bridge Parity — Action):** PASS (`190` movies, `revenue_diff=0.00`)
- **TC07 (Edge Cases & Quality Log Populated):** PASS (`76` imputed budgets, `51` zero-revenue films, `15` logged rules)

---

## 9. Limitations
1. The dataset is synthetically generated (`seed=42`) to model IMDb/TMDB distributions and dirty-data edge cases rather than live proprietary studio accounting ledgers.
2. Revenue reflects worldwide theatrical gross without marketing (P&A) spend or post-theatrical streaming licensing windows.
3. Imputing `76` missing/zero budgets using primary-genre medians preserves full catalog coverage, though true indie outlier budgets may vary.

---

## 10. Conclusion
Project No. 22 delivers a complete, reproducible, and auditable analytics solution for **Movie Ratings and Box-Office Analysis**. By resolving multi-genre relationships via `bridge_movie_genre`, enforcing strict zero-silent-drop auditing, verifying 100% Python-to-SQL parity, and publishing an interactive GitHub Pages dashboard alongside Power BI, Jupyter, and PowerPoint artifacts, all project objectives and HCL Tech acceptance criteria are fully met.

---

## 11. References
1. Kimball, R., & Ross, M. *The Data Warehouse Toolkit* (Many-to-Many Bridge Table Pattern).
2. SQLite 3 & Oracle Database 19c SQL Language Reference (`CASE`, `LAG()` Window Functions, Foreign Keys).
3. Chart.js v4.4 Documentation (`https://www.chartjs.org/`).
4. ABES Engineering College & HCL Tech B.Tech 2nd Year Data Analyst Project Prompt Pack.

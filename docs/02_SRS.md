# Software Requirements Specification (SRS)
**Project No.:** 22 — Movie Ratings and Box-Office Analysis  
**Institution:** ABES Engineering College — 2nd Year B.Tech Data Analyst Project (HCL Tech Submission)  
**Version:** 1.0  

---

## 1. Deployment & Repository Links
- **GitHub Repository Link:** `https://github.com/<username>/movie-ratings-box-office-analysis`
- **Live GitHub Pages Dashboard Link:** `https://<username>.github.io/movie-ratings-box-office-analysis/`

*(Replace `<username>` with your GitHub handle after pushing the repository and enabling GitHub Pages from the `main` branch root `/`.)*

---

## 2. Introduction
### 2.1 Purpose
This Software Requirements Specification defines the functional, non-functional, data, and acceptance requirements for the **Movie Ratings and Box-Office Analysis** platform. It serves as the engineering contract for data generation, ETL cleaning, relational Star Schema warehousing, SQL analytics, automated verification, and interactive browser visualization.

### 2.2 Scope
The system ingests two raw CSV tables (`movies_metadata_raw.csv` and `movie_ratings_raw.csv`), resolves missing budgets, zero revenues, duplicate IDs, and multi-genre delimiters, loads a normalized Star Schema database, executes 7 analytical SQL queries, verifies parity via automated tests, and serves an interactive static web dashboard ready for GitHub Pages.

---

## 3. Overall Description
### 3.1 Target Users
1. **Studio / Content Executives:** Evaluate genre profitability, top-performing films, and budget-tier loss risks.
2. **Data Analysts & Faculty Evaluators (ABESEC / HCL Tech):** Audit cleaning logs, SQL queries, Python-vs-SQL parity, and test suite outputs.
3. **BI Developers:** Use the cleaned star-schema CSVs and Power BI guide to build `.pbix` executive reports.

### 3.2 Assumptions
- Raw datasets are reproducibly generated with `SEED = 42` in `src/01_generate_data.py` representing 2005–2025 theatrical releases in USD.
- Studio-wide totals are always computed on unique `movie_id` rows in `fact_movies` to eliminate multi-genre double counting.
- Missing/zero budgets are imputed using the primary genre median valid budget and explicitly flagged (`budget_imputed_flag = 1`).
- Missing/zero revenues are standardized to `0.0` and flagged (`zero_revenue_flag = 1`) so SQL `SUM()` and Python `sum()` reconcile identically.

### 3.3 Constraints
- Must run locally with standard Python (`pandas`, `numpy`, `sqlite3`, `matplotlib`, `seaborn`, `python-pptx`, `nbformat`, `nbclient`) and zero paid external APIs.
- Live web dashboard (`index.html`) must run purely client-side on GitHub Pages without requiring a backend server.

---

## 4. Functional Requirements
| ID | Requirement Description | Priority |
|---|---|---|
| **FR1** | Generate reproducible (`seed=42`) raw metadata and ratings CSV files containing realistic dirty-data edge cases (missing/zero budgets, zero/NaN revenues, pipe/comma multi-genres, duplicates, orphans). | High |
| **FR2** | Clean and merge raw datasets in Python without silently dropping rows; log every rule and `rows_affected` count to `data/clean/data_quality_log.csv`. | High |
| **FR3** | Normalize multi-genre strings (e.g., `"Action\|Adventure\|Sci-Fi"`) into `dim_genre.csv` and `bridge_movie_genre.csv` while keeping `fact_movies` (`movies_clean.csv`) at 1 row per `movie_id`. | High |
| **FR4** | Define and populate a Star Schema SQLite database (`sql/schema.sql`, `src/03_load_sql.py`) with Primary Keys, Foreign Keys, `CHECK` constraints, and Oracle SQL compatibility notes. | High |
| **FR5** | Execute 7 analytical SQL queries (`sql/queries.sql`) utilizing `JOIN`, `GROUP BY`, `CASE` expressions, and `LAG()` window functions, exporting results to CSV. | High |
| **FR6** | Compute studio KPIs (`reports/kpis.json`), Top 10 movies by Net Profit (`Revenue - Budget`), 4 high-resolution PNG charts (`reports/charts/`), and `data/dashboard_data.json`. | High |
| **FR7** | Manually verify average IMDb rating and revenue for `Action`, `Drama`, and `Comedy` across Python and SQL in `reports/genre_verification_log.csv`. | High |
| **FR8** | Provide an interactive GitHub Pages dashboard (`index.html`, `css/style.css`, `js/app.js`) with live slicers (Genre, Year range, Language, MPAA, Search), KPI tiles, 4 Chart.js visuals, Movie Explorer, and Audit tab. | High |
| **FR9** | Execute automated tests (`tests/test_pipeline.py`) checking duplicate keys, nulls, ranges, Python-vs-SQL parity, and FK integrity, writing `reports/test_results.csv`. | High |
| **FR10** | Build and execute `notebooks/Analysis.ipynb` (Markdown explanation before every code cell) and generate a 10-slide presentation (`presentation/Movie_Ratings_Box_Office_Analysis.pptx`). | Medium |

---

## 5. Non-Functional Requirements
| ID | Category | Requirement | How Measured |
|---|---|---|---|
| **NFR1** | **Accuracy & Parity** | Studio revenue, budget, profit, and genre aggregates must match 100% between Python, SQL, and Dashboard. | `tests/test_pipeline.py` TC04 & TC06 (`delta < $0.05`) |
| **NFR2** | **Reproducibility** | Re-running the pipeline from `01_generate_data.py` must yield identical datasets and KPIs. | Fixed `SEED = 42` deterministic outputs |
| **NFR3** | **Data Traceability** | Zero silent row drops during cleaning; all anomalies accounted for. | Sum of `data_quality_log.csv` + `orphan_ratings_log.csv` + `reconciliation_summary.json` |
| **NFR4** | **Referential Integrity** | 100% of foreign keys in `fact_movies` and `bridge_movie_genre` must resolve to dimension tables. | SQLite `PRAGMA foreign_keys = ON` + TC05 (`0` orphans) |
| **NFR5** | **Performance** | Client-side dashboard must load and filter 1,200+ movies smoothly in modern browsers. | Static `data/dashboard_data.json` (<500 KB) & <100 ms filter re-render |
| **NFR6** | **Portability** | SQL scripts must execute cleanly on SQLite 3 and document exact syntax adaptations for Oracle 19c/21c. | Inline Oracle comments in `sql/schema.sql` & `sql/queries.sql` |

---

## 6. Data Requirements
- **Raw Tables:** `movies_metadata_raw.csv` (10 columns), `movie_ratings_raw.csv` (7 columns).
- **Clean Star Schema:**
  - `movies_clean.csv` (`fact_movies`, 23 columns, 1 row per `movie_id`)
  - `dim_genre.csv` (2 columns: `genre_id`, `genre_name`)
  - `bridge_movie_genre.csv` (3 columns: `movie_id`, `genre_id`, `is_primary_genre`)
  - `dim_date.csv` (3 columns: `release_year`, `decade`, `era_label`)

---

## 7. Measurable Acceptance Criteria
1. **AC1 (Genre & Revenue Parity):** Genre-level rating and revenue aggregates match 100% across Python Pandas, SQLite SQL views, and the live GitHub Pages dashboard (`Action`, `Drama`, `Comedy` verified in `reports/genre_verification_log.csv`).
2. **AC2 (Multi-Genre Documentation & Bridge):** Multi-genre normalization via `bridge_movie_genre` is explicitly documented and implemented so studio totals never double-count.
3. **AC3 (Top 10 Net Profit):** Top 10 movies by Net Profit (`revenue_usd - budget_usd`) are computed accurately and rendered in SQL (`q03_top10_profit_movies.csv`), PNG chart, PowerPoint deck, and live web table.
4. **AC4 (Automated Verification):** All 7 test cases in `tests/test_pipeline.py` report `PASS` in `reports/test_results.csv`.

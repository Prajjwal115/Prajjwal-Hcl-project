# Data Dictionary — Movie Ratings & Box-Office Analysis

> Also exported in tabular CSV format at [`docs/Data_Dictionary.csv`](Data_Dictionary.csv) for direct import into Excel or Power BI documentation.

---

## 1. Raw Tables (`data/raw/`)

### 1.1 `movies_metadata_raw.csv`
| Column | Type | Description | Example / Cleaning Rule |
|---|---|---|---|
| `movie_id` | TEXT | Unique movie identifier (contains duplicate rows in raw) | `MOV-0001`; deduplicated keeping first sorted occurrence |
| `title` | TEXT | Movie title (may have leading/trailing spaces) | `"  The Silent Horizon  "` → trimmed via `.str.strip()` |
| `release_date` | TEXT | Mixed `YYYY-MM-DD`, `DD/MM/YYYY`, or `NULL` | Parsed to ISO `YYYY-MM-DD`; missing set to `{year}-06-15` |
| `release_year` | INTEGER | Theatrical release year (`2005–2025`) | `2019` |
| `genres_raw` | TEXT | Pipe (`\|`) or comma (`,`) delimited genres with mixed case | `"Action\|Adventure\|Sci-Fi"` → split & normalized |
| `language` | TEXT | Primary language (inconsistent casing/spaces) | `" english "` → `"English"` |
| `mpaa_rating` | TEXT | Age classification (`G`, `PG`, `PG-13`, `R`) | `PG-13` |
| `runtime_min` | REAL | Duration in minutes (`<=0` or `NaN` anomalies injected) | Invalid values imputed with median valid runtime |
| `budget_usd` | REAL | Production budget in USD (`0`, `<0`, or `NaN` injected) | Imputed with primary-genre median budget (`budget_imputed_flag=1`) |
| `revenue_usd` | REAL | Box-office gross in USD (`0`, `<0`, or `NaN` injected) | `NaN`/`<0` standardized to `0.0` (`zero_revenue_flag=1`) |

### 1.2 `movie_ratings_raw.csv`
| Column | Type | Description | Example / Cleaning Rule |
|---|---|---|---|
| `rating_id` | TEXT | Unique rating record identifier | `RAT-0001` |
| `movie_id` | TEXT | Foreign key to metadata (includes duplicates & orphans) | Deduplicated; orphan IDs quarantined to `orphan_ratings_log.csv` |
| `imdb_rating` | REAL | IMDb rating (`0–10`; outliers `>10` or `NaN` injected) | Replaced with primary-genre median valid rating |
| `tmdb_rating` | REAL | TMDB rating (`0–10`; occasional `NaN`) | Missing values filled with cleaned `imdb_rating` |
| `vote_count` | REAL | Total audience votes (negative values injected) | Negative/missing imputed with median valid votes |
| `critic_score` | REAL | Critic score (`0–100`; occasional `NaN`) | Missing filled as `round(imdb_rating * 10)` |
| `audience_sentiment` | TEXT | Sentiment class (`Positive`, `Mixed`, `Negative`) | Normalized to Title Case |

---

## 2. Clean Star Schema Tables (`data/clean/`)

### 2.1 `fact_movies` (`movies_clean.csv`)
| Column | Type | Key / Constraint | Description |
|---|---|---|---|
| `movie_id` | TEXT | `PK` | Unique movie ID (strictly 1 row per movie) |
| `title` | TEXT | `NOT NULL` | Cleaned movie title |
| `release_date` | TEXT | `NOT NULL` | ISO `YYYY-MM-DD` date |
| `release_year` | INTEGER | `FK -> dim_date` | Release year |
| `release_month` | INTEGER | `CHECK (1..12)` | Release month |
| `primary_genre` | TEXT | `NOT NULL` | Primary genre (first listed) |
| `genres_list` | TEXT | `NOT NULL` | Canonical pipe-separated genres |
| `genre_count` | INTEGER | `CHECK (>=1)` | Count of distinct genres |
| `language` | TEXT | `NOT NULL` | Standardized language |
| `mpaa_rating` | TEXT | `NOT NULL` | MPAA classification |
| `runtime_min` | INTEGER | `CHECK (>0)` | Cleaned runtime in minutes |
| `budget_usd` | REAL | `CHECK (>0)` | Cleaned production budget (USD) |
| `revenue_usd` | REAL | `CHECK (>=0)` | Cleaned worldwide revenue (USD) |
| `net_profit_usd` | REAL | Derived | `revenue_usd - budget_usd` |
| `roi_pct` | REAL | Derived | `((revenue_usd - budget_usd) / budget_usd) * 100` |
| `imdb_rating` | REAL | `CHECK (0..10)` | Cleaned IMDb rating |
| `tmdb_rating` | REAL | `CHECK (0..10)` | Cleaned TMDB rating |
| `weighted_rating` | REAL | Derived | `0.6 * imdb_rating + 0.4 * tmdb_rating` |
| `vote_count` | INTEGER | `CHECK (>=0)` | Audience vote count |
| `critic_score` | INTEGER | `CHECK (0..100)` | Critic score |
| `audience_sentiment` | TEXT | `NOT NULL` | `Positive` / `Mixed` / `Negative` |
| `budget_imputed_flag` | INTEGER | `CHECK IN (0,1)` | `1` if budget was imputed |
| `zero_revenue_flag` | INTEGER | `CHECK IN (0,1)` | `1` if `revenue_usd == 0.0` |

### 2.2 `dim_genre` (`dim_genre.csv`)
| Column | Type | Key | Description |
|---|---|---|---|
| `genre_id` | TEXT | `PK` | Surrogate genre key (`GEN-01` .. `GEN-12`) |
| `genre_name` | TEXT | `UNIQUE` | Normalized genre name (`Action`, `Adventure`, ..., `Thriller`) |

### 2.3 `bridge_movie_genre` (`bridge_movie_genre.csv`)
| Column | Type | Key | Description |
|---|---|---|---|
| `movie_id` | TEXT | `PK, FK -> fact_movies` | Movie identifier |
| `genre_id` | TEXT | `PK, FK -> dim_genre` | Genre identifier |
| `is_primary_genre` | INTEGER | `CHECK IN (0,1)` | `1` if first-listed genre; `0` otherwise |

### 2.4 `dim_date` (`dim_date.csv`)
| Column | Type | Key | Description |
|---|---|---|---|
| `release_year` | INTEGER | `PK` | Four-digit year (`2005–2025`) |
| `decade` | TEXT | `NOT NULL` | Decade label (`2000s`, `2010s`, `2020s`) |
| `era_label` | TEXT | `NOT NULL` | Distribution era classification |

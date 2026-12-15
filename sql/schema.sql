-- ============================================================================
-- Star Schema DDL: Movie Ratings & Box-Office Analysis (Project No. 22)
-- Target Engine: SQLite 3 (with explicit Oracle Database 19c/21c notes)
-- ============================================================================
-- ORACLE DIFFERENCES SUMMARY:
--   1. Replace TEXT with VARCHAR2(N) (e.g., VARCHAR2(20), VARCHAR2(255)).
--   2. Replace INTEGER with NUMBER(10) and REAL with NUMBER(14,2) / NUMBER(6,2).
--   3. Replace release_date TEXT with DATE (loaded via TO_DATE(..., 'YYYY-MM-DD')).
--   4. SQLite PRAGMA foreign_keys = ON; is not used in Oracle (FKs enforced natively).
--   5. Views use CREATE OR REPLACE VIEW in Oracle instead of DROP/CREATE VIEW.
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP VIEW IF EXISTS vw_yearly_box_office;
DROP VIEW IF EXISTS vw_genre_performance;
DROP TABLE IF EXISTS bridge_movie_genre;
DROP TABLE IF EXISTS fact_movies;
DROP TABLE IF EXISTS dim_genre;
DROP TABLE IF EXISTS dim_date;

-- 1. Dimension Table: Release Year / Era (dim_date)
-- Oracle: release_year NUMBER(4) PRIMARY KEY, decade VARCHAR2(10) NOT NULL, era_label VARCHAR2(60) NOT NULL
CREATE TABLE dim_date (
    release_year INTEGER PRIMARY KEY CHECK (release_year BETWEEN 1900 AND 2100),
    decade       TEXT NOT NULL,
    era_label    TEXT NOT NULL
);

-- 2. Dimension Table: Normalized Genres (dim_genre)
-- Oracle: genre_id VARCHAR2(10) PRIMARY KEY, genre_name VARCHAR2(50) NOT NULL UNIQUE
CREATE TABLE dim_genre (
    genre_id   TEXT PRIMARY KEY,
    genre_name TEXT NOT NULL UNIQUE
);

-- 3. Fact Table: Movies & Box-Office Performance (fact_movies)
-- Grain: 1 row per unique movie_id (prevents double-counting studio revenue across multi-genre tags)
-- Oracle: movie_id VARCHAR2(15) PRIMARY KEY, title VARCHAR2(255) NOT NULL, release_date DATE NOT NULL,
--         budget_usd NUMBER(14,2), revenue_usd NUMBER(14,2), net_profit_usd NUMBER(14,2),
--         roi_pct NUMBER(10,2), imdb_rating NUMBER(4,1), tmdb_rating NUMBER(4,1), weighted_rating NUMBER(4,2)
CREATE TABLE fact_movies (
    movie_id            TEXT PRIMARY KEY,
    title               TEXT NOT NULL,
    release_date        TEXT NOT NULL,
    release_year        INTEGER NOT NULL,
    release_month       INTEGER NOT NULL CHECK (release_month BETWEEN 1 AND 12),
    primary_genre       TEXT NOT NULL,
    genres_list         TEXT NOT NULL,
    genre_count         INTEGER NOT NULL CHECK (genre_count >= 1),
    language            TEXT NOT NULL,
    mpaa_rating         TEXT NOT NULL,
    runtime_min         INTEGER NOT NULL CHECK (runtime_min > 0),
    budget_usd          REAL NOT NULL CHECK (budget_usd > 0),
    revenue_usd         REAL NOT NULL CHECK (revenue_usd >= 0),
    net_profit_usd      REAL NOT NULL,
    roi_pct             REAL NOT NULL,
    imdb_rating         REAL NOT NULL CHECK (imdb_rating BETWEEN 0.0 AND 10.0),
    tmdb_rating         REAL NOT NULL CHECK (tmdb_rating BETWEEN 0.0 AND 10.0),
    weighted_rating     REAL NOT NULL CHECK (weighted_rating BETWEEN 0.0 AND 10.0),
    vote_count          INTEGER NOT NULL CHECK (vote_count >= 0),
    critic_score        INTEGER NOT NULL CHECK (critic_score BETWEEN 0 AND 100),
    audience_sentiment  TEXT NOT NULL,
    budget_imputed_flag INTEGER NOT NULL CHECK (budget_imputed_flag IN (0, 1)),
    zero_revenue_flag   INTEGER NOT NULL CHECK (zero_revenue_flag IN (0, 1)),
    FOREIGN KEY (release_year) REFERENCES dim_date (release_year)
);

-- 4. Bridge Table: Many-to-Many Movie <-> Genre Mapping (bridge_movie_genre)
-- Resolves multi-genre attributes (e.g. "Action|Adventure|Sci-Fi") in 3NF/Star Schema
-- Oracle: movie_id VARCHAR2(15), genre_id VARCHAR2(10), is_primary_genre NUMBER(1)
CREATE TABLE bridge_movie_genre (
    movie_id         TEXT NOT NULL,
    genre_id         TEXT NOT NULL,
    is_primary_genre INTEGER NOT NULL CHECK (is_primary_genre IN (0, 1)),
    PRIMARY KEY (movie_id, genre_id),
    FOREIGN KEY (movie_id) REFERENCES fact_movies (movie_id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES dim_genre (genre_id) ON DELETE CASCADE
);

-- Helpful Indexes for Query Performance
CREATE INDEX idx_fact_movies_year ON fact_movies (release_year);
CREATE INDEX idx_fact_movies_primary_genre ON fact_movies (primary_genre);
CREATE INDEX idx_bridge_genre_id ON bridge_movie_genre (genre_id);

-- 5. Analytical Views (Oracle: CREATE OR REPLACE VIEW ...)
CREATE VIEW vw_genre_performance AS
SELECT
    dg.genre_id,
    dg.genre_name,
    COUNT(DISTINCT fm.movie_id) AS movie_count,
    ROUND(AVG(fm.imdb_rating), 2) AS avg_imdb_rating,
    ROUND(AVG(fm.weighted_rating), 2) AS avg_weighted_rating,
    ROUND(SUM(fm.budget_usd), 2) AS total_budget_usd,
    ROUND(SUM(fm.revenue_usd), 2) AS total_revenue_usd,
    ROUND(AVG(fm.revenue_usd), 2) AS avg_revenue_usd,
    ROUND(SUM(fm.net_profit_usd), 2) AS total_net_profit_usd,
    ROUND(AVG(fm.roi_pct), 2) AS avg_roi_pct
FROM dim_genre dg
JOIN bridge_movie_genre bmg ON dg.genre_id = bmg.genre_id
JOIN fact_movies fm ON bmg.movie_id = fm.movie_id
GROUP BY dg.genre_id, dg.genre_name;

CREATE VIEW vw_yearly_box_office AS
SELECT
    dd.release_year,
    dd.decade,
    dd.era_label,
    COUNT(fm.movie_id) AS movie_count,
    ROUND(SUM(fm.budget_usd), 2) AS total_budget_usd,
    ROUND(SUM(fm.revenue_usd), 2) AS total_revenue_usd,
    ROUND(SUM(fm.net_profit_usd), 2) AS total_net_profit_usd,
    ROUND(AVG(fm.imdb_rating), 2) AS avg_imdb_rating
FROM dim_date dd
JOIN fact_movies fm ON dd.release_year = fm.release_year
GROUP BY dd.release_year, dd.decade, dd.era_label;

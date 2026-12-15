-- ============================================================================
-- Analytical SQL Queries (7 Business Questions)
-- Uses: JOIN, GROUP BY, CASE expressions, and LAG() window function
-- Compatible with SQLite 3.25+ and Oracle Database 12c+ (see Oracle notes)
-- ============================================================================

-- [Q1] Studio-Wide KPI Reconciliation Summary (No Multi-Genre Double-Counting)
-- Oracle Difference: Use FROM fact_movies; identical in Oracle SQL.
SELECT
    COUNT(movie_id) AS total_movies,
    ROUND(SUM(budget_usd), 2) AS total_budget_usd,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
    ROUND(SUM(net_profit_usd), 2) AS total_net_profit_usd,
    ROUND(AVG(imdb_rating), 2) AS avg_imdb_rating,
    ROUND(AVG(weighted_rating), 2) AS avg_weighted_rating,
    ROUND(AVG(roi_pct), 2) AS avg_roi_pct,
    SUM(budget_imputed_flag) AS imputed_budget_movies,
    SUM(zero_revenue_flag) AS zero_revenue_movies
FROM fact_movies;

-- [Q2] Genre-Level Rating & Box-Office Performance via Bridge Table JOIN
-- Oracle Difference: Identical ANSI JOIN + GROUP BY syntax in Oracle.
SELECT
    dg.genre_name,
    COUNT(DISTINCT fm.movie_id) AS movie_count,
    ROUND(AVG(fm.imdb_rating), 2) AS avg_imdb_rating,
    ROUND(AVG(fm.tmdb_rating), 2) AS avg_tmdb_rating,
    ROUND(AVG(fm.weighted_rating), 2) AS avg_weighted_rating,
    ROUND(SUM(fm.revenue_usd), 2) AS total_revenue_usd,
    ROUND(AVG(fm.revenue_usd), 2) AS avg_revenue_usd,
    ROUND(SUM(fm.net_profit_usd), 2) AS total_net_profit_usd,
    ROUND(AVG(fm.net_profit_usd), 2) AS avg_net_profit_usd,
    ROUND(AVG(fm.roi_pct), 2) AS avg_roi_pct
FROM dim_genre dg
JOIN bridge_movie_genre bmg ON dg.genre_id = bmg.genre_id
JOIN fact_movies fm ON bmg.movie_id = fm.movie_id
GROUP BY dg.genre_name
ORDER BY total_revenue_usd DESC;

-- [Q3] Top 10 Movies by Net Profit (Revenue - Budget)
-- Oracle Difference: Replace LIMIT 10 with FETCH FIRST 10 ROWS ONLY (Oracle 12c+).
SELECT
    movie_id,
    title,
    release_year,
    primary_genre,
    genres_list,
    language,
    ROUND(budget_usd, 2) AS budget_usd,
    ROUND(revenue_usd, 2) AS revenue_usd,
    ROUND(net_profit_usd, 2) AS net_profit_usd,
    ROUND(roi_pct, 2) AS roi_pct,
    imdb_rating,
    weighted_rating
FROM fact_movies
ORDER BY net_profit_usd DESC
LIMIT 10;

-- [Q4] Year-over-Year Box-Office Revenue & Growth Trend using LAG() Window Function
-- Oracle Difference: Replace NULLIF(..., 0) behavior or keep identical; LAG() OVER (ORDER BY ...) is identical in Oracle.
WITH yearly_totals AS (
    SELECT
        dd.release_year,
        dd.era_label,
        COUNT(fm.movie_id) AS movie_count,
        ROUND(SUM(fm.revenue_usd), 2) AS total_revenue_usd,
        ROUND(SUM(fm.net_profit_usd), 2) AS total_net_profit_usd,
        ROUND(AVG(fm.imdb_rating), 2) AS avg_imdb_rating
    FROM dim_date dd
    JOIN fact_movies fm ON dd.release_year = fm.release_year
    GROUP BY dd.release_year, dd.era_label
)
SELECT
    release_year,
    era_label,
    movie_count,
    total_revenue_usd,
    total_net_profit_usd,
    avg_imdb_rating,
    LAG(total_revenue_usd) OVER (ORDER BY release_year) AS prev_year_revenue_usd,
    ROUND(total_revenue_usd - LAG(total_revenue_usd) OVER (ORDER BY release_year), 2) AS yoy_revenue_delta_usd,
    ROUND(
        ((total_revenue_usd - LAG(total_revenue_usd) OVER (ORDER BY release_year))
        / NULLIF(LAG(total_revenue_usd) OVER (ORDER BY release_year), 0)) * 100.0,
        2
    ) AS yoy_revenue_growth_pct
FROM yearly_totals
ORDER BY release_year;

-- [Q5] Rating Tier vs. Commercial Return using CASE Expression
-- Oracle Difference: CASE expression and GROUP BY alias/expression work identically; in Oracle group by the CASE expression itself.
SELECT
    CASE
        WHEN weighted_rating >= 8.0 THEN 'Acclaimed (8.0+)'
        WHEN weighted_rating >= 7.0 THEN 'Strong (7.0-7.9)'
        WHEN weighted_rating >= 5.5 THEN 'Average (5.5-6.9)'
        ELSE 'Below Average (<5.5)'
    END AS rating_tier,
    COUNT(movie_id) AS movie_count,
    ROUND(AVG(budget_usd), 2) AS avg_budget_usd,
    ROUND(AVG(revenue_usd), 2) AS avg_revenue_usd,
    ROUND(AVG(net_profit_usd), 2) AS avg_net_profit_usd,
    ROUND(AVG(roi_pct), 2) AS avg_roi_pct
FROM fact_movies
GROUP BY
    CASE
        WHEN weighted_rating >= 8.0 THEN 'Acclaimed (8.0+)'
        WHEN weighted_rating >= 7.0 THEN 'Strong (7.0-7.9)'
        WHEN weighted_rating >= 5.5 THEN 'Average (5.5-6.9)'
        ELSE 'Below Average (<5.5)'
    END
ORDER BY avg_net_profit_usd DESC;

-- [Q6] Production Budget Tier & Financial Loss / Zero-Revenue Risk (CASE + GROUP BY)
-- Oracle Difference: Identical CASE expression in Oracle SQL.
SELECT
    CASE
        WHEN budget_usd < 20000000 THEN '1. Indie (<$20M)'
        WHEN budget_usd < 60000000 THEN '2. Mid-Budget ($20M-$60M)'
        WHEN budget_usd < 120000000 THEN '3. Tentpole ($60M-$120M)'
        ELSE '4. Blockbuster ($120M+)'
    END AS budget_tier,
    COUNT(movie_id) AS movie_count,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
    ROUND(SUM(net_profit_usd), 2) AS total_net_profit_usd,
    ROUND(AVG(roi_pct), 2) AS avg_roi_pct,
    ROUND(AVG(imdb_rating), 2) AS avg_imdb_rating,
    SUM(CASE WHEN net_profit_usd < 0 THEN 1 ELSE 0 END) AS unprofitable_movies,
    SUM(zero_revenue_flag) AS zero_revenue_movies
FROM fact_movies
GROUP BY
    CASE
        WHEN budget_usd < 20000000 THEN '1. Indie (<$20M)'
        WHEN budget_usd < 60000000 THEN '2. Mid-Budget ($20M-$60M)'
        WHEN budget_usd < 120000000 THEN '3. Tentpole ($60M-$120M)'
        ELSE '4. Blockbuster ($120M+)'
    END
ORDER BY budget_tier;

-- [Q7] Language & MPAA Rating Box-Office Performance Breakdown
-- Oracle Difference: Identical ANSI GROUP BY + HAVING syntax in Oracle SQL.
SELECT
    language,
    mpaa_rating,
    COUNT(movie_id) AS movie_count,
    ROUND(AVG(imdb_rating), 2) AS avg_imdb_rating,
    ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
    ROUND(AVG(net_profit_usd), 2) AS avg_net_profit_usd,
    ROUND(AVG(roi_pct), 2) AS avg_roi_pct
FROM fact_movies
GROUP BY language, mpaa_rating
HAVING COUNT(movie_id) >= 5
ORDER BY total_revenue_usd DESC;

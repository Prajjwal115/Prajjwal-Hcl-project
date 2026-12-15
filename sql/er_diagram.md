# Star Schema & Entity-Relationship Diagram

## 1. Architectural Design & Multi-Genre Normalization
Because a single movie frequently carries multiple genres (e.g., `"Action|Adventure|Sci-Fi"`), storing genres directly as a delimited string inside `fact_movies` prevents accurate SQL aggregation, while duplicating `fact_movies` rows per genre would **double-count total studio revenue, budget, and profit**.

To solve this cleanly in accordance with Third Normal Form (3NF) and Kimball Star Schema best practices:
- **`fact_movies`** maintains a strict grain of **1 row per unique `movie_id`**. All studio-wide KPIs (`Total Revenue`, `Total Budget`, `Total Net Profit`, `Top 10 Movies`) are computed directly from `fact_movies` with zero double-counting.
- **`dim_genre`** stores the canonical lookup table of distinct genres (`genre_id`, `genre_name`).
- **`bridge_movie_genre`** resolves the many-to-many relationship (`fact_movies` 1:N `bridge_movie_genre` N:1 `dim_genre`) so per-genre ratings, counts, and box-office aggregates sum accurately across every film tagged with that genre.
- **`dim_date`** provides the temporal hierarchy (`release_year`, `decade`, `era_label`) for year-over-year window analysis (`LAG()`) and Power BI time-intelligence slicers.

---

## 2. Mermaid.js ER / Star-Schema Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_MOVIES : "release_year (1:N)"
    FACT_MOVIES ||--|{ BRIDGE_MOVIE_GENRE : "movie_id (1:N)"
    DIM_GENRE ||--o{ BRIDGE_MOVIE_GENRE : "genre_id (1:N)"

    DIM_DATE {
        int release_year PK
        string decade
        string era_label
    }

    DIM_GENRE {
        string genre_id PK
        string genre_name UK
    }

    FACT_MOVIES {
        string movie_id PK
        string title
        string release_date
        int release_year FK
        int release_month
        string primary_genre
        string genres_list
        int genre_count
        string language
        string mpaa_rating
        int runtime_min
        float budget_usd
        float revenue_usd
        float net_profit_usd
        float roi_pct
        float imdb_rating
        float tmdb_rating
        float weighted_rating
        int vote_count
        int critic_score
        string audience_sentiment
        int budget_imputed_flag
        int zero_revenue_flag
    }

    BRIDGE_MOVIE_GENRE {
        string movie_id PK,FK
        string genre_id PK,FK
        int is_primary_genre
    }
```

---

## 3. Step-by-Step Instructions to Draw in `draw.io` (diagrams.net)
1. Open [app.diagrams.net](https://app.diagrams.net/) and choose **Create New Diagram -> Blank Diagram**.
2. Enable the **Entity Relation** shape library (bottom-left `+ More Shapes` -> check **Entity Relation**).
3. Drag four **Table** entities onto the canvas arranged in a star/bridge layout:
   - **Center:** `fact_movies` (highlight header in Navy `#1F4E78` with white bold text).
   - **Left:** `dim_date` (header in Teal `#0F766E`).
   - **Right-Center:** `bridge_movie_genre` (header in Amber `#B45309`).
   - **Far Right:** `dim_genre` (header in Teal `#0F766E`).
4. Populate the columns in each table, marking `PK`, `FK`, and `UK` in the left key column.
5. Connect the entities using Crow's Foot notation connectors:
   - `dim_date.release_year` (`1`) ---> `fact_movies.release_year` (`0..N`)
   - `fact_movies.movie_id` (`1`) ---> `bridge_movie_genre.movie_id` (`1..N`)
   - `dim_genre.genre_id` (`1`) ---> `bridge_movie_genre.genre_id` (`0..N`)
6. Add a small annotation callout box noting: *"Bridge table enables multi-genre aggregation without double-counting studio totals in fact_movies."*
7. Export as **PNG (300 DPI)** and **PDF** for inclusion in the project submission folder.

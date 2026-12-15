"""
03_load_sql.py
Creates the SQLite star-schema database from sql/schema.sql,
loads the cleaned CSVs (dim_date, dim_genre, fact_movies, bridge_movie_genre),
executes all 7 analytical queries from sql/queries.sql, and exports each result
to reports/sql_results/q01_*.csv .. q07_*.csv.
"""

import re
import sqlite3
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
SQL_DIR = BASE_DIR / "sql"
DB_PATH = BASE_DIR / "data" / "movies_analytics.db"
RESULTS_DIR = BASE_DIR / "reports" / "sql_results"

QUERY_FILENAMES = [
    "q01_studio_kpis.csv",
    "q02_genre_aggregates.csv",
    "q03_top10_profit_movies.csv",
    "q04_yearly_yoy_lag.csv",
    "q05_rating_tier_case.csv",
    "q06_budget_tier_risk.csv",
    "q07_language_mpaa_performance.csv",
]


def load_and_query() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        schema_sql = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        # Load dimension tables first, then fact, then bridge (respecting FK constraints)
        df_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
        df_genre = pd.read_csv(CLEAN_DIR / "dim_genre.csv")
        df_fact = pd.read_csv(CLEAN_DIR / "movies_clean.csv")
        df_bridge = pd.read_csv(CLEAN_DIR / "bridge_movie_genre.csv")

        df_date.to_sql("dim_date", conn, if_exists="append", index=False)
        df_genre.to_sql("dim_genre", conn, if_exists="append", index=False)
        df_fact.to_sql("fact_movies", conn, if_exists="append", index=False)
        df_bridge.to_sql("bridge_movie_genre", conn, if_exists="append", index=False)
        conn.commit()

        print(f"[03_load_sql] Loaded SQLite DB -> {DB_PATH}")
        print(
            f"[03_load_sql] Row counts: dim_date={len(df_date)}, dim_genre={len(df_genre)}, "
            f"fact_movies={len(df_fact)}, bridge_movie_genre={len(df_bridge)}"
        )

        # Parse and run each query from sql/queries.sql
        raw_queries = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
        # Split on -- [Q1], -- [Q2], ... blocks
        blocks = re.split(r"(?=-- \[Q\d+\])", raw_queries)
        sql_blocks = [b.strip() for b in blocks if re.search(r"-- \[Q\d+\]", b)]

        if len(sql_blocks) != len(QUERY_FILENAMES):
            raise ValueError(f"Expected {len(QUERY_FILENAMES)} queries in queries.sql, found {len(sql_blocks)}")

        for block, fname in zip(sql_blocks, QUERY_FILENAMES):
            # Strip leading comment lines, keep clean SQL statement ending before ';'
            lines = [ln for ln in block.splitlines() if not ln.strip().startswith("--")]
            stmt = "\n".join(lines).strip().rstrip(";")
            df_res = pd.read_sql_query(stmt, conn)
            out_path = RESULTS_DIR / fname
            df_res.to_csv(out_path, index=False)
            print(f"[03_load_sql] Executed & saved {fname} ({len(df_res)} rows)")
    finally:
        conn.close()


if __name__ == "__main__":
    load_and_query()

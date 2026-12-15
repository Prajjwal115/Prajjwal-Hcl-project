"""
tests/test_pipeline.py
Automated Data Quality & Cross-Tool Parity Test Suite (P15).
Checks:
  1. No duplicate primary keys in fact_movies, dim_genre, dim_date, bridge_movie_genre
  2. No missing required fields across clean tables
  3. Valid value ranges (ratings 0-10, budget > 0, revenue >= 0, profit == revenue - budget)
  4. Python total equals SQL total (revenue, budget, profit, and movie count)
  5. Every fact & bridge row has matching dimension/parent rows (foreign key integrity)
  6. Multi-genre handling & explicit edge-case verification (missing budgets imputed, zero revenue tracked)
Prints PASS/FAIL per test case and writes reports/test_results.csv.
"""

import sqlite3
import sys
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "movies_analytics.db"
REPORTS_DIR = BASE_DIR / "reports"


def run_tests() -> int:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results = []

    def record(test_id: str, test_name: str, passed: bool, details: str) -> None:
        status = "PASS" if passed else "FAIL"
        results.append({
            "test_id": test_id,
            "test_name": test_name,
            "status": status,
            "details": details,
        })
        print(f"[{status}] {test_id} - {test_name}: {details}")

    df_fact = pd.read_csv(CLEAN_DIR / "movies_clean.csv")
    df_genre = pd.read_csv(CLEAN_DIR / "dim_genre.csv")
    df_bridge = pd.read_csv(CLEAN_DIR / "bridge_movie_genre.csv")
    df_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    df_dq = pd.read_csv(CLEAN_DIR / "data_quality_log.csv")

    # TC01: No duplicate keys
    dup_fact = int(df_fact["movie_id"].duplicated().sum())
    dup_genre = int(df_genre["genre_id"].duplicated().sum())
    dup_date = int(df_date["release_year"].duplicated().sum())
    dup_bridge = int(df_bridge.duplicated(subset=["movie_id", "genre_id"]).sum())
    record(
        "TC01",
        "No Duplicate Primary Keys",
        (dup_fact + dup_genre + dup_date + dup_bridge) == 0,
        f"fact={dup_fact}, genre={dup_genre}, date={dup_date}, bridge={dup_bridge}",
    )

    # TC02: No missing required fields
    req_fact_cols = [
        "movie_id", "title", "release_date", "release_year", "primary_genre",
        "genres_list", "budget_usd", "revenue_usd", "net_profit_usd",
        "imdb_rating", "tmdb_rating", "weighted_rating",
    ]
    null_fact = int(df_fact[req_fact_cols].isna().sum().sum())
    null_genre = int(df_genre.isna().sum().sum())
    null_bridge = int(df_bridge.isna().sum().sum())
    record(
        "TC02",
        "No Missing Required Fields",
        (null_fact + null_genre + null_bridge) == 0,
        f"null_fact={null_fact}, null_genre={null_genre}, null_bridge={null_bridge}",
    )

    # TC03: Valid value ranges & Net Profit arithmetic check
    bad_imdb = int(((df_fact["imdb_rating"] < 0) | (df_fact["imdb_rating"] > 10)).sum())
    bad_tmdb = int(((df_fact["tmdb_rating"] < 0) | (df_fact["tmdb_rating"] > 10)).sum())
    bad_budget = int((df_fact["budget_usd"] <= 0).sum())
    bad_rev = int((df_fact["revenue_usd"] < 0).sum())
    profit_diff = float((df_fact["net_profit_usd"] - (df_fact["revenue_usd"] - df_fact["budget_usd"])).abs().max())
    record(
        "TC03",
        "Valid Value Ranges & Profit Formula",
        bad_imdb == 0 and bad_tmdb == 0 and bad_budget == 0 and bad_rev == 0 and profit_diff < 0.05,
        f"bad_imdb={bad_imdb}, bad_tmdb={bad_tmdb}, bad_budget={bad_budget}, bad_rev={bad_rev}, max_profit_delta={profit_diff:.4f}",
    )

    # TC04: Python total equals SQL total (100% parity)
    conn = sqlite3.connect(DB_PATH)
    sql_tot = pd.read_sql_query(
        """
        SELECT COUNT(*) AS cnt,
               ROUND(SUM(budget_usd), 2) AS sum_budget,
               ROUND(SUM(revenue_usd), 2) AS sum_revenue,
               ROUND(SUM(net_profit_usd), 2) AS sum_profit
        FROM fact_movies
        """,
        conn,
    ).iloc[0]

    py_cnt = len(df_fact)
    py_budget = round(float(df_fact["budget_usd"].sum()), 2)
    py_revenue = round(float(df_fact["revenue_usd"].sum()), 2)
    py_profit = round(float(df_fact["net_profit_usd"].sum()), 2)

    parity_ok = (
        py_cnt == int(sql_tot["cnt"])
        and abs(py_budget - float(sql_tot["sum_budget"])) < 0.05
        and abs(py_revenue - float(sql_tot["sum_revenue"])) < 0.05
        and abs(py_profit - float(sql_tot["sum_profit"])) < 0.05
    )
    record(
        "TC04",
        "Python Total Equals SQL Total",
        parity_ok,
        f"py_rev={py_revenue:,.2f} vs sql_rev={float(sql_tot['sum_revenue']):,.2f}; count={py_cnt} vs {int(sql_tot['cnt'])}",
    )

    # TC05: Foreign Key Integrity (Every fact & bridge row matches dimension rows)
    orphan_years = int((~df_fact["release_year"].isin(df_date["release_year"])).sum())
    orphan_bridge_movies = int((~df_bridge["movie_id"].isin(df_fact["movie_id"])).sum())
    orphan_bridge_genres = int((~df_bridge["genre_id"].isin(df_genre["genre_id"])).sum())
    record(
        "TC05",
        "Referential & Foreign Key Integrity",
        (orphan_years + orphan_bridge_movies + orphan_bridge_genres) == 0,
        f"orphan_years={orphan_years}, orphan_bridge_movies={orphan_bridge_movies}, orphan_bridge_genres={orphan_bridge_genres}",
    )

    # TC06: Multi-genre normalization & no double-counting parity across Python & SQL views
    sql_genre_cnt = pd.read_sql_query("SELECT genre_name, movie_count, total_revenue_usd FROM vw_genre_performance", conn)
    conn.close()
    py_action = df_bridge.merge(df_genre, on="genre_id").merge(df_fact, on="movie_id")
    py_action_row = py_action[py_action["genre_name"] == "Action"]
    sql_action_row = sql_genre_cnt[sql_genre_cnt["genre_name"] == "Action"].iloc[0]
    action_rev_diff = abs(round(float(py_action_row["revenue_usd"].sum()), 2) - float(sql_action_row["total_revenue_usd"]))
    record(
        "TC06",
        "Multi-Genre Bridge Aggregation Parity (Action)",
        action_rev_diff < 0.05 and int(py_action_row["movie_id"].nunique()) == int(sql_action_row["movie_count"]),
        f"Action count={int(sql_action_row['movie_count'])}, revenue_diff={action_rev_diff:.2f}",
    )

    # TC07: Edge cases handled & logged (missing budget imputed, zero revenue flagged)
    imputed_cnt = int(df_fact["budget_imputed_flag"].sum())
    zero_rev_cnt = int(df_fact["zero_revenue_flag"].sum())
    dq_rows = len(df_dq)
    record(
        "TC07",
        "Edge Cases Handled & Quality Log Populated",
        imputed_cnt > 0 and zero_rev_cnt > 0 and dq_rows >= 8,
        f"imputed_budgets={imputed_cnt}, zero_revenue_movies={zero_rev_cnt}, quality_rules_logged={dq_rows}",
    )

    df_res = pd.DataFrame(results)
    df_res.to_csv(REPORTS_DIR / "test_results.csv", index=False)
    print(f"[test_pipeline] Saved test results -> {REPORTS_DIR / 'test_results.csv'}")

    failed = int((df_res["status"] == "FAIL").sum())
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    sys.exit(run_tests())

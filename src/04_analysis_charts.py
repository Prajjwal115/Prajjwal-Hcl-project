"""
04_analysis_charts.py
Computes studio-wide and genre-level KPIs from the cleaned dataset,
verifies Python-vs-SQL parity for Action, Drama, and Comedy genres,
exports reports/kpis.json, reports/genre_verification_log.csv,
data/dashboard_data.json (for the GitHub Pages dashboard),
and generates 4 publication-grade PNG charts in reports/charts/.

Assumptions:
1. Studio-wide financial totals (Revenue, Budget, Profit) are aggregated on fact_movies
   (1 row per movie_id) to prevent double-counting multi-genre films.
2. Genre-level aggregates join fact_movies -> bridge_movie_genre -> dim_genre so each
   genre accurately reflects all films tagged with that genre.
3. Missing/zero budgets are imputed with the primary genre median valid budget
   (tracked via budget_imputed_flag=1); missing/zero revenues are standardized to 0.0
   (tracked via zero_revenue_flag=1).
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "movies_analytics.db"
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
DASHBOARD_JSON_PATH = BASE_DIR / "data" / "dashboard_data.json"


def run_analysis_and_charts() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    df_fact = pd.read_csv(CLEAN_DIR / "movies_clean.csv")
    df_genre = pd.read_csv(CLEAN_DIR / "dim_genre.csv")
    df_bridge = pd.read_csv(CLEAN_DIR / "bridge_movie_genre.csv")
    df_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    df_dq = pd.read_csv(CLEAN_DIR / "data_quality_log.csv")
    with open(CLEAN_DIR / "reconciliation_summary.json", encoding="utf-8") as f:
        recon = json.load(f)

    # 1. Compute Python Genre Aggregates via Bridge Table
    df_exploded = (
        df_bridge.merge(df_genre, on="genre_id", how="left")
        .merge(df_fact, on="movie_id", how="left")
    )

    py_genre = (
        df_exploded.groupby("genre_name", as_index=False)
        .agg(
            movie_count=("movie_id", "nunique"),
            avg_imdb_rating=("imdb_rating", "mean"),
            avg_weighted_rating=("weighted_rating", "mean"),
            total_budget_usd=("budget_usd", "sum"),
            total_revenue_usd=("revenue_usd", "sum"),
            avg_revenue_usd=("revenue_usd", "mean"),
            total_net_profit_usd=("net_profit_usd", "sum"),
            avg_roi_pct=("roi_pct", "mean"),
        )
        .sort_values("total_revenue_usd", ascending=False)
        .reset_index(drop=True)
    )
    for col in ["avg_imdb_rating", "avg_weighted_rating", "total_budget_usd", "total_revenue_usd", "avg_revenue_usd", "total_net_profit_usd", "avg_roi_pct"]:
        py_genre[col] = py_genre[col].round(2)

    # 2. Reconcile 3 Target Genres (Action, Drama, Comedy) against SQLite SQL query
    conn = sqlite3.connect(DB_PATH)
    sql_genre = pd.read_sql_query("SELECT * FROM vw_genre_performance", conn)
    sql_q1 = pd.read_sql_query(
        """
        SELECT COUNT(movie_id) AS total_movies,
               ROUND(SUM(budget_usd), 2) AS total_budget_usd,
               ROUND(SUM(revenue_usd), 2) AS total_revenue_usd,
               ROUND(SUM(net_profit_usd), 2) AS total_net_profit_usd,
               ROUND(AVG(imdb_rating), 2) AS avg_imdb_rating
        FROM fact_movies
        """,
        conn,
    )
    conn.close()

    verif_rows = []
    for target_genre in ["Action", "Drama", "Comedy"]:
        py_row = py_genre.loc[py_genre["genre_name"] == target_genre].iloc[0]
        sq_row = sql_genre.loc[sql_genre["genre_name"] == target_genre].iloc[0]
        rev_diff = round(abs(float(py_row["total_revenue_usd"]) - float(sq_row["total_revenue_usd"])), 2)
        rat_diff = round(abs(float(py_row["avg_imdb_rating"]) - float(sq_row["avg_imdb_rating"])), 4)
        cnt_match = int(py_row["movie_count"]) == int(sq_row["movie_count"])
        verif_rows.append({
            "genre": target_genre,
            "python_movie_count": int(py_row["movie_count"]),
            "sql_movie_count": int(sq_row["movie_count"]),
            "python_avg_imdb_rating": float(py_row["avg_imdb_rating"]),
            "sql_avg_imdb_rating": float(sq_row["avg_imdb_rating"]),
            "rating_diff": rat_diff,
            "python_total_revenue_usd": float(py_row["total_revenue_usd"]),
            "sql_total_revenue_usd": float(sq_row["total_revenue_usd"]),
            "revenue_diff_usd": rev_diff,
            "python_avg_revenue_usd": float(py_row["avg_revenue_usd"]),
            "sql_avg_revenue_usd": float(sq_row["avg_revenue_usd"]),
            "reconciled_status": "PASS" if (cnt_match and rev_diff < 0.05 and rat_diff < 0.01) else "FAIL",
        })
    df_verif = pd.DataFrame(verif_rows)
    df_verif.to_csv(REPORTS_DIR / "genre_verification_log.csv", index=False)

    # 3. Studio-Wide KPIs & Top 10 Profitable Movies
    top10_df = df_fact.sort_values("net_profit_usd", ascending=False).head(10).reset_index(drop=True)
    yearly_df = (
        df_fact.merge(df_date, on="release_year", how="left")
        .groupby(["release_year", "era_label"], as_index=False)
        .agg(
            movie_count=("movie_id", "count"),
            total_budget_usd=("budget_usd", "sum"),
            total_revenue_usd=("revenue_usd", "sum"),
            total_net_profit_usd=("net_profit_usd", "sum"),
            avg_imdb_rating=("imdb_rating", "mean"),
            avg_roi_pct=("roi_pct", "mean"),
        )
        .sort_values("release_year")
        .reset_index(drop=True)
    )
    yearly_df["prev_year_revenue_usd"] = yearly_df["total_revenue_usd"].shift(1)
    yearly_df["yoy_growth_pct"] = (
        ((yearly_df["total_revenue_usd"] - yearly_df["prev_year_revenue_usd"]) / yearly_df["prev_year_revenue_usd"]) * 100.0
    ).round(2)

    profitable_count = int((df_fact["net_profit_usd"] > 0).sum())
    unprofitable_count = int((df_fact["net_profit_usd"] <= 0).sum())
    zero_rev_count = int(df_fact["zero_revenue_flag"].sum())
    imputed_budget_count = int(df_fact["budget_imputed_flag"].sum())

    top_rev_genre = py_genre.sort_values("total_revenue_usd", ascending=False).iloc[0]
    top_rat_genre = py_genre.sort_values("avg_imdb_rating", ascending=False).iloc[0]
    top_roi_genre = py_genre.sort_values("avg_roi_pct", ascending=False).iloc[0]
    top_movie = top10_df.iloc[0]
    peak_year_row = yearly_df.sort_values("total_revenue_usd", ascending=False).iloc[0]

    kpis = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_movies": int(len(df_fact)),
        "unique_genres": int(len(df_genre)),
        "year_span": f"{int(df_fact['release_year'].min())}-{int(df_fact['release_year'].max())}",
        "total_budget_usd": round(float(df_fact["budget_usd"].sum()), 2),
        "total_revenue_usd": round(float(df_fact["revenue_usd"].sum()), 2),
        "total_net_profit_usd": round(float(df_fact["net_profit_usd"].sum()), 2),
        "overall_roi_pct": round(float(df_fact["net_profit_usd"].sum() / df_fact["budget_usd"].sum() * 100.0), 2),
        "avg_movie_roi_pct": round(float(df_fact["roi_pct"].mean()), 2),
        "avg_imdb_rating": round(float(df_fact["imdb_rating"].mean()), 2),
        "avg_weighted_rating": round(float(df_fact["weighted_rating"].mean()), 2),
        "profitable_movies": profitable_count,
        "unprofitable_movies": unprofitable_count,
        "profitable_rate_pct": round(profitable_count / len(df_fact) * 100.0, 2),
        "imputed_budget_movies": imputed_budget_count,
        "zero_revenue_movies": zero_rev_count,
        "sql_total_revenue_usd": float(sql_q1.iloc[0]["total_revenue_usd"]),
        "python_sql_revenue_parity": abs(round(float(df_fact["revenue_usd"].sum()), 2) - float(sql_q1.iloc[0]["total_revenue_usd"])) < 0.05,
        "top_genre_by_revenue": {
            "genre": str(top_rev_genre["genre_name"]),
            "total_revenue_usd": float(top_rev_genre["total_revenue_usd"]),
            "movie_count": int(top_rev_genre["movie_count"]),
        },
        "top_genre_by_rating": {
            "genre": str(top_rat_genre["genre_name"]),
            "avg_imdb_rating": float(top_rat_genre["avg_imdb_rating"]),
            "movie_count": int(top_rat_genre["movie_count"]),
        },
        "top_genre_by_roi": {
            "genre": str(top_roi_genre["genre_name"]),
            "avg_roi_pct": float(top_roi_genre["avg_roi_pct"]),
        },
        "top_movie_by_profit": {
            "movie_id": str(top_movie["movie_id"]),
            "title": str(top_movie["title"]),
            "release_year": int(top_movie["release_year"]),
            "net_profit_usd": float(top_movie["net_profit_usd"]),
            "roi_pct": float(top_movie["roi_pct"]),
            "imdb_rating": float(top_movie["imdb_rating"]),
        },
        "peak_box_office_year": {
            "release_year": int(peak_year_row["release_year"]),
            "total_revenue_usd": round(float(peak_year_row["total_revenue_usd"]), 2),
            "movie_count": int(peak_year_row["movie_count"]),
        },
        "top10_movies": top10_df[
            ["movie_id", "title", "release_year", "primary_genre", "genres_list", "budget_usd", "revenue_usd", "net_profit_usd", "roi_pct", "imdb_rating"]
        ].to_dict(orient="records"),
    }

    with open(REPORTS_DIR / "kpis.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    # 4. Generate 4 High-Resolution PNG Charts
    sns.set_theme(style="whitegrid", font_scale=1.05)
    NAVY = "#1F4E78"
    TEAL = "#0F766E"
    AMBER = "#D97706"
    CORAL = "#DC2626"
    SLATE = "#475569"

    # Chart 1: Yearly Revenue & Net Profit Trend
    fig, ax1 = plt.subplots(figsize=(11, 5.6), dpi=200)
    years = yearly_df["release_year"]
    rev_b = yearly_df["total_revenue_usd"] / 1e9
    prof_b = yearly_df["total_net_profit_usd"] / 1e9

    ax1.bar(years, rev_b, color="#CBD5E1", edgecolor="#94A3B8", width=0.65, label="Total Box-Office Revenue ($B)")
    ax1.plot(years, rev_b, color=NAVY, marker="o", linewidth=2.4, label="Revenue Trend ($B)")
    ax1.plot(years, prof_b, color=TEAL, marker="s", linewidth=2.2, linestyle="--", label="Net Profit ($B)")
    ax1.set_title("Annual Studio Box-Office Revenue & Net Profit Trend (2005-2025)", fontsize=13.5, fontweight="bold", pad=14, color="#0F172A")
    ax1.set_xlabel("Release Year", fontsize=11)
    ax1.set_ylabel("Amount (USD Billions)", fontsize=11)
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:.1f}B"))
    ax1.set_xticks(years[::2])
    peak_idx = int(rev_b.idxmax())
    ax1.annotate(
        f"Peak: {int(years.iloc[peak_idx])}\n(${rev_b.iloc[peak_idx]:.2f}B)",
        xy=(years.iloc[peak_idx], rev_b.iloc[peak_idx]),
        xytext=(years.iloc[peak_idx] - 2.5, rev_b.iloc[peak_idx] * 1.07),
        arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.2),
        fontsize=9.5,
        fontweight="bold",
        color=NAVY,
    )
    ax1.legend(loc="upper left", frameon=True)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "01_yearly_revenue_trend.png")
    plt.close(fig)

    # Chart 2: Genre Revenue vs. Average IMDb Rating
    fig, ax1 = plt.subplots(figsize=(11.5, 6.0), dpi=200)
    g_sorted = py_genre.sort_values("total_revenue_usd", ascending=True)
    y_pos = np.arange(len(g_sorted))
    bars = ax1.barh(y_pos, g_sorted["total_revenue_usd"] / 1e9, color=NAVY, alpha=0.88, height=0.62, label="Total Genre Revenue ($B)")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(g_sorted["genre_name"], fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Total Genre Box-Office Revenue (USD Billions, Multi-Genre Bridge)", fontsize=10.5, color=NAVY)
    ax1.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:.1f}B"))
    ax1.set_title("Genre Performance: Total Box-Office Revenue vs. Average IMDb Rating", fontsize=13.5, fontweight="bold", pad=14, color="#0F172A")

    for bar, rat in zip(bars, g_sorted["avg_imdb_rating"]):
        w = bar.get_width()
        ax1.text(w + 0.35, bar.get_y() + bar.get_height() / 2, f"${w:.2f}B | IMDb {rat:.2f}", va="center", fontsize=9.2, color="#1E293B", fontweight="bold")

    ax1.set_xlim(0, (g_sorted["total_revenue_usd"].max() / 1e9) * 1.24)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "02_genre_revenue_and_rating.png")
    plt.close(fig)

    # Chart 3: Top 10 Movies by Net Profit
    fig, ax = plt.subplots(figsize=(11.5, 6.0), dpi=200)
    t10_plot = top10_df.iloc[::-1].reset_index(drop=True)
    y_t10 = np.arange(len(t10_plot))
    profits_m = t10_plot["net_profit_usd"] / 1e6
    colors_t10 = [TEAL if i >= 7 else NAVY for i in range(len(t10_plot))]
    bars = ax.barh(y_t10, profits_m, color=colors_t10, height=0.62)
    labels_t10 = [f"{r['title']} ({int(r['release_year'])})" for _, r in t10_plot.iterrows()]
    ax.set_yticks(y_t10)
    ax.set_yticklabels(labels_t10, fontsize=10)
    ax.set_xlabel("Net Profit = Revenue - Budget (USD Millions)", fontsize=10.5)
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}M"))
    ax.set_title("Top 10 Most Profitable Movies by Net Profit (USD Millions)", fontsize=13.5, fontweight="bold", pad=14, color="#0F172A")
    for bar, (_, row) in zip(bars, t10_plot.iterrows()):
        w = bar.get_width()
        ax.text(w + 18, bar.get_y() + bar.get_height() / 2, f"${w:,.1f}M (ROI {row['roi_pct']:.0f}% | IMDb {row['imdb_rating']})", va="center", fontsize=8.8, color="#0F172A")
    ax.set_xlim(0, profits_m.max() * 1.28)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "03_top10_profitable_movies.png")
    plt.close(fig)

    # Chart 4: Problem Areas — Unprofitable & Zero-Revenue Risk by Budget Tier
    df_tmp = df_fact.copy()
    df_tmp["budget_tier"] = pd.cut(
        df_tmp["budget_usd"],
        bins=[0, 20e6, 60e6, 120e6, 1e12],
        labels=["Indie (<$20M)", "Mid ($20M-$60M)", "Tentpole ($60M-$120M)", "Blockbuster ($120M+)"],
    )
    risk_df = (
        df_tmp.groupby("budget_tier", observed=False, as_index=False)
        .agg(
            total_movies=("movie_id", "count"),
            unprofitable=("net_profit_usd", lambda s: int((s <= 0).sum())),
            zero_rev=("zero_revenue_flag", "sum"),
            avg_roi=("roi_pct", "mean"),
        )
    )
    risk_df["loss_rate_pct"] = (risk_df["unprofitable"] / risk_df["total_movies"] * 100.0).round(1)

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=200)
    x_pos = np.arange(len(risk_df))
    b1 = ax_l.bar(x_pos, risk_df["loss_rate_pct"], color=CORAL, alpha=0.85, width=0.55)
    ax_l.set_xticks(x_pos)
    ax_l.set_xticklabels(risk_df["budget_tier"], rotation=15, ha="right", fontsize=9.5)
    ax_l.set_ylabel("Unprofitable Movie Share (%)", fontsize=10.5)
    ax_l.set_title("Loss-Making Share by Budget Tier", fontsize=12, fontweight="bold")
    for bar, cnt, tot in zip(b1, risk_df["unprofitable"], risk_df["total_movies"]):
        ax_l.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8, f"{bar.get_height():.1f}%\n({cnt}/{tot})", ha="center", va="bottom", fontsize=8.8)
    ax_l.set_ylim(0, max(risk_df["loss_rate_pct"].max() * 1.25, 25))

    b2 = ax_r.bar(x_pos, risk_df["avg_roi"], color=AMBER, alpha=0.9, width=0.55)
    ax_r.set_xticks(x_pos)
    ax_r.set_xticklabels(risk_df["budget_tier"], rotation=15, ha="right", fontsize=9.5)
    ax_r.set_ylabel("Average ROI (%)", fontsize=10.5)
    ax_r.set_title("Average Return on Investment (ROI %) by Tier", fontsize=12, fontweight="bold")
    for bar in b2:
        ax_r.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 3, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold")
    ax_r.set_ylim(0, risk_df["avg_roi"].max() * 1.18)

    fig.suptitle("Problem Area Diagnosis: Financial Loss Risk & ROI Efficiency Across Budget Tiers", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "04_problem_areas_risk_analysis.png", bbox_inches="tight")
    plt.close(fig)

    # 5. Export compact, filter-ready JSON for Live GitHub Pages Dashboard (data/dashboard_data.json)
    movies_payload = []
    for _, r in df_fact.iterrows():
        movies_payload.append({
            "id": r["movie_id"],
            "title": r["title"],
            "year": int(r["release_year"]),
            "month": int(r["release_month"]),
            "primary_genre": r["primary_genre"],
            "genres": str(r["genres_list"]).split("|"),
            "language": r["language"],
            "mpaa": r["mpaa_rating"],
            "runtime": int(r["runtime_min"]),
            "budget_m": round(float(r["budget_usd"]) / 1e6, 2),
            "revenue_m": round(float(r["revenue_usd"]) / 1e6, 2),
            "profit_m": round(float(r["net_profit_usd"]) / 1e6, 2),
            "roi": round(float(r["roi_pct"]), 1),
            "imdb": float(r["imdb_rating"]),
            "tmdb": float(r["tmdb_rating"]),
            "weighted": float(r["weighted_rating"]),
            "votes": int(r["vote_count"]),
            "critic": int(r["critic_score"]),
            "sentiment": r["audience_sentiment"],
            "budget_imputed": int(r["budget_imputed_flag"]),
            "zero_rev": int(r["zero_revenue_flag"]),
        })

    test_results_path = REPORTS_DIR / "test_results.csv"
    test_results_records = pd.read_csv(test_results_path).to_dict(orient="records") if test_results_path.exists() else []

    dashboard_payload = {
        "project": {
            "project_no": 22,
            "title": "Movie Ratings and Box-Office Analysis",
            "domain": "Sports and Entertainment",
            "institution": "ABES Engineering College — 2nd Year B.Tech Data Analyst Project (HCL Tech)",
            "generated_at_utc": kpis["generated_at_utc"],
            "multi_genre_note": (
                "Studio totals aggregate over unique movie_id in fact_movies (no double-counting). "
                "Genre breakdowns join through bridge_movie_genre so multi-genre films contribute accurately to each genre."
            ),
        },
        "kpis": kpis,
        "reconciliation": recon,
        "genre_summary": py_genre.to_dict(orient="records"),
        "yearly_summary": yearly_df.fillna(0).to_dict(orient="records"),
        "data_quality_log": df_dq.to_dict(orient="records"),
        "genre_verification": df_verif.to_dict(orient="records"),
        "test_results": test_results_records,
        "filters": {
            "genres": sorted(df_genre["genre_name"].tolist()),
            "languages": sorted(df_fact["language"].unique().tolist()),
            "mpaa_ratings": sorted(df_fact["mpaa_rating"].unique().tolist()),
            "min_year": int(df_fact["release_year"].min()),
            "max_year": int(df_fact["release_year"].max()),
        },
        "movies": movies_payload,
    }

    with open(DASHBOARD_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(dashboard_payload, f, separators=(",", ":"))

    print(f"[04_analysis_charts] Saved KPIs -> {REPORTS_DIR / 'kpis.json'}")
    print(f"[04_analysis_charts] Saved Genre Verification Log -> {REPORTS_DIR / 'genre_verification_log.csv'}")
    print(f"[04_analysis_charts] Saved 4 PNG charts -> {CHARTS_DIR}")
    print(f"[04_analysis_charts] Saved Dashboard JSON -> {DASHBOARD_JSON_PATH}")


if __name__ == "__main__":
    run_analysis_and_charts()

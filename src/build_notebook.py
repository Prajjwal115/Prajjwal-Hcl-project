"""
build_notebook.py
Constructs notebooks/Analysis.ipynb with a detailed Markdown cell before every code cell
explaining WHAT the step does and WHY it matters, then executes the entire notebook
using nbclient so all outputs and inline charts are embedded cleanly.
"""

from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "notebooks" / "Analysis.ipynb"


def build_and_execute() -> None:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = nbf.v4.new_notebook()
    cells = []

    def md(text: str) -> None:
        cells.append(nbf.v4.new_markdown_cell(text.strip()))

    def code(src: str) -> None:
        cells.append(nbf.v4.new_code_cell(src.strip()))

    # 1. Title & Setup
    md("""
# Movie Ratings & Box-Office Analysis (Project No. 22)
**Institution:** ABES Engineering College — 2nd Year B.Tech Data Analyst Project (HCL Tech Submission)  
**Domain:** Sports and Entertainment  

## 1. Environment Setup & Data Loading
**What:** Import `pandas`, `numpy`, `sqlite3`, `matplotlib`, and `seaborn`, then load both the raw datasets (`movies_metadata_raw.csv`, `movie_ratings_raw.csv`) and the cleaned star-schema tables (`movies_clean.csv`, `dim_genre.csv`, `bridge_movie_genre.csv`, `dim_date.csv`).  
**Why:** Establishing a single reproducible entry point lets us inspect raw data quality anomalies side-by-side with the reconciled clean warehouse tables before running statistical and SQL aggregations.
""")
    code("""
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
ROOT = Path("..").resolve()

df_raw_meta = pd.read_csv(ROOT / "data" / "raw" / "movies_metadata_raw.csv")
df_raw_rat = pd.read_csv(ROOT / "data" / "raw" / "movie_ratings_raw.csv")
df_fact = pd.read_csv(ROOT / "data" / "clean" / "movies_clean.csv")
df_genre = pd.read_csv(ROOT / "data" / "clean" / "dim_genre.csv")
df_bridge = pd.read_csv(ROOT / "data" / "clean" / "bridge_movie_genre.csv")
df_dq = pd.read_csv(ROOT / "data" / "clean" / "data_quality_log.csv")

print(f"Raw Metadata Rows: {len(df_raw_meta)} | Raw Ratings Rows: {len(df_raw_rat)}")
print(f"Clean Fact Movies: {len(df_fact)} | Dim Genre: {len(df_genre)} | Bridge Rows: {len(df_bridge)}")
df_fact.head(5)
""")

    # 2. Data Quality & Cleaning Audit
    md("""
## 2. Raw Data Quality Audit & Reconciliation
**What:** Inspect the deterministic `data_quality_log.csv` produced by `src/02_clean_data.py` and verify edge-case counts (`budget_imputed_flag`, `zero_revenue_flag`, duplicate removals, and quarantined orphan ratings).  
**Why:** Faculty and industry standards require zero silent row drops—every cleaning decision (such as imputing missing/zero budgets using primary genre medians and flagging zero-revenue films) must be auditable and quantified.
""")
    code("""
display(df_dq)
print("\\nEdge-Case Flags in Clean Fact Table:")
print("Imputed Budget Movies:", int(df_fact["budget_imputed_flag"].sum()))
print("Zero-Revenue Movies  :", int(df_fact["zero_revenue_flag"].sum()))
print("Multi-Genre Movies   :", int((df_fact["genre_count"] > 1).sum()))
""")

    # 3. Studio-Wide KPI Computation
    md("""
## 3. Studio-Wide Financial & Rating KPIs (Anti-Double-Counting Grain)
**What:** Compute total movies, total production budget, total box-office revenue, total net profit (`Revenue - Budget`), overall ROI %, and mean ratings directly on `fact_movies`.  
**Why:** Because `fact_movies` holds exactly one row per `movie_id`, aggregating here prevents multi-genre titles (e.g., `"Action|Adventure|Sci-Fi"`) from double-counting studio revenue.
""")
    code("""
total_movies = len(df_fact)
tot_budget = df_fact["budget_usd"].sum()
tot_revenue = df_fact["revenue_usd"].sum()
tot_profit = df_fact["net_profit_usd"].sum()
overall_roi = (tot_profit / tot_budget) * 100.0
avg_imdb = df_fact["imdb_rating"].mean()
avg_weighted = df_fact["weighted_rating"].mean()
profitable_cnt = int((df_fact["net_profit_usd"] > 0).sum())

kpi_summary = pd.DataFrame([
    {"Metric": "Total Unique Movies", "Value": f"{total_movies:,}"},
    {"Metric": "Total Studio Budget", "Value": f"${tot_budget / 1e9:.2f}B"},
    {"Metric": "Total Box-Office Revenue", "Value": f"${tot_revenue / 1e9:.2f}B"},
    {"Metric": "Total Net Profit (Rev - Budget)", "Value": f"${tot_profit / 1e9:.2f}B"},
    {"Metric": "Overall Portfolio ROI", "Value": f"{overall_roi:.2f}%"},
    {"Metric": "Average IMDb Rating", "Value": f"{avg_imdb:.2f} / 10"},
    {"Metric": "Average Weighted Rating", "Value": f"{avg_weighted:.2f} / 10"},
    {"Metric": "Profitable Movies Share", "Value": f"{profitable_cnt}/{total_movies} ({profitable_cnt/total_movies*100:.1f}%)"},
])
kpi_summary
""")

    # 4. Multi-Genre Normalization & SQL Parity Check
    md("""
## 4. Multi-Genre Bridge Aggregation & Python-vs-SQL Reconciliation
**What:** Join `fact_movies` with `bridge_movie_genre` and `dim_genre` in Pandas, compare against SQLite `vw_genre_performance`, and manually verify `Action`, `Drama`, and `Comedy`.  
**Why:** Acceptance Criteria #1 and #2 require proving 100% numeric parity between Python and SQL across normalized multi-genre tables.
""")
    code("""
py_genre = (
    df_bridge.merge(df_genre, on="genre_id", how="left")
    .merge(df_fact, on="movie_id", how="left")
    .groupby("genre_name", as_index=False)
    .agg(
        movie_count=("movie_id", "nunique"),
        avg_imdb_rating=("imdb_rating", "mean"),
        total_revenue_usd=("revenue_usd", "sum"),
        avg_revenue_usd=("revenue_usd", "mean"),
        total_net_profit_usd=("net_profit_usd", "sum"),
        avg_roi_pct=("roi_pct", "mean"),
    )
    .sort_values("total_revenue_usd", ascending=False)
)
for c in ["avg_imdb_rating", "total_revenue_usd", "avg_revenue_usd", "total_net_profit_usd", "avg_roi_pct"]:
    py_genre[c] = py_genre[c].round(2)

conn = sqlite3.connect(ROOT / "data" / "movies_analytics.db")
sql_genre = pd.read_sql_query("SELECT * FROM vw_genre_performance ORDER BY total_revenue_usd DESC", conn)
conn.close()

reconcile_3 = pd.merge(
    py_genre[py_genre["genre_name"].isin(["Action", "Drama", "Comedy"])][["genre_name", "movie_count", "avg_imdb_rating", "total_revenue_usd"]],
    sql_genre[sql_genre["genre_name"].isin(["Action", "Drama", "Comedy"])][["genre_name", "movie_count", "avg_imdb_rating", "total_revenue_usd"]],
    on="genre_name",
    suffixes=("_py", "_sql"),
)
reconcile_3["revenue_delta_usd"] = (reconcile_3["total_revenue_usd_py"] - reconcile_3["total_revenue_usd_sql"]).abs().round(2)
display(reconcile_3)
display(py_genre)
""")

    # 5. Top 10 Profitable Movies
    md("""
## 5. Top 10 Movies by Net Profit (`Revenue - Budget`)
**What:** Rank all cleaned movies by descending `net_profit_usd` and inspect their genres, budget, revenue, ROI, and IMDb score.  
**Why:** Acceptance Criterion #3 mandates accurate calculation and display of the Top 10 most profitable releases to understand what drives blockbuster bottom-line returns.
""")
    code("""
top10 = df_fact.sort_values("net_profit_usd", ascending=False).head(10)[
    ["movie_id", "title", "release_year", "genres_list", "budget_usd", "revenue_usd", "net_profit_usd", "roi_pct", "imdb_rating"]
].copy()
for col in ["budget_usd", "revenue_usd", "net_profit_usd"]:
    top10[col.replace("_usd", "_M")] = (top10[col] / 1e6).round(2)
top10[["movie_id", "title", "release_year", "genres_list", "budget_M", "revenue_M", "net_profit_M", "roi_pct", "imdb_rating"]]
""")

    # 6. Visualizations
    md("""
## 6. Exploratory Visualizations: Yearly Box-Office Trend & Genre Efficiency
**What:** Plot (a) annual box-office revenue and net profit over 2005–2025, and (b) average IMDb rating vs. average ROI % across all 12 genres.  
**Why:** Visual comparison immediately exposes whether high critical acclaim (e.g., Drama) translates into highest ROI, or whether lower-budget genres (e.g., Horror) achieve superior capital efficiency.
""")
    code("""
yearly = df_fact.groupby("release_year", as_index=False).agg(
    revenue_b=("revenue_usd", lambda s: s.sum() / 1e9),
    profit_b=("net_profit_usd", lambda s: s.sum() / 1e9),
    avg_rating=("imdb_rating", "mean"),
)

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
axes[0].plot(yearly["release_year"], yearly["revenue_b"], marker="o", color="#1F4E78", label="Revenue ($B)")
axes[0].plot(yearly["release_year"], yearly["profit_b"], marker="s", linestyle="--", color="#0F766E", label="Net Profit ($B)")
axes[0].set_title("Yearly Box-Office Revenue & Net Profit (2005-2025)")
axes[0].set_xlabel("Release Year")
axes[0].set_ylabel("USD Billions")
axes[0].legend()

g_plot = py_genre.sort_values("avg_roi_pct", ascending=True)
axes[1].barh(g_plot["genre_name"], g_plot["avg_roi_pct"], color="#0F766E", alpha=0.85)
axes[1].set_title("Average Movie ROI (%) by Normalized Genre")
axes[1].set_xlabel("Average ROI (%)")
plt.tight_layout()
plt.show()
""")

    # 7. Automated Insights & Recommendations
    md("""
## 7. Computed Insights & Strategic Recommendations
**What:** Programmatically print data-backed insights citing exact computed KPIs, top genres, peak release year, and risk/zero-revenue findings.  
**Why:** Every executive recommendation must be grounded strictly in observed pipeline numbers rather than qualitative guesses.
""")
    code("""
top_rev_g = py_genre.sort_values("total_revenue_usd", ascending=False).iloc[0]
top_rat_g = py_genre.sort_values("avg_imdb_rating", ascending=False).iloc[0]
top_roi_g = py_genre.sort_values("avg_roi_pct", ascending=False).iloc[0]
peak_yr = yearly.sort_values("revenue_b", ascending=False).iloc[0]
top1 = top10.iloc[0]
loss_cnt = int((df_fact["net_profit_usd"] <= 0).sum())

print("=== EXECUTIVE SUMMARY (EXACT COMPUTED FIGURES) ===")
print(f"1. Portfolio Scale: {total_movies:,} unique movies generated ${tot_revenue/1e9:.2f}B revenue on ${tot_budget/1e9:.2f}B budget -> ${tot_profit/1e9:.2f}B net profit ({overall_roi:.2f}% ROI).")
print(f"2. Top Revenue Genre: {top_rev_g['genre_name']} (${top_rev_g['total_revenue_usd']/1e9:.2f}B across {int(top_rev_g['movie_count'])} tagged films).")
print(f"3. Highest Rated Genre: {top_rat_g['genre_name']} (Avg IMDb {top_rat_g['avg_imdb_rating']:.2f}/10 across {int(top_rat_g['movie_count'])} films).")
print(f"4. Best ROI Efficiency Genre: {top_roi_g['genre_name']} ({top_roi_g['avg_roi_pct']:.2f}% avg ROI).")
print(f"5. Peak Box-Office Year: {int(peak_yr['release_year'])} with ${peak_yr['revenue_b']:.2f}B revenue and ${peak_yr['profit_b']:.2f}B net profit.")
print(f"6. #1 Most Profitable Film: '{top1['title']}' ({int(top1['release_year'])}) earned ${top1['net_profit_M']:.2f}M net profit ({top1['roi_pct']:.1f}% ROI, IMDb {top1['imdb_rating']}).")
print(f"7. Risk & Data Quality: {loss_cnt} films ({loss_cnt/total_movies*100:.1f}%) were unprofitable/zero-profit, including {int(df_fact['zero_revenue_flag'].sum())} zero-revenue releases.")
""")

    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.14",
        },
    }

    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)

    client = NotebookClient(nb, timeout=120, kernel_name="python3", resources={"metadata": {"path": str(NB_PATH.parent)}})
    client.execute()

    with open(NB_PATH, "w", encoding="utf-8") as f:
        nbf.write(nb, f)

    print(f"[build_notebook] Executed and saved -> {NB_PATH}")


if __name__ == "__main__":
    build_and_execute()

"""
02_clean_data.py
Reads raw metadata and ratings CSVs, applies deterministic data quality fixes,
logs every rule and exact rows_affected to data/clean/data_quality_log.csv,
normalizes multi-genre strings into dim_genre and bridge_movie_genre,
and writes star-schema-ready clean CSVs into data/clean/.
"""

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"


def normalize_genre_token(token: str) -> str:
    cleaned = token.strip().lower()
    if cleaned in {"sci-fi", "scifi", "sci fi"}:
        return "Sci-Fi"
    return cleaned.title()


def parse_genres(raw_val: str) -> list[str]:
    if pd.isna(raw_val) or not str(raw_val).strip():
        return ["Unknown"]
    tokens = [normalize_genre_token(t) for t in re.split(r"[|,]", str(raw_val)) if t.strip()]
    seen = set()
    unique_tokens = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            unique_tokens.append(t)
    return unique_tokens if unique_tokens else ["Unknown"]


def parse_mixed_date(val, fallback_year: int) -> str:
    if pd.isna(val) or not str(val).strip():
        return f"{int(fallback_year):04d}-06-15"
    s = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            dt = pd.to_datetime(s, format=fmt)
            return dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            continue
    parsed = pd.to_datetime(s, errors="coerce")
    if pd.notna(parsed):
        return parsed.strftime("%Y-%m-%d")
    return f"{int(fallback_year):04d}-06-15"


def clean_pipeline() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    log_entries = []

    def add_log(issue: str, rule_applied: str, rows_affected: int) -> None:
        log_entries.append({
            "issue": issue,
            "rule_applied": rule_applied,
            "rows_affected": int(rows_affected),
        })

    df_meta = pd.read_csv(RAW_DIR / "movies_metadata_raw.csv")
    df_rat = pd.read_csv(RAW_DIR / "movie_ratings_raw.csv")

    raw_meta_count = len(df_meta)
    raw_rat_count = len(df_rat)

    # 1. Deduplicate metadata by movie_id
    df_meta = df_meta.sort_values("movie_id", kind="mergesort").reset_index(drop=True)
    meta_dup_count = int(df_meta.duplicated(subset=["movie_id"], keep="first").sum())
    df_meta = df_meta.drop_duplicates(subset=["movie_id"], keep="first").reset_index(drop=True)
    add_log(
        "Duplicate movie_id in metadata",
        "Removed exact duplicate movie_id records keeping the first deterministic entry.",
        meta_dup_count,
    )

    # 2. Deduplicate ratings by movie_id
    df_rat = df_rat.sort_values(["movie_id", "rating_id"], kind="mergesort").reset_index(drop=True)
    rat_dup_count = int(df_rat.duplicated(subset=["movie_id"], keep="first").sum())
    df_rat = df_rat.drop_duplicates(subset=["movie_id"], keep="first").reset_index(drop=True)
    add_log(
        "Duplicate movie_id in ratings",
        "Removed duplicate movie_id rating rows keeping the first deterministic entry.",
        rat_dup_count,
    )

    # 3. Quarantine orphan ratings not matching any metadata movie_id
    orphan_mask = ~df_rat["movie_id"].isin(df_meta["movie_id"])
    orphan_count = int(orphan_mask.sum())
    df_orphans = df_rat.loc[orphan_mask].copy()
    df_orphans.to_csv(CLEAN_DIR / "orphan_ratings_log.csv", index=False)
    df_rat = df_rat.loc[~orphan_mask].reset_index(drop=True)
    add_log(
        "Orphan ratings without matching movie_id",
        "Quarantined unmatched rating rows into orphan_ratings_log.csv prior to inner join.",
        orphan_count,
    )

    # 4. Merge metadata and ratings on movie_id
    df = pd.merge(df_meta, df_rat, on="movie_id", how="left", validate="one_to_one")

    # 5. Strip whitespace and normalize text columns (title, language, audience_sentiment)
    title_dirty = int((df["title"].astype(str) != df["title"].astype(str).str.strip()).sum())
    df["title"] = df["title"].astype(str).str.strip()
    add_log(
        "Leading/trailing whitespace in movie titles",
        "Stripped leading and trailing whitespace from all movie titles.",
        title_dirty,
    )

    lang_dirty = int((df["language"].astype(str) != df["language"].astype(str).str.strip().str.title()).sum())
    df["language"] = df["language"].astype(str).str.strip().str.title()
    add_log(
        "Inconsistent casing/whitespace in language",
        "Trimmed whitespace and standardized language names to Title Case.",
        lang_dirty,
    )

    sent_dirty = int((df["audience_sentiment"].astype(str) != df["audience_sentiment"].astype(str).str.strip().str.title()).sum())
    df["audience_sentiment"] = df["audience_sentiment"].astype(str).str.strip().str.title()
    add_log(
        "Inconsistent casing in audience_sentiment",
        "Standardized audience_sentiment labels to Title Case (Positive/Mixed/Negative).",
        sent_dirty,
    )

    # 6. Normalize mixed date formats and fill missing release_date
    date_non_iso = int(
        (df["release_date"].isna() | ~df["release_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")).sum()
    )
    df["release_date"] = [
        parse_mixed_date(val, yr) for val, yr in zip(df["release_date"], df["release_year"])
    ]
    df["release_month"] = pd.to_datetime(df["release_date"]).dt.month.astype(int)
    add_log(
        "Mixed date formats or missing release_date",
        "Parsed DD/MM/YYYY and missing dates into ISO YYYY-MM-DD (defaulting missing to June 15 of release_year).",
        date_non_iso,
    )

    # 7. Normalize multi-genre delimiters (pipe/comma/casing) and build bridge tables
    multi_or_dirty_genres = int(
        (
            df["genres_raw"].astype(str).str.contains(r",")
            | df["genres_raw"].astype(str).str.contains(r"\s+\|")
            | (df["genres_raw"].astype(str) != df["genres_raw"].astype(str).str.strip())
        ).sum()
    )
    parsed_genre_lists = [parse_genres(g) for g in df["genres_raw"]]
    df["primary_genre"] = [g_list[0] for g_list in parsed_genre_lists]
    df["genres_list"] = ["|".join(g_list) for g_list in parsed_genre_lists]
    df["genre_count"] = [len(g_list) for g_list in parsed_genre_lists]
    add_log(
        "Mixed multi-genre delimiters and casing",
        "Normalized pipe/comma delimiters and casing into canonical genres_list and exploded into bridge_movie_genre.",
        multi_or_dirty_genres,
    )

    # 8. Fix invalid/missing runtime_min
    bad_runtime_mask = df["runtime_min"].isna() | (df["runtime_min"] <= 0)
    bad_runtime_count = int(bad_runtime_mask.sum())
    valid_runtime_median = float(df.loc[~bad_runtime_mask, "runtime_min"].median())
    df.loc[bad_runtime_mask, "runtime_min"] = valid_runtime_median
    df["runtime_min"] = df["runtime_min"].round().astype(int)
    add_log(
        "Missing or non-positive runtime_min",
        "Imputed missing or <=0 runtime values with the median valid runtime across movies.",
        bad_runtime_count,
    )

    # 9. Handle missing/zero/negative budget_usd
    bad_budget_mask = df["budget_usd"].isna() | (df["budget_usd"] <= 0)
    bad_budget_count = int(bad_budget_mask.sum())
    df["budget_imputed_flag"] = bad_budget_mask.astype(int)
    overall_budget_median = float(df.loc[~bad_budget_mask, "budget_usd"].median())
    genre_budget_medians = df.loc[~bad_budget_mask].groupby("primary_genre")["budget_usd"].median().to_dict()
    df.loc[bad_budget_mask, "budget_usd"] = df.loc[bad_budget_mask, "primary_genre"].map(
        lambda g: genre_budget_medians.get(g, overall_budget_median)
    )
    df["budget_usd"] = df["budget_usd"].round(2)
    add_log(
        "Missing, zero, or negative budget_usd",
        "Flagged budget_imputed_flag=1 and imputed invalid budgets using the primary_genre median valid budget.",
        bad_budget_count,
    )

    # 10. Handle zero, negative, or NaN revenue_usd
    nan_or_neg_rev_mask = df["revenue_usd"].isna() | (df["revenue_usd"] < 0)
    zero_rev_raw_mask = df["revenue_usd"] == 0
    zero_or_missing_rev_count = int((nan_or_neg_rev_mask | zero_rev_raw_mask).sum())
    df.loc[nan_or_neg_rev_mask, "revenue_usd"] = 0.0
    df["revenue_usd"] = df["revenue_usd"].round(2)
    df["zero_revenue_flag"] = (df["revenue_usd"] == 0.0).astype(int)
    add_log(
        "Zero, negative, or missing revenue_usd",
        "Standardized NaN/negative revenues to 0.0 and set zero_revenue_flag=1 for reconciliation without null sums.",
        zero_or_missing_rev_count,
    )

    # 11. Handle out-of-range or missing imdb_rating, tmdb_rating, critic_score, vote_count
    bad_imdb_mask = df["imdb_rating"].isna() | (df["imdb_rating"] < 0) | (df["imdb_rating"] > 10)
    bad_imdb_count = int(bad_imdb_mask.sum())
    genre_imdb_medians = df.loc[~bad_imdb_mask].groupby("primary_genre")["imdb_rating"].median().to_dict()
    overall_imdb_median = float(df.loc[~bad_imdb_mask, "imdb_rating"].median())
    df.loc[bad_imdb_mask, "imdb_rating"] = df.loc[bad_imdb_mask, "primary_genre"].map(
        lambda g: genre_imdb_medians.get(g, overall_imdb_median)
    )
    df["imdb_rating"] = df["imdb_rating"].round(1)
    add_log(
        "Out-of-range (>10 or <0) or missing imdb_rating",
        "Replaced invalid or missing IMDb ratings with the primary_genre median valid rating.",
        bad_imdb_count,
    )

    bad_tmdb_mask = df["tmdb_rating"].isna() | (df["tmdb_rating"] < 0) | (df["tmdb_rating"] > 10)
    bad_tmdb_count = int(bad_tmdb_mask.sum())
    df.loc[bad_tmdb_mask, "tmdb_rating"] = df.loc[bad_tmdb_mask, "imdb_rating"]
    df["tmdb_rating"] = df["tmdb_rating"].round(1)
    add_log(
        "Missing or out-of-range tmdb_rating",
        "Filled missing TMDB ratings using the cleaned IMDb rating for the same movie.",
        bad_tmdb_count,
    )

    bad_votes_mask = df["vote_count"].isna() | (df["vote_count"] < 0)
    bad_votes_count = int(bad_votes_mask.sum())
    valid_votes_median = float(df.loc[~bad_votes_mask, "vote_count"].median())
    df.loc[bad_votes_mask, "vote_count"] = valid_votes_median
    df["vote_count"] = df["vote_count"].round().astype(int)
    add_log(
        "Negative or missing vote_count",
        "Imputed negative or missing vote counts with the median valid vote count.",
        bad_votes_count,
    )

    bad_critic_mask = df["critic_score"].isna() | (df["critic_score"] < 0) | (df["critic_score"] > 100)
    bad_critic_count = int(bad_critic_mask.sum())
    df.loc[bad_critic_mask, "critic_score"] = (df.loc[bad_critic_mask, "imdb_rating"] * 10).round()
    df["critic_score"] = df["critic_score"].round().astype(int)
    add_log(
        "Missing or invalid critic_score",
        "Imputed missing critic scores as imdb_rating * 10.",
        bad_critic_count,
    )

    # 12. Derived KPI columns
    df["net_profit_usd"] = (df["revenue_usd"] - df["budget_usd"]).round(2)
    df["roi_pct"] = (((df["revenue_usd"] - df["budget_usd"]) / df["budget_usd"]) * 100.0).round(2)
    df["weighted_rating"] = (0.6 * df["imdb_rating"] + 0.4 * df["tmdb_rating"]).round(2)

    fact_cols = [
        "movie_id", "title", "release_date", "release_year", "release_month",
        "primary_genre", "genres_list", "genre_count", "language", "mpaa_rating",
        "runtime_min", "budget_usd", "revenue_usd", "net_profit_usd", "roi_pct",
        "imdb_rating", "tmdb_rating", "weighted_rating", "vote_count",
        "critic_score", "audience_sentiment", "budget_imputed_flag", "zero_revenue_flag",
    ]
    df_fact = df[fact_cols].sort_values("movie_id").reset_index(drop=True)

    # 13. Build dim_genre and bridge_movie_genre
    all_genres = sorted({g for g_list in parsed_genre_lists for g in g_list})
    df_dim_genre = pd.DataFrame({
        "genre_id": [f"GEN-{idx:02d}" for idx in range(1, len(all_genres) + 1)],
        "genre_name": all_genres,
    })
    genre_to_id = dict(zip(df_dim_genre["genre_name"], df_dim_genre["genre_id"]))

    bridge_rows = []
    for movie_id, g_list in zip(df["movie_id"], parsed_genre_lists):
        for pos, g_name in enumerate(g_list):
            bridge_rows.append({
                "movie_id": movie_id,
                "genre_id": genre_to_id[g_name],
                "is_primary_genre": 1 if pos == 0 else 0,
            })
    df_bridge = pd.DataFrame(bridge_rows).sort_values(["movie_id", "is_primary_genre"], ascending=[True, False]).reset_index(drop=True)

    # 14. Build dim_date (year grain for star schema & Power BI)
    years = sorted(df_fact["release_year"].unique())
    df_dim_date = pd.DataFrame({
        "release_year": [int(y) for y in years],
        "decade": [f"{(int(y) // 10) * 10}s" for y in years],
        "era_label": [
            "Pre-Streaming Era (2005-2012)" if y <= 2012
            else ("Streaming Rise (2013-2019)" if y <= 2019 else "Pandemic & Recovery (2020-2025)")
            for y in years
        ],
    })

    # Write clean CSV outputs
    df_fact.to_csv(CLEAN_DIR / "movies_clean.csv", index=False)
    df_dim_genre.to_csv(CLEAN_DIR / "dim_genre.csv", index=False)
    df_bridge.to_csv(CLEAN_DIR / "bridge_movie_genre.csv", index=False)
    df_dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)

    df_log = pd.DataFrame(log_entries)
    df_log.to_csv(CLEAN_DIR / "data_quality_log.csv", index=False)

    reconciliation = {
        "raw_metadata_rows": raw_meta_count,
        "metadata_duplicates_removed": meta_dup_count,
        "raw_ratings_rows": raw_rat_count,
        "ratings_duplicates_removed": rat_dup_count,
        "orphan_ratings_quarantined": orphan_count,
        "clean_fact_movies_rows": len(df_fact),
        "dim_genre_rows": len(df_dim_genre),
        "bridge_movie_genre_rows": len(df_bridge),
        "dim_date_rows": len(df_dim_date),
        "total_studio_revenue_usd": round(float(df_fact["revenue_usd"].sum()), 2),
        "total_studio_budget_usd": round(float(df_fact["budget_usd"].sum()), 2),
        "total_studio_profit_usd": round(float(df_fact["net_profit_usd"].sum()), 2),
    }
    with open(CLEAN_DIR / "reconciliation_summary.json", "w", encoding="utf-8") as f:
        json.dump(reconciliation, f, indent=2)

    print(f"[02_clean_data] Clean fact_movies rows: {len(df_fact)}")
    print(f"[02_clean_data] dim_genre rows: {len(df_dim_genre)} | bridge rows: {len(df_bridge)}")
    print(f"[02_clean_data] Logged {len(df_log)} data quality rules -> data/clean/data_quality_log.csv")


if __name__ == "__main__":
    clean_pipeline()

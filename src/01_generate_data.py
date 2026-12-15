"""
01_generate_data.py
Generates two realistic, reproducible (fixed-seed) IMDb/TMDB-style raw CSV datasets
with intentional data quality anomalies for the Movie Ratings & Box-Office Analysis pipeline:
  1. data/raw/movies_metadata_raw.csv
  2. data/raw/movie_ratings_raw.csv
"""

from pathlib import Path
import random
import numpy as np
import pandas as pd

SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

GENRES = [
    "Action",
    "Adventure",
    "Animation",
    "Comedy",
    "Crime",
    "Drama",
    "Fantasy",
    "Horror",
    "Mystery",
    "Romance",
    "Sci-Fi",
    "Thriller",
]

# Realistic genre profiles: (base_budget_M, budget_sigma, base_roi_mult, base_rating)
GENRE_PROFILES = {
    "Action": (72.0, 0.55, 2.35, 6.7),
    "Adventure": (85.0, 0.50, 2.55, 6.9),
    "Animation": (78.0, 0.45, 2.85, 7.3),
    "Comedy": (28.0, 0.50, 2.25, 6.5),
    "Crime": (32.0, 0.48, 2.05, 7.2),
    "Drama": (22.0, 0.52, 2.15, 7.4),
    "Fantasy": (82.0, 0.52, 2.40, 6.8),
    "Horror": (14.0, 0.48, 3.45, 6.2),
    "Mystery": (26.0, 0.45, 2.10, 7.1),
    "Romance": (20.0, 0.45, 2.20, 6.8),
    "Sci-Fi": (90.0, 0.55, 2.50, 7.1),
    "Thriller": (34.0, 0.48, 2.18, 6.9),
}

TITLE_ADJECTIVES = [
    "Silent", "Crimson", "Golden", "Midnight", "Eternal", "Broken", "Shadow", "Electric",
    "Velvet", "Iron", "Lost", "Last", "Hidden", "Savage", "Bright", "Frozen",
    "Hollow", "Burning", "Shattered", "Rising", "Distant", "Obsidian", "Silver", "Wild",
    "Neon", "Final", "Sacred", "Secret", "Wandering", "Quantum", "Cobalt", "Scarlet",
    "Forgotten", "Endless", "Fallen", "Rogue", "Parallel", "Phantom", "Atomic", "Velvet",
]

TITLE_NOUNS = [
    "Horizon", "Echo", "Empire", "Protocol", "Labyrinth", "Pulse", "Odyssey", "Mirage",
    "Chronicle", "Vanguard", "Legacy", "Requiem", "Frontier", "Summit", "Tempest", "Cipher",
    "Sanctuary", "Reckoning", "Drift", "Paradox", "Signal", "Beacon", "Ascent", "Catalyst",
    "Harbor", "Voyage", "Verdict", "Solstice", "Spectrum", "Genesis", "Syndicate", "Horizon",
    "Canyon", "Starlight", "Crown", "Shadow", "Matrix", "Orbit", "Covenant", "Fortress",
]

TITLE_SUFFIXES = [
    "", "", "", "", "II", "Returns", "Rising", "Origins", "Awakening", "Zero",
    "Protocol", "Unbound", "Redemption", "Aftermath",
]

LANGUAGES = ["English", "Hindi", "Spanish", "French", "Japanese", "Korean"]
LANGUAGE_WEIGHTS = [0.68, 0.12, 0.06, 0.05, 0.05, 0.04]
MPAA_RATINGS = ["G", "PG", "PG-13", "R"]
MPAA_WEIGHTS = [0.06, 0.22, 0.44, 0.28]


def generate_datasets(num_unique_movies: int = 1200) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    random.seed(SEED)

    # Generate unique realistic titles
    used_titles = set()
    titles = []
    idx = 0
    while len(titles) < num_unique_movies:
        adj = TITLE_ADJECTIVES[idx % len(TITLE_ADJECTIVES)]
        noun = TITLE_NOUNS[(idx // len(TITLE_ADJECTIVES) + rng.integers(0, len(TITLE_NOUNS))) % len(TITLE_NOUNS)]
        suf = TITLE_SUFFIXES[int(rng.integers(0, len(TITLE_SUFFIXES)))]
        candidate = f"The {adj} {noun}".strip() if idx % 3 == 0 else f"{adj} {noun}"
        if suf:
            candidate = f"{candidate}: {suf}"
        if candidate not in used_titles:
            used_titles.add(candidate)
            titles.append(candidate)
        else:
            candidate_num = f"{candidate} ({2000 + (idx % 25)})"
            if candidate_num not in used_titles:
                used_titles.add(candidate_num)
                titles.append(candidate_num)
        idx += 1

    metadata_rows = []
    ratings_rows = []

    for i in range(1, num_unique_movies + 1):
        movie_id = f"MOV-{i:04d}"
        title = titles[i - 1]
        release_year = int(rng.integers(2005, 2026))
        release_month = int(rng.integers(1, 13))
        release_day = int(rng.integers(1, 29))

        # Select 1 to 3 distinct genres
        n_genres = int(rng.choice([1, 2, 3], p=[0.28, 0.47, 0.25]))
        movie_genres = list(rng.choice(GENRES, size=n_genres, replace=False))
        primary_genre = movie_genres[0]

        # Inject delimiter & whitespace/casing inconsistencies in raw genres
        sep_roll = rng.random()
        if sep_roll < 0.62:
            genres_raw = "|".join(movie_genres)
        elif sep_roll < 0.88:
            genres_raw = ", ".join(movie_genres)
        else:
            genres_raw = " | ".join([g.lower() if rng.random() < 0.5 else f" {g.upper()} " for g in movie_genres])

        # Budget & Revenue calibrated by primary genre profile + year inflation factor
        base_b, b_sigma, base_roi, base_rat = GENRE_PROFILES[primary_genre]
        year_factor = 1.0 + (release_year - 2005) * 0.018
        budget_m = float(np.clip(rng.lognormal(mean=np.log(base_b * year_factor), sigma=b_sigma), 1.5, 320.0))
        budget_usd = round(budget_m * 1_000_000, 2)

        # Ratings correlated mildly with audience reception & box office multiplier
        quality_shock = float(rng.normal(0.0, 0.82))
        imdb_rating = float(np.clip(round(base_rat + quality_shock, 1), 2.1, 9.5))
        tmdb_rating = float(np.clip(round(imdb_rating + rng.normal(0.0, 0.35), 1), 2.0, 9.6))
        critic_score = int(np.clip(round(imdb_rating * 10 + rng.normal(0, 6)), 15, 99))

        # Box office revenue driven by budget, genre ROI, rating quality, and stochastic viral factor
        rating_boost = max(0.35, 1.0 + (imdb_rating - 6.5) * 0.36)
        viral_noise = float(rng.lognormal(mean=0.0, sigma=0.46))
        revenue_usd = round(budget_usd * base_roi * rating_boost * viral_noise, 2)
        vote_count = int(np.clip(round((revenue_usd / 1_000_000) * rng.uniform(900, 2600) + rng.integers(500, 12000)), 250, 1_850_000))

        language = str(rng.choice(LANGUAGES, p=LANGUAGE_WEIGHTS))
        mpaa = str(rng.choice(MPAA_RATINGS, p=MPAA_WEIGHTS))
        runtime_min = int(np.clip(round(rng.normal(118, 21)), 75, 205))

        # Date format inconsistencies
        if rng.random() < 0.88:
            release_date_str = f"{release_year:04d}-{release_month:02d}-{release_day:02d}"
        elif rng.random() < 0.7:
            release_date_str = f"{release_day:02d}/{release_month:02d}/{release_year:04d}"
        else:
            release_date_str = None

        # Inject intentional dirty-data test cases
        if rng.random() < 0.04:
            # Missing or whitespace-padded title variations (keep valid for non-null checks or test edge cases)
            title = f"  {title}  "
        if rng.random() < 0.05:
            language = f" {language.lower()} " if rng.random() < 0.5 else language.upper()

        # Test Case 1: Missing/invalid budget (0, NaN, or negative) (~6% of records)
        b_roll = rng.random()
        if b_roll < 0.025:
            budget_raw = np.nan
        elif b_roll < 0.048:
            budget_raw = 0.0
        elif b_roll < 0.056:
            budget_raw = -abs(round(budget_usd * 0.1, 2))
        else:
            budget_raw = budget_usd

        # Test Case 2: Zero or missing revenue (0 or NaN) (~5% of records)
        r_roll = rng.random()
        if r_roll < 0.025:
            revenue_raw = 0.0
        elif r_roll < 0.045:
            revenue_raw = np.nan
        elif r_roll < 0.050:
            revenue_raw = -250000.0
        else:
            revenue_raw = revenue_usd

        # Runtime anomalies (~1.5%)
        if rng.random() < 0.015:
            runtime_raw = -10 if rng.random() < 0.5 else np.nan
        else:
            runtime_raw = float(runtime_min)

        # Rating anomalies (~3%)
        imdb_raw = imdb_rating
        tmdb_raw = tmdb_rating
        votes_raw = float(vote_count)
        critic_raw = float(critic_score)

        rat_roll = rng.random()
        if rat_roll < 0.012:
            imdb_raw = 11.4  # Out of valid 0-10 range
        elif rat_roll < 0.024:
            imdb_raw = np.nan
        if rng.random() < 0.02:
            tmdb_raw = np.nan
        if rng.random() < 0.015:
            votes_raw = -100.0
        if rng.random() < 0.02:
            critic_raw = np.nan

        sentiment = "Positive" if imdb_rating >= 7.0 else ("Mixed" if imdb_rating >= 5.5 else "Negative")
        if rng.random() < 0.04:
            sentiment = sentiment.lower()

        metadata_rows.append({
            "movie_id": movie_id,
            "title": title,
            "release_date": release_date_str,
            "release_year": release_year,
            "genres_raw": genres_raw,
            "language": language,
            "mpaa_rating": mpaa,
            "runtime_min": runtime_raw,
            "budget_usd": budget_raw,
            "revenue_usd": revenue_raw,
        })

        ratings_rows.append({
            "rating_id": f"RAT-{i:04d}",
            "movie_id": movie_id,
            "imdb_rating": imdb_raw,
            "tmdb_rating": tmdb_raw,
            "vote_count": votes_raw,
            "critic_score": critic_raw,
            "audience_sentiment": sentiment,
        })

    df_meta = pd.DataFrame(metadata_rows)
    df_rat = pd.DataFrame(ratings_rows)

    # Inject duplicate movie_id rows into metadata (18 exact/near duplicates)
    dup_meta_indices = rng.choice(df_meta.index, size=18, replace=False)
    df_meta_dups = df_meta.loc[dup_meta_indices].copy()
    df_meta = pd.concat([df_meta, df_meta_dups], ignore_index=True)

    # Inject duplicate movie_id rows into ratings (14 duplicates)
    dup_rat_indices = rng.choice(df_rat.index, size=14, replace=False)
    df_rat_dups = df_rat.loc[dup_rat_indices].copy()
    df_rat = pd.concat([df_rat, df_rat_dups], ignore_index=True)

    # Inject 8 orphan rating rows whose movie_id does not exist in metadata
    orphan_rows = []
    for k in range(1, 9):
        orphan_rows.append({
            "rating_id": f"RAT-ORPHAN-{k:02d}",
            "movie_id": f"MOV-99{k:02d}",
            "imdb_rating": 6.5,
            "tmdb_rating": 6.4,
            "vote_count": 1200.0,
            "critic_score": 65.0,
            "audience_sentiment": "Mixed",
        })
    df_rat = pd.concat([df_rat, pd.DataFrame(orphan_rows)], ignore_index=True)

    # Shuffle rows deterministically so duplicates/orphans are distributed realistically
    df_meta = df_meta.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    df_rat = df_rat.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    meta_path = RAW_DIR / "movies_metadata_raw.csv"
    rat_path = RAW_DIR / "movie_ratings_raw.csv"
    df_meta.to_csv(meta_path, index=False)
    df_rat.to_csv(rat_path, index=False)

    print(f"[01_generate_data] Generated {len(df_meta)} metadata rows -> {meta_path}")
    print(f"[01_generate_data] Generated {len(df_rat)} ratings rows  -> {rat_path}")


if __name__ == "__main__":
    generate_datasets()

#!/usr/bin/env python3
"""
generate_sample_data.py
=======================

SYNTHETIC / SAMPLE DATA GENERATOR for the Analyzing_Medium notebooks (2026 refresh).

The original 2018 project scraped ~1.4M Medium articles into TAG_SCRAPES/*.csv.
Those raw files are NOT part of this repository, so this script creates a
clearly-labelled *synthetic* dataset with the same schema and roughly the same
statistical shape (heavy-tailed claps, ~60% of stories under 10 claps, a top-1%
cutoff near ~2k claps, 2-3 minute median reading time, etc.) so that every
notebook runs end-to-end WITHOUT scraping Medium.

It writes:
  TAG_SCRAPES/<tag>.csv   raw per-tag archive files (91 unique tags from the
                          original 95-name scraping list - "python" was listed twice), 14 columns each
  Medium_Clean.csv        pre-cleaned frame (what Data_cleaning.ipynb produces)
  DS_Clean.csv            data-science corpus (what the Leaderboard notebook expects)

  This is FAKE data for demos/tests. Do NOT mistake the numbers for real Medium
  engagement. For the real 1.4M-row dataset see:
      https://www.kaggle.com/datasets/harrisonjansma/medium-stories

Run from the repository root:
  python generate_sample_data.py                 # default ~365k unique stories
  python generate_sample_data.py --stories 50000 # smaller/faster run
  python generate_sample_data.py --seed 2026     # reproducible
"""

from __future__ import annotations

import argparse
import os
import re

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# The 94 unique tags scraped by the original project (the 2018 notebook lists
# 95 names because "python" was accidentally repeated).
# --------------------------------------------------------------------------- #
TAGS = [
    "android", "apple", "architecture", "art", "bitcoin", "blacklivesmatter",
    "blockchain", "blog", "blogging", "books", "branding", "business",
    "college", "creativity", "cryptocurrency", "culture", "deep-learning",
    "design", "dogs", "donald-trump", "economics", "education", "energy",
    "entrepreneurship", "environment", "ethereum", "feminism", "fiction",
    "food", "football", "gadgets", "google", "government", "happiness",
    "health", "history", "humor", "inspiration", "interior-design",
    "investing", "ios", "javascript", "jobs", "journalism", "leadership",
    "life", "life-lessons", "love", "machine-learning", "marketing", "medium",
    "mobile", "motivation", "movies", "music", "nba", "news", "nutrition",
    "parenting", "personal-development", "photography", "poem", "poetry",
    "politics", "product-design", "productivity", "programming", "psychology",
    "python", "racism", "react", "relationships", "science", "self-improvement",
    "social-media", "software-engineering", "sports", "startup", "tech",
    "technology", "travel", "trump", "ux", "venture-capital", "visual-design",
    "web-design", "web-development", "women", "wordpress", "work", "writing",
]

FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Quinn",
    "Spencer", "Parker", "Dylan", "Jamie", "Emma", "Olivia", "Noah", "Liam",
    "Ava", "Sophia", "Isabella", "Mia", "Charlotte", "Amelia", "Evelyn",
    "Harper", "James", "Benjamin", "Elijah", "Lucas", "Mason", "Logan",
    "Daniel", "Henry", "Samuel", "Owen", "Matteo", "Luca", "Elias", "Nora",
    "Grace", "Chloe", "Zoe", "Lily", "Layla", "Stella", "Hazel", "Violet",
    "Aaron", "Abdul", "Ahmed", "Aisha", "Amir", "Anya", "Arjun", "Asha",
    "Beatriz", "Carlos", "Diego", "Elena", "Emeka", "Fatima", "Gabriela",
    "Hiro", "Ivan", "Jin", "Kofi", "Lena", "Mateo", "Nadia", "Omar", "Priya",
    "Rafael", "Sana", "Tariq", "Yuki", "Zainab", "Chidi", "Mei", "Sofia",
    "Leilah", "Idris", "Ines", "Jonas", "Kara", "Milo", "Noemi", "Rosa",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
    "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark",
    "Ramirez", "Lewis", "Robinson", "Walker", "Young", "Allen", "King",
    "Wright", "Scott", "Torres", "Nguyen", "Hill", "Flores", "Green",
    "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell", "Mitchell",
    "Carter", "Roberts", "Okafor", "Ng", "Kim", "Singh", "Ali", "Khan",
    "Sato", "Tanaka", "Silva", "Mendes", "Costa", "Novak", "Kovacs",
]

# Realistic-looking Medium publication names (synthetic usage, not real data).
PUBLICATIONS = [
    "The Startup", "The Writing Cooperative", "Better Humans", "Anonymous",
    "UX Collective", "Towards Data Science", "HackerNoon", "The Ascent",
    "Data Driven Investor", "Mind Cafe", "Human Parts", "Publishers Club",
    "Geek Culture", "The Collector", "Psyche", "GEN", "Gravity", "Mixed",
    "P — M", "The Innovation", "Technology Hits", "CodeX", "Ilyas J.",
    "StreetScience", "Revolutionary", "Curious", "AGE.le", "The Hypothesis",
]

# Generic English-ish tokens used to fabricate titles/subtitles/slugs.
WORDS = [
    "data", "science", "machine", "learning", "writing", "readers", "stories",
    "life", "feeling", "wisdom", "failure", "success", "growth", "mindset",
    "python", "javascript", "startup", "venture", "capital", "design",
    "product", "marketing", "strategy", "happiness", "health", "relationships",
    "parenting", "education", "economy", "crypto", "blockchain", "network",
    "photography", "poetry", "work", "career", "leaders", "teams", "culture",
    "technology", "internet", "privacy", "society", "politics", "future",
    "computer", "software", "engineering", "code", "debugging", "creative",
    "energy", "art", "music", "food", "travel", "books", "history", "science",
    "psychology", "philosophy", "stories", "lessons", "ideas", "how", "why",
    "what", "guide", "short", "long", "deep", "quiet", "shared", "untold",
    "hidden", "practical", "honest", "bold", "curious", "kind", "simple",
]


def _text(rng, n, lo, hi, sep=" "):
    """Generate n random phrases of lo..hi tokens (vectorized word sampling)."""
    if n == 0:
        return []
    k = rng.integers(lo, hi + 1, size=n)
    words = rng.choice(WORDS, size=(n, hi))
    return [sep.join(w[:kk]) for w, kk in zip(words.tolist(), k.tolist())]


def _date_components(rng, n, start_iso, end_iso):
    """Uniform random dates in [start, end) -> (Year, Month, Day) int arrays."""
    start = np.datetime64(start_iso)
    delta = (np.datetime64(end_iso) - start).astype("timedelta64[D]").astype(int)
    offsets = rng.integers(0, delta, size=n)
    dates = (start + offsets.astype("timedelta64[D]")).astype("datetime64[D]")
    s = pd.Series(dates)
    return (
        s.dt.year.to_numpy(),
        s.dt.month.to_numpy(),
        s.dt.day.to_numpy(),
    )


def _claps(rng, n, q99_target):
    """Heavy-tailed claps distribution, re-scaled so the 99th %ile ~ q99_target."""
    r = rng.random(n)
    small = r < 0.62
    mid = (r >= 0.62) & (r < 0.93)
    big = (r >= 0.93) & (r < 0.995)
    huge = r >= 0.995

    claps = np.empty(n, dtype=float)
    claps[small] = rng.integers(0, 10, size=int(small.sum()))
    claps[mid] = np.exp(rng.normal(3.6, 0.8, size=int(mid.sum())))
    claps[big] = np.exp(rng.normal(6.2, 1.2, size=int(big.sum())))
    claps[huge] = np.exp(rng.normal(8.4, 1.6, size=int(huge.sum())))

    q99 = np.quantile(claps, 0.99)
    claps = np.clip(claps * (q99_target / q99), 0, 260000)
    return np.floor(claps + 0.5).astype(int)


def _authors(rng, n_stories, base=None, names=None):
    """Power-law author pool. Returns author names + per-story author index."""
    n_auth = max(int(n_stories / 3.1), 2)
    counts = np.clip(rng.zipf(a=1.9, size=n_auth), 1, 90)
    counts = np.floor(counts * (n_stories / counts.sum())).astype(int)
    remainder = int(n_stories - counts.sum())
    counts[:remainder] += 1  # distribute the leftover to the top authors

    ids = np.repeat(np.arange(n_auth), counts)
    rng.shuffle(ids)
    if len(ids) < n_stories:
        ids = np.concatenate([ids, rng.integers(0, n_auth, size=n_stories - len(ids))])
    ids = ids[:n_stories]

    if names is None:
        firsts = rng.choice(FIRST_NAMES, size=n_auth)
        lasts = rng.choice(LAST_NAMES, size=n_auth)
        names = [f"{f} {l}" for f, l in zip(firsts, lasts)]
        # force uniqueness so authors are real identities
        used = set()
        for i in range(len(names)):
            if names[i] in used:
                names[i] = f"{names[i]} {rng.integers(1000, 99999)}"
            used.add(names[i])
    return np.array(names), ids


def _urls(rng, handles, n):
    k = rng.integers(3, 7, size=n)  # 3..6 slug words
    words = rng.choice(WORDS, size=(n, 6))
    slugs = ['-'.join(w[:kk]) for w, kk in zip(words.tolist(), k.tolist())]
    alphabet = np.array(list("0123456789abcdefghijklmnopqrstuvwxyz"))
    tok_idx = rng.integers(0, len(alphabet), size=(n, 12))
    tokens = [''.join(r.tolist()) for r in alphabet[tok_idx]]
    urls = [f"https://medium.com/{h}/{s}-{t}" for h, s, t in zip(handles, slugs, tokens)]
    author_urls = [f"https://medium.com/{h}" for h in handles]
    # add tracking query strings to roughly half, like the original scrapes
    hit = rng.random(n) < 0.5
    for i in range(n):
        if hit[i]:
            urls[i] += "?source=rss-block"
            author_urls[i] += "?source=main_feed"
    return urls, author_urls


def build_corpus(rng, *, n, start, end, q99_target):
    """Build one raw (pre-clean) story corpus DataFrame."""
    tag_idx1 = rng.integers(0, len(TAGS), size=n)
    needs2 = rng.random(n) < 0.14          # ~14% of stories appear under 2 tags
    needs3 = rng.random(n) < 0.02          # ~2% under 3 tags

    idx2 = rng.integers(0, len(TAGS) - 1, size=n)
    idx2 = np.where(idx2 >= tag_idx1, idx2 + 1, idx2)
    idx3 = rng.integers(0, len(TAGS) - 2, size=n)
    for _ in range(4):  # guarantee distinct from tag_idx1 and idx2
        idx3 = np.where(idx3 >= tag_idx1, idx3 + 1, idx3)
        idx3 = np.where(idx3 >= idx2, idx3 + 1, idx3)
        idx3 = np.mod(idx3, len(TAGS))

    first = tag_idx1
    second = np.where(needs2, idx2, -1)
    third = np.where(needs3, idx3, -1)
    flat = np.column_stack([first, second, third])
    lengths = np.ones(n, dtype=int) + needs2.astype(int) + needs3.astype(int)

    mask_valid = np.arange(3)[None, :] < lengths[:, None]
    row_tags = flat[mask_valid]
    story_idx = np.repeat(np.arange(n), lengths)
    n_rows = len(row_tags)

    year, month, day = _date_components(rng, n, start, end)
    authors, author_ids = _authors(rng, n)
    handles = [re.sub(r"[^a-z0-9]+", "-", a.lower()).strip("-") for a in authors]
    urls, author_urls = _urls(rng, np.array(handles)[author_ids], n)

    titles = _text(rng, n, 3, 9)
    subtitles = _text(rng, n, 8, 18)
    reading_time = 1 + np.minimum(rng.poisson(1.7, size=n), 25)
    claps = _claps(rng, n, q99_target)
    claps_str = np.array(
        [f"{c / 1000:.1f}K" if c >= 1000 else str(int(c)) for c in claps]
    )
    comments = (rng.random(n) < 0.08).astype(int)
    images = np.where(rng.random(n) < 0.75, "yes", "no")
    in_pub = rng.random(n) < 0.28
    pub_names = rng.choice(PUBLICATIONS, size=n)
    pubs = np.full(n, np.nan, dtype=object)
    pubs[in_pub] = pub_names[in_pub]

    raw = pd.DataFrame({
        "Title": np.array(titles)[story_idx],
        "Subtitle": np.array(subtitles)[story_idx],
        "Image": images[story_idx],
        "Author": authors[author_ids][story_idx],
        "Publication": pubs[story_idx],
        "Year": year[story_idx],
        "Month": month[story_idx],
        "Day": day[story_idx],
        "Tag": np.array(TAGS)[row_tags],
        "Reading_Time": reading_time[story_idx],
        "Claps": claps_str[story_idx],
        "Comment": comments[story_idx],
        "url": np.array(urls)[story_idx],
        "Author_url": np.array(author_urls)[story_idx],
    })
    return raw, pd.DataFrame({"story": story_idx, "Tag": np.array(TAGS)[row_tags]})


def write_sample(output_dir: str, seed: int, n_stories: int, n_ds: int) -> None:
    rng = np.random.default_rng(seed)
    os.makedirs(os.path.join(output_dir, "TAG_SCRAPES"), exist_ok=True)

    print(f"[sample-data] generating {n_stories:,} unique stories "
          f"(~{round(n_stories * 1.16):,} raw tag-rows) across {len(TAGS)} tags ...")
    raw, story_tags = build_corpus(
        rng, n=n_stories, start="2026-01-01", end="2027-01-01", q99_target=2200
    )

    # 1) TAG_SCRAPES/<tag>.csv  -------------------------------------------------
    tag_dir = os.path.join(output_dir, "TAG_SCRAPES")
    n_files = 0
    for tag, group in raw.groupby("Tag", sort=True):
        group.to_csv(os.path.join(tag_dir, f"{tag}.csv"), index=False)
        n_files += 1
    print(f"  [1/3] wrote {n_files} raw tag archives to TAG_SCRAPES/")

    # 2) Medium_Clean.csv (same frame the cleaning notebook produces) ----------
    meta_cols = [c for c in raw.columns if c != "Tag"]
    story_meta = raw[meta_cols].drop_duplicates(subset=["url", "Year", "Month", "Day"], keep="first")
    oh = pd.get_dummies(story_tags, columns=["Tag"]).groupby("story").sum()
    clean = pd.concat([story_meta.reset_index(drop=True), oh.reset_index(drop=True)], axis=1)
    clean.to_csv(os.path.join(output_dir, "Medium_Clean.csv"))
    print(f"  [2/3] wrote Medium_Clean.csv ({clean.shape[0]:,} unique stories, "
          f"{sum(c.startswith('Tag_') for c in clean.columns)} tag columns)")

    # 3) DS_Clean.csv (data-science-only corpus for the Leaderboard notebook) ---
    rng2 = np.random.default_rng(seed + 1)
    n_ds_extra = max(int(n_ds * 0.45), 1)  # bump mass into Jul/Aug/Sep 2026
    n_ds_base = n_ds - n_ds_extra

    base = _date_components(rng2, n_ds_base, "2026-01-01", "2026-07-01")
    extra = _date_components(rng2, n_ds_extra, "2026-07-01", "2026-10-01")
    y = np.concatenate([base[0], extra[0]])
    m = np.concatenate([base[1], extra[1]])
    d = np.concatenate([base[2], extra[2]])

    authors_ds, ids_ds = _authors(rng2, n_ds)
    handles_ds = [re.sub(r"[^a-z0-9]+", "-", a.lower()).strip("-") for a in authors_ds]
    urls_ds, aurls_ds = _urls(rng2, np.array(handles_ds)[ids_ds], n_ds)
    claps_ds = _claps(rng2, n_ds, 3200)
    rt_ds = 1 + np.minimum(rng2.poisson(1.8, size=n_ds), 25)
    in_pub_ds = rng2.random(n_ds) < 0.35
    pub_names_ds = rng2.choice(PUBLICATIONS, size=n_ds)
    pub_ds = np.full(n_ds, np.nan, dtype=object)
    pub_ds[in_pub_ds] = pub_names_ds[in_pub_ds]

    ds = pd.DataFrame({
        "Title": _text(rng2, n_ds, 3, 9),
        "Subtitle": _text(rng2, n_ds, 8, 18),
        "Image": np.where(rng2.random(n_ds) < 0.75, "yes", "no"),
        "Author": authors_ds[ids_ds],
        "Publication": pub_ds,
        "Year": y, "Month": m, "Day": d,
        "Reading_Time": rt_ds,
        "Claps": claps_ds,
        "url": np.array(urls_ds),
        "Author_url": np.array(aurls_ds),
    })
    ds.to_csv(os.path.join(output_dir, "DS_Clean.csv"))
    print(f"  [3/3] wrote DS_Clean.csv ({len(ds):,} data-science stories, "
          f"Jan-2026 to Sep-2026)")

    # quick sanity report
    claps_num = clean.Claps.str.replace(r"[Kk]$", "", regex=True).astype(float)
    claps_num = claps_num.mul(np.where(clean.Claps.str.endswith("K"), 1000, 1))
    print("\n  Quick sanity check (synthetic numbers):")
    print(f"    % stories < 10 claps : {100 * np.mean(claps_num < 10):.1f}")
    print(f"    99th percentile claps : {int(claps_num.quantile(0.99)):,}")
    print(f"    median reading time  : {int(clean.Reading_Time.median())} min")
    print(f"    unique authors       : {clean.Author.nunique():,}")
    print(f"    % in a publication   : {100 * clean.Publication.notna().mean():.1f}")
    print("\nREMINDER: this is synthetic sample data for local demos/tests, "
          "not real Medium metrics.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stories", type=int, default=365_000,
                        help="number of unique synthetic stories (default 365,000)")
    parser.add_argument("--ds-stories", type=int, default=16_000,
                        help="number of data-science stories for DS_Clean.csv (default 16,000)")
    parser.add_argument("--seed", type=int, default=2026,
                        help="random seed for reproducibility (default 2026)")
    parser.add_argument("--out", default=".",
                        help="output directory (default: repository root)")
    args = parser.parse_args()
    write_sample(args.out, seed=args.seed, n_stories=args.stories, n_ds=args.ds_stories)


if __name__ == "__main__":
    main()
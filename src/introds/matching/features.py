"""Pair features: one row per (BibTeX entry, reference of the same paper)."""

import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from rapidfuzz.process import cdist
from sklearn.feature_extraction.text import TfidfVectorizer

from . import clean

# Every feature, grouped for the ablation. Each one is documented in README.md (tests check it).
GROUPS = {
    "identifier": ["id_match", "has_id"],
    "title": [
        "title_jaccard",
        "title_ratio",
        "title_token_sort",
        "title_partial",
        "title_tfidf",
        "title_gap",
    ],
    "authors": ["author_overlap", "first_author", "author_count_diff"],
    "year": ["year_diff", "year_missing"],
    "text": ["text_token_set", "entry_damaged", "n_candidates"],
}
FEATURES = [f for group in GROUPS.values() for f in group]
KEYS = ["arxiv_id", "citation_key", "ref_arxiv_id"]


def fit_tfidf(texts):
    """Character n-grams of titles, fitted on training papers only."""
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True)
    return vec.fit([t for t in texts if t] or ["empty"])


def _jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


# What each experiment removes from the entries: nothing (the required one), identifiers, or
# identifiers and title (match on authors, year and venue only)
VARIANTS = {"required": None, "hidden_identifiers": False, "hidden_identifiers_and_title": True}


def paper_rows(arxiv_id, entries, refs, tfidf, hide=None):
    """DataFrame of pair features for one paper (empty when it has no entry or no reference)."""
    if not entries or not refs:
        return pd.DataFrame(columns=KEYS + FEATURES)
    if hide is not None:
        entries = [clean.strip_identifiers(e, title=hide) for e in entries]
    ref_ids = [r["ref_arxiv_id"] for r in refs]
    r_title = [clean.norm(r["ref_title"]) for r in refs]
    r_tok = [set(clean.tokens(t)) for t in r_title]
    r_fam = [clean.families(r["ref_authors"]) for r in refs]
    r_year = [clean.year_of(r["ref_submission_date"]) for r in refs]
    e_title = [clean.norm(e["title"]) for e in entries]
    e_text = [
        clean.norm(" ".join(clean.text_of(e.get(f)) for f in ("title", "journal")))
        + " "
        + " ".join(clean.as_list(e.get("authors")))
        for e in entries
    ]
    ratio = cdist(e_title, r_title, scorer=fuzz.ratio)
    sort = cdist(e_title, r_title, scorer=fuzz.token_sort_ratio)
    partial = cdist(e_title, r_title, scorer=fuzz.partial_ratio)
    token_set = cdist(e_text, r_title, scorer=fuzz.token_set_ratio)
    cosine = (tfidf.transform(e_title) @ tfidf.transform(r_title).T).toarray()
    rows = []
    for i, e in enumerate(entries):
        ids = set(clean.arxiv_ids(e))
        tok = set(clean.tokens(e_title[i]))
        names = [clean.family_name(a) for a in clean.as_list(e.get("authors"))]
        fam = {n for n in names if len(n) > 1}
        first = names[0] if names else ""
        year = clean.year_of(e.get("year"))
        damaged = clean.damage(e) is not None
        for j, ref in enumerate(ref_ids):
            rows.append(
                (arxiv_id, e["citation_key"], ref)
                + (float(ref in ids), float(bool(ids)))
                + (_jaccard(tok, r_tok[j]), ratio[i, j], sort[i, j], partial[i, j], cosine[i, j])
                + (ratio[i].max() - ratio[i, j],)
                + (
                    len(fam & r_fam[j]) / len(fam) if fam else np.nan,
                    float(first in r_fam[j]) if first else np.nan,
                    abs(len(fam) - len(r_fam[j])),
                )
                + (
                    min(abs(year - r_year[j]), 10) if year and r_year[j] else np.nan,
                    float(not (year and r_year[j])),
                )
                + (token_set[i, j], float(damaged), len(ref_ids))
            )
    return pd.DataFrame(rows, columns=KEYS + FEATURES)


def build(corpus, papers, tfidf, variant="required"):
    hide = VARIANTS[variant]
    frames = [paper_rows(a, corpus.entries(a), corpus.references(a), tfidf, hide) for a in papers]
    frame = pd.concat([f for f in frames if len(f)], ignore_index=True)
    frame[FEATURES] = frame[FEATURES].astype("float32")
    return frame

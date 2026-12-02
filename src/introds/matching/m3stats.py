"""Statistics of Milestone 3, written as small files for the Jupyter Book: summary.json,
labels.parquet, features.parquet, errors.csv, tables.json and the Colab GNU time files."""

import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from . import clean
from .data import manual_pool, member_of, read_labels

PLOTTED = [
    "title_jaccard",
    "title_tfidf",
    "author_overlap",
    "year_diff",
    "text_token_set",
    "id_match",
]
TIME_KEYS = {
    "Elapsed (wall clock) time (h:mm:ss or m:ss)": "wall",
    "Maximum resident set size (kbytes)": "max_rss_kb",
}


def _gnu(path):
    out = {}
    for line in path.read_text().splitlines():
        key, _, value = line.strip().rpartition(": ")
        if key in TIME_KEYS:
            out[TIME_KEYS[key]] = value
    return out


def _labels_table(labels, split):
    pool = set(manual_pool(labels))
    rows = {}
    for r in labels:
        a = r["arxiv_id"]
        row = rows.setdefault(a, {"arxiv_id": a, "member": member_of(a), "answered": 0, "pairs": 0})
        row["answered"] += 1
        row["pairs"] += r["groundtruth_arxiv_id"] is not None
    frame = pd.DataFrame(sorted(rows.values(), key=lambda r: r["arxiv_id"]))
    frame["in_pool"] = frame.arxiv_id.isin(pool)
    frame["partition"] = frame.arxiv_id.map(lambda a: split.get(a, {}).get("partition"))
    return frame


def _features(pairs, labels, split):
    """Plotted features of every candidate of the labeled entries of the manual pool."""
    gold = {(r["arxiv_id"], r["citation_key"]): r["groundtruth_arxiv_id"] for r in labels}
    manual = {a for a, s in split.items() if s["pool"] == "manual"}
    sub = pairs[pairs.arxiv_id.isin(manual)]
    keys = list(zip(sub.arxiv_id, sub.citation_key))
    sub = sub[[gold.get(k) is not None for k in keys]]
    match = [gold[k] == r for k, r in zip(zip(sub.arxiv_id, sub.citation_key), sub.ref_arxiv_id)]
    return sub[PLOTTED].assign(match=match).reset_index(drop=True)


def _errors(m3_dir, metrics):
    """Pairs the chosen model did not rank first (the baseline's errors are only counted)."""
    frames, baseline = [], {}
    for variant, result in metrics["results"].items():
        path = m3_dir / f"errors-{variant}.csv"
        if not path.exists() or not path.read_text().strip():
            baseline[variant] = 0
            continue
        errors = pd.read_csv(path)
        baseline[variant] = int((errors.model == "title-baseline").sum())
        chosen = errors[errors.model == result["chosen"]["model"]]
        frames.append(chosen.assign(experiment=variant))
    columns = [
        "experiment",
        "partition",
        "pool",
        "rank",
        "entry_title",
        "gold_title",
        "top_title",
        "damage",
    ]
    errors = (
        pd.concat(frames, ignore_index=True)[columns] if frames else pd.DataFrame(columns=columns)
    )
    return errors, baseline


def _cleaning(src):
    """Why entries are hard to match, over every BibTeX entry of the group."""
    folder = Path(src) / "data" / "bibtex"
    if not folder.exists():
        return None
    entries = pd.read_parquet(folder, columns=["title", "authors", "url", "doi", "journal"])
    records = entries.to_dict("records")
    damage = pd.Series([clean.damage(e) or "ok" for e in records]).value_counts().to_dict()
    with_id = sum(bool(clean.arxiv_ids(e)) for e in records)
    return {
        "entries": len(records),
        "damage": damage,
        "with_arxiv_id": with_id,
        "with_doi": int(entries.doi.notna().sum()),
        "with_url": int(entries.url.notna().sum()),
    }


def _predictions(src):
    folder = Path(src) / "data" / "predictions"
    files = sorted(folder.glob("*.parquet"))
    if not files:
        return None
    table = pq.read_table(files)
    frame = table.to_pandas()
    frame["partition"] = frame.partition.astype(str)
    return {
        "rows": table.num_rows,
        "shards": len(files),
        "papers": int(frame.arxiv_id.nunique()),
        "rows_per_partition": frame.partition.value_counts().to_dict(),
        "rows_with_groundtruth": int(frame.groundtruth_arxiv_id.notna().sum()),
        "rows_with_5_candidates": int(frame.cand_5.notna().sum()),
        "columns": [
            {"name": f.name, "type": str(f.type), "nullable": f.nullable} for f in table.schema
        ],
        "sample": frame[frame.groundtruth_arxiv_id.notna()].head(5).to_dict("records"),
    }


def write(m3_dir, labels_dir, out_dir, src=None):
    m3_dir, out = Path(m3_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    metrics = json.loads((m3_dir / "metrics.json").read_text())
    rules = json.loads((m3_dir / "rules.json").read_text())
    split = json.loads((m3_dir / "split.json").read_text())["papers"]
    labels = read_labels(labels_dir)

    labels_table = _labels_table(labels, split)
    labels_table.to_parquet(out / "labels.parquet", index=False)
    _features(pd.read_parquet(m3_dir / "pairs.parquet"), labels, split).to_parquet(
        out / "features.parquet", index=False
    )
    errors, baseline_errors = _errors(m3_dir, metrics)
    errors.to_csv(out / "errors.csv", index=False)

    colab = m3_dir / "colab"
    steps = {}
    for f in sorted(colab.glob("time_*.txt")):
        shutil.copy(f, out / f.name)
        steps[re.sub(r"^time_|\.txt$", "", f.name)] = _gnu(f)
    run = json.loads((colab / "run.json").read_text()) if (colab / "run.json").exists() else {}

    held_out = sorted(
        ({"arxiv_id": a} | s for a, s in split.items() if s["partition"] != "train"),
        key=lambda s: (s["member"], s["partition"], s["pool"]),
    )
    summary = {
        "labels": {
            "answered": int(labels_table.answered.sum()),
            "pairs": int(labels_table.pairs.sum()),
            "papers": len(labels_table),
            "pool_papers": int(labels_table.in_pool.sum()),
            "pool_pairs": int(labels_table.pairs[labels_table.in_pool].sum()),
        },
        "rules": {k: rules[k] for k in ("threshold", "margin", "tuning_papers", "tuning_grid")}
        | {
            k: rules[k]
            for k in ("manual_pool_quality", "papers", "pairs", "pairs_per_rule", "seed")
        }
        | {"audit": rules.get("audit")},
        "split": {"papers": metrics["split"], "pairs": metrics["pairs"], "held_out": held_out},
        "coverage": metrics.get("coverage"),
        "masking": metrics.get("masking"),
        "feature_rows": metrics["feature_rows"],
        "results": metrics["results"],
        "baseline_errors": baseline_errors,
        "timings_s": metrics["timings_s"],
        "peak_rss_bytes": metrics["peak_rss_bytes"],
        "cleaning": _cleaning(src) if src else None,
        "colab": {
            "steps": steps,
            "pipeline_wall_s": run.get("pipeline_wall_s"),
            "hardware": run.get("hardware"),
        },
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    tables = _predictions(src) if src else None
    if tables:
        (out / "tables.json").write_text(json.dumps(tables, indent=1, default=str))
    return summary

"""The `predictions` table: one row per BibTeX entry of every train, validation and test paper."""

import json
import pickle
import shutil
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from . import evaluate
from .data import read_labels
from .train import gold_labels

SCHEMA = pa.schema(
    [
        pa.field("arxiv_id", pa.string(), nullable=False),
        pa.field("partition", pa.dictionary(pa.int32(), pa.string()), nullable=False),
        pa.field("citation_key", pa.string(), nullable=False),
        pa.field("groundtruth_arxiv_id", pa.string()),
    ]
    + [pa.field(f"cand_{i}", pa.string()) for i in range(1, 6)]
)
ROWS_PER_SHARD = 1_000_000


def build(entries, pairs, score, split, gold):
    """`entries`: (arxiv_id, citation_key) of every entry of the split papers; `pairs` and `score`:
    the candidate pairs and their scores. Missing candidates are null."""
    ranked = pairs.assign(_rank=evaluate.ranks(pairs, score))
    top = ranked[ranked._rank <= 5].pivot_table(
        index=["arxiv_id", "citation_key"], columns="_rank", values="ref_arxiv_id", aggfunc="first"
    )
    top.columns = [f"cand_{int(c)}" for c in top.columns]
    frame = entries[entries.arxiv_id.isin(split)].drop_duplicates(["arxiv_id", "citation_key"])
    frame = frame.join(top, on=["arxiv_id", "citation_key"])
    for i in range(1, 6):
        if f"cand_{i}" not in frame:
            frame[f"cand_{i}"] = None
    frame["partition"] = frame.arxiv_id.map(lambda a: split[a]["partition"])
    frame["groundtruth_arxiv_id"] = [gold.get(k) for k in zip(frame.arxiv_id, frame.citation_key)]
    frame = frame.sort_values(["arxiv_id", "citation_key"])[SCHEMA.names]
    frame = frame.astype(object).where(frame.notna(), None)
    return pa.Table.from_pandas(frame, schema=SCHEMA, preserve_index=False)


def run(src, labels_dir, m3_dir):
    """Write <src>/data/predictions/part-*.parquet; returns the table."""
    src, m3_dir = Path(src), Path(m3_dir)
    split = json.loads((m3_dir / "split.json").read_text())["papers"]
    gold = gold_labels(read_labels(labels_dir), read_labels(m3_dir / "auto-labels.jsonl"), split)
    with open(m3_dir / "model.pkl", "rb") as f:
        model = pickle.load(f)["model"]
    pairs = pd.read_parquet(m3_dir / "pairs.parquet")
    entries = pd.read_parquet(src / "data" / "bibtex", columns=["arxiv_id", "citation_key"])
    table = build(entries, pairs, model.score(pairs), split, gold)
    target = src / "data" / "predictions"
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    for i, start in enumerate(range(0, table.num_rows, ROWS_PER_SHARD)):
        pq.write_table(table.slice(start, ROWS_PER_SHARD), target / f"part-{i:05d}.parquet")
    return table

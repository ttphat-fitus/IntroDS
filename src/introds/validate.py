"""Check the final tables before they are published: schema, keys across tables, ID ranges."""

import itertools
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from . import publish

COLUMNS = {
    "papers": ["arxiv_id", "title", "authors", "submission_date", "revised_dates", "venue"],
    "references": [
        "arxiv_id",
        "ref_arxiv_id",
        "ref_title",
        "ref_authors",
        "ref_submission_date",
        "ref_s2_id",
    ],
    "elements": ["element_id", "arxiv_id", "kind", "content"],
    "hierarchy": ["arxiv_id", "version", "element_id", "parent_id"],
    "bibtex": [
        "arxiv_id",
        "citation_key",
        "entry_type",
        "title",
        "authors",
        "year",
        "doi",
        "journal",
        "url",
    ],
    "predictions": [
        "arxiv_id",
        "partition",
        "citation_key",
        "groundtruth_arxiv_id",
        *[f"cand_{i}" for i in range(1, 6)],
    ],
}
NON_NULL = {
    "papers": ["arxiv_id"],
    "references": ["arxiv_id", "ref_arxiv_id"],
    "elements": ["element_id", "arxiv_id"],
    "hierarchy": ["arxiv_id", "element_id", "parent_id"],
    "bibtex": ["arxiv_id", "citation_key"],
    "predictions": ["arxiv_id", "partition", "citation_key"],
}
PARTITIONS = {"train", "valid", "test"}


def _read(src, table, columns=None):
    files = sorted((Path(src) / "data" / table).glob("*.parquet"))
    if not files:
        return None
    return pa.concat_tables([pq.read_table(f, columns=columns) for f in files])


def _column(table, name):
    return table[name].combine_chunks() if table[name].num_chunks != 1 else table[name].chunk(0)


def _set(table, name):
    return set(pc.unique(table[name]).to_pylist())


def _pairs(table, a, b):
    return set(zip(table[a].to_pylist(), table[b].to_pylist()))


def check(src, member=None):
    """List of problems found in the tables under `src/data/<table>/` (empty when all is well)."""
    problems, tables = [], {}
    for name in publish.TABLES:
        schema_only = _read(src, name, columns=COLUMNS[name][:1]) is None
        if schema_only:
            if name not in publish.OPTIONAL:
                problems.append(f"{name}: no Parquet shards")
            continue
        files = sorted((Path(src) / "data" / name).glob("*.parquet"))
        have = pq.read_schema(files[0]).names
        missing = [c for c in COLUMNS[name] if c not in have]
        if missing:
            problems.append(f"{name}: missing columns {missing}")
            continue
        tables[name] = _read(src, name, columns=[c for c in COLUMNS[name] if c != "content"])
        for col in NON_NULL[name]:
            nulls = tables[name][col].null_count
            if nulls:
                problems.append(f"{name}.{col}: {nulls} null values")
    if member:
        for name, t in tables.items():
            bad = [
                a for a in _set(t, "arxiv_id") if a is not None and not publish.in_span(a, member)
            ]
            if bad:
                problems.append(f"{name}: {len(bad)} arxiv_id outside {member} (e.g. {bad[0]})")
    papers = _set(tables["papers"], "arxiv_id") if "papers" in tables else set()
    for name in ("references", "elements", "hierarchy", "bibtex", "predictions"):
        if name in tables and papers:
            orphan = _set(tables[name], "arxiv_id") - papers
            if orphan:
                problems.append(f"{name}: {len(orphan)} arxiv_id not in papers")
    if "elements" in tables and "hierarchy" in tables:
        elements = _set(tables["elements"], "element_id")
        for col in ("element_id", "parent_id"):
            orphan = _set(tables["hierarchy"], col) - elements
            if orphan:
                problems.append(f"hierarchy.{col}: {len(orphan)} ids not in elements")
    if "predictions" in tables:
        problems += _predictions(tables)
    return problems


def _predictions(tables):
    problems = []
    p = tables["predictions"]
    bad = _set(p, "partition") - PARTITIONS
    if bad:
        problems.append(f"predictions.partition: unknown values {sorted(map(str, bad))}")
    if "bibtex" in tables:
        orphan = _pairs(p, "arxiv_id", "citation_key") - _pairs(
            tables["bibtex"], "arxiv_id", "citation_key"
        )
        if orphan:
            problems.append(f"predictions: {len(orphan)} entries not in bibtex")
    if "references" in tables:
        refs = _pairs(tables["references"], "arxiv_id", "ref_arxiv_id")
        for col in ["groundtruth_arxiv_id"] + [f"cand_{i}" for i in range(1, 6)]:
            used = {
                (a, r)
                for a, r in zip(p["arxiv_id"].to_pylist(), p[col].to_pylist())
                if r is not None
            }
            outside = used - refs
            if outside:
                problems.append(f"predictions.{col}: {len(outside)} not a reference of the paper")
    cands = [p[f"cand_{i}"].to_pylist() for i in range(1, 6)]
    gaps = sum(
        any(
            later[i] is not None and earlier[i] is None
            for earlier, later in itertools.pairwise(cands)
        )
        for i in range(p.num_rows)
    )
    if gaps:
        problems.append(f"predictions: {gaps} rows with a gap among cand_1..cand_5")
    return problems

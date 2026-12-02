"""Tests of `validate`: a consistent slice passes, corrupted slices are reported."""

import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from introds import validate

A = "2601.08200"


def _write(root, name, columns, **overrides):
    rows = {c: [None] for c in validate.COLUMNS[name]}
    rows.update(columns)
    rows.update(overrides)
    folder = root / "data" / name
    folder.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table(rows), folder / "part-00000.parquet")


def _slice(root, **predictions):
    _write(root, "papers", {"arxiv_id": [A]})
    _write(root, "references", {"arxiv_id": [A], "ref_arxiv_id": ["2001.00001"]})
    _write(root, "elements", {"element_id": [f"{A}#root1"], "arxiv_id": [A]})
    _write(
        root,
        "hierarchy",
        {"arxiv_id": [A], "element_id": [f"{A}#root1"], "parent_id": [f"{A}#root1"]},
    )
    _write(root, "bibtex", {"arxiv_id": [A], "citation_key": ["k"]})
    row = {"arxiv_id": [A], "partition": ["train"], "citation_key": ["k"]}
    row |= {"groundtruth_arxiv_id": ["2001.00001"], "cand_1": ["2001.00001"]} | predictions
    _write(root, "predictions", row)


def test_consistent_slice_passes(tmp_path):
    _slice(tmp_path)
    assert validate.check(tmp_path, "m5") == []


def test_corrupted_slices_are_reported(tmp_path):
    _slice(tmp_path, cand_1=["2001.99999"])  # not a reference of the paper
    assert any("cand_1" in p for p in validate.check(tmp_path, "m5"))
    _slice(tmp_path, partition=["dev"])
    assert any("partition" in p for p in validate.check(tmp_path, "m5"))
    _slice(tmp_path, citation_key=["other"])
    assert any("not in bibtex" in p for p in validate.check(tmp_path, "m5"))
    _slice(tmp_path, cand_2=["2001.00001"], cand_1=[None])
    assert any("gap" in p for p in validate.check(tmp_path, "m5"))
    _slice(tmp_path)
    assert any("outside m1" in p for p in validate.check(tmp_path, "m1"))
    _write(tmp_path, "papers", {"arxiv_id": [None]})
    assert any("null" in p for p in validate.check(tmp_path, "m5"))

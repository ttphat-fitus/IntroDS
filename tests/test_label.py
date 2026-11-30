"""Tests of the Milestone 3 labelling tools on a tiny synthetic slice. Run: python -m pytest tests"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from introds import label

IDS = [f"2601.0815{i}" for i in range(6, 10)]
TITLES = [
    "graph neural networks",
    "protein folding models",
    "quantum error codes",
    "galaxy cluster surveys",
    "language model scaling",
    "robot motion planning",
]


def _title(j):
    return TITLES[j] if j < len(TITLES) else f"untitled work number {j}"


def _slice(root):
    tables = {
        "papers": [{"arxiv_id": a, "title": f"Paper {a}"} for a in IDS],
        "bibtex": [
            {
                "arxiv_id": a,
                "citation_key": f"k{j:02d}",
                "entry_type": "article",
                "title": _title(j),
                "authors": ["Alice Berg"],
                "year": 2020,
                "journal": None,
                "doi": None,
                "url": None,
            }
            for a in IDS
            for j in range(22)
        ],
        "references": [
            {
                "arxiv_id": a,
                "ref_arxiv_id": f"2001.0000{j}",
                "ref_title": _title(j),
                "ref_authors": ["A. Berg"],
                "ref_submission_date": "2020-01-01",
            }
            for a in IDS
            for j in range(6)
        ],
    }
    for name, rows in tables.items():
        folder = root / "data" / name
        folder.mkdir(parents=True)
        pd.DataFrame(rows).to_parquet(folder / "part-0.parquet")


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_prepare_offers_all_entries_and_preloads(tmp_path):
    _slice(tmp_path / "src")
    earlier = tmp_path / "earlier.jsonl"
    _write(
        earlier, [{"arxiv_id": IDS[0], "citation_key": "k00", "groundtruth_arxiv_id": "2001.00000"}]
    )
    tasks, new = label.prepare(
        tmp_path / "src",
        "m5",
        tmp_path / "out",
        papers=1,
        earlier=earlier,
        include=[IDS[1]],
        min_visible=6,
    )
    order = [p["arxiv_id"] for p in tasks["papers"]]
    assert order[0] == IDS[1] and order[-1] == IDS[0] and len(new) == 1 and new[0] in order
    assert all(len(p["entries"]) == 22 and len(p["refs"]) == 6 for p in tasks["papers"])
    assert tasks["preload"] == [
        {"arxiv_id": IDS[0], "citation_key": "k00", "groundtruth_arxiv_id": "2001.00000"}
    ]
    page = (tmp_path / "out" / "label.html").read_text()
    assert "__DATA__" not in page and IDS[1] in page


def test_check_counts_pairs_not_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(label, "MIN_PAIRS", 4)
    monkeypatch.setattr(label, "MIN_PAPERS", 2)
    _slice(tmp_path / "src")
    tasks, _ = label.prepare(tmp_path / "src", "m5", tmp_path / "out", papers=0, include=IDS[:3])
    rows = []
    for p, pairs in zip(tasks["papers"], (5, 4, 3)):
        for j, e in enumerate(p["entries"][:8]):
            truth = f"2001.0000{j}" if j < pairs else None
            rows.append(
                {"arxiv_id": p["arxiv_id"], "citation_key": e["citation_key"]}
                | {"groundtruth_arxiv_id": truth}
            )
    path = tmp_path / "labels.jsonl"
    _write(path, rows)
    problems, warnings, summary = label.check(path, tmp_path / "out" / "tasks.json")
    assert problems == [] and warnings == []
    assert summary["pairs"] == 12 and summary["answered"] == 24
    assert summary["qualifying_papers"] == sorted(IDS[:2])

    rows[0]["groundtruth_arxiv_id"] = "2001.00005"  # wrong title, and one paper now falls below 4
    _write(path, rows + [{"arxiv_id": IDS[0], "citation_key": "k99", "groundtruth_arxiv_id": None}])
    problems, warnings, _ = label.check(path, tmp_path / "out" / "tasks.json")
    assert len(warnings) == 1 and any("unknown entry" in p for p in problems)
    rows[8]["groundtruth_arxiv_id"] = "1999.99999"  # second paper drops to 3 pairs
    _write(path, rows)
    problems, _, _ = label.check(path, tmp_path / "out" / "tasks.json")
    assert any("not a reference" in p for p in problems) and any("need 2" in p for p in problems)

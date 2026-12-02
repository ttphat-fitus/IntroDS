"""Tests of the Milestone 3 matching pipeline on small synthetic papers. Run: python -m pytest tests"""

import json
import re
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from introds.matching import autolabel, clean, evaluate, features, predict, split

ROOT = Path(__file__).resolve().parents[1]


def _entry(key, title, authors=("Alice Berg",), year=2020, url=None):
    return {"citation_key": key, "title": title, "authors": list(authors), "year": year} | {
        "url": url,
        "doi": None,
        "journal": None,
        "entry_type": "article",
    }


def _ref(ref_id, title, authors=("A. Berg",), date="2020-03-01"):
    return {
        "ref_arxiv_id": ref_id,
        "ref_title": title,
        "ref_authors": list(authors),
        "ref_submission_date": date,
    }


REFS = [
    _ref("2001.00001", "Graph neural networks for molecules"),
    _ref("2001.00002", "Protein folding with attention", ("C. Diaz",)),
    _ref("2001.00003", "Quantum error correcting codes", ("E. Fox",)),
]


def test_clean():
    assert clean.norm(r"{Attention} is \emph{All} you Need!") == "attention is all you need"
    assert clean.arxiv_ids({"url": "https://arxiv.org/abs/1706.03762v5"}) == ["1706.03762"]
    assert clean.arxiv_ids({"doi": "10.48550/arXiv.2103.00020"}) == ["2103.00020"]
    assert [clean.family_name(a) for a in ("van der Berg, J.", "J. Smith", "Polosukhin I")] == [
        "berg",
        "smith",
        "polosukhin",
    ]
    stripped = clean.strip_identifiers(
        {"url": "x", "doi": "y", "journal": "arXiv:2001.00001"}, True
    )
    assert (
        stripped["url"] is None and stripped["title"] is None and "2001" not in stripped["journal"]
    )
    assert clean.damage({"title": "Nature"}) == "short_title"
    assert clean.damage({"title": None}) == "no_title"
    nan = float("nan")
    assert clean.norm(nan) == "" and clean.damage({"title": nan}) == "no_title"
    assert clean.strip_identifiers({"title": nan, "journal": nan})["title"] is None
    assert clean.arxiv_ids({"title": nan, "url": nan}) == []


def test_rules():
    entries = [
        _entry("id", "something else", url="arXiv:2001.00003"),
        _entry("exact", "Protein folding with attention", ("C. Diaz",)),
        _entry("fuzzy", "Graph neural network for molecules", ("Alice Berg",)),
        _entry("unrelated", "A study of birds in winter"),
        _entry("short", "Nature"),
    ]
    out = autolabel.match_paper(entries, REFS, threshold=90)
    assert out == {
        "id": ("2001.00003", "identifier"),
        "exact": ("2001.00002", "exact_title"),
        "fuzzy": ("2001.00001", "fuzzy_title"),
    }
    twins = [_ref("1", "Deep learning methods"), _ref("2", "Deep learning methods")]
    assert autolabel.match_paper([_entry("k", "Deep learning methods")], twins) == {}


def _labels(papers, pairs):
    return [
        {"arxiv_id": a, "citation_key": f"k{j}", "groundtruth_arxiv_id": "r" if j < pairs else None}
        for a in papers
        for j in range(pairs + 2)
    ]


def test_split_counts_and_overlap():
    starts = {"2610": (3000, 4000), "2601": (10000, 11000)}  # inside the m1 and m5 ranges
    manual, auto = [], []
    for month, (m, a) in starts.items():
        manual += _labels([f"{month}.{m + i:05d}" for i in range(5)], 20)
        papers = [f"{month}.{a + i:05d}" for i in range(8)]
        auto += [r for r in _labels(papers, 6) if r["groundtruth_arxiv_id"]]
    result = split.build(manual, auto, seed=1)
    assert len(result) == 26
    for month in starts:
        mine = [v for a, v in result.items() if a.startswith(month)]
        for part in ("test", "valid"):
            pools = sorted(v["pool"] for v in mine if v["partition"] == part)
            assert pools == ["auto", "manual"]
    clash = {"arxiv_id": "2610.03000", "citation_key": "x", "groundtruth_arxiv_id": "r"}
    with pytest.raises(ValueError):
        split.build(manual, [*auto, clash])


def test_mrr_counts_only_pairs():
    frame = pd.DataFrame(
        {
            "arxiv_id": ["p"] * 9,
            "citation_key": ["a"] * 3 + ["b"] * 3 + ["c"] * 3,
            "ref_arxiv_id": ["r1", "r2", "r3"] * 3,
        }
    )
    score = [0.9, 0.5, 0.1, 0.2, 0.8, 0.1, 0.5, 0.4, 0.3]
    gold = {("p", "a"): "r1", ("p", "b"): "r1", ("p", "missing"): "r9"}
    ranks = evaluate.gold_ranks(frame, score, gold)
    assert ranks == {("p", "a"): 1, ("p", "b"): 2, ("p", "missing"): 0}
    assert evaluate.mrr_at_5(ranks) == pytest.approx((1 + 0.5 + 0) / 3)
    assert evaluate.mrr_at_5({("p", "x"): 6}) == 0


def test_features_stay_inside_the_paper():
    entries = [_entry("e1", "Graph neural networks for molecules"), _entry("e2", "Unknown")]
    tfidf = features.fit_tfidf([clean.norm(r["ref_title"]) for r in REFS])
    rows = features.paper_rows("2601.00001", entries, REFS, tfidf)
    assert list(rows.columns) == features.KEYS + features.FEATURES
    assert len(rows) == 6 and set(rows.ref_arxiv_id) == {r["ref_arxiv_id"] for r in REFS}
    best = rows[rows.citation_key == "e1"].sort_values("title_tfidf").iloc[-1]
    assert best.ref_arxiv_id == "2001.00001" and best.title_gap == 0
    assert features.paper_rows("2601.00001", entries, [], tfidf).empty
    hidden = features.paper_rows("2601.00001", entries, REFS, tfidf, hide=True)
    assert hidden.title_jaccard.max() == 0


def test_predictions_schema_and_rows():
    entries = pd.DataFrame(
        {"arxiv_id": ["p1", "p1", "p2", "other"], "citation_key": ["a", "b", "c", "d"]}
    )
    pairs = pd.DataFrame(
        {
            "arxiv_id": ["p1"] * 4,
            "citation_key": ["a", "a", "b", "b"],
            "ref_arxiv_id": ["r1", "r2"] * 2,
        }
    )
    split_ = {"p1": {"partition": "test"}, "p2": {"partition": "train"}}
    table = predict.build(entries, pairs, [0.2, 0.9, 0.5, 0.1], split_, {("p1", "a"): "r1"})
    assert table.schema.equals(predict.SCHEMA)
    rows = table.to_pylist()
    assert [(r["arxiv_id"], r["citation_key"]) for r in rows] == [
        ("p1", "a"),
        ("p1", "b"),
        ("p2", "c"),
    ]
    assert rows[0] | {} == {
        "arxiv_id": "p1",
        "partition": "test",
        "citation_key": "a",
        "groundtruth_arxiv_id": "r1",
        "cand_1": "r2",
        "cand_2": "r1",
        "cand_3": None,
        "cand_4": None,
        "cand_5": None,
    }
    assert rows[2]["cand_1"] is None and rows[2]["groundtruth_arxiv_id"] is None
    assert pa.types.is_dictionary(table.schema.field("partition").type)


def test_every_feature_is_documented():
    readme = (ROOT / "README.md").read_text()
    documented = set(re.findall(r"^\| `([a-z_0-9]+)` \|", readme, re.MULTILINE))
    assert set(features.FEATURES) <= documented, set(features.FEATURES) - documented


def test_m3_statistics_export(tmp_path):
    from introds.matching import m3stats

    m3, labels_dir, out = tmp_path / "m3", tmp_path / "labels", tmp_path / "out"
    m3.mkdir()
    labels_dir.mkdir()
    rows = [
        {
            "arxiv_id": "2601.10000",
            "citation_key": f"k{j}",
            "groundtruth_arxiv_id": "r1" if j < 20 else None,
        }
        for j in range(22)
    ]
    (labels_dir / "labels-m5.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    split_ = {"2601.10000": {"partition": "test", "pool": "manual", "member": "m5"}}
    (m3 / "split.json").write_text(json.dumps({"papers": split_}))
    result = {"chosen": {"model": "lambdamart"}, "scores": {}, "selection": [], "ablation": {}}
    metrics = {
        "split": {},
        "pairs": {},
        "feature_rows": 2,
        "results": {"required": result},
        "timings_s": {"total_s": 1},
        "peak_rss_bytes": 1,
    }
    (m3 / "metrics.json").write_text(json.dumps(metrics))
    rules = dict.fromkeys(
        [
            "threshold",
            "margin",
            "tuning_papers",
            "tuning_grid",
            "manual_pool_quality",
            "papers",
            "pairs",
            "pairs_per_rule",
            "seed",
        ],
        0,
    )
    (m3 / "rules.json").write_text(json.dumps(rules))
    pairs = pd.DataFrame(
        {"arxiv_id": ["2601.10000"] * 2, "citation_key": ["k0", "k0"], "ref_arxiv_id": ["r1", "r2"]}
        | {f: [1.0, 0.0] for f in m3stats.PLOTTED}
    )
    pairs.to_parquet(m3 / "pairs.parquet")
    summary = m3stats.write(m3, labels_dir, out)
    assert summary["labels"] == {
        "answered": 22,
        "pairs": 20,
        "papers": 1,
        "pool_papers": 1,
        "pool_pairs": 20,
    }
    features_ = pd.read_parquet(out / "features.parquet")
    assert features_["match"].tolist() == [True, False]
    assert all(f.stat().st_size < 1_000_000 for f in out.iterdir())
    assert "citation_key" not in pd.read_parquet(out / "labels.parquet").columns


def test_baselines_rank_by_their_own_signal():
    from introds.matching.model import AuthorsYear, RuleRanker

    frame = pd.DataFrame(
        {
            "id_match": [0.0, 1.0, 0.0],
            "title_ratio": [100.0, 40.0, 70.0],
            "title_jaccard": [1.0, 0.2, 0.5],
            "author_overlap": [0.2, 1.0, float("nan")],
            "first_author": [0.0, 1.0, float("nan")],
            "year_diff": [3.0, 0.0, float("nan")],
        }
    )
    rule = RuleRanker().score(frame)
    assert rule.argmax() == 1 and rule[0] > rule[2]  # identifier beats exact title beats fuzzy
    authors = AuthorsYear().score(frame)
    assert authors.argmax() == 1 and authors[0] > authors[2]


def test_masking_gate_detects_leaks():
    from introds.matching import masking

    clean_entry = {"title": None, "url": None, "doi": None, "journal": "Proc. of X"}
    assert masking.leaks(clean_entry, hide_title=True) == []
    leaky = clean_entry | {"url": "https://arxiv.org/abs/2001.00001", "journal": "arXiv:2001.00001"}
    assert {"url", "journal"} <= set(masking.leaks(leaky, hide_title=True))
    assert masking.leaks({"title": "Some title"}, hide_title=True) == ["title"]
    frame = pd.DataFrame({"id_match": [0.0, 0.0], "has_id": [0.0, 0.0], "title_ratio": [1.0, 2.0]})
    with pytest.raises(ValueError):
        masking.check([clean_entry], frame, hide_title=True)  # title feature still varies
    assert masking.check([clean_entry], frame.assign(title_ratio=0.0), hide_title=False)

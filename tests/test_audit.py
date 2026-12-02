"""Tests for the blinded automatic-label audit."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from introds.matching import audit


def test_sample_is_reproducible_and_stratified():
    counts = {"fuzzy_title": 2, "identifier": 2, "exact_title": 2}
    rows = [
        {
            "arxiv_id": f"2601.{rule_i * 4 + i:05d}",
            "citation_key": f"k{rule_i * 4 + i}",
            "rule": rule,
        }
        for rule_i, rule in enumerate(counts)
        for i in range(4)
    ]

    one = audit._sample(rows, seed=17, counts=counts)
    two = audit._sample(rows, seed=17, counts=counts)

    assert one == two
    assert {rule: sum(r["rule"] == rule for r in one) for rule in counts} == counts


def test_audit_page_shows_proposal_but_hides_rule():
    page = audit._page(
        [
            {
                "pair_id": "p1",
                "arxiv_id": "2601.00001",
                "citation_key": "key",
                "paper_title": "Citing paper",
                "entry": {"title": "Entry title", "authors": ["A Author"]},
                "proposed_ref": {"ref_title": "Reference title", "ref_arxiv_id": "2001.00001"},
                "refs": [{"ref_title": "Reference title", "ref_arxiv_id": "2001.00001"}],
                "rule": "fuzzy_title",
            }
        ],
        "m2",
    )

    assert "Proposed reference" in page
    assert "Reference title" in page
    assert "fuzzy_title" not in page
    assert "correct" in page and "wrong" in page and "unsure" in page


def test_wilson_interval_handles_empty_and_perfect_samples():
    assert audit.wilson(0, 0) is None
    low, high = audit.wilson(10, 10)
    assert 0.7 < low < 1
    assert high == pytest.approx(1)


def test_check_counts_consensus_and_agreement(tmp_path):
    rows = [
        {"pair_id": "p1", "arxiv_id": "a1", "citation_key": "k1", "rule": "fuzzy_title"},
        {"pair_id": "p2", "arxiv_id": "a2", "citation_key": "k2", "rule": "identifier"},
        {"pair_id": "p3", "arxiv_id": "a3", "citation_key": "k3", "rule": "exact_title"},
    ]
    key = tmp_path / "audit-key.json"
    key.write_text(
        json.dumps({"audit_id": "test", "seed": 1, "auditors": ["m1", "m2"], "pairs": rows})
    )
    verdicts = {
        "m1": ["correct", "correct", "unsure"],
        "m2": ["correct", "wrong", "correct"],
    }
    paths = []
    for auditor in ("m1", "m2"):
        path = tmp_path / f"{auditor}.jsonl"
        path.write_text(
            "".join(
                json.dumps(
                    {
                        "pair_id": row["pair_id"],
                        "arxiv_id": row["arxiv_id"],
                        "citation_key": row["citation_key"],
                        "verdict": verdict,
                        "auditor": auditor,
                    }
                )
                + "\n"
                for row, verdict in zip(rows, verdicts[auditor])
            )
        )
        paths.append(path)

    result = audit.check(key, *paths, reviewer_type="member")
    assert result["reviewer_type"] == "member" and result["provisional"] is False
    ai = audit.check(key, *paths, reviewer_type="ai")
    assert ai["reviewer_type"] == "ai" and ai["provisional"] is True
    with pytest.raises(SystemExit, match="reviewer_type"):
        audit.check(key, *paths, reviewer_type="nobody")

    fuzzy = result["per_rule"]["fuzzy_title"]
    assert fuzzy["decisive_both"] == fuzzy["correct_both"] == 1
    assert fuzzy["precision"] == 1
    identifier = result["per_rule"]["identifier"]
    assert identifier["decisive_both"] == 1 and identifier["correct_both"] == 0
    assert identifier["disagreement_decisive"] == 1
    assert result["per_rule"]["exact_title"]["decisive_both"] == 0
    assert result["overall_agreement"]["count"] == 3


def test_check_requires_complete_audits(tmp_path):
    key = tmp_path / "audit-key.json"
    key.write_text(
        json.dumps(
            {
                "audit_id": "test",
                "seed": 1,
                "auditors": ["m1", "m2"],
                "pairs": [
                    {"pair_id": "p1", "arxiv_id": "a1", "citation_key": "k1", "rule": "identifier"}
                ],
            }
        )
    )
    labels = tmp_path / "labels.jsonl"
    labels.write_text(json.dumps({"pair_id": "p1", "verdict": "correct", "auditor": "m1"}) + "\n")
    other = tmp_path / "other.jsonl"
    other.write_text("")

    with pytest.raises(SystemExit, match="missing"):
        audit.check(key, labels, other, "member")


def test_integrate_adds_completed_audit_to_rules(tmp_path):
    path = tmp_path / "rules.json"
    path.write_text(json.dumps({"threshold": 90, "pairs_per_rule": audit.SAMPLE_COUNTS}))
    report = {
        "audit_id": "sample",
        "per_rule": {
            rule: {"sampled": count, "precision": 0.95}
            for rule, count in audit.SAMPLE_COUNTS.items()
        },
    }

    result = audit.integrate(report, path)

    assert result["audit"] == report
    assert json.loads(path.read_text())["audit"] == report


def test_integrate_rejects_partial_audit(tmp_path):
    path = tmp_path / "rules.json"
    path.write_text(json.dumps({"threshold": 90}))

    with pytest.raises(SystemExit, match="sampled pairs"):
        audit.integrate({"per_rule": {}}, path)


def test_prepare_writes_one_blinded_page_per_auditor(tmp_path):
    import pandas as pd

    src = tmp_path / "src"
    auto_labels = tmp_path / "auto-labels.jsonl"
    rows = []
    bibtex, refs, papers = [], [], []
    for rule, count in audit.SAMPLE_COUNTS.items():
        for i in range(count):
            n = len(rows)
            arxiv_id, citation_key, ref_id = f"2601.{n:05d}", f"k{n}", f"2001.{n:05d}"
            rows.append(
                {
                    "arxiv_id": arxiv_id,
                    "citation_key": citation_key,
                    "groundtruth_arxiv_id": ref_id,
                    "method": "auto",
                    "labeler": "rules",
                    "rule": rule,
                }
            )
            papers.append({"arxiv_id": arxiv_id, "title": f"Citing paper {n}"})
            bibtex.append(
                {
                    "arxiv_id": arxiv_id,
                    "citation_key": citation_key,
                    "entry_type": "article",
                    "title": f"Entry title {n}",
                    "authors": ["A Author"],
                    "year": 2024,
                    "journal": None,
                    "doi": None,
                    "url": None,
                }
            )
            refs.append(
                {
                    "arxiv_id": arxiv_id,
                    "ref_arxiv_id": ref_id,
                    "ref_title": f"Reference title {n}",
                    "ref_authors": ["A Author"],
                    "ref_submission_date": "2024-01-01",
                }
            )
    for table, data in (("papers", papers), ("bibtex", bibtex), ("references", refs)):
        folder = src / "data" / table
        folder.mkdir(parents=True)
        pd.DataFrame(data).to_parquet(folder / "part-0.parquet")
    auto_labels.write_text("".join(json.dumps(row) + "\n" for row in rows))

    report = audit.prepare(auto_labels, src, tmp_path / "out", ["m1", "m2"], seed=11)

    assert report["pairs"] == 350
    assert report["sample_counts"] == audit.SAMPLE_COUNTS
    page_a, page_b = [Path(path).read_text() for path in report["pages"]]
    assert page_a != page_b
    assert (
        "fuzzy_title" not in page_a and "identifier" not in page_a and "exact_title" not in page_a
    )
    assert "Citing paper" in page_a and "Reference title" in page_a

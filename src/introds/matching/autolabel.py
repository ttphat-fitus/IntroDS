"""Automatic labels: pairs from matching rules fixed before any model is trained.

Rules, first that applies wins, ambiguous cases left unpaired:
  identifier   the entry writes the arXiv ID of exactly one candidate
  exact_title  one candidate has the same normalized title, and an author or the year (+-1) agrees
  fuzzy_title  the best title similarity is >= threshold, clearly ahead of the second, and an author agrees
"""

import json
import random
from pathlib import Path

from rapidfuzz import fuzz

from . import clean
from .data import MEMBERS, Corpus, manual_pool, member_of, read_labels

RULES = ("identifier", "exact_title", "fuzzy_title")
THRESHOLDS = (80, 85, 90, 95)
MARGIN = 5
PER_MEMBER = 500  # 10% of each member's 5,000 papers (Lab Instructors)
MIN_PRECISION = 0.97


def match_paper(entries, refs, threshold=90):
    """{citation_key: (ref_arxiv_id, rule)} for the entries the rules can pair."""
    title = {r["ref_arxiv_id"]: clean.norm(r["ref_title"]) for r in refs}
    fams = {r["ref_arxiv_id"]: clean.families(r["ref_authors"]) for r in refs}
    year = {r["ref_arxiv_id"]: clean.year_of(r["ref_submission_date"]) for r in refs}
    out = {}
    for e in entries:
        key = e["citation_key"]
        ids = {i for i in clean.arxiv_ids(e) if i in title}
        if len(ids) == 1:
            out[key] = (ids.pop(), "identifier")
            continue
        t = clean.norm(e["title"])
        if len(t.split()) < 3:
            continue
        fam, y = clean.families(e["authors"]), clean.year_of(e["year"])
        exact = [i for i, rt in title.items() if rt == t]
        if len(exact) == 1:
            i = exact[0]
            if fam & fams[i] or (y and year[i] and abs(y - year[i]) <= 1):
                out[key] = (i, "exact_title")
            continue
        if exact:
            continue
        scores = sorted(((fuzz.ratio(t, rt), i) for i, rt in title.items() if rt), reverse=True)
        if not scores or scores[0][0] < threshold:
            continue
        if len(scores) > 1 and scores[0][0] - scores[1][0] < MARGIN:
            continue
        if fam & fams[scores[0][1]]:
            out[key] = (scores[0][1], "fuzzy_title")
    return out


def quality(corpus, labels, papers, threshold):
    """Precision and recall of the rules on the hand-answered entries of `papers`."""
    truth = {(r["arxiv_id"], r["citation_key"]): r["groundtruth_arxiv_id"] for r in labels}
    found = correct = positives = 0
    per_rule = {r: [0, 0] for r in RULES}
    for a in papers:
        pred = match_paper(corpus.entries(a), corpus.references(a), threshold)
        for (paper, key), gold in truth.items():
            if paper != a:
                continue
            positives += gold is not None
            if key in pred:
                ref, rule = pred[key]
                found += 1
                correct += ref == gold
                per_rule[rule][0] += 1
                per_rule[rule][1] += ref == gold
    return {
        "precision": correct / found if found else None,
        "recall": correct / positives if positives else None,
        "pairs": found,
        "per_rule": {r: {"pairs": n, "correct": c} for r, (n, c) in per_rule.items()},
    }


def tune(corpus, labels):
    """Pick the threshold on hand-labeled papers outside the manual pool; report on the pool."""
    pool = set(manual_pool(labels))
    tuning = sorted({r["arxiv_id"] for r in labels} - pool)
    grid = {t: quality(corpus, labels, tuning, t) for t in THRESHOLDS}
    ok = [t for t in THRESHOLDS if (grid[t]["precision"] or 0) >= MIN_PRECISION]
    # ties go to the stricter threshold
    best = (
        max(ok, key=lambda t: (grid[t]["recall"] or 0, t))
        if ok
        else max(THRESHOLDS, key=lambda t: grid[t]["precision"] or 0)
    )
    return {
        "threshold": best,
        "margin": MARGIN,
        "tuning_papers": len(tuning),
        "tuning_grid": {str(t): grid[t] for t in THRESHOLDS},
        "manual_pool_papers": len(pool),
        "manual_pool_quality": quality(corpus, labels, sorted(pool), best),
    }


def run(src, labels_dir, out, seed=15, per_member=PER_MEMBER):
    """Write auto-labels.jsonl and rules.json; papers drawn per member with a fixed seed."""
    corpus, labels = Corpus(src), read_labels(labels_dir)
    report = tune(corpus, labels)
    hand = {r["arxiv_id"] for r in labels}
    by_member = {m: [] for m in MEMBERS}
    for a in corpus.papers():
        m = member_of(a)
        if m and a not in hand:
            by_member[m].append(a)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows, papers = [], {}
    for m in MEMBERS:
        candidates = by_member[m]
        random.Random(f"{seed}-{m}").shuffle(candidates)
        taken = 0
        for a in candidates:
            if taken == per_member:
                break
            entries = corpus.entries(a)
            pred = match_paper(entries, corpus.references(a), report["threshold"])
            if not pred:
                continue
            taken += 1
            papers[a] = {"member": m, "entries": len(entries), "pairs": len(pred)}
            rows += [
                {"arxiv_id": a, "citation_key": k, "groundtruth_arxiv_id": ref}
                | {"method": "auto", "labeler": "rules", "rule": rule}
                for k, (ref, rule) in sorted(pred.items())
            ]
        if taken < per_member:
            raise SystemExit(f"{m}: only {taken} papers with an automatic pair")
    (out / "auto-labels.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    report |= {
        "seed": seed,
        "papers": len(papers),
        "pairs": len(rows),
        "pairs_per_rule": {r: sum(x["rule"] == r for x in rows) for r in RULES},
        "per_paper": papers,
    }
    (out / "rules.json").write_text(json.dumps(report, indent=1))
    return report

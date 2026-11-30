"""Manual labelling support for Milestone 3: pick the papers to label, build a self-contained
labelling page and check the labels that come out of it.

A label is a matched pair: a BibTeX entry and the crawled reference of the same paper it describes
(`references.ref_arxiv_id`). The file also keeps the entries a labeler checked and found no reference
for (`groundtruth_arxiv_id` null); they are not labels. One JSON object per line:
    {"arxiv_id", "citation_key", "groundtruth_arxiv_id", "method", "labeler"}
A paper joins the manual pool with MIN_PAIRS pairs; each member needs MIN_PAPERS such papers.
"""

import collections
import json
import random
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from . import publish
from .matching import autolabel, clean

MIN_PAIRS = 20
MIN_PAPERS = 5
PAGE = Path(__file__).with_name("label.html")


def _read(src, table, ids=None):
    filters = [("arxiv_id", "in", ids)] if ids is not None else None
    files = sorted((Path(src) / "data" / table).glob("*.parquet"))
    return pa.concat_tables([pq.read_table(f, filters=filters) for f in files])


def _grouped(src, table, ids):
    out = collections.defaultdict(list)
    for row in _read(src, table, ids).to_pylist():
        out[row["arxiv_id"]].append(row)
    return out


def eligible(src, member, min_refs=5, max_refs=150):
    """Papers of the member with enough BibTeX entries and a manageable candidate list."""
    entries = collections.Counter(_read(src, "bibtex")["arxiv_id"].to_pylist())
    refs = collections.Counter(_read(src, "references")["arxiv_id"].to_pylist())
    return sorted(
        a
        for a, n in entries.items()
        if n >= MIN_PAIRS and min_refs <= refs[a] <= max_refs and publish.in_span(a, member)
    )


def draw(src, member, n, exclude=(), seed=15, min_visible=25):
    """Draw n papers whose entries simple rules can already pair at least `min_visible` times,
    so a labeler is likely to find MIN_PAIRS pairs. Only the choice of papers uses the rules:
    the page never shows their answers."""
    pool = [a for a in eligible(src, member) if a not in set(exclude)]
    random.Random(f"{seed}-{member}").shuffle(pool)
    chosen = []
    for start in range(0, len(pool), 50):
        batch = pool[start : start + 50]
        entries, refs = _grouped(src, "bibtex", batch), _grouped(src, "references", batch)
        for a in batch:
            if len(autolabel.match_paper(entries[a], refs[a])) >= min_visible:
                chosen.append(a)
                if len(chosen) == n:
                    return chosen
    raise SystemExit(f"Only {len(chosen)} papers of {member} reach {min_visible} visible pairs")


def prepare(
    src, member, out, papers=10, per_paper=None, seed=15, earlier=None, include=(), min_visible=25
):
    """Write tasks.json + label.html for: the papers of an earlier labels file (answers preloaded),
    the `include` papers and `papers` newly drawn ones. Every entry is offered unless `per_paper`."""
    done = (
        [json.loads(x) for x in Path(earlier).read_text().splitlines() if x.strip()]
        if earlier
        else []
    )
    old = list(dict.fromkeys(r["arxiv_id"] for r in done))
    focus = list(dict.fromkeys(include))
    new = draw(src, member, papers, old + focus, seed, min_visible) if papers else []
    chosen = focus + new + [a for a in old if a not in focus]
    rng = random.Random(f"{seed}-{member}-entries")
    meta = {r["arxiv_id"]: r for r in _read(src, "papers", chosen).to_pylist()}
    entries, refs = _grouped(src, "bibtex", chosen), _grouped(src, "references", chosen)
    tasks = {
        "member": member,
        "seed": seed,
        "min_pairs": MIN_PAIRS,
        "min_papers": MIN_PAPERS,
        "papers": [],
        "preload": [
            {k: r[k] for k in ("arxiv_id", "citation_key", "groundtruth_arxiv_id")} for r in done
        ],
    }
    for arxiv_id in chosen:
        rows = sorted(entries[arxiv_id], key=lambda r: r["citation_key"])
        if per_paper:
            rows = sorted(
                rng.sample(rows, min(per_paper, len(rows))), key=lambda r: r["citation_key"]
            )
        unique = {r["ref_arxiv_id"]: r for r in refs[arxiv_id]}
        tasks["papers"].append(
            {
                "arxiv_id": arxiv_id,
                "title": meta[arxiv_id]["title"],
                "focus": arxiv_id in focus or arxiv_id in new,
                "entries": [
                    {k: r[k] for k in ("citation_key", "entry_type", "title", "authors", "year")}
                    | {k: r[k] for k in ("journal", "doi", "url")}
                    for r in rows
                ],
                "refs": [
                    {
                        k: r[k]
                        for k in ("ref_arxiv_id", "ref_title", "ref_authors", "ref_submission_date")
                    }
                    for _, r in sorted(unique.items())
                ],
            }
        )
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "tasks.json").write_text(json.dumps(tasks, ensure_ascii=False))
    payload = json.dumps(tasks, ensure_ascii=False).replace("</", "<\\/")
    (out / "label.html").write_text(PAGE.read_text().replace("__DATA__", payload))
    return tasks, new


def _similar(entry, ref):
    a, b = set(clean.tokens(entry["title"])), set(clean.tokens(ref["ref_title"]))
    return len(a & b) / len(a | b) if a and b else 0.0


def check(labels_path, tasks_path):
    """Validate a labels file against tasks.json; returns (problems, warnings, summary)."""
    tasks = json.loads(Path(tasks_path).read_text())
    papers = {p["arxiv_id"]: p for p in tasks["papers"]}
    seen, pairs, problems, warnings, answered = set(), collections.Counter(), [], [], 0
    for n, line in enumerate(Path(labels_path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        paper = papers.get(row.get("arxiv_id"))
        if paper is None:
            problems.append(f"line {n}: {row.get('arxiv_id')} is not one of the assigned papers")
            continue
        key = (row["arxiv_id"], row.get("citation_key"))
        entry = next((e for e in paper["entries"] if e["citation_key"] == key[1]), None)
        if entry is None:
            problems.append(f"line {n}: unknown entry {key}")
        if key in seen:
            problems.append(f"line {n}: duplicate label for {key}")
        seen.add(key)
        answered += 1
        truth = row.get("groundtruth_arxiv_id")
        if truth is None:
            continue
        ref = next((r for r in paper["refs"] if r["ref_arxiv_id"] == truth), None)
        if ref is None:
            problems.append(f"line {n}: {truth} is not a reference of {row['arxiv_id']}")
            continue
        pairs[row["arxiv_id"]] += 1
        if entry and truth not in clean.arxiv_ids(entry) and _similar(entry, ref) < 0.3:
            warnings.append(f"line {n}: {key[1]!r} -> {truth}: titles differ, please re-check")
    qualifying = sorted(a for a in papers if pairs[a] >= tasks.get("min_pairs", MIN_PAIRS))
    if len(qualifying) < tasks.get("min_papers", MIN_PAPERS):
        problems.append(
            f"{len(qualifying)} papers with {tasks.get('min_pairs', MIN_PAIRS)}+ pairs, "
            f"need {tasks.get('min_papers', MIN_PAPERS)}"
        )
    summary = {
        "member": tasks["member"],
        "answered": answered,
        "pairs": sum(pairs.values()),
        "qualifying_papers": qualifying,
        "pairs_per_paper": {a: pairs[a] for a in papers},
    }
    return problems, warnings, summary

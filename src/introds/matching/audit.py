"""Prepare blind audits of automatic labels and summarize two auditors' verdicts."""

import collections
import hashlib
import json
import math
import random
from pathlib import Path

import pyarrow.parquet as pq

from .data import MEMBERS, Corpus, member_of

SAMPLE_COUNTS = {"fuzzy_title": 150, "identifier": 100, "exact_title": 100}
VERDICTS = {"correct", "wrong", "unsure"}
WILSON_Z = 1.959963984540054


def _read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def _plain(value):
    """Convert Pandas and NumPy values from the local tables to JSON values."""
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if hasattr(value, "tolist"):
        return _plain(value.tolist())
    if hasattr(value, "item"):
        return _plain(value.item())
    return value


def _sample(rows, seed, counts=SAMPLE_COUNTS):
    grouped = collections.defaultdict(list)
    seen = set()
    for row in rows:
        rule = row.get("rule")
        if rule not in counts:
            continue
        key = (row["arxiv_id"], row["citation_key"])
        if key in seen:
            raise SystemExit(f"Duplicate automatic label: {key}")
        seen.add(key)
        grouped[rule].append(row)
    rng = random.Random(seed)
    sample = []
    for rule, count in counts.items():
        population = sorted(grouped[rule], key=lambda r: (r["arxiv_id"], r["citation_key"]))
        if len(population) < count:
            raise SystemExit(f"{rule}: need {count} automatic labels, found {len(population)}")
        sample.extend(rng.sample(population, count))
    rng.shuffle(sample)
    return sample


def _page(tasks, auditor):
    visible = [
        {
            key: item[key]
            for key in (
                "pair_id",
                "arxiv_id",
                "citation_key",
                "paper_title",
                "entry",
                "proposed_ref",
                "refs",
            )
        }
        for item in tasks
    ]
    data = json.dumps(visible, ensure_ascii=False, allow_nan=False).replace("</", "<\\/")
    sample = [(item["arxiv_id"], item["citation_key"]) for item in visible]
    sample_id = hashlib.sha256(json.dumps(sample).encode()).hexdigest()[:12]
    namespace = hashlib.sha256(f"{sample_id}:{auditor}".encode()).hexdigest()[:12]
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Automatic label audit</title>
<style>
body{{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f5f6f8;color:#202124}}
header{{position:sticky;top:0;background:white;padding:12px 20px;border-bottom:1px solid #ddd;z-index:2;display:flex;gap:16px;align-items:center}}
header strong{{font-size:18px}} header span{{margin-left:auto}} main{{max-width:1000px;margin:20px auto;padding:0 16px}}
.note,.card{{background:white;border:1px solid #ddd;border-radius:10px;padding:16px;margin:14px 0}}
.card h2{{font-size:18px;margin:0 0 8px}} .meta{{color:#555;white-space:pre-wrap}}
.proposed{{border:2px solid #3178c6;background:#eef6ff;border-radius:8px;padding:12px;margin:12px 0}}
.badge{{font-size:12px;color:#14569c;font-weight:700;text-transform:uppercase}}
.candidate{{border-top:1px solid #eee;padding:10px 4px}} .candidate small{{color:#666}}
.choices{{display:flex;gap:12px;flex-wrap:wrap;margin-top:12px}} button{{font:inherit;padding:7px 12px;border:1px solid #aaa;border-radius:6px;background:#fff;cursor:pointer}}
button.selected{{background:#205fa8;color:white;border-color:#205fa8}} input{{font:inherit;padding:8px;min-width:220px}}
</style>
<header><strong>Automatic label audit</strong><span id="progress"></span><button id="download">Download verdicts</button></header>
<main><section class="note"><b>Independent review</b><p>For each entry, inspect the proposed reference against the entry and the full candidate list. Mark whether the proposed reference describes the same work, even if the published version differs from the preprint. Choose “Unsure” when evidence is insufficient. The rule used to propose the match is not shown.</p><input id="filter" placeholder="Filter by paper, citation key, or title"></section><div id="items"></div></main>
<script>
const DATA={data}; const AUDITOR={json.dumps(auditor)}; const STORE="introds-audit-{namespace}-"+AUDITOR;
let state={{}}; try{{state=JSON.parse(localStorage.getItem(STORE)||"{{}}")}}catch{{}}
const save=()=>{{try{{localStorage.setItem(STORE,JSON.stringify(state))}}catch{{}}}};
function render(){{
 const q=document.getElementById("filter").value.toLowerCase(); const root=document.getElementById("items"); root.replaceChildren();
 const shown=DATA.filter(x=>(x.arxiv_id+" "+x.citation_key+" "+x.entry.title+" "+x.paper_title).toLowerCase().includes(q));
 for(const x of shown){{
   const card=document.createElement("section");card.className="card";
   const h=document.createElement("h2");h.textContent=x.entry.title||"(entry has no title)";card.append(h);
   const meta=document.createElement("div");meta.className="meta";meta.textContent=`Paper ${{x.arxiv_id}} — ${{x.paper_title}}\\nEntry ${{x.citation_key}} · ${{x.entry.authors||[]}} · ${{x.entry.year||""}} · ${{x.entry.journal||""}}`;card.append(meta);
   const p=document.createElement("div");p.className="proposed";const tag=document.createElement("div");tag.className="badge";tag.textContent="Proposed reference";p.append(tag);p.append(candidate(x.proposed_ref));card.append(p);
   const other=document.createElement("details");const summary=document.createElement("summary");summary.textContent=`All candidates (${{x.refs.length}})`;other.append(summary);for(const r of x.refs)other.append(candidate(r));card.append(other);
   const choices=document.createElement("div");choices.className="choices";
   for(const v of ["correct","wrong","unsure"]){{const b=document.createElement("button");b.textContent=v[0].toUpperCase()+v.slice(1);if(state[x.pair_id]===v)b.className="selected";b.onclick=()=>{{state[x.pair_id]=v;save();render()}};choices.append(b)}}
   card.append(choices);root.append(card);
 }}
 const done=Object.keys(state).filter(k=>DATA.some(x=>x.pair_id===k)).length;document.getElementById("progress").textContent=`${{done}} / ${{DATA.length}} reviewed`;
}}
function candidate(r){{const d=document.createElement("div");d.className="candidate";const t=document.createElement("b");t.textContent=r.ref_title||"(no reference title)";d.append(t);const m=document.createElement("div");m.textContent=`${{r.ref_authors||[]}} · ${{r.ref_submission_date||""}} · arXiv:${{r.ref_arxiv_id}}`;m.className="meta";d.append(m);return d}}
document.getElementById("filter").oninput=render;
document.getElementById("download").onclick=()=>{{const rows=DATA.filter(x=>state[x.pair_id]).map(x=>({{arxiv_id:x.arxiv_id,citation_key:x.citation_key,verdict:state[x.pair_id],auditor:AUDITOR}}));const blob=new Blob([rows.map(x=>JSON.stringify(x)).join("\\n")+"\\n"],{{type:"application/x-ndjson"}});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=`audit-labels-${{AUDITOR}}.jsonl`;a.click();URL.revokeObjectURL(a.href)}};
render();
</script></html>"""


def prepare(auto_labels, src, out, auditors, seed=15):
    """Write a fixed stratified sample, private key, and one blinded page per auditor."""
    if len(auditors) != 2 or auditors[0] == auditors[1]:
        raise SystemExit("Pass two distinct auditor IDs")
    if any(auditor not in MEMBERS for auditor in auditors):
        raise SystemExit(f"Auditors must be member IDs: {', '.join(MEMBERS)}")
    rows = _sample(_read_jsonl(auto_labels), seed)
    corpus = Corpus(src)
    paper_titles = {}
    for file in sorted((Path(src) / "data" / "papers").glob("*.parquet")):
        for row in pq.read_table(file, columns=["arxiv_id", "title"]).to_pylist():
            paper_titles[row["arxiv_id"]] = row["title"]
    tasks, key_rows = [], []
    for row in rows:
        arxiv_id, citation_key = row["arxiv_id"], row["citation_key"]
        entry = next(
            (e for e in corpus.entries(arxiv_id) if e["citation_key"] == citation_key), None
        )
        refs = corpus.references(arxiv_id)
        proposed = next((r for r in refs if r["ref_arxiv_id"] == row["groundtruth_arxiv_id"]), None)
        if entry is None or proposed is None:
            raise SystemExit(
                f"Automatic pair cannot be resolved in the source tables: "
                f"{(arxiv_id, citation_key)}"
            )
        pair_id = hashlib.sha256(f"{arxiv_id}\0{citation_key}".encode()).hexdigest()[:20]
        item = {
            "pair_id": pair_id,
            "arxiv_id": arxiv_id,
            "citation_key": citation_key,
            "paper_title": paper_titles.get(arxiv_id, ""),
            "entry": _plain(
                {k: entry.get(k) for k in ("title", "authors", "year", "journal", "doi", "url")}
            ),
            "proposed_ref": _plain(proposed),
            "refs": [_plain(r) for r in sorted(refs, key=lambda r: r["ref_arxiv_id"])],
        }
        tasks.append(item)
        key_rows.append(
            {
                "pair_id": pair_id,
                "arxiv_id": arxiv_id,
                "citation_key": citation_key,
                "proposed_arxiv_id": row["groundtruth_arxiv_id"],
                "rule": row["rule"],
            }
        )
    audit_id = hashlib.sha256(
        json.dumps([(r["arxiv_id"], r["citation_key"]) for r in key_rows]).encode()
    ).hexdigest()[:12]
    member_counts = collections.Counter(member_of(row["arxiv_id"]) for row in key_rows)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    key = {
        "audit_id": audit_id,
        "reviewer_type": "member",
        "seed": seed,
        "sample_counts": SAMPLE_COUNTS,
        "sample_by_member": {member: member_counts[member] for member in MEMBERS},
        "auditors": list(auditors),
        "pairs": key_rows,
    }
    (out / "audit-key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n")
    for auditor in auditors:
        (out / f"audit-{auditor}.html").write_text(_page(tasks, auditor))
    return {
        "audit_id": audit_id,
        "sample_counts": dict(collections.Counter(r["rule"] for r in key_rows)),
        "sample_by_member": key["sample_by_member"],
        "pairs": len(key_rows),
        "pages": [str(out / f"audit-{a}.html") for a in auditors],
    }


def wilson(successes, trials, z=WILSON_Z):
    """Wilson score interval for a binomial proportion, or None with no trials."""
    if not trials:
        return None
    p = successes / trials
    z2 = z * z
    den = 1 + z2 / trials
    center = (p + z2 / (2 * trials)) / den
    radius = z * ((p * (1 - p) / trials + z2 / (4 * trials * trials)) ** 0.5) / den
    return [max(0.0, center - radius), min(1.0, center + radius)]


def _kappa(labels_a, labels_b):
    n = len(labels_a)
    if not n:
        return {"count": 0, "observed_agreement": None, "cohen_kappa": None}
    observed = sum(a == b for a, b in zip(labels_a, labels_b)) / n
    categories = VERDICTS
    expected = sum(
        sum(a == c for a in labels_a) / n * sum(b == c for b in labels_b) / n for c in categories
    )
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return {"count": n, "observed_agreement": observed, "cohen_kappa": kappa}


REVIEWER_TYPES = ("member", "ai")


def check(key_path, labels_a_path, labels_b_path, reviewer_type):
    """Validate both complete verdict files and report conservative per-rule precision.
    `reviewer_type` says who gave the verdicts ("member" or "ai"); it is stated by the caller, not read
    from the key, so the report cannot claim a member audit the caller did not assert. Only a member audit
    is final: an audit by AI reviewers stays provisional."""
    if reviewer_type not in REVIEWER_TYPES:
        raise SystemExit(f"reviewer_type must be one of {REVIEWER_TYPES}")
    key = json.loads(Path(key_path).read_text())
    if len(key.get("auditors", [])) != 2 or key["auditors"][0] == key["auditors"][1]:
        raise SystemExit("Audit key must name two distinct auditors")
    pairs = {r["pair_id"]: r for r in key["pairs"]}
    answers = []
    for auditor, path in zip(key["auditors"], (labels_a_path, labels_b_path)):
        mapped = {}
        for row in _read_jsonl(path):
            pair_id = row.get("pair_id")
            if pair_id is None:
                matches = [
                    r["pair_id"]
                    for r in key["pairs"]
                    if (r["arxiv_id"], r["citation_key"])
                    == (row.get("arxiv_id"), row.get("citation_key"))
                ]
                pair_id = matches[0] if len(matches) == 1 else None
            if pair_id not in pairs:
                raise SystemExit(f"Unknown audit pair in {path}: {row}")
            if pair_id in mapped:
                raise SystemExit(f"Duplicate verdict for {pair_id} in {path}")
            if row.get("auditor") != auditor:
                raise SystemExit(f"Expected auditor {auditor!r} in {path}")
            if row.get("verdict") not in VERDICTS:
                raise SystemExit(f"Invalid verdict in {path}: {row.get('verdict')!r}")
            mapped[pair_id] = row["verdict"]
        missing = set(pairs) - set(mapped)
        if missing:
            raise SystemExit(f"{auditor}: {len(missing)} audit verdicts are missing")
        answers.append(mapped)
    rule_results = {}
    for rule in SAMPLE_COUNTS:
        selected = [r for r in key["pairs"] if r["rule"] == rule]
        decisive = [
            r for r in selected if all(a[r["pair_id"]] in {"correct", "wrong"} for a in answers)
        ]
        correct = sum(all(a[r["pair_id"]] == "correct" for a in answers) for r in decisive)
        rule_results[rule] = {
            "sampled": len(selected),
            "decisive_both": len(decisive),
            "correct_both": correct,
            "disagreement_decisive": sum(
                answers[0][r["pair_id"]] != answers[1][r["pair_id"]] for r in decisive
            ),
            "precision": correct / len(decisive) if decisive else None,
            "wilson_95": wilson(correct, len(decisive)),
            "agreement": _kappa(
                [answers[0][r["pair_id"]] for r in selected],
                [answers[1][r["pair_id"]] for r in selected],
            ),
        }
    all_rows = key["pairs"]
    result = {
        "audit_id": key["audit_id"],
        "reviewer_type": reviewer_type,
        "provisional": reviewer_type != "member",
        "seed": key["seed"],
        "auditors": key["auditors"],
        "sample_by_member": key.get("sample_by_member"),
        "precision_definition": (
            "Both auditors must give a decisive verdict; a pair counts correct only when both "
            "say correct. Disagreements count against precision."
        ),
        "overall_agreement": _kappa(
            [answers[0][r["pair_id"]] for r in all_rows],
            [answers[1][r["pair_id"]] for r in all_rows],
        ),
        "per_rule": rule_results,
    }
    return result


def integrate(report, rules_path):
    """Add a completed independent audit to the automatic-label statistics."""
    rules_path = Path(rules_path)
    rules = json.loads(rules_path.read_text())
    for rule, expected in SAMPLE_COUNTS.items():
        result = report.get("per_rule", {}).get(rule, {})
        if result.get("sampled") != expected:
            raise SystemExit(f"{rule}: audit report must contain {expected} sampled pairs")
    rules["audit"] = report
    rules_path.write_text(json.dumps(rules, indent=1) + "\n")
    return rules

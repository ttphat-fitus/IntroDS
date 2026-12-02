"""Train and evaluate the rankers; write model, metrics, error cases and the pair features."""

import json
import pickle
import resource
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import evaluate, features, masking
from .clean import arxiv_ids, damage, norm
from .data import Corpus, read_labels
from .model import BASELINES, Baseline, LambdaMART, LogReg

MANUAL_COPIES = (1, 5)  # how many times a manual query counts against an automatic one
LAMBDAMART = ({"num_leaves": 15, "n_estimators": 300}, {"num_leaves": 31, "n_estimators": 600})


def _peak_rss():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024  # bytes


def gold_labels(labels, auto_labels, split):
    """{(arxiv_id, citation_key): ref} for the matched pairs of the split papers."""
    gold = {}
    for r in labels + auto_labels:
        if r["groundtruth_arxiv_id"] and r["arxiv_id"] in split:
            gold[(r["arxiv_id"], r["citation_key"])] = r["groundtruth_arxiv_id"]
    return gold


def _subsets(split, partition):
    papers = {a for a, s in split.items() if s["partition"] == partition}
    return {
        "all": papers,
        "manual": {a for a in papers if split[a]["pool"] == "manual"},
        "auto": {a for a in papers if split[a]["pool"] == "auto"},
    }


def _measure(model, frame, gold, papers):
    sub = frame[frame.arxiv_id.isin(papers)]
    keys = {k: v for k, v in gold.items() if k[0] in papers}
    ranks = evaluate.gold_ranks(sub, model.score(sub), keys)
    return {"mrr@5": evaluate.mrr_at_5(ranks), "pairs": len(keys)}, ranks


def _train_rows(frame, gold, split, copies):
    """Pairs of the training entries that have a label, the target and the query copies."""
    train = {a for a, s in split.items() if s["partition"] == "train"}
    keys = list(zip(frame.arxiv_id, frame.citation_key))
    mask = np.array([k[0] in train and k in gold for k in keys])
    f = frame[mask]
    y = np.array(
        [gold[k] == ref for k, ref in zip(zip(f.arxiv_id, f.citation_key), f.ref_arxiv_id)]
    )
    c = np.where(f.arxiv_id.map(lambda a: split[a]["pool"] == "manual"), copies, 1)
    return f, y.astype(int), c


def _candidates(feature_names):
    """In order of simplicity: on equal validation scores the first one is kept."""
    yield from (cls() for cls in BASELINES)
    for copies in MANUAL_COPIES:
        yield copies, LogReg(feature_names)
        for params in LAMBDAMART:
            yield copies, LambdaMART(feature_names, **params)


def _select(frame, gold, split, feature_names):
    """Fit every candidate; return the best learned model by validation MRR@5, the best of each
    family and the whole comparison."""
    valid = _subsets(split, "valid")["all"]
    results, best = [], {}
    for item in _candidates(feature_names):
        copies, model = (1, item) if isinstance(item, BASELINES) else item
        f, y, c = _train_rows(frame, gold, split, copies)
        model.fit(f, y, c)
        score = _measure(model, frame, gold, valid)[0]["mrr@5"]
        params = getattr(model, "params", {})
        results.append(
            {"model": model.name, "manual_copies": copies, **params, "valid_mrr@5": score}
        )
        if model.name not in best or score > best[model.name][0]:  # ties keep the simpler
            best[model.name] = (score, model, copies)
    learned = [v for k, v in best.items() if k not in {c.name for c in BASELINES}]
    _, chosen, copies = max(learned, key=lambda v: v[0])  # max keeps the first of equals
    return chosen, copies, {k: v[1] for k, v in best.items()}, results


def _refit(like, copies, frame, gold, split, feature_names):
    """A new model of the same kind and settings as `like`, on other features."""
    model = (
        LogReg(feature_names)
        if isinstance(like, LogReg)
        else LambdaMART(feature_names, **like.params)
    )
    f, y, c = _train_rows(frame, gold, split, copies)
    return model.fit(f, y, c)


def _report(models, frame, gold, split):
    table = {}
    for name, model in models.items():
        table[name] = {}
        for part in ("valid", "test"):
            for subset, papers in _subsets(split, part).items():
                table[name][f"{part}/{subset}"] = _measure(model, frame, gold, papers)[0]
    return table


def _errors(model, frame, gold, split, corpus):
    """Validation and test pairs not ranked first, with what was ranked first."""
    rows = []
    papers = _subsets(split, "valid")["all"] | _subsets(split, "test")["all"]
    sub = frame[frame.arxiv_id.isin(papers)].assign(_s=lambda f: model.score(f))
    keys = {k: v for k, v in gold.items() if k[0] in papers}
    ranks = evaluate.gold_ranks(sub, sub["_s"].to_numpy(), keys)
    titles = {}
    for a in papers:
        for r in corpus.references(a):
            titles[(a, r["ref_arxiv_id"])] = r["ref_title"]
        for e in corpus.entries(a):
            titles[(a, e["citation_key"])] = e
    for (a, k), rank in ranks.items():
        if rank == 1:
            continue
        top = sub[(sub.arxiv_id == a) & (sub.citation_key == k)].sort_values("_s").iloc[-1]
        entry = titles[(a, k)]
        rows.append(
            {
                "arxiv_id": a,
                "partition": split[a]["partition"],
                "pool": split[a]["pool"],
                "citation_key": k,
                "rank": int(rank),
                "entry_title": entry["title"],
                "gold": gold[(a, k)],
                "gold_title": titles.get((a, gold[(a, k)])),
                "top": top.ref_arxiv_id,
                "top_title": titles.get((a, top.ref_arxiv_id)),
                "damage": damage(entry),
                "has_id": bool(arxiv_ids(entry)),
            }
        )
    return rows


def coverage(corpus, frame, gold, split):
    """Per partition: entries, entries with a candidate list, scored entries (a matched pair whose
    reference is a candidate) and the matched pairs lost because the reference is no candidate."""
    candidates = set(zip(frame.arxiv_id, frame.citation_key, frame.ref_arxiv_id))
    scored_keys = {(a, k) for a, k, _ in candidates}
    out = {}
    for part in ("train", "valid", "test"):
        papers = {a for a, s in split.items() if s["partition"] == part}
        keys = [(a, e["citation_key"]) for a in papers for e in corpus.entries(a)]
        pairs = {k: v for k, v in gold.items() if k[0] in papers}
        out[part] = {
            "papers": len(papers),
            "entries": len(keys),
            "with_candidates": sum(k in scored_keys for k in keys),
            "matched_pairs": len(pairs),
            "reference_not_candidate": sum(
                (a, k, v) not in candidates for (a, k), v in pairs.items()
            ),
        }
    return out


def run(src, labels_dir, m3_dir, limit=None):
    started = time.perf_counter()
    m3_dir = Path(m3_dir)
    split = json.loads((m3_dir / "split.json").read_text())["papers"]
    labels, auto = read_labels(labels_dir), read_labels(m3_dir / "auto-labels.jsonl")
    corpus = Corpus(src)
    papers = sorted(split)
    if limit:  # quick check: the first `limit` papers of each partition
        keep = {
            p: [a for a in papers if split[a]["partition"] == p][:limit]
            for p in ("train", "valid", "test")
        }
        papers = sorted(a for v in keep.values() for a in v)
        split = {a: split[a] for a in papers}
    gold = gold_labels(labels, auto, split)
    train = [a for a in papers if split[a]["partition"] == "train"]
    titles = [e["title"] for a in train for e in corpus.entries(a)]
    titles += [r["ref_title"] for a in train for r in corpus.references(a)]
    tfidf = features.fit_tfidf([norm(t) for t in titles])
    timings, results, mask = {}, {}, {}
    for variant in features.VARIANTS:
        t = time.perf_counter()
        frame = features.build(corpus, papers, tfidf, variant)
        timings[f"features_{variant}_s"] = time.perf_counter() - t
        if features.VARIANTS[variant] is not None:
            entries = [e for a in papers for e in corpus.entries(a)]
            mask[variant] = masking.check(entries, frame, features.VARIANTS[variant])
        t = time.perf_counter()
        chosen, copies, per_family, selection = _select(frame, gold, split, features.FEATURES)
        timings[f"training_{variant}_s"] = time.perf_counter() - t
        results[variant] = {
            "chosen": {
                "model": chosen.name,
                "manual_copies": copies,
                **getattr(chosen, "params", {}),
            },
            "selection": selection,
            "scores": _report(per_family, frame, gold, split),
            "ablation": {
                group: _report(
                    {
                        "m": _refit(
                            chosen,
                            copies,
                            frame,
                            gold,
                            split,
                            [f for f in features.FEATURES if f not in names],
                        )
                    },
                    frame,
                    gold,
                    split,
                )["m"]
                for group, names in features.GROUPS.items()
            },
        }
        errors = pd.DataFrame(
            [
                r | {"model": m.name}
                for m in (per_family[Baseline.name], chosen)
                for r in _errors(m, frame, gold, split, corpus)
            ]
        )
        errors.to_csv(m3_dir / f"errors-{variant}.csv", index=False)
        if variant == "required":
            model, pairs = chosen, frame
            cover = coverage(corpus, frame, gold, split)
    with open(m3_dir / "model.pkl", "wb") as f:
        pickle.dump({"model": model, "tfidf": tfidf}, f)
    pairs.to_parquet(m3_dir / "pairs.parquet", index=False)
    importance = getattr(model.model, "feature_importances_", None)
    metrics = {
        "split": {
            part: {pool: len(v) for pool, v in _subsets(split, part).items()}
            for part in ("train", "valid", "test")
        },
        "pairs": {
            part: sum(1 for k in gold if split[k[0]]["partition"] == part)
            for part in ("train", "valid", "test")
        },
        "coverage": cover,
        "masking": mask,
        "feature_rows": len(pairs),
        "results": results,
        "feature_importance": None
        if importance is None
        else dict(zip(model.features, map(int, importance))),
        "timings_s": timings | {"total_s": time.perf_counter() - started},
        "peak_rss_bytes": _peak_rss(),
    }
    (m3_dir / "metrics.json").write_text(json.dumps(metrics, indent=1))
    return metrics

"""Figures and the result table of Milestone 3, generated from the files of the pipeline."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .data import MEMBERS, member_of, read_labels

COLORS = {"manual": "#4C72B0", "auto": "#DD8452", "pos": "#55A868", "neg": "#C44E52"}
VARIANT_NAMES = {
    "required": "Required",
    "hidden_identifiers": "IDs hidden",
    "hidden_identifiers_and_title": "IDs + title hidden",
}
SHOWN = [
    "title_jaccard",
    "title_tfidf",
    "author_overlap",
    "year_diff",
    "text_token_set",
    "id_match",
]


def _style():
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "font.size": 10,
        }
    )


def labels_figure(labels, path):
    rows = []
    for m in MEMBERS:
        mine = [r for r in labels if member_of(r["arxiv_id"]) == m]
        rows.append(
            {
                "member": m,
                "pairs": sum(r["groundtruth_arxiv_id"] is not None for r in mine),
                "no reference": sum(r["groundtruth_arxiv_id"] is None for r in mine),
            }
        )
    frame = pd.DataFrame(rows).set_index("member")
    ax = frame.plot.bar(stacked=True, color=[COLORS["pos"], "#BBBBBB"], figsize=(6, 3.2), rot=0)
    ax.axhline(100, color="black", lw=0.8, ls="--")
    ax.set(
        ylabel="answered entries", title="Manual labels per member (5 papers with 20+ pairs each)"
    )
    plt.tight_layout()
    plt.savefig(path)
    plt.close()
    return frame


def rules_figure(rules, path):
    counts = pd.Series(rules["pairs_per_rule"])
    quality = rules["manual_pool_quality"]
    _, ax = plt.subplots(figsize=(6, 3.2))
    ax.bar(counts.index, counts.values, color=COLORS["auto"])
    for i, (name, n) in enumerate(counts.items()):
        q = quality["per_rule"][name]
        acc = f"{q['correct']}/{q['pairs']}" if q["pairs"] else "-"
        ax.text(i, n, f"{n:,}\nmanual check {acc}", ha="center", va="bottom", fontsize=8)
    ax.set(
        ylabel="automatic pairs",
        ylim=(0, counts.max() * 1.3),
        title=f"Automatic labels: {rules['papers']:,} papers, precision {quality['precision']:.3f}, "
        f"recall {quality['recall']:.3f}",
    )
    plt.tight_layout()
    plt.savefig(path)
    plt.close()


def features_figure(pairs, gold, split, path):
    manual = {a for a, s in split.items() if s["pool"] == "manual"}
    sub = pairs[pairs.arxiv_id.isin(manual)]
    keys = list(zip(sub.arxiv_id, sub.citation_key))
    sub = sub[[k in gold for k in keys]]
    pos = [gold[k] == r for k, r in zip(zip(sub.arxiv_id, sub.citation_key), sub.ref_arxiv_id)]
    sub = sub.assign(_pos=pos)
    fig, axes = plt.subplots(2, 3, figsize=(9, 5))
    for ax, name in zip(axes.flat, SHOWN):
        column = sub[name].dropna()
        bins = np.linspace(column.min(), column.max() if column.max() > column.min() else 1, 21)
        for flag, color, label in ((True, COLORS["pos"], "match"), (False, COLORS["neg"], "other")):
            values = sub.loc[sub._pos == flag, name].dropna()
            weights = np.full(len(values), 1 / max(len(values), 1))  # share of each class
            ax.hist(values, bins=bins, weights=weights, color=color, alpha=0.6, label=label)
        ax.set(title=name, ylim=(0, 1))
        ax.title.set_fontsize(9)
    axes.flat[0].legend(fontsize=8)
    fig.suptitle(
        "Manual pool: share of labeled pairs (match) and other candidates per feature value"
    )
    plt.tight_layout()
    plt.savefig(path)
    plt.close()


def mrr_figure(metrics, path):
    rows = []
    for variant, result in metrics["results"].items():
        for model, scores in result["scores"].items():
            rows.append(
                {
                    "experiment": VARIANT_NAMES[variant],
                    "model": model,
                    "test (all)": scores["test/all"]["mrr@5"],
                    "test (manual)": scores["test/manual"]["mrr@5"],
                }
            )
    frame = pd.DataFrame(rows)
    pivot = frame.pivot(index="experiment", columns="model", values="test (manual)")
    pivot = pivot.reindex(list(VARIANT_NAMES.values()))
    ax = pivot.plot.bar(figsize=(7, 3.4), rot=0)
    ax.set(ylabel="MRR@5", ylim=(0, 1.3), title="MRR@5 on the manual test papers", xlabel="")
    for container in ax.containers:
        ax.bar_label(container, fmt="%.3f", fontsize=7)
    ax.legend(fontsize=8, loc="upper center", ncols=3, frameon=False)
    plt.tight_layout()
    plt.savefig(path)
    plt.close()
    return frame


def ablation_figure(metrics, path, variant="hidden_identifiers_and_title"):
    result = metrics["results"][variant]
    full = result["scores"][result["chosen"]["model"]]["test/all"]["mrr@5"]
    drops = {g: full - s["test/all"]["mrr@5"] for g, s in result["ablation"].items()}
    _, ax = plt.subplots(figsize=(7, 3.2))
    ax.barh(list(drops), list(drops.values()), color=COLORS["manual"])
    ax.set(
        xlabel="MRR@5 lost on the test set when the group is removed",
        title=f"Ablation ({VARIANT_NAMES[variant]}, full model {full:.3f})\n"
        "(identifier and title are hidden here, so removing them changes nothing)",
    )
    plt.tight_layout()
    plt.savefig(path)
    plt.close()


def run(labels_dir, m3_dir):
    """Write figures/*.png and results.md into m3_dir."""
    _style()
    m3_dir = Path(m3_dir)
    out = m3_dir / "figures"
    out.mkdir(exist_ok=True)
    metrics = json.loads((m3_dir / "metrics.json").read_text())
    rules = json.loads((m3_dir / "rules.json").read_text())
    split = json.loads((m3_dir / "split.json").read_text())["papers"]
    labels = read_labels(labels_dir)
    gold = {(r["arxiv_id"], r["citation_key"]): r["groundtruth_arxiv_id"] for r in labels}
    gold = {k: v for k, v in gold.items() if v}
    labels_figure(labels, out / "labels.png")
    rules_figure(rules, out / "rules.png")
    features_figure(pd.read_parquet(m3_dir / "pairs.parquet"), gold, split, out / "features.png")
    frame = mrr_figure(metrics, out / "mrr.png")
    ablation_figure(metrics, out / "ablation.png")
    lines = ["| " + " | ".join(frame.columns) + " |", "|" + "---|" * len(frame.columns)]
    lines += [
        "| " + " | ".join(f"{v:.4f}" if isinstance(v, float) else str(v) for v in row) + " |"
        for row in frame.itertuples(index=False)
    ]
    table = "\n".join(lines)
    pairs = metrics["pairs"]
    (m3_dir / "results.md").write_text(
        "# Milestone 3 results\n\n"
        f"Labeled pairs: train {pairs['train']:,}, validation {pairs['valid']:,}, "
        f"test {pairs['test']:,}.\n\n{table}\n"
    )
    return sorted(p.name for p in out.glob("*.png"))

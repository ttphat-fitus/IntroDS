"""One group-wide split: per member, one manual and one automatic paper for test and for validation."""

import json
import random
from pathlib import Path

from .data import MEMBERS, manual_pool, member_of, read_labels

MIN_AUTO_PAIRS = 5  # automatic test / validation papers need enough pairs to measure


def build(labels, auto_labels, seed=15):
    """{arxiv_id: {"partition", "pool", "member"}} for every manual-pool and automatic paper."""
    manual = manual_pool(labels)
    auto_pairs = {}
    for r in auto_labels:
        auto_pairs[r["arxiv_id"]] = auto_pairs.get(r["arxiv_id"], 0) + 1
    overlap = set(manual) & set(auto_pairs)
    if overlap:
        raise ValueError(f"papers in both pools: {sorted(overlap)}")
    split = {}
    for m in MEMBERS:
        if not any(member_of(a) == m for a in manual + list(auto_pairs)):
            continue
        rng = random.Random(f"{seed}-split-{m}")
        for pool, papers, held_out in (
            ("manual", [a for a in manual if member_of(a) == m], None),
            ("auto", [a for a in sorted(auto_pairs) if member_of(a) == m], MIN_AUTO_PAIRS),
        ):
            eligible = [a for a in papers if held_out is None or auto_pairs[a] >= held_out]
            if len(eligible) < 2:
                raise ValueError(f"{m}: fewer than 2 {pool} papers for test and validation")
            test, valid = rng.sample(eligible, 2)
            for a in papers:
                part = "test" if a == test else "valid" if a == valid else "train"
                split[a] = {"partition": part, "pool": pool, "member": m}
    return split


def run(labels_dir, m3_dir, seed=15):
    m3_dir = Path(m3_dir)
    auto = read_labels(m3_dir / "auto-labels.jsonl")
    split = build(read_labels(labels_dir), auto, seed)
    (m3_dir / "split.json").write_text(json.dumps({"seed": seed, "papers": split}, indent=1))
    return split

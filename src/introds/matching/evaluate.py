"""MRR@5 over matched pairs: entries without a label are not samples (Lab Instructors)."""

import numpy as np


def ranks(frame, score):
    """Rank (1 = best) of every pair within its entry; ties broken by reference ID."""
    order = frame.assign(_s=score).sort_values(
        ["arxiv_id", "citation_key", "_s", "ref_arxiv_id"], ascending=[True, True, False, True]
    )
    order["_rank"] = order.groupby(["arxiv_id", "citation_key"]).cumcount() + 1
    return order["_rank"].reindex(frame.index).to_numpy()


def gold_ranks(frame, score, gold):
    """Rank of the labeled reference of each labeled entry; 0 if the reference is no candidate.
    `gold` maps (arxiv_id, citation_key) to the labeled ref_arxiv_id."""
    r = frame.assign(_rank=ranks(frame, score))
    hit = r[
        [gold.get((a, k)) == ref for a, k, ref in zip(r.arxiv_id, r.citation_key, r.ref_arxiv_id)]
    ]
    found = dict(zip(zip(hit.arxiv_id, hit.citation_key), hit._rank))
    return {key: found.get(key, 0) for key in gold}


def mrr_at_5(rank_by_key):
    if not rank_by_key:
        return None
    values = np.array(list(rank_by_key.values()))
    return float(np.where((values >= 1) & (values <= 5), 1.0 / np.maximum(values, 1), 0.0).mean())

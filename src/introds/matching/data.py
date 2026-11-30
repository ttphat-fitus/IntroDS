"""Tables, labels and pools used by the matching pipeline."""

import collections
import json
from pathlib import Path

import pandas as pd

from .. import publish, ranges

MIN_PAIRS = 20  # matched pairs that make a hand-labeled paper part of the manual pool
MEMBERS = [a[0] for a in ranges.ASSIGNMENTS]


def member_of(arxiv_id):
    return next((m for m in MEMBERS if publish.in_span(arxiv_id, m)), None)


class Corpus:
    """BibTeX entries and crawled references of every paper, grouped by paper."""

    def __init__(self, src):
        data = Path(src) / "data"
        self.bibtex = pd.read_parquet(data / "bibtex")
        self.bibtex["entry_type"] = self.bibtex["entry_type"].astype(str)
        self.refs = pd.read_parquet(
            data / "references",
            columns=["arxiv_id", "ref_arxiv_id", "ref_title", "ref_authors", "ref_submission_date"],
        ).drop_duplicates(["arxiv_id", "ref_arxiv_id"])
        self._entries = self.bibtex.groupby("arxiv_id").indices
        self._refs = self.refs.groupby("arxiv_id").indices

    def papers(self):
        """Papers that have at least one entry and one reference."""
        return sorted(set(self._entries) & set(self._refs))

    def entries(self, arxiv_id):
        rows = self._entries.get(arxiv_id)
        return [] if rows is None else self.bibtex.iloc[rows].to_dict("records")

    def references(self, arxiv_id):
        rows = self._refs.get(arxiv_id)
        return [] if rows is None else self.refs.iloc[rows].to_dict("records")


def read_labels(path):
    """Label rows of one JSONL file or of every *.jsonl in a folder; later files win on conflicts."""
    path = Path(path)
    # hidden files (macOS "._" metadata copied by archivers) are not label files
    files = (
        sorted(f for f in path.glob("*.jsonl") if not f.name.startswith("."))
        if path.is_dir()
        else [path]
    )
    rows = {}
    for f in files:
        for line in f.read_text().splitlines():
            if line.strip():
                row = json.loads(line)
                rows[(row["arxiv_id"], row["citation_key"])] = row
    return list(rows.values())


def pairs_per_paper(labels):
    return collections.Counter(r["arxiv_id"] for r in labels if r["groundtruth_arxiv_id"])


def manual_pool(labels):
    """Hand-labeled papers with at least MIN_PAIRS matched pairs."""
    return sorted(a for a, n in pairs_per_paper(labels).items() if n >= MIN_PAIRS)

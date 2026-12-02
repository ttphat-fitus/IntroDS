# Introduction

Term project report of Group 15 for Introduction to Data Science (HCMUS).

The project crawls the full-text LaTeX sources of the arXiv papers assigned to the group, parses
every version into a hierarchical structure, and matches citations to the crawled reference
metadata with a machine learning pipeline evaluated by MRR@5.

| Milestone | Topic | Status |
|---|---|---|
| 1 | [Data crawling](./m1/crawling.ipynb) | Done: 25,000 papers processed, 31,756 versions (30,054 with TeX, 1,655 without, 47 missing) |
| 2 | [Hierarchical parsing and standardization](./m2/parsing.ipynb) | Done: 30,054 versions parsed (100%), 11.9M elements, 1.0M BibTeX entries |
| 3 | [Reference matching](./m3/matching.ipynb) | Done: 798 hand-verified pairs (512 in the official pool of 25 papers) and 47,769 rule-labeled pairs; MRR@5 1.000 on 265 matched test pairs from 10 held-out papers, where a title-only baseline scores 0.998 (0.992 with identifiers and titles hidden) |

## Team and ranges

Each member was assigned about 5,000 arXiv IDs.

| Member | Range | Papers | Versions | Dataset (Hugging Face) |
|---|---|---|---|---|
| Nguyễn Cát Huy | 2610.02471 - 2610.07470 | 5,000 | 5,582 | [`nchuy/introds-m1`](https://huggingface.co/datasets/nchuy/introds-m1) |
| Tiết Trọng Khiêm | 2608.29007 - 2609.02833 | 5,000 | 5,930 | [`ttkhiem/introds-m2`](https://huggingface.co/datasets/ttkhiem/introds-m2) |
| Nguyễn Trực Phúc | 2607.18694 - 2607.23693 | 5,000 | 6,279 | [`Piggy3008/IntroDS_24127109`](https://huggingface.co/datasets/Piggy3008/IntroDS_24127109) |
| Lê Kiến Quốc | 2607.08694 - 2607.13693 | 5,000 | 6,494 | [`Quincyyy/introds-m4`](https://huggingface.co/datasets/Quincyyy/introds-m4) |
| Trịnh Tấn Phát | 2601.08156 - 2601.13155 | 5,000 | 7,471 | [`ttphat/introds-m5`](https://huggingface.co/datasets/ttphat/introds-m5) |

## Links

- Source code: <https://github.com/ttphat-fitus/IntroDS>
- Datasets (Hugging Face, Parquet): one public dataset per member with the tables of their range
  (`papers`, `references`, `elements`, `hierarchy`, `bibtex`, `predictions`), linked in the table above.
- This report: <https://ttphat-fitus.github.io/IntroDS-Book/> (source: <https://github.com/ttphat-fitus/IntroDS-Book>)

## How this book is built

Every figure and table is generated when the book is built: the notebooks read the small
statistics files in `data/` (exported with `python -m introds stats`) and are executed by
`jupyter-book build --html --execute` in GitHub Actions. To re-run a notebook yourself, use the
**Run** (power) button at the top of a notebook page: it starts a kernel on
[mybinder.org](https://mybinder.org) with the packages of `requirements.txt` (the first start can
take a few minutes).

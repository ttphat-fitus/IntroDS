# IntroDS-Book

Term project report (Jupyter Book 2 / MyST) of **Group 15** for *Introduction to Data Science* (HCMUS).

- **Live report**: <https://ttphat-fitus.github.io/IntroDS-Book/>
- **Source code**: <https://github.com/ttphat-fitus/IntroDS>

## Build Locally

Requires **Python 3.12+** (see [`runtime.txt`](runtime.txt)).

1. Install Python dependencies and Jupyter Book:

```bash
pip install -r requirements.txt jupyter-book
```

2. Build the static HTML site and execute all report notebooks:

```bash
jupyter-book build --html --execute
```

The built site is written to `_build/html/`.

To preview locally with live reload instead:

```bash
jupyter-book start --execute
```

> **Note:** GitHub Actions ([`.github/workflows/deploy.yml`](.github/workflows/deploy.yml)) runs `jupyter-book build --html --execute` on every push to `main` and publishes `_build/html/` to GitHub Pages.

## Directory Structure

```text
IntroDS-Book/
├── intro.md              # Landing page, team ranges, and project overview
├── myst.yml              # Jupyter Book 2 (MyST) configuration and table of contents
├── requirements.txt      # Python packages for executing the notebooks (and Binder)
├── runtime.txt           # Python version for Binder
├── m1/crawling.ipynb     # Milestone 1 report: Data Crawling
├── m2/parsing.ipynb      # Milestone 2 report: Hierarchical Parsing & Standardization
├── m3/matching.ipynb     # Milestone 3 report: Reference Matching
└── data/
    ├── m1/               # Precomputed statistics & logs for Milestone 1
    ├── m2/               # Precomputed statistics & logs for Milestone 2
    └── m3/               # Precomputed statistics & logs for Milestone 3
```

### `m1/`, `m2/`, and `m3/`

Each milestone directory contains the executable Jupyter notebook for that chapter (`m1/crawling.ipynb`, `m2/parsing.ipynb`, `m3/matching.ipynb`). Rather than loading the full multi-gigabyte raw dataset at build time, every notebook reads compact precomputed statistics from the matching folder under `data/` to render all tables and charts dynamically.

### `data/m1/`, `data/m2/`, and `data/m3/`

The `data/` folder stores lightweight summary artifacts exported from the main `IntroDS` pipeline so the book builds quickly and reproducibly:

- **`data/m1/`** — Milestone 1 (Data Crawling):
  - `m1/` – `m5/`: Per-member crawl statistics (`papers.parquet`, `resources.parquet`, `runs.parquet`, `summary.json`) and GNU `time` logs (`time_m*_*.txt`) for each member's 5,000-paper arXiv range.
  - `all/`: Merged statistics across all five members (25,000 papers, 31,756 versions).
  - `tables.json`: Schemas, row/shard counts, and sample records for the `papers` and `references` Parquet tables.
- **`data/m2/`** — Milestone 2 (Hierarchical Parsing & Standardization):
  - `papers.parquet`, `versions.parquet`, `resources.parquet`, `runs.parquet`, `summary.json`, `time_parse.txt`: Parsing success metrics, element counts, runtime, and resource usage across all parsed versions.
  - `example.json`: Sample parsed hierarchical document used to illustrate the output structure.
  - `tables.json`: Schemas, row/shard counts, and sample records for the `elements`, `hierarchy`, and `bibtex` tables.
- **`data/m3/`** — Milestone 3 (Reference Matching):
  - `features.parquet`, `labels.parquet`, `summary.json`: Feature statistics, hand- and rule-labeled pair distributions, and evaluation metrics (MRR@5).
  - `errors.csv`, `errors.md`: Detailed error analysis of misranked predictions.
  - `tables.json`: Schema, `train`/`valid`/`test` split counts, and sample rows for the `predictions` table.
  - `time_auto-label.txt`, `time_train.txt`, `time_predict.txt`: GNU `time` logs for the Milestone 3 pipeline stages.

## Contributing

`main` is protected: create a feature/docs branch and open a pull request. Commit messages and PR titles must follow [Conventional Commits](https://www.conventionalcommits.org) (enforced by [`.github/workflows/conventional-commits.yml`](.github/workflows/conventional-commits.yml)). Install local hooks once per clone:

```bash
pip install pre-commit
pre-commit install
```

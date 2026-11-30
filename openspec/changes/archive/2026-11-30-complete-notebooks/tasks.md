## 1. Statistics export

- [x] 1.1 `matching/m3stats.py`: write `summary.json`, `labels.parquet`, `features.parquet`, `errors.csv`, `tables.json`, Colab time files
- [x] 1.2 `stats --milestone 3` in the CLI; tests for file sizes, no label text, schema of `summary.json`
- [x] 1.3 Export into `introds-book/data/m3/`

## 2. Colab notebooks

- [x] 2.1 `src/colab_parse.ipynb`: settings, hardware, clone, token, Drive, rebuild corpus from backups, parse under GNU time, stats and tables
- [x] 2.2 `src/colab_match.ipynb`: settings, hardware, clone, token, Drive, labels, data fetch, auto-label / train / predict / figures under GNU time with resume markers, results table
- [x] 2.3 Strip outputs; check no token in either file; smoke-run the logic of both locally on a small limit
- [x] 2.4 README and `docs/guideme.md`: when and how to run each notebook

## 3. Book chapter

- [x] 3.1 `m3/matching.ipynb`: framing, labels, rules, split, cleaning, features, models, results, secondary experiments, ablation, errors, runtime, predictions, limitations, checklist, references
- [x] 3.2 `myst.yml` table of contents; `intro.md` status, headline numbers and dataset links
- [x] 3.3 Clean build with `--execute`: no notebook error, every figure rendered; visual check of the page

## 4. Sync and wrap-up

- [x] 4.1 Copy the book sources into `introds/book/`; compare both folders
- [x] 4.2 CHANGELOG and ruff, pytest, `openspec validate`

## Context

- `src/colab_crawl.ipynb` sets the pattern: settings cell, hardware, clone, secrets, Drive backup, one long
  cell that keeps the kernel busy, statistics. Colab reclaims idle runtimes and once lost a running M3 job.
- The M2 benchmark job and the M3 job exist only as scripts outside the repository. M3 on Colab: 57 min 50 s,
  peak 3.5 GiB; data fetched from the private group dataset with `HF_TOKEN`.
- Book chapters read `data/<milestone>/` (try `../data` then `data` for Binder), cells tagged `hide-input`,
  setup cell `remove-cell`; CI fails on any execution error.

## Goals / Non-Goals

**Goals:** reproducible Colab runs of M2 and M3 from the repository; a complete M3 chapter.
**Non-Goals:** rerunning the experiments for new numbers; a notebook per member for M3 (the matching is
group-wide); changing the poster.

## Decisions

**Two notebooks, not one.** `colab_parse.ipynb` (M2) and `colab_match.ipynb` (M3) have different inputs and
runtimes (about 25 and 60 min); one notebook would make a failure in one rerun the other.

**Steps as resumable shell calls.** Each step runs the CLI under `/usr/bin/time -v` inside one cell and
writes a marker file to the Drive output folder; a rerun skips steps whose marker exists. The parse notebook
clears its markers when it rebuilds the corpus: its data lives on the runtime's disk and the benchmark must be
one timed run, so only the matching notebook resumes. The CLI is the
single implementation; notebooks hold no pipeline logic.

**Data access.** Both read the private group datasets with `HF_TOKEN` from Colab Secrets (or `getpass`).
The M3 notebook needs the labels folder: from Drive (`labels/` of the team folder) or an uploaded zip.

**Statistics export: `stats --milestone 3`.** A new `m3stats.write(m3_dir, labels_dir, out)` writes
`summary.json` (counts, split, rule quality, selection, scores, ablation, runtime), `labels.parquet` (pairs
and answers per paper), `features.parquet` (the 6 plotted features of the manual pool pairs, ~10k rows),
`errors.csv`, `tables.json` (predictions schema, counts, 5 sample rows) and the Colab `time_*.txt` files.
Alternative rejected: shipping `metrics.json` and `pairs.parquet` (49 MB).

**Chapter figures are redrawn in the notebook**, not copied PNGs, so they are generated at build time like
M1 and M2. The poster keeps its own PNG figures.

**Sync of `book/`** by an rsync of the tracked book files, as done for M2.

## Risks / Trade-offs

- [Colab reclaims the runtime] → Drive markers make reruns resume; documented in the first cell.
- [CI build time grows] → the chapter reads only small files; target under one minute.
- [Two book copies drift again] → README states `introds-book` is the source and how to copy.

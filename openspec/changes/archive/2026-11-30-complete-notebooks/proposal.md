## Why

The code repository can rerun only Milestone 1 on Colab from a notebook (`src/colab_crawl.ipynb`); the
Milestone 2 benchmark and the whole Milestone 3 pipeline were run on Colab from throw-away scripts, so a
reader cannot reproduce the reported runtimes. The Jupyter Book still says Milestone 3 is "Not started"
although the matching is finished. Both must be complete before the final submission.

## What Changes

- Two Colab notebooks in `introds/src/`, written like `colab_crawl.ipynb`: one for the Milestone 2 parse
  benchmark and one for the Milestone 3 matching pipeline (labels to `predictions`, runtime and memory).
- A command that exports the small Milestone 3 statistics the book reads (`data/m3/`).
- A Milestone 3 chapter in the book (`m3/matching.ipynb`) whose tables and figures are generated at build
  time, plus an updated introduction (status, dataset links) and table of contents.
- `introds/book/` brought back in sync with `introds-book`.

## Capabilities

### New Capabilities
- `colab-notebooks`: notebooks that rerun the parse benchmark and the matching pipeline on a CPU-only Colab
  runtime and record their runtime and memory.
- `matching-report`: the Milestone 3 chapter of the report and the statistics files it is built from.

### Modified Capabilities

None.

## Impact

- `introds`: `src/colab_parse.ipynb`, `src/colab_match.ipynb`, a statistics module and CLI option, tests,
  README, CHANGELOG, `book/`.
- `introds-book`: `m3/matching.ipynb`, `data/m3/`, `intro.md`, `myst.yml`; the CI build executes one more
  notebook.
- No change to the datasets or to the published results.

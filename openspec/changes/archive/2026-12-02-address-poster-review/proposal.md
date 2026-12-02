## Why

An external review of the poster and the Milestone 3 results (`misc/Review.md`) judges the engineering sound
but the evidence for generalization thin: the poster leads with MRR@5 = 1.000 without its denominator, the
manual pool is quoted inconsistently (512 against 798 pairs), a title-only baseline already scores 0.998, only
one of 1,266 fuzzy labels was checked by hand, and the masking behind the "identifiers and titles hidden"
experiment has not been audited. The review also stresses poster layout and print readability. Most fixes are
presentation and measurement, not a new pipeline, and about a week remains.

## What Changes

- **Poster** rebuilt around the review's structure: the 1.000 headline with its denominator (265 matched
  pairs, 10 held-out papers), 798 verified pairs split into the official pool (512) and the rule-tuning pool
  (286), a pipeline strip with the Milestone 1 and 2 results, manual and automatic test shown separately,
  the model chosen on validation, three real failure cases, limitations (weak supervision bias, no-match
  entries), three feature histograms, a label-format example, links, and an A2 portrait size verified by test.
- **Evaluation** extended without retraining the design: two stronger baselines (the labeling rules used as a
  ranker; authors plus year) next to the title baseline, a table of how many test entries are scored, a tested
  masking audit for the hidden-identifier experiments, and the controls of the ablation stated.
- **Auto labels**: precision per rule on an independent audit sample (fuzzy: 150 pairs, identifier and exact
  title: 100 each), checked by two members.
- **Data validation**: a `validate` command checking the keys and consistency of the six tables.
- **Report**: the Milestone 3 chapter and the Milestone 1 wording ("processed" is not "downloaded") updated,
  and the matching benchmark labeled as covering the matching step only.
- Reproducibility: pinned dependency versions and a small-sample run of the matching pipeline.

## Capabilities

### New Capabilities
- `poster`: content, honesty and print requirements of the one-page A2 poster.
- `dataset-validation`: automatic consistency checks between the published tables.

### Modified Capabilities
- `matching-evaluation`: stronger baselines, a coverage table, audited masking.
- `auto-labeling`: per-rule precision on an independent audit sample.
- `matching-report`: the chapter reports the new evidence and its limits.

## Impact

- Code: `src/introds/matching/` (baselines, coverage, masking checks, audit tools, poster), a `validate`
  command, tests, `README.md`, `docs/`, a pinned requirements file.
- `introds-book`: `m3/matching.ipynb`, `m1/crawling.ipynb`, `intro.md`, `data/m3/`; `introds/book/` re-synced.
- People: two members audit the fuzzy labels (about one hour each).
- Colab: the matching benchmark is rerun, because the new baselines add runtime.

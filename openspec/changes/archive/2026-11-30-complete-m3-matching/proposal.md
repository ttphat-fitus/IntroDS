## Why

Milestone 3 (reference matching) is the only unfinished part of the project and about one week remains.
The manual labels are collected, but the Lab Instructors have since defined a label as a **matched**
entry-reference pair, with at least 20 pairs per manually labeled paper: today only 7 papers qualify
(m1 1, m2 0, m3 2, m4 3 after a fix, m5 1) of the 25 required, and no matching code exists yet.

## What Changes

- **BREAKING** (labeling rule): the per-paper minimum of 20 counts matched pairs, not answered entries.
  The labeling page offers every entry of a paper and `label-check` reports which papers qualify.
- Top up the manual labels instead of starting over: finish near-qualifying papers, m3 labels the 3 of
  its 10 assigned papers that can reach 20 pairs, m1/m4 add 1 new paper and m5 adds 2. Re-check the
  flagged entries of m1 and m2 and redo the swapped block of m4's paper 2607.11962.
- Automatic labels for 500 papers per range from fixed matching rules (never from the trained model).
- One group-wide train/validation/test split; a ranking model over the references of the same paper.
- MRR@5 over matched pairs, with a baseline, ablation, error analysis and a secondary experiment with
  identifiers hidden.
- The `predictions` table in the five personal datasets, the README documentation of labels and features,
  and the figures for the poster.

## Capabilities

### New Capabilities
- `manual-labeling`: what counts as a manual label, which papers form the manual pool, and how labels are checked.
- `auto-labeling`: rule-based labels for 10% of the other papers.
- `reference-matching`: the ranking of candidate references for every BibTeX entry, and its constraints.
- `matching-evaluation`: dataset split, MRR@5 and the reported experiments.
- `predictions-publication`: the `predictions` table and its publication per member.

### Modified Capabilities

None (the repository has no specs yet).

## Impact

- Code: new `src/introds/matching/` package; changes to `label.py`, `label.html`, `publish.py`, the CLI,
  tests, `README.md`, `docs/guide-me-to-label.md`, `docs/hf-structure.md`.
- Dependencies: `rapidfuzz`, `scikit-learn`, `lightgbm`.
- Data: labels stay outside git (team Drive, `data/labels/`); five Hugging Face datasets get a sixth table.
- People: every member labels about one more hour of entries before the model can be trained.

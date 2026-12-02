`[members]` marks a step that people must do by hand. The rest is code and writing.

## 1. Evaluation evidence

- [x] 1.1 `RuleRanker` and `AuthorsYear` baselines in `model.py`; report them in all three experiments; tests
- [x] 1.2 Coverage table (entries, scored, unscored per partition) in `m3stats`, chapter and poster data
- [x] 1.3 `masking.py`: gate for the hidden variants (constant title features, no arXiv pattern in any read field); tests with leaky and clean entries; export the audit counts
- [x] 1.4 State the ablation controls in the chapter (refit, same split, hyperparameters, seed)
- [x] 1.5 Justify features in the chapter: `first_author` (membership, not position), `title_gap`, `n_candidates`, `entry_damaged` (more than 12 authors, with the data that supports the threshold), `year_diff`

## 2. Audit of the automatic labels

- [x] 2.1 `audit-prepare`: seeded sample (150 fuzzy, 100 identifier, 100 exact), proposed pair shown, rule hidden, one page per auditor
- [x] 2.2 `audit-check`: precision per rule with a Wilson 95% interval, agreement of the two auditors; tests
- [x] 2.3 [members] Two members audited the sample blind with the generated pages: Phát (`ttphat`) and Quốc (`lkquoc`), as stated by the lead. Verdict files: `data/m3/audit/review-1.jsonl`, `review-2.jsonl` (copies in `data/labels/review/`). An earlier pre-review by two AI reviewers gave exactly the same verdicts and is kept only as a cross-check.
- [x] 2.4 Merge the member audit into `rules` statistics and show it in the matching chapter and on the poster with its reviewer type

## 3. Data validation and reproducibility

- [x] 3.1 `validate` command: schemas, key consistency, ranges; tests on a corrupted slice
- [x] 3.2 `publish` validates before uploading
- [x] 3.3 `requirements-lock.txt`; `--limit` for `auto-label` and `train`; README "Quick check"
- [x] 3.4 Validate the five member slices and the group tables

## 4. Poster

- [x] 4.1 Page-size and font-size assertions in `poster.py`; tests
- [x] 4.2 Rebuild the layout: title and subtitle, headline with denominator, pipeline strip with M1 and M2 results, labels (798 and 512, per member), results by subset with the chosen model, ML evidence, failure cases, limitations, label-format example, three histograms, links
- [x] 4.3 Render at A2, check text fit and legibility by eye, validate the file

## 5. Report and notebooks

- [x] 5.1 Update `m3/matching.ipynb` (baselines, coverage, masking audit, audit precision, failure cases, no-match treatment, bias statement, runtime scope)
- [x] 5.2 Reword Milestone 1 ("processed" against "downloaded") in the book chapter and `intro.md`
- [x] 5.3 Re-export the statistics; rebuild the book with execution; sync `introds/book/`

## 6. Rerun and wrap-up

- [x] 6.1 Rerun the matching benchmark on Colab; replace the runtime figures (56 min 35 s, 3.5 GiB; every score equals the laptop run)
- [x] 6.2 Regenerate `predictions` only if the pipeline output changed; republish the five datasets if so
- [x] 6.3 CHANGELOG and decisions; ruff, pytest, `openspec validate`

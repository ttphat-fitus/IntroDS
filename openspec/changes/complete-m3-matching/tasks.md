About one week remains. Day numbers are targets counted from the start of the work. `[mX]` marks a task only
that member can do.

## 1. Labeling tools (day 1)

- [x] 1.1 `label.py`: offer all entries, accept earlier labels and extra paper IDs, draw new papers with at least 25 rule-visible pairs
- [x] 1.2 `label.html`: count pairs against 20, preload earlier answers, show the chosen reference title on each entry
- [x] 1.3 `label-check`: report pairs per paper and qualifying papers; fail below 5 qualifying papers
- [x] 1.4 Update tests and `docs/guide-me-to-label.md`
- [ ] 1.5 Build the five top-up pages from the table in `design.md` and put them on the team Drive

## 2. Manual labels (days 1-3)

- [ ] 2.1 [m1] Re-check `salem2026statelessforgetfulimplicitmemory` (2610.04589); finish 2610.03366, 2610.03569, 2610.07449 and the new paper
- [ ] 2.2 [m2] Re-check `cacioppo2023qdm` (2609.02186); finish the five listed papers
- [ ] 2.3 [m3] Label 2607.22801, 2607.19038, 2607.21625; say how the earlier ten papers were picked
- [ ] 2.4 [m4] Redo entries 2-15 of 2607.11962; finish 2607.13043 and the new paper
- [ ] 2.5 [m5] Finish 2601.10266, 2601.09687 and the two new papers
- [ ] 2.6 Collect the files, run `label-check` on all five (5 qualifying papers each, title mismatches reviewed)

## 3. Cleaning and automatic labels (days 1-2)

- [ ] 3.1 Add `rapidfuzz`, `scikit-learn`, `lightgbm` to `src/requirements.txt`
- [ ] 3.2 `matching/clean.py` with tests; report damaged entries before and after
- [ ] 3.3 `matching/autolabel.py` and `auto-label`: rules, seeded choice of 500 papers per range, exclusion of hand-labeled papers
- [ ] 3.4 Tune the threshold outside the manual pool; write the precision and recall report

## 4. Split, features and model (days 3-4)

- [ ] 4.1 `matching/split.py` with tests for counts and overlap
- [ ] 4.2 `matching/features.py` with tests; positive/negative distribution figure per feature
- [ ] 4.3 `matching/model.py` and `train`: baseline, logistic regression, LambdaMART, choice on validation
- [ ] 4.4 `matching/evaluate.py`: MRR@5 over pairs with tests; ablation and error analysis
- [ ] 4.5 Hidden-identifier experiment

## 5. Predictions and publication (day 5)

- [ ] 5.1 `matching/predict.py` and `predict`: schema and row rules with tests
- [ ] 5.2 `publish`: add `predictions` and its config to the card; update `docs/hf-structure.md`
- [ ] 5.3 Full run on Colab CPU with the network used only to fetch the project data beforehand; record time and memory
- [ ] 5.4 [m5] Publish `ttphat/introds-m5` with `predictions` and verify it with `load_dataset`
- [ ] 5.5 [m1-m4] Publish `introds-<member>` following `docs/hf-structure.md` (including m2's renamed repository)

## 6. Documentation and poster (days 5-7)

- [ ] 6.1 README: label format, every feature and its reason, how to reproduce; test that all features are documented
- [ ] 6.2 `matching/figures.py`: labeling statistics, rule quality, MRR@5 table, ablation, error cases
- [ ] 6.3 One-page A2 portrait poster (`.pptx`), including the stated limitations
- [ ] 6.4 Merge to `main` through a pull request and submit the poster, dataset and repository links

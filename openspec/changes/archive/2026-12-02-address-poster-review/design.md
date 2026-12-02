## Context

See `proposal.md`. What the review asserts was checked against the repository before planning:

- **Confirmed:** 798 verified pairs, 512 in the official pool and 286 in the rule-tuning pool; 554 test
  entries of which 265 are scored; fuzzy rule 1,266 pairs with 1 manual check; 97.35% of automatic labels
  from identifier or exact-title rules; the title baseline at 0.998 on the required task.
- **Not confirmed:** the claim that the poster is A1 (593.7 x 841 mm). `poster.pptx` is 420.1 x 594.1 mm, which
  is A2 portrait. The reviewer may have seen another export; a test now pins the size so it cannot drift.
- **Measured for this change** (457 held-out pairs, validation and test, identifiers and titles hidden): the
  single feature `author_overlap` ranks the labeled reference first with MRR@5 0.968, against 0.992 for
  LambdaMART; `text_token_set` alone gives 0.113; no `authors` field of a held-out labeled entry mentions
  arXiv or holds 60% of the labeled title. So the masking looks sound on the held-out set, and the machine
  learning gain in the hard experiment over an authors-only baseline is about 0.02, not 0.9.
- The constraints of the rulings stand: MRR@5 averages over matched pairs; no external knowledge.

## Goals / Non-Goals

**Goals:** claims that match the evidence; the strongest honest reading of the results; a poster that prints
correctly at A2 and tells the story in the review's order.

**Non-Goals:** rebuilding the pipeline, changing the split, new manual pools or new rulings on MRR.
A **new independent manual hard-case test** is not built here: it needs new hand labels, which would change
the group-wide split and every member's `predictions`. It is documented as a limitation and left to a
follow-up if time remains.

## Decisions

**Baselines, not new models.** Add `RuleRanker` (the labeling rules' choice first, the rest by title
similarity) and `AuthorsYear` (author overlap, then year difference) to `model.py` and report them in every
experiment next to the title baseline. They need no training and cost seconds. The honest reading of the
results then comes from the numbers rather than from the wording.

**Coverage table.** `m3stats` counts, per test partition, the entries of the papers, the scored entries
(with a matched pair) and the rest. The poster and the chapter print "265 of 554 entries scored (47.8%),
not recall".

**Masking audit as a gate.** `features.build` runs `masking.check(frame_inputs, variant)` for the hidden
variants: title features constant, no arXiv pattern in any field of the entry the features read (title,
journal, authors, entry text), `id_match` and `has_id` zero. A failure raises, so the experiment cannot run
on leaky input. The audit counts are exported for the chapter.

**Independent audit of the automatic labels.** `audit-prepare` draws the sample (fixed seed, rule and
proposed answer hidden, every candidate shown) and writes one labeling page per auditor reusing
`label.html` in an "audit" mode where the page shows the proposed pair and asks correct, wrong or unsure;
`audit-check` computes per-rule precision with a Wilson interval and Cohen's kappa between the two
auditors, counting only pairs both marked decisively. The caller passes `--reviewer-type member|ai`; the report
records it and an `ai` audit is provisional, so a result can never claim a member audit that nobody asserted.
The audit was done by two members with the generated pages; an AI pre-review that came first agreed verdict for
verdict and is kept only as a cross-check.
Alternative rejected: auditing with the same people who labeled, one at a time (loses independence); a single
auditor (no agreement figure).

**Poster.** A2 page size asserted in code; one source of truth for numbers (`summary.json`); failure cases
read from `errors-*.csv`; the pipeline strip drawn with shapes; histograms cut to `title_jaccard`,
`author_overlap`, `year_diff`; the two ID and title ablation rows dropped from the poster (kept in the
book). Minimum sizes 20 pt body, 14 pt other. A text-fit estimate in code plus a LibreOffice render check by
eye replace trust in the layout arithmetic. Roughly: header, headline, pipeline strip, labels, results, ML
evidence, failures, limitations, footer.

**Validation command.** `validate` reads the six tables of a slice with pyarrow, using column sets, not
joins on full strings; the `predictions` checks need `references` and `bibtex` only. `publish` calls it
before upload.

**Reproducibility.** Pin the versions used on Colab in `src/requirements-lock.txt` (the lower bounds stay in
`requirements.txt`); add `--limit N` papers to `auto-label` and `train` for a small run, and a README
section "Quick check" that runs it on a sample slice in a few minutes. Labels stay on the team Drive; the
README states how to regenerate the pages and checks. Publishing the label file is a separate decision.

**Rerun on Colab.** The new baselines and the audit change `metrics.json` and the runtime, so the benchmark
is rerun at the end and the 57 minute figure is replaced by the new measurement, still labeled as the
matching step on prepared data.

**Milestone 1 wording.** "100% success" becomes "every version processed: 30,054 with TeX, 1,655 without,
47 missing", in the book and on the poster.

## Risks / Trade-offs

- [The authors-only baseline is close to the model] → say so: report it, and state on the poster that the
  gain of learning is about 0.02 over authors alone and about 0.9 over the title baseline when titles are hidden.
- [Auditors disagree or the fuzzy precision is lower than 1.0] → report it as measured; if fuzzy precision
  is clearly lower, state it as a limitation of the automatic pool and, if time allows, restrict fuzzy pairs
  with a stricter margin and rerun (the rules are deterministic).
- [Too much for one page] → the poster drops what the review calls redundant (two ablation rows, three
  histograms, the labels bar chart) before shrinking text below the minimums.
- [Members are slow to audit] → the audit is a gate only for the final fuzzy-precision number; everything
  else proceeds, and the chapter and poster print "audit pending" rather than a guess.
- [Colab rerun fails again] → the per-step markers resume; fall back to the laptop timings, labeled as such.

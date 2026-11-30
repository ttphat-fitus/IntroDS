## Context

See `proposal.md`. Constraints that shape the approach:

- Inputs are the group tables under `<src>/data/<table>/*.parquet` (1,001,921 entries, 414,282 references).
- Existing labels: 1,342 answers on 50 papers, 584 of them pairs. They agree with identifiers written in the
  entries in 182/186 cases and with exact titles in 550/559; most disagreements are one block in 2607.11962.
- A title-overlap baseline already ranks the labeled reference first for most manual pairs.
- Rulings of the Lab Instructors: labels are matched pairs only (20 per manual paper counts pairs); |Q| counts
  pairs; the split is group-wide; manual papers never go through the automatic matcher; automatic labels
  come from rules fixed in advance; auto ratio is 500 papers per member; missing candidates are null; own
  corpus is not external knowledge; extra experiments are welcome as secondary results.

## Goals / Non-Goals

**Goals:**
- A reproducible pipeline from labels to `predictions` and figures in about one week.
- Results that can be explained feature by feature on a poster.

**Non-Goals:**
- Pretrained embeddings or LLMs.
- A Milestone 3 chapter in the Jupyter Book (the statement asks for poster, dataset and code).
- Matching against references of other papers.

## Decisions

**Package `introds/matching/`** with `clean`, `autolabel`, `split`, `features`, `model`, `evaluate`,
`predict`, `figures`. The flat module layout would add eight files to an already long package.
Commands: `auto-label`, `train`, `predict`, `figures`; `publish` gains `predictions`. Work files go to
`data/m3/` (`auto-labels.jsonl`, `rules.json`, `split.json`, `model.txt`, `metrics.json`, `figures/`).

**Top-up labeling.** `label-prepare` takes the member's earlier file and a list of extra paper IDs, offers all
entries and preloads answers. Assigned papers:

| Member | Already qualifying | Finish labeling | New |
|---|---|---|---|
| m1 | 2610.04424 | 2610.03366, 2610.03569, 2610.07449 | 1 |
| m2 | - | 2609.02186, 2609.01136, 2608.29374, 2609.02820, 2609.00061 | - |
| m3 | 2607.20732, 2607.23514 | 2607.22801, 2607.19038, 2607.21625 (from the assigned ten) | - |
| m4 | 2607.10244, 2607.10480, 2607.11962 (after the fix) | 2607.13043 | 1 |
| m5 | 2601.09528 | 2601.10266, 2601.09687 | 2 |

New papers are drawn with a seed among papers with at least 25 pairs visible to simple rules (about 1,000
per range). A paper that ends below 20 pairs is replaced by another draw. Alternative rejected: relabeling
five fresh papers each (about three times the work).

**Automatic rules, in order:** (1) a candidate's arXiv ID written in the entry; (2) equal normalized title
with an author overlap or a year within one; (3) fuzzy title similarity above a threshold with an author
overlap. The threshold is tuned on the hand-labeled papers that stay outside the manual pool (about 30), so
the manual pool gives an unbiased precision estimate. Rules (2) and (3) refuse ambiguous cases (two
candidates tie).

**Split draw.** Seeded per member: among its qualifying manual papers, one test and one validation; among
its automatic papers with at least 5 pairs, one test and one validation.

**Ranking.** One row per (entry, reference): identifier match; title Jaccard, character n-gram TF-IDF cosine,
edit ratio, containment; family-name overlap, first author, author count difference; year difference; raw
entry text against reference title and authors; optionally the similarity of citing sentences from
`elements`. Compare the title baseline, logistic regression and LightGBM LambdaMART; choose on validation.
No blocking: about 1.4 million pairs for the split papers fit in Colab memory. TF-IDF is fitted on training
text only.

**Hidden identifiers experiment.** The same pipeline with URL, DOI and arXiv IDs removed from entries before
feature computation, for training and evaluation; reported beside the required result.

**Predictions** are built once from the group tables, then sliced by `publish`, so all members agree.

## Risks / Trade-offs

- [Members label late] → the pipeline is developed on the labels already available; training is rerun when
  the new files arrive. Day 3 is the cut-off.
- [A paper cannot reach 20 pairs] → draw a replacement; keep one spare draw per member.
- [Scores near 1.0 leave little to analyze] → report manual test separately, run the hidden-identifier
  experiment and analyze errors.
- [Automatic labels resemble the features] → manual test is the number discussed on the poster.
- [Rule-selected new papers are easier than average] → state it on the poster.
- [Labelers saw candidates sorted by title overlap] → pairs without shared title words are likely
  under-represented; state it.
- [m4's wrong block came from the page advancing automatically] (unverified) → show the chosen title on each
  entry and keep the checks that flag title mismatches.

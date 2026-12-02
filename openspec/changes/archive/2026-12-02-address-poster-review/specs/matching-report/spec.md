## MODIFIED Requirements

### Requirement: Milestone 3 chapter
The book SHALL include a Milestone 3 chapter covering task framing, manual and automatic labels with the
precision of each rule on the audit sample, the split, cleaning, features with their justification and
distributions, models, MRR@5 results with the baselines and the coverage of the test set, secondary
experiments and their masking audit, ablation with its controls, error analysis with real cases, runtime and
memory on Colab CPU labeled as the matching step, the `predictions` table, the treatment of entries without a
matching reference, limitations including the weak supervision bias of the labels, and a requirements
checklist.

#### Scenario: Built book
- **WHEN** the book is built with `--execute`
- **THEN** the chapter renders every table and figure and the build reports no notebook error

#### Scenario: Numbers match
- **WHEN** a number appears in the chapter
- **THEN** it is computed from the exported statistics, not typed by hand

#### Scenario: Entries without a match
- **WHEN** the chapter describes the data
- **THEN** it distinguishes matched, checked-with-no-match and unlabeled entries and states how each is used in training and in scoring

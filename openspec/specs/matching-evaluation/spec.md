# matching-evaluation Specification

## Purpose

Defines the train, validation and test split, the MRR@5 measurement and the experiments reported for
Milestone 3.

## Requirements

### Requirement: Group-wide split
There SHALL be one split for the whole group. The test set holds 5 manual and 5 automatic papers, one of
each per member; the validation set holds the same; every other manual and automatic paper is training.
The split MUST be drawn with a recorded seed before any model is evaluated.

#### Scenario: Counts
- **WHEN** the split is built
- **THEN** test and validation each hold 10 papers, 2 from each member, one manual and one automatic

#### Scenario: No overlap
- **WHEN** the split is built
- **THEN** no paper is in two sets

### Requirement: MRR@5 over matched pairs
MRR@5 SHALL average, over the labeled pairs of the test set, the reciprocal rank of the labeled reference
among the five candidates, scoring 0 when it is absent. Entries without a label MUST NOT enter the average.

#### Scenario: Unmatched entry
- **WHEN** a test paper has an entry without a label
- **THEN** the entry changes neither the sum nor the count

#### Scenario: Reference outside the top five
- **WHEN** the labeled reference is not among the five candidates
- **THEN** the pair contributes 0 and counts in the denominator

### Requirement: Reported results
The report SHALL give MRR@5 for the whole test set and separately for its manual and its automatic papers,
for the model and for three baselines: title similarity, the labeling rules used as a ranker (a candidate
paired by a rule first, the others by title similarity), and authors with year. It SHALL include an ablation
by feature group, stating that each group is removed and the chosen model refitted on the same split with the
same hyperparameters and seed, and an analysis of the pairs not ranked first.

#### Scenario: Result table
- **WHEN** evaluation finishes
- **THEN** every combination of method and test subset has a value and a pair count

#### Scenario: Baselines
- **WHEN** the required task is evaluated
- **THEN** the title, rule-based and authors-with-year baselines have values next to the models

### Requirement: Secondary experiment with hidden identifiers
The system SHALL also report MRR@5 with the URL, DOI and arXiv identifiers of entries hidden, and with
identifiers and titles hidden. These results MUST be labeled as secondary and MUST NOT replace the required
metric or change `predictions`. Before each hidden experiment the masking SHALL be verified: every feature
derived from a hidden field is constant, and no hidden identifier or title text remains in any field the
features read.

#### Scenario: Both numbers
- **WHEN** results are written
- **THEN** the required metric comes first and the hidden-identifier results are marked secondary

#### Scenario: Masking check
- **WHEN** the entries of a hidden experiment are prepared
- **THEN** a check confirms the title features are constant and no arXiv identifier is present in any field, and fails the run otherwise

### Requirement: Generated figures
Figures and tables for the poster SHALL be produced by code from the result files.

#### Scenario: Rebuilding figures
- **WHEN** the figure step is run again
- **THEN** the same figures are regenerated without manual editing

### Requirement: Coverage of the test set
The report SHALL state, for the test set, how many BibTeX entries exist, how many carry a matched pair and
are therefore scored, and how many are not scored, and SHALL state that the share of scored entries is not
the recall of the model.

#### Scenario: Coverage table
- **WHEN** results are written
- **THEN** they list the entries of the test papers, the scored entries, the unscored entries and the share scored

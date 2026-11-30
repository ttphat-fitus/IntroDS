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
for the model and for a title-similarity baseline, with an ablation by feature group and an analysis of the
pairs not ranked first.

#### Scenario: Result table
- **WHEN** evaluation finishes
- **THEN** every combination of method and test subset has a value and a pair count

### Requirement: Secondary experiment with hidden identifiers
The system SHALL also report MRR@5 with the URL, DOI and arXiv identifiers of entries hidden. This result
MUST be labeled as secondary and MUST NOT replace the required metric or change `predictions`.

#### Scenario: Both numbers
- **WHEN** results are written
- **THEN** the required metric comes first and the hidden-identifier result is marked secondary

### Requirement: Generated figures
Figures and tables for the poster SHALL be produced by code from the result files.

#### Scenario: Rebuilding figures
- **WHEN** the figure step is run again
- **THEN** the same figures are regenerated without manual editing

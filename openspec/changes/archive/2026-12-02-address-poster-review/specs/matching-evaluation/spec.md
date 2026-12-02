## ADDED Requirements

### Requirement: Coverage of the test set
The report SHALL state, for the test set, how many BibTeX entries exist, how many carry a matched pair and
are therefore scored, and how many are not scored, and SHALL state that the share of scored entries is not
the recall of the model.

#### Scenario: Coverage table
- **WHEN** results are written
- **THEN** they list the entries of the test papers, the scored entries, the unscored entries and the share scored

## MODIFIED Requirements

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

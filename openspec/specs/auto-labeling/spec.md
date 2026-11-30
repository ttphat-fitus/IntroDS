# auto-labeling Specification

## Purpose

Defines the automatically labeled pool: pairs produced by matching rules fixed in advance, used for
training, validation and testing next to the manual labels.

## Requirements

### Requirement: Labels from predefined rules
Automatic labels SHALL come from deterministic matching rules defined before any model is trained. The
trained matching model MUST NOT produce or change any label.

#### Scenario: Reproducible labels
- **WHEN** the automatic labeling is run twice on the same data with the same seed
- **THEN** it selects the same papers and produces the same pairs

### Requirement: Coverage of ten percent of papers
The automatic pool SHALL hold 500 papers from each member's range, each with at least one automatic pair.
Every BibTeX entry of a selected paper MUST be examined, and each entry receives at most one reference of
that paper.

#### Scenario: Pool size
- **WHEN** automatic labeling finishes for the five ranges
- **THEN** the pool holds 2,500 papers, 500 per range

### Requirement: Separation from manual work
A paper that a human labeled, whether or not it qualifies for the manual pool, MUST NOT enter the
automatic pool.

#### Scenario: Manually labeled paper
- **WHEN** a paper appears in any manual labels file
- **THEN** it is excluded from the automatic selection

### Requirement: Reported rule quality
The system SHALL report precision and recall of the rules against the manual pool. Rule thresholds MUST be
tuned only on manually labeled papers that are outside the manual pool.

#### Scenario: Quality report
- **WHEN** automatic labeling finishes
- **THEN** a report states precision, recall and the number of pairs produced by each rule

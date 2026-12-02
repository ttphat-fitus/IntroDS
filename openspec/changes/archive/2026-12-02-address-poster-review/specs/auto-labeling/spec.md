## ADDED Requirements

### Requirement: Independent audit of the automatic labels
The system SHALL draw a random audit sample of automatic pairs per rule (150 fuzzy-title pairs, 100 identifier
pairs, 100 exact-title pairs) with a fixed seed, in a form that hides the rule and the proposed answer, and
SHALL compute from the verdicts of two independent reviewers the precision of each rule with a confidence
interval and the agreement of the two reviewers. The reviewer type (`member` or `ai`) SHALL be stated by the
person running the check, recorded in the report and shown wherever the result is quoted. An audit by AI
reviewers MUST be reported as provisional and MUST NOT be presented as a member audit.

#### Scenario: Sample drawing
- **WHEN** the audit sample is drawn twice with the same seed
- **THEN** the same pairs are selected

#### Scenario: Precision per rule
- **WHEN** the verdicts of both reviewers are collected
- **THEN** the report gives, for each rule, the audited pairs, the correct pairs, the precision and its 95% interval

#### Scenario: Reviewer type
- **WHEN** the check runs without a reviewer type
- **THEN** it fails, and with type `ai` the report is marked provisional

## MODIFIED Requirements

### Requirement: Reported rule quality
The system SHALL report precision and recall of the rules against the manual pool, together with the number of
manual pairs that back each rule, and SHALL state that the manual pool alone does not establish the precision
of a rule with few manual pairs. Rule thresholds MUST be tuned only on manually labeled papers that are
outside the manual pool.

#### Scenario: Quality report
- **WHEN** automatic labeling finishes
- **THEN** a report states precision, recall, the number of pairs produced by each rule and the manual pairs checking each rule

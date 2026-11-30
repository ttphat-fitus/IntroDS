# reference-matching Specification

## Purpose

Defines how the system ranks, for every BibTeX entry, the crawled references of the same paper, and the
constraints that ranking works under.

## Requirements

### Requirement: Candidates from the same paper
The candidates of a BibTeX entry SHALL be the references of the same paper in the `references` table, and
nothing else.

#### Scenario: Pairs never cross papers
- **WHEN** candidates are ranked for an entry
- **THEN** every ranked ID is a reference of that entry's paper

### Requirement: Top five ranking
For every BibTeX entry of every training, validation and test paper the system SHALL output up to five
distinct candidates ordered from best to worst.

#### Scenario: Fewer than five references
- **WHEN** a paper has three references
- **THEN** each of its entries gets three ranked candidates and two empty positions

#### Scenario: Paper without references
- **WHEN** a paper has no references
- **THEN** its entries get no candidates and the run does not fail

### Requirement: No external knowledge
The pipeline MUST use only the project's own corpus and labels. At run time it MUST NOT call an external
service or download a corpus or pretrained model.

#### Scenario: Offline run
- **WHEN** the corpus and labels are on the machine and the network is off
- **THEN** automatic labeling, training and prediction all complete

### Requirement: Training data only from the training set
Model parameters and text statistics learned from labels SHALL use only training papers. Test labels MUST
NOT influence features, parameters or model selection.

#### Scenario: Model selection
- **WHEN** several model settings are compared
- **THEN** the comparison uses validation papers

### Requirement: Runs on a CPU Colab instance
The whole matching pipeline SHALL run on a CPU-only Colab instance and record its wall time and peak memory.

#### Scenario: Measured run
- **WHEN** the pipeline finishes
- **THEN** wall time and peak memory are saved with the results

### Requirement: Documented features
The repository README SHALL document the label format and, for every feature, what it measures and why.

#### Scenario: Feature without documentation
- **WHEN** the model uses a feature that the documentation does not describe
- **THEN** the automated tests fail

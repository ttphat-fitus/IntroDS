# matching-report Specification

## Purpose

Defines the Milestone 3 chapter of the Jupyter Book and the small statistics files it is generated from, so
the report presents the matching pipeline with figures and tables produced at build time.

## Requirements

### Requirement: Statistics export
The pipeline SHALL export, from its work folder, the small files the chapter needs: labeling counts per
member, rule quality, the split, model selection and test results, ablation, error cases, runtime and the
`predictions` schema with sample rows. The export MUST NOT contain label files, BibTeX text beyond a few
example rows, or tokens.

#### Scenario: Size
- **WHEN** the statistics are exported
- **THEN** the folder holds no file over 1 MB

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

### Requirement: Up-to-date introduction
The book introduction SHALL show Milestone 3 as done with its headline results and link the per-member
datasets.

#### Scenario: Status table
- **WHEN** the introduction is rendered
- **THEN** Milestone 3 links to its chapter and states the test MRR@5

### Requirement: One copy of the book sources
`introds/book/` SHALL equal the sources of `introds-book` except the deployment files.

#### Scenario: Comparison
- **WHEN** the two folders are compared
- **THEN** only the files reserved to `introds-book` (workflows, ignore and hook configuration) differ

# predictions-publication Specification

## Purpose

Defines the `predictions` table of the final dataset and how each member publishes the part that belongs to
their own ID range.

## Requirements

### Requirement: Predictions table schema
`predictions` SHALL have the columns `arxiv_id` (non-null), `partition` (non-null, dictionary: `train`,
`valid` or `test`), `citation_key` (non-null), `groundtruth_arxiv_id` (nullable) and `cand_1` to `cand_5`
(nullable strings, best first), stored as flat Parquet shards.

#### Scenario: Missing candidates
- **WHEN** an entry has fewer than five candidates
- **THEN** the remaining `cand_*` values are null

### Requirement: Rows of the split papers
The table SHALL hold exactly one row per BibTeX entry of every training, validation and test paper, and no
row for other papers. `groundtruth_arxiv_id` is the labeled reference, or null when the entry has no label.

#### Scenario: Paper outside the split
- **WHEN** a paper is in neither pool
- **THEN** `predictions` has no row for it

#### Scenario: Unlabeled entry of a split paper
- **WHEN** an entry of a split paper has no label
- **THEN** it has a row with a null ground truth and its ranked candidates

### Requirement: One slice per member
Each member's public dataset SHALL contain the prediction rows of the papers in that member's ID range,
declared as a `predictions` config in the dataset card, next to the five earlier tables.

#### Scenario: Loading
- **WHEN** a user loads the `predictions` config of a member's dataset in streaming mode
- **THEN** rows are returned and every `arxiv_id` is in that member's range

#### Scenario: Slices add up
- **WHEN** the five slices are concatenated
- **THEN** they equal the group's `predictions` table

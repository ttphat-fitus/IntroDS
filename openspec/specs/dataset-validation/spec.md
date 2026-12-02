# dataset-validation Specification

## Purpose

Lets the group, and anyone who downloads a member's dataset, check automatically that the published tables
follow the specified schemas and agree with each other.

## Requirements

### Requirement: Table schema check
A validation command SHALL compare each table of a dataset slice with the specified columns, types and
nullability, and report every difference.

#### Scenario: Missing column
- **WHEN** a table lacks a specified column
- **THEN** the command fails and names the table and the column

### Requirement: Key consistency check
The command SHALL verify that every `arxiv_id` of every table belongs to a paper of `papers`, that every
`hierarchy` element and parent exist in `elements`, that `(arxiv_id, citation_key)` is unique in `bibtex`
and in `predictions`, and that every candidate and ground truth of `predictions` is a `ref_arxiv_id` of the
same paper in `references`.

#### Scenario: Foreign candidate
- **WHEN** a `predictions` candidate is not a reference of its paper
- **THEN** the command fails and counts the offending rows

### Requirement: Range check
The command SHALL verify that every `arxiv_id` of a member's slice lies in that member's ID range, and
report row counts per table.

#### Scenario: Out-of-range row
- **WHEN** a slice holds a paper of another member's range
- **THEN** the command fails and names the paper

### Requirement: Run before publishing
`publish` SHALL run the validation on the slice it writes and refuse to upload when it fails.

#### Scenario: Failing slice
- **WHEN** the slice fails validation
- **THEN** nothing is uploaded

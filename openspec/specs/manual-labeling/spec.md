# manual-labeling Specification

## Purpose

Defines the hand-made ground truth of Milestone 3: which entry-reference pairs count as labels, which
papers form the manual pool, and how a member's labels are validated.

## Requirements

### Requirement: A label is a matched pair
A label SHALL be a pair of a BibTeX entry and one reference of the same paper. An entry for which the
labeler found no reference MUST NOT count as a label.

#### Scenario: Entry without a reference
- **WHEN** a labeler marks an entry as having no matching reference
- **THEN** the entry is not counted among the paper's labels

#### Scenario: Reference of another paper
- **WHEN** a labels file pairs an entry with an ID that is not a reference of the same paper
- **THEN** the check rejects the file and names the line

### Requirement: Manual pool membership
A paper SHALL belong to the manual pool only if a human labeled at least 20 pairs in it. Every member
MUST contribute at least 5 such papers from their own ID range.

#### Scenario: Paper below the floor
- **WHEN** a paper has 19 manual pairs
- **THEN** it is reported as not qualifying and is not part of the manual pool

#### Scenario: Member below the floor
- **WHEN** a member's file holds fewer than 5 qualifying papers
- **THEN** the check fails and lists the pair count of every paper

### Requirement: Labeling every entry of a paper
The labeling page SHALL offer every BibTeX entry of each assigned paper, show the number of pairs found
against the floor of 20, and show the title of the chosen reference on each labeled entry. Labels made
earlier by the same member MUST be preloaded so that none is entered twice.

#### Scenario: Continuing earlier work
- **WHEN** the page is built with a member's earlier labels file
- **THEN** those answers appear as already chosen and are part of the next download

### Requirement: Human decisions only
Manual labels SHALL be decided by a person. Output of the automatic rules or of a model MUST NOT be
written into a manual labels file.

#### Scenario: Choosing extra papers
- **WHEN** rules are used to find papers likely to hold 20 pairs
- **THEN** the page shows no suggested answer and every pair is chosen by the labeler

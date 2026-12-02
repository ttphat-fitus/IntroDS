# poster Specification

## Purpose

Defines what the one-page group poster must show and how it is checked, so that its headline numbers carry
their denominators, its claims stay within what was measured, and it prints at the size the course requires.

## Requirements

### Requirement: A2 portrait page
The poster file SHALL contain exactly one slide whose page size is A2 portrait, 420 mm by 594 mm.

#### Scenario: Page size check
- **WHEN** the poster is generated
- **THEN** its width is 420 mm and its height 594 mm within 1 mm, and generation fails otherwise

### Requirement: Headline results with their denominator
Every headline result SHALL state what it was measured on. The MRR@5 headline MUST name the number of matched
test pairs and held-out papers, and MUST NOT be shown beside corpus-size figures without that context.

#### Scenario: Headline text
- **WHEN** the poster states the required-task MRR@5
- **THEN** the same text gives the 265 matched pairs and the 10 held-out papers

### Requirement: Label counts distinguish the pools
The poster SHALL give the manual labels as the verified pairs of all hand-labeled papers and the part that
forms the official manual pool, and MUST show that every member contributed 5 papers with 20 or more pairs.

#### Scenario: Two numbers
- **WHEN** the poster quotes manual labels
- **THEN** it states 798 verified pairs, of which 512 are in the official pool, and a per-member view of the 5 qualifying papers

### Requirement: Results by test subset and the chosen model
The poster SHALL show test MRR@5 for the manual and the automatic test papers separately, for the baselines
and the models, and SHALL name the model chosen on the validation papers for each experiment.

#### Scenario: Result table
- **WHEN** the poster shows results
- **THEN** each experiment has a manual and an automatic value per method and one marked chosen model

### Requirement: Evidence for the machine learning claim
The poster SHALL say that the title baseline already solves the required task and SHALL support any statement
that learning adds value with the experiments where it differs from the baselines, never with the required
task alone.

#### Scenario: Required task claim
- **WHEN** the poster compares models on the required task
- **THEN** it states that the title baseline scores within 0.002 of the models and draws no superiority conclusion from it

### Requirement: Failure cases and limitations
The poster SHALL show at least two real ranking failures with the ground truth, the top prediction and the
rank, and SHALL state the limitations: weak supervision bias of the labels, the small number of held-out
papers, and that entries without a matching reference are not scored.

#### Scenario: Failure table
- **WHEN** the poster is generated
- **THEN** its failure cases come from the error file of the experiment, not from typed text

### Requirement: Pipeline and earlier milestones
The poster SHALL include a strip of the pipeline from crawl to evaluation with the main result of each
milestone, labeling the 57 minute figure as the matching step on prepared data.

#### Scenario: Runtime scope
- **WHEN** a runtime appears on the poster
- **THEN** it names the step it measures

### Requirement: Readability at print size
Body text SHALL be at least 20 pt and any other text at least 14 pt at the A2 page size. The poster MUST
carry links to the code, the report and the datasets.

#### Scenario: Font check
- **WHEN** the poster is generated
- **THEN** no text run is smaller than 14 pt and no body paragraph smaller than 20 pt

# colab-notebooks Specification

## Purpose

Lets anyone rerun the Milestone 2 parse benchmark and the Milestone 3 matching pipeline on a CPU-only Colab
runtime from a notebook, and get the runtime and memory figures the report quotes.

## Requirements

### Requirement: Parse benchmark notebook
A notebook SHALL rebuild the merged corpus from the group's backups, run the parser over every version
under GNU time, and write the Milestone 2 statistics and tables.

#### Scenario: Fresh runtime
- **WHEN** the notebook is run top to bottom on a new CPU-only Colab runtime with a Hugging Face token in Colab Secrets
- **THEN** it ends with the parse statistics, the GNU time file and the three Milestone 2 tables in its output folder

### Requirement: Matching notebook
A notebook SHALL take the manual labels and the group tables, run automatic labeling, training with all
experiments and prediction, and report MRR@5 and the runtime and peak memory of each step.

#### Scenario: Full run
- **WHEN** the notebook is run top to bottom with the labels folder available
- **THEN** it shows the MRR@5 table and writes `metrics.json`, the `predictions` table, the figures and one GNU time file per step

#### Scenario: Network use
- **WHEN** the data has been fetched in the first cells
- **THEN** no later cell needs the network

### Requirement: Runs survive losing the runtime
The matching notebook SHALL keep its results in Google Drive when Drive is mounted, step by step, so a step
that finished is not run again after the runtime is lost. The parse notebook SHALL keep its outputs in Drive
and SHALL state that its benchmark restarts from the beginning, because the corpus lives on the runtime's disk
and the benchmark is timed as one run.

#### Scenario: Restart after a lost runtime
- **WHEN** the runtime is lost after automatic labeling and the matching notebook is run again
- **THEN** automatic labeling is skipped and the run continues with training

#### Scenario: Parse benchmark after a lost runtime
- **WHEN** the parse notebook is run again after a lost runtime
- **THEN** it rebuilds the corpus and runs the whole benchmark again

### Requirement: No secrets in notebooks
Tokens SHALL be read from Colab Secrets or typed at run time. A committed notebook MUST NOT contain a
token or saved cell outputs.

#### Scenario: Committed file
- **WHEN** a notebook is committed
- **THEN** it has no outputs and no token value

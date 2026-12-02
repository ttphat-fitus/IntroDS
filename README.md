# introDS

Report (Jupyter Book): <https://ttphat-fitus.github.io/IntroDS-Book/>, sources in [`book/`](book/)

## Environment

- Python 3.12+ (benchmarked on Google Colab, CPU only)
- Install dependencies:

```bash
pip install -r src/requirements.txt
cp .env.example .env   # fill in S2_API_KEY, HF_TOKEN
```

On Colab, use Secrets (key icon) instead of `.env`, named `S2_API_KEY` and `HF_TOKEN`.

## Contributing

Create a branch and open a pull request; it is squash-merged into `main`.
Commit messages and PR titles must follow [Conventional Commits](https://www.conventionalcommits.org):

```
feat(crawl): download sources via export.arxiv.org
fix(s2): back off on HTTP 429
docs: add M1 statistics to changelog
```

Allowed types: `feat fix docs style refactor perf test build ci chore revert`. Install the local hooks once per clone:

```bash
pip install pre-commit   # or: uv tool install pre-commit
pre-commit install
```

## Usage

Run from `src/`. Data goes to `data/` at the repository root, or to `$INTRODS_DATA_DIR`.

```bash
cd src
python -m introds spans --member m5                  # show the assigned ID spans
python -m introds crawl --member m5 \
    --backup-dir /content/drive/MyDrive/introds-backup/m5   # discover + sources + references
python -m introds stats --member m5 --out ../../introds-book/data/m1
python -m introds export                             # Parquet tables + metadata.json per paper
```

`crawl` runs entry discovery (arXiv API), then downloads sources (export.arxiv.org) and references
(Semantic Scholar) concurrently. The stages are also available alone: `discover`, `fetch-src`,
`fetch-refs`. Useful flags: `--keep-bbl` (also keep `.bbl` files), `--retry-not-found`
(re-query papers Semantic Scholar did not know yet), `--limit N` (first N IDs per span, for tests).

Every command is resumable: if interrupted, rerun the same command. With `--backup-dir`, an
incremental backup is written every 20 minutes; `python -m introds restore <dir>` rebuilds the
data directory from it. `python -m introds merge a.sqlite b.sqlite` merges members' databases.

On Google Colab, use [`src/colab_crawl.ipynb`](src/colab_crawl.ipynb): it mounts Drive, restores
the latest backup, runs the crawl inside the notebook, and writes statistics at the end.
Step-by-step instructions for team members: [`docs/guideme.md`](docs/guideme.md).

### Milestone 2: parsing and standardization

```bash
python -m introds fetch-bbl --backup-dir ../data/bbl-backup   # add .bbl where a version has no .bib
python -m introds parse                                       # all papers, one worker per CPU
python -m introds stats --milestone 2 --out ../../introds-book/data/m2
python -m introds export --tables m2                          # elements / hierarchy / bibtex Parquet
```

`parse` finds each version's root file, follows `\input` / `\include`, normalizes math, removes
formatting, builds the hierarchy (headings, lists, sentences, formulas, figures), converts the
bibliography (`.bib`, `\bibitem`, `.bbl`) to BibTeX, then deduplicates references and elements across
versions. Results are stored per paper in `data/parsed/<paper>.json.gz`; the run is resumable
(`--force` re-parses, `--limit N` for tests). Tests: `python -m pytest tests`.

Parsing reads the merged corpus. Rebuild it first when each member crawled separately: `restore` each
member's backup, then `python -m introds merge <member>.sqlite ...`. Benchmark on a Colab CPU runtime
under GNU time: `/usr/bin/time -v -o time_parse.txt python -m introds parse`, or open
[`src/colab_parse.ipynb`](src/colab_parse.ipynb) on Colab: it rebuilds the merged corpus from the group's
backups on Hugging Face, runs the benchmark and writes the tables and the report statistics.

### Dataset

Each member publishes the tables of their own ID range as a dataset on their Hugging Face account.
`--src` is a folder with `data/<table>/*.parquet` (the group dataset); the dataset is created private
unless `--public` is given. `HF_TOKEN` is read from `.env` or Colab Secrets.

```bash
python -m introds publish --member m5 --src ../data/all/hf-full --out ../data/publish/m5 \
    --repo <user>/introds-m5 --public
```

### Milestone 3: reference matching

For every BibTeX entry of a paper, rank the crawled references of **the same paper** (those with an
arXiv ID) and keep the five best; the quality measure is MRR@5 on the test papers.

```bash
python -m introds auto-label --src ../data/all/hf-full --labels ../data/labels/completed  # rules + split
python -m introds train      --src ../data/all/hf-full --labels ../data/labels/completed  # features, models
python -m introds predict    --src ../data/all/hf-full --labels ../data/labels/completed  # predictions table
python -m introds figures    --labels ../data/labels/completed                            # poster figures
python -m introds poster     --labels ../data/labels/completed                            # A2 poster (.pptx)
python -m introds publish --member m5 --src ../data/all/hf-full --out ../data/publish/m5 \
    --repo <user>/introds-m5 --public                                                      # adds predictions
```

**Quick check** (about two minutes, any laptop, writes to a scratch folder and leaves `data/` alone):

```bash
python -m introds auto-label --src ../data/all/hf-full --labels ../data/labels/completed --out /tmp/m3-check --limit 20
python -m introds train      --src ../data/all/hf-full --labels ../data/labels/completed --out /tmp/m3-check --limit 20
python -m introds validate   --src ../data/all/hf-full                                   # schemas, keys, ID ranges
```

`--limit` keeps that many papers per member (`auto-label`) or per partition (`train`). `publish` runs the
same validation on the slice before it uploads. `src/requirements-lock.txt` lists the exact versions of the
reported results (`pip install -r src/requirements-lock.txt`).

Work files go to `data/m3/`: `auto-labels.jsonl`, `rules.json`, `split.json`, `pairs.parquet` (features),
`model.pkl`, `metrics.json`, `errors-<experiment>.csv`, `results.md`, `figures/`, `poster.pptx`. Everything runs offline on
the project's own data (no pretrained model, no external service) on a CPU-only Colab runtime.
On Colab, [`src/colab_match.ipynb`](src/colab_match.ipynb) runs every step above under GNU time, saving
results to Drive step by step so a lost runtime resumes where it stopped (reference run with the baselines and the
masking gate: 56 min 35 s, 3.5 GiB RAM). `python -m introds stats --milestone 3 --labels ... --src ...` writes the small files the
report reads (`introds-book/data/m3/`).

#### Labels

A **label** is a matched pair: a BibTeX entry and the reference of the same paper it describes. Labels are
JSON lines, one per entry that was examined:

```json
{"arxiv_id": "2601.09528", "citation_key": "he2016deep", "groundtruth_arxiv_id": "1512.03385",
 "method": "manual", "labeler": "m5"}
```

`groundtruth_arxiv_id` is `null` when the labeler found no reference: such entries are kept as a record
but are **not labels** and are never scored. Files live outside git (team Drive, `data/labels/`).

- **Manual pool**: papers with 20 or more pairs chosen by a person, 5 per member (25 papers). Built with
  `label-prepare` / `label-check` ([guide](docs/guide-me-to-label.md)).
- **Automatic pool**: 500 papers per member drawn with a fixed seed among the papers nobody labeled by
  hand. Every entry is examined by rules fixed before any model was trained, in this order: the entry
  writes the arXiv ID of exactly one candidate (`identifier`); exactly one candidate has the same
  normalized title and an author or the year (+-1) agrees (`exact_title`); the best fuzzy title score is
  above a threshold, 5 points ahead of the second, and an author agrees (`fuzzy_title`). Ambiguous entries
  stay unlabeled. The threshold is tuned on the hand-labeled papers outside the manual pool; precision and
  recall are measured on the manual pool (`rules.json`).
- **Split** (`split.json`): one for the whole group. Test and validation each take, per member, one manual
  and one automatic paper (an automatic one needs 5+ pairs); all other pool papers train.

#### Auditing automatic labels

The lead draws one fixed sample, creates a separate blinded page for each of two members, and keeps the
audit key private until both verdict files are returned. The pages show the proposed reference and all
candidates but omit the rule. Each member downloads a JSONL file after reviewing all 350 entries.

```bash
python -m introds audit-prepare --src ../data/all/hf-full --auto-labels ../data/m3/auto-labels.jsonl \
    --out ../data/m3/audit --auditors m4 m5 --seed 15
python -m introds audit-check ../data/m3/audit/audit-key.json \
    ../data/m3/audit/audit-labels-m4.jsonl ../data/m3/audit/audit-labels-m5.jsonl \
    --reviewer-type member --out ../data/m3/audit/results.json --rules ../data/m3/rules.json
```

`--reviewer-type` says who gave the verdicts and is stated by whoever runs the check; an audit by AI
reviewers (`ai`) is reported as provisional and must never be presented as a member audit.

Precision includes only pairs both auditors judged decisively. A pair counts as correct when both say
correct; decisive disagreements count against precision, and an `unsure` verdict excludes the pair from
precision. All verdicts contribute to Cohen's kappa.

#### Features

The task is framed as **learning to rank**: one query per labeled entry, one row per (entry, candidate)
pair, target 1 for the labeled reference. Candidates never cross papers. Distributions of the main
features for matching and non-matching pairs are plotted in `figures/features.png`.

| Feature | Group | What it measures | Why |
|---|---|---|---|
| `id_match` | identifier | the entry writes the candidate's arXiv ID (URL, DOI `10.48550`, venue) | near-certain evidence when present |
| `has_id` | identifier | the entry writes some arXiv ID | lets the model trust `id_match` only where it can apply |
| `title_jaccard` | title | Jaccard overlap of title words without stop words | robust to word order and small edits |
| `title_ratio` | title | edit-distance similarity of normalized titles (0-100) | catches near-verbatim titles with typos |
| `title_token_sort` | title | edit similarity after sorting the words | reordered or re-punctuated titles |
| `title_partial` | title | best similarity of the shorter title inside the longer | truncated titles, subtitles |
| `title_tfidf` | title | cosine of character 3-5-gram TF-IDF vectors (fitted on training titles) | rare words weigh more than common ones |
| `title_gap` | title | best `title_ratio` of the entry minus this candidate's | ranks the candidate against its rivals, not in isolation |
| `author_overlap` | authors | share of the entry's family names found in the candidate's authors | separates papers with similar titles |
| `first_author` | authors | the entry's first family name is among the candidate's authors | first author is the most reliably cited |
| `author_count_diff` | authors | difference in number of authors | "et al." lists against full lists |
| `year_diff` | year | absolute year difference, capped at 10 (missing if unknown) | the published version may be a year later than the preprint |
| `year_missing` | year | entry or candidate year unknown | tells the model when `year_diff` is absent |
| `text_token_set` | text | token-set similarity of all entry text (title, venue, authors) to the candidate title | entries whose title landed in another field |
| `entry_damaged` | text | the entry has no title, a title under 3 words, or more than 12 authors | damaged entries need the other signals |
| `n_candidates` | text | number of candidate references of the paper | more candidates make a high score less decisive |

#### Models and evaluation

A title-similarity baseline (`title_jaccard`, nothing learned), logistic regression and LightGBM
LambdaMART are fitted on the training queries; manual queries can count 1 or 5 times. The model is chosen
by MRR@5 on the validation papers (on a tie, the simplest), then evaluated once on the test papers:

MRR@5 = mean over the labeled pairs of 1 / rank of the labeled reference, 0 when it is not in the top 5.

Results are reported for all test papers and separately for the manual and the automatic ones, with an
ablation by feature group and the pairs not ranked first (`errors-*.csv`). Two secondary experiments run
the same pipeline with the entries' URL, DOI and arXiv IDs hidden, and with identifiers and title hidden
(matching on authors, year and venue only).

#### Predictions

`predictions` has one row per BibTeX entry of every train, validation and test paper: `arxiv_id`,
`partition` (`train`, `valid`, `test`), `citation_key`, `groundtruth_arxiv_id` (the labeled reference, or
null), `cand_1` .. `cand_5` (best first, null when the paper has fewer candidates). `publish` puts the rows
of a member's papers in that member's dataset.

### Report

[`book/`](book/) holds the files of the Jupyter Book. It is compiled and deployed from
[IntroDS-Book](https://github.com/ttphat-fitus/IntroDS-Book), of which `book/` is a copy, so its
figures and tables are generated at build time from the small statistics files in `book/data/`:

```bash
cd book
pip install -r requirements.txt jupyter-book
jupyter-book build --html --execute   # output in _build/html
```

## Output

```
data/
  crawl.sqlite                 crawl state, metadata, references, timings, resource samples
  raw/2601-08157/
    v1/ v2/ v3/                .tex / .bib files of each version, original relative paths
    metadata.json              title, authors, dates, venue, per-version status
    references.json            every Semantic Scholar reference (with or without arXiv ID)
  parsed/2601-08157.json.gz    elements, hierarchy and unified BibTeX entries of one paper
  hf/data/papers/*.parquet     final dataset tables (Hugging Face layout)
  hf/data/references/*.parquet
  hf/data/elements/*.parquet
  hf/data/hierarchy/*.parquet
  hf/data/bibtex/*.parquet
  hf/data/predictions/*.parquet
  m3/                          matching work files (labels split, features, model, metrics, figures)
```

## Layout

```
src/
  requirements.txt
  colab_crawl.ipynb  run one member's crawl on Colab (Milestone 1)
  colab_parse.ipynb  parse benchmark on Colab (Milestone 2)
  colab_match.ipynb  matching pipeline on Colab (Milestone 3)
  introds/
    __main__.py    CLI
    config.py      configuration, secret loading
    ranges.py      assigned arXiv ID ranges
    db.py          SQLite schema, merging
    discover.py    entry discovery (arXiv API, batched)
    sources.py     source download + .tex/.bib extraction
    refs.py        Semantic Scholar references (batch API)
    http.py        HTTP session, retry with backoff
    ratelimit.py   per-host rate limiter
    metrics.py     timing, RAM and disk measurement
    backup.py      incremental backup / restore
    stats.py       report statistics (M1)
    export.py      Parquet tables, per-paper metadata files
    extras.py      .bbl files for versions without a .bib
    latex.py       M2: root detection, \input gathering, cleanup, math normalization
    structure.py   M2: hierarchy construction, sentence splitting
    bibliography.py  M2: .bib / \bibitem / .bbl to BibTeX
    parser.py      M2: per-paper pipeline, deduplication, parallel run
    parsestats.py  M2: report statistics
tests/             pytest suite (parser, labelling, matching)
book/              Jupyter Book: report notebooks and the statistics they read
docs/
  CHANGELOG.md     changes per milestone
  decisions.md     design decisions and their rationale
  research/        notes on data sources and techniques
```

# Guide: manual labels (Milestone 3)

A **label is a matched pair**: a BibTeX entry of a paper and the crawled reference of the same paper that
it describes. An entry you checked and found no reference for is recorded, but it is not a label. A paper
counts as manually labeled once it holds **20 pairs**, and every member needs **5 such papers** from their
own ID range (rulings of the Lab Instructors). Papers you labeled by hand never go through the automatic
labeling, whether they reach 20 pairs or not.

Label what you can verify and skip what you cannot. Do not use an LLM, a search assistant or the automatic
matcher to decide: the labels are the ground truth the matcher is measured against.

## Files

The team shares two Google Drive folders. Nothing in them is committed to GitHub.

| Folder | Content |
|---|---|
| [slices](https://drive.google.com/drive/folders/1qn16a7VkWK3DvZ49HXmRrjA6jIe-7YeE?usp=sharing) | `introds-<member>-slice.zip`: the tables of each member's range |
| [labels](https://drive.google.com/drive/folders/1yMr-4YnPiimikHqAHkaEDXNBlY0O3Emk?usp=sharing) | `label-<member>.html`: your labelling page (the lead uploads); `labels-<member>.jsonl`: your answers (you upload) |

## Round 2: complete your labels

Your page `label-<member>.html` already holds every answer of your first file. Papers marked `*` are the
ones to work on, listed first:

- papers close to 20 pairs, to finish;
- new papers drawn for you, likely to hold 20 pairs;
- entries whose earlier answer did not match their title were cleared: answer them again.

Every entry of each paper is offered now. Answer all the entries of the `*` papers you can judge; the bar at
the top shows how many papers already have 20 pairs. Stop when it reads `5 / 5`.

1. Download `label-<member>.html` from the labels folder and open it in a browser (double click).
2. Label (see below). Progress is saved in that browser.
3. **Download labels** and upload `labels-<member>.jsonl` to the labels folder, replacing your round 1 file.

The lead checks every file with `label-check` and tells you if a paper falls short or an answer needs
another look.

## Labelling

Pick a paper on the left, then an entry:

1. Read the entry (title, authors, year, venue, DOI, URL).
2. Find the reference it describes in the candidate list: the references **of the same paper that Semantic
   Scholar resolved to an arXiv ID**. The likely ones are listed first; the box filters by title, author or
   arXiv ID.
3. Click the candidate. The entry shows the title of what you chose; the next unanswered entry opens.

| Situation | Click |
|---|---|
| The entry and a candidate are the same work (a journal or conference version of a preprint counts) | that candidate |
| The entry is a real work but none of the candidates is it (book, website, paper without arXiv ID) | **No matching reference** |
| The entry is too damaged to judge (empty or garbled title, several entries merged) | **Skip** |

Rules of thumb:

- Match the work, not the version: same title and same first author, even if the year differs by one.
- A DOI or URL containing an arXiv ID is strong evidence. Titles that only share common words are not.
- After each click, read the title shown on the entry: it must be the entry's own work.
- When two candidates look equally good, open the arXiv link of the paper at the top of the page and read
  the reference in the PDF. If you still cannot tell, skip.
- **No matching reference is a normal answer.** Do not force a match to reach 20.

**Import** reloads a downloaded file, for example on another machine; skipped entries are not stored.

## Labels file

One JSON object per answered entry: `arxiv_id`, `citation_key`, `groundtruth_arxiv_id` (the reference, or
`null` for no matching reference), `method` (`manual`), `labeler`. Only the lines with a reference are labels.

## For the lead: building and checking pages

```bash
cd src
python -m introds label-prepare --member m1 --src ../slice --out ../labels/m1 \
    --labels labels-m1.jsonl --include 2610.03366 2610.03569 --papers 1
python -m introds label-check labels-m1.jsonl --tasks ../labels/m1/tasks.json
```

- `--labels` keeps the papers and answers of an earlier file; `--include` adds papers to work on first;
  `--papers N` draws N new papers among those where simple rules already find 25 pairs (only the choice of
  papers uses the rules, the page never shows their answers). Every entry is offered unless `--per-paper`.
- `label-check` lists the pairs per paper and the qualifying papers, fails below 5 qualifying papers or on
  an answer that is not a reference of the paper, and warns when a pair's titles differ.
- If a paper cannot reach 20 pairs, rebuild the page with `--papers 1` to draw a replacement.

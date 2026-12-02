"""Gate for the experiments that hide entry fields: fails when a hidden field still leaks."""

from . import clean

TITLE_FEATURES = [
    "title_jaccard",
    "title_ratio",
    "title_token_sort",
    "title_partial",
    "title_tfidf",
]
READ_FIELDS = ("url", "doi", "journal", "title", "booktitle", "note", "eprint")


def leaks(entry, hide_title):
    """Names of the fields of a masked entry that still carry an arXiv ID, a URL/DOI or the title."""
    found = []
    for field in READ_FIELDS:
        value = clean.text_of(entry.get(field))
        if field in ("url", "doi") and value or clean._ARXIV.search(value):
            found.append(field)
    if hide_title and clean.text_of(entry.get("title")):
        found.append("title")
    if clean.arxiv_ids(entry):
        found.append("arxiv_ids")
    return sorted(set(found))


def check(entries, frame, hide_title):
    """Counts for one hidden experiment; raises when any masked entry or feature leaks.
    `entries` are the original entries; `frame` the features built from them."""
    leaking = {}
    for e in entries:
        for field in leaks(clean.strip_identifiers(e, title=hide_title), hide_title):
            leaking[field] = leaking.get(field, 0) + 1
    constant = {
        f: bool(frame[f].nunique(dropna=False) <= 1)
        for f in (["id_match", "has_id"] + (TITLE_FEATURES if hide_title else []))
        if f in frame
    }
    varying = sorted(f for f, c in constant.items() if not c)
    result = {"entries": len(entries), "leaking_fields": leaking, "varying_hidden": varying}
    if leaking or varying:
        raise ValueError(f"masking leaks: {result}")
    return result

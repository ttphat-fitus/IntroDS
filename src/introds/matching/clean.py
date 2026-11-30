"""Text normalization shared by the automatic labels and the features."""

import math
import re
import unicodedata

STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "how",
        "in",
        "into",
        "is",
        "it",
        "of",
        "on",
        "or",
        "our",
        "the",
        "this",
        "to",
        "towards",
        "via",
        "what",
        "when",
        "where",
        "which",
        "with",
        "without",
    ]
)
_COMMAND = re.compile(r"\\[a-zA-Z]+\*?")
_ARXIV = re.compile(
    r"(?:arxiv[^0-9a-z]{0,3}(?:org/(?:abs|pdf)/)?|10\.48550/arxiv\.)"
    r"(\d{4}\.\d{4,5}|[a-z-]+(?:\.[a-z]{2})?/\d{7})",
    re.IGNORECASE,
)
_NOT_NAMES = {"others", "al", "and"}


def text_of(value):
    """String of a field; "" for None and for missing values from pandas (NaN)."""
    return "" if value is None or (isinstance(value, float) and math.isnan(value)) else str(value)


def norm(text):
    """Lowercase ASCII words; LaTeX commands, braces, accents and punctuation removed."""
    text = text_of(text)
    if not text:
        return ""
    text = _COMMAND.sub(" ", text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def tokens(text, stop=True):
    words = norm(text).split()
    return [w for w in words if w not in STOPWORDS] if stop else words


def family_name(name):
    """'van der Berg, J.' / 'J. van der Berg' / 'Berg J' -> 'berg' (last word of the family name)."""
    name = text_of(name).strip()
    part = name.split(",")[0] if "," in name else name
    words = [w for w in norm(part).split() if len(w) > 1 or "," in name]
    if not words:
        return ""
    if "," not in name and len(words) > 1 and len(norm(name).split()[-1]) == 1:
        words = words[:-1]  # 'Berg J': trailing initial
    return words[-1] if words[-1] not in _NOT_NAMES else ""


def as_list(values):
    """List of a list column value (Parquet gives numpy arrays or None)."""
    return [] if values is None else list(values)


def families(authors):
    return {f for f in (family_name(a) for a in as_list(authors)) if len(f) > 1}


def arxiv_ids(entry, hide=False):
    """arXiv IDs written in the entry (URL, DOI, venue, title). `hide` returns none of them."""
    if hide:
        return []
    text = " ".join(text_of(entry.get(f)) for f in ("url", "doi", "journal", "title"))
    return [m.lower() for m in _ARXIV.findall(text)]


def year_of(value):
    """Year of an int or of a 'YYYY...' date string, else None."""
    if value is None:
        return None
    match = re.match(r"(\d{4})", str(value))
    return int(match.group(1)) if match else None


def strip_identifiers(entry, title=False):
    """Copy of the entry without URL, DOI and arXiv IDs, and without its title if `title`
    (the secondary experiments)."""
    out = dict(entry, url=None, doi=None)
    for field in ("journal", "title"):
        out[field] = _ARXIV.sub(" ", text_of(entry.get(field))) or None
    if title:
        out["title"] = None
    return out


def damage(entry):
    """Why an entry is hard to match, or None: no title, short title, mis-split authors."""
    words = tokens(entry.get("title"), stop=False)
    if not words:
        return "no_title"
    if len(words) < 3:
        return "short_title"
    if len(as_list(entry.get("authors"))) > 12:
        return "many_authors"
    return None

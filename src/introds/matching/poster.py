"""The one-page A2 portrait poster (.pptx), filled from the result files of the pipeline.

Layout: header, key numbers, two columns of cards, a full-width features band and the links. Card
heights come from their content; the pictures of a column shrink together until the column fits."""

import json
import math
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from .data import manual_pool, pairs_per_paper, read_labels

W, H, M, GAP, PAD = 16.54, 23.39, 0.6, 0.4, 0.35  # A2 portrait, inches
COL = (W - 2 * M - GAP) / 2
INK, PAPER, TINT, ACCENT, MUTED, LIGHT = "1F2A44", "FFFFFF", "EEF2F8", "B8650A", "5B6475", "D7DEEA"
HEAD, BODY = "Cambria", "Calibri"
TITLE_H, ROW_H = 0.95, 0.42
TEAM = "Trịnh Tấn Phát · Nguyễn Cát Huy · Tiết Trọng Khiêm · Nguyễn Trực Phúc · Lê Kiến Quốc"
LINKS = (
    "Code github.com/ttphat-fitus/IntroDS   ·   Report ttphat-fitus.github.io/IntroDS-Book   ·   "
    "Data huggingface.co/datasets/<member account>/introds-<member>"
)
VARIANTS = {
    "required": "Required task",
    "hidden_identifiers": "IDs hidden",
    "hidden_identifiers_and_title": "IDs and title hidden",
}
MODELS = ("title-baseline", "logistic-regression", "lambdamart")


def _rgb(hex_):
    return RGBColor.from_string(hex_)


def _lines(text, width, size):
    """Lines a Calibri paragraph takes (average glyph about half the point size wide)."""
    per_line = max(1, int(width / (size * 0.5 / 72)))
    return max(1, math.ceil(len(text) / per_line))


def _height(paragraphs, width, size):
    flat = ["".join(t for t, _ in p) if isinstance(p, list) else p for p in paragraphs]
    lines = sum(_lines(p, width, size) for p in flat)
    return lines * size * 1.2 / 72 + (len(flat) - 1) * size * 0.45 / 72


def _box(slide, x, y, w, h, fill, name):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.adjustments[0] = 0.03
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill)
    shape.line.fill.background()
    shape.shadow.inherit = False
    shape.name = name
    return shape


def _text(slide, x, y, w, h, paragraphs, size, color=INK, font=BODY, bold=False, align=None):
    """`paragraphs`: a string, or a list of paragraphs, each a string or (text, bold) parts."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    for i, para in enumerate([paragraphs] if isinstance(paragraphs, str) else paragraphs):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align or PP_ALIGN.LEFT
        p.space_after = Pt(size * 0.45)
        for text, strong in [(para, bold)] if isinstance(para, str) else para:
            run = p.add_run()
            run.text = text
            run.font.size, run.font.name, run.font.bold = Pt(size), font, strong
            run.font.color.rgb = _rgb(color)
    return box


def _table(slide, x, y, w, rows, widths, size):
    shape = slide.shapes.add_table(
        len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(ROW_H * len(rows))
    )
    table = shape.table
    for j, share in enumerate(widths):
        table.columns[j].width = Inches(w * share)
    for i, row in enumerate(rows):
        table.rows[i].height = Inches(ROW_H)
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = _rgb(INK if i == 0 else PAPER if i % 2 else TINT)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(value)
            run.font.size, run.font.name = Pt(size), BODY
            run.font.bold = i == 0 or j == 0
            run.font.color.rgb = _rgb(PAPER if i == 0 else INK)


def _aspect(path):
    with Image.open(path) as im:
        return im.height / im.width


class Card:
    """A titled card made of blocks: ("text", paragraphs, size), ("table", rows, widths, size),
    ("picture", path)."""

    def __init__(self, number, title, *blocks):
        self.number, self.title, self.blocks = number, title, blocks

    def fixed_height(self, w):
        inner = w - 2 * PAD
        h = TITLE_H + PAD
        for b in self.blocks:
            if b[0] == "text":
                h += _height(b[1], inner, b[2]) + 0.15
            elif b[0] == "table":
                h += ROW_H * len(b[1]) * 1.05 + 0.25
            else:
                h += 0.2
        return h

    def picture_height(self, w):
        return sum(_aspect(b[1]) * (w - 2 * PAD) for b in self.blocks if b[0] == "picture")

    def draw(self, slide, x, y, w, scale):
        inner = w - 2 * PAD
        h = self.fixed_height(w) + self.picture_height(w) * scale
        _box(slide, x, y, w, h, TINT, f"Card {self.number}")
        _text(
            slide,
            x + PAD,
            y + 0.3,
            inner,
            0.6,
            [[(f"{self.number}   {self.title}", True)]],
            28,
            INK,
            HEAD,
        )
        cy = y + TITLE_H
        for b in self.blocks:
            if b[0] == "text":
                bh = _height(b[1], inner, b[2])
                _text(slide, x + PAD, cy, inner, bh, b[1], b[2])
                cy += bh + 0.15
            elif b[0] == "table":
                _table(slide, x + PAD, cy, inner, b[1], b[2], b[3])
                cy += ROW_H * len(b[1]) * 1.05 + 0.25
            else:
                pw = inner * scale
                slide.shapes.add_picture(
                    str(b[1]), Inches(x + PAD + (inner - pw) / 2), Inches(cy), Inches(pw)
                )
                cy += _aspect(b[1]) * pw + 0.2
        return h


def _column(slide, cards, x, y, w, bottom):
    """Draw the cards top to bottom, pictures scaled so the column ends at `bottom`."""
    fixed = sum(c.fixed_height(w) for c in cards) + GAP * (len(cards) - 1)
    pictures = sum(c.picture_height(w) for c in cards)
    scale = min(1.0, (bottom - y - fixed) / pictures) if pictures else 1.0
    if scale < 0.45:
        raise SystemExit(f"poster column too full (pictures at {scale:.0%})")
    for card in cards:
        y += card.draw(slide, x, y, w, scale) + GAP
    return scale


def _colab(folder):
    """Wall time and peak RSS of the Colab benchmark (`run.json` and GNU `time -v` files of each step),
    or (None, None) when it has not run."""
    run = folder / "run.json"
    if not run.exists():
        return None, None
    seconds = round(json.loads(run.read_text())["pipeline_wall_s"])
    peaks = [
        int(m.group(1)) * 1024
        for f in folder.glob("time_*.txt")
        if (m := re.search(r"Maximum resident set size \(kbytes\): (\d+)", f.read_text()))
    ]
    wall = (
        f"{seconds // 3600}h {seconds % 3600 // 60:02d}m"
        if seconds >= 3600
        else f"{seconds // 60} min"
    )
    return wall, max(peaks, default=None)


A2_MM, TOLERANCE_MM = (420, 594), 1
MIN_BODY_PT, MIN_TEXT_PT = 20, 14


def _runs(slide):
    """(shape name, font size in pt or None, text) of every text run on the slide, tables included."""
    for shape in slide.shapes:
        frames = []
        if shape.has_text_frame:
            frames.append(shape.text_frame)
        if getattr(shape, "has_table", False) and shape.has_table:
            frames += [cell.text_frame for row in shape.table.rows for cell in row.cells]
        for frame in frames:
            for paragraph in frame.paragraphs:
                for run in paragraph.runs:
                    if run.text.strip():
                        yield shape.name, (run.font.size.pt if run.font.size else None), run.text


def check(path):
    """Check the saved poster: one slide, A2 portrait, no text under 14 pt and no body text (shapes named
    "Body ...") under 20 pt. Returns (width_mm, height_mm); raises SystemExit with every problem."""
    prs = Presentation(str(path))
    width, height = prs.slide_width / 36000, prs.slide_height / 36000
    problems = []
    if len(prs.slides) != 1:
        problems.append(f"{len(prs.slides)} slides, the poster must be a single page")
    if abs(width - A2_MM[0]) > TOLERANCE_MM or abs(height - A2_MM[1]) > TOLERANCE_MM:
        problems.append(
            f"page is {width:.1f} x {height:.1f} mm, A2 portrait is {A2_MM[0]} x {A2_MM[1]} mm"
        )
    for slide in prs.slides:
        for name, size, text in _runs(slide):
            if size is None or size < MIN_TEXT_PT:
                problems.append(f"{name}: {size} pt under {MIN_TEXT_PT} pt: {text[:40]!r}")
            elif name.startswith("Body") and size < MIN_BODY_PT:
                problems.append(f"{name}: {size} pt under {MIN_BODY_PT} pt (body): {text[:40]!r}")
    if problems:
        raise SystemExit("Poster check failed:\n" + "\n".join(problems[:20]))
    return width, height


def run(labels_dir, m3_dir, out_path):
    m3_dir = Path(m3_dir)
    fig = m3_dir / "figures"
    metrics = json.loads((m3_dir / "metrics.json").read_text())
    rules = json.loads((m3_dir / "rules.json").read_text())
    labels = read_labels(labels_dir)
    pool = manual_pool(labels)
    pool_pairs = sum(n for a, n in pairs_per_paper(labels).items() if a in pool)
    res = metrics["results"]

    def score(variant, model, part="test/all"):
        return res[variant]["scores"][model][part]["mrr@5"]

    hard = "hidden_identifiers_and_title"  # the secondary experiment where learning matters
    full = score(hard, res[hard]["chosen"]["model"])
    no_authors = res[hard]["ablation"]["authors"]["test/all"]["mrr@5"]
    wall, rss = _colab(m3_dir / "colab")
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = _rgb(PAPER)

    _box(slide, M, M, W - 2 * M, 2.55, INK, "Header")
    _text(
        slide,
        M + 0.5,
        M + 0.35,
        W - 2 * M - 1,
        0.95,
        "Which reference is this citation?",
        58,
        PAPER,
        HEAD,
        True,
    )
    _text(
        slide,
        M + 0.5,
        M + 1.3,
        W - 2 * M - 1,
        0.5,
        "Matching 1 million BibTeX entries to the arXiv references of 25,000 papers",
        27,
        LIGHT,
        HEAD,
    )
    _text(
        slide,
        M + 0.5,
        M + 1.95,
        W - 2 * M - 1,
        0.4,
        f"Introduction to Data Science, HCMUS · Group 15 · {TEAM}",
        16,
        LIGHT,
    )

    y = M + 2.55 + GAP
    minutes = metrics["timings_s"]["total_s"] / 60
    stats = [
        ("25,000", "papers, every version"),
        ("1.0 M", "BibTeX entries"),
        (f"{pool_pairs}", "pairs labeled by hand"),
        (f"{rules['pairs']:,}", "pairs labeled by rules"),
        (f"{score('required', res['required']['chosen']['model']):.3f}", "test MRR@5"),
        (
            wall or f"{minutes:.0f} min",
            f"Colab CPU, {rss / 2**30:.1f} GiB RAM"
            if wall
            else f"laptop CPU, {metrics['peak_rss_bytes'] / 2**30:.1f} GiB RAM",
        ),
    ]
    cell = (W - 2 * M) / len(stats)
    for i, (big, small) in enumerate(stats):
        _text(slide, M + i * cell, y, cell, 0.8, big, 40, ACCENT, HEAD, True, PP_ALIGN.CENTER)
        _text(slide, M + i * cell, y + 0.8, cell, 0.4, small, 16, MUTED, align=PP_ALIGN.CENTER)
    top = y + 1.25 + GAP

    q = rules["manual_pool_quality"]
    task = (
        "Rank, for each BibTeX entry, the Semantic Scholar references of the same paper that have an "
        "arXiv ID. MRR@5 averages over matched pairs only."
    )
    manual = f"{len(pool)} papers, 5 per member, each with 20+ pairs chosen by a person."
    auto = (
        f"{rules['papers']:,} papers (10% of each range) nobody labeled by hand; ambiguous entries "
        "stay unlabeled."
    )
    result = (
        "Entries copy titles almost verbatim and our labels favour such pairs (labelers saw candidates "
        "sorted by title overlap, rules match IDs and titles). So we also hid identifiers, then "
        "identifiers and titles, in training and test."
    )
    authors = (
        f"With IDs and titles hidden LambdaMART still reaches {full:.3f}; without the author features "
        f"it drops to {no_authors:.3f}. The errors we inspected are papers by the same authors in the "
        "same year. The manual test holds 103 pairs."
    )
    rule_rows = [["Rule (in order)", "Pairs", "Checked by hand"]] + [
        [
            name.replace("_", " "),
            f"{rules['pairs_per_rule'][name]:,}",
            f"{q['per_rule'][name]['correct']}/{q['per_rule'][name]['pairs']} correct",
        ]
        for name in ("identifier", "exact_title", "fuzzy_title")
    ]
    result_rows = [["Test MRR@5 (265 pairs)", "Title", "Log. reg.", "LambdaMART"]] + [
        [name] + [f"{score(v, m):.3f}" for m in MODELS] for v, name in VARIANTS.items()
    ]
    quality = f"precision {q['precision']:.3f}, recall {q['recall']:.3f}."
    left = [
        Card(
            "1",
            "Task and ground truth",
            ("text", [task, [("Manual pool: ", True), (manual, False)]], 18),
            ("picture", fig / "labels.png"),
        ),
        Card(
            "2",
            "Automatic labels from fixed rules",
            ("text", [auto], 18),
            ("table", rule_rows, [0.4, 0.25, 0.35], 16),
            ("text", [[("On the manual pool: ", True), (quality, False)]], 18),
        ),
    ]
    right = [
        Card(
            "3",
            "Results: titles almost solve it",
            ("table", result_rows, [0.37, 0.18, 0.19, 0.26], 16),
            ("text", [result], 18),
        ),
        Card(
            "4",
            "Without titles, authors carry it",
            ("text", [authors], 18),
            ("picture", fig / "ablation.png"),
        ),
    ]
    band_h = 4.7
    bottom = H - M - 0.45 - GAP - band_h - GAP
    scales = [
        _column(slide, left, M, top, COL, bottom),
        _column(slide, right, M + COL + GAP, top, COL, bottom),
    ]

    by = bottom + GAP
    _box(slide, M, by, W - 2 * M, band_h, TINT, "Card 6")
    _text(
        slide,
        M + PAD,
        by + 0.3,
        COL,
        0.6,
        [[("6   16 pair features, learning to rank", True)]],
        28,
        INK,
        HEAD,
    )
    _table(
        slide,
        M + PAD,
        by + TITLE_H,
        COL - PAD,
        [
            ["Group", "Features", "Why"],
            ["Identifier", "ID in entry, has an ID", "near-certain when present"],
            ["Title", "Jaccard, edit, token sort, partial, TF-IDF, gap", "near-verbatim titles"],
            ["Authors", "family-name overlap, first author, count", "same work, other wording"],
            ["Year", "difference, missing", "preprint vs published"],
            ["Text", "all fields vs title, damaged, #candidates", "titles in the wrong field"],
        ],
        [0.18, 0.5, 0.32],
        15,
    )
    pw = COL - PAD
    ph = min(band_h - 0.5, pw * _aspect(fig / "features.png"))
    pw = ph / _aspect(fig / "features.png")
    slide.shapes.add_picture(
        str(fig / "features.png"), Inches(M + COL + GAP), Inches(by + 0.25), Inches(pw)
    )
    _text(slide, M, H - M - 0.4, W - 2 * M, 0.4, LINKS, 14, MUTED, align=PP_ALIGN.CENTER)

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)
    check(out_path)
    return out_path, scales

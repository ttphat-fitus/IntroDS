"""Tests of the poster checks: page size and font sizes of the saved file."""

import sys
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.util import Inches, Mm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

poster = pytest.importorskip(
    "introds.matching.poster", reason="poster.py is not part of the repository (see .gitignore)"
)


def _save(tmp_path, size_mm=(420, 594), pt=20, name="Body x", slides=1):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Mm(size_mm[0]), Mm(size_mm[1])
    for _ in range(slides):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        box = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(3), Inches(1))
        box.name = name
        run = box.text_frame.paragraphs[0].add_run()
        run.text = "text"
        run.font.size = Pt(pt)
    path = tmp_path / "p.pptx"
    prs.save(path)
    return path


def test_a2_page_and_fonts_pass(tmp_path):
    width, height = poster.check(_save(tmp_path))
    assert abs(width - 420) <= 1 and abs(height - 594) <= 1


def test_wrong_size_or_slide_count_fails(tmp_path):
    with pytest.raises(SystemExit):
        poster.check(_save(tmp_path, size_mm=(594, 841)))  # A1
    with pytest.raises(SystemExit):
        poster.check(_save(tmp_path, slides=2))


def test_small_fonts_fail(tmp_path):
    with pytest.raises(SystemExit):
        poster.check(_save(tmp_path, pt=18))  # body text under 20 pt
    with pytest.raises(SystemExit):
        poster.check(_save(tmp_path, pt=12, name="Caption"))  # anything under 14 pt
    poster.check(_save(tmp_path, pt=14, name="Caption"))

"""Smoke tests on real papers, run only when PAPERMINER_SAMPLES points at a folder of PDFs.

Real papers are not committed (they belong to their authors). Set the variable to run these locally:

    PAPERMINER_SAMPLES=~/papers uv run pytest tests/test_samples.py
"""

import os
from pathlib import Path

import pytest

from paperminer import parse

SAMPLES = Path(os.environ.get("PAPERMINER_SAMPLES", "/nonexistent")).expanduser()
PDFS = sorted(SAMPLES.glob("*.pdf")) if SAMPLES.is_dir() else []


@pytest.mark.skipif(not PDFS, reason="set PAPERMINER_SAMPLES to a folder of PDFs to run")
@pytest.mark.parametrize("pdf", PDFS, ids=[pdf.name for pdf in PDFS])
def test_sample_paper_has_structure(pdf: Path) -> None:  # pragma: no cover - needs local samples
    paper = parse(pdf)
    assert paper.title and paper.authors and paper.abstract
    assert len(paper.sections) >= 3
    assert len(paper.references) >= 5
    assert sum(reference.cited for reference in paper.references) > 0

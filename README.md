# paperminer

[![CI](https://github.com/worldwise001/paperminer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/worldwise001/paperminer/actions/workflows/ci.yml)
[![Coverage](https://raw.githubusercontent.com/worldwise001/paperminer/python-coverage-comment-action-data/badge.svg)](https://github.com/worldwise001/paperminer/tree/python-coverage-comment-action-data)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](pyproject.toml)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

pdfminer, but for research papers. paperminer reads a paper's PDF and recovers its structure:
title, authors, abstract, keywords, numbered sections with their paragraphs, footnotes, figure and
table captions, and the bibliography. Each bibliography entry is parsed into authors, title, venue,
year, DOI and URL, along with a count of how often the body text cites it.

It is the extraction half of [monograph](https://github.com/worldwise001/monograph), which links
papers together through the references they share.

## Install

```bash
pip install git+https://github.com/worldwise001/paperminer
```

## Use

```bash
paperminer paper.pdf                 # JSON
paperminer paper.pdf -f markdown     # readable text
paperminer paper.pdf -f lines        # every line with its assigned role, for tuning
```

```python
from paperminer import parse

paper = parse("paper.pdf")
print(paper.title, paper.authors)
for section in paper.sections:
    print(section.number, section.heading, len(section.paragraphs))
for ref in paper.references:
    print(ref.label, ref.authors, ref.title, ref.year, ref.doi, ref.cited)
```

## How it works

1. **Extract** (`extract.py`): pdfminer.six lays out each page; every text line keeps its
   position and its dominant font and size.
2. **Order** (`layout.py`): fragments on one baseline are merged, two-column pages are detected,
   and lines are read left column, then right, between full-width elements.
3. **Classify** (`classify.py`): the body style is the most common font/size; the heading style is
   learned from lines that read like standard headings ("Abstract", "1 Introduction",
   "References"); running heads and page numbers are found because they repeat at page edges;
   smaller text low on a page with a plausible marker is a footnote.
4. **Assemble** (`parser.py`, `references.py`, `names.py`): roles become a `Paper`. The
   bibliography is split by labels, hanging indents or gaps, and entries are parsed in ACM, IEEE,
   USENIX and author-year styles.

All of it is heuristic. It handles common LaTeX conference and journal layouts well, but scanned PDFs
(no text layer) and unusual templates will give partial results.

## Develop

```bash
uv sync                        # create .venv with dev tools (or let direnv's `layout uv` do it)
uv run ruff check src/ tests/  # lint, Google-style docstrings, McCabe complexity <= 10
uv run ruff format src/ tests/ # formatting
uv run mypy                    # mypy --strict over src/ and tests/
uv run pydoclint src            # Google-style docstrings match the signatures
uv run pytest                  # tests + branch coverage (fails under 90%)
uv run xenon --max-absolute B --max-modules B --max-average A src/paperminer  # complexity gate
```

The tests generate their own PDFs with reportlab, so no third-party papers are kept in the repository.
To also smoke-test a folder of real papers locally:

```bash
PAPERMINER_SAMPLES=~/papers uv run pytest tests/test_samples.py
```

Conventions are in [CONTRIBUTING.md](CONTRIBUTING.md). CI (GitHub Actions) runs all of the above on Python 3.10–3.14. The coverage badge is published to the
`python-coverage-comment-action-data` branch by
[python-coverage-comment-action](https://github.com/py-cov-action/python-coverage-comment-action).

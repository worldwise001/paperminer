# paperminer

[![CI](https://github.com/worldwise001/paperminer/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/worldwise001/paperminer/actions/workflows/ci.yml)
[![Coverage](https://raw.githubusercontent.com/worldwise001/paperminer/python-coverage-comment-action-data/badge.svg)](https://github.com/worldwise001/paperminer/tree/python-coverage-comment-action-data)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](pyproject.toml)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

pdfminer, but for research papers. paperminer reads a paper's PDF and recovers its structure: title,
authors, abstract, keywords, numbered sections, footnotes, captions and the bibliography. Each
bibliography entry is split into authors, title, venue, year, DOI and URL, with a count of how often
the body text cites it.

It is the extraction half of [monograph](https://github.com/worldwise001/monograph), which links papers
through the references they share.

> [!WARNING]
> **Experimental, and written almost entirely by an AI (Claude) under human direction.** It has unit tests and has been run against four real papers, but it hasn't had a careful human review. Parsing is heuristic, so treat the output as a best guess and check anything important against the source PDF. Read the code before relying on it for anything you care about.

## Install

```bash
pip install git+https://github.com/worldwise001/paperminer
```

## Use

Command line:

```bash
paperminer paper.pdf                 # JSON
paperminer paper.pdf -f markdown     # readable text
paperminer paper.pdf -f lines        # every line with its assigned role, for tuning
paperminer paper.pdf -o paper.json   # write to a file instead of stdout
```

Python:

```python
from paperminer import parse

paper = parse("paper.pdf")
print(paper.title, paper.authors)
for ref in paper.references:
    print(ref.label, ref.title, ref.year, ref.doi, ref.cited)
```

Parsing is heuristic. Common LaTeX conference and journal layouts work well. Scanned PDFs (no text
layer) and unusual templates give partial results.

## Documentation

- [Output format](docs/output-format.md): the `Paper`, `Section` and `Reference` fields.
- [How it works](docs/how-it-works.md): the four pipeline stages and their limits.
- [CONTRIBUTING.md](CONTRIBUTING.md): setup, checks and conventions.

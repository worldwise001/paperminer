"""Tests for the Paper data model and its renderings."""

import json

from paperminer.model import Paper, Reference, Section


def test_markdown_rendering() -> None:
    paper = Paper(
        title="T",
        authors=["A B"],
        abstract="Abs.",
        sections=[Section("Intro", "1", 1, ["p1", "p2"]), Section("Sub", "1.1", 2, ["p3"]), Section("Ack")],
        references=[Reference(raw="[1] R.")],
    )
    markdown = paper.to_markdown()
    assert markdown.startswith("# T\n\nA B\n\n## Abstract\n\nAbs.\n")
    assert "## 1 Intro\n\np1\n" in markdown and "### 1.1 Sub" in markdown and "## Ack" in markdown
    assert markdown.endswith("- [1] R.\n")
    assert Paper().to_markdown() == "# Untitled\n"


def test_json_round_trip() -> None:
    paper = Paper(title="T", references=[Reference(raw="r", doi="10.1/x", cited=2)])
    data = json.loads(paper.to_json(indent=None))
    assert data["references"][0] == {
        "raw": "r",
        "label": None,
        "authors": [],
        "title": None,
        "venue": None,
        "year": None,
        "doi": "10.1/x",
        "url": None,
        "cited": 2,
    }
    assert Section("H", paragraphs=["a", "b"]).text == "a\n\nb"

"""Plain data classes describing a parsed paper. Everything serializes to JSON through ``to_dict``."""

import json
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Reference:
    """One entry of the bibliography, with best-effort parsed fields.

    ``raw`` is always populated; the other fields are ``None`` / empty when they could not be recognised.
    ``cited`` counts how many times the body text cites this entry.
    """

    raw: str
    label: str | None = None
    authors: list[str] = field(default_factory=list)
    title: str | None = None
    venue: str | None = None
    year: int | None = None
    doi: str | None = None
    url: str | None = None
    cited: int = 0


@dataclass
class Section:
    """A heading and the body paragraphs that follow it until the next heading."""

    heading: str
    number: str | None = None
    level: int = 1
    paragraphs: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        """The section body as one string, paragraphs separated by blank lines.

        Returns:
            The joined paragraphs.
        """
        return "\n\n".join(self.paragraphs)


@dataclass
class Paper:
    """The structure recovered from one PDF."""

    title: str | None = None
    authors: list[str] = field(default_factory=list)
    abstract: str | None = None
    keywords: list[str] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)
    footnotes: list[str] = field(default_factory=list)
    captions: list[str] = field(default_factory=list)
    pages: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Return the paper as JSON-compatible dictionaries and lists.

        Returns:
            Nested dictionaries mirroring the dataclasses.
        """
        return asdict(self)

    def to_json(self, indent: int | None = 2) -> str:
        """Return the paper serialized as a JSON string.

        Args:
            indent: Indentation passed to ``json.dumps``; ``None`` for one line.

        Returns:
            The JSON document.
        """
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_markdown(self) -> str:
        """Return a readable Markdown rendering: title, authors, abstract, sections and references.

        Returns:
            The Markdown text, ending in a newline.
        """
        out: list[str] = [f"# {self.title or 'Untitled'}", ""]
        if self.authors:
            out += [", ".join(self.authors), ""]
        if self.abstract:
            out += ["## Abstract", "", self.abstract, ""]
        for section in self.sections:
            heading = f"{section.number} {section.heading}" if section.number else section.heading
            out += [f"{'#' * min(section.level + 1, 6)} {heading}", ""]
            out += [paragraph + "\n" for paragraph in section.paragraphs]
        if self.references:
            out += ["## References", ""]
            out += [f"- {reference.raw}" for reference in self.references]
        return "\n".join(out).rstrip() + "\n"

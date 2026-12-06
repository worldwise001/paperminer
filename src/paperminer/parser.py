"""Assemble a Paper from classified lines."""

import re
from collections import Counter, defaultdict

from paperminer import classify as roles
from paperminer.classify import Classification, Heading, classify
from paperminer.extract import Line, PdfSource, Style, extract_lines
from paperminer.layout import reading_order
from paperminer.model import Paper, Section
from paperminer.names import split_authors
from paperminer.references import count_citations, parse_reference, split_entries
from paperminer.text import clean, join_lines

SENTENCE_END = re.compile(r"[.!?:\"”)]$")


def _new_paragraph(previous: Line, line: Line, adjacent: bool) -> bool:
    """Return True when ``line`` starts a new paragraph after ``previous``.

    A paragraph starts after a vertical gap noticeably bigger than a line, or with a first-line indent
    after a line that ended a sentence. The gap test is only used for lines that were adjacent in reading
    order, so a figure between two lines does not split a paragraph.

    Args:
        previous: The preceding body line.
        line: The line to test.
        adjacent: Whether the two lines were neighbours in reading order.

    Returns:
        Whether ``line`` opens a paragraph.
    """
    if line.page == previous.page and adjacent and line.top - previous.top > 1.6 * max(line.size, previous.size):
        return True
    indented = line.x0 - previous.x0 > 0.8 * line.size and abs(line.x0 - previous.x0) < line.page_width / 4
    return indented and bool(SENTENCE_END.search(clean(previous.text)))


def paragraphs(lines: list[Line], positions: list[int]) -> list[str]:
    """Group body lines into paragraphs; ``positions`` are the lines' indexes in reading order.

    Args:
        lines: Body lines of one section.
        positions: Each line's index in reading order.

    Returns:
        The paragraphs, each joined into one string.
    """
    groups: list[list[str]] = []
    for i, line in enumerate(lines):
        if not groups or _new_paragraph(lines[i - 1], line, positions[i] == positions[i - 1] + 1):
            groups.append([])
        groups[-1].append(line.text)
    return [join_lines(group) for group in groups]


def front_matter_authors(lines: list[Line]) -> list[str]:
    """Pick author names from the lines between the title and the first heading.

    Title blocks mix names, affiliations and emails. Names are set in one style, usually the largest one
    in the block, so among the styles that yield plausible names the largest wins (ties: most names).

    Args:
        lines: Lines with the ``FRONT`` role.

    Returns:
        Author names, de-duplicated, in order.
    """
    by_style: dict[Style, list[str]] = {}
    for line in lines:
        by_style.setdefault(line.style, []).append(line.text)
    candidates = []
    for (_, size), texts in by_style.items():
        names = [name for text in texts for name in split_authors(text, surname_first=False)]
        if names:
            candidates.append((size, len(names), names))
    if not candidates:
        return []
    return list(dict.fromkeys(max(candidates, key=lambda candidate: candidate[:2])[2]))


def abstract_from_front(lines: list[Line]) -> str | None:
    """Return an untitled abstract: the first pdfminer box in the title block that reads like a paragraph.

    Args:
        lines: Lines with the ``FRONT`` role.

    Returns:
        The abstract text, or None when no box qualifies.
    """
    boxes: dict[tuple[int, int], list[Line]] = {}
    for line in lines:
        boxes.setdefault((line.page, line.box), []).append(line)
    for box in boxes.values():
        if len(box) >= 3 and sum(len(line.text) for line in box) / len(box) > 50:
            return join_lines(line.text for line in box)
    return None


def keywords(lines: list[Line], body_size: float) -> list[str]:
    """Split keyword/CCS-concept lines into terms, stopping at the first smaller-print line.

    Args:
        lines: Lines with the ``KEYWORDS`` role.
        body_size: Body font size; smaller lines end the list.

    Returns:
        The keyword terms.
    """
    kept: list[str] = []
    for line in lines:
        if line.size < body_size - 0.5:
            break
        kept.append(line.text)
    terms = re.split(r"\s*[,;•·]\s*", join_lines(kept))
    return [term.strip(" .") for term in terms if term.strip(" .")]


def group_footnotes(lines: list[Line]) -> list[str]:
    """Join footnote lines into one string per footnote; a line with a marker starts a new footnote.

    Args:
        lines: Lines with the ``FOOTNOTE`` role, in reading order.

    Returns:
        One string per footnote.
    """
    notes: list[list[str]] = []
    for line in lines:
        if not notes or roles.FOOTNOTE_MARK.match(clean(line.text)):
            notes.append([])
        notes[-1].append(line.text)
    return [join_lines(note) for note in notes]


def build_sections(classification: Classification) -> list[Section]:
    """Create a Section for each body heading and fill it with paragraphs of body text.

    Args:
        classification: The classified document.

    Returns:
        Body sections in reading order (abstract, keyword and reference regions excluded).
    """
    sections: list[Section] = []
    members: list[Line] = []
    positions: list[int] = []

    def flush() -> None:
        """Store the collected body lines as paragraphs of the current section and reset."""
        if sections:
            sections[-1].paragraphs = paragraphs(members, positions)
        members.clear()
        positions.clear()

    for index, line in enumerate(classification.lines):
        heading: Heading | None = classification.headings.get(index)
        if heading is not None and line.role == roles.HEADING:
            flush()
            if roles._region_after(heading) == roles.BODY:
                sections.append(Section(heading.text, heading.number, heading.level))
            else:
                sections.append(Section("", None, 0))  # placeholder so non-body regions collect nothing
        elif line.role == roles.BODY:
            members.append(line)
            positions.append(index)
    flush()
    return [section for section in sections if section.level > 0]


def assemble(classification: Classification) -> Paper:
    """Turn a classification into a Paper (title, authors, abstract, sections, references, ...).

    Args:
        classification: The classified document.

    Returns:
        The assembled paper.
    """
    by_role: dict[str, list[Line]] = defaultdict(list)
    for line in classification.lines:
        by_role[line.role].append(line)

    sections = build_sections(classification)
    references = [parse_reference(entry) for entry in split_entries(by_role[roles.REFERENCE])]
    count_citations(references, " ".join(section.text for section in sections))
    return Paper(
        title=title_text(by_role[roles.TITLE]),
        authors=front_matter_authors(by_role[roles.FRONT]),
        abstract=abstract_text(by_role[roles.ABSTRACT], by_role[roles.FRONT]),
        keywords=keywords(by_role[roles.KEYWORDS], classification.body_size),
        sections=sections,
        references=references,
        footnotes=group_footnotes(by_role[roles.FOOTNOTE]),
        captions=[clean(line.text) for line in by_role[roles.CAPTION] if roles.CAPTION_START.match(clean(line.text))],
        pages=max((line.page for line in classification.lines), default=-1) + 1,
    )


def title_text(lines: list[Line]) -> str | None:
    """Join the title lines, dropping trailing footnote symbols ("Title∗").

    Args:
        lines: Lines with the ``TITLE`` role.

    Returns:
        The title, or None when there is none.
    """
    return join_lines(line.text for line in lines).rstrip("∗*†‡") or None


def abstract_text(abstract_lines: list[Line], front: list[Line]) -> str | None:
    """Return the abstract text.

    That is the lines under an Abstract heading (minus an inline "Abstract—" prefix), or failing that an
    untitled abstract paragraph from the title block.

    Args:
        abstract_lines: Lines with the ``ABSTRACT`` role.
        front: Lines with the ``FRONT`` role, used as a fallback.

    Returns:
        The abstract, or None when none was found.
    """
    text = join_lines(clean(roles.INLINE_ABSTRACT.sub("", line.text)) for line in abstract_lines)
    return text or abstract_from_front(front)


def parse_lines(lines: list[Line]) -> Paper:
    """Parse already-extracted lines (any order) into a Paper.

    Args:
        lines: Lines from ``extract_lines`` or built by hand.

    Returns:
        The parsed paper.
    """
    return assemble(classify(reading_order(lines)))


def parse(source: PdfSource) -> Paper:
    """Parse a research paper PDF (path or binary file object) into a Paper.

    Args:
        source: Path or binary file object of the PDF.

    Returns:
        The parsed paper.
    """
    return parse_lines(extract_lines(source))


def role_counts(classification: Classification) -> Counter[str]:
    """Count lines per role; handy when tuning the heuristics on a new layout.

    Args:
        classification: A classified document.

    Returns:
        Number of lines per role.
    """
    return Counter(line.role for line in classification.lines)

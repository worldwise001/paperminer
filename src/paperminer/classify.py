"""Assign a role to every line of a paper: title, author, heading, body, reference, footnote, and so on.

The approach follows the original paperminer heuristics:

* the body style is the most common (font, size) pair in the document;
* the heading style is learned from lines that read like well-known headings ("Abstract", "1 Introduction",
  "References", ...), and then every line in that style is a heading;
* running heads and page numbers are found because they repeat at the top or bottom of many pages;
* smaller-than-body text at the bottom of a page is a footnote.
"""

import re
from collections import Counter
from dataclasses import dataclass, field

from paperminer.extract import Line, Style
from paperminer.text import clean, join_lines

FURNITURE, TITLE, FRONT, HEADING, ABSTRACT, KEYWORDS = "furniture", "title", "front", "heading", "abstract", "keywords"
BODY, CAPTION, FOOTNOTE, REFERENCE, OTHER = "body", "caption", "footnote", "reference", "other"

KNOWN_HEADING = re.compile(
    r"^(?:[\dIVX]+(?:\.\d+)*\.?\s*)?(abstract|introduction|background|related work|conclusions?|references|"
    r"bibliography|acknowledge?ments?|evaluation|discussion|methodology|motivation|overview|keywords|"
    r"ccs concepts|index terms)$",
    re.IGNORECASE,
)
NUMBERED_HEADING = re.compile(r"^(?P<number>\d+(?:\.\d+)*)\.?\s+(?P<heading>\S.*)$")
SUBSECTION = re.compile(r"^\d+(?:\.\d+)+\.?\s+[A-Z]")
CAPTION_START = re.compile(r"^(fig\.?|figure|table|listing|algorithm)\s*[\dIVX]+[.:]", re.IGNORECASE)
FOOTNOTE_MARK = re.compile(r"^(?:\d{1,2}|[∗*†‡§¶])\s?\S")
APPENDIX_HEADING = re.compile(r"^(?P<number>[A-Z](?:\.\d+)*)\.?\s+(?P<heading>[A-Z].*)$")
APPENDIX_SUBHEADING = re.compile(r"^(?P<number>[A-Z](?:\.\d+)+)\.?\s+(?P<heading>[A-Z].*)$")
INLINE_ABSTRACT = re.compile(r"^abstract\s*[—–:.-]\s*(?=\S)", re.IGNORECASE)
REFERENCES_HEADING = re.compile(r"\b(references|bibliography)$", re.IGNORECASE)
ABSTRACT_HEADING = re.compile(r"^abstract$", re.IGNORECASE)
KEYWORDS_HEADING = re.compile(r"^(keywords|ccs concepts|index terms)$", re.IGNORECASE)


@dataclass
class Heading:
    """A heading line split into its number and text."""

    line: Line
    text: str
    number: str | None
    level: int


@dataclass
class Classification:
    """Roles for every line plus the document statistics they were derived from."""

    lines: list[Line]
    body_style: Style
    heading_styles: set[Style] = field(default_factory=set)
    headings: dict[int, Heading] = field(default_factory=dict)
    footnotes_seen: int = 0

    @property
    def body_size(self) -> float:
        """Font size of the body text.

        Returns:
            The body font size in points.
        """
        return self.body_style[1]


def dominant_style(lines: list[Line]) -> Style:
    """Return the (font, size) pair that covers the most characters.

    Args:
        lines: Lines to measure.

    Returns:
        The most common ``(font, size)``, or ``("", 0.0)`` for no lines.
    """
    counts: Counter[Style] = Counter()
    for line in lines:
        counts[line.style] += len(line.text)
    return counts.most_common(1)[0][0] if counts else ("", 0.0)


def furniture_key(text: str) -> str:
    """Normalise a running head for comparison across pages: lowercase, digits and spaces removed.

    Args:
        text: A line's text.

    Returns:
        The normalised key.
    """
    return re.sub(r"[\d\s]+", "", clean(text).lower())


def _edge_lines(page_lines: list[Line]) -> list[Line]:
    """Lines at the very top or very bottom of a page (within two lines of the extreme).

    Args:
        page_lines: All lines of one page.

    Returns:
        The lines near the top and bottom edges.
    """
    top = min(line.top for line in page_lines)
    bottom = max(line.top for line in page_lines)
    return [line for line in page_lines if line.top - top <= 2 * line.size or bottom - line.top <= 2 * line.size]


def mark_furniture(lines: list[Line]) -> None:
    """Mark page numbers and running heads/feet as furniture.

    Candidates are the lines nearest the top and bottom edge of each page, no bigger than body text (so a
    paper's title is never mistaken for the running head that repeats it). A candidate is furniture when it
    is just a number, or when the same text (ignoring digits) appears at an edge of at least three pages.

    Args:
        lines: Every line of the document; matching lines get ``role = FURNITURE``.
    """
    body_size = dominant_style(lines)[1]
    pages: dict[int, list[Line]] = {}
    for line in lines:
        pages.setdefault(line.page, []).append(line)
    candidates = [
        line for page_lines in pages.values() for line in _edge_lines(page_lines) if line.size <= body_size + 1
    ]
    seen_on: dict[str, set[int]] = {}
    for line in candidates:
        seen_on.setdefault(furniture_key(line.text), set()).add(line.page)
    for line in candidates:
        key = furniture_key(line.text)
        if re.fullmatch(r"[\divxlc]+", clean(line.text).lower()) or (key and len(seen_on[key]) >= 3):
            line.role = FURNITURE


def learn_heading_styles(lines: list[Line], body_style: Style) -> set[Style]:
    """Return the styles used by lines that read like standard headings, excluding the body style.

    Args:
        lines: Non-furniture lines.
        body_style: The body text style, never a heading style.

    Returns:
        The set of heading ``(font, size)`` styles.
    """
    styles = {line.style for line in lines if line.role != FURNITURE and KNOWN_HEADING.match(clean(line.text))}
    styles.discard(body_style)
    return styles


def is_heading(line: Line, classification: Classification) -> bool:
    """Return True when a line is a section heading: heading style, or a bold numbered subsection.

    Args:
        line: The line to test.
        classification: Supplies the body size and learned heading styles.

    Returns:
        Whether the line is a heading.
    """
    text = clean(line.text)
    if line.role == FURNITURE or len(text) > 120 or not re.search(r"[A-Za-z]", text):
        return False
    if line.style in classification.heading_styles:
        return not (len(text.split()) > 12 and text.endswith("."))
    stands_out = line.bold or line.size > classification.body_size + 0.5
    return stands_out and bool(SUBSECTION.match(text)) and len(text) < 100


def parse_heading(line: Line, appendix: bool = False) -> Heading:
    """Split a heading line into number ("3.2", or "A.1" in appendices), text and nesting level.

    Args:
        line: A heading line.
        appendix: Whether single-letter numbers ("B Proofs") are allowed.

    Returns:
        The parsed heading; ``number`` is None for unnumbered headings.
    """
    text = clean(line.text)
    match = (
        NUMBERED_HEADING.match(text)
        or APPENDIX_SUBHEADING.match(text)
        or (APPENDIX_HEADING.match(text) if appendix else None)
    )
    if match:
        number = match["number"]
        return Heading(line, match["heading"].strip(), number, number.count(".") + 1)
    return Heading(line, text, None, 1)


def find_title(lines: list[Line], stop: int) -> list[int]:
    """Return indexes of the title lines: the largest text in the top half of page one, before ``stop``.

    Args:
        lines: Lines in reading order.
        stop: Index of the first heading; the title comes before it.

    Returns:
        Indexes of the title lines, possibly empty.
    """
    candidates = [index for index in range(stop) if _title_candidate(lines[index])]
    if not candidates:
        return []
    biggest = max(lines[index].size for index in candidates)
    title = [index for index in candidates if abs(lines[index].size - biggest) < 0.5]
    return first_run(title)


def _title_candidate(line: Line) -> bool:
    """Return True for page-one, non-furniture lines in the top half of the page.

    Args:
        line: The line to test.

    Returns:
        Whether the line may be part of the title.
    """
    return line.page == 0 and line.role != FURNITURE and line.top < line.page_height / 2


def first_run(indexes: list[int]) -> list[int]:
    """Return the leading run of consecutive integers: [3, 4, 5, 9] -> [3, 4, 5].

    Used so that a large section number further down page one is not swallowed into the title.

    Args:
        indexes: Sorted indexes.

    Returns:
        The leading consecutive run (empty for empty input).
    """
    run = indexes[:1]
    for index in indexes[1:]:
        if index != run[-1] + 1:
            break
        run.append(index)
    return run


def _continues(first: str, second: str) -> bool:
    """Return True when ``second`` reads as the wrapped tail of heading ``first``.

    That is the case when the first line ends in a hyphen or a joining word, or the second starts lowercase.

    Args:
        first: Text of the first heading line.
        second: Text of the line after it.

    Returns:
        Whether the two lines form one heading.
    """
    first, second = clean(first), clean(second)
    joining = re.search(r"(-|\b(?:of|and|the|for|in|on|with|to|a|an|via|from|by|under))$", first, re.IGNORECASE)
    return bool(joining) or second[:1].islower()


def merge_wrapped_headings(lines: list[Line], indexes: list[int]) -> list[int]:
    """Fold a heading's wrapped second line into the first and return the surviving heading indexes.

    Two heading lines merge when they are adjacent in reading order, share a style and page, sit within a
    line and a half of each other, and the second carries no section number of its own.

    Args:
        lines: Lines in reading order. Merged lines are rewritten in place.
        indexes: Indexes of heading lines, ascending.

    Returns:
        The heading indexes that remain after merging.
    """
    kept: list[int] = []
    for index in indexes:
        if kept and kept[-1] == index - 1:
            first, second = lines[index - 1], lines[index]
            close = second.page == first.page and 0 < second.top - first.top < 1.5 * first.size
            if close and second.style == first.style and _continues(first.text, second.text):
                first.text = join_lines([first.text, second.text])
                second.role = FURNITURE  # absorbed; nothing else should use it
                continue
        kept.append(index)
    return kept


def _plausible_marker(text: str, footnotes_seen: int) -> bool:
    """Return True when text starts with a footnote marker that fits the running count.

    Numeric markers must not run ahead of the footnotes seen so far ("25" cannot follow footnote 1),
    which keeps numbered chart labels out.

    Args:
        text: Cleaned line text.
        footnotes_seen: How many footnotes have been found so far.

    Returns:
        Whether the text opens with a plausible footnote marker.
    """
    match = FOOTNOTE_MARK.match(text)
    if not match:
        return False
    number = re.match(r"\d+", text)
    return number is None or int(number[0]) <= footnotes_seen + 2


def _is_footnote(line: Line, previous: Line | None, classification: Classification) -> bool:
    """Return True for smaller-than-body text low on the page that starts or continues a footnote.

    A footnote starts with a plausible marker ("1", "∗", "†"), reads as prose and spans a good part of the
    column, which keeps figure labels and axis numbers out. Continuation lines must directly follow the
    previous footnote line.

    Args:
        line: The line to test.
        previous: The preceding non-furniture line, if any.
        classification: Supplies the body size and footnote count.

    Returns:
        Whether the line belongs to a footnote.
    """
    body_size = classification.body_size
    if line.size >= body_size - 0.75 or line.top < 0.6 * line.page_height:
        return False
    if previous is not None and previous.role == FOOTNOTE and previous.page == line.page:
        return 0 < line.top - previous.top < 1.8 * line.size or _starts_footnote(line, classification)
    return _starts_footnote(line, classification)


def _starts_footnote(line: Line, classification: Classification) -> bool:
    """Return True when a line opens a new footnote, counting it as seen.

    Args:
        line: The line to test.
        classification: Its ``footnotes_seen`` count is incremented on a match.

    Returns:
        Whether the line starts a footnote.
    """
    text = clean(line.text)
    wide = line.x1 - line.x0 > 0.25 * line.page_width
    if wide and _plausible_marker(text, classification.footnotes_seen) and prose_like(text):
        classification.footnotes_seen += 1
        return True
    return False


def prose_like(text: str) -> bool:
    """Return True for running text rather than figure labels: mostly letters, few one-character tokens.

    The first token is ignored, since footnotes begin with a one-character marker.

    Args:
        text: A line's text.

    Returns:
        Whether the text reads as prose.
    """
    words = text.split()[1:]
    letters = sum(char.isalpha() for char in text)
    single = sum(len(word) == 1 for word in words)
    return bool(words) and letters > 0.6 * len(text.replace(" ", "")) and single < 0.25 * len(words)


def body_role(line: Line, previous: Line | None, classification: Classification) -> str:
    """Classify a line inside a section: caption, footnote, body text or other (figure text, code).

    Args:
        line: The line to classify.
        previous: The preceding non-furniture line, if any.
        classification: Supplies the body size and footnote count.

    Returns:
        One of ``CAPTION``, ``FOOTNOTE``, ``BODY`` or ``OTHER``.
    """
    text = clean(line.text)
    if CAPTION_START.match(text):
        return CAPTION
    if previous is not None and previous.role == CAPTION and previous.box == line.box and previous.page == line.page:
        return CAPTION
    if _is_footnote(line, previous, classification):
        return FOOTNOTE
    if abs(line.size - classification.body_size) <= 1.5:
        return BODY
    return OTHER


def _region_after(heading: Heading) -> str:
    """Return which region a heading opens: abstract, keywords, references or an ordinary section.

    Args:
        heading: The heading that opens the region.

    Returns:
        One of ``ABSTRACT``, ``KEYWORDS``, ``REFERENCE`` or ``BODY``.
    """
    if ABSTRACT_HEADING.match(heading.text):
        return ABSTRACT
    if KEYWORDS_HEADING.match(heading.text):
        return KEYWORDS
    if REFERENCES_HEADING.search(heading.text) and heading.level == 1:
        return REFERENCE
    return BODY


def _role_in_region(line: Line, region: str, previous: Line | None, classification: Classification) -> str:
    """Return the role of a non-heading line given the region it sits in.

    Args:
        line: The line to classify.
        region: The current region (a role constant).
        previous: The preceding non-furniture line, if any.
        classification: The classification in progress.

    Returns:
        The line's role.
    """
    if region in (ABSTRACT, KEYWORDS, REFERENCE):
        return region
    if region == FRONT:
        return ABSTRACT if INLINE_ABSTRACT.match(clean(line.text)) else FRONT
    return body_role(line, previous, classification)


def find_headings(classification: Classification) -> set[int]:
    """Locate the title and the headings; fill ``classification.headings`` and return the title indexes.

    Once a References heading has been passed, single-letter numbers ("B Proofs") count as appendices.

    Args:
        classification: The classification in progress; its ``headings`` map is filled.

    Returns:
        Indexes of the title lines.
    """
    lines = classification.lines
    heading_indexes = [i for i, line in enumerate(lines) if is_heading(line, classification)]
    first_heading = heading_indexes[0] if heading_indexes else len(lines)
    title_indexes = set(find_title(lines, first_heading))
    heading_indexes = merge_wrapped_headings(lines, [i for i in heading_indexes if i not in title_indexes])
    appendix = False
    for index in heading_indexes:
        heading = parse_heading(lines[index], appendix)
        appendix = appendix or _region_after(heading) == REFERENCE
        classification.headings[index] = heading
    return title_indexes


def assign_roles(classification: Classification, title_indexes: set[int]) -> None:
    """Walk the lines in reading order, tracking the current region, and set every line's role.

    Args:
        classification: The classification whose lines get their roles.
        title_indexes: Indexes of the title lines.
    """
    region, previous = FRONT, None
    for index, line in enumerate(classification.lines):
        if line.role == FURNITURE:
            continue
        if index in title_indexes:
            line.role = TITLE
        elif index in classification.headings:
            line.role = HEADING
            region = _region_after(classification.headings[index])
        elif region == FRONT and previous is not None and previous.role == ABSTRACT:
            line.role = ABSTRACT  # an inline "Abstract—" paragraph continues until the first heading
        else:
            line.role = _role_in_region(line, region, previous, classification)
        previous = line


def classify(lines: list[Line]) -> Classification:
    """Assign ``line.role`` for every line (in reading order) and return the classification.

    Args:
        lines: Lines in reading order. Roles are written to each line.

    Returns:
        The classification: lines, styles and headings.
    """
    mark_furniture(lines)
    content = [line for line in lines if line.role != FURNITURE]
    body_style = dominant_style(content)
    classification = Classification(lines, body_style, learn_heading_styles(content, body_style))
    assign_roles(classification, find_headings(classification))
    return classification

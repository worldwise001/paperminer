"""Split a bibliography into entries, parse each entry, and count in-text citations.

Three bibliography layouts are recognised when splitting:

* labelled entries, "[12] ..." or "[Knu84] ..." (ACM, IEEE, USENIX, EPTCS);
* hanging indents, where continuation lines are indented (APA / author-year styles);
* otherwise, vertical gaps between entries.

Entry parsing recognises the common field orders:

* "Authors. 2007. Title. Venue." (ACM);
* "Authors (2016): Title. Venue." and "Surname, I. (1986). Title. Venue." (author-year);
* 'Authors, "Title," in Venue, 2018.' (IEEE);
* "Authors. Title. Venue, 2018." (USENIX and most others).
"""

import itertools
import re
from statistics import median

from paperminer.extract import Line
from paperminer.model import Reference
from paperminer.names import split_authors
from paperminer.text import clean, join_lines

LABEL = re.compile(r"^\[(?P<label>[A-Za-z+]*\d+[a-z]?)\]\s*")
DOI = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(?P<doi>10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)
URL = re.compile(r"(?:https?://|www\.)[^\s\"<>]+", re.IGNORECASE)
PAREN_YEAR = re.compile(r"\((?:[A-Za-z]+\.?\s+)?(?P<year>1[89]\d\d|20\d\d)[a-z]?\)")
BARE_YEAR = re.compile(r"(?<![–\-\d])\b(?P<year>1[89]\d\d|20\d\d)[a-z]?\b(?![–\-]\d)")
_SURNAME_INITIALS = r"[A-Z][^\s,.(]*(?:[\s-][A-Z][^\s,.(]*)*,\s*(?:[A-Z][a-z]?\.\s*-?\s*)+"
SURNAME_FIRST_LIST = re.compile(rf"^(?:(?:(?:and|AND|&)\s+)?{_SURNAME_INITIALS}(?:,\s*|\s+(?=and\b|AND\b|&)|\s*))+")
QUOTED_TITLE = re.compile(r"[“\"](?P<title>[^”\"]{4,}?)[,.]?[”\"]")
ABBREVIATIONS = {
    "al",
    "eds",
    "ed",
    "vol",
    "pp",
    "no",
    "jr",
    "st",
    "proc",
    "conf",
    "int",
    "intl",
    "j",
    "trans",
    "univ",
    "dept",
    "inc",
    "ltd",
    "co",
    "comput",
    "commun",
    "lang",
    "syst",
    "program",
    "sci",
    "tech",
    "rept",
    "edn",
    "e.g",
    "i.e",
    "vs",
    "nov",
    "dec",
    "jan",
    "feb",
    "mar",
    "apr",
    "jun",
    "jul",
    "aug",
    "sep",
    "sept",
    "oct",
}
NOISE = re.compile(
    r"\[online\]\.?|\[n\.\s?d\.\]\.?|available( at| online)?:?|retrieved [^.]*? from|accessed [^.]*\.", re.IGNORECASE
)


# --------------------------------------------------------------------------------------------- splitting


def _starts_by_label(lines: list[Line]) -> list[bool]:
    """Mark lines that begin with a bracketed label such as "[7]".

    Args:
        lines: Bibliography lines.

    Returns:
        One flag per line.
    """
    return [bool(LABEL.match(clean(line.text))) for line in lines]


def _column_key(line: Line) -> tuple[int, bool]:
    """Group lines by page and by which half of the page they start in.

    Args:
        line: A bibliography line.

    Returns:
        ``(page, starts_in_right_half)``.
    """
    return (line.page, line.x0 >= line.page_width / 2 - 2)


def _starts_by_indent(lines: list[Line]) -> list[bool] | None:
    """Mark lines flush with their column's left edge, if the bibliography uses hanging indents.

    Returns None when no column shows an indent, so the caller can fall back to vertical gaps.

    Args:
        lines: Bibliography lines (at least one).

    Returns:
        One flag per line, or None without hanging indents.
    """
    left_edge: dict[tuple[int, bool], float] = {}
    right_edge: dict[tuple[int, bool], float] = {}
    for line in lines:
        key = _column_key(line)
        left_edge[key] = min(left_edge.get(key, line.x0), line.x0)
        right_edge[key] = max(right_edge.get(key, line.x0), line.x0)
    if not any(right_edge[key] - left_edge[key] > 0.5 * lines[0].size for key in left_edge):
        return None
    return [line.x0 - left_edge[_column_key(line)] < 0.5 * line.size for line in lines]


def _starts_by_gap(lines: list[Line]) -> list[bool]:
    """Mark lines preceded by a larger-than-usual vertical gap (or starting a new page or column).

    Args:
        lines: Bibliography lines (at least one).

    Returns:
        One flag per line; the first is always True.
    """
    gaps = [b.top - a.top for a, b in itertools.pairwise(lines) if a.page == b.page and b.top > a.top]
    usual = median(gaps) if gaps else 0.0
    starts = [True]
    for previous, line in itertools.pairwise(lines):
        gap = line.top - previous.top
        starts.append(gap <= 0 or line.page != previous.page or gap > 1.25 * usual)
    return starts


def split_entries(lines: list[Line]) -> list[str]:
    """Split bibliography lines into one joined string per entry.

    Args:
        lines: Lines with the ``REFERENCE`` role, in reading order.

    Returns:
        The entries' text, in order.
    """
    if not lines:
        return []
    starts = _starts_by_label(lines)
    if sum(starts) < 2:
        starts = _starts_by_indent(lines) or _starts_by_gap(lines)
    labelled = sum(starts) >= 2 and starts == _starts_by_label(lines)
    if labelled:
        first = starts.index(True)
        lines, starts = lines[first:], starts[first:]  # text before the first label is not an entry
    entries: list[list[str]] = []
    for line, start in zip(lines, starts, strict=False):
        if start or not entries:
            entries.append([])
        entries[-1].append(line.text)
    return [join_lines(entry) for entry in entries]


# ----------------------------------------------------------------------------------------------- parsing


def _ends_segment(text: str, start: int, stop: int) -> bool:
    """Return True when the period at ``stop`` really ends a segment.

    It does not after an initial ("J."), a known abbreviation ("Proc."), dotted initials ("G.K.M."),
    or inside parentheses ("(2nd. ed.)").

    Args:
        text: The whole entry.
        start: Where the current segment began.
        stop: Position of the period.

    Returns:
        Whether to split at ``stop``.
    """
    chunk = text[start:stop]
    word = re.split(r"\s", chunk)[-1]
    if (len(word) == 1 and word.isupper()) or word.lower() in ABBREVIATIONS:
        return False
    if re.fullmatch(r"(?:\w\.)+\w", word) or re.fullmatch(r"\d+(st|nd|rd|th)", word):
        return False
    return chunk.count("(") <= chunk.count(")")


def sentences(text: str) -> list[str]:
    """Split a reference into period-terminated segments, skipping initials and abbreviations.

    Segments that contain no letters at all (", 2013.") are dropped.

    Args:
        text: One bibliography entry.

    Returns:
        The segments, each keeping its final period.
    """
    segments: list[str] = []
    start = 0
    for match in re.finditer(r"[.?!]\s+", text):
        if _ends_segment(text, start, match.start()):
            segments.append(text[start : match.start() + 1].strip())
            start = match.end()
    segments.append(text[start:].strip())
    return [segment for segment in segments if re.search(r"[A-Za-z]", segment)]


def _strip(segment: str | None) -> str | None:
    """Trim punctuation and an "In:" prefix from a field; return None when nothing is left.

    Args:
        segment: A raw field, or None.

    Returns:
        The cleaned field, or None.
    """
    if segment is None:
        return None
    segment = re.sub(r"^(in:?\s+)", "", segment.strip(" .,:;"), flags=re.IGNORECASE).strip(" .,:;")
    return segment or None


def find_year(text: str) -> int | None:
    """Return the publication year: a parenthesised year if present, else the last bare year.

    Years that are part of a page range ("1838–1853") are ignored.

    Args:
        text: Entry text.

    Returns:
        The year, or None.
    """
    paren = PAREN_YEAR.search(text)
    if paren:
        return int(paren["year"])
    years = [int(match["year"]) for match in BARE_YEAR.finditer(text)]
    return years[-1] if years else None


def surname_first_prefix(body: str) -> tuple[str, str] | None:
    """Split "SURNAME, I., SURNAME, I. J., AND SURNAME, I. Rest" into (authors, rest).

    Recognises author lists written surname-first with initials (USENIX, APA). Returns None when the
    entry does not start that way.

    Args:
        body: Entry text without its label.

    Returns:
        ``(authors, rest)``, or None.
    """
    match = SURNAME_FIRST_LIST.match(body)
    if not match or not match.group(0).strip():
        return None
    return match.group(0).strip(" ,"), body[match.end() :].strip()


Fields = tuple[str, str | None, str | None, int | None]


def _fields_after_authors(authors: str, rest: str) -> Fields:
    """Fields when the authors are already known: an optional "(year)", then title, then venue.

    Args:
        authors: The author list text.
        rest: Everything after it.

    Returns:
        ``(authors, title, venue, year)``.
    """
    rest = re.sub(r"^et al\.?,?\s*", "", rest, flags=re.IGNORECASE)
    year_match = re.match(r"^\(?((?:1[89]|20)\d\d)[a-z]?\)?[.:,]?\s*", rest)
    year = int(year_match[1]) if year_match else None
    parts = sentences(rest[year_match.end() :] if year_match else rest)
    title = parts[0] if parts else None
    return authors, title, " ".join(parts[1:]) or None, year or find_year(rest)


def _fields_by_sentence(body: str) -> Fields:
    """Fields for "Authors. 2007. Title. Venue." (ACM), "Authors: Title." and "Authors. Title. Venue." entries.

    An entry with a single segment (typical for web resources) is all title.

    Args:
        body: Entry text without label, URLs or DOI.

    Returns:
        ``(authors, title, venue, year)``.
    """
    parts = sentences(body)
    if len(parts) >= 3 and re.fullmatch(r"(1[89]\d\d|20\d\d)[a-z]?\.?", parts[1]):
        return parts[0], parts[2], " ".join(parts[3:]) or None, int(parts[1][:4])
    colon = _colon_authors(parts)
    if colon:
        return colon[0], colon[1], " ".join(parts[1:]) or None, find_year(body)
    if len(parts) < 2:
        return "", parts[0] if parts else None, None, find_year(body)
    return parts[0], parts[1], " ".join(parts[2:]) or None, find_year(body)


def _colon_authors(parts: list[str]) -> tuple[str, str] | None:
    """Split a first segment like "Aaron Moss: Egg." into ("Aaron Moss", "Egg."), if it names people.

    Args:
        parts: The entry's segments.

    Returns:
        ``(authors, title)``, or None.
    """
    if not parts or ": " not in parts[0]:
        return None
    who, _, what = parts[0].partition(": ")
    return (who, what) if split_authors(who) and len(who.split()) <= 12 else None


def _fields(body: str) -> Fields:
    """Pick the field layout that matches an entry and return (authors, title, venue, year).

    Args:
        body: Entry text without label, URLs or DOI.

    Returns:
        ``(authors, title, venue, year)``.
    """
    prefix = surname_first_prefix(body)
    if prefix:
        return _fields_after_authors(*prefix)
    paren_year = PAREN_YEAR.search(body)
    segments = sentences(body)
    early = " ".join(segments[:2])
    if paren_year and paren_year[0] in early and len(early) >= paren_year.start():
        return _fields_after_authors(body[: paren_year.start()], body[paren_year.start() :])
    quoted = QUOTED_TITLE.search(body)
    if quoted:
        return body[: quoted.start()], quoted["title"], body[quoted.end() :] or None, find_year(body)
    return _fields_by_sentence(body)


def parse_reference(raw: str) -> Reference:
    """Parse one bibliography entry into a Reference. Unrecognised fields are left empty.

    Args:
        raw: The entry text, label included.

    Returns:
        The parsed reference.
    """
    raw = clean(raw)
    label_match = LABEL.match(raw)
    label = label_match["label"] if label_match else None
    body = raw[label_match.end() :] if label_match else raw

    doi_match = DOI.search(body)
    doi = doi_match["doi"].rstrip(".,;)") if doi_match else None
    urls = [url.rstrip(".,;)") for url in URL.findall(body) if "doi.org" not in url.lower()]
    body = clean(NOISE.sub("", URL.sub("", DOI.sub("", body))))
    authors, title, venue, year = _fields(body)
    return Reference(
        raw=raw,
        label=label,
        authors=split_authors(authors),
        title=_strip(title),
        venue=_strip(venue),
        year=year,
        doi=doi,
        url=urls[0] if urls else None,
    )


# ------------------------------------------------------------------------------------- in-text citations


def _expand(part: str) -> list[str]:
    """Expand a citation label or numeric range: "3–5" -> ["3", "4", "5"].

    Args:
        part: One comma-separated piece of a citation marker.

    Returns:
        The labels it stands for.
    """
    match = re.fullmatch(r"(\d+)\s*[–-]\s*(\d+)", part)
    if match and int(match[2]) - int(match[1]) < 50:
        return [str(number) for number in range(int(match[1]), int(match[2]) + 1)]
    return [part]


def count_citations(references: list[Reference], body: str) -> None:
    """Fill ``Reference.cited`` by scanning body text for "[3, 5–7]" markers or "Surname (1975)" mentions.

    Args:
        references: Parsed references; their ``cited`` counts are updated.
        body: Body text of all sections.
    """
    labelled = {reference.label: reference for reference in references if reference.label}
    if labelled:
        for label in cited_labels(body):
            if label in labelled:
                labelled[label].cited += 1
        return
    for reference in references:
        if reference.authors and reference.year:
            surname = re.escape(reference.authors[0].split()[-1])
            pattern = rf"{surname}(?:\s+et\s+al\.?|\s+(?:and|&)\s+\w+)?,?\s*\(?{reference.year}"
            reference.cited = len(re.findall(pattern, body))


def cited_labels(body: str) -> list[str]:
    """Return every label cited in bracket markers, ranges expanded: "[1, 3-4]" -> ["1", "3", "4"].

    Args:
        body: Body text.

    Returns:
        Labels, one per citation, in order.
    """
    return [
        label
        for group in re.findall(r"\[([^\[\]]{1,60})\]", body)
        for part in re.split(r"[,;]\s*", group)
        for label in _expand(part.strip())
    ]

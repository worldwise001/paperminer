"""Splitting author lists into individual names, for both title blocks and bibliography entries."""

import re

PARTICLES = {"van", "von", "de", "der", "den", "da", "di", "del", "della", "la", "le", "du", "bin", "al", "y", "dos"}
AFFILIATION_WORDS = re.compile(
    r"\b(univ|universit|institut|department|dept|school|college|laborator|lab\b|labs\b|inc\b|corp|"
    r"research|center|centre|group|consortium|foundation|faculty|academy|technolog|company|ltd)",
    re.IGNORECASE,
)
# Footnote and affiliation markers glued to names: "Cao1,2", "Trovato‡", "Smith*".
MARKERS = re.compile(r"(?<=[^\W\d_])[\d∗*†‡§¶♯]+(?:,[\d∗*†‡§¶♯]+)*")
SYMBOLS = re.compile(r"[∗*†‡§¶♯]")
INITIALS = re.compile(r"^(?:[A-Z][a-z]?\.\s*-?)+$")


def looks_like_initials(text: str) -> bool:
    """Return True for given-name initials such as "G. H." or "J.-P.".

    Args:
        text: Candidate text.

    Returns:
        Whether the text is only initials.
    """
    return bool(INITIALS.match(text.replace(" ", "")))


def looks_like_given(text: str) -> bool:
    """Return True when text could be a given name or initials: one to three capitalised tokens.

    Args:
        text: Candidate text.

    Returns:
        Whether the text could be a given name.
    """
    tokens = text.split()
    return 0 < len(tokens) <= 3 and all(token[:1].isupper() for token in tokens)


def looks_like_name(text: str) -> bool:
    """Return True when text plausibly is a person's name.

    A name has one to five words, no digits or email addresses, no affiliation vocabulary, and every word
    is capitalised, an initial, or a known surname particle ("van", "de", ...).

    Args:
        text: Candidate text.

    Returns:
        Whether the text looks like a name.
    """
    words = text.split()
    if not 1 <= len(words) <= 5 or re.search(r"[\d@/:]", text) or AFFILIATION_WORDS.search(text):
        return False
    return all(word[:1].isupper() or word.lower() in PARTICLES for word in words)


def strip_markers(text: str) -> str:
    """Remove affiliation superscripts and footnote symbols attached to names.

    Args:
        text: Text from a title block or reference.

    Returns:
        The text without markers.
    """
    return SYMBOLS.sub("", MARKERS.sub("", text))


def _pair_surname_first(parts: list[str]) -> list[str]:
    """Turn ["Hardy", "G. H.", "Wright", "E. M."] into ["G. H. Hardy", "E. M. Wright"].

    A part of up to three words followed by initials, or a one-word part followed by the only other part
    (a given name), is read as "Surname, Given"; anything else is kept as a complete name.

    Args:
        parts: Comma-separated pieces of one author group.

    Returns:
        Names in "Given Surname" order.
    """
    names: list[str] = []
    index = 0
    while index < len(parts):
        part = parts[index]
        following = parts[index + 1] if index + 1 < len(parts) else ""
        words = len(part.split())
        pair = bool(following) and (
            (words <= 3 and looks_like_initials(following))
            or (words == 1 and len(parts) == 2 and looks_like_given(following))
        )
        if pair:
            names.append(f"{following} {part}")
            index += 2
        else:
            names.append(part)
            index += 1
    return names


def _tidy_part(part: str) -> str:
    """Trim a name fragment, keeping the period of a trailing initial ("S. A." stays "S. A.").

    Args:
        part: One comma-separated piece.

    Returns:
        The trimmed piece.
    """
    part = part.strip(" ;")
    if part.endswith(".") and not re.search(r"(?:^|[\s.-])[A-Z][a-z]?\.$", part):
        part = part[:-1]
    return part


def _title_case(name: str) -> str:
    """Rewrite ALL-CAPS surnames ("ZHANG") in title case, leaving initials alone.

    Args:
        name: A name.

    Returns:
        The name with all-caps words title-cased.
    """
    return " ".join(
        word.title() if len(word) > 1 and word.replace("-", "").isalpha() and word.isupper() else word
        for word in name.split()
    )


def split_authors(text: str, surname_first: bool = True) -> list[str]:
    """Split an author list into names, handling "A, B, and C", "A & B" and "Surname, I." styles.

    Editor markers, "et al." and affiliation superscripts are removed. Only name-like results are kept.
    Set ``surname_first=False`` for title blocks, where "Dublin, Ohio" must not become a name.

    Args:
        text: The author list.
        surname_first: Whether "Surname, Given" pairs may occur.

    Returns:
        Names in "Given Surname" order, in their original order.
    """
    text = strip_markers(text)
    text = re.sub(r"\(eds?\.?\)|\beds?\.(?=\s|$)|\bet al\.?", "", text, flags=re.IGNORECASE)
    text = text.strip(" ,;:")
    names: list[str] = []
    for group in re.split(r",?\s+(?:and|AND|&)\s+", text):
        parts = [_tidy_part(part) for part in group.split(",")]
        parts = [part for part in parts if part]
        names.extend(_pair_surname_first(parts) if surname_first else parts)
    names = [_title_case(re.sub(r"\s+", " ", name).strip()) for name in names]
    return [name for name in names if looks_like_name(name)]

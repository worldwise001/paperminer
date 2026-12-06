"""Small text helpers shared by the classifier and the reference parser."""

import re
import unicodedata
from collections.abc import Iterable

LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl"}
SPACING_ACCENTS = {"¨": "\u0308", "´": "\u0301", "`": "\u0300", "ˆ": "\u0302", "˜": "\u0303", "¸": "\u0327"}
SPACING_ACCENT = re.compile(r"\s?([" + "".join(SPACING_ACCENTS) + r"])\s?([A-Za-z])")
URL_TAIL = re.compile(r"(https?://|doi\.org/|doi:|www\.)\S*$", re.IGNORECASE)


def clean(text: str) -> str:
    """Normalise ligatures, LaTeX-style spacing accents and unicode forms, and collapse whitespace.

    TeX fonts often emit an accent as a separate spacing character before its letter ("D¨om¨osi");
    those are folded into the letter ("Dömösi").

    Args:
        text: Raw text from the PDF.

    Returns:
        The cleaned text.
    """
    for ligature, letters in LIGATURES.items():
        text = text.replace(ligature, letters)
    text = SPACING_ACCENT.sub(lambda match: match[2] + SPACING_ACCENTS[match[1]], text)
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", text).strip()


def _joins_without_space(previous: str, following: str) -> bool:
    """Return True when a line break inside a URL or DOI should not become a space.

    Args:
        previous: Text so far.
        following: The next line.

    Returns:
        Whether to join without a space.
    """
    tail = URL_TAIL.search(previous)
    return bool(tail) and previous[-1:] in "/.-_?=&#:" and bool(following) and not following[0].isspace()


def join_lines(lines: Iterable[str]) -> str:
    """Join wrapped lines into running text.

    A trailing hyphen between two lowercase (or two ALL-CAPS) words is treated as a line-break hyphen and
    removed ("inno-" + "vations" -> "innovations"); URLs and DOIs broken across lines are rejoined without a space.

    Args:
        lines: The wrapped lines.

    Returns:
        One string of running text.
    """
    result = ""
    for raw in lines:
        line = clean(raw)
        if not line:
            continue
        if not result:
            result = line
        elif (re.search(r"[a-z]-$", result) and line[0].islower()) or (
            re.search(r"[A-Z]{2}-$", result) and line[:2].isupper()
        ):
            result = result[:-1] + line
        elif _joins_without_space(result, line):
            result += line
        else:
            result += " " + line
    return result


def normalize_for_match(text: str) -> str:
    """Return a lowercase alphanumeric-only form of text, for comparing titles across papers.

    Args:
        text: A title or other text.

    Returns:
        The normalised form.
    """
    text = unicodedata.normalize("NFKD", clean(text))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

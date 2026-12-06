"""Turn a PDF into a flat list of text lines with the layout features the classifier needs.

This only uses pdfminer.six's public layout output (LTTextBoxHorizontal / LTTextLineHorizontal / LTChar),
so it does not depend on pdfminer internals that change between releases.
"""

from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from io import IOBase
from pathlib import Path

from pdfminer.high_level import extract_pages
from pdfminer.layout import LAParams, LTChar, LTPage, LTTextBoxHorizontal, LTTextLineHorizontal

PdfSource = str | Path | IOBase
Style = tuple[str, float]  # (font name, size)

BOLD_MARKERS = ("bold", "black", "heavy", "semibold", "medi", ".b", "-b", "cmbx", "nimbussanl-bold")


@dataclass
class Line:
    """One visual line of text with its position, dominant font and the role assigned by the classifier.

    Coordinates are pdfminer's: points from the bottom-left corner of the page.
    """

    page: int  # 0-based
    box: int  # pdfminer text box id within the page
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    font: str
    size: float
    page_width: float
    page_height: float
    role: str = field(default="", compare=False)

    @property
    def bold(self) -> bool:
        """Whether the line's dominant font looks bold, judged from the font name.

        Returns:
            True when the font name contains a bold marker.
        """
        name = self.font.lower()
        return any(marker in name for marker in BOLD_MARKERS)

    @property
    def style(self) -> Style:
        """The (font name, size) pair used to compare lines' typography.

        Returns:
            ``(font, size)``.
        """
        return (self.font, self.size)

    @property
    def top(self) -> float:
        """Distance from the top of the page (pdfminer's y axis points up).

        Returns:
            Points from the top edge to the top of the line.
        """
        return self.page_height - self.y1


def _dominant_style(line: LTTextLineHorizontal) -> Style:
    """Return the (font, size) pair used by most non-blank characters of a line.

    Args:
        line: A pdfminer text line.

    Returns:
        The dominant style, or ``("", 0.0)`` for a line with no visible characters.
    """
    counts: Counter[Style] = Counter()
    for char in line:
        if isinstance(char, LTChar) and char.get_text().strip():
            counts[(str(char.fontname), round(float(char.size), 1))] += 1
    if not counts:
        return ("", 0.0)
    return counts.most_common(1)[0][0]


def _iter_lines(page: LTPage, page_no: int) -> Iterator[Line]:
    """Yield the non-empty horizontal text lines of one laid-out page.

    Args:
        page: A page laid out by pdfminer.
        page_no: The 0-based page number.

    Yields:
        Line records for the page, in pdfminer's box order.
    """
    for box_no, element in enumerate(page):
        if not isinstance(element, LTTextBoxHorizontal):
            continue
        for item in element:
            if not isinstance(item, LTTextLineHorizontal):
                continue
            text = item.get_text().strip()
            if not text:
                continue
            font, size = _dominant_style(item)
            yield Line(
                page=page_no,
                box=box_no,
                x0=item.x0,
                y0=item.y0,
                x1=item.x1,
                y1=item.y1,
                text=text,
                font=font,
                size=size,
                page_width=page.width,
                page_height=page.height,
            )


def extract_lines(source: PdfSource, laparams: LAParams | None = None) -> list[Line]:
    """Return every horizontal text line in reading order (as pdfminer orders boxes).

    Args:
        source: Path or binary file object of the PDF.
        laparams: pdfminer layout parameters; defaults to ``LAParams()``.

    Returns:
        Every line of the document.
    """
    if laparams is None:
        laparams = LAParams()
    lines: list[Line] = []
    for page_no, page in enumerate(extract_pages(source, laparams=laparams)):
        lines.extend(_iter_lines(page, page_no))
    return lines

"""Shared fixtures: synthetic papers drawn with reportlab, and a factory for hand-built Line objects.

The synthetic PDFs keep the test suite free of third-party papers while still exercising the full
pdfminer -> layout -> classify -> assemble pipeline.
"""

from collections.abc import Callable
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from paperminer.extract import Line

WIDTH, HEIGHT = letter
LOREM = (
    "Structured documents carry more meaning than their text alone. Readers rely on headings, captions and "
    "references to navigate an argument, and software that ignores layout loses that guidance. "
)


class Page:
    """A cursor over one reportlab page that writes wrapped text top to bottom within a column."""

    def __init__(self, canvas: Canvas, left: float = 72, width: float = WIDTH - 144, top: float = 72) -> None:
        """Start writing at ``top`` points below the page's top edge, in a column at ``left`` of ``width``."""
        self.canvas, self.left, self.width, self.y = canvas, left, width, HEIGHT - top

    def text(
        self,
        text: str,
        font: str = "Times-Roman",
        size: float = 10,
        indent: float = 0,
        hanging: float = 0,
        gap: float = 0,
    ) -> None:
        """Write wrapped text; ``indent`` shifts the first line, ``hanging`` the following ones."""
        self.y -= gap
        self.canvas.setFont(font, size)
        for number, line in enumerate(simpleSplit(text, font, size, self.width - max(indent, hanging))):
            self.canvas.drawString(self.left + (indent if number == 0 else hanging), self.y, line)
            self.y -= size * 1.25


def _furniture(canvas: Canvas, page: int) -> None:
    """Draw a running head and a page number, as journals do."""
    canvas.setFont("Times-Italic", 8)
    canvas.drawString(72, HEIGHT - 40, "Proceedings of the Synthetic Workshop")
    canvas.setFont("Times-Roman", 9)
    canvas.drawString(WIDTH / 2, 30, str(page))


def build_numbered_paper(path: Path) -> Path:
    """Draw a one-column paper with an Abstract heading, numbered sections and [n]-labelled references."""
    canvas = Canvas(str(path), pagesize=letter)
    page = Page(canvas)
    page.text("A Synthetic Study of Layout Recovery", "Times-Bold", 18)
    page.text("Ada Lovelace1, Alan Turing2, and Grace Hopper1", "Times-Roman", 12, gap=8)
    page.text("1University of Analytical Engines, London", "Times-Italic", 10)
    page.text("2Institute for Computable Numbers, Manchester", "Times-Italic", 10)
    page.text("Abstract", "Times-Bold", 12, gap=14)
    page.text(LOREM * 2, gap=4)
    page.text("1 Introduction", "Times-Bold", 12, gap=14)
    page.text(LOREM * 3 + "Prior work [1] and later surveys [2, 3] motivate this study.", gap=4)
    page.text("Figure 1: The pipeline from PDF to structure.", "Times-Roman", 9, gap=8)
    page.text(LOREM * 2, indent=10, gap=6)
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(72, 70, "1 This footnote explains a detail that does not belong in the running text.")
    _furniture(canvas, 1)
    canvas.showPage()

    page = Page(canvas)
    page.text("2 Method", "Times-Bold", 12)
    page.text(LOREM * 3 + "We follow the approach of [1].", gap=4)
    page.text("2.1 Details of the Method", "Times-Bold", 10, gap=12)
    page.text(LOREM * 2, gap=4)
    page.text("3 Conclusion", "Times-Bold", 12, gap=14)
    page.text(LOREM, gap=4)
    _furniture(canvas, 2)
    canvas.showPage()

    page = Page(canvas)
    page.text("References", "Times-Bold", 12)
    page.text(
        "[1] Charles Babbage and Ada Lovelace. 1843. Sketch of the Analytical Engine. Scientific "
        "Memoirs 3, 666-731. https://doi.org/10.5555/123456.789",
        size=8,
        hanging=14,
        gap=6,
    )
    page.text(
        '[2] A. M. Turing, "On computable numbers, with an application to the '
        'Entscheidungsproblem," in Proc. London Math. Soc., 1936.',
        size=8,
        hanging=14,
        gap=2,
    )
    page.text(
        "[3] Grace Hopper. The education of a computer. In Proceedings of the ACM National Meeting, "
        "1952. http://example.org/hopper",
        size=8,
        hanging=14,
        gap=2,
    )
    _furniture(canvas, 3)
    canvas.showPage()
    canvas.save()
    return path


def build_two_column_paper(path: Path) -> Path:
    """Draw a two-column paper with no Abstract heading and author-year, hanging-indent references."""
    canvas = Canvas(str(path), pagesize=letter)
    column = (WIDTH - 144 - 18) / 2
    for number in range(1, 4):
        top = 72
        if number == 1:
            full = Page(canvas)
            full.text("Columns and Citations", "Helvetica-Bold", 18)
            full.text("Barbara Liskov", "Helvetica", 12, gap=8)
            full.text("Laboratory for Computer Science", "Helvetica", 9)
            full.text(LOREM * 2, size=9.5, gap=12)
            top = HEIGHT - full.y + 24
        left, right = Page(canvas, 72, column, top), Page(canvas, 72 + column + 18, column, top)
        if number == 1:
            left.text("1 Introduction", "Helvetica-Bold", 12)
            left.text(LOREM * 2 + "As argued by Dijkstra (1968) and later (Hoare, 1969), structure matters.", gap=4)
            right.text(LOREM * 3, gap=0)
        elif number == 2:
            left.text("2 Discussion", "Helvetica-Bold", 12)
            left.text(LOREM * 4 + "Hoare (1969) disagrees.", gap=4)
            right.text("3 Related Work", "Helvetica-Bold", 12)
            right.text(LOREM * 2, gap=4)
        else:
            left.text("References", "Helvetica-Bold", 12)
            for entry in (
                "Dijkstra, E. W. (1968). Go to statement considered harmful. Communications of the ACM, "
                "11(3), 147-148.",
                "Hoare, C. A. R. (1969). An axiomatic basis for computer programming. Communications of "
                "the ACM, 12(10), 576-580.",
            ):
                left.text(entry, size=9, hanging=12, gap=3)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(WIDTH / 2, 30, str(number))
        canvas.showPage()
    canvas.save()
    return path


@pytest.fixture(scope="session")
def numbered_pdf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Path to the generated one-column, numbered-reference paper."""
    return build_numbered_paper(tmp_path_factory.mktemp("pdf") / "numbered.pdf")


@pytest.fixture(scope="session")
def two_column_pdf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Path to the generated two-column, author-year paper."""
    return build_two_column_paper(tmp_path_factory.mktemp("pdf") / "two_column.pdf")


@pytest.fixture
def make_line() -> Callable[..., Line]:
    """Return a factory for Line objects positioned by their distance from the top of a letter-size page."""

    def factory(
        text: str,
        top: float = 100,
        x0: float = 72,
        x1: float = 0,
        size: float = 10,
        font: str = "Times-Roman",
        page: int = 0,
        box: int = 0,
    ) -> Line:
        y1 = HEIGHT - top
        return Line(
            page=page,
            box=box,
            x0=x0,
            y0=y1 - size,
            x1=x1 or x0 + 5 * len(text),
            y1=y1,
            text=text,
            font=font,
            size=size,
            page_width=WIDTH,
            page_height=HEIGHT,
        )

    return factory


def texts(lines: list[Line]) -> list[str]:
    """Return the text of each line, for compact assertions."""
    return [line.text for line in lines]

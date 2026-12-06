"""End-to-end tests: generated PDFs through extract -> layout -> classify -> assemble."""

import io
from pathlib import Path

from paperminer import parse


def test_numbered_paper_front_matter(numbered_pdf: Path) -> None:
    paper = parse(numbered_pdf)
    assert paper.title == "A Synthetic Study of Layout Recovery"
    assert paper.authors == ["Ada Lovelace", "Alan Turing", "Grace Hopper"]
    assert paper.abstract and paper.abstract.startswith("Structured documents carry")
    assert paper.pages == 3


def test_numbered_paper_sections(numbered_pdf: Path) -> None:
    paper = parse(numbered_pdf)
    outline = [(s.number, s.level, s.heading) for s in paper.sections]
    assert outline == [
        ("1", 1, "Introduction"),
        ("2", 1, "Method"),
        ("2.1", 2, "Details of the Method"),
        ("3", 1, "Conclusion"),
    ]
    assert len(paper.sections[0].paragraphs) == 2  # the indented paragraph after the figure starts anew
    assert "Proceedings of the Synthetic Workshop" not in paper.to_json()  # running head removed


def test_numbered_paper_extras(numbered_pdf: Path) -> None:
    paper = parse(numbered_pdf)
    assert paper.captions == ["Figure 1: The pipeline from PDF to structure."]
    assert paper.footnotes == ["1 This footnote explains a detail that does not belong in the running text."]


def test_numbered_paper_references(numbered_pdf: Path) -> None:
    references = parse(numbered_pdf).references
    assert [r.label for r in references] == ["1", "2", "3"]
    first, second, third = references
    assert first.authors == ["Charles Babbage", "Ada Lovelace"]
    assert (first.title, first.year, first.doi) == ("Sketch of the Analytical Engine", 1843, "10.5555/123456.789")
    assert second.title == "On computable numbers, with an application to the Entscheidungsproblem"
    assert third.url == "http://example.org/hopper"
    assert [r.cited for r in references] == [2, 1, 1]


def test_two_column_paper(two_column_pdf: Path) -> None:
    paper = parse(two_column_pdf)
    assert paper.title == "Columns and Citations"
    assert paper.authors == ["Barbara Liskov"]
    assert paper.abstract and paper.abstract.startswith("Structured documents")  # untitled abstract
    assert [s.heading for s in paper.sections] == ["Introduction", "Discussion", "Related Work"]
    # The left column is read before the right one, so the citation sentence precedes the next column.
    intro = paper.sections[0].text
    assert intro.index("structure matters") < intro.rindex("Structured documents")


def test_two_column_author_year_references(two_column_pdf: Path) -> None:
    dijkstra, hoare = parse(two_column_pdf).references
    assert dijkstra.authors == ["E. W. Dijkstra"] and dijkstra.year == 1968
    assert dijkstra.title == "Go to statement considered harmful"
    assert hoare.authors == ["C. A. R. Hoare"] and hoare.venue == "Communications of the ACM, 12(10), 576-580"
    assert (dijkstra.cited, hoare.cited) == (1, 2)


def test_parse_accepts_file_objects(numbered_pdf: Path) -> None:
    with open(numbered_pdf, "rb") as handle:
        assert parse(io.BytesIO(handle.read())).title == "A Synthetic Study of Layout Recovery"

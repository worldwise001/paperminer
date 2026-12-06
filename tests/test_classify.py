"""Unit tests for line classification helpers."""

from collections.abc import Callable

from paperminer import classify as roles
from paperminer.classify import (
    Classification,
    _continues,
    body_role,
    classify,
    dominant_style,
    furniture_key,
    is_heading,
    mark_furniture,
    merge_wrapped_headings,
    parse_heading,
    prose_like,
)
from paperminer.extract import Line


def test_dominant_style_weights_by_characters(make_line: Callable[..., Line]) -> None:
    lines = [make_line("short", size=12), make_line("a much longer body line", size=10)]
    assert dominant_style(lines) == ("Times-Roman", 10)
    assert dominant_style([]) == ("", 0.0)


def test_furniture(make_line: Callable[..., Line]) -> None:
    lines = []
    for page in range(3):
        lines += [
            make_line("Journal of Things, Vol. 3", top=30, page=page, size=8),
            make_line("body text " * 5, top=300, page=page),
            make_line(str(page + 1), top=760, page=page, size=9),
            make_line("A Big Title Repeated", top=30, page=page, size=20)
            if page == 0
            else make_line("A Big Title Repeated", top=760, page=page, size=8),
        ]
    mark_furniture(lines)
    marked = {(line.page, line.text) for line in lines if line.role == roles.FURNITURE}
    assert (0, "Journal of Things, Vol. 3") in marked and (2, "3") in marked
    assert (0, "A Big Title Repeated") not in marked  # too big to be a running head
    assert all(line.role == "" for line in lines if line.text.startswith("body"))
    assert furniture_key("Page 12 of  Things") == "pageofthings"


def test_headings(make_line: Callable[..., Line]) -> None:
    classification = Classification([], ("Times-Roman", 10), {("Times-Bold", 12)})
    assert is_heading(make_line("3 Results", font="Times-Bold", size=12), classification)
    assert is_heading(make_line("3.2 Ablation Study", font="Times-Bold", size=10), classification)
    assert not is_heading(make_line("3.2 is a number", size=10), classification)
    long_sentence = "This bold line is a long sentence that happens to be set in the heading style of the paper."
    assert not is_heading(make_line(long_sentence, font="Times-Bold", size=12), classification)

    heading = parse_heading(make_line("3.2 Ablation Study"))
    assert (heading.number, heading.text, heading.level) == ("3.2", "Ablation Study", 2)
    assert parse_heading(make_line("B Proofs"), appendix=True).number == "B"
    assert parse_heading(make_line("B Proofs")).number is None
    assert parse_heading(make_line("A.1 Lemmas")).number == "A.1"


def test_wrapped_headings(make_line: Callable[..., Line]) -> None:
    lines = [
        make_line("A The Algorithm of Recon-", font="Times-Bold", size=12, top=100),
        make_line("naissance", font="Times-Bold", size=12, top=114),
        make_line("A.1 Introduction", font="Times-Bold", size=12, top=128),
    ]
    assert merge_wrapped_headings(lines, [0, 1, 2]) == [0, 2]
    assert lines[0].text == "A The Algorithm of Reconnaissance"
    assert _continues("Attacks on the", "Control Plane") and not _continues("Results", "Discussion")


def test_body_roles(make_line: Callable[..., Line]) -> None:
    classification = Classification([], ("Times-Roman", 10))
    caption = make_line("Table 2: Results.", box=4)
    caption.role = roles.CAPTION
    assert body_role(caption, None, classification) == roles.CAPTION
    assert body_role(make_line("more caption text", box=4), caption, classification) == roles.CAPTION
    note = make_line("1 A footnote with enough words in it.", top=700, size=8, x1=400)
    assert body_role(note, None, classification) == roles.FOOTNOTE
    note.role = roles.FOOTNOTE
    assert body_role(make_line("continued footnote text", top=709, size=8), note, classification) == roles.FOOTNOTE
    assert (
        body_role(make_line("25 Recursive JSON s ( e m 15 i", top=700, size=8, x1=400), None, classification)
        == roles.OTHER
    )
    assert body_role(make_line("tiny axis label", size=5), None, classification) == roles.OTHER
    assert body_role(make_line("ordinary text"), None, classification) == roles.BODY
    assert prose_like("A sentence of real words.") and not prose_like("0 500 1000 1500")


def test_classify_regions(make_line: Callable[..., Line]) -> None:
    lines = [
        make_line("Big Title", size=18, top=60),
        make_line("Abstract—We do things in this paper.", top=120),
        make_line("and continue the abstract here.", top=132),
        make_line("Keywords", font="Times-Bold", size=12, top=160),
        make_line("parsing, layout", top=172),
        make_line("1 Introduction", font="Times-Bold", size=12, top=200),
        make_line("Body text " * 8, top=220),
        make_line("References", font="Times-Bold", size=12, top=260),
        make_line("[1] A. Person. 2001. A paper.", top=280),
    ]
    result = classify(lines)
    assert [line.role for line in result.lines] == [
        roles.TITLE,
        roles.ABSTRACT,
        roles.ABSTRACT,
        roles.HEADING,
        roles.KEYWORDS,
        roles.HEADING,
        roles.BODY,
        roles.HEADING,
        roles.REFERENCE,
    ]
    assert result.body_size == 10


def test_footnote_markers_follow_the_count(make_line: Callable[..., Line]) -> None:
    classification = Classification([], ("Times-Roman", 10))
    chart = make_line("25 Recursive JSON and Recursive Java", top=700, size=8, x1=400)
    assert body_role(chart, None, classification) == roles.OTHER
    first = make_line("1 The first footnote of the paper.", top=700, size=8, x1=400)
    assert body_role(first, None, classification) == roles.FOOTNOTE
    assert classification.footnotes_seen == 1

"""Unit tests for bibliography splitting, entry parsing and citation counting."""

from collections.abc import Callable

import pytest

from paperminer.extract import Line
from paperminer.model import Reference
from paperminer.references import count_citations, find_year, parse_reference, sentences, split_entries


@pytest.mark.parametrize(
    "raw, authors, title, venue, year",
    [
        (
            "[2] Patricia S. Abril and Robert Plant. 2007. The patent holder's dilemma: Buy, sell, or troll? "
            "Commun. ACM 50, 1 (Jan. 2007), 36-44.",
            ["Patricia S. Abril", "Robert Plant"],
            "The patent holder's dilemma: Buy, sell, or troll?",
            "Commun. ACM 50, 1 (Jan. 2007), 36-44",
            2007,
        ),
        (
            "ACHLEITNER, S., LA PORTA, T., JAEGER, T., AND MCDANIEL, P. Adversarial network forensics. "
            "In Proceedings of the Symposium on SDN Research (2017), ACM, pp. 8-20.",
            ["S. Achleitner", "T. La Porta", "T. Jaeger", "P. Mcdaniel"],
            "Adversarial network forensics",
            "Proceedings of the Symposium on SDN Research (2017), ACM, pp. 8-20",
            2017,
        ),
        (
            "Michael D. Adams, Celeste Hollenbeck & Matthew Might (2016): On the Complexity of Parsing. "
            "In: Proceedings of PLDI '16, pp. 224-236.",
            ["Michael D. Adams", "Celeste Hollenbeck", "Matthew Might"],
            "On the Complexity of Parsing",
            "Proceedings of PLDI '16, pp. 224-236",
            2016,
        ),
        (
            "Crandall, Richard, & Pomerance, Carl. (2001). Prime numbers. A computational perspective.",
            ["Richard Crandall", "Carl Pomerance"],
            "Prime numbers",
            "A computational perspective",
            2001,
        ),
        (
            'J. Smith and C. Lee, "A study of things," in Proc. IEEE INFOCOM, 2019, pp. 1-9.',
            ["J. Smith", "C. Lee"],
            "A study of things",
            "Proc. IEEE INFOCOM, 2019, pp. 1-9",
            2019,
        ),
        (
            "[5] Floodlight ARP Proxy. https://github.com/example/proxy/, 2013. [Online].",
            [],
            "Floodlight ARP Proxy",
            None,
            2013,
        ),
        ("[15] Aaron Moss: Egg. https://github.com/example/egg.", ["Aaron Moss"], "Egg", None, None),
        (
            "BOX, J. F., ET AL. Guinness, gosset, fisher, and small samples. Statistical science 2, 1 (1987), 45-52.",
            ["J. F. Box"],
            "Guinness, gosset, fisher, and small samples",
            "Statistical science 2, 1 (1987), 45-52",
            1987,
        ),
        (
            "Ian Editor (Ed.). 2007. The title of book one (1st. ed.). University of Chicago Press.",
            ["Ian Editor"],
            "The title of book one (1st. ed.)",
            "University of Chicago Press",
            2007,
        ),
    ],
)
def test_parse_reference_styles(raw: str, authors: list[str], title: str, venue: str, year: int) -> None:
    reference = parse_reference(raw)
    assert (reference.authors, reference.title, reference.venue, reference.year) == (authors, title, venue, year)


def test_parse_reference_identifiers() -> None:
    reference = parse_reference(
        "[7] A. Author. 2020. Title here. Venue. https://doi.org/10.1145/1234.5678. Also http://example.com/paper.pdf"
    )
    assert reference.label == "7"
    assert reference.doi == "10.1145/1234.5678"
    assert reference.url == "http://example.com/paper.pdf"
    assert parse_reference("B. Writer. Thing. doi:10.4204/EPTCS.252.18").doi == "10.4204/EPTCS.252.18"


def test_parse_reference_without_anything() -> None:
    assert parse_reference("") == Reference(raw="")


def test_sentences_respects_initials_abbreviations_and_parentheses() -> None:
    assert sentences("G.K.M. Tobin and J. P. Kumquat. Title (2nd. ed.). Proc. Conf. Venue.") == [
        "G.K.M. Tobin and J. P. Kumquat.",
        "Title (2nd. ed.).",
        "Proc. Conf. Venue.",
    ]
    assert sentences("Words. , 2013.") == ["Words."]


def test_find_year_ignores_page_ranges() -> None:
    assert find_year("Journal 13, 7 (2018), 1838-1853.") == 2018
    assert find_year("Journal 13, 1838–1853, 2011.") == 2011
    assert find_year("no year at all") is None


def test_split_labelled(make_line: Callable[..., Line]) -> None:
    lines = [
        make_line("Stray text before the list", top=90),
        make_line("[1] First entry that wraps", top=100),
        make_line("onto a second line.", top=110, x0=84),
        make_line("[2] Second entry.", top=120),
    ]
    assert split_entries(lines) == ["[1] First entry that wraps onto a second line.", "[2] Second entry."]


def test_split_hanging_indent(make_line: Callable[..., Line]) -> None:
    lines = [
        make_line("Knuth, D. E. (1984). Literate", top=100),
        make_line("programming. Comput. J.", top=110, x0=82),
        make_line("Wirth, N. (1971). Program development.", top=120),
    ]
    assert split_entries(lines) == [
        "Knuth, D. E. (1984). Literate programming. Comput. J.",
        "Wirth, N. (1971). Program development.",
    ]


def test_split_by_gap(make_line: Callable[..., Line]) -> None:
    lines = [
        make_line("One entry", top=100),
        make_line("continues here.", top=110),
        make_line("Another entry.", top=130),
        make_line("Next page entry.", top=80, page=1),
    ]
    assert split_entries(lines) == ["One entry continues here.", "Another entry.", "Next page entry."]
    assert split_entries([]) == []


def test_count_numbered_citations() -> None:
    references = [Reference(raw=str(n), label=str(n)) for n in range(1, 6)]
    count_citations(references, "See [1], [2-4] and [1, 5]. Not [x] or [9].")
    assert [r.cited for r in references] == [2, 1, 1, 1, 1]


def test_count_author_year_citations() -> None:
    references = [
        Reference(raw="a", authors=["Edsger W. Dijkstra"], year=1968),
        Reference(raw="b", authors=["Tony Hoare"], year=1969),
        Reference(raw="c"),
    ]
    count_citations(references, "Dijkstra (1968) and (Dijkstra, 1968); Hoare et al. 1969.")
    assert [r.cited for r in references] == [2, 1, 0]

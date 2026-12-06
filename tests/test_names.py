"""Unit tests for author-name splitting."""

import pytest

from paperminer.names import looks_like_initials, looks_like_name, split_authors, strip_markers


@pytest.mark.parametrize(
    "text, expected",
    [
        (
            "Mic Bowman, Saumya K. Debray, and Larry L. Peterson",
            ["Mic Bowman", "Saumya K. Debray", "Larry L. Peterson"],
        ),
        ("Hardy, G. H., & Wright, E. M.", ["G. H. Hardy", "E. M. Wright"]),
        ("Bengelloun, S. A.", ["S. A. Bengelloun"]),
        ("ZHANG, Y., MAO, Z. M., AND WANG, H.", ["Y. Zhang", "Z. M. Mao", "H. Wang"]),
        ("Jacques Cohen (Ed.)", ["Jacques Cohen"]),
        ("Matthew Might et al.", ["Matthew Might"]),
        ("Ludwig van Beethoven", ["Ludwig van Beethoven"]),
    ],
)
def test_split_authors(text: str, expected: list[str]) -> None:
    assert split_authors(text) == expected


def test_title_block_mode_keeps_places_out() -> None:
    assert split_authors("Jiahao Cao1,2, Qi Li2,3, and Yuan Yang1", surname_first=False) == [
        "Jiahao Cao",
        "Qi Li",
        "Yuan Yang",
    ]
    assert split_authors("Dublin, Ohio", surname_first=False) == ["Dublin", "Ohio"]
    assert split_authors("Dublin, Ohio") == ["Ohio Dublin"]  # why title blocks must not pair


def test_name_predicates() -> None:
    assert looks_like_initials("G. H.") and looks_like_initials("J.-P.")
    assert not looks_like_initials("Gerald")
    assert looks_like_name("Ada Lovelace")
    assert not looks_like_name("Department of Computer Science")
    assert not looks_like_name("ada@example.org")
    assert not looks_like_name("one two three four five six")
    assert strip_markers("Ben Trovato‡ and Cao1,2") == "Ben Trovato and Cao"

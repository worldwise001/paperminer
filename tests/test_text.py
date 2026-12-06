"""Unit tests for text cleanup and line joining."""

from paperminer.text import clean, join_lines, normalize_for_match


def test_clean_ligatures_accents_whitespace() -> None:
    assert clean("efﬁcient  \t trafﬁc") == "efficient traffic"
    assert clean("D¨om¨osi and S´ergio and KL ¨OTI") == "Dömösi and Sérgio and KLÖTI"


def test_join_lines_dehyphenates() -> None:
    assert (
        join_lines(["network inno-", "vations here", "", "network-", "Wide"])
        == "network innovations here network- Wide"
    )
    assert join_lines(["BI-", "FULCO"]) == "BIFULCO"


def test_join_lines_rejoins_urls() -> None:
    assert (
        join_lines(["see https://doi.org/10.1145/1188913.", "1188915"]) == "see https://doi.org/10.1145/1188913.1188915"
    )
    assert join_lines(["end of sentence.", "Next"]) == "end of sentence. Next"


def test_normalize_for_match() -> None:
    assert (
        normalize_for_match("Parsing with Derivatives: A Functional Pearl!")
        == "parsing with derivatives a functional pearl"
    )
    assert normalize_for_match("Brachthäuser") == "brachthauser"

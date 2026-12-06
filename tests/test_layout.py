"""Unit tests for reading-order reconstruction."""

from collections.abc import Callable

from paperminer.extract import Line
from paperminer.layout import LEFT, RIGHT, SPAN, column_of, is_two_column, order_page, reading_order
from tests.conftest import texts


def test_merges_fragments_on_one_baseline(make_line: Callable[..., Line]) -> None:
    lines = [make_line("Controller.", x0=200, top=100.5), make_line("[12] Floodlight", x0=72, top=100)]
    (merged,) = order_page(lines)
    assert merged.text == "[12] Floodlight Controller."
    assert (merged.x0, merged.x1) == (72, 200 + 5 * len("Controller."))


def test_two_columns_read_left_then_right(make_line: Callable[..., Line]) -> None:
    lines = [
        make_line("Title spanning both columns", x0=72, x1=540, top=50),
        make_line("right 1", x0=320, x1=540, top=100),
        make_line("left 1", x0=72, x1=290, top=100),
        make_line("left 2", x0=72, x1=290, top=112),
        make_line("right 2", x0=320, x1=540, top=112),
        make_line("Wide figure caption", x0=72, x1=540, top=300),
        make_line("left 3", x0=72, x1=290, top=320),
        make_line("right 3", x0=320, x1=540, top=320),
    ]
    assert texts(order_page(lines)) == [
        "Title spanning both columns",
        "left 1",
        "left 2",
        "right 1",
        "right 2",
        "Wide figure caption",
        "left 3",
        "right 3",
    ]


def test_column_detection(make_line: Callable[..., Line]) -> None:
    one_column = [make_line("wide text", x0=72, x1=540, top=t) for t in (100, 112, 124)]
    assert not is_two_column(one_column) and not is_two_column([])
    assert column_of(one_column[0], two_column=False) == LEFT
    assert column_of(make_line("r", x0=320, x1=540), True) == RIGHT
    assert column_of(make_line("l", x0=72, x1=290), True) == LEFT
    assert column_of(make_line("s", x0=72, x1=540), True) == SPAN


def test_reading_order_keeps_pages_in_sequence(make_line: Callable[..., Line]) -> None:
    lines = [make_line("p0 b", top=200), make_line("p0 a", top=100), make_line("p1", top=50, page=1)]
    assert texts(reading_order(lines)) == ["p0 a", "p0 b", "p1"]

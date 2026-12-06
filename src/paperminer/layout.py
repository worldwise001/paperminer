"""Reading-order reconstruction: merge same-baseline fragments and order lines column by column.

pdfminer often splits one visual line into several text boxes (justified text, mixed fonts, URLs), and its
box order does not always follow the columns of a two-column paper. These functions rebuild lines and put
them in the order a person would read them.
"""

from itertools import groupby

from paperminer.extract import Line

# A page counts as two-column when at least this share of its lines sit entirely in one half.
TWO_COLUMN_SHARE = 0.25
# Lines whose tops differ by less than this fraction of the font size share a baseline.
BASELINE_TOLERANCE = 0.45

LEFT, RIGHT, SPAN = 0, 1, -1


def column_of(line: Line, two_column: bool) -> int:
    """Return LEFT, RIGHT or SPAN for a line, given whether its page is laid out in two columns.

    On a one-column page every line is LEFT. On a two-column page a line is SPAN when it crosses the
    vertical middle of the page by more than a couple of points on both sides.

    Args:
        line: The line to place.
        two_column: Whether the line's page has two columns.

    Returns:
        ``LEFT``, ``RIGHT`` or ``SPAN``.
    """
    if not two_column:
        return LEFT
    middle = line.page_width / 2
    if line.x1 <= middle + 2:
        return LEFT
    if line.x0 >= middle - 2:
        return RIGHT
    return SPAN


def is_two_column(lines: list[Line]) -> bool:
    """Decide whether a page's lines form two columns by counting lines confined to each half.

    Args:
        lines: All lines of one page.

    Returns:
        Whether the page has two columns.
    """
    if not lines:
        return False
    middle = lines[0].page_width / 2
    left = sum(1 for line in lines if line.x1 <= middle + 2)
    right = sum(1 for line in lines if line.x0 >= middle - 2)
    return min(left, right) >= TWO_COLUMN_SHARE * len(lines)


def merge_fragments(lines: list[Line]) -> Line:
    """Join fragments that share a baseline into one line, left to right, keeping the dominant style.

    Args:
        lines: Fragments on one baseline (at least one).

    Returns:
        A single line spanning all the fragments.
    """
    ordered = sorted(lines, key=lambda line: line.x0)
    widest = max(ordered, key=lambda line: len(line.text))
    return Line(
        page=ordered[0].page,
        box=ordered[0].box,
        x0=ordered[0].x0,
        y0=min(line.y0 for line in ordered),
        x1=max(line.x1 for line in ordered),
        y1=max(line.y1 for line in ordered),
        text=" ".join(line.text for line in ordered),
        font=widest.font,
        size=widest.size,
        page_width=ordered[0].page_width,
        page_height=ordered[0].page_height,
    )


def _same_baseline(a: Line, b: Line) -> bool:
    """Return True when two lines sit on the same baseline (tops within the tolerance).

    Args:
        a: One line.
        b: Another line.

    Returns:
        Whether they share a baseline.
    """
    tolerance = BASELINE_TOLERANCE * max(a.size, b.size, 1.0)
    return abs(a.top - b.top) <= tolerance


def _merge_column(lines: list[Line]) -> list[Line]:
    """Sort one column top to bottom and merge fragments that share a baseline.

    Args:
        lines: Lines of one column, in any order.

    Returns:
        The column's lines, top to bottom, fragments merged.
    """
    merged: list[Line] = []
    group: list[Line] = []
    for line in sorted(lines, key=lambda line: (line.top, line.x0)):
        if group and not _same_baseline(group[0], line):
            merged.append(merge_fragments(group))
            group = []
        group.append(line)
    if group:
        merged.append(merge_fragments(group))
    return merged


def order_page(lines: list[Line]) -> list[Line]:
    """Return a page's lines in reading order.

    Spanning lines (titles, wide figures, one-column pages) cut the page into horizontal bands; inside each
    band the left column is read before the right column.

    Args:
        lines: All lines of one page.

    Returns:
        The page's lines in reading order.
    """
    two_column = is_two_column(lines)
    columns: dict[int, list[Line]] = {LEFT: [], RIGHT: [], SPAN: []}
    for line in lines:
        columns[column_of(line, two_column)].append(line)
    spans = _merge_column(columns[SPAN])
    left = _merge_column(columns[LEFT])
    right = _merge_column(columns[RIGHT])

    ordered: list[Line] = []
    cut_points = [span.top for span in spans] + [float("inf")]
    previous_cut = float("-inf")
    for index, cut in enumerate(cut_points):
        ordered.extend(line for line in left if previous_cut <= line.top < cut)
        ordered.extend(line for line in right if previous_cut <= line.top < cut)
        if index < len(spans):
            ordered.append(spans[index])
        previous_cut = cut
    return ordered


def reading_order(lines: list[Line]) -> list[Line]:
    """Return all lines of a document in reading order, page by page.

    Args:
        lines: All lines, grouped by page in page order.

    Returns:
        The lines in reading order.
    """
    ordered: list[Line] = []
    for _, page_lines in groupby(lines, key=lambda line: line.page):
        ordered.extend(order_page(list(page_lines)))
    return ordered

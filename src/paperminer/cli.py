"""Command-line entry point: ``paperminer paper.pdf [--format json|markdown|lines]``."""

import argparse
import sys
from typing import TextIO

from paperminer.classify import classify
from paperminer.extract import extract_lines
from paperminer.layout import reading_order
from paperminer.parser import assemble


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser for the ``paperminer`` command.

    Returns:
        The configured parser.
    """
    parser = argparse.ArgumentParser(
        prog="paperminer",
        description="Extract the title, authors, abstract, sections and references of a research paper PDF.",
    )
    parser.add_argument("pdf", help="path to the PDF file")
    parser.add_argument(
        "-f",
        "--format",
        choices=["json", "markdown", "lines"],
        default="json",
        help="json (default): structured output; markdown: readable text; "
        "lines: every line with the role the classifier gave it, for tuning heuristics",
    )
    parser.add_argument("-o", "--output", help="write to this file instead of standard output")
    return parser


def render(pdf: str, output_format: str) -> str:
    """Parse ``pdf`` and return it rendered in ``output_format``.

    Args:
        pdf: Path to the PDF.
        output_format: ``json``, ``markdown`` or ``lines``.

    Returns:
        The rendered text.
    """
    classification = classify(reading_order(extract_lines(pdf)))
    if output_format == "lines":
        return "".join(
            f"{line.page + 1:>3} {line.role:<10} {line.size:5.1f} {line.text}\n" for line in classification.lines
        )
    paper = assemble(classification)
    return paper.to_markdown() if output_format == "markdown" else paper.to_json() + "\n"


def main(argv: list[str] | None = None, stdout: TextIO = sys.stdout) -> int:
    """Run the command line interface and return the process exit status.

    Args:
        argv: Arguments without the program name; ``None`` reads ``sys.argv``.
        stdout: Where output goes when ``--output`` is not given.

    Returns:
        0 on success, 1 when the PDF does not exist.
    """
    args = build_parser().parse_args(argv)
    try:
        text = render(args.pdf, args.format)
    except FileNotFoundError:
        print(f"paperminer: no such file: {args.pdf}", file=sys.stderr)
        return 1
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(text)
    else:
        stdout.write(text)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

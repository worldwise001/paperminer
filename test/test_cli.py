"""Tests for the paperminer command line interface."""

import io
import json
from pathlib import Path

from paperminer.cli import main


def test_json_output(numbered_pdf: Path) -> None:
    out = io.StringIO()
    assert main([str(numbered_pdf)], stdout=out) == 0
    assert json.loads(out.getvalue())["title"] == "A Synthetic Study of Layout Recovery"


def test_markdown_and_lines_output(numbered_pdf: Path) -> None:
    out = io.StringIO()
    main([str(numbered_pdf), "--format", "markdown"], stdout=out)
    assert out.getvalue().startswith("# A Synthetic Study of Layout Recovery\n")
    out = io.StringIO()
    main([str(numbered_pdf), "-f", "lines"], stdout=out)
    assert "  1 title" in out.getvalue()


def test_output_file(numbered_pdf: Path, tmp_path: Path) -> None:
    target = tmp_path / "paper.md"
    assert main([str(numbered_pdf), "-f", "markdown", "-o", str(target)]) == 0
    assert "## References" in target.read_text(encoding="utf-8")


def test_missing_file(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    assert main([str(tmp_path / "nope.pdf")]) == 1
    assert "no such file" in capsys.readouterr().err

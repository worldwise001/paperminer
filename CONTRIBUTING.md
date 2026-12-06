# Contributing to paperminer

## Setup

```bash
uv sync            # or `direnv allow` — .envrc uses `layout uv`
```

## Checks (all must pass before committing; CI runs the same set)

```bash
uv run ruff check src/ tests/
uv run ruff format src/ tests/
uv run mypy                     # --strict, src/ and tests/
uv run pydoclint src/           # docstrings match signatures
uv run xenon --max-absolute B --max-modules B --max-average A src/paperminer
uv run pytest                   # fails under 90% branch coverage
uvx semgrep@1.188.0 scan --config p/python --config p/github-actions --metrics=off --error
```

Semgrep (Community Edition, no account) runs in CI on pushes to `main`, pull requests and weekly. Fix
findings; if one is a false positive, add a narrowly scoped `# nosemgrep: <rule-id>` with a reason.

## Conventions

- **Layout:** library code in `src/paperminer/`, tests in `tests/` as `test_<module>.py`. Every module is
  importable as a library; the CLI is the `paperminer` entry point in `pyproject.toml`.
- **Docstrings:** every public module, class and function has a Google-style docstring with `Args:`,
  `Returns:` / `Yields:` and `Raises:` sections for each parameter, return value and raised exception.
  Types live in annotations, not in docstrings. ruff (`D`, google convention) and pydoclint enforce this.
- **Complexity:** keep functions small: McCabe ≤ 10 (ruff `C90`) and radon rank B or better (xenon).
  Split a function rather than raising the limit.
- **Tests:** the suite builds its own PDFs with reportlab (`tests/conftest.py`). Never commit third-party
  papers. To try the parser on real papers, point `PAPERMINER_SAMPLES` at a local folder:
  `PAPERMINER_SAMPLES=~/papers uv run pytest tests/test_samples.py`.
- **Tuning heuristics:** `paperminer paper.pdf -f lines` prints every line with the role it was given;
  start there when a layout parses badly, then add a fixture or unit test that reproduces it.
- **Workflow actions:** every `uses:` stays pinned to a full commit SHA with a `# vX.Y.Z` comment
  (resolve it from the real tag with `git ls-remote`); Dependabot's github-actions group updates them.
- **Commits:** small and scoped by concern (layout, library, tests, docs); each commit passes the checks.

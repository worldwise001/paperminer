# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - Unreleased

Rebuild of the project (the previous PyPI release is 0.1).

### Added
- Structured extraction of title, authors, abstract, keywords, numbered sections, footnotes,
  figure and table captions, and the bibliography.
- Parsed reference entries (authors, title, venue, year, DOI, URL) with in-text citation counts.
- `paperminer` command-line tool with JSON, Markdown and per-line (`lines`) output formats.
- Typed package (`py.typed`), checked with `mypy --strict`.
- CI on Python 3.10 to 3.14 (ruff, mypy, pydoclint, xenon, pytest with at least 90% coverage).
- Release automation through GitHub Actions and PyPI Trusted Publishing.

### Changed
- Packaging moved to `uv` and `hatchling` with a `src/` layout.

[Unreleased]: https://github.com/worldwise001/paperminer/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/worldwise001/paperminer/releases/tag/v0.2.0

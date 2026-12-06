# Releasing

Releases are published to PyPI by [`release.yml`](.github/workflows/release.yml) using
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/) (OIDC). No API token is used.

## Cut a release

1. Make sure `main` is green in CI and Semgrep (the release workflow refuses to run otherwise).
2. Bump `version` in `pyproject.toml` (it must be higher than the latest on PyPI).
3. In `CHANGELOG.md`, move the `Unreleased` entries under a new `## [X.Y.Z] - YYYY-MM-DD` heading and update the compare links.
4. Commit and push to `main`, and wait for CI to pass on that commit.
5. Tag and create the release. The tag must be `vX.Y.Z` and match `pyproject.toml`:
   ```bash
   git tag vX.Y.Z && git push origin vX.Y.Z
   gh release create vX.Y.Z --title vX.Y.Z --notes-from-tag   # or --generate-notes
   ```
6. Publishing the release triggers the workflow: it checks CI and Semgrep passed for the commit, builds, runs
   `twine check --strict`, verifies the tag, then publishes through the `pypi` environment
   (approve it there if you configured required reviewers).

## One-time setup (owner)

- [ ] pypi.org → project `paperminer` → Manage → Publishing → add a GitHub publisher:
      owner `worldwise001`, repository `paperminer`, workflow `release.yml`, environment `pypi`.
- [ ] GitHub → repo Settings → Environments → create `pypi` and configure it:
      - Required reviewers: add yourself (tick "Prevent self-review" only if a second reviewer exists).
      - Deployment branches and tags → "Selected branches and tags" → Add rule → type **Tag**,
        pattern `v*`, so only `vX.Y.Z` tags can publish.
- [ ] Revoke any old PyPI API token (pypi.org → Account settings → API tokens) and remove any
      `PYPI_API_TOKEN`-style secrets from the repository.

Workflow `uses:` are pinned to full commit SHAs with a `# vX.Y.Z` comment; Dependabot keeps them current.

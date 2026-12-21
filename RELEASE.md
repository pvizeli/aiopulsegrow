# Release Instructions

This document describes how to release a new version of aiopulsegrow to PyPI.

## How versions work

- Versions are CalVer: `YYYY.M.D` for the first release of a day (UTC), for
  example `2026.12.21`. Further releases on the same day add a counter:
  `2026.12.21.1`, `2026.12.21.2`, ...
- The version is **not** kept in the repository: `pyproject.toml` holds
  `0.0.0`, and the publish workflow sets it from the release tag before
  building. `aiopulsegrow.__version__` reads the installed package version.

## Release notes

[Release Drafter](https://github.com/release-drafter/release-drafter) keeps a
draft release up to date on every push to `main`. It groups merged PRs by
label and proposes the next CalVer version. The version is recomputed on
every push and once a day, so its date stays current; it is the date of the
last update, so check it before publishing:

| Label | Section |
|---|---|
| `breaking-change` | ⚠️ Breaking changes |
| `enhancement` | ✨ New features |
| `bug` | 🐛 Bug fixes |
| `documentation` | 📚 Documentation |
| `dependencies` | ⬆️ Dependencies |
| `maintenance` | 🧰 Maintenance |
| `skip-changelog` | left out of the notes |

Label PRs before merging so they land in the right section.

## Steps to Release

1. Open the draft release under **Releases** on GitHub.
2. Check the tag and title (the proposed CalVer version) and edit the notes
   if needed.
3. Click **Publish release**.

Publishing creates the tag and starts `.github/workflows/publish.yml`, which:
- runs the full test workflow (lint, types, tests on all supported Python
  versions) on the release commit; nothing is built if it fails
- sets the version in `pyproject.toml` from the tag (a leading `v` is
  stripped; anything that is not `YYYY.M.D` or `YYYY.M.D.N` fails the build)
- builds the wheel and sdist and checks them with twine
- publishes to PyPI with Trusted Publishing

## Manual Publishing (if needed)

If you need to publish manually:

0. **Set the version** (the repository holds `0.0.0`; do not commit this)
   ```bash
   sed -i 's/^version = "[^"]*"/version = "2026.12.21"/' pyproject.toml
   ```

1. **Build the package**
   ```bash
   pip install build twine
   python -m build
   ```

2. **Check the distribution**
   ```bash
   twine check dist/*
   ```

3. **Upload to PyPI**
   ```bash
   twine upload dist/*
   ```

## PyPI Configuration

### First-time Setup

For the automated GitHub Actions workflow to work, you need to configure PyPI Trusted Publishing:

1. **Enable Trusted Publishing on PyPI**
   - Go to https://pypi.org/manage/account/publishing/
   - Click "Add a new pending publisher"
   - Fill in:
     - **PyPI Project Name**: `aiopulsegrow`
     - **Owner**: Your GitHub username
     - **Repository name**: `aiopulsegrow`
     - **Workflow name**: `publish.yml`
     - **Environment name**: `pypi`

2. **GitHub Environment** (Created automatically)
   - The `pypi` environment will be created automatically when you first publish
   - No manual configuration needed in GitHub

## Checklist Before Release

- [ ] All tests pass on CI for `main`
- [ ] Merged PRs are labelled, so the draft notes are grouped correctly
- [ ] Documentation is up to date

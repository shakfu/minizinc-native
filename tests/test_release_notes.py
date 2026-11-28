"""Tests for scripts/release_notes.py."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "release_notes", ROOT / "scripts" / "release_notes.py"
)
assert _spec is not None and _spec.loader is not None
release_notes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_notes)

CHANGELOG = """# Changelog

## [Unreleased]

- next

## [0.1.10]

- ten

## [0.1.0]

### Added

- first

## [0.0.9]

- old
"""


def run(tmp_path: Path, version: str, text: str = CHANGELOG) -> tuple[int, str | None]:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(text)
    out = tmp_path / "notes.md"
    code = release_notes.main(
        [version, "--changelog", str(changelog), "--output", str(out)]
    )
    return code, out.read_text() if out.exists() else None


def test_extracts_exact_version(tmp_path: Path) -> None:
    # 0.1.0 must not match 0.1.10, and the section stops at the next heading.
    assert run(tmp_path, "0.1.0") == (0, "### Added\n\n- first\n")


def test_falls_back_to_unreleased(tmp_path: Path) -> None:
    assert run(tmp_path, "0.2.0") == (0, "- next\n")


def test_empty_section_falls_back(tmp_path: Path) -> None:
    text = "## [Unreleased]\n\n- next\n\n## [0.2.0]\n\n## [0.1.0]\n\n- first\n"
    assert run(tmp_path, "0.2.0", text) == (0, "- next\n")


def test_no_section_writes_nothing(tmp_path: Path) -> None:
    assert run(tmp_path, "0.2.0", "# Changelog\n\n## [0.1.0]\n\n- first\n") == (2, None)


def test_project_changelog_has_version_section() -> None:
    # A tag build publishes these notes; the current version must have some.
    import tomllib

    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert release_notes.extract_section(text, version)

from __future__ import annotations

import pytest

from scripts import release_check as rc

HEADER = """# /// script
# requires-python = ">=3.12"
#
# [tool.orcaslicer.plugin]
# name = "Handoff for Bambu Connect"
# description = "Does things."
# author = "Me"
# version = "1.2.3"
# ///
import orca
"""


def test_reads_plugin_table():
    assert rc.plugin_metadata(HEADER) == {
        "name": "Handoff for Bambu Connect",
        "description": "Does things.",
        "author": "Me",
        "version": "1.2.3",
    }


@pytest.mark.parametrize(
    ("source", "fragment"),
    [
        ("import orca\n" + HEADER, "must start"),
        (HEADER.replace("# ///\n", ""), "closing"),
        (HEADER.replace('# author = "Me"\n', ""), "author"),
        (HEADER.replace("1.2.3", "1.2"), "MAJOR.MINOR.PATCH"),
        (HEADER.replace("[tool.orcaslicer.plugin]", "[tool.other]"), "lacks"),
    ],
)
def test_rejects_bad_headers(source, fragment):
    with pytest.raises(rc.CheckError, match=fragment):
        rc.plugin_metadata(source)


CHANGELOG = """# Changelog

## [Unreleased]

## [1.2.3] - 2026-12-08

### Added
- A thing.

## [1.2.2] - 2026-11-01

- Older.

[1.2.3]: https://example.com/v1.2.3
"""


def test_changelog_notes_extracts_one_entry():
    assert rc.changelog_notes(CHANGELOG, "1.2.3") == "### Added\n- A thing."
    assert rc.changelog_notes(CHANGELOG, "1.2.2") == "- Older."
    with pytest.raises(rc.CheckError, match="no"):
        rc.changelog_notes(CHANGELOG, "9.9.9")


def test_description_length_limits():
    rc.check_description("x" * 100)
    rc.check_description("x" * 10_000)
    with pytest.raises(rc.CheckError, match="at least 100"):
        rc.check_description("  " + "x" * 99 + "\n\n")
    with pytest.raises(rc.CheckError, match="at most 10000"):
        rc.check_description("x" * 10_001)


def test_repository_is_release_ready():
    fields, notes = rc.check()
    assert rc.check(f"v{fields['version']}")
    with pytest.raises(rc.CheckError, match="does not match"):
        rc.check("v0.0.0-wrong")
    assert notes

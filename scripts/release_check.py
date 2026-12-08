"""Check that the plugin is ready to release, and print its release notes.

    python scripts/release_check.py                  # header and changelog are consistent
    python scripts/release_check.py --tag v0.1.0     # ... and the tag matches the header version
    python scripts/release_check.py --notes          # print the changelog entry of the header version

Checks that bambu_connect.py starts with a PEP 723 block whose [tool.orcaslicer.plugin] table has
the fields OrcaSlicer reads (name, description, author, version), that CHANGELOG.md has an entry
for that version, and that docs/orca-cloud.md (the OrcaCloud listing description) is within
OrcaCloud's length limits. Exits non-zero with a message when something is off.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "bambu_connect.py"
CHANGELOG = ROOT / "CHANGELOG.md"
DESCRIPTION = ROOT / "docs" / "orca-cloud.md"
# OrcaCloud's limits for a plugin description sent by the publish workflow (cloud.orcaslicer.com/wiki,
# "Publish from GitHub" > "Keep the description in the repository").
DESCRIPTION_MIN_CHARS = 100
DESCRIPTION_MAX_CHARS = 10_000
REQUIRED_FIELDS = ("name", "description", "author", "version")
_FIELD = re.compile(r'^(\w[\w-]*)\s*=\s*"([^"]*)"\s*$')
_VERSION = re.compile(r"^\d+\.\d+\.\d+$")


class CheckError(Exception):
    pass


def plugin_metadata(source: str) -> dict[str, str]:
    """The [tool.orcaslicer.plugin] fields of the PEP 723 block that must open ``source``."""
    lines = source.splitlines()
    if not lines or lines[0].strip() != "# /// script":
        raise CheckError("bambu_connect.py must start with the '# /// script' metadata block")
    try:
        end = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "# ///")
    except StopIteration:
        raise CheckError("the metadata block has no closing '# ///' line") from None
    fields: dict[str, str] = {}
    in_plugin_table = False
    for raw in lines[1:end]:
        line = raw.removeprefix("#").strip()
        if line.startswith("["):
            in_plugin_table = line == "[tool.orcaslicer.plugin]"
            continue
        match = _FIELD.match(line)
        if in_plugin_table and match:
            fields[match.group(1)] = match.group(2)
    missing = [f for f in REQUIRED_FIELDS if not fields.get(f)]
    if missing:
        raise CheckError(f"[tool.orcaslicer.plugin] lacks: {', '.join(missing)}")
    if not _VERSION.match(fields["version"]):
        raise CheckError(f"version {fields['version']!r} is not MAJOR.MINOR.PATCH")
    return fields


def changelog_notes(changelog: str, version: str) -> str:
    """The body of the ``## [version]`` entry of a Keep a Changelog file."""
    heading = re.compile(rf"^## \[{re.escape(version)}\].*$", re.MULTILINE)
    match = heading.search(changelog)
    if not match:
        raise CheckError(f"CHANGELOG.md has no '## [{version}]' entry")
    following = re.search(r"^## ", changelog[match.end() :], re.MULTILINE)
    body = changelog[match.end() : match.end() + following.start()] if following else changelog[match.end() :]
    body = re.sub(r"^\[[^\]]+\]:.*$", "", body, flags=re.MULTILINE)  # link references
    if not body.strip():
        raise CheckError(f"the CHANGELOG.md entry for {version} is empty")
    return body.strip()


def check_description(text: str) -> None:
    """OrcaCloud refuses a public plugin's description outside these limits, failing the publish."""
    length = len(text.strip())
    if length < DESCRIPTION_MIN_CHARS:
        raise CheckError(
            f"docs/orca-cloud.md has {length} characters; OrcaCloud needs at least {DESCRIPTION_MIN_CHARS}"
        )
    if length > DESCRIPTION_MAX_CHARS:
        raise CheckError(
            f"docs/orca-cloud.md has {length} characters; OrcaCloud allows at most {DESCRIPTION_MAX_CHARS}"
        )


def check(tag: str | None = None) -> tuple[dict[str, str], str]:
    fields = plugin_metadata(PLUGIN.read_text(encoding="utf-8"))
    if tag is not None and tag != f"v{fields['version']}":
        raise CheckError(f"tag {tag!r} does not match the plugin version v{fields['version']}")
    notes = changelog_notes(CHANGELOG.read_text(encoding="utf-8"), fields["version"])
    if not DESCRIPTION.is_file():
        raise CheckError("docs/orca-cloud.md, the OrcaCloud listing description, is missing")
    check_description(DESCRIPTION.read_text(encoding="utf-8"))
    return fields, notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tag", help="the release tag, e.g. v0.1.0")
    parser.add_argument("--notes", action="store_true", help="print the changelog entry")
    args = parser.parse_args(argv)
    try:
        fields, notes = check(args.tag)
    except CheckError as e:
        print(f"release check failed: {e}", file=sys.stderr)
        return 1
    print(notes if args.notes else f"{fields['name']} {fields['version']}: ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())

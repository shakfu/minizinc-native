#!/usr/bin/env python3
"""Write the CHANGELOG.md section for a version to a release-notes file.

Takes the block under the literal `## [<version>]` heading, up to the next
`## [` heading. Falls back to `## [Unreleased]` when that section is missing
or empty, for a tag pushed before the heading was renamed.

Exit codes: 0 written; 2 no non-empty section found, nothing written.
Used by .github/workflows/build-publish.yml for the GitHub release body.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def extract_section(text: str, version: str) -> str | None:
    """Return the trimmed body under `## [<version>]`, or None if absent."""
    header = f"## [{version}]"
    lines: list[str] = []
    found = False
    for line in text.splitlines():
        if line == header:
            found = True
        elif found and line.startswith("## ["):
            break
        elif found:
            lines.append(line)
    return "\n".join(lines).strip("\n") if found else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", help='Release version, e.g. "0.1.0" (no "v").')
    parser.add_argument("--changelog", default="CHANGELOG.md")
    parser.add_argument("--output", "-o", default="release-notes.md")
    args = parser.parse_args(argv)

    text = Path(args.changelog).read_text(encoding="utf-8")
    for heading in (args.version, "Unreleased"):
        body = extract_section(text, heading)
        if body and body.strip():
            if heading != args.version:
                print(
                    f"no '## [{args.version}]' section; using '## [Unreleased]'",
                    file=sys.stderr,
                )
            Path(args.output).write_text(body + "\n", encoding="utf-8")
            print(f"wrote {args.output} from '## [{heading}]'")
            return 0
    print(f"no CHANGELOG section for '{args.version}' or 'Unreleased'", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

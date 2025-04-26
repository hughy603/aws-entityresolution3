#!/usr/bin/env python3
"""
Generate release notes for GitHub releases.
This script is used by the GitHub Actions workflow to generate release notes.
"""

from pathlib import Path
import re
import sys


def get_changes_since_last_release() -> list[dict[str, str]]:
    """Get changes since last release from CHANGELOG.md."""
    changelog_path = Path("CHANGELOG.md")
    if not changelog_path.exists():
        print("Error: CHANGELOG.md not found")
        sys.exit(1)

    with open(changelog_path) as f:
        content = f.read()

    # Extract the latest version section
    pattern = r"## \[(\d+\.\d+\.\d+)\].*?\n(.*?)(?=\n## \[|\Z)"
    match = re.search(pattern, content, re.DOTALL)

    if not match:
        print("Error: Could not find latest version in CHANGELOG.md")
        sys.exit(1)

    version, changes = match.groups()
    return {"version": version, "changes": changes.strip()}


def main():
    """Generate release notes."""
    changes = get_changes_since_last_release()

    # Write release notes to file for GitHub Actions
    with open("release_notes.md", "w") as f:
        f.write(f"# Release {changes['version']}\n\n")
        f.write(changes["changes"])


if __name__ == "__main__":
    main()

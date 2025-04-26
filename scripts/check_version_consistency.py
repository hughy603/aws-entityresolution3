#!/usr/bin/env python3
"""
Check version consistency across project files.
This script is used as a pre-commit hook to ensure version numbers are consistent.
"""

from pathlib import Path
import re
import sys

import toml


def get_version_from_pyproject() -> str:
    """Get version from pyproject.toml."""
    pyproject_path = Path("pyproject.toml")
    with open(pyproject_path) as f:
        pyproject = toml.load(f)
    return pyproject["project"]["version"]


def get_version_from_version_py() -> str:
    """Get version from version.py."""
    version_path = Path("src/version.py")
    with open(version_path) as f:
        content = f.read()
    match = re.search(r'__version__ = "([^"]+)"', content)
    if not match:
        raise ValueError("Could not find version in version.py")
    return match.group(1)


def get_version_from_cf_template() -> str:
    """Get version from CloudFormation template."""
    template_path = Path("template/template.yaml")
    with open(template_path) as f:
        content = f.read()
    match = re.search(r"Default: ([^\n]+)", content)
    if not match:
        raise ValueError("Could not find version in CloudFormation template")
    return match.group(1).strip()


def check_versions() -> dict[str, str | None]:
    """Check version consistency across files."""
    versions = {
        "pyproject.toml": get_version_from_pyproject(),
        "src/version.py": get_version_from_version_py(),
        "template/template.yaml": get_version_from_cf_template(),
    }

    # Check if all versions match
    unique_versions = set(versions.values())
    if len(unique_versions) > 1:
        print("Error: Version mismatch found:")
        for file, version in versions.items():
            print(f"  {file}: {version}")
        sys.exit(1)

    return versions


def main():
    """Check version consistency."""
    try:
        versions = check_versions()
        print(f"Version consistency check passed: {next(iter(versions.values()))}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

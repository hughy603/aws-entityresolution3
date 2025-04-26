#!/usr/bin/env python3
"""
Comprehensive version management utility.
This script handles version checking, synchronization, and updates across the project.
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


def check_versions() -> dict[str, str]:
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


def update_cf_version(new_version: str) -> None:
    """Update version in CloudFormation template."""
    template_path = Path("template/template.yaml")
    with open(template_path) as f:
        template = f.read()

    # Update version parameter
    template = re.sub(r"Default: [\d\.]+", f"Default: {new_version}", template)

    with open(template_path, "w") as f:
        f.write(template)


def update_version_py(new_version: str) -> None:
    """Update version in version.py."""
    version_path = Path("src/version.py")
    with open(version_path) as f:
        content = f.read()

    content = re.sub(
        r'__version__ = "[^"]+"', f'__version__ = "{new_version}"', content
    )

    with open(version_path, "w") as f:
        f.write(content)


def update_all_versions(new_version: str) -> None:
    """Update version across all files."""
    update_cf_version(new_version)
    update_version_py(new_version)
    print(f"Updated all version references to {new_version}")


def main():
    """Main entry point for version management."""
    if len(sys.argv) < 2:
        # Check version consistency
        try:
            versions = check_versions()
            print(f"Version consistency check passed: {next(iter(versions.values()))}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        # Update versions
        new_version = sys.argv[1]
        try:
            update_all_versions(new_version)
        except Exception as e:
            print(f"Error updating versions: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()

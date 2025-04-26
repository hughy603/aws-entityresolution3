#!/usr/bin/env python3
"""
Version update utility for AWS Entity Resolution Application.

This script updates version information across all relevant files:
- src/version.py (primary source of truth)
- pyproject.toml
- template/template.yaml

Usage:
    python scripts/update_version.py [major|minor|patch]
    python scripts/update_version.py 1.2.3  # Set specific version
"""

import argparse
import os
from pathlib import Path
import re
import sys


def get_current_version():
    """Get current version from version.py."""
    version_file = Path("src/version.py").read_text()
    version_match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', version_file)
    if not version_match:
        print("Error: Could not find version in src/version.py")
        sys.exit(1)
    return version_match.group(1)


def bump_version(current_version, bump_type):
    """Bump version according to semantic versioning rules."""
    major, minor, patch = map(int, current_version.split("."))

    if bump_type == "major":
        return f"{major + 1}.0.0"
    elif bump_type == "minor":
        return f"{major}.{minor + 1}.0"
    elif bump_type == "patch":
        return f"{major}.{minor}.{patch + 1}"
    else:
        # Assume bump_type is a specific version
        return bump_type


def update_version_py(new_version):
    """Update version.py file."""
    version_file_path = Path("src/version.py")
    content = version_file_path.read_text()
    updated_content = re.sub(
        r'__version__\s*=\s*["\']([^"\']+)["\']',
        f'__version__ = "{new_version}"',
        content,
    )
    version_file_path.write_text(updated_content)
    print(f"Updated src/version.py to version {new_version}")


def update_pyproject_toml(new_version):
    """Update version in pyproject.toml."""
    pyproject_path = Path("pyproject.toml")
    content = pyproject_path.read_text()
    updated_content = re.sub(
        r'version\s*=\s*["\']([^"\']+)["\']', f'version = "{new_version}"', content
    )
    pyproject_path.write_text(updated_content)
    print(f"Updated pyproject.toml to version {new_version}")


def update_cloudformation_template(new_version):
    """Update version in CloudFormation template."""
    template_path = Path("template/template.yaml")
    content = template_path.read_text()
    updated_content = re.sub(
        r"(Version:[\n\r\s]+Type:\s*String[\n\r\s]+Default:)\s*([^\n\r]+)",
        f"\\1 {new_version}",
        content,
    )
    template_path.write_text(updated_content)
    print(f"Updated template/template.yaml to version {new_version}")


def main():
    """Run the version update process."""
    parser = argparse.ArgumentParser(description="Update version across the project")
    parser.add_argument(
        "version_bump",
        help="Type of version bump (major, minor, patch) or specific version (e.g., 1.2.3)",
    )
    args = parser.parse_args()

    # Change to project root directory
    root_dir = Path(__file__).parent.parent
    os.chdir(root_dir)

    current_version = get_current_version()
    print(f"Current version: {current_version}")

    if args.version_bump in ["major", "minor", "patch"]:
        new_version = bump_version(current_version, args.version_bump)
    else:
        # Validate custom version format
        if not re.match(r"^\d+\.\d+\.\d+$", args.version_bump):
            print("Error: Version must be in format X.Y.Z")
            sys.exit(1)
        new_version = args.version_bump

    print(f"Updating to version: {new_version}")

    update_version_py(new_version)
    update_pyproject_toml(new_version)
    update_cloudformation_template(new_version)

    print(f"Version successfully updated to {new_version}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
CloudFormation version sync utility for AWS Entity Resolution Application.

This script updates the version in CloudFormation template to match the Python package version.
It's called by python-semantic-release hooks to ensure CloudFormation and Python versions stay in sync.
"""

from pathlib import Path
import re
import shutil
import subprocess  # nosec: B404 - subprocess is required for git operations

import toml

try:
    from importlib.metadata import PackageNotFoundError, version
except ImportError:
    from importlib_metadata import PackageNotFoundError, version  # type: ignore


def get_current_version():
    """Get current version from package metadata."""
    try:
        current_version = version("aws-entity-resolution-app")
    except PackageNotFoundError:
        # If the package is not installed, try to get it from the git tag
        # This is useful in CI/CD environments
        # Using absolute path to git executable for security
        git_path = shutil.which("git")
        if not git_path:
            print("Warning: git executable not found")
            return "0.1.0"

        try:
            # Using absolute path and explicit command arguments for security
            current_version = (
                subprocess.check_output(  # nosec: B404, B603, B607 - git path is validated and command is hardcoded
                    [git_path, "describe", "--tags", "--abbrev=0"],
                    universal_newlines=True,
                )
                .strip()
                .lstrip("v")
            )
        except subprocess.SubprocessError:
            print("Warning: Could not determine version from git")
            current_version = "0.1.0"

    return current_version


def update_cf_version():
    # Read current version from pyproject.toml
    pyproject_path = Path("pyproject.toml")
    with open(pyproject_path) as f:
        pyproject = toml.load(f)
    current_version = pyproject["project"]["version"]

    # Update CloudFormation template
    template_path = Path("template/template.yaml")
    with open(template_path) as f:
        template = f.read()

    # Update version parameter
    template = re.sub(
        r"Version:\n\s+Type: String\n\s+Default: [\d\.]+",
        f"Version:\n    Type: String\n    Default: {current_version}",
        template,
    )

    with open(template_path, "w") as f:
        f.write(template)


if __name__ == "__main__":
    update_cf_version()

"""AWS Entity Resolution Application package."""

try:
    from importlib.metadata import PackageNotFoundError, version
except ImportError:  # pragma: no cover
    from importlib_metadata import PackageNotFoundError, version  # type: ignore

try:
    __version__ = version("aws-entity-resolution-app")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.1.0"

# CloudFormation resource versioning should match package version
CF_TEMPLATE_VERSION = __version__

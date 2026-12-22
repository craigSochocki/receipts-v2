"""RRL, the Receipts Rules Language: parser, validator, and the
generators (dbt models and tests; the published registration,
D1, views and ask-samples entries; the verdict spec and the
method text)."""

from .artifacts import generate_artifacts, generate_artifacts_for_files, validate_spec
from .check import validate_file, validate_ruleset, validate_source
from .errors import RrlError
from .generate import generate_file, generate_source
from .parser import parse
from .registry import Registry, from_manifest, funding_registry

__all__ = [
    "Registry",
    "RrlError",
    "from_manifest",
    "funding_registry",
    "generate_artifacts",
    "generate_artifacts_for_files",
    "generate_file",
    "generate_source",
    "parse",
    "validate_file",
    "validate_ruleset",
    "validate_source",
    "validate_spec",
]

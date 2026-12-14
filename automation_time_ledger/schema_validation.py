"""Load and apply the repository JSON schemas (Draft 2020-12)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "schemas"
PACKAGE_SCHEMA_DIR = Path(__file__).resolve().parent / "data" / "schemas"


class SchemaValidationError(ValueError):
    """Raised when a record does not satisfy a JSON schema."""


def _schema_path(name: str) -> Path:
    if not name.endswith(".json") or "/" in name or "\\" in name or ".." in name:
        raise ValueError("invalid schema name")
    repo_candidate = (SCHEMA_DIR / name).resolve()
    if repo_candidate.is_file() and repo_candidate.parent == SCHEMA_DIR.resolve():
        return repo_candidate
    package_candidate = (PACKAGE_SCHEMA_DIR / name).resolve()
    if package_candidate.is_file() and package_candidate.parent == PACKAGE_SCHEMA_DIR.resolve():
        return package_candidate
    raise ValueError(f"schema not found: {name}")


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict[str, Any]:
    """Load and validate a schema from the repository or packaged schema data."""

    path = _schema_path(name)
    with path.open(encoding="utf-8") as handle:
        schema = json.load(handle)
    if not isinstance(schema, dict):
        raise ValueError(f"schema {name} must be a JSON object")
    Draft202012Validator.check_schema(schema)
    return schema


@lru_cache(maxsize=None)
def _validator(name: str) -> Draft202012Validator:
    return Draft202012Validator(load_schema(name))


def validate_against_schema(record: object, schema_name: str) -> None:
    """Validate a record against a named schema.

    The raised message includes the failing path and keyword, not the offending
    value, to avoid echoing potentially sensitive content.
    """

    validator = _validator(schema_name)
    try:
        validator.validate(record)
    except ValidationError as exc:
        path = ".".join(str(part) for part in exc.absolute_path) or "<root>"
        raise SchemaValidationError(
            f"{schema_name}: validation failed at {path} ({exc.validator})"
        ) from exc

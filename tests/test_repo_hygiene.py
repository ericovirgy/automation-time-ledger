"""Repository hygiene and public-safety checks.

These tests are intentionally static and offline. They catch common accidental
secret/private-data patterns; they do not replace gitleaks or manual review.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".json",
    ".jsonl",
    ".yml",
    ".yaml",
    ".toml",
    ".txt",
    ".js",
    ".mjs",
    ".cjs",
    ".example",
    ".gitignore",
}
FORBIDDEN_DIR_PARTS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".tools",
}
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"(?i)\b(?:api[_-]?key|secret|password|token)\b\s*[:=]\s*['\"]?(?!replace|not-required|your-|example|dummy|test-|local)[A-Za-z0-9_\-./+=]{12,}"),
]
PRIVATE_PATH_PATTERNS = [
    re.compile(r"/home/[A-Za-z0-9._-]+/"),
    re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\"),
]
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
ALLOWED_EMAIL_DOMAINS = {
    "example.com",
    "example.org",
    "example.net",
    "example.invalid",
    "users.noreply.github.com",
}
FORBIDDEN_TRACKED_NAMES = {
    ".env",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519",
}
FORBIDDEN_TRACKED_SUFFIXES = (".pem", ".key", ".p12", ".pfx")


def _iter_text_files() -> list[Path]:
    files: list[Path] = []
    for directory, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in FORBIDDEN_DIR_PARTS]
        for filename in filenames:
            path = Path(directory) / filename
            if path.resolve() == Path(__file__).resolve():
                continue
            if path.suffix in TEXT_SUFFIXES or filename in {".gitignore", ".env.example"}:
                files.append(path)
    return files


def _allowed_context(line: str) -> bool:
    lowered = line.lower()
    allowed_markers = (
        "replace_with",
        "replace-with",
        "not-required",
        "placeholder",
        "example",
        "dummy",
        "synthetic",
        "your-",
        "you@",
        "test-recipient",
        "**token**",
        "token:",
        "tokens",
        "token usage",
        "credential",
    )
    return any(marker in lowered for marker in allowed_markers)


def test_no_secret_like_strings_or_private_paths() -> None:
    problems: list[str] = []
    for path in _iter_text_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        for line_number, line in enumerate(text.splitlines(), 1):
            for pattern in SECRET_PATTERNS:
                if pattern.search(line) and not _allowed_context(line):
                    problems.append(f"{path.relative_to(ROOT)}:{line_number}: secret-like pattern")
            for pattern in PRIVATE_PATH_PATTERNS:
                if pattern.search(line):
                    problems.append(f"{path.relative_to(ROOT)}:{line_number}: private path")
            for match in EMAIL_PATTERN.finditer(line):
                domain = match.group(1).lower()
                if domain in ALLOWED_EMAIL_DOMAINS or domain.endswith(".example"):
                    continue
                if _allowed_context(line):
                    continue
                problems.append(f"{path.relative_to(ROOT)}:{line_number}: real-looking email")
    assert not problems, "\n".join(problems)


def test_no_forbidden_credential_files_in_working_tree() -> None:
    problems: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in FORBIDDEN_DIR_PARTS for part in path.parts):
            continue
        relative = path.relative_to(ROOT)
        if path.name == ".env.example":
            continue
        if path.name in FORBIDDEN_TRACKED_NAMES or path.name.startswith("client_secret"):
            problems.append(f"forbidden file present: {relative}")
        if path.name.startswith("token") and path.suffix == ".json":
            problems.append(f"forbidden token file present: {relative}")
        if path.suffix.lower() in FORBIDDEN_TRACKED_SUFFIXES:
            problems.append(f"forbidden key file present: {relative}")
    assert not problems, "\n".join(problems)


def test_git_ignores_env_and_credential_files() -> None:
    if not (ROOT / ".git").exists():
        return
    for candidate in [
        ".env",
        ".env.local",
        "credentials.json",
        "client_secret_demo.json",
        "token.json",
        "local.pem",
    ]:
        result = subprocess.run(
            ["git", "check-ignore", "-q", candidate],
            cwd=ROOT,
            check=False,
        )
        assert result.returncode == 0, f"{candidate} should be ignored by Git"


def test_required_public_documents_exist() -> None:
    for relative in [
        "README.md",
        "LICENSE",
        "SECURITY.md",
        "CHANGELOG.md",
        "docs/architecture.md",
        "docs/measurement-methodology.md",
        "docs/playbook.md",
        "docs/security-and-privacy.md",
        "docs/requirements.md",
        "docs/troubleshooting.md",
        "docs/data-dictionary.md",
        "docs/n8n-build-guide.md",
        "zapier/BUILD-GUIDE.md",
    ]:
        path = ROOT / relative
        assert path.is_file(), f"missing {relative}"
        assert path.stat().st_size > 100, f"{relative} looks empty"

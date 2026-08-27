"""Parsing and auditing helpers for .env files.

The module keeps three concerns apart: reading key/value pairs from a dotenv
style file, reading the list of required keys from a schema, and comparing the
two. The CLI in :mod:`envaudit.cli` is a thin wrapper around :func:`audit_file`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

KEY_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_")
STATUSES = ("ok", "missing", "empty", "unexpected")


@dataclass(frozen=True)
class Entry:
    """One key/value pair read from a dotenv file."""

    key: str
    value: str
    line_no: int


@dataclass(frozen=True)
class Finding:
    """The audit verdict for a single key."""

    key: str
    status: str
    detail: str = ""

    def as_dict(self) -> dict:
        return {"key": self.key, "status": self.status, "detail": self.detail}


@dataclass
class Report:
    """Collected findings for one audited file."""

    path: str
    findings: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [finding for finding in self.findings if finding.status != "ok"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def counts(self) -> dict[str, int]:
        totals = {status: 0 for status in STATUSES}
        for finding in self.findings:
            totals[finding.status] = totals.get(finding.status, 0) + 1
        return totals

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "ok": self.ok,
            "counts": self.counts(),
            "findings": [finding.as_dict() for finding in self.findings],
        }


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_env(text: str) -> list[Entry]:
    """Parse dotenv text into entries.

    Blank lines and comments are skipped, a leading ``export`` is ignored, and
    matching single or double quotes around a value are removed.
    """
    entries: list[Entry] = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, sep, value = line.partition("=")
        if not sep:
            raise ValueError(f"line {line_no}: expected KEY=VALUE, got {raw!r}")
        key = key.strip()
        if not key or any(char not in KEY_CHARS for char in key):
            raise ValueError(f"line {line_no}: invalid key {key!r}")
        entries.append(Entry(key=key, value=_unquote(value.strip()), line_no=line_no))
    return entries


def _schema_from_json(text: str) -> list[str]:
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("required", [])
    if not isinstance(data, list) or not all(isinstance(key, str) for key in data):
        raise ValueError("schema JSON must be a list of keys or an object with 'required'")
    return list(dict.fromkeys(data))


def load_schema(path: Path) -> list[str]:
    """Read required keys from a JSON schema or a dotenv example file."""
    text = path.read_text(encoding="utf-8")
    stripped = text.lstrip()
    if stripped.startswith("[") or stripped.startswith("{"):
        return _schema_from_json(text)
    return list(dict.fromkeys(entry.key for entry in parse_env(text)))


def audit(
    entries: list[Entry],
    required: list[str],
    path: str = "",
    allow_unexpected: bool = True,
) -> Report:
    """Compare parsed entries against the required key list."""
    values: dict[str, str] = {}
    for entry in entries:
        values[entry.key] = entry.value
    findings: list[Finding] = []
    for key in required:
        if key not in values:
            findings.append(Finding(key, "missing", "required key absent"))
        elif values[key] == "":
            findings.append(Finding(key, "empty", "required key has no value"))
        else:
            findings.append(Finding(key, "ok"))
    if allow_unexpected:
        for key in values:
            if key not in required:
                findings.append(Finding(key, "unexpected", "key not in schema"))
    return Report(path=path, findings=findings)


def audit_file(env_path: Path, schema_path: Path, allow_unexpected: bool = True) -> Report:
    """Audit a dotenv file against a schema file on disk."""
    entries = parse_env(env_path.read_text(encoding="utf-8"))
    required = load_schema(schema_path)
    return audit(entries, required, path=str(env_path), allow_unexpected=allow_unexpected)

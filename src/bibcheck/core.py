"""Core BibTeX parsing and audit logic (standard library only)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

ENTRY_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.IGNORECASE)
FIELD_RE = re.compile(
    r"(\w+)\s*=\s*(\{(?:[^{}]|\{[^{}]*\})*\}|\"[^\"]*\"|[^,\n]+)", re.IGNORECASE
)

REQUIRED_FIELDS = {
    "article": ("author", "title", "journal", "year"),
    "inproceedings": ("author", "title", "booktitle", "year"),
    "book": ("author", "title", "publisher", "year"),
    "misc": ("title",),
}


@dataclass
class Entry:
    entry_type: str
    key: str
    fields: dict[str, str] = field(default_factory=dict)

    @property
    def doi(self) -> str:
        raw = self.fields.get("doi", "").strip().lower()
        raw = re.sub(r"^https?://(dx\.)?doi\.org/", "", raw)
        return raw.strip()

    @property
    def normalized_title(self) -> str:
        title = self.fields.get("title", "").lower()
        return re.sub(r"[^a-z0-9]+", " ", title).strip()


def _clean(value: str) -> str:
    value = value.strip().rstrip(",").strip()
    if value.startswith("{") and value.endswith("}"):
        value = value[1:-1]
    elif value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    return re.sub(r"\s+", " ", value).strip()


def parse_bibtex(text: str) -> list[Entry]:
    """Parse BibTeX entries. Handles nested braces one level deep."""
    entries: list[Entry] = []
    for match in ENTRY_RE.finditer(text):
        entry_type = match.group(1).lower()
        if entry_type in {"comment", "preamble", "string"}:
            continue
        # Find the matching closing brace for this entry.
        depth = 1
        i = match.end()
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[match.end(): i - 1]
        fields = {m.group(1).lower(): _clean(m.group(2)) for m in FIELD_RE.finditer(body)}
        entries.append(Entry(entry_type, match.group(2), fields))
    return entries


@dataclass
class Report:
    total: int
    duplicate_keys: list[str]
    duplicate_dois: dict[str, list[str]]
    duplicate_titles: dict[str, list[str]]
    missing_fields: dict[str, list[str]]
    warnings: dict[str, list[str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not (
            self.duplicate_keys
            or self.duplicate_dois
            or self.duplicate_titles
            or self.missing_fields
        )


def audit(entries: list[Entry]) -> Report:
    seen_keys: dict[str, int] = {}
    by_doi: dict[str, list[str]] = {}
    by_title: dict[str, list[str]] = {}
    missing: dict[str, list[str]] = {}
    warnings: dict[str, list[str]] = {}

    for entry in entries:
        seen_keys[entry.key] = seen_keys.get(entry.key, 0) + 1
        if entry.doi:
            by_doi.setdefault(entry.doi, []).append(entry.key)
        if entry.normalized_title:
            by_title.setdefault(entry.normalized_title, []).append(entry.key)
        required = REQUIRED_FIELDS.get(entry.entry_type, ("title", "year"))
        absent = [name for name in required if not entry.fields.get(name)]
        note = entry.fields.get("note", "").lower()
        if absent == ["journal"] and any(
            marker in note
            for marker in ("in review", "under review", "submitted", "preprint")
        ):
            # A manuscript still in review has no journal yet; warn, don't fail.
            warnings[entry.key] = absent
        elif absent:
            missing[entry.key] = absent

    return Report(
        total=len(entries),
        duplicate_keys=sorted(k for k, n in seen_keys.items() if n > 1),
        duplicate_dois={d: ks for d, ks in by_doi.items() if len(ks) > 1},
        duplicate_titles={t: ks for t, ks in by_title.items() if len(ks) > 1},
        missing_fields=missing,
        warnings=warnings,
    )


def render(report: Report) -> str:
    lines = [f"Entries checked: {report.total}"]
    if report.ok and not report.warnings:
        lines.append("No problems found.")
        return "\n".join(lines)
    for key in report.duplicate_keys:
        lines.append(f"DUPLICATE KEY: {key}")
    for doi, keys in sorted(report.duplicate_dois.items()):
        lines.append(f"DUPLICATE DOI {doi}: {', '.join(keys)}")
    for title, keys in sorted(report.duplicate_titles.items()):
        lines.append(f'DUPLICATE TITLE "{title}": {", ".join(keys)}')
    for key, absent in sorted(report.missing_fields.items()):
        lines.append(f"MISSING FIELDS {key}: {', '.join(absent)}")
    for key, absent in sorted(report.warnings.items()):
        lines.append(f"WARNING {key}: missing {', '.join(absent)} (noted as in review)")
    return "\n".join(lines)

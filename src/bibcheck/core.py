"""Core BibTeX parsing and audit logic (standard library only)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

ENTRY_RE = re.compile(r"@(\w+)\s*([{\(])\s*([^,\s]+)\s*,", re.IGNORECASE)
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
    duplicate_fields: list[str] = field(default_factory=list)

    @property
    def doi(self) -> str:
        raw = self.fields.get("doi", "").strip().lower()
        raw = re.sub(r"^https?://(dx\.)?doi\.org/", "", raw)
        raw = re.sub(r"^doi:\s*", "", raw)
        return raw.strip().rstrip(".,;")

    @property
    def normalized_title(self) -> str:
        title = self.fields.get("title", "").lower()
        title = unicodedata.normalize("NFKD", title)
        title = "".join(c for c in title if not unicodedata.combining(c))
        return re.sub(r"[^a-z0-9]+", " ", title).strip()


def _clean(value: str) -> str:
    value = value.strip().rstrip(",").strip()
    if value.startswith("{") and value.endswith("}"):
        value = value[1:-1]
    elif value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
    return re.sub(r"\s+", " ", value).strip()


def _entry_end(text: str, start: int, opener: str) -> int:
    """Index just past the entry's closing delimiter ({...} or (...))."""
    closer = "}" if opener == "{" else ")"
    depth = 1
    brace_depth = 0
    i = start
    while i < len(text) and depth:
        char = text[i]
        if opener == "(" and char == "{":
            brace_depth += 1
        elif opener == "(" and char == "}" and brace_depth:
            brace_depth -= 1
        elif brace_depth == 0 and char == opener:
            depth += 1
        elif brace_depth == 0 and char == closer:
            depth -= 1
        i += 1
    return i


def parse_bibtex(text: str) -> list[Entry]:
    """Parse BibTeX entries. Handles nested braces one level deep."""
    entries: list[Entry] = []
    special_re = re.compile(r"@(comment|preamble|string)\s*([{\(])", re.IGNORECASE)
    pos = 0
    while True:
        match = ENTRY_RE.search(text, pos)
        special = special_re.search(text, pos)
        if special and (not match or special.start() <= match.start()):
            # Skip the whole @comment/@preamble/@string body so examples
            # nested inside it are never parsed as real entries.
            pos = _entry_end(text, special.end(), special.group(2))
            continue
        if not match:
            break
        entry_type = match.group(1).lower()
        i = _entry_end(text, match.end(), match.group(2))
        pos = i
        body = text[match.end(): i - 1]
        fields: dict[str, str] = {}
        duplicate_fields: list[str] = []
        for m in FIELD_RE.finditer(body):
            name = m.group(1).lower()
            if name in fields and name not in duplicate_fields:
                duplicate_fields.append(name)
            fields[name] = _clean(m.group(2))
        entries.append(Entry(entry_type, match.group(3), fields, duplicate_fields))
    return entries


@dataclass
class Report:
    total: int
    duplicate_keys: list[str]
    duplicate_dois: dict[str, list[str]]
    duplicate_titles: dict[str, list[str]]
    missing_fields: dict[str, list[str]]
    warnings: dict[str, list[str]] = field(default_factory=dict)
    warning_titles: dict[str, list[str]] = field(default_factory=dict)
    field_warnings: dict[str, list[str]] = field(default_factory=dict)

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
    by_title: dict[str, list[Entry]] = {}
    missing: dict[str, list[str]] = {}
    warnings: dict[str, list[str]] = {}

    for entry in entries:
        seen_keys[entry.key] = seen_keys.get(entry.key, 0) + 1
        if entry.doi:
            by_doi.setdefault(entry.doi, []).append(entry.key)
        if entry.normalized_title:
            by_title.setdefault(entry.normalized_title, []).append(entry)
        required = REQUIRED_FIELDS.get(entry.entry_type, ("title", "year"))
        if entry.entry_type in {"online", "misc", "software", "manual"}:
            required = ("title",)
        present = dict(entry.fields)
        # biblatex aliases and common substitutes
        if present.get("journaltitle"):
            present.setdefault("journal", present["journaltitle"])
        if present.get("date") and not present.get("year"):
            year_match = re.search(r"\d{4}", present["date"])
            if year_match:
                present["year"] = year_match.group(0)
        if present.get("editor"):
            present.setdefault("author", present["editor"])
        if present.get("crossref"):
            # booktitle/year are inherited from the crossref target
            present.setdefault("booktitle", "crossref")
            present.setdefault("year", "crossref")
        absent = [name for name in required if not present.get(name)]
        note = entry.fields.get("note", "").lower()
        if absent == ["journal"] and any(
            marker in note
            for marker in ("in review", "under review", "submitted", "preprint")
        ):
            # A manuscript still in review has no journal yet; warn, don't fail.
            warnings[entry.key] = absent
        elif absent:
            missing[entry.key] = absent

    duplicate_titles: dict[str, list[str]] = {}
    warning_titles: dict[str, list[str]] = {}
    for title, group in by_title.items():
        if len(group) < 2:
            continue
        years = [e.fields.get("year", "").strip() for e in group]
        keys = [e.key for e in group]
        if all(years) and len(set(years)) == len(years):
            # Same title in different years is usually a conference abstract
            # presented repeatedly, not a duplicate record. Warn only.
            warning_titles[title] = keys
        else:
            duplicate_titles[title] = keys

    return Report(
        total=len(entries),
        duplicate_keys=sorted(k for k, n in seen_keys.items() if n > 1),
        duplicate_dois={d: ks for d, ks in by_doi.items() if len(ks) > 1},
        duplicate_titles=duplicate_titles,
        missing_fields=missing,
        warnings=warnings,
        warning_titles=warning_titles,
        field_warnings={
            e.key: e.duplicate_fields for e in entries if e.duplicate_fields
        },
    )


def render(report: Report) -> str:
    lines = [f"Entries checked: {report.total}"]
    if (
        report.ok
        and not report.warnings
        and not report.warning_titles
        and not report.field_warnings
    ):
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
    for title, keys in sorted(report.warning_titles.items()):
        lines.append(
            f'WARNING SAME TITLE "{title}": {", ".join(keys)} (different years)'
        )
    for key, names in sorted(report.field_warnings.items()):
        lines.append(f"WARNING {key}: duplicate field(s) {', '.join(names)}")
    return "\n".join(lines)

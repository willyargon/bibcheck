"""Command-line interface: bibcheck FILE.bib [--json]"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .core import audit, parse_bibtex, render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bibcheck",
        description="Audit a BibTeX file for duplicate keys/DOIs/titles and missing fields.",
    )
    parser.add_argument("file", help="Path to a .bib file")
    parser.add_argument("--json", action="store_true", help="Emit the report as JSON")
    args = parser.parse_args(argv)

    try:
        text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"bibcheck: cannot read {args.file}: {exc.strerror or exc}",
              file=sys.stderr)
        return 2
    report = audit(parse_bibtex(text))
    if args.json:
        print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
    else:
        print(render(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())

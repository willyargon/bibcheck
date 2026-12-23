# bibcheck

A tiny, dependency-free command-line tool that audits BibTeX files before you
submit a paper. It catches the problems that silently break reference lists:

- duplicate citation keys
- duplicate DOIs (including `https://doi.org/...` vs bare DOI forms)
- duplicate titles (case- and punctuation-insensitive)
- missing required fields per entry type (e.g. an `@article` without a journal)

## Install

```bash
pip install bibcheck        # once published to PyPI
# or, from a clone:
pip install -e .
```

Requires Python 3.10+. No third-party dependencies.

## Usage

```bash
bibcheck references.bib
bibcheck references.bib --json   # machine-readable report for CI
```

Exit code is `0` when the file is clean and `1` when problems are found, so it
drops straight into a pre-commit hook or CI step:

```yaml
- run: bibcheck references.bib
```

Example output:

```
Entries checked: 3
DUPLICATE DOI 10.1000/xyz123: smith2024, smith2024copy
MISSING FIELDS lee2023: booktitle
```

## Why

Reference managers happily accumulate the same paper twice under different
keys, and LaTeX only warns about some of it. `bibcheck` gives one fast,
scriptable pass over the `.bib` file so duplicates are caught in review, not
in proofs.

## Roadmap

- [ ] Crossref DOI existence/metadata check (opt-in, network)
- [ ] Unused-entry detection against `.tex` sources
- [ ] Author-name consistency report
- [ ] `--fix` mode for safe automatic deduplication

## Contributing

Issues and pull requests are welcome. Please include a minimal `.bib` snippet
that reproduces any parsing bug. Run the test suite with:

```bash
python -m pytest
```

## License

MIT — see [LICENSE](LICENSE).

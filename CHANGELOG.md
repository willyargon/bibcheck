# Changelog

## 0.2.1

Found by a bulk audit of 11 real bibliographies (2,524 entries) plus 417
fuzz runs (mutations, truncations, garbage, pathological inputs; no
crashes):

- Entries delimited with parentheses, `@article(...)`, are now parsed
  instead of silently skipped.
- A field repeated within one entry now produces a WARNING instead of
  silently overwriting.
- The CLI reports unreadable files with a plain message and exit code 2
  instead of a traceback.

## 0.2.0

Found by auditing seven real bibliographies (2,200+ entries) plus an
edge-case suite:

- DOI normalization now strips a `doi:` prefix and trailing punctuation,
  so `doi:10.1000/ABC.` matches `https://doi.org/10.1000/abc`.
- Examples nested inside `@comment`/`@preamble`/`@string` bodies are no
  longer parsed as real entries.
- biblatex aliases count: `journaltitle` satisfies journal, `date`
  satisfies year, `editor` satisfies author; `crossref` entries inherit
  booktitle/year; `@online`/`@software`/`@manual` need only a title.
- Title comparison ignores accents (Étude = Etude).

## 0.1.2

- Same title in different years now warns instead of failing: repeated
  conference abstracts legitimately share a title across years. Same title
  in the same year is still reported as a duplicate. Found by auditing a
  real 165-entry, DOI-dense physics bibliography.

## 0.1.1

- Articles noted as "in review" / "under review" / "submitted" / "preprint"
  now warn instead of failing when the journal field is missing, since a
  manuscript under review has no journal yet. Found by auditing a real
  125-entry bibliography (CSDMS references).

## 0.1.0

- Initial release: duplicate key/DOI/title detection, missing-field checks,
  text and JSON reports, CI-friendly exit codes.

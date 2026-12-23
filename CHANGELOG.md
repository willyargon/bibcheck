# Changelog

## 0.1.1

- Articles noted as "in review" / "under review" / "submitted" / "preprint"
  now warn instead of failing when the journal field is missing, since a
  manuscript under review has no journal yet. Found by auditing a real
  125-entry bibliography (CSDMS references).

## 0.1.0

- Initial release: duplicate key/DOI/title detection, missing-field checks,
  text and JSON reports, CI-friendly exit codes.

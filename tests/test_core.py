from bibcheck.core import audit, parse_bibtex

SAMPLE = """
@article{smith2024,
  author = {Smith, Jane},
  title = {A Study of {Nested} Braces},
  journal = {Journal of Examples},
  year = {2024},
  doi = {10.1000/xyz123}
}
@article{smith2024copy,
  author = {Smith, Jane},
  title = {A study of nested braces},
  journal = {Journal of Examples},
  year = {2024},
  doi = {https://doi.org/10.1000/XYZ123}
}
@inproceedings{lee2023,
  author = {Lee, Kim},
  title = {Missing Venue Paper},
  year = {2023}
}
"""


def test_parse_counts_entries():
    assert len(parse_bibtex(SAMPLE)) == 3


def test_duplicate_doi_and_title_detected():
    report = audit(parse_bibtex(SAMPLE))
    assert "10.1000/xyz123" in report.duplicate_dois
    assert report.duplicate_titles


def test_missing_booktitle_detected():
    report = audit(parse_bibtex(SAMPLE))
    assert report.missing_fields["lee2023"] == ["booktitle"]


def test_clean_file_is_ok():
    clean = "@misc{a, title={Only Title}}"
    assert audit(parse_bibtex(clean)).ok


def test_in_review_article_warns_instead_of_failing():
    bib = "@article{a, author={A}, title={T}, year={2026}, note={in review}}"
    report = audit(parse_bibtex(bib))
    assert report.ok
    assert report.warnings == {"a": ["journal"]}
    assert not report.missing_fields


def test_same_title_different_years_warns_instead_of_failing():
    bib = (
        "@misc{a, title={Same Title}, year={2022}}\n"
        "@misc{b, title={Same title}, year={2025}}"
    )
    report = audit(parse_bibtex(bib))
    assert report.ok
    assert report.warning_titles == {"same title": ["a", "b"]}
    assert not report.duplicate_titles


def test_same_title_same_year_still_fails():
    bib = (
        "@misc{a, title={Same Title}, year={2024}}\n"
        "@misc{b, title={Same title}, year={2024}}"
    )
    report = audit(parse_bibtex(bib))
    assert not report.ok
    assert report.duplicate_titles == {"same title": ["a", "b"]}

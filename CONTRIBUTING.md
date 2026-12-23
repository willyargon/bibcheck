# Contributing

Thanks for helping improve bibcheck.

- **Bug reports:** open an issue with a minimal `.bib` snippet that reproduces
  the problem, plus the command you ran and its output.
- **Features:** open an issue first so we can agree on scope; small, focused
  pull requests merge fastest.
- **Tests:** every parser change needs a test in `tests/`. Run
  `python -m pytest` before submitting.
- **Style:** standard library only, type hints on public functions, no new
  runtime dependencies without discussion.

# QA guide for the review-loop pilot

This branch is a disposable, synthetic fixture for live verification of the
review-loop controller. Its only application code is `pilot_fixture/`.

## Checks

- Run `python -m unittest discover -s pilot_fixture -p test_*.py` from the
  repository root. This is a synthetic local check.
- Do not infer a passing web, desktop, deployment, or production check from
  this unit test. Those checks are untested for this fixture.

## URLs and roles

- No application URL or login is needed.
- No user or administrator account is needed.

## Fixtures and preservation

- `pilot_fixture/calculator.py` and its unit test are disposable sample code.
- Do not access, change, or delete unrelated repository files or data.
- Do not deploy, send messages, import data, or call external services.
- The pilot PR may be changed only through the explicit publish step after
  the local diff and report are reviewed.

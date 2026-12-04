# Contributing

Thanks for helping with LernTausch.

## Development setup

Requirements: Python 3.13+, git. Home Assistant itself is **not** required for
the test suite; `tests/ha/conftest.py` installs a small shim.

```bash
python -m pip install pytest pytest-asyncio ruff mypy
```

## Checks before a pull request

```bash
pytest -q
ruff check custom_components tests
mypy --strict custom_components/lerntausch/logic
```

All three must be green. CI runs the same commands on every push and pull
request (`.github/workflows/tests.yml`).

## Project conventions

- One Arbeitspaket (AP) per change; keep the scope focused.
- Python files stay at or below 400 lines, TypeScript files at or below 500.
- Update `docs/STATUS.md` when an AP is completed.
- Document changes to services or the WebSocket API in `docs/`.
- Never commit secrets, personal data or generated build output.

## Commit and pull request style

Use a short imperative summary, optionally prefixed with the AP number, for
example `AP12: sensors + actionable notifications`. Pull requests should explain
what changed, why, and how it was tested.

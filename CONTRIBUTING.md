# Contributing

Thanks for helping with LernTausch.

## Development setup

Requirements: Python 3.13+, Node 22, git. Home Assistant itself is **not**
required for the main test suite; `tests/ha/conftest.py` installs a small shim.
`tests/realha` runs against a real Home Assistant (Python 3.14) when one is
installed.

```bash
python -m pip install --upgrade pip   # pip 25.1+ reads dependency groups
python -m pip install --group dev
```

## Checks before a pull request

```bash
pytest -q
ruff check custom_components tests
mypy --strict custom_components/lerntausch
python scripts/check_version.py
cd frontend && npm ci && npm run check && npm test && npm run build
```

All of them must be green, and the built `lerntausch-cards.js` must be committed. CI runs the same commands on every push and pull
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

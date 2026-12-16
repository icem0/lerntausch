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

## A change is done when it is live

A change counts as finished only when it has **reached the user**:

1. it is on `main` (a merged pull request -- pushing to `main` is not allowed);
2. the release is published (`gh release list` shows the new version; the
   auto-release workflow built the archive);
3. the user can update (the Marketplace offers the new version).

So after every green run: bump the version markers
(`python scripts/check_version.py` names them), write
`docs/RELEASE-v<version>.md`, open the pull request, wait for the checks, merge
-- and only then report it as done. The user does not go looking for the
branch. The rule and the way it is done stand in [`soul.md`](soul.md) and
[`AGENTS.md`](AGENTS.md).

## Commit and pull request style

Use a short imperative summary, optionally prefixed with the AP number, for
example `AP12: sensors + actionable notifications`. Pull requests should explain
what changed, why, and how it was tested.

# LernTausch

[![tests](https://github.com/lerntausch/lerntausch/actions/workflows/tests.yml/badge.svg)](https://github.com/lerntausch/lerntausch/actions/workflows/tests.yml)
[![hassfest](https://github.com/lerntausch/lerntausch/actions/workflows/hassfest.yml/badge.svg)](https://github.com/lerntausch/lerntausch/actions/workflows/hassfest.yml)
[![hacs](https://github.com/lerntausch/lerntausch/actions/workflows/hacs.yml/badge.svg)](https://github.com/lerntausch/lerntausch/actions/workflows/hacs.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Home Assistant custom integration and Lovelace card. Kids solve learning tasks to
unlock privileges.

> **Status:** in development (v0.1.0). The integration and its tests are usable,
> but the frontend cards are still being built. See [docs/STATUS.md](docs/STATUS.md).

## Installation

LernTausch is a **HACS custom repository**, not part of the HACS default store.

1. Install [HACS](https://hacs.xyz/) if you have not already.
2. In HACS open **Integrations**, use the three-dot menu and choose
   **Custom repositories**.
3. Add `https://github.com/lerntausch/lerntausch` with category **Integration**.
4. Install **LernTausch**, then restart Home Assistant.
5. Add the integration under **Settings > Devices & services > Add integration >
   LernTausch**.

Manual installation: copy `custom_components/lerntausch/` into your Home
Assistant `config/custom_components/` directory and restart.

Requires Home Assistant 2025.1 or newer and Python 3.13.

## Documentation

- [Project status and roadmap](docs/STATUS.md)
- [WebSocket API](docs/ws_api.md)
- [ChoreOps integration notes](docs/choreops_api.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Development

```bash
python -m pip install pytest pytest-asyncio ruff mypy
pytest -q
ruff check custom_components tests
mypy --strict custom_components/lerntausch/logic
```

Repository layout:

| Path | Content |
|------|---------|
| `custom_components/lerntausch/` | Home Assistant integration |
| `custom_components/lerntausch/logic/` | Pure Python domain logic |
| `frontend/` | Lovelace card sources |
| `tests/` | pytest suites (logic + HA shim) |
| `docs/` | Status, protocol and research notes |

## License

[MIT](LICENSE)

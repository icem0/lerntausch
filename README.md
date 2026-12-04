# LernTausch

[![tests](https://github.com/icem0/lerntausch/actions/workflows/tests.yml/badge.svg)](https://github.com/icem0/lerntausch/actions/workflows/tests.yml)
[![hassfest](https://github.com/icem0/lerntausch/actions/workflows/hassfest.yml/badge.svg)](https://github.com/icem0/lerntausch/actions/workflows/hassfest.yml)
[![hacs](https://github.com/icem0/lerntausch/actions/workflows/hacs.yml/badge.svg)](https://github.com/icem0/lerntausch/actions/workflows/hacs.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Home Assistant custom integration and Lovelace card. Kids solve learning tasks to
unlock privileges.

> **Status:** in development (v0.1.0). The integration and its tests are usable,
> but the frontend cards are still being built. See [docs/STATUS.md](docs/STATUS.md)
> and [docs/marketplace.md](docs/marketplace.md).

<!-- ha-marketplace:exclude-start -->
[![Open in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=icem0&repository=lerntausch&category=integration)
[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=lerntausch)

## Installation

Use Home Assistant's built-in **Marketplace** from Home Assistant 2026.11 on:

1. Open **Settings > Marketplace**.
2. Use **Add from link** and enter `icem0/lerntausch` or the full repository URL.
3. Select **Install** on the LernTausch page.
4. The integration opens its config flow directly, without a restart.
5. Complete setup under **Settings > Devices & services**.

The Lovelace card is bundled with the integration and registers itself once the
integration is set up.

Requires Home Assistant 2026.11 or newer and Python 3.13.
<!-- ha-marketplace:exclude-end -->

## Documentation

- [Project status and roadmap](docs/STATUS.md)
- [Home Assistant Marketplace distribution](docs/marketplace.md)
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

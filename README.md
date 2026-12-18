# LernTausch

[![tests](https://github.com/icem0/lerntausch/actions/workflows/tests.yml/badge.svg)](https://github.com/icem0/lerntausch/actions/workflows/tests.yml)
[![hassfest](https://github.com/icem0/lerntausch/actions/workflows/hassfest.yml/badge.svg)](https://github.com/icem0/lerntausch/actions/workflows/hassfest.yml)
[![hacs](https://github.com/icem0/lerntausch/actions/workflows/hacs.yml/badge.svg)](https://github.com/icem0/lerntausch/actions/workflows/hacs.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Home Assistant custom integration and Lovelace cards. Kids solve learning tasks to
unlock privileges -- and collect points, levels and badges while they do.

![The card of the child](docs/bilder/karte-kind.png)

![The card of the parents](docs/bilder/karte-eltern.png)

> **Status:** v0.22.2. The dashboard has **two cards** -- the card of the
> child (level, points, streak, badges and the open task) and the card of the
> parent (the open approvals and the state of every child). Setup, options,
> child/task/rule/parent/reward subentries, per-child entities, the task
> catalog, the parent approval, the entity rewards, the config panel and the
> configuration export/import are usable. See [docs/STATUS.md](docs/STATUS.md) and
> [docs/marketplace.md](docs/marketplace.md).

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

The Lovelace cards are bundled with the integration and register themselves
once the integration is set up:

| Card | For | What it shows |
|------|-----|---------------|
| `custom:lerntausch-child-card` | the child | level, points, streak, badges, the open task and what the rotation waits for |
| `custom:lerntausch-parent-card` | the parents | the answers that wait for a confirmation (with the reward they would unlock) and the state of every child |

Add them with **Edit dashboard > Add card > "By card" tab > search "LernTausch"**.
The child card's editor lists the children **by name**; "Automatic" (the
default) shows the child that is logged in with its own account, so a child's
tablet needs no setting at all.

The old type `custom:lerntausch-cards` still works -- it is the card of the
child now.

The module registers a **card feature** as well, so the progress of a child can
be attached to a tile card -- or to a Mushroom card, whose `features:` take it
too:

```yaml
type: tile
entity: sensor.lerntausch_anna_status   # entry "LernTausch", child "Anna"
features:
  - type: custom:lerntausch-progress
```

Entity ids combine the **entry and the child** (`sensor.<entry>_<child>_status`);
there is no short `sensor.anna_status`.

The feature shows the phase of the child in words, the attempts and the due
window -- and nothing at all for an entity that is not a LernTausch status
sensor.

Ready-made dashboards (parents, a child's tablet, Mushroom) are in
[`docs/beispiele/`](docs/beispiele/README.md).

Requires Home Assistant 2026.11 or newer and Python 3.13.
<!-- ha-marketplace:exclude-end -->

## Setting up a child

Every child is a **Home Assistant user of their own**. Under
**Settings > Devices & services > LernTausch > Configure**, add a child with
three fields:

| Field | What it is |
|---|---|
| **Home Assistant account** | A dropdown of the accounts this Home Assistant knows -- pick the child's own account, so the child logs in and sees only their own data. |
| **Birth year** | The class (Jahrgangsstufe) is derived from it: a child enters school in the year they turn six, and the school year starts on 1 August. |
| **School type** | Grundschule, Mittelschule, Realschule or Gymnasium. |

The name comes with the account, and the child's internal id is derived from
that name -- so no name and no id are ever typed. The privileges a child has
come from the **rules** (which tasks unlock which privilege), not from the child
form.

Parents are Home Assistant users with admin rights; they see every child and can
offer challenges, change grades and clear lockouts.

## For parents

The **parent card** (`custom:lerntausch-parent-card`) shows

- the **open approvals** -- the answers that wait for a confirmation, grouped
  per child, each with the answer the child gave and **what the confirmation
  unlocks**, with an **approve** and a **deny** button each (and a "approve
  all" button above the list);
- **every child** with its level, its points, its streak, the tasks of the
  week and the quick actions (offer a task, clear a lockout).

The card needs no selection: it speaks for all the children of the entry. An
account that is no parent account gets a sentence instead of an empty card.
- **The config panel** -- under **Settings > Devices & services > LernTausch**
  there is a page that shows the whole configuration at once: the children, the
  tasks, the rules, the rewards, the ChoreOps mappings, the ChoreOps rewards
  and the parents. It is **read-only**: the subentry forms stay the way the
  configuration is changed.
- **Export and import** -- two parent-only actions write the entry's
  configuration to a document (JSON or CSV) and read such a document back.
  The document carries the configuration only -- no progress, no class and no
  parent, reward or ChoreOps settings.
- **Task exchange** -- two parent-only actions export and import *tasks only*
  in the `lerntausch.tasks` format (JSON, or a CSV with Anki-style
  `#separator:` headers): number, choice, short answer and Anki-style cloze
  (`{{c1::Berlin}}`). Every task must have exactly one machine-checkable
  solution; an ambiguous task refuses the whole document. See
  [docs/aufgaben_austausch.md](docs/aufgaben_austausch.md).

Details: [docs/elternanleitung.md](docs/elternanleitung.md).

## ChoreOps (optional)

LernTausch can be linked to [ChoreOps](https://github.com/ccpk1/ChoreOps), the
reward system whose rewards become learning tasks. Three steps:

1. Install and set up **ChoreOps 1.6.0 or newer** -- that is the release the
   bridge is built and tested against.
2. Add the **ChoreOps mapping** for the child: the LernTausch child becomes a
   ChoreOps user and a privilege becomes a ChoreOps reward. The mapping is what
   links the two -- without it, LernTausch never calls ChoreOps. The call
   names the deciding Home Assistant account; no approver is configured.
3. The bridge runs: a reward the child claims in ChoreOps becomes a learning
   task, and the parent's approval is reported back to ChoreOps.

**KidsChores is not connected any more.** LernTausch speaks only to the
`choreops` domain. ChoreOps is the official successor of KidsChores and
imports the old storage keys itself when it is set up.

Details: [docs/choreops_api.md](docs/choreops_api.md) and
[docs/elternanleitung.md](docs/elternanleitung.md).

## Documentation

- **[Anleitung für Eltern](docs/elternanleitung.md)** — wie du ein Kind anlegst, Aufgaben
  und Regeln einrichtest und die Karte im Alltag benutzt
- [Project status and roadmap](docs/STATUS.md)
- [Home Assistant Marketplace distribution](docs/marketplace.md)
- [WebSocket API](docs/ws_api.md)
- [ChoreOps integration notes](docs/choreops_api.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Development

```bash
python -m pip install --upgrade pip   # pip 25.1+ reads dependency groups
python -m pip install --group dev     # pytest, ruff, mypy, probatio, … (pyproject.toml)
pytest -q
ruff check custom_components tests
mypy --strict custom_components/lerntausch
cd frontend && npm ci && npm test     # Node 22
```

Against a real Home Assistant (Python 3.14), as the CI job `realha` does:

```bash
python -m pip install pytest homeassistant==2026.11.0
pytest -q tests/realha
```

Repository layout:

| Path | Content |
|------|---------|
| `custom_components/lerntausch/` | Home Assistant integration |
| `custom_components/lerntausch/logic/` | Pure Python domain logic |
| `frontend/` | Lovelace card sources |
| `tests/` | pytest suites (logic, HA shim, real Home Assistant in `tests/realha`) |
| `docs/` | Status, protocol and research notes |

## License

[MIT](LICENSE)

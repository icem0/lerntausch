# AGENTS.md — wie in diesem Repo gearbeitet wird

**Die eine Regel, die zählt, steht in [`soul.md`](soul.md): „Fertig heißt: live."**
Nach **jedem** erfolgreichen Lauf wird veröffentlicht — PR auf `main` mergen,
Version bumpen, Release veröffentlichen — und **erst dann** „fertig" gemeldet.
Der Nutzer prüft nicht selbst nach; er soll das Update benutzen können.

Kurz:

- `pytest -q`, `ruff check custom_components tests`,
  `mypy --strict custom_components/lerntausch`, `python scripts/check_version.py`,
  `cd frontend && npm run check && npm test && npm run build` — alles grün,
  dann `npm run build` **mit**committen (der Bundle gehört ins Repo).
- Pushen auf `main` ist verboten: **Branch → PR → Checks abwarten → mergen**.
- Für ein Update beim Nutzer: **alle neun Versionsmarker** bumpen
  (`scripts/check_version.py` sagt, wo), `docs/RELEASE-v<version>.md` schreiben,
  den `CHANGELOG.md`-Abschnitt anlegen. Erst dann ist das Release live.
- Konventionen des Repos, der Zeilenbudget (Python 400, TypeScript 500) und die
  Arbeitsweise stehen in [`CONTRIBUTING.md`](CONTRIBUTING.md) und
  [`docs/STATUS.md`](docs/STATUS.md).

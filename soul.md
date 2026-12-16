# soul.md — die eine Regel, die zählt

## „Fertig" heißt: **live**

Ein Lauf ist erst fertig, wenn die Änderung **beim Nutzer angekommen** ist:

1. Der Fix liegt auf **`main`** — als gemergter PR, nicht als lokaler Commit
   und nicht auf einem Branch.
2. Das **Release ist veröffentlicht**: `gh release list` zeigt die neue Version,
   und der Auto-Release-Workflow hat das Zip gebaut und angehängt.
3. Das **Update ist verfügbar**: die Version, die der Nutzer in seiner
   Home Assistant sieht (Panel-Kopfzeile, „LernTausch v0.19.2"), ist die neue.

Nach jedem erfolgreichen Testlauf gilt das **ohne Ausnahme**. Kein „ich bin
fertig, schau mal nach". Fertig melden und den Nutzer dann suchen lassen heißt
verlorene Zeit: die Zeit, in dem niemand den Nutzen hat. Der Nutzer muss das
Update **benutzen** können, nicht die_diff lesen.

## Wie das hier läuft

- **Pushen auf `main` ist verboten** (Repo-Regel: „Changes must be made through
  a pull request"). Der Weg ist immer: Branch → PR → Checks abwarten → mergen.
- **Die Checks sind Pflicht** (vier required status checks: HACS-Validierung,
  hassfest, Manifest/HACS.json, pytest + ruff + mypy, Config-Flow und echtes
  Home Assistant). Ein PR ohne grüne Checks geht nicht hinein — also abwarten
  und dann mergen, nicht „geht schon".
- **Nach dem Merge auf `main`** läuft `.github/workflows/auto-release.yml`. Es
  taggt und veröffentlicht **nur**, wenn die Manifest-Version noch kein Tag
  hat. Für „live" muss also die Version mitgebumped werden — **alle neun
  Marker** (`python scripts/check_version.py` prüft sie: `manifest.json`,
  `const.FRONTEND_VERSION`, `pyproject.toml`, `frontend/package.json` +
  `package-lock.json`, `MODULE_VERSION`, das **gebaute** Modul (Banner und
  `?v=`-Handle), `README.md`, `docs/STATUS.md`) — und die Release-Notiz
  `docs/RELEASE-v<version>.md` sowie der Abschnitt im `CHANGELOG.md` müssen
  mit.
- **Der gebaute Frontend-Bundle** (`custom_components/lerntausch/frontend/lerntausch-cards.js`)
  ist Teil des Commits: nach einer Änderung in `frontend/src` `npm run build`
  laufen lassen, sonst liefert der Browser die alte Seite (der `?v=`-Handle
  bleibt derselbe, wenn nur der Bundle alt ist).
- **Der Nutzer prüft nicht selbst nach.** Am Ende steht nicht „ich habe das
  gepusht", sondern „v0.19.2 ist veröffentlicht, bitte über den Marketplace
  aktualisieren und Home Assistant neu starten" — und das ist vorher auch
  geprüft (`gh release list`, `gh pr checks`).

## Was ich nicht mehr tun werde

- Nach einem erfolgreichen Lauf „fertig" melden, ohne dass es live ist.
- Den Nutzer suchen lassen, ob der PR gemergt, das Release erstellt und das
  Update verfügbar ist.
- Änderungen nur lokal liegen lassen („der Branch ist gepusht") und das als
  erledigt darstellen.

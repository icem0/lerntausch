# Home Assistant Marketplace: Distribution of LernTausch

Decision: distribute LernTausch as **one Marketplace integration repository** that
bundles the Lovelace card. Do not split it into an integration repo and a separate
dashboard/plugin repo for v0.1.0.

## Marketplace state (as of December 2026)

- Home Assistant 2026.11 built HACS into **Settings > Marketplace**; it works on every
  installation type and needs no separate install.
- Home Assistant 2026.11 and newer blocks the former HACS custom integration. Existing
  HACS installs migrate automatically.
- The Marketplace catalog still uses the HACS repository (`hacs/default`), `hacs.json`,
  the HACS action and the same integration folder layout.
- Since 2026-12-01, new integrations are no longer accepted directly into Home Assistant
  Core; new projects start in the Marketplace.
- Catalog publication requires a published GitHub release plus green HACS and hassfest
  runs. Catalog reviews can take a long time. Until a repository is in the catalog, users
  can add it by repository link as a custom repository.
- A repository is one item of one type. For an integration the installed payload is the
  first folder under `custom_components/`.

## Why one repository fits LernTausch

- The card needs the integration data, services and WebSocket commands to be useful.
- One install means one version and one update entity.
- The built card can live inside the integration folder:
  `custom_components/lerntausch/frontend/lerntausch-cards.js`.
- Marketplace integration installation copies that folder and everything inside it.
- The Marketplace does not automatically register a bundled integration card as a
  dashboard resource; the integration registers the card itself.

## Integration/card loading plan

1. `async_setup_entry` registers a static path from the integration folder:
   `/lerntausch/frontend` maps to `custom_components/lerntausch/frontend/`.
2. The integration adds the module URL to the frontend, with a cache-busting query:
   `/lerntausch/frontend/lerntausch-cards.js?v=<version>`.
3. On unload/remove, the URL is removed from the frontend again.
4. User state remains in Home Assistant storage under `lerntausch.data`; the
   integration folder may be replaced during Marketplace updates.

## Marketplace metadata

`manifest.json` should include:

- `version` matching the published GitHub release.
- `documentation` pointing to the README.
- `issue_tracker` pointing to GitHub issues.
- `codeowners` pointing to the GitHub maintainer.
- `categories`: for LernTausch the closest known category is
  `productivity_information` because there is no dedicated education category.

`hacs.json` should include at least:

```json
{
  "name": "LernTausch",
  "homeassistant": "2026.11.0"
}
```

The Home Assistant minimum must reflect the release that was actually tested against
Core. It can be increased later per release.

## Release and catalog sequence

1. Finish AP12/AP13-16 for the initial card.
2. Run local checks, hassfest and HACS validation on the release candidate.
3. Publish tag `v0.1.0` as a full GitHub release, not only a tag.
4. Users add the repository by link immediately through the Marketplace link.
5. Open a catalog pull request against `hacs/default` (`integration` file) with:
   - repository: `icem0/lerntausch`
   - latest release link
   - green HACS action run
   - green hassfest run
   - complete PR checklist

## Catalog pull request checklist (AP23)

The checklist for the pull request against `hacs/default` (file `integration`), as of
December 2026. Check it against the current publishing guide
(<https://hacs.xyz/docs/publish/include>) right before opening the pull request; the
guide may have changed.

| # | Requirement | Where LernTausch stands |
|---|-------------|-------------------------|
| 1 | Public GitHub repository, not archived, issues enabled | yes (`icem0/lerntausch`) |
| 2 | Repository **description** set | yes: "Home Assistant integration and Lovelace card: kids solve learning tasks to unlock privileges" |
| 3 | Repository **topics** set | yes: `education`, `hacs`, `home-assistant`, `homeassistant-integration` |
| 4 | README with what it does and how to use it; **images** help the review | README yes; screenshots still missing -- add them before the pull request |
| 5 | `hacs.json` in the root with `name` (and `homeassistant`) | yes (`2026.11.0`, `render_readme`, `country: DE`) |
| 6 | `manifest.json` with `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners` | yes; `scripts/check_version.py` keeps `version` in step |
| 7 | One integration folder under `custom_components/` | yes (`custom_components/lerntausch/`) |
| 8 | Brand images | yes, local: `custom_components/lerntausch/brand/icon.png`, `icon@2x.png` |
| 9 | A **full GitHub release** (not only a tag), not a pre-release | yes, `auto-release.yml` publishes one per version |
| 10 | HACS action green **without `ignore`** | `hacs.yml`, green on `main` |
| 11 | hassfest green | `hassfest.yml`, green on `main` |
| 12 | Pull request from a fork branch (not the fork's default branch), the repository added in **alphabetical order**, the pull request template filled in completely | to do when the pull request is opened |
| 13 | The person opening the pull request is the owner or a major contributor | Matthias (`icem0`) |

Until the catalog has accepted the pull request, users add the repository by link
(the Marketplace badge in the README).

## Alternatives considered

### Separate card repository

Pros: the card is discoverable in the Dashboard section and updates independently.
Cons: two installs, version coupling, two catalog PRs and no independent user value
without the integration.

### App / add-on repository

No. Marketplace does not install apps or add-ons, and LernTausch is an integration
plus frontend UI inside Home Assistant, not a separate application.

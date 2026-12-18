# Release v0.23.0 -- Reset functions for parents

## What changes

- **Reset values** page in the panel: the small link "Reset values ..." next to the
  link to the settings opens it. It is not on the tab bar on purpose.
  - **Reset the grade of a subject**: removes all exercise rounds of the child in that
    subject (also the running one), so the subject grade starts over.
  - **Reset all values of a child**: removes all rounds, task attempts, points, level,
    streaks, badges, unlocked privileges and lockouts. Name, class, account and task
    assignment stay; rewards already in ChoreOps are not touched.
  - Both ask first. For a whole child you have to type its name.
- **Restart a running exercise** (button "Restart" on the exercises page) now asks
  first and also removes the open tasks of the round.
- New WebSocket command `lerntausch/reset_values` (parents only), see `docs/ws_api.md`.

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.23.0** must be shown next to "LernTausch" at the top of the panel.

## Checked

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` and the frontend build.

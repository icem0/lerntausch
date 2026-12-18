# Release v0.22.3 -- Documentation: README, task format, dark-mode screenshots

## What changes

- **README in English**: what LernTausch is, what it does and how to install it
  from the Marketplace.
- **Task format reference** (`docs/task-format.md`): all fields, types, required
  fields and limits of the `lerntausch.tasks` JSON/CSV format, the validation
  rules, a JSON Schema (`docs/tasks.schema.json`) and a complete example
  (`docs/beispiele/tasks-complete.json`).
- **Screenshots** of the child card, the parent card and the panel, re-made in
  dark mode with the English UI.

No behaviour of the integration changes.

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.22.3** must be shown next to "LernTausch" at the top of the panel.

## Checked

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` and the frontend build.
- The new example and the JSON Schema are tested together with the code.

# Release v0.25.0 -- Solution hint and tip

## What changes

- New optional task field **`solution_hint`**: how to enter the result (`12,4 g`,
  `34,34 km`). Shown with the question; part of the JSON format, the JSON Schema,
  the CSV columns, the example and `docs/task-format.md`.
- New optional task field **`tip`**: a small nudge. The child card shows
  **Give me a tip** for tasks that have one and loads the tip only on request.
- Hint and tip may not contain the solution (numbers are compared by value).

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.25.0** must be shown next to "LernTausch" at the top of the panel.

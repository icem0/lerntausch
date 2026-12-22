# Release v0.26.0 -- Title, school type and tag management

## What changes

- New optional task fields **`title`** (a short name in the panel's lists, never
  shown to the child) and **`school_type`** (`grundschule`, `mittelschule`,
  `realschule`, `gymnasium`) in the JSON format, the JSON Schema, the CSV columns,
  the example and `docs/task-format.md`.
- **`tags`** may be a list or one comma-separated text; CSV exports write commas.
- **Tag management** on the Tasks page: see the tags of your own tasks with their
  counts, rename, merge or delete them. Exercise filters are updated; a tag an
  exercise still filters by is not deleted.

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.26.0** must be shown next to "LernTausch" at the top of the panel.

# Release v0.23.1 -- Task ids are optional on import

## What changes

- **No more invented ids.** In a task document (JSON or CSV) the `id` of a note
  can be left out. The import then
  - **updates** the existing task that has the same kind and question
    (case and accents ignored) and a subject that does not contradict, or
  - gives the note a **new id derived from its content** (`t-` and 10 hex
    digits). The same note always gets the same id, so importing a file twice
    never duplicates.
- A note **with** an id works as before: a known id updates the task, an
  unknown id is taken over.
- Two notes in one document without id and with identical content are refused
  as a duplicate.
- Reference: `docs/task-format.md`, section "Ids". The JSON Schema and the
  complete example no longer require an id.

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.23.1** must be shown next to "LernTausch" at the top of the panel.

## Checked

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` and the frontend build.
- New tests for derived ids, matching, subjects, cloze gaps, CSV without id.

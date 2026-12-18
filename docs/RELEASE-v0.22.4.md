# Release v0.22.4 -- Clearer wording for the parent card's task button

## What changes

- The parent card's button **"Offer a challenge"** (German: "Aufgabe stellen") is now
  **"Start next task"** ("Nächste Aufgabe starten"). LernTausch works with exercises:
  the button starts the next task of the child's running exercise, it does not hand
  out a single task of its own.
- The button is disabled while the child has an open task or an answer that waits
  for approval (the action refused it then anyway).
- The button entity, the action and the child's "no open task" notification use the
  same words. Existing entity ids do not change.

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.22.4** must be shown next to "LernTausch" at the top of the panel.

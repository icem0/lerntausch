# Release v0.27.0 -- the class of a child is configured and counts up on its own

## What changes

The class of a child used to be **calculated only**: the child form asked for the
**birth year** and the class followed from it (a child enters school at six, the
school year started on 1 August). A child who starts school at another age, or
who changes school, had no way to say so -- changing the birth year to fix the
class also changed the age of the child.

- **The child form gained a "Klassenstufe" field** (Klasse 1 to Klasse 12): a
  parent names the class the child is in **now**, under *Settings > Devices &
  services > LernTausch > Configure > Kind bearbeiten*.
- **The class counts up on its own.** LernTausch stores the class together with
  the school year it was set for -- its **anchor** (`grade`, `grade_school_year`).
  From the anchor the class is raised by one per school year: a child set to
  Klasse 3 for the school year 2025/26 is a 4 from 1 September 2026 on and a 5
  from 1 September 2027 on. One setting is enough for the whole time at school,
  and it stays inside Klasse 1..12.
- **The school year now starts on 1 September**, not on 1 August -- the German
  school rhythm. That is when the class moves.
- **The birth year stays as the fallback.** Leave the class field empty and the
  class still follows from the birth year the old way, so an entry configured
  before v0.27.0 loads and reads unchanged; its class stays out of the documents,
  because it is derived. The add step refuses a form that names neither a class
  nor a birth year -- without one the class cannot be known.
- **Manual adjustment stays.** The knob `number.grade` under the child's device
  and the action "Klassenstufe setzen" (`lerntausch_set_child_grade`) still
  correct the class of the running school year, for example after one changed
  school. Whenever the child is saved again, today's class is written with the
  school year that runs today, so a class cannot be counted up twice.
- **The config export carries the class.** JSON and CSV write the two keys
  `grade` and `grade_school_year`; a CSV written before v0.27.0, without those
  two columns, is read as well (`CSV_LEGACY_COLUMNS`).

The dashboard, the cards, the panel, the tasks and the rules answer the same as
before -- the card already showed the class of the child.

## Update

Update through the Marketplace, restart Home Assistant and reload the browser.
**v0.27.0** must be shown next to "LernTausch" at the top of the panel.

## Tested

- `pytest`, `ruff`, `mypy --strict`, the frontend build and `scripts/check_version.py`.
- `test_school_year_starts_in_september` pins the new boundary.
- `test_a_configured_class_counts_up_since_its_anchor` pins that a class set for
  an older school year is a higher one today, that a class anchored to the
  running school year stands, and that the highest class stays in the school.
- `test_the_class_the_settings_name_wins_over_the_birth_year` pins that the class
  a parent set beats the one the birth year would give.
- `test_the_class_of_a_birth_year_child_stays_out_of_the_document` pins that an
  older child still exports no class; `test_a_legacy_csv_header_is_still_read`
  pins that a CSV without the two class columns reads.
- A child configured before v0.27.0 loads, exports and imports again unchanged,
  in JSON and in CSV.

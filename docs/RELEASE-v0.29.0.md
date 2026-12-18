# Release v0.29.0 — Zurücksetzen der Werte: Name-Bestätigung robust gegen unsichtbare Zeichen

## Was sich ändert

- **Zurücksetzen der Werte: Name-Bestätigung.** Das Zurücksetzen aller Werte eines Kindes
  lehnte die Bestätigung ab, wenn der Name des Kindes unsichtbare Formatzeichen enthielt
  (z. B. einen Zero-Width-Space, der durch Copy & Paste in den Namen gelangt ist).
  Die Fehlermeldung „Der Name stimmt nicht. Tippe „Maurice“, um das Zurücksetzen zu bestätigen."
  erschien dann, obwohl der richtige Name getippt wurde. `namesChild` streift solche
  unsichtbaren Zeichen nun vor dem Vergleich, damit „Maurice" auch dann erkannt wird,
  wenn der gespeicherte Name unsichtbare Zeichen trägt.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu laden.
**v0.29.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `namesChild` ignoriert nun Zero-Width-Space (U+200B), Zero-Width-Non-Joiner
  (U+200C), Zero-Width-Joiner (U+200D), Links-nach-Rechts-Mark (U+200E) und
  Rechts-nach-Links-Mark (U+200F) auf beiden Seiten des Vergleichs.

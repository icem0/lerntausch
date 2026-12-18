# Release v0.22.2 — Kind ohne Notify-Ziel, Schulart Grundschule

## Was sich ändert

- **Ein Kind lässt sich ohne Notify-Ziel anlegen.** Das Feld „Notify-Ziel“
  im Formular „Kind hinzufügen“ startet jetzt mit **„Kein Notify-Ziel“** als
  erster und vorausgewählter Auswahl. Wer keine Benachrichtigung zuweisen
  möchte, muss nichts auswählen und kann das Kind direkt speichern. Ohne Ziel
  bekommt das Kind keine Notiz — das Verhalten bleibt sicher wie zuvor.
- **Neue Schulart Grundschule.** Im Schulart-Dropdown, in den Filtern der
  Katalog-Import-Aktion und in der Anzeige von Karte und Panel gibt es jetzt
  zusätzlich **Grundschule** (Klassen 1 bis 4) neben Mittelschule, Realschule
  und Gymnasium.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch“ oben muss **v0.22.2** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Build des
  Frontend-Moduls.
- Kind-Formular speichert ohne Notify-Auswahl ein Kind ohne Ziel; „Kein
  Notify-Ziel“ steht an erster Stelle.
- Grundschule wird als vierte Schulart erkannt; Katalog und Filter bieten nur
  Aufgaben bis Klasse 4 an.

# Release v0.31.0 -- Benachrichtigungen kommen nur noch bei den Richtigen an

## Was sich ändert

Es gibt jetzt **keine** Benachrichtigung mehr, die bei allen ankommt. Vorher
passierten zwei Dinge, die zusammen „jeder bekommt alles" ergaben:

- Das Eltern-Formular hat die leere Auswahl **wörtlich** gespeichert. Das
  „kein Notify-Ziel" stand danach als Text in der Spalte *Benachrichtigung* --
  und der Elternteil galt intern als erreichbar, obwohl er gar kein Ziel hatte.
- Der **generische** Hinweis in der Seitenleiste wurde **immer** erzeugt, sobald
  es etwas zu melden gab (eine Sperre, ein Ergebnis, einen Reparatur-Hinweis).
  Core zeigt ihn in der Seitenleiste **jedes** Kontos -- auch das der Kinder.

Jetzt gilt:

- **Nur wer ein Ziel hat, wird erreicht.** Der Elternteil mit
  `mobile_app_iphone_von_matthias` bekommt seine Meldungen aufs iPhone, und
  sonst niemand. Ein Elternteil ohne eigenes Ziel bekommt keine Meldung --
  wie ein Kind ohne Ziel.
- **Der generische Hinweis ist der letzte Ausweg.** Er entsteht nur noch, wenn
  **kein** Elternteil ein eigenes Ziel hat. Dann ist er die einzige Möglichkeit,
  überhaupt etwas zu erfahren -- und genau dann darf er in der Seitenleiste
  stehen. Wer ein Ziel hinterlegt hat, sieht seine Meldungen dort und der
  Rest des Haushalts bleibt ungestört.
- **Die Elternverwaltung zeigt die Wirkung, nicht nur den Schalter.** Die
  Spalte *Benachrichtigung aktiv* steht jetzt auf *aus*, wenn ein Elternteil
  zwar den Schalter auf *an* hat, aber ohne Notify-Ziel trotzdem keine Meldung
  erreichen kann. In der Spalte *Benachrichtigung* steht bei einem Elternteil
  ohne Ziel ein „—" statt eines Namens.

Ein Eintrag, in dem der Schalter noch auf *an* steht, obwohl kein Ziel
hinterlegt ist, ist also kein Fehler -- aber man sieht es jetzt. Wer Meldungen
bekommen will, trägt sein Ziel ein (oder schaltet den Schalter aus).

Die Meldungen an die **Kinder** sind unverändert: sie gehen an das Ziel des
jeweiligen Kindes und nur, wenn es das Kind betrifft.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v0.31.0** muss oben neben „LernTausch" im Panel stehen.

Ein Eintrag, der früher das leere Notify-Feld gespeichert hat, liest sich von
selbst richtig: Das, was dort steht, wird als *kein Ziel* gelesen. Es ist
keine Migration nötig.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `tests/logic/test_parents.py` pinnt, dass der Sentinel der leeren Auswahl als
  *kein Ziel* gelesen wird, dass ein Elternteil ohne Ziel keine Meldung
  erreicht und dass der generische Hinweis nur der letzte Ausweg ist.
- `tests/ha/test_flow_parents.py` pinnt, dass das Eltern-Formular kein Ziel
  speichert, wenn die leere Auswahl gewählt ist.
- `tests/ha/test_parent_takeover.py` pinnt, dass ein Eintrag mit dem alten
  Sentinel sich von selbst heilt.
- `tests/ha/test_notifications.py` pinnt, dass ein Elternteil mit eigenem Ziel
  auf seinem Gerät benachrichtigt wird und kein generischer Hinweis für den
  ganzen Haushalt entsteht.
- `tests/ha/test_ws_config.py` und das Panel testen, dass die Elternverwaltung
  die Wirkung zeigt und nicht nur den Schalter.

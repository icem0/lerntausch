# LernTausch v0.14.1

**Erzeugte Rechenaufgaben: Fach Mathematik und löschbar.**

## Behoben

* Rechenaufgaben, die LernTausch selbst erzeugt (Kennung `math:g<Klasse>:…`, z. B.
  `math:g3:7-3`), standen im Panel-Reiter „Aufgaben“ unter „Ohne Fach“ und ließen sich
  nicht löschen: sie sind keine Config-Subentries, sondern leben im Speicher, solange
  eine Herausforderung oder ein Ergebnis auf sie zeigt.
* Jede Aufgabe der Art „Rechnen“ hat jetzt das Fach **Mathematik**, auch ohne eigenes
  Fach-Feld.
* „Löschen“ nimmt solche Aufgaben jetzt an, einzeln und per Mehrfachauswahl (auch
  gemischt mit normalen Aufgaben). Ihre offenen Herausforderungen und Ergebnisse
  werden mit entfernt, genau wie bei einer gelöschten konfigurierten Aufgabe.

## Kompatibilität

* Keine Migration nötig: das Fach wird beim Anzeigen bestimmt, bestehende
  Installationen zeigen die Aufgabe nach dem Update sofort unter Mathematik.
* Keine neuen Befehle oder Felder; `lerntausch/delete_tasks` akzeptiert nur mehr Kennungen.

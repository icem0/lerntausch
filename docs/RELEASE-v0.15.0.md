# LernTausch v0.15.0

**Belohnungen direkt im Panel, mit ChoreOps verknüpft.**

## Neu

* Der Panel-Reiter **„Belohnungen“** fasst die bisherigen Reiter „Regeln“, „Prämien“
  und „ChoreOps“ zusammen. Oben steht in drei Sätzen, wie Aufgabe, Belohnung und
  ChoreOps zusammenhängen.
* **Belohnung anlegen und ändern** in einem Formular: Name, die Aufgaben, die sie
  auslösen (einzeln anhaken oder alle Aufgaben eines Satzes übernehmen), ob ein
  Elternteil bestätigt, und die **ChoreOps-Belohnung** aus der Liste, die ChoreOps
  selbst anbietet, samt Punkten (leer = ChoreOps-Preis, 0 = geschenkt).
* **Kinder mit ChoreOps verbinden**: je Kind das ChoreOps-Konto und den Genehmiger.
  Ein Konto mit gleichem Namen und ein einziger Genehmiger sind vorausgewählt. Kinder
  ohne Verbindung werden über der Liste genannt.

## Geändert

* Eine Belohnung wird bei **jeder** richtig gelösten (und ggf. bestätigten) Aufgabe
  ausgelöst. Bisher lief sie nur, wenn das Kind das Privileg zum ersten Mal bekam, und
  danach nie wieder. Das gilt für ChoreOps-Belohnungen, Geräte-Aktionen und das
  Ereignis `lerntausch_reward_granted`.
* ChoreOps-Belohnungen werden direkt mit `choreops.approve_reward` gebucht.
  `redeem_reward` vorher prüfte den vollen Preis gegen die Punkte des Kindes, auch bei
  „0 Punkte“, und ließ geschenkte Belohnungen scheitern.
* Eine ChoreOps-Zuordnung braucht kein Privileg und keine Belohnung mehr (nur Konto
  und Genehmiger). Bestehende Zuordnungen mit Privileg laufen unverändert weiter,
  inklusive der Brücke „Kind fordert in ChoreOps an“.

## Was ChoreOps verlangt

* Jede Buchung nennt einen **Genehmiger** (`approver_name`, Pflichtfeld in ChoreOps).
* Bestätigt ein Elternteil in LernTausch, prüft ChoreOps dessen Home Assistant-Konto:
  Administrator, oder in ChoreOps als Genehmiger des Kindes eingetragen. Ohne
  Bestätigung (Belohnung „sofort“) läuft der Aufruf ohne Benutzer und ohne diese Prüfung.

## Kompatibilität

* Keine Migration. Regeln, Prämien und Zuordnungen bleiben gespeichert, wie sie sind,
  und lassen sich weiter unter „Konfigurieren“ ändern. Alte Links auf `#rules` oder
  `#choreops` öffnen den neuen Reiter.
* Neue WebSocket-Befehle (nur Eltern): `lerntausch/save_reward`,
  `lerntausch/delete_reward`, `lerntausch/save_choreops_child`; `lerntausch/get_config`
  liefert zusätzlich `choreops` (Instanzen mit Nutzern, Belohnungen, Genehmigern).

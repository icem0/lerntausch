# Release v1.0.5 -- Keine Nachricht an jeden Account

## Was sich ändert

Eine Benachrichtigung von LernTausch darf **nur** die Accounts erreichen, für
die sie gedacht ist: das Kind an sein eigenes Ziel, der Elternteil an sein
eigenes Ziel. Ein Fehler hat das umgangen.

### Der Fehler

Das Notify-Ziel eines **Elternteils** wurde gegen die *geteilten* Dienste
geprüft, bevor der Name normalisiert war -- die Benachrichtigung ging aber an
den *normalisierten* Namen. Das Ziel `notify.persistent_notification` hieß in
der Prüfung also „irgendein Dienst“ (und kam durch), in der Zustellung hieß es
`persistent_notification` (und war der gemeinsame Store).

Der gemeinsame Store von `persistent_notification` liegt in der Seitenleiste
**jedes** Kontos: der Nachbar, der Gast, jeder Account, der mit LernTausch
nichts zu tun hat. Genau dort landete die Nachricht -- bei jedem Start von
Home Assistant, und bei jedem Ereignis, das eine Eltern-Nachricht auslöst.

Der Kind-Pfad war bereits richtig: er prüft den normalisierten Namen.

### Die Behebung

An drei Stellen wird jetzt derselbe Name geprüft -- normalisiert, ohne Präfix:

* der **Elternteil** im Coordinator (`logic/parents.py`): das Ziel wird
  normalisiert, ein geteilter Dienst ist kein Ziel,
* die **Zustellung** (`notify_helper.py`, `notify_exercises.py`): die letzte
  Verteidigungslinie. Egal was eine Subentry, ein Import oder ein alter
  Stand trägt, **ein geteilter Dienst wird nie gerufen**. Lieber gar keine
  Nachricht als eine an alle.
* die **Formulare**: das Eltern-Formular weist einen geteilten Dienst jetzt
  genauso ab wie das Kind-Formular.

Und der Eintrag sagt es, wenn ein Ziel ein geteilter Dienst ist
(`notify_target_shared_service`): der Reparaturhinweis steht in den
Einstellungen, damit niemand rätselt, warum keine Nachricht mehr kommt.

## Was sich nicht ändert

Keine Befehle, Datenformate, Karten oder Rechte ändern sich. Bestehende
Einträge, Karten und Automationen bleiben unverändert gültig. Wer ein
*eigenes* Ziel eingetragen hat (das Tablet des Kindes, das Handy des
Elternteils), bekommt seine Nachrichten genau wie vorher -- nur der Weg in den
geteilten Store ist abgeschnitten.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.5** muss oben neben „LernTausch" im Panel stehen.

Prüfe danach in den Einstellungen, ob bei einem Kind oder einem Elternteil ein
Reparaturhinweis steht. Steht er dort, ist das eingetragene Notify-Ziel ein
geteilter Dienst -- bitte das eigene Ziel des Kindes oder des Elternteils
eintragen (Kind: Einstellungen → LernTausch → Kind; Elternteil: Einstellungen
→ LernTausch → Elternteil).

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` – alles grün.
- Neue Regressionstests: der geteilte Store als Ziel eines Kindes, eines
  Elternteils (mit und ohne Präfix) und der Übungs-Notizen, der Reparaturhinweis
  und die Zustellung, die einen geteilten Dienst auch dann nicht ruft, wenn die
  Zuordnung ihn noch nennt.

# Release v0.18.6 — ChoreOps verbinden ohne Rätselraten

## Was war los

- Auf der Seite **Belohnungen** stand „Noch nicht mit ChoreOps verbunden: …“,
  ohne zu sagen, was zu tun ist, und auch für Kinder, die gar keine
  ChoreOps-Belohnung bekommen können.
- Unter **Kinder mit ChoreOps verbinden** ließ sich kein **Genehmiger**
  wählen. Ursache: ChoreOps 1.6 gibt seine Eltern nicht als Entitäten heraus,
  die Liste blieb in jedem echten Home Assistant leer.
- Die Auswahl des ChoreOps-Kontos zeigte „Anna (ChoreOps)“ und
  „System (ChoreOps)“ statt „Anna“.
- Unter **Hinweise** standen technische englische Texte wie
  `kidschores_detected` oder `choreops_reward_privilege_unknown`; Letzterer
  kam seit v0.17.0 fälschlich für jede Belohnung mit ChoreOps-Buchung.
- Die Integrationsseite bot veraltete Formulare an (Regel, Prämie,
  ChoreOps-Zuordnung, ChoreOps-Prämie).

## Was sich ändert

- **Warnung nur, wo sie stimmt:** nur für Kinder einer aktiven Übung, deren
  Belohnung in ChoreOps gebucht wird. Sie sagt, was fehlt, und hat den Knopf
  **Jetzt verbinden**.
- **Genehmiger eintippen:** ein Textfeld mit Vorschlägen aus den
  Elternkonten von Home Assistant. ChoreOps übernimmt den Namen als „genehmigt
  von“; die eigentliche Berechtigung prüft ChoreOps am Home-Assistant-Konto.
- **ChoreOps-Konto:** nur noch die echten Namen der Kinder.
- **Hinweise** als verständliche Sätze auf Deutsch und Englisch, der
  technische Text klein darunter.
- **Integrationsseite:** nur noch „Kind“, „Elternkonto“ und „Aufgabe“
  hinzufügen (das kann die LernTausch-Seite noch nicht). Das Zahnrad führt zur
  LernTausch-Seite. Eine schon angelegte Geräte-Aktion bleibt bearbeitbar.

Geprüft mit ChoreOps 1.6.0 in einem echten Home Assistant 2026.12.2: Mama
(Genehmigerin) und Anna (Kind) angelegt; ChoreOps zeigt keine
Genehmiger-Entität, LernTausch schlägt „Mama“ vor und bietet „Anna“ als Konto.

## Was du tun musst

Nach dem Update unter **Belohnungen → Kinder mit ChoreOps verbinden** für
jedes Kind das ChoreOps-Konto wählen, den Genehmiger eintragen und
**Speichern** tippen. Danach verschwindet die Warnung.

## Update

Über den Marketplace aktualisieren und Home Assistant neu starten. Danach den
Browser einmal neu laden.

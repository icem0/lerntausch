# Release v0.18.8 — „Jetzt verbinden" ist jetzt zu sehen

## Was war los

Die Belohnungsseite meldet: „In LernTausch noch nicht mit ihrem ChoreOps-Konto
verknüpft: …" und bietet den Knopf **Jetzt verbinden**, der zum Formular
*Kinder mit ChoreOps verbinden* führt. Der Klick darauf blieb ohne jede
Rückmeldung — gemessen an einem echten Home Assistant: bei einem Fenster von
1150 px Höhe ließ sich die Seite gar nicht scrollen, der Knopf hat aber **nur**
gerollt.

## Was sich ändert

- Der Knopf bringt das Formular nicht nur in Sicht, sondern **markiert** es: Der
  Block „Kinder mit ChoreOps verbinden" bekommt für kurze Zeit einen Rahmen in
  der Akzentfarbe und den Fokus. Wo nichts zu rollen ist, ist also trotzdem zu
  sehen, welches Formular gemeint ist. Ein zweiter Klick zeigt die Markierung
  erneut.
- Die Kartenauswahl („Zum Dashboard hinzufügen") zeigt nur noch die Karten des
  **aktuellen Builds**. Der alte Eintrag „LernTausch" (die Karte von v0.17)
  verschwindet aus der Liste; ein Dashboard, das diese Karte noch enthält,
  funktioniert weiter.
- Das ChoreOps-Formular unter *Konfigurieren* bietet als Genehmiger die
  **Elternkonten von Home Assistant** an, solange ChoreOps selbst keine Namen
  herausgibt. Einen eigenen Namen kann man weiterhin eintippen.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch" oben muss **v0.18.8** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

# LernTausch v0.7.0

**ChoreOps-Prämien und ein Config-Panel, das die Konfiguration zeigt.**

## Was neu ist

### 1. Eine Belohnung aus ChoreOps erfüllt ein Privileg

Bisher konnte ein Privileg nur durch eine **Entitäts-Aktion** erfüllt werden
(Schalter, Lampe, Zahl …). Wer ChoreOps nutzt, verwaltet seine Belohnungen
dort — jetzt kann LernTausch sie dort auszahlen.

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → ChoreOps-Prämie hinzufügen*

| Feld | Was du auswählst |
|------|------------------|
| **Privileg** | Das Privileg aus Schritt 4 der Anleitung. |
| **ChoreOps-Instanz** | Nur wenn mehrere ChoreOps-Instanzen eingerichtet sind. |
| **ChoreOps-Belohnung** | Die Belohnung, die das Privileg erfüllt. |
| **Kosten** | Optional: die Punkte, die die Belohnung kostet — etwa **0** für eine geschenkte Belohnung. |

Wird das Privileg freigeschaltet, ruft LernTausch in ChoreOps erst
`redeem_reward` und dann `approve_reward` — **einlösen, dann genehmigen**.
Nutzer und Approver kommen aus der ChoreOps-Zuordnung (Schritt 10).

Die Regeln:

* Nur ChoreOps' **öffentliche Fläche** wird benutzt — kein Import von
  `custom_components/choreops`, kein Lesen seines Speichers.
* Deine **Freigabe in LernTausch bleibt immer bestehen**, auch wenn ChoreOps
  nicht antwortet. Du bekommst stattdessen einen Reparatur-Hinweis
  (`choreops_link_broken`).
* Fehlt die Zuordnung (`choreops_reward_no_link`) oder zeigt sie auf eine
  **andere** ChoreOps-Instanz (`choreops_reward_entry_mismatch`), ruft
  LernTausch ChoreOps nicht an und meldet es.
* Eine Belohnung, die das Kind **in ChoreOps** angefordert hat, ist über die
  Brücke schon genehmigt — sie wird **nicht** noch einmal eingelöst.

### 2. Die Konfigurationsseite zeigt die ganze Konfiguration

*Einstellungen → Geräte & Dienste → LernTausch*

Die Seite zeigte bisher nur **Kinder, Aufgaben und Regeln** — von den Prämien,
den ChoreOps-Zuordnungen und den Elternteilen wusste sie nichts. Jetzt zeigt
sie acht Abschnitte: Kinder, Aufgaben, Regeln, Prämien, ChoreOps-Zuordnungen,
ChoreOps-Prämien, Elternteile und die freigabeberechtigten Konten — dazu die
Hinweise des Eintrags.

Und sie konnte **hängen bleiben**: ein Lesen, das beginnt, bevor die
WebSocket-Verbindung des Frontends steht, wird nie beantwortet. Die Seite
blieb dann für immer bei „Lade …", und der Knopf „Neu laden" war deaktiviert.
Jetzt gilt:

* die Seite wartet auf die Verbindung,
* jedes Lesen hat eine **Frist von 10 Sekunden**,
* „Neu laden" ist **immer** bedienbar,
* wer keine Elternrechte hat, bekommt einen **Satz in Worten** statt einer
  leeren Seite.

## Was sich sonst nicht ändert

Kein gespeichertes Dokument ändert seine Form, keine Entität, kein Dienst und
keine Karte. Die neuen Unterpunkte sind **Zusätze**: ein Eintrag ohne
ChoreOps-Prämie verhält sich genau wie vorher, und ein Kind sieht weiterhin
nichts von der Konfiguration.

## Update

Über **Einstellungen → Marketplace → LernTausch → Aktualisieren** (oder das
Release-Archiv). Danach Home Assistant neu starten.

> **Neu laden** liest die Konfigurationsseite frisch ein. Läuft das Lesen
> einmal fest (zum Beispiel, weil die Verbindung gerade steht), endet es nach
> zehn Sekunden mit einem Hinweis — und der Knopf bleibt bedienbar, sodass du
> es einfach noch einmal versuchen kannst.

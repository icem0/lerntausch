# Release v0.29.0 -- Vorschau einer Aufgabe in der Aufgabentabelle

## Was sich ändert

Auf der Aufgabenseite des Config-Panels hat jede Zeile der Aufgabentabelle einen Button
**Vorschau**. Er zeigt die Aufgabe so, wie das Kind sie auf der Kinderkarte sieht:

- das Bild der Aufgabe (nur sichere Adressen),
- die Frage,
- den Lösungshinweis,
- das Antwortfeld,
- den Tipp-Button, wenn die Aufgabe einen Tipp hat.

Der **Titel** steht nur für Eltern über der Karte, nie innerhalb davon. Die Vorschau
speichert nichts und ändert nichts an den Aufgaben.

Bei Multiple-Choice-Aufgaben zeigt die Vorschau ein Textfeld statt der Auswahl, weil das
Panel die Antwortoptionen nicht kennt. Auf dem Dashboard erscheinen die Optionen wie bisher.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu laden.
**v0.29.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- Frontend: Typprüfung, 234 Tests und Build grün. Die Vorschau hat eigene Tests
  (Titel nur außerhalb der Karte, Tipp-Button nur bei Tipp, unsichere Bildadressen
  werden verworfen, Frage wird maskiert).
- Die Aktionen der Aufgabenseite bleiben erlaubt; die Vorschau schreibt nichts.

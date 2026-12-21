# Nach außen

Mit **Nach außen** können Automatisierungen in Ablago etwas hinausgeben: Die Dann-Karte **URL aufrufen** meldet an ein anderes System (etwa die Hausautomatisierung oder ein Monitoring), **E-Mail senden** schreibt an Personen und Adressen.

## Was das Paket darf

- Es schaltet die beiden Dann-Karten frei. Ausgeführt werden sie in Ablago selbst – nur an Ziele, die du unter **Werkbank → Automatisierungen → Ziele nach außen** freigibst, nur mit https, ohne Weiterleitungen, mit Bremsen.
- Selbst liest und ändert es **keine Mappen und keine Dokumente**.
- Weil dabei Daten Ablago verlassen, zählt es als Helfer, der **Dienste im Netz** nutzt: Es läuft nur, wenn Ablago das unter „Was Ablago darf“ erlaubt.

## Voraussetzungen

- Ablago **0.355.0** oder neuer.

## Für Entwickler

Der Code in [`code/aussen.c`](code/aussen.c) tut nichts; das Paket trägt nur die Schnittstelle `dms:nach-aussen`. Nur dieses offizielle Paket darf sie nennen.

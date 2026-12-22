# Änderungen

## 1.0.3

- **„Aktueller Stand“ zeigt nur die aktuellen** (dms-registry #407): Die Bedingung der Ansicht passte nicht zum Feld „Status“, deshalb standen dort auch abgelöste Stände. Ein Update berichtigt die Ansicht, solange du sie nicht selbst geändert hast.

## 1.0.2

- **Ohne eigene Beispiel-Mappen** (dms-registry #328): Zum Ausprobieren gibt es die Demo-Daten unter **Werkbank → Demo-Daten**, mit stimmigen Unterlagen zu ganzen Personas. Schon angelegte Beispiel-Mappen bleiben.

## 1.0.1

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 1.0.0

- Neu (dms-registry #166, Etappe 16): Paket **Compliance** – Selbstkontrolle mit Verfahrensdokumentation. Unterstützt die Dokumentation, ist kein Zertifikat und keine Rechts- oder Steuerberatung.
- **Verfahren:** je Bereich eine Mappe, die ihr beschreibt (Allgemeines, Belegeingang und Scannen, Ablage, Zugang und Berechtigungen, Betrieb, Sicherung, Unveränderbarkeit, Datenschutz, Betriebsprüfung). Es zeigt sich nur der Abschnitt des gewählten Bereichs; was nur im Betrieb zählt, nur bei beruflicher Nutzung. Lesen und ändern alle, bis du es anders einstellst.
- **Konfiguration:** je Bereich und Monat eine Mappe, angelegt vom Paket – Status aktuell/abgelöst, Änderung in Worten, Vorgänger und Nachfolger, JSON-Datei je Stand als Version mit Prüfwert (SHA-256). Alle Felder berechnet, nur das Paket schreibt sie.
- **Nachweise:** ein Bericht je Monat mit Zahlen je Bereich und Benutzern zum Stichtag; verpasste Monate holt das Paket nach.
- Automatisierung **„Konfiguration und Nachweise festhalten“** (jeden Morgen, gleich eingeschaltet); Einstellungen **„was zählt“** je Bereich mit dem abgestimmten Vorschlag.
- Aufbewahrung: Verfahren und Konfiguration 2 Jahre (beruflich 10), Nachweise 2 Jahre; die Frist eines aktuellen Stands läuft noch nicht.
- Ansichten *Aktueller Stand*, *Verfahren*, *Nachweise*, *Alle Konfigurationen*. Kein Netz.
- Liest Einrichtung und Nachweise nur aus den Bereichen, die du auf der Seite des Pakets anhakst (Ablago #1053, #1054). Das Paket gibt keine Rechte vor; drei Tipps und die Kurzanleitung zeigen, wo du selbst entscheidest (README, „Einrichten“).
- Braucht Ablago ab 0.305.0.

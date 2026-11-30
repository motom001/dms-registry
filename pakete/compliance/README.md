# Compliance

**Selbstkontrolle: Verfahrensdokumentation, Datenschutz, Nachweise.** Ihr beschreibt einmal, wie ihr arbeitet. Ablago hält jeden Tag fest, wie es eingerichtet ist, und legt jeden Monat die Nachweise an. So bleibt die Dokumentation aktuell, ohne dass jemand Einstellungen abschreibt. Das passt für die Tischlerei Brandt genauso wie für Lena zu Hause, die festhalten will, wie sie scannt und wann Papier weg darf.

> Das Paket **unterstützt** die Dokumentation. Es macht nichts „GoBD-konform“, ist kein Zertifikat und keine Rechts- oder Steuerberatung.

## Inhalt

| Mappentyp | wer schreibt | wer liest | wofür |
| --- | --- | --- | --- |
| **Verfahren** | ihr | alle | So machen wir es – je Bereich eine Mappe, mit Versionen in der Historie |
| **Konfiguration** | das Paket (alle Felder berechnet) | wem du es erlaubst | So ist Ablago in diesem Monat eingerichtet – je Bereich und Monat eine Mappe, z. B. „Konfiguration · Sicherung · 2026-11“ |
| **Nachweise** | das Paket (alle Felder berechnet) | wem du es erlaubst | Was im Monat passiert ist – ein Bericht je Monat („Nachweise · 2026-10“) |

> **Gut zu wissen:** Das Paket gibt keine Rechte vor – wer was lesen darf, entscheidest du. Ablago legt die Mappentypen mit offenen Rechten an. Konfiguration und Nachweise zeigen, wie euer Ablago abgesichert ist, und die Nachweise nennen Benutzer und Fehlanmeldungen. Überleg deshalb nach der Installation, wer sie lesen soll (Schritt 3 unter „Einrichten“); ein Tipp in Ablago erinnert dich daran.

**Bereiche** (in allen drei Typen gleich): Allgemeines, Belegeingang und Scannen, Ablage, Zugang und Berechtigungen, Betrieb, Sicherung, Unveränderbarkeit, Datenschutz, Betriebsprüfung. Was nur im Betrieb gebraucht wird (weitere Programme, ersetzendes Scannen, Betriebsprüfung), zeigt sich nur, wenn Ablago **beruflich genutzt** wird.

### Verfahren

Oben Bereich, Zuständig, Gilt ab und „So machen wir es“. Darunter nur der Abschnitt des gewählten Bereichs, zum Beispiel:

- **Belegeingang und Scannen:** wie Post hereinkommt, Scanablauf, Kontrolle, Papier danach (bleibt / weg nach der Kontrolle / weg nach einer Frist), was im Original bleibt.
- **Sicherung:** Kopie außer Haus und wo, Probe-Wiederherstellung wie oft.
- **Datenschutz:** wann gelöscht wird, wer Fragen zu gespeicherten Daten beantwortet.

Register *Verfahren*, *Unterlagen* (mit Versionen), *Historie*.

### Konfiguration

Bereich, Monat, Status (aktuell/abgelöst), **Änderung** in Worten, Stand vom, Stände in diesem Monat, Abgelöst am, vorheriger Monat, abgelöst durch, Ablago-Version und **Prüfwert (SHA-256)** der JSON-Datei. Im Register *Dateien* liegt je Stand die JSON-Datei als Version. Die Kennung `{Bereich} · {Monat}` ist eindeutig.

### Nachweise

Monat, Stichtag (Monatsende), Zahlen je Bereich (zum Beispiel „Sicherung: Sicherungsläufe 31, Prüfungen 4“), Benutzer zum Stichtag, enthaltene Bereiche, Prüfwert. Die JSON-Datei enthält die Nachweise jedes freigegebenen Bereichs so, wie Ablago sie liefert: die Aufstellung der Benutzer und die Listen der Ereignisse. Fehlanmeldungen stehen darin nur mit gekürzter Adresse; unbekannte Konten nur als Anzahl.

Nachweise gibt es für Belegeingang und Scannen, Zugang und Berechtigungen, Betrieb, Sicherung, Unveränderbarkeit und Datenschutz. Allgemeines, Ablage und Betriebsprüfung haben nur eine Konfiguration.

## So arbeitet das Paket

- **Jeden Morgen** (Automatisierung **„Konfiguration und Nachweise festhalten“**, 04:30, gleich eingeschaltet, änderbar unter Automatisierungen) holt das Paket die Einrichtung jedes freigegebenen Bereichs und vergleicht sie mit dem letzten Stand.
  - Es zählt nur, was in der Liste **„was zählt“** angehakt ist. Den Vergleich macht Ablago selbst; ohne echte Änderung passiert nichts.
  - Hat sich etwas geändert, das zählt, kommt eine **neue Version** in die Mappe des Monats. Gibt es für diesen Monat noch keine, legt das Paket sie an, und die vorige gilt als abgelöst.
- **Am ersten Lauf eines Monats** entstehen die **Nachweise des Vormonats**. Verpasste Monate holt der nächste Lauf nach, höchstens zwölf.
- **Erstlauf:** Der erste Lauf nach dem Anhaken der Bereiche hält den ersten Stand fest – am nächsten Morgen, oder gleich, wenn du „was zählt“ änderst und speicherst (das Anhaken der Bereiche allein startet keinen Lauf).
- Ändert sich die Auswahl „was zählt“ selbst, ist das eine Änderung im Bereich Allgemeines.
- **Aufbewahrung** (Vorschlag beim Installieren, am Mappentyp jederzeit änderbar): Verfahren und Konfiguration 2 Jahre, bei beruflicher Nutzung 10 Jahre; Nachweise 2 Jahre – sie nennen Konten und Fehlanmeldungen, ein Betrieb kann die Frist am Mappentyp auch kürzer stellen. Die Frist eines aktuellen Stands läuft noch nicht, sie beginnt mit „Abgelöst am“ bzw. „Gilt nicht mehr seit“. **Warum 10 Jahre?** So lange sind Buchungsbelege und die Unterlagen, die sie erklären, im Betrieb meist aufzubewahren. Das ist keine Rechtsberatung; frag im Zweifel deine Steuerberatung.

## Einrichten

1. **Werkbank → Pakete → Compliance → Einstellungen, Abschnitt „Einrichtung und Nachweise“:** je Bereich „Einrichtung lesen“ und „Nachweise lesen“ anhaken. Vorgabe ist **nichts**. Freigeben kann nur, wer den Bereich selbst verwaltet; Zugang und alle Nachweise nur mit Gesamter Verwaltung. Das Paket liest in deinem Namen: Verlierst du das Verwaltungsrecht, bekommt es den Bereich nicht mehr.
2. **Was zählt:** in den Einstellungen des Pakets je Bereich prüfen. Vorausgewählt ist ein Vorschlag, zum Beispiel zählen bei *Ablage* neue Felder, Feldarten und Pflichtfelder, bei *Betrieb* das Ein- und Ausschalten einer Automatisierung aber nicht.
3. **Rechte überlegen:** Wer soll Konfiguration und Nachweise lesen? Wenn nur die Verwaltung: Werkbank → Mappentypen → *Konfiguration* bzw. *Nachweise* → Rechte, in der Zeile **Standard** das **R** (Lesen) ausschalten. Dann sehen sie nur Administratoren; mit einer Regel, z. B. für die Rolle Buchhaltung, gibst du sie gezielt frei. Das Paket schreibt trotzdem weiter. Mehr dazu im Handbuch unter Berechtigungen.
4. **Aufbewahrung** im Assistenten bestätigen.
5. **Verfahren beschreiben:** je Bereich eine Mappe, kurz und in euren Worten.

Speicherbedarf: geschätzt 5–30 MB im Jahr (JSON je Stand und Monat, ohne PDF).

## Tipps

- *Bereiche freigeben* (für die Verwaltung): Compliance liest nur, was du anhakst; am nächsten Morgen steht der erste Stand unter Konfiguration – mit Link ins Handbuch.
- *Rechte* (für die Verwaltung): wer Konfiguration und Nachweise lesen soll – das Paket schreibt trotzdem weiter; mit Link ins Handbuch, Berechtigungen.
- *Verfahren beschreiben* (an der Mappe Verfahren): ein paar Sätze reichen.

## Einstellungen

| Einstellung | Vorgabe | Bedeutung |
| --- | --- | --- |
| Was zählt (je Bereich) | ein Vorschlag, den du je Bereich anpasst | Nur angehakte Änderungsarten ergeben eine neue Version der Konfiguration. |

Die Haken „Einrichtung lesen“ und „Nachweise lesen“ je Bereich stellt Ablago auf der Seite des Pakets dar.

## Voraussetzungen

- Ablago ab 0.305.0 (Tipps mit Verweis ins Handbuch); darin ab 0.287.0 Einrichtung und Nachweise als Daten (DMS #1053), Freigabe je Bereich (#1054), Archivmodus am Mappentyp aus dem Paket (#1051), Zusammengesetzt (#1050), berechnete Felder (#1034), Anzeige-Bedingungen und „beruflich genutzt“ (#1032, #1033), „Paket nach Zeitplan ausführen“ (#1082).
- Keine anderen Pakete.

## Rechte und Netzwerkzugriff

- **Einrichtung lesen** (alle neun Bereiche) und **Nachweise lesen** (sechs Bereiche) – wirksam nur, was der Admin anhakt und selbst verwaltet.
- **Mappen lesen, anlegen und ändern:** Konfiguration, Nachweise (nur ihre berechneten Felder). Verfahren liest das Paket nicht.
- **Dokumente schreiben:** nur die JSON-Dateien in Konfiguration und Nachweisen.
- **Kein Zugriff auf Netzwerk und Internet.** Konfiguration und Nachweise verlassen das Haus nicht. Passwörter und Geheimnisse gibt Ablago nie heraus.
- Reagiert auf: `zeitplan.ausgefuehrt` (Automatisierung), `paket.einstellungen_geaendert`.

## Noch nicht in diesem Paket

- PDF zum Lesen je Stand (kommt mit „Text setzen“, DMS #1040), Gesamtdokumentation als ein PDF.
- Abgleich von Soll und Ist, z. B. „Probe-Wiederherstellung überfällig“.
- Datenschutz des Betriebs (Verzeichnis von Verarbeitungstätigkeiten, TOM, Datenpannen, Betroffenenanfragen) – eigenes späteres Paket.

## Entwickeln

| Datei | Inhalt |
| --- | --- |
| [`code/bereiche.h`](code/bereiche.h) | Bereiche und Liste „was zählt“: Text in den Einstellungen → Kennungen der Einrichtung; Namen der Nachweise |
| [`code/stand.h`](code/stand.h) | Monate, Auswahl, Änderungen in Worten, Zusammenfassung der Nachweise – ohne Ablago testbar |
| [`code/sha256.h`](code/sha256.h) | Prüfwert der JSON-Dateien |
| [`code/compliance.cpp`](code/compliance.cpp) | Ablauf, Lesen und Schreiben über die API, Speicher des Pakets |
| [`tests/stand_test.cpp`](tests/stand_test.cpp) | läuft nativ in `code/bauen.sh` |
| [`tests/einstellungen_test.py`](tests/einstellungen_test.py) | Manifest und `bereiche.h` passen zusammen |
| [`tests/modul_test.mjs`](tests/modul_test.mjs) | das gebaute Modul gegen eine Nachbildung von Ablago (Schnittstellen aus DMS #1053 wie in Ablago 0.287.0) |

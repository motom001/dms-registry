# Rechnungen und Bestellungen

Rechnungen, Quittungen, Kassenbons, Gutschriften und Erstattungen – **eingehend und ausgehend** – dazu Bestellungen, Lieferscheine und Positionen. Das Paket zeigt, was **offen, bezahlt oder überfällig** ist, teilt die Umsatzsteuer nach Sätzen auf und meldet ruhig, wenn die Summen nicht zum Betrag passen.

Es ist der Nachfolger des Pakets **Rechnungen**. Einen Umzug aus dem alten Paket gibt es nicht: Rechnungen hatte nur eine Installation, und die wird neu aufgebaut.

## Inhalt

| Mappentyp | wofür | wichtige Felder |
| --- | --- | --- |
| Rechnung | jede Rechnung, Quittung, Gutschrift | Rechnungssteller, Rechnungsempfänger, *Status*, Betrag (Minus = Gutschrift), Rechnungsnummer, Rechnungsdatum, Fällig am, Bezahlt am, Bezahlt per |
| Projekt | ein Vorhaben, das alles zusammenhält – die neue Heizung oder im Betrieb der Auftrag eines Kunden | Bezeichnung, Status (geplant, läuft, abgeschlossen, abgesagt), Betrifft, Kunde und Projektnummer (nur beruflich), Zuständig, Beginn, Ende, Budget, Abgenommen am, **Gewährleistung bis** (erinnert 2 Monate vorher) |
| Bestellung | ein Einkauf vom Angebot bis zur Lieferung, online, beim Handwerker oder im Betrieb | Anbieter oder Händler, Kunde (nur beruflich), Angebots- oder Bestellnummer, Datum, Betrag, Stand (angeboten, abgelehnt, bestellt, versandt, angekommen, teilweise, zurückgeschickt), **Angebot gültig bis** (erinnert 7 Tage vorher), **Rücksendefrist bis** (erinnert 3 Tage vorher), Betrifft, Gehört zu Projekt, Gehört zu Vertrag |
| Lieferschein | was geliefert wurde | Lieferant, Lieferdatum, Lieferschein- und Bestellnummer, Gehört zu Bestellung, vollständig erhalten, Gehört zu Rechnung |
| Rechnungsposition | eine Zeile einer Rechnung – erscheint nur an ihrer Rechnung | Nr., Beschreibung, Menge, Einheit, Einzelpreis, Gesamtpreis, Umsatzsteuersatz, *Umsatzsteuer*, Steuerschlüssel (nur beruflich), Artikelnummer |
| Steuerzeile | Umsatzsteuer zu einem Satz – erscheint nur an ihrer Rechnung | Satz, Netto, Steuerbetrag, Steuerschlüssel (nur beruflich), Herkunft (von Hand, aus Positionen, aus E-Rechnung) |

### Rechnung

| Teil | Felder | zu sehen |
| --- | --- | --- |
| oben | Rechnungssteller · Rechnungsempfänger (leer = wir) · *Status*; Betrag · Rechnungsnummer · Rechnungsdatum; Fällig am · Bezahlt am · Bezahlt per; Konto · **Mahnstufe** · **Leistungsdatum** (nur beruflich) | immer |
| Einzelheiten | **Betrifft** – der Gegenstand, für den das Geld ist (Fahrzeug, Immobilie, Wohnung, Anschaffung – je nachdem, welche Pakete installiert sind), **Gehört zu** – der Vorgang, aufgrund dessen die Rechnung kam (Vertrag, Bestellung, Behandlungsfall, Therapie, Wartung, Hauptuntersuchung, Gutachten, Bildung; mehrfach, auch gemischt), **Gehört zu Projekt**, Steuerjahr | immer |
| Fahrzeug | Kilometerstand, Arbeiten | wenn die Rechnung ein Fahrzeug betrifft |
| Vermietung | Umlagefähig, Kostenart | bei Immobilie oder Wohnung, eingeklappt |
| Beträge im Einzelnen | **Umsatzsteuer aufteilen** (Steuerzeilen mit „+ Satz“), *Netto gesamt*, *Umsatzsteuer gesamt*, Skonto, Skonto bis | nur, wenn Ablago beruflich genutzt wird; eingeklappt |
| Ausgangsrechnung | Zahlungseingang am, interne Nummer | wenn der Rechnungssteller eine eigene Organisation ist |
| Kontierung | Kostenstelle, Kostenträger, Sachkonto – Auswahl aus dem Paket [Kontierung](../kontierung/), ohne es bleiben die Felder leer. Für Kundenaufträge reicht „Gehört zu Projekt“ | nur beruflich; eingeklappt |
| Positionen | Tabelle der Rechnungspositionen mit „+ Position“ | immer |
| Archiv | Verbleib Original, **Gefundene Kundennummer**, **Gefundene Vertragskontonummer** – so, wie sie auf dem Beleg standen –, **Gefundene Steuerangabe** (nur beruflich) | eingeklappt |

Register: *Rechnung*, *Dokumente*, *Verknüpfungen* (dort auch Lieferscheine), *Historie*.

### Projekt und Angebote

Ein Projekt ist die Klammer um ein Vorhaben. Eigene Mappentypen für Angebot, Aufmaß oder Abnahme gibt es nicht: Ein **Angebot** ist eine Bestellung im Stand „angeboten“ und wird mit der Zusage „bestellt“; **Aufmaß, Pläne, Fotos und Abnahmeprotokoll** hängen als Dokumente am Projekt.

**Beispiel zu Hause:** Markus will eine neue Heizung und holt drei Angebote ein. Er legt das Projekt „Neue Heizung“ an und wählt es an jedem Angebot unter „Gehört zu Projekt“. Im Register *Angebote und Bestellungen* sieht er Preise und Fristen nebeneinander. Eins nimmt er an („bestellt“), die anderen lehnt er ab. Auch die Rechnungen wählen das Projekt.

**Beispiel im Betrieb:** Die Tischlerei Brandt baut eine Küche für Frau Seidel. Am Projekt „Küche Seidel“ stehen Kundin, Aufmaß und Abnahme; das eigene Angebot, die Materialbestellungen und alle Rechnungen zeigen darauf.

### Bestellung

Eine Bestellung ist in Ablago **kein Vertrag**: Verträge laufen (Laufzeit, Verlängerung, Kündigung), eine Bestellung ist ein einmaliger Vorgang. Anfrage, Eingangs-, Bestell- und Zahlungsbestätigung hängen als **Dokumente** an der Bestellung. Rechnung und Lieferschein zeigen über **Gehört zu** auf sie und stehen dann unter *Verknüpfungen* der Bestellung. Die mitgelieferte Automatisierung **Rücksendefrist endet bald** erinnert 3 Tage vor dem Ende der Rücksendefrist (eingeschaltet; unter *Automatisierungen* abschaltbar).

**Beispiel:** Lena bestellt online einen Wasserkocher. Sie legt eine Bestellung an (Händler, Bestellnummer, Rücksendefrist bis) und hängt die Bestellbestätigung aus der E-Mail an. Kommt die Rechnung, wählt sie dort unter *Einzelheiten* bei „Gehört zu Vertrag / Bestellung“ die Bestellung – die Rechnung erscheint an der Bestellung, Bestätigung und Rechnung liegen zusammen.

Ansichten: *Rechnungen und Bestellungen*, darunter *Rechnungen* (mit *Offen*), *Bestellungen* (mit *Angebote* und *Unterwegs*: bestellt, versandt oder teilweise angekommen), *Lieferscheine* und *Projekte*.

## So rechnet das Paket

- **Mahnstufe:** steht bei jeder Rechnung oben – bei einer Mahnung trägst du ein, wie weit es ist (Erinnerung, 1. oder 2. Mahnung, Inkasso).
- **Konto:** Gehört die Rechnung zu einem Vertrag mit „Abbuchung von Konto“, schlägt Ablago dieses Konto vor (ab Version 1.9.1 des Pakets).
- **Standardkonto:** Wird per Überweisung bezahlt, schlägt „Aus Dokument ausfüllen“ das Konto mit „Standard für Überweisungen“ vor (Paket Finanzen ab 3.6.0) – das der Person, an die die Rechnung geht, sonst das des Haushalts (ab Version 1.12.0 des Pakets).
- **Status:** „offen – fällig am 15.11.2026“, „überfällig seit 01.11.2026“, „bezahlt am 09.11.2026“; bei Gutschriften „Gutschrift – noch nicht erhalten“ bzw. „Gutschrift erhalten am …“; bei Ausgangsrechnungen zählt der Zahlungseingang. Neu bei jeder Änderung und jeden Morgen über die mitgelieferte Automatisierung **„Rechnungen täglich prüfen“** (gleich eingeschaltet, änderbar unter Automatisierungen).
- **Positionen:** Ist der Gesamtpreis leer, füllt das Paket Menge × Einzelpreis ein – was du selbst einträgst, bleibt. Mit Umsatzsteuersatz gelten die Preise netto, das Paket rechnet die Umsatzsteuer aus. Bei Arzt- und Zahnarztrechnungen stehen je Position auch Datum und Faktor (GOÄ/GOZ).
- **Summenprüfung der Positionen:** Ergeben die Positionen (mit Umsatzsteuer) etwas anderes als der Betrag, steht an der Rechnung „Die Positionen ergeben 118,97 €, die Rechnung sagt 120,80 €.“ Bis 1 Cent je Position zählt als Rundung.
- **Steuerzeilen:** Je Satz eine Zeile – z. B. 0 %, 7 % und 19 % auf einer Rechnung. Ist der Steuerbetrag leer, rechnet das Paket Netto × Satz. *Netto gesamt* und *Umsatzsteuer gesamt* sind die Summen; passt Netto + Umsatzsteuer nicht zum Betrag, steht ein Hinweis an der Rechnung.
- **Steuerzeilen aus Positionen:** Haben Positionen einen Umsatzsteuersatz, legt das Paket je Satz eine Zeile „aus Positionen“ an und hält sie aktuell. Hat eine Rechnung eine Zeile von Hand, fasst es die Zeilen nicht an; änderst du eine Zeile „aus Positionen“, wird sie zu „von Hand“. Fällt ein Satz bei den Positionen weg, steht die Zeile auf 0 – löschen kannst du sie selbst.
- **Aus der E-Rechnung** füllt Ablago die Steuerzeilen noch nicht: Der Kern liest heute nur den Satz, wenn es genau einen gibt. Das kommt mit einer späteren Ablago-Version.
- Hinweise verschwinden, sobald es passt; Speichern hindern sie nie.

## Als bezahlt markieren

An der Rechnung trägt **Mappe → Als bezahlt markieren** *Bezahlt am* ein – heute oder ein Datum, das du wählst. Den Status rechnet das Paket danach neu. Ist die Rechnung schon bezahlt, steht das im Menü.

## Rechnungspositionen auslesen

**Mappe → Rechnungspositionen auslesen** liest Artikel, Menge und Preis aus dem Dokument an der Rechnung:

- **E-Rechnung** (XRechnung, ZUGFeRD): genau aus den Daten, mit Umsatzsteuersatz.
- **Andere Belege:** Zeilen im Text, in denen Menge × Einzelpreis = Gesamtpreis aufgeht. Zeilen mit nur einem Preis (Versand, Brot auf dem Kassenbon) kommen dazu, wenn damit die Summe zum Rechnungsbetrag passt. Einen Scan muss vorher eine Texterkennung gelesen haben.

Du siehst zuerst alle Zeilen mit Haken und den Vergleich mit dem Rechnungsbetrag. Angelegt wird nur, was angehakt ist; vorhandene Positionen bleiben. Bei einer Gutschrift bekommen die Preise ein Minus. Den Umsatzsteuersatz trägt das Paket nur ein, wenn die Rechnung damit aufgeht – mit Satz gelten die Preise netto. Mit einer eigenen Datei testest du das unter *Ausprobieren* am Paket.

## Pflichtangaben prüfen

Nur, wenn Ablago **beruflich genutzt** wird: Fehlt an einer eingehenden Rechnung vielleicht eine Angabe, die man für den Vorsteuerabzug braucht (§ 14 Abs. 4 UStG), steht dort etwa „Für den Vorsteuerabzug fehlen vielleicht: Steuernummer oder USt-IdNr. des Ausstellers, Leistungsdatum.“ Speichern und Bezahlen gehen immer.

- **Geprüft wird:** Rechnungssteller und seine Anschrift, Anschrift des Empfängers (leer = wir), Steuernummer oder USt-IdNr., Rechnungsdatum, Rechnungsnummer, Leistungsdatum, Netto je Steuerzeile.
- **Bis 250 € brutto** (Kleinbetragsrechnung, § 33 UStDV) genügen Rechnungssteller mit Anschrift, Datum und Steuersatz.
- **Nicht geprüft** werden Rechnungen ohne Umsatzsteuer, Versicherungsbeiträge, Gutschriften und Rechnungen, die du selbst stellst. Fehlende Positionen oder Nettobeträge meldet das Paket nicht, weil sie auf dem Beleg stehen können, ohne in Ablago erfasst zu sein.
- Geprüft wird, wenn eine Rechnung neu ist oder sich eine der Angaben ändert. Steht ein Hinweis da, sieht das Paket jeden Morgen nach, ob er noch stimmt.

Ablago prüft nur, ob die Angaben da sind, nicht ob sie stimmen. **Das ist keine Steuerberatung.**

## Einstellungen

| Einstellung | Vorgabe | Bedeutung |
| --- | --- | --- |
| Positionen mit dem Betrag vergleichen | an | Aus: kein Hinweis zu den Positionen. |
| Steuerzeilen aus den Positionen füllen | an | Aus: Steuerzeilen nur von Hand. |
| Pflichtangaben prüfen (§ 14 UStG) | an | Wirkt nur bei beruflicher Nutzung. Aus: kein Hinweis; vorhandene verschwinden am nächsten Morgen. |
| Kleinbetragsrechnung bis | 250 | Grenze in Euro brutto (§ 33 UStDV). |

## Voraussetzungen

- Ablago ab 0.357.0 (Leistungsdatum erkennen, Text und E-Rechnung für das Auslesen; dazu Aktionen im Menü „Mappe“, Anzeige-Bedingungen, mehrere Ziele, berechnete Felder, Hinweise, Tabelle, „gehört immer zu“, eigene Organisation, Vorbelegen).
- Pakete Basis ab 1.7.0, Verträge ab 1.0.0 und Finanzen ab 1.0.0 (Steuerjahr und Konto). Fahrzeuge, Haus, Vermietung, Haushalt und Kontierung sind nicht nötig – sind sie installiert, bieten *Betrifft*, *Kontierung* und *Steuerschlüssel* ihre Mappen an.

## Rechte und Netzwerkzugriff

- **Mappen lesen:** Rechnung, Rechnungsposition, Steuerzeile, Organisation und Person (für die Pflichtangaben: Anschrift, Art, Steuernummer, „Eigene Organisation“) · **Mappen anlegen und ändern:** Rechnung (nur *Status*, *Netto gesamt*, *Umsatzsteuer gesamt*), Rechnungsposition (nur *Umsatzsteuer* und leere Gesamtpreise), Steuerzeile (leere Steuerbeträge; Zeilen „aus Positionen“ anlegen und aktuell halten; *Herkunft* auf „von Hand“, wenn du eine solche Zeile änderst).
- **Hinweise an Mappen setzen** (dms:hinweise) – nur an Rechnungen, zu den Summen und Pflichtangaben.
- **Dokumente lesen** – nur für „Rechnungspositionen auslesen“, wenn du es anklickst, und nur die Dokumente dieser Rechnung. Die Positionen legt Ablago mit deinen Rechten an.
- **Kein Zugriff auf Netzwerk und Internet**.
- Reagiert auf: `mappe.angelegt`, `mappe.geaendert` (Rechnungen, Positionen, Steuerzeilen), `zeitplan.ausgefuehrt` (Automatisierung „Rechnungen täglich prüfen“).

## Entwickeln

| Datei | Inhalt |
| --- | --- |
| [`code/rechnung.h`](code/rechnung.h) | Status, Positionen, Steuerzeilen, Summenprüfungen, Pflichtangaben – ohne Ablago testbar |
| [`code/positionen.h`](code/positionen.h) | Positionen aus dem Text lesen – ohne Ablago testbar |
| [`code/rechnungen.cpp`](code/rechnungen.cpp) | Ereignisse, Lesen und Schreiben über die API, Hinweise |
| [`tests/rechnung_test.cpp`](tests/rechnung_test.cpp) | läuft nativ in `code/bauen.sh` |
| [`tests/positionen_test.cpp`](tests/positionen_test.cpp) | erfundene Belege: Handwerker, Online-Händler, Kassenbon, Gutschrift |
| [`tests/modul_test.mjs`](tests/modul_test.mjs) | das gebaute Modul gegen eine Nachbildung von Ablago |

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit „Rechnungen“ im Titel.

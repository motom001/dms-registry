# Ämter & Papiere

Das Paket **Ämter & Papiere** gibt der Post vom Amt und den eigenen amtlichen Papieren einen festen Platz: Anträge, Bescheide mit Einspruchsfrist und Widersprüche, dazu Ausweise, Urkunden und Bescheinigungen wie die Steuer-ID. Für Haushalte wie den von Lena – und für alle, die einen Steuerbescheid, eine Kfz-Steuer oder den Pflegegrad der Mutter im Blick behalten wollen.

## Inhalt

**Post vom Amt – drei Typen, die aufeinander zeigen:**

| Mappentyp | wofür | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Antrag | Kindergeld, Elterngeld, Wohngeld, Pflegegrad, BAföG, Rente … | Behörde, Art, für, gestellt am, Aktenzeichen, Status (gestellt, in Bearbeitung, bewilligt, abgelehnt), Entscheidungsfrist | **Antragsfrist** (14 Tage vorher), **Nachfragen am** |
| Bescheid | Steuer, Grundsteuer, Kfz-Steuer, Rente, Pflege, Sozialversicherung, Familien- und Sozialleistungen, Gebühren, Bußgeld | Art, von (Behörde), für, Aktenzeichen/Steuernummer, Kassenzeichen, Bescheid vom, **Betrifft**, gilt ab, Geltungsdauer (gültig bis), Betrag, fällig am, Zahlweise, vorläufig, Status, Antwort auf Antrag, ändert Bescheid | **Widerspruchsfrist** (7 Tage vorher) |
| Widerspruch | Einspruch beim Finanzamt oder Widerspruch | Art, gegen Bescheid, eingelegt am, Status, Ergebnis | **Begründung nachreichen bis** (7 Tage vorher) |

Antrag, Bescheid, Änderungsbescheid und Widerspruch zeigen aufeinander. Am Bescheid siehst du unter *Verknüpfungen* den ganzen Vorgang – eigene Register dafür gibt es bewusst nicht.

**Betrifft:** Worum es im Bescheid geht – Steuerjahr (Paket Finanzen), Fahrzeug, Immobilie, Mietobjekt, Arbeitsverhältnis, Vorsorge oder Vertrag. Ablago bietet die Typen an, deren Paket installiert ist. Der Bescheid steht dann auch dort, der Steuerbescheid etwa im Steuerjahr unter *Belege*.

**Widerspruchsfrist:** Beim Finanzamt heißt sie Einspruchsfrist. Bescheide gelten seit 2025 am vierten Tag nach der Aufgabe zur Post als bekannt gegeben (§ 122 AO), die Frist beträgt dann einen Monat. Maßgeblich ist die Rechtsbehelfsbelehrung im Bescheid; Ablago rechnet die Frist nicht selbst. Keine Rechtsberatung.

**Eigene Papiere – drei Typen nach Verhalten:**

| Mappentyp | Arten | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Ausweis (läuft ab) | Personalausweis (auch vorläufig oder Ersatz), Reisepass (auch vorläufig), Reiseausweis, Kinderreisepass, Führerschein, Sozialversicherungs-, Schwerbehindertenausweis | Person, Nummer, ausstellende Behörde, ausgestellt am, Status (von beantragt bis entwertet), Führerscheinklassen, Verbleib Original | **Gültig bis** (90 Tage vorher) |
| Urkunde (gilt für immer) | Geburt, Heirat, Lebenspartnerschaft, Scheidung, Sterbefall, Taufe, Konfirmation, Kommunion/Firmung, Namensänderung | Personen, Datum, Ort, ausstellende Stelle, Registernummer, Verwendungszweck, Verbleib Original | – |
| Bescheinigung (Nummer oder Stand) | Steuer-ID, Meldebescheinigung, Rentenversicherungsnummer | Person, Nummer (für die Suche), Behörde, ausgestellt am, Anschrift | – |

**Register:** jeder Typ hat *Allgemein*, *Dokumente*, *Verknüpfungen* und *Historie*.

**Ansichten:** *Ämter & Papiere* mit allem, darunter je Typ eine Ansicht. Die Fristen „Einspruch läuft“ und „Ausweis läuft bald ab“ kommen später unter *Fristen*.

**Automatisierungen** (nach der Installation aus, einschalten unter Werkbank → Automatisierungen): Einspruchsfrist beim Bescheid, Begründung zum Widerspruch, Ausweis läuft bald ab, Antragsfrist läuft ab, beim Antrag nachfragen.

**Rundgang und Tipps:** Der Rundgang **Ausweis ablegen** zeigt an einem leeren Formular, wo Art, Person, *Gültig bis* und der Ort des Originals hingehören und wohin Briefe dazu kommen. Zwei Tipps führen zu *Widerspruchsfrist* und *Betrifft* am Bescheid – auf Deutsch und Englisch.

**Beispiele (optional):** Finanzamt und Hauptzollamt Musterstadt als Organisationen, dazu für die erfundene Familie Muster (Personen aus Basis) der Steuerbescheid 2025, der Kfz-Steuerbescheid zum Familienauto „MU-ST 123“, Jonas' Personalausweis und seine Geburtsurkunde. *Betrifft* setzt du selbst, wenn Finanzen bzw. Fahrzeuge installiert sind.

**Bisher woanders:** „Ausweis & Urkunde“ stand bis Haushalt 3.x im Paket Haushalt, die Bescheid-Felder bis Finanzen 1.x am Steuerjahr. Einen Umzug gibt es nicht.

## Quellen

Diese Werte und Namen kommen aus amtlichen Codelisten im [XRepository](https://www.xrepository.de); welche Version, steht in `quellen.yaml`:

- **Ausweis → Art:** Ausweistypen und Passtypen (XPassAusweis), Ausweisart (XPersonenstand)
- **Ausweis → Status:** Dokumentenstatus (XPassAusweis), ohne Werte, die nur Behörden brauchen
- **Urkunde → Verwendungszweck:** Verwendungszweck der Lebenspartnerschaftsurkunde (XPersonenstand)
- **Fristen an Antrag und Bescheid:** Fristtyp (XZuFi)

Führerschein, Sozialversicherungs- und Schwerbehindertenausweis sowie Kinderreisepass sind eigene Ergänzungen des Pakets.

## Voraussetzungen

- Ablago ab Version 0.293.2 (Rundgang und Tipps in mehreren Sprachen)
- Paket **Basis** ab 1.10.0 – kommt bei der Installation aus dem Katalog mit

## Rechte und Netz

Dieses Paket enthält keinen Code und geht nicht ins Netz. Es legt nur Mappentypen, Ansichten, Automatisierungen und auf Wunsch Beispiel-Mappen an.

## Nach der Installation

1. Die Ämter, mit denen du zu tun hast (Finanzamt, Bürgeramt, Familienkasse …), als **Organisation** anlegen.
2. Bescheide aus der Post ablegen und unter *Betrifft* zuordnen; *Widerspruchsfrist* aus der Rechtsbehelfsbelehrung übernehmen.
3. Unter Werkbank → Automatisierungen die Erinnerungen einschalten, die du brauchst.
4. Die Beispiel-Mappen löschen, sobald du sie nicht mehr brauchst.

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit dem Paketnamen im Titel.

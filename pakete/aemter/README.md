# Ämter & Papiere

Das Paket **Ämter & Papiere** gibt der Post vom Amt und den eigenen amtlichen Papieren einen festen Platz: Anträge, Bescheide mit Frist und Widersprüche, dazu Ausweise, Urkunden und Bescheinigungen. Für Haushalte wie den von Lena – und für alle, die einen Steuerbescheid oder den Antrag der Mutter im Blick behalten wollen.

**Ein Paket für alle, ein Teil je Land:** Hier steht, was überall gilt. Auswahlwerte, Suchwörter, Fristen und verbreitete Briefe eines Landes bringt sein **Länderteil** mit: [Deutschland](../aemter.de/README.md), [Österreich](../aemter.at/README.md). Der Teil für dein Land kommt von selbst dazu. Bekommst du Post aus zwei Ländern, nimm den zweiten Teil einfach dazu; alles landet in denselben Mappentypen.

## Inhalt

**Post vom Amt – drei Typen, die aufeinander zeigen:**

| Mappentyp | wofür | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Antrag | Genehmigungen, dazu je Land etwa Kindergeld oder Familienbeihilfe | Behörde, Art, für, gestellt am, Aktenzeichen, Status (gestellt, in Bearbeitung, bewilligt, abgelehnt), Entscheidungsfrist | **Antragsfrist** (14 Tage vorher), **Nachfragen am** |
| Bescheid | Steuer, Grundsteuer, Pflege, Sozialversicherung, Familien- und Sozialleistungen, Gebühren, dazu je Land etwa Rente oder Pension | Art, von (Behörde), für, Aktenzeichen/Steuernummer, Kassenzeichen, Bescheid vom, **Betrifft**, gilt ab, Geltungsdauer (gültig bis), Betrag, fällig am, Zahlweise, vorläufig, Status, Antwort auf Antrag, ändert Bescheid | **Widerspruchsfrist** (7 Tage vorher) |
| Widerspruch | Klage, dazu je Land Einspruch, Widerspruch oder Beschwerde | Art, gegen Bescheid, eingelegt am, Status, Ergebnis | **Begründung nachreichen bis** (7 Tage vorher) |

Antrag, Bescheid, Änderungsbescheid und Widerspruch zeigen aufeinander. Am Bescheid siehst du unter *Verknüpfungen* den ganzen Vorgang – eigene Register dafür gibt es bewusst nicht.

**Betrifft:** Worum es im Bescheid geht – Steuerjahr (Paket Finanzen), Fahrzeug, Immobilie, Arbeitsverhältnis, Vorsorge oder Vertrag. Ablago bietet die Typen an, deren Paket installiert ist. Der Bescheid steht dann auch dort, der Steuerbescheid etwa im Steuerjahr unter *Belege*.

**Widerspruchsfrist:** Bis wann du dich gegen den Bescheid wehren kannst. Wie lang sie ist, steht im Bescheid; was in deinem Land üblich ist, sagt der Länderteil im Hilfetext. Ablago rechnet die Frist nicht selbst. Keine Rechtsberatung.

**Eigene Papiere – drei Typen nach Verhalten:**

| Mappentyp | Arten | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Ausweis (läuft ab) | Personalausweis, Reisepass, Führerschein, Aufenthaltstitel, dazu die Ausweise deines Landes | Person, Nummer, ausstellende Behörde, ausgestellt am, Status (von beantragt bis entwertet), Führerscheinklassen, Verbleib Original | **Gültig bis** (90 Tage vorher) |
| Urkunde (gilt für immer) | Geburt, Heirat, Scheidung, Sterbefall, Taufe, Konfirmation, Kommunion/Firmung, Namensänderung | Personen, Datum, Ort, ausstellende Stelle, Registernummer, Verwendungszweck, Verbleib Original | – |
| Bescheinigung (Nummer oder Stand) | Steuernummer, dazu je Land etwa Steuer-ID oder Meldebestätigung | Person, Nummer (für die Suche), Behörde, ausgestellt am, Anschrift | – |

**Register:** jeder Typ hat *Allgemein*, *Dokumente*, *Verknüpfungen* und *Historie*.

**Ansichten:** *Ämter & Papiere* mit allem, darunter je Typ eine Ansicht. Die Fristen „Einspruch läuft“ und „Ausweis läuft bald ab“ kommen später unter *Fristen*.

**Automatisierungen** (beim Installieren vorausgewählt, änderbar unter Werkbank → Automatisierungen): Einspruchsfrist beim Bescheid, Begründung zum Widerspruch, Ausweis läuft bald ab, Antragsfrist läuft ab, beim Antrag nachfragen.

**Rundgang und Tipps:** Der Rundgang **Ausweis ablegen** zeigt an einem leeren Formular, wo Art, Person, *Gültig bis* und der Ort des Originals hingehören und wohin Briefe dazu kommen. Zwei Tipps führen zu *Widerspruchsfrist* und *Betrifft* am Bescheid – auf Deutsch und Englisch.

**Ausprobieren:** Erfundene Unterlagen zum Ansehen lädst du unter **Werkbank → Demo-Daten**; sie lassen sich jederzeit wieder entfernen.

**Bisher woanders:** „Ausweis & Urkunde“ stand bis Haushalt 3.x im Paket Haushalt, die Bescheid-Felder bis Finanzen 1.x am Steuerjahr. Einen Umzug gibt es nicht.

## Quellen

Diese Werte und Namen kommen aus deutschen amtlichen Codelisten im [XRepository](https://www.xrepository.de); welche Version, steht in `quellen.yaml`:

- **Ausweis → Status:** Dokumentenstatus (XPassAusweis), ohne Werte, die nur Behörden brauchen
- **Fristen an Antrag und Bescheid:** Fristtyp (XZuFi)

## Voraussetzungen

- Ablago ab Version 0.357.0 (Länderteile)
- Paket **Basis** ab 1.10.0 – kommt bei der Installation aus dem Katalog mit

## Rechte und Netz

Dieses Paket enthält keinen Code und geht nicht ins Netz. Es legt nur Mappentypen, Ansichten und Automatisierungen an.

## Nach der Installation

1. Die Ämter, mit denen du zu tun hast (etwa das Finanzamt), als **Organisation** anlegen.
2. Bescheide aus der Post ablegen und unter *Betrifft* zuordnen; *Widerspruchsfrist* aus dem Bescheid übernehmen.
3. Unter Werkbank → Automatisierungen die Erinnerungen ausschalten, die du nicht brauchst.

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit dem Paketnamen im Titel.

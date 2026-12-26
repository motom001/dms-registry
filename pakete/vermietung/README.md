# Vermietung

Das Paket **Vermietung** ist für Vermieter mit wenigen Wohnungen – das vermietete Zweifamilienhaus, die Eigentumswohnung als Altersvorsorge, die Garage nebenan. Das Haus selbst ist eine **Immobilie** aus dem Paket Haus; dazu kommen **Wohnung** und **Nebenkostenabrechnung**; Mietverträge sind **Verträge** aus dem Paket Verträge (Vertragsart *Miete*), Ausgaben **Rechnungen** aus dem Paket Rechnungen und Bestellungen. Damit liegen Verträge, Kaution, Abrechnungen und Rechnungen je Haus beisammen, Ablago erinnert an die Fristen, und die Belege für die Anlage V sind nach Jahr sortiert. Installiert wird es unter **Werkbank → Pakete**; die Pakete **Basis**, **Haus**, **Verträge** und **Rechnungen und Bestellungen** kommen dabei automatisch mit.

> **Kein Ersatz für Steuer- oder Rechtsberatung.** Das Paket hilft beim Ordnen und erinnert an Termine. Ob eine Mieterhöhung zulässig ist, welche Kosten umlagefähig sind und was in die Anlage V gehört, klärst du mit deinem Steuerberater, einem Mieterverein bzw. Haus- und Grundbesitzerverein oder einer Anwältin.

**Österreich:** Begriffe, Fristen und typische Unterlagen bringt der Länderteil [Vermietung Österreich](../vermietung.at/README.md) mit (Ablago ab 0.357.0). Fristen in diesem Text gelten für Deutschland.

## Inhalt

| Mappentyp | wofür | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Wohnung | eine Einheit in der Immobilie | Immobilie, Bezeichnung (z. B. „EG links“), Lage, Wohnfläche, Zimmer, Zähler | – |
| Nebenkostenabrechnung | Betriebskostenabrechnung eines Jahres | Immobilie, Abrechnungsjahr, Zeitraum, versendet am, umlagefähige Kosten, Nachzahlungen/Guthaben, Steuerjahr, Rechnungen | **Versenden bis** (60 Tage vorher) |

**Mietverträge** legst du als **Vertrag** (Paket Verträge) mit der Vertragsart *Miete* an: *Betrifft* = die Wohnung, *Kunde* = die Mieter; Mietart, Kaltmiete, Vorauszahlung, nächste Mieterhöhung und Kaution stehen im Abschnitt *Miete*. Das Paket Verträge rechnet Status, *Kündigen bis* und Ende aus. **Ausgaben** legst du als **Rechnung** (Paket Rechnungen und Bestellungen) an: *Betrifft* = Immobilie oder Wohnung, dazu im Abschnitt *Vermietung* *Umlagefähig* und *Kostenart*.

**Register:** Die **Immobilie** zeigt Wohnungen, Abrechnungen und Rechnungen unter *Verknüpfungen*; die **Wohnung** ihre *Mietverträge* und *Ausgaben*. Dazu überall *Dokumente*, *Verknüpfungen* und *Historie*.

**Verweise:**

- **Mieter** sind **Personen**, **Hausverwaltung**, **Firma** und die Bank des Kautionskontos **Organisationen** – beides aus dem Paket Basis.
- **Steuerjahr** ist ein Steuerjahr aus dem Paket Finanzen, wenn es installiert ist – dort sammelst du die Unterlagen der Einkommensteuer, zu der die Anlage V gehört.
- **Immobilie** ist das Haus oder die Eigentumswohnung aus dem Paket Haus, mit Besitz „Eigentum“. Wartungen und Zählerstände dürfen auch auf eine einzelne Wohnung zeigen.
- **Verbleib Originaldokumente** zeigt auf einen **Ablageort** aus dem Paket Basis – wo der unterschriebene Mietvertrag, das Übergabeprotokoll oder der Kaufvertrag liegen.

**Fristen:** Ablago erinnert unter **Zu erledigen**:

- **Versenden bis** an der Nebenkostenabrechnung: Trag das Ende des Abrechnungszeitraums plus zwölf Monate ein. Danach sind Nachforderungen an die Mieter in der Regel ausgeschlossen.
- **Nächste Mieterhöhung möglich ab** am Mietvertrag (Abschnitt *Miete*): je nach Vertrag die nächste Staffel, die nächste Indexanpassung oder der früheste Termin für eine Erhöhung – das Datum trägst du selbst ein.
- **Kündigen bis** und **Endet am** am Mietvertrag rechnet das Paket Verträge aus und erinnert über seine Automatisierung „Vertrag rechtzeitig kündigen“.

**Ansichten:** *Vermietung* mit allem und darunter *Immobilien*, *Wohnungen*, *Mietverträge*, *Nebenkostenabrechnungen* und *Ausgaben*. *Abrechnung offen*, *Mieterhöhung möglich* und *Vertrag endet bald* stehen oben unter *Fristen → Vermietung* (Ordner *Fristen* aus dem Paket Basis). In bestehenden Ablagen bleiben sie nach einem Update, wo sie waren; verschieben kannst du sie unter **Werkbank → Ansichten** mit *Liegt unter*.

**Gleichbedeutende Wörter für die Suche:** *Nebenkosten, Betriebskosten* · *Nebenkostenabrechnung, Betriebskostenabrechnung* · *Kaltmiete, Nettokaltmiete, Grundmiete* · *Kaution, Mietkaution, Mietsicherheit* · *Mieter, Mietpartei*. Sie stehen in Ablago unter Werkbank → Pakete → Text aus PDF und Texterkennung.

**Ausprobieren:** Erfundene Unterlagen zum Ansehen lädst du unter **Werkbank → Demo-Daten**; sie lassen sich jederzeit wieder entfernen.

## Voraussetzungen

- Ablago ab Version 0.248 (für das Paket Rechnungen und Bestellungen)
- Pakete **Basis** ab 1.7.0, **Haus** ab 1.12.0, **Verträge** ab 1.1.0 und **Rechnungen und Bestellungen** ab 1.0.0 – werden bei der Installation aus dem Katalog mitinstalliert; **Finanzen** kommt mit Rechnungen und Bestellungen ab 1.1.0 mit; vorher bleibt das Steuerjahr leer

## Rechte und Netz

Dieses Paket enthält keinen Code. Es legt nur Mappentypen, Ansichten und Automatisierungen an.

## Nach der Installation

1. Je Haus oder Eigentumswohnung eine **Immobilie** mit Besitz „Eigentum“ anlegen, darin die **Wohnungen**.
2. Mieter als **Person** anlegen (Beziehung „Mieter/in“), dann je Mietverhältnis einen **Vertrag** mit der Vertragsart *Miete* und dem unterschriebenen Vertrag als Dokument.
3. Rechnungen rund ums Haus als **Rechnung** ablegen – *Betrifft* = Immobilie oder Wohnung, mit Steuerjahr und „Umlagefähig“, dann findest du sie für die Anlage V und die Nebenkostenabrechnung wieder.
4. Jedes Jahr eine **Nebenkostenabrechnung** mit *Versenden bis* anlegen; die Abrechnungen je Wohnung als Dokumente dazulegen.

Bestehende eigene Mappentypen ändert das Paket nicht. Ein Update ergänzt nur neue Felder, Register und Ansichten; was sich je Version ändert, steht unter **Änderungen** (CHANGELOG).

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit „Vermietung“ im Titel.

# Haus

Das Paket **Haus** bringt die Mappentypen **Immobilie**, **Wartung** und **Zählerstand**. Damit weißt du, wann die Heizung gewartet werden muss, wer sie zuletzt gewartet hat und wie sich der Verbrauch entwickelt – im Eigenheim genauso wie als Mieter. Installiert wird es unter **Werkbank → Pakete**; die Pakete **Basis** und **Verträge** kommen dabei automatisch mit.

## Inhalt

| Mappentyp | wofür | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Immobilie | Haus, Wohnung, Ferienwohnung, Garage, Grundstück | Bezeichnung (eindeutig), Art, Besitz (Eigentum oder Miete), Anschrift, Baujahr, Wohnfläche, Grundstücksgröße, Eigentümer/Vermieter (Person oder Organisation); bei Eigentum Hausverwaltung und Aktenzeichen Grundsteuer | – |
| Wartung | Heizung, Klimaanlage, Schornstein, Rauchmelder, Dach, Lüftung, Photovoltaik, Aufzug | Immobilie, Gegenstand, Gerät, Fachbetrieb, Wartungsvertrag, zuletzt am, Turnus (Monate), Notiz | **Nächste fällig** (30 Tage vorher) |
| Zählerstand | eine Ablesung | Immobilie, Zählerart (Strom, Gas, Wasser, Wärme, Einspeisung), Zählernummer, abgelesen am, Stand, Einheit | – |

**Register:** Die **Immobilie** zeigt unter *Wartungen* und *Zählerstände* alle Mappen, die auf sie verweisen; dazu *Dokumente*, *Verknüpfungen* und *Historie*. Wartung und Zählerstand gehören zu ihrer Immobilie.

**Verweise:**

- **Eigentümer/Vermieter (Person)** verweist auf eine oder mehrere **Personen** aus dem Paket Basis (z. B. ihr beide), **Eigentümer/Vermieter (Organisation)** auf eine **Organisation** (Gesellschaft, Erbengemeinschaft, Hausverwaltung).
- **Immobilie** an Wartung und Zählerstand darf auch eine **Wohnung** aus dem Paket Vermietung sein.
- **Gerät** ist eine **Anschaffung** aus dem Paket Haushalt, wenn es installiert ist – etwa die Heizung mit Seriennummer und Garantie.
- **Fachbetrieb** ist eine **Organisation** aus dem Paket Basis.
- **Wartungsvertrag** ist ein **Vertrag** aus dem Paket Verträge (Vertragsart z. B. „Sonstiges“).
- **Verbleib Originaldokumente** zeigt auf einen **Ablageort** aus dem Paket Basis – wo Grundbuchauszug, Kauf- oder Mietvertrag liegen.

**Fristen:** Trag nach jeder Wartung *Zuletzt am* und *Nächste fällig* ein („Zuletzt am“ plus Turnus). Ablago erinnert 30 Tage vorher unter **Zu erledigen**.

**Ansichten:** *Haus* mit allem und darunter *Immobilien*, *Wartungen* und *Zählerstände*. *Wartung fällig* – Wartungen, die in den nächsten drei Monaten fällig oder schon überfällig sind – steht oben unter *Fristen → Haus* (Ordner *Fristen* aus dem Paket Basis). In bestehenden Ablagen bleiben sie nach einem Update, wo sie waren; verschieben kannst du sie unter **Werkbank → Ansichten** mit *Liegt unter*.

**Ausprobieren:** Erfundene Unterlagen zum Ansehen lädst du unter **Werkbank → Demo-Daten**; sie lassen sich jederzeit wieder entfernen.

## Voraussetzungen

- Ablago ab Version 0.243 (für das Paket Verträge; Ablageort aus dem Paket Basis ab 0.212)
- Pakete **Basis** ab 1.6.0 (Ablageort) und **Verträge** ab 1.1.0 – werden bei der Installation aus dem Katalog mitinstalliert

## Rechte und Netz

Dieses Paket enthält keinen Code. Es legt nur Mappentypen und Ansichten an.

## Nach der Installation

1. Die eigene **Immobilie** anlegen.
2. Fachbetriebe (Heizungsbauer, Schornsteinfeger) als **Organisation** anlegen.
3. Je Wartung eine Mappe **Wartung** mit *Nächste fällig* anlegen; Rechnungen und Prüfprotokolle als Dokumente dazulegen.
4. Zählerstände beim Ablesen eintragen – am besten mit einem Foto des Zählers als Dokument.

Bestehende eigene Mappentypen ändert das Paket nicht. Ein Update ergänzt nur neue Felder, Register und Ansichten.

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit „Haus“ im Titel.

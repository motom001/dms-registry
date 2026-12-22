# Nachlass

Das Paket **Nachlass** gibt allem einen Platz, was nach einem Todesfall an Unterlagen kommt. Es ist für Menschen gemacht, die sich um die Angelegenheiten ihrer Eltern oder anderer Angehöriger kümmern. Es schließt an die Pakete **Vollmachten** und **Verfügungen** an: Die decken die Zeit zu Lebzeiten ab, Nachlass die Zeit danach.

**Es ist keine Rechtsberatung.** Das Paket hilft beim Ablegen und Wiederfinden. Bei Fragen zu Erbe, Ausschlagung oder Fristen helfen Nachlassgericht, Notariat oder eine Anwältin.

## Inhalt

| Mappentyp | wofür | wichtige Felder | Frist |
| --- | --- | --- | --- |
| Nachlass | eine Mappe je verstorbener Person | Verstorbene Person, Sterbedatum, Sterbeurkunde, Nachlassgericht, Aktenzeichen, Verfügung von Todes wegen, Erben, Kenntnis vom Erbfall am, Erbnachweis, Stand, Verbleib Original | **Ausschlagungsfrist bis** (14 Tage vorher) |

**Das gehört in die Mappe:**

- Benachrichtigung über die Testamentseröffnung mit Eröffnungsniederschrift
- Erbschein oder der Antrag darauf
- Erklärung zur Ausschlagung oder Annahme
- Nachlassverzeichnis
- Schreiben von Banken, Versicherungen und Rentenversicherung zum Todesfall
- Kündigungen von Verträgen der verstorbenen Person

**Woanders:** Die **Sterbeurkunde** ist eine Urkunde im Paket **Ämter & Papiere**, Testament und Erbvertrag sind Verfügungen im Paket **Verfügungen**. Sind die Pakete installiert, zeigt der Nachlass darauf. Ein Bescheid, etwa zur Witwenrente, bleibt ein Bescheid im Paket Ämter & Papiere.

**Ausschlagungsfrist:** In der Regel sind es sechs Wochen, nachdem man vom Erbfall und vom Grund der Erbschaft erfahren hat, mit Testament nicht vor der Bekanntgabe durch das Nachlassgericht. Hatte die verstorbene Person ihren letzten Wohnsitz nur im Ausland oder war der Erbe bei Fristbeginn im Ausland, sind es sechs Monate ([§ 1944 BGB](https://www.gesetze-im-internet.de/bgb/__1944.html)). Weil es auf den Einzelfall ankommt, rechnet Ablago die Frist nicht aus und trägt nichts vor. Bei mehreren Erben läuft sie für jede Person für sich.

**Verträge finden und kündigen:** An der Mappe der verstorbenen **Person** zeigt das Register *Verknüpfungen* die Mappen, die auf sie verweisen, etwa Verträge, Konten oder Fahrzeuge. Das ist die Liste zum Durchgehen.

**Ansicht:** *Nachlass* mit allen Nachlässen und ihrem Stand.

**Automatisierung** (nach der Installation aus): Ausschlagungsfrist läuft ab.

**Beispiele (optional):** der Nachlass des Großvaters der erfundenen Familie Muster mit dem Amtsgericht Musterstadt.

## Wer was sehen darf

**Nach der Installation sieht jede Person mit eigenem Zugang alle Nachlässe** – das Paket bringt keine Regeln mit. Entscheide deshalb vor der ersten Mappe bewusst, wer sie sehen soll:

1. Unter **Werkbank → Benutzer** eine Rolle anlegen, z. B. **Erben**.
2. Am Mappentyp **Nachlass** eine Regel anlegen: wenn *Benutzer hat nicht Rolle Erben* → **✗ C R U D P**.
3. Im **Testlauf** mit einem anderen Benutzer prüfen.

Mehr im Administratorhandbuch unter „Berechtigungen“.

**KI-Dienste:** Mappentypen aus Paketen sind für KI-Dienste gesperrt, bis die Verwaltung sie ausdrücklich zulässt. Wir empfehlen, den Nachlass **nicht** für KI-Dienste zuzulassen.

## Voraussetzungen

- Ablago ab Version 0.335
- Paket **Basis** ab 1.12.0 – kommt bei der Installation aus dem Katalog mit. Empfohlen: **Ämter & Papiere** und **Verfügungen**.

## Rechte und Netz

Dieses Paket enthält keinen Code und geht nicht ins Netz. Es legt nur einen Mappentyp, eine Ansicht, eine Automatisierung und auf Wunsch Beispiel-Mappen an.

## Nach der Installation

1. Festlegen, wer Nachlässe sehen darf (siehe oben).
2. Das Nachlassgericht als **Organisation** anlegen und die Mappe **Nachlass** zur verstorbenen Person.
3. „Ausschlagungsfrist bis“ eintragen und unter Werkbank → Automatisierungen „Ausschlagungsfrist läuft ab“ einschalten.

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit dem Paketnamen im Titel.

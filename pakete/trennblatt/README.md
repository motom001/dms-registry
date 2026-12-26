# Trennblatt

Mit dem Paket **Trennblatt** scannst du einen ganzen Stapel Briefe auf einmal, und in Ablago wird trotzdem **jeder Brief eine eigene Post**. Du legst zwischen zwei Briefe ein Trennblatt mit Barcode. Der Sammelscan kommt wie gewohnt als eine Post in Ablago. Das Paket findet die Trennblätter, teilt den Scan dort und lässt die Trennblätter weg.

Gehören zu einem Brief **Anlagen**, legst du vor jede ein **Anlagen-Trennblatt**. Dann wird daraus ein Hauptdokument mit Anlage 1, 2, 3 in derselben Post.

Klebt auf einem Brief ein **Archivnummer-Aufkleber** von Ablago, bekommt das Dokument der neuen Post gleich diese Archivnummer.

Das Paket läuft im **Paket-Läufer** von Ablago: abgeschottet als WebAssembly, ohne Netz.

## So geht’s

1. **Trennblätter drucken:** Klicke unter **Werkbank → Pakete → Trennblatt → Einstellungen** auf **Trennblätter drucken**. Ablago öffnet ein PDF mit zwei Seiten: dem Trennblatt und dem Anlagen-Trennblatt (großes „ANLAGE“, doppelter Rahmen). Drucke es mit 100 % auf A4. Ein paar Blätter reichen, du kannst sie immer wieder verwenden. So sehen sie aus: [`vorlage/trennblatt.pdf`](vorlage/trennblatt.pdf), [`vorlage/anlagen-trennblatt.pdf`](vorlage/anlagen-trennblatt.pdf).
2. **Stapel vorbereiten:** Lege zwischen je zwei Briefe ein Trennblatt. Vor den ersten Brief brauchst du keins, schadet aber auch nicht. Hat ein Brief Anlagen, lege vor jede Anlage ein Anlagen-Trennblatt.
3. **Scannen:** Scanne den ganzen Stapel in ein PDF. Scannst du beidseitig, ist das kein Problem: Die leere Rückseite eines Trennblatts oder Anlagen-Trennblatts fällt mit weg. Leere Rückseiten der Briefe selbst markiert das Paket [Leerseiten](../leerseiten/) – sie fallen weg, wenn du die Post in eine Mappe übernimmst.
4. **In Ablago:** Das PDF kommt wie jede andere Post in Ablago, über den Eingangsordner, **+ Post**, den Scanner, WebDAV, die API oder einen Import. Post aus dem **E-Mail-Postfach** teilt das Paket nicht: Eine E-Mail bleibt eine Post.
5. **Fertig:** Nach ein paar Sekunden siehst du unter **Post** für jeden Brief eine neue Post „*Betreff* (Teil 1)“, „(Teil 2)“ … mit Stand **Neu**. Die ursprüngliche Post hat danach Stand **Erledigt**, behält den ganzen Scan und verweist auf die neuen Posts. Es geht also nichts verloren.

```
Brief A · Trennblatt · Brief B · Trennblatt · Brief C (2 Seiten)
   → Post „Scan (Teil 1)“: Brief A
   → Post „Scan (Teil 2)“: Brief B
   → Post „Scan (Teil 3)“: Brief C, beide Seiten
```

### Beispiel Werkstatt: ein Brief mit Anlagen

Nach dem Werkstattbesuch hast du vier Blätter: die Zusammenfassung, das Protokoll der Hauptuntersuchung (HU/AU), die Liste der Arbeiten und die Teilebestellung. Sie gehören zusammen, die Zusammenfassung ist das Hauptdokument. Lege vor jedes der drei anderen ein Anlagen-Trennblatt:

```
Zusammenfassung · Anlagen-Trennblatt · HU/AU-Protokoll · Anlagen-Trennblatt · Arbeiten · Anlagen-Trennblatt · Teilebestellung
   → eine neue Post „Scan“ mit dem Dokument „Zusammenfassung“
        Anlage 1: HU/AU-Protokoll
        Anlage 2: Arbeiten
        Anlage 3: Teilebestellung
```

Mit normalen Trennblättern kombiniert:

```
Brief A · Anlagen-Trennblatt · Anlage zu A · Trennblatt · Brief B · Anlagen-Trennblatt · Anlage 1 zu B · Anlagen-Trennblatt · Anlage 2 zu B
   → Post „Scan (Teil 1)“: Brief A mit Anlage 1
   → Post „Scan (Teil 2)“: Brief B mit Anlage 1 und 2
```

Ein Anlagen-Trennblatt beginnt immer eine Anlage zum Brief davor und reicht bis zum nächsten Anlagen-Trennblatt oder Trennblatt. Ein normales Trennblatt beendet die Anlagen und beginnt den nächsten Brief.

- **Nie als erstes Blatt:** Liegt ein Anlagen-Trennblatt ganz vorn (oder direkt hinter einem Trennblatt), gibt es keinen Brief, zu dem die Anlage gehören könnte. Dann zählt es wie ein normales Trennblatt, und die Post bekommt den Hinweis „Anlagen-Trennblatt am Anfang – als neues Dokument behandelt“.
- Ein Anlagen-Trennblatt ohne Seiten dahinter (etwa ganz am Ende) fällt einfach weg.
- Ein Archivnummer-Aufkleber auf einer Anlage gilt für das Hauptdokument.

### Archivnummer gleich mit

Hast du in der Werkbank unter **Nummernkreise** Archivnummer-Aufkleber gedruckt (Barcode `DMS-ASN:<nummer>`), dann klebe einen davon auf den Brief, bevor du scannst. Das Paket liest den Aufkleber und setzt die Nummer am Dokument der neuen Post. Später findest du das Papieroriginal über diese Nummer, und ein Handscanner springt im Suchfeld direkt zum Dokument. Ein Aufkleber auf dem Trennblatt selbst gilt für den Brief danach.

Liegt kein Trennblatt im Scan, setzt das Paket nur die Archivnummer am Dokument (ein Brief, ein Aufkleber). Gibt es die Nummer schon an einem anderen Dokument, lässt das Paket sie weg und schreibt eine Warnung ins Protokoll.

## Ausprobieren

Unter **Werkbank → Pakete → Trennblatt → Ausprobieren** lädst du einen Sammelscan (PDF) hoch und siehst, was das Paket damit täte: welche Seiten Trennblätter, Anlagen-Trennblätter oder Archivnummer-Aufkleber sind, welche Seiten wegfallen und welche Posts mit welchen Anlagen daraus würden. Es gelten die Einstellungen, die du gerade eingetragen hast, auch ohne zu speichern. In deiner Ablage ändert sich nichts.

Ob die Post zum Teilen passt (Kanal, Stand, nur ein Dokument), prüft das Ausprobieren nicht – es kennt nur die Datei.

## Wann das Paket teilt

Das Paket schaut sich ein hochgeladenes PDF an, wenn alles davon stimmt:

- Es liegt in einer **Post** mit Stand **Neu**, die **eingeht** und nicht aus dem E-Mail-Postfach kommt.
- Die Post hat **genau dieses eine Dokument**, also einen Sammelscan. Eine E-Mail mit mehreren Anhängen bleibt, wie sie ist.
- Der **Kanal** der Post ist unter „Nur Post aus diesen Kanälen“ gewählt, oder dort ist nichts gewählt.
- Das PDF hat höchstens so viele Seiten wie eingestellt.

Findet es kein Trennblatt oder nur einen Brief ohne Anlagen, ändert es nichts. Diese Regel gilt gleich für Eingangsordner, Hochgeladen, Scan, WebDAV, API und Import.

## Was das Paket darf

Bei der Installation zeigt Ablago diese Rechte und lässt sie dich bestätigen:

- **Mappen lesen, anlegen und ändern: Post.** Das Paket liest die Post, in die der Scan kam, und legt beim Teilen neue Posts an. Andere Mappen sieht es nicht. Löschen kann ein Paket nie.
- **Dokumente schreiben.** Das Paket holt die Seiten als Graustufenbild, teilt das PDF und setzt die Archivnummer.
- **Anlagen beim Teilen anlegen** (`dms:anlagen`). Anlagen entstehen nur in den neuen Posts, die beim Teilen entstehen, nie in Mappen.
- **Hinweise an Mappen setzen** (`dms:hinweise`). Das Paket nutzt das nur für den Hinweis, wenn ein Scan mit einem Anlagen-Trennblatt beginnt.
- **Kein Netz.**
- Es reagiert auf **Dokument hochgeladen**.

In der Historie der Posts steht „Paket Trennblatt“ als Urheber.

## Einstellungen

Unter **Werkbank → Pakete → Trennblatt → Einstellungen**:

| Einstellung | Standard | Bedeutung |
| --- | --- | --- |
| Barcode auf dem Trennblatt | `ABLAGO-TRENNEN` | Inhalt des Barcodes, an dem ein neuer Brief beginnt. Groß- und Kleinschreibung zählen nicht. Höchstens 40 Zeichen, nur Buchstaben ohne Umlaute, Ziffern und Zeichen wie `-` oder `_`, nicht `DMS-ASN:` am Anfang (das prüft Ablago beim Speichern). |
| Barcode für Anlagen | `ABLAGO-ANLAGE` | Inhalt des Barcodes, an dem eine Anlage zum Brief davor beginnt. Dieselben Regeln; muss sich vom Barcode auf dem Trennblatt unterscheiden, sonst teilt das Paket ohne Anlagen und schreibt das ins Protokoll. |
| Trennblatt behalten | Nein | Ja: Jedes Trennblatt bleibt als erste Seite der neuen Post, jedes Anlagen-Trennblatt als erste Seite seiner Anlage. |
| Leere Rückseite mit entfernen | Ja | Eine leere Seite direkt nach einem Trennblatt oder Anlagen-Trennblatt (beidseitiger Scan) fällt mit weg. Leer heißt wie beim Paket [Leerseiten](../leerseiten/) in der Stufe „vorsichtig“: Lochung, Staub und Schatten am Rand zählen nicht, eine Bleistiftnotiz oder ein Stempel schon. |
| Nur Post aus diesen Kanälen | leer (alle) | Eingangsordner, Hochgeladen, Scan, WebDAV, API, Import. Post aus dem E-Mail-Postfach teilt das Paket nie. |
| Archivnummer aus dem Aufkleber übernehmen | Ja | Barcode `DMS-ASN:<nummer>` auf einer Seite setzt die Archivnummer. |
| Auflösung (dpi) | 300 | 150–400. Für Trennblätter reichen 150 dpi, kleine Archivnummer-Aufkleber brauchen 300. |
| Höchstens so viele Seiten | 60 | Längere Scans prüft das Paket nicht. |

### Eigener Barcode

Du willst einen anderen Inhalt als `ABLAGO-TRENNEN` oder `ABLAGO-ANLAGE`, zum Beispiel weil ein anderes Programm schon so ein Trennblatt nutzt? Dann trag ihn in den Einstellungen ein, speichere und klicke auf **Trennblätter drucken** – die neuen Blätter tragen deinen Barcode. Ohne Ablago geht es auch mit dem Skript:

```sh
python3 vorlage/trennblatt.py --text MEIN-TRENNBLATT mein-trennblatt.pdf
python3 vorlage/trennblatt.py --anlage --text MEINE-ANLAGE meine-anlage.pdf
```

Gesucht wird immer genau nach dem, was in den Einstellungen steht. Hast du noch Trennblätter mit `DMS-TRENNEN` (der Vorgabe bis 1.2), trag diesen Wert ein, dann funktionieren sie weiter.

Das Skript braucht nur Python 3, keine weiteren Pakete. Jedes Trennblatt mit einem Code-128-Barcode dieses Inhalts funktioniert.

## Messung

In Ablago 0.91 (Paket-Läufer mit Standardgrenzen: 256 MB, 120 s) auf amd64 mit 300 dpi:

| Scan | Dauer eines Aufrufs | Speicher |
| --- | --- | --- |
| 5 Seiten (3 Briefe, 2 Trennblätter) | 1,8 s | 9 MB |
| 8 Seiten, beidseitig und schief gescannt | etwa 6 s | 9 MB |

Den größten Teil der Zeit braucht Ablago, um die Seiten zu rastern. Mit dem Standard von 60 Seiten bleibt ein Aufruf deutlich unter der Zeitgrenze. Willst du längere Stapel teilen, setz die Auflösung auf 150 dpi (Archivnummer-Aufkleber werden dann oft nicht mehr gelesen).

## Grenzen

- Das Paket liest **Code 128**, so wie Ablago seine Aufkleber druckt. QR-Codes und DataMatrix liest es nicht: Der eigene Leser für Code 128 ist klein und schnell, ein Leser für 2D-Codes würde das Paket um ein Vielfaches größer machen und jede Seite langsamer. Auf dem Trennblatt bringt ein 2D-Code nichts, was die zwei großen Barcodes nicht schon leisten.
- Barcodes auf stark schiefen Seiten (mehr als etwa 15°) oder auf sehr kleinen Aufklebern bei niedriger Auflösung findet es unter Umständen nicht. Dann bleibt der Scan ungeteilt, und du kannst ihn in Ablago von Hand teilen (**Post → Dokument → Seiten bearbeiten**).
- Eine Post mit mehreren Dokumenten teilt das Paket nicht.
- Post aus dem E-Mail-Postfach teilt das Paket nicht.
- Höchstens 99 Anlagen je Brief (Grenze von Ablago).

## Voraussetzungen

- Ablago **0.357.0** oder neuer (Trennblätter drucken, Ausprobieren mit Seitenbildern).

## Für Entwickler

| Datei | Inhalt |
| --- | --- |
| [`code/trennblatt.cpp`](code/trennblatt.cpp) | das Modul (Ablago-Paket-ABI 1): Ereignis → Seiten über die API → Barcodes → Post teilen (mit Anlagen), Archivnummer setzen, Hinweis |
| [`code/barcode.c`](code/barcode.c), [`code/barcode.h`](code/barcode.h) | eigener, kleiner Code-128-Leser (Zeichensätze A, B, C) für Graustufenbilder: tastet Zeilen und Spalten ab, örtliche Schwelle, Kanten auf Bruchteile eines Bildpunkts, liest in beide Richtungen, Prüfziffer |
| [`code/json.h`](code/json.h) | kleiner JSON-Leser (aus dem Paket Texterkennung) |
| [`gemeinsam/leerseite/leerseite.h`](../../gemeinsam/leerseite/leerseite.h) | leere Rückseite erkennen – dieselbe Erkennung wie das Paket [Leerseiten](../leerseiten/) (Stufe „vorsichtig“), beim Bau mit `-I` eingebunden |
| [`code/bauen.sh`](code/bauen.sh) | Bau mit dem WASI-SDK, ohne fremde Bibliotheken; danach der Test des Barcode-Lesers, wenn ein C-Compiler da ist |
| [`vorlage/trennblatt.py`](vorlage/trennblatt.py), [`vorlage/pdf.py`](vorlage/pdf.py) | erzeugen [`vorlage/trennblatt.pdf`](vorlage/trennblatt.pdf) und (mit `--anlage`) [`vorlage/anlagen-trennblatt.pdf`](vorlage/anlagen-trennblatt.pdf), nur mit der Standardbibliothek |
| [`tests/barcode_test.c`](tests/barcode_test.c) | künstliche Scans: schief, verrauscht, unscharf, verlaufene Tinte, auf dem Kopf, quer, kleinste Aufkleber; Textseiten ohne Fehllesung |
| [`tests/beispiel.py`](tests/beispiel.py) | Beispiel-PDFs: 3 Briefe mit 2 Trennblättern, dasselbe beidseitig und schief „gescannt“, ein Scan ohne Trennblatt, eine Trennblatt-Rückseite mit Bleistiftnotiz; mit Anlagen: nur Hauptdokument, Werkstatt (Hauptdokument + 3 Anlagen), zwei Briefe mit je Anlagen, Anfang mit Anlagen-Trennblatt, beidseitiger Scan |
| [`tests/modul_test.mjs`](tests/modul_test.mjs) | das gebaute Modul in Node mit einer Nachbildung der Ablago-Importe und der API |
| [`tests/pruefen.sh`](tests/pruefen.sh) | alles zusammen |

```sh
WASI_SDK=$(werkzeuge/wasi-sdk.sh) python3 werkzeuge/bauen.py pakete/trennblatt   # Modul und Test des Barcode-Lesers
pakete/trennblatt/tests/pruefen.sh                                                # alle Tests (braucht node und Poppler)
```

Die Schnittstelle beschreibt das Entwicklerhandbuch von Ablago unter [Pakete mit Code](https://help.ablago.app/entwickler/aktuell/pakete-code/).

## Lizenz

Apache-2.0 (siehe `LICENSE`). Das Paket enthält keinen fremden Code.

# Änderungen

## 1.4.0

- **Trennblätter direkt aus Ablago drucken** (dms-registry #151): Unter *Einstellungen* steht neben den Barcodes **„Trennblätter drucken“**, dieselbe Aktion auf der Übersicht des Pakets. Ablago öffnet ein PDF mit dem Trennblatt und dem Anlagen-Trennblatt – mit den gespeicherten Barcodes, in der Sprache deiner Ablage.
- **Neu gestaltete Blätter:** nur Schwarz auf Weiß und ohne gefüllte Flächen, das spart Toner. Das Anlagen-Trennblatt erkennst du am großen „ANLAGE“ und am doppelten Rahmen. Der Barcode steht oben und unten. Vorhandene Blätter funktionieren weiter.
- **Ausprobieren** (dms-registry #232): Unter *Ausprobieren* lädst du einen Sammelscan hoch und siehst, welche Trennblätter das Paket erkennt, welche Seiten wegfallen und welche Posts mit welchen Anlagen und Archivnummern daraus würden. In deiner Ablage ändert sich nichts.
- Braucht Ablago 0.357.0; ältere Versionen bleiben bei 1.3.0.

## 1.3.0

- **Anlagen-Trennblatt** (dms-registry #152, Ablago #998): Neue Einstellung **„Barcode für Anlagen“** (Vorgabe `ABLAGO-ANLAGE`). Ein Anlagen-Trennblatt beginnt eine Anlage zum Brief davor; mehrere hintereinander ergeben Anlage 1, 2, 3 … – zum Beispiel ein Werkstattbesuch: Zusammenfassung mit HU/AU-Protokoll, Arbeiten und Teilebestellung als Anlagen. Zum Ausdrucken: `vorlage/anlagen-trennblatt.pdf` (gestreifter Rand oben).
- Ein Anlagen-Trennblatt am Anfang (ohne Brief davor) zählt wie ein normales Trennblatt; die Post bekommt den Hinweis „Anlagen-Trennblatt am Anfang – als neues Dokument behandelt“. Ein Anlagen-Trennblatt ohne Seiten dahinter fällt weg.
- „Trennblatt behalten“ und „Leere Rückseite mit entfernen“ gelten für beide Blätter.
- **Vorgabe für das Trennblatt jetzt `ABLAGO-TRENNEN`** statt `DMS-TRENNEN` (auch auf `vorlage/trennblatt.pdf`). Gesucht wird genau nach dem Wert in den Einstellungen: Wer `DMS-TRENNEN` eingestellt hat, behält ihn und seine Blätter.
- Prüfung beim Speichern: Keiner der beiden Barcodes darf mit `DMS-ASN:` beginnen (Archivnummer-Aufkleber). Sind beide gleich, teilt das Paket ohne Anlagen und schreibt das ins Protokoll.
- **Post aus dem E-Mail-Postfach teilt das Paket nie** (Ablago #999) – eine E-Mail bleibt eine Post. „E-Mail-Postfach“ steht deshalb nicht mehr unter „Nur Post aus diesen Kanälen“.
- Neue Rechte: **Anlagen beim Teilen anlegen** (`dms:anlagen`) und **Hinweise an Mappen setzen** (`dms:hinweise`, nur für den Hinweis oben). Ablago-Version unverändert (0.286.0).

## 1.2.1

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 1.2.0

- **Prüfregel für den Barcode** (dms-registry #202, Ablago #996): höchstens 40 Zeichen, nur Buchstaben ohne Umlaute, Ziffern und Zeichen wie `-` oder `_`. Was ein Code-128-Barcode nicht tragen kann, sagt Ablago jetzt direkt am Feld, statt dass das Paket das Trennblatt nie findet.
- Braucht Ablago 0.286.0; ältere Versionen bleiben bei 1.1.1.

## 1.1.1

- Kurzbeschreibung in Alltagssprache, ohne Fachwörter (dms-registry #80).

## 1.1.0

- Leere Rückseite eines Trennblatts: dieselbe Erkennung wie das neue Paket **Leerseiten** (`gemeinsam/leerseite/`, dms #997), Stufe „vorsichtig“. Lochung, Staub und Schatten am Rand zählen nicht, eine Bleistiftnotiz, ein Stempel oder durchscheinende Schrift schon – solche Rückseiten bleiben jetzt im Brief, statt wegzufallen. Die Einstellung „Leere Rückseite mit entfernen“ bleibt (keine Doppelung: *Leerseiten* sieht nach dem Teilen nur noch die Seiten der Briefe).
- Manifest: Herausgeber `app.ablago`, Kategorie, Symbol und Kurzanleitung stehen jetzt im Manifest. Rechte und Ablago-Version unverändert.

## 1.0.2

- Texte: Das Programm heißt jetzt **Ablago** (dms-registry #111). Inhalt, Rechte und Verhalten sind unverändert.

## 1.0.1

- Rechte: nur noch **Post** lesen, anlegen und ändern (`dms:post`) statt aller Mappentypen (`"*"`). Andere Mappen sieht das Paket nicht mehr. Braucht DMS **0.94.0** oder neuer. Verhalten sonst unverändert.

## 1.0.0

- Erste Fassung: teilt einen Sammelscan in einer neuen Post an Trennblättern mit Code-128-Barcode (`DMS-TRENNEN`) in mehrere Posts; Trennblätter und ihre leeren Rückseiten fallen weg.
- Archivnummer-Aufkleber (`DMS-ASN:<nummer>`) setzen die Archivnummer am Dokument der neuen Post.
- Einstellungen: Barcode-Inhalt, Trennblatt behalten, leere Rückseite, Kanäle, Archivnummer, Auflösung, Seitenzahl.
- Eigener Code-128-Leser ohne fremde Bibliotheken; Trennblatt zum Ausdrucken (`vorlage/trennblatt.pdf`).

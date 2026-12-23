# Änderungen

## 2.5.6

- **Deutsche Briefe gelten nicht mehr als Portugiesisch oder Polnisch** (motom001/dms#2346): Einzelne Buchstaben, die beim Lesen aus Lochung, Falz und Rand entstehen, zählen nicht mehr als Wörter einer Sprache.

## 2.5.5

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 2.5.4

- Wege in der Werkbank aktualisiert: *Werkbank → Pakete → Text aus PDF und Texterkennung* bzw. *→ Archivfassung (PDF/A)* (dms-registry #262).

## 2.5.3

- **Auswahl der Mappentypen** (dms-registry #209): Nennt ein Ereignis den Mappentyp nicht, liest das Paket die Mappe – und las dabei bisher eine ältere Form der Antwort von Ablago. So galt die Auswahl „Nur diese“ bzw. „Ausgeschlossen“ in diesem seltenen Fall nicht. Jetzt gilt sie immer.

## 2.5.2

- Kurzbeschreibung in Alltagssprache, ohne Fachwörter (dms-registry #80).

## 2.5.1

- Kurzanleitung „So nutzt du es“ im Katalog und nach der Installation in Ablago (dms-registry #198, motom001/dms#1047).

## 2.5.0

Zusatzsprachen unter neuer Id (dms-registry #173, motom001/dms#1084).

- **Liest die Zusatzsprachen unter beiden Namen:** `texterkennung.<sprache>` (neu, ab Ablago 0.229.0) und `texterkennung_<sprache>` (bisher). So erkennt das Paket weiter, auch während eine Installation umzieht. Die Zusatzsprachen ab 1.1.0 brauchen diese Version.
- Fehlende Sprachdaten nennen das Zusatzpaket mit der neuen Id, z. B. „fra (Zusatzpaket texterkennung.fra)“.
- Herausgeber `app.ablago` im Manifest. Inhalt, Rechte und Einstellungen sind unverändert; weiter ab Ablago 0.179.0.

## 2.4.0

Mappentypen ausschließen fertig gestellt (dms-registry #105). **Braucht Ablago 0.179.0** wie 2.3.0.

- **Regel im Hilfetext vollständig:** Beide leer – alle Mappentypen. „Nur diese“ leer – alle außer den ausgeschlossenen. „Nur diese“ gefüllt – nur diese, ausgeschlossene gelten zusätzlich.
- **Ausgelassene Dokumente warten nicht (wie bisher, jetzt getestet):** Ein Dokument in einem ausgeschlossenen oder nicht gewählten Mappentyp beendet das Paket mit Erfolg und ohne Volltext; Ablago zeigt es dann nicht mehr als „wartet auf Texterkennung“ (Text aus dem PDF bleibt). Die Meldung am Dokument nennt den Grund: „Mappentyp ausgeschlossen“ bzw. „Mappentyp nicht gewählt“.
- **Weniger Anfragen:** Den Mappentyp nimmt das Paket aus dem Ereignis (`daten.typ`); die Mappe liest es nur noch, wenn das Ereignis ihn nicht nennt.
- Neu: Tests der Regel im Modultest (`tests/ci.sh`) – leer mit Ausschluss, gefüllt mit Ausschluss, alte Form der Auswahl, Mappentyp aus dem Ereignis und aus der Mappe.

## 2.3.0

- **„Diese Mappentypen ausschließen“** (dms-registry #105): neben „Nur diese Mappentypen“, beide als Mehrfachauswahl wie in Verweisfeldern (DMS #658). Ist „Nur diese“ leer, erkennt das Paket alle Mappentypen außer den ausgeschlossenen; ein Typ kann nicht in beiden Feldern stehen.
- Die bisherige Auswahl „Nur diese Mappentypen“ bleibt beim Update erhalten. Braucht Ablago 0.179.0.

## 2.2.1

- Texte: Das Programm heißt jetzt **Ablago** (dms-registry #111). Inhalt, Rechte und Verhalten sind unverändert.

## 2.2.0

Wortpositionen für die Archivfassung (dms-registry #29, motom001/dms#631).

- **Lage jedes Worts:** Das Paket schickt mit dem Volltext zu jeder erkannten Seite die Wörter mit ihrer Lage (`woerter`, `[Text, x, y, b, h]` relativ zur Seite, wie das DMS sie liefert) – auch bei abschnittsweise erkannten Dokumenten und bei gemischten PDFs (Seiten mit Textebene: keine Angabe, deren Wörter liest das DMS selbst). Hat das Paket eine Seite zum Lesen gedreht, rechnet es die Lage zurück. Damit legt das Paket [PDF/A](../pdfa/) die Textebene seiner Archivfassung genau auf die Wörter.
- **Weiter mit älteren DMS:** DMS vor 0.149.0 übergehen die Angabe; nimmt ein DMS den Volltext mit Wortpositionen nicht an (zu groß, abgelehnt), schickt das Paket ihn ohne sie. Die Voraussetzung bleibt DMS 0.139.0.
- Bei sehr langen Dokumenten (Zwischenstand über etwa 2,5 MB Wortpositionen) bekommen die übrigen Seiten keine Wortpositionen; das Ergebnis nennt es.
- Kategorien und Symbol stehen jetzt im Manifest (#98). Ein langes Dokument, das bei der Aktualisierung gerade abschnittsweise erkannt wurde, fängt mit 2.2.0 von vorn an.
- Neu: Test des Moduls mit einer Nachbildung des DMS (`tests/ci.sh`).

## 2.1.1

- Name „Texterkennung (Deutsch und Englisch)“ und neue Beschreibung: Das Paket ist das Grundpaket, weitere Sprachen kommen als Zusatzsprachen (Französisch, Spanisch, Italienisch, Niederländisch, Portugiesisch, Polnisch, Türkisch, Russisch, Ukrainisch, Arabisch). Sonst unverändert.

## 2.1.0

Dokumente in mehreren Sprachen (motom001/dms#579). **Braucht DMS 0.139.0.**

- **Sprache je Seite:** Bei *Sprache: Automatisch* erkennt das Paket die Sprache jeder Seite einzeln. Es liest eine Seite zuerst in der Sprache der Seite davor (am Anfang Deutsch), erkennt die Sprache des Texts und liest sie in einer anderen erkannten Sprache ein zweites Mal, wenn deren Sprachdaten da sind – die sicherere Lesung gilt. Bisher entschied die erste Seite mit Text für das ganze Dokument; ein französisches Schreiben hinter einem deutschen Begleitbrief verlor seine Akzente.
- **Mischseiten:** Stehen auf einer Seite zwei Sprachen (je mindestens ein Fünftel des Texts), liest das Paket sie zusätzlich mit beiden zugleich (Tesseract `deu+fra`). Ist das mindestens 2 Prozentpunkte sicherer, gilt diese Lesung und die Seite bekommt beide Sprachen.
- **Sprachen an das DMS:** Der Volltext geht mit den Seiten (getrennt durch Seitenvorschub) und `seitensprachen` an das DMS. Das DMS zeigt „Deutsch, enthält auch Französisch“, durchsucht jede Seite mit den Wortstämmen ihrer Sprache und schlägt bei einem Sprachwechsel „Post teilen?“ vor. Bei festen Sprachen (Deutsch, Englisch, beide) meldet das Paket je Seite die Sprache ihres Texts, ohne zweiten Durchgang.
- **Gemischte PDFs** (Textseiten und gescannte Seiten): Die erkannten Seiten kommen an ihre Stelle zwischen den Textseiten (bisher hinten angehängt); das DMS liefert dafür den Text je Seite.
- Die Meldung am Dokument nennt die Sprachen („3 Seiten, 1230 Zeichen, deu, enthält auch fra, 1 Mischseite, 2× zweiter Durchgang“).
- Ein langes Dokument, das bei der Aktualisierung gerade abschnittsweise erkannt wurde, fängt mit 2.1.0 von vorn an.

## 2.0.0

Die Texterkennung wandert aus dem DMS in dieses Paket (DMS 0.133.0, motom001/dms#458; seit DMS 0.134.0 ohne Tesseract im Image, motom001/dms#459). Das Paket ist jetzt **die** Texterkennung des DMS und erkennt so gut wie die bisher eingebaute (siehe Messung im README).

- **Braucht DMS 0.133.0.** Neues Recht „Texterkennung übernehmen“ (`dms:texterkennung`): Das DMS liest selbst nur die Textebene von PDFs; Dokumente ohne Text stehen auf „wartet auf Texterkennung (Paket Texterkennung)“, bis das Paket fertig ist. Das Paket reagiert nur noch auf **Volltext fertig** (statt „Dokument hochgeladen“ und „Texterkennung fertig“).
- **„Vorhandenen Volltext verwerfen und neu erkennen“** (Standard: aus) ersetzt „Nur Dokumente ohne Text“. Aus: Text aus dem PDF bleibt, nur Dokumente ohne Text werden erkannt. An: jedes PDF und Bild wird neu erkannt. **Volltext neu erzeugen → Für alle Dokumente** in der Werkbank erkennt immer neu. Wer „Nur Dokumente ohne Text“ ausgeschaltet hatte, schaltet nach dem Update „verwerfen“ ein.
- **Sprache: Automatisch** (neuer Standard): erster Durchgang Deutsch, Sprache aus dem Text erkennen, bei einer anderen Sprache die Seite in dieser ein zweites Mal lesen, die sicherere Lesung gilt (wie im DMS seit 0.90 – hier aber auch bei sicherem erstem Durchgang, sonst fehlen z. B. die Akzente). Fehlende Sprachdaten stehen im Protokoll des Pakets und im Ergebnis.
- **Seiten selbst aufrichten** (osd): Lage (quer, auf dem Kopf) und Schrift (z. B. Kyrillisch) je Seite erkennen. Neu im Paket: `osd.traineddata`.
- **Lange Dokumente abschnittsweise:** etwa eine Minute je Aufruf, dann setzt der Läufer gleich fort (`weiter`). Die Zeitgrenze von 2 Minuten greift nicht mehr; am Dokument steht „Seite 20 von 64“. Höchstens so viele Seiten: Standard 100 (bis 1000).
- **Gemischte PDFs** (Textseiten und gescannte Seiten): erkennt nur die Seiten ohne Text und hängt ihren Text an den Text aus dem PDF an.
- **Bilder:** JPEG und PNG (das DMS liefert das Seitenbild seit 0.133.0); TIFF liefert das DMS nicht.
- **Weitere Sprachen als Zusatzpakete** (`texterkennung_<sprache>`), Muster: [texterkennung_fra](../texterkennung.fra/).

## 1.0.0

- Erste Fassung: Tesseract 5.5.1 und Leptonica 1.85.0 als WebAssembly, Sprachen Deutsch und Englisch (tessdata_fast), Einstellungen für Sprache, „Nur Dokumente ohne Text“, Seitenzahl, Auflösung und Mappentypen.

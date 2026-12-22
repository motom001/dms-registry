# Übersetzen

Mit dem Paket **Übersetzen** liest jede Person Briefe, Notizen und Felder **auf Knopfdruck in ihrer eigenen Sprache**. Drücke auf **Übersetzung anzeigen**, und Ablago zeigt den Text übersetzt, deutlich als maschinelle Übersetzung gekennzeichnet. Mit einem Klick bist du wieder beim Original. Gespeichert wird immer nur das Original.

Alles bleibt im Haus: Das Paket rechnet mit den Modellen von [Firefox Translations](https://github.com/mozilla/translations) im **Paket-Läufer** von Ablago, auf dem Prozessor deines Geräts, ohne Internet und ohne zusätzlichen Dienst.

**Beispiel:** Oma liest Ablago auf Türkisch. Am Volltext der Stromrechnung drückt sie auf **Übersetzung anzeigen** und liest auf Türkisch, dass 118,40 € bis zum 15. April zu überweisen sind. Die IBAN steht genau so da wie im Original.

## Sprachen

| Sprache | Paket | Download |
| --- | --- | --- |
| Deutsch, Englisch | in diesem Paket | 51 MB |
| Französisch | [Übersetzen – Französisch](../uebersetzen.fr/) | 52 MB |
| Spanisch | [Übersetzen – Spanisch](../uebersetzen.es/) | 52 MB |
| Italienisch | [Übersetzen – Italienisch](../uebersetzen.it/) | 53 MB |
| Niederländisch | [Übersetzen – Niederländisch](../uebersetzen.nl/) | 52 MB |
| Polnisch | [Übersetzen – Polnisch](../uebersetzen.pl/) | 50 MB |
| Türkisch | [Übersetzen – Türkisch](../uebersetzen.tr/) | 30 MB |

Mozilla bietet die Modelle nur von und nach Englisch an. Zwischen zwei anderen Sprachen, etwa Französisch und Deutsch, übersetzt das Paket deshalb in zwei Schritten **über Englisch**. Das dauert doppelt so lange, und feine Unterschiede wie Du und Sie können dabei verloren gehen.

## Rechte und Netzwerkzugriff

Bei der Installation zeigt Ablago diese Rechte und lässt sie dich bestätigen:

- **Inhalte übersetzen (dms:uebersetzen)** – auf Knopfdruck bekommt das Paket einen einzelnen Text (Feld, Notiz oder Volltext), den die Person lesen darf, und gibt die Übersetzung zurück. Ändern oder speichern kann es nichts.
- **kein Zugriff auf Netzwerk und Internet.** Die Modelle liegen im Paket und in den Zusatzpaketen.
- keine Rechte an Mappen und Dokumenten, keine Ereignisse

Abschalten lässt sich der Knopf für alle unter **Werkbank → Sprache und Region → Inhalte übersetzen** und für jede Person unter **Mein Konto → Sprache**.

## So arbeitet es

1. Ablago gibt dem Paket den Text in Abschnitten von höchstens 4000 Zeichen und die Sprache der Person. Die Oberfläche zeigt die Abschnitte nacheinander.
2. Die **Ausgangssprache** kommt aus der Texterkennung oder aus Ablagos eigener Erkennung, sonst erkennt das Paket sie selbst. Steht ein Absatz deutlich in einer anderen Sprache als der Rest, wird er aus dieser übersetzt. Absätze, die schon in der Sprache der Person stehen, bleiben, wie sie sind.
3. **Scans** brechen Zeilen mitten im Satz um. Das Paket fügt solche Zeilen und getrennte Wörter vorher zusammen, sonst übersetzt das Modell nur Bruchstücke. Anschriften, Listen und Tabellen behalten ihre Zeilen.
4. **Unverändert** bleiben IBAN, E-Mail-Adressen und Adressen im Netz, dazu Zeilen, die nur aus Zahlen, Datum oder Kennungen bestehen.
5. In **Notizen** bleiben Überschriften, Listen, fett, kursiv, Links und Erwähnungen erhalten.

**Grenzen:** Eine maschinelle Übersetzung kann falsch sein. Bei Fristen, Beträgen und allem Rechtlichen zählt das Original. Einzelne Wörter ohne Zusammenhang trifft das Modell schlechter als ganze Sätze: Aus „Frau“ in der Anschrift wird „Woman“.

## Zeit und Speicher

Gemessen mit `tests/messen.mjs` an einem erfundenen Geschäftsbrief. Eine Seite sind hier 2000 Zeichen.

Ein Kern eines Servers mit Intel Xeon 2,1 GHz, Node 22:

| | eine Seite (2000 Zeichen) | voller Abschnitt (4000 Zeichen) | Speicher im Modul |
| --- | ---: | ---: | ---: |
| Deutsch → Englisch | 1,0 s | 1,4 s | 37 MB |
| Englisch → Deutsch | 0,8 s | 1,9 s | 37 MB |
| Französisch → Deutsch (über Englisch) | 1,8 s | 2,9 s | 37 MB |

Im Paket-Läufer kommt hinzu, dass die Modelle für jeden Aufruf bereitgestellt werden: Ein kurzer Text mit 241 Zeichen brauchte dort 3 bis 5 Sekunden, während auf demselben Rechner noch andere Arbeit lief.

Ablago bricht einen Abschnitt nach 60 Sekunden ab.

**Raspberry Pi 5 und NAS sind noch nicht gemessen.** Die Werte kommen hier dazu. So misst du selbst: Öffne ein Dokument mit Volltext, drücke auf **Übersetzung anzeigen** und stoppe die Zeit, bis die Übersetzung erscheint. Lass dabei keine andere Verarbeitung laufen. Ein zweiter Aufruf desselben Textes kommt aus dem Zwischenspeicher von Ablago und zählt nicht. Wer den Quellcode hat, misst mit `node tests/messen.mjs` nach dem Bau genauer.

**Arbeitsspeicher:** Der Paket-Läufer hält die Modelle aller installierten Sprachen ständig im Speicher, für Deutsch und Englisch etwa 75 MB, für jede weitere Sprache noch einmal so viel (Türkisch 45 MB). Beim Übersetzen kommen im Modul etwa 40 MB dazu, im ganzen Läufer für kurze Zeit mehr: In einem Versuch mit Deutsch, Englisch und Französisch stieg sein Speicher von etwa 460 MB auf knapp 1 GB und lag 15 Sekunden später bei 540 MB. Installiere auf kleinen Geräten nur die Sprachen, die ihr braucht.

## Qualität

Das Modul rechnet die Modelle selbst (siehe unten). Im Vergleich mit der ursprünglichen Bergamot-Engine 0.4.9 an 250 Sätzen aus den Texten der Oberfläche von Ablago (Deutsch und Englisch, Bezug ist die vorhandene Übersetzung):

| | chrF Bergamot | chrF dieses Paket |
| --- | ---: | ---: |
| Deutsch → Englisch | 70,4 | 70,3 |
| Englisch → Deutsch | 64,3 | 64,3 |

Je nach Sprachpaar sind die Hälfte bis drei Viertel der Sätze wortgleich, die übrigen unterscheiden sich in einzelnen Wörtern. Bergamot rundet in WebAssembly an einer Stelle gröber.

## Voraussetzungen

- Ablago **0.229.0** oder neuer
- Damit auch Scans einen Volltext haben: das Paket [Texterkennung](../texterkennung/)

## Für Entwickler

| Datei | Zweck |
| --- | --- |
| [`code/uebersetzen.cpp`](code/uebersetzen.cpp) | Schnittstelle: Sprachen, Weg über Englisch, Antworten und Fehler |
| [`code/text.h`](code/text.h) | Absätze, Zeilenumbrüche aus Scans, Sätze, Markdown, geschützte Stellen |
| [`code/satz.h`](code/satz.h) | ein Satz mit einem Modell: Hervorhebungen und Links über die Wortzuordnung übertragen |
| [`code/marian.h`](code/marian.h) | Modell lesen und rechnen: Transformer mit 8-Bit-Gewichten (SIMD), Decoder mit SSRU, Wortauswahl |
| [`code/wortteile.h`](code/wortteile.h) | Text in Wortteile zerlegen wie SentencePiece |
| [`code/sprache.h`](code/sprache.h) | Sprache erkennen, dieselbe Datei wie in der [Texterkennung](../texterkennung/code/sprache.h) |
| [`code/modelle.txt`](code/modelle.txt) | Modelle mit Pfad bei Mozilla und SHA-256, geladen von [`gemeinsam/uebersetzen/modelle.sh`](../../gemeinsam/uebersetzen/modelle.sh) |
| [`tests/modul_test.mjs`](tests/modul_test.mjs), [`tests/text_test.cpp`](tests/text_test.cpp) | Tests mit den echten Modellen und ohne Modell |
| [`tests/messen.mjs`](tests/messen.mjs) | Zeit und Speicher messen |

**Warum ein eigenes Modul?** Die Bergamot-Engine bringt ganz Marian mit: 5 MB WebAssembly, gebaut mit Emscripten, mit C++-Ausnahmen und eigenen Importen, die der Paket-Läufer nicht kennt. Für die zwei Bauarten, die Firefox nutzt („tiny“ und „base-memory“), reichen einige hundert Zeilen. Das Modul ist 0,2 MB groß und braucht nur `dms.datei` und `dms.ergebnis`.

**Weitere Sprache:** Den Ordner eines Zusatzpakets kopieren, `code/modelle.txt` aus Mozillas [Verzeichnis der Modelle](https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/db/models.json) füllen, Manifest und README anpassen und die Sprache in `code/uebersetzen.cpp` (`SPRACHEN`) eintragen.

## Lizenz und Herkunft

Der Code steht unter **Apache-2.0** (siehe `LICENSE`). Die Modelle stammen aus Firefox Translations von Mozilla und stehen unter der **MPL-2.0** ([`code/lizenzen`](code/lizenzen/README.md)). Die CI lädt sie beim Bau aus Mozillas öffentlichem Speicher und prüft jede Datei gegen ihre SHA-256.

# Änderungen

## 1.6.0

- **Ausprobieren** (dms-registry #232): Unter *Ausprobieren* lädst du ein PDF, ein Foto oder eine E-Mail hoch und siehst, ob eine Archivfassung entsteht, wie viele Seiten und Wörter sie hat und was dabei wegfällt. Die fertige PDF/A-Datei kannst du gleich öffnen. Ist die Art in den Einstellungen aus, sagt es das Paket dazu. In deiner Ablage ändert sich nichts.
- Braucht Ablago 0.357.0; ältere Versionen bleiben bei 1.5.1.

## 1.5.1

- Für Entwickler: **Fuzzing des gestalteten Satzes** von HTML-Mails (dms-registry #317). litehtml und gumbo laufen nativ mit libFuzzer, AddressSanitizer und UndefinedBehaviorSanitizer gegen zufällige und kaputte Eingaben, mit denselben Grenzen wie im Modul (`tests/fuzz/`, README „Für Entwickler“).
- Gefunden und behoben: Ein leeres `@import` am Ende eines `<style>` las in litehtml ein Zeichen vor dem Text. Das Modul bringt dafür einen kleinen Patch für litehtml mit (`code/patches/`); neuere litehtml-Versionen haben einen neuen CSS-Leser und sind nicht betroffen.

## 1.5.0

- **Einstellungen auf Englisch** (dms-registry #106, Ablago #1815): Abschnitt „Archivfassung anlegen für …“ und die vier Haken bringen englische Texte mit; in einer englischen Oberfläche stehen sie auf Englisch. Gespeicherte Einstellungen bleiben, wie sie sind. Ältere Ablago-Versionen zeigen weiter die deutschen Texte.

## 1.4.0

- **Gestaltete E-Mails** (dms-registry #144, Stufe 2): HTML-Mails stehen in der Archivfassung so da, wie ein Mailprogramm sie zeigt – Spalten und Tabellen-Layout, Farben, Hintergründe, Rahmen, Schriftgrößen, Stile aus der Mail (`style="…"`, `<style>` im Kopf). Das Layout rechnet [litehtml](https://github.com/litehtml/litehtml) 0.9 (BSD-3-Clause, mit gumbo, Apache-2.0; fester Commit), gezeichnet wird mit einer eigenen Schicht direkt ins PDF: echter Text in Noto Sans, Bilder aus der Mail (`cid:`, `data:`).
- **Nichts aus dem Netz:** Stylesheets (`<link>`, `@import`), Bilder und Schriften mit `http…` werden nie geladen; Bilder aus dem Internet stehen als Kasten „externes Bild nicht geladen“ da, Zählpixel ganz ohne. Skripte, Formularfelder und Knöpfe fallen weg. Links stehen als Text mit der Adresse in Klammern.
- Lange Mails gehen über mehrere Seiten, umbrochen nur zwischen Zeilen; breite Mails werden auf die Seitenbreite verkleinert.
- Sehr große (über 768 KB HTML) oder sehr verschachtelte Mails setzt das Paket wie bisher schlicht; am Dokument steht dann „Gestaltung (HTML) nicht darstellbar, schlicht gesetzt“.
- Bricht der gestaltete Satz einer Mail ab (Zeitgrenze), merkt sich das Paket die Mail im Paketspeicher und setzt sie beim nächsten Versuch schlicht.
- Vorhandene Archivfassungen von E-Mails bleiben, wie sie sind, bis sie neu entstehen.
- Modul 1,5 MB (vorher 0,7 MB). Testmails mit Vergleichsbildern (`tests/vergleich/`).

## 1.3.4

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 1.3.3

- Wege in der Werkbank aktualisiert: *Werkbank → Pakete → Text aus PDF und Texterkennung* bzw. *→ Archivfassung (PDF/A)* (dms-registry #262).

## 1.3.2

- Kurzbeschreibung in Alltagssprache, ohne Fachwörter (dms-registry #80).

## 1.3.1

- Kurzanleitung „So nutzt du es“ im Katalog und nach der Installation in Ablago (dms-registry #198, motom001/dms#1047).

## 1.3.0

- **PDFs in Farbe** (dms-registry #189): Das Paket holt die Seitenbilder mit `farbe=1` (Ablago DMS #716). Farbige Seiten kommen als Farb-JPEG in die Archivfassung, so bleiben Logos, Stempel, Markierungen und farbige Tabellen erhalten. Seiten ohne Farbe (kein Bildpunkt weicht zwischen Rot, Grün und Blau um mehr als 6 ab) bleiben Graustufen-JPEG und werden nicht größer. Am Dokument steht z. B. „Seiten als Bild mit 300 dpi, 1 von 2 Seiten in Farbe“.
- Seiten größer als A3 holt das Paket in Farbe mit weniger dpi, damit das Bild in den Speicher des Läufers passt.
- Vorhandene Archivfassungen bleiben grau, bis sie neu entstehen; ein Update erstellt sie nicht neu.
- Manifest: Herausgeber `app.ablago`. Ablago-Version unverändert (0.221.0; Farbbilder gibt es seit 0.174.0).

## 1.2.0

- **E-Mails als Archivfassung** (dms-registry #143, Stufe 1; Ablago mit der Art `emails`, DMS #946): `.eml` und Outlook `.msg` setzt das Paket **selbst zu Seiten** – ohne Browser, ohne Netz, ohne Wortpositionen. Oben ein **Kopfblock** wie ein Briefkopf (Betreff, Von, An, Cc, Datum in der Zeitzone der Ablage), darunter der Text: Klartext mit eingerückten Zitaten oder einfaches HTML (Absätze, Überschriften, Listen, Fett, Kursiv, einfache Tabellen, Links als Text mit Adresse). **Bilder aus der Mail** (`cid:`) stehen an ihrer Stelle; **Bilder aus dem Internet werden nie geladen** – an ihrer Stelle steht „externes Bild nicht geladen“, Zählpixel bleiben wirkungslos. **Anhänge** stehen am Ende als Liste (Name, Art, Größe), ihr Inhalt nicht; **weitergeleitete Mails** folgen darunter, bis zur dritten Ebene. Verschlüsselte Teile (S/MIME, PGP/MIME) bleiben verschlüsselt. Kopf- und Fußzeile mit „Seite 1 von 3“.
- **Schrift Noto Sans** (SIL OFL 1.1; normal, fett, kursiv, fett-kursiv), eingebettet als **Teilmenge**: sichtbarer, durchsuchbarer, kopierbarer Text. Umlaute, europäische Schriften, Griechisch und Kyrillisch; was die Schrift nicht kann, steht als Rahmen „□“ da, nie als „?“.
- Neue Einstellung **„E-Mails (.eml, .msg)“** (Vorgabe an). Dateitypen `message/rfc822`, `application/vnd.ms-outlook` und `application/octet-stream` mit Endung `.eml`/`.msg`.
- Den Mail-Zerleger teilt das Paket mit „Office und E-Mail“ (`gemeinsam/mail/`).
- Braucht Ablago 0.221.0 oder neuer (Art `emails`, Zeitzone der Ablage im Ereignis).

## 1.1.0

- **Ankreuzen statt verneinen** (dms-registry #106, DMS #660): Statt des Hakens „Nur Scans und Bilder“ gibt es unter „Archivfassung anlegen für …“ drei Haken – **PDFs mit Text**, **Gescannte PDFs**, **Fotos und Bilder** (mit den Dateiendungen, getrennt nach „immer“ und „mit Paket Bildformate“) – Vorgabe alle an. Braucht Ablago 0.176.0 (`code.archivfassung.auswahl`).
- Englische Texte kommen mit den Sprachpaketen (Etappe 07d).

## 1.0.1

- Texte: Das Programm heißt jetzt **Ablago** (dms-registry #111). Inhalt, Rechte und Verhalten sind unverändert.

## 1.0.0

- Erste Fassung (dms-registry #29, DMS #631): legt zu jedem Dokument mit fertigem Volltext eine **Archivfassung** ab – ein durchsuchbares **PDF/A-2b** mit unsichtbarer Textebene genau auf den Wörtern – über die neue Schnittstelle „Archivfassung ablegen“ (`dms:archivfassung`) des DMS 0.149.0. Das Original bleibt das Dokument.
- JPEG unverändert übernommen (ohne EXIF-Metadaten, aufgerichtet nach EXIF), PNG verlustfrei, PDF-Seiten als Bild mit 300 dpi in Graustufen (ab 51 Seiten 200, ab 201 Seiten 150 dpi), TIFF, WebP, GIF und BMP über die Lesefassung des Pakets Bildformate.
- Eine Einstellung: „Nur Scans und Bilder“ (Standard aus).
- Ohne Wortpositionen (ältere Texterkennung) keine Archivfassung, sondern der Grund am Dokument.
- Eigener PDF/A-Schreiber; Bibliotheken aus den Quellen: zlib 1.3.1, libjpeg-turbo 3.1.2, stb_image 2.30; Schrift GlyphLessFont (Tesseract, Apache-2.0), sRGB-Profil (CC0-1.0). Geprüft mit veraPDF (PDF/A-2b) in der CI.

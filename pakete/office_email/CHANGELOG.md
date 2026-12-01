# Änderungen

## 1.1.5

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 1.1.4

- Kurzbeschreibung in Alltagssprache, ohne Fachwörter (dms-registry #80).

## 1.1.3

- Kurzanleitung „So nutzt du es“ im Katalog und nach der Installation in Ablago (dms-registry #198, motom001/dms#1047).
- Manifest: Herausgeber `app.ablago`.

## 1.1.2

- Der Mail-Zerleger (`mail.h`, `cfb.h`, `zeichen.h`) liegt jetzt als **gemeinsamer Quellcode** unter `gemeinsam/mail/` im Repository; das Paket PDF/A setzt damit die Archivfassung von E-Mails (dms-registry #143). Beide Pakete lesen Mails damit gleich. Der Volltext bleibt, wie er war.

## 1.1.1

- Texte: Das Programm heißt jetzt **Ablago** (dms-registry #111). Inhalt, Rechte und Verhalten sind unverändert.

## 1.1.0

- **Eigenes Recht statt Schreibrecht** (DMS #614): Das Paket nutzt das Recht „Volltext liefern“ (`dms:volltext`) mit „Dokumente lesen“ – es darf nur noch den Volltext seiner Dateitypen schreiben, keine Dokumente hochladen oder ersetzen. Braucht DMS 0.145.0.
- **Alle passenden Dateien:** Das DMS meldet sie jetzt mit dem Ereignis „Datei braucht Volltext“ (`datei.volltext`) – beim Hochladen, bei **neuen Versionen**, beim Installieren für **vorhandene Dateien** ohne Text und bei **Volltext neu erzeugen**. Bis das Paket schreibt, steht am Dokument „wartet auf Volltext“; kann es eine Datei nicht lesen, steht der Grund am Dokument.
- **Länger:** bis 5 Millionen Zeichen je Datei (bisher etwa 1,8 Millionen).

## 1.0.0

- Erste Fassung (dms-registry #30, Stufe 1): **Volltext** für Word, Excel und PowerPoint (`.docx`, `.xlsx`, `.pptx`, auch mit Makros und Vorlagen), OpenDocument (`.odt`, `.ods`, `.odp`), RTF, Textdateien und E-Mails (`.eml`, Outlook `.msg`, mit dem Text lesbarer Anhänge) – über das Ereignis „Dokument hochgeladen“ und `PUT /dokumente/{id}/volltext`.
- Makros und eingebettete Objekte werden nie gelesen oder ausgeführt; XML ohne DTD und Entitäten, Grenzen gegen ZIP-Bomben, kein Netz.
- Einzige fremde Bibliothek: zlib 1.3.1. Keine Einstellungen.
- Noch nicht: Vorschaubild und PDF-Ansicht (#72), Dateien von vor der Installation, neue Versionen (brauchen eine Änderung im DMS).

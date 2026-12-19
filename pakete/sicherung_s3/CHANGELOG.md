# Änderungen

## 1.1.0

- **Sicherungen zurückholen** (dms-registry #370, motom001/dms#976): Mit dem neuen Recht `dms:sicherung-holen` zeigt Werkbank → Sicherung auch Sicherungen, die es nur noch im Bucket gibt, und holt sie auf Wunsch zurück – wie beim WebDAV-Paket. Das Paket listet dafür auf Anfrage von Ablago die `*.dms-sicherung` unter dem eigenen Ordner im Bucket (ListObjectsV2, mit der `.json` daneben, höchstens 150) und liefert die angeforderte Datei unverändert in Stücken bis 8 MB (GetObject mit Range). Ablago prüft Größe und SHA-256 selbst. Auflisten braucht `s3:ListBucket` (README); ohne dieses Recht sagt das Paket das verständlich, und *Verbindung testen* weist darauf hin.
- README: Hinweise für **Bunny Storage** (dms-registry #369) – S3 beim Anlegen der Zone einschalten, Endpunkt je Region, Bucket und Access Key = Name der Zone, Secret Key = „Password“ (nicht das Read-only password), keine Prüfsummen und kein Object Lock.
- Braucht Ablago ab 0.290.0.

## 1.0.0

- Erste Fassung (DMS #585, dms-registry #71, Stufe 2): bringt jede Sicherung von Ablago nach dem Ereignis *Sicherung fertig* in einen Bucket eines S3-kompatiblen Speichers – bis zur Teilgröße am Stück (PutObject), größer in Teilen (Multipart Upload, Teile 5–8 MB), jeder Teil mit seiner SHA-256 (`x-amz-checksum-sha256`), die das Ziel nachrechnet.
- Prüft mit der Prüfsumme des Ziels (GetObjectAttributes, bei Teilen die Prüfsumme über die Prüfsummen der Teile), ohne den Inhalt zurückzulesen; Speicher ohne Prüfsumme prüft es durch Zurücklesen wie das WebDAV-Paket, sonst meldet es ehrlich „hochgeladen“.
- Unterschrift AWS Signature Version 4 im Modul selbst (SHA-256 und HMAC in C), Adressstil Pfad oder Virtual Host, Region einstellbar; kein Anbieter voreingestellt.
- Liest die verschlüsselte Sicherung in Stücken zu höchstens 8 MB, verteilt lange Arbeit auf mehrere Aufrufe und macht nach einem Abbruch an der letzten Stelle mit demselben Upload weiter.
- Legt die schlanken Metadaten (`<name>.json`) neben die Sicherung.
- Löschschutz: listet am Ziel nichts auf und löscht nichts; braucht nur `s3:PutObject`, `s3:ListMultipartUploadParts`, `s3:GetObjectAttributes` und `s3:GetObject`. Das README erklärt Object Lock, Versionen und die Lebensdauer-Regel statt eines Löschrechts.
- Meldet Ablago je Sicherung „läuft“, „geprüft“, „hochgeladen“ oder „fehlgeschlagen“ mit verständlichem Grund (z. B. „Zugriff verweigert“, „Den Bucket … gibt es am Ziel nicht“, „Der Secret Key ist falsch“, „Der Speicher am Ziel ist voll“, „Die Prüfsumme am Ziel weicht ab“).
- *Verbindung testen* mit den gespeicherten Einstellungen, ohne etwas abzulegen.
- Braucht Ablago ab 0.158.1.

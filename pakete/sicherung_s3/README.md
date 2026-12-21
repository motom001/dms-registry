# Sicherungsziel S3-kompatibel

Bringt jede Sicherung von Ablago **außer Haus** in einen **Bucket eines S3-kompatiblen Speichers** – bei einem Anbieter, auf einem NAS oder einem eigenen Server (z. B. Garage, Ceph, versitygw, Bunny Storage) – und **prüft** dort mit der **Prüfsumme des Ziels**, dass sie heil angekommen ist. Geht die lokale Sicherung verloren, **holt** Ablago sie mit dem Paket wieder **zurück**. Gedacht für alle, deren Ablago ohne Sicherungs-App des NAS läuft und die einen S3-Speicher statt WebDAV nutzen (für Nextcloud und WebDAV gibt es [Sicherungsziel WebDAV](../sicherung_webdav/)).

Es läuft im **Paket-Läufer** von Ablago: abgeschottet, mit Grenzen für Speicher und Zeit, ins Netz nur zum Endpunkt, den du einträgst und bestätigst. Ein Anbieter ist nicht voreingestellt.

## So arbeitet es

1. Ablago sichert wie immer **zuerst lokal** in den Sicherungsordner. Danach meldet es dem Paket die fertige Sicherung (Ereignis *Sicherung fertig*).
2. Das Paket liest die **verschlüsselte** Sicherung in Stücken und lädt sie hoch – bis zur Teilgröße (8 MB) am Stück, größere **in Teilen** (*S3 Multipart Upload*, Teile von 5 bis 8 MB), ohne sie ganz in den Speicher zu laden. Jeder Teil geht mit seiner **SHA-256-Prüfsumme** (`x-amz-checksum-sha256`) hinaus; das Ziel rechnet nach und lehnt beschädigte Teile ab. Bricht das Netz ab, versucht es Ablago nach 1, 5, 30 Minuten, 2 und 6 Stunden erneut; das Paket macht an der letzten Stelle weiter, mit demselben Upload. Die lokale Sicherung bleibt davon unberührt.
3. Neben die Sicherung legt es die **schlanken Metadaten** (`<name>.json`: Größe, Prüfsumme, Zeitpunkt, Fingerabdruck des Schlüssels – keine Namen, keine Versionen). Mit beiden Dateien lässt sich die Kopie wiederherstellen, auch wenn das Gerät weg ist.
4. Es **prüft** ohne den Inhalt zurückzulesen: Das Ziel nennt Größe und Prüfsumme der abgelegten Datei (*GetObjectAttributes*), das Paket vergleicht sie mit seiner eigenen – am Stück die SHA-256 der Sicherung, in Teilen die SHA-256 über die Prüfsummen der Teile („COMPOSITE“, so rechnet S3 sie). Nennt ein Speicher keine Prüfsumme, liest das Paket zurück wie das WebDAV-Paket (bis 2 GB vollständig, größere mit 8 Stichproben und einmal im Monat vollständig).
5. **Werkbank → Sicherung** zeigt je Sicherung „lokal ✓ · extern ✓ geprüft“ – oder „fehlgeschlagen“ mit Grund, z. B. „Zugriff verweigert“, „Den Bucket … gibt es am Ziel nicht“, „Der Secret Key ist falsch“, „Der Speicher am Ziel ist voll“, „Die Prüfsumme am Ziel weicht ab“. Kommt seit mehr als 2 Tagen keine neuere Sicherung am Ziel an oder schlägt eine Kopie endgültig fehl, bekommen die Administratoren eine E-Mail.

6. **Zurückholen:** Gibt es eine Sicherung lokal nicht mehr (Aufbewahrung, Plattenschaden, neu aufgesetzt), zeigt Werkbank → Sicherung sie als „nur außer Haus“ mit **Zurückholen**. Ablago fragt das Paket dafür nach der Liste am Ziel (*ListObjectsV2* unter dem eigenen Ordner im Bucket, mit der `.json` daneben, höchstens 150) und lässt sich die gewählte Sicherung **unverändert in Stücken bis 8 MB** liefern (*GetObject* mit `Range`). Ablago prüft Größe und SHA-256 selbst, bevor es sie als lokale Sicherung ablegt – auch bei Speichern, die keine Prüfsumme nennen. Danach geht Wiederherstellen wie bei jeder lokalen Sicherung. Dateien außerhalb des eigenen Ordners nimmt das Paket nie.

**Ehrlich:** „geprüft“ meldet das Paket nur, wenn die Prüfsumme des Ziels stimmt oder die Datei zurückgelesen ist. Kann der Schlüssel weder das eine noch das andere, steht dort „hochgeladen“.

Die **Unterschrift** jeder Anfrage (AWS Signature Version 4) rechnet das Paket selbst – SHA-256 und HMAC in C, ohne fremde Bibliothek. Die Uhr des Servers muss dafür ungefähr stimmen (bis 15 Minuten Abweichung).

## Rechte und Netzwerkzugriff

Bei der Installation zeigt Ablago diese Rechte und lässt sie dich bestätigen:

- **Sicherungen am Ziel auflisten und eine davon unverändert an Ablago zurückgeben (dms:sicherung-holen)** – nur auf Anfrage von Ablago, nur Dateien `*.dms-sicherung` direkt im eigenen Ordner im Bucket, nur die angeforderte und nur so viele Bytes, wie sie groß ist. Am Ziel braucht das nur Leserechte.
- **Die verschlüsselte Sicherung lesen, um sie außer Haus zu kopieren – kann sie nicht öffnen (kein Schlüssel, keine Inhalte) (dms:sicherung-lesen)** – das Paket liest genau die Sicherung aus seinem Ereignis, so wie sie verschlüsselt im Sicherungsordner liegt, und meldet in seiner Antwort, ob sie angekommen ist. Sein API-Schlüssel darf in Ablago **nur lesen** – schreiben muss es dort nichts. Den Schlüssel der Werkbank, Mappen, Dokumente und andere Dateien des Sicherungsordners bekommt es nie.
- **Zugriff auf Netzwerk/Internet nur zu: der Adresse aus der Einstellung „Endpunkt“ (trägst du ein und bestätigst sie)** – dorthin geht die verschlüsselte Sicherung, sonst nirgends hin. Weiterleitungen auf andere Server folgt es nicht.
- Es reagiert auf **Eine Sicherung ist fertig (verschlüsselt) und kann außer Haus kopiert werden** (`sicherung.fertig`).

Den Secret Key speichert Ablago verschlüsselt wie jedes Passwortfeld und zeigt ihn nach dem Speichern nicht mehr an. Er verlässt das Paket nie: In den Anfragen steht nur die damit gerechnete Unterschrift; im Protokoll und in den Meldungen an die Werkbank steht er nicht.

## Einrichten

Beispiel mit der erfundenen Adresse `https://s3.example.org` und dem Bucket `ablago-sicherung`:

1. Beim Speicher einen **Bucket** anlegen, am besten **mit Object Lock** (schaltet Versionen ein) und einer Aufbewahrung als Vorgabe, z. B. 30 Tage im Modus *Compliance* – siehe [Schutz gegen Erpressersoftware](#schutz-gegen-erpressersoftware). Dazu eine **Lebensdauer-Regel** (siehe unten).
2. Einen **eigenen Schlüssel** (Access Key und Secret Key) nur für die Sicherungen anlegen und ihm nur die Rechte aus der [minimalen Policy](#minimale-rechte) geben.
3. In Ablago **Werkbank → Pakete → Sicherungsziel S3-kompatibel → Einstellungen**: *Endpunkt* `https://s3.example.org`, *Bucket* `ablago-sicherung`, *Adressstil* **Pfad**, *Region* wie beim Anbieter (leer = `us-east-1`), *Access Key* und *Secret Key*, *Ordner im Bucket* `Ablago-Sicherung`. Speichern und den Endpunkt bestätigen.
4. **Verbindung testen** – das Paket beginnt einen Probe-Upload, fragt seine Teile ab und gibt ihn wieder auf; abgelegt wird nichts. Es sagt auch, ob der Schlüssel auflisten darf (nötig fürs Zurückholen). Dann unter *Werkbank → Sicherung* **Jetzt sichern** und zusehen, wie die Kopie in der Spalte *Wo* ankommt.

**Adressstil:** *Pfad* (`https://s3.example.org/ablago-sicherung/…`) können fast alle Speicher. Verlangt dein Anbieter *Virtual Host*, trag den Endpunkt mit dem Bucket vorn ein (`https://ablago-sicherung.s3.example.org`) – nur zu genau dieser Adresse darf das Paket ins Netz.

## Anbieter

Ausprobiert mit [versitygw](https://github.com/versity/versitygw) (in der CI, alles einschließlich Zurückholen) und **Bunny Storage** (S3, Region Frankfurt: Verbindung testen, Hochladen, Prüfen durch Zurücklesen).

**Bunny Storage**

- S3 muss beim **Anlegen der Storage Zone** eingeschaltet werden – nachträglich geht es nicht.
- *Endpunkt* je Region, z. B. `https://de-s3.storage.bunnycdn.com` (Frankfurt); *Adressstil* **Pfad**.
- *Bucket* und *Access Key* = der **Name der Storage Zone**; *Secret Key* = das **„Password“** der Zone (unter *FTP & API Access*), **nicht** das „Read-only password“ – das Paket muss schreiben.
- Bunny kennt weder Object Lock noch Versionen und nennt keine Prüfsumme. Das Paket liest deshalb jede Sicherung zur Prüfung zurück (siehe *Vollständig zurücklesen bis*), und Ablago prüft beim Zurückholen die SHA-256 selbst. Eigene Schlüssel mit weniger Rechten gibt es bei Bunny nicht: Wer das Password kennt, kann in der Zone auch löschen. Halte deshalb eine zweite Kopie woanders, wenn dir der Schutz gegen Erpressersoftware wichtig ist.

## Minimale Rechte

Der Schlüssel braucht nur diese Rechte, und nur für den Ordner des Pakets im Bucket:

| Recht | wofür |
| --- | --- |
| `s3:PutObject` | Sicherung und `.json` ablegen; deckt auch den Upload in Teilen ab (beginnen, Teile, zusammensetzen) |
| `s3:ListMultipartUploadParts` | die Teile **des eigenen, laufenden Uploads** abfragen – S3 nennt ihre Kennung (ETag) nur so; das listet keine Sicherungen auf |
| `s3:GetObjectAttributes` und `s3:GetObject` | Größe und Prüfsumme des Ziels abfragen (S3 verlangt dafür beide); `GetObject` liest nur, wo das Ziel keine Prüfsumme nennt |
| `s3:ListBucket` (fürs Zurückholen) | die Sicherungen im eigenen Ordner auflisten, damit Ablago sie nach einem Verlust findet – liest nur Namen und Größen; ohne dieses Recht geht das Sichern weiter, Ablago holt dann nur Sicherungen zurück, die es sich selbst gemerkt hat |
| `s3:AbortMultipartUpload` (freiwillig) | einen abgebrochenen Upload aufgeben, wenn das Paket neu beginnt; ohne dieses Recht räumt die Lebensdauer-Regel auf |

**Nicht** dabei – und so soll es bleiben: `s3:DeleteObject`, `s3:DeleteObjectVersion`, `s3:PutLifecycleConfiguration`, `s3:PutBucketPolicy`, `s3:PutObjectRetention`, `s3:BypassGovernanceRetention`. Das Paket **löscht am Ziel nichts**; eine Einstellung zum Löschen gibt es nicht.

Als Policy (für einen Benutzer bzw. als Bucket-Policy mit `Principal`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AblagoSicherungNurHochladenUndPruefen",
      "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:ListMultipartUploadParts", "s3:GetObjectAttributes", "s3:GetObject"],
      "Resource": "arn:aws:s3:::ablago-sicherung/Ablago-Sicherung/*"
    },
    {
      "Sid": "AblagoSicherungAuflistenZumZurueckholen",
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::ablago-sicherung",
      "Condition": { "StringLike": { "s3:prefix": ["Ablago-Sicherung/*"] } }
    }
  ]
}
```

Manche Speicher verlangen bei Buckets mit Versionen (Object Lock schaltet sie immer ein) fürs Prüfen zusätzlich `s3:GetObjectVersion` und `s3:GetObjectVersionAttributes`. Meldet *Verbindung testen* alles in Ordnung, die Sicherung aber „Zugriff verweigert“ beim Prüfen, nimm diese beiden dazu – löschen kann der Schlüssel damit weiterhin nicht.

## Schutz gegen Erpressersoftware

Übernimmt jemand dein Ablago, kennt er die gespeicherten Zugangsdaten. Mit den Rechten oben kann er am Ziel nichts löschen und die Regeln des Buckets nicht ändern; auflisten kann er nur den Ordner der Sicherungen. Er kann aber eine Sicherung unter demselben Namen **überschreiben** – deshalb gehören Versionen und Object Lock dazu:

- **Object Lock** (empfohlen): Jede abgelegte Fassung ist für die eingestellte Zeit gesperrt – im Modus *Compliance* kann sie bis dahin niemand löschen oder überschreiben, auch du nicht. Wähle die Aufbewahrung so lang, wie du Sicherungen außer Haus behalten willst (z. B. 30 Tage). Das Paket schickt bei jedem Ablegen eine Prüfsumme mit, wie es S3 für gesperrte Buckets verlangt.
- **Versionen** ohne Object Lock: Überschreiben legt eine neue Fassung an, die alte bleibt. Löschen kann sie nur, wer `s3:DeleteObjectVersion` hat – der Schlüssel des Pakets hat es nicht.
- **Aufräumen macht das Ziel selbst – mit einer Lebensdauer-Regel** (*Lifecycle Rule*) statt eines Löschrechts für Ablago, z. B. für das Präfix `Ablago-Sicherung/`:
    - aktuelle Fassungen nach 30 Tagen ablaufen lassen (*Expiration*),
    - ältere Fassungen nach 1 Tag entfernen (*NoncurrentVersionExpiration*) – gesperrte erst, wenn ihre Sperre abgelaufen ist,
    - unvollständige Uploads nach 7 Tagen aufgeben (*AbortIncompleteMultipartUpload*).

    So bleiben die Sicherungen der letzten 30 Tage am Ziel. Rechne den Platz durch: Jede Sicherung ist eine vollständige Kopie.
- Der **Schlüssel** der Werkbank gehört nie auf das Ziel – ohne ihn ist die Kopie wertlos, mit ihm wäre sie für jeden lesbar.

## Einstellungen

| Einstellung | Standard | Bedeutung |
| --- | --- | --- |
| Endpunkt | – | Adresse des Speichers; bei *Virtual Host* mit dem Bucket vorn |
| Bucket | – | Name des Buckets (das Paket legt ihn nicht an) |
| Adressstil | Pfad | *Pfad* oder *Virtual Host* |
| Region | leer = `us-east-1` | Region des Buckets, wie der Anbieter sie nennt |
| Access Key, Secret Key | – | eigener Schlüssel mit den Rechten oben |
| Ordner im Bucket | Ablago-Sicherung | Präfix der Sicherungen (leer = oberste Ebene) |
| Teilgröße (MB) | 8 | 5–8; jeder Teil muss in etwa 2 Minuten hochgeladen sein |
| Vollständig zurücklesen bis (MB) | 2048 | nur für Speicher ohne Prüfsumme: darüber Stichproben, einmal im Monat vollständig |

## Grenzen

- S3 nimmt höchstens 10 000 Teile: mit 8 MB Teilgröße gehen Sicherungen bis etwa 78 GB, mit 5 MB bis etwa 48 GB.
- Ein Aufruf darf 2 Minuten dauern; jeder Teil muss in dieser Zeit oben sein. Das ganze Hochladen einer Sicherung verteilt sich auf höchstens 500 Fortsetzungen (gut 8 Stunden) – danach gilt es als fehlgeschlagen.
- Speicher, die Prüfsummen nicht kennen, prüft das Paket durch Zurücklesen – das kostet Zeit und Datenvolumen in voller Größe der Sicherung.
- Auflisten zeigt höchstens die 150 neuesten Sicherungen im Ordner, Zurückholen braucht Ablago ab 0.290.0.

## Tests

`tests/modul_test.mjs` prüft das gebaute Modul gegen eine Nachbildung von Ablago und eines S3-Servers, der jede Unterschrift unabhängig nachrechnet. `tests/server_test.mjs` läuft in der CI gegen einen echten S3-kompatiblen Testserver ([versitygw](https://github.com/versity/versitygw), Apache-2.0, im Container nur auf `127.0.0.1`): Hochladen am Stück und in Teilen, Abbruch und Wiederholung, Prüfung, falsche Prüfsumme (unterwegs beschädigt und am Ziel abweichend), Auflisten und Zurückholen und ein Schlüssel mit genau der Policy oben, der nachweislich nicht löschen und die Policy nicht ändern kann – ohne `s3:ListBucket` auch nicht auflisten. Lokal: `pakete/sicherung_s3/tests/pruefen.sh` (der Testserver braucht docker).

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit dem Paketnamen im Titel.

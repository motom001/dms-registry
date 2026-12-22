# Kalender (CalDAV)

Schreibt **Fristen, Erinnerungen und Aufgaben** aus Ablago in den **eigenen Kalender** jeder Person – Nextcloud, iCloud, mailbox.org, Posteo, Radicale, Baïkal und andere Kalender mit CalDAV. Ablago baut dafür nur Verbindungen **nach außen** auf; niemand muss Ablago aus dem Internet erreichen, und es gibt keinen Abo-Link, der als Schlüssel taugt.

Es läuft im **Paket-Läufer** von Ablago: abgeschottet, mit Grenzen für Speicher und Zeit, und immer nur **für eine Person** – mit ihren Zugangsdaten, ins Netz nur zu ihrer Kalender-Adresse, mit ihren Rechten in Ablago.

## So arbeitet es

1. Jede Person verbindet ihren Kalender selbst unter **Mein Konto → Schnittstellen → Kalender**: Adresse, Benutzername, App-Kennwort. Die Verwaltung legt in der Werkbank nur fest, **wer** das Paket nutzen darf (Vorgabe: alle), und sieht, wer verbunden ist – nie Adressen oder Kennwörter.
2. **Welcher Kalender:** Ist die Adresse ein Kalender, schreibt das Paket dorthin. Ist es die Adresse des Servers, sucht es die Kalender der Person (Discovery) und nimmt den Kalender **„Ablago“** – fehlt er, legt es ihn an, wo der Anbieter das erlaubt. Empfohlen ist ein eigener Kalender nur für Ablago.
3. **Was hineinkommt:** alle Fristen, Erinnerungen und Aufgaben, die die Person in Ablago sehen darf, von 30 Tagen zurück bis ein Jahr voraus – als **ganztägige Termine**. Ohne Titel steht dort nur „Frist“, „Erinnerung“ oder „Aufgabe“ mit einem Link zur Mappe (wenn die Verwaltung die *Adresse von Ablago* gepflegt hat). Titel und Mappennamen nur, wenn die Person das einschaltet.
4. **Wann:** ein paar Minuten nach einer Änderung in Ablago (Ablago bündelt: frühestens 2 Minuten nach der letzten Änderung, höchstens alle 10 Minuten je Person), dazu jede Nacht über die mitgelieferte Automatisierung *Kalender nachts abgleichen*.
5. **Nur eigene Einträge:** Dateiname und UID jedes Eintrags beginnen mit `ablago-`. Andere Einträge im selben Kalender liest das Paket nicht und löscht es nie.
6. **Trennen:** Trennt die Person die Verbindung, wird sie deaktiviert oder gelöscht, darf sie das Paket nicht mehr nutzen oder wird das Paket entfernt, löscht das Paket seine Einträge wieder (Auftrag *Kalender aufräumen*). Danach sind die Zugangsdaten in Ablago weg. Den Kalender „Ablago“ selbst lässt es stehen.

### Ohne Gedächtnis

Das Paket merkt sich nichts je Eintrag. Jeder Abgleich vergleicht das **Soll** (Termine aus Ablago) mit dem **Ist** (Namen der `ablago-`-Einträge im Kalender):

- `UID` = `ablago-` + Hash aus Person, Art, Mappe, Feld bzw. Erinnerung und Datum – fest, solange sich der Termin nicht verschiebt.
- Dateiname = UID + Kurz-Hash des Inhalts + `.ics` – ändert sich der Inhalt (etwa der Titel), ändert sich der Name.
- Fehlt ein Name im Kalender: erst die alte Datei derselben UID löschen (manche Anbieter lehnen eine UID doppelt ab), dann `PUT` mit `If-None-Match: *`. Steht ein `ablago-`-Name da, der nicht mehr im Soll ist: `DELETE`.

So lässt sich jeder Abgleich beliebig oft wiederholen, ohne dass etwas doppelt entsteht. Lange Abgleiche verteilt das Paket auf mehrere Aufrufe.

## Rechte und Netzwerkzugriff

Bei der Installation zeigt Ablago diese Rechte und lässt sie dich bestätigen:

- **Mappen lesen (alle Mappentypen)** – als **Obergrenze**. Mit seinem Dienstkonto liest das Paket nichts. Es fragt nur in einem Aufruf **für eine Person** und dann mit der Schnittmenge aus ihren Rechten und diesen Mappentypen – und auch dann nur `GET /termine` (Art, Datum, Ids; Titel nur mit ihrer Zustimmung). Alles andere lehnt Ablago ab.
- **Zugriff auf Netzwerk/Internet nur zur Kalender-Adresse, die jede Person selbst einträgt** – nur `https://`, zum Host mit Port und zu Hosts derselben Domain (`caldav.icloud.com` → `p42-caldav.icloud.com`). Ins Heimnetz (etwa Radicale auf dem NAS) nur zu Hosts, die du beim Paket freigibst. Weiterleitungen folgt es nicht.
- Es reagiert auf **Kalender abgleichen** und **Kalender aufräumen** (Aufträge je Person) und auf **Paket nach Zeitplan ausführen** (die nächtliche Automatisierung; Ablago macht daraus je Person einen Abgleich).

Benutzername und App-Kennwort speichert Ablago je Person verschlüsselt; nur die Person sieht und ändert sie. Sie stehen weder im Protokoll noch in Meldungen.

## Einrichten

**Nextcloud** (Beispiel mit der erfundenen Adresse `https://cloud.example.org`):

1. In der Nextcloud unter *Einstellungen → Sicherheit* ein **App-Passwort** erzeugen.
2. In der App *Kalender* einen Kalender **„Ablago“** anlegen und unter ⋯ → *Link kopieren* (interner Link) die Adresse holen – oder nur `https://cloud.example.org` eintragen, dann legt das Paket ihn an.
3. In Ablago **Mein Konto → Schnittstellen → Kalender**: Adresse, Benutzername, App-Passwort. Speichern, **Verbindung prüfen**.

**iCloud:** Unter *account.apple.com → Anmelden und Sicherheit → App-spezifische Passwörter* eines anlegen. Adresse `https://caldav.icloud.com`, Benutzername ist die E-Mail-Adresse der Apple-ID. Am besten in der Kalender-App vorher einen Kalender „Ablago“ anlegen.

**mailbox.org:** Adresse `https://dav.mailbox.org`, Benutzername die E-Mail-Adresse, ein App-Passwort aus den Einstellungen.

**Posteo:** Adresse `https://posteo.de:8443`, Benutzername die E-Mail-Adresse.

**Radicale, Baïkal im Heimnetz:** die Adresse des Kalenders (`https://…`). Die Verwaltung gibt den Host beim Paket für das Heimnetz frei.

## Stand und Fehler

Nach jedem Abgleich steht unter *Mein Konto → Schnittstellen → Kalender*, wie es lief, etwa „Abgeglichen: 14 Einträge (2 neu, 1 entfernt).“

| Was passiert | Was das Paket meldet | Wie es weitergeht |
| --- | --- | --- |
| Anmeldung abgelehnt (401), kein Zugriff (403), Kalender nicht gefunden (404), Speicher voll (507), Anbieter erlaubt keinen neuen Kalender | den Grund in Worten | Abgleiche **ruhen**, bis die Person ihre Angaben speichert; sie erfährt es einmal |
| Server nicht erreichbar, 5xx, Zeitüberschreitung | „nicht erreichbar“ bzw. HTTP-Status | Ablago versucht es nach 1, 5, 30 Minuten, 2 und 6 Stunden erneut |
| Aufräumen klappt nach allen Versuchen nicht | – | Zugangsdaten sind trotzdem weg; die Person bekommt einen Hinweis, die Einträge selbst zu löschen |

## Datenschutz

- Was in den Kalender geht: das **Datum**, die **Art** (Frist, Erinnerung, Aufgabe) und ein **Link** zur Mappe (Host und Mappen-Id von Ablago, kein Inhalt; geöffnet wird er nur mit Anmeldung). Titel und Mappennamen nur, wenn die Person es selbst einschaltet.
- Der Kalender-Anbieter (z. B. Apple oder ein Hoster mit Nextcloud) speichert diese Einträge nach seinen eigenen Regeln.
- Es gibt keinen Unterschied zwischen Mappentypen: Was die Person in Ablago sehen darf, darf sie in ihren Kalender holen.

## Grenzen

- Aufgaben erscheinen als Termin (`VEVENT`), nicht als Erinnerung (`VTODO`) – iCloud zeigt Erinnerungen über CalDAV nicht mehr, und viele Kalender-Apps zeigen `VTODO` gar nicht. Überfällige Aufgaben stehen an ihrem Datum.
- Wiederkehrende Fristen kommen als einzelne Termine im Zeitraum, nicht als Serie.
- Keine Erinnerungs-Alarme: Es gelten die Vorgaben des Kalenders.

## Entwickeln und testen

```sh
pakete/kalender_caldav/tests/pruefen.sh   # baut das Modul und testet mit einer Nachbildung von Ablago und CalDAV
```

Prüfstand für Anbieter: Radicale und Nextcloud automatisch; iCloud, mailbox.org, Posteo und Baïkal von Hand vor einem Release.

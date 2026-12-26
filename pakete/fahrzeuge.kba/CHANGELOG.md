# Änderungen

## 1.2.4

- **Wohin die Daten gehen** (dms-registry #432): Das Paket nennt jetzt auch das Impressum des KBA, welche Angaben hingehen und dass das KBA den Standort seiner Server nicht nennt. Das README sagt, warum kein Vertrag zur Auftragsverarbeitung nötig ist. An den Abrufen ändert sich nichts.

## 1.2.3

- **Gemacht für Deutschland** (dms-registry #423): Das Paket nennt jetzt sein Land. Ablago empfiehlt es in anderen Ländern nicht mehr und weist vor dem Installieren darauf hin. Am Inhalt ändert sich nichts.

## 1.2.2

- **Anbieter und Kosten genannt** (dms-registry #420): Vor der Installation steht jetzt, dass der Dienst vom Kraftfahrt-Bundesamt kommt und kostenlos ist, mit Link zur Datenschutzerklärung. An den Abrufen ändert sich nichts.

## 1.2.1

- **Kraftstoff bei älteren CoC-Datensätzen** (dms-registry #378): Diesel B5 bis B50 und Erdgas mit Diesel erscheinen als „Diesel“ statt „Sonstige“, He-15 als „Benzin“ – wie in der amtlichen Übersetzung von IVI 1.x nach 2.0.
- **Anhängelast:** Ist im Datensatz keine Bremsart angegeben, trägt das Paket die Last nicht mehr als „gebremst“ ein.
- **Neue Unterlagen bei EUCARIS geprüft** (ICM Checking Module 3.2, Overview transition 2.6): Alle Felder, die das Paket liest, heißen dort noch gleich. `quellen.yaml` nennt jetzt auch diese beiden Dateien.

## 1.2.0

- **Prüfstelle als Verweis** (dms-registry #366): Beim Abruf aus neuer Post schickt das Paket die Prüfstelle laut KBA als Verweis statt als Notiz. Ablago sucht die Organisation über den Namen (nach 0.354.0 auch, wenn ihr Name nur ein Teil davon ist) und schlägt sonst „neu anlegen“ vor; bei „Alles erledigen, ich prüfe danach“ legt es sie an. Prüfplakette und Kosten kamen schon mit; ein nie angefasster Haken „Prüfplakette zugeteilt“ wird ab dem nächsten Ablago-Release gefüllt (motom001/dms#2190).
- **Von selbst abrufen** (motom001/dms#2185): Die Kurzanleitung sagt, wann Ablago ohne Klick abruft.

## 1.1.1

- **Quelle des eCoC-Formats** (dms-registry #280): `quellen.yaml` nennt die Dateien der IVI-2.0-Dokumentation bei EUCARIS. Ändert sich dort die XSD oder das Messagebook, meldet die Registry das von selbst. Im Paket ändert sich sonst nichts.

## 1.1.0

- **Abruf schon beim Zuordnen** (#320): Steht der QR-Code des Digitalen Untersuchungsberichts auf neuer Post, zeigt Ablago im Hinweis „… Felder als Vorschlag eingetragen“ den Knopf **Beim KBA abrufen**. Die Werte vom KBA kommen als Vorschläge, das Fahrzeug sucht Ablago über die Fahrzeug-Identnummer. Gespeichert wird erst mit „Mappe anlegen“. Fehlt im Link etwas, fragt ein kurzer Dialog nach Such-ID, Prüfberichtsnummer und Kennnummer.
- Braucht Ablago ab 0.339.0 (Angebote beim Ausfüllen, motom001/dms#1724).

## 1.0.2

- README: Der Link aus dem QR-Code ist zum Weitergeben gedacht, kein Geheimnis.

## 1.0.1

- **Reifengrößen** aus den Bemerkungen des CoC ohne den Verweis „Zu 6.18.1.1.“ und ohne doppelte Leerzeichen – so liest man im Laden nur die Größen.

## 1.0.0

- **Neue Ergänzung** (dms-registry #278): Aktionen „Daten beim KBA abrufen“ an der Hauptuntersuchung (Digitaler Untersuchungsbericht mit dem Link aus dem QR-Code) und „Technische Daten beim KBA abrufen“ am Fahrzeug (elektronischer CoC, IVI 1.x und 2.0). Vorher zeigt Ablago, was an das KBA geht; nur leere Felder werden gefüllt, Abweichungen stehen in der Meldung. Das Captcha der öffentlichen Seiten löst das Paket selbst.

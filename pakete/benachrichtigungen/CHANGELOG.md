# Änderungen

## 1.4.0

- Neu: **Post für dich** auch für Rollen (dms-registry #368, motom001/dms#2245): Steht bei neuer Post eine Rolle unter „An“, gibt es eine Aufgabe „Post für Buchhaltung – bitte zuordnen“ für alle Mitglieder; wer sie erledigt, erledigt sie für alle.
- Die **Tägliche Zusammenfassung** nennt Aufgaben für deine Rollen in einem eigenen Abschnitt, zum Beispiel „Für Buchhaltung“. Wer abwesend ist, bekommt ihn nicht.
- Braucht Ablago ab 0.357.0.

## 1.3.3

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 1.3.2

- Kurzbeschreibung in Alltagssprache, ohne Fachwörter (dms-registry #80).

## 1.3.1

- Kurzanleitung „So nutzt du es“ im Katalog und nach der Installation in Ablago (dms-registry #198, motom001/dms#1047).

## 1.3.0

- Neu: **Post für dich** (Ablago #1001, Registry #153): Wer bei neuer Post unter „An“ steht, bekommt die Aufgabe „Post für dich – bitte zuordnen“ – bei Abwesenheit die Vertretung. Sie löst aus, wenn Post eingeht oder sich „An“ bzw. der Stand ändert, und erledigt sich, sobald die Post zugeordnet oder erledigt ist oder an jemand anderen geht; je Post und Person gibt es nur eine. Bis Ablago 0.256 war das fest eingebaut. Beim Installieren vorausgewählt; hat dein Ablago sie beim Update schon als eigene Automatisierung übernommen, ersetzt die mitgelieferte sie, solange du sie nicht geändert hast (an oder aus bleibt).
- Braucht Ablago ab 0.257.0.

## 1.2.0

- Neu: **Automatisierungsvorlagen** fürs Menü „Mappe“ (Ablago #1044): **Aufgabe vergeben** und **Erinnern** – dieselben Werte wie die Vorgaben von Ablago, die das Paket damit ersetzt – und **Wiedervorlage** (in sechs Monaten eine Aufgabe „Wiedervorlage: {titel}“ an dich). Nur Aufgaben, nichts verlässt Ablago. Entfernst du das Paket, gelten wieder die Vorlagen von Ablago.
- Braucht Ablago ab 0.256.0.

## 1.1.0

- Neu: **Tägliche Zusammenfassung** (Zeitplan für jeden Benutzer, Uhrzeit aus dem Profil), **Favoriten-Änderungen melden**, **Sammelmeldung Anmeldeschutz** und **Kontosperre sofort melden** – so, wie Ablago es bis 0.187 von selbst machte (Ablago #678).
- Im Einrichtungsassistenten vorausgewählt. Beim Installieren wählst du, welche gleich eingeschaltet werden; die Meldungen des Anmeldeschutzes schaltest du ab, wenn du keine Mails über Angriffsversuche willst.
- Braucht Ablago ab 0.181.0.

## 1.0.0

- Erste Version mit zwei vorgefertigten Automatisierungen: **Vertretung eingetragen** (Aufgabe an den Vertreter, erledigt sich mit dem Ende der Abwesenheit) und **Vertretung zurückgezogen** (Benachrichtigung an den bisherigen Vertreter). Sie ersetzen die fest eingebaute Vertretungs-Aufgabe (Ablago #712).
- Braucht Ablago ab 0.177.0.

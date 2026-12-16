# Auskunftsersuchen

Das Paket **Auskunftsersuchen** hilft, Anfragen nach Art. 15 DSGVO („Welche Daten habt ihr über mich?“) nicht zu verlieren. Solche Anfragen kommen selten bei der Person an, die die Auskunft erstellt – meist am Telefon, per Brief, E-Mail oder über das Kontaktformular der Website. Wer sie annimmt, legt ein Auskunftsersuchen an. Ab dann läuft die Monatsfrist sichtbar, die Anfrage liegt bei der Verwaltung, und die Mappe zeigt, wie weit die Antwort ist.

## Inhalt

| Mappentyp | wofür | wichtige Felder |
| --- | --- | --- |
| Auskunftsersuchen | eine Anfrage nach Art. 15 DSGVO | Person, Eingang, Kanal (Telefon, E-Mail, Brief, Kontaktformular, persönlich), Identität geprüft, gewünschte Zustellung, Notiz, **Stand**; Register **Belege** für die E-Mail oder den Brief |

**Ansichten:** *Auskunftsersuchen* mit allen, darunter **Offene** (angefragt oder Auskunft erstellt) und **Frist in 7 Tagen oder vorbei** (offen und vor mehr als drei Wochen eingegangen).

**Automatisierungen** (gleich eingeschaltet, ohne sie kommt die Anfrage nicht an):

1. **Auskunftsanfrage melden:** Ein neues Auskunftsersuchen landet in Werkbank → Datenschutz-Auskünfte. Die Antwortfrist (Eingang + 1 Monat) liegt als Aufgabe bei den Administratoren.
2. **Stand der Auskunft übernehmen:** Was die Verwaltung dort tut – Auskunft erstellt, zugestellt, abgerufen, erledigt – steht danach im Feld **Stand**. Inhalte der Auskunft erfährt die Mappe nie.
3. **Auskunftsanfrage zurückziehen:** Wird das Auskunftsersuchen gelöscht, bevor es eine Auskunft gibt, erledigt sich die Frist.

**Beispiel (optional):** Herr Özdemir (erfunden) ruft an und möchte wissen, welche Daten zu seinen Aufträgen gespeichert sind.

## So läuft eine Anfrage

- **Anruf:** Wer das Gespräch annimmt, legt unter „+ Neu“ ein Auskunftsersuchen an: Person, heutiges Datum, Kanal *Telefon* und wie die Identität geprüft wurde, etwa durch Rückruf unter der bekannten Nummer.
- **Kontaktformular oder E-Mail:** Die Nachricht kommt über das Postfach als Post in Ablago an. Leg das Auskunftsersuchen an und verknüpfe die Post im Register *Belege*.
- **Die Verwaltung** sieht die Anfrage mit Frist in der Werkbank, erstellt dort die Auskunft und stellt sie zu. Den Stand sieht jeder, der das Auskunftsersuchen lesen darf.

Eine öffentliche Seite zum Stellen von Anfragen gibt es bewusst nicht: Sie müsste aus dem Internet erreichbar sein, lädt zu Missbrauch ein und könnte die Identität nicht prüfen.

## Wer was sehen darf

Ein Auskunftsersuchen enthält Personendaten. **Nach der Installation sieht jede Person mit eigenem Zugang alle Auskunftsersuchen** – das Paket bringt keine Regeln mit. Leg am Mappentyp **Auskunftsersuchen** eine Regel an, wenn nur bestimmte Rollen sie sehen sollen (Administratorhandbuch, „Berechtigungen“). Die Aufgabe mit der Frist geht immer an die Administratoren.

**Keine Rechtsberatung:** Das Paket hilft, Anfragen festzuhalten und die Frist im Blick zu behalten. Ob eine Auskunft vollständig ist oder eine Ausnahme greift, kann es nicht beurteilen.

## Voraussetzungen

- Ablago ab Version 0.350
- Paket **Basis** ab 1.12.0 – kommt bei der Installation aus dem Katalog mit.

## Rechte und Netz

Dieses Paket enthält keinen Code und geht nicht ins Netz. Es legt einen Mappentyp, Ansichten, drei Automatisierungen und auf Wunsch Beispiel-Mappen an.

## Pflege

Fehler und Wünsche bitte als [Issue in dms-registry](https://github.com/motom001/dms-registry/issues) mit dem Paketnamen im Titel.

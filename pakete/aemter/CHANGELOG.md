# Änderungen

## 2.1.0

- **Neueste Bescheide zuerst** (dms-registry #461): Die Liste ist nach dem Datum des Bescheids sortiert. Eine eigene Sortierung bleibt. Wirkt ab Ablago 0.359.0.

## 2.0.1

- **Erinnerungen sind vorausgewählt** (dms-registry #452): Ausweis läuft ab, Einspruch, Begründung, Antragsfrist und Nachfragen beim Antrag. Wer das Paket schon hat, behält seine Einstellung.

## 2.0.0

- **Für jedes Land** (dms-registry #427): Hier steht nur noch, was überall gilt. Was es nur in Deutschland gibt – Kindergeld, BAföG, Kfz-Steuer, Steuer-ID, die deutschen Standardbriefe und Fristen –, bringt der neue Länderteil „Ämter & Papiere Deutschland“ mit. Er kommt bei diesem Update von selbst dazu; deine Mappen, Auswahlwerte und Erkennungswörter bleiben. Für Österreich gibt es „Ämter & Papiere Österreich“.
- **Neue Auswahlwerte:** „Genehmigung“ beim Antrag, „Klage“ und „Sonstiges“ beim Widerspruch, „Aufenthaltstitel“ beim Ausweis und „Steuernummer“ bei der Bescheinigung.
- **Ohne Internet:** Wähle für die Sammeldatei auch den Länderteil deines Landes aus und lade beide zusammen hoch. Von selbst kommt er nur mit Verbindung zum Katalog.
- Braucht Ablago ab 0.357.0.

## 1.7.3

- **Gemacht für Deutschland** (dms-registry #423): Das Paket nennt jetzt sein Land. Ablago empfiehlt es in anderen Ländern nicht mehr und weist vor dem Installieren darauf hin. Am Inhalt ändert sich nichts.

## 1.7.2

- **Mehr Dokumente richtig erkannt** (dms-registry #416): Meldebescheinigung, Meisterbrief, Bauantrag, Feuerstättenbescheid und weitere Ämterpost, auch vom Handyfoto. „Woran man ihn erkennt“ nennt jetzt die Namen, die auf den Dokumenten stehen.

## 1.7.1

- **Mietobjekte sind Immobilien** (dms-registry #412): „Betrifft“ nennt sie nicht mehr doppelt.

## 1.7.0

- **Standardbriefe sicher erkannt** (dms#2331): Ablago ab 0.357.0 erkennt Rentenbescheid, Rentenanpassung, Einkommensteuer-, Grundsteuer- und Kfz-Steuerbescheid, Kindergeld, Pflegegrad, Rundfunkbeitrag und die Meldebescheinigung zur Sozialversicherung als *sicher* – auch beim ersten Brief ohne passende Mappe. Ältere Ablago arbeiten wie bisher.

## 1.6.3

- **Verwarnung und Bußgeldbescheid erkannt** (dms-registry #391): zählen jetzt als Beleg für einen Bescheid.

## 1.6.2

- **Ohne eigene Beispiel-Mappen** (dms-registry #328): Zum Ausprobieren gibt es die Demo-Daten unter **Werkbank → Demo-Daten**, mit stimmigen Unterlagen zu ganzen Personas. Schon angelegte Beispiel-Mappen bleiben.

## 1.6.1

- **Quelle für den Verwendungszweck** der Urkunde ergänzt (dms-registry #281): die Codeliste „Verwendungszweck LPurkunde“. Neue Versionen fallen jetzt bei der wöchentlichen Prüfung auf. An den Mappentypen ändert sich nichts.

## 1.6.0

- **Amtliche Werte** (dms-registry #281) aus den Codelisten im XRepository: Ausweis mit den Arten vorläufiger Personalausweis, Ersatz-Personalausweis, vorläufiger Reisepass und Reiseausweis und dem neuen Feld **Status** (beantragt, ausgehändigt, gültig, verloren, gestohlen, ungültig, entwertet). Urkunde mit dem neuen Feld **Verwendungszweck**.
- **Fristen mit amtlichen Namen:** Antrag mit **Antragsfrist** (mit Automatisierung, 14 Tage vorher) und **Entscheidungsfrist**. Am Bescheid heißt „Einspruch/Widerspruch bis“ jetzt **Widerspruchsfrist** und „Gilt bis“ **Geltungsdauer (gültig bis)** – dieselben Felder, eingetragene Daten bleiben.

## 1.5.0

- **Mehr aus dem Dokument gefüllt** (dms-registry #336): „Gestellt am“ beim Antrag, „Ausgestellt am“ bei Bescheinigung und Urkunde (Datum des Schreibens), „Datum des Ereignisses“ an der Urkunde („ist am …“, „wurde am …“, „Tag der Eheschließung“), „Registernummer“ hinter „Nr.“, die Art des Bescheids an Wörtern wie „Einkommensteuer“, „Kindergeld“ oder „Gebührenbescheid“ und die Art des Widerspruchs.
- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Standesamt“ statt „Standesamt, Gericht oder Pfarramt“) – jetzt ganz.

## 1.4.0

- **„Woran man ihn erkennt“ kürzer** (dms-registry #267): je Mappentyp vier bis sechs Wörter, die fast jedes Dokument dieses Typs enthält, statt langer Listen. Lange Listen sprachen bei Ablago oft gegen den richtigen Typ, weil jedes Dokument nur wenige ihrer Wörter enthält. Ein Update übernimmt den Text, solange ihr ihn nicht selbst geändert habt.
- **Aus dem Dokument gefüllt:** Art bei Urkunde, Bescheinigung und Bescheid – steht der Wert wörtlich im Dokument, schlägt Ablago ihn vor.

## 1.3.0

- **„Woran man ihn erkennt“** für jeden Mappentyp, Deutsch und Englisch (dms-registry #254): Was auf dem Papier steht – Überschriften, Begriffe, Nummern. Hilft Ablago beim Vorschlag „Wohin gehört das?“. Ein Update setzt den Text, solange ihr ihn nicht selbst geändert habt. Widerspruch und Ausweis lesen Art, Nummer und Daten aus dem Dokument.

## 1.2.0

- **Zeitraum am Bescheid** (dms-registry #261): Steht „gilt vom … bis …“ im Bescheid, landen die Daten in „Gilt ab“ und „Gilt bis“. Braucht Ablago ab 0.321.0.

## 1.1.0

- **Sprechendere Titel** (dms-registry #256, Thomas 24.11.2026): Antrag (mit Behörde statt „an“), Bescheid, Widerspruch. Lange Namen werden auf 25 Zeichen gekürzt. Gilt für neue Installationen – Ablago übernimmt eine geänderte Titel-Vorlage beim Update nicht.

## 1.0.0

- Erste Fassung (dms-registry #225): **Antrag**, **Bescheid** und **Widerspruch** für die Post vom Amt, **Ausweis**, **Urkunde** und **Bescheinigung** für die eigenen Papiere – Deutsch und Englisch, mit Ansichten, Beispielen der Familie Muster, Automatisierungen (Einspruchsfrist, Begründung, Ausweis läuft ab, Antrag nachfragen), dem Rundgang „Ausweis ablegen“ (bisher in Haushalt) und zwei Tipps.
- Ersetzt „Ausweis & Urkunde“ aus Haushalt (bis 3.x) und die Bescheid-Felder am Steuerjahr aus Finanzen (bis 1.x). Einen Umzug vorhandener Mappen gibt es nicht.

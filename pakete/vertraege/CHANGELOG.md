# Änderungen

## 1.19.1

- Innen aufgeräumt: Lesen und Schreiben von JSON kommt jetzt aus dem gemeinsamen Baukasten der Basis-App (basis-app #491). Die Berechnung bleibt gleich.

## 1.19.0

- **Mietverträge für beide Seiten** (dms-registry #461): Bei der Vertragsart „Miete“ stehen Vermieter, Mieter und Wohnung mit diesen Namen oben. Vermietest du selbst, heißt das Konto „Miete geht auf“, und die Mandatsreferenz entfällt.
- **Bezeichnung ist keine Pflicht mehr:** Der Titel entsteht aus Vertragsart, Wohnung oder anderem Gegenstand und der anderen Seite. Heißen zwei Verträge gleich, steht an beiden ein Hinweis.
- **Ein Feld für die Kaution:** „Kaution angelegt bei“ nimmt ein Konto oder eine Bank. Ein schon eingetragenes Kautionskonto bleibt stehen.
- **Verträge je Art:** Die Ansicht „Vertragsarten“ zeigt jetzt je Vertragsart einen Eintrag mit deinen Verträgen, aber nur für Arten, zu denen es welche gibt. Hast du die Ansicht selbst geändert, bleibt sie, wie sie ist.
- **Keine Versicherung fehlt mehr:** „Sonstige“ steht unter „Weitere Versicherungen“, die Betriebshaftpflicht unter „Sachversicherungen“. Neue Verträge aus diesen Ansichten beginnen mit der Vertragsart „Versicherung“.
- Die Vorlage „Kündigung“ nennt den Titel des Vertrags statt der Bezeichnung.
- Vorhandene Verträge behalten alle Werte und Verknüpfungen. Braucht Ablago 0.359.0.

## 1.18.0

- **Ein Register für alle Verknüpfungen** (dms-registry #460): Die Vertragsart hat jetzt ein Register „Verknüpfungen“ mit allem, was dazugehört, nach Art geordnet. Neue Mappen legst du dort an. „Verträge“ entfällt.
- Das Update entfernt die alten Register, solange du sie nicht geändert hast. Die Verknüpfungen selbst bleiben. Braucht Ablago 0.359.0.

## 1.17.2

- **Die Erinnerung „Vertrag rechtzeitig kündigen“ ist vorausgewählt** (dms-registry #452). Wer das Paket schon hat, behält seine Einstellung.

## 1.17.1

- **Mehr Dokumente richtig erkannt** (dms-registry #416): Versicherungsschein, Rahmenvertrag und Kündigung, auch vom Handyfoto. „Woran man ihn erkennt“ nennt jetzt die Namen, die auf den Dokumenten stehen.

## 1.17.0

- **Verträge gehören zu einem Projekt** (dms-registry #414): „Gehört zu“ bietet auch die Projekte aus dem Paket „Rechnungen und Bestellungen“ an, z. B. den Bauvertrag zur neuen Heizung.

## 1.16.4

- **Mietobjekte sind Immobilien** (dms-registry #412): „Betrifft“ nennt sie nicht mehr doppelt.

## 1.16.3

- **Nachtrag, Preisanpassung und Versicherungspolice erkannt** (dms-registry #391): zählen jetzt als Beleg für einen Vertrag.

## 1.16.2

- **Ohne eigene Beispiel-Mappen** (dms-registry #328): Zum Ausprobieren gibt es die Demo-Daten unter **Werkbank → Demo-Daten**, mit stimmigen Unterlagen zu ganzen Personas. Schon angelegte Beispiel-Mappen bleiben.

## 1.16.1

- **Vertrag erkennen** (dms-registry #337, dms#2012): „Woran man ihn erkennt“ nennt Beginn oder Laufzeit, Preis oder Tarif und Kündigung. „Preis“ allein zählt nicht mehr für sich – „Arbeitspreis“ steht auch auf jeder Stromrechnung.

## 1.16.0

- **Laufzeit und Kündigung aus dem Dokument** (dms-registry #306): „Danach“ (verlängert sich, läuft unbefristet weiter, endet), „Verlängert sich um“ und „Kündigung zum“ (Monatsende, Quartalsende, Jahresende, Laufzeitende, jederzeit) füllt „Aus Dokument ausfüllen“ jetzt, wenn die üblichen Wendungen im Vertrag stehen („verlängert sich jeweils um 12 Monate“, „zum Ende eines Kalendervierteljahres“). Berechnete Felder wie „Kündigen bis“ bleiben berechnet.

## 1.15.0

- **Mehr aus dem Dokument gefüllt** (dms-registry #336): Vertragsnummer auch hinter „Versicherungsnummer“, „Versicherungsschein-Nr.“ oder „Garantienummer“, Zahlweise, Kündigungsfrist („mit einer Frist von 3 Monaten“), Mindestlaufzeit, Kaltmiete („Grundmiete“), Vorauszahlung, Kaution, Selbstbeteiligung, Hauptfälligkeit und Art der Versicherung. Stehen die Wörter nicht im Dokument, bleibt das Feld leer, statt zu raten (ab Ablago 0.355).
- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Tag“ statt „Tag, an dem das Versicherungsjahr beginnt“) – jetzt ganz.

## 1.14.0

- **Fristen unter „Fristen“** (dms-registry #231): Die Fristen-Ansichten dieses Pakets stehen in neuen Ablagen unter dem Ordner „Fristen“ aus Basis, in einem Ordner mit dem Namen des Pakets. In bestehenden Ablagen bleiben sie, wo sie sind: Ein Update verschiebt keine Ansicht. Braucht Basis 1.13.0 und Ablago 0.341.0.

## 1.13.1

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 1.13.0

- **„Woran man ihn erkennt“ kürzer** (dms-registry #267): je Mappentyp vier bis sechs Wörter, die fast jedes Dokument dieses Typs enthält, statt langer Listen. Lange Listen sprachen bei Ablago oft gegen den richtigen Typ, weil jedes Dokument nur wenige ihrer Wörter enthält. Ein Update übernimmt den Text, solange ihr ihn nicht selbst geändert habt.

## 1.12.0

- **Vertragsart nie aus Post** (dms-registry #270): Ablago schlägt die Vertragsart bei neuer Post nicht mehr als Mappentyp vor – eine Vertragsart entsteht nie aus einem Dokument.
- **Erkennungswörter je Vertragsart** (dms-registry #271): Neues Feld mit Wörtern, an denen man ein Dokument dieser Art erkennt (z. B. Versicherungsschein, Police). Die mitgelieferten Vertragsarten bringen sie auf Deutsch und Englisch mit; ein Update trägt sie ein, solange ihr die Vertragsart nicht geändert habt. Ablago nutzt sie, sobald die Erkennung sie auswertet (dms #1689).

## 1.11.0

- **„Woran man ihn erkennt“** für jeden Mappentyp, Deutsch und Englisch (dms-registry #254): Was auf dem Papier steht – Überschriften, Begriffe, Nummern. Hilft Ablago beim Vorschlag „Wohin gehört das?“. Ein Update setzt den Text, solange ihr ihn nicht selbst geändert habt.

## 1.10.0

- **Zeitraum am Vertrag** (dms-registry #261): Steht „vom … bis …“ im Vertrag, landen die Daten in „Beginn“ und „Vertragsende“. Braucht Ablago ab 0.321.0.

## 1.9.0

- **Sprechendere Titel** (dms-registry #256, Thomas 24.11.2026): Vertrag: Vertragsart – Bezeichnung – Vertragspartner. Lange Namen werden auf 25 Zeichen gekürzt. Gilt für neue Installationen – Ablago übernimmt eine geänderte Titel-Vorlage beim Update nicht.

## 1.8.0

- **Krankenversicherung und Pflegeversicherung** als Versicherungsarten (dms-registry #226), bisher nur „Kranken-Zusatz“. Beide erscheinen unter „Personenversicherungen“. Die Mitgliedsbescheinigung legst du als Dokument am Vertrag ab.

## 1.7.1

- **Mehrzahl** für die Mappentypen (dms-registry #223): Listen zeigen jetzt z. B. „12 Verträge“ statt „12 × Vertrag“ (ab Ablago 0.302.0, ältere ignorieren es). Ein Update setzt die Mehrzahl nur, wo du noch keine eingetragen hast.
- **Treffendere Symbole** der Ansichten aus den 259 Symbolen von Ablago 0.304 (dms-registry #230): Vertragsarten (Etiketten), Personenversicherungen (Schild mit Person), „Kündigen bald“ und „Gekündigt“ mit Kalender. Ältere Ablago-Versionen zeigen ein neues Symbol einfach nicht.

## 1.7.0

- Ansichten mit Symbolen; neu *Versicherungen* mit *Sachversicherungen* und *Personenversicherungen* (bisher im Paket Haushalt). Ein Update nimmt keine Ansichten weg: In bestehenden Ablagen bleiben weggefallene Ansichten stehen, bis du sie löschst (Thomas, 20.11.2026).

## 1.6.0

- **Abbuchung vom Konto** (dms-registry #212): Unter *Kosten* die Felder **Abbuchung von Konto** (ein Konto aus dem Paket Finanzen, wenn es installiert ist) und **Mandatsreferenz**. Am Konto steht der Vertrag dann unter „Was läuft über dieses Konto?“ – praktisch beim Kontowechsel.
- *Kautionskonto* zeigt auf ein Konto aus Finanzen statt aus Haushalt.

## 1.5.0

- **Kein Umzug mehr aus Haushalt 1.x und Vermietung 1.x:** Die Umbau-Schritte für *Vertrag*, *Versicherung* und *Mietvertrag* sind entfernt. Es gab keine Installation mehr, die sie brauchte (Thomas, 20.11.2026). Wer noch Haushalt oder Vermietung 1.x hat, aktualisiert vorher auf Verträge 1.4.1.

## 1.4.1

- **Fristen werden beim Speichern wieder berechnet** (dms-registry #209): Das Paket las die Mappe in einer älteren Form der Antwort von Ablago und rechnete beim Anlegen und Speichern eines Vertrags nichts neu („Vertrag unverändert“). Kündigen bis, frühestes Ende und Status kamen nur mit der täglichen Prüfung. Jetzt stimmen sie gleich nach dem Speichern.

## 1.4.0

- **Vertragsarten erscheinen nicht mehr in der Suche oben** und nicht in „Frag deine Ablage“ (dms-registry #197, Ablago #1220). In der erweiterten Suche findest du sie, sobald du den Typ „Vertragsart“ wählst; die Auswahl am Vertrag bleibt, wie sie ist. Hast du den Haken „In der allgemeinen Suche zeigen“ am Typ selbst gesetzt, bleibt deine Einstellung.
- Braucht weiter **Ablago 0.248.0**; ältere Fassungen als 0.276.0 zeigen Vertragsarten weiter in der Suche.

## 1.3.0

- **Umzug mit Fristen** (Ablago #1125): Versicherungen aus *Haushalt* bekommen beim Umzug gleich die üblichen Werte der Vertragsart *Versicherung* (12 Monate Laufzeit, verlängert sich um 12 Monate, 3 Monate zum Laufzeitende), Mietverträge aus *Vermietung* die der Vertragsart *Miete* (läuft unbefristet weiter, 3 Monate zum Monatsende). Gesetzt wird nur, was leer ist; danach rechnet das Paket *Kündigen bis* gleich richtig.
- Verträge aus *Haushalt* behalten ihre Art als Bezeichnung, die Vertragsart wählst du danach. Alle zehn Arten aus *Haushalt* gibt es als Vertragsart.
- Braucht **Ablago 0.248.0**.

## 1.2.0

- **Aktion „Vorlage hinzufügen“** im Menü *Mappe* am Vertrag (dms-registry #160, Ablago #1039): öffnet „Brief aus Vorlage“ mit den Vorlagen dieses Pakets an der Vertragsart und legt das fertige PDF in den Vertrag – mit deinen Rechten, ohne eigenen Code. Solange keine Vertragsart gewählt ist, steht im Menü, warum die Aktion noch nicht geht.
- **Vorlage „Kündigung“** an jeder mitgelieferten Vertragsart: Anschrift des Anbieters, Bezeichnung, Vertragsnummer, Kundennummer, „zum nächstmöglichen Termin, das ist der …“ (das berechnete *Frühestens zu Ende am*), Bitte um Bestätigung, Platz für die Unterschrift. Ein Muster ohne Gewähr. Bei einer bestehenden Installation kommen die Vorlagen an unveränderte Vertragsarten dazu.
- Wenn du die Kündigung abgeschickt hast, trag *Gekündigt am* ein – dann rechnet das Paket das Ende.
- Braucht **Ablago 0.245.3** (Aktionen ab 0.245.0; 0.245.1 und 0.245.2 lehnten Pakete mit Anzeige-Bedingungen ab).

## 1.1.0

- **Verträge aus Haushalt und Vermietung ziehen um** (dms-registry #163, Ablago #1041): Beim Installieren oder Aktualisieren von Verträge ziehen die Mappen der Typen *Vertrag* und *Versicherung* (Haushalt bis 1.x) und *Mietvertrag* (Vermietung bis 1.x) in den Vertrag – mit allen Werten, Dokumenten, Verknüpfungen, Ansichten und Rechten. Ablago zeigt vorher, was wohin geht; was nicht passt, steht danach in einer Notiz an der Mappe. Ist Verträge noch nicht installiert, wird der Vertrag aus Haushalt zum Vertrag dieses Pakets (gleiche Id) – dann gibt es auch keinen Namenskonflikt „Vertrag“.
  - *Vertrag (Haushalt):* Vertragspartner → Anbieter, Art → Bezeichnung (die Vertragsart wählst du danach), Kündigungsfrist („3 Monate …“) → Kündigungsfrist als Zeitraum (der ganze Text steht zusätzlich in der Notiz). „Mindestlaufzeit bis“ und „Kündigen bis“ stehen in der Notiz – trag Mindestlaufzeit und „Danach“ ein, dann rechnet das Paket *Kündigen bis* selbst.
  - *Versicherung (Haushalt):* Vertragsart Versicherung, Bezeichnung „Versicherung“, Versicherer → Anbieter, Art → Versicherung (Haftpflicht, Kfz …), Versicherungsnummer → Vertragsnummer, Versichert → Versicherte Personen, Beitrag → Betrag, Hauptfälligkeit bleibt.
  - *Mietvertrag (Vermietung):* Vertragsart Miete, Bezeichnung „Mietvertrag“, Wohnung → Betrifft, Mieter → Kunde, Ende → Vertragsende, Miete und Kaution in den Abschnitt Miete; der Stand („läuft“ …) steht in der Notiz, den Status rechnet das Paket.
  - Der Umbau läuft nur einzeln (nicht zusammen mit anderen Paketen) und nur mit „Gesamte Verwaltung“; „Vorher sichern“ ist vorausgewählt.
- Neu am Vertrag: **Betrifft** (unter *Weiteres*) – wofür der Vertrag ist: Fahrzeug, Wohnung, Mietobjekt, Immobilie oder Anschaffung, sobald das Paket dazu installiert ist. Gleiche Kennung wie bei Rechnungen.
- **Berechnung:** Ist ein Vertrag gekündigt, steht keine Kündigungsfrist, aber ein Vertragsende darin (so kommen gekündigte Mietverträge aus Vermietung 1.x an), gilt das Vertragsende als Ende – sonst endete er am Tag der Kündigung.
- **Kunde** nimmt jetzt mehrere Personen oder Organisationen (z. B. alle Mieter). Bei einer bestehenden Installation bleibt das Feld, wie es ist.
- Braucht **Ablago 0.243.0**.

## 1.0.1

- **Installieren repariert:** Ablago 0.238–0.244 brach die Installation mit „Abschnitt „Miete“: Das Feld „art“ gibt es nicht (mehr)“ ab. Grund: Die Vertragsart stand in `mappentypen.yaml` nach dem Vertrag, und Ablago legt den Verweis darauf erst im zweiten Durchgang an. Jetzt steht die Vertragsart vorn. Inhalt und Berechnung sind unverändert.

## 1.0.0

- Neu (dms-registry #159, Etappe 15): Mappentyp **Vertrag** für alle Verträge – zu Hause und im Betrieb. Oben das Wichtigste (Bezeichnung, Anbieter, Vertragsart, Zuständig, Kündigen bis, Status), darunter eingeklappt Vertragsparteien, Laufzeit und Kündigung, Kosten und Weiteres. **Abschluss** zeigt sich nur, wenn Anbieter oder Kunde eine eigene Organisation ist, **Miete** und **Versicherung** nur bei dieser Vertragsart.
- Neu: Mappentyp **Vertragsart** mit üblicher Laufzeit und Kündigungsfrist, Register *Vorlagen* und *Verträge*. Mitgeliefert: Strom, Gas, Wasser, Internet, Mobilfunk, Streaming, Zeitschrift, Mitgliedschaft, Miete, Versicherung, Sonstiges – die Fristen sind übliche Werte als Vorschlag, ohne Gewähr. Wer am Vertrag die Vertragsart wählt, bekommt ihre Fristen in leere Felder vorgeschlagen.
- **Berechnung:** Bei jeder Änderung und jeden Morgen (Automatisierung „Verträge täglich prüfen“) rechnet das Paket Status, Kündigen bis, frühestes Ende, nächste Verlängerung, Ende, Laufzeit in Monaten und den Betrag pro Monat aus. Es schreibt nur diese Felder und nur, wenn sich etwas ändert; hat inzwischen ein Mensch dasselbe Feld geändert, gewinnt der Mensch. „Kündigen bis“ gibt es nur, wenn ein Laufzeitende wartet – im unbefristeten Teil sagt der Status, wann der Vertrag frühestens endet.
- Mitgelieferte Automatisierungen: **„Verträge täglich prüfen“** (gleich eingeschaltet, 5 Uhr, „Paket nach Zeitplan ausführen“) und **„Vertrag rechtzeitig kündigen“** (aus): 30 Tage vor „Kündigen bis“ eine Aufgabe an *Zuständig*, sonst an den, der den Vertrag angelegt hat.
- Ansichten *Verträge*, *Kündigen bald*, *Gekündigt*, *Vertragsarten*; drei Beispiele (Strom, Handy, Haftpflicht).
- Kurzanleitung „So nutzt du es“ (dms-registry #164).
- Braucht Basis ab 1.7.0 und **Ablago 0.238.0**. Herausgeber `app.ablago`.

# Änderungen

## 3.10.0

- **Neueste Kontoauszüge zuerst** (dms-registry #461): Die Liste ist nach dem Ende des Zeitraums sortiert. Eine eigene Sortierung bleibt.

## 3.9.0

- **Ein Register für alle Verknüpfungen** (dms-registry #460): Das Konto hat jetzt ein Register „Verknüpfungen“ mit allem, was dazugehört, nach Art geordnet. Neue Mappen legst du dort an. „Kontoauszüge“ und „Was läuft über dieses Konto?“ entfallen.
- Auch Kontoauszug, Freistellungsauftrag und Steuernachweis haben jetzt ein Register „Verknüpfungen“.
- Das Update entfernt die alten Register, solange du sie nicht geändert hast. Die Verknüpfungen selbst bleiben. Braucht Ablago 0.359.0.

## 3.8.3

- **Österreich** (dms-registry #442): Der Länderteil „Finanzen Österreich“ bringt Lohnzettel, Steuerreporting und Fristen mit. Die Suche kennt jetzt auch „Spendenbestätigung“.

## 3.8.2

- **Mehr Dokumente richtig erkannt** (dms-registry #416): Finanzstatus, Saldenbestätigung, Kontoeröffnung und geänderter Freistellungsauftrag, auch vom Handyfoto. „Woran man ihn erkennt“ nennt jetzt die Namen, die auf den Dokumenten stehen.

## 3.8.1

- **Betrifft** zeigt auf Immobilien statt auf Mietobjekte (dms-registry #412).

## 3.8.0

- **Standardbriefe sicher erkannt** (dms#2331): Ablago ab 0.357.0 erkennt die Lohnsteuerbescheinigung als *sicher* – auch beim ersten Brief ohne passende Mappe. Ältere Ablago arbeiten wie bisher.

## 3.7.0

- **Für die Steuer herunterladen** (dms#2005): Am Steuerjahr im Menü „Mappe“ – alle Belege des Jahrs als eine ZIP-Datei mit Übersicht, je Art ein Ordner. Auf Englisch heißt die Aktion „Download for your taxes“. Braucht Ablago ab 0.355.0.

## 3.6.0

- **Standard für Überweisungen** (dms#1903): Neues Ja/Nein-Feld am Konto. Das Paket Rechnungen und Bestellungen schlägt bei „Bezahlt per: Überweisung“ dieses Konto vor – das der Person, an die der Brief geht, sonst das des Haushalts. Je Person und für den Haushalt gilt einer; dass Ablago ihn beim Setzen an den anderen Konten ausschaltet, kommt mit dem nächsten Ablago-Release nach 0.354.0.

## 3.5.1

- **Steuernachweis erkennen** (dms-registry #337): „Woran man ihn erkennt“ nennt vorn Lohnsteuerbescheinigung, Zuwendungsbestätigung, Sammelbestätigung, „Bescheinigung für das Finanzamt“, „Bescheinigung über Beiträge“ und „Bescheinigung über haushaltsnahe …“ – solche Schreiben landen nicht mehr bei der Bescheinigung. Beim Konto heißt es „Kreditkartenvertrag“ statt „Kreditkarte“, damit eine Kreditkartenabrechnung kein Konto vorschlägt. Ganz wirksam mit dem nächsten Ablago-Release nach 0.354.0.

## 3.5.0

- **Mehr aus dem Dokument gefüllt** (dms-registry #336, dms#2008): Auszugsnummer hinter „Kontoauszug“ oder „Auszug Nr.“, „Eröffnet am“ am Konto (Datum des Schreibens), Bruttoarbeitslohn auf der Lohnsteuerbescheinigung.
- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Standesamt“ statt „Standesamt, Gericht oder Pfarramt“) – jetzt ganz.

## 3.4.1

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen.

## 3.4.0

- **„Woran man ihn erkennt“ kürzer** (dms-registry #267): je Mappentyp vier bis sechs Wörter, die fast jedes Dokument dieses Typs enthält, statt langer Listen. Lange Listen sprachen bei Ablago oft gegen den richtigen Typ, weil jedes Dokument nur wenige ihrer Wörter enthält. Ein Update übernimmt den Text, solange ihr ihn nicht selbst geändert habt.
- **Aus dem Dokument gefüllt:** Art bei Steuernachweis und Konto – steht der Wert wörtlich im Dokument, schlägt Ablago ihn vor.

## 3.3.0

- **„Woran man ihn erkennt“** für jeden Mappentyp, Deutsch und Englisch (dms-registry #254): Was auf dem Papier steht – Überschriften, Begriffe, Nummern. Hilft Ablago beim Vorschlag „Wohin gehört das?“. Ein Update setzt den Text, solange ihr ihn nicht selbst geändert habt. Der Freistellungsauftrag liest den Betrag.

## 3.2.0

- **Steuerjahr aus dem Datum** (dms-registry #259, #261): Am Kontoauszug schlägt Ablago das Steuerjahr aus „Bis“ vor, am Steuernachweis aus dem neuen Zeitraum „Zeitraum von/bis“ (z. B. Dauer des Dienstverhältnisses auf der Lohnsteuerbescheinigung). Gibt es das Steuerjahr noch nicht, bietet Ablago an, es anzulegen. Braucht Ablago ab 0.321.0.

## 3.1.0

- **Sprechendere Titel** (dms-registry #256, Thomas 24.11.2026): Konto, Freistellungsauftrag, Kontoauszug (Zeitraum „01/2026–03/2026“). Lange Namen werden auf 25 Zeichen gekürzt. Gilt für neue Installationen – Ablago übernimmt eine geänderte Titel-Vorlage beim Update nicht.

## 3.0.0

- **Kontoauszug ohne „Zeitraum“** (dms-registry #252): Das Feld wurde nirgends ausgewertet und ergibt sich aus „Von“ und „Bis“. Es entfällt.
- **Titel sprechender:** z. B. „Kontoauszug 12: 01/2026 - 03/2026 – Girokonto Sparkasse“ (Art, Nummer, Monat/Jahr von–bis, Konto gekürzt auf 25 Zeichen).
- **Aus dem Dokument:** Art, Von und Bis werden bei „Aus Dokument ausfüllen“ gelesen; „Bis“ darf nicht in der Zukunft liegen.
- **„Woran man ihn erkennt“** ist vorbelegt (de/en) – hilft der Klassifizierung beim Übernehmen von Dokumenten. Ein Update setzt es nur, wenn das Feld in Ablago noch leer ist.

## 2.2.0

- **Neuer Typ Steuernachweis** (dms-registry #250): Jahresbescheinigungen für die Steuer, die nicht von der Bank kommen – Lohnsteuerbescheinigung, Beitragsbescheinigung, Altersvorsorge, Spendenquittung, haushaltsnahe Dienstleistungen, Kinderbetreuung. Mit Steuerjahr (Pflicht, steht dann unter „Belege“), Person, „Ausgestellt von“, „Betrifft“ (Arbeitsverhältnis, Vertrag, Vorsorge, Wohnung) und Betrag – bei der Lohnsteuerbescheinigung „Bruttoarbeitslohn“. Neue Ansicht *Steuernachweise*.
- **Art am Kontoauszug ist kein Pflichtfeld mehr** (Vorgabe bleibt „Kontoauszug“): Mit 2.1.0 ließen sich Pakete, deren Beispiele einen Kontoauszug ohne Art mitbringen (Haushalt 5.0.0), nicht mehr installieren.
- **Suchwörter:** Entgeltaufstellung/Gebührenübersicht, Jahressteuerbescheinigung/Steuerbescheinigung, Spendenquittung/Zuwendungsbestätigung, Beitragsbescheinigung/Beitragsnachweis.

## 2.1.0

- **Jahresbelege der Bank** (dms-registry #248): Der Kontoauszug hat jetzt eine **Art** (Kontoauszug, Entgeltaufstellung, Jahressteuerbescheinigung, Zinsbescheinigung, Saldenbestätigung), den Zeitraum **Jahr** und einen Verweis aufs **Steuerjahr** – damit steht z. B. die Entgeltaufstellung unter „Belege“ am Steuerjahr. Der Titel nennt die Art; bestehende Auszüge ohne Art zeigen sie erst nach dem Speichern.

## 2.0.0

- **Steuerbescheide sind Bescheide** (dms-registry #225): Am Steuerjahr entfallen „Bescheid vom“, „Erstattung/Nachzahlung“, „Einspruch bis“ und die Bescheid-Felder bei Umsatz- und Gewerbesteuer. Den Steuerbescheid legst du als **Bescheid** aus dem Paket „Ämter & Papiere“ an und wählst unter „Betrifft“ das Steuerjahr – dort steht er dann unter „Belege“. Die Automatisierung „Einspruchsfrist“ und der Tipp dazu sind mitgezogen.
- **Ohne Update-Weg:** Ablago wird neu aufgesetzt; bestehende Werte in den entfallenen Feldern zieht kein Umzug um.

## 1.2.1

- **Mehrzahl** für die Mappentypen (dms-registry #223): Listen zeigen jetzt z. B. „12 Kontoauszüge“ statt „12 × Kontoauszug“ (ab Ablago 0.302.0, ältere ignorieren es). Ein Update setzt die Mehrzahl nur, wo du noch keine eingetragen hast.
- **Treffendere Symbole** der Ansichten aus den 259 Symbolen von Ablago 0.304 (dms-registry #230): Konten (Bank), Kontoauszüge, Freistellungsaufträge, Steuerjahre. Ältere Ablago-Versionen zeigen ein neues Symbol einfach nicht.

## 1.2.0

- Ansichten mit Symbolen. Ein Update nimmt keine Ansichten weg: In bestehenden Ablagen bleiben weggefallene Ansichten stehen, bis du sie löschst (Thomas, 20.11.2026).

## 1.1.0

- **Tipps auf Englisch** (Ablago #1307, dms-registry #202): Die Texte der drei Tipps stehen jetzt in `texte/de/entdecken.json` und `texte/en/entdecken.json`. Ablago zeigt sie in der Sprache der Person. Braucht **Ablago 0.293.2**.

## 1.0.0

- Erste Fassung (dms-registry #212): **Konto** und **Steuerjahr** aus dem Paket Haushalt, dazu **Kontoauszug** und **Freistellungsauftrag**.
  - Konto: Titel „{Bank} von {Inhaber} ({Art})“; Register „Kontoauszüge“ und „Was läuft über dieses Konto?“.
  - Steuerjahr: bei „beruflich genutzt“ ein Abschnitt mit Umsatzsteuer, Gewerbesteuer und Jahresabschluss; „Belege“ zeigt alles, was auf das Jahr zeigt.
  - Automatisierung „Einspruchsfrist beim Steuerbescheid“ und zwei Tipps aus Haushalt.
- Braucht **Ablago 0.285.0** und **Basis 1.7.0**. Ein Umzug aus Haushalt 2.x ist nicht vorgesehen.

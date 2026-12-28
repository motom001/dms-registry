# Änderungen

## 1.17.0

- **Die andere Seite im Titel** (dms-registry #461): Rechnungen, Bestellungen und Lieferscheine nennen im Titel und in der Liste, mit wem du es zu tun hast. Bei eigenen Rechnungen ist das der Kunde, nicht mehr du selbst.
- **Neueste zuerst:** Die Listen sind nach Datum sortiert. Eine eigene Sortierung bleibt.

## 1.16.0

- **Ein Register für alle Verknüpfungen** (dms-registry #460): Das Projekt hat jetzt ein Register „Verknüpfungen“ mit allem, was dazugehört, nach Art geordnet. Neue Mappen legst du dort an. „Angebote und Bestellungen“ und „Rechnungen“ entfallen.
- Auch der Lieferschein hat jetzt ein Register „Verknüpfungen“.
- Das Update entfernt die alten Register, solange du sie nicht geändert hast. Die Verknüpfungen selbst bleiben. Braucht Ablago 0.359.0.

## 1.15.0

- **Rechnungspositionen auslesen** (dms-registry #162): Neu im Menü „Mappe“ einer Rechnung. Aus einer E-Rechnung kommen die Positionen genau, sonst liest das Paket die Zeilen des Textes, in denen Menge × Einzelpreis = Gesamtpreis aufgeht. Du siehst die Zeilen und ob sie zum Rechnungsbetrag passen, und hakst an, was angelegt wird. Unter „Ausprobieren“ testest du es mit einer eigenen Datei.
- **Pflichtangaben prüfen** (dms#1905): Nutzt du Ablago auch beruflich, sagt ein Hinweis an eingehenden Rechnungen, welche Angabe für den Vorsteuerabzug vielleicht fehlt (§ 14 UStG; bis 250 € brutto genügen weniger Angaben). Abschaltbar in den Einstellungen. Keine Steuerberatung.
- **Neue Felder** Leistungsdatum und (im Archiv) Gefundene Steuerangabe, beide nur bei beruflicher Nutzung und aus dem Dokument gefüllt.
- **Neue Rechte:** Dokumente lesen (für das Auslesen) sowie Organisationen und Personen lesen (Anschrift und Art des Rechnungsstellers).
- Braucht Ablago ab 0.357.0.

## 1.14.0

- **Projekte** (dms-registry #414): Ein neuer Mappentyp hält ein Vorhaben zusammen – die neue Heizung mit drei Angeboten oder im Betrieb den Auftrag eines Kunden. Angebote, Bestellungen und Rechnungen stehen in eigenen Registern, Aufmaß, Pläne und Abnahme hängen als Dokumente daran. An das Ende der Gewährleistung erinnert das Paket 2 Monate vorher.
- **Angebote sind Bestellungen im Stand „angeboten“:** Nimmst du eins an, bleibt es dieselbe Mappe und wird „bestellt“, die übrigen bleiben als „abgelehnt“ zum Vergleich. Neu sind „Angebot gültig bis“ (erinnert 7 Tage vorher), „Gehört zu Projekt“, im Betrieb der Kunde, und die Ansicht **Angebote**. Der „Lieferstand“ heißt jetzt „Stand“.
- **Rechnungen gehören zu einem Projekt:** über „Gehört zu Projekt“. Im Betrieb musst du für einen Kundenauftrag keinen eigenen Kostenträger anlegen.

## 1.12.2

- **Mietobjekte sind Immobilien** (dms-registry #412): „Betrifft“ nennt sie nicht mehr doppelt. Der Abschnitt **Vermietung** (Umlagefähig, Kostenart) steht eingeklappt bei Rechnungen zu einer Immobilie oder Wohnung.

## 1.12.1

- **Kilometerstand aus der Werkstattrechnung** (dms-registry #405): „Aus Dokument ausfüllen“ übernimmt ihn, wenn „Kilometerstand“, „km-Stand“ oder „Tachostand“ davorsteht.

## 1.12.0

- **Standardkonto für Überweisungen** (dms#1903): Steht „Bezahlt per: Überweisung“, schlägt „Aus Dokument ausfüllen“ das Konto mit „Standard für Überweisungen“ vor (Paket Finanzen ab 3.6.0) – das des Empfängers, sonst das des Haushalts. Ein schon gewähltes Konto bleibt.

## 1.11.1

- **Rechnung statt Vertrag** (dms-registry #337, dms#2012): „Woran man sie erkennt“ nennt vorn die Arten einer Rechnung – Beitragsrechnung, Jahresabrechnung, Schlussrechnung, Abschlagsrechnung, Mahnung, Gutschrift, Quittung – und dahinter „zu zahlen“ oder „fällig“. Ablago schlägt so die Jahresabrechnung der Stadtwerke als Rechnung vor, auch wenn eine Vertragsnummer darauf steht. Ganz wirksam mit dem nächsten Ablago-Release nach 0.354.0: dann zählt jede dieser Arten als Überschrift wie der Name „Rechnung“, auch mit „Ihre“ davor.

## 1.11.0

- **Rücksendefrist aus dem Dokument** (dms-registry #306): An der Bestellung füllt „Aus Dokument ausfüllen“ die Rücksendefrist, wenn „Rücksendung bis“, „Rückgabe bis“ oder „Widerrufsfrist endet am“ davorsteht.

## 1.10.0

- **Mahnstufe aus der Überschrift** (dms-registry #336, dms#1901): „Zahlungserinnerung“, „1. Mahnung“, „2. Mahnung“ oder „Inkasso“ als Überschrift auf der ersten Seite – nicht irgendwo im Text.
- **Mehr aus dem Dokument gefüllt:** Bestellnummer hinter „Auftragsbestätigung“ oder „Bestellung“, gefundene Kunden- und Vertragskontonummer hinter „Kd.-Nr.“ und „Vertragskonto“.
- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Brutto“ statt „Brutto, wie bestellt“) – jetzt ganz. Auch die Beschreibung der Sicht „Rechnungen und Bestellungen“.

## 1.9.0

- **Datum und Faktor an Positionen** (dms#1899): Arzt- und Zahnarztrechnungen nennen je Zeile, wann die Leistung war und mit welchem Faktor (GOÄ/GOZ) sie berechnet ist. Ab dem nächsten Ablago-Release nach 0.351.0 liest Ablago solche Tabellen auch ohne E-Rechnung und füllt die beiden Felder.
- **Mahnstufe bei allen Rechnungen** (dms#1901): Die Mahnstufe steht jetzt oben neben dem Konto, nicht mehr nur bei Ausgangsrechnungen – auch eine Mahnung vom Arzt oder Dienstleister zeigt so, wie weit es ist. Dass Ablago sie aus der Überschrift „1. Mahnung“ vorschlägt, kommt mit der nächsten Version des Pakets.
- Dass Ablago das Konto aus dem Vertrag vorschlägt (dms#1904), kommt ebenfalls mit der nächsten Version.

## 1.8.2

- **Bezahlt per** passt besser (dms#1893): Ablago erkennt *Überweisung* an „überweisen“, *Lastschrift* an „abgebucht“ oder „eingezogen“, *Karte* an „girocard“ oder „Kreditkarte“ und *Rechnung* an „auf Rechnung“. Bisher stand fast immer *Rechnung* da, weil das Wort auf jeder Rechnung steht. Braucht Ablago ab 0.335.0; ganz wirksam ab dem nächsten Ablago-Release nach 0.351.0.

## 1.8.1

- **Fällig am** wird aus dem Dokument erkannt (dms-registry #306): Ablago sucht das Datum neben „fällig“, „zahlbar bis“, „Zahlungsziel“ oder „spätestens“. Bisher blieb das Feld immer leer. Ebenso **Skonto**, **Skonto bis** und **Zahlungseingang am**, wenn sie auf dem Beleg stehen.

## 1.8.0

- **„Betrifft“ und „Gehört zu“ sauber getrennt** (dms-registry #296): *Betrifft* ist der Gegenstand, für den das Geld ist – Fahrzeug, Immobilie, Mietobjekt, Wohnung, Anschaffung. *Gehört zu* ist der Vorgang, aufgrund dessen die Rechnung kam – Vertrag, Bestellung und neu Behandlungsfall, Therapie, Wartung, Hauptuntersuchung, Gutachten und Bildung (je nachdem, welche Pakete installiert sind). Eine Beitragsrechnung *gehört zu* ihrem Vertrag; bei der Kfz-Versicherung *betrifft* sie zusätzlich das Fahrzeug. Bisher konnte ein erkannter Vertrag in beiden Feldern landen.
- Bestellung und Lieferschein: *Betrifft* ohne Vertrag (dafür gibt es „Gehört zu Vertrag“).
- **Nach dem Update:** Rechnungen, Bestellungen und Lieferscheine, bei denen *Betrifft* noch auf einen Vertrag oder Behandlungsfall zeigt, meldet Ablago mit einer Aufgabe „Passt nicht zur Definition“. Trag den Vertrag bzw. Behandlungsfall dann unter *Gehört zu* ein und nimm ihn bei *Betrifft* heraus – mehr ist nicht zu tun.

## 1.7.0

- **Bezahlt per** wird aus dem Dokument erkannt („per Lastschrift“, „bitte überweisen“).
- **Bezahlt am** nicht mehr aus dem Dokument – auf der Rechnung steht, wann sie fällig ist, nicht wann bezahlt wurde; bisher landete dort oft ein falsches Datum.
- **Steuerjahr** wird aus dem **Rechnungsdatum** vorgeschlagen statt aus „Bezahlt am“, das meist noch leer ist. Wird eine Rechnung erst im neuen Jahr bezahlt, zählt steuerlich meist das Jahr der Zahlung – die Hilfe am Feld sagt das.
- Ein Update übernimmt die Änderungen, solange ihr die Felder nicht selbst geändert habt.

## 1.6.0

- **„Woran man ihn erkennt“ kürzer** (dms-registry #267): je Mappentyp vier bis sechs Wörter, die fast jedes Dokument dieses Typs enthält, statt langer Listen. Lange Listen sprachen bei Ablago oft gegen den richtigen Typ, weil jedes Dokument nur wenige ihrer Wörter enthält. Ein Update übernimmt den Text, solange ihr ihn nicht selbst geändert habt.

## 1.5.0

- **„Woran man ihn erkennt“** für jeden Mappentyp, Deutsch und Englisch (dms-registry #254): Was auf dem Papier steht – Überschriften, Begriffe, Nummern. Hilft Ablago beim Vorschlag „Wohin gehört das?“. Ein Update setzt den Text, solange ihr ihn nicht selbst geändert habt.

## 1.4.0

- **Steuerjahr aus „Bezahlt am“** (dms-registry #261): Für die Steuer zählt der Zahlungstag; Ablago schlägt das Steuerjahr daraus vor. „Bezahlt am“ wird aus dem Dokument gelesen. **Titel ohne Aussteller** (#258): „Rechnung: 03.04.2026 – 214,00 €“ statt „: 03.04.2026 …“, ebenso Bestellung und Lieferschein. Braucht Ablago ab 0.321.0.

## 1.3.0

- **Sprechendere Titel** (dms-registry #256, Thomas 24.11.2026): Rechnung und Bestellung (Nummer, Datum, Betrag), Lieferschein (Nummer). Lange Namen werden auf 25 Zeichen gekürzt. Gilt für neue Installationen – Ablago übernimmt eine geänderte Titel-Vorlage beim Update nicht.

## 1.2.2

- **Betrifft** einer Rechnung kann auch ein **Behandlungsfall** aus dem Paket Gesundheit sein (dms-registry #226) – Arztrechnungen stehen dann im Verlauf des Behandlungsfalls. Ablago bietet den Typ an, sobald das Paket Gesundheit installiert ist.

## 1.2.1

- **Mehrzahl** für die Mappentypen (dms-registry #223): Listen zeigen jetzt z. B. „12 Rechnungen“ statt „12 × Rechnung“ (ab Ablago 0.302.0, ältere ignorieren es). Ein Update setzt die Mehrzahl nur, wo du noch keine eingetragen hast.
- **Treffendere Symbole** der Ansichten aus den 259 Symbolen von Ablago 0.304 (dms-registry #230): Rechnungen (Beleg mit Euro), Offen (Sanduhr), Unterwegs (Lastwagen), Lieferscheine (Klemmbrett). Ältere Ablago-Versionen zeigen ein neues Symbol einfach nicht.

## 1.2.0

- Ansichten: *Rechnungen und Bestellungen*, darunter je Mappentyp eine Ansicht mit Symbol – *Rechnungen* (mit *Offen*), *Bestellungen* (mit *Unterwegs*) und *Lieferscheine*. *Dieses Jahr* entfällt. Ein Update nimmt keine Ansichten weg: In bestehenden Ablagen bleiben weggefallene Ansichten stehen, bis du sie löschst (Thomas, 20.11.2026).

## 1.1.0

- **Steuerjahr und Konto aus dem Paket Finanzen** (dms-registry #212): Rechnungen und Bestellungen hängt jetzt von Finanzen 1.0.0 ab. *Steuerjahr* zeigt auf das Steuerjahr aus Finanzen (bisher optional aus Haushalt), neben *Bezahlt per* gibt es das Feld **Konto** – von welchem Konto bezahlt oder auf welches eingegangen.

## 1.0.0

Nachfolger des Pakets **Rechnungen** (bis 1.3.0), ohne Umzug aus dem alten Paket – es gab nur eine Installation, und die wird neu aufgebaut.

- **Rechnung neu aufgebaut** (dms-registry #208): oben Rechnungssteller, Rechnungsempfänger, Status, Betrag, Rechnungsnummer, Rechnungsdatum, Fällig am, Bezahlt am und Bezahlt per; darunter *Einzelheiten* mit Betrifft, **Gehört zu Vertrag / Bestellung** (mehrfach und gemischt) und Steuerjahr, direkt darunter *Fahrzeug* und *Vermietung*; dann *Beträge im Einzelnen*, *Ausgangsrechnung*, *Kontierung*, *Positionen* und der neue Abschnitt **Archiv** (Verbleib Original, Gefundene Kundennummer, Gefundene Vertragskontonummer). Register nur noch *Rechnung*, **Dokumente** (statt Anlagen), *Verknüpfungen* und *Historie*; Lieferscheine stehen unter *Verknüpfungen*.
- **Entfallen:** Bemerkungen, Bezahlt von und der einzelne Umsatzsteuersatz mit Netto und Umsatzsteuer. „Kunden- oder Vertragsnummer“ heißt jetzt *Gefundene Kundennummer*. Am Betrag steht der Hinweis zur Gutschrift nur noch einmal.
- **Umsatzsteuer aufteilen** (#210): neuer Mappentyp **Steuerzeile** (Satz, Netto, Steuerbetrag, im Betrieb Steuerschlüssel) als Tabelle mit „+ Satz“ unter *Beträge im Einzelnen*. Das Paket rechnet einen leeren Steuerbetrag aus, summiert *Netto gesamt* und *Umsatzsteuer gesamt* und meldet als Hinweis, wenn beides nicht zum Bruttobetrag passt. Haben Positionen einen Satz, legt es je Satz eine Zeile „aus Positionen“ an und hält sie aktuell (Einstellung, eingeschaltet); änderst du so eine Zeile, gehört sie dir. Aus der E-Rechnung füllt Ablago die Zeilen erst, wenn der Kern die Aufteilung liefert.
- **Neuer Mappentyp Bestellung** (#211): Händler oder Lieferant, Bestellnummer, Bestelldatum, Betrag, Lieferstand, *Rücksendefrist bis* (Automatisierung „Rücksendefrist endet bald“, 3 Tage vorher, eingeschaltet), Betrifft und Gehört zu Vertrag; Bestätigungen als Dokumente. Lieferschein und Rechnung zeigen auf die Bestellung.
- Status, Summenprüfung der Positionen, „Als bezahlt markieren“ und die tägliche Prüfung wie in Rechnungen 1.3.0. Braucht **Ablago 0.248.0**.

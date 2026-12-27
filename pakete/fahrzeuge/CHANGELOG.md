# Änderungen

## 3.1.1

- **Erinnerungen sind vorausgewählt** (dms-registry #452): HU, Nachprüfung und Rückruf. Wer das Paket schon hat, behält seine Einstellung.

## 3.1.0

- **Auch für Österreich** (dms-registry #442): Der Länderteil „Fahrzeuge Österreich“ bringt Begriffe und Fristen mit; mit Ablago ab 0.357.0 kommt er in Österreich von selbst dazu. „Nachprüfung bis“ nennt die Frist jetzt als deutsche. Die Suche kennt auch „Zulassungsschein“.

## 3.0.2

- **Gemacht für Deutschland** (dms-registry #423): Das Paket nennt jetzt sein Land. Ablago empfiehlt es in anderen Ländern nicht mehr und weist vor dem Installieren darauf hin. Am Inhalt ändert sich nichts.

## 3.0.1

- **Mehr Dokumente richtig erkannt** (dms-registry #416): Zulassungsbescheinigung, Teilegutachten, Betriebserlaubnis und Hauptuntersuchung, auch vom Handyfoto. „Woran man ihn erkennt“ nennt jetzt die Namen, die auf den Dokumenten stehen.

## 3.0.0

**Wichtig: Dieses Update baut um.** Ablago zeigt vorher, was wohin geht.

- **Alle Fahrzeugpapiere in einem Mappentyp** (dms-registry #412): Fahrzeugschein, Fahrzeugbrief, Übereinstimmungsbescheinigung (CoC) und Abmeldebescheinigung sind jetzt **Fahrzeugpapiere**, die **Art** sagt, was es ist. Zulassungsbescheinigungen ziehen mit allen Werten und Dokumenten um. Die technischen Daten erscheinen nur, wo es sie gibt.
- Die Ansicht **Fahrzeugscheine und -briefe** steht in neuen Ablagen unter Fahrzeugpapiere.

## 2.17.0

- **Standardbriefe sicher erkannt** (dms#2331): Ablago ab 0.357.0 erkennt den Fahrzeugschein (Zulassungsbescheinigung Teil I), wenn der Text gut lesbar ist als *sicher* – auch beim ersten Brief ohne passende Mappe. Ältere Ablago arbeiten wie bisher.

## 2.16.1

- **Ohne eigene Beispiel-Mappen** (dms-registry #328): Zum Ausprobieren gibt es die Demo-Daten unter **Werkbank → Demo-Daten**, mit stimmigen Unterlagen zu ganzen Personas. Schon angelegte Beispiel-Mappen bleiben.

## 2.16.0

- **Nächste SP springt nicht mehr weg** (dms-registry #365): „Nächste Sicherheitsprüfung“ steht wie „Nächste HU“ als Monat und Jahr und ist zu sehen, wenn das Fahrzeug laut Bericht über 7,5 t wiegt oder der Bericht eine Sicherheitsprüfung ist – nicht mehr nur bei Art „Sicherheitsprüfung“. So verschwindet der Termin nicht, wenn der KBA-Abruf die Art auf „Hauptuntersuchung“ setzt. Erkannt wird er an „Nächste SP“.

## 2.15.2

- **Fahrzeugpapiere und Hauptuntersuchung erkennen** (dms-registry #337): „Woran man sie erkennt“ nennt vorn EG-Übereinstimmungsbescheinigung, Abmeldebescheinigung und „Bescheinigung über die Außerbetriebsetzung“ bzw. Gasanlagenprüfung und „Prüfprotokoll über eine Sicherheitsprüfung“. Ganz wirksam mit dem nächsten Ablago-Release nach 0.354.0.

## 2.15.1

- **Quellen der Auswahllisten** (dms-registry #280): `quellen.yaml` nennt die XKfz-Codelisten mit ihrer Version. Gibt es im XRepository eine neue, meldet die Registry das von selbst. Im Paket ändert sich sonst nichts.

## 2.15.0

- **Mehr aus dem Dokument gefüllt** (dms-registry #336): Am Fahrzeug Fahrzeug-Identnummer, Kennzeichen (auch mit Leerzeichen wie „AF-MW 714“, ab Ablago 0.355), Erstzulassung und „HU fällig“ hinter den Wörtern aus Fahrzeugschein und Prüfbericht.
- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Standesamt“ statt „Standesamt, Gericht oder Pfarramt“) – jetzt ganz.

## 2.14.0

- **Fristen unter „Fristen“** (dms-registry #231): Die Fristen-Ansichten dieses Pakets stehen in neuen Ablagen unter dem Ordner „Fristen“ aus Basis, in einem Ordner mit dem Namen des Pakets. In bestehenden Ablagen bleiben sie, wo sie sind: Ein Update verschiebt keine Ansicht. Braucht Basis 1.13.0 und Ablago 0.341.0.

## 2.13.1

- README leichter lesbar: Versionshinweise und Issue-Nummern aus dem Text genommen, die Geschichte steht hier in den Änderungen. Lkw und Zugmaschine stehen jetzt auch in der Übersicht.

## 2.13.0

- **Hauptuntersuchung:** „Aus Dokument ausfüllen“ erkennt das **Ergebnis** auch, wenn der Bericht es anders schreibt als die Auswahl, etwa „ohne festgestellte Mängel“ oder „ohne erkennbare Mängel“. Erläuterungen wie „Geringe Mängel sind …“ weiter unten auf dem Bericht bestimmen das Ergebnis nicht mehr (#277).
- **Hauptuntersuchung:** **Kilometerstand**, **Nächste HU** und **Nachprüfung bis** werden hinter den üblichen Angaben des Berichts gefunden: „(4) km-Stand“, „(8) Nächste HU“, „bis zum“.
- **Nächste HU** und **HU fällig** brauchen nur Monat und Jahr, so wie auf der Plakette, und zeigen „04/2028“. Schon eingetragene Daten bleiben erhalten.
- Braucht Ablago 0.337.0 (wie bisher).

## 2.12.0

- **Hauptuntersuchung:** Den **Digitalen Untersuchungsbericht** trägt „Aus Dokument ausfüllen“ direkt aus dem QR-Code auf dem HU-Bericht ein (Erkennungsart Code, nur QR-Codes mit einem Link zu kba-online.de/dub). Dafür braucht es das Paket **Barcodes** und Ablago 0.337.0 (#301).

## 2.11.1

- **Hauptuntersuchung:** Der **Digitale Untersuchungsbericht** ist eine Internetseite (Link anklickbar, neue Werte geprüft), eindeutig – derselbe Link gehört nur zu einem Bericht, leer bleibt erlaubt – und hilft beim Wiederfinden der HU in Dokumenten (#299).

## 2.11.0

- **Fahrzeug:** Die **Fahrzeug-Identnummer** ist eindeutig – dieselbe FIN gibt es nur an einem Fahrzeug (leer bleibt erlaubt). Das **Kennzeichen** ist es nicht mehr: Ein Wunschkennzeichen zieht beim Fahrzeugwechsel mit, das alte Fahrzeug außer Betrieb behält es in seiner Mappe.

## 2.10.3

- Hilfe zum Feld *Digitaler Untersuchungsbericht* korrigiert: Der Link ist laut KBA zum Weitergeben gedacht (z. B. beim Verkauf), kein Geheimnis.

## 2.10.2

- **Fahrzeug:** Das Register „Rechnungen“ entfällt. Rechnungen, die das Fahrzeug betreffen, stehen unter „Verknüpfungen“ wie Hauptuntersuchungen, Papiere und Rückrufe. Bei bestehenden Installationen bleibt das Register, bis du es unter Werkbank → Mappentypen → Fahrzeug → Register entfernst.

## 2.10.1

- **Ansichten:** „Fahrzeuge“ zeigt jetzt alle Mappen des Pakets (Fahrzeuge, Hauptuntersuchungen, Papiere, Gutachten, Rückrufe) wie bei Haus und Gesundheit. Die Fahrzeuge selbst stehen darunter in der neuen Ansicht **„Aktuelle Fahrzeuge“** (ohne die außer Betrieb).

## 2.10.0

- **Hauptuntersuchung mit den Angaben des Digitalen Untersuchungsberichts** (dms-registry #278, XKfz 6.1): Art der Untersuchung (Hauptuntersuchung oder Sicherheitsprüfung), Untersuchung (Erst- oder Nachuntersuchung), Prüfplakette zugeteilt, Wiedervorführung angeordnet, nächste Sicherheitsprüfung, Kosten und der Link aus dem QR-Code. Neues Register „Fahrzeugdaten laut Bericht“ mit HSN, TSN und zulässiger Gesamtmasse.
- „Mängel“ heißt jetzt „Mängel und Hinweise“. Beim Ergebnis kommt „unmittelbare Verkehrsgefährdung“ dazu.
- **Automatisierung** *Fahrzeugdaten aus dem Prüfbericht übernehmen* (vorausgewählt): HSN, TSN und Gesamtmasse kommen ans Fahrzeug, nur in leere Felder.
- Den Abruf beim KBA bringt die Ergänzung **Fahrzeuge: Abruf beim KBA** (`fahrzeuge.kba`).

## 2.9.0

- **Neue Mappentypen** (dms-registry #279): *Gutachten / Abnahme* (Vollgutachten, Änderungsabnahme, Oldtimer-Gutachten, ABE, Teilegutachten, Art nach der amtlichen Liste), *Zulassungsbescheinigung* (Teil I und II, jede Ausgabe einzeln mit Anlass und „ersetzt“), *Fahrzeugpapiere* (CoC, Abmeldebescheinigung, alte Papiere) und *Rückruf*. Alle stehen am Fahrzeug unter „Verknüpfungen“.
- **Technische Daten am Fahrzeug:** neues Register mit HSN/TSN, Typgenehmigung, Hubraum, Kraftstoff, Emissionsklasse, CO₂, zulässiger Gesamtmasse, Anhänge- und Stützlast, Reifengrößen und Feinstaubplakette. Art um Lkw und Zugmaschine ergänzt.
- **Automatisierungen:** *Zulassungsbescheinigung ans Fahrzeug übernehmen* (nur leere Felder, nächste HU nur wenn später; vorausgewählt), *Abmeldung am Fahrzeug nachtragen* (vorausgewählt), *Rückruf durchführen*.
- **Ansichten** *Zulassungsbescheinigungen*, *Gutachten / Abnahmen*, *Fahrzeugpapiere*, *Offene Rückrufe*; drei neue Gruppen gleichbedeutender Wörter; drei Beispiele mit erfundenen Nummern. README mit Quellen (XKfz 6.1).

## 2.8.0

- **„Woran man ihn erkennt“ kürzer** (dms-registry #267): je Mappentyp vier bis sechs Wörter, die fast jedes Dokument dieses Typs enthält, statt langer Listen. Lange Listen sprachen bei Ablago oft gegen den richtigen Typ, weil jedes Dokument nur wenige ihrer Wörter enthält. Ein Update übernimmt den Text, solange ihr ihn nicht selbst geändert habt.
- **Aus dem Dokument gefüllt:** Ergebnis der Hauptuntersuchung – steht der Wert wörtlich im Dokument, schlägt Ablago ihn vor.

## 2.7.0

- **Erkennungswörter** für die Vertragsarten Pkw-Kaufvertrag und Leasing (dms-registry #271). Braucht Verträge ab 1.12.0.

## 2.6.0

- **Nächste HU ans Fahrzeug** (dms-registry #227): Neue Automatisierung „Nächste HU ans Fahrzeug übernehmen“ – trägt „Nächste HU“ aus dem Prüfbericht als „HU fällig“ am Fahrzeug ein, nur wenn das Datum später ist. Beim Installieren vorausgewählt. Braucht Ablago ab 0.323.0 (dms #1557).

## 2.5.1

- Wege in der Werkbank aktualisiert: *Werkbank → Pakete → Text aus PDF und Texterkennung* bzw. *→ Archivfassung (PDF/A)* (dms-registry #262).

## 2.5.0

- **„Woran man ihn erkennt“** für jeden Mappentyp, Deutsch und Englisch (dms-registry #254): Was auf dem Papier steht – Überschriften, Begriffe, Nummern. Hilft Ablago beim Vorschlag „Wohin gehört das?“. Ein Update setzt den Text, solange ihr ihn nicht selbst geändert habt.

## 2.4.0

- **Sprechendere Titel** (dms-registry #256, Thomas 24.11.2026): Hauptuntersuchung (Monat/Jahr, Ergebnis). Lange Namen werden auf 25 Zeichen gekürzt. Gilt für neue Installationen – Ablago übernimmt eine geänderte Titel-Vorlage beim Update nicht.

## 2.3.0

- **Neuer Mappentyp „Hauptuntersuchung“** (dms-registry #227): der Prüfbericht mit Prüfstelle, Bericht-Nr., Kilometerstand, Ergebnis, Mängeln und nächster HU. „Nachprüfung bis“ erscheint nur bei erheblichen oder gefährlichen Mängeln; die Automatisierung „Nachprüfung der HU“ erinnert eine Woche vorher. Am Fahrzeug stehen die Hauptuntersuchungen unter „Verknüpfungen“. Dazu eine Ansicht und ein Beispiel zum Familienauto. „HU fällig“ am Fahrzeug trägst du vorerst noch selbst ein – eine Automatisierung übernimmt das, sobald Ablago es kann.
- **An- und Abmeldung am Fahrzeug:** Status (zugelassen, vorübergehend abgemeldet, außer Betrieb), zugelassen seit, abgemeldet am, Saisonkennzeichen und Zulassungsstelle. Fahrzeuge außer Betrieb fallen aus „Fahrzeuge“ und „HU fällig“. Neue Fahrzeuge starten als „zugelassen“; bei vorhandenen setzt du den Status einmal selbst, sonst fehlen sie in den Ansichten.
- **Tipp:** Beim Abmelden oder Verkaufen an die Kfz-Versicherung denken. Braucht Ablago 0.293.2.

## 2.2.1

- **Mehrzahl** für die Mappentypen (dms-registry #223): Listen zeigen jetzt z. B. „12 Fahrzeuge“ statt „12 × Fahrzeug“ (ab Ablago 0.302.0, ältere ignorieren es). Ein Update setzt die Mehrzahl nur, wo du noch keine eingetragen hast.
- **Treffendere Symbole** der Ansichten aus den 259 Symbolen von Ablago 0.304 (dms-registry #230): „HU fällig“ mit Kalender und Uhr wie alle Fristen. Ältere Ablago-Versionen zeigen ein neues Symbol einfach nicht.

## 2.2.0

- Ansichten: *Fahrzeuge* mit Symbol, darunter nur noch *HU fällig*. *Alle Fahrzeuge* (doppelt) und *Rechnungen zu Fahrzeugen* (stehen am Fahrzeug unter *Rechnungen*) entfallen. Ein Update nimmt keine Ansichten weg: In bestehenden Ablagen bleiben weggefallene Ansichten stehen, bis du sie löschst (Thomas, 20.11.2026).

## 2.1.0

- **Rechnungen kommen aus dem Paket Rechnungen und Bestellungen** (dms-registry #208), dem Nachfolger des Pakets Rechnungen. Register, Ansichten und Verweise zeigen auf dessen Rechnung. Einen Umzug aus dem alten Paket gibt es nicht (nur eine Installation, die neu aufgebaut wird). Braucht **Ablago 0.248.0**.

## 2.0.1

- Vorlage *Kaufvertrag Gebrauchtwagen*: Ablagos Briefsatz kennt keine Tabellen und keine Kästchen-Zeichen – die Fahrzeugdaten stehen jetzt Zeile für Zeile, Ankreuzfelder als „[ ]“, Lücken als Punkte.

## 2.0.0

- **Breaking Change – Werkstattrechnung zieht ins Paket Rechnungen** (dms-registry #163): Fahrzeuge bringt den Mappentyp *Werkstattrechnung* nicht mehr mit. Rechnungen zum Fahrzeug legst du als **Rechnung** aus dem Paket Rechnungen ab und wählst unter *Betrifft* das Fahrzeug; Kilometerstand und Arbeiten stehen dort im Abschnitt *Fahrzeug*. Bestehende Werkstattrechnungen ziehen beim Installieren bzw. Aktualisieren von **Rechnungen 1.1.0** dorthin um, mit allen Werten und Dokumenten (Ablago 0.243.0, „Umbau“). Deshalb erst Verträge, dann Rechnungen, dann dieses Update.
- **Versicherung** und **Finanzierung/Leasing** am Fahrzeug zeigen auf einen **Vertrag** aus dem Paket Verträge (bisher Versicherung bzw. Vertrag aus Haushalt). In einer bestehenden Ablage zeigen die Felder nach dem Umzug durch Verträge 1.1.0 von selbst dorthin.
- Das Register am Fahrzeug heißt jetzt *Rechnungen* und zeigt alle Rechnungen mit *Betrifft* = dieses Fahrzeug (in einer bestehenden Ablage behält es seinen Namen). Die Ansicht *Werkstattrechnungen* heißt *Rechnungen zu Fahrzeugen*.
- In einer bestehenden Ablage bleiben die bisherigen Ansichten; nach dem Umzug zeigen *Fahrzeuge* und *Werkstattrechnungen* dort **alle** Rechnungen. Setz bei *Werkstattrechnungen* die Bedingung „Betrifft zeigt auf eine Mappe vom Typ Fahrzeug“ und nimm die Rechnung aus *Fahrzeuge* heraus.
- Neu: Vertragsarten **Pkw-Kaufvertrag** (mit einer schlichten Vorlage „Kaufvertrag Gebrauchtwagen“, die Fahrzeugdaten, Käufer, Verkäufer und Preis aus dem Vertrag einsetzt) und **Leasing** für das Paket Verträge.
- Beispiele: die Kfz-Versicherung ist jetzt ein Vertrag, die zwei Werkstattrechnungen sind Rechnungen. Der Halter „Tom“ entfällt (Haushalt ist keine Abhängigkeit mehr).
- Kurzanleitung „So nutzt du es“ (dms-registry #164).
- Hängt jetzt ab von **Basis 1.7.0, Verträge 1.1.0 und Rechnungen 1.1.0** statt Haushalt; braucht Ablago 0.243.0.

## 1.5.1

- Das Feld **Verbleib Originaldokumente** verweist auf den Ablageort aus dem Paket **Basis** (`basis:ablageort` statt `dms:ablageort`, dms-registry #138, Ablago #883). Braucht Basis ab 1.6.0 und Ablago ab 0.212.0. In einer bestehenden Ablage ändert sich nichts: Basis übernimmt den bisherigen Ablageort mit allen Orten, das Feld zeigt weiter darauf.

## 1.5.0

- Neu: **englische Beschriftungen** für Mappentypen, Felder, Auswahlwerte, Register und Ansichten (`beschriftungen.en`, Registry #116 und #135). Ablago ab 0.200.0 zeigt sie, wenn jemand Englisch gewählt hat; ein Update ergänzt sie an installierten Mappentypen, ohne eigene Beschriftungen zu überschreiben. Ältere Ablago-Versionen übergehen sie – dafür braucht es kein höheres `dms`. Gespeicherte Werte ändern sich nicht.

## 1.4.0

- Neu: **vorgefertigte Automatisierungen** für jede Frist (1). Seit Ablago 0.177.0 erinnert ein Datumsfeld nicht mehr selbst – die Automatisierung „Datum erreicht“ tut es, Vorlaufzeit, Empfänger und Text stellst du selbst ein. Beim Installieren fragt Ablago, welche gleich eingeschaltet werden (Vorgabe: alle); bei einem Update ersetzt die mitgelieferte die übernommene Erinnerung, solange du sie nicht geändert hast.
- Neu am Fahrzeug: Feld **Verantwortlich** (Verweis auf einen Benutzer) – an ihn geht die HU-Erinnerung. Der Halter bleibt eine Person und kann jemand ohne Konto sein.
- Braucht Ablago ab 0.177.0.

## 1.3.1

- Texte: Das Programm heißt jetzt **Ablago** (dms-registry #111). Inhalt, Rechte und Verhalten sind unverändert.

## 1.3.0

- Neu: **gleichbedeutende Wörter** für die Suche – wer „Kfz“ sucht, findet auch „Auto“ und „PKW“; dazu HU/TÜV, Fahrzeugbrief und Fahrzeugschein mit ihren amtlichen Namen, Werkstatt- und Reparaturrechnung.
- Braucht DMS ab 0.127.0 (Wortlisten).

## 1.2.0

- **Grenzen** (dms-registry #55, DMS #535): Die **Erstzulassung** darf nicht in der Zukunft liegen. „HU fällig“ bleibt ohne Grenze.
- Braucht DMS ab 0.121.0. Gespeicherte Angaben bleiben gültig; das Update übernimmt die Grenze nur, wenn du am Feld nichts davon eingestellt hast.

## 1.1.0

- **Halter als Verweis auf eine Person** (dms-registry #52, DMS #534): Am Fahrzeug ist der **Halter** jetzt ein Verweis auf eine **Person** aus dem Paket Basis (Verweisart Bezug: Wer eine Person löscht, löscht damit nicht das Auto). An der Person siehst du unter *Verknüpfungen* ihre Fahrzeuge.
  - **Update:** Das bisherige Textfeld *Halter* bleibt mit allen Werten; das Verweisfeld kommt dazu. Unter **Werkbank → Pakete → Fahrzeuge → Text in Verweise umwandeln** schlägt das DMS je Name eine vorhandene Person vor oder legt eine neue an – erst nach deiner Vorschau, rückgängig zu machen. Updates ändern nichts heimlich.
  - Das Beispiel-Familienauto verweist auf Tom Muster aus den Beispielen von Haushalt.
- Braucht DMS ab 0.120.0, Basis ab 1.1.0 (Person) und Haushalt ab 1.1.0.

## 1.0.3

- **Erkennung** (dms-registry #49, DMS #336/#391): **Kennzeichen** und **Fahrzeug-Identnummer** sind „für die Erkennung“ markiert – Post mit einer davon (Kfz-Steuer, Versicherung, Werkstatt) gehört zu diesem Fahrzeug. Bei der Werkstattrechnung füllt „Aus Dokument ausfüllen“ Werkstatt, Datum und Betrag.
- Behoben: Der Hilfetext der Fahrzeug-Identnummer war nach „ohne I“ abgeschnitten (Komma in YAML ohne Anführungszeichen); er gilt für Neuinstallationen.
- Braucht DMS ab 0.113.0. Das Update übernimmt die Markierung nur an Feldern, an denen du nichts zur Erkennung eingestellt hast.

## 1.0.2

- Lizenz: ab dieser Version **Apache-2.0** (vorher MIT), wie alle Pakete von motom001. Inhalt unverändert.

## 1.0.1

- Beispiele zeigen jetzt aufeinander: Werkstattrechnungen → Familienauto, Familienauto → Kfz-Versicherung aus Haushalt.
- Braucht DMS ab 0.79.0 (Verweise zwischen Beispielen).

## 1.0.0

- Erste Fassung.

# Änderungen

## 1.6.5

- **Erinnerungen sind vorausgewählt** (dms-registry #452): Impfung auffrischen, nächster Termin, Verordnung und Therapie. Wer das Paket schon hat, behält seine Einstellung.

## 1.6.4

- **Mehr Dokumente richtig erkannt** (dms-registry #416): Krankschreibung, Medikationsplan, Behandlungsplan und Impfbescheinigung, auch vom Handyfoto. „Woran man ihn erkennt“ nennt jetzt die Namen, die auf den Dokumenten stehen.

## 1.6.3

- **„Wichtige Befunde“ zeigt nur die wichtigen** (dms-registry #407): Die Bedingung der Ansicht passte nicht zum Feld „Wichtig“, deshalb standen dort alle Befunde. Ein Update berichtigt die Ansicht, solange du sie nicht selbst geändert hast.

## 1.6.2

- **Heil- und Kostenplan erkannt** (dms-registry #391): zählt jetzt als Beleg für einen Behandlungsfall.

## 1.6.1

- **Ohne eigene Beispiel-Mappen** (dms-registry #328): Zum Ausprobieren gibt es die Demo-Daten unter **Werkbank → Demo-Daten**, mit stimmigen Unterlagen zu ganzen Personas. Schon angelegte Beispiel-Mappen bleiben.

## 1.6.0

- **Im Notfall** (dms-registry #372): Organspende- und Notfallausweis erscheinen auf der Seite „Im Notfall“ an der Person, mit Ort des Originals. Neues Beispiel: Toms Organspendeausweis in der Geldbörse. Braucht Ablago 0.355.0.

## 1.5.1

- **Gesundheitspass, Impfung und Befund erkennen** (dms-registry #337): „Woran man ihn erkennt“ nennt vorn die Arten solcher Schreiben – Impfpass, Impfausweis, Impfbuch, Untersuchungsheft, Bonusheft, Brillenpass, Organspende- und Blutspendeausweis; Impfbescheinigung und „Bestätigung über eine Schutzimpfung“; Befundbericht, Laborbefund, Entlassungsbrief. Ganz wirksam mit dem nächsten Ablago-Release nach 0.354.0.

## 1.5.0

- **Verordnungen an der Therapie** (dms-registry #324): Unter „Verordnungen“ hält die Therapie jede Verordnung mit verordnender Praxis, Datum, Anzahl der Behandlungen und den Terminen fest – so, wie sie auf Verordnung und Heilmittelrechnung stehen. Eine Verordnung gehört immer zu ihrer Therapie und erscheint nur dort.
- **Therapienummer:** Steht auf jeder Rechnung („Therapie 2026-0815 für …“). Ablago findet die Therapie darüber in Rechnungen wieder und schlägt sie unter „Gehört zu“ vor; „Aus Dokument ausfüllen“ liest sie aus dem Dokument.
- **Wiederkehrende Therapien:** „Turnus (Monate)“ und „Nächste fällig“ wie bei der Wartung im Paket Haus. Die neue Automatisierung „Therapie bald fällig“ erinnert 30 Tage vorher, einen Termin zu vereinbaren. „Nächste fällig“ trägst du nach jeder Runde selbst ein – Ablago rechnet es (noch) nicht aus.
- Beispiel: Toms Krankengymnastik mit Therapienummer, Turnus und einer Verordnung der Hausarztpraxis.

## 1.4.0

- **Arbeitsunfähigkeit aus dem Dokument** (dms-registry #336, dms#2009): „Von“ hinter „arbeitsunfähig seit“, „Bis“ hinter „voraussichtlich arbeitsunfähig bis einschließlich“, dazu Erst- oder Folgebescheinigung (ab Ablago 0.355 zählt das angekreuzte Kästchen).
- **Mehr aus dem Dokument gefüllt:** Art des Befunds („Laborbefund“, „Röntgen“, „Entlassungsbericht“) und Einheiten einer Verordnung („Krankengymnastik (KG) 6“).
- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Standesamt“ statt „Standesamt, Gericht oder Pfarramt“) – jetzt ganz.

## 1.3.1

- README: Rechnungen *gehören zu* einem Behandlungsfall oder einer Therapie (Rechnungen und Bestellungen ab 1.8.0, dms-registry #296), statt ihn zu *betreffen*.

## 1.3.0

- **„Woran man ihn erkennt“ kürzer** (dms-registry #267): je Mappentyp vier bis sechs Wörter, die fast jedes Dokument dieses Typs enthält, statt langer Listen. Lange Listen sprachen bei Ablago oft gegen den richtigen Typ, weil jedes Dokument nur wenige ihrer Wörter enthält. Ein Update übernimmt den Text, solange ihr ihn nicht selbst geändert habt.
- **Aus dem Dokument gefüllt:** „Gegen“ bei der Impfung – steht der Wert wörtlich im Dokument, schlägt Ablago ihn vor.

## 1.2.0

- **„Woran man ihn erkennt“** für jeden Mappentyp, Deutsch und Englisch (dms-registry #254): Was auf dem Papier steht – Überschriften, Begriffe, Nummern. Hilft Ablago beim Vorschlag „Wohin gehört das?“. Ein Update setzt den Text, solange ihr ihn nicht selbst geändert habt. Therapie, Impfung und Gesundheitspass lesen Art und Daten aus dem Dokument.

## 1.1.0

- **Sprechendere Titel** (dms-registry #256, Thomas 24.11.2026): Therapie (mit Beginn). Lange Namen werden auf 25 Zeichen gekürzt. Gilt für neue Installationen – Ablago übernimmt eine geänderte Titel-Vorlage beim Update nicht.

## 1.0.0

- Erste Fassung (dms-registry #226): **Behandlungsfall** mit Register „Verlauf“, **Arztbrief & Befund** (mit „wichtig“), **Therapie**, **Arbeitsunfähigkeit**, **Medikamentenplan**, **Gesundheitspass** und **Impfung** – Deutsch und Englisch, mit Ansichten (inkl. „Wichtige Befunde“), drei Automatisierungen, Wortlisten und Beispielen der Familie Muster.
- Ersetzt „Gesundheit“ aus Haushalt (bis 4.x). Einen Umzug gibt es nicht.
- Noch ohne mitgelieferte Berechtigungen: Das README zeigt, wie du sie einrichtest.

# Änderungen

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

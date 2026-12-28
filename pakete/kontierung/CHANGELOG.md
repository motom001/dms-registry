# Änderungen

## 1.3.0

- **Ein Register für alle Verknüpfungen** (dms-registry #460): Organisationseinheit und Kostenstelle haben jetzt ein Register „Verknüpfungen“ mit allem, was dazugehört, nach Art geordnet. Neue Mappen legst du dort an. „Untereinheiten“, „Kostenstellen“ und „Untergeordnete Kostenstellen“ entfallen.
- Das Update entfernt die alten Register, solange du sie nicht geändert hast. Die Verknüpfungen selbst bleiben. Braucht Ablago 0.359.0.

## 1.2.1

- **Hilfetexte vollständig:** Texte mit Komma standen nur bis zum ersten Komma da (z. B. „Standesamt“ statt „Standesamt, Gericht oder Pfarramt“) – jetzt ganz.

## 1.2.0

- **Nicht aus Post** (dms-registry #254): Organisationseinheit, Kostenstelle, Kostenträger, Sachkonto und Steuerschlüssel sind Stammdaten – die Erkennung bietet sie für neue Post nicht mehr an.

## 1.1.1

- **Mehrzahl** für die Mappentypen (dms-registry #223): Listen zeigen jetzt z. B. „12 Kostenstellen“ statt „12 × Kostenstelle“ (ab Ablago 0.302.0, ältere ignorieren es). Ein Update setzt die Mehrzahl nur, wo du noch keine eingetragen hast.
- **Treffendere Symbole** der Ansichten aus den 259 Symbolen von Ablago 0.304 (dms-registry #230): Kostenstellen (Fabrik), Kostenträger (Kisten), Sachkonten (Buch), Organisationseinheiten (Netz). Ältere Ablago-Versionen zeigen ein neues Symbol einfach nicht.

## 1.1.0

- Ansichten mit Symbolen. Ein Update nimmt keine Ansichten weg: In bestehenden Ablagen bleiben weggefallene Ansichten stehen, bis du sie löschst (Thomas, 20.11.2026).

## 1.0.1

- Texte: Die Felder an der Rechnung bringt jetzt das Paket **Rechnungen und Bestellungen** mit (Nachfolger des Pakets Rechnungen); den Steuerschlüssel gibt es dort an Position und Steuerzeile.

## 1.0.0

- Erste Fassung (dms-registry #213): Organisationseinheit, Kostenstelle, Kostenträger, Sachkonto und Steuerschlüssel; Steuerschlüssel für 19 %, 7 % und 0 % als Vorgaben. Braucht **Ablago 0.236.0** und **Basis 1.7.0**.

#!/usr/bin/env python3
"""Erzeugt das Trennblatt und das Anlagen-Trennblatt zum Ausdrucken (PDF, A4) – nur mit der Standardbibliothek.

    python3 vorlage/trennblatt.py                                    # vorlage/trennblatt.pdf mit ABLAGO-TRENNEN
    python3 vorlage/trennblatt.py --anlage                           # vorlage/anlagen-trennblatt.pdf mit ABLAGO-ANLAGE
    python3 vorlage/trennblatt.py --text MEIN-CODE ziel.pdf          # eigener Barcode-Inhalt (Einstellung in Ablago anpassen)
    python3 vorlage/trennblatt.py --anlage --text MEINE-ANLAGE ziel.pdf
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf import A4, MM, Seite, code128_breite, schreibe  # noqa: E402

STANDARD = 'ABLAGO-TRENNEN'
STANDARD_ANLAGE = 'ABLAGO-ANLAGE'
MODUL = 0.6 * MM      # Modulbreite: liest sich schon ab 150 dpi sicher
HOEHE = 28 * MM       # hohe Striche: auch ein schief eingezogenes Blatt kreuzt jede Abtastzeile alle Striche


def _blatt(text: str, titel: str, unter: str, zeilen: list[tuple[str, bool]], anlage: bool) -> Seite:
    s = Seite()
    b, h = A4
    links = 25 * MM
    if anlage:
        # gestreifter Rand oben: im Papierstapel vom Trennblatt (durchgehend schwarz) zu unterscheiden
        breite = b / 14
        for i in range(0, 14, 2):
            s.rechteck(i * breite, h - 14 * MM, breite, 14 * MM)
    else:
        s.rechteck(0, h - 14 * MM, b, 14 * MM)                 # schwarzer Rand oben: im Papierstapel gut zu sehen
    s.text(links, h - 42 * MM, 40, titel, fett=True)
    s.text(links, h - 52 * MM, 13, unter)
    breite = code128_breite(text, MODUL)
    x = (b - breite) / 2
    for y in (h - 100 * MM, 52 * MM):
        s.barcode(x, y, text, MODUL, HOEHE)
        s.text(x, y - 6 * MM, 10, text, grau=0.35)
    y = h - 128 * MM
    for t, fett in zeilen:
        if t:
            s.text(links, y, 12 if fett else 10.5, t, fett=fett, grau=0 if fett else 0.15)
        y -= 6.2 * MM
    name = 'Anlagen-Trennblatt' if anlage else 'Trennblatt'
    s.text(links, 18 * MM, 8, f'Barcode (Code 128): {text}  ·  {name} für das Paket „Trennblatt“ in Ablago', grau=0.45)
    return s


def trennblatt(text: str = STANDARD) -> Seite:
    return _blatt(text, 'TRENNBLATT', 'Hier beginnt ein neuer Brief.', [
        ('So geht’s', True),
        ('1. Lege ein Trennblatt zwischen je zwei Briefe (vor den ersten brauchst du keins).', False),
        ('2. Scanne den ganzen Stapel auf einmal – er kommt als eine Post in Ablago.', False),
        ('3. Das Paket „Trennblatt“ teilt den Scan an jedem Trennblatt in eigene Posts', False),
        ('    und lässt die Trennblätter weg (auch eine leere Rückseite beim beidseitigen Scan).', False),
        ('', False),
        ('Anlagen: Lege vor jede Anlage eines Briefs ein Anlagen-Trennblatt (gestreifter Rand).', False),
        ('Archivnummer: Klebst du einen Archivnummer-Aufkleber von Ablago auf einen Brief,', False),
        ('bekommt dessen Post diese Nummer gleich mit.', False),
        ('', False),
        ('Drucken mit 100 % (nicht „an Seite anpassen“). Das Blatt kannst du immer wieder verwenden.', False),
    ], anlage=False)


def anlagen_trennblatt(text: str = STANDARD_ANLAGE) -> Seite:
    return _blatt(text, 'ANLAGE', 'Hier beginnt eine Anlage zum Brief davor.', [
        ('So geht’s', True),
        ('1. Lege ein Anlagen-Trennblatt vor jede Anlage eines Briefs – zum Beispiel', False),
        ('    Rechnung · Anlagen-Trennblatt · Prüfbericht · Anlagen-Trennblatt · Teileliste.', False),
        ('2. Zwischen zwei Briefe gehört weiter ein normales Trennblatt (schwarzer Rand).', False),
        ('3. Das Paket „Trennblatt“ macht daraus einen Brief mit Anlage 1, 2, 3 …', False),
        ('    und lässt die Anlagen-Trennblätter weg (auch eine leere Rückseite).', False),
        ('', False),
        ('Nie als erstes Blatt: Ohne Brief davor zählt es wie ein normales Trennblatt,', False),
        ('und die Post bekommt einen Hinweis.', False),
        ('', False),
        ('Drucken mit 100 % (nicht „an Seite anpassen“). Das Blatt kannst du immer wieder verwenden.', False),
    ], anlage=True)


def main():
    hier = Path(__file__).resolve().parent
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--anlage', action='store_true', help='Anlagen-Trennblatt statt Trennblatt')
    a.add_argument('--text', help=f'Inhalt des Barcodes (Standard {STANDARD} bzw. mit --anlage {STANDARD_ANLAGE})')
    a.add_argument('ziel', nargs='?')
    args = a.parse_args()
    if args.anlage:
        seite, titel, ziel = anlagen_trennblatt(args.text or STANDARD_ANLAGE), 'Anlagen-Trennblatt', hier / 'anlagen-trennblatt.pdf'
    else:
        seite, titel, ziel = trennblatt(args.text or STANDARD), 'Trennblatt', hier / 'trennblatt.pdf'
    ziel = Path(args.ziel or ziel)
    ziel.write_bytes(schreibe([seite], titel))
    print(ziel)


if __name__ == '__main__':
    main()

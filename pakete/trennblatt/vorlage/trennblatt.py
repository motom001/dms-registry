#!/usr/bin/env python3
"""Erzeugt das Trennblatt und das Anlagen-Trennblatt zum Ausdrucken (PDF, A4) – nur mit der Standardbibliothek.

    python3 vorlage/trennblatt.py                                    # vorlage/trennblatt.pdf mit ABLAGO-TRENNEN
    python3 vorlage/trennblatt.py --anlage                           # vorlage/anlagen-trennblatt.pdf mit ABLAGO-ANLAGE
    python3 vorlage/trennblatt.py --text MEIN-CODE ziel.pdf          # eigener Barcode-Inhalt (Einstellung in Ablago anpassen)
    python3 vorlage/trennblatt.py --anlage --text MEINE-ANLAGE ziel.pdf
    python3 vorlage/trennblatt.py --sprache en ziel.pdf              # englischer Text

Am einfachsten druckst du beide Blätter in Ablago: Paket Trennblatt → Einstellungen → Trennblätter drucken.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf import A4, MM, Seite, code128_breite, schreibe, text_breite  # noqa: E402

STANDARD = 'ABLAGO-TRENNEN'
STANDARD_ANLAGE = 'ABLAGO-ANLAGE'
MODUL = 0.6 * MM      # Modulbreite: liest sich schon ab 150 dpi sicher; lange Barcodes werden schmaler
HOEHE = 28 * MM       # hohe Striche: auch ein schief eingezogenes Blatt kreuzt jede Abtastzeile alle Striche
RUHE = 10             # Ruhezone links und rechts in Modulen
RAND = 25 * MM

# Titel und Text der Blätter – gleich wie code.druckvorlagen in manifest.yaml (tests/pruefen.sh vergleicht).
TEXTE = {
    'de': {
        False: ('Trennblatt', 'Ab hier beginnt in Ablago ein neues Dokument. Mehr dazu: help.ablago.app, Stichwort „Trennblatt“'),
        True: ('ANLAGE', 'Ab hier folgt eine Anlage zum Dokument davor.'),
    },
    'en': {
        False: ('Separator sheet', 'A new document starts here in Ablago. More: help.ablago.app, search for “separator sheet”'),
        True: ('ATTACHMENT', 'An attachment to the previous document starts here.'),
    },
}

# Bildmarke als Strichzeichnung: Kachel, Ablage und Blatt (96 × 96), wie auf dem Blatt aus Ablago.
BILDMARKE = (
    'M 21 0 L 75 0 C 86.6 0 96 9.4 96 21 L 96 75 C 96 86.6 86.6 96 75 96 L 21 96 C 9.4 96 0 86.6 0 75 L 0 21 C 0 9.4 9.4 0 21 0 Z',
    'M 12 60 L 28 60 C 32 68 39 72 48 72 C 57 72 64 68 68 60 L 84 60 L 84 76 C 84 79.3 81.3 82 78 82 L 18 82 C 14.7 82 12 79.3 12 76 Z',
    'M 35.4 59.4 L 29.2 15.6 L 58.5 9.3 L 66.8 48.5 L 62.5 62',
)


def _zeilen(text: str, groesse: float, breite: float) -> list[str]:
    zeilen = ['']
    for wort in text.split():
        mit = f'{zeilen[-1]} {wort}'.strip()
        if zeilen[-1] and text_breite(mit, groesse) > breite:
            zeilen.append(wort)
        else:
            zeilen[-1] = mit
    return zeilen


def _blatt(text: str, anlage: bool, sprache: str) -> Seite:
    """Nur Schwarz auf Weiß und ohne gefüllte Flächen (wenig Toner) – dasselbe Blatt druckt Ablago aus den Einstellungen."""
    s = Seite()
    b, h = A4
    titel, unter = TEXTE[sprache][anlage]
    if anlage:
        # doppelter Rahmen: im Papierstapel vom Trennblatt zu unterscheiden
        for abstand, staerke in ((8 * MM, 3), (11 * MM, 1)):
            s.rahmen(abstand, abstand, b - 2 * abstand, h - 2 * abstand, staerke=staerke)
    for pfad in BILDMARKE:
        s.linie(RAND, h - 24 * MM, 16 * MM / 96, pfad, 3)
    s.text(RAND + 20 * MM, h - 34.5 * MM, 20, 'Ablago', fett=True)
    ruhe = 2 * RUHE
    modul = min(MODUL, (b - 28 * MM) / (code128_breite(text, 1) + ruhe))
    for y in (h - 80 * MM, 34 * MM):
        s.barcode((b - code128_breite(text, modul)) / 2, y, text, modul, HOEHE)
        s.mittig(y - 6 * MM, 11, text)
    innen = b - 2 * RAND
    s.mittig(163 * MM, min(64, 64 * innen / text_breite(titel, 64, fett=True)), titel, fett=True)
    for i, zeile in enumerate(_zeilen(unter, 15, innen)):
        s.mittig((143 - 8 * i) * MM, 15, zeile)
    return s


def trennblatt(text: str = STANDARD, sprache: str = 'de') -> Seite:
    return _blatt(text, False, sprache)


def anlagen_trennblatt(text: str = STANDARD_ANLAGE, sprache: str = 'de') -> Seite:
    return _blatt(text, True, sprache)


def main():
    hier = Path(__file__).resolve().parent
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--anlage', action='store_true', help='Anlagen-Trennblatt statt Trennblatt')
    a.add_argument('--text', help=f'Inhalt des Barcodes (Standard {STANDARD} bzw. mit --anlage {STANDARD_ANLAGE})')
    a.add_argument('--sprache', choices=sorted(TEXTE), default='de', help='Sprache des Blatts (Standard de)')
    a.add_argument('ziel', nargs='?')
    args = a.parse_args()
    if args.anlage:
        seite, titel, ziel = anlagen_trennblatt(args.text or STANDARD_ANLAGE, args.sprache), 'Anlagen-Trennblatt', hier / 'anlagen-trennblatt.pdf'
    else:
        seite, titel, ziel = trennblatt(args.text or STANDARD, args.sprache), 'Trennblatt', hier / 'trennblatt.pdf'
    ziel = Path(args.ziel or ziel)
    ziel.write_bytes(schreibe([seite], titel))
    print(ziel)


if __name__ == '__main__':
    main()

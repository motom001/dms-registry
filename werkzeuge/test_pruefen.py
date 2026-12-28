"""Tests für pruefen.py: Einstellungen und Aktionen im Manifest (#5).

    python3 -m unittest werkzeuge/test_pruefen.py
"""
import io
import json
import re
import shutil, sys, tempfile, unittest, zipfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pruefen  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent

GUELTIG = {
    'sprache': 'rust', 'quelle': 'code/',
    'rechte': {'lesen': ['vorlage:beispiel']},
    'einstellungen': [
        {'abschnitt': 'Allgemein', 'felder': [
            {'schluessel': 'aktiv', 'name': 'Aktiv', 'typ': 'janein', 'standard': True},
            {'schluessel': 'grenze', 'name': 'Grenze', 'typ': 'zahl', 'min': 0, 'max': 10, 'standard': 5},
            {'schluessel': 'ab', 'name': 'Ab', 'typ': 'datum', 'standard': '2027-01-01'},
            {'schluessel': 'sprache', 'name': 'Sprache', 'typ': 'auswahl', 'optionen': ['Deutsch', 'Englisch'], 'standard': 'Deutsch'},
            {'schluessel': 'tage', 'name': 'Tage', 'typ': 'mehrfachauswahl', 'optionen': ['Mo', 'Di'], 'standard': ['Mo']},
            {'schluessel': 'token', 'name': 'Token', 'typ': 'geheim'},
            {'schluessel': 'feld', 'name': 'Feld', 'typ': 'feld', 'mappentyp': 'beispiel'},
            {'schluessel': 'wer', 'name': 'Wer', 'typ': 'benutzer'},
        ]},
        {'liste': 'regeln', 'name': 'Regeln', 'eintrag': 'Regel', 'sortierbar': True, 'felder': [
            {'schluessel': 'text', 'name': 'Text', 'typ': 'text'},
            {'schluessel': 'ziel', 'name': 'Ziel', 'typ': 'mappentyp', 'pflicht': True},
        ]},
    ],
    'aktionen': [{'schluessel': 'anwenden', 'name': 'Anwenden', 'bestaetigen': True}],
}


class Einstellungen(unittest.TestCase):
    def paket(self, code: dict, dms: str | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['code'] = code
            if dms:
                m['dms'] = dms
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'code' / 'main.rs').write_text('fn main() {}\n', encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def mit(self, **aenderung) -> dict:
        import copy
        c = copy.deepcopy(GUELTIG)
        for weg, wert in aenderung.items():
            block, feld, eigenschaft = weg.split('__')
            c['einstellungen'][int(block)]['felder'][int(feld)][eigenschaft] = wert
        return c

    def test_gueltig(self):
        self.assertEqual(self.paket(GUELTIG), [])

    def test_mehrfach_und_ausschluss(self):
        # DMS #658: mehrfach nur bei Verweisen, schliesst_aus auf ein Feld desselben Verweistyps, ab 0.179.0.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['einstellungen'][0]['felder'] += [
            {'schluessel': 'nur', 'name': 'Nur diese', 'typ': 'benutzer', 'mehrfach': True, 'schliesst_aus': 'ohne'},
            {'schluessel': 'ohne', 'name': 'Ohne diese', 'typ': 'benutzer', 'mehrfach': True, 'schliesst_aus': 'nur'},
        ]
        self.assertEqual(self.paket(c, dms='>=0.179.0'), [])
        self.assertTrue(any('erst ab 0.179.0' in f for f in self.paket(c, dms='>=0.178.0')))
        falsch = copy.deepcopy(c)
        falsch['einstellungen'][0]['felder'][-1]['typ'] = 'rolle'
        self.assertTrue(any('schliesst_aus „ohne“ muss ein anderes Feld' in f for f in self.paket(falsch, dms='>=0.179.0')))
        falsch = copy.deepcopy(c)
        falsch['einstellungen'][0]['felder'][0]['mehrfach'] = True
        self.assertTrue(any('mehrfach: true gibt es nur bei' in f for f in self.paket(falsch, dms='>=0.179.0')))

    def test_vorgaben_passen_zum_typ(self):
        self.assertTrue(any('true oder false' in f for f in self.paket(self.mit(**{'0__0__standard': 'ja'}))))
        self.assertTrue(any('zwischen min und max' in f for f in self.paket(self.mit(**{'0__1__standard': 11}))))
        self.assertTrue(any('Datum' in f for f in self.paket(self.mit(**{'0__2__standard': '1.1.2027'}))))
        self.assertTrue(any('nicht in optionen' in f for f in self.paket(self.mit(**{'0__3__standard': 'Französisch'}))))
        self.assertTrue(any('geheim hat keine Vorgabe' in f for f in self.paket(self.mit(**{'0__5__standard': 'abc'}))))
        self.assertTrue(any('keine Vorgabe' in f for f in self.paket(self.mit(**{'0__7__standard': 'x'}))))

    def test_auswahl_braucht_optionen(self):
        c = self.mit()
        del c['einstellungen'][0]['felder'][3]['optionen']
        del c['einstellungen'][0]['felder'][3]['standard']
        self.assertTrue(any('braucht optionen' in f for f in self.paket(c)))

    def test_schluessel_eindeutig(self):
        c = self.mit(**{'0__1__schluessel': 'aktiv'})
        self.assertTrue(any('„aktiv“ doppelt' in f for f in self.paket(c)))
        c = self.mit()
        c['einstellungen'][0]['felder'][0]['schluessel'] = 'regeln'
        self.assertTrue(any('„regeln“ doppelt' in f for f in self.paket(c)))
        c = self.mit()
        c['aktionen'].append({'schluessel': 'anwenden', 'name': 'Noch mal'})
        self.assertTrue(any('code.aktionen' in f for f in self.paket(c)))

    def test_verweise_nur_auf_abhaengigkeiten(self):
        self.assertTrue(any('nicht unter abhaengigkeiten' in f for f in self.paket(self.mit(**{'0__6__mappentyp': 'basis:organisation'}))))
        self.assertTrue(any('gibt es in diesem Paket nicht' in f for f in self.paket(self.mit(**{'0__6__mappentyp': 'gibtsnicht'}))))
        self.assertTrue(any('nur bei typ feld' in f for f in self.paket(self.mit(**{'0__7__mappentyp': 'beispiel'}))))

    def test_verweise_auf_typen_des_dms(self):
        self.assertEqual(self.paket(self.mit(**{'0__6__mappentyp': 'dms:ablageort'})), [])
        self.assertTrue(any('bringt das DMS nicht mit' in f for f in self.paket(self.mit(**{'0__6__mappentyp': 'dms:post'}))))

    def test_rechte_mit_typen_des_dms(self):
        def mit_rechte(lesen: list, schreiben: list | None = None) -> dict:
            import copy
            c = copy.deepcopy(GUELTIG)
            c['rechte'] = {'lesen': lesen, **({'schreiben': schreiben} if schreiben is not None else {})}
            return c
        self.assertEqual(self.paket(mit_rechte(['dms:ablageort', 'dms:rolle'])), [])
        self.assertTrue(any('„dms:brief“ bringt das DMS nicht mit' in f for f in self.paket(mit_rechte(['dms:brief']))))
        self.assertTrue(any('dms:benutzer ist für Pakete nicht erlaubt' in f for f in self.paket(mit_rechte([], ['dms:benutzer']))))
        # dms:post (DMS #435): nur in code.rechte und erst ab DMS 0.94.0.
        post = mit_rechte(['dms:post'], ['dms:post'])
        self.assertTrue(any('erst ab 0.94.0' in f for f in self.paket(post)), 'Vorlage verlangt nur >=0.41.0')
        self.assertEqual(self.paket(post, dms='>=0.94.0'), [])
        self.assertEqual(self.paket(post, dms='^0.95.1'), [])
        self.assertTrue(any('erst ab 0.94.0' in f for f in self.paket(post, dms='>=0.93.9')))

    def test_schnittstelle_vektoren(self):
        # dms:vektoren und volltext.fertig (DMS #442): ab DMS 0.122.0, Vektoren nur mit Recht auf Dokumente.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen', 'schnittstellen': ['dms:vektoren']}
        c['ereignisse'] = ['volltext.fertig']
        self.assertEqual(self.paket(c, dms='>=0.122.0'), [])
        alt = self.paket(c, dms='>=0.121.0')
        self.assertTrue(any('dms:vektoren kennt das DMS erst ab 0.122.0' in f for f in alt), alt)
        self.assertTrue(any('volltext.fertig kennt das DMS erst ab 0.122.0' in f for f in alt), alt)
        c['rechte']['dokumente'] = 'keine'
        self.assertTrue(any('braucht auch code.rechte.dokumente: lesen' in f for f in self.paket(c, dms='>=0.122.0')))
        c['rechte'] = {'dokumente': 'lesen', 'schnittstellen': ['dms:alles']}
        self.assertTrue(any('schnittstellen' in f for f in self.paket(c, dms='>=0.122.0')))

    def test_schnittstelle_erkennen(self):
        # dms:erkennen (DMS #511): ab DMS 0.125.0, ohne weitere Rechte.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'schnittstellen': ['dms:erkennen']}
        self.assertEqual(self.paket(c, dms='>=0.125.0'), [])
        alt = self.paket(c, dms='>=0.124.0')
        self.assertTrue(any('dms:erkennen kennt das DMS erst ab 0.125.0' in f for f in alt), alt)

    def test_schnittstelle_klassifizieren(self):
        # dms:klassifizieren (DMS #939): ab DMS 0.226.0, ohne weitere Rechte.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'schnittstellen': ['dms:klassifizieren']}
        self.assertEqual(self.paket(c, dms='>=0.226.0'), [])
        alt = self.paket(c, dms='>=0.225.0')
        self.assertTrue(any('dms:klassifizieren kennt das DMS erst ab 0.226.0' in f for f in alt), alt)

    def test_schnittstelle_uebersetzen(self):
        # dms:uebersetzen (DMS #732): ab DMS 0.204.0, ohne weitere Rechte.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'schnittstellen': ['dms:uebersetzen']}
        self.assertEqual(self.paket(c, dms='>=0.204.0'), [])
        alt = self.paket(c, dms='>=0.203.0')
        self.assertTrue(any('dms:uebersetzen kennt das DMS erst ab 0.204.0' in f for f in alt), alt)

    def test_schnittstelle_leerseiten(self):
        # dms:leerseiten (DMS #997): ab DMS 0.255.0, nur mit Lesen von Post und ihren Dokumenten.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['dms:post'], 'dokumente': 'lesen', 'schnittstellen': ['dms:leerseiten']}
        self.assertEqual(self.paket(c, dms='>=0.255.0'), [])
        alt = self.paket(c, dms='>=0.254.0')
        self.assertTrue(any('dms:leerseiten kennt das DMS erst ab 0.255.0' in f for f in alt), alt)
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {'lesen': ['dms:post'], 'schnittstellen': ['dms:leerseiten']}
        self.assertTrue(any('dms:leerseiten braucht' in f for f in self.paket(ohne, dms='>=0.255.0')))
        fremd = copy.deepcopy(c)
        fremd['rechte'] = {'lesen': ['basis:person'], 'dokumente': 'lesen', 'schnittstellen': ['dms:leerseiten']}
        self.assertTrue(any('dms:leerseiten braucht' in f for f in self.paket(fremd, dms='>=0.255.0')))

    def test_schnittstelle_anlagen(self):
        # dms:anlagen (DMS #998, Trennblatt #152): ab DMS 0.264.0, nur mit Post lesen und schreiben und Dokumente schreiben.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['dms:post'], 'schreiben': ['dms:post'], 'dokumente': 'schreiben', 'schnittstellen': ['dms:anlagen']}
        self.assertEqual(self.paket(c, dms='>=0.264.0'), [])
        alt = self.paket(c, dms='>=0.263.0')
        self.assertTrue(any('dms:anlagen kennt das DMS erst ab 0.264.0' in f for f in alt), alt)
        for rechte in ({'lesen': ['dms:post'], 'schreiben': ['dms:post'], 'dokumente': 'lesen'},
                       {'lesen': ['dms:post'], 'dokumente': 'schreiben'},
                       {'lesen': ['basis:person'], 'schreiben': ['basis:person'], 'dokumente': 'schreiben'}):
            ohne = copy.deepcopy(c)
            ohne['rechte'] = {**rechte, 'schnittstellen': ['dms:anlagen']}
            self.assertTrue(any('dms:anlagen braucht' in f for f in self.paket(ohne, dms='>=0.264.0')), rechte)

    def test_schnittstelle_nach_aussen(self):
        # dms:nach-aussen (DMS #1564): nur das offizielle Paket nach_aussen, ab DMS 0.355.0.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'schnittstellen': ['dms:nach-aussen']}
        f = self.paket(c, dms='>=0.354.0')
        self.assertTrue(any('dms:nach-aussen kennt Ablago erst ab 0.355.0' in x for x in f), f)
        self.assertTrue(any('gibt es nur im Paket nach_aussen' in x for x in f), f)
        self.assertEqual(pruefen.pruefe_nach_aussen(c, 'nach_aussen'), [])
        self.assertEqual(pruefen.pruefe(pruefen.WURZEL / 'pakete' / 'nach_aussen', None), [])

    def test_schnittstelle_codes(self):
        # dms:codes (DMS #1723, Barcodes #294): ab DMS 0.337.0, nur mit Lesen von Mappen und Dokumenten.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen', 'schnittstellen': ['dms:codes']}
        self.assertEqual(self.paket(c, dms='>=0.337.0'), [])
        alt = self.paket(c, dms='>=0.336.0')
        self.assertTrue(any('dms:codes kennt das DMS erst ab 0.337.0' in f for f in alt), alt)
        for rechte in ({'lesen': ['*'], 'schnittstellen': ['dms:codes']}, {'dokumente': 'lesen', 'schnittstellen': ['dms:codes']}):
            ohne = copy.deepcopy(c)
            ohne['rechte'] = rechte
            self.assertTrue(any('dms:codes braucht' in f for f in self.paket(ohne, dms='>=0.337.0')), rechte)

    def test_schnittstelle_antworten(self):
        # dms:antworten und Einstellung adresse (DMS #444): ab DMS 0.124.0; adresse ohne Vorgabe, nur im Abschnitt, höchstens eine.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'schnittstellen': ['dms:antworten']}
        c['einstellungen'][0]['felder'].append({'schluessel': 'dienst', 'name': 'Dienst-Adresse', 'typ': 'adresse', 'pflicht': True, 'beispiel': 'http://ollama:11434/v1'})
        self.assertEqual(self.paket(c, dms='>=0.124.0'), [])
        alt = self.paket(c, dms='>=0.123.0')
        self.assertTrue(any('dms:antworten kennt das DMS erst ab 0.124.0' in f for f in alt), alt)
        self.assertTrue(any('adresse kennt das DMS erst ab 0.124.0' in f for f in alt), alt)
        c['einstellungen'][0]['felder'][-1]['standard'] = 'https://anbieter.example/v1'
        self.assertTrue(any('adresse hat keine Vorgabe' in f for f in self.paket(c, dms='>=0.124.0')))
        del c['einstellungen'][0]['felder'][-1]['standard']
        c['einstellungen'][0]['felder'].append({'schluessel': 'zweite', 'name': 'Zweite', 'typ': 'adresse'})
        self.assertTrue(any('höchstens eine Einstellung vom Typ adresse' in f for f in self.paket(c, dms='>=0.124.0')))
        c['einstellungen'][0]['felder'].pop()
        c['einstellungen'][1]['felder'].append({'schluessel': 'liste_adresse', 'name': 'L', 'typ': 'adresse'})
        self.assertTrue(any('nur in einem Abschnitt' in f for f in self.paket(c, dms='>=0.124.0')))
        c['einstellungen'][1]['felder'].pop()
        c['einstellungen'][0]['felder'][0]['beispiel'] = 'http://x'
        self.assertTrue(any('beispiel gibt es nur bei typ adresse' in f for f in self.paket(c, dms='>=0.124.0')))

    def test_schnittstelle_texterkennung(self):
        # dms:texterkennung (DMS #458): ab DMS 0.133.0, nur mit dokumente: schreiben.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['*'], 'dokumente': 'schreiben', 'schnittstellen': ['dms:texterkennung']}
        c['ereignisse'] = ['volltext.fertig']
        self.assertEqual(self.paket(c, dms='>=0.133.0'), [])
        alt = self.paket(c, dms='>=0.132.0')
        self.assertTrue(any('dms:texterkennung kennt das DMS erst ab 0.133.0' in f for f in alt), alt)
        c['rechte']['dokumente'] = 'lesen'
        self.assertTrue(any('braucht code.rechte.dokumente: schreiben' in f for f in self.paket(c, dms='>=0.133.0')))

    def test_schnittstelle_umwandeln(self):
        # dms:umwandeln (DMS #577): ab DMS 0.137.0, nur mit code.umwandeln, dem Ereignis datei.umwandeln und Lesen.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen', 'schnittstellen': ['dms:umwandeln']}
        c['ereignisse'] = ['datei.umwandeln']
        c['umwandeln'] = ['image/tiff', 'image/webp']
        self.assertEqual(self.paket(c, dms='>=0.137.0'), [])
        alt = self.paket(c, dms='>=0.136.0')
        self.assertTrue(any('dms:umwandeln kennt das DMS erst ab 0.137.0' in f for f in alt), alt)
        ohne = copy.deepcopy(c)
        del ohne['umwandeln']
        self.assertTrue(any('braucht code.umwandeln' in f for f in self.paket(ohne, dms='>=0.137.0')))
        ohne = copy.deepcopy(c)
        ohne['ereignisse'] = []
        self.assertTrue(any('braucht das Ereignis datei.umwandeln' in f for f in self.paket(ohne, dms='>=0.137.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte']['dokumente'] = 'keine'
        self.assertTrue(any('dms:umwandeln braucht auch code.rechte.dokumente: lesen' in f for f in self.paket(ohne, dms='>=0.137.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen'}
        self.assertTrue(any('code.umwandeln: braucht' in f for f in self.paket(ohne, dms='>=0.137.0')))
        # PDF, JPEG und PNG liest das DMS selbst (Schema).
        kern = copy.deepcopy(c)
        kern['umwandeln'] = ['image/png']
        self.assertTrue(self.paket(kern, dms='>=0.137.0'))
        kern['umwandeln'] = ['TIFF']
        self.assertTrue(self.paket(kern, dms='>=0.137.0'))

    def test_schnittstelle_volltext(self):
        # dms:volltext (DMS #614): ab DMS 0.145.0, nur mit code.volltext, dem Ereignis datei.volltext und Lesen.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen', 'schnittstellen': ['dms:volltext']}
        c['ereignisse'] = ['datei.volltext']
        c['volltext'] = ['message/rfc822', 'text/plain', 'application/octet-stream']
        self.assertEqual(self.paket(c, dms='>=0.145.0'), [])
        alt = self.paket(c, dms='>=0.144.2')
        self.assertTrue(any('dms:volltext kennt das DMS erst ab 0.145.0' in f for f in alt), alt)
        ohne = copy.deepcopy(c)
        del ohne['volltext']
        self.assertTrue(any('braucht code.volltext' in f for f in self.paket(ohne, dms='>=0.145.0')))
        ohne = copy.deepcopy(c)
        ohne['ereignisse'] = []
        self.assertTrue(any('braucht das Ereignis datei.volltext' in f for f in self.paket(ohne, dms='>=0.145.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte']['dokumente'] = 'keine'
        self.assertTrue(any('dms:volltext braucht auch code.rechte.dokumente: lesen' in f for f in self.paket(ohne, dms='>=0.145.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen'}
        self.assertTrue(any('code.volltext: braucht' in f for f in self.paket(ohne, dms='>=0.145.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen'}
        del ohne['volltext']
        self.assertTrue(any('datei.volltext gibt es nur mit' in f for f in self.paket(ohne, dms='>=0.145.0')))
        # PDF, JPEG und PNG liest das DMS selbst (Schema); höchstens 40 Dateitypen.
        kern = copy.deepcopy(c)
        kern['volltext'] = ['application/pdf']
        self.assertTrue(self.paket(kern, dms='>=0.145.0'))
        kern['volltext'] = ['Word']
        self.assertTrue(self.paket(kern, dms='>=0.145.0'))
        kern['volltext'] = [f'application/x-{i}' for i in range(41)]
        self.assertTrue(self.paket(kern, dms='>=0.145.0'))

    def test_schnittstelle_archivfassung(self):
        # dms:archivfassung (DMS #631): ab DMS 0.149.0, nur mit code.archivfassung.typen, dem Ereignis datei.archivfassung
        # und Lesen; PDF, JPEG und PNG erlaubt; auswahl (DMS #660, ab 0.176.0) nennt je Art eine Ja/Nein-Einstellung.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen', 'schnittstellen': ['dms:archivfassung']}
        c['ereignisse'] = ['datei.archivfassung']
        c['archivfassung'] = {'typen': ['application/pdf', 'image/jpeg', 'image/png', 'image/tiff']}
        self.assertEqual(self.paket(c, dms='>=0.149.0'), [])
        alt = self.paket(c, dms='>=0.148.1')
        self.assertTrue(any('dms:archivfassung kennt das DMS erst ab 0.149.0' in f for f in alt), alt)
        ohne = copy.deepcopy(c)
        del ohne['archivfassung']
        self.assertTrue(any('braucht code.archivfassung.typen' in f for f in self.paket(ohne, dms='>=0.149.0')))
        ohne = copy.deepcopy(c)
        ohne['ereignisse'] = []
        self.assertTrue(any('braucht das Ereignis datei.archivfassung' in f for f in self.paket(ohne, dms='>=0.149.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte']['dokumente'] = 'keine'
        self.assertTrue(any('dms:archivfassung braucht auch code.rechte.dokumente: lesen' in f for f in self.paket(ohne, dms='>=0.149.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen'}
        self.assertTrue(any('code.archivfassung: braucht' in f for f in self.paket(ohne, dms='>=0.149.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {'lesen': ['*'], 'dokumente': 'lesen'}
        del ohne['archivfassung']
        self.assertTrue(any('datei.archivfassung gibt es nur mit' in f for f in self.paket(ohne, dms='>=0.149.0')))
        # auswahl: gültig ab 0.176.0; unbekannter Schlüssel, falscher Typ, unbekannte Art; nur_scans gibt es nicht mehr.
        mit = copy.deepcopy(c)
        mit['archivfassung']['auswahl'] = {'pdf_text': 'pdf_text', 'pdf_scan': 'pdf_scan', 'bilder': 'bilder'}
        mit['einstellungen'] = [{'abschnitt': 'Archivfassung', 'felder': [
            {'schluessel': k, 'name': n, 'typ': 'janein', 'standard': True}
            for k, n in (('pdf_text', 'PDFs mit Text'), ('pdf_scan', 'Gescannte PDFs'), ('bilder', 'Fotos und Bilder'))]}]
        self.assertEqual(self.paket(mit, dms='>=0.176.0'), [])
        alt = self.paket(mit, dms='>=0.175.0')
        self.assertTrue(any('auswahl kennt das DMS erst ab 0.176.0' in f for f in alt), alt)
        falsch = copy.deepcopy(mit)
        falsch['archivfassung']['auswahl']['bilder'] = 'gibtsnicht'
        self.assertTrue(any('auswahl.bilder: der Schlüssel einer Einstellung vom Typ janein' in f for f in self.paket(falsch, dms='>=0.176.0')))
        falsch = copy.deepcopy(mit)
        falsch['einstellungen'][0]['felder'][0]['typ'] = 'text'
        del falsch['einstellungen'][0]['felder'][0]['standard']
        self.assertTrue(any('auswahl.pdf_text: der Schlüssel einer Einstellung vom Typ janein' in f for f in self.paket(falsch, dms='>=0.176.0')))
        falsch = copy.deepcopy(mit)
        falsch['archivfassung']['auswahl']['alles'] = 'pdf_text'
        self.assertTrue(self.paket(falsch, dms='>=0.176.0'))
        falsch = copy.deepcopy(mit)
        falsch['archivfassung']['nur_scans'] = 'pdf_text'
        self.assertTrue(self.paket(falsch, dms='>=0.176.0'))
        # emails (DMS #946, dms-registry #143): erst ab der Version mit der Art emails.
        mail = copy.deepcopy(mit)
        mail['archivfassung']['typen'] += ['message/rfc822', 'application/vnd.ms-outlook']
        mail['archivfassung']['auswahl']['emails'] = 'emails'
        mail['einstellungen'][0]['felder'].append({'schluessel': 'emails', 'name': 'E-Mails', 'typ': 'janein', 'standard': True})
        v = '.'.join(map(str, pruefen.DMS_ARCHIV_EMAILS_AB))
        self.assertEqual(self.paket(mail, dms=f'>={v}'), [])
        alt = self.paket(mail, dms='>=0.176.0')
        self.assertTrue(any('auswahl.emails kennt das DMS erst ab' in f for f in alt), alt)
        # Schema: unbekannte Angaben, keine Dateitypen, Dateitypen in Kurzform.
        kern = copy.deepcopy(c)
        kern['archivfassung']['stufe'] = 'B'
        self.assertTrue(self.paket(kern, dms='>=0.149.0'))
        kern = copy.deepcopy(c)
        kern['archivfassung']['typen'] = []
        self.assertTrue(self.paket(kern, dms='>=0.149.0'))
        kern['archivfassung']['typen'] = ['PDF']
        self.assertTrue(self.paket(kern, dms='>=0.149.0'))

    def test_schnittstelle_sicherung(self):
        # dms:sicherung-lesen (DMS #585): ab DMS 0.142.0, nur zusammen mit dem Ereignis sicherung.fertig; keine Mappen nötig.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'schnittstellen': ['dms:sicherung-lesen']}
        c['ereignisse'] = ['sicherung.fertig']
        self.assertEqual(self.paket(c, dms='>=0.142.0'), [])
        alt = self.paket(c, dms='>=0.141.0')
        self.assertTrue(any('dms:sicherung-lesen kennt das DMS erst ab 0.142.0' in f for f in alt), alt)
        ohne = copy.deepcopy(c)
        ohne['ereignisse'] = []
        self.assertTrue(any('braucht das Ereignis sicherung.fertig' in f for f in self.paket(ohne, dms='>=0.142.0')))
        ohne = copy.deepcopy(c)
        ohne['rechte'] = {}
        self.assertTrue(any('sicherung.fertig gibt es nur mit' in f for f in self.paket(ohne, dms='>=0.142.0')))
        # dms:sicherung-holen (DMS #976): ab 0.290.0, nur zusammen mit dms:sicherung-lesen.
        holen = copy.deepcopy(c)
        holen['rechte'] = {'schnittstellen': ['dms:sicherung-lesen', 'dms:sicherung-holen']}
        self.assertEqual(self.paket(holen, dms='>=0.290.0'), [])
        alt = self.paket(holen, dms='>=0.289.0')
        self.assertTrue(any('dms:sicherung-holen kennt Ablago erst ab 0.290.0' in f for f in alt), alt)
        allein = copy.deepcopy(holen)
        allein['rechte'] = {'schnittstellen': ['dms:sicherung-holen']}
        allein['ereignisse'] = []
        self.assertTrue(any('dms:sicherung-holen gibt es nur zusammen mit dms:sicherung-lesen' in f for f in self.paket(allein, dms='>=0.290.0')))

    def test_mappen_ereignisse(self):
        # Ereignisse zu Mappen (DMS #670): ab 0.153.0, nur mit code.mappentypen (eigene, lesbare Typen) und umgekehrt.
        import copy
        c = copy.deepcopy(GUELTIG)
        c['rechte'] = {'lesen': ['beispiel']}
        c['ereignisse'] = ['mappe.geaendert', 'frist.erreicht']
        c['mappentypen'] = ['beispiel']
        self.assertEqual(self.paket(c, dms='>=0.153.0'), [])
        self.assertTrue(any('erst ab 0.153.0' in f for f in self.paket(c, dms='>=0.152.0')))
        ohne = copy.deepcopy(c); del ohne['mappentypen']
        self.assertTrue(any('braucht code.mappentypen' in f for f in self.paket(ohne, dms='>=0.153.0')))
        nur = copy.deepcopy(c); nur['ereignisse'] = ['post.angelegt']
        self.assertTrue(any('nur mit Mappen-Ereignissen' in f for f in self.paket(nur, dms='>=0.153.0')))
        fremd = copy.deepcopy(c); fremd['mappentypen'] = ['gibtsnicht']
        self.assertTrue(any('gibt es in diesem Paket nicht' in f for f in self.paket(fremd, dms='>=0.153.0')))
        blind = copy.deepcopy(c); blind['rechte'] = {'lesen': ['dms:post']}
        self.assertTrue(any('auch lesen dürfen' in f for f in self.paket(blind, dms='>=0.153.0')))
        # Fremde Mappentypen und „*“ (DMS #686): lesbar und ab 0.166.0.
        andere = copy.deepcopy(c); andere['mappentypen'] = ['basis:organisation', 'dms:post']; andere['rechte'] = {'lesen': ['basis:organisation', 'dms:post']}
        self.assertEqual(self.paket(andere, dms='>=0.166.0'), [])
        self.assertTrue(any('erst ab 0.166.0' in f for f in self.paket(andere, dms='>=0.153.0')))
        alle = copy.deepcopy(c); alle['mappentypen'] = ['*']; alle['rechte'] = {'lesen': ['*']}
        self.assertEqual(self.paket(alle, dms='>=0.166.0'), [])
        halb = copy.deepcopy(alle); halb['rechte'] = {'lesen': ['beispiel']}
        self.assertTrue(any('geht nur mit code.rechte.lesen' in f for f in self.paket(halb, dms='>=0.166.0')))
        nichtlesbar = copy.deepcopy(andere); nichtlesbar['rechte'] = {'lesen': ['dms:post']}
        self.assertTrue(any('auch lesen dürfen' in f for f in self.paket(nichtlesbar, dms='>=0.166.0')))
        benutzer = copy.deepcopy(c); benutzer['mappentypen'] = ['dms:benutzer']
        self.assertTrue(any('Pakete sehen keine Benutzer' in f for f in self.paket(benutzer, dms='>=0.166.0')))

    def test_dms_untergrenze(self):
        self.assertEqual(pruefen.dms_untergrenze('>=0.94.0'), (0, 94, 0))
        self.assertEqual(pruefen.dms_untergrenze('>0.93.0 <1.0.0'), (0, 93, 1))
        self.assertEqual(pruefen.dms_untergrenze('0.94.2'), (0, 94, 2))
        self.assertIsNone(pruefen.dms_untergrenze(''))

    def test_mehr_als_zwei_ebenen_geht_nicht(self):
        c = self.mit()
        c['einstellungen'][1]['felder'].append({'liste': 'unter', 'name': 'Unter', 'eintrag': 'x', 'felder': []})
        self.assertTrue(any('code' in f for f in self.paket(c)))


class DmsVersion(unittest.TestCase):
    """Nötige DMS-Version und Lizenz (motom001/dms#651): Schreibweise; in den Katalog nur freie Lizenzen der Positivliste."""

    def manifest(self, **werte) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m.update(werte)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_schreibweise(self):
        self.assertTrue(any('dms' in f for f in self.manifest(dms='ab 0.121')))
        self.assertTrue(any('dms' in f for f in self.manifest(dms='>=0.121')))

    def test_gueltige_angabe(self):
        self.assertEqual([f for f in self.manifest(dms='>=0.121.0') if 'dms' in f], [])

    def test_nur_freie_lizenz(self):
        for lizenz in ('LicenseRef-Kommerzielle-Lizenz', 'NONE'):
            self.assertTrue(any('lizenz' in f for f in self.manifest(lizenz=lizenz)), lizenz)


class Inhalt(unittest.TestCase):
    """Verweise in inhalt/ und reservierte Paket-Id (dms:…, #310 im DMS)."""

    def paket(self, ziel_typ: str, paket_id: str = 'probe') -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / paket_id
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = paket_id
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            typen[0]['felder'].append({'key': 'ort', 'label': 'Ort', 'typ': 'referenz', 'ziel': ziel_typ, 'verweisart': 'bezug'})
            typen[0]['register'][0]['felder'].append('ort')
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_text_am_komma_abgeschnitten(self):
        # Hilfetext mit Komma ohne Anführungszeichen: YAML macht aus dem Rest einen Schlüssel ohne Wert.
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / 'mappentypen.yaml'
            pfad.write_text('- { key: stelle, label: Stelle, typ: text, hilfe: Standesamt, Gericht oder Pfarramt }\n', encoding='utf-8')
            fehler: list[str] = []
            pruefen.lies_yaml(pfad, fehler)
            self.assertEqual(len(fehler), 1)
            self.assertIn('Gericht oder Pfarramt', fehler[0])
            pfad.write_text('- { key: stelle, label: Stelle, typ: text, hilfe: "Standesamt, Gericht oder Pfarramt" }\n', encoding='utf-8')
            fehler = []
            pruefen.lies_yaml(pfad, fehler)
            self.assertEqual(fehler, [])

    def test_dms_typen_ohne_abhaengigkeit(self):
        self.assertEqual(self.paket('dms:ablageort'), [])
        self.assertEqual(self.paket('dms:benutzer'), [])

    def test_dms_ablageort_veraltet(self):
        # DMS #883, Registry #138: dms:ablageort ist ein Alias für basis:ablageort – Warnung (Hinweis), kein Fehler.
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            typen[0]['felder'].append({'key': 'ort', 'label': 'Ort', 'typ': 'referenz', 'ziel': 'dms:ablageort'})
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            h = pruefen.veraltete_verweise(ziel)
            self.assertEqual(len(h), 1, h)
            self.assertIn('inhalt/mappentypen.yaml', h[0])
            self.assertIn('„dms:ablageort“ ist veraltet', h[0])
            self.assertIn('basis:ablageort', h[0])
            self.assertIn(h[0], pruefen.hinweise(ziel))
            # Auch in code.rechte.
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['code'] = {'rechte': {'lesen': ['dms:ablageort']}}
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            self.assertTrue(any(x.startswith('inhalt/mappentypen.yaml, manifest.yaml:') for x in pruefen.veraltete_verweise(ziel)))

    def test_registry_ohne_dms_ablageort(self):
        # Basis bringt den Ablageort (1.6.0); kein Paket der Registry verweist mehr auf dms:ablageort.
        for o in sorted((WURZEL / 'pakete').iterdir()):
            if o.is_dir():
                self.assertEqual(pruefen.veraltete_verweise(o), [], o.name)
        self.assertEqual(pruefen.veraltete_verweise(WURZEL / 'vorlage'), [])

    def test_ein_register_verknuepfungen(self):
        # Jeder Mappentyp hat höchstens ein Register mit Verknüpfungen, ohne eigene Auswahl (dms-registry #460).
        for datei in sorted((WURZEL / 'pakete').glob('*/inhalt/mappentypen.yaml')):
            for t in yaml.safe_load(datei.read_text(encoding='utf-8')) or []:
                regs = [r for r in t.get('register') or [] if r.get('art') == 'verknuepfungen']
                self.assertLessEqual(len(regs), 1, (datei.parts[-3], t['schluessel']))
                self.assertFalse(any(r.get('quellen') for r in regs), (datei.parts[-3], t['schluessel']))

    def test_basis_bringt_ablageort(self):
        typen = yaml.safe_load((WURZEL / 'pakete' / 'basis' / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
        a = next(t for t in typen if t['schluessel'] == 'ablageort')
        self.assertEqual([f['key'] for f in a['felder']], ['name', 'liegt_in', 'archivnummern', 'beschreibung'])
        self.assertTrue(a['felder'][0].get('pflicht'))
        self.assertEqual((a['felder'][1]['ziel'], a['felder'][1]['verweisart']), ('ablageort', 'zugehoerigkeit'))
        self.assertEqual([r['key'] for r in a['register']], ['allgemein', 'verknuepfungen', 'fotos'])
        self.assertEqual(a['titelVorlage'], '{liegt_in} › {name}')
        self.assertIn('en', a['beschriftungen'])
        for p in ('haushalt', 'haus', 'fahrzeuge'):
            m = yaml.safe_load((WURZEL / 'pakete' / p / 'manifest.yaml').read_text(encoding='utf-8'))
            self.assertIn(m['abhaengigkeiten']['basis'], ('>=1.6.0', '>=1.7.0', '>=1.10.0', '>=1.13.0'), p)
            self.assertIn('basis:ablageort', (WURZEL / 'pakete' / p / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'), p)

    def test_unbekannter_dms_typ(self):
        self.assertTrue(any('bringt das DMS nicht mit' in f for f in self.paket('dms:post')))

    def test_fremdes_paket_weiter_nur_mit_abhaengigkeit(self):
        self.assertTrue(any('nicht unter abhaengigkeiten' in f for f in self.paket('basis:organisation')))

    def test_beispiel_verweise(self):
        f = pruefen.pruefe_beispiel_verweise
        ok = [{'typ': 'vertrag', 'schluessel': 'strom', 'werte': {'nr': 'S'}},
              {'typ': 'zahlung', 'werte': {'vertrag': {'beispiel': 'strom'}, 'partner': {'beispiel': 'basis:stadtwerke'}}}]
        self.assertEqual(f(ok, 'probe', {'basis'}), [])
        self.assertTrue(any('nicht unter abhaengigkeiten' in x for x in f(ok, 'probe', set())))
        self.assertTrue(any('nicht gibt' in x for x in f([{'typ': 'a', 'werte': {'x': {'beispiel': 'fehlt'}}}], 'probe', set())))
        self.assertTrue(any('doppelt' in x for x in f([{'typ': 'a', 'schluessel': 'a', 'werte': {}}, {'typ': 'a', 'schluessel': 'a', 'werte': {}}], 'probe', set())))
        kreis = [{'typ': 'a', 'schluessel': 'a', 'werte': {'x': {'beispiel': 'b'}}}, {'typ': 'a', 'schluessel': 'b', 'werte': {'x': [{'beispiel': 'probe:a'}]}}]
        self.assertTrue(any('Kreis' in x for x in f(kreis, 'probe', set())))

    def sicht_alle(self, typen: list, dms: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'; m['dms'] = dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            sichten = yaml.safe_load((ziel / 'inhalt' / 'sichten.yaml').read_text(encoding='utf-8'))
            sichten[0]['typen'] = typen
            (ziel / 'inhalt' / 'sichten.yaml').write_text(yaml.safe_dump(sichten, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_ansicht_ueber_alle_mappentypen(self):
        # DMS #725: „*“ = alle Mappentypen, allein und ab Ablago 0.182.0.
        self.assertEqual(self.sicht_alle(['*'], '>=0.182.0'), [])
        self.assertTrue(any('erst ab 0.182.0' in f for f in self.sicht_alle(['*'], '>=0.150.0')))
        self.assertTrue(any('steht allein' in f for f in self.sicht_alle(['*', 'beispiel'], '>=0.182.0')))

    def test_id_dms_ist_reserviert(self):
        self.assertTrue(any('reserviert' in f for f in self.paket('beispiel', 'dms')))


class Ergaenzt(unittest.TestCase):
    """ergaenzt (motom001/dms#405): Ergänzung eines anderen Pakets, z. B. eine Zusatzsprache der Texterkennung."""

    def paket(self, ergaenzt, abh: dict | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            m['abhaengigkeiten'] = abh if abh is not None else {'texterkennung': '>=2.0.0'}
            m['ergaenzt'] = ergaenzt
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_gueltig(self):
        self.assertEqual(self.paket('texterkennung'), [])
        self.assertEqual(self.paket({'paket': 'texterkennung', 'gruppe': 'Weitere Sprachen'}), [])

    def test_muss_abhaengigkeit_sein(self):
        self.assertTrue(any('muss auch unter abhaengigkeiten' in f for f in self.paket('texterkennung', {})))

    def test_form(self):
        self.assertTrue(self.paket({'paket': 'texterkennung', 'farbe': 'rot'}))
        self.assertTrue(self.paket({'paket': 'texterkennung', 'gruppe': 'x' * 41}))
        self.assertTrue(self.paket('Texterkennung!'))

    def test_katalog_immer_als_objekt(self):
        import katalog
        self.assertEqual(katalog.ergaenzt_von({'ergaenzt': 'texterkennung'}), {'paket': 'texterkennung'})
        self.assertEqual(katalog.ergaenzt_von({'ergaenzt': {'paket': 'texterkennung', 'gruppe': 'Weitere Sprachen'}}), {'paket': 'texterkennung', 'gruppe': 'Weitere Sprachen'})

    def test_zusatzsprachen_der_registry(self):
        for ordner in sorted((WURZEL / 'pakete').glob('texterkennung.*')):
            m = yaml.safe_load((ordner / 'manifest.yaml').read_text(encoding='utf-8'))
            self.assertEqual(m.get('ergaenzt'), {'paket': 'texterkennung', 'gruppe': 'Weitere Sprachen'}, ordner.name)


class Erkennung(unittest.TestCase):
    """Feld-Eigenschaft „für die Erkennung nutzen“ (dms-registry #49, DMS #336/#391)."""

    def paket(self, erkennung_je_feld: dict, dms: str = '>=0.113.0') -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['dms'] = dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            typen[0]['felder'].append({'key': 'kennwort', 'label': 'Kennwort', 'typ': 'passwort'})
            typen[0]['register'][0]['felder'].append('kennwort')
            for f in typen[0]['felder']:
                if f['key'] in erkennung_je_feld:
                    f['erkennung'] = erkennung_je_feld[f['key']]
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_gueltig(self):
        self.assertEqual(self.paket({'bezeichnung': {}, 'datum': {'art': 'datum'}, 'betrag': {'hinweis': 'Gesamtbetrag unten rechts'}, 'art': {}}), [])
        self.assertEqual(self.paket({'bezeichnung': {'art': 'nummer', 'hinweis': 'Muster 100-####'}}), [])

    def test_nur_geeignete_feldarten(self):
        self.assertTrue(any('nicht bei Feldart „passwort“' in f for f in self.paket({'kennwort': {}})))

    def test_art_passt_zur_feldart(self):
        self.assertTrue(any('passt nicht zur Feldart „datum“' in f for f in self.paket({'datum': {'art': 'iban'}})))
        self.assertTrue(any('erkennung' in f for f in self.paket({'bezeichnung': {'art': 'unbekannt'}})), 'Schema kennt die Art nicht')
        self.assertTrue(any('erkennung' in f for f in self.paket({'bezeichnung': {'hinweis': 'x' * 301}})), 'Hinweis zu lang')
        self.assertTrue(any('erkennung' in f for f in self.paket({'bezeichnung': {'feld': 1}})), 'unbekannte Angabe')

    def test_braucht_dms_0_110(self):
        self.assertTrue(any('erst ab 0.113.0' in f for f in self.paket({'bezeichnung': {}}, dms='>=0.79.0')))

    def test_zeitraum_und_prozent(self):
        # Zeitraum und Prozent (DMS #1035, ab 0.227.0): „3 Monate“, „19 %“ aus dem Dokument.
        typen = [{'schluessel': 'x', 'felder': [
            {'key': 'frist', 'label': 'Frist', 'typ': 'zeitraum', 'erkennung': {'art': 'zeitraum'}},
            {'key': 'satz', 'label': 'Satz', 'typ': 'prozent', 'erkennung': {}},
        ]}]
        self.assertEqual(pruefen.pruefe_erkennung(typen, '>=0.227.0'), [])
        self.assertTrue(any('erst ab 0.227.0' in f for f in pruefen.pruefe_erkennung(typen, '>=0.200.0')))
        typen[0]['felder'][0]['erkennung'] = {'art': 'datum'}
        self.assertTrue(any('passt nicht zur Feldart „zeitraum“' in f for f in pruefen.pruefe_erkennung(typen, '>=0.227.0')))
        self.assertEqual(self.paket({}, dms='>=0.79.0'), [], 'ohne erkennung reicht die alte Version')

    def test_arten_rechnung(self):
        # Steuerangabe und Leistungszeit (DMS #1905): nur Text und Langtext, je ab eigener Version.
        for art, ab, davor in (('steuerangabe', '0.355.0', '0.354.0'), ('leistungszeit', '0.357.0', '0.356.0')):
            self.assertEqual(self.paket({'bezeichnung': {'art': art}}, dms=f'>={ab}'), [])
            self.assertTrue(any(f'art {art} kennt das DMS erst ab {ab}' in f for f in self.paket({'bezeichnung': {'art': art}}, dms=f'>={davor}')))
            self.assertTrue(any('passt nicht zur Feldart „datum“' in f for f in self.paket({'datum': {'art': art}}, dms=f'>={ab}')))

    def test_art_code(self):
        # Erkennungsart code (DMS #1723): nur Text und Langtext, ab 0.337.0, codeart und muster nur bei art: code.
        dub = {'art': 'code', 'codeart': 'qr', 'muster': 'https://www\\.kba-online\\.de/dub/.+'}
        self.assertEqual(self.paket({'bezeichnung': dub}, dms='>=0.337.0'), [])
        self.assertTrue(any('art code kennt das DMS erst ab 0.337.0' in f for f in self.paket({'bezeichnung': dub}, dms='>=0.336.0')))
        self.assertTrue(any('passt nicht zur Feldart „datum“' in f for f in self.paket({'datum': {'art': 'code'}}, dms='>=0.337.0')))
        self.assertTrue(any('kein gültiger regulärer Ausdruck' in f for f in self.paket({'bezeichnung': {'art': 'code', 'muster': '(abc'}}, dms='>=0.337.0')))
        self.assertTrue(any('nur bei art: code' in f for f in self.paket({'bezeichnung': {'art': 'nummer', 'codeart': 'qr'}}, dms='>=0.337.0')))
        self.assertTrue(any('erkennung' in f for f in self.paket({'bezeichnung': {'art': 'code', 'codeart': 'QR-Code'}}, dms='>=0.337.0')), 'codeart klein')
        self.assertTrue(any('erkennung' in f for f in self.paket({'bezeichnung': {'art': 'code', 'muster': 'x' * 201}}, dms='>=0.337.0')), 'Muster zu lang')

    def test_pakete_der_registry(self):
        for p in ('basis', 'vermietung', 'fahrzeuge', 'haushalt'):
            self.assertEqual(pruefen.pruefe(WURZEL / 'pakete' / p, None), [], p)


class AusText(unittest.TestCase):
    """Text → Verweis: aus_text an Verweisfeldern (dms-registry #52, DMS #534)."""

    def paket(self, felder: list, dms: str = '>=0.120.0') -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['dms'] = dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            typen[0]['felder'] += felder
            typen[0]['register'][0]['felder'] += [f['key'] for f in felder]
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    VERWEIS = {'key': 'halter_verweis', 'label': 'Halter', 'typ': 'referenz', 'ziel': 'beispiel', 'verweisart': 'bezug', 'aus_text': 'halter'}

    def test_gueltig(self):
        self.assertEqual(self.paket([self.VERWEIS]), [], 'das alte Textfeld steht nicht mehr im Paket')
        self.assertEqual(self.paket([{'key': 'halter', 'label': 'Halter (Text)', 'typ': 'text'}, self.VERWEIS]), [], 'oder noch als Text')

    def test_nur_an_verweisen(self):
        self.assertTrue(any('aus_text' in f for f in self.paket([{'key': 'x', 'label': 'X', 'typ': 'text', 'aus_text': 'halter'}])))

    def test_quelle_ist_text(self):
        self.assertTrue(any('kein Textfeld' in f for f in self.paket([{**self.VERWEIS, 'aus_text': 'datum'}])))
        self.assertTrue(any('anderes Feld' in f for f in self.paket([{**self.VERWEIS, 'aus_text': 'halter_verweis'}])))
        self.assertTrue(any('aus_text' in f for f in self.paket([{**self.VERWEIS, 'aus_text': 'Halter Text'}])), 'Schema: nur Kennungen')

    def test_keine_pflicht(self):
        self.assertTrue(any('keine Pflicht' in f for f in self.paket([{**self.VERWEIS, 'pflicht': True}])))

    def test_braucht_dms_0_120(self):
        self.assertTrue(any('erst ab 0.120.0' in f for f in self.paket([self.VERWEIS], dms='>=0.113.0')))


class Verweise(unittest.TestCase):
    """Auswahlfilter (DMS #172, #173) und „folgt aus“ (DMS #886): dms-registry #139."""

    paket = AusText.paket

    ORG = {'key': 'oberes', 'label': 'Oberes', 'typ': 'referenz', 'ziel': 'beispiel'}
    TEIL = {'key': 'teil', 'label': 'Teil', 'typ': 'referenz', 'ziel': 'beispiel'}
    # Im Beispiel-Typ zeigt „oberes“ auf ein Beispiel; „teil“ ist ein anderes Beispiel, dessen „oberes“ übernommen wird.
    FOLGT = {**ORG, 'folgtAus': {'feld': 'teil', 'zielFeld': 'oberes'}}
    FILTER = {**TEIL, 'auswahlFilter': [{'art': 'feld', 'feld': 'oberes', 'op': 'zeigtAuf', 'wert': {'art': 'eigenesFeld', 'feld': 'oberes'}}]}

    def test_gueltig(self):
        self.assertEqual(self.paket([self.FOLGT, self.FILTER], dms='>=0.225.0'), [])
        self.assertEqual(self.paket([self.ORG, self.FILTER], dms='>=0.212.0'), [], 'Auswahlfilter allein braucht keine neue Version')

    def test_auswahlfilter(self):
        self.assertTrue(any('nur bei Verweisfeldern' in f for f in self.paket([{'key': 'x', 'label': 'X', 'typ': 'text', 'auswahlFilter': []}])))
        self.assertTrue(any('gibt es im Ziel-Mappentyp nicht' in f for f in self.paket([{**self.TEIL, 'auswahlFilter': [{'art': 'feld', 'feld': 'fehlt', 'op': 'leer'}]}])))
        self.assertTrue(any('anderes Feld dieses Mappentyps' in f for f in self.paket([{**self.TEIL, 'auswahlFilter': [{'art': 'feld', 'feld': 'teil', 'op': 'zeigtAuf', 'wert': {'art': 'eigenesFeld', 'feld': 'teil'}}]}])))

    def test_folgt_aus(self):
        self.assertTrue(any('kein anderes Feld' in f for f in self.paket([{**self.ORG, 'folgtAus': {'feld': 'fehlt', 'zielFeld': 'oberes'}}], dms='>=0.225.0')))
        self.assertTrue(any('kein Verweisfeld mit einer Mappe' in f for f in self.paket([{**self.FOLGT}, {**self.TEIL, 'mehrfach': True}], dms='>=0.225.0')))
        self.assertTrue(any('gibt es in „beispiel“ nicht' in f for f in self.paket([{**self.ORG, 'folgtAus': {'feld': 'teil', 'zielFeld': 'fehlt'}}, self.TEIL], dms='>=0.225.0')))
        self.assertTrue(any('selben Mappentyp' in f for f in self.paket([{**self.ORG, 'folgtAus': {'feld': 'teil', 'zielFeld': 'datum'}}, self.TEIL], dms='>=0.225.0')))
        self.assertTrue(any('im Kreis' in f for f in self.paket([self.FOLGT, {**self.TEIL, 'folgtAus': {'feld': 'oberes', 'zielFeld': 'teil'}}], dms='>=0.225.0')))
        self.assertTrue(any('erst ab 0.225.0' in f for f in self.paket([self.FOLGT, self.TEIL], dms='>=0.212.0')))


class Formate(unittest.TestCase):
    """Feldformate und Datumsgrenzen (dms-registry #55, DMS #535)."""

    def paket(self, je_feld: dict, dms: str = '>=0.121.0', felder: list | None = None, beispiele: list | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['dms'] = dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            for f in felder or []:
                typen[0]['felder'].append(f)
                typen[0]['register'][0]['felder'].append(f['key'])
            for f in typen[0]['felder']:
                f.update(je_feld.get(f['key'], {}))
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            if beispiele is not None:
                (ziel / 'inhalt' / 'beispiele.yaml').write_text(yaml.safe_dump(beispiele, allow_unicode=True), encoding='utf-8')
                m['inhalt']['beispiele'] = 'inhalt/beispiele.yaml'
                (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
                erw = yaml.safe_load((ziel / 'tests' / 'erwartung.yaml').read_text(encoding='utf-8')) or {}
                erw['beispiele'] = len(beispiele)
                (ziel / 'tests' / 'erwartung.yaml').write_text(yaml.safe_dump(erw, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    ADRESSE = [{'key': 'telefon', 'label': 'Telefon', 'typ': 'text'}, {'key': 'plz', 'label': 'PLZ', 'typ': 'text', 'maxLen': 10},
               {'key': 'land', 'label': 'Land', 'typ': 'text', 'standard': 'Deutschland'}]

    def test_gueltig(self):
        self.assertEqual(self.paket({'telefon': {'format': 'telefon'}, 'plz': {'format': 'plz', 'landFeld': 'land'}, 'datum': {'max': '2099-12-31'}}, felder=self.ADRESSE), [])
        self.assertEqual(self.paket({'datum': {'min': '2000-01-01', 'max': '2030-12-31'}}), [])

    def test_format_nur_bei_text(self):
        self.assertTrue(any('nur bei Feldart „text“' in f for f in self.paket({'datum': {'format': 'email'}})))
        self.assertTrue(any('format' in f for f in self.paket({'bezeichnung': {'format': 'fax'}})), 'Schema kennt das Format nicht')

    def test_landfeld(self):
        self.assertTrue(any('nur bei format: plz' in f for f in self.paket({'telefon': {'format': 'telefon', 'landFeld': 'land'}}, felder=self.ADRESSE)))
        self.assertTrue(any('kein Text- oder Auswahlfeld' in f for f in self.paket({'plz': {'format': 'plz', 'landFeld': 'gibtsnicht'}}, felder=self.ADRESSE)))

    def test_datumsgrenzen(self):
        self.assertTrue(any('min' in f for f in self.paket({'datum': {'min': 'gestern'}})))
        self.assertTrue(any('min liegt nach max' in f for f in self.paket({'datum': {'min': '2030-01-01', 'max': '2020-01-01'}})))

    def test_braucht_dms_0_121(self):
        self.assertTrue(any('erst ab 0.121.0' in f for f in self.paket({'datum': {'max': 'heute'}}, dms='>=0.113.0')))

    def test_nummernbereich_braucht_dms_0_357(self):
        self.assertEqual(self.paket({'bezeichnung': {'format': 'nummernbereich'}}, dms='>=0.357.0'), [])
        self.assertTrue(any('nummernbereich kennt Ablago erst ab 0.357.0' in f for f in self.paket({'bezeichnung': {'format': 'nummernbereich'}}, dms='>=0.356.0')))

    def test_beispiele_passen(self):
        je = {'telefon': {'format': 'telefon'}, 'plz': {'format': 'plz', 'landFeld': 'land'}, 'datum': {'max': 'heute'}}
        gut = [{'typ': 'beispiel', 'werte': {'bezeichnung': 'Lena', 'telefon': '+49 30 123456', 'plz': '01357', 'datum': '2020-01-01'}},
               {'typ': 'beispiel', 'werte': {'bezeichnung': 'Jonas', 'plz': '1010', 'land': 'Österreich'}}]
        self.assertEqual(self.paket(je, felder=self.ADRESSE, beispiele=gut), [])
        schlecht = [{'typ': 'beispiel', 'werte': {'bezeichnung': 'Markus', 'telefon': '030 abc', 'plz': '01357asda', 'datum': '2999-01-01'}}]
        f = '\n'.join(self.paket(je, felder=self.ADRESSE, beispiele=schlecht))
        self.assertIn('Telefonnummer', f)
        self.assertIn('deutsche PLZ', f)
        self.assertIn('liegt nach heute', f)

    def test_iban(self):
        self.assertTrue(pruefen.iban_ok('DE89 3704 0044 0532 0130 00'))
        self.assertFalse(pruefen.iban_ok('DE88 3704 0044 0532 0130 00'))
        self.assertFalse(pruefen.iban_ok('DE89 3704 0044 0532 0130 0'))

    def test_pakete_der_registry(self):
        for p in ('basis', 'haus', 'vermietung', 'fahrzeuge', 'haushalt'):
            self.assertEqual(pruefen.pruefe(WURZEL / 'pakete' / p, None), [], p)


class Wortlisten(unittest.TestCase):
    """inhalt.wortlisten (DMS #356): gleichbedeutende Wörter für die Suche, ab DMS 0.127.0."""

    def paket(self, gruppen, dms: str = '>=0.127.0', erwartung: int | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['dms'] = dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            m['inhalt']['wortlisten'] = 'inhalt/wortlisten.yaml'
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'inhalt' / 'wortlisten.yaml').write_text(yaml.safe_dump(gruppen, allow_unicode=True), encoding='utf-8')
            erw = yaml.safe_load((ziel / 'tests' / 'erwartung.yaml').read_text(encoding='utf-8')) or {}
            erw['wortlisten'] = len(gruppen) if erwartung is None else erwartung
            (ziel / 'tests' / 'erwartung.yaml').write_text(yaml.safe_dump(erw, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_gueltig(self):
        self.assertEqual(self.paket([{'woerter': ['Kfz', 'Auto', 'PKW']}, {'woerter': ['Nebenkosten', 'Betriebskosten']}]), [])

    def test_schema(self):
        self.assertTrue(any('wortlisten.yaml' in f for f in self.paket([{'woerter': ['Kfz']}])))
        self.assertTrue(any('wortlisten.yaml' in f for f in self.paket([{'woerter': ['Kfz', 'Auto'], 'art': 'x'}])))
        self.assertTrue(any('wortlisten.yaml' in f for f in self.paket([{'woerter': ['Kfz', 'A']}])))

    def test_doppelte_woerter_gefaltet(self):
        self.assertTrue(any('doppelt' in f for f in self.paket([{'woerter': ['Gebühr', 'gebuhr', 'Abgabe']}])))

    def test_dms_version(self):
        self.assertTrue(any('0.127.0' in f for f in self.paket([{'woerter': ['Kfz', 'Auto']}], dms='>=0.79.0')))

    def test_erwartung(self):
        self.assertTrue(any('Anzahl wortlisten' in f for f in self.paket([{'woerter': ['Kfz', 'Auto']}], erwartung=2)))

    def test_kein_wort_in_zwei_paketen(self):
        """Allgemeine Wörter stehen in Basis, fachliche im Fachpaket – keines doppelt im Katalog (DMS #356)."""
        gesehen: dict[str, str] = {}
        for m_pfad in sorted((WURZEL / 'pakete').glob('*/manifest.yaml')):
            datei = (yaml.safe_load(m_pfad.read_text(encoding='utf-8')).get('inhalt') or {}).get('wortlisten')
            if not datei:
                continue
            paket = m_pfad.parent.name
            for g in yaml.safe_load((m_pfad.parent / datei).read_text(encoding='utf-8')) or []:
                for w in g['woerter']:
                    k = pruefen.falte(w)
                    self.assertIn(gesehen.setdefault(k, paket), (paket,), f'„{w}“ steht in {gesehen[k]} und {paket}')
        self.assertIn(pruefen.falte('Rechnung'), gesehen)



class Automatisierungen(unittest.TestCase):
    """inhalt.automatisierungen (DMS #712, Registry #108): Karten, Felder, Empfänger, DMS-Version, jede Frist erinnert."""

    TYPEN = {'vertrag': [
        {'key': 'name', 'typ': 'text'},
        {'key': 'kuendigen_bis', 'typ': 'datum', 'frist': {'vorlauf': 30, 'einheit': 'tage'}},
        {'key': 'verantwortlich', 'typ': 'referenz', 'ziel': 'dms:benutzer'},
        {'key': 'partner', 'typ': 'referenz', 'ziel': 'basis:organisation'},
    ]}

    def auto(self, **x):
        a = {'schluessel': 'k', 'name': 'Kündigung', 'wenn': {'art': 'datum', 'typ': 'vertrag', 'feld': 'kuendigen_bis', 'vorlauf': 30, 'einheit': 'tage'},
             'dann': [{'art': 'aufgabe', 'als': 'aufgabe', 'empfaenger': [{'art': 'feld', 'feld': 'verantwortlich', 'sonst': 'ersteller'}], 'text': 'Kündigen bis {datum}'}]}
        a.update(x)
        return a

    def pruefe(self, liste, dms='>=0.177.0'):
        return pruefen.pruefe_automatisierungen(liste, self.TYPEN, 'probe', {'basis'}, dms)

    def test_gueltig(self):
        self.assertEqual(self.pruefe([self.auto()]), [])

    def test_dms_version(self):
        self.assertTrue(any('0.177.0' in f for f in self.pruefe([self.auto()], dms='>=0.127.0')))

    def test_frist_ohne_automatisierung(self):
        self.assertTrue(any('Frist ohne mitgelieferte Automatisierung' in f for f in self.pruefe([])))
        self.assertEqual(pruefen.pruefe_automatisierungen([], self.TYPEN, 'probe', set(), '>=0.127.0'), [], 'ältere Pakete: Feld erinnert selbst')

    def test_benachrichtigungen(self):
        """Zeitplan, Favorit geändert und die Karten der Benachrichtigungen (DMS #678): passende Wenn-Karte, ab 0.181.0."""
        z = self.auto(schluessel='z', wenn={'art': 'zeitplan', 'uhrzeit': '07:00', 'jeBenutzer': True, 'profilzeit': True}, dann=[{'art': 'zusammenfassung'}])
        f = self.auto(schluessel='f', wenn={'art': 'favorit.geaendert'}, dann=[{'art': 'favoriten'}])
        s = self.auto(schluessel='s', wenn={'art': 'zeitplan', 'uhrzeit': '00:00', 'tage': [1, 2, 3, 4, 5, 6, 7]}, dann=[{'art': 'anmeldeschutz', 'was': 'sammel'}])
        k = self.auto(schluessel='k2', wenn={'art': 'benutzer.gesperrt'}, dann=[{'art': 'anmeldeschutz', 'was': 'konto'}])
        self.assertEqual(self.pruefe([self.auto(), z, f, s, k], dms='>=0.181.0'), [])
        self.assertTrue(any('0.181.0' in x for x in self.pruefe([self.auto(), z])))
        ohne = self.auto(schluessel='o', wenn={'art': 'zeitplan', 'uhrzeit': '07:00'}, dann=[{'art': 'zusammenfassung'}])
        self.assertTrue(any('jeBenutzer' in x for x in self.pruefe([self.auto(), ohne], dms='>=0.181.0')))
        falsch = self.auto(schluessel='x', wenn={'art': 'mappe.angelegt'}, dann=[{'art': 'favoriten'}])
        self.assertTrue(any('favorit.geaendert' in x for x in self.pruefe([self.auto(), falsch], dms='>=0.181.0')))
        rolle = self.auto(schluessel='r', wenn={'art': 'zeitplan', 'jeBenutzer': True, 'rolle': 'x'}, dann=[{'art': 'zusammenfassung'}])
        self.assertTrue(any('feste Rollen' in x for x in self.pruefe([self.auto(), rolle], dms='>=0.181.0')))
        tage = self.auto(schluessel='t', wenn={'art': 'zeitplan', 'tage': [0, 8]}, dann=[{'art': 'anmeldeschutz', 'was': 'sammel'}])
        self.assertTrue(any('wenn.tage' in x for x in self.pruefe([self.auto(), tage], dms='>=0.181.0')))

    def test_post_fuer_dich(self):
        """„Post für dich“ (DMS #1001, Registry #153): dms:post, felder und angelegt, ab 0.257.0."""
        p = self.auto(schluessel='p', wenn={'art': 'mappe.geaendert', 'typ': 'dms:post', 'felder': ['an', 'stand'], 'angelegt': True},
                      dann=[{'art': 'aufgabe', 'als': 'aufgabe', 'empfaenger': [{'art': 'feld', 'feld': 'an'}], 'text': 'Post für dich – bitte zuordnen'}])
        self.assertEqual(self.pruefe([self.auto(), p], dms='>=0.257.0'), [])
        self.assertTrue(any('0.257.0' in x for x in self.pruefe([self.auto(), p], dms='>=0.256.0')))
        andere = self.auto(schluessel='a', wenn={'art': 'mappe.geaendert', 'typ': 'dms:rolle'})
        self.assertTrue(any('nur Mappentypen des Pakets' in x for x in self.pruefe([self.auto(), andere], dms='>=0.257.0')))
        feld = self.auto(schluessel='f', wenn={'art': 'mappe.geaendert', 'typ': 'dms:post', 'felder': ['gibtsnicht']})
        self.assertTrue(any('gibtsnicht' in x for x in self.pruefe([self.auto(), feld], dms='>=0.257.0')))
        falsch = self.auto(schluessel='x', wenn={'art': 'mappe.angelegt', 'typ': 'dms:post', 'angelegt': True})
        self.assertTrue(any('nur bei „mappe.geaendert“' in x for x in self.pruefe([self.auto(), falsch], dms='>=0.257.0')))
        rollen = self.auto(schluessel='r', wenn={'art': 'favorit.geaendert'}, dann=[{'art': 'favoriten', 'rollen': ['x']}])
        self.assertTrue(any('feste Rollen' in x for x in self.pruefe([self.auto(), rollen], dms='>=0.257.0')))

    def test_unbekannte_karten(self):
        self.assertTrue(any('unbekannte Wenn-Karte' in f for f in self.pruefe([self.auto(wenn={'art': 'zaehler.geaendert'})])))
        self.assertTrue(any('unbekannte Dann-Karte' in f for f in self.pruefe([self.auto(dann=[{'art': 'email', 'text': 'x'}])])))

    def test_feld_und_typ(self):
        self.assertTrue(any('kein Datumsfeld' in f for f in self.pruefe([self.auto(wenn={'art': 'datum', 'typ': 'vertrag', 'feld': 'name', 'vorlauf': 3})])))
        self.assertTrue(any('gibt es in diesem Paket nicht' in f for f in self.pruefe([self.auto(wenn={'art': 'mappe.angelegt', 'typ': 'gibtsnicht'})])))
        self.assertTrue(any('abhaengigkeiten' in f or 'Abhängigkeiten' in f for f in self.pruefe([self.auto(wenn={'art': 'mappe.angelegt', 'typ': 'fremd:x'})])))

    def test_empfaenger(self):
        dann = lambda e: [{'art': 'aufgabe', 'als': 'aufgabe', 'empfaenger': [e], 'text': 'x'}]  # noqa: E731
        self.assertTrue(any('feste Personen' in f for f in self.pruefe([self.auto(dann=dann({'art': 'person', 'id': 'abc'}))])))
        self.assertTrue(any('feste Personen' in f for f in self.pruefe([self.auto(dann=dann({'art': 'rolle', 'id': 'admin'}))])))
        self.assertTrue(any('Verweis auf Benutzer' in f for f in self.pruefe([self.auto(dann=dann({'art': 'feld', 'feld': 'partner'}))])))
        self.assertEqual(self.pruefe([self.auto(dann=dann({'art': 'ersteller'}))]), [])

    def test_person_aus_dem_ereignis(self):
        auto = {'schluessel': 'v', 'name': 'Vertretung', 'wenn': {'art': 'benutzer.abwesenheit_gesetzt'},
                'dann': [{'art': 'aufgabe', 'als': 'aufgabe', 'empfaenger': [{'art': 'ereignis', 'feld': 'vertreter'}], 'text': 'Du vertrittst {benutzer}.'}]}
        self.assertEqual(pruefen.pruefe_automatisierungen([auto], {}, 'probe', set(), '>=0.177.0'), [])
        auto['dann'][0]['empfaenger'] = [{'art': 'ereignis', 'feld': 'chef'}]
        self.assertTrue(any('keine Person' in f for f in pruefen.pruefe_automatisierungen([auto], {}, 'probe', set(), '>=0.177.0')))

    def test_doppelter_schluessel(self):
        self.assertTrue(any('doppelt' in f for f in self.pruefe([self.auto(), self.auto()])))

    def test_alle_pakete_mit_fristen_erinnern(self):
        """Jedes Paket mit einer Frist bringt ab 0.177.0 eine Automatisierung dafür mit (Registry #113)."""
        for p in ('haushalt', 'haus', 'fahrzeuge', 'vermietung'):
            self.assertEqual(pruefen.pruefe(WURZEL / 'pakete' / p, None), [], p)


PDF = b'%PDF-1.4\n% Beispiel fuer Lena, example.org\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
PNG = b'\x89PNG\r\n\x1a\n' + b'\x01' * 32
JPEG = b'\xff\xd8\xff\xe0' + b'\x02' * 32


class BeispielAdressen(unittest.TestCase):
    """E-Mail- und Internetadressen in Beispielen nur unter example.org, example.com, example.net oder .test (#205)."""

    def pruefe(self, werte: dict, dateien: dict | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ordner = Path(tmp)
            for name, inhalt in (dateien or {}).items():
                (ordner / 'inhalt' / name).parent.mkdir(parents=True, exist_ok=True)
                (ordner / 'inhalt' / name).write_bytes(inhalt)
            return pruefen.pruefe_beispiel_adressen(ordner, [{'typ': 'person', 'werte': werte}])

    def test_beispiel_domains_erlaubt(self):
        self.assertEqual(self.pruefe({'email': 'service@stadtwerke.example.org', 'internet': 'https://www.sparkasse.example.org/filialen',
                                      'notiz': 'Mail an lena@example.com oder https://example.net', 'mobil': '0170 0000000',
                                      'web': 'http://router.test', 'liste': ['jonas@example.org']}), [])

    def test_andere_domains_gemeldet(self):
        f = '\n'.join(self.pruefe({'email': 'service@stadtwerke-musterstadt.example', 'internet': 'https://www.sparkasse.de',
                                   'notiz': 'siehe www.beispiel.de', 'kontakt': [{'email': 'a@example.org.evil.de'}]}))
        self.assertIn('email „service@stadtwerke-musterstadt.example“', f)
        self.assertIn('internet „https://www.sparkasse.de“', f)
        self.assertIn('notiz „www.beispiel.de“', f)
        self.assertIn('kontakt[0].email „a@example.org.evil.de“', f)
        self.assertIn('außerhalb der Beispiel-Domains', f)

    def test_internetfeld_ohne_schema(self):
        self.assertEqual(len(self.pruefe({'internet': 'stadtwerke.de'})), 1)
        self.assertEqual(self.pruefe({'internet': 'stadtwerke.example.org'}), [])
        # In anderen Feldern ist „rechnung.pdf“ keine Adresse.
        self.assertEqual(self.pruefe({'datei': 'rechnung.pdf', 'betrag': 'Version 2.0'}), [])

    def test_pdf_roh_und_gepackt(self):
        import zlib
        roh = b'%PDF-1.4\n(Fragen an info@stadtwerke.de)\n%%EOF\n'
        gepackt = b'%PDF-1.4\n1 0 obj<</Filter/FlateDecode>>stream\n' + zlib.compress(b'(https://www.bank.de)') + b'\nendstream\n%%EOF\n'
        gut = b'%PDF-1.4\n(service@stadtwerke.example.org)\n%%EOF\n'
        f = '\n'.join(self.pruefe({}, {'beispiele/a.pdf': roh, 'beispiele/b.pdf': gepackt, 'beispiele/c.pdf': gut, 'beispiele/d.png': PNG}))
        self.assertIn('inhalt/beispiele/a.pdf', f)
        self.assertIn('info@stadtwerke.de', f)
        self.assertIn('inhalt/beispiele/b.pdf', f)
        self.assertIn('https://www.bank.de', f)
        self.assertNotIn('c.pdf', f)
        self.assertNotIn('d.png', f)

    def test_pakete_der_registry_sauber(self):
        for p in sorted((WURZEL / 'pakete').iterdir()):
            b = p / 'inhalt' / 'beispiele.yaml'
            if b.is_file():
                self.assertEqual(pruefen.pruefe_beispiel_adressen(p, yaml.safe_load(b.read_text(encoding='utf-8')) or []), [], p.name)


class BeispielDokumente(unittest.TestCase):
    """Beispiel-Dokumente in Paketen (Registry #137, motom001/dms#878)."""

    def paket(self, dokumente: list, dateien: dict, dms: str = '>=0.223.0', typ: str = 'beispiel') -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'], m['dms'] = 'probe', dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            mt = ziel / 'inhalt' / 'mappentypen.yaml'
            mt.write_text('\n'.join(z for z in mt.read_text(encoding='utf-8').splitlines() if not z.strip().startswith('frist:')) + '\n', encoding='utf-8')
            bsp = [{'typ': typ, 'schluessel': 'erstes', 'werte': {'bezeichnung': 'Wartungsvertrag Heizung'}, **({'dokumente': dokumente} if dokumente is not None else {})}]
            (ziel / 'inhalt' / 'beispiele.yaml').write_text(yaml.safe_dump(bsp, allow_unicode=True), encoding='utf-8')
            for name, inhalt in dateien.items():
                (ziel / 'inhalt' / name).parent.mkdir(parents=True, exist_ok=True)
                (ziel / 'inhalt' / name).write_bytes(inhalt)
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            self.hinweise = pruefen.hinweise(ziel)
            return pruefen.pruefe(ziel, None)

    GUT = [{'datei': 'beispiele/heizung/vertrag.pdf', 'titel': 'Wartungsvertrag', 'datum': '2023-04-01'},
           {'datei': 'beispiele/heizung/rechnung.png', 'register': 'dokumente'}, {'datei': 'beispiele/heizung/foto.JPG'}]
    DATEIEN = {'beispiele/heizung/vertrag.pdf': PDF, 'beispiele/heizung/rechnung.png': PNG, 'beispiele/heizung/foto.JPG': JPEG}

    def test_gueltig_und_groessen_gemeldet(self):
        self.assertEqual(self.paket(self.GUT, self.DATEIEN), [])
        h = '\n'.join(self.hinweise)
        self.assertIn('Beispiel-Dokumente: 3 Datei(en), zusammen', h)
        self.assertIn('inhalt/beispiele/heizung/vertrag.pdf', h)

    def test_schema(self):
        f = '\n'.join(self.paket([{'datei': 'beispiele/heizung/vertrag.pdf', 'unbekannt': 1}], self.DATEIEN))
        self.assertIn('unbekannt', f)
        f = '\n'.join(self.paket([{'datei': 'beispiele/heizung/vertrag.pdf', 'datum': '1.4.2023'}], self.DATEIEN))
        self.assertIn('datum', f)
        f = '\n'.join(self.paket([{'titel': 'ohne Datei'}], self.DATEIEN))
        self.assertIn('datei', f)

    def test_pfad_unter_beispiele(self):
        f = '\n'.join(self.paket([{'datei': 'mappentypen.yaml'}], {}))
        self.assertIn('muss unter inhalt/beispiele/ liegen', f)
        f = '\n'.join(self.paket([{'datei': 'beispiele/../manifest.pdf'}], {}))
        self.assertIn('muss unter inhalt/beispiele/ liegen', f)

    def test_datei_fehlt_oder_ist_leer(self):
        self.assertTrue(any('fehlt' in x for x in self.paket([{'datei': 'beispiele/gibtsnicht.pdf'}], {})))
        self.assertTrue(any('ist leer' in x for x in self.paket([{'datei': 'beispiele/leer.pdf'}], {'beispiele/leer.pdf': b''})))

    def test_nur_pdf_png_jpeg_passend_zur_endung(self):
        f = '\n'.join(self.paket([{'datei': 'beispiele/falsch.pdf'}], {'beispiele/falsch.pdf': PNG}))
        self.assertIn('kein PDF, PNG oder JPEG', f)
        f = '\n'.join(self.paket([{'datei': 'beispiele/notiz.txt'}], {'beispiele/notiz.txt': b'Hallo'}))
        self.assertTrue('notiz.txt' in f, f)
        self.assertEqual(pruefen.dateiart('a.gif', b'GIF89a'), None)
        self.assertEqual(pruefen.dateiart('a.jpeg', JPEG), 'image/jpeg')

    def test_jede_datei_genannt(self):
        f = '\n'.join(self.paket(self.GUT, {**self.DATEIEN, 'beispiele/uebrig.pdf': PDF}))
        self.assertIn('inhalt/beispiele/uebrig.pdf: liegt unter inhalt/beispiele/, aber kein Beispiel nennt', f)
        # Auch ohne ein einziges genanntes Dokument.
        f = '\n'.join(self.paket(None, {'beispiele/uebrig.pdf': PDF}, dms='>=0.41.0'))
        self.assertIn('kein Beispiel nennt', f)

    def test_groesse_je_datei_und_gesamt(self):
        alt = pruefen.BEISPIEL_DATEI_MAX, pruefen.PAKET_MAX
        try:
            pruefen.BEISPIEL_DATEI_MAX, pruefen.PAKET_MAX = 40, 200
            f = '\n'.join(self.paket(self.GUT, self.DATEIEN))
            self.assertIn('höchstens 0 MB je Datei', f)
            pruefen.BEISPIEL_DATEI_MAX = 1000
            gross = {f'beispiele/teil{i}.pdf': PDF for i in range(4)}
            f = '\n'.join(self.paket([{'datei': n} for n in gross], gross))
            self.assertIn('inhalt/beispiele/: zusammen', f)
        finally:
            pruefen.BEISPIEL_DATEI_MAX, pruefen.PAKET_MAX = alt
        # Die Grenze von 2 MB je Datei gilt für Beispiel-Dokumente nicht.
        gross = PDF + b'0' * (3 * 1024 * 1024)
        self.assertEqual(self.paket([{'datei': 'beispiele/gross.pdf'}], {'beispiele/gross.pdf': gross}), [])

    def test_register_muss_dokumentenregister_sein(self):
        f = '\n'.join(self.paket([{'datei': 'beispiele/heizung/vertrag.pdf', 'register': 'daten'}], self.DATEIEN))
        self.assertIn('kein Dokumentenregister „daten“', f)

    def test_braucht_ablago_0_222(self):
        f = '\n'.join(self.paket(self.GUT, self.DATEIEN, dms='>=0.221.0'))
        self.assertIn('dms: ">=0.223.0"', f)

    def test_katalog_zaehlt_beispiel_dokumente(self):
        import katalog
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            ziel.mkdir()
            (ziel / 'inhalt').mkdir()
            (ziel / 'inhalt' / 'beispiele.yaml').write_text(yaml.safe_dump([{'typ': 'a', 'werte': {}, 'dokumente': [{'datei': 'beispiele/a.pdf'}, {'datei': 'beispiele/b.pdf'}]}, {'typ': 'a', 'werte': {}}]), encoding='utf-8')
            m = {'id': 'probe', 'version': '1.0.0', 'dms': '>=0.223.0', 'inhalt': {'beispiele': 'inhalt/beispiele.yaml'}}
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m), encoding='utf-8')
            archiv = io.BytesIO()
            with zipfile.ZipFile(archiv, 'w') as z:
                z.writestr('manifest.yaml', yaml.safe_dump(m))
            e = katalog.eintrag(ziel, m, 'probe-1.0.0.zip', archiv.getvalue(), '2026-11-08T00:00:00Z')
            self.assertEqual((e['inhalt']['beispiele'], e['inhalt']['beispieldokumente']), (2, 2))
            (ziel / 'inhalt' / 'beispiele.yaml').write_text(yaml.safe_dump([{'typ': 'a', 'werte': {}}]), encoding='utf-8')
            self.assertNotIn('beispieldokumente', katalog.eintrag(ziel, m, 'probe-1.0.0.zip', archiv.getvalue(), '2026-11-08T00:00:00Z')['inhalt'])


class Umbau(unittest.TestCase):
    """dms-registry #163, motom001/dms#1041: Umbau-Schritte im Manifest."""

    ZIEL = {'schluessel': 'vertrag', 'name': 'Vertrag', 'beschreibung': '', 'felder': [
        {'key': 'von', 'label': 'Anbieter', 'typ': 'text'}, {'key': 'status', 'label': 'Status', 'typ': 'text', 'berechnet': True},
        {'key': 'frist', 'label': 'Frist', 'typ': 'zeitraum'}, {'key': 'zum', 'label': 'zum', 'typ': 'auswahl', 'optionen': ['a', 'b']}],
        'register': [{'key': 'r', 'name': 'R', 'art': 'felder', 'felder': ['von', 'status', 'frist', 'zum']},
                     {'key': 'dokumente', 'name': 'Dokumente', 'art': 'dokumente'}]}

    def pruefe(self, umbau, dms='>=0.243.0', abh=frozenset({'haushalt'})):
        import copy
        return pruefen.pruefe_etappe15(Path('.'), {'id': 'probe', 'dms': dms, 'umbau': umbau}, [copy.deepcopy(self.ZIEL)], [], [], set(abh))

    def test_gueltig_und_version(self):
        u = [{'von': 'haushalt:vertrag', 'nach': 'vertrag', 'felder': {'vertragspartner': 'von'}, 'setzen': {'zum': 'a'}, 'register': {'dokumente': 'dokumente'}}]
        ohne_code = [x for x in self.pruefe(u) if 'nur ein Paket mit Code' not in x]  # berechnetes Feld im Ziel, hier ohne Code
        self.assertEqual(ohne_code, [])
        self.assertTrue(any('Umbau kennt Ablago erst ab 0.243.0' in x for x in self.pruefe(u, dms='>=0.239.0')))

    def test_setzen_zeitraum(self):
        # #1125: Zeitraum in setzen ab Ablago 0.248.0 – als { anzahl, einheit }, „P3M“ oder „3 Monate“.
        frei = lambda f: [x for x in f if 'nur ein Paket mit Code' not in x]
        for w in ({'anzahl': 3, 'einheit': 'monate'}, 'P3M', '3 Monate'):
            u = [{'von': 'haushalt:vertrag', 'nach': 'vertrag', 'setzen': {'frist': w}}]
            self.assertEqual(frei(self.pruefe(u, dms='>=0.248.0')), [], w)
            self.assertTrue(any('erst ab 0.248.0' in x for x in self.pruefe(u, dms='>=0.247.0')), w)
        u = [{'von': 'haushalt:vertrag', 'nach': 'vertrag', 'setzen': {'frist': 'bald'}}]
        self.assertTrue(any('setzen „frist“ (zeitraum)' in x for x in self.pruefe(u, dms='>=0.248.0')))

    def test_felder_des_alten_typs(self):
        # Haushalt hat (heute oder früher) einen Vertrag ohne Feld „gibtsnicht“.
        f = self.pruefe([{'von': 'haushalt:vertrag', 'nach': 'vertrag', 'felder': {'gibtsnicht': 'von'}}])
        self.assertTrue(any('„gibtsnicht“ gibt es im alten Typ' in x for x in f), f)

    def test_ziel_und_setzen(self):
        f = self.pruefe([{'von': 'haushalt:vertrag', 'nach': 'vertrag', 'felder': {'vertragspartner': 'status', 'art': 'fehlt'},
                          'setzen': {'frist': 'P3M', 'zum': 'c', 'weg': 1}, 'register': {'dokumente': 'r'}}])
        # setzen „frist“ mit Zeitraum geht seit #1125 – hier nur mit dms >=0.243.0, also der Hinweis auf 0.248.0.
        for teil in ('„status“ ist berechnet', '„fehlt“ gibt es im Zieltyp', 'setzen „frist“ mit Zeitraum kennt Ablago erst ab 0.248.0', '„c“ ist keine Option',
                     'setzen „weg“ – das Feld gibt es', 'register „r“ ist kein Dokumentenregister'):
            self.assertTrue(any(teil in x for x in f), (teil, f))

    def test_von_nach(self):
        self.assertTrue(any('derselbe Typ' in x for x in self.pruefe([{'von': 'vertrag', 'nach': 'probe:vertrag'}])))
        self.assertTrue(any('bringt das Paket noch mit' in x for x in self.pruefe([{'von': 'vertrag', 'nach': 'haushalt:vertrag'}])))
        self.assertTrue(any('dms:' in x for x in self.pruefe([{'von': 'dms:benutzer', 'nach': 'vertrag'}])))
        self.assertTrue(any('unter abhaengigkeiten' in x for x in self.pruefe([{'von': 'haushalt:vertrag', 'nach': 'vertraege:vertrag'}])))
        self.assertTrue(any('zweimal' in x for x in self.pruefe([{'von': 'haushalt:vertrag', 'nach': 'vertrag'}] * 2)))

    def test_pakete_der_registry(self):
        # Jedes Paket der Registry, das (noch) Umbau-Schritte mitbringt.
        for datei in sorted((WURZEL / 'pakete').glob('*/manifest.yaml')):
            m = yaml.safe_load(datei.read_text(encoding='utf-8'))
            for s in m.get('umbau') or []:
                p, k = (s['von'] if ':' in s['von'] else f"{m['id']}:{s['von']}").split(':')
                alt = pruefen.alter_typ(p, k)
                self.assertIsNotNone(alt, s['von'])
                # Jedes Feld des alten Typs hat ein Ziel oder steht bewusst in der Notiz (dann fehlt es hier).
                self.assertTrue(set(s['felder']) <= {f['key'] for f in alt['felder']}, s['von'])


class Mappenaktionen(unittest.TestCase):
    """motom001/dms#1039, dms-registry #160/#162: mappenaktionen im Manifest."""

    TYP = {'schluessel': 'rechnung', 'name': 'Rechnung', 'beschreibung': '', 'felder': [
        {'key': 'bezahlt_am', 'label': 'Bezahlt am', 'typ': 'datum'}],
        'register': [{'key': 'r', 'name': 'R', 'art': 'felder', 'felder': ['bezahlt_am']}]}

    def pruefe(self, aktionen, code=True, dms='>=0.245.3', lesen=('rechnung',), schreiben=('rechnung',)):
        import copy
        m = {'id': 'probe', 'dms': dms, 'mappenaktionen': aktionen}
        if code:
            m['code'] = {'rechte': {'lesen': list(lesen), 'schreiben': list(schreiben)}}
        return pruefen.pruefe_etappe15(Path('.'), m, [copy.deepcopy(self.TYP)], [], [], set())

    def test_gueltig(self):
        a = [{'schluessel': 'bezahlt', 'name': 'Als bezahlt markieren', 'mappentypen': ['rechnung'], 'rechte': ['aendern'],
              'bedingung': {'modus': 'alle', 'bedingungen': [{'art': 'feld', 'bedingung': {'feld': 'bezahlt_am', 'op': 'leer'}}], 'grund': 'schon bezahlt'}}]
        self.assertEqual(self.pruefe(a), [])
        self.assertTrue(any('mappenaktionen kennt Ablago erst ab 0.245.0' in x for x in self.pruefe(a, dms='>=0.243.0')))

    def test_fehler(self):
        f = self.pruefe([{'schluessel': 'x', 'name': 'X', 'mappentypen': ['gibtsnicht', 'fremd:typ'], 'rechte': ['mappen_anlegen']},
                         {'schluessel': 'x', 'name': 'Y', 'mappentypen': ['rechnung'], 'rechte': ['aendern', 'lesen'], 'dialog': 'dms:vorlage',
                          'bedingung': {'modus': 'alle', 'bedingungen': [{'art': 'verweistyp', 'feld': 'bezahlt_am', 'typ': 'a'}], 'grund': 'g'}}],
                        lesen=(), schreiben=())
        for teil in ('braucht anlegen', 'gibt es in diesem Paket nicht', '„fremd“ muss unter abhaengigkeiten', 'doppelt',
                     'dms:vorlage braucht das Recht dokument_hinzufuegen', 'code.rechte.lesen nennt', 'keine Verweise auf bestimmte Mappen'):
            self.assertTrue(any(teil in x for x in f), (teil, f))
        f = self.pruefe([{'schluessel': 'b', 'name': 'B', 'mappentypen': ['rechnung'], 'rechte': ['aendern']}], schreiben=())
        self.assertTrue(any('code.rechte.schreiben nennt' in x for x in f), f)
        f = self.pruefe([{'schluessel': 'b', 'name': 'B', 'mappentypen': ['rechnung'], 'rechte': ['aendern']}], code=False)
        self.assertTrue(any('Ohne Code' in x for x in f), f)

    def test_vorlage_ohne_code(self):
        a = [{'schluessel': 'v', 'name': 'Vorlage', 'mappentypen': ['rechnung'], 'rechte': ['dokument_hinzufuegen'], 'dialog': 'dms:vorlage'}]
        self.assertEqual(self.pruefe(a, code=False), [])


    def test_belege_zip(self):
        """dms#2005: dialog dms:belege-zip mit Recht herausgeben (dazu höchstens lesen), beschriftungen, ab 0.355.0."""
        a = [{'schluessel': 'steuer', 'name': 'Für die Steuer herunterladen', 'mappentypen': ['rechnung'], 'rechte': ['herausgeben'],
              'dialog': 'dms:belege-zip', 'beschriftungen': {'en': {'name': 'Download for your taxes'}}}]
        self.assertEqual(self.pruefe(a, code=False, dms='>=0.355.0'), [])
        f = self.pruefe(a, code=False, dms='>=0.354.0')
        self.assertTrue(any('0.355.0' in x and 'dms:belege-zip' in x for x in f), f)
        a[0]['rechte'] = ['herausgeben', 'aendern']
        self.assertTrue(any('dms:belege-zip braucht das Recht herausgeben' in x for x in self.pruefe(a, code=False, dms='>=0.355.0')))
        a[0]['dialog'] = 'dms:gibtsnicht'
        self.assertTrue(any('„dms:gibtsnicht“ gibt es nicht' in x for x in self.pruefe(a, code=False, dms='>=0.355.0')))

    def test_beschriftungen_version(self):
        a = [{'schluessel': 'v', 'name': 'Vorlage', 'mappentypen': ['rechnung'], 'rechte': ['dokument_hinzufuegen'], 'dialog': 'dms:vorlage',
              'beschriftungen': {'en': {'name': 'Template'}}}]
        f = self.pruefe(a, code=False, dms='>=0.300.0')
        self.assertTrue(any('beschriftungen' in x and '0.355.0' in x for x in f), f)


class Angebote(unittest.TestCase):
    """motom001/dms#1724, dms-registry #320: code.angebote (Angebote beim Ausfüllen)."""

    TYP = Mappenaktionen.TYP

    def pruefe(self, angebote, dms='>=0.339.0', lesen=('rechnung',), abh=()):
        import copy
        m = {'id': 'probe', 'dms': dms, 'code': {'rechte': {'lesen': list(lesen)}, 'angebote': angebote}}
        return pruefen.pruefe_etappe15(Path('.'), m, [copy.deepcopy(self.TYP)], [], [], set(abh))

    def test_gueltig(self):
        a = [{'schluessel': 'abrufen', 'mappentypen': ['rechnung'], 'code': {'codeart': 'qr', 'muster': r'https://example\.org/.+'},
              'text': 'QR-Code erkannt. Daten abrufen?'}]
        self.assertEqual(self.pruefe(a), [])
        self.assertTrue(any('code.angebote kennt Ablago erst ab 0.339.0' in x for x in self.pruefe(a, dms='>=0.337.0')))

    def test_fehler(self):
        f = self.pruefe([{'schluessel': 'x', 'mappentypen': ['gibtsnicht', 'fremd:typ', 'dms:post'], 'code': {'muster': '(['}, 'text': 'T'},
                         {'schluessel': 'x', 'mappentypen': ['rechnung'], 'code': {'muster': 'a'}, 'text': 'T'}], lesen=())
        for teil in ('gibt es in diesem Paket nicht', '„fremd“ muss unter abhaengigkeiten', 'nicht an Typen von Ablago', 'doppelt',
                     'kein gültiger regulärer Ausdruck', 'code.rechte.lesen nennt'):
            self.assertTrue(any(teil in x for x in f), (teil, f))



class Benutzereinstellungen(unittest.TestCase):
    """Einstellungen je Benutzer und Aufträge je Person (Ablago #2163–#2166, Registry #361)."""

    def be(self, **mehr):
        return {
            'name': 'Kalender',
            'titelFeld': 'titel',
            'einstellungen': [{'abschnitt': 'Verbindung', 'felder': [
                {'schluessel': 'adresse', 'name': 'Adresse', 'typ': 'adresse', 'pflicht': True},
                {'schluessel': 'kennwort', 'name': 'Kennwort', 'typ': 'geheim'},
                {'schluessel': 'titel', 'name': 'Titel', 'typ': 'janein', 'standard': False},
            ]}],
            'aktionen': [{'schluessel': 'pruefen', 'name': 'Prüfen'}],
            **mehr,
        }

    def fehler(self, code: dict, dms: str = '>=0.355.0') -> list[str]:
        return pruefen.pruefe_benutzereinstellungen({'sprache': 'c', 'quelle': 'code/', 'rechte': {}, **code}, 'probe', set(), set(), dms)

    def test_gueltig(self):
        self.assertEqual(self.fehler({'benutzereinstellungen': self.be(), 'ereignisse': ['kalender.abgleich', 'kalender.aufraeumen']}), [])

    def test_auftraege_nur_mit_benutzereinstellungen(self):
        f = self.fehler({'ereignisse': ['kalender.abgleich']})
        self.assertTrue(any('nur mit code.benutzereinstellungen' in x for x in f), f)
        self.assertEqual(self.fehler({'ereignisse': ['zeitplan.ausgefuehrt']}), [])

    def test_dms_version(self):
        f = self.fehler({'benutzereinstellungen': self.be()}, '>=0.354.0')
        self.assertTrue(any('erst ab 0.355.0' in x for x in f), f)

    def test_keine_feldtypen_der_ablage(self):
        be = self.be()
        be['einstellungen'][0]['felder'].append({'schluessel': 'typ', 'name': 'Typ', 'typ': 'mappentyp'})
        self.assertTrue(any('mappentyp gibt es je Benutzer nicht' in x for x in self.fehler({'benutzereinstellungen': be})))

    def test_regeln_wie_einstellungen_mit_ort(self):
        be = self.be()
        be['einstellungen'][0]['felder'].append({'schluessel': 'zweite', 'name': 'Zweite', 'typ': 'adresse'})
        be['einstellungen'][0]['felder'][1]['standard'] = 'x'
        f = self.fehler({'benutzereinstellungen': be})
        self.assertIn('code.benutzereinstellungen: höchstens eine Einstellung vom Typ adresse je Paket', f)
        self.assertTrue(any(x.startswith('code.benutzereinstellungen/Verbindung/kennwort: geheim hat keine Vorgabe') for x in f), f)

    def test_titelfeld_ist_janein(self):
        f = self.fehler({'benutzereinstellungen': self.be(titelFeld='kennwort')})
        self.assertTrue(any('titelFeld: „kennwort“ muss ein Ja/Nein-Feld' in x for x in f), f)

    def test_paket_kalender(self):
        self.assertEqual(pruefen.pruefe(WURZEL / 'pakete' / 'kalender_caldav', None), [])


class Stufe(unittest.TestCase):
    """Widersprüche zur Stufe für „Was Ablago darf“ (Registry #234)."""

    def pruefe(self, quelltext: bool) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            if quelltext:
                (ziel / 'code' / 'main.rs').write_text('fn main() {}\n', encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_vorlage_ohne_code(self):
        self.assertFalse(any('Abschnitt code' in f for f in self.pruefe(False)))

    def test_code_ohne_manifest(self):
        self.assertTrue(any('Ablago hielte es für „nur Vorlagen“' in f for f in self.pruefe(True)))

    @unittest.skipUnless((WURZEL / 'pakete' / 'ki_assistent' / 'code' / 'modul.wasm').exists(), 'Modul nicht gebaut')
    def test_netz_ohne_ziele(self):
        # Modul ruft dms.netz*, das Manifest nennt aber keine Ziele: Ablago führte es als „nur hier“.
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'ki_assistent'
            shutil.copytree(WURZEL / 'pakete' / 'ki_assistent', ziel)
            self.assertFalse(any('keine Ziele' in f for f in pruefen.pruefe(ziel, None)))
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['code']['netz'] = []
            for b in m['code'].get('einstellungen') or []:
                b['felder'] = [f for f in b.get('felder') or [] if f.get('typ') != 'adresse']
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            self.assertTrue(any('nutzt netz, netz_strom, netz_weiter, aber code.netz nennt keine Ziele' in f for f in pruefen.pruefe(ziel, None)))



class ErkennbarAn(unittest.TestCase):
    """„Woran man ihn erkennt“ am Mappentyp (Registry #252, DMS #937)."""

    def test_schema(self):
        import json, jsonschema
        schema = json.loads((WURZEL / 'schema' / 'inhalt.schema.json').read_text(encoding='utf-8'))
        typ = {'$ref': '#/$defs/mappentyp', '$defs': schema['$defs']}
        basis = {'schluessel': 'probe', 'name': 'Probe', 'beschreibung': 'Probe.', 'felder': [{'key': 'titel', 'label': 'Titel', 'typ': 'text'}], 'register': [{'key': 'allgemein', 'name': 'Allgemein', 'art': 'felder', 'felder': ['titel']}]}
        jsonschema.validate({**basis, 'erkennbarAn': 'Überschrift „Probe“', 'beschriftungen': {'en': {'erkennbarAn': 'Heading “Probe”'}}}, typ)
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate({**basis, 'erkennbarAn': 'x' * 301}, typ)



class Zeitraum(unittest.TestCase):
    """erkennung.endeVon und ausDatum (Registry #260, DMS #1646/#1648)."""

    TYPEN = [
        {'schluessel': 'steuerjahr', 'felder': [{'key': 'jahr', 'typ': 'text'}]},
        {'schluessel': 'beleg', 'felder': [
            {'key': 'von', 'typ': 'datum'},
            {'key': 'bis', 'typ': 'datum', 'erkennung': {'endeVon': 'von'}},
            {'key': 'steuerjahr', 'typ': 'referenz', 'ziel': 'steuerjahr', 'ausDatum': {'datumFeld': 'bis', 'zielFeld': 'jahr'}},
        ]},
    ]

    def test_gueltig(self):
        self.assertEqual(pruefen.pruefe_zeitraum(self.TYPEN, '>=0.321.0'), [])

    def test_version(self):
        self.assertTrue(any('0.321.0' in f for f in pruefen.pruefe_zeitraum(self.TYPEN, '>=0.300.0')))

    def test_falsche_felder(self):
        import copy
        typen = copy.deepcopy(self.TYPEN)
        felder = typen[1]['felder']
        felder[1]['erkennung']['endeVon'] = 'steuerjahr'
        felder[2]['ausDatum'] = {'datumFeld': 'steuerjahr', 'zielFeld': 'fehlt'}
        fehler = pruefen.pruefe_zeitraum(typen, '>=0.321.0')
        self.assertEqual(len(fehler), 3, fehler)

    def _mit_liste(self, datum_felder):
        import copy
        typen = copy.deepcopy(self.TYPEN)
        typen[1]['felder'][2]['ausDatum']['datumFeld'] = datum_felder
        return typen

    def test_liste_gueltig(self):
        """DMS #1730: mehrere Datumsfelder, das erste gefüllte zählt (ab 0.353.0)."""
        self.assertEqual(pruefen.pruefe_zeitraum(self._mit_liste(['bis', 'von']), '>=0.353.0'), [])

    def test_liste_version(self):
        fehler = pruefen.pruefe_zeitraum(self._mit_liste(['bis', 'von']), '>=0.321.0')
        self.assertTrue(any('0.353.0' in f for f in fehler), fehler)

    def test_liste_falsch(self):
        self.assertEqual(len(pruefen.pruefe_zeitraum(self._mit_liste(['bis', 'steuerjahr']), '>=0.353.0')), 1)
        self.assertEqual(len(pruefen.pruefe_zeitraum(self._mit_liste(['bis', 'bis']), '>=0.353.0')), 1)
        self.assertEqual(len(pruefen.pruefe_zeitraum(self._mit_liste([]), '>=0.353.0')), 1)



class Erkennungswoerter(unittest.TestCase):
    """erkennung.woerter (DMS #1714, ab 0.335.0) und genauigkeit monat (DMS #1722, ab 0.336.0); Registry #277."""

    TYPEN = [{'schluessel': 'hu', 'felder': [
        {'key': 'km', 'typ': 'zahl', 'erkennung': {'woerter': {'vor': ['(4)', 'km-Stand']}}},
        {'key': 'ergebnis', 'typ': 'auswahl', 'optionen': ['ohne Mängel', 'geringe Mängel'],
         'erkennung': {'art': 'auswahl', 'woerter': {'vor': ['(7)'], 'jeOption': {'ohne Mängel': ['ohne festgestellte Mängel']}}}},
        {'key': 'naechste', 'typ': 'datum', 'genauigkeit': 'monat'},
    ]}]

    def test_gueltig(self):
        self.assertEqual(pruefen.pruefe_woerter_und_genauigkeit(self.TYPEN, '>=0.336.0'), [])

    def test_versionen(self):
        fehler = pruefen.pruefe_woerter_und_genauigkeit(self.TYPEN, '>=0.334.0')
        self.assertTrue(any('0.335.0' in f for f in fehler), fehler)
        self.assertTrue(any('0.336.0' in f for f in fehler), fehler)
        fehler = pruefen.pruefe_woerter_und_genauigkeit(self.TYPEN, '>=0.335.0')
        self.assertEqual([f for f in fehler if '0.335.0' in f], [])
        self.assertTrue(any('0.336.0' in f for f in fehler), fehler)

    def test_falsche_felder(self):
        typen = [{'schluessel': 'x', 'felder': [
            {'key': 'ziel', 'typ': 'referenz', 'erkennung': {'woerter': {'vor': ['Kunde']}}},
            {'key': 'text', 'typ': 'text', 'erkennung': {'woerter': {'jeOption': {'a': ['abc']}}}},
            {'key': 'wahl', 'typ': 'auswahl', 'optionen': ['ja'], 'erkennung': {'woerter': {'jeOption': {'nein': ['nicht']}}}},
            {'key': 'name', 'typ': 'text', 'genauigkeit': 'monat'},
        ]}]
        fehler = pruefen.pruefe_woerter_und_genauigkeit(typen, '>=0.336.0')
        self.assertEqual(len(fehler), 4, fehler)

    def test_schema(self):
        import jsonschema
        schema = json.loads((WURZEL / 'schema' / 'inhalt.schema.json').read_text(encoding='utf-8'))
        typ = {'$ref': '#/$defs/mappentyp', '$defs': schema['$defs']}
        basis = {'schluessel': 'probe', 'name': 'Probe', 'beschreibung': 'Probe.',
                 'register': [{'key': 'allgemein', 'name': 'Allgemein', 'art': 'felder', 'felder': ['f']}]}
        gut = {'key': 'f', 'label': 'F', 'typ': 'auswahl', 'optionen': ['ohne Mängel'],
               'erkennung': {'woerter': {'vor': ['(7)'], 'jeOption': {'ohne Mängel': ['keine Mängel']}}}}
        jsonschema.validate({**basis, 'felder': [gut]}, typ)
        jsonschema.validate({**basis, 'felder': [{'key': 'f', 'label': 'F', 'typ': 'datum', 'genauigkeit': 'monat'}]}, typ)
        for schlecht in ({**gut, 'erkennung': {'woerter': {'vor': ['GM']}}},          # unter 3 Zeichen zählt in Ablago nicht
                         {**gut, 'erkennung': {'woerter': {'nach': ['Ergebnis']}}},
                         {'key': 'f', 'label': 'F', 'typ': 'datum', 'genauigkeit': 'jahr'}):
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.validate({**basis, 'felder': [schlecht]}, typ)

    def test_fahrzeuge_hu(self):
        """Registry #277: „ohne festgestellte Mängel“ führt zu „ohne Mängel“, nicht zu „geringe Mängel“ aus der Erläuterung."""
        typen = yaml.safe_load((WURZEL / 'pakete' / 'fahrzeuge' / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
        hu = {f['key']: f for f in next(t for t in typen if t['schluessel'] == 'hauptuntersuchung')['felder']}
        je = hu['ergebnis']['erkennung']['woerter']['jeOption']
        self.assertIn('ohne festgestellte Mängel', je['ohne Mängel'])
        self.assertIn('ohne erkennbare Mängel', je['ohne Mängel'])
        alle = {w.lower(): o for o, l in je.items() for w in l}
        self.assertEqual(len(alle), sum(len(l) for l in je.values()), 'ein Wort gehört zu zwei Optionen')
        self.assertIn('(4)', hu['kilometerstand']['erkennung']['woerter']['vor'])
        self.assertEqual(hu['naechste_hu']['genauigkeit'], 'monat')


class ErkennbarAnOffiziell(unittest.TestCase):
    """Jeder Mappentyp der offiziellen Pakete, der aus Post kommen kann, sagt, woran man ihn erkennt (Registry #254)."""

    def test_alle_typen(self):
        fehlt, zu_lang = [], []
        for datei in sorted((WURZEL / 'pakete').glob('*/inhalt/mappentypen.yaml')):
            for t in yaml.safe_load(datei.read_text(encoding='utf-8')) or []:
                if t.get('inSuche') is False or t.get('ausPost') is False or t.get('gehoertZu'):
                    continue
                name = f'{datei.parent.parent.name}:{t["schluessel"]}'
                texte = [t.get('erkennbarAn'), ((t.get('beschriftungen') or {}).get('en') or {}).get('erkennbarAn')]
                if not all(texte):
                    fehlt.append(name)
                elif any(len(x) > 200 for x in texte):
                    zu_lang.append(name)
        self.assertEqual(fehlt, [], 'ohne erkennbarAn (de/en)')
        self.assertEqual(zu_lang, [], 'länger als 200 Zeichen (die Klassifizierung nutzt nur 200)')

    # Wie Ablago die Wörter zählt (shared/src/klassifizierung.ts, erkennbarImText): ab 4 Buchstaben, ohne Füllwörter.
    FUELL = set('oder und auch eine einer eines einem einen der die das den dem des mit ohne von vom bis für fuer auf aus als zum '
                'zur bei nach über ueber unter steht stehen enthält enthaelt meist immer oben unten oft'.split())

    @classmethod
    def angaben(cls, text):
        """Angaben wie in Ablago (shared/src/klassifizierung.ts, `angaben`, dms#1793): Abschnitte trennen „:“, „;“ und „mit“.
        Eine Aufzählung mit „oder“ ganz vorn sind die Dokumentarten und zählt als eine Angabe (dms#2012: jede davon zählt
        als Überschrift); dahinter ist „IBAN oder Kontonummer“ eine Angabe, sonst zählt jedes Wort für sich."""
        woerter = lambda x: {w for w in re.split(r'[^\w]+', x) if len(w) >= 4 and w not in cls.FUELL and not w.isdigit()}
        erg = set()
        for i, abschnitt in enumerate(re.split(r'[:;]|\s(?:mit|with)\s', text.lower())):
            oder = re.compile(r'\s(?:oder|or)\s')
            teile = [abschnitt] if i == 0 and oder.search(abschnitt) else abschnitt.split(',')
            for teil in teile:
                if oder.search(teil):
                    erg.add(tuple(sorted(w for x in re.split(r',|\s(?:oder|or)\s' if i == 0 else oder, teil) for w in woerter(x))))
                else:
                    erg.update((w,) for w in woerter(teil))
        return erg

    def test_kurz(self):
        """Höchstens acht Angaben: Unter 30 % Treffern spricht der Text gegen den Typ (Registry #267)."""
        lang = []
        for datei in sorted((WURZEL / 'pakete').glob('*/inhalt/mappentypen.yaml')):
            for t in yaml.safe_load(datei.read_text(encoding='utf-8')) or []:
                n = len(self.angaben(t.get('erkennbarAn') or ''))
                if n > 8:
                    lang.append(f'{datei.parent.parent.name}:{t["schluessel"]} ({n})')
        self.assertEqual(lang, [], 'erkennbarAn mit mehr als acht Angaben')

    def test_angaben_wie_ablago(self):
        self.assertEqual(len(self.angaben('Impfpass, Mutterpass oder Untersuchungsheft: Eintrag, Stempel')), 3)
        self.assertEqual(len(self.angaben('Kontoauszug mit Kontostand, Buchungen, Saldo und Wertstellung')), 5)
        self.assertEqual(len(self.angaben('Vertrag mit Vertragsnummer, Beginn oder Laufzeit, Preis oder Tarif, Kündigung')), 5)


class AuswahllisteNieAusPost(unittest.TestCase):
    """Eine Auswahlliste (inSuche: false) mit Dokumentenregister kommt nie aus Post (Registry #270)."""

    def test_alle_typen(self):
        offen = []
        for datei in sorted((WURZEL / 'pakete').glob('*/inhalt/mappentypen.yaml')):
            for t in yaml.safe_load(datei.read_text(encoding='utf-8')) or []:
                dokumente = any(r.get('art') == 'dokumente' for r in t.get('register') or [])
                if t.get('inSuche') is False and dokumente and t.get('ausPost') is not False:
                    offen.append(f'{datei.parent.parent.name}:{t["schluessel"]}')
        self.assertEqual(offen, [], 'Auswahlliste ohne ausPost: false')


class FeldVerknuepft(unittest.TestCase):
    """Dann-Karte „Feld in verknüpfter Mappe setzen“ (DMS #1557, Registry #227)."""

    TYPEN = {'hu': [{'key': 'fahrzeug', 'typ': 'referenz'}, {'key': 'naechste', 'typ': 'datum'}]}
    AUTO = [{'schluessel': 'a', 'name': 'A', 'wenn': {'art': 'mappe.geaendert', 'typ': 'hu', 'felder': ['naechste']},
             'dann': [{'art': 'feld_verknuepft', 'ueber': 'fahrzeug', 'werte': {'faellig': '{naechste}'}, 'nur_wenn': 'spaeter'}]}]

    def test_gueltig(self):
        f = pruefen.pruefe_automatisierungen(self.AUTO, self.TYPEN, 'p', set(), '>=0.323.0')
        self.assertFalse([x for x in f if 'dann' in x], f)

    def test_fehler(self):
        import copy
        a = copy.deepcopy(self.AUTO)
        a[0]['dann'][0].update(ueber='fehlt', nur_wenn='bald')
        f = ' '.join(pruefen.pruefe_automatisierungen(a, self.TYPEN, 'p', set(), '>=0.300.0'))
        for teil in ('0.323.0', 'ueber', 'nur_wenn'):
            self.assertIn(teil, f)


class AuskunftKarte(unittest.TestCase):
    """Dann-Karte „Auskunftsanfrage melden“ und Wenn-Karte „Zustand einer Auskunft geändert“ (DMS #669, Registry #107)."""

    TYPEN = {'ersuchen': [{'key': 'person', 'typ': 'referenz'}, {'key': 'eingang', 'typ': 'datum'}, {'key': 'kanal', 'typ': 'auswahl'},
                          {'key': 'zustand', 'typ': 'auswahl'}]}
    AUTO = [{'schluessel': 'a', 'name': 'A', 'wenn': {'art': 'mappe.angelegt', 'typ': 'ersuchen'},
             'dann': [{'art': 'auskunft', 'was': 'melden', 'person': 'person', 'eingang': 'eingang', 'kanal': 'kanal'}]},
            {'schluessel': 'b', 'name': 'B', 'wenn': {'art': 'auskunft.zustand', 'typ': 'ersuchen'},
             'dann': [{'art': 'feld', 'werte': {'zustand': '{auskunft_zustand}'}}]}]

    def test_gueltig(self):
        self.assertEqual(pruefen.pruefe_automatisierungen(self.AUTO, self.TYPEN, 'p', set(), '>=0.350.0'), [])

    def test_fehler(self):
        import copy
        a = copy.deepcopy(self.AUTO)
        a[0]['dann'][0].update(person='kanal', eingang='kanal', was='bald')
        f = ' '.join(pruefen.pruefe_automatisierungen(a, self.TYPEN, 'p', set(), '>=0.349.0'))
        for teil in ('0.350.0', 'kein Verweisfeld', 'kein Datumsfeld', 'melden oder zurueckziehen', 'Zustand einer Auskunft'):
            self.assertIn(teil, f)



class Regionspaket(unittest.TestCase):
    """inhalt.region (Registry #244, Ablago #1696): Land, Regionen, Feiertage wie beim Installieren."""

    DATEI = WURZEL / 'pakete' / 'region_de' / 'inhalt' / 'region.yaml'

    def daten(self):
        return yaml.safe_load(self.DATEI.read_text(encoding='utf-8'))

    def test_region_deutschland_fehlerfrei(self):
        self.assertEqual(pruefen.pruefe_region(self.daten(), '>=0.355.0', self.DATEI.stat().st_size), [])
        self.assertEqual(len(self.daten()['regionen']), 16)

    def test_hinweise_auf_werbung(self):
        d = self.daten()
        self.assertTrue(any('0.355.0' in x for x in pruefen.pruefe_region(d, '>=0.333.0', 1000)))
        d['werbung'] = ['ab', 'Coupon', 'coupon', 7]
        f = pruefen.pruefe_region(d, '>=0.355.0', 1000)
        self.assertEqual(len(f), 3, f)
        self.assertTrue(any('„coupon“ steht doppelt' in x for x in f), f)
        del d['werbung']
        self.assertEqual(pruefen.pruefe_region(d, '>=0.333.0', 1000), [])

    def test_zu_altes_ablago_und_zu_gross(self):
        f = pruefen.pruefe_region(self.daten(), '>=0.300.0', 70 * 1024)
        self.assertTrue(any('0.333.0' in x for x in f))
        self.assertTrue(any('64 KB' in x for x in f))

    def test_fehlerhafte_regeln(self):
        d = self.daten()
        d['feiertage'] += [
            {'name': {'de': 'Zwei Angaben'}, 'datum': '05-01', 'ostern': 1},
            {'name': {'de': 'Schalttag'}, 'datum': '02-29'},
            {'name': {'de': 'Unbekannte Region'}, 'datum': '05-02', 'regionen': ['XX']},
            {'name': {'en': 'Ohne Deutsch'}, 'datum': '05-03', 'farbe': 'rot'},
        ]
        d['regionen'].append({'id': 'BW', 'name': {'de': 'Doppelt'}})
        f = '\n'.join(pruefen.pruefe_region(d, '>=0.333.0', 1000))
        for erwartet in ('genau eine Angabe', '„02-29“', 'Region „XX“', 'name.de fehlt', 'unbekannte Angabe farbe', 'id doppelt'):
            self.assertIn(erwartet, f)

    def test_falsches_land(self):
        self.assertTrue(pruefen.pruefe_region({'land': 'Deutschland', 'regionen': [], 'feiertage': []}, '>=0.333.0', 10))
        self.assertTrue(pruefen.pruefe_region([], '>=0.333.0', 10))


class NotfallUebersicht(unittest.TestCase):
    """inhalt.notfall (Registry #372, Ablago #2279): Seite „Im Notfall“ an einer Person, wie beim Installieren."""

    def paket(self, name):
        ordner = WURZEL / 'pakete' / name
        typen = yaml.safe_load((ordner / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
        return yaml.safe_load((ordner / 'inhalt' / 'notfall.yaml').read_text(encoding='utf-8')), typen

    def test_pakete_fehlerfrei(self):
        for name in ('verfuegungen', 'vollmachten', 'gesundheit'):
            daten, typen = self.paket(name)
            self.assertEqual(pruefen.pruefe_notfall(daten, '>=0.355.0', typen), [], name)

    def test_zu_altes_ablago(self):
        daten, typen = self.paket('verfuegungen')
        self.assertTrue(any('0.355.0' in x for x in pruefen.pruefe_notfall(daten, '>=0.323.0', typen)))

    def test_fehler(self):
        daten, typen = self.paket('verfuegungen')
        daten[0].update(person=['art'], felder=['art', 'gibtsnicht'], nur={'feld': 'art', 'werte': ['Kaufvertrag']},
                        hinweis='Siehe [hier](http://example.org).', farbe='rot')
        daten.append({'typ': 'fremd', 'person': ['fuer'], 'felder': ['art']})
        f = '\n'.join(pruefen.pruefe_notfall(daten, '>=0.355.0', typen))
        for erwartet in ('unbekannte Angabe farbe', '„art“ ist kein Verweisfeld', 'Feld „gibtsnicht“', 'Kaufvertrag steht nicht',
                         'nur mit https', 'typ „fremd“'):
            self.assertIn(erwartet, f)
        self.assertTrue(pruefen.pruefe_notfall({'typ': 'verfuegung'}, '>=0.355.0', typen))


class Steckbriefe(unittest.TestCase):
    """inhalt.steckbriefe (Ablago #2331): Standardbriefe, wie beim Installieren."""

    def paket(self, name):
        ordner = WURZEL / 'pakete' / name / 'inhalt'
        lies = lambda datei: yaml.safe_load((ordner / datei).read_text(encoding='utf-8'))
        return lies('steckbriefe.yaml'), lies('mappentypen.yaml')

    def laenderteil(self, land):
        ordner = WURZEL / 'pakete' / f'aemter.{land}' / 'inhalt'
        lies = lambda datei: yaml.safe_load((ordner / datei).read_text(encoding='utf-8'))
        return lies('steckbriefe.yaml'), [], 'aemter', lies('typzusaetze.yaml')

    def test_mappentypen_des_ergaenzten_pakets(self):
        for land in ('de', 'at'):
            self.assertEqual(pruefen.pruefe_steckbriefe(*self.laenderteil(land)), [], land)
        briefe, *_, zusaetze = self.laenderteil('at')
        self.assertTrue(any('„Pension“ steht nicht' in x for x in pruefen.pruefe_steckbriefe(briefe, [], 'aemter')))
        self.assertTrue(any('kein Mappentyp' in x for x in pruefen.pruefe_steckbriefe(briefe, [], None, zusaetze)))

    def test_erfundene_briefe(self):
        with tempfile.TemporaryDirectory() as tmp:
            ordner = Path(tmp)
            (ordner / 'tests').mkdir()
            brief = {'name': 'Post', 'text': 'Finanzamt\nBescheid\nKennwort eins, Kennwort zwei'}
            steckbrief = {'schluessel': 'x', 'titel': ['Bescheid'], 'aussteller': ['Finanzamt'], 'merkmale': ['Kennwort eins', 'Kennwort zwei']}
            for b, passt in (({**brief, 'steckbrief': 'x'}, True), (brief, False), ({**brief, 'steckbrief': 'y'}, False)):
                (ordner / 'tests' / 'briefe.yaml').write_text(yaml.safe_dump([b], allow_unicode=True), encoding='utf-8')
                self.assertEqual(pruefen.pruefe_briefe(ordner, [steckbrief]) == [], passt, b)
        self.assertEqual(pruefen.steckbriefe_im_text('Der Bescheid vom Finanzamt: Kennwort eins, Kennwort zwei.', [steckbrief]), [])

    def test_pakete_fehlerfrei(self):
        for name in ('fahrzeuge', 'finanzen', 'haushalt'):
            self.assertEqual(pruefen.pruefe_steckbriefe(*self.paket(name)), [], name)

    def test_fehler(self):
        daten, typen, *rest = self.laenderteil('de')
        daten[0].update(typ='fremd', farbe='rot', titel=['ab'], mindestens=1)
        daten[1].update(schluessel=daten[2]['schluessel'], merkmale=['Kfz-Steuer', 'kfz steuer', 'Zahlbetrag'], mindestens=2,
                        werte={'art': 'Gibtsnicht', 'betrag': 'x'}, woerter={'von': ['Absender'], 'fehlt': ['Wort']}, offen=['art'])
        f = '\n'.join(pruefen.pruefe_steckbriefe(daten, typen, *rest))
        for erwartet in ('unbekannte Angabe farbe', 'typ „fremd“', '[1]: titel: erwartet eine Liste', 'mindestens als Zahl von 2',
                         'steht doppelt', '„Gibtsnicht“ steht nicht', '„betrag“ ist kein Auswahlfeld', 'Feld „von“', 'Feld „fehlt“', 'offen: „art“'):
            self.assertIn(erwartet, f)
        self.assertTrue(pruefen.pruefe_steckbriefe({'typ': 'bescheid'}, typen))


class Typzusaetze(unittest.TestCase):
    """inhalt.typzusaetze (Registry #426, Ablago #2441): Ein Länderteil gibt nur dazu, und nur, wo es das Ziel gibt."""

    def pruefe(self, feld=None, **typ):
        z = {'typ': 'aemter:bescheid', 'felder': [{'key': 'art', **(feld or {})}], **typ}
        return '\n'.join(pruefen.pruefe_typzusaetze([z], 'aemter', '>=0.357.0'))

    def test_pakete_fehlerfrei(self):
        for land in ('de', 'at'):
            ordner = WURZEL / 'pakete' / f'aemter.{land}'
            z = yaml.safe_load((ordner / 'inhalt/typzusaetze.yaml').read_text(encoding='utf-8'))
            self.assertEqual(pruefen.pruefe_typzusaetze(z, 'aemter', '>=0.357.0') + pruefen.ohne_rechtsquelle(z, ordner), [], land)
            self.assertTrue(pruefen.ohne_rechtsquelle(z, WURZEL / 'pakete' / 'basis'), 'Frist ohne Quelle')

    def test_ziel_muss_es_geben(self):
        self.assertIn('kein Mappentyp', self.pruefe(typ='aemter:gibtsnicht'))
        self.assertIn('kein Mappentyp', self.pruefe(typ='finanzen:steuerjahr'))
        self.assertIn('Feld „farbe“', self.pruefe({'key': 'farbe'}))
        self.assertIn('vor: „Mitte“', self.pruefe({'vor': 'Mitte'}))
        self.assertIn('„Rente“ ist kein Auswahlwert', self.pruefe({'woerter': {'jeOption': {'Rente': ['Rentenbescheid']}}}))

    def test_nur_dazu(self):
        self.assertIn('unbekannte Angabe entfernen', self.pruefe({'entfernen': ['Steuer']}))
        self.assertIn('Steuer gibt es dort schon', self.pruefe({'optionen': ['Steuer']}))
        self.assertIn('nur an einem Auswahlfeld', self.pruefe({'key': 'betrag', 'optionen': ['x']}))

    def test_englisch_und_laenge(self):
        self.assertIn('ohne englischen Namen: Pension', self.pruefe({'optionen': ['Pension']}))
        self.assertIn('hilfe ohne englische', self.pruefe({'hilfe': 'Kurz.'}))
        self.assertIn('nicht in 300 Zeichen', self.pruefe(erkennbarAn=[f'Bescheid Nummer {i} mit langem Namen' for i in range(9)]))

    def test_nur_ergaenzungen_ab_0_357(self):
        self.assertIn('ergaenzt im Manifest', pruefen.pruefe_typzusaetze([], None, '>=0.357.0')[0])
        self.assertIn('erst ab 0.357.0', pruefen.pruefe_typzusaetze([{'typ': 'aemter:bescheid'}], 'aemter', '>=0.356.0')[0])


class Laenderpass(unittest.TestCase):
    """laender.json (Registry #426): welches Land welche Stempel hat – Quelle für ablago.app/laender."""

    def test_form_und_pakete(self):
        daten = json.loads((WURZEL / 'laender.json').read_text(encoding='utf-8'))
        schema = json.loads((WURZEL / 'schema/laender.schema.json').read_text(encoding='utf-8'))
        self.assertEqual(pruefen.schema_fehler(pruefen.Draft202012Validator(schema), daten, 'laender.json'), [])
        laender = [x['land'] for x in daten['laender']]
        self.assertEqual(len(laender), len(set(laender)))
        ids = pruefen.lies_ids((WURZEL / 'werkzeuge/ids.txt').read_text(encoding='utf-8'))
        for x in daten['laender']:
            self.assertEqual([p for p in x['pakete'] if p not in ids], [], x['land'])


class FristenOrdner(unittest.TestCase):
    """Elternsicht aus einer Abhängigkeit und Ordner ohne typen (dms-registry #231, DMS #1517/#1518)."""

    ORDNER = WURZEL / 'pakete' / 'vertraege'

    def pruefe(self, s, abh=('basis',), dms='>=0.341.0'):
        return pruefen.pruefe_sicht_eltern(s, {'vertraege'}, set(abh), self.ORDNER, dms)

    def test_ordner_unter_basis(self):
        self.assertEqual(self.pruefe({'schluessel': 'fristen_vertraege', 'name': 'Verträge', 'eltern': 'basis:fristen'}), [])

    def test_ohne_abhaengigkeit(self):
        f = self.pruefe({'schluessel': 'x', 'name': 'x', 'eltern': 'basis:fristen', 'typen': ['vertrag']}, abh=())
        self.assertTrue(any('nicht unter abhaengigkeiten' in x for x in f), f)

    def test_unbekannte_ansicht_der_abhaengigkeit(self):
        f = self.pruefe({'schluessel': 'x', 'name': 'x', 'eltern': 'basis:gibtsnicht', 'typen': ['vertrag']})
        self.assertTrue(any('gibt es im Paket „basis“ nicht' in x for x in f), f)

    def test_zu_altes_ablago(self):
        f = self.pruefe({'schluessel': 'x', 'name': 'x', 'eltern': 'basis:fristen'}, dms='>=0.321.0')
        self.assertTrue(any('erst ab 0.341.0' in x and 'anderen Paket' in x for x in f), f)
        self.assertTrue(any('Ordner' in x for x in f), f)

    def test_lokale_eltern_wie_bisher(self):
        self.assertEqual(self.pruefe({'schluessel': 'x', 'name': 'x', 'eltern': 'vertraege', 'typen': ['vertrag']}, dms='>=0.321.0'), [])
        f = self.pruefe({'schluessel': 'x', 'name': 'x', 'eltern': 'fehlt', 'typen': ['vertrag']})
        self.assertTrue(any('Elternsicht „fehlt“ fehlt' in x for x in f), f)

if __name__ == '__main__':
    unittest.main()


def _leb(n: int) -> bytes:
    b = bytearray()
    while True:
        x = n & 0x7f; n >>= 7
        b.append(x | (0x80 if n else 0))
        if not n:
            return bytes(b)


def _name(t: str) -> bytes:
    return _leb(len(t.encode())) + t.encode()


def _modul(importe, exporte) -> bytes:
    """Kleines Modul nur mit Import- und Exportabschnitt (für wasm.pruefe)."""
    imp = _leb(len(importe))
    for modul, name, art in importe:
        imp += _name(modul) + _name(name) + {'function': b'\x00\x00', 'memory': b'\x02\x00\x01'}[art]
    exp = _leb(len(exporte))
    for name in exporte:
        exp += _name(name) + b'\x00\x00'
    return b'\0asm\x01\0\0\0' + b'\x02' + _leb(len(imp)) + imp + b'\x07' + _leb(len(exp)) + exp


class Modul(unittest.TestCase):
    def test_abi(self):
        import wasm
        gut = _modul([('env', 'memory', 'memory'), ('dms', 'log', 'function'), ('wasi_snapshot_preview1', 'fd_write', 'function')], ['dms_puffer', 'dms_ereignis'])
        self.assertEqual(wasm.pruefe(gut), [])
        self.assertTrue(any('unbekannte Importe env.system' in f for f in wasm.pruefe(_modul([('env', 'memory', 'memory'), ('env', 'system', 'function')], ['dms_puffer', 'dms_ereignis']))))
        self.assertTrue(any('importiert keinen Speicher' in f for f in wasm.pruefe(_modul([('dms', 'log', 'function')], ['dms_puffer', 'dms_ereignis']))))
        self.assertTrue(any('dms_ereignis fehlt' in f for f in wasm.pruefe(_modul([('env', 'memory', 'memory')], ['dms_puffer']))))
        # netz_strom, netz_weiter, teil (DMS #444) sind bekannt; welche das Modul nutzt, liefert dms_importe.
        neu = _modul([('env', 'memory', 'memory'), ('dms', 'netz_strom', 'function'), ('dms', 'teil', 'function')], ['dms_puffer', 'dms_ereignis'])
        self.assertEqual(wasm.pruefe(neu), [])
        self.assertEqual(wasm.dms_importe(neu), {'netz_strom', 'teil'})
        self.assertTrue(any('kein WebAssembly' in f for f in wasm.pruefe(b'kein wasm')))

    def test_bauen_sh_pflicht(self):
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['code'] = {'sprache': 'c', 'quelle': 'code/', 'rechte': {}}
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'code' / 'a.c').write_text('int x;\n', encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            self.assertEqual(pruefen.pruefe(ziel, None), [])
            (ziel / 'code' / 'bauen.sh').unlink()
            self.assertTrue(any('bauen.sh fehlt' in f for f in pruefen.pruefe(ziel, None)))
            (ziel / 'code' / 'modul.wasm').write_bytes(b'kein wasm')
            self.assertTrue(any('kein WebAssembly' in f for f in pruefen.pruefe(ziel, None)))

    def test_eine_grenze_wie_im_dms(self):
        import json
        import katalog, sammeldatei  # noqa: E401
        self.assertEqual(pruefen.PAKET_MAX, 128 * 1024 * 1024)
        self.assertEqual(pruefen.CODE_MAX, pruefen.PAKET_MAX)
        self.assertEqual(katalog.PAKET_MAX, pruefen.PAKET_MAX)
        self.assertEqual(sammeldatei.ARCHIV_MAX, pruefen.PAKET_MAX)
        schema = json.loads((WURZEL / 'schema' / 'sammeldatei.schema.json').read_text(encoding='utf-8'))
        self.assertIn(f'"maximum": {pruefen.PAKET_MAX}', json.dumps(schema))

    def test_code_groessengrenze(self):
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['code'] = {'sprache': 'c', 'quelle': 'code/', 'rechte': {}}
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'code' / 'a.c').write_text('int x;\n', encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            (ziel / 'code' / 'daten').mkdir()
            with open(ziel / 'code' / 'daten' / 'gross.bin', 'wb') as f:
                f.truncate(pruefen.CODE_MAX + 1)
            self.assertTrue(any('höchstens 128 MB' in f for f in pruefen.pruefe(ziel, None)))


class FremdeTypen(unittest.TestCase):
    """Ansichten mit fremde_typen (DMS #656): ab 0.178.0, Kennung nach dem Muster einer Mappentyp-Kennung."""

    def paket(self, fremde, dms: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = 'probe'
            m['dms'] = dms
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            # Ab 0.177.0 braucht eine Frist eine mitgelieferte Automatisierung – hier geht es nur um fremde_typen.
            mt = ziel / 'inhalt' / 'mappentypen.yaml'
            mt.write_text('\n'.join(z for z in mt.read_text(encoding='utf-8').splitlines() if not z.strip().startswith('frist:')) + '\n', encoding='utf-8')
            sichten = yaml.safe_load((ziel / 'inhalt' / 'sichten.yaml').read_text(encoding='utf-8'))
            sichten[0]['fremde_typen'] = fremde
            (ziel / 'inhalt' / 'sichten.yaml').write_text(yaml.safe_dump(sichten, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_fremde_typen(self):
        self.assertEqual(self.paket([{'kennung': 'vertrag', 'name': 'Vertrag'}], '>=0.178.0'), [])
        alt = self.paket([{'kennung': 'vertrag', 'name': 'Vertrag'}], '>=0.177.0')
        self.assertTrue(any('fremde_typen kennt das DMS erst ab 0.178.0' in f for f in alt), alt)
        self.assertTrue(self.paket([{'kennung': 'Vertrag!'}], '>=0.178.0'))
        self.assertTrue(self.paket([{'name': 'ohne Kennung'}], '>=0.178.0'))


class Paketsprache(unittest.TestCase):
    """Registry #157: gleiche Kennungen (Hinweise für neue Felder), Text-Vorlagen, Mappentyp in genau einem Paket."""

    TYP = [{'schluessel': 'rechnung', 'name': 'Rechnung', 'felder': [
        {'key': 'absender', 'typ': 'referenz'}, {'key': 'von', 'typ': 'datum'}, {'key': 'betrag', 'typ': 'text'},
        {'key': 'an', 'typ': 'referenz'}, {'key': 'kennwort', 'typ': 'passwort'}]}]

    def test_kennungen(self):
        h = pruefen.kennung_hinweise(self.TYP, None)
        self.assertTrue(any('rechnung.absender' in x and '„von“' in x for x in h), h)
        self.assertTrue(any('rechnung.von' in x and '„beginn“' in x for x in h), h)
        self.assertTrue(any('rechnung.betrag' in x and 'hier text' in x for x in h), h)
        self.assertFalse(any('rechnung.an' in x for x in h), h)
        # nur neue Felder
        self.assertEqual(pruefen.kennung_hinweise(self.TYP, set()), [])
        self.assertEqual(len(pruefen.kennung_hinweise(self.TYP, {('rechnung', 'absender')})), 1)

    def test_neue_felder_ohne_basis(self):
        self.assertEqual(pruefen.neue_felder(WURZEL / 'pakete' / 'haushalt', None, self.TYP, None), set())

    def test_vorlage_text(self):
        ok = 'Kündigung\n\nSehr geehrte Damen und Herren,\nhiermit kündige ich {vertragsnummer} von {von.name} zum {kuendigen_bis}.\n' \
             'Mehr: [Hilfe](https://help.ablago.app) oder <https://example.org/kuendigen>\n\n*Muster ohne Gewähr, keine Rechtsberatung.*\n'
        self.assertEqual(pruefen.pruefe_vorlage_text(ok.encode(), 'v.md', {'kennwort'}), [])
        for schlecht, teil in [
            ('<b>fett</b>', 'kein HTML'), ('<!-- x -->', 'kein HTML'), ('![Logo](https://example.org/l.png)', 'keine Bilder'),
            ('[x](http://example.org)', 'nur mit https'), ('[x](javascript:alert(1))', 'nur mit https'), ('siehe http://example.org', 'nur mit https://'),
            ('[a]: http://example.org', 'nur mit https'), ('Passwort: {kennwort}', 'Passwortfelder'), ('{konto.kennwort}', 'Passwortfelder')]:
            f = pruefen.pruefe_vorlage_text(schlecht.encode(), 'v.md', {'kennwort'})
            self.assertTrue(any(teil in x for x in f), (schlecht, f))
        self.assertTrue(pruefen.pruefe_vorlage_text(b'\xff\xfe', 'v.md', set()))
        self.assertTrue(pruefen.pruefe_vorlage_text(b'a' * (pruefen.VORLAGE_MAX + 1), 'v.md', set()))

    def test_vorlagen_ordner(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp)
            v = o / 'inhalt' / 'vorlagen'
            v.mkdir(parents=True)
            (v / 'kuendigung.md').write_text('Kündigung {vertragsnummer}\n', encoding='utf-8')
            self.assertEqual(pruefen.pruefe_vorlagen(o, self.TYP), [])
            (v / 'brief.docx').write_bytes(b'PK')
            (v / 'LICENSE').write_text('MIT License', encoding='utf-8')
            f = pruefen.pruefe_vorlagen(o, self.TYP)
            self.assertTrue(any('brief.docx' in x for x in f), f)
            self.assertTrue(any('LICENSE' in x for x in f), f)
            (v / 'brief.docx').unlink()
            (v / 'LICENSE').write_text('Creative Commons Attribution 4.0 International', encoding='utf-8')
            self.assertEqual(pruefen.pruefe_vorlagen(o, self.TYP), [])

    def test_mappentyp_in_einem_paket(self):
        with tempfile.TemporaryDirectory() as tmp:
            for pid in ('eins', 'zwei'):
                o = Path(tmp) / pid
                (o / 'inhalt').mkdir(parents=True)
                (o / 'manifest.yaml').write_text(yaml.safe_dump({'id': pid, 'inhalt': {'mappentypen': 'inhalt/mappentypen.yaml'}}), encoding='utf-8')
                (o / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump([{'schluessel': 'vertrag', 'name': 'Vertrag'}]), encoding='utf-8')
            h = pruefen.doppelte_typen([Path(tmp) / 'eins', Path(tmp) / 'zwei'])
            self.assertEqual(len(h), 1)
            self.assertIn('eins:vertrag', h[0])
        # Seit dms-registry #163 bringt Haushalt keinen eigenen Vertrag mehr mit – keine Ausnahme mehr.
        self.assertEqual(pruefen.doppelte_typen(sorted(p for p in (WURZEL / 'pakete').iterdir() if p.is_dir())), [])


class Kennungen(unittest.TestCase):
    """Registry #173: gleiche zusammengesetzte Kennung <paket>_<schluessel> aus zwei Paketen."""

    def paket(self, wurzel: Path, pid: str, typen: list[str], ergaenzt: str | None = None) -> Path:
        o = wurzel / pid
        (o / 'inhalt').mkdir(parents=True)
        m = {'id': pid, 'inhalt': {'mappentypen': 'inhalt/mappentypen.yaml'}}
        if ergaenzt:
            m['ergaenzt'] = ergaenzt
        (o / 'manifest.yaml').write_text(yaml.safe_dump(m), encoding='utf-8')
        (o / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump([{'schluessel': s, 'name': s} for s in typen]), encoding='utf-8')
        return o

    def test_kollision(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.paket(Path(tmp), 'haus', ['garten_pflanze'])
            b = self.paket(Path(tmp), 'haus_garten', ['pflanze'])
            f, h = pruefen.kennungs_kollisionen([a, b])
            self.assertEqual(len(f), 1, f)
            self.assertIn('haus_garten_pflanze', f[0])
            self.assertTrue(any('haus_garten' in x for x in h), h)

    def test_ergaenzung_ohne_hinweis(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.paket(Path(tmp), 'texterkennung', [])
            b = self.paket(Path(tmp), 'texterkennung_fra', [], ergaenzt='texterkennung')
            self.assertEqual(pruefen.kennungs_kollisionen([a, b]), ([], []))

    def test_registry_ohne_kollision(self):
        f, h = pruefen.kennungs_kollisionen(sorted(p for p in (WURZEL / 'pakete').iterdir() if p.is_dir()))
        self.assertEqual(f, [])
        self.assertEqual(h, [])


class IdsNurEinmal(unittest.TestCase):
    """Registry #173: Eine Paket-Id gehört für immer zu einem Paket (werkzeuge/ids.txt)."""

    def paket(self, wurzel: Path, pid: str) -> Path:
        o = wurzel / pid
        o.mkdir(parents=True)
        (o / 'manifest.yaml').write_text(yaml.safe_dump({'id': pid}), encoding='utf-8')
        return o

    def test_registry(self):
        self.assertEqual(pruefen.id_pruefung(sorted(p for p in (WURZEL / 'pakete').iterdir() if (p / 'manifest.yaml').exists()), None), [])

    def test_neue_id_eintragen(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = self.paket(Path(tmp), 'garten')
            self.assertTrue(any('ids.txt eintragen' in x for x in pruefen.id_pruefung([o], None, 'haus\n')))
            self.assertEqual(pruefen.id_pruefung([o], None, 'haus\ngarten\n'), [])

    def test_nie_streichen(self):
        self.assertTrue(any('gestrichen' in x for x in pruefen.id_pruefung([], 'x', 'haus\n', 'haus\nalt\n')))

    def test_ergaenzung_nur_vom_selben_herausgeber(self):
        with tempfile.TemporaryDirectory() as tmp:
            for pid, wer in (('haupt', ''), ('haupt.a', 'herausgeber: app.ablago'), ('haupt.b', 'herausgeber: org.example')):
                (Path(tmp) / pid).mkdir()
                (Path(tmp) / pid / 'manifest.yaml').write_text(f'id: {pid}\n{wer}\n', encoding='utf-8')
            ids = 'haupt\nhaupt.a\nhaupt.b\n'
            self.assertEqual(pruefen.id_pruefung([Path(tmp) / 'haupt.a'], None, ids), [])
            self.assertTrue(any('Herausgeber des Hauptpakets' in x for x in pruefen.id_pruefung([Path(tmp) / 'haupt.b'], None, ids)))

    def test_alte_id_fuer_neues_paket(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = self.paket(Path(tmp), 'alt')
            f = pruefen.id_pruefung([o], 'x', '# Kommentar\nalt\n', 'alt\n', gab_es=lambda pid: False)
            self.assertTrue(any('schon vergeben' in x for x in f), f)
            self.assertEqual(pruefen.id_pruefung([o], 'x', 'alt\n', 'alt\n', gab_es=lambda pid: True), [])


class Laender(unittest.TestCase):
    """Länder, für die ein Paket gemacht ist (Registry #423)."""
    def test_form(self):
        regel = pruefen.Draft202012Validator(pruefen.SCHEMA_MANIFEST['properties']['laender'])
        for gut in (['DE'], ['AT', 'CH']):
            self.assertEqual(list(regel.iter_errors(gut)), [])
        for falsch in ('DE', [], ['de'], ['UK'], ['XX'], ['DE', 'DE'], ['Deutschland']):
            self.assertTrue(list(regel.iter_errors(falsch)), falsch)


class Dienst(unittest.TestCase):
    """Anbieter und Kosten eines Dienstes im Internet (Registry #420)."""
    FREI = {'anbieter': 'Beispielamt', 'ort': 'Deutschland', 'kosten': ['kostenlos'], 'datenschutz': 'https://example.org/datenschutz'}
    ABO = {**FREI, 'kosten': ['freikontingent', 'abo'], 'preise': 'https://example.org/preise',
           'kostenText': {'de': '5 € im Monat', 'en': '€5 a month'}}

    NEU = {**FREI, 'impressum': 'https://example.org/impressum', 'serverstandort': 'nicht_genannt',
           'daten': {'de': 'Die Kennung.', 'en': 'The id.'}, 'auftragsverarbeitung': 'nicht_noetig'}

    def schema(self, dienst) -> bool:
        regel = pruefen.SCHEMA_MANIFEST['properties']['dienst']
        return not list(pruefen.Draft202012Validator(regel).iter_errors(dienst))

    def test_form(self):
        self.assertTrue(self.schema(self.FREI))
        self.assertTrue(self.schema(self.ABO))
        for falsch in ({**self.FREI, 'kosten': []}, {**self.FREI, 'kosten': ['kostenlos', 'abo']}, {**self.FREI, 'kosten': ['abo']},
                       {**self.FREI, 'kosten': ['guenstig']}, {**self.FREI, 'anbieter': '  '}, {**self.FREI, 'anbieter': '<b>x</b>'},
                       {**self.FREI, 'datenschutz': 'http://example.org/'}, {**self.FREI, 'datenschutz': 'https://a@example.org/'},
                       {**self.FREI, 'mehr': 1}, {**self.ABO, 'kostenText': {'de': 'nur deutsch'}},
                       {k: v for k, v in self.ABO.items() if k != 'preise'}, {k: v for k, v in self.FREI.items() if k != 'ort'}):
            self.assertFalse(self.schema(falsch), falsch)

    def test_form_der_weiteren_angaben(self):
        """Impressum, Serverstandort, gesendete Daten und Auftragsverarbeitung (#432)."""
        self.assertTrue(self.schema(self.NEU))
        self.assertTrue(self.schema({**self.NEU, 'serverstandort': 'Deutschland', 'auftragsverarbeitung': 'https://example.org/avv'}))
        for falsch in ({'impressum': 'http://example.org/'}, {'serverstandort': ' '}, {'daten': {'de': 'nur deutsch'}},
                       {'daten': 'Kennung'}, {'auftragsverarbeitung': 'nein'}, {'auftragsverarbeitung': 'http://example.org/avv'}):
            self.assertFalse(self.schema({**self.NEU, **falsch}), falsch)

    def test_pflicht_mit_fester_adresse(self):
        netz = {'code': {'netz': ['https://api.example.org']}}
        self.assertTrue(pruefen.dienst_fehlt(netz))
        self.assertEqual(pruefen.dienst_fehlt({**netz, 'dienst': self.NEU}), [])
        self.assertIn('impressum, serverstandort, daten, auftragsverarbeitung', pruefen.dienst_fehlt({**netz, 'dienst': self.FREI})[0])
        for k in pruefen.DIENST_PFLICHT:
            self.assertIn(k, pruefen.dienst_fehlt({**netz, 'dienst': {x: v for x, v in self.NEU.items() if x != k}})[0])
        self.assertEqual(pruefen.dienst_fehlt({'code': {'netz': []}}), [])
        self.assertEqual(pruefen.dienst_fehlt({}), [])

    def test_nur_mit_netz(self):
        self.assertTrue(pruefen.dienst_ohne_netz({'dienst': self.FREI}))
        self.assertTrue(pruefen.dienst_ohne_netz({'dienst': self.FREI, 'code': {'netz': []}}))
        eigene = {'einstellungen': [{'abschnitt': 'A', 'felder': [{'schluessel': 'url', 'typ': 'adresse'}]}]}
        self.assertEqual(pruefen.dienst_ohne_netz({'dienst': self.FREI, 'code': eigene}), [])
        self.assertEqual(pruefen.dienst_ohne_netz({'dienst': self.FREI, 'code': {'benutzereinstellungen': eigene}}), [])


class KennungenNach1084(unittest.TestCase):
    """Registry #173 nach motom001/dms#1084: Ids 40 + Punkt-Zusatz 20, Schlüssel 60, herausgeber, ersetzt."""

    def paket(self, pid: str, **felder) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / pid
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m['id'] = pid
            m.pop('code', None)
            shutil.rmtree(ziel / 'code', ignore_errors=True)
            m.update(felder)
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_id_mit_punkt(self):
        neu = {'dms': '>=0.229.0', 'abhaengigkeiten': {'texterkennung': '>=2.0.0'}}
        self.assertEqual(self.paket('texterkennung.fra', ergaenzt='texterkennung', **neu), [])
        self.assertTrue(any('ergänzt das Paket vor dem Punkt' in f for f in self.paket('texterkennung.fra', **neu)))
        self.assertTrue(any('ergänzt das Paket vor dem Punkt' in f for f in self.paket('haus.fra', ergaenzt='texterkennung', **neu)))
        self.assertTrue(any('erst ab 0.229.0' in f for f in self.paket('texterkennung.fra', ergaenzt='texterkennung', dms='>=0.228.0',
                                                                      abhaengigkeiten={'texterkennung': '>=2.0.0'})))
        for falsch in ('a.b.c', 'haus..x', '.haus', 'haus.', 'haus.' + 'x' * 21):
            self.assertTrue(self.paket(falsch, dms='>=0.229.0'), falsch)

    def test_laengen(self):
        self.assertEqual(self.paket('h' * 40, dms='>=0.229.0'), [])
        self.assertTrue(any('über 20 Zeichen' in f for f in self.paket('h' * 21, dms='>=0.228.0')))
        self.assertTrue(self.paket('h' * 41, dms='>=0.229.0'))

    def test_ersetzt(self):
        self.assertEqual(self.paket('neu', dms='>=0.229.0', ersetzt='alt'), [])
        self.assertEqual(self.paket('neu', dms='>=0.229.0', ersetzt=['alt', 'aelter']), [])
        self.assertTrue(any('erst ab 0.229.0' in f for f in self.paket('neu', dms='>=0.228.0', ersetzt='alt')))
        self.assertTrue(any('nicht die eigene' in f for f in self.paket('neu', dms='>=0.229.0', ersetzt='neu')))
        self.assertTrue(self.paket('neu', dms='>=0.229.0', ersetzt=['a1', 'a2', 'a3', 'a4', 'a5', 'a6']))

    def test_herausgeber_form(self):
        for gut in ('app.ablago', 'org.example', 'io.github.beispiel-konto'):
            self.assertEqual(self.paket('probe', herausgeber=gut), [], gut)
        for falsch in ('Example', 'example', 'org.Example', 'org.xn--exmple-cua', 'xn--a.b', 'org..example', 'org.' + 'x' * 62):
            self.assertTrue(self.paket('probe', herausgeber=falsch), falsch)

    def test_herausgeber_pflicht_fuer_neue_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp) / 'probe_neu_gibtsnicht'
            o.mkdir()
            m = {'id': o.name, 'version': '1.0.0', 'dms': '>=0.1.0', 'autor': {'name': 'T', 'github': 'motom001'}}
            f = pruefen.kennungen_pruefung(o, m, None, 'HEAD', False)
            self.assertTrue(any('herausgeber fehlt' in x for x in f), f)
            # Fremder Autor (#421): app.ablago ist vorbehalten, der eigene Herausgeber geht.
            fremd = {**m, 'autor': {'name': 'T', 'github': 'Beispiel-Konto'}}
            f = pruefen.kennungen_pruefung(o, {**fremd, 'herausgeber': 'app.ablago'}, None, 'HEAD', False)
            self.assertTrue(any('vorbehalten' in x for x in f), f)
            self.assertEqual(pruefen.kennungen_pruefung(o, {**fremd, 'herausgeber': 'io.github.beispiel-konto'}, None, 'HEAD', False), [])
            self.assertEqual(pruefen.kennungen_pruefung(o, {**m, 'herausgeber': 'app.ablago'}, None, 'HEAD', False), [])
            self.assertEqual(pruefen.kennungen_pruefung(o, m, None, None, False), [])  # ohne Basis (main): katalog.py prüft
        # Unveränderte Version eines vorhandenen Pakets braucht das Feld nicht (bis zur nächsten Version).
        pdfa = yaml.safe_load((WURZEL / 'pakete' / 'pdfa' / 'manifest.yaml').read_text(encoding='utf-8'))
        self.assertFalse(pruefen.neue_version(WURZEL / 'pakete' / 'pdfa', pdfa, 'HEAD'))

    def test_lange_schluessel_brauchen_0229(self):
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp)
            (o / 'typen.yaml').write_text(yaml.safe_dump([{'schluessel': 's' * 41, 'felder': [{'key': 'k' * 45}]}]), encoding='utf-8')
            m = {'id': 'probe', 'dms': '>=0.228.0', 'inhalt': {'mappentypen': 'typen.yaml'}}
            self.assertEqual(len(pruefen.lange_schluessel(o, m)), 2)
            self.assertTrue(pruefen.kennungen_pruefung(o, m, None, None, False))
            self.assertEqual(pruefen.kennungen_pruefung(o, {**m, 'dms': '>=0.229.0'}, None, None, False), [])

    def test_umzug_in_der_id_pruefung(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp)
            for pid, m in (('texterkennung', {'id': 'texterkennung'}), ('texterkennung.fra', {'id': 'texterkennung.fra', 'ersetzt': 'texterkennung_fra'})):
                (w / pid).mkdir()
                (w / pid / 'manifest.yaml').write_text(yaml.safe_dump(m), encoding='utf-8')
            ids = 'texterkennung\ntexterkennung_fra\ntexterkennung.fra\n'
            self.assertEqual(pruefen.id_pruefung([w / 'texterkennung.fra'], None, ids), [])
            self.assertTrue(any('gab es nie' in x for x in pruefen.id_pruefung([w / 'texterkennung.fra'], None, 'texterkennung\ntexterkennung.fra\n')))
            (w / 'texterkennung_fra').mkdir()
            self.assertTrue(any('gibt es aber noch' in x for x in pruefen.id_pruefung([w / 'texterkennung.fra'], None, ids)))
            (w / 'texterkennung_fra').rmdir()
            shutil.rmtree(w / 'texterkennung')
            self.assertTrue(any('Hauptpaket' in x for x in pruefen.id_pruefung([w / 'texterkennung.fra'], None, ids)))


class Etappe15(unittest.TestCase):
    """Paketformat Etappe 15/16 (Registry #159, Entwurf): neue Bausteine und ihre Prüfungen."""

    VERTRAG = {'schluessel': 'vertrag', 'name': 'Vertrag', 'beschreibung': 'x', 'felder': [
        {'key': 'bezeichnung', 'label': 'Bezeichnung', 'typ': 'text'},
        {'key': 'vertragsart', 'label': 'Vertragsart', 'typ': 'referenz', 'ziel': 'vertragsart',
         'vorbelegen': [{'von': 'mindestlaufzeit', 'nach': 'mindestlaufzeit'}]},
        {'key': 'betrifft', 'label': 'Betrifft', 'typ': 'referenz', 'ziel': ['basis:person', 'basis:organisation'], 'mehrfach': True, 'gleicherTyp': True},
        {'key': 'mindestlaufzeit', 'label': 'Mindestlaufzeit', 'typ': 'zeitraum'},
        {'key': 'betrag', 'label': 'Betrag', 'typ': 'betrag', 'negativ': True},
        {'key': 'status', 'label': 'Status', 'typ': 'text', 'berechnet': True},
        {'key': 'kaltmiete', 'label': 'Kaltmiete', 'typ': 'betrag', 'anzeigen': {'bedingungen': [{'art': 'vorgabe', 'feld': 'vertragsart', 'vorgabe': ['miete']}]}},
        {'key': 'nummer', 'label': 'Nummer', 'typ': 'zusammengesetzt', 'vorlage': '{bezeichnung} · {betrag}'},
        {'key': 'positionen', 'label': 'Positionen', 'typ': 'tabelle', 'quelle': {'typ': 'teil', 'feld': 'vertrag'}},
    ], 'register': [{'key': 'allgemein', 'name': 'Allgemein', 'art': 'felder',
                     'felder': ['bezeichnung', 'vertragsart', 'betrifft', 'mindestlaufzeit', 'betrag', 'status', 'kaltmiete', 'nummer', 'positionen'],
                     'abschnitte': [{'vor': 'kaltmiete', 'titel': 'Miete', 'anzeigen': {'modus': 'eine', 'bedingungen': [{'art': 'merkmal', 'merkmal': 'beruflich'},
                                                                                 {'art': 'feld', 'bedingung': {'feld': 'betrag', 'op': 'groesser', 'wert': {'art': 'fest', 'wert': 100}}}]}}]},
                    {'key': 'vorlagen', 'name': 'Vorlagen', 'art': 'dokumente'}]}
    ART = {'schluessel': 'vertragsart', 'name': 'Vertragsart', 'beschreibung': 'x', 'felder': [
        {'key': 'name', 'label': 'Name', 'typ': 'text'}, {'key': 'mindestlaufzeit', 'label': 'Mindestlaufzeit', 'typ': 'zeitraum'}],
        'register': [{'key': 'allgemein', 'name': 'Allgemein', 'art': 'felder', 'felder': ['name', 'mindestlaufzeit']},
                     {'key': 'vorlagen', 'name': 'Vorlagen', 'art': 'dokumente'}]}
    TEIL = {'schluessel': 'teil', 'name': 'Teil', 'beschreibung': 'x', 'gehoertZu': 'vertrag', 'felder': [
        {'key': 'vertrag', 'label': 'Vertrag', 'typ': 'referenz', 'ziel': 'vertrag', 'pflicht': True}],
        'register': [{'key': 'allgemein', 'name': 'Allgemein', 'art': 'felder', 'felder': ['vertrag']}]}
    VORGABEN = [{'kennung': 'miete', 'typ': 'vertragsart', 'werte': {'name': 'Miete', 'mindestlaufzeit': {'anzahl': 0, 'einheit': 'monate'}},
                 'vorlagen': [{'datei': 'vorlagen/kuendigung.md', 'register': 'vorlagen', 'titel': 'Kündigung'}]}]
    MANIFEST = {'id': 'probe', 'dms': '>=0.239.0', 'code': {'rechte': {'schreiben': ['vertrag']}}}

    def test_paket_nach_zeitplan(self):
        a = [{'schluessel': 'taeglich', 'name': 'Täglich prüfen', 'eingeschaltet': True, 'wenn': {'art': 'zeitplan', 'uhrzeit': '05:00', 'tage': [1, 2, 3, 4, 5, 6, 7]},
              'dann': [{'art': 'paket', 'aufgabe': 'taeglich'}]}]
        self.assertEqual(list(pruefen.inhalt_validator('automatisierungen').iter_errors(a)), [])
        self.assertEqual(pruefen.pruefe_automatisierungen(a, {}, 'probe', set(), '>=0.233.0', ('zeitplan.ausgefuehrt',)), [])
        f = '\n'.join(pruefen.pruefe_automatisierungen(a, {}, 'probe', set(), '>=0.226.0', ()))
        self.assertIn('zeitplan.ausgefuehrt', f)
        self.assertIn('erst ab', f)
        a[0]['wenn'] = {'art': 'datum', 'typ': 'x', 'feld': 'y', 'vorlauf': 1, 'einheit': 'tage'}
        self.assertTrue(any('nur mit wenn: zeitplan' in x for x in pruefen.pruefe_automatisierungen(a, {}, 'probe', set(), '>=0.233.0', ('zeitplan.ausgefuehrt',))))

    def lauf(self, typen=None, vorgaben=None, manifest=None, mit_datei=True):
        import copy
        with tempfile.TemporaryDirectory() as tmp:
            o = Path(tmp)
            if mit_datei:
                (o / 'inhalt' / 'vorlagen').mkdir(parents=True)
                (o / 'inhalt' / 'vorlagen' / 'kuendigung.md').write_text('Kündigung\n', encoding='utf-8')
            return pruefen.pruefe_etappe15(o, copy.deepcopy(manifest or self.MANIFEST), copy.deepcopy(typen or [self.VERTRAG, self.ART, self.TEIL]),
                                           copy.deepcopy(self.VORGABEN if vorgaben is None else vorgaben), [], {'basis'})

    def test_gueltig(self):
        self.assertEqual(self.lauf(), [])

    def test_schema(self):
        v = pruefen.inhalt_validator('mappentypen')
        self.assertEqual(list(v.iter_errors([self.VERTRAG, self.ART, self.TEIL])), [])
        self.assertEqual(list(pruefen.inhalt_validator('vorgaben').iter_errors(self.VORGABEN)), [])
        self.assertTrue(list(pruefen.inhalt_validator('vorgaben').iter_errors([{'ergaenzt': 'fahrzeuge:pkw', 'kennung': 'x', 'vorlagen': []}])))
        self.assertEqual(list(pruefen.inhalt_validator('vorgaben').iter_errors([{'ergaenzt': 'vertraege:miete', 'vorlagen': [{'datei': 'vorlagen/garage.md'}]}])), [])
        self.assertTrue(list(pruefen.inhalt_validator('vorgaben').iter_errors([{'ergaenzt': 'vertraege:miete', 'vorlagen': [{'datei': 'vorlagen/a.b.md'}]}])))

    def test_braucht_version(self):
        # Mindestversion je Baustein wie DMS_*_AB in Ablago; die Meldung nennt die höchste nötige.
        f = self.lauf(manifest={**self.MANIFEST, 'dms': '>=0.226.0'})
        self.assertTrue(any('Feldart zusammengesetzt kennt Ablago erst ab 0.239.0' in x for x in f), f)
        self.assertFalse(any('vorläufig' in x for x in f), f)
        for ab, was in (('0.230.0', 'mehrere Ziele'), ('0.231.0', 'berechnet'), ('0.232.0', 'Feldart tabelle'), ('0.234.0', 'vorbelegen'),
                        ('0.235.0', 'gehoertZu'), ('0.236.0', 'Vorgaben')):
            self.assertEqual(pruefen.__dict__[{'0.230.0': 'DMS_MEHRERE_ZIELE_AB', '0.231.0': 'DMS_BERECHNET_AB', '0.232.0': 'DMS_TABELLE_AB',
                                               '0.234.0': 'DMS_VORBELEGEN_AB', '0.235.0': 'DMS_TEILE_AB', '0.236.0': 'DMS_VORGABEN_AB'}[ab]],
                             tuple(int(x) for x in ab.split('.')), was)

    def test_version_je_baustein(self):
        """Was schon in Ablago ist, braucht nur die Version, in der es kam (#1035: 0.227.0, #1033: 0.228.0)."""
        typ = {'schluessel': 'abo', 'name': 'Abo', 'beschreibung': 'x', 'felder': [
            {'key': 'laufzeit', 'label': 'Laufzeit', 'typ': 'zeitraum', 'standard': 'P12M'},
            {'key': 'rabatt', 'label': 'Rabatt', 'typ': 'prozent'},
            {'key': 'notiz', 'label': 'Notiz', 'typ': 'langtext', 'anzeigen': {'bedingungen': [{'art': 'merkmal', 'merkmal': 'beruflich', 'nicht': True}]}}],
            'register': [{'key': 'a', 'name': 'A', 'art': 'felder', 'felder': ['laufzeit', 'rabatt', 'notiz']}]}
        self.assertEqual(list(pruefen.inhalt_validator('mappentypen').iter_errors([typ])), [])
        f = pruefen.pruefe_etappe15(Path('.'), {'id': 'probe', 'dms': '>=0.227.0'}, [typ], [], [], set())
        self.assertTrue(f and 'Anzeigen, wenn' in f[0] and '0.228.0' in f[0] and 'vorläufig' not in f[0], f)
        self.assertEqual(pruefen.pruefe_etappe15(Path('.'), {'id': 'probe', 'dms': '>=0.228.0'}, [typ], [], [], set()), [])

    def test_alte_schreibweise(self):
        import copy
        v = copy.deepcopy(self.VERTRAG)
        v['felder'][0]['anzeigenWenn'] = [{'merkmal': 'beruflich'}]
        self.assertTrue(any('anzeigenWenn heißt in Ablago anzeigen' in x for x in self.lauf(typen=[v, self.ART, self.TEIL])))

    def test_berechnet_braucht_schreibrecht(self):
        f = self.lauf(manifest={'id': 'probe', 'dms': '>=0.239.0', 'code': {'rechte': {'lesen': ['vertrag']}}})
        self.assertTrue(any('code.rechte.schreiben' in x for x in f), f)
        f = self.lauf(manifest={'id': 'probe', 'dms': '>=0.239.0'})
        self.assertTrue(any('nur ein Paket mit Code' in x for x in f), f)

    def test_fehler(self):
        import copy
        v = copy.deepcopy(self.VERTRAG)
        felder = {f['key']: f for f in v['felder']}
        felder['kaltmiete']['anzeigen'] = {'bedingungen': [{'art': 'feld', 'bedingung': {'feld': 'gibtsnicht', 'op': 'leer'}},
                                                           {'art': 'vorgabe', 'feld': 'vertragsart', 'vorgabe': ['unbekannt']},
                                                           {'art': 'feld', 'bedingung': {'feld': 'betrag', 'op': 'enthaelt'}},
                                                           {'art': 'verweistyp', 'feld': 'betrifft', 'typ': 'fahrzeuge:fahrzeug'}]}
        felder['nummer']['vorlage'] = '{nummer} {kennwort}'
        felder['positionen']['quelle'] = {'typ': 'teil', 'feld': 'falsch'}
        felder['vertragsart']['vorbelegen'] = [{'von': 'gibtsnicht', 'nach': 'vertragsart'}]
        teil = copy.deepcopy(self.TEIL)
        teil['felder'][0]['pflicht'] = False
        f = '\n'.join(self.lauf(typen=[v, self.ART, teil]))
        for teil_text in ('gibtsnicht“ – das Feld gibt es', 'Vorgabe „unbekannt“', 'vorlage nennt „nummer“', 'quelle.feld „falsch“',
                          'vorbelegen von „gibtsnicht“', 'vorbelegen nach „vertragsart“', 'gehoertZu',
                          'Operator „enthaelt“ gibt es dafür nicht', 'kein Ziel dieses Verweisfelds'):
            self.assertIn(teil_text, f)

    def test_ueberschrift(self):
        """dms#1901: erkennung.ueberschrift nur an Auswahl, mit jeOption, ab 0.352.0."""
        t = [{'schluessel': 'r', 'felder': [{'key': 'mahnstufe', 'typ': 'auswahl', 'optionen': ['keine', '1. Mahnung'],
                                             'erkennung': {'art': 'auswahl', 'ueberschrift': True,
                                                           'woerter': {'jeOption': {'1. Mahnung': ['1. Mahnung']}}}}]}]
        self.assertEqual(pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0'), [])
        self.assertTrue(any('0.352.0' in x for x in pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.335.0')))
        t[0]['felder'][0]['erkennung'] = {'ueberschrift': True}
        self.assertTrue(any('jeOption' in x for x in pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0')))
        t[0]['felder'][0]['typ'] = 'text'
        self.assertTrue(any('nur bei Feldart' in x for x in pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0')))

    def test_standard(self):
        """dms#1903: erkennung.standard nur an Verweisfeldern mit einem Ziel; feld Ja/Nein am Ziel, wenn eine Option; ab 0.352.0."""
        konto = {'schluessel': 'konto', 'felder': [{'key': 'standard_ueberweisung', 'typ': 'janein'}]}
        rechnung = {'schluessel': 'rechnung', 'felder': [
            {'key': 'zahlweise', 'typ': 'auswahl', 'optionen': ['Überweisung', 'bar']},
            {'key': 'konto', 'typ': 'referenz', 'ziel': 'konto',
             'erkennung': {'standard': {'feld': 'standard_ueberweisung', 'wenn': {'feld': 'zahlweise', 'wert': 'Überweisung'}}}}]}
        t = [konto, rechnung]
        self.assertEqual(pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0'), [])
        self.assertTrue(any('0.352.0' in x for x in pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.351.0')))
        # Ziel in einem anderen Paket: feld lässt sich hier nicht prüfen
        self.assertEqual(pruefen.pruefe_woerter_und_genauigkeit([rechnung], '>=0.352.0'), [])
        st = rechnung['felder'][1]['erkennung']['standard']
        st['wenn']['wert'] = 'Karte'
        st['feld'] = 'gibtsnicht'
        f = '\n'.join(pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0'))
        self.assertIn('kein Ja/Nein-Feld', f)
        self.assertIn('keine Option', f)
        st['wenn']['feld'] = 'konto'
        self.assertIn('kein Auswahlfeld', '\n'.join(pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0')))
        rechnung['felder'][1]['ziel'] = ['konto', 'depot']
        self.assertIn('genau einen Zieltyp', '\n'.join(pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0')))
        rechnung['felder'][1]['typ'] = 'text'
        self.assertIn('nur an Verweisfeldern', '\n'.join(pruefen.pruefe_woerter_und_genauigkeit(t, '>=0.352.0')))

    def test_vorbelegen_mehrere_ziele(self):
        """dms#1904: Ein Paar gilt für Zieltypen, die das Feld haben – wie im Kern; ein eigener Zieltyp ohne das Feld ist kein Fehler."""
        import copy
        v = copy.deepcopy(self.VERTRAG)
        v['felder'][1]['ziel'] = ['vertragsart', 'teil']
        self.assertFalse(any('vorbelegen' in x for x in self.lauf(typen=[v, self.ART, self.TEIL])))
        # Mit einem Ziel aus einem anderen Paket prüft das Paket nichts, was es nicht kennt.
        v['felder'][1]['vorbelegen'] = [{'von': 'abbuchung_konto', 'nach': 'mindestlaufzeit'}]
        v['felder'][1]['ziel'] = ['vertraege:vertrag', 'teil']
        self.assertFalse(any('vorbelegen von' in x for x in self.lauf(typen=[v, self.ART, self.TEIL])))
        # Nur eigene Ziele und keins hat das Feld: Fehler.
        v['felder'][1]['ziel'] = ['vertragsart', 'teil']
        self.assertTrue(any('vorbelegen von „abbuchung_konto“' in x for x in self.lauf(typen=[v, self.ART, self.TEIL])))

    def test_ziel_optional(self):
        import copy
        v = copy.deepcopy(self.VERTRAG)
        v['felder'].append({'key': 'betrifft2', 'label': 'B', 'typ': 'referenz', 'zielOptional': ['fahrzeuge:fahrzeug'], 'mehrfach': True, 'gleicherTyp': True})
        self.assertEqual(self.lauf(typen=[v, self.ART, self.TEIL]), [])
        self.assertEqual(list(pruefen.inhalt_validator('mappentypen').iter_errors([v])), [])
        v['felder'][-1]['zielOptional'] = ['vertrag']
        self.assertTrue(any('zielOptional' in x for x in self.lauf(typen=[v, self.ART, self.TEIL])))

    def test_vorgaben(self):
        f = '\n'.join(self.lauf(vorgaben=[
            {'kennung': 'a', 'typ': 'vertragsart', 'werte': {'mindestlaufzeit': 24, 'gibtsnicht': 1}, 'vorlagen': [{'datei': 'vorlagen/fehlt.md', 'register': 'allgemein'}]},
            {'kennung': 'a', 'typ': 'fremd:typ', 'werte': {}},
            {'ergaenzt': 'probe:a', 'vorlagen': [{'datei': 'vorlagen/kuendigung.md'}]}]))
        for teil_text in ('ist ein Zeitraum', '„gibtsnicht“ gibt es', 'fehlt.md fehlt', 'kein Dokumentenregister', 'Kennung doppelt',
                          '„fremd“ muss unter abhaengigkeiten', 'Vorgabe eines anderen Pakets', 'Vorgabe „unbekannt“' if False else 'Vorgabe „miete“'):
            self.assertIn(teil_text, f)


class InstallierenWieAblago(unittest.TestCase):
    """Funde vom 11.11.2026 beim Installieren in Ablago 0.244.0 (Verträge 1.0.0, Rechnungen 1.0.0)."""

    def typen(self, vertrag_zuerst: bool):
        vertrag = {'schluessel': 'vertrag', 'name': 'Vertrag', 'beschreibung': '', 'felder': [
            {'key': 'art', 'label': 'Art', 'typ': 'referenz', 'ziel': 'vertragsart'}, {'key': 'miete', 'label': 'Miete', 'typ': 'betrag'}],
            'register': [{'key': 'v', 'name': 'V', 'art': 'felder', 'felder': ['art', 'miete'],
                          'abschnitte': [{'vor': 'miete', 'titel': 'Miete', 'anzeigen': {'bedingungen': [
                              {'art': 'feld', 'bedingung': {'feld': 'art', 'op': 'leer'}, 'nicht': True}]}}]}]}
        art = {'schluessel': 'vertragsart', 'name': 'Vertragsart', 'beschreibung': '', 'felder': [{'key': 'name', 'label': 'Name', 'typ': 'text'}],
               'register': [{'key': 'a', 'name': 'A', 'art': 'felder', 'felder': ['name']},
                            {'key': 'vertraege', 'name': 'Verträge', 'art': 'verknuepfungen', 'quellen': [{'typ': 'vertrag', 'feld': 'art'}]}]}
        return [vertrag, art] if vertrag_zuerst else [art, vertrag]

    def test_reihenfolge(self):
        m = {'id': 'probe', 'dms': '>=0.239.0'}
        f = pruefen.pruefe_etappe15(Path('.'), m, self.typen(True), [], [], set())
        self.assertTrue(any('zweiten Durchgang' in x for x in f), f)
        self.assertEqual(pruefen.pruefe_etappe15(Path('.'), m, self.typen(False), [], [], set()), [])
        self.assertEqual(pruefen.installier_reihenfolge({t['schluessel']: t for t in self.typen(True)}, lambda z: z.split(':')[-1] if not z.startswith('x:') else None),
                         {'vertrag': {'art'}, 'vertragsart': set()})

    def test_verweistyp_auf_optionales_ziel(self):
        t = {'schluessel': 'rechnung', 'name': 'Rechnung', 'beschreibung': '', 'felder': [
            {'key': 'betrifft', 'label': 'betrifft', 'typ': 'referenz', 'ziel': 'rechnung', 'zielOptional': ['fahrzeuge:fahrzeug']},
            {'key': 'km', 'label': 'km', 'typ': 'zahl'}],
            'register': [{'key': 'r', 'name': 'R', 'art': 'felder', 'felder': ['betrifft', 'km'], 'abschnitte': [{'vor': 'km', 'titel': 'Fahrzeug'}]}]}
        m = {'id': 'probe', 'dms': '>=0.239.0'}
        t['register'][0]['abschnitte'][0]['anzeigen'] = {'bedingungen': [{'art': 'verweistyp', 'feld': 'betrifft', 'typ': 'fahrzeuge:fahrzeug'}]}
        self.assertTrue(any('optionales Ziel' in x for x in pruefen.pruefe_etappe15(Path('.'), m, [t], [], [], set())))
        t['register'][0]['abschnitte'][0]['anzeigen'] = {'bedingungen': [{'art': 'feld', 'bedingung': {'feld': 'betrifft', 'op': 'zeigtAufTyp', 'wert': {'art': 'fest', 'wert': ['fahrzeuge:fahrzeug']}}}]}
        self.assertEqual(pruefen.pruefe_etappe15(Path('.'), m, [t], [], [], set()), [])
        self.assertEqual(list(pruefen.inhalt_validator('mappentypen').iter_errors([t])), [])


class Ablaufvorlagen(unittest.TestCase):
    """inhalt.ablaufvorlagen (DMS #1044): nur die Karte „aufgabe“, Empfänger ohne feste Personen, Fragen passend zum
    Wann, ersetzt nur Vorlagen von Ablago, ab 0.256.0."""

    TYPEN = {'akte': [{'key': 'zustaendig', 'typ': 'referenz', 'ziel': 'dms:benutzer'}, {'key': 'name', 'typ': 'text'}]}

    def vorlage(self, **x):
        v = {'schluessel': 'wiedervorlage', 'name': 'Wiedervorlage', 'wann': {'art': 'in', 'anzahl': 6, 'einheit': 'monate'}, 'fragen': [],
             'karten': [{'art': 'aufgabe', 'als': 'aufgabe', 'empfaenger': [{'art': 'selbst'}], 'text': 'Wiedervorlage: {titel}'}]}
        v.update(x)
        return v

    def lauf(self, liste, dms='>=0.256.0', abh=frozenset()):
        return pruefen.pruefe_ablaufvorlagen(liste, self.TYPEN, 'probe', set(abh), dms)

    def test_paket_benachrichtigungen(self):
        self.assertEqual(pruefen.pruefe(WURZEL / 'pakete' / 'benachrichtigungen', None), [])

    def test_gueltig_und_schema(self):
        liste = [self.vorlage(), self.vorlage(schluessel='erinnern', ersetzt='erinnern', wann={'art': 'datum'}, fragen=['datum', 'empfaenger', 'text'],
                                              karten=[{'art': 'aufgabe', 'empfaenger': [{'art': 'frage'}], 'text': '{eingabe}'}])]
        self.assertEqual(list(pruefen.inhalt_validator('ablaufvorlagen').iter_errors(liste)), [])
        self.assertEqual(self.lauf(liste), [])

    def test_nur_karte_aufgabe(self):
        v = self.vorlage(karten=[{'art': 'mail', 'empfaenger': [{'art': 'selbst'}], 'text': 'x'}])
        self.assertTrue(list(pruefen.inhalt_validator('ablaufvorlagen').iter_errors([v])))
        self.assertTrue(any('nur „aufgabe“' in f for f in self.lauf([v])))

    def test_keine_festen_personen(self):
        v = self.vorlage(karten=[{'art': 'aufgabe', 'empfaenger': [{'art': 'person', 'id': 'x'}], 'text': 'x'}])
        self.assertTrue(list(pruefen.inhalt_validator('ablaufvorlagen').iter_errors([v])))
        self.assertTrue(any('feste Personen' in f for f in self.lauf([v])))

    def test_fragen_passen_zum_wann(self):
        f = '\n'.join(self.lauf([self.vorlage(wann={'art': 'datum'})]))
        self.assertIn('„datum“ fragen', f)
        f = '\n'.join(self.lauf([self.vorlage(fragen=['text'])]))
        self.assertIn('{eingabe}', f)
        f = '\n'.join(self.lauf([self.vorlage(fragen=['empfaenger'])]))
        self.assertIn('Empfänger „frage“', f)

    def test_feld_als_empfaenger(self):
        karte = lambda feld: [{'art': 'aufgabe', 'empfaenger': [{'art': 'feld', 'feld': feld}], 'text': 'x'}]
        self.assertEqual(self.lauf([self.vorlage(typen=['akte'], karten=karte('zustaendig'))]), [])
        self.assertTrue(any('Verweis auf Benutzer' in f for f in self.lauf([self.vorlage(typen=['akte'], karten=karte('name'))])))
        self.assertTrue(any('braucht typen' in f for f in self.lauf([self.vorlage(karten=karte('zustaendig'))])))
        self.assertTrue(any('nur Mappentypen' in f for f in self.lauf([self.vorlage(typen=['fremd:akte'])])))
        self.assertEqual(self.lauf([self.vorlage(typen=['fremd:akte'])], abh={'fremd'}), [])

    def test_ersetzt(self):
        self.assertTrue(any('mehrmals ersetzt' in f for f in self.lauf([self.vorlage(ersetzt='erinnern'), self.vorlage(schluessel='zwei', ersetzt='erinnern')])))
        self.assertTrue(any('ersetzen lassen sich nur' in f for f in self.lauf([self.vorlage(ersetzt='wiedervorlage')])))
        self.assertTrue(any('doppelt' in f for f in self.lauf([self.vorlage(), self.vorlage()])))

    def test_braucht_0256(self):
        self.assertTrue(any('0.256.0' in f for f in self.lauf([self.vorlage()], dms='>=0.181.0')))
        self.assertEqual(self.lauf([], dms='>=0.181.0'), [])


class ManifestFelder202(unittest.TestCase):
    """Neue Manifest-Felder aus Ablago (#202, #132): Rundgänge, Tipps, Feldarten des Kerns, Prüfregeln, Anzeigen,
    Ausprobieren, Karten, Einrichtung und Nachweise – je gültig und ungültig, mit Mindestversion."""

    NEU = '>=0.287.0'

    def paket(self, code: dict | None = None, dms: str = NEU, rundgaenge=None, tipps=None, version: str = '1.0.0',
              abh: dict | None = None, texte: dict | None = None, hinweise: list | None = None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            m = yaml.safe_load((ziel / 'manifest.yaml').read_text(encoding='utf-8'))
            m.update(id='probe', dms=dms, version=version)
            if abh:
                m['abhaengigkeiten'] = abh
            if code is None:
                shutil.rmtree(ziel / 'code', ignore_errors=True)
            else:
                m['code'] = {'sprache': 'rust', 'quelle': 'code/', 'rechte': {}, **code}
                (ziel / 'code' / 'main.rs').write_text('fn main() {}\n', encoding='utf-8')
            for art, daten in (('rundgaenge', rundgaenge), ('tipps', tipps)):
                if daten is not None:
                    m['inhalt'][art] = f'inhalt/{art}.yaml'
                    (ziel / 'inhalt' / f'{art}.yaml').write_text(yaml.safe_dump(daten, allow_unicode=True), encoding='utf-8')
            for spr, d in (texte or {}).items():
                (ziel / 'texte' / spr).mkdir(parents=True, exist_ok=True)
                (ziel / 'texte' / spr / 'entdecken.json').write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False), encoding='utf-8')
            (ziel / 'manifest.yaml').write_text(yaml.safe_dump(m, allow_unicode=True), encoding='utf-8')
            (ziel / 'CHANGELOG.md').write_text(f'# Änderungen\n\n## {version}\n\n- Probe\n', encoding='utf-8')
            if hinweise is not None:
                hinweise.extend(pruefen.entdecken_hinweise_von(ziel))
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def fehler(self, *args, **kw) -> str:
        f = self.paket(*args, **kw)
        self.assertTrue(f, 'Fehler erwartet')
        return '\n'.join(f)

    # ---------- Rundgänge ----------

    @staticmethod
    def rundgang(**aenderung) -> dict:
        r = {'schluessel': 'beispiel_kennenlernen', 'titel': 'Beispiel anlegen', 'beschreibung': 'Wo Datum und Betrag stehen.',
             'start': 'nach_installation', 'oeffne': {'mappe': {'typ': 'beispiel'}}, 'ersatz': 'Lege zuerst ein Beispiel an.',
             'schritte': [{'schluessel': 'datum', 'ziel': 'mappe.feld:datum', 'ort': 'Rechts in der Mappe', 'titel': 'Datum',
                           'text': 'Hier steht das Datum.', 'handbuch': 'benutzer/mappen/'},
                          {'schluessel': 'neu', 'ziel': ['neu', 'liste'], 'ort': 'Oben links', 'titel': 'Neu', 'text': 'Hier legst du weitere an.'},
                          {'schluessel': 'ende', 'titel': 'Fertig', 'text': 'Das war es schon.'}]}
        r.update(aenderung)
        return r

    def test_rundgang_gueltig(self):
        self.assertEqual(self.paket(rundgaenge=[self.rundgang()]), [])
        self.assertEqual(list(pruefen.inhalt_validator('rundgaenge').iter_errors([self.rundgang()])), [])

    def test_rundgang_braucht_0285(self):
        self.assertIn('erst ab 0.285.0', self.fehler(rundgaenge=[self.rundgang()], dms='>=0.284.0'))
        self.assertEqual(self.paket(rundgaenge=[self.rundgang()], dms='>=0.285.0'), [])

    def test_rundgang_schema(self):
        v = pruefen.inhalt_validator('rundgaenge')
        self.assertTrue(list(v.iter_errors([self.rundgang(start='erste_anmeldung')])))   # nur Ablago selbst
        self.assertTrue(list(v.iter_errors([self.rundgang(titel='x' * 61)])))
        self.assertTrue(list(v.iter_errors([self.rundgang(schritte=[])])))
        self.assertTrue(list(v.iter_errors([self.rundgang(schritte=self.rundgang()['schritte'] * 3)])))   # 9 Schritte
        self.assertTrue(list(v.iter_errors([self.rundgang(unbekannt=1)])))
        self.assertTrue(list(v.iter_errors([self.rundgang(oeffne={'seite': 'start'})])))
        s = self.rundgang()
        s['schritte'][0]['handbuch'] = 'handbuch/mappen'
        self.assertTrue(list(v.iter_errors([s])))

    def test_rundgang_anker_und_felder(self):
        s = self.rundgang()
        s['schritte'][0]['ziel'] = 'gibt.es.nicht'
        self.assertIn('unbekannter Anker „gibt.es.nicht“', self.fehler(rundgaenge=[s]))
        s = self.rundgang()
        s['schritte'][0]['ziel'] = 'mappe.feld:fehlt'
        self.assertIn('Das Feld „fehlt“ gibt es im Mappentyp „probe:beispiel“ nicht', self.fehler(rundgaenge=[s]))
        s = self.rundgang()
        s['schritte'][1]['ziel'] = 'mappe.register:dokumente'
        self.assertEqual(self.paket(rundgaenge=[s]), [])
        s['schritte'][1]['ziel'] = 'mappe.register:fehlt'
        self.assertIn('Das Register „fehlt“', self.fehler(rundgaenge=[s]))
        s = self.rundgang()
        del s['schritte'][0]['ort']
        self.assertIn('gehört „ort“', self.fehler(rundgaenge=[s]))

    def test_rundgang_mappentyp(self):
        self.assertIn('Den Mappentyp „fremd:akte“ gibt es weder', self.fehler(rundgaenge=[self.rundgang(oeffne={'neu': {'typ': 'fremd:akte'}})]))
        # Typ einer Abhängigkeit: erlaubt, Felder prüft erst Ablago bei der Anzeige.
        self.assertEqual(self.paket(rundgaenge=[self.rundgang(oeffne={'neu': {'typ': 'basis:organisation'}})], abh={'basis': '>=1.0.0'}), [])
        r = self.rundgang()
        del r['oeffne']
        self.assertIn('„ersatz“ gibt es nur mit', self.fehler(rundgaenge=[r]))

    def test_rundgang_einmal_nach_installation_und_doppelt(self):
        f = self.fehler(rundgaenge=[self.rundgang(), self.rundgang(schluessel='zweiter')])
        self.assertIn('„nach_installation“ darf es nur einmal je Paket geben', f)
        f = self.fehler(rundgaenge=[self.rundgang(), self.rundgang(start='manuell')])
        self.assertIn('den Schlüssel gibt es doppelt', f)

    def test_rundgang_spitze_klammern(self):
        self.assertIn('spitze Klammern', self.fehler(rundgaenge=[self.rundgang(beschreibung='Siehe <b>hier</b>.')]))

    # ---------- Tipps ----------

    @staticmethod
    def tipp(**aenderung) -> dict:
        t = {'schluessel': 'datum', 'text': 'Wusstest du schon? Ablago erinnert dich an das Datum.', 'typ': 'beispiel', 'ziel': 'mappe.feld:datum'}
        t.update(aenderung)
        return t

    def test_tipps_gueltig(self):
        tipps = [self.tipp(), self.tipp(schluessel='suche', ziel='startseite.suche', typ=None, bereich='suche', ab_version='1.0.0'),
                 self.tipp(schluessel='rundgang', ziel=None, typ=None, rundgang='beispiel_kennenlernen', fuer='verwalten')]
        tipps = [{k: v for k, v in t.items() if v is not None} for t in tipps]
        self.assertEqual(self.paket(rundgaenge=[self.rundgang()], tipps=tipps), [])
        self.assertIn('erst ab 0.285.0', self.fehler(tipps=[self.tipp()], dms='>=0.250.0'))

    def test_tipps_schema(self):
        v = pruefen.inhalt_validator('tipps')
        self.assertTrue(list(v.iter_errors([self.tipp(text='x' * 161)])))
        self.assertTrue(list(v.iter_errors([self.tipp(schluessel=f't{i}') for i in range(21)])))
        self.assertTrue(list(v.iter_errors([self.tipp(bereich='werkbank')])))
        self.assertTrue(list(v.iter_errors([self.tipp(funktion='drucken')])))
        self.assertTrue(list(v.iter_errors([self.tipp(ab_version='1.0')])))

    def test_tipps_regeln(self):
        self.assertIn('höchstens zwei Sätze', self.fehler(tipps=[self.tipp(text='Eins. Zwei. Drei.')]))
        self.assertIn('genau eines von „ziel“', self.fehler(tipps=[self.tipp(rundgang='x')]))
        t = self.tipp()
        del t['ziel']
        self.assertIn('genau eines von „ziel“', self.fehler(tipps=[t]))
        self.assertIn('unbekannter Rundgang „fehlt“', self.fehler(tipps=[{'schluessel': 'r', 'text': 'Kurz erklärt.', 'rundgang': 'fehlt'}]))
        # Ziel in einer Mappe nur mit typ; Anker ohne feste Seite nicht ohne typ.
        t = self.tipp()
        del t['typ']
        self.assertIn('hat keine feste Seite', self.fehler(tipps=[t]))
        self.assertIn('unbekannter Anker', self.fehler(tipps=[self.tipp(ziel='startseite.gibtsnicht', typ=None)]))
        self.assertIn('Das Feld „fehlt“', self.fehler(tipps=[self.tipp(ziel='mappe.feld:fehlt')]))
        self.assertIn('ist neuer als die Version des Pakets', self.fehler(tipps=[self.tipp(ab_version='1.1.0')]))
        self.assertIn('den Schlüssel gibt es doppelt', self.fehler(tipps=[self.tipp(), self.tipp()]))

    def test_tipp_mit_handbuch(self):
        # Ablago #1524 (ab 0.305.0): genau eines von ziel, rundgang und handbuch; Startart erster_besuch bleibt Ablago vorbehalten.
        t = {'schluessel': 'knoepfe', 'text': 'So sehen Knöpfe aus.', 'handbuch': 'benutzer/knoepfe/'}
        self.assertEqual(self.paket(tipps=[t], dms='>=0.305.0'), [])
        self.assertIn('erst ab 0.305.0', self.fehler(tipps=[t], dms='>=0.293.2'))
        self.assertIn('genau eines von „ziel“', self.fehler(tipps=[{**t, 'ziel': 'startseite.suche'}], dms='>=0.305.0'))
        v = pruefen.inhalt_validator('tipps')
        self.assertTrue(list(v.iter_errors([{**t, 'handbuch': 'https://example.org/'}])))
        self.assertTrue(list(pruefen.inhalt_validator('rundgaenge').iter_errors([{**self.rundgang(), 'start': 'erster_besuch'}])))

    def test_anker_aus_ablago(self):
        # Die Liste ist eine Kopie aus Ablago und kennt Muster.
        liste = pruefen.anker_liste()
        self.assertTrue(any(a['anker'] == 'startseite.suche' and a.get('seite') for a in liste))
        self.assertTrue(pruefen.anker_bekannt('mappe.register:dokumente', liste))
        self.assertTrue(pruefen.anker_bekannt('werkbank.bereich:pakete', liste))
        self.assertFalse(pruefen.anker_bekannt('mappe.register:', liste))
        self.assertFalse(pruefen.anker_bekannt('mappe.register:a b', liste))

    # ---------- Sprachdateien texte/<sprache>/entdecken.json (Ablago #1307) ----------

    T = '>=0.293.2'

    @staticmethod
    def ohne_texte(r: dict) -> dict:
        """Rundgang nur mit Aufbau – die Texte kommen aus texte/<sprache>/entdecken.json."""
        r = {k: v for k, v in r.items() if k not in ('titel', 'beschreibung', 'ende', 'ersatz')}
        r['schritte'] = [{k: v for k, v in st.items() if k not in ('titel', 'text', 'ort')} for st in r['schritte']]
        return r

    DE = {'rundgang.beispiel-kennenlernen.titel': 'Beispiel anlegen', 'rundgang.beispiel-kennenlernen.beschreibung': 'Wo Datum und Betrag stehen.',
          'rundgang.beispiel-kennenlernen.ersatz': 'Lege zuerst ein Beispiel an.',
          'rundgang.beispiel-kennenlernen.datum.titel': 'Datum', 'rundgang.beispiel-kennenlernen.datum.text': 'Hier steht das Datum.',
          'rundgang.beispiel-kennenlernen.datum.ort': 'Rechts in der Mappe',
          'rundgang.beispiel-kennenlernen.neu.titel': 'Neu', 'rundgang.beispiel-kennenlernen.neu.text': 'Hier legst du weitere an.',
          'rundgang.beispiel-kennenlernen.neu.ort': 'Oben links',
          'rundgang.beispiel-kennenlernen.ende.titel': 'Fertig', 'rundgang.beispiel-kennenlernen.ende.text': 'Das war es schon.',
          'tipp.datum': 'Wusstest du schon? Ablago erinnert dich an das Datum.'}

    def test_texte_gueltig(self):
        r, t = self.ohne_texte(self.rundgang()), {k: v for k, v in self.tipp().items() if k != 'text'}
        en = {k: 'In English.' for k in self.DE}
        self.assertEqual(self.paket(rundgaenge=[r], tipps=[t], texte={'de': self.DE, 'en': en}, dms=self.T), [])
        # Deutsch direkt in der Datei, nur die Übersetzung in texte/
        self.assertEqual(self.paket(rundgaenge=[self.rundgang()], tipps=[self.tipp()], texte={'pt-BR': {'tipp.datum': 'Em português.'}}, dms=self.T), [])
        self.assertEqual(list(pruefen.inhalt_validator('rundgaenge').iter_errors([r])), [])

    def test_texte_braucht_0293_2(self):
        r = self.ohne_texte(self.rundgang())
        self.assertIn('erst ab 0.293.2', self.fehler(rundgaenge=[r], texte={'de': self.DE}, dms='>=0.290.0'))

    def test_texte_fehlen(self):
        de = dict(self.DE)
        del de['rundgang.beispiel-kennenlernen.datum.text']
        f = self.fehler(rundgaenge=[self.ohne_texte(self.rundgang())], texte={'de': de}, dms=self.T)
        self.assertIn('Text „text“ fehlt', f)
        del de['rundgang.beispiel-kennenlernen.datum.ort']
        self.assertIn('gehört „ort“', self.fehler(rundgaenge=[self.ohne_texte(self.rundgang())], texte={'de': de}, dms=self.T))
        t = {k: v for k, v in self.tipp().items() if k != 'text'}
        self.assertIn('Text „text“ fehlt', self.fehler(tipps=[t], dms=self.T))

    def test_texte_je_sprache_geprueft(self):
        r = self.ohne_texte(self.rundgang())
        f = self.fehler(rundgaenge=[r], texte={'de': self.DE, 'en': {'rundgang.beispiel-kennenlernen.titel': 'x' * 61}}, dms=self.T)
        self.assertIn('texte/en/entdecken.json, inhalt/rundgaenge.yaml: Rundgang „beispiel_kennenlernen“: „titel“ ist 61 Zeichen lang', f)
        f = self.fehler(tipps=[self.tipp()], texte={'en': {'tipp.datum': 'One. Two. Three.'}}, dms=self.T)
        self.assertIn('texte/en/entdecken.json', f)
        self.assertIn('höchstens zwei Sätze', f)
        self.assertIn('spitze Klammern', self.fehler(tipps=[self.tipp()], texte={'en': {'tipp.datum': 'See <b>here</b>.'}}, dms=self.T))

    def test_texte_ueberzaehlig_und_format(self):
        self.assertIn('Diese Schlüssel gehören zu keinem Rundgang, Schritt oder Tipp des Pakets: tipp.dattum',
                      self.fehler(tipps=[self.tipp()], texte={'en': {'tipp.dattum': 'Typo.'}}, dms=self.T))
        self.assertIn('Erwartet wird ein JSON-Objekt', self.fehler(tipps=[self.tipp()], texte={'en': '["kein Objekt"]'}, dms=self.T))
        self.assertIn('Erwartet wird ein JSON-Objekt', self.fehler(tipps=[self.tipp()], texte={'en': {'tipp.datum': 3}}, dms=self.T))
        self.assertIn('Die Sprache heißt wie', self.fehler(tipps=[self.tipp()], texte={'English': {'tipp.datum': 'x.'}}, dms=self.T))
        self.assertIn('größer als 64 KB', self.fehler(tipps=[self.tipp()], texte={'en': {'tipp.datum': 'x' * 70000}}, dms=self.T))

    def test_texte_hinweise(self):
        h: list = []
        self.paket(tipps=[self.tipp()], dms=self.T, hinweise=h)
        self.assertTrue(any('nur in einer Sprache' in x for x in h))
        h = []
        r = self.ohne_texte(self.rundgang())
        de = {k: v for k, v in self.DE.items() if not k.startswith('tipp.')}
        self.assertEqual(self.paket(rundgaenge=[r], texte={'de': de, 'en': {'rundgang.beispiel-kennenlernen.titel': 'Create an example'}},
                                    dms=self.T, hinweise=h), [])
        self.assertTrue(any('Rundgänge und Tipps auf en: ' in x and 'Texte fehlen' in x for x in h), h)

    def test_tipp_an_jeder_mappe_ohne_typ(self):
        t = {'schluessel': 'erinnern', 'text': 'Über „Mappe ▾“ lässt du dich erinnern.', 'ziel': 'mappe.aktionen'}
        self.assertEqual(self.paket(tipps=[t], dms=self.T), [])
        self.assertIn('erst ab 0.293.2', self.fehler(tipps=[t], dms='>=0.290.0'))
        self.assertEqual(self.paket(tipps=[dict(t, typ='beispiel')], dms='>=0.290.0'), [])
        # Muster wie mappe.feld: brauchen weiter typ
        self.assertIn('hat keine feste Seite', self.fehler(tipps=[dict(t, ziel='mappe.feld:datum')], dms=self.T))

    # ---------- Einstellungen: Feldarten des Kerns und Prüfregeln ----------

    @staticmethod
    def einstellungen(*felder, liste=False) -> dict:
        if liste:
            return {'einstellungen': [{'liste': 'eintraege', 'name': 'Einträge', 'eintrag': 'Eintrag', 'felder': list(felder)}]}
        return {'einstellungen': [{'abschnitt': 'Allgemein', 'felder': list(felder)}]}

    def test_kern_feldarten(self):
        typen = {'schluessel': 'typen', 'name': 'Mappentypen', 'typ': 'ki_mappentypen'}
        self.assertEqual(self.paket(self.einstellungen(typen, {'schluessel': 'grenzen', 'name': 'Grenzen', 'typ': 'fragen_grenzen'})), [])
        self.assertIn('erst ab 0.286.0', self.fehler(self.einstellungen(typen), dms='>=0.285.0'))
        self.assertIn('hat keine Vorgabe und keine Pflicht', self.fehler(self.einstellungen({**typen, 'pflicht': True})))
        self.assertIn('hat keine Vorgabe und keine Pflicht', self.fehler(self.einstellungen({**typen, 'standard': []})))
        self.assertIn('geht nur in einem Abschnitt', self.fehler(self.einstellungen(typen, liste=True)))
        self.assertIn('ki_mappentypen höchstens einmal', self.fehler(self.einstellungen(typen, {**typen, 'schluessel': 'zwei'})))
        self.assertTrue(set(pruefen.KERN_FELDARTEN) <= set(pruefen.SCHEMA_MANIFEST['$defs']['einstellungsfeld']['properties']['typ']['enum']))

    def test_pruefregeln(self):
        kennung = {'schluessel': 'kennung', 'name': 'Kundennummer', 'typ': 'text', 'laenge_min': 2, 'laenge_max': 12,
                   'muster': '[A-Z]{2}-\\d+', 'meldung': 'Bitte wie „AB-12“.'}
        notiz = {'schluessel': 'notiz', 'name': 'Notiz', 'typ': 'mehrzeilig', 'laenge_max': 500}
        self.assertEqual(self.paket(self.einstellungen(kennung, notiz)), [])
        self.assertIn('erst ab 0.286.0', self.fehler(self.einstellungen(notiz), dms='>=0.285.0'))
        self.assertIn('laenge_min ist größer als laenge_max', self.fehler(self.einstellungen({**kennung, 'laenge_min': 20})))
        self.assertIn('laenge_max gibt es nur bei text und mehrzeilig', self.fehler(self.einstellungen({'schluessel': 'z', 'name': 'Z', 'typ': 'zahl', 'laenge_max': 3})))
        self.assertIn('muster gibt es nur bei text', self.fehler(self.einstellungen({**notiz, 'muster': 'a'})))
        self.assertIn('kein gültiger regulärer Ausdruck', self.fehler(self.einstellungen({**kennung, 'muster': '[A-Z'})))
        self.assertIn('meldung gibt es nur zusammen mit muster', self.fehler(self.einstellungen({**notiz, 'typ': 'text', 'meldung': 'Falsch.'})))
        self.assertTrue(self.paket(self.einstellungen({**kennung, 'muster': 'x' * 301})))   # Schema: höchstens 300 Zeichen
        self.assertTrue(self.paket(self.einstellungen({**kennung, 'laenge_min': -1})))     # Schema: ganze Zahl ab 0
        # Unicode-Klassen kennt Ablago (JavaScript) – nicht ablehnen, nur weil Pythons re sie nicht kennt.
        self.assertEqual(self.paket(self.einstellungen({**kennung, 'muster': '\\p{L}+'})), [])

    def test_beschriftungen_einstellungen(self):
        # Ablago #1815: Texte in weiteren Sprachen an Abschnitt, Liste, Feld und Aktion.
        art = {'schluessel': 'art', 'name': 'Art', 'typ': 'auswahl', 'optionen': ['strom', 'gas'],
               'beschriftungen': {'de': {'optionen': {'strom': 'Strom'}}, 'en': {'name': 'Kind', 'hilfe': 'Which kind', 'optionen': {'strom': 'Electricity'}}}}
        dpi = {'schluessel': 'dpi', 'name': 'Auflösung', 'typ': 'zahl', 'min': 150, 'max': 400, 'standard': 300,
               'vorschlaege': [{'wert': 150, 'name': 'gering'}, {'wert': 300, 'name': 'normal'}],
               'beschriftungen': {'en': {'name': 'Resolution', 'vorschlaege': {'300': 'normal – recommended'}}}}
        e = self.einstellungen(art, dpi)
        e['einstellungen'][0]['beschriftungen'] = {'en': {'abschnitt': 'General', 'hilfe': 'Help'}}
        e['einstellungen'].append({'liste': 'regeln', 'name': 'Regeln', 'eintrag': 'Regel', 'beschriftungen': {'en': {'name': 'Rules', 'eintrag': 'Rule'}},
                                   'felder': [{'schluessel': 'absender', 'name': 'Absender', 'typ': 'text', 'beschriftungen': {'en': {'name': 'Sender'}}}]})
        e['aktionen'] = [{'schluessel': 'los', 'name': 'Jetzt anwenden', 'beschriftungen': {'en': {'name': 'Apply now'}}}]
        self.assertEqual(self.paket(e), [])
        # beschriftungen brauchen kein höheres dms – ältere Versionen übergehen sie
        self.assertEqual(self.paket(self.einstellungen(art), dms='>=0.124.0'), [])
        self.assertIn('nennt „wasser“, das es unter optionen nicht gibt',
                      self.fehler(self.einstellungen({**art, 'beschriftungen': {'en': {'optionen': {'wasser': 'Water'}}}})))
        self.assertIn('nennt „200“, das es unter vorschlaege nicht gibt',
                      self.fehler(self.einstellungen({**dpi, 'beschriftungen': {'en': {'vorschlaege': {'200': 'x'}}}})))
        self.assertIn('beschriftungen.en.optionen gibt es nur bei Feldern mit optionen',
                      self.fehler(self.einstellungen({'schluessel': 't', 'name': 'T', 'typ': 'text', 'beschriftungen': {'en': {'optionen': {'a': 'A'}}}})))
        self.assertIn('beschriftungen.de nur für optionen',
                      self.fehler(self.einstellungen({**art, 'beschriftungen': {'de': {'name': 'Art'}}})))
        abschnitt_de = self.einstellungen(art)
        abschnitt_de['einstellungen'][0]['beschriftungen'] = {'de': {'abschnitt': 'Allgemein'}}
        self.assertIn('beschriftungen.de nur für optionen', self.fehler(abschnitt_de))
        # Form (Schema): Sprachkennung, bekannte Angaben, Länge
        self.assertTrue(self.paket(self.einstellungen({**art, 'beschriftungen': {'english': {'name': 'Kind'}}})))
        self.assertTrue(self.paket(self.einstellungen({**art, 'beschriftungen': {'en': {'label': 'Kind'}}})))
        self.assertTrue(self.paket(self.einstellungen({**art, 'beschriftungen': {'en': {'name': 'x' * 501}}})))
        abschnitt_name = self.einstellungen(art)
        abschnitt_name['einstellungen'][0]['beschriftungen'] = {'en': {'name': 'General'}}
        self.assertTrue(self.paket(abschnitt_name))

    # ---------- Anzeigen, Prüffunktion, Ausprobieren, Karten ----------

    def test_anzeigen(self):
        a = {'anzeigen': [{'schluessel': 'vektoren', 'name': 'Dokumente mit Vektor', 'art': 'anteil'},
                          {'schluessel': 'modell', 'art': 'zustand', 'hilfe': 'Lädt beim ersten Start.'}]}
        self.assertEqual(self.paket(a), [])
        self.assertIn('erst ab 0.286.0', self.fehler(a, dms='>=0.285.0'))
        self.assertIn('Den Schlüssel „modell“ gibt es doppelt', self.fehler({'anzeigen': a['anzeigen'] + [a['anzeigen'][1]]}))
        self.assertTrue(self.paket({'anzeigen': [{'schluessel': 'x', 'art': 'balken'}]}))
        self.assertTrue(self.paket({'anzeigen': [{'schluessel': f'a{i}', 'art': 'zahl'} for i in range(13)]}))

    def test_einstellungen_pruefen(self):
        self.assertEqual(self.paket({'einstellungen_pruefen': True}), [])
        self.assertTrue(self.paket({'einstellungen_pruefen': False}))
        self.assertIn('erst ab 0.286.0', self.fehler({'einstellungen_pruefen': True}, dms='>=0.250.0'))

    def test_ausprobieren(self):
        a = {'ereignisse': ['post.angelegt'], 'ausprobieren': {'ereignis': 'post.angelegt', 'dateiarten': ['application/pdf', 'image/*'], 'hilfe': 'Zeigt die Trennblätter.'}}
        self.assertEqual(self.paket(a), [])
        self.assertIn('erst ab 0.286.0', self.fehler(a, dms='>=0.285.0'))
        self.assertIn('muss auch in code.ereignisse stehen', self.fehler({**a, 'ereignisse': ['dokument.hochgeladen']}))
        self.assertTrue(self.paket({**a, 'ausprobieren': {'ereignis': 'post.angelegt', 'dateiarten': []}}))
        self.assertTrue(self.paket({**a, 'ausprobieren': {'ereignis': 'post.angelegt', 'dateiarten': ['pdf']}}))
        self.assertTrue(self.paket({**a, 'ausprobieren': {'ereignis': 'post.angelegt'}}))

    def test_druckvorlagen(self):
        seite = {'titel': 'Trennblatt', 'text': 'Ab hier beginnt ein neues Dokument.', 'barcode': 'barcode', 'beschriftungen': {'en': {'titel': 'Separator sheet'}}}
        d = {'einstellungen': [{'abschnitt': 'Blatt', 'felder': [{'schluessel': 'barcode', 'name': 'Barcode', 'typ': 'text'}, {'schluessel': 'dpi', 'name': 'dpi', 'typ': 'zahl'}]}],
             'druckvorlagen': [{'schluessel': 'blaetter', 'name': 'Blätter drucken', 'beschriftungen': {'en': {'name': 'Print sheets'}}, 'seiten': [seite, {**seite, 'rahmen': True}]}]}
        neu = '>=0.357.0'
        self.assertEqual(self.paket(d, dms=neu), [])
        self.assertIn('erst ab 0.357.0', self.fehler(d, dms='>=0.356.0'))
        v = d['druckvorlagen'][0]
        self.assertIn('Den Schlüssel „blaetter“ gibt es doppelt', self.fehler({**d, 'druckvorlagen': [v, v]}, dms=neu))
        self.assertIn('„dpi“ ist kein Textfeld', self.fehler({**d, 'druckvorlagen': [{**v, 'seiten': [{**seite, 'barcode': 'dpi'}]}]}, dms=neu))
        self.assertTrue(self.paket({**d, 'druckvorlagen': [{**v, 'seiten': []}]}, dms=neu))
        self.assertTrue(self.paket({**d, 'druckvorlagen': [{**v, 'seiten': [{**seite, 'bild': 'x.png'}]}]}, dms=neu))

    def test_karten(self):
        k = {'ereignisse': ['zeitplan.ausgefuehrt'], 'karten': [
            {'schluessel': 'bericht', 'name': 'Monatsbericht ablegen', 'hilfe': 'Legt den Bericht des Vormonats ab.',
             'felder': [{'schluessel': 'tage', 'name': 'Tage zurück', 'typ': 'zahl'}, {'schluessel': 'leise', 'name': 'Ohne Benachrichtigung', 'typ': 'janein'},
                        {'schluessel': 'betreff', 'name': 'Betreff'}]}]}
        self.assertEqual(self.paket(k), [])
        self.assertIn('erst ab 0.287.0', self.fehler(k, dms='>=0.286.0'))
        self.assertIn('braucht das Ereignis zeitplan.ausgefuehrt', self.fehler({**k, 'ereignisse': ['post.angelegt']}))
        self.assertIn('Den Schlüssel „bericht“ gibt es doppelt', self.fehler({**k, 'karten': k['karten'] * 2}))
        self.assertTrue(self.paket({**k, 'karten': [{'schluessel': 'x', 'name': 'X', 'felder': [{'schluessel': 'f', 'name': 'F', 'typ': 'datum'}]}]}))
        self.assertTrue(self.paket({**k, 'karten': [{'schluessel': 'x'}]}))
        self.assertTrue(self.paket({**k, 'karten': [{'schluessel': f'k{i}', 'name': 'K'} for i in range(21)]}))

    def test_wenn_karten(self):
        w = {'rechte': {'lesen': ['*']}, 'wenn_karten': [
            {'schluessel': 'rechnung_erkannt', 'name': 'Neue Rechnung erkannt', 'beschreibung': 'Wenn eine Rechnung erkannt ist.',
             'werte': [{'schluessel': 'betrag', 'name': 'Betrag', 'typ': 'zahl'}, {'schluessel': 'bezahlt', 'name': 'Bezahlt', 'typ': 'janein'}],
             'mappentypen': ['basis:vertrag']},
            {'schluessel': 'tageslauf', 'name': 'Tageslauf fertig'}]}
        neu = '>=0.355.0'
        self.assertEqual(self.paket(w, dms=neu), [])
        self.assertIn('erst ab 0.355.0', self.fehler(w, dms='>=0.354.0'))
        self.assertIn('Den Schlüssel „tageslauf“ gibt es doppelt', self.fehler({**w, 'wenn_karten': w['wenn_karten'] + [w['wenn_karten'][1]]}, dms=neu))
        doppelt = {'schluessel': 'x', 'name': 'X', 'werte': [{'schluessel': 'a', 'name': 'A', 'typ': 'text'}] * 2}
        self.assertIn('Den Wert „a“ gibt es doppelt', self.fehler({**w, 'wenn_karten': [doppelt]}, dms=neu))
        fest = {'schluessel': 'x', 'name': 'X', 'werte': [{'schluessel': 'titel', 'name': 'Titel', 'typ': 'text'}]}
        self.assertIn('fester Platzhalter', self.fehler({**w, 'wenn_karten': [fest]}, dms=neu))
        self.assertIn('muss das Paket lesen dürfen', self.fehler({'rechte': {'lesen': ['dms:post']}, 'wenn_karten': [{'schluessel': 'x', 'name': 'X', 'mappentypen': ['basis:vertrag']}]}, dms=neu))
        self.assertTrue(self.paket({**w, 'wenn_karten': [{'schluessel': 'x', 'name': 'X', 'mappentypen': ['*']}]}, dms=neu))
        self.assertTrue(self.paket({**w, 'wenn_karten': [{'schluessel': 'x', 'name': 'X', 'werte': [{'schluessel': 'a', 'name': 'A', 'typ': 'datum'}]}]}, dms=neu))
        self.assertTrue(self.paket({**w, 'wenn_karten': [{'schluessel': f'k{i}', 'name': 'K'} for i in range(11)]}, dms=neu))

    # ---------- Einrichtung und Nachweise ----------

    def test_einrichtung_und_nachweise(self):
        r = {'rechte': {'einrichtung': ['allgemein', 'sicherung'], 'nachweise': ['sicherung']}}
        self.assertEqual(self.paket(r), [])
        self.assertIn('erst ab 0.287.0', self.fehler(r, dms='>=0.286.0'))
        self.assertTrue(self.paket({'rechte': {'nachweise': ['ablage']}}))            # zu Ablage gibt es keine Nachweise
        self.assertTrue(self.paket({'rechte': {'einrichtung': ['garten']}}))
        f = self.fehler({**r, 'netz': ['https://api.example.org']})
        self.assertIn('nur für Pakete ohne Netz', f)
        dienst = {'einstellungen': [{'abschnitt': 'Dienst', 'felder': [{'schluessel': 'dienst', 'name': 'Dienst-Adresse', 'typ': 'adresse'}]}]}
        self.assertIn('nur für Pakete ohne Netz', self.fehler({**r, **dienst}))

    def test_vorlage_rundgang_und_tipps(self):
        # Die Beispiele der Vorlage sind gültig, sobald man sie im Manifest einkommentiert.
        r = yaml.safe_load((WURZEL / 'vorlage' / 'inhalt' / 'rundgaenge.yaml').read_text(encoding='utf-8'))
        t = yaml.safe_load((WURZEL / 'vorlage' / 'inhalt' / 'tipps.yaml').read_text(encoding='utf-8'))
        self.assertEqual(self.paket(rundgaenge=r, tipps=t), [])


class InSuche(unittest.TestCase):
    """dms-registry #197, DMS #1220: inSuche am Mappentyp, nur Ja/Nein, ohne höhere Mindestversion."""

    def paket(self, wert) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            typen[0]['inSuche'] = wert
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_ja_nein(self):
        ohne = self.paket(True)
        self.assertEqual(self.paket(False), ohne)

    def test_kein_text(self):
        fehler = self.paket('nein')
        self.assertTrue(any('inSuche' in f for f in fehler), fehler)

    def test_vertragsart_nicht_in_der_suche(self):
        typen = yaml.safe_load((WURZEL / 'pakete' / 'vertraege' / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
        self.assertIs(next(t for t in typen if t['schluessel'] == 'vertragsart')['inSuche'], False)


class Mehrzahl(unittest.TestCase):
    """dms-registry #223, DMS #1446: mehrzahl am Mappentyp und unter beschriftungen.<sprache>, höchstens 80 Zeichen."""

    def paket(self, **teile) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp) / 'probe'
            shutil.copytree(WURZEL / 'vorlage', ziel)
            typen = yaml.safe_load((ziel / 'inhalt' / 'mappentypen.yaml').read_text(encoding='utf-8'))
            typen[0].update(teile)
            (ziel / 'inhalt' / 'mappentypen.yaml').write_text(yaml.safe_dump(typen, allow_unicode=True), encoding='utf-8')
            (ziel / 'LICENSE').write_text((ziel / 'LICENSE').read_text(encoding='utf-8').replace('<Name>', 'Test').replace('<Jahr>', '2026'), encoding='utf-8')
            return pruefen.pruefe(ziel, None)

    def test_mit_mehrzahl_wie_ohne(self):
        self.assertEqual(self.paket(mehrzahl='Beispiele', beschriftungen={'en': {'name': 'Example', 'mehrzahl': 'Examples'}}),
                         self.paket(beschriftungen={'en': {'name': 'Example'}}))

    def test_zu_lang_oder_leer(self):
        for wert in ('x' * 81, '', '   '):
            fehler = self.paket(mehrzahl=wert)
            self.assertTrue(any('mehrzahl' in f for f in fehler), (wert, fehler))
        fehler = self.paket(beschriftungen={'en': {'mehrzahl': 'x' * 81}})
        self.assertTrue(any('mehrzahl' in f for f in fehler), fehler)

    def test_offizielle_pakete_haben_mehrzahl(self):
        for datei in sorted((WURZEL / 'pakete').glob('*/inhalt/mappentypen.yaml')):
            for t in yaml.safe_load(datei.read_text(encoding='utf-8')) or []:
                self.assertTrue(t.get('mehrzahl'), f'{datei.parent.parent.name}:{t["schluessel"]} ohne mehrzahl')
                en = (t.get('beschriftungen') or {}).get('en') or {}
                if en.get('name'):
                    self.assertTrue(en.get('mehrzahl'), f'{datei.parent.parent.name}:{t["schluessel"]} ohne mehrzahl auf Englisch')


class Ansichtsymbole(unittest.TestCase):
    """dms-registry #230: Symbole der Ansichten aus Ablagos fester Liste (werkzeuge/ansichtsymbole.txt)."""

    def test_liste(self):
        s = pruefen.ansichtsymbole()
        self.assertEqual(len(s), 259)
        self.assertTrue({'house', 'calendar-clock', 'id-card'} <= s)

    def test_unbekannt(self):
        fehler = pruefen.pruefe_sichtsymbole([{'schluessel': 'a', 'symbol': 'rakete'}, {'schluessel': 'b', 'symbol': 'house'}, {'schluessel': 'c'}])
        self.assertEqual(len(fehler), 1)
        self.assertIn('rakete', fehler[0])


class Etappe16(unittest.TestCase):
    """Archivmodus am Mappentyp und Versionen am Dokumentenregister (Registry #166); Rechte am Typ gibt es nicht."""

    def manifest(self, dms='>=0.287.0'):
        return {'id': 'pruef', 'dms': dms}

    def typ(self, **x):
        t = {'schluessel': 'stand', 'name': 'Stand', 'beschreibung': '', 'felder': [{'key': 'ab', 'label': 'Ab', 'typ': 'datum'}, {'key': 'n', 'label': 'N', 'typ': 'text'}],
             'register': [{'key': 'daten', 'name': 'Daten', 'art': 'felder', 'felder': ['ab', 'n']}]}
        t.update(x)
        return t

    def test_gut(self):
        t = self.typ(archiv={'jahre': 2, 'jahreBeruflich': 10, 'stichtag': 'ab', 'leererStichtag': 'laeuftNicht'})
        t['register'].append({'key': 'dateien', 'name': 'Dateien', 'art': 'dokumente', 'versionierung': True})
        self.assertEqual(pruefen.pruefe_etappe16(self.manifest(), [t]), [])
        self.assertEqual(list(pruefen.inhalt_validator('mappentypen').iter_errors([t])), [])

    def test_rechte_am_typ_gibt_es_nicht(self):
        f = pruefen.pruefe_etappe16(self.manifest(), [self.typ(rechte={'lesen': 'verwaltung'})])
        self.assertTrue(any('übernimmt Ablago aus Paketen nicht' in x for x in f), f)

    def test_archiv(self):
        f = pruefen.pruefe_etappe16(self.manifest(), [self.typ(archiv={'jahre': 10, 'jahreBeruflich': 2, 'stichtag': 'n'})])
        self.assertTrue(any('Datumsfeld' in x for x in f), f)
        self.assertTrue(any('jahreBeruflich' in x for x in f), f)
        f = pruefen.pruefe_etappe16(self.manifest(), [self.typ(archiv={'jahre': 2, 'leererStichtag': 'laeuftNicht'})])
        self.assertTrue(any('nur mit archiv.stichtag' in x for x in f), f)
        self.assertTrue(list(pruefen.inhalt_validator('mappentypen').iter_errors([self.typ(archiv={'jahre': 0})])))

    def test_versionierung_nur_dokumente(self):
        t = self.typ()
        t['register'][0]['versionierung'] = True
        self.assertTrue(any('nur bei Dokumentenregistern' in x for x in pruefen.pruefe_etappe16(self.manifest(), [t])))

    def test_version(self):
        f = pruefen.pruefe_etappe16(self.manifest('>=0.200.0'), [self.typ(archiv={'jahre': 2})])
        self.assertTrue(any('archiv am Mappentyp kennt Ablago erst ab 0.237.0' in x for x in f), f)

    def test_paket_compliance(self):
        self.assertEqual(pruefen.pruefe(WURZEL / 'pakete' / 'compliance', None), [])


class GegenseiteUndAbweichungen(unittest.TestCase):
    """Gegenseite, abweichende Felder, Sortierung und Vorbelegung einer Ansicht (#461; DMS #2654, #2655, #2649, #2651)."""

    def typ(self, **mehr):
        return {'schluessel': 'beleg', 'name': 'Beleg', 'beschreibung': 'x', 'titelVorlage': '{gegenseite|kurz:25} {nummer}',
                'felder': [{'key': 'von', 'label': 'Von', 'typ': 'referenz', 'ziel': 'basis:person', 'gegenseite': 'an'},
                           {'key': 'an', 'label': 'An', 'typ': 'referenz', 'ziel': 'basis:person'},
                           {'key': 'nummer', 'label': 'Nummer', 'typ': 'text'}],
                'register': [{'key': 'a', 'name': 'A', 'art': 'felder', 'felder': ['von', 'an', 'nummer']}], **mehr}

    def etappe(self, t, dms='>=0.359.0'):
        self.assertEqual(list(pruefen.inhalt_validator('mappentypen').iter_errors([t])), [])
        return pruefen.pruefe_etappe15(WURZEL / 'pakete' / 'basis', {'id': 'test', 'dms': dms}, [t], [], [], {'basis'})

    def test_gut(self):
        t = self.typ(trefferliste=['_gegenseite'], sortierung=[{'spalte': 'nummer', 'absteigend': True}, {'spalte': '_erstellt'}])
        t['felder'][2]['abweichungen'] = [{'wenn': {'bedingungen': [{'art': 'eigeneOrganisation', 'feld': 'von'}]}, 'label': 'Unsere Nummer', 'oben': 1,
                                           'beschriftungen': {'en': {'label': 'Our number'}}}]
        self.assertEqual(self.etappe(t), [])
        self.assertEqual(pruefen.pruefe_gegenseite_und_sortierung(t), [])

    def test_mindestversion(self):
        self.assertTrue(any('gegenseite' in x and '0.359.0' in x for x in self.etappe(self.typ(), '>=0.358.0')))

    def test_gegenseite_nur_auf_verweis(self):
        t = self.typ()
        t['felder'][0]['gegenseite'] = 'nummer'
        self.assertTrue(any('gegenseite nennt das Verweisfeld' in x for x in self.etappe(t)))

    def test_titel_und_liste_brauchen_die_angabe(self):
        t = self.typ(trefferliste=['_gegenseite'])
        del t['felder'][0]['gegenseite']
        self.assertEqual(len(pruefen.pruefe_gegenseite_und_sortierung(t)), 2)

    def test_abweichung(self):
        t = self.typ()
        t['felder'][2]['abweichungen'] = [{'wenn': {'bedingungen': [{'art': 'eigeneOrganisation', 'feld': 'weg'}]}, 'label': 'Anders'}]
        f = self.etappe(t)
        self.assertTrue(any('nennt „weg“' in x for x in f), f)
        self.assertTrue(any('label fehlt auf Englisch' in x for x in f), f)
        t['felder'][2]['abweichungen'] = [{'wenn': {'bedingungen': []}}]
        self.assertTrue(list(pruefen.inhalt_validator('mappentypen').iter_errors([t])), 'ohne Wirkung')

    def test_sortierung(self):
        for k in ('von', 'weg', '_gegenseite'):
            self.assertEqual(len(pruefen.pruefe_gegenseite_und_sortierung(self.typ(sortierung=[{'spalte': k}]))), 1, k)

    def test_je_feld(self):
        typen = {'beleg': self.typ()}
        pr = lambda k, t=('beleg',), dms='>=0.359.0': pruefen.pruefe_je_feld({'schluessel': 's', 'typen': list(t), 'je_feld': k}, typen, dms)  # noqa: E731
        self.assertEqual(pr('von'), [])
        self.assertTrue(pr('nummer'))
        self.assertTrue(pr('weg'))
        self.assertTrue(pr('von', ('beleg', 'a:b')))
        self.assertIn('0.359.0', pr('von', dms='>=0.358.0')[0])

    def test_vertrag_behaelt_seine_felder(self):
        """Vorhandene Verträge behalten beim Update auf 1.19.0 alle Werte: kein Feld aus 1.18.0 fehlt, keins wechselt die Art."""
        typen = yaml.safe_load((WURZEL / 'pakete' / 'vertraege' / 'inhalt' / 'mappentypen.yaml').read_text('utf-8'))
        felder = {f['key']: f['typ'] for t in typen if t['schluessel'] == 'vertrag' for f in t['felder']}
        frueher = {
            'text': 'bezeichnung status vertragsnummer mandatsreferenz interne_nummer', 'langtext': 'notiz', 'zahl': 'laufzeit_monate',
            'referenz': 'von art zustaendig an abbuchung_konto betrifft uebergeordnet verbleib_original ansprechpartner kaution_konto kautionskonto versicherte_personen',
            'datum': 'kuendigen_bis beginn vertragsende gekuendigt_am kuendigung_bestaetigt_am fruehestes_ende naechste_verlaengerung ende '
                     'unterschrieben_wir_am unterschrieben_gegenseite_am mieterhoehung_ab kaution_zurueck_am hauptfaelligkeit',
            'zeitraum': 'mindestlaufzeit verlaengerung_um kuendigungsfrist', 'auswahl': 'verlaengerung kuendigung_zum zahlweise mietart versicherung_art',
            'betrag': 'betrag pro_monat kaltmiete vorauszahlung sonstiges kaution selbstbeteiligung'}
        for art, namen in frueher.items():
            for k in namen.split():
                self.assertEqual(felder.get(k), art, k)
        self.assertEqual(set(felder), {k for n in frueher.values() for k in n.split()})

    def test_vorbelegung(self):
        typen = {'beleg': self.typ()}
        pr = lambda k: pruefen.pruefe_vorbelegung({'schluessel': 's', 'typen': ['beleg'], 'vorbelegung': {k: 'x'}}, typen)  # noqa: E731
        self.assertEqual(pr('nummer'), [])
        self.assertTrue(pr('weg'))
        self.assertEqual(pruefen.pruefe_vorbelegung({'schluessel': 's', 'typen': ['a:b'], 'vorbelegung': {'weg': 1}}, typen), [])


class SichtBedingungen(unittest.TestCase):
    """Bedingungen von Ansichten passen zum Feld (#407)."""
    TYPEN = {'befund': {'felder': [{'key': 'wichtig', 'typ': 'janein'}, {'key': 'status', 'typ': 'auswahl'}]}}

    def fehler(self, bedingung, typen=('befund',)):
        return pruefen.pruefe_sicht_bedingungen({'schluessel': 's', 'typen': list(typen), 'bedingungen': [bedingung]}, self.TYPEN)

    def test_passt(self):
        for b in ({'feld': 'wichtig', 'operator': 'ja'}, {'feld': 'status', 'operator': 'einerVon', 'wert': ['aktuell']},
                  {'feld': '_erstellt', 'operator': 'imZeitraum', 'wert': {'art': 'jahr'}}):
            self.assertEqual(self.fehler(b), [])
        self.assertEqual(self.fehler({'feld': 'name', 'operator': 'leer'}, ['basis:person']), [], 'Typen anderer Pakete prüft Ablago')

    def test_vergleich_passt_nicht(self):
        f = self.fehler({'feld': 'wichtig', 'operator': 'gleich', 'wert': True})
        self.assertEqual(len(f), 1)
        self.assertIn('„gleich“ passt nicht zur Feldart „janein“ (möglich: ja, nein)', f[0])
        self.assertTrue(self.fehler({'feld': 'status', 'operator': 'gleich', 'wert': 'aktuell'}))

    def test_feld_fehlt(self):
        self.assertIn('gibt es im Mappentyp „befund“ nicht', self.fehler({'feld': 'weg', 'operator': 'ja'})[0])

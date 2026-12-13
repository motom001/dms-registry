"""Tests für plaketten.py und die Plaketten auf der Katalog-Webseite (#24, Stufe 1).

    python3 -m unittest werkzeuge/test_plaketten.py
"""
import json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plaketten as pl  # noqa: E402
import webseite as w  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((WURZEL / 'schema/katalog.schema.json').read_text(encoding='utf-8'))


def version(v='1.0.0', dms='>=0.300.0'):
    return {'version': v, 'dms': dms, 'abhaengigkeiten': {}, 'inhalt': {'mappentypen': [], 'sichten': [], 'beispiele': 0},
            'code': False, 'archiv': f'https://example.org/x-{v}.zip', 'sha256': '0' * 64, 'groesse': 1,
            'veroeffentlicht': '2026-12-01T00:00:00Z', 'quelle': 'https://example.org', 'readme': 'https://example.org',
            'changelog': 'https://example.org'}


def paket(pid='probe', github='motom001', dms='>=0.300.0'):
    return {'id': pid, 'name': pid.title(), 'beschreibung': 'Test.', 'autor': {'name': 'Autor', 'github': github},
            'lizenz': 'MIT', 'aktuell': '1.0.0', 'versionen': [version(dms=dms)]}


class Bereich(unittest.TestCase):
    def test_wie_in_ablago(self):
        self.assertTrue(pl.passt('0.352.0', '>=0.341.0'))
        self.assertFalse(pl.passt('0.340.0', '>=0.341.0'))
        self.assertFalse(pl.passt('0.352.0', '>0.352.0'))
        self.assertTrue(pl.passt('0.352.0', '0.352.0'))
        self.assertTrue(pl.passt('0.352.5', '~0.352.0'))
        self.assertFalse(pl.passt('0.353.0', '~0.352.0'))
        self.assertTrue(pl.passt('0.352.9', '^0.352.0'))
        self.assertFalse(pl.passt('0.353.0', '^0.352.0'))
        self.assertTrue(pl.passt('1.9.0', '^1.2.0'))
        self.assertFalse(pl.passt('2.0.0', '^1.2.0'))
        self.assertFalse(pl.passt('1.0.0', '>=0.300.0 <1.0.0'))
        self.assertTrue(pl.passt('0.999.0', '>=0.300.0 <1.0.0'))
        self.assertFalse(pl.passt('0.352.0', 'irgendwas'))


class Schreiben(unittest.TestCase):
    def lauf(self, pakete, ablago='0.352.0', pruefung=None, waisen=None):
        with tempfile.TemporaryDirectory() as d:
            aus = Path(d)
            katalog = {'format': 1, 'erstellt': '2026-12-13T00:00:00Z', 'quelle': 'https://example.org', 'signatur': None, 'pakete': pakete}
            (aus / 'katalog.json').write_text(json.dumps(katalog), encoding='utf-8')
            pfad = None
            if pruefung is not None:
                pfad = aus / 'pruefung.json'
                pfad.write_text(pruefung if isinstance(pruefung, str) else json.dumps(pruefung), encoding='utf-8')
            with mock.patch.object(pl, 'verwaist', return_value=waisen or {}):
                fehler = pl.schreibe(aus, ablago, pfad, jetzt='2026-12-13T03:17:00Z')
            neu = json.loads((aus / 'katalog.json').read_text(encoding='utf-8'))
        self.assertEqual([], list(Draft202012Validator(SCHEMA).iter_errors(neu)) if not fehler else [])
        return fehler, {p['id']: p.get('plaketten') for p in neu['pakete']}

    def test_alles_da(self):
        pruefung = {'ablago': '0.352.0', 'ok': False, 'pakete': [
            {'id': 'pa', 'version': '1.0.0', 'ok': True}, {'id': 'pb', 'version': '1.0.0', 'ok': False}]}
        fehler, p = self.lauf([paket('pa'), paket('pb', github='jemand', dms='>=0.400.0'), paket('pc')], pruefung=pruefung, waisen={'pc': '2026-11-01'})
        self.assertEqual([], fehler)
        self.assertEqual({'pflege': 'offiziell', 'ablago': '0.352.0', 'passt': True, 'tests': 'gruen', 'geprueft': '2026-12-13T03:17:00Z'}, p['pa'])
        self.assertEqual({'pflege': 'community', 'ablago': '0.352.0', 'passt': False, 'tests': 'rot', 'geprueft': '2026-12-13T03:17:00Z'}, p['pb'])
        # pc steht nicht in der Prüfung: keine Plakette „Tests“ statt einer falschen.
        self.assertEqual({'pflege': 'verwaist', 'verwaistSeit': '2026-11-01', 'ablago': '0.352.0', 'passt': True}, p['pc'])

    def test_ohne_ablago_nur_pflege(self):
        fehler, p = self.lauf([paket('pa')], ablago=None, pruefung={'ablago': '0.352.0', 'pakete': [{'id': 'pa', 'version': '1.0.0', 'ok': True}]})
        self.assertEqual([], fehler)
        self.assertEqual({'pflege': 'offiziell'}, p['pa'])

    def test_kaputte_oder_leere_pruefung(self):
        for inhalt in ('', '{nicht json', '[]', json.dumps({'pakete': 'x'})):
            fehler, p = self.lauf([paket('pa')], pruefung=inhalt)
            self.assertEqual([], fehler)
            self.assertEqual({'pflege': 'offiziell', 'ablago': '0.352.0', 'passt': True}, p['pa'], inhalt)

    def test_pruefung_mit_anderer_version_zaehlt_nicht(self):
        _, p = self.lauf([paket('pa')], pruefung={'ablago': '0.351.0', 'pakete': [{'id': 'pa', 'version': '1.0.0', 'ok': True}]})
        self.assertNotIn('tests', p['pa'])

    def test_pruefung_einer_anderen_paketversion_zaehlt_nicht(self):
        _, p = self.lauf([paket('pa')], pruefung={'ablago': '0.352.0', 'pakete': [{'id': 'pa', 'version': '0.9.0', 'ok': True}]})
        self.assertNotIn('tests', p['pa'])

    def test_verwaist_ohne_paket_ist_ein_fehler(self):
        fehler, _ = self.lauf([paket('pa')], waisen={'gibtsnicht': '2026-11-01'})
        self.assertEqual(['werkzeuge/verwaist.yaml: gibtsnicht steht nicht im Katalog'], fehler)

    def test_ungueltige_ablago_version(self):
        _, p = self.lauf([paket('pa')], ablago='kaputt')
        self.assertEqual({'pflege': 'offiziell'}, p['pa'])


class VerwaistDatei(unittest.TestCase):
    def test_echte_datei_ist_gueltig_und_nennt_nur_vorhandene_pakete(self):
        ids = {p.name for p in (WURZEL / 'pakete').iterdir() if p.is_dir()}
        self.assertLessEqual(set(pl.verwaist()), ids)

    def test_format(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'verwaist.yaml'
            f.write_text('haus: 2026-11-01\n', encoding='utf-8')
            self.assertEqual({'haus': '2026-11-01'}, pl.verwaist(f))
            f.write_text('haus: November\n', encoding='utf-8')
            with self.assertRaises(ValueError):
                pl.verwaist(f)
            f.write_text('- haus\n', encoding='utf-8')
            with self.assertRaises(ValueError):
                pl.verwaist(f)


class Webseite(unittest.TestCase):
    def p(self, plaketten):
        x = paket('probe_gibtsnicht')
        if plaketten is not None:
            x['plaketten'] = plaketten
        return x

    def test_paketseite_zeigt_alle_plaketten(self):
        x = self.p({'pflege': 'offiziell', 'ablago': '0.352.0', 'passt': True, 'tests': 'gruen', 'geprueft': '2026-12-13T03:17:00Z'})
        h = w.detail(x, [x])
        self.assertIn('class="chips plaketten"', h)
        for text in ('vom Ablago-Projekt gepflegt', 'passt zu Ablago 0.352.0', 'Tests grün', '<dt>Prüfung</dt>'):
            self.assertIn(text, h)
        self.assertNotIn('plakette warn', h)

    def test_warnungen(self):
        x = self.p({'pflege': 'verwaist', 'verwaistSeit': '2026-11-01', 'ablago': '0.352.0', 'passt': False, 'tests': 'rot', 'geprueft': '2026-12-13T03:17:00Z'})
        h = w.detail(x, [x])
        self.assertEqual(3, h.count('chip plakette warn'))
        self.assertIn('passt nicht zu Ablago 0.352.0', h)
        k = w.kachel(x, 'de', '')
        self.assertIn('verwaist', k)
        self.assertIn('Tests rot', k)
        self.assertIn('tests failing', w.kachel(x, 'en', ''))

    def test_ohne_plaketten_wie_bisher(self):
        x = self.p(None)
        h = w.detail(x, [x])
        self.assertNotIn('plaketten', h)
        self.assertNotIn('<dt>Prüfung</dt>', h)
        k = w.kachel(self.p({'pflege': 'community', 'ablago': '0.352.0', 'passt': True, 'tests': 'gruen', 'geprueft': '2026-12-13T03:17:00Z'}), 'de', '')
        # Auf der Kachel nur Warnungen.
        self.assertNotIn('Tests', k)
        self.assertNotIn('Community', k)


if __name__ == '__main__':
    unittest.main()

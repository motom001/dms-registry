#!/usr/bin/env python3
"""Tests für werkzeuge/kennenlernen.py: python3 -m unittest werkzeuge/test_kennenlernen.py (Registry #436)."""
import copy
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kennenlernen  # noqa: E402
import pruefen  # noqa: E402

DATEI = kennenlernen.WURZEL / 'pakete/kennenlernen_privat_de/inhalt/kennenlernen.yaml'
PRIVAT = yaml.safe_load(DATEI.read_text(encoding='utf-8'))


class Kennenlernen(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(PRIVAT)
        self.miete = self.d['seiten'][1]['fragen'][0]['antworten'][0]

    def fehler(self, ab=(0, 357, 0)):
        return '\n'.join(kennenlernen.pruefe(self.d, ab, 10))

    def test_paket_fehlerfrei(self):
        self.assertEqual(list(pruefen.inhalt_validator('kennenlernen').iter_errors(self.d)), [])
        self.assertEqual(self.fehler(), '')

    def test_zu_altes_ablago(self):
        self.assertIn('erst ab 0.357.0', self.fehler((0, 356, 0)))

    def test_schema(self):
        for aendern in ({'farbe': 'rot'}, {'bild': 'rakete'}, {'folgt': [{'paket': 'haus', 'fehlt': 'x'}]}, {'beschriftungen': {'de': {'text': 'x'}}}):
            d = copy.deepcopy(self.d)
            d['seiten'][1]['fragen'][0]['antworten'][0].update(aendern)
            self.assertTrue(list(pruefen.inhalt_validator('kennenlernen').iter_errors(d)), aendern)

    def test_folgen_gegen_die_pakete(self):
        self.miete['folgt'] = [
            {'paket': 'gibtsnicht'},
            {'mappe': {'typ': 'haus:schloss', 'name': 'Schloss', 'werte': {'a': 'b'}}},
            {'mappe': {'typ': 'haus:immobilie', 'name': '{turmname}', 'werte': {'art': 'Schloss', 'turm': 1, 'eigentuemer': 'Ahorn'}}},
            {'fehlt': 'Brief von {fremd}'},
            {'notiz': 'x', 'wenn': {'frage': 'wohnen', 'eine_von': ['zelt']}},
        ]
        f = self.fehler()
        for erwartet in ('Paket „gibtsnicht“', 'Mappentyp „haus:schloss“', 'Option „Schloss“', 'kein Feld „turm“', '„eigentuemer“ ist ein Verweis',
                         'braucht auch bezeichnung', 'Platzhalter „fremd“', 'Platzhalter „turmname“', 'keine Antwort zelt'):
            self.assertIn(erwartet, f)

    def test_bedingungen_und_schluessel(self):
        self.d['seiten'][1]['wenn'] = {'frage': 'nerv', 'eine_von': ['steuer']}
        self.d['seiten'][2]['wenn'] = {'frage': 'wohnen', 'ab': 2}
        self.d['seiten'][3]['schluessel'] = 'leute'
        self.d['seiten'][3]['andere'] = {'titel': 'Und {person}?'}
        f = self.fehler()
        for erwartet in ('„nerv“ ist keine frühere Frage', '„ab“ passt nicht', 'Seite „leute“', 'nur mit teil: ich'):
            self.assertIn(erwartet, f)


if __name__ == '__main__':
    unittest.main()

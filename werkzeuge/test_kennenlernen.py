#!/usr/bin/env python3
"""Tests für werkzeuge/kennenlernen.py: python3 -m unittest werkzeuge/test_kennenlernen.py (Registry #436)."""
import copy
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kennenlernen  # noqa: E402
import pruefen  # noqa: E402


def lies(paket):
    return yaml.safe_load((kennenlernen.WURZEL / 'pakete' / paket / 'inhalt/kennenlernen.yaml').read_text(encoding='utf-8'))


def manifest(paket: str) -> dict:
    return yaml.safe_load((kennenlernen.WURZEL / 'pakete' / paket / 'manifest.yaml').read_text(encoding='utf-8'))


def texte(o) -> list[str]:
    if isinstance(o, dict):
        return [t for k, v in o.items() if k != 'werte' for t in texte(v)]
    return [t for x in o for t in texte(x)] if isinstance(o, list) else [o] if isinstance(o, str) else []


PRIVAT, BERUFLICH = lies('kennenlernen_privat_de'), lies('kennenlernen_beruflich_de')
JEDES_LAND = lies('kennenlernen_privat_welt'), lies('kennenlernen_beruflich_welt')
# Ämter, Steuern, Formulare und Rechtsformen, die es nur in Deutschland oder dort unter diesem Namen gibt.
NUR_DE = (
    r'\bHU\b|Plakette|MU-|\bDE\d|Deutsch|German|Grundsteuer|Hausgeld|Bezüge|Verbeamtet|Feuerstätten|Kindergeld|Familienkasse|U-Heft|Rundfunkbeitrag|'
    r'Pflegezusatz|Bonusheft|Betreuungsverf|Steuer-ID|Rentenversicherungsnummer|Riester|Rürup|Finanzamt|Handwerkskarte|Gewerbeanmeldung|'
    r'Berufsgenossen|Arbeitsagentur|Vereinsregister|Handelsregister|\bGbR\b|\bOHG\b|\bUG\b|Verfahrensdoku'
)


class Kennenlernen(unittest.TestCase):
    def setUp(self):
        self.d = copy.deepcopy(PRIVAT)
        self.wohnen = next(s for s in self.d['seiten'] if s['schluessel'] == 'wohnen')
        self.miete = self.wohnen['fragen'][0]['antworten'][0]

    def fehler(self, ab=(0, 357, 0), laender=('DE',)):
        return '\n'.join(kennenlernen.pruefe(self.d, ab, 10, laender))

    def test_pakete_fehlerfrei(self):
        for self.d in (PRIVAT, BERUFLICH):
            self.assertEqual(list(pruefen.inhalt_validator('kennenlernen').iter_errors(self.d)), [])
            self.assertEqual(self.fehler(), '')

    def test_jedes_land_ohne_regeln_eines_landes(self):
        for self.d, de in zip(JEDES_LAND, (PRIVAT, BERUFLICH), strict=True):
            self.assertEqual(list(pruefen.inhalt_validator('kennenlernen').iter_errors(self.d)), [])
            self.assertEqual(self.fehler(laender=()), '')
            # `werte` sind Auswahlwerte der Pakete, keine Texte der Fragen.
            self.assertEqual([t for t in texte(self.d) if re.search(NUR_DE, t)], [])
            for teil in ('seiten', 'themen'):
                self.assertEqual([s['schluessel'] for s in self.d[teil]], [s['schluessel'] for s in de[teil]])
            nur_de = {p for p in kennenlernen.genannte_pakete(self.d) if manifest(p).get('laender') == ['DE']}
            self.assertEqual(nur_de, set())

    def test_betrieb_je_branche_genau_eine_auswahl(self):
        seiten = {s['schluessel']: s for s in BERUFLICH['seiten']}
        for branche in [a['schluessel'] for a in seiten['branche']['fragen'][0]['antworten']] + [None]:
            for seite, anfang in (('team', 'bereiche_'), ('berg', 'berg_')):
                bedingungen = [
                    next(b for b in (f['wenn'] if isinstance(f['wenn'], list) else [f['wenn']]) if b['frage'] == 'branche')
                    for f in seiten[seite]['fragen'] if f['schluessel'].startswith(anfang)
                ]
                dran = [b for b in bedingungen if (branche in b['eine_von'] if 'eine_von' in b else branche not in b['keine_von'])]
                self.assertEqual(len(dran), 1, (branche, seite))

    def test_werte_aus_laenderteilen(self):
        # „Kindergeld“ bringt nur der deutsche Teil von „Ämter & Papiere“ mit (Registry #427).
        for laender in ((), ('AT',), ('DE', 'AT')):
            self.assertIn('Option „Kindergeld“', self.fehler(laender=laender))

    def test_zugesagte_erinnerungen_sind_an(self):
        # Wer Termine nennt, verlässt sich darauf (#452): Auch die Pakete, die nur über einen Mappentyp folgen, zählen.
        self.assertLessEqual({'fahrzeuge', 'vertraege', 'aemter', 'gesundheit'}, kennenlernen.genannte_pakete(PRIVAT))
        with mock.patch.object(kennenlernen, 'stille_erinnerungen', lambda p: ['HU wird bald fällig'] if p == 'fahrzeuge' else []):
            self.assertIn('fahrzeuge: die Erinnerung „HU wird bald fällig“ ist nicht vorausgewählt', self.fehler())

    def test_zu_altes_ablago(self):
        self.assertIn('erst ab 0.357.0', self.fehler((0, 356, 0)))

    def test_schema(self):
        for aendern in ({'farbe': 'rot'}, {'bild': 'rakete'}, {'folgt': [{'paket': 'haus', 'fehlt': 'x'}]}, {'beschriftungen': {'de': {'text': 'x'}}}):
            d = copy.deepcopy(self.d)
            d['seiten'][2]['fragen'][0]['antworten'][0].update(aendern)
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

    def test_wohin_nur_zum_naechsten_schritt(self):
        self.miete['folgt'] = [{'naechstes': 'Postfach verbinden', 'wohin': 'postfaecher'}]
        self.assertEqual(self.fehler(), '')
        self.assertEqual(list(pruefen.inhalt_validator('kennenlernen').iter_errors(self.d)), [])
        self.miete['folgt'] = [{'fehlt': 'Mietvertrag', 'wohin': 'postfaecher'}]
        self.assertIn('wohin geht nur mit naechstes', self.fehler())
        self.miete['folgt'] = [{'naechstes': 'Postfach verbinden', 'wohin': 'mond'}]
        self.assertTrue(list(pruefen.inhalt_validator('kennenlernen').iter_errors(self.d)))

    def test_zu_nennt_eine_mappe(self):
        # „Bitte vervollständigen“ (dms #2657): zu nennt die Mappe, an der etwas fehlt.
        self.miete['folgt'] = [{'fehlt': 'Mietvertrag', 'zu': 'wohnen'}]
        self.assertEqual(self.fehler(), '')
        self.assertEqual(list(pruefen.inhalt_validator('kennenlernen').iter_errors(self.d)), [])
        self.miete['folgt'] = [{'fehlt': 'Mietvertrag', 'zu': 'gibtsnicht'}, {'naechstes': 'Ablegen', 'zu': 'wohnen'}]
        f = self.fehler()
        for erwartet in ('keine Mappe hat die Kennung „gibtsnicht“', 'zu geht nur mit fehlt'):
            self.assertIn(erwartet, f)

    def test_pakete_bringen_die_vorlage_mit(self):
        # Den Schlüssel kennt Ablago fest; ohne ihn bliebe alles auf der Startseite.
        for paket in (f'kennenlernen_{p}_{wo}' for p in ('privat', 'beruflich') for wo in ('de', 'welt')):
            liste = yaml.safe_load((kennenlernen.WURZEL / 'pakete' / paket / 'inhalt/ablaufvorlagen.yaml').read_text(encoding='utf-8'))
            self.assertEqual([v['schluessel'] for v in liste], ['vervollstaendigen'])

    def test_bedingungen_und_schluessel(self):
        self.d['seiten'][2]['wenn'] = {'frage': 'nerv', 'eine_von': ['steuer']}
        self.d['seiten'][3]['wenn'] = {'frage': 'wohnen', 'ab': 2}
        self.d['seiten'][4]['schluessel'] = 'leute'
        self.d['seiten'][4]['andere'] = {'titel': 'Und {person}?'}
        f = self.fehler()
        for erwartet in ('„nerv“ ist keine frühere Frage', '„ab“ passt nicht', 'Seite „leute“', 'nur mit teil: ich'):
            self.assertIn(erwartet, f)

    def test_schema_themen(self):
        for aendern in ({'je': 'hund'}, {'mehr': {'text': 'Noch eins'}}, {'mappe': {'typ': 'haus:immobilie', 'name': 'x', 'werte': {'a': 'b'}}},
                        {'fragen': [{'schluessel': 'x', 'art': 'datum', 'genau': 'tag'}]}):
            d = copy.deepcopy(self.d)
            d['themen'][0]['seiten'][0].update(aendern)
            self.assertTrue(list(pruefen.inhalt_validator('kennenlernen').iter_errors(d)), aendern)

    def test_verweise(self):
        def vertrag(**werte):
            return {'mappe': {'typ': 'vertraege:vertrag', 'name': 'x', 'werte': {'bezeichnung': 'x', **werte}}}
        orga = {'typ': 'basis:organisation', 'name': 'x', 'werte': {'name': 'x'}}
        self.miete['folgt'] = [
            vertrag(art={'vorgabe': 'vertraege:gibtsnicht'}),
            vertrag(art={'mappe': orga}),
            vertrag(von={'person': 'wohnen'}),
            vertrag(von={'personen': 'person'}),
            vertrag(bezeichnung={'person': 'person'}),
            {'mappe': {**vertrag()['mappe'], 'gleich': ['von']}},
            {'mappe': {'typ': 'haus:immobilie', 'name': 'x', 'werte': {'bezeichnung': 'x', 'art': '{wert}'}}},
            {'mappe': {'typ': 'haus:wartung', 'name': 'x', 'werte': {'gegenstand': 'Heizung', 'naechste_faellig': '{wert}'}}},
        ]
        f = self.fehler()
        for erwartet in ('Vorgabe „vertraege:gibtsnicht“', '„art“ zeigt nicht auf „basis:organisation“', '„wohnen“ ist keine Frage nach Personen',
                         'nimmt nur eine Mappe', '„bezeichnung“ ist kein Verweis', 'gleich: „von“', 'nur eine feste Option', 'ist ein Datum'):
            self.assertIn(erwartet, f)

    def test_themen_und_neue_fragen(self):
        erstes = self.d['themen'][0]
        erstes['kennt'] = 'fremd'
        erstes['seiten'][0]['fragen'] = [
            {'schluessel': 'a1', 'art': 'zeilen', 'aus': ['nerv', 'leute'], 'folgt': [{'fehlt': '{zeile} von {wer}'}]},
            {'schluessel': 'a2', 'art': 'zahl', 'text': '{wert}?', 'plus': 'Noch eins', 'folgt': [{'fehlt': '{anbieter}'}]},
            {'schluessel': 'nummer', 'art': 'auswahl', 'text': 'Und?'},
        ]
        f = self.fehler()
        for erwartet in ('kennt: die Frage „fremd“', 'aus: „leute“', 'plus passt nicht zu art: zahl', 'text: den Platzhalter „wert“',
                         'fehlt: den Platzhalter „anbieter“', 'Frage „nummer“', 'braucht antworten oder aus'):
            self.assertIn(erwartet, f)
        self.assertNotIn('Platzhalter „zeile“', f)


if __name__ == '__main__':
    unittest.main()

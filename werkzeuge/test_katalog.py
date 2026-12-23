"""Tests für werkzeuge/katalog.py: Empfehlungsliste und passtZu (#198)."""
import sys
import unittest

import yaml
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import katalog  # noqa: E402


class Empfohlen(unittest.TestCase):
    def test_reihenfolge_und_nur_vorhandene(self):
        pakete = {'haushalt': {}, 'basis': {}, 'vertraege': {}}
        e = katalog.empfehlungen(pakete)
        self.assertEqual(e, [x for x in e if x in pakete])
        self.assertEqual(e[:2], ['basis', 'haushalt'])  # Reihenfolge wie in empfohlen.yaml

    def test_leer_ohne_treffer(self):
        self.assertEqual(katalog.empfehlungen({'gibtsnicht': {}}), [])


class PasstZu(unittest.TestCase):
    def test_aus_manifest(self):
        pakete = {'compliance': {'id': 'compliance'}, 'basis': {'id': 'basis', 'passtZu': ['beruflich']}}
        manifeste = {'compliance': {'passtZu': ['beruflich']}, 'basis': {}}
        self.assertEqual(katalog.herausgeber_und_umzug(pakete, manifeste), [])
        self.assertEqual(pakete['compliance']['passtZu'], ['beruflich'])
        self.assertNotIn('passtZu', pakete['basis'])  # neue Version ohne passtZu passt wieder für alle

    def test_ohne_paketordner_bleibt_es(self):
        pakete = {'alt': {'id': 'alt', 'passtZu': ['beruflich']}}
        katalog.herausgeber_und_umzug(pakete, {})
        self.assertEqual(pakete['alt']['passtZu'], ['beruflich'])

    def test_laender(self):
        pakete = {'aemter': {'id': 'aemter'}, 'basis': {'id': 'basis', 'laender': ['DE']}, 'alt': {'id': 'alt', 'laender': ['AT']}}
        katalog.herausgeber_und_umzug(pakete, {'aemter': {'laender': ['DE']}, 'basis': {}})
        self.assertEqual([p.get('laender') for p in pakete.values()], [['DE'], None, ['AT']])



class Stufe(unittest.TestCase):
    """Stufe für „Was Ablago darf“ wie paketStufe in Ablago (Registry #234, motom001/dms#1562)."""

    def test_stufen(self):
        self.assertEqual(katalog.paket_stufe({}), 'vorlagen')
        self.assertEqual(katalog.paket_stufe({'code': {'netz': []}}), 'lokal')
        self.assertEqual(katalog.paket_stufe({'code': {'netz': ['https://api.example.org']}}), 'netz')
        # dms:nach-aussen (motom001/dms#1564) zählt als Netz.
        self.assertEqual(katalog.paket_stufe({'code': {'netz': [], 'rechte': {'schnittstellen': ['dms:nach-aussen']}}}), 'netz')
        dienst = {'einstellungen': [{'abschnitt': 'A', 'felder': [{'schluessel': 'url', 'typ': 'adresse'}]}]}
        self.assertEqual(katalog.paket_stufe({'code': {'netz': [], **dienst}}), 'netz')

    def test_offizielle_pakete(self):
        # Nur KI-Assistent, Sicherung (WebDAV, S3) und der Abruf beim KBA (fahrzeuge.kba, #278: nur nach Klick, nur zu
        # www.kba-online.de) nutzen das Internet, dazu Nach außen (motom001/dms#1564: „URL aufrufen“ und „E-Mail senden“
        # an selbst freigegebene Ziele); alle anderen Helfer arbeiten nur hier.
        manifeste = {d.name: yaml.safe_load((d / 'manifest.yaml').read_text(encoding='utf-8'))
                     for d in (katalog.WURZEL / 'pakete').iterdir() if (d / 'manifest.yaml').exists()}
        self.assertEqual(sorted(k for k, m in manifeste.items() if katalog.paket_stufe(m) == 'netz'), ['fahrzeuge.kba', 'kalender_caldav', 'ki_assistent', 'nach_aussen', 'sicherung_s3', 'sicherung_webdav'])



class EmpfohlenOhneFestesNetz(unittest.TestCase):
    """In werkzeuge/empfohlen.yaml kein Paket mit fest eingebautem Ziel im Internet (code.netz) – Ablago übernimmt
    Empfehlungen bei der Einrichtung ohne Haken; „von sich aus keine Verbindung“ soll wahr bleiben (Sicherheit,
    Prüfung Handbuch 13.4 M, Registry #262). Pakete, die nur mit einer selbst eingetragenen Dienst-Adresse
    hinausgehen, sind erlaubt."""

    def test_empfohlen(self):
        liste = yaml.safe_load((katalog.WURZEL / 'werkzeuge' / 'empfohlen.yaml').read_text(encoding='utf-8')) or []
        mit_netz = []
        for pid in liste:
            m = katalog.WURZEL / 'pakete' / str(pid) / 'manifest.yaml'
            if m.exists() and ((yaml.safe_load(m.read_text(encoding='utf-8')) or {}).get('code') or {}).get('netz'):
                mit_netz.append(pid)
        self.assertEqual(mit_netz, [])


if __name__ == '__main__':
    unittest.main()


class Zurueckgezogen(unittest.TestCase):
    """Zurückgezogene Versionen (werkzeuge/zurueckgezogen.yaml) fallen aus dem bisherigen Katalog, ein Paket ohne
    Versionen ganz (Rechnungen, #208)."""

    def test_versionen_und_paket_fallen_weg(self):
        pakete = {'alt': {'id': 'alt', 'versionen': [{'version': '1.1.0'}, {'version': '1.0.0'}]},
                  'teil': {'id': 'teil', 'versionen': [{'version': '2.0.0'}, {'version': '1.0.0'}]},
                  'bleibt': {'id': 'bleibt', 'versionen': [{'version': '1.0.0'}]}}
        raus = katalog.ohne_zurueckgezogene(pakete, {'alt-v1.1.0', 'alt-v1.0.0', 'teil-v1.0.0'})
        self.assertEqual(sorted(pakete), ['bleibt', 'teil'])
        self.assertEqual([v['version'] for v in pakete['teil']['versionen']], ['2.0.0'])
        self.assertEqual(sorted(raus), [('alt', '1.0.0'), ('alt', '1.1.0'), ('teil', '1.0.0')])

    def test_liste_im_repository(self):
        self.assertIn('rechnungen-v1.3.0', katalog.zurueckgezogen())


class Darf(unittest.TestCase):
    """Angaben für „Was Ablago darf“ im Katalog (motom001/dms#2022)."""

    def test_angaben(self):
        m = {'herausgeber': 'app.ablago', 'code': {
            'netz': ['https://api.example.org'],
            'rechte': {'schnittstellen': ['dms:texterkennung']},
            'einstellungen': [
                {'abschnitt': 'A', 'felder': [{'schluessel': 'url', 'name': 'Server', 'typ': 'adresse'}, {'schluessel': 'x', 'typ': 'text'}]},
                {'abschnitt': 'L', 'liste': 'eintraege', 'felder': [{'schluessel': 'y', 'typ': 'adresse'}]},
            ],
        }}
        self.assertEqual(katalog.darf_angaben(m), {
            'netz': ['https://api.example.org'],
            'adressen': [{'schluessel': 'url', 'name': 'Server'}],
            'schnittstellen': ['dms:texterkennung'],
            'herausgeber': 'app.ablago',
        })

    def test_adresse_je_benutzer(self):
        # Kalender (motom001/dms#2164): nur eine Adresse je Benutzer – trotzdem Netz, mit eigener Angabe.
        m = {'code': {'netz': [], 'benutzereinstellungen': {'name': 'Kalender', 'einstellungen': [
            {'abschnitt': 'Verbindung', 'felder': [{'schluessel': 'adresse', 'name': 'Kalender', 'typ': 'adresse'}]}]}}}
        self.assertEqual(katalog.paket_stufe(m), 'netz')
        self.assertEqual(katalog.darf_angaben(m), {'netz': [], 'adressen': [], 'adressenJeBenutzer': [{'schluessel': 'adresse', 'name': 'Kalender'}], 'schnittstellen': []})
        self.assertNotIn('adressenJeBenutzer', katalog.darf_angaben({'code': {'netz': []}}))

    def test_name_faellt_auf_schluessel_zurueck(self):
        m = {'code': {'einstellungen': [{'felder': [{'schluessel': 'url', 'typ': 'adresse'}]}]}}
        self.assertEqual(katalog.darf_angaben(m), {'netz': [], 'adressen': [{'schluessel': 'url', 'name': 'url'}], 'schnittstellen': []})

    def test_alle_offiziellen_pakete_passen_zum_schema(self):
        import json
        from jsonschema import Draft202012Validator
        schema = json.loads((katalog.WURZEL / 'schema/katalog.schema.json').read_text(encoding='utf-8'))
        darf = Draft202012Validator({**schema['$defs']['paketversion']['properties']['darf'], '$defs': schema['$defs']})
        for d in (katalog.WURZEL / 'pakete').iterdir():
            if not (d / 'manifest.yaml').exists():
                continue
            m = yaml.safe_load((d / 'manifest.yaml').read_text(encoding='utf-8'))
            if isinstance(m.get('code'), dict):
                self.assertEqual(list(darf.iter_errors(katalog.darf_angaben(m))), [], d.name)


class Bedarf(unittest.TestCase):
    """Wo ein Paket hilft (motom001/dms#2403): Ablago bietet es dort an, wo es fehlt."""

    @staticmethod
    def manifest(pid: str) -> dict:
        return yaml.safe_load((katalog.WURZEL / 'pakete' / pid / 'manifest.yaml').read_text(encoding='utf-8'))

    def test_aktionen_mit_ihren_feldern(self):
        self.assertEqual(katalog.bedarf_von(self.manifest('fahrzeuge.kba')), {'mappentypen': [
            {'typ': 'fahrzeuge:hauptuntersuchung', 'name': 'Daten beim KBA abrufen', 'felder': ['digitaler_bericht']},
            {'typ': 'fahrzeuge:fahrzeug', 'name': 'Technische Daten beim KBA abrufen', 'felder': ['fin']},
        ]})

    def test_nur_angebot(self):
        m = {'ergaenzt': 'fahrzeuge', 'code': {'angebote': [{'mappentypen': ['fahrzeuge:hu', 'haus:haus'], 'knopf': 'Abrufen'}]}}
        self.assertEqual(katalog.bedarf_von(m), {'mappentypen': [{'typ': 'fahrzeuge:hu', 'name': 'Abrufen', 'felder': []}]})

    def test_dateitypen(self):
        self.assertIn('image/tiff', katalog.bedarf_von(self.manifest('bildformate'))['umwandeln'])
        self.assertIn('message/rfc822', katalog.bedarf_von(self.manifest('office_email'))['volltext'])

    def test_eigene_typen_zaehlen_nicht(self):
        self.assertEqual(katalog.bedarf_von({'mappenaktionen': [{'name': 'A', 'mappentypen': ['rechnung']}], 'code': {}}), {})

    def test_alle_offiziellen_pakete_passen_zum_schema(self):
        import json
        from jsonschema import Draft202012Validator
        schema = json.loads((katalog.WURZEL / 'schema/katalog.schema.json').read_text(encoding='utf-8'))
        pruefer = Draft202012Validator(schema['$defs']['paketversion']['properties']['bedarf'])
        for d in (katalog.WURZEL / 'pakete').iterdir():
            if (d / 'manifest.yaml').exists() and (b := katalog.bedarf_von(self.manifest(d.name))):
                self.assertEqual(list(pruefer.iter_errors(b)), [], d.name)

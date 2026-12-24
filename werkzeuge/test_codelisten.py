"""Tests für werkzeuge/codelisten.py und die Prüfung von quellen.yaml (#280) – ohne Netz, ohne echtes Issue.

    python3 -m unittest werkzeuge/test_codelisten.py
"""
import datetime, json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codelisten  # noqa: E402
import pruefen  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
KENNUNG = 'urn:xoev-de:bund:kba:codeliste:typderuntersuchung'

# Gekürzte Antwort von /api/codeliste/<kennung>/gueltigeVersion, Elemente und Reihenfolge wie im Probelauf vom 22.12.2026
# (#394). Das ist kein Genericode, sondern die Beschreibung der Version. Für den Test geändert: Version 2.1 statt 2.0
# und der Text der Änderung.
ANTWORT = f'''<?xml version="1.0" encoding="UTF-8"?>
<VersionCodeliste>
  <kennung>{KENNUNG}_2.1</kennung>
  <version>2.1</version>
  <beschreibung>Die Codeliste differenziert Typen von Untersuchungen.</beschreibung>
  <zeitpunktEinstellung>2026-01-30T15:44:48.364Z</zeitpunktEinstellung>
  <statusVeroeffentlichung><code>VEROEFFENTLICHT</code></statusVeroeffentlichung>
  <statusVerwendung><code>AKTUELL</code></statusVerwendung>
  <statusFassung><code>ENDFASSUNG</code></statusFassung>
  <datumGueltigkeitAb>2026-09-02</datumGueltigkeitAb>
  <versionCodelistenHandbuch>1.2</versionCodelistenHandbuch>
  <aenderungZurVorversion>Neuer Wert 3 „Nachprüfung nach Unfall“.</aenderungZurVorversion>
  <codeliste.kennung>{KENNUNG}</codeliste.kennung>
  <technischerBestandteilGenericode><datei>
    <dateiname>TypDerUntersuchung-2.0.xml</dateiname><encoding>UTF-8</encoding><mimeType>application/xml</mimeType>
  </datei></technischerBestandteilGenericode>
</VersionCodeliste>'''.encode()

ECOC_KONFIGURATION = json.dumps({'apiUrl': '/api', 'apiKey': 'oeffentlich-123'}).encode()
ECOC_DOKUMENTE = json.dumps([
    {'name': 'IVI 2.0 Release documentation', 'files': [
        {'fileName': 'IVI 2.0 - Initial Vehicle Information XSD-20261214.xsd', 'url': '/files/a.xsd'},
        {'fileName': 'IVI 2.0 - Messagebook Excelformat - V3.3.xlsx'},
        {'fileName': 'IVI 2.0 - Release Notes.pdf'},
    ], 'folders': [
        {'name': 'Archived versions', 'files': [{'fileName': 'IVI 2.0 - Initial Vehicle Information XSD-20260928.xsd'}]},
    ]},
    {'name': 'IVI 1.x', 'files': [{'fileName': 'IVI 1.3.xsd'}]},
]).encode()

ECOC_EINTRAG = {'art': 'eucaris-ecoc', 'ordner': 'IVI 2.0 Release documentation',
                'dateien': ['IVI 2.0 - Initial Vehicle Information XSD-20260928.xsd',
                            'IVI 2.0 - Messagebook Excelformat - V3.3.xlsx', 'IVI 2.0 - Release Notes.pdf']}


class Netz:
    """Antwortet wie XRepository und EUCARIS; fehlt eine Adresse, ist die Quelle „nicht erreichbar“."""

    def __init__(self, antworten: dict[str, bytes]):
        self.antworten, self.anfragen = antworten, []

    def __call__(self, url: str, kopf: dict) -> bytes:
        self.anfragen.append((url, kopf))
        if url not in self.antworten:
            raise OSError(f'nicht erreichbar: {url}')
        return self.antworten[url]


XREPO_URL = f'https://www.xrepository.de/api/codeliste/{KENNUNG}/gueltigeVersion'
ECOC_NETZ = {'https://ecoc.eucaris.net/api/Configuration': ECOC_KONFIGURATION,
             'https://ecoc.eucaris.net/api/Documents': ECOC_DOKUMENTE}


class OhneVersion(unittest.TestCase):
    """Ändert sich das Format, sagt der Fehler, was stattdessen in der Antwort stand (#394)."""

    def test_fehler_nennt_elemente(self):
        netz = Netz({XREPO_URL: b'<Liste><Kennung>abc</Kennung><Leer/></Liste>'})
        with self.assertRaisesRegex(ValueError, 'keine Version.*Liste, Kennung=abc, Leer'):
            codelisten.xrepository_stand(KENNUNG, netz)

    def test_gueltig_ab(self):
        self.assertEqual(codelisten.xrepository_stand(KENNUNG, Netz({XREPO_URL: ANTWORT}))['gueltigAb'], '2026-09-02')


class AlteVersion(unittest.TestCase):
    """Eine absichtlich alte Version in quellen.yaml ergibt das erwartete Issue – angelegt wird nichts."""

    def test_issue_text(self):
        quellen = [('fahrzeuge', {'art': 'xrepository', 'kennung': KENNUNG, 'version': '2.0',
                                  'felder': ['Hauptuntersuchung → Untersuchung']})]
        meldungen, zustand, _ = codelisten.pruefe(quellen, Netz({XREPO_URL: ANTWORT}), {})
        self.assertEqual(zustand, {})
        self.assertEqual(len(meldungen), 1)
        m = meldungen[0]
        self.assertEqual(m['titel'], 'Codeliste „typderuntersuchung“ hat eine neue Version 2.1 (fahrzeuge)')
        self.assertTrue(m['text'].startswith(f'<!-- codeliste: {KENNUNG} -->\nAls Entwickler'))
        for teil in ('| Paket | `fahrzeuge` |', '| Version in `quellen.yaml` | 2.0 |', '| Gültige Version im XRepository | 2.1 |',
                     '| Felder im Paket | Hauptuntersuchung → Untersuchung |',
                     '**Änderung zur Vorversion:** Neuer Wert 3 „Nachprüfung nach Unfall“.',
                     f'Codeliste: https://www.xrepository.de/details/{KENNUNG}_2.1'):
            self.assertIn(teil, m['text'])

    def test_aktuell_keine_meldung(self):
        quellen = [('fahrzeuge', {'art': 'xrepository', 'kennung': KENNUNG, 'version': '2.1'})]
        meldungen, _, protokoll = codelisten.pruefe(quellen, Netz({XREPO_URL: ANTWORT}), {})
        self.assertEqual(meldungen, [])
        self.assertIn(f'{KENNUNG}: aktuell (fahrzeuge)', protokoll)

    def test_gleiche_liste_in_zwei_paketen_einmal_gefragt(self):
        e = {'art': 'xrepository', 'kennung': KENNUNG, 'version': '2.0'}
        netz = Netz({XREPO_URL: ANTWORT})
        meldungen, _, _ = codelisten.pruefe([('fahrzeuge', e), ('fahrzeuge.kba', dict(e))], netz, {})
        self.assertEqual(len(netz.anfragen), 1)
        self.assertEqual(len(meldungen), 1)
        self.assertIn('(fahrzeuge, fahrzeuge.kba)', meldungen[0]['titel'])

    def test_recht_nach_einem_jahr(self):
        e = {'art': 'recht', 'titel': 'Zustellgesetz § 26', 'link': 'https://example.org/26', 'geprueft': '2026-12-24', 'felder': ['Bescheid → Frist']}
        def pruefe(heute):
            return codelisten.pruefe([('aemter.at', e)], lambda *_: self.fail('Gesetze fragt niemand ab'), {}, heute)
        self.assertEqual(pruefe(datetime.date(2027, 12, 24))[0], [])
        meldungen, zustand, _ = pruefe(datetime.date(2027, 12, 25))
        self.assertEqual(zustand, {})
        self.assertEqual(meldungen[0]['titel'], 'Noch aktuell? „Zustellgesetz § 26“ (aemter.at)')
        self.assertIn('<!-- codeliste: recht:https://example.org/26 -->', meldungen[0]['text'])

    def test_ohne_aenderung_zur_vorversion(self):
        xml = ANTWORT.replace(b'<aenderungZurVorversion>Neuer Wert 3 \xe2\x80\x9eNachpr\xc3\xbcfung nach Unfall\xe2\x80\x9c.</aenderungZurVorversion>', b'')
        self.assertNotEqual(xml, ANTWORT)
        meldungen, _, _ = codelisten.pruefe([('fahrzeuge', {'art': 'xrepository', 'kennung': KENNUNG, 'version': '2.0'})],
                                            Netz({XREPO_URL: xml}), {})
        self.assertIn('**Änderung zur Vorversion:** in der Codeliste nicht angegeben.', meldungen[0]['text'])


class Ecoc(unittest.TestCase):
    def test_neue_xsd(self):
        netz = Netz(ECOC_NETZ)
        meldungen, _, _ = codelisten.pruefe([('fahrzeuge.kba', ECOC_EINTRAG)], netz, {})
        self.assertEqual(netz.anfragen[1][1]['X-API-Key'], 'oeffentlich-123')
        self.assertEqual(len(meldungen), 1)
        t = meldungen[0]['text']
        self.assertTrue(t.startswith('<!-- codeliste: eucaris-ecoc:IVI 2.0 Release documentation -->'))
        self.assertIn('- neu: `IVI 2.0 - Initial Vehicle Information XSD-20261214.xsd`', t)
        self.assertIn('- nicht mehr da: `IVI 2.0 - Initial Vehicle Information XSD-20260928.xsd`', t)
        self.assertNotIn('IVI 1.3.xsd', t)
        self.assertNotIn('/files/a.xsd', t)

    def test_flache_liste(self):
        flach = [{'folder': 'IVI 2.0 Release documentation', 'name': 'a.xsd'},
                 {'folder': 'IVI 2.0 Release documentation/Archived versions', 'name': 'alt.xsd'},
                 {'folder': 'Sonstiges', 'name': 'b.pdf'}]
        self.assertEqual(codelisten.dateien_im_ordner(flach, 'IVI 2.0 Release documentation'), ['a.xsd'])

    def test_kein_schluessel_ist_fehlversuch(self):
        netz = Netz({**ECOC_NETZ, 'https://ecoc.eucaris.net/api/Configuration': b'{"theme": "hell"}'})
        meldungen, zustand, _ = codelisten.pruefe([('fahrzeuge.kba', ECOC_EINTRAG)], netz, {})
        self.assertEqual(meldungen, [])
        self.assertEqual(zustand, {'eucaris-ecoc:IVI 2.0 Release documentation': 1})


class NichtErreichbar(unittest.TestCase):
    QUELLEN = [('fahrzeuge', {'art': 'xrepository', 'kennung': KENNUNG, 'version': '2.0'})]

    def test_erst_beim_dritten_mal_ein_issue(self):
        zustand: dict = {}
        for n in (1, 2):
            meldungen, zustand, protokoll = codelisten.pruefe(self.QUELLEN, Netz({}), zustand)
            self.assertEqual(meldungen, [])
            self.assertEqual(zustand, {KENNUNG: n})
            self.assertTrue(protokoll[0].startswith('::warning'))
        meldungen, zustand, _ = codelisten.pruefe(self.QUELLEN, Netz({}), zustand)
        self.assertEqual(len(meldungen), 1)
        self.assertEqual(meldungen[0]['titel'], 'Quelle nicht abfragbar: „typderuntersuchung“ (XRepository)')
        self.assertIn('3-mal hintereinander', meldungen[0]['text'])
        self.assertTrue(meldungen[0]['text'].startswith(f'<!-- codeliste-fehler: {KENNUNG} -->'))

    def test_erfolg_setzt_zurueck(self):
        _, zustand, _ = codelisten.pruefe(self.QUELLEN, Netz({XREPO_URL: ANTWORT}), {KENNUNG: 2})
        self.assertEqual(zustand, {})

    def test_kein_xml_ist_fehlversuch(self):
        _, zustand, _ = codelisten.pruefe(self.QUELLEN, Netz({XREPO_URL: b'<html>Wartung'}), {})
        self.assertEqual(zustand, {KENNUNG: 1})


class Trocken(unittest.TestCase):
    def test_trocken_legt_nichts_an(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'fahrzeuge').mkdir()
            (Path(tmp) / 'fahrzeuge' / 'quellen.yaml').write_text(f'- art: xrepository\n  kennung: {KENNUNG}\n  version: "2.0"\n')
            zustand = Path(tmp) / 'zustand.json'
            alt_holen, alt_gh = codelisten.holen, codelisten.gh
            codelisten.holen = Netz({XREPO_URL: ANTWORT})
            codelisten.gh = lambda *a: self.fail('kein Aufruf von GitHub im Trockenlauf')
            try:
                self.assertEqual(codelisten.main(['--trocken', '--pakete', tmp, '--zustand', str(zustand)]), 0)
            finally:
                codelisten.holen, codelisten.gh = alt_holen, alt_gh
            self.assertFalse(zustand.exists())

    def test_schon_offen_kein_zweites(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'fahrzeuge').mkdir()
            (Path(tmp) / 'fahrzeuge' / 'quellen.yaml').write_text(f'- art: xrepository\n  kennung: {KENNUNG}\n  version: "2.0"\n')
            aufrufe = []

            def gh(*a):
                aufrufe.append(a)
                return json.dumps([{'body': f'<!-- codeliste: {KENNUNG} -->\nalt'}])
            alt_holen, alt_gh = codelisten.holen, codelisten.gh
            codelisten.holen, codelisten.gh = Netz({XREPO_URL: ANTWORT}), gh
            try:
                codelisten.main(['--repo', 'o/r', '--pakete', tmp])
            finally:
                codelisten.holen, codelisten.gh = alt_holen, alt_gh
            self.assertEqual(len(aufrufe), 1)  # nur die Liste der offenen Issues, kein POST


class Schema(unittest.TestCase):
    def fehler(self, text: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'quellen.yaml').write_text(text, encoding='utf-8')
            return pruefen.pruefe_quellen(Path(tmp))

    def test_gueltig(self):
        self.assertEqual(self.fehler(f'- art: xrepository\n  kennung: {KENNUNG}\n  version: "2.0"\n  link: https://www.xrepository.de/\n'
                                     '- art: eucaris-ecoc\n  ordner: IVI 2.0 Release documentation\n  dateien: [a.xsd]\n'), [])

    def test_ohne_version(self):
        self.assertTrue(self.fehler(f'- art: xrepository\n  kennung: {KENNUNG}\n'))

    def test_falsche_kennung(self):
        self.assertTrue(self.fehler('- art: xrepository\n  kennung: typderuntersuchung\n  version: "2.0"\n'))

    def test_version_als_zahl(self):
        self.assertTrue(self.fehler(f'- art: xrepository\n  kennung: {KENNUNG}\n  version: 2.0\n'))

    def test_doppelt(self):
        e = f'- art: xrepository\n  kennung: {KENNUNG}\n  version: "2.0"\n'
        self.assertIn('steht doppelt', ' '.join(self.fehler(e + e)))

    def test_pakete_im_repo(self):
        for d in sorted((WURZEL / 'pakete').glob('*/quellen.yaml')):
            self.assertEqual(pruefen.pruefe_quellen(d.parent), [], d)


if __name__ == '__main__':
    unittest.main()

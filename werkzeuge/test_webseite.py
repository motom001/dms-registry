"""Tests für webseite.py: Die DMS-Version kommt nur im Fragment #dms=…, nie als Query (motom001/dms#622).

    python3 -m unittest werkzeuge/test_webseite.py

Ein Query (?dms=…) ginge an GitHub Pages und stünde dort im Zugriffsprotokoll – das Fragment nicht.
"""
import json, re, sys, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import webseite as w  # noqa: E402

FRAGMENT = r"/(?:^#|&)dms=(\d+\.\d+\.\d+)(?:&|$)/.exec(location.hash)"


class VersionNurImFragment(unittest.TestCase):
    def test_dms_js_liest_fragment_merkt_und_entfernt_es(self):
        self.assertIn(FRAGMENT, w.SKRIPT)
        self.assertIn("VSCHL = 'dms-version'", w.SKRIPT)
        self.assertIn("history.replaceState(null, '', location.pathname + location.search)", w.SKRIPT)
        self.assertIn('window.dmsVersion = { lies: liesVersion, merke: merkeVersion }', w.SKRIPT)

    def test_sammelseite_nutzt_dms_js_und_liest_die_adresse_nicht(self):
        html = w.sammelseite()
        # dms.js (liest das Fragment) muss vor sammeldatei.js laufen: beide „defer“, also Reihenfolge im Kopf.
        dms, sammel = html.index('dms.js?v='), html.index('sammeldatei.js?v=')
        self.assertLess(dms, sammel)
        self.assertIn('window.dmsVersion.lies()', w.SAMMEL_SKRIPT)
        self.assertIn('window.dmsVersion.merke(', w.SAMMEL_SKRIPT)
        for verboten in ('location.search', 'location.hash', 'location.href', 'URLSearchParams', 'localStorage'):
            self.assertNotIn(verboten, w.SAMMEL_SKRIPT, verboten)

    def test_kein_skript_erwartet_die_version_als_query(self):
        for name, quelltext in (('dms.js', w.SKRIPT), ('sammeldatei.js', w.SAMMEL_SKRIPT)):
            self.assertIsNone(re.search(r"""get\(\s*['"]dms['"]\s*\)|[?&]dms=""", quelltext), name)
            # Query nur für Kategorie, Autor und Paketart (#165) (teilbare Filter), nie für die Version.
            for feld in re.findall(r"""\.(?:get|set)\(\s*['"]([^'"]+)['"]""", quelltext):
                self.assertIn(feld, {'kategorie', 'autor', 'art'}, (name, feld))

    def test_stand_haengt_auch_am_sammelskript(self):
        self.assertIn(f'sammeldatei.js?v={w.STAND}', w.sammelseite())


class VerweiseUndSaetze(unittest.TestCase):
    """Verweise aus den READMEs und der erste Satz auf der Kachel (#409)."""

    def test_verweise_aus_dem_repository(self):
        ordner = w.WURZEL / 'pakete' / 'pdfa'
        self.assertEqual(w.verweis_ziel('../texterkennung/README.md#sprachen', ordner), '../texterkennung/#sprachen')
        self.assertEqual(w.verweis_ziel('../texterkennung/', ordner), '../texterkennung/')
        self.assertEqual(w.verweis_ziel('README.md#e-mails', ordner), '#e-mails')
        self.assertEqual(w.verweis_ziel('../texterkennung_fra/', ordner), '../texterkennung.fra/')
        self.assertEqual(w.verweis_ziel('../../REGELN.md', ordner), f'{w.REGISTRY}/blob/main/REGELN.md')
        self.assertEqual(w.verweis_ziel('tests/', ordner), f'{w.REGISTRY}/tree/main/pakete/pdfa/tests')
        for fertig in ('https://example.org/x', '#ziel', 'mailto:a@example.org'):
            self.assertEqual(w.verweis_ziel(fertig, ordner), fertig)
        with self.assertRaises(SystemExit):
            w.verweis_ziel('gibtsnicht.md', ordner)

    def test_alle_paketseiten_haben_nur_erreichbare_verweise(self):
        for ordner in sorted((w.WURZEL / 'pakete').iterdir()):
            for datei in ('README.md', 'CHANGELOG.md'):
                if (ordner / datei).exists():
                    w.md((ordner / datei).read_text(encoding='utf-8'), ordner)

    def test_ueberschriften_haben_sprungziele_wie_auf_github(self):
        self.assertIn('id="schutz-gegen-erpressersoftware"', w.md('## Schutz gegen Erpressersoftware', w.WURZEL / 'pakete' / 'pdfa', spruenge=True))
        self.assertEqual(w.anker('Größe & „Maße“ (Überblick)'), 'größe--maße-überblick')

    def test_erster_satz_endet_nicht_an_einer_abkuerzung(self):
        self.assertEqual(w.ein_satz('Anfragen nach Art. 15 DSGVO erfassen. Dann mehr.'), 'Anfragen nach Art. 15 DSGVO erfassen.')
        self.assertEqual(w.ein_satz('Verträge, z. B. Strom. Dann mehr.'), 'Verträge, z. B. Strom.')
        self.assertEqual(w.ein_satz('Kurz. Lang.'), 'Kurz.')

    def test_nicht_gefunden_verweist_ab_der_wurzel(self):
        self.assertIn('<base href="/">', w.nicht_gefunden())


class BeispielDokumente(unittest.TestCase):
    """Katalogseite zeigt die Zahl der Beispiel-Dokumente neben der Zahl der Beispiele (Registry #137)."""

    def seite(self, inhalt: dict) -> str:
        v = {'version': '1.0.0', 'dms': '>=0.223.0', 'abhaengigkeiten': {}, 'inhalt': inhalt, 'code': False, 'archiv': 'archive/x.zip',
             'sha256': '0' * 64, 'groesse': 1, 'veroeffentlicht': '2026-11-08T00:00:00Z', 'quelle': '', 'readme': '', 'changelog': ''}
        p = {'id': 'probe_gibtsnicht', 'name': 'Probe', 'beschreibung': 'Test.', 'lizenz': 'MIT', 'autor': {'name': 'Lena', 'github': 'lena'}, 'aktuell': '1.0.0', 'versionen': [v]}
        return w.detail(p, [p])

    def test_mit_und_ohne_dokumente(self):
        h = self.seite({'mappentypen': [{'schluessel': 'a', 'name': 'A'}], 'sichten': [], 'beispiele': 2, 'beispieldokumente': 3})
        self.assertIn('2 Beispielmappen und 3 Beispiel-Dokumenten mit erfundenen Daten', h)
        self.assertIn('2 Beispielmappen (3 Dokumente)', h)
        h = self.seite({'mappentypen': [{'schluessel': 'a', 'name': 'A'}], 'sichten': [], 'beispiele': 2})
        self.assertIn('2 Beispielmappen mit erfundenen Daten', h)
        self.assertNotIn('Dokumente)', h)



class Universum(unittest.TestCase):
    """„Ablago-Universum“: Daten aus den echten Paketen, Unterpunkte in der Kopfzeile, beide Sprachen."""

    @classmethod
    def setUpClass(cls):
        import universum
        import yaml
        cls.u = universum
        cls.pakete = []
        for m in sorted((w.WURZEL / 'pakete').glob('*/manifest.yaml')):
            x = yaml.safe_load(m.read_text(encoding='utf-8'))
            cls.pakete.append({'id': x['id'], 'name': x['name'], 'beschreibung': x['beschreibung'], 'symbol': x.get('symbol')})
        cls.daten = universum.sammle(cls.pakete)

    def test_alle_mappentypen_sind_dabei(self):
        self.assertEqual(set(self.daten['T']), set(w.alle_typen(self.pakete)))

    def test_suche_kennt_jedes_paket(self):
        # Auch Helfer und Sprachen ohne eigene Mappentypen, sonst findet man sie im Universum nicht.
        mit_typen = {t['p'] for t in self.daten['T'].values()}
        self.assertEqual(mit_typen | set(self.daten['W']), {p['id'] for p in self.pakete})
        self.assertFalse(mit_typen & set(self.daten['W']))

        for pid, p in self.daten['P'].items():
            for x in p['ab']:
                self.assertIn(x, self.daten['P'], pid)

    def test_jedes_symbol_ist_gezeichnet(self):
        for x in (*self.daten['P'].values(), *self.daten['T'].values(), *self.daten['W'].values()):
            self.assertTrue(self.daten['FORM'][x['s']], x['n'])
        namen = [z.strip() for z in (w.WURZEL / 'werkzeuge' / 'ansichtsymbole.txt').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(set(self.u.FORMEN), {z for z in namen if z and not z.startswith('#')})

    def test_kein_paket_bringt_html_in_die_seite(self):
        self.assertEqual(self.u.sicher({'n': ['<img src=x onerror="a">', 3]}), {'n': ['&lt;img src=x onerror=&quot;a&quot;&gt;', 3]})
        for teil in 'PTSW':
            self.assertNotIn('<', json.dumps(self.daten[teil], ensure_ascii=False))

    def test_seite_in_beiden_sprachen_unter_katalog(self):
        for sprache, vor, name in (('de', '../', 'Ablago-Universum'), ('en', '../../', 'Ablago universe')):
            h = w.universumseite(sprache)
            self.assertIn(f'<a href="{vor}{w.SPRACHEN[sprache]}universum/index.html" aria-current="page">{name}</a>', h)
            self.assertIn(f'hreflang="{"en" if sprache == "de" else "de"}"', h)
            self.assertLess(h.index('universum-daten.js?v='), h.index('universum.js?v='))
            self.assertIn('<noscript>', h)
            katalog = h[h.index('<li class="ar-ober">'):h.index('</header>')]
            self.assertRegex(katalog, r'^<li class="ar-ober"><a [^>]*>(Katalog|Catalog)</a><ul class="ar-unter"')

    def test_unterpunkte_auf_jeder_seite(self):
        daneben = w.seite('Titel', '', 2)
        self.assertIn('<a href="../../universum/index.html">Ablago-Universum</a>', daneben)
        self.assertIn('<a href="../../index.html">Alle Pakete</a>', daneben)
        self.assertIn('<a href="../../index.html" aria-current="true">Alle Pakete</a>', w.seite('Paket', '', 2, ansicht='pakete'))

    def test_ohne_gebaute_oberflaeche_bricht_der_bau_ab(self):
        with unittest.mock.patch.object(self.u, 'GEBAUT', Path('/gibt/es/nicht')), self.assertRaises(SystemExit):
            self.u.pruefe_bau()


if __name__ == '__main__':
    unittest.main()


class Uebersicht(unittest.TestCase):
    """Katalog-Übersicht (#165): Paketarten, „Für den Anfang“, Sprachen und Ergänzungen nicht in der ersten Übersicht."""

    def paket(self, pid, **v):
        x = {'version': '1.0.0', 'dms': '>=0.1.0', 'code': False, 'inhalt': {'mappentypen': [], 'sichten': [], 'beispiele': 0}}
        x.update(v)
        return {'id': pid, 'name': pid, 'beschreibung': 'Erster Satz. Zweiter Satz.', 'autor': {'name': 'A', 'github': 'a'},
                'aktuell': '1.0.0', 'versionen': [x]}

    def test_paketart(self):
        self.assertEqual(w.paketart(self.paket('basis')), 'grundlagen')
        self.assertEqual(w.paketart(self.paket('sprache_fr', sprache={'kennung': 'fr'})), 'sprachen')
        self.assertEqual(w.paketart(self.paket('texterkennung_fra', ergaenzt={'paket': 'texterkennung'})), 'ergaenzungen')
        self.assertEqual(w.paketart(self.paket('haus', inhalt={'mappentypen': [{'schluessel': 'x', 'name': 'X'}]})), 'vorlagen')
        self.assertEqual(w.paketart(self.paket('benachrichtigungen')), 'automatisierungen')
        self.assertEqual(w.paketart(self.paket('pdfa', code=True)), 'funktionen')

    def test_kachel_klein_und_versteckt(self):
        k = w.kachel(self.paket('texterkennung_fra', ergaenzt={'paket': 'texterkennung'}))
        self.assertIn('data-versteckt="1"', k)
        self.assertIn('>Erster Satz.<', k)
        self.assertNotIn('Zweiter Satz.</span>', k)
        self.assertNotIn('data-versteckt', w.kachel(self.paket('pdfa', code=True)))

    def test_empfohlen_nur_vorhandene(self):
        pakete = [self.paket('basis'), self.paket('haus')]
        self.assertEqual([p['id'] for p in w.empfohlen(pakete)], ['basis'])

    def test_uebersicht(self):
        pakete = [self.paket('basis'), self.paket('pdfa', code=True), self.paket('sprache_fr', sprache={'kennung': 'fr'})]
        h = w.uebersicht({'erstellt': '2026-11-10T10:00:00Z'}, pakete, 'de')
        self.assertIn('id="anfang"', h)
        self.assertEqual(h.count('href="paket/basis/"'), 2)  # einmal oben, einmal (versteckt) unter „Weitere Pakete“
        self.assertIn('data-anfang="1"', h)
        self.assertIn('<option value="sprachen">Sprachen (1)</option>', h)
        self.assertNotIn('value="code"', h)
        self.assertIn('data-ansicht="liste"', h)


class KopfUndFuss(unittest.TestCase):
    """Gemeinsamer Rahmen aller Ablago-Seiten (motom001/dms-website#30)."""

    def test_jede_seite_hat_kopf_und_fuss_ohne_offene_platzhalter(self):
        for sprache, impressum in (('de', 'ablago.app/impressum.html'), ('en', 'ablago.app/en/legal-notice.html')):
            h = w.seite('Titel', '', 2, sprache=sprache)
            self.assertNotIn('{{', h)
            self.assertIn(f'<header class="ar-kopf ar-mit-unter ar-fest" lang="{sprache}">', h)
            self.assertIn(impressum, h)
            self.assertIn('href="../../zusammenhaenge/"', h)

    def test_sprachschalter_fuehrt_zur_uebersicht_der_anderen_sprache(self):
        self.assertIn('href="../../en/index.html" hreflang="en"', w.seite('Titel', '', 2))
        self.assertIn('href="../index.html" hreflang="de"', w.seite('Title', '', 1, sprache='en'))


class WasMitkommt(unittest.TestCase):
    """„Was mitkommt“ (#115, #164) mit den echten Paketen Vermietung, Haushalt, Basis und Trennblatt."""

    @classmethod
    def setUpClass(cls):
        import yaml
        cls.pakete = []
        for pid in ('basis', 'haushalt', 'haus', 'vermietung', 'vertraege', 'rechnung_bestellung', 'trennblatt', 'benachrichtigungen'):
            m = yaml.safe_load((w.WURZEL / 'pakete' / pid / 'manifest.yaml').read_text(encoding='utf-8'))
            v = {'version': m['version'], 'dms': m['dms'], 'abhaengigkeiten': m.get('abhaengigkeiten') or {}, 'code': bool(m.get('code')),
                 'inhalt': {'mappentypen': [], 'sichten': [], 'beispiele': 0}, 'archiv': 'archive/x.zip', 'sha256': '0' * 64, 'groesse': 1,
                 'veroeffentlicht': '2026-11-10T00:00:00Z', 'quelle': '', 'readme': '', 'changelog': ''}
            cls.pakete.append({'id': pid, 'name': m['name'], 'beschreibung': m['beschreibung'], 'lizenz': 'MIT',
                               'autor': {'name': 'Lena', 'github': 'lena'}, 'aktuell': m['version'], 'versionen': [v]})
        cls.nach_id = {p['id']: p for p in cls.pakete}

    def seite(self, pid):
        return w.detail(self.nach_id[pid], self.pakete)

    def test_paket_mit_mappentypen_fuehrt_ins_universum(self):
        self.assertIn('href="../../universum/#verbindungen/haushalt">Im Ablago-Universum zeigen</a>', self.seite('haushalt'))
        self.assertNotIn('#verbindungen/', self.seite('trennblatt'))

    def test_feldzeile_im_neuen_stil(self):
        index = w.alle_typen(self.pakete)
        z = w.feldzeile({'key': 'v', 'label': 'Hausverwaltung', 'typ': 'referenz', 'ziel': 'basis:organisation', 'verweisart': 'bezug', 'pflicht': True},
                        'vermietung', index)
        self.assertIn('<strong>Hausverwaltung</strong><span class="art">Verweis</span><span class="pflicht">Pflicht</span>', z)
        self.assertIn('<a href="../basis/#typ-organisation">Organisation</a> <span class="leise">(Basis)</span> · Bezug', z)
        self.assertNotIn('(Verweis', z)  # keine Klammern um die Art wie früher

    def test_zusammenhaenge_paketuebergreifend(self):
        h = self.seite('basis')
        organisation = h[h.index('id="typ-organisation"'):]
        organisation = organisation[:organisation.index('</details>')]
        self.assertIn('Wird verwendet von:', organisation)
        self.assertIn('href="../haus/#typ-immobilie"', organisation)
        h = self.seite('haus')
        self.assertIn('Verweist auf:', h)
        self.assertIn('href="#typ-immobilie"', h)  # eigener Typ als Sprungmarke

    def test_mappentyp_erst_mit_beschreibung(self):
        h = self.seite('vermietung')
        self.assertRegex(h, r'<details class="typ" id="typ-wohnung"><summary><strong>Wohnung</strong> <span class="leise klein">\d+ Felder</span>'
                            r'<span class="typtext leise">Eine vermietbare Einheit')

    def test_automatisierung_in_klartext(self):
        index = w.alle_typen(self.pakete)
        a = {'name': 'X', 'wenn': {'art': 'datum', 'typ': 'vertraege:vertrag', 'feld': 'mieterhoehung_ab', 'vorlauf': 60, 'einheit': 'tage', 'uhrzeit': '07:00'},
             'dann': [{'art': 'aufgabe', 'als': 'aufgabe', 'empfaenger': [{'art': 'ersteller'}], 'text': 't'}]}
        wenn, dann, ablauf = w.auto_zeilen(a, 'vermietung', index)
        self.assertEqual(wenn, "60 Tage vor „Nächste Mieterhöhung ab“ (Vertrag), geprüft um 07:00")
        self.assertEqual(dann, "Aufgabe an die Person, die die Mappe angelegt hat")
        self.assertEqual(ablauf, 'einmal je Termin')
        a['wenn']['wiederholung'] = 12
        self.assertTrue(w.auto_zeilen(a, 'vermietung', index)[2].startswith('wiederkehrend (jährlich)'))
        z = {'name': 'Z', 'wenn': {'art': 'zeitplan', 'uhrzeit': '00:00', 'tage': [1, 2, 3, 4, 5, 6, 7]}, 'dann': [{'art': 'anmeldeschutz', 'was': 'sammel'}]}
        self.assertEqual(w.auto_zeilen(z, 'benachrichtigungen', index), ('täglich um 00:00', 'Sammelmeldung Anmeldeschutz senden', 'wiederkehrend nach Zeitplan'))

    def test_nur_automatisierungen_ohne_leere_spalten(self):
        h = self.seite('benachrichtigungen')
        self.assertNotIn('<h3>Mappentypen</h3>', h)
        self.assertIn('<h3>Automatisierungen</h3>', h)

    def test_einstellungen_bei_code(self):
        h = self.seite('trennblatt')
        self.assertIn('<h3>Einstellungen</h3>', h)
        self.assertIn('<strong>Barcode auf dem Trennblatt</strong><span class="art">Text</span>', h)
        self.assertIn('legt nichts in der Ablage an · ', h)
        self.assertIn('In Ablago unter Werkbank → Pakete → Trennblatt → Einstellungen.', h)
        g = w.einstellungen_block({'einstellungen': [{'abschnitt': 'Dienst', 'felder': [{'schluessel': 'k', 'name': 'Schlüssel', 'typ': 'geheim'},
                                                                                     {'schluessel': 'p', 'name': 'Prompt', 'typ': 'mehrzeilig'}]}]}, 'KI')
        self.assertIn('<span class="art">Geheim</span>', g)
        self.assertIn('<span class="art">Langtext</span>', g)
        self.assertIn('Adresse und Zugangsdaten trägst du selbst ein.', g)

    def test_ansicht_ohne_bedingungen_klappt_nicht_auf(self):
        h = w.sicht_baum([{'schluessel': 'a', 'name': 'Alle', 'typen': []}, {'schluessel': 'b', 'name': 'Offen', 'typen': [],
                          'bedingungen': [{'feld': 'x', 'operator': 'leer'}]}], {}, {})
        self.assertIn('<div class="sicht ohne"><strong>Alle</strong>', h)
        self.assertIn('<details class="sicht"><summary><strong>Offen</strong>', h)

    def test_vorgaben(self):
        index = w.alle_typen(self.pakete)
        h = w.vorgaben_block([{'kennung': 'strom', 'typ': 'vertrag', 'werte': {'name': 'Strom'}},
                              {'an': {'paket': 'x', 'kennung': 'y'}, 'dokumente': [{'datei': 'vorlagen/a.md'}]}], 'vertraege', index)
        self.assertIn('href="#typ-vertrag">Vertrag</a>: Strom', h)
        self.assertIn('1 Text-Vorlage zum Ausfüllen', h)

    def test_kurzanleitung(self):
        self.assertEqual(w.kurzanleitung({'kurzanleitung': {'de': ['a', 'b', 'c']}}), ['a', 'b', 'c'])
        self.assertEqual(w.kurzanleitung({}), [])
        import pruefen
        self.assertTrue(pruefen.kurzanleitung_hinweise({'code': {'netz': []}}))
        self.assertEqual(pruefen.kurzanleitung_hinweise({'code': {'netz': []}, 'ergaenzt': {'paket': 'x'}}), [])
        self.assertEqual(pruefen.kurzanleitung_hinweise({'sprache': {'kennung': 'fr'}}), [])
        self.assertTrue(pruefen.kurzanleitung_hinweise({'kurzanleitung': {'de': ['a', 'b', 'c'], 'en': ['a', 'b']}}))
        self.assertEqual(pruefen.kurzanleitung_hinweise({'kurzanleitung': {'de': ['a', 'b', 'c']}}), [])


class WasDasPaketTut(unittest.TestCase):
    """#80: Bild „rein → Paket → raus“ aus den Schnittstellen im Manifest."""

    PAKETE = [{'id': 'bildformate', 'name': 'Bildformate'}, {'id': 'texterkennung', 'name': 'Texterkennung'}]

    def test_formate(self):
        self.assertEqual(w.formate(['image/tiff', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                                    'application/vnd.ms-word.document.macroenabled.12', 'application/octet-stream', 'message/rfc822']),
                         ['TIFF', 'Word', 'E-Mail (.eml)'])

    def test_umwandeln_mit_hinweis(self):
        m = {'code': {'umwandeln': ['image/tiff', 'image/webp'], 'rechte': {'schnittstellen': ['dms:umwandeln']}}}
        h = w.fluss_html(self.PAKETE[0], m, self.PAKETE)
        self.assertIn('<li>TIFF</li><li>WebP</li>', h)
        self.assertIn('Vorschaubild', h)
        self.assertIn('href="../texterkennung/"', h)  # was es nicht tut, mit dem Paket, das es tut

    def test_ohne_passende_schnittstelle_nichts(self):
        self.assertEqual(w.fluss_html(self.PAKETE[0], {'code': {'rechte': {'schnittstellen': ['dms:antworten']}}}, self.PAKETE), '')
        self.assertEqual(w.fluss_html(self.PAKETE[0], {}, self.PAKETE), '')


class AktionenUndUmbau(unittest.TestCase):
    def test_aktion_mit_rechten(self):
        h = w.aktionen_block([{'name': 'Als bezahlt markieren', 'mappentypen': ['rechnung'], 'rechte': ['aendern']}], {'rechnung': 'Rechnung'})
        self.assertIn('Als bezahlt markieren', h)
        self.assertIn('an: Rechnung', h)
        self.assertIn('ändert Felder', h)

    def test_umbau_alter_typ_ohne_index(self):
        index = {'fahrzeuge:fahrzeug': {'name': 'Fahrzeug', 'paket': 'fahrzeuge', 'paketname': 'Fahrzeuge'}}
        h = w.umbau_block([{'von': 'fahrzeuge:werkstattrechnung', 'nach': 'rechnung'}], index, {'rechnung': 'Rechnung'})
        self.assertIn('Werkstattrechnung (aus Fahrzeuge)', h)


class RundgaengeUndTipps(unittest.TestCase):
    """Registry #132: Paketseite zeigt Rundgänge und Tipps, die Kachel „mit Rundgang“."""

    def test_block(self):
        h = w.entdecken_block([{'titel': 'Ausweis ablegen', 'beschreibung': 'Wo was hingehört.', 'schritte': [{}, {}, {}]}],
                              [{'text': 'Trag „Garantie bis“ ein.'}, {'text': '<b>x</b>'}])
        self.assertIn('<h3>Rundgang</h3>', h)
        self.assertIn('<strong>Ausweis ablegen</strong> – Wo was hingehört.', h)
        self.assertIn('3 Schritte', h)
        self.assertIn('<h3>Tipps</h3>', h)
        self.assertIn('&lt;b&gt;', h)
        self.assertEqual(w.entdecken_block([], []), '')

    def test_kachel_mit_rundgang(self):
        self.assertIn('mit Rundgang', w.kennzeichen({'id': 'aemter'}, 'de'))  # Rundgang „Ausweis ablegen“ ab Ämter & Papiere 1.0.0 (#225)
        self.assertIn('with a tour', w.kennzeichen({'id': 'aemter'}, 'en'))
        self.assertNotIn('mit Rundgang', w.kennzeichen({'id': 'basis'}, 'de'))


class Zusammenhaenge(unittest.TestCase):
    """Diagramm als Inline-SVG (#115 Punkt 4): beim Bauen erzeugt, nichts von Dritten, Farben aus der Seite."""

    def index(self):
        t = lambda pid, s, name, felder=(): {'schluessel': s, 'name': name, 'paket': pid, 'paketname': pid.title(), 'felder': list(felder)}
        return {
            'basis:organisation': t('basis', 'organisation', 'Organisation'),
            'basis:ablageort': t('basis', 'ablageort', 'Ablageort'),
            'x:vertrag': t('x', 'vertrag', 'Vertrag', [{'key': 'o', 'typ': 'referenz', 'ziel': 'basis:organisation', 'verweisart': 'bezug'},
                                                      {'key': 'a', 'typ': 'referenz', 'ziel': 'basis:ablageort'}]),
            'x:zahlung': t('x', 'zahlung', 'Zahlung', [{'key': 'v', 'typ': 'referenz', 'ziel': 'vertrag', 'verweisart': 'zugehoerigkeit'},
                                                      {'key': 's', 'typ': 'referenz', 'ziel': 'zahlung'}]),
        }

    def test_kanten_und_reihen(self):
        import zusammenhang as z
        i = self.index()
        k = z.kanten_aller(i)
        self.assertEqual(k, {('x:vertrag', 'basis:organisation'): False, ('x:zahlung', 'x:vertrag'): True})  # ohne Ablageort, ohne sich selbst
        knoten, kanten = z.netz(i, ['x:vertrag', 'x:zahlung'])
        self.assertEqual(knoten, ['x:vertrag', 'x:zahlung', 'basis:organisation'])
        self.assertEqual(z.anordnung(knoten, kanten), {'basis:organisation': 0, 'x:vertrag': 1, 'x:zahlung': 2})

    def test_svg(self):
        import zusammenhang as z
        i = self.index()
        knoten, kanten = z.netz(i, ['x:vertrag', 'x:zahlung'])
        svg = z.zeichne(knoten, kanten, i, 'Titel', fokus='x', kennung='t')
        self.assertIn('<title id="t-titel">Titel</title>', svg)
        self.assertIn('class="kante gehoert"', svg)
        self.assertIn('class="kante bezug"', svg)
        self.assertIn('<g class="knoten fremd">', svg)
        self.assertNotIn('href', svg)          # nichts nachladen, keine Links im Bild
        self.assertNotIn('fill="#', svg)       # Farben nur über die Seite (hell/dunkel)
        self.assertNotIn('<script', svg)
        # Kreise brechen ab statt endlos zu laufen
        self.assertEqual(set(z.anordnung(['a', 'b'], {('a', 'b'): True, ('b', 'a'): False})), {'a', 'b'})

    def test_gesamtseite_mit_echten_paketen(self):
        WasMitkommt.setUpClass()
        h = w.zusammenhangseite(WasMitkommt.pakete)
        self.assertIn('<h1>Wie alles zusammenhängt</h1>', h)
        self.assertIn('<svg class="zusammenhang"', h)
        self.assertIn('Nicht gezeichnet, damit das Bild lesbar bleibt: ', h)  # Ablageort, Organisation, Person als Zahl
        self.assertIn('href="../paket/vermietung/#typ-wohnung"', h)  # Textfassung
        self.assertIn('Zusammenhänge als Bild', w.detail(WasMitkommt.nach_id['vermietung'], WasMitkommt.pakete))


class KeinPfeilDurchFremdeKaestchen(unittest.TestCase):
    """Qualität (PR #181): Lange Pfeile laufen durch Platzhalter, nie durch Kästchen, die weder Anfang noch Ziel sind."""

    def test_echte_pakete_und_gesamtseite(self):
        import html as h
        from zusammenhang_pruefen import schnitte
        WasMitkommt.setUpClass()
        pakete = WasMitkommt.pakete
        index = w.alle_typen(pakete)
        for p in pakete:
            seite = h.unescape(w.bild_html(p, [t for t in index.values() if t['paket'] == p['id']], index))
            self.assertEqual(schnitte(seite), [], p['id'])
        gesamt = w.zusammenhangseite(pakete)
        self.assertEqual(schnitte(h.unescape(gesamt)), [])
        self.assertIn('tabindex="0" role="region" aria-label="Wie alles zusammenhängt"', gesamt)
        self.assertIn('Nicht gezeichnet', gesamt)

    def test_pruefung_findet_einen_schnitt(self):
        from zusammenhang_pruefen import schnitte
        svg = ('<rect x="0" y="40" width="100" height="44" rx="8"/><text x="50" y="57" class="name">Mitte</text>'
               '<path class="kante bezug" d="M50 200L50 0"><title>Unten → Oben (Bezug)</title></path>')
        self.assertEqual(schnitte(svg), [('Unten → Oben (Bezug)', 'Mitte')])


class Kreise(unittest.TestCase):
    """Pfeile eines Kreises (z. B. Basis 1.7: Person → Niederlassung → Organisation → Person) laufen durch Platzhalter."""

    def test_kreis_ohne_schnitt(self):
        import zusammenhang as z
        from zusammenhang_pruefen import schnitte
        i = {k: {'name': k.title(), 'paketname': 'Basis', 'paket': 'basis', 'felder': []} for k in ('person', 'niederlassung', 'organisation', 'immobilie')}
        kanten = {('niederlassung', 'organisation'): True, ('organisation', 'person'): False, ('person', 'niederlassung'): False,
                  ('person', 'organisation'): False, ('immobilie', 'person'): False, ('immobilie', 'organisation'): False}
        svg = z.zeichne(list(i), kanten, i, 'Kreis')
        self.assertEqual(schnitte(svg), [])
        self.assertEqual(svg.count('class="kante'), 6)


class Paketbilder(unittest.TestCase):
    """Bilder aus den Beispielen (Handbuch-CI von Ablago, pakete-aufnehmen.mjs) auf der Seite des Pakets."""

    def test_laden_aus_datei_und_ohne_quelle(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            datei = Path(d) / 'index.json'
            datei.write_text(json.dumps({'pakete': {'haus': {'version': '1.9.1', 'mappentyp': 'Immobilie',
                                                                 'bilder': ['haus.png', 'haus-liste.png']},
                                                        'kaputt': {'bilder': 'x'}}}), encoding='utf-8')
            b = w.lade_paketbilder(str(datei))
            self.assertEqual(list(b), ['haus'])
            self.assertEqual(w.lade_paketbilder(''), {})
            self.assertEqual(w.lade_paketbilder(str(Path(d) / 'fehlt.json')), {})

    def test_abschnitt(self):
        bilder = {'haus': {'version': '1.9.1', 'mappentyp': 'Immobilie', 'bilder': ['haus.png', 'haus-liste.png', '../x.png']}}
        h = w.bilder_html({'id': 'haus', 'name': 'Haus'}, bilder)
        self.assertIn('So sieht es aus', h)
        self.assertIn(w.PAKETBILDER + 'haus.png', h)
        self.assertIn(w.PAKETBILDER + 'haus-liste.png', h)
        self.assertNotIn('../x.png', h)
        self.assertIn('„Immobilie“', h)
        self.assertEqual(w.bilder_html({'id': 'fahrzeuge', 'name': 'Fahrzeuge'}, bilder), '')


class WerMachtDas(unittest.TestCase):
    """#381: Seiten je Tätigkeit unter der Adresse, auf die Ablago verlinkt, und der Eintrag „Ablago“."""

    @classmethod
    def setUpClass(cls):
        import yaml
        cls.pakete = []
        for f in sorted((w.WURZEL / 'pakete').glob('*/manifest.yaml')):
            m = yaml.safe_load(f.read_text(encoding='utf-8'))
            v = {'version': m['version'], 'dms': m['dms'], 'abhaengigkeiten': m.get('abhaengigkeiten') or {}, 'code': bool(m.get('code')),
                 'inhalt': {'mappentypen': [], 'sichten': [], 'beispiele': 0}}
            cls.pakete.append({'id': m['id'], 'name': m['name'], 'beschreibung': m['beschreibung'], 'autor': {'name': 'Lena', 'github': 'lena'}, 'versionen': [v]})
        cls.seiten = w.taetigkeitsseiten(cls.pakete)

    def test_jede_leistung_hat_eine_seite_je_sprache(self):
        for k in w.taetigkeiten.KATALOG:
            self.assertIn(f'leistungen/{k}/index.html', self.seiten)
            self.assertIn(f'en/leistungen/{k}/index.html', self.seiten)
        self.assertEqual(w.taetigkeiten.pfad('dokument.lesen.text@1'), 'leistungen/dokument.lesen.text%401/')

    def test_interne_links_treffen(self):
        import posixpath
        from urllib.parse import unquote
        da = set(self.seiten) | {'index.html', 'en/index.html', 'zusammenhaenge/index.html', 'sammeldatei.html', 'universum/index.html', 'en/universum/index.html'} | {f'paket/{p["id"]}/index.html' for p in self.pakete}
        for pfad, h in self.seiten.items():
            for ziel in re.findall(r'<a [^>]*href="([^"#?:]+)"', h):
                ziel = unquote(posixpath.normpath(posixpath.join(posixpath.dirname(pfad), ziel)) + ('/index.html' if ziel.endswith('/') else ''))
                if not ziel.endswith('.json'):
                    self.assertIn(ziel, da, pfad)

    def test_ablago_und_pakete(self):
        h = self.seiten['leistungen/dokument.lesen.text@1/index.html']
        self.assertIn('Ablago selbst', h)
        self.assertIn('paket/texterkennung/', h)
        self.assertIn('paket/office_email/', h)
        self.assertNotIn('paket/texterkennung.fra/', h)
        self.assertIn('nur Dateien, die schon PDF/A sind', self.seiten['leistungen/dokument.umwandeln.pdfa@1/index.html'])
        self.assertIn('Dafür gibt es noch kein Paket.', w.taetigkeiten.seiteninhalt('text.uebersetzen@1', [], 'de', ''))
        self.assertIn('There is no package', w.taetigkeiten.seiteninhalt('text.uebersetzen@1', [], 'en', ''))

    def test_anbieter_und_kosten(self):
        d = {'anbieter': 'Beispiel <GmbH>', 'ort': 'Deutschland', 'kosten': ['freikontingent', 'abo'], 'kostenText': {'de': '5 € im Monat', 'en': 'x'},
             'preise': 'https://example.org/preise', 'datenschutz': 'https://example.org/datenschutz'}
        h = w.rechte_text({'netz': ['https://api.example.org']}, {}, d)
        for x in ('Beispiel &lt;GmbH&gt;, Sitz: Deutschland', 'laufende Kosten (Abo) – 5 € im Monat', 'href="https://example.org/preise"', 'Datenschutzerklärung'):
            self.assertIn(x, h)
        self.assertNotIn('Anbieter:', w.rechte_text({'netz': []}))
        self.assertNotIn('Serverstandort', h)
        mehr = {**d, 'impressum': 'https://example.org/impressum', 'serverstandort': 'nicht_genannt',
                'daten': {'de': 'Nur die <Kennung>.', 'en': 'x'}, 'auftragsverarbeitung': 'https://example.org/avv'}
        h = w.dienst_text(mehr)
        for x in ('Serverstandort: vom Anbieter nicht genannt', 'Gesendet wird: Nur die &lt;Kennung&gt;.', 'href="https://example.org/impressum"', 'href="https://example.org/avv"'):
            self.assertIn(x, h)
        h = w.dienst_text({**mehr, 'serverstandort': 'Irland', 'auftragsverarbeitung': 'nicht_noetig'})
        self.assertIn('Serverstandort: Irland', h)
        self.assertNotIn('Auftragsverarbeitung', h)

    def test_laender(self):
        self.assertEqual(w.laender_text({'laender': ['DE', 'FR']}), 'Deutschland, FR')
        self.assertEqual(w.laender_text({}), '')

    def test_fremder_herausgeber(self):
        self.assertIn('nicht das Ablago-Projekt', w.herausgeber_text('org.example'))
        self.assertNotIn('nicht', w.herausgeber_text('app.ablago'))
        p = {**self.pakete[0], 'herausgeber': 'org.example'}
        self.assertIn('von org.example', w.kachel(p))
        self.assertIn('by org.example', w.kachel(p, 'en'))
        self.assertNotIn('app.ablago', w.kachel(self.pakete[0]))

    def test_dienst_im_netz(self):
        p = {'id': 'x', 'name': 'X', 'beschreibung': 'Y'}
        m = {'code': {'rechte': {'schnittstellen': ['dms:antworten']}}}
        k = 'inhalt.beantworten.frage@1'
        self.assertIn('braucht einen Dienst im Netz', w.taetigkeiten.seiteninhalt(k, [(p, m, 'dienst', '')], 'de', ''))
        self.assertNotIn('Dienst im Netz', w.taetigkeiten.seiteninhalt(k, [(p, m, 'lokal', '')], 'de', ''))

    def test_eintrag_ablago_in_der_uebersicht(self):
        for sprache, wort in (('de', 'schwärzen'), ('en', 'redact')):
            h = w.uebersicht({'erstellt': ''}, self.pakete, sprache)
            kachel = re.search(r'<a class="kachel"[^>]*data-art="mitgeliefert"[^>]*>', h).group(0)
            self.assertIn(wort, kachel)
            self.assertIn('<option value="mitgeliefert">', h)

    def test_paketseite_nennt_taetigkeiten(self):
        self.assertIn('leistungen/dokument.lesen.text%401/">Text lesen</a>', w.macht_html(w.manifest('texterkennung')))
        self.assertEqual(w.macht_html({}), '')

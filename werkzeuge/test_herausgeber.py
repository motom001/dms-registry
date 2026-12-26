"""Wer unter welchem Herausgeber einreichen darf (Registry #421): python3 -m unittest werkzeuge/test_herausgeber.py"""
import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import herausgeber  # noqa: E402
import katalog  # noqa: E402


def m(wer: str | None, konto: str) -> dict:
    return {'autor': {'name': 'Test', 'github': konto}, **({'herausgeber': wer} if wer else {})}


class Herausgeber(unittest.TestCase):
    LISTE = {'org.example': ['beispiel-konto']}

    def test_erlaubt(self):
        for wer, konto in (('app.ablago', 'motom001'), ('app.ablago.labor', 'motom001'), ('org.example', 'Beispiel-Konto'),
                           ('io.github.beispiel-konto', 'Beispiel-Konto')):
            self.assertIsNone(herausgeber.fehler(m(wer, konto), self.LISTE), wer)

    def test_abgelehnt(self):
        for wer, konto, grund in ((None, 'beispiel-konto', 'fehlt'), ('app.ablago', 'beispiel-konto', 'vorbehalten'),
                                  ('app.ablago.labor', 'beispiel-konto', 'vorbehalten'), ('app.ablago-pakete', 'beispiel-konto', 'sieht aus wie'),
                                  ('org.example', 'anderes-konto', 'nicht freigegeben'), ('com.example', 'beispiel-konto', 'nicht freigegeben'),
                                  ('io.github.anderes-konto', 'beispiel-konto', 'passt nicht zum Autor')):
            self.assertIn(grund, herausgeber.fehler(m(wer, konto), self.LISTE) or '', wer)

    def test_liste(self):
        self.assertIsInstance(herausgeber.freigegeben(), dict)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'h.yaml'
            p.write_text('org.example: [Beispiel-Konto]\n', encoding='utf-8')
            self.assertEqual(herausgeber.freigegeben(p), self.LISTE)
            p.write_text('org.example: konto\n', encoding='utf-8')
            self.assertRaises(ValueError, herausgeber.freigegeben, p)

    def test_katalog_nimmt_ihn_aus_dem_manifest(self):
        pakete = {'a': {'id': 'a'}, 'b': {'id': 'b'}, 'c': {'id': 'c', 'herausgeber': 'org.example'}}
        katalog.herausgeber_und_umzug(pakete, {'a': {'herausgeber': 'org.example'}, 'b': {}})
        self.assertEqual([pakete[k]['herausgeber'] for k in 'abc'], ['org.example', 'app.ablago', 'org.example'])


if __name__ == '__main__':
    unittest.main()

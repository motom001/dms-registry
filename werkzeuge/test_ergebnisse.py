"""Tests für werkzeuge/ergebnisse.py: nur Bau-Ergebnisse kommen in den Job, der signiert."""
import io, sys, tarfile, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ergebnisse  # noqa: E402


class Ergebnisse(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wurzel = Path(tmp.name)
        self.bau, self.ziel = self.wurzel / 'bau' / 'pakete', self.wurzel / 'ziel' / 'pakete'
        for p in (self.bau, self.ziel):
            (p / 'mit_code' / 'code').mkdir(parents=True)
            (p / 'mit_code' / 'code' / 'bauen.sh').write_text('true\n')
            (p / 'ohne_code').mkdir()
        self.tar = self.wurzel / 'bau.tar'
        # Das Modul selbst prüft wasm.pruefe (eigene Regeln); hier zählt nur, dass es gefragt wird.
        self.wasm = mock.patch.object(ergebnisse.wasm, 'pruefe', return_value=[]).start()
        self.addCleanup(mock.patch.stopall)

    def schreibe(self, *eintraege):
        with tarfile.open(self.tar, 'w') as t:
            for name, art in eintraege:
                m = tarfile.TarInfo(name)
                m.type, m.linkname, m.size = art, '/etc/passwd' if art != tarfile.REGTYPE else '', 1 if art == tarfile.REGTYPE else 0
                t.addfile(m, io.BytesIO(b'x') if m.size else None)

    def abgelehnt(self, *eintraege):
        self.schreibe(('mit_code/code/modul.wasm', tarfile.REGTYPE), *eintraege)
        with self.assertRaises(ValueError):
            ergebnisse.uebernehmen(self.tar, self.ziel)
        self.assertFalse((self.ziel / 'mit_code/code/modul.wasm').exists(), 'nichts geschrieben')

    def test_hin_und_zurueck(self):
        code = self.bau / 'mit_code' / 'code'
        (code / 'daten' / 'tief').mkdir(parents=True)
        (code / 'modul.wasm').write_bytes(b'modul')
        (code / 'daten' / 'tief' / 'a.dat').write_bytes(b'daten')
        (code / 'quelle.c').write_text('gehört nicht dazu')
        namen = ergebnisse.packen(self.tar, self.bau)
        self.assertEqual(namen, ['mit_code/code/modul.wasm', 'mit_code/code/daten/tief/a.dat'])
        self.assertEqual(ergebnisse.uebernehmen(self.tar, self.ziel), namen)
        self.assertEqual((self.ziel / namen[0]).read_bytes(), b'modul')
        self.assertEqual((self.ziel / namen[1]).read_bytes(), b'daten')

    def test_nichts_gebaut(self):
        self.assertEqual(ergebnisse.packen(self.tar, self.bau), [])
        self.assertEqual(ergebnisse.uebernehmen(self.tar, self.ziel), [])

    def test_fremde_pfade(self):
        for name in ('../werkzeuge/signieren.py', '/tmp/x', 'mit_code/manifest.yaml', 'mit_code/code/bauen.sh',
                     'mit_code/code/daten/../../manifest.yaml', '../pakete/code/modul.wasm', 'ohne_code/code/modul.wasm',
                     'neu/code/modul.wasm', '../code/modul.wasm', 'mit_code/code/modul.wasm'):
            with self.subTest(name):
                self.abgelehnt((name, tarfile.REGTYPE))

    def test_nur_gewoehnliche_dateien(self):
        for art in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.DIRTYPE, tarfile.FIFOTYPE):
            with self.subTest(art):
                self.abgelehnt(('mit_code/code/daten/x', art))

    def test_modul_wird_geprueft(self):
        self.wasm.return_value = ['kein WebAssembly']
        self.abgelehnt()


if __name__ == '__main__':
    unittest.main()

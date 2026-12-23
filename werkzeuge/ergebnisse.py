#!/usr/bin/env python3
"""
Reicht Bau-Ergebnisse vom Job, der Pakete mit Code baut, an den Job weiter, der den Katalog signiert und veröffentlicht.

    python3 werkzeuge/ergebnisse.py packen <datei.tar>        # im Bau: code/modul.wasm und code/daten/ aller Pakete
    python3 werkzeuge/ergebnisse.py uebernehmen <datei.tar>   # beim Veröffentlichen: prüfen und in die Paketordner legen

Der Bau führt fremden Quellcode aus (code/bauen.sh, Bibliotheken). Deshalb hat er weder den Signierschlüssel noch
Schreibrechte, und sein Ergebnis gilt als fremde Eingabe: Übernommen werden nur gewöhnliche Dateien an den Stellen, die
beim Bau entstehen, und nur für Pakete, die im Repository Code haben. Sonst bricht das Werkzeug ab, ohne etwas zu
schreiben – so kann ein Bau weder Manifeste noch die Werkzeuge austauschen, die danach mit dem Schlüssel laufen.
"""
import re, sys, tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wasm  # noqa: E402

PAKETE = Path(__file__).resolve().parent.parent / 'pakete'
ERLAUBT = re.compile(r'([a-z0-9_.]+)/code/(modul\.wasm|daten/[A-Za-z0-9_.\-/]+)')


def packen(ziel: Path, pakete: Path = PAKETE) -> list[str]:
    namen = []
    with tarfile.open(ziel, 'w') as tar:
        for ordner in sorted(p for p in pakete.iterdir() if (p / 'code' / 'modul.wasm').is_file()):
            for datei in [ordner / 'code' / 'modul.wasm', *sorted((ordner / 'code' / 'daten').rglob('*'))]:
                if datei.is_file():
                    name = datei.relative_to(pakete).as_posix()
                    tar.add(datei, arcname=name, recursive=False)
                    namen.append(name)
    return namen


def pruefe(tar: tarfile.TarFile, pakete: Path = PAKETE) -> list[str]:
    """Alles, was gegen die Übernahme spricht (leer = in Ordnung)."""
    fehler, gesehen = [], set()
    for m in tar.getmembers():
        t = ERLAUBT.fullmatch(m.name)
        if not t or any(teil in ('', '.', '..') for teil in m.name.split('/')):
            fehler.append(f'{m.name!r}: gehört nicht zu den Ergebnissen eines Baus')
        elif not m.isreg():
            fehler.append(f'{m.name!r}: keine gewöhnliche Datei')
        elif m.name in gesehen:
            fehler.append(f'{m.name!r}: doppelt')
        elif not (pakete / t[1] / 'code' / 'bauen.sh').is_file():
            fehler.append(f'{m.name!r}: kein Paket mit Code')
        elif t[2] == 'modul.wasm':
            fehler += [f'{m.name!r}: {f}' for f in wasm.pruefe(tar.extractfile(m).read())]
        gesehen.add(m.name)
    return fehler


def uebernehmen(quelle: Path, pakete: Path = PAKETE) -> list[str]:
    with tarfile.open(quelle, 'r:') as tar:
        fehler = pruefe(tar, pakete)
        if fehler:
            raise ValueError('\n'.join(fehler))
        for m in tar.getmembers():
            ziel = pakete / m.name
            ziel.parent.mkdir(parents=True, exist_ok=True)
            ziel.write_bytes(tar.extractfile(m).read())
        return tar.getnames()


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('packen', 'uebernehmen'):
        sys.exit(__doc__)
    try:
        namen = (packen if sys.argv[1] == 'packen' else uebernehmen)(Path(sys.argv[2]))
    except (ValueError, tarfile.TarError) as e:
        sys.exit(f'✗ {e}')
    print(f'✓ {len(namen)} Dateien aus {len({n.split("/")[0] for n in namen})} Paketen')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Plaketten je Paket (#24, Stufe 1): objektive Merkmale aus der Katalog-CI, ohne Bewertungen und ohne Telemetrie.
Läuft im Workflow „Katalog veröffentlichen“ nach dem Zählen der Downloads und vor dem Signieren.

    python3 werkzeuge/plaketten.py <ausgabe> [--ablago 0.352.0] [--pruefung pruefung.json]

Schreibt je Paket in katalog.json:

    "plaketten": {
      "pflege": "offiziell" | "community" | "verwaist",
      "verwaistSeit": "2026-12-01",          nur bei verwaist (werkzeuge/verwaist.yaml)
      "ablago": "0.352.0",                   neueste veröffentlichte Ablago-Version beim Bau
      "passt": true,                         der dms-Bereich der aktuellen Version schließt sie ein
      "tests": "gruen" | "rot",              Installer-Prüfung (pakete-pruefen) der aktuellen Version mit dieser Ablago-Version
      "geprueft": "2026-12-13T03:17:00Z"     wann geprüft (nur mit tests)
    }

- pflege: offiziell, wenn der Autor zum Ablago-Projekt gehört (PROJEKT), sonst community. Verwaist (REGELN.md,
  „Verwaiste Pakete“) markiert der Maintainer von Hand in werkzeuge/verwaist.yaml – das geht vor.
- ablago/passt: ohne --ablago (z. B. GitHub nicht erreichbar) fehlen beide.
- tests: aus der JSON-Ausgabe von `pakete-pruefen --json` (Ablago-Image dieser Version). Fehlt die Datei, ist sie leer
  oder kaputt, oder steht das Paket nicht darin, fehlen tests und geprueft – lieber keine Plakette als eine falsche.

Ablago sendet für keine dieser Angaben etwas; alles stammt aus diesem Repository und der Prüfung in der CI.

Braucht: pip install pyyaml
"""
import json, re, sys
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

WURZEL = Path(__file__).resolve().parent.parent
# GitHub-Konten des Ablago-Projekts: Deren Pakete gelten als „vom Ablago-Projekt gepflegt“.
PROJEKT = {'motom001'}
VERSION = re.compile(r'^\d+\.\d+\.\d+$')
BEREICH = re.compile(r'^(>=|>|=|\^|~)?(\d+\.\d+\.\d+)( <(\d+\.\d+\.\d+))?$')


def teile(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split('.'))


def passt(version: str, bereich: str) -> bool:
    """Wie dmsPasst in Ablago (shared/src/pakete/versionen.ts): >=, >, =, ^, ~ und optional eine Obergrenze „ <X.Y.Z“."""
    m = BEREICH.match(bereich.strip())
    if not m:
        return False
    op, basis, ober = m.group(1) or '=', m.group(2), m.group(4)
    v, b = teile(version), teile(basis)
    if op == '>=':
        ok = v >= b
    elif op == '>':
        ok = v > b
    elif op == '^':
        ok = v >= b and (v < (b[0] + 1, 0, 0) if b[0] > 0 else v < (0, b[1] + 1, 0))
    elif op == '~':
        ok = v >= b and v < (b[0], b[1] + 1, 0)
    else:
        ok = v == b
    return ok and (not ober or v < teile(ober))


def verwaist(pfad: Path | None = None) -> dict[str, str]:
    """werkzeuge/verwaist.yaml: Paket-Id → seit wann verwaist (JJJJ-MM-TT)."""
    pfad = pfad or WURZEL / 'werkzeuge' / 'verwaist.yaml'
    if not pfad.exists():
        return {}
    daten = yaml.safe_load(pfad.read_text(encoding='utf-8')) or {}
    if not isinstance(daten, dict):
        raise ValueError(f'{pfad.name}: erwartet „<paket-id>: <JJJJ-MM-TT>“ je Zeile')
    aus: dict[str, str] = {}
    for pid, seit in daten.items():
        seit = seit.isoformat() if isinstance(seit, date) else str(seit)
        if not re.match(r'^\d{4}-\d{2}-\d{2}$', seit):
            raise ValueError(f'{pfad.name}: {pid}: Datum als JJJJ-MM-TT angeben')
        aus[str(pid)] = seit
    return aus


def lies_pruefung(pfad: Path | None) -> tuple[dict[tuple[str, str], bool], str | None]:
    """Ergebnis von `pakete-pruefen --json`: (id, version) → ok, dazu die geprüfte Ablago-Version. Kaputt = leer."""
    if not pfad or not pfad.exists():
        return {}, None
    try:
        daten = json.loads(pfad.read_text(encoding='utf-8') or 'null')
    except json.JSONDecodeError:
        return {}, None
    if not isinstance(daten, dict) or not isinstance(daten.get('pakete'), list):
        return {}, None
    ergebnis = {(str(x.get('id')), str(x.get('version'))): x.get('ok') is True
                for x in daten['pakete'] if isinstance(x, dict) and x.get('id') and x.get('version')}
    ablago = daten.get('ablago') if isinstance(daten.get('ablago'), str) and VERSION.match(daten['ablago']) else None
    return ergebnis, ablago


def plaketten(p: dict, ablago: str | None, pruefung: dict, geprueft: str | None, waisen: dict[str, str]) -> dict:
    v = p['versionen'][0]
    aus: dict = {}
    if p['id'] in waisen:
        aus['pflege'], aus['verwaistSeit'] = 'verwaist', waisen[p['id']]
    else:
        aus['pflege'] = 'offiziell' if (p.get('autor') or {}).get('github') in PROJEKT else 'community'
    if ablago:
        aus['ablago'] = ablago
        aus['passt'] = passt(ablago, v['dms'])
        ok = pruefung.get((p['id'], v['version']))
        if ok is not None and geprueft:
            aus['tests'] = 'gruen' if ok else 'rot'
            aus['geprueft'] = geprueft
    return aus


def schreibe(ausgabe: Path, ablago: str | None, pruefung_pfad: Path | None, jetzt: str | None = None) -> list[str]:
    katalog_pfad = ausgabe / 'katalog.json'
    katalog = json.loads(katalog_pfad.read_text(encoding='utf-8'))
    if ablago and not VERSION.match(ablago):
        print(f'Hinweis: „{ablago}“ ist keine Ablago-Version – ohne „passt zu Ablago“ und Tests')
        ablago = None
    pruefung, geprueft_mit = lies_pruefung(pruefung_pfad)
    if geprueft_mit and ablago and geprueft_mit != ablago:
        # Geprüft mit einer anderen Version als der neuesten: Das Ergebnis sagt über die neueste nichts.
        print(f'Hinweis: Prüfung mit Ablago {geprueft_mit}, neueste ist {ablago} – Tests nicht übernommen')
        pruefung = {}
    if ablago and pruefung_pfad and not pruefung:
        print('Hinweis: kein Ergebnis der Installer-Prüfung – Pakete ohne Plakette „Tests“')
    jetzt = jetzt or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')
    try:
        waisen = verwaist()
    except ValueError as x:
        return [str(x)]
    fehler = [f'werkzeuge/verwaist.yaml: {pid} steht nicht im Katalog' for pid in sorted(set(waisen) - {p['id'] for p in katalog['pakete']})]
    if fehler:
        return fehler
    for p in katalog['pakete']:
        p['plaketten'] = plaketten(p, ablago, pruefung, jetzt if pruefung else None, waisen)
    katalog_pfad.write_text(json.dumps(katalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    gruen = sum(1 for p in katalog['pakete'] if p['plaketten'].get('tests') == 'gruen')
    rot = [p['id'] for p in katalog['pakete'] if p['plaketten'].get('tests') == 'rot']
    print(f'Plaketten: {len(katalog["pakete"])} Pakete, Ablago {ablago or "–"}, Tests grün {gruen}, rot {len(rot)}'
          + (f' ({", ".join(rot)})' if rot else ''))
    return []


def main():
    args = sys.argv[1:]
    ablago = pruefung = None
    rest = []
    while args:
        a = args.pop(0)
        if a == '--ablago' and args:
            ablago = args.pop(0).strip().removeprefix('v') or None
        elif a == '--pruefung' and args:
            pruefung = Path(args.pop(0))
        else:
            rest.append(a)
    if len(rest) != 1:
        print(__doc__)
        sys.exit(2)
    fehler = schreibe(Path(rest[0]).resolve(), ablago, pruefung)
    for f in fehler:
        print(f'✗ {f}')
    sys.exit(1 if fehler else 0)


if __name__ == '__main__':
    main()

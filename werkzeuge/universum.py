"""Ablago-Universum: Daten und Dateien der Seite, auf der man alle Mappentypen ansieht und seine Pakete zusammenstellt.

Alles kommt beim Bau des Katalogs aus den Paketordnern: Pakete, Mappentypen mit Feldern und Registern, Ansichten. Die
Beispielwerte denkt sich das Skript im Browser aus (universum/beispiele.js). Nichts wird installiert, nichts gesendet.

    daten(pakete)   Text von universum-daten.js
    skript()        universum.js: Leiste und Spalten aus @basis-app/ui, dann die Teile aus werkzeuge/universum/
    stil()          universum.css, gilt nur in der Fläche des Universums (Shadow DOM)

universum/symbolformen.json: Zeichnungen der Symbole aus ansichtsymbole.txt (Lucide, ISC, siehe symbole/LICENSE), Kopie
aus web/src/ansichtsymbol-formen.ts von motom001/dms. Kommt ein Symbol dazu, beide zusammen erneuern.
"""
import html
import json
import re
from pathlib import Path

import yaml

from vorlagen import symbol_teile, symbolnamen

WURZEL = Path(__file__).resolve().parent.parent
ORDNER = Path(__file__).resolve().parent / 'universum'
TEILE = ('vorschau.js', 'beispiele.js', 'kugel.js', 'suche.js', 'app.js')
GEBAUT = ORDNER / 'gebaut'
FORMEN = json.loads((ORDNER / 'symbolformen.json').read_text(encoding='utf-8'))
ERSATZ = 'file-signature'
# Angaben eines Felds im Manifest → kurzer Name in den Daten
FELDER = {'pflicht': 'p', 'hilfe': 'h', 'standard': 'std', 'format': 'fmt', 'optionen': 'o', 'mehrfach': 'm', 'genauigkeit': 'g',
          'min': 'min', 'max': 'max', 'vorlage': 'vl', 'berechnet': 'be', 'anzeigen': 'a'}


def sicher(x):
    """Das Skript setzt die Texte als HTML ein: Kein Paket kann darüber etwas in die Seite bringen."""
    if isinstance(x, str):
        return x.replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    if isinstance(x, list):
        return [sicher(y) for y in x]
    if isinstance(x, dict):
        return {k: sicher(y) for k, y in x.items()}
    return x


def _lies(ordner: Path, rel: str | None):
    return (yaml.safe_load((ordner / rel).read_text(encoding='utf-8')) or []) if rel and (ordner / rel).exists() else []


def _form(name: str) -> str:
    teile = symbol_teile(name) if name in symbolnamen() else FORMEN.get(name) or FORMEN[ERSATZ]
    return ''.join(f'<{tag} ' + ' '.join(f'{k}="{html.escape(v)}"' for k, v in attr.items()) + '/>' for tag, attr in teile)


def _erinnerungen(automatisierungen: list) -> dict:
    """(Mappentyp, Feld) → „3 monate“, wenn eine Automatisierung vor diesem Datum erinnert."""
    fund = {}
    for a in automatisierungen:
        w = a.get('wenn') or {}
        if w.get('art') == 'datum' and w.get('vorlauf'):
            fund.setdefault((w.get('typ'), w.get('feld')), f"{w['vorlauf']} {w['einheit']}")
    return fund


def _unterlagen(text: str) -> list[str]:
    """Die ersten Unterlagen aus „erkennbarAn“: „Rechnung, Quittung oder Bon mit …“ → drei Namen."""
    worte = [w.strip().strip('.') for w in re.split(r',| oder | und ', text.split(':')[0].split(' mit ')[0])]
    return [w for w in worte if 3 < len(w) < 34 and w[-1] != '-' and not w.startswith('Ihr ')][:4]


def sammle(pakete: list) -> dict:
    """Pakete mit Mappentypen (und was sie brauchen), ihre Mappentypen und Ansichten, dazu die benutzten Symbole.
    `W`: alle übrigen Pakete (Helfer, Sprachen …) – sie stehen nicht auf der Kugel, aber die Suche findet sie."""
    P, T, S = {}, {}, {}
    alle = {p['id']: p for p in pakete}
    braucht = {}
    for pid, p in alle.items():
        ordner = WURZEL / 'pakete' / pid
        if not (ordner / 'manifest.yaml').exists():
            continue
        m = _lies(ordner, 'manifest.yaml')
        inhalt = m.get('inhalt') or {}
        braucht[pid] = [x for x in (m.get('abhaengigkeiten') or {}) if x in alle]
        typen = _lies(ordner, inhalt.get('mappentypen'))
        if not typen:
            continue

        def voll(x: str, pid: str = pid) -> str:
            return x if ':' in x else f'{pid}:{x}'

        def liste(x) -> list[str]:
            return [voll(y) for y in ([x] if isinstance(x, str) else x or [])]

        S[pid] = [{'k': s['schluessel'], 'n': s['name'], 'e': s.get('eltern'), 's': s.get('symbol'), 't': liste(s.get('typen'))}
                  for s in _lies(ordner, inhalt.get('sichten'))]
        erinnert = _erinnerungen(_lies(ordner, inhalt.get('automatisierungen')))
        for t in typen:
            k = voll(t['schluessel'])
            felder = []
            for f in t.get('felder') or []:
                x = {'k': f['key'], 'l': f['label'], 't': f['typ'], **{kurz: f[lang] for lang, kurz in FELDER.items() if lang in f}}
                if f.get('ziel'):
                    x['z'] = liste(f['ziel'])
                if f.get('zielOptional'):
                    x['zo'] = liste(f['zielOptional'])
                if f.get('quelle'):
                    x['q'] = voll(f['quelle']['typ'])
                frist = f.get('frist') or {}
                wann = erinnert.get((t['schluessel'], f['key'])) or erinnert.get((k, f['key'])) or (f"{frist['vorlauf']} {frist['einheit']}" if frist.get('vorlauf') else None)
                if wann:
                    x['e'] = wann
                felder.append(x)
            register = [{'n': r['name'], 'a': r['art'], 'f': r.get('felder') or [],
                         **({'q': [{'t': voll(q['typ']), 'f': q['feld']} for q in r['quellen']]} if r.get('quellen') else {}),
                         'ab': [{'v': a['vor'], 'n': a['titel'], 'a': a.get('anzeigen')} for a in r.get('abschnitte') or []]}
                        for r in t.get('register') or []]
            # Symbol: das der Ansicht, die nur diesen Mappentyp zeigt; am liebsten die, die so heißt wie er.
            eigene = [s for s in S[pid] if s['t'] == [k] and s['s']]
            namen = {t['name'].lower(), t.get('mehrzahl', '').lower()}
            sym = next((s['s'] for s in eigene if s['n'].lower() in namen), eigene[0]['s'] if eigene else alle[pid].get('symbol') or ERSATZ)
            T[k] = {'p': pid, 'n': t['name'], 'mz': t.get('mehrzahl') or t['name'], 'b': t.get('beschreibung', ''), 'ti': t.get('titelVorlage', ''),
                    'fe': felder, 'r': register, 'tr': t.get('trefferliste') or [], 's': sym, 'd': _unterlagen(t.get('erkennbarAn', ''))}
    # Auch Pakete ohne eigene Mappentypen, wenn eines mit Mappentypen sie braucht: Sie stehen in der Paketliste.
    dabei = {t['p'] for t in T.values()}
    offen = list(dabei)
    while offen:
        for x in braucht[offen.pop()]:
            if x not in dabei:
                dabei.add(x)
                offen.append(x)
    for pid in alle:
        if pid in dabei:
            P[pid] = {'n': alle[pid]['name'], 's': alle[pid].get('symbol') or ERSATZ, 'b': alle[pid]['beschreibung'], 'ab': braucht[pid]}
    mit_typen = {t['p'] for t in T.values()}
    W = {pid: {'n': p['name'], 's': p.get('symbol') or ERSATZ, 'b': p['beschreibung']} for pid, p in alle.items() if pid not in mit_typen}
    symbole = {x['s'] for x in (*P.values(), *T.values(), *W.values())} | {'boxes', 'calendar-clock', ERSATZ}
    return {'P': sicher(P), 'T': sicher(T), 'S': sicher(S), 'W': sicher(W), 'FORM': {n: _form(n) for n in sorted(symbole)}}


def daten(pakete: list) -> str:
    return 'window.ABLAGO_UNIVERSUM = ' + json.dumps(sammle(pakete), ensure_ascii=False, separators=(',', ':')) + ';\n'


def oberflaeche(endung: str) -> str:
    """Leiste und Spalten aus @basis-app/ui, gebaut von universum/bauen.mjs; leer, solange sie nicht gebaut sind."""
    datei = GEBAUT / f'oberflaeche.{endung}'
    return datei.read_text(encoding='utf-8') if datei.exists() else ''


def pruefe_bau() -> None:
    if not (oberflaeche('js') and oberflaeche('css')):
        raise SystemExit('Leiste und Spalten des Universums fehlen. Zuerst in werkzeuge/universum: npm ci --ignore-scripts && npm run build')


def skript() -> str:
    teile = '\n'.join((ORDNER / t).read_text(encoding='utf-8') for t in TEILE)
    return f"{oberflaeche('js')}(() => {{\n'use strict';\n{teile}}})();\n"


def stil() -> str:
    return oberflaeche('css') + (ORDNER / 'stil.css').read_text(encoding='utf-8')

"""
Kennenlernen (inhalt.kennenlernen, Registry #436, Ablago #2519): Fragen beim Einstieg und was aus den Antworten folgt.

Den Aufbau prüft schema/inhalt.schema.json. Hier steht, was ein Schema nicht sieht: doppelte Schlüssel, Bedingungen auf
spätere Fragen, Platzhalter – wie beim Installieren (shared/src/kennenlernen-pruefen.ts) – und zusätzlich, was nur die
Registry weiß: ob es die genannten Pakete, Mappentypen, Felder und Auswahlwerte gibt.
"""
import re
from functools import lru_cache
from pathlib import Path

import yaml

WURZEL = Path(__file__).resolve().parent.parent
AB = (0, 357, 0)
DATEI_MAX = 256 * 1024
PLATZHALTER = re.compile(r'\{([a-z][a-z0-9_]*)\}')
VERGEBEN = {'wert', 'person', 'name'}
# Texte eines Eintrags mit den Platzhaltern, die dort etwas bedeuten; bei Folgen kommen alle Fragen dazu.
IM_TITEL = {'name'}
IN_ANDERE = {'name', 'person'}


@lru_cache(maxsize=None)
def mappentypen(paket: str) -> dict | None:
    """Mappentypen eines Pakets dieser Registry; None, wenn es das Paket nicht gibt."""
    ordner = WURZEL / 'pakete' / paket
    if not (ordner / 'manifest.yaml').exists():
        return None
    m = yaml.safe_load((ordner / 'manifest.yaml').read_text(encoding='utf-8'))
    datei = (m.get('inhalt') or {}).get('mappentypen')
    liste = yaml.safe_load((ordner / datei).read_text(encoding='utf-8')) if datei else []
    return {t['schluessel']: {f['key']: f for f in t.get('felder') or []} for t in liste or []}


class Pruefung:
    def __init__(self, daten: dict):
        self.daten = daten
        self.fehler: list[str] = []
        # Stelle im Gespräch: Bedingungen an Seiten und Fragen dürfen nur auf Früheres zeigen, Folgen auf alles.
        self.fragen = {f['schluessel']: (i, f) for i, f in enumerate(f for s in daten['seiten'] for f in s['fragen'])}

    def melde(self, wo: str, text: str) -> None:
        self.fehler.append(f'inhalt.kennenlernen: {wo}: {text}')

    def texte(self, o: dict, wo: str, erlaubt: set[str]) -> None:
        """Platzhalter in den Texten und Übersetzungen; übersetzt wird nur, was auch auf Deutsch dasteht."""
        for spr, d in [('', o), *(o.get('beschriftungen') or {}).items()]:
            for name, v in d.items():
                if spr and name not in o:
                    self.melde(wo, f'beschriftungen.{spr}: „{name}“ gibt es auf Deutsch nicht')
                if isinstance(v, str) and name not in ('schluessel', 'art', 'teil', 'paket'):
                    for p in PLATZHALTER.findall(v):
                        if p not in erlaubt:
                            self.melde(wo, f'{name}: den Platzhalter „{p}“ gibt es hier nicht')

    def wenn(self, roh, wo: str, vor: int | None) -> None:
        for b in roh if isinstance(roh, list) else [roh] if roh else []:
            platz, frage = self.fragen.get(b['frage'], (None, None))
            if frage is None or (vor is not None and platz >= vor):
                self.melde(wo, f'wenn: „{b["frage"]}“ ist keine frühere Frage')
                continue
            art = next(k for k in b if k not in ('frage', 'art'))
            if art in ('eine_von', 'keine_von'):
                fremd = set(b[art]) - {a['schluessel'] for a in frage.get('antworten') or []}
                if fremd:
                    self.melde(wo, f'wenn: „{b["frage"]}“ hat keine Antwort {", ".join(sorted(fremd))}')
            elif art == 'ab' and (frage['art'] not in ('zahl', 'haushalt') or ('art' in b and frage['art'] != 'haushalt')):
                self.melde(wo, f'wenn: „ab“ passt nicht zur Frage „{b["frage"]}“')

    def folgt(self, liste, wo: str) -> None:
        alles = {'wert', 'person', *self.fragen}
        for i, f in enumerate(liste or []):
            dort = f'{wo}.folgt[{i}]'
            self.wenn(f.get('wenn'), dort, None)
            self.texte(f, dort, alles)
            if 'paket' in f and mappentypen(f['paket']) is None:
                self.melde(dort, f'das Paket „{f["paket"]}“ gibt es hier nicht')
            if 'mappe' in f:
                self.mappe(f['mappe'], dort, alles)

    def mappe(self, m: dict, wo: str, erlaubt: set[str]) -> None:
        self.texte({'name': m['name']}, wo, erlaubt)
        paket, _, typ = m['typ'].partition(':')
        felder = (mappentypen(paket) or {}).get(typ)
        if felder is None:
            self.melde(wo, f'den Mappentyp „{m["typ"]}“ gibt es hier nicht')
            return
        for k, v in m['werte'].items():
            f = felder.get(k)
            if f is None:
                self.melde(wo, f'„{m["typ"]}“ hat kein Feld „{k}“')
            elif f['typ'] == 'referenz':
                self.melde(wo, f'„{k}“ ist ein Verweis – die Mappe dazu gibt es beim Kennenlernen noch nicht')
            elif isinstance(v, str) and PLATZHALTER.search(v):
                self.texte({k: v}, wo, erlaubt)
            elif f['typ'] == 'auswahl' and v not in f.get('optionen', []):
                self.melde(wo, f'„{k}“ kennt die Option „{v}“ nicht')
        offen = [k for k, f in felder.items() if f.get('pflicht') and k not in m['werte'] and 'standard' not in f]
        if offen:
            self.melde(wo, f'„{m["typ"]}“ braucht auch {", ".join(offen)} – ohne Pflichtfelder legt Ablago nichts an')

    def einmal(self, liste: list, was: str, wo: str) -> None:
        namen = [x['schluessel'] for x in liste]
        for n in sorted({n for n in namen if namen.count(n) > 1 or (was != 'Antwort' and n in VERGEBEN)}):
            self.melde(wo, f'{was} „{n}“: Schlüssel doppelt oder vergeben')

    def lauf(self) -> list[str]:
        d = self.daten
        for name in ('vorstellung', 'dank'):
            self.texte(d[name], name, IM_TITEL)
        self.einmal(d['seiten'], 'Seite', 'seiten')
        self.einmal([f for s in d['seiten'] for f in s['fragen']], 'Frage', 'seiten')
        for s in d['seiten']:
            wo = s['schluessel']
            self.texte(s, wo, IM_TITEL)
            self.wenn(s.get('wenn'), wo, self.fragen[s['fragen'][0]['schluessel']][0])
            if 'andere' in s:
                self.texte(s['andere'], f'{wo}.andere', IN_ANDERE)
                if s.get('teil') != 'ich':
                    self.melde(wo, 'andere geht nur mit teil: ich')
            for i, f in enumerate(s['fragen']):
                self.frage(f, f'{wo}.{f["schluessel"]}', erste=i == 0)
        return self.fehler

    def frage(self, f: dict, wo: str, erste: bool) -> None:
        self.texte(f, wo, set())
        self.wenn(f.get('wenn'), wo, self.fragen[f['schluessel']][0])
        if not erste and 'text' not in f:
            self.melde(wo, 'text fehlt (nur die erste Frage einer Seite kommt ohne aus)')
        if (f['art'] == 'auswahl') != ('antworten' in f):
            self.melde(wo, 'antworten gehören zu art: auswahl und nur dorthin')
        self.folgt(f.get('folgt'), wo)
        self.einmal(f.get('antworten') or [], 'Antwort', wo)
        for a in f.get('antworten') or []:
            self.texte(a, f'{wo}.{a["schluessel"]}', set())
            self.folgt(a.get('folgt'), f'{wo}.{a["schluessel"]}')


def pruefe(daten: dict, untergrenze: tuple[int, ...] | None, groesse: int) -> list[str]:
    """Nach dem Schema aufrufen: verlässt sich auf dessen Aufbau."""
    fehler = []
    if untergrenze is None or untergrenze < AB:
        v = '.'.join(map(str, AB))
        fehler.append(f'inhalt.kennenlernen: kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    if groesse > DATEI_MAX:
        fehler.append('inhalt.kennenlernen: höchstens 256 KB')
    return fehler + Pruefung(daten).lauf()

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
VERGEBEN = {'wert', 'person', 'name', 'vorname', 'nachname', 'nr', 'jahr', 'zeile', 'wer', 'anbieter', 'nummer'}
# In den Folgen von „zeilen“ dazu: was in der Zeile steht.
IN_ZEILEN = {'zeile': 'auswahl', 'wer': 'personen', 'anbieter': 'eingabe', 'nummer': 'eingabe'}
# Angaben, die nur eine Art von Frage kennt.
EIGENE = {
    'auswahl': {'antworten', 'aus', 'mehrere', 'dicht'}, 'datum': {'genau', 'nachsehen'}, 'eingabe': {'nachsehen', 'ich', 'neben', 'schmal'}, 'liste': {'plus'}, 'personen': {'mehrere', 'wen'},
    'zeilen': {'aus', 'wen', 'nummer', 'extra', 'weitere'},
}
PERSON = 'basis:person'
# Texte eines Eintrags mit den Platzhaltern, die dort etwas bedeuten; bei Folgen kommen alle Fragen dazu.
IM_TITEL = {'name'}
MIT_PERSON = {'name', 'person'}
KEINE_TEXTE = {'schluessel', 'art', 'teil', 'paket', 'je', 'wen', 'genau', 'bild', 'kennt', 'ich', 'wohin', 'zu'}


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


@lru_cache(maxsize=None)
def vorgaben(paket: str) -> dict:
    """Vorgaben eines Pakets dieser Registry: Schlüssel und ihr Mappentyp."""
    ordner = WURZEL / 'pakete' / paket
    if not (ordner / 'manifest.yaml').exists():
        return {}
    m = yaml.safe_load((ordner / 'manifest.yaml').read_text(encoding='utf-8'))
    datei = (m.get('inhalt') or {}).get('vorgaben')
    liste = yaml.safe_load((ordner / datei).read_text(encoding='utf-8')) if datei else []
    return {v['kennung']: v['typ'] if ':' in v['typ'] else f'{paket}:{v["typ"]}' for v in liste or []}


@lru_cache(maxsize=None)
def stille_erinnerungen(paket: str) -> list[str]:
    """Erinnerungen an ein Datum, die ein Paket dieser Registry beim Einrichten nicht vorauswählt (#452)."""
    datei = WURZEL / 'pakete' / paket / 'inhalt' / 'automatisierungen.yaml'
    liste = yaml.safe_load(datei.read_text(encoding='utf-8')) if datei.exists() else []
    return [a['name'] for a in liste or [] if a['wenn'].get('art') == 'datum' and a.get('eingeschaltet') is not True]


def genannte_pakete(o) -> set[str]:
    """Pakete, die aus den Antworten folgen: genannt oder über den Mappentyp einer Mappe."""
    if isinstance(o, list):
        return {p for x in o for p in genannte_pakete(x)}
    if not isinstance(o, dict):
        return set()
    hier = {o['paket']} if isinstance(o.get('paket'), str) else {o['typ'].partition(':')[0]} if 'typ' in o and 'werte' in o else set()
    return hier | genannte_pakete(list(o.values()))


def kennungen(o) -> set[str]:
    """Kennungen aller Mappen, die aus den Antworten entstehen."""
    if isinstance(o, list):
        return {k for x in o for k in kennungen(x)}
    if not isinstance(o, dict):
        return set()
    return ({o['kennung']} if 'kennung' in o and 'werte' in o else set()) | kennungen(list(o.values()))


def ziele(feld: dict, paket: str) -> set[str]:
    """Mappentypen, auf die ein Verweisfeld zeigen darf, mit Paket davor."""
    alle = []
    for k in ('ziel', 'zielOptional'):
        alle += feld[k] if isinstance(feld.get(k), list) else [feld[k]] if k in feld else []
    return {z if ':' in z else f'{paket}:{z}' for z in alle}


@lru_cache(maxsize=None)
def dazu(paket: str, laender: tuple[str, ...]) -> dict[tuple[str, str], set[str]]:
    """Auswahlwerte, die Länderteile (Ablago #2441) einem Paket geben, je Mappentyp und Feld – nur die, die in jedem der
    Länder mit dem Paket mitkommen."""
    werte: dict[tuple[str, str], set[str]] = {}
    if not laender:
        return werte
    for datei in sorted(WURZEL.glob('pakete/*/manifest.yaml')):
        m = yaml.safe_load(datei.read_text(encoding='utf-8'))
        zusaetze = (m.get('inhalt') or {}).get('typzusaetze')
        if not zusaetze or (m.get('ergaenzt') or {}).get('paket') != paket or not set(laender) <= set(m.get('laender') or []):
            continue
        for z in yaml.safe_load((datei.parent / zusaetze).read_text(encoding='utf-8')) or []:
            for f in z.get('felder') or []:
                werte.setdefault((z['typ'], f['key']), set()).update(f.get('optionen') or [])
    return werte


class Pruefung:
    def __init__(self, daten: dict, laender: tuple[str, ...] = ()):
        self.daten = daten
        self.laender = laender
        self.fehler: list[str] = []
        # Stelle im Gespräch: Bedingungen an Seiten und Fragen dürfen nur auf Früheres zeigen, Folgen auf alles.
        self.fragen = {f['schluessel']: (i, f) for i, f in enumerate(f for s in self.seiten() for f in s['fragen'])}
        self.in_zeile: dict[str, str] = {}

    def seiten(self) -> list[dict]:
        """Erst die kurzen Fragen, dann die Themen."""
        return [*self.daten['seiten'], *(s for t in self.daten.get('themen') or [] for s in t['seiten'])]

    def melde(self, wo: str, text: str) -> None:
        self.fehler.append(f'inhalt.kennenlernen: {wo}: {text}')

    def texte(self, o: dict, wo: str, erlaubt: set[str]) -> None:
        """Platzhalter in den Texten und Übersetzungen; übersetzt wird nur, was auch auf Deutsch dasteht."""
        for spr, d in [('', o), *(o.get('beschriftungen') or {}).items()]:
            for name, v in d.items():
                if spr and name not in o:
                    self.melde(wo, f'beschriftungen.{spr}: „{name}“ gibt es auf Deutsch nicht')
                if isinstance(v, str) and name not in KEINE_TEXTE:
                    for p in PLATZHALTER.findall(v):
                        if p not in erlaubt:
                            self.melde(wo, f'{name}: den Platzhalter „{p}“ gibt es hier nicht')

    def wenn(self, roh, wo: str, vor: int | None) -> None:
        for b in roh if isinstance(roh, list) else [roh] if roh else []:
            if b['frage'] in self.in_zeile:
                continue
            platz, frage = self.fragen.get(b['frage'], (None, None))
            if frage is None or (vor is not None and platz >= vor):
                self.melde(wo, f'wenn: „{b["frage"]}“ ist keine frühere Frage')
                continue
            art = next(k for k in b if k not in ('frage', 'art'))
            if art in ('eine_von', 'keine_von'):
                fremd = set(b[art]) - {a['schluessel'] for a in frage.get('antworten') or []}
                if fremd:
                    self.melde(wo, f'wenn: „{b["frage"]}“ hat keine Antwort {", ".join(sorted(fremd))}')
            elif art == 'ab' and (frage['art'] not in ('zahl', 'haushalt', 'liste', 'personen') or ('art' in b and frage['art'] != 'haushalt')):
                self.melde(wo, f'wenn: „ab“ passt nicht zur Frage „{b["frage"]}“')
            elif art == 'andere' and frage['art'] != 'personen':
                self.melde(wo, f'wenn: „andere“ passt nicht zur Frage „{b["frage"]}“')

    def folgt(self, liste, wo: str) -> None:
        alles = {'wert', 'person', 'vorname', 'nachname', 'jahr', *self.in_zeile, *self.fragen}
        for i, f in enumerate(liste or []):
            dort = f'{wo}.folgt[{i}]'
            self.wenn(f.get('wenn'), dort, None)
            self.texte(f, dort, alles)
            if 'wohin' in f and 'naechstes' not in f:
                self.melde(dort, 'wohin geht nur mit naechstes')
            if 'zu' in f:
                if 'fehlt' not in f:
                    self.melde(dort, 'zu geht nur mit fehlt')
                elif f['zu'] not in kennungen(self.daten):
                    self.melde(dort, f'zu: keine Mappe hat die Kennung „{f["zu"]}“')
            if 'paket' in f and mappentypen(f['paket']) is None:
                self.melde(dort, f'das Paket „{f["paket"]}“ gibt es hier nicht')
            if 'mappe' in f:
                self.mappe(f['mappe'], dort, alles)

    def mappe(self, m: dict, wo: str, erlaubt: set[str], tiefe: int = 1) -> None:
        self.texte({'name': m['name']}, wo, erlaubt)
        paket, _, typ = m['typ'].partition(':')
        felder = (mappentypen(paket) or {}).get(typ)
        if felder is None:
            self.melde(wo, f'den Mappentyp „{m["typ"]}“ gibt es hier nicht')
            return
        for k in set(m.get('gleich') or []) - set(m['werte']):
            self.melde(wo, f'gleich: „{k}“ steht nicht in den Werten')
        for k, v in m['werte'].items():
            f = felder.get(k)
            if f is None:
                self.melde(wo, f'„{m["typ"]}“ hat kein Feld „{k}“')
            elif isinstance(v, dict) or f['typ'] == 'referenz':
                self.verweis(k, v, f, m['typ'], wo, erlaubt, tiefe)
            else:
                self.wert(k, v, {**f, 'optionen': {*f.get('optionen', []), *dazu(paket, self.laender).get((m['typ'], k), ())}}, wo, erlaubt)
        offen = [k for k, f in felder.items() if f.get('pflicht') and k not in m['werte'] and 'standard' not in f]
        if offen:
            self.melde(wo, f'„{m["typ"]}“ braucht auch {", ".join(offen)} – ohne Pflichtfelder legt Ablago nichts an')

    def wert(self, k: str, v, f: dict, wo: str, erlaubt: set[str]) -> None:
        platz = PLATZHALTER.findall(v) if isinstance(v, str) else []
        self.texte({k: v}, wo, erlaubt)
        if f['typ'] == 'auswahl' and platz:
            # Antworten stehen in der Sprache der Person da, die Optionen eines Felds nicht.
            self.melde(wo, f'„{k}“ ist eine Auswahl – dort geht nur eine feste Option')
        elif f['typ'] == 'datum' and 'wert' in platz:
            self.melde(wo, f'„{k}“ ist ein Datum – bitte den Schlüssel der Frage statt {{wert}}, das ist die Schreibweise zum Lesen')
        elif f['typ'] == 'auswahl' and v not in f.get('optionen', []):
            self.melde(wo, f'„{k}“ kennt die Option „{v}“ nicht')

    def verweis(self, k: str, v, f: dict, typ: str, wo: str, erlaubt: set[str], tiefe: int) -> None:
        """Ein Verweis zeigt auf einen Menschen, eine weitere Mappe oder eine Vorgabe – und das Feld muss das Ziel kennen."""
        if f['typ'] != 'referenz' or not isinstance(v, dict):
            self.melde(wo, f'„{k}“ ist {"ein" if f["typ"] == "referenz" else "kein"} Verweis')
            return
        (art, was), = v.items()
        ziel = PERSON
        if art == 'mappe':
            ziel = was['typ']
            if tiefe > 1:
                self.melde(wo, f'„{k}“: eine Mappe in einer Mappe geht nur einmal')
            self.mappe(was, f'{wo}.{k}', erlaubt, tiefe + 1)
        elif art == 'vorgabe':
            paket, _, name = was.partition(':')
            ziel = vorgaben(paket).get(name)
            if ziel is None:
                self.melde(wo, f'„{k}“: die Vorgabe „{was}“ gibt es hier nicht')
                return
        elif was != 'person' and (self.in_zeile.get(was) or (self.fragen.get(was) or (0, {'art': ''}))[1]['art']) != 'personen':
            self.melde(wo, f'„{k}“: „{was}“ ist keine Frage nach Personen')
        if art == 'konto':
            ziel = 'dms:benutzer'
        if art == 'personen' and not f.get('mehrfach'):
            self.melde(wo, f'„{k}“ nimmt nur eine Mappe – bitte person statt personen')
        if ziel not in ziele(f, typ.partition(':')[0]):
            self.melde(wo, f'„{k}“ zeigt nicht auf „{ziel}“')

    def einmal(self, liste: list, was: str, wo: str) -> None:
        namen = [x['schluessel'] for x in liste]
        for n in sorted({n for n in namen if namen.count(n) > 1 or (was != 'Antwort' and n in VERGEBEN)}):
            self.melde(wo, f'{was} „{n}“: Schlüssel doppelt oder vergeben')

    def lauf(self) -> list[str]:
        d = self.daten
        for name in ('vorstellung', 'dank'):
            self.texte(d[name], name, IM_TITEL)
        self.einmal(self.seiten(), 'Seite', 'seiten')
        self.einmal([f for s in self.seiten() for f in s['fragen']], 'Frage', 'seiten')
        for s in d['seiten']:
            self.seite(s)
        self.einmal(d.get('themen') or [], 'Thema', 'themen')
        for t in d.get('themen') or []:
            self.texte(t, t['schluessel'], set())
            self.wenn(t.get('wenn'), t['schluessel'], self.platz(t['seiten'][0]))
            if 'kennt' in t and t['kennt'] not in self.fragen:
                self.melde(t['schluessel'], f'kennt: die Frage „{t["kennt"]}“ gibt es nicht')
            for s in t['seiten']:
                self.seite(s)
        # Das Gespräch verspricht, an Termine zu erinnern (#452) – dann muss die Erinnerung auch an sein.
        for p in sorted(genannte_pakete(d)):
            for name in stille_erinnerungen(p):
                self.melde(p, f'die Erinnerung „{name}“ ist nicht vorausgewählt – bitte im Paket eingeschaltet: true setzen')
        return self.fehler

    def platz(self, seite: dict) -> int:
        return self.fragen[seite['fragen'][0]['schluessel']][0]

    def seite(self, s: dict) -> None:
        wo = s['schluessel']
        self.texte(s, wo, MIT_PERSON if 'je' in s else IM_TITEL)
        self.wenn(s.get('wenn'), wo, self.platz(s))
        if 'andere' in s:
            self.texte(s['andere'], f'{wo}.andere', MIT_PERSON)
            if s.get('teil') != 'ich':
                self.melde(wo, 'andere geht nur mit teil: ich')
        if 'mehr' in s:
            self.texte(s['mehr'], f'{wo}.mehr', {*MIT_PERSON, 'nr'})
        if 'weiter' in s:
            # Ob die Seite ohne andere auskommt, prüft Ablago selbst (pakete-pruefen).
            self.texte(s['weiter'], f'{wo}.weiter', set())
        if 'mappe' in s:
            self.texte({k: v for k, v in s['mappe'].items() if k in ('leer', 'reiter')}, f'{wo}.mappe', {*MIT_PERSON, 'nr'})
            self.mappe(s['mappe'], f'{wo}.mappe', {'person', 'vorname', 'nachname', 'jahr', *self.fragen})
        for i, f in enumerate(s['fragen']):
            self.frage(f, f'{wo}.{f["schluessel"]}', erste=i == 0)

    def frage(self, f: dict, wo: str, erste: bool) -> None:
        texte = {'text': MIT_PERSON, 'voll': {'wert'}}
        for spr, d in [(None, f), *(f.get('beschriftungen') or {}).items()]:
            for k, v in d.items():
                if isinstance(v, str):
                    self.texte({k: v}, wo, texte.get(k, set()))
                if spr and k not in f:
                    self.melde(wo, f'beschriftungen.{spr}: „{k}“ gibt es auf Deutsch nicht')
        self.wenn(f.get('wenn'), wo, self.fragen[f['schluessel']][0])
        if not erste and 'text' not in f:
            self.melde(wo, 'text fehlt (nur die erste Frage einer Seite kommt ohne aus)')
        fremd = {k for l in EIGENE.values() for k in l} & set(f) - EIGENE.get(f['art'], set())
        if fremd:
            self.melde(wo, f'{", ".join(sorted(fremd))} passt nicht zu art: {f["art"]}')
        self.quellen(f, wo)
        self.in_zeile = IN_ZEILEN if f['art'] == 'zeilen' else {}
        self.folgt(f.get('folgt'), wo)
        self.in_zeile = {}
        self.einmal(f.get('antworten') or [], 'Antwort', wo)
        for a in f.get('antworten') or []:
            self.texte(a, f'{wo}.{a["schluessel"]}', set())
            self.wenn(a.get('wenn'), f'{wo}.{a["schluessel"]}', self.fragen[f['schluessel']][0])
            self.folgt(a.get('folgt'), f'{wo}.{a["schluessel"]}')

    def quellen(self, f: dict, wo: str) -> None:
        """`antworten` oder `aus`: Auswahl nimmt Zeilen früherer Listen, „zeilen“ auch Antworten früherer Auswahlen."""
        if f['art'] == 'auswahl' and ('antworten' in f) == ('aus' in f):
            self.melde(wo, 'eine Auswahl braucht antworten oder aus')
        if f['art'] == 'zeilen' and 'aus' not in f:
            self.melde(wo, 'zeilen brauchen aus')
        arten = ('liste',) if f['art'] == 'auswahl' else ('liste', 'auswahl')
        for k in f.get('aus') or []:
            platz, frage = self.fragen.get(k, (None, None))
            if frage is None or platz >= self.fragen[f['schluessel']][0] or frage['art'] not in arten:
                self.melde(wo, f'aus: „{k}“ ist keine passende frühere Frage')


def pruefe(daten: dict, untergrenze: tuple[int, ...] | None, groesse: int, laender: tuple[str, ...] = ()) -> list[str]:
    """Nach dem Schema aufrufen: verlässt sich auf dessen Aufbau. `laender`: für welche Länder das Paket ist."""
    fehler = []
    if untergrenze is None or untergrenze < AB:
        v = '.'.join(map(str, AB))
        fehler.append(f'inhalt.kennenlernen: kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    if groesse > DATEI_MAX:
        fehler.append('inhalt.kennenlernen: höchstens 256 KB')
    return fehler + Pruefung(daten, laender).lauf()

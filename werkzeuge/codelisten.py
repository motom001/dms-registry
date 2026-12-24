#!/usr/bin/env python3
"""Fragt einmal die Woche, ob es zu den amtlichen Quellen der Pakete neue Versionen gibt (#280).

Jedes Paket kann eine Datei quellen.yaml haben (Schema: schema/quellen.schema.json). Für jeden Eintrag fragt dieses
Werkzeug die Quelle selbst:

    xrepository    die gültige Version der Codeliste im XRepository (/api/codeliste/<kennung>/gueltigeVersion,
                   XML) – weicht sie von der eingetragenen ab, gibt es ein Issue mit alter und neuer Version
                   und der Änderung zur Vorversion, falls die Codeliste sie nennt.
    eucaris-ecoc   die Dateinamen in einem Ordner der eCoC-Dokumentation bei EUCARIS (XSD, Messagebook). Die
                   Versionsnummer bleibt dort bei neuen Werten gleich, nur das Datum im Dateinamen ändert sich.

    recht          Gesetz oder amtliche Seite (#426). Die liest ein Mensch; hier zählt nur das Datum: Ein Jahr nach
                   „geprueft“ erinnert ein Issue daran, noch einmal nachzusehen.

Zu jeder Quelle gibt es höchstens ein offenes Issue: Der Text trägt eine unsichtbare Marke, und steht sie schon in
einem offenen Issue, legt der Lauf kein zweites an. Ist eine Quelle nicht erreichbar, schlägt der Lauf nicht fehl;
erst nach drei Fehlversuchen hintereinander gibt es ein Issue. Die Fehlversuche stehen in einer kleinen JSON-Datei
(--zustand), die der Workflow im Cache von Lauf zu Lauf mitnimmt.

    python3 werkzeuge/codelisten.py --trocken                 nur zeigen, was gemeldet würde
    python3 werkzeuge/codelisten.py --repo OWNER/REPO --zustand z.json   Issues anlegen (braucht GH_TOKEN und gh)
"""
from __future__ import annotations

import argparse, datetime, json, os, re, subprocess, sys, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable

import yaml

WURZEL = Path(__file__).resolve().parent.parent
XREPOSITORY = 'https://www.xrepository.de'
ECOC = 'https://ecoc.eucaris.net'
FEHLVERSUCHE = 3

Holen = Callable[[str, dict], bytes]


def holen(url: str, kopf: dict) -> bytes:
    anfrage = urllib.request.Request(url, headers={'User-Agent': 'dms-registry-codelisten', **kopf})
    with urllib.request.urlopen(anfrage, timeout=60) as a:
        return a.read(20 * 1024 * 1024)


def lies_quellen(pakete: Path) -> list[tuple[str, dict]]:
    """(Paket, Eintrag) aus allen pakete/*/quellen.yaml, nach Paket sortiert."""
    aus = []
    for datei in sorted(pakete.glob('*/quellen.yaml')):
        for e in yaml.safe_load(datei.read_text(encoding='utf-8')) or []:
            aus.append((datei.parent.name, e))
    return aus


def schluessel(e: dict) -> str:
    if e['art'] == 'recht':
        return f'recht:{e["link"]}'
    return e['kennung'] if e['art'] == 'xrepository' else f'eucaris-ecoc:{e["ordner"]}'


def kurzname(e: dict) -> str:
    if e['art'] == 'recht':
        return e['titel']
    return e['kennung'].rsplit(':', 1)[-1] if e['art'] == 'xrepository' else e['ordner']


def _name(el: ET.Element) -> str:
    return el.tag.rsplit('}', 1)[-1]


def inhalt_kurz(wurzel: ET.Element, hoechstens: int = 25) -> str:
    """Die ersten Elemente einer Antwort mit gekürztem Text – damit eine Fehlermeldung sagt, was stattdessen kam."""
    alle = list(wurzel.iter())
    teile = []
    for el in alle[:hoechstens]:
        text = ' '.join((el.text or '').split())
        teile.append(_name(el) + (f'={text[:60]}' if text else ''))
    return ', '.join(teile) + (f' … ({len(alle)} Elemente)' if len(alle) > hoechstens else '')


def xrepository_stand(kennung: str, hole: Holen) -> dict:
    """Gültige Version einer Codeliste: Version, Versionskennung und, falls angegeben, die Änderung zur Vorversion."""
    daten = hole(f'{XREPOSITORY}/api/codeliste/{kennung}/gueltigeVersion', {'Accept': 'application/xml'})
    try:
        wurzel = ET.fromstring(daten)
    except ET.ParseError as e:
        raise ValueError(f'Antwort ist kein XML ({e})') from None
    werte: dict[str, str] = {}
    for el in wurzel.iter():
        n = _name(el)
        text = ' '.join((''.join(el.itertext())).split())
        # Die Antwort beschreibt die Version (<VersionCodeliste>). Es zählt das erste Element: Weiter hinten folgen
        # die Codeliste selbst und Dateien mit eigenen Angaben.
        if n in ('kennung', 'version', 'aenderungZurVorversion', 'datumGueltigkeitAb') and text and n not in werte:
            werte[n] = text
    if 'version' not in werte:
        raise ValueError(f'keine Version in der Antwort – stattdessen: {inhalt_kurz(wurzel)}')
    return {'version': werte['version'], 'versionskennung': werte.get('kennung', ''),
            'aenderung': werte.get('aenderungZurVorversion', ''), 'gueltigAb': werte.get('datumGueltigkeitAb', '')}


def _api_schluessel(o) -> str | None:
    """Der Wert für den Header X-API-Key aus /api/Configuration – unter welchem Namen er dort auch steht."""
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and re.sub(r'[^a-z]', '', k.lower()) in ('apikey', 'xapikey'):
                return v
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            if (s := _api_schluessel(v)) is not None:
                return s
    return None


DATEINAME = re.compile(r'^[^/\\]+\.[A-Za-z0-9]{2,5}$')


def dateien_im_ordner(daten, ordner: str) -> list[str]:
    """Dateinamen unter dem Ordner, ohne „Archived versions“. Die Form der Liste bei EUCARIS ist nicht beschrieben:
    Gesucht wird jedes Objekt, das den Ordnernamen trägt, und darunter jeder Text, der wie ein Dateiname aussieht."""
    gefunden: set[str] = set()

    def archiv(o: dict) -> bool:
        return any(isinstance(v, str) and 'archived' in v.lower() for v in o.values())

    def sammle(o) -> None:
        if isinstance(o, dict):
            if archiv(o):
                return
            for v in o.values():
                sammle(v)
        elif isinstance(o, list):
            for v in o:
                sammle(v)
        elif isinstance(o, str) and DATEINAME.match(o.strip()):
            gefunden.add(o.strip())

    def suche(o) -> None:
        if isinstance(o, dict):
            if any(isinstance(v, str) and v.strip() == ordner for v in o.values()):
                sammle({k: v for k, v in o.items() if not (isinstance(v, str) and v.strip() == ordner)})
                return
            for v in o.values():
                suche(v)
        elif isinstance(o, list):
            for v in o:
                suche(v)

    suche(daten)
    return sorted(gefunden)


def ecoc_stand(ordner: str, hole: Holen) -> list[str]:
    konfiguration = json.loads(hole(f'{ECOC}/api/Configuration', {'Accept': 'application/json'}))
    s = _api_schluessel(konfiguration)
    if not s:
        raise ValueError('kein API-Schlüssel in /api/Configuration')
    dokumente = json.loads(hole(f'{ECOC}/api/Documents', {'Accept': 'application/json', 'X-API-Key': s}))
    dateien = dateien_im_ordner(dokumente, ordner)
    if not dateien:
        raise ValueError(f'Ordner „{ordner}“ nicht gefunden oder leer in /api/Documents')
    return dateien


def marke(s: str, fehler: bool = False) -> str:
    return f'<!-- codeliste{"-fehler" if fehler else ""}: {s} -->'


FUSS = '\n\nAngelegt vom Workflow „Codelisten prüfen“ (`werkzeuge/codelisten.py`, #280).'


def meldung_neu(e: dict, pakete: list[str], stand) -> dict | None:
    """Issue zu einer Quelle, deren Stand nicht mehr zu quellen.yaml passt, oder None."""
    liste = ', '.join(f'`{p}`' for p in pakete)
    if e['art'] == 'xrepository':
        if stand['version'] == str(e['version']):
            return None
        titel = f'Codeliste „{kurzname(e)}“ hat eine neue Version {stand["version"]} ({", ".join(pakete)})'
        zeilen = [
            f'Als Entwickler möchte ich wissen, dass die Codeliste `{e["kennung"]}` eine neue Version hat, '
            f'damit die Werte in {liste} amtlich bleiben.',
            '',
            '| | |', '|---|---|',
            f'| Paket | {liste} |',
            f'| Codeliste | `{e["kennung"]}` |',
            f'| Version in `quellen.yaml` | {e["version"]} |',
            f'| Gültige Version im XRepository | {stand["version"]} |',
        ]
        if stand.get('gueltigAb'):
            zeilen.append(f'| Gültig ab | {stand["gueltigAb"]} |')
        if e.get('felder'):
            zeilen.append(f'| Felder im Paket | {"; ".join(e["felder"])} |')
        zeilen += ['', f'**Änderung zur Vorversion:** {stand["aenderung"]}' if stand.get('aenderung')
                   else '**Änderung zur Vorversion:** in der Codeliste nicht angegeben.']
        zeilen += ['', f'Codeliste: {e.get("link") or XREPOSITORY + "/details/" + (stand.get("versionskennung") or e["kennung"])}',
                   '', '**Zu tun:** die Werte im Paket mit der neuen Version vergleichen, anpassen, die Version in '
                   '`quellen.yaml` nachziehen (mit neuer Paketversion und Eintrag im CHANGELOG) und dieses Issue schließen.']
    else:
        # Beobachtet werden die Dateiarten aus quellen.yaml (XSD, Messagebook): Fehlt eine eingetragene Datei oder kommt
        # eine neue dieser Art dazu, hat sich das Format geändert. Andere Dateien (Release Notes) lösen nichts aus.
        arten = {Path(d).suffix.lower() for d in e['dateien']}
        alt, neu = set(e['dateien']), {d for d in stand if Path(d).suffix.lower() in arten}
        if alt == neu:
            return None
        titel = f'eCoC-Datenformat bei EUCARIS geändert: „{e["ordner"]}“ ({", ".join(pakete)})'
        zeilen = [
            f'Als Entwickler möchte ich wissen, dass sich die Dokumentation des elektronischen CoC geändert hat, '
            f'damit {liste} neue Werte (z. B. Emissionsklassen) richtig übernimmt.',
            '',
            f'Ordner „{e["ordner"]}“ unter {e.get("link") or ECOC + "/documentation"}:',
            '',
        ]
        zeilen += [f'- neu: `{d}`' for d in sorted(neu - alt)]
        zeilen += [f'- nicht mehr da: `{d}`' for d in sorted(alt - neu)]
        zeilen += ['', '**Zu tun:** Release Notes lesen, das Paket anpassen, die Dateinamen in `quellen.yaml` '
                   'nachziehen (mit neuer Paketversion und Eintrag im CHANGELOG) und dieses Issue schließen.']
    return {'schluessel': schluessel(e), 'pakete': pakete, 'titel': titel,
            'text': marke(schluessel(e)) + '\n' + '\n'.join(zeilen) + FUSS}


RECHT_TAGE = 365


def meldung_recht(e: dict, pakete: list[str], heute: datetime.date) -> dict | None:
    """Issue zu einem Gesetz oder einer amtlichen Seite, deren letzte Prüfung über ein Jahr her ist, oder None."""
    if (heute - datetime.date.fromisoformat(str(e['geprueft']))).days <= RECHT_TAGE:
        return None
    liste = ', '.join(f'`{p}`' for p in pakete)
    text = '\n'.join([
        f'Als Nutzer möchte ich, dass Fristen und Vorschriften in {liste} noch stimmen, damit ich keine Frist verpasse.',
        '',
        f'- Quelle: [{e["titel"]}]({e["link"]})',
        f'- Zuletzt geprüft: {e["geprueft"]}',
        f'- Angaben im Paket: {"; ".join(e["felder"])}',
        '',
        '**Zu tun:** die Quelle lesen, die Angaben im Paket vergleichen, `geprueft` in `quellen.yaml` nachziehen (mit neuer '
        'Paketversion und Eintrag im CHANGELOG) und dieses Issue schließen.',
    ])
    return {'schluessel': schluessel(e), 'pakete': pakete, 'titel': f'Noch aktuell? „{e["titel"]}“ ({", ".join(pakete)})',
            'text': marke(schluessel(e)) + '\n' + text + FUSS}


def meldung_fehler(e: dict, pakete: list[str], grund: str, n: int) -> dict:
    quelle = 'XRepository' if e['art'] == 'xrepository' else 'EUCARIS (eCoC)'
    text = '\n'.join([
        f'Als Entwickler möchte ich wissen, wenn die Quelle einer Codeliste nicht mehr abgefragt werden kann, '
        f'damit {", ".join(f"`{p}`" for p in pakete)} nicht unbemerkt veraltet.',
        '',
        f'Die Abfrage von `{schluessel(e)}` beim {quelle} ist {n}-mal hintereinander fehlgeschlagen.',
        '',
        f'Letzter Fehler: `{grund}`',
        '',
        '**Zu tun:** prüfen, ob sich die Schnittstelle geändert hat (Adresse, Antwortformat, bei EUCARIS der '
        'Schlüssel-Mechanismus), und `werkzeuge/codelisten.py` anpassen. Klappt die Abfrage wieder, zählt der '
        'nächste Lauf von vorn.',
    ])
    return {'schluessel': schluessel(e), 'pakete': pakete, 'fehler': True,
            'titel': f'Quelle nicht abfragbar: „{kurzname(e)}“ ({quelle})',
            'text': marke(schluessel(e), fehler=True) + '\n' + text + FUSS}


def pruefe(quellen: list[tuple[str, dict]], hole: Holen, zustand: dict[str, int],
           heute: datetime.date | None = None) -> tuple[list[dict], dict[str, int], list[str]]:
    """Fragt jede Quelle einmal. Gibt die Meldungen, den neuen Zustand (Fehlversuche je Quelle) und Protokollzeilen zurück."""
    gruppen: dict[str, list[tuple[str, dict]]] = {}
    for paket, e in quellen:
        gruppen.setdefault(schluessel(e), []).append((paket, e))
    meldungen, neu_zustand, protokoll = [], {}, []
    for s, eintraege in gruppen.items():
        e0 = eintraege[0][1]
        if e0['art'] == 'recht':
            aeltester = min((e for _, e in eintraege), key=lambda e: str(e['geprueft']))
            if m := meldung_recht(aeltester, sorted({p for p, _ in eintraege}), heute or datetime.date.today()):
                meldungen.append(m)
            protokoll.append(f'{s}: {"nachsehen" if m else "aktuell"}, zuletzt geprüft {aeltester["geprueft"]}')
            continue
        try:
            stand = xrepository_stand(e0['kennung'], hole) if e0['art'] == 'xrepository' else ecoc_stand(e0['ordner'], hole)
        except Exception as fehler:  # noqa: BLE001 – jede Störung der Quelle zählt als Fehlversuch
            n = zustand.get(s, 0) + 1
            neu_zustand[s] = n
            grund = f'{type(fehler).__name__}: {fehler}'
            protokoll.append(f'::warning title=Codeliste::{s}: nicht abfragbar ({n}. Mal hintereinander) – {grund}')
            if n >= FEHLVERSUCHE:
                meldungen.append(meldung_fehler(e0, sorted({p for p, _ in eintraege}), grund, n))
            continue
        # Gleiche Quelle in mehreren Paketen: je abweichendem Stand in quellen.yaml eine Meldung.
        nach_stand: dict[str, list[tuple[str, dict]]] = {}
        for paket, e in eintraege:
            nach_stand.setdefault(json.dumps(e.get('version') or e.get('dateien')), []).append((paket, e))
        for gleich in nach_stand.values():
            m = meldung_neu(gleich[0][1], sorted({p for p, _ in gleich}), stand)
            if m:
                meldungen.append(m)
                protokoll.append(f'{s}: neu – {m["titel"]}')
            else:
                protokoll.append(f'{s}: aktuell ({", ".join(sorted({p for p, _ in gleich}))})')
    # Mehrere Meldungen zur selben Quelle (verschiedene alte Stände): eine reicht, sie nennt die Pakete der ersten.
    einmal: dict[str, dict] = {}
    for m in meldungen:
        einmal.setdefault(marke(m['schluessel'], m.get('fehler', False)), m)
    return list(einmal.values()), neu_zustand, protokoll


# ---- GitHub (über gh, damit der Token aus GH_TOKEN kommt) ----

def gh(*args: str) -> str:
    return subprocess.run(['gh', 'api', *args], check=True, capture_output=True, text=True).stdout


def offene_marken(repo: str) -> set[str]:
    marken: set[str] = set()
    seite = 1
    while True:
        liste = json.loads(gh(f'repos/{repo}/issues?state=open&per_page=100&page={seite}'))
        for i in liste:
            marken.update(re.findall(r'<!-- codeliste(?:-fehler)?: [^>]*? -->', i.get('body') or ''))
        if len(liste) < 100:
            return marken
        seite += 1


def anlegen(repo: str, m: dict) -> None:
    labels = [f'paket: {p}' for p in m['pakete']]
    for label in labels:
        try:
            gh('-X', 'POST', f'repos/{repo}/labels', '-f', f'name={label}', '-f', 'color=C5DEF5',
               '-f', f'description=Meldungen zum Paket {label[7:]}')
        except subprocess.CalledProcessError:
            pass  # gibt es schon
    args = ['-X', 'POST', f'repos/{repo}/issues', '-f', f'title={m["titel"]}', '-f', f'body={m["text"]}']
    for label in labels:
        args += ['-f', f'labels[]={label}']
    print(json.loads(gh(*args)).get('html_url', ''))


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('--trocken', action='store_true', help='nur zeigen, nichts anlegen und keinen Zustand schreiben')
    a.add_argument('--repo', default=os.environ.get('GITHUB_REPOSITORY', ''))
    a.add_argument('--zustand', type=Path, help='JSON mit den Fehlversuchen je Quelle (aus dem letzten Lauf)')
    a.add_argument('--pakete', type=Path, default=WURZEL / 'pakete')
    o = a.parse_args(argv)

    quellen = lies_quellen(o.pakete)
    zustand = json.loads(o.zustand.read_text()) if o.zustand and o.zustand.exists() else {}
    meldungen, zustand, protokoll = pruefe(quellen, holen, zustand)
    print(f'{len(quellen)} Einträge in quellen.yaml, {len(meldungen)} Meldung(en).')
    for z in protokoll:
        print(z)

    if o.trocken:
        for m in meldungen:
            print(f'\n=== {m["titel"]}\n{m["text"]}')
        return 0
    if not o.repo:
        print('--repo fehlt (oder GITHUB_REPOSITORY)', file=sys.stderr)
        return 2
    if meldungen:
        schon = offene_marken(o.repo)
        for m in meldungen:
            if marke(m['schluessel'], m.get('fehler', False)) in schon:
                print(f'Schon offen: {m["titel"]}')
            else:
                anlegen(o.repo, m)
    if o.zustand:
        o.zustand.write_text(json.dumps(zustand, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())

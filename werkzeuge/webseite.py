#!/usr/bin/env python3
"""
Baut die Katalog-Webseite aus katalog.json und den Paketordnern – Pakete ansehen wie im App Store.

    python3 werkzeuge/webseite.py <ausgabe>      # Ausgabeordner mit katalog.json (nach katalog.py)

Im Ausgabeordner entstehen:

    index.html                   Übersicht: Kacheln je Paket, Suche, Filter (Konfiguration / mit Code)
    en/index.html                dieselbe Übersicht auf Englisch (Umschalter „Deutsch · English“ oben)
    paket/<id>/index.html        Detailseite: README, was angelegt wird, Rechte, Changelog, Versionen
    universum/index.html         „Ablago-Universum“: Mappentypen ansehen und Pakete zusammenstellen; auch unter en/
    zusammenhaenge/index.html    „Wie alles zusammenhängt“: alle Mappentypen aller Pakete als Zeichnung (#115)
    leistungen/<name>/           „Wer macht das?“ je Tätigkeit, Ziel der Links aus Ablago (#381); auch unter en/
    ablago/index.html            Eintrag „Ablago“: was ohne Pakete schon geht (#381); auch unter en/
    404.html                     „Seite nicht gefunden“ mit Weg zurück zur Übersicht
    sammeldatei.html             mehrere Pakete als eine Sammeldatei für Ablago ohne Internet (motom001/dms#461)
    rahmen.css                   gemeinsamer Kopf und Fuß aller Ablago-Seiten (werkzeuge/rahmen/)
    stil.css, dms.js             Aussehen wie die Handbücher; „In meinem Ablago installieren“
    sammeldatei.js               stellt die Sammeldatei im Browser zusammen (aus katalog.json und den Spiegeln unter archive/)

Die Ablago-Version kommt aus Ablago nur im Fragment (#dms=<X.Y.Z>, motom001/dms#622), nie als Query: Das
Fragment geht an keinen Server und landet nicht im Zugriffsprotokoll. dms.js liest es auf jeder Seite (auch
sammeldatei.html), merkt die Version im localStorage (dms-version) und entfernt das Fragment aus der Adresse.

Die Adresse des eigenen Ablago merkt sich die Seite nur im Browser (localStorage); sie sendet nichts an
Ablago und speichert keine Zugangsdaten. Der Knopf öffnet <dms>/werkbank/pakete?installieren=<id>@<version>.

Sprachen (#54): Die festen Texte von Übersicht und Seitenrahmen stehen gebündelt in TEXTE (deutsch und englisch).
Paketseiten und Pakettexte aus den Manifesten bleiben vorerst deutsch (Mehrsprachigkeit: dms #357). Ohne
JavaScript lesbar: Jede Sprache ist eine eigene erzeugte Seite, der Umschalter ist ein normaler Link.

Braucht: pip install pyyaml markdown
"""
import hashlib, html, json, os, re, shutil, sys, urllib.request
from datetime import datetime
from pathlib import Path

import markdown
import yaml
from markdown.extensions.toc import TocExtension
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from herausgeber import vom_projekt  # noqa: E402
from vorlagen import lies_kategorien, option as vorlagen_option, symbol_svg  # noqa: E402
import taetigkeiten  # noqa: E402
import universum  # noqa: E402
import zusammenhang  # noqa: E402

KATEGORIEN = {k['kennung']: k for k in lies_kategorien()['kategorien']}
HANDBUCH_AKTUALISIEREN = 'https://help.ablago.app/admin/aktuell/aktualisieren/'
# Bildschirmfotos der Pakete mit Mappentypen: nimmt die Handbuch-CI von Ablago mit dem Demo-Satz auf (pakete-aufnehmen.mjs, #328)
# und veröffentlicht sie mit dem Benutzerhandbuch. index.json sagt, welches Paket Bilder hat.
PAKETBILDER = 'https://help.ablago.app/benutzer/aktuell/bilder/pakete/'

WURZEL = Path(__file__).resolve().parent.parent
FELDTYPEN = {'text': 'Text', 'langtext': 'Langtext', 'formatiert': 'Formatierter Text', 'zahl': 'Zahl', 'betrag': 'Betrag', 'datum': 'Datum',
             'janein': 'Ja/Nein', 'auswahl': 'Auswahl', 'referenz': 'Verweis', 'passwort': 'Passwort'}
e = html.escape


def anker(titel: str, trenner: str = '-') -> str:
    """Sprungziel einer Überschrift wie bei GitHub, damit dieselben Verweise dort und auf der Paketseite gehen."""
    return re.sub(r'[^\w\- ]', '', titel.strip().lower()).replace(' ', trenner)


def verweis_ziel(ziel: str, ordner: Path) -> str:
    """Ein Verweis aus der README eines Pakets, von dessen Seite aus gesehen (#409): Eine andere README führt zur Seite
    des Pakets, alles andere aus dem Repository zu GitHub – im Katalog liegen diese Dateien nicht."""
    if re.match(r'^([a-z][a-z0-9+.-]*:|#|//)', ziel, re.I):
        return ziel
    weg, _, sprung = ziel.partition('#')
    sprung = f'#{sprung}' if sprung else ''
    pfad = (ordner / weg).resolve()
    if not pfad.exists() and pfad.parent == WURZEL / 'pakete':
        # Zusatzpakete hießen früher mit Unterstrich (texterkennung_fra, heute texterkennung.fra). Alte Einträge in
        # Changelogs bleiben, wie sie sind: Eine Änderung am Paket bräuchte eine neue Version.
        pfad = pfad.with_name(pfad.name.replace('_', '.', 1))
    if not pfad.is_relative_to(WURZEL) or not pfad.exists():
        raise SystemExit(f'pakete/{ordner.name}: Der Verweis „{ziel}“ führt ins Leere.')
    paket = pfad.parent if pfad.name == 'README.md' else pfad
    if paket.parent == WURZEL / 'pakete' and paket.is_dir():
        return (sprung or './') if paket == ordner else f'../{paket.name}/{sprung}'
    art = 'tree' if pfad.is_dir() else 'blob'
    return f'{REGISTRY}/{art}/main/{quote(pfad.relative_to(WURZEL).as_posix())}{sprung}'


def md(text: str, ordner: Path | None = None, spruenge: bool = False) -> str:
    """Markdown ohne die eigene Hauptüberschrift; Überschriften eine Ebene tiefer (die Seite hat schon h1/h2).
    Mit `ordner` werden Verweise relativ zu diesem Paketordner umgeschrieben, `spruenge` gibt Überschriften ein Ziel."""
    text = re.sub(r'\A\s*# [^\n]*\n', '', text)
    text = re.sub(r'^(#{1,5}) ', r'#\1 ', text, flags=re.M)
    erweiterungen = ['tables', 'fenced_code'] + ([TocExtension(slugify=anker)] if spruenge else [])
    fertig = markdown.markdown(text, extensions=erweiterungen, output_format='html')
    if ordner is None:
        return fertig
    return re.sub(r'(<a [^>]*?href=")([^"]*)(")', lambda m: m.group(1) + e(verweis_ziel(html.unescape(m.group(2)), ordner)) + m.group(3), fertig)


# Feste Texte der Übersicht und des Seitenrahmens, je Sprache an einer Stelle (#54). Werte mit HTML sind als
# solches markiert (*_html); alle anderen werden beim Einsetzen maskiert. Deutsch ist führend.
REGISTRY = 'https://github.com/motom001/dms-registry'
# Sprachpakete (Ablago #731, Registry #116): wie man eine Übersetzung verbessert, und die Sprachen mit Namen.
MITMACHEN_SPRACHE = 'https://help.ablago.app/entwickler/aktuell/pakete/#eine-sprache-beitragen'
SPRACHNAMEN = {'fr': 'Französisch', 'nl': 'Niederländisch', 'es': 'Spanisch', 'it': 'Italienisch', 'tr': 'Türkisch', 'pl': 'Polnisch',
               'pt': 'Portugiesisch', 'pt-BR': 'Portugiesisch (Brasilien)', 'da': 'Dänisch', 'sv': 'Schwedisch', 'cs': 'Tschechisch',
               'uk': 'Ukrainisch', 'ru': 'Russisch', 'ar': 'Arabisch', 'el': 'Griechisch', 'hu': 'Ungarisch', 'ro': 'Rumänisch'}


def sprach_hinweis(p: dict) -> str:
    """„Maschinell übersetzt – Verbesserungen willkommen“ mit Link bzw. „Geprüft von …“ (Ablago #731) – wie in Ablago."""
    s = p['versionen'][0].get('sprache') or {}
    if s.get('geprueft_von'):
        return f'<p class="hinweis">Geprüft von {e(s["geprueft_von"])}. Verbesserungen sind trotzdem willkommen: <a href="{e(uebersetzung_melden(p))}">Übersetzung verbessern</a>.</p>'
    if s.get('maschinell'):
        return (f'<p class="hinweis"><strong>Maschinell übersetzt</strong> – <a href="{e(MITMACHEN_SPRACHE)}">Verbesserungen willkommen</a>. '
                f'Einen falschen Text meldest du mit <a href="{e(uebersetzung_melden(p))}">Übersetzung verbessern</a> (auf GitHub).</p>')
    return ''


def uebersetzung_melden(p: dict) -> str:
    return f'{REGISTRY}/issues/new?template=uebersetzung.yml&title={quote("[" + p["name"] + "] ")}'
SPRACHEN = {'de': '', 'en': 'en/'}  # Sprache → Ordner ihrer Übersicht (relativ zur Wurzel der Webseite)
TEXTE = {
    'de': {
        'name': 'Deutsch',
        'marke': 'Ablago – Paketkatalog',
        'beschreibung': 'Pakete für Ablago: fertige Mappentypen und Ansichten',
        'ohne_internet': 'Pakete herunterladen',
        'registry': 'Registry',
        'registry_url': REGISTRY,
        'dms_adresse': 'Ablago-Adresse',
        'dialog_titel': 'Adresse deines Ablago',
        'dialog_html': 'Zum Beispiel <code>https://dms.example.org</code> oder <code>http://192.168.1.20:3000</code>. Die Adresse bleibt nur in diesem Browser; die Seite sendet nichts an dein Ablago.',
        'dialog_fehler': 'Bitte eine Adresse mit http:// oder https:// angeben.',
        'speichern': 'Speichern und öffnen',
        'abbrechen': 'Abbrechen',
        'regeln': 'Regeln für Pakete',
        'regeln_url': f'{REGISTRY}/blob/main/REGELN.md',
        'symbole': 'Symbole: Lucide (ISC-Lizenz)',
        'zusammenhaenge': 'Wie alles zusammenhängt',
        'titel': 'Pakete für Ablago',
        'ansichten': 'Katalog ansehen als',
        'universum': 'Ablago-Universum',
        'universum_text': 'Alle Mappentypen ansehen und die eigenen Pakete zusammenstellen, ohne etwas zu installieren',
        'universum_ohne_js_html': 'Das Universum entsteht in deinem Browser und braucht JavaScript. Als Text findest du alle Mappentypen unter <a href="{vor}zusammenhaenge/">Wie alles zusammenhängt</a>.',
        'einleitung_html': 'Auto, Wohnung, Verträge oder Rechnungen: Such dir aus, was zu dir passt. Jedes Paket bringt deinem <a href="https://ablago.app/">Ablago</a> bei, was es über diese Unterlagen wissen muss. Alle sind kostenlos, und du kannst sie jederzeit wieder entfernen.',
        'hinweis_html': '',
        'suche': 'Paket suchen …',
        'mehr_filter': 'Mehr Filter',
        'suche_label': 'Pakete durchsuchen',
        'art': 'Paketart',
        'alle': 'Alle Paketarten',
        'anfang': 'Für den Anfang',
        'anfang_text': 'Diese Pakete braucht fast jeder – den Rest findest du darunter.',
        'alle_pakete': 'Alle Pakete',
        'weitere_pakete': 'Weitere Pakete',
        'alle_pakete_text': 'Sprachen und Ergänzungen (z. B. weitere Sprachen der Texterkennung) findest du über die Suche, den Filter „Paketart“ und auf der Seite ihres Hauptpakets.',
        'ansicht': 'Ansicht',
        'kacheln': 'Kacheln',
        'liste': 'Liste',
        'mit_automatisierungen': 'mit Automatisierungen',
        'mit_aktionen': 'mit Aktionen',
        'mit_rundgang': 'mit Rundgang',
        'kachel_maschinell': 'maschinell übersetzt',
        'kachel_verwaist': 'verwaist',
        'kachel_fremd': 'von {wer}',
        'kachel_tests_rot': 'Tests rot',
        'keine': 'Kein Paket gefunden.',
        'kategorie': 'Kategorie',
        'alle_kategorien': 'Alle Kategorien',
        'autor': 'Autor',
        'alle_autoren': 'Alle Autoren',
        'dms_version': 'Deine Ablago-Version',
        'dms_version_platzhalter': 'z. B. 0.144.2',
        'dms_version_hilfe': 'Steht in Ablago unter „Über Ablago“. Bleibt nur in diesem Browser.',
        'nur_passend': 'Nur Pakete, die zu meinem Ablago passen',
        'nur_lokal': 'Nur Pakete, die alles lokal machen',
        'stand': 'Stand',
        'anzahl': ('Paket', 'Pakete'),
        'datum': '%d.%m.%Y',
    },
    'en': {
        'name': 'English',
        'marke': 'Ablago – package catalogue',
        'beschreibung': 'Packages for Ablago: ready-made folder types and views',
        'ohne_internet': 'Download packages',
        'registry': 'Registry',
        'registry_url': f'{REGISTRY}/blob/main/README.en.md',
        'dms_adresse': 'Ablago address',
        'dialog_titel': 'Address of your Ablago',
        'dialog_html': 'For example <code>https://dms.example.com</code> or <code>http://192.168.1.20:3000</code>. The address stays in this browser only; this page sends nothing to your Ablago.',
        'dialog_fehler': 'Please enter an address starting with http:// or https://.',
        'speichern': 'Save and open',
        'abbrechen': 'Cancel',
        'regeln': 'Rules for packages',
        'regeln_url': f'{REGISTRY}/blob/main/REGELN.en.md',
        'symbole': 'Icons: Lucide (ISC licence)',
        'zusammenhaenge': 'How it all fits together (German)',
        'titel': 'Packages for Ablago',
        'ansichten': 'View the catalogue as',
        'universum': 'Ablago universe',
        'universum_text': 'Look at all folder types and put your packages together, without installing anything',
        'universum_ohne_js_html': 'The universe is built in your browser and needs JavaScript. All folder types are listed as text (in German) under <a href="{vor}zusammenhaenge/">Wie alles zusammenhängt</a>.',
        'einleitung_html': 'Car, home, contracts or invoices: pick what fits you. Each package teaches your <a href="https://ablago.app/en/">Ablago</a> what it needs to know about these documents. All of them are free, and you can remove them at any time.',
        'hinweis_html': '<strong>Note:</strong> Package names and descriptions come from the packages themselves and are in German for now, as are the package pages (multilingual package content will follow). Where the German and English wording differ, the German one applies.',
        'suche': 'Search packages …',
        'mehr_filter': 'More filters',
        'suche_label': 'Search packages',
        'art': 'Package type',
        'alle': 'All package types',
        'anfang': 'To get started',
        'anfang_text': 'Almost everyone needs these packages – you’ll find the rest below.',
        'alle_pakete': 'All packages',
        'weitere_pakete': 'More packages',
        'alle_pakete_text': 'Languages and add-ons (e.g. more languages for text recognition) can be found via search, the “Package type” filter and on the page of their main package.',
        'ansicht': 'View',
        'kacheln': 'Tiles',
        'liste': 'List',
        'mit_automatisierungen': 'with automations',
        'mit_aktionen': 'with actions',
        'mit_rundgang': 'with a tour',
        'kachel_maschinell': 'machine-translated',
        'kachel_verwaist': 'orphaned',
        'kachel_fremd': 'by {wer}',
        'kachel_tests_rot': 'tests failing',
        'keine': 'No package found.',
        'kategorie': 'Category',
        'alle_kategorien': 'All categories',
        'autor': 'Author',
        'alle_autoren': 'All authors',
        'dms_version': 'Your Ablago version',
        'dms_version_platzhalter': 'e.g. 0.144.2',
        'dms_version_hilfe': 'Shown in Ablago under “About Ablago”. Stays in this browser only.',
        'nur_passend': 'Only packages that fit my Ablago',
        'nur_lokal': 'Only packages that work fully locally',
        'stand': 'As of',
        'anzahl': ('package', 'packages'),
        'datum': '%Y-%m-%d',
    },
}


def datum(iso: str, sprache: str = 'de') -> str:
    try:
        return datetime.fromisoformat(iso.replace('Z', '+00:00')).strftime(TEXTE[sprache]['datum'])
    except ValueError:
        return iso


# Gemeinsamer Kopf und Fuß aller Ablago-Seiten; geschrieben von motom001/dms-website (werkzeuge/rahmen.py), dort ändern.
RAHMEN = {x.name: x.read_text(encoding='utf-8') for x in (Path(__file__).parent / 'rahmen').iterdir()}


def kopf_fuss(teil: str, sprache: str, vor: str, zusatz: str = '', pfad: str = '') -> str:
    """Kopf oder Fuß in der Sprache der Seite. Der Sprachschalter führt zu den Übersichten, außer die Seite gibt es in
    allen SPRACHEN (pfad: ihr Ordner unter dem der Sprache)."""
    text = RAHMEN[f'{teil}.{sprache}.html']
    for s, o in SPRACHEN.items():
        text = text.replace('{{' + s.upper() + '}}', f'{vor}{o}{pfad}index.html')
    return text.replace('{{ZUSATZ}}', zusatz).rstrip()


def mit_unterpunkten(kopf: str, aktiv: str, sprache: str, vor: str, hier: bool) -> str:
    """Hängt an den aktuellen Eintrag der Kopfzeile („Katalog“) seine Unterpunkte: alle Pakete oder das Universum.
    aktiv: „pakete“, „universum“ oder leer; hier: Der aktive Punkt ist diese Seite selbst, sonst liegt sie darunter.
    Geht mit jedem Eintrag und zwei bis drei Unterpunkten; gestaltet unter „.ar-unter“ in STIL."""
    t, zu = TEXTE[sprache], vor + SPRACHEN[sprache]
    punkte = (('pakete', f'{zu}index.html', t['alle_pakete']), ('universum', f'{zu}universum/index.html', t['universum']))
    stand = f' aria-current="{"page" if hier else "true"}"'
    links = ''.join(f'<li><a href="{url}"{stand if k == aktiv else ""}>{e(name)}</a></li>' for k, url, name in punkte)
    kopf, n = re.subn(r'(<li)(><a [^>]*aria-current="true"[^>]*>[^<]*</a>)(</li>)',
                      lambda m: f'{m[1]} class="ar-ober"{m[2]}<ul class="ar-unter" aria-label="{e(t["ansichten"])}">{links}</ul>{m[3]}', kopf, count=1)
    if n != 1:
        raise ValueError('Kein aktueller Eintrag in der Kopfzeile (werkzeuge/rahmen), Unterpunkte finden keinen Platz')
    return kopf.replace('class="ar-kopf', 'class="ar-kopf ar-mit-unter', 1)


def seite(titel: str, inhalt: str, tiefe: int, beschreibung: str = '', sprache: str = 'de', umschalter: bool = False, skripte: tuple[str, ...] = (), pfad: str = '', ansicht: str = '') -> str:
    """Seitenrahmen. Mit umschalter=True gibt es die Seite in allen SPRACHEN; pfad ist ihr Ordner (leer: die Übersicht).
    ansicht: Unterpunkt des Katalogs in der Kopfzeile („pakete“, auch für alles darunter, oder „universum“), leer für Seiten daneben."""
    vor = '../' * tiefe
    t = TEXTE[sprache]
    kopf = mit_unterpunkten(kopf_fuss('kopf', sprache, vor, pfad=pfad), ansicht, sprache, vor, hier=umschalter)
    alternativ = ''
    if umschalter:
        alternativ = ''.join(f'\n  <link rel="alternate" hreflang="{s}" href="{vor}{o}{pfad}index.html">' for s, o in SPRACHEN.items())
    regeln = (f'<p><a href="{t["regeln_url"]}">{e(t["regeln"])}</a> · <a href="{vor}zusammenhaenge/">{e(t["zusammenhaenge"])}</a> · <a href="{vor}{SPRACHEN[sprache]}leistungen/">{e(taetigkeiten.T[sprache]["uebersicht"])}</a> · '
              f'<a href="{vor}katalog.json">katalog.json</a> · <a href="{REGISTRY}/blob/main/werkzeuge/symbole/LICENSE">{e(t["symbole"])}</a></p>')
    mehr = ''.join(f'\n  <script src="{vor}{x}?v={STAND}" defer></script>' for x in skripte)
    return f'''<!doctype html>
<html lang="{sprache}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(titel)}</title>
  <meta name="description" content="{e(beschreibung or t['beschreibung'])}">{alternativ}
  <link rel="icon" href="{vor}favicon.svg" type="image/svg+xml">
  <link rel="icon" href="{vor}favicon.ico" sizes="48x48">
  <link rel="apple-touch-icon" href="{vor}apple-touch-icon.png">
  <link rel="stylesheet" href="{vor}rahmen.css?v={STAND}">
  <link rel="stylesheet" href="{vor}stil.css?v={STAND}">
  <script src="{vor}dms.js?v={STAND}" defer></script>{mehr}
</head>
<body>
{kopf}
  <main{' class="breit"' if ansicht == 'universum' else ''}>
{inhalt}
  </main>
  <nav class="werkzeugzeile" aria-label="{e(t['marke'])}"><a href="{vor}sammeldatei.html">{e(t['ohne_internet'])}</a><a href="{t['registry_url']}">{e(t['registry'])}</a>
    <button type="button" class="textknopf" data-dms-adresse>{e(t['dms_adresse'])}</button></nav>
  <dialog id="dms-dialog">
    <form method="dialog" class="stapel">
      <h2>{e(t['dialog_titel'])}</h2>
      <p class="leise">{t['dialog_html']}</p>
      <input type="url" id="dms-url" required placeholder="https://…" autocomplete="url">
      <p class="fehler" id="dms-fehler" hidden>{e(t['dialog_fehler'])}</p>
      <div class="knoepfe"><button value="ok" class="knopf primaer">{e(t['speichern'])}</button><button value="abbruch" class="textknopf" formnovalidate>{e(t['abbrechen'])}</button></div>
    </form>
  </dialog>
{kopf_fuss('fuss', sprache, vor, regeln, pfad)}
</body>
</html>
'''


def lies_yaml(ordner: Path, rel: str | None):
    if not rel or not (ordner / rel).exists():
        return []
    return yaml.safe_load((ordner / rel).read_text(encoding='utf-8')) or []


def symbol(p: dict, klasse: str = '') -> str:
    """Symbol eines Pakets (#98): Lucide-SVG direkt in der Seite, bei Zusatzsprachen mit Kürzel; ohne Symbol der Anfangsbuchstabe."""
    svg = symbol_svg(p['symbol']) if p.get('symbol') else None
    klassen = ' '.join(['symbol', *([klasse] if klasse else [])])
    if not svg:
        return f'<span class="{klassen}" aria-hidden="true">{e(p["name"][:1].upper())}</span>'
    kuerzel = f'<span class="kuerzel">{e(p["kuerzel"])}</span>' if p.get('kuerzel') else ''
    return f'<span class="{klassen} bild" aria-hidden="true">{svg}{kuerzel}</span>'


# Paketarten (REGELN.md, „Paketarten“, Registry #157): nicht im Manifest, aus dem Inhalt abgeleitet. Reihenfolge = Filter.
ARTEN = {
    'grundlagen': {'de': 'Grundlagen', 'en': 'Basics'},
    'vorlagen': {'de': 'Mappentypen und Ansichten', 'en': 'Folder types and views'},
    'funktionen': {'de': 'Funktionen', 'en': 'Functions'},
    'automatisierungen': {'de': 'Automatisierungen', 'en': 'Automations'},
    'ergaenzungen': {'de': 'Ergänzungen', 'en': 'Add-ons'},
    'sprachen': {'de': 'Sprachen', 'en': 'Languages'},
    'mitgeliefert': {'de': 'Mitgeliefert', 'en': 'Built in'},  # nur der Eintrag „Ablago“ (#381), kein Paket
}
# Nicht in der ersten Übersicht (#165): nur über Suche, Filter und die Seite des Hauptpakets.
ARTEN_VERSTECKT = {'ergaenzungen', 'sprachen'}


def paketart(p: dict) -> str:
    v = p['versionen'][0]
    m = manifest(p['id'])
    if v.get('sprache') or isinstance(m.get('sprache'), dict):
        return 'sprachen'
    if v.get('ergaenzt'):
        return 'ergaenzungen'
    if p['id'] == 'basis':
        return 'grundlagen'
    if v['inhalt']['mappentypen']:
        return 'vorlagen'
    if not v['code'] and (m.get('inhalt') or {}).get('automatisierungen'):
        return 'automatisierungen'
    return 'funktionen'


def empfohlen(pakete: list) -> list:
    """„Für den Anfang“ (#165) aus werkzeuge/empfohlen.yaml, nur Pakete, die es im Katalog gibt."""
    pfad = Path(__file__).parent / 'empfohlen.yaml'
    ids = (yaml.safe_load(pfad.read_text(encoding='utf-8')) or []) if pfad.exists() else []
    nach_id = {p['id']: p for p in pakete}
    return [nach_id[i] for i in ids if i in nach_id]


def ein_satz(text: str) -> str:
    """Der erste Satz der Beschreibung (#165) – kleine Kacheln zeigen nur ihn."""
    # Nach einer Abkürzung („Art. 15“, „z. B. Strom“) und vor einem kleinen Buchstaben geht der Satz weiter (#409).
    m = re.match(r'(.+?(?<!\bArt)(?<!\bAbs)(?<!\bNr)(?<!\b\w)[.!?])(\s+(?=[^a-zäöüß])|$)', text.strip(), re.S)
    return m.group(1) if m else text.strip()


def kennzeichen(p: dict, sprache: str) -> list[str]:
    """Kleine Angaben auf der Kachel (#165): bringt das Paket Automatisierungen, Aktionen oder Rundgänge mit?"""
    m = manifest(p['id'])
    t = TEXTE[sprache]
    inhalt, code = m.get('inhalt') or {}, m.get('code') or {}
    return [x for x, da in ((t['mit_automatisierungen'], inhalt.get('automatisierungen')), (t['mit_aktionen'], code.get('aktionen')),
                            (t['mit_rundgang'], inhalt.get('rundgaenge'))) if da]


def kachel(p: dict, sprache: str = 'de', vor: str | None = None) -> str:
    v = p['versionen'][0]
    art = paketart(p)
    suche = ' '.join([p['id'], p['name'], p['beschreibung'], p['autor']['name']]).lower()
    if vor is None:
        vor = '../' * SPRACHEN[sprache].count('/')
    # Pakettexte sind deutsch – auch auf der englischen Übersicht als lang="de" ausgezeichnet (Vorlesen, Silbentrennung).
    de = '' if sprache == 'de' else ' lang="de"'
    marken = kennzeichen(p, sprache)
    # Sprachpaket (Ablago #731): maschinell übersetzt schon in der Übersicht erkennbar.
    if (v.get('sprache') or {}).get('maschinell'):
        marken.append(TEXTE[sprache]['kachel_maschinell'])
    # Plaketten (#24): auf der Kachel nur, was warnt – alles andere steht auf der Paketseite.
    pl = p.get('plaketten') or {}
    if pl.get('pflege') == 'verwaist':
        marken.append(TEXTE[sprache]['kachel_verwaist'])
    if pl.get('tests') == 'rot':
        marken.append(TEXTE[sprache]['kachel_tests_rot'])
    # Nicht vom Ablago-Projekt (#421): schon in der Übersicht erkennbar.
    if p.get('herausgeber') and not vom_projekt(p['herausgeber']):
        marken.append(TEXTE[sprache]['kachel_fremd'].format(wer=p['herausgeber']))
    unter = f'\n        <span class="unter">{" · ".join(e(x) for x in marken)}</span>' if marken else ''
    netz = netz_art(p['id'])
    kats = p.get('kategorien') or []
    versteckt = ' data-versteckt="1"' if art in ARTEN_VERSTECKT else ''
    return f'''      <a class="kachel" href="{vor}paket/{e(p['id'])}/" data-art="{art}"{versteckt} data-suche="{e(suche)}" data-kategorien="{e(' '.join(kats))}" data-autor="{e(p['autor']['github'])}" data-netz="{netz}" data-versionen="{e(versionen_daten(p))}" title="{e(p['beschreibung'])}"{de}>
        {symbol(p)}
        <span class="name">{e(p['name'])}</span>
        <span class="text">{e(ein_satz(p['beschreibung']))}</span>{unter}
        <span class="passt-marke" hidden></span>
      </a>'''


def versionen_daten(p: dict) -> str:
    """Versionen mit nötiger Ablago-Version für den Filter „passt zu meinem Ablago“ (#84), neueste zuerst."""
    return json.dumps([[x['version'], x['dms']] for x in p['versionen']], separators=(',', ':'))


def uebersicht(katalog: dict, pakete: list, sprache: str) -> str:
    """Startseite (Übersicht) in einer Sprache; Texte aus TEXTE."""
    t = TEXTE[sprache]
    erste = empfohlen(pakete)
    # Unter „Weitere Pakete“ stehen die aus „Für den Anfang“ nur, wenn gesucht oder gefiltert wird (data-anfang).
    kacheln = '\n'.join(kachel(p, sprache).replace(' data-art=', ' data-anfang="1" data-art=', 1) if p in erste else kachel(p, sprache) for p in pakete)
    kacheln += '\n' + taetigkeiten.kachel(sprache, '../' * SPRACHEN[sprache].count('/'))
    anfang = '\n'.join(kachel(p, sprache) for p in erste)
    arten = {'mitgeliefert': 1}
    for p in pakete:
        arten[paketart(p)] = arten.get(paketart(p), 0) + 1
    art_opt = ''.join(f'<option value="{k}">{e(ARTEN[k][sprache])} ({arten[k]})</option>' for k in ARTEN if arten.get(k))
    zahl = {k: sum(1 for p in pakete if k in (p.get('kategorien') or [])) for k in KATEGORIEN}
    kat_opt = ''.join(f'<option value="{e(k)}">{e(KATEGORIEN[k][sprache])} ({zahl[k]})</option>' for k in KATEGORIEN if zahl[k])
    autoren = sorted({(p['autor']['github'], p['autor']['name']) for p in pakete}, key=lambda a: a[1].lower())
    autor_opt = ''.join(f'<option value="{e(g)}">{e(n)}</option>' for g, n in autoren)
    hinweis = f'\n    <p class="hinweis">{t["hinweis_html"]}</p>' if t['hinweis_html'] else ''
    inhalt = f'''    <h1>{e(t['titel'])}</h1>
    <p class="leise">{t['einleitung_html']}</p>{hinweis}
    <div class="werkzeuge">
      <input type="search" id="suche" placeholder="{e(t['suche'])}" aria-label="{e(t['suche_label'])}">
      <select id="kategorie" aria-label="{e(t['kategorie'])}"><option value="">{e(t['alle_kategorien'])}</option>{kat_opt}</select>
      <span class="ansicht" role="group" aria-label="{e(t['ansicht'])}"><button type="button" class="umschalter" data-ansicht="kacheln" aria-pressed="true">{e(t['kacheln'])}</button><button type="button" class="umschalter" data-ansicht="liste" aria-pressed="false">{e(t['liste'])}</button></span>
    </div>
    <details class="mehr-filter" id="mehr-filter">
      <summary>{e(t['mehr_filter'])}</summary>
      <div class="werkzeuge">
        <select id="autor" aria-label="{e(t['autor'])}"><option value="">{e(t['alle_autoren'])}</option>{autor_opt}</select>
        <select id="art" aria-label="{e(t['art'])}"><option value="">{e(t['alle'])}</option>{art_opt}</select>
      </div>
      <label class="haken"><input type="checkbox" id="nur-lokal"> {e(t['nur_lokal'])}</label>
      <div class="dmsversion">
        <label for="dms-version">{e(t['dms_version'])}</label>
        <input id="dms-version" inputmode="decimal" autocomplete="off" placeholder="{e(t['dms_version_platzhalter'])}" aria-describedby="dms-version-hilfe">
        <label class="haken"><input type="checkbox" id="nur-passend" disabled> {e(t['nur_passend'])}</label>
        <span id="dms-version-hilfe" class="leise klein">{e(t['dms_version_hilfe'])}</span>
      </div>
    </details>
    <section id="anfang" class="gruppe"{' hidden' if not anfang else ''}>
      <h2>{e(t['anfang'])}</h2>
      <p class="leise klein">{e(t['anfang_text'])}</p>
      <div class="kacheln">
{anfang}
      </div>
    </section>
    <section class="gruppe">
      <h2 id="alle-titel" data-alle="{e(t['alle_pakete'])}" data-weitere="{e(t['weitere_pakete'])}">{e(t['weitere_pakete'] if erste else t['alle_pakete'])}</h2>
      <p id="alle-text" class="leise klein">{e(t['alle_pakete_text'])}</p>
      <div class="kacheln" id="alle">
{kacheln}
      </div>
    </section>
    <p id="keine" class="leerhinweis" {'hidden' if pakete else ''}>{e(t['keine'])}</p>
    <p class="leise">{e(t['stand'])}: {datum(katalog.get('erstellt', ''), sprache)} · {len(pakete)} {e(t['anzahl'][0 if len(pakete) == 1 else 1])}</p>
'''
    return seite(t['marke'], inhalt, SPRACHEN[sprache].count('/'), sprache=sprache, umschalter=True, ansicht='pakete')


def universumseite(sprache: str) -> str:
    """„Ablago-Universum“: Das Skript baut die Fläche in #universum auf; ohne JavaScript bleibt der Weg zur Textfassung."""
    t = TEXTE[sprache]
    tiefe = SPRACHEN[sprache].count('/') + 1
    vor = '../' * tiefe
    inhalt = f'''    <div id="universum" data-wurzel="{vor}" data-stil="{vor}universum.css?v={STAND}"><h1>{e(t['universum'])}</h1></div>
    <noscript><p class="hinweis">{t['universum_ohne_js_html'].format(vor=vor)}</p></noscript>'''
    return seite(f"{t['universum']} – {t['titel']}", inhalt, tiefe, t['universum_text'], sprache=sprache, umschalter=True,
                 skripte=('universum-daten.js', 'universum.js'), pfad='universum/', ansicht='universum')


# Wie im DMS (shared/src/pakete.ts, #449): dieselben Formulierungen in der Rechte-Vorschau vor der Installation.
HANDBUCH_PAKETE = 'https://help.ablago.app/admin/aktuell/pakete/'
DMS_TYPEN = {'dms:ablageort': 'Ablageort', 'dms:rolle': 'Rolle', 'dms:post': 'Post'}
EREIGNISSE = {
    'post.angelegt': ('Neue Post ist angelegt', 'ereignis-post-angelegt'),
    'dokument.hochgeladen': ('Ein Dokument wurde hochgeladen', 'ereignis-dokument-hochgeladen'),
    'texterkennung.fertig': ('Die Texterkennung eines Dokuments ist fertig', 'ereignis-texterkennung-fertig'),
    'volltext.fertig': ('Der Volltext eines Dokuments ist da', 'ereignis-volltext-fertig'),
    'paket.einstellungen_geaendert': ('Die Einstellungen des Pakets wurden geändert', 'ereignis-einstellungen-geandert'),
    # DMS #577, ab 0.137.0
    'datei.umwandeln': ('Eine Datei soll umgewandelt werden (Dateitypen, die Ablago nicht selbst liest)', 'ereignis-datei-umwandeln'),
    # DMS #585, ab 0.142.0
    'sicherung.fertig': ('Eine Sicherung ist fertig (verschlüsselt) und kann außer Haus kopiert werden', 'ereignis-sicherung-fertig'),
    # DMS #614, ab 0.145.0
    'datei.volltext': ('Eine Datei braucht ihren Volltext (Dateitypen, die Ablago nicht selbst liest)', 'ereignis-datei-volltext'),
    # DMS #631, ab 0.149.0
    'datei.archivfassung': ('Ein Dokument mit fertigem Volltext braucht seine Archivfassung (PDF/A)', 'ereignis-datei-archivfassung'),
    # DMS #670, ab 0.153.0 – nur zu den Typen aus code.mappentypen
    'mappe.angelegt': ('Eine Mappe ist angelegt', 'ereignis-mappe'),
    'mappe.geaendert': ('Eine Mappe ist gespeichert und dabei geändert', 'ereignis-mappe'),
    'mappe.geloescht': ('Eine Mappe ist gelöscht (Papierkorb)', 'ereignis-mappe'),
    'mappe.wiederhergestellt': ('Eine Mappe ist wiederhergestellt', 'ereignis-mappe'),
    'frist.erreicht': ('Eine Frist ist erreicht (Erinnerung bzw. Tag selbst)', 'ereignis-frist-erreicht'),
}
DOKUMENT_RECHTE = {'lesen': 'Dokumente lesen', 'schreiben': 'Dokumente lesen und Volltext schreiben'}
SCHNITTSTELLEN = {
    'dms:vektoren': ('Vektoren zu Dokumenten speichern und ähnliche Dokumente finden (dms:vektoren)', 'recht-vektoren', 'Vektoren zu Dokumenten'),
    # DMS #444, ab 0.124.0
    'dms:antworten': ('Fragen an die Ablage beantworten („Frag deine Ablage“) – nur aus Ausschnitten, die Ablago mitgibt (dms:antworten)', 'recht-antworten', 'Fragen an die Ablage beantworten'),
    # DMS #511, ab 0.125.0
    'dms:erkennen': ('Felder aus Dokumenten vorschlagen („Aus Dokument ausfüllen“) – nur aus dem Text, den Ablago mitgibt (dms:erkennen)', 'recht-erkennen', 'Felder aus Dokumenten vorschlagen'),
    # DMS #458, ab 0.133.0
    'dms:texterkennung': ('Texterkennung für Scans und Bilder übernehmen – Ablago meldet Dokumente ohne Text und zeigt „wartet auf Texterkennung“, bis das Paket den Volltext schreibt (dms:texterkennung)', 'recht-texterkennung', 'Texterkennung übernehmen'),
    # DMS #577, ab 0.137.0 – dahinter die Dateitypen aus code.umwandeln
    'dms:umwandeln': ('Dateien umwandeln, die Ablago nicht selbst lesen kann – das Paket liest die Originaldatei und liefert eine Fassung (PDF, PNG oder JPEG) für Vorschaubild und Volltext; das Original bleibt unverändert (dms:umwandeln)', 'recht-umwandeln', 'Dateien umwandeln'),
    # DMS #585, ab 0.142.0
    'dms:sicherung-lesen': ('Die verschlüsselte Sicherung lesen, um sie außer Haus zu kopieren – kann sie nicht öffnen (kein Schlüssel, keine Inhalte) (dms:sicherung-lesen)', 'recht-sicherung-lesen', 'Sicherung lesen'),
    # DMS #976, ab 0.290.0 – nur zusammen mit dms:sicherung-lesen
    'dms:sicherung-holen': ('Sicherungen am Ziel auflisten und verschlüsselt zurückliefern – nur was Ablago anfordert (dms:sicherung-holen)', 'recht-sicherung-lesen', 'Sicherung lesen'),
    # DMS #614, ab 0.145.0 – dahinter die Dateitypen aus code.volltext
    'dms:volltext': ('Volltext für Dateien liefern, die Ablago nicht selbst lesen kann – das Paket liest die Datei und schreibt nur ihren Volltext; Dokumente ändern, ersetzen oder löschen kann es nicht (dms:volltext)', 'recht-volltext', 'Volltext liefern'),
    # DMS #631, ab 0.149.0 – dahinter die Dateitypen aus code.archivfassung.typen
    # DMS #939, ab 0.226.0
    'dms:klassifizieren': ('Mappentyp vorschlagen („Wohin gehört das?“) – nur aus dem Anfang des Dokuments und der Liste der Mappentypen, die Ablago mitgibt (dms:klassifizieren)', 'recht-klassifizieren', 'Mappentyp vorschlagen'),
    # DMS #732, ab 0.204.0
    'dms:uebersetzen': ('Inhalte übersetzen – auf Knopfdruck bekommt das Paket einen einzelnen Text (Feld, Notiz oder Volltext), den die Person lesen darf, und gibt die Übersetzung zurück; ändern oder speichern kann es nichts (dms:uebersetzen)', 'recht-uebersetzen', 'Inhalte übersetzen'),
    # DMS #997, ab 0.255.0
    'dms:leerseiten': ('Markiert leere Seiten in neuer Post – löscht nichts; weggelassen werden sie erst, wenn jemand die Post in eine Mappe übernimmt (dms:leerseiten)', 'recht-leerseiten', 'Leerseiten markieren'),
    # DMS #998, ab 0.264.0
    'dms:anlagen': ('Legt beim Teilen einer Post Anlagen an – nur in den Posts, die dabei entstehen, an deren Dokument (z. B. für ein Trennblatt mit zweitem Barcode) (dms:anlagen)', 'recht-anlagen', 'Anlagen beim Teilen anlegen'),
    # DMS #1034, ab 0.231.0
    'dms:hinweise': ('Setzt Hinweise an Mappen, die es schreiben darf (z. B. „Die Positionen ergeben 118,40 €“) – nur Text, immer mit dem Namen des Pakets; Speichern hindern sie nie (dms:hinweise)', 'recht-hinweise', 'Hinweise an Mappen setzen'),
    'dms:archivfassung': ('Archivfassung (PDF/A) ablegen – das Paket liest Dokumente mit ihrem Volltext und den Wortpositionen und legt daneben ein durchsuchbares PDF/A ab; das Original bleibt unverändert, ändern, ersetzen oder löschen kann es nichts (dms:archivfassung)', 'recht-archivfassung', 'Archivfassung ablegen'),
}
# Kurze Namen der Dateitypen hinter dms:umwandeln, dms:volltext und dms:archivfassung (wie DATEITYP_NAMEN im DMS,
# shared/src/dateiumwandlung.ts).
DATEITYP_NAMEN = {
    'application/pdf': 'PDF', 'image/jpeg': 'JPEG', 'image/png': 'PNG',
    'image/tiff': 'TIFF', 'image/webp': 'WebP', 'image/gif': 'GIF', 'image/bmp': 'BMP', 'image/heic': 'HEIC', 'image/heif': 'HEIF', 'image/avif': 'AVIF',
    'application/msword': 'Word', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'Word',
    'application/vnd.ms-excel': 'Excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'Excel',
    'application/vnd.ms-powerpoint': 'PowerPoint', 'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'PowerPoint',
    'application/vnd.oasis.opendocument.text': 'OpenDocument-Text', 'application/vnd.oasis.opendocument.spreadsheet': 'OpenDocument-Tabelle',
    'application/vnd.oasis.opendocument.presentation': 'OpenDocument-Präsentation',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.template': 'Word', 'application/vnd.ms-word.document.macroenabled.12': 'Word',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.template': 'Excel', 'application/vnd.ms-excel.sheet.macroenabled.12': 'Excel',
    'application/vnd.openxmlformats-officedocument.presentationml.slideshow': 'PowerPoint', 'application/vnd.ms-powerpoint.presentation.macroenabled.12': 'PowerPoint',
    'message/rfc822': 'E-Mail', 'application/vnd.ms-outlook': 'Outlook-E-Mail', 'application/rtf': 'RTF', 'text/rtf': 'RTF', 'text/plain': 'Text',
}


def adressen(code: dict) -> list[str]:
    """Namen der Einstellungen vom Typ adresse (Dienst-Adresse, DMS #444) in den Abschnitten."""
    return [str(f.get('name') or f.get('schluessel')) for b in code.get('einstellungen') or [] if isinstance(b, dict) and 'liste' not in b
            for f in (b.get('felder') or []) if isinstance(f, dict) and f.get('typ') == 'adresse']


def netz_art(pid: str) -> str:
    """lokal · dienst · internet – automatisch aus dem Manifest (#95), damit es kein Autor falsch angeben kann."""
    try:
        code = manifest(pid).get('code') or {}
    except FileNotFoundError:
        return 'lokal'
    if code.get('netz'):
        return 'internet'
    return 'dienst' if adressen(code) else 'lokal'


def netz_text(netz: list, adresse: list | None = None) -> str:
    """Netzwerkzugriff wie in Ablago (#449, #444), Adressen als Code."""
    einst = [f'der Adresse aus der Einstellung „{e(a)}“ (trägst du ein und bestätigst sie)' for a in adresse or []]
    if not netz and not einst:
        return 'kein Zugriff auf Netzwerk und Internet'
    return 'Zugriff auf Netzwerk/Internet nur zu: ' + ', '.join([f'<code>{e(n)}</code>' for n in netz] + einst)


def hilfe(anker: str, titel: str) -> str:
    """„?“ zur Erklärung im Administratorhandbuch von Ablago."""
    return f' <a class="hilfe" href="{HANDBUCH_PAKETE}#{anker}" title="Erklärung: {e(titel)}" aria-label="Erklärung: {e(titel)} (Administratorhandbuch)">?</a>'


# Haken „Rechte bestätigen“ in der Werkbank (#262, C1; bleibt laut Entscheidung vom 3.12.2026).
RECHTE_BESTAETIGEN = ('<p class="leise klein">Diese Rechte zeigt Ablago vor der Installation; du erlaubst sie mit einem Haken. '
                      'Bei einem Update fragt Ablago nur, wenn sich die Rechte ändern.</p>')


KOSTEN = {'kostenlos': 'kostenlos', 'freikontingent': 'bis zu einer Grenze kostenlos', 'einmalig': 'einmalige Kosten',
          'abo': 'laufende Kosten (Abo)', 'nutzung': 'Kosten je Nutzung'}


LAENDERNAMEN = {'AT': 'Österreich', 'CH': 'Schweiz', 'DE': 'Deutschland', 'LI': 'Liechtenstein', 'LU': 'Luxemburg'}


def laender_text(p: dict) -> str:
    """Für welche Länder das Paket gemacht ist (#423); ein Land ohne Namen hier steht mit seiner Kennung."""
    return ', '.join(LAENDERNAMEN.get(x, x) for x in p.get('laender') or [])


def dienst_text(d: dict) -> str:
    """Anbieter und Kosten des Dienstes hinter der festen Adresse (#420) – dieselben Angaben wie in der Vorschau in Ablago."""
    text = (d.get('kostenText') or {}).get('de')
    daten, server, avv = (d.get('daten') or {}).get('de'), d.get('serverstandort'), d.get('auftragsverarbeitung')
    links = {**d, 'avv': avv if str(avv).startswith('https://') else None}
    zeilen = [f'Anbieter: {e(d["anbieter"])}, Sitz: {e(d["ort"])}',
              *([f'Serverstandort: {"vom Anbieter nicht genannt" if server == "nicht_genannt" else e(server)}'] if server else []),
              *([f'Gesendet wird: {e(daten)}'] if daten else []),
              f'Kosten: {e(", ".join(KOSTEN[k] for k in d["kosten"]))}' + (f' – {e(text)}' if text else ''),
              ' · '.join(f'<a href="{e(links[k])}" rel="noopener noreferrer">{name}</a>' for k, name in
                         (('preise', 'Preise des Anbieters'), ('datenschutz', 'Datenschutzerklärung des Anbieters'),
                          ('impressum', 'Impressum des Anbieters'), ('avv', 'Vertrag zur Auftragsverarbeitung')) if links.get(k))]
    return 'Dienst im Internet (Angaben des Paketautors):<ul>' + ''.join(f'<li>{z}</li>' for z in zeilen) + '</ul>'


def herausgeber_text(wer: str) -> str:
    """Herausgeber auf der Paketseite: Ablago-Projekt oder jemand anderes (#421)."""
    return ('das Ablago-Projekt, geprüft über den signierten Katalog' if vom_projekt(wer) else
            'nicht das Ablago-Projekt; wir haben das Paket vor der Aufnahme nach den Regeln des Katalogs geprüft')


def rechte_text(code: dict, typen: dict | None = None, dienst: dict | None = None) -> str:
    """Rechte und Netzwerkzugriff eines Pakets mit Code – so formuliert wie die Vorschau in Ablago (#449)."""
    typen = typen or {}

    def name(t: str) -> str:
        if t == '*':
            return 'alle Mappentypen'
        if t in DMS_TYPEN:
            return DMS_TYPEN[t]
        if t in typen:
            return e(typen[t])
        return f'<code>{e(t)}</code>'

    r = code.get('rechte') or {}
    schreiben = list(dict.fromkeys(r.get('schreiben') or []))
    lesen = list(dict.fromkeys((r.get('lesen') or []) + schreiben))  # Schreiben setzt Lesen voraus (wie in Ablago).
    zeilen = []
    if lesen:
        zeilen.append('Mappen lesen: ' + ', '.join(name(t) for t in lesen) + hilfe('recht-mappen-lesen', 'Mappen lesen'))
    if schreiben:
        zeilen.append('Mappen anlegen und ändern: ' + ', '.join(name(t) for t in schreiben) + hilfe('recht-mappen-anlegen-und-andern', 'Mappen anlegen und ändern'))
    dok = r.get('dokumente', 'keine')
    if dok in DOKUMENT_RECHTE:
        zeilen.append(DOKUMENT_RECHTE[dok] + hilfe('recht-dokumente', DOKUMENT_RECHTE[dok]))
    for x in r.get('schnittstellen') or []:
        if x in SCHNITTSTELLEN:
            feld = {'dms:umwandeln': 'umwandeln', 'dms:volltext': 'volltext', 'dms:archivfassung': 'archivfassung'}.get(x)
            mimes = code.get(feld) if feld != 'archivfassung' else (code.get('archivfassung') or {}).get('typen')
            typen_ = list(dict.fromkeys(DATEITYP_NAMEN.get(m, m) for m in mimes or [])) if feld else []
            zeilen.append(e(SCHNITTSTELLEN[x][0] + (': ' + ', '.join(typen_) if typen_ else '')) + hilfe(SCHNITTSTELLEN[x][1], SCHNITTSTELLEN[x][2]))
    a = adressen(code)
    zeilen.append(netz_text(code.get('netz') or [], a)
                  + (hilfe('dienst-adresse', 'Dienst-Adresse') if a else hilfe('recht-netzwerk-und-internet', 'Zugriff auf Netzwerk und Internet')))
    if dienst:
        zeilen.append(dienst_text(dienst))
    ereignisse = code.get('ereignisse') or []
    if ereignisse:
        unter = ''.join(
            f'<li>{e(EREIGNISSE[x][0])}{hilfe(EREIGNISSE[x][1], EREIGNISSE[x][0])}</li>' if x in EREIGNISSE else f'<li><code>{e(x)}</code></li>'
            for x in ereignisse)
        zeilen.append(f'Reagiert auf diese Ereignisse:{hilfe("ereignisse", "Ereignisse")}<ul>{unter}</ul>')
    return '<ul class="rechte">' + ''.join(f'<li>{z}</li>' for z in zeilen) + '</ul>'


def manifest(pid: str) -> dict:
    pfad = WURZEL / 'pakete' / pid / 'manifest.yaml'
    return (yaml.safe_load(pfad.read_text(encoding='utf-8')) or {}) if pfad.exists() else {}


def schnittstellen(m: dict) -> set:
    return set(((m.get('code') or {}).get('rechte') or {}).get('schnittstellen') or [])


def beziehungen(p: dict, pakete: list) -> list:
    """„Passt dazu“ (#80) – nur aus Angaben, die es schon gibt: Abhängigkeiten in beide Richtungen und die
    Schnittstellen. Ein Paket mit dms:umwandeln liefert eine Fassung, deren Text bei Scans erst ein Paket mit
    dms:texterkennung liest – das ist die Abgrenzung Bildformate ↔ Texterkennung."""
    nach_id = {x['id']: x for x in pakete}
    eigene = schnittstellen(manifest(p['id']))
    gruppen = []
    gesehen = {p['id']}

    def dazu(titel, ids, hoechstens=None, link=''):
        liste = [nach_id[i] for i in ids if i in nach_id and i not in gesehen]
        liste = liste[:hoechstens] if hoechstens else liste
        gesehen.update(x['id'] for x in liste)
        if liste:
            gruppen.append((titel, liste, link))

    dazu('Braucht', list(p['versionen'][0]['abhaengigkeiten']))
    if 'dms:umwandeln' in eigene:
        dazu('Für durchsuchbaren Text bei Scans zusätzlich', [x['id'] for x in pakete if 'dms:texterkennung' in schnittstellen(manifest(x['id']))])
    # Ergänzungen (motom001/dms#405): je Gruppe eine Überschrift, z. B. „Weitere Sprachen“; der Rest wie bisher.
    ergaenzungen = [x for x in pakete if (x['versionen'][0].get('ergaenzt') or {}).get('paket') == p['id']]
    for gruppe in sorted({(x['versionen'][0]['ergaenzt'].get('gruppe') or 'Ergänzungen') for x in ergaenzungen}):
        dazu(gruppe, [x['id'] for x in ergaenzungen if (x['versionen'][0]['ergaenzt'].get('gruppe') or 'Ergänzungen') == gruppe])
    dazu('Erweiterungen dafür', [x['id'] for x in pakete if p['id'] in x['versionen'][0]['abhaengigkeiten']])
    if 'dms:texterkennung' in eigene:
        dazu('Liest auch Dateien, die diese Pakete umwandeln', [x['id'] for x in pakete if 'dms:umwandeln' in schnittstellen(manifest(x['id']))])
    # Ähnlich = gleiche Kategorie (#84); die Überschrift führt zur gefilterten Liste (wie „Das gefällt dir vielleicht auch ›“).
    kats = p.get('kategorien') or []
    if kats:
        dazu('Ähnliche Pakete', [x['id'] for x in pakete if set(kats) & set(x.get('kategorien') or [])], 3, f'../../?kategorie={quote(kats[0])}')
    else:
        art = p['versionen'][0]['code']
        dazu('Ähnliche Pakete', [x['id'] for x in pakete if x['versionen'][0]['code'] == art], 3)
    g = p['autor']['github']
    dazu(f'Weitere Pakete von {p["autor"]["name"]}', [x['id'] for x in pakete if x['autor']['github'] == g], 3, f'../../autor/{quote(g)}/')
    return gruppen


def mini(x: dict, vor: str) -> str:
    return (f'<a class="mini" href="{vor}paket/{e(x["id"])}/">{symbol(x, "klein")}'
            f'<span><strong>{e(x["name"])}</strong><br><span class="leise kurzfassung">{e(x["beschreibung"])}</span></span></a>')


def autor_link(p: dict, vor: str) -> str:
    g = p['autor']['github']
    # GitHub-Profil steht auf der Autorenseite (Thomas, #80)
    return f'<a href="{vor}autor/{e(g)}/">{e(p["autor"]["name"])}</a>'


def bereich(titel: str, inhalt: str, kurz: str = '', klasse: str = '') -> str:
    """Aufklappbarer Bereich der Paketseite (#80); kurz = Zusammenfassung in der Kopfzeile."""
    k = f' <span class="leise kurz">{e(kurz)}</span>' if kurz else ''
    return f'<details class="bereich {klasse}"><summary><h2>{e(titel)}</h2>{k}</summary><div class="innen">{inhalt}</div></details>'


def mehrzahl(n: int, eins: str, viele: str) -> str:
    return f'{n} {eins if n == 1 else viele}'


OPERATOR_TEXT = {
    'gleich': 'ist gleich', 'enthaelt': 'enthält', 'kleiner': 'liegt vor', 'groesser': 'liegt nach', 'zwischen': 'zwischen',
    'ausserhalb': 'außerhalb von', 'imZeitraum': 'im Zeitraum', 'einerVon': 'ist', 'zeigtAuf': 'zeigt auf',
    'ja': 'ist angehakt', 'nein': 'ist nicht angehakt', 'leer': 'ist leer', 'nichtLeer': 'ist ausgefüllt',
}
EINHEIT_TEXT = {'tage': ('Tag', 'Tage'), 'wochen': ('Woche', 'Wochen'), 'monate': ('Monat', 'Monate'), 'jahre': ('Jahr', 'Jahre')}


def wert_text(w) -> str:
    """Wert einer Bedingung in Alltagssprache (wie beschreibeBedingung in Ablago, Fassung für Einsteiger)."""
    if isinstance(w, list):
        return ' oder '.join(f'„{x}“' if not isinstance(x, dict) else wert_text(x) for x in w)
    if isinstance(w, dict):
        art, n = w.get('art'), int(w.get('versatz') or 0)
        if art == 'heute':
            if not n:
                return 'heute'
            eins, viele = EINHEIT_TEXT.get(w.get('einheit', 'tage'), ('Tag', 'Tage'))
            return f'heute {"+" if n > 0 else "−"} {abs(n)} {eins if abs(n) == 1 else viele}'
        if art in ('jahr', 'monat'):
            wort = 'Jahr' if art == 'jahr' else 'Monat'
            return {0: f'aktuelles {wort}' if art == 'jahr' else 'aktueller Monat', -1: f'letztes {wort}' if art == 'jahr' else 'letzter Monat',
                    1: f'nächstes {wort}' if art == 'jahr' else 'nächster Monat'}.get(n, f'{wort} {n:+d}')
        if art == 'ich':
            return 'du selbst'
        if 'wert' in w:
            return wert_text(w['wert'])
        return art or '…'
    if isinstance(w, bool):
        return 'ja' if w else 'nein'
    return f'„{w}“'


def bedingung_text(b: dict, feldnamen: dict) -> str:
    feld = feldnamen.get(b.get('feld'), b.get('feld'))
    op, w = b.get('operator'), b.get('wert')
    if op in ('ja', 'nein', 'leer', 'nichtLeer'):
        return f'„{feld}“ {OPERATOR_TEXT[op]}'
    if op == 'zwischen' and isinstance(w, list) and len(w) == 2:
        return f'„{feld}“ zwischen {wert_text(w[0])} und {wert_text(w[1])}'
    return f'„{feld}“ {OPERATOR_TEXT.get(op, op)} {wert_text(w)}'


def sicht_baum(sichten: list, typnamen: dict, feldnamen: dict) -> str:
    """Ansichten als Baum wie später in der Ablage; jede Ansicht aufklappbar mit ihren Filtern (#80)."""
    kinder: dict = {}
    for s in sichten:
        kinder.setdefault(s.get('eltern'), []).append(s)

    def eintrag(s: dict) -> str:
        # #115 Punkt 5: Name, eine Zeile und welche Mappentypen sie zeigt; die Bedingungen erst auf Klick.
        typen = [typnamen.get(t, t) for t in s.get('typen', [])]
        kopf = (f'<strong>{e(s["name"])}</strong>' + (f'<span class="typtext leise">{e(s["beschreibung"])}</span>' if s.get('beschreibung') else '')
                + f'<span class="typtext leise klein">Zeigt: {e(" · ".join(typen)) if typen else "alle Mappentypen"}</span>')
        bed = s.get('bedingungen') or []
        if bed:
            filter_ = '<p class="leise">Nur Mappen, bei denen:</p><ul>' + ''.join(f'<li>{e(bedingung_text(b, feldnamen))}</li>' for b in bed) + '</ul>'
        unter = kinder.get(s['schluessel'])
        rest = ('<ul class="baum">' + ''.join(eintrag(k) for k in unter) + '</ul>') if unter else ''
        if not bed:  # Qualität (PR #180): ohne Bedingungen nichts zum Aufklappen
            return f'<li><div class="sicht ohne">{kopf}</div>{rest}</li>'
        return f'<li><details class="sicht"><summary>{kopf}</summary><div class="filter">{filter_}</div></details>{rest}</li>'

    oben = [s for s in sichten if not s.get('eltern') or s['eltern'] not in {x['schluessel'] for x in sichten}]
    return ('<p class="leise klein">So erscheinen sie später in der Ablage. Antippen (›) zeigt, was eine Ansicht filtert.</p>'
            '<ul class="baum wurzel">' + ''.join(eintrag(s) for s in oben) + '</ul>')


# ---------- „Was mitkommt“ (#115, #164) ----------
# Alles aus den Paketordnern erzeugt, nichts von Hand gepflegt. Die Wortwahl folgt Ablago (shared/src/automatisierung.ts
# kurzform/zeitplanText, sprachen/de/ereignisse.json), damit Katalog und Werkbank (motom001/dms#1047) gleich klingen.

DMS_TYPEN_ALLE = {**DMS_TYPEN, 'dms:benutzer': 'Benutzer'}
VERWEISART = {'zugehoerigkeit': 'gehört zu', 'bezug': 'Bezug'}
_TYPEN: dict = {}


def voll(ziel: str, pid: str) -> str:
    """Typverweis ohne Paket (z. B. „mietobjekt“) gehört zum eigenen Paket."""
    return ziel if ':' in ziel else f'{pid}:{ziel}'


def alle_typen(pakete: list) -> dict:
    """„paket:schluessel“ → Mappentyp mit Paket – über alle Pakete des Katalogs, je Lauf einmal gelesen."""
    schluessel = tuple(x['id'] for x in pakete)
    if schluessel not in _TYPEN:
        index = {}
        for x in pakete:
            ordner = WURZEL / 'pakete' / x['id']
            if not (ordner / 'manifest.yaml').exists():
                continue
            for t in lies_yaml(ordner, (manifest(x['id']).get('inhalt') or {}).get('mappentypen')) or []:
                if isinstance(t, dict) and t.get('schluessel'):
                    index[f'{x["id"]}:{t["schluessel"]}'] = {**t, 'paket': x['id'], 'paketname': x['name']}
        _TYPEN.clear()
        _TYPEN[schluessel] = index
    return _TYPEN[schluessel]


def verweise(t: dict, pid: str) -> list[str]:
    """Ziele der Verweisfelder eines Mappentyps (vollständige Kennungen, ohne sich selbst, in Feldreihenfolge)."""
    selbst = f'{pid}:{t["schluessel"]}'
    ziele = [voll(str(f['ziel']), pid) for f in t.get('felder') or [] if f.get('typ') == 'referenz' and f.get('ziel')]
    return [z for z in dict.fromkeys(ziele) if z != selbst]


def typ_link(kennung: str, pid: str, index: dict) -> str:
    """Name eines Mappentyps als Link auf seine Zeile – im eigenen Paket als Sprungmarke, sonst auf dessen Seite."""
    if kennung in DMS_TYPEN_ALLE:
        return e(DMS_TYPEN_ALLE[kennung])
    t = index.get(kennung)
    paket, schl = kennung.split(':', 1)
    if not t:
        return f'<code>{e(kennung)}</code>'
    ziel = f'#typ-{e(schl)}' if paket == pid else f'../{e(paket)}/#typ-{e(schl)}'
    fremd = f' <span class="leise">({e(t["paketname"])})</span>' if paket != pid else ''
    return f'<a href="{ziel}">{e(t["name"])}</a>{fremd}'


def feldzeile(f: dict, pid: str, index: dict) -> str:
    """Ein Feld je Zeile (#115): Name fett, Art als Kästchen, Pflicht farbig, bei Verweisen das Ziel."""
    teile = [f'<strong>{e(str(f.get("label", f.get("key", ""))))}</strong>',
             f'<span class="art">{e(FELDTYPEN.get(f.get("typ"), str(f.get("typ"))))}</span>']
    if f.get('pflicht'):
        teile.append('<span class="pflicht">Pflicht</span>')
    mehr = []
    if f.get('typ') == 'referenz' and f.get('ziel'):
        mehr.append('→ ' + typ_link(voll(str(f['ziel']), pid), pid, index))
        if f.get('verweisart') in VERWEISART:
            mehr.append(VERWEISART[f['verweisart']])
    if f.get('mehrfach'):
        mehr.append('mehrere')
    if f.get('typ') == 'auswahl' and f.get('optionen'):
        o = [str(x) for x in f['optionen']]
        mehr.append(' · '.join(e(x) for x in o[:6]) + (' · …' if len(o) > 6 else ''))
    fr = f.get('frist')
    if isinstance(fr, dict) and fr.get('vorlauf') is not None:
        eins, viele = EINHEIT_TEXT.get(fr.get('einheit', 'tage'), ('Tag', 'Tage'))
        n = int(fr['vorlauf'])
        mehr.append(f'erinnert {n} {eins if n == 1 else viele} vorher')
    if mehr:
        teile.append(f'<span class="leise mehr">{" · ".join(mehr)}</span>')
    return f'<li>{"".join(teile)}</li>'


def typ_block(t: dict, pid: str, index: dict) -> str:
    """Mappentyp (#115): Name und eine Zeile Beschreibung; Felder und Zusammenhänge auf Klick."""
    felder = t.get('felder') or []
    kennung = f'{pid}:{t["schluessel"]}'
    auf = verweise(t, pid)
    von = [k for k, x in index.items() if k != kennung and kennung in verweise(x, x['paket'])]
    bezug = ''
    if auf:
        bezug += '<p class="bezug"><span class="leise">Verweist auf:</span> ' + ' · '.join(typ_link(k, pid, index) for k in auf) + '</p>'
    if von:
        bezug += '<p class="bezug"><span class="leise">Wird verwendet von:</span> ' + ' · '.join(typ_link(k, pid, index) for k in von) + '</p>'
    text = f'<span class="typtext leise">{e(t["beschreibung"])}</span>' if t.get('beschreibung') else ''
    return (f'<details class="typ" id="typ-{e(t["schluessel"])}"><summary><strong>{e(t["name"])}</strong> '
            f'<span class="leise klein">{mehrzahl(len(felder), "Feld", "Felder")}</span>{text}</summary>'
            f'<ul class="felder">{"".join(feldzeile(f, pid, index) for f in felder)}</ul>{bezug}</details>')


EREIGNIS_NAMEN = {  # Ablago shared/src/sprachen/de/ereignisse.json, „name.*“
    'mappe.angelegt': 'Mappe angelegt', 'mappe.geaendert': 'Mappe gespeichert', 'mappe.verknuepft': 'Zu dieser Mappe hin verknüpft',
    'dokument.hochgeladen': 'Dokument hochgeladen', 'mappe.notiz': 'Notiz hinzugefügt', 'mappe.geloescht': 'Mappe gelöscht',
    'mappe.wiederhergestellt': 'Mappe wiederhergestellt', 'frist.erreicht': 'Frist erreicht', 'post.angelegt': 'Neue Post',
    'favorit.neu': 'Neuer Favorit', 'favorit.geaendert': 'Favorit geändert', 'benutzer.abwesenheit_gesetzt': 'Abwesenheit gesetzt',
    'benutzer.abwesenheit_beendet': 'Abwesenheit beendet', 'benutzer.vertretung_zurueckgezogen': 'Vertretung zurückgezogen',
    'benutzer.gesperrt': 'Benutzerkonto gesperrt', 'benutzer.deaktiviert': 'Benutzer deaktiviert', 'benutzer.aktiviert': 'Benutzer wieder aktiviert',
    'auskunft.zustand': 'Zustand einer Auskunft geändert',
}
EREIGNIS_PERSON = {'vertreter': 'Vertreter', 'benutzer': 'Benutzer'}
WIEDERHOLUNGEN = {1: 'monatlich', 3: 'vierteljährlich', 6: 'halbjährlich', 12: 'jährlich'}
TAG_KURZ = ['', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']
VORLAUF_EINHEIT = {'tage': ('Tag', 'Tage'), 'wochen': ('Woche', 'Wochen'), 'monate': ('Monat', 'Monate')}


def zeitplan_text(w: dict) -> str:
    """Wie zeitplanText in Ablago: „werktags um 07:00“, „täglich um 00:00 (nicht an Feiertagen)“."""
    if w.get('jeBenutzer') and w.get('profilzeit'):
        return 'zur Uhrzeit im Profil'
    tage = ''.join(str(x) for x in w.get('tage') or [])
    wann = 'täglich' if tage == '1234567' else 'werktags' if tage == '12345' else ', '.join(TAG_KURZ[int(x)] for x in w.get('tage') or [])
    return f'{wann} um {w.get("uhrzeit", "?")}' + (' (nicht an Feiertagen)' if w.get('feiertage') else '')


def auto_zeilen(a: dict, pid: str, index: dict) -> tuple[str, str, str]:
    """(Wenn, Dann, einmalig/wiederkehrend) einer mitgelieferten Automatisierung in Klartext (#164)."""
    w = a.get('wenn') or {}
    typ = index.get(voll(str(w['typ']), pid)) if w.get('typ') else None
    feldname = {f.get('key'): f.get('label') for f in (typ or {}).get('felder') or []}
    art = w.get('art')
    if art == 'datum':
        n, (eins, viele) = int(w.get('vorlauf') or 0), VORLAUF_EINHEIT.get(w.get('einheit', 'tage'), ('Tag', 'Tage'))
        # Qualität (PR #180): „60 Tage vor „Ende“ (Mietvertrag), geprüft um 07:00“ – Fassung für Katalog und Ablago (#1047).
        feld = f'„{feldname.get(w.get("feld"), w.get("feld"))}“ ({typ["name"] if typ else w.get("typ")})'
        wann = f'am Tag {feld}' if not n else f'{abs(n)} {eins if abs(n) == 1 else viele} {"vor" if n > 0 else "nach"} {feld}'
        wenn = f'{wann}, geprüft um {w.get("uhrzeit", "?")}'
        wdh = int(w.get('wiederholung') or 0)
        ablauf = (f'wiederkehrend ({WIEDERHOLUNGEN.get(wdh) or (f"alle {wdh // 12} Jahre" if wdh % 12 == 0 else f"alle {wdh} Monate")}): '
                  'nach dem Erledigen schlägt Ablago den Folgetermin vor') if wdh else 'einmal je Termin'
    elif art == 'zeitplan':
        wenn = zeitplan_text(w) + (' für jeden Benutzer' if w.get('jeBenutzer') else '')
        ablauf = 'wiederkehrend nach Zeitplan'
    else:
        wenn = (f'{typ["name"]}: ' if typ else '') + EREIGNIS_NAMEN.get(art, str(art))
        ablauf = 'bei jedem Ereignis'

    def wer(x: dict) -> str:
        if x.get('art') == 'ersteller':
            return 'die Person, die die Mappe angelegt hat'
        if x.get('art') == 'ereignis':
            return EREIGNIS_PERSON.get(x.get('feld'), str(x.get('feld')))
        if x.get('art') == 'feld':
            return f'„{feldname.get(x.get("feld"), x.get("feld"))}“' + (' (sonst an die Person, die die Mappe angelegt hat)' if x.get('sonst') == 'ersteller' else '')
        return str(x.get('art'))

    dann = []
    for d in a.get('dann') or []:
        da = d.get('art')
        if da == 'aufgabe':
            dann.append(f'{"Benachrichtigung" if d.get("als") == "benachrichtigung" else "Aufgabe"} an {", ".join(wer(x) for x in d.get("empfaenger") or []) or "?"}')
        elif da == 'zusammenfassung':
            dann.append('Tägliche Zusammenfassung senden')
        elif da == 'favoriten':
            dann.append('Favoriten-Änderungen melden')
        elif da == 'anmeldeschutz':
            dann.append('Sammelmeldung Anmeldeschutz senden' if d.get('was') == 'sammel' else 'Kontosperre an Administratoren melden')
        elif da == 'feld':
            dann.append(', '.join(f'„{feldname.get(k, k)}“' for k in (d.get('werte') or {})) + ' setzen')
        elif da == 'feld_verknuepft':
            dann.append(', '.join(f'„{k}“' for k in (d.get('werte') or {})) + f' in der verknüpften Mappe aus „{feldname.get(d.get("ueber"), d.get("ueber"))}“ setzen')
        elif da == 'auskunft':
            person = f'„{feldname.get(d.get("person"), d.get("person"))}“'
            dann.append(f'Auskunftsanfrage zurückziehen (Person aus {person})' if d.get('was') == 'zurueckziehen'
                        else f'Auskunftsanfrage an die Datenschutz-Auskünfte melden (Person aus {person})')
        elif da == 'stopp':
            dann.append('danach keine weiteren')
    return wenn, ', '.join(dann) or '…', ablauf


def auto_block(autos: list, pid: str, index: dict) -> str:
    zeilen = []
    for a in autos:
        wenn, dann, ablauf = auto_zeilen(a, pid, index)
        text = f'<p>{e(a["beschreibung"])}</p>' if a.get('beschreibung') else ''
        zeilen.append(f'<li><strong>{e(str(a.get("name", "")))}</strong>{text}<p class="ablauf"><span class="leise">Wenn</span> {e(wenn)} '
                      f'<span aria-hidden="true">→</span><span class="unsichtbar">, dann:</span> {e(dann)}</p>'
                      f'<p class="leise klein">{e(ablauf[:1].upper() + ablauf[1:])}</p></li>')
    return ('<h3>Automatisierungen</h3><p class="leise klein">Nach der Installation aus – beim Installieren fragt Ablago, welche gleich '
            'eingeschaltet werden. Vorlaufzeit, Empfänger und Text stellst du selbst ein.</p><ul class="autos">' + ''.join(zeilen) + '</ul>')


EMPFAENGER_TEXT = {'frage': 'die gewählte Person', 'selbst': 'dich', 'ersteller': 'wer die Mappe angelegt hat'}


# Mappen-Aktionen (DMS #1039): Rechte in Alltagssprache, wie in der Rechte-Vorschau von Ablago.
AKTION_RECHTE = {'lesen': 'liest die Mappe', 'dokument_hinzufuegen': 'fügt ein Dokument hinzu', 'aendern': 'ändert Felder',
                 'mappen_anlegen': 'legt Mappen an', 'herausgeben': 'gibt Inhalte heraus'}


def aktionen_block(aktionen: list, typen: dict) -> str:
    """Mappen-Aktionen (DMS #1039) im Menü „Mappe“: Name, an welchen Mappen, was sie tun darf – mit deinen Rechten."""
    zeilen = []
    for a in aktionen:
        if not isinstance(a, dict):
            continue
        wo = ', '.join(typen.get(str(t).split(':')[-1], str(t)) for t in a.get('mappentypen') or [])
        darf = ', '.join(AKTION_RECHTE.get(r, r) for r in a.get('rechte') or [])
        wie = 'öffnet „Brief aus Vorlage“ mit den Vorlagen dieses Pakets' if a.get('dialog') == 'dms:vorlage' else ''
        text = f'<p>{e(a["beschreibung"])}</p>' if a.get('beschreibung') else ''
        zeilen.append(f'<li><strong>{e(str(a.get("name", "")))}</strong> <span class="leise klein">an: {e(wo)}</span>{text}'
                      f'<p class="ablauf"><span class="leise">Darf</span> {e(darf)}{" · " + e(wie) if wie else ""}</p></li>')
    return ('<h3>Mappen-Aktionen</h3><p class="leise klein">Im Menü „Mappe“. Sie laufen mit den Rechten der Person, die sie anklickt; '
            'ohne passendes Recht fehlt die Aktion.</p><ul class="autos">' + ''.join(zeilen) + '</ul>')


def umbau_block(umbau: list, index: dict, typen: dict) -> str:
    """Umbau (DMS #1041): welche Mappen dieses Paket beim Installieren oder Update aus anderen Paketen übernimmt."""
    zeilen = []
    for u in umbau:
        if not isinstance(u, dict) or not u.get('von'):
            continue
        alt = index.get(str(u['von']))
        paket, _, schluessel = str(u['von']).rpartition(':')
        # Den alten Typ gibt es nach dem Umzug meist nicht mehr: dann der Schlüssel als Name, dazu das Paket.
        paketname = alt['paketname'] if alt else next((x['paketname'] for x in index.values() if x['paket'] == paket), paket)
        alt_name = (alt['name'] if alt else schluessel.replace('_', ' ').capitalize()) + (f' (aus {paketname})' if paket else '')
        nach = str(u.get('nach', ''))
        neu = typen.get(nach.split(':')[-1]) or (index[nach]['name'] if nach in index else nach)
        if nach in index and ':' in nach:
            neu += f' (Paket {index[nach]["paketname"]})'
        zeilen.append(f'<li>{e(alt_name)} <span aria-hidden="true">→</span><span class="unsichtbar"> wird zu </span> {e(neu)}</li>')
    # Ohne Präfix ein früherer Typ dieses Pakets (z. B. Zulassungsbescheinigung → Fahrzeugpapiere).
    fremd = any(':' in str(u.get('von', '')) for u in umbau if isinstance(u, dict))
    return (f'<h3>{"Übernimmt Mappen aus anderen Paketen" if fremd else "Zieht frühere Mappen um"}</h3><p class="leise klein">Hast du diese Mappen schon, zieht Ablago sie beim '
            f'Installieren {"in dieses Paket " if fremd else ""}um – mit Dokumenten, Historie und Verweisen. Die Update-Vorschau zeigt vorher genau, was passiert.</p><ul>'
            + ''.join(zeilen) + '</ul>')


# ---------- „Was das Paket tut“ (#80): rein → Paket → raus ----------
# Aus den Schnittstellen im Manifest abgeleitet, nichts von Hand gepflegt. Je Schnittstelle: was das Paket tut, was
# hineingeht (fest oder aus den Dateitypen im Manifest), was herauskommt und ein Hinweis auf ein Paket, das dazugehört.
FORMATE = [('image/tiff', 'TIFF'), ('image/webp', 'WebP'), ('image/gif', 'GIF'), ('image/bmp', 'BMP'), ('application/pdf', 'PDF'),
           ('image/jpeg', 'JPEG'), ('image/png', 'PNG'), ('wordprocessingml', 'Word'), ('ms-word', 'Word'), ('spreadsheetml', 'Excel'),
           ('ms-excel', 'Excel'), ('presentationml', 'PowerPoint'), ('ms-powerpoint', 'PowerPoint'), ('opendocument', 'OpenDocument'),
           ('rtf', 'RTF'), ('text/plain', 'Textdatei'), ('message/rfc822', 'E-Mail (.eml)'), ('ms-outlook', 'Outlook (.msg)')]


def formate(typen) -> list[str]:
    """MIME-Typen aus dem Manifest als kurze Namen, ohne Dopplungen; application/octet-stream fällt weg."""
    namen = []
    for t in typen or []:
        name = next((n for k, n in FORMATE if k in str(t)), None)
        if name and name not in namen:
            namen.append(name)
    return namen


FLUSS = {
    'dms:umwandeln': ('wandelt um', lambda c: formate(c.get('umwandeln')), ['Vorschaubild', 'Fassung für den Volltext'],
                      ('texterkennung', 'Den Text aus Scans liest erst das Paket {}.')),
    'dms:volltext': ('liest den Text', lambda c: formate(c.get('volltext')), ['Text für die Suche'], None),
    'dms:texterkennung': ('erkennt den Text', lambda c: ['gescannte PDFs', 'Fotos und Bilder'], ['Text für die Suche', 'Lage jedes Worts'],
                          ('bildformate', 'TIFF-Scans und andere Bildformate liest es zusammen mit dem Paket {}.')),
    'dms:archivfassung': ('baut die Archivfassung', lambda c: formate((c.get('archivfassung') or {}).get('typen')), ['PDF/A, durchsuchbar'],
                          ('texterkennung', 'Für Scans und Fotos braucht es zusätzlich das Paket {}.')),
    'dms:uebersetzen': ('übersetzt', lambda c: ['Notiz oder Textfeld', 'Text eines Dokuments'], ['Text in deiner Sprache, nur zum Lesen'],
                        ('texterkennung', 'Bei Scans braucht es dafür den Text aus dem Paket {}.')),
    'dms:leerseiten': ('findet leere Seiten', lambda c: ['neue Post'], ['leere Seiten markiert'], None),
    'dms:vektoren': ('vergleicht Inhalte', lambda c: ['Text der Dokumente'], ['ähnliche Dokumente', 'ähnliche Treffer in der Suche'],
                     ('texterkennung', 'Bei Scans braucht es dafür den Text aus dem Paket {}.')),
}


def macht_html(m: dict) -> str:
    """„Macht: Text lesen …“ mit Links auf die Seiten der Tätigkeiten (#381)."""
    links = [f'<a href="../../{taetigkeiten.pfad(k)}">{e(taetigkeiten.KATALOG[k]["anzeigename"]["de"])}</a>' for k in taetigkeiten.macht(m)]
    return f'<p class="macht">Macht: {" · ".join(links)}</p>\n    ' if links else ''


def taetigkeitsseiten(pakete: list) -> dict[str, str]:
    """Seiten „Wer macht das?“ und der Eintrag „Ablago“ (#381): Pfad relativ zur Ausgabe → HTML, je Sprache."""
    alle = [(p, manifest(p['id']), netz_art(p['id']), symbol(p, 'klein')) for p in pakete]
    aus = {}
    for sprache, ordner in SPRACHEN.items():
        t, tiefe = taetigkeiten.T[sprache], ordner.count('/')

        def dazu(pfad: str, verweis: str, titel: str, inhalt, beschreibung: str) -> None:
            n = tiefe + pfad.count('/')
            aus[f'{ordner}{pfad}index.html'] = seite(f'{titel} – {TEXTE[sprache]["marke"]}', inhalt('../' * n), n, beschreibung, sprache, True, pfad=verweis)

        dazu('leistungen/', 'leistungen/', t['uebersicht'], lambda vor: taetigkeiten.uebersicht(alle, sprache, vor), t['uebersicht_text'])
        dazu('ablago/', 'ablago/', 'Ablago', lambda vor: taetigkeiten.ablago_inhalt(sprache, vor), t['ablago_text'])
        for k, x in taetigkeiten.KATALOG.items():
            name = x['anzeigename'][sprache]
            dazu(f'leistungen/{k}/', taetigkeiten.pfad(k), name, lambda vor: taetigkeiten.seiteninhalt(k, alle, sprache, vor), f'{name}: {t["wer"]}')
    return aus


def fluss_html(p: dict, m: dict, pakete: list) -> str:
    """„Was das Paket tut“ (#80) für Verarbeitungs-Pakete: Was hineingeht → das Paket → was herauskommt, je Schnittstelle."""
    c = m.get('code') if isinstance(m.get('code'), dict) else {}
    if not c:
        return ''
    namen = {x['id']: x['name'] for x in pakete}
    reihen, hinweise = [], []
    for s in (c.get('rechte') or {}).get('schnittstellen') or []:
        if s not in FLUSS:
            continue
        verb, rein, raus, dazu = FLUSS[s]
        rein = rein(c)
        if not rein:
            continue
        liste = lambda xs: ''.join(f'<li>{e(x)}</li>' for x in xs)
        reihen.append(f'<div class="fluss-reihe"><ul class="fluss-rein"><li class="unsichtbar">Hinein:</li>{liste(rein)}</ul>'
                      f'<span class="pfeil" aria-hidden="true">→</span>'
                      f'<p class="fluss-mitte">{symbol(p)}<span>{e(p["name"])} {e(verb)}</span></p>'
                      f'<span class="pfeil" aria-hidden="true">→</span>'
                      f'<ul class="fluss-raus"><li class="unsichtbar">Heraus:</li>{liste(raus)}</ul></div>')
        if dazu and dazu[0] in namen and dazu[0] != p['id']:
            hinweise.append(dazu[1].format(f'<a href="../{e(dazu[0])}/">{e(namen[dazu[0]])}</a>'))
    if not reihen:
        return ''
    fuss = ''.join(f'<p class="leise klein">{h}</p>' for h in dict.fromkeys(hinweise))
    return ('<section class="fluss"><h2>Was das Paket tut</h2>' + ''.join(reihen)
            + '<p class="leise klein">Das Original bleibt immer unverändert.</p>' + fuss + '</section>\n    ')


def vorlagen_block(vorlagen: list) -> str:
    """Automatisierungsvorlagen (DMS #1044) in Klartext: Wann, Karten, Fragen – wie in der Rechte-Vorschau von Ablago."""
    zeilen = []
    for v in vorlagen:
        if not isinstance(v, dict):
            continue
        w = v.get('wann') or {}
        wann = {'sofort': 'sofort', 'datum': 'am gewählten Datum'}.get(w.get('art', 'sofort')) or f'in {w.get("anzahl")} {w.get("einheit", "tage").replace("tage", "Tagen").replace("wochen", "Wochen").replace("monate", "Monaten")}'
        karten = ', '.join(('Aufgabe' if k.get('als', 'aufgabe') == 'aufgabe' else 'Benachrichtigung') + ' an '
                           + ', '.join(EMPFAENGER_TEXT.get(x.get('art'), f'Feld „{x.get("feld")}“') for x in k.get('empfaenger') or [])
                           for k in v.get('karten') or [] if isinstance(k, dict))
        ersetzt = f' <span class="leise klein">(ersetzt „{e({"aufgabe_vergeben": "Aufgabe vergeben", "erinnern": "Erinnern"}[v["ersetzt"]])}“ von Ablago)</span>' if v.get('ersetzt') in ('aufgabe_vergeben', 'erinnern') else ''
        text = f'<p>{e(v["beschreibung"])}</p>' if v.get('beschreibung') else ''
        zeilen.append(f'<li><strong>{e(str(v.get("name", "")))}</strong>{ersetzt}{text}<p class="ablauf"><span class="leise">Läuft</span> {e(wann)} '
                      f'<span aria-hidden="true">→</span><span class="unsichtbar">, dann:</span> {e(karten)}</p></li>')
    return ('<h3>Automatisierungsvorlagen</h3><p class="leise klein">Im Menü „Mappe“: Sie legen nur Aufgaben und Benachrichtigungen an '
            '– mit den Rechten der Person, die sie anwendet.</p><ul class="autos">' + ''.join(zeilen) + '</ul>')


def vorgaben_block(vorgaben: list, pid: str, index: dict) -> str:
    """Mitgelieferte Mappen (Vorgaben, DMS #1038 – erscheint, sobald das Schema sie kennt)."""
    je_typ: dict = {}
    vorlagen = 0
    for v in vorgaben:
        if not isinstance(v, dict):
            continue
        if v.get('an'):
            vorlagen += len(v.get('dokumente') or [])
            continue
        werte = v.get('werte') or {}
        name = next((str(x) for x in werte.values() if isinstance(x, str)), v.get('kennung', ''))
        je_typ.setdefault(voll(str(v.get('typ', '')), pid), []).append(name)
        vorlagen += len(v.get('dokumente') or [])
    teile = [f'<li>{typ_link(k, pid, index)}: {" · ".join(e(n) for n in namen)}</li>' for k, namen in je_typ.items()]
    if vorlagen:
        teile.append(f'<li>{mehrzahl(vorlagen, "Text-Vorlage", "Text-Vorlagen")} zum Ausfüllen</li>')
    return ('<h3>Mitgelieferte Mappen</h3><p class="leise klein">Bleiben nach der Installation; Updates ergänzen neue, '
            'überschreiben aber nichts, was du geändert hast.</p><ul>' + ''.join(teile) + '</ul>') if teile else ''


EINSTELLUNG_ARTEN = {'text': 'Text', 'langtext': 'Langtext', 'mehrzeilig': 'Langtext', 'geheim': 'Geheim', 'zahl': 'Zahl', 'janein': 'Ja/Nein', 'auswahl': 'Auswahl',
                     'mehrfachauswahl': 'Mehrfachauswahl', 'passwort': 'Passwort', 'adresse': 'Adresse', 'mappentyp': 'Mappentyp',
                     'ablageort': 'Ablageort', 'datum': 'Datum'}


def einstellungen_block(code: dict, name: str) -> str:
    """Einstellungen eines Pakets mit Code (#164): Abschnitte und Felder kurz, Hilfetexte auf Klick."""
    abschnitte = [b for b in code.get('einstellungen') or [] if isinstance(b, dict)]
    if not abschnitte:
        return ''
    teile = []
    for b in abschnitte:
        felder = b.get('felder') or []
        zeilen = ''.join(f'<li><strong>{e(str(f.get("name") or f.get("schluessel")))}</strong>'
                         f'<span class="art">{e(EINSTELLUNG_ARTEN.get(f.get("typ"), str(f.get("typ"))))}</span>'
                         + (f'<span class="leise mehr">{e(str(f["hilfe"]))}</span>' if f.get('hilfe') else '') + '</li>'
                         for f in felder if isinstance(f, dict))
        titel = str(b.get('abschnitt') or b.get('name') or 'Einstellungen')
        wie = ' (Liste, mehrere Einträge)' if 'liste' in b else ''
        teile.append(f'<details class="typ"><summary><strong>{e(titel)}</strong>{e(wie)} <span class="leise klein">'
                     f'{mehrzahl(len(felder), "Einstellung", "Einstellungen")}</span></summary><ul class="felder">{zeilen}</ul></details>')
    selbst = any(isinstance(f, dict) and f.get('typ') in ('adresse', 'geheim') for b in abschnitte for f in b.get('felder') or [])
    return (f'<h3>Einstellungen</h3><p class="leise klein">In Ablago unter Werkbank → Pakete → {e(name)} → Einstellungen.'
            + (' Adresse und Zugangsdaten trägst du selbst ein.' if selbst else '') + '</p>' + ''.join(teile))


def bild_html(p: dict, typen: list, index: dict) -> str:
    """„Zusammenhänge als Bild“ je Paket (#115 Punkt 4), eingeklappt; Mappentypen anderer Pakete blass."""
    eigene = [f'{p["id"]}:{t["schluessel"]}' for t in typen if isinstance(t, dict) and f'{p["id"]}:{t.get("schluessel")}' in index]
    knoten, kanten = zusammenhang.netz(index, eigene)
    if not kanten:
        return ''
    # Qualität (PR #181): Kästchen ohne Pfeil (z. B. Ablageort in Basis) weglassen – die Lesehilfe nennt sie.
    mit = {k for kante in kanten for k in kante}
    knoten = [k for k in knoten if k in mit]
    svg = zusammenhang.zeichne(knoten, kanten, index, f'Zusammenhänge der Mappentypen von {p["name"]}', fokus=p['id'],
                               kennung=f'bild-{p["id"]}', beschreibung='Dieselben Angaben als Text: unter „Mappentypen“, je Mappentyp „Verweist auf“ und „Wird verwendet von“.')
    ablage = sum(1 for k in eigene if zusammenhang.ABLAGEORT in verweise(index[k], p['id']))
    return ('<details class="bild"><summary>Zusammenhänge als Bild</summary>'
            f'{rahmen(svg, "Zusammenhänge als Bild")}{zusammenhang.LESEHILFE} Blass: aus einem anderen Paket.'
            + (f' Verweise auf den Ablageort ({mehrzahl(ablage, "Mappentyp", "Mappentypen")}) sind nicht gezeichnet.' if ablage else '')
            + ' <a href="../../zusammenhaenge/">Wie alles zusammenhängt ›</a></p></details>')


def rahmen(svg: str, name: str, klasse: str = '') -> str:
    """Waagerecht scrollbarer Rahmen ums Bild: mit der Tastatur erreichbar (axe scrollable-region-focusable), am
    schmalen Bildschirm mit dem Hinweis, dass es seitlich weitergeht (Qualität, PR #181)."""
    return (f'<div class="{" ".join(["bildrahmen"] + ([klasse] if klasse else []))}" tabindex="0" role="region" aria-label="{e(name)}">{svg}</div>'
            '<p class="leise klein seitlich">Das Bild ist breiter als der Bildschirm – seitlich verschieben.</p>')


def zusammenhangseite(pakete: list) -> str:
    """„Wie alles zusammenhängt“ (#115 Punkt 4): alle Mappentypen aller Pakete; Ablageort getrennt genannt."""
    index = alle_typen(pakete)
    knoten = sorted(index, key=lambda k: (index[k]['paketname'].lower(), index[k]['name'].lower()))
    # Qualität (PR #181): Auf Organisation und Person verweisen fast alle – als Zahl nennen statt Kabelsalat zeichnen.
    nabe = [k for k in ('basis:organisation', 'basis:person', zusammenhang.ABLAGEORT) if k in index]
    kanten = zusammenhang.kanten_aller(index, set(nabe))
    mit = {k for kante in kanten for k in kante}
    svg = zusammenhang.zeichne([k for k in knoten if k in mit], kanten, index,
                               'Wie die Mappentypen aller Pakete zusammenhängen', kennung='gesamt',
                               beschreibung='Dieselben Angaben als Text stehen auf den Paketseiten unter „Was mitkommt“, je Mappentyp „Verweist auf“ und „Wird verwendet von“.')
    zahl = {n: sum(1 for k in knoten if n in verweise(index[k], index[k]['paket'])) for n in nabe}
    teile_ = [(zahl[n], index[n]['name']) for n in nabe if zahl[n]]
    nicht = ', '.join((f'{mehrzahl(z, "Mappentyp", "Mappentypen")} verweisen auf ' if i == 0 else f'{z} auf ') + f'<strong>{e(nm)}</strong>'
                      for i, (z, nm) in enumerate(teile_))
    je_paket: dict = {}
    for k in knoten:
        je_paket.setdefault(index[k]['paket'], (index[k]['paketname'], []))[1].append(k)
    text = ''.join(f'<li><a href="../paket/{e(pid)}/">{e(name)}</a>: ' + ' · '.join(f'<a href="../paket/{e(pid)}/#typ-{e(k.split(":", 1)[1])}">{e(index[k]["name"])}</a>' for k in liste) + '</li>'
                   for pid, (name, liste) in sorted(je_paket.items(), key=lambda x: x[1][0].lower()))
    inhalt = (f'    <p class="zurueck"><a href="../index.html">← Alle Pakete</a></p>\n'
              f'    <h1>Wie alles zusammenhängt</h1>\n'
              f'    <p class="kurztext">Die Mappentypen aller Pakete und wie sie aufeinander verweisen – z. B. ein Vertrag auf die Organisation, '
              f'mit der du ihn hast. Was ein Paket braucht, installiert Ablago mit.</p>\n'
              f'    {rahmen(svg, "Wie alles zusammenhängt", "gross")}\n    {zusammenhang.LESEHILFE}'
              + (f' Nicht gezeichnet, damit das Bild lesbar bleibt: {nicht} (alle aus Basis).' if nicht else '') + '</p>\n'
              f'    <section><h2>Als Text</h2><p class="leise klein">Ein Klick auf einen Mappentyp zeigt seine Felder und Zusammenhänge.</p><ul class="pakettypen">{text}</ul></section>\n')
    return seite('Wie alles zusammenhängt – Ablago-Pakete', inhalt, 1, 'Die Mappentypen aller Ablago-Pakete und wie sie zusammenhängen')


def entdecken_block(rundgaenge: list, tipps: list) -> str:
    """Rundgänge und Tipps (Registry #132) unter „Was mitkommt“: was man in Ablago dazu sieht."""
    html = ''
    if rundgaenge:
        html += ('<h3>' + ('Rundgang' if len(rundgaenge) == 1 else 'Rundgänge') + '</h3><ul class="rundgaenge">'
                 + ''.join(f'<li><strong>{e(str(r.get("titel", "")))}</strong> – {e(str(r.get("beschreibung", "")))} '
                           f'<span class="leise">({mehrzahl(len(r.get("schritte") or []), "Schritt", "Schritte")})</span></li>' for r in rundgaenge)
                 + '</ul><p class="leise klein">Ablago hebt Schritt für Schritt die Stelle hervor, um die es geht. Ein Rundgang startet nie von selbst: '
                 'Nach der Installation bietet Ablago ihn als Tipp an, danach steht er unter „Ablago entdecken“.</p>')
    if tipps:
        html += ('<h3>Tipps</h3><ul class="tipps">' + ''.join(f'<li>{e(str(x.get("text", "")))}</li>' for x in tipps) + '</ul>'
                 '<p class="leise klein">Ablago zeigt höchstens einen Tipp am Tag im Assistenten unten rechts; alle stehen unter „Ablago entdecken“.</p>')
    return html


def lade_paketbilder(quelle: str | None = None) -> dict:
    """index.json der Paketbilder (Datei oder Adresse); ohne Netz oder bei Fehlern: keine Bilder, kein Abbruch.
    PAKETBILDER_INDEX leer schaltet das Laden ab (Tests, Probe im Pull Request)."""
    quelle = os.environ.get('PAKETBILDER_INDEX', PAKETBILDER + 'index.json') if quelle is None else quelle
    if not quelle:
        return {}
    try:
        if quelle.startswith('https://'):
            with urllib.request.urlopen(quelle, timeout=20) as antwort:
                daten = json.loads(antwort.read())
        else:
            daten = json.loads(Path(quelle).read_text(encoding='utf-8'))
        pakete = daten.get('pakete') or {}
        return {pid: b for pid, b in pakete.items() if isinstance(b, dict) and isinstance(b.get('bilder'), list)}
    except Exception as fehler:  # noqa: BLE001 – Bilder sind Beiwerk, die Seite entsteht auch ohne
        print(f'Paketbilder nicht geladen ({quelle}): {fehler}', file=sys.stderr)
        return {}


def bilder_html(p: dict, bilder: dict) -> str:
    """„So sieht es aus“: Mappe und Liste mit erfundenen Daten, ein Klick öffnet groß."""
    b = bilder.get(p['id'])
    if not b:
        return ''
    dateien = [d for d in b['bilder'] if isinstance(d, str) and re.fullmatch(r'[a-z0-9_.-]+\.png', d)]
    if not dateien:
        return ''
    typ = b.get('mappentyp') or ''
    texte = {f'{p["id"]}.png': f'Eine Mappe{f" „{typ}“" if typ else ""}',
             f'{p["id"]}-liste.png': f'Die Liste{f" „{typ}“" if typ else ""}'}
    figuren = ''.join(
        f'<figure><a href="{e(PAKETBILDER + d)}" title="Groß ansehen"><img src="{e(PAKETBILDER + d)}" '
        f'alt="{e(texte.get(d, p["name"]))}" loading="lazy" width="1024" height="512"></a>'
        f'<figcaption>{e(texte.get(d, ""))}</figcaption></figure>' for d in dateien)
    return (f'<section class="bilder"><h2>So sieht es aus</h2><div class="bildreihe">{figuren}</div>'
            f'<p class="leise klein">Aufgenommen mit erfundenen Daten'
            + (f' (Version {e(b["version"])})' if b.get('version') else '') + '.</p></section>\n    ')


def kurzanleitung(m: dict) -> list[str]:
    """„So nutzt du es“ (#164): 3–5 kurze Schritte aus dem Manifest (deutsch; englisch folgt mit #54)."""
    k = m.get('kurzanleitung')
    schritte = k.get('de') if isinstance(k, dict) else None
    return [str(x) for x in schritte] if isinstance(schritte, list) else []


def detail(p: dict, pakete: list, bilder: dict | None = None) -> str:
    v = p['versionen'][0]
    ordner = WURZEL / 'pakete' / p['id']
    vorhanden = (ordner / 'manifest.yaml').exists()
    m = manifest(p['id'])
    readme = md((ordner / 'README.md').read_text(encoding='utf-8'), ordner, spruenge=True) if (ordner / 'README.md').exists() else f'<p>{e(p["beschreibung"])}</p>'
    changelog = md((ordner / 'CHANGELOG.md').read_text(encoding='utf-8'), ordner) if (ordner / 'CHANGELOG.md').exists() else ''
    typen = lies_yaml(ordner, (m.get('inhalt') or {}).get('mappentypen')) if vorhanden else []
    sichten = lies_yaml(ordner, (m.get('inhalt') or {}).get('sichten')) if vorhanden else []
    index = alle_typen(pakete)
    if typen:
        typ_html = ''.join(typ_block(t, p['id'], index) for t in typen if isinstance(t, dict) and t.get('schluessel'))
        n_typen = len(typen)
    else:
        n_typen = len(v['inhalt']['mappentypen'])
        typ_html = ('<ul>' + ''.join(f'<li>{e(t["name"])}</li>' for t in v['inhalt']['mappentypen']) + '</ul>') if n_typen else '<p class="leise">keine</p>'
    namen = {s['schluessel']: s['name'] for s in sichten}
    if sichten:
        typnamen = {k: x['name'] for k, x in index.items()}  # Mappentypen anderer Pakete (z. B. basis:person) mit Namen
        feldnamen = {}
        for t in typen:
            typnamen[t['schluessel']] = t['name']
            for f in t.get('felder', []):
                feldnamen.setdefault(f['key'], f['label'])
        sicht_html = sicht_baum(sichten, typnamen, feldnamen)
        n_sichten = len(sichten)
    else:
        n_sichten = len(v['inhalt']['sichten'])
        sicht_html = ('<ul>' + ''.join(f'<li>{e(s["name"])}</li>' for s in v['inhalt']['sichten']) + '</ul>') if n_sichten else '<p class="leise">keine</p>'
    n_bsp = v['inhalt']['beispiele']
    # Beispiel-Dokumente (motom001/dms#878, Registry #137); fehlt bei älteren Katalog-Einträgen.
    n_dok = v['inhalt'].get('beispieldokumente', 0)
    wortlisten = lies_yaml(ordner, (m.get('inhalt') or {}).get('wortlisten')) if vorhanden else []
    n_wort = len(wortlisten)
    wort_html = (f'<h3>Gleichbedeutende Wörter für die Suche</h3><p class="leise klein">Wer eines der Wörter sucht, findet auch die anderen – '
                 f'z. B. „{e(wortlisten[0]["woerter"][1] if len(wortlisten[0]["woerter"]) > 1 else wortlisten[0]["woerter"][0])}“ findet auch „{e(wortlisten[0]["woerter"][0])}“.</p><ul class="woerter">'
                 + ''.join(f'<li>{" · ".join(e(w) for w in g["woerter"])}</li>' for g in wortlisten) + '</ul>') if n_wort else ''
    # Mitgelieferte Automatisierungen (DMS #712, Registry #108): in Klartext, nach der Installation aus.
    autos = lies_yaml(ordner, (m.get('inhalt') or {}).get('automatisierungen')) if vorhanden else []
    n_auto = len(autos)
    auto_html = auto_block(autos, p['id'], index) if n_auto else ''
    # Automatisierungsvorlagen (DMS #1044): fürs Menü „Mappe“.
    vorlagen_aa = lies_yaml(ordner, (m.get('inhalt') or {}).get('ablaufvorlagen')) if vorhanden else []
    n_vorl = len(vorlagen_aa)
    auto_html += vorlagen_block(vorlagen_aa) if n_vorl else ''
    # Mappen-Aktionen (DMS #1039) und Umbau (DMS #1041): stehen im Manifest.
    typnamen = {t['schluessel']: t['name'] for t in typen if isinstance(t, dict) and 'schluessel' in t}
    aktionen = [a for a in (m.get('mappenaktionen') or []) if isinstance(a, dict)] if vorhanden else []
    n_akt = len(aktionen)
    auto_html += aktionen_block(aktionen, typnamen) if n_akt else ''
    umbau = [u for u in (m.get('umbau') or []) if isinstance(u, dict)] if vorhanden else []
    auto_html += umbau_block(umbau, index, typnamen) if umbau else ''
    # Rundgänge und Tipps (Ablago #831, #832; Registry #132): Titel und Beschreibung, Tipps im Wortlaut.
    rundgaenge = [r for r in lies_yaml(ordner, (m.get('inhalt') or {}).get('rundgaenge')) if isinstance(r, dict)] if vorhanden else []
    tipps = [x for x in lies_yaml(ordner, (m.get('inhalt') or {}).get('tipps')) if isinstance(x, dict)] if vorhanden else []
    # Texte stehen in texte/de/entdecken.json (Ablago #1307) oder direkt in der Datei.
    de_pfad = ordner / 'texte' / 'de' / 'entdecken.json'
    try:
        de = json.loads(de_pfad.read_text(encoding='utf-8')) if vorhanden and de_pfad.exists() else {}
    except ValueError:
        de = {}
    teil = lambda x: str(x).replace('_', '-')  # noqa: E731
    rundgaenge = [{**r, **{f: r.get(f, de.get(f'rundgang.{teil(r.get("schluessel"))}.{f}', '')) for f in ('titel', 'beschreibung')}} for r in rundgaenge]
    tipps = [{**x, 'text': x.get('text', de.get(f'tipp.{teil(x.get("schluessel"))}', ''))} for x in tipps]
    auto_html += entdecken_block(rundgaenge, tipps)
    # Vorgaben (DMS #1038) und Einstellungen (#164): erscheinen, sobald ein Paket sie mitbringt.
    vorgaben = lies_yaml(ordner, (m.get('inhalt') or {}).get('vorgaben')) if vorhanden else []
    vorgabe_html = vorgaben_block(vorgaben, p['id'], index) if vorgaben else ''
    einst_html = einstellungen_block(m.get('code') or {}, p['name']) if vorhanden and isinstance(m.get('code'), dict) else ''
    n_einst = sum(len(b.get('felder') or []) for b in ((m.get('code') or {}).get('einstellungen') or []) if isinstance(b, dict)) if einst_html else 0
    sp = m.get('sprache') if vorhanden and isinstance(m.get('sprache'), dict) else None
    if sp:
        # Sprachpaket (Ablago #731): nur Texte; dazu die Pakete, für die es Beschriftungen mitbringt.
        fuer = sorted(x.stem for x in (ordner / 'beschriftungen').glob('*.yaml')) if (ordner / 'beschriftungen').is_dir() else []
        bereiche = sorted(x.stem for x in (ordner / 'texte').glob('*.json')) if (ordner / 'texte').is_dir() else []
        links = ['<a href="../' + e(x) + '/">' + e(x) + '</a>' for x in fuer]
        mitkommt = (f'<p>Ablago auf <strong>{e(SPRACHNAMEN.get(sp["kennung"], sp["kennung"]))}</strong>: Texte der Oberfläche, Meldungen und E-Mails '
                    f'({e(", ".join(bereiche)) or "–"}), gemacht für Ablago {e(str(sp.get("ablago", "")))}. Was fehlt, erscheint auf Englisch.</p>'
                    + (f'<p>Beschriftungen für die Pakete {", ".join(links)} – Mappentypen, Felder, '
                       'Auswahlwerte und Ansichten in dieser Sprache.</p>' if fuer else '')
                    + '<p class="leise klein">Nach der Installation erlaubst du die Sprache unter Werkbank → Sprachen; jede Person wählt sie dann in Mein Konto.</p>')
        kurz_mit = 'Sprachpaket, nur Texte'
    elif n_typen or n_sichten or n_bsp or n_wort or n_auto or n_vorl or n_akt or umbau or vorgabe_html or einst_html or rundgaenge or tipps:
        mit_dok = f' und {mehrzahl(n_dok, "Beispiel-Dokument", "Beispiel-Dokumenten")}' if n_dok else ''
        bsp = (f'<h3>Beispiele</h3><p>{mehrzahl(n_bsp, "Beispielmappe", "Beispielmappen")}{mit_dok} mit erfundenen Daten – nur, wenn du sie bei der Installation auswählst.</p>'
               if n_bsp else '')
        # Reihenfolge wie #164: Mappentypen · Ansichten · Vorgaben · Beispiele · Wortlisten · Automatisierungen · Einstellungen.
        spalten = (f'<div class="spalten"><div><h3>Mappentypen</h3>{typ_html}</div><div><h3>Ansichten</h3>{sicht_html}</div></div>'
                   if n_typen or n_sichten else '')
        mitkommt = f'{spalten}{bild_html(p, typen, index)}{vorgabe_html}{bsp}{wort_html}{auto_html}{einst_html}'
        leer = not (n_typen or n_sichten or n_bsp or vorgabe_html)
        if leer:
            mitkommt = ('<p>Dieses Paket legt <strong>nichts</strong> in deiner Ablage an – keine Mappentypen, keine Ansichten, '
                        'keine Beispielmappen.' + (' Es bringt eine Funktion mit (siehe „Was das Paket darf“).' if m.get('code') else '') + '</p>' + mitkommt)
        kurz_mit = ' · '.join(t for t in [mehrzahl(n_typen, 'Mappentyp', 'Mappentypen') if n_typen else '',
                                          mehrzahl(n_sichten, 'Ansicht', 'Ansichten') if n_sichten else '',
                                          mehrzahl(len(vorgaben), 'mitgelieferte Mappe', 'mitgelieferte Mappen') if vorgabe_html else '',
                                          (mehrzahl(n_bsp, 'Beispielmappe', 'Beispielmappen') + (f' ({mehrzahl(n_dok, "Dokument", "Dokumente")})' if n_dok else '')) if n_bsp else '',
                                          mehrzahl(n_wort, 'Wortgruppe', 'Wortgruppen') + ' für die Suche' if n_wort else '',
                                          mehrzahl(n_auto, 'Automatisierung', 'Automatisierungen') if n_auto else '',
                                          mehrzahl(n_vorl, 'Automatisierungsvorlage', 'Automatisierungsvorlagen') if n_vorl else '',
                                          mehrzahl(n_akt, 'Mappen-Aktion', 'Mappen-Aktionen') if n_akt else '',
                                          mehrzahl(len(rundgaenge), 'Rundgang', 'Rundgänge') if rundgaenge else '',
                                          mehrzahl(len(tipps), 'Tipp', 'Tipps') if tipps else '',
                                          mehrzahl(n_einst, 'Einstellung', 'Einstellungen') if n_einst else ''] if t)
        if leer and m.get('code'):
            kurz_mit = 'legt nichts in der Ablage an · ' + kurz_mit
    else:
        mitkommt = ('<p>Dieses Paket legt <strong>nichts</strong> in deiner Ablage an – keine Mappentypen, keine Ansichten, '
                    'keine Beispielmappen. Es bringt nur eine Funktion mit (siehe „Was das Paket darf“).</p>')
        kurz_mit = 'legt nichts in der Ablage an'
    rechte = rechte_text(m['code'], {t['schluessel']: t['name'] for t in typen if 'schluessel' in t}, m.get('dienst')) + RECHTE_BESTAETIGEN \
        if vorhanden and m.get('code') \
        else '<p>Kein Code: Das Paket bringt nur Texte – kein HTML, keine Programme.</p>' if sp \
        else '<p>Kein Code: Das Paket bringt nur Vorlagen für Ablago mit (siehe „Was mitkommt“).</p>'
    if sp:
        kurz_recht = 'nur Texte, kein Code'
    elif m.get('code'):
        kurz_recht = 'mit Zugriff auf Netzwerk/Internet' if ((m['code'].get('netz') or []) or adressen(m['code'])) else 'kein Zugriff auf Netzwerk und Internet'
        if m.get('dienst'):
            kurz_recht += ' · Dienst kostenlos' if m['dienst']['kosten'] == ['kostenlos'] else ' · Dienst kann etwas kosten'
    else:
        kurz_recht = 'nur Konfiguration, kein Code'
    abh = ', '.join(f'<a href="../{e(k)}/">{e(k)}</a> {e(b)}' for k, b in v['abhaengigkeiten'].items()) or 'keine'
    versionen = ''.join(
        f'<tr><td>{e(x["version"])}</td><td>{datum(x["veroeffentlicht"])}</td><td>{e(x["dms"])}</td>'
        f'<td><a href="{e(x["archiv"] if "://" in x["archiv"] else "../../" + x["archiv"])}">Archiv</a></td><td><button type="button" class="textknopf" data-installieren="{e(p["id"])}@{e(x["version"])}">installieren</button></td></tr>'
        for x in p['versionen'])
    technik = (f'<dl class="eckdaten"><dt>Version</dt><dd>{e(v["version"])} vom {datum(v["veroeffentlicht"])}</dd>'
               + (f'<dt>Herausgeber</dt><dd>{e(p["herausgeber"])} <span class="leise">– {herausgeber_text(p["herausgeber"])}</span></dd>' if p.get('herausgeber') else '')
               + f'<dt>Lizenz</dt><dd>{e(p["lizenz"])}</dd><dt>Nötige Ablago-Version</dt><dd>{e(v["dms"])}</dd>'
               + (f'<dt>Prüfung</dt><dd>{pruefung_text(p)}</dd>' if pruefung_text(p) else '')
               + (f'<dt>Downloads</dt><dd>{downloads_text(p.get("downloads"))} <span class="leise">– Downloads aller Versionen laut GitHub, nicht Installationen; Updates und Tests zählen mit</span></dd>' if downloads_text(p.get('downloads')) else '')
               + f'<dt>Abhängigkeiten</dt><dd>{abh}</dd><dt>Quellcode</dt><dd><a href="{e(v["quelle"])}">auf GitHub ansehen</a></dd></dl>'
               f'<h3>Alle Versionen</h3><div class="tabelle"><table><thead><tr><th>Version</th><th>Datum</th><th>Ablago</th><th>Download</th><th><span class="unsichtbar">Installieren</span></th></tr></thead>'
               f'<tbody>{versionen}</tbody></table></div>')
    passt = ''.join((f'<h3><a class="weiter" href="{e(link)}">{e(t)} <span aria-hidden="true">›</span></a></h3>' if link else f'<h3>{e(t)}</h3>')
                    + '<div class="minis">' + ''.join(mini(x, '../../') for x in liste) + '</div>' for t, liste, link in beziehungen(p, pakete))
    melden = (f'{REGISTRY}/issues/new?template=paket-meldung.yml&title={quote("[" + p["name"] + "] ")}'
              f'&paket={quote(vorlagen_option(p))}')
    technik = '<div id="dms-frage" class="dms-passt"></div>' + technik
    technik += (f'<p><a href="{e(melden)}">Fehler oder Wunsch zu diesem Paket melden</a> '
                f'<span class="leise">(auf GitHub; übertragen wird nur der Paketname)</span></p>')
    kats = ''.join(f'<a class="chip" href="../../?kategorie={quote(k)}">{e(KATEGORIEN[k]["de"])}</a>' for k in (p.get('kategorien') or []) if k in KATEGORIEN)
    schritte = kurzanleitung(m) if vorhanden else []
    anleitung = ('<section class="anleitung"><h2>So nutzt du es</h2><ol>' + ''.join(f'<li>{e(s)}</li>' for s in schritte) + '</ol></section>\n    '
                 if schritte else '')
    teile = [bereich('Was mitkommt', mitkommt, kurz_mit),
             bereich('Was das Paket darf', rechte, kurz_recht),
             bereich('Beschreibung', readme, 'ausführlich', 'readme')]
    if changelog:
        teile.append(bereich('Änderungen', changelog, f'Version {v["version"]}', 'changelog'))
    teile.append(bereich('Für Fortgeschrittene und Entwickler', technik, 'Version, Lizenz, Quellcode, Downloads', 'klein'))
    passt_html = f'\n    <section class="passt"><h2>Passt dazu</h2>{passt}</section>' if passt else ''
    inhalt = (f'    <p class="zurueck"><a href="../../index.html">← Alle Pakete</a></p>\n'
              f'    <div class="paketkopf" data-paket="{e(p["id"])}" data-versionen="{e(versionen_daten(p))}">\n'
              f'      {symbol(p, "gross")}\n'
              f'      <div class="titel"><h1>{e(p["name"])}</h1>\n'
              f'        <div class="wege">'
              + (f'<a class="knopf" href="../../universum/#verbindungen/{e(p["id"])}">Im Ablago-Universum zeigen</a>' if typen else '')
              + f'<button type="button" class="knopf primaer installieren" data-installieren="{e(p["id"])}@{e(v["version"])}">In meinem Ablago installieren</button></div>\n'
              f'        <p class="kurztext">{e(p["beschreibung"])}</p>\n'
              f'        <p class="leise klein">Version {e(v["version"])} · von {autor_link(p, "../../")}'
              + (f' · gemacht für {e(laender_text(p))}' if p.get('laender') else '')
              + (f' · <span title="Downloads laut GitHub, nicht Installationen – Updates und Tests zählen mit">{downloads_text(p.get("downloads"))} Downloads</span>' if downloads_text(p.get('downloads')) else '')
              + '</p>\n'
              + (f'        <p class="chips plaketten" aria-label="Plaketten">{plaketten_html(p)}</p>\n' if plaketten_html(p) else '')
              + f'        <p class="chips">{kats}</p></div>\n'
              f'    </div>\n'
              f'    <div id="dms-passt" class="dms-passt"></div>\n    ' + (sprach_hinweis(p) + '\n    ' if sprach_hinweis(p) else '') + (fluss_html(p, m, pakete) + macht_html(m) if vorhanden else '') + bilder_html(p, bilder or {}) + anleitung + '\n    '.join(teile) + passt_html + '\n')
    return seite(f'{p["name"]} – Ablago-Pakete', inhalt, 2, p['beschreibung'], ansicht='pakete')


def plaketten_liste(p: dict) -> list[tuple[str, str, bool]]:
    """Plaketten (#24) als (Text, Erklärung, warnt) – aus katalog.json, geschrieben von werkzeuge/plaketten.py."""
    pl = p.get('plaketten') or {}
    aus: list[tuple[str, str, bool]] = []
    pflege = pl.get('pflege')
    if pflege == 'offiziell':
        aus.append(('vom Ablago-Projekt gepflegt', 'Der Autor gehört zum Ablago-Projekt.', False))
    elif pflege == 'community':
        aus.append(('von der Community gepflegt', 'Ein Paket von außerhalb des Ablago-Projekts, geprüft nach den Regeln der Registry.', False))
    elif pflege == 'verwaist':
        seit = f' seit {datum(pl["verwaistSeit"])}' if pl.get('verwaistSeit') else ''
        aus.append((f'verwaist{seit}', 'Der Pfleger antwortet nicht mehr auf Fehler. Das Paket kann übernommen werden (REGELN.md).', True))
    ablago = pl.get('ablago')
    if ablago and 'passt' in pl:
        aus.append((f'passt zu Ablago {ablago}', f'Die aktuelle Version lässt sich mit Ablago {ablago}, der neuesten Version, installieren.', False)
                   if pl['passt'] else
                   (f'passt nicht zu Ablago {ablago}', f'Die aktuelle Version verlangt eine andere Ablago-Version als {ablago}, die neueste.', True))
    if ablago and pl.get('tests') in ('gruen', 'rot'):
        wann = f' am {datum(pl["geprueft"])}' if pl.get('geprueft') else ''
        aus.append(('Tests grün', f'Mit dem Installer von Ablago {ablago}{wann} ohne Fehler geprüft.', False) if pl['tests'] == 'gruen'
                   else ('Tests rot', f'Beim Prüfen mit dem Installer von Ablago {ablago}{wann} gab es Fehler.', True))
    return aus


def plaketten_html(p: dict) -> str:
    return ''.join(f'<span class="chip plakette{" warn" if warn else ""}" title="{e(erkl)}">{e(text)}</span>' for text, erkl, warn in plaketten_liste(p))


def pruefung_text(p: dict) -> str:
    """Für „Für Fortgeschrittene“: dieselben Plaketten ausgeschrieben, damit die Erklärung nicht nur im Tooltip steht."""
    liste = plaketten_liste(p)
    return '<br>'.join(f'{e(text)} <span class="leise">– {e(erkl)}</span>' for text, erkl, _ in liste) if liste else ''


def downloads_text(n) -> str:
    """Downloads gerundet in Stufen (#156): unter 10 gar nicht, dann „über 10“, „über 100“, „über 1.000“ …"""
    if not isinstance(n, int) or n < 10:
        return ''
    stufe = 10
    while stufe * 10 <= n:
        stufe *= 10
    return f'über {stufe:,}'.replace(',', '.')


def autorseite(name: str, github: str, liste: list) -> str:
    """Alle Pakete eines Autors (#80): erreichbar über den Namen auf jeder Paketseite."""
    kacheln = '\n'.join(kachel(p, 'de', '../../') for p in liste)
    inhalt = (f'    <p class="zurueck"><a href="../../index.html">← Alle Pakete</a></p>\n'
              f'    <h1>Pakete von {e(name)}</h1>\n'
              f'    <p class="leise">{mehrzahl(len(liste), "Paket", "Pakete")} · <a class="gh" href="https://github.com/{e(github)}">GitHub-Profil @{e(github)} ↗</a></p>\n'
              f'    <div class="kacheln">\n{kacheln}\n    </div>\n')
    return seite(f'Pakete von {name} – Ablago-Pakete', inhalt, 2, f'Alle Ablago-Pakete von {name}', ansicht='pakete')



STIL = '''
@font-face { font-family: 'Source Sans 3'; src: url(source-sans-3.woff2) format('woff2'); font-weight: 200 900; font-display: swap; }
:root { --titel: #163A5B; --grund: #F5F7FA; --flaeche: #fff; --tinte: #1c2328; --leise: #5b6670; --linie: #dde2e6; --a: #1F4E79; --auf-a: #fff; --warn: #b26a00; --pflicht: #9a4a00; }
@media (prefers-color-scheme: dark) { :root { --titel: #B9D3EC; --grund: #0F151D; --flaeche: #1d2226; --tinte: #e8ecef; --leise: #9aa5ae; --linie: #2e353a; --a: #8DB8E0; --auf-a: #141A22; --warn: #ffb74d; --pflicht: #ffb74d; } }
* { box-sizing: border-box; }
body { margin: 0; background: var(--grund); color: var(--tinte); font: 17px/1.55 'Source Sans 3', "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }
h1, h2, h3 { color: var(--titel); text-wrap: balance; }
a { color: var(--a); }
.werkzeugzeile { display: flex; justify-content: flex-start; gap: 4px 16px; align-items: center; flex-wrap: wrap; max-width: 1120px; margin: 0 auto; padding: 0 16px 24px; font-size: .95rem; }
.hinweis { background: var(--flaeche); border: 1px solid var(--linie); border-left: 4px solid var(--a); border-radius: 8px; padding: 10px 14px; }
main { max-width: 1120px; margin: 0 auto; padding: 36px 16px 40px; }
/* Unterpunkte des aktuellen Eintrags in der Kopfzeile: ein Kästchen mit Spitze, das unter seinem Eintrag hängt. Nur Farben des
   Rahmens (--ar-…), damit der Block unverändert in den gemeinsamen Rahmen (rahmen.css von dms-website) ziehen kann. */
.ar-mit-unter .ar-innen { position: relative; padding-bottom: 58px; }
.ar-ober, .ar-ober > a { position: relative; }
.ar-ober > a::after { content: ""; position: absolute; z-index: 1; left: 50%; top: calc(100% + 7px); width: 11px; height: 11px; margin-left: -6px; background: var(--ar-grund); border: solid var(--ar-linie); border-width: 1px 0 0 1px; transform: rotate(45deg); }
.ar-kopf .ar-unter { position: absolute; left: 50%; top: calc(100% + 12px); transform: translateX(-50%); display: flex; gap: 4px 20px; margin: 0; padding: 5px 16px 7px; list-style: none; white-space: nowrap; border: 1px solid var(--ar-linie); border-radius: 8px; }
.ar-kopf .ar-unter a { display: inline-block; }
.ar-kopf .ar-unter a[aria-current] { box-shadow: none; background: linear-gradient(var(--ar-akzent) 0 0) bottom / 100% 2px no-repeat; }
@media (max-width: 900px) {
  .ar-ober { position: static; }
  .ar-kopf .ar-unter { left: max(16px, env(safe-area-inset-left, 0px)); right: max(16px, env(safe-area-inset-right, 0px)); top: auto; bottom: 12px; transform: none; justify-content: space-evenly; padding-block: 0; }
  .ar-kopf .ar-unter a { padding-block: 5px 7px; }
}
body.ba-dragging { cursor: col-resize; user-select: none; }
main.breit { max-width: none; padding: 0 0 24px; }
#universum h1 { position: absolute; width: 1px; height: 1px; margin: 0; overflow: hidden; clip-path: inset(50%); }
h1 { font-size: clamp(1.8rem, 4vw, 2.3rem); line-height: 1.2; letter-spacing: -.01em; margin: 0 0 4px; }
.leise { color: var(--leise); }
a.hilfe { display: inline-grid; place-items: center; width: 1.3em; height: 1.3em; margin-left: .3em; border: 1px solid var(--linie); border-radius: 50%; font-size: .8em; font-weight: 700; line-height: 1; color: var(--leise); text-decoration: none; vertical-align: .1em; }
a.hilfe:hover, a.hilfe:focus-visible { color: var(--a); border-color: var(--a); }
.werkzeuge { display: flex; gap: 10px; flex-wrap: wrap; margin: 20px 0; }
.werkzeuge input, .werkzeuge select, dialog input { font: inherit; padding: 8px 10px; border: 1px solid var(--linie); border-radius: 8px; background: var(--flaeche); color: var(--tinte); min-width: 0; }
.werkzeuge input { flex: 1 1 240px; }
.werkzeuge select { flex: 1 1 140px; }
/* Übersicht (#165): kleine Kacheln – Symbol, Name, ein Satz; Umschalter Kacheln/Liste */
section.gruppe { margin-top: 20px; }
section.gruppe > h2 { font-size: 1.15rem; border: 0; padding: 0; margin: 0 0 2px; }
section.gruppe > p.klein { margin: 0 0 10px; }
.kacheln { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px; }
a.kachel { display: grid; align-content: start; grid-template-columns: auto 1fr; gap: 0 10px; background: var(--flaeche); border: 1px solid var(--linie); border-radius: 10px; padding: 10px 12px; color: inherit; text-decoration: none; }
a.kachel:hover, a.kachel:focus-visible { border-color: var(--a); }
.kachel .symbol { grid-row: span 3; width: 36px; height: 36px; border-radius: 9px; font-size: 1.05rem; }
.kachel .name { font-weight: 650; line-height: 1.3; }
.kachel .text, .kachel .unter { grid-column: 2; color: var(--leise); font-size: .86rem; line-height: 1.35; }
.kachel .text { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.kachel .unter { font-size: .78rem; margin-top: 2px; }
.kacheln.liste { grid-template-columns: 1fr; gap: 0; border: 1px solid var(--linie); border-radius: 10px; overflow: hidden; }
.kacheln.liste a.kachel { border: 0; border-radius: 0; border-top: 1px solid var(--linie); padding: 8px 12px; grid-template-columns: auto minmax(8em, 14em) 1fr; align-items: center; }
.kacheln.liste a.kachel:first-child { border-top: 0; }
.kacheln.liste .kachel .symbol { grid-row: auto; width: 28px; height: 28px; font-size: .9rem; border-radius: 7px; }
.kacheln.liste .kachel .text { grid-column: 3; -webkit-line-clamp: 1; }
.kacheln.liste .kachel .unter { grid-column: 2 / -1; }
.kacheln.liste .kachel.mit-marke { padding-bottom: 8px; }
.kacheln.liste .passt-marke { position: static; grid-column: 2 / -1; }
@media (max-width: 560px) { .kacheln.liste a.kachel { grid-template-columns: auto 1fr; } .kacheln.liste .kachel .text { grid-column: 2; } }
.ansicht { display: inline-flex; border: 1px solid var(--linie); border-radius: 8px; overflow: hidden; flex: none; }
.umschalter { font: inherit; padding: 8px 12px; border: 0; background: var(--flaeche); color: var(--leise); cursor: pointer; }
.umschalter + .umschalter { border-left: 1px solid var(--linie); }
.umschalter[aria-pressed="true"] { background: var(--grund); color: var(--tinte); font-weight: 600; }
.umschalter:focus-visible { outline: 2px solid var(--a); outline-offset: -2px; }
.symbol { display: inline-grid; place-items: center; width: 44px; height: 44px; border-radius: 12px; background: var(--a); color: var(--auf-a); font-weight: 700; font-size: 1.3rem; }
.symbol.gross { width: 64px; height: 64px; font-size: 1.8rem; border-radius: 16px; flex: none; }
/* Symbol je Paket (#98): Lucide, eine Farbe für alle; Kürzel (z. B. Sprache) unten rechts */
.symbol.bild { position: relative; }
.symbol svg { width: 55%; height: 55%; display: block; }
.symbol .kuerzel { position: absolute; right: -5px; bottom: -5px; min-width: 1.9em; padding: 1px 3px; border-radius: 6px; background: var(--flaeche); color: var(--tinte); border: 1.5px solid var(--a); font-size: .62rem; font-weight: 700; line-height: 1.2; letter-spacing: .02em; text-align: center; }
.symbol.gross .kuerzel { font-size: .78rem; right: -6px; bottom: -6px; }
.symbol.klein .kuerzel { font-size: .6rem; min-width: 1.8em; right: -7px; bottom: -7px; padding: 0 2px; border-radius: 5px; }
.paketkopf { display: flex; gap: 16px; align-items: flex-start; margin: 8px 0 20px; }
.paketkopf .titel { flex: 1; min-width: 0; }
.paketkopf .kurztext { font-size: 1.08rem; margin: 4px 0; }
.paketkopf .titel { display: grid; grid-template-columns: 1fr auto; grid-template-areas: 'name knopf' 'text text' 'meta meta'; align-items: center; column-gap: 16px; }
.paketkopf h1 { grid-area: name; }
.paketkopf .wege { grid-area: knopf; display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
.paketkopf .kurztext { grid-area: text; }
.paketkopf .titel > .leise { grid-area: meta; }
.paketkopf .wege .knopf { flex: none; white-space: nowrap; padding: 7px 14px; font-size: .95rem; }
.paketkopf h1 { font-size: 1.6rem; }
p.klein { font-size: .9rem; margin: 2px 0; }
a.gh { color: var(--leise); font-size: .9em; text-decoration: none; }
a.gh:hover, a.gh:focus-visible { color: var(--a); text-decoration: underline; }
details.bereich { padding: 0; margin: 10px 0; border-radius: 12px; }
details.bereich > summary { display: flex; align-items: baseline; column-gap: 8px; gap: 10px; flex-wrap: wrap; padding: 12px 16px; cursor: pointer; list-style: none; }
details.bereich > summary::-webkit-details-marker { display: none; }
details.bereich > summary::before { content: "›"; display: inline-block; width: .8em; transition: transform .15s; color: var(--leise); font-weight: 700; }
details.bereich[open] > summary::before { transform: rotate(90deg); }
details.bereich > summary h2 { display: inline; font-size: 1.05rem; font-weight: 650; border: 0; margin: 0; padding: 0; }
details.bereich .kurz { font-size: .92rem; }
details.bereich > .innen { padding: 4px 16px 14px; border-top: 1px solid var(--linie); }
ul.woerter { margin: 4px 0 10px; }
ul.baum { list-style: none; margin: 0; padding-left: 18px; border-left: 1px solid var(--linie); }
ul.baum.wurzel { padding-left: 0; border-left: 0; }
ul.baum li { margin: 2px 0; }
details.sicht { border: 0; padding: 0; margin: 0; background: none; border-radius: 0; }
details.sicht > summary { cursor: pointer; padding: 3px 0; list-style: none; }
details.sicht > summary::-webkit-details-marker { display: none; }
details.sicht > summary::before { content: "›"; display: inline-block; width: .9em; color: var(--leise); font-weight: 700; transition: transform .15s; }
details.sicht[open] > summary::before { transform: rotate(90deg); }
details.sicht > .filter { margin: 2px 0 8px .9em; padding: 6px 10px; border-radius: 8px; background: var(--grund); font-size: .92rem; }
details.sicht > .filter p { margin: 2px 0; }
details.sicht > .filter ul { margin: 2px 0 2px 1.1em; padding: 0; }
details.bereich.klein > summary h2 { font-size: 1rem; color: var(--leise); }
.spalten { display: grid; grid-template-columns: 1fr 1fr; gap: 0 24px; }
/* Was mitkommt (#115, #164): Mappentyp mit einer Zeile, Felder je Zeile mit Art als Kästchen, Pflicht farbig */
details.typ { padding: 6px 10px; }
details.typ > summary { cursor: pointer; list-style: none; }
details.typ > summary::-webkit-details-marker { display: none; }
details.typ > summary::before { content: "›"; display: inline-block; width: 1.1em; color: var(--leise); font-weight: 700; transition: transform .15s; }
details.typ[open] > summary::before { transform: rotate(90deg); }
details.typ > summary::before, details.sicht > summary::before, details.bereich > summary::before { text-align: center; transform-origin: 50% 55%; }
div.sicht.ohne { padding: 3px 0 3px .9em; }
details.typ:target { border-color: var(--a); }
.typtext { display: block; font-size: .9rem; line-height: 1.4; margin: 1px 0 0 1.1em; }
details.sicht .typtext { margin-left: .9em; }
ul.felder { list-style: none; margin: 6px 0 4px; padding: 0; }
ul.felder li { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 8px; padding: 5px 0; border-top: 1px solid var(--linie); font-size: .92rem; }
ul.felder li:first-child { border-top: 0; }
ul.felder .art { font-size: .74rem; padding: 0 6px; border: 1px solid var(--linie); border-radius: 5px; background: var(--grund); color: var(--leise); white-space: nowrap; }
ul.felder .pflicht { font-size: .74rem; font-weight: 650; color: var(--pflicht); }
ul.felder .mehr { flex-basis: 100%; font-size: .86rem; }
p.bezug { margin: 6px 0 2px; font-size: .9rem; }
ul.autos { list-style: none; padding: 0; margin: 4px 0; }
ul.autos > li { padding: 8px 0; border-top: 1px solid var(--linie); }
ul.autos > li:first-child { border-top: 0; }
ul.autos p { margin: 2px 0; }
p.ablauf { font-size: .92rem; }
.unsichtbar { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
section.fluss { margin: 0 0 16px; }
section.fluss h2 { font-size: 1.05rem; border: 0; padding: 0; margin: 0 0 6px; }
.fluss-reihe { display: grid; grid-template-columns: 1fr auto auto auto 1fr; align-items: center; gap: 8px; margin: 6px 0; }
.fluss-reihe ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 4px; }
.fluss-rein { justify-content: flex-end; }
.fluss-reihe li:not(.unsichtbar) { padding: 2px 8px; border: 1px solid var(--linie); border-radius: 999px; background: var(--flaeche); font-size: .88rem; }
.fluss-raus li:not(.unsichtbar) { border-color: var(--a); }
.fluss-mitte { display: flex; flex-direction: column; align-items: center; gap: 2px; margin: 0; text-align: center; font-size: .86rem; max-width: 9em; }
.fluss-reihe .pfeil { color: var(--leise); font-size: 1.3rem; }
@media (max-width: 640px) { .fluss-reihe { grid-template-columns: 1fr; justify-items: center; } .fluss-rein, .fluss-raus { justify-content: center; } .fluss-reihe .pfeil { transform: rotate(90deg); } }
section.bilder { margin: 0 0 16px; }
section.bilder h2 { font-size: 1.05rem; border: 0; padding: 0; margin: 0 0 8px; }
section.bilder .bildreihe { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 12px; }
section.bilder figure { margin: 0; }
section.bilder img { display: block; width: 100%; height: auto; border-radius: 8px; border: 1px solid var(--linie); }
section.bilder figcaption { font-size: .85rem; color: var(--leise, inherit); margin-top: 4px; }
section.anleitung { margin: 0 0 16px; padding: 12px 16px; border-radius: 12px; border: 1px solid var(--linie); background: var(--flaeche); }
section.anleitung h2 { font-size: 1.05rem; border: 0; padding: 0; margin: 0 0 4px; }
section.anleitung ol { margin: 0; padding-left: 1.4em; }
section.anleitung li { margin: 2px 0; }
/* Zusammenhänge als Bild (#115 Punkt 4): Farben aus der Seite, waagerecht scrollbar */
details.bild { margin: 10px 0; }
details.bild > summary { cursor: pointer; font-weight: 600; list-style: none; }
details.bild > summary::-webkit-details-marker { display: none; }
details.bild > summary::before { content: "›"; display: inline-block; width: 1.1em; color: var(--leise); font-weight: 700; transition: transform .15s; text-align: center; transform-origin: 50% 55%; }
details.bild[open] > summary::before { transform: rotate(90deg); }
.bildrahmen:focus-visible { outline: 2px solid var(--a); outline-offset: 2px; }
p.seitlich { display: none; }
@media (max-width: 1000px) { p.seitlich { display: block; } }
.bildrahmen { overflow-x: auto; margin: 8px 0 4px; }
.bildrahmen.gross { background: var(--flaeche); border: 1px solid var(--linie); border-radius: 12px; padding: 8px; }
svg.zusammenhang { display: block; margin: 0 auto; max-width: none; }
svg.zusammenhang .knoten rect { fill: var(--flaeche); stroke: var(--a); stroke-width: 1.5; }
svg.zusammenhang .knoten.fremd rect { fill: var(--grund); stroke: var(--linie); }
svg.zusammenhang text { fill: var(--tinte); text-anchor: middle; font: 600 13px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
svg.zusammenhang text.paket, svg.zusammenhang .fremd text { fill: var(--leise); font-weight: 400; }
svg.zusammenhang text.paket { font-size: 11px; }
svg.zusammenhang .kante { fill: none; stroke: var(--leise); stroke-width: 1.3; }
svg.zusammenhang .kante.bezug { stroke-dasharray: 5 4; }
svg.zusammenhang .spitze { fill: var(--leise); }
.lesehilfe .linie { display: inline-block; width: 26px; vertical-align: middle; border-top: 2px solid var(--leise); }
.lesehilfe .linie.bezug { border-top-style: dashed; }
ul.pakettypen li { margin: 4px 0; }
.passt h3 { font-size: 1rem; margin: 16px 0 8px; }
.passt h3 a.weiter { color: inherit; text-decoration: none; }
.passt h3 a.weiter span { color: var(--leise); font-weight: 700; margin-left: 2px; }
.passt h3 a.weiter:hover, .passt h3 a.weiter:focus-visible { color: var(--a); }
.passt h3 a.weiter:hover span, .passt h3 a.weiter:focus-visible span { color: var(--a); }
.chips { display: flex; flex-wrap: wrap; align-items: center; align-content: flex-start; gap: 6px; margin: 6px 0 0; grid-column: 2; }
.paketkopf .titel > .chips { grid-column: 1 / -1; margin: 4px 0 0; }
.paketkopf .titel > .chips:empty { display: none; }
.chip { display: inline-block; font-size: .78rem; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--linie); color: var(--leise); text-decoration: none; background: var(--grund); }
a.chip:hover, a.chip:focus-visible { border-color: var(--a); color: var(--a); }
/* Plaketten (#24): wie Chips, aber nicht anklickbar; Warnungen in der Warnfarbe */
.paketkopf .titel > .plaketten { grid-column: 1 / -1; margin: 4px 0 0; }
.chip.plakette.warn { border-color: var(--warn); color: var(--warn); }
.kachel { position: relative; }
.kachel.mit-marke { padding-bottom: 32px; }
/* Passt zu meinem DMS (#84): fester Platz unten rechts, Punkt + Text – bewusst anders als die Kategorie-Chips */
.passt-marke { position: absolute; right: 12px; bottom: 8px; font-size: .82rem; font-weight: 600; display: inline-flex; align-items: center; gap: 6px; }
.passt-marke::before { content: ""; width: 9px; height: 9px; border-radius: 50%; background: currentColor; }
.passt-marke.ja { color: #2e7d32; }
.passt-marke.aelter { color: #b26a00; }
.passt-marke.nein { color: #c62828; }
@media (prefers-color-scheme: dark) { .passt-marke.ja { color: #81c784; } .passt-marke.aelter { color: #ffb74d; } .passt-marke.nein { color: #ef9a9a; } }
.mehr-filter { margin: -8px 0 22px; }
.mehr-filter > summary { cursor: pointer; color: var(--a); width: max-content; padding: 4px 0; }
.mehr-filter .werkzeuge { margin: 10px 0; }
.mehr-filter .haken { display: flex; gap: 6px; align-items: center; margin: 8px 0; }
.dmsversion { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; }
.dmsversion input#dms-version { font: inherit; padding: 6px 10px; border: 1px solid var(--linie); border-radius: 8px; background: var(--flaeche); color: var(--tinte); width: 9em; }
.dmsversion .haken { display: inline-flex; gap: 6px; align-items: center; }
.dms-passt:empty { display: none; }
.dms-passt { margin: 0 0 16px; padding: 12px 16px; border-radius: 12px; border: 1px solid var(--linie); background: var(--flaeche); }
.dms-passt.ja { padding: 6px 12px; font-size: .92rem; }
.dms-passt.warn { border-color: var(--warn); }
.dms-passt p { margin: 4px 0; }
.dms-passt .aelter-link { font-size: .9rem; }
.dms-passt input { font: inherit; padding: 4px 8px; border: 1px solid var(--linie); border-radius: 8px; background: var(--grund); color: var(--tinte); width: 8em; }
.minis { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; }
a.mini { display: flex; gap: 10px; align-items: flex-start; background: var(--flaeche); border: 1px solid var(--linie); border-radius: 10px; padding: 10px 12px; color: inherit; text-decoration: none; font-size: .92rem; }
a.mini:hover, a.mini:focus-visible { border-color: var(--a); }
.kurzfassung { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.symbol.klein { width: 32px; height: 32px; font-size: 1rem; border-radius: 8px; flex: none; }
@media (max-width: 640px) { .paketkopf { gap: 12px; } .paketkopf .titel { grid-template-columns: 1fr; grid-template-areas: 'name' 'text' 'meta' 'knopf'; } .paketkopf .wege { flex-direction: column-reverse; margin-top: 12px; } .paketkopf .wege .knopf { text-align: center; } .paketkopf .symbol.gross { width: 48px; height: 48px; font-size: 1.4rem; } .spalten { grid-template-columns: 1fr; } }
.knoepfe { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 12px 0; }
.knopf { display: inline-block; font: inherit; font-weight: 600; padding: 8px 14px; border-radius: 8px; border: 1px solid var(--linie); background: var(--flaeche); color: var(--tinte); text-decoration: none; cursor: pointer; }
.knopf.primaer { background: var(--a); border-color: var(--a); color: var(--auf-a); }
.textknopf { font: inherit; background: none; border: 0; padding: 0; color: var(--a); cursor: pointer; font-weight: 600; }
.eckdaten { display: grid; grid-template-columns: max-content 1fr; gap: 6px 16px; background: var(--flaeche); border: 1px solid var(--linie); border-radius: 12px; padding: 16px; }
.eckdaten dt { color: var(--leise); }
.eckdaten dd { margin: 0; min-width: 0; overflow-wrap: anywhere; }
section { margin-top: 28px; }
section h2 { font-size: 1.3rem; border-bottom: 1px solid var(--linie); padding-bottom: 4px; }
details { background: var(--flaeche); border: 1px solid var(--linie); border-radius: 8px; padding: 8px 12px; margin: 6px 0; }
.tabelle { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: 6px 10px; border-bottom: 1px solid var(--linie); }
.readme img { max-width: 100%; }
.readme table { display: block; overflow-x: auto; }
code { font-size: .92em; overflow-wrap: anywhere; }
pre { overflow-x: auto; max-width: 100%; }
.leerhinweis { color: var(--leise); }
dialog { border: 1px solid var(--linie); border-radius: 12px; background: var(--flaeche); color: var(--tinte); max-width: min(520px, calc(100vw - 32px)); }
dialog input { width: 100%; }
.stapel { display: flex; flex-direction: column; gap: 10px; }
.fehler { color: #c62828; margin: 0; }
@media (max-width: 560px) { .eckdaten { grid-template-columns: 1fr; } .eckdaten dt { margin-top: 6px; } }
'''

SKRIPT = '''
// Katalog-Webseite der DMS-Registry: Suche/Filter und „In meinem DMS installieren“.
// Die Adresse des eigenen DMS bleibt nur in diesem Browser (localStorage).
// Sprung auf einen Mappentyp (#typ-…, #115): Bereich und Zeile aufklappen, damit man ihn sieht.
(function () {
  function oeffne() {
    var id = decodeURIComponent(location.hash.slice(1));
    if (id.indexOf('typ-') !== 0) return;
    var z = document.getElementById(id);
    for (var x = z; x; x = x.parentElement) if (x.tagName === 'DETAILS') x.open = true;
    if (z) z.scrollIntoView();
  }
  window.addEventListener('hashchange', oeffne);
  document.addEventListener('DOMContentLoaded', oeffne);
})();
(function () {
  var SCHLUESSEL = 'dms-adresse';
  function lies() { try { return localStorage.getItem(SCHLUESSEL) || ''; } catch (e) { return ''; } }
  function merke(a) { try { localStorage.setItem(SCHLUESSEL, a); } catch (e) { /* nur jetzt */ } }
  function gueltig(a) { try { var u = new URL(a); return (u.protocol === 'http:' || u.protocol === 'https:') && !!u.host; } catch (e) { return false; } }
  function frage(danach) {
    var d = document.getElementById('dms-dialog'), i = document.getElementById('dms-url'), f = document.getElementById('dms-fehler');
    i.value = lies(); f.hidden = true;
    d.onclose = function () {
      if (d.returnValue !== 'ok') return;
      var a = i.value.trim().replace(/\\/+$/, '');
      if (!gueltig(a)) { f.hidden = false; d.showModal(); return; }
      merke(a); if (danach) danach(a);
    };
    d.showModal();
  }
  function oeffne(was) {
    var los = function (a) { location.href = a + '/werkbank/pakete?installieren=' + encodeURIComponent(was); };
    var a = lies();
    if (gueltig(a)) los(a); else frage(los);
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-installieren]');
    if (b) { e.preventDefault(); oeffne(b.getAttribute('data-installieren')); return; }
    if (e.target.closest('[data-dms-adresse]')) { e.preventDefault(); frage(null); }
  });
  // Passt das Paket zu meinem DMS? (#84) Die Version kommt aus dem Fragment #dms=… (Link aus dem DMS,
  // motom001/dms#622) oder wird eingetippt – sie bleibt nur in diesem Browser und geht an keinen Server.
  var BEREICH = /^(>=|>|=|\\^|~)?(\\d+\\.\\d+\\.\\d+)( <(\\d+\\.\\d+\\.\\d+))?$/, VERSION = /^\\d+\\.\\d+\\.\\d+$/, VSCHL = 'dms-version';
  var EN = document.documentElement.lang === 'en';
  function teile(v) { return v.split('.').map(function (x) { return parseInt(x, 10) || 0; }); }
  function vergleiche(a, b) { var x = teile(a), y = teile(b); for (var i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] - y[i]; return 0; }
  function passt(v, bereich) {
    var m = BEREICH.exec((bereich || '').trim()); if (!m) return false;
    var op = m[1] || '=', basis = m[2], ober = m[4], c = vergleiche(v, basis), b = teile(basis), ok;
    if (op === '>=') ok = c >= 0; else if (op === '>') ok = c > 0;
    else if (op === '^') ok = c >= 0 && (b[0] > 0 ? vergleiche(v, (b[0] + 1) + '.0.0') < 0 : vergleiche(v, '0.' + (b[1] + 1) + '.0') < 0);
    else if (op === '~') ok = c >= 0 && vergleiche(v, b[0] + '.' + (b[1] + 1) + '.0') < 0;
    else ok = c === 0;
    return ok && (!ober || vergleiche(v, ober) < 0);
  }
  function mindestens(bereich) { var m = BEREICH.exec((bereich || '').trim()); return m ? m[2] : bereich; }
  function liesVersion() { try { var v = localStorage.getItem(VSCHL) || ''; return VERSION.test(v) ? v : ''; } catch (e) { return ''; } }
  function merkeVersion(v) { try { if (v) localStorage.setItem(VSCHL, v); else localStorage.removeItem(VSCHL); } catch (e) { /* nur jetzt */ } }
  (function ausFragment() {
    var m = /(?:^#|&)dms=(\\d+\\.\\d+\\.\\d+)(?:&|$)/.exec(location.hash);
    if (!m) return;
    merkeVersion(m[1]);
    // Fragment wieder entfernen, damit die Version nicht mit einem geteilten Link weitergegeben wird.
    try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* egal */ }
  })();
  // Für sammeldatei.js (läuft nach dms.js): dieselbe gemerkte Version, kein zweites Lesen der Adresse.
  window.dmsVersion = { lies: liesVersion, merke: merkeVersion };
  // Ergebnis je Paket: ja (neueste Version passt) · aelter (eine ältere passt) · nein; null ohne Version.
  function pruefe(versionen, dms) {
    if (!dms) return null;
    if (passt(dms, versionen[0][1])) return { fall: 'ja', version: versionen[0][0] };
    for (var i = 1; i < versionen.length; i++) if (passt(dms, versionen[i][1])) return { fall: 'aelter', version: versionen[i][0], neu: versionen[0] };
    return { fall: 'nein', neu: versionen[0] };
  }
  function marke(r) {
    if (!r) return '';
    if (r.fall === 'ja') return EN ? 'fits your Ablago' : 'passt zu deinem Ablago';
    if (r.fall === 'aelter') return EN ? 'Ablago update recommended' : 'Ablago-Update empfohlen';
    return (EN ? 'needs Ablago ' : 'braucht Ablago ') + mindestens(r.neu[1]) + (EN ? '+' : ' oder neuer');
  }
  var suche = document.getElementById('suche'), art = document.getElementById('art'), kat = document.getElementById('kategorie'),
      autor = document.getElementById('autor'), vfeld = document.getElementById('dms-version'), nur = document.getElementById('nur-passend'),
      lokal = document.getElementById('nur-lokal');
  function filtern() {
    var q = (suche.value || '').trim().toLowerCase(), a = art.value, k = kat ? kat.value : '', au = autor ? autor.value : '', n = 0;
    var dms = vfeld && VERSION.test(vfeld.value.trim()) ? vfeld.value.trim() : '';
    if (nur) { nur.disabled = !dms; if (!dms) nur.checked = false; }
    document.querySelectorAll('.kachel').forEach(function (el) {
      var r = el.dataset.versionen ? pruefe(JSON.parse(el.dataset.versionen), dms) : null, m = el.querySelector('.passt-marke');
      if (m) { m.hidden = !r; m.textContent = marke(r); m.className = 'passt-marke' + (r ? ' ' + r.fall : ''); el.classList.toggle('mit-marke', !!r); }
      // Sprachen und Ergänzungen (#165) nur mit Suche oder passendem Filter „Paketart“.
      var gefiltert = !!(q || a || k || au || (nur && nur.checked) || (lokal && lokal.checked));
      var sichtbar = (!el.dataset.versteckt || !!q || a === el.dataset.art) && (!el.dataset.anfang || gefiltert);
      var ok = sichtbar && (!q || el.dataset.suche.indexOf(q) >= 0) && (!a || el.dataset.art === a)
        && (!k || (' ' + el.dataset.kategorien + ' ').indexOf(' ' + k + ' ') >= 0) && (!au || el.dataset.autor === au)
        && (!(nur && nur.checked) || (r && r.fall === 'ja')) && (!(lokal && lokal.checked) || el.dataset.netz === 'lokal');
      el.hidden = !ok; if (ok && el.closest('#alle')) n++;
    });
    // „Für den Anfang“ nur ohne Suche und Filter – sonst stünden Treffer doppelt da.
    var anfang = document.getElementById('anfang'), gefiltert = !!(q || a || k || au || (nur && nur.checked) || (lokal && lokal.checked));
    var mitAnfang = anfang && !!anfang.querySelector('.kachel');
    if (mitAnfang) anfang.hidden = gefiltert;
    var at = document.getElementById('alle-text'); if (at) at.hidden = gefiltert;
    var titel = document.getElementById('alle-titel'); if (titel) titel.textContent = mitAnfang && !gefiltert ? titel.dataset.weitere : titel.dataset.alle;
    document.getElementById('keine').hidden = n > 0;
    // Kategorie und Autor stehen in der Adresse (teilbar, Zurück im Browser); die DMS-Version nie.
    var p = new URLSearchParams(location.search);
    if (k) p.set('kategorie', k); else p.delete('kategorie');
    if (au) p.set('autor', au); else p.delete('autor');
    if (a) p.set('art', a); else p.delete('art');
    var ziel = location.pathname + (p.toString() ? '?' + p.toString() : '');
    if (ziel !== location.pathname + location.search) { try { history.replaceState(null, '', ziel); } catch (e) { /* egal */ } }
  }
  if (suche) {
    var p = new URLSearchParams(location.search);
    if (kat && p.get('kategorie')) kat.value = p.get('kategorie');
    if (autor && p.get('autor')) autor.value = p.get('autor');
    if (art && p.get('art')) art.value = p.get('art');
    // Kacheln oder Liste (#165): bleibt nur in diesem Browser.
    var ANSICHT = 'katalog-ansicht';
    function ansicht(w) {
      document.querySelectorAll('.kacheln').forEach(function (x) { x.classList.toggle('liste', w === 'liste'); });
      document.querySelectorAll('.umschalter').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.ansicht === w)); });
    }
    try { ansicht(localStorage.getItem(ANSICHT) === 'liste' ? 'liste' : 'kacheln'); } catch (e) { ansicht('kacheln'); }
    document.querySelectorAll('.umschalter').forEach(function (b) { b.addEventListener('click', function () {
      ansicht(b.dataset.ansicht); try { localStorage.setItem(ANSICHT, b.dataset.ansicht); } catch (e) { /* nur jetzt */ }
    }); });
    if (vfeld) vfeld.value = liesVersion();
    // Ist einer der seltenen Filter gesetzt (Link mit ?autor= oder ?art=), steht er offen da.
    var mehr = document.getElementById('mehr-filter'); if (mehr && ((autor && autor.value) || (art && art.value))) mehr.open = true;
    [suche, art, kat, autor, vfeld, nur, lokal].forEach(function (x) { if (x) x.addEventListener(x.tagName === 'INPUT' && x.type !== 'checkbox' ? 'input' : 'change', function () {
      if (x === vfeld) { var w = vfeld.value.trim(); if (!w || VERSION.test(w)) merkeVersion(w); }
      filtern();
    }); });
    filtern();
  }
  // Paketseite: Hinweis „passt / ältere Version / braucht neueres DMS“ unter dem Kopf.
  var kopf = document.querySelector('.paketkopf[data-versionen]'), feld = document.getElementById('dms-passt'),
      frage = document.getElementById('dms-frage');
  function zeigePaket() {
    var versionen = JSON.parse(kopf.dataset.versionen), dms = liesVersion(), r = pruefe(versionen, dms), id = kopf.dataset.paket;
    var knopf = kopf.querySelector('.installieren');
    feld.className = 'dms-passt'; feld.textContent = ''; if (knopf) knopf.hidden = false;
    if (frage) { frage.textContent = ''; frage.hidden = !!r; }
    if (!r) {
      if (!frage) return;
      // Kommt jemand nicht aus Ablago, fragt erst der Teil für Fortgeschrittene nach der Version.
      frage.innerHTML = '<p class="leise">Passt das Paket zu deinem Ablago? Deine Ablago-Version: <input id="dms-version-paket" inputmode="decimal" placeholder="z. B. 0.144.2" aria-label="Deine Ablago-Version"> <span class="klein">(steht in Ablago unter „Über Ablago“, bleibt nur in diesem Browser)</span></p>';
      var i = document.getElementById('dms-version-paket');
      i.addEventListener('change', function () { var w = i.value.trim(); if (VERSION.test(w)) { merkeVersion(w); zeigePaket(); } });
      return;
    }
    var aendern = ' <a href="#" data-dms-version-aendern>ändern</a>';
    if (r.fall === 'ja') { feld.className += ' ja'; feld.innerHTML = 'Passt zu deinem Ablago ' + dms + '.' + aendern; return; }
    if (knopf) knopf.hidden = true;
    feld.className += ' warn';
    var html = '<p><strong>Für Version ' + r.neu[0] + ' brauchst du Ablago ' + mindestens(r.neu[1]) + ' oder neuer</strong> – du hast ' + dms + '.' + aendern + '</p>'
      + '<p>Aktualisiere dein Ablago, damit du dieses Paket mit allen Verbesserungen und Fehlerbehebungen nutzen kannst.</p>'
      + '<p><a class="knopf primaer" href="'''+HANDBUCH_AKTUALISIEREN+'''">So aktualisierst du dein Ablago →</a></p>';
    if (r.fall === 'aelter') html += '<p class="aelter-link"><a href="#" data-installieren="' + id + '@' + r.version + '">Ältere Version ' + r.version + ' trotzdem installieren</a> <span class="leise">– ihr fehlen Verbesserungen und Fehlerbehebungen. Nach Ablago-Update holst du die neue Version über die Paketverwaltung nach.</span></p>';
    feld.innerHTML = html;
  }
  if (kopf && feld) {
    feld.addEventListener('click', function (e) { if (e.target.closest('[data-dms-version-aendern]')) { e.preventDefault(); merkeVersion(''); zeigePaket(); } });
    zeigePaket();
  }
})();
'''


# Sammeldatei (motom001/dms#461): Auswahl, Abhängigkeiten und ZIP – alles im Browser aus katalog.json und archive/.
# Format und Prüfung wie werkzeuge/sammeldatei.py (Referenz) und schema/sammeldatei.schema.json.
SAMMEL_INHALT = r'''    <h1>Pakete herunterladen</h1>
    <p><strong>Für Ablago ohne Internetzugang:</strong> mehrere Pakete als eine Datei, die du in Ablago hochlädst.</p>
    <p class="leise">Kommt dein Ablago nicht ins Internet? Wähle hier die Pakete aus und lade sie als <strong>eine Sammeldatei</strong> herunter.
      In Ablago lädst du sie unter <strong>Werkbank → Pakete → „Ohne Internet …“</strong> hoch (oder im Einrichtungsassistenten, Schritt „Pakete dazuholen“).
      Ablago prüft jedes Paket gegen seine Prüfsumme und installiert dann eins nach dem anderen.</p>
    <noscript><p class="fehler">Die Sammeldatei entsteht in deinem Browser – dafür braucht die Seite JavaScript.</p></noscript>
    <form id="sammel" class="stapel" hidden>
      <div class="sammel-dms">
        <label for="dms-version"><strong>Ablago-Version</strong> <span class="leise">– dazu passende Paketversionen</span></label>
        <input id="dms-version" inputmode="decimal" placeholder="z. B. 0.107.1" pattern="\d+\.\d+\.\d+" autocomplete="off" aria-describedby="dms-version-hilfe">
        <p id="dms-version-hilfe" class="leise klein">Steht in Ablago unter „Über Ablago“ (der Link aus Ablago bringt sie mit). Sie bleibt nur in diesem Browser. Vorgabe: die neueste Version. Leer: die neueste Version jedes Pakets.</p>
      </div>
      <fieldset class="sammel-pakete"><legend><strong>Pakete</strong> <span class="leise">– Abhängigkeiten kommen automatisch mit</span></legend>
        <ul id="sammel-liste" class="sammel-liste"></ul>
      </fieldset>
      <div id="sammel-probleme" class="hinweis-warn" role="status" hidden></div>
      <div class="knoepfe"><button type="submit" class="knopf primaer" id="sammel-los">Sammeldatei herunterladen</button><span id="sammel-zusammenfassung" class="leise"></span></div>
      <div id="sammel-ergebnis" role="status" aria-live="polite"></div>
    </form>
    <p id="sammel-laden" class="leise">Lade den Katalog …</p>
    <section><h2>So prüft Ablago die Sammeldatei</h2>
      <ul>
        <li>Die Sammeldatei enthält die Archive aus diesem Katalog Byte für Byte unverändert, dazu das Verzeichnis <code>sammeldatei.json</code> mit Größe und SHA-256 je Archiv und eine Kopie des signierten Katalogs (<code>katalog.json</code> mit <code>katalog.sig</code>). Diese Seite prüft jedes Archiv schon beim Zusammenstellen gegen <code>katalog.json</code>.</li>
        <li>Ablago nimmt die Datei nur an, wenn jedes Archiv genau zu seiner Prüfsumme passt, nichts anderes darin liegt und jedes Paket gültig ist – sonst installiert es gar nichts. Kennt es den offiziellen Katalog schon, vergleicht es die Prüfsummen auch damit.</li>
        <li>Ablago prüft die Signatur des Katalogs auch ohne Internet. Ist sie gültig und steht jedes Archiv mit seiner Prüfsumme darin, zeigt es „aus dem offiziellen Katalog vom …“, und du musst die Herkunft nicht bestätigen. Ist der Katalog nicht signiert, beweisen die Prüfsummen nur, dass die Datei vollständig und unverändert ist – nicht, wer sie zusammengestellt hat; dann bestätigst du die Herkunft in Ablago. Zum Vergleich zeigt diese Seite den SHA-256 der ganzen Datei, Ablago nach dem Hochladen ebenfalls.</li>
        <li>Rechte von Paketen mit Code bestätigst du in Ablago je Paket – eine Sammelbestätigung gibt es nicht.</li>
      </ul>
    </section>
'''


def sammelseite() -> str:
    return seite('Pakete herunterladen – Ablago-Pakete', SAMMEL_INHALT, 0, 'Mehrere Pakete als eine Sammeldatei für Ablago ohne Internet', skripte=('sammeldatei.js',))


SAMMEL_STIL = '''
[hidden] { display: none !important; }
.knopf:disabled { opacity: .5; cursor: not-allowed; }
.sammel-dms { display: grid; gap: 4px; max-width: 420px; }
.sammel-dms input { font: inherit; padding: 8px 10px; border: 1px solid var(--linie); border-radius: 8px; background: var(--flaeche); color: var(--tinte); min-width: 0; }
.klein { font-size: .9rem; margin: 0; }
fieldset.sammel-pakete { border: 0; padding: 0; margin: 0; min-width: 0; }
.sammel-liste { list-style: none; padding: 0; margin: 8px 0 0; display: grid; gap: 8px; }
.sammel-liste li { background: var(--flaeche); border: 1px solid var(--linie); border-radius: 10px; padding: 10px 12px; min-width: 0; }
.sammel-liste li.an { border-color: var(--a); }
.sammel-liste label { display: flex; gap: 10px; align-items: flex-start; cursor: pointer; }
.sammel-liste input { margin-top: 5px; flex: none; }
.sammel-liste .unter { display: block; color: var(--leise); font-size: .92rem; overflow-wrap: anywhere; }
.marke-mit { display: inline-block; font-size: .8rem; font-weight: 600; border-radius: 999px; padding: 1px 8px; background: var(--grund); border: 1px solid var(--linie); color: var(--leise); }
.hinweis-warn { border-left: 4px solid var(--warn); background: var(--flaeche); padding: 8px 12px; border-radius: 8px; }
.hinweis-warn ul { margin: 0; padding-left: 18px; }
#sammel-ergebnis code { overflow-wrap: anywhere; word-break: break-all; }
'''


SAMMEL_SKRIPT = r'''
// Sammeldatei im Browser (motom001/dms#461): wie werkzeuge/sammeldatei.py – Auswahl samt Abhängigkeiten,
// passend zur DMS-Version; jedes Archiv gegen katalog.json geprüft; ZIP mit sammeldatei.json, LIESMICH.txt,
// dem signierten Katalog (katalog.json und katalog.sig Byte für Byte, #74) und den Archiven unter pakete/.
// Es wird nichts hochgeladen; die Datei entsteht nur in diesem Browser. Die DMS-Version kommt aus dms.js
// (Fragment #dms=…, gemerkt nur in diesem Browser) – die Adresse liest diese Seite selbst nicht.
(function () {
  var VORAUSWAHL = ['texterkennung', 'benachrichtigungen'];
  var KATALOG_URL = 'https://catalog.ablago.app/katalog.json';
  var BEREICH = /^(>=|>|=|\^|~)?(\d+\.\d+\.\d+)( <(\d+\.\d+\.\d+))?$/;
  var VERSION = /^\d+\.\d+\.\d+$/;
  var katalog = null, katalogRoh = null, signatur = null, gewaehlt = [];
  function teile(v) { return v.split('.').map(function (x) { return parseInt(x, 10) || 0; }); }
  function vergleiche(a, b) { var x = teile(a), y = teile(b); for (var i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] - y[i]; return 0; }
  function passt(v, bereich) {
    var m = BEREICH.exec((bereich || '').trim()); if (!m) return false;
    var op = m[1] || '=', basis = m[2], ober = m[4], c = vergleiche(v, basis), b = teile(basis), ok;
    if (op === '>=') ok = c >= 0; else if (op === '>') ok = c > 0;
    else if (op === '^') ok = c >= 0 && (b[0] > 0 ? vergleiche(v, (b[0] + 1) + '.0.0') < 0 : vergleiche(v, '0.' + (b[1] + 1) + '.0') < 0);
    else if (op === '~') ok = c >= 0 && vergleiche(v, b[0] + '.' + (b[1] + 1) + '.0') < 0;
    else ok = c === 0;
    return ok && (!ober || vergleiche(v, ober) < 0);
  }
  function dmsPasst(dms, bereich) { return !dms || passt(dms, bereich); }
  function paket(id) { return katalog.pakete.filter(function (p) { return p.id === id; })[0]; }
  // Archiv auf dieser Seite (#133): spiegel, in älteren Katalogen ein relatives archiv. Releases (#156) lassen sich aus
  // dem Browser nicht abrufen – Versionen ohne Spiegel kommen nicht in die Sammeldatei.
  function lokal(v) { return v.spiegel || (v.archiv && v.archiv.indexOf('://') < 0 ? v.archiv : null); }
  function neueste(p, bereich, dms) {
    return p.versionen.slice().sort(function (a, b) { return vergleiche(b.version, a.version); })
      .filter(function (v) { return lokal(v) && (!bereich || passt(v.version, bereich)) && dmsPasst(dms, v.dms); })[0];
  }
  // Wie auswahlMitAbhaengigkeiten im DMS: neueste passende Version, Abhängigkeiten mit, Abhängigkeiten zuerst.
  function plane(ids, dms) {
    var plan = {}, reihe = [], probleme = [];
    function name(id) { var p = paket(id); return p ? p.name : id; }
    function nimm(id, bereich, von) {
      if (plan[id]) {
        if (!von) plan[id].gewaehlt = true;
        else { if (plan[id].fuer.indexOf(von) < 0) plan[id].fuer.push(von); if (bereich && !passt(plan[id].v.version, bereich)) probleme.push('„' + name(von) + '“ braucht „' + plan[id].name + '“ ' + bereich + ', gewählt ist ' + plan[id].v.version + '.'); }
        return;
      }
      var p = paket(id);
      if (!p) { probleme.push('„' + name(von) + '“ braucht „' + id + '“ – das gibt es im Katalog nicht.'); return; }
      var v = neueste(p, bereich, dms);
      if (!v) { probleme.push(von ? '„' + name(von) + '“ braucht „' + p.name + '“ ' + bereich + '; dazu passt keine Version für Ablago ' + dms + '.' : '„' + p.name + '“: Die aktuelle Version braucht ein neueres Ablago als ' + dms + '. Ältere Versionen lädst du einzeln auf der Paketseite herunter (Alle Versionen).'); return; }
      plan[id] = { id: id, name: p.name, v: v, gewaehlt: !von, fuer: von ? [von] : [] };
      Object.keys(v.abhaengigkeiten || {}).forEach(function (a) { nimm(a, v.abhaengigkeiten[a], id); });
    }
    ids.forEach(function (id) { nimm(id, null, null); });
    var fertig = {}, unterwegs = {};
    function besuche(id) {
      if (fertig[id]) return true; if (unterwegs[id]) return false; unterwegs[id] = true;
      var ok = Object.keys(plan[id].v.abhaengigkeiten || {}).every(function (a) { return !plan[a] || besuche(a); });
      if (!ok) return false; delete unterwegs[id]; fertig[id] = true; reihe.push(plan[id]); return true;
    }
    if (!Object.keys(plan).every(besuche)) probleme.push('Die Abhängigkeiten bilden einen Kreis.');
    return { pakete: reihe, probleme: probleme, plan: plan };
  }
  function el(tag, attr, kinder) {
    var e = document.createElement(tag);
    Object.keys(attr || {}).forEach(function (k) { if (k === 'text') e.textContent = attr[k]; else if (k === 'className') e.className = attr[k]; else e.setAttribute(k, attr[k]); });
    (kinder || []).forEach(function (k) { if (k) e.appendChild(typeof k === 'string' ? document.createTextNode(k) : k); });
    return e;
  }
  function dmsVersion() { var w = document.getElementById('dms-version').value.trim(); return VERSION.test(w) ? w : null; }
  function zeichne() {
    // Gewählte Pakete ohne passende Version für diese DMS-Version zählen nicht (die Wahl bleibt für eine andere Version).
    var dms = dmsVersion(), wirksam = gewaehlt.filter(function (id) { return neueste(paket(id), null, dms); });
    var r = plane(wirksam, dms), liste = document.getElementById('sammel-liste');
    liste.textContent = '';
    katalog.pakete.slice().sort(function (a, b) { return (VORAUSWAHL.indexOf(b.id) >= 0) - (VORAUSWAHL.indexOf(a.id) >= 0) || a.name.localeCompare(b.name, 'de'); }).forEach(function (p) {
      var v = neueste(p, null, dms), im = r.plan[p.id], mit = im && !im.gewaehlt, an = wirksam.indexOf(p.id) >= 0 || mit;
      var box = el('input', { type: 'checkbox', id: 'p-' + p.id });
      box.checked = an; box.disabled = !v || mit;
      box.addEventListener('change', function () { document.getElementById('sammel-ergebnis').textContent = ''; if (box.checked) gewaehlt.push(p.id); else gewaehlt = gewaehlt.filter(function (x) { return x !== p.id; }); zeichne(); });
      var zeige = (im && im.v) || v || p.versionen[0];
      var unter = !v ? 'Braucht Ablago ' + p.versionen[0].dms + (dms ? ' – du hast ' + dms + '.' : '.') : ({ netz: 'Helfer mit Internet – Ablago installiert ihn nur, wenn ihr das Internet erlaubt habt.', lokal: 'Helfer, der nur hier arbeitet – nichts verlässt Ablago.' }[zeige.stufe] || (zeige.code ? 'Enthält Code.' : 'Nur Vorlagen – legt Mappentypen und Ansichten an.'));
      var empfohlen = VORAUSWAHL.indexOf(p.id) >= 0 && v;
      liste.appendChild(el('li', { className: an ? 'an' : '' }, [el('label', { for: 'p-' + p.id }, [box, el('span', {}, [
        el('strong', { text: p.name }), ' ', el('span', { className: 'leise', text: zeige.version }),
        mit ? ' ' : null, mit ? el('span', { className: 'marke-mit', text: 'kommt mit – gebraucht von ' + im.fuer.map(function (f) { return r.plan[f] ? r.plan[f].name : f; }).join(', ') }) : null,
        empfohlen ? ' ' : null, empfohlen ? el('span', { className: 'marke-mit', text: 'empfohlen' }) : null,
        el('span', { className: 'unter', text: p.beschreibung }), el('span', { className: 'unter', text: unter }),
      ])])]));
    });
    var pr = document.getElementById('sammel-probleme');
    pr.hidden = !r.probleme.length; pr.textContent = '';
    if (r.probleme.length) pr.appendChild(el('ul', {}, r.probleme.map(function (x) { return el('li', { text: x }); })));
    var groesse = r.pakete.reduce(function (n, x) { return n + x.v.groesse; }, 0);
    document.getElementById('sammel-zusammenfassung').textContent = r.pakete.length ? r.pakete.length + (r.pakete.length === 1 ? ' Paket' : ' Pakete') + ', etwa ' + (groesse / 1048576).toFixed(1).replace('.', ',') + ' MB' : 'Noch nichts gewählt.';
    document.getElementById('sammel-los').disabled = !r.pakete.length || r.probleme.length > 0;
    return r;
  }
  // ---- ZIP (gespeichert, ohne Kompression; die Archive sind schon komprimiert) ----
  var CRC = (function () { var t = new Uint32Array(256); for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  function crc32(b) { var c = 0xffffffff; for (var i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
  function zip(dateien) {
    var teile = [], zentral = [], versatz = 0, enc = new TextEncoder();
    dateien.forEach(function (d) {
      var name = enc.encode(d.name), crc = crc32(d.daten), n = d.daten.length;
      var k = new DataView(new ArrayBuffer(30));
      k.setUint32(0, 0x04034b50, true); k.setUint16(4, 20, true); k.setUint16(6, 0x0800, true); k.setUint16(8, 0, true);
      k.setUint16(10, 0, true); k.setUint16(12, 33, true); k.setUint32(14, crc, true); k.setUint32(18, n, true); k.setUint32(22, n, true);
      k.setUint16(26, name.length, true); k.setUint16(28, 0, true);
      var z = new DataView(new ArrayBuffer(46));
      z.setUint32(0, 0x02014b50, true); z.setUint16(4, 20, true); z.setUint16(6, 20, true); z.setUint16(8, 0x0800, true); z.setUint16(10, 0, true);
      z.setUint16(12, 0, true); z.setUint16(14, 33, true); z.setUint32(16, crc, true); z.setUint32(20, n, true); z.setUint32(24, n, true);
      z.setUint16(28, name.length, true); z.setUint32(42, versatz, true);
      teile.push(k.buffer, name, d.daten); zentral.push(z.buffer, name);
      versatz += 30 + name.length + n;
    });
    var groesse = zentral.reduce(function (s, x) { return s + x.byteLength; }, 0);
    var e = new DataView(new ArrayBuffer(22));
    e.setUint32(0, 0x06054b50, true); e.setUint16(8, dateien.length, true); e.setUint16(10, dateien.length, true); e.setUint32(12, groesse, true); e.setUint32(16, versatz, true);
    return new Blob(teile.concat(zentral, [e.buffer]), { type: 'application/zip' });
  }
  function hex(buf) { return Array.prototype.map.call(new Uint8Array(buf), function (x) { return ('0' + x.toString(16)).slice(-2); }).join(''); }
  var LIESMICH = 'Sammeldatei für Ablago\n=======================\n\nDiese Datei enthält mehrere Pakete aus dem Paketkatalog des Ablago-Projekts\n(https://catalog.ablago.app/) – für Ablago ohne Internet.\n\nSo installierst du sie:\n  Werkbank → Pakete → „Ohne Internet …“ → Sammeldatei wählen\n  (oder im Einrichtungsassistenten, Schritt „Pakete dazuholen“).\n\nAblago prüft vorher jedes Paket gegen die Prüfsumme in sammeldatei.json und\ninstalliert dann Paket für Paket; Rechte von Paketen mit Code bestätigst du einzeln.\nEntpacken musst du nichts.\n';
  async function herunterladen(ev) {
    ev.preventDefault();
    var r = zeichne(), aus = document.getElementById('sammel-ergebnis'), knopf = document.getElementById('sammel-los');
    if (!r.pakete.length || r.probleme.length) return;
    if (!window.crypto || !crypto.subtle) { aus.textContent = 'Dein Browser kann hier keine Prüfsummen berechnen (nur über https).'; return; }
    knopf.disabled = true; aus.textContent = 'Lade und prüfe die Pakete …';
    try {
      var dateien = [], eintraege = [];
      for (var i = 0; i < r.pakete.length; i++) {
        var x = r.pakete[i], antwort = await fetch(lokal(x.v), { cache: 'no-store' });
        if (!antwort.ok) throw new Error(lokal(x.v) + ': ' + antwort.status);
        var daten = new Uint8Array(await antwort.arrayBuffer());
        if (daten.length !== x.v.groesse || hex(await crypto.subtle.digest('SHA-256', daten)) !== x.v.sha256) throw new Error(x.name + ' ' + x.v.version + ': Prüfsumme passt nicht zum Katalog – abgebrochen.');
        var name = 'pakete/' + x.id + '-' + x.v.version + '.zip';
        dateien.push({ name: name, daten: daten });
        eintraege.push({ id: x.id, version: x.v.version, name: x.name, archiv: name, sha256: x.v.sha256, groesse: x.v.groesse, gewaehlt: x.gewaehlt });
      }
      var jetzt = new Date().toISOString().replace(/\.\d+Z$/, 'Z');
      var vz = { format: 1, art: 'dms-sammeldatei', erstellt: jetzt, quelle: katalog.quelle || 'https://github.com/motom001/dms-registry', katalog: KATALOG_URL, dms: dmsVersion(), pakete: eintraege };
      var enc = new TextEncoder();
      // Signierter Katalog (#74): genau die geladenen Bytes – die Signatur gilt nur für sie.
      var mitKatalog = signatur ? [{ name: 'katalog.json', daten: katalogRoh }, { name: 'katalog.sig', daten: signatur }] : [];
      var blob = zip([{ name: 'sammeldatei.json', daten: enc.encode(JSON.stringify(vz, null, 2) + '\n') }, { name: 'LIESMICH.txt', daten: enc.encode(LIESMICH) }].concat(mitKatalog, dateien));
      var summe = hex(await crypto.subtle.digest('SHA-256', await blob.arrayBuffer()));
      var dateiname = 'dms-pakete-' + jetzt.slice(0, 10) + '.zip';
      var a = el('a', { href: URL.createObjectURL(blob), download: dateiname, className: 'knopf' }, ['Noch einmal speichern']);
      aus.textContent = '';
      aus.appendChild(el('p', {}, [el('strong', { text: dateiname }), ' mit ' + eintraege.map(function (e) { return e.name + ' ' + e.version; }).join(', ') + ' (' + (blob.size / 1048576).toFixed(1).replace('.', ',') + ' MB).']));
      aus.appendChild(el('p', { className: 'leise' }, ['SHA-256 der Datei: ', el('code', { text: summe }), ' – Ablago zeigt denselben Wert nach dem Hochladen.']));
      aus.appendChild(a);
      a.click();
    } catch (e) { aus.textContent = 'Das hat nicht geklappt: ' + e.message; }
    finally { knopf.disabled = false; zeichne(); }
  }
  async function start() {
    var form = document.getElementById('sammel');
    if (!form) return;
    try {
      // Erst die Signatur, dann den Katalog: Wird dazwischen neu veröffentlicht, passt die Signatur nicht, und das DMS fragt nach der Herkunft.
      var s = await fetch('katalog.sig', { cache: 'no-store' }).catch(function () { return null; });
      signatur = s && s.ok ? new Uint8Array(await s.arrayBuffer()) : null;
      var k = await fetch('katalog.json', { cache: 'no-store' });
      if (!k.ok) throw new Error(String(k.status));
      katalogRoh = new Uint8Array(await k.arrayBuffer());
      katalog = JSON.parse(new TextDecoder().decode(katalogRoh));
    }
    catch (e) { document.getElementById('sammel-laden').textContent = 'Der Katalog lässt sich nicht laden: ' + e.message; return; }
    var gemerkt = window.dmsVersion ? window.dmsVersion.lies() : '', feld = document.getElementById('dms-version');
    if (gemerkt) feld.value = gemerkt;
    else {
      // Vorgabe: die neueste DMS-Version (Releases auf GitHub); klappt das nicht, bleibt das Feld leer.
      fetch('https://api.github.com/repos/motom001/dms/releases/latest').then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
        var v = j && String(j.tag_name || '').replace(/^v/, '');
        if (v && VERSION.test(v) && !feld.value) { feld.value = v; zeichne(); }
      }).catch(function () {});
    }
    gewaehlt = VORAUSWAHL.filter(function (id) { return paket(id); });
    feld.addEventListener('input', function () {
      // Wie die Übersicht: eine gültige (oder leere) Eingabe merkt sich der Browser für die anderen Katalogseiten.
      var w = feld.value.trim(); if (window.dmsVersion && (!w || VERSION.test(w))) window.dmsVersion.merke(w);
      document.getElementById('sammel-ergebnis').textContent = ''; zeichne();
    });
    form.addEventListener('submit', herunterladen);
    document.getElementById('sammel-laden').hidden = true;
    form.hidden = false;
    zeichne();
  }
  start();
})();
'''


# Stand von Stil und Skripten im Dateinamen-Anhang, damit Browser nach Änderungen nicht die alte Fassung zeigen
STAND = hashlib.sha256((RAHMEN['rahmen.css'] + STIL + SAMMEL_STIL + SKRIPT + SAMMEL_SKRIPT + universum.skript() + universum.stil()).encode()).hexdigest()[:10]


def nicht_gefunden() -> str:
    """404.html (#409): GitHub Pages zeigt sie unter jeder falschen Adresse, deshalb gelten alle Verweise ab der Wurzel."""
    inhalt = '''    <h1>Diese Seite gibt es hier nicht</h1>
    <p>Vielleicht wurde das Paket umbenannt, oder in der Adresse steckt ein Tippfehler. <a href="index.html">Alle Pakete ansehen</a></p>
    <p lang="en"><strong>This page does not exist.</strong> The package may have a new name, or there is a typo in the address. <a href="en/index.html">See all packages</a></p>'''
    return seite('Seite nicht gefunden – Ablago-Pakete', inhalt, 0).replace('<head>', '<head>\n  <base href="/">', 1)


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    ausgabe = Path(sys.argv[1]).resolve()
    katalog = json.loads((ausgabe / 'katalog.json').read_text(encoding='utf-8'))
    pakete = sorted(katalog['pakete'], key=lambda p: p['name'].lower())
    for sprache, ordner in SPRACHEN.items():
        (ausgabe / ordner).mkdir(parents=True, exist_ok=True)
        (ausgabe / ordner / 'index.html').write_text(uebersicht(katalog, pakete, sprache), encoding='utf-8')
    # Seiten von Paketen, die es im Katalog nicht mehr gibt (zurückgezogen, ersetzt), fallen weg.
    if (ausgabe / 'paket').is_dir():
        for alt in (ausgabe / 'paket').iterdir():
            if alt.is_dir() and alt.name not in {p['id'] for p in pakete}:
                shutil.rmtree(alt)
    bilder = lade_paketbilder()
    for p in pakete:
        ziel = ausgabe / 'paket' / p['id']
        ziel.mkdir(parents=True, exist_ok=True)
        (ziel / 'index.html').write_text(detail(p, pakete, bilder), encoding='utf-8')
    autoren: dict = {}
    for p in pakete:
        autoren.setdefault(p['autor']['github'], (p['autor']['name'], []))[1].append(p)
    for g, (name, liste) in autoren.items():
        ziel = ausgabe / 'autor' / g
        ziel.mkdir(parents=True, exist_ok=True)
        (ziel / 'index.html').write_text(autorseite(name, g, liste), encoding='utf-8')
    # Logo und Favicon von Ablago (Quelle: motom001/dms-website, Ordner marke/; Name und Logo nicht unter Apache-2.0)
    for d in (Path(__file__).parent / 'marke').iterdir():
        (ausgabe / d.name).write_bytes(d.read_bytes())
    # Source Sans 3 vom eigenen Server, wie auf ablago.app und help.ablago.app
    for d in (Path(__file__).parent / 'schriften').iterdir():
        (ausgabe / d.name).write_bytes(d.read_bytes())
    (ausgabe / 'zusammenhaenge').mkdir(exist_ok=True)
    (ausgabe / 'zusammenhaenge' / 'index.html').write_text(zusammenhangseite(pakete), encoding='utf-8')
    # Tätigkeiten, die es in Ablago nicht mehr gibt, fallen mit ihrem Ordner weg.
    for ordner in SPRACHEN.values():
        shutil.rmtree(ausgabe / ordner / 'leistungen', ignore_errors=True)
    for pfad, text in taetigkeitsseiten(pakete).items():
        (ausgabe / pfad).parent.mkdir(parents=True, exist_ok=True)
        (ausgabe / pfad).write_text(text, encoding='utf-8')
    for sprache, ordner in SPRACHEN.items():
        (ausgabe / ordner / 'universum').mkdir(parents=True, exist_ok=True)
        (ausgabe / ordner / 'universum' / 'index.html').write_text(universumseite(sprache), encoding='utf-8')
    universum.pruefe_bau()
    (ausgabe / 'universum-daten.js').write_text(universum.daten(pakete), encoding='utf-8')
    (ausgabe / 'universum.js').write_text(universum.skript(), encoding='utf-8')
    (ausgabe / 'universum.css').write_text(universum.stil(), encoding='utf-8')
    (ausgabe / 'rahmen.css').write_text(RAHMEN['rahmen.css'], encoding='utf-8')
    (ausgabe / 'stil.css').write_text((STIL + SAMMEL_STIL).lstrip(), encoding='utf-8')
    (ausgabe / 'dms.js').write_text(SKRIPT.lstrip(), encoding='utf-8')
    (ausgabe / '404.html').write_text(nicht_gefunden(), encoding='utf-8')
    (ausgabe / 'sammeldatei.html').write_text(sammelseite(), encoding='utf-8')
    (ausgabe / 'sammeldatei.js').write_text(SAMMEL_SKRIPT.lstrip(), encoding='utf-8')
    print(f'Webseite: {len(pakete)} Pakete')


if __name__ == '__main__':
    main()

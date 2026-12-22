"""
„Wer macht das?“ für die Katalog-Webseite (#381): je Tätigkeit (in Ablago: Leistung, motom001/dms#1569) eine Seite unter
leistungen/<name>@<version>/, dazu die Übersicht und der Eintrag „Ablago“ mit allem, was mitgeliefert ist.

Ablago verlinkt je Tätigkeit genau auf diese Adresse (katalogAdresse in shared/src/leistungen/auftrag.ts). Quelle ist
werkzeuge/ablago-leistungen.json, die Ausgabe am Ablago-Release; „Pakete prüfen“ vergleicht die Kopie mit der geprüften
Version. Was Pakete können, folgt aus ihren Schnittstellen im Manifest. Sobald Pakete Leistungen selbst melden
(Manifest-Abschnitt `leistungen`, #236), kommt es von dort.

Hier entsteht nur der Inhalt; den Seitenrahmen setzt webseite.py.
"""
import html, json
from pathlib import Path
from urllib.parse import quote

e = html.escape
AUSGABE = json.loads((Path(__file__).parent / 'ablago-leistungen.json').read_text(encoding='utf-8'))
KATALOG = {x['kennung']: x for x in AUSGABE['katalog']}

# Schnittstelle im Manifest → Tätigkeiten, dazu wo im Abschnitt `code` die Dateitypen stehen und ein Hinweis.
_VORSCHAU = {'de': 'für Vorschaubild und Suche, das Original bleibt', 'en': 'for preview and search, the original stays'}
_FREI = {'de': 'schaltet es frei, die Arbeit macht Ablago', 'en': 'unlocks it, Ablago does the work'}
_SCAN = {'de': 'Scans und Bilder', 'en': 'scans and images'}
SCHNITTSTELLEN = {
    'dms:texterkennung': (['dokument.lesen.text@1'], None, _SCAN),
    'dms:volltext': (['dokument.lesen.text@1'], lambda c: c.get('volltext'), None),
    'dms:umwandeln': (['dokument.umwandeln.pdf@1'], lambda c: c.get('umwandeln'), _VORSCHAU),
    'dms:archivfassung': (['dokument.umwandeln.pdfa@1'], lambda c: (c.get('archivfassung') or {}).get('typen'), None),
    'dms:codes': (['dokument.lesen.barcode@1'], None, None),
    'dms:erkennen': (['inhalt.erkennen.felder@1'], None, None),
    'dms:klassifizieren': (['inhalt.erkennen.mappentyp@1'], None, None),
    'dms:antworten': (['inhalt.beantworten.frage@1'], None, None),
    'dms:uebersetzen': (['text.uebersetzen@1'], None, None),
    'dms:vektoren': (['text.vektor@1'], None, None),
    'dms:nach-aussen': (['nachricht.senden.mail@1', 'nachricht.aufrufen.url@1'], None, _FREI),
}
# Vorschläge macht Ablago auch ohne Paket; als Anbieter steht es dafür nicht in der Ausgabe.
AUCH_ABLAGO = {'inhalt.erkennen.felder@1', 'inhalt.erkennen.mappentyp@1'}

DATEITYPEN = {
    'application/pdf': 'PDF', 'image/jpeg': 'JPEG', 'image/png': 'PNG', 'image/tiff': 'TIFF', 'image/webp': 'WebP', 'image/gif': 'GIF',
    'image/bmp': 'BMP', 'application/xml': 'XML', 'text/xml': 'XML', 'text/markdown': 'Markdown', 'application/rtf': 'RTF', 'text/rtf': 'RTF',
    'text/plain': {'de': 'Textdatei', 'en': 'text file'}, 'message/rfc822': {'de': 'E-Mail', 'en': 'e-mail'},
    'application/vnd.ms-outlook': {'de': 'Outlook-E-Mail', 'en': 'Outlook e-mail'}, '*/*': {'de': 'alle Dateien', 'en': 'all files'},
}
DATEITYP_TEILE = [('wordprocessingml', 'Word'), ('ms-word', 'Word'), ('spreadsheetml', 'Excel'), ('ms-excel', 'Excel'),
                  ('presentationml', 'PowerPoint'), ('ms-powerpoint', 'PowerPoint'), ('opendocument', 'OpenDocument')]
MAPPENTYPEN = {'benutzer': {'de': 'Benutzer', 'en': 'User'}, 'rolle': {'de': 'Rolle', 'en': 'Role'}, 'post': {'de': 'Post', 'en': 'Post'}}

T = {
    'de': {
        'wer': 'Wer macht das?', 'alle_pakete': 'Alle Pakete', 'alle_taetigkeiten': 'Alle Tätigkeiten',
        'uebersicht': 'Wer macht was?', 'uebersicht_text': 'Was Ablago mit Dokumenten tun kann, was davon mitgeliefert ist und wofür es ein Paket gibt.',
        'selbst': 'Ablago selbst', 'selbst_text': 'Mitgeliefert, du musst nichts installieren.', 'pakete': 'Pakete', 'taetigkeit': 'Tätigkeit',
        'keins': 'Dafür gibt es noch kein Paket.', 'kein_paket_noetig': 'Ein Paket gibt es dafür noch nicht.',
        'auch': 'Einfache Vorschläge macht Ablago auch ohne Paket.', 'dienst': 'braucht einen Dienst im Netz', 'internet': 'greift auf das Internet zu',
        'fachleute': 'Für Fachleute', 'kennung': 'Kennung', 'mitgeliefert': 'mitgeliefert',
        'ablago_text': 'Das kann Ablago ohne ein einziges Paket.', 'ablago_kachel': 'Was Ablago schon ohne Pakete kann: Text lesen, umwandeln, schwärzen und mehr.',
        'macht': 'Was Ablago macht', 'schalten': 'Einzelnes schaltest du in Ablago unter <strong>Werkbank → Pakete → Von Ablago mitgeliefert</strong> aus und wieder ein.',
        'typen': 'Mitgelieferte Mappentypen', 'ergebnis_titel': 'Ergebnis',
        'ergebnis': {'exakt': 'berechnet', 'vorschlag': 'ein Vorschlag, den du übernimmst oder nicht', 'intern': 'nur für Ablago selbst', 'wirkung': 'wirkt nach außen'},
    },
    'en': {
        'wer': 'Who does this?', 'alle_pakete': 'All packages', 'alle_taetigkeiten': 'All tasks',
        'uebersicht': 'Who does what?', 'uebersicht_text': 'What Ablago can do with documents, what is built in and what there is a package for.',
        'selbst': 'Ablago itself', 'selbst_text': 'Built in, nothing to install.', 'pakete': 'Packages', 'taetigkeit': 'Task',
        'keins': 'There is no package for this yet.', 'kein_paket_noetig': 'There is no package for this yet.',
        'auch': 'Ablago makes simple suggestions without a package, too.', 'dienst': 'needs a service on the network', 'internet': 'accesses the internet',
        'fachleute': 'For experts', 'kennung': 'Identifier', 'mitgeliefert': 'built in',
        'ablago_text': 'This is what Ablago can do without a single package.', 'ablago_kachel': 'What Ablago can do without packages: read text, convert, redact and more.',
        'macht': 'What Ablago does', 'schalten': 'You switch single items off and on in Ablago under <strong>Workbench → Packages</strong>.',
        'typen': 'Built-in folder types', 'ergebnis_titel': 'Result',
        'ergebnis': {'exakt': 'calculated', 'vorschlag': 'a suggestion that you accept or not', 'intern': 'only for Ablago itself', 'wirkung': 'has an effect outside Ablago'},
    },
}


def dateitypen(mimes, sprache: str) -> str:
    """Kurze Namen der Dateitypen ohne Dopplungen; Unbekanntes (application/octet-stream) fällt weg."""
    namen = []
    for m in mimes or []:
        n = DATEITYPEN.get(m) or next((x for teil, x in DATEITYP_TEILE if teil in m), None)
        n = n[sprache] if isinstance(n, dict) else n
        if n and n not in namen:
            namen.append(n)
    return ', '.join(namen)


def eingebaut(kennung: str) -> list[tuple[dict, dict]]:
    """Mitgelieferte Anbieter einer Tätigkeit mit ihrer Meldung."""
    return [(a, a['bietet'][kennung]) for a in AUSGABE['eingebaut'] if kennung in a['bietet']]


def meldung_text(kennung: str, meldung: dict, sprache: str) -> str:
    """Dateitypen und Einschränkungen eines mitgelieferten Anbieters, z. B. „PDF – nur Dateien, die schon PDF/A sind“."""
    teile = [dateitypen(meldung.get('dateitypen', KATALOG[kennung]['dateitypen']), sprache)]
    teile += [AUSGABE['einschraenkungen'][x]['beschreibung'][sprache] for x in meldung.get('einschraenkungen') or []]
    return ' – '.join(x for x in teile if x)


def macht(manifest: dict, sprache: str = 'de') -> dict[str, str]:
    """Tätigkeiten eines Pakets aus seinen Schnittstellen: Kennung → Angabe dazu (Dateitypen, Hinweis), evtl. leer."""
    code = manifest.get('code') if isinstance(manifest.get('code'), dict) else {}
    aus: dict[str, str] = {}
    for s in (code.get('rechte') or {}).get('schnittstellen') or []:
        if s not in SCHNITTSTELLEN:
            continue
        kennungen, typen, hinweis = SCHNITTSTELLEN[s]
        text = ' – '.join(x for x in (dateitypen(typen(code), sprache) if typen else '', hinweis[sprache] if hinweis else '') if x)
        for k in kennungen:
            aus[k] = ', '.join(x for x in (aus.get(k), text) if x)
    return aus


def pfad(kennung: str) -> str:
    """Ordner der Seite als Link, wie encodeURIComponent in Ablago (@ → %40)."""
    return f'leistungen/{quote(kennung, safe="")}/'


def _de(sprache: str) -> str:
    # Pakettexte sind deutsch, auch auf englischen Seiten.
    return '' if sprache == 'de' else ' lang="de"'


def seiteninhalt(kennung: str, pakete: list, sprache: str, vor: str) -> str:
    """Eine Tätigkeit. pakete: [(Eintrag aus katalog.json, Manifest, Netz-Art, Symbol-HTML)]."""
    t, k = T[sprache], KATALOG[kennung]
    lokal = vor + ('' if sprache == 'de' else 'en/')
    selbst = eingebaut(kennung)
    teile = []
    if selbst:
        zeilen = ''.join(f'<li><strong>{e(a["anzeigename"][sprache])}</strong>' + (f' <span class="leise">– {e(x)}</span>' if (x := meldung_text(kennung, m, sprache)) else '') + '</li>'
                         for a, m in selbst)
        teile.append(f'<section><h2><a href="{lokal}ablago/">{t["selbst"]}</a></h2><p class="leise">{t["selbst_text"]}</p><ul>{zeilen}</ul></section>')
    karten = []
    for p, m, netz, symbol in pakete:
        angaben = macht(m, sprache)
        if kennung not in angaben:
            continue
        dazu = ' – '.join(x for x in (angaben[kennung], t['dienst'] if netz == 'dienst' else t['internet'] if netz == 'internet' else '') if x)
        karten.append(f'<a class="mini" href="{vor}paket/{e(p["id"])}/">{symbol}<span><strong{_de(sprache)}>{e(p["name"])}</strong><br>'
                      f'<span class="leise">{e(dazu) if dazu else f"<span{_de(sprache)}>{e(p["beschreibung"])}</span>"}</span></span></a>')
    inhalt = f'<div class="minis">{"".join(karten)}</div>' if karten else f'<p class="leise">{t["kein_paket_noetig" if selbst else "keins"]}</p>'
    if kennung in AUCH_ABLAGO:
        inhalt += f'<p class="leise">{t["auch"]}</p>'
    teile.append(f'<section><h2>{t["pakete"]}</h2>{inhalt}</section>')
    teile.append(f'<details class="bereich klein"><summary><h2>{t["fachleute"]}</h2></summary><div class="innen"><dl class="eckdaten"><dt>{t["kennung"]}</dt>'
                 f'<dd><code>{e(kennung)}</code></dd><dt>{t["ergebnis_titel"]}</dt><dd>{t["ergebnis"][k["ergebnis"]]}</dd></dl></div></details>')
    return (f'    <p class="zurueck"><a href="../">← {t["alle_taetigkeiten"]}</a></p>\n    <h1>{e(k["anzeigename"][sprache])}</h1>\n'
            f'    <p class="kurztext">{t["wer"]}</p>\n    ' + '\n    '.join(teile) + '\n')


def uebersicht(pakete: list, sprache: str, vor: str) -> str:
    """Alle Tätigkeiten mit allen, die sie können."""
    t = T[sprache]
    lokal = vor + ('' if sprache == 'de' else 'en/')
    zeilen = ''
    for kennung, k in KATALOG.items():
        wer = [f'<a href="{lokal}ablago/">Ablago</a>'] if eingebaut(kennung) else []
        wer += [f'<a href="{vor}paket/{e(p["id"])}/"{_de(sprache)}>{e(p["name"])}</a>' for p, m, _, _ in pakete if kennung in macht(m, sprache)]
        zeilen += (f'<tr><td><a href="{quote(kennung, safe="")}/">{e(k["anzeigename"][sprache])}</a></td>'
                   f'<td>{", ".join(wer) or f"""<span class="leise">{t["keins"]}</span>"""}</td></tr>')
    return (f'    <p class="zurueck"><a href="{lokal}index.html">← {t["alle_pakete"]}</a></p>\n    <h1>{t["uebersicht"]}</h1>\n'
            f'    <p class="kurztext">{t["uebersicht_text"]}</p>\n'
            f'    <div class="tabelle"><table><thead><tr><th>{t["taetigkeit"]}</th><th>{t["wer"]}</th></tr></thead><tbody>{zeilen}</tbody></table></div>\n')


def ablago_inhalt(sprache: str, vor: str) -> str:
    """Eintrag „Ablago“: mitgelieferte Anbieter mit ihren Tätigkeiten und die Mappentypen, die Ablago selbst hat."""
    t = T[sprache]
    lokal = vor + ('' if sprache == 'de' else 'en/')
    bloecke = ''
    for a in AUSGABE['eingebaut']:
        zeilen = ''.join(f'<li><a href="{lokal}{pfad(k)}">{e(KATALOG[k]["anzeigename"][sprache])}</a>'
                         + (f' <span class="leise">– {e(x)}</span>' if (x := meldung_text(k, m, sprache)) else '') + '</li>' for k, m in a['bietet'].items())
        bloecke += f'<h3>{e(a["anzeigename"][sprache])}</h3><ul>{zeilen}</ul>'
    typen = ''.join(f'<li>{e(MAPPENTYPEN.get(x, {}).get(sprache, x))}</li>' for x in AUSGABE['mappentypen'])
    return (f'    <p class="zurueck"><a href="{lokal}index.html">← {t["alle_pakete"]}</a></p>\n    <h1>Ablago</h1>\n'
            f'    <p class="kurztext">{t["ablago_text"]}</p>\n'
            f'    <section><h2>{t["macht"]}</h2>{bloecke}<p class="leise">{t["schalten"]} <a href="{lokal}leistungen/">{t["uebersicht"]}</a></p></section>\n'
            f'    <section><h2>{t["typen"]}</h2><ul>{typen}</ul></section>\n')


def kachel(sprache: str, vor: str) -> str:
    """Kachel „Ablago“ in der Paketübersicht; die Suche findet sie über die Namen der Tätigkeiten."""
    t = T[sprache]
    lokal = vor + ('' if sprache == 'de' else 'en/')
    namen = [x['anzeigename'][sprache] for x in AUSGABE['eingebaut']] + [KATALOG[k]['anzeigename'][sprache] for a in AUSGABE['eingebaut'] for k in a['bietet']]
    suche = ' '.join(['ablago', t['ablago_kachel'], *namen]).lower()
    return f'''      <a class="kachel" href="{lokal}ablago/" data-art="mitgeliefert" data-suche="{e(suche)}" data-kategorien="" data-autor="" data-netz="lokal">
        <span class="symbol bild" aria-hidden="true"><img src="{vor}favicon.svg" alt="" width="28" height="28"></span>
        <span class="name">Ablago</span>
        <span class="text">{e(t['ablago_kachel'])}</span>
        <span class="unter">{t['mitgeliefert']}</span>
      </a>'''

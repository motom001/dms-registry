#!/usr/bin/env python3
"""
Prüft Pakete nach den Regeln der Registry (REGELN.md).

    python3 werkzeuge/pruefen.py                    # alle Pakete unter pakete/ und die Vorlage
    python3 werkzeuge/pruefen.py pakete/haushalt    # ein Paket
    python3 werkzeuge/pruefen.py --basis origin/main pakete/haushalt   # zusätzlich: Version erhöht?

Braucht: pip install pyyaml jsonschema
"""
import copy, datetime, json, re, subprocess, sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

WURZEL = Path(__file__).resolve().parent.parent
SCHEMA_MANIFEST = json.loads((WURZEL / 'schema/manifest.schema.json').read_text())
SCHEMA_INHALT = json.loads((WURZEL / 'schema/inhalt.schema.json').read_text())
SCHEMA_QUELLEN = json.loads((WURZEL / 'schema/quellen.schema.json').read_text())
PFLICHT = ['manifest.yaml', 'README.md', 'LICENSE', 'CHANGELOG.md', 'tests']
VERBOTEN = re.compile(r'\.(wasm|so|dll|dylib|exe|jar|class|bin|o|a|pyc|node)$', re.I)
MAX_GROESSE = 2 * 1024 * 1024  # je Datei; Bilder fürs README gern kleiner
# Die eine Größengrenze für Pakete, wie im DMS (PAKET_MAX in shared/src/pakete.ts, DMS #644): Archiv und code/.
# katalog.py und sammeldatei.py nutzen dieselbe Zahl (test_grenzen prüft das).
PAKET_MAX = 128 * 1024 * 1024
CODE_MAX = PAKET_MAX  # alle Dateien unter code/ zusammen
# Beispiel-Dokumente (motom001/dms#878, Registry #137): Dateien unter inhalt/beispiele/, die ein Beispiel unter
# dokumente nennt. Dieselben Grenzen wie in Ablago: nur PDF, PNG und JPEG (am Inhalt erkannt, Endung passend), je Datei
# höchstens so groß wie ein hochgeladenes Dokument (MAX_DATEIGROESSE, 100 MB), alle zusammen höchstens PAKET_MAX.
BEISPIEL_ORDNER = 'inhalt/beispiele/'
BEISPIEL_DATEI_MAX = 100 * 1024 * 1024
BEISPIEL_ENDUNGEN = {'pdf': 'application/pdf', 'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg'}
BEISPIEL_PFAD = re.compile(r'^beispiele/([A-Za-z0-9_-][A-Za-z0-9._-]{0,79}/){0,4}[A-Za-z0-9_-][A-Za-z0-9._-]{0,99}$')
# git (und damit der Katalog auf gh-pages, Registry #133) nimmt keine Datei über 100 MB an; ab hier ein Hinweis.
GIT_DATEI_MAX = 100 * 1024 * 1024


def inhalt_validator(art: str) -> Draft202012Validator:
    schema = {'$schema': SCHEMA_INHALT['$schema'], '$defs': SCHEMA_INHALT['$defs'], **SCHEMA_INHALT[art]}
    return Draft202012Validator(schema)


def abgeschnittene_texte(daten) -> list[str]:
    """Texte, die YAML am Komma abgeschnitten hat: In `{ hilfe: Standesamt, Gericht oder Pfarramt }` ist „Gericht oder
    Pfarramt“ ein eigener Schlüssel ohne Wert, und Ablago zeigt nur „Standesamt“. Solche Schlüssel (mit Leerraum, Wert
    leer) gibt es sonst nicht."""
    funde: list[str] = []

    def lauf(o) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(k, str) and v is None and any(c.isspace() for c in k):
                    funde.append(k)
                lauf(v)
        elif isinstance(o, list):
            for x in o:
                lauf(x)

    lauf(daten)
    return funde


def lies_yaml(pfad: Path, fehler: list[str]):
    try:
        daten = yaml.safe_load(pfad.read_text(encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        fehler.append(f'{pfad.name}: kein gültiges YAML ({e})')
        return None
    for k in abgeschnittene_texte(daten):
        fehler.append(f'{pfad.name}: Text vor „{k}“ ist am Komma abgeschnitten – den ganzen Text in Anführungszeichen setzen')
    return daten


def schema_fehler(validator: Draft202012Validator, daten, datei: str) -> list[str]:
    return [f"{datei}: {'/'.join(map(str, e.absolute_path)) or '(oben)'}: {e.message}" for e in validator.iter_errors(daten)]


def pruefe_quellen(ordner: Path) -> list[str]:
    """quellen.yaml (#280): amtliche Codelisten und Datenformate, deren neue Versionen werkzeuge/codelisten.py meldet."""
    pfad = ordner / 'quellen.yaml'
    if not pfad.exists():
        return []
    fehler: list[str] = []
    q = lies_yaml(pfad, fehler)
    if fehler:
        return fehler
    fehler += schema_fehler(Draft202012Validator(SCHEMA_QUELLEN), q, 'quellen.yaml')
    if fehler:
        return fehler
    gesehen: set[str] = set()
    for i, e in enumerate(q):
        k = e.get('kennung') or e.get('ordner') or e.get('link')
        if e['art'] == 'recht':
            try:
                if datetime.date.fromisoformat(e['geprueft']) > datetime.date.today():
                    fehler.append(f'quellen.yaml[{i}]: geprueft liegt in der Zukunft')
            except ValueError:
                fehler.append(f'quellen.yaml[{i}]: geprueft „{e["geprueft"]}“ ist kein Datum')
        if k in gesehen:
            fehler.append(f'quellen.yaml[{i}]: „{k}“ steht doppelt')
        gesehen.add(k)
    return fehler


def version_von(git_ref: str, manifest: Path) -> str | None:
    rel = manifest.relative_to(WURZEL).as_posix()
    try:
        alt = subprocess.run(['git', 'show', f'{git_ref}:{rel}'], cwd=WURZEL, capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError:
        return None  # neues Paket
    return (yaml.safe_load(alt) or {}).get('version')


def geaendert(git_ref: str, ordner: Path) -> bool:
    rel = ordner.relative_to(WURZEL).as_posix()
    r = subprocess.run(['git', 'diff', '--quiet', git_ref, '--', rel], cwd=WURZEL)
    return r.returncode != 0


DATUM = re.compile(r'^\d{4}-\d{2}-\d{2}$')
VERWEISE = {'mappentyp', 'feld', 'benutzer', 'rolle', 'sicht'}
# Mappentypen, die das DMS selbst mitbringt (ab 0.75.0); Verweis als dms:<schluessel>.
DMS_TYPEN = {'ablageort', 'benutzer', 'rolle'}
# Veraltete Verweise (DMS #883, Registry #138): Den Ablageort bringt ab DMS 0.212.0 das Paket Basis (1.6.0) mit.
# dms:ablageort gilt im DMS bis 1.0 weiter als Alias für basis:ablageort – solange gibt es hier eine Warnung statt
# eines Fehlers.
DMS_ALIAS = {'dms:ablageort': 'basis:ablageort'}


def dms_fehler(v: str, wo: str) -> str | None:
    """Prüft einen Verweis dms:<schluessel>; None, wenn er erlaubt ist."""
    if v.split(':', 1)[1] in DMS_TYPEN:
        return None
    return f'{wo}: Mappentyp „{v}“ bringt das DMS nicht mit (erlaubt: ' + ', '.join(f'dms:{t}' for t in sorted(DMS_TYPEN)) + ')'


# Mappentypen des DMS, die code.rechte nennen darf (DMS #435): ablageort, rolle und – nur hier, nicht in
# Verweisen – post (ab DMS 0.94.0). dms:benutzer ist verboten: Pakete sehen keine Benutzer.
DMS_RECHTE_TYPEN = {'ablageort', 'rolle', 'post'}
DMS_POST_RECHT_AB = (0, 94, 0)
# Schnittstelle dms:vektoren und Ereignis volltext.fertig gibt es im DMS ab 0.122.0 (DMS #442).
DMS_VEKTOREN_AB = (0, 122, 0)
# Schnittstelle dms:antworten, Einstellung vom Typ adresse (Dienst-Adresse) und die Läufer-Funktionen
# netz_strom, netz_weiter und teil gibt es im DMS ab 0.124.0 (DMS #444).
DMS_ANTWORTEN_AB = (0, 124, 0)
# Läufer-Funktionen, die erst ab DMS 0.124.0 da sind: Ein Modul, das sie importiert, lädt in älteren nicht.
DMS_FUNKTIONEN_ANTWORTEN = {'netz_strom', 'netz_weiter', 'teil'}
# Schnittstelle dms:erkennen („Aus Dokument ausfüllen“ per Paket) gibt es im DMS ab 0.125.0 (DMS #511).
DMS_ERKENNEN_AB = (0, 125, 0)
# Schnittstelle dms:klassifizieren („Wohin gehört das?“, DMS #939). Die Versionsnummer vergibt Ablago erst beim Merge (#952);
# 0.226.0 ist die erste Version nach 0.225.0 (Verweisfelder, #935).
DMS_KLASSIFIZIEREN_AB = (0, 226, 0)
# Schnittstelle dms:uebersetzen („Übersetzung anzeigen“, DMS #732): ab 0.204.0.
DMS_UEBERSETZEN_AB = (0, 204, 0)
# Schnittstelle dms:leerseiten (leere Seiten in Post markieren, DMS #997): ab der nächsten Minor nach 0.254.0.
DMS_LEERSEITEN_AB = (0, 255, 0)
# Schnittstelle dms:anlagen (Anlagen beim Teilen einer Post, DMS #998): ab 0.264.0.
DMS_ANLAGEN_AB = (0, 264, 0)
# Schnittstelle dms:codes (QR-Codes und Strichcodes eines Dokuments, DMS #1723): ab 0.337.0.
DMS_CODES_AB = (0, 337, 0)
# Schnittstelle dms:nach-aussen („URL aufrufen“ und „E-Mail senden“, DMS #1564): ab 0.355.0, nur das Paket nach_aussen.
DMS_NACH_AUSSEN_AB = (0, 355, 0)
NACH_AUSSEN_PAKET = 'nach_aussen'
# Ansicht unter der Ansicht einer Abhängigkeit (eltern: "basis:fristen") und Ordner ohne typen (DMS #1517, #1518), ab 0.341.0.
DMS_ORDNER_AB = (0, 341, 0)
# Wortlisten (inhalt.wortlisten, DMS #356): gleichbedeutende Wörter für die Suche, ab DMS 0.127.0.
DMS_WORTLISTEN_AB = (0, 127, 0)
# Regionspakete (inhalt.region: Regionen und Feiertage eines Landes, Ablago #1696, Registry #244), ab DMS 0.333.0
DMS_REGION_AB = (0, 333, 0)
REGION_DATEI_MAX = 64 * 1024
# Hinweise auf Werbung in inhalt/region.yaml (werbung, Ablago #1694), ab DMS 0.355.0; ältere lehnen die Angabe ab.
DMS_REGION_WERBUNG_AB = (0, 355, 0)
# Notfall-Übersicht (inhalt.notfall: Seite „Im Notfall“ an einer Person, Ablago #2279, Registry #372), ab DMS 0.355.0
DMS_NOTFALL_AB = (0, 355, 0)
# Steckbriefe für Standardbriefe (inhalt.steckbriefe, Ablago #2331) kennt Ablago ab 0.357.0; ältere übergehen sie still.
# Zusätze an Mappentypen des ergänzten Pakets (inhalt.typzusaetze, Ablago #2441) kennt Ablago ab 0.357.0, ebenso
# Steckbriefe zu dessen Mappentypen; ältere übergehen beides still oder lehnen es ab.
DMS_TYPZUSAETZE_AB = (0, 357, 0)
STECKBRIEF_ANGABEN = {'schluessel', 'name', 'typ', 'titel', 'aussteller', 'merkmale', 'mindestens', 'ohne', 'werte', 'woerter', 'offen'}
# Ansichten über alle Mappentypen (typen: ["*"], DMS #725).
DMS_ALLE_TYPEN_AB = (0, 182, 0)
# Beispiel-Dokumente (motom001/dms#878): ältere Ablago übergehen dokumente an Beispielen.
DMS_BEISPIEL_DOKUMENTE_AB = (0, 223, 0)
ALLE_TYPEN = '*'
# Mitgelieferte Automatisierungen (inhalt.automatisierungen, DMS #712, Registry #108), ab DMS 0.177.0. Seit dieser
# Version legt ein Datumsfeld mit frist keine Aufgaben mehr selbst an – erinnern muss eine Automatisierung.
DMS_AUTOMATISIERUNGEN_AB = (0, 177, 0)
# Wenn-Karte „Zeitplan“, „Favorit geändert“ und die Dann-Karten der Benachrichtigungen (DMS #678), ab DMS 0.181.0.
DMS_BENACHRICHTIGUNGEN_AB = (0, 181, 0)
DANN_BENACHRICHTIGUNGEN = {'zusammenfassung', 'favoriten', 'anmeldeschutz'}
# Wenn-Karten, die ein Paket nutzen darf (DMS shared/src/ereignisse.ts ohne Gruppen zaehler/betrieb/auftrag und
# ohne frist.erreicht, das in „datum“ aufgegangen ist).
WENN_MAPPE = {'mappe.angelegt', 'mappe.geaendert', 'mappe.verknuepft', 'dokument.hochgeladen', 'mappe.notiz', 'mappe.geloescht',
              'mappe.geloescht_verknuepft', 'mappe.endgueltig_geloescht', 'mappe.wiederhergestellt',
              'volltext.fertig', 'datei.umgewandelt', 'archivfassung.erstellt', 'erkennung.fertig', 'favorit.geaendert',
              'auskunft.zustand'}
WENN_OHNE_TYP = {'aufgabe.neu', 'post.angelegt', 'favorit.neu', 'benutzer.abwesenheit_gesetzt', 'benutzer.abwesenheit_beendet',
                 'benutzer.gesperrt', 'benutzer.deaktiviert', 'benutzer.aktiviert', 'benutzer.vertretung_zurueckgezogen'}
# Personen aus dem Ereignis als Empfänger (DMS shared/src/automatisierung.ts PERSONEN_IM_EREIGNIS).
PERSONEN_IM_EREIGNIS = {
    'benutzer.abwesenheit_gesetzt': {'vertreter', 'benutzer'}, 'benutzer.abwesenheit_beendet': {'vertreter', 'benutzer'},
    'benutzer.vertretung_zurueckgezogen': {'vertreter', 'benutzer'}, 'benutzer.gesperrt': {'benutzer'},
    'benutzer.deaktiviert': {'benutzer'}, 'benutzer.aktiviert': {'benutzer'}, 'favorit.neu': {'benutzer'},
}
VORLAUF_EINHEITEN = {'tage', 'wochen', 'monate'}
# Automatisierungsvorlagen (inhalt.ablaufvorlagen, DMS #1044), ab DMS 0.256.0: nur die Karte „Aufgabe / Benachrichtigung“
# (Sicherheit: keine Karte schickt Daten nach außen), Empfänger ohne feste Personen oder Rollen.
DMS_ABLAUFVORLAGEN_AB = (0, 256, 0)
VORLAGEN_KARTEN = {'aufgabe'}
VORLAGEN_EMPFAENGER = {'frage', 'selbst', 'ersteller', 'feld'}
KERN_VORLAGEN = {'aufgabe_vergeben', 'erinnern'}
DANN_KARTEN = {'aufgabe', 'feld', 'feld_verknuepft', 'auskunft', 'stopp', 'zusammenfassung', 'favoriten', 'anmeldeschutz', 'paket'}
# „Feld in verknüpfter Mappe setzen“ (DMS #1557)
DMS_FELD_VERKNUEPFT_AB = (0, 323, 0)
# „Auskunftsanfrage melden“ und Wenn-Karte „Zustand einer Auskunft geändert“ (DMS #669)
DMS_AUSKUNFT_AB = (0, 350, 0)
# Post von Ablago in mitgelieferten Automatisierungen (DMS #1001, Registry #153): wenn.typ dms:post und wenn.angelegt
# („Mappe gespeichert“ auch beim Anlegen), ab DMS 0.257.0 (DMS shared/src/automatisierung.ts DMS_POST_AUTOMATISIERUNG_AB).
DMS_POST_AUTOMATISIERUNG_AB = (0, 257, 0)
DMS_POST = 'dms:post'
# Systemfelder der Post (DMS shared/src/model.ts, systemFelder('post')), soweit Automatisierungen sie nennen.
POST_FELDER = [
    {'key': 'betreff', 'typ': 'text'}, {'key': 'stand', 'typ': 'auswahl'}, {'key': 'kanal', 'typ': 'auswahl'},
    {'key': 'richtung', 'typ': 'auswahl'}, {'key': 'datum', 'typ': 'datum'}, {'key': 'von', 'typ': 'text'},
    {'key': 'an', 'typ': 'referenz', 'ziel': 'dms:benutzer'}, {'key': 'an_adresse', 'typ': 'text'},
    {'key': 'bezug', 'typ': 'referenz'}, {'key': 'nachricht', 'typ': 'langtext'},
]
# Schnittstelle dms:texterkennung (DMS #458): das Paket übernimmt die Texterkennung, ab DMS 0.133.0.
DMS_TEXTERKENNUNG_AB = (0, 133, 0)
# Schnittstelle dms:umwandeln, code.umwandeln und Ereignis datei.umwandeln (DMS #577): Dateien umwandeln, ab DMS 0.137.0.
DMS_UMWANDELN_AB = (0, 137, 0)
# Schnittstelle dms:sicherung-lesen und Ereignis sicherung.fertig (DMS #585): Sicherung außer Haus, ab DMS 0.142.0.
DMS_SICHERUNG_AB = (0, 142, 0)
# Schnittstelle dms:sicherung-holen (DMS #976): Sicherungen am Ziel auflisten und zurückliefern, ab DMS 0.290.0.
DMS_SICHERUNG_HOLEN_AB = (0, 290, 0)
# Schnittstelle dms:volltext, code.volltext und Ereignis datei.volltext (DMS #614): Volltext aus Paketen ohne Schreibrecht
# auf Dokumente, ab DMS 0.145.0.
DMS_VOLLTEXT_AB = (0, 145, 0)
# Schnittstelle dms:archivfassung, code.archivfassung und Ereignis datei.archivfassung (DMS #631): Archivfassung (PDF/A)
# zu Dokumenten mit fertigem Volltext ablegen, ab DMS 0.149.0.
DMS_ARCHIVFASSUNG_AB = (0, 149, 0)
# Einstellungen mit mehrfach / schliesst_aus (DMS #658).
DMS_EINSTELLUNG_MEHRFACH_AB = (0, 179, 0)
MEHRFACH_VERWEISE = ('mappentyp', 'benutzer', 'rolle', 'sicht')
# Ansichten mit fremde_typen (DMS #656): Mappentypen, die das Paket nicht mitbringt, über ihre Kennung.
DMS_FREMDE_TYPEN_AB = (0, 178, 0)
DMS_ARCHIV_AUSWAHL_AB = (0, 176, 0)
# Art emails in code.archivfassung.auswahl (DMS #946): Archivfassung für E-Mails (.eml, .msg), dms-registry #143.
DMS_ARCHIV_EMAILS_AB = (0, 221, 0)
# Ereignisse zu Mappen aus dem Ereigniskatalog und code.mappentypen (DMS #670): eigene Mappentypen ab DMS 0.153.0.
MAPPEN_EREIGNISSE = ('mappe.angelegt', 'mappe.geaendert', 'mappe.geloescht', 'mappe.wiederhergestellt', 'frist.erreicht')
DMS_MAPPEN_EREIGNISSE_AB = (0, 153, 0)
# Fremde Mappentypen (paket:typ, dms:post) und „*“ in code.mappentypen (DMS #686): Zustellung nach den Rechten des
# Paket-Benutzers, ab DMS 0.166.0.
DMS_FREMDE_MAPPENTYPEN_AB = (0, 166, 0)
# Wie shared/src/kennungen.ts in Ablago (#1084): Paket-Id bis 40 Zeichen plus ein Punkt-Zusatz bis 20, Schlüssel bis 60.
PAKET_ID_TEIL = r'[a-z][a-z0-9_]{1,39}(?:\.[a-z][a-z0-9_]{0,19})?'
TYPVERWEIS = re.compile(rf'^(\*|({PAKET_ID_TEIL}:)?[a-z][a-z0-9_]{{0,59}})$')
# Kennungen nach #1084 (Registry #173): Ids mit Punkt, über 20 Zeichen, Schlüssel über 40 Zeichen, ersetzt – ab 0.229.0.
DMS_KENNUNGEN_AB = (0, 229, 0)
HERAUSGEBER = 'app.ablago'


# Neue Manifest-Felder aus Ablago (#202): Rundgänge und Tipps (DMS #1244), Feldarten des Kerns, Prüfregeln, Anzeigen,
# eigene Prüfung und Ausprobieren (DMS #1245), Einrichtung und Nachweise lesen, eigene Karten (DMS #1246).
DMS_RUNDGAENGE_AB = (0, 285, 0)
# Texte der Rundgänge und Tipps in texte/<sprache>/entdecken.json und Tipp-Ziele an jeder Mappe ohne typ (Ablago #1307)
DMS_ENTDECKEN_TEXTE_AB = (0, 293, 2)
# Tipp mit „handbuch“ statt ziel/rundgang – eine Seite im mitgelieferten Handbuch (Ablago #1524, PR #1558, ab 0.305.0)
DMS_TIPP_HANDBUCH_AB = (0, 305, 0)
DMS_PAKETREITER_AB = (0, 286, 0)
DMS_PAKETDATEN_AB = (0, 287, 0)
# Druckvorlagen aus Paketen (Registry #151): code.druckvorlagen
DMS_DRUCKVORLAGEN_AB = (0, 357, 0)
# Eigene Wenn-Karten aus Paketen (Ablago #1318): code.wenn_karten
DMS_WENN_KARTEN_AB = (0, 355, 0)
# Namen, die in Automatisierungen schon Platzhalter sind – ein Wert einer Wenn-Karte darf sie nicht überdecken.
WENN_RESERVIERT = ('heute', 'automatisierung', 'zeitpunkt', 'titel', 'mappentyp', 'datum', 'tage', 'benutzer', 'paket')
KERN_FELDARTEN = ('ki_mappentypen', 'fragen_grenzen', 'erkennung_standard', 'mappenaktionen')


def version_text(v: tuple[int, ...]) -> str:
    return '.'.join(map(str, v))


def dms_untergrenze(bereich: str) -> tuple[int, ...] | None:
    """Kleinste DMS-Version, die ein Bereich wie „>=0.94.0“ oder „^0.94.0 <1.0.0“ zulässt; None bei „<“ allein."""
    t = re.match(r'^(>=|>|=|\^|~)?(\d+)\.(\d+)\.(\d+)', str(bereich or '').strip())
    if not t:
        return None
    v = tuple(int(x) for x in t.group(2, 3, 4))
    return (v[0], v[1], v[2] + 1) if t.group(1) == '>' else v


def pruefe_rechte(code: dict, dms_bereich: str) -> list[str]:
    """code.rechte: Kennungen dms:<…> (das Schema prüft nur die Form)."""
    rechte = code.get('rechte') if isinstance(code.get('rechte'), dict) else {}
    fehler: list[str] = []
    post = False
    for art in ('lesen', 'schreiben'):
        for v in rechte.get(art) or []:
            if not isinstance(v, str) or not v.startswith('dms:'):
                continue
            k = v.split(':', 1)[1]
            if k == 'benutzer':
                fehler.append(f'code.rechte.{art}: dms:benutzer ist für Pakete nicht erlaubt – Pakete sehen keine Benutzer')
            elif k not in DMS_RECHTE_TYPEN:
                fehler.append(f'code.rechte.{art}: Mappentyp „{v}“ bringt das DMS nicht mit (erlaubt: ' + ', '.join(f'dms:{t}' for t in sorted(DMS_RECHTE_TYPEN)) + ')')
            elif k == 'post':
                post = True
    if post:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_POST_RECHT_AB:
            fehler.append('code.rechte: dms:post kennt das DMS erst ab 0.94.0 – bitte dms: ">=0.94.0" angeben')
    # Schnittstellen des Kerns (DMS #442): Vektoren gehören zu Dokumenten, das Paket muss sie lesen dürfen.
    ab = dms_untergrenze(dms_bereich)
    neu = 'neu' if ab is None or ab < DMS_VEKTOREN_AB else ''
    if 'dms:vektoren' in (rechte.get('schnittstellen') or []):
        if rechte.get('dokumente', 'keine') == 'keine':
            fehler.append('code.rechte.schnittstellen: dms:vektoren braucht auch code.rechte.dokumente: lesen – Vektoren gehören zu Dokumenten')
        if neu:
            fehler.append('code.rechte.schnittstellen: dms:vektoren kennt das DMS erst ab 0.122.0 – bitte dms: ">=0.122.0" angeben')
    if 'volltext.fertig' in (code.get('ereignisse') or []) and neu:
        fehler.append('code.ereignisse: volltext.fertig kennt das DMS erst ab 0.122.0 – bitte dms: ">=0.122.0" angeben')
    # dms:antworten und die Dienst-Adresse (DMS #444): ab 0.124.0.
    vor_antworten = ab is None or ab < DMS_ANTWORTEN_AB
    if 'dms:antworten' in (rechte.get('schnittstellen') or []) and vor_antworten:
        fehler.append('code.rechte.schnittstellen: dms:antworten kennt das DMS erst ab 0.124.0 – bitte dms: ">=0.124.0" angeben')
    # dms:erkennen (DMS #511): ab 0.125.0.
    if 'dms:erkennen' in (rechte.get('schnittstellen') or []) and (ab is None or ab < DMS_ERKENNEN_AB):
        fehler.append('code.rechte.schnittstellen: dms:erkennen kennt das DMS erst ab 0.125.0 – bitte dms: ">=0.125.0" angeben')
    # dms:uebersetzen (DMS #732): ab 0.204.0, ohne weitere Rechte.
    if 'dms:uebersetzen' in (rechte.get('schnittstellen') or []) and (ab is None or ab < DMS_UEBERSETZEN_AB):
        fehler.append('code.rechte.schnittstellen: dms:uebersetzen kennt das DMS erst ab 0.204.0 – bitte dms: ">=0.204.0" angeben')
    # dms:klassifizieren (DMS #939): ab 0.226.0, ohne weitere Rechte.
    if 'dms:klassifizieren' in (rechte.get('schnittstellen') or []) and (ab is None or ab < DMS_KLASSIFIZIEREN_AB):
        fehler.append('code.rechte.schnittstellen: dms:klassifizieren kennt das DMS erst ab 0.226.0 – bitte dms: ">=0.226.0" angeben')
    # dms:leerseiten (DMS #997): ab 0.255.0; markiert nur Seiten in Post – braucht Lesen von Post und ihren Dokumenten.
    if 'dms:leerseiten' in (rechte.get('schnittstellen') or []):
        if rechte.get('dokumente', 'keine') == 'keine' or not any(v in ('dms:post', ALLE_TYPEN) for v in (rechte.get('lesen') or [])):
            fehler.append('code.rechte.schnittstellen: dms:leerseiten braucht code.rechte.lesen mit dms:post (oder „*“) und code.rechte.dokumente: lesen – markiert wird nur in Post, die das Paket lesen darf')
        if ab is None or ab < DMS_LEERSEITEN_AB:
            fehler.append('code.rechte.schnittstellen: dms:leerseiten kennt das DMS erst ab 0.255.0 – bitte dms: ">=0.255.0" angeben')
    # dms:anlagen (DMS #998): ab 0.264.0; Anlagen entstehen nur beim Teilen einer Post – braucht Post lesen und schreiben, Dokumente schreiben.
    if 'dms:anlagen' in (rechte.get('schnittstellen') or []):
        if rechte.get('dokumente') != 'schreiben' or not all(any(v in ('dms:post', ALLE_TYPEN) for v in (rechte.get(art) or [])) for art in ('lesen', 'schreiben')):
            fehler.append('code.rechte.schnittstellen: dms:anlagen braucht code.rechte.lesen und code.rechte.schreiben mit dms:post (oder „*“) und code.rechte.dokumente: schreiben – Anlagen entstehen nur beim Teilen einer Post')
        if ab is None or ab < DMS_ANLAGEN_AB:
            fehler.append('code.rechte.schnittstellen: dms:anlagen kennt das DMS erst ab 0.264.0 – bitte dms: ">=0.264.0" angeben')
    # dms:nach-aussen (DMS #1564): ab 0.355.0; welches Paket sie nennen darf, prüft pruefe_nach_aussen.
    if 'dms:nach-aussen' in (rechte.get('schnittstellen') or []) and (ab is None or ab < DMS_NACH_AUSSEN_AB):
        v = version_text(DMS_NACH_AUSSEN_AB)
        fehler.append(f'code.rechte.schnittstellen: dms:nach-aussen kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    # dms:codes (DMS #1723): ab 0.337.0; das Paket liest die Seitenbilder selbst – braucht Lesen von Mappen und Dokumenten.
    if 'dms:codes' in (rechte.get('schnittstellen') or []):
        if rechte.get('dokumente', 'keine') == 'keine' or not (rechte.get('lesen') or []):
            fehler.append('code.rechte.schnittstellen: dms:codes braucht code.rechte.lesen und code.rechte.dokumente: lesen – das Paket liest die Seitenbilder selbst')
        if ab is None or ab < DMS_CODES_AB:
            fehler.append('code.rechte.schnittstellen: dms:codes kennt das DMS erst ab 0.337.0 – bitte dms: ">=0.337.0" angeben')
    # dms:texterkennung (DMS #458): ab 0.133.0; das Paket schreibt den Volltext, braucht also dokumente: schreiben.
    if 'dms:texterkennung' in (rechte.get('schnittstellen') or []):
        if rechte.get('dokumente') != 'schreiben':
            fehler.append('code.rechte.schnittstellen: dms:texterkennung braucht code.rechte.dokumente: schreiben – das Paket schreibt den Volltext')
        if ab is None or ab < DMS_TEXTERKENNUNG_AB:
            fehler.append('code.rechte.schnittstellen: dms:texterkennung kennt das DMS erst ab 0.133.0 – bitte dms: ">=0.133.0" angeben')
    # dms:umwandeln (DMS #577): ab 0.137.0; nur mit code.umwandeln, dem Ereignis datei.umwandeln und Lesen von Dokumenten.
    umwandeln = 'dms:umwandeln' in (rechte.get('schnittstellen') or [])
    typen = code.get('umwandeln') or []
    ereignis = 'datei.umwandeln' in (code.get('ereignisse') or [])
    if umwandeln:
        if not typen:
            fehler.append('code.rechte.schnittstellen: dms:umwandeln braucht code.umwandeln – die Dateitypen, die das Paket umwandelt')
        if rechte.get('dokumente', 'keine') == 'keine':
            fehler.append('code.rechte.schnittstellen: dms:umwandeln braucht auch code.rechte.dokumente: lesen – das Paket liest die Originaldatei')
        if not ereignis:
            fehler.append('code.rechte.schnittstellen: dms:umwandeln braucht das Ereignis datei.umwandeln in code.ereignisse')
    elif typen:
        fehler.append('code.umwandeln: braucht code.rechte.schnittstellen: [dms:umwandeln]')
    elif ereignis:
        fehler.append('code.ereignisse: datei.umwandeln gibt es nur mit code.rechte.schnittstellen: [dms:umwandeln]')
    if (umwandeln or typen or ereignis) and (ab is None or ab < DMS_UMWANDELN_AB):
        fehler.append('code.rechte.schnittstellen: dms:umwandeln kennt das DMS erst ab 0.137.0 – bitte dms: ">=0.137.0" angeben')
    # dms:volltext (DMS #614): ab 0.145.0; nur mit code.volltext, dem Ereignis datei.volltext und Lesen von Dokumenten.
    volltext = 'dms:volltext' in (rechte.get('schnittstellen') or [])
    vtypen = code.get('volltext') or []
    vereignis = 'datei.volltext' in (code.get('ereignisse') or [])
    if volltext:
        if not vtypen:
            fehler.append('code.rechte.schnittstellen: dms:volltext braucht code.volltext – die Dateitypen, für die das Paket den Volltext liefert')
        if rechte.get('dokumente', 'keine') == 'keine':
            fehler.append('code.rechte.schnittstellen: dms:volltext braucht auch code.rechte.dokumente: lesen – das Paket liest die Datei')
        if not vereignis:
            fehler.append('code.rechte.schnittstellen: dms:volltext braucht das Ereignis datei.volltext in code.ereignisse')
    elif vtypen:
        fehler.append('code.volltext: braucht code.rechte.schnittstellen: [dms:volltext]')
    elif vereignis:
        fehler.append('code.ereignisse: datei.volltext gibt es nur mit code.rechte.schnittstellen: [dms:volltext]')
    if (volltext or vtypen or vereignis) and (ab is None or ab < DMS_VOLLTEXT_AB):
        fehler.append('code.rechte.schnittstellen: dms:volltext kennt das DMS erst ab 0.145.0 – bitte dms: ">=0.145.0" angeben')
    # dms:archivfassung (DMS #631): ab 0.149.0; nur mit code.archivfassung.typen, dem Ereignis datei.archivfassung und Lesen
    # von Dokumenten. auswahl (DMS #660, ab 0.176.0) nennt je Art (pdf_text, pdf_scan, bilder; emails ab DMS #946) eine
    # Ja/Nein-Einstellung eines Abschnitts (an: diese Dokumente bekommen eine Archivfassung).
    archiv = 'dms:archivfassung' in (rechte.get('schnittstellen') or [])
    afass = code.get('archivfassung')
    aereignis = 'datei.archivfassung' in (code.get('ereignisse') or [])
    atypen = (afass.get('typen') or []) if isinstance(afass, dict) else []
    if archiv:
        if not atypen:
            fehler.append('code.rechte.schnittstellen: dms:archivfassung braucht code.archivfassung.typen – die Dateitypen, zu denen das Paket ein PDF/A ablegt')
        if rechte.get('dokumente', 'keine') == 'keine':
            fehler.append('code.rechte.schnittstellen: dms:archivfassung braucht auch code.rechte.dokumente: lesen – das Paket liest die Datei und ihren Volltext')
        if not aereignis:
            fehler.append('code.rechte.schnittstellen: dms:archivfassung braucht das Ereignis datei.archivfassung in code.ereignisse')
    elif afass is not None:
        fehler.append('code.archivfassung: braucht code.rechte.schnittstellen: [dms:archivfassung]')
    elif aereignis:
        fehler.append('code.ereignisse: datei.archivfassung gibt es nur mit code.rechte.schnittstellen: [dms:archivfassung]')
    if isinstance(afass, dict) and isinstance(afass.get('auswahl'), dict):
        felder = [f for b in code.get('einstellungen') or [] if isinstance(b, dict) and 'liste' not in b
                  for f in (b.get('felder') or []) if isinstance(f, dict)]
        for art, schluessel in afass['auswahl'].items():
            if not any(f.get('schluessel') == schluessel and f.get('typ') == 'janein' for f in felder):
                fehler.append(f'code.archivfassung.auswahl.{art}: der Schlüssel einer Einstellung vom Typ janein (Abschnitt, keine Liste) – an: diese Dokumente bekommen eine Archivfassung')
        if ab is None or ab < DMS_ARCHIV_AUSWAHL_AB:
            fehler.append('code.archivfassung.auswahl kennt das DMS erst ab 0.176.0 – bitte dms: ">=0.176.0" angeben')
        if 'emails' in afass['auswahl'] and (ab is None or ab < DMS_ARCHIV_EMAILS_AB):
            v = '.'.join(map(str, DMS_ARCHIV_EMAILS_AB))
            fehler.append(f'code.archivfassung.auswahl.emails kennt das DMS erst ab {v} – bitte dms: ">={v}" angeben')
    if (archiv or afass is not None or aereignis) and (ab is None or ab < DMS_ARCHIVFASSUNG_AB):
        fehler.append('code.rechte.schnittstellen: dms:archivfassung kennt das DMS erst ab 0.149.0 – bitte dms: ">=0.149.0" angeben')
    # dms:sicherung-lesen (DMS #585): ab 0.142.0, nur zusammen mit dem Ereignis sicherung.fertig.
    sichern = 'dms:sicherung-lesen' in (rechte.get('schnittstellen') or [])
    fertig = 'sicherung.fertig' in (code.get('ereignisse') or [])
    if sichern and not fertig:
        fehler.append('code.rechte.schnittstellen: dms:sicherung-lesen braucht das Ereignis sicherung.fertig in code.ereignisse')
    if fertig and not sichern:
        fehler.append('code.ereignisse: sicherung.fertig gibt es nur mit code.rechte.schnittstellen: [dms:sicherung-lesen]')
    if (sichern or fertig) and (ab is None or ab < DMS_SICHERUNG_AB):
        fehler.append('code.rechte.schnittstellen: dms:sicherung-lesen kennt das DMS erst ab 0.142.0 – bitte dms: ">=0.142.0" angeben')
    # dms:sicherung-holen (DMS #976): ab 0.290.0, nur zusammen mit dms:sicherung-lesen.
    if 'dms:sicherung-holen' in (rechte.get('schnittstellen') or []):
        if not sichern:
            fehler.append('code.rechte.schnittstellen: dms:sicherung-holen gibt es nur zusammen mit dms:sicherung-lesen')
        if ab is None or ab < DMS_SICHERUNG_HOLEN_AB:
            fehler.append('code.rechte.schnittstellen: dms:sicherung-holen kennt Ablago erst ab 0.290.0 – bitte dms: ">=0.290.0" angeben')
    adressen = [f for b in code.get('einstellungen') or [] if isinstance(b, dict) for f in (b.get('felder') or []) if isinstance(f, dict) and f.get('typ') == 'adresse']
    if adressen and vor_antworten:
        fehler.append('code.einstellungen: Einstellungen vom Typ adresse kennt das DMS erst ab 0.124.0 – bitte dms: ">=0.124.0" angeben')
    fehler += pruefe_paketreiter(code, ab)
    fehler += pruefe_wenn_karten(code, ab)
    # Einrichtung und Nachweise lesen (DMS #1054, ab 0.287.0): nie zusammen mit Netz – weder code.netz noch Dienst-Adresse.
    paketdaten = [k for k in ('einrichtung', 'nachweise') if rechte.get(k)]
    if paketdaten:
        if code.get('netz') or adressen:
            fehler.append('code.rechte.einrichtung und code.rechte.nachweise gibt es nur für Pakete ohne Netz (ohne code.netz und ohne Dienst-Adresse) – '
                          'die Angaben zeigen, wie das Haus abgesichert ist, und dürfen es nicht verlassen')
        if ab is None or ab < DMS_PAKETDATEN_AB:
            v = version_text(DMS_PAKETDATEN_AB)
            fehler.append(f'code.rechte.{" und code.rechte.".join(paketdaten)} kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    return fehler


def pruefe_paketreiter(code: dict, ab: tuple[int, ...] | None) -> list[str]:
    """code.anzeigen, code.einstellungen_pruefen, code.ausprobieren (DMS #996, #1004) und code.karten (DMS #680)."""
    fehler: list[str] = []
    ereignisse = code.get('ereignisse') or []
    if isinstance(code.get('anzeigen'), list):
        schluessel = [a.get('schluessel') for a in code['anzeigen'] if isinstance(a, dict)]
        for s in sorted({x for x in schluessel if schluessel.count(x) > 1}, key=str):
            fehler.append(f'code.anzeigen: Den Schlüssel „{s}“ gibt es doppelt')
    a = code.get('ausprobieren')
    if isinstance(a, dict) and a.get('ereignis') is not None and a.get('ereignis') not in ereignisse:
        fehler.append(f'code.ausprobieren: Das Ereignis „{a.get("ereignis")}“ muss auch in code.ereignisse stehen – damit ruft Ablago das Paket zum Ausprobieren auf')
    neu = [k for k in ('anzeigen', 'einstellungen_pruefen', 'ausprobieren') if k in code]
    if neu and (ab is None or ab < DMS_PAKETREITER_AB):
        v = version_text(DMS_PAKETREITER_AB)
        fehler.append(f'code.{", code.".join(neu)} kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    vorlagen = [v for v in code.get('druckvorlagen') or [] if isinstance(v, dict)]
    if vorlagen:
        schluessel = [v.get('schluessel') for v in vorlagen]
        for s in sorted({x for x in schluessel if schluessel.count(x) > 1}, key=str):
            fehler.append(f'code.druckvorlagen: Den Schlüssel „{s}“ gibt es doppelt')
        texte = {f.get('schluessel') for a in code.get('einstellungen') or [] if isinstance(a, dict) and 'abschnitt' in a
                 for f in a.get('felder') or [] if isinstance(f, dict) and f.get('typ') == 'text'}
        for v in vorlagen:
            for s in v.get('seiten') or []:
                if isinstance(s, dict) and s.get('barcode') not in texte:
                    fehler.append(f'code.druckvorlagen „{v.get("schluessel")}“: „{s.get("barcode")}“ ist kein Textfeld in code.einstellungen')
        if ab is None or ab < DMS_DRUCKVORLAGEN_AB:
            v = version_text(DMS_DRUCKVORLAGEN_AB)
            fehler.append(f'code.druckvorlagen kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    karten = code.get('karten')
    if isinstance(karten, list) and karten:
        if 'zeitplan.ausgefuehrt' not in ereignisse:
            fehler.append('code.karten braucht das Ereignis zeitplan.ausgefuehrt in code.ereignisse – so ruft Ablago die Karte auf')
        schluessel = [k.get('schluessel') for k in karten if isinstance(k, dict)]
        for s in sorted({x for x in schluessel if schluessel.count(x) > 1}, key=str):
            fehler.append(f'code.karten: Den Schlüssel „{s}“ gibt es doppelt')
        for k in karten:
            if not isinstance(k, dict):
                continue
            felder = [f.get('schluessel') for f in k.get('felder') or [] if isinstance(f, dict)]
            for s in sorted({x for x in felder if felder.count(x) > 1}, key=str):
                fehler.append(f'code.karten „{k.get("schluessel")}“: Das Feld „{s}“ gibt es doppelt')
        if ab is None or ab < DMS_PAKETDATEN_AB:
            v = version_text(DMS_PAKETDATEN_AB)
            fehler.append(f'code.karten kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    return fehler


def pruefe_nach_aussen(code: dict, paket_id: str) -> list[str]:
    """dms:nach-aussen (DMS #1564): „URL aufrufen“ und „E-Mail senden“ schaltet nur das offizielle Paket nach_aussen frei."""
    rechte = code.get('rechte') if isinstance(code.get('rechte'), dict) else {}
    if 'dms:nach-aussen' in (rechte.get('schnittstellen') or []) and paket_id != NACH_AUSSEN_PAKET:
        return [f'code.rechte.schnittstellen: dms:nach-aussen gibt es nur im Paket {NACH_AUSSEN_PAKET} – Ablago installiert kein anderes Paket damit']
    return []


def pruefe_wenn_karten(code: dict, ab: tuple[int, ...] | None) -> list[str]:
    """code.wenn_karten (Ablago #1318): Schlüssel und Werte nicht doppelt, keine festen Platzhalter, nur lesbare Mappentypen."""
    karten = [k for k in code.get('wenn_karten') or [] if isinstance(k, dict)]
    if not karten:
        return []
    fehler: list[str] = []
    rechte = code.get('rechte') if isinstance(code.get('rechte'), dict) else {}
    lesen = set(rechte.get('lesen') or []) | set(rechte.get('schreiben') or [])
    schluessel = [k.get('schluessel') for k in karten]
    for s in sorted({x for x in schluessel if schluessel.count(x) > 1}, key=str):
        fehler.append(f'code.wenn_karten: Den Schlüssel „{s}“ gibt es doppelt')
    for k in karten:
        wo = f'code.wenn_karten „{k.get("schluessel")}“'
        werte = [w.get('schluessel') for w in k.get('werte') or [] if isinstance(w, dict)]
        for s in sorted({x for x in werte if werte.count(x) > 1}, key=str):
            fehler.append(f'{wo}: Den Wert „{s}“ gibt es doppelt')
        for s in sorted({x for x in werte if x in WENN_RESERVIERT}, key=str):
            fehler.append(f'{wo}: „{s}“ ist schon ein fester Platzhalter in Automatisierungen – bitte einen anderen Schlüssel')
        for t in k.get('mappentypen') or []:
            if t == '*' or not ({t, t.split(':')[-1], '*'} & lesen):
                fehler.append(f'{wo}: Den Mappentyp „{t}“ muss das Paket lesen dürfen (code.rechte), und „*“ geht nicht')
    if ab is None or ab < DMS_WENN_KARTEN_AB:
        v = version_text(DMS_WENN_KARTEN_AB)
        fehler.append(f'code.wenn_karten kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    return fehler


def pruefe_mappentypen(code: dict, paket_id: str, typen: set, dms_bereich: str) -> list[str]:
    """code.mappentypen (DMS #670, #686): Pflicht mit Mappen-Ereignissen, nur mit ihnen; eigene oder fremde lesbare Mappentypen."""
    fehler: list[str] = []
    mit = [e for e in (code.get('ereignisse') or []) if e in MAPPEN_EREIGNISSE]
    liste = code.get('mappentypen') or []
    rechte = code.get('rechte') if isinstance(code.get('rechte'), dict) else {}
    lesen = set(rechte.get('lesen') or []) | set(rechte.get('schreiben') or [])
    if mit and not liste:
        fehler.append(f'code.ereignisse: {", ".join(mit)} braucht code.mappentypen – die eigenen Mappentypen, zu denen das Paket die Ereignisse bekommt')
    if liste and not mit:
        fehler.append('code.mappentypen: nur mit Mappen-Ereignissen in code.ereignisse (' + ', '.join(MAPPEN_EREIGNISSE) + ')')
    fremd = False
    for k in liste:
        if not isinstance(k, str) or not TYPVERWEIS.match(k):
            fehler.append(f'code.mappentypen: „{k}“ – Schlüssel eines eigenen Mappentyps, Verweis wie paket:typ bzw. dms:post oder „*“')
        elif k == 'dms:benutzer':
            fehler.append('code.mappentypen: dms:benutzer ist für Pakete nicht erlaubt – Pakete sehen keine Benutzer')
        elif k == '*':
            fremd = True
            if '*' not in lesen:
                fehler.append('code.mappentypen: „*“ (alle Mappentypen) geht nur mit code.rechte.lesen: ["*"]')
        elif ':' in k and not k.startswith(f'{paket_id}:'):
            fremd = True
            if not ({k, '*'} & lesen):
                fehler.append(f'code.mappentypen: „{k}“ – das Paket muss diesen Mappentyp auch lesen dürfen (code.rechte.lesen)')
        elif k.split(':')[-1] not in typen:
            fehler.append(f'code.mappentypen: Mappentyp „{k}“ gibt es in diesem Paket nicht – fremde Mappentypen bitte mit Präfix, z. B. basis:vertrag')
        elif not ({k, k.split(':')[-1], f'{paket_id}:{k.split(":")[-1]}', '*'} & lesen):
            fehler.append(f'code.mappentypen: „{k}“ – das Paket muss diesen Mappentyp auch lesen dürfen (code.rechte.lesen)')
    if (mit or liste):
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_MAPPEN_EREIGNISSE_AB:
            fehler.append('code.ereignisse: Ereignisse zu Mappen kennt das DMS erst ab 0.153.0 – bitte dms: ">=0.153.0" angeben')
        elif fremd and ab < DMS_FREMDE_MAPPENTYPEN_AB:
            fehler.append('code.mappentypen: fremde Mappentypen und „*“ kennt das DMS erst ab 0.166.0 – bitte dms: ">=0.166.0" angeben')
    return fehler


# Feld-Eigenschaft „für die Erkennung nutzen“ (DMS #336/#391, ab 0.113.0): welche Arten zu welcher Feldart passen
# – wie artenFuer im DMS (shared/src/erkennung.ts). Passwort, Ja/Nein und formatierter Text nie.
DMS_ERKENNUNG_AB = (0, 113, 0)
_TEXTARTEN = {'name', 'vorname', 'nachname', 'funktion', 'nummer', 'iban', 'ustid', 'email', 'internet', 'telefon', 'mobil', 'fax',
              'strasse', 'hausnummer', 'plz', 'ort'}
# Erkennungsart code (DMS #1723, ab 0.337.0): Inhalt eines QR-Codes oder Barcodes, nur an Text und Langtext; dazu
# codeart (Art wie im Paket Barcodes) und muster (regulärer Ausdruck auf den ganzen Inhalt, höchstens 200 Zeichen).
DMS_CODE_ERKENNUNG_AB = (0, 337, 0)
# Angaben auf Rechnungen (DMS #1905), nur an Text und Langtext: Steuerangabe (USt-IdNr., Steuernummer, Sätze, Hinweise)
# ab 0.355.0, Leistungszeit (Tag, Zeitraum oder Monat der Leistung) ab 0.357.0.
DMS_RECHNUNG_ERKENNUNG_AB = {'steuerangabe': (0, 355, 0), 'leistungszeit': (0, 357, 0)}
_TEXTARTEN = _TEXTARTEN | {'code'} | set(DMS_RECHNUNG_ERKENNUNG_AB)
# Zeitraum und Prozent (DMS #1035, ab 0.227.0): „Aus Dokument ausfüllen“ liest „3 Monate“ und „19 %“.
DMS_ZEITRAUM_ERKENNUNG_AB = (0, 227, 0)
ERKENNUNG_ARTEN = {
    'text': _TEXTARTEN, 'langtext': _TEXTARTEN, 'zahl': {'nummer', 'plz', 'hausnummer', 'betrag'},
    'betrag': {'betrag'}, 'datum': {'datum'}, 'auswahl': {'auswahl'}, 'referenz': {'verweis'},
    'zeitraum': {'zeitraum'}, 'prozent': {'prozent'},
}


def pruefe_erkennung(typen: list, dms_bereich: str) -> list[str]:
    """erkennung an Feldern: nur bei geeigneten Feldarten, Art passend zur Feldart; braucht dms: ">=0.113.0"."""
    fehler: list[str] = []
    benutzt = code = zeitraum = False
    rechnung: set[str] = set()
    for t in typen:
        if not isinstance(t, dict):
            continue
        for f in t.get('felder') or []:
            if not isinstance(f, dict) or 'erkennung' not in f:
                continue
            wo = f'mappentypen/{t.get("schluessel")}/{f.get("key")}'
            e, typ = f['erkennung'], f.get('typ')
            benutzt = True
            zeitraum = zeitraum or typ in ('zeitraum', 'prozent')
            if isinstance(e, dict):
                rechnung |= {e.get('art')} & set(DMS_RECHNUNG_ERKENNUNG_AB)
                if e.get('art') == 'code':
                    code = True
                    if isinstance(e.get('muster'), str):
                        try:
                            re.compile(e['muster'])
                        except re.error as x:
                            fehler.append(f'{wo}: erkennung.muster ist kein gültiger regulärer Ausdruck ({x})')
                elif 'codeart' in e or 'muster' in e:
                    fehler.append(f'{wo}: erkennung.codeart und erkennung.muster gibt es nur bei art: code')
            if typ not in ERKENNUNG_ARTEN:
                fehler.append(f'{wo}: erkennung gibt es nicht bei Feldart „{typ}“ (nur {", ".join(sorted(ERKENNUNG_ARTEN))})')
            elif isinstance(e, dict) and e.get('art') is not None and e['art'] not in ERKENNUNG_ARTEN[typ]:
                fehler.append(f'{wo}: erkennung.art „{e["art"]}“ passt nicht zur Feldart „{typ}“ (möglich: {", ".join(sorted(ERKENNUNG_ARTEN[typ]))})')
    if benutzt:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_ERKENNUNG_AB:
            fehler.append('mappentypen: erkennung kennt das DMS erst ab 0.113.0 – bitte dms: ">=0.113.0" angeben')
        elif code and ab < DMS_CODE_ERKENNUNG_AB:
            fehler.append('mappentypen: erkennung.art code kennt das DMS erst ab 0.337.0 – bitte dms: ">=0.337.0" angeben')
        elif zeitraum and ab < DMS_ZEITRAUM_ERKENNUNG_AB:
            fehler.append('mappentypen: erkennung an Zeitraum und Prozent kennt das DMS erst ab 0.227.0 – bitte dms: ">=0.227.0" angeben')
        for art in sorted(rechnung) if ab is not None else []:
            if ab < DMS_RECHNUNG_ERKENNUNG_AB[art]:
                v = '.'.join(map(str, DMS_RECHNUNG_ERKENNUNG_AB[art]))
                fehler.append(f'mappentypen: erkennung.art {art} kennt das DMS erst ab {v} – bitte dms: ">={v}" angeben')
    return fehler



# Zeitraum und Ableiten aus einem Datum (DMS #1646/#1648, ab 0.321.0): erkennung.endeVon am Datumsfeld für das Ende
# nennt das Datumsfeld für den Beginn; ausDatum am Verweisfeld nennt ein Datumsfeld dieses Typs und das Jahr-/Datumsfeld
# des Zieltyps (bei eigenen Typen geprüft).
DMS_ZEITRAUM_AB = (0, 321, 0)
# ausDatum.datumFeld als Liste (DMS #1730, ab 0.353.0): das erste gefüllte Feld zählt, höchstens 5, ohne Doppelte.
DMS_AUSDATUM_LISTE_AB = (0, 353, 0)
AUSDATUM_FELDER_MAX = 5


def pruefe_zeitraum(typen: list, dms_bereich: str) -> list[str]:
    """erkennung.endeVon und ausDatum: auf Datumsfelder dieses Typs, Ziel passend; dms: ">=0.321.0"."""
    fehler: list[str] = []
    benutzt = False
    liste = False
    eigene = {t.get('schluessel'): t for t in typen if isinstance(t, dict)}
    for t in eigene.values():
        felder = {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)}
        for f in felder.values():
            wo = f'mappentypen/{t.get("schluessel")}/{f.get("key")}'
            ende = (f.get('erkennung') or {}).get('endeVon') if isinstance(f.get('erkennung'), dict) else None
            if ende is not None:
                benutzt = True
                if f.get('typ') != 'datum':
                    fehler.append(f'{wo}: erkennung.endeVon gibt es nur an Datumsfeldern (dem Ende des Zeitraums)')
                elif ende == f.get('key') or (felder.get(ende) or {}).get('typ') != 'datum':
                    fehler.append(f'{wo}: erkennung.endeVon „{ende}“ muss ein anderes Datumsfeld dieses Mappentyps nennen (den Beginn)')
            if 'ausDatum' in f:
                benutzt = True
                a = f['ausDatum'] if isinstance(f['ausDatum'], dict) else {}
                if f.get('typ') != 'referenz':
                    fehler.append(f'{wo}: ausDatum gibt es nur an Verweisfeldern')
                    continue
                datum_felder = a.get('datumFeld')
                if isinstance(datum_felder, list):
                    liste = True
                    if not 1 <= len(datum_felder) <= AUSDATUM_FELDER_MAX:
                        fehler.append(f'{wo}: ausDatum.datumFeld nennt 1 bis {AUSDATUM_FELDER_MAX} Datumsfelder')
                    elif len(set(map(str, datum_felder))) != len(datum_felder):
                        fehler.append(f'{wo}: ausDatum.datumFeld nennt ein Feld doppelt')
                else:
                    datum_felder = [datum_felder]
                for df in datum_felder:
                    if not isinstance(df, str) or (felder.get(df) or {}).get('typ') != 'datum':
                        fehler.append(f'{wo}: ausDatum.datumFeld „{df}“ ist kein Datumsfeld dieses Mappentyps')
                ziele = f.get('ziel') or f.get('zielOptional') or []
                ziele = [ziele] if isinstance(ziele, str) else ziele
                for z in ziele:
                    zt = eigene.get(z)
                    if zt is None:
                        continue
                    zf = {g.get('key'): g for g in zt.get('felder') or [] if isinstance(g, dict)}.get(a.get('zielFeld'))
                    if zf is None or zf.get('typ') not in ('text', 'zahl', 'datum'):
                        fehler.append(f'{wo}: ausDatum.zielFeld „{a.get("zielFeld")}“ ist im Zieltyp „{z}“ kein Text-, Zahl- oder Datumsfeld')
    if benutzt:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_ZEITRAUM_AB:
            fehler.append('mappentypen: erkennung.endeVon und ausDatum kennt das DMS erst ab 0.321.0 – bitte dms: ">=0.321.0" angeben')
        elif liste and ab < DMS_AUSDATUM_LISTE_AB:
            fehler.append('mappentypen: mehrere Felder in ausDatum.datumFeld kennt das DMS erst ab 0.353.0 – bitte dms: ">=0.353.0" angeben')
    return fehler

# Erkennungswörter (DMS #1714, ab 0.335.0): erkennung.woerter.vor (nicht an Verweisfeldern) und erkennung.woerter.jeOption
# (nur bei Auswahl, Schlüssel = feste Option). Ablago übergeht unbekannte Optionen und zu kurze Wörter still – hier ein Fehler,
# damit nichts unbemerkt fehlt. Genauigkeit „Monat“ an Datumsfeldern (DMS #1722, ab 0.336.0).
DMS_ERKENNUNGSWOERTER_AB = (0, 335, 0)
# Nur Überschriften (DMS #1901, ab 0.352.0): erkennung.ueberschrift an Auswahlfeldern (Mahnstufe).
DMS_UEBERSCHRIFT_AB = (0, 352, 0)
# Standard (DMS #1903, ab 0.352.0): erkennung.standard an Verweisfeldern – das Ja/Nein-Feld des Zieltyps (etwa „Standard
# für Überweisungen“ am Konto), wenn: ein Auswahlfeld dieses Typs mit einer seiner Optionen.
DMS_STANDARD_AB = (0, 352, 0)
DMS_DATUM_MONAT_AB = (0, 336, 0)


def pruefe_woerter_und_genauigkeit(typen: list, dms_bereich: str) -> list[str]:
    """erkennung.woerter passend zur Feldart und zu den Optionen; genauigkeit nur an Datumsfeldern; Mindestversionen."""
    fehler: list[str] = []
    woerter = monat = ueberschrift = standard = False
    for t in typen:
        if not isinstance(t, dict):
            continue
        felder = {g.get('key'): g for g in t.get('felder') or [] if isinstance(g, dict)}
        for f in t.get('felder') or []:
            if not isinstance(f, dict):
                continue
            wo = f'mappentypen/{t.get("schluessel")}/{f.get("key")}'
            if 'genauigkeit' in f:
                if f.get('typ') != 'datum':
                    fehler.append(f'{wo}: genauigkeit gibt es nur an Datumsfeldern')
                elif f['genauigkeit'] == 'monat':
                    monat = True
            e = f.get('erkennung')
            if isinstance(e, dict) and 'ueberschrift' in e:
                ueberschrift = True
                if f.get('typ') != 'auswahl':
                    fehler.append(f'{wo}: erkennung.ueberschrift gibt es nur bei Feldart „auswahl“')
                elif not ((e.get('woerter') or {}).get('jeOption') if isinstance(e.get('woerter'), dict) else None):
                    fehler.append(f'{wo}: erkennung.ueberschrift zählt nur Wörter aus woerter.jeOption – bitte welche angeben')
            if isinstance(e, dict) and 'standard' in e:
                standard = True
                fehler += _pruefe_standard(wo, f, e['standard'], felder, typen)
            w = e.get('woerter') if isinstance(e, dict) else None
            if not isinstance(w, dict):
                continue
            woerter = True
            if w.get('vor') and f.get('typ') == 'referenz':
                fehler.append(f'{wo}: erkennung.woerter.vor gibt es nicht an Verweisfeldern')
            je = w.get('jeOption')
            if je is None:
                continue
            if f.get('typ') != 'auswahl':
                fehler.append(f'{wo}: erkennung.woerter.jeOption gibt es nur bei Feldart „auswahl“')
                continue
            optionen = {str(o) for o in f.get('optionen') or []}
            for o in (je if isinstance(je, dict) else {}):
                if o not in optionen:
                    fehler.append(f'{wo}: erkennung.woerter.jeOption nennt „{o}“, das ist keine Option des Felds')
    ab = dms_untergrenze(dms_bereich) if (woerter or monat or ueberschrift or standard) else None
    if woerter and (ab is None or ab < DMS_ERKENNUNGSWOERTER_AB):
        fehler.append('mappentypen: erkennung.woerter kennt das DMS erst ab 0.335.0 – bitte dms: ">=0.335.0" angeben')
    if ueberschrift and (ab is None or ab < DMS_UEBERSCHRIFT_AB):
        fehler.append('mappentypen: erkennung.ueberschrift kennt das DMS erst ab 0.352.0 – bitte dms: ">=0.352.0" angeben')
    if monat and (ab is None or ab < DMS_DATUM_MONAT_AB):
        fehler.append('mappentypen: genauigkeit monat kennt das DMS erst ab 0.336.0 – bitte dms: ">=0.336.0" angeben')
    if standard and (ab is None or ab < DMS_STANDARD_AB):
        fehler.append('mappentypen: erkennung.standard kennt das DMS erst ab 0.352.0 – bitte dms: ">=0.352.0" angeben')
    return fehler


def _pruefe_standard(wo: str, f: dict, st: object, felder: dict, typen: list) -> list[str]:
    """erkennung.standard: nur an Verweisfeldern mit einem Zieltyp; feld ist (im selben Paket prüfbar) dort ein Ja/Nein-Feld;
    wenn nennt ein Auswahlfeld dieses Typs und eine seiner Optionen."""
    if f.get('typ') != 'referenz':
        return [f'{wo}: erkennung.standard gibt es nur an Verweisfeldern']
    ziele = f.get('ziel') if isinstance(f.get('ziel'), list) else [f.get('ziel')]
    if len(ziele) != 1 or not isinstance(ziele[0], str):
        return [f'{wo}: erkennung.standard braucht genau einen Zieltyp (ziel)']
    if not isinstance(st, dict):
        return []
    fehler: list[str] = []
    ziel = next((t for t in typen if isinstance(t, dict) and t.get('schluessel') == ziele[0]), None)
    if ziel is not None:
        zf = next((g for g in ziel.get('felder') or [] if isinstance(g, dict) and g.get('key') == st.get('feld')), None)
        if zf is None or zf.get('typ') != 'janein':
            fehler.append(f'{wo}: erkennung.standard.feld „{st.get("feld")}“ ist kein Ja/Nein-Feld von „{ziele[0]}“')
    wenn = st.get('wenn')
    if isinstance(wenn, dict):
        wf = felder.get(wenn.get('feld'))
        if wf is None or wf.get('typ') != 'auswahl':
            fehler.append(f'{wo}: erkennung.standard.wenn.feld „{wenn.get("feld")}“ ist kein Auswahlfeld dieses Mappentyps')
        elif str(wenn.get('wert')) not in {str(o) for o in wf.get('optionen') or []}:
            fehler.append(f'{wo}: erkennung.standard.wenn.wert „{wenn.get("wert")}“ ist keine Option von „{wenn.get("feld")}“')
    return fehler


# Text → Verweis (DMS #534, ab 0.120.0): Ein Verweisfeld nennt mit aus_text das bisherige Textfeld. Das DMS legt den
# Verweis beim Update zusätzlich an; der Administrator wandelt die Angaben danach mit Vorschau um.
DMS_AUS_TEXT_AB = (0, 120, 0)


def pruefe_aus_text(typen: list, dms_bereich: str) -> list[str]:
    """aus_text nur an Verweisfeldern, nicht Pflicht, nennt ein anderes Feld (falls noch im Paket: Text); dms: ">=0.120.0"."""
    fehler: list[str] = []
    benutzt = False
    for t in typen:
        if not isinstance(t, dict):
            continue
        felder = {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)}
        for f in felder.values():
            if 'aus_text' not in f:
                continue
            benutzt = True
            wo = f'mappentypen/{t.get("schluessel")}/{f.get("key")}'
            quelle = felder.get(f['aus_text'])
            if f.get('typ') != 'referenz':
                fehler.append(f'{wo}: aus_text gibt es nur bei Verweisfeldern (typ: referenz)')
            elif f['aus_text'] == f.get('key'):
                fehler.append(f'{wo}: aus_text muss ein anderes Feld nennen – das bisherige Textfeld')
            elif quelle is not None and quelle.get('typ') not in ('text', 'langtext'):
                fehler.append(f'{wo}: aus_text „{f["aus_text"]}“ ist kein Textfeld (text oder langtext)')
            if f.get('pflicht'):
                fehler.append(f'{wo}: ein Verweisfeld mit aus_text darf keine Pflicht sein – sonst passen vorhandene Mappen nach dem Update nicht mehr')
    if benutzt:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_AUS_TEXT_AB:
            fehler.append('mappentypen: aus_text kennt das DMS erst ab 0.120.0 – bitte dms: ">=0.120.0" angeben')
    return fehler


# Auswahlfilter (DMS #172, #173) und „folgt aus“ (DMS #886, ab 0.225.0) an Verweisfeldern. Ablago prüft beim Installieren
# alles noch einmal gegen die echten Mappentypen; hier, was sich im Paket selbst sehen lässt.
DMS_FOLGT_AUS_AB = (0, 225, 0)


def pruefe_verweise(typen: list, dms_bereich: str) -> list[str]:
    """auswahlFilter und folgtAus nur an Verweisfeldern, Felder gibt es (soweit im Paket), keine Kreise; folgtAus braucht dms: ">=0.225.0"."""
    fehler: list[str] = []
    benutzt = False
    eigene = {t.get('schluessel'): t for t in typen if isinstance(t, dict)}

    def felder_von(ziel) -> dict | None:
        """Felder eines Typs dieses Pakets (ziel ohne Präfix); None bei Typen anderer Pakete."""
        t = eigene.get(ziel) if isinstance(ziel, str) and ':' not in ziel else None
        return {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)} if t else None

    for t in typen:
        if not isinstance(t, dict):
            continue
        felder = {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)}
        for f in felder.values():
            wo = f'mappentypen/{t.get("schluessel")}/{f.get("key")}'
            af = f.get('auswahlFilter')
            if af is not None:
                if f.get('typ') != 'referenz':
                    fehler.append(f'{wo}: auswahlFilter gibt es nur bei Verweisfeldern (typ: referenz)')
                elif not isinstance(af, list) or not all(isinstance(b, dict) and b.get('art') == 'feld' and isinstance(b.get('feld'), str) and isinstance(b.get('op'), str) for b in af):
                    fehler.append(f'{wo}: auswahlFilter ist eine Liste von Bedingungen {{ art: feld, feld, op, wert }}')
                else:
                    ziel = felder_von(f.get('ziel'))
                    for b in af:
                        if ziel is not None and b['feld'] not in ziel and not b['feld'].startswith('_'):
                            fehler.append(f'{wo}: auswahlFilter nennt „{b["feld"]}“ – das Feld gibt es im Ziel-Mappentyp nicht')
                        w = b.get('wert')
                        if isinstance(w, dict) and w.get('art') == 'eigenesFeld' and (w.get('feld') == f.get('key') or w.get('feld') not in felder):
                            fehler.append(f'{wo}: auswahlFilter nimmt den Wert aus „{w.get("feld")}“ – das muss ein anderes Feld dieses Mappentyps sein')
            fa = f.get('folgtAus')
            if fa is None:
                continue
            benutzt = True
            if f.get('typ') != 'referenz':
                fehler.append(f'{wo}: folgtAus gibt es nur bei Verweisfeldern (typ: referenz)')
                continue
            if not isinstance(fa, dict) or not isinstance(fa.get('feld'), str) or not isinstance(fa.get('zielFeld'), str):
                fehler.append(f'{wo}: folgtAus braucht feld (ein Verweisfeld dieses Mappentyps) und zielFeld (ein Verweisfeld in dessen Ziel)')
                continue
            q = felder.get(fa['feld'])
            if q is None or q is f:
                fehler.append(f'{wo}: folgtAus.feld „{fa["feld"]}“ ist kein anderes Feld dieses Mappentyps')
            elif q.get('typ') != 'referenz' or q.get('mehrfach'):
                fehler.append(f'{wo}: folgtAus.feld „{fa["feld"]}“ ist kein Verweisfeld mit einer Mappe')
            else:
                ziel = felder_von(q.get('ziel'))
                zf = ziel.get(fa['zielFeld']) if ziel is not None else None
                if ziel is not None and zf is None:
                    fehler.append(f'{wo}: folgtAus.zielFeld „{fa["zielFeld"]}“ gibt es in „{q.get("ziel")}“ nicht')
                elif zf is not None and (zf.get('typ') != 'referenz' or zf.get('mehrfach') or zf.get('ziel') != f.get('ziel')):
                    fehler.append(f'{wo}: folgtAus.zielFeld „{fa["zielFeld"]}“ zeigt nicht auf eine einzelne Mappe vom selben Mappentyp wie dieses Feld')
        # Keine Kreise (a folgt aus b, b folgt aus a).
        kante = {k: f['folgtAus'].get('feld') for k, f in felder.items() if isinstance(f.get('folgtAus'), dict)}
        im_kreis: set = set()
        for start in kante:
            weg, k = [], start
            while k in kante and k not in weg:
                weg.append(k)
                k = kante[k]
            if k in weg:
                im_kreis.update(weg[weg.index(k):])
        if im_kreis:
            fehler.append(f'mappentypen/{t.get("schluessel")}: folgtAus im Kreis: {", ".join(sorted(im_kreis))}')
    if benutzt:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_FOLGT_AUS_AB:
            fehler.append('mappentypen: folgtAus kennt das DMS erst ab 0.225.0 – bitte dms: ">=0.225.0" angeben')
    return fehler


# Feldformate und Datumsgrenzen (DMS #535, ab 0.121.0) – wie shared/src/feldformate.ts im DMS.
DMS_FORMATE_AB = (0, 121, 0)
FELDFORMATE = ('email', 'telefon', 'internetseite', 'iban', 'plz', 'nummernbereich')
DMS_NUMMERNBEREICH_AB = (0, 357, 0)  # format: nummernbereich (Ablago #2283)
HEUTE = 'heute'
# Länge einer IBAN je Land (SWIFT IBAN Registry) – wie IBAN_LAENGEN im DMS (shared/src/erkennung.ts).
IBAN_LAENGEN = {
    'AD': 24, 'AE': 23, 'AL': 28, 'AT': 20, 'AZ': 28, 'BA': 20, 'BE': 16, 'BG': 22, 'BH': 22, 'BI': 27, 'BR': 29, 'BY': 28, 'CH': 21,
    'CR': 22, 'CY': 28, 'CZ': 24, 'DE': 22, 'DJ': 27, 'DK': 18, 'DO': 28, 'EE': 20, 'EG': 29, 'ES': 24, 'FI': 18, 'FK': 18, 'FO': 18,
    'FR': 27, 'GB': 22, 'GE': 22, 'GI': 23, 'GL': 18, 'GR': 27, 'GT': 28, 'HR': 21, 'HU': 28, 'IE': 22, 'IL': 23, 'IQ': 23, 'IS': 26,
    'IT': 27, 'JO': 30, 'KW': 30, 'KZ': 20, 'LB': 28, 'LC': 32, 'LI': 21, 'LT': 20, 'LU': 20, 'LV': 21, 'LY': 25, 'MC': 27, 'MD': 24,
    'ME': 22, 'MK': 19, 'MN': 20, 'MR': 27, 'MT': 31, 'MU': 30, 'NI': 28, 'NL': 18, 'NO': 15, 'OM': 23, 'PK': 24, 'PL': 28, 'PS': 29,
    'PT': 25, 'QA': 29, 'RO': 24, 'RS': 22, 'RU': 33, 'SA': 24, 'SC': 31, 'SD': 18, 'SE': 24, 'SI': 19, 'SK': 24, 'SM': 27, 'SO': 23,
    'ST': 25, 'SV': 28, 'TL': 23, 'TN': 24, 'TR': 26, 'UA': 29, 'VA': 22, 'VG': 24, 'XK': 20, 'YE': 30,
}
DEUTSCHLAND = {'deutschland', 'de', 'deu', 'd', 'germany', 'bundesrepublik deutschland', 'brd'}


def ist_datumsgrenze(v) -> bool:
    """„heute“ oder ein Datum JJJJ-MM-TT."""
    import datetime
    if v == HEUTE:
        return True
    if isinstance(v, datetime.date):  # YAML liest 2000-01-01 ohne Anführungszeichen als Datum
        return True
    if not isinstance(v, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', v):
        return False
    try:
        datetime.date.fromisoformat(v)
        return True
    except ValueError:
        return False


def iban_ok(s: str) -> bool:
    i = re.sub(r'\s', '', s).upper()
    if not re.fullmatch(r'[A-Z]{2}\d{2}[A-Z0-9]+', i) or IBAN_LAENGEN.get(i[:2]) != len(i):
        return False
    return int(''.join(str(int(c, 36)) for c in i[4:] + i[:4])) % 97 == 1


def format_fehler(f: dict, wert, werte: dict, alle: list, heute: str) -> str | None:
    """Was an einem Beispielwert nicht zu Format bzw. Grenzen passt; None = passt (oder leer)."""
    if wert is None or wert == '':
        return None
    fmt = f.get('format')
    if f.get('typ') == 'text' and fmt in FELDFORMATE:
        w = str(wert).strip()
        if fmt == 'email' and not re.fullmatch(r'[^\s@<>()\[\]",;:]+@(?:[^\W_](?:[\w-]*[^\W_])?\.)+[^\W\d_]{2,}', w):
            return 'keine gültige E-Mail-Adresse'
        if fmt == 'telefon' and (not re.fullmatch(r'\+?[\d\s/()-]+', w) or len(re.findall(r'\d', w)) < 3):
            return 'keine gültige Telefonnummer (nur Ziffern, + am Anfang, Leerzeichen, /, -, Klammern)'
        if fmt == 'internetseite':
            u = w if re.match(r'[a-z][a-z0-9+.-]*://', w, re.I) else f'https://{w}'
            if re.search(r'\s', u) or not re.fullmatch(r'https?://[^/?#.\s]+(\.[^/?#.\s]+)+(:\d+)?([/?#]\S*)?', u, re.I):
                return 'keine gültige Internetseite'
        if fmt == 'iban' and not iban_ok(w):
            return 'keine gültige IBAN (Länge des Landes oder Prüfziffer)'
        if fmt == 'plz':
            lf = next((x for x in alle if isinstance(x, dict) and x.get('key') == f.get('landFeld')), None)
            land = werte.get(lf['key']) if lf else None
            if land in (None, '') and lf:
                land = lf.get('standard')
            deutsch = not lf or land in (None, '') or str(land).strip().lower() in DEUTSCHLAND
            if deutsch and not re.fullmatch(r'\d{5}', w):
                return 'keine deutsche PLZ (genau 5 Ziffern)'
    if f.get('typ') == 'datum':
        w = str(wert)
        grenze = lambda g: heute if g == HEUTE else (str(g) if ist_datumsgrenze(g) else None)  # noqa: E731
        lo, hi = grenze(f.get('min')), grenze(f.get('max'))
        if lo and w < lo:
            return f'liegt vor {"heute" if f.get("min") == HEUTE else lo}'
        if hi and w > hi:
            return f'liegt nach {"heute" if f.get("max") == HEUTE else hi}'
    return None


def pruefe_formate(typen: list, beispiele: list, dms_bereich: str, heute: str | None = None) -> list[str]:
    """format, landFeld und Datumsgrenzen an Feldern; Beispiele müssen passen; braucht dms: ">=0.121.0"."""
    import datetime
    heute = heute or datetime.date.today().isoformat()
    fehler: list[str] = []
    benutzt = False
    je_typ: dict = {}
    for t in typen:
        if not isinstance(t, dict):
            continue
        felder = [f for f in t.get('felder') or [] if isinstance(f, dict)]
        je_typ[t.get('schluessel')] = felder
        for f in felder:
            wo = f'mappentypen/{t.get("schluessel")}/{f.get("key")}'
            typ = f.get('typ')
            if 'format' in f:
                benutzt = True
                if typ != 'text':
                    fehler.append(f'{wo}: format gibt es nur bei Feldart „text“')
                elif f['format'] not in FELDFORMATE:
                    fehler.append(f'{wo}: format „{f["format"]}“ gibt es nicht (möglich: {", ".join(FELDFORMATE)})')
            if 'landFeld' in f:
                benutzt = True
                lf = next((x for x in felder if x.get('key') == f['landFeld']), None)
                if f.get('format') != 'plz':
                    fehler.append(f'{wo}: landFeld gibt es nur bei format: plz')
                elif not lf or lf is f or lf.get('typ') not in ('text', 'auswahl'):
                    fehler.append(f'{wo}: landFeld „{f["landFeld"]}“ ist kein Text- oder Auswahlfeld dieses Mappentyps')
            if typ == 'datum' and ('min' in f or 'max' in f):
                benutzt = True
                for k in ('min', 'max'):
                    if k in f and not ist_datumsgrenze(f[k]):
                        fehler.append(f'{wo}: {k} bei einem Datum ist „heute“ oder ein Datum JJJJ-MM-TT')
                lo, hi = f.get('min'), f.get('max')
                if ist_datumsgrenze(lo) and ist_datumsgrenze(hi) and HEUTE not in (lo, hi) and str(lo) > str(hi):
                    fehler.append(f'{wo}: min liegt nach max')
    for i, b in enumerate(beispiele or []):
        if not isinstance(b, dict) or not isinstance(b.get('werte'), dict):
            continue
        felder = je_typ.get(b.get('typ'), [])
        for f in felder:
            x = format_fehler(f, b['werte'].get(f.get('key')), b['werte'], felder, heute)
            if x:
                fehler.append(f'beispiele[{i}] ({b.get("typ")}): {f.get("key")} „{b["werte"].get(f.get("key"))}“ – {x}')
    if benutzt:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_FORMATE_AB:
            fehler.append('mappentypen: format, landFeld und Datumsgrenzen kennt das DMS erst ab 0.121.0 – bitte dms: ">=0.121.0" angeben')
        if any(isinstance(f, dict) and f.get('format') == 'nummernbereich' for felder in je_typ.values() for f in felder) and (ab is None or ab < DMS_NUMMERNBEREICH_AB):
            v = version_text(DMS_NUMMERNBEREICH_AB)
            fehler.append(f'mappentypen: format nummernbereich kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    return fehler


def falte(w: str) -> str:
    """Wie das DMS vergleicht: ohne Akzente und Umlautpunkte, ß als ss, klein."""
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', w) if not unicodedata.combining(c)).replace('ß', 'ss').lower()


def pruefe_wortlisten(gruppen: list, dms_bereich: str) -> list[str]:
    """inhalt.wortlisten: keine doppelten Wörter in einer Gruppe (gefaltet), passende DMS-Version."""
    fehler: list[str] = []
    for i, g in enumerate(gruppen, 1):
        woerter = [w.strip() for w in (g.get('woerter') or []) if isinstance(w, str)] if isinstance(g, dict) else []
        gefaltet = [falte(w) for w in woerter]
        doppelt = sorted({w for w, f in zip(woerter, gefaltet) if gefaltet.count(f) > 1})
        if doppelt:
            fehler.append(f'wortlisten[{i}]: Wörter doppelt (Groß-/Kleinschreibung und Umlaute zählen nicht): {", ".join(doppelt)}')
    if gruppen:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_WORTLISTEN_AB:
            fehler.append('inhalt.wortlisten: Wortlisten kennt das DMS erst ab 0.127.0 – bitte dms: ">=0.127.0" angeben')
    return fehler


def _region_feiertag(i: int, f, ids: set, fehler: list[str]) -> None:
    """Eine Regel unter feiertage – wie Ablago beim Installieren (shared/src/regionspaket.ts)."""
    wo = f'inhalt.region: feiertage[{i}]'
    if not isinstance(f, dict):
        fehler.append(f'{wo}: keine Regel')
        return
    unbekannt = set(f) - {'name', 'datum', 'ostern', 'vorDatum', 'regionen', 'ab', 'bis', 'jahre'}
    if unbekannt:
        fehler.append(f'{wo}: unbekannte Angabe {", ".join(sorted(unbekannt))}')
    name = f.get('name')
    if not isinstance(name, dict) or not isinstance(name.get('de'), str) or not name['de'].strip():
        fehler.append(f'{wo}: name.de fehlt')
    elif any(not isinstance(v, str) or len(v) > 80 for v in name.values()):
        fehler.append(f'{wo}: Namen höchstens 80 Zeichen')
    if sum(k in f for k in ('datum', 'ostern', 'vorDatum')) != 1:
        fehler.append(f'{wo}: genau eine Angabe aus datum, ostern und vorDatum')
    tag = f.get('datum', (f.get('vorDatum') or {}).get('datum') if isinstance(f.get('vorDatum'), dict) else None)
    if tag is not None and (not isinstance(tag, str) or not re.fullmatch(r'(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])', tag) or tag == '02-29'):
        fehler.append(f'{wo}: Tag „{tag}“ ist kein MM-TT')
    if 'ostern' in f and (not isinstance(f['ostern'], int) or not -80 <= f['ostern'] <= 250):
        fehler.append(f'{wo}: ostern von -80 bis 250')
    if isinstance(f.get('vorDatum'), dict) and f['vorDatum'].get('wochentag') not in range(7):
        fehler.append(f'{wo}: vorDatum.wochentag von 0 bis 6')
    for r in f.get('regionen') or []:
        if r not in ids:
            fehler.append(f'{wo}: Region „{r}“ steht nicht unter regionen')
    for k in ('ab', 'bis'):
        if k in f and (not isinstance(f[k], int) or not 1583 <= f[k] <= 9999):
            fehler.append(f'{wo}: {k} von 1583 bis 9999')
    if len(f.get('jahre') or []) > 30:
        fehler.append(f'{wo}: höchstens 30 Jahre')


NOTFALL_ANGABEN = {'typ', 'person', 'felder', 'kontakte', 'ohne', 'nur', 'hinweis', 'beschriftungen'}


def _notfall_hinweis(v, wo: str, fehler: list[str]) -> None:
    if not isinstance(v, str) or not v.strip() or len(v) > 400:
        fehler.append(f'{wo}: hinweis erwartet einen Text mit höchstens 400 Zeichen')
        return
    for link in re.findall(r'\]\(([^)\s]*)\)', v):
        if not re.fullmatch(r'https://\S+', link):
            fehler.append(f'{wo}: Links im Hinweis nur mit https – nicht „{link}“')


def _notfall_angabe(a: dict, wo: str, typen: dict, fehler: list[str]) -> None:
    """Eine Angabe unter inhalt.notfall – wie pruefeNotfall in Ablago (shared/src/notfalluebersicht.ts)."""
    if (fremd := set(a) - NOTFALL_ANGABEN):
        fehler.append(f'{wo}: unbekannte Angabe {", ".join(sorted(fremd))}')
    typ = typen.get(a.get('typ'))
    if typ is None:
        fehler.append(f'{wo}: typ „{a.get("typ")}“ ist kein eigener Mappentyp des Pakets')
        return
    felder = {f.get('key'): f for f in typ.get('felder') or [] if isinstance(f, dict)}
    regeln = {'person': (True, 5, lambda f: f.get('typ') == 'referenz', 'ist kein Verweisfeld'),
              'felder': (True, 12, lambda f: f.get('typ') not in ('passwort', 'tabelle'), 'ist ein Passwort oder eine Tabelle'),
              'kontakte': (False, 5, lambda f: f.get('typ') == 'referenz', 'ist kein Verweisfeld'),
              'ohne': (False, 5, lambda f: True, '')}
    for name, (pflicht, hoechstens, passt, falsch) in regeln.items():
        v = a.get(name)
        if v is None and not pflicht:
            continue
        if not isinstance(v, list) or not v or len(v) > hoechstens or not all(isinstance(x, str) for x in v):
            fehler.append(f'{wo}: {name} erwartet eine Liste mit 1 bis {hoechstens} Feldschlüsseln')
            continue
        for k in v:
            if k not in felder:
                fehler.append(f'{wo}: {name}: Feld „{k}“ gibt es im Mappentyp „{a["typ"]}“ nicht')
            elif not passt(felder[k]):
                fehler.append(f'{wo}: {name}: „{k}“ {falsch}')
    if 'nur' in a:
        n = a['nur']
        f = felder.get(n.get('feld')) if isinstance(n, dict) else None
        if not isinstance(n, dict) or set(n) - {'feld', 'werte'} or not f or f.get('typ') != 'auswahl':
            fehler.append(f'{wo}: nur erwartet feld (ein Auswahlfeld des Mappentyps) und werte')
        elif not isinstance(n.get('werte'), list) or not 1 <= len(n['werte']) <= 20:
            fehler.append(f'{wo}: nur.werte erwartet 1 bis 20 Werte')
        elif (fremd := [w for w in n['werte'] if w not in (f.get('optionen') or [])]):
            fehler.append(f'{wo}: nur.werte: {", ".join(map(str, fremd))} steht nicht unter den Optionen des Felds')
    if 'hinweis' in a:
        _notfall_hinweis(a['hinweis'], wo, fehler)
    b = a.get('beschriftungen', {})
    if not isinstance(b, dict):
        fehler.append(f'{wo}: beschriftungen erwartet je weiterer Sprache nur hinweis')
        return
    for spr, x in b.items():
        if spr == 'de' or not isinstance(x, dict) or set(x) != {'hinweis'}:
            fehler.append(f'{wo}: beschriftungen.{spr}: erwartet nur hinweis (nicht de)')
        else:
            _notfall_hinweis(x['hinweis'], f'{wo} beschriftungen.{spr}', fehler)


def pruefe_notfall(daten, dms_bereich: str, mappentypen: list) -> list[str]:
    """inhalt.notfall (Seite „Im Notfall“ an einer Person, Ablago #2279): je eigenem Mappentyp Personenfelder, gezeigte
    Felder, Kontakte, was nicht mehr gilt, Hinweis – lehnt ab, was Ablago beim Installieren ablehnt."""
    fehler: list[str] = []
    ab = dms_untergrenze(dms_bereich)
    if ab is None or ab < DMS_NOTFALL_AB:
        fehler.append('inhalt.notfall: die Notfall-Übersicht kennt Ablago erst ab 0.355.0 – bitte dms: ">=0.355.0" angeben')
    if not isinstance(daten, list) or not all(isinstance(a, dict) for a in daten):
        return fehler + ['inhalt.notfall: erwartet eine Liste mit einer Angabe je Mappentyp']
    if len(daten) > 10:
        fehler.append('inhalt.notfall: höchstens 10 Angaben')
    typen = {t.get('schluessel'): t for t in mappentypen if isinstance(t, dict)}
    gesehen: set = set()
    for i, a in enumerate(daten[:10]):
        wo = f'inhalt.notfall: [{i}]'
        if a.get('typ') in gesehen:
            fehler.append(f'{wo}: der Mappentyp „{a.get("typ")}“ steht schon weiter oben')
        gesehen.add(a.get('typ'))
        _notfall_angabe(a, wo, typen, fehler)
    return fehler


def _steckbrief_text(s: str) -> str:
    """Für den Vergleich: klein, nur Buchstaben und Ziffern (Ablago shared/src/steckbriefe.ts, woertlich)."""
    return re.sub(r'[\W_]+', ' ', s.lower()).strip()


def _steckbrief_liste(v, wo: str, fehler: list[str]) -> list[str]:
    if not isinstance(v, list) or not 1 <= len(v) <= 30 or not all(isinstance(x, str) and len(x.strip()) >= 3 and len(x) <= 100 for x in v):
        fehler.append(f'{wo}: erwartet eine Liste mit 1 bis 30 Texten von 3 bis 100 Zeichen')
        return []
    worte = [_steckbrief_text(x) for x in v]
    if len(set(worte)) != len(worte) or not all(worte):
        fehler.append(f'{wo}: ein Text steht doppelt (Groß- und Kleinschreibung und Satzzeichen zählen nicht)')
    return v


def _steckbrief_felder(b: dict, felder: dict, wo: str, fehler: list[str]) -> None:
    """werte (feste Werte für Auswahlfelder) und woerter (Wörter vor dem Wert eines Felds)."""
    for name in ('werte', 'woerter'):
        if name not in b:
            continue
        if not isinstance(b[name], dict) or len(b[name]) > 20:
            fehler.append(f'{wo}: {name} erwartet höchstens 20 Angaben je Feld')
            continue
        for k, v in b[name].items():
            f = felder.get(k)
            if name == 'werte' and (not f or f.get('typ') != 'auswahl'):
                fehler.append(f'{wo}: werte: „{k}“ ist kein Auswahlfeld des Mappentyps')
            elif name == 'werte' and v not in (f.get('optionen') or []):
                fehler.append(f'{wo}: werte: „{v}“ steht nicht unter den Optionen von „{k}“')
            elif name == 'woerter' and (not f or f.get('typ') in ('referenz', 'passwort', 'tabelle')):
                fehler.append(f'{wo}: woerter: Feld „{k}“ gibt es nicht, oder es lässt sich nicht aus dem Text lesen')
            elif name == 'woerter':
                _steckbrief_liste(v, f'{wo}: woerter.{k}', fehler)


def _steckbrief_offen(b: dict, felder: dict, wo: str, fehler: list[str]) -> None:
    """offen: Felder, die leer bleiben, weil im Brief mehrere Werte stehen."""
    v = b.get('offen', [])
    if not isinstance(v, list) or len(v) > 20:
        fehler.append(f'{wo}: offen erwartet eine Liste mit höchstens 20 Feldern')
        return
    belegt = {k for n in ('werte', 'woerter') if isinstance(b.get(n), dict) for k in b[n]}
    for k in v:
        if not isinstance(k, str) or k not in felder or k in belegt:
            fehler.append(f'{wo}: offen: „{k}“ ist kein Feld des Mappentyps oder steht schon unter werte oder woerter')


def pruefe_steckbriefe(daten, mappentypen: list, ergaenzt: str | None = None, zusaetze: list | None = None) -> list[str]:
    """inhalt.steckbriefe (Standardbriefe, Ablago #2331) – lehnt ab, was Ablago beim Installieren ablehnt. `ergaenzt`:
    das ergänzte Paket, auch dessen Mappentypen sind erlaubt, als `paket:schluessel` (Ablago #2441)."""
    fehler: list[str] = []
    if not isinstance(daten, list) or not all(isinstance(b, dict) for b in daten):
        return ['inhalt.steckbriefe: erwartet eine Liste mit einer Angabe je Standardbrief']
    if len(daten) > 60:
        fehler.append('inhalt.steckbriefe: höchstens 60 Steckbriefe')
    typen = {t.get('schluessel'): t for t in mappentypen if isinstance(t, dict)}
    if ergaenzt:
        typen |= {f'{ergaenzt}:{k}': t for k, t in typen_mit_zusaetzen(ergaenzt, zusaetze or []).items()}
    gesehen: set = set()
    for i, b in enumerate(daten[:60], 1):
        wo = f'inhalt.steckbriefe: [{i}]'
        if (fremd := set(b) - STECKBRIEF_ANGABEN):
            fehler.append(f'{wo}: unbekannte Angabe {", ".join(sorted(map(str, fremd)))}')
        s = b.get('schluessel')
        if not isinstance(s, str) or not re.fullmatch(r'[a-z][a-z0-9_]{0,59}', s):
            fehler.append(f'{wo}: schluessel aus Kleinbuchstaben, Ziffern und _, höchstens 60 Zeichen')
        elif s in gesehen:
            fehler.append(f'{wo}: schluessel „{s}“ steht doppelt')
        else:
            gesehen.add(s)
        if not isinstance(b.get('name'), str) or not 1 <= len(b['name'].strip()) <= 80:
            fehler.append(f'{wo}: name mit höchstens 80 Zeichen')
        typ = typen.get(b.get('typ'))
        if typ is None:
            fehler.append(f'{wo}: typ „{b.get("typ")}“ ist kein Mappentyp dieses oder des ergänzten Pakets')
        for k in ('titel', 'merkmale', 'aussteller', 'ohne'):
            if k in b or k in ('titel', 'merkmale'):
                _steckbrief_liste(b.get(k), f'{wo}: {k}', fehler)
        unten = 2 if 'aussteller' in b else 3
        n, oben = b.get('mindestens', unten), len(b['merkmale']) if isinstance(b.get('merkmale'), list) else 0
        if not isinstance(n, int) or isinstance(n, bool) or not unten <= n <= oben:
            fehler.append(f'{wo}: mindestens als Zahl von {unten} bis {oben} (Zahl der Merkmale)')
        felder = {f.get('key'): f for f in (typ or {}).get('felder') or [] if isinstance(f, dict)}
        _steckbrief_felder(b, felder, wo, fehler)
        _steckbrief_offen(b, felder, wo, fehler)
    return fehler


def mappentypen_von(paket: str) -> dict[str, dict]:
    """Mappentypen eines Pakets dieser Registry, nach Schlüssel; leer, wenn es das Paket oder die Datei nicht gibt."""
    pfad = WURZEL / 'pakete' / paket / 'inhalt' / 'mappentypen.yaml'
    daten = lies_yaml(pfad, []) if pfad.exists() else None
    return {t['schluessel']: t for t in daten or [] if isinstance(t, dict) and 'schluessel' in t}


def typen_mit_zusaetzen(paket: str, zusaetze: list) -> dict[str, dict]:
    """Mappentypen des ergänzten Pakets samt den Auswahlwerten aus den Zusätzen."""
    typen = copy.deepcopy(mappentypen_von(paket))
    for z in zusaetze:
        typ = typen.get(str(z.get('typ')).split(':', 1)[-1]) if isinstance(z, dict) else None
        felder = {f.get('key'): f for f in (typ or {}).get('felder') or []}
        for x in (z.get('felder') if isinstance(z, dict) else None) or []:
            if isinstance(x, dict) and x.get('key') in felder and isinstance(x.get('optionen'), list):
                f = felder[x['key']]
                f['optionen'] = [*(f.get('optionen') or []), *x['optionen']]
    return typen


FRIST_IM_TEXT = re.compile(r'§|\b(\d+|zwei|drei|vier|sechs|acht|zwölf|einen?|one|two|three|four|six) (Werktage?n?|Tage?n?|Wochen?|Monate?n?|'
                           r'(working )?days?|weeks?|months?)\b', re.I)


def _zusatz_liste(v, wo: str, fehler: list[str]) -> list[str]:
    if not isinstance(v, list) or not 1 <= len(v) <= 40 or not all(isinstance(x, str) and x.strip() and len(x) <= 100 for x in v):
        fehler.append(f'{wo}: erwartet eine Liste mit 1 bis 40 Texten bis 100 Zeichen')
        return []
    if len(set(v)) != len(v):
        fehler.append(f'{wo}: ein Text steht doppelt')
    return v


def _zusatz_beschriftungen(z: dict, neu: list[str], wo: str, fehler: list[str]) -> None:
    """hilfe und Auswahlwerte je Sprache; jeder neue Auswahlwert braucht einen englischen Namen."""
    b = z.get('beschriftungen', {})
    if not isinstance(b, dict) or not all(isinstance(x, dict) and set(x) <= {'hilfe', 'optionen'} for x in b.values()):
        fehler.append(f'{wo}: beschriftungen je Sprache nur mit hilfe und optionen')
        return
    for sprache, x in b.items():
        o = x.get('optionen', {})
        if not isinstance(o, dict) or (fremd := set(o) - set(neu)):
            fehler.append(f'{wo}: beschriftungen.{sprache}.optionen nennt Werte, die der Zusatz nicht bringt: {", ".join(sorted(map(str, fremd)))}'
                          if isinstance(o, dict) else f'{wo}: beschriftungen.{sprache}.optionen als Angaben je Wert')
    en = b.get('en', {})
    if ohne := [o for o in neu if o not in (en.get('optionen') or {})]:
        fehler.append(f'{wo}: ohne englischen Namen: {", ".join(ohne)} (beschriftungen.en.optionen)')
    if 'hilfe' in z and 'hilfe' not in en:
        fehler.append(f'{wo}: hilfe ohne englische Fassung (beschriftungen.en.hilfe)')


def _zusatz_feld(z, felder: dict, wo: str, fehler: list[str]) -> None:
    if not isinstance(z, dict) or z.get('key') not in felder:
        fehler.append(f'{wo}: Feld „{z.get("key") if isinstance(z, dict) else z}“ gibt es im ergänzten Mappentyp nicht')
        return
    f = felder[z['key']]
    wo = f'{wo}.{z["key"]}'
    if (fremd := set(z) - {'key', 'optionen', 'vor', 'woerter', 'hilfe', 'beschriftungen'}):
        fehler.append(f'{wo}: unbekannte Angabe {", ".join(sorted(map(str, fremd)))} – ein Zusatz kann nur etwas dazugeben')
    neu = _zusatz_liste(z['optionen'], f'{wo}: optionen', fehler) if 'optionen' in z else []
    da = f.get('optionen') or []
    if neu and f.get('typ') != 'auswahl':
        fehler.append(f'{wo}: optionen nur an einem Auswahlfeld')
    if doppelt := set(neu) & set(da):
        fehler.append(f'{wo}: optionen: {", ".join(sorted(doppelt))} gibt es dort schon')
    if 'vor' in z and z['vor'] not in da:
        fehler.append(f'{wo}: vor: „{z["vor"]}“ ist kein Auswahlwert des ergänzten Pakets')
    w = z.get('woerter', {})
    if not isinstance(w, dict) or set(w) - {'vor', 'jeOption'} or not isinstance(w.get('jeOption', {}), dict):
        fehler.append(f'{wo}: woerter nur mit vor und jeOption')
    else:
        if 'vor' in w:
            _zusatz_liste(w['vor'], f'{wo}: woerter.vor', fehler)
        for o, liste in w.get('jeOption', {}).items():
            _zusatz_liste(liste, f'{wo}: woerter.jeOption.{o}', fehler)
            if o not in da and o not in neu:
                fehler.append(f'{wo}: woerter.jeOption: „{o}“ ist kein Auswahlwert')
    texte = [z.get('hilfe', ''), *(x.get('hilfe', '') for x in (z.get('beschriftungen') or {}).values() if isinstance(x, dict))]
    if not all(isinstance(x, str) and len(x) <= 500 for x in texte):
        fehler.append(f'{wo}: hilfe als Text bis 500 Zeichen')
    _zusatz_beschriftungen(z, neu, wo, fehler)


def _erkennbar_laenge(text: str, dazu: list[str]) -> int:
    """Länge von „Woran man ihn erkennt“ mit den Wörtern des Zusatzes; über 300 Zeichen lässt Ablago hinten welche weg."""
    return len(text) + sum(len(x) + 2 for x in dazu)


def pruefe_typzusaetze(daten, haupt: str | None, dms_bereich: str) -> list[str]:
    """inhalt.typzusaetze (Ablago #2441): Mappentyp, Feld und Auswahlwert müssen im ergänzten Paket dieser Registry stehen."""
    wo = 'inhalt.typzusaetze'
    if not haupt:
        return [f'{wo}: nur in einem Paket, das ein anderes ergänzt (ergaenzt im Manifest)']
    fehler: list[str] = []
    ab = dms_untergrenze(dms_bereich)
    if ab is None or ab < DMS_TYPZUSAETZE_AB:
        fehler.append(f'{wo}: kennt Ablago erst ab 0.357.0 – bitte dms: ">=0.357.0" angeben')
    if not isinstance(daten, list) or not 1 <= len(daten) <= 30 or not all(isinstance(z, dict) for z in daten):
        return [*fehler, f'{wo}: erwartet eine Liste mit 1 bis 30 Mappentypen']
    typen = mappentypen_von(haupt)
    namen = [z.get('typ') for z in daten]
    for x in sorted({str(n) for n in namen if namen.count(n) > 1}):
        fehler.append(f'{wo}: „{x}“ steht doppelt')
    for z in daten:
        typ = str(z.get('typ'))
        if (fremd := set(z) - {'typ', 'erkennbarAn', 'felder'}):
            fehler.append(f'{wo}: {typ}: unbekannte Angabe {", ".join(sorted(map(str, fremd)))}')
        paket, _, schluessel = typ.partition(':')
        if paket != haupt or schluessel not in typen:
            fehler.append(f'{wo}: „{typ}“ ist kein Mappentyp des ergänzten Pakets ({haupt}:…)')
            continue
        t = typen[schluessel]
        if 'erkennbarAn' in z:
            dazu = _zusatz_liste(z['erkennbarAn'], f'{wo}: {typ}: erkennbarAn', fehler)
            if _erkennbar_laenge(str(t.get('erkennbarAn', '')), dazu) > 300:
                fehler.append(f'{wo}: {typ}: erkennbarAn passt mit dem Text des Pakets nicht in 300 Zeichen')
        felder = z.get('felder', [])
        keys = [f.get('key') for f in felder if isinstance(f, dict)] if isinstance(felder, list) else None
        if keys is None or len(set(keys)) != len(keys):
            fehler.append(f'{wo}: {typ}: felder als Liste, jedes Feld einmal')
            continue
        eigene = {f.get('key'): f for f in t.get('felder') or []}
        for f in felder:
            _zusatz_feld(f, eigene, f'{wo}: {typ}', fehler)
    return fehler


def ohne_rechtsquelle(zusaetze, ordner: Path) -> list[str]:
    """Nennt ein Hilfetext eine Vorschrift oder Frist, steht deren Quelle samt Tag der Prüfung in quellen.yaml (#426)."""
    texte = [str(f.get('hilfe', '')) for z in zusaetze if isinstance(z, dict) for f in z.get('felder') or [] if isinstance(f, dict)]
    if not any(FRIST_IM_TEXT.search(x) for x in texte):
        return []
    pfad = ordner / 'quellen.yaml'
    quellen = (lies_yaml(pfad, []) if pfad.exists() else None) or []
    if any(isinstance(q, dict) and q.get('art') == 'recht' for q in quellen):
        return []
    return ['inhalt.typzusaetze: ein Hilfetext nennt eine Vorschrift oder Frist – bitte die amtliche Quelle mit Tag der Prüfung '
            'in quellen.yaml nennen (art: recht, REGELN.md „Amtliche Quellen“)']


def steckbriefe_im_text(text: str, steckbriefe: list) -> list[str]:
    """Schlüssel der Steckbriefe, die zu einem Brief passen – wie Ablago (shared/src/steckbriefe.ts), die Überschrift
    vereinfacht: ein Titel steht am Anfang einer Zeile, die nicht mitten im Satz beginnt."""
    t = f' {_steckbrief_text(text)} '
    zeilen = [_steckbrief_text(z) for z in text.splitlines() if not re.search(r'[.,;!?]\s*$', z)]

    def hat(w: str) -> bool:
        return f' {_steckbrief_text(w)} ' in t

    def passt(b: dict) -> bool:
        return ((not b.get('aussteller') or any(map(hat, b['aussteller']))) and not any(map(hat, b.get('ohne', [])))
                and sum(map(hat, b['merkmale'])) >= b.get('mindestens', 2 if 'aussteller' in b else 3)
                and any(f'{z} '.startswith(f'{_steckbrief_text(x)} ') for z in zeilen for x in b['titel']))
    return [b['schluessel'] for b in steckbriefe if passt(b)]


def pruefe_briefe(ordner: Path, steckbriefe) -> list[str]:
    """tests/briefe.yaml (#426): erfundene Briefe, die zu genau einem Steckbrief passen müssen – oder zu keinem."""
    pfad = ordner / 'tests' / 'briefe.yaml'
    if not pfad.exists():
        return []
    fehler: list[str] = []
    briefe = lies_yaml(pfad, fehler)
    if fehler:
        return fehler
    if not isinstance(briefe, list) or not all(isinstance(b, dict) and {'name', 'text'} <= set(b) <= {'name', 'text', 'steckbrief'} for b in briefe):
        return ['tests/briefe.yaml: erwartet eine Liste mit name, text und optional steckbrief']
    for b in briefe:
        soll = [b['steckbrief']] if 'steckbrief' in b else []
        if (ist := steckbriefe_im_text(str(b['text']), steckbriefe)) != soll:
            fehler.append(f'tests/briefe.yaml: „{b["name"]}“ passt zu {", ".join(ist) or "keinem Steckbrief"}, erwartet: {soll[0] if soll else "keiner"}')
    return fehler


def _region_werbung(liste, fehler: list[str]) -> None:
    """Hinweise auf Werbung (Ablago #1694): höchstens 200 Texte von 3 bis 60 Zeichen, keiner doppelt."""
    if not isinstance(liste, list) or len(liste) > 200:
        fehler.append('inhalt.region: werbung als Liste mit höchstens 200 Hinweisen')
        return
    gesehen: set[str] = set()
    for i, h in enumerate(liste, 1):
        text = h.strip() if isinstance(h, str) else ''
        if not 3 <= len(text) <= 60:
            fehler.append(f'inhalt.region: werbung[{i}]: Text mit 3 bis 60 Zeichen, z. B. „Newsletter abbestellen“')
        elif text.lower() in gesehen:
            fehler.append(f'inhalt.region: werbung[{i}]: „{text}“ steht doppelt')
        gesehen.add(text.lower())


def pruefe_region(daten, dms_bereich: str, groesse: int) -> list[str]:
    """inhalt.region (Regionspaket, Ablago #1696): Land, Regionen, Feiertage – lehnt ab, was Ablago beim Installieren
    ablehnt; die echte Prüfung macht die Installer-Prüfung in der CI."""
    fehler: list[str] = []
    ab = dms_untergrenze(dms_bereich)
    if ab is None or ab < DMS_REGION_AB:
        fehler.append('inhalt.region: Regionspakete kennt Ablago erst ab 0.333.0 – bitte dms: ">=0.333.0" angeben')
    if groesse > REGION_DATEI_MAX:
        fehler.append('inhalt.region: höchstens 64 KB')
    if not isinstance(daten, dict):
        return fehler + ['inhalt.region: erwartet land, regionen und feiertage']
    unbekannt = set(daten) - {'land', 'regionen', 'feiertage', 'werbung'}
    if unbekannt:
        fehler.append(f'inhalt.region: unbekannte Angabe {", ".join(sorted(unbekannt))}')
    if not isinstance(daten.get('land'), str) or not re.fullmatch(r'[A-Z]{2}', daten['land']):
        fehler.append('inhalt.region: land als zwei Großbuchstaben (ISO 3166-1), z. B. DE')
    regionen = daten.get('regionen') or []
    ids = [r.get('id') for r in regionen if isinstance(r, dict)]
    if len(regionen) > 60:
        fehler.append('inhalt.region: höchstens 60 Regionen')
    for i, r in enumerate(regionen):
        if not isinstance(r, dict) or not re.fullmatch(r'[A-Z0-9]{1,3}', str(r.get('id', ''))):
            fehler.append(f'inhalt.region: regionen[{i}]: id aus 1–3 Großbuchstaben oder Ziffern')
        elif not isinstance(r.get('name'), dict) or not r['name'].get('de'):
            fehler.append(f'inhalt.region: regionen[{i}]: name.de fehlt')
    if len(set(ids)) != len(ids):
        fehler.append('inhalt.region: regionen: id doppelt')
    feiertage = daten.get('feiertage') or []
    if len(feiertage) > 80:
        fehler.append('inhalt.region: höchstens 80 Feiertage')
    for i, f in enumerate(feiertage):
        _region_feiertag(i, f, set(ids), fehler)
    if 'werbung' in daten:
        if ab is None or ab < DMS_REGION_WERBUNG_AB:
            fehler.append('inhalt.region: werbung kennt Ablago erst ab 0.355.0 – bitte dms: ">=0.355.0" angeben')
        _region_werbung(daten['werbung'], fehler)
    return fehler


def _vorlage_fragen(v: dict, wo: str) -> list[str]:
    """Fragen passen zu Wann und Karten (wie vorlagenProbleme in Ablago)."""
    fehler: list[str] = []
    wann = (v.get('wann') or {}).get('art', 'sofort')
    fragen = set(v.get('fragen') or [])
    karten = [k for k in v.get('karten') or [] if isinstance(k, dict)]
    if (wann == 'datum') != ('datum' in fragen):
        fehler.append(f'{wo}: „datum“ fragen genau dann, wenn wann.art datum ist')
    fragt_empfaenger = any(isinstance(e, dict) and e.get('art') == 'frage' for k in karten for e in k.get('empfaenger') or [])
    if fragt_empfaenger != ('empfaenger' in fragen):
        fehler.append(f'{wo}: Empfänger „frage“ braucht fragen: [empfaenger] – und umgekehrt')
    if 'text' in fragen and not any('{eingabe}' in str(k.get('text', '')) for k in karten):
        fehler.append(f'{wo}: fragen: [text] braucht {{eingabe}} in einem Kartentext')
    if wann == 'in' and not isinstance((v.get('wann') or {}).get('anzahl'), int):
        fehler.append(f'{wo}: wann.art in braucht anzahl (und einheit)')
    return fehler


def pruefe_ablaufvorlagen(liste: list, typen: dict, paket_id: str, abh: set, dms_bereich: str) -> list[str]:
    """inhalt.ablaufvorlagen (DMS #1044): nur erlaubte Karten und Empfänger, Fragen passend zum Wann, Empfänger-Felder
    verweisen auf Benutzer (nur mit typen), ersetzt nur Vorlagen von Ablago (je höchstens einmal), passende DMS-Version.
    typen: Schlüssel → Liste der Felder."""
    fehler: list[str] = []
    gesehen: set[str] = set()
    ersetzt: set[str] = set()
    for i, v in enumerate(liste, 1):
        if not isinstance(v, dict):
            continue
        wo = f'ablaufvorlagen/{v.get("schluessel") or i}'
        if v.get('schluessel') in gesehen:
            fehler.append(f'ablaufvorlagen: Schlüssel „{v.get("schluessel")}“ doppelt')
        gesehen.add(v.get('schluessel'))
        if v.get('ersetzt') is not None:
            if v['ersetzt'] not in KERN_VORLAGEN:
                fehler.append(f'{wo}: ersetzt „{v["ersetzt"]}“ – ersetzen lassen sich nur {", ".join(sorted(KERN_VORLAGEN))}')
            elif v['ersetzt'] in ersetzt:
                fehler.append(f'{wo}: „{v["ersetzt"]}“ wird mehrmals ersetzt')
            ersetzt.add(v['ersetzt'])
        felder: dict = {}
        typen_v = [str(t) for t in v.get('typen') or []]
        for t in typen_v:
            pk, sl = t.split(':', 1) if ':' in t else (paket_id, t)
            if pk == 'dms' or (pk != paket_id and pk not in abh):
                fehler.append(f'{wo}: typen „{t}“ – nur Mappentypen des Pakets oder seiner Abhängigkeiten')
            elif pk == paket_id:
                if sl not in typen:
                    fehler.append(f'{wo}: Mappentyp „{t}“ gibt es in diesem Paket nicht')
                else:
                    felder[sl] = {f.get('key'): f for f in typen[sl] or [] if isinstance(f, dict)}
        fehler += _vorlage_fragen(v, wo)
        for j, k in enumerate(v.get('karten') or [], 1):
            if not isinstance(k, dict):
                continue
            kw = f'{wo}/karten[{j}]'
            if k.get('art') not in VORLAGEN_KARTEN:
                fehler.append(f'{kw}: „{k.get("art")}“ gibt es in Automatisierungsvorlagen nicht – nur „aufgabe“ (Aufgabe oder Benachrichtigung)')
            for e in k.get('empfaenger') or []:
                ea = e.get('art') if isinstance(e, dict) else None
                if ea not in VORLAGEN_EMPFAENGER:
                    fehler.append(f'{kw}: Empfänger „{ea}“ – möglich: {", ".join(sorted(VORLAGEN_EMPFAENGER))}; feste Personen oder Rollen gibt es nicht')
                elif ea == 'feld':
                    if not typen_v:
                        fehler.append(f'{kw}: ein Feld als Empfänger braucht typen')
                    for t, fs in felder.items():
                        fe = fs.get(e.get('feld'))
                        if not fe or fe.get('typ') != 'referenz' or fe.get('ziel') != 'dms:benutzer':
                            fehler.append(f'{kw}: Empfänger-Feld „{e.get("feld")}“ in „{t}“ muss ein Verweis auf Benutzer sein (ziel: dms:benutzer)')
    if liste:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_ABLAUFVORLAGEN_AB:
            fehler.append('inhalt.ablaufvorlagen: Automatisierungsvorlagen kennt Ablago erst ab 0.256.0 – bitte dms: ">=0.256.0" angeben')
    return fehler


def pruefe_automatisierungen(liste: list, typen: dict, paket_id: str, abh: set, dms_bereich: str, paket_ereignisse: tuple = ()) -> list[str]:
    """inhalt.automatisierungen (DMS #712, Registry #108): bekannte Karten, vorhandene Felder, keine festen Personen
    oder Rollen, Empfänger-Felder verweisen auf Benutzer; passende DMS-Version. typen: Schlüssel → Liste der Felder."""
    fehler: list[str] = []
    gesehen: set[str] = set()
    neu = False  # Karten aus DMS #678 (Zeitplan, Favorit geändert, Benachrichtigungen)
    post = False  # dms:post und wenn.angelegt (DMS #1001)
    _ab = dms_untergrenze(dms_bereich)
    ab_zeitplan_paket_fehlt = _ab is None or _ab < DMS_ZEITPLAN_PAKET_AB
    for i, a in enumerate(liste, 1):
        if not isinstance(a, dict):
            continue
        wo = f'automatisierungen/{a.get("schluessel") or i}'
        if a.get('schluessel') in gesehen:
            fehler.append(f'automatisierungen: Schlüssel „{a.get("schluessel")}“ doppelt')
        gesehen.add(a.get('schluessel'))
        w = a.get('wenn') or {}
        art = w.get('art')
        typ = w.get('typ')
        felder: list | None = None
        if typ is not None:
            t = str(typ)
            if t == DMS_POST:
                post = True
                felder = POST_FELDER
            elif ':' in t:
                pk = t.split(':', 1)[0]
                if pk == 'dms' or (pk != paket_id and pk not in abh):
                    fehler.append(f'{wo}: wenn.typ „{t}“ – nur Mappentypen des Pakets oder seiner Abhängigkeiten')
                elif pk == paket_id:
                    felder = typen.get(t.split(':', 1)[1])
            else:
                felder = typen.get(t)
                if felder is None:
                    fehler.append(f'{wo}: Mappentyp „{t}“ gibt es in diesem Paket nicht')
        feldnamen = {f.get('key'): f for f in (felder or []) if isinstance(f, dict)}
        pruefbar = felder is not None
        if art == 'datum':
            if not typ:
                fehler.append(f'{wo}: „Datum erreicht“ braucht wenn.typ')
            fe = feldnamen.get(w.get('feld'))
            if pruefbar and (not fe or fe.get('typ') != 'datum'):
                fehler.append(f'{wo}: wenn.feld „{w.get("feld")}“ ist kein Datumsfeld von „{typ}“')
            if not isinstance(w.get('vorlauf'), int) or not -3650 <= w['vorlauf'] <= 3650:
                fehler.append(f'{wo}: wenn.vorlauf muss eine ganze Zahl sein (Tage, Wochen oder Monate vorher)')
            if w.get('einheit', 'tage') not in VORLAUF_EINHEITEN:
                fehler.append(f'{wo}: wenn.einheit muss tage, wochen oder monate sein')
        elif art == 'zeitplan':
            neu = True
            if typ:
                fehler.append(f'{wo}: „Zeitplan“ hat keinen Mappentyp – wenn.typ weglassen')
            if w.get('rolle'):
                fehler.append(f'{wo}: wenn.rolle – feste Rollen gibt es in Paketen nicht; „für jeden Benutzer“ gilt für alle aktiven Benutzer')
            if not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', str(w.get('uhrzeit', '07:00'))):
                fehler.append(f'{wo}: wenn.uhrzeit als HH:MM, z. B. 07:00')
            tage = w.get('tage', [1, 2, 3, 4, 5, 6, 7])
            if not isinstance(tage, list) or not tage or any(not isinstance(t, int) or not 1 <= t <= 7 for t in tage):
                fehler.append(f'{wo}: wenn.tage als Liste der Wochentage 1 (Montag) bis 7 (Sonntag)')
        elif art in WENN_MAPPE:
            if art == 'favorit.geaendert':
                neu = True
            if art == 'auskunft.zustand':
                ab = dms_untergrenze(str(dms_bereich or ''))
                if ab is None or ab < DMS_AUSKUNFT_AB:
                    fehler.append(f'{wo}: „Zustand einer Auskunft geändert“ kennt Ablago erst ab 0.350.0 – bitte dms: ">=0.350.0"')
        elif art in WENN_OHNE_TYP:
            if typ:
                fehler.append(f'{wo}: „{art}“ hat keinen Mappentyp – wenn.typ weglassen')
        else:
            fehler.append(f'{wo}: unbekannte Wenn-Karte „{art}“')
        if art in WENN_MAPPE and art != 'mappe.geaendert' and (w.get('felder') is not None or w.get('angelegt') is not None):
            fehler.append(f'{wo}: wenn.felder und wenn.angelegt gibt es nur bei „mappe.geaendert“')
        if art == 'mappe.geaendert':
            if w.get('angelegt') is not None:
                post = True
                if not isinstance(w.get('angelegt'), bool):
                    fehler.append(f'{wo}: wenn.angelegt ist true oder false')
            fl = w.get('felder')
            if fl is not None and (not isinstance(fl, list) or any(not isinstance(x, str) for x in fl)):
                fehler.append(f'{wo}: wenn.felder als Liste von Feldschlüsseln')
            elif fl and pruefbar:
                for x in fl:
                    if x not in feldnamen:
                        fehler.append(f'{wo}: wenn.felder – Feld „{x}“ gibt es an „{typ}“ nicht')
        for j, k in enumerate(a.get('dann') or [], 1):
            if not isinstance(k, dict):
                continue
            kw = f'{wo}/dann[{j}]'
            if k.get('art') not in DANN_KARTEN:
                fehler.append(f'{kw}: unbekannte Dann-Karte „{k.get("art")}“ (erlaubt: {", ".join(sorted(DANN_KARTEN))})')
                continue
            if k['art'] == 'paket':
                # „Paket nach Zeitplan ausführen“ (DMS #1082): nur nach Zeitplan, nur das eigene Paket, das das Ereignis abonniert.
                if art != 'zeitplan' or w.get('jeBenutzer'):
                    fehler.append(f'{kw}: „Paket nach Zeitplan ausführen“ nur mit wenn: zeitplan (nicht je Benutzer)')
                if 'zeitplan.ausgefuehrt' not in paket_ereignisse:
                    fehler.append(f'{kw}: „Paket nach Zeitplan ausführen“ braucht das Ereignis zeitplan.ausgefuehrt in code.ereignisse')
                if ab_zeitplan_paket_fehlt:
                    fehler.append(f'{kw}: „Paket nach Zeitplan ausführen“ kennt Ablago erst ab 0.233.0 – bitte dms: ">=0.233.0"')
                continue
            if k['art'] in DANN_BENACHRICHTIGUNGEN:
                neu = True
                je = art == 'zeitplan' and w.get('jeBenutzer') is True
                if k['art'] == 'zusammenfassung' and not je:
                    fehler.append(f'{kw}: „Tägliche Zusammenfassung senden“ braucht wenn: zeitplan mit jeBenutzer: true')
                if k['art'] == 'favoriten' and art != 'favorit.geaendert':
                    fehler.append(f'{kw}: „Favoriten-Änderungen melden“ braucht wenn: favorit.geaendert')
                if k['art'] == 'favoriten' and k.get('rollen'):
                    fehler.append(f'{kw}: rollen – feste Rollen gibt es in Paketen nicht; der Admin wählt sie in der Automatisierung (DMS #1001)')
                if k['art'] == 'anmeldeschutz':
                    was = k.get('was', 'sammel')
                    if was not in ('sammel', 'konto'):
                        fehler.append(f'{kw}: was muss sammel oder konto sein')
                    elif was == 'sammel' and not (art == 'zeitplan' and not w.get('jeBenutzer')):
                        fehler.append(f'{kw}: Sammelmeldung braucht wenn: zeitplan (nicht je Benutzer)')
                    elif was == 'konto' and art != 'benutzer.gesperrt':
                        fehler.append(f'{kw}: Kontosperre melden braucht wenn: benutzer.gesperrt')
            if k['art'] == 'feld':
                if not typ:
                    fehler.append(f'{kw}: „Feld ändern“ braucht eine Wenn-Karte mit Mappentyp')
                for key in (k.get('werte') or {}):
                    if pruefbar and key not in feldnamen:
                        fehler.append(f'{kw}: Feld „{key}“ gibt es an „{typ}“ nicht')
            if k['art'] == 'feld_verknuepft':
                # „Feld in verknüpfter Mappe setzen“ (DMS #1557): ueber ist ein Verweisfeld des auslösenden Typs; die
                # Zielfelder prüft pakete-pruefen (auch Feldart), hier nur das Grobe.
                ab = dms_untergrenze(str(dms_bereich or ''))
                if ab is None or ab < DMS_FELD_VERKNUEPFT_AB:
                    fehler.append(f'{kw}: „Feld in verknüpfter Mappe setzen“ kennt Ablago erst ab 0.323.0 – bitte dms: ">=0.323.0"')
                if not typ:
                    fehler.append(f'{kw}: „Feld in verknüpfter Mappe setzen“ braucht eine Wenn-Karte mit Mappentyp')
                elif pruefbar and k.get('ueber') not in feldnamen:
                    fehler.append(f'{kw}: ueber – Feld „{k.get("ueber")}“ gibt es an „{typ}“ nicht')
                if not k.get('werte'):
                    fehler.append(f'{kw}: werte fehlen')
                if k.get('nur_wenn', 'immer') not in ('immer', 'leer', 'spaeter', 'frueher'):
                    fehler.append(f'{kw}: nur_wenn muss immer, leer, spaeter oder frueher sein')
            if k['art'] == 'auskunft':
                # „Auskunftsanfrage melden“ (DMS #669): person ist ein Verweisfeld, eingang ein Datumsfeld des auslösenden Typs.
                ab = dms_untergrenze(str(dms_bereich or ''))
                if ab is None or ab < DMS_AUSKUNFT_AB:
                    fehler.append(f'{kw}: „Auskunftsanfrage melden“ kennt Ablago erst ab 0.350.0 – bitte dms: ">=0.350.0"')
                if k.get('was', 'melden') not in ('melden', 'zurueckziehen'):
                    fehler.append(f'{kw}: was muss melden oder zurueckziehen sein')
                if not typ:
                    fehler.append(f'{kw}: „Auskunftsanfrage melden“ braucht eine Wenn-Karte mit Mappentyp')
                elif pruefbar:
                    fp = feldnamen.get(k.get('person'))
                    if not fp or fp.get('typ') != 'referenz':
                        fehler.append(f'{kw}: person – „{k.get("person")}“ ist kein Verweisfeld an „{typ}“')
                    if k.get('eingang') and (feldnamen.get(k['eingang']) or {}).get('typ') != 'datum':
                        fehler.append(f'{kw}: eingang – „{k["eingang"]}“ ist kein Datumsfeld an „{typ}“')
                    if k.get('kanal') and k['kanal'] not in feldnamen:
                        fehler.append(f'{kw}: kanal – Feld „{k["kanal"]}“ gibt es an „{typ}“ nicht')
            if k['art'] == 'aufgabe':
                if not str(k.get('text') or '').strip():
                    fehler.append(f'{kw}: Text fehlt')
                if k.get('als', 'aufgabe') not in ('aufgabe', 'benachrichtigung'):
                    fehler.append(f'{kw}: als muss aufgabe oder benachrichtigung sein')
                empf = k.get('empfaenger') or []
                if not empf:
                    fehler.append(f'{kw}: Empfänger fehlt')
                for e in empf:
                    ea = e.get('art') if isinstance(e, dict) else None
                    if ea in ('person', 'rolle'):
                        fehler.append(f'{kw}: feste Personen und Rollen gibt es in Paketen nicht – Empfänger aus einem Feld, aus dem Ereignis oder der Ersteller')
                    elif ea == 'feld':
                        fe = feldnamen.get(e.get('feld'))
                        if pruefbar and (not fe or fe.get('typ') != 'referenz' or fe.get('ziel') != 'dms:benutzer'):
                            fehler.append(f'{kw}: Empfänger-Feld „{e.get("feld")}“ muss ein Verweis auf Benutzer sein (ziel: dms:benutzer)')
                        if e.get('sonst') not in (None, 'ersteller'):
                            fehler.append(f'{kw}: sonst darf nur ersteller sein')
                    elif ea == 'ereignis':
                        if e.get('feld') not in PERSONEN_IM_EREIGNIS.get(str(art), set()):
                            fehler.append(f'{kw}: „{art}“ bringt keine Person „{e.get("feld")}“ mit')
                    elif ea == 'ersteller':
                        if not typ:
                            fehler.append(f'{kw}: „wer die Mappe angelegt hat“ braucht eine Wenn-Karte mit Mappentyp')
                    else:
                        fehler.append(f'{kw}: unbekannter Empfänger „{ea}“')
    if liste:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_AUTOMATISIERUNGEN_AB:
            fehler.append('inhalt.automatisierungen: Automatisierungen in Paketen kennt Ablago erst ab 0.177.0 – bitte dms: ">=0.177.0" angeben')
        elif neu and ab < DMS_BENACHRICHTIGUNGEN_AB:
            fehler.append('inhalt.automatisierungen: „Zeitplan“, „Favorit geändert“ und die Karten der Benachrichtigungen kennt Ablago erst ab 0.181.0 – bitte dms: ">=0.181.0" angeben')
        elif post and ab < DMS_POST_AUTOMATISIERUNG_AB:
            fehler.append('inhalt.automatisierungen: wenn.typ dms:post und wenn.angelegt kennt Ablago erst ab 0.257.0 – bitte dms: ">=0.257.0" angeben')
    # Ab 0.177.0 erinnert ein Datumsfeld mit frist nicht mehr selbst: Jede Frist braucht eine mitgelieferte Automatisierung.
    ab = dms_untergrenze(dms_bereich)
    if ab is not None and ab >= DMS_AUTOMATISIERUNGEN_AB:
        erinnert = {(str((a.get('wenn') or {}).get('typ')), (a.get('wenn') or {}).get('feld')) for a in liste if isinstance(a, dict) and (a.get('wenn') or {}).get('art') == 'datum'}
        for t, fs in typen.items():
            for f in fs or []:
                if isinstance(f, dict) and f.get('frist') and (t, f.get('key')) not in erinnert and (f'{paket_id}:{t}', f.get('key')) not in erinnert:
                    fehler.append(f'mappentypen/{t}/{f.get("key")}: Frist ohne mitgelieferte Automatisierung „Datum erreicht“ – ab Ablago 0.177.0 erinnert das Feld nicht mehr selbst')
    return fehler


def beispiel_verweise(werte: dict) -> list[str]:
    """Verweise auf andere Beispiele in den Werten (#347 im DMS): { beispiel: x } oder Listen davon."""
    erg = []
    for w in (werte or {}).values():
        for x in (w if isinstance(w, list) else [w]):
            if isinstance(x, dict) and set(x) == {'beispiel'} and isinstance(x['beispiel'], str):
                erg.append(x['beispiel'])
    return erg


def pruefe_beispiel_verweise(beispiele: list, paket_id: str, abh: set) -> list[str]:
    """Schlüssel eindeutig, Ziele vorhanden bzw. aus einer Abhängigkeit, keine Kreise (braucht DMS ab 0.79.0)."""
    fehler: list[str] = []
    bsp = [b for b in beispiele if isinstance(b, dict)]
    schl = [b['schluessel'] for b in bsp if b.get('schluessel')]
    for s in sorted({s for s in schl if schl.count(s) > 1}):
        fehler.append(f'beispiele: Schlüssel „{s}“ doppelt')
    eigene = set(schl)
    kanten: dict[str, list[str]] = {}
    for i, b in enumerate(bsp, 1):
        for z in beispiel_verweise(b.get('werte')):
            paket, s = (z.split(':', 1) if ':' in z else (paket_id, z))
            if paket == paket_id:
                if s not in eigene:
                    fehler.append(f'beispiele[{i}]: Verweis auf das Beispiel „{s}“, das es im Paket nicht gibt')
                elif b.get('schluessel'):
                    kanten.setdefault(b['schluessel'], []).append(s)
            elif paket == 'dms' or paket not in abh:
                fehler.append(f'beispiele[{i}]: Verweis „{z}“ – das Paket „{paket}“ steht nicht unter abhaengigkeiten')
    # Kreise nur zwischen Beispielen mit Schlüssel möglich (ohne Schlüssel zeigt niemand darauf).
    farbe: dict[str, int] = {}
    def kreis(k: str) -> bool:
        farbe[k] = 1
        for z in kanten.get(k, []):
            if farbe.get(z) == 1 or (farbe.get(z) is None and kreis(z)):
                return True
        farbe[k] = 2
        return False
    if any(farbe.get(k) is None and kreis(k) for k in list(kanten)):
        fehler.append('beispiele: Die Verweise zwischen den Beispielen bilden einen Kreis – ein Verweis muss weg')
    return fehler


def dateiart(name: str, kopf: bytes) -> str | None:
    """Art einer Beispiel-Datei am Inhalt (wie beispielDateiart in Ablago): PDF, PNG oder JPEG, und nur mit passender Endung."""
    erwartet = BEISPIEL_ENDUNGEN.get(name.rsplit('.', 1)[-1].lower()) if '.' in name else None
    ist = ('application/pdf' if kopf.startswith(b'%PDF-') else 'image/png' if kopf.startswith(b'\x89PNG') else
           'image/jpeg' if kopf.startswith(b'\xff\xd8\xff') else None)
    return ist if erwartet and ist == erwartet else None


def mb(n: int) -> str:
    return f'{n / 1048576:.1f} MB' if n >= 1048576 else f'{max(1, round(n / 1024))} KB'


def pruefe_beispiel_dokumente(ordner: Path, beispiele: list, typen: list, paket_id: str, dms_bereich: str) -> list[str]:
    """Beispiel-Dokumente (motom001/dms#878): Jede genannte Datei liegt unter inhalt/beispiele/, ist PDF, PNG oder JPEG
    und nicht zu groß; jede Datei dort ist auch genannt; zusammen passen sie unter die Paketgrenze; das Register gibt es
    (bei eigenen Mappentypen) und das Paket verlangt Ablago ab 0.223.0."""
    fehler: list[str] = []
    genannt: set[str] = set()
    eigene = {t.get('schluessel'): t for t in typen if isinstance(t, dict)}
    for i, b in enumerate(beispiele or []):
        if not isinstance(b, dict) or not isinstance(b.get('dokumente'), list):
            continue
        typ = str(b.get('typ', ''))
        eigen = eigene.get(typ.split(':', 1)[1] if typ.startswith(f'{paket_id}:') else typ) if (':' not in typ or typ.startswith(f'{paket_id}:')) else None
        dokreg = [r.get('key') for r in (eigen or {}).get('register') or [] if isinstance(r, dict) and r.get('art') == 'dokumente']
        for j, d in enumerate(b['dokumente']):
            if not isinstance(d, dict):
                continue
            wo = f'beispiele[{i}].dokumente[{j}]'
            datei = str(d.get('datei', ''))
            if not BEISPIEL_PFAD.match(datei) or '..' in datei.split('/'):
                fehler.append(f'{wo}: „{datei}“ muss unter inhalt/beispiele/ liegen (Pfad relativ zu inhalt/, z. B. beispiele/heizung/vertrag.pdf)')
                continue
            genannt.add(datei)
            pfad = ordner / 'inhalt' / datei
            if not pfad.is_file():
                fehler.append(f'{wo}: inhalt/{datei} fehlt')
                continue
            groesse = pfad.stat().st_size
            if not groesse:
                fehler.append(f'{wo}: inhalt/{datei} ist leer')
            elif groesse > BEISPIEL_DATEI_MAX:
                fehler.append(f'{wo}: inhalt/{datei} ist {mb(groesse)} groß – höchstens {BEISPIEL_DATEI_MAX // 1048576} MB je Datei (wie beim Hochladen in Ablago)')
            with pfad.open('rb') as f:
                if not dateiart(datei, f.read(8)):
                    fehler.append(f'{wo}: inhalt/{datei} ist kein PDF, PNG oder JPEG, oder die Endung passt nicht zum Inhalt')
            if eigen is not None:
                reg = d.get('register')
                if (reg and reg not in dokreg) or (not reg and not dokreg):
                    fehler.append(f'{wo}: Der Mappentyp „{typ}“ hat kein Dokumentenregister „{reg or "–"}“')
    unten = ordner / BEISPIEL_ORDNER
    vorhanden = {p.relative_to(ordner / 'inhalt').as_posix(): p.stat().st_size for p in sorted(unten.rglob('*')) if p.is_file()} if unten.is_dir() else {}
    for rel in sorted(set(vorhanden) - genannt):
        fehler.append(f'inhalt/{rel}: liegt unter inhalt/beispiele/, aber kein Beispiel nennt die Datei unter dokumente')
    summe = sum(vorhanden.values())
    if summe > PAKET_MAX:
        fehler.append(f'inhalt/beispiele/: zusammen {mb(summe)} – höchstens {PAKET_MAX // 1048576} MB je Paket (Grenze des DMS, DMS #644)')
    if genannt:
        ab = dms_untergrenze(dms_bereich)
        if ab is None or ab < DMS_BEISPIEL_DOKUMENTE_AB:
            fehler.append('beispiele: dokumente kennt Ablago erst ab 0.223.0 – bitte dms: ">=0.223.0" angeben')
    return fehler


# Adressen in Beispielen (Registry #205): E-Mail- und Internetadressen nur unter den reservierten Beispiel-Domains
# (RFC 2606/6761) – example.org, example.com, example.net und ihre Unterdomains sowie die Endung .test. Gilt für die
# Werte in beispiele.yaml und für Beispiel-Dokumente, soweit lesbar (PDF: Text roh und in Flate-Streams).
BEISPIEL_DOMAINS = ('example.org', 'example.com', 'example.net')
# Begrenzte Längen und Anfang nur an einer Wortgrenze: bleibt linear, auch bei MB-langen Zeichenfolgen in PDFs.
ADRESSE_EMAIL = re.compile(r'(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,10})')
ADRESSE_URL = re.compile(r'(?:(?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]{0,30}://(?:[^@\s/?#]{0,64}@)?|(?<![A-Za-z0-9.-])www\.)([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){0,10})', re.I)
ADRESSE_NUR_DOMAIN = re.compile(r'^([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?:[/?#]\S*)?$')
# Felder, die auch eine Domain ohne https:// und ohne www. als Internetadresse nehmen (format: internetseite).
ADRESSE_FELDER = {'internet', 'internetseite', 'webseite', 'website', 'homepage', 'url'}


def beispiel_domain_ok(domain: str) -> bool:
    d = domain.lower().rstrip('.')
    return d.endswith('.test') or any(d == b or d.endswith('.' + b) for b in BEISPIEL_DOMAINS)


def fremde_adressen(text: str, nur_domain: bool = False) -> list[str]:
    """Adressen im Text, die nicht unter einer Beispiel-Domain liegen (E-Mail, Internetadresse mit Schema oder www.)."""
    gefunden = []
    for m in ADRESSE_EMAIL.finditer(text):
        if not beispiel_domain_ok(m.group(1)):
            gefunden.append(m.group(0))
    for m in ADRESSE_URL.finditer(text):
        host = m.group(1) if not m.group(0).lower().startswith('www.') else 'www.' + m.group(1)
        if '.' in host and not beispiel_domain_ok(host):
            gefunden.append(m.group(0))
    if nur_domain and not gefunden:
        m = ADRESSE_NUR_DOMAIN.match(text.strip())
        if m and not beispiel_domain_ok(m.group(1)):
            gefunden.append(text.strip())
    return list(dict.fromkeys(gefunden))


def pdf_texte(daten: bytes) -> list[str]:
    """Lesbarer Text eines PDF ohne Zusatzbibliothek: die Datei roh und jeder Flate-Stream entpackt (soweit möglich)."""
    import zlib
    texte = [daten.decode('latin-1')]
    for m in re.finditer(rb'stream\r?\n', daten):
        try:
            texte.append(zlib.decompressobj().decompress(daten[m.end():m.end() + 20 * 1024 * 1024]).decode('latin-1'))
        except zlib.error:
            continue
    return texte


def pruefe_beispiel_adressen(ordner: Path, beispiele: list) -> list[str]:
    """E-Mail- und Internetadressen in Beispielen nur unter example.org, example.com, example.net oder .test (#205)."""
    fehler: list[str] = []
    erlaubt = 'erlaubt: example.org, example.com, example.net mit Unterdomains und .test'

    def werte(x, pfad: str, i: int, typ):
        if isinstance(x, dict):
            for k, v in x.items():
                werte(v, f'{pfad}.{k}' if pfad else str(k), i, typ)
        elif isinstance(x, list):
            for j, v in enumerate(x):
                werte(v, f'{pfad}[{j}]', i, typ)
        elif isinstance(x, str):
            for a in fremde_adressen(x, pfad.rsplit('.', 1)[-1] in ADRESSE_FELDER):
                fehler.append(f'beispiele[{i}] ({typ}): {pfad} „{a}“ – Adresse außerhalb der Beispiel-Domains ({erlaubt})')

    for i, b in enumerate(beispiele or []):
        if not isinstance(b, dict):
            continue
        werte(b.get('werte'), '', i, b.get('typ'))
        for j, d in enumerate(b.get('dokumente') or []):
            if isinstance(d, dict):
                werte({k: v for k, v in d.items() if k != 'datei'}, f'dokumente[{j}]', i, b.get('typ'))
    unten = ordner / BEISPIEL_ORDNER
    for p in sorted(unten.rglob('*')) if unten.is_dir() else []:
        if not p.is_file() or p.suffix.lower() != '.pdf' or p.stat().st_size > BEISPIEL_DATEI_MAX:
            continue
        daten = p.read_bytes()
        if not daten.startswith(b'%PDF-'):
            continue
        funde = list(dict.fromkeys(a for t in pdf_texte(daten) for a in fremde_adressen(t)))
        if funde:
            fehler.append(f'inhalt/{p.relative_to(ordner / "inhalt").as_posix()}: Adressen außerhalb der Beispiel-Domains '
                          f'({erlaubt}): {", ".join(funde[:5])}{" …" if len(funde) > 5 else ""}')
    return fehler


def beispiel_groessen(ordner: Path) -> list[str]:
    """Größe der Beispiel-Dokumente je Datei und gesamt (Registry #137), als Hinweis bei jeder Prüfung."""
    unten = ordner / BEISPIEL_ORDNER
    if not unten.is_dir():
        return []
    dateien = [(p.relative_to(ordner).as_posix(), p.stat().st_size) for p in sorted(unten.rglob('*')) if p.is_file()]
    if not dateien:
        return []
    summe = sum(g for _, g in dateien)
    h = [f'Beispiel-Dokumente: {len(dateien)} Datei(en), zusammen {mb(summe)} von höchstens {PAKET_MAX // 1048576} MB je Paket – '
         + ', '.join(f'{n} {mb(g)}' for n, g in dateien)]
    gesamt = sum(p.stat().st_size for p in ordner.rglob('*') if p.is_file())
    if gesamt > GIT_DATEI_MAX * 0.9:
        h.append(f'Paket zusammen {mb(gesamt)}: Ein Archiv über 100 MB nimmt git nicht an – der Katalog auf gh-pages (Registry #133) '
                 'ginge dann nicht. Beispiel-Dokumente klein halten (z. B. PDF verkleinern, Bilder als JPEG).')
    return h


def pruefe_einstellung_beschriftungen(b, wo: str, optionen: list | None = None, vorschlaege: list | None = None) -> list[str]:
    """Ablago #1815: beschriftungen an Abschnitten, Listen, Feldern und Aktionen der Einstellungen (Form: Schema).
    Deutsch ist der Grundtext – beschriftungen.de nur für optionen; optionen und vorschlaege nennen nur Werte des Felds."""
    if not isinstance(b, dict):
        return []
    fehler: list[str] = []
    de = b.get('de')
    if isinstance(de, dict) and any(k != 'optionen' for k in de):
        fehler.append(f'{wo}: beschriftungen.de nur für optionen – {", ".join(sorted(k for k in de if k != "optionen"))} '
                      'steht als deutscher Grundtext schon am Eintrag')
    werte = {'optionen': [str(o) for o in optionen or []],
             'vorschlaege': [str(v.get('wert')) for v in vorschlaege or [] if isinstance(v, dict)]}
    for spr, teile in b.items():
        for k, erlaubt in werte.items():
            w = teile.get(k) if isinstance(teile, dict) else None
            if not isinstance(w, dict):
                continue
            if not erlaubt:
                fehler.append(f'{wo}: beschriftungen.{spr}.{k} gibt es nur bei Feldern mit {k}')
                continue
            for x in w:
                if str(x) not in erlaubt:
                    fehler.append(f'{wo}: beschriftungen.{spr}.{k} nennt „{x}“, das es unter {k} nicht gibt')
    return fehler


# Einstellungen je Benutzer (Ablago #2163): keine Feldtypen der Ablage, keine Feldarten des Kerns.
NICHT_JE_BENUTZER = ('mappentyp', 'feld', 'benutzer', 'rolle', 'sicht', *KERN_FELDARTEN)
# Aufträge für eine Person (Ablago #2166): nur mit Einstellungen je Benutzer.
JE_BENUTZER_EREIGNISSE = ('kalender.abgleich', 'kalender.aufraeumen')


def pruefe_benutzereinstellungen(code: dict, paket_id: str, typen: set, abh: set, dms_bereich: str = '') -> list[str]:
    """code.benutzereinstellungen (Ablago #2163–#2166) über das Schema hinaus; dazu die Aufträge je Benutzer."""
    fehler: list[str] = []
    be = code.get('benutzereinstellungen')
    je_benutzer = [e for e in code.get('ereignisse') or [] if e in JE_BENUTZER_EREIGNISSE]
    if not isinstance(be, dict):
        if je_benutzer:
            fehler.append(f'code.ereignisse: {", ".join(je_benutzer)} gibt es nur mit code.benutzereinstellungen – der Auftrag läuft für eine Person')
        return fehler
    ab = dms_untergrenze(dms_bereich)
    if ab is None or ab < DMS_BENUTZEREINSTELLUNGEN_AB:
        v = version_text(DMS_BENUTZEREINSTELLUNGEN_AB)
        fehler.append(f'code.benutzereinstellungen kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    abschnitte = [b for b in be.get('einstellungen') or [] if isinstance(b, dict)]
    alle = [(b, f) for b in abschnitte for f in (b.get('felder') or []) if isinstance(f, dict)]
    for _, f in alle:
        if f.get('typ') in NICHT_JE_BENUTZER:
            fehler.append(f'code.benutzereinstellungen/{f.get("schluessel")}: {f.get("typ")} gibt es je Benutzer nicht – das betrifft die Ablage, nicht die Person')
    # Dieselben Regeln wie code.einstellungen; die Meldungen nennen den Ort je Benutzer.
    innen = pruefe_einstellungen({'einstellungen': be.get('einstellungen'), 'aktionen': be.get('aktionen')}, paket_id, typen, abh, dms_bereich)
    fehler += [x.replace('code.einstellungen', 'code.benutzereinstellungen').replace('code.aktionen', 'code.benutzereinstellungen.aktionen') for x in innen]
    t = be.get('titelFeld')
    if t is not None and not any(f.get('schluessel') == t and f.get('typ') == 'janein' and 'liste' not in b for b, f in alle):
        fehler.append(f'code.benutzereinstellungen.titelFeld: „{t}“ muss ein Ja/Nein-Feld eines Abschnitts sein')
    return fehler


def pruefe_einstellungen(code: dict, paket_id: str, typen: set, abh: set, dms_bereich: str = '') -> list[str]:
    """Einstellungen und Aktionen im Manifest (code.einstellungen, code.aktionen) über das Schema hinaus."""
    fehler: list[str] = []

    def typ_ok(v: str, wo: str):
        if ':' in v:
            paket = v.split(':', 1)[0]
            if paket == 'dms':
                if (f := dms_fehler(v, wo)):
                    fehler.append(f)
            elif paket != paket_id and paket not in abh:
                fehler.append(f'{wo}: „{v}“ verweist auf Paket „{paket}“, das nicht unter abhaengigkeiten steht')
            elif paket == paket_id and v.split(':', 1)[1] not in typen:
                fehler.append(f'{wo}: Mappentyp „{v}“ gibt es in diesem Paket nicht')
        elif v not in typen:
            fehler.append(f'{wo}: Mappentyp „{v}“ gibt es in diesem Paket nicht (anderes Paket: <paket>:<schluessel>)')

    def felder(eintraege: list, wo: str, liste: bool = False):
        gesehen = set()
        for f in eintraege or []:
            if not isinstance(f, dict):
                continue
            s, typ, w = f.get('schluessel'), f.get('typ'), f'{wo}/{f.get("schluessel")}'
            if s in gesehen:
                fehler.append(f'{wo}: Schlüssel „{s}“ doppelt')
            gesehen.add(s)
            if typ in ('auswahl', 'mehrfachauswahl') and not f.get('optionen'):
                fehler.append(f'{w}: {typ} braucht optionen')
            fehler.extend(pruefe_einstellung_beschriftungen(
                f.get('beschriftungen'), w,
                f.get('optionen') if typ in ('auswahl', 'mehrfachauswahl') else None, f.get('vorschlaege')))
            if f.get('beispiel') is not None and typ != 'adresse':
                fehler.append(f'{w}: beispiel gibt es nur bei typ adresse')
            if typ == 'adresse':
                if liste:
                    fehler.append(f'{w}: adresse geht nur in einem Abschnitt, nicht in einer Liste')
                if 'standard' in f:
                    fehler.append(f'{w}: adresse hat keine Vorgabe – der Administrator trägt die Dienst-Adresse selbst ein und bestätigt sie (höchstens beispiel)')
                    continue
            if f.get('mehrfach') is not None and (f.get('mehrfach') is not True or typ not in MEHRFACH_VERWEISE):
                fehler.append(f'{w}: mehrfach: true gibt es nur bei {", ".join(MEHRFACH_VERWEISE)}')
            if f.get('mappentyp') is not None:
                if typ != 'feld':
                    fehler.append(f'{w}: mappentyp gibt es nur bei typ feld')
                else:
                    typ_ok(str(f['mappentyp']), w)
            # Prüfregeln (DMS #996, ab 0.286.0): Länge bei text und mehrzeilig, Muster nur bei text.
            for k in ('laenge_min', 'laenge_max'):
                if k in f and typ not in ('text', 'mehrzeilig'):
                    fehler.append(f'{w}: {k} gibt es nur bei text und mehrzeilig')
            if all(isinstance(f.get(k), int) and not isinstance(f.get(k), bool) for k in ('laenge_min', 'laenge_max')) and f['laenge_min'] > f['laenge_max']:
                fehler.append(f'{w}: laenge_min ist größer als laenge_max')
            if 'muster' in f:
                if typ != 'text':
                    fehler.append(f'{w}: muster gibt es nur bei text (kurze Werte)')
                elif isinstance(f['muster'], str):
                    try:
                        re.compile(f['muster'])
                    except re.error as e:
                        # Unicode-Klassen (\p{…}) kennt Ablago (JavaScript), Pythons re nicht – dann nicht ablehnen.
                        if '\\p{' not in f['muster'] and '\\P{' not in f['muster']:
                            fehler.append(f'{w}: muster ist kein gültiger regulärer Ausdruck ({e})')
            if 'meldung' in f and 'muster' not in f:
                fehler.append(f'{w}: meldung gibt es nur zusammen mit muster – sie steht da, wenn der Wert nicht zum Muster passt')
            # Feldarten des Kerns (DMS #996, ab 0.286.0): den Wert hält Ablago – keine Vorgabe, keine Pflicht, nur im Abschnitt.
            if typ in KERN_FELDARTEN:
                if liste:
                    fehler.append(f'{w}: {typ} geht nur in einem Abschnitt, nicht in einer Liste')
                if 'standard' in f or 'pflicht' in f:
                    fehler.append(f'{w}: {typ} hat keine Vorgabe und keine Pflicht – den Wert hält Ablago')
                continue
            if 'standard' not in f:
                continue
            st = f['standard']
            if typ == 'geheim':
                fehler.append(f'{w}: geheim hat keine Vorgabe (Zugangsdaten nie als standard)')
            elif typ in VERWEISE:
                fehler.append(f'{w}: Verweise ({typ}) haben keine Vorgabe – die Ids gibt es erst im DMS')
            elif typ in ('text', 'mehrzeilig') and not isinstance(st, str):
                fehler.append(f'{w}: standard muss Text sein')
            elif typ == 'zahl' and (isinstance(st, bool) or not isinstance(st, (int, float)) or ('min' in f and st < f['min']) or ('max' in f and st > f['max'])):
                fehler.append(f'{w}: standard muss eine Zahl (zwischen min und max) sein')
            elif typ == 'janein' and not isinstance(st, bool):
                fehler.append(f'{w}: standard muss true oder false sein')
            elif typ == 'datum' and not (isinstance(st, str) and DATUM.match(st)):
                fehler.append(f'{w}: standard muss ein Datum JJJJ-MM-TT sein')
            elif typ == 'auswahl' and st not in (f.get('optionen') or []):
                fehler.append(f'{w}: standard steht nicht in optionen')
            elif typ == 'mehrfachauswahl' and not (isinstance(st, list) and all(x in (f.get('optionen') or []) for x in st)):
                fehler.append(f'{w}: standard muss eine Liste aus optionen sein')
        return gesehen

    oben: set = set()
    for b in code.get('einstellungen') or []:
        if not isinstance(b, dict):
            continue
        fehler.extend(pruefe_einstellung_beschriftungen(b.get('beschriftungen'), f'code.einstellungen/{b.get("liste") or b.get("abschnitt")}'))
        if 'liste' in b:
            if b['liste'] in oben:
                fehler.append(f'code.einstellungen: Schlüssel „{b["liste"]}“ doppelt')
            oben.add(b['liste'])
            felder(b.get('felder'), f'code.einstellungen/{b["liste"]}', liste=True)
        else:
            for s in felder(b.get('felder'), f'code.einstellungen/{b.get("abschnitt")}'):
                if s in oben:
                    fehler.append(f'code.einstellungen: Schlüssel „{s}“ doppelt')
                oben.add(s)
    # mehrfach / schliesst_aus (DMS #658): ab 0.179.0; schliesst_aus nennt ein anderes Feld desselben Verweistyps im Abschnitt.
    alle = [(b, f) for b in code.get('einstellungen') or [] if isinstance(b, dict) for f in (b.get('felder') or []) if isinstance(f, dict)]
    abschnitt = {f.get('schluessel'): f for b, f in alle if 'liste' not in b}
    for b, f in alle:
        if 'mehrfach' in f or 'schliesst_aus' in f:
            ab = dms_untergrenze(dms_bereich)
            if ab is None or ab < DMS_EINSTELLUNG_MEHRFACH_AB:
                fehler.append(f'code.einstellungen/{f.get("schluessel")}: mehrfach und schliesst_aus kennt das DMS erst ab 0.179.0 – bitte dms: ">=0.179.0" angeben')
        if 'schliesst_aus' in f:
            g = abschnitt.get(f['schliesst_aus'])
            if 'liste' in b or g is None or g is f or g.get('typ') != f.get('typ') or f.get('typ') not in MEHRFACH_VERWEISE:
                fehler.append(f'code.einstellungen/{f.get("schluessel")}: schliesst_aus „{f["schliesst_aus"]}“ muss ein anderes Feld eines Abschnitts mit demselben Verweistyp sein')
    anzahl = sum(1 for b in code.get('einstellungen') or [] if isinstance(b, dict) and 'liste' not in b for f in (b.get('felder') or []) if isinstance(f, dict) and f.get('typ') == 'adresse')
    if anzahl > 1:
        fehler.append('code.einstellungen: höchstens eine Einstellung vom Typ adresse je Paket')
    for k in KERN_FELDARTEN:
        if sum(1 for _, f in alle if f.get('typ') == k) > 1:
            fehler.append(f'code.einstellungen: {k} höchstens einmal je Paket')
    neu = sorted({f.get('typ') for _, f in alle if f.get('typ') in KERN_FELDARTEN} | {k for _, f in alle for k in ('laenge_min', 'laenge_max', 'muster', 'meldung') if k in f})
    ab = dms_untergrenze(dms_bereich)
    if neu and (ab is None or ab < DMS_PAKETREITER_AB):
        v = version_text(DMS_PAKETREITER_AB)
        fehler.append(f'code.einstellungen: {", ".join(neu)} kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    aktionen = [a.get('schluessel') for a in code.get('aktionen') or [] if isinstance(a, dict)]
    for a in code.get('aktionen') or []:
        if isinstance(a, dict):
            fehler.extend(pruefe_einstellung_beschriftungen(a.get('beschriftungen'), f'code.aktionen/{a.get("schluessel")}'))
    for s in {x for x in aktionen if aktionen.count(x) > 1}:
        fehler.append(f'code.aktionen: Schlüssel „{s}“ doppelt')
    return fehler


# Rundgänge und Tipps (Ablago #831, #832, #1244; Registry #132, #202): Form und Grenzen prüft das Schema, hier wie in
# Ablago (shared/src/entdecken.ts) Anker, Mappentypen, Felder und Register, Rundgänge und Sätze. Die Ankerliste ist eine
# Kopie von shared/entdecken/anker.yaml aus der Ablago-Version der CI (ABLAGO in .github/workflows/pruefen.yml) – die
# CI vergleicht beide; beim Hochziehen von ABLAGO mit erneuern.
ANKER_DATEI = WURZEL / 'werkzeuge' / 'anker.yaml'
ANKER_TEIL = re.compile(r'^[a-z0-9_-]{1,60}$', re.I)
ENTDECKEN_STEUERZEICHEN = re.compile('[\x00-\x1f\x7f<>]')
TIPP_SATZENDE = re.compile(r'[.!?](\s|$)')
_anker: list[dict] | None = None


def anker_liste() -> list[dict]:
    global _anker
    if _anker is None:
        _anker = [a for a in yaml.safe_load(ANKER_DATEI.read_text(encoding='utf-8')) or [] if isinstance(a, dict) and a.get('anker')]
    return _anker


def anker_bekannt(ziel: str, liste: list[dict]) -> bool:
    """Wie ankerBekannt in Ablago: Muster wie mappe.register:<key> passen auf jeden gültigen Schlüssel."""
    for a in liste:
        name = str(a['anker'])
        if '<' in name:
            vorn = name[:name.index('<')]
            if ziel.startswith(vorn) and ANKER_TEIL.match(ziel[len(vorn):]):
                return True
        elif name == ziel:
            return True
    return False


def _mappen_teil(anker: str) -> tuple[str, str] | None:
    t = re.match(r'^mappe\.(feld|register):(.+)$', anker)
    return (t.group(1), t.group(2)) if t else None


# Sprachdateien der Rundgänge und Tipps (Ablago #1307, shared/src/entdecken-paket.ts): texte/<sprache>/entdecken.json,
# flach, Schlüssel wie Ablagos entdecken.json ohne „entdecken.“ (Unterstriche werden zu Bindestrichen). Deutsch ist die
# Grundsprache. Angezeigt wird: Übersetzung, sonst Text in der YAML-Datei, sonst Deutsch aus texte/de.
ENTDECKEN_TEXTE_DATEI = re.compile(r'^texte/([a-z]{2,3}(?:-[A-Z]{2})?)/entdecken\.json$')
ENTDECKEN_SPRACHEN_MAX = 30
ENTDECKEN_TEXTE_MAX = 64 * 1024
ENTDECKEN_GRUNDSPRACHE = 'de'
# (Feld in der YAML-Datei, Pflicht, höchstens Zeichen)
ENTDECKEN_RUNDGANG_FELDER = (('titel', True, 60), ('beschreibung', True, 200), ('ende', False, 200), ('ersatz', False, 200))
ENTDECKEN_SCHRITT_FELDER = (('titel', True, 60), ('text', True, 200), ('text_handy', False, 200), ('text_verwalten', False, 200),
                            ('ort', False, 200), ('sonst_verwalten', False, 200))


def lies_entdecken_texte(ordner: Path) -> tuple[dict[str, dict[str, str]], list[str]]:
    """texte/<sprache>/entdecken.json eines Pakets: (Sprache → Schlüssel → Text, Fehler) – Grenzen wie in Ablago."""
    texte: dict[str, dict[str, str]] = {}
    fehler: list[str] = []
    dateien = sorted(p.relative_to(ordner).as_posix() for p in (ordner / 'texte').glob('*/entdecken.json')) if (ordner / 'texte').is_dir() else []
    for d in dateien:
        if not ENTDECKEN_TEXTE_DATEI.match(d):
            fehler.append(f'{d}: Die Sprache heißt wie „de“, „en“ oder „pt-BR“ (texte/<sprache>/entdecken.json)')
    dateien = [d for d in dateien if ENTDECKEN_TEXTE_DATEI.match(d)]
    if len(dateien) > ENTDECKEN_SPRACHEN_MAX:
        fehler.append(f'Höchstens {ENTDECKEN_SPRACHEN_MAX} Sprachen für Rundgänge und Tipps (texte/<sprache>/entdecken.json)')
    for d in dateien[:ENTDECKEN_SPRACHEN_MAX]:
        roh = (ordner / d).read_bytes()
        if len(roh) > ENTDECKEN_TEXTE_MAX:
            fehler.append(f'{d}: größer als {ENTDECKEN_TEXTE_MAX // 1024} KB')
            continue
        try:
            j = json.loads(roh.decode('utf-8'))
        except Exception:  # noqa: BLE001
            j = None
        if not isinstance(j, dict) or any(not isinstance(v, str) for v in j.values()):
            fehler.append(f'{d}: Erwartet wird ein JSON-Objekt mit Texten, Schlüssel wie „rundgang.<rundgang>.titel“ oder „tipp.<tipp>“')
            continue
        texte[ENTDECKEN_TEXTE_DATEI.match(d).group(1)] = j
    return texte, fehler


def _entdecken_teil(s) -> str:
    return str(s).replace('_', '-')


def entdecken_stellen(rundgaenge, tipps) -> list[tuple[str, bool, bool]]:
    """Wie paketTextstellen in Ablago: (Schlüssel in der Sprachdatei, Pflicht, steht direkt in der YAML-Datei)."""
    stellen: list[tuple[str, bool, bool]] = []
    for r in rundgaenge if isinstance(rundgaenge, list) else []:
        if not isinstance(r, dict) or not isinstance(r.get('schluessel'), str):
            continue
        rk = _entdecken_teil(r['schluessel'])
        for feld, pflicht, _ in ENTDECKEN_RUNDGANG_FELDER:
            stellen.append((f'rundgang.{rk}.{feld}', pflicht, isinstance(r.get(feld), str)))
        for st in r.get('schritte') or []:
            if not isinstance(st, dict) or not isinstance(st.get('schluessel'), str):
                continue
            sk = _entdecken_teil(st['schluessel'])
            for feld, pflicht, _ in ENTDECKEN_SCHRITT_FELDER:
                stellen.append((f'rundgang.{rk}.{sk}.{_entdecken_teil(feld)}', pflicht, isinstance(st.get(feld), str)))
    for t in tipps if isinstance(tipps, list) else []:
        if isinstance(t, dict) and isinstance(t.get('schluessel'), str):
            stellen.append((f'tipp.{_entdecken_teil(t["schluessel"])}', True, isinstance(t.get('text'), str)))
    return stellen


def entdecken_text(roh: dict, feld: str, schluessel: str, texte: dict[str, dict[str, str]], sprache: str | None = None) -> str | None:
    """Der Text, den Ablago zeigt: Übersetzung in `sprache`, sonst direkt in der YAML-Datei, sonst Deutsch aus texte/de."""
    if sprache:
        u = (texte.get(sprache) or texte.get(sprache.split('-')[0]) or {}).get(schluessel)
        if isinstance(u, str) and u.strip():
            return u.strip()
    d = roh.get(feld)
    if isinstance(d, str):
        return d.strip()
    g = (texte.get(ENTDECKEN_GRUNDSPRACHE) or {}).get(schluessel)
    return g.strip() if isinstance(g, str) else None


def pruefe_entdecken(rundgaenge, tipps, typen: list, paket_id: str, abh: set, version: str, dms_bereich: str,
                     datei_r: str = 'inhalt.rundgaenge', datei_t: str = 'inhalt.tipps', anker: list[dict] | None = None,
                     texte: dict[str, dict[str, str]] | None = None) -> list[str]:
    """inhalt.rundgaenge und inhalt.tipps über das Schema hinaus – lehnt ab, was Ablago beim Installieren ablehnt.
    `texte`: Sprachdateien (texte/<sprache>/entdecken.json); jede Sprache wird wie die Grundsprache geprüft."""
    anker = anker_liste() if anker is None else anker
    texte = texte or {}
    fehler: list[str] = []
    sprachen = [None] + sorted(x for x in texte if x != ENTDECKEN_GRUNDSPRACHE)
    braucht_1307: list[str] = []
    braucht_handbuch: list[str] = []
    eigene = {t.get('schluessel'): t for t in typen if isinstance(t, dict)}

    def typ_info(roh) -> tuple[str, list | None, list | None] | None:
        """(Kennung, Felder, Register) – Felder/Register nur bei eigenen Typen; None, wenn es den Typ nicht gibt."""
        if not isinstance(roh, str):
            return None
        pk, _, sl = roh.rpartition(':')
        pk = pk or paket_id
        if pk == paket_id:
            t = eigene.get(sl)
            if t is None:
                return None
            return (f'{pk}:{sl}', [f.get('key') for f in t.get('felder') or [] if isinstance(f, dict)],
                    [r.get('key') for r in t.get('register') or [] if isinstance(r, dict)])
        return (roh, None, None) if pk in abh else None

    def ziel_fehler(z: str, typ, wo: str) -> str | None:
        if not anker_bekannt(z, anker):
            return f'{wo}: unbekannter Anker „{z}“ (die Liste steht in werkzeuge/anker.yaml)'
        teil = _mappen_teil(z)
        if teil and typ and typ[1 if teil[0] == 'feld' else 2] is not None and teil[1] not in typ[1 if teil[0] == 'feld' else 2]:
            return f'{wo}: {"Das Feld" if teil[0] == "feld" else "Das Register"} „{teil[1]}“ gibt es im Mappentyp „{typ[0]}“ nicht'
        return None

    def text(roh: dict, feld: str, schluessel: str, pflicht: bool, max_: int, wo: str, saetze: bool = False):
        """Prüft den Text in jeder Sprache (Ablago: textVon); gleiche Meldungen nur einmal."""
        for spr in sprachen:
            t = entdecken_text(roh, feld, schluessel, texte, spr)
            u = spr and isinstance((texte.get(spr) or {}).get(schluessel), str) and texte[spr][schluessel].strip()
            ort = f'texte/{spr}/entdecken.json, {wo}' if u else wo
            if not t:
                if pflicht and not spr:
                    fehler.append(f'{wo}: Text „{feld}“ fehlt (weder in der Datei noch unter „{schluessel}“ in texte/de/entdecken.json)')
                continue
            for f in ((f'{ort}: „{feld}“ ist {len(t)} Zeichen lang, höchstens {max_}' if len(t) > max_ else None),
                      (f'{ort}: „{feld}“ enthält Steuerzeichen oder spitze Klammern' if ENTDECKEN_STEUERZEICHEN.search(t) else None),
                      (f'{ort}: höchstens zwei Sätze' if saetze and len(TIPP_SATZENDE.findall(t)) > 2 else None)):
                if f and f not in fehler:
                    fehler.append(f)

    neu = []
    schluessel_r: list[str] = []
    if isinstance(rundgaenge, list):
        if rundgaenge:
            neu.append('inhalt.rundgaenge')
        nach_installation = 0
        for i, r in enumerate(rundgaenge):
            if not isinstance(r, dict):
                continue
            s = r.get('schluessel')
            wo = f'{datei_r}: Rundgang „{s or i + 1}“'
            if s in schluessel_r:
                fehler.append(f'{wo}: den Schlüssel gibt es doppelt')
            schluessel_r.append(s)
            if r.get('start') == 'nach_installation':
                nach_installation += 1
                if nach_installation == 2:
                    fehler.append(f'{wo}: „nach_installation“ darf es nur einmal je Paket geben')
            for feld, pflicht, max_ in ENTDECKEN_RUNDGANG_FELDER:
                text(r, feld, f'rundgang.{_entdecken_teil(s)}.{feld}', pflicht, max_, wo)
            typ = None
            oeffne = r.get('oeffne')
            if isinstance(oeffne, dict) and len(oeffne) == 1 and next(iter(oeffne)) in ('mappe', 'neu') and isinstance(oeffne[next(iter(oeffne))], dict):
                roh = oeffne[next(iter(oeffne))].get('typ')
                typ = typ_info(roh)
                if typ is None:
                    fehler.append(f'{wo}: Den Mappentyp „{roh}“ gibt es weder in diesem Paket noch in einer Abhängigkeit')
            elif 'ersatz' in r:
                fehler.append(f'{wo}: „ersatz“ gibt es nur mit „oeffne: mappe“ oder „oeffne: neu“')
            namen: set = set()
            for j, st in enumerate(r.get('schritte') or []):
                if not isinstance(st, dict):
                    continue
                ws = f'{wo}, Schritt {j + 1}'
                if st.get('schluessel') in namen:
                    fehler.append(f'{ws}: „{st.get("schluessel")}“ gibt es doppelt')
                namen.add(st.get('schluessel'))
                ziele = st.get('ziel')
                ziele = [] if ziele is None else ziele if isinstance(ziele, list) else [ziele]
                for z in ziele:
                    if isinstance(z, str) and (f := ziel_fehler(z, typ, ws)):
                        fehler.append(f)
                if ziele and not entdecken_text(st, 'ort', f'rundgang.{_entdecken_teil(s)}.{_entdecken_teil(st.get("schluessel"))}.ort', texte):
                    fehler.append(f'{ws}: Zu einem Ziel gehört „ort“ (wo das Element steht, für Screenreader)')
                for feld, pflicht, max_ in ENTDECKEN_SCHRITT_FELDER:
                    text(st, feld, f'rundgang.{_entdecken_teil(s)}.{_entdecken_teil(st.get("schluessel"))}.{_entdecken_teil(feld)}', pflicht, max_, ws)
    if isinstance(tipps, list):
        if tipps:
            neu.append('inhalt.tipps')
        gesehen: list = []
        for i, t in enumerate(tipps):
            if not isinstance(t, dict):
                continue
            s = t.get('schluessel')
            wo = f'{datei_t}: Tipp „{s or i + 1}“'
            if s in gesehen:
                fehler.append(f'{wo}: den Schlüssel gibt es doppelt')
            gesehen.append(s)
            text(t, 'text', f'tipp.{_entdecken_teil(s)}', True, 160, wo, saetze=True)
            typ = None
            if 'typ' in t:
                typ = typ_info(t['typ'])
                if typ is None:
                    fehler.append(f'{wo}: Den Mappentyp „{t["typ"]}“ gibt es weder in diesem Paket noch in einer Abhängigkeit')
            if sum(k in t for k in ('ziel', 'rundgang', 'handbuch')) != 1:
                fehler.append(f'{wo}: genau eines von „ziel“ (Anker), „rundgang“ oder „handbuch“ (Seite im Handbuch)')
            if 'handbuch' in t:
                braucht_handbuch.append(f'{wo}: „handbuch“')
            if isinstance(t.get('ziel'), str):
                z = t['ziel']
                if (f := ziel_fehler(z, typ, wo)):
                    fehler.append(f)
                elif z.startswith('mappe.') and ':' not in z:
                    # Anker an jeder Mappe (Ablago #1307, anJederMappe): ohne typ öffnet Ablago die zuletzt geänderte Mappe.
                    if not typ:
                        braucht_1307.append(f'{wo}: Ziel „{z}“ ohne „typ“')
                elif not (_mappen_teil(z) and typ) and not next((a for a in anker if a['anker'] == z), {}).get('seite'):
                    fehler.append(f'{wo}: Der Anker „{z}“ hat keine feste Seite – als Ziel eines Tipps geht er nur mit „typ“ (Feld oder Register einer Mappe)')
            if 'rundgang' in t and t['rundgang'] not in schluessel_r:
                fehler.append(f'{wo}: unbekannter Rundgang „{t["rundgang"]}“ – nur Rundgänge dieses Pakets (inhalt.rundgaenge)')
            ab_v = t.get('ab_version')
            if isinstance(ab_v, str) and re.match(r'^\d+\.\d+\.\d+$', ab_v) and re.match(r'^\d+\.\d+\.\d+', version or '') \
                    and tuple(map(int, ab_v.split('.'))) > tuple(map(int, re.match(r'^(\d+)\.(\d+)\.(\d+)', version).groups())):
                fehler.append(f'{wo}: ab_version {ab_v} ist neuer als die Version des Pakets ({version})')
    # Schlüssel der Sprachdateien, die zu keinem Rundgang, Schritt oder Tipp gehören (Tippfehler).
    bekannt = {k for k, _, _ in entdecken_stellen(rundgaenge, tipps)}
    for spr in sorted(texte):
        zuviel = [k for k in texte[spr] if k not in bekannt]
        if zuviel:
            fehler.append(f'texte/{spr}/entdecken.json: Diese Schlüssel gehören zu keinem Rundgang, Schritt oder Tipp des Pakets: {", ".join(zuviel)}')
    if texte:
        braucht_1307.insert(0, 'texte/<sprache>/entdecken.json')
    ab = dms_untergrenze(dms_bereich)
    if neu and (ab is None or ab < DMS_RUNDGAENGE_AB):
        v = version_text(DMS_RUNDGAENGE_AB)
        fehler.append(f'{" und ".join(neu)} kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    elif braucht_1307 and (ab is None or ab < DMS_ENTDECKEN_TEXTE_AB):
        v = version_text(DMS_ENTDECKEN_TEXTE_AB)
        fehler.append(f'{braucht_1307[0]}: kennt Ablago erst ab {v} (Ablago #1307) – bitte dms: ">={v}" angeben')
    if braucht_handbuch and (ab is None or ab < DMS_TIPP_HANDBUCH_AB):
        v = version_text(DMS_TIPP_HANDBUCH_AB)
        fehler.append(f'{braucht_handbuch[0]}: kennt Ablago erst ab {v} (Ablago #1524) – bitte dms: ">={v}" angeben')
    return fehler


def entdecken_hinweise(rundgaenge, tipps, texte: dict[str, dict[str, str]]) -> list[str]:
    """Wie die Vorschau in Ablago: fehlende Übersetzungen und Texte nur in einer Sprache (kein Fehler)."""
    stellen = entdecken_stellen(rundgaenge, tipps)
    grund = texte.get(ENTDECKEN_GRUNDSPRACHE) or {}
    da = [k for k, _, in_datei in stellen if in_datei or k in grund]
    h = []
    for spr in sorted(x for x in texte if x != ENTDECKEN_GRUNDSPRACHE):
        n = sum(1 for k in da if k not in texte[spr])
        if n:
            h.append(f'Rundgänge und Tipps auf {spr}: '
                     + ('ein Text fehlt, dort erscheint der deutsche' if n == 1 else f'{n} Texte fehlen, dort erscheinen die deutschen'))
    if any(in_datei for _, _, in_datei in stellen) and not any(x != ENTDECKEN_GRUNDSPRACHE for x in texte):
        h.append('Die Rundgänge und Tipps dieses Pakets gibt es nur in einer Sprache: Ihre Texte stehen direkt in der Datei statt in '
                 'texte/<sprache>/entdecken.json (REGELN.md, „Rundgänge und Tipps“)')
    return h


# Beschriftungen je Sprache (Ablago #728, Registry #135): Form prüft das Schema; hier, was es nicht kann.
SPRACHKENNUNG = re.compile(r'^[a-z]{2,3}(-[A-Z]{2})?$')


# Symbole für Ansichten (dms #428, #1519; Registry #230): Kopie der Namen aus Ablagos shared/src/ansichtsymbole.ts.
# Ablago zeigt einen unbekannten Namen ohne Symbol – ein Tippfehler fiele sonst nicht auf.
ANSICHTSYMBOLE_DATEI = WURZEL / 'werkzeuge' / 'ansichtsymbole.txt'


def ansichtsymbole() -> set[str]:
    return {z.strip() for z in ANSICHTSYMBOLE_DATEI.read_text(encoding='utf-8').splitlines() if z.strip() and not z.startswith('#')}


def pruefe_sichtsymbole(sichten: list) -> list[str]:
    erlaubt = ansichtsymbole()
    return [f'sichten/{v.get("schluessel")}: Symbol „{v["symbol"]}“ gibt es in Ablago nicht (Liste: werkzeuge/ansichtsymbole.txt)'
            for v in sichten if isinstance(v, dict) and isinstance(v.get('symbol'), str) and v['symbol'] not in erlaubt]


# Spalten der Trefferliste, nach denen Ablago ohne eigenes Feld sortiert (DMS #2649).
SORTIERSPALTEN = {'_titel', '_erstellt', '_geaendert', '_erstelltVon', '_geaendertVon'}
OHNE_SORTIERUNG = {'referenz', 'langtext', 'formatiert', 'passwort', 'tabelle'}


def pruefe_gegenseite_und_sortierung(t: dict) -> list[str]:
    """{gegenseite} und _gegenseite nur mit der Angabe am Feld (DMS #2654); sortierung nach Spalten, die Ablago sortieren kann (DMS #2649)."""
    s = t.get('schluessel')
    felder = {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)}
    fehler = []
    if not any(f.get('gegenseite') for f in felder.values()):
        if 'gegenseite' not in felder and re.search(r'\{gegenseite[|}]', str(t.get('titelVorlage', ''))):
            fehler.append(f'mappentypen/{s}: titelVorlage nennt {{gegenseite}} – dafür braucht ein Verweisfeld die Angabe gegenseite')
        if '_gegenseite' in (t.get('trefferliste') or []):
            fehler.append(f'mappentypen/{s}: Trefferliste nennt _gegenseite – dafür braucht ein Verweisfeld die Angabe gegenseite')
    for x in t.get('sortierung') or []:
        k = x.get('spalte') if isinstance(x, dict) else None
        if k in SORTIERSPALTEN or (k in felder and felder[k].get('typ') not in OHNE_SORTIERUNG):
            continue
        fehler.append(f'mappentypen/{s}: sortierung nach „{k}“ geht nicht – ein Feld (kein Verweis, langer Text, Passwort, keine Tabelle) oder {", ".join(sorted(SORTIERSPALTEN))}')
    return fehler


def pruefe_je_feld(s: dict, typen: dict, dms: str) -> list[str]:
    """Dynamische Ansicht (DMS #2652): je_feld nennt ein Auswahl- oder Verweisfeld des einen Mappentyps."""
    k = s.get('je_feld')
    if k is None:
        return []
    wo = f'sichten/{s.get("schluessel")}: je_feld'
    fehler = []
    ab = dms_untergrenze(dms)
    if ab is None or ab < DMS_JE_FELD_AB:
        fehler.append(f'{wo} kennt Ablago erst ab 0.359.0 – bitte dms: ">=0.359.0" angeben')
    liste = s.get('typen') or []
    if len(liste) != 1 or liste[0] == ALLE_TYPEN:
        return fehler + [f'{wo} braucht genau einen Mappentyp']
    if liste[0] in typen:  # Typen anderer Pakete prüft Ablago
        f = next((x for x in typen[liste[0]].get('felder') or [] if isinstance(x, dict) and x.get('key') == k), None)
        if f is None or f.get('typ') not in ('auswahl', 'referenz'):
            fehler.append(f'{wo} „{k}“ – das ist kein Auswahl- oder Verweisfeld in „{liste[0]}“')
    return fehler


def pruefe_vorbelegung(s: dict, typen: dict) -> list[str]:
    """vorbelegung einer Ansicht (DMS #2651): Felder eigener Mappentypen gibt es und dürfen vorbelegt werden."""
    fehler = []
    eigene = [typen[t] for t in s.get('typen') or [] if t in typen]
    for k in s.get('vorbelegung') or {}:
        for t in eigene:
            f = next((x for x in t.get('felder') or [] if isinstance(x, dict) and x.get('key') == k), None)
            if f is None:
                fehler.append(f'sichten/{s.get("schluessel")}: vorbelegung nennt „{k}“ – das Feld gibt es in „{t.get("schluessel")}“ nicht')
            elif f.get('berechnet') or f.get('typ') in ('passwort', 'tabelle', 'zusammengesetzt'):
                fehler.append(f'sichten/{s.get("schluessel")}: vorbelegung „{k}“ – berechnete Felder, Passwörter und Tabellen gehen nicht')
    return fehler


def pruefe_beschriftungen(typen: list, sichten: list) -> list[str]:
    """Schlüssel unter optionen gibt es im Feld (fester Wert); optionen nur bei Auswahlfeldern; Deutsch nur für optionen."""
    fehler: list[str] = []

    def deutsch(b, wo: str, nur_optionen: bool):
        de = (b or {}).get('de') if isinstance(b, dict) else None
        if isinstance(de, dict) and any(k != 'optionen' for k in de):
            fehler.append(f'{wo}: beschriftungen.de nur für optionen – {", ".join(sorted(k for k in de if k != "optionen"))} '
                          'steht als deutscher Grundtext schon am Eintrag')
        elif isinstance(de, dict) and not nur_optionen:
            fehler.append(f'{wo}: beschriftungen.de gibt es nur an Auswahlfeldern (für optionen)')

    for t in typen:
        if not isinstance(t, dict):
            continue
        s = t.get('schluessel')
        deutsch(t.get('beschriftungen'), f'mappentypen/{s}', False)
        for f in t.get('felder', []) or []:
            if not isinstance(f, dict) or not isinstance(f.get('beschriftungen'), dict):
                continue
            wo = f'mappentypen/{s}/{f.get("key")}'
            optionen = set(f.get('optionen') or [])
            deutsch(f['beschriftungen'], wo, f.get('typ') == 'auswahl')
            for spr, teile in f['beschriftungen'].items():
                opt = (teile or {}).get('optionen') if isinstance(teile, dict) else None
                if opt is None:
                    continue
                if f.get('typ') != 'auswahl':
                    fehler.append(f'{wo}: beschriftungen.{spr}.optionen gibt es nur bei Auswahlfeldern')
                    continue
                for w in opt:
                    if w not in optionen:
                        fehler.append(f'{wo}: beschriftungen.{spr}.optionen nennt „{w}“, das es unter optionen nicht gibt')
        for r in t.get('register', []) or []:
            if isinstance(r, dict):
                deutsch(r.get('beschriftungen'), f'mappentypen/{s}/register/{r.get("key")}', False)
    for v in sichten:
        if isinstance(v, dict):
            deutsch(v.get('beschriftungen'), f'sichten/{v.get("schluessel")}', False)
    return fehler


# Sprachpakete (Ablago #731, Registry #116): nur Texte. Dieselben Grenzen wie Ablago (shared/src/sprachpaket.ts).
DMS_SPRACHPAKETE_AB = (0, 203, 0)
SPRACHTEXT_MAX = 4000
SPRACHTEXTE_MAX = 4 * 1024 * 1024
SPRACHPAKET_DATEI = re.compile(r'^(manifest\.yaml|README(\.[a-z]{2})?\.md|LICENSE(\.[A-Za-z]{1,10})?|NOTICE|CHANGELOG\.md|'
                               r'tests/[A-Za-z0-9._-]{1,80}\.(ya?ml|json|md)|texte/[a-z][a-z0-9-]{0,40}\.json|beschriftungen/[a-z][a-z0-9_]{1,39}(\.[a-z][a-z0-9_]{0,19})?\.yaml)$')
STEUERZEICHEN = re.compile(r'[\x00-\x08\x0b-\x1f\x7f\u2028\u2029]')
# HTML erkennen ohne die Texte von Ablago: Tags bekannter Elemente, Ereignis-Attribute, javascript:. Den genauen Abgleich
# („spitze Klammern nur, wo das Deutsche sie hat“) macht Ablago beim Installieren und werkzeuge/sprachen.py.
HTML = re.compile(r'</?(a|abbr|b|body|br|button|code|div|em|embed|form|h[1-6]|head|hr|html|i|iframe|img|input|li|link|meta|object|ol|p|'
                  r'pre|script|small|span|strong|style|svg|table|td|th|tr|u|ul|video|audio|source|math|base|frame|frameset|template)\b[^>]*>'
                  r'|\bon[a-z]+\s*=|javascript:', re.I)


def sprachpaket_id(kennung: str) -> str:
    """Paket-Id eines Sprachpakets: sprache_<kennung>, z. B. sprache_fr, sprache_pt_br."""
    return 'sprache_' + kennung.lower().replace('-', '_')


def pruefe_sprachtext(text, wo: str) -> str | None:
    if not isinstance(text, str):
        return f'{wo}: kein Text'
    if len(text) > SPRACHTEXT_MAX:
        return f'{wo}: länger als {SPRACHTEXT_MAX} Zeichen'
    if STEUERZEICHEN.search(text):
        return f'{wo}: enthält Steuerzeichen'
    if HTML.search(text):
        return f'{wo}: enthält HTML – Sprachpakete enthalten nur Texte'
    return None


def pruefe_sprachpaket(ordner: Path, m: dict, pakete: Path | None = None) -> list[str]:
    """Paketart „Sprache“: Manifest, erlaubte Dateien, Texte, Beschriftungen der Standardpakete (gegen pakete/)."""
    fehler: list[str] = []
    s = m.get('sprache') if isinstance(m.get('sprache'), dict) else {}
    kennung = str(s.get('kennung', ''))
    if 'code' in m:
        fehler.append('manifest.yaml: ein Sprachpaket enthält keinen Code (code)')
    if m.get('inhalt'):
        fehler.append('manifest.yaml: inhalt bleibt bei einem Sprachpaket leer (inhalt: {})')
    if m.get('abhaengigkeiten') or m.get('ergaenzt'):
        fehler.append('manifest.yaml: ein Sprachpaket hängt von keinem Paket ab und ergänzt keins')
    ab = dms_untergrenze(str(m.get('dms', '')))
    if ab is None or ab < DMS_SPRACHPAKETE_AB:
        fehler.append('manifest.yaml: Sprachpakete kennt Ablago erst ab 0.203.0 – bitte dms: ">=0.203.0" angeben')
    if SPRACHKENNUNG.fullmatch(kennung) and ordner.name != 'vorlage' and m.get('id') != sprachpaket_id(kennung):
        fehler.append(f'manifest.yaml: ein Sprachpaket heißt {sprachpaket_id(kennung)} (sprache_<kennung>)')
    if 'kategorien' in m and 'sprachen' not in (m.get('kategorien') or []):
        fehler.append('manifest.yaml: kategorien eines Sprachpakets enthalten sprachen')
    if 'kuerzel' in m and kennung and str(m['kuerzel']) != kennung.split('-')[0].upper():
        fehler.append(f'manifest.yaml: kuerzel eines Sprachpakets ist die Sprachkennung in Großbuchstaben ({kennung.split("-")[0].upper()})')
    texte_gesamt = 0
    anzahl = 0
    for datei in sorted(p for p in ordner.rglob('*') if p.is_file()):
        rel = datei.relative_to(ordner).as_posix()
        if not SPRACHPAKET_DATEI.fullmatch(rel):
            fehler.append(f'{rel}: gehört nicht in ein Sprachpaket (nur texte/<bereich>.json, beschriftungen/<paket>.yaml, README, LICENSE, CHANGELOG, tests/)')
            continue
        if rel.startswith('texte/'):
            try:
                d = json.loads(datei.read_text(encoding='utf-8'))
            except Exception as e:  # noqa: BLE001
                fehler.append(f'{rel}: kein gültiges JSON ({e})')
                continue
            fehler += schema_fehler(inhalt_validator('sprachtexte'), d, rel)
            if isinstance(d, dict):
                for k, v in d.items():
                    if (f := pruefe_sprachtext(v, f'{rel}: „{k}“')):
                        fehler.append(f)
                    elif isinstance(v, str) and v.strip():
                        anzahl += 1
                        texte_gesamt += len(k.encode()) + len(v.encode())
        elif rel.startswith('beschriftungen/'):
            fehler += pruefe_sprachbeschriftung(datei, rel, pakete or WURZEL / 'pakete')
    if texte_gesamt > SPRACHTEXTE_MAX:
        fehler.append(f'texte/: zusammen größer als {SPRACHTEXTE_MAX // 1048576} MB')
    if not anzahl and not (ordner / 'beschriftungen').is_dir():
        fehler.append('texte/: ein Sprachpaket braucht Texte oder Beschriftungen')
    return fehler


def pruefe_sprachbeschriftung(datei: Path, rel: str, pakete: Path) -> list[str]:
    """beschriftungen/<paket>.yaml: Schema, kein HTML, und jeder Schlüssel gibt es im Paket der Registry."""
    fehler: list[str] = []
    b = lies_yaml(datei, fehler)
    if b is None:
        return fehler
    fehler += schema_fehler(inhalt_validator('sprachbeschriftung'), b, rel)
    if not isinstance(b, dict):
        return fehler
    pid = datei.stem
    ziel = pakete / pid / 'manifest.yaml'
    if not ziel.exists():
        return fehler + [f'{rel}: Paket „{pid}“ gibt es in der Registry nicht']
    zm = yaml.safe_load(ziel.read_text(encoding='utf-8')) or {}
    zi = zm.get('inhalt') or {}
    typen = {t['schluessel']: t for t in (yaml.safe_load((ziel.parent / zi['mappentypen']).read_text(encoding='utf-8')) or [] if zi.get('mappentypen') else []) if isinstance(t, dict)}
    sichten = {s['schluessel'] for s in (yaml.safe_load((ziel.parent / zi['sichten']).read_text(encoding='utf-8')) or [] if zi.get('sichten') else []) if isinstance(s, dict)}

    def texte(o, wo):
        if isinstance(o, dict):
            for k, v in o.items():
                texte(v, f'{wo}.{k}')
        elif isinstance(o, str) and (f := pruefe_sprachtext(o, wo)):
            fehler.append(f)
    texte(b, rel)
    for s, x in (b.get('mappentypen') or {}).items():
        t = typen.get(s)
        if not t:
            fehler.append(f'{rel}: Mappentyp „{s}“ gibt es in {pid} nicht')
            continue
        felder = {f.get('key'): f for f in t.get('felder', []) if isinstance(f, dict)}
        register = {r.get('key') for r in t.get('register', []) if isinstance(r, dict)}
        for k, f in ((x or {}).get('felder') or {}).items():
            if k not in felder:
                fehler.append(f'{rel}: {s}: Feld „{k}“ gibt es in {pid} nicht')
                continue
            for w in ((f or {}).get('optionen') or {}):
                if w not in (felder[k].get('optionen') or []):
                    fehler.append(f'{rel}: {s}.{k}: Option „{w}“ gibt es in {pid} nicht')
        for k in ((x or {}).get('register') or {}):
            if k not in register:
                fehler.append(f'{rel}: {s}: Register „{k}“ gibt es in {pid} nicht')
    for k in (b.get('sichten') or {}):
        if k not in sichten:
            fehler.append(f'{rel}: Ansicht „{k}“ gibt es in {pid} nicht')
    return fehler


# ---------- Paketsprache (Registry #157): gleiche Kennungen, Text-Vorlagen ----------

# Gleiche Kennung für gleiche Bedeutung über alle Mappentypen (REGELN.md, „Gleiche Kennungen“), damit Trefferlisten,
# Ansichten und die erweiterte Suche über mehrere Typen dieselben Spalten zeigen. Je Kennung: Feldart(en), Bedeutung
# und Schlüssel, die dasselbe meinen und künftig nicht mehr neu entstehen sollen.
KENNUNGEN = {
    'von': ({'referenz'}, 'Gegenseite, von der etwas kommt: Anbieter, Rechnungssteller, Verkäufer, Vermieter, Versicherer, Absender',
            {'absender', 'vertragspartner', 'anbieter', 'aussteller', 'rechnungssteller', 'verkaeufer', 'vermieter', 'versicherer', 'lieferant'}),
    'an': ({'referenz'}, 'wer es bekommt: Kunde, Rechnungsempfänger, Käufer, Mieter, Versicherungsnehmer, Empfänger',
           {'empfaenger', 'fuer', 'kunde', 'rechnungsempfaenger', 'kaeufer', 'versicherungsnehmer'}),
    'betrag': ({'betrag'}, 'Geldbetrag (bei Rechnungen brutto)', {'summe', 'preis', 'gesamtbetrag', 'bruttobetrag', 'betrag_brutto', 'betrag_eur'}),
    'datum': ({'datum'}, 'Datum des Schriftstücks', {'rechnungsdatum', 'belegdatum', 'dokumentdatum', 'ausstellungsdatum', 'briefdatum'}),
    'betrifft': ({'referenz'}, 'Gegenstand, um den es geht (Fahrzeug, Wohnung, Vertrag …)', {'bezug', 'gegenstand_verweis', 'betreff_verweis'}),
    'steuerjahr': ({'referenz'}, 'Verweis auf das Steuerjahr', {'steuer_jahr', 'veranlagungsjahr'}),
    'zustaendig': ({'referenz'}, 'Benutzer, der sich kümmert (dms:benutzer)', {'verantwortlich', 'zustaendigkeit', 'bearbeiter', 'kuemmert_sich'}),
    'verbleib_original': ({'referenz'}, 'wo das Original liegt (basis:ablageort)', {'original', 'verbleib', 'originale', 'ablageort_original'}),
    'person_verweis': ({'referenz'}, 'Person des Haushalts bzw. Betriebs (basis:person)', set()),
    'bezeichnung': ({'text'}, 'kurzer Name der Mappe („Handyvertrag Jonas“)', {'name_kurz', 'kurzname'}),
    'art': ({'auswahl', 'referenz'}, 'was es ist (Auswahl oder Verweis auf eine Art)', {'typ', 'kategorie', 'sorte'}),
    'beginn': ({'datum'}, 'Beginn eines Zeitraums', {'start', 'startdatum', 'von_datum', 'gueltig_ab'}),
    'ende': ({'datum'}, 'Ende eines Zeitraums', {'enddatum', 'bis_datum', 'gueltig_bis', 'ablauf'}),
    'kuendigen_bis': ({'datum'}, 'letzter Tag zum Kündigen (Frist)', {'kuendigung_bis', 'kuendigungsfrist_bis'}),
    'vertragsnummer': ({'text'}, 'Vertragsnummer der Gegenseite', {'vertrags_nr', 'vertragsnr'}),
    'zahlweise': ({'auswahl'}, 'monatlich, vierteljährlich, jährlich …', {'zahlungsweise', 'zahlungsrhythmus'}),
    'notiz': ({'langtext', 'formatiert'}, 'freie Bemerkungen', {'bemerkung', 'bemerkungen', 'anmerkung', 'anmerkungen', 'kommentar'}),
}
STATT = {alt: neu for neu, (_, _, alte) in KENNUNGEN.items() for alt in alte}
# Zeiträume heißen beginn/ende; von/an/bis bleiben den Parteien vorbehalten (von/an) bzw. sind keine eigene Kennung.
ZEITRAUM = {'von': 'beginn', 'bis': 'ende'}


def kennung_hinweise(typen: list, neu: set[tuple[str, str]] | None) -> list[str]:
    """Hinweise zu Kennungen (Registry #157): nur für neue Felder (neu = {(typ, feld)}, None = alle Felder)."""
    h: list[str] = []
    for t in typen:
        if not isinstance(t, dict):
            continue
        ts = str(t.get('schluessel', ''))
        for f in t.get('felder') or []:
            if not isinstance(f, dict) or not isinstance(f.get('key'), str):
                continue
            k, art = f['key'], f.get('typ')
            if neu is not None and (ts, k) not in neu:
                continue
            wo = f'mappentypen.{ts}.{k}'
            if k in STATT:
                h.append(f'{wo}: für „{KENNUNGEN[STATT[k]][1]}“ heißt die Kennung „{STATT[k]}“ (REGELN.md, „Gleiche Kennungen“)')
            elif k in ZEITRAUM and art == 'datum':
                h.append(f'{wo}: ein Zeitraum heißt „{ZEITRAUM[k]}“ – „von“ und „an“ sind die Parteien (REGELN.md, „Gleiche Kennungen“)')
            elif k in KENNUNGEN and art and art not in KENNUNGEN[k][0]:
                h.append(f'{wo}: „{k}“ bedeutet „{KENNUNGEN[k][1]}“ und ist {" oder ".join(sorted(KENNUNGEN[k][0]))} – '
                         f'hier {art}; bitte eine andere Kennung wählen (REGELN.md, „Gleiche Kennungen“)')
    return h


def neue_felder(ordner: Path, basis: str | None, typen: list, inhalt_pfad: str | None) -> set[tuple[str, str]] | None:
    """Felder, die es auf der Basis (z. B. origin/main) noch nicht gab; ohne Basis keine (leere Menge)."""
    if not basis:
        return set()
    alle = {(str(t.get('schluessel', '')), f['key']) for t in typen if isinstance(t, dict)
            for f in t.get('felder') or [] if isinstance(f, dict) and isinstance(f.get('key'), str)}
    if not inhalt_pfad:
        return alle
    rel = (ordner / inhalt_pfad).relative_to(WURZEL).as_posix()
    try:
        alt = yaml.safe_load(subprocess.run(['git', 'show', f'{basis}:{rel}'], cwd=WURZEL, capture_output=True, text=True, check=True).stdout) or []
    except (subprocess.CalledProcessError, yaml.YAMLError):
        return alle  # neues Paket bzw. neue Datei
    da = {(str(t.get('schluessel', '')), f.get('key')) for t in alt if isinstance(t, dict) for f in t.get('felder') or [] if isinstance(f, dict)}
    return alle - da


# Text-Vorlagen (Registry #157, Kern: DMS #1038/#1040): Markdown unter inhalt/vorlagen/, daraus macht Ablago ein PDF.
# Dieselben Regeln prüft Ablago beim Installieren, denn Pakete kommen auch als Datei.
VORLAGEN_ORDNER = 'inhalt/vorlagen'
VORLAGE_MAX = 256 * 1024  # je Vorlage; vorläufig, bis die Grenze des Kerns (grenzen.ts, DMS #1038) feststeht
VORLAGE_LIZENZEN = {'CC-BY-4.0': 'Attribution 4.0 International', 'CC0-1.0': 'CC0'}
_HTML = re.compile(r'<(?!https://[^\s<>]+>)[A-Za-z!/?]')
_BILD = re.compile(r'!\[[^\]]*\]')
_LINK = re.compile(r'\]\(\s*<?([^)\s>]*)')
_REFLINK = re.compile(r'^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(\s|$)', re.M)
_ROH = re.compile(r'(?<![<(\w])(?:https?|ftp|file|javascript|data):', re.I)
_PLATZHALTER = re.compile(r'\{([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*)\}')


def pruefe_vorlage_text(roh: bytes, wo: str, passwortfelder: set[str]) -> list[str]:
    """Eine Text-Vorlage: UTF-8, klein, kein HTML, keine Bilder, Links nur https:, keine Passwortfelder als Platzhalter."""
    if len(roh) > VORLAGE_MAX:
        return [f'{wo}: größer als {VORLAGE_MAX // 1024} KB']
    try:
        text = roh.decode('utf-8')
    except UnicodeDecodeError:
        return [f'{wo}: kein UTF-8-Text']
    fehler: list[str] = []
    if '\x00' in text:
        fehler.append(f'{wo}: enthält Nullzeichen – nur Text')
    if _HTML.search(text):
        fehler.append(f'{wo}: kein HTML in Vorlagen (auch keine Kommentare) – nur Markdown')
    if _BILD.search(text):
        fehler.append(f'{wo}: keine Bilder in Vorlagen – Briefkopf und Logo setzt Ablago')
    ziele = _LINK.findall(text) + [m.group(1) for m in _REFLINK.finditer(text)]
    for z in ziele:
        if z and not z.startswith('https://') and not z.startswith('{'):
            fehler.append(f'{wo}: Link „{z[:60]}“ – Links nur mit https://')
    ohne_https = re.sub(r'https://\S+', '', text)
    if _ROH.search(ohne_https):
        fehler.append(f'{wo}: Adressen nur mit https:// (kein http:, data:, javascript: …)')
    for p in _PLATZHALTER.findall(text):
        if set(p.split('.')) & passwortfelder:
            fehler.append(f'{wo}: Platzhalter {{{p}}} – Passwortfelder kommen nie in Vorlagen')
    return fehler


# Pfad einer Vorlage relativ zu inhalt/ – wie VORLAGE_DATEI in shared/src/vorgaben.ts.
VORLAGE_DATEI = re.compile(r'vorlagen/(?:[a-z0-9][a-z0-9_-]{0,59}/){0,2}[a-z0-9][a-z0-9_-]{0,79}\.md')


def pruefe_vorlagen(ordner: Path, typen: list) -> list[str]:
    """Alle Dateien unter inhalt/vorlagen/: nur .md (und eine LICENSE für eine eigene Lizenz der Vorlagentexte)."""
    wurzel = ordner / VORLAGEN_ORDNER
    if not wurzel.is_dir():
        return []
    passwort = {f['key'] for t in typen if isinstance(t, dict) for f in t.get('felder') or []
                if isinstance(f, dict) and f.get('typ') == 'passwort' and isinstance(f.get('key'), str)}
    fehler: list[str] = []
    for datei in sorted(p for p in wurzel.rglob('*') if p.is_file()):
        rel = datei.relative_to(ordner).as_posix()
        if datei.name == 'LICENSE' and datei.parent == wurzel:
            text = datei.read_text(encoding='utf-8', errors='replace')
            if not any(v.lower() in text.lower() for v in VORLAGE_LIZENZEN.values()):
                fehler.append(f'{rel}: eigene Lizenz der Vorlagentexte nur ' + ' oder '.join(VORLAGE_LIZENZEN) + ' (sonst gilt die Lizenz des Pakets)')
        elif not VORLAGE_DATEI.fullmatch(datei.relative_to(ordner / 'inhalt').as_posix()):
            fehler.append(f'{rel}: Vorlagen nur als Markdown (.md) unter inhalt/vorlagen/, höchstens zwei Ordner tief, '
                          'Namen aus Kleinbuchstaben, Ziffern, „-“ und „_“ (VORLAGE_DATEI in Ablago)')
        else:
            fehler += pruefe_vorlage_text(datei.read_bytes(), rel, passwort)
    return fehler


# ---------- Paketformat Etappe 15/16 (Registry #159, Entwurf): Bausteine aus DMS #995, #1030–#1038, #1050 ----------

# Mindestversion je Baustein, wie die Konstanten DMS_*_AB in Ablago (shared/src/*.ts), gemeldet von Entwicklung.
DMS_FELDARTEN_AB = (0, 227, 0)        # #1035 Zeitraum, Prozent, negative Beträge
DMS_ANZEIGEN_AB = (0, 228, 0)         # #1032/#1033 Merkmal „beruflich“, anzeigen: { modus, bedingungen }
DMS_MEHRERE_ZIELE_AB = (0, 230, 0)    # #1036 ziel als Liste, zielOptional, gleicherTyp, Operator zeigtAufTyp
DMS_BERECHNET_AB = (0, 231, 0)        # #1034 berechnet, Schnittstelle dms:hinweise
DMS_TABELLE_AB = (0, 232, 0)          # #1030 Feldart tabelle
DMS_ZEITPLAN_PAKET_AB = (0, 233, 0)   # #1082 Dann-Karte paket, Ereignis zeitplan.ausgefuehrt, eingeschaltet
DMS_VORBELEGEN_AB = (0, 234, 0)       # #1037 vorbelegen
DMS_TEILE_AB = (0, 235, 0)            # #1031 gehoertZu
DMS_VORGABEN_AB = (0, 236, 0)         # #1038 inhalt.vorgaben, Bedingung „zeigt auf die Vorgabe“
DMS_ARCHIV_PAKET_AB = (0, 237, 0)     # #1051 archiv am Mappentyp
DMS_ORGANISATION_AB = (0, 238, 0)     # #995 merkmal: eigeneOrganisation, schreibschutz, Bedingung eigeneOrganisation
DMS_ZUSAMMENGESETZT_AB = (0, 239, 0)  # #1050 Feldart zusammengesetzt
DMS_UMBAU_AB = (0, 243, 0)            # #1041 umbau im Manifest
DMS_UMBAU_ZUORDNUNG_AB = (0, 248, 0)  # #1125 setzen mit Zeitraum, Auswahl/Text → Verweis über den Titel
DMS_MAPPENAKTIONEN_AB = (0, 245, 0)   # #1039 mappenaktionen (oberste Ebene)
DMS_ANGEBOTE_AB = (0, 339, 0)         # #1724 code.angebote (Angebote beim Ausfüllen)
DMS_BENUTZEREINSTELLUNGEN_AB = (0, 355, 0)  # #2163–#2166 code.benutzereinstellungen, kalender.abgleich, kalender.aufraeumen
AKTION_RECHTE = ('lesen', 'dokument_hinzufuegen', 'aendern', 'mappen_anlegen', 'herausgeben')
KERN_DIALOGE = ('dms:vorlage', 'dms:belege-zip')
DMS_GEGENSEITE_AB = (0, 359, 0)          # dms#2654 gegenseite am Verweisfeld, {gegenseite} im Titel, Spalte _gegenseite
DMS_ABWEICHUNGEN_AB = (0, 359, 0)        # dms#2655 abweichungen am Feld
DMS_JE_FELD_AB = (0, 359, 0)             # dms#2652 je_feld an der Ansicht
DMS_BELEGE_ZIP_AB = (0, 355, 0)         # dms#2005 dialog dms:belege-zip und mappenaktionen[].beschriftungen
FELDART_AB = {'zeitraum': DMS_FELDARTEN_AB, 'prozent': DMS_FELDARTEN_AB, 'tabelle': DMS_TABELLE_AB,
              'zusammengesetzt': DMS_ZUSAMMENGESETZT_AB}
# Operatoren je Feldart in Bedingungen – wie OPERATOREN_JE_ART in shared/src/sichten.ts.
OPERATOREN_JE_ART = {
    'text': {'gleich', 'enthaelt', 'leer', 'nichtLeer'}, 'langtext': {'enthaelt', 'leer', 'nichtLeer'},
    'formatiert': {'enthaelt', 'leer', 'nichtLeer'},
    **{a: {'gleich', 'kleiner', 'groesser', 'zwischen', 'ausserhalb', 'leer', 'nichtLeer'} for a in ('zahl', 'betrag', 'prozent', 'zeitraum')},
    'datum': {'gleich', 'kleiner', 'groesser', 'zwischen', 'ausserhalb', 'imZeitraum', 'leer', 'nichtLeer'},
    'zeit': {'gleich', 'kleiner', 'groesser', 'zwischen', 'ausserhalb', 'imZeitraum'},
    'janein': {'ja', 'nein'}, 'auswahl': {'einerVon', 'leer', 'nichtLeer'},
    'referenz': {'zeigtAuf', 'zeigtAufTyp', 'leer', 'nichtLeer'}, 'person': {'zeigtAuf', 'leer'},
    'zusammengesetzt': {'gleich', 'enthaelt', 'leer', 'nichtLeer'},
}
ZEITRAUM_EINHEITEN = {'tage', 'wochen', 'monate', 'jahre'}
PLATZHALTER_VORLAGE = re.compile(r'\{([a-z_][a-z0-9_]*)')


def ist_zeitraum(w) -> bool:
    """{ anzahl, einheit } oder kurz nach ISO 8601 wie „P3M“ (beides nimmt Ablago an, DMS #1035)."""
    if isinstance(w, str):
        return re.fullmatch(r'P\d{1,4}[DWMY]', w) is not None
    return (isinstance(w, dict) and set(w) == {'anzahl', 'einheit'} and isinstance(w['anzahl'], int)
            and not isinstance(w['anzahl'], bool) and w['anzahl'] >= 0 and w['einheit'] in ZEITRAUM_EINHEITEN)


def alter_typ(paket: str, schluessel: str) -> dict | None:
    """Mappentyp eines Pakets der Registry, wie er zuletzt im Paket stand – heute oder in einer früheren Fassung (git).
    Für Umbau-Schritte (#1041): Die alten Feldkennungen müssen stimmen. None, wenn er sich nicht finden lässt."""
    def finde(typen) -> dict | None:
        for x in typen or []:
            if isinstance(x, dict) and x.get('schluessel') == schluessel:
                return x
        return None
    pfad = WURZEL / 'pakete' / paket / 'inhalt' / 'mappentypen.yaml'
    try:
        if pfad.exists() and (x := finde(yaml.safe_load(pfad.read_text(encoding='utf-8')))):
            return x
        rel = pfad.relative_to(WURZEL).as_posix()
        commits = subprocess.run(['git', 'log', '--format=%H', '-n', '50', '--', rel], cwd=WURZEL, capture_output=True,
                                 text=True, check=True).stdout.split()
        for c in commits:
            r = subprocess.run(['git', 'show', f'{c}:{rel}'], cwd=WURZEL, capture_output=True, text=True)
            if r.returncode == 0 and (x := finde(yaml.safe_load(r.stdout))):
                return x
    except (subprocess.CalledProcessError, yaml.YAMLError, OSError):
        return None
    return None


def installier_reihenfolge(eigene: dict, lokal) -> dict[str, set[str]]:
    """Wie Ablago neue Typen anlegt (server/src/pakete.ts, „Ziele zuerst“): immer den ersten vollständigen, sonst den ersten
    überhaupt – ohne die Verweisfelder auf eigene Typen, die es noch nicht gibt (die kommen im zweiten Durchgang).
    Ergebnis: je Typ die Felder, die im ersten Durchgang fehlen."""
    def ziele(t: dict) -> dict[str, set[str]]:
        aus: dict[str, set[str]] = {}
        for f in t.get('felder') or []:
            if not isinstance(f, dict):
                continue
            zs = f.get('ziel') if isinstance(f.get('ziel'), list) else [f.get('ziel')]
            if f.get('typ') == 'tabelle':
                zs = zs + [(f.get('quelle') or {}).get('typ')]
            for z in zs:
                s = lokal(str(z)) if z else None
                if s in eigene and s != t.get('schluessel'):
                    aus.setdefault(f.get('key'), set()).add(s)
        return aus

    def quellen(t: dict) -> set[str]:
        return {lokal(str(q.get('typ'))) for r in t.get('register') or [] if isinstance(r, dict) for q in r.get('quellen') or []
                if isinstance(q, dict) and lokal(str(q.get('typ'))) in eigene and lokal(str(q.get('typ'))) != t.get('schluessel')}

    def offen(s: str) -> tuple[set[str], bool]:
        return {k for k, zs in ziele(eigene[s]).items() if not zs <= angelegt}, bool(quellen(eigene[s]) - angelegt)
    angelegt: set[str] = set()
    rest = list(eigene)
    fehlt: dict[str, set[str]] = {}
    while rest:
        i = next((j for j, s in enumerate(rest) if not any(offen(s))), 0)
        s = rest.pop(i)
        fehlt[s] = offen(s)[0]
        angelegt.add(s)
    return fehlt


def pruefe_etappe15(ordner: Path, m: dict, typen: list, vorgaben: list, beispiele: list, abh: set) -> list[str]:
    """Neue Bausteine im Paketformat: Feldarten, mehrere Ziele, Anzeige-Bedingungen, berechnete Felder, Vorbelegen,
    Tabelle, gehoertZu, Merkmal „eigene Organisation“ und Vorgaben. Prüft, was im Paket selbst nachprüfbar ist."""
    fehler: list[str] = []
    pid = str(m.get('id'))
    eigene = {t.get('schluessel'): t for t in typen if isinstance(t, dict)}
    felder_je = {s: {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)} for s, t in eigene.items()}
    code = m.get('code') if isinstance(m.get('code'), dict) else {}
    rechte = code.get('rechte') if isinstance(code.get('rechte'), dict) else {}
    schreiben = set(rechte.get('schreiben') or [])
    eigene_vorgaben = {v.get('kennung'): v for v in vorgaben if isinstance(v, dict) and v.get('kennung')}
    # Welche Ablago-Version das Paket braucht: je Baustein die kleinste, die ihn kennt.
    brauche: dict[tuple, set[str]] = {}

    def braucht(ab: tuple, was: str):
        brauche.setdefault(ab, set()).add(was)
    if vorgaben:
        braucht(DMS_VORGABEN_AB, 'Vorgaben')

    def lokal(v: str) -> str | None:
        """Schlüssel eines eigenen Typs (ohne oder mit eigenem Präfix), sonst None."""
        if ':' not in v:
            return v
        p, k = v.split(':', 1)
        return k if p == pid else None

    def vorgabe_ok(v: str, wo: str):
        if ':' in v:
            p = v.split(':', 1)[0]
            if p != pid and p not in abh:
                fehler.append(f'{wo}: Vorgabe „{v}“ – das Paket „{p}“ muss unter abhaengigkeiten stehen')
            elif p == pid and v.split(':', 1)[1] not in eigene_vorgaben:
                fehler.append(f'{wo}: Vorgabe „{v}“ gibt es in diesem Paket nicht (inhalt.vorgaben)')
        elif v not in eigene_vorgaben:
            fehler.append(f'{wo}: Vorgabe „{v}“ gibt es in diesem Paket nicht (inhalt.vorgaben)')

    def bedingungen(regel, felder: dict, wo: str):
        """anzeigen: { modus, bedingungen } wie im Kern (shared/src/anzeige.ts)."""
        if regel is None:
            return
        if isinstance(regel, list):
            fehler.append(f'{wo}: anzeigen ist ein Objekt {{ modus, bedingungen }} (Ablago 0.228.0), keine Liste – bitte umstellen')
            return
        for b in (regel.get('bedingungen') or []) if isinstance(regel, dict) else []:
            if not isinstance(b, dict):
                continue
            art = b.get('art')
            if art == 'vorgabe':
                braucht(DMS_VORGABEN_AB, 'Bedingung vorgabe')
            elif art == 'eigeneOrganisation':
                braucht(DMS_ORGANISATION_AB, 'Bedingung eigeneOrganisation')
            else:
                braucht(DMS_ANZEIGEN_AB, 'Anzeigen, wenn …')
            if art == 'merkmal':
                continue
            k = (b.get('bedingung') or {}).get('feld') if art == 'feld' else b.get('feld')
            f = felder.get(k)
            if f is None:
                fehler.append(f'{wo}: anzeigen nennt „{k}“ – das Feld gibt es in diesem Mappentyp nicht')
                continue
            if art == 'feld':
                op = b['bedingung'].get('op')
                erlaubt = OPERATOREN_JE_ART.get(f.get('typ', 'text'))
                if erlaubt is not None and op not in erlaubt:
                    fehler.append(f'{wo}: anzeigen „{k}“ ({f.get("typ", "text")}) – Operator „{op}“ gibt es dafür nicht, möglich: {", ".join(sorted(erlaubt))}')
            elif f.get('typ') != 'referenz':
                fehler.append(f'{wo}: anzeigen „{k}“ – {art} geht nur bei Verweisfeldern')
            feste = [z for z in (f.get('ziel') if isinstance(f.get('ziel'), list) else [f.get('ziel')]) if z]
            optionale = list(f.get('zielOptional') or [])
            norm = lambda z: lokal(z) or z  # noqa: E731 – eigener Typ mit oder ohne Präfix gleich
            if art == 'verweistyp':
                if norm(str(b.get('typ'))) not in {norm(str(z)) for z in feste + optionale}:
                    fehler.append(f'{wo}: anzeigen „{k}“ – Typ „{b.get("typ")}“ ist kein Ziel dieses Verweisfelds')
                elif str(b.get('typ')) in optionale:
                    # Ablago löst „verweistyp“ beim Installieren fest auf – fehlt das andere Paket, bricht die Installation ab
                    # (gefunden mit Rechnungen 1.0.0 in Ablago 0.244.0). zeigtAufTyp lässt fehlende optionale Typen weg.
                    fehler.append(f'{wo}: anzeigen „{k}“ – „{b.get("typ")}“ ist ein optionales Ziel; bitte {{ art: feld, bedingung: '
                                  f'{{ feld: {k}, op: zeigtAufTyp, wert: {{ art: fest, wert: [{b.get("typ")}] }} }} }} – verweistyp bricht '
                                  'die Installation ab, wenn das Paket fehlt')
            if art == 'feld' and b['bedingung'].get('op') == 'zeigtAufTyp':
                braucht(DMS_MEHRERE_ZIELE_AB, 'zeigtAufTyp')
                werte = ((b['bedingung'].get('wert') or {}).get('wert')) or []
                for w in werte if isinstance(werte, list) else [werte]:
                    if norm(str(w)) not in {norm(str(z)) for z in feste + optionale}:
                        fehler.append(f'{wo}: anzeigen „{k}“ – zeigtAufTyp „{w}“ ist kein Ziel dieses Verweisfelds')
            # Reihenfolge (gefunden mit Verträge 1.0.0 in Ablago 0.244.0): Ablago legt Verweise auf eigene Typen, die erst
            # später entstehen, im zweiten Durchgang an – eine Anzeige-Bedingung auf so ein Feld scheitert im ersten.
            if k in erst_spaeter.get(typ_jetzt[0], set()):
                fehler.append(f'{wo}: anzeigen „{k}“ – Ablago legt das Verweisfeld beim Installieren erst im zweiten Durchgang an, die '
                              f'Bedingung scheitert dann. Bitte das Ziel in mappentypen.yaml vor „{typ_jetzt[0]}“ stellen (oder den Kreis lösen)')
            for v in b.get('vorgabe') or []:
                vorgabe_ok(v, wo)

    erst_spaeter = installier_reihenfolge(eigene, lokal)
    typ_jetzt = ['']
    for s, t in eigene.items():
        typ_jetzt[0] = s
        felder = felder_je[s]
        merkmale = 0
        for k, f in felder.items():
            wo = f'mappentypen/{s}/{k}'
            art = f.get('typ')
            if art in FELDART_AB:
                braucht(FELDART_AB[art], f'Feldart {art}')
            if 'negativ' in f:
                braucht(DMS_FELDARTEN_AB, 'negative Beträge')
            for x, ab in (('berechnet', DMS_BERECHNET_AB), ('schreibschutz', DMS_ORGANISATION_AB), ('merkmal', DMS_ORGANISATION_AB),
                          ('vorbelegen', DMS_VORBELEGEN_AB), ('gleicherTyp', DMS_MEHRERE_ZIELE_AB), ('zielOptional', DMS_MEHRERE_ZIELE_AB)):
                if x in f:
                    braucht(ab, x)
            if isinstance(f.get('ziel'), list):
                braucht(DMS_MEHRERE_ZIELE_AB, 'mehrere Ziele')
            if f.get('merkmal') is not None and (f.get('merkmal') != 'eigeneOrganisation' or art != 'janein'):
                fehler.append(f'{wo}: merkmal gibt es nur als eigeneOrganisation an einem Ja/Nein-Feld (DMS #995)')
            if f.get('schreibschutz') is not None and (f.get('schreibschutz') != 'verwaltung' or art in ('passwort', 'tabelle')):
                fehler.append(f'{wo}: schreibschutz gibt es nur als verwaltung, nicht an Passwort- und Tabellenfeldern (DMS #995)')
            if f.get('berechnet') and art == 'passwort':
                fehler.append(f'{wo}: ein Passwortfeld ist nie berechnet')
            if art == 'zusammengesetzt':
                for x in ('pflicht', 'berechnet', 'standard'):
                    if f.get(x) not in (None, False):
                        fehler.append(f'{wo}: ein zusammengesetztes Feld hat kein {x} – Ablago setzt den Wert selbst (DMS #1050)')
                if not f.get('vorlage') or len(str(f.get('vorlage'))) > 300:
                    fehler.append(f'{wo}: zusammengesetzt braucht vorlage (höchstens 300 Zeichen)')
            elif 'vorlage' in f:
                fehler.append(f'{wo}: vorlage gibt es nur bei typ: zusammengesetzt')
            for z in f.get('zielOptional') or []:
                if isinstance(z, str) and (':' not in z or z.split(':', 1)[0] in (pid, 'dms')):
                    fehler.append(f'{wo}: zielOptional „{z}“ – nur Typen anderer Pakete (paket:typ); eigene und abhängige gehören in ziel')
            if f.get('gegenseite') is not None:
                braucht(DMS_GEGENSEITE_AB, 'gegenseite')
                ziel_f = felder.get(f['gegenseite'])
                if art != 'referenz' or f['gegenseite'] == k or ziel_f is None or ziel_f.get('typ') != 'referenz':
                    fehler.append(f'{wo}: gegenseite nennt das Verweisfeld mit dem Empfänger und steht am Verweisfeld mit dem Aussteller (DMS #2654)')
                if [x for x, g in felder.items() if x != k and g.get('gegenseite')]:
                    fehler.append(f'{wo}: gegenseite steht je Mappentyp an höchstens einem Feld (DMS #2654)')
                if 'gegenseite' in felder:
                    fehler.append(f'mappentypen/{s}: ein Feld mit der Kennung gegenseite geht nicht neben der Angabe gegenseite (DMS #2654)')
            for i, a in enumerate(f.get('abweichungen') or []):
                braucht(DMS_ABWEICHUNGEN_AB, 'abweichungen')
                if not isinstance(a, dict):
                    continue
                wo_a = f'{wo}/abweichungen[{i + 1}]'
                if not (a.get('wenn') or {}).get('bedingungen'):
                    fehler.append(f'{wo_a}: wenn braucht mindestens eine Bedingung (DMS #2655)')
                bedingungen(a.get('wenn'), felder, wo_a)
                en = (a.get('beschriftungen') or {}).get('en') or {}
                for x in ('label', 'hilfe'):
                    if a.get(x) and not en.get(x):
                        fehler.append(f'{wo_a}: {x} fehlt auf Englisch (beschriftungen.en.{x})')
            if f.get('gleicherTyp') and not (f.get('mehrfach') and (isinstance(f.get('ziel'), list) or f.get('zielOptional'))):
                fehler.append(f'{wo}: gleicherTyp nur mit mehrfach: true und mehreren Zielen')
            if f.get('merkmal'):
                merkmale += 1
            if f.get('berechnet'):
                if not code:
                    fehler.append(f'{wo}: berechnet – nur ein Paket mit Code berechnet Felder (DMS #1034)')
                elif not ({s, f'{pid}:{s}'} & schreiben):
                    fehler.append(f'{wo}: berechnet – das Paket braucht code.rechte.schreiben auf „{s}“')
                if f.get('pflicht'):
                    fehler.append(f'{wo}: ein berechnetes Feld ist nie Pflicht')
            if art == 'tabelle':
                q = f.get('quelle') or {}
                qs = lokal(str(q.get('typ', '')))
                if qs is not None:
                    qf = felder_je.get(qs, {}).get(q.get('feld')) if qs in eigene else None
                    if qs not in eigene:
                        fehler.append(f'{wo}: quelle.typ „{q.get("typ")}“ gibt es in diesem Paket nicht')
                    elif qf is None or qf.get('typ') != 'referenz' or s not in [lokal(z) for z in (qf.get('ziel') if isinstance(qf.get('ziel'), list) else [qf.get('ziel')]) if isinstance(z, str)]:
                        fehler.append(f'{wo}: quelle.feld „{q.get("feld")}“ muss in „{qs}“ ein Verweis auf „{s}“ sein')
                for x in ('pflicht', 'eindeutig', 'standard', 'berechnet'):
                    if x in f:
                        fehler.append(f'{wo}: eine Tabelle hat keinen eigenen Wert – {x} geht nicht')
                if len(str(q.get('neu', ''))) > 40:
                    fehler.append(f'{wo}: quelle.neu höchstens 40 Zeichen')
                if str(q.get('typ', '')).startswith('dms:'):
                    fehler.append(f'{wo}: quelle.typ nie dms:')
            if art == 'zusammengesetzt':
                for p in PLATZHALTER_VORLAGE.findall(str(f.get('vorlage', ''))):
                    if p not in felder or p == k:
                        fehler.append(f'{wo}: vorlage nennt „{p}“ – das muss ein anderes Feld dieses Mappentyps sein')
                    elif felder[p].get('typ') in ('passwort', 'tabelle', 'zusammengesetzt'):
                        fehler.append(f'{wo}: vorlage nennt „{p}“ – {felder[p].get("typ")} geht nicht als Platzhalter')
            for v in f.get('vorbelegen') or []:
                if isinstance(v, dict):
                    if v.get('nach') not in felder or v.get('nach') == k:
                        fehler.append(f'{wo}: vorbelegen nach „{v.get("nach")}“ – das muss ein anderes Feld dieses Mappentyps sein')
                    # Wie im Kern (DMS #1036, #1904): Ein Paar gilt für jede gewählte Mappe, deren Typ das Feld hat;
                    # Typen ohne das Feld übergehen es. Fehler nur, wenn es kein Ziel hat – Ziele aus anderen Paketen
                    # (auch zielOptional) prüft hier niemand, sie zählen als „hat es vielleicht“.
                    ziele = f.get('ziel') if isinstance(f.get('ziel'), list) else [f.get('ziel')]
                    ziele = [z for z in ziele + list(f.get('zielOptional') or []) if isinstance(z, str)]
                    eigen = [lokal(z) for z in ziele if lokal(z) in eigene]
                    fremd = len(eigen) < len(ziele)
                    if eigen and not fremd and not any(v.get('von') in felder_je[zs] for zs in eigen):
                        fehler.append(f'{wo}: vorbelegen von „{v.get("von")}“ – das Feld gibt es in '
                                      + ', '.join(f'„{zs}“' for zs in eigen) + ' nicht')
            if art == 'zeitraum' and 'standard' in f and not ist_zeitraum(f['standard']):
                fehler.append(f'{wo}: standard eines Zeitraums ist {{ anzahl, einheit }} (tage, wochen, monate, jahre) oder kurz wie „P3M“')
            bedingungen(f.get('anzeigen'), felder, wo)
            if 'anzeigenWenn' in f:
                fehler.append(f'{wo}: anzeigenWenn heißt in Ablago anzeigen: {{ modus, bedingungen }} (0.228.0) – bitte umstellen')
        if merkmale > 1:
            fehler.append(f'mappentypen/{s}: höchstens ein Feld mit merkmal')
        for reg in t.get('register') or []:
            if isinstance(reg, dict):
                ks = set(reg.get('felder') or [])
                for a in reg.get('abschnitte') or []:
                    if isinstance(a, dict):
                        if a.get('vor') not in ks:
                            fehler.append(f'mappentypen/{s}/register/{reg.get("key")}: Abschnitt vor „{a.get("vor")}“ – das Feld liegt nicht auf diesem Register')
                        bedingungen(a.get('anzeigen'), felder, f'mappentypen/{s}/register/{reg.get("key")}')
                        if 'anzeigenWenn' in a:
                            fehler.append(f'mappentypen/{s}/register/{reg.get("key")}: anzeigenWenn heißt in Ablago anzeigen: {{ modus, bedingungen }} – bitte umstellen')
        gz = t.get('gehoertZu')
        if gz is not None:
            braucht(DMS_TEILE_AB, 'gehoertZu')
            g = felder.get(gz)
            if (g is None or g.get('typ') != 'referenz' or g.get('mehrfach') or not g.get('pflicht') or isinstance(g.get('ziel'), list)
                    or g.get('zielOptional') or g.get('anzeigen')):
                fehler.append(f'mappentypen/{s}: gehoertZu „{gz}“ muss ein Verweisfeld mit genau einem Zieltyp sein – eine Mappe, pflicht: true, '
                              'ohne zielOptional und ohne anzeigen (DMS #1031)')
            elif (lokal(str(g.get('ziel'))) in eigene) and eigene[lokal(str(g.get('ziel')))].get('gehoertZu'):
                fehler.append(f'mappentypen/{s}: gehoertZu „{gz}“ zeigt auf einen Typ, der selbst Teil einer anderen Mappe ist – keine Ketten')

    # Vorgaben (DMS #1038) – wie shared/src/vorgaben.ts: höchstens 200, je Vorgabe höchstens 20 Vorlagen (Schema)
    if len(vorgaben) > 200:
        fehler.append(f'vorgaben: {len(vorgaben)} Einträge – höchstens 200 (VORGABEN_MAX)')
    gesehen: set[str] = set()
    for i, v in enumerate(vorgaben):
        if not isinstance(v, dict):
            continue
        wo = f'vorgaben[{i}]' + (f' ({v["kennung"]})' if v.get('kennung') else '')
        if v.get('kennung'):
            if v['kennung'] in gesehen:
                fehler.append(f'{wo}: Kennung doppelt')
            gesehen.add(v['kennung'])
        if 'ergaenzt' in v:
            if ':' not in str(v['ergaenzt']) or str(v['ergaenzt']).split(':', 1)[0] == pid:
                fehler.append(f'{wo}: ergaenzt nennt die Vorgabe eines anderen Pakets (paket:kennung) – eigene Vorgaben bekommen ihre Vorlagen direkt')
            else:
                vorgabe_ok(str(v['ergaenzt']), wo)
        typ = str(v.get('typ', ''))
        ts = lokal(typ) if typ else None
        if typ and ts is None and typ.split(':', 1)[0] not in abh:
            fehler.append(f'{wo}: Typ „{typ}“ – das Paket „{typ.split(":", 1)[0]}“ muss unter abhaengigkeiten stehen')
        if ts is not None and typ and ts not in eigene:
            fehler.append(f'{wo}: Mappentyp „{typ}“ gibt es in diesem Paket nicht')
        tf = felder_je.get(ts) if ts in eigene else None
        for k, w in (v.get('werte') or {}).items():
            if tf is not None and k not in tf:
                fehler.append(f'{wo}: Feld „{k}“ gibt es in „{ts}“ nicht')
            elif tf is not None:
                ft = tf[k].get('typ')
                if ft == 'zeitraum' and not ist_zeitraum(w):
                    fehler.append(f'{wo}: „{k}“ ist ein Zeitraum {{ anzahl, einheit }}')
                if ft in ('passwort', 'tabelle', 'zusammengesetzt') or tf[k].get('berechnet'):
                    fehler.append(f'{wo}: „{k}“ ({ft}{", berechnet" if tf[k].get("berechnet") else ""}) bekommt keinen Wert aus einer Vorgabe')
            if isinstance(w, dict) and 'vorgabe' in w:
                vorgabe_ok(str(w['vorgabe']), wo)
        regs = {r.get('key'): r for r in (eigene[ts].get('register') or []) if isinstance(r, dict)} if ts in eigene else None
        for d in v.get('vorlagen') or []:
            if not isinstance(d, dict):
                continue
            pfad = ordner / 'inhalt' / str(d.get('datei', ''))
            if not pfad.is_file():
                fehler.append(f'{wo}: Datei inhalt/{d.get("datei")} fehlt')
            if regs is not None and d.get('register') and (d['register'] not in regs or regs[d['register']].get('art') != 'dokumente'):
                fehler.append(f'{wo}: register „{d["register"]}“ ist kein Dokumentenregister von „{ts}“')
    for b in beispiele:
        for k, w in ((b.get('werte') or {}).items() if isinstance(b, dict) else []):
            if isinstance(w, dict) and 'vorgabe' in w:
                braucht(DMS_VORGABEN_AB, 'Vorgaben')
                vorgabe_ok(str(w['vorgabe']), f'beispiele ({b.get("typ")}.{k})')

    # Aktionen im Menü „Mappe“ (#1039) – wie server/src/paketaktionen/manifest.ts.
    aktionen = m.get('mappenaktionen')
    if aktionen is not None:
        braucht(DMS_MAPPENAKTIONEN_AB, 'mappenaktionen')
    lesen = set(rechte.get('lesen') or [])
    gesehen_aktion: set = set()
    for i, a in enumerate(aktionen if isinstance(aktionen, list) else []):
        wo = f'manifest.yaml: mappenaktionen[{i + 1}]'
        if not isinstance(a, dict):
            continue
        s = str(a.get('schluessel', ''))
        if s in gesehen_aktion:
            fehler.append(f'{wo}: Schlüssel „{s}“ doppelt')
        gesehen_aktion.add(s)
        aktion_rechte = [str(x) for x in a.get('rechte') or []]
        anlegen = [str(x) for x in a.get('anlegen') or []]
        if 'mappen_anlegen' in aktion_rechte and not anlegen:
            fehler.append(f'{wo}: mappen_anlegen braucht anlegen (Mappentypen, die die Aktion anlegt)')
        if anlegen and 'mappen_anlegen' not in aktion_rechte:
            fehler.append(f'{wo}: anlegen gibt es nur mit dem Recht mappen_anlegen')
        dialog = a.get('dialog')
        if dialog is None and not code:
            fehler.append(f'{wo}: Ohne Code (code:) geht nur eine Aktion mit dialog ({", ".join(KERN_DIALOGE)})')
        if dialog is not None and dialog not in KERN_DIALOGE:
            fehler.append(f'{wo}: dialog „{dialog}“ gibt es nicht (möglich: {", ".join(KERN_DIALOGE)})')
        elif dialog == 'dms:vorlage' and ('dokument_hinzufuegen' not in aktion_rechte or any(r not in ('dokument_hinzufuegen', 'herausgeben') for r in aktion_rechte)):
            fehler.append(f'{wo}: dialog dms:vorlage braucht das Recht dokument_hinzufuegen (dazu höchstens herausgeben)')
        elif dialog == 'dms:belege-zip':
            braucht(DMS_BELEGE_ZIP_AB, 'dialog dms:belege-zip')
            if 'herausgeben' not in aktion_rechte or any(r not in ('herausgeben', 'lesen') for r in aktion_rechte):
                fehler.append(f'{wo}: dialog dms:belege-zip braucht das Recht herausgeben (dazu höchstens lesen)')
        if a.get('beschriftungen') is not None:
            braucht(DMS_BELEGE_ZIP_AB, 'mappenaktionen mit beschriftungen')
        for v in [str(x) for x in a.get('mappentypen') or []] + anlegen:
            p, k = (v.split(':', 1) if ':' in v else (pid, v))
            if p == pid and k not in eigene:
                fehler.append(f'{wo}: Mappentyp „{v}“ gibt es in diesem Paket nicht')
            elif p != pid and p not in abh:
                fehler.append(f'{wo}: Mappentyp „{v}“ – das Paket „{p}“ muss unter abhaengigkeiten stehen')
        # Ablago gibt dem Paket die Werte der Mappe – mit Code muss es die Mappentypen lesen dürfen.
        for v in [str(x) for x in a.get('mappentypen') or []] if code else []:
            k = v.split(':', 1)[1] if v.startswith(f'{pid}:') else v
            if '*' not in lesen and v not in lesen and k not in lesen:
                fehler.append(f'{wo}: code.rechte.lesen nennt „{v}“ nicht – Ablago gibt der Aktion die Werte der Mappe')
        for r in aktion_rechte:
            if r in ('aendern', 'dokument_hinzufuegen') and dialog is None and code:
                schreiben = set(rechte.get('schreiben') or [])
                for v in [str(x) for x in a.get('mappentypen') or []]:
                    k = v.split(':', 1)[1] if v.startswith(f'{pid}:') else v
                    if '*' not in schreiben and v not in schreiben and k not in schreiben:
                        fehler.append(f'{wo}: Recht {r} – code.rechte.schreiben nennt „{v}“ nicht (das Paket bräuchte es an der Mappe)')
        b = a.get('bedingung')
        if isinstance(b, dict):
            regel = b.get('bedingungen') or []
            if any(isinstance(x, dict) and (x.get('art') == 'verweistyp' or (x.get('art') == 'feld' and (x.get('bedingung') or {}).get('op') == 'zeigtAuf'))
                   for x in regel):
                fehler.append(f'{wo}: bedingung – nur Feldwerte und Merkmale, keine Verweise auf bestimmte Mappen oder Typen')
            for v in [str(x) for x in a.get('mappentypen') or []]:
                k = v.split(':', 1)[1] if v.startswith(f'{pid}:') else (v if ':' not in v else None)
                if k in felder_je:
                    typ_jetzt[0] = k
                    bedingungen(b, felder_je[k], f'{wo}: bedingung ({v})')

    # Angebote beim Ausfüllen (#1724) – wie liesAngebote in shared/src/angebote.ts: Ablago ruft das Paket mit dem Code
    # und dem Schema des Mappentyps, also braucht es Lesen an den Mappentypen; das Muster muss ein regulärer Ausdruck sein.
    angebote = code.get('angebote')
    if angebote is not None:
        braucht(DMS_ANGEBOTE_AB, 'code.angebote')
    gesehen_angebot: set = set()
    for i, a in enumerate(angebote if isinstance(angebote, list) else []):
        wo = f'manifest.yaml: code.angebote[{i + 1}]'
        if not isinstance(a, dict):
            continue
        s = str(a.get('schluessel', ''))
        if s in gesehen_angebot:
            fehler.append(f'{wo}: Schlüssel „{s}“ doppelt')
        gesehen_angebot.add(s)
        muster = (a.get('code') or {}).get('muster') if isinstance(a.get('code'), dict) else None
        if isinstance(muster, str):
            try:
                re.compile(muster)
            except re.error as x:
                fehler.append(f'{wo}: code.muster ist kein gültiger regulärer Ausdruck ({x})')
        for v in [str(x) for x in a.get('mappentypen') or []]:
            p, k = (v.split(':', 1) if ':' in v else (pid, v))
            if p == 'dms':
                fehler.append(f'{wo}: Mappentyp „{v}“ – Angebote gibt es nicht an Typen von Ablago')
            elif p == pid and k not in eigene:
                fehler.append(f'{wo}: Mappentyp „{v}“ gibt es in diesem Paket nicht')
            elif p != pid and p not in abh:
                fehler.append(f'{wo}: Mappentyp „{v}“ – das Paket „{p}“ muss unter abhaengigkeiten stehen')
            if '*' not in lesen and v not in lesen and k not in lesen:
                fehler.append(f'{wo}: code.rechte.lesen nennt „{v}“ nicht – Ablago ruft das Angebot für diesen Mappentyp')

    # Umbau (#1041): Mappen eines alten Typs ziehen in einen Typ dieses Pakets oder einer Abhängigkeit.
    umbau = m.get('umbau')
    if umbau is not None:
        braucht(DMS_UMBAU_AB, 'Umbau')
    for i, s in enumerate(umbau if isinstance(umbau, list) else []):
        wo = f'manifest.yaml: umbau[{i + 1}]'
        if not isinstance(s, dict):
            continue
        von, nach = str(s.get('von', '')), str(s.get('nach', ''))
        vp, vk = (von.split(':', 1) if ':' in von else (pid, von))
        np_, nk = (nach.split(':', 1) if ':' in nach else (pid, nach))
        if (vp, vk) == (np_, nk):
            fehler.append(f'{wo}: von und nach sind derselbe Typ')
            continue
        if 'dms' in (vp, np_):
            fehler.append(f'{wo}: Mappentypen von Ablago (dms:…) baut kein Paket um')
            continue
        if vp == pid and vk in eigene:
            fehler.append(f'{wo}: „{von}“ bringt das Paket noch mit – ein Umbau gibt einen Typ ab, den es nicht mehr gibt')
        if np_ != pid and np_ not in abh:
            fehler.append(f'{wo}: Ziel „{nach}“ – das Paket „{np_}“ muss unter abhaengigkeiten stehen')
        if [x for x in umbau[:i] if isinstance(x, dict) and str(x.get('von', '')) == von]:
            fehler.append(f'{wo}: „{von}“ steht zweimal unter umbau')
        ziel = felder_je.get(nk) if np_ == pid else None
        if np_ == pid and nk not in eigene:
            fehler.append(f'{wo}: Zieltyp „{nach}“ gibt es in diesem Paket nicht')
        alt_typ = alter_typ(vp, vk)
        alt_felder = {f.get('key'): f for f in (alt_typ or {}).get('felder') or [] if isinstance(f, dict)}
        for a, n in (s.get('felder') or {}).items():
            if alt_typ is not None and a not in alt_felder:
                fehler.append(f'{wo}: Feld „{a}“ gibt es im alten Typ „{von}“ nicht')
            if ziel is not None and n not in ziel:
                fehler.append(f'{wo}: Feld „{n}“ gibt es im Zieltyp „{nach}“ nicht')
            elif ziel is not None and ziel[n].get('berechnet'):
                fehler.append(f'{wo}: „{n}“ ist berechnet – dorthin zieht kein Wert')
        for k, w in (s.get('setzen') or {}).items():
            f = ziel.get(k) if ziel is not None else None
            if ziel is not None and f is None:
                fehler.append(f'{wo}: setzen „{k}“ – das Feld gibt es im Zieltyp „{nach}“ nicht')
                continue
            if isinstance(w, dict) and 'vorgabe' in w:
                vorgabe_ok(str(w['vorgabe']), f'{wo}: setzen „{k}“')
                continue
            ft = f.get('typ') if f else None
            if ft == 'zeitraum' and not f.get('berechnet'):
                # #1125: Zeitraum als { anzahl, einheit } oder Text („P3M“, „3 Monate“), ab Ablago 0.248.0.
                braucht(DMS_UMBAU_ZUORDNUNG_AB, f'Umbau: setzen „{k}“ mit Zeitraum')
                if not (ist_zeitraum(w) or (isinstance(w, str) and re.fullmatch(r'\d{1,4} ?(tage?|wochen?|monate?|jahre?)', w.strip(), re.I))):
                    fehler.append(f'{wo}: setzen „{k}“ (zeitraum) – als {{ anzahl, einheit }}, „P3M“ oder „3 Monate“')
                continue
            if f and (f.get('berechnet') or ft in ('zeitraum', 'betrag', 'referenz', 'tabelle', 'zusammengesetzt', 'passwort')):
                fehler.append(f'{wo}: setzen „{k}“ ({ft}) – setzen schreibt Text, Zahl, Ja/Nein oder Liste so, wie sie sind')
            elif f and ft == 'auswahl' and f.get('optionen') and any(x not in f['optionen'] for x in (w if isinstance(w, list) else [w])):
                fehler.append(f'{wo}: setzen „{k}“ – „{w}“ ist keine Option des Felds')
        for a, n in (s.get('register') or {}).items():
            regs = {r.get('key'): r for r in (eigene[nk].get('register') or []) if isinstance(r, dict)} if np_ == pid and nk in eigene else None
            if regs is not None and (n not in regs or regs[n].get('art') != 'dokumente'):
                fehler.append(f'{wo}: register „{n}“ ist kein Dokumentenregister von „{nach}“')

    if code:
        if 'dms:hinweise' in ((rechte.get('schnittstellen') or [])):
            braucht(DMS_BERECHNET_AB, 'dms:hinweise')
        if 'zeitplan.ausgefuehrt' in (code.get('ereignisse') or []):
            braucht(DMS_ZEITPLAN_PAKET_AB, 'zeitplan.ausgefuehrt')
    if brauche:
        ab_paket = dms_untergrenze(str(m.get('dms', '')))
        noetig = max(brauche)
        if ab_paket is None or ab_paket < noetig:
            v = '.'.join(map(str, noetig))
            fehler.append(f'{", ".join(sorted(brauche[noetig]))} kennt Ablago erst ab {v} – bitte dms: ">={v}" angeben')
    return fehler


def pruefe_etappe16(m: dict, typen: list) -> list[str]:
    """Bausteine aus Etappe 16 (Registry #166), soweit im Paket nachprüfbar: Archivmodus eines Mappentyps (DMS #1051, ab
    0.237.0) und Versionen am Dokumentenregister. Einrichtung und Nachweise lesen prüft pruefe_code (ab 0.287.0, ohne Netz).
    Rechte am Mappentyp gibt es im Paketformat nicht – die stellt der Admin nach der Installation ein."""
    fehler: list[str] = []
    archiv = False
    for t in typen:
        if not isinstance(t, dict):
            continue
        s = t.get('schluessel')
        felder = {f.get('key'): f for f in t.get('felder') or [] if isinstance(f, dict)}
        if 'rechte' in t:
            fehler.append(f'mappentypen/{s}: rechte am Mappentyp übernimmt Ablago aus Paketen nicht – im README sagen, wie der Admin sie einstellt')
        a = t.get('archiv')
        if isinstance(a, dict):
            archiv = True
            st = a.get('stichtag')
            if st is not None and (felder.get(st) or {}).get('typ') != 'datum':
                fehler.append(f'mappentypen/{s}: archiv.stichtag „{st}“ muss ein Datumsfeld dieses Typs sein')
            if 'leererStichtag' in a and st is None:
                fehler.append(f'mappentypen/{s}: archiv.leererStichtag nur mit archiv.stichtag')
            if isinstance(a.get('jahreBeruflich'), int) and isinstance(a.get('jahre'), int) and a['jahreBeruflich'] < a['jahre']:
                fehler.append(f'mappentypen/{s}: archiv.jahreBeruflich kürzer als jahre – beruflich gilt meist länger')
        for reg in t.get('register') or []:
            if isinstance(reg, dict) and reg.get('versionierung') and reg.get('art') != 'dokumente':
                fehler.append(f'mappentypen/{s}/register/{reg.get("key")}: versionierung nur bei Dokumentenregistern')
    ab = dms_untergrenze(str(m.get('dms', '')))
    if archiv and (ab is None or ab < DMS_ARCHIV_PAKET_AB):
        fehler.append('archiv am Mappentyp kennt Ablago erst ab 0.237.0 – bitte dms: ">=0.237.0" angeben')
    return fehler

# Systemwerte in Bedingungen von Ansichten – wie SYSTEMFELDER in shared/src/sichten/felder.ts.
SYSTEMFELDER_ART = {'_erstellt': 'zeit', '_geaendert': 'zeit', '_erstelltVon': 'person', '_geaendertVon': 'person'}


def pruefe_sicht_bedingungen(s: dict, typen: dict) -> list[str]:
    """Bedingungen einer Ansicht (#407): Das Feld gibt es in jedem Mappentyp, und der Vergleich passt zur Feldart – sonst
    lässt Ablago die Bedingung weg, und die Ansicht zeigt alles. `typen`: Schlüssel → Mappentyp dieses Pakets; Typen
    anderer Pakete prüft Ablago."""
    fehler: list[str] = []
    for b in s.get('bedingungen') or []:
        if not isinstance(b, dict):
            continue
        feld, op = b.get('feld'), b.get('operator')
        wo = f'sichten/{s.get("schluessel")}: Bedingung „{feld}“'
        if feld in SYSTEMFELDER_ART:
            arten = {SYSTEMFELDER_ART[feld]}
        else:
            arten = set()
            for k in s.get('typen') or []:
                if k not in typen:
                    continue
                f = next((x for x in typen[k].get('felder') or [] if isinstance(x, dict) and x.get('key') == feld), None)
                if f is None:
                    fehler.append(f'{wo} – das Feld gibt es im Mappentyp „{k}“ nicht')
                else:
                    arten.add(f.get('typ'))
        for art in sorted(str(a) for a in arten):
            moeglich = OPERATOREN_JE_ART.get(art, set())
            if op not in moeglich:
                fehler.append(f'{wo} – „{op}“ passt nicht zur Feldart „{art}“ (möglich: {", ".join(sorted(moeglich)) or "keiner"})')
    return fehler


def pruefe_sicht_eltern(s: dict, sichten: set, abh: set, ordner: Path, dms: str) -> list[str]:
    """Elternsicht und Ordner (DMS #1517, #1518): `eltern` ist eine Ansicht dieses Pakets oder `paket:kennung` einer
    Ansicht aus einer Abhängigkeit; eine Ansicht ohne `typen` ist ein Ordner. Beides ab Ablago 0.341.0."""
    fehler: list[str] = []
    wo = f'sichten/{s.get("schluessel")}'
    eltern = s.get('eltern')
    ab = dms_untergrenze(dms)
    neu = ab is not None and ab >= DMS_ORDNER_AB
    if isinstance(eltern, str) and ':' in eltern:
        paket, kennung = eltern.split(':', 1)
        if paket not in abh:
            fehler.append(f'{wo}: Elternsicht „{eltern}“ – Paket „{paket}“ steht nicht unter abhaengigkeiten')
        else:
            datei = ordner.parent / paket / 'inhalt' / 'sichten.yaml'
            if datei.exists():
                fremd = {x.get('schluessel') for x in (yaml.safe_load(datei.read_text(encoding='utf-8')) or []) if isinstance(x, dict)}
                if kennung not in fremd:
                    fehler.append(f'{wo}: Elternsicht „{eltern}“ gibt es im Paket „{paket}“ nicht')
        if not neu:
            fehler.append(f'{wo}: Elternsicht aus einem anderen Paket kennt Ablago erst ab 0.341.0 – bitte dms: ">=0.341.0" angeben')
    elif eltern and eltern not in sichten:
        fehler.append(f'{wo}: Elternsicht „{eltern}“ fehlt')
    if not s.get('typen') and not neu:
        fehler.append(f'{wo}: Ordner (Ansicht ohne typen) kennt Ablago erst ab 0.341.0 – bitte dms: ">=0.341.0" angeben')
    return fehler


def pruefe(ordner: Path, basis: str | None) -> list[str]:
    fehler: list[str] = []
    vorlage = ordner.name == 'vorlage'

    for name in PFLICHT:
        if not (ordner / name).exists():
            fehler.append(f'{name} fehlt')
    for datei in ordner.rglob('*'):
        if datei.is_file():
            # code/modul.wasm baut die CI selbst (werkzeuge/bauen.py); eingecheckt wäre es verboten (siehe unten).
            if VERBOTEN.search(datei.name) and datei.relative_to(ordner).as_posix() != 'code/modul.wasm':
                fehler.append(f'{datei.relative_to(ordner)}: fertige Programmdateien sind nicht erlaubt (REGELN.md)')
            erzeugt = datei.relative_to(ordner).as_posix() == 'code/modul.wasm' or datei.relative_to(ordner).as_posix().startswith('code/daten/')
            # Beispiel-Dokumente (motom001/dms#878) haben ihre eigene Grenze je Datei (pruefe_beispiel_dokumente).
            beispiel = datei.relative_to(ordner).as_posix().startswith(BEISPIEL_ORDNER)
            if datei.stat().st_size > MAX_GROESSE and not erzeugt and not beispiel:
                fehler.append(f'{datei.relative_to(ordner)}: größer als 2 MB')
    # Das ganze Paket (gepackt höchstens so groß wie alle Dateien zusammen) muss unter die Grenze des DMS passen (#644).
    gesamt = sum(p.stat().st_size for p in ordner.rglob('*') if p.is_file())
    if gesamt > PAKET_MAX:
        fehler.append(f'Paket zusammen {gesamt / 1048576:.1f} MB – höchstens {PAKET_MAX // 1048576} MB je Paket (Grenze des DMS, DMS #644)')

    m_pfad = ordner / 'manifest.yaml'
    if not m_pfad.exists():
        return fehler
    m = lies_yaml(m_pfad, fehler)
    if not isinstance(m, dict):
        return fehler + ['manifest.yaml: leer oder kein Objekt']
    fehler += schema_fehler(Draft202012Validator(SCHEMA_MANIFEST), m, 'manifest.yaml')
    fehler += pruefe_quellen(ordner)
    if m.get('id') == 'dms':
        fehler.append('manifest.yaml: id „dms“ ist reserviert (Verweise auf Mappentypen des DMS)')
    if not vorlage and m.get('id') != ordner.name:
        fehler.append(f"manifest.yaml: id „{m.get('id')}“ muss wie der Ordner heißen („{ordner.name}“)")
    # Symbol (#98): Name prüft das Schema (feste Liste = werkzeuge/symbole/*.svg); das Kürzel gehört zum Symbol.
    if 'kuerzel' in m and 'symbol' not in m:
        fehler.append('manifest.yaml: kuerzel nur zusammen mit symbol')
    if 'kuerzel' in m and not re.fullmatch(r'[A-Z]{2,3}', str(m['kuerzel'])):
        fehler.append('manifest.yaml: kuerzel hat 2–3 Großbuchstaben, bei Sprachen den ISO-639-Code der Sprache (z. B. FR)')
    # Ergänzung (motom001/dms#405): das ergänzte Paket steht auch unter abhaengigkeiten; Form prüft das Schema.
    erg = m.get('ergaenzt')
    erg_paket = erg if isinstance(erg, str) else erg.get('paket') if isinstance(erg, dict) else None
    if erg_paket and erg_paket not in (m.get('abhaengigkeiten') or {}):
        fehler.append(f'manifest.yaml: ergaenzt „{erg_paket}“ muss auch unter abhaengigkeiten stehen')
    if erg_paket and erg_paket == m.get('id'):
        fehler.append('manifest.yaml: ein Paket ergänzt nicht sich selbst')
    fehler += kennungen_pruefung(ordner, m, erg_paket, basis, vorlage)
    fehler += dienst_ohne_netz(m)

    # Lizenztext passt grob zur Kennung.
    lizenz = (ordner / 'LICENSE').read_text(encoding='utf-8', errors='replace') if (ordner / 'LICENSE').exists() else ''
    kennung = str(m.get('lizenz', ''))
    merkmale = {'MIT': 'MIT License', 'Apache-2.0': 'Apache License', 'BSD-2-Clause': 'Redistribution and use',
                'BSD-3-Clause': 'Redistribution and use', 'MPL-2.0': 'Mozilla Public License', 'LGPL-3.0-or-later': 'GNU LESSER GENERAL PUBLIC LICENSE',
                'GPL-3.0-or-later': 'GNU GENERAL PUBLIC LICENSE', 'AGPL-3.0-or-later': 'GNU AFFERO GENERAL PUBLIC LICENSE', 'CC0-1.0': 'CC0'}
    if kennung in merkmale and merkmale[kennung].lower() not in lizenz.lower():
        fehler.append(f'LICENSE: passt nicht zur Lizenz „{kennung}“ aus manifest.yaml')
    if not vorlage and ('<Jahr>' in lizenz or '<Name>' in lizenz):
        fehler.append('LICENSE: <Jahr> und <Name> ausfüllen')
    if kennung == 'CC0-1.0' and 'code' in m:
        fehler.append('CC0-1.0 nur für Pakete ohne Code')

    # Changelog nennt die aktuelle Version.
    version = str(m.get('version', ''))
    if (ordner / 'CHANGELOG.md').exists() and not re.search(rf'^##\s+{re.escape(version)}\b', (ordner / 'CHANGELOG.md').read_text(encoding='utf-8'), re.M):
        fehler.append(f'CHANGELOG.md: kein Abschnitt „## {version}“')

    # Inhalte gegen das Schema; lokale Schlüssel eindeutig; Verweise auflösbar.
    inhalte = m.get('inhalt') or {}
    geladen: dict[str, list] = {}
    for art in ('mappentypen', 'sichten', 'beispiele', 'wortlisten', 'automatisierungen', 'vorgaben', 'ablaufvorlagen', 'rundgaenge', 'tipps'):
        if art not in inhalte:
            continue
        pfad = ordner / str(inhalte[art])
        if not pfad.exists():
            fehler.append(f'inhalt.{art}: Datei {inhalte[art]} fehlt')
            continue
        daten = lies_yaml(pfad, fehler) or []
        fehler += schema_fehler(inhalt_validator(art), daten, str(inhalte[art]))
        geladen[art] = daten if isinstance(daten, list) else []

    if 'region' in inhalte:
        pfad = ordner / str(inhalte['region'])
        if not pfad.exists():
            fehler.append(f'inhalt.region: Datei {inhalte["region"]} fehlt')
        else:
            fehler += pruefe_region(lies_yaml(pfad, fehler), str(m.get('dms', '')), pfad.stat().st_size)

    if 'notfall' in inhalte:
        pfad = ordner / str(inhalte['notfall'])
        if not pfad.exists():
            fehler.append(f'inhalt.notfall: Datei {inhalte["notfall"]} fehlt')
        else:
            fehler += pruefe_notfall(lies_yaml(pfad, fehler), str(m.get('dms', '')), geladen.get('mappentypen', []))

    if 'kennenlernen' in inhalte:
        pfad = ordner / str(inhalte['kennenlernen'])
        if not pfad.exists():
            fehler.append(f'inhalt.kennenlernen: Datei {inhalte["kennenlernen"]} fehlt')
        else:
            daten = lies_yaml(pfad, fehler)
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import kennenlernen
            aufbau = schema_fehler(inhalt_validator('kennenlernen'), daten, str(inhalte['kennenlernen']))
            fehler += aufbau or kennenlernen.pruefe(daten, dms_untergrenze(m.get('dms', '')), pfad.stat().st_size, tuple(m.get('laender') or ()))

    if 'steckbriefe' in inhalte:
        pfad = ordner / str(inhalte['steckbriefe'])
        if not pfad.exists():
            fehler.append(f'inhalt.steckbriefe: Datei {inhalte["steckbriefe"]} fehlt')
        else:
            briefe = lies_yaml(pfad, fehler)
            pfad_z = ordner / str(inhalte.get('typzusaetze', ''))
            zusaetze = lies_yaml(pfad_z, []) if pfad_z.is_file() else None
            falsch = pruefe_steckbriefe(briefe, geladen.get('mappentypen', []), erg_paket, zusaetze if isinstance(zusaetze, list) else None)
            fehler += falsch or pruefe_briefe(ordner, briefe)

    if 'typzusaetze' in inhalte:
        pfad = ordner / str(inhalte['typzusaetze'])
        if not pfad.exists():
            fehler.append(f'inhalt.typzusaetze: Datei {inhalte["typzusaetze"]} fehlt')
        else:
            zusaetze = lies_yaml(pfad, fehler)
            falsch = pruefe_typzusaetze(zusaetze, erg_paket, str(m.get('dms', '')))
            fehler += falsch or ohne_rechtsquelle(zusaetze, ordner)

    typen = {t.get('schluessel') for t in geladen.get('mappentypen', []) if isinstance(t, dict)}
    abh = set((m.get('abhaengigkeiten') or {}).keys())

    def verweis_ok(v: str, wo: str):
        if ':' in v:
            paket = v.split(':', 1)[0]
            if paket == 'dms':
                if (f := dms_fehler(v, wo)):
                    fehler.append(f)
            elif paket != m.get('id') and paket not in abh:
                fehler.append(f'{wo}: „{v}“ verweist auf Paket „{paket}“, das nicht unter abhaengigkeiten steht')
        elif v not in typen:
            fehler.append(f'{wo}: Mappentyp „{v}“ gibt es in diesem Paket nicht')

    gesehen: set[str] = set()
    for t in geladen.get('mappentypen', []):
        if not isinstance(t, dict):
            continue
        s = t.get('schluessel')
        if s in gesehen:
            fehler.append(f'mappentypen: Schlüssel „{s}“ doppelt')
        gesehen.add(s)
        # Bis Ablago 0.228 hießen Mappentypen <paket>_<schluessel> mit höchstens 40 Zeichen; ab 0.229.0 (#1084) gilt
        # nur noch der Schlüssel (bis 60, prüft das Schema).
        if len(f"{m.get('id')}_{s}") > 40 and not kennungen_neu(m):
            fehler.append(f'mappentypen: „{m.get("id")}_{s}“ ist länger als 40 Zeichen – erst ab Ablago 0.229.0 erlaubt (dms: ">=0.229.0")')
        felder = {f.get('key') for f in t.get('felder', []) if isinstance(f, dict)}
        for f in t.get('felder', []):
            if isinstance(f, dict) and f.get('ziel'):
                for z in (f['ziel'] if isinstance(f['ziel'], list) else [f['ziel']]):
                    verweis_ok(z, f'mappentypen/{s}/{f.get("key")}')
        auf_registern: list[str] = []
        for r in t.get('register', []):
            if not isinstance(r, dict):
                continue
            for k in r.get('felder', []) or []:
                if k not in felder:
                    fehler.append(f'mappentypen/{s}: Register „{r.get("key")}“ nennt unbekanntes Feld „{k}“')
                auf_registern.append(k)
            for q in r.get('quellen', []) or []:
                verweis_ok(q.get('typ', ''), f'mappentypen/{s}/register/{r.get("key")}')
        ohne = felder - set(auf_registern)
        if ohne:
            fehler.append(f'mappentypen/{s}: Felder auf keinem Feldregister: {", ".join(sorted(ohne))}')
        doppelt = {k for k in auf_registern if auf_registern.count(k) > 1}
        if doppelt:
            fehler.append(f'mappentypen/{s}: Felder auf mehreren Registern: {", ".join(sorted(doppelt))}')
        for k in t.get('trefferliste', []) or []:
            if k not in felder and not k.startswith('_'):
                fehler.append(f'mappentypen/{s}: Trefferliste nennt unbekanntes Feld „{k}“')
        fehler += pruefe_gegenseite_und_sortierung(t)

    fehler += pruefe_erkennung(geladen.get('mappentypen', []) or [], str(m.get('dms', '')))
    fehler += pruefe_zeitraum(geladen.get('mappentypen', []) or [], str(m.get('dms', '')))
    fehler += pruefe_woerter_und_genauigkeit(geladen.get('mappentypen', []) or [], str(m.get('dms', '')))
    fehler += pruefe_beschriftungen(geladen.get('mappentypen', []) or [], geladen.get('sichten', []) or [])
    fehler += pruefe_sichtsymbole(geladen.get('sichten', []) or [])
    fehler += pruefe_aus_text(geladen.get('mappentypen', []) or [], str(m.get('dms', '')))
    fehler += pruefe_verweise(geladen.get('mappentypen', []) or [], str(m.get('dms', '')))
    fehler += pruefe_formate(geladen.get('mappentypen', []) or [], geladen.get('beispiele', []) or [], str(m.get('dms', '')))

    sichten = {s.get('schluessel') for s in geladen.get('sichten', []) if isinstance(s, dict)}
    typen_nach = {x.get('schluessel'): x for x in geladen.get('mappentypen', []) or [] if isinstance(x, dict)}
    for s in geladen.get('sichten', []):
        if not isinstance(s, dict):
            continue
        fehler += pruefe_sicht_bedingungen(s, typen_nach)
        fehler += pruefe_vorbelegung(s, typen_nach)
        fehler += pruefe_je_feld(s, typen_nach, str(m.get('dms', '')))
        fehler += pruefe_sicht_eltern(s, sichten, abh, ordner, str(m.get('dms', '')))
        for t in s.get('typen', []) or []:
            if t == ALLE_TYPEN:
                # Ansicht über alle Mappentypen (DMS #725), z. B. „Favoriten“ – allein, ab Ablago 0.182.0.
                if len(s.get('typen') or []) > 1:
                    fehler.append(f'sichten/{s.get("schluessel")}: „*“ (alle Mappentypen) steht allein in typen')
                ab = dms_untergrenze(str(m.get('dms', '')))
                if ab is None or ab < DMS_ALLE_TYPEN_AB:
                    fehler.append(f'sichten/{s.get("schluessel")}: „*“ (alle Mappentypen) kennt Ablago erst ab 0.182.0 – bitte dms: ">=0.182.0" angeben')
                continue
            verweis_ok(t, f'sichten/{s.get("schluessel")}')
        if s.get('fremde_typen'):
            ab_f = dms_untergrenze(str(m.get("dms", "")))
            if ab_f is None or ab_f < DMS_FREMDE_TYPEN_AB:
                fehler.append(f'sichten/{s.get("schluessel")}: fremde_typen kennt das DMS erst ab 0.178.0 – bitte dms: ">=0.178.0" angeben')
    for b in geladen.get('beispiele', []):
        if isinstance(b, dict) and b.get('typ'):
            verweis_ok(b['typ'], 'beispiele')
    fehler += pruefe_beispiel_verweise(geladen.get('beispiele', []) or [], str(m.get('id')), abh)
    fehler += pruefe_beispiel_dokumente(ordner, geladen.get('beispiele', []) or [], geladen.get('mappentypen', []) or [], str(m.get('id')), str(m.get('dms', '')))
    fehler += pruefe_beispiel_adressen(ordner, geladen.get('beispiele', []) or [])
    fehler += pruefe_wortlisten(geladen.get('wortlisten', []) or [], str(m.get('dms', '')))
    fehler += pruefe_vorlagen(ordner, geladen.get('mappentypen', []) or [])
    fehler += pruefe_etappe15(ordner, m, geladen.get('mappentypen', []) or [], geladen.get('vorgaben', []) or [],
                              geladen.get('beispiele', []) or [], abh)
    fehler += pruefe_etappe16(m, geladen.get('mappentypen', []) or [])
    typfelder = {t.get('schluessel'): t.get('felder') or [] for t in geladen.get('mappentypen', []) if isinstance(t, dict)}
    fehler += pruefe_automatisierungen(geladen.get('automatisierungen', []) or [], typfelder, str(m.get('id')), abh, str(m.get('dms', '')),
                                       tuple((m.get('code') or {}).get('ereignisse') or []) if isinstance(m.get('code'), dict) else ())
    fehler += pruefe_ablaufvorlagen(geladen.get('ablaufvorlagen', []) or [], typfelder, str(m.get('id')), abh, str(m.get('dms', '')))
    if 'rundgaenge' in inhalte or 'tipps' in inhalte:
        e_texte, e_fehler = lies_entdecken_texte(ordner)
        fehler += e_fehler
        fehler += pruefe_entdecken(geladen.get('rundgaenge'), geladen.get('tipps'), geladen.get('mappentypen', []) or [], str(m.get('id')), abh,
                                   str(m.get('version', '')), str(m.get('dms', '')), str(inhalte.get('rundgaenge', 'inhalt.rundgaenge')),
                                   str(inhalte.get('tipps', 'inhalt.tipps')), texte=e_texte)
    elif (ordner / 'texte').is_dir() and any((ordner / 'texte').glob('*/entdecken.json')) and not m.get('sprache'):
        fehler.append('texte/<sprache>/entdecken.json: Das Paket hat weder inhalt.rundgaenge noch inhalt.tipps')

    # tests/erwartung.yaml stimmt mit dem Inhalt überein.
    erw_pfad = ordner / 'tests' / 'erwartung.yaml'
    if erw_pfad.exists():
        erw = lies_yaml(erw_pfad, fehler) or {}
        if set(erw.get('mappentypen', [])) != typen:
            fehler.append('tests/erwartung.yaml: mappentypen passen nicht zu inhalt/')
        if set(erw.get('sichten', [])) != sichten:
            fehler.append('tests/erwartung.yaml: sichten passen nicht zu inhalt/')
        if 'beispiele' in erw and erw['beispiele'] != len(geladen.get('beispiele', [])):
            fehler.append('tests/erwartung.yaml: Anzahl beispiele passt nicht')
        if erw.get('wortlisten', 0) != len(geladen.get('wortlisten', [])):
            fehler.append('tests/erwartung.yaml: Anzahl wortlisten passt nicht')
        if erw.get('automatisierungen', 0) != len(geladen.get('automatisierungen', [])):
            fehler.append('tests/erwartung.yaml: Anzahl automatisierungen passt nicht')
        if erw.get('vorgaben', 0) != len(geladen.get('vorgaben', [])):
            fehler.append('tests/erwartung.yaml: Anzahl vorgaben passt nicht')
        if erw.get('ablaufvorlagen', 0) != len(geladen.get('ablaufvorlagen', [])):
            fehler.append('tests/erwartung.yaml: Anzahl ablaufvorlagen passt nicht')
        if 'sprache' in m and erw.get('sprache') != (m.get('sprache') or {}).get('kennung'):
            fehler.append('tests/erwartung.yaml: sprache passt nicht zu manifest.yaml (sprache.kennung)')
    elif not vorlage:
        fehler.append('tests/erwartung.yaml fehlt')

    # Sprachpaket (Ablago #731): nur Texte.
    if 'sprache' in m:
        fehler += pruefe_sprachpaket(ordner, m)

    if isinstance(m.get('code'), dict):
        fehler += pruefe_einstellungen(m['code'], str(m.get('id')), typen, abh, str(m.get('dms', '')))
        fehler += pruefe_benutzereinstellungen(m['code'], str(m.get('id')), typen, abh, str(m.get('dms', '')))
        fehler += pruefe_rechte(m['code'], str(m.get('dms', '')))
        fehler += pruefe_nach_aussen(m['code'], str(m.get('id')))
        fehler += pruefe_mappentypen(m['code'], str(m.get('id')), typen, str(m.get('dms', '')))
    # Stufe für „Was Ablago darf“ (motom001/dms#1562, Registry #234): Ablago leitet sie aus dem Manifest ab
    # (werkzeuge/katalog.py paket_stufe). Widersprüche lehnt die Prüfung ab, damit Katalog und Ablago dasselbe sagen.
    # README.md und bauen.sh kommen aus der Vorlage (vorlage/code) und sind noch kein Code.
    if 'code' not in m and (ordner / 'code').is_dir() and any(p.is_file() and p.name not in ('README.md', 'bauen.sh') for p in (ordner / 'code').rglob('*')):
        fehler.append('code/: das Paket bringt Code mit, das Manifest aber keinen Abschnitt code – Ablago hielte es für '
                      '„nur Vorlagen“. Bitte code im Manifest angeben oder den Ordner entfernen')
    if 'code' in m:
        quelle = ordner / str(m['code'].get('quelle', ''))
        if not quelle.is_dir() or not any(p.is_file() and p.name != 'README.md' for p in quelle.rglob('*')):
            fehler.append('code.quelle: kein Quellcode gefunden')
        if not (ordner / 'code' / 'bauen.sh').exists():
            fehler.append('code/bauen.sh fehlt – die CI baut das Modul aus dem Quellcode (siehe vorlage/code/README.md)')
        # Gebaute Module nie einchecken: Die CI baut sie selbst (werkzeuge/bauen.py).
        r = subprocess.run(['git', 'ls-files', '--', 'code/modul.wasm', 'code/daten'], cwd=ordner, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            fehler.append('code/modul.wasm und code/daten/ entstehen beim Bau und gehören nicht ins Repository')
        # Grenze des DMS: code/ zusammen höchstens PAKET_MAX (nach dem Bau sinnvoll, mit modul.wasm und daten/).
        code_ordner = ordner / 'code'
        if code_ordner.is_dir():
            summe = sum(p.stat().st_size for p in code_ordner.rglob('*') if p.is_file())
            if summe > CODE_MAX:
                fehler.append(f'code/: zusammen {summe / 1024 / 1024:.1f} MB – höchstens {CODE_MAX // 1048576} MB je Paket')
        modul = ordner / 'code' / 'modul.wasm'
        if modul.exists():
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import wasm  # erst hier: pruefen.py läuft auch allein (z. B. kopiert im Test des DMS)
            fehler += wasm.pruefe(modul.read_bytes())
            # netz_strom, netz_weiter und teil (DMS #444): Ältere DMS lehnen ein solches Modul ab.
            # Netz ohne Ziele (Registry #234): Das Modul ruft dms.netz*, das Manifest nennt aber weder code.netz noch eine
            # Dienst-Adresse – Ablago führt es als „nur hier“ und würde jeden Aufruf ablehnen.
            netzrufe = sorted(wasm.dms_importe(modul.read_bytes()) & {'netz', 'netz_strom', 'netz_weiter'})
            # Adresse je Benutzer (Ablago #2164) zählt wie eine Dienst-Adresse.
            je_benutzer = (m['code'].get('benutzereinstellungen') or {}).get('einstellungen') if isinstance(m['code'].get('benutzereinstellungen'), dict) else None
            if netzrufe and not (m['code'].get('netz') or [f for b in [*(m['code'].get('einstellungen') or []), *(je_benutzer or [])] if isinstance(b, dict)
                                                         for f in (b.get('felder') or []) if isinstance(f, dict) and f.get('typ') == 'adresse']):
                fehler.append(f'code/modul.wasm: nutzt {", ".join(netzrufe)}, aber code.netz nennt keine Ziele und es gibt keine Dienst-Adresse – '
                              'bitte die Adressen in code.netz angeben')
            neu = sorted(wasm.dms_importe(modul.read_bytes()) & DMS_FUNKTIONEN_ANTWORTEN)
            ab = dms_untergrenze(str(m.get('dms', '')))
            if neu and (ab is None or ab < DMS_ANTWORTEN_AB):
                fehler.append(f'code/modul.wasm: {", ".join(neu)} kennt das DMS erst ab 0.124.0 – bitte dms: ">=0.124.0" angeben')

    if basis and not vorlage and geaendert(basis, ordner):
        alt = version_von(basis, m_pfad)
        if alt is not None and alt == version:
            fehler.append(f'version: Paket geändert, aber Version {version} nicht erhöht')
    return fehler


def veraltete_verweise(ordner: Path) -> list[str]:
    """Warnungen für veraltete Verweise (DMS #883): jeder Wert dms:ablageort im Manifest und in den Inhalten."""
    gefunden: dict[str, set[str]] = {}

    def suche(w, datei: str):
        if isinstance(w, str) and w in DMS_ALIAS:
            gefunden.setdefault(w, set()).add(datei)
        elif isinstance(w, dict):
            for x in w.values():
                suche(x, datei)
        elif isinstance(w, list):
            for x in w:
                suche(x, datei)

    for pfad in [ordner / 'manifest.yaml', *sorted((ordner / 'inhalt').glob('*.yaml'))]:
        if not pfad.is_file():
            continue
        try:
            suche(yaml.safe_load(pfad.read_text(encoding='utf-8')), pfad.relative_to(ordner).as_posix())
        except Exception:  # noqa: BLE001 – meldet schon pruefe()
            continue
    return [f'{", ".join(sorted(dateien))}: „{alt}“ ist veraltet – bitte „{DMS_ALIAS[alt]}“ (Paket Basis, abhaengigkeiten: '
            f'basis: ">=1.6.0"). Das DMS versteht „{alt}“ nur noch bis 1.0.' for alt, dateien in sorted(gefunden.items())]


def sprach_hinweise(ordner: Path, basis: str | None) -> list[str]:
    """Paketsprache (Registry #157): Kennungen neuer Felder; Vorlagen-Pakete mit Code ändern nur eigene Mappentypen."""
    try:
        m = yaml.safe_load((ordner / 'manifest.yaml').read_text(encoding='utf-8'))
    except Exception:  # noqa: BLE001 – meldet schon pruefe()
        return []
    if not isinstance(m, dict):
        return []
    pfad = (m.get('inhalt') or {}).get('mappentypen')
    typen = []
    if pfad and (ordner / str(pfad)).is_file():
        try:
            typen = yaml.safe_load((ordner / str(pfad)).read_text(encoding='utf-8')) or []
        except Exception:  # noqa: BLE001
            typen = []
    typen = typen if isinstance(typen, list) else []
    h = kennung_hinweise(typen, neue_felder(ordner, basis, typen, str(pfad) if pfad else None))
    code = m.get('code') if isinstance(m.get('code'), dict) else {}
    rechte = code.get('rechte') if isinstance(code.get('rechte'), dict) else {}
    eigene = {str(t.get('schluessel')) for t in typen if isinstance(t, dict)}
    if eigene and code:
        fremd = [v for v in rechte.get('schreiben') or [] if isinstance(v, str)
                 and (v == '*' or (':' in v and not v.startswith(f"{m.get('id')}:")) or (':' not in v and v not in eigene))]
        if fremd:
            h.append('code.rechte.schreiben: ' + ', '.join(fremd) + ' – ein Vorlagen-Paket mit Code pflegt nur seine eigenen Mappentypen; '
                     'Code für alle Mappen gehört in ein Funktions-Paket (REGELN.md, „Paketarten“)')
    return h


def doppelte_typen(ordner: list[Path]) -> list[str]:
    """„Ein Mappentyp lebt in genau einem Paket“ (Registry #157): gleicher Name in zwei Paketen."""
    namen: dict[str, list[str]] = {}
    for o in ordner:
        try:
            m = yaml.safe_load((o / 'manifest.yaml').read_text(encoding='utf-8')) or {}
            pfad = (m.get('inhalt') or {}).get('mappentypen')
            typen = yaml.safe_load((o / str(pfad)).read_text(encoding='utf-8')) or [] if pfad else []
        except Exception:  # noqa: BLE001
            continue
        for t in typen if isinstance(typen, list) else []:
            if isinstance(t, dict) and isinstance(t.get('name'), str):
                namen.setdefault(t['name'].strip().lower(), []).append(f"{m.get('id', o.name)}:{t.get('schluessel')}")
    return [f'Mappentyp „{n}“ gibt es in {", ".join(sorted(w))} – ein Mappentyp lebt in genau einem Paket, die anderen verweisen '
            'darauf (REGELN.md, „Paketarten“)' for n, w in sorted(namen.items()) if len(w) > 1]


def kennungen_neu(m: dict) -> bool:
    """Verlangt das Paket Ablago ab 0.229.0 (Kennungen paket:schluessel, #1084)?"""
    ab = dms_untergrenze(str(m.get('dms', '')))
    return ab is not None and ab >= DMS_KENNUNGEN_AB


def ersetzte_ids(m: dict) -> list[str]:
    e = m.get('ersetzt')
    return [str(x) for x in ([e] if isinstance(e, str) else e if isinstance(e, list) else [])]


def lange_schluessel(ordner: Path, m: dict) -> list[str]:
    """Schlüssel über 40 Zeichen (bis Ablago 0.228 die Grenze) in Mappentypen, Feldern, Registern, Ansichten, Beispielen
    und Automatisierungen."""
    lang = []
    for art in ('mappentypen', 'sichten', 'beispiele', 'automatisierungen', 'ablaufvorlagen'):
        rel = (m.get('inhalt') or {}).get(art)
        try:
            liste = yaml.safe_load((ordner / str(rel)).read_text(encoding='utf-8')) or [] if rel else []
        except Exception:  # noqa: BLE001 – meldet schon pruefe()
            continue
        for x in liste if isinstance(liste, list) else []:
            if not isinstance(x, dict):
                continue
            werte = [x.get('schluessel')] + [f.get('key') for f in x.get('felder') or [] if isinstance(f, dict)] \
                + [r.get('key') for r in x.get('register') or [] if isinstance(r, dict)]
            lang += [f'{art}: „{w}“' for w in werte if isinstance(w, str) and len(w) > 40]
    return lang


def kennungen_pruefung(ordner: Path, m: dict, erg_paket: str | None, basis: str | None, vorlage: bool) -> list[str]:
    """Registry #173 nach motom001/dms#1084: Id mit Punkt nur als Ergänzung des Pakets vor dem Punkt, ersetzt, längere
    Ids und Schlüssel erst ab Ablago 0.229.0; für jede neue Version Herausgeber (#421) und Anbieter des Dienstes (#420)."""
    fehler: list[str] = []
    pid = str(m.get('id', ''))
    neu = kennungen_neu(m)
    if '.' in pid:
        haupt = pid.split('.', 1)[0]
        if erg_paket != haupt:
            fehler.append(f'manifest.yaml: Eine Id mit Punkt ergänzt das Paket vor dem Punkt – bitte ergaenzt: {haupt} (und {haupt} unter abhaengigkeiten)')
        if not neu:
            fehler.append('manifest.yaml: Ids mit Punkt kennt Ablago erst ab 0.229.0 – bitte dms: ">=0.229.0" angeben')
    elif len(pid) > 20 and not neu:
        fehler.append('manifest.yaml: Ids über 20 Zeichen kennt Ablago erst ab 0.229.0 – bitte dms: ">=0.229.0" angeben')
    ersetzt = ersetzte_ids(m)
    if ersetzt:
        if pid in ersetzt or 'dms' in ersetzt:
            fehler.append('manifest.yaml: ersetzt nennt frühere Ids – nicht die eigene und nicht „dms“')
        if not neu:
            fehler.append('manifest.yaml: ersetzt (Umzug auf eine neue Id) kennt Ablago erst ab 0.229.0 – bitte dms: ">=0.229.0" angeben')
    if not neu:
        fehler += [f'{x} ist länger als 40 Zeichen – erst ab Ablago 0.229.0 erlaubt (dms: ">=0.229.0")' for x in lange_schluessel(ordner, m)]
    if not vorlage and basis and neue_version(ordner, m, basis):
        # Herausgeber (Sicherheit, #1084, #421): Pflicht für jede neue Version; ältere ohne ihn gelten im offiziellen
        # Katalog als app.ablago. Die Form prüft das Schema, wer ihn nutzen darf herausgeber.py.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import herausgeber  # erst hier: pruefen.py läuft auch allein
        if grund := herausgeber.fehler(m):
            fehler.append(f'manifest.yaml: {grund}')
        fehler += dienst_fehlt(m)
    return fehler


def hat_festes_netz(m: dict) -> bool:
    code = m.get('code')
    return isinstance(code, dict) and bool(code.get('netz'))


DIENST_PFLICHT = ('impressum', 'serverstandort', 'daten', 'auftragsverarbeitung')


def dienst_fehlt(m: dict) -> list[str]:
    """Feste Adresse im Internet nur mit Anbieter und Kosten (Registry #420). Trägt der Administrator die Adresse selbst
    ein, steht der Anbieter nicht vorher fest – dann ist die Angabe freiwillig. Die Form prüft das Schema. Impressum,
    Serverstandort, gesendete Daten und Auftragsverarbeitung (#432) sind im Schema freiwillig, weil ältere Versionen sie
    nicht nennen; für neue Versionen verlangt sie diese Prüfung."""
    if not hat_festes_netz(m):
        return []
    if d := m.get('dienst'):
        offen = [k for k in DIENST_PFLICHT if not (isinstance(d, dict) and d.get(k))]
        return [f'manifest.yaml: dienst nennt {", ".join(offen)} nicht – für neue Versionen Pflicht (REGELN.md, „Dienste im '
                'Internet“, Registry #432)'] if offen else []
    return ['manifest.yaml: dienst fehlt – wer eine feste Adresse im Internet nutzt (code.netz), nennt Anbieter, Kosten und '
            'Datenschutzerklärung des Dienstes (REGELN.md, „Dienste im Internet“, Registry #420)']


def dienst_ohne_netz(m: dict) -> list[str]:
    """dienst beschreibt einen Dienst im Internet – ohne Netzzugriff wäre die Angabe falsch."""
    if 'dienst' not in m:
        return []
    code = m.get('code') if isinstance(m.get('code'), dict) else {}
    je_benutzer = code.get('benutzereinstellungen') if isinstance(code.get('benutzereinstellungen'), dict) else {}
    adresse = any(isinstance(f, dict) and f.get('typ') == 'adresse'
                  for b in [*(code.get('einstellungen') or []), *(je_benutzer.get('einstellungen') or [])] if isinstance(b, dict)
                  for f in b.get('felder') or [])
    if hat_festes_netz(m) or adresse:
        return []
    return ['manifest.yaml: dienst nur bei Paketen, die auf Netzwerk oder Internet zugreifen (code.netz oder eine Dienst-Adresse)']


def neue_version(ordner: Path, m: dict, basis: str) -> bool:
    """Ist die Version im Ordner gegenüber der Basis neu (neues Paket oder andere Version)?"""
    r = subprocess.run(['git', 'show', f'{basis}:pakete/{ordner.name}/manifest.yaml'], cwd=WURZEL, capture_output=True, text=True)
    if r.returncode != 0:
        return True
    try:
        alt = yaml.safe_load(r.stdout) or {}
    except Exception:  # noqa: BLE001
        return True
    return str(alt.get('version')) != str(m.get('version'))


def kennungs_kollisionen(ordner: list[Path]) -> tuple[list[str], list[str]]:
    """Kennungen in Ablago bis 0.228 (Registry #173; ab 0.229.0 paket:schluessel, #1084): Mappentypen und Ansichten hießen <paket>_<schluessel>. Weil beide
    „_“ enthalten dürfen, können zwei Pakete dieselbe Kennung erzeugen (haus + garten_pflanze, haus_garten + pflanze).
    Liefert (Fehler, Hinweise): Fehler bei gleicher Kennung, Hinweis bei einer Id, die wie <andere id>_… aussieht."""
    gesehen: dict[str, str] = {}
    fehler: list[str] = []
    ids: dict[str, dict] = {}
    for o in ordner:
        try:
            m = yaml.safe_load((o / 'manifest.yaml').read_text(encoding='utf-8')) or {}
        except Exception:  # noqa: BLE001 – meldet schon pruefe()
            continue
        if not isinstance(m, dict) or not m.get('id'):
            continue
        pid = str(m['id'])
        ids[pid] = m
        for art in ('mappentypen', 'sichten'):
            pfad = (m.get('inhalt') or {}).get(art)
            try:
                liste = yaml.safe_load((o / str(pfad)).read_text(encoding='utf-8')) or [] if pfad else []
            except Exception:  # noqa: BLE001
                continue
            for x in liste if isinstance(liste, list) else []:
                if not isinstance(x, dict) or not x.get('schluessel'):
                    continue
                k = f'{pid}_{x["schluessel"]}'
                wer = f'{pid}:{x["schluessel"]} ({art})'
                if k in gesehen and gesehen[k].split(':', 1)[0] != pid:
                    fehler.append(f'Kennung „{k}“ entsteht doppelt: {gesehen[k]} und {wer} – Ablago legt beide als „{k}“ an. '
                                  'Bitte einen Schlüssel umbenennen (Registry #173, motom001/dms#1084).')
                gesehen.setdefault(k, wer)
    hinweise: list[str] = []
    for pid, m in sorted(ids.items()):
        erg = m.get('ergaenzt')
        erg = erg if isinstance(erg, str) else erg.get('paket') if isinstance(erg, dict) else None
        for andere in sorted(ids):
            if andere != pid and pid.startswith(andere + '_') and erg != andere:
                hinweise.append(f'Paket-Id „{pid}“ beginnt wie „{andere}_“, ergänzt es aber nicht – das kann Kennungen doppeldeutig machen; '
                                'besser eine eigene Id ohne diesen Anfang (Registry #173)')
    return fehler, hinweise


IDS = WURZEL / 'werkzeuge' / 'ids.txt'


def lies_ids(text: str) -> list[str]:
    return [z.strip() for z in text.splitlines() if z.strip() and not z.lstrip().startswith('#')]


def id_pruefung(ordner: list[Path], basis: str | None, ids_text: str | None = None, alt_text: str | None = None,
                gab_es=None) -> list[str]:
    """Eine Id nur einmal (Registry #173): werkzeuge/ids.txt nennt jede je veröffentlichte Paket-Id. Neue Pakete
    tragen sich dort ein; keine Zeile verschwindet; ein neuer Paketordner darf keine früher vergebene Id nutzen."""
    fehler: list[str] = []
    ids = lies_ids(IDS.read_text(encoding='utf-8') if ids_text is None else ids_text)
    if len(ids) != len(set(ids)):
        fehler.append('werkzeuge/ids.txt: eine Id steht doppelt')
    alt: list[str] = []
    if basis or alt_text is not None:
        if alt_text is None:
            r = subprocess.run(['git', 'show', f'{basis}:werkzeuge/ids.txt'], cwd=WURZEL, capture_output=True, text=True)
            alt_text = r.stdout if r.returncode == 0 else ''
        alt = lies_ids(alt_text)
        weg = sorted(set(alt) - set(ids))
        if weg:
            fehler.append(f'werkzeuge/ids.txt: {", ".join(weg)} gestrichen – Ids bleiben für immer vergeben, nur anhängen')
    if gab_es is None:
        def gab_es(pid: str) -> bool:
            return not basis or subprocess.run(['git', 'cat-file', '-e', f'{basis}:pakete/{pid}/manifest.yaml'], cwd=WURZEL,
                                               capture_output=True).returncode == 0
    for o in ordner:
        try:
            pid = str((yaml.safe_load((o / 'manifest.yaml').read_text(encoding='utf-8')) or {}).get('id'))
        except Exception:  # noqa: BLE001 – meldet schon pruefe()
            continue
        if pid not in ids:
            fehler.append(f'{pid}: neue Paket-Id – bitte im selben Pull Request in werkzeuge/ids.txt eintragen (Registry #173)')
        elif pid in alt and not gab_es(pid):
            fehler.append(f'{pid}: diese Id war schon vergeben (werkzeuge/ids.txt) – ein neues Paket braucht eine eigene, auch wenn das alte zurückgezogen ist')
        # Umzug (#1084): Die alte Id gab es (ids.txt) und hat keinen Paketordner mehr; das Hauptpaket einer Id mit Punkt
        # gibt es in der Registry und hat denselben Herausgeber (#421) – sonst lehnt Ablago die Ergänzung ab.
        try:
            m = yaml.safe_load((o / 'manifest.yaml').read_text(encoding='utf-8')) or {}
        except Exception:  # noqa: BLE001
            m = {}
        for x in ersetzte_ids(m) if isinstance(m, dict) else []:
            if x not in ids:
                fehler.append(f'{pid}: ersetzt „{x}“ – diese Id gab es nie (werkzeuge/ids.txt)')
            if (o.parent / x).is_dir():
                fehler.append(f'{pid}: ersetzt „{x}“, den Ordner pakete/{x} gibt es aber noch – beim Umzug zieht der Ordner mit')
        if '.' in pid and not (o.parent / pid.split('.', 1)[0] / 'manifest.yaml').exists():
            fehler.append(f'{pid}: das Hauptpaket „{pid.split(".", 1)[0]}“ gibt es in der Registry nicht')
        elif '.' in pid:
            haupt = yaml.safe_load((o.parent / pid.split('.', 1)[0] / 'manifest.yaml').read_text(encoding='utf-8')) or {}
            von, soll = (x.get('herausgeber') or HERAUSGEBER for x in (m, haupt))
            if von != soll:
                fehler.append(f'{pid}: Ergänzungen mit Punkt in der Id kommen vom Herausgeber des Hauptpakets ({soll}), nicht von {von} – '
                              'nimm eine eigene Id ohne Punkt und ergaenzt (Registry #421)')
    return fehler


def hinweise(ordner: Path, basis: str | None = None) -> list[str]:
    """Hinweise ohne Fehler (#98): veraltete Verweise (DMS #883), Paket ohne Symbol, Manifest und
    werkzeuge/kategorien.yaml verschieden, Paketsprache (#157: Kennungen neuer Felder gegen die Basis).

    Ohne vorlagen.py und kategorien.yaml (pruefen.py allein, z. B. im Test des DMS) nur die veralteten Verweise."""
    veraltet = (veraltete_verweise(ordner) if (ordner / 'manifest.yaml').exists() else []) + beispiel_groessen(ordner)
    if ordner.name != 'vorlage' and (ordner / 'manifest.yaml').exists():
        veraltet += sprach_hinweise(ordner, basis)
        veraltet += entdecken_hinweise_von(ordner)
    if ordner.name == 'vorlage' or not (ordner / 'manifest.yaml').exists():
        return veraltet
    if not (WURZEL / 'werkzeuge' / 'vorlagen.py').exists() or not (WURZEL / 'werkzeuge' / 'kategorien.yaml').exists():
        return veraltet
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import vorlagen  # erst hier: pruefen.py läuft auch allein
    try:
        m = yaml.safe_load((ordner / 'manifest.yaml').read_text(encoding='utf-8'))
    except Exception:  # noqa: BLE001 – meldet schon pruefe()
        return veraltet
    if not isinstance(m, dict):
        return veraltet
    daten = vorlagen.lies_kategorien()
    pid = str(m.get('id', ordner.name))
    h = veraltet + vorlagen.abweichungen(pid, m, daten)
    if not vorlagen.symbol_von(pid, daten, m)[0]:
        h.append('symbol: Das Paket hat kein Symbol – der Katalog zeigt den Anfangsbuchstaben. '
                 f'Bitte ein Symbol im Manifest setzen (symbol: …), erlaubt: {", ".join(vorlagen.symbolnamen())} (REGELN.md, „Symbol“)')
    h += kurzanleitung_hinweise(m)
    return h


def entdecken_hinweise_von(ordner: Path) -> list[str]:
    """Hinweise zu den Sprachen der Rundgänge und Tipps eines Paketordners (Ablago #1307)."""
    try:
        m = yaml.safe_load((ordner / 'manifest.yaml').read_text(encoding='utf-8'))
        inh = (m or {}).get('inhalt') or {}
        if not isinstance(inh, dict) or not (inh.get('rundgaenge') or inh.get('tipps')):
            return []
        lade = lambda k: yaml.safe_load((ordner / inh[k]).read_text(encoding='utf-8')) if inh.get(k) else None  # noqa: E731
        return entdecken_hinweise(lade('rundgaenge'), lade('tipps'), lies_entdecken_texte(ordner)[0])
    except Exception:  # noqa: BLE001 – meldet schon pruefe()
        return []


def kurzanleitung_hinweise(m: dict) -> list[str]:
    """#164: Vorlagen- und Funktions-Pakete bringen eine Kurzanleitung mit – vorerst als Hinweis, später Pflicht.
    Sprachpakete und Ergänzungen (z. B. Zusatzsprachen der Texterkennung) brauchen keine."""
    k = m.get('kurzanleitung')
    if isinstance(k, dict):
        de, en = k.get('de'), k.get('en')
        if isinstance(de, list) and isinstance(en, list) and len(de) != len(en):
            return [f'kurzanleitung: en hat {len(en)} Schritte, de {len(de)} – bitte gleich viele (REGELN.md, „Kurzanleitung“)']
        return []
    if m.get('sprache') or m.get('ergaenzt'):
        return []
    if (m.get('inhalt') or {}).get('mappentypen') or m.get('code'):
        return ['kurzanleitung: Das Paket hat keine Kurzanleitung „So nutzt du es“ (3–5 Schritte, de/en) – '
                'bald Pflicht für Vorlagen- und Funktions-Pakete (REGELN.md, „Kurzanleitung“)']
    return []


def main():
    args = sys.argv[1:]
    basis = None
    if args[:1] == ['--basis']:
        basis, args = args[1], args[2:]
    ordner = [Path(a).resolve() for a in args] or [WURZEL / 'vorlage', *sorted(p for p in (WURZEL / 'pakete').iterdir() if p.is_dir())]
    gesamt = 0
    for o in ordner:
        f = pruefe(o, basis)
        name = o.relative_to(WURZEL).as_posix()
        if f:
            gesamt += len(f)
            print(f'✗ {name}')
            for x in f:
                print(f'    {x}')
                if 'GITHUB_ACTIONS' in __import__('os').environ:
                    print(f'::error file={name}/manifest.yaml,title={name}::{x}')
        else:
            print(f'✓ {name}')
        for x in hinweise(o, basis):
            print(f'    Hinweis: {x}')
            if 'GITHUB_ACTIONS' in __import__('os').environ:
                print(f'::warning file={name}/manifest.yaml,title={name}::{x}')
    k_fehler, k_hinweise = kennungs_kollisionen([o for o in ordner if o.name != 'vorlage'])
    k_fehler += id_pruefung([o for o in ordner if o.name != 'vorlage'], basis)
    for x in k_fehler:
        gesamt += 1
        print(f'✗ {x}')
        if 'GITHUB_ACTIONS' in __import__('os').environ:
            print(f'::error title=Kennungen::{x}')
    for x in k_hinweise:
        print(f'Hinweis: {x}')
        if 'GITHUB_ACTIONS' in __import__('os').environ:
            print(f'::warning title=Kennungen::{x}')
    for x in doppelte_typen([o for o in ordner if o.name != 'vorlage']):
        print(f'Hinweis: {x}')
        if 'GITHUB_ACTIONS' in __import__('os').environ:
            print(f'::warning title=Paketsprache::{x}')
    sys.exit(1 if gesamt else 0)


if __name__ == '__main__':
    main()

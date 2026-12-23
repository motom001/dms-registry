"""Wer unter welchem Herausgeber Pakete in den offiziellen Katalog bringt (Registry #421).

- app.ablago (auch app.ablago.…) nur für Pakete des Ablago-Projekts (GitHub-Konten in plaketten.PROJEKT).
- io.github.<github-name> gehört dem GitHub-Konto, das im Manifest als Autor steht.
- Jede andere Domain steht mit den erlaubten Konten in werkzeuge/herausgeber.yaml; ob sie dem Beitragenden gehört, prüft
  der Maintainer vorher von Hand (REGELN.md, „Herausgeber“).

pruefen.py prüft damit im Pull Request, katalog.py noch einmal beim Bau des Katalogs – beide nur neue Versionen.

Braucht: pip install pyyaml
"""
from pathlib import Path

import yaml

from plaketten import PROJEKT

WURZEL = Path(__file__).resolve().parent.parent
OFFIZIELL = 'app.ablago'


def vom_projekt(herausgeber: str) -> bool:
    """Wie istOffiziellerHerausgeber in Ablago (shared/src/kennungen.ts)."""
    return herausgeber == OFFIZIELL or herausgeber.startswith(f'{OFFIZIELL}.')


def freigegeben(pfad: Path | None = None) -> dict[str, list[str]]:
    """werkzeuge/herausgeber.yaml: Herausgeber → GitHub-Konten (klein geschrieben, GitHub unterscheidet nicht)."""
    pfad = pfad or WURZEL / 'werkzeuge' / 'herausgeber.yaml'
    daten = yaml.safe_load(pfad.read_text(encoding='utf-8')) or {}
    if not isinstance(daten, dict) or not all(isinstance(v, list) for v in daten.values()):
        raise ValueError(f'{pfad.name}: erwartet „<umgedrehte Domain>: [github-name]“ je Zeile')
    return {str(k): [str(x).lower() for x in v] for k, v in daten.items()}


def fehler(m: dict, liste: dict[str, list[str]] | None = None) -> str | None:
    """Darf der Autor dieses Manifests den angegebenen Herausgeber nutzen? Liefert den Grund oder None."""
    wer = m.get('herausgeber')
    konto = str((m.get('autor') or {}).get('github') or '').lower()
    projekt = konto in {x.lower() for x in PROJEKT}
    if not wer:
        return (f'herausgeber fehlt – Pflicht für jede neue Version: {OFFIZIELL} für Pakete des Ablago-Projekts, '
                f'sonst dein eigener, z. B. io.github.{konto or "<github-name>"} (Registry #173, #421)')
    wer = str(wer)
    if vom_projekt(wer):
        return None if projekt else (f'herausgeber {wer} ist dem Ablago-Projekt vorbehalten – nimm deine umgedrehte Domain '
                                     f'oder io.github.{konto} (REGELN.md, „Herausgeber“)')
    # Nichts, was wie das Projekt aussieht, z. B. app.ablago-pakete.
    if wer.startswith(OFFIZIELL):
        return f'herausgeber {wer} sieht aus wie {OFFIZIELL} – bitte einen anderen Namen (REGELN.md, „Herausgeber“)'
    if wer.startswith('io.github.'):
        return None if wer == f'io.github.{konto}' else f'herausgeber {wer} passt nicht zum Autor – erwartet io.github.{konto}'
    if konto in (freigegeben() if liste is None else liste).get(wer, []):
        return None
    return (f'herausgeber {wer} ist für {konto or "diesen Autor"} nicht freigegeben – belege im Pull Request, dass dir die '
            'Domain gehört; der Maintainer trägt sie dann in werkzeuge/herausgeber.yaml ein (REGELN.md, „Herausgeber“)')

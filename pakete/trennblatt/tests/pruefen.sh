#!/usr/bin/env bash
# Alle Tests des Pakets: Modul bauen (mit Test des Barcode-Lesers), Beispiel-PDFs erzeugen, das Modul mit einer
# Nachbildung des DMS laufen lassen und prüfen, ob vorlage/trennblatt.pdf und vorlage/anlagen-trennblatt.pdf zum Skript passen.
#
#   pakete/trennblatt/tests/pruefen.sh
#
# Braucht: cc, python3, node, pdftoppm und pdfinfo (Poppler); WASI_SDK (sonst lädt werkzeuge/wasi-sdk.sh es).
set -euo pipefail
PAKET="$(cd "$(dirname "$0")/.." && pwd)"
WURZEL="$(cd "$PAKET/../.." && pwd)"
export WASI_SDK="${WASI_SDK:-$("$WURZEL/werkzeuge/wasi-sdk.sh")}"
python3 "$WURZEL/werkzeuge/bauen.py" "$PAKET"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
python3 -B "$PAKET/tests/beispiel.py" "$TMP" >/dev/null
node "$PAKET/tests/modul_test.mjs" "$TMP"

python3 -B "$PAKET/vorlage/trennblatt.py" "$TMP/trennblatt.pdf" >/dev/null
python3 -B "$PAKET/vorlage/trennblatt.py" --anlage "$TMP/anlagen-trennblatt.pdf" >/dev/null
python3 -B - "$PAKET" <<'PY'
# Titel und Texte der Blätter stehen im Manifest (code.druckvorlagen) und im Skript – sie müssen gleich sein.
import sys
import yaml
sys.path.insert(0, f'{sys.argv[1]}/vorlage')
from trennblatt import TEXTE  # noqa: E402
with open(f'{sys.argv[1]}/manifest.yaml', encoding='utf-8') as f:
    seiten = yaml.safe_load(f)['code']['druckvorlagen'][0]['seiten']
ist = {
    'de': {bool(s.get('rahmen')): (s['titel'], s['text']) for s in seiten},
    'en': {bool(s.get('rahmen')): (s['beschriftungen']['en']['titel'], s['beschriftungen']['en']['text']) for s in seiten},
}
if ist != TEXTE:
    sys.exit(f'✗ Texte der Trennblätter in manifest.yaml und vorlage/trennblatt.py sind verschieden:\n{ist}\n{TEXTE}')
print('✓ Texte der Trennblätter: Manifest und Skript gleich')
PY
for f in trennblatt.pdf anlagen-trennblatt.pdf; do
  if ! cmp -s "$TMP/$f" "$PAKET/vorlage/$f"; then
    echo "✗ vorlage/$f passt nicht zu vorlage/trennblatt.py – neu erzeugen: python3 vorlage/trennblatt.py (--anlage)"
    exit 1
  fi
  echo "✓ vorlage/$f ist aktuell"
done

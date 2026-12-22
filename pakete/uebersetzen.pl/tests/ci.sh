#!/usr/bin/env bash
# Tests in der CI: übersetzt mit dem Paket Übersetzen und den Modellen dieses Zusatzpakets. Hat sich nur das Zusatzpaket
# geändert, baut der Test das Hauptpaket dafür mit.
set -euo pipefail
WURZEL="$(cd "$(dirname "$0")/../../.." && pwd)"
HAUPT="$WURZEL/pakete/uebersetzen"
[ -f "$HAUPT/code/modul.wasm" ] || python3 "$WURZEL/werkzeuge/bauen.py" "$HAUPT"
node "$HAUPT/tests/modul_test.mjs" pl

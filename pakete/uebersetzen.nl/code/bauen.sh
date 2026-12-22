#!/usr/bin/env bash
# Baut code/modul.wasm (ein Modul, das nichts tut) und legt die Modelle Niederländisch ↔ Englisch nach code/daten/.
# Muster für weitere Sprachen: code/modelle.txt austauschen, Ordner und Manifest entsprechend (uebersetzen.<sprache>).
# Die CI ruft das über werkzeuge/bauen.py auf: WASI_SDK zeigt auf das WASI-SDK, BAU auf einen Arbeitsordner.
set -euo pipefail
: "${WASI_SDK:?WASI_SDK fehlt}" "${BAU:?BAU fehlt}"
CODE="$(cd "$(dirname "$0")" && pwd)"
GEMEINSAM="$CODE/../../../gemeinsam/uebersetzen"

"$WASI_SDK/bin/clang" --target=wasm32-wasip1 -O2 -Wall -Werror -mexec-model=reactor \
  "$GEMEINSAM/zusatz.c" -Wl,--import-memory -Wl,--strip-all -o "$CODE/modul.wasm"

bash "$GEMEINSAM/modelle.sh" "$CODE/modelle.txt" "$BAU" "$CODE/daten"

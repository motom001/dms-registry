#!/usr/bin/env bash
# Baut code/modul.wasm (die CI ruft das über werkzeuge/bauen.py auf; WASI_SDK zeigt auf das WASI-SDK).
# JSON, Text und Aufrufe von Ablago kommen aus dem Baukasten (BASIS_KIT, werkzeuge/baukasten/). Keine fremden Bibliotheken: Die Erkennung leerer Seiten teilt das Paket mit „Trennblatt“ – gemeinsam/leerseite/.
set -euo pipefail
: "${WASI_SDK:?WASI_SDK fehlt}"
: "${BASIS_KIT:?BASIS_KIT fehlt}"
CODE="$(cd "$(dirname "$0")" && pwd)"
GEMEINSAM="$(cd "$CODE/../../../gemeinsam/leerseite" && pwd)"

"$WASI_SDK/bin/clang++" --target=wasm32-wasip1 -O2 -Wall -Werror -fno-exceptions -mexec-model=reactor -I "$GEMEINSAM" \
  -DKIT_DMS -I "$BASIS_KIT" "$CODE/leerseiten.cpp" -x c "$BASIS_KIT"/*.c \
  -Wl,--import-memory -Wl,--strip-all -o "$CODE/modul.wasm"

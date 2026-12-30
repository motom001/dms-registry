#!/usr/bin/env bash
# Baut code/modul.wasm (die CI ruft das über werkzeuge/bauen.py auf; WASI_SDK zeigt auf das WASI-SDK).
# Keine fremden Bibliotheken: Das Paket ist ein schlanker Adapter zwischen Ablago und dem selbst gehosteten
# FacturFlow-Prüfdienst (MIT-Kern).
set -euo pipefail
: "${WASI_SDK:?WASI_SDK fehlt}"
CODE="$(cd "$(dirname "$0")" && pwd)"
"$WASI_SDK/bin/clang++" --target=wasm32-wasip1 -std=c++17 -O2 -Wall -Werror -fno-exceptions -mexec-model=reactor \
  "$CODE/facturflow.cpp" -Wl,--import-memory -Wl,--strip-all -o "$CODE/modul.wasm"

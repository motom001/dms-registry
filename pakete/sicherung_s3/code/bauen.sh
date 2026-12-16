#!/usr/bin/env bash
# Baut code/modul.wasm (die CI ruft das über werkzeuge/bauen.py auf; WASI_SDK zeigt auf das WASI-SDK).
# Keine fremden Bibliotheken und keine Daten: SHA-256, HMAC und die Signatur (AWS SigV4) rechnet das Paket selbst.
set -euo pipefail
: "${WASI_SDK:?WASI_SDK fehlt}"
CODE="$(cd "$(dirname "$0")" && pwd)"
"$WASI_SDK/bin/clang++" --target=wasm32-wasip1 -O2 -Wall -Werror -fno-exceptions -mexec-model=reactor \
  "$CODE/sicherung.cpp" -Wl,--import-memory -Wl,--strip-all -o "$CODE/modul.wasm"

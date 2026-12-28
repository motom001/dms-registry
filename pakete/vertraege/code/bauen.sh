#!/usr/bin/env bash
# Baut code/modul.wasm (die CI ruft das über werkzeuge/bauen.py auf; WASI_SDK zeigt auf das WASI-SDK, BAU auf einen
# Arbeitsordner außerhalb des Pakets, BASIS_KIT auf den Baukasten, werkzeuge/baukasten/). Keine fremden Bibliotheken. Danach – wenn ein C++-Compiler da ist – die
# Tests der Berechnung nativ (tests/berechnung_test.cpp).
set -euo pipefail
: "${WASI_SDK:?WASI_SDK fehlt}" "${BAU:?BAU fehlt}" "${BASIS_KIT:?BASIS_KIT fehlt}"
CODE="$(cd "$(dirname "$0")" && pwd)"
"$WASI_SDK/bin/clang++" --target=wasm32-wasip1 -O2 -Wall -Werror -fno-exceptions -mexec-model=reactor \
  -Wl,--import-memory -Wl,--strip-all -o "$CODE/modul.wasm" -DKIT_DMS -I "$BASIS_KIT" "$CODE/vertraege.cpp" -x c "$BASIS_KIT"/*.c
if command -v c++ >/dev/null 2>&1; then
  c++ -std=c++17 -O2 -Wall -Werror -I "$CODE" "$CODE/../tests/berechnung_test.cpp" -o "$BAU/vertraege_test"
  "$BAU/vertraege_test" >"$BAU/vertraege_test.log" || { cat "$BAU/vertraege_test.log"; exit 1; }
  echo "  Berechnung: $(grep -c '^ok' "$BAU/vertraege_test.log") Prüfungen bestanden"
fi

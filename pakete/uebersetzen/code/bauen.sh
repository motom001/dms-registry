#!/usr/bin/env bash
# Baut code/modul.wasm (mit SIMD) und legt die Modelle Deutsch ↔ Englisch nach code/daten/ (die CI ruft das über
# werkzeuge/bauen.py auf). WASI_SDK zeigt auf das WASI-SDK, BAU auf einen Arbeitsordner außerhalb des Pakets.
#
# Die Modelle kommen aus dem öffentlichen Speicher von Mozilla (dort holt sie auch Firefox ab), jede Datei mit fester
# SHA-256. Der Pfad enthält die Kennung des Trainings, ein neuer Stand bekommt also einen neuen Pfad.
set -euo pipefail
: "${WASI_SDK:?WASI_SDK fehlt}" "${BAU:?BAU fehlt}"
CODE="$(cd "$(dirname "$0")" && pwd)"
GEMEINSAM="$CODE/../../../gemeinsam/uebersetzen"

"$WASI_SDK/bin/clang++" --target=wasm32-wasip1 -std=c++17 -O3 -msimd128 -Wall -Wextra -Werror -fno-exceptions -mexec-model=reactor \
  "$CODE/uebersetzen.cpp" -Wl,--import-memory -Wl,--strip-all -o "$CODE/modul.wasm"

bash "$GEMEINSAM/modelle.sh" "$CODE/modelle.txt" "$BAU" "$CODE/daten"

# Text zerlegen und zusammensetzen – nativ geprüft, wenn ein C++-Compiler da ist.
if command -v c++ >/dev/null 2>&1; then
  c++ -std=c++17 -O2 -Wall -Wextra -Werror -I "$CODE" "$CODE/../tests/text_test.cpp" -o "$BAU/text_test"
  "$BAU/text_test" >"$BAU/text_test.log" || { cat "$BAU/text_test.log"; exit 1; }
  echo "  Text zerlegen: $(grep -c '^ok' "$BAU/text_test.log") Prüfungen bestanden"
fi

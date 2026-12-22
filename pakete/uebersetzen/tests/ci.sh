#!/usr/bin/env bash
# Tests in der CI, nachdem werkzeuge/bauen.py das Paket mit den echten Modellen gebaut hat (code/modul.wasm, code/daten/).
set -euo pipefail
node "$(cd "$(dirname "$0")" && pwd)/modul_test.mjs"

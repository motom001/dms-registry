#!/usr/bin/env bash
# Alle Tests des Pakets: Modul bauen, mit einer Nachbildung des DMS und eines S3-Servers prüfen und – wenn docker da
# ist – gegen den S3-Testserver (versitygw im Container, siehe tests/ci.sh).
#
#   pakete/sicherung_s3/tests/pruefen.sh
#
# Braucht: node; WASI_SDK (sonst lädt werkzeuge/wasi-sdk.sh es); für den Testserver docker.
set -euo pipefail
PAKET="$(cd "$(dirname "$0")/.." && pwd)"
WURZEL="$(cd "$PAKET/../.." && pwd)"
export WASI_SDK="${WASI_SDK:-$("$WURZEL/werkzeuge/wasi-sdk.sh")}"
bash "$PAKET/code/bauen.sh"
bash "$PAKET/tests/ci.sh"

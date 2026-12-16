#!/usr/bin/env bash
# Tests in der CI, nachdem werkzeuge/bauen.py das Modul gebaut hat:
#   1. modul_test.mjs – Nachbildung des DMS und eines S3-Servers im Speicher (Unterschrift, Prüfsummen, Rechte, Fehler)
#   2. server_test.mjs – gegen einen echten S3-kompatiblen Testserver: versitygw (Apache-2.0) im Container, nur auf
#      127.0.0.1, mit Zugangsdaten, die hier zufällig entstehen. Hochladen, Abbruch + Wiederholung, Prüfung, falsche
#      Prüfsumme, minimale Rechte (eigener Benutzer mit Bucket-Policy wie im README).
# Ohne docker (lokal) entfällt Teil 2 mit Hinweis; in der CI (CI=true) ist er Pflicht.
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
node "$HIER/modul_test.mjs"

# versitygw v1.12.0, festgehalten über den Digest des Images.
BILD="versity/versitygw@sha256:6c597c8e9f7aa4ea25ebc1c414349949d1b385a08eac84705e1ec2a876bb8158"
if ! docker info >/dev/null 2>&1; then
  if [ "${CI:-}" = true ]; then echo "::error::docker fehlt – der Test gegen den S3-Testserver ist in der CI Pflicht"; exit 1; fi
  echo "# docker fehlt – Test gegen den S3-Testserver übersprungen"; exit 0
fi
zufall() { node -e "console.log(require('node:crypto').randomBytes(18).toString('base64url'))"; }
ZUGANG="ablago-test-root"; GEHEIM="$(zufall)"; NUR="ablago-nur-hochladen"; NUR_GEHEIM="$(zufall)"
NAME="ablago-s3-test-$$"
PORT="${S3_TEST_PORT:-17070}"
trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
docker run -d --name "$NAME" -p "127.0.0.1:$PORT:7070" --tmpfs /daten:rw,mode=1777 --tmpfs /iam:rw,mode=1777 "$BILD" \
  --access "$ZUGANG" --secret "$GEHEIM" --iam-dir /iam posix /daten >/dev/null
for _ in $(seq 1 60); do
  curl -s -o /dev/null "http://127.0.0.1:$PORT/" && break
  sleep 1
done
docker exec "$NAME" versitygw admin -a "$ZUGANG" -s "$GEHEIM" --er http://127.0.0.1:7070 create-user -a "$NUR" -s "$NUR_GEHEIM" -r user >/dev/null
S3_ADRESSE="http://127.0.0.1:$PORT" S3_ZUGANG="$ZUGANG" S3_GEHEIM="$GEHEIM" S3_NUR_ZUGANG="$NUR" S3_NUR_GEHEIM="$NUR_GEHEIM" \
  node "$HIER/server_test.mjs"

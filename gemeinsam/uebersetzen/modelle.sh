#!/usr/bin/env bash
# Holt Übersetzungsmodelle für „Übersetzen“ und seine Zusatzsprachen (Aufruf aus code/bauen.sh):
#   modelle.sh <modelle.txt> <BAU> <code/daten>
#
# Die Modelle stammen aus Firefox Translations und liegen im öffentlichen Speicher von Mozilla. Jede Zeile in modelle.txt:
#   <SHA-256 der .gz-Datei> <Pfad im Speicher> <Name in code/daten>
# Der Pfad enthält die Kennung des Trainings: Ein neuer Stand hat einen neuen Pfad. Verzeichnis aller Modelle:
# https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/db/models.json
set -euo pipefail
LISTE="$1" BAU="$2" DATEN="$3"
QUELLE=https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data

mkdir -p "$BAU/modelle" "$DATEN"
while read -r sha pfad name; do
  case "$sha" in ''|'#'*) continue ;; esac
  gz="$BAU/modelle/$sha.gz"
  if ! echo "$sha  $gz" | sha256sum -c --quiet --status - 2>/dev/null; then
    curl -fsSL --retry 3 -o "$gz" "$QUELLE/$pfad"
    echo "$sha  $gz" | sha256sum -c --quiet -
  fi
  gzip -dc "$gz" > "$DATEN/$name"
done < "$LISTE"

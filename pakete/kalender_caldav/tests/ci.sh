#!/usr/bin/env bash
# Tests in der CI, nachdem werkzeuge/bauen.py das Modul gebaut hat: Abgleich, Aufräumen und „Verbindung prüfen“ mit einer
# Nachbildung von Ablago (GET /termine mit den Rechten der Person) und eines CalDAV-Servers im Speicher (Discovery,
# MKCALENDAR, UID nur einmal je Kalender, Fehler, Fortsetzung).
set -euo pipefail
node "$(cd "$(dirname "$0")" && pwd)/modul_test.mjs"

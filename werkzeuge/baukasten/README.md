# Baukasten für Pakete mit Code

Kleine Grundlage in C aus der Basis-App (`@basis-app/packages`, Ordner `kit/`): JSON lesen und schreiben, Text mit Grenze, Protokoll, Ergebnis und Antwort. Sie wird in das Modul des Pakets hineinübersetzt. Anleitung: [Der Baukasten für Pakete mit Code](https://github.com/motom001/basis-app/blob/main/docs/guides/code-kit.de.md). Beispiel hier: `pakete/leerseiten`.

- **Bauen:** `werkzeuge/bauen.py` nennt `code/bauen.sh` den Ordner in `BASIS_KIT` und holt ihn beim ersten Mal mit `npm ci`. In `bauen.sh` kommt dazu: `-DKIT_DMS -I "$BASIS_KIT"` und, bei C++ als Letztes, `-x c "$BASIS_KIT"/*.c`.
- **Testen:** `laeufer.mjs` lässt das gebaute Modul im echten Paket-Läufer laufen; der Test beantwortet nur die API.
- **Neue Fassung:** Die Version steht in `package.json`. Veröffentlichte Pakete ändert sie nicht; ein Paket bekommt sie mit seiner nächsten Version.

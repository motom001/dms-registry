# Übersetzungsmodelle holen (gemeinsam)

Lädt beim Bau die Modelle für das Paket [Übersetzen](../../pakete/uebersetzen/) und seine Zusatzsprachen
(`pakete/uebersetzen.<sprache>/`, dms-registry #117).

| Datei | Inhalt |
| --- | --- |
| `modelle.sh` | `modelle.sh <modelle.txt> <BAU> <code/daten>`: lädt jedes Modell aus der Liste aus Mozillas öffentlichem Speicher, prüft es gegen die SHA-256 und entpackt es nach `code/daten/`. Stimmt eine Prüfsumme nicht, bricht der Bau ab |
| `zusatz.c` | das Modul der Zusatzsprachen: Es tut nichts, denn sie liefern nur Modelle; übersetzt wird im Paket „Übersetzen“ |

Ändert sich hier etwas, baut die CI alle diese Pakete neu (`werkzeuge/bauen.py --geaendert`) und lässt ihre Tests laufen.
Veröffentlicht wird die Änderung mit der nächsten Version des jeweiligen Pakets.

Lizenz: Apache-2.0 wie das Repository. Die Modelle stehen unter der MPL-2.0.

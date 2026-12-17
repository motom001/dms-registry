# Messung „ohne Kopf“ (DMS #1712)

Vergleicht Vektoren aus dem ganzen Text mit Vektoren aus dem Text ohne Kopf (`textOhneKopf` aus Ablago) am Satz „Lebensläufe“ ([motom001/dms-grundlagen](https://github.com/motom001/dms-grundlagen), Ordner `demodaten/`). Nicht Teil der CI. Ergebnis: README des Pakets, Abschnitt „Messung“.

Der Text kommt aus den PDFs (`pdftotext`, nur Dokumente mit Textebene), der Kopf fällt mit `textOhneKopf` aus einem Ablago-Checkout weg; als Haushalt zählen die Personas und ihre Mitbewohner. Ausgewertet wird mit `../../../ki_aehnlich/tests/modellvergleich/auswerten.py` (Paket KI lokal – Ähnlichkeit als Bezug).

```sh
DMS=…/dms SATZ=…/dms-grundlagen/demodaten AUS=. npx --prefix "$DMS" tsx export.mts   # → satz.json, satz-ohnekopf.json
# je Satz und Paket Vektoren (modul.mjs aus ../../../ki_aehnlich/tests/modellvergleich; für dieses Paket mit
# daten modell.dat, normal.dat, vokabular.dat, paket ki_aehnlich2 und art dokument/suche), dann als <name>.npz:
DATEN=… MODUL=… python3 …/ki_aehnlich/tests/modellvergleich/auswerten.py ganz ohnekopf
```

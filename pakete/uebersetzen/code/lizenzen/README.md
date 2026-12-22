# Fremdes im Paket

Das Modul (`code/*.cpp`, `code/*.h`) ist eigener Code unter Apache-2.0. Es enthält keinen Code aus Bergamot, Marian oder
SentencePiece, liest aber deren Dateiformate. Die Daten in `code/daten/` lädt der Bau unverändert von Mozilla, jede Datei
mit fester SHA-256 (`code/modelle.txt`):

| Was | Herkunft | Lizenz |
| --- | --- | --- |
| Modelle (`*.modell`), Wortauswahl (`*.auswahl`) und Wortteile (`*.wortteile`) Deutsch ↔ Englisch | [Firefox Translations](https://github.com/mozilla/translations) von Mozilla | MPL-2.0 (`MPL-2.0.txt`) |

Die Zusatzpakete `uebersetzen.<sprache>` enthalten nur solche Daten und stehen deshalb ganz unter der MPL-2.0.

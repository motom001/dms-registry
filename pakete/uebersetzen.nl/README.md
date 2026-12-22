# Übersetzen – Niederländisch

Dieses **Zusatzpaket** bringt dem Paket [Übersetzen](../uebersetzen/) Niederländisch bei. Danach zeigt **Übersetzung anzeigen** niederländische Briefe, Notizen und Felder in deiner Sprache. Wer Ablago auf Niederländisch nutzt, liest damit deutsche und englische Texte auf Niederländisch.

Das Paket enthält nur die Modelle Niederländisch → Englisch und Englisch → Niederländisch (Download etwa 52 MB) und ein Modul, das nichts tut. Zwischen Niederländisch und einer anderen Sprache als Englisch übersetzt Ablago in zwei Schritten über Englisch. Das dauert doppelt so lange, und feine Unterschiede wie Du und Sie können dabei verloren gehen.

Installiere nur die Sprachen, die ihr braucht: Der Paket-Läufer hält die Modelle ständig im Arbeitsspeicher (Zahlen im [README von Übersetzen](../uebersetzen/README.md#zeit-und-speicher)).

## Rechte und Netzwerkzugriff

Bei der Installation zeigt Ablago:

- **kein Zugriff auf Netzwerk und Internet**
- keine Rechte an Mappen und Dokumenten, keine Ereignisse

Das Paket Übersetzen liest die Modelle, weil dieses Paket von ihm abhängt.

## Voraussetzungen

- Ablago **0.229.0** oder neuer
- Paket **Übersetzen 1.0.0** oder neuer (kommt als Abhängigkeit mit)

## Lizenz und Herkunft

Die Modelle stammen aus [Firefox Translations](https://github.com/mozilla/translations) von Mozilla und stehen unter der **MPL-2.0** (siehe `LICENSE`), das Paket ebenso. Die CI lädt sie beim Bau aus Mozillas öffentlichem Speicher und prüft jede Datei gegen ihre SHA-256; Pfade und Prüfsummen stehen in [`code/modelle.txt`](code/modelle.txt).

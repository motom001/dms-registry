# Ein Paket beitragen

**Deutsch** · [English](CONTRIBUTING.en.md)

**Issues und Pull Requests sind auf Deutsch oder Englisch willkommen.** Bei Abweichungen zwischen deutscher und englischer Fassung gilt die deutsche.

1. **Issue anlegen** – als User Story: „Als … möchte ich ein Paket …, damit …“, mit Akzeptanzkriterien. Für einen **Fehler oder Wunsch zu einem bestehenden Paket** nimm die Vorlage „Fehler oder Wunsch zu einem Paket“ – dort wählst du das Paket aus (auf jeder Paketseite der Katalog-Webseite gibt es dafür einen Link).
2. **Freigabe abwarten.** Aufgenommen wird nur, was im Status *Backlog* oder weiter steht. Neue Issues beginnen als *Draft*; Collaborators schieben sie nach *Backlog*, wenn sie geklärt sind. Ein Pull Request zu einem Issue im *Draft* geht automatisch zurück in den Entwurf ([Wo ein Issue steht](https://github.com/motom001/dms/blob/main/CONTRIBUTING.md#wo-ein-issue-steht)). Hast du das Issue selbst angelegt, fragen wir dich nach der Umsetzung, ob dein Problem gelöst ist ([Abnahme](https://github.com/motom001/dms/blob/main/CONTRIBUTING.md#abnahme-bei-meldungen-von-außen)).
3. **Forken, Paket anlegen:** `werkzeuge/neues-paket.sh <id> "<Name>"` kopiert die Vorlage nach `pakete/<id>/`.
4. **Ausfüllen:** `manifest.yaml`, `README.md`, `LICENSE` (Jahr und Name), `CHANGELOG.md`, Inhalte unter `inhalt/`, Erwartungen unter `tests/`. Beispiele stehen als Kommentare in der Vorlage. Als `herausgeber` nennst du deinen eigenen, z. B. `io.github.<dein-github-name>` ([REGELN.md](REGELN.md#herausgeber)). Nutzt dein Paket einen Dienst im Internet, nenne Anbieter, Kosten und wohin die Daten gehen ([REGELN.md](REGELN.md#dienste)); ein fertiges Beispiel ist [`pakete/fahrzeuge.kba`](pakete/fahrzeuge.kba).
5. **Prüfen:** `python3 werkzeuge/pruefen.py pakete/<id>` (braucht `pip install --require-hashes -r werkzeuge/requirements.txt`). Dieselbe Prüfung läuft im Pull Request.
6. **Pull Request** mit `Closes #…`. Jeder Commit trägt ein `Signed-off-by:` (`git commit -s`). Damit bestätigst du nach dem [Developer Certificate of Origin](https://developercertificate.org/), dass du den Beitrag unter der Lizenz des Pakets einbringen darfst. Beim **ersten Pull Request** stimmst du außerdem einmalig dem [Contributor License Agreement (CLA)](https://github.com/motom001/dms-grundlagen/blob/main/mitmachen/cla.md) zu: Ein Bot fragt im Pull Request danach, du antwortest mit einem Satz. Das gilt dann für alle Ablago-Repositories.
7. **Pflege:** Trage dich in `.github/CODEOWNERS` für dein Paket ein. Du kümmerst dich um Fehler und neue Ablago-Versionen; der Maintainer gibt frei und mergt.

Beiträge zu Werkzeugen, Schemas, Webseite und Vorlage stellst du unter die [Apache-2.0](LICENSE) dieses Repositorys. Bitte keine echten Dokumente oder persönlichen Daten committen.

Fragen gern im Issue. Wie die Arbeit an Ablago selbst läuft, steht im [Entwicklerhandbuch](https://help.ablago.app/entwickler/aktuell/).

Für den Umgang miteinander gilt unser [Verhaltenskodex](CODE_OF_CONDUCT.md).

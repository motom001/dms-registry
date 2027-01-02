# FacturFlow – E-Rechnung prüfen

Die Ergänzung zum Paket **Rechnungen und Bestellungen** prüft angehängte elektronische Rechnungen (**XRechnung 3.0**, **ZUGFeRD 2.3**, **Factur-X**, **EN 16931 CII** und **UBL 2.1**) – sowohl reine XML-Dateien als auch hybride PDF/A-3-Dateien mit eingebettetem XML – über deinen **selbst gehosteten FacturFlow-Dienst**.

Das Paket enthält keine fest verdrahtete Cloud-Adresse und benötigt kein Konto.

## Was das Paket prüft

- **Format- und Profil-Erkennung:** CII (ZUGFeRD / Factur-X), UBL 2.1, XRechnung 3.0 sowie eingebettetes XML in PDF/A-3 (`factur-x.xml`, `zugferd-invoice.xml`, `xrechnung.xml`).
- **EN 16931 Geschäftsregeln:** Pflichtfelder (BT-1, BT-2, BT-3, BT-5, BT-27, BT-44, BT-109, BT-110, BT-112, BT-115), Rechenregeln (BR-CO-10, BR-CO-13, BR-CO-14, BR-CO-15, BR-CO-16), Gutschriften (TypeCode 381), Rabatte/Zuschläge (BT-107, BT-136), Anzahlungen (BT-113) und deutsche XRechnung-Regeln (BR-DE-15 Leitweg-ID u. a.).
- **Sicherheitsgrenzen:** Schutz vor XML-Entitäten (XXE) und Größenbegrenzung auf 5 MB pro Dokument.

## Selbst gehosteten Dienst starten (MIT-Lizenz)

Der Prüf-Kern ist unter der MIT-Lizenz frei verfügbar ([iix-ai/facturflow-einvoice-sdk](https://github.com/iix-ai/facturflow-einvoice-sdk)) und läuft ohne externe Abhängigkeiten vollständig lokal:

```bash
# Option 1: Docker (im selben Docker-Netz wie Ablago, damit http://facturflow:8090 erreichbar ist)
git clone https://github.com/iix-ai/facturflow-einvoice-sdk.git
cd facturflow-einvoice-sdk
docker build -f Dockerfile.validator -t facturflow-validator .
docker run -d --name facturflow --network <dein-ablago-netz> --restart unless-stopped -p 8090:8090 facturflow-validator
```

```bash
# Option 2: Python 3.9+ (keine externen Pakete)
pip install "git+https://github.com/iix-ai/facturflow-einvoice-sdk.git#subdirectory=python"
facturflow serve --host 127.0.0.1 --port 8090
```

Der Dienst stellt zwei Endpunkte bereit:
- `GET /health` – Status und Engine-Version (für **Verbindung testen**)
- `POST /api/v1/validate` – prüft XML oder PDF/A-3 ausschließlich im Arbeitsspeicher ohne eigene Netzverbindungen

## Einrichtung in Ablago

1. Öffne **Werkbank → Pakete → FacturFlow – E-Rechnung prüfen → Einstellungen**.
2. Trage unter **Dienst-Adresse** die Adresse deines Dienstes ein (z. B. `http://facturflow:8090` im selben Docker-Netz) und bestätige sie.
3. Klicke auf **Verbindung testen** – das Paket ruft `GET /health` auf und meldet Erreichbarkeit und Antwortzeit.
4. Öffne eine Rechnung mit angehängter XML- oder PDF-Datei und wähle im Menü **Mappe → E-Rechnung prüfen (EN 16931)**.
5. Im ersten Schritt zeigt Ablago die ausgewählte Datei und die Zieladresse an. Erst nach Klick auf **Prüfen** wird die Datei gesendet.

## Datenschutz, Rechte und Netz

- **Rechte:** Das Paket liest ausschließlich Rechnungen (`rechnung_bestellung:rechnung`) und deren angehängte Dokumente (`dokumente: lesen`), um die von dir gewählte Datei an deinen konfigurierten Dienst zu übermitteln. Es ändert keine Mappen oder Dokumente und protokolliert keine Dokumentinhalte oder Schlüssel.
- **Netz:** Das Paket hat keine festen Zieladressen (`netz: []`). Ablago erlaubt Netzverbindungen ausschließlich zu der Dienst-Adresse, die ein Administrator in den Einstellungen eingetragen und freigegeben hat.
- **Lokaler Betrieb:** Bei Betrieb des MIT-Dienstes im eigenen Netz verlassen keine Rechnungsdaten dein Haus. Wenn du stattdessen einen eigenen oder externen HTTP-Endpunkt einträgst, gelten dessen Datenschutz- und Nutzungsbedingungen.

## Voraussetzungen

- Ablago ab Version 0.359.0
- Paket **Rechnungen und Bestellungen** ab 1.17.0
- Laufender FacturFlow-Prüfdienst (selbst gehostet oder kompatibler Endpunkt)

## Keine Gewähr

Die technische EN 16931-Prüfung unterstützt bei der Qualitätssicherung eingehender und ausgehender E-Rechnungen, ersetzt jedoch keine steuerliche oder rechtliche Beratung.

## Pflege

Fehler und Wünsche zu diesem Paket oder dem Prüfdienst bitte zuerst als Issue unter [iix-ai/facturflow-einvoice-sdk](https://github.com/iix-ai/facturflow-einvoice-sdk/issues) melden.

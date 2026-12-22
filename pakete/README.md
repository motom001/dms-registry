# Pakete

Ein Ordner je Paket, benannt nach der Paket-Id. Neue Pakete legst du mit `werkzeuge/neues-paket.sh` aus der [Vorlage](../vorlage) an.

| Paket | Inhalt | Pfleger |
| --- | --- | --- |
| [basis](basis) | Mappentypen Organisation, Niederlassung, Person und Ablageort mit Sichten | @motom001 |
| [bildformate](bildformate) | Vorschaubild und Volltext für TIFF-Scans (auch mehrseitig), WebP, GIF und BMP – wandelt sie in PDF, JPEG oder PNG (mit Code) | @motom001 |
| [pdfa](pdfa) | PDF/A – legt zu jedem Dokument ein durchsuchbares PDF/A für die Langzeitaufbewahrung ab, Textebene genau auf den Wörtern; das Original bleibt (mit Code) | @motom001 |
| [office_email](office_email) | Office und E-Mail – Volltext für Word, Excel, PowerPoint, OpenDocument, RTF, Text und E-Mails (.eml, .msg); Makros werden nie ausgeführt (mit Code) | @motom001 |
| [haushalt](haushalt) | Konto, Vertrag, Versicherung, Steuerjahr, Ausweis & Urkunde und mehr – mit Fristen und Ansichten | @motom001 |
| [haus](haus) | Immobilie, Wartung und Zählerstand – mit Fristen für fällige Wartungen | @motom001 |
| [fahrzeuge](fahrzeuge) | Fahrzeug und Werkstattrechnung – mit HU-Frist | @motom001 |
| [vermietung](vermietung) | Mietobjekt, Wohnung, Mietvertrag, Nebenkostenabrechnung und Ausgaben – mit Fristen für Abrechnung, Mieterhöhung und Vertragsende | @motom001 |
| [ki_aehnlich](ki_aehnlich) | KI lokal – ähnliche Dokumente und Suche mit eigenen Worten, mit einem kleinen Embedding-Modell im Paket-Läufer, ohne Netz (mit Code) | @motom001 |
| [ki_assistent](ki_assistent) | KI-Assistent – „Frag deine Ablage“ mit einem KI-Dienst, den du betreibst oder wählst (z. B. Ollama), Adapter für OpenAI-kompatible Dienste (mit Code) | @motom001 |
| [texterkennung](texterkennung) | Die Texterkennung von Ablago: Text in Scans und Bildern erkennen – Sprache automatisch je Seite (auch Mischseiten), Seiten aufrichten, lange Dokumente abschnittsweise (mit Code) | @motom001 |
| [texterkennung.fra](texterkennung.fra) | Französisch für die Texterkennung – Muster für weitere Sprachen (mit Code, nur Sprachdaten) | @motom001 |
| [uebersetzen](uebersetzen) | Übersetzen – Briefe, Notizen und Felder auf Knopfdruck in der eigenen Sprache lesen, mit den Modellen von Firefox Translations auf dem Gerät, ohne Netz; Deutsch und Englisch (mit Code) | @motom001 |
| [uebersetzen.fr](uebersetzen.fr), [uebersetzen.es](uebersetzen.es), [uebersetzen.it](uebersetzen.it), [uebersetzen.nl](uebersetzen.nl), [uebersetzen.pl](uebersetzen.pl), [uebersetzen.tr](uebersetzen.tr) | Zusatzsprachen für Übersetzen: Französisch, Spanisch, Italienisch, Niederländisch, Polnisch, Türkisch (mit Code, nur Modelle) | @motom001 |
| [sprache_fr](sprache_fr), [sprache_nl](sprache_nl), [sprache_es](sprache_es), [sprache_it](sprache_it), [sprache_tr](sprache_tr), [sprache_pl](sprache_pl) | Sprachpakete Französisch, Niederländisch, Spanisch, Italienisch, Türkisch, Polnisch – nur Texte, erste Welle maschinell übersetzt (Anmeldung, Start, Notfallzugang, Seitenrahmen, Beschriftungen von Basis) | @motom001 |
| [trennblatt](trennblatt) | Sammelscan per Barcode-Trennblatt in mehrere Posts teilen, Archivnummer aus dem Aufkleber (mit Code) | @motom001 |

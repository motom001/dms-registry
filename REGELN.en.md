# Rules for packages

[Deutsch](REGELN.md) · **English**

> This is a translation. If the German and English versions differ, the German version ([REGELN.md](REGELN.md)) applies.

## Licences

Every package is licensed under one of these open source licences (identifier according to [SPDX](https://spdx.org/licenses/), written like this in `manifest.yaml` under `lizenz`):

`MIT`, `Apache-2.0`, `BSD-2-Clause`, `BSD-3-Clause`, `MPL-2.0`, `LGPL-3.0-or-later`, `GPL-3.0-or-later`, `AGPL-3.0-or-later`, `CC0-1.0` (only for pure configuration)

**Template texts** may additionally be under `CC-BY-4.0` or `CC0-1.0` (see [Text templates](#text-templates)).

The full licence text is in the package folder as `LICENSE`. Third-party code in the package needs a compatible licence and a note in the README.

## Allowed

- Mappe types, views, roles, sample Mappen
- Labels per language on Mappe types, fields, choice values, tabs and views (see [Labels per language](#labels-per-language))
- Language packages: further languages for Ablago, texts only (see [Language packages](#language-packages))
- Views across **all Mappe types** with `typen: ["*"]` – including future ones, e.g. a "Favoriten" view (alone in `typen`, from Ablago 0.182.0, `dms: ">=0.182.0"`)
- Word lists: synonyms for the search (see [Word lists](#word-lists))
- Ready-made automations (see [Automations](#automations))
- Automation templates for the “Folder” menu, with tasks and notifications only (see [Automation templates](#automation-templates))
- Code that works through Ablago API (as soon as the package runner is available)
- Access to the network/internet only to addresses listed in the manifest (`code.netz`) whose purpose the README explains. Without `code.netz`, a package has no access to the network or the internet. Who runs the service behind the address and what it costs is stated under `dienst` (see [Services on the internet](#dienste)).

## Forbidden

- **Ready-made binaries** of any kind (`.wasm`, `.so`, `.dll`, `.exe`, `.jar`, `.bin` …). They are built in the CI from source code.
- Obfuscated or minified source code
- Telemetry, tracking, advertising
- Hidden costs: subscriptions or other costs of a service that are not stated in the manifest and on the provider’s website
- Access to the network/internet to addresses not listed in the manifest – except to the service address the administrator enters and confirms in a setting of type `adresse`
- A preset service address of an external provider (cloud) – not even as `beispiel`
- More permissions than necessary, e.g. write access where read access is enough
- Real personal data in samples, example documents, tests or screenshots
- Deleting fields, tabs or Mappen during an update (a text field replaced by a reference with `aus_text` may leave the package – see [Turning text into a reference](#turning-text-into-a-reference))

## How administrators see the permissions

Before installation, Ablago shows the permissions of a package with code, and the catalogue website does the same. The wording is German:

- „Mappen lesen: …“ (read Mappen), „Mappen anlegen und ändern: …“ (create and change Mappen), „Dokumente lesen“ (read documents) or „Dokumente lesen und Volltext schreiben“ (read documents and write full text)
- „Vektoren zu Dokumenten speichern und ähnliche Dokumente finden (dms:vektoren)“ (store vectors for documents and find similar documents) – only with `code.rechte.schnittstellen` and `dms: ">=0.122.0"`
- „Fragen an die Ablage beantworten („Frag deine Ablage“) – nur aus Ausschnitten, die Ablago mitgibt (dms:antworten)“ (answer questions about the files, only from excerpts Ablago passes along) – only with `code.rechte.schnittstellen` and `dms: ">=0.124.0"`
- „Felder aus Dokumenten vorschlagen („Aus Dokument ausfüllen“) – nur aus dem Text, den Ablago mitgibt (dms:erkennen)“ (suggest fields from documents for “fill from document”, only from the text Ablago passes along) – only with `code.rechte.schnittstellen` and `dms: ">=0.125.0"`
- „Texterkennung für Scans und Bilder übernehmen – Ablago meldet Dokumente ohne Text und zeigt „wartet auf Texterkennung“, bis das Paket den Volltext schreibt (dms:texterkennung)“ (take over text recognition for scans and images – Ablago reports documents without text and shows „waiting for text recognition“ until the package writes the full text) – only with `code.rechte.schnittstellen`, `dokumente: schreiben` and `dms: ">=0.133.0"`
- „Dateien umwandeln, die Ablago nicht selbst lesen kann – das Paket liest die Originaldatei und liefert eine Fassung (PDF, PNG oder JPEG) für Vorschaubild und Volltext; das Original bleibt unverändert (dms:umwandeln): TIFF, WebP, …“ (convert files Ablago cannot read itself – the package reads the original file and returns a version as PDF, PNG or JPEG for thumbnail and full text; the original stays unchanged) – only with `code.rechte.schnittstellen`, `code.umwandeln`, the event `datei.umwandeln`, `dokumente: lesen` and `dms: ">=0.137.0"` (see [Converting files](#converting-files))
- „Volltext für Dateien liefern, die Ablago nicht selbst lesen kann – das Paket liest die Datei und schreibt nur ihren Volltext; Dokumente ändern, ersetzen oder löschen kann es nicht (dms:volltext): Word, E-Mail, …“ (deliver the full text of files Ablago cannot read itself – the package reads the file and writes only its full text; it cannot change, replace or delete documents) – only with `code.rechte.schnittstellen`, `code.volltext`, the event `datei.volltext`, `dokumente: lesen` and `dms: ">=0.145.0"` (see [Text only](#text-only))
- „Mappentyp vorschlagen („Wohin gehört das?“) – nur aus dem Anfang des Dokuments und der Liste der Mappentypen, die Ablago mitgibt (dms:klassifizieren)“ (suggest a folder type, “where does this belong?”, only from the start of the document and the list of folder types Ablago passes along) – only with `code.rechte.schnittstellen` and `dms: ">=0.226.0"`; call and answer in the developer handbook under [Suggest a folder type](https://help.ablago.app/entwickler/aktuell/pakete-code/#klassifizieren)
- „Inhalte übersetzen – auf Knopfdruck bekommt das Paket einen einzelnen Text (Feld, Notiz oder Volltext), den die Person lesen darf, und gibt die Übersetzung zurück; ändern oder speichern kann es nichts (dms:uebersetzen)“ (translate content: at the press of a button the package gets a single text the person may read and returns the translation; it cannot change or store anything) – only with `code.rechte.schnittstellen` and `dms: ">=0.204.0"`; call and answer in the developer handbook under [Translate content](https://help.ablago.app/entwickler/aktuell/pakete-code/#inhalte-ubersetzen)
- „Markiert leere Seiten in neuer Post – löscht nichts; weggelassen werden sie erst, wenn jemand die Post in eine Mappe übernimmt (dms:leerseiten)“ (marks blank pages in new post – deletes nothing; they are only left out when someone files the post into a folder) – only with `code.rechte.schnittstellen`, `code.rechte.lesen` with `dms:post` (or `*`), `dokumente: lesen` and `dms: ">=0.255.0"`; the call is in the developer manual under [Marking blank pages](https://help.ablago.app/entwickler/aktuell/pakete-code/#leerseiten)
- „Legt beim Teilen einer Post Anlagen an – nur in den Posts, die dabei entstehen, an deren Dokument (z. B. für ein Trennblatt mit zweitem Barcode) (dms:anlagen)“ (creates attachments when splitting a post – only in the posts created by the split, on their document, e.g. for a separator sheet with a second barcode) – only with `code.rechte.schnittstellen`, `code.rechte.lesen` and `code.rechte.schreiben` with `dms:post` (or `*`), `dokumente: schreiben` and `dms: ">=0.264.0"`; the call is in the developer manual under [Attachments when splitting a post](https://help.ablago.app/entwickler/aktuell/pakete-code/#anlagen)
- „Archivfassung (PDF/A) ablegen – das Paket liest Dokumente mit ihrem Volltext und den Wortpositionen und legt daneben ein durchsuchbares PDF/A ab; das Original bleibt unverändert, ändern, ersetzen oder löschen kann es nichts (dms:archivfassung): PDF, JPEG, PNG, …“ (store an archival copy (PDF/A) – the package reads documents with their full text and word positions and stores a searchable PDF/A next to them; the original stays unchanged, it cannot change, replace or delete anything) – only with `code.rechte.schnittstellen`, `code.archivfassung`, the event `datei.archivfassung`, `dokumente: lesen` and `dms: ">=0.149.0"` (see [Archival copy (PDF/A)](#archival-copy-pdfa))
- „Die verschlüsselte Sicherung lesen, um sie außer Haus zu kopieren – kann sie nicht öffnen (kein Schlüssel, keine Inhalte) (dms:sicherung-lesen)“ (read the encrypted backup to copy it off-site – cannot open it: no key, no contents) – only with `code.rechte.schnittstellen`, the event `sicherung.fertig` and `dms: ">=0.142.0"` (see [Off-site backup](#off-site-backup))
- „Sicherungen am Ziel auflisten und verschlüsselt zurückliefern – nur was Ablago anfordert (dms:sicherung-holen)“ (list backups at the destination and deliver them back encrypted – only what Ablago requests) – only together with `dms:sicherung-lesen` and `dms: ">=0.290.0"` (see [Off-site backup](#off-site-backup))
- „kein Zugriff auf Netzwerk und Internet“ (no access to network and internet) or „Zugriff auf Netzwerk/Internet nur zu: …“ (access to network/internet only to: …); with a service address as a setting additionally „der Adresse aus der Einstellung „…“ (trägst du ein und bestätigst sie)“ (the address from the setting „…“, which you enter and confirm)
- „Reagiert auf diese Ereignisse:“ (reacts to these events) with one event per line

They are explained in the administrator manual under [Pakete mit Code](https://help.ablago.app/admin/aktuell/pakete/#rechte-eines-pakets) (packages with code, German). In the README of a package with code, describe in the section „Rechte und Netzwerkzugriff“ (permissions and network access, as in the [template](vorlage/README.md)) what the package may do and why, using the same words.

### What Ablago may do: a package's level { #stufe }

During setup, Ablago decides which packages it may install and update (motom001/dms#1562). It derives a package's level from the manifest; there is no separate field:

| Level | When | In the catalog (`stufe`) |
|---|---|---|
| Templates only | no `code` section | `vorlagen` |
| Helpers that only work here | `code`, but neither `code.netz` nor a service address | `lokal` |
| Helpers with internet | `code.netz` with addresses or a setting of type `adresse` | `netz` |

So that Ablago can sort the packages in the setup assistant without downloading every archive, the catalog lists for every version with code, under `darf`, the fixed targets (`code.netz`), the service addresses, the interfaces and the publisher from the manifest (motom001/dms#2022). When installing, Ablago compares them with the manifest in the archive and stops if they differ.

The questions before installing come from the catalog as well (motom001/dms#2646): the latest version of every package lists its `code` section, folder actions, automations and field names under `fragen`. Ablago uses them to show permissions and settings, downloads the archive only after “Install” and stops if it differs. You do not have to enter anything for this.

The check rejects contradictions: source code under `code/` without a `code` section in the manifest, and a module that calls `dms.netz…` while neither `code.netz` nor a service address names a target. An update that newly goes online moves the package to “with internet” – Ablago only installs it if that is allowed. Say so in the CHANGELOG.

## Services on the internet: provider and costs { #dienste }

A package with a fixed address on the internet (`code.netz`) names the service behind it in the manifest (registry #420). The catalogue and Ablago show the details before anyone installs the package:

```yaml
dienst:
  anbieter: Example Ltd                   # who runs the service: company, public authority or person
  ort: Germany                            # country where the provider is based; German in packages with German texts
  kosten: [freikontingent, abo]
  kostenText:                             # what it costs, in one sentence
    de: 25 Rechnungen im Monat frei, danach 5 € im Monat.
    en: 25 invoices a month free, then €5 a month.
  preise: https://beispiel.example/preise
  datenschutz: https://beispiel.example/datenschutz
  impressum: https://beispiel.example/impressum       # with the provider's name and postal address
  serverstandort: Deutschland             # country of the servers, otherwise nicht_genannt
  daten:                                  # in one sentence, what is sent to the service
    de: Die Rechnung als XML-Datei.
    en: The invoice as an XML file.
  auftragsverarbeitung: https://beispiel.example/avv  # or nicht_noetig
```

- **Mandatory** for every new version with `code.netz`; otherwise `pruefen.py` reports it. If the administrator enters the address (setting of type `adresse`), the details are optional – the provider is not known in advance. Packages without network access do not need them, and `pruefen.py` rejects them there.
- **`kosten`**: `kostenlos` (free; stands alone), `freikontingent` (free up to a limit), `einmalig` (one-off), `abo` (subscription, runs until cancelled), `nutzung` (by request or volume). If anything can cost money, `kostenText` (German and English) and `preise` are mandatory.
- **`impressum`** (registry #432): the page with the provider’s legal name and postal address (imprint). A brand name alone is not enough: whoever sends data has to know who receives it.
- **`serverstandort`:** the country the servers are in; if there are several, all of them. If the provider does not say, use `nicht_genannt` (not stated); the catalogue and Ablago then openly show that the provider does not state it.
- **`daten`:** what the package sends to the service, in one sentence, German and English. The README has the full details.
- **`auftragsverarbeitung`:** if the service processes documents on someone’s behalf, such as invoices or letters, the provider offers a data processing agreement (Art. 28 GDPR), and this is the link to it. If the package only looks something up, for example at a public authority, use `nicht_noetig` (not needed), and the README gives the reason.
- **Open and complete:** the same costs are clearly visible on the provider’s website, with price, term and cancellation. A subscription never starts by itself: neither the package nor the service turns free use into paid use without consent.
- **Free services** without a contract, such as those of public authorities, state the same details; for the costs, `kosten: [kostenlos]` is enough.
- **Changes:** if costs are added or the provider changes, this needs a new version and an entry in the CHANGELOG. Ablago asks on update. If only prices change, a new version with a new `kostenText` is enough.
- **The same for everyone:** these rules also apply to the packages of the Ablago project.
- Older Ablago versions skip the field, so `dms:` does not need to rise.

## Mandatory

- `manifest.yaml`, `README.md`, `LICENSE`, `CHANGELOG.md`, `inhalt/` (empty if need be), `tests/`
- Package id = folder name: lower-case letters, digits, `_`, starts with a letter, at most 40 characters (more than 20 only from Ablago 0.229.0, `dms: ">=0.229.0"`). It may add **one** dot with a suffix of up to 20 characters – for add-ons only (see [Add-ons](#add-ons-ergaenzt)).
- **Publisher** (registry #173, #421, motom001/dms#1084): `herausgeber` names who publishes the package, as a reversed domain – mandatory for every new version (see [Publisher](#herausgeber)). Versions without the field count as `app.ablago` in the catalogue; older Ablago versions skip it.
- **Keys** (folder types, fields, tabs, views, examples, automations) up to 60 characters; more than 40 only from Ablago 0.229.0.
- **An id only once** (registry #173): a new package adds its id to `werkzeuge/ids.txt` in the same pull request. Every id that was ever in the catalogue stays there for good, even if the package is withdrawn. `pruefen.py` rejects a previously used id for a new package, and so does removing a line.
- With every change, a higher version (SemVer) and an entry in `CHANGELOG.md`
- German texts in fields and views; the README in German, additionally in English if you like. English labels (`beschriftungen.en`) are welcome – the bundled packages with Mappe types have them.
- A maintainer for the package in `CODEOWNERS`

## Publisher { #herausgeber }

People who use a package should see whom they trust. Ablago shows the publisher next to the name, and so does the catalogue.

| Publisher | Who uses it | Proof |
|---|---|---|
| `app.ablago` | only the Ablago project | GitHub account in `werkzeuge/plaketten.py` |
| `io.github.<github-name>` | anyone for their own packages; the name is the one in `autor.github`, in lower case | the GitHub account that opens the pull request |
| your reversed domain, e.g. `org.example` | companies, associations and everyone with a domain | you show in the pull request that the domain is yours |

- **Proving a domain:** put a file with your GitHub name at `https://<your-domain>/.well-known/ablago.txt`, or set the same text as a TXT record in the DNS, and say so in the pull request. The maintainer checks it by hand and adds domain and account to [`werkzeuge/herausgeber.yaml`](werkzeuge/herausgeber.yaml). Without an entry `pruefen.py` rejects the package.
- We do not accept names that look like `app.ablago` or another publisher.
- **Add-ons with a dot** in the id (`texterkennung.fra`) always come from the publisher of the main package. To extend someone else’s package, use your own id without a dot and `ergaenzt`.
- **Several packages of your own:** start the ids with the same name – separate packages with an underscore (`mycompany_export`), add-ons to your own main package with a dot (`mycompany.export`). Ids have no hyphens. We do not accept ids that look like the package of another publisher.
- **Changing it:** Ablago accepts no update from a different publisher. The publisher of a package therefore stays the same for as long as the package exists.

**What we check:** source code, permissions, network addresses and details of a package against these rules, for every new version; it is built in our CI from the checked source code. **What we do not check:** a provider’s service itself – what it does with the data, whether it stays available and whether its prices are right. The provider is responsible for that. Being in the catalogue is not a recommendation.

## Settings

- Packages with code **describe** their settings in the manifest (`code.einstellungen`, `code.aktionen`). Ablago shows the form, checks the values, stores them (as part of the backup) and passes them to the package.
- **Credentials only as `geheim`** (secret), never as `text` and never as `standard`. Ablago encrypts secrets and no longer shows them after saving.
- **Service address** (from Ablago 0.124.0, `dms: ">=0.124.0"`): If a package needs a service that every household runs somewhere else (e.g. an AI service), it asks for the address as a setting of type `adresse` instead of a fixed address in `code.netz`. At most one per package, only in a section, **without** `standard` – at most a `beispiel` (example) for a service in the own network (e.g. `http://ollama:11434/v1`). The administrator confirms the address when saving; the package runner lets the package reach only this address. The README explains what is sent there and when.
- Changing settings is the job of Ablago. A package does not store its settings anywhere else itself and does not bring its own user interface for them.
- **Validation rules** (from Ablago 0.286.0, Ablago #996): `laenge_min`/`laenge_max` (whole number from 0) for `text` and `mehrzeilig`; `muster` (regular expression for the **whole** value, at most 300 characters) only for `text`, optionally with `meldung` (at most 200 characters), shown at the field when the value does not match. Ablago checks in the form and when saving, with the same message. Example: `{ schluessel: kennung, name: Customer number, typ: text, laenge_max: 12, muster: "[A-Z]{2}-\\d+", meldung: "Please like “AB-12”." }`.
- **Several languages** (Ablago #1815): sections, lists, fields and actions bring texts in further languages under `beschriftungen.<language>` – on a section `abschnitt` and `hilfe`, on a list `name`, `eintrag` and `hilfe`, on a field `name`, `hilfe`, `meldung`, `optionen` (fixed value → text) and `vorschlaege` (value → text), on an action `name` and `hilfe`. For options the fixed value is what is stored. German is the base text; `beschriftungen.de` exists only for `optionen`. Languages and lengths as under [Labels per language](#labels-per-language). Older Ablago versions skip the field; `dms:` does not need to rise for it. Example: `{ schluessel: bilder, name: Fotos und Bilder, typ: janein, beschriftungen: { en: { name: Photos and images } } }`.
- **Core field types** (from Ablago 0.286.0): `ki_mappentypen` (what the AI may read), `fragen_grenzen` (Ask your archive), `erkennung_standard` (Fill in from document) and `mappenaktionen` (actions in the “Folder” menu on or off). Ablago keeps the value; the package does not receive it. At most once per package, only in a section, without `standard` and `pflicht`. If a package does not name them, Ablago appends them as a section of their own – with the field type the package puts them in the right place with its own heading and help.
- **Own check** (from Ablago 0.286.0): with `code.einstellungen_pruefen: true` Ablago calls the package’s action `einstellungen_pruefen` before saving – at most 10 seconds, without write permissions. The answer `{"fehler": {"<schluessel>": "Sentence"}}` is shown at the field; `{}` means “fine”.
- **Displays** (from Ablago 0.286.0): `code.anzeigen` describes up to 12 figures and states for the package overview (`art`: `zahl`, `anteil`, `text`, `zustand`). The package writes the values to its storage under `anzeige.<schluessel>` – values only, no user interface.
- **Try it out** (from Ablago 0.286.0, Ablago #1004): `code.ausprobieren: { ereignis, dateiarten, hilfe }` shows the “Try it out” tab. The event must be listed in `code.ereignisse`; `dateiarten` are 1–20 types like `application/pdf` or `image/*`. The package gets the event with `"probe": true` and the settings just entered, reads only the sample file (`GET /dokumente/<id>`, from Ablago 0.357.0 also `…/seiten`, `…/seiten/<nr>/scan` and `…/wortpositionen`), writes nothing to the archive and answers with `{"zeilen": […], "seiten": […]}`; files it creates (at most 3) go to `POST /dateien`. The README says what you see there.
- **Print templates** (from Ablago 0.357.0, Registry #151): `code.druckvorlagen` – up to 4 templates with `schluessel`, `name` (button), `hilfe` and 1–6 `seiten` (A4). Each page has `titel`, `text`, optionally `rahmen: true` and `barcode`: the key of a text field in `code.einstellungen` whose **saved** value is printed as Code 128 at the top and bottom of the sheet. Ablago creates the PDF and shows the button in the section with the barcode field and on the overview. Texts in further languages go under `beschriftungen.<sprache>`. Example: package Trennblatt.
- **Own cards** (from Ablago 0.287.0, Ablago #680): `code.karten` – up to 20 “then” cards for automations with `schluessel`, `name`, `hilfe` and up to 10 fields (`text`, `zahl`, `janein`). Only with the event `zeitplan.ausgefuehrt`; Ablago calls the package with `aufgabe` = key of the card and `werte`.
- **Own if cards** (from Ablago 0.355.0, Ablago #1318): `code.wenn_karten` – up to 10 “if” cards for automations with `schluessel`, `name`, `beschreibung`, up to 10 `werte` (`text`, `zahl`, `janein`; not the fixed placeholders such as `titel` or `heute`) and optionally `mappentypen` (only readable ones, never `*`). Only the package itself fires them (`POST /api/v1/pakete/wenn/{karte}`, at most 30 a minute).
- **Read setup and records** (from Ablago 0.287.0, Ablago #1054): `code.rechte.einrichtung` and `code.rechte.nachweise` name areas (`allgemein`, `belegeingang`, `ablage`, `zugang`, `betrieb`, `sicherung`, `unveraenderbarkeit`, `datenschutz`, `betriebspruefung`; records only for `belegeingang`, `zugang`, `betrieb`, `sicherung`, `unveraenderbarkeit`, `datenschutz`). **Never together with network access** – neither `code.netz` nor a service address: the data shows how the house is secured.
- For all of these: the package names the Ablago version in which they appeared (`dms: ">=0.286.0"` or `">=0.287.0"`) – otherwise `pruefen.py` reports it. Older Ablago versions silently skip them.

## Categories

Every package belongs to **one or two categories** from a fixed list in [`werkzeuge/kategorien.yaml`](werkzeuge/kategorien.yaml). The catalog website filters by them, and “Similar packages” shows packages of the same category. A new package names them in its manifest, e.g. `kategorien: [dateiformate, volltext]`; CI checks it (`python3 werkzeuge/vorlagen.py --pruefen`). Packages whose manifest does not have the field yet are listed under `pakete:` in `kategorien.yaml` for the time being – **the manifest wins**, and `pruefen.py` points out differences. New categories only via an issue; there are no free tags. Ablago does not read the field; it reads the manifest field by field and skips fields it does not know – older Ablago versions install such packages as well. Whether a package runs **locally only**, connects to **a service you enter** (setting of type `adresse`) or uses **fixed internet addresses** (`code.netz`) is read from the manifest by the website – there is no category for that.

## Icon

In the catalogue every package has a small **icon**, so you can see at a glance what it is about. You choose it in the manifest with `symbol:` from a **fixed list** of [Lucide](https://lucide.dev) icons – the same single-colour line icons as in Ablago. All icons have **the same colour**; the colour does not stand for a category (the category chips do that). Without `symbol` the catalogue shows the first letter, and `pruefen.py` prints a notice (not an error). An unknown name is an error.

```yaml
symbol: languages
kuerzel: FR        # optional, only with symbol: at most 3 capital letters at the bottom right of the icon
```

- **Choosing:** take the icon that shows **what the package does for the user** – not how it does it technically. No logos, no emoji, no flags (flags stand for countries, not languages). Additional languages use `languages` with the language code as `kuerzel` (FR, ES, IT …).
- **Abbreviation:** at most 3 capital letters; the schema and `pruefen.py` reject longer ones. For languages it is the **ISO 639 code of the language, not of the country**: two letters from ISO 639-1 in capitals (FR French, PT Portuguese, AR Arabic, **UK Ukrainian** – not UA), three letters from ISO 639-2/3 only for languages without a two-letter code.
- **Allowed** are exactly the SVG files in [`werkzeuge/symbole/`](werkzeuge/symbole/) (the schema has the same list):

| Icon | fits |
| --- | --- |
| `car` | vehicles |
| `cloud-upload` | backup, upload |
| `contact` | people, contacts, basics |
| `file-signature` | contracts |
| `file-text` | documents, office |
| `files` | several documents, similarity |
| `heart-pulse` | Health |
| `house` | house, flat |
| `image` | images, image formats |
| `key-round` | renting, keys |
| `languages` | languages (with `kuerzel`) |
| `mail` | post, e-mail |
| `message-circle-question-mark` | questions, assistant |
| `network` | structure, cost centres, account assignment |
| `receipt-text` | invoices, receipts |
| `clipboard-check` | compliance, self-checks |
| `scan-barcode` | separator sheets, barcodes |
| `scan-text` | text recognition |
| `wallet` | money, household |

- **New icon:** via an issue. The SVG is then copied unchanged from `lucide-static` to `werkzeuge/symbole/<name>.svg` and the name added to `schema/manifest.schema.json` (`symbol`); CI checks that both match and that the SVG contains only simple shapes. The website embeds the SVG directly in the page; nothing is loaded from the internet. Licence of the icons: ISC ([`werkzeuge/symbole/LICENSE`](werkzeuge/symbole/LICENSE), NOTICE).
- **Existing packages:** their icons are listed under `symbole:` in [`werkzeuge/kategorien.yaml`](werkzeuge/kategorien.yaml) for the time being; with the next version the icon moves into the manifest. The manifest wins. Like `kategorien`, Ablago does not read `symbol` and `kuerzel`; older Ablago versions keep installing such packages.
- **View symbol** (dms #428): in `sichten.yaml` each view may have `symbol: <name>` – a Lucide name from the fixed list in Ablago ([`shared/src/ansichtsymbole.ts`](https://github.com/motom001/dms/blob/main/shared/src/ansichtsymbole.ts)), e.g. `house`, `car`, `euro`, `mail`. Ablago shows it before the view name; an unknown name is shown without a symbol – so `pruefen.py` checks the name against `werkzeuge/ansichtsymbole.txt` (copy of the list from the Ablago version used by the CI, 259 symbols since 0.304.0). Older Ablago versions ignore the field.

## How to write the description { #beschreibung }

`beschreibung` is the short text at the top of the package page; its **first sentence** appears alone on the tile in the overview (#80, #165). The test: **Does Lena understand it without a manual?**

- **First sentence: what the package does for you**, in everyday words – not how it is built. “Makes scanned PDFs and photos searchable”, not “base package for text recognition”.
- **No jargon** such as embedding, adapter, package runner, full text, vCard or folder type. If a term is needed (PDF/A, WebDAV), explain it in the same sentence or put it in brackets after the everyday word.
- **What it doesn't do**, if people easily expect it, with the package that does: “Scans and photos need the package “Texterkennung”.”
- **Trust in half a sentence** where it matters: “without internet”, “the original stays unchanged”, “only sees the encrypted backup”.
- Informal “du”, at most 300 characters, two or three sentences. Names as they appear in Ablago.
- Technical details, measurements and limits belong in the README; the package page shows them at the bottom under “For advanced users and developers”. What the package does with files, the page shows itself as the picture “What the package does” (derived from the interfaces in the manifest).
- **Pictures come by themselves:** If a package brings folder types, the package page shows a folder and its list under “So sieht es aus” (what it looks like). The data comes from the demo data in [dms-grundlagen](https://github.com/motom001/dms-grundlagen/tree/main/demodaten); if there is no matching folder, Ablago takes the package's own examples. Ablago's manual CI takes the pictures with the published version; they appear with the next manual. Our own packages therefore no longer bring example folders (#328) – a new folder type gets a folder in the demo data instead.

## Quick guide

At the top of a package page in the catalogue there is **“How to use it”**: 3 to 5 short steps on using the package after installing it (#164). Later Ablago will show them once right after installation, too (motom001/dms#1047). It is **not a manual** – big topics belong in a guided tour.

```yaml
kurzanleitung:
  de: [ …3–5 steps in German ]
  en:
    - Create a rental property and its units below it.
    - Add the tenancy agreement with tenant, rent and deadlines to each unit.
    - File invoices as an expense of the property – ticked “recoverable” ends up in the service charge statement.
```

- Each step is **one sentence** in everyday language, using the names people see in Ablago. At most 200 characters.
- Template packages (with folder types) and function packages (with code) bring a quick guide; without one `pruefen.py` prints a **hint** – it will become mandatory later. Language packages and add-ons need none.
- `en` is optional but has as many steps as `de`. Older Ablago versions skip the field.

## Who the package suits { #passt-zu }

Under Workbench → Packages, Ablago first shows **“Recommended for you”** (motom001/dms#1048). The list is in `werkzeuge/empfohlen.yaml` and ends up as `empfohlen` at the top of `katalog.json` (#198), in the same order as “To get started” on the catalogue website. There is **one** list for everyone.

**No fixed internet targets in the recommendation:** During setup Ablago takes recommended packages without a tick. So `empfohlen.yaml` contains no package with `code.netz`; packages that only go out to a service address you enter yourself are allowed. Backup targets such as WebDAV or S3 are still left out: they are too much at the start (Registry #453). A test checks this (Registry #262).

If a package only suits a particular use, it says so itself:

```yaml
passtZu: [beruflich]   # e.g. Compliance
```

- Ablago recommends a package with `passtZu: [beruflich]` only if the attribute **“used for work”** is set. It can always be installed anyway.
- Without `passtZu`, the package suits everyone. Possible values are `privat` and `beruflich`.
- The catalogue takes `passtZu` from the manifest of the newest version. A new, purely business package therefore needs no Ablago update. Older Ablago versions ignore both fields.

### For which country { #laender }

If a package contains laws, deadlines, authorities or forms of one country, it says so (#423, motom001/dms#2435):

```yaml
laender: [DE]   # codes by ISO 3166-1, several are possible: [DE, AT]
```

- Without `laender`, the package fits everywhere. German texts alone are no reason to state it.
- A package that general packages build on (e.g. Finanzen under Haushalt) stays without it, even if single folder types exist in one country only.
- Ablago compares it with the country of the library: packages for other countries are listed further down and not recommended, and a hint appears before installation. Nothing is blocked.
- The catalogue takes `laender` from the manifest of the newest version. Older Ablago versions ignore the field.

## Names

Keys of Mappe types, fields and tabs are **local to the package**, e.g. `versicherung`. Ablago creates them with the package id in front – from 0.229.0 as `haushalt:versicherung` (package and key stored separately, motom001/dms#1084), up to 0.228 as `haushalt_versicherung` – so that two packages do not get in each other's way. Only the name ("Versicherung") is displayed. You write references to types of other packages as `<paket>:<schluessel>`, e.g. `basis:organisation`. The other package must then be listed under `abhaengigkeiten` (dependencies). To Mappe types that Ablago brings itself, you refer with `dms:` – without a dependency: `dms:benutzer` (user) and `dms:rolle` (role). This requires `dms: ">=0.75.0"` in the manifest. The **storage location** (where an original is kept) comes with the Basis package since Ablago 0.212.0: `basis:ablageort` with `basis: ">=1.6.0"` under `abhaengigkeiten` (Ablago #883, Registry #138). Ablago still understands the former `dms:ablageort` as an alias until 1.0; `pruefen.py` warns about it. The package id `dms` is therefore taken.

Sample Mappen may refer to each other (from Ablago 0.79.0): a sample gets a `schluessel`, a reference field of another sample gets the value `{ beispiel: strom }` – or `{ beispiel: "basis:stadtwerke" }` for a sample from a dependency. The manifest must then contain `dms: ">=0.79.0"`.

### Example documents { #beispiel-dokumente }

From Ablago 0.223.0 (motom001/dms#878, registry #137) a sample can bring documents – for instance a maintenance contract and invoices for the sample Mappe "Heating". The files are under `inhalt/beispiele/`, the sample names them under `dokumente`:

```yaml
- typ: vertrag
  schluessel: heizung_wartung
  werte: { bezeichnung: Wartungsvertrag Heizung }
  dokumente:
    - { datei: beispiele/heizung/wartungsvertrag.pdf, titel: Wartungsvertrag, datum: "2023-04-01" }
    - { datei: beispiele/heizung/rechnung-2026.png, register: rechnungen }
```

- `datei` is relative to `inhalt/` and starts with `beispiele/`; folders and names only of letters, digits, `.`, `-` and `_`. `titel` becomes the name in Ablago, `datum` "uploaded on", `register` the document tab (without it, the first one).
- **Only PDF, PNG and JPEG** – recognised by the content, the extension must match. Each file at most 100 MB as when uploading in Ablago, all together at most 128 MB; still keep them small (reduced PDFs, pictures as JPEG). The 2 MB per file limit doesn't apply here.
- **Every named file must exist, and every file under `inhalt/beispiele/` must be named.** `pruefen.py` reports the size per file and in total on every check.
- Packages with example documents require `dms: ">=0.223.0"`.
- **No real data:** only invented people and companies (persona names such as Lena, Jonas, Markus, Petra, Herr Özdemir, Katrin – each in their own role; minor characters without a persona are named after their role, e.g. “Hausarzt” or “Mieterin EG”), example domains (`example.org`, `example.com`, `example.net` and their subdomains, `.test`; `pruefen.py` reports any other email or web address in `beispiele.yaml` and in readable example PDFs), invalid or explicitly sample values for IBAN, tax and insurance numbers. No scanned real letters, not even redacted – metadata, signatures and logos often reveal more than you think.
- **Large packages:** Ablago downloads packages from the release (up to 128 MB, registry #156), but the copy for the bundle file lives on the branch `gh-pages`, and git doesn't accept files over 100 MB there (registry #133). A package whose archive would be larger therefore can't be published yet; `pruefen.py` points this out from 90 MB.

## Package kinds

Every package has **one** kind. The kind is not stated in the manifest – the catalogue and Ablago derive it from the contents. Choose the kind first when cutting a package; whatever does not fit belongs in another package.

| Kind | brings | Examples | Name |
|---|---|---|---|
| **Foundation package** | the shared folder types everyone refers to (organisation, person, storage location) | Basis | – (only one, always installed) |
| **Template package** | folder types, views, examples, bundled automations for **one** area of life or business; **may bring code that only maintains its own folder types** (e.g. calculating status and deadlines) | Haushalt, Haus, Fahrzeuge, Vermietung, Verträge, Rechnungen | noun in the plural or the area |
| **Function package** | code for **all** folders, **no** folder types of its own | Texterkennung, PDF/A, Trennblatt, AI | what it does |
| **Add-on** | extends **exactly one** other package (`ergaenzt`, see [Add-ons](#add-ons-ergaenzt)) | additional languages for Texterkennung, a template for an existing contract type | main package + addition |
| **Language** | only texts for Ablago (see [Language packages](#language-packages)) | French language | Language … |
| **Automation package** | only automations (and settings, if any), no folder types | Benachrichtigungen | what it triggers |

- **Every template package depends on Basis** (`abhaengigkeiten: basis: …`) and refers to its types instead of bringing its own persons or organisations.
- **Code in a template package** only writes its own folder types (`code.rechte.schreiben`); it may read what it needs for its calculation. Code that works on all folders makes it a function package. `pruefen.py` points this out.
- **Small packages, one purpose:** if something changes in contracts, only the Verträge package is updated, not Haushalt. Prefer another package with a dependency over a type that half exists in several packages.

### A folder type lives in exactly one package

Every folder type belongs to **exactly one** package. Other packages **refer** to it (`vertraege:vertrag`, `basis:organisation`) and list that package under `abhaengigkeiten` – they do not bring a type with the same meaning, not even under a different key. Example: Haushalt, Vermietung and Fahrzeuge no longer bring contract types of their own but depend on Verträge (Registry #163). The workbench shows for every package who depends on it.

`pruefen.py` points out when two packages bring a folder type with the same name. A type moves to another package through a restructuring update (Ablago #1041), never by deleting it.

## Same keys

Fields with **the same meaning** have the same key in all folder types – across packages too. Then hit lists, views and the advanced search show the same columns across several types ("von" for mail, contract and invoice). The **key** is fixed, the **label** may speak per type: `von` is labelled "Anbieter" (provider) on a contract and "Rechnungssteller" (issuer) on an invoice.

| Key | Field type | Meaning | not |
|---|---|---|---|
| `von` | reference | the other side something comes from: provider, invoice issuer, seller, landlord, insurer, sender | `absender`, `vertragspartner`, `anbieter`, `rechnungssteller` … |
| `an` | reference | who receives it: customer, invoice recipient, buyer, tenant, policyholder | `empfaenger`, `fuer`, `kunde` … |
| `betrag` | amount | amount of money (gross for invoices) | `summe`, `preis`, `gesamtbetrag` |
| `datum` | date | date of the document | `rechnungsdatum`, `belegdatum` |
| `betrifft` | reference | the object concerned (vehicle, flat, contract …) | `bezug`, `gegenstand_verweis` |
| `steuerjahr` | reference | tax year under whose "Belege" the folder appears | `veranlagungsjahr` |
| `zustaendig` | reference to `dms:benutzer` | who takes care, recipient of reminders | `verantwortlich`, `bearbeiter` |
| `verbleib_original` | reference to `basis:ablageort` | where the original is kept | `original`, `verbleib` |
| `person_verweis` | reference to `basis:person` | person of the household or business | – |
| `bezeichnung` | text | short name of the folder ("Handyvertrag Jonas") | `kurzname` |
| `art` | choice or reference | what it is | `typ`, `kategorie` |
| `beginn`, `ende` | date | start and end of a period | `von`/`bis` as dates, `startdatum`, `gueltig_bis` |
| `kuendigen_bis` | date (deadline) | last day to cancel | `kuendigung_bis` |
| `vertragsnummer` | text | number used by the other side | `vertragsnr` |
| `zahlweise` | choice | monthly, quarterly, yearly … | `zahlungsweise` |
| `notiz` | long text | free remarks | `bemerkungen`, `kommentar` |

- **`von` and `an` are the parties.** A period is `beginn`/`ende`. Ablago derives from them who "we" are: if `von` points to an own organisation or a person of the household, it is outgoing.
- **New fields** in new or changed packages follow the list; `pruefen.py` gives a hint when a new field uses a key from the "not" column or a key from the list with a different field type. Existing fields stay until a restructuring update moves them (Registry #163) – changing keys would otherwise break the users' views and automations.
- The list grows through issues. If a field has a meaning another type already knows, take that type's key.

## Text templates

Packages can bring **templates as text** – e.g. a cancellation letter on a contract type (Registry #160). Ablago turns them into a PDF when generating (Ablago #1040); how a package attaches templates to its bundled folders is described in Ablago #1038.

- **Markdown only** (`.md`, UTF-8) under `inhalt/vorlagen/`, at most 256 KB per file. No office formats, not even open ones like `.odt`.
- **No HTML** (not even comments `<!-- -->`), **no images** – Ablago sets letterhead and logo. Links only with `https://`, no other addresses (`http:`, `data:`, `javascript:` …).
- **Placeholders** as in automations: `{vertragsnummer}`, `{von.name}`, `{kuendigen_bis}`. Ablago only fills in values the person may see. **Never password fields** as placeholders.
- `pruefen.py` rejects templates that break these rules; **Ablago checks the same when installing**, because packages can also arrive as a file.
- **Licence:** template texts are under the package's licence. An open licence of their own just for the texts (`CC-BY-4.0` or `CC0-1.0`) goes into `inhalt/vorlagen/LICENSE` and is named in the README.
- **Contract samples:** only **your own, plain** samples, no third-party or protected texts. Every sample ends with the note *"Muster ohne Gewähr, keine Rechtsberatung – im Zweifel fachlich prüfen lassen."* (sample without warranty, no legal advice – have it checked if in doubt). Cancellation letters are harmless; word purchase contracts carefully.
- **No real data** in templates (as in examples): placeholders instead of names, addresses or numbers.

## Building blocks for contracts, invoices and compliance (stage 15/16) { #bausteine-etappe-15 }

> **In Ablago from 0.227.0 to 0.239.0.** Each building block came with its own version (in the table). `pruefen.py` requires exactly the highest one a package needs and names the building blocks – like the `DMS_*_AB` constants in Ablago. Only the permissions for setup and evidence (compliance, dms #1053/#1054) are still open.

| Building block | in the package | Core |
|---|---|---|
| **Period** (from 0.227.0) | `typ: zeitraum`, value `{ anzahl: 3, einheit: monate }` (tage, wochen, monate, jahre) or short `P3M` | #1035 |
| **Percentage** (from 0.227.0) | `typ: prozent`, `nachkomma: 1` | #1035 |
| **Negative amount** (from 0.227.0) | `typ: betrag`, `negativ: true` (credit note, refund) | #1035 |
| **Several targets** (from 0.230.0) | `ziel: [fahrzeuge:fahrzeug, haus:immobilie]`; with `mehrfach: true` optionally `gleicherTyp: true`. Targets from packages the package does **not** depend on go into `zielOptional` – Ablago adds them as soon as the type exists (e.g. "betrifft" of an invoice: vehicle, flat, purchase) | #1036 |
| **Show if …** (from 0.228.0) | `anzeigen: { modus: alle, bedingungen: [...] }` on fields and sections (`register.abschnitte`), as in the core; `modus: eine` means “any one is enough”. Conditions: `{ art: merkmal, merkmal: beruflich }`, `{ art: feld, bedingung: { feld, op, wert: { art: fest, wert } } }` with the operators of views per field type (choice `einerVon` with a list, yes/no `ja`/`nein`, numbers `gleich`/`kleiner`/`groesser` …), `{ art: verweistyp, feld, typ: fahrzeuge:fahrzeug }`; each can be inverted with `nicht: true`. From 0.236.0 `{ art: vorgabe, feld, vorgabe: [miete] }` (points to the bundled folder, #1038), from 0.238.0 `{ art: eigeneOrganisation, feld }` (#995). In views, references with several targets get the operator `zeigtAufTyp` (from 0.230.0). A hidden section hides all fields up to the next one. **Order, not protection** – values stay stored and visible through API and export. | #1032, #1033 |
| **Calculated** (from 0.231.0) | `berechnet: true` – only this package's code writes the field, read-only in the interface; needs `code.rechte.schreiben` on its own type, never `pflicht` | #1034 |
| **Note on a folder** (from 0.231.0) | `code.rechte.schnittstellen: [dms:hinweise]` – set and remove a note; it never prevents saving | #1034 |
| **On a schedule** (from 0.233.0) | a bundled automation with `wenn: { art: zeitplan, … }` and the action card `{ art: paket, aufgabe: taeglich }` ("run package on schedule"), ideally with `eingeschaltet: true`; the package subscribes to `zeitplan.ausgefuehrt` and receives `aufgabe` and `datum`. Administrators see the run under Automations and can change time and days. It only calls its own package. | #1082 |
| **Table** (from 0.232.0) | `typ: tabelle`, `quelle: { typ: rechnungsposition, feld: rechnung, trefferliste, neu: "+ Position" }` – no value of its own | #1030 |
| **Always belongs to** (from 0.235.0) | on the folder type `gehoertZu: rechnung` – the key of the **reference field** (exactly one target type, one folder, required, without `zielOptional` and `anzeigen`; no chains) – not in views and search | #1031 |
| **Plural** (from 0.302.0, older versions ignore it) | on the folder type `mehrzahl: Verträge` (at most 80 characters), other languages under `beschriftungen.<language>.mehrzahl` – lists show “12 contracts” instead of “12 × Contract”. An update applies it only while the type has no plural yet. The official packages bring it for every type (de, en). `dms:` does not need to rise for it | #1446, Registry #223 |
| **Not in the search at the top** (from 0.276.0, older versions ignore it) | on the folder type `inSuche: false` – for **pure selection lists** like the contract type: their folders are left out of the search in the header and of “Ask your archive”; in the advanced search they appear once the type is chosen. Missing = yes. A package sets it for every pure selection list; an update applies it only as long as the administrators have not set the checkbox on the type themselves. `dms:` does not need to rise for it | #1220 |
| **Composed** (from 0.239.0) | `typ: zusammengesetzt`, `vorlage: "{von} · {rechnungsnummer}"`, often `eindeutig: true` | #1050 |
| **Prefill** (from 0.234.0) | on a reference field `vorbelegen: [{ von: kuendigungsfrist, nach: kuendigungsfrist }]` – only into empty fields, as a suggestion | #1037 |
| **Other party** (from 0.359.0) | on the reference field with the issuer `gegenseite: an` (the key of the reference field with the recipient, at most one field per folder type). Then `{gegenseite}` works in `titelVorlage` and `_gegenseite` in `trefferliste`: the other side, even if you are the issuer yourself | #2654 |
| **Different per folder** (from 0.359.0) | on a field `abweichungen: [{ wenn: { bedingungen: [{ art: vorgabe, feld: art, vorgabe: [miete] }] }, label: Vermieter, oben: 1 }]` – `wenn` like `anzeigen`; plus `label`, `hilfe` (each in English too), `oben` (1–9), `pflicht: true` or `verbergen: true`. At most 10 per field. Key and value stay | #2655 |
| **Sorting of the hit list** (from 0.359.0, older versions ignore it) | on the folder type `sortierung: [{ spalte: datum, absteigend: true }]`, at most two columns, no references, long texts or tables. Records with a date start with the newest. An update only sets it while the administrator has not changed the sorting. `dms:` does not have to rise | #2649 |
| **Prefill of a view** (from 0.359.0, older versions ignore it) | on the view `vorbelegung: { art: { vorgabe: miete } }` – what a folder created in the view starts with. `dms:` does not have to rise | #2651 |
| **Dynamic view** (from 0.359.0) | on the view `je_feld: art` with exactly one folder type in `typen` – the key of a selection or reference field. The tree shows one entry per value that has folders | #2652 |
| **Own organisation** (from 0.238.0) | yes/no field with `merkmal: eigeneOrganisation` and `schreibschutz: verwaltung` (changeable only with administration rights) | #995 |
| **Defaults** (from 0.236.0) | `inhalt.vorgaben: inhalt/vorgaben.yaml` – folders with a fixed `kennung` that stay (e.g. contract types), with `werte`, `beschriftungen` per language and `vorlagen` (only [text templates](#text-templates)). Refer to them in values with `{ vorgabe: miete }` or `{ vorgabe: "vertraege:miete" }`. An **add-on** uses `ergaenzt: "vertraege:pkw_kaufvertrag"` to attach only templates to the default of a package under `abhaengigkeiten`. | #1038 |
| **Archive mode** (from 0.237.0) | on the folder type `archiv: { jahre: 2, jahreBeruflich: 10, stichtag: abgeloest_am, leererStichtag: laeuftNicht }` – only for types the package creates; afterwards the admin changes it on the folder type. With `laeuftNicht` the period starts only once the key date is filled in | #1051 |
| **Versions** | on a documents tab `versionierung: true` – a file with the same name becomes a new version (`POST /dokumente/{id}/ersetzen`) | #194 |

```yaml
# inhalt/vorgaben.yaml (package Verträge)
- kennung: mobilfunk
  typ: vertragsart
  werte: { name: Mobilfunk, mindestlaufzeit: { anzahl: 24, einheit: monate }, kuendigungsfrist: { anzahl: 1, einheit: monate } }
  beschriftungen: { en: { name: Mobile phone } }
  vorlagen:
    - { datei: vorlagen/kuendigung.md, register: vorlagen, titel: Kündigung }
```

`pruefen.py` checks what can be checked inside the package: fields and defaults referred to, the source of a table, the placeholders of a composition, write permission for calculated fields, the key date of the archive mode, versions only on documents tabs, period values, files of the defaults.

## Add-ons (`ergaenzt`)

A package that extends another one – e.g. an additional language for Texterkennung – says so with `ergaenzt` (motom001/dms#405). The extended package is also listed under `abhaengigkeiten`:

```yaml
abhaengigkeiten:
  texterkennung: ">=2.0.0"
ergaenzt: { paket: texterkennung, gruppe: Weitere Sprachen }   # or short: ergaenzt: texterkennung
```

**Id with a dot** (from Ablago 0.229.0, motom001/dms#1084): an add-on may be called `<main package>.<suffix>`, e.g. `texterkennung.fra`. The dot always means “extends the package before the dot” – the package must then say `ergaenzt: <main package>`, the main package exists in the registry, and `dms` is at least `">=0.229.0"`. New add-ons use this form.

Ablago from 0.151.0 shows add-ons as checkboxes below the extended package during installation, grouped by `gruppe` (a short question without question mark, at most 40 characters; without a group: "Ergänzungen") – also afterwards, in the setup assistant and in the bundle file. Every add-on stays a package of its own with its own version. Older Ablago versions ignore the field, so no higher `dms` is needed. In the catalogue it appears per version as `ergaenzt: { paket, gruppe }`, on the catalogue website as a group of its own under "Passt dazu".

If a package helps in a particular place, the catalogue build derives this from the manifest and records it per version as `bedarf` (motom001/dms#2403): actions and offers for folder types of the extended package together with the fields from their `bedingung`, plus the file types from `code.volltext` and `code.umwandeln`. Ablago offers the package where it is missing. Nothing has to be entered in the manifest for this.

**What an add-on may do:** it adds something to the extended package – data (e.g. a language model) or documents on its defaults (e.g. a template on an existing contract type). It may also add options, recognition words, help texts and profiles to its folder types (see [Country parts](#country-parts)). It **never removes anything and changes no permissions** of the extended package, brings no folder types of its own and changes no other templates. Removing it takes away only what it added itself.

### Country parts { #country-parts }

An official notice is an official notice everywhere; only authorities, terms and deadlines differ. So the main package holds what is true everywhere, and each country has a **country part**: an add-on with `laender`, without code (from Ablago 0.357.0, motom001/dms#2441, #2442, registry #426). The part for the configured country comes along with the main package by itself. Examples are `aemter.de` and `aemter.at`; the format is in the [developer handbook under "Additions and country parts"](https://help.ablago.app/entwickler/aktuell/en/pakete/#typzusaetze).

```yaml
# manifest.yaml
id: aemter.at
laender: [AT]
dms: ">=0.357.0"
abhaengigkeiten: { aemter: ">=2.0.0" }
ergaenzt: { paket: aemter, gruppe: Post aus welchem Land }
inhalt: { typzusaetze: inhalt/typzusaetze.yaml, steckbriefe: inhalt/steckbriefe.yaml }
# inhalt/typzusaetze.yaml
- typ: aemter:bescheid
  felder:
    - key: art
      optionen: [Pension]
      vor: Sonstiges
      beschriftungen: { en: { optionen: { Pension: Pension } } }
```

- **Only add, never remove:** `pruefen.py` rejects what the main package doesn't have (folder type, field, `vor`) or already has.
- **Help texts name their country** ("In Austria …"): several country parts follow each other in the same help text, and without the country a statement would seem to apply everywhere.
- **Profiles** name the folder type as `aemter:bescheid`.
- **Law and deadlines only with an official source:** if a help text names a rule or a deadline, it is listed in `quellen.yaml` with the day of the check (`art: recht`, see [Official sources](#official-sources)).
- **Invented letters as a test:** `tests/briefe.yaml` has the name, the text and the profile that has to match for each letter; without `steckbrief`, none may match. Never real letters, not even blacked out.
- **Say honestly who checked it:** if nobody from the country has checked the package yet, the README says so.
- **If you move entries from the main package into a country part,** both together have to give what was there before. The main package then requires `dms: ">=0.357.0"` so that nobody loses them.

**The country passport** (`laender.json`) says which of the five stamps a country has: speaking, reading, understanding, calculating, at home. A stamp is only given when everything under it is right; "understanding" and "at home" are given by a person, "at home" only by someone who lives there. The page [ablago.app/en/countries](https://ablago.app/en/countries) is made from this file.

## New id (move)

When a package gets a new id (motom001/dms#1084, e.g. `texterkennung_fra` → `texterkennung.fra`), the **folder** moves and the manifest names the old id under `ersetzt` (a string or a list, at most 5):

```yaml
id: texterkennung.fra
version: 1.1.0          # higher than the last version under the old id
dms: ">=0.229.0"
ersetzt: texterkennung_fra
```

- Ablago from 0.229.0 takes the new id as an **update** of the installation under the old one – with all folder types, Mappen, settings and data; no second package appears. This only works from the same source and the same publisher.
- The old id **leaves the catalogue**; `katalog.json` names it under `ersetzt` on the new package. Its releases stay, their downloads count towards the new package. Older Ablago versions keep the package under the old id until they are updated.
- The old id stays in `werkzeuge/ids.txt` and is never given out again; the new one is added. `pruefen.py` checks that the old id existed and its folder is gone.
- No alias: whatever names the package by its old id (dependencies, references) moves in the same pull request.

## Rework: a Mappe type moves to another package { #umbau }

When a package gives up a Mappe type (Registry #163: Haushalt hands *Vertrag* and *Versicherung* to Verträge), **the package that takes it in** carries rework steps in its manifest (Ablago 0.243.0 or later, motom001/dms#1041, `dms: ">=0.243.0"`):

```yaml
umbau:
  - von: "haushalt:versicherung"   # old type; without prefix a former type of this package
    nach: vertrag                   # type of this package or paket:schluessel of a dependency
    felder: { versicherer: von, beitrag: betrag }          # old → new; unmapped: note
    setzen: { art: { vorgabe: versicherung }, bezeichnung: Versicherung }   # fixed values into empty fields
    register: { unterlagen: dokumente }                     # document tabs old → new
```

- When installing or updating, Ablago shows per step how many Mappen move and which values go where, and asks about fields the administrator added. Mappen, documents, references, views, automations and permission rules move along; whatever does not fit ends up in a **note** on the Mappe. If the target type does not exist yet, the first step **takes over** the old type with its id – then there is no name clash either.
- Only on its own (not in a run of several packages), only with “All administration”. A step whose old type is not (or no longer) there is skipped silently – so rework steps may stay in later versions.
- **The package giving up the type** gets a **major version** without it (breaking change in the CHANGELOG), depends on the receiving package in the version with the rework and refers to its type. That way the update only comes after the rework.
- Ablago moves values only into fitting fields (same field type, text → period/number/date/choice, references only to allowed types). Several old fields onto one new field: the first filled value in the order of the old type wins. `setzen` writes values as they are – text, number, yes/no, list or `{ vorgabe: … }`, no amount. From Ablago 0.248.0 (motom001/dms#1125, `dms: ">=0.248.0"`) also a period as `{ anzahl: 3, einheit: monate }`, `P3M` or “3 Monate”. Also from 0.248.0, a choice or text moves into a reference field: Ablago looks for exactly one folder of the target types with that title (including a default from the same update); otherwise the field stays empty and the value goes into the note.
- `pruefen.py` checks the form, the target type, the new fields (present, not calculated), `setzen` against field type and options, and the old field keys against the type as it last was in the registry (git history included). CI also installs all packages with the real installer of a fixed Ablago version (`pakete-pruefen` in the image `ghcr.io/motom001/dms`, motom001/dms#1124) – in a pull request as an update from the target branch, rework included. Locally: `docker run --rm -v "$PWD/pakete:/neu:ro" ghcr.io/motom001/dms:<version> pakete-pruefen /neu`.

## Labels per language

Mappe types, fields, choice values, tabs and views of a package can carry labels in further languages (Ablago #728, Registry #135) – an English Ablago then shows them in English:

```yaml
- schluessel: vertrag
  name: Vertrag                     # German base text, as before
  beschriftungen: { en: { name: Contract } }
  felder:
    - key: art
      label: Art
      typ: auswahl
      optionen: [Strom, Gas, Wasser]   # the fixed values – exactly these are stored in Mappen
      beschriftungen:
        en: { label: Type, optionen: { Strom: Electricity, Gas: Gas, Wasser: Water } }
  register:
    - { key: allgemein, name: Allgemein, art: felder, felder: [art], beschriftungen: { en: { name: General } } }
```

- **Where:** on Mappe types and views `name` and `beschreibung`, on fields `label`, `hilfe` and `optionen` (fixed value → text), on tabs `name`.
- **Languages:** codes like `en`, `fr` or `pt-BR`; at most 30 per entry, at most 500 characters per text, no angle brackets (no HTML).
- **`optionen` stays a list of strings** – the fixed values stored in Mappen. Keys under `beschriftungen.<language>.optionen` must appear under `optionen`, and only on choice fields.
- **German is the base text.** `beschriftungen.de` exists only for `optionen`, e.g. a neutral value `strom` labelled “Strom”.
- **No higher `dms` needed:** Ablago from 0.200.0 takes the labels on install; an update only adds what the administrator hasn't labelled yet. Older versions skip the field. New labels are a minor version.

## Language packages

Further languages for Ablago come as a **language package** (Ablago #731, Registry #116, from Ablago 0.203.0). It contains **texts only** – no code, no Mappe types, no HTML: `texte/<bereich>.json` (same areas, keys and placeholders as Ablago's language files) and optionally `beschriftungen/<paket>.yaml` (labels for packages of this registry). The manifest has `id: sprache_<kennung>`, `dms: ">=0.203.0"`, `symbol: languages`, `kuerzel` = the language code in capitals, `kategorien: [sprachen]`, `inhalt: {}` and:

```yaml
sprache:
  kennung: fr            # German and English are built in
  gebietsschema: fr-FR   # dates, numbers, amounts
  ablago: 0.203.0        # Ablago version the texts were made for
  maschinell: true       # machine-translated → notice in Ablago and in the catalogue
  # geprueft_von: "@github-name"
```

- Always the **familiar form of address** of the language; no formal version. At most 4000 characters per text, 4 MB in total, no control characters, angle brackets only where the German text has them.
- Forbidden: `code`, entries under `inhalt`, `abhaengigkeiten`, `ergaenzt` and any other files. Missing texts appear in English; keys unknown to an Ablago version are skipped.
- Help improve: issue template “Improve a translation” or a pull request. `python3 werkzeuge/sprachen.py --ablago <checkout of motom001/dms>` shows the coverage and, with `--fehlend`, the missing texts in English; the CI compares against the newest released Ablago version.

The German version ([REGELN.md](REGELN.md#sprachpakete)) has the details.

## Fields for recognition

Ablago recognises incoming post and fills Mappen from documents (DMS #336, #391) – without AI, using patterns and matching against existing Mappen. Which fields it uses for this is stated by the package with the field property `erkennung`:

```yaml
- key: kundennummer
  label: Kundennummer
  typ: text
  erkennung: { art: nummer, hinweis: "Steht meist oben rechts im Brief" }
- { key: email, label: E-Mail, typ: text, erkennung: {} }   # art follows from the label
```

- **Mark what clearly assigns a letter:** customer, contract, policy or file numbers, licence plates, IBAN, VAT id, e-mail address, website, phone, name. If a type has marked names or contact details (`name`, `iban`, `ustid`, `email`, `internet`, `telefon`, `mobil`, `fax`), it counts as a possible **sender** (organisation, person); if it only marks numbers, as a possible **target Mappe**.
- **Mark what "Fill from document" should fill:** date, amount, address, first/last name, role, references (e.g. the garage of an invoice). If a type has marked fields, Ablago fills only these.
- **Do not mark** what appears in other people's letters all the time and assigns nothing – e.g. the IBAN of your own account (it is in every direct debit) or a number many Mappen share.
- Only for the field types `text`, `langtext`, `zahl`, `betrag`, `datum`, `auswahl` and `referenz`; never for `passwort`. `art` (optional) must match the field type: `name`, `vorname`, `nachname`, `funktion`, `nummer`, `iban`, `ustid`, `email`, `internet`, `telefon`, `mobil`, `fax`, `strasse`, `hausnummer`, `plz`, `ort` for text; `nummer`, `plz`, `hausnummer`, `betrag` for numbers; `datum`, `betrag`, `auswahl`, `verweis` for the field type of the same name. `hinweis` has at most 300 characters; a pattern after the word *Muster* (`#` = digit, `A` = capital letter, e.g. "Muster 100-####") is searched for specifically.
- If you use `erkennung`, write `dms: ">=0.113.0"` in the manifest. A package update applies the marking to installed fields where the administrator has not set anything for recognition; that is a patch version (with new fields a minor version).

`werkzeuge/pruefen.py` checks field type, `art` and Ablago version.


### Periods and deriving from a date { #zeitraum }

From Ablago 0.321.0 (DMS #1646, #1648):

- **`erkennung.endeVon`** on the date field for the **end** of a period names the field for the start. If the document says “from 01.07.2026 to 31.07.2026”, the start gets the first date and this field the second. Only needed when the keys do not reveal the pair (Ablago recognises `beginn`/`ende`, `von`/`bis` and similar itself).
- **`ausDatum: { datumFeld, zielFeld }`** on a reference field suggests the folder of the target type from a date, e.g. the tax year from “To”. `zielFeld` is a text, number or date field of the target type. If there is no matching folder, Ablago offers to create it – nothing happens without a click.
- **Several date fields** (from Ablago 0.353.0, DMS #1730): `datumFeld` may be a list of up to 5 date fields; the first filled one counts, e.g. `ausDatum: { datumFeld: [bezahlt_am, datum], zielFeld: jahr }`. If an earlier field is filled later and gives a different year, Ablago suggests the new folder. Requires `dms: ">=0.353.0"`.

### How the folder type is recognised { #erkennbar-an }

When a document is taken over, Ablago suggests the folder type (DMS #939). For this, classification gets each type's name, description and **“How to recognise it”** – in the package `erkennbarAn` on the folder type, translation under `beschriftungen.<language>.erkennbarAn` (DMS #937, from 0.218.0).

- Name what is **on the paper**: typical headings and terms – not what the type is for (that is the description).
- **Keep it short: four to six words that almost every document of this type contains** (dms-registry #267). Ablago counts the words of four letters or more, without filler words, and looks for them as part of a word in the document ("Buchung" also matches "Buchungstag"). Two hits and 40 % of the items count in favour of the type; below 30 % (with three items or more) they count **against** it. **Put the document kinds first as an “oder” list** ("Impfpass, Mutterpass oder Untersuchungsheft: Eintrag, Stempel"): a list joined with “oder” before “:” or “mit” counts as **one** item, and if a document calls itself exactly that in a heading ("Impfpass"), that alone is a weak hint (DMS #1793). After that, “oder” only joins its neighbours ("IBAN oder Kontonummer"). A long list of every variant therefore hurts: each document contains only a few of them. Prefer the common part of the word ("Vertrag" rather than "Mietvertrag, Handyvertrag, Stromvertrag").
- At most 300 characters (Ablago cuts longer text); classification with an AI package uses the **first 200**.
- An update takes over a changed text as long as the administrators have not changed it themselves in Ablago (DMS #1658).

## Turning text into a reference

If a package holds a person, a company or another thing as **text** where a **reference** belongs (e.g. "Halter: Lena Muster" on a vehicle), you turn it into a reference field in a new version and state with `aus_text` from which previous text field it can be filled (DMS #534):

```yaml
- { key: halter_verweis, label: Halter, typ: referenz, ziel: "basis:person", verweisart: bezug, aus_text: halter }
```

- **New key:** The reference field gets its own key – usually the old one with `_verweis` appended. You remove the old text field from the package (field, tab, result list, title template). New installations only get the reference.
- **Nothing is lost:** On an update Ablago creates the reference field **in addition**; the old text field stays with all its values. This does not count as deleting a field. Only in the Werkbank (Pakete → package → *Text in Verweise umwandeln*) does Ablago suggest an existing Mappe per name, create a new one on request or skip it; only then is anything converted, recorded in the history and reversible. Updates change nothing behind your back.
- **Not mandatory:** A reference field with `aus_text` is never `pflicht` – otherwise existing Mappen would no longer fit after the update.
- **Reference kind:** For persons and organisations use `bezug` – deleting a person does not delete the car or the account.
- **Several names:** If the text often holds more than one ("Lena und Tom Muster"), use `mehrfach: true`; Ablago then splits the text at "und", comma, slash or "&".
- Only for reference fields; `aus_text` names another field, and if that is still in the package, it is `text` or `langtext`.
- If you use `aus_text`, write `dms: ">=0.120.0"` in the manifest. New fields or the conversion are a **minor version**.

`werkzeuge/pruefen.py` checks field type, source, `pflicht` and Ablago version.

## Restricting the choice and references that follow from others

A reference field can offer only fitting folders – with `auswahlFilter`, conditions as in a view (DMS #172). With `wert: { art: eigenesFeld, feld: … }` a condition takes the value of another field of the same folder (DMS #173), e.g. for the person (Basis): only branches of the chosen organisation.

```yaml
- key: niederlassung
  label: Niederlassung
  typ: referenz
  ziel: niederlassung
  auswahlFilter: [{ art: feld, feld: organisation, op: zeigtAuf, wert: { art: eigenesFeld, feld: organisation } }]
```

- `feld` is a field of the **target** folder type, `wert.feld` **another** field of this folder type. If it is empty, the condition doesn't apply – then all appear.
- **Strict:** a newly chosen value that doesn't fit is rejected on saving; saved ones stay valid, and Ablago then shows on the field what they don't match (from 0.225.0, DMS #887). Only use the filter where it has to be like that (a branch belongs to exactly one organisation).

The **other direction** is called `folgtAus` (DMS #886): a reference field fills in from another reference field of this folder, via a reference field of its target – e.g. *Organisation* from *Branch* → *Organisation*.

```yaml
- { key: organisation, label: Organisation, typ: referenz, ziel: organisation, folgtAus: { feld: niederlassung, zielFeld: organisation } }
```

- `feld` is another reference field of this folder type with **one** folder, `zielFeld` a reference field with one folder in its target that points to the same folder type as this field. No circles.
- Ablago only fills an **empty** field, never overwrites and asks when the details don't match. Existing folders stay as they are.
- If you use `folgtAus`, write `dms: ">=0.225.0"` in the manifest. A selection filter alone needs no new version.

`werkzeuge/pruefen.py` checks field type, the fields named (as far as they are in the package), circles and the Ablago version.

## Formats and date limits

Ablago checks values in text fields against a **format** and date fields against **limits** (DMS #535). This keeps postcodes with letters, phone numbers with letters and birthdays in the future out of the Mappen. On a phone the matching keyboard appears, and phone numbers and e-mail addresses can be tapped.

```yaml
- { key: telefon, label: Telefon, typ: text, maxLen: 40, format: telefon }
- { key: email, label: E-Mail, typ: text, maxLen: 200, format: email }
- { key: internet, label: Internetseite, typ: text, maxLen: 200, format: internetseite }
- { key: iban, label: IBAN, typ: text, maxLen: 42, format: iban }
- { key: plz, label: PLZ, typ: text, maxLen: 10, format: plz, landFeld: land }
- { key: land, label: Land, typ: text, maxLen: 60, standard: Deutschland }
- { key: geburtstag, label: Geburtstag, typ: datum, max: heute }
- { key: einzug, label: Einzug, typ: datum, min: "2000-01-01" }
```

- **`format`** only with `typ: text`: `email` (`name@beispiel.de`), `telefon` (digits, `+` at the start, spaces, `/`, `-`, brackets), `internetseite` (with or without `https://`), `iban` (length for the country and check digits, shown in groups of four) or `plz`. From Ablago 0.357.0 also `nummernbereich`: the key of a number sequence, optionally with a first and last number (`archivnummer A-000100 A-000180`); Ablago shows a picker for it, checks for overlaps and suggests the folder for a matching number – meant for the storage location.
- **`landFeld`** only with `format: plz`: the key of a text or choice field of the same Mappe type holding the country. If it says Germany or nothing (and the default is Deutschland), **exactly 5 digits** are required; for other countries the postcode is free. Without `landFeld` Germany always applies – so add a field *Land* to addresses.
- **`min`** and **`max`** with `typ: datum`: `heute` (today) or a date `"YYYY-MM-DD"` (in quotes, otherwise YAML reads it as a date). Only set limits where a value would otherwise certainly be wrong – `max: heute` for birthday, first registration or "read on"; never for deadlines such as "valid until".
- Stored values stay valid: Ablago only checks new and changed values. A package update applies format and limits to installed fields where the administrator has set neither; that is a minor version.
- **Samples must fit** – Ablago creates them with the same checks. Use invented but valid values: persona names, test numbers such as `+49 30 123456`, the test IBAN `DE89 3704 0044 0532 0130 00`.
- If you use `format`, `landFeld` or date limits, write `dms: ">=0.121.0"` in the manifest.

`werkzeuge/pruefen.py` checks field type, country field, limits, the samples and the Ablago version.

## Word lists

A package can bring **synonyms** for the search (from Ablago 0.127.0): whoever searches for one word also finds the others. The manifest contains `inhalt.wortlisten: inhalt/wortlisten.yaml` and `dms: ">=0.127.0"` – older Ablago versions silently skip the section. The file is a list of groups:

```yaml
- woerter: [Kfz, Auto, PKW, Fahrzeug]
- woerter: [Nebenkosten, Betriebskosten]
```

- 2 to 20 different words per group, 2 to 60 characters each; upper/lower case and umlauts do not count when comparing ("Gebühr" and "gebuhr" are the same word). At most 1000 groups per package.
- Only words that really mean the same in everyday use and belong to the topic of the package – no generic terms ("Vertrag" for everything) and no names of companies or people.
- General words found in every archive (Rechnung/Beleg, Vertrag/Vereinbarung) belong in the **Basis** package; subject packages only bring their subject-specific words. A word appears in at most one package of the catalogue (checked by `werkzeuge/test_pruefen.py`).
- `tests/erwartung.yaml` states the number of groups: `wortlisten: 5`.
- Ablago creates the groups on installation, replaces them with those of the package on an update and removes them together with the package.

## Automations

A package can bring **ready-made automations** (from Ablago 0.177.0, Ablago #712): When · And · Then as in the editor under *Workbench → Build the filing → Automations*. The manifest contains `inhalt.automatisierungen: inhalt/automatisierungen.yaml` and `dms: ">=0.177.0"`.

```yaml
- schluessel: hu_bald
  name: HU wird bald fällig
  beschreibung: Einen Monat vor der Hauptuntersuchung bekommt der Verantwortliche eine Frist.
  wenn: { art: datum, typ: fahrzeug, feld: hu_faellig, vorlauf: 1, einheit: monate, uhrzeit: "07:00" }
  dann:
    - { art: aufgabe, als: aufgabe, empfaenger: [{ art: feld, feld: verantwortlich, sonst: ersteller }], text: "Für {kennzeichen} wird bald die HU fällig: {datum}." }
```

- **Off after installation.** When installing, Ablago lists every automation by name and asks whether to switch it on right away (default: yes). In the workbench they show as “from package …”. An update replaces only unchanged ones; removing the package removes unchanged, switched-off ones.
- **Exactly one When card:** `datum` (*Date reached*, with `typ`, `feld` as a date field, `vorlauf`, `einheit` tage/wochen/monate, optional `uhrzeit`, `wiederholung` in months) or an event such as `mappe.angelegt`, `mappe.geaendert`, `dokument.hochgeladen`, `post.angelegt`, `benutzer.abwesenheit_gesetzt`. Mappe types as the package's own key or `package:type` of a dependency.
- **Schedule** (Ablago 0.181.0 or later, DMS #678): `{ art: zeitplan, uhrzeit: "07:00", tage: [1, 2, 3, 4, 5], feiertage: true, jeBenutzer: true, profilzeit: true }` – weekdays 1 = Monday … 7 = Sunday; `jeBenutzer` runs once a day for every active user, `profilzeit` takes time, weekdays and holidays from the profile. `rolle` is not allowed in packages. Also the when card `favorit.geaendert`.
- **Then cards:** `aufgabe` (task or notification with text and placeholders), `feld` (set fields), `stopp`; from 0.181.0 also `zusammenfassung` (only with a per-user schedule), `favoriten` (only with `favorit.geaendert`) and `anmeldeschutz` with `was: sammel` (schedule, not per user) or `was: konto` (`benutzer.gesperrt`). Cards that send data out (e-mail, calling an address) are not available in packages yet.
- **No fixed people or roles:** the recipient is a field of the Mappe that points to users (`ziel: dms:benutzer`), optionally with `sonst: ersteller`, or `ersteller` (whoever created the Mappe).
- **Post from Ablago** (Ablago 0.257.0 or later, Ablago #1001): `wenn: { art: mappe.geaendert, typ: "dms:post", felder: [an, stand], angelegt: true }` – `typ: dms:post` is the only Ablago type, `felder` limits it to changes of these fields, `angelegt: true` also fires on creation (“new post or ‘To’ changed”). An `aufgabe` to `{ art: feld, feld: an }` then becomes a task of the kind “Post for you”: only one per post and person, completing itself once the post is no longer new or goes to someone else. Conditions in `und` as in the editor, e.g. `{ art: bedingung, bedingung: { art: feld, feld: stand, op: einerVon, wert: { art: fest, wert: [Neu] } } }`.
- **Favourites** (`favoriten`): `vorgabe: false` leaves the notification off for new users at first; `rollen` is not allowed in packages (the admin chooses roles in the automation).
- **Every deadline reminds:** since Ablago 0.177.0 a date field with `frist` no longer creates tasks itself. A package with `dms: ">=0.177.0"` therefore brings a *Date reached* automation for every deadline field; `frist.vorlauf` is only the default. `pruefen.py` reports deadlines without an automation.
- `tests/erwartung.yaml` states the number: `automatisierungen: 3`.

## Automation templates

A package can bring **automation templates** (from Ablago 0.256.0, Ablago #1044): runs that someone applies to *one* Mappe from the **Folder ▾** menu – like “Assign task” and “Remind”. The manifest contains `inhalt.ablaufvorlagen: inhalt/ablaufvorlagen.yaml` and `dms: ">=0.256.0"`.

```yaml
- schluessel: wiedervorlage
  name: Wiedervorlage
  beschreibung: In sechs Monaten steht die Mappe wieder unter „Zu erledigen“.
  wann: { art: in, anzahl: 6, einheit: monate }
  fragen: []
  karten:
    - { art: aufgabe, als: aufgabe, empfaenger: [{ art: selbst }], text: "Wiedervorlage: {titel}" }
```

- **When (`wann`):** `sofort`, `datum` (the date is asked when applying) or `in` with `anzahl` and `einheit` tage/wochen/monate.
- **Questions (`fragen`)** when applying: `empfaenger`, `datum`, `text`. `datum` exactly when `wann.art: datum`; `empfaenger` exactly when a card has the recipient `frage`; `text` needs `{eingabe}` in a card text.
- **Only the `aufgabe` card** (task or notification). Cards that send data outside (email, calling an address) or set fields do not exist in templates – not in updates either. When installing, Ablago shows every template with its cards and rejects what is not allowed.
- **Recipients:** `frage` (the person chosen when applying), `selbst` (whoever applies it), `ersteller` (whoever created the Mappe) or `feld` (a field of the Mappe with `ziel: dms:benutzer`, only with `typen`). There are no fixed people or roles.
- **Placeholders** as in automations, plus `{eingabe}`, `{person}` and `{empfaenger}`. Ablago fills them with the recipient’s rights.
- **`typen`** (own keys or `paket:typ` of a dependency): offered only on these folder types; without `typen` on all. **`reihenfolge`** 1–99 (lower is higher up).
- **`ersetzt: aufgabe_vergeben`** or **`ersetzt: erinnern`** overlays Ablago’s template (at most once per package). Removing the package brings Ablago’s back. If an administrator changed the template or another package already overlays it, it stays as it is.
- An update replaces only unchanged templates; removing the package takes them along – except those with open runs, which stay as the administrator’s own.
- `tests/erwartung.yaml` states the number: `ablaufvorlagen: 3`.

## Region packages { #regionspakete }

A **region package** brings a country's data that may change: regions (such as German states) and public holidays as rules (from Ablago 0.333.0, Ablago #1696, Registry #244), plus hints for advertising under `werbung` (at most 200 phrases of 3 to 60 characters, from Ablago 0.355.0, Ablago #1694, then `dms: ">=0.355.0"`). The manifest says `inhalt.region: inhalt/region.yaml`, plus `dms: ">=0.333.0"`; data only, no code. The format is described in the [developer manual under "Region packages"](https://help.ablago.app/entwickler/aktuell/en/pakete/#regionspakete); an example is *Region Deutschland* (`pakete/region_de`). `pruefen.py` rejects what Ablago rejects on installation (unknown entries, wrong days, regions without an entry, more than 60 regions or 80 holidays, a file over 64 KB).

## Emergency overview { #notfall }

On a person's folder Ablago shows the page **In an emergency** (from Ablago 0.355.0, Ablago #2279, Registry #372): what relatives need in an emergency, gathered from all packages. A package contributes with `inhalt.notfall: inhalt/notfall.yaml` and `dms: ">=0.355.0"` – per own folder type the link fields to the person (`person`), the fields shown (`felder`, never passwords or tables), people under "Whom to call" (`kontakte`), what no longer applies (`ohne`), a choice filter (`nur`) and a short hint with https links (`hinweis`, `beschriftungen.en.hinweis`). Only link forms, don't include them, as long as their licence is unclear; no legal advice. The format is described in the [developer manual under "Emergency overview"](https://help.ablago.app/entwickler/aktuell/en/pakete/#notfall); examples are *Verfügungen*, *Vollmachten* and *Gesundheit*. `pruefen.py` rejects what Ablago rejects on installation. The page is not the emergency sheet of the Workbench.

## Getting to know you { #kennenlernen }

At the start Ablago asks a few questions and then prepares fitting packages, folders and a list “Still missing” (from Ablago 0.357.0, Ablago #2518, Registry #436). The questions come from one package per country and use that consists of nothing else: `inhalt.kennenlernen: inhalt/kennenlernen.yaml`, with `dms: ">=0.357.0"`, `laender` and `passtZu`. The format is described in the [developer manual under “Getting to know you”](https://help.ablago.app/entwickler/aktuell/en/pakete/#kennenlernen); an example is *Kennenlernen zu Hause* (`pakete/kennenlernen_privat_de`). Countries without a package of their own get `kennenlernen_privat_welt` and `kennenlernen_beruflich_welt` (Registry #459): without `laender`, with the same pages and topics, but without authorities, taxes and terms of a single country. Whoever changes the questions for Germany changes them there, too.

- **Polite and short:** every page says under `wozu` why Ablago asks. Every question can be skipped. Do not ask about wealth, health or login details, give no legal or tax advice and don't advertise providers.
- **Only what is certain:** a `mappe` names all required fields, otherwise Ablago does not create it; links to other folders are not possible. Everything else belongs under `fehlt` or `naechstes`.
- `pruefen.py` rejects what Ablago rejects on installation and checks the packages, folder types, fields and choice values against the packages here. None of them is a dependency in the manifest: only what follows from the answers gets installed.

## Profiles for standard letters { #steckbriefe }

A package can describe common letters such as the German pension notice exactly; if the description matches, Ablago suggests the folder type as *sure* (from Ablago 0.357.0, Ablago #2331). The manifest has `inhalt.steckbriefe: inhalt/steckbriefe.yaml`; `dms:` stays as it is, because older Ablago versions ignore the entry. The format is described in the [developer handbook under "Profiles"](https://help.ablago.app/entwickler/aktuell/en/pakete/#steckbriefe), examples are *Ämter & Urkunden* and *Haushalt*. `pruefen.py` rejects what Ablago rejects when installing. It compares invented test letters in `tests/briefe.yaml` with the profiles.

- **Rather no match than a wrong "sure":** only titles and marks that really are in the letter, and enough of them that a letter *about* the standard letter (objection, query, advertising) does not match. Such phrases go under `ohne`.
- **Never real letters** or details from them in the repository: test letters are invented and are part of the demo data (folder `standardbriefe`).

## Tours and tips { #rundgaenge-und-tipps }

A package can bring **tours** and **tips** (from Ablago 0.285.0, Ablago #831, #832, Registry #132). The manifest says `inhalt.rundgaenge: inhalt/rundgaenge.yaml` and `inhalt.tipps: inhalt/tipps.yaml`, plus `dms: ">=0.285.0"`. The texts are in the file itself, addressing the reader informally (“du”) and using the terms of the [glossary](https://github.com/motom001/dms/blob/main/docs/glossar.yml). An example is in `vorlage/inhalt/`, a real one in the package *Haushalt*.

```yaml
# inhalt/rundgaenge.yaml
- schluessel: ausweis_ablegen
  titel: Ausweis ablegen               # task-based, at most 60 characters
  beschreibung: Wie du einen Ausweis ablegst und dich vor dem Ablauf erinnern lässt.
  start: nach_installation             # manuell | nach_installation (once per package) | nach_update
  oeffne: { neu: { typ: ausweis } }    # mappe: { typ } = last changed folder · neu: { typ } = empty form
  schritte:
    - { schluessel: gueltig_bis, ziel: mappe.feld:gueltig_bis, ort: Im Formular, titel: Gültig bis, text: Trag ein, bis wann der Ausweis gilt. }
# inhalt/tipps.yaml
- { schluessel: garantie, text: Trag „Garantie bis“ ein – dann erinnert dich Ablago rechtzeitig., typ: anschaffung, ziel: mappe.feld:garantie_bis }
```

- **Tours guide through a task:** 1–8 steps, title at most 60, texts at most 200 characters, no `<` and `>`. A tour never starts by itself; with `nach_installation` or `nach_update` Ablago offers it as a tip for 30 days. `oeffne` names an own folder type or one of a dependency, `ersatz` (only with `oeffne`) the sentence shown when there is nothing to open.
- **Targets are anchors,** not HTML ids: the list is `werkzeuge/anker.yaml` – a copy from Ablago (`shared/entdecken/anker.yaml`) of the version the CI checks with; do not edit it by hand. `mappe.feld:<key>` and `mappe.register:<key>` must exist in the opened folder type. Every step with a target needs `ort` (where the element is – for screen readers).
- **Tips:** at most 20, each at most 160 characters and two sentences. Exactly one of `ziel` (anchor with a fixed page; `mappe.feld:`/`mappe.register:` only with `typ`) , `rundgang` (a tour of this package) or – from Ablago 0.305.0 (Ablago #1524) – `handbuch` (a page of the bundled manual, e.g. `benutzer/knoepfe/`). The start type `erster_besuch` exists only for Ablago’s own tours, not in packages. `ab_version` (“New since your last visit”) is at most the package version. `bereich` (default `mappen`), `fuer` (`lesen`, `verwalten`) and `funktion` (`fragen`, `laufwerk`, `mail`) are optional.
- **Check:** `pruefen.py` rejects what Ablago rejects when installing – unknown fields and anchors, fields and tabs that do not exist in the folder type, foreign folder types without a dependency, `nach_installation` more than once, more than two sentences.
- The catalogue shows “with a tour” on the tile and, on the package page under “Was mitkommt” (what comes with it), the title and description of each tour and the wording of the tips.

## Converting files

Ablago itself only reads PDF, JPEG and PNG (DMS #577). A package with the permission `dms:umwandeln` turns other file types into a **version** (“Fassung”) from which Ablago creates the thumbnail and the full text – e.g. [Bildformate](pakete/bildformate/) for TIFF, WebP, GIF and BMP:

```yaml
dms: ">=0.137.0"
code:
  ereignisse: [datei.umwandeln]
  umwandeln: [image/tiff, image/webp]      # file types (MIME) the package handles; not PDF, JPEG or PNG
  rechte:
    lesen: ["*"]
    dokumente: lesen                       # read the original – no write access needed
    schnittstellen: ["dms:umwandeln"]
```

- It may only **return** what Ablago reads itself: the version as **PDF, PNG or JPEG** (`PUT /dokumente/{id}/fassung`, at most 50 MB) and, if it likes, a thumbnail as **JPEG or PNG**. Multi-page files as PDF. It never changes the original.
- **No network:** converting happens inside the package. Sending a file to an outside service to convert it is not allowed.
- **Third-party libraries** (decoders, encoders) need a suitable licence (see [Licences](#licences)), are built from fixed commits, with their licence texts under `code/lizenzen/` and a note in the README. Formats whose decoders require patent licences (e.g. HEVC in HEIC) only go into the catalogue after consulting the maintainers; the README says so openly.
- The interface (flow, event, formats, limits, responses) is described in Ablago developer manual under [Dateien umwandeln](https://help.ablago.app/entwickler/aktuell/pakete-code/#dateien-umwandeln) (German).

### Text only

If a file type needs no thumbnail but only the full text (e.g. [Office und E-Mail](pakete/office_email/) for Word, Excel, e-mails), the package uses the permission `dms:volltext` (DMS #614, from 0.145.0) – **no** write access to documents. Ablago reports every file of its types with the event `datei.volltext` (on upload, for new versions, for existing files and on “Volltext neu erzeugen”); the package reads it and writes the text with `PUT /dokumente/{id}/volltext` (up to 5 million characters):

```yaml
dms: ">=0.145.0"
code:
  ereignisse: [datei.volltext]
  volltext: [message/rfc822, text/plain]   # file types (MIME) the package handles; not PDF, JPEG or PNG
  rechte:
    lesen: ["*"]
    dokumente: lesen                       # read the file – no write access needed
    schnittstellen: ["dms:volltext"]
```

The following applies:

- **Run nothing:** macros, scripts and embedded objects are neither started nor evaluated; only read the parts of Office files that hold the text, XML without DTD and external entities, limits against ZIP bombs.
- **No network**, as with converting. The file type is determined by the content, not the name; files Ablago reads itself (PDF, JPEG, PNG) are left alone.
- **Give a reason:** if the package cannot read a file, it ends with code `0` and a short sentence as its result (e.g. „Word lässt sich nicht lesen: mit einem Passwort verschlüsselt“) – Ablago shows it on the document.
- Flow, event and limits are described in Ablago developer manual under [Volltext liefern](https://help.ablago.app/entwickler/aktuell/pakete-code/#volltext-liefern) (German).

### Archival copy (PDF/A)

A package with the permission `dms:archivfassung` (DMS #631, from 0.149.0) stores an **archival copy** next to documents – a searchable PDF/A with an invisible text layer exactly on the words –, e.g. [PDF/A](pakete/pdfa/). Ablago reports a document with the event `datei.archivfassung` only once its full text is final; the package reads the file and the word positions and returns the PDF/A with `PUT /dokumente/{id}/archivfassung` (up to 100 MB). Manifest: `code.archivfassung` with `typen` (MIME types; PDF, JPEG and PNG allowed) and optionally `auswahl` (from 0.176.0: per kind – `pdf_text` PDFs with text, `pdf_scan` scanned PDFs, `bilder` photos and images – the key of a yes/no setting; on = these documents get an archival copy, a missing kind always does), `dokumente: lesen`, `schnittstellen: ["dms:archivfassung"]`.

- **Never load anything:** the archival copy contains only what is in the file – no JavaScript, no actions, no references to external content; Ablago rejects it otherwise.
- **Exactly on the words:** the text layer sits on Ablago word positions. If they are missing, the package does not place the text “roughly” but ends with code `0` and the reason.
- **Few settings:** one fixed PDF/A level instead of a choice; the pull request justifies every further setting.
- **Tools with a matching licence** (e.g. no AGPL tool in a package under Apache-2.0), licence texts under `code/lizenzen/`. Conformance is checked in the package's tests (e.g. with veraPDF), not in the package.
- Flow, event, word positions and limits: Ablago developer handbook, [Archivfassung ablegen](https://help.ablago.app/entwickler/aktuell/pakete-code/#archivfassung).

## Signed catalogue

- The published catalogue is signed (see [README, "Signing the catalogue"](README.en.md#signing-the-catalogue)). Pull requests do not change that: signing happens only in the CI on `main`.
- **Private keys** (`*.pem`) never belong in the repository, in issues or in pull requests. If one ends up there anyway: report it to the maintainer immediately (confidentially, see [SECURITY.en.md](SECURITY.en.md)).
- Only the maintainer changes `schluessel/*.pub`, `werkzeuge/signieren.py` and the workflow "Katalog veröffentlichen" (CODEOWNERS).

## Off-site backup

A package with the permission `dms:sicherung-lesen` copies every backup of Ablago to external storage and verifies it there (DMS #585) – e.g. [Sicherungsziel WebDAV](pakete/sicherung_webdav/):

```yaml
dms: ">=0.142.0"
code:
  ereignisse: [sicherung.fertig]
  rechte:
    schnittstellen: ["dms:sicherung-lesen"]   # no folders, no documents
  netz: []                                     # target as a setting of type adresse
```

- The package only gets the **encrypted** backup from its event, in chunks – never the key, never contents. It uploads it **in parts** and never loads it into memory as a whole.
- **Credentials** only as `geheim`; the target as a setting of type `adresse`.
- **Deletion protection:** the package deletes nothing on the target and lists nothing there – except when Ablago asks, with `dms:sicherung-holen`. “Delete old backups on the target” may at most be a setting that is **off** by default, with the note that it needs delete permissions – exactly what removes the protection against ransomware. The README recommends write-only access (e.g. Nextcloud file drop, S3 without `DeleteObject` with Object Lock).
- **Report honestly:** `geprueft` only when the checksum is confirmed or the file was read back; otherwise `hochgeladen`.
- **Fetching back** (DMS #976, from Ablago 0.290.0): with `dms:sicherung-holen` in addition, the package answers the requests `auflisten` (only `*.dms-sicherung` in its own target folder, with the `<name>.json` next to it, at most 150) and `holen` (the requested file unchanged in chunks of up to 8 MB via `PUT /sicherungen/{name}/holen`). It only needs read access on the target for this; foreign paths and credentials never go into the answer.
- Flow, event, chunked reading and reporting are described in Ablago developer manual under [Sicherung außer Haus](https://help.ablago.app/entwickler/aktuell/pakete-code/#sicherung-ausser-haus) (German).

## Events on folders

From Ablago 0.153.0 (DMS #670) a package can react to folders – to `mappe.angelegt`, `mappe.geaendert`, `mappe.geloescht`, `mappe.wiederhergestellt` and `frist.erreicht`. It only gets them for its **own** folder types listed under `code.mappentypen`:

```yaml
dms: ">=0.153.0"
code:
  ereignisse: [mappe.geaendert, frist.erreicht]
  mappentypen: [vertrag]      # own keys, without prefix
  rechte:
    lesen: [vertrag]          # required: the package must be allowed to read the types
```

- `code.mappentypen` is required with these events and only allowed with them. Events for other packages' folder types do not exist yet.
- An event only contains ids, field keys and dates – never values. The package reads the rest with its permissions.
- Events arrive **at least once**; `daten.ereignis` is the id in the event catalogue – the package recognises a repeat by it. `mappe.geaendert` combines quick successions.
- The preview shows the events with „– zu: *types*“. Flow and fields: Ablago developer handbook, [Pakete mit Code](https://help.ablago.app/entwickler/aktuell/pakete-code/#ereignisse) and [Ereigniskatalog](https://help.ablago.app/entwickler/aktuell/aufbau/#ereigniskatalog).

## Withdrawing a version

If a published version has a serious bug, it is withdrawn. That is more than a new version with a fix, which is usually enough. The Ablago project removes the version from the catalogue, adds its tag to `werkzeuge/zurueckgezogen.yaml` and **deletes the release by hand** – otherwise the file stays downloadable (registry #156). Releases are immutable: the tag `<id>-v<version>` never comes back, the fix gets a new version.

## Orphaned packages

If the maintainer of a package does not respond to bugs or necessary adjustments for three months, the package is marked as *orphaned* and can be taken over by someone else. The Ablago project adds it with a date to `werkzeuge/verwaist.yaml`; the catalogue website and Ablago then show the badge “orphaned” instead of “maintained” (registry #24). If someone takes the package over, the entry is removed.

## Badges

Every package gets badges in the catalogue with objective facts that the catalogue CI determines once a day (`werkzeuge/plaketten.py`, registry #24): **maintained** (by the Ablago project or by the community) or **orphaned**, **fits Ablago X** (the newest Ablago version lies within the `dms` range of the current version) and **tests green/red** (the current version passes the installer of that Ablago version, `pakete-pruefen`, without errors). There are no ratings and no reports from Ablago: everything comes from this repository and the check in the CI.

## Official sources { #official-sources }

If a package takes values from an official code list or reads an official data format, it names the source in `quellen.yaml` in the package folder (schema: `schema/quellen.schema.json`, registry #280). The workflow “Codelisten prüfen” (`werkzeuge/codelisten.py`) asks for the current state every Monday and opens an issue when it differs, at most one per source. If a source cannot be reached, an issue follows only after three failed attempts in a row.

```yaml
# Code list in the XRepository: identifier without version, and the version whose values the package took over
- art: xrepository
  kennung: urn:xoev-de:bund:kba:codeliste:typderuntersuchung
  version: "2.0"
  felder: [Hauptuntersuchung → Untersuchung]   # optional, shown in the issue
# Electronic CoC at EUCARIS: the file names (XSD, message book) in the folder of the documentation
- art: eucaris-ecoc
  ordner: IVI 2.0 Release documentation
  dateien: ["IVI 2.0 - Initial Vehicle Information XSD-20260928.xsd"]
# Law or official page behind a deadline or rule (#426)
- art: recht
  titel: Zustellgesetz § 26 – Zustellung ohne Zustellnachweis
  link: https://www.ris.bka.gv.at/GeltendeFassung.wxe?Abfrage=Bundesnormen&Gesetzesnummer=10005522
  geprueft: '2026-12-24'
  felder: [Bescheid → Widerspruchsfrist]
```

Laws are read by a person. One year after `geprueft` the workflow opens an issue so that somebody looks again.

Other interfaces, such as the query at the KBA, are not checked. After adapting to the new version, update `quellen.yaml`; like every change, this needs a new package version.

// Bereiche und die Liste „was zählt“ des Pakets Compliance (dms-registry #166).
//
// Jede Zeile verbindet den Text in den Paket-Einstellungen (manifest.yaml, zaehlt_<bereich>) mit den Kennungen der
// Einträge, die Ablago in der Einrichtung liefert (DMS #1053, ab Ablago 0.287.0, z. B. „ablage.feldtyp“). Eine Änderung
// zählt, wenn ihre Kennung gleich einer der Kennungen der Zeile ist oder mit „<kennung>.“ beginnt.
//
// Einige Kennungen unterscheidet das Paket feiner als der Kern (eigene Arten, siehe art_kennung in stand.h):
//   allgemein.patch          Ablago-Version, nur die Patch-Stelle hat sich geändert
//   allgemein.auswahl        die Auswahl „was zählt“ in diesen Einstellungen
//   belegeingang.paketversion  nur die Version eines zuständigen Pakets (Texterkennung, PDF/A, Trennen) ist anders
//   ablage.feld              Feld neu oder entfernt (der Kern meldet dann Feldart und Pflicht als neu bzw. entfernt)
//   betrieb.paket_update     Version eines installierten Pakets geändert
//   betrieb.automatisierung_an  Automatisierung ein- oder ausgeschaltet
//
// tests/einstellungen_test.py prüft, dass Texte und Vorauswahl hier und im Manifest gleich sind.
#pragma once
#include <string>
#include <vector>

namespace compliance {

struct Zaehlt {
  const char *text;       // so steht es in den Einstellungen
  const char *kennungen;  // Kennungen der Einrichtung, durch Leerzeichen getrennt
  bool vorgabe;           // vorausgewählt (bestätigter Vorschlag)
};

struct Bereich {
  const char *schluessel;  // wie in code.rechte.einrichtung und GET /paketdaten/einrichtung/{bereich}
  const char *name;        // Wert der Auswahl „Bereich“ in den Mappentypen
  bool nachweise;          // gibt es Nachweise (GET /paketdaten/nachweise/{bereich}/{monat})?
  std::vector<Zaehlt> zaehlt;
};

// Eigene Änderungsart des Pakets: die Auswahl in diesen Einstellungen selbst (zählt im Bereich Allgemeines).
inline const char *AUSWAHL = "allgemein.auswahl";

inline const std::vector<Bereich> &bereiche() {
  static const std::vector<Bereich> b = {
      {"allgemein", "Allgemeines", false, {
           {"Neue Ablago-Version", "allgemein.version", true},
           {"Auch kleine Updates von Ablago (nur Fehlerbehebungen)", "allgemein.patch", false},
           {"„beruflich genutzt“", "allgemein.beruflich", true},
           {"Angaben der eigenen Organisation", "allgemein.organisation allgemein.verantwortlicher allgemein.datenschutzbeauftragter", true},
           {"Auswahl in diesen Einstellungen", "allgemein.auswahl", true}}},
      {"belegeingang", "Belegeingang und Scannen", true, {
           {"Postfach neu, entfernt, an oder aus", "belegeingang.postfach", true},
           {"Server und Anmeldung der Postfächer", "belegeingang.postfach_server belegeingang.postfach_anmeldung", true},
           {"Eingangsordner", "belegeingang.eingangsordner belegeingang.eingangsordner_nachher belegeingang.doppelte", true},
           {"Volltext an oder aus", "belegeingang.texterkennung", true},
           {"Paket für die Texterkennung", "belegeingang.texterkennung_paket", true},
           {"PDF/A (zuständiges Paket)", "belegeingang.pdfa", true},
           {"Trennblatt und Leerseiten (zuständiges Paket)", "belegeingang.trennen", true},
           {"Auch reine Updates dieser Pakete", "belegeingang.paketversion", false}}},
      {"ablage", "Ablage", false, {
           {"Mappentyp neu, umbenannt oder gelöscht", "ablage.typ", true},
           {"Archivmodus, Frist, Stichtag", "ablage.archivmodus ablage.frist ablage.stichtag", true},
           {"Feld neu oder entfernt", "ablage.feld", true},
           {"Art eines Feldes", "ablage.feldtyp", true},
           {"Pflichtfeld", "ablage.pflicht", true},
           {"Versionierung", "ablage.versionierung", true},
           {"Darf an Dienste im Netz", "ablage.ki", true}}},
      {"zugang", "Zugang und Berechtigungen", true, {
           {"Zwei-Faktor Pflicht", "zugang.zweifaktor", true},
           {"Passkey möglich oder Pflicht", "zugang.passkey zugang.passkey_moeglich", true},
           {"Anmeldeschutz", "zugang.anmeldeschutz zugang.anmeldeschutz_ausnahmen zugang.anmeldeschutz_meldung", true},
           {"WebDAV", "zugang.webdav zugang.webdav_nurlesend", true},
           {"Anzahl der API-Schlüssel", "zugang.schnittstelle", true},
           {"Rolle neu oder gelöscht", "zugang.rolle", true},
           {"Rechte je Mappentyp", "zugang.grundrechte zugang.regel", true},
           {"Verwaltungsrechte (Anzahl Personen)", "zugang.verwaltung", true}}},
      {"betrieb", "Betrieb", true, {
           {"Paket installiert oder entfernt", "betrieb.paket", true},
           {"Paket-Update", "betrieb.paket_update", true},
           {"Rechte eines Pakets", "betrieb.paket_rechte", true},
           {"Automatisierung neu oder gelöscht", "betrieb.automatisierung", true},
           {"Automatisierung ein- oder ausgeschaltet", "betrieb.automatisierung_an", false},
           {"KI-Assistent", "betrieb.assistent betrieb.assistent_paket", true},
           {"Wartungsmodus", "betrieb.wartung", false}}},
      {"sicherung", "Sicherung", true, {
           {"Zeitplan", "sicherung.eingerichtet sicherung.zeitplan sicherung.haeufigkeit sicherung.uhrzeit", true},
           {"Ziel außer Haus", "sicherung.ziel", true},
           {"Verschlüsselung", "sicherung.verschluesselung", true},
           {"Aufbewahrung der Sicherungen", "sicherung.aufbewahrung sicherung.nur_neueste", true},
           {"Probe-Wiederherstellung", "sicherung.probe sicherung.probe_zeit", true}}},
      {"unveraenderbarkeit", "Unveränderbarkeit", true, {
           {"Zeitplan „Alle Dateien prüfen“", "unveraenderbarkeit.zeitplan", true},
           {"Mappentypen im Archivmodus", "unveraenderbarkeit.archivmodus", true}}},
      {"datenschutz", "Datenschutz", true, {
           {"Löschkonzept", "datenschutz.personenbezug datenschutz.zweck datenschutz.frist", true},
           {"Frist des Papierkorbs", "datenschutz.papierkorb", true},
           {"Historie, Löschprotokoll und Auskunft", "datenschutz.historie datenschutz.loeschprotokoll datenschutz.auskunft", true}}},
      {"betriebspruefung", "Betriebsprüfung", false, {
           {"Prüferzugang eingerichtet oder entfernt", "betriebspruefung.prueferzugang", true},
           {"Exportformate", "betriebspruefung.exportformat", true}}},
  };
  return b;
}

inline const Bereich *bereich(const std::string &schluessel) {
  for (const Bereich &b : bereiche())
    if (schluessel == b.schluessel) return &b;
  return nullptr;
}

// Die Kennungen einer Zeile einzeln.
inline std::vector<std::string> kennungen(const Zaehlt &z) {
  std::vector<std::string> r;
  std::string k;
  for (const char *p = z.kennungen;; p++) {
    if (*p == ' ' || *p == 0) {
      if (!k.empty()) r.push_back(k);
      k.clear();
      if (!*p) break;
    } else {
      k += *p;
    }
  }
  return r;
}

// Zählt eine Änderung mit dieser Kennung bei dieser Auswahl (Kennungen der angehakten Zeilen)?
inline bool zaehlt(const std::string &kennung, const std::vector<std::string> &auswahl) {
  for (const std::string &k : auswahl)
    if (kennung == k || (kennung.size() > k.size() && kennung.compare(0, k.size(), k) == 0 && kennung[k.size()] == '.')) return true;
  return false;
}

// Lesbare Namen der Nachweise (DMS #1053), für die Zahlen je Bereich. Unbekannte Kennungen erscheinen, wie sie sind.
struct NachweisArt {
  const char *kennung;
  const char *name;
};
inline const std::vector<NachweisArt> &nachweis_arten() {
  static const std::vector<NachweisArt> a = {
      {"belegeingang.post", "Post eingegangen"},
      {"zugang.benutzer", "Benutzer"},
      {"zugang.rechte", "Rechteänderungen"},
      {"zugang.fehlanmeldung", "Fehlanmeldungen"},
      {"zugang.fehlanmeldung_unbekannt", "Fehlanmeldungen mit unbekanntem Konto"},
      {"zugang.entsperrt", "Sperren aufgehoben"},
      {"betrieb.update", "Updates von Ablago"},
      {"betrieb.paket", "Paket-Verlauf"},
      {"betrieb.wartung", "Wartungszeiten"},
      {"sicherung.lauf", "Sicherungsläufe"},
      {"sicherung.pruefung", "Prüfungen"},
      {"sicherung.probe", "Probe-Wiederherstellungen"},
      {"sicherung.fehlgeschlagen", "fehlgeschlagen"},
      {"unveraenderbarkeit.pruefung", "Läufe „Alle Dateien prüfen“"},
      {"datenschutz.loeschung_frist", "Löschungen nach Fristende"},
      {"datenschutz.endgueltig", "endgültig gelöscht"},
      {"datenschutz.papierkorb", "Papierkorb geleert"},
      {"datenschutz.auskunft", "Auskünfte"},
  };
  return a;
}

// Nachweise, die nicht einzeln zählen, sondern eine Anzahl tragen (daten.anzahl).
inline bool zaehlt_anzahl(const std::string &kennung) {
  return kennung == "belegeingang.post" || kennung == "zugang.fehlanmeldung_unbekannt" || kennung == "datenschutz.loeschung_frist" ||
         kennung == "datenschutz.endgueltig" || kennung == "sicherung.fehlgeschlagen";
}

}  // namespace compliance

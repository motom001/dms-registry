// Reine Logik des Pakets Compliance – ohne Ablago testbar (tests/stand_test.cpp): Monate, Auswahl „was zählt“,
// Änderungen filtern und in Worte fassen, Zusammenfassung der Nachweise.
#pragma once
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <set>
#include <string>
#include <vector>

#include "bereiche.h"
#include "json.h"

namespace compliance {

// ---- Monate „JJJJ-MM“ -----------------------------------------------------------------------------------------------

inline bool ist_monat(const std::string &m) {
  if (m.size() != 7 || m[4] != '-') return false;
  for (int i : {0, 1, 2, 3, 5, 6})
    if (m[i] < '0' || m[i] > '9') return false;
  int mo = atoi(m.c_str() + 5);
  return mo >= 1 && mo <= 12;
}

// „2026-11-10“ oder „2026-11-10T04:30:00Z“ → „2026-11“ (sonst leer)
inline std::string monat_von(const std::string &datum) {
  std::string m = datum.substr(0, 7);
  return ist_monat(m) ? m : "";
}

inline std::string monat_plus(const std::string &m, int n) {
  int j = atoi(m.c_str()), mo = atoi(m.c_str() + 5) - 1 + n;
  j += mo >= 0 ? mo / 12 : -((11 - mo) / 12);
  mo = ((mo % 12) + 12) % 12;
  char b[16];
  snprintf(b, sizeof b, "%04d-%02d", j, mo + 1);
  return b;
}

inline std::string monatsende(const std::string &m) {
  int j = atoi(m.c_str()), mo = atoi(m.c_str() + 5);
  static const int tage[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
  int t = tage[mo - 1] + (mo == 2 && ((j % 4 == 0 && j % 100 != 0) || j % 400 == 0));
  char b[16];
  snprintf(b, sizeof b, "%s-%02d", m.c_str(), t);
  return b;
}

// Monate, für die Nachweise fehlen: nach „zuletzt“ bis vor „jetzt“, höchstens die letzten `hoechstens`.
inline std::vector<std::string> fehlende_monate(const std::string &zuletzt, const std::string &jetzt, int hoechstens = 12) {
  std::vector<std::string> r;
  if (!ist_monat(zuletzt) || !ist_monat(jetzt)) return r;
  for (std::string m = monat_plus(zuletzt, 1); m < jetzt; m = monat_plus(m, 1)) r.push_back(m);
  if ((int)r.size() > hoechstens) r.erase(r.begin(), r.end() - hoechstens);
  return r;
}

// ---- Auswahl „was zählt“ --------------------------------------------------------------------------------------------

// Ist die Zeile angehakt? Fehlt die Einstellung (noch nie gespeichert), gilt die Vorauswahl; Texte, die es nicht (mehr)
// gibt, zählen nicht.
inline bool angehakt(const Bereich &b, const Zaehlt &z, const Json &einstellungen) {
  const Json &w = einstellungen[(std::string("zaehlt_") + b.schluessel).c_str()];
  if (w.art != Json::LISTE) return z.vorgabe;
  for (const Json &x : w.l)
    if (x.text() == z.text) return true;
  return false;
}

// Kennungen der angehakten Zeilen eines Bereichs.
inline std::vector<std::string> auswahl(const Bereich &b, const Json &einstellungen) {
  std::vector<std::string> r;
  for (const Zaehlt &z : b.zaehlt)
    if (angehakt(b, z, einstellungen))
      for (const std::string &k : kennungen(z)) r.push_back(k);
  return r;
}

// Die ganze Auswahl als ein Text zum Speichern (je angehakter Zeile ihre erste Kennung, sortiert).
inline std::string auswahl_text(const Json &einstellungen) {
  std::vector<std::string> z;
  for (const Bereich &b : bereiche())
    for (const Zaehlt &x : b.zaehlt)
      if (angehakt(b, x, einstellungen)) z.push_back(kennungen(x).front());
  std::sort(z.begin(), z.end());
  std::string r;
  for (const std::string &k : z) r += k + "\n";
  return r;
}

// Zeile zu ihrer ersten Kennung.
inline const Zaehlt *zeile(const std::string &kennung) {
  for (const Bereich &b : bereiche())
    for (const Zaehlt &z : b.zaehlt)
      if (kennungen(z).front() == kennung) return &z;
  return nullptr;
}

// Satz zur geänderten Auswahl, z. B. „Was zählt: neu „Wartungsmodus“ (Betrieb); nicht mehr „Volltext an oder aus“
// (Belegeingang und Scannen)“ – leer, wenn gleich oder vorher unbekannt.
inline std::string auswahl_aenderung(const std::string &vorher, const std::string &nachher) {
  if (vorher.empty() || vorher == nachher) return "";
  auto zeilen = [](const std::string &t) {
    std::set<std::string> s;
    size_t a = 0;
    for (size_t e; (e = t.find('\n', a)) != std::string::npos; a = e + 1) s.insert(t.substr(a, e - a));
    return s;
  };
  std::set<std::string> v = zeilen(vorher), n = zeilen(nachher);
  auto name = [](const std::string &k) {
    const Zaehlt *z = zeile(k);
    const Bereich *b = bereich(k.substr(0, k.find('.')));
    return std::string("„") + (z ? z->text : k.c_str()) + "“" + (b ? std::string(" (") + b->name + ")" : "");
  };
  std::string neu, weg;
  for (const std::string &k : n)
    if (!v.count(k)) neu += (neu.empty() ? "" : ", ") + name(k);
  for (const std::string &k : v)
    if (!n.count(k)) weg += (weg.empty() ? "" : ", ") + name(k);
  if (neu.empty() && weg.empty()) return "";
  return "Was zählt: " + (neu.empty() ? "" : "neu " + neu) + (neu.empty() || weg.empty() ? "" : "; ") + (weg.empty() ? "" : "nicht mehr " + weg);
}

// ---- Änderungen -----------------------------------------------------------------------------------------------------

struct Aenderung {
  std::string kennung;
  std::string satz;
};

// „0.287.3“ → „0.287“ (Haupt- und Nebenversion).
inline std::string haupt_neben(const std::string &v) {
  size_t a = v.find('.');
  size_t b = a == std::string::npos ? a : v.find('.', a + 1);
  return b == std::string::npos ? v : v.substr(0, b);
}

// „Texterkennung 2.4.0“ → „Texterkennung“ (Name ohne angehängte Version).
inline std::string ohne_version(const std::string &t) {
  size_t i = t.rfind(' ');
  if (i == std::string::npos || i + 1 >= t.size()) return t;
  for (size_t k = i + 1; k < t.size(); k++)
    if (!((t[k] >= '0' && t[k] <= '9') || t[k] == '.' || t[k] == '-' || (t[k] >= 'a' && t[k] <= 'z'))) return t;
  return (t[i + 1] >= '0' && t[i + 1] <= '9') ? t.substr(0, i) : t;
}

inline std::vector<std::string> namen_ohne_version(const Json &liste) {
  std::vector<std::string> r;
  for (const Json &x : liste.l) r.push_back(ohne_version(x.text()));
  std::sort(r.begin(), r.end());
  return r;
}

// Kennung, nach der das Paket eine Änderung des Kerns einordnet (siehe bereiche.h): manche Arten unterscheidet es feiner.
inline std::string art_kennung(const Json &a) {
  const std::string k = a["kennung"].text(), art = a["art"].text();
  const bool neu_weg = art == "neu" || art == "entfernt";
  if (k == "allgemein.version" && art == "geaendert" && haupt_neben(a["vorher"].text()) == haupt_neben(a["nachher"].text())) return "allgemein.patch";
  if ((k == "belegeingang.texterkennung_paket" || k == "belegeingang.pdfa" || k == "belegeingang.trennen") && art == "geaendert" &&
      a["vorher"].art == Json::LISTE && a["nachher"].art == Json::LISTE && namen_ohne_version(a["vorher"]) == namen_ohne_version(a["nachher"]))
    return "belegeingang.paketversion";
  if ((k == "ablage.feldtyp" || k == "ablage.pflicht") && neu_weg) return "ablage.feld";
  if (k == "betrieb.paket" && art == "geaendert") return "betrieb.paket_update";
  if (k == "betrieb.paket_rechte" && neu_weg) return "betrieb.paket";
  if (k == "betrieb.automatisierung" && art == "geaendert") return "betrieb.automatisierung_an";
  return k;
}

// Änderungen aus dem Vergleich des Kerns ({ aenderungen: [{ kennung, pfad, art, vorher, nachher, satz }] }), nur was
// zählt. Ein neues oder entferntes Feld meldet der Kern zweimal (Feldart und Pflicht) – davon bleibt eine Zeile.
inline std::vector<Aenderung> zaehlende(const Json &vergleich, const std::vector<std::string> &auswahl) {
  std::vector<Aenderung> r;
  std::set<std::string> felder;
  for (const Json &a : vergleich["aenderungen"].l) {
    std::string k = art_kennung(a);
    if (k.empty() || !zaehlt(k, auswahl)) continue;
    if (k == "ablage.feld") {
      std::string pfad = a["pfad"].text();
      std::string feld = pfad.substr(pfad.find(':') == std::string::npos ? 0 : pfad.find(':') + 1);
      if (!felder.insert(feld).second) continue;
    }
    std::string s = a["satz"].text();
    r.push_back({k, s.empty() ? k : s});
  }
  return r;
}

// In Worten für das Feld „Änderung“: je Änderung eine Zeile, höchstens `hoechstens` Zeichen.
inline std::string als_text(const std::vector<Aenderung> &a, size_t hoechstens = 4000) {
  std::string r;
  for (size_t i = 0; i < a.size(); i++) {
    std::string z = "• " + a[i].satz + "\n";
    if (r.size() + z.size() > hoechstens - 40) {
      r += "… und " + std::to_string(a.size() - i) + " weitere (siehe JSON-Datei)\n";
      break;
    }
    r += z;
  }
  if (!r.empty()) r.pop_back();
  return r;
}

// ---- Nachweise ------------------------------------------------------------------------------------------------------

inline std::string nachweis_name(const std::string &kennung) {
  for (const NachweisArt &a : nachweis_arten())
    if (kennung == a.kennung) return a.name;
  return kennung;
}

// Zahlen eines Bereichs aus seinen Nachweisen ({ bereich, eintraege: [{ kennung, daten }], weitere? }): je Kennung die
// Anzahl der Einträge – bei Zählungen die Summe von daten.anzahl, bei Läufen mit daten.ok dazu die fehlgeschlagenen.
// „Sicherungsläufe 31 (1 fehlgeschlagen), Prüfungen 4“.
inline std::string zahlen(const Json &stand) {
  std::vector<std::string> reihe;
  std::map<std::string, long long> anzahl, nicht_ok;
  for (const Json &e : stand["eintraege"].l) {
    std::string k = e["kennung"].text();
    if (k.empty()) continue;
    if (!anzahl.count(k)) reihe.push_back(k);
    anzahl[k] += zaehlt_anzahl(k) ? (long long)e["daten"]["anzahl"].zahl(1) : 1;
    if (e["daten"]["ok"].art == Json::BOOL && !e["daten"]["ok"].b) nicht_ok[k]++;
  }
  std::string r;
  for (const std::string &k : reihe) {
    r += (r.empty() ? "" : ", ") + nachweis_name(k) + " " + std::to_string(anzahl[k]);
    if (nicht_ok[k]) r += " (" + std::to_string(nicht_ok[k]) + " nicht in Ordnung)";
  }
  long long w = (long long)stand["weitere"].zahl(0);
  if (w > 0) r += (r.empty() ? "" : ", ") + std::string("und ") + std::to_string(w) + " weitere";
  return r.empty() ? "nichts" : r;
}

// „Zahlen je Bereich“ aus den Nachweisen aller freigegebenen Bereiche, in der Reihenfolge der Bereiche:
// „Sicherung: Sicherungsläufe 31, Prüfungen 4“.
inline std::string zusammenfassung(const std::vector<Json> &staende) {
  std::string r;
  for (const Bereich &b : bereiche())
    for (const Json &s : staende)
      if (s["bereich"].text() == b.schluessel) r += std::string(b.name) + ": " + zahlen(s) + "\n";
  if (!r.empty()) r.pop_back();
  return r.size() > 4000 ? r.substr(0, 3990) + " …" : r;
}

// Personen zum Stichtag (Einträge zugang.benutzer); -1, wenn der Bereich Zugang nicht dabei ist.
inline int benutzer_zahl(const std::vector<Json> &staende) {
  for (const Json &s : staende)
    if (s["bereich"].text() == "zugang") {
      int n = 0;
      for (const Json &e : s["eintraege"].l)
        if (e["kennung"].text() == "zugang.benutzer") n++;
      return n;
    }
  return -1;
}

// Namen der enthaltenen Bereiche: „Zugang und Berechtigungen, Sicherung“.
inline std::string bereichsnamen(const std::vector<std::string> &schluessel) {
  std::string r;
  for (const Bereich &b : bereiche())
    for (const std::string &x : schluessel)
      if (x == b.schluessel) r += (r.empty() ? "" : ", ") + std::string(b.name);
  return r;
}

}  // namespace compliance

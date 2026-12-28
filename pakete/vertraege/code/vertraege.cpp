// Paket Verträge (dms-registry #159): rechnet die berechneten Felder eines Vertrags aus (Status, Kündigen bis,
// frühestes Ende, nächste Verlängerung, Ende, Laufzeit in Monaten, pro Monat) und schreibt nur, was sich ändert.
//
// Ereignisse: mappe.angelegt / mappe.geaendert (ein Vertrag), zeitplan.ausgefuehrt (Automatisierung „Verträge täglich
// prüfen“, DMS #1082) und paket.einstellungen_geaendert (alle Verträge – der Status hängt am Datum). Was das Paket selbst ändert, meldet Ablago ihm nicht zurück.
// Geschrieben wird mit „stand“: Hat ein Mensch dasselbe Feld inzwischen geändert, gewinnt der Mensch (409, nichts
// überschrieben). Die Berechnung steht in berechnung.h.
// Dazu ein Hinweis an Verträgen mit demselben Titel (dms-registry #461): Seit die Bezeichnung leer bleiben darf, lassen
// sich zwei Verträge derselben Art beim selben Anbieter sonst nicht unterscheiden.
#include <cstdint>
#include <cstring>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <vector>

#include "berechnung.h"
#include "kit.h"

namespace {

const char *TYP_SCHLUESSEL = "vertraege:vertrag";  // Kennung in Ablago ab 0.229.0: <paket>:<schluessel> (DMS #1084)
const int SEITE = 100;                             // Mappen je Abruf
const int HOECHSTENS = 5000;                       // Verträge je Durchgang (danach morgen weiter)
const char *BERECHNET[] = {"status", "kuendigen_bis", "fruehestes_ende", "naechste_verlaengerung", "ende", "laufzeit_monate", "pro_monat"};
const char *GLEICHER_TITEL = "gleicher_titel";  // Schlüssel des Hinweises und Eintrag im Speicher des Pakets
const char *GLEICHER_TITEL_TEXT = "Es gibt noch einen Vertrag mit demselben Titel. Mit einer Bezeichnung unterscheidest du beide.";
const size_t MERKEN = 1000;  // so viele Verträge mit Hinweis merkt sich das Paket (rund 40 KB)

void ergebnis(const std::string &t) { kit_result(t.c_str()); }

struct Frei { void operator()(kit_json *j) const { kit_json_free(j); } };
using Dokument = std::unique_ptr<kit_json, Frei>;  // gibt frei, was es gelesen hat: „alle“ liest bis zu 5000 Mappen

const kit_json *feld(const kit_json *j, const char *k) { return kit_json_get(j, k); }
std::string text(const kit_json *j) { return kit_json_text(j, ""); }
std::string text(const kit_json *j, const char *k) { return text(feld(j, k)); }

// Text als JSON-Zeichenkette.
std::string json_text(const std::string &t) {
  kit_text k = kit_text_new(SIZE_MAX);
  kit_add_quoted(&k, t.c_str());
  std::string r(k.data, k.len);
  kit_text_free(&k);
  return r;
}

struct Antwort { int status; Dokument json; };

Antwort api(const std::string &methode, const std::string &pfad, const std::string &body = "") {
  const std::string q = "{\"methode\":" + json_text(methode) + ",\"pfad\":" + json_text(pfad) + (body.empty() ? "" : ",\"body\":" + body) + "}";
  const int s = basis_api(q.data(), q.size());
  return {s, Dokument(kit_answer_json())};
}
// GET /mappen/{id} liefert die Mappe unter „mappe“, daneben Dokumente, Notizen, Rechte … (dms-registry #209: bis 1.4.0
// las das Paket die oberste Ebene und rechnete beim Speichern nichts neu). Die Form ohne Hülle gilt weiter.
const kit_json *mappe_aus(const kit_json *a) { return kit_json_kind_of(feld(a, "mappe")) == KIT_JSON_OBJECT ? feld(a, "mappe") : a; }

std::optional<vertrag::Datum> datum(const kit_json *w) { return kit_json_kind_of(w) == KIT_JSON_TEXT ? vertrag::lies_iso(text(w)) : std::nullopt; }

std::optional<vertrag::Zeitraum> zeitraum(const kit_json *w) {
  const double n = kit_json_number(feld(w, "anzahl"), -1);
  if (n < 0 || n > 1200 || n != (double)(int)n) return std::nullopt;
  std::string e = text(w, "einheit");
  vertrag::Einheit ein = e == "tage" ? vertrag::Einheit::TAGE : e == "wochen" ? vertrag::Einheit::WOCHEN
                       : e == "monate" ? vertrag::Einheit::MONATE : e == "jahre" ? vertrag::Einheit::JAHRE : vertrag::Einheit(-1);
  if ((int)ein < 0) return std::nullopt;
  return vertrag::Zeitraum{(int)n, ein};
}

vertrag::Eingabe eingabe(const kit_json *w) {
  vertrag::Eingabe e;
  e.beginn = datum(feld(w, "beginn"));
  e.vertragsende = datum(feld(w, "vertragsende"));
  e.gekuendigt_am = datum(feld(w, "gekuendigt_am"));
  e.bestaetigt_am = datum(feld(w, "kuendigung_bestaetigt_am"));
  e.mindestlaufzeit = zeitraum(feld(w, "mindestlaufzeit"));
  e.verlaengerung_um = zeitraum(feld(w, "verlaengerung_um"));
  e.kuendigungsfrist = zeitraum(feld(w, "kuendigungsfrist"));
  std::string d = text(w, "verlaengerung");
  e.danach = d == "verlängert sich um" ? vertrag::Danach::UM : d == "läuft unbefristet weiter" ? vertrag::Danach::UNBEFRISTET
           : d == "endet" ? vertrag::Danach::ENDET : vertrag::Danach::LEER;
  std::string z = text(w, "kuendigung_zum");
  e.zum = z == "Laufzeitende" ? vertrag::Zum::LAUFZEITENDE : z == "Monatsende" ? vertrag::Zum::MONATSENDE : z == "Quartalsende" ? vertrag::Zum::QUARTALSENDE
        : z == "Jahresende" ? vertrag::Zum::JAHRESENDE : z == "jederzeit" ? vertrag::Zum::JEDERZEIT : vertrag::Zum::LEER;
  const kit_json *b = feld(w, "betrag");
  if (kit_json_kind_of(b) == KIT_JSON_OBJECT) b = feld(b, "betrag");
  if (kit_json_kind_of(b) == KIT_JSON_NUMBER) e.betrag = kit_json_number(b, 0);
  e.zahlweise = text(w, "zahlweise");
  return e;
}

// Neuer Wert eines berechneten Feldes: Text (auch Datum), Zahl, Betrag mit Währung oder leer.
struct Wert {
  std::string text;             // Text, bei einem Betrag die Währung
  std::optional<double> zahl;
};

Wert neuer_wert(const std::string &k, const vertrag::Ergebnis &r, const kit_json *alt) {
  auto dat = [](const std::optional<vertrag::Datum> &d) { return Wert{d ? vertrag::iso(*d) : "", std::nullopt}; };
  if (k == "status") return {r.status, std::nullopt};
  if (k == "kuendigen_bis") return dat(r.kuendigen_bis);
  if (k == "fruehestes_ende") return dat(r.fruehestes_ende);
  if (k == "naechste_verlaengerung") return dat(r.naechste_verlaengerung);
  if (k == "ende") return dat(r.ende);
  if (k == "laufzeit_monate") return r.laufzeit_monate ? Wert{"", *r.laufzeit_monate} : Wert{};
  if (!r.pro_monat) return {};
  const std::string waehrung = text(feld(alt, "betrag"), "waehrung");
  return {waehrung.empty() ? "EUR" : waehrung, *r.pro_monat};
}

// Steht der Wert schon so da? Zahlen zählen nach ihrem Wert, nicht nach ihrer Schreibweise.
bool gleich(const kit_json *a, const Wert &n) {
  const kit_json_kind art = kit_json_kind_of(a);
  if (!n.zahl) return n.text.empty() ? art == KIT_JSON_NONE || art == KIT_JSON_NULL : art == KIT_JSON_TEXT && n.text == text(a);
  if (n.text.empty()) return art == KIT_JSON_NUMBER && kit_json_number(a, 0) == *n.zahl;
  const kit_json *b = feld(a, "betrag");
  return kit_json_count(a) == 2 && kit_json_kind_of(b) == KIT_JSON_NUMBER && kit_json_number(b, 0) == *n.zahl && text(a, "waehrung") == n.text;
}

// Ganze Zahlen und Beträge auf den Cent genau (die Berechnung rundet auf zwei Stellen).
void schreibe(kit_text *t, const Wert &n) {
  if (!n.zahl && n.text.empty()) kit_add(t, "null");
  else if (!n.zahl) kit_add_quoted(t, n.text.c_str());
  else if (n.text.empty()) kit_addf(t, "%.15g", *n.zahl);
  else {
    kit_addf(t, "{\"betrag\":%.15g,\"waehrung\":", *n.zahl);
    kit_add_quoted(t, n.text.c_str());
    kit_add(t, "}");
  }
}

// Eine Mappe (werte + geaendert) neu rechnen und nur Abweichungen schreiben. 0 = gut, 1 = übersprungen, 2 = Fehler.
int rechne_mappe(const std::string &id, const kit_json *m, const vertrag::Datum &heute) {
  const kit_json *w = feld(m, "werte");
  const vertrag::Ergebnis r = vertrag::rechne(eingabe(w), heute);
  kit_text t = kit_text_new(SIZE_MAX);
  for (const char *k : BERECHNET) {
    const Wert n = neuer_wert(k, r, w);
    if (gleich(feld(w, k), n)) continue;
    kit_addf(&t, "%s\"%s\":", t.len ? "," : "", k);
    schreibe(&t, n);
  }
  const std::string aenderung(t.data, t.len);
  const bool voll = t.cut;
  kit_text_free(&t);
  if (voll) return kit_fail(2, "Vertrag %s: nicht genug Speicher", id.c_str());
  if (aenderung.empty()) return 1;
  const kit_json *stand = feld(m, "geaendert");
  const std::string body = "{\"werte\":{" + aenderung + "}" + (kit_json_kind_of(stand) == KIT_JSON_TEXT ? ",\"stand\":" + json_text(text(stand)) : "") + "}";
  Antwort a = api("PUT", "/mappen/" + id, body);
  if (a.status == 409) { kit_log(KIT_INFO, "Vertrag %s: inzwischen von jemandem geändert – berechne beim nächsten Mal neu", id.c_str()); return 1; }
  if (a.status == 404) return 1;
  if (a.status != 200) return kit_fail(2, "Vertrag %s: Speichern HTTP %d", id.c_str(), a.status);
  return 0;
}

// Verträge, an denen der Hinweis „derselbe Titel“ steht – damit er wieder verschwindet, ohne jeden Vertrag anzufassen.
std::set<std::string> gemerkt() {
  std::set<std::string> ids;
  if (basis_store_read(GLEICHER_TITEL, strlen(GLEICHER_TITEL)) < 0) return ids;
  const Dokument liste(kit_answer_json());
  for (const kit_json *x = kit_json_first(liste.get()); x; x = kit_json_next(x)) ids.insert(text(x));
  return ids;
}
void merke(const std::set<std::string> &ids) {
  std::string t;
  for (const std::string &x : ids) t += (t.empty() ? "[" : ",") + json_text(x);
  t += t.empty() ? "[]" : "]";
  if (basis_store_write(GLEICHER_TITEL, strlen(GLEICHER_TITEL), t.data(), t.size()) < 0) kit_log(KIT_WARNING, "Speicher des Pakets voll – Hinweis nicht gemerkt");
}

// Hinweise setzen und wegnehmen. je: Titel → Verträge mit diesem Titel.
void gleiche_titel(const std::map<std::string, std::vector<std::string>> &je) {
  const std::set<std::string> vorher = gemerkt();
  std::set<std::string> nachher;
  for (const auto &x : je) {
    if (x.first.empty() || x.second.size() < 2) continue;
    for (const std::string &id : x.second) {
      if (vorher.count(id)) { nachher.insert(id); continue; }
      if (nachher.size() >= MERKEN) continue;
      Antwort a = api("PUT", "/mappen/" + id + "/hinweise/" + GLEICHER_TITEL, "{\"text\":" + json_text(GLEICHER_TITEL_TEXT) + "}");
      if (a.status >= 200 && a.status < 300) nachher.insert(id);
      else if (a.status != 404) kit_log(KIT_WARNING, "Vertrag %s: Hinweis HTTP %d", id.c_str(), a.status);
    }
  }
  for (const std::string &id : vorher) {
    if (nachher.count(id)) continue;
    Antwort a = api("DELETE", "/mappen/" + id + "/hinweise/" + GLEICHER_TITEL);
    if (a.status >= 500) nachher.insert(id);  // beim nächsten Mal wieder versuchen
  }
  if (nachher != vorher) merke(nachher);
}

vertrag::Datum heute_aus(const kit_json *e) {
  std::string s = text(feld(e, "daten"), "datum");
  if (s.empty()) s = text(e, "erstellt");
  if (auto d = vertrag::lies_iso(s.substr(0, 10))) return *d;
  return {2026, 1, 1};
}

std::string typ_id(const kit_json *e) {
  std::string t = text(feld(e, "daten"), "typ");
  if (!t.empty()) return t;
  Antwort a = api("GET", "/typen");
  const kit_json *liste = kit_json_kind_of(a.json.get()) == KIT_JSON_LIST ? a.json.get() : feld(a.json.get(), "typen");
  for (const kit_json *x = kit_json_first(liste); x; x = kit_json_next(x))
    if (text(x, "schluessel") == TYP_SCHLUESSEL) return text(x, "id");
  return "";
}

// Alle Verträge in Seiten; f(id, Mappe). false = Lesen fehlgeschlagen.
template <typename F> bool jeder(const std::string &typ, F f) {
  for (int von = 0; von < HOECHSTENS; von += SEITE) {
    Antwort s = api("GET", "/mappen?sicht=typ:" + typ + "&von=" + std::to_string(von) + "&anzahl=" + std::to_string(SEITE));
    if (s.status != 200) { kit_log(KIT_ERROR, "Verträge lesen: HTTP %d", s.status); return false; }
    int anzahl = 0;
    for (const kit_json *m = kit_json_first(feld(s.json.get(), "mappen")); m; m = kit_json_next(m), anzahl++) f(text(m, "id"), m);
    if (anzahl < SEITE) break;
  }
  return true;
}

// Kann diese Änderung den Titel ändern? Der Titel besteht aus Vertragsart, Bezeichnung, Betrifft und der Gegenseite.
bool titel_betroffen(const kit_json *e) {
  const kit_json *felder = feld(feld(e, "daten"), "felder");
  if (kit_json_kind_of(felder) != KIT_JSON_LIST || !kit_json_first(felder)) return true;
  for (const kit_json *f = kit_json_first(felder); f; f = kit_json_next(f))
    for (const char *k : {"art", "bezeichnung", "betrifft", "von", "an"}) if (text(f) == k) return true;
  return false;
}
void titel_nach_aenderung(const kit_json *e) {
  if (!titel_betroffen(e)) return;
  const std::string typ = typ_id(e);
  if (typ.empty()) return;
  std::map<std::string, std::vector<std::string>> je;
  if (jeder(typ, [&](const std::string &id, const kit_json *m) { je[text(m, "titel")].push_back(id); })) gleiche_titel(je);
}

int eine(const kit_json *e) {
  const std::string id = text(feld(e, "daten"), "mappe");
  if (id.empty() || id.size() > 64) return 0;
  // Nur die berechneten Felder geändert? Dann nichts zu tun (Ablago meldet eigene Änderungen ohnehin nicht).
  const kit_json *felder = feld(feld(e, "daten"), "felder");
  if (kit_json_kind_of(felder) == KIT_JSON_LIST && kit_json_first(felder)) {
    bool nur = true;
    for (const kit_json *f = kit_json_first(felder); f; f = kit_json_next(f)) {
      bool b = false;
      for (const char *k : BERECHNET) b = b || text(f) == k;
      nur = nur && b;
    }
    if (nur) { ergebnis("Nur berechnete Felder geändert – nichts zu tun"); return 0; }
  }
  Antwort m = api("GET", "/mappen/" + id);
  if (m.status == 404) { ergebnis("Den Vertrag gibt es nicht mehr – nichts zu tun"); return 0; }
  if (m.status != 200) return kit_fail(2, "Vertrag lesen: HTTP %d", m.status);
  int r = rechne_mappe(id, mappe_aus(m.json.get()), heute_aus(e));
  if (r == 2) return 2;
  titel_nach_aenderung(e);
  ergebnis(r == 0 ? "Vertrag neu berechnet" : "Vertrag unverändert");
  return 0;
}

int alle(const kit_json *e) {
  const std::string typ = typ_id(e);
  if (typ.empty()) { ergebnis("Mappentyp Vertrag nicht gefunden – nichts zu tun"); return 0; }
  const vertrag::Datum heute = heute_aus(e);
  int geaendert = 0, gesehen = 0, fehler = 0;
  std::map<std::string, std::vector<std::string>> je;
  if (!jeder(typ, [&](const std::string &id, const kit_json *m) {
        gesehen++;
        int r = rechne_mappe(id, m, heute);
        geaendert += r == 0;
        fehler += r == 2;
        je[text(m, "titel")].push_back(id);
      }))
    return 2;
  gleiche_titel(je);
  ergebnis(std::to_string(gesehen) + (gesehen == 1 ? " Vertrag" : " Verträge") + " geprüft, " + std::to_string(geaendert) + " neu berechnet" +
           (fehler ? ", " + std::to_string(fehler) + " nicht gespeichert" : ""));
  return fehler && !geaendert ? 2 : 0;
}

int verarbeite(const kit_json *e) {
  const std::string art = text(e, "art");
  if (!kit_json_bool(feld(feld(e, "einstellungen"), "aktiv"), 1)) { ergebnis("Berechnung ausgeschaltet (Einstellungen des Pakets)"); return 0; }
  if (art == "mappe.angelegt" || art == "mappe.geaendert") return eine(e);
  if (art == "zeitplan.ausgefuehrt" || art == "paket.einstellungen_geaendert") return alle(e);
  return 0;
}

}  // namespace

KIT_EVENT(json, len) { return verarbeite(Dokument(kit_json_read(json, len)).get()); }

// Paket „Übersetzen“: übersetzt einen Text auf Knopfdruck (Schnittstelle dms:uebersetzen, DMS #732).
//
// Die Modelle stammen aus Firefox Translations (Bergamot) und liegen im Paket (Deutsch ↔ Englisch) bzw. in den
// Zusatzpaketen „uebersetzen.<sprache>“ (Sprache ↔ Englisch). Zwischen zwei anderen Sprachen geht der Weg über Englisch.
// Es ist immer nur ein Modell im Speicher. Kein Netz, keine Rechte an Mappen oder Dokumenten.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <vector>

#include "json.h"
#include "satz.h"
#include "sprache.h"

#ifdef __wasm__
#define DMS(name) __attribute__((import_module("dms"), import_name(#name)))
#define EXPORT(name) __attribute__((export_name(#name)))
#else
#define DMS(name)
#define EXPORT(name)
#endif
extern "C" DMS(datei) int32_t dms_datei(const char *, int32_t);
extern "C" DMS(antwort_laenge) int32_t dms_antwort_laenge();
extern "C" DMS(antwort_lesen) int32_t dms_antwort_lesen(char *, int32_t);
extern "C" DMS(ergebnis) int32_t dms_ergebnis(const char *, int32_t);

namespace {

struct Sprache { const char *kennung, *lang, *de, *en; };
// Sprachen, für die es ein Paket gibt; „lang“ ist die Kennung der Spracherkennung (wie in der Texterkennung).
const Sprache SPRACHEN[] = {
    {"de", "deu", "Deutsch", "German"},       {"en", "eng", "Englisch", "English"},   {"fr", "fra", "Französisch", "French"},
    {"es", "spa", "Spanisch", "Spanish"},     {"it", "ita", "Italienisch", "Italian"}, {"nl", "nld", "Niederländisch", "Dutch"},
    {"pl", "pol", "Polnisch", "Polish"},      {"tr", "tur", "Türkisch", "Turkish"},
};

const Sprache *finde(const std::string &s) {
  for (const Sprache &x : SPRACHEN) if (s == x.kennung || s == x.lang) return &x;
  return nullptr;
}
std::string kurz(const std::string &s) { return s.substr(0, s.find('-')); }  // „pt-BR“ → „pt“

bool lies_datei(const std::string &name, std::string &ziel) {
  int32_t n = dms_datei(name.c_str(), (int32_t)name.size());
  if (n <= 0) return false;
  ziel.resize((size_t)n);
  return dms_antwort_lesen(ziel.data(), n) == n;
}

// Ordner des Modells: Deutsch liegt in diesem Paket, alles andere im Zusatzpaket der Sprache.
std::string stamm(const std::string &von, const std::string &nach) {
  const std::string andere = von == "en" ? nach : von;
  return (andere == "de" ? "" : "uebersetzen." + andere + "/") + von + "-" + nach;
}

std::unique_ptr<Uebersetzer> lade_modell(const std::string &von, const std::string &nach) {
  const std::string s = stamm(von, nach);
  std::string m, a, w;
  if (!lies_datei(s + ".wortteile", w) || !lies_datei(s + ".auswahl", a) || !lies_datei(s + ".modell", m)) return nullptr;
  std::unique_ptr<Uebersetzer> u(new Uebersetzer(von, nach));
  if (!u->lade(std::move(m), std::move(a), std::move(w))) return nullptr;
  return u;
}

int32_t antworte(const std::string &text, const std::string &von) {
  const std::string j = "{\"text\":" + jsonText(text) + (von.empty() ? "" : ",\"von\":" + jsonText(von)) + "}";
  return dms_ergebnis(j.c_str(), (int32_t)j.size());
}
int32_t fehler(const std::string &text) {
  const std::string j = "{\"fehler\":" + jsonText(text) + "}";
  return dms_ergebnis(j.c_str(), (int32_t)j.size());
}

// Sprache eines Absatzes, wenn sie deutlich ist; sonst leer.
std::string erkannt(const std::string &t, double ab) {
  const ErkannteSprache e = erkenneSprache(t);
  if (e.konfidenz < ab) return "";
  const Sprache *s = finde(e.sprache);
  return s ? s->kennung : e.sprache;
}

int32_t uebersetze(const Json &e) {
  const std::string text = e["text"].text(), nach = kurz(e["nach"].text());
  const bool deutsch = nach == "de";
  const Sprache *ziel = finde(nach);
  auto name = [&](const std::string &s) { const Sprache *x = finde(s); return x ? std::string(deutsch ? x->de : x->en) : "„" + s + "“"; };
  if (!ziel) return fehler("Translating into “" + nach + "” is not supported.");

  // Ausgangssprache: von Ablago, sonst selbst erkannt.
  std::string von = kurz(e["von"].text());
  if (von.empty()) von = erkannt(text, 0);
  if (von.empty())
    return fehler(deutsch ? "Die Ausgangssprache ist nicht zu erkennen – der Text ist zu kurz oder gemischt."
                          : "The source language could not be detected – the text is too short or mixed.");

  std::vector<Stueck> stuecke = zerlege_text(text, e["format"].text() == "markdown");

  // Gemischte Texte: Ein Absatz, der deutlich in einer anderen Sprache steht, wird aus dieser übersetzt.
  std::map<int, std::string> absaetze;
  for (const Stueck &s : stuecke) if (!s.fest) absaetze[s.absatz] += s.satz.text + " ";
  std::map<int, std::string> sprache;
  std::string andere;
  for (const auto &a : absaetze) {
    std::string l = erkannt(a.second, 0.6);
    if (l.empty() || !finde(l)) l = von;
    if (l != nach && andere.empty()) andere = l;
    sprache[a.first] = l;
  }
  if (von == nach && !andere.empty()) von = andere;

  // Sätze nach Ausgangssprache sammeln; je Sprache ein Weg, höchstens über Englisch.
  std::map<std::string, std::vector<Satz *>> gruppen;
  for (Stueck &s : stuecke) if (!s.fest && sprache[s.absatz] != nach) gruppen[sprache[s.absatz]].push_back(&s.satz);
  std::vector<Satz *> weiter;  // liegt auf Englisch vor und muss noch in die Zielsprache
  for (auto &g : gruppen) {
    if (!finde(g.first)) return fehler(deutsch ? "Für die Sprache " + name(g.first) + " gibt es kein Modell." : "There is no model for the language " + name(g.first) + ".");
    if (g.first != "en") {
      std::unique_ptr<Uebersetzer> u = lade_modell(g.first, "en");
      if (!u) return fehler(deutsch ? "Für " + name(g.first) + " fehlt das Zusatzpaket „Übersetzen – " + finde(g.first)->de + "“."
                                    : "The add-on package “Übersetzen – " + std::string(finde(g.first)->de) + "” for " + name(g.first) + " is missing.");
      for (Satz *s : g.second) *s = u->uebersetze(*s);
    }
    if (nach != "en") weiter.insert(weiter.end(), g.second.begin(), g.second.end());
  }
  if (!weiter.empty()) {
    std::unique_ptr<Uebersetzer> u = lade_modell("en", nach);
    if (!u) return fehler("The add-on package “Übersetzen – " + std::string(ziel->de) + "” for " + name(nach) + " is missing.");
    for (Satz *s : weiter) *s = u->uebersetze(*s);
  }

  std::string aus;
  for (const Stueck &s : stuecke) aus += s.fest ? s.roh : schreibe_satz(s.satz);
  return antworte(aus, von);
}

char *eingang;

}  // namespace

extern "C" EXPORT(dms_puffer) char *dms_puffer(int32_t n) {
  free(eingang);
  eingang = (char *)malloc((size_t)n + 1);
  if (eingang) eingang[n] = 0;
  return eingang;
}

extern "C" EXPORT(dms_ereignis) int32_t dms_ereignis(char *, int32_t) { return 0; }

extern "C" EXPORT(dms_aktion) int32_t dms_aktion(char *json, int32_t n) {
  const Json e = JsonLeser::lies(json, (size_t)n);
  if (e["aktion"].text() != "dms:uebersetzen") return fehler("Dieses Paket hat keine weiteren Aktionen.");
  uebersetze(e);
  return 0;
}

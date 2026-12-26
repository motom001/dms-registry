// Rechnungspositionen aus dem Text eines Belegs (dms-registry #162): Zeilen, in denen Menge × Einzelpreis = Gesamtpreis
// aufgeht, dazu Zeilen mit nur einem Preis (Versand, Kassenbon) – die aber nur, wenn damit die Summe zum Rechnungsbetrag
// passt. Ohne Ablago testbar (tests/positionen_test.cpp). Alles hier ist ein Vorschlag, den eine Person bestätigt.
#pragma once
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <optional>
#include <string>
#include <vector>

#include "rechnung.h"

namespace positionen {

const size_t ZEILEN_MAX = 200, TEXTZEILEN_MAX = 5000, WOERTER_MAX = 60;

struct Zeile {
  std::optional<double> nr, menge, einzelpreis, ust_satz;
  double gesamt = 0;
  std::string beschreibung, einheit, artikelnummer;
};
struct Auslese {
  std::vector<Zeile> zeilen;
  double summe = 0;        // mit Umsatzsteuer, wenn die Zeilen einen Satz haben
  bool passt = false;      // zum Rechnungsbetrag
};

// Text auf höchstens n Bytes kürzen, ohne ein Zeichen zu zerschneiden.
inline std::string kurz(const std::string &s, size_t n) {
  if (s.size() <= n) return s;
  while (n && ((unsigned char)s[n] & 0xc0) == 0x80) n--;
  return s.substr(0, n);
}
inline std::string klein(std::string s) {
  for (char &c : s) if (c >= 'A' && c <= 'Z') c = (char)(c + 32);
  return s;
}
inline bool beginnt(const std::string &s, const std::string &mit) { return s.rfind(mit, 0) == 0; }
inline bool ersetze(std::string &s, const std::string &von, const std::string &nach) {
  bool da = false;
  for (size_t i = 0; (i = s.find(von, i)) != std::string::npos; i += nach.size()) { s.replace(i, von.size(), nach); da = true; }
  return da;
}

struct Zahl {
  double wert;
  int nachkomma;
};
// Deutsche und englische Zahlen: „1.234,56“, „1,234.56“, „12.99“, „3“, „-5,00“, „5,00-“. „1.000“ kann eins oder tausend
// sein – dann kommen beide Lesarten. Daten („12.11.2026“) und Nummern mit führenden Teilen sind keine Zahlen.
inline std::vector<Zahl> zahlen(std::string s) {
  bool minus = false;
  if (!s.empty() && (s[0] == '-' || s[0] == '+')) { minus = s[0] == '-'; s.erase(0, 1); }
  else if (s.size() > 1 && s.back() == '-') { minus = s[s.size() - 2] != ',' && s[s.size() - 2] != '.'; s.pop_back(); }
  if (s.size() > 1 && s.back() == ',') s.pop_back();  // „49,–“ und „49,-“
  if (s.empty() || s.size() > 14 || !isdigit((unsigned char)s[0]) || !isdigit((unsigned char)s.back())) return {};
  std::vector<std::string> teile(1);
  std::string trenner;
  for (char c : s) {
    if (isdigit((unsigned char)c)) teile.back() += c;
    else if (c == '.' || c == ',') { trenner += c; teile.push_back(""); }
    else return {};
  }
  for (const std::string &t : teile) if (t.empty()) return {};
  auto wert = [&](size_t ganze) {
    std::string z;
    for (size_t i = 0; i < teile.size(); i++) z += (i == ganze ? "." : "") + teile[i];
    return (minus ? -1 : 1) * strtod(z.c_str(), nullptr);
  };
  auto tausender = [&](size_t bis) {
    if (teile[0].size() > 3) return false;
    for (size_t i = 1; i < bis; i++) if (teile[i].size() != 3) return false;
    return true;
  };
  const size_t n = teile.size();
  if (n == 1) return {{wert(n), 0}};
  std::vector<Zahl> r;
  const char letzter = trenner.back();
  const bool gemischt = std::count(trenner.begin(), trenner.end(), letzter) == 1 && n > 2;
  // Der letzte Trenner ist das Komma vor den Nachkommastellen …
  if ((n == 2 || gemischt) && teile[n - 1].size() <= 5 && (n == 2 || tausender(n - 1))) r.push_back({wert(n - 1), (int)teile[n - 1].size()});
  // … oder alle trennen Tausender.
  if (!gemischt && teile[0] != "0" && tausender(n)) r.push_back({wert(n), 0});
  return r;
}

inline bool ist_einheit(std::string w) {
  w = klein(w);
  if (!w.empty() && w.back() == '.') w.pop_back();
  static const char *E[] = {"stk", "stck", "stück", "st", "std", "stunde", "stunden", "h", "min", "m", "m²", "m2", "qm", "m³", "m3", "cbm", "lfm", "cm", "mm",
                            "kg", "g", "t", "l", "ltr", "liter", "ml", "pkg", "pck", "paket", "pakete", "packung", "psch", "pausch", "pauschal", "pauschale",
                            "monat", "monate", "tag", "tage", "km", "kwh", "set", "satz", "rolle", "rollen", "dose", "dosen", "karton", "sack", "paar", "aw",
                            "pcs", "pc", "ea", "hrs", "hour", "hours", "unit", "units", "day", "days", "month", "months"};
  for (const char *e : E) if (w == e) return true;
  return false;
}
// Zeilen, die rechnen statt etwas zu nennen: Summen, Steuer, Übertrag, Zahlung.
inline bool ist_summenzeile(const std::string &beschreibung) {
  const std::string k = klein(beschreibung);
  static const char *W[] = {"summe", "zwischensumme", "gesamt", "endsumme", "endbetrag", "rechnungsbetrag", "betrag", "nettobetrag", "nettosumme", "bruttobetrag",
                            "netto", "brutto", "mwst", "ust", "umsatzsteuer", "mehrwertsteuer", "steuer", "übertrag", "Übertrag", "zu zahlen", "zahlbetrag", "skonto",
                            "total", "subtotal", "vat", "tax", "amount", "zzgl", "zuzügl", "inkl", "enthalten", "davon", "anzahlung", "gegeben", "rückgeld", "Rückgeld", "bar ", "ec-", "girocard", "kartenzahlung", "visa", "mastercard"};
  for (const char *w : W)
    if (beginnt(k, w)) {
      const std::string rest = k.substr(std::string(w).size());
      // „Gesamtreinigung“ ist eine Leistung, „Gesamtbetrag“ nicht.
      if (std::string(w) != "gesamt" || rest.empty() || !isalpha((unsigned char)rest[0]) || beginnt(rest, "betrag") || beginnt(rest, "summe") || beginnt(rest, "preis") || beginnt(rest, "netto") || beginnt(rest, "brutto")) return true;
    }
  return k == "bar";
}

struct Wort {
  std::string t;                // ohne Währung
  std::vector<Zahl> zahlen;
  bool prozent = false, mal = false;
  bool geld() const { return !prozent && std::any_of(zahlen.begin(), zahlen.end(), [](const Zahl &z) { return z.nachkomma == 2; }); }
};
inline std::vector<Wort> woerter(std::string zeile) {
  ersetze(zeile, "\xc2\xa0", " "); ersetze(zeile, "\xe2\x80\xaf", " "); ersetze(zeile, "\t", " "); ersetze(zeile, "|", " ");
  ersetze(zeile, "−", "-"); ersetze(zeile, ",–", ","); ersetze(zeile, "×", " x ");
  ersetze(zeile, "€", " € ");
  std::vector<Wort> r;
  for (size_t i = 0; i < zeile.size() && r.size() < WOERTER_MAX;) {
    while (i < zeile.size() && isspace((unsigned char)zeile[i])) i++;
    size_t j = i;
    while (j < zeile.size() && !isspace((unsigned char)zeile[j])) j++;
    if (j == i) break;
    std::string w = zeile.substr(i, j - i);
    i = j;
    if (w == "€" || w == "EUR" || w == "Euro") continue;
    if (w == "%") { if (!r.empty()) r.back().prozent = true; continue; }
    if (w.size() > 1 && w.back() == '*') w.pop_back();
    if (w == "x" || w == "X" || w == "*" || w == "@" || w == "à" || w == "á") { Wort m; m.t = w; m.mal = true; r.push_back(m); continue; }
    Wort x;
    x.t = w;
    if (w.back() == '%') { x.prozent = true; x.zahlen = zahlen(w.substr(0, w.size() - 1)); r.push_back(x); continue; }
    x.zahlen = zahlen(w);
    if (x.zahlen.empty() && isdigit((unsigned char)w[0])) {
      // „2x“, „3Stk“, „1,5h“ – Zahl und Rest trennen.
      size_t k = 0;
      while (k < w.size() && (isdigit((unsigned char)w[k]) || w[k] == ',' || w[k] == '.')) k++;
      const std::string rest = w.substr(k);
      auto z = zahlen(w.substr(0, k));
      if (!z.empty() && (rest == "x" || rest == "X" || ist_einheit(rest))) {
        Wort q; q.t = w.substr(0, k); q.zahlen = z; r.push_back(q);
        x.zahlen.clear(); x.t = rest; x.mal = klein(rest) == "x";
      }
    }
    r.push_back(x);
  }
  return r;
}

inline bool passt_produkt(double q, double e, double g) { return std::fabs(rechnung::runde(q * e) - g) < 0.0101; }
inline bool hat_buchstaben(const std::string &s) {
  int n = 0;
  for (unsigned char c : s) n += isalpha(c) || c >= 0xc3;
  return n >= 2;
}
// Führende Positionsnummer: „1“, „1.“, „001“, „1.2“.
inline bool ist_nummer(const std::string &w) {
  if (w.empty() || w.size() > 6 || !isdigit((unsigned char)w[0])) return false;
  for (char c : w) if (!isdigit((unsigned char)c) && c != '.') return false;
  return true;
}
inline std::string verbinde(const std::vector<Wort> &w, const std::vector<bool> &weg, size_t bis) {
  std::string s;
  for (size_t i = 0; i < bis && i < w.size(); i++)
    if (!weg[i]) s += (s.empty() ? "" : " ") + w[i].t + (w[i].prozent && w[i].t.back() != '%' ? " %" : "");
  while (!s.empty() && (s.back() == ' ' || s.back() == '-' || s.back() == ':')) s.pop_back();
  return s;
}

struct Treffer { size_t q, e, g; double menge, einzel, gesamt; };
// Beste Lesart einer Zeile: Menge × Einzelpreis = Gesamtpreis. Am ersten Wort steht oft die Positionsnummer – als Menge
// zählt es nur, wenn sonst nichts passt.
inline std::optional<Treffer> produkt(const std::vector<Wort> &w) {
  std::optional<Treffer> best;
  for (size_t g = w.size(); g-- > 2;) {
    if (!w[g].geld()) continue;
    for (size_t b = g; b-- > 1;)
      for (size_t a = b; a-- > 0;) {
        if (w[a].prozent || w[b].prozent) continue;
        for (const Zahl &za : w[a].zahlen) for (const Zahl &zb : w[b].zahlen) for (const Zahl &zg : w[g].zahlen) {
          if (zg.nachkomma != 2 || zg.wert == 0) continue;
          const bool umgekehrt = za.nachkomma >= 2 && zb.nachkomma < 2;  // „1,29 x 2“
          const Zahl &q = umgekehrt ? zb : za, &e = umgekehrt ? za : zb;
          if (e.nachkomma < 2) continue;
          double einzel = e.wert;
          if (!passt_produkt(q.wert, einzel, zg.wert)) {
            if (zg.wert >= 0 || !passt_produkt(q.wert, -einzel, zg.wert)) continue;
            einzel = -einzel;
          }
          Treffer t{umgekehrt ? b : a, umgekehrt ? a : b, g, q.wert, einzel, zg.wert};
          if (t.q != 0) return t;
          if (!best) best = t;
        }
      }
    if (best) return best;
  }
  return best;
}

inline Zeile zeile_aus(const std::vector<Wort> &w, const Treffer &t) {
  Zeile z;
  z.menge = t.menge; z.gesamt = t.gesamt;
  if (std::fabs(rechnung::runde(t.einzel) - t.einzel) < 1e-9) z.einzelpreis = t.einzel;  // „0,2534“ je kWh passt nicht in ein Betragsfeld
  std::vector<bool> weg(w.size(), false);
  weg[t.q] = weg[t.e] = weg[t.g] = true;
  if (t.q + 1 < w.size() && !w[t.q + 1].mal && ist_einheit(w[t.q + 1].t)) { z.einheit = w[t.q + 1].t; weg[t.q + 1] = true; }
  for (size_t i = 0; i < w.size(); i++) {
    if (w[i].mal && (i == t.q + 1 || i + 1 == t.q || i == t.e + 1 || i + 1 == t.e)) weg[i] = true;
    if (w[i].prozent && i > std::min(t.q, t.e) && !w[i].zahlen.empty()) { z.ust_satz = w[i].zahlen[0].wert; weg[i] = true; }
    if (w[i].geld() && i > std::min(t.q, t.e)) weg[i] = true;
  }
  if (t.q != 0 && ist_nummer(w[0].t)) {
    weg[0] = true;
    if (!w[0].zahlen.empty() ? w[0].zahlen[0].nachkomma == 0 : w[0].t.find('.') == w[0].t.size() - 1) z.nr = strtod(w[0].t.c_str(), nullptr);
  }
  z.beschreibung = kurz(verbinde(w, weg, t.g), 280);
  return z;
}

// Zeile mit genau einem Preis am Ende: „Versandkosten 4,90“, „Brot 2,49 B“ (Steuerkennzeichen auf Kassenbons).
inline std::optional<Zeile> einzelpreis_zeile(const std::vector<Wort> &w) {
  if (w.size() < 2) return std::nullopt;
  size_t g = w.size() - 1;
  if (!w[g].geld() && w[g].t.size() == 1) g--;
  if (!g || !w[g].geld()) return std::nullopt;
  for (size_t i = 0; i < g; i++) if (w[i].geld()) return std::nullopt;
  Zeile z;
  for (const Zahl &x : w[g].zahlen) if (x.nachkomma == 2) z.gesamt = x.wert;
  std::vector<bool> weg(w.size(), false);
  if (w[0].t.back() == '.' && ist_nummer(w[0].t) && g > 1) weg[0] = true;
  z.beschreibung = kurz(verbinde(w, weg, g), 280);
  if (!hat_buchstaben(z.beschreibung) || z.gesamt == 0) return std::nullopt;
  return z;
}

// Zeile „2 Stk x 1,29“ ohne Gesamtpreis (Kassenbon; der Preis steht in der Zeile davor oder danach).
struct Mal { double menge, einzel; std::string einheit; };
inline std::optional<Mal> mal_zeile(const std::vector<Wort> &w) {
  if (w.size() < 3 || w.size() > 5) return std::nullopt;
  std::vector<const Zahl *> z;
  bool mal = false;
  std::string einheit;
  for (const Wort &x : w) {
    if (x.mal) mal = true;
    else if (!x.zahlen.empty() && !x.prozent) z.push_back(&x.zahlen[0]);
    else if (ist_einheit(x.t)) einheit = x.t;
    else return std::nullopt;
  }
  if (!mal || z.size() != 2) return std::nullopt;
  const bool umgekehrt = z[0]->nachkomma == 2 && z[1]->nachkomma != 2;
  const Zahl &q = *z[umgekehrt ? 1 : 0], &e = *z[umgekehrt ? 0 : 1];
  if (e.nachkomma != 2) return std::nullopt;
  return Mal{q.wert, e.wert, einheit};
}

inline double summe(const std::vector<Zeile> &z, bool mit_steuer) {
  double s = 0;
  for (const Zeile &x : z) s += x.gesamt + (mit_steuer && x.ust_satz ? rechnung::runde(x.gesamt * *x.ust_satz / 100) : 0);
  return rechnung::runde(s);
}
inline bool gleich(double a, double b, size_t n) { return std::fabs(a - b) <= 0.01 * (double)std::max<size_t>(n, 1) + 1e-9; }

// Netto oder brutto? Der Umsatzsteuersatz kommt nur an die Zeilen, wenn die Rechnung damit aufgeht – mit Satz gelten in
// Ablago die Preise netto. Sonst bleiben die Zeilen ohne Satz.
inline bool ordne_steuer(std::vector<Zeile> &z, const std::optional<double> &betrag, const std::vector<double> &saetze) {
  const std::vector<Zeile> gelesen = z;
  for (Zeile &x : z) x.ust_satz.reset();
  if (!betrag || z.empty()) return false;
  const double ziel = std::fabs(*betrag), netto = std::fabs(summe(z, false));
  if (gleich(netto, ziel, z.size())) return true;
  if (std::all_of(gelesen.begin(), gelesen.end(), [](const Zeile &x) { return x.ust_satz.has_value(); }) && gleich(std::fabs(summe(gelesen, true)), ziel, z.size())) {
    z = gelesen;
    return true;
  }
  for (double s : saetze) {
    if (!gleich(rechnung::runde(netto * (1 + s / 100)), ziel, z.size())) continue;
    for (Zeile &x : z) x.ust_satz = s;
    return true;
  }
  return false;
}

inline Auslese fertig(std::vector<Zeile> z, bool passt, bool minus) {
  if (z.size() > ZEILEN_MAX) z.resize(ZEILEN_MAX);
  // Gutschrift: Auf dem Papier stehen die Preise meist ohne Minus, in Ablago hat sie eins.
  if (minus && summe(z, false) > 0)
    for (Zeile &x : z) { x.gesamt = -x.gesamt; if (x.einzelpreis) x.einzelpreis = -*x.einzelpreis; }
  double nr = 0;
  for (Zeile &x : z) {
    if (!x.nr) x.nr = nr + 1;
    nr = *x.nr;
    if (x.beschreibung.empty()) x.beschreibung = "Position " + std::to_string((long long)nr);
  }
  Auslese a;
  a.summe = summe(z, true);
  a.passt = passt;
  a.zeilen = std::move(z);
  return a;
}

inline Auslese aus_text(const std::string &text, const std::optional<double> &betrag) {
  struct Eintrag { Zeile z; bool sicher; size_t zeile; };
  std::vector<Eintrag> e;
  std::vector<double> saetze;
  std::string davor;            // letzte Zeile, die eine Beschreibung sein kann
  std::optional<Mal> mal_davor;
  bool summen_erreicht = false;
  size_t nr = 0;
  for (size_t i = 0; i < text.size() && nr < TEXTZEILEN_MAX; nr++) {
    size_t j = text.find_first_of("\n\f", i);
    if (j == std::string::npos) j = text.size();
    const std::string roh = kurz(text.substr(i, j - i), 1000);
    i = j + 1;
    const std::vector<Wort> w = woerter(roh);
    for (const Wort &x : w)
      if (x.prozent && !x.zahlen.empty() && x.zahlen[0].wert > 0 && x.zahlen[0].wert <= 30 && std::find(saetze.begin(), saetze.end(), x.zahlen[0].wert) == saetze.end())
        saetze.push_back(x.zahlen[0].wert);
    if (w.empty()) continue;
    std::optional<Mal> mal_jetzt;
    if (auto t = produkt(w)) {
      Zeile z = zeile_aus(w, *t);
      if (ist_summenzeile(z.beschreibung)) { davor.clear(); continue; }
      if (!hat_buchstaben(z.beschreibung)) {
        z.beschreibung = davor.empty() ? z.beschreibung : davor;
        // Stand die Beschreibung mit einem Preis allein in der Zeile davor, ist es dieselbe Position.
        if (!e.empty() && !e.back().sicher && e.back().zeile + 1 == nr && gleich(e.back().z.gesamt, z.gesamt, 1)) { z.beschreibung = e.back().z.beschreibung; e.pop_back(); }
      }
      e.push_back({z, true, nr});
      davor.clear();
    } else if (auto m = mal_zeile(w)) {
      if (!e.empty() && !e.back().sicher && e.back().zeile + 1 == nr && passt_produkt(m->menge, m->einzel, e.back().z.gesamt)) {
        e.back().z.menge = m->menge; e.back().z.einzelpreis = m->einzel; e.back().z.einheit = m->einheit; e.back().sicher = true;
      } else mal_jetzt = m;
    } else if (auto z = einzelpreis_zeile(w)) {
      if (ist_summenzeile(z->beschreibung)) summen_erreicht = true;
      else if (mal_davor && passt_produkt(mal_davor->menge, mal_davor->einzel, z->gesamt)) {
        z->menge = mal_davor->menge; z->einzelpreis = mal_davor->einzel; z->einheit = mal_davor->einheit;
        e.push_back({*z, true, nr});
      } else if (!summen_erreicht) e.push_back({*z, false, nr});
      davor.clear();
    } else {
      const std::string s = verbinde(w, std::vector<bool>(w.size(), false), w.size());
      davor = hat_buchstaben(s) && !ist_summenzeile(s) ? kurz(s, 280) : "";
    }
    mal_davor = mal_jetzt;
  }
  std::vector<Zeile> alle, sicher;
  for (const Eintrag &x : e) { alle.push_back(x.z); if (x.sicher) sicher.push_back(x.z); }
  const bool minus = betrag && *betrag < 0;
  if (ordne_steuer(sicher, betrag, saetze)) return fertig(sicher, true, minus);
  if (ordne_steuer(alle, betrag, saetze)) return fertig(alle, true, minus);
  return fertig(sicher, false, minus);
}

}  // namespace positionen

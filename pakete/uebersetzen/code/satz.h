// Einen Satz mit einem Modell übersetzen: Wortteile, Rechnen, Text und die Spannen (fett, Links, geschützte Stellen)
// über die Zuordnung der Wortteile an die richtige Stelle im übersetzten Satz.
#pragma once
#include "marian.h"
#include "text.h"
#include "wortteile.h"

class Uebersetzer {
  std::string modell, auswahl, worte;
  Marian marian;
  Wortteile teile;
  bool tuerkisch_von, tuerkisch_nach;

  static constexpr size_t TEILE_MAX = 110;  // längere Sätze werden an Komma oder Leerzeichen geteilt

  static bool nur_gross(std::string_view s) {
    int gross = 0;
    for (size_t i = 0; i < s.size();) {
      uint32_t u = text_intern::lies(s, i, &i);
      if (text_intern::ist_klein(u)) return false;
      gross += text_intern::ist_gross(u);
    }
    return gross >= 4;
  }

  Satz einer(const Satz &s, const std::vector<Wortteil> &w) {
    std::vector<int> ids;
    for (const Wortteil &x : w) ids.push_back(x.id);
    ids.push_back(teile.ende);
    // Wie in Firefox höchstens doppelt so viele Wortteile wie im Original, bei kurzen Stücken etwas mehr.
    Uebertragung u = marian.uebersetze(ids, teile.ende, (int)ids.size() * 2 + 4);
    Satz r;
    std::vector<size_t> ab;  // Anfang jedes Wortteils im Ergebnis
    for (size_t i = 0; i < u.ids.size(); i++) {
      ab.push_back(r.text.size());
      if (!teile.haenge_an(r.text, u.ids[i])) {
        // Unbekanntes Zeichen: aus dem Original übernehmen.
        const size_t q = (size_t)u.stelle[i];
        if (q < w.size() && w[q].id == teile.unbekannt) {
          if (!r.text.empty() && w[q].von > 0 && text_intern::leer(s.text[(size_t)w[q].von - 1])) r.text += ' ';
          r.text += s.text.substr((size_t)w[q].von, (size_t)(w[q].bis - w[q].von));
        }
      }
    }
    ab.push_back(r.text.size());
    for (const Spanne &x : s.spannen) uebertrage(x, s, w, u, ab, r);
    return r;
  }

  // Bereich eines Worts um i herum (bis zu den Leerzeichen, ohne Satzzeichen am Rand).
  static void ganzes_wort(const std::string &t, size_t &a, size_t &b) {
    while (a < b && t[a] == ' ') a++;
    while (b > a && t[b - 1] == ' ') b--;
    while (a > 0 && t[a - 1] != ' ') a--;
    while (b < t.size() && t[b] != ' ') b++;
    while (b > a + 1 && strchr(".,;:!?)", t[b - 1])) b--;
    while (a + 1 < b && t[a] == '(') a++;
  }

  static void uebertrage(const Spanne &x, const Satz &s, const std::vector<Wortteil> &w, const Uebertragung &u, const std::vector<size_t> &ab, Satz &r) {
    Spanne y = x;
    if (x.art == Spanne::FEST) {
      // Der Platzhalter steht im Ergebnis, wie er war – als ganzes Zeichen, nicht als Teil eines längeren.
      const std::string p = s.text.substr(x.von, x.bis - x.von);
      for (size_t i = r.text.find(p); i != std::string::npos; i = r.text.find(p, i + 1)) {
        if ((i && text_intern::alnum(r.text[i - 1])) || (i + p.size() < r.text.size() && text_intern::ziffer(r.text[i + p.size()]))) continue;
        y.von = i;
        y.bis = i + p.size();
        r.spannen.push_back(y);
        return;
      }
    } else if (x.von == 0 && x.bis >= s.text.size()) {
      y.von = 0;
      y.bis = r.text.size();
      r.spannen.push_back(y);
      return;
    }
    size_t a = std::string::npos, b = 0;
    for (size_t i = 0; i < u.ids.size(); i++) {
      const size_t q = (size_t)u.stelle[i];
      if (q >= w.size() || (size_t)w[q].von >= x.bis || (size_t)w[q].bis <= x.von) continue;
      a = std::min(a, ab[i]);
      b = std::max(b, ab[i + 1]);
    }
    if (a != std::string::npos && a < b) ganzes_wort(r.text, a, b);
    if (x.art == Spanne::FEST) {
      // Das Modell hat den Platzhalter verschluckt: nach dem zugeordneten Wort einsetzen, sonst am Ende.
      const std::string p = s.text.substr(x.von, x.bis - x.von);
      size_t ort = b ? b : r.text.size();
      const std::string neu = (ort ? " " : "") + p;
      r.text.insert(ort, neu);
      for (Spanne &z : r.spannen) { if (z.von >= ort) z.von += neu.size(); if (z.bis > ort) z.bis += neu.size(); }
      y.bis = ort + neu.size();
      y.von = y.bis - p.size();
    } else {
      if (a == std::string::npos || a >= b) {
        if (x.art != Spanne::LINK) return;  // Hervorhebung ohne Gegenstück fällt weg, ein Link nie
        a = 0;
        b = r.text.size();
      }
      y.von = a;
      y.bis = b;
    }
    if (y.von < y.bis) r.spannen.push_back(y);
  }

 public:
  Uebersetzer(const std::string &von, const std::string &nach) : tuerkisch_von(von == "tr"), tuerkisch_nach(nach == "tr") {}

  // Die drei Dateien des Modells; sie bleiben im Objekt.
  bool lade(std::string &&m, std::string &&a, std::string &&w) {
    modell = std::move(m);
    auswahl = std::move(a);
    worte = std::move(w);
    return teile.lade(worte) && marian.lade(modell, auswahl) && (int)teile.anzahl() == marian.zielworte();
  }

  Satz uebersetze(const Satz &s) {
    if (s.text.empty()) return s;
    // Überschriften in Großbuchstaben kennen die Modelle kaum: klein übersetzen, dann wieder groß.
    if (nur_gross(s.text) && s.spannen.empty()) {
      Satz k;
      bool anfang = true;
      for (size_t i = 0; i < s.text.size();) {
        uint32_t c = text_intern::lies(s.text, i, &i);
        text_intern::schreibe(k.text, anfang ? c : text_intern::zu_klein(c, tuerkisch_von));
        anfang = c < 0x41;
      }
      Satz r = uebersetze(k);
      std::string g;
      for (size_t i = 0; i < r.text.size();) text_intern::schreibe(g, text_intern::zu_gross(text_intern::lies(r.text, i, &i), tuerkisch_nach));
      r.text = g;
      return r;
    }
    std::vector<Wortteil> w = teile.zerlege(s.text);
    if (w.empty()) return s;
    if (w.size() > TEILE_MAX) {
      // Teilen: am letzten Komma vor der Grenze, sonst am letzten Leerzeichen, sonst hart.
      const size_t grenze = (size_t)w[TEILE_MAX].von;
      size_t ort = 0;
      for (int runde = 0; runde < 2 && !ort; runde++)
        for (size_t i = grenze; i > grenze / 3; i--)
          if (s.text[i] == ' ' && (runde || strchr(",;:", s.text[i - 1])) && !text_intern::geschuetzt(s, i)) { ort = i; break; }
      if (!ort) ort = grenze;
      while (ort > 1 && (text_intern::folge(s.text[ort]) || text_intern::geschuetzt(s, ort))) ort--;
      if (ort > 1 && ort < s.text.size()) {
        Satz a = uebersetze(text_intern::ausschnitt(s, 0, ort));
        size_t rest = ort;
        while (rest < s.text.size() && s.text[rest] == ' ') rest++;
        Satz b = uebersetze(text_intern::ausschnitt(s, rest, s.text.size()));
        if (rest > ort) a.text += ' ';
        for (Spanne x : b.spannen) { x.von += a.text.size(); x.bis += a.text.size(); a.spannen.push_back(x); }
        a.text += b.text;
        return a;
      }
      w.resize(TEILE_MAX);
    }
    return einer(s, w);
  }
};

// Wortteile: liest ein SentencePiece-Modell (.spm, Unigram) und zerlegt bzw. verbindet Text wie SentencePiece selbst.
// Eigene Umsetzung, nur was die Modelle von Firefox Translations brauchen: Normalisierung (nmt_nfkc aus dem Modell),
// Viterbi über die Wortteile, Bytes für unbekannte Zeichen.
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <string_view>
#include <vector>

struct Wortteil {
  int id;
  int von, bis;  // Bereich im Original (Bytes)
};

class Wortteile {
  enum { NORMAL = 1, UNBEKANNT = 2, STEUERUNG = 3, EIGENES = 4, BYTE = 6 };
  struct Teil { std::string_view text; float wert; int art; };
  std::vector<Teil> teile;
  std::vector<int> byteteil = std::vector<int>(256, -1);
  // Suche: offene Adressierung über FNV-1a, damit sich der Hash Byte für Byte verlängern lässt.
  std::vector<int> tabelle;
  size_t laengster = 0;
  const uint8_t *trie = nullptr;  // Normalisierung: Darts-Trie und Ersatztexte aus dem Modell
  size_t trie_zahl = 0;
  std::string_view ersatz;
  float kleinster = 0;

  static constexpr uint32_t FNV = 2166136261u;
  static uint32_t weiter(uint32_t h, uint8_t c) { return (h ^ c) * 16777619u; }

  struct Leser {
    const uint8_t *p, *e;
    bool ok = true;
    uint64_t zahl() {
      uint64_t r = 0;
      for (int s = 0; p < e && s < 64; s += 7) {
        uint8_t x = *p++;
        r |= (uint64_t)(x & 127) << s;
        if (x < 128) return r;
      }
      ok = false;
      return 0;
    }
    // Nächstes Feld (Protocol Buffers); Inhalt bei Länge und 32 Bit in s, sonst in z.
    bool feld(int &nr, std::string_view &s, uint64_t &z) {
      if (p >= e || !ok) return false;
      uint64_t k = zahl();
      nr = (int)(k >> 3);
      size_t n = 0;
      switch (k & 7) {
        case 0: z = zahl(); return ok;
        case 1: n = 8; break;
        case 2: n = (size_t)zahl(); break;
        case 5: n = 4; break;
        default: ok = false; return false;
      }
      if (!ok || n > (size_t)(e - p)) { ok = false; return false; }
      s = {(const char *)p, n};
      p += n;
      return true;
    }
  };
  static Leser leser(std::string_view s) { return {(const uint8_t *)s.data(), (const uint8_t *)s.data() + s.size()}; }

  uint32_t einheit(size_t i) const { uint32_t v = 0; if (i < trie_zahl) memcpy(&v, trie + 4 * i, 4); return v; }
  static uint32_t versatz(uint32_t u) { return (u >> 10) << ((u & (1u << 9)) >> 6); }

  static int zeichenlaenge(uint8_t c) { return c < 0x80 ? 1 : c >= 0xf0 ? 4 : c >= 0xe0 ? 3 : c >= 0xc0 ? 2 : 1; }

  // Längster Treffer im Trie ab p; liefert die verbrauchten Bytes und den Ersatz (0 = kein Treffer).
  size_t ersetze(std::string_view t, std::string_view &aus) const {
    size_t pos = versatz(einheit(0)), laenge = 0;
    uint32_t wert = 0;
    for (size_t i = 0; i < t.size(); i++) {
      uint8_t c = (uint8_t)t[i];
      if (!c) break;
      pos ^= c;
      uint32_t u = einheit(pos);
      if ((u & ((1u << 31) | 0xff)) != c) break;
      pos ^= versatz(u);
      if ((u >> 8) & 1) { wert = einheit(pos) & 0x7fffffffu; laenge = i + 1; }
    }
    if (!laenge || wert >= ersatz.size()) return 0;
    aus = std::string_view(ersatz.data() + wert, strnlen(ersatz.data() + wert, ersatz.size() - wert));
    return laenge;
  }

  // Normalisieren wie SentencePiece: ersetzen, Leerraum zusammenfassen, Leerzeichen → ▁ (auch am Anfang).
  void normalisiere(std::string_view t, std::string &n, std::vector<int> &herkunft) const {
    bool leer = true;  // davor steht ein Leerzeichen, das noch nicht geschrieben ist
    bool etwas = false;
    int leer_ab = 0;
    for (size_t i = 0; i < t.size();) {
      std::string_view r;
      size_t l = trie_zahl ? ersetze(t.substr(i), r) : 0;
      if (!l) {
        l = (size_t)zeichenlaenge((uint8_t)t[i]);
        if (l > t.size() - i) l = t.size() - i;
        r = t.substr(i, l);
      }
      for (size_t k = 0; k < r.size(); k++) {
        if (r[k] == ' ') {
          if (!leer) { leer = true; leer_ab = (int)i; }
          continue;
        }
        if (leer) {
          for (char c : {'\xe2', '\x96', '\x81'}) { n += c; herkunft.push_back(etwas ? leer_ab : (int)i); }
          leer = false;
        }
        etwas = true;
        n += r[k];
        herkunft.push_back((int)i);
      }
      i += l;
    }
    herkunft.push_back((int)t.size());
  }

  int suche(std::string_view s, uint32_t h) const {
    for (size_t i = h & (tabelle.size() - 1);; i = (i + 1) & (tabelle.size() - 1)) {
      int id = tabelle[i];
      if (id < 0 || teile[(size_t)id].text == s) return id;
    }
  }

 public:
  int ende = 0, unbekannt = 1;

  // daten müssen so lange leben wie dieses Objekt.
  bool lade(std::string_view daten) {
    Leser l = leser(daten);
    int nr;
    std::string_view s;
    uint64_t z = 0;
    while (l.feld(nr, s, z)) {
      if (nr == 1) {
        Teil t{{}, 0, NORMAL};
        Leser m = leser(s);
        std::string_view x;
        while (m.feld(nr, x, z)) {
          if (nr == 1) t.text = x;
          else if (nr == 2 && x.size() == 4) memcpy(&t.wert, x.data(), 4);
          else if (nr == 3) t.art = (int)z;
        }
        teile.push_back(t);
      } else if (nr == 3) {
        Leser m = leser(s);
        std::string_view x;
        while (m.feld(nr, x, z))
          if (nr == 2 && x.size() > 4) {
            uint32_t n;
            memcpy(&n, x.data(), 4);
            if (n > x.size() - 4) return false;
            trie = (const uint8_t *)x.data() + 4;
            trie_zahl = n / 4;
            ersatz = x.substr(4 + n);
          }
      }
    }
    if (!l.ok || teile.empty()) return false;
    size_t groesse = 1;
    while (groesse < teile.size() * 2) groesse *= 2;
    tabelle.assign(groesse, -1);
    for (size_t i = 0; i < teile.size(); i++) {
      const Teil &t = teile[i];
      if (t.art == UNBEKANNT) unbekannt = (int)i;
      if (t.art == STEUERUNG && t.text == "</s>") ende = (int)i;
      if (t.art == BYTE && t.text.size() == 6) byteteil[(size_t)strtol(std::string(t.text.substr(3, 2)).c_str(), nullptr, 16)] = (int)i;
      if (t.art != NORMAL) continue;
      if (t.wert < kleinster) kleinster = t.wert;
      if (t.text.size() > laengster) laengster = t.text.size();
      uint32_t h = FNV;
      for (char c : t.text) h = weiter(h, (uint8_t)c);
      size_t k = h & (groesse - 1);
      while (tabelle[k] >= 0) k = (k + 1) & (groesse - 1);
      tabelle[k] = (int)i;
    }
    return true;
  }

  size_t anzahl() const { return teile.size(); }

  // Text → Wortteile (ohne Satzende).
  std::vector<Wortteil> zerlege(std::string_view t) const {
    std::string n;
    std::vector<int> herkunft;
    normalisiere(t, n, herkunft);
    struct Knoten { float wert = -1e30f; int davor = -1, id = -1; };
    std::vector<Knoten> k(n.size() + 1);
    k[0].wert = 0;
    const float fremd = kleinster - 10;
    for (size_t i = 0; i < n.size();) {
      size_t zl = (size_t)zeichenlaenge((uint8_t)n[i]);
      if (zl > n.size() - i) zl = n.size() - i;
      bool einzeln = false;
      uint32_t h = FNV;
      for (size_t j = i; j < n.size() && j - i < laengster; j++) {
        h = weiter(h, (uint8_t)n[j]);
        if (j + 1 < n.size() && ((uint8_t)n[j + 1] & 0xc0) == 0x80) continue;
        int id = suche(std::string_view(n).substr(i, j + 1 - i), h);
        if (id < 0) continue;
        if (j + 1 - i == zl) einzeln = true;
        float w = k[i].wert + teile[(size_t)id].wert;
        if (w > k[j + 1].wert) k[j + 1] = {w, (int)i, id};
      }
      if (!einzeln && k[i].wert + fremd > k[i + zl].wert) k[i + zl] = {k[i].wert + fremd, (int)i, unbekannt};
      i += zl;
    }
    std::vector<Wortteil> aus;
    for (int e = (int)n.size(); e > 0; e = k[(size_t)e].davor) {
      const Knoten &x = k[(size_t)e];
      int von = herkunft[(size_t)x.davor], bis = herkunft[(size_t)e];
      if (x.id == unbekannt && byteteil[0] >= 0)
        for (int b = e - 1; b >= x.davor; b--) aus.push_back({byteteil[(uint8_t)n[(size_t)b]], von, bis});
      else if (x.id == unbekannt && !aus.empty() && aus.back().id == unbekannt)
        aus.back().von = von;  // mehrere unbekannte Zeichen hintereinander sind ein Wortteil
      else
        aus.push_back({x.id, von, bis});
    }
    return {aus.rbegin(), aus.rend()};
  }

  // Text eines Wortteils anhängen (▁ → Leerzeichen, nicht am Anfang). false: unbekannt, nichts angehängt.
  bool haenge_an(std::string &aus, int id) const {
    if (id < 0 || (size_t)id >= teile.size() || id == unbekannt) return false;
    const Teil &t = teile[(size_t)id];
    if (t.art == STEUERUNG || t.art == EIGENES) return true;
    if (t.art == BYTE) {
      aus += (char)strtol(std::string(t.text.substr(3, 2)).c_str(), nullptr, 16);
      return true;
    }
    for (size_t i = 0; i < t.text.size(); i++) {
      if (t.text.compare(i, 3, "\xe2\x96\x81") == 0) {
        if (!aus.empty()) aus += ' ';
        i += 2;
      } else {
        aus += t.text[i];
      }
    }
    return true;
  }
};

// Text vorbereiten und wieder zusammensetzen: Absätze, Zeilenumbrüche aus Scans, Sätze, Markdown, geschützte Stellen.
//
// Übersetzt wird Satz für Satz. Ein Satz ist reiner Text mit Spannen: fett, kursiv, Links und geschützte Stellen
// (Adressen im Netz, IBAN, Erwähnungen, Code). Geschützte Stellen stehen im Satz als Platzhalter wie „X1“, den die
// Modelle unverändert übernehmen; am Ende kommt das Original zurück an seinen Platz.
#pragma once
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <string>
#include <string_view>
#include <vector>

struct Spanne {
  enum Art { FETT, KURSIV, LINK, FEST } art;
  size_t von, bis;        // Bereich im Text des Satzes
  std::string vorn, nach; // Zeichen davor und danach; bei FEST steht in vorn das Original
};

struct Satz {
  std::string text;
  std::vector<Spanne> spannen;
};

// Ein Stück des Dokuments: entweder unverändert zu übernehmen oder ein Satz, der übersetzt wird.
struct Stueck {
  bool fest = true;
  std::string roh;     // unverändert
  Satz satz;
  int absatz = 0;      // Nummer des Absatzes – die Sprache wird je Absatz erkannt
};

namespace text_intern {

inline bool leer(char c) { return c == ' ' || c == '\t' || c == '\r'; }
inline bool ziffer(char c) { return c >= '0' && c <= '9'; }
inline bool gross_ascii(char c) { return c >= 'A' && c <= 'Z'; }
inline bool klein_ascii(char c) { return c >= 'a' && c <= 'z'; }
inline bool folge(char c) { return ((uint8_t)c & 0xc0) == 0x80; }
inline bool alnum(char c) { return ziffer(c) || gross_ascii(c) || klein_ascii(c); }

inline uint32_t lies(std::string_view s, size_t i, size_t *weiter = nullptr) {
  uint8_t c = (uint8_t)s[i++];
  uint32_t u = c;
  if (c >= 0xc0) {
    int n = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : 1;
    u = c & (0x3f >> n);
    while (n-- > 0 && i < s.size() && folge(s[i])) u = (u << 6) | ((uint8_t)s[i++] & 0x3f);
  }
  if (weiter) *weiter = i;
  return u;
}
inline void schreibe(std::string &s, uint32_t c) {
  if (c < 0x80) s += (char)c;
  else if (c < 0x800) { s += (char)(0xc0 | c >> 6); s += (char)(0x80 | (c & 0x3f)); }
  else if (c < 0x10000) { s += (char)(0xe0 | c >> 12); s += (char)(0x80 | (c >> 6 & 0x3f)); s += (char)(0x80 | (c & 0x3f)); }
  else { s += (char)(0xf0 | c >> 18); s += (char)(0x80 | (c >> 12 & 0x3f)); s += (char)(0x80 | (c >> 6 & 0x3f)); s += (char)(0x80 | (c & 0x3f)); }
}

// Groß- und Kleinbuchstaben in Latein (mit Latin-1 und Latin Extended-A, also auch Polnisch und Türkisch).
inline bool ist_gross(uint32_t u) {
  if (u < 0x80) return u >= 'A' && u <= 'Z';
  if (u >= 0xc0 && u <= 0xde) return u != 0xd7;
  if (u >= 0x139 && u <= 0x148) return u % 2 == 1;
  if (u >= 0x179 && u <= 0x17e) return u % 2 == 1;
  if (u == 0x178) return true;
  return u >= 0x100 && u <= 0x177 && u != 0x138 && u % 2 == 0;
}
inline bool ist_klein(uint32_t u) {
  if (u < 0x80) return u >= 'a' && u <= 'z';
  if (u >= 0xdf && u <= 0xff) return u != 0xf7;
  return u >= 0x100 && u <= 0x17f && !ist_gross(u);
}
inline uint32_t zu_klein(uint32_t u, bool tuerkisch) {
  if (!ist_gross(u)) return u;
  if (tuerkisch && u == 'I') return 0x131;
  if (u == 0x130) return 'i';
  if (u < 0x80 || u <= 0xde) return u + 32;
  if (u == 0x178) return 0xff;
  return u + 1;
}
inline uint32_t zu_gross(uint32_t u, bool tuerkisch) {
  if (!ist_klein(u) || u == 0xdf) return u;
  if (tuerkisch && u == 'i') return 0x130;
  if (u == 0x131) return 'I';
  if (u == 0xff) return 0x178;
  if (u == 0x17f) return 'S';
  if (u <= 0xfe) return u - 32;
  return u - 1;
}

inline int buchstaben(std::string_view s) {
  int n = 0;
  for (size_t i = 0; i < s.size();) {
    uint32_t u = lies(s, i, &i);
    if (ist_gross(u) || ist_klein(u) || (u >= 0x370 && u != 0x2022 && !(u >= 0x2000 && u < 0x2c00))) n++;
  }
  return n;
}

// Lohnt sich das Übersetzen? Mindestens ein Wort mit drei Buchstaben, das keine Kennung mit Ziffern ist.
inline bool hat_wort(std::string_view s) {
  for (size_t i = 0; i < s.size();) {
    while (i < s.size() && leer(s[i])) i++;
    size_t a = i;
    bool zahl = false;
    while (i < s.size() && !leer(s[i])) zahl = ziffer(s[i++]) || zahl;
    if (!zahl && buchstaben(s.substr(a, i - a)) >= 3) return true;
  }
  return false;
}

// ---- Geschützte Stellen ----

// Länge einer Adresse im Netz oder E-Mail-Adresse ab i (0 = keine).
inline size_t adresse(std::string_view s, size_t i) {
  if (i && (alnum(s[i - 1]) || s[i - 1] == '@')) return 0;
  auto ende = [&](size_t j) {
    while (j < s.size() && (uint8_t)s[j] > ' ' && !strchr("<>\"|", s[j]) && (uint8_t)s[j] < 0xe2) j++;
    while (j > i && strchr(".,;:!?)]'*_", s[j - 1])) j--;
    return j - i;
  };
  for (const char *p : {"https://", "http://", "www."})
    if (s.compare(i, strlen(p), p) == 0) { size_t l = ende(i + strlen(p)); return l > strlen(p) ? l : 0; }
  size_t j = i;
  while (j < s.size() && (alnum(s[j]) || strchr("._%+-", s[j]))) j++;
  if (j == i || j >= s.size() || s[j] != '@') return 0;
  size_t k = ++j;
  bool punkt = false;
  while (k < s.size() && (alnum(s[k]) || s[k] == '-' || (s[k] == '.' && k + 1 < s.size() && alnum(s[k + 1])))) punkt = s[k++] == '.' || punkt;
  return punkt ? k - i : 0;
}

// Länge einer IBAN ab i (0 = keine): zwei Buchstaben, zwei Ziffern, dann 11 bis 30 Zeichen, auch in Vierergruppen.
inline size_t iban(std::string_view s, size_t i) {
  if (i + 15 > s.size() || (i && alnum(s[i - 1])) || !gross_ascii(s[i]) || !gross_ascii(s[i + 1]) || !ziffer(s[i + 2]) || !ziffer(s[i + 3])) return 0;
  size_t j = i + 4, ende = j;
  int n = 0, ziffern = 0, gruppe = 0;
  while (j < s.size() && n < 30) {
    if (ziffer(s[j]) || gross_ascii(s[j])) { ziffern += ziffer(s[j]); n++; gruppe++; ende = ++j; }
    else if (s[j] == ' ' && j + 1 < s.size() && (ziffer(s[j + 1]) || gross_ascii(s[j + 1])) && (gruppe == 4 || n == 0)) { j++; gruppe = 0; }
    else break;
  }
  if (ende < s.size() && alnum(s[ende])) return 0;
  return n >= 11 && ziffern * 2 >= n ? ende - i : 0;
}

// Buchstabe für die Platzhalter, der so im Text nicht vorkommt.
inline char platzhalter(std::string_view s) {
  for (char c : {'X', 'Q', 'Z', 'Y'}) {
    bool da = false;
    for (size_t i = 0; i + 1 < s.size(); i++) if (s[i] == c && ziffer(s[i + 1])) { da = true; break; }
    if (!da) return c;
  }
  return 'X';
}

// ---- Markdown ----

struct Zerleger {
  bool markdown;
  char zeichen;
  int nummer = 0;

  void fest(Satz &z, std::string_view original) {
    size_t a = z.text.size();
    z.text += zeichen;
    z.text += std::to_string(++nummer);
    z.spannen.push_back({Spanne::FEST, a, z.text.size(), std::string(original), ""});
  }

  void lies(Satz &z, std::string_view s, int tiefe = 0) {
    for (size_t i = 0; i < s.size();) {
      if (markdown && tiefe < 4) {
        if (s[i] == '`') {
          size_t e = s.find('`', i + 1);
          if (e != std::string_view::npos && e > i + 1) { fest(z, s.substr(i, e + 1 - i)); i = e + 1; continue; }
        }
        // Erwähnung @[…](mappe:…) und Link [Text](Ziel)
        const bool erw = s[i] == '@' && i + 1 < s.size() && s[i + 1] == '[';
        if (erw || s[i] == '[') {
          size_t a = i + (erw ? 2 : 1), m = s.find("](", a), e = m == std::string_view::npos ? m : s.find(')', m);
          if (e != std::string_view::npos && s.substr(a, m - a).find('[') == std::string_view::npos) {
            if (erw || !hat_wort(s.substr(a, m - a))) {
              fest(z, s.substr(i, e + 1 - i));
            } else {
              size_t v = z.text.size();
              lies(z, s.substr(a, m - a), tiefe + 1);
              z.spannen.push_back({Spanne::LINK, v, z.text.size(), "[", std::string(s.substr(m, e + 1 - m))});
            }
            i = e + 1;
            continue;
          }
        }
        for (const char *m : {"**", "*", "_"}) {
          const size_t l = strlen(m);
          if (s.compare(i, l, m) != 0 || i + l >= s.size() || leer(s[i + l]) || s[i + l] == m[0]) continue;
          if (m[0] == '_' && i && (alnum(s[i - 1]) || folge(s[i - 1]))) continue;
          size_t e = i + l;
          do e = s.find(m, e + 1); while (e != std::string_view::npos && (leer(s[e - 1]) || (l == 1 && m[0] == '*' && e + 1 < s.size() && s[e + 1] == '*' && ++e)));
          if (e == std::string_view::npos) continue;
          size_t v = z.text.size();
          lies(z, s.substr(i + l, e - i - l), tiefe + 1);
          z.spannen.push_back({l == 2 ? Spanne::FETT : Spanne::KURSIV, v, z.text.size(), m, m});
          i = e + l;
          goto naechstes;
        }
      }
      if (size_t l = adresse(s, i)) { fest(z, s.substr(i, l)); i += l; continue; }
      if (size_t l = iban(s, i)) { fest(z, s.substr(i, l)); i += l; continue; }
      if (s.compare(i, 2, "\xc2\xad") == 0) { i += 2; continue; }  // weiches Trennzeichen
      z.text += s[i++];
    naechstes:;
    }
  }
};

// ---- Sätze ----

inline bool abkuerzung(std::string_view s, size_t punkt) {
  size_t a = punkt;
  while (a > 0 && !leer(s[a - 1]) && s[a - 1] != '(' && s[a - 1] != '.') a--;
  std::string w(s.substr(a, punkt - a));
  if (w.empty()) return false;
  size_t n;
  uint32_t erstes = lies(w, 0, &n);
  if (n == w.size() && (ist_gross(erstes) || ist_klein(erstes))) return true;  // z. B., J. Beispiel
  bool zahl = true;
  for (char c : w) zahl = zahl && ziffer(c);
  if (zahl && w.size() <= 2) return true;                                      // 12. März, 1. Mahnung
  for (char &c : w) if (gross_ascii(c)) c = (char)(c + 32);
  static const char *const LISTE =
      " abs art az bearb betr bez bspw bzgl bzw ca dipl dr etc evtl fa fam fr geb gem ggf hr hrn inkl ing jan feb mär apr jun jul aug sep sept okt nov dez"
      " kto lt max min mind mio mrd nr num pos prof rg sog st std stk str tel u.a usw vgl zzgl"
      " mr mrs ms no vs inc ltd co corp dept fig ref approx est ext"
      " mme mlle réf env av bd sra sres srta ud uds núm sig dott sig.ra spett egr pag dhr mevr mw blz art ul nr zał pkt sn sok cad mah vb ";
  return strstr(LISTE, (" " + w + " ").c_str()) != nullptr;
}

// Grenzen der Sätze (Bytes): Satzzeichen, dann Leerraum, dann kein Kleinbuchstabe.
inline std::vector<size_t> satzgrenzen(std::string_view s) {
  std::vector<size_t> g;
  for (size_t i = 0; i < s.size(); i++) {
    const bool dreipunkt = s.compare(i, 3, "\xe2\x80\xa6") == 0;
    if (s[i] != '.' && s[i] != '!' && s[i] != '?' && !dreipunkt) continue;
    size_t j = i + (dreipunkt ? 3 : 1);
    while (j < s.size() && strchr(".!?", s[j])) j++;
    const bool einzeln = s[i] == '.' && j == i + 1;
    for (bool weiter = true; weiter && j < s.size();) {
      weiter = false;
      if (strchr("\"')]*_", s[j])) { j++; weiter = true; }
      else for (const char *q : {"\xe2\x80\x9c", "\xe2\x80\x9d", "\xe2\x80\x99", "\xc2\xbb", "\xc2\xab"})
        if (s.compare(j, strlen(q), q) == 0) { j += strlen(q); weiter = true; break; }
    }
    size_t k = j;
    while (k < s.size() && leer(s[k])) k++;
    if (k == j || k >= s.size()) continue;
    if (ist_klein(lies(s, k)) || (einzeln && abkuerzung(s, i))) { i = j - 1; continue; }
    g.push_back(j);
    i = j - 1;
  }
  return g;
}

inline Satz ausschnitt(const Satz &s, size_t a, size_t b) {
  Satz r;
  r.text = s.text.substr(a, b - a);
  for (const Spanne &x : s.spannen) {
    size_t v = std::max(x.von, a), e = std::min(x.bis, b);
    if (v < e) { Spanne y = x; y.von = v - a; y.bis = e - a; r.spannen.push_back(y); }
  }
  return r;
}

// Liegt i innerhalb einer geschützten Stelle?
inline bool geschuetzt(const Satz &s, size_t i) {
  for (const Spanne &x : s.spannen) if (x.art == Spanne::FEST && x.von < i && i < x.bis) return true;
  return false;
}

// ---- Zeilen ----

inline size_t listenzeichen(std::string_view z) {
  size_t i = 0;
  while (i < z.size() && leer(z[i])) i++;
  size_t a = i;
  for (const char *m : {"- ", "* ", "+ ", "\xe2\x80\xa2", "\xe2\x80\x93 ", "\xe2\x96\xaa", "\xc2\xb7", "o "})
    if (z.compare(i, strlen(m), m) == 0) { i += strlen(m); while (i < z.size() && leer(z[i])) i++; return i; }
  while (i < z.size() && ziffer(z[i])) i++;
  if (i == a && i < z.size() && klein_ascii(z[i])) i++;
  if (i > a && i - a <= 3 && i + 1 < z.size() && (z[i] == '.' || z[i] == ')') && leer(z[i + 1])) {
    i++;
    while (i < z.size() && leer(z[i])) i++;
    // „31. Dezember“ am Zeilenanfang ist ein Datum, kein Listenpunkt.
    for (const char *m : {"Jan", "Feb", "M\xc3\xa4r", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"})
      if (ziffer(z[a]) && z.compare(i, strlen(m), m) == 0) return 0;
    return i;
  }
  return 0;
}

// Was am Anfang einer Markdown-Zeile stehen bleibt: Zitat, Überschrift, Listenzeichen.
inline size_t markdown_anfang(std::string_view z) {
  size_t i = 0;
  while (i < z.size() && (leer(z[i]) || z[i] == '>')) i++;
  size_t h = i;
  while (h < z.size() && z[h] == '#') h++;
  if (h > i && h < z.size() && leer(z[h])) { while (h < z.size() && leer(z[h])) h++; return h; }
  return i + listenzeichen(z.substr(i));
}

inline size_t zeichenzahl(std::string_view s) {
  size_t n = 0;
  for (char c : s) n += !folge(c);
  return n;
}

inline bool spalten(std::string_view z) { return z.find('\t') != std::string_view::npos || z.find("   ") != std::string_view::npos; }

inline std::string_view kuerze(std::string_view z) {
  while (!z.empty() && leer(z.back())) z.remove_suffix(1);
  while (!z.empty() && leer(z.front())) z.remove_prefix(1);
  return z;
}

// Geht der Satz in der nächsten Zeile weiter? Scans brechen am Seitenrand um, nicht am Satzende.
inline bool geht_weiter(std::string_view a, std::string_view b, size_t breite) {
  if (spalten(a) || spalten(b)) return false;
  a = kuerze(a);
  b = kuerze(b);
  if (a.empty() || b.empty() || strchr(".!?:;", a.back()) || listenzeichen(b)) return false;
  const size_t n = zeichenzahl(a);
  if (n * 10 >= breite * 7 && n >= 35) return true;
  return n * 2 >= breite && n >= 20 && a.back() != ',' && ist_klein(lies(b, 0));
}

}  // namespace text_intern

// Text in Stücke zerlegen. Alle Stücke hintereinander ergeben das Dokument; nur die Sätze darin werden übersetzt.
inline std::vector<Stueck> zerlege_text(const std::string &t, bool markdown) {
  using namespace text_intern;
  std::vector<Stueck> aus;
  int absatz = 0;
  auto roh = [&](std::string_view s) {
    if (s.empty()) return;
    if (!aus.empty() && aus.back().fest) { aus.back().roh += s; return; }
    Stueck x;
    x.roh = std::string(s);
    x.absatz = absatz;
    aus.push_back(x);
  };
  const char zeichen = platzhalter(t);
  // Ein Absatz oder eine Zelle: Leerraum am Rand bleibt, der Rest wird in Sätze geteilt.
  auto inhalt = [&](std::string_view s) {
    std::string_view k = kuerze(s);
    if (k.empty()) { roh(s); return; }
    const size_t vorn = (size_t)(k.data() - s.data());
    roh(s.substr(0, vorn));
    Zerleger z{markdown, zeichen};
    Satz ganz;
    z.lies(ganz, k);
    // Nichts zu übersetzen (Beträge, Datum, Kennungen, nur eine Adresse): Original übernehmen.
    std::string ohne = ganz.text;
    for (const Spanne &x : ganz.spannen) if (x.art == Spanne::FEST) std::fill(ohne.begin() + (long)x.von, ohne.begin() + (long)x.bis, ' ');
    if (!hat_wort(ohne)) { roh(s.substr(vorn)); return; }
    size_t a = 0;
    auto satz = [&](size_t b) {
      size_t e = b;
      while (e > a && leer(ganz.text[e - 1])) e--;
      if (e > a) {
        Stueck x;
        x.fest = false;
        x.satz = ausschnitt(ganz, a, e);
        x.absatz = absatz;
        aus.push_back(x);
      }
      roh(std::string_view(ganz.text).substr(e, b - e));
    };
    for (size_t g : satzgrenzen(ganz.text)) {
      size_t b = g;
      while (b < ganz.text.size() && leer(ganz.text[b])) b++;
      if (geschuetzt(ganz, g)) continue;
      satz(b);
      a = b;
    }
    satz(ganz.text.size());
    roh(s.substr(vorn + k.size()));
  };

  // Zeilen einlesen
  std::vector<std::string_view> zeilen;
  std::vector<char> ende;  // Zeichen nach der Zeile: \n, \f oder 0
  std::string_view s(t);
  for (size_t a = 0; a <= s.size();) {
    size_t b = s.find_first_of("\n\f", a);
    if (b == std::string_view::npos) b = s.size();
    zeilen.push_back(s.substr(a, b - a));
    ende.push_back(b < s.size() ? s[b] : 0);
    a = b + 1;
  }
  size_t breite = 0, block = 0;  // breiteste Zeile im Block (bis zur nächsten Leerzeile)
  for (size_t i = 0; i < zeilen.size(); i++) {
    if (i >= block) {
      breite = 0;
      for (block = i; block < zeilen.size() && !kuerze(zeilen[block]).empty(); block++) breite = std::max(breite, zeichenzahl(kuerze(zeilen[block])));
      block++;
      absatz++;
    }
    if (markdown) {
      size_t v = markdown_anfang(zeilen[i]);
      roh(zeilen[i].substr(0, v));
      inhalt(zeilen[i].substr(v));
    } else if (spalten(kuerze(zeilen[i]))) {
      // Tabelle oder Spalten: jede Zelle für sich, die Abstände bleiben.
      std::string_view z = zeilen[i];
      for (size_t a = 0; a < z.size();) {
        size_t b = std::min(z.find('\t', a), z.find("   ", a));
        if (b == std::string_view::npos) b = z.size();
        inhalt(z.substr(a, b - a));
        a = b;
        while (b < z.size() && leer(z[b])) b++;
        roh(z.substr(a, b - a));
        a = b;
      }
    } else {
      size_t v = listenzeichen(zeilen[i]);
      std::string ganz(zeilen[i].substr(v));
      roh(zeilen[i].substr(0, v));
      while (i + 1 < zeilen.size() && ende[i] == '\n' && geht_weiter(zeilen[i], zeilen[i + 1], breite)) {
        while (!ganz.empty() && leer(ganz.back())) ganz.pop_back();
        std::string_view n = kuerze(zeilen[i + 1]);
        // Silbentrennung am Zeilenende: „Ver-“ + „sicherung“
        if (ganz.size() > 2 && ganz.back() == '-' && (folge(ganz[ganz.size() - 2]) || klein_ascii(ganz[ganz.size() - 2])) && ist_klein(lies(n, 0)) &&
            n.compare(0, 4, "und ") && n.compare(0, 5, "oder ") && n.compare(0, 4, "and ") && n.compare(0, 3, "or "))
          ganz.pop_back();
        else
          ganz += ' ';
        ganz += n;
        i++;
      }
      inhalt(ganz);
    }
    if (ende[i]) roh(std::string_view(&ende[i], 1));
  }
  return aus;
}

// Übersetzten Satz mit seinen Spannen ausschreiben: geschützte Stellen zurücktauschen, Zeichen für fett usw. setzen.
inline std::string schreibe_satz(const Satz &s) {
  struct Marke { size_t ort; int rang; size_t gegen; std::string text; };
  std::vector<Marke> m;
  std::vector<Spanne> fest, form;
  for (const Spanne &x : s.spannen) (x.art == Spanne::FEST ? fest : form).push_back(x);
  std::stable_sort(form.begin(), form.end(), [](const Spanne &a, const Spanne &b) { return a.bis - a.von > b.bis - b.von; });
  // Spannen dürfen sich nur ganz umschließen; was sich überschneidet, wird auf das Innere gekürzt.
  std::vector<Spanne> gut;
  for (Spanne x : form) {
    for (const Spanne &y : gut) {
      if (x.von < y.von && x.bis > y.von) x.von = y.von;
      if (x.bis > y.bis && x.von < y.bis) x.bis = y.bis;
    }
    if (x.von < x.bis) gut.push_back(x);
  }
  for (size_t i = 0; i < gut.size(); i++) {
    m.push_back({gut[i].von, (int)(1000 + i), gut[i].bis, gut[i].vorn});   // außen zuerst öffnen
    m.push_back({gut[i].bis, (int)(500 - i), gut[i].von, gut[i].nach});    // innen zuerst schließen
  }
  std::stable_sort(m.begin(), m.end(), [](const Marke &a, const Marke &b) { return a.ort != b.ort ? a.ort < b.ort : a.rang < b.rang; });
  std::string aus;
  size_t k = 0;
  for (size_t i = 0; i <= s.text.size();) {
    for (; k < m.size() && m[k].ort <= i; k++) aus += m[k].text;
    if (i == s.text.size()) break;
    const Spanne *f = nullptr;
    for (const Spanne &x : fest) if (x.von == i) f = &x;
    if (f) { aus += f->vorn; i = f->bis; }
    else aus += s.text[i++];
  }
  return aus;
}

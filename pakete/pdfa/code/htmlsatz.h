// Gestaltete HTML-Mails (dms-registry #144, Stufe 2): litehtml rechnet das Layout aus HTML und CSS (Tabellen-Layout,
// Inline-CSS, <style> im Kopf), diese Zeichenschicht zeichnet es als satz::Zeichnung – Text mit den eingebetteten
// Schriften (echter Text, durchsuchbar), Hintergründe, Rahmen, Bilder aus der Mail (cid:, data:).
//
// Nichts aus dem Netz: Stylesheets (<link>, @import), Bilder und Schriften mit http… werden nie geladen; an Stelle
// eines Bilds aus dem Internet steht ein Kasten „externes Bild nicht geladen“ wie im schlichten Satz (Stufe 1).
// Skripte, Formularfelder und Ereignisse gibt es nicht. Links stehen als Text mit der Adresse in Klammern.
//
// Grenzen: Tiefe und Tabellen-Ebenen zählt pruefe() vor litehtml zweimal – grob am Text (Endtags nur, wenn das Tag
// offen ist; schützt auch den Leser) und genau am Baum, den gumbo liest (iterativ, derselbe Baum wie in litehtml).
// Der Stapel liegt vorn im Speicher (--stack-first): Läuft er doch über, bricht das Modul ab, statt Daten zu
// überschreiben; den nächsten Versuch setzt pdfa.cpp dann schlicht.
//
// Gesetzt wird in einer festen Breite von CSS-Pixeln (BREITE_PX); ist die Mail breiter, wird sie auf die Seitenbreite
// verkleinert. Geht etwas nicht (zu groß, zu tief verschachtelt, nichts gezeichnet), liefert setze() false und die Mail
// wird schlicht gesetzt (mailsatz.h).
#pragma once
#include <gumbo.h>
#include <litehtml.h>
#include <litehtml/el_anchor.h>

#include <cmath>
#include <functional>
#include <map>
#include <memory>
#include <string>

#include "satz.h"
#include "zeichen.h"

namespace htmlsatz {

constexpr int BREITE_PX = 700;              // so breit wie ein Mailprogramm
constexpr int BREITE_PX_MAX = 4000;         // breiter: schlicht setzen
constexpr size_t HTML_MAX = 768 * 1024;          // größer: schlicht setzen (Speicher des Läufers)
constexpr int TIEFE_MAX = 160;              // verschachtelte Elemente (Stapel des Moduls)
constexpr int TABELLEN_MAX = 10;            // verschachtelte Tabellen: Die Breiten rechnet litehtml je Ebene etwa
                                            // doppelt so oft – 10 Ebenen ≈ 0,2 s, 16 Ebenen schon über eine Minute
constexpr size_t BEFEHLE_MAX = 400000;
constexpr double GRAU = 0.42;               // Hinweise (wie mailsatz::GRAU)

// Bild zu einer Quelle (src): Index in setzer.bilder, BILD_EXTERN (http…, nie geladen) oder BILD_FEHLT (nicht lesbar).
constexpr int BILD_EXTERN = -2, BILD_FEHLT = -1;
using Bilder = std::function<int(const std::string &src)>;

// Links: Adresse als Attribut, die Stilvorlage hängt sie in Klammern an (wie Stufe 1: http, https, tel, mailto ohne
// „mailto:“; nicht, wenn der Linktext schon die Adresse ist; lange Adressen gekürzt).
class Anker : public litehtml::el_anchor {
 public:
  explicit Anker(const std::shared_ptr<litehtml::document> &doc) : el_anchor(doc) {}
  void parse_attributes() override {
    const char *h = get_attr("href");
    if (h) {
      std::string adr = h;
      while (!adr.empty() && (adr.back() == ' ' || adr.back() == '\n')) adr.pop_back();
      while (!adr.empty() && (adr.front() == ' ' || adr.front() == '\n')) adr.erase(0, 1);
      const std::string kl = zeichen::klein(adr);
      bool zeigen = true;
      if (kl.compare(0, 7, "mailto:") == 0) adr = adr.substr(7);
      else if (!(kl.compare(0, 7, "http://") == 0 || kl.compare(0, 8, "https://") == 0 || kl.compare(0, 4, "tel:") == 0)) zeigen = false;
      std::string roh, txt;
      get_text(roh);
      bool leer = true;
      for (char c : roh) {
        const bool l = c == ' ' || c == '\n' || c == '\t' || c == '\r';
        if (l) { if (!leer) txt += ' '; } else txt += c;
        leer = l;
      }
      while (!txt.empty() && txt.back() == ' ') txt.pop_back();
      if (zeigen && !adr.empty() && !txt.empty() && txt != adr && txt != h) {
        if (adr.size() > 120) adr = adr.substr(0, 117) + "…";
        set_attr("data-ablago-ziel", (" (" + adr + ")").c_str());
      }
    }
    el_anchor::parse_attributes();
  }
};

// Zusätzliche Regeln nach den Stilen der Mail: Adresse hinter Links, keine Formularfelder und eingebetteten Inhalte.
inline const char *STIL =
    "a[data-ablago-ziel]::after{content:attr(data-ablago-ziel);color:#6b6b6b;text-decoration:none}"
    "input,button,select,textarea,iframe,object,embed,video,audio,canvas,svg,noscript,template,script{display:none}";

class Leinwand : public litehtml::document_container {
 public:
  Leinwand(satz::Setzer &s, Bilder b) : setzer(s), bilder(std::move(b)) {}

  int extern_ = 0;      // Bilder aus dem Internet (nicht geladen)
  std::string grund;    // warum nicht gestaltet gesetzt (für das Protokoll)

  // HTML → Zeichnung in der Breite breitePt. false: schlicht setzen (grund sagt, warum).
  bool setze(const std::string &html, double breitePt, satz::Zeichnung &z) {
    if (html.size() > HTML_MAX) { grund = "HTML zu groß"; return false; }
    if (!pruefe(html)) return false;
    auto doc = litehtml::document::createFromString(html.c_str(), this, litehtml::master_css, STIL);
    if (!doc) { grund = "HTML nicht lesbar"; return false; }
    doc->render(BREITE_PX);
    const int b = std::max(BREITE_PX, doc->content_width()), h = doc->content_height();
    if (b > BREITE_PX_MAX) { grund = "zu breit"; return false; }
    if (h <= 0) { grund = "nichts zu zeigen"; return false; }
    massstab = breitePt / b;
    if (h * massstab > hoeheMax) { grund = "zu lang"; return false; }
    litehtml::position clip(0, 0, b, h);
    doc->draw(0, 0, 0, &clip);
    if (aus.befehle.size() > BEFEHLE_MAX) { grund = "zu viele Teile"; return false; }
    if (aus.befehle.empty()) { grund = "nichts gezeichnet"; return false; }
    // px → pt
    const double s = massstab;
    for (satz::Befehl &x : aus.befehle) { x.x *= s; x.y *= s; x.b *= s; x.h *= s; x.groesse *= s; }
    for (auto &p : aus.schutz) { p.first *= s; p.second *= s; }
    aus.breite = breitePt;
    aus.hoehe = h * s;
    z = std::move(aus);
    return true;
  }

  // Höchstens so hoch (pt), wie die Seiten fassen; darüber schlicht (eine riesige CSS-Höhe gäbe sonst leere Seiten).
  double hoeheMax = 1e9;

  // Tiefe und Tabellen-Ebenen, erst grob am Text, dann genau am Baum. false: schlicht setzen.
  bool pruefe(const std::string &html) {
    int t = 0, tab = 0;
    textTiefe(html, t, tab);
    if (t > TIEFE_MAX) { grund = "zu tief verschachtelt"; return false; }
    if (tab > TABELLEN_MAX) { grund = "Tabellen zu tief verschachtelt"; return false; }
    baumTiefe(html, t, tab);
    if (t > TIEFE_MAX) { grund = "zu tief verschachtelt"; return false; }
    if (tab > TABELLEN_MAX) { grund = "Tabellen zu tief verschachtelt"; return false; }
    return true;
  }

  // Grob am Text: ein Stapel offener Tags; ein Endtag schließt nur, wenn sein Tag offen ist (dann auch alles darüber),
  // sonst zählt es nicht. Tags ohne Ende (img, br …) und solche, deren Ende oft fehlt (p, li, td …), zählen nicht mit.
  static void textTiefe(const std::string &h, int &tiefe, int &tabellen) {
    static const char *OHNE[] = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr",
                                 "p", "li", "td", "th", "tr", "option", "dt", "dd", "thead", "tbody", "tfoot", "colgroup", "!doctype"};
    std::vector<std::string> stapel;
    int tab = 0;
    tiefe = tabellen = 0;
    for (size_t i = 0; i < h.size(); i++) {
      if (h[i] != '<') continue;
      if (h.compare(i, 4, "<!--") == 0) { const size_t e = h.find("-->", i + 4); if (e == std::string::npos) break; i = e + 2; continue; }
      size_t j = i + 1;
      const bool zu = j < h.size() && h[j] == '/';
      if (zu) j++;
      std::string name;
      while (j < h.size() && name.size() < 12 && (isalnum((unsigned char)h[j]) || h[j] == '!')) name += (char)tolower((unsigned char)h[j++]);
      if (name.empty()) continue;
      const size_t e = h.find('>', j);
      bool ohne = e != std::string::npos && e > 0 && h[e - 1] == '/';
      for (const char *o : OHNE) if (name == o) ohne = true;
      if (ohne) continue;
      if (!zu) {
        stapel.push_back(name);
        if (name == "table") tab++;
        tiefe = std::max(tiefe, (int)stapel.size());
        tabellen = std::max(tabellen, tab);
        continue;
      }
      size_t k = stapel.size();
      while (k > 0 && stapel[k - 1] != name) k--;
      if (k == 0) continue;  // nicht offen: zählt nicht (auch gumbo übergeht es)
      while (stapel.size() >= k) { if (stapel.back() == "table") tab--; stapel.pop_back(); }
    }
  }

  // Genau am Baum: gumbo liest das HTML wie litehtml; Tiefe der Elemente und der Tabellen, ohne Rekursion.
  static void baumTiefe(const std::string &h, int &tiefe, int &tabellen) {
    tiefe = tabellen = 0;
    GumboOutput *aus = gumbo_parse_with_options(&kGumboDefaultOptions, h.data(), h.size());
    if (!aus) return;
    struct Stand { const GumboNode *k; int tiefe, tabellen; };
    std::vector<Stand> offen{{aus->root, 1, 0}};
    while (!offen.empty()) {
      const Stand st = offen.back();
      offen.pop_back();
      tiefe = std::max(tiefe, st.tiefe);
      tabellen = std::max(tabellen, st.tabellen);
      if (tiefe > TIEFE_MAX || tabellen > TABELLEN_MAX) break;
      if (st.k->type != GUMBO_NODE_ELEMENT && st.k->type != GUMBO_NODE_TEMPLATE) continue;
      const GumboVector &c = st.k->v.element.children;
      for (unsigned i = 0; i < c.length; i++) {
        const GumboNode *n = static_cast<const GumboNode *>(c.data[i]);
        if (n->type != GUMBO_NODE_ELEMENT && n->type != GUMBO_NODE_TEMPLATE) continue;
        offen.push_back({n, st.tiefe + 1, st.tabellen + (n->v.element.tag == GUMBO_TAG_TABLE ? 1 : 0)});
      }
    }
    // Abbauen rekursiv in gumbo: Die Tiefe ist hier durch die grobe Prüfung am Text schon begrenzt.
    gumbo_destroy_output(&kGumboDefaultOptions, aus);
  }

  /* ---------- Schriften: Noto Sans in vier Schnitten ---------- */

  litehtml::uint_ptr create_font(const char *, int size, int weight, litehtml::font_style italic, unsigned int deko, litehtml::font_metrics *fm) override {
    Schrift f;
    f.schnitt = (weight >= 600 ? satz::FETT : satz::NORMAL) | (italic == litehtml::font_style_italic ? satz::KURSIV : 0);
    f.px = std::max(1, size);
    f.deko = deko;
    const schrift::Schrift &s = *setzer.schriften[f.schnitt];
    f.oben = (int)std::ceil(f.px * (double)s.oben / s.einheiten);
    f.unten = (int)std::ceil(f.px * (double)-s.unten / s.einheiten);
    if (fm) {
      fm->ascent = f.oben;
      fm->descent = f.unten;
      fm->height = f.oben + f.unten;
      fm->x_height = (int)std::lround(f.px * 0.536);
      fm->draw_spaces = deko != 0;
    }
    schriften.push_back(f);
    return schriften.size();
  }
  void delete_font(litehtml::uint_ptr) override {}
  int text_width(const char *text, litehtml::uint_ptr h) override {
    const Schrift *f = schrift(h);
    return f ? (int)std::ceil(setzer.textBreite(text, f->schnitt, f->px) - 0.001) : 0;
  }
  void draw_text(litehtml::uint_ptr, const char *text, litehtml::uint_ptr h, litehtml::web_color c, const litehtml::position &pos) override {
    const Schrift *f = schrift(h);
    const int farbe = rgb(c);
    if (!f || farbe < 0) return;
    const double grundlinie = pos.y + pos.height - f->unten;
    bool leer = true;
    for (const char *p = text; *p; p++) if (*p != ' ' && *p != '\t' && *p != '\n' && *p != '\r') leer = false;
    if (!leer) {
      setzer.zeichneText(aus.befehle, text, f->schnitt, f->px, 0, pos.x, grundlinie, farbe);
      aus.schutz.push_back({pos.y, pos.y + pos.height});
    }
    const double dick = std::max(1.0, f->px / 14.0);
    if (f->deko & litehtml::font_decoration_underline) flaeche(pos.x, grundlinie + f->px * 0.1, pos.width, dick, farbe);
    if (f->deko & litehtml::font_decoration_linethrough) flaeche(pos.x, grundlinie - f->px * 0.3, pos.width, dick, farbe);
    if (f->deko & litehtml::font_decoration_overline) flaeche(pos.x, pos.y, pos.width, dick, farbe);
  }
  int pt_to_px(int pt) const override { return pt * 96 / 72; }
  int get_default_font_size() const override { return 16; }
  const char *get_default_font_name() const override { return "sans-serif"; }
  void transform_text(litehtml::string &t, litehtml::text_transform tt) override {
    // Groß- und Kleinschreibung für ASCII und Latin-1 (ä, ö, ü …); andere Zeichen bleiben.
    std::string r;
    bool wortAnfang = true;
    for (size_t i = 0; i < t.size();) {
      const size_t a = i;
      uint32_t u = schrift::naechstes(t, i);
      const bool buchstabe = (u >= 'a' && u <= 'z') || (u >= 'A' && u <= 'Z') || (u >= 0xC0 && u <= 0xFF && u != 0xD7 && u != 0xF7);
      const bool gross = tt == litehtml::text_transform_uppercase || (tt == litehtml::text_transform_capitalize && wortAnfang);
      const bool klein = tt == litehtml::text_transform_lowercase;
      if (buchstabe && gross) { if (u >= 'a' && u <= 'z') u -= 32; else if (u >= 0xE0 && u <= 0xFE && u != 0xF7) u -= 32; }
      if (buchstabe && klein) { if (u >= 'A' && u <= 'Z') u += 32; else if (u >= 0xC0 && u <= 0xDE && u != 0xD7) u += 32; }
      wortAnfang = !buchstabe && !(u >= '0' && u <= '9');
      if (u < 0x80) r += (char)u;
      else if (u < 0x800) { r += (char)(0xC0 | (u >> 6)); r += (char)(0x80 | (u & 63)); }
      else r += t.substr(a, i - a);
    }
    t = r;
  }

  /* ---------- Listen, Hintergründe, Rahmen, Bilder ---------- */

  void draw_list_marker(litehtml::uint_ptr, const litehtml::list_marker &m) override {
    const int farbe = rgb(m.color);
    if (farbe < 0 || m.pos.width <= 0) return;
    satz::Befehl b;
    b.x = m.pos.x; b.y = m.pos.y; b.b = m.pos.width; b.h = m.pos.height; b.farbe = farbe;
    if (m.marker_type == litehtml::list_style_type_square) b.art = satz::Befehl::FLAECHE;
    else if (m.marker_type == litehtml::list_style_type_circle) { b.art = satz::Befehl::KREIS; b.groesse = 1; }
    else if (m.marker_type == litehtml::list_style_type_disc) b.art = satz::Befehl::KREIS;
    else return;
    aus.befehle.push_back(b);
  }

  void load_image(const char *src, const char *, bool) override { bild(src); }
  void get_image_size(const char *src, const char *, litehtml::size &sz) override {
    const int i = bild(src);
    if (i >= 0) { sz.width = setzer.bilder[(size_t)i].breite; sz.height = setzer.bilder[(size_t)i].hoehe; return; }
    // Nicht geladen: Platz für den Kasten (nur <img>; Hintergrundbilder fallen weg).
    if (alt.count(src)) { sz.width = 200; sz.height = 40; } else { sz.width = 0; sz.height = 0; }
  }

  void draw_background(litehtml::uint_ptr, const std::vector<litehtml::background_paint> &bg) override {
    for (size_t k = bg.size(); k-- > 0;) {
      const litehtml::background_paint &p = bg[k];
      const int farbe = rgb(p.color);
      if (farbe >= 0 && p.clip_box.width > 0 && p.clip_box.height > 0) flaeche(p.clip_box.x, p.clip_box.y, p.clip_box.width, p.clip_box.height, farbe);
      if (p.image.empty()) continue;
      const int i = bild(p.image);
      if (i >= 0) {
        if (p.image_size.width <= 0 || p.image_size.height <= 0) continue;
        satz::Befehl b;
        b.art = satz::Befehl::BILD; b.bild = i; b.x = p.position_x; b.y = p.position_y; b.b = p.image_size.width; b.h = p.image_size.height;
        aus.befehle.push_back(b);
        aus.schutz.push_back({b.y, b.y + b.h});
        continue;
      }
      // Bild aus dem Internet oder nicht lesbar: Kasten mit Hinweis, wie im schlichten Satz (Zählpixel ganz ohne).
      const auto a = alt.find(p.image);
      const litehtml::position &r = p.clip_box;
      if (a == alt.end() || r.width <= 3 || r.height <= 3) continue;
      satz::Befehl rahmen;
      rahmen.art = satz::Befehl::RAHMEN; rahmen.x = r.x; rahmen.y = r.y; rahmen.b = r.width; rahmen.h = r.height; rahmen.grau = 0.6; rahmen.groesse = 0.6 / massstab;
      aus.befehle.push_back(rahmen);
      const double g = 8.5 / massstab;  // 8,5 pt auf der Seite
      if (r.height >= g * 1.6 && r.width >= g * 3) {
        const std::string t = (i == BILD_EXTERN ? "externes Bild nicht geladen" : "Bild nicht lesbar") + std::string(a->second.empty() ? "" : ": " + a->second);
        const std::string k = setzer.kuerze(t, satz::KURSIV, g, r.width - g);
        setzer.zeichneText(aus.befehle, k, satz::KURSIV, g, GRAU, r.x + g / 2, r.y + std::min<double>(r.height / 2 + g * 0.35, g * 1.4));
        aus.schutz.push_back({r.y, r.y + std::min<double>(r.height, g * 1.8)});
      }
    }
  }

  void draw_borders(litehtml::uint_ptr, const litehtml::borders &b, const litehtml::position &p, bool) override {
    auto seite = [&](const litehtml::border &r, double x, double y, double w, double h) {
      if (r.width <= 0 || r.style == litehtml::border_style_none || r.style == litehtml::border_style_hidden) return;
      const int farbe = rgb(r.color);
      if (farbe >= 0) flaeche(x, y, w, h, farbe);
    };
    seite(b.top, p.x, p.y, p.width, b.top.width);
    seite(b.bottom, p.x, p.y + p.height - b.bottom.width, p.width, b.bottom.width);
    seite(b.left, p.x, p.y, b.left.width, p.height);
    seite(b.right, p.x + p.width - b.right.width, p.y, b.right.width, p.height);
  }

  /* ---------- Sonst: nichts aus dem Netz, keine Ereignisse ---------- */

  void set_caption(const char *) override {}
  void set_base_url(const char *) override {}
  void link(const std::shared_ptr<litehtml::document> &, const litehtml::element::ptr &) override {}
  void on_anchor_click(const char *, const litehtml::element::ptr &) override {}
  void set_cursor(const char *) override {}
  void import_css(litehtml::string &, const litehtml::string &, litehtml::string &) override {}  // nie laden
  void set_clip(const litehtml::position &, const litehtml::border_radiuses &) override {}
  void del_clip() override {}
  void get_client_rect(litehtml::position &client) const override { client = litehtml::position(0, 0, BREITE_PX, 1000); }
  litehtml::element::ptr create_element(const char *tag, const litehtml::string_map &attr, const std::shared_ptr<litehtml::document> &doc) override {
    const std::string t = tag;
    if (t == "a") return std::make_shared<Anker>(doc);
    if (t == "img") {
      const auto s = attr.find("src");
      if (s != attr.end()) {
        const auto a = attr.find("alt");
        std::string text = a == attr.end() ? "" : a->second;
        while (!text.empty() && text.back() == ' ') text.pop_back();
        alt[s->second] = text;
      }
    }
    return nullptr;
  }
  void get_media_features(litehtml::media_features &m) const override {
    m.type = litehtml::media_type_screen;
    m.width = m.device_width = BREITE_PX;
    m.height = m.device_height = 1000;
    m.color = 8; m.color_index = 0; m.monochrome = 0; m.resolution = 96;
  }
  void get_language(litehtml::string &sprache, litehtml::string &land) const override { sprache = "de"; land = "DE"; }

 private:
  struct Schrift { int schnitt = 0, px = 16, oben = 0, unten = 0; unsigned deko = 0; };
  satz::Setzer &setzer;
  Bilder bilder;
  std::vector<Schrift> schriften;
  std::map<std::string, int> bildCache;
  std::map<std::string, std::string> alt;  // src → alt (nur <img>)
  satz::Zeichnung aus;                     // während des Zeichnens in CSS-Pixeln
  double massstab = 1;                     // pt je CSS-Pixel

  const Schrift *schrift(litehtml::uint_ptr h) const { return h >= 1 && h <= schriften.size() ? &schriften[h - 1] : nullptr; }
  int bild(const std::string &src) {
    const auto i = bildCache.find(src);
    if (i != bildCache.end()) return i->second;
    const int n = bilder(src);
    if (n == BILD_EXTERN) extern_++;
    bildCache[src] = n;
    return n;
  }
  // Farbe auf Weiß (Deckkraft verrechnet); -1: durchsichtig.
  static int rgb(const litehtml::web_color &c) {
    if (c.alpha == 0) return -1;
    auto k = [&](int v) { return (v * c.alpha + 255 * (255 - c.alpha) + 127) / 255; };
    return (k(c.red) << 16) | (k(c.green) << 8) | k(c.blue);
  }
  void flaeche(double x, double y, double w, double h, int farbe) {
    satz::Befehl b;
    b.art = satz::Befehl::FLAECHE; b.x = x; b.y = y; b.b = w; b.h = h; b.farbe = farbe;
    aus.befehle.push_back(b);
  }
};

}  // namespace htmlsatz

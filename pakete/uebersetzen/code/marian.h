// Übersetzungsmodell von Firefox Translations (Bergamot) rechnen: Transformer mit 8-Bit-Gewichten, Decoder mit SSRU.
//
// Eigene Umsetzung für genau diese Bauart („tiny“, „base-memory“): liest das Binärformat von Marian (Version 1,
// intgemm8 mit festen Maßstäben „alphas“) und die Wortauswahl (lexical shortlist). Übersetzt wird gierig, Satz für Satz,
// auf einem Kern – dieselben Einstellungen wie in Firefox (beam-size 1).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <map>
#include <string>
#include <string_view>
#include <vector>
#ifdef __wasm_simd128__
#include <wasm_simd128.h>
#endif

// Ein Ergebnis: Wortteile der Zielsprache und je Wortteil die Stelle im Ausgangssatz, auf die der Decoder schaut.
struct Uebertragung {
  std::vector<int> ids;
  std::vector<int> stelle;
};

class Marian {
  struct Gewicht {                     // 8-Bit-Matrix: je Zeile die Gewichte eines Ausgangs
    const int8_t *w = nullptr;
    int zeilen = 0, spalten = 0;
    float mass_a = 1, mass_b = 1;      // Maßstab der Eingabe und der Gewichte
    const float *b = nullptr;          // Versatz (Bias)
  };
  struct Norm { const float *faktor = nullptr, *versatz = nullptr; };
  struct Aufmerksamkeit { Gewicht q, k, v, o; Norm norm; };
  struct Netz { Gewicht w1, w2; Norm norm; };
  struct Encoder { Aufmerksamkeit selbst; Netz netz; };
  struct Decoder { Gewicht w, wf; Norm rnn_norm; Aufmerksamkeit kontext; Netz netz; };

  struct Eintrag { const uint8_t *p; size_t n; uint64_t art; std::vector<int> form; };
  std::map<std::string, Eintrag, std::less<>> eintraege;
  std::vector<Encoder> encoder;
  std::vector<Decoder> decoder;
  Gewicht einbettung;
  int dim = 0, koepfe = 8, worte = 0;
  bool fehlt = false;

  const uint8_t *auswahl = nullptr;    // Wortauswahl: je Ausgangswort die wahrscheinlichsten Zielwörter
  size_t auswahl_n = 0;
  uint64_t erste = 0, woerter_n = 0, listen_n = 0;

  static constexpr uint64_t ART_FLOAT = 0x404, ART_INT8 = 0x4101, AUSWAHL_KENNUNG = 0xF11A48D5013417F5ull;

  static uint64_t u64(const uint8_t *p) { uint64_t v; memcpy(&v, p, 8); return v; }

  const float *zahlen(const std::string &name, int n) {
    auto e = eintraege.find(name);
    if (e == eintraege.end() || e->second.art != ART_FLOAT || e->second.n < (size_t)n * 4 || (uintptr_t)e->second.p % 4) { fehlt = true; return nullptr; }
    return (const float *)e->second.p;
  }
  Gewicht gewicht(const std::string &name, const std::string &bias) {
    Gewicht g;
    auto e = eintraege.find(name);
    if (e == eintraege.end() || e->second.art != ART_INT8 || e->second.form.size() != 2) { fehlt = true; return g; }
    // Gespeichert ist die Matrix gekippt: form = (Eingang, Ausgang), im Speicher je Ausgang eine Zeile.
    g.spalten = e->second.form[0];
    g.zeilen = e->second.form[1];
    size_t n = (size_t)g.zeilen * (size_t)g.spalten;
    if (e->second.n < n + 4) { fehlt = true; return g; }
    g.w = (const int8_t *)e->second.p;
    memcpy(&g.mass_b, e->second.p + n, 4);
    const float *a = zahlen(name + "_QuantMultA", 1);
    if (a) g.mass_a = *a;
    if (!bias.empty()) g.b = zahlen(bias, g.zeilen);
    return g;
  }
  Norm norm(const std::string &name) { return {zahlen(name + "_ln_scale", dim), zahlen(name + "_ln_bias", dim)}; }
  Aufmerksamkeit aufmerksamkeit(const std::string &p) {
    return {gewicht(p + "_Wq", p + "_bq"), gewicht(p + "_Wk", p + "_bk"), gewicht(p + "_Wv", p + "_bv"), gewicht(p + "_Wo", p + "_bo"), norm(p + "_Wo")};
  }
  Netz netz(const std::string &p) { return {gewicht(p + "_W1", p + "_b1"), gewicht(p + "_W2", p + "_b2"), norm(p + "_ffn")}; }

  // ---- Rechnen ----

  static void runde(const float *x, int n, float mass, int16_t *aus) {
    int i = 0;
#ifdef __wasm_simd128__
    const v128_t m = wasm_f32x4_splat(mass), u = wasm_i16x8_splat(-127), o = wasm_i16x8_splat(127);
    for (; i + 8 <= n; i += 8) {
      v128_t a = wasm_i32x4_trunc_sat_f32x4(wasm_f32x4_nearest(wasm_f32x4_mul(wasm_v128_load(x + i), m)));
      v128_t b = wasm_i32x4_trunc_sat_f32x4(wasm_f32x4_nearest(wasm_f32x4_mul(wasm_v128_load(x + i + 4), m)));
      wasm_v128_store(aus + i, wasm_i16x8_max(u, wasm_i16x8_min(o, wasm_i16x8_narrow_i32x4(a, b))));
    }
#endif
    for (; i < n; i++) {
      float v = nearbyintf(x[i] * mass);
      aus[i] = (int16_t)(v > 127 ? 127 : v < -127 ? -127 : v);
    }
  }

  // Vier Zeilen Gewichte auf einmal mit der Eingabe malnehmen.
  static void vier(const int16_t *a, const int8_t *w, int n, int32_t *aus) {
    int i = 0;
    int32_t s[4] = {0, 0, 0, 0};
#ifdef __wasm_simd128__
    v128_t s0 = wasm_i32x4_splat(0), s1 = s0, s2 = s0, s3 = s0;
    const int8_t *w1 = w + n, *w2 = w1 + n, *w3 = w2 + n;
    for (; i + 8 <= n; i += 8) {
      v128_t x = wasm_v128_load(a + i);
      s0 = wasm_i32x4_add(s0, wasm_i32x4_dot_i16x8(x, wasm_i16x8_load8x8(w + i)));
      s1 = wasm_i32x4_add(s1, wasm_i32x4_dot_i16x8(x, wasm_i16x8_load8x8(w1 + i)));
      s2 = wasm_i32x4_add(s2, wasm_i32x4_dot_i16x8(x, wasm_i16x8_load8x8(w2 + i)));
      s3 = wasm_i32x4_add(s3, wasm_i32x4_dot_i16x8(x, wasm_i16x8_load8x8(w3 + i)));
    }
    v128_t a0 = wasm_i32x4_shuffle(s0, s1, 0, 4, 1, 5), a1 = wasm_i32x4_shuffle(s0, s1, 2, 6, 3, 7);
    v128_t b0 = wasm_i32x4_shuffle(s2, s3, 0, 4, 1, 5), b1 = wasm_i32x4_shuffle(s2, s3, 2, 6, 3, 7);
    v128_t p = wasm_i32x4_add(a0, a1), q = wasm_i32x4_add(b0, b1);
    wasm_v128_store(s, wasm_i32x4_add(wasm_i32x4_shuffle(p, q, 0, 1, 4, 5), wasm_i32x4_shuffle(p, q, 2, 3, 6, 7)));
#endif
    for (int r = 0; r < 4; r++) {
      const int8_t *z = w + (size_t)r * (size_t)n;
      int32_t t = s[r];
      for (int k = i; k < n; k++) t += a[k] * z[k];
      aus[r] = t;
    }
  }

  std::vector<int16_t> rund;           // Arbeitsspeicher, wiederverwendet

  // y = x · W + b für jede Zeile von x
  void mal(const Gewicht &g, const float *x, int zeilen, float *y) {
    rund.resize((size_t)g.spalten);
    const float f = 1.0f / (g.mass_a * g.mass_b);
    for (int t = 0; t < zeilen; t++, x += g.spalten, y += g.zeilen) {
      runde(x, g.spalten, g.mass_a, rund.data());
      int32_t s[4];
      for (int r = 0; r < g.zeilen; r += 4) {   // alle Breiten sind Vielfache von 4 (geprüft in lade)
        vier(rund.data(), g.w + (size_t)r * (size_t)g.spalten, g.spalten, s);
        for (int k = 0; k < 4; k++) y[r + k] = (float)s[k] * f + (g.b ? g.b[r + k] : 0);
      }
    }
  }

  // x = Norm(x + y)
  void normiere(const Norm &n, float *x, const float *y, int zeilen) const {
    for (int t = 0; t < zeilen; t++, x += dim, y += dim) {
      float m = 0, v = 0;
      for (int i = 0; i < dim; i++) { x[i] += y[i]; m += x[i]; }
      m /= (float)dim;
      for (int i = 0; i < dim; i++) v += (x[i] - m) * (x[i] - m);
      const float s = 1.0f / sqrtf(v / (float)dim + 1e-6f);
      for (int i = 0; i < dim; i++) x[i] = (x[i] - m) * s * n.faktor[i] + n.versatz[i];
    }
  }

  static float skalar(const float *a, const float *b, int n) {
    int i = 0;
    float s = 0;
#ifdef __wasm_simd128__
    v128_t v = wasm_f32x4_splat(0);
    for (; i + 4 <= n; i += 4) v = wasm_f32x4_add(v, wasm_f32x4_mul(wasm_v128_load(a + i), wasm_v128_load(b + i)));
    s = wasm_f32x4_extract_lane(v, 0) + wasm_f32x4_extract_lane(v, 1) + wasm_f32x4_extract_lane(v, 2) + wasm_f32x4_extract_lane(v, 3);
#endif
    for (; i < n; i++) s += a[i] * b[i];
    return s;
  }

  // Aufmerksamkeit: q (zeilen) schaut auf k und v (laenge). blick: Anteil je Stelle, über die Köpfe gemittelt.
  void schaue(const Aufmerksamkeit &a, const float *x, int zeilen, const float *k, const float *v, int laenge, float *aus, float *blick) {
    std::vector<float> q((size_t)(zeilen * dim)), z((size_t)(zeilen * dim), 0.0f), p((size_t)laenge);
    mal(a.q, x, zeilen, q.data());
    const int breite = dim / koepfe;
    const float mass = 1.0f / sqrtf((float)breite);
    for (int t = 0; t < zeilen; t++)
      for (int h = 0; h < koepfe; h++) {
        const int ab = h * breite;
        float hoch = -1e30f, summe = 0;
        for (int s = 0; s < laenge; s++) hoch = std::max(hoch, p[(size_t)s] = skalar(&q[(size_t)(t * dim + ab)], k + s * dim + ab, breite) * mass);
        for (int s = 0; s < laenge; s++) summe += p[(size_t)s] = expf(p[(size_t)s] - hoch);
        float *ziel = &z[(size_t)(t * dim + ab)];
        for (int s = 0; s < laenge; s++) {
          const float g = p[(size_t)s] / summe;
          if (blick) blick[s] += g;
          const float *vs = v + s * dim + ab;
          for (int i = 0; i < breite; i++) ziel[i] += g * vs[i];
        }
      }
    mal(a.o, z.data(), zeilen, aus);
  }

  void netz_rechnen(const Netz &n, float *x, int zeilen) {
    std::vector<float> h((size_t)(zeilen * n.w1.zeilen)), y((size_t)(zeilen * dim));
    mal(n.w1, x, zeilen, h.data());
    for (float &f : h) f = f > 0 ? f : 0;
    mal(n.w2, h.data(), zeilen, y.data());
    normiere(n.norm, x, y.data(), zeilen);
  }

  // Einbettung eines Wortteils samt Position; id < 0: Satzanfang im Decoder (nur Position).
  void bette_ein(int id, int stelle, float *x) const {
    if (id >= 0) {
      const int8_t *w = einbettung.w + (size_t)id * (size_t)dim;
      const float f = sqrtf((float)dim) / einbettung.mass_b;
      for (int i = 0; i < dim; i++) x[i] = (float)w[i] * f;
    } else {
      std::fill(x, x + dim, 0.0f);
    }
    const int halb = dim / 2;
    const float schritt = logf(10000.0f) / (float)(halb - 1);
    for (int i = 0; i < halb; i++) {
      const float w = (float)stelle * expf((float)-i * schritt);
      x[i] += sinf(w);
      x[halb + i] += cosf(w);
    }
  }

  // Welche Zielwörter kommen infrage? Die häufigsten und die wahrscheinlichsten zu jedem Wortteil des Satzes.
  std::vector<int> waehle_aus(const std::vector<int> &satz) const {
    std::vector<bool> da((size_t)worte, false);
    for (uint64_t i = 0; i < erste && i < (uint64_t)worte; i++) da[(size_t)i] = true;
    const uint8_t *orte = auswahl + 48, *listen = orte + 8 * woerter_n;
    for (int id : satz) {
      if ((uint64_t)id + 1 >= woerter_n) continue;
      for (uint64_t i = u64(orte + 8 * id), e = u64(orte + 8 * id + 8); i < e && i < listen_n; i++) {
        uint32_t w;
        memcpy(&w, listen + 4 * i, 4);
        if (w < (uint32_t)worte) da[w] = true;
      }
    }
    std::vector<int> aus;
    for (int i = 0; i < worte; i++) if (da[(size_t)i]) aus.push_back(i);
    // Auf ein Vielfaches von 4 auffüllen (vier Zeilen auf einmal).
    for (int i = 0; aus.size() % 4 && i < worte; i++) if (!da[(size_t)i]) aus.push_back(i);
    return aus;
  }

 public:
  // Beide Puffer müssen so lange leben wie dieses Objekt; das Modell an einer durch 4 teilbaren Adresse.
  bool lade(std::string_view modell, std::string_view wortauswahl) {
    const uint8_t *b = (const uint8_t *)modell.data();
    const size_t n = modell.size();
    if (n < 16 || u64(b) != 1) return false;
    const uint64_t zahl = u64(b + 8);
    if (zahl > 10000 || 16 + 32 * zahl > n) return false;
    size_t p = 16 + 32 * (size_t)zahl;
    struct Kopf { uint64_t name, art, form, daten; };
    std::vector<Kopf> k((size_t)zahl);
    std::vector<std::string> namen;
    memcpy(k.data(), b + 16, 32 * (size_t)zahl);
    for (auto &x : k) {
      if (!x.name || x.name > n - p) return false;
      namen.emplace_back((const char *)b + p, (size_t)x.name - 1);
      p += (size_t)x.name;
    }
    std::vector<std::vector<int>> formen;
    for (auto &x : k) {
      if (x.form > 8 || x.form * 4 > n - p) return false;
      std::vector<int> f((size_t)x.form);
      memcpy(f.data(), b + p, 4 * f.size());
      p += 4 * f.size();
      for (int d : f) if (d < 0 || d > (1 << 28)) return false;
      formen.push_back(f);
    }
    if (n - p < 8) return false;
    const uint64_t luecke = u64(b + p);
    p += 8;
    if (luecke > n - p) return false;
    p += (size_t)luecke;
    for (size_t i = 0; i < k.size(); i++) {
      if (k[i].daten > n - p) return false;
      eintraege[namen[i]] = {b + p, (size_t)k[i].daten, k[i].art, formen[i]};
      p += (size_t)k[i].daten;
    }

    auto e = eintraege.find("Wemb");
    if (e == eintraege.end() || e->second.art != ART_INT8 || e->second.form.size() != 2) return false;
    worte = e->second.form[0];
    dim = e->second.form[1];
    if (dim < 8 || dim % (koepfe * 4) || e->second.n < (size_t)worte * (size_t)dim + 4) return false;
    einbettung.w = (const int8_t *)e->second.p;
    einbettung.spalten = dim;
    memcpy(&einbettung.mass_b, e->second.p + (size_t)worte * (size_t)dim, 4);
    const float *a = zahlen("none_QuantMultA", 1);
    if (a) einbettung.mass_a = *a;
    einbettung.b = zahlen("decoder_ff_logit_out_b", worte);

    auto gibt = [&](const std::string &name) { return eintraege.find(name) != eintraege.end(); };
    for (int l = 1; gibt("encoder_l" + std::to_string(l) + "_self_Wq"); l++) {
      const std::string v = "encoder_l" + std::to_string(l);
      encoder.push_back({aufmerksamkeit(v + "_self"), netz(v + "_ffn")});
    }
    for (int l = 1; gibt("decoder_l" + std::to_string(l) + "_rnn_W"); l++) {
      const std::string v = "decoder_l" + std::to_string(l);
      decoder.push_back({gewicht(v + "_rnn_W", ""), gewicht(v + "_rnn_Wf", v + "_rnn_bf"), norm(v + "_rnn_ffn"), aufmerksamkeit(v + "_context"), netz(v + "_ffn")});
    }
    if (fehlt || encoder.empty() || decoder.empty()) return false;
    auto quadrat = [&](const Gewicht &g) { return g.zeilen == dim && g.spalten == dim; };
    auto passt_a = [&](const Aufmerksamkeit &x) { return quadrat(x.q) && quadrat(x.k) && quadrat(x.v) && quadrat(x.o); };
    auto passt_n = [&](const Netz &x) { return x.w1.spalten == dim && x.w2.zeilen == dim && x.w1.zeilen == x.w2.spalten && x.w1.zeilen % 4 == 0; };
    for (auto &x : encoder) if (!passt_a(x.selbst) || !passt_n(x.netz)) return false;
    for (auto &x : decoder) if (!quadrat(x.w) || !quadrat(x.wf) || !passt_a(x.kontext) || !passt_n(x.netz)) return false;

    auswahl = (const uint8_t *)wortauswahl.data();
    auswahl_n = wortauswahl.size();
    if (auswahl_n < 48 || u64(auswahl) != AUSWAHL_KENNUNG) return false;
    erste = u64(auswahl + 16);
    woerter_n = u64(auswahl + 32);
    listen_n = u64(auswahl + 40);
    return woerter_n < (1u << 24) && listen_n < (1u << 28) && 48 + 8 * woerter_n + 4 * listen_n <= auswahl_n;
  }

  int zielworte() const { return worte; }

  // Ein Satz (Wortteile mit Satzende) → Wortteile der Zielsprache ohne Satzende.
  Uebertragung uebersetze(const std::vector<int> &satz, int ende, int hoechstens) {
    const int n = (int)satz.size();
    std::vector<float> x((size_t)(n * dim)), k(x.size()), v(x.size()), y(x.size());
    for (int t = 0; t < n; t++) bette_ein(satz[(size_t)t], t, &x[(size_t)(t * dim)]);
    for (auto &e : encoder) {
      mal(e.selbst.k, x.data(), n, k.data());
      mal(e.selbst.v, x.data(), n, v.data());
      schaue(e.selbst, x.data(), n, k.data(), v.data(), n, y.data(), nullptr);
      normiere(e.selbst.norm, x.data(), y.data(), n);
      netz_rechnen(e.netz, x.data(), n);
    }
    // Schlüssel und Werte des Satzes je Decoder-Schicht einmal vorab.
    std::vector<std::vector<float>> dk(decoder.size()), dv(decoder.size()), zelle(decoder.size());
    for (size_t l = 0; l < decoder.size(); l++) {
      dk[l].resize(x.size());
      dv[l].resize(x.size());
      zelle[l].assign((size_t)dim, 0.0f);
      mal(decoder[l].kontext.k, x.data(), n, dk[l].data());
      mal(decoder[l].kontext.v, x.data(), n, dv[l].data());
    }
    // Ausgabe nur über die ausgewählten Zielwörter.
    const std::vector<int> wahl = waehle_aus(satz);
    std::vector<int8_t> gew(wahl.size() * (size_t)dim);
    std::vector<float> versatz(wahl.size()), werte(wahl.size());
    for (size_t i = 0; i < wahl.size(); i++) {
      memcpy(&gew[i * (size_t)dim], einbettung.w + (size_t)wahl[i] * (size_t)dim, (size_t)dim);
      versatz[i] = einbettung.b[wahl[i]];
    }
    Gewicht aus = einbettung;
    aus.w = gew.data();
    aus.b = versatz.data();
    aus.zeilen = (int)wahl.size();

    Uebertragung erg;
    std::vector<float> h((size_t)dim), f((size_t)dim), g((size_t)dim), blick((size_t)n);
    int davor = -1;
    for (int t = 0; t < hoechstens; t++) {
      bette_ein(davor, t, h.data());
      for (size_t l = 0; l < decoder.size(); l++) {
        Decoder &d = decoder[l];
        mal(d.wf, h.data(), 1, f.data());
        mal(d.w, h.data(), 1, g.data());
        for (int i = 0; i < dim; i++) {
          const float s = 1.0f / (1.0f + expf(-f[(size_t)i]));
          float &c = zelle[l][(size_t)i];
          c = s * c + (1 - s) * g[(size_t)i];
          g[(size_t)i] = c > 0 ? c : 0;
        }
        normiere(d.rnn_norm, h.data(), g.data(), 1);
        const bool letzte = l + 1 == decoder.size();
        if (letzte) std::fill(blick.begin(), blick.end(), 0.0f);
        schaue(d.kontext, h.data(), 1, dk[l].data(), dv[l].data(), n, g.data(), letzte ? blick.data() : nullptr);
        normiere(d.kontext.norm, h.data(), g.data(), 1);
        netz_rechnen(d.netz, h.data(), 1);
      }
      mal(aus, h.data(), 1, werte.data());
      davor = wahl[(size_t)(std::max_element(werte.begin(), werte.end()) - werte.begin())];
      if (davor == ende) break;
      erg.ids.push_back(davor);
      erg.stelle.push_back((int)(std::max_element(blick.begin(), blick.end()) - blick.begin()));
    }
    return erg;
  }
};

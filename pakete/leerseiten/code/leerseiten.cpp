// Leerseiten als Paket für Ablago (dms #997): leere Seiten in neuer Post erkennen und markieren.
//
// Ablauf: Ereignis „Dokument hochgeladen“ in einer neuen Post aus einem gewählten Kanal → Seiten als Graustufenbild
// über die API holen → je Seite prüfen (gemeinsam/leerseite/leerseite.h) → erkannte Seiten mit
// PUT /dokumente/{id}/leerseiten markieren (Schnittstelle dms:leerseiten). Das Paket markiert nur: Es löscht nichts und
// ändert weder Datei noch Post – weggelassen werden die Seiten erst, wenn eine Person die Post in eine Mappe übernimmt.
// Kein Netz, kein Dateisystem.
#include <algorithm>
#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <vector>

#include "kit.h"
#include "leerseite.h"

namespace {

// Seiten holt das Paket mit 100 dpi: genug für Bleistift und Lochung, schnell auch bei langen Scans.
const int DPI = 100;
// Vorgabe „Nur Post aus diesen Kanälen“, wenn die Einstellung fehlt (dms #997).
const char *const KANAELE_VORGABE[] = { "Scan", "Eingangsordner", "Hochgeladen" };

void ergebnis(const std::string &t) { kit_result(t.c_str()); }
std::string zahl(long n) { return std::to_string(n); }

struct Antwort { int status; std::string body; };

// Feld eines Objekts als Text, leer wenn es fehlt.
std::string feld(const kit_json *j, const char *k) { return kit_json_text(kit_json_get(j, k), ""); }

Antwort api(const char *methode, const std::string &pfad, const std::string &body = "") {
  const std::string q = std::string("{\"methode\":\"") + methode + "\",\"pfad\":\"" + pfad + "\"" + (body.empty() ? "" : ",\"body\":" + body) + "}";
  const int s = basis_api(q.data(), q.size());
  size_t n;
  char *a = kit_answer(&n);
  Antwort r{s, a ? std::string(a, n) : ""};
  free(a);
  return r;
}

const kit_json *lies(const Antwort &a) { return kit_json_read(a.body.data(), a.body.size()); }

// Ids und Prüfsummen kommen von Ablago; trotzdem nur harmlose Zeichen in Pfade und Anfragen lassen.
bool sichereId(const std::string &id) {
  if (id.empty() || id.size() > 64) return false;
  for (char c : id) if (!(isalnum((unsigned char)c) || c == '-')) return false;
  return true;
}

// Auswahlwert als Text (einfach oder erster einer Liste), wie auswahlText in Ablago.
std::string auswahl(const kit_json *j) {
  return kit_json_text(kit_json_kind_of(j) == KIT_JSON_LIST ? kit_json_first(j) : j, "");
}

// Einstellung „Nur Post aus diesen Kanälen“ → Kanal der Post (Feld kanal, siehe POST_KANAL in Ablago).
std::string kanalVon(const std::string &wahl) {
  if (wahl == "Eingangsordner") return "Ordner";
  if (wahl == "E-Mail-Postfach") return "E-Mail";
  return wahl; // Hochgeladen, Scan, Import, API, WebDAV
}

// Fehlt die Einstellung, gelten Scan, Eingangsordner und Hochgeladen; eine leere Liste heißt: alle Kanäle.
bool kanalErlaubt(const kit_json *einst, const std::string &kanal) {
  const kit_json *l = kit_json_get(einst, "kanaele");
  if (kit_json_kind_of(l) != KIT_JSON_LIST) {
    for (const char *k : KANAELE_VORGABE) if (kanalVon(k) == kanal) return true;
    return false;
  }
  if (!kit_json_first(l)) return true;
  for (const kit_json *e = kit_json_first(l); e; e = kit_json_next(e)) if (kanalVon(kit_json_text(e, "")) == kanal) return true;
  return false;
}

// PGM (P5, 8 Bit) aus der Antwort von Ablago: Kopf „P5 Breite Höhe 255“, ein Leerzeichen, dann die Bildpunkte.
bool pgm(const std::string &b, int &w, int &h, size_t &start) {
  size_t p = 0;
  auto wort = [&](std::string &aus) {
    while (p < b.size()) {
      if (b[p] == '#') { while (p < b.size() && b[p] != '\n') p++; continue; }
      if (!isspace((unsigned char)b[p])) break;
      p++;
    }
    aus.clear();
    while (p < b.size() && !isspace((unsigned char)b[p]) && aus.size() < 12) aus += b[p++];
  };
  std::string a, bw, bh, mx;
  wort(a); wort(bw); wort(bh); wort(mx);
  if (a != "P5" || mx != "255") return false;
  w = atoi(bw.c_str()); h = atoi(bh.c_str());
  if (w <= 0 || h <= 0 || w > 20000 || h > 20000) return false;
  start = p + 1;
  return b.size() >= start + (size_t)w * (size_t)h;
}

std::string liste(const std::vector<int> &l) {
  std::string s;
  for (int n : l) s += (s.empty() ? "" : ",") + zahl(n);
  return s;
}

std::string seitenText(const std::vector<int> &l) {
  std::string s;
  for (int n : l) s += (s.empty() ? "" : ", ") + zahl(n);
  return s;
}

int verarbeite(const kit_json *e) {
  if (feld(e, "art") != "dokument.hochgeladen") return 0;
  const kit_json *d = kit_json_get(e, "daten");
  const kit_json *einst = kit_json_get(e, "einstellungen");
  const std::string dok = feld(d, "dokument"), mappe = feld(d, "mappe"), mime = feld(d, "mime");
  if (!sichereId(dok) || !sichereId(mappe)) return 0;
  const bool istPdf = mime == "application/pdf";
  if (!istPdf && mime != "image/jpeg" && mime != "image/png") { ergebnis("kein PDF und kein Bild"); return 0; }

  // Nur neue, eingehende Post aus einem gewählten Kanal.
  Antwort m = api("GET", "/mappen/" + mappe);
  if (m.status == 404) { ergebnis("Mappe nicht lesbar"); return 0; }
  if (m.status != 200) return kit_fail(1, "Mappe lesen: HTTP %d", m.status);
  const kit_json *md = lies(m);
  const kit_json *mp = kit_json_get(md, "mappe");
  Antwort t = api("GET", "/typen");
  if (t.status != 200) return kit_fail(1, "Mappentypen lesen: HTTP %d", t.status);
  bool istPost = false;
  for (const kit_json *typ = kit_json_first(lies(t)); typ; typ = kit_json_next(typ))
    if (feld(typ, "id") == feld(mp, "typId") && feld(typ, "system") == "post") istPost = true;
  if (!istPost) { ergebnis("keine Post"); return 0; }
  const kit_json *w = kit_json_get(mp, "werte");
  if (auswahl(kit_json_get(w, "stand")) != "Neu") { ergebnis("Post ist nicht mehr neu"); return 0; }
  if (auswahl(kit_json_get(w, "richtung")) == "Ausgehend") { ergebnis("ausgehende Post"); return 0; }
  const std::string kanal = auswahl(kit_json_get(w, "kanal"));
  if (!kanalErlaubt(einst, kanal)) { ergebnis("Kanal „" + kanal + "“ nicht gewählt"); return 0; }
  std::string sha;
  for (const kit_json *x = kit_json_first(kit_json_get(md, "dokumente")); x; x = kit_json_next(x)) if (feld(x, "id") == dok) sha = feld(x, "sha256");
  if (!sichereId(sha)) { ergebnis("Dokument nicht mehr in der Post"); return 0; }

  int anzahl = 1;
  if (istPdf) {
    Antwort si = api("GET", "/dokumente/" + dok + "/seiten");
    if (si.status != 200) {
      kit_log(KIT_ERROR, "Seiten lesen: HTTP %d %.200s", si.status, si.body.c_str());
      return si.status == 422 ? 0 : 1;
    }
    anzahl = (int)kit_json_number(kit_json_get(lies(si), "anzahl"), 0);
  }
  const int maxSeiten = (int)std::max(1.0, std::min(400.0, kit_json_number(kit_json_get(einst, "max_seiten"), 100)));
  if (anzahl < 1) { ergebnis("keine Seiten"); return 0; }
  if (anzahl > maxSeiten) {
    kit_log(KIT_WARNING, "Dokument %s hat %d Seiten – mehr als eingestellt (%d), nicht geprüft", dok.c_str(), anzahl, maxSeiten);
    ergebnis(zahl(anzahl) + " Seiten – mehr als eingestellt, nicht geprüft");
    return 0;
  }

  const std::string stufeText = auswahl(kit_json_get(einst, "empfindlichkeit"));
  const ls_stufe stufe = ls_stufe_von(stufeText.empty() ? "vorsichtig" : stufeText.c_str());
  std::vector<int> leer;
  for (int nr = 1; nr <= anzahl; nr++) {
    Antwort bild = api("GET", "/dokumente/" + dok + "/seiten/" + zahl(nr) + "/scan?dpi=" + zahl(DPI));
    if (bild.status != 200) return kit_fail(3, "Seite %d: HTTP %d %.200s", nr, bild.status, bild.body.c_str());
    int bw, bh; size_t start;
    if (!pgm(bild.body, bw, bh, start)) return kit_fail(3, "Seite %d: kein Graustufenbild", nr);
    const uint8_t *px = reinterpret_cast<const uint8_t *>(bild.body.data()) + start;
    ls_befund b;
    // Bilder (JPEG, PNG) kommen in Originalgröße – die Auflösung schätzt die Erkennung dann selbst.
    const int r = ls_pruefe(px, bw, bh, bw, istPdf ? DPI : 0, stufe, &b);
    if (r < 0) return kit_fail(3, "Seite %d: nicht genug Speicher", nr);
    kit_log(KIT_DEBUG, "Seite %d: %s (Tinte %.1f mm², größter Fleck %.1f mm, %d Flecken, %d Löcher, %d Rand, %d Staub, Papier %d)",
            nr, r ? "leer" : "Inhalt", b.tinte_mm2, b.groesste_mm, b.flecken, b.loecher, b.rand, b.staub, b.papier);
    if (r == 1) leer.push_back(nr);
  }

  // Nur markieren, wenn es etwas zu markieren gibt – sonst bleibt die Post, wie sie ist.
  if (leer.empty()) { ergebnis("keine leere Seite (" + zahl(anzahl) + (anzahl == 1 ? " Seite)" : " Seiten)")); return 0; }
  Antwort r = api("PUT", "/dokumente/" + dok + "/leerseiten", "{\"sha256\":\"" + sha + "\",\"seiten\":[" + liste(leer) + "]}");
  if (r.status == 409) { ergebnis("Datei hat sich inzwischen geändert – nicht markiert"); return 0; }
  if (r.status != 200) return kit_fail(4, "Markieren: HTTP %d %.300s", r.status, r.body.c_str());
  const std::string meldung = zahl((long)leer.size()) + " von " + zahl(anzahl) + " Seiten leer (" + seitenText(leer) + ")";
  kit_log(KIT_INFO, "Dokument %s: %s", dok.c_str(), meldung.c_str());
  ergebnis(meldung);
  return 0;
}

}  // namespace

KIT_EVENT(json, n) { return verarbeite(kit_json_read(json, n)); }

// Trennblatt als Paket für das DMS (dms-registry #16): Sammelscan per Barcode in mehrere Posts teilen.
//
// Ablauf: Ereignis „Dokument hochgeladen“ in einer neuen Post → Seiten als Graustufenbild über die API holen →
// Code-128-Barcodes suchen (code/barcode.c) → an jedem Trennblatt teilen (POST /dokumente/{id}/seiten mit
// teile: je Teil eine neue Post, die Ausgangspost ist danach erledigt). Trennblätter und ihre leeren Rückseiten
// fallen weg (leer wie beim Paket Leerseiten, gemeinsam/leerseite/leerseite.h). Ein Aufkleber „DMS-ASN:<nummer>“ auf einer Seite setzt die Archivnummer des jeweiligen Teils.
// Anlagen (dms-registry #152, Ablago #998): Ein Anlagen-Trennblatt (zweiter Barcode) beginnt eine Anlage zum Hauptdokument
// davor (anlagen im selben Aufruf, Recht dms:anlagen). Am Anfang eines Dokuments gilt es als normales Trennblatt; die Post
// bekommt dann einen Hinweis (dms:hinweise). Post aus dem E-Mail-Postfach teilt das Paket nie (Ablago #999).
// Ausprobieren (dms-registry #232): Mit probe: true liest das Paket nur die Probedatei und sagt, wie es teilen würde.
// Kein Netz, kein Dateisystem.
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "barcode.h"
#include "json.h"
#include "leerseite.h"

#define DMS(name) __attribute__((import_module("dms"), import_name(#name)))
extern "C" {
DMS(api) int32_t dms_api(const char *json, int32_t len);
DMS(antwort_laenge) int32_t dms_antwort_laenge(void);
DMS(antwort_lesen) int32_t dms_antwort_lesen(char *ziel, int32_t max);
DMS(log) int32_t dms_log(int32_t stufe, const char *text, int32_t len);
DMS(ergebnis) int32_t dms_ergebnis(const char *text, int32_t len);
}

namespace {

enum Stufe { DEBUG = 0, INFO = 1, WARNUNG = 2, FEHLER = 3 };
const char *const ASN_PRAEFIX = "DMS-ASN:";
const char *const STANDARD_TRENNEN = "ABLAGO-TRENNEN";
const char *const STANDARD_ANLAGE = "ABLAGO-ANLAGE";
const char *const HINWEIS_SCHLUESSEL = "anlage_am_anfang";
const char *const HINWEIS_ANFANG = "Anlagen-Trennblatt am Anfang – als neues Dokument behandelt";

void log(int stufe, const std::string &t) { dms_log(stufe, t.data(), (int32_t)t.size()); }
void ergebnis(const std::string &t) { dms_ergebnis(t.data(), (int32_t)t.size()); }
std::string zahl(long n) { return std::to_string(n); }

std::string antwort() {
  std::string a((size_t)dms_antwort_laenge(), '\0');
  if (!a.empty()) dms_antwort_lesen(a.data(), (int32_t)a.size());
  return a;
}

struct Antwort { int status; std::string body; };

Antwort api(const std::string &methode, const std::string &pfad, const std::string &body = "") {
  std::string q = "{\"methode\":" + jsonText(methode) + ",\"pfad\":" + jsonText(pfad) + (body.empty() ? "" : ",\"body\":" + body) + "}";
  int s = dms_api(q.data(), (int32_t)q.size());
  return {s, antwort()};
}

Json lies(const Antwort &a) { return JsonLeser::lies(a.body.data(), a.body.size()); }

// Ids kommen vom DMS; trotzdem nur harmlose Zeichen in Pfade lassen.
bool sichereId(const std::string &id) {
  if (id.empty() || id.size() > 64) return false;
  for (char c : id) if (!(isalnum((unsigned char)c) || c == '-')) return false;
  return true;
}

// Auswahlwert als Text (einfach oder erster einer Liste), wie auswahlText im DMS.
std::string auswahl(const Json &j) {
  if (j.art == Json::LISTE) return j.l.empty() ? "" : j.l[0].text();
  return j.text();
}

std::string ohneRand(const std::string &s) {
  size_t a = s.find_first_not_of(" \t\r\n"), e = s.find_last_not_of(" \t\r\n");
  return a == std::string::npos ? "" : s.substr(a, e - a + 1);
}

std::string grossOhneRand(const std::string &s) {
  std::string g = ohneRand(s);
  for (char &c : g) c = (char)toupper((unsigned char)c);
  return g;
}

// Einstellung „Nur Post aus diesen Kanälen“ → Kanal der Post (Feld kanal, siehe POST_KANAL im DMS).
std::string kanalVon(const std::string &wahl) {
  if (wahl == "Eingangsordner") return "Ordner";
  if (wahl == "E-Mail-Postfach") return "E-Mail"; // aus älteren Einstellungen; geteilt wird E-Mail nie
  return wahl; // Hochgeladen, Scan, Import, API, WebDAV
}

bool kanalErlaubt(const Json &einst, const std::string &kanal) {
  const Json &l = einst["kanaele"];
  if (l.art != Json::LISTE || l.l.empty()) return true;
  for (const Json &e : l.l) if (kanalVon(e.text()) == kanal) return true;
  return false;
}

// PGM (P5, 8 Bit) aus der Antwort des DMS: Kopf „P5 Breite Höhe 255“, ein Leerzeichen, dann die Bildpunkte.
bool pgm(const std::string &b, int &w, int &h, size_t &start) {
  size_t p = 0;
  auto feld = [&](std::string &aus) {
    while (p < b.size()) {
      if (b[p] == '#') { while (p < b.size() && b[p] != '\n') p++; continue; }
      if (!isspace((unsigned char)b[p])) break;
      p++;
    }
    aus.clear();
    while (p < b.size() && !isspace((unsigned char)b[p]) && aus.size() < 12) aus += b[p++];
  };
  std::string a, bw, bh, mx;
  feld(a); feld(bw); feld(bh); feld(mx);
  if (a != "P5" || mx != "255") return false;
  w = atoi(bw.c_str()); h = atoi(bh.c_str());
  if (w <= 0 || h <= 0 || w > 20000 || h > 20000) return false;
  start = p + 1;
  return b.size() >= start + (size_t)w * (size_t)h;
}

struct Seite {
  int nr = 0;
  bool trenn = false;  // normales Trennblatt: neues Dokument
  bool anlage = false; // Anlagen-Trennblatt: neue Anlage zum Hauptdokument davor
  bool leer = false;
  std::string asn;
};

// Ein Stück eines Teils: das Hauptdokument (erstes) oder eine Anlage.
struct Abschnitt {
  std::vector<int> seiten;
  bool inhalt = false; // hat mindestens eine Seite, die kein Trennblatt ist
};

struct Teil {
  std::vector<Abschnitt> abschnitte = std::vector<Abschnitt>(1); // [0] Hauptdokument, dahinter Anlage 1, 2, …
  std::string asn;
  bool anlageAmAnfang = false; // begann mit einem Anlagen-Trennblatt – wie ein normales behandelt
  bool inhalt() const { return abschnitte[0].inhalt; }
  size_t seitenzahl() const { size_t n = 0; for (const Abschnitt &a : abschnitte) n += a.seiten.size(); return n; }
};

// Die Seiten auf Teile und Anlagen verteilen. Ein Trennblatt beginnt einen neuen Teil, ein Anlagen-Trennblatt eine neue
// Anlage – ohne Hauptdokument davor (am Anfang oder direkt nach einem Trennblatt) zählt es wie ein Trennblatt.
// behalten = jedes Trennblatt bleibt die erste Seite seines Abschnitts.
std::vector<Teil> verteile(const std::vector<Seite> &seiten, bool behalten, bool rueckseite) {
  std::vector<Teil> teile(1);
  bool rueckseitePruefen = false;
  for (const Seite &s : seiten) {
    if (s.trenn || s.anlage) {
      if (s.anlage && teile.back().inhalt()) {
        if (teile.back().abschnitte.back().inhalt) teile.back().abschnitte.emplace_back(); // sonst: leere Anlage davor fällt weg
      } else {
        if (teile.back().inhalt()) teile.emplace_back();
        if (s.anlage) teile.back().anlageAmAnfang = true;
      }
      Teil &t = teile.back();
      if (behalten) t.abschnitte.back().seiten.push_back(s.nr);
      if (!s.asn.empty() && t.asn.empty()) t.asn = s.asn; // Aufkleber auf dem Trennblatt: gilt für den nächsten Brief
      rueckseitePruefen = rueckseite && !behalten;
      continue;
    }
    if (rueckseitePruefen && s.leer) { rueckseitePruefen = false; continue; }
    rueckseitePruefen = false;
    Teil &t = teile.back();
    t.abschnitte.back().seiten.push_back(s.nr);
    t.abschnitte.back().inhalt = true;
    if (!s.asn.empty() && t.asn.empty()) t.asn = s.asn;
  }
  // Anlagen ohne eigene Seiten (Anlagen-Trennblatt ohne Seiten dahinter) fallen weg; ein behaltenes Trennblatt
  // bleibt beim Abschnitt davor.
  for (Teil &t : teile)
    for (size_t i = t.abschnitte.size() - 1; i > 0; i--)
      if (!t.abschnitte[i].inhalt) {
        std::vector<int> &davor = t.abschnitte[i - 1].seiten;
        davor.insert(davor.end(), t.abschnitte[i].seiten.begin(), t.abschnitte[i].seiten.end());
        t.abschnitte.erase(t.abschnitte.begin() + (long)i);
      }
  // Am Ende nur noch Trennblätter (behalten): an den letzten Brief hängen; ganz ohne Seiten: weglassen.
  if (teile.size() > 1 && !teile.back().inhalt()) {
    Teil rest = teile.back();
    teile.pop_back();
    std::vector<int> &davor = teile.back().abschnitte.back().seiten;
    davor.insert(davor.end(), rest.abschnitte[0].seiten.begin(), rest.abschnitte[0].seiten.end());
  }
  return teile;
}

std::string mehrzahl(size_t n, const char *eins, const char *viele) { return zahl((long)n) + " " + (n == 1 ? eins : viele); }

// Archivnummer setzen; 409 (Nummer schon vergeben) und andere Fehler nur ins Protokoll – das Teilen ist schon geschehen.
// Hinweis an der Post (dms:hinweise): nur Text, Fehler nur ins Protokoll.
void setzeHinweis(const std::string &mappe, const std::string &text) {
  if (!sichereId(mappe)) return;
  Antwort a = api("PUT", "/mappen/" + mappe + "/hinweise/" + HINWEIS_SCHLUESSEL, "{\"text\":" + jsonText(text) + "}");
  if (a.status != 200) log(WARNUNG, "Hinweis an Post " + mappe + " nicht gesetzt (HTTP " + zahl(a.status) + "): " + a.body.substr(0, 200));
}

bool setzeAsn(const std::string &dok, const std::string &asn) {
  if (!sichereId(dok)) return false;
  Antwort a = api("PUT", "/dokumente/" + dok + "/archivnummer", "{\"archivnummer\":" + jsonText(asn) + "}");
  if (a.status == 200) { log(INFO, "Archivnummer " + asn + " an Dokument " + dok); return true; }
  log(WARNUNG, "Archivnummer " + asn + " nicht gesetzt (HTTP " + zahl(a.status) + "): " + a.body.substr(0, 200));
  return false;
}

// Alle Seiten eines Scans mit ihren Barcodes, dazu die Einstellungen, nach denen geteilt wird.
struct Scan {
  std::vector<Seite> seiten;
  int trennblaetter = 0, anlagenblaetter = 0;
  bool behalten = false, rueckseite = true;
  std::string ohneAnlagen; // warum ohne Anlagen geteilt wird (Barcodes in den Einstellungen passen nicht)
};

// Seiten holen und Barcodes suchen; -1 = weiter, sonst fertig mit diesem Rückgabewert (Grund steht im Ergebnis).
int liesScan(const std::string &dok, const Json &einst, Scan &aus) {
  Antwort si = api("GET", "/dokumente/" + dok + "/seiten");
  if (si.status != 200) { log(FEHLER, "Seiten lesen: HTTP " + zahl(si.status) + " " + si.body.substr(0, 200)); return si.status == 422 ? 0 : 1; }
  const int anzahl = (int)lies(si)["anzahl"].zahl(0);
  const int maxSeiten = (int)std::max(1.0, std::min(200.0, einst["max_seiten"].zahl(60)));
  if (anzahl < 1) { ergebnis("keine Seiten"); return 0; }
  if (anzahl > maxSeiten) {
    log(WARNUNG, "Dokument " + dok + " hat " + zahl(anzahl) + " Seiten – mehr als eingestellt (" + zahl(maxSeiten) + "), nicht geprüft");
    ergebnis(zahl(anzahl) + " Seiten – mehr als eingestellt, nicht geprüft");
    return 0;
  }

  const std::string code = grossOhneRand(einst["barcode"].text(STANDARD_TRENNEN));
  std::string anlageCode = grossOhneRand(einst["barcode_anlage"].text(STANDARD_ANLAGE));
  // Ablago prüft beim Speichern das Muster (kein „DMS-ASN:“ vorn); dass beide verschieden sind, prüft das Paket hier.
  if (code.empty() || code.rfind(ASN_PRAEFIX, 0) == 0) {
    log(FEHLER, "Barcode auf dem Trennblatt „" + code + "“ ist leer oder beginnt mit " + ASN_PRAEFIX + " – bitte in den Einstellungen ändern");
    ergebnis("Barcode auf dem Trennblatt ungültig – nicht geteilt");
    return 0;
  }
  std::string &ohneAnlagen = aus.ohneAnlagen;
  if (anlageCode.rfind(ASN_PRAEFIX, 0) == 0) ohneAnlagen = "Barcode für Anlagen beginnt mit " + std::string(ASN_PRAEFIX);
  else if (anlageCode == code) ohneAnlagen = "Barcode für Anlagen ist derselbe wie auf dem Trennblatt";
  if (!ohneAnlagen.empty()) {
    log(WARNUNG, ohneAnlagen + " – ohne Anlagen geteilt, bitte in den Einstellungen ändern");
    anlageCode.clear();
  }
  aus.behalten = einst["behalten"].wahr(false);
  aus.rueckseite = einst["rueckseite"].wahr(true);
  const bool mitAsn = einst["archivnummer"].wahr(true);
  const int dpi = (int)std::max(150.0, std::min(400.0, einst["dpi"].zahl(300)));
  const int schritt = std::max(2, dpi / 60); // etwa alle 0,4 mm eine Abtastlinie

  std::vector<Seite> &seiten = aus.seiten;
  for (int nr = 1; nr <= anzahl; nr++) {
    Antwort bild = api("GET", "/dokumente/" + dok + "/seiten/" + zahl(nr) + "/scan?dpi=" + zahl(dpi));
    if (bild.status != 200) { log(FEHLER, "Seite " + zahl(nr) + ": HTTP " + zahl(bild.status) + " " + bild.body.substr(0, 200)); return 3; }
    int bw, bh; size_t start;
    if (!pgm(bild.body, bw, bh, start)) { log(FEHLER, "Seite " + zahl(nr) + ": kein Graustufenbild"); return 3; }
    const uint8_t *px = reinterpret_cast<const uint8_t *>(bild.body.data()) + start;
    bc_fund funde[BC_FUNDE_MAX];
    int n = bc_suche(px, bw, bh, bw, schritt, funde, BC_FUNDE_MAX);
    Seite s;
    s.nr = nr;
    std::string gesehen;
    for (int i = 0; i < n; i++) {
      std::string text = funde[i].text, gross = grossOhneRand(text);
      gesehen += (gesehen.empty() ? "" : ", ") + text;
      if (gross == code) s.trenn = true;
      else if (!anlageCode.empty() && gross == anlageCode) s.anlage = true;
      else if (mitAsn && s.asn.empty() && gross.rfind(ASN_PRAEFIX, 0) == 0)
        s.asn = ohneRand(ohneRand(text).substr(strlen(ASN_PRAEFIX))); // Aufkleber: „DMS-ASN:<nummer>“
    }
    // Leere Rückseite nur direkt nach einem Trennblatt prüfen (beidseitiger Scan) – mit derselben Erkennung wie das
    // Paket Leerseiten (gemeinsam/leerseite/), Stufe „vorsichtig“: Bleistift, Stempel und Durchscheinendes bleiben.
    if (s.trenn) s.anlage = false; // beide auf einer Seite: das Trennblatt zählt
    if (!s.trenn && !s.anlage && !seiten.empty() && (seiten.back().trenn || seiten.back().anlage)) s.leer = ls_pruefe(px, bw, bh, bw, dpi, LS_VORSICHTIG, nullptr) == 1;
    if (s.trenn) aus.trennblaetter++;
    if (s.anlage) aus.anlagenblaetter++;
    if (n) log(DEBUG, "Seite " + zahl(nr) + ": " + gesehen);
    seiten.push_back(s);
  }
  return -1;
}

std::string blaetterText(const Scan &s) {
  std::string t = s.trennblaetter ? mehrzahl((size_t)s.trennblaetter, "Trennblatt", "Trennblätter") : "";
  if (s.anlagenblaetter) t += (t.empty() ? "" : ", ") + mehrzahl((size_t)s.anlagenblaetter, "Anlagen-Trennblatt", "Anlagen-Trennblätter");
  return t;
}

/* ---------- Ausprobieren (dms-registry #232, Ablago #1004) ---------- */

// „Seite 3“ bzw. „Seiten 3–5, 7“ (aufsteigend, wie im Scan).
std::string seitenText(const std::vector<int> &l) {
  std::string t;
  for (size_t i = 0; i < l.size();) {
    size_t j = i;
    while (j + 1 < l.size() && l[j + 1] == l[j] + 1) j++;
    t += (t.empty() ? "" : ", ") + zahl(l[i]) + (j > i ? "–" + zahl(l[j]) : "");
    i = j + 1;
  }
  return (l.size() == 1 ? "Seite " : "Seiten ") + t;
}

// Probemodus: Seiten lesen wie sonst und sagen, wie geteilt würde – ohne Post, ohne zu schreiben.
int probiere(const Json &e) {
  const std::string dok = e["daten"]["dokument"].text();
  if (!sichereId(dok)) return 0;
  Scan scan;
  if (int c = liesScan(dok, e["einstellungen"], scan); c >= 0) return c;

  std::vector<Teil> teile;
  size_t anlagen = 0;
  bool amAnfang = false;
  std::vector<bool> bleibt(scan.seiten.size() + 1, false);
  for (const Teil &t : verteile(scan.seiten, scan.behalten, scan.rueckseite)) {
    if (!t.seitenzahl()) continue;
    teile.push_back(t);
    anlagen += t.abschnitte.size() - 1;
    amAnfang = amAnfang || t.anlageAmAnfang;
    for (const Abschnitt &a : t.abschnitte) for (int nr : a.seiten) bleibt[(size_t)nr] = true;
  }
  const bool blaetter = scan.trennblaetter + scan.anlagenblaetter > 0;
  const bool geteilt = blaetter && (teile.size() > 1 || anlagen > 0);

  std::vector<std::string> zeilen;
  if (!blaetter) zeilen.push_back("Kein Trennblatt erkannt – der Scan bliebe, wie er ist.");
  else if (!geteilt) zeilen.push_back(blaetterText(scan) + " erkannt, aber nur ein Brief – der Scan bliebe, wie er ist.");
  else {
    zeilen.push_back(blaetterText(scan) + " erkannt. Daraus " + (teile.size() == 1 ? "würde eine neue Post" : "würden " + zahl((long)teile.size()) + " Posts") + ":");
    for (size_t i = 0; i < teile.size(); i++) {
      std::string z = "Post " + zahl((long)i + 1) + ": " + seitenText(teile[i].abschnitte[0].seiten);
      for (size_t j = 1; j < teile[i].abschnitte.size(); j++) z += "; Anlage " + zahl((long)j) + ": " + seitenText(teile[i].abschnitte[j].seiten);
      if (!teile[i].asn.empty()) z += "; Archivnummer " + teile[i].asn;
      zeilen.push_back(z);
    }
  }
  if (!geteilt) for (const Teil &t : teile) if (!t.asn.empty()) { zeilen.push_back("Archivnummer " + t.asn + " käme an das Dokument."); break; }
  if (amAnfang) zeilen.push_back(HINWEIS_ANFANG);
  if (!scan.ohneAnlagen.empty()) zeilen.push_back(scan.ohneAnlagen + " – ohne Anlagen geteilt.");

  std::string l, sl;
  for (const std::string &z : zeilen) l += (l.empty() ? "" : ",") + jsonText(z);
  for (const Seite &s : scan.seiten) {
    std::string t;
    if (s.trenn) t = "Trennblatt";
    else if (s.anlage) t = "Anlagen-Trennblatt";
    if (!s.asn.empty()) t += (t.empty() ? "" : ", ") + std::string("Archivnummer-Aufkleber ") + s.asn;
    if (geteilt && !bleibt[(size_t)s.nr]) t += t.empty() ? "leere Rückseite – fällt weg" : " – fällt weg";
    if (!t.empty()) sl += (sl.empty() ? "" : ",") + ("{\"seite\":" + zahl(s.nr)) + ",\"text\":" + jsonText(t) + "}";
  }
  ergebnis("{\"zeilen\":[" + l + "],\"seiten\":[" + sl + "]}");
  return 0;
}

int verarbeite(const Json &e) {
  if (e["art"].text() != "dokument.hochgeladen") return 0;
  if (e["probe"].wahr()) return probiere(e);
  const Json &d = e["daten"];
  const Json &einst = e["einstellungen"];
  const std::string dok = d["dokument"].text(), mappe = d["mappe"].text();
  if (!sichereId(dok) || !sichereId(mappe)) return 0;
  if (d["mime"].text() != "application/pdf") { ergebnis("kein PDF"); return 0; }

  // Nur neue, eingehende Post mit genau diesem einen Dokument (ein Sammelscan).
  Antwort m = api("GET", "/mappen/" + mappe);
  if (m.status == 404) { ergebnis("Mappe nicht lesbar"); return 0; }
  if (m.status != 200) { log(FEHLER, "Mappe lesen: HTTP " + zahl(m.status)); return 1; }
  Json md = lies(m);
  const Json &mp = md["mappe"];
  Antwort t = api("GET", "/typen");
  if (t.status != 200) { log(FEHLER, "Mappentypen lesen: HTTP " + zahl(t.status)); return 1; }
  bool istPost = false;
  for (const Json &typ : lies(t).l) if (typ["id"].text() == mp["typId"].text() && typ["system"].text() == "post") istPost = true;
  if (!istPost) { ergebnis("keine Post"); return 0; }
  const Json &w = mp["werte"];
  if (auswahl(w["stand"]) != "Neu") { ergebnis("Post ist nicht mehr neu"); return 0; }
  if (auswahl(w["richtung"]) == "Ausgehend") { ergebnis("ausgehende Post"); return 0; }
  const std::string kanal = auswahl(w["kanal"]);
  if (kanal == "E-Mail") { ergebnis("Post aus dem E-Mail-Postfach – eine E-Mail bleibt eine Post"); return 0; }
  if (!kanalErlaubt(einst, kanal)) { ergebnis("Kanal „" + kanal + "“ nicht gewählt"); return 0; }
  const Json &doks = md["dokumente"];
  bool dabei = false;
  for (const Json &x : doks.l) if (x["id"].text() == dok) dabei = true;
  if (!dabei) { ergebnis("Dokument nicht mehr in der Post"); return 0; }
  if (doks.l.size() != 1) { ergebnis("Post hat " + zahl((long)doks.l.size()) + " Dokumente – geteilt wird nur ein einzelner Sammelscan"); return 0; }

  Scan scan;
  if (int c = liesScan(dok, einst, scan); c >= 0) return c;
  const std::string &ohneAnlagen = scan.ohneAnlagen;
  const int trennblaetter = scan.trennblaetter, anlagenblaetter = scan.anlagenblaetter;

  std::vector<Teil> teile = verteile(scan.seiten, scan.behalten, scan.rueckseite);
  std::vector<Teil> mitInhalt;
  size_t anlagen = 0;
  bool amAnfang = false;
  for (const Teil &x : teile)
    if (x.seitenzahl()) {
      mitInhalt.push_back(x);
      anlagen += x.abschnitte.size() - 1;
      amAnfang = amAnfang || x.anlageAmAnfang;
    }
  size_t asnGesetzt = 0;
  const std::string blaetter = blaetterText(scan);

  if (trennblaetter + anlagenblaetter == 0 || (mitInhalt.size() < 2 && anlagen == 0)) {
    // Nichts zu teilen; eine Archivnummer gilt dann für das ganze Dokument.
    std::string asn;
    for (const Teil &x : teile) if (asn.empty()) asn = x.asn;
    if (!asn.empty() && setzeAsn(dok, asn)) asnGesetzt++;
    if (amAnfang) setzeHinweis(mappe, HINWEIS_ANFANG);
    std::string meldung = trennblaetter + anlagenblaetter ? blaetter + " gefunden, aber nur ein Brief – nicht geteilt" : "kein Trennblatt";
    if (amAnfang) meldung += "; " + std::string(HINWEIS_ANFANG);
    if (asnGesetzt) meldung += ", Archivnummer " + asn;
    if (!ohneAnlagen.empty()) meldung += "; " + ohneAnlagen;
    ergebnis(meldung);
    return 0;
  }

  // Teilen: seiten = alle verbleibenden Seiten in Reihenfolge, teile = Positionen, an denen ein neuer Teil beginnt,
  // anlagen = Positionen, an denen eine Anlage zum Hauptdokument davor beginnt (nie am Anfang eines Teils).
  std::string sl, tl, al;
  size_t pos = 0;
  for (size_t i = 0; i < mitInhalt.size(); i++)
    for (size_t j = 0; j < mitInhalt[i].abschnitte.size(); j++) {
      if (j) al += (al.empty() ? "" : ",") + zahl((long)pos);
      else if (i) tl += (tl.empty() ? "" : ",") + zahl((long)pos);
      for (int nr : mitInhalt[i].abschnitte[j].seiten) { sl += (sl.empty() ? "" : ",") + std::string("{\"nr\":") + zahl(nr) + "}"; pos++; }
    }
  Antwort r = api("POST", "/dokumente/" + dok + "/seiten", "{\"seiten\":[" + sl + "],\"teile\":[" + tl + "]" + (al.empty() ? "" : ",\"anlagen\":[" + al + "]") + "}");
  if (r.status != 201) { log(FEHLER, "Teilen: HTTP " + zahl(r.status) + " " + r.body.substr(0, 300)); return 4; }
  Json erg = lies(r);
  // dokumente: je Teil das Hauptdokument, dahinter seine Anlagen (anlageZu gesetzt).
  std::vector<std::string> haupt;
  for (const Json &x : erg["dokumente"].l) if (x["anlageZu"].text().empty()) haupt.push_back(x["id"].text());
  for (size_t i = 0; i < mitInhalt.size() && i < haupt.size(); i++)
    if (!mitInhalt[i].asn.empty() && setzeAsn(haupt[i], mitInhalt[i].asn)) asnGesetzt++;
  const Json &neuePosten = erg["posten"];
  for (size_t i = 0; i < mitInhalt.size() && i < neuePosten.l.size(); i++)
    if (mitInhalt[i].anlageAmAnfang) setzeHinweis(neuePosten.l[i]["id"].text(), HINWEIS_ANFANG);

  size_t posten = neuePosten.l.size() ? neuePosten.l.size() : mitInhalt.size();
  std::string meldung = (posten == 1 ? std::string("neue Post") : "in " + mehrzahl(posten, "Post", "Posts") + " geteilt") + " (" + blaetter + ")";
  if (anlagen) meldung += ", " + mehrzahl(anlagen, "Anlage", "Anlagen");
  if (asnGesetzt) meldung += ", " + mehrzahl(asnGesetzt, "Archivnummer", "Archivnummern");
  if (amAnfang) meldung += "; " + std::string(HINWEIS_ANFANG);
  if (!ohneAnlagen.empty()) meldung += "; " + ohneAnlagen;
  log(INFO, "Dokument " + dok + ": " + meldung);
  ergebnis(meldung);
  return 0;
}

char *eingang = nullptr;

}  // namespace

extern "C" {

__attribute__((export_name("dms_puffer"))) char *dms_puffer(int32_t n) {
  free(eingang);
  eingang = static_cast<char *>(malloc((size_t)n + 1));
  if (eingang) eingang[n] = 0;
  return eingang;
}

__attribute__((export_name("dms_ereignis"))) int32_t dms_ereignis(char *json, int32_t n) {
  return verarbeite(JsonLeser::lies(json, (size_t)n));
}

}

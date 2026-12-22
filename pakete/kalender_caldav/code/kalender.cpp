/*
 * Kalender (CalDAV) (DMS-Paket-ABI 1, dms-registry #361, Konzept DMS #2144): schreibt Fristen, Erinnerungen und Aufgaben
 * aus Ablago in den eigenen Kalender jeder Person – Nextcloud, iCloud, mailbox.org, Posteo, Radicale, Baïkal.
 *
 * Das Paket läuft nur **für eine Person** (Einstellungen je Benutzer, DMS #2163): mit ihren Zugangsdaten, Netz nur zu
 * ihrer Kalender-Adresse, und es liest Termine nur mit ihren Rechten (GET /termine, DMS #2165). Ohne Titel gehen nur Art,
 * Datum und ein Link zu Ablago in den Kalender; Titel und Mappennamen nur, wenn die Person es einschaltet.
 *
 * Auftrag kalender.abgleich { benutzer, grund } (DMS #2166) – ohne Gedächtnis, beliebig oft wiederholbar:
 *   1. Kalender finden: die eingetragene Adresse, wenn sie ein Kalender ist; sonst Discovery (current-user-principal →
 *      calendar-home-set) und dort der Kalender „Ablago“ – fehlt er, legt ihn das Paket an (MKCALENDAR), wo erlaubt.
 *   2. Soll: GET /termine von heute − 30 bis heute + 365 Tage. Je Termin ein ganztägiges VEVENT; UID = „ablago-“ + Hash
 *      (Person, Art, Mappe, Feld bzw. Erinnerung, Datum), Dateiname = UID + Kurz-Hash des Inhalts + „.ics“.
 *   3. Ist: PROPFIND Depth 1 – nur Namen, die mit „ablago-“ beginnen, zählen; fremde Einträge liest und löscht es nie.
 *   4. Fehlt ein Soll-Name: alte Datei derselben UID löschen, dann PUT mit If-None-Match: *. Steht ein „ablago-“-Name da,
 *      der nicht im Soll ist: DELETE.
 *   5. Antwort {"stand": {"ok", "text", "ruhen"}}: steht in Mein Konto. „ruhen“ (Anmeldung abgelehnt, kein Zugriff,
 *      Kalender nicht gefunden, Speicher voll): keine Abgleiche mehr, bis die Person ihre Einstellungen speichert.
 *      Netzfehler und 5xx: Rückgabe 1 – Ablago wiederholt nach seiner Regel.
 *
 * Auftrag kalender.aufraeumen { benutzer, grund }: alle „ablago-“-Einträge im Kalender löschen (ohne Ablage zu lesen).
 * Aktion pruefen: Kalender finden bzw. anlegen und sagen, wie viele Einträge von Ablago darin stehen.
 *
 * Lange Läufe verteilt das Paket auf mehrere Aufrufe ({"weiter": …}); da jeder Lauf von vorn vergleicht, reicht das.
 */
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <map>
#include <set>
#include <string>
#include <vector>
#include "json.h"

#define DMS(name) __attribute__((import_module("dms"), import_name(#name)))
DMS(api) int32_t dms_api(const char *json, int32_t len);
DMS(netz) int32_t dms_netz(const char *json, int32_t len, const char *body, int32_t blen);
DMS(antwort_laenge) int32_t dms_antwort_laenge(void);
DMS(antwort_lesen) int32_t dms_antwort_lesen(char *ziel, int32_t max);
DMS(log) int32_t dms_log(int32_t stufe, const char *text, int32_t len);
DMS(ergebnis) int32_t dms_ergebnis(const char *text, int32_t len);

static const char *PRAEFIX = "ablago-";
static const size_t UID_LAENGE = 7 + 32;
static const int VORHER_TAGE = 30;
static const int NACHHER_TAGE = 365;
/** Nach so viel Zeit je Aufruf eine Fortsetzung (Ereignisse dürfen 120 s). */
static const double BUDGET_EREIGNIS_MS = 50000;

static void log(int stufe, const std::string &t) { dms_log(stufe, t.data(), (int32_t)t.size()); }
static void ergebnis(const std::string &t) { dms_ergebnis(t.data(), (int32_t)t.size()); }
static std::string antwort() {
  std::string t((size_t)dms_antwort_laenge(), '\0');
  if (!t.empty()) dms_antwort_lesen(&t[0], (int32_t)t.size());
  return t;
}
static double jetztMs() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000.0 + t.tv_nsec / 1e6; }
static std::string zahl(long long n) { char b[32]; snprintf(b, sizeof b, "%lld", n); return b; }
static std::string kurz(const std::string &t, size_t n) { return t.size() <= n ? t : t.substr(0, n) + " …"; }
static bool beginnt(const std::string &s, const char *p) { return s.compare(0, strlen(p), p) == 0; }
static bool endet(const std::string &s, const char *e) { size_t n = strlen(e); return s.size() >= n && s.compare(s.size() - n, n, e) == 0; }

/* ---------- SHA-256 (für UID und Dateinamen) ---------- */

static std::string sha256(const std::string &text) {
  static const uint32_t K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
  uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
  std::string m = text;
  uint64_t bits = (uint64_t)text.size() * 8;
  m += (char)0x80;
  while (m.size() % 64 != 56) m += (char)0;
  for (int i = 7; i >= 0; i--) m += (char)(bits >> (8 * i));
  auto r = [](uint32_t x, int k) { return (x >> k) | (x << (32 - k)); };
  for (size_t o = 0; o < m.size(); o += 64) {
    const uint8_t *p = (const uint8_t *)m.data() + o;
    uint32_t w[64];
    for (int i = 0; i < 16; i++) w[i] = (uint32_t)p[4 * i] << 24 | (uint32_t)p[4 * i + 1] << 16 | (uint32_t)p[4 * i + 2] << 8 | p[4 * i + 3];
    for (int i = 16; i < 64; i++) w[i] = w[i - 16] + (r(w[i - 15], 7) ^ r(w[i - 15], 18) ^ (w[i - 15] >> 3)) + w[i - 7] + (r(w[i - 2], 17) ^ r(w[i - 2], 19) ^ (w[i - 2] >> 10));
    uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], hh = h[7];
    for (int i = 0; i < 64; i++) {
      uint32_t t1 = hh + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i];
      uint32_t t2 = (r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
      hh = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
  }
  std::string s; char x[9];
  for (int i = 0; i < 8; i++) { snprintf(x, sizeof x, "%08x", h[i]); s += x; }
  return s;
}

/* ---------- Datum (Tage seit 1970-01-01, proleptisch gregorianisch) ---------- */

static long tageAus(int y, int m, int d) {
  y -= m <= 2;
  long era = (y >= 0 ? y : y - 399) / 400;
  unsigned yoe = (unsigned)(y - era * 400);
  unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + (long)doe - 719468;
}
static void datumAus(long z, int &y, int &m, int &d) {
  z += 719468;
  long era = (z >= 0 ? z : z - 146096) / 146097;
  unsigned doe = (unsigned)(z - era * 146097);
  unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
  unsigned mp = (5 * doy + 2) / 153;
  d = (int)(doy - (153 * mp + 2) / 5 + 1);
  m = (int)(mp < 10 ? mp + 3 : mp - 9);
  y = (int)(yoe + era * 400 + (m <= 2));
}
/** „JJJJ-MM-TT“ → Tage; -1 bei ungültigem Datum. */
static long liesDatum(const std::string &s) {
  int y, m, d;
  if (s.size() < 10 || sscanf(s.c_str(), "%4d-%2d-%2d", &y, &m, &d) != 3 || m < 1 || m > 12 || d < 1 || d > 31) return -1;
  return tageAus(y, m, d);
}
static std::string datumText(long z, bool ics) {
  int y, m, d; datumAus(z, y, m, d);
  char b[16]; snprintf(b, sizeof b, ics ? "%04d%02d%02d" : "%04d-%02d-%02d", y, m, d);
  return b;
}
static long heute() { timespec t; clock_gettime(CLOCK_REALTIME, &t); return (long)(t.tv_sec / 86400); }

/* ---------- Person, Zugang, Texte ---------- */

struct Person {
  std::string id, ablago, adresse, ursprung, nutzer, kennwort;
  bool titel = false, en = false;
  std::string fehler;
  const char *tx(const char *de, const char *eng) const { return en ? eng : de; }
};

static std::string base64(const std::string &s) {
  static const char *a = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  std::string r; size_t i = 0;
  for (; i + 2 < s.size(); i += 3) {
    uint32_t n = (uint8_t)s[i] << 16 | (uint8_t)s[i + 1] << 8 | (uint8_t)s[i + 2];
    r += a[n >> 18 & 63]; r += a[n >> 12 & 63]; r += a[n >> 6 & 63]; r += a[n & 63];
  }
  if (i + 1 == s.size()) { uint32_t n = (uint8_t)s[i] << 16; r += a[n >> 18 & 63]; r += a[n >> 12 & 63]; r += "=="; }
  else if (i + 2 == s.size()) { uint32_t n = (uint8_t)s[i] << 16 | (uint8_t)s[i + 1] << 8; r += a[n >> 18 & 63]; r += a[n >> 12 & 63]; r += a[n >> 6 & 63]; r += '='; }
  return r;
}

static Person liesPerson(const Json &e) {
  Person p;
  const Json &s = e["einstellungen"], &b = e["benutzer"];
  p.id = b["id"].text();
  p.en = beginnt(b["sprache"].text(), "en");
  p.ablago = b["ablago"].text();
  while (!p.ablago.empty() && p.ablago.back() == '/') p.ablago.pop_back();
  p.adresse = s["adresse"].text();
  p.nutzer = s["benutzer"].text();
  p.kennwort = s["kennwort"].text();
  p.titel = s["titel"].wahr(false);
  if (!beginnt(p.adresse, "https://")) {
    p.fehler = p.tx("Die Adresse des Kalenders muss mit https:// beginnen (Mein Konto → Schnittstellen → Kalender).",
                    "The calendar address must start with https:// (My account → Connections → Calendar).");
    return p;
  }
  size_t ende = p.adresse.find('/', 8);
  p.ursprung = ende == std::string::npos ? p.adresse : p.adresse.substr(0, ende);
  if (ende == std::string::npos) p.adresse += '/';
  if (p.id.empty()) p.fehler = "Aufruf ohne Benutzer.";
  return p;
}

/* ---------- Netz ---------- */

struct Antwort { int status; std::string text; };
typedef std::vector<std::pair<std::string, std::string>> Kopf;

static Antwort netz(const Person &p, const char *methode, const std::string &url, const Kopf &kopf, const std::string &body = "") {
  std::string k = "{\"authorization\":" + jsonText("Basic " + base64(p.nutzer + ":" + p.kennwort));
  for (auto &x : kopf) k += "," + jsonText(x.first) + ":" + jsonText(x.second);
  std::string q = "{\"methode\":" + jsonText(methode) + ",\"url\":" + jsonText(url) + ",\"kopf\":" + k + "}}";
  int s = dms_netz(q.data(), (int32_t)q.size(), body.empty() ? nullptr : body.data(), (int32_t)body.size());
  return { s, antwort() };
}
static bool ok(int s) { return s >= 200 && s < 300; }

/** Was schiefging. ruhen: erst nach neuen Einstellungen weiter; wiederholen: später noch einmal (Ablago). */
struct Problem { std::string text; bool ruhen = false; bool wiederholen = false; bool da = false; int status = 0; };
static Problem problem(const Person &p, const std::string &was, const Antwort &a) {
  Problem r; r.da = true; r.status = a.status;
  std::string s = zahl(a.status);
  if (a.status == -2) { r.text = p.tx("Die Adresse des Kalenders ist nicht erlaubt (nur https, im Heimnetz nur mit Freigabe der Verwaltung).", "The calendar address is not allowed (https only; in the home network only if the administrator allows it)."); r.ruhen = true; }
  else if (a.status < 0) { r.text = std::string(p.tx("Der Kalender ist nicht erreichbar (", "The calendar cannot be reached (")) + kurz(a.text, 120) + ")."; r.wiederholen = true; }
  else if (a.status == 401) { r.text = p.tx("Anmeldung abgelehnt – Benutzername und App-Kennwort prüfen.", "Login rejected – check user name and app password."); r.ruhen = true; }
  else if (a.status == 403) { r.text = std::string(p.tx("Kein Zugriff auf den Kalender (", "No access to the calendar (")) + was + ", HTTP 403)."; r.ruhen = true; }
  else if (a.status == 404 || a.status == 410) { r.text = p.tx("Kalender nicht gefunden – Adresse prüfen.", "Calendar not found – check the address."); r.ruhen = true; }
  else if (a.status == 507) { r.text = p.tx("Der Speicher beim Kalender-Anbieter ist voll.", "The storage at the calendar provider is full."); r.ruhen = true; }
  else { r.text = std::string(p.tx("Der Kalender antwortet mit HTTP ", "The calendar answers with HTTP ")) + s + " (" + was + ")."; r.wiederholen = a.status >= 500 || a.status == 408 || a.status == 429 || a.status == 423; }
  return r;
}

/* ---------- XML (nur so viel, wie CalDAV-Antworten brauchen) ---------- */

/** Inhalt aller Elemente mit diesem lokalen Namen (gleich welches Präfix); leer bei <x/>. */
static std::vector<std::string> elemente(const std::string &xml, const char *lokal, bool *gefunden = nullptr) {
  std::vector<std::string> r;
  size_t i = 0;
  if (gefunden) *gefunden = false;
  while ((i = xml.find('<', i)) != std::string::npos) {
    size_t e = xml.find_first_of(" \t\r\n/>", i + 1);
    if (e == std::string::npos) break;
    std::string name = xml.substr(i + 1, e - i - 1);
    size_t dp = name.rfind(':');
    std::string lok = dp == std::string::npos ? name : name.substr(dp + 1);
    size_t zu = xml.find('>', e);
    if (zu == std::string::npos) break;
    if (name.empty() || name[0] == '/' || name[0] == '?' || name[0] == '!' || lok != lokal) { i = zu + 1; continue; }
    if (gefunden) *gefunden = true;
    if (xml[zu - 1] == '/') { r.push_back(""); i = zu + 1; continue; }
    std::string ende = "</" + name + ">";
    size_t z = xml.find(ende, zu + 1);
    if (z == std::string::npos) break;
    r.push_back(xml.substr(zu + 1, z - zu - 1));
    i = z + ende.size();
  }
  return r;
}
static std::string erstes(const std::string &xml, const char *lokal) {
  auto v = elemente(xml, lokal);
  return v.empty() ? "" : v[0];
}
static bool hat(const std::string &xml, const char *lokal) { bool g; elemente(xml, lokal, &g); return g; }
static std::string entitaeten(std::string s) {
  static const char *a[][2] = {{"&amp;", "&"}, {"&lt;", "<"}, {"&gt;", ">"}, {"&quot;", "\""}, {"&apos;", "'"}};
  for (auto &x : a) for (size_t i; (i = s.find(x[0])) != std::string::npos;) s.replace(i, strlen(x[0]), x[1]);
  size_t a0 = s.find_first_not_of(" \t\r\n"), b0 = s.find_last_not_of(" \t\r\n");
  return a0 == std::string::npos ? "" : s.substr(a0, b0 - a0 + 1);
}
static std::string dekodiere(const std::string &s) {
  std::string r;
  for (size_t i = 0; i < s.size(); i++) {
    if (s[i] == '%' && i + 2 < s.size() && isxdigit((unsigned char)s[i + 1]) && isxdigit((unsigned char)s[i + 2])) {
      r += (char)strtol(s.substr(i + 1, 2).c_str(), nullptr, 16); i += 2;
    } else r += s[i];
  }
  return r;
}
/** href aus einer Antwort als volle Adresse (beim selben Ursprung). */
static std::string absolut(const Person &p, const std::string &href) {
  std::string h = entitaeten(href);
  if (beginnt(h, "https://") || beginnt(h, "http://")) return h;
  if (beginnt(h, "/")) return p.ursprung + h;
  return h.empty() ? "" : p.adresse + h;
}
static std::string mitSchraegstrich(std::string s) { if (!s.empty() && s.back() != '/') s += '/'; return s; }
/** Letzter Teil des Pfads, entschlüsselt. */
static std::string letzterTeil(const std::string &href) {
  std::string h = entitaeten(href);
  while (!h.empty() && h.back() == '/') h.pop_back();
  return dekodiere(h.substr(h.rfind('/') + 1));
}

/* ---------- Kalender finden ---------- */

static const char *XML_KOPF = "<?xml version=\"1.0\" encoding=\"utf-8\"?>";

static Antwort propfind(const Person &p, const std::string &url, const char *tiefe, const std::string &props) {
  std::string body = std::string(XML_KOPF) + "<d:propfind xmlns:d=\"DAV:\" xmlns:c=\"urn:ietf:params:xml:ns:caldav\"><d:prop>" + props + "</d:prop></d:propfind>";
  return netz(p, "PROPFIND", url, {{"depth", tiefe}, {"content-type", "application/xml; charset=utf-8"}}, body);
}

/** Ist die Adresse selbst ein Kalender? a: die Antwort (für Fehler). */
static bool istKalender(const Person &p, const std::string &url, Antwort &a) {
  a = propfind(p, url, "0", "<d:resourcetype/>");
  if (a.status != 207) return false;
  return hat(erstes(a.text, "resourcetype"), "calendar");
}

/** Erste href im Element `lokal` (z. B. current-user-principal) einer PROPFIND-Antwort. */
static std::string hrefIn(const Person &p, const Antwort &a, const char *lokal) {
  if (a.status != 207) return "";
  return absolut(p, erstes(erstes(a.text, lokal), "href"));
}

/**
 * Kalender suchen: die Adresse selbst, sonst über Discovery der Kalender „Ablago“ (anlegen: mit MKCALENDAR, wenn er
 * fehlt). Leere Adresse ohne Problem: keiner da (nur beim Aufräumen ohne anlegen).
 */
static std::string finde(const Person &p, bool anlegen, Problem &pr) {
  Antwort a;
  if (istKalender(p, p.adresse, a)) return p.adresse;
  if (a.status == 401 || a.status == 403 || a.status == -2 || a.status < 0 || a.status >= 500) { pr = problem(p, "PROPFIND", a); return ""; }
  // Discovery (RFC 6764): erst an der Adresse selbst, dann an den üblichen Stellen.
  std::string principal;
  for (const std::string &u : {p.adresse, p.ursprung + "/.well-known/caldav", p.ursprung + "/remote.php/dav/", p.ursprung + "/"}) {
    a = propfind(p, u, "0", "<d:current-user-principal/>");
    if (a.status == 401) { pr = problem(p, "PROPFIND", a); return ""; }
    principal = hrefIn(p, a, "current-user-principal");
    if (!principal.empty()) break;
  }
  if (principal.empty()) { pr = problem(p, "Discovery", {404, ""}); return ""; }
  a = propfind(p, principal, "0", "<c:calendar-home-set/>");
  std::string home = mitSchraegstrich(hrefIn(p, a, "calendar-home-set"));
  if (home.empty()) { pr = problem(p, "calendar-home-set", a.status == 207 ? Antwort{404, ""} : a); return ""; }
  a = propfind(p, home, "1", "<d:resourcetype/><d:displayname/>");
  if (a.status != 207) { pr = problem(p, "PROPFIND", a); return ""; }
  for (auto &r : elemente(a.text, "response"))
    if (hat(erstes(r, "resourcetype"), "calendar") && entitaeten(erstes(r, "displayname")) == "Ablago") return mitSchraegstrich(absolut(p, erstes(r, "href")));
  if (!anlegen) return "";
  std::string neu = home + "ablago/";
  std::string body = std::string(XML_KOPF) +
    "<c:mkcalendar xmlns:d=\"DAV:\" xmlns:c=\"urn:ietf:params:xml:ns:caldav\"><d:set><d:prop><d:displayname>Ablago</d:displayname>"
    "<c:supported-calendar-component-set><c:comp name=\"VEVENT\"/></c:supported-calendar-component-set></d:prop></d:set></c:mkcalendar>";
  a = netz(p, "MKCALENDAR", neu, {{"content-type", "application/xml; charset=utf-8"}}, body);
  if (ok(a.status)) { log(1, "Kalender „Ablago“ angelegt"); return neu; }
  pr = problem(p, "MKCALENDAR", a);
  if (a.status == 403 || a.status == 405 || a.status == 501) {
    pr.text = p.tx("Der Anbieter lässt keinen neuen Kalender zu. Bitte dort einen Kalender „Ablago“ anlegen und seine Adresse eintragen.",
                   "The provider does not allow a new calendar. Please create a calendar called “Ablago” there and enter its address.");
    pr.ruhen = true; pr.wiederholen = false;
  }
  return "";
}

/** Namen der Einträge von Ablago in der Sammlung (PROPFIND Depth 1) – fremde zählen nicht. */
static bool eigeneEintraege(const Person &p, const std::string &url, std::set<std::string> &namen, Problem &pr) {
  Antwort a = propfind(p, url, "1", "<d:resourcetype/>");
  if (a.status != 207) { pr = problem(p, "PROPFIND", a); return false; }
  for (auto &r : elemente(a.text, "response")) {
    std::string n = letzterTeil(erstes(r, "href"));
    if (beginnt(n, PRAEFIX) && endet(n, ".ics") && n.size() > UID_LAENGE && n.find('/') == std::string::npos) namen.insert(n);
  }
  return true;
}

/* ---------- Soll: Termine aus Ablago als VEVENT ---------- */

struct Soll { std::string uid, datei, ics; };

/** Text für ICS (RFC 5545, 3.3.11). */
static std::string icsText(const std::string &s) {
  std::string r;
  for (char c : s) {
    if (c == '\\' || c == ';' || c == ',') { r += '\\'; r += c; }
    else if (c == '\n') r += "\\n";
    else if (c != '\r') r += c;
  }
  return r;
}
/** Zeile falten nach 75 Bytes, ohne UTF-8-Zeichen zu teilen. */
static std::string zeile(const std::string &z) {
  std::string r; size_t n = 0;
  for (size_t i = 0; i < z.size(); i++) {
    unsigned char c = (unsigned char)z[i];
    if (n >= 74 && (c & 0xc0) != 0x80) { r += "\r\n "; n = 1; }
    r += z[i]; n++;
  }
  return r + "\r\n";
}

static std::string artName(const Person &p, const std::string &art) {
  if (art == "erinnerung") return p.tx("Erinnerung", "Reminder");
  if (art == "aufgabe") return p.tx("Aufgabe", "Task");
  return p.tx("Frist", "Deadline");
}

static Soll baue(const Person &p, const Json &t, long tag, const std::string &schluessel) {
  Soll s;
  s.uid = PRAEFIX + sha256(schluessel).substr(0, 32);
  std::string titel = artName(p, t["art"].text());
  if (p.titel) {
    std::string mappe = t["mappeTitel"].text(), text = t["text"].text();
    if (!mappe.empty()) titel += ": " + mappe;
    if (!text.empty() && text != mappe) titel += (mappe.empty() ? ": " : " – ") + text;
  }
  std::string link = p.ablago.empty() || t["typId"].text().empty() ? "" : p.ablago + "/ablage/" + t["typId"].text() + "/" + t["mappeId"].text();
  std::string ics = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Ablago//Kalender CalDAV//DE\r\nCALSCALE:GREGORIAN\r\nBEGIN:VEVENT\r\n";
  ics += "UID:" + s.uid + "\r\n";
  ics += "DTSTAMP:" + datumText(tag, true) + "T000000Z\r\n";
  ics += "DTSTART;VALUE=DATE:" + datumText(tag, true) + "\r\n";
  ics += "DTEND;VALUE=DATE:" + datumText(tag + 1, true) + "\r\n";
  ics += zeile("SUMMARY:" + icsText(titel));
  ics += zeile("DESCRIPTION:" + icsText(link.empty() ? p.tx("Aus Ablago", "From Ablago") : std::string(p.tx("In Ablago öffnen: ", "Open in Ablago: ")) + link));
  if (!link.empty()) ics += zeile("URL:" + link);
  ics += "TRANSP:TRANSPARENT\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n";
  s.ics = ics;
  s.datei = s.uid + "-" + sha256(ics).substr(0, 8) + ".ics";
  return s;
}

/** GET /termine mit den Rechten der Person; Ablago lehnt ab (403) → endgültig, mit Text. */
static bool termine(const Person &p, std::vector<Soll> &soll, Problem &pr) {
  long h = heute();
  std::string q = "{\"methode\":\"GET\",\"pfad\":" + jsonText("/termine?von=" + datumText(h - VORHER_TAGE, false) + "&bis=" + datumText(h + NACHHER_TAGE, false)) + "}";
  int s = dms_api(q.data(), (int32_t)q.size());
  std::string t = antwort();
  if (s != 200) {
    pr.da = true;
    pr.text = std::string(p.tx("Ablago liefert die Termine nicht (HTTP ", "Ablago does not deliver the dates (HTTP ")) + zahl(s) + ").";
    pr.wiederholen = s >= 500 || s < 0;
    return false;
  }
  Json j = JsonLeser::lies(t.data(), t.size());
  std::map<std::string, int> schon;
  for (const Json &e : j["eintraege"].l) {
    long tag = liesDatum(e["datum"].text());
    if (tag < 0) continue;
    std::string k = p.id + "|" + e["art"].text() + "|" + e["mappeId"].text() + "|" + e["feldKey"].text() + "|" + e["erinnerungId"].text() + "|" + datumText(tag, false);
    int n = schon[k]++;
    soll.push_back(baue(p, e, tag, n ? k + "|" + zahl(n) : k));
  }
  return true;
}

/* ---------- Antworten ---------- */

static std::string standJson(bool gut, const std::string &text, bool ruhen) {
  return "{\"stand\":{\"ok\":" + std::string(gut ? "true" : "false") + ",\"text\":" + jsonText(text) + (ruhen ? ",\"ruhen\":true" : "") + "}}";
}
/** Problem melden: wiederholen → 1 (Ablago versucht es später); sonst Stand, ggf. mit ruhen. */
static int scheitere(const Problem &pr, bool aktion) {
  log(2, pr.text);
  if (aktion || pr.wiederholen) { ergebnis(pr.text); return 1; }
  ergebnis(standJson(false, pr.text, pr.ruhen));
  return 0;
}

/* ---------- Abgleich ---------- */

static int abgleichen(const Json &e) {
  double beginn = jetztMs();
  Person p = liesPerson(e);
  Problem pr;
  if (!p.fehler.empty()) { pr.da = true; pr.text = p.fehler; pr.ruhen = true; return scheitere(pr, false); }
  std::string url = finde(p, true, pr);
  if (url.empty()) return scheitere(pr, false);
  std::vector<Soll> soll;
  if (!termine(p, soll, pr)) return scheitere(pr, false);
  std::set<std::string> ist;
  if (!eigeneEintraege(p, url, ist, pr)) return scheitere(pr, false);
  std::set<std::string> sollDateien;
  std::map<std::string, std::vector<std::string>> istJeUid;
  for (auto &s : soll) sollDateien.insert(s.datei);
  for (auto &n : ist) istJeUid[n.substr(0, UID_LAENGE)].push_back(n);
  int neu = 0, weg = 0;
  auto loesche = [&](const std::string &n) -> bool {
    Antwort a = netz(p, "DELETE", url + n, {});
    if (!ok(a.status) && a.status != 404) { pr = problem(p, "DELETE", a); return false; }
    ist.erase(n); weg++;
    return true;
  };
  auto zeitUm = [&]() { return jetztMs() - beginn > BUDGET_EREIGNIS_MS; };
  for (auto &s : soll) {
    if (ist.count(s.datei)) continue;
    if (zeitUm()) { ergebnis("{\"weiter\":{\"neu\":" + zahl(neu) + "}}"); return 0; }
    // Derselbe Termin mit anderem Inhalt: erst die alte Datei weg – manche Anbieter lehnen eine UID doppelt ab.
    for (auto &alt : istJeUid[s.uid]) if (ist.count(alt) && !loesche(alt)) return scheitere(pr, false);
    Antwort a = netz(p, "PUT", url + s.datei, {{"content-type", "text/calendar; charset=utf-8"}, {"if-none-match", "*"}}, s.ics);
    if (a.status == 412) continue;  // schon da (Wiederholung)
    if (!ok(a.status)) { pr = problem(p, "PUT", a); return scheitere(pr, false); }
    neu++;
  }
  for (auto n : std::set<std::string>(ist)) {
    if (sollDateien.count(n)) continue;
    if (zeitUm()) { ergebnis("{\"weiter\":{\"neu\":" + zahl(neu) + "}}"); return 0; }
    if (!loesche(n)) return scheitere(pr, false);
  }
  std::string text = std::string(p.tx("Abgeglichen: ", "Synced: ")) + zahl((long long)soll.size()) + p.tx(" Einträge", " entries");
  if (neu || weg) text += " (" + zahl(neu) + p.tx(" neu, ", " new, ") + zahl(weg) + p.tx(" entfernt)", " removed)");
  text += ".";
  log(1, text);
  ergebnis(standJson(true, text, false));
  return 0;
}

/* ---------- Aufräumen ---------- */

static int aufraeumen(const Json &e) {
  double beginn = jetztMs();
  Person p = liesPerson(e);
  Problem pr;
  if (!p.fehler.empty()) { ergebnis(p.fehler); return 1; }
  std::string url = finde(p, false, pr);
  if (url.empty()) {
    // Kein Kalender (mehr) da: nichts aufzuräumen. Sonst später noch einmal.
    if (pr.da && pr.status != 404 && pr.status != 410) { log(2, pr.text); ergebnis(pr.text); return 1; }
    ergebnis(p.tx("Nichts aufzuräumen.", "Nothing to clean up."));
    return 0;
  }
  std::set<std::string> ist;
  if (!eigeneEintraege(p, url, ist, pr)) { log(2, pr.text); ergebnis(pr.text); return 1; }
  int weg = 0;
  for (auto &n : ist) {
    if (jetztMs() - beginn > BUDGET_EREIGNIS_MS) { ergebnis("{\"weiter\":{\"weg\":" + zahl(weg) + "}}"); return 0; }
    Antwort a = netz(p, "DELETE", url + n, {});
    if (!ok(a.status) && a.status != 404) { pr = problem(p, "DELETE", a); log(2, pr.text); ergebnis(pr.text); return 1; }
    weg++;
  }
  std::string text = std::string(p.tx("Aufgeräumt: ", "Cleaned up: ")) + zahl(weg) + p.tx(" Einträge entfernt.", " entries removed.");
  log(1, text);
  ergebnis(text);
  return 0;
}

/* ---------- Aktion: Verbindung prüfen ---------- */

static int pruefen(const Json &e) {
  Person p = liesPerson(e);
  Problem pr;
  if (!p.fehler.empty()) { ergebnis(p.fehler); return 1; }
  std::string url = finde(p, true, pr);
  if (url.empty()) return scheitere(pr, true);
  std::set<std::string> ist;
  if (!eigeneEintraege(p, url, ist, pr)) return scheitere(pr, true);
  std::string pfad = url.substr(p.ursprung.size());
  ergebnis(std::string(p.tx("Verbindung in Ordnung: Kalender ", "Connection works: calendar ")) + dekodiere(pfad) + ", " + zahl((long long)ist.size()) +
           p.tx(" Einträge von Ablago.", " entries from Ablago."));
  return 0;
}

/* ---------- Exporte ---------- */

static char *eingang = nullptr;

extern "C" __attribute__((export_name("dms_puffer"))) char *dms_puffer(int32_t n) {
  free(eingang);
  eingang = (char *)malloc((size_t)n + 1);
  if (eingang) eingang[n] = 0;
  return eingang;
}

extern "C" __attribute__((export_name("dms_ereignis"))) int32_t dms_ereignis(char *json, int32_t len) {
  Json e = JsonLeser::lies(json, (size_t)len);
  std::string art = e["art"].text();
  if (art == "kalender.abgleich") return abgleichen(e);
  if (art == "kalender.aufraeumen") return aufraeumen(e);
  return 0;
}

extern "C" __attribute__((export_name("dms_aktion"))) int32_t dms_aktion(char *json, int32_t len) {
  Json e = JsonLeser::lies(json, (size_t)len);
  std::string a = e["aktion"].text();
  if (a == "pruefen") return pruefen(e);
  log(2, "Unbekannte Aktion: " + kurz(a, 60));
  ergebnis("Unbekannte Aktion.");
  return 1;
}

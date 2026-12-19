/*
 * Sicherungsziel S3-kompatibel (DMS-Paket-ABI 1, DMS #585, dms-registry #71 Stufe 2): bringt jede Sicherung von
 * Ablago in einen Bucket eines S3-kompatiblen Speichers (eigener Server, NAS, Anbieter) und prüft dort mit der
 * Prüfsumme des Ziels, dass sie heil angekommen ist.
 *
 * Ereignis sicherung.fertig { name, datei, groesse, sha256, beginn, format, schlank, verschluesselung }
 *   1. „läuft“ melden
 *   2. die verschlüsselte Sicherung in Stücken lesen (GET /sicherungen/{name}/datei) und hochladen:
 *        bis zur Teilgröße   ein PutObject mit x-amz-checksum-sha256
 *        größer              Multipart Upload (CreateMultipartUpload mit SHA256, UploadPart je Teil mit
 *                            x-amz-checksum-sha256, ListParts für die ETags, CompleteMultipartUpload)
 *      Das Ziel prüft jeden Teil beim Ankommen gegen seine Prüfsumme und lehnt beschädigte ab.
 *   3. die schlanken Metadaten als <name>.json daneben legen (Wiederherstellung ohne vollständige .json)
 *   4. prüfen: GetObjectAttributes (Größe und SHA-256 des Ziels; bei Teilen die Prüfsumme über die Prüfsummen der
 *      Teile, „COMPOSITE“) gegen die selbst gerechnete. Kann das Ziel das nicht, liest das Paket zurück wie beim
 *      WebDAV-Paket (vollständig bzw. Stichproben) – und meldet ehrlich „hochgeladen“, wenn auch das nicht geht.
 *   5. Stand melden: als „extern“ in der Antwort auf jeden Aufruf (DMS #636) – das Paket schreibt im DMS nichts
 *
 * Aktion dms:sicherung-holen (DMS #976, dms-registry #370): Auftrag „auflisten“ (ListObjectsV2 im eigenen Präfix, mit
 * der <name>.json daneben) und „holen“ (GetObject mit Range, unverändert in Stücken zurück an Ablago,
 * PUT /sicherungen/{name}/holen) – siehe unten.
 *
 * Löschschutz: Das Paket löscht keine Objekte. Es braucht nur s3:PutObject, s3:ListMultipartUploadParts,
 * s3:GetObjectAttributes und s3:GetObject, zum Auflisten fürs Zurückholen s3:ListBucket (README: minimale Policy,
 * Object Lock, Lebensdauer-Regel).
 *
 * Signatur: AWS Signature Version 4, hier selbst gerechnet (SHA-256 und HMAC-SHA-256) – keine fremde Bibliothek.
 * Lange Arbeit verteilt das Paket auf mehrere Aufrufe ({"weiter": {…}}); eine Wiederholung setzt an der letzten
 * gespeicherten Stelle an. Nie liegt die ganze Sicherung im Speicher.
 */
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cctype>
#include <cstring>
#include <ctime>
#include <string>
#include <vector>
#include "json.h"

#define DMS(name) __attribute__((import_module("dms"), import_name(#name)))
DMS(api) int32_t dms_api(const char *json, int32_t len);
DMS(api_binaer) int32_t dms_api_binaer(const char *json, int32_t len, const char *body, int32_t blen);
DMS(netz) int32_t dms_netz(const char *json, int32_t len, const char *body, int32_t blen);
DMS(antwort_laenge) int32_t dms_antwort_laenge(void);
DMS(antwort_lesen) int32_t dms_antwort_lesen(char *ziel, int32_t max);
DMS(speicher_lesen) int32_t dms_speicher_lesen(const char *schluessel, int32_t len);
DMS(speicher_schreiben) int32_t dms_speicher_schreiben(const char *schluessel, int32_t len, const char *wert, int32_t wlen);
DMS(log) int32_t dms_log(int32_t stufe, const char *text, int32_t len);
DMS(ergebnis) int32_t dms_ergebnis(const char *text, int32_t len);

static const uint64_t MB = 1024ull * 1024ull;
/** So viel liest das DMS höchstens auf einmal (GET /sicherungen/{name}/datei). */
static const uint64_t STUECK = 8 * MB;
/** Nach so viel Zeit je Aufruf eine Fortsetzung (der Läufer erlaubt Standard 120 s). */
static const double BUDGET_MS = 50000;
static const int STICHPROBEN = 8;
static const uint64_t STICHPROBE = 1 * MB;
static const int VOLL_TAGE = 30;
/** S3 nimmt höchstens 10 000 Teile je Objekt. */
static const uint64_t TEILE_MAX = 10000;

static void log(int stufe, const std::string &t) { dms_log(stufe, t.data(), (int32_t)t.size()); }
static void ergebnis(const std::string &t) { dms_ergebnis(t.data(), (int32_t)t.size()); }
static std::string antwort() {
  std::string t((size_t)dms_antwort_laenge(), '\0');
  if (!t.empty()) dms_antwort_lesen(&t[0], (int32_t)t.size());
  return t;
}
static double jetztMs() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000.0 + t.tv_nsec / 1e6; }
static std::string zahl(uint64_t n) { char b[32]; snprintf(b, sizeof b, "%llu", (unsigned long long)n); return b; }
static std::string kurz(const std::string &t, size_t n) { return t.size() <= n ? t : t.substr(0, n) + " …"; }
static std::string mbText(uint64_t b) { char x[32]; snprintf(x, sizeof x, "%.1f MB", b / (double)MB); std::string s = x; for (auto &c : s) if (c == '.') c = ','; return s; }

static std::string speicherLesen(const std::string &k) {
  int n = dms_speicher_lesen(k.data(), (int32_t)k.size());
  return n < 0 ? "" : antwort();
}
static void speicherSchreiben(const std::string &k, const std::string &w) { dms_speicher_schreiben(k.data(), (int32_t)k.size(), w.data(), (int32_t)w.size()); }

/* ---------- SHA-256 und HMAC (Stand lässt sich zwischen Aufrufen speichern) ---------- */

struct Sha256 {
  uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
  uint64_t laenge = 0;
  uint8_t puffer[64];
  size_t n = 0;
  static uint32_t r(uint32_t x, int k) { return (x >> k) | (x << (32 - k)); }
  void block(const uint8_t *p) {
    static const uint32_t K[64] = {
      0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
      0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
      0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
      0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
      0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
      0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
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
  void update(const void *daten, size_t l) {
    const uint8_t *p = (const uint8_t *)daten;
    laenge += l;
    while (l) {
      if (!n && l >= 64) { block(p); p += 64; l -= 64; continue; }
      size_t k = std::min(l, 64 - n);
      memcpy(puffer + n, p, k); n += k; p += k; l -= k;
      if (n == 64) { block(puffer); n = 0; }
    }
  }
  void update(const std::string &s) { update(s.data(), s.size()); }
  /** Die 32 Bytes der Prüfsumme (der Stand selbst bleibt, es kann weitergehen). */
  std::string roh() const {
    Sha256 x = *this;
    uint64_t bits = x.laenge * 8;
    uint8_t eins = 0x80, null = 0;
    x.update(&eins, 1);
    while (x.n != 56) x.update(&null, 1);
    uint8_t l[8];
    for (int i = 0; i < 8; i++) l[i] = (uint8_t)(bits >> (56 - 8 * i));
    x.update(l, 8);
    std::string s(32, '\0');
    for (int i = 0; i < 8; i++) for (int j = 0; j < 4; j++) s[4 * i + j] = (char)(x.h[i] >> (24 - 8 * j));
    return s;
  }
  /** Stand als Text: 8 Wörter, Länge, Rest des Puffers (hex). */
  std::string stand() const {
    std::string s; char b[24];
    for (int i = 0; i < 8; i++) { snprintf(b, sizeof b, "%08x", h[i]); s += b; }
    snprintf(b, sizeof b, ":%llu:", (unsigned long long)laenge); s += b;
    for (size_t i = 0; i < n; i++) { snprintf(b, sizeof b, "%02x", puffer[i]); s += b; }
    return s;
  }
  bool ausStand(const std::string &s) {
    if (s.size() < 66) return false;
    for (int i = 0; i < 8; i++) h[i] = (uint32_t)strtoul(s.substr(8 * i, 8).c_str(), nullptr, 16);
    size_t a = s.find(':', 64), b = s.find(':', a + 1);
    if (a != 64 || b == std::string::npos) return false;
    laenge = strtoull(s.substr(a + 1, b - a - 1).c_str(), nullptr, 10);
    std::string rest = s.substr(b + 1);
    n = rest.size() / 2;
    if (n >= 64 || n != laenge % 64) return false;
    for (size_t i = 0; i < n; i++) puffer[i] = (uint8_t)strtoul(rest.substr(2 * i, 2).c_str(), nullptr, 16);
    return true;
  }
};
static std::string sha256(const void *p, size_t n) { Sha256 h; h.update(p, n); return h.roh(); }
static std::string sha256(const std::string &s) { return sha256(s.data(), s.size()); }
static std::string hmac(const std::string &schluessel, const std::string &text) {
  std::string k = schluessel.size() > 64 ? sha256(schluessel) : schluessel;
  k.resize(64, '\0');
  std::string innen(64, '\0'), aussen(64, '\0');
  for (int i = 0; i < 64; i++) { innen[i] = (char)(k[i] ^ 0x36); aussen[i] = (char)(k[i] ^ 0x5c); }
  return sha256(aussen + sha256(innen + text));
}
static std::string hex(const std::string &roh) {
  static const char *z = "0123456789abcdef";
  std::string s;
  for (unsigned char c : roh) { s += z[c >> 4]; s += z[c & 15]; }
  return s;
}
static std::string ausHex(const std::string &h) {
  std::string s;
  for (size_t i = 0; i + 1 < h.size(); i += 2) s += (char)strtoul(h.substr(i, 2).c_str(), nullptr, 16);
  return s;
}
static std::string base64(const std::string &s) {
  static const char *z = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  std::string r;
  size_t i = 0;
  for (; i + 2 < s.size(); i += 3) {
    uint32_t v = (uint8_t)s[i] << 16 | (uint8_t)s[i + 1] << 8 | (uint8_t)s[i + 2];
    r += z[v >> 18]; r += z[(v >> 12) & 63]; r += z[(v >> 6) & 63]; r += z[v & 63];
  }
  if (i + 1 == s.size()) { uint32_t v = (uint8_t)s[i] << 16; r += z[v >> 18]; r += z[(v >> 12) & 63]; r += "=="; }
  else if (i + 2 == s.size()) { uint32_t v = (uint8_t)s[i] << 16 | (uint8_t)s[i + 1] << 8; r += z[v >> 18]; r += z[(v >> 12) & 63]; r += z[(v >> 6) & 63]; r += '='; }
  return r;
}

static std::string ausBase64(const std::string &s) {
  static const std::string z = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  std::string r; uint32_t puffer = 0; int bits = 0;
  for (char c : s) {
    size_t i = z.find(c);
    if (i == std::string::npos) break;
    puffer = puffer << 6 | (uint32_t)i; bits += 6;
    if (bits >= 8) { bits -= 8; r += (char)(puffer >> bits & 0xff); }
  }
  return r;
}

/* ---------- Kleinigkeiten für URL und XML ---------- */

/** Ein Pfadteil oder Wert prozentkodiert nach RFC 3986 (wie SigV4 es verlangt). */
static std::string kodiere(const std::string &s) {
  std::string r; char b[4];
  for (unsigned char c : s) {
    if (isalnum(c) || c == '-' || c == '_' || c == '.' || c == '~') r += (char)c;
    else { snprintf(b, sizeof b, "%%%02X", c); r += b; }
  }
  return r;
}
/** Ordnerpfad „a/b c“ → „/a/b%20c“ (leer bleibt leer; „.“ und „..“ fallen weg). */
static std::string pfadKodiert(const std::string &p) {
  std::string r, teil;
  for (size_t i = 0; i <= p.size(); i++) {
    if (i == p.size() || p[i] == '/') { if (!teil.empty() && teil != "." && teil != "..") r += "/" + kodiere(teil); teil.clear(); }
    else teil += p[i];
  }
  return r;
}
static std::string entitaeten(const std::string &s) {
  std::string r;
  for (size_t i = 0; i < s.size(); i++) {
    if (s[i] != '&') { r += s[i]; continue; }
    size_t e = s.find(';', i);
    if (e == std::string::npos || e - i > 8) { r += s[i]; continue; }
    std::string n = s.substr(i + 1, e - i - 1);
    if (n == "quot" || n == "#34") r += '"';
    else if (n == "amp" || n == "#38") r += '&';
    else if (n == "lt" || n == "#60") r += '<';
    else if (n == "gt" || n == "#62") r += '>';
    else if (n == "apos" || n == "#39") r += '\'';
    else { r += s.substr(i, e - i + 1); }
    i = e;
  }
  return r;
}
/** Inhalt des ersten Elements <name>…</name> ab Stelle ab (ohne Namensraum-Präfix); leer, wenn es fehlt. */
static std::string element(const std::string &xml, const std::string &name, size_t ab = 0, size_t *ende = nullptr) {
  std::string auf = "<" + name + ">", zu = "</" + name + ">";
  size_t a = xml.find(auf, ab);
  if (a == std::string::npos) { if (ende) *ende = std::string::npos; return ""; }
  a += auf.size();
  size_t e = xml.find(zu, a);
  if (e == std::string::npos) { if (ende) *ende = std::string::npos; return ""; }
  if (ende) *ende = e + zu.size();
  return entitaeten(xml.substr(a, e - a));
}
static std::string xmlText(const std::string &s) {
  std::string r;
  for (char c : s) {
    if (c == '&') r += "&amp;"; else if (c == '<') r += "&lt;"; else if (c == '>') r += "&gt;"; else if (c == '"') r += "&quot;"; else r += c;
  }
  return r;
}

/* ---------- Einstellungen ---------- */

struct Ziel {
  std::string adresse;     // wie eingetragen, ohne / am Ende
  std::string ursprung;    // http(s)://host[:port] – Port nur, wenn er nicht der übliche ist
  std::string host;        // für die Signatur
  std::string basisPfad;   // kodierter Pfad bis zum Bucket (Pfad-Stil: …/bucket, Virtual Host: Pfad der Adresse)
  std::string bucket, praefix, zugang, geheim, region;
  bool virtuell = false;
  uint64_t teil = 8 * MB, vollBis = 2048 * MB;
  std::string fehler;

  std::string ordnerPfad() const { return basisPfad + pfadKodiert(praefix); }
  std::string objektPfad(const std::string &d) const { return ordnerPfad() + "/" + kodiere(d); }
  /** Ziel in Worten für das DMS (ohne Zugangsdaten). */
  std::string text() const { return "S3 " + ursprung + ordnerPfad(); }
};

static Ziel zielAus(const Json &e) {
  Ziel z;
  const Json &s = e["einstellungen"];
  z.adresse = s["adresse"].text();
  while (!z.adresse.empty() && (z.adresse.back() == '/' || z.adresse.back() == ' ')) z.adresse.pop_back();
  while (!z.adresse.empty() && z.adresse.front() == ' ') z.adresse.erase(0, 1);
  z.bucket = s["bucket"].text();
  z.praefix = s["praefix"].text("Ablago-Sicherung");
  z.zugang = s["zugang"].text();
  z.geheim = s["geheim"].text();
  z.region = s["region"].text();
  if (z.region.empty()) z.region = "us-east-1";
  z.virtuell = s["stil"].text("Pfad").find("Virtual") != std::string::npos;
  int t = (int)s["teil_mb"].zahl(8);
  z.teil = (uint64_t)(t < 5 ? 5 : t > 8 ? 8 : t) * MB;
  double v = s["voll_mb"].zahl(2048);
  z.vollBis = (uint64_t)(v < 0 ? 0 : v) * MB;
  // Adresse zerlegen: Schema, Host (klein, ohne üblichen Port), Pfad.
  size_t sp = z.adresse.find("://");
  std::string schema = sp == std::string::npos ? "" : z.adresse.substr(0, sp);
  for (auto &c : schema) c = (char)tolower((unsigned char)c);
  std::string rest = sp == std::string::npos ? "" : z.adresse.substr(sp + 3);
  size_t pp = rest.find('/');
  std::string hostPort = rest.substr(0, pp), pfad = pp == std::string::npos ? "" : rest.substr(pp);
  for (auto &c : hostPort) c = (char)tolower((unsigned char)c);
  if ((schema == "https" && hostPort.size() > 4 && hostPort.compare(hostPort.size() - 4, 4, ":443") == 0) ||
      (schema == "http" && hostPort.size() > 3 && hostPort.compare(hostPort.size() - 3, 3, ":80") == 0))
    hostPort = hostPort.substr(0, hostPort.rfind(':'));
  z.host = hostPort;
  z.ursprung = schema + "://" + hostPort;
  z.basisPfad = pfad + (z.virtuell ? "" : "/" + kodiere(z.bucket));
  const char *wo = " (Werkbank → Pakete → Sicherungsziel S3-kompatibel → Einstellungen).";
  if (z.adresse.empty()) z.fehler = std::string("Es ist kein Endpunkt eingetragen") + wo;
  else if ((schema != "https" && schema != "http") || hostPort.empty() || hostPort.find('@') != std::string::npos) z.fehler = "Der Endpunkt ist keine gültige Adresse (z. B. https://s3.example.org).";
  else if (z.bucket.empty()) z.fehler = std::string("Es ist kein Bucket eingetragen") + wo;
  else if (z.zugang.empty() || z.geheim.empty()) z.fehler = std::string("Access Key oder Secret Key fehlt") + wo;
  else if (z.virtuell && hostPort.compare(0, z.bucket.size() + 1, z.bucket + ".") != 0)
    z.fehler = "Beim Adressstil „Virtual Host“ steht der Bucket vorn im Endpunkt, z. B. https://" + z.bucket + ".s3.example.org – bitte den Endpunkt so eintragen oder „Pfad“ wählen.";
  return z;
}

/* ---------- Netz mit Signatur (AWS Signature Version 4) ---------- */

struct Antwort { int status; std::string text; };
typedef std::vector<std::pair<std::string, std::string>> Kopf;

static std::string amzZeit() {
  timespec t; clock_gettime(CLOCK_REALTIME, &t);
  time_t s = t.tv_sec; struct tm g; gmtime_r(&s, &g);
  char b[20]; strftime(b, sizeof b, "%Y%m%dT%H%M%SZ", &g);
  return b;
}

/**
 * Eine signierte Anfrage. pfad: kodiert, beginnt mit /; query: kodiert, nach Namen sortiert (z. B.
 * „partNumber=2&uploadId=…“), leer ohne. Körper-Prüfsumme roh (32 Bytes) – wird sonst gerechnet.
 */
static Antwort netz(const Ziel &z, const char *methode, const std::string &pfad, const std::string &query, Kopf kopf,
                    const char *body = nullptr, size_t blen = 0, const std::string &bodySha = "") {
  std::string datum = amzZeit(), tag = datum.substr(0, 8);
  std::string inhalt = hex(bodySha.size() == 32 ? bodySha : sha256(body ? body : "", blen));
  kopf.push_back({"host", z.host});
  kopf.push_back({"x-amz-date", datum});
  kopf.push_back({"x-amz-content-sha256", inhalt});
  for (auto &k : kopf) for (auto &c : k.first) c = (char)tolower((unsigned char)c);
  std::sort(kopf.begin(), kopf.end());
  std::string kanonKopf, namen;
  for (auto &k : kopf) { kanonKopf += k.first + ":" + k.second + "\n"; namen += (namen.empty() ? "" : ";") + k.first; }
  std::string kanon = std::string(methode) + "\n" + pfad + "\n" + query + "\n" + kanonKopf + "\n" + namen + "\n" + inhalt;
  std::string bereich = tag + "/" + z.region + "/s3/aws4_request";
  std::string zuSignieren = "AWS4-HMAC-SHA256\n" + datum + "\n" + bereich + "\n" + hex(sha256(kanon));
  std::string k = hmac(hmac(hmac(hmac("AWS4" + z.geheim, tag), z.region), "s3"), "aws4_request");
  std::string signatur = hex(hmac(k, zuSignieren));
  std::string j = "{\"authorization\":" + jsonText("AWS4-HMAC-SHA256 Credential=" + z.zugang + "/" + bereich + ", SignedHeaders=" + namen + ", Signature=" + signatur);
  for (auto &x : kopf) if (x.first != "host") j += "," + jsonText(x.first) + ":" + jsonText(x.second);
  j += "}";
  std::string url = z.ursprung + pfad + (query.empty() ? "" : "?" + query);
  std::string q = "{\"methode\":" + jsonText(methode) + ",\"url\":" + jsonText(url) + ",\"kopf\":" + j + "}";
  int s = dms_netz(q.data(), (int32_t)q.size(), body, (int32_t)blen);
  return { s, antwort() };
}
static bool ok(int s) { return s >= 200 && s < 300; }
/** S3 antwortet manchmal mit 200 und einem <Error> im Körper (z. B. CompleteMultipartUpload). */
static bool okXml(const Antwort &a) { return ok(a.status) && a.text.find("<Error>") == std::string::npos; }
static std::string fehlerCodeVon(const Antwort &a) { return element(a.text, "Code"); }

/** Grund in Worten; endgueltig: Eine Wiederholung hilft nicht (bis jemand etwas ändert). */
struct Problem { std::string grund; bool endgueltig = false; };
static Problem problem(const Ziel &z, const std::string &was, const Antwort &a) {
  std::string code = fehlerCodeVon(a), meldung = kurz(element(a.text, "Message"), 160);
  std::string http = "HTTP " + zahl((uint64_t)(a.status < 0 ? 0 : a.status)) + (code.empty() ? "" : " " + code);
  std::string wozu = " (" + was + ", " + http + ")";
  if (a.status == -2) return { "Der Endpunkt " + z.adresse + " ist nicht freigegeben – bitte die Einstellungen speichern und die Adresse bestätigen.", true };
  if (a.status < 0) return { "Das Ziel ist nicht erreichbar (" + kurz(a.text, 160) + ") – neuer Versuch folgt.", false };
  if (code == "InvalidAccessKeyId") return { "Den Access Key kennt das Ziel nicht" + wozu + " – bitte in den Einstellungen prüfen.", true };
  if (code == "SignatureDoesNotMatch") return { "Der Secret Key ist falsch – das Ziel erkennt die Unterschrift der Anfrage nicht an" + wozu + ".", true };
  if (code == "RequestTimeTooSkewed") return { "Die Uhr dieses Geräts weicht zu weit von der des Ziels ab" + wozu + " – bitte die Uhrzeit des Servers stellen (NTP).", true };
  if (code == "AuthorizationHeaderMalformed" || code == "IncorrectRegion" || code == "InvalidRegion") {
    std::string soll = element(a.text, "Region");
    return { "Die Region passt nicht" + (soll.empty() ? std::string("") : " – das Ziel erwartet „" + kurz(soll, 40) + "“") + wozu + ".", true };
  }
  if (code == "NoSuchBucket") return { "Den Bucket „" + z.bucket + "“ gibt es am Ziel nicht" + wozu + " – bitte Bucket, Endpunkt und Adressstil prüfen.", true };
  if (code == "AccessDenied" || code == "AllAccessDisabled" || a.status == 403) {
    if (code == "QuotaExceeded") return { "Der Speicher am Ziel ist voll – das Kontingent ist erreicht" + wozu + ".", true };
    return { "Zugriff verweigert – dem Schlüssel fehlt das Recht dafür" + wozu + ". Welche Rechte nötig sind, steht im README des Pakets.", true };
  }
  if (code == "QuotaExceeded" || code == "XMinioStorageFull" || code == "StorageFull" || code == "InsufficientStorage" || code == "NotEnoughSpace" || a.status == 507)
    return { "Der Speicher am Ziel ist voll" + wozu + ".", true };
  if (code == "PermanentRedirect" || code == "TemporaryRedirect" || code == "Redirect" || (a.status >= 300 && a.status < 400))
    return { "Das Ziel verweist auf eine andere Adresse" + wozu + " – Endpunkt, Region und Adressstil prüfen.", true };
  if (code == "BadDigest" || code == "XAmzContentSHA256Mismatch" || code == "XAmzContentChecksumMismatch" || code == "InvalidDigest")
    return { "Das Ziel meldet, dass die Daten beschädigt ankamen – die Prüfsumme passt nicht" + wozu + ". Neuer Versuch folgt.", false };
  if (code == "EntityTooSmall") return { "Das Ziel lehnt die Teilgröße ab" + wozu + " – es braucht größere Teile.", true };
  if (code == "EntityTooLarge" || a.status == 413) return { "Das Ziel lehnt die Größe ab" + wozu + " – eine kleinere Teilgröße einstellen.", true };
  if (code == "InvalidBucketName") return { "Der Name des Buckets ist ungültig" + wozu + ".", true };
  if (code == "NotImplemented" || a.status == 501) return { "Das Ziel kann das nicht" + wozu + ".", true };
  if (code == "SlowDown" || code == "ServiceUnavailable" || code == "InternalError" || a.status >= 500 || a.status == 429 || a.status == 408)
    return { "Das Ziel ist gerade überlastet oder gestört" + wozu + " – neuer Versuch folgt.", false };
  return { "Das Ziel lehnt ab" + wozu + (meldung.empty() ? std::string(".") : ": " + meldung), true };
}

/* ---------- DMS ---------- */

/** Ein Stück der lokalen, verschlüsselten Sicherung. */
static bool lokal(const std::string &name, uint64_t ab, uint64_t n, std::string &aus, std::string &fehler) {
  std::string q = "{\"methode\":\"GET\",\"pfad\":" + jsonText("/sicherungen/" + name + "/datei?versatz=" + zahl(ab) + "&laenge=" + zahl(n)) + "}";
  int s = dms_api(q.data(), (int32_t)q.size());
  aus = antwort();
  if (s != 200) { fehler = "Ablago liefert die Sicherung nicht (HTTP " + zahl((uint64_t)(s < 0 ? 0 : s)) + "): " + kurz(aus, 200); return false; }
  return true;
}

/**
 * Stand der Kopie für Ablago (DMS #636): Das Paket schreibt im DMS nichts – der zuletzt gemerkte Stand geht als
 * „extern“ mit der Antwort auf den Aufruf zurück (auch neben „weiter“); Ablago trägt ihn ein.
 */
static std::string stand;
static void melde(const std::string &status, const Ziel &z, const std::string &extra = "") {
  stand = "{\"status\":" + jsonText(status) + ",\"ziel\":" + jsonText(z.text()) + extra + "}";
}
static void antworte(const std::string &mehr = "") {
  ergebnis("{" + mehr + (mehr.empty() || stand.empty() ? "" : ",") + (stand.empty() ? "" : "\"extern\":" + stand) + "}");
}
/** Rückgabewert bei einem Fehler: 2 = endgültig (hier muss jemand handeln), 1 = vorübergehend. Ablago wiederholt beides. */
static int fehlerCode = 1;

/* ---------- Ablauf ---------- */

enum Phase { START = 0, HOCHLADEN = 1, ABSCHLUSS = 2, PRUEFEN = 3, FERTIG = 4 };
struct Stand {
  Phase phase = START;
  uint64_t versatz = 0;   // hochgeladen bzw. (beim Zurücklesen) gelesen bis hier
  int teil = 1;           // nächster Teil
  bool voll = false;      // beim Zurücklesen: vollständig statt Stichproben
  std::string upload;     // UploadId des Multipart Uploads
  std::string ganz;       // Stand der SHA-256 über die ganze Datei (beim Hochladen)
  std::string teile;      // Stand der SHA-256 über die Prüfsummen der Teile (COMPOSITE)
  std::string sha;        // Stand der Prüfsumme beim Zurücklesen
};
static std::string weiterText(const Stand &s, uint64_t groesse) {
  char f[64];
  snprintf(f, sizeof f, "%s %llu von %llu MB", s.phase == PRUEFEN ? "geprüft" : "hochgeladen", (unsigned long long)(s.versatz / MB), (unsigned long long)(groesse / MB));
  return "\"weiter\":{\"phase\":" + zahl(s.phase) + ",\"versatz\":" + zahl(s.versatz) + ",\"teil\":" + zahl((uint64_t)s.teil) + ",\"voll\":" + (s.voll ? "true" : "false") +
    ",\"upload\":" + jsonText(s.upload) + ",\"ganz\":" + jsonText(s.ganz) + ",\"teile\":" + jsonText(s.teile) + ",\"sha\":" + jsonText(s.sha) +
    ",\"fortschritt\":" + jsonText(f) + "}";
}

/** Tage seit 1970 aus JJJJ-MM-TT (für „letzte vollständige Prüfung“). */
static long tage(const std::string &iso) {
  if (iso.size() < 10) return 0;
  int j = atoi(iso.substr(0, 4).c_str()), m = atoi(iso.substr(5, 2).c_str()), d = atoi(iso.substr(8, 2).c_str());
  j -= m <= 2;
  long era = (j >= 0 ? j : j - 399) / 400;
  long yoe = j - era * 400, doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1, doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + doe - 719468;
}

struct Lauf {
  const Ziel &z;
  std::string name, datei, sha256, beginn;
  uint64_t groesse;
  Stand s;
  double start;
  bool zeitUm() const { return jetztMs() - start > BUDGET_MS; }
  bool inTeilen() const { return groesse > z.teil; }
  uint64_t anzahlTeile() const { return (groesse + z.teil - 1) / z.teil; }
};

/**
 * Fehler: Der Grund ist das Ergebnis, der Rückgabewert sagt endgültig (2, „fehlgeschlagen“) oder vorübergehend (1,
 * „läuft“ mit Grund) – Ablago trägt das ein und wiederholt. neuHochladen: Die Wiederholung beginnt von vorn.
 */
static int scheitere(Lauf &l, const Problem &p, bool neuHochladen = false) {
  if (neuHochladen) speicherSchreiben("neu", l.name);
  fehlerCode = p.endgueltig ? 2 : 1;
  log(p.endgueltig ? 3 : 2, l.name + ": " + p.grund);
  ergebnis(p.grund);
  return 1;
}

/** Multipart Upload anlegen (oder den gemerkten weiter benutzen). */
static int anlegen(Lauf &l) {
  const Ziel &z = l.z;
  // Gemerkt als „<name>\n<UploadId>“ unter einem festen Schlüssel – der Läufer stellt die Ereignisse eines Pakets der
  // Reihe nach zu, und der Speicher eines Pakets wächst so nicht mit jeder Sicherung.
  std::string gemerkt = speicherLesen("upload");
  if (gemerkt.size() > l.name.size() + 1 && gemerkt.compare(0, l.name.size() + 1, l.name + "\n") == 0) { l.s.upload = gemerkt.substr(l.name.size() + 1); return 0; }
  Antwort a = netz(z, "POST", z.objektPfad(l.datei), "uploads=", {{"content-type", "application/octet-stream"}, {"x-amz-checksum-algorithm", "SHA256"}});
  std::string id = element(a.text, "UploadId");
  if (!okXml(a) || id.empty()) return scheitere(l, okXml(a) ? Problem{ "Das Ziel nennt keine UploadId (Multipart Upload).", true } : problem(z, "Hochladen vorbereiten", a));
  l.s.upload = id;
  speicherSchreiben("upload", l.name + "\n" + id);
  return 0;
}

static int hochladen(Lauf &l) {
  const Ziel &z = l.z;
  std::string stueck, fehler;
  if (!l.inTeilen()) {
    // Am Stück: ein PutObject, das Ziel prüft gegen x-amz-checksum-sha256.
    if (!lokal(l.name, 0, l.groesse, stueck, fehler)) return scheitere(l, { fehler, false });
    if (stueck.size() != l.groesse) return scheitere(l, { "Ablago lieferte " + zahl(stueck.size()) + " statt " + zahl(l.groesse) + " Bytes.", false });
    std::string roh = sha256(stueck);
    if (hex(roh) != l.sha256) return scheitere(l, { "Die gelesene Sicherung passt nicht zu ihrer Prüfsumme – bitte die lokale Sicherung prüfen.", true });
    Antwort a = netz(z, "PUT", z.objektPfad(l.datei), "", {{"content-type", "application/octet-stream"}, {"x-amz-checksum-sha256", base64(roh)}}, stueck.data(), stueck.size(), roh);
    if (!okXml(a)) return scheitere(l, problem(z, "Hochladen", a));
    l.s.versatz = l.groesse;
    l.s.phase = ABSCHLUSS;
    return 0;
  }
  Sha256 ganz, teile;
  if (!l.s.ganz.empty() && !ganz.ausStand(l.s.ganz)) return scheitere(l, { "Der gespeicherte Stand ist beschädigt – das Paket lädt neu hoch.", false }, true);
  if (!l.s.teile.empty() && !teile.ausStand(l.s.teile)) return scheitere(l, { "Der gespeicherte Stand ist beschädigt – das Paket lädt neu hoch.", false }, true);
  while (l.s.versatz < l.groesse) {
    uint64_t n = std::min(z.teil, l.groesse - l.s.versatz);
    if (!lokal(l.name, l.s.versatz, n, stueck, fehler)) return scheitere(l, { fehler, false });
    if (stueck.size() != n) return scheitere(l, { "Ablago lieferte ein unvollständiges Stück.", false });
    std::string roh = sha256(stueck);
    Antwort a = netz(z, "PUT", z.objektPfad(l.datei), "partNumber=" + zahl((uint64_t)l.s.teil) + "&uploadId=" + kodiere(l.s.upload),
                     {{"x-amz-checksum-sha256", base64(roh)}}, stueck.data(), stueck.size(), roh);
    if (fehlerCodeVon(a) == "NoSuchUpload") return scheitere(l, { "Das Ziel kennt den begonnenen Upload nicht mehr – das Paket lädt die Sicherung beim nächsten Versuch neu hoch.", false }, true);
    if (!okXml(a)) return scheitere(l, problem(z, "Hochladen, Teil " + zahl((uint64_t)l.s.teil), a));
    ganz.update(stueck);
    teile.update(roh);
    l.s.versatz += n; l.s.teil++;
    l.s.ganz = ganz.stand(); l.s.teile = teile.stand();
    if (l.s.versatz < l.groesse && l.zeitUm()) return 2;
  }
  if (hex(ganz.roh()) != l.sha256) return scheitere(l, { "Die gelesene Sicherung passt nicht zu ihrer Prüfsumme – bitte die lokale Sicherung prüfen.", true }, true);
  l.s.phase = ABSCHLUSS;
  return 0;
}

/** Erwartete Prüfsumme des Ziels: base64 der SHA-256 (am Stück) bzw. über die Prüfsummen der Teile mit „-N“. */
static std::string erwartet(const Lauf &l) {
  if (!l.inTeilen()) return base64(ausHex(l.sha256));
  Sha256 t;
  if (!t.ausStand(l.s.teile)) return "";
  return base64(t.roh()) + "-" + zahl(l.anzahlTeile());
}

static int abschliessen(Lauf &l) {
  const Ziel &z = l.z;
  if (l.inTeilen()) {
    // ETags (und Prüfsummen) der Teile vom Ziel – ETags kommen nur im Kopf der Antwort, den das Paket nicht sieht.
    std::string xml = "<CompleteMultipartUpload xmlns=\"http://s3.amazonaws.com/doc/2006-03-01/\">";
    Sha256 server;
    uint64_t anzahl = 0, marke = 0;
    bool mitPruefsumme = true, schonFertig = false;
    for (int seite = 0; seite < 20; seite++) {
      Antwort a = netz(z, "GET", z.objektPfad(l.datei), "max-parts=1000&part-number-marker=" + zahl(marke) + "&uploadId=" + kodiere(l.s.upload), {});
      if (fehlerCodeVon(a) == "NoSuchUpload") { schonFertig = true; break; }
      if (!okXml(a)) return scheitere(l, problem(z, "Teile abfragen", a));
      size_t p = 0, ende;
      for (;;) {
        std::string teil = element(a.text, "Part", p, &ende);
        if (ende == std::string::npos) break;
        p = ende;
        uint64_t nr = strtoull(element(teil, "PartNumber").c_str(), nullptr, 10);
        if (nr != anzahl + 1) return scheitere(l, { "Am Ziel fehlt Teil " + zahl(anzahl + 1) + " – das Paket lädt die Sicherung beim nächsten Versuch neu hoch.", false }, true);
        std::string etag = element(teil, "ETag"), pruef = element(teil, "ChecksumSHA256");
        // Prüfsumme des Teils, so wie das Ziel sie kennt – für die Prüfsumme über alle Teile.
        if (pruef.empty()) mitPruefsumme = false;
        else server.update(ausBase64(pruef));
        xml += "<Part><PartNumber>" + zahl(nr) + "</PartNumber><ETag>" + xmlText(etag) + "</ETag>" + (pruef.empty() ? "" : "<ChecksumSHA256>" + xmlText(pruef) + "</ChecksumSHA256>") + "</Part>";
        anzahl = nr;
      }
      if (element(a.text, "IsTruncated") != "true") break;
      uint64_t naechste = strtoull(element(a.text, "NextPartNumberMarker").c_str(), nullptr, 10);
      if (naechste <= marke) break;
      marke = naechste;
    }
    if (!schonFertig) {
      if (anzahl != l.anzahlTeile()) return scheitere(l, { "Am Ziel liegen " + zahl(anzahl) + " statt " + zahl(l.anzahlTeile()) + " Teile – das Paket lädt die Sicherung beim nächsten Versuch neu hoch.", false }, true);
      if (mitPruefsumme && base64(server.roh()) + "-" + zahl(anzahl) != erwartet(l))
        return scheitere(l, { "Die Prüfsummen der Teile am Ziel weichen ab – das Paket lädt die Sicherung beim nächsten Versuch neu hoch.", false }, true);
      xml += "</CompleteMultipartUpload>";
      Antwort a = netz(z, "POST", z.objektPfad(l.datei), "uploadId=" + kodiere(l.s.upload), {{"content-type", "application/xml"}}, xml.data(), xml.size());
      std::string code = fehlerCodeVon(a);
      if (code == "InvalidPart" || code == "InvalidPartOrder") return scheitere(l, { "Das Ziel nimmt die Teile nicht an (" + code + ") – das Paket lädt die Sicherung beim nächsten Versuch neu hoch.", false }, true);
      if (code != "NoSuchUpload" && !okXml(a)) return scheitere(l, problem(z, "Zusammensetzen", a));
    }
    // NoSuchUpload: Ein früherer Versuch hat schon zusammengesetzt (Antwort verloren) – das Prüfen entscheidet.
    speicherSchreiben("upload", "");
  }
  // Schlanke Metadaten daneben: damit lässt sich die Kopie wiederherstellen.
  std::string q = "{\"methode\":\"GET\",\"pfad\":" + jsonText("/sicherungen/" + l.name) + "}";
  if (dms_api(q.data(), (int32_t)q.size()) != 200) return scheitere(l, { "Ablago liefert die Metadaten nicht: " + kurz(antwort(), 200), false });
  std::string metaText = antwort();
  Json m = JsonLeser::lies(metaText.data(), metaText.size());
  m.o.erase("name");
  std::string json = jsonSchreib(m) + "\n";
  std::string roh = sha256(json);
  Antwort a = netz(z, "PUT", z.objektPfad(l.name + ".json"), "", {{"content-type", "application/json"}, {"x-amz-checksum-sha256", base64(roh)}}, json.data(), json.size(), roh);
  if (!okXml(a)) return scheitere(l, problem(z, "Metadaten hochladen", a));
  l.s.phase = PRUEFEN; l.s.versatz = 0; l.s.sha.clear();
  return 0;
}

/** Bereich vom Ziel lesen (Range); false bei Fehler (Problem gesetzt). */
static bool zurueck(Lauf &l, uint64_t ab, uint64_t n, std::string &aus, Problem &p) {
  Antwort a = netz(l.z, "GET", l.z.objektPfad(l.datei), "", {{"range", "bytes=" + zahl(ab) + "-" + zahl(ab + n - 1)}});
  if (a.status == 200 && ab == 0 && a.text.size() == l.groesse && n >= l.groesse) { aus = a.text; return true; }
  if (a.status != 206) {
    p = a.status == 200 || a.status == -3 ? Problem{ "Das Ziel liefert keine Teile einer Datei (Range) – zurücklesen geht nicht.", true } : problem(l.z, "Zurücklesen", a);
    return false;
  }
  aus = a.text;
  if (aus.size() != n) { p = { "Das Ziel lieferte beim Zurücklesen " + zahl(aus.size()) + " statt " + zahl(n) + " Bytes.", false }; return false; }
  return true;
}

static std::string mengen(const Lauf &l) { return ",\"bytes\":" + zahl(l.groesse) + ",\"gesamt\":" + zahl(l.groesse); }

/** Zurücklesen wie beim WebDAV-Paket – nur, wenn das Ziel seine Prüfsumme nicht nennt. */
static int zuruecklesen(Lauf &l) {
  const Ziel &z = l.z;
  Problem p;
  std::string stueck;
  if (l.s.versatz == 0 && l.s.sha.empty()) {
    std::string zuletzt = speicherLesen("voll_am");
    l.s.voll = l.groesse <= z.vollBis || zuletzt.empty() || tage(l.beginn) - tage(zuletzt) >= VOLL_TAGE;
  }
  // Ohne Leserecht (die minimale Policy hat keins) bleibt es ehrlich bei „hochgeladen“.
  auto ohneLesen = [&](const Problem &x) {
    melde("hochgeladen", z, ",\"pruefung\":\"keine\"" + mengen(l));
    log(2, l.name + ": Das Ziel nennt keine Prüfsumme, und zurücklesen geht nicht (" + x.grund + "). Die Kopie ist hochgeladen, aber nicht geprüft.");
    l.s.phase = FERTIG;
    return 0;
  };
  if (l.s.voll) {
    Sha256 h;
    if (!l.s.sha.empty() && !h.ausStand(l.s.sha)) l.s.versatz = 0;
    while (l.s.versatz < l.groesse) {
      uint64_t n = std::min(STUECK, l.groesse - l.s.versatz);
      if (!zurueck(l, l.s.versatz, n, stueck, p)) return p.endgueltig ? ohneLesen(p) : scheitere(l, p);
      h.update(stueck);
      l.s.versatz += n;
      if (l.s.versatz < l.groesse && l.zeitUm()) { l.s.sha = h.stand(); return 2; }
    }
    if (hex(h.roh()) != l.sha256) return scheitere(l, { "Die Prüfsumme am Ziel weicht ab – die Kopie ist beschädigt oder wurde verändert. Das Paket lädt sie beim nächsten Versuch neu hoch.", true }, true);
    speicherSchreiben("voll_am", l.beginn.substr(0, 10));
    melde("geprueft", z, ",\"pruefung\":\"pruefsumme\"" + mengen(l));
  } else {
    std::string hier, fehler;
    uint64_t raum = l.groesse > STICHPROBE ? l.groesse - STICHPROBE : 0;
    for (int i = 0; i < STICHPROBEN; i++) {
      uint64_t w = strtoull(l.sha256.substr((size_t)(i * 8) % 56, 8).c_str(), nullptr, 16);
      uint64_t ab = i == 0 ? 0 : i == STICHPROBEN - 1 ? raum : (raum ? (w * 2654435761ull) % raum : 0);
      uint64_t n = std::min(STICHPROBE, l.groesse - ab);
      if (!zurueck(l, ab, n, stueck, p)) return p.endgueltig ? ohneLesen(p) : scheitere(l, p);
      if (!lokal(l.name, ab, n, hier, fehler)) return scheitere(l, { fehler, false });
      if (hier != stueck) return scheitere(l, { "Eine Stichprobe am Ziel weicht ab (ab Byte " + zahl(ab) + ") – die Kopie ist beschädigt oder wurde verändert. Das Paket lädt sie beim nächsten Versuch neu hoch.", true }, true);
    }
    melde("geprueft", z, ",\"pruefung\":\"stichprobe\"" + mengen(l));
  }
  l.s.phase = FERTIG;
  return 0;
}

static int pruefen(Lauf &l) {
  const Ziel &z = l.z;
  if (l.s.versatz > 0 || !l.s.sha.empty()) return zuruecklesen(l);   // Fortsetzung des Zurücklesens
  // Größe und Prüfsumme des Ziels, ohne den Inhalt zu lesen (s3:GetObjectAttributes).
  Antwort a = netz(z, "GET", z.objektPfad(l.datei), "attributes=", {{"x-amz-object-attributes", "Checksum,ObjectParts,ObjectSize"}});
  std::string code = fehlerCodeVon(a);
  if (code == "NoSuchKey") return scheitere(l, { "Die Sicherung fehlt am Ziel – das Paket lädt sie beim nächsten Versuch neu hoch.", false }, true);
  std::string pruef = element(a.text, "ChecksumSHA256"), groesse = element(a.text, "ObjectSize");
  if (okXml(a) && !groesse.empty() && strtoull(groesse.c_str(), nullptr, 10) != l.groesse)
    return scheitere(l, { "Die Datei am Ziel ist " + groesse + " statt " + zahl(l.groesse) + " Bytes groß – das Paket lädt sie beim nächsten Versuch neu hoch.", true }, true);
  if (okXml(a) && !pruef.empty()) {
    std::string soll = erwartet(l);
    // Bei Teilen nennen manche Ziele die Anzahl („-N“) nicht in der Prüfsumme, sondern unter ObjectParts.
    std::string ist = pruef;
    if (l.inTeilen() && ist.find('-') == std::string::npos) {
      std::string n = element(a.text, "PartsCount");
      if (n.empty()) n = element(a.text, "TotalPartsCount");
      ist += "-" + (n.empty() ? zahl(l.anzahlTeile()) : n);
    }
    if (soll.empty() || ist != soll) return scheitere(l, { "Die Prüfsumme am Ziel weicht ab – die Kopie ist beschädigt oder wurde verändert. Das Paket lädt sie beim nächsten Versuch neu hoch.", true }, true);
    melde("geprueft", z, ",\"pruefung\":\"pruefsumme\"" + mengen(l));
    l.s.phase = FERTIG;
    return 0;
  }
  // Ziel nennt keine Prüfsumme oder kann GetObjectAttributes nicht: vorübergehende Störungen wiederholen, sonst zurücklesen.
  if (!okXml(a)) {
    Problem p = problem(z, "Prüfsumme abfragen", a);
    if (!p.endgueltig) return scheitere(l, p);
    log(1, l.name + ": Das Ziel nennt seine Prüfsumme nicht (" + kurz(p.grund, 200) + ") – das Paket liest zur Prüfung zurück.");
  } else log(1, l.name + ": Das Ziel nennt keine SHA-256 – das Paket liest zur Prüfung zurück.");
  return zuruecklesen(l);
}

static int sicherungFertig(const Json &e) {
  const Json &d = e["daten"];
  Ziel z = zielAus(e);
  std::string name = d["name"].text();
  if (name.empty()) { ergebnis("Ereignis ohne Namen der Sicherung."); return 0; }
  Lauf l{ z, name, d["datei"].text(), d["sha256"].text(), d["beginn"].text(), (uint64_t)d["groesse"].zahl(0), Stand{}, jetztMs() };
  if (!z.fehler.empty()) { ergebnis(z.fehler); return 2; }
  if (l.datei.empty() || l.sha256.size() != 64 || !l.groesse) { ergebnis("Die Angaben zur Sicherung sind unvollständig."); return 0; }
  if (l.inTeilen() && l.anzahlTeile() > TEILE_MAX) {
    ergebnis("Die Sicherung ist " + mbText(l.groesse) + " groß – S3 nimmt höchstens " + zahl(TEILE_MAX) + " Teile, mit dieser Teilgröße also " + mbText(TEILE_MAX * z.teil) + ". Bitte die Teilgröße erhöhen.");
    return 2;
  }
  const Json &w = d["weiter"];
  // Nach einer abweichenden Prüfsumme oder fehlenden Teilen: von vorn (statt an der gespeicherten Stelle).
  bool neu = speicherLesen("neu") == name;
  if (neu) {
    speicherSchreiben("neu", "");
    speicherSchreiben("upload", "");
    // Den alten Upload aufgeben (s3:AbortMultipartUpload, gern auch nicht erlaubt – dann räumt die Lebensdauer-Regel auf).
    std::string alt = w["upload"].text();
    if (!alt.empty()) netz(z, "DELETE", z.objektPfad(l.datei), "uploadId=" + kodiere(alt), {});
  }
  if (w.art == Json::OBJEKT && !neu) {
    l.s.phase = (Phase)(int)w["phase"].zahl(0);
    l.s.versatz = (uint64_t)w["versatz"].zahl(0);
    l.s.teil = (int)w["teil"].zahl(1);
    l.s.voll = w["voll"].wahr(false);
    l.s.upload = w["upload"].text();
    l.s.ganz = w["ganz"].text();
    l.s.teile = w["teile"].text();
    l.s.sha = w["sha"].text();
  }
  if (l.s.phase == START) {
    melde("laeuft", z, ",\"bytes\":0,\"gesamt\":" + zahl(l.groesse));
    if (l.inTeilen() && anlegen(l)) return fehlerCode;
    l.s.phase = HOCHLADEN; l.s.versatz = 0; l.s.teil = 1; l.s.ganz.clear(); l.s.teile.clear();
  } else melde("laeuft", z, ",\"bytes\":" + zahl(l.s.phase >= PRUEFEN ? l.groesse : l.s.versatz) + ",\"gesamt\":" + zahl(l.groesse));
  for (;;) {
    int r = 0;
    switch (l.s.phase) {
      case START: case HOCHLADEN: r = hochladen(l); break;
      case ABSCHLUSS: r = abschliessen(l); break;
      case PRUEFEN: r = pruefen(l); break;
      case FERTIG: log(1, "Sicherung " + name + " außer Haus: " + z.text()); antworte(); return 0;
    }
    if (r == 1) return fehlerCode;
    if (r == 2 || (l.zeitUm() && l.s.phase != FERTIG)) {
      // Fortsetzung: noch unterwegs – mit dem Fortschritt bis hier.
      melde("laeuft", z, ",\"bytes\":" + zahl(l.s.phase >= PRUEFEN ? l.groesse : l.s.versatz) + ",\"gesamt\":" + zahl(l.groesse));
      antworte(weiterText(l.s, l.groesse));
      return 0;
    }
  }
}

static std::string schluesselPraefix(const Ziel &z);

/* ---------- Aktion „Verbindung testen“ ---------- */

/**
 * Meldet sich an und probiert genau das, was eine Sicherung braucht, ohne ein Objekt anzulegen: einen Multipart Upload
 * beginnen (Schreibrecht, Bucket, Unterschrift), seine Teile abfragen (ListParts) und ihn wieder aufgeben. Dazu, ob
 * das Paket auflisten darf (fürs Zurückholen).
 */
static int verbindungTesten(const Json &e) {
  Ziel z = zielAus(e);
  if (!z.fehler.empty()) { ergebnis(z.fehler); return 1; }
  std::string probe = z.objektPfad(".ablago-verbindungstest");
  double t0 = jetztMs();
  Antwort a = netz(z, "POST", probe, "uploads=", {{"content-type", "application/octet-stream"}, {"x-amz-checksum-algorithm", "SHA256"}});
  char ms[32]; snprintf(ms, sizeof ms, "%.0f ms", jetztMs() - t0);
  std::string id = element(a.text, "UploadId");
  if (!okXml(a) || id.empty()) { ergebnis(okXml(a) ? "Das Ziel nennt keine UploadId – ist das ein S3-kompatibler Speicher?" : problem(z, "Verbindung testen", a).grund); return 1; }
  Antwort teile = netz(z, "GET", probe, "max-parts=1&uploadId=" + kodiere(id), {});
  Antwort weg = netz(z, "DELETE", probe, "uploadId=" + kodiere(id), {});
  std::string text = "Verbindung in Ordnung (" + std::string(ms) + "): " + z.text() + " – Anmeldung angenommen, Hochladen erlaubt.";
  int rc = 0;
  if (!okXml(teile)) { text += " Aber: " + problem(z, "Teile abfragen", teile).grund + " Ohne dieses Recht (s3:ListMultipartUploadParts) gehen nur Sicherungen bis zur Teilgröße."; rc = 1; }
  else if (element(teile.text, "ChecksumAlgorithm").empty()) text += " Das Ziel nennt keine Prüfsummen – zum Prüfen liest das Paket zurück (dafür braucht der Schlüssel s3:GetObject).";
  if (!ok(weg.status)) text += " Den Probe-Upload aufzugeben ist nicht erlaubt (s3:AbortMultipartUpload) – die Lebensdauer-Regel für unvollständige Uploads räumt ihn weg.";
  // Zurückholen (dms-registry #370): Auflisten braucht s3:ListBucket – ohne geht das Sichern, Ablago sieht aber nicht, was am Ziel liegt.
  Antwort liste = netz(z, "GET", z.basisPfad.empty() ? "/" : z.basisPfad, "delimiter=%2F&list-type=2&max-keys=1&prefix=" + kodiere(schluesselPraefix(z)), {});
  if (!okXml(liste))
    text += " Auflisten ist nicht erlaubt (s3:ListBucket) – Sichern geht, aber Ablago sieht nicht, welche Sicherungen am Ziel liegen, und kann sie nach einem Verlust nicht selbst zurückholen (README, „Minimale Rechte“).";
  ergebnis(text);
  return rc;
}

/* ---------- Aktion dms:sicherung-holen (DMS #976, dms-registry #370): auflisten und zurückholen ---------- */

static const std::string ENDUNG = ".dms-sicherung";
/** So viele Einträge nimmt Ablago höchstens; das Ergebnis eines Aufrufs hat 64 KB. */
static const size_t LISTE_MAX = 150;
static const size_t ERGEBNIS_MAX = 60000;
/** „auflisten“ hat 30 s; Seiten der Liste und die <name>.json holt das Paket nur so lange. */
static const double LISTE_BUDGET_MS = 20000;
/** Höchstens so viele Seiten ListObjectsV2 (je 1000 Schlüssel). */
static const int LISTE_SEITEN = 20;

/** Name einer Sicherung, wie Ablago ihn annimmt: Buchstaben, Ziffern, _ . -, nicht mit Punkt am Anfang. */
static bool gueltigerName(const std::string &n) {
  if (n.empty() || n.size() > 120 || n[0] == '.' || n.find("..") != std::string::npos) return false;
  for (unsigned char c : n) if (!isalnum(c) && c != '_' && c != '.' && c != '-') return false;
  return true;
}

/** Präfix der Schlüssel im Bucket, unkodiert, wie objektPfad ihn bildet: „a/b/“ (leer = oberste Ebene). */
static std::string schluesselPraefix(const Ziel &z) {
  std::string r, teil;
  for (size_t i = 0; i <= z.praefix.size(); i++) {
    if (i == z.praefix.size() || z.praefix[i] == '/') { if (!teil.empty() && teil != "." && teil != "..") r += teil + "/"; teil.clear(); }
    else teil += z.praefix[i];
  }
  return r;
}

static int listeFehler(const std::string &grund) {
  log(2, "Auflisten: " + grund);
  ergebnis(grund);
  return 1;
}

/** Die schlanken Metadaten vom Ziel – nur die Felder, die Ablago braucht (es prüft sie selbst noch einmal). */
static std::string metaAus(const std::string &text, const std::string &name, uint64_t groesse) {
  if (text.empty() || text.size() > 8192) return "";
  Json m = JsonLeser::lies(text.data(), text.size());
  const Json &v = m["verschluesselung"];
  if (m.art != Json::OBJEKT || m["datei"].text() != name + ENDUNG || m["groesse"].zahl(-1) != (double)groesse) return "";
  std::string sha = m["sha256"].text(), beginn = m["beginn"].text();
  if (sha.size() != 64 || beginn.empty() || beginn.size() > 40 || v.art != Json::OBJEKT) return "";
  std::string verfahren = v["verfahren"].text(), finger = v["fingerabdruck"].text();
  if (verfahren.size() > 200 || finger.size() > 200) return "";
  return "{\"format\":" + zahl((uint64_t)m["format"].zahl(1)) + ",\"schlank\":true,\"datei\":" + jsonText(name + ENDUNG) + ",\"groesse\":" + zahl(groesse) +
    ",\"sha256\":" + jsonText(sha) + ",\"beginn\":" + jsonText(beginn) + ",\"verschluesselung\":{\"verfahren\":" + jsonText(verfahren) + ",\"fingerabdruck\":" + jsonText(finger) + "}}";
}

/**
 * Auftrag „auflisten“: ListObjectsV2 unter dem eigenen Präfix (mit Trennzeichen „/“, also nur direkt darin), nur
 * *.dms-sicherung, neueste zuerst, mit der <name>.json daneben. Braucht s3:ListBucket (nur lesen, siehe README).
 */
static int auflisten(const Json &e) {
  Ziel z = zielAus(e);
  if (!z.fehler.empty()) return listeFehler(z.fehler);
  double start = jetztMs();
  const std::string praefix = schluesselPraefix(z);
  const std::string bucketPfad = z.basisPfad.empty() ? "/" : z.basisPfad;
  std::vector<std::pair<std::string, uint64_t>> funde;
  std::string weiter;
  for (int seite = 0; seite < LISTE_SEITEN; seite++) {
    // Query kodiert und nach Namen sortiert (SigV4).
    std::string query = (weiter.empty() ? "" : "continuation-token=" + kodiere(weiter) + "&") + "delimiter=%2F&list-type=2&prefix=" + kodiere(praefix);
    Antwort a = netz(z, "GET", bucketPfad, query, {});
    if (!okXml(a)) {
      Problem p = problem(z, "Auflisten", a);
      std::string code = fehlerCodeVon(a);
      if (code == "AccessDenied" || (a.status == 403 && code != "SignatureDoesNotMatch" && code != "InvalidAccessKeyId" && code != "RequestTimeTooSkewed"))
        return listeFehler("Der Schlüssel darf am Ziel nicht auflisten (s3:ListBucket) – Ablago sieht deshalb nicht, welche Sicherungen dort liegen. "
                           "Zum Zurückholen dem Schlüssel s3:ListBucket für den Ordner im Bucket geben (siehe README, „Minimale Rechte“); löschen kann er damit weiterhin nicht.");
      return listeFehler(p.grund);
    }
    size_t ab = 0, ende = 0;
    for (;;) {
      std::string eintrag = element(a.text, "Contents", ab, &ende);
      if (ende == std::string::npos) break;
      ab = ende;
      std::string key = element(eintrag, "Key"), groesse = element(eintrag, "Size");
      if (key.size() <= praefix.size() || key.compare(0, praefix.size(), praefix) != 0) continue;   // nicht unter dem eigenen Präfix
      std::string datei = key.substr(praefix.size());
      if (datei.find('/') != std::string::npos) continue;                                            // nicht direkt darin
      if (datei.size() <= ENDUNG.size() || datei.compare(datei.size() - ENDUNG.size(), ENDUNG.size(), ENDUNG) != 0) continue;
      std::string name = datei.substr(0, datei.size() - ENDUNG.size());
      if (!gueltigerName(name)) continue;
      char *rest = nullptr;
      unsigned long long g = strtoull(groesse.c_str(), &rest, 10);
      if (groesse.empty() || (rest && *rest)) continue;
      bool doppelt = false;
      for (auto &f : funde) doppelt = doppelt || f.first == name;
      if (!doppelt) funde.push_back({ name, (uint64_t)g });
    }
    weiter = element(a.text, "NextContinuationToken");
    if (element(a.text, "IsTruncated") != "true" || weiter.empty() || jetztMs() - start > LISTE_BUDGET_MS) break;
  }
  // Namen beginnen mit Datum und Uhrzeit: absteigend = neueste zuerst.
  std::sort(funde.begin(), funde.end(), [](const std::pair<std::string, uint64_t> &x, const std::pair<std::string, uint64_t> &y) { return x.first > y.first; });
  std::string kopf = "{\"ziel\":" + jsonText(z.text()) + ",\"sicherungen\":[", liste;
  size_t n = 0, ohneMeta = 0;
  for (auto &f : funde) {
    if (n >= LISTE_MAX) break;
    std::string meta;
    if (jetztMs() - start < LISTE_BUDGET_MS) {
      Antwort m = netz(z, "GET", z.objektPfad(f.first + ".json"), "", {});
      if (m.status == 200) meta = metaAus(m.text, f.first, f.second);
    }
    if (meta.empty()) ohneMeta++;
    std::string eintrag = "{\"name\":" + jsonText(f.first) + ",\"groesse\":" + zahl(f.second) + (meta.empty() ? "" : ",\"meta\":" + meta) + "}";
    if (kopf.size() + liste.size() + eintrag.size() + 4 > ERGEBNIS_MAX) break;
    liste += (n ? "," : "") + eintrag;
    n++;
  }
  log(1, "Auflisten: " + zahl(n) + " Sicherungen am Ziel" + (ohneMeta ? " (" + zahl(ohneMeta) + " ohne lesbare .json)" : "") + ".");
  ergebnis(kopf + liste + "]}");
  return 0;
}

/**
 * Auftrag „holen“: die Sicherung am Ziel ab versatz lesen (GetObject mit Range) und unverändert in Stücken bis 8 MB an
 * Ablago geben (PUT /sicherungen/{name}/holen). Ablago prüft Größe und SHA-256 selbst, bevor es sie ablegt.
 */
static int holen(const Json &e) {
  Ziel z = zielAus(e);
  if (!z.fehler.empty()) { ergebnis(z.fehler); return 1; }
  std::string name = e["name"].text(), datei = e["datei"].text();
  double v = e["versatz"].zahl(-1), g = e["groesse"].zahl(-1);
  if (!gueltigerName(name) || datei != name + ENDUNG || v < 0 || g <= 0 || v > g || v != (double)(uint64_t)v || g != (double)(uint64_t)g) {
    log(2, "Holen: ungültiger Auftrag.");
    ergebnis("Ungültiger Auftrag zum Zurückholen (Name, Datei, Versatz oder Größe).");
    return 1;
  }
  uint64_t versatz = (uint64_t)v, groesse = (uint64_t)g;
  double start = jetztMs();
  const std::string pfad = z.objektPfad(datei);
  while (versatz < groesse) {
    uint64_t n = std::min(STUECK, groesse - versatz);
    Antwort a = netz(z, "GET", pfad, "", {{"range", "bytes=" + zahl(versatz) + "-" + zahl(versatz + n - 1)}});
    std::string stueck;
    if (a.status == 206) stueck = std::move(a.text);
    else if (a.status == 200 && a.text.size() == groesse) stueck = a.text.substr((size_t)versatz, (size_t)n);  // Ziel übergeht Range, Datei klein genug
    else {
      std::string code = fehlerCodeVon(a);
      std::string grund = a.status == 200 || a.status == -3 ? "Das Ziel liefert keine Teile einer Datei (Range) – zurückholen geht dort nicht."
        : code == "NoSuchKey" || a.status == 404 ? "Die Sicherung gibt es am Ziel nicht (mehr) (HTTP 404)." : problem(z, "Zurückholen", a).grund;
      log(2, "Holen " + name + ": " + grund);
      ergebnis(grund);
      return 1;
    }
    if (stueck.size() != n) {
      ergebnis("Das Ziel lieferte " + zahl(stueck.size()) + " statt " + zahl(n) + " Bytes – die Datei am Ziel passt nicht zur erwarteten Größe.");
      return 1;
    }
    std::string q = "{\"methode\":\"PUT\",\"pfad\":" + jsonText("/sicherungen/" + name + "/holen?versatz=" + zahl(versatz)) + "}";
    int s = dms_api_binaer(q.data(), (int32_t)q.size(), stueck.data(), (int32_t)stueck.size());
    std::string t = antwort();
    Json r = JsonLeser::lies(t.data(), t.size());
    // 409: Ablago erwartet eine andere Stelle ({"fehler": …, "details": {"versatz": …}}) – dort weiter, aber nie im Kreis.
    double erwartet = r["details"]["versatz"].zahl(r["versatz"].zahl(-1));
    if (s == 409 && erwartet >= 0 && erwartet <= (double)groesse && (uint64_t)erwartet != versatz) { versatz = (uint64_t)erwartet; continue; }
    if (s != 200 || r["versatz"].zahl(-1) < 0) {
      ergebnis("Ablago nimmt das Stück nicht an (HTTP " + zahl((uint64_t)(s < 0 ? 0 : s)) + "): " + kurz(t, 200));
      return 1;
    }
    versatz = (uint64_t)r["versatz"].zahl(0);
    if (jetztMs() - start > BUDGET_MS) break;  // Ablago ruft mit dem neuen versatz gleich wieder auf
  }
  ergebnis("{\"versatz\":" + zahl(versatz) + "}");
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
  if (e["art"].text() == "sicherung.fertig") return sicherungFertig(e);
  return 0;
}

extern "C" __attribute__((export_name("dms_aktion"))) int32_t dms_aktion(char *json, int32_t len) {
  Json e = JsonLeser::lies(json, (size_t)len);
  std::string a = e["aktion"].text();
  if (a == "verbindung_testen") return verbindungTesten(e);
  if (a == "dms:sicherung-holen") {
    std::string auftrag = e["auftrag"].text();
    if (auftrag == "auflisten") return auflisten(e);
    if (auftrag == "holen") return holen(e);
    ergebnis("Unbekannter Auftrag.");
    return 1;
  }
  log(2, "Unbekannte Aktion: " + kurz(a, 60));
  ergebnis("Unbekannte Aktion.");
  return 1;
}

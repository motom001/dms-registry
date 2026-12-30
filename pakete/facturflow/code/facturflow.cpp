// Paket FacturFlow – E-Rechnung prüfen (DMS-Paket-ABI 1, dms-registry #431).
// Adapter zwischen Ablago und einem selbst gehosteten FacturFlow-Prüfdienst (MIT-Kern: facturflow serve).
//
// Aktionen:
//   - verbindung_testen (Paketeinstellungen): GET <dienst>/health
//   - dms:mappenaktion / erechnung_pruefen (Menü „Mappe“ an rechnung_bestellung:rechnung):
//       Schritt 1: zeigt angehängte XML-/PDF-Datei(en) und die konfigurierte Dienst-Adresse (kein Netz).
//       Schritt 2: liest GET /dokumente/{id}/inhalt, sendet multipart/form-data an POST <dienst>/api/v1/validate
//                  und meldet das EN 16931-Prüfergebnis.
//
// Keine feste Cloud-Adresse (netz: []); Netzverbindungen nur zu der in den Einstellungen bestätigten Dienst-Adresse.
// Dokumentinhalte und API-Schlüssel werden nie protokolliert.
#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <ctime>
#include <string>
#include <vector>

#include "json.h"

#define DMS(name) __attribute__((import_module("dms"), import_name(#name)))
extern "C" {
DMS(api) int32_t dms_api(const char *json, int32_t len);
DMS(netz) int32_t dms_netz(const char *json, int32_t len, const char *body, int32_t blen);
DMS(antwort_laenge) int32_t dms_antwort_laenge(void);
DMS(antwort_lesen) int32_t dms_antwort_lesen(char *ziel, int32_t max);
DMS(log) int32_t dms_log(int32_t stufe, const char *text, int32_t len);
DMS(ergebnis) int32_t dms_ergebnis(const char *text, int32_t len);
}

namespace {

enum Stufe { DEBUG = 0, INFO = 1, WARNUNG = 2, FEHLER = 3 };

constexpr size_t MAX_DATEIGROESSE = 5 * 1024 * 1024;
constexpr size_t MAX_DOKUMENTE = 10;
const char *BOUNDARY = "----FacturFlowAblago7e4a91c2";

char *eingang = nullptr;

void log(int stufe, const std::string &t) { dms_log(stufe, t.data(), static_cast<int32_t>(t.size())); }
void ergebnis(const std::string &t) { dms_ergebnis(t.data(), static_cast<int32_t>(t.size())); }

std::string antwort_lesen() {
  int32_t n = dms_antwort_laenge();
  if (n <= 0) return "";
  std::string out(static_cast<size_t>(n), '\0');
  dms_antwort_lesen(&out[0], n);
  return out;
}

double jetzt_ms() {
  timespec t{};
  if (clock_gettime(CLOCK_MONOTONIC, &t) != 0) return 0.0;
  return static_cast<double>(t.tv_sec) * 1000.0 + static_cast<double>(t.tv_nsec) / 1e6;
}

std::string kurz(const std::string &t, size_t max_len) {
  return t.size() <= max_len ? t : t.substr(0, max_len) + " ...";
}

std::string klein(const std::string &s) {
  std::string out = s;
  for (char &c : out) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
  return out;
}

bool endet_auf(const std::string &s, const char *endung) {
  std::string k = klein(s);
  std::string e = endung;
  return k.size() >= e.size() && k.compare(k.size() - e.size(), e.size(), e) == 0;
}

std::string sicherer_dateiname(const std::string &name) {
  std::string out;
  out.reserve(name.size());
  for (unsigned char c : name) {
    if (c < 0x20 || c == '"' || c == '\\' || c == '/' || c == ';') continue;
    out += static_cast<char>(c);
    if (out.size() >= 120) break;
  }
  return out.empty() ? "rechnung.xml" : out;
}

struct Dienst {
  std::string basis;
  std::string schluessel;
};

Dienst dienst_aus(const Json &e) {
  Dienst d;
  const Json &s = e["einstellungen"];
  d.basis = s["dienst"].text();
  while (!d.basis.empty() && d.basis.back() == '/') d.basis.pop_back();
  d.schluessel = s["schluessel"].text();
  return d;
}

struct Antwort {
  int status = 0;
  std::string daten;
};

Antwort api_get(const std::string &pfad) {
  std::string q = "{\"methode\":\"GET\",\"pfad\":" + jsonText(pfad) + "}";
  int s = dms_api(q.data(), static_cast<int32_t>(q.size()));
  return {s, antwort_lesen()};
}

Antwort netz_ruf(const Dienst &d, const char *methode, const std::string &pfad,
                 const std::string &content_type = "", const std::string &body = "") {
  std::string kopf = "{\"accept\":\"application/json\"";
  if (!content_type.empty()) kopf += ",\"content-type\":" + jsonText(content_type);
  if (!d.schluessel.empty()) kopf += ",\"x-api-key\":" + jsonText(d.schluessel);
  kopf += "}";
  std::string q = "{\"methode\":" + jsonText(methode) + ",\"url\":" + jsonText(d.basis + pfad) +
                  ",\"kopf\":" + kopf + "}";
  int s = dms_netz(q.data(), static_cast<int32_t>(q.size()),
                   body.empty() ? nullptr : body.data(), static_cast<int32_t>(body.size()));
  return {s, antwort_lesen()};
}

std::string netz_problem(const Dienst &d, const Antwort &a) {
  if (a.status == -2) {
    return "Die Dienst-Adresse ist nicht freigegeben. Bitte unter Werkbank → Pakete → FacturFlow – E-Rechnung prüfen → Einstellungen speichern und bestätigen.";
  }
  if (a.status < 0) {
    return "Der FacturFlow-Dienst unter " + d.basis + " ist nicht erreichbar" +
           (a.daten.empty() ? "." : " (" + kurz(a.daten, 140) + ").");
  }
  if (a.status == 401 || a.status == 403) {
    return "Der FacturFlow-Dienst lehnt die Anmeldung ab (HTTP " + std::to_string(a.status) +
           "). Bitte den API-Schlüssel in den Einstellungen prüfen.";
  }
  if (a.status == 413) {
    return "Die Datei überschreitet das Größenlimit des FacturFlow-Dienstes (HTTP 413).";
  }
  if (a.status == 429) {
    return "Der FacturFlow-Dienst meldet eine Anfragelimit-Grenze (HTTP 429). Bitte später noch einmal versuchen.";
  }
  if (a.status >= 500) {
    return "Der FacturFlow-Dienst meldet einen Serverfehler (HTTP " + std::to_string(a.status) + ").";
  }
  if (a.status != 200) {
    Json j = JsonLeser::lies(a.daten.data(), a.daten.size());
    std::string detail = j["detail"].text();
    return "Der FacturFlow-Dienst konnte die Anfrage nicht verarbeiten (HTTP " + std::to_string(a.status) +
           (detail.empty() ? ")." : ": " + kurz(detail, 160) + ").");
  }
  return "";
}

int nur_meldung(const std::string &m) {
  ergebnis("{\"ergebnis\":{\"meldung\":" + jsonText(m) + "}}");
  return 0;
}

int verbindung_testen(const Json &e) {
  Dienst d = dienst_aus(e);
  if (d.basis.empty()) {
    ergebnis("Es ist keine Dienst-Adresse eingetragen (Werkbank → Pakete → FacturFlow – E-Rechnung prüfen → Einstellungen).");
    return 1;
  }
  double t0 = jetzt_ms();
  Antwort a = netz_ruf(d, "GET", "/health");
  long ms = static_cast<long>(jetzt_ms() - t0);
  if (ms < 0) ms = 0;
  std::string err = netz_problem(d, a);
  if (!err.empty()) {
    ergebnis(err);
    return 1;
  }
  Json j = JsonLeser::lies(a.daten.data(), a.daten.size());
  if (j["status"].text() != "ok") {
    ergebnis("Der Dienst unter " + d.basis + " liefert unter /health keinen gültigen FacturFlow-Status.");
    return 1;
  }
  std::string engine = j["engine"].text("facturflow");
  std::string ver = j["version"].text();
  std::string msg = "Erreichbar: " + d.basis + " (" + std::to_string(ms) + " ms). Dienst: " + engine;
  if (!ver.empty()) msg += " " + ver;
  msg += ".";
  ergebnis(msg);
  return 0;
}

struct DokInfo {
  std::string id;
  std::string name;
  bool ist_xml = false;
};

bool ist_kandidat(const std::string &name, const std::string &mime) {
  std::string m = klein(mime);
  if (endet_auf(name, ".xml") || endet_auf(name, ".pdf")) return true;
  if (m.find("xml") != std::string::npos || m.find("pdf") != std::string::npos) return true;
  return false;
}

std::vector<DokInfo> dokumente_aus(const Json &mappe) {
  std::vector<DokInfo> out;
  const Json &doks = mappe["dokumente"];
  if (doks.art != Json::LISTE) return out;
  for (size_t i = 0; i < doks.l.size() && out.size() < MAX_DOKUMENTE; ++i) {
    const Json &d = doks.l[i];
    std::string id = d["id"].text();
    std::string name = d["name"].text();
    std::string mime = d["typ"].text(d["mime"].text().c_str());
    if (id.empty() || !ist_kandidat(name, mime)) continue;
    bool xml = endet_auf(name, ".xml") || klein(mime).find("xml") != std::string::npos;
    out.push_back({id, name.empty() ? id : name, xml});
  }
  return out;
}

std::string formatiere_pruefung(const std::string &dateiname, const Json &j) {
  if (j.art != Json::OBJEKT || j["valid"].art != Json::BOOL) {
    return "Der FacturFlow-Dienst hat keine gültige Prüfantwort für „" + kurz(dateiname, 100) + "“ geliefert.";
  }
  const bool gueltig = j["valid"].wahr(false);
  const std::string standard = j["standard_detected"].text();
  const std::string profil = j["profile_detected"].text();
  const int bestanden = static_cast<int>(j["rules_passed"].zahl(0));
  const int geprueft = static_cast<int>(j["rules_checked"].zahl(0));
  const Json &fehler = j["errors"];
  const Json &warnungen = j["warnings"];
  const size_t n_err = fehler.art == Json::LISTE ? fehler.l.size() : 0;
  const size_t n_warn = warnungen.art == Json::LISTE ? warnungen.l.size() : 0;

  std::string msg;
  if (gueltig) {
    msg = "Gültige E-Rechnung („" + kurz(dateiname, 100) + "“)";
  } else {
    msg = "E-Rechnung ungültig („" + kurz(dateiname, 100) + "“)";
  }
  if (!standard.empty()) {
    msg += ": " + standard;
    if (!profil.empty()) msg += " (" + profil + ")";
  }
  if (geprueft > 0) {
    msg += " – " + std::to_string(bestanden) + " von " + std::to_string(geprueft) + " Regeln bestanden";
  }
  if (gueltig) {
    if (n_warn > 0) {
      msg += ", " + std::to_string(n_warn) + (n_warn == 1 ? " Hinweis" : " Hinweise");
    }
    msg += ".";
    return msg;
  }

  msg += ", " + std::to_string(n_err) + " Fehler";
  if (n_err > 0) {
    msg += ": ";
    const size_t zeigen = n_err < 3 ? n_err : 3;
    for (size_t i = 0; i < zeigen; ++i) {
      if (i > 0) msg += "; ";
      const Json &f = fehler.l[i];
      std::string code = f["code"].text();
      std::string text = f["message"].text();
      if (!code.empty()) msg += code + ": ";
      msg += kurz(text, 120);
    }
    if (n_err > zeigen) {
      msg += " (+" + std::to_string(n_err - zeigen) + " weitere)";
    }
  }
  msg += ".";
  return msg;
}

int erechnung_pruefen(const Json &e) {
  Dienst d = dienst_aus(e);
  if (d.basis.empty()) {
    return nur_meldung("Es ist keine Dienst-Adresse eingetragen. Trage unter Werkbank → Pakete → FacturFlow – E-Rechnung prüfen → Einstellungen die Adresse deines FacturFlow-Dienstes ein.");
  }

  const Json &mappe = e["mappe"];
  const std::vector<DokInfo> doks = dokumente_aus(mappe);
  if (doks.empty()) {
    return nur_meldung("An dieser Rechnung hängt keine XML- oder PDF-Datei. Lade zuerst eine XRechnung-, ZUGFeRD- oder Factur-X-Datei hoch.");
  }

  const int schritt = static_cast<int>(e["schritt"].zahl(1));
  if (schritt <= 1) {
    if (doks.size() == 1) {
      std::string hinweis = "Die Datei „" + kurz(doks[0].name, 140) +
                            "“ wird zur EN 16931-Prüfung an " + d.basis + "/api/v1/validate gesendet.";
      ergebnis("{\"dialog\":{\"titel\":\"E-Rechnung prüfen (EN 16931)\",\"knopf\":\"Prüfen\",\"felder\":[{\"art\":\"text\",\"text\":" +
               jsonText(hinweis) + "}]},\"stand\":{\"dokument\":" + jsonText(doks[0].id) + "}}");
      return 0;
    }

    std::string standard_id = doks[0].id;
    for (const auto &dok : doks) {
      if (dok.ist_xml) {
        standard_id = dok.id;
        break;
      }
    }
    std::string optionen;
    for (size_t i = 0; i < doks.size(); ++i) {
      if (i > 0) optionen += ",";
      optionen += "{\"wert\":" + jsonText(doks[i].id) + ",\"name\":" + jsonText(kurz(doks[i].name, 120)) + "}";
    }
    std::string hinweis = "Die gewählte Datei wird zur EN 16931-Prüfung an " + d.basis + "/api/v1/validate gesendet.";
    ergebnis("{\"dialog\":{\"titel\":\"E-Rechnung prüfen (EN 16931)\",\"knopf\":\"Prüfen\",\"felder\":[{\"art\":\"text\",\"text\":" +
             jsonText(hinweis) + "},{\"art\":\"auswahl\",\"schluessel\":\"dokument\",\"name\":\"Datei\",\"pflicht\":true,\"optionen\":[" +
             optionen + "],\"standard\":" + jsonText(standard_id) + "}]}}");
    return 0;
  }

  std::string ziel_id = e["antworten"]["dokument"].text();
  if (ziel_id.empty()) ziel_id = e["stand"]["dokument"].text();
  const DokInfo *ziel = nullptr;
  for (const auto &dok : doks) {
    if (dok.id == ziel_id) {
      ziel = &dok;
      break;
    }
  }
  if (!ziel) {
    return nur_meldung("Das gewählte Dokument gehört nicht mehr zu dieser Rechnung – bitte die Prüfung noch einmal starten.");
  }

  Antwort inhalt = api_get("/dokumente/" + ziel->id + "/inhalt");
  if (inhalt.status != 200 || inhalt.daten.empty()) {
    return nur_meldung("Das Dokument „" + kurz(ziel->name, 100) + "“ konnte nicht gelesen werden (HTTP " +
                       std::to_string(inhalt.status) + ").");
  }
  if (inhalt.daten.size() > MAX_DATEIGROESSE) {
    return nur_meldung("Die Datei „" + kurz(ziel->name, 100) +
                       "“ ist größer als 5 MB und wurde nicht an den Prüfdienst gesendet.");
  }

  const bool ist_pdf = (inhalt.daten.size() >= 5 && inhalt.daten.compare(0, 5, "%PDF-") == 0) ||
                       endet_auf(ziel->name, ".pdf");
  const std::string fname = sicherer_dateiname(ziel->name);
  const std::string mime = ist_pdf ? "application/pdf" : "application/xml";

  std::string body;
  body.reserve(inhalt.daten.size() + 256);
  body += "--";
  body += BOUNDARY;
  body += "\r\nContent-Disposition: form-data; name=\"file\"; filename=\"" + fname + "\"\r\n";
  body += "Content-Type: " + mime + "\r\n\r\n";
  body.append(inhalt.daten.data(), inhalt.daten.size());
  body += "\r\n--";
  body += BOUNDARY;
  body += "--\r\n";

  const std::string ctype = std::string("multipart/form-data; boundary=") + BOUNDARY;
  Antwort resp = netz_ruf(d, "POST", "/api/v1/validate", ctype, body);
  std::string err = netz_problem(d, resp);
  if (!err.empty()) return nur_meldung(err);

  Json ergebnis_json = JsonLeser::lies(resp.daten.data(), resp.daten.size());
  return nur_meldung(formatiere_pruefung(ziel->name, ergebnis_json));
}

int aktion(const Json &e) {
  const std::string a = e["aktion"].text();
  if (a == "verbindung_testen") return verbindung_testen(e);
  if (a == "dms:mappenaktion") {
    if (e["mappenaktion"].text() == "erechnung_pruefen") return erechnung_pruefen(e);
    log(WARNUNG, "Unbekannte Mappenaktion: " + e["mappenaktion"].text());
    return 2;
  }
  log(WARNUNG, "Unbekannte Aktion: " + a);
  return 2;
}

}  // namespace

extern "C" {

__attribute__((export_name("dms_puffer"))) char *dms_puffer(int32_t n) {
  std::free(eingang);
  eingang = static_cast<char *>(std::malloc(static_cast<size_t>(n) + 1));
  if (eingang) eingang[n] = '\0';
  return eingang;
}

__attribute__((export_name("dms_ereignis"))) int32_t dms_ereignis(char *, int32_t) { return 0; }

__attribute__((export_name("dms_aktion"))) int32_t dms_aktion(char *json, int32_t len) {
  return aktion(JsonLeser::lies(json, static_cast<size_t>(len)));
}

}

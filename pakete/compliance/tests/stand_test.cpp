// Tests der Logik des Pakets Compliance (code/stand.h, code/sha256.h). Läuft nativ in code/bauen.sh.
#include <cstdio>
#include <cstring>
#include <string>

#include "sha256.h"
#include "stand.h"

using namespace compliance;

static int fehler = 0, ok = 0;
static void pruefe(const char *name, bool b, const std::string &info = "") {
  if (b) { ok++; printf("ok %s\n", name); }
  else { fehler++; printf("FEHLER %s %s\n", name, info.c_str()); }
}
static Json j(const char *t) { return JsonLeser::lies(t, strlen(t)); }

int main() {
  // SHA-256 (Prüfwerte aus FIPS 180-4)
  pruefe("SHA-256 leer", sha256("") == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  pruefe("SHA-256 abc", sha256("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
  pruefe("SHA-256 zwei Blöcke", sha256("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq") == "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1");

  // Monate
  pruefe("Monat aus Datum", monat_von("2026-11-10T04:30:00Z") == "2026-11");
  pruefe("Monat ungültig", monat_von("10.11.2026").empty());
  pruefe("Vormonat über Jahreswechsel", monat_plus("2027-01", -1) == "2026-12");
  pruefe("Folgemonat über Jahreswechsel", monat_plus("2026-12", 1) == "2027-01");
  pruefe("Monatsende Februar Schaltjahr", monatsende("2028-02") == "2028-02-29");
  pruefe("Monatsende Februar", monatsende("2027-02") == "2027-02-28");
  auto f = fehlende_monate("2026-10", "2026-11");
  pruefe("Nichts fehlt im laufenden Monat", f.empty());
  f = fehlende_monate("2026-09", "2026-11");
  pruefe("Ein Monat fehlt", f.size() == 1 && f[0] == "2026-10");
  f = fehlende_monate("2024-01", "2026-11", 12);
  pruefe("Höchstens zwölf nachholen, die neuesten", f.size() == 12 && f.front() == "2025-11" && f.back() == "2026-10");

  // Auswahl „was zählt“
  const Bereich &abl = *bereich("ablage");
  auto a = auswahl(abl, j("{}"));
  pruefe("Ohne Einstellung: Vorauswahl", a.size() == 9 && zaehlt("ablage.feldtyp", a) && zaehlt("ablage.frist", a));
  a = auswahl(*bereich("betrieb"), j("{}"));
  pruefe("Nicht vorausgewählt zählt nicht", !zaehlt("betrieb.wartung", a) && !zaehlt("betrieb.automatisierung_an", a) && zaehlt("betrieb.automatisierung", a));
  a = auswahl(abl, j("{\"zaehlt_ablage\":[\"Pflichtfeld\",\"gibt es nicht\"]}"));
  pruefe("Gespeicherte Auswahl gilt", a.size() == 1 && zaehlt("ablage.pflicht", a) && !zaehlt("ablage.feldtyp", a));
  a = auswahl(*bereich("sicherung"), j("{\"zaehlt_sicherung\":[\"Zeitplan\"]}"));
  pruefe("Eine Zeile, mehrere Kennungen", a.size() == 4 && zaehlt("sicherung.uhrzeit", a) && zaehlt("sicherung.haeufigkeit", a));
  a = auswahl(abl, j("{\"zaehlt_ablage\":[]}"));
  pruefe("Leere Auswahl: nichts zählt", a.empty());
  pruefe("Unterkennung zählt mit", zaehlt("ablage.feld.neu", {"ablage.feld"}));
  pruefe("Ähnlicher Anfang zählt nicht", !zaehlt("ablage.feldtyp", {"ablage.feld"}));

  std::string vorher = auswahl_text(j("{}"));
  std::string nachher = auswahl_text(j("{\"zaehlt_betrieb\":[\"Wartungsmodus\"]}"));
  std::string s = auswahl_aenderung(vorher, nachher);
  pruefe("Auswahl geändert: neu und nicht mehr", s.find("neu „Wartungsmodus“ (Betrieb)") != std::string::npos
                                                  && s.find("nicht mehr „") != std::string::npos && s.find("„KI-Assistent“ (Betrieb)") != std::string::npos, s);
  pruefe("Auswahl gleich: kein Satz", auswahl_aenderung(vorher, vorher).empty());
  pruefe("Erster Lauf: kein Satz", auswahl_aenderung("", nachher).empty());

  // Eigene Arten
  pruefe("Patch-Version", art_kennung(j("{\"kennung\":\"allgemein.version\",\"art\":\"geaendert\",\"vorher\":\"0.287.0\",\"nachher\":\"0.287.4\"}")) == "allgemein.patch");
  pruefe("Nebenversion", art_kennung(j("{\"kennung\":\"allgemein.version\",\"art\":\"geaendert\",\"vorher\":\"0.287.4\",\"nachher\":\"0.288.0\"}")) == "allgemein.version");
  pruefe("Nur Paketversion", art_kennung(j("{\"kennung\":\"belegeingang.pdfa\",\"art\":\"geaendert\",\"vorher\":[\"PDF/A 1.2.0\"],\"nachher\":[\"PDF/A 1.3.0\"]}")) == "belegeingang.paketversion");
  pruefe("Anderes Paket zuständig", art_kennung(j("{\"kennung\":\"belegeingang.pdfa\",\"art\":\"geaendert\",\"vorher\":[\"PDF/A 1.2.0\"],\"nachher\":[]}")) == "belegeingang.pdfa");
  pruefe("Name ohne Version", ohne_version("Texterkennung 2.4.0") == "Texterkennung" && ohne_version("KI lokal – Ähnlichkeit") == "KI lokal – Ähnlichkeit");
  pruefe("Feld neu", art_kennung(j("{\"kennung\":\"ablage.pflicht\",\"art\":\"neu\"}")) == "ablage.feld" && art_kennung(j("{\"kennung\":\"ablage.pflicht\",\"art\":\"geaendert\"}")) == "ablage.pflicht");
  pruefe("Paket-Update", art_kennung(j("{\"kennung\":\"betrieb.paket\",\"art\":\"geaendert\"}")) == "betrieb.paket_update"
                         && art_kennung(j("{\"kennung\":\"betrieb.paket\",\"art\":\"neu\"}")) == "betrieb.paket"
                         && art_kennung(j("{\"kennung\":\"betrieb.paket_rechte\",\"art\":\"entfernt\"}")) == "betrieb.paket");
  pruefe("Automatisierung an/aus", art_kennung(j("{\"kennung\":\"betrieb.automatisierung\",\"art\":\"geaendert\"}")) == "betrieb.automatisierung_an");

  // Änderungen
  Json v = j("{\"aenderungen\":["
             "{\"kennung\":\"sicherung.uhrzeit\",\"pfad\":\"sicherung.uhrzeit\",\"art\":\"geaendert\",\"vorher\":\"02:00\",\"nachher\":\"03:00\",\"satz\":\"Uhrzeit der Sicherung: 02:00 → 03:00\"},"
             "{\"kennung\":\"sicherung.probe_zeit\",\"pfad\":\"sicherung.probe_zeit\",\"art\":\"geaendert\",\"satz\":\"Probe: 1/03:00 → 2/03:00\"},"
             "{\"kennung\":\"sicherung.ziel\",\"pfad\":\"sicherung.ziel:webdav\",\"art\":\"neu\"},"
             "{\"satz\":\"ohne Kennung\"}]}");
  auto z = zaehlende(v, auswahl(*bereich("sicherung"), j("{\"zaehlt_sicherung\":[\"Zeitplan\",\"Ziel außer Haus\"]}")));
  pruefe("Nur was zählt", z.size() == 2 && z[0].kennung == "sicherung.uhrzeit" && z[1].satz == "sicherung.ziel");
  pruefe("In Worten", als_text(z) == "• Uhrzeit der Sicherung: 02:00 → 03:00\n• sicherung.ziel");
  Json f2 = j("{\"aenderungen\":["
              "{\"kennung\":\"ablage.feldtyp\",\"pfad\":\"ablage.feldtyp:rechnung/betrag\",\"art\":\"neu\",\"satz\":\"Feldart neu\"},"
              "{\"kennung\":\"ablage.pflicht\",\"pfad\":\"ablage.pflicht:rechnung/betrag\",\"art\":\"neu\",\"satz\":\"Pflicht neu\"}]}");
  z = zaehlende(f2, auswahl(abl, j("{}")));
  pruefe("Neues Feld nur einmal", z.size() == 1 && z[0].kennung == "ablage.feld" && z[0].satz == "Feldart neu");
  std::vector<Aenderung> viele(500, {"ablage.feld", "Feld „Ein recht langer Name für ein Feld“ neu"});
  std::string t = als_text(viele);
  pruefe("Viele Änderungen gekürzt", t.size() <= 4000 && t.find("weitere (siehe JSON-Datei)") != std::string::npos);

  // Nachweise
  std::vector<Json> st = {
      j("{\"bereich\":\"sicherung\",\"eintraege\":[{\"kennung\":\"sicherung.lauf\",\"daten\":{\"ok\":true}},{\"kennung\":\"sicherung.lauf\",\"daten\":{\"ok\":false}},"
        "{\"kennung\":\"sicherung.fehlgeschlagen\",\"daten\":{\"anzahl\":3}}]}"),
      j("{\"bereich\":\"zugang\",\"eintraege\":[{\"kennung\":\"zugang.fehlanmeldung_unbekannt\",\"daten\":{\"anzahl\":0}},{\"kennung\":\"zugang.benutzer\",\"daten\":{}},"
        "{\"kennung\":\"zugang.benutzer\",\"daten\":{}},{\"kennung\":\"zugang.neu_im_kern\",\"daten\":{}}],\"weitere\":5}"),
      j("{\"bereich\":\"datenschutz\",\"eintraege\":[]}")};
  std::string zf = zusammenfassung(st);
  pruefe("Zusammenfassung in der Reihenfolge der Bereiche",
         zf == "Zugang und Berechtigungen: Fehlanmeldungen mit unbekanntem Konto 0, Benutzer 2, zugang.neu_im_kern 1, und 5 weitere\n"
               "Sicherung: Sicherungsläufe 2 (1 nicht in Ordnung), fehlgeschlagen 3\nDatenschutz: nichts", zf);
  pruefe("Benutzer zum Stichtag", benutzer_zahl(st) == 2 && benutzer_zahl({st[0]}) == -1);
  pruefe("Namen der Bereiche", bereichsnamen({"sicherung", "zugang"}) == "Zugang und Berechtigungen, Sicherung");

  printf("%d ok, %d Fehler\n", ok, fehler);
  return fehler ? 1 : 0;
}

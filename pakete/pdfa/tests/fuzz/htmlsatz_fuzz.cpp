// Fuzzing des gestalteten Satzes von HTML-Mails (dms-registry #317): libFuzzer gibt beliebige Bytes als HTML an
// htmlsatz::Leinwand::setze – mit denselben Grenzen wie im Modul (HTML_MAX, pruefe(), Breite, Höhe der Seiten) – und
// verteilt die Zeichnung danach wie mailsatz.h auf Seiten. Nativ übersetzt, mit AddressSanitizer und
// UndefinedBehaviorSanitizer; so fallen Abstürze, Speicherfehler und Hänger in litehtml und gumbo auf.
//
// Bauen und laufen lassen: tests/fuzz/fuzz.sh (siehe README, „Für Entwickler“). Die Schriften kommen aus code/daten/
// (legt code/bauen.sh an); ein anderer Ordner mit HTMLSATZ_DATEN=<ordner>.
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <iterator>
#include <string>

#include "htmlsatz.h"

namespace {

schrift::Schrift schriften[4];
bool gestartet = false;

std::vector<uint8_t> lies(const std::string &pfad) {
  std::ifstream f(pfad, std::ios::binary);
  return std::vector<uint8_t>(std::istreambuf_iterator<char>(f), {});
}

// Wie pdfa.cpp: vier Schnitte Noto Sans, höchstens SEITEN_MAX Seiten (1000).
void starte() {
  const char *d = getenv("HTMLSATZ_DATEN");
  const std::string daten = d && *d ? d : HTMLSATZ_DATEN_STANDARD;
  static const char *DATEIEN[4] = {"noto-sans.ttf", "noto-sans-fett.ttf", "noto-sans-kursiv.ttf", "noto-sans-fettkursiv.ttf"};
  for (int i = 0; i < 4; i++) {
    if (!schriften[i].lies(lies(daten + "/" + DATEIEN[i]))) {
      std::cerr << "Schrift " << daten << "/" << DATEIEN[i] << " fehlt – erst code/bauen.sh laufen lassen oder HTMLSATZ_DATEN setzen\n";
      abort();
    }
  }
  gestartet = true;
}

}  // namespace

extern "C" int LLVMFuzzerTestOneInput(const uint8_t *daten, size_t n) {
  if (!gestartet) starte();
  const std::string html(reinterpret_cast<const char *>(daten), n);
  satz::Setzer s;
  for (int i = 0; i < 4; i++) s.schriften[i] = &schriften[i];
  s.seitenMax = 1000;
  // Ein kleines Bild für cid: und data: (der echte Inhalt kommt aus der Mail; hier zählt nur, dass es da ist).
  s.bilder.push_back(pdfa::flate(std::vector<uint8_t>(4 * 3 * 3, 0x80).data(), 4, 3, 3));

  // Bilder wie mailsatz.h: aus der Mail (cid:, data:) ein Bild, aus dem Netz nie, sonst „nicht lesbar“.
  htmlsatz::Leinwand l(s, [](const std::string &src) -> int {
    const std::string k = zeichen::klein(src);
    if (k.compare(0, 4, "cid:") == 0 || k.compare(0, 5, "data:") == 0) return 0;
    if (k.compare(0, 4, "http") == 0 || k.compare(0, 2, "//") == 0) return htmlsatz::BILD_EXTERN;
    return htmlsatz::BILD_FEHLT;
  });
  l.hoeheMax = (double)s.seitenMax * (satz::Setzer::HOEHE - s.rand.oben - s.rand.unten);
  auto z = std::make_shared<satz::Zeichnung>();
  if (!l.setze(html, s.innenBreite(), *z)) return 0;

  // Auf Seiten verteilen wie im Modul (Umbruch nur zwischen Zeilen).
  satz::Element e;
  e.art = satz::Element::ZEICHNUNG; e.zeichnung = std::move(z); e.vor = 0; e.nach = 6;
  s.setze({e});
  s.kopfUndFuss("Betreff");
  return 0;
}

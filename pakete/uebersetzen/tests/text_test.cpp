// Tests für code/text.h und code/wortteile.h ohne Modell – nativ, code/bauen.sh ruft sie auf.
#include <cstdio>
#include <random>
#include "text.h"

static int fehler = 0;
static void pruefe(const char *name, bool ok, const std::string &info = "") {
  printf("%s %s%s%s\n", ok ? "ok  " : "FEHLER", name, info.empty() ? "" : " – ", info.c_str());
  if (!ok) fehler++;
}
// Sätze, die übersetzt würden, mit | verbunden
static std::string saetze(const std::string &t, bool md = false) {
  std::string r;
  for (const Stueck &s : zerlege_text(t, md)) if (!s.fest) r += (r.empty() ? "" : "|") + s.satz.text;
  return r;
}
// Zerlegen und ohne Übersetzung wieder zusammensetzen
static std::string zurueck(const std::string &t, bool md) {
  std::string r;
  for (const Stueck &s : zerlege_text(t, md)) r += s.fest ? s.roh : schreibe_satz(s.satz);
  return r;
}
static void gleich(const char *name, const std::string &ist, const std::string &soll) { pruefe(name, ist == soll, ist == soll ? "" : ist + " statt " + soll); }

int main() {
  gleich("Sätze", saetze("Der Vertrag endet. Bitte antworten Sie! Danke."), "Der Vertrag endet.|Bitte antworten Sie!|Danke.");
  gleich("Abkürzungen und Datum trennen nicht", saetze("Die Rechnung Nr. 5 vom 12. März 2026 geht z. B. an Dr. Muster."), "Die Rechnung Nr. 5 vom 12. März 2026 geht z. B. an Dr. Muster.");
  gleich("Zeilenumbruch aus dem Scan mit Silbentrennung",
         saetze("Wir haben Ihre Nachricht erhalten und werden die Ver-\nsicherung zum nächsten Termin gern für Sie ändern."),
         "Wir haben Ihre Nachricht erhalten und werden die Versicherung zum nächsten Termin gern für Sie ändern.");
  gleich("Datum am Zeilenanfang ist kein Listenpunkt", saetze("Für den Zeitraum vom ersten Januar des Jahres bis zum\n31. Dezember haben wir abgerechnet."),
         "Für den Zeitraum vom ersten Januar des Jahres bis zum 31. Dezember haben wir abgerechnet.");
  gleich("Anschrift bleibt in Zeilen", saetze("Erika Muster\nMusterweg\nMusterstadt"), "Erika Muster|Musterweg|Musterstadt");
  gleich("Beträge und Kennungen werden nicht übersetzt", saetze("118,40 €\n12.03.2026\nDE89 3704 0044 0532 0130 00\nservice@muster.example"), "");
  gleich("Tabelle: jede Zelle für sich", saetze("Grundpreis      12 Monate     143,88 €"), "Grundpreis|12 Monate");
  gleich("IBAN, E-Mail und Adresse im Netz als Platzhalter", saetze("Konto DE89 3704 0044 0532 0130 00, Fragen an a.b@muster.example oder https://muster.example/x?y=1."), "Konto X1, Fragen an X2 oder X3.");
  gleich("Platzhalter kommt im Text nicht vor", saetze("Modell X1 siehe www.muster.example bitte"), "Modell X1 siehe Q1 bitte");
  gleich("Markdown", saetze("## Der **neue Vertrag**\n- @[](mappe:0f0e) anrufen\n> siehe [Brief](https://muster.example)", true), "Der neue Vertrag|X1 anrufen|siehe Brief");
  gleich("Fett über zwei Sätze gilt je Satz", zurueck("**Bitte sofort zahlen. Danke sehr.** Ende", true), "**Bitte sofort zahlen.** **Danke sehr.** Ende");
  gleich("Großbuchstaben mit Umlaut", std::string() + (text_intern::ist_gross(0xc4) && text_intern::zu_klein(0xc4, false) == 0xe4 && text_intern::zu_klein('I', true) == 0x131 && text_intern::zu_gross('i', true) == 0x130 && text_intern::zu_gross(0x142, false) == 0x141 ? "ja" : "nein"), "ja");

  // Was hineingeht, kommt ohne Übersetzung unverändert heraus – auch bei kaputtem Text.
  std::mt19937 r(7);
  const char *teile[] = {"a", "Vertrag ", "der ", "Der ", "\n", "\n\n", "\f", "\t", "    ", "**", "*", "_", "[", "[Brief](https://a.example/x)", "@[](mappe:0f0e)", "`", "> ", "# ", "- ",
                         "1. ", "X1", "DE89 3704 0044 0532 0130 00", "a@b.example", "https://", "www.", "é", "\xff", "\xc3", "\xe2\x80", "…", "z. B. ", ". ", "! ", "(", ")", "4711", "\r"};
  bool alles = true, text = true;
  auto ohne_leer = [](std::string s) { s.erase(std::remove_if(s.begin(), s.end(), [](char c) { return c == ' ' || c == '\n' || c == '\r' || c == '-'; }), s.end()); return s; };
  auto ohne_form = [](std::string s) { s.erase(std::remove_if(s.begin(), s.end(), [](char c) { return c == '*' || c == '_'; }), s.end()); return s; };
  for (int i = 0; i < 20000; i++) {
    std::string t;
    for (unsigned n = r() % 40; n; n--) t += teile[r() % (sizeof teile / sizeof *teile)];
    // Fett und kursiv über mehrere Sätze stehen danach je Satz – die Zeichen dafür zählen hier nicht.
    if (ohne_form(zurueck(t, true)) != ohne_form(t)) { if (alles) printf("  Markdown: %s\n→ %s\n", t.c_str(), zurueck(t, true).c_str()); alles = false; }
    // Ohne Markdown dürfen nur Zeilenumbrüche und Trennstriche aus dem Scan wegfallen.
    if (ohne_leer(zurueck(t, false)) != ohne_leer(t)) { if (text) printf("  Text: %s\n→ %s\n", t.c_str(), zurueck(t, false).c_str()); text = false; }
  }
  pruefe("Markdown bleibt vollständig (20000 zufällige Texte)", alles);
  pruefe("Text bleibt vollständig (20000 zufällige Texte)", text);
  printf(fehler ? "%d Fehler\n" : "Alles gut.\n", fehler);
  return fehler ? 1 : 0;
}

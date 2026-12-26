// Tests für code/positionen.h: Rechnungspositionen aus dem Text (#162). Alle Belege sind erfunden. Läuft nativ in code/bauen.sh.
#include <cstdio>
#include <string>

#include "positionen.h"

using namespace positionen;
static int fehler = 0, ok = 0;
static void pruefe(const std::string &name, bool b, const std::string &info = "") {
  if (b) { ok++; printf("ok %s\n", name.c_str()); } else { fehler++; printf("FEHLER %s\n%s\n", name.c_str(), info.c_str()); }
}
static std::string zahl(const std::optional<double> &z) { if (!z) return "-"; char b[32]; snprintf(b, sizeof b, "%g", *z); return b; }
// Eine Zeile je Position: nr|beschreibung|menge|einheit|einzelpreis|gesamt|satz
static std::string zeige(const Auslese &a) {
  std::string s;
  for (const Zeile &z : a.zeilen)
    s += zahl(z.nr) + "|" + z.beschreibung + "|" + zahl(z.menge) + "|" + z.einheit + "|" + zahl(z.einzelpreis) + "|" + zahl(z.gesamt) + "|" + zahl(z.ust_satz) + "\n";
  return s;
}
static void beleg(const char *name, const char *text, std::optional<double> betrag, const std::string &soll, bool passt) {
  const Auslese a = aus_text(text, betrag);
  pruefe(name, zeige(a) == soll && a.passt == passt, zeige(a) + "passt=" + (a.passt ? "ja" : "nein"));
}

int main() {
  auto erste = [](const char *s) { auto z = zahlen(s); return z.empty() ? -999.0 : z[0].wert; };
  pruefe("Zahlen deutsch und englisch", erste("1.234,56") == 1234.56 && erste("1,234.56") == 1234.56 && erste("12.99") == 12.99 && erste("-5,00") == -5 && erste("5,00-") == -5 && erste("3") == 3);
  pruefe("Zahlen: zwei Lesarten", zahlen("1.000").size() == 2 && zahlen("1.234.567").size() == 1);
  pruefe("keine Zahlen: Datum, IBAN, Telefon", zahlen("12.11.2026").empty() && zahlen("DE12").empty() && zahlen("0800/123").empty() && zahlen("1.").empty());

  beleg("Handwerker: netto, ein Satz",
        "Malerbetrieb Beispiel GmbH\nRechnung 2026-117\n"
        "Pos. Bezeichnung Menge Einheit Einzelpreis Gesamt\n"
        "1 Wände streichen, Wohnzimmer 42,50 m² 8,40 € 357,00 €\n"
        "2 Dispersionsfarbe weiß 2 Eimer 49,90 € 99,80 €\n"
        "3 Arbeitszeit Vorarbeiten 3,5 Std. 52,00 € 182,00 €\n"
        "Nettobetrag 638,80 €\nzzgl. 19 % MwSt. 121,37 €\nGesamtbetrag 760,17 €\n",
        760.17,
        "1|Wände streichen, Wohnzimmer|42.5|m²|8.4|357|19\n2|Dispersionsfarbe weiß Eimer|2||49.9|99.8|19\n3|Arbeitszeit Vorarbeiten|3.5|Std.|52|182|19\n", true);

  beleg("Online-Händler: brutto, Versand als eigene Zeile",
        "Artikel Menge Einzelpreis Gesamtpreis\n"
        "USB-Kabel 1,5 m 2 x 7,99 € 15,98 €\n"
        "Ladegerät 30 W 1 24,99 € 24,99 €\n"
        "Versandkosten 4,90 €\n"
        "Gesamtbetrag 45,87 €\nenthaltene MwSt. 19 % 7,32 €\n",
        45.87, "1|USB-Kabel 1,5 m|2||7.99|15.98|-\n2|Ladegerät 30 W|1||24.99|24.99|-\n3|Versandkosten|-||-|4.9|-\n", true);

  beleg("Kassenbon: Menge unter dem Artikel, Steuerkennzeichen",
        "MARKT AM PLATZ\nBIO MILCH 3,8%        2,58 B\n  2 Stk x    1,29\nVOLLKORNBROT          2,49 B\nSPUELMITTEL           1,95 A\n"
        "--------------------\nSUMME  EUR   7,02\nGeg. EC-Karte 7,02\nA 19,0% 1,64 0,31 1,95\nB 7,0% 4,74 0,33 5,07\n",
        7.02, "1|BIO MILCH 3,8%|2|Stk|1.29|2.58|-\n2|VOLLKORNBROT|-||-|2.49|-\n3|SPUELMITTEL|-||-|1.95|-\n", true);
  beleg("Kassenbon: Menge über dem Artikel", "2 x 1,29\nJoghurt 2,58 A\nBrot 2,49 A\nSumme 5,07\n", 5.07, "1|Joghurt|2||1.29|2.58|-\n2|Brot|-||-|2.49|-\n", true);
  beleg("Kassenbon: Preis x Menge in der Zeile", "Apfelsaft 1,29 x 3 3,87 A\nBrot 2,49 A\nzu zahlen 6,36\n", 6.36, "1|Apfelsaft|3||1.29|3.87|-\n2|Brot|-||-|2.49|-\n", true);

  beleg("Gutschrift: Preise ohne Minus werden negativ", "Rücksendung Regenjacke 1 Stk 59,90 59,90\nGutschriftbetrag 59,90\n", -59.9, "1|Rücksendung Regenjacke|1|Stk|-59.9|-59.9|-\n", true);
  beleg("Gutschrift: Minus steht schon da", "Regenjacke -1 Stk 59,90 -59,90\n", -59.9, "1|Regenjacke|-1|Stk|59.9|-59.9|-\n", true);

  beleg("Zwei Sätze je Zeile", "1 Fachbuch 1 20,00 7 % 20,00\n2 Regal 2 50,00 19 % 100,00\n", 140.4, "1|Fachbuch|1||20|20|7\n2|Regal|2||50|100|19\n", true);
  beleg("Beschreibung in der Zeile davor", "Wartung Heizungsanlage\n1 1 psch 180,00 180,00\n", 214.2, "1|Wartung Heizungsanlage|1|psch|180|180|-\n", false);
  beleg("Tausender und englische Zahlen", "Consulting services 12 h 1,250.00 15,000.00\n", 15000, "1|Consulting services|12|h|1250|15000|-\n", true);
  beleg("Mengen mit drei Nachkommastellen, Preis je kWh", "Äpfel lose 1,535 kg 2,99 4,59\nArbeitspreis 1.200 kWh 0,2534 304,08\n", 308.67, "1|Äpfel lose|1.535|kg|2.99|4.59|-\n2|Arbeitspreis|1200|kWh|-|304.08|-\n", true);
  beleg("Summen und Übertrag sind keine Positionen", "Dübel 10 0,50 5,00\nÜbertrag 1 5,00 5,00\nZwischensumme 1 5,00 5,00\nGesamtreinigung Büro 1 80,00 80,00\n", 85, "1|Dübel|10||0.5|5|-\n2|Gesamtreinigung Büro|1||80|80|-\n", true);
  beleg("Passt nicht: nur sichere Zeilen, keine Behauptung", "Schrauben 3 12,99 38,97\nTelefon 030 12,00\n", 50, "1|Schrauben|3||12.99|38.97|-\n", false);
  beleg("Rechnungsbetrag fehlt: nur sichere Zeilen", "Schrauben 3 12,99 38,97\nVersand 4,90\n", std::nullopt, "1|Schrauben|3||12.99|38.97|-\n", false);
  beleg("Brief ohne Positionen", "Sehr geehrte Damen und Herren,\nam 12.11.2026 um 14.30 Uhr\nIBAN DE02 1203 0000 0000 2020 51\n", 100, "", false);
  std::string lang;
  for (int i = 0; i < 300; i++) lang += "Artikel " + std::string(1, (char)('A' + i % 26)) + " 2 1,00 2,00\n";
  pruefe("höchstens 200 Zeilen", aus_text(lang, 600).zeilen.size() == ZEILEN_MAX);
  std::string wild(20000, '1');
  for (size_t i = 3; i < wild.size(); i += 5) wild[i] = " ,.x%\n-"[i % 7];
  pruefe("wirrer Text: kein Absturz", aus_text(wild, 1).zeilen.size() <= ZEILEN_MAX);
  pruefe("Kürzen zerschneidet kein Zeichen", kurz("aä", 2) == "a" && kurz("ää", 2) == "ä");
  printf("%d ok, %d Fehler\n", ok, fehler);
  return fehler ? 1 : 0;
}

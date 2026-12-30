// Minimal MIT-licensed JSON reader & writer for Ablago WASM packages (no exceptions, zero external deps).
#pragma once
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <vector>

struct Json {
  enum Art { NUL, BOOL, ZAHL, TEXT, LISTE, OBJEKT } art = NUL;
  bool b = false;
  double z = 0.0;
  std::string t;
  std::vector<Json> l;
  std::map<std::string, Json> o;

  const Json &operator[](const char *k) const {
    static const Json leer;
    if (art != OBJEKT) return leer;
    auto it = o.find(k);
    return it == o.end() ? leer : it->second;
  }

  std::string text(const char *standard = "") const { return art == TEXT ? t : standard; }
  bool wahr(bool standard = false) const { return art == BOOL ? b : standard; }
  double zahl(double standard = 0.0) const { return art == ZAHL ? z : standard; }
};

class JsonLeser {
  const char *p = nullptr;
  const char *ende = nullptr;
  int tiefe = 0;
  bool fehler = false;

  void leer() {
    while (p < ende && (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t')) ++p;
  }

  static void utf8(std::string &s, unsigned c) {
    if (c < 0x80) {
      s += static_cast<char>(c);
    } else if (c < 0x800) {
      s += static_cast<char>(0xc0 | (c >> 6));
      s += static_cast<char>(0x80 | (c & 0x3f));
    } else if (c < 0x10000) {
      s += static_cast<char>(0xe0 | (c >> 12));
      s += static_cast<char>(0x80 | ((c >> 6) & 0x3f));
      s += static_cast<char>(0x80 | (c & 0x3f));
    } else {
      s += static_cast<char>(0xf0 | (c >> 18));
      s += static_cast<char>(0x80 | ((c >> 12) & 0x3f));
      s += static_cast<char>(0x80 | ((c >> 6) & 0x3f));
      s += static_cast<char>(0x80 | (c & 0x3f));
    }
  }

  unsigned hex4() {
    if (ende - p < 4) {
      fehler = true;
      return 0;
    }
    unsigned v = 0;
    for (int i = 0; i < 4; ++i) {
      char c = *p++;
      v <<= 4;
      if (c >= '0' && c <= '9') v |= static_cast<unsigned>(c - '0');
      else if (c >= 'a' && c <= 'f') v |= static_cast<unsigned>(c - 'a' + 10);
      else if (c >= 'A' && c <= 'F') v |= static_cast<unsigned>(c - 'A' + 10);
      else fehler = true;
    }
    return v;
  }

  std::string zeichenkette() {
    std::string s;
    ++p;
    while (p < ende && *p != '"') {
      if (*p == '\\' && p + 1 < ende) {
        ++p;
        char c = *p++;
        switch (c) {
          case 'n': s += '\n'; break;
          case 't': s += '\t'; break;
          case 'r': s += '\r'; break;
          case 'b': s += '\b'; break;
          case 'f': s += '\f'; break;
          case 'u': {
            unsigned u = hex4();
            if (u >= 0xd800 && u < 0xdc00 && ende - p >= 6 && p[0] == '\\' && p[1] == 'u') {
              p += 2;
              unsigned v = hex4();
              u = 0x10000 + ((u - 0xd800) << 10) + (v - 0xdc00);
            }
            utf8(s, u);
            break;
          }
          default: s += c; break;
        }
      } else {
        s += *p++;
      }
    }
    if (p >= ende) fehler = true;
    else ++p;
    return s;
  }

  Json wert() {
    Json j;
    leer();
    if (p >= ende || ++tiefe > 64) {
      fehler = true;
      return j;
    }
    if (*p == '{') {
      j.art = Json::OBJEKT;
      ++p;
      leer();
      if (p < ende && *p == '}') {
        ++p;
        --tiefe;
        return j;
      }
      while (!fehler) {
        leer();
        if (p >= ende || *p != '"') { fehler = true; break; }
        std::string k = zeichenkette();
        leer();
        if (p >= ende || *p != ':') { fehler = true; break; }
        ++p;
        j.o[k] = wert();
        leer();
        if (p < ende && *p == ',') { ++p; continue; }
        if (p < ende && *p == '}') { ++p; break; }
        fehler = true;
      }
    } else if (*p == '[') {
      j.art = Json::LISTE;
      ++p;
      leer();
      if (p < ende && *p == ']') {
        ++p;
        --tiefe;
        return j;
      }
      while (!fehler) {
        j.l.push_back(wert());
        leer();
        if (p < ende && *p == ',') { ++p; continue; }
        if (p < ende && *p == ']') { ++p; break; }
        fehler = true;
      }
    } else if (*p == '"') {
      j.art = Json::TEXT;
      j.t = zeichenkette();
    } else if (ende - p >= 4 && std::strncmp(p, "true", 4) == 0) {
      j.art = Json::BOOL;
      j.b = true;
      p += 4;
    } else if (ende - p >= 5 && std::strncmp(p, "false", 5) == 0) {
      j.art = Json::BOOL;
      j.b = false;
      p += 5;
    } else if (ende - p >= 4 && std::strncmp(p, "null", 4) == 0) {
      p += 4;
    } else {
      char *e = nullptr;
      std::string zahl(p, static_cast<size_t>(std::min<long>(static_cast<long>(ende - p), 64L)));
      j.z = std::strtod(zahl.c_str(), &e);
      if (e == zahl.c_str()) fehler = true;
      else {
        j.art = Json::ZAHL;
        p += (e - zahl.c_str());
      }
    }
    --tiefe;
    return j;
  }

 public:
  static Json lies(const char *text, size_t n) {
    JsonLeser l;
    l.p = text;
    l.ende = text + n;
    Json j = l.wert();
    return l.fehler ? Json{} : j;
  }
};

inline std::string jsonText(const std::string &s) {
  std::string out = "\"";
  out.reserve(s.size() + 2);
  for (unsigned char c : s) {
    switch (c) {
      case '"': out += "\\\""; break;
      case '\\': out += "\\\\"; break;
      case '\b': out += "\\b"; break;
      case '\f': out += "\\f"; break;
      case '\n': out += "\\n"; break;
      case '\r': out += "\\r"; break;
      case '\t': out += "\\t"; break;
      default:
        if (c < 0x20) {
          char buf[8];
          std::snprintf(buf, sizeof(buf), "\\u%04x", static_cast<unsigned>(c));
          out += buf;
        } else {
          out += static_cast<char>(c);
        }
    }
  }
  out += '"';
  return out;
}

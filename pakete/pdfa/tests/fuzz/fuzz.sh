#!/usr/bin/env bash
# Fuzzing des gestalteten Satzes von HTML-Mails (#317): litehtml und gumbo nativ mit libFuzzer, AddressSanitizer und
# UndefinedBehaviorSanitizer übersetzen und htmlsatz_fuzz.cpp eine Weile mit zufälligen und kaputten Eingaben laufen lassen.
#
#   pakete/pdfa/tests/fuzz/fuzz.sh [sekunden]        # Standard: 300 (5 Minuten)
#   pakete/pdfa/tests/fuzz/fuzz.sh --funde           # nur die Fundstücke (tests/fuzz/funde/) als Regressionstest
#
# Braucht: clang mit libFuzzer (Ubuntu: clang, libclang-rt-dev), zlib, python3 mit Pillow; die Schriften in code/daten/
# (legt code/bauen.sh an – also einmal das Paket bauen, siehe README). litehtml kommt auf demselben Commit wie im Modul
# (LITEHTML in code/bauen.sh) nach $BAU (Standard ~/.cache/dms-registry/bau/pdfa-fuzz).
#
# Findet libFuzzer etwas, liegt die Eingabe als crash-…, timeout-… oder oom-… in $AUSGABE (Standard: $BAU/funde);
# nachstellen mit  "$BAU/htmlsatz_fuzz" <datei>. Behoben wird im Paket (Grenze in htmlsatz.h) oder mit einem Patch für
# litehtml/gumbo (code/patches/, gilt für Modul und Fuzzing); die Eingabe kommt dann als Regressionstest nach tests/fuzz/funde/.
set -euo pipefail
FUZZ="$(cd "$(dirname "$0")" && pwd)"
PAKET="$(cd "$FUZZ/../.." && pwd)"
GEMEINSAM="$(cd "$PAKET/../../gemeinsam/mail" && pwd)"
BAU="${BAU:-${XDG_CACHE_HOME:-$HOME/.cache}/dms-registry/bau/pdfa-fuzz}"
AUSGABE="${AUSGABE:-$BAU/funde}"
CXX="${CXX:-clang++}" CC="${CC:-clang}"
LITEHTML=$(sed -n 's/^LITEHTML=\([0-9a-f]*\).*/\1/p' "$PAKET/code/bauen.sh")
[ -n "$LITEHTML" ] || { echo "LITEHTML nicht in code/bauen.sh gefunden" >&2; exit 1; }
[ -f "$PAKET/code/daten/noto-sans.ttf" ] || { echo "code/daten/ fehlt – erst das Paket bauen (README, „Für Entwickler“)" >&2; exit 1; }

# Ohne die Prüfung „enum“: litehtml vergibt für unbekannte Namen (Tags, Klassen, CSS) laufend neue Werte seines
# enum string_id (string_id.cpp) – gewollt und harmlos, UBSan meldete es aber bei jeder Eingabe.
SAN="-fsanitize=address,undefined -fno-sanitize=enum -fno-sanitize-recover=undefined -fno-omit-frame-pointer"
FLAGS="-g -O1 -w -DLITEHTML_NO_THREADS $SAN"
mkdir -p "$BAU"

# litehtml mit gumbo, wie in code/bauen.sh (ohne Threads, ohne Ausnahmen, mit code/patches/), dazu die Abdeckung für libFuzzer.
PATCHES=$(cat "$PAKET"/code/patches/litehtml-*.patch 2>/dev/null | sha256sum | cut -c1-12)
if [ "$(cat "$BAU/stand-litehtml" 2>/dev/null)" != "$LITEHTML-2-$PATCHES" ]; then
  rm -rf "$BAU/litehtml" "$BAU/litehtml-o" && git init -q "$BAU/litehtml"
  git -C "$BAU/litehtml" fetch -q --depth 1 https://github.com/litehtml/litehtml "$LITEHTML"
  git -C "$BAU/litehtml" -c advice.detachedHead=false checkout -q FETCH_HEAD
  [ "$(git -C "$BAU/litehtml" rev-parse HEAD)" = "$LITEHTML" ] || { echo "litehtml: falscher Commit" >&2; exit 1; }
  for p in "$PAKET"/code/patches/litehtml-*.patch; do [ -e "$p" ] && git -C "$BAU/litehtml" apply "$p"; done
  mkdir -p "$BAU/litehtml-o"
  L="$BAU/litehtml"
  for f in "$L"/src/gumbo/*.c; do
    $CC $FLAGS -fsanitize=fuzzer-no-link -I "$L/src/gumbo/include" -I "$L/src/gumbo/include/gumbo" -c "$f" -o "$BAU/litehtml-o/gumbo-$(basename "$f" .c).o" &
  done
  for f in "$L"/src/*.cpp; do
    $CXX $FLAGS -fsanitize=fuzzer-no-link -std=c++17 -fno-exceptions -I "$L/include" -I "$L/include/litehtml" \
      -I "$L/src/gumbo/include" -I "$L/src/gumbo/include/gumbo" -c "$f" -o "$BAU/litehtml-o/$(basename "$f" .cpp).o" &
  done
  wait
  rm -f "$BAU/liblitehtml.a" && ar rcs "$BAU/liblitehtml.a" "$BAU"/litehtml-o/*.o
  echo "$LITEHTML-2-$PATCHES" > "$BAU/stand-litehtml"
fi

L="$BAU/litehtml"
$CXX $FLAGS -fsanitize=fuzzer -std=c++17 -fno-exceptions -Wall -Werror -DHTMLSATZ_DATEN_STANDARD="\"$PAKET/code/daten\"" \
  -I "$PAKET/code" -I "$GEMEINSAM" -isystem "$L/include" -isystem "$L/include/litehtml" -isystem "$L/src/gumbo/include" \
  "$FUZZ/htmlsatz_fuzz.cpp" "$BAU/liblitehtml.a" -lz -o "$BAU/htmlsatz_fuzz"

# Zeit: Mit den Sanitizern läuft litehtml etwa 50-mal langsamer als nativ mit -O2 (Tabellen über zehn Ebenen, die
# Grenze im Modul: rund 0,5 s nativ, hier fast 30 s). Über 60 s gilt als Hänger – nativ also über etwa eine Sekunde.
OPT=(-timeout=60 -rss_limit_mb=2048 -max_len=65536 -dict="$FUZZ/html.dict")
if [ "${1:-}" = --funde ]; then
  ls "$FUZZ"/funde/* >/dev/null 2>&1 || { echo "keine Fundstücke"; exit 0; }
  "$BAU/htmlsatz_fuzz" "${OPT[@]}" "$FUZZ"/funde/*
  echo "Fundstücke ohne Fehler: $(ls "$FUZZ"/funde | wc -l)"
  exit 0
fi

SEKUNDEN="${1:-300}"
KORPUS="$BAU/korpus"
mkdir -p "$KORPUS" "$AUSGABE"
python3 -c 'import PIL' 2>/dev/null || pip install --quiet pillow
python3 -B "$PAKET/tests/beispiele.py" htmlkorpus "$KORPUS"
JOBS="${JOBS:-$(nproc 2>/dev/null || echo 2)}"
echo "Fuzzing $SEKUNDEN s mit $JOBS Läufern, Korpus $KORPUS, Funde nach $AUSGABE"
"$BAU/htmlsatz_fuzz" "${OPT[@]}" -max_total_time="$SEKUNDEN" -fork="$JOBS" -ignore_crashes=1 -ignore_timeouts=1 -ignore_ooms=1 \
  -artifact_prefix="$AUSGABE/" -print_final_stats=1 "$KORPUS" 2>&1 | tee "$BAU/fuzz.log" | grep -v '^#[0-9]*:\|^ *NEW_FUNC' || true
funde=$(find "$AUSGABE" -maxdepth 1 -type f \( -name 'crash-*' -o -name 'timeout-*' -o -name 'oom-*' -o -name 'leak-*' \) | wc -l)
echo "Funde: $funde (in $AUSGABE)"
[ "$funde" -eq 0 ]

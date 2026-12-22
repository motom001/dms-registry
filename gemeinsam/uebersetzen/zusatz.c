/* Zusatzsprache für das Paket Übersetzen: Das Modul selbst tut nichts. Es gibt nur seine Modelle (code/daten/) frei –
 * das Paket Übersetzen liest sie als „uebersetzen.<sprache>/<datei>“. */
#include <stdint.h>
#include <stdlib.h>

static char *eingang;

__attribute__((export_name("dms_puffer"))) char *dms_puffer(int32_t n) {
  free(eingang);
  eingang = malloc((size_t)n + 1);
  return eingang;
}

__attribute__((export_name("dms_ereignis"))) int32_t dms_ereignis(char *json, int32_t n) {
  (void)json; (void)n;
  return 0;
}

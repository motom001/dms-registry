/*
 * Nach außen (motom001/dms#1564) – schaltet in Ablago die Dann-Karten „URL aufrufen“ und „E-Mail senden“ frei.
 *
 * Das Modul selbst tut nichts: Ablago führt die Karten im Kern aus, mit der Liste erlaubter Ziele, nur https, ohne
 * Weiterleitungen, mit gesperrten internen Adressen und Bremsen. Das Paket gibt es, damit „Was Ablago darf“ (Frage 1)
 * für diese Karten gilt wie für jeden Helfer mit Diensten im Netz.
 */
#include <stdint.h>
#include <stdlib.h>

static char *eingang;

/* Das DMS fragt nach Platz für die Eingabe (JSON) und schreibt sie dorthin. */
__attribute__((export_name("dms_puffer"))) char *dms_puffer(int32_t n) {
  free(eingang);
  eingang = malloc((size_t)n + 1);
  if (eingang) eingang[n] = 0;
  return eingang;
}

/* Ereignisse abonniert das Paket nicht; ein Aufruf ändert nichts. */
__attribute__((export_name("dms_ereignis"))) int32_t dms_ereignis(char *json, int32_t len) {
  (void)json;
  (void)len;
  return 0;
}

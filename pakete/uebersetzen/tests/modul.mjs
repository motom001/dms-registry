// Lädt code/modul.wasm wie der Paket-Läufer von Ablago und ruft dms:uebersetzen auf (für modul_test.mjs und messen.mjs).
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PAKET = join(dirname(fileURLToPath(import.meta.url)), '..');
const modul = new WebAssembly.Module(readFileSync(join(PAKET, 'code/modul.wasm')));
const dateien = new Map();

/** Datei wie `dms.datei`: eigene Daten ohne Ordner, Daten der Zusatzpakete als „<paket>/<datei>“. */
function datei(name) {
  if (!dateien.has(name)) {
    const [paket, rest] = name.includes('/') ? name.split('/') : ['', name];
    const pfad = join(PAKET, paket ? join('..', paket) : '', 'code/daten', rest);
    dateien.set(name, existsSync(pfad) ? new Uint8Array(readFileSync(pfad)) : null);
  }
  return dateien.get(name);
}

export function rufe(eingabe, { ohne = () => false } = {}) {
  let antwort = new Uint8Array(0), ergebnis = '';
  const gelesen = [];
  const memory = new WebAssembly.Memory({ initial: 2, maximum: 4096 }); // 256 MB wie der Läufer
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => new TextDecoder().decode(u8().subarray(p, p + l));
  const dms = {
    datei: (p, l) => { const n = text(p, l), d = ohne(n) ? null : datei(n); gelesen.push(n); if (!d) return -1; antwort = d; return d.length; },
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => { const n = Math.min(max, antwort.length); u8().set(antwort.subarray(0, n), p); return n; },
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; },
  };
  const imp = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const i of WebAssembly.Module.imports(modul)) if (i.module === 'wasi_snapshot_preview1') imp.wasi_snapshot_preview1[i.name] = () => 0;
  const inst = new WebAssembly.Instance(modul, imp);
  const start = performance.now();
  inst.exports._initialize?.();
  const ein = new TextEncoder().encode(JSON.stringify({ aktion: 'dms:uebersetzen', format: 'text', teil: 0, teile: 1, von: null, ...eingabe }));
  const p = inst.exports.dms_puffer(ein.length);
  u8().set(ein, p);
  const code = inst.exports.dms_aktion(p, ein.length);
  return { code, ...JSON.parse(ergebnis), ms: Math.round(performance.now() - start), mb: memory.buffer.byteLength / 2 ** 20, gelesen };
}

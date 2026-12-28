// Lässt ein gebautes Modul in Tests im echten Paket-Läufer laufen (@basis-app/packages, derselbe Code wie in Ablago),
// statt ihn im Test nachzubilden. Der Test beantwortet nur die API.
//
//   import { ladeModul, ereignis } from '../../../werkzeuge/baukasten/laeufer.mjs';
//   const modul = ladeModul(pfad);
//   const r = await ereignis(modul, { art: '…', daten: {…} }, ({ methode, pfad }) => ({ status: 200, body: {…} }));
//   r.code, r.ergebnis, r.fehler, r.protokoll, r.aufrufe
import { readFileSync } from 'node:fs';
import { runInWorker } from '@basis-app/packages/call';
import { loadModule } from '@basis-app/packages/module';

/** Lädt ein Modul und prüft es gegen die DMS-Paket-ABI. */
export const ladeModul = (pfad) => loadModule(new Uint8Array(readFileSync(pfad)), { abi: 'dms' });

/** Ruft das Modul mit einem Ereignis auf. `api` antwortet mit { status, body } (Bytes oder etwas für JSON). */
export async function ereignis(modul, eingabe, api) {
  const aufrufe = [];
  const protokoll = [];
  const r = await runInWorker({
    ...modul,
    input: { kind: 'event', json: JSON.stringify(eingabe) },
    log: (stufe, text) => protokoll.push(`${stufe} ${text}`),
    host: async (anfrage) => {
      // Netz, Dateien und Speicher braucht bisher kein Test; ein Paket, das danach fragt, fällt so auf.
      if (anfrage.kind !== 'api') throw new Error(`Test beantwortet nur die API, nicht ${anfrage.kind}`);
      const q = JSON.parse(anfrage.json);
      aufrufe.push(q);
      const { status, body } = await api(q);
      return { status, body: body instanceof Uint8Array ? body : new TextEncoder().encode(JSON.stringify(body)) };
    },
  });
  return { code: r.rc, ergebnis: r.result, fehler: r.error, protokoll, aufrufe, ms: Math.round(r.ms) };
}

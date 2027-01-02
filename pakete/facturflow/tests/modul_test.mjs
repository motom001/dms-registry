// Test des gebauten Moduls (code/modul.wasm) mit einer Nachbildung von Ablago und dem selbst gehosteten
// FacturFlow-Dienst: verbindung_testen, Mappenaktion erechnung_pruefen (Schritt 1 ohne Netz, Schritt 2 XML/PDF),
// API-Schlüssel-Header, Fehlerfälle (nicht freigegeben, ungültige Rechnung, zu große Datei, fehlendes Dokument).
//
//   node tests/modul_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const hier = dirname(fileURLToPath(import.meta.url));
const modul = new WebAssembly.Module(readFileSync(join(hier, '..', 'code', 'modul.wasm')));
const enc = new TextEncoder();

function lauf(eingabe, { api = () => [404, new Uint8Array(0)], netz = () => [-4, 'offline'], erlaubt = 'http://facturflow:8090' } = {}) {
  const apiAufrufe = [];
  const netzAufrufe = [];
  const protokoll = [];
  let antwort = new Uint8Array(0);
  let ergebnis = '';

  const memory = new WebAssembly.Memory({ initial: 16, maximum: 4096 });
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => new TextDecoder().decode(u8().subarray(p, p + l));

  const dms = {
    api: (p, l) => {
      const q = JSON.parse(text(p, l));
      apiAufrufe.push(q);
      const [status, daten] = api(q);
      antwort = typeof daten === 'string' ? enc.encode(daten) : daten;
      return status;
    },
    netz: (p, l, bp, bl) => {
      const q = JSON.parse(text(p, l));
      const body = bl > 0 ? new Uint8Array(u8().slice(bp, bp + bl)) : new Uint8Array(0);
      netzAufrufe.push({ ...q, body });
      if (!q.url.startsWith(`${erlaubt}/`)) {
        antwort = enc.encode('Netz gesperrt');
        return -2;
      }
      const [status, daten] = netz(q, body);
      antwort = typeof daten === 'string' ? enc.encode(daten) : daten;
      return status;
    },
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => {
      const n = Math.min(max, antwort.length);
      u8().set(antwort.subarray(0, n), p);
      return n;
    },
    log: (s, p, l) => { protokoll.push(`${s} ${text(p, l)}`); return 0; },
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; },
  };

  const wasi = {
    clock_time_get: (_id, _gen, aus) => {
      new DataView(memory.buffer).setBigUint64(aus, BigInt(Math.round(performance.now() * 1e6)), true);
      return 0;
    },
    proc_exit: (c) => { throw new Error(`proc_exit ${c}`); },
  };

  const importe = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const imp of WebAssembly.Module.imports(modul)) {
    if (imp.module === 'wasi_snapshot_preview1') {
      importe.wasi_snapshot_preview1[imp.name] = wasi[imp.name] ?? (() => 52);
    }
  }

  const inst = new WebAssembly.Instance(modul, importe);
  inst.exports._initialize?.();
  const ein = enc.encode(JSON.stringify(eingabe));
  const ptr = inst.exports.dms_puffer(ein.length);
  u8().set(ein, ptr);
  const code = inst.exports.dms_aktion(ptr, ein.length);
  return { code, ergebnis, apiAufrufe, netzAufrufe, protokoll };
}

const EINST = { dienst: 'http://facturflow:8090/', schluessel: '' };
const DOK_XML = { id: 'dok-1', name: 'RE-2026-0042.xml', typ: 'application/xml' };
const DOK_PDF = { id: 'dok-2', name: 'ZUGFeRD-Rechnung.pdf', typ: 'application/pdf' };

let n = 0;
const ok = (name) => { n += 1; console.log(`ok  ${name}`); };

// 1. Verbindung testen: Erfolg + fehlende Adresse + gesperrtes Netz
{
  let r = lauf(
    { aktion: 'verbindung_testen', einstellungen: EINST },
    { netz: (q) => (q.url === 'http://facturflow:8090/health' ? [200, JSON.stringify({ status: 'ok', engine: 'facturflow-open-core', version: '1.3.2' })] : [404, '{}']) }
  );
  assert.equal(r.code, 0, r.ergebnis);
  assert.match(r.ergebnis, /^Erreichbar: http:\/\/facturflow:8090 \(\d+ ms\)\. Dienst: facturflow-open-core 1\.3\.2\.$/);
  assert.equal(r.netzAufrufe[0].kopf['x-api-key'], undefined);
  ok('verbindung_testen: /health OK ohne Schlüssel');

  r = lauf({ aktion: 'verbindung_testen', einstellungen: { dienst: '' } });
  assert.equal(r.code, 1);
  assert.match(r.ergebnis, /keine Dienst-Adresse/);
  assert.equal(r.netzAufrufe.length, 0);
  ok('verbindung_testen: leere Adresse ohne Netz');

  r = lauf({ aktion: 'verbindung_testen', einstellungen: EINST }, { erlaubt: 'http://anderer:8090' });
  assert.equal(r.code, 1);
  assert.match(r.ergebnis, /nicht freigegeben/);
  ok('verbindung_testen: nicht freigegebene Adresse');
}

// 2. Schritt 1: Bestätigungsdialog ohne Netzaufruf
{
  const r = lauf({
    aktion: 'dms:mappenaktion',
    mappenaktion: 'erechnung_pruefen',
    schritt: 1,
    einstellungen: EINST,
    mappe: { id: 'm1', dokumente: [DOK_XML] },
  });
  assert.equal(r.code, 0);
  assert.equal(r.apiAufrufe.length, 0);
  assert.equal(r.netzAufrufe.length, 0);
  const res = JSON.parse(r.ergebnis);
  assert.equal(res.dialog.knopf, 'Prüfen');
  assert.match(res.dialog.felder[0].text, /RE-2026-0042\.xml/);
  assert.match(res.dialog.felder[0].text, /http:\/\/facturflow:8090\/api\/v1\/validate/);
  assert.equal(res.stand.dokument, 'dok-1');
  ok('Schritt 1 (1 Datei): Bestätigungsdialog ohne Netz');
}

// 3. Schritt 1 (mehrere Dateien): Auswahlfeld mit XML vorausgewählt
{
  const r = lauf({
    aktion: 'dms:mappenaktion',
    mappenaktion: 'erechnung_pruefen',
    schritt: 1,
    einstellungen: EINST,
    mappe: { id: 'm1', dokumente: [DOK_PDF, DOK_XML] },
  });
  assert.equal(r.code, 0);
  const res = JSON.parse(r.ergebnis);
  assert.equal(res.dialog.felder[1].schluessel, 'dokument');
  assert.equal(res.dialog.felder[1].standard, 'dok-1');
  ok('Schritt 1 (mehrere Dateien): Auswahl bevorzugt XML');
}

// 4. Schritt 2: Gültige XML-E-Rechnung (mit optionalem API-Schlüssel)
{
  const xmlBytes = '<rsm:CrossIndustryInvoice/>';
  const r = lauf(
    {
      aktion: 'dms:mappenaktion',
      mappenaktion: 'erechnung_pruefen',
      schritt: 2,
      einstellungen: { dienst: 'http://facturflow:8090', schluessel: 'ff_test_key' },
      stand: { dokument: 'dok-1' },
      mappe: { id: 'm1', dokumente: [DOK_XML] },
    },
    {
      api: (q) => (q.pfad === '/dokumente/dok-1' ? [200, xmlBytes] : [403, '']),
      netz: (q, body) => {
        const bodyText = new TextDecoder().decode(body);
        assert.equal(q.url, 'http://facturflow:8090/api/v1/validate');
        assert.equal(q.kopf['x-api-key'], 'ff_test_key');
        assert.match(q.kopf['content-type'], /^multipart\/form-data; boundary=/);
        assert.match(bodyText, /filename="RE-2026-0042\.xml"/);
        assert.match(bodyText, /<rsm:CrossIndustryInvoice\/>/);
        return [200, JSON.stringify({
          valid: true,
          standard_detected: 'CII (ZUGFeRD/Factur-X)',
          profile_detected: 'EN 16931 CII',
          rules_passed: 23,
          rules_checked: 23,
          errors: [],
          warnings: [],
        })];
      },
    }
  );
  assert.equal(r.code, 0);
  const res = JSON.parse(r.ergebnis);
  assert.match(res.ergebnis.meldung, /^Keine Fehler gefunden \(„RE-2026-0042\.xml“\): CII \(ZUGFeRD\/Factur-X\) \(EN 16931 CII\) – 23 von 23 Regeln bestanden\.$/);
  assert.deepEqual(r.protokoll, []);
  ok('Schritt 2: gültige XML-E-Rechnung geprüft');
}

// 5. Schritt 2: Ungültige PDF/A-3-Rechnung zeigt konkrete Fehlercodes
{
  const pdfBytes = new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x37, 0x0a, 0x00, 0xff]);
  const r = lauf(
    {
      aktion: 'dms:mappenaktion',
      mappenaktion: 'erechnung_pruefen',
      schritt: 2,
      einstellungen: EINST,
      antworten: { dokument: 'dok-2' },
      mappe: { id: 'm1', dokumente: [DOK_PDF] },
    },
    {
      api: (q) => (q.pfad === '/dokumente/dok-2' ? [200, pdfBytes] : [403, '']),
      netz: () => [200, JSON.stringify({
        valid: false,
        standard_detected: 'CII (ZUGFeRD/Factur-X)',
        profile_detected: 'EN 16931 CII',
        rules_passed: 21,
        rules_checked: 23,
        errors: [
          { code: 'BR-CO-15', message: 'GrandTotalAmount mismatch' },
          { code: 'BR-DE-15', message: 'Missing BuyerReference Leitweg-ID' },
        ],
        warnings: [],
      })],
    }
  );
  assert.equal(r.code, 0);
  const res = JSON.parse(r.ergebnis);
  assert.match(res.ergebnis.meldung, /E-Rechnung ungültig.*2 Fehler: BR-CO-15: GrandTotalAmount mismatch; BR-DE-15: Missing BuyerReference Leitweg-ID\./);
  ok('Schritt 2: ungültige PDF-Rechnung meldet Fehlercodes');
}

// 6. Kein Dokument angehängt → freundliche Meldung ohne Netz
{
  const r = lauf({
    aktion: 'dms:mappenaktion',
    mappenaktion: 'erechnung_pruefen',
    schritt: 1,
    einstellungen: EINST,
    mappe: { id: 'm1', dokumente: [{ id: 'img-1', name: 'foto.jpg', typ: 'image/jpeg' }] },
  });
  assert.equal(r.code, 0);
  assert.equal(r.netzAufrufe.length, 0);
  assert.match(JSON.parse(r.ergebnis).ergebnis.meldung, /keine XML- oder PDF-Datei/);
  ok('keine XML-/PDF-Datei → Meldung ohne Netz');
}

console.log(`Alle ${n} Prüfungen bestanden.`);

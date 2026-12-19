// Gemeinsames für die Tests: ein Aufruf des gebauten Moduls (code/modul.wasm) wie im Paket-Läufer von Ablago
// (Importe dms.*, WASI, die Schnittstellen /sicherungen/…), Fortsetzungen wie im Läufer, eine eigene, unabhängige
// AWS-Signatur (SigV4) mit node:crypto zum Nachprüfen und ein synchrones fetch für den echten S3-Testserver.
import assert from 'node:assert/strict';
import { createHash, createHmac, randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Worker } from 'node:worker_threads';

const hier = dirname(fileURLToPath(import.meta.url));
const modul = new WebAssembly.Module(readFileSync(join(hier, '..', 'code', 'modul.wasm')));
const enc = new TextEncoder(), dec = new TextDecoder();
export const MB = 1024 * 1024;

/* ---------- SigV4 (unabhängig vom Modul, nach der Beschreibung von AWS) ---------- */

export const sha = (b) => createHash('sha256').update(b ?? Buffer.alloc(0)).digest();
const hmac = (k, t) => createHmac('sha256', k).update(t).digest();
export const b64sha = (b) => sha(b).toString('base64');
const kodiere = (s) => encodeURIComponent(s).replace(/[!'()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`);

/** Kanonische Query nach SigV4 aus dem Suchteil einer URL (Werte so kodiert, wie sie in der URL stehen). */
function kanonQuery(u) {
  if (!u.search) return '';
  return u.search.slice(1).split('&').filter(Boolean).map((t) => {
    const i = t.indexOf('=');
    const [k, v] = i < 0 ? [t, ''] : [t.slice(0, i), t.slice(i + 1)];
    return [kodiere(decodeURIComponent(k)), kodiere(decodeURIComponent(v))];
  }).sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0)).map(([k, v]) => `${k}=${v}`).join('&');
}

function signatur({ methode, u, kopf, namen, geheim, region, datum, inhalt }) {
  const tag = datum.slice(0, 8);
  const kanon = [methode, u.pathname, kanonQuery(u), namen.map((n) => `${n}:${String(kopf[n]).trim()}\n`).join(''), namen.join(';'), inhalt].join('\n');
  const bereich = `${tag}/${region}/s3/aws4_request`;
  const zs = ['AWS4-HMAC-SHA256', datum, bereich, sha(kanon).toString('hex')].join('\n');
  let k = hmac(`AWS4${geheim}`, tag);
  for (const t of [region, 's3', 'aws4_request']) k = hmac(k, t);
  return { bereich, wert: hmac(k, zs).toString('hex') };
}

/** Köpfe für eine signierte Anfrage (für die Vorbereitung der Tests, z. B. Bucket anlegen, zurücklesen). */
export function signiere({ methode, url, kopf = {}, body, zugang, geheim, region = 'us-east-1' }) {
  const u = new URL(url);
  const datum = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
  const h = Object.fromEntries(Object.entries(kopf).map(([k, v]) => [k.toLowerCase(), String(v)]));
  Object.assign(h, { host: u.host, 'x-amz-date': datum, 'x-amz-content-sha256': sha(body).toString('hex') });
  const namen = Object.keys(h).sort();
  const s = signatur({ methode, u, kopf: h, namen, geheim, region, datum, inhalt: h['x-amz-content-sha256'] });
  h.authorization = `AWS4-HMAC-SHA256 Credential=${zugang}/${s.bereich}, SignedHeaders=${namen.join(';')}, Signature=${s.wert}`;
  delete h.host;
  return h;
}

/**
 * Prüft die Unterschrift einer Anfrage des Moduls so, wie ein S3-Server es tut. Gibt null zurück, wenn sie stimmt,
 * sonst [HTTP-Status, Code, Meldung, mehr].
 */
export function pruefeSignatur(q, body, schluessel, region) {
  const u = new URL(q.url);
  const k = Object.fromEntries(Object.entries(q.kopf ?? {}).map(([a, b]) => [a.toLowerCase(), String(b)]));
  k.host = u.host;
  const m = /^AWS4-HMAC-SHA256 Credential=([^/]+)\/(\d{8})\/([^/]+)\/s3\/aws4_request, SignedHeaders=([a-z0-9;-]+), Signature=([0-9a-f]{64})$/.exec(k.authorization ?? '');
  if (!m) return [400, 'AuthorizationHeaderMalformed', 'The authorization header is malformed.'];
  const [, zugang, tag, reg, namenText, sig] = m;
  const geheim = schluessel[zugang];
  if (!geheim) return [403, 'InvalidAccessKeyId', 'The AWS Access Key Id you provided does not exist in our records.'];
  if (reg !== region) return [400, 'AuthorizationHeaderMalformed', `the region '${reg}' is wrong; expecting '${region}'`, `<Region>${region}</Region>`];
  const datum = k['x-amz-date'] ?? '';
  if (!datum.startsWith(tag)) return [403, 'SignatureDoesNotMatch', 'Date mismatch.'];
  const zeit = Date.UTC(+datum.slice(0, 4), +datum.slice(4, 6) - 1, +datum.slice(6, 8), +datum.slice(9, 11), +datum.slice(11, 13), +datum.slice(13, 15));
  if (Math.abs(zeit - Date.now()) > 15 * 60 * 1000) return [403, 'RequestTimeTooSkewed', 'The difference between the request time and the current time is too large.'];
  const namen = namenText.split(';');
  for (const n of ['host', 'x-amz-date', 'x-amz-content-sha256']) if (!namen.includes(n)) return [403, 'SignatureDoesNotMatch', `${n} not signed`];
  for (const n of Object.keys(k)) if (n.startsWith('x-amz-') && !namen.includes(n)) return [403, 'AccessDenied', `${n} not signed`];
  if (namen.some((n) => !(n in k))) return [403, 'SignatureDoesNotMatch', 'Signed header missing'];
  const s = signatur({ methode: q.methode, u, kopf: k, namen, geheim, region: reg, datum, inhalt: k['x-amz-content-sha256'] });
  if (s.wert !== sig) return [403, 'SignatureDoesNotMatch', 'The request signature we calculated does not match the signature you provided.'];
  if (k['x-amz-content-sha256'] !== 'UNSIGNED-PAYLOAD' && k['x-amz-content-sha256'] !== sha(body).toString('hex')) return [400, 'XAmzContentSHA256Mismatch', 'The provided x-amz-content-sha256 header does not match what was computed.'];
  return null;
}

/* ---------- Synchrones fetch (für den echten Testserver; der Läufer ruft netz auch synchron auf) ---------- */

export function synchronesNetz() {
  const MAX = 10 * MB;   // wie der Läufer: höchstens 10 MB Antwort
  const sab = new SharedArrayBuffer(16 + MAX);
  const steuer = new Int32Array(sab, 0, 4);
  const daten = new Uint8Array(sab, 16);
  const w = new Worker(`
    const { parentPort, workerData } = require('node:worker_threads');
    const steuer = new Int32Array(workerData, 0, 4), daten = new Uint8Array(workerData, 16);
    parentPort.on('message', async ({ methode, url, kopf, body }) => {
      try {
        const r = await fetch(url, { method: methode, headers: kopf, body: body && body.length ? body : undefined, redirect: 'manual' });
        const b = new Uint8Array(await r.arrayBuffer());
        if (b.length > daten.length) { steuer[1] = -3; steuer[2] = 0; } else { daten.set(b); steuer[1] = r.status; steuer[2] = b.length; }
      } catch (e) {
        const t = new TextEncoder().encode('Netzfehler: ' + (e.cause?.message ?? e.message));
        daten.set(t); steuer[1] = -4; steuer[2] = t.length;
      }
      Atomics.store(steuer, 0, 1); Atomics.notify(steuer, 0);
    });`, { eval: true, workerData: sab });
  w.unref();
  const netz = (q, body) => {
    Atomics.store(steuer, 0, 0);
    w.postMessage({ methode: q.methode, url: q.url, kopf: q.kopf, body });
    if (Atomics.wait(steuer, 0, 0, 180000) === 'timed-out') return { status: -4, text: 'Netzfehler: Zeitgrenze' };
    return { status: steuer[1], bytes: Buffer.from(daten.slice(0, steuer[2])) };
  };
  netz.ende = () => w.terminate();
  return netz;
}

/* ---------- DMS-Nachbildung und Läufer ---------- */

export function sicherung(groesse, name = '2026-11-02_0300-automatisch') {
  const daten = randomBytes(groesse);
  const sha256 = createHash('sha256').update(daten).digest('hex');
  const meta = { format: 1, schlank: true, datei: `${name}.dms-sicherung`, groesse, sha256, beginn: '2026-11-02T02:00:00.000Z', verschluesselung: { verfahren: 'AES-256-GCM', fingerabdruck: 'ab12cd34' } };
  return { name, daten, meta, ereignis: { name, ...meta } };
}

/**
 * Ein Aufruf wie im Paket-Läufer. netz(q, body) → { status, bytes | text }; erlaubt: bestätigte Adresse;
 * schrittMs: so viel „vergeht“ je Netzanfrage (nur die Uhr für die Laufzeit, nicht die Uhrzeit für die Signatur).
 */
export function aufruf(eingabe, { netz, s, speicher, meldungen, erlaubt, schrittMs = 0, art = 'ereignis', anfragen = [], holen = null }) {
  let antwort = new Uint8Array(0), ergebnis = '', spaeter = 0;
  const protokoll = [];
  const memory = new WebAssembly.Memory({ initial: 2, maximum: 4096 });
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => dec.decode(u8().subarray(p, p + l));
  const merke = (b) => { antwort = typeof b === 'string' ? enc.encode(b) : new Uint8Array(b); };
  const dms = {
    api: (p, l) => {
      const q = JSON.parse(text(p, l));
      const u = new URL(`http://dms${q.pfad}`);
      if (q.methode === 'GET' && u.pathname === `/sicherungen/${s.name}/datei`) {
        const ab = Number(u.searchParams.get('versatz')), n = Number(u.searchParams.get('laenge'));
        assert.ok(n <= 8 * MB, 'höchstens 8 MB je Stück');
        merke(s.daten.subarray(ab, ab + n)); return 200;
      }
      if (q.methode === 'GET' && u.pathname === `/sicherungen/${s.name}`) { merke(JSON.stringify({ name: s.name, ...s.meta })); return 200; }
      // Das Paket schreibt im DMS nichts (DMS #636): Sein Schlüssel darf nur lesen.
      if (q.methode !== 'GET') assert.fail(`Das Paket schreibt im DMS: ${q.methode} ${q.pfad}`);
      merke('Nicht gemeldet'); return 403;
    },
    // Zurückholen (DMS #976) wie im Kern (nimmStueck): nur die angeforderte Sicherung, lückenlos, höchstens 8 MB je Stück.
    api_binaer: (p, l, bp, bl) => {
      const q = JSON.parse(text(p, l));
      const u = new URL(`http://dms${q.pfad}`);
      const h = holen;
      assert.equal(q.methode, 'PUT', `Das Paket schreibt im DMS: ${q.methode} ${q.pfad}`);
      assert.match(u.pathname, /^\/sicherungen\/[^/]+\/holen$/, `nur PUT /sicherungen/{name}/holen: ${q.pfad}`);
      const name = decodeURIComponent(u.pathname.split('/')[2]);
      if (!h || h.name !== name) { merke(JSON.stringify({ fehler: 'Nicht angefordert' })); return 403; }
      if (bl < 1 || bl > 8 * MB) { merke(JSON.stringify({ fehler: 'Länge' })); return 422; }
      h.stuecke.push(bl);
      if (Number(u.searchParams.get('versatz')) !== h.teil.length) { merke(JSON.stringify({ fehler: 'Versatz', details: { versatz: h.teil.length } })); return 409; }
      if (h.teil.length + bl > h.groesse) { merke(JSON.stringify({ fehler: 'Zu groß' })); return 422; }
      h.teil = Buffer.concat([h.teil, Buffer.from(u8().slice(bp, bp + bl))]);
      merke(JSON.stringify({ versatz: h.teil.length, groesse: h.groesse })); return 200;
    },
    netz: (p, l, bp, bl) => {
      const q = JSON.parse(text(p, l));
      spaeter += schrittMs;
      if (!q.url.startsWith(erlaubt)) { merke('Netz gesperrt'); return -2; }
      anfragen.push(q);
      const r = netz(q, bl > 0 ? Buffer.from(u8().slice(bp, bp + bl)) : null);
      merke(r.bytes ?? r.text ?? ''); return r.status;
    },
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => { const n = Math.min(max, antwort.length); u8().set(antwort.subarray(0, n), p); return n; },
    speicher_lesen: (p, l) => { const k = text(p, l); if (!(k in speicher)) return -1; merke(speicher[k]); return antwort.length; },
    speicher_schreiben: (p, l, vp, vl) => { speicher[text(p, l)] = text(vp, vl); return 0; },
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; },
    log: (st, p, l) => { protokoll.push(`${st} ${text(p, l)}`); return 0; },
  };
  const wasi = {
    fd_write: () => 0, fd_close: () => 0, fd_seek: () => 0,
    // Wie der Läufer: Uhr 0 = Uhrzeit, sonst monoton.
    clock_time_get: (id, _gen, aus) => {
      const ns = id === 0 ? BigInt(Date.now()) * 1_000_000n : BigInt(Math.round((performance.now() + spaeter) * 1e6));
      new DataView(memory.buffer).setBigUint64(aus, ns, true); return 0;
    },
  };
  const importe = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const i of WebAssembly.Module.imports(modul)) {
    if (i.module === 'wasi_snapshot_preview1') importe.wasi_snapshot_preview1[i.name] = wasi[i.name] ?? (() => 52);
    else if (i.module === 'dms') assert.ok(i.name in dms, `unbekannter Import dms.${i.name}`);
  }
  const inst = new WebAssembly.Instance(modul, importe);
  inst.exports._initialize?.();
  const ein = enc.encode(JSON.stringify({ ...eingabe, paket: { id: 'sicherung_s3', version: '1.0.0' } }));
  const p = inst.exports.dms_puffer(ein.length);
  u8().set(ein, p);
  const code = art === 'aktion' ? inst.exports.dms_aktion(p, ein.length) : inst.exports.dms_ereignis(p, ein.length);
  // Wie Ablago (DMS #636): Stand aus „extern“ in der Antwort; ohne ihn Rückgabewert 2 → endgültig, 1 → läuft mit Grund.
  if (art === 'ereignis') {
    let extern;
    try { extern = JSON.parse(ergebnis).extern; } catch { /* Text */ }
    if (extern) meldungen.push(extern);
    else if (code !== 0) meldungen.push({ ...(meldungen.at(-1) ?? {}), status: code === 2 ? 'fehlgeschlagen' : 'laeuft', grund: ergebnis, ...(code === 2 ? { endgueltig: true } : { endgueltig: undefined }) });
  }
  return { code, ergebnis, protokoll };
}

/** Ein Ereignis mit Fortsetzungen wie im Läufer; gibt den zuletzt gespeicherten Stand (daten) für eine Wiederholung zurück. */
export function ereignis(daten, einstellungen, o) {
  let d = { ...daten }, aufrufe = 0, r;
  for (;;) {
    r = aufruf({ art: 'sicherung.fertig', id: 'e1', versuch: 1, daten: d, einstellungen }, o);
    aufrufe++;
    if (r.code !== 0) break;
    let w = null;
    try { w = JSON.parse(r.ergebnis).weiter ?? null; } catch { /* kein JSON */ }
    if (!w) break;
    d = { ...d, weiter: w, abschnitt: (d.abschnitt ?? 0) + 1 };
    assert.ok(aufrufe < 100, 'zu viele Fortsetzungen');
  }
  return { ...r, aufrufe, daten: d };
}

export const letzte = (o) => o.meldungen.at(-1);

/* ---------- Zurückholen (DMS #976): Aktion dms:sicherung-holen ---------- */

export const holAuftrag = (einstellungen, x) => ({ aktion: 'dms:sicherung-holen', einstellungen, ...x });
/** Zurückholen wie der Kern (holeLauf): Aufruf mit dem jeweiligen Stand, bis die Datei vollständig ist oder nichts mehr kommt. */
export function zurueckholen(s, einstellungen, o, h = { name: s.name, groesse: s.daten.length, teil: Buffer.alloc(0), stuecke: [] }) {
  let aufrufe = 0, stillstand = 0, r;
  while (h.teil.length < h.groesse && stillstand < 3) {
    const vorher = h.teil.length;
    r = aufruf(holAuftrag(einstellungen, { auftrag: 'holen', name: h.name, datei: `${h.name}.dms-sicherung`, versatz: vorher, groesse: h.groesse }), { ...o, art: 'aktion', holen: h });
    aufrufe++;
    stillstand = h.teil.length > vorher ? 0 : stillstand + 1;
    assert.ok(aufrufe < 100);
  }
  return { ...r, aufrufe, h };
}

let tests = 0;
export function test(name, f) { f(); tests++; console.log(`ok ${tests} - ${name}`); }
export function fertig() { console.log(`1..${tests}`); }

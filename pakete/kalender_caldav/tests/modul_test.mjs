// Test des gebauten Moduls (code/modul.wasm) mit einer Nachbildung von Ablago (Importe dms.*, WASI, GET /termine mit
// den Rechten der Person) und eines CalDAV-Servers im Speicher (Discovery, MKCALENDAR, PROPFIND, PUT mit
// If-None-Match, DELETE; UID je Kalender nur einmal wie bei Nextcloud). Jeder Aufruf mit frischem Speicher – wie im
// Paket-Läufer; Fortsetzungen ({"weiter": …}) ruft die Nachbildung gleich wieder auf. Namen und Adressen sind erfunden.
//
//   node tests/modul_test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const hier = dirname(fileURLToPath(import.meta.url));
const modul = new WebAssembly.Module(readFileSync(join(hier, '..', 'code', 'modul.wasm')));
const enc = new TextEncoder(), dec = new TextDecoder();
const BASIS = 'https://kalender.example.org';
const HEUTE = Date.parse('2026-12-01T09:00:00Z');
const ANMELDUNG = `Basic ${Buffer.from('lena:app-kennwort').toString('base64')}`;

/* ---------- CalDAV-Server im Speicher ---------- */

class Caldav {
  constructor({ anlegen = true } = {}) {
    // Sammlungen: Pfad → { name, kalender }; Einträge: Pfad → ICS.
    this.sammlungen = new Map([
      ['/dav/', { name: '', kalender: false }],
      ['/dav/calendars/lena/', { name: '', kalender: false }],
      ['/dav/calendars/lena/privat/', { name: 'Privat', kalender: true }],
    ]);
    this.eintraege = new Map([['/dav/calendars/lena/privat/zahnarzt.ics', 'BEGIN:VCALENDAR\r\nUID:zahnarzt\r\nEND:VCALENDAR\r\n']]);
    this.anlegen = anlegen; this.anfragen = []; this.stoerung = null;
  }
  sammlung(p) { return p.slice(0, p.lastIndexOf('/') + 1); }
  uid(ics) { return /UID:([^\r\n]+)/.exec(ics)?.[1]; }
  antwortXml(responses) { return `<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" xmlns:cal="urn:ietf:params:xml:ns:caldav">${responses.join('')}</d:multistatus>`; }
  antworte(q, body) {
    const u = new URL(q.url);
    const p = decodeURIComponent(u.pathname);
    const k = Object.fromEntries(Object.entries(q.kopf ?? {}).map(([a, b]) => [a.toLowerCase(), b]));
    const m = q.methode;
    this.anfragen.push(`${m} ${p}`);
    if (this.stoerung) { const s = this.stoerung(m, p, k); if (s) return s; }
    if (k.authorization !== ANMELDUNG) return { status: 401, text: 'Unauthorized' };
    const text = body ? dec.decode(body) : '';
    if (m === 'PROPFIND') {
      if (p === '/.well-known/caldav') return { status: 301, text: '' };
      if (p === '/' || p === '/dav/' || p === '/dav/principals/lena/') {
        if (text.includes('current-user-principal')) return { status: 207, text: this.antwortXml([`<d:response><d:href>${p}</d:href><d:propstat><d:prop><d:current-user-principal><d:href>/dav/principals/lena/</d:href></d:current-user-principal></d:prop></d:propstat></d:response>`]) };
        if (text.includes('calendar-home-set')) return { status: 207, text: this.antwortXml([`<d:response><d:href>${p}</d:href><d:propstat><d:prop><cal:calendar-home-set><d:href>/dav/calendars/lena/</d:href></cal:calendar-home-set></d:prop></d:propstat></d:response>`]) };
        return { status: 207, text: this.antwortXml([`<d:response><d:href>${p}</d:href><d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop></d:propstat></d:response>`]) };
      }
      const s = this.sammlungen.get(p);
      if (!s) return { status: 404, text: '' };
      const typ = (x) => `<d:resourcetype><d:collection/>${x.kalender ? '<cal:calendar/>' : ''}</d:resourcetype>`;
      const selbst = `<d:response><d:href>${encodeURI(p)}</d:href><d:propstat><d:prop>${typ(s)}<d:displayname>${s.name}</d:displayname></d:prop></d:propstat></d:response>`;
      if (k.depth !== '1') return { status: 207, text: this.antwortXml([selbst]) };
      const kinder = [...this.sammlungen].filter(([x]) => x !== p && x.startsWith(p) && !x.slice(p.length, -1).includes('/'))
        .map(([x, v]) => `<d:response><d:href>${encodeURI(x)}</d:href><d:propstat><d:prop>${typ(v)}<d:displayname>${v.name}</d:displayname></d:prop></d:propstat></d:response>`);
      const dateien = [...this.eintraege.keys()].filter((x) => this.sammlung(x) === p)
        .map((x) => `<d:response><d:href>${encodeURI(x)}</d:href><d:propstat><d:prop><d:resourcetype/></d:prop></d:propstat></d:response>`);
      return { status: 207, text: this.antwortXml([selbst, ...kinder, ...dateien]) };
    }
    if (m === 'MKCALENDAR') {
      if (!this.anlegen) return { status: 403, text: 'Forbidden' };
      if (this.sammlungen.has(p)) return { status: 405, text: '' };
      assert.match(text, /<d:displayname>Ablago<\/d:displayname>/);
      this.sammlungen.set(p, { name: 'Ablago', kalender: true });
      return { status: 201, text: '' };
    }
    if (m === 'PUT') {
      const s = this.sammlungen.get(this.sammlung(p));
      if (!s?.kalender) return { status: 409, text: '' };
      if (k['if-none-match'] === '*' && this.eintraege.has(p)) return { status: 412, text: '' };
      // Wie Nextcloud: dieselbe UID nur einmal je Kalender.
      const uid = this.uid(text);
      for (const [x, v] of this.eintraege) if (x !== p && this.sammlung(x) === this.sammlung(p) && this.uid(v) === uid) return { status: 400, text: 'UID existiert schon' };
      this.eintraege.set(p, text);
      return { status: 201, text: '' };
    }
    if (m === 'DELETE') return this.eintraege.delete(p) ? { status: 204, text: '' } : { status: 404, text: '' };
    if (m === 'GET') return { status: 405, text: 'Das Paket liest keine Einträge.' };
    return { status: 405, text: '' };
  }
  ablago(sammlung = '/dav/calendars/lena/ablago/') { return [...this.eintraege].filter(([x]) => this.sammlung(x) === sammlung && x.slice(sammlung.length).startsWith('ablago-')); }
}

/* ---------- Ablago-Nachbildung ---------- */

const termin = (datum, x = {}) => ({ art: 'frist', datum, mappeId: 'm-1', typId: 't-vertrag', faellig: false, feldKey: 'kuendigung', ...x });

/** Ein Aufruf wie im Paket-Läufer. termine: Antwort auf GET /termine (Titel nur mit „titel“). */
function aufruf(eingabe, { server, termine = [], api = null, schrittMs = 0, art = 'ereignis' }) {
  let antwort = new Uint8Array(0), ergebnis = '', spaeter = 0;
  const protokoll = [], fragen = [];
  const memory = new WebAssembly.Memory({ initial: 2, maximum: 4096 });
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => dec.decode(u8().subarray(p, p + l));
  const merke = (b) => { antwort = typeof b === 'string' ? enc.encode(b) : new Uint8Array(b); };
  const titel = eingabe.einstellungen?.titel === true;
  const dms = {
    api: (p, l) => {
      const q = JSON.parse(text(p, l));
      fragen.push(`${q.methode} ${q.pfad}`);
      if (api) { const r = api(q); merke(r.text); return r.status; }
      const u = new URL(`http://dms${q.pfad}`);
      assert.equal(q.methode, 'GET');
      assert.equal(u.pathname, '/termine', `nur GET /termine: ${q.pfad}`);
      const von = Date.parse(u.searchParams.get('von')), bis = Date.parse(u.searchParams.get('bis'));
      assert.ok((bis - von) / 86400000 <= 400, 'höchstens 400 Tage');
      const eintraege = termine.filter((t) => Date.parse(t.datum) >= von && Date.parse(t.datum) <= bis)
        .map(({ text: tx, mappeTitel, ...t }) => (titel ? { ...t, text: tx, mappeTitel } : t));
      merke(JSON.stringify({ heute: '2026-12-01', von: u.searchParams.get('von'), bis: u.searchParams.get('bis'), eintraege }));
      return 200;
    },
    netz: (p, l, bp, bl) => {
      const q = JSON.parse(text(p, l));
      spaeter += schrittMs;
      if (!q.url.startsWith(`${BASIS}/`)) { merke('Netz gesperrt'); return -2; }
      const r = server.antworte(q, bl > 0 ? u8().slice(bp, bp + bl) : null);
      merke(r.text ?? ''); return r.status;
    },
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => { const n = Math.min(max, antwort.length); u8().set(antwort.subarray(0, n), p); return n; },
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; },
    log: (st, p, l) => { protokoll.push(`${st} ${text(p, l)}`); return 0; },
  };
  const wasi = {
    fd_write: () => 0, fd_close: () => 0, fd_seek: () => 0,
    clock_time_get: (id, _gen, aus) => {
      const ns = id === 0 ? BigInt(HEUTE) * 1000000n : BigInt(Math.round((performance.now() + spaeter) * 1e6));
      new DataView(memory.buffer).setBigUint64(aus, ns, true); return 0;
    },
  };
  const importe = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const i of WebAssembly.Module.imports(modul)) if (i.module === 'wasi_snapshot_preview1') importe.wasi_snapshot_preview1[i.name] = wasi[i.name] ?? (() => 52);
  const inst = new WebAssembly.Instance(modul, importe);
  inst.exports._initialize?.();
  const ein = enc.encode(JSON.stringify({ ...eingabe, paket: { id: 'kalender_caldav', version: '1.0.0' } }));
  const p = inst.exports.dms_puffer(ein.length);
  u8().set(ein, p);
  const code = art === 'aktion' ? inst.exports.dms_aktion(p, ein.length) : inst.exports.dms_ereignis(p, ein.length);
  let json = null;
  try { json = JSON.parse(ergebnis); } catch { /* Text */ }
  return { code, ergebnis, json, protokoll, fragen };
}

const einstellungen = (x = {}) => ({ adresse: `${BASIS}/`, benutzer: 'lena', kennwort: 'app-kennwort', titel: false, ...x });
const benutzer = (x = {}) => ({ id: 'b-lena', sprache: 'de', zeitzone: 'Europe/Berlin', ablago: 'https://ablago.example.org', ...x });
const abgleich = (x = {}, b = {}) => ({ art: 'kalender.abgleich', id: 'e-1', versuch: 1, daten: { benutzer: 'b-lena', grund: 'einstellungen' }, einstellungen: einstellungen(x), benutzer: benutzer(b) });
const aufraeumen = (x = {}) => ({ art: 'kalender.aufraeumen', id: 'e-2', versuch: 1, daten: { benutzer: 'b-lena', grund: 'getrennt' }, einstellungen: einstellungen(x), benutzer: benutzer() });

/** Wie der Läufer: Fortsetzungen gleich hinterher. */
function bisFertig(eingabe, o) {
  let r, n = 0;
  do { r = aufruf(eingabe, o); n++; assert.ok(n < 50); } while (r.code === 0 && r.json?.weiter);
  return { ...r, aufrufe: n };
}

let tests = 0;
function test(name, f) { f(); tests++; console.log(`ok – ${name}`); }

/* ---------- Tests ---------- */

test('Discovery: legt „Ablago“ an und schreibt ganztägige Einträge ohne Titel, mit Link', () => {
  const server = new Caldav();
  const termine = [termin('2026-12-31', { text: 'Kündigen bis', mappeTitel: 'Kfz-Versicherung' }), termin('2027-02-01', { art: 'aufgabe', feldKey: null, text: 'Zähler ablesen', mappeTitel: 'Wohnung' })];
  const r = aufruf(abgleich(), { server, termine });
  assert.equal(r.code, 0, r.ergebnis);
  assert.deepEqual(r.json.stand, { ok: true, text: 'Abgeglichen: 2 Einträge (2 neu, 0 entfernt).' });
  assert.ok(server.anfragen.includes('MKCALENDAR /dav/calendars/lena/ablago/'));
  const e = server.ablago();
  assert.equal(e.length, 2);
  for (const [pfad, ics] of e) {
    assert.match(pfad, /\/ablago-[0-9a-f]{32}-[0-9a-f]{8}\.ics$/);
    assert.ok(!ics.includes('Kfz') && !ics.includes('Zähler'), 'ohne Titel');
    assert.match(ics, /URL:https:\/\/ablago\.example\.org\/ablage\/t-vertrag\/m-1/);
  }
  const frist = e.map(([, x]) => x).find((x) => x.includes('SUMMARY:Frist'));
  assert.match(frist, /DTSTART;VALUE=DATE:20261231\r\nDTEND;VALUE=DATE:20270101\r\n/);
  assert.ok(e.some(([, x]) => x.includes('SUMMARY:Aufgabe')));
  assert.equal(server.eintraege.get('/dav/calendars/lena/privat/zahnarzt.ics').includes('zahnarzt'), true, 'fremder Kalender unberührt');
  assert.deepEqual(r.fragen.length, 1, 'eine Frage an Ablago');
});

test('Ohne Gedächtnis: zweiter Lauf ändert nichts, verschobener Termin ersetzt den alten, weggefallener verschwindet', () => {
  const server = new Caldav();
  const termine = [termin('2026-12-31'), termin('2027-03-01', { feldKey: 'tuev' })];
  aufruf(abgleich(), { server, termine });
  const vorher = server.ablago().map(([x]) => x).sort();
  server.anfragen = [];
  const r2 = aufruf(abgleich(), { server, termine });
  assert.equal(r2.json.stand.text, 'Abgeglichen: 2 Einträge.');
  assert.ok(!server.anfragen.some((x) => /^(PUT|DELETE|MKCALENDAR)/.test(x)), server.anfragen.join(', '));
  assert.deepEqual(server.ablago().map(([x]) => x).sort(), vorher);
  // Andere Kündigungsfrist → neue UID (Datum), alte weg; TÜV entfällt.
  const r3 = aufruf(abgleich(), { server, termine: [termin('2027-01-15')] });
  assert.equal(r3.json.stand.text, 'Abgeglichen: 1 Einträge (1 neu, 2 entfernt).');
  assert.equal(server.ablago().length, 1);
  assert.match(server.ablago()[0][1], /DTSTART;VALUE=DATE:20270115/);
});

test('Titel nur auf Wunsch: gleicher Termin, anderer Inhalt – alte Datei derselben UID zuerst weg', () => {
  const server = new Caldav();
  const termine = [termin('2026-12-31', { text: 'Kündigen bis', mappeTitel: 'Kfz-Versicherung' })];
  aufruf(abgleich(), { server, termine });
  const [alt] = server.ablago();
  const r = aufruf(abgleich({ titel: true }), { server, termine });
  assert.equal(r.code, 0, r.ergebnis);
  const [neu] = server.ablago();
  assert.equal(server.ablago().length, 1);
  assert.notEqual(neu[0], alt[0], 'neuer Dateiname');
  assert.equal(neu[0].slice(0, -14), alt[0].slice(0, -14), 'gleiche UID');
  assert.match(neu[1], /SUMMARY:Frist: Kfz-Versicherung – Kündigen bis/);
  const i = server.anfragen.findIndex((x) => x.startsWith('DELETE'));
  assert.ok(i >= 0 && i < server.anfragen.findLastIndex((x) => x.startsWith('PUT')), 'erst löschen, dann schreiben');
});

test('Englisch, ohne Adresse von Ablago: kein Link; Sonderzeichen und lange Titel nach RFC 5545', () => {
  const server = new Caldav();
  const lang = 'Sehr langer Mappentitel; mit Komma, Backslash \\ und Umlauten äöü – '.repeat(3);
  aufruf(abgleich({ titel: true }, { sprache: 'en', ablago: null }), { server, termine: [termin('2026-12-24', { art: 'erinnerung', feldKey: null, erinnerungId: 'r-1', text: 'Geschenke', mappeTitel: lang })] });
  const [[, ics]] = server.ablago();
  assert.ok(!ics.includes('URL:'));
  assert.match(ics, /DESCRIPTION:From Ablago/);
  for (const z of ics.split('\r\n')) assert.ok(Buffer.byteLength(z) <= 75, `Zeile zu lang: ${z}`);
  const entfaltet = ics.replace(/\r\n /g, '');
  assert.ok(entfaltet.includes('SUMMARY:Reminder: Sehr langer Mappentitel\\; mit Komma\\, Backslash \\\\ und Umlauten äöü'));
});

test('Eingetragene Kalender-Adresse: direkt, ohne Discovery und ohne MKCALENDAR', () => {
  const server = new Caldav();
  const r = aufruf(abgleich({ adresse: `${BASIS}/dav/calendars/lena/privat/` }), { server, termine: [termin('2026-12-31')] });
  assert.equal(r.code, 0, r.ergebnis);
  assert.ok(!server.anfragen.some((x) => x.startsWith('MKCALENDAR')));
  assert.equal(server.ablago('/dav/calendars/lena/privat/').length, 1);
  assert.ok(server.eintraege.has('/dav/calendars/lena/privat/zahnarzt.ics'), 'fremder Eintrag bleibt');
  // Auch beim Weglassen aller Termine: nur eigene Einträge gehen.
  aufruf(abgleich({ adresse: `${BASIS}/dav/calendars/lena/privat/` }), { server, termine: [] });
  assert.deepEqual([...server.eintraege.keys()], ['/dav/calendars/lena/privat/zahnarzt.ics']);
  assert.ok(!server.anfragen.some((x) => x.startsWith('GET')), 'liest keine Einträge');
});

test('Vorhandener Kalender „Ablago“ wird gefunden, nicht noch einmal angelegt', () => {
  const server = new Caldav();
  server.sammlungen.set('/dav/calendars/lena/abc-123/', { name: 'Ablago', kalender: true });
  aufruf(abgleich(), { server, termine: [termin('2026-12-31')] });
  assert.ok(!server.anfragen.some((x) => x.startsWith('MKCALENDAR')));
  assert.equal(server.ablago('/dav/calendars/lena/abc-123/').length, 1);
});

test('Fehler: 401 und 507 ruhen, Anbieter ohne MKCALENDAR mit Hinweis, 503 und Netz wiederholen', () => {
  let r = aufruf(abgleich({ kennwort: 'falsch' }), { server: new Caldav(), termine: [] });
  assert.equal(r.code, 0);
  assert.deepEqual(r.json.stand, { ok: false, text: 'Anmeldung abgelehnt – Benutzername und App-Kennwort prüfen.', ruhen: true });
  const voll = new Caldav();
  voll.stoerung = (m) => (m === 'PUT' ? { status: 507, text: '' } : null);
  r = aufruf(abgleich(), { server: voll, termine: [termin('2026-12-31')] });
  assert.equal(r.json.stand.ruhen, true);
  assert.match(r.json.stand.text, /Speicher/);
  r = aufruf(abgleich(), { server: new Caldav({ anlegen: false }), termine: [] });
  assert.equal(r.json.stand.ruhen, true);
  assert.match(r.json.stand.text, /Kalender „Ablago“ anlegen/);
  const weg = new Caldav();
  weg.stoerung = () => ({ status: 503, text: 'Wartung' });
  r = aufruf(abgleich(), { server: weg, termine: [] });
  assert.equal(r.code, 1, 'Ablago wiederholt');
  assert.match(r.ergebnis, /HTTP 503/);
  const netz = new Caldav();
  netz.stoerung = () => ({ status: -1, text: 'Zeitüberschreitung' });
  assert.equal(aufruf(abgleich(), { server: netz, termine: [] }).code, 1);
  r = aufruf(abgleich({ adresse: 'http://kalender.example.org/' }), { server: new Caldav(), termine: [] });
  assert.equal(r.json.stand.ruhen, true);
  assert.match(r.json.stand.text, /https:\/\//);
  r = aufruf(abgleich(), { server: new Caldav(), api: () => ({ status: 403, text: '{"fehler":"Verboten"}' }) });
  assert.deepEqual(r.json.stand, { ok: false, text: 'Ablago liefert die Termine nicht (HTTP 403).' });
});

test('Lange Läufe: Fortsetzung nach dem Zeitbudget, am Ende vollständig', () => {
  const server = new Caldav();
  const termine = Array.from({ length: 40 }, (_, i) => termin(`2027-01-${String((i % 28) + 1).padStart(2, '0')}`, { mappeId: `m-${i}` }));
  const r = bisFertig(abgleich(), { server, termine, schrittMs: 4000 });
  assert.ok(r.aufrufe > 1, 'mehrere Aufrufe');
  assert.equal(r.json.stand.ok, true);
  assert.equal(server.ablago().length, 40);
});

test('Aufräumen: nur eigene Einträge weg, ohne Ablage zu lesen; ohne Kalender nichts zu tun', () => {
  const server = new Caldav();
  aufruf(abgleich(), { server, termine: [termin('2026-12-31'), termin('2027-01-31')] });
  server.eintraege.set('/dav/calendars/lena/ablago/eigener.ics', 'BEGIN:VCALENDAR\r\nUID:eigener\r\nEND:VCALENDAR\r\n');
  let r = aufruf(aufraeumen(), { server, api: () => assert.fail('Aufräumen liest nichts aus Ablago') });
  assert.equal(r.code, 0, r.ergebnis);
  assert.equal(r.ergebnis, 'Aufgeräumt: 2 Einträge entfernt.');
  assert.deepEqual(server.ablago(), []);
  assert.ok(server.eintraege.has('/dav/calendars/lena/ablago/eigener.ics'), 'eigener Eintrag der Person im Kalender „Ablago“ bleibt');
  assert.ok(!server.anfragen.slice(-5).some((x) => x.startsWith('MKCALENDAR')));
  r = aufruf(aufraeumen(), { server: new Caldav(), api: () => assert.fail('liest nichts') });
  assert.equal(r.code, 0);
  assert.equal(r.ergebnis, 'Nichts aufzuräumen.');
  const gestoert = new Caldav();
  gestoert.stoerung = () => ({ status: 401, text: '' });
  assert.equal(aufruf(aufraeumen(), { server: gestoert }).code, 1, 'später noch einmal – Ablago sagt der Person nach dem letzten Versuch Bescheid');
});

test('Aktion „Verbindung prüfen“: legt den Kalender an und sagt, wie viele Einträge drinstehen', () => {
  const server = new Caldav();
  let r = aufruf({ aktion: 'pruefen', einstellungen: einstellungen(), benutzer: benutzer() }, { server, art: 'aktion' });
  assert.equal(r.code, 0, r.ergebnis);
  assert.equal(r.ergebnis, 'Verbindung in Ordnung: Kalender /dav/calendars/lena/ablago/, 0 Einträge von Ablago.');
  r = aufruf({ aktion: 'pruefen', einstellungen: einstellungen({ kennwort: 'falsch' }), benutzer: benutzer({ sprache: 'en' }) }, { server, art: 'aktion' });
  assert.equal(r.code, 1);
  assert.equal(r.ergebnis, 'Login rejected – check user name and app password.');
  assert.ok(!JSON.stringify(r.protokoll).includes('app-kennwort'), 'Kennwort nie im Protokoll');
});

console.log(`${tests} Tests bestanden.`);

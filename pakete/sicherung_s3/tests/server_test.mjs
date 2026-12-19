// Test des gebauten Moduls gegen einen echten S3-kompatiblen Testserver (tests/ci.sh startet versitygw im Container):
// Hochladen am Stück und in Teilen, Abbruch und Wiederholung, Prüfung über die Prüfsumme des Ziels, falsche
// Prüfsumme (unterwegs beschädigt und am Ziel abweichend), verständliche Gründe, Verbindung testen.
//
//   S3_ADRESSE=http://127.0.0.1:7070 S3_ZUGANG=… S3_GEHEIM=… node tests/server_test.mjs
import assert from 'node:assert/strict';
import { aufruf, ereignis, fertig, holAuftrag, letzte, MB, sicherung, signiere, synchronesNetz, test, zurueckholen } from './laeufer.mjs';

const ADRESSE = process.env.S3_ADRESSE, ZUGANG = process.env.S3_ZUGANG, GEHEIM = process.env.S3_GEHEIM;
assert.ok(ADRESSE && ZUGANG && GEHEIM, 'S3_ADRESSE, S3_ZUGANG und S3_GEHEIM fehlen');
const BUCKET = `ablago-test-${Date.now().toString(36)}`;

async function s3(methode, pfad, { kopf = {}, body } = {}) {
  const url = `${ADRESSE}${pfad}`;
  const r = await fetch(url, { method: methode, headers: signiere({ methode, url, kopf, body, zugang: ZUGANG, geheim: GEHEIM }), body });
  return { status: r.status, daten: Buffer.from(await r.arrayBuffer()) };
}
const angelegt = await s3('PUT', `/${BUCKET}`);
assert.equal(angelegt.status, 200, angelegt.daten.toString());

const echt = synchronesNetz();
const einstellungen = (x = {}) => ({ adresse: ADRESSE, bucket: BUCKET, stil: 'Pfad', region: '', zugang: ZUGANG, geheim: GEHEIM, praefix: 'Ablago-Sicherung', teil_mb: 8, voll_mb: 2048, ...x });
/** Umgebung; eingriff(q, body, weiter) darf Anfragen stören oder Antworten ändern. */
const umgebung = (s, eingriff = null) => {
  const anfragen = [];
  return { s, speicher: {}, meldungen: [], erlaubt: ADRESSE, anfragen, netz: (q, b) => (eingriff ? eingriff(q, b, echt) : echt(q, b)) };
};
const objekt = async (key) => s3('GET', `/${BUCKET}/Ablago-Sicherung/${key}`);
const teileIn = (o) => o.anfragen.filter((q) => q.methode === 'PUT' && q.url.includes('partNumber=')).length;

const klein = sicherung(300_000, '2026-11-01_0300-automatisch');
test('am Stück: PutObject mit Prüfsumme, geprüft über die Prüfsumme des Ziels', () => {
  const o = umgebung(klein);
  const r = ereignis(klein.ereignis, einstellungen(), o);
  assert.equal(r.code, 0, r.ergebnis);
  assert.deepEqual(letzte(o), { status: 'geprueft', ziel: `S3 ${ADRESSE}/${BUCKET}/Ablago-Sicherung`, pruefung: 'pruefsumme', bytes: klein.daten.length, gesamt: klein.daten.length });
});
assert.ok((await objekt(klein.meta.datei)).daten.equals(klein.daten), 'am Ziel wie lokal');

const gross = sicherung(20 * MB + 4321, '2026-11-02_0300-automatisch');
test('in Teilen (Multipart) über mehrere Aufrufe, geprüft über die Prüfsumme der Teile (COMPOSITE)', () => {
  const o = umgebung(gross);
  const r = ereignis(gross.ereignis, einstellungen(), { ...o, schrittMs: 20000 });
  assert.equal(r.code, 0, r.ergebnis);
  assert.ok(r.aufrufe > 1, 'Fortsetzung');
  assert.equal(teileIn(o), 3);
  assert.deepEqual([letzte(o).status, letzte(o).pruefung], ['geprueft', 'pruefsumme']);
  assert.ok(!o.anfragen.some((q) => q.methode === 'DELETE' || (q.methode === 'GET' && !q.url.includes('?'))), 'löscht nichts, liest keinen Inhalt');
});
assert.ok((await objekt(gross.meta.datei)).daten.equals(gross.daten), 'am Ziel wie lokal');
assert.deepEqual(JSON.parse((await objekt(`${gross.name}.json`)).daten.toString()), gross.meta, 'Metadaten daneben');

const dritte = sicherung(30 * MB, '2026-11-03_0300-automatisch');
let wiederholung;
test('Abbruch beim Hochladen und Wiederholung an der gespeicherten Stelle', () => {
  let n = 0;
  const o = umgebung(dritte, (q, b, netz) => (q.url.includes('partNumber=') && ++n === 3 ? { status: -4, text: 'Netzfehler: socket hang up' } : netz(q, b)));
  const r = ereignis(dritte.ereignis, einstellungen(), { ...o, schrittMs: 30000 });
  assert.equal(r.code, 1);
  assert.equal(letzte(o).status, 'laeuft');
  assert.match(letzte(o).grund, /nicht erreichbar.*neuer Versuch folgt/);
  assert.ok(r.daten.weiter?.versatz > 0, 'Stand gespeichert');
  const vor = teileIn(o);
  const w = ereignis(r.daten, einstellungen(), { ...o, schrittMs: 30000 });
  assert.equal(w.code, 0, w.ergebnis);
  assert.ok(teileIn(o) - vor < 4, 'nicht von vorn');
  assert.deepEqual([letzte(o).status, letzte(o).pruefung], ['geprueft', 'pruefsumme']);
  wiederholung = true;
});
assert.ok(wiederholung && (await objekt(dritte.meta.datei)).daten.equals(dritte.daten), 'am Ziel wie lokal');

const vierte = sicherung(12 * MB, '2026-11-04_0300-automatisch');
test('falsche Prüfsumme unterwegs: das Ziel lehnt den beschädigten Teil ab, die Wiederholung lädt ihn neu', () => {
  let einmal = true;
  const o = umgebung(vierte, (q, b, netz) => {
    if (einmal && q.url.includes('partNumber=2')) { einmal = false; const x = Buffer.from(b); x[1000] ^= 0xff; return netz(q, x); }
    return netz(q, b);
  });
  const r = ereignis(vierte.ereignis, einstellungen(), o);
  assert.equal(r.code, 1, r.ergebnis);
  assert.match(letzte(o).grund, /beschädigt ankamen/);
  assert.ok(!letzte(o).endgueltig);
  assert.equal(ereignis(r.daten, einstellungen(), o).code, 0);
  assert.deepEqual([letzte(o).status, letzte(o).pruefung], ['geprueft', 'pruefsumme']);
});

const fuenfte = sicherung(9 * MB, '2026-11-05_0300-automatisch');
test('falsche Prüfsumme am Ziel: fehlgeschlagen (endgültig), beim nächsten Versuch neu hochgeladen und geprüft', () => {
  let verfaelschen = true;
  const o = umgebung(fuenfte, (q, b, netz) => {
    const r = netz(q, b);
    if (verfaelschen && q.url.endsWith('?attributes=') && r.status === 200) {
      const t = r.bytes.toString().replace(/<ChecksumSHA256>(.)/, (_, c) => `<ChecksumSHA256>${c === 'A' ? 'B' : 'A'}`);
      return { status: 200, text: t };
    }
    return r;
  });
  const f = ereignis(fuenfte.ereignis, einstellungen(), o);
  assert.equal(f.code, 2);
  assert.equal(letzte(o).status, 'fehlgeschlagen');
  assert.equal(letzte(o).endgueltig, true);
  assert.match(letzte(o).grund, /Prüfsumme am Ziel weicht ab/);
  verfaelschen = false;
  const vor = teileIn(o);
  assert.equal(ereignis(f.daten, einstellungen(), o).code, 0);
  assert.equal(teileIn(o) - vor, 2, 'neu hochgeladen');
  assert.deepEqual([letzte(o).status, letzte(o).pruefung], ['geprueft', 'pruefsumme']);
});

test('verständliche Gründe vom echten Server: Secret falsch, Access Key unbekannt, Bucket fehlt', () => {
  const s = sicherung(1000, '2026-11-06_0300-automatisch');
  const grund = (x) => { const o = umgebung(s); const r = ereignis(s.ereignis, einstellungen(x), o); assert.equal(r.code, 2, r.ergebnis); return letzte(o).grund; };
  assert.match(grund({ geheim: 'falsch-falsch-falsch' }), /Secret Key ist falsch/);
  assert.match(grund({ zugang: 'unbekannt' }), /Access Key kennt das Ziel nicht/);
  assert.match(grund({ bucket: `${BUCKET}-fehlt` }), /gibt es am Ziel nicht/);
});

test('Verbindung testen: in Ordnung, ohne ein Objekt anzulegen; Bucket fehlt: verständlich', () => {
  const o = { ...umgebung(klein), art: 'aktion' };
  const r = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen() }, o);
  assert.equal(r.code, 0, r.ergebnis);
  assert.match(r.ergebnis, /Verbindung in Ordnung .*Hochladen erlaubt/);
  const r2 = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen({ bucket: `${BUCKET}-fehlt` }) }, o);
  assert.equal(r2.code, 1);
  assert.match(r2.ergebnis, /gibt es am Ziel nicht/);
});
test('zurückholen: auflisten (ListObjectsV2) mit .json, neueste zuerst; holen in Stücken, unverändert', () => {
  const o = { ...umgebung(klein), art: 'aktion' };
  const l = aufruf(holAuftrag(einstellungen(), { auftrag: 'auflisten' }), o);
  assert.equal(l.code, 0, l.ergebnis);
  const liste = JSON.parse(l.ergebnis);
  assert.equal(liste.ziel, `S3 ${ADRESSE}/${BUCKET}/Ablago-Sicherung`);
  assert.deepEqual(liste.sicherungen.map((x) => x.name), [fuenfte.name, vierte.name, dritte.name, gross.name, klein.name]);
  assert.deepEqual(liste.sicherungen.find((x) => x.name === gross.name).meta, gross.meta);
  const h = zurueckholen(gross, einstellungen(), { ...umgebung(gross), schrittMs: 30000 });
  assert.equal(h.code, 0, h.ergebnis);
  assert.ok(h.h.teil.equals(gross.daten), 'unverändert');
  assert.ok(h.aufrufe > 1, 'über mehrere Aufrufe');
});

// Minimale Rechte wie im README: ein eigener Benutzer, dem eine Bucket-Policy nur Hochladen, Prüfen und die Teile
// eines eigenen Uploads erlaubt – kein Löschen, kein Auflisten (tests/ci.sh legt ihn an).
const NUR = process.env.S3_NUR_ZUGANG, NUR_GEHEIM = process.env.S3_NUR_GEHEIM;
if (NUR) {
  const policy = { Version: '2012-10-17', Statement: [{ Effect: 'Allow', Principal: { AWS: [NUR] },
    Action: ['s3:PutObject', 's3:GetObject', 's3:GetObjectAttributes', 's3:ListMultipartUploadParts'], Resource: [`arn:aws:s3:::${BUCKET}/Ablago-Sicherung/*`] }] };
  const gesetzt = await s3('PUT', `/${BUCKET}?policy=`, { body: Buffer.from(JSON.stringify(policy)) });
  assert.ok(gesetzt.status < 300, gesetzt.daten.toString());
  const sechste = sicherung(12 * MB, '2026-11-07_0300-automatisch');
  test('minimale Rechte (Policy aus dem README): hochladen in Teilen und prüfen geht', () => {
    const o = umgebung(sechste);
    const r = ereignis(sechste.ereignis, einstellungen({ zugang: NUR, geheim: NUR_GEHEIM }), o);
    assert.equal(r.code, 0, r.ergebnis);
    assert.deepEqual([letzte(o).status, letzte(o).pruefung], ['geprueft', 'pruefsumme']);
    const t = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen({ zugang: NUR, geheim: NUR_GEHEIM }) }, { ...o, art: 'aktion' });
    assert.equal(t.code, 0, t.ergebnis);
    assert.match(t.ergebnis, /Hochladen erlaubt\. Den Probe-Upload aufzugeben ist nicht erlaubt/);
  });
  const als = async (methode, pfad) => {
    const url = `${ADRESSE}${pfad}`;
    return (await fetch(url, { method: methode, headers: signiere({ methode, url, zugang: NUR, geheim: NUR_GEHEIM }) })).status;
  };
  assert.equal(await als('DELETE', `/${BUCKET}/Ablago-Sicherung/${sechste.meta.datei}`), 403, 'mit diesen Rechten nicht löschbar');
  assert.equal(await als('GET', `/${BUCKET}?list-type=2`), 403, 'nicht auflistbar');
  assert.equal(await als('PUT', `/${BUCKET}?policy=`), 403, 'Policy nicht änderbar');
  assert.ok((await objekt(sechste.meta.datei)).daten.equals(sechste.daten), 'am Ziel wie lokal');
  console.log('# Löschen, Auflisten und Policy ändern mit dem Sicherungs-Schlüssel: abgelehnt (403)');
  test('minimale Rechte ohne s3:ListBucket: auflisten verständlich abgelehnt, holen geht', () => {
    const o = { ...umgebung(sechste), art: 'aktion' };
    const l = aufruf(holAuftrag(einstellungen({ zugang: NUR, geheim: NUR_GEHEIM }), { auftrag: 'auflisten' }), o);
    assert.equal(l.code, 1);
    assert.match(l.ergebnis, /s3:ListBucket/);
    const h = zurueckholen(sechste, einstellungen({ zugang: NUR, geheim: NUR_GEHEIM }), umgebung(sechste));
    assert.equal(h.code, 0, h.ergebnis);
    assert.ok(h.h.teil.equals(sechste.daten));
  });
  // Zum Zurückholen (README): dazu s3:ListBucket für den Bucket – löschen und Policy ändern bleiben verboten.
  policy.Statement.push({ Effect: 'Allow', Principal: { AWS: [NUR] }, Action: ['s3:ListBucket'], Resource: [`arn:aws:s3:::${BUCKET}`] });
  const mitListe = await s3('PUT', `/${BUCKET}?policy=`, { body: Buffer.from(JSON.stringify(policy)) });
  assert.ok(mitListe.status < 300, mitListe.daten.toString());
  test('mit s3:ListBucket (README, zum Zurückholen): auflisten geht', () => {
    const o = { ...umgebung(sechste), art: 'aktion' };
    const l = aufruf(holAuftrag(einstellungen({ zugang: NUR, geheim: NUR_GEHEIM }), { auftrag: 'auflisten' }), o);
    assert.equal(l.code, 0, l.ergebnis);
    assert.ok(JSON.parse(l.ergebnis).sicherungen.some((x) => x.name === sechste.name && x.meta?.sha256 === sechste.meta.sha256));
  });
  assert.equal(await als('DELETE', `/${BUCKET}/Ablago-Sicherung/${sechste.meta.datei}`), 403, 'auch mit ListBucket nicht löschbar');
} else console.log('# S3_NUR_ZUGANG fehlt – Test mit minimalen Rechten übersprungen');

const test_objekt = await objekt('.ablago-verbindungstest');
assert.equal(test_objekt.status, 404, 'Verbindung testen legt kein Objekt an');

echt.ende();
fertig();

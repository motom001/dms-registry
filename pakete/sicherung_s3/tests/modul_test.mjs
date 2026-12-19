// Test des gebauten Moduls (code/modul.wasm) mit einer Nachbildung des DMS und eines S3-Servers im Speicher, der
// jede Unterschrift (SigV4) unabhängig nachrechnet, Prüfsummen (x-amz-checksum-sha256) prüft und Rechte wie eine
// Bucket-Policy vergibt. Jeder Aufruf mit frischem Speicher – wie im Paket-Läufer. Den echten S3-Testserver prüft
// tests/server_test.mjs (tests/ci.sh).
//
//   node tests/modul_test.mjs
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { aufruf, b64sha, ereignis, fertig, holAuftrag, letzte, MB, pruefeSignatur, sha, sicherung, test, zurueckholen } from './laeufer.mjs';

const BASIS = 'https://s3.example.org';
const ZUGANG = 'ablago-sicherung', GEHEIM = 'erfundenes-geheimnis-123';

/* ---------- S3-Server im Speicher ---------- */

const xmlFehler = (status, code, meldung, mehr = '') => ({ status, text: `<?xml version="1.0" encoding="UTF-8"?><Error><Code>${code}</Code><Message>${meldung}</Message>${mehr}</Error>` });
const md5 = (b) => `"${createHash('md5').update(b).digest('hex')}"`;

class S3 {
  /**
   * pruefsummen: Das Ziel kennt x-amz-checksum-*; attribute: GetObjectAttributes gibt es; rechte: erlaubte Aktionen
   * (wie in einer Policy, ohne Angabe alles); seite: Teile je Seite bei ListParts; mitAnzahl: „-N“ an der Prüfsumme.
   */
  constructor({ region = 'us-east-1', pruefsummen = true, attribute = true, rechte = null, seite = 1000, mitAnzahl = true, virtuell = false } = {}) {
    Object.assign(this, { region, pruefsummen, attribute, rechte, seite, mitAnzahl, virtuell });
    this.buckets = new Set(['ablago']); this.objekte = new Map(); this.uploads = new Map(); this.anfragen = [];
    this.stoerung = null; this.verfaelschen = null; this.voll = false; this.nr = 0;
  }
  antworte(q, body) {
    const u = new URL(q.url);
    const k = Object.fromEntries(Object.entries(q.kopf ?? {}).map(([a, b]) => [a.toLowerCase(), String(b)]));
    const m = q.methode, p = u.searchParams;
    let bucket, key;
    if (this.virtuell) { bucket = u.hostname.split('.')[0]; key = decodeURIComponent(u.pathname.slice(1)); }
    else { const t = u.pathname.slice(1).split('/'); bucket = decodeURIComponent(t[0]); key = t.slice(1).map(decodeURIComponent).join('/'); }
    const aktion = m === 'POST' && p.has('uploads') ? 'CreateMultipartUpload' : m === 'PUT' && p.has('uploadId') ? 'UploadPart'
      : m === 'GET' && p.has('uploadId') ? 'ListParts' : m === 'POST' && p.has('uploadId') ? 'CompleteMultipartUpload'
        : m === 'DELETE' && p.has('uploadId') ? 'AbortMultipartUpload' : m === 'GET' && p.has('attributes') ? 'GetObjectAttributes'
          : m === 'PUT' && key ? 'PutObject' : m === 'GET' && key ? 'GetObject' : m === 'DELETE' ? 'DeleteObject' : m === 'GET' ? 'ListBucket' : m;
    this.anfragen.push(`${aktion} ${key}`);
    if (this.stoerung) { const s = this.stoerung(aktion, key, k, body); if (s) return s; }
    const f = pruefeSignatur(q, body, { [ZUGANG]: GEHEIM }, this.region);
    if (f) return xmlFehler(f[0], f[1], f[2], f[3]);
    const recht = { CreateMultipartUpload: 'PutObject', UploadPart: 'PutObject', CompleteMultipartUpload: 'PutObject', ListParts: 'ListMultipartUploadParts' }[aktion] ?? aktion;
    // Wie bei AWS: GetObjectAttributes braucht zusätzlich s3:GetObject.
    if (this.rechte && (!this.rechte.includes(recht) || (aktion === 'GetObjectAttributes' && !this.rechte.includes('GetObject')))) return xmlFehler(403, 'AccessDenied', 'Access Denied');
    if (!this.buckets.has(bucket)) return xmlFehler(404, 'NoSuchBucket', 'The specified bucket does not exist', `<BucketName>${bucket}</BucketName>`);
    const pruef = k['x-amz-checksum-sha256'];
    if (this.pruefsummen && pruef && body && pruef !== b64sha(body)) return xmlFehler(400, 'BadDigest', 'The SHA256 you specified did not match the calculated checksum.');
    const ort = `${bucket}/${key}`;
    switch (aktion) {
      case 'PutObject': {
        if (this.voll) return xmlFehler(507, 'XMinioStorageFull', 'Storage backend has reached its minimum free drive threshold.');
        this.objekte.set(ort, { daten: Buffer.from(body ?? []), pruef: this.pruefsummen && pruef ? pruef : null, teile: 0 });
        return { status: 200, text: '' };
      }
      case 'CreateMultipartUpload': {
        const id = `upload-${++this.nr}~x/y=`;   // mit Zeichen, die kodiert werden müssen
        this.uploads.set(id, { ort, teile: new Map(), algorithmus: this.pruefsummen ? k['x-amz-checksum-algorithm'] : null });
        return { status: 200, text: `<?xml version="1.0" encoding="UTF-8"?><InitiateMultipartUploadResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Bucket>${bucket}</Bucket><Key>${key}</Key><UploadId>${id.replace(/&/g, '&amp;')}</UploadId></InitiateMultipartUploadResult>` };
      }
      case 'UploadPart': {
        const up = this.uploads.get(p.get('uploadId'));
        if (!up || up.ort !== ort) return xmlFehler(404, 'NoSuchUpload', 'The specified multipart upload does not exist.');
        if (this.voll) return xmlFehler(507, 'XMinioStorageFull', 'Storage backend has reached its minimum free drive threshold.');
        if (up.algorithmus && !pruef) return xmlFehler(400, 'InvalidRequest', 'Checksum Type mismatch occurred.');
        up.teile.set(Number(p.get('partNumber')), { daten: Buffer.from(body), pruef: up.algorithmus ? pruef : null, etag: md5(body) });
        return { status: 200, text: '' };
      }
      case 'ListParts': {
        const up = this.uploads.get(p.get('uploadId'));
        if (!up) return xmlFehler(404, 'NoSuchUpload', 'The specified multipart upload does not exist.');
        const ab = Number(p.get('part-number-marker') ?? 0), max = Math.min(this.seite, Number(p.get('max-parts') ?? 1000));
        const alle = [...up.teile.keys()].sort((a, b) => a - b).filter((n) => n > ab);
        const seite = alle.slice(0, max), weiter = alle.length > max;
        const teile = seite.map((n) => { const t = up.teile.get(n); return `<Part><PartNumber>${n}</PartNumber><ETag>${t.etag.replace(/"/g, '&#34;')}</ETag><Size>${t.daten.length}</Size>${t.pruef ? `<ChecksumSHA256>${t.pruef}</ChecksumSHA256>` : ''}</Part>`; }).join('');
        return { status: 200, text: `<?xml version="1.0" encoding="UTF-8"?><ListPartsResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">${up.algorithmus ? '<ChecksumAlgorithm>SHA256</ChecksumAlgorithm>' : ''}<PartNumberMarker>${ab}</PartNumberMarker><NextPartNumberMarker>${seite.at(-1) ?? ab}</NextPartNumberMarker><MaxParts>${max}</MaxParts><IsTruncated>${weiter}</IsTruncated>${teile}</ListPartsResult>` };
      }
      case 'CompleteMultipartUpload': {
        const up = this.uploads.get(p.get('uploadId'));
        if (!up) return xmlFehler(404, 'NoSuchUpload', 'The specified multipart upload does not exist.');
        const xml = Buffer.from(body).toString();
        const liste = [...xml.matchAll(/<Part><PartNumber>(\d+)<\/PartNumber><ETag>([^<]*)<\/ETag>(?:<ChecksumSHA256>([^<]*)<\/ChecksumSHA256>)?<\/Part>/g)];
        const roh = [];
        for (const [i, [, nr, etag, pr]] of liste.entries()) {
          const t = up.teile.get(Number(nr));
          if (!t || t.etag !== etag.replace(/&quot;/g, '"')) return xmlFehler(400, 'InvalidPart', 'One or more of the specified parts could not be found.');
          if (up.algorithmus && pr !== t.pruef) return xmlFehler(400, 'InvalidPart', 'Checksum of a part does not match.');
          if (i < liste.length - 1 && t.daten.length < 5 * MB) return xmlFehler(400, 'EntityTooSmall', 'Your proposed upload is smaller than the minimum allowed object size.');
          roh.push(t);
        }
        const daten = Buffer.concat(roh.map((t) => t.daten));
        const pruefung = up.algorithmus ? `${sha(Buffer.concat(roh.map((t) => Buffer.from(t.pruef, 'base64')))).toString('base64')}-${roh.length}` : null;
        this.objekte.set(ort, { daten, pruef: pruefung, teile: roh.length });
        this.uploads.delete(p.get('uploadId'));
        return { status: 200, text: `<?xml version="1.0" encoding="UTF-8"?><CompleteMultipartUploadResult><Key>${key}</Key>${pruefung ? `<ChecksumSHA256>${pruefung}</ChecksumSHA256>` : ''}</CompleteMultipartUploadResult>` };
      }
      case 'AbortMultipartUpload':
        return this.uploads.delete(p.get('uploadId')) ? { status: 204, text: '' } : xmlFehler(404, 'NoSuchUpload', 'The specified multipart upload does not exist.');
      case 'GetObjectAttributes': {
        if (!this.attribute) return xmlFehler(501, 'NotImplemented', 'A header you provided implies functionality that is not implemented');
        const o = this.objekte.get(ort);
        if (!o) return xmlFehler(404, 'NoSuchKey', 'The specified key does not exist.');
        let pr = o.pruef;
        if (pr && !this.mitAnzahl) pr = pr.replace(/-\d+$/, '');
        if (pr && this.verfaelschen) pr = this.verfaelschen(pr);
        return { status: 200, text: `<?xml version="1.0" encoding="UTF-8"?><GetObjectAttributesResponse><ObjectSize>${o.daten.length}</ObjectSize>${o.teile ? `<ObjectParts><TotalPartsCount>${o.teile}</TotalPartsCount></ObjectParts>` : ''}${pr ? `<Checksum><ChecksumSHA256>${pr}</ChecksumSHA256></Checksum>` : ''}</GetObjectAttributesResponse>` };
      }
      case 'GetObject': {
        const o = this.objekte.get(ort);
        if (!o) return xmlFehler(404, 'NoSuchKey', 'The specified key does not exist.');
        const r = /bytes=(\d+)-(\d+)/.exec(k.range ?? '');
        if (!r) return o.daten.length > 10 * MB ? { status: -3, text: 'Antwort zu groß.' } : { status: 200, bytes: o.daten };
        return { status: 206, bytes: o.daten.subarray(Number(r[1]), Number(r[2]) + 1) };
      }
      case 'ListBucket': {
        // ListObjectsV2 mit prefix, delimiter und Seiten (max-keys hier this.seite).
        if (p.get('list-type') !== '2') return xmlFehler(400, 'InvalidArgument', 'Only list-type=2 here.');
        const praefix = p.get('prefix') ?? '', trenner = p.get('delimiter') ?? '';
        const alle = [...this.objekte.keys()].filter((o) => o.startsWith(`${bucket}/`)).map((o) => o.slice(bucket.length + 1))
          .filter((x) => x.startsWith(praefix) && !(trenner && x.slice(praefix.length).includes(trenner))).sort();
        const ab = p.has('continuation-token') ? Number(Buffer.from(p.get('continuation-token'), 'base64').toString()) : 0;
        const seite = alle.slice(ab, ab + this.seite), weiter = ab + this.seite < alle.length;
        const inhalt = seite.map((x) => `<Contents><Key>${x.replace(/&/g, '&amp;')}</Key><Size>${this.objekte.get(`${bucket}/${x}`).daten.length}</Size><StorageClass>STANDARD</StorageClass></Contents>`).join('');
        const token = weiter ? `<NextContinuationToken>${Buffer.from(String(ab + this.seite)).toString('base64')}</NextContinuationToken>` : '';
        return { status: 200, text: `<?xml version="1.0" encoding="UTF-8"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Name>${bucket}</Name><Prefix>${praefix}</Prefix><KeyCount>${seite.length}</KeyCount><IsTruncated>${weiter}</IsTruncated>${token}${inhalt}</ListBucketResult>` };
      }
      default:
        return xmlFehler(405, 'MethodNotAllowed', 'The specified method is not allowed against this resource.');
    }
  }
}

/* ---------- Umgebung ---------- */

const einstellungen = (x = {}) => ({ adresse: BASIS, bucket: 'ablago', stil: 'Pfad', region: '', zugang: ZUGANG, geheim: GEHEIM, praefix: 'Ablago-Sicherung', teil_mb: 8, voll_mb: 2048, ...x });
const umgebung = (server, s) => ({ server, s, speicher: {}, meldungen: [], erlaubt: BASIS, netz: (q, b) => server.antworte(q, b) });
const ORT = 'ablago/Ablago-Sicherung';
const ZIEL = `S3 ${BASIS}/${ORT}`;
// Die minimale Policy aus dem README (GetObject braucht GetObjectAttributes, wie bei AWS).
const MINIMAL = ['PutObject', 'GetObject', 'ListMultipartUploadParts', 'GetObjectAttributes'];

test('in Teilen hochladen (Multipart) über mehrere Aufrufe, mit minimalen Rechten, geprüft über die Prüfsumme des Ziels', () => {
  const server = new S3({ rechte: MINIMAL }); const s = sicherung(20 * MB + 12345); const o = umgebung(server, s);
  const r = ereignis(s.ereignis, einstellungen(), { ...o, schrittMs: 20000 });
  assert.equal(r.code, 0, r.ergebnis);
  assert.ok(r.aufrufe > 1, 'Fortsetzung');
  assert.ok(server.objekte.get(`${ORT}/${s.meta.datei}`).daten.equals(s.daten));
  const json = JSON.parse(server.objekte.get(`${ORT}/${s.name}.json`).daten.toString());
  assert.deepEqual(json, s.meta, 'schlanke Metadaten ohne name');
  assert.deepEqual(letzte(o), { status: 'geprueft', ziel: ZIEL, pruefung: 'pruefsumme', bytes: s.daten.length, gesamt: s.daten.length });
  assert.ok(o.meldungen.some((m) => m.status === 'laeuft' && m.bytes > 0 && m.bytes < s.daten.length), 'Fortschritt');
  assert.equal(server.anfragen.filter((a) => a.startsWith('UploadPart')).length, 3, 'drei Teile');
  assert.ok(!server.anfragen.some((a) => /^(GetObject |DeleteObject|ListBucket|AbortMultipartUpload)/.test(a)), 'liest, listet und löscht nichts');
  assert.ok(!JSON.stringify(o.meldungen).includes(GEHEIM), 'kein Secret in den Meldungen');
  assert.deepEqual(Object.entries(o.speicher).filter(([, v]) => v), [], 'Speicher wieder leer');
  assert.ok(Object.keys(o.speicher).every((k) => ['upload', 'neu', 'voll_am'].includes(k)), 'feste Schlüssel – der Speicher wächst nicht je Sicherung');
});

test('kleine Sicherung: ein PutObject mit x-amz-checksum-sha256, geprüft', () => {
  const server = new S3({ rechte: MINIMAL }); const s = sicherung(300_000); const o = umgebung(server, s);
  const r = ereignis(s.ereignis, einstellungen(), o);
  assert.equal(r.code, 0, r.ergebnis);
  assert.deepEqual(server.anfragen.map((a) => a.split(' ')[0]), ['PutObject', 'PutObject', 'GetObjectAttributes']);
  assert.equal(server.objekte.get(`${ORT}/${s.meta.datei}`).pruef, Buffer.from(s.meta.sha256, 'hex').toString('base64'));
  assert.equal(letzte(o).status, 'geprueft');
  assert.equal(letzte(o).pruefung, 'pruefsumme');
});

test('Netz bricht beim Hochladen ab: „läuft“ mit Grund, Wiederholung macht an der gespeicherten Stelle weiter', () => {
  const server = new S3(); const s = sicherung(30 * MB); const vorher = Buffer.from(s.daten); const o = umgebung(server, s);
  let teile = 0;
  server.stoerung = (a) => (a === 'UploadPart' && ++teile === 3 ? { status: -4, text: 'Netzfehler: socket hang up' } : null);
  const r = ereignis(s.ereignis, einstellungen(), { ...o, schrittMs: 30000 });
  assert.equal(r.code, 1);
  assert.match(r.ergebnis, /nicht erreichbar.*neuer Versuch folgt/);
  assert.equal(letzte(o).status, 'laeuft');
  assert.ok(!letzte(o).endgueltig);
  assert.ok(r.daten.weiter && r.daten.weiter.versatz > 0, 'Stand war gespeichert');
  const vor = server.anfragen.length;
  const w = ereignis(r.daten, einstellungen(), { ...o, schrittMs: 30000 });
  assert.equal(w.code, 0, w.ergebnis);
  const danach = server.anfragen.slice(vor);
  assert.ok(danach.filter((a) => a.startsWith('UploadPart')).length < 4, 'nicht von vorn');
  assert.ok(!danach.includes('CreateMultipartUpload ' + `Ablago-Sicherung/${s.meta.datei}`), 'derselbe Upload');
  assert.ok(server.objekte.get(`${ORT}/${s.meta.datei}`).daten.equals(s.daten));
  assert.ok(s.daten.equals(vorher), 'lokal unverändert');
  assert.equal(letzte(o).status, 'geprueft');
});

test('Abbruch vor der ersten Fortsetzung: die Wiederholung nimmt den gemerkten Upload statt eines neuen', () => {
  const server = new S3(); const s = sicherung(17 * MB); const o = umgebung(server, s);
  let teile = 0;
  server.stoerung = (a) => (a === 'UploadPart' && ++teile === 2 ? { status: 503, text: '<Error><Code>SlowDown</Code><Message>Please reduce your request rate.</Message></Error>' } : null);
  const r = ereignis(s.ereignis, einstellungen(), o);
  assert.equal(r.code, 1);
  assert.match(letzte(o).grund, /überlastet.*neuer Versuch folgt/);
  assert.equal(ereignis(r.daten, einstellungen(), o).code, 0);
  assert.equal(server.anfragen.filter((a) => a.startsWith('CreateMultipartUpload')).length, 1);
  assert.equal(letzte(o).status, 'geprueft');
});

test('falsche Prüfsumme: Teil kommt beschädigt an → das Ziel lehnt ab, neuer Versuch; Ziel nennt eine andere Prüfsumme → fehlgeschlagen, neu hochgeladen', () => {
  const server = new S3(); const s = sicherung(9 * MB); const o = umgebung(server, s);
  // Unterwegs verfälscht: Inhalt anders als die angegebene Prüfsumme (der Server rechnet nach).
  let einmal = true;
  const echt = server.antworte.bind(server);
  server.antworte = (q, b) => {
    if (einmal && q.methode === 'PUT' && q.url.includes('partNumber=2')) { einmal = false; const x = Buffer.from(b); x[5] ^= 1; return echt(q, x); }
    return echt(q, b);
  };
  const r = ereignis(s.ereignis, einstellungen(), o);
  assert.equal(r.code, 1, 'vorübergehend');
  assert.match(letzte(o).grund, /beschädigt ankamen/);
  assert.equal(ereignis(r.daten, einstellungen(), o).code, 0);
  assert.equal(letzte(o).status, 'geprueft');
  // Das Ziel nennt eine andere Prüfsumme als erwartet.
  const o2 = umgebung(new S3(), s);
  o2.server.verfaelschen = (p) => `A${p.slice(1)}`;
  const f = ereignis(s.ereignis, einstellungen(), o2);
  assert.equal(f.code, 2, 'endgültig');
  assert.equal(letzte(o2).status, 'fehlgeschlagen');
  assert.match(letzte(o2).grund, /Prüfsumme am Ziel weicht ab/);
  assert.equal(o2.speicher.neu, s.name);
  o2.server.verfaelschen = null;
  const vor = o2.server.anfragen.filter((a) => a.startsWith('UploadPart')).length;
  assert.equal(ereignis(f.daten, einstellungen(), o2).code, 0);
  assert.equal(o2.server.anfragen.filter((a) => a.startsWith('UploadPart')).length, vor + 2, 'neu hochgeladen');
  assert.equal(letzte(o2).status, 'geprueft');
});

test('Prüfsumme ohne „-N“, Anzahl unter ObjectParts; ListParts über mehrere Seiten', () => {
  const server = new S3({ mitAnzahl: false, seite: 2 }); const s = sicherung(26 * MB); const o = umgebung(server, s);
  const r = ereignis(s.ereignis, einstellungen({ teil_mb: 5 }), o);
  assert.equal(r.code, 0, r.ergebnis);
  assert.equal(server.anfragen.filter((a) => a.startsWith('ListParts')).length, 3);
  assert.equal(letzte(o).pruefung, 'pruefsumme');
});

test('Ziel ohne Prüfsummen bzw. ohne GetObjectAttributes: zurücklesen (vollständig bzw. Stichproben); ohne Leserecht ehrlich „hochgeladen“', () => {
  const s = sicherung(12 * MB);
  const o = umgebung(new S3({ pruefsummen: false }), s);
  assert.equal(ereignis(s.ereignis, einstellungen(), o).code, 0);
  assert.deepEqual([letzte(o).status, letzte(o).pruefung], ['geprueft', 'pruefsumme']);
  assert.ok(o.server.anfragen.some((a) => a.startsWith('GetObject ')));
  const o2 = umgebung(new S3({ attribute: false }), s);
  o2.speicher.voll_am = '2026-10-30';
  const r2 = ereignis(s.ereignis, einstellungen({ voll_mb: 10 }), o2);
  assert.equal(r2.code, 0, r2.ergebnis);
  assert.deepEqual([letzte(o2).status, letzte(o2).pruefung], ['geprueft', 'stichprobe']);
  const o3 = umgebung(new S3({ rechte: ['PutObject', 'ListMultipartUploadParts', 'GetObjectAttributes'] }), s);
  assert.equal(ereignis(s.ereignis, einstellungen(), o3).code, 0);
  assert.deepEqual([letzte(o3).status, letzte(o3).pruefung], ['hochgeladen', 'keine']);
});

test('verständliche Gründe: Secret falsch, Access Key unbekannt, Bucket fehlt, Zugriff verweigert, Region, Speicher voll, nicht freigegeben', () => {
  const s = sicherung(100_000);
  const fall = (einst, server = new S3(), mehr = {}) => { const o = { ...umgebung(server, s), ...mehr }; const r = ereignis(s.ereignis, einst, o); return { r, m: letzte(o) }; };
  let x = fall(einstellungen({ geheim: 'falsch' }));
  assert.equal(x.r.code, 2); assert.equal(x.m.endgueltig, true); assert.match(x.m.grund, /Secret Key ist falsch/);
  assert.ok(!x.m.grund.includes('falsch-') && !x.m.grund.includes(GEHEIM));
  x = fall(einstellungen({ zugang: 'unbekannt' }));
  assert.match(x.m.grund, /Access Key kennt das Ziel nicht/);
  x = fall(einstellungen({ bucket: 'fehlt' }));
  assert.match(x.m.grund, /Bucket „fehlt“ gibt es am Ziel nicht/);
  x = fall(einstellungen(), new S3({ rechte: ['GetObject'] }));
  assert.match(x.m.grund, /Zugriff verweigert/);
  x = fall(einstellungen({ region: 'eu-central-1' }));
  assert.match(x.m.grund, /Region passt nicht – das Ziel erwartet „us-east-1“/);
  const voll = new S3(); voll.voll = true;
  x = fall(einstellungen(), voll);
  assert.equal(x.r.code, 2); assert.match(x.m.grund, /Speicher am Ziel ist voll/);
  x = fall(einstellungen(), new S3(), { erlaubt: 'https://anders.example.org' });
  assert.match(x.m.grund, /nicht freigegeben/);
  x = fall(einstellungen({ bucket: '' }));
  assert.equal(x.r.code, 2); assert.match(x.r.ergebnis, /kein Bucket eingetragen/);
});

test('Virtual Host: Bucket im Endpunkt; falsch eingetragen: verständlich', () => {
  const s = sicherung(200_000);
  const server = new S3({ virtuell: true });
  const vh = 'https://ablago.s3.example.org';
  const o = { ...umgebung(server, s), erlaubt: vh };
  assert.equal(ereignis(s.ereignis, einstellungen({ adresse: vh, stil: 'Virtual Host' }), o).code, 0);
  assert.equal(letzte(o).ziel, `S3 ${vh}/Ablago-Sicherung`);
  assert.ok(server.objekte.has(`ablago/Ablago-Sicherung/${s.meta.datei}`));
  const o2 = umgebung(new S3(), s);
  assert.equal(ereignis(s.ereignis, einstellungen({ stil: 'Virtual Host' }), o2).code, 2);
  assert.match(letzte(o2).grund, /steht der Bucket vorn im Endpunkt/);
});

test('Endpunkt mit Port und Pfad, Präfix mit Leerzeichen und Umlaut: Unterschrift stimmt', () => {
  const s = sicherung(100_000);
  const server = new S3();
  const adresse = 'https://nas.example.org:9443/s3';
  // Die Nachbildung prüft hier nur die Unterschrift (mit Port im Host und Pfad vor dem Bucket) und bestätigt alles.
  const o = { ...umgebung(server, s), erlaubt: adresse, netz: (q, b) => { assert.equal(pruefeSignatur(q, b, { [ZUGANG]: GEHEIM }, 'us-east-1'), null); return { status: 200, text: '<GetObjectAttributesResponse><ObjectSize>100000</ObjectSize><Checksum><ChecksumSHA256>' + Buffer.from(s.meta.sha256, 'hex').toString('base64') + '</ChecksumSHA256></Checksum></GetObjectAttributesResponse>' }; } };
  const anfragen = [];
  assert.equal(ereignis(s.ereignis, einstellungen({ adresse, praefix: 'Sicherungen/Familie Müller 2026' }), { ...o, anfragen }).code, 0);
  assert.ok(anfragen.every((q) => q.url.startsWith(`${adresse}/ablago/Sicherungen/Familie%20M%C3%BCller%202026/`)), anfragen[0].url);
  assert.equal(letzte(o).status, 'geprueft');
});

test('zu groß für 10 000 Teile: verständlich', () => {
  const s = sicherung(10);
  const o = umgebung(new S3(), s);
  const gross = { ...s.ereignis, groesse: 10001 * 5 * MB };
  assert.equal(ereignis(gross, einstellungen({ teil_mb: 5 }), o).code, 2);
  assert.match(letzte(o).grund, /höchstens 10000 Teile/);
});

test('Verbindung testen: Upload beginnen, Teile abfragen, aufgeben – ohne Objekt; Gründe verständlich', () => {
  const s = sicherung(10);
  const server = new S3();
  const o = { ...umgebung(server, s), art: 'aktion' };
  const r = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen() }, o);
  assert.equal(r.code, 0, r.ergebnis); assert.match(r.ergebnis, /Verbindung in Ordnung .*Hochladen erlaubt\.$/);
  assert.equal(server.objekte.size, 0); assert.equal(server.uploads.size, 0);
  const minimal = new S3({ rechte: MINIMAL });
  const r2 = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen() }, { ...o, netz: (q, b) => minimal.antworte(q, b) });
  assert.equal(r2.code, 0); assert.match(r2.ergebnis, /Lebensdauer-Regel/);
  assert.match(r2.ergebnis, /Auflisten ist nicht erlaubt \(s3:ListBucket\)/, 'Hinweis fürs Zurückholen');
  const r3 = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen({ geheim: 'x' }) }, o);
  assert.equal(r3.code, 1); assert.match(r3.ergebnis, /Secret Key ist falsch/);
  const ohneListe = new S3({ rechte: ['PutObject'] });
  const r4 = aufruf({ aktion: 'verbindung_testen', einstellungen: einstellungen() }, { ...o, netz: (q, b) => ohneListe.antworte(q, b) });
  assert.equal(r4.code, 1); assert.match(r4.ergebnis, /s3:ListMultipartUploadParts/);
});

/* ---------- Zurückholen (DMS #976, dms-registry #370): Aktion dms:sicherung-holen ---------- */

const LESEN = [...MINIMAL, 'ListBucket'];
const ablegen = (server, x, json = JSON.stringify(x.meta)) => {
  server.objekte.set(`${ORT}/${x.meta.datei}`, { daten: x.daten, pruef: null, teile: 0 });
  if (json !== null) server.objekte.set(`${ORT}/${x.name}.json`, { daten: Buffer.from(json), pruef: null, teile: 0 });
};

test('auflisten: ListObjectsV2 im eigenen Präfix über mehrere Seiten, nur *.dms-sicherung direkt darin, neueste zuerst, meta aus der .json', () => {
  const server = new S3({ rechte: LESEN, seite: 2 });
  const a = sicherung(1000, '2026-11-01_0300-automatisch'), b = sicherung(2000, '2026-11-02_0300-automatisch'), c = sicherung(3000, '2026-10-30_0300-von-hand');
  ablegen(server, a); ablegen(server, b, JSON.stringify({ ...b.meta, zusatz: 'x'.repeat(50) })); ablegen(server, c, 'kein json');
  server.objekte.set(`${ORT}/notizen.txt`, { daten: Buffer.from('x'), pruef: null, teile: 0 });
  server.objekte.set(`${ORT}/Unterordner/2026-09-01_0300-automatisch.dms-sicherung`, { daten: Buffer.from('x'), pruef: null, teile: 0 });
  server.objekte.set('ablago/Anderes/2026-09-02_0300-automatisch.dms-sicherung', { daten: Buffer.from('x'), pruef: null, teile: 0 });
  server.objekte.set(`${ORT}/..dms-sicherung`, { daten: Buffer.from('x'), pruef: null, teile: 0 });
  const o = { ...umgebung(server, a), art: 'aktion' };
  const r = aufruf(holAuftrag(einstellungen(), { auftrag: 'auflisten' }), o);
  assert.equal(r.code, 0, r.ergebnis);
  const liste = JSON.parse(r.ergebnis);
  assert.equal(liste.ziel, ZIEL);
  assert.deepEqual(liste.sicherungen.map((x) => [x.name, x.groesse]), [[b.name, 2000], [a.name, 1000], [c.name, 3000]]);
  assert.deepEqual(liste.sicherungen[1].meta, a.meta);
  assert.deepEqual(liste.sicherungen[0].meta, b.meta, 'nur die Felder, die Ablago braucht');
  assert.ok(!('meta' in liste.sicherungen[2]), 'ohne lesbare .json kein meta');
  assert.ok(server.anfragen.filter((x) => x.startsWith('ListBucket')).length > 1, 'mehrere Seiten');
  assert.ok(server.anfragen.every((x) => /^(ListBucket|GetObject) /.test(x)), 'nur lesen');
  assert.ok(server.anfragen.filter((x) => x.startsWith('GetObject')).every((x) => x.startsWith('GetObject Ablago-Sicherung/') && x.endsWith('.json')));
  // Präfix leer bzw. anderer Ordner ohne Sicherungen: leere Liste.
  const leer = aufruf(holAuftrag(einstellungen({ praefix: 'Gibt-es-nicht' }), { auftrag: 'auflisten' }), o);
  assert.equal(leer.code, 0, leer.ergebnis);
  assert.deepEqual(JSON.parse(leer.ergebnis).sicherungen, []);
  // Virtual Host: Liste am Endpunkt selbst.
  const vh = 'https://ablago.s3.example.org', sv = new S3({ virtuell: true }); ablegen(sv, a);
  const v = aufruf(holAuftrag(einstellungen({ adresse: vh, stil: 'Virtual Host' }), { auftrag: 'auflisten' }), { ...umgebung(sv, a), erlaubt: vh, art: 'aktion' });
  assert.equal(v.code, 0, v.ergebnis);
  assert.deepEqual(JSON.parse(v.ergebnis).sicherungen.map((x) => x.name), [a.name]);
});

test('auflisten ohne s3:ListBucket (minimale Policy zum Hochladen): verständlicher Hinweis aufs README', () => {
  const server = new S3({ rechte: MINIMAL }); const a = sicherung(1000); ablegen(server, a);
  const r = aufruf(holAuftrag(einstellungen(), { auftrag: 'auflisten' }), { ...umgebung(server, a), art: 'aktion' });
  assert.equal(r.code, 1);
  assert.match(r.ergebnis, /nicht auflisten \(s3:ListBucket\).*README/);
  const falsch = aufruf(holAuftrag(einstellungen({ geheim: 'falsch' }), { auftrag: 'auflisten' }), { ...umgebung(server, a), art: 'aktion' });
  assert.match(falsch.ergebnis, /Secret Key ist falsch/);
  assert.ok(!JSON.stringify([r, falsch]).includes(GEHEIM));
});

test('holen: Range-GetObject in Stücken bis 8 MB, über mehrere Aufrufe, unverändert; 409 setzt an der erwarteten Stelle an', () => {
  const server = new S3({ rechte: MINIMAL }); const s = sicherung(20 * MB + 12345); ablegen(server, s);
  const o = umgebung(server, s);
  const r = zurueckholen(s, einstellungen(), { ...o, schrittMs: 30000 });
  assert.equal(r.code, 0, r.ergebnis);
  assert.ok(r.h.teil.equals(s.daten), 'unverändert');
  assert.ok(r.aufrufe > 1, 'Fortsetzung nach der halben Zeitgrenze');
  assert.ok(r.h.stuecke.every((n) => n <= 8 * MB));
  assert.deepEqual(JSON.parse(r.ergebnis), { versatz: s.daten.length });
  assert.ok(server.anfragen.every((x) => x === `GetObject Ablago-Sicherung/${s.meta.datei}`), 'nur die angeforderte Datei, nur lesen');
  const h = { name: s.name, groesse: s.daten.length, teil: Buffer.from(s.daten.subarray(0, 8 * MB)), stuecke: [] };
  const w = aufruf(holAuftrag(einstellungen(), { auftrag: 'holen', name: s.name, datei: s.meta.datei, versatz: 0, groesse: s.daten.length }), { ...o, art: 'aktion', holen: h });
  assert.equal(w.code, 0, w.ergebnis);
  assert.ok(h.teil.equals(s.daten));
  assert.equal(h.stuecke.length, 3, 'erst 409, dann ab 8 MB weiter');
});

test('holen: Pfad-Angriffe und ungültige Aufträge abgewiesen, ohne Netz; fehlt am Ziel oder kein Recht: verständlich', () => {
  const server = new S3(); const s = sicherung(1000); ablegen(server, s);
  const o = umgebung(server, s);
  for (const x of [
    { name: '../Privat/x', datei: '../Privat/x.dms-sicherung' },
    { name: 'a/b', datei: 'a/b.dms-sicherung' },
    { name: '..', datei: '...dms-sicherung' },
    { name: '.versteckt', datei: '.versteckt.dms-sicherung' },
    { name: s.name, datei: `${s.name}.json` },
    { name: s.name, datei: '../../Privat/geheim.dms-sicherung' },
    { name: `${s.name}%2F..`, datei: `${s.name}%2F...dms-sicherung` },
    { name: s.name, datei: s.meta.datei, versatz: -1 },
    { name: s.name, datei: s.meta.datei, versatz: 2000 },
  ]) {
    const h = { name: x.name, groesse: 1000, teil: Buffer.alloc(0), stuecke: [] };
    const r = aufruf(holAuftrag(einstellungen(), { auftrag: 'holen', versatz: 0, groesse: 1000, ...x }), { ...o, art: 'aktion', holen: h });
    assert.equal(r.code, 1, JSON.stringify(x));
    assert.match(r.ergebnis, /Ungültiger Auftrag/);
    assert.equal(h.stuecke.length, 0);
  }
  assert.deepEqual(server.anfragen, [], 'keine Anfrage ans Ziel');
  const anders = sicherung(1000, '2026-12-01_0300-automatisch');
  const r = aufruf(holAuftrag(einstellungen(), { auftrag: 'holen', name: anders.name, datei: anders.meta.datei, versatz: 0, groesse: 1000 }), { ...o, art: 'aktion' });
  assert.equal(r.code, 1);
  assert.match(r.ergebnis, /gibt es am Ziel nicht/);
  const ohne = new S3({ rechte: ['PutObject'] }); ablegen(ohne, s);
  const r2 = zurueckholen(s, einstellungen(), umgebung(ohne, s));
  assert.notEqual(r2.code, 0);
  assert.match(r2.ergebnis, /Zugriff verweigert/);
});

fertig();

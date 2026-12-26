// Test des gebauten Moduls (code/modul.wasm) mit einer kleinen Nachbildung des DMS: Importe dms.* und WASI,
// API-Antworten für eine Post mit einem Sammelscan; Seitenbilder rastert pdftoppm wie im DMS.
//
//   node tests/modul_test.mjs <ordner mit den Beispiel-PDFs aus tests/beispiel.py>
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const hier = dirname(fileURLToPath(import.meta.url));
const ordner = process.argv[2];
if (!ordner) { console.error('Aufruf: node tests/modul_test.mjs <ordner>'); process.exit(2); }
const modul = new WebAssembly.Module(readFileSync(join(hier, '..', 'code', 'modul.wasm')));
const tmp = mkdtempSync(join(tmpdir(), 'trennblatt-'));
const bilder = new Map();

function seite(pdf, nr, dpi) {
  const k = `${pdf}:${nr}:${dpi}`;
  if (!bilder.has(k)) {
    const ziel = join(tmp, `s${bilder.size}`);
    execFileSync('pdftoppm', ['-gray', '-r', String(dpi), '-f', String(nr), '-l', String(nr), '-singlefile', join(ordner, pdf), ziel]);
    bilder.set(k, readFileSync(`${ziel}.pgm`));
  }
  return bilder.get(k);
}
const seitenzahl = (pdf) => Number(/Pages:\s+(\d+)/.exec(execFileSync('pdfinfo', [join(ordner, pdf)]).toString())[1]);

/** Ein Aufruf wie im Paket-Läufer: frischer Speicher, Ereignis rein, Ergebnis und API-Aufrufe raus. */
function lauf({ pdf, probe = false, werte = {}, einstellungen = {}, dokumente = 1, mime = 'application/pdf' }) {
  const aufrufe = [];
  let antwort = new Uint8Array(0), ergebnis = '', protokoll = [];
  const memory = new WebAssembly.Memory({ initial: 256, maximum: 4096 });
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => new TextDecoder().decode(u8().subarray(p, p + l));
  const json = (status, x) => { antwort = new TextEncoder().encode(JSON.stringify(x)); return status; };
  const post = { id: 'post-1', typId: 'typ-post', werte: { stand: 'Neu', richtung: 'Eingehend', kanal: 'Scan', betreff: 'Sammelscan', ...werte } };
  const api = (q) => {
    aufrufe.push(q);
    const { methode, pfad, body } = q;
    let m;
    // Probemodus (Ablago #1004, #1275): nur die Probedatei, alles andere ist gesperrt.
    if (probe && !(methode === 'GET' && pfad.startsWith('/dokumente/dok-1/seiten'))) return json(403, { fehler: 'gesperrt' });
    if (methode === 'GET' && pfad === '/mappen/post-1') return json(200, { mappe: post, dokumente: Array.from({ length: dokumente }, (_, i) => ({ id: i ? `dok-${i + 1}` : 'dok-1' })) });
    if (methode === 'GET' && pfad === '/typen') return json(200, [{ id: 'typ-rechnung', system: null }, { id: 'typ-post', system: 'post' }]);
    if (methode === 'GET' && pfad === '/dokumente/dok-1/seiten') return json(200, { id: 'dok-1', anzahl: seitenzahl(pdf) });
    if (methode === 'GET' && (m = /^\/dokumente\/dok-1\/seiten\/(\d+)\/scan\?dpi=(\d+)$/.exec(pfad))) {
      if (Number(m[1]) > seitenzahl(pdf)) return json(404, { fehler: 'keine Seite' });
      antwort = new Uint8Array(seite(pdf, Number(m[1]), Number(m[2])));
      return 200;
    }
    if (methode === 'POST' && pfad === '/dokumente/dok-1/seiten') {
      // Wie Ablago: je Teil das Hauptdokument, dahinter seine Anlagen (anlageZu); eine Anlage nie am Anfang eines Teils.
      const starts = [0, ...(body.teile ?? [])];
      const anlagen = body.anlagen ?? [];
      if (anlagen.some((a) => starts.includes(a) || a <= 0 || a >= body.seiten.length)) return json(422, { fehler: 'Anlage am Anfang eines Teils' });
      if (anlagen.length && werte.kanal === 'E-Mail') return json(409, { fehler: 'E-Mail' });
      const dokumente = starts.flatMap((s, i) => {
        const bis = starts[i + 1] ?? body.seiten.length;
        return [{ id: `neu-${i + 1}`, anlageZu: null }, ...anlagen.filter((a) => a > s && a < bis).map((_, j) => ({ id: `neu-${i + 1}-anlage-${j + 1}`, anlageZu: `neu-${i + 1}`, anlageNr: j + 1 }))];
      });
      return json(201, { dokumente, posten: starts.map((_, i) => ({ id: `post-neu-${i + 1}` })) });
    }
    if (methode === 'PUT' && (m = /^\/mappen\/([\w-]+)\/hinweise\/([a-z0-9_]+)$/.exec(pfad))) return json(200, { paket: 'trennblatt', schluessel: m[2], text: body.text });
    if (methode === 'PUT' && (m = /^\/dokumente\/([\w-]+)\/archivnummer$/.exec(pfad))) return json(200, { id: m[1], archivnummer: body.archivnummer });
    return json(404, { fehler: `unbekannt: ${methode} ${pfad}` });
  };
  const dms = {
    api: (p, l) => api(JSON.parse(text(p, l))),
    api_binaer: () => 400, netz: () => -1, datei: () => -1,
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => { const n = Math.min(max, antwort.length); u8().set(antwort.subarray(0, n), p); return n; },
    speicher_lesen: () => -1, speicher_schreiben: () => 0,
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; },
    log: (s, p, l) => { protokoll.push(`${s} ${text(p, l)}`); return 0; },
  };
  const dv = () => new DataView(memory.buffer);
  const wasi = {
    fd_write: (fd, iov, n, aus) => { let s = 0; for (let i = 0; i < n; i++) { const p = dv().getUint32(iov + 8 * i, true), l = dv().getUint32(iov + 8 * i + 4, true); protokoll.push(`stdout ${text(p, l)}`); s += l; } dv().setUint32(aus, s, true); return 0; },
    random_get: (p, l) => { u8().fill(4, p, p + l); return 0; },
    clock_time_get: (_id, _p, aus) => { dv().setBigUint64(aus, BigInt(Date.now()) * 1000000n, true); return 0; },
    environ_sizes_get: (a, b) => { dv().setUint32(a, 0, true); dv().setUint32(b, 0, true); return 0; },
    environ_get: () => 0, args_sizes_get: (a, b) => { dv().setUint32(a, 0, true); dv().setUint32(b, 0, true); return 0; }, args_get: () => 0,
    proc_exit: (c) => { throw new Error(`proc_exit ${c}`); },
  };
  const importe = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const i of WebAssembly.Module.imports(modul)) {
    if (i.module === 'wasi_snapshot_preview1') importe.wasi_snapshot_preview1[i.name] = wasi[i.name] ?? (() => 52 /* ENOSYS */);
  }
  const inst = new WebAssembly.Instance(modul, importe);
  inst.exports._initialize?.();
  const ereignis = new TextEncoder().encode(JSON.stringify({
    art: 'dokument.hochgeladen', ...(probe ? { probe: true } : {}), id: 'e-1', versuch: 1, erstellt: new Date().toISOString(),
    daten: { dokument: 'dok-1', mappe: 'post-1', name: pdf, mime, groesse: 1, volltextGeplant: true },
    paket: { id: 'trennblatt', version: '1.0.0' },
    einstellungen: { barcode: 'ABLAGO-TRENNEN', barcode_anlage: 'ABLAGO-ANLAGE', behalten: false, rueckseite: true, kanaele: [], archivnummer: true, dpi: 300, max_seiten: 60, ...einstellungen },
  }));
  const p = inst.exports.dms_puffer(ereignis.length);
  u8().set(ereignis, p);
  const t0 = Date.now();
  const code = inst.exports.dms_ereignis(p, ereignis.length);
  return { code, ergebnis, protokoll, aufrufe, ms: Date.now() - t0 };
}

let fehler = 0;
function pruefe(name, r, erwartet) {
  const teilen = r.aufrufe.find((a) => a.methode === 'POST');
  const asn = r.aufrufe.filter((a) => a.methode === 'PUT' && a.pfad.endsWith('/archivnummer')).map((a) => `${a.pfad.split('/')[2]}=${a.body.archivnummer}`);
  const hinweise = r.aufrufe.filter((a) => a.methode === 'PUT' && a.pfad.includes('/hinweise/')).map((a) => `${a.pfad.split('/')[2]}: ${a.body.text}`);
  const ist = {
    code: r.code,
    seiten: teilen ? teilen.body.seiten.map((s) => s.nr) : null,
    teile: teilen ? teilen.body.teile : null,
    anlagen: teilen?.body.anlagen ?? null,
    asn,
    hinweise,
  };
  const ok = JSON.stringify(ist) === JSON.stringify({ code: 0, seiten: null, teile: null, anlagen: null, asn: [], hinweise: [], ...erwartet });
  if (!ok) { fehler++; console.log(`✗ ${name}: ${JSON.stringify(ist)} – erwartet ${JSON.stringify(erwartet)}\n  ${r.ergebnis}\n  ${r.protokoll.join('\n  ')}`); }
  else console.log(`✓ ${name}: ${r.ergebnis} (${r.ms} ms)`);
}

try {
  pruefe('Sammelscan: 3 Briefe, 2 Trennblätter', lauf({ pdf: 'sammelscan.pdf' }), { seiten: [1, 3, 5], teile: [1, 2], asn: ['neu-2=A-000123'] });
  pruefe('Gescannt, beidseitig, schief, mit Staub', lauf({ pdf: 'sammelscan-gescannt.pdf' }), { seiten: [1, 4, 7, 8], teile: [1, 2], asn: ['neu-2=A-000123'] });
  pruefe('Gescannt mit 150 dpi (ohne Archivnummer)', lauf({ pdf: 'sammelscan-gescannt.pdf', einstellungen: { dpi: 150, archivnummer: false } }), { seiten: [1, 4, 7, 8], teile: [1, 2] });
  pruefe('Trennblatt behalten', lauf({ pdf: 'sammelscan.pdf', einstellungen: { behalten: true } }), { seiten: [1, 2, 3, 4, 5], teile: [1, 3], asn: ['neu-2=A-000123'] });
  pruefe('Leere Rückseite behalten', lauf({ pdf: 'sammelscan-gescannt.pdf', einstellungen: { rueckseite: false, archivnummer: false } }), { seiten: [1, 3, 4, 6, 7, 8], teile: [1, 3] });
  // Seit 1.1.0 (dms #997): leer wie beim Paket Leerseiten, Stufe „vorsichtig“ – eine Bleistiftnotiz bleibt.
  pruefe('Rückseite mit Bleistiftnotiz bleibt', lauf({ pdf: 'rueckseite-notiz.pdf', einstellungen: { archivnummer: false } }), { seiten: [1, 3, 4], teile: [1] });
  pruefe('Ohne Trennblatt: nur Archivnummer', lauf({ pdf: 'ohne-trennblatt.pdf' }), { asn: ['dok-1=A-000123'] });
  pruefe('Anderer Barcode-Inhalt', lauf({ pdf: 'sammelscan.pdf', einstellungen: { barcode: 'ANDERS', archivnummer: false } }), {});
  pruefe('Kanal nicht gewählt', lauf({ pdf: 'sammelscan.pdf', einstellungen: { kanaele: ['Eingangsordner', 'E-Mail-Postfach'] } }), {});
  pruefe('Kanal Eingangsordner gewählt', lauf({ pdf: 'sammelscan.pdf', werte: { kanal: 'Ordner' }, einstellungen: { kanaele: ['Eingangsordner'] } }), { seiten: [1, 3, 5], teile: [1, 2], asn: ['neu-2=A-000123'] });
  pruefe('Post nicht mehr neu', lauf({ pdf: 'sammelscan.pdf', werte: { stand: 'Erledigt' } }), {});
  pruefe('Post mit zwei Dokumenten', lauf({ pdf: 'sammelscan.pdf', dokumente: 2 }), {});
  pruefe('Zu viele Seiten', lauf({ pdf: 'sammelscan.pdf', einstellungen: { max_seiten: 4 } }), {});
  pruefe('Kein PDF', lauf({ pdf: 'sammelscan.pdf', mime: 'image/jpeg' }), {});
  pruefe('Alter Barcode DMS-TRENNEN eingestellt: nur genau der zählt', lauf({ pdf: 'sammelscan.pdf', einstellungen: { barcode: 'DMS-TRENNEN', archivnummer: false } }), {});

  // Anlagen (dms-registry #152): A = Anlagen-Trennblatt, T = Trennblatt.
  const HINWEIS = 'Anlagen-Trennblatt am Anfang – als neues Dokument behandelt';
  pruefe('Nur Hauptdokument', lauf({ pdf: 'nur-hauptdokument.pdf' }), {});
  pruefe('Werkstatt: Hauptdokument + 3 Anlagen', lauf({ pdf: 'werkstatt.pdf' }), { seiten: [1, 3, 5, 7], teile: [], anlagen: [1, 2, 3] });
  pruefe('Werkstatt: A ohne Seiten am Ende fällt weg', lauf({ pdf: 'werkstatt-a-am-ende.pdf' }), { seiten: [1, 3, 5, 7], teile: [], anlagen: [1, 2, 3] });
  pruefe('Werkstatt: Trennblatt behalten gilt auch für A', lauf({ pdf: 'werkstatt.pdf', einstellungen: { behalten: true } }), { seiten: [1, 2, 3, 4, 5, 6, 7], teile: [], anlagen: [1, 3, 5] });
  // Aufkleber auf einer Anlage: die Archivnummer bekommt das Hauptdokument des Teils.
  pruefe('Zwei Dokumente mit je Anlagen', lauf({ pdf: 'zwei-mit-anlagen.pdf' }), { seiten: [1, 3, 5, 7, 9], teile: [2], anlagen: [1, 3, 4], asn: ['neu-2=A-000123'] });
  pruefe('Anfang mit Anlagen-Trennblatt: wie T, Hinweis an der Post', lauf({ pdf: 'anfang-anlage.pdf' }), { seiten: [2, 4, 6], teile: [2], anlagen: [1], hinweise: [`post-neu-1: ${HINWEIS}`] });
  pruefe('Anfang mit A, nur ein Brief: nicht geteilt, Hinweis', lauf({ pdf: 'anfang-anlage-ein-brief.pdf' }), { hinweise: [`post-1: ${HINWEIS}`] });
  pruefe('Beidseitiger Scan: leere Rückseiten nach T und A fallen weg', lauf({ pdf: 'werkstatt-gescannt.pdf' }), { seiten: [1, 4, 5, 8, 11], teile: [4], anlagen: [1, 3] });
  pruefe('Beidseitiger Scan, Rückseiten behalten', lauf({ pdf: 'werkstatt-gescannt.pdf', einstellungen: { rueckseite: false } }), { seiten: [1, 3, 4, 5, 7, 8, 10, 11], teile: [6], anlagen: [1, 4] });
  pruefe('Beide Barcodes gleich: ohne Anlagen', lauf({ pdf: 'zwei-mit-anlagen.pdf', einstellungen: { barcode_anlage: 'ablago-trennen' } }), { seiten: [1, 2, 3, 5, 6, 7, 8, 9], teile: [3], asn: ['neu-2=A-000123'] });
  pruefe('Eigener Barcode für Anlagen', lauf({ pdf: 'werkstatt.pdf', einstellungen: { barcode_anlage: 'ANDERS' } }), {});
  pruefe('E-Mail-Postfach: nie teilen', lauf({ pdf: 'werkstatt.pdf', werte: { kanal: 'E-Mail' } }), {});
  pruefe('E-Mail-Postfach auch, wenn als Kanal gewählt', lauf({ pdf: 'sammelscan.pdf', werte: { kanal: 'E-Mail' }, einstellungen: { kanaele: ['E-Mail-Postfach'] } }), {});

  // Ausprobieren (dms-registry #232): gleiche Erkennung, nur Text; kein Aufruf außer Seiten der Probedatei.
  const probiere = (name, o, zeilen, seiten) => {
    const r = lauf({ ...o, probe: true });
    const ist = r.ergebnis.startsWith('{') ? JSON.parse(r.ergebnis) : { zeilen: [r.ergebnis], seiten: [] };
    const ok = r.code === 0 && r.aufrufe.every((a) => a.methode === 'GET' && a.pfad.startsWith('/dokumente/dok-1/seiten')) &&
      JSON.stringify(ist) === JSON.stringify({ zeilen, seiten: seiten.map(([seite, text]) => ({ seite, text })) });
    if (!ok) { fehler++; console.log(`✗ Ausprobieren, ${name}: Code ${r.code} ${JSON.stringify(ist, null, 1)}`); } else console.log(`✓ Ausprobieren, ${name}`);
  };
  probiere('Sammelscan', { pdf: 'sammelscan.pdf' }, ['2 Trennblätter erkannt. Daraus würden 3 Posts:', 'Post 1: Seite 1', 'Post 2: Seite 3; Archivnummer A-000123', 'Post 3: Seite 5'],
    [[2, 'Trennblatt – fällt weg'], [3, 'Archivnummer-Aufkleber A-000123'], [4, 'Trennblatt – fällt weg']]);
  probiere('Werkstatt gescannt', { pdf: 'werkstatt-gescannt.pdf' },
    ['1 Trennblatt, 2 Anlagen-Trennblätter erkannt. Daraus würden 2 Posts:', 'Post 1: Seite 1; Anlage 1: Seiten 4–5; Anlage 2: Seite 8', 'Post 2: Seite 11'],
    [[2, 'Anlagen-Trennblatt – fällt weg'], [3, 'leere Rückseite – fällt weg'], [6, 'Anlagen-Trennblatt – fällt weg'], [7, 'leere Rückseite – fällt weg'], [9, 'Trennblatt – fällt weg'], [10, 'leere Rückseite – fällt weg']]);
  probiere('Ohne Trennblatt', { pdf: 'ohne-trennblatt.pdf' }, ['Kein Trennblatt erkannt – der Scan bliebe, wie er ist.', 'Archivnummer A-000123 käme an das Dokument.'], [[2, 'Archivnummer-Aufkleber A-000123']]);
  probiere('Zu viele Seiten', { pdf: 'sammelscan.pdf', einstellungen: { max_seiten: 4 } }, ['5 Seiten – mehr als eingestellt, nicht geprüft'], []);
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
if (fehler) { console.log(`${fehler} Fehler`); process.exit(1); }
console.log('Alles gut.');

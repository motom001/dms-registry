// Test des gebauten Moduls (code/modul.wasm) im echten Paket-Läufer (werkzeuge/baukasten/laeufer.mjs), mit
// nachgebildeten API-Antworten für eine Post mit einem Scan; Seitenbilder rastert pdftoppm wie Ablago (Graustufen, PGM).
//
//   node tests/modul_test.mjs <ordner mit den Scans aus tests/scans.py>
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ereignis, ladeModul } from '../../../werkzeuge/baukasten/laeufer.mjs';

const hier = dirname(fileURLToPath(import.meta.url));
const ordner = process.argv[2];
if (!ordner) { console.error('Aufruf: node tests/modul_test.mjs <ordner>'); process.exit(2); }
const modul = ladeModul(join(hier, '..', 'code', 'modul.wasm'));
const tmp = mkdtempSync(join(tmpdir(), 'leerseiten-'));
const bilder = new Map();
const SHA = 'a'.repeat(64);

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

/** Ein Aufruf im Paket-Läufer: Ereignis rein, Ergebnis und API-Aufrufe raus. */
function lauf({ pdf, werte = {}, einstellungen = {}, mime = 'application/pdf', system = 'post', markieren = 200, ohneEinstellung = [] }) {
  const post = { id: 'post-1', typId: 'typ-post', werte: { stand: 'Neu', richtung: 'Eingehend', kanal: 'Scan', betreff: 'Scan', ...werte } };
  const api = ({ methode, pfad }) => {
    let m;
    if (methode === 'GET' && pfad === '/mappen/post-1') return { status: 200, body: { mappe: post, dokumente: [{ id: 'dok-1', sha256: SHA, mime }] } };
    if (methode === 'GET' && pfad === '/typen') return { status: 200, body: [{ id: 'typ-rechnung', system: null }, { id: 'typ-post', system }] };
    if (methode === 'GET' && pfad === '/dokumente/dok-1/seiten') return { status: 200, body: { id: 'dok-1', anzahl: seitenzahl(pdf) } };
    if (methode === 'GET' && (m = /^\/dokumente\/dok-1\/seiten\/(\d+)\/scan\?dpi=(\d+)$/.exec(pfad))) {
      if (Number(m[1]) > seitenzahl(pdf)) return { status: 404, body: { fehler: 'keine Seite' } };
      return { status: 200, body: new Uint8Array(seite(pdf, Number(m[1]), Number(m[2]))) };
    }
    if (methode === 'PUT' && pfad === '/dokumente/dok-1/leerseiten') return { status: markieren, body: { dokument: 'dok-1', sha256: SHA, seiten: seitenzahl(pdf), leerseiten: null, wegfallend: [] } };
    return { status: 404, body: { fehler: `unbekannt: ${methode} ${pfad}` } };
  };
  const einst = { empfindlichkeit: 'vorsichtig', kanaele: ['Scan', 'Eingangsordner', 'Hochgeladen'], max_seiten: 100, ...einstellungen };
  for (const k of ohneEinstellung) delete einst[k];
  return ereignis(modul, {
    art: 'dokument.hochgeladen', id: 'e-1', versuch: 1, erstellt: new Date().toISOString(),
    daten: { dokument: 'dok-1', mappe: 'post-1', name: pdf, mime, groesse: 1, volltextGeplant: true },
    paket: { id: 'leerseiten', version: '1.0.0' },
    einstellungen: einst,
  }, api);
}

let fehler = 0;
/** erwartet: die markierten Seiten (null = nicht markiert) und ggf. der Text des Ergebnisses. */
function pruefe(name, r, seiten, ergebnisMuster) {
  const put = r.aufrufe.find((a) => a.methode === 'PUT');
  const ist = { code: r.code, seiten: put ? put.body.seiten : null, sha: put ? put.body.sha256 === SHA : null };
  const soll = { code: 0, seiten, sha: seiten ? true : null };
  const schreibt = r.aufrufe.filter((a) => a.methode !== 'GET' && !(a.methode === 'PUT' && a.pfad === '/dokumente/dok-1/leerseiten'));
  const ok = JSON.stringify(ist) === JSON.stringify(soll) && !schreibt.length && (!ergebnisMuster || ergebnisMuster.test(r.ergebnis));
  if (!ok) { fehler++; console.log(`✗ ${name}: ${JSON.stringify(ist)} – erwartet ${JSON.stringify(soll)}${schreibt.length ? ` – schreibt sonst: ${JSON.stringify(schreibt)}` : ''}\n  ${r.fehler ?? r.ergebnis}\n  ${r.protokoll.join('\n  ')}`); }
  else console.log(`✓ ${name}: ${r.ergebnis} (${r.ms} ms)`);
}

try {
  // Seiten von scans.pdf: 1 Brief · 2 leer · 3 Lochung + Schatten · 4 Bleistift · 5 Stempel · 6 durchscheinend · 7 Staub · 8 Brief
  pruefe('vorsichtig (Vorgabe): leer, Lochung, Staub – Bleistift, Stempel, Durchscheinendes bleiben', await lauf({ pdf: 'scans.pdf' }), [2, 3, 7], /^3 von 8 Seiten leer \(2, 3, 7\)$/);
  pruefe('normal: dazu durchscheinende Schrift', await lauf({ pdf: 'scans.pdf', einstellungen: { empfindlichkeit: 'normal' } }), [2, 3, 6, 7]);
  pruefe('streng: dazu die Bleistiftnotiz – der Stempel bleibt', await lauf({ pdf: 'scans.pdf', einstellungen: { empfindlichkeit: 'streng' } }), [2, 3, 4, 6, 7]);
  pruefe('Unbekannte Empfindlichkeit wie vorsichtig', await lauf({ pdf: 'scans.pdf', einstellungen: { empfindlichkeit: 'irgendwas' } }), [2, 3, 7]);
  pruefe('Brief ohne Leerseite: nichts markiert', await lauf({ pdf: 'brief.pdf' }), null, /^keine leere Seite \(2 Seiten\)$/);
  pruefe('Ganz leer: markiert (Ablago lässt ein Dokument nie ganz weg)', await lauf({ pdf: 'leer.pdf' }), [1]);
  pruefe('Bild (PNG): eine Seite, Auflösung geschätzt', await lauf({ pdf: 'leer.pdf', mime: 'image/png' }), [1]);
  pruefe('Kanal Eingangsordner (Vorgabe)', await lauf({ pdf: 'scans.pdf', werte: { kanal: 'Ordner' } }), [2, 3, 7]);
  pruefe('Kanal E-Mail nicht in der Vorgabe', await lauf({ pdf: 'scans.pdf', werte: { kanal: 'E-Mail' } }), null, /nicht gewählt/);
  pruefe('Einstellung fehlt: Vorgabe Scan, Eingangsordner, Hochgeladen', await lauf({ pdf: 'scans.pdf', werte: { kanal: 'API' }, ohneEinstellung: ['kanaele'] }), null, /nicht gewählt/);
  pruefe('Kanäle leer: alle', await lauf({ pdf: 'scans.pdf', werte: { kanal: 'E-Mail' }, einstellungen: { kanaele: [] } }), [2, 3, 7]);
  pruefe('Post nicht mehr neu', await lauf({ pdf: 'scans.pdf', werte: { stand: 'Zugeordnet' } }), null, /nicht mehr neu/);
  pruefe('Ausgehende Post', await lauf({ pdf: 'scans.pdf', werte: { richtung: 'Ausgehend' } }), null, /ausgehend/);
  pruefe('Keine Post', await lauf({ pdf: 'scans.pdf', system: null }), null, /keine Post/);
  pruefe('Kein PDF und kein Bild', await lauf({ pdf: 'scans.pdf', mime: 'application/vnd.ms-excel' }), null, /kein PDF/);
  pruefe('Zu viele Seiten', await lauf({ pdf: 'scans.pdf', einstellungen: { max_seiten: 4 } }), null, /mehr als eingestellt/);
  pruefe('Datei inzwischen geändert (409): nichts weiter', await lauf({ pdf: 'scans.pdf', markieren: 409 }), [2, 3, 7], /geändert/);
} finally {
  rmSync(tmp, { recursive: true, force: true });
}
if (fehler) { console.log(`${fehler} Fehler`); process.exit(1); }
console.log('Alles gut.');

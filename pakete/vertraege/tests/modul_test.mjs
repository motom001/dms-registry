// Test des gebauten Moduls (code/modul.wasm) im echten Paket-Läufer (werkzeuge/baukasten/laeufer.mjs):
// Ereignisse mappe.angelegt/geaendert und zeitplan.ausgefuehrt, Mappen mit Werten wie in API v1.
//
//   node tests/modul_test.mjs
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { ereignis, ladeModul } from '../../../werkzeuge/baukasten/laeufer.mjs';

const hier = dirname(fileURLToPath(import.meta.url));
const modul = ladeModul(join(hier, '..', 'code', 'modul.wasm'));
const M = (n) => ({ anzahl: n, einheit: 'monate' });

/** Ein Aufruf im Paket-Läufer: Ereignis rein, Ergebnis und API-Aufrufe raus. */
async function lauf({ art = 'mappe.geaendert', daten = {}, mappen = {}, konflikt = false, einstellungen = { aktiv: true }, speicher = {}, titel = {}, erstellt = '2026-11-10T06:00:00.000Z' }) {
  const geschrieben = {}, hinweise = {};
  const json = (status, body) => ({ status, body });
  const api = (q) => {
    if (q.methode === 'GET' && q.pfad === '/typen') return json(200, [{ id: 't-andere', schluessel: 'haushalt:konto' }, { id: 't-vertrag', schluessel: 'vertraege:vertrag' }]);
    let m = /^\/mappen\/([^/?]+)$/.exec(q.pfad);
    // Wie Ablago (API v1, GET /mappen/{id}): die Mappe unter „mappe“, daneben Dokumente, Notizen, Rechte … (#209)
    if (m && q.methode === 'GET')
      return mappen[m[1]]
        ? json(200, { mappe: { id: m[1], typId: 't-vertrag', geaendert: '2026-11-09T10:00:00.000Z', werte: mappen[m[1]] }, dokumente: [], notizen: [] })
        : json(404, { fehler: 'nicht da' });
    if (m && q.methode === 'PUT') {
      if (konflikt) return json(409, { fehler: 'Konflikt' });
      geschrieben[m[1]] = q.body;
      return json(200, { id: m[1] });
    }
    m = /^\/mappen\?sicht=typ:t-vertrag&von=(\d+)&anzahl=(\d+)$/.exec(q.pfad);
    if (m && q.methode === 'GET') {
      const alle = Object.entries(mappen).map(([id, werte]) => ({ id, typId: 't-vertrag', titel: titel[id] ?? id, geaendert: '2026-11-09T10:00:00.000Z', werte }));
      return json(200, { mappen: alle.slice(Number(m[1]), Number(m[1]) + Number(m[2])), gesamt: alle.length });
    }
    m = /^\/mappen\/([^/?]+)\/hinweise\/gleicher_titel$/.exec(q.pfad);
    if (m && !mappen[m[1]]) return json(404, { fehler: 'nicht da' });
    if (m && ['PUT', 'DELETE'].includes(q.methode)) {
      hinweise[m[1]] = q.methode === 'PUT' ? q.body.text : null;
      return json(200, { ok: true });
    }
    return json(404, { fehler: `unbekannt: ${q.methode} ${q.pfad}` });
  };
  const e = { art, id: 'e-1', versuch: 1, erstellt, daten, paket: { id: 'vertraege', version: '1.0.0' }, einstellungen };
  const r = await ereignis(modul, e, api, speicher);
  return { ...r, aufrufe: r.aufrufe.map((q) => `${q.methode} ${q.pfad}`), geschrieben, hinweise, speicher };
}

let fehler = 0;
function pruefe(name, ok, r) {
  console.log(`${ok ? '✓' : '✗'} ${name}${r?.ergebnis ? `: ${r.ergebnis}` : ''}`);
  if (!ok) { fehler++; console.log(JSON.stringify(r, null, 1).slice(0, 2000)); }
}

const handy = { bezeichnung: 'Handyvertrag Jonas', beginn: '2026-03-15', mindestlaufzeit: M(24), verlaengerung: 'läuft unbefristet weiter',
  kuendigungsfrist: M(1), kuendigung_zum: 'jederzeit', betrag: { betrag: 19.99, waehrung: 'EUR' }, zahlweise: 'monatlich' };

let r = await lauf({ art: 'mappe.angelegt', daten: { mappe: 'v1', typ: 't-vertrag' }, mappen: { v1: handy } });
const w = r.geschrieben.v1?.werte ?? {};
pruefe('Neuer Vertrag: berechnet und geschrieben', r.code === 0 && w.kuendigen_bis === '2028-02-14' && w.fruehestes_ende === '2028-03-14'
  && w.status === 'läuft – kündigen bis 14.02.2028, Ende dann 14.03.2028' && w.pro_monat?.betrag === 19.99 && w.pro_monat?.waehrung === 'EUR' && w.laufzeit_monate === 7, r);
pruefe('Mit stand geschrieben', r.geschrieben.v1?.stand === '2026-11-09T10:00:00.000Z', r);
pruefe('Nur berechnete Felder im PUT', Object.keys(w).every((k) => ['status', 'kuendigen_bis', 'fruehestes_ende', 'naechste_verlaengerung', 'ende', 'laufzeit_monate', 'pro_monat'].includes(k)), r);

r = await lauf({ daten: { mappe: 'v1', typ: 't-vertrag', felder: ['status', 'kuendigen_bis'] }, mappen: { v1: handy } });
pruefe('Nur berechnete Felder geändert: nichts lesen', r.code === 0 && !r.aufrufe.length, r);

const fertig = { ...handy, status: 'läuft – kündigen bis 14.02.2028, Ende dann 14.03.2028', kuendigen_bis: '2028-02-14', fruehestes_ende: '2028-03-14',
  laufzeit_monate: 7, pro_monat: { betrag: 19.99, waehrung: 'EUR' } };
r = await lauf({ daten: { mappe: 'v1', typ: 't-vertrag', felder: ['notiz'] }, mappen: { v1: fertig } });
pruefe('Schon richtig: nichts schreiben', r.code === 0 && !r.aufrufe.some((a) => a.startsWith('PUT')), r);

r = await lauf({ daten: { mappe: 'v1', typ: 't-vertrag', felder: ['gekuendigt_am'] }, mappen: { v1: { ...fertig, gekuendigt_am: '2026-11-10' } } });
pruefe('Gekündigt: Kündigen bis wird leer', r.code === 0 && r.geschrieben.v1?.werte.kuendigen_bis === null && r.geschrieben.v1?.werte.ende === '2028-03-14'
  && r.geschrieben.v1?.werte.status === 'gekündigt zum 14.03.2028 – Bestätigung fehlt noch', r);

r = await lauf({ konflikt: true, daten: { mappe: 'v1', typ: 't-vertrag' }, mappen: { v1: handy } });
pruefe('409: der Mensch gewinnt, kein Fehler', r.code === 0 && r.ergebnis === 'Vertrag unverändert', r);

r = await lauf({ daten: { mappe: 'weg', typ: 't-vertrag' }, mappen: {} });
pruefe('Gelöscht: nichts zu tun', r.code === 0, r);

const viele = {};
for (let i = 0; i < 230; i++) viele[`v${i}`] = { ...handy, beginn: `2025-0${(i % 9) + 1}-01` };
r = await lauf({ art: 'zeitplan.ausgefuehrt', daten: { automatisierung: 'a-1', aufgabe: 'taeglich', datum: '2026-11-10' }, mappen: viele });
pruefe('Täglich: alle Verträge in Seiten', r.code === 0 && Object.keys(r.geschrieben).length === 230 && r.aufrufe.includes('GET /typen')
  && r.aufrufe.filter((a) => a.startsWith('GET /mappen?')).length === 3, r);

r = await lauf({ art: 'zeitplan.ausgefuehrt', daten: { aufgabe: 'taeglich', datum: '2028-05-20' }, mappen: { v1: fertig } });
pruefe('Täglich: Mindestlaufzeit vorbei → jederzeit kündbar', r.geschrieben.v1?.werte.kuendigen_bis === null
  && r.geschrieben.v1?.werte.status === 'läuft – jederzeit kündbar mit 1 Monat, frühestens zum 20.06.2028', r);

r = await lauf({ einstellungen: { aktiv: false }, daten: { mappe: 'v1', typ: 't-vertrag' }, mappen: { v1: handy } });
pruefe('Ausgeschaltet: nichts', r.code === 0 && !r.aufrufe.length, r);

r = await lauf({ daten: { mappe: 'v1', typ: 't-vertrag' }, mappen: { v1: { bezeichnung: 'Ohne alles', mindestlaufzeit: 'kaputt', beginn: '31.12.2026' } } });
pruefe('Kaputte Werte: kein Absturz', r.code === 0, r);

// Derselbe Titel (dms-registry #461): Hinweis an allen Verträgen, die so heißen; er geht, sobald sie sich unterscheiden.
const drei = { v1: fertig, v2: fertig, v3: fertig };
const gleich = { v1: 'Miete – Wohnung 1 – Muster GmbH', v2: 'Miete – Wohnung 1 – Muster GmbH', v3: 'Strom – Stadtwerke' };
r = await lauf({ art: 'mappe.angelegt', daten: { mappe: 'v2', typ: 't-vertrag' }, mappen: drei, titel: gleich });
pruefe('Derselbe Titel: Hinweis an beiden, nicht am dritten', r.code === 0 && Object.keys(r.hinweise).sort().join() === 'v1,v2'
  && r.hinweise.v1.includes('Bezeichnung') && r.speicher.gleicher_titel === '["v1","v2"]', r);
r = await lauf({ daten: { mappe: 'v2', typ: 't-vertrag', felder: ['bezeichnung'] }, mappen: drei, titel: gleich, speicher: { gleicher_titel: '["v1","v2"]' } });
pruefe('Derselbe Titel: nicht noch einmal setzen', r.code === 0 && !Object.keys(r.hinweise).length, r);
r = await lauf({ daten: { mappe: 'v2', typ: 't-vertrag', felder: ['bezeichnung'] }, mappen: drei, titel: { ...gleich, v2: 'Miete – Stellplatz – Muster GmbH' }, speicher: { gleicher_titel: '["v1","v2"]' } });
pruefe('Titel wieder verschieden: Hinweise weg', r.hinweise.v1 === null && r.hinweise.v2 === null && r.speicher.gleicher_titel === '[]', r);
r = await lauf({ daten: { mappe: 'v2', typ: 't-vertrag', felder: ['notiz'] }, mappen: drei, titel: gleich });
pruefe('Feld ohne Einfluss auf den Titel: keine Liste lesen', r.code === 0 && !r.aufrufe.some((a) => a.startsWith('GET /mappen?')), r);
r = await lauf({ art: 'zeitplan.ausgefuehrt', daten: { datum: '2026-11-10' }, mappen: { v1: fertig }, titel: gleich, speicher: { gleicher_titel: '["v1","v2"]' } });
pruefe('Täglich: der andere ist gelöscht – Hinweis weg', r.hinweise.v1 === null && r.speicher.gleicher_titel === '[]', r);

if (fehler) { console.log(`${fehler} Fehler`); process.exit(1); }
console.log('alle Prüfungen bestanden');

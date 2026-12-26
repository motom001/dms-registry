// Test des gebauten Moduls (code/modul.wasm) mit einer kleinen Nachbildung von Ablago: Importe dms.* und WASI,
// Rechnungen und Positionen, Status, Umsatzsteuer, Summenprüfung als Hinweis, zeitplan.ausgefuehrt und die Aktion
// „Als bezahlt markieren“ (dms_aktion mit dms:mappenaktion, #162).
//
//   node tests/modul_test.mjs
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const hier = dirname(fileURLToPath(import.meta.url));
const modul = new WebAssembly.Module(readFileSync(join(hier, '..', 'code', 'modul.wasm')));
const E = (b) => ({ betrag: b, waehrung: 'EUR' });

/** Ein Aufruf wie im Paket-Läufer: frischer Speicher, Ereignis rein, Ergebnis und API-Aufrufe raus. */
// konflikt: so viele PUT auf eine Mappe bekommen 409 (true = alle); ohneHuelle: GET /mappen/{id} in der alten Form ohne „mappe“.
function lauf({ art = 'mappe.geaendert', daten = {}, mappen = {}, konflikt = 0, ohneHuelle = false, einstellungen = { summenpruefung: true }, beruflich = null, speicher = {}, probe = null, erstellt = '2026-11-10T06:00:00.000Z' }) {
  const aufrufe = [], geschrieben = {}, protokoll = [], hinweise = {}, steuerhinweise = {}, angelegt = [], pflicht = {};
  let antwort = new Uint8Array(0), ergebnis = '';
  const memory = new WebAssembly.Memory({ initial: 32, maximum: 4096 });
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => new TextDecoder().decode(u8().subarray(p, p + l));
  const json = (status, x) => { antwort = new TextEncoder().encode(JSON.stringify(x)); return status; };
  const api = (q) => {
    aufrufe.push(`${q.methode} ${q.pfad}`);
    if (q.methode === 'GET' && q.pfad === '/typen') return json(200, [{ id: 't-r', schluessel: 'rechnung_bestellung:rechnung' }, { id: 't-p', schluessel: 'rechnung_bestellung:rechnungsposition' }, { id: 't-s', schluessel: 'rechnung_bestellung:steuerzeile' }]);
    if (q.methode === 'GET' && q.pfad === '/merkmale') return beruflich === null ? json(404, {}) : json(200, { beruflich });
    if (probe && q.pfad.startsWith('/dokumente/d-probe/')) return probe[q.pfad.split('/').pop()] ? json(200, probe[q.pfad.split('/').pop()]) : json(404, {});
    let h = /^\/mappen\/([^/?]+)\/hinweise\/(summe|steuer|pflichtangaben)$/.exec(q.pfad);
    if (h) { ({ summe: hinweise, steuer: steuerhinweise, pflichtangaben: pflicht })[h[2]][h[1]] = q.methode === 'PUT' ? q.body.text : null; return json(200, {}); }
    if (q.methode === 'POST' && q.pfad === '/mappen') {
      const id = `neu-${angelegt.length + 1}`;
      angelegt.push({ id, ...q.body });
      mappen[id] = { typ: q.body.typId, werte: q.body.werte };
      return json(200, { id, typId: q.body.typId, werte: q.body.werte });
    }
    let m = /^\/mappen\/([^/?]+)$/.exec(q.pfad);
    if (m && q.methode === 'GET') {
      if (!mappen[m[1]]) return json(404, { fehler: 'nicht da' });
      // Wie Ablago (API v1, GET /mappen/{id}): die Mappe unter „mappe“, daneben Dokumente, Notizen, Rechte … (#209)
      const mp = { id: m[1], typId: mappen[m[1]].typ, geaendert: '2026-11-09T10:00:00.000Z', werte: mappen[m[1]].werte };
      return json(200, ohneHuelle ? mp : { mappe: mp, dokumente: [], notizen: [], rechte: { R: true, U: true } });
    }
    if (m && q.methode === 'PUT') {
      if (konflikt === true || konflikt > 0) { if (konflikt !== true) konflikt--; return json(409, { fehler: 'Konflikt' }); }
      geschrieben[m[1]] = q.body;
      if (mappen[m[1]]) mappen[m[1]].werte = { ...mappen[m[1]].werte, ...q.body.werte };
      return json(200, { id: m[1] });
    }
    m = /^\/mappen\?sicht=typ:(t-[rps])&von=(\d+)&anzahl=(\d+)$/.exec(q.pfad);
    if (m && q.methode === 'GET') {
      const alle = Object.entries(mappen).filter(([, x]) => x.typ === m[1]).map(([id, x]) => ({ id, typId: x.typ, geaendert: '2026-11-09T10:00:00.000Z', werte: x.werte }));
      m = [null, m[2], m[3]];
      return json(200, { mappen: alle.slice(Number(m[1]), Number(m[1]) + Number(m[2])), gesamt: alle.length });
    }
    return json(404, { fehler: `unbekannt: ${q.methode} ${q.pfad}` });
  };
  const dms = {
    api: (p, l) => api(JSON.parse(text(p, l))),
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => { const n = Math.min(max, antwort.length); u8().set(antwort.subarray(0, n), p); return n; },
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; },
    speicher_lesen: (p, l) => { const w = speicher[text(p, l)]; if (w === undefined) return -1; antwort = new TextEncoder().encode(w); return antwort.length; },
    speicher_schreiben: (p, l, w, wl) => { speicher[text(p, l)] = text(w, wl); return 0; },
    log: (s, p, l) => { protokoll.push(`${s} ${text(p, l)}`); return 0; },
  };
  const importe = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const i of WebAssembly.Module.imports(modul)) if (i.module === 'wasi_snapshot_preview1') importe.wasi_snapshot_preview1[i.name] = () => 52;
  const inst = new WebAssembly.Instance(modul, importe);
  inst.exports._initialize?.();
  const e = new TextEncoder().encode(JSON.stringify({ art, id: 'e-1', versuch: 1, erstellt, daten, paket: { id: 'rechnung_bestellung', version: '1.0.0' }, einstellungen, ...(probe ? { probe: true } : {}) }));
  const p = inst.exports.dms_puffer(e.length);
  u8().set(e, p);
  const code = inst.exports.dms_ereignis(p, e.length);
  return { code, ergebnis, protokoll, aufrufe, geschrieben, hinweise, steuerhinweise, angelegt, mappen, pflicht, speicher };
}

/** Eine Aktion im Menü „Mappe“ wie im Läufer (DMS #1039): dms_aktion mit Eingabe, Antwort per ergebnis(). `ms`: Uhr (oder null). */
function aktion(eingabe, ms = Date.UTC(2026, 10, 11, 9, 30), gelesen = {}) {
  let ergebnis = '', antwort = new Uint8Array(0);
  const memory = new WebAssembly.Memory({ initial: 32, maximum: 4096 });
  const u8 = () => new Uint8Array(memory.buffer);
  const text = (p, l) => new TextDecoder().decode(u8().subarray(p, p + l));
  const aufrufe = [];
  const dms = {
    // gelesen: { 'd1/volltext': { text }, 'd2/erechnung': { positionen } } – alles andere gibt es nicht.
    api: (p, l) => {
      const q = JSON.parse(text(p, l)), x = q.methode === 'GET' ? gelesen[q.pfad.replace('/dokumente/', '')] : undefined;
      aufrufe.push(`${q.methode} ${q.pfad}`);
      antwort = new TextEncoder().encode(JSON.stringify(x ?? {}));
      return x ? 200 : 404;
    },
    antwort_laenge: () => antwort.length,
    antwort_lesen: (p, max) => { const n = Math.min(max, antwort.length); u8().set(antwort.subarray(0, n), p); return n; },
    speicher_lesen: () => -1, speicher_schreiben: () => -1,
    ergebnis: (p, l) => { ergebnis = text(p, l); return 0; }, log: () => 0,
  };
  const importe = { env: { memory }, dms, wasi_snapshot_preview1: {} };
  for (const i of WebAssembly.Module.imports(modul)) if (i.module === 'wasi_snapshot_preview1') importe.wasi_snapshot_preview1[i.name] = () => 52;
  if (ms !== null) importe.wasi_snapshot_preview1.clock_time_get = (_id, _gen, aus) => { new DataView(memory.buffer).setBigUint64(aus, BigInt(ms) * 1000000n, true); return 0; };
  const inst = new WebAssembly.Instance(modul, importe);
  inst.exports._initialize?.();
  const e = new TextEncoder().encode(JSON.stringify({ aktion: 'dms:mappenaktion', kennung: 'k-1', paket: { id: 'rechnung_bestellung' }, einstellungen: {}, ...eingabe }));
  const p = inst.exports.dms_puffer(e.length);
  u8().set(e, p);
  const code = inst.exports.dms_aktion(p, e.length);
  return { code, ergebnis, antwort: ergebnis ? JSON.parse(ergebnis) : null, aufrufe };
}

let fehler = 0;
function pruefe(name, ok, r) {
  console.log(`${ok ? '✓' : '✗'} ${name}${r?.ergebnis ? `: ${r.ergebnis}` : ''}`);
  if (!ok) { fehler++; console.log(JSON.stringify(r, null, 1).slice(0, 2000)); }
}
const basis = () => ({
  r1: { typ: 't-r', werte: { betrag: E(120.8), datum: '2026-11-01', faellig_am: '2026-11-15' } },
  p1: { typ: 't-p', werte: { rechnung: 'r1', beschreibung: 'Schrauben', menge: 3, einzelpreis: E(12.99) } },
  p2: { typ: 't-p', werte: { rechnung: 'r1', beschreibung: 'Arbeit', gesamtpreis: E(80) } },
});

let r = lauf({ art: 'mappe.angelegt', daten: { mappe: 'r1', typ: 't-r' }, mappen: basis() });
pruefe('Rechnung: Status offen', r.code === 0 && r.geschrieben.r1?.werte.status === 'offen – fällig am 15.11.2026', r);
pruefe('Rechnung: Summenhinweis gesetzt', r.hinweise.r1 === 'Die Positionen ergeben 118,97 €, die Rechnung sagt 120,80 €.', r);

r = lauf({ daten: { mappe: 'p1', typ: 't-p', felder: ['menge'] }, mappen: basis() });
pruefe('Position: Gesamtpreis gefüllt, wenn leer', r.geschrieben.p1?.werte.gesamtpreis?.betrag === 38.97 && !('ust_betrag' in (r.geschrieben.p1?.werte ?? {})), r);
pruefe('Position: Summe der Rechnung geprüft', r.hinweise.r1?.startsWith('Die Positionen ergeben'), r);

const passt = basis(); passt.r1.werte.betrag = E(118.97);
r = lauf({ daten: { mappe: 'r1', typ: 't-r', felder: ['betrag'] }, mappen: passt });
pruefe('Summe passt: Hinweis entfernt', r.hinweise.r1 === null, r);

const netto = basis(); netto.p2.werte.ust_satz = 19;
r = lauf({ daten: { mappe: 'p2', typ: 't-p' }, mappen: netto });
pruefe('Position: Umsatzsteuer netto', r.geschrieben.p2?.werte.ust_betrag?.betrag === 15.2 && !('gesamtpreis' in r.geschrieben.p2.werte), r);

const gut = { g1: { typ: 't-r', werte: { betrag: E(-12.5) } } };
r = lauf({ daten: { mappe: 'g1', typ: 't-r', felder: ['notiz'] }, mappen: gut });
pruefe('Gutschrift: Status in Worten, keine Summenprüfung ohne Betragsänderung', r.geschrieben.g1?.werte.status === 'Gutschrift – noch nicht erhalten' && !('g1' in r.hinweise), r);

r = lauf({ art: 'zeitplan.ausgefuehrt', daten: { datum: '2026-11-20' }, mappen: basis() });
pruefe('Täglich: überfällig und Summen', r.geschrieben.r1?.werte.status === 'überfällig seit 15.11.2026' && typeof r.hinweise.r1 === 'string', r);

r = lauf({ einstellungen: { summenpruefung: false }, daten: { mappe: 'r1', typ: 't-r' }, mappen: basis() });
pruefe('Summenprüfung aus: kein Hinweis', !('r1' in r.hinweise) && r.geschrieben.r1, r);

r = lauf({ daten: { mappe: 'weg', typ: 't-r' }, mappen: {} });
pruefe('Gelöscht: nichts zu tun', r.code === 0, r);

// #209: bezahlt gesetzt (ohne daten.typ, wie nach dem Übernehmen aus der Post) → Status „bezahlt am …“
const bezahltBasis = () => ({ r9: { typ: 't-r', werte: { betrag: E(59.9), datum: '2026-11-02', bezahlt_am: '2026-11-18', status: null } } });
r = lauf({ daten: { mappe: 'r9', felder: ['bezahlt_am'] }, mappen: bezahltBasis() });
pruefe('#209: Bezahlt am gesetzt → Status bezahlt', r.code === 0 && r.geschrieben.r9?.werte.status === 'bezahlt am 18.11.2026' && r.ergebnis === 'Rechnung: Status neu', r);
r = lauf({ daten: { mappe: 'r9', typ: 't-r' }, mappen: bezahltBasis(), ohneHuelle: true });
pruefe('#209: alte Antwort ohne Hülle geht weiter', r.geschrieben.r9?.werte.status === 'bezahlt am 18.11.2026', r);
r = lauf({ daten: { mappe: 'r9', typ: 't-r' }, mappen: bezahltBasis(), konflikt: 1 });
pruefe('#209: 409 → neu gelesen, zweiter Versuch gespeichert', r.code === 0 && r.geschrieben.r9?.werte.status === 'bezahlt am 18.11.2026' && r.aufrufe.filter((x) => x === 'GET /mappen/r9').length >= 2 && r.protokoll.some((x) => x.includes('409')), r);
r = lauf({ daten: { mappe: 'r9', typ: 't-r' }, mappen: bezahltBasis(), konflikt: true });
pruefe('#209: 409 zweimal → Fehler im Protokoll, nicht still', r.code === 2 && !r.geschrieben.r9 && r.protokoll.some((x) => x.startsWith('2 ') && x.includes('zweiten Versuch')), r);


// #210 Steuerzeilen: von Hand – leerer Steuerbetrag wird Netto × Satz, Summen an der Rechnung, Hinweis bei Abweichung
const steuerBasis = () => ({
  r5: { typ: 't-r', werte: { betrag: E(400), datum: '2026-11-01' } },
  s1: { typ: 't-s', werte: { rechnung: 'r5', satz: 7, netto: E(100), herkunft: 'von Hand' } },
  s2: { typ: 't-s', werte: { rechnung: 'r5', satz: 19, netto: E(200), steuer: E(38) } },
});
r = lauf({ daten: { mappe: 's1', felder: ['netto'] }, mappen: steuerBasis() });
pruefe('#210: Steuerbetrag aus Netto × Satz', r.code === 0 && r.geschrieben.s1?.werte.steuer?.betrag === 7, r);
pruefe('#210: Summen an der Rechnung', r.geschrieben.r5?.werte.netto_gesamt?.betrag === 300 && r.geschrieben.r5?.werte.ust_gesamt?.betrag === 45, r);
pruefe('#210: Hinweis, wenn Netto + Steuer nicht zum Brutto passen', r.steuerhinweise.r5 === 'Netto und Umsatzsteuer ergeben 345,00 €, die Rechnung sagt 400,00 €.', r);
pruefe('#210: Zeile von Hand – keine Zeilen aus Positionen', !r.angelegt.length, r);

// #210 aus Positionen: je Satz eine Zeile anlegen, Summen gleich mitrechnen
const posBasis = () => ({
  r6: { typ: 't-r', werte: { betrag: E(176.1), datum: '2026-11-01' } },
  p6: { typ: 't-p', werte: { rechnung: 'r6', beschreibung: 'Miete', gesamtpreis: E(100), ust_satz: 19 } },
  p7: { typ: 't-p', werte: { rechnung: 'r6', beschreibung: 'Lieferung', menge: 2, einzelpreis: E(10), ust_satz: 7 } },
  p8: { typ: 't-p', werte: { rechnung: 'r6', beschreibung: 'Service', gesamtpreis: E(30), ust_satz: 19 } },
});
r = lauf({ daten: { mappe: 'p6', typ: 't-p' }, mappen: posBasis(), einstellungen: { summenpruefung: true } });
const z19 = r.angelegt.find((x) => x.werte.satz === 19), z7 = r.angelegt.find((x) => x.werte.satz === 7);
pruefe('#210: zwei Zeilen aus Positionen angelegt', r.code === 0 && r.angelegt.length === 2 && z19?.werte.netto.betrag === 130 && z19.werte.steuer.betrag === 24.7 && z7?.werte.netto.betrag === 20 && z7.werte.steuer.betrag === 1.4 && z19.werte.herkunft === 'aus Positionen' && z19.typId === 't-s', r);
pruefe('#210: Summen aus den neuen Zeilen', r.geschrieben.r6?.werte.netto_gesamt?.betrag === 150 && r.geschrieben.r6?.werte.ust_gesamt?.betrag === 26.1 && r.steuerhinweise.r6 === null, r);
// zweiter Lauf mit den angelegten Zeilen: aktualisieren statt doppelt anlegen; Satz weg → 0
const zweite = r.mappen;
zweite.p8.werte.ust_satz = 7;
r = lauf({ daten: { mappe: 'p8', typ: 't-p' }, mappen: zweite });
pruefe('#210: vorhandene Zeilen aktualisiert, nichts doppelt', !r.angelegt.length && r.geschrieben['neu-1'] && r.geschrieben['neu-2'], r);
pruefe('#210: Werte nach Satzwechsel', r.mappen['neu-1'].werte.netto.betrag + r.mappen['neu-2'].werte.netto.betrag === 150 && r.geschrieben.r6?.werte.ust_gesamt?.betrag === 22.5, r);
r = lauf({ daten: { mappe: 'p6', typ: 't-p' }, mappen: posBasis(), einstellungen: { summenpruefung: true, steuerzeilen_aus_positionen: false } });
pruefe('#210: Einstellung aus – keine Zeilen', !r.angelegt.length, r);
// Mensch ändert eine Zeile „aus Positionen“ → gehört ihm
const dritte = posBasis();
dritte.z1 = { typ: 't-s', werte: { rechnung: 'r6', satz: 19, netto: E(130), steuer: E(24.7), herkunft: 'aus Positionen' } };
r = lauf({ daten: { mappe: 'z1', felder: ['netto'] }, mappen: dritte });
pruefe('#210: geänderte Zeile aus Positionen wird „von Hand“', r.geschrieben.z1?.werte.herkunft === 'von Hand' && !r.angelegt.length, r);

// Aktion „Als bezahlt markieren“ (#162)
const mappe = { id: 'r1', typ: 'rechnung_bestellung:rechnung', titel: 'Stadtwerke – 01.11.2026', werte: { betrag: E(120.8) } };
let a = aktion({ mappenaktion: 'bezahlt', schritt: 1, mappe });
const felder = a.antwort?.dialog?.felder ?? [];
pruefe('Bezahlt: Dialog mit heute als Vorschlag', a.code === 0 && felder[1]?.art === 'datum' && felder[1].standard === '2026-11-11' && felder[1].pflicht && felder[0].text.includes('120,80 €'), a);
a = aktion({ mappenaktion: 'bezahlt', schritt: 1, mappe }, null);
pruefe('Bezahlt: ohne Uhr kein Vorschlag', a.code === 0 && a.antwort?.dialog && !('standard' in a.antwort.dialog.felder[1]), a);
a = aktion({ mappenaktion: 'bezahlt', schritt: 2, mappe, antworten: { am: '2026-11-03' }, stand: null });
pruefe('Bezahlt: Ergebnis setzt bezahlt_am', a.antwort?.ergebnis?.felder?.bezahlt_am === '2026-11-03' && a.antwort.ergebnis.meldung === 'Als bezahlt markiert (03.11.2026).' && !a.aufrufe.length, a);
a = aktion({ mappenaktion: 'bezahlt', schritt: 2, mappe, antworten: { am: 'gestern' } });
pruefe('Bezahlt: kaputtes Datum ändert nichts', a.antwort?.ergebnis && !a.antwort.ergebnis.felder, a);
a = aktion({ mappenaktion: 'gibtsnicht', schritt: 1, mappe });
pruefe('Unbekannte Aktion: Fehler', a.code === 2, a);

// Pflichtangaben (dms#1905): nur beruflich, Hinweis setzen, merken, wieder entfernen
const pflichtBasis = () => ({
  r7: { typ: 't-r', werte: { von: 'o1', an: 'o2', betrag: E(1190), datum: '2026-11-02', rechnungsnummer: 'R-7', gefundene_steuerangabe: 'ustid: DE123456789; satz: 19' } },
  o1: { typ: 't-o', werte: { name: 'Malerbetrieb Beispiel', strasse: 'Musterweg', plz: '12345', ort: 'Musterstadt', art: 'Handwerker' } },
  o2: { typ: 't-o', werte: { name: 'Eigene Firma', strasse: 'Hauptstraße', ort: 'Musterstadt', eigene_organisation: true } },
});
const LEISTUNG = 'Für den Vorsteuerabzug fehlt vielleicht: Leistungsdatum. Ablago prüft nur, ob die Angaben da sind. Keine Steuerberatung.';
const neu7 = (o = {}) => lauf({ art: 'mappe.angelegt', daten: { mappe: 'r7', typ: 't-r' }, mappen: pflichtBasis(), beruflich: true, ...o });
r = neu7();
pruefe('Pflichtangaben: Hinweis gesetzt und gemerkt', r.code === 0 && r.pflicht.r7 === LEISTUNG && r.speicher.pflichtangaben === '["r7"]', r);
for (const [name, o] of [['nicht beruflich', { beruflich: false }], ['älteres Ablago ohne Merkmale', { beruflich: null }], ['ausgeschaltet', { einstellungen: { pflichtangaben: false } }]]) {
  r = neu7(o);
  pruefe(`Pflichtangaben: ${name} – kein Hinweis`, r.code === 0 && !Object.keys(r.pflicht).length, r);
}
const mitWerten = (id, werte) => { const m = pflichtBasis(); Object.assign(m[id].werte, werte); return m; };
r = neu7({ mappen: mitWerten('o1', { eigene_organisation: true, name: 'Eigene Firma' }), });
pruefe('Pflichtangaben: von uns an uns zählt als eingehend', r.pflicht.r7 === LEISTUNG, r);
r = neu7({ mappen: mitWerten('r7', { von: 'o2', an: 'o1' }) });
pruefe('Pflichtangaben: Ausgangsrechnung – nichts', !('r7' in r.pflicht), r);
r = neu7({ mappen: mitWerten('o1', { art: 'Versicherung' }) });
pruefe('Pflichtangaben: Versicherung – nichts', !('r7' in r.pflicht), r);
r = neu7({ mappen: mitWerten('r7', { von: 'geheim', leistungsdatum: 'November 2026' }) });
pruefe('Pflichtangaben: Rechnungssteller nicht lesbar – nichts behauptet', !('r7' in r.pflicht), r);
r = neu7({ mappen: mitWerten('r7', { betrag: E(300) }), einstellungen: { kleinbetrag_bis: 400 } });
pruefe('Pflichtangaben: Grenze aus den Einstellungen', !('r7' in r.pflicht), r);
const nur = (felder, mappen, speicher = {}) => lauf({ daten: { mappe: 'r7', typ: 't-r', felder }, mappen, beruflich: true, speicher });
r = nur(['bezahlt_am'], pflichtBasis());
pruefe('Pflichtangaben: „Bezahlt am“ prüft nicht', !('r7' in r.pflicht) && !r.aufrufe.includes('GET /merkmale'), r);
r = nur(['leistungsdatum'], mitWerten('r7', { leistungsdatum: 'wie Rechnungsdatum' }), { pflichtangaben: '["r7"]' });
pruefe('Pflichtangaben: nachgetragen – Hinweis weg', r.pflicht.r7 === null && r.speicher.pflichtangaben === '[]', r);
const morgens = (o) => lauf({ art: 'zeitplan.ausgefuehrt', daten: { datum: '2026-11-20' }, mappen: pflichtBasis(), beruflich: true, speicher: { pflichtangaben: '["r7","weg"]' }, ...o });
r = morgens({});
pruefe('Pflichtangaben morgens: Hinweis bleibt, gelöschte Rechnung vergessen', r.pflicht.r7 === LEISTUNG && r.speicher.pflichtangaben === '["r7"]', r);
r = morgens({ beruflich: false });
pruefe('Pflichtangaben morgens: ausgeschaltet – aufgeräumt', r.pflicht.r7 === null && r.speicher.pflichtangaben === '[]', r);
r = morgens({ speicher: {} });
pruefe('Pflichtangaben morgens: alte Rechnungen bekommen keinen Hinweis', !('r7' in r.pflicht) && !r.aufrufe.includes('GET /merkmale'), r);

// Rechnungspositionen auslesen (#162): Text, E-Rechnung, Gutschrift, nichts gefunden
const TEXT = { text: 'Schrauben M6 3 Stk 12,99 38,97\nArbeitszeit 2 h 40,00 80,00\nGesamtbetrag 118,97\n' };
const mitDok = (betrag, ...ids) => ({ id: 'r1', typ: 'rechnung_bestellung:rechnung', titel: 'Beispiel', werte: { betrag: betrag === null ? null : E(betrag) }, dokumente: ids.map((id) => ({ id, name: `${id}.pdf`, mime: 'application/pdf' })) });
const auslesen = (m, gelesen, mehr = {}) => aktion({ mappenaktion: 'positionen', schritt: 1, mappe: m, ...mehr }, null, gelesen);
a = auslesen(mitDok(118.97, 'd1'), { 'd1/volltext': TEXT });
let [kopf, wahl] = a.antwort?.dialog?.felder ?? [];
pruefe('Auslesen: Dialog mit Haken und Abgleich', a.code === 0 && kopf?.text.includes('Zusammen 118,97 € – das passt zum Rechnungsbetrag.') && wahl?.optionen[0].name === 'Schrauben M6 · 3 Stk × 12,99 € = 38,97 €' && wahl.standard.join() === 'z1,z2' && a.antwort.stand.dokument === 'd1', a);
const { stand } = a.antwort;
a = auslesen(mitDok(118.97, 'd1'), { 'd1/volltext': TEXT }, { schritt: 2, stand, antworten: { zeilen: ['z2'] } });
let [erste] = a.antwort?.ergebnis?.mappen ?? [];
pruefe('Auslesen: nur Angehaktes anlegen', a.antwort?.ergebnis?.mappen.length === 1 && erste.typ === 'rechnungsposition' && erste.werte.rechnung === 'r1' && erste.werte.beschreibung === 'Arbeitszeit' && erste.werte.menge === 2 && erste.werte.einheit === 'h' && erste.werte.gesamtpreis.betrag === 80 && a.antwort.ergebnis.meldung === '1 Position angelegt.', a);
a = auslesen(mitDok(118.97, 'd1'), { 'd1/volltext': TEXT }, { schritt: 2, stand, antworten: { zeilen: [] } });
pruefe('Auslesen: nichts angehakt', a.antwort?.ergebnis && !a.antwort.ergebnis.mappen, a);
a = auslesen(mitDok(118.97, 'd1'), { 'd1/volltext': { text: 'anders' } }, { schritt: 2, stand, antworten: { zeilen: ['z1'] } });
pruefe('Auslesen: Dokument inzwischen anders – nichts angelegt', a.antwort?.ergebnis?.meldung.includes('noch einmal') && !a.antwort.ergebnis.mappen, a);
const ERECHNUNG = { gutschrift: false, positionen: [{ nr: '1', beschreibung: 'Beratung', menge: 1.5, einheit: 'Std', einzelpreis: 100, gesamt: 150, ustSatz: 19, artikelnummer: 'B-1' }, { beschreibung: 'Fachbuch', menge: 1, gesamt: 20, ustSatz: 7 }] };
a = auslesen(mitDok(199.9, 'd1', 'd2'), { 'd1/volltext': TEXT, 'd2/erechnung': ERECHNUNG });
[kopf, wahl] = a.antwort?.dialog?.felder ?? [];
pruefe('Auslesen: E-Rechnung geht vor und passt mit Umsatzsteuer', kopf?.text.startsWith('Genau aus der E-Rechnung „d2.pdf“') && kopf.text.includes('199,90 € – das passt') && wahl.optionen[0].name === 'Beratung · 1,5 Std × 100,00 € = 150,00 € + 19 % USt', a);
a = auslesen(mitDok(199.9, 'd2'), { 'd2/erechnung': ERECHNUNG }, { schritt: 2, stand: a.antwort.stand, antworten: { zeilen: ['z1', 'z2'] } });
[erste] = a.antwort?.ergebnis?.mappen ?? [];
pruefe('Auslesen: E-Rechnung mit Satz und Artikelnummer', erste?.werte.ust_satz === 19 && erste.werte.artikelnummer === 'B-1' && a.antwort.ergebnis.mappen[1].werte.nr === 2, a);
a = auslesen(mitDok(null, 'd2'), { 'd2/erechnung': { ...ERECHNUNG, gutschrift: true } });
pruefe('Auslesen: Gutschrift als E-Rechnung wird negativ', a.antwort?.dialog?.felder[1].optionen[1].name === 'Fachbuch · −20,00 € + 7 % USt', a);
a = auslesen(mitDok(200, 'd1'), { 'd1/volltext': TEXT });
pruefe('Auslesen: Abweichung wird genannt', a.antwort?.dialog?.felder[0].text.includes('Zusammen 118,97 €, die Rechnung sagt 200,00 €.'), a);
a = auslesen(mitDok(10), {});
pruefe('Auslesen: ohne Dokument', a.antwort?.ergebnis?.meldung.startsWith('An der Rechnung hängt kein Dokument'), a);
a = auslesen(mitDok(10, 'd1'), { 'd1/volltext': { text: '' } });
pruefe('Auslesen: nichts gefunden', a.antwort?.ergebnis?.meldung.startsWith('Keine Positionen gefunden'), a);
r = lauf({ daten: { dokument: 'd-probe', name: 'beleg.pdf' }, probe: { volltext: TEXT } });
pruefe('Ausprobieren: zeigt die Positionen, schreibt nichts', r.code === 0 && JSON.parse(r.ergebnis).zeilen.length === 3 && r.aufrufe.every((x) => x.startsWith('GET /dokumente/')), r);

if (fehler) { console.log(`${fehler} Fehler`); process.exit(1); }
console.log('alle Prüfungen bestanden');

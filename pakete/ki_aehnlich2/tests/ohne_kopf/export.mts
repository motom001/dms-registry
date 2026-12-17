// Messung „ohne Kopf“ (DMS #1712): Satz „Lebensläufe“ mit dem Text aus den PDFs, einmal ganz, einmal ohne Kopf.
// DMS: Ablago-Checkout, SATZ: Ordner demodaten/, AUS: Zielordner. Siehe LIESMICH.md.
import { readFileSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
const { DMS, SATZ, AUS = '.' } = process.env;
const { textOhneKopf } = await import(`${DMS}/shared/src/erkennung/ohne-kopf.ts`);
const { liesSatz, typKennung } = await import(`${DMS}/server/werkzeuge/pruefstand/satz.mjs`);
const { parse } = await import(`${DMS}/node_modules/yaml/dist/index.js`);
const satz = liesSatz(SATZ);
// Haushalt: die Personas (Einträge mit „Stufe“) und ihre Mitbewohner.
const personen = parse(readFileSync(`${SATZ}/gemeinsam/personen.yaml`, 'utf8')) as Record<string, { persona?: string; name: string; mitbewohner?: string[] }>;
const namen = Object.values(personen)
  .filter((p) => /Stufe \d/.test(p.persona ?? ''))
  .flatMap((p) => [p.name, ...(p.mitbewohner ?? [])]);
const ganz: unknown[] = [];
const ohne: unknown[] = [];
for (const d of satz.dokumente) {
  const m = satz.mappen.get(d.erwartung.mappe);
  if (d.erwartung.mappe === 'keine' || !m || !/\.pdf$/.test(d.datei)) continue;
  const text = execFileSync('pdftotext', [d.datei, '-'], { encoding: 'utf8' });
  if (text.replace(/\s/g, '').length < 20) continue;
  const basis = { id: d.id, mappe: d.erwartung.mappe, typ: typKennung(satz, m.typ), titel: d.titel ?? '' };
  ganz.push({ ...basis, text });
  ohne.push({ ...basis, text: textOhneKopf(text, [{ namen }]) });
}
writeFileSync(`${AUS}/satz.json`, JSON.stringify(ganz));
writeFileSync(`${AUS}/satz-ohnekopf.json`, JSON.stringify(ohne));
console.log(ganz.length, 'Dokumente');

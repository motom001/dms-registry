// Misst Zeit und Speicher des gebauten Moduls (Zahlen für das README), ein Kern, je Weg der mittlere von drei Läufen.
//   node tests/messen.mjs [von-nach …]     z. B. de-en en-de fr-de
import { cpus } from 'node:os';
import { rufe } from './modul.mjs';

const ABSATZ = {
  de: 'Für den Zeitraum vom 1. Januar bis zum 31. Dezember 2025 haben wir Ihren Stromverbrauch abgerechnet. Daraus ergibt sich eine Nachzahlung in Höhe von 118,40 €. Bitte überweisen Sie den Betrag bis zum 15. April 2026 auf unser Konto. Der Vertrag verlängert sich um 12 Monate, wenn Sie nicht rechtzeitig kündigen.\n\n',
  en: 'We have calculated your electricity consumption for the period from 1 January to 31 December 2025. This results in an additional payment of €118.40. Please transfer the amount to our account by 15 April 2026. The contract is extended by 12 months unless you cancel it in good time.\n\n',
};
console.log(`${cpus()[0].model}, Node ${process.version}`);
for (const weg of process.argv.length > 2 ? process.argv.slice(2) : ['de-en', 'en-de']) {
  const [von, nach] = weg.split('-');
  for (const zeichen of [200, 2000, 4000]) {
    let text = (ABSATZ[von] ?? '').repeat(20);
    if (!text) text = rufe({ text: ABSATZ.en, von: 'en', nach: von }).text.repeat(20);
    text = text.slice(0, zeichen);
    const r = [0, 1, 2].map(() => rufe({ text, von, nach })).sort((a, b) => a.ms - b.ms)[1];
    console.log(`${weg}  ${zeichen} Zeichen: ${r.fehler ?? `${(r.ms / 1000).toFixed(2)} s, ${r.mb.toFixed(0)} MB`}`);
  }
}

// Tests des gebauten Moduls mit den echten Modellen (nach code/bauen.sh): Übersetzung, geschützte Stellen, Markdown,
// Erkennen der Ausgangssprache, gemischte Texte, Fehler, Zeit und Speicher.
//   node tests/modul_test.mjs [sprache …]     dazu die Zusatzpakete dieser Sprachen (gebaut)
import { rufe } from './modul.mjs';

let fehler = 0;
const pruefe = (name, ok, info = '') => { console.log(`${ok ? 'ok  ' : 'FEHLER'} ${name}${info ? ` – ${info}` : ''}`); if (!ok) fehler++; };
const enthaelt = (t, ...worte) => worte.every((w) => (w instanceof RegExp ? w.test(t) : t.includes(w)));

const BRIEF = `Beispiel Energie GmbH
Musterweg 1
12345 Musterstadt

Kundennummer: 4711-0815          Datum: 12.03.2026

IHRE STROMRECHNUNG

Sehr geehrte Frau Muster,

vielen Dank für Ihr Vertrauen. Für den Zeitraum vom 1. Januar bis zum
31. Dezember 2025 haben wir Ihren Stromverbrauch abgerechnet. Daraus er-
gibt sich eine Nachzahlung in Höhe von 118,40 €, die Sie bitte bis zum
15. April 2026 auf unser Konto überweisen (IBAN DE89 3704 0044 0532 0130 00).

- Ihr neuer Abschlag beträgt 79,00 € im Monat.
- Der Vertrag verlängert sich um 12 Monate, wenn Sie nicht kündigen.

Fragen beantworten wir gern unter service@beispiel-energie.example.

Mit freundlichen Grüßen
Ihr Kundenservice
`;
const ZUSATZ = process.argv.slice(2);

if (!ZUSATZ.length) {
  // 1. Ein ganzer Brief: Sinn, Beträge, Kennungen und Aufbau.
  let r = rufe({ text: BRIEF, von: 'de', nach: 'en' });
  pruefe('Brief Deutsch → Englisch', !r.fehler && r.von === 'de' && enthaelt(r.text, /electricity/i, /December 31|31 December/, '118.40', /April 15|15 April/, /Kind regards|Best regards/i), `${r.ms} ms`);
  pruefe('IBAN, E-Mail und Kundennummer unverändert', enthaelt(r.text, 'DE89 3704 0044 0532 0130 00', 'service@beispiel-energie.example', '4711-0815'));
  pruefe('Überschrift bleibt groß', /^[A-Z ]*ELECTRICITY[A-Z ]*$/m.test(r.text));
  pruefe('Absätze und Listenpunkte bleiben', r.text.split('\n\n').length === BRIEF.split('\n\n').length && (r.text.match(/^- /gm) ?? []).length === 2);
  pruefe('Zeilenumbrüche aus dem Scan trennen keinen Satz', !/\bto\n/.test(r.text) && !r.text.includes('31.\n'));
  r = rufe({ text: 'Please return the signed form by 15 April. Otherwise the contract ends on 30 June 2026.', von: 'en', nach: 'de' });
  pruefe('Englisch → Deutsch', enthaelt(r.text, 'April', /Formular/, /Vertrag/, '30. Juni 2026'), r.text);

  // 2. Markdown aus Notizen.
  const erw = '@[](mappe:0f0e0d0c-0b0a-4908-8706-050403020100)';
  r = rufe({ text: `## Nächste Schritte\n\n- ${erw} anrufen und **sofort kündigen**\n- Siehe [Schreiben der Bank](https://bank.example/a?b=1)\n> Bitte nicht vergessen!`, von: 'de', nach: 'en', format: 'markdown' });
  pruefe('Markdown bleibt erhalten', enthaelt(r.text, /^## \w/, erw, /\*\*[^*]*cancel[^*]*\*\*/i, /\[[^\]]+\]\(https:\/\/bank\.example\/a\?b=1\)/, /^> \w/m), JSON.stringify(r.text));

  // 3. Ausgangssprache.
  r = rufe({ text: 'Wir bestätigen den Eingang Ihrer Kündigung und bitten Sie um die Rückgabe der Schlüssel bis zum Ende des Monats.', nach: 'en' });
  pruefe('Ausgangssprache selbst erkannt', r.von === 'de' && /key/.test(r.text), r.text);
  r = rufe({ text: 'Diesen Absatz gibt es schon auf Deutsch, er bleibt wie er ist und wird nicht angefasst.\n\nWe hereby cancel the contract at the end of the year and ask you to confirm this in writing.', von: 'de', nach: 'de' });
  pruefe('Gemischter Text: nur der fremde Absatz', r.von === 'en' && r.text.startsWith('Diesen Absatz gibt es schon auf Deutsch, er bleibt wie er ist und wird nicht angefasst.\n\n') && /Vertrag/.test(r.text) && !/hereby/.test(r.text), r.text.split('\n\n')[1]);

  // 4. Fehler, die jemand lesen kann.
  r = rufe({ text: 'Hola', von: 'es', nach: 'de' }, { ohne: (n) => n.startsWith('uebersetzen.') });
  pruefe('Fehlendes Zusatzpaket wird genannt', r.fehler === 'Für Spanisch fehlt das Zusatzpaket „Übersetzen – Spanisch“.', r.fehler);
  r = rufe({ text: 'xyz', nach: 'en' });
  pruefe('Nicht erkennbare Sprache', /could not be detected/.test(r.fehler ?? ''));
  r = rufe({ text: 'Привет', von: 'ru', nach: 'de' });
  pruefe('Sprache ohne Modell', /kein Modell/.test(r.fehler ?? ''), r.fehler);

  // 5. Zeit und Speicher mit einem vollen Abschnitt (4000 Zeichen, mehr gibt Ablago je Aufruf nicht).
  const voll = BRIEF.repeat(5).slice(0, 4000);
  r = rufe({ text: voll, von: 'de', nach: 'en' });
  pruefe('4000 Zeichen: höchstens 20 s', !r.fehler && r.ms < 20000, `${r.ms} ms`);
  pruefe('Speicher unter 80 MB', r.mb < 80, `${r.mb.toFixed(0)} MB`);
}

// 6. Zusatzsprachen: aus der Sprache ins Deutsche (über Englisch) und zurück.
const PROBEN = {
  fr: ['Nous vous informons que votre contrat prendra fin le 30 juin 2026. Merci de renvoyer les clés.', /contrat/i, /factur/i],
  es: ['Le informamos de que su contrato finaliza el 30 de junio de 2026. Por favor, devuelva las llaves.', /contrato/i, /factura/i],
  it: ['La informiamo che il suo contratto termina il 30 giugno 2026. La preghiamo di restituire le chiavi.', /contratto/i, /fattura/i],
  nl: ['Wij delen u mee dat uw contract op 30 juni 2026 eindigt. Wij verzoeken u de sleutels terug te geven.', /contract/i, /factuur|rekening/i],
  pl: ['Informujemy, że Państwa umowa wygasa 30 czerwca 2026 r. Prosimy o zwrot kluczy.', /umow|kontrakt/i, /faktur|rachun/i],
  tr: ['Sözleşmenizin 30 Haziran 2026 tarihinde sona ereceğini bildiririz. Lütfen anahtarları geri verin.', /sözleşme/i, /fatura/i],
};
for (const s of ZUSATZ) {
  const [satz, vertrag, rechnung] = PROBEN[s];
  let r = rufe({ text: satz, von: s, nach: 'de' });
  pruefe(`${s} → Deutsch`, !r.fehler && enthaelt(r.text, /Vertrag/, '2026', /Schlüssel/), `${r.ms} ms: ${r.text ?? r.fehler}`);
  r = rufe({ text: 'Der Vertrag endet am 30. Juni 2026. Die Rechnung über 118,40 € ist noch offen, Fragen an service@muster.example.', von: 'de', nach: s });
  pruefe(`Deutsch → ${s}`, !r.fehler && enthaelt(r.text, vertrag, rechnung, '2026', 'service@muster.example'), `${r.mb?.toFixed(0)} MB: ${r.text ?? r.fehler}`);
}

console.log(fehler ? `${fehler} Fehler.` : 'Alles gut.');
process.exitCode = fehler ? 1 : 0;

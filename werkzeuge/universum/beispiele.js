/* Macht aus der Beschreibung eines Mappentyps eine Beispielmappe.
   Reihenfolge je Feld: Beispiel im Hilfetext des Pakets, Vorgabe des Pakets, sonst der gemeinsame Beispielsatz hier. */
const HEUTE = new Date();
const SATZ = {
  /* einmal für alle Pakete, je Feldkennung drei Beispiele */
  vorname: ['Lena', 'Jonas', 'Tom'],
  nachname: ['Becker', 'Becker', 'Becker'],
  strasse: ['Lindenstraße', 'Ahornweg', 'Birkenallee'],
  hausnummer: ['23', '7', '31'],
  ort: ['Ahornfeld', 'Seefeld', 'Ahornfeld'],
  gegenstand: ['Waschmaschine', 'Kühlschrank', 'Laptop'],
  taetigkeit: ['Technikerin', 'Erzieher', 'Buchhalterin'],
  abteilung: ['Einkauf', 'Service', 'Buchhaltung'],
  fin: ['WMU5T000000012345', 'WMU5T000000067890', 'WMU5T000000024680'],
  hsn: ['0005', '0588', '0603'],
  tsn: ['AAB', 'BHF', 'ACD'],
  jahr: ['2026', '2024', '2023'],
  impfstoff: ['Musterimpfstoff', 'Beispielimpfstoff', 'Musterimpfstoff'],
  bezeichnung: ['Kundendienst', 'Umbau Bad', 'Neuer Zaun'],
  beschreibung: ['Dichtung ersetzt', 'Arbeitszeit', 'Anfahrt'],
  kuerzel: ['VW', 'EK', 'SV'],
  grund: ['Airbag prüfen', 'Software', 'Bremsleitung'],
  bereiche: ['Aufbewahrung, Zugriff', 'Scannen', 'Sicherung'],
  wohnflaeche: ['128', '74', '56'],
  grundstueck: ['412', '380', '0'],
  kilometerstand: ['48.200', '61.350', '12.900'],
  stand: ['4.812', '7.330', '215'],
  hubraum: ['1.498', '999', '1.968'],
  turnus: ['12', '24', '12'],
  zimmer: ['4', '3', '2'],
  satz: ['19 %', '7 %', '0 %'],
  menge: ['1', '3', '2'],
  nr: ['1', '2', '3'],
};
const EIGEN = {
  /* wo eine Feldkennung je Mappentyp etwas anderes meint; '' = das Beispiel des Pakets nehmen */
  'basis:person.titel': [' ', ' ', ' '],
  'basis:ablageort.name': ['', 'Aktenschrank', 'Bankschließfach'],
  'haus:immobilie.bezeichnung': ['', 'Mehrfamilienhaus Ulmenstraße 10', 'Wohnung Birkenallee 7a'],
  'fahrzeuge:fahrzeug.bezeichnung': ['', 'Motorrad', 'Wohnmobil'],
  'fahrzeuge:gutachten.gegenstand': ['', 'Anhängerkupplung', 'Fahrwerk'],
  'gesundheit:behandlungsfall.bezeichnung': ['', 'Kreuzbandriss', 'Zahnkorrektur'],
  'gesundheit:therapie.bezeichnung': ['Ibuprofen 400', 'Lymphdrainage', 'Sehtraining'],
  'vermietung:wohnung.bezeichnung': ['', 'EG rechts', '1. OG links'],
  'vertraege:vertrag.bezeichnung': ['', 'Hausrat', 'Garage Birkenallee'],
  'vertraege:vertragsart.name': ['Mobilfunk', 'Versicherung', 'Miete'],
  'kontierung:sachkonto.bezeichnung': ['', 'Telefon', 'Miete'],
  'kontierung:steuerschluessel.bezeichnung': ['', 'Umsatzsteuer 7 %', 'Steuerfrei'],
  'kontierung:kostenstelle.name': ['', 'Verwaltung', 'Vertrieb'],
  'kontierung:kostenstelle.nummer': ['', '4200', '4300'],
  'kontierung:sachkonto.nummer': ['', '4920', '4210'],
  'kontierung:kostentraeger.name': ['Werkstatt', 'Beratung', 'Montage'],
  'kontierung:organisationseinheit.name': ['', 'Verwaltung', 'Werkstatt'],
  'compliance:konfiguration.zeitraum': ['2026', '2025', '2024'],
  'compliance:konfiguration.ablago_version': ['0.355.1', '0.341.0', '0.320.0'],
  'compliance:nachweise.monat': ['12/2026', '11/2026', '10/2026'],
  'compliance:verfahren.kopie_wo': ['Im Bürosafe', 'Im Bürosafe', 'Im Bürosafe'],
  'fahrzeuge:fahrzeugpapiere.typgenehmigung': ['e1*2007/46*0123*05', 'e1*2007/46*0123*05', 'e1*2007/46*0123*05'],
  'fahrzeuge:fahrzeugpapiere.emissionsklasse': ['Euro 6d', 'Euro 5', 'Euro 6d'],
  'fahrzeuge:hauptuntersuchung.digitaler_bericht': [' ', ' ', ' '],
};
const ORGANISATIONEN = {
  haendler: ['Elektro Ahorn', 'Möbel Beispiel', 'Technik Muster'],
  bank: ['Ahornbank', 'Beispielbank', 'Ahornbank'],
  fachbetrieb: ['Heizung Beispiel', 'Schornsteinfeger Muster', 'Dach & Fach Muster'],
  pruefstelle: ['Prüfstelle Muster'],
  behoerde: ['Stadt Ahornfeld', 'Finanzamt Ahornfeld', 'Kreis Beispiel'],
  zulassungsstelle: ['Zulassungsstelle Ahornfeld'],
  arbeitgeber: ['Muster GmbH', 'Beispiel AG', 'Kita Sonnenweg'],
  praxis: ['Praxis Beispiel', 'Klinik Ahornfeld', 'Zahnarzt Muster'],
  arzt: ['Praxis Beispiel'],
  einrichtung: ['Grundschule Ahornfeld', 'Hochschule Beispiel', 'Kita Sonnenweg'],
  steuerberater: ['Kanzlei Beispiel'],
  verwalter: ['Hausverwaltung Muster'],
  stelle: ['Standesamt Ahornfeld'],
  anbieter: ['Muster Versicherung', 'Beispiel Vorsorge', 'Muster Versicherung'],
  nachlassgericht: ['Amtsgericht Ahornfeld'],
  werkstatt: ['Autohaus Muster'],
  name: ['Stadtwerke Ahornfeld', 'Elektro Ahorn', 'Muster Versicherung'],
  vertragspartner: ['Funkwelt', 'Muster Versicherung', 'Hausverwaltung Muster'],
  kaution_konto: ['Ahornbank'],
};
const VON = { 'aemter:bescheid': 'behoerde', 'vertraege:vertrag': 'vertragspartner', 'finanzen:steuernachweis': 'arbeitgeber' };
const FORMATE = {
  telefon: '0123 555 010',
  email: 'lena@example.org',
  plz: '12345',
  internetseite: 'www.example.org',
  iban: 'DE00 0000 0000 0000 0000 00',
  nummernbereich: '100–199',
};
const aus = (l, n) => l[n % l.length],
  streu = s => {
    let h = 7;
    for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 9973;
    return h;
  };
const feldVon = (t, k) => T[t].fe.find(f => f.k === k);

function datum(f, tk, n) {
  const spaeter = f.max !== 'heute' && (f.e || /bis$|bis_|faellig|naechst|ende|ablauf|frist/.test(f.k)),
    h = streu(tk + f.k) % 60;
  const d = new Date(HEUTE.getFullYear(), HEUTE.getMonth(), HEUTE.getDate() + (spaeter ? 9 + (h % 40) + n * 23 : -(12 + h + n * 38)));
  const z = x => String(x).padStart(2, '0');
  return f.g === 'monat' ? `${z(d.getMonth() + 1)}.${d.getFullYear()}` : `${z(d.getDate())}.${z(d.getMonth() + 1)}.${d.getFullYear()}`;
}
/* „z. B. …“ aus dem Hilfetext */
function ausHilfe(h = '') {
  const a = h.match(/z\. ?B\. ([^]*)/);
  if (!a) return '';
  const zitat = a[1].match(/^„([^“]+)“/);
  return zitat ? zitat[1] : a[1].split(/ – |; |\. |, steht|\.$| für /)[0].trim();
}
/* Liefert { w: Text, ziel, zn: Mappentyp und Nummer des Verweises, frei: true, wenn das Paket selbst kein Beispiel nennt } */
function wert(tk, f, n = 0, tiefe = 0) {
  const h = streu(tk + f.k),
    hilfe = ausHilfe(f.h);
  switch (f.t) {
    case 'text': {
      if (f.k === 'name' && tk === 'basis:organisation') return { w: aus(ORGANISATIONEN.name, n), frei: true };
      const eigen = EIGEN[tk + '.' + f.k];
      if (eigen && eigen[n % 3]) return { w: eigen[n % 3].trim(), frei: !hilfe };
      if (f.fmt && FORMATE[f.fmt]) return { w: FORMATE[f.fmt] };
      if (hilfe && n === 0 && !(/nummer$/.test(f.k) && !/\d/.test(hilfe))) return { w: f.h.includes('„') ? hilfe : hilfe.split(/, | oder /)[0] };
      if (f.std !== undefined) return { w: String(f.std) };
      if (/kennzeichen$/.test(f.k) && tk.startsWith('fahrzeuge')) return { w: aus(['MU-ST 123', 'MU-ST 456', 'MU-ST 789'], n), frei: true };
      if (SATZ[f.k]) return { w: aus(SATZ[f.k], n), frei: true };
      if (/nummer|_nr|zeichen|referenz|code|pruefwert|_az|hash/.test(f.k))
        return { w: `${String.fromCharCode(65 + (h % 24))}-${10000 + ((h * 7 + n * 131) % 89999)}`, frei: true };
      return { w: hilfe.split(', ')[0] || 'Beispieltext', frei: !hilfe };
    }
    case 'langtext':
    case 'formatiert':
      return hilfe ? { w: hilfe } : { w: 'Eigener Text', frei: true };
    case 'zusammengesetzt':
      return { w: fuelle(tk, f.vl, n, tiefe) };
    case 'datum':
      return { w: datum(f, tk, n) };
    case 'zahl': {
      if (SATZ[f.k]) return { w: aus(SATZ[f.k], n), frei: true };
      const z = hilfe.match(/^[\d.,]+/);
      return z && !n ? { w: z[0] } : { w: String(Math.max(f.min || 0, Math.min(f.max || 1e9, 1 + ((h + n * 3) % 9)))), frei: true };
    }
    case 'betrag':
      return { w: ((h % 420) + 18 + n * 64 + 0.9).toLocaleString('de-DE', { minimumFractionDigits: 2 }) + ' €', frei: true };
    case 'prozent':
      return { w: aus(SATZ.satz, n), frei: true };
    case 'zeitraum':
      return { w: hilfe && /^\d/.test(hilfe) ? hilfe : aus(['12 Monate', '3 Monate', '1 Monat'], h % 3), frei: true };
    case 'janein':
      return { w: h % 2 ? 'Ja' : 'Nein' };
    case 'passwort':
      return { w: '••••••••' };
    case 'auswahl': {
      const o = f.o || [];
      if (f.std && !n) return { w: String(f.std) };
      const i = o[0] === 'keine' ? 0 : n;
      return { w: f.m ? o.slice(0, 2).join(', ') : aus(o, i) };
    }
    case 'referenz': {
      const z = [...(f.z || []), ...(f.zo || [])];
      if (z[0] === 'dms:benutzer') return { w: 'Lena Becker' };
      const ziel = z.find(t => T[t]);
      if (!ziel) return { w: '' };
      if (ziel === tk && f.k !== 'aendert') return { w: '' };
      const rolle = f.k === 'von' ? VON[tk] || 'haendler' : f.k;
      if (ziel === 'basis:organisation' && f.k !== 'an') return { w: aus(ORGANISATIONEN[rolle] || ORGANISATIONEN.name, n), ziel, zn: 0 };
      if (f.k === 'an') return { w: 'Lena Becker', ziel: z.includes('basis:person') ? 'basis:person' : ziel, zn: 0 };
      if (tiefe > 2) return { w: T[ziel].n, ziel, zn: 0 };
      const zn = /^(basis:person|vertraege:vertragsart|finanzen:steuerjahr)$/.test(ziel) ? n % 3 : 0;
      return { w: titel(ziel, zn, tiefe + 1), ziel, zn };
    }
  }
  return { w: '' };
}
function fuelle(tk, vorlage, n, tiefe = 0) {
  return vorlage
    .replace(/\{([^}]+)\}/g, (_, a) => {
      const [k, ...zusatz] = a.split('|'),
        f = feldVon(tk, k);
      if (!f) return '';
      let w = wert(tk, f, n, tiefe).w;
      for (const z of zusatz) {
        const [art, ...r] = z.split(':'),
          v = r.join(':');
        if (art === 'kurz' && w.length > +v) w = w.slice(0, v - 1).trim() + '…';
        if (art === 'sonst' && !w) w = v;
        if (f.t === 'datum' && (art === 'jahr' || v.includes('MM'))) w = art === 'jahr' ? w.slice(-4) : w.slice(-7).replace('.', '/');
      }
      return w;
    })
    .replace(/^[\s–›·:]+|[\s–›·:]+$/g, '')
    .replace(/ {2,}/g, ' ');
}
const titel = (tk, n = 0, tiefe = 0) => fuelle(tk, T[tk].ti, n, tiefe) || T[tk].n;

/* „Anzeigen, wenn …“: erfüllt oder der Grund, warum das Feld in diesem Beispiel fehlt */
function sichtbar(tk, regel, n) {
  if (!regel) return '';
  for (const b of regel.bedingungen) {
    if (b.art === 'merkmal') return b.merkmal === 'beruflich' ? tr('im Betrieb', 'in a business') : tr('bei Bedarf', 'when needed');
    if (b.art !== 'feld') return tr('bei bestimmten Arten', 'for certain kinds');
    const q = b.bedingung,
      f = feldVon(tk, q.feld),
      w = f ? wert(tk, f, n) : { w: '' },
      soll = q.wert?.wert;
    if (q.op === 'einerVon' && !(soll || []).includes(w.w))
      return `${tr('wenn', 'if')} ${f?.l}: ${(soll || []).slice(0, 2).join(tr(' oder ', ' or '))}`;
    if (q.op === 'ja' && w.w !== 'Ja') return `${tr('wenn', 'if')} ${f?.l}`;
    if (q.op === 'zeigtAufTyp' && ![].concat(soll).some(s => w.ziel?.endsWith(s))) {
      const namen = []
        .concat(soll)
        .map(s => T[s]?.n || T[Object.keys(T).find(t => t.endsWith(':' + s))]?.n || s)
        .join(tr(' oder ', ' or '));
      return tr(`wenn ${f?.l} auf ${namen} zeigt`, `if ${f?.l} points to ${namen}`);
    }
    if (q.op === 'groesser') return `${tr('je nach', 'depending on')} ${f?.l}`;
  }
  return '';
}
/* Was hinter einem Feld steckt, ohne Beispielwert */
function feldart(f) {
  const namen = l =>
    l
      .map(t => (t === 'dms:benutzer' ? tr('Benutzer', 'user') : T[t]?.n))
      .filter(Boolean)
      .join(', ');
  return (
    {
      text: tr('Text', 'Text'),
      langtext: tr('Längerer Text', 'Longer text'),
      formatiert: tr('Text mit Überschriften und Listen', 'Text with headings and lists'),
      datum: f.g === 'monat' ? tr('Monat und Jahr', 'Month and year') : tr('Datum', 'Date'),
      zahl: tr('Zahl', 'Number'),
      betrag: tr('Betrag', 'Amount'),
      prozent: tr('Prozent', 'Percent'),
      janein: tr('Ja oder nein', 'Yes or no'),
      zeitraum: tr('Zeitraum', 'Period'),
      passwort: tr('Passwort', 'Password'),
      zusammengesetzt: tr('Setzt Ablago selbst zusammen', 'Ablago puts this together itself'),
      tabelle: `${tr('Tabelle', 'Table')}: ${T[f.q]?.mz}`,
    }[f.t] ||
    (f.t === 'auswahl'
      ? `${tr('Auswahl', 'Choice')}: ${f.o.join(', ')}`
      : `${tr('Verweis auf', 'Link to')} ${namen([...(f.z || []), ...(f.zo || [])])}`)
  );
}

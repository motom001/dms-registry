/* Gemeinsamer Zustand; links immer die Pakete, daneben Beispielmappe oder Verbindungen */
const ANFANG = P.haus ? 'haus' : Object.values(T)[0].p;
const stand = { paket: ANFANG, typ: '', n: 0, reg: 0, werte: true, liste: false };
let ansicht = '',
  gesucht = '',
  ende = () => {};
wurzel.innerHTML = `<link rel="stylesheet" href="${platz.dataset.stil}"><slot></slot><div class="app"></div><div id="treffer" hidden></div>`;
const app = wurzel.querySelector('.app');
const suche = trefferliste(wurzel.getElementById('treffer'), {
  feld: () => app.querySelector('.ba-appbar__field input'),
  gehe: x => {
    if (x.seite) return void (location.href = `${HIN}paket/${x.p}/`);
    stand.geh({ paket: x.p, typ: x.t || '', n: 0, reg: 0, liste: false });
    if (ansicht === 'beispiel' && innerWidth <= 900) app.querySelector(x.t ? '.mappe' : '.liste').scrollIntoView();
  },
  leere: () => {
    sucheNach('');
    app.querySelector('.ba-appbar__field input').blur();
  },
});
const sucheNach = x => {
  gesucht = x;
  rahmen();
  suche.auf(x);
};
/* Leiste und Spalten aus der Basis-App; ruft sich bei jeder Änderung neu auf, der Inhalt der Spalten bleibt dabei stehen */
function rahmen() {
  const n = WAHL.size;
  window.ABLAGO_OBERFLAECHE(app, {
    en: EN,
    ansicht,
    name: tr('Ablago-Universum', 'Ablago universe'),
    zeichen: sy('boxes'),
    ansichten: [
      { id: 'verbindungen', name: tr('Verbindungen', 'Connections') },
      { id: 'beispiel', name: tr('Beispielmappe', 'Example folder') },
    ],
    spalten: [tr('Pakete', 'Packages'), ansicht === 'beispiel' ? tr('Beispielmappe', 'Example folder') : tr('Einzelheiten', 'Details')],
    /* Was sich rechts neu öffnet, klappt die Spalte wieder auf. An der Kugel nur die Paketliste: Wer sie groß haben will, soll sich ungestört durchklicken. */
    offen: ansicht === 'beispiel' ? stand.typ : stand.liste ? 'liste' : undefined,
    suche: {
      value: gesucht,
      onChange: sucheNach,
      onEnter: () => suche.nimm(),
      label: tr('Pakete und Mappentypen suchen', 'Search packages and folder types'),
      placeholder: tr('Pakete, Mappentypen, Unterlagen suchen …', 'Search packages, folder types, documents …'),
    },
    auswahl: n &&
      !stand.liste && {
        text: `${innerWidth <= 600 ? tr('Auswahl', 'Selection') : tr('Meine Auswahl', 'My selection')} (${n})`,
        zeige: () => {
          if (ansicht === 'verbindungen') return stand.geh({ liste: true });
          stand.liste = true;
          zeige('verbindungen');
        },
      },
  });
}
let leiste;
function pakete() {
  leiste = wurzel.getElementById('pakete');
  leiste.innerHTML =
    `<h2>${tr('Pakete', 'Packages')}</h2><button data-p="" id="alle">${sy('boxes')}<span>${tr('Alle Pakete', 'All packages')}</span></button>` +
    MIT_TYPEN.sort((a, b) => P[a].n.localeCompare(P[b].n, 'de'))
      .map(
        k =>
          `<button data-p="${k}">${sy(P[k].s)}<span${DE}>${P[k].n}</span><small>${Object.values(T).filter(t => t.p === k).length}</small></button>`,
      )
      .join('');
  leiste.onclick = e => {
    const b = e.target.closest('button');
    if (b) stand.geh({ paket: b.dataset.p, typ: '', n: 0, reg: 0, liste: false });
  };
}
const male = () => {
  rahmen();
  wurzel.getElementById('alle').hidden = ansicht === 'beispiel';
  for (const b of leiste.querySelectorAll('button')) {
    const an = !stand.liste && b.dataset.p === stand.paket;
    if (an && b.getAttribute('aria-current') !== 'true') leiste.scrollTo({ left: b.offsetLeft - 60 });
    b.setAttribute('aria-current', an);
  }
};
/* Links je Paket, wie viele seiner Mappentypen abgehakt sind */
zaehlen = () => {
  for (const b of leiste.querySelectorAll('button[data-p]:not(#alle)')) {
    const l = Object.keys(T).filter(t => T[t].p === b.dataset.p),
      n = l.filter(t => WAHL.has(t)).length;
    b.lastChild.innerHTML = n
      ? `${n} ${tr('von', 'of')} ${l.length}`
      : kommtMit(b.dataset.p)
        ? `<svg class="sy" viewBox="0 0 24 24" role="img" aria-label="${tr('kommt automatisch mit', 'comes along automatically')}"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>`
        : l.length;
    b.lastChild.className = n ? 'an' : '';
  }
  rahmen();
};
const zeige = a => {
  if (location.hash.slice(1) === a) route();
  else location.hash = a;
};
/* #verbindungen oder #beispiel, dahinter auf Wunsch ein Paket: So führt der Knopf auf der Paketseite direkt dorthin */
function route() {
  const [wo, paket] = location.hash.slice(1).split('/'),
    a = wo === 'beispiel' ? wo : 'verbindungen';
  if (MIT_TYPEN.includes(paket)) Object.assign(stand, { paket, typ: '', n: 0, reg: 0, liste: false });
  ende();
  if (a === 'beispiel') {
    stand.liste = false;
    if (!stand.paket) stand.paket = ANFANG;
  }
  ansicht = a;
  rahmen();
  if (!leiste) pakete();
  const mitte = wurzel.getElementById('mitte'),
    rechts = wurzel.getElementById('rechts');
  ende = (a === 'verbindungen' ? kugelZeigen : vorschauZeigen)(mitte, rechts, stand, { male, zeige });
  male();
  zaehlen();
}
/* Name in der Leiste: zurück zum Anfang, allen Paketen auf der Kugel */
app.addEventListener('click', e => {
  if (!e.target.closest('.ba-appbar__brand')) return;
  e.preventDefault();
  if (ansicht === 'verbindungen') return stand.geh({ paket: '', typ: '', liste: false });
  Object.assign(stand, { paket: '', typ: '', liste: false });
  zeige('verbindungen');
});
/* Erst mit dem Stil: Er gibt der Kugel ihre Größe und ihre Farben */
const los = () => {
  addEventListener('hashchange', route);
  addEventListener('resize', rahmen);
  route();
};
wurzel.querySelector('link').addEventListener('load', los);
wurzel.querySelector('link').addEventListener('error', los);

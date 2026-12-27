/* Gemeinsamer Zustand; links immer die Pakete, daneben Beispielmappe oder Verbindungen */
const ANFANG = P.haus ? 'haus' : Object.values(T)[0].p;
const stand = { paket: ANFANG, typ: '', n: 0, reg: 0, werte: true, liste: false };
let ansicht = '',
  ende = () => {};
wurzel.innerHTML = `<link rel="stylesheet" href="${platz.dataset.stil}">
<div class="app"><header><slot></slot>
<div id="nav" role="group" aria-label="${tr('Darstellung', 'Display')}"><button data-a="beispiel">${tr('Beispielmappe', 'Example folder')}</button><button data-a="verbindungen">${tr('Verbindungen', 'Connections')}</button></div>
<p>${tr('Mappentypen ansehen und deine Pakete zusammenstellen, ohne etwas zu installieren.', 'Look at folder types and put your packages together without installing anything. Package contents are in German for now.')}</p></header>
<nav id="pakete" aria-label="${tr('Pakete', 'Packages')}"></nav><div id="main"></div></div>`;
const leiste = wurzel.getElementById('pakete');
leiste.innerHTML =
  `<h2>${tr('Pakete', 'Packages')}</h2><button data-p="" id="alle">${sy('boxes')}<span>${tr('Alle Pakete', 'All packages')}</span></button>` +
  Object.entries(P)
    .filter(([k]) => Object.values(T).some(t => t.p === k))
    .sort((a, b) => a[1].n.localeCompare(b[1].n, 'de'))
    .map(
      ([k, p]) => `<button data-p="${k}">${sy(p.s)}<span${DE}>${p.n}</span><small>${Object.values(T).filter(t => t.p === k).length}</small></button>`,
    )
    .join('');
const male = () => {
  wurzel.getElementById('alle').hidden = ansicht === 'vorschau';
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
  const a = wurzel.getElementById('auswahl');
  if (a) {
    a.textContent = `${tr('Meine Auswahl', 'My selection')} (${WAHL.size})`;
    a.hidden = !WAHL.size || stand.liste;
  }
};
const zeige = a => {
  if (location.hash.slice(1) === a) route();
  else location.hash = a;
};
function route() {
  const a = location.hash === '#beispiel' ? 'vorschau' : 'kugel',
    main = wurzel.getElementById('main');
  ende();
  main.innerHTML = '';
  main.className = ansicht = a;
  for (const b of wurzel.getElementById('nav').children)
    b.setAttribute('aria-pressed', b.dataset.a === (a === 'kugel' ? 'verbindungen' : 'beispiel'));
  if (a === 'vorschau') {
    stand.liste = false;
    if (!stand.paket) stand.paket = ANFANG;
  }
  ende = (a === 'kugel' ? kugelZeigen : vorschauZeigen)(main, stand, { male, zeige });
  male();
  zaehlen();
}
wurzel.getElementById('nav').onclick = e => {
  const b = e.target.closest('button');
  if (b) zeige(b.dataset.a);
};
leiste.onclick = e => {
  const b = e.target.closest('button');
  if (!b) return;
  Object.assign(stand, { paket: b.dataset.p, typ: '', n: 0, reg: 0, liste: false });
  stand.neu();
  male();
};
/* Erst mit dem Stil: Er gibt der Kugel ihre Größe und ihre Farben */
const los = () => {
  addEventListener('hashchange', route);
  route();
};
wurzel.querySelector('link').addEventListener('load', los);
wurzel.querySelector('link').addEventListener('error', los);

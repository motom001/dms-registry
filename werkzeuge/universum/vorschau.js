/* Deutsch und Englisch nebeneinander; Namen und Texte aus den Paketen bleiben deutsch und sind so ausgezeichnet */
const EN = document.documentElement.lang === 'en',
  tr = (de, en) => (EN ? en : de),
  DE = EN ? ' lang="de"' : '';
const { P, T, S, W, FORM } = window.ABLAGO_UNIVERSUM;
const platz = document.getElementById('universum'),
  HIN = platz.dataset.wurzel;
platz.dataset.sprache = EN ? 'en' : 'de';
const wurzel = platz.attachShadow({ mode: 'open' });
const sy = n => `<svg class="sy" viewBox="0 0 24 24" aria-hidden="true">${FORM[n] || FORM['file-signature']}</svg>`;
const paketChip = p => `<span class="chip"${DE}>${sy(P[p].s)}${P[p].n}</span>`;

/* Was die Person braucht: Haken an Mappentypen, daraus entsteht am Ende die Paketliste */
const WAHL = new Set();
let zaehlen = () => {};
/* Drei Stände: selbst gewählt (true), kommt mit einem gewählten Paket automatisch mit (mixed, grau), nichts (false) */
const kommtMit = p => [...WAHL].some(t => MIT[T[t].p].has(p));
const hakenStand = t => (WAHL.has(t) ? 'true' : kommtMit(T[t].p) ? 'mixed' : 'false');
const hakenHilfe = t =>
  ({ true: tr('ausgewählt', 'selected'), mixed: tr('kommt automatisch mit', 'comes along automatically'), false: tr('brauche ich', 'I need this') })[
    hakenStand(t)
  ];
const haken = (t, text = '') =>
  `<button class="hk${text && ' lang'}" role="checkbox" aria-checked="${hakenStand(t)}" data-w="${t}" title="${hakenHilfe(t)}"${text ? '' : ` aria-label="${T[t].n}: ${hakenHilfe(t)}"`}><i><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></i>${text}</button>`;
const hakenUm = t => {
  WAHL.has(t) ? WAHL.delete(t) : WAHL.add(t);
  for (const b of wurzel.querySelectorAll('[data-w]')) {
    const x = b.dataset.w;
    b.setAttribute('aria-checked', hakenStand(x));
    b.title = hakenHilfe(x);
    if (b.ariaLabel) b.ariaLabel = `${T[x].n}: ${hakenHilfe(x)}`;
  }
  zaehlen();
};

/* Links die Pakete (app.js), in der Mitte die Mappentypen eines Pakets, rechts eine Beispielmappe, wie Ablago sie zeigen würde */
function vorschauZeigen(mitte, rechts, st, { male }) {
  mitte.innerHTML = '<section class="liste"></section>';
  rechts.innerHTML = '<article class="mappe"></article>';
  const liste = mitte.querySelector('.liste'),
    mappe = rechts.querySelector('.mappe');
  function hin(typ, n = 0) {
    Object.assign(st, { paket: T[typ].p, typ, n, reg: 0 });
    neu();
    male();
  }
  function neu() {
    const ty = Object.keys(T).filter(t => T[t].p === st.paket),
      p = P[st.paket],
      S0 = S[st.paket];
    if (!st.typ) return hin(ty[0]);
    const kinder = e => S0.filter(s => (s.e || null) === e),
      ast = s => `<li>${s.n}${kinder(s.k).length ? `<ul>${kinder(s.k).map(ast).join('')}</ul>` : ''}</li>`,
      fristen = kinder('basis:fristen').flatMap(f => kinder(f.k));
    liste.innerHTML = `<h2${DE}>${p.n}</h2><p class="leise"${DE}>${p.b}</p><h3>${tr('Mappentypen', 'Folder types')}</h3><ul class="typen"${DE}>${ty.map(t => `<li><button data-t="${t}" aria-current="${t === st.typ}">${sy(T[t].s)}<span><b>${T[t].n}</b><small>${T[t].b}</small></span></button>${haken(t)}</li>`).join('')}</ul>
      <details class="ansichten"><summary>${tr('Ansichten', 'Views')} (${S0.filter(s => s.t.length).length})</summary><ul${DE}>${kinder(null)
        .filter(s => s.t.length || kinder(s.k).length)
        .map(ast)
        .join('')}${fristen.length ? `<li>${tr('Fristen', 'Deadlines')}<ul>${fristen.map(ast).join('')}</ul></li>` : ''}</ul></details>`;
    zeigMappe();
  }
  function zeigMappe() {
    const t = st.typ,
      M = T[t],
      n = st.n,
      r = M.r[st.reg] || M.r[0];
    const zahl = x => (x.a === 'dokumente' ? M.d.length : x.a === 'verknuepfungen' ? (x.q || []).filter(y => T[y.t]).length * 2 || '' : '');
    mappe.innerHTML = `<p class="hinweis">${tr('Beispiel mit erfundenen Werten, erzeugt aus den Angaben im Paket.', 'An example with made-up values, built from what the package says.')}<button class="schalter" role="switch" aria-checked="${st.werte}" id="werte"><i></i>${tr('Beispielwerte', 'Example values')}</button></p>
      <div class="titel"><p><span${DE}>${M.n}</span>${paketChip(M.p)}</p><h2${DE}>${st.werte ? titel(t, n) : M.n}</h2>${haken(t, tr('Brauche ich', 'I need this'))}</div>
      <div class="blatt"${DE}><div class="reiter" role="tablist">${M.r.map((x, i) => `<button role="tab" data-r="${i}" aria-selected="${x === r}">${x.n}${zahl(x) ? `<i>${zahl(x)}</i>` : ''}</button>`).join('')}</div><div class="inhalt">${{ felder, dokumente, verknuepfungen, protokoll }[r.a](t, r, n)}</div></div>`;
  }
  const zeitEn = z => {
    const [n, e] = z.split(' '),
      w = { tage: 'day', wochen: 'week', monate: 'month', jahre: 'year' }[e] || e;
    return +n === 1 ? `one ${w}` : `${n} ${w}s`;
  };
  const feldHtml = (t, f, n) => {
    if (f.t === 'tabelle') return tabelle(f, n);
    const w = wert(t, f, n),
      breit = /langtext|formatiert/.test(f.t);
    let innen;
    if (!st.werte) innen = `<span class="wert art">${feldart(f)}</span>`;
    else if (w.ziel) innen = `<button class="wert verweis" data-t="${w.ziel}" data-n="${w.zn}">${sy(T[w.ziel].s)}<span>${w.w}</span></button>`;
    else if (f.t === 'auswahl')
      innen = `<select class="wert" aria-label="${f.l}">${f.o.map(o => `<option ${w.w === o ? 'selected' : ''}>${o}</option>`).join('')}</select>`;
    else
      innen = `<span class="wert ${breit ? 'lang' : ''} ${f.be ? 'fest' : ''}">${w.w || '&nbsp;'}${f.t === 'datum' ? sy('calendar-clock') : ''}</span>`;
    return `<div class="feld ${breit ? 'breit' : ''}"><label>${f.l} ${f.p || f.be ? '' : '<small>(optional)</small>'}</label>${innen}${
      f.e
        ? `<p class="erinnert">${tr('Erinnert', 'Reminds you')} ${
            EN
              ? zeitEn(f.e)
              : f.e
                  .replace(/^1 monate/, 'einen Monat')
                  .replace(/^1 tage/, 'einen Tag')
                  .replace('tage', 'Tage')
                  .replace('monate', 'Monate')
                  .replace('wochen', 'Wochen')
          } ${tr('vorher', 'before')}</p>`
        : f.h && !breit
          ? `<p>${f.h}</p>`
          : ''
    }</div>`;
  };
  function felder(t, r, n) {
    let warum = '',
      html = '';
    const spaeter = [];
    for (const k of r.f || []) {
      const ab = (r.ab || []).find(a => a.v === k);
      if (ab) {
        warum = sichtbar(t, ab.a, n);
        if (!warum) html += `<h3>${ab.n}</h3>`;
      }
      const f = feldVon(t, k);
      if (!f) continue;
      const grund = warum || sichtbar(t, f.a, n);
      if (grund) spaeter.push([f, grund]);
      else html += feldHtml(t, f, n);
    }
    return `<div class="felder">${html}</div>${spaeter.length ? `<details><summary>${spaeter.length === 1 ? tr('Ein weiteres Feld erscheint', 'One more field appears') : spaeter.length + tr(' weitere Felder erscheinen', ' more fields appear')} ${tr('nur, wenn es passt', 'only when it applies')}</summary><ul>${spaeter.map(([f, g]) => `<li><b>${f.l}</b><span>${g}</span></li>`).join('')}</ul></details>` : ''}`;
  }
  const tabelle = (f, n) => {
    const s = T[f.q],
      k = s.tr
        .map(x => feldVon(f.q, x))
        .filter(Boolean)
        .slice(0, 5);
    return `<div class="feld breit"><label>${f.l} <small>(optional)</small></label><div class="roll"><table><tr>${k.map(x => `<th>${x.l}</th>`).join('')}</tr>${[0, 1].map(i => `<tr>${k.map(x => `<td>${st.werte ? wert(f.q, x, i).w : feldart(x).split(':')[0]}</td>`).join('')}</tr>`).join('')}</table></div></div>`;
  };
  const dokumente = t =>
    T[t].d.length
      ? `<ul class="doks">${T[t].d.map(d => `<li><span class="papier"><b>${d}</b><i></i><i></i><i></i><i></i></span>${d}</li>`).join('')}</ul><p class="leise">${tr('Solche Unterlagen erkennt Ablago für diese Mappe.', 'Ablago recognises documents like these for this folder.')}</p>`
      : `<p class="leise">${tr('Hier liegen die Dokumente der Mappe. Das Paket nennt dafür keine Beispiele.', 'The documents of the folder are kept here. The package gives no examples.')}</p>`;
  function verknuepfungen(t, r) {
    if (r.q)
      return r.q
        .filter(x => T[x.t])
        .map(
          x =>
            `<h3>${T[x.t].mz}</h3><ul class="verw">${[0, 1]
              .map(
                n =>
                  `<li><button data-t="${x.t}" data-n="${n}">${sy(T[x.t].s)}<span>${st.werte ? titel(x.t, n) : T[x.t].n}<small>${T[x.t].tr
                    .map(k => feldVon(x.t, k))
                    .filter(f => f && f.k !== x.f && !T[x.t].ti.includes('{' + f.k))
                    .slice(0, 2)
                    .map(f => (st.werte ? `${f.l}: ${wert(x.t, f, n).w}` : f.l))
                    .join(' · ')}</small></span></button></li>`,
              )
              .join('')}</ul>`,
        )
        .join('');
    const l = NACHBARN[t].filter(x => x.her.length);
    return l.length
      ? `<p class="leise">${tr('Diese Mappen können hierher verweisen:', 'These folders can point here:')}</p><ul class="verw">${l.map(x => `<li><button data-t="${x.t}" data-n="0">${sy(T[x.t].s)}<span>${T[x.t].n}<small>${tr('Feld', 'Field')} ${x.her.map(f => `„${f.l}“`).join(', ')}${T[x.t].p !== T[t].p ? `, ${tr('Paket', 'package')} ${P[T[x.t].p].n}` : ''}</small></span></button></li>`).join('')}</ul>`
      : `<p class="leise">${tr('Auf diesen Mappentyp verweist kein anderer.', 'No other folder type points to this one.')}</p>`;
  }
  const protokoll = () =>
    `<ul class="hist"><li><b>${tr('Mappe angelegt', 'Folder created')}</b><span>Lena Becker</span></li></ul><p class="leise">${tr('Ablago hält hier jede Änderung fest.', 'Ablago records every change here.')}</p>`;

  mitte.onclick = rechts.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.w) return hakenUm(b.dataset.w);
    if (b.id === 'werte') {
      st.werte = !st.werte;
      zeigMappe();
      wurzel.getElementById('werte').focus();
      return;
    }
    if (b.dataset.r) {
      st.reg = +b.dataset.r;
      zeigMappe();
      mappe.querySelector('[aria-selected=true]').focus();
      return;
    }
    if (b.dataset.t) {
      hin(b.dataset.t, +(b.dataset.n || 0));
      rechts.parentNode.scrollTop = 0;
      if (innerWidth <= 900) mappe.scrollIntoView();
    }
  };
  st.geh = x => {
    Object.assign(st, x);
    neu();
    male();
  };
  neu();
  return () => {
    mitte.onclick = rechts.onclick = null;
  };
}

/* Nachbarn je Mappentyp: hin = eigene Felder, die dorthin zeigen, her = Felder von dort */
const NACHBARN = {};
for (const t in T) NACHBARN[t] = [];
for (const t in T)
  for (const f of T[t].fe)
    if (f.t === 'referenz')
      for (const z of [...(f.z || []), ...(f.zo || [])]) {
        if (!T[z] || z === t) continue;
        const trag = (a, b, art) => {
          let x = NACHBARN[a].find(y => y.t === b);
          if (!x) NACHBARN[a].push((x = { t: b, hin: [], her: [] }));
          x[art].push(f);
        };
        trag(t, z, 'hin');
        trag(z, t, 'her');
      }

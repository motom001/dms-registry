/* Suche in der Leiste: findet Pakete und Mappentypen, auch über ihre Felder und über Unterlagen, die Ablago dafür erkennt.
   Pakete ohne eigene Mappentypen (W) stehen nicht auf der Kugel; ihr Treffer führt auf die Paketseite.
   Das Feld kommt aus der Basis-App, die Trefferliste darunter von hier (Combobox: Pfeiltasten, Eingabetaste, Esc). */
const glatt = s =>
  String(s || '')
    .toLowerCase()
    .replace(/ß/g, 'ss')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
const MIT_TYPEN = Object.keys(P).filter(p => Object.values(T).some(t => t.p === p));
const NUR = { mz: tr('Mehrzahl', 'Plural'), paket: tr('Paket', 'Package'), text: tr('Beschreibung', 'Description') };
const VERZEICHNIS = [
  ...MIT_TYPEN.map(p => ({ p, name: P[p].n, orte: [[NUR.text, [P[p].b]]] })),
  ...Object.keys(W).map(p => ({ p, seite: true, name: W[p].n, orte: [[NUR.text, [W[p].b]]] })),
  ...Object.keys(T).map(t => ({
    p: T[t].p,
    t,
    name: T[t].n,
    orte: [
      [NUR.mz, [T[t].mz]],
      [tr('Unterlage', 'Document'), T[t].d],
      [tr('Feld', 'Field'), T[t].fe.map(f => f.l)],
      [NUR.paket, [P[T[t].p].n]],
      [NUR.text, [T[t].b]],
    ],
  })),
].map(x => ({ ...x, glatt: glatt(x.name), orte: x.orte.map(([ort, texte]) => [ort, texte.filter(Boolean).map(w => [w, glatt(w)])]) }));

/* Jedes Wort muss vorkommen; je näher am Namen, desto weiter oben. grund nennt, wo es steht, wenn der Name es nicht verrät */
function finde(eingabe) {
  const worte = glatt(eingabe).split(/\s+/).filter(Boolean);
  if (!worte.length) return [];
  const aus = [];
  for (const x of VERZEICHNIS) {
    let punkte = 0,
      grund = '';
    const passt = worte.every(w => {
      const i = x.glatt.indexOf(w);
      if (i >= 0) {
        punkte += i === 0 ? 0 : /\W/.test(x.glatt[i - 1]) ? 1 : 2;
        return true;
      }
      for (const [n, [ort, texte]] of x.orte.entries()) {
        const f = texte.find(y => y[1].includes(w));
        if (!f) continue;
        punkte += 4 + n;
        /* Mehrzahl und Paket erklären sich selbst, eine Beschreibung spricht für sich */
        if (ort !== NUR.mz && ort !== NUR.paket) grund ||= ort === NUR.text ? f[0] : `${ort}: ${f[0]}`;
        return true;
      }
      return false;
    });
    if (passt) aus.push({ ...x, punkte, grund });
  }
  /* Bei Gleichstand das Hauptpaket vor seinen Ergänzungen (Punkt in der Id), z. B. Texterkennung vor ihren Zusatzsprachen */
  return aus.sort((a, b) => a.punkte - b.punkte || a.p.includes('.') - b.p.includes('.') || a.name.localeCompare(b.name, 'de'));
}

/* feld(): das Eingabefeld der Leiste; gehe(treffer): dorthin wechseln; leere(): Suche beenden */
function trefferliste(kasten, { feld, gehe, leere }) {
  let liste = [],
    wahl = -1;
  const zeig = i => {
    wahl = i;
    kasten.querySelectorAll('[role=option]').forEach((o, n) => {
      o.setAttribute('aria-selected', n === i);
      if (n === i) o.scrollIntoView({ block: 'nearest' });
    });
    if (i >= 0) feld().setAttribute('aria-activedescendant', `treffer-${i}`);
    else feld().removeAttribute('aria-activedescendant');
  };
  const zu = () => {
    kasten.hidden = true;
    feld()?.setAttribute('aria-expanded', 'false');
    feld()?.removeAttribute('aria-activedescendant');
  };
  const nimm = i => {
    const x = liste[i];
    if (!x) return;
    zu();
    leere();
    gehe(x);
  };
  const auf = eingabe => {
    const f = feld();
    f.setAttribute('role', 'combobox');
    f.setAttribute('aria-autocomplete', 'list');
    f.setAttribute('aria-controls', 'trefferliste');
    if (!eingabe.trim()) return zu();
    const alle = finde(eingabe);
    /* Die Gruppe mit dem besten Treffer steht oben */
    const pakete = alle.filter(x => !x.t).slice(0, 6),
      typen = alle.filter(x => x.t).slice(0, 12);
    const gruppen = [
      [tr('Pakete', 'Packages'), pakete],
      [tr('Mappentypen', 'Folder types'), typen],
    ].sort((a, b) => (a[1][0]?.punkte ?? 99) - (b[1][0]?.punkte ?? 99));
    liste = gruppen.flatMap(g => g[1]);
    const zeile = (x, i) =>
      `<li role="option" id="treffer-${i}" data-i="${i}">${sy(x.t ? T[x.t].s : (x.seite ? W : P)[x.p].s)}<span><b${DE}>${x.name}</b>${x.grund ? `<small${DE}>${x.grund}</small>` : ''}</span>${x.t ? paketChip(x.p) : x.seite ? `<span class="chip">${tr('Paketseite', 'Package page')}</span>` : ''}</li>`;
    const gruppe = (name, xs, ab) =>
      xs.length
        ? `<ul role="group" aria-label="${name}"><li role="presentation" class="kopf">${name}</li>${xs.map((x, i) => zeile(x, ab + i)).join('')}</ul>`
        : '';
    kasten.innerHTML = `<p role="status">${
      liste.length
        ? ''
        : tr(
            'Nichts gefunden. Suche nach einem Mappentyp, einer Unterlage oder einem Paket.',
            'Nothing found. Try a folder type, a document or a package.',
          )
    }</p><div role="listbox" id="trefferliste" aria-label="${tr('Treffer', 'Results')}">${gruppen.map(([name, xs], i) => gruppe(name, xs, i ? gruppen[0][1].length : 0)).join('')}</div>`;
    const r = f.closest('.ba-appbar__field').getBoundingClientRect(),
      a = kasten.offsetParent?.getBoundingClientRect() || platz.getBoundingClientRect();
    Object.assign(kasten.style, { left: `${r.left - a.left}px`, top: `${r.bottom - a.top + 6}px`, width: `${r.width}px` });
    kasten.hidden = false;
    f.setAttribute('aria-expanded', 'true');
    zeig(liste.length ? 0 : -1);
  };
  kasten.addEventListener('pointerdown', e => e.preventDefault());
  kasten.addEventListener('click', e => {
    const o = e.target.closest('[role=option]');
    if (o) nimm(+o.dataset.i);
  });
  wurzel.addEventListener('keydown', e => {
    if (e.target !== feld()) {
      /* „/“ springt nur in die Suche, wenn man nicht gerade schreibt oder auswählt; das Fenster sieht von hier aus nur die ganze Fläche */
      if (e.key === '/' && e.target.closest('input, select')) e.stopPropagation();
      return;
    }
    if (e.key === '/') e.stopPropagation();
    if (kasten.hidden || !liste.length) return;
    if (e.key === 'ArrowDown') zeig((wahl + 1) % liste.length);
    else if (e.key === 'ArrowUp') zeig((wahl - 1 + liste.length) % liste.length);
    else return;
    e.preventDefault();
  });
  wurzel.addEventListener('focusout', e => {
    if (e.target === feld()) zu();
  });
  wurzel.addEventListener('focusin', e => {
    if (e.target === feld() && e.target.value) auf(e.target.value);
  });
  return { auf, zu, nimm: () => kasten.hidden || nimm(wahl) };
}

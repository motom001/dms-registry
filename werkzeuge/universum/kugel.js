/* Kugel der Mappentypen: jede Karte ein Typ, Fäden die möglichen Verweise. Farbe trägt nur, was gewählt ist oder zum gewählten Paket gehört.
   Vier Zustände: alles, ein Paket (seine Typen vorn, Nachbarn außen), ein Typ (vorn, Nachbarn im Kreis), die eigene Auswahl. Jede Karte nennt ihr Paket mit dem Paket-Etikett.
   Ein Pfeil zeigt von der Mappe auf die, zu der sie gehört. Um einen Typ herum: oben, wozu er gehört, unten, was sich an ihn hängen lässt. */
const V = {
  p: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  n: a => {
    const l = Math.hypot(...a) || 1;
    return a.map(x => x / l);
  },
  x: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
};
const drehe = (v, ax, w) => {
  const c = Math.cos(w),
    s = Math.sin(w),
    d = V.p(ax, v) * (1 - c),
    k = V.x(ax, v);
  return v.map((q, i) => q * c + k[i] * s + ax[i] * d);
};
const bogen = (a, b, t) => {
  const w = Math.acos(Math.min(1, Math.max(-1, V.p(a, b))));
  if (w < 0.001) return b;
  let ax = V.x(a, b);
  ax = Math.hypot(...ax) < 0.001 ? [0, 1, 0] : V.n(ax);
  return drehe(a, ax, w * t);
};
/* Pakete, die mit einem Paket von selbst mitkommen */
const MIT = {};
for (const p in P) {
  const s = (MIT[p] = new Set([p]));
  for (const x of s) for (const y of P[x]?.ab || []) s.add(y);
}
const KANTEN = Object.keys(T).flatMap(a => NACHBARN[a].filter(x => a < x.t).map(x => [a, x.t]));
/* Feste Plätze: Typen eines Pakets liegen als Feld beisammen, verbundene rücken etwas zueinander */
const PLATZ = (() => {
  const ids = Object.keys(T),
    O = {};
  ids.forEach((id, i) => {
    const y = 1 - (2 * (i + 0.5)) / ids.length,
      r = Math.sqrt(1 - y * y),
      a = i * 2.39996;
    O[id] = [Math.cos(a) * r, y, Math.sin(a) * r];
  });
  for (let s = 0; s < 260; s++) {
    const F = Object.fromEntries(ids.map(id => [id, [0, 0, 0]])),
      mitte = {};
    for (const id of ids) {
      const m = (mitte[T[id].p] ||= [0, 0, 0]);
      O[id].forEach((x, i) => (m[i] += x));
    }
    for (const p in mitte) mitte[p] = V.n(mitte[p]);
    for (const a of ids) {
      for (const b of ids)
        if (a !== b) {
          const d = O[a].map((x, i) => x - O[b][i]),
            q = V.p(d, d) + 0.01;
          d.forEach((x, i) => (F[a][i] += (x / q) * 0.011));
        }
      mitte[T[a].p].forEach((x, i) => (F[a][i] += (x - O[a][i]) * 0.13));
    }
    for (const [a, b] of KANTEN)
      O[a].forEach((x, i) => {
        const d = O[b][i] - x;
        F[a][i] += d * 0.008;
        F[b][i] -= d * 0.008;
      });
    for (const id of ids) O[id] = V.n(O[id].map((x, i) => x + F[id][i] * (1 - s / 300)));
  }
  return O;
})();

function kugelZeigen(mitte, rechts, st, { male, zeige }) {
  mitte.innerHTML = `<div class="buehne"><canvas></canvas><p id="satz"></p><div class="fuss"><button class="knopf" id="zurueck">${tr('Zurück', 'Back')}</button></div></div>`;
  rechts.innerHTML = '<aside aria-live="polite"></aside>';
  const buehne = mitte.querySelector('.buehne'),
    cv = mitte.querySelector('canvas'),
    cx = cv.getContext('2d'),
    seite = rechts.querySelector('aside'),
    RUHIG = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const K = {},
    weg = [];
  let farbe = {},
    w = 0,
    h = 0,
    t0 = 0,
    dreh = [0, 0],
    schwung = [0, 0],
    auf = '',
    faeden = [],
    raf = 0,
    unter = '',
    gross = false;
  const eng = () => w < 620,
    modus = () => (st.liste ? 'liste' : st.typ ? 'typ' : st.paket ? 'paket' : 'alles');
  const knoten = (id, p, start, html) => {
    const e = document.createElement('div');
    e.className = 'karte';
    e.dataset.k = id;
    e.innerHTML = html;
    buehne.append(e);
    return (K[id] = { id, p, e, von: start, ist: start, ziel: start });
  };
  const kern = t =>
    `<button class="k" aria-label="${T[t].n}, ${P[T[t].p].n}">${sy(T[t].s)}<span><b${DE}>${T[t].n}</b>${paketChip(T[t].p)}</span></button>${haken(t)}`;
  const stapel = x => {
    const p = T[x.t].p,
      n = x.stapel.filter(y => WAHL.has(y.t)).length;
    return `<button class="k">${sy('boxes')}<span><b>${x.stapel.length} ${tr('Mappentypen', 'folder types')}</b>${paketChip(p)}${n ? `<small>${n} ${tr('ausgewählt', 'selected')}</small>` : kommtMit(p) ? `<small>${tr('kommen mit', 'come along')}</small>` : ''}</span></button>`;
  };
  for (const id in T) knoten(id, T[id].p, PLATZ[id], kern(id));

  /* Viele Nachbarn: je Paket zu einem Stapel zusammenfassen, bis es passt */
  function buendeln(l, grenze) {
    const g = {};
    for (const x of l) (g[(x.g = T[x.t].p + (modus() === 'typ' ? (x.hin.length ? '|auf' : '|an') : ''))] ||= []).push(x);
    let aus = l.map(x => ({ id: x.t, ...x }));
    for (const [p, xs] of Object.entries(g).sort((a, b) => b[1].length - a[1].length)) {
      if (aus.length <= grenze || xs.length < 2) break;
      if (p === auf) continue;
      aus = aus.filter(x => x.g !== p || x.stapel);
      aus.push({ id: '*' + p, t: xs[0].t, stapel: xs, hin: xs.flatMap(y => y.hin), her: xs.flatMap(y => y.her) });
    }
    return aus;
  }

  const satzTyp = () => {
    const N = NACHBARN[st.typ],
      o = N.some(x => x.hin.length),
      u = N.some(x => !x.hin.length),
      n = tr(`„${T[st.typ].n}“`, `“${T[st.typ].n}”`);
    return o && u
      ? tr(`Oben: wozu ${n} gehört. Unten: was du daran hängen kannst.`, `Above: what ${n} belongs to. Below: what you can attach to it.`)
      : o
        ? tr(`Die Pfeile zeigen, wozu ${n} gehört.`, `The arrows show what ${n} belongs to.`)
        : u
          ? tr(`Das alles kannst du an ${n} hängen.`, `You can attach all of this to ${n}.`)
          : tr(`${n} steht für sich.`, `${n} stands on its own.`);
  };
  function stell() {
    for (const id in K) {
      if (id[0] === '*') {
        K[id].e.remove();
        delete K[id];
      } else Object.assign(K[id], { von: K[id].ist, ring: 0 });
    }
    faeden = [];
    const m = modus(),
      rx = halb()[0],
      ry = halb()[1];
    /* angesehene Drehung in die Plätze einrechnen, damit nichts springt */
    for (const id in K) K[id].von = K[id].ist = blick(K[id].ist);
    dreh = [0, 0];
    schwung = [0, 0];
    if (m === 'alles') for (const id in K) K[id].ziel = PLATZ[id];
    else {
      const eigen = m === 'liste' ? [...WAHL] : m === 'typ' ? [st.typ] : Object.keys(T).filter(t => T[t].p === st.paket),
        B = [];
      let nb;
      if (m === 'liste') nb = [];
      else if (m === 'typ') nb = NACHBARN[st.typ].map(x => ({ ...x }));
      else {
        const z = {};
        for (const a of eigen)
          for (const x of NACHBARN[a])
            if (T[x.t].p !== st.paket) {
              const y = (z[x.t] ||= { t: x.t, hin: [], her: [] });
              y.hin.push(...x.hin);
              y.her.push(...x.her);
            }
        nb = Object.values(z);
      }
      nb = buendeln(nb, Math.max(4, (eng() ? 9 : 14) - (eigen.length - 1) * (eng() ? 0.6 : 0.45)));
      const reihe = [...new Set(Object.values(T).map(t => t.p))];
      nb.sort((a, b) => reihe.indexOf(T[a.t].p) - reihe.indexOf(T[b.t].p));
      for (const x of nb)
        if (x.stapel) {
          const p = T[x.t].p;
          knoten(x.id, p, K[x.t].ist, stapel(x)).x = x;
        }
      eigen.forEach((id, i) => {
        const k = K[id],
          a = (i * 2 * Math.PI) / eigen.length - 2.2,
          r = eigen.length === 1 ? 0 : m === 'liste' ? 0.6 : 0.36;
        k.ring = 1;
        k.e.innerHTML = kern(id);
        B.push({ k, x: Math.cos(a) * r * rx, y: Math.sin(a) * r * ry });
      });
      const oben = nb.filter(x => x.hin.length),
        unten = nb.filter(x => !x.hin.length),
        teil = !unten.length ? 1 : !oben.length ? 0 : Math.max(0.3, Math.min(0.7, oben.length / nb.length));
      const winkel = (x, i) => {
        if (m !== 'typ') return (i * 2 * Math.PI) / nb.length - 2.6;
        const auf = x.hin.length,
          l = auf ? oben : unten,
          s = (auf ? teil : 1 - teil) * 2 * Math.PI,
          d = (l.indexOf(x) + 0.5) / l.length - 0.5;
        return auf ? d * s - Math.PI / 2 : Math.PI / 2 - d * s;
      };
      nb.forEach((x, i) => {
        const k = K[x.id],
          a = winkel(x, i);
        k.ring = 2;
        if (!x.stapel) k.e.innerHTML = kern(x.t);
        B.push({ k, x: Math.cos(a) * 0.8 * rx, y: Math.sin(a) * 0.8 * ry });
        const ziele = x.stapel || [x];
        for (const a2 of eigen) {
          const d = ziele.map(z => NACHBARN[a2].find(y => y.t === z.t)).filter(Boolean);
          if (d.length) faeden.push([a2, x.id, d.some(y => y.hin.length), d.some(y => y.her.length)]);
        }
      });
      if (m !== 'typ')
        for (const [a, b] of KANTEN)
          if (eigen.includes(a) && eigen.includes(b)) {
            const y = NACHBARN[a].find(y => y.t === b);
            faeden.push([a, b, y.hin.length > 0, y.her.length > 0]);
          }
      for (const { k } of B) {
        k.e.className = `karte ring${k.ring}${m === 'typ' && k.ring === 1 ? ' wahl' : ''}${m !== 'liste' && k.p === st.paket ? ' eigen' : ''}${k.id[0] === '*' ? ' stapel' : ''}`;
        k.e.style.transform = 'none';
      }
      for (const b of B) {
        b.k.bw = b.k.e.offsetWidth / 2;
        b.k.bh = b.k.e.offsetHeight / 2;
        b.w = b.k.e.offsetWidth / 2 + (eng() ? 5 : 12);
        b.h = b.k.e.offsetHeight / 2 + (eng() ? 6 : 13);
      }
      const fest = m === 'typ' ? B[0] : null;
      for (let s = 0; s < 400; s++) {
        for (const a of B)
          for (const b of B)
            if (a !== b) {
              const ox = a.w + b.w - Math.abs(a.x - b.x),
                oy = a.h + b.h - Math.abs(a.y - b.y);
              if (ox <= 0 || oy <= 0) continue;
              const quer = ox < oy * 1.4,
                d = ((quer ? ox : oy) / 2) * 0.6,
                v = (quer ? a.x - b.x || 1 : a.y - b.y || 1) < 0 ? -1 : 1;
              if (a !== fest) a[quer ? 'x' : 'y'] += v * d;
              if (b !== fest) b[quer ? 'x' : 'y'] -= v * d;
            }
        for (const b of B)
          if (b !== fest) {
            const l = Math.hypot(b.x / rx, b.y / ry);
            if (l > 0.97) {
              b.x *= 0.97 / l;
              b.y *= 0.97 / l;
            }
            b.x = Math.max(b.w - w / 2, Math.min(w / 2 - b.w, b.x));
          }
      }
      for (const b of B) {
        const x = b.x / rx,
          y = b.y / ry;
        b.k.ziel = V.n([x, y, Math.sqrt(Math.max(0.02, 1 - x * x - y * y))]);
      }
      for (const id in K)
        if (!K[id].ring) {
          const z = K[id].ist,
            tief = Math.min(-0.25, z[2]);
          K[id].ziel = V.n([z[0], z[1], tief - 0.3]);
        }
    }
    for (const id in K) {
      const k = K[id];
      if (!k.ring) {
        k.e.innerHTML = kern(id);
        k.e.className = 'karte';
      }
    }
    mitte.querySelector('#satz').innerHTML =
      m === 'alles'
        ? tr(
            'Alle Mappentypen. Was zu einem Paket gehört, liegt beieinander. Ziehen dreht die Kugel.',
            'All folder types. What belongs to one package sits together. Drag to turn the globe.',
          )
        : m === 'typ'
          ? satzTyp()
          : m === 'liste'
            ? tr(
                'So hängt deine Auswahl zusammen. Ein Pfeil heißt: gehört zu.',
                'This is how your selection fits together. An arrow means: belongs to.',
              )
            : tr(
                `In der Mitte die Mappentypen aus ${P[st.paket].n}. Ein Pfeil heißt: gehört zu.`,
                `In the middle, the folder types of ${P[st.paket].n}. An arrow means: belongs to.`,
              );
    mitte.querySelector('#zurueck').hidden = m === 'alles' && !weg.length;
    zaehlen();
    t0 = performance.now();
    panel();
    los();
  }

  /* Halbe Breite und Höhe des Felds, in dem die Karten liegen: immer ganz auf der Bühne, aber nicht viel länger als deren kurze Seite */
  const halb = () => [Math.min(w * (eng() ? 0.47 : 0.455), Math.max(h * 0.75, 520)), Math.min(h * (eng() ? 0.375 : 0.41), w * 0.75)],
    /* Die Kugel dahinter ist immer rund und trägt alle Karten; auf breiter Bühne ragt sie oben und unten hinaus, auf hoher an den Seiten */
    rund = () => Math.max(...halb()) + (eng() ? 0 : 8),
    mittelpunkt = () => [w / 2, h / 2 + (eng() ? -8 : 2)];
  const blick = v => drehe(drehe(v, [0, 1, 0], dreh[0]), [1, 0, 0], dreh[1]);
  function mal(jetzt) {
    raf = 0;
    const t = RUHIG ? 1 : Math.min(1, (jetzt - t0) / 900),
      e = t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2,
      [rx, ry] = halb(),
      R = rund(),
      [mx, my] = mittelpunkt(),
      m = modus();
    const q = Math.min(2, devicePixelRatio || 1);
    if (cv.width !== ((w * q) | 0) || cv.height !== ((h * q) | 0)) {
      cv.width = w * q;
      cv.height = h * q;
    }
    cx.setTransform(q, 0, 0, q, 0, 0);
    cx.clearRect(0, 0, w, h);
    const pr = v => [mx + v[0] * rx, my + v[1] * ry, v[2]],
      netz = v => [mx + v[0] * R, my + v[1] * R, v[2]];
    const g = cx.createRadialGradient(mx - R * 0.3, my - R * 0.3, R * 0.1, mx, my, R * 1.1);
    g.addColorStop(0, farbe.flaeche);
    g.addColorStop(1, farbe.senke);
    cx.fillStyle = g;
    cx.beginPath();
    cx.arc(mx, my, R, 0, 7);
    cx.fill();
    cx.lineWidth = 1;
    for (let i = 0; i < 12; i++) {
      let vor = null;
      for (let j = 0; j <= 48; j++) {
        const a = (j * Math.PI) / 24,
          b = i < 7 ? ((i + 1) * Math.PI) / 8 : ((i - 7) * Math.PI) / 5,
          v =
            i < 7
              ? [Math.cos(a) * Math.sin(b), Math.cos(b), Math.sin(a) * Math.sin(b)]
              : [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)],
          s = netz(blick(v));
        if (vor) {
          cx.strokeStyle = farbe.linie;
          cx.globalAlpha = s[2] > 0 ? 0.8 : 0.3;
          cx.beginPath();
          cx.moveTo(vor[0], vor[1]);
          cx.lineTo(s[0], s[1]);
          cx.stroke();
        }
        vor = s;
      }
    }
    for (const id in K) {
      const k = K[id];
      k.ist = t < 1 ? bogen(k.von, k.ziel, e) : k.ziel;
      k.s = pr(blick(k.ist));
    }
    cx.globalAlpha = 1;
    const linie = (a, b, c = 0.12) => {
      cx.beginPath();
      cx.moveTo(a.s[0], a.s[1]);
      const x = (a.s[0] + b.s[0]) / 2,
        y = (a.s[1] + b.s[1]) / 2;
      cx.quadraticCurveTo(x - (b.s[1] - a.s[1]) * c, y + (b.s[0] - a.s[0]) * c, b.s[0], b.s[1]);
      cx.stroke();
    };
    /* Pfeilspitze dort, wo die Linie den Rand der Karte trifft */
    const spitze = (a, b, c = 0.12) => {
      const [x0, y0] = a.s,
        [x2, y2] = b.s,
        x1 = (x0 + x2) / 2 - (y2 - y0) * c,
        y1 = (y0 + y2) / 2 + (x2 - x0) * c,
        q = t => [(1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2];
      let t = 1;
      while (t > 0.1) {
        const [x, y] = q(t);
        if (Math.abs(x - x2) > b.bw + 2 || Math.abs(y - y2) > b.bh + 2) break;
        t -= 0.01;
      }
      const [x, y] = q(t),
        [u, v] = q(Math.max(0, t - 0.06)),
        w = Math.atan2(y - v, x - u);
      cx.beginPath();
      cx.moveTo(x, y);
      for (const s of [-0.42, 0.42]) cx.lineTo(x - Math.cos(w + s) * 11, y - Math.sin(w + s) * 11);
      cx.closePath();
      cx.fillStyle = cx.strokeStyle;
      cx.fill();
    };
    cx.lineCap = 'round';
    if (m === 'alles')
      for (const [a, b] of KANTEN) {
        const hell = a === unter || b === unter,
          z = Math.min(K[a].s[2], K[b].s[2]);
        if (!hell && z < -0.1) continue;
        cx.lineWidth = hell ? 2 : 1;
        cx.globalAlpha = hell ? 1 : 0.14 + z * 0.2;
        cx.strokeStyle = hell ? farbe.akzent : farbe.leise;
        linie(K[a], K[b]);
      }
    else
      for (const [a, b, hin, her] of faeden) {
        const hell = !unter || a === unter || b === unter || !K[unter]?.ring,
          innen = K[b].ring === 1;
        cx.lineWidth = 1.6;
        cx.globalAlpha = (hell ? 1 : 0.2) * Math.max(0.2, e);
        cx.strokeStyle = innen || (unter && hell) ? farbe.akzent : farbe.leise;
        linie(K[a], K[b]);
        if (hin) spitze(K[a], K[b]);
        if (her) spitze(K[b], K[a], -0.12);
      }
    cx.globalAlpha = 1;
    for (const id in K) {
      const k = K[id],
        z = k.s[2],
        nah = k.ring || (m === 'alles' && z > (eng() ? 0.55 : 0.42));
      let s = k.ring ? 1 : m === 'alles' ? 0.62 + 0.38 * Math.max(0, z) : 0.55;
      if (eng() && !k.ring) s *= 0.85;
      k.e.classList.toggle('nur', !nah);
      k.e.style.transform = `translate(-50%,-50%) translate(${k.s[0].toFixed(1)}px,${k.s[1].toFixed(1)}px) scale(${s.toFixed(3)})`;
      k.e.style.opacity = (k.ring ? Math.max(0.3, 1 + Math.min(0, z)) : m === 'alles' ? Math.max(0.16, 0.55 + z * 0.6) : 0.16).toFixed(2);
      k.e.style.zIndex = Math.round(z * 100) + (k.ring ? 300 : 101);
      const an = k.ring || (m === 'alles' && z > 0);
      k.e.inert = !an;
      k.e.style.pointerEvents = an ? 'auto' : 'none';
    }
    if (!zieht && Math.abs(schwung[0]) + Math.abs(schwung[1]) > 0.0004) {
      dreh[0] += schwung[0];
      dreh[1] = Math.max(-1.2, Math.min(1.2, dreh[1] + schwung[1]));
      schwung = schwung.map(x => x * 0.94);
      los();
    }
    if (t < 1) los();
  }
  const los = () => {
    raf ||= requestAnimationFrame(mal);
  };

  /* Rechte Spalte: dasselbe als Liste, auch ohne Maus und Bild */
  const zeile = (t, klein) =>
    `<li><button data-t="${t}">${sy(T[t].s)}<span><span${DE}>${T[t].n}</span><small>${klein}</small></span></button>${haken(t)}</li>`;
  const paketZeile = (p, klein) =>
    `<li><a href="${HIN}paket/${p}/">${sy(P[p].s)}<span><span${DE}>${P[p].n}</span><small>${klein}</small></span></a></li>`;
  const zusammen = l => (l.length < 2 ? l.join('') : `${l.slice(0, -1).join(', ')} ${tr('und', 'and')} ${l.at(-1)}`);
  function paketliste() {
    const g = {};
    for (const t of WAHL) (g[T[t].p] ||= []).push(t);
    const direkt = Object.keys(g),
      mit = [...new Set(direkt.flatMap(p => [...MIT[p]]))].filter(p => !g[p]);
    if (!direkt.length)
      return `<h2>${tr('Meine Auswahl', 'My selection')}</h2><p>${tr('Noch nichts ausgewählt. Setze bei einem Mappentyp den Haken, wenn du ihn brauchst.', 'Nothing selected yet. Tick a folder type if you need it.')}</p>`;
    return (
      `<h2>${tr('Deine Paketliste', 'Your package list')}</h2><p>${tr(`Mit ${direkt.length === 1 ? 'diesem Paket' : `diesen ${direkt.length} Paketen`} hast du alles, was du ausgewählt hast. Ein Klick führt zum Paket, dort installierst du es.`, `${direkt.length === 1 ? 'This package gives' : `These ${direkt.length} packages give`} you everything you selected. Click a package to go to its page and install it.`)}</p><ul>${direkt
        .map(p => {
          const dazu = Object.keys(T)
            .filter(t => T[t].p === p && !WAHL.has(t))
            .map(t => T[t].n);
          return paketZeile(
            p,
            `${tr('für', 'for')} ${zusammen(g[p].map(t => T[t].n))}${dazu.length ? `, ${tr('dazu', 'plus')} ${zusammen(dazu)}` : ''}`,
          );
        })
        .join('')}</ul>` +
      (mit.length
        ? `<h3>${tr('Kommt von selbst mit', 'Comes along by itself')}</h3><ul>${mit.map(p => paketZeile(p, `${tr('wird gebraucht von', 'needed by')} ${zusammen(direkt.filter(d => MIT[d].has(p)).map(d => P[d].n))}`)).join('')}</ul>`
        : '') +
      `<h3>${tr('Deine Auswahl', 'Your selection')}</h3><ul>${[...WAHL].map(t => zeile(t, P[T[t].p].n)).join('')}</ul>`
    );
  }
  function panel() {
    const m = modus();
    let html;
    if (m === 'liste') html = paketliste();
    else if (m === 'alles')
      html = `<h2>${Object.keys(T).length} ${tr('Mappentypen in', 'folder types in')} ${new Set(Object.values(T).map(t => t.p)).size} ${tr('Paketen', 'packages')}</h2><p>${tr('Wähle ein Paket oder tippe einen Mappentyp an. Setze den Haken bei allem, was du brauchst. Daraus entsteht deine Paketliste.', 'Pick a package or tap a folder type. Tick everything you need. This becomes your package list.')}</p><h3>${tr('Am besten vernetzt', 'Best connected')}</h3><ul>${Object.keys(
        T,
      )
        .sort((a, b) => NACHBARN[b].length - NACHBARN[a].length)
        .slice(0, 7)
        .map(t => zeile(t, `${tr('mit', 'with')} ${NACHBARN[t].length} ${tr('anderen, Paket', 'others, package')} ${P[T[t].p].n}`))
        .join('')}</ul>`;
    else if (m === 'paket') {
      const p = P[st.paket],
        ty = Object.keys(T).filter(t => T[t].p === st.paket);
      html = `<h2${DE}>${p.n}</h2><p${DE}>${p.b}</p><p class="wege"><button class="knopf" data-v>${tr('Mappen ansehen', 'Look at the folders')}</button><a href="${HIN}paket/${st.paket}/">${tr('Zur Paketseite', 'Package page')}</a></p><h3>${tr('Mappentypen', 'Folder types')}</h3><ul>${ty.map(t => zeile(t, `${T[t].fe.length} ${tr('Felder', 'fields')}${NACHBARN[t].length ? tr(`, verbindet sich mit ${NACHBARN[t].length} anderen`, `, connects with ${NACHBARN[t].length} others`) : ''}`)).join('')}</ul>`;
    } else {
      const M = T[st.typ],
        N = NACHBARN[st.typ],
        fremd = t => (T[t].p !== M.p ? ` · ${P[T[t].p].n}` : '');
      html =
        `${paketChip(M.p)}<h2${DE}>${M.n}</h2>${haken(st.typ, tr('Brauche ich', 'I need this'))}<p${DE}>${M.b}</p><button class="knopf" data-v>${tr('Beispielmappe ansehen', 'Look at an example folder')}</button>` +
        [
          [tr('Gehört zu', 'Belongs to'), 'hin'],
          [tr('Kannst du dranhängen', 'You can attach'), 'her'],
        ]
          .map(([u, a]) => {
            const l = N.filter(x => x[a].length);
            return l.length
              ? `<h3>${u}</h3><ul>${l.map(x => zeile(x.t, `${tr('Feld', 'Field')} ${x[a].map(f => `„${f.l}“`).join(', ')}${fremd(x.t)}`)).join('')}</ul>`
              : '';
          })
          .join('');
      if (!N.length)
        html += `<p>${tr('Dieser Mappentyp steht für sich, das Paket sieht keine Verweise vor.', 'This folder type stands on its own; the package has no links for it.')}</p>`;
    }
    seite.innerHTML = `<button class="knopf" id="mehr">${gross ? tr('Weniger', 'Less') : tr('Mehr', 'More')}</button>${html}`;
    seite.classList.toggle('gross', gross);
    seite.scrollTop = 0;
  }
  const merke = () => weg.push([st.paket, st.typ, st.liste]);
  /* Haken setzen, ohne dass sich die Kugel neu ordnet; nur in der Paketliste fällt Abgewähltes heraus */
  const um = t => {
    hakenUm(t);
    if (st.liste) stell();
    else for (const id in K) if (K[id].x) K[id].e.innerHTML = stapel(K[id].x);
  };
  /* Woandershin: Zustand ändern, Kugel neu ordnen, links und oben nachziehen */
  st.geh = neu => {
    merke();
    auf = '';
    gross = !!neu.liste && eng();
    Object.assign(st, neu);
    stell();
    male();
  };
  const waehle = t => st.geh({ liste: false, typ: t, paket: T[t].p, n: 0, reg: 0 });
  seite.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.w) um(b.dataset.w);
    else if (b.id === 'mehr') {
      gross = !gross;
      panel();
    } else if ('v' in b.dataset) {
      zeige('beispiel');
    } else if (b.dataset.t) waehle(b.dataset.t);
  };
  mitte.querySelector('#zurueck').onclick = () => {
    const z = weg.pop() || ['', '', false];
    [st.paket, st.typ, st.liste] = z;
    auf = '';
    stell();
    male();
  };
  let zieht = null,
    bewegt = 0;
  const runter = e => {
    zieht = [e.clientX, e.clientY];
    bewegt = 0;
    schwung = [0, 0];
  };
  const zieh = e => {
    if (!zieht) return;
    const dx = e.clientX - zieht[0],
      dy = e.clientY - zieht[1];
    bewegt += Math.abs(dx) + Math.abs(dy);
    schwung = [dx * 0.005, -dy * 0.005];
    dreh[0] += schwung[0];
    dreh[1] = Math.max(-1.2, Math.min(1.2, dreh[1] + schwung[1]));
    zieht = [e.clientX, e.clientY];
    los();
  };
  const hoch = () => {
    if (zieht) {
      zieht = null;
      los();
    }
  };
  buehne.addEventListener('pointerdown', runter);
  addEventListener('pointermove', zieh);
  addEventListener('pointerup', hoch);
  addEventListener('pointercancel', hoch);
  buehne.addEventListener('pointerover', e => {
    const k = (e.pointerType === 'mouse' && e.target.closest('.karte')?.dataset.k) || '';
    if (k !== unter) {
      unter = k;
      los();
    }
  });
  buehne.addEventListener('focusin', e => {
    const k = e.target.closest('.karte');
    if (k) {
      unter = k.dataset.k;
      los();
    }
  });
  buehne.addEventListener('focusout', () => {
    unter = '';
    los();
  });
  buehne.addEventListener('click', e => {
    const b = e.target.closest('.karte');
    if (!b || bewegt > 8) return;
    const h = e.target.closest('.hk');
    if (h) return um(h.dataset.w);
    const k = b.dataset.k;
    unter = '';
    if (k[0] === '*') {
      auf = k.slice(1);
      stell();
    } else if (k === st.typ) zeige('beispiel');
    else waehle(k);
  });
  const farben = () => {
    const g = document.createElement('i');
    buehne.append(g);
    for (const n of ['akzent', 'leise', 'linie', 'flaeche', 'senke']) {
      g.style.color = `var(--${n})`;
      farbe[n] = getComputedStyle(g).color;
    }
    g.remove();
    los();
  };
  farben();
  const mq = matchMedia('(prefers-color-scheme:dark)'),
    mo = new MutationObserver(farben);
  mq.addEventListener('change', farben);
  mo.observe(document.documentElement, { attributes: true });
  const ro = new ResizeObserver(() => {
    w = buehne.clientWidth;
    h = buehne.clientHeight;
    buehne.classList.toggle('eng', eng());
    if (w && h) stell();
  });
  ro.observe(buehne);
  return () => {
    cancelAnimationFrame(raf);
    raf = -1;
    ro.disconnect();
    mo.disconnect();
    mq.removeEventListener('change', farben);
    removeEventListener('pointermove', zieh);
    removeEventListener('pointerup', hoch);
    removeEventListener('pointercancel', hoch);
  };
}

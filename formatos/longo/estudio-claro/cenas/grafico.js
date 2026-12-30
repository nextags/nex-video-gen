/* Grafico que cresce. variacao 0 curva com pontos · 1 barras · 2 curva com numero grande.
   dados: titulo, rodape, unidade, pontos:[{x:0..1,v:0..100,rotulo,legenda,quando}], revisoes:[{x,rotulo,quando}], notaRevisao */
TIPOS['grafico'] = NEXL.tipo((raiz, c) => {
  const { el, por, p, E, clamp, lerp } = c, d = c.dados, v = c.variacao % 3, K = c.K, cor = K.destaque, un = d.unidade ?? '%';
  const X = 150, Y = 186, W = 1620, H = 760;
  const card = c.cartao(raiz, X, Y, W, H, { h: 1.6 });
  c.entra(card, 0, { dy: 420, rx: 24, s: .84, d: .75, flutua: 2, som: 'whoosh', ganho: .25 }); c.luz(card, .5);
  el('abs forte', card, d.titulo || '', { left: '70px', top: '48px', fontSize: '52px' });
  if (d.rodape) el('abs suave', card, d.rodape, { left: '72px', bottom: '30px', fontSize: '30px' });
  const P = d.pontos || [{ x: 0, v: 20, rotulo: 'seg' }, { x: .33, v: 40, rotulo: 'ter' }, { x: .66, v: 62, rotulo: 'qua' }, { x: 1, v: 90, rotulo: 'qui' }];
  const tp = P.map((q, i) => c.t(q.quando, .7 + i * .55));
  const gx = x => 140 + x * 1020, gy = q => 614 - q * 4.2;
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', W); svg.setAttribute('height', H); svg.style.position = 'absolute'; card.appendChild(svg);
  const S = (tag, a, pai = svg) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); pai.appendChild(e); return e; };
  const txt = (x, y, s, cor2, a = {}) => S('text', { x, y, 'font-size': s, fill: cor2, 'text-anchor': 'middle', 'font-weight': 700, ...a });
  [0, 25, 50, 75, 100].forEach((q, i) => { const l = S('path', { d: `M140 ${gy(q)}H1160`, stroke: K.suave, 'stroke-opacity': .2, 'stroke-width': 2, pathLength: 1, 'stroke-dasharray': 1 }); c.a(t => l.setAttribute('stroke-dashoffset', 1 - p(t, .25 + i * .07, .7, E.vai))); txt(108, gy(q) + 10, 30, K.suave, { 'text-anchor': 'end' }).textContent = q; });
  const big = el('abs forte', card, '', { right: '60px', top: '200px', fontSize: v === 2 ? '180px' : '156px', color: cor, lineHeight: 1, textAlign: 'right', fontVariantNumeric: 'tabular-nums' });
  const sub = el('abs forte suave', card, '', { right: '66px', top: v === 2 ? '410px' : '382px', fontSize: '36px', textAlign: 'right', width: '320px', lineHeight: 1.22 });
  if (v === 1) {
    P.forEach((q, i) => { const passo = 1020 / P.length, w = Math.min(180, passo - 40), x = 140 + i * passo + (passo - w) / 2;
      const r = S('rect', { x, width: w, rx: 22, fill: cor, 'fill-opacity': i === P.length - 1 ? 1 : .32 }), n = txt(x + w / 2, 0, 46, K.texto);
      txt(x + w / 2, 664, 30, K.suave).textContent = q.rotulo;
      c.a(t => { const a = p(t, tp[i], .85, E.mola), h = Math.max(.1, q.v * 4.2 * a); r.setAttribute('y', 614 - h); r.setAttribute('height', h); n.setAttribute('y', 594 - h); n.textContent = a > 0 ? Math.round(q.v * clamp(a)) + un : ''; });
      c.som(tp[i], 'pop', .3); });
  } else {
    const pts = P.map(q => [gx(q.x), gy(q.v)]);
    const curva = L => L.reduce((s, q, i) => i ? s + `C${L[i - 1][0] + (q[0] - L[i - 1][0]) * .2} ${L[i - 1][1] + (q[1] - L[i - 1][1]) * .65} ${L[i - 1][0] + (q[0] - L[i - 1][0]) * .55} ${q[1]} ${q[0]} ${q[1]}` : `M${q}`, '');
    const gid = 'gr' + c.id;
    S('defs', {}).innerHTML = `<linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${cor}" stop-opacity=".26"/><stop offset="1" stop-color="${cor}" stop-opacity="0"/></linearGradient><clipPath id="${gid}c"><rect x="0" y="0" height="${H}" width="0"/></clipPath>`;
    const area = S('path', { d: curva(pts) + `L${pts.at(-1)[0]} 614L${pts[0][0]} 614Z`, fill: `url(#${gid})`, 'clip-path': `url(#${gid}c)` });
    const linha = S('path', { d: curva(pts), fill: 'none', stroke: cor, 'stroke-width': 12, 'stroke-linecap': 'round', 'clip-path': `url(#${gid}c)` });
    const clip = svg.querySelector(`#${gid}c rect`);
    const R = d.revisoes || [], tr = R.map((q, i) => c.t(q.quando, tp.at(-1) + 1 + i * .7));
    /* cada revisao devolve a curva ao topo, e dali ela cai mais devagar */
    const queda = [46, 28, 16, 10];
    R.forEach((q, i) => { const x0 = gx(q.x), x1 = i + 1 < R.length ? gx(R[i + 1].x) : 1160, antes = i ? gy(100 - queda[i - 1]) : gy(P.reduce((a, b) => b.x <= q.x + .001 ? b : a, P[0]).v), fim = gy(100 - queda[i]);
      const path = S('path', { d: `M${x0} ${antes}L${x0} ${gy(100)}C${x0 + (x1 - x0) * .2} ${gy(100) + (fim - gy(100)) * .65} ${x0 + (x1 - x0) * .55} ${fim} ${x1} ${fim}`, fill: 'none', stroke: c.positivo, 'stroke-width': 11, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
      const len = path.getTotalLength(); path.style.strokeDasharray = len; const bola = S('circle', { cx: x0, cy: gy(100), r: 0, fill: K.cor, stroke: c.positivo, 'stroke-width': 8 });
      const rot = txt(x0, gy(100) - 34, 30, c.positivo); rot.textContent = q.rotulo || 'revisão';
      c.a(t => { const a = p(t, tr[i], .8, E.vai); path.style.strokeDashoffset = len * (1 - a); path.style.opacity = a > 0 ? 1 : 0; const b = p(t, tr[i] + .18, .6, E.mola); bola.setAttribute('r', 16 * b); rot.style.opacity = clamp(b * 2); rot.setAttribute('transform', `translate(0 ${(1 - b) * 24})`); });
      c.som(tr[i], 'subida', .14); c.som(tr[i] + .25, 'ding', .25); });
    P.forEach((q, i) => {
      const halo = S('circle', { cx: pts[i][0], cy: pts[i][1], r: 0, fill: cor }), b = S('circle', { cx: pts[i][0], cy: pts[i][1], r: 0, fill: cor, stroke: K.cor, 'stroke-width': 7 });
      const rot = txt(pts[i][0], 664, 30, K.texto); rot.textContent = q.rotulo;
      c.a(t => { const a = p(t, tp[i], .6, E.mola); b.setAttribute('r', 17 * a); const h = p(t, tp[i], .8); halo.setAttribute('r', 66 * h); halo.setAttribute('fill-opacity', .32 * (1 - h)); rot.style.opacity = clamp(a * 2); rot.setAttribute('transform', `translate(0 ${(1 - a) * 22})`); });
      c.som(tp[i], 'pop', .32 - i * .02);
    });
    /* referencias ditas na fala ("metade", "um quarto"): a linha tracejada corre na altura, na palavra */
    (d.marcas || []).forEach(m => { const t0 = c.t(m.quando, 2), y = gy(m.v), l = S('path', { d: `M140 ${y}H140`, stroke: K.texto, 'stroke-width': 5, 'stroke-dasharray': '18 14', fill: 'none' }),
      r = txt(1150, y - 18, 40, K.texto, { 'text-anchor': 'end', 'font-weight': 800 }); r.textContent = m.rotulo;
      const some = R.length ? c.t(R[0].quando, c.dur) : c.dur + 1;
      c.a(t => { const a = p(t, t0 - .05, .45, E.vai), b = p(t, some - .15, .25); l.setAttribute('d', `M140 ${y}H${140 + 1020 * a}`); l.style.opacity = a > 0 ? .75 * (1 - b) : 0; r.style.opacity = clamp(a * 1.6 - .4) * (1 - b); }); });
    c.a(t => {
      let xf = pts[0][0], val = P[0].v;
      for (let i = 1; i < P.length; i++) { const du = P[i].dur || .5, a = p(t, tp[i] - du + .05, du, E.vai); xf = lerp(xf, pts[i][0], a); val = lerp(val, P[i].v, a); }
      clip.setAttribute('width', t < tp[0] ? 0 : xf + 8);
      const rv = R.length ? p(t, tr[0], .5, E.vai) : 0, on = rv > 0;
      linha.style.opacity = 1 - rv * .6; area.style.opacity = 1 - rv * .75;
      let legenda = P.reduce((s, q, i) => t >= tp[i] - .1 ? (q.legenda || q.rotulo) : s, '');
      if (on) legenda = d.notaRevisao || 'com revisão';
      big.textContent = on ? (d.valorRevisao || '↑') : Math.round(val) + un; big.style.color = on ? c.positivo : cor; sub.textContent = legenda;
      const bat = R.length ? Math.sin(Math.PI * p(t, tr[0], .4, E.linear)) : 0;
      por(big, { o: clamp(p(t, tp[0] - .2, .25) * 1.5), y: (1 - p(t, tp[0] - .2, .7, E.mola)) * 90, s: 1 + .1 * bat });
    });
  }
  /* fichas: o material de que a fala trata (ex.: as silabas decoradas); entram na palavra e mergulham no primeiro ponto */
  if (d.fichas) d.fichas.forEach((s, i) => { const e = c.cartao(card, 310 + i * 240, 250, 210, 140, { h: 1 }); e.style.background = K.cor2;
    el('abs forte', e, s, { left: 0, top: '40px', width: '210px', textAlign: 'center', fontSize: '56px' });
    const t0 = c.t(d.fichasEm, .5) + i * .14, t1 = c.t(d.fichasSaem, t0 + 1.4) + i * .08;
    c.a(t => { const a = p(t, t0, .6, E.mola), b = p(t, t1, .55, E.vai); por(e, { x: (gx(P[0].x) - (415 + i * 240)) * b, y: (1 - a) * 120 + (gy(P[0].v) - 320) * b, s: lerp(.6, 1, a) * (1 - .92 * b), o: t < t0 || b >= 1 ? 0 : clamp(a * 2) }); });
    c.borrar(t1, .5); });
  if (d.titulo2) c.titulo(raiz, d.titulo2, { y: 968, tam: 60, t0: c.t(d.titulo2Em, c.dur * .6) });
});

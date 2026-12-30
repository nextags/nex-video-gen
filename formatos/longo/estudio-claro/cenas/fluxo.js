/* Esquema com fluxo (pontos correm pela linha). variacao 0 horizontal · 1 varias entradas para um centro · 2 ciclo.
   dados: titulo, nos:[{nome,texto,icone,quando}] */
TIPOS['fluxo'] = NEXL.tipo((raiz, c) => {
  const { p, E } = c, d = c.dados, v = c.variacao % 3, L = d.nos || [], n = L.length;
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 110, tam: 100, sublinha: true });
  const pos = L.map((_, i) => v === 2 ? [960 + Math.cos(-Math.PI / 2 + i / n * 2 * Math.PI) * 520, 650 + Math.sin(-Math.PI / 2 + i / n * 2 * Math.PI) * 280]
    : v === 1 ? (i === n - 1 ? [1420, 620] : [480, 620 + (i - (n - 2) / 2) * 250]) : [960 + (i - (n - 1) / 2) * Math.min(480, 1620 / n), 600]);
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', 1920); svg.setAttribute('height', 1080); svg.style.position = 'absolute'; raiz.appendChild(svg);
  const liga = v === 1 ? L.slice(0, -1).map((_, i) => [i, n - 1]) : v === 2 ? L.map((_, i) => [i, (i + 1) % n]) : L.slice(1).map((_, i) => [i, i + 1]);
  const tn = L.map((k, i) => c.t(k.quando, .5 + i * .6));
  liga.forEach(([a, b], j) => {
    const [x1, y1] = pos[a], [x2, y2] = pos[b], path = document.createElementNS(NS, 'path');
    path.setAttribute('d', v === 1 ? `M${x1} ${y1}C${x1 + 500} ${y1} ${x2 - 500} ${y2} ${x2} ${y2}` : `M${x1} ${y1}L${x2} ${y2}`); path.setAttribute('fill', 'none'); path.setAttribute('stroke', c.T.destaque); path.setAttribute('stroke-width', 5); svg.appendChild(path);
    const len = path.getTotalLength(), ti = v === 2 && b === 0 ? tn[n - 1] + .4 : v === 1 ? tn[a] + .25 : tn[b] - .3;
    path.style.strokeDasharray = len;
    const pts = [0, 1, 2].map(() => { const o = document.createElementNS(NS, 'circle'); o.setAttribute('r', 12); o.setAttribute('fill', c.T.destaque); svg.appendChild(o); return o; });
    c.a(t => { const k = p(t, ti, .5, E.vai); path.style.strokeDashoffset = len * (1 - k); path.style.opacity = k > 0 ? .45 : 0;
      pts.forEach((o, q) => { const u = ((t * .9 + q / 3 + j * .17) % 1), pt = path.getPointAtLength(u * len); o.setAttribute('cx', pt.x); o.setAttribute('cy', pt.y); o.style.opacity = k >= 1 ? Math.sin(Math.PI * u) : 0; }); });
  });
  L.forEach((k, i) => { const [x, y] = pos[i], w = 320, h = 240, e = c.cartao(raiz, x - w / 2, y - h / 2, w, h, { h: 1.2 });
    e.innerHTML = `<div class="abs" style="left:${w / 2 - 44}px;top:30px">${c.icone(k.icone || 'estrela', c.acento(i), 88)}</div><div class="abs forte" style="left:0;width:${w}px;top:134px;text-align:center;font-size:44px">${k.nome}</div><div class="abs suave" style="left:0;width:${w}px;top:188px;text-align:center;font-size:30px">${k.texto || ''}</div>`;
    c.entra(e, tn[i], { s: .4, dy: 160, som: 'pop', flutua: 5, fase: i }); c.luz(e, tn[i] + .4);
    c.a(t => { const k2 = Math.sin(Math.PI * p(t, tn[i] + .45, .5, E.linear)); e.style.transform += ` scale(${1 + .06 * k2})`; }); });
});

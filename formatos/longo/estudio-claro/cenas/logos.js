/* Fileira de logos ligada por linha. variacao 0 reta · 1 arco · 2 em volta de um centro.
   dados: titulo, itens:[{nome,img,letra,rotulo,quando}], centro:{nome} */
TIPOS['logos'] = NEXL.tipo((raiz, c) => {
  const { p, E } = c, d = c.dados, v = c.variacao % 3, L = d.itens || [], n = L.length;
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 120, tam: 100, sublinha: true });
  const T = Math.min(210, 1400 / Math.max(n, 1));
  const pos = L.map((_, i) => v === 2 ? [960 + Math.cos(-Math.PI / 2 + i / n * 2 * Math.PI) * 600, 640 + Math.sin(-Math.PI / 2 + i / n * 2 * Math.PI) * 280] : [960 + (i - (n - 1) / 2) * Math.min(320, 1620 / n), v === 1 ? 530 + Math.pow(i - (n - 1) / 2, 2) * 34 : 570]);
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', 1920); svg.setAttribute('height', 1080); svg.style.position = 'absolute'; raiz.appendChild(svg);
  L.forEach((k, i) => {
    const ti = c.t(k.quando, .5 + i * .28), [x, y] = pos[i], ant = v === 2 ? [960, 640] : pos[i - 1];
    if (ant) { const l = document.createElementNS(NS, 'path'); l.setAttribute('d', `M${ant}L${x} ${y}`); l.setAttribute('stroke', c.T.destaque); l.setAttribute('stroke-width', 5); l.setAttribute('pathLength', 1); l.style.strokeDasharray = 1; svg.appendChild(l);
      c.a(t => { l.style.strokeDashoffset = 1 - p(t, ti - .2, .4, E.vai); l.style.opacity = t < ti - .2 ? 0 : .55; }); }
    const e = c.cartao(raiz, x - T / 2, y - T / 2, T, T, { h: 1 });
    if (k.img) { const im = new Image(); im.src = k.img; Object.assign(im.style, { position: 'absolute', left: '18%', top: '18%', width: '64%', height: '64%', objectFit: 'contain' }); e.appendChild(im); }
    else c.el('abs forte', e, k.letra || (k.nome || '?')[0], { left: '16%', top: '16%', width: '68%', height: '68%', borderRadius: '28%', background: c.acento(i), color: '#fff', display: 'grid', placeItems: 'center', fontSize: T * .34 + 'px' });
    c.entra(e, ti, { dy: 220, s: .3, r: i % 2 ? 14 : -14, som: 'pop', flutua: 8, fase: i * 1.3 }); c.luz(e, ti + .4);
    const nome = c.caixa(raiz, x - 160, y + T / 2 + 28, 320, null, 'forte', k.nome || ''); nome.style.textAlign = 'center'; nome.style.fontSize = '38px';
    c.entra(nome, ti + .15, { dy: 30, flutua: 8, fase: i * 1.3 });
    if (k.rotulo) c.entra(c.pilula(raiz, x, y + T / 2 + 100, k.rotulo, { centro: true, cheia: true }), ti + .5, { dy: 40 });
  });
  if (v === 2 && d.centro) { const e = c.cartao(raiz, 790, 560, 340, 160, { h: 1.8 }); c.el('abs forte', e, d.centro.nome, { left: 0, top: '52px', width: '340px', textAlign: 'center', fontSize: '46px' }); c.entra(e, .2, { s: .4, som: 'baque' }); }
});

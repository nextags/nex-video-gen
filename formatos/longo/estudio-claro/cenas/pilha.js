/* Pilha de cartoes. variacao 0 pilha que se espalha em fileira · 1 baralho que passa um a um · 2 torre que cresce.
   dados: titulo, itens:[{titulo,texto,midia,quando}] (ou passos), abre (ancora) */
TIPOS['pilha'] = NEXL.tipo((raiz, c) => {
  const { p, E, lerp, clamp, por } = c, d = c.dados, v = c.variacao % 3, L = d.itens || d.passos || [], n = L.length;
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 100, tam: 96, sublinha: true });
  const ta = c.t(d.abre, 1.3);
  L.forEach((k, i) => {
    const W = v === 0 ? Math.min(460, 1700 / n - 36) : v === 1 ? 940 : 960, H = v === 0 ? 500 : v === 1 ? 580 : Math.min(150, 700 / n - 18);
    const e = c.cartao(raiz, 960 - W / 2, v === 2 ? 950 - (i + 1) * (H + 18) : 320, W, H, { h: 1.2 });
    const mid = k.midia != null && v !== 2; if (mid) { const m = c.el('abs', e, null, { left: '18px', top: '18px', width: W - 36 + 'px', height: H * .58 + 'px', borderRadius: '18px', overflow: 'hidden' }); c.midia(m, k.midia, i); }
    c.el('abs forte', e, k.titulo, { left: '36px', top: v === 2 ? H / 2 - 30 + 'px' : mid ? H * .66 + 'px' : '56px', fontSize: '48px' });
    if (k.texto) c.el('abs suave', e, k.texto, v === 2 ? { right: '36px', top: H / 2 - 20 + 'px', fontSize: '32px' } : { left: '38px', width: W - 76 + 'px', top: mid ? H * .8 + 'px' : '140px', fontSize: '32px', lineHeight: '1.3' });
    c.luz(e, ta + i * .12);
    if (v === 2) { c.entra(e, c.t(k.quando, .4 + i * .4), { dy: -800, r: i % 2 ? 5 : -5, s: 1.05, som: 'baque', ganho: .28, flutua: 0 }); return; }
    const ti = c.t(k.quando, ta + i * (v === 1 ? 1.1 : .12));
    c.a(t => {
      const a = p(t, .15 + (n - i) * .09, .8, E.mola), m = p(t, v === 0 ? ti : ta + i * 1.1, .8, E.mola);
      const monte = { x: (i - (n - 1) / 2) * 16, y: (i - (n - 1) / 2) * -14, r: (i - (n - 1) / 2) * 4 };
      let x, y, r;
      if (v === 0) { x = lerp(monte.x, (i - (n - 1) / 2) * (W + 36), m); y = lerp(monte.y, 0, m) - Math.sin(Math.PI * clamp(m)) * 60; r = monte.r * (1 - m); }
      else { const sai = i < n - 1 ? p(t, c.t(L[i + 1].quando, ta + i * 1.1), .5, E.antecipa) : 0; x = monte.x - sai * 1600; y = monte.y; r = monte.r - sai * 18; }
      por(e, { x, y: y + (1 - a) * 560 + Math.sin(t * 1.4 + i) * 3, r, s: lerp(.7, 1, a), o: clamp(a * 2), blur: (1 - p(t, .15 + (n - i) * .09, .35)) * 12 });
      e.style.zIndex = v === 1 ? n - i : i;
    });
    if (i === 0) { c.som(.2, 'papel', .4); c.som(ta, 'whoosh', .25); c.borrar(ta, .35); } else if (v === 1) { c.som(ta + (i - 1) * 1.1, 'swish', .3); c.borrar(ta + (i - 1) * 1.1 + .2, .3); } else c.som(ti + .2, 'clique', .25);
  });
});

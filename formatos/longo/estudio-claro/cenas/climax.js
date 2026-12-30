/* Climax: o fundo inteiro troca (tema "azul" no mapa). variacao 0 frase com explosao de cartoes · 1 cartao heroi em 3D · 2 palavras batendo.
   dados: texto (aceita *destaque*), midias[], bate (ancora) */
TIPOS['climax'] = NEXL.tipo((raiz, c) => {
  const { el, p, E, lerp, clamp, por, sorte } = c, d = c.dados, v = c.variacao % 3, t0 = c.t(d.bate, .3), r = sorte(17);
  c.som(Math.max(0, t0 - .8), 'subida', .35); c.som(t0, 'baque', .7); c.som(t0 + .05, 'brilho', .3); c.borrar(t0, .5);
  const onda = d.anel && el('abs', raiz, null, { left: '910px', top: '490px', width: '100px', height: '100px', borderRadius: '50%', border: '4px solid var(--dq)' });
  if (onda) c.a(t => { const k = p(t, t0, 1, E.sai); por(onda, { s: lerp(.2, 24, k), o: t < t0 ? 0 : (1 - k) * .7 }); });
  if (v === 0) (d.midias || [0, 1, 2, 3, 4, 5, 6, 7]).forEach((m, i, L) => { const w = 300 + r() * 130, a = i / L.length * 2 * Math.PI + .3, e = c.cartao(raiz, 960 - w / 2, 540 - w * .28, w, w * .5625, { h: 1.5 }); c.midia(e, m, i);
    const rot = (r() - .5) * 22; c.a(t => { const k = p(t, t0 + i * .025, 1.1, E.mola), dr = clamp(t - t0, 0, 9) * 16; por(e, { x: Math.cos(a) * (780 * k + dr), y: Math.sin(a) * (410 * k + dr), r: rot * k, s: k, o: t < t0 ? 0 : 1, blur: (1 - p(t, t0, .5)) * 10 + 1.2 }); }); });
  if (v === 1) { const e = c.cartao(raiz, 480, 440, 960, 540, { h: 2.6 }); c.midia(e, (d.midias || [4])[0], 4); c.entra(e, t0 + .15, { dy: 700, rx: 46, d: 1.1, som: 'whoosh' }); c.luz(e, t0 + .9); }
  const tx = c.titulo(raiz, d.texto, { x: 160, w: 1600, y: v === 1 ? 110 : 400, tam: v === 1 ? 140 : 190, t0, passo: v === 2 ? .45 : .12, max: v === 1 ? 320 : 460 });
  c.a(t => { const k = p(t, t0, .5, E.sai); tx.box.style.transform = `scale(${lerp(1.25, 1, k) + .03 * clamp((t - t0) / c.dur)})`; });
});

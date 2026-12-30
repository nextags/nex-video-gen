/* Citacao (so frase real, com autor). variacao 0 cartao central · 1 frase enorme sem cartao · 2 midia ao lado.
   dados: texto (aceita *destaque*), autor, midia, autorEm */
TIPOS['citacao'] = NEXL.tipo((raiz, c) => {
  const d = c.dados, v = c.variacao % 3, K = c.K;
  if (v === 1) { const a = c.titulo(raiz, d.texto, { x: 160, y: 260, w: 1600, tam: 122, passo: .16, linha: 1.14, max: 580 }); c.entra(c.pilula(raiz, 960, 910, d.autor || '', { centro: true }), a.fim, { dy: 60, som: 'pop' }); return; }
  const card = c.cartao(raiz, v === 2 ? 820 : 260, 200, v === 2 ? 960 : 1400, 680, { h: 1.8 }); c.entra(card, .1, { dy: 500, rx: 24, som: 'whoosh' }); c.luz(card, .8);
  const asp = c.el('abs enfase', card, '“', { left: '58px', top: '-4px', fontSize: '300px', color: K.destaque, lineHeight: 1 }); c.entra(asp, .4, { dy: -100, r: -20, flutua: 4 });
  card.style.setProperty('--tx', K.texto); card.style.setProperty('--dq', K.destaque);
  c.titulo(card, d.texto, { x: 100, y: 210, w: v === 2 ? 770 : 1200, tam: v === 2 ? 72 : 90, t0: .45, passo: .14, linha: 1.2, max: 340 });
  const au = c.el('abs suave forte', card, '— ' + (d.autor || ''), { left: '104px', top: '586px', fontSize: '38px' }); c.entra(au, c.t(d.autorEm, c.dur * .6), { dx: -80, dy: 0 });
  if (v === 2) { const m = c.cartao(raiz, 140, 270, 600, 540, { h: 1.4 }); c.midia(m, d.midia ?? 5, 5); c.entra(m, .3, { dx: -600, ry: 26, base: { ry: 8 }, som: 'swish' }); }
});

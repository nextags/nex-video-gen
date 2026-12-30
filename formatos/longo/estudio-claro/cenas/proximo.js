/* Proximo video, com folga para os elementos da tela final do YouTube. variacao 0 miniatura grande · 1 duas opcoes · 2 miniatura a direita e gancho a esquerda.
   dados: titulo, midia, nome, midia2, nome2, inscrever */
TIPOS['proximo'] = NEXL.tipo((raiz, c) => {
  const d = c.dados, v = c.variacao % 3;
  c.titulo(raiz, d.titulo || 'Agora veja *este*', v === 2 ? { x: 120, y: 340, w: 700, tam: 108, alinha: 'left' } : { y: 90, tam: 104, sublinha: true });
  const faz = (x, y, w, midia, nome, i, ti) => { const e = c.cartao(raiz, x, y, w, w * .5625 + 110, { h: 1.8 }); const m = c.el('abs', e, null, { left: 0, top: 0, width: w + 'px', height: w * .5625 + 'px', overflow: 'hidden' }); c.midia(m, midia, i);
    c.el('abs forte', e, nome || '', { left: '36px', top: w * .5625 + 30 + 'px', fontSize: '42px' }); c.entra(e, ti, { dy: 600, rx: 30, som: 'whoosh' }); c.luz(e, ti + .8); };
  if (v === 1) { faz(120, 330, 800, d.midia ?? 7, d.nome, 7, .3); faz(1000, 330, 800, d.midia2 ?? 3, d.nome2, 3, .5); }
  else faz(v === 2 ? 900 : 500, 280, v === 2 ? 900 : 920, d.midia ?? 7, d.nome, 7, .35);
  if (d.inscrever !== false) c.entra(c.pilula(raiz, v === 2 ? 130 : 960, 940, d.inscrever || 'Inscreva-se', { centro: v !== 2, cheia: true }), 1.4, { dy: 90, som: 'ding' });
});

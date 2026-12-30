/* Titulo com palavra em destaque. variacao 0 centro · 1 esquerda com cartao de midia · 2 enorme empilhado.
   dados: texto, apoio (pilula), apoioEm, midia */
TIPOS['titulo'] = NEXL.tipo((raiz, c) => {
  const d = c.dados, v = c.variacao % 3;
  if (v === 1) { c.titulo(raiz, d.texto, { x: 130, y: 320, w: 800, tam: 118, alinha: 'left', sublinha: true });
    const e = c.cartao(raiz, 1010, 250, 800, 560, { h: 1.6 }); c.midia(e, d.midia ?? 4, 4); c.entra(e, .2, { dx: 700, dy: 80, ry: -28, r: 5, base: { ry: -9 }, som: 'swish' }); c.luz(e, 1); }
  else if (v === 2) c.titulo(raiz, d.texto, { x: 160, y: 210, w: 1600, tam: 210, linha: 1.02, max: 690 });
  else c.titulo(raiz, d.texto, { x: 140, w: 1640, y: 430, tam: 132, sublinha: true });
  if (d.apoio) { const e = c.pilula(raiz, v === 1 ? 134 : 960, v === 2 ? 930 : v === 1 ? 740 : 680, d.apoio, { centro: v !== 1 }); c.entra(e, c.t(d.apoioEm, 1.1), { dy: 70, som: 'pop' }); }
});

/* Antes e depois. variacao 0 divisoria que varre · 1 dois cartoes, o segundo cresce · 2 divisoria de cima para baixo.
   dados: antes:{rotulo,midia}, depois:{rotulo,midia}, titulo, varre (ancora) */
TIPOS['antes-depois'] = NEXL.tipo((raiz, c) => {
  const { el, p, E, lerp } = c, d = c.dados, v = c.variacao % 3;
  const A = d.antes || { rotulo: 'ANTES', midia: 0 }, B = d.depois || { rotulo: 'DEPOIS', midia: 4 }, tv = c.t(d.varre, 1.1);
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 84, tam: 92, sublinha: true });
  if (v === 1) {
    const um = c.cartao(raiz, 160, 340, 760, 500), dois = c.cartao(raiz, 1000, 340, 760, 500);
    c.midia(um, A.midia, 0); c.midia(dois, B.midia, 4);
    c.entra(um, .2, { dx: -500, r: -6, som: 'swish' }); c.entra(dois, tv, { dx: 500, r: 6, som: 'pop' });
    c.a(t => { const k = p(t, tv + .4, .8, E.mola); um.style.filter += ` grayscale(${k}) brightness(${1 - k * .12})`; um.style.transform += ` scale(${1 - .08 * k})`; dois.style.transform += ` scale(${1 + .08 * k})`; dois.style.boxShadow = c.sombra(1 + 1.6 * k); });
    [[A.rotulo, 540], [B.rotulo, 1380]].forEach(([r, x], i) => c.entra(c.pilula(raiz, x, 910, r, { centro: true, cheia: i === 1 }), i ? tv + .25 : .5, { dy: 60 }));
    return;
  }
  const W = 1420, H = 720, card = c.cartao(raiz, 250, d.titulo ? 270 : 180, W, H, { h: 1.6 }); c.entra(card, .1, { dy: 480, rx: 22, som: 'whoosh' });
  const a = el('abs', card, null, { inset: 0 }), b = el('abs', card, null, { inset: 0 }); c.midia(a, A.midia, 0); c.midia(b, B.midia, 4); a.style.filter = 'grayscale(.85) brightness(.9)';
  const linha = el('abs', card, null, { background: '#fff', boxShadow: '0 0 30px rgba(0,0,0,.4)' });
  const punho = el('abs', card, v === 2 ? '▴▾' : '◂▸', { width: '88px', height: '88px', borderRadius: '50%', background: '#fff', color: '#222', display: 'grid', placeItems: 'center', fontSize: '30px', boxShadow: c.sombra(.6) });
  const r1 = c.pilula(card, 32, 32, A.rotulo), r2 = c.pilula(card, 0, 32, B.rotulo, { cheia: true }); r2.style.left = 'auto'; r2.style.right = '32px';
  c.a(t => { const k = lerp(.94, .08, p(t, tv, 1.3, E.recua)) + Math.sin(Math.max(0, t - tv - 1.3) * 1.3) * .05;
    if (v === 2) { const y = k * H; b.style.clipPath = `inset(${y}px 0 0 0)`; Object.assign(linha.style, { left: 0, top: y - 3 + 'px', width: '100%', height: '6px' }); punho.style.left = W / 2 - 44 + 'px'; punho.style.top = y - 44 + 'px'; }
    else { const x = k * W; b.style.clipPath = `inset(0 0 0 ${x}px)`; Object.assign(linha.style, { top: 0, left: x - 3 + 'px', height: '100%', width: '6px' }); punho.style.top = H / 2 - 44 + 'px'; punho.style.left = x - 44 + 'px'; } });
  c.som(tv, 'swish', .35); c.som(tv + 1.1, 'clique', .35);
});

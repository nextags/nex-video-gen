/* Resumo que junta tudo que apareceu. variacao 0 cartoes voam para uma grade · 1 lista que se marca · 2 tudo converge para um centro.
   dados: titulo, itens:[{titulo,icone,quando}] (ou passos) */
TIPOS['resumo'] = NEXL.tipo((raiz, c) => {
  const { el, p, E, por, sorte } = c, d = c.dados, v = c.variacao % 3, K = c.K, L = d.itens || d.passos || [], n = L.length, r = sorte(23);
  c.titulo(raiz, d.titulo || 'O que você leva *daqui*', { y: 100, tam: 100, sublinha: true });
  const cols = v === 1 ? 1 : Math.min(3, n), lin = Math.ceil(n / cols);
  L.forEach((k, i) => {
    const w = v === 1 ? 1100 : 500, h = v === 1 ? Math.min(128, 660 / n - 20) : Math.min(300, 660 / lin - 36);
    const x = v === 1 ? 410 : 960 - (cols * (w + 36) - 36) / 2 + (i % cols) * (w + 36), y = 310 + Math.floor(i / cols) * (h + (v === 1 ? 20 : 36));
    const e = c.cartao(raiz, x, y, w, h, { h: 1 }), ti = c.t(k.quando, .5 + i * .28);
    e.innerHTML = v === 1 ? `<div class="abs forte ok" style="left:30px;top:${h / 2 - 32}px;width:64px;height:64px;border-radius:32px;background:${K.destaque};color:#fff;display:grid;place-items:center;font-size:38px">✓</div><div class="abs forte" style="left:128px;top:${h / 2 - 27}px;font-size:44px">${k.titulo}</div>`
      : `<div class="abs" style="left:40px;top:${h / 2 - 80}px">${c.icone(k.icone || 'estrela', c.acento(i), 68)}</div><div class="abs forte" style="left:40px;top:${h / 2 + 12}px;width:440px;font-size:44px">${k.titulo}</div>`;
    if (v === 1) { c.entra(e, ti, { dx: -700, r: -4, som: 'swish' }); const ok = e.querySelector('.ok'); c.a(t => por(ok, { s: p(t, ti + .45, .5, E.mola) })); c.som(ti + .45, 'clique', .3); }
    else { c.entra(e, ti, { dx: (r() - .5) * 2000, dy: i % 2 ? 700 : -500, r: (r() - .5) * 60, s: 1.3, d: .9, som: 'pop' });
      if (v === 2) c.a(t => { const k2 = p(t, c.dur - 1.1 + i * .03, .7, E.recua); e.style.transform += ` translate(${(960 - x - w / 2) * k2}px,${(640 - y - h / 2) * k2}px) scale(${1 - .8 * k2})`; }); }
    c.luz(e, ti + .6);
  });
});

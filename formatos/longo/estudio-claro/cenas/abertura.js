/* Abertura: vitrine de videos em perspectiva. variacao 0 fila curva · 1 parede inclinada · 2 leque.
   dados: titulo, titulo2, midias[], troca (ancora da 2a frase), protagonista:false para nao entregar o cartao central */
TIPOS['abertura'] = NEXL.tipo((raiz, c) => {
  const { caixa, por, p, E, clamp, lerp } = c, d = c.dados, v = c.variacao % 3;
  const midias = d.midias || [2, 7, 0, 3, 1, 8, 4, 6, 9, 5];
  const n = midias.length, W = 720, H = 405, tTroca = c.t(d.troca, c.dur * .52), tFim = c.dur - .36;
  const palco = caixa(raiz, 0, 0, 1920, 1080); palco.style.perspective = '1700px';
  const veu = caixa(raiz, 0, 0, 1920, 1080);
  veu.style.background = 'radial-gradient(ellipse 60% 44% at 50% 50%, rgba(4,4,8,.82), rgba(4,4,8,.28) 70%, transparent)';
  const cards = midias.map((m, i) => { const e = c.cartao(palco, (1920 - W) / 2, (1080 - H) / 2, W, H, { h: 2 }); e.style.background = '#111'; c.midia(e, m && m.nota ? { ...m, some: d.apaga != null ? c.t(d.apaga) + Math.abs(i) * .03 : null } : m, i); c.luz(e, .3 + i * .12); return e; });
  const po = i => { const q = ((i % n) + n) % n; return q > n / 2 ? q - n : q; };
  /* quando a fala mostra algo que acontece no proprio cartao (apaga), a frase vai embaixo e o centro fica a vista */
  const baixo = d.apaga != null || d.tituloBaixo, yTit = baixo ? 832 : 440;
  c.a(t => {
    /* a fila corre e assenta com o primeiro cartao no centro */
    const giro = lerp(-3.4, 0, p(t, 0, 2.2, E.sai)) - .06 * clamp(t - 2.2, 0, 9) * (1 - p(t, tFim - .9, .8, E.vai));
    const escuro = p(t, .8, .7, E.vai), some = p(t, tFim - .14, .4, E.antecipa);
    veu.style.opacity = baixo ? 0 : escuro;
    cards.forEach((e, i) => {
      const u = po(i + giro), a = p(t, Math.abs(po(i)) * .05, .9, E.mola), centro = i === 0;
      let o;
      if (v === 0) o = { x: u * 660, z: -Math.abs(u) * 240, ry: -u * 22, y: Math.sin(t * 1.3 + i) * 5 };
      else if (v === 1) { const lin = i % 3 - 1; o = { x: (Math.floor(i / 3) - 1.5) * 800 + t * 60 * (lin || 1), y: lin * 430, z: -500, ry: -24, rx: 12, r: -5 }; }
      else o = { x: u * 260, y: Math.abs(u) ** 2 * 34, z: -Math.abs(u) * 120, r: u * 7 };
      const fora = some * (centro ? 0 : 1), olho = baixo && centro ? 0 : 1;
      por(e, { x: o.x + fora * u * 800, y: (o.y || 0) + (1 - a) * 240, z: (o.z || 0) - (1 - a) * 500, ry: o.ry || 0, rx: o.rx || 0, r: o.r || 0,
        o: clamp(a * 3 + .25) * (1 - fora) * (centro && d.protagonista !== false && t >= tFim ? 0 : 1) * (Math.abs(u) > 3.4 ? 0 : 1),
        blur: olho * escuro * (centro ? 3 : 4) * (centro ? 1 - p(t, tFim - .5, .45, E.vai) : 1) + fora * 16 + Math.max(0, Math.abs(u) - 1) * 2,
        filtro: `brightness(${1 - olho * escuro * (centro ? .34 : .44) * (centro ? 1 - p(t, tFim - .5, .45, E.vai) : 1)})` });
      e.style.zIndex = 100 - Math.round(Math.abs(u) * 10);
    });
  });
  veu.style.zIndex = 101; palco.style.transformStyle = 'flat';
  const estilo = a => { a.box.style.zIndex = 102; a.box.style.textShadow = '0 8px 44px rgba(0,0,0,.6)'; };
  if (d.titulo) estilo(c.titulo(raiz, d.titulo, { y: yTit, tam: baixo ? 120 : 138, t0: c.t(d.quando, .6), sai: d.titulo2 ? tTroca - .26 : tFim - .14 }));
  if (d.titulo2) estilo(c.titulo(raiz, d.titulo2, { y: yTit, tam: baixo ? 120 : 138, t0: tTroca, sai: tFim - .14, sublinha: true }));
  c.som(.05, 'whoosh', .35); c.som(1.0, 'swish', .2); c.som(tTroca + .05, 'baque', .35); c.borrar(0, 1.2); c.borrar(tFim - .1, .4);
  if (d.protagonista !== false) c.vivo([{ t: tFim, dur: .001, o: 1, x: 960, y: 540, w: W, h: H, raio: c.K.raio, elev: 2, escala: 1, face: midias[0] && midias[0].nota ? { forma: 'nota', ...midias[0].nota } : { forma: 'midia', midia: midias[0], indice: 0 }, apaga: d.apaga != null ? 1 : 0 }]);
});

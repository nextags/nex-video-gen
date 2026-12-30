/* Documento: a materia na mesa. A folha (o protagonista) e lida, grifada, relida e perde a tinta, cada coisa na palavra
   que a diz; a pergunta vem a frente com o resto desfocado; a folha recua e os cartoes saem de tras dela.
   dados: nota:{titulo,linhas}, le, grifa, rele, seloRele, esquece, pergunta, foco, reabre, titulo, tituloEm, cartoes:[{titulo,texto,icone,quando}] */
TIPOS['documento'] = NEXL.tipo((raiz, c) => {
  const { p, E, clamp } = c, d = c.dados, K = c.K, L = d.cartoes || [], n = L.length, face = { forma: 'nota', ...d.nota };
  const tLe = c.t(d.le, .5), tGr = c.t(d.grifa, tLe + .8), tRe = c.t(d.rele, tGr + .8), tEs = c.t(d.esquece, tRe + 1);
  const tFoco = d.pergunta ? c.t(d.foco, tEs + .8) : null, tAbre = c.t(d.reabre, (tFoco ?? tEs) + 1), recolhe = d.recolhe ? c.dur - .42 : null;
  const yFim = 860;
  const ch = [
    { t: 0, dur: .7, x: 960, y: 540, w: 1120, h: 630, raio: K.raio, elev: 2, o: 1, escala: 1, giro: 0, foco: 0, face, lido: 0, grifo: 0 },
    { t: 0, dur: .3, ease: 'linear', apaga: 0 },
    { t: tLe, dur: Math.max(.3, tGr - tLe - .05), ease: 'linear', lido: 1 },
    { t: tGr, dur: .7, ease: 'vai', grifo: 1 },
    { t: tRe - .02, dur: .001, lido: 1.001 }, { t: tRe, dur: .8, ease: 'linear', lido: 2 },
    { t: tEs, dur: 1, ease: 'vai', apaga: 1 }];
  if (tFoco != null) ch.push({ t: tFoco, dur: .45, ease: 'vai', foco: 1 });
  if (n) ch.push({ t: tAbre, dur: .8, ease: 'recua', y: yFim, w: 500, h: 281, foco: 0, elev: 1.4, apaga: 1 });
  c.vivo(ch); c.borrar(0, .35); if (n) c.borrar(tAbre + .1, .45);
  if (d.seloRele) { const s = c.pilula(c.camadas.interface, 960, 132, d.seloRele, { centro: true, cheia: true }); s.style.fontSize = '46px'; s.style.left = 960 - s.offsetWidth / 2 + 'px';
    const fim = tFoco ?? c.dur; c.a(t => { const a = p(t, tRe, .5, E.mola), b = p(t, fim, .3, E.antecipa); c.por(s, { y: (1 - a) * -90 - b * 120, o: t < tRe ? 0 : clamp(a * 2) * (1 - clamp(b)), blur: (1 - clamp(a * 2)) * 8 }); }); }
  if (d.pergunta) c.titulo(c.camadas.interface, d.pergunta, { y: 366, tam: 280, t0: tFoco + .06, sai: tAbre - .08, ancora: false });
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 112, tam: 112, t0: c.t(d.tituloEm, tAbre + .25), sai: recolhe, sublinha: true });
  L.forEach((k, i) => {
    const w = 440, h = 390, gap = 48, x = 960 - (n * w + (n - 1) * gap) / 2 + i * (w + gap), y = 290;
    const e = c.cartao(raiz, x, y, w, h), ti = c.t(k.quando, tAbre + .35 + i * .32);
    e.innerHTML = `<div class="abs" style="left:38px;top:38px;width:118px;height:118px;border-radius:32px;background:${K.cor2};display:grid;place-items:center">${c.icone(k.icone, c.acento(i), 76)}</div><div class="abs forte" style="left:38px;top:204px;font-size:68px">${k.titulo}</div><div class="abs suave" style="left:40px;top:298px;width:380px;font-size:34px;line-height:1.3">${k.texto || ''}</div>`;
    /* saem de tras da folha, cada um na sua palavra */
    c.entra(e, ti, { dx: 960 - (x + w / 2), dy: yFim - (y + h / 2), s: .4, r: (i - 1) * -10, d: .85, flutua: 3, fase: i * 1.7 });
    if (recolhe != null) { c.a(t => { const k2 = p(t, recolhe + i * .03, .36, E.antecipa); if (k2 > 0) { e.style.transform += ` translate(${(960 - (x + w / 2)) * k2}px,${(yFim - (y + h / 2)) * k2}px) scale(${1 - .65 * k2})`; e.style.opacity = 1 - clamp(k2 * 1.6 - .6); } }); c.borrar(recolhe, .4); }
  });
});

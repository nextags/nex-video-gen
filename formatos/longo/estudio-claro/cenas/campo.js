/* Campo que digita e, na mesma composicao, abre prova, pergunta em foco e cartoes saindo de tras.
   variacao 0 cartoes em fileira · 1 em leque · 2 em coluna.
   dados: texto, digita, envia, painel:{midia,rotulo,carimbo}, pergunta, foco, reabre, titulo, cartoes:[{titulo,texto,icone,quando}] */
TIPOS['campo'] = NEXL.tipo((raiz, c) => {
  const { el, caixa, por, p, E, clamp, lerp } = c, d = c.dados, v = c.variacao % 3, K = c.K;
  const texto = d.texto || 'como lembrar do que estudei?', cps = d.cps || 26, W = 1080, H = 132;
  const tDig = c.t(d.digita, .45), fim = tDig + texto.length / cps;
  const tEnv = d.envia != null ? c.t(d.envia) : fim + .3;
  const L = d.cartoes || [], n = L.length;
  const tFoco = d.pergunta ? c.t(d.foco, tEnv + 2) : null, tAbre = tFoco != null ? c.t(d.reabre, tFoco + 1) : tEnv + .15;
  const face = { forma: 'campo', texto, larg: W }, face2 = { forma: 'campo', texto: d.texto2 || '', vazio: d.vazio || 'o que funciona?', icone: 'ideia', larg: W };
  const ch = [{ t: -.06, dur: .75, x: 960, y: 540, w: W, h: H, raio: 66, elev: 1.3, o: 1, escala: 1, face, digitado: 0, arco: 40, foco: 0 },
    { t: tDig, dur: texto.length / cps, ease: 'linear', digitado: texto.length },
    { t: .5, dur: tEnv - .5, ease: 'linear', escala: 1.1 },
    { t: tEnv, dur: .36, ease: 'linear', clique: 1 }, { t: tEnv + .37, dur: .001, clique: 0 }];
  ch.push({ t: tEnv + .14, dur: .75, ease: 'recua', ...(d.painel ? { y: 168, escala: .86 } : { escala: 1 }) });
  if (tFoco != null) ch.push({ t: tFoco, dur: .45, ease: 'vai', foco: 1 });
  const yFim = v === 2 ? 900 : 768;
  const recolhe = d.recolhe ? c.dur - .42 : null;
  ch.push({ t: tAbre, dur: .8, ease: 'recua', y: n ? yFim : 540, foco: 0, escala: 1, elev: 1.6, face: tFoco != null || d.texto2 ? face2 : face });
  if (tFoco != null || d.texto2) ch.push({ t: tAbre, dur: .001, digitado: 0 });
  c.vivo(ch); c.borrar(0, .3); c.borrar(tEnv + .2, .4); c.borrar(tAbre + .1, .45);
  for (let k = 0; k < texto.length; k += 2) c.som(tDig + k / cps, 'tecla', .12 + (k % 3) * .03);
  c.som(tEnv, 'clique', .6); c.som(tEnv + .15, 'swish', .3);
  /* cursor que vem clicar */
  const cur = el('abs', c.camadas.interface, '<svg width="66" height="76" viewBox="0 0 24 28"><path d="M3 2l17 13-8 1 5 9-4 2-4-9-6 5z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>', { left: 0, top: 0 });
  c.a(t => { const a = p(t, tEnv - .7, .7, E.vai), s = p(t, tEnv + .22, .35, E.antecipa), cl = Math.sin(Math.PI * p(t, tEnv, .22, E.linear));
    por(cur, { x: lerp(1720, 1446, a) + s * 280, y: lerp(940, 544, a) - Math.sin(a * Math.PI) * 90 + s * 260, s: 1 - cl * .18, o: t > tEnv - .7 && s < 1 ? 1 : 0 }); });
  /* prova: o que acontece hoje */
  const contexto = [];
  if (d.painel) {
    const card = c.cartao(raiz, 400, 300, 1120, 640, { h: 1.6 }); c.midia(card, d.painel.midia, 0); contexto.push(card);
    const rot = d.painel.rotulo ? c.pilula(card, 34, 34, d.painel.rotulo) : null;
    if (rot) { card.style.overflow = 'visible'; rot.style.top = '-32px'; rot.style.left = '48px'; rot.style.zIndex = 3; }
    const car = d.painel.carimbo ? c.pilula(card, 540, 500, d.painel.carimbo, { centro: true, cheia: true }) : null;
    if (car) { car.style.fontSize = '54px'; car.style.left = (540 - car.offsetWidth / 2) + 'px'; }
    c.a(t => { const a = p(t, tEnv + .4, .9, E.mola), s = p(t, tAbre - .1, .4, E.antecipa);
      por(card, { y: (1 - a) * 700 + s * 900, rx: (1 - a) * 24, s: lerp(.84, 1, a) * (1 + .03 * clamp((t - tEnv) / 3)), persp: 1600, o: t < tEnv + .4 || s >= 1 ? 0 : 1, blur: (1 - p(t, tEnv + .4, .4)) * 14 + clamp(s) * 14 });
      if (rot) por(rot, { y: (1 - p(t, tEnv + .9, .6, E.mola)) * -110 });
      if (car) { const k = p(t, c.t(d.painel.carimboEm, tEnv + 1.6), .5, E.mola); por(car, { s: lerp(2.2, 1, k), r: lerp(-20, -3, k), o: clamp(k * 3), blur: (1 - clamp(k * 1.6)) * 8 }); } });
    c.som(tEnv + .45, 'whoosh', .28); c.borrar(tEnv + .4, .35); if (car) c.som(c.t(d.painel.carimboEm, tEnv + 1.6) + .05, 'baque', .35);
    c.foco(contexto, tFoco ?? 99, tAbre + 9);
  }
  /* a pergunta vem a frente, o contexto desfoca e apaga */
  if (d.pergunta) { const q = c.titulo(c.camadas.interface, d.pergunta, { y: 366, tam: 280, t0: tFoco + .06, sai: tAbre - .08, ancora: false }); q.box.style.textShadow = '0 20px 60px rgba(20,30,60,.16)'; c.som(tFoco + .08, 'subida', .2); c.som(tFoco + .3, 'brilho', .22); }
  if (d.titulo) c.titulo(raiz, d.titulo, { y: v === 2 ? 76 : 120, tam: 108, t0: c.t(d.tituloEm, tAbre + .25), sai: recolhe, sublinha: true });
  L.forEach((k, i) => {
    const w = 440, h = 390, gap = 48, x = v === 2 ? 560 : 960 - (n * w + (n - 1) * gap) / 2 + i * (w + gap), y = v === 2 ? 250 + i * 176 : 266 + (v === 1 ? Math.abs(i - (n - 1) / 2) * 36 : 0);
    const e = v === 2 ? c.cartao(raiz, x, y, 800, 150) : c.cartao(raiz, x, y, w, h), cor = c.acento(i);
    e.innerHTML = v === 2 ? `<div class="abs" style="left:36px;top:40px">${c.icone(k.icone, cor, 70)}</div><div class="abs forte" style="left:148px;top:30px;font-size:46px">${k.titulo}</div><div class="abs suave" style="left:150px;top:92px;font-size:30px">${k.texto || ''}</div>`
      : `<div class="abs" style="left:38px;top:38px;width:118px;height:118px;border-radius:32px;background:${K.cor2};display:grid;place-items:center">${c.icone(k.icone, cor, 76)}</div><div class="abs forte" style="right:38px;top:36px;font-size:44px;color:${K.suave};opacity:.5">${i + 1}</div><div class="abs forte" style="left:38px;top:204px;font-size:68px">${k.titulo}</div><div class="abs suave" style="left:40px;top:298px;width:370px;font-size:34px;line-height:1.3">${k.texto || ''}</div>`;
    const ti = c.t(k.quando, tAbre + .35 + i * .32);
    c.luz(e, ti + .5);
    /* saem de tras do campo, um sobre o tempo do outro */
    c.entra(e, ti, { dx: v === 2 ? 0 : 960 - (x + w / 2), dy: yFim - (y + (v === 2 ? 75 : h / 2)), s: .4, r: v === 1 ? (i - (n - 1) / 2) * -14 : (i - 1) * -10, d: .85, som: 'pop', flutua: 4, fase: i * 1.7, base: { r: v === 1 ? (i - (n - 1) / 2) * 7 : 0 } });
    /* antes de sair, os cartoes voltam para tras do campo, que vira a cena seguinte */
    if (recolhe != null) { c.a(t => { const k2 = p(t, recolhe + i * .03, .36, E.antecipa); if (k2 > 0) { e.style.transform += ` translate(${(960 - (x + w / 2)) * k2}px,${(yFim - (y + h / 2)) * k2}px) scale(${1 - .65 * k2})`; e.style.opacity = 1 - clamp(k2 * 1.6 - .6); } }); c.borrar(recolhe, .4); }
  });
});

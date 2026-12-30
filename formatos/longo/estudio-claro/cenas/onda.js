/* Onda de som com batidas. variacao 0 barras espelhadas com cabecote · 1 barras em pe · 2 circulo.
   dados: titulo, bpm, rotulo, quadros:[{titulo,valor,quando}] */
TIPOS['onda'] = NEXL.tipo((raiz, c) => {
  const { el, p, E, clamp } = c, d = c.dados, v = c.variacao % 3, K = c.K, bpm = d.bpm || 100, r = c.sorte(c.id.length * 7 + 3);
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 100, tam: 96, sublinha: true });
  const N = v === 2 ? 110 : 140, amp = Array.from({ length: N }, (_, i) => .18 + .82 * Math.abs(Math.sin(i * .19) * .6 + (r() - .5) * .9));
  const W = v === 2 ? 660 : 1560, H = v === 2 ? 660 : 400, baixo = v === 2 && (d.quadros || []).length, card = c.cartao(raiz, baixo ? 180 : 960 - W / 2, v === 2 ? 300 : 320, W, H, { h: 1.5 }); if (v === 2) card.style.borderRadius = '50%';
  c.entra(card, .1, { dy: 420, rx: 18, som: 'whoosh' }); c.luz(card, .7);
  const bars = amp.map(() => el('abs', card, null, { width: (v === 2 ? 7 : 6) + 'px', borderRadius: '4px' }));
  const beats = v === 2 ? [] : Array.from({ length: 9 }, (_, i) => el('abs', card, `<i style="position:absolute;left:-9px;top:-10px;width:22px;height:22px;border-radius:11px;background:${K.destaque}"></i>`, { left: 90 + i * 172 + 'px', top: '50px', width: '4px', height: H - 100 + 'px', background: K.destaque, transformOrigin: '50% 0' }));
  c.a(t => {
    const cab = p(t, .6, c.dur - .9, E.linear), pulso = Math.exp(-((t * bpm / 60) % 1) * 6);
    bars.forEach((b, i) => { const a = p(t, .25 + i * .004, .6, E.mola), passou = i / N < cab; const h = amp[i] * (v === 2 ? 110 : 250) * a * (1 + pulso * .22 * (passou ? 1 : .3));
      b.style.height = Math.max(4, h) + 'px'; b.style.background = passou ? K.destaque : K.suave; b.style.opacity = passou ? 1 : .45;
      if (v === 2) { b.style.left = W / 2 - 3 + 'px'; b.style.top = H / 2 - h / 2 + 'px'; b.style.transform = `rotate(${i / N * 360}deg) translateY(-236px)`; }
      else { b.style.left = 50 + i * (1460 / N) + 'px'; b.style.top = (v === 1 ? H - 60 - h : H / 2 - h / 2) + 'px'; } });
    beats.forEach((b, i) => { const a = p(t, 1 + i * .12, .45, E.mola); b.style.transform = `scaleY(${a})`; b.style.opacity = a > 0 ? .5 : 0; });
  });
  if (v === 2) el('abs forte', card, bpm + '<br><span class="suave" style="font-size:40px">BPM</span>', { left: 0, top: H / 2 - 100 + 'px', width: W + 'px', textAlign: 'center', fontSize: '140px', lineHeight: 1 });
  else if (d.rotulo !== '') c.pilula(card, 28, H - 76, d.rotulo || bpm + ' BPM');
  for (let i = 0; i < 6; i++) c.som(1.2 + i * 60 / bpm, 'clique', .18);
  (d.quadros || []).forEach((q, i, L) => { const w = 480, e = c.cartao(raiz, v === 2 ? 1040 : 960 - (L.length * (w + 40) - 40) / 2 + i * (w + 40), v === 2 ? 310 + i * 224 : 770, v === 2 ? 700 : w, 200); e.innerHTML = `<div class="abs suave" style="left:36px;top:28px;font-size:32px">${q.titulo}</div><div class="abs forte" style="left:36px;top:82px;font-size:80px">${q.valor}</div>`; c.entra(e, c.t(q.quando, 1.6 + i * .35), { dy: 280, som: 'pop' }); });
});

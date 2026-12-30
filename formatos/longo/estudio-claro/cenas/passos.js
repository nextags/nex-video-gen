/* Passos: os mesmos dados em cinco formas. dados.forma (ou variacao): 'cartoes' · 'lista' · 'pilha' (3D) · 'digita' · 'marcas'.
   dados: titulo, passos:[{titulo,texto,icone,quando}] */
TIPOS['passos'] = NEXL.tipo((raiz, c) => {
  const { el, p, E, clamp, lerp, por } = c, d = c.dados, K = c.K, L = d.passos || [], n = L.length;
  const FORMAS = ['cartoes', 'lista', 'pilha', 'digita', 'marcas'], forma = d.forma || FORMAS[c.variacao % 5];
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 110, tam: 100, sublinha: true });
  const tq = L.map((k, i) => c.t(k.quando, .9 + i * ((c.dur - 1.8) / n)));
  const bola = (i, x, y, t = 96) => `<div class="abs forte num" style="left:${x}px;top:${y}px;width:${t}px;height:${t}px;border-radius:${t * .32}px;display:grid;place-items:center;font-size:${t * .5}px">${i + 1}</div>`;
  const acende = (num, on) => { num.style.background = on > .2 ? K.destaque : K.cor2; num.style.color = on > .2 ? '#fff' : K.suave; };
  if (forma === 'cartoes') L.forEach((k, i) => {
    const e = c.cartao(raiz, 960 - (n * 520 - 40) / 2 + i * 520, 380, 480, 440, { h: 1 });
    e.innerHTML = bola(i, 40, 40) + `<div class="abs" style="right:40px;top:50px">${c.icone(k.icone || 'estrela', c.acento(i), 76)}</div><div class="abs forte" style="left:40px;top:196px;width:400px;font-size:52px;line-height:1.08">${k.titulo}</div><div class="abs suave" style="left:42px;top:328px;width:400px;font-size:30px;line-height:1.3">${k.texto || ''}</div>`;
    const num = e.querySelector('.num');
    c.entra(e, .3 + i * .16, { dy: 500, r: (i - 1) * 6, som: 'pop', fase: i });
    c.a(t => { const on = p(t, tq[i], .5, E.mola), f = on * (1 - (i + 1 < n ? p(t, tq[i + 1], .4, E.vai) : 0)); acende(num, on);
      e.style.transform += ` translateY(${-28 * f}px) scale(${1 + .045 * f})`; e.style.boxShadow = c.sombra(.8 + f * 1.6); e.style.filter += ` saturate(${lerp(.4, 1, on)})`; });
    c.som(tq[i], 'clique', .4); c.luz(e, tq[i]);
  });
  else if (forma === 'lista') { const h = Math.min(170, 660 / n - 24); L.forEach((k, i) => {
    const e = c.cartao(raiz, 420, 320 + i * (h + 24), 1080, h, { h: 1 });
    e.innerHTML = bola(i, 34, h / 2 - 46, 92) + `<div class="abs forte" style="left:164px;top:${h / 2 - (k.texto ? 56 : 30)}px;font-size:50px">${k.titulo}</div><div class="abs suave" style="left:166px;top:${h / 2 + 12}px;font-size:32px">${k.texto || ''}</div>`;
    const num = e.querySelector('.num');
    c.entra(e, .3 + i * .16, { dx: -760, r: -4, som: 'swish', fase: i });
    c.a(t => { const on = p(t, tq[i], .5, E.mola), f = on * (1 - (i + 1 < n ? p(t, tq[i + 1], .4, E.vai) : 0)); acende(num, on); e.style.transform += ` translateX(${34 * f}px) scale(${1 + .035 * f})`; e.style.boxShadow = c.sombra(.7 + f * 1.4); });
    c.som(tq[i], 'clique', .4); }); }
  else if (forma === 'pilha') L.map((k, i) => {
    const e = c.cartao(raiz, 510, 420, 900, 420, { h: 1.4 });
    e.innerHTML = bola(i, 56, 56, 110) + `<div class="abs" style="right:56px;top:64px">${c.icone(k.icone || 'estrela', c.acento(i), 92)}</div><div class="abs forte" style="left:58px;top:214px;font-size:70px">${k.titulo}</div><div class="abs suave" style="left:60px;top:316px;width:780px;font-size:34px">${k.texto || ''}</div>`;
    acende(e.querySelector('.num'), 1);
    c.a(t => { const a = p(t, .2 + (n - i) * .1, .8, E.mola);
      let prof = 0, saiu = 0; for (let j = 1; j < n; j++) if (j > i) saiu += 0;
      const atual = L.reduce((s, _, j) => s + (j ? p(t, tq[j], .6, E.mola) : 0), 0); prof = i - atual;
      const fora = clamp(-prof);
      por(e, { x: -fora * 1500, y: (1 - a) * 700 - Math.max(0, prof) * 96, z: -Math.max(0, prof) * 260, r: -fora * 14, persp: 1700, o: clamp(a * 2) * (1 - clamp((-prof - .8) * 5)),
        blur: Math.max(0, prof) * 2.2 + fora * 8 + (1 - p(t, .2, .4)) * 10, filtro: `brightness(${1 - Math.max(0, prof) * .05})` });
      e.style.zIndex = 20 - i; });
    if (i) { c.som(tq[i], 'swish', .35); c.borrar(tq[i], .35); }
  });
  else { const h = Math.min(150, 640 / n), card = c.cartao(raiz, 360, 310, 1200, 90 + n * h, { h: 1.6 }); c.entra(card, .15, { dy: 520, rx: 20, som: 'whoosh' });
    L.forEach((k, i) => {
      const y = 48 + i * h;
      const caixinha = el('abs', card, '<svg width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 12.5l4.5 4.5L18.5 7.5" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>', { left: '56px', top: y + h / 2 - 38 + 'px', width: '76px', height: '76px', borderRadius: '22px', border: `4px solid ${K.cor2}`, display: 'grid', placeItems: 'center' });
      const tit = el('abs forte', card, '', { left: '170px', top: y + h / 2 - 34 + 'px', fontSize: '54px', whiteSpace: 'nowrap' });
      const traco = caixinha.querySelector('path');
      if (forma === 'digita') { c.digita(tit, k.titulo, tq[i], 22); for (let q = 0; q < k.titulo.length; q += 2) c.som(tq[i] + q / 22, 'tecla', .14); }
      else { tit.textContent = k.titulo; c.entra(tit, .35 + i * .15, { dx: -70, dy: 0, flutua: 0 }); }
      const quando = forma === 'digita' ? tq[i] + k.titulo.length / 22 + .1 : tq[i];
      c.a(t => { const on = p(t, quando, .45, E.mola); caixinha.style.background = on > .15 ? c.positivo : 'transparent'; caixinha.style.borderColor = on > .15 ? c.positivo : K.cor2; caixinha.style.transform = `scale(${1 + .25 * Math.sin(Math.PI * clamp(on))})`; traco.setAttribute('stroke-dashoffset', 1 - p(t, quando + .08, .35, E.vai)); });
      c.som(quando, 'clique', .45); c.som(quando + .1, 'pop', .25);
    }); }
});

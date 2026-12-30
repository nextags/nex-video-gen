/* Alerta, "um porem". variacao 0 errado x certo (o errado e riscado) · 1 selo grande · 2 faixa de aviso. Use tema "vermelho".
   dados: titulo, errado:{titulo,texto,icone}, certo:{...}, entra, risca, vira, aviso */
TIPOS['alerta'] = NEXL.tipo((raiz, c) => {
  const { el, por, p, E, clamp, lerp } = c, d = c.dados, v = c.variacao % 3, K = c.K, verm = K.destaque;
  const fim = c.ultima ? null : c.dur - .38;
  c.titulo(raiz, d.titulo || 'Só que tem um *porém.*', { y: v === 0 ? 180 : 150, tam: 132, t0: c.t(d.tituloEm, .12), sai: fim });
  c.som(.05, 'erro', .22);
  if (v === 0) {
    const tE = c.t(d.entra, .55), tR = c.t(d.risca, c.dur * .45), tV = c.t(d.vira, c.dur * .65);
    const faz = (k, x, ruim) => { const e = c.cartao(raiz, x, 400, 720, 520, { h: 1.3 });
      e.innerHTML = `<div class="abs" style="left:54px;top:54px;width:132px;height:132px;border-radius:36px;background:${K.cor2};display:grid;place-items:center">${c.icone(k.icone, ruim ? verm : c.positivo, 84)}</div><div class="abs forte nm" style="left:54px;top:232px;font-size:82px;white-space:nowrap">${k.titulo}</div><div class="abs suave" style="left:58px;top:356px;width:610px;font-size:42px;line-height:1.3">${k.texto}</div>`; return e; };
    const a = faz(d.errado, 200, true), b = faz(d.certo, 1000, false);
    const larg = a.querySelector('.nm').offsetWidth;
    const risco = el('abs', a, '', { left: '44px', top: '280px', width: larg + 24 + 'px', height: '15px', background: verm, borderRadius: '9px', transformOrigin: '0 50%' });
    const x = el('abs', a, '✕', { right: '46px', top: '40px', fontSize: '120px', color: verm, fontWeight: 900, lineHeight: 1 });
    const ok = el('abs', b, '✓', { right: '50px', top: '40px', fontSize: '120px', color: c.positivo, fontWeight: 900, lineHeight: 1 });
    if (d.deGrafico) viraCartao(c, a, d.deGrafico, tE, fim);
    else c.entra(a, tE, { dx: -640, r: -10, base: { r: -1.6 }, som: 'swish', sai: fim });
    c.entra(b, tE + .18, { dx: 640, r: 10, base: { r: 1.6 }, sai: fim && fim + .05 });
    c.a(t => { const r = p(t, tR, .35, E.vai), m = p(t, tR + .1, .5, E.mola), o = p(t, tV, .6, E.mola), q = p(t, tV + .08, .5, E.mola);
      risco.style.transform = `rotate(-3deg) scaleX(${r})`; por(x, { s: lerp(2.8, 1, m), r: (1 - m) * -40, o: clamp(m * 2) }); por(ok, { s: lerp(2.8, 1, q), o: clamp(q * 2) });
      a.style.filter = (d.deGrafico ? '' : a.style.filter) + ` grayscale(${r * .55})`;
      if (t > tR) a.style.transform += ` translateX(${Math.sin((t - tR) * 45) * 18 * Math.exp(-(t - tR) * 9)}px) scale(${1 - .06 * o})`;
      b.style.transform += ` translateX(${-o * 30}px) scale(${1 + .08 * o})`; b.style.boxShadow = c.sombra(1.3 + o * 1.5);
    });
    c.som(tR, 'erro', .35); c.som(tR + .12, 'baque', .35); c.som(tV + .1, 'sucesso', .3); c.borrar(tR + .1, .25);
  } else {
    const e = c.cartao(raiz, v === 1 ? 600 : 220, v === 1 ? 410 : 500, v === 1 ? 720 : 1480, v === 1 ? 470 : 250, { h: 2 });
    e.innerHTML = v === 1 ? `<div class="abs" style="left:270px;top:54px">${c.icone('alerta', verm, 180)}</div><div class="abs forte" style="left:40px;width:640px;top:270px;text-align:center;font-size:50px;line-height:1.2">${d.aviso || ''}</div>`
      : `<div class="abs" style="left:0;top:0;width:26px;height:250px;background:${verm}"></div><div class="abs" style="left:80px;top:62px">${c.icone('alerta', verm, 126)}</div><div class="abs forte" style="left:256px;top:68px;width:1170px;font-size:50px;line-height:1.25">${d.aviso || ''}</div>`;
    c.entra(e, .5, { dy: 420, r: -6, som: 'baque' }); c.luz(e, 1.1);
  }
});

/* o cartao do grafico (150,186 1620x760) encolhe ate o lugar do primeiro cartao (200,400 720x520) levando a curva;
   na palavra do cartao, a curva da lugar ao conteudo dele. dados.deGrafico: {pontos:[{x,v}], revisoes:[{x}]} */
function viraCartao(c, a, g, tE, fim) {
  const { p, E, lerp, clamp, K } = c, dentro = [...a.children];
  const gx = x => 140 + x * 1020, gy = v => 614 - v * 4.2, P = g.pontos, R = g.revisoes || [], queda = [46, 28, 16, 10];
  const pts = P.map(q => [gx(q.x), gy(q.v)]);
  const azul = pts.reduce((s, q, i) => i ? s + `C${pts[i - 1][0] + (q[0] - pts[i - 1][0]) * .2} ${pts[i - 1][1] + (q[1] - pts[i - 1][1]) * .65} ${pts[i - 1][0] + (q[0] - pts[i - 1][0]) * .55} ${q[1]} ${q[0]} ${q[1]}` : `M${q}`, '');
  const verde = R.map((q, i) => { const x0 = gx(q.x), x1 = i + 1 < R.length ? gx(R[i + 1].x) : 1160, antes = i ? gy(100 - queda[i - 1]) : gy(P.reduce((m, b) => b.x <= q.x + .001 ? b : m, P[0]).v), f = gy(100 - queda[i]);
    return `<path d="M${x0} ${antes}L${x0} ${gy(100)}C${x0 + (x1 - x0) * .2} ${gy(100) + (f - gy(100)) * .65} ${x0 + (x1 - x0) * .55} ${f} ${x1} ${f}"/>`; }).join('');
  const box = c.el('abs', a, `<svg viewBox="110 150 1090 500" width="100%" height="100%" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${azul}" stroke="${NEXL.tema('creme', c.estilo).cartao.destaque}" stroke-width="12" opacity=".4"/><g stroke="${c.positivo}" stroke-width="13">${verde}</g></svg>`, { inset: '30px' });
  c.a(t => {
    const m = p(t, .02, .75, E.vai), v = p(t, tE - .15, .55, E.vai), k = p(t, tE - .12, .35, E.vai), b = fim == null ? 0 : p(t, fim, .32, E.antecipa);
    a.style.left = lerp(lerp(150, 600, m), 200, v) + 'px'; a.style.top = lerp(186, 400, m) + 'px'; a.style.width = lerp(1620, 720, m) + 'px'; a.style.height = lerp(760, 520, m) + 'px';
    a.style.transform = `translateY(${-b * 220}px) rotate(${-1.6 * m}deg)`; a.style.opacity = 1 - clamp(b * 1.3); a.style.filter = b > 0 ? `blur(${b * 14}px)` : '';
    box.style.opacity = 1 - k; box.style.transform = `scale(${1 - .15 * k})`;
    dentro.forEach(e => e.style.visibility = k > .15 ? '' : 'hidden');
  });
  c.borrar(.1, .55);
}

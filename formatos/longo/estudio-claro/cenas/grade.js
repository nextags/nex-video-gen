/* Grade de miniaturas com contador. variacao 0 grade com contador acima · 1 tres faixas correndo · 2 mosaico que afasta a camera.
   dados: total, rotulo (aceita *destaque*), midias[] */
TIPOS['grade'] = NEXL.tipo((raiz, c) => {
  const { caixa, p, E, lerp, clamp } = c, d = c.dados, v = c.variacao % 3, M = d.midias || [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];
  const plano = caixa(raiz, 0, 0, 1920, 1080);
  const cont = caixa(raiz, 0, 92, 1920, null, 'forte'); cont.style.cssText += `;text-align:center;font-size:128px;line-height:1.15;color:var(--tx)`;
  const rot = String(d.rotulo || 'ideias').replace(/\*([^*]+)\*/g, '<span class="enfase" style="color:var(--dq);font-size:1.14em">$1</span>');
  cont.innerHTML = `<span style="color:var(--dq);font-variant-numeric:tabular-nums">0</span> ${rot}`;
  c.numero(cont.firstChild, .15, 1.3, 0, d.total || 99); c.entra(cont, .1, { dy: 60, flutua: 0 });
  for (let k = 0; k < 8; k++) c.som(.2 + k * .14, 'tecla', .2); c.som(1.45, 'ding', .25);
  const faz = (pai, x, y, w, h, i, ti) => { const e = c.cartao(pai, x, y, w, h, { h: .6 }); e.style.borderRadius = '18px'; c.midia(e, M[i % M.length], i); c.entra(e, ti, { dy: 140, s: .5, rx: 25, flutua: 0, borra: false }); return e; };
  if (v === 1) { for (let l = 0; l < 3; l++) { const faixa = caixa(plano, 0, 310 + l * 232, 1, 1); for (let i = 0; i < 9; i++) faz(faixa, -700 + i * 404, 0, 380, 214, i + l * 3, .2 + i * .04 + l * .1); c.a(t => faixa.style.transform = `translateX(${(l % 2 ? -1 : 1) * t * 60}px)`); } }
  else { const cols = v === 2 ? 6 : 5, lin = v === 2 ? 5 : 3, w = v === 2 ? 350 : 330, h = w * 9 / 16, g = 26;
    for (let i = 0; i < cols * lin; i++) { const col = i % cols, l = Math.floor(i / cols); faz(plano, 960 - (cols * (w + g) - g) / 2 + col * (w + g), (v === 2 ? 60 : 320) + l * (h + g), w, h, i + l, .2 + (col + l) * .08); }
    if (v === 2) { cont.style.textShadow = '0 6px 40px rgba(0,0,0,.7)'; cont.style.color = '#fff'; cont.style.top = '452px'; c.a(t => { plano.style.transform = `scale(${lerp(1.7, 1, p(t, 0, 2.2, E.vai))})`; plano.style.filter = `brightness(${1 - .58 * p(t, .1, .6)})`; }); }
    else c.a(t => plano.style.transform = `scale(${1 + .04 * clamp(t / c.dur)})`); }
  c.borrar(.2, .7);
});

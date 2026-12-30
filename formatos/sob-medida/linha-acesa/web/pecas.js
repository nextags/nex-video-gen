// Linha Acesa: as pecas. Servem ao sob medida e ao video longo. Cada pedaco do traco guarda a hora em que foi riscado:
// a ponta e brasa, 0,45 s depois e giz, e so a linha da resposta fica acesa. Tudo e funcao do tempo e da semente.
const GIZ = (() => {
  const COR = [236, 230, 218], BRASA = [244, 169, 60], PONTA = [255, 214, 140], FUNDO = [16, 15, 15];
  const pr = (t, ini, dur, curva) => { const p = Math.min(1, Math.max(0, (t - ini) / dur)); return curva ? curva(p) : p; };
  const mix = (a, b, p) => a + (b - a) * p, mistura = (a, b, p) => a.map((v, i) => mix(v, b[i], p));
  const E = { traco: x => x < .5 ? 2 * x * x : 1 - (2 - 2 * x) ** 2 / 2, sai: x => 1 - (1 - x) ** 3, vai: x => x < .5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2,
    pousa: x => { const y = x - 1; return 1 + 2.15 * y ** 3 + 1.15 * y ** 2; } };
  const ruido = (x, s) => { const i = Math.floor(x), f = x - i, h = n => { const v = Math.sin((n + s * 57.3) * 127.1) * 43758.5453; return (v - Math.floor(v)) * 2 - 1; }; return mix(h(i), h(i + 1), f * f * (3 - 2 * f)); };

  const cache = new Map(), caminho = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  function pontos(d) {                                       // o caminho SVG em pontos equidistantes
    if (cache.has(d)) return cache.get(d);
    caminho.setAttribute('d', d);
    const L = caminho.getTotalLength(), n = Math.max(2, Math.round(L / 5)), r = [];
    for (let i = 0; i <= n; i++) { const p = caminho.getPointAtLength(L * i / n); r.push([p.x, p.y]); }
    if (cache.size > 600) cache.clear();
    cache.set(d, r); return r;
  }

  // o: {t, ini, dur, w (espessura), a (brilho 0..1), semente, acesa (0..1), curva}
  function risca(c, d, o) {
    const p = pontos(d), n = p.length - 1, e = o.curva || E.traco, u = pr(o.t, o.ini, o.dur);
    if (u <= 0) return;
    const ate = e(u) * n, s = o.semente || 1, w = o.w || 3.4, A = o.a ?? .92, acesa = o.acesa || 0, passo = 2;
    const hora = k => { let a = 0, b = 1; for (let i = 0; i < 14; i++) { const m = (a + b) / 2; if (e(m) * n < k) a = m; else b = m; } return o.ini + a * o.dur; };
    const em = k => { const i = Math.min(n, k), j = Math.floor(i), P = p[j], Q = p[Math.min(n, j + 1)]; return [mix(P[0], Q[0], i - j) + ruido(i * .11, s) * 1.5, mix(P[1], Q[1], i - j) + ruido(i * .11 + 40, s) * 1.5]; };
    const linha = (a, b, cor, lw) => { c.strokeStyle = `rgb(${cor.map(Math.round).join(',')})`; c.lineWidth = lw; c.beginPath(); c.moveTo(...a); c.lineTo(...b); c.stroke(); };
    c.save(); c.lineCap = 'round';
    c.globalCompositeOperation = 'lighten';                  // guarda o maior valor: as emendas nao somam e o brilho nao vira contas
    for (let k = 0; k < ate; k += passo) {
      const calor = Math.max(acesa, Math.exp(-Math.max(0, o.t - hora(k)) / .16)), a = em(k), b = em(Math.min(ate, k + passo + .4));
      const lw = w * (1 + ruido(k * .13, s + 9) * .16), brilho = Math.min(1, A * (.9 + ruido(k * .16, s + 5) * .1) + calor * .2);
      if (calor > .05) for (const [m, f] of [[8, .07], [5.2, .12], [3.2, .2]]) linha(a, b, [244, 150, 40].map((v, i) => FUNDO[i] + v * f * calor), lw * m);
      linha(a, b, mistura(FUNDO, mistura(COR, calor > .8 ? mistura(BRASA, PONTA, (calor - .8) * 2.2) : BRASA, Math.min(1, calor * 1.15)), brilho), lw);
    }
    c.restore();
  }

  // o quadro escuro, com uma luz morna fraca em (cx, cy) e grao minimo para o escuro nao formar faixas
  function tela(raiz, cx = NEX.W * .59, cy = NEX.H * .59) {
    const novo = () => Object.assign(document.createElement('canvas'), { width: NEX.W, height: NEX.H }), cv = novo(), fundo = novo();
    cv.className = 'la-tela'; raiz.appendChild(cv);
    const f = fundo.getContext('2d'), im = f.createImageData(NEX.W, NEX.H), raio = Math.max(NEX.W, NEX.H) * .55; let z = 1234567;
    for (let i = 0, y = 0; y < NEX.H; y++) for (let x = 0; x < NEX.W; x++, i += 4) {
      z = (z * 1103515245 + 12345) & 0x7fffffff;
      const l = (1 - Math.min(1, Math.hypot(x - cx, y - cy) / raio)) ** 2 * 15 + ((z >> 12) % 1000 / 1000 - .5) * 3.2;
      im.data[i] = 11.5 + l; im.data[i + 1] = 11.2 + l * .92; im.data[i + 2] = 11.5 + l * .8; im.data[i + 3] = 255;
    }
    f.putImageData(im, 0, 0);
    const c = cv.getContext('2d');
    return { c, limpa: () => { c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(fundo, 0, 0); } };
  }

  // partes: [['De onde ', 0.4], ['vem?', 0.8]] -> cada palavra surge no segundo dela. classe: 'la-titulo', 'la-rotulo' ou 'la-rotulo la-resposta'
  function texto(raiz, classe, x, y, partes) {
    const e = NEX.el('div', classe, null, raiz); e.style.left = x + 'px'; e.style.top = y + 'px';
    const s = partes.map(([w, ini]) => [NEX.el('span', null, w, e), ini]);
    return t => s.forEach(([p, ini]) => { p.style.opacity = pr(t, ini, .2); });
  }
  return { risca, tela, texto, pr, mix, ruido, E };
})();

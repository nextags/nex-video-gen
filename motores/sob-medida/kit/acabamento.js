// Acabamento: cor por trecho, brilho no contorno da pessoa, grao, fita que passa por tras e pela frente.
(() => {
  const { E, p, clamp, aoTempo, borrar, som, sorte } = NEX;
  // cor por trecho: [{de, ate, filtro}]  (preto e branco: 'grayscale(1) contrast(1.15)'); fora dos trechos, o.base
  function cor(el, trechos, o = {}) {
    aoTempo(el, tc => { const x = trechos.find(q => tc >= q.de && tc < (q.ate ?? 1e9)); el.style.filter = x ? x.filtro : (o.base || ''); });
  }
  // brilho em volta do recorte: aplique no elemento da pessoa (ou num pai dele)
  function brilho(el, t, o = {}) {
    const c = o.cor ?? '#fff', f = o.filtro ?? '';
    aoTempo(el, tc => {
      const k = p(tc, t, .3, E.ricochete) * (o.ate != null && tc >= o.ate ? 0 : 1);
      if (tc < t || k <= 0) { el.style.filter = f; return; }
      const pulso = 1 + Math.sin((tc - t) * 6) * .18, g = o.grossura ?? 5;
      el.style.filter = `${f} drop-shadow(${g * k}px 0 0 ${c}) drop-shadow(${-g * k}px 0 0 ${c}) drop-shadow(0 ${-g * k}px 0 ${c}) drop-shadow(0 0 ${34 * k * pulso}px ${o.halo ?? c})`;
    });
    som(el, t, 'brilho', o.ganho ?? .35);
  }
  // grao de filme com semente (um azulejo de ruido que muda de lugar a cada quadro)
  function grao(pai, o = {}) {
    const c = document.createElement('canvas'); c.width = c.height = 270;
    const g = c.getContext('2d'), d = g.createImageData(270, 270), r = sorte(o.semente ?? 7);
    for (let i = 0; i < d.data.length; i += 4) { const v = r() * 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; }
    g.putImageData(d, 0, 0);
    const e = NEX.el('div', 'nx-grao', null, pai);
    e.style.backgroundImage = `url(${c.toDataURL()})`; e.style.opacity = o.forca ?? .06;
    aoTempo(e, tc => { const f = Math.floor(tc * 30); e.style.backgroundPosition = `${(f * 97) % 270}px ${(f * 61) % 270}px`; });
    return e;
  }
  // fita que da a volta: metade de tras no elemento `atras`, metade da frente no `frente` (a pessoa fica entre os dois)
  // ou caminho livre: {pontos: [[x, y, z], ...], sai} - entra por uma ponta, corre pelo caminho e sai (z<0 passa atras)
  // o: {cx, cy, rx, ry, inclina, largura, cores: [clara, escura], t, d, giro}
  function fita(atras, frente, o = {}) {
    const NS = 'http://www.w3.org/2000/svg', id = 'fita' + Math.round((o.cx ?? NEX.W / 2) + (o.cy ?? 0) + (o.t ?? 0) * 100);
    const [clara, escura] = o.cores ?? ['#4db2ff', '#0b56d0'];
    const svg = pai => {
      const s = document.createElementNS(NS, 'svg'); s.setAttribute('class', 'nx-fita'); s.setAttribute('viewBox', `0 0 ${NEX.W} ${NEX.H}`);
      s.innerHTML = `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${clara}"/><stop offset=".55" stop-color="${clara}"/><stop offset="1" stop-color="${escura}"/></linearGradient></defs><path fill="url(#${id})"/><path fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="5" stroke-linecap="round"/>`;
      pai.appendChild(s); return s.querySelectorAll('path:not(defs path)');
    };
    const tras = svg(atras), fr = svg(frente);
    const N = 160, t0 = o.t ?? 0, d = o.d ?? .6;
    const curva = u => {                                              // Catmull-Rom pelos pontos
      const P = o.pontos, n = P.length - 1, i = Math.min(n - 1, Math.floor(u * n)), f = u * n - i;
      const [a, b, c, e] = [P[Math.max(0, i - 1)], P[i], P[i + 1], P[Math.min(n, i + 2)]];
      return [0, 1, 2].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * f + (2 * a[j] - 5 * b[j] + 4 * c[j] - e[j]) * f * f + (3 * b[j] - a[j] - 3 * c[j] + e[j]) * f * f * f));
    };
    aoTempo(atras, tc => {
      const k = p(tc, t0, d, E.sai), a0 = (o.a0 ?? Math.PI) + Math.max(0, tc - t0) * (o.giro ?? .25);
      const volta = (o.voltas ?? 1.15) * Math.PI * 2 * k;
      const cauda = o.sai == null ? 0 : p(tc, o.sai, o.dSai ?? .28, E.entra);
      const pt = o.pontos ? u => { const [x, y, z] = curva(cauda + (k - cauda) * u); return { x, y: y + Math.sin(tc * 3 + u * 6) * 9, z }; } : u => { const a = a0 + u * volta; return { x: (o.cx ?? NEX.W / 2) + Math.cos(a) * (o.rx ?? 500), y: (o.cy ?? 1200) + Math.sin(a) * (o.ry ?? 170) + Math.cos(a) * (o.inclina ?? 90) + (u - .5) * (o.sobe ?? 120), z: Math.sin(a) }; };
      const metade = (frenteSim, alvo) => {
        let corpo = '', brilhoD = '', seg = [];
        const fecha = () => {
          if (seg.length > 1) {
            const lado = s => seg.map((q, i) => {
              const a = seg[Math.max(0, i - 1)], b = seg[Math.min(seg.length - 1, i + 1)], n = Math.hypot(b.x - a.x, b.y - a.y) || 1;
              const w = (o.largura ?? 56) * (1 + q.z * .35) / 2 * s * q.ponta;
              return `${(q.x - (b.y - a.y) / n * w).toFixed(1)},${(q.y + (b.x - a.x) / n * w).toFixed(1)}`;
            });
            corpo += 'M' + lado(1).join('L') + 'L' + lado(-1).reverse().join('L') + 'Z';
            brilhoD += 'M' + seg.map(q => `${q.x.toFixed(1)},${(q.y - (o.largura ?? 56) * .2).toFixed(1)}`).join('L');
          }
          seg = [];
        };
        for (let i = 0; i <= N; i++) {
          const u = i / N, q = pt(u); q.ponta = clamp(Math.min(u, 1 - u) * 14 + .2);
          if (k > cauda && (q.z >= -.02) === frenteSim) seg.push(q); else fecha();
        }
        fecha(); alvo[0].setAttribute('d', corpo); alvo[1].setAttribute('d', brilhoD);
      };
      metade(false, tras); metade(true, fr);
    });
    borrar(atras, t0, d * .6); if (o.sai != null) borrar(atras, o.sai, o.dSai ?? .28); som(atras, t0, 'whoosh', o.ganho ?? .5);
  }
  Object.assign(NEX, { cor, brilho, grao, fita });
})();

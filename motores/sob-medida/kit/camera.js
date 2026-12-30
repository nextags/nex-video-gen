// Camera e profundidade: aproximacao com curva, tremida de impacto, paralaxe e empurrao de transicao.
(() => {
  const { E, p, chaves, aoTempo, borrar, som, sorte, lerp } = NEX;
  // tremida: soma de impactos [{t, forca, d}]
  function tremor(impactos, tc) {
    let x = 0, y = 0, r = 0;
    for (const q of impactos) {
      const d = q.d ?? .28; if (tc < q.t || tc > q.t + d) continue;
      const k = Math.pow(1 - (tc - q.t) / d, 2) * (q.forca ?? 18);
      x += Math.sin((tc - q.t) * 97) * k; y += Math.cos((tc - q.t) * 83) * k * .8; r += Math.sin((tc - q.t) * 71) * k / 40;
    }
    return { x, y, r };
  }
  // NEX.camera(raiz, camadas, {chaves: [{t:0, s:1}, {t:1, s:1.1, x:0, y:0}], impactos: [{t, forca}], foco: [540, 700]})
  // camadas: elemento, ou [[elemento, profundidade]]; 0 = parado no fundo, 1 = segue a camera, >1 = mais perto
  function camera(raiz, camadas, o = {}) {
    const lista = (Array.isArray(camadas) ? camadas : [[camadas, 1]]).map(c => (Array.isArray(c) ? c : [c, 1]));
    const foco = o.foco ?? [NEX.W / 2, Math.round(NEX.H * .3646)];
    aoTempo(raiz, tc => {
      const c = chaves(o.chaves ?? [{ t: 0, s: 1 }], tc), q = tremor(o.impactos ?? [], tc);
      for (const [el, z] of lista) {
        el.style.transformOrigin = `${foco[0]}px ${foco[1]}px`;
        el.style.transform = `translate(${((c.x ?? 0) + q.x) * z}px,${((c.y ?? 0) + q.y) * z}px) rotate(${q.r * z}deg) scale(${1 + ((c.s ?? 1) - 1) * z})`;
      }
    });
    for (const q of o.impactos ?? []) { borrar(raiz, q.t, .12); if (q.som !== false) som(raiz, q.t, 'baque', q.ganho ?? .5); }
    (o.chaves ?? []).forEach((k, i, a) => { if (i && k.rapido) borrar(raiz, a[i - 1].t, k.t - a[i - 1].t); });
  }
  // o que sai e empurrado pelo que entra. dir: 'cima' | 'baixo' | 'esquerda' | 'direita'
  function empurrao(raiz, saindo, entrando, t, o = {}) {
    const d = o.d ?? .34, v = { cima: [0, -1], baixo: [0, 1], esquerda: [-1, 0], direita: [1, 0] }[o.dir ?? 'cima'];
    aoTempo(raiz, tc => {
      const k = p(tc, t, d, E.vai), dx = v[0] * NEX.W, dy = v[1] * NEX.H;
      if (saindo) { saindo.style.transform = `translate(${dx * k}px,${dy * k}px)`; saindo.style.visibility = k >= 1 ? 'hidden' : ''; }
      entrando.style.transform = `translate(${dx * (k - 1)}px,${dy * (k - 1)}px)`; entrando.style.visibility = k <= 0 ? 'hidden' : '';
    });
    borrar(raiz, t, d); som(raiz, t, 'whoosh', o.ganho ?? .45);
  }
  Object.assign(NEX, { camera, empurrao, tremor });
})();

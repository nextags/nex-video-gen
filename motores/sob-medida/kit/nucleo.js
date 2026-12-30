// Kit de edicao do motor sob medida. Tudo aqui e funcao do tempo: o mesmo t desenha o mesmo quadro.
// Os tempos sao em segundos DA CENA (como na linha do tempo do GSAP).
(() => {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const E = {
    linear: k => k,
    sai: k => 1 - Math.pow(1 - k, 3),
    forte: k => k >= 1 ? 1 : 1 - Math.pow(2, -10 * k),
    entra: k => k * k * k,
    vai: k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2,
    ricochete: k => 1 + 2.7 * Math.pow(k - 1, 3) + 1.7 * Math.pow(k - 1, 2),
    mola: k => k >= 1 ? 1 : 1 - Math.exp(-6 * k) * Math.cos(11 * k)
  };
  // progresso 0..1 de uma acao que comeca em t0 e dura d
  const p = (t, t0, d = .3, e = E.sai) => (t <= t0 ? 0 : t >= t0 + d ? 1 : e((t - t0) / d));
  // acaso com semente
  const sorte = (semente = 1) => () => ((semente = (semente * 16807) % 2147483647) - 1) / 2147483646;
  const cenaDe = el => el.closest('.cena');
  const inicioDe = el => Number(cenaDe(el)?.dataset.inicio || 0);
  // fn(tCena, tVideo) a cada quadro enquanto a cena de `el` esta no ar
  function aoTempo(el, fn) {
    const c = cenaDe(el);
    NEX.aoQuadro(t => { if (!c || c.classList.contains('ativa')) fn(t - inicioDe(el), t); });
  }
  window.SONS = window.SONS || [];
  window.BORRAO = window.BORRAO || [];
  // efeito sonoro no segundo exato (nomes: nex.py sons)
  function som(el, t, nome, ganho = .5, pan = 0) {
    window.SONS.push({ t: Math.round((inicioDe(el) + t) * 1000) / 1000, som: nome, ganho, pan });
  }
  // marca um intervalo de movimento rapido: so ali o render faz borrao de movimento
  function borrar(el, t, d = .2) { window.BORRAO.push([inicioDe(el) + t, inicioDe(el) + t + d]); }
  // escreve transformacao/opacidade/desfoque de uma vez
  function por(el, { x = 0, y = 0, s = 1, sx = 1, sy = 1, r = 0, o = null, blur = 0 } = {}) {
    el.style.transform = `translate(${x}px,${y}px) rotate(${r}deg) scale(${s * sx},${s * sy})`;
    if (o != null) { el.style.opacity = o; el.style.visibility = o <= 0.001 ? 'hidden' : ''; }
    el.style.filter = blur > .3 ? `blur(${blur}px)` : '';
  }
  // interpola chaves [{t, ...numeros, e}] no instante t
  function chaves(lista, t) {
    let i = 0; while (i < lista.length - 1 && t >= lista[i + 1].t) i++;
    const a = lista[i], b = lista[i + 1];
    if (!b || t <= a.t) return a;
    const k = (b.e || E.vai)((t - a.t) / (b.t - a.t)), o = {};
    for (const n in b) if (typeof b[n] === 'number' && n !== 't') o[n] = lerp(a[n] ?? b[n], b[n], k);
    return o;
  }
  // entrada/saida generica: chega de (dx, dy, escala) com borrao; sai do mesmo jeito (nada so com fade, nada some de repente)
  function mover(el, t, { entra = 0, sai = null, dx = 0, dy = 80, de = 1, giro = 0, d = .32, dSai = .22, e = E.ricochete, sxDy = null, sons = null, ganho = .4, flutua = 0, fase = 0 } = {}) {
    const desenha = tc => {
      const a = p(tc, entra, d, e), b = sai == null ? 0 : p(tc, sai, dSai, E.entra);
      const fx = sai == null ? 0 : b;
      por(el, { x: (1 - a) * dx - fx * dx * .8, y: (1 - a) * dy - fx * (sxDy ?? dy) * 1.4 + (flutua ? Math.sin((tc + fase) * 3.1) * flutua : 0),
        s: lerp(de, 1, a) * lerp(1, de < 1 ? de : 1.15, b), r: (1 - a) * giro,
        o: tc < entra || b >= 1 ? 0 : clamp((tc - entra) / .06) * (1 - clamp((b - .6) / .4)),
        blur: (1 - p(tc, entra, d * .7)) * Math.min(14, (Math.abs(dx) + Math.abs(dy)) / 14) + b * 10 });
    };
    aoTempo(el, desenha);
    borrar(el, entra, d * .7); if (sai != null) borrar(el, sai, dSai);
    if (sons) som(el, entra, sons, ganho);
  }
  Object.assign(NEX, { E, p, clamp, lerp, sorte, aoTempo, inicioDe, som, borrar, por, chaves, mover });
})();

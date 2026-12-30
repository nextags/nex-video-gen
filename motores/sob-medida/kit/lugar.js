// A pessoa gravada dentro da sala, em camadas:  nex.py pessoa cenario <projeto> --camadas
// const sala = NEX.naSala(raiz, {camera: [{t: 0, plano: 'medio'}, {t: 4, plano: 'perto'}]});
// tres lugares para a edicao, na ordem da profundidade: sala.parede (atras dela, colado na parede), sala.atras (no ar, atras dela),
// sala.frente (na frente do corpo). As coordenadas sao as do quadro no primeiro enquadramento; a camera move tudo junto.
(() => {
  const { E, p, lerp, clamp, aoTempo } = NEX;
  const FUNDO = { sala: .35, atras: .7, frente: 1 }, SOBRA = 1.07;               // quanto cada camada acompanha a camera
  const avisos = window.NEX_AVISOS = window.NEX_AVISOS || [], salas = [];
  const avisar = (t, msg) => avisos.push([Math.round(t * 1000) / 1000, msg]);

  // o estilo vem junto: um estudio aberto antes desta peca tem um kit.css antigo
  document.head.appendChild(document.createElement('style')).textContent = `
    .nx-lugar { position: absolute; left: 0; top: 0; width: 100vw; height: 100vh; transform-origin: 0 0; }
    .nx-sala > img { position: absolute; left: -3.5%; top: -3.5%; width: 107%; height: 107%; }
    .nx-corpo .nx-quadro { object-fit: fill; }
    .nx-frente * { pointer-events: auto !important; }
    .nx-parede-palavra { position: absolute; line-height: 1.25; white-space: nowrap; color: transparent; -webkit-background-clip: text; background-clip: text; }`;
  const proporcao = () => ['9:16', '16:9', '1:1', '4:5'].find(n => { const [a, b] = n.split(':'); return Math.abs(a / b - NEX.W / NEX.H) < .01; });

  function naSala(raiz, o = {}) {
    const id = o.id ?? 'pessoa', m = (window.MIDIA || {})[id], c = m && m.camadas, W = NEX.W, H = NEX.H;
    if (!c) throw new Error(`midia "${id}" sem camadas: rode  nex.py pessoa cenario <projeto> --camadas`);
    if (Math.abs(c.quadro[0] / c.quadro[1] - W / H) > .01) throw new Error(`as camadas foram feitas para ${c.quadro.join('x')} e o quadro e ${W}x${H}: rode de novo  nex.py pessoa cenario <projeto> --camadas --formato ${proporcao() ?? '(o do projeto)'}`);
    const px = W / c.quadro[0], inicio = NEX.inicioDe(NEX.el('i', '', null, raiz)), camada = (cls, pai = raiz) => NEX.el('div', 'nx-lugar ' + cls, null, pai);
    const sala = camada('nx-sala'), fundos = Array.from({ length: c.sala }, (_, i) => { const f = NEX.el('img', '', null, sala); f.src = `midia/${id}/sala/${String(i + 1).padStart(5, '0')}.jpg`; return f; });
    const parede = camada('nx-parede', sala), atras = camada('nx-atras'), corpo = camada('nx-corpo');
    NEX.pessoa(corpo, id, { x: 0, y: 0, w: m.w, h: m.h, corte: o.corte ?? inicio, som: false });
    const frente = camada('nx-frente');
    const cx = (c.rosto[0] + c.rosto[2] / 2) * m.w, cy = (c.olho ?? c.rosto[1] + c.rosto[3] * .25) * m.h;

    // para onde a cabeca foi, bem alisado (1 s para cada lado): a camera acompanha devagar, sem tremer com ela
    const centro = (m.caixas ?? []).map(q => q.rosto ? q.rosto[0] + q.rosto[2] / 2 : null), foi = [];
    for (let i = 0; i < centro.length; i++) {
      let soma = 0, peso = 0;
      for (let j = Math.max(0, i - 45); j <= Math.min(centro.length - 1, i + 45); j++) if (centro[j] != null) { const v = Math.exp(-(((j - i) / 26) ** 2)); soma += v * centro[j]; peso += v; }
      foi.push(peso ? soma / peso * m.w - cx : 0);
    }
    const quadro = tc => clamp(Math.floor((tc + (o.corte ?? inicio)) * m.fps + 1e-4), 0, m.n - 1);
    // um enquadramento: escala, e onde os olhos caem no quadro. lado -1..1 abre espaco do outro lado
    function plano(nome, lado = 0) {
      const q = c.planos[nome]; if (!q) throw new Error(`plano "${nome}" nao existe: use aberto, medio ou perto`);
      const k = q[0] * px; let x = q[1] * px + lado * W * .16;
      if (c.encosta[1]) x = Math.max(x, W - m.w * k); if (c.encosta[0]) x = Math.min(x, 0);
      return { k, x: cx * k + x, y: cy * k + q[2] * px };
    }
    let chaves = [];
    // camera([{t, plano: 'aberto'|'medio'|'perto', lado, d}]): vai para o plano a partir de t, em d segundos (0 = corte seco)
    let altura = () => {};
    function camera(lista) { chaves = lista.map(q => ({ t: 0, d: .9, ...q, em: plano(q.plano ?? 'medio', q.lado) })).sort((a, b) => a.t - b.t); altura(); }
    camera(o.camera ?? [{ t: 0, plano: 'medio' }]);
    const base = { ...chaves[0].em };
    function ver(tc) {
      let a = chaves[0].em;
      for (const q of chaves.slice(1)) if (tc >= q.t) {
        const v = q.d > 0 ? p(tc, q.t, q.d, E.vai) : 1;
        a = { k: Math.exp(lerp(Math.log(a.k), Math.log(q.em.k), v)), x: lerp(a.x, q.em.x, v), y: lerp(a.y, q.em.y, v) };
      }
      const r = o.respira ?? 1, k = a.k * (1 + .007 * r * (1 - Math.cos(tc * .62)));                      // respira: chega 1,4% mais perto e volta, em 10 s
      let x = a.x + Math.sin(tc * .47) * W * .003 * r - (foi[quadro(tc)] ?? 0) * k * (o.segue ?? .8);
      if (c.encosta[1]) x = Math.max(x, W - (m.w - cx) * k); if (c.encosta[0]) x = Math.min(x, cx * k);      // o corte lateral da filmagem nao aparece
      return { k, x, y: Math.max(a.y, H + 2 - (m.h - cy) * k) };                                         // o corpo sempre sai pelo pe do quadro
    }
    // onde um ponto do quadro de base vai parar, numa camada de profundidade f
    function em(v, f) { const s = 1 + (v.k / base.k - 1) * f; return { s, x: base.x + (v.x - base.x) * f - base.x * s, y: base.y + (v.y - base.y) * f - base.y * s }; }
    const por = (el, q) => { el.style.transform = `translate(${q.x}px,${q.y}px) scale(${q.s})`; };
    let agora = ver(0);
    aoTempo(raiz, (tc, t) => {
      agora = ver(tc);
      por(corpo, { s: agora.k, x: agora.x - cx * agora.k, y: agora.y - cy * agora.k });
      const q = em(agora, FUNDO.sala), ov = (SOBRA - 1) / 2;
      q.s = Math.max(q.s, 1 / SOBRA);
      q.x = clamp(q.x, W - W * (1 + ov) * q.s, W * ov * q.s); q.y = clamp(q.y, H - H * (1 + ov) * q.s, H * ov * q.s);        // a sala sempre cobre o quadro
      por(sala, q); por(atras, em(agora, FUNDO.atras)); por(frente, em(agora, FUNDO.frente));
      const n = Math.floor(t * 30 + 1e-4) % fundos.length; fundos.forEach((f, i) => { f.style.opacity = i === n ? 1 : 0; });
    });
    // caixas do quadro atual, em px da tela: {rosto: [x, y, w, h], maos: [...]}. Com `naBase`, nas coordenadas das camadas
    function onde(tc, naBase = false) {
      const v = naBase ? base : ver(tc), q = m.caixas?.[quadro(tc)] ?? {};
      const leva = b => b && [(b[0] * m.w - cx) * v.k + v.x, (b[1] * m.h - cy) * v.k + v.y, b[2] * m.w * v.k, b[3] * m.h * v.k];
      return { rosto: leva(q.rosto ?? c.rosto), maos: (q.maos ?? []).map(leva) };
    }
    // quanto a parede e clara ali (0..1)
    function claro(x, y) {
      const g = c.parede, u = clamp((x / W - .5) / SOBRA + .5) * (g[0].length - 1), l = g[Math.round(clamp((y / H - .5) / SOBRA + .5) * (g.length - 1))];
      return lerp(l[Math.floor(u)], l[Math.min(l.length - 1, Math.floor(u) + 1)], u % 1);
    }
    // a cor da letra em cada ponto: a luz da parede ali, clara o bastante para ler
    function luz(x, y) {
      const v = clamp(claro(x, y) * 1.15 + .46, .5, .97);
      return `rgb(${[255, 239, 216].map(q => Math.round(q * v)).join(',')})`;
    }
    // uma palavra na parede, com a cabeca passando na frente. o: {t, sai, x, y, tam, largura, desfoque, css}
    function palavra(texto, o = {}) {
      const t = o.t ?? 0, el = NEX.el('div', 'nx-parede-palavra', null, parede); el.textContent = texto;
      el.style.cssText = `font-weight:700;font-family:Poppins,sans-serif;${o.css ?? ''}`;
      const alto = o.tam ?? H * .045 / .55;                                                              // a letra minuscula com 4,5% da altura do quadro
      NEX.ajustar(el, o.largura ?? W * .86, alto); const tam = parseFloat(el.style.fontSize);
      const topo = ((c.topo ?? c.rosto[1] - c.rosto[3] * .45) * m.h - cy) * base.k + base.y;                // o alto do cabelo, no quadro de base
      const x = o.x ?? W / 2, y = o.y ?? Math.max(topo - tam * .30, H * (W < H ? .13 : .1)), larg = el.offsetWidth || W * .8;
      const pontos = Array.from({ length: 9 }, (_, i) => luz(x - larg / 2 + larg * i / 8, y));
      Object.assign(el.style, { left: x + 'px', top: y + 'px', backgroundImage: `linear-gradient(90deg,${pontos.join(',')})` });
      if (!o.css && pontos.some((_, i) => claro(x - larg / 2 + larg * i / 8, y) > .5)) avisar(inicio + t, `a palavra "${texto}" cai na parte mais clara da parede e nao se le: mude x ou y`);
      const nitido = tam * .014 * (o.desfoque ?? 1), sai = o.sai ?? Infinity;
      if (sai - t < 1.5) avisar(inicio + t, `a palavra "${texto}" fica parada menos de 1 s: nao da para ler`);
      aoTempo(raiz, tc => {
        const a = p(tc, t, .5, E.sai), b = p(tc, sai, .3, E.entra);
        el.style.visibility = tc < t || b >= 1 ? 'hidden' : '';
        el.style.opacity = clamp(a * 1.6) * (1 - b);
        el.style.transform = `translate(-50%,-50%) translateY(${(1 - a) * tam * .28 - b * tam * .16}px)`;
        el.style.filter = `blur(${nitido + (1 - a) * tam * .09 + b * tam * .07}px)`;
      });
      palavras.push(el);
      return el;
    }
    const palavras = [], s = { palavras, raiz, sala, parede, atras, corpo, frente, camera, palavra, onde, plano: nome => ({ ...plano(nome) }), m, inicio };
    // a legenda fica no peito, numa altura so do comeco ao fim: abaixo do queixo mesmo no quadro em que a cabeca mais desce
    altura = () => {
      const queixo = Math.max(...chaves.map(q => ((c.rosto[1] + c.rosto[3]) * m.h - cy) * q.em.k + q.em.y));
      const fim = Number(raiz.closest('.cena')?.dataset.fim) || inicio + m.n / m.fps; let baixo = queixo;
      for (let i = 0; i < (fim - inicio) * m.fps; i++) { const r = onde(i / m.fps).rosto; baixo = Math.max(baixo, r[1] + r[3]); }
      const caixa = document.getElementById('legenda'), meia = (caixa && parseFloat(getComputedStyle(caixa).lineHeight) / 2) || H * .018;
      s.legenda = Math.min(Math.max(clamp(queixo + H * .075, H * .6, H * .775), baixo + meia + H * .012), H * .84 - meia);
      if (W < H) document.documentElement.style.setProperty('--legenda-y', Math.max(...salas.map(q => q.legenda)) + 'px');
    };
    salas.push(s); altura();
    return s;
  }

  // ------------------------------------------------------------------ trava do rosto e do pe, em cada quadro desenhado
  const ponto = document.createElement('canvas'); ponto.width = ponto.height = 1;
  const g = ponto.getContext('2d', { willReadFrequently: true });
  function alfa(el, x, y) {
    const r = el.getBoundingClientRect(), l = el.naturalWidth || el.width, a = el.naturalHeight || el.height;
    if (!r.width || !l) return 0;
    g.clearRect(0, 0, 1, 1);
    try { g.drawImage(el, (x - r.left) / r.width * l, (y - r.top) / r.height * a, 1, 1, 0, 0, 1, 1); return g.getImageData(0, 0, 1, 1).data[3] / 255; } catch { return 1; }
  }
  function pinta(el, x, y, ate) {
    let o = 1; for (let e = el; e && e !== ate; e = e.parentElement) o *= Number(getComputedStyle(e).opacity);
    if (o < .15) return false;
    if (/^(img|canvas|video)$/i.test(el.tagName)) return alfa(el, x, y) * o > .25;
    if (el instanceof SVGElement) return el.tagName.toLowerCase() !== 'svg';
    const s = getComputedStyle(el), cor = s.backgroundColor.match(/[\d.]+/g) || [];
    return s.backgroundImage !== 'none' || (cor.length === 4 ? Number(cor[3]) : 1) > .15 || [...el.childNodes].some(n => n.nodeType === 3 && n.data.trim());
  }
  function conferir() {
    for (const s of salas) {
      const cena = s.raiz.closest('.cena'); if (!cena?.classList.contains('ativa') || window.NEX_T == null) continue;
      const t = window.NEX_T, img = s.corpo.querySelector('img'), r = s.onde(t - s.inicio).rosto;
      // o que esta por cima dela neste ponto, seja da camada da frente ou solto na cena
      const cobre = (x, y) => { for (const el of document.elementsFromPoint(x, y)) { if (s.corpo.contains(el)) return null; if (el !== s.raiz && !s.sala.contains(el) && !s.atras.contains(el) && s.raiz.contains(el) && pinta(el, x, y, s.raiz)) return el; } return null; };
      let n = 0, sobre = 0; const sabe = !s.m.camadas.sem_rosto;                    // sem rosto achado, a caixa e um palpite: nao da para vigiar
      for (let i = -3; sabe && i <= 3; i++) for (let j = -4; j <= 4; j++) if (Math.hypot(i / 3.4, j / 4.4) <= 1) {
        const x = r[0] + r[2] * (.5 + i / 3 * .42), y = r[1] + r[3] * (.46 + j / 4 * .50);
        if (x > 0 && y > 0 && x < NEX.W && y < NEX.H) { n++; if (cobre(x, y)) sobre++; }
      }
      if (sobre > n * .03) avisar(t, 'algo da frente cobre o rosto');
      const leg = sabe && [...document.querySelectorAll('#legenda span')].map(e => e.getBoundingClientRect()).find(b => b.top < r[1] + r[3] * .97 && b.bottom > r[1] && b.right > r[0] + r[2] * .1 && b.left < r[0] + r[2] * .9);
      if (leg) avisar(t, 'a legenda cobre o rosto');
      for (const el of s.palavras) if (el.style.visibility !== 'hidden' && Number(el.style.opacity) > .95) {
        const b = el.getBoundingClientRect(); let some = 0;
        for (let i = 0; i < 12; i++) for (let j = 0; j < 3; j++) some += alfa(img, b.left + b.width * (i + .5) / 12, b.top + b.height * (.36 + j * .15)) > .5;
        if (some > 16) avisar(t, `a cabeca esconde a palavra "${el.textContent}": use o plano aberto enquanto ela esta na parede, ou mude x e y`);
      }
      const c = s.corpo.querySelector('.nx-midia').getBoundingClientRect(), meio = r[0] + r[2] / 2, pe = [-.3, 0, .3].map(v => clamp(meio + v * r[2], 2, NEX.W - 2));
      if (pe.filter(x => c.bottom < NEX.H - 1 || alfa(img, x, NEX.H - 2) < .5).some(x => !cobre(x, NEX.H - 2))) avisar(t, 'sobra vazio no pe do quadro: o corpo acaba antes da borda');
    }
  }
  // para o render medir se a palavra da parede se le neste quadro: quais estao na tela, e como ficam escondidas ou marcadas
  window.NEX_NA_PAREDE = (i, modo) => {
    const todas = salas.filter(s => s.raiz.closest('.cena')?.classList.contains('ativa')).flatMap(s => s.palavras);
    if (i == null) return todas.map((el, n) => { const b = el.getBoundingClientRect(); return { i: n, texto: el.textContent, ve: el.style.visibility !== 'hidden' && Number(el.style.opacity) > .95, caixa: [b.left, b.top, b.width, b.height] }; }).filter(q => q.ve);
    const el = todas[i]; if (modo) el.nexAntes ??= el.style.cssText; else { el.style.cssText = el.nexAntes; el.nexAntes = undefined; return; }
    if (modo === 'some') el.style.setProperty('opacity', '0', 'important');
    else { el.style.cssText = el.nexAntes; for (const [k, v] of [['background', 'none'], ['color', '#f0f'], ['-webkit-text-fill-color', '#f0f']]) el.style.setProperty(k, v, 'important'); }
  };
  const espera = window.NEX_ESPERA;
  window.NEX_ESPERA = async () => { await espera?.(); if (salas.length) { await Promise.all([...document.querySelectorAll('.cena.ativa img')].map(i => i.complete ? null : i.decode().catch(() => null))); conferir(); } };
  NEX.aoQuadro(t => { window.NEX_T = t; });
  Object.assign(NEX, { naSala, avisar });
})();

// Formato "edicao-ao-vivo": mesa de edicao com o video cru, o editado, linha do tempo e quatro cursores.
// Cada mudanca no video editado e feita por um cursor que chega antes, clica, e muda no quadro do clique.
(() => {
  const D = window.DADOS;
  NEX.opcoes({ legenda: false });
  const C = {};
  for (const [k, [p, s]] of Object.entries(D.cliques)) C[k] = Math.round((p ? NEX.quando(p, 1, s) : s) * 30) / 30;
  const CORES = { corte: '#ffd23f', texto: '#4fd8ff', cor: '#ff6f91', efeito: '#b79bff' };
  const ICONES = {
    corte: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M8 8l12 10M8 16L20 6"/>',
    texto: '<path d="M4 7V4h16v3M12 4v16M9 20h6"/>',
    cor: '<path d="M12 3s7 7.5 7 12a7 7 0 0 1-14 0c0-4.5 7-12 7-12z"/>',
    efeito: '<path d="M12 3l2.4 6.6L21 12l-6.6 2.4L12 21l-2.4-6.6L3 12l6.6-2.4z"/>'
  };

  NEX.cena('mesa', 0, D.dur, raiz => {
    const mesa = NEX.el('div', 'mesa', null, raiz);
    NEX.el('div', 'pontos', null, mesa);
    const brilhoFundo = NEX.el('div', 'brilho-fundo', null, mesa);

    // titulo
    const t1 = NEX.texto(mesa, D.titulo[0], { t: -.5, passo: .07, de: 110, classe: 'titulo l1' });
    const t2 = NEX.texto(mesa, D.titulo[1], { t: -.42, passo: .09, de: 110, classe: 'titulo l2' });
    for (const e of [t1, t2]) { NEX.ajustar(e, 900, 118); e.style.width = ''; }
    NEX.texto(mesa, D.subtitulo, { t: .22, passo: .07, de: 40, classe: 'sub', som: 'swish', ganho: .2 });
    NEX.som(raiz, 0, 'whoosh', .5);

    // video cru
    const cru = NEX.cartao(mesa, { x: 24, y: 524, w: 192, h: 340, classe: 'cru' });
    NEX.video(cru, D.video, { w: 188, h: 335 });
    NEX.el('span', 'etiqueta', D.rotulos.cru, cru);
    NEX.mover(cru, 0, { entra: -.26, dx: -360, dy: 0, d: .4 });

    // video editado: a janela (68% da largura, 48% da altura)
    const J = { x: 236, y: 524, w: 734, h: 922 };
    const janela = NEX.cartao(mesa, { ...J, classe: 'editado' });
    NEX.mover(janela, 0, { entra: -.3, dy: 500, d: .45, de: .9 });
    const dentro = NEX.el('div', 'dentro', null, janela);
    const Q = D.quadro, geo = { x: Q.x, y: Q.y, w: Q.w };
    const zBg = NEX.el('div', 'z', null, dentro), fundoCor = NEX.el('div', 'fundo-cor', '<i></i>', dentro),
      atras = NEX.el('div', 'z', null, dentro), zGente = NEX.el('div', 'z', null, dentro), frente = NEX.el('div', 'z', null, dentro);
    NEX.video(zBg, D.video, { ...geo, estende: true });
    const gente = NEX.el('div', 'z', null, zGente);
    NEX.pessoa(gente, D.video, geo);

    NEX.aoTempo(raiz, t => {
      const perto = t >= C.corte && t < C.volta;
      // corte seco no quadro do clique; dentro do plano a camera continua viva
      const s = perto ? Q.zoom + (t - C.corte) * .018 : 1 + t * .012 + (t >= C.volta ? (t - C.volta) * .06 : 0);
      for (const z of [zBg, zGente]) { z.style.transformOrigin = `${Q.foco[0]}px ${Q.foco[1]}px`; z.style.transform = `scale(${s})`; }
      fundoCor.style.visibility = t >= C.cor ? 'visible' : 'hidden';
      fundoCor.firstChild.style.transform = `rotate(${t * 14}deg)`;
    });
    NEX.brilho(gente, C.efeito, { cor: '#fff27a', halo: '#ffb800', grossura: 5 });

    // palavras atras da pessoa (cada uma sai quando a proxima entra)
    const trocas = [[C.texto1, C.texto2], [C.texto2, C.texto3], [C.texto3, C.texto4], [C.texto4, null]];
    const alt = [[58, 1.15, 690], [30, 1.2, 690], [70, 1.6, 700], [46, 1.35, 696]];
    D.palavras.forEach((pal, i) => {
      const [de, ate] = trocas[i], [y, alto, larg] = alt[i];
      NEX.gigante(atras, pal, { t: de, passo: .018, d: .26, de: 150, sai: ate == null ? null : ate - .12, largura: larg, max: 300, cx: 361, y, alto, classe: 'palavra-atras p' + i + (i === 3 ? ' nx-volume' : '') });
      NEX.som(raiz, de, 'pop', .5);
    });

    // legenda do que ela diz: so enquanto nao ha palavra gigante no ar (nunca as duas juntas)
    const W = window.WORDS || []; let n = 0;
    D.legendas.forEach(frase => {
      const k = frase.split(' ').length, tempos = W.slice(n, n + k).map(w => w.s), prox = W[n + k];
      n += k;
      if (tempos.length !== k || tempos[0] >= C.texto1 - .02) return;
      NEX.texto(frente, frase, { tempos, d: .22, de: 40, sai: Math.min(prox ? prox.s - .2 : 9, C.texto1 - .2), classe: 'legenda' });
    });
    // moldura de corte: aparece antes, o cursor CORTE clica no canto e o enquadramento muda
    const moldura = NEX.el('div', 'moldura', '<i></i><i></i><i></i><i></i>', frente);
    NEX.aoTempo(moldura, t => {
      const q = [C.corte, C.volta].find(c => t > c - .42 && t < c + .16);
      moldura.style.visibility = q == null ? 'hidden' : '';
      if (q != null) moldura.style.transform = `scale(${1.18 - .18 * NEX.p(t, q - .42, .28, NEX.E.ricochete) + .25 * NEX.p(t, q, .16, NEX.E.entra)})`;
    });

    // clarao e borda na cor de quem clicou
    const clarao = NEX.el('div', 'clarao', null, dentro);
    const todos = [[C.corte, 'corte'], [C.texto1, 'texto'], [C.texto2, 'texto'], [C.cor, 'cor'], [C.texto3, 'texto'], [C.efeito, 'efeito'], [C.texto4, 'texto'], [C.volta, 'corte']];
    NEX.aoTempo(janela, t => {
      const u = todos.filter(c => t >= c[0]).pop(), dt = u ? t - u[0] : 9;
      clarao.style.opacity = dt < .1 && (u[1] === 'corte' || u[1] === 'cor') ? .28 * (1 - dt / .1) : 0;
      janela.style.borderColor = u && dt < .5 ? CORES[u[1]] : '#f3ead9';
    });
    // faixa de audio no pe (decorativa): as barras da voz acendem conforme a agulha passa
    const onda = NEX.el('div', 'onda', null, mesa), rnd = NEX.sorte(11);
    const barras = Array.from({ length: 40 }, (_, i) => {
      const t = i / 40 * D.dur, fala = (window.WORDS || []).some(w => t >= w.s && t < w.e - .03);
      const b = NEX.el('i', null, null, onda); b.style.height = (fala ? 34 + rnd() * 70 : 10 + rnd() * 12) + 'px'; return b;
    });
    NEX.aoTempo(onda, t => barras.forEach((b, i) => {
      const bt = i / 40 * D.dur, perto = Math.max(0, 1 - Math.abs(t - bt) * 7);
      b.style.background = bt <= t ? '#ffd23f' : 'rgba(243,234,217,.28)';
      b.style.transform = `scaleY(${NEX.p(t, -.1 + i * .008, .3, NEX.E.ricochete) * (1 + perto * .6)})`;
    }));

    // ferramentas
    const onde = { corte: [24, 878], texto: [24, 1022], cor: [24, 1166], efeito: [24, 1310] };
    const cliques = { corte: [C.corte, C.volta], texto: [C.texto1, C.texto2, C.texto3, C.texto4], cor: [C.cor], efeito: [C.efeito] };
    Object.keys(onde).forEach((k, i) => {
      const b = NEX.botao(mesa, `<svg viewBox="0 0 24 24">${ICONES[k]}</svg><span>${k.toUpperCase()}</span>`, { x: onde[k][0], y: onde[k][1], w: 192, h: 134, classe: 'ferramenta' });
      b.style.setProperty('--c', CORES[k]);
      NEX.aoTempo(b, t => {
        const a = NEX.p(t, -.2 + i * .06, .34, NEX.E.ricochete), c = cliques[k].filter(x => t >= x).pop();
        const u = c == null ? 1 : NEX.p(t, c, .28, NEX.E.linear);
        b.style.transform = `translateY(${(1 - a) * 420}px) scale(${1 - Math.sin(u * Math.PI) * .13})`;
        b.classList.toggle('ligado', c != null && t - c < .4);
      });
    });

    // linha do tempo (sem rotulos: a cor de cada faixa e a do cursor); a agulha chega ao fim antes do fecho
    const F = C.volta + .16;                                            // comeco do fecho
    const lt = NEX.linhaDoTempo(mesa, { x: 236, y: 1458, w: 734, h: 102, dur: F, rotulos: 10,
      trilhas: ['corte', 'texto', 'cor', 'efeito'].map(k => ({ nome: '', cor: CORES[k] })),
      blocos: [{ trilha: 0, de: C.corte, ate: C.volta - .04 }, { trilha: 0, de: C.volta, ate: F },
        { trilha: 1, de: C.texto1, ate: C.texto2 - .04 }, { trilha: 1, de: C.texto2, ate: C.texto3 - .04 }, { trilha: 1, de: C.texto3, ate: C.texto4 - .04 }, { trilha: 1, de: C.texto4, ate: F },
        { trilha: 2, de: C.cor, ate: F }, { trilha: 3, de: C.efeito, ate: F }] });
    NEX.mover(lt, 0, { entra: .05, dy: 300, d: .42 });

    // fecho: a tela editada cresce ate quase encher o quadro, o resto e empurrado para fora,
    // os quatro cursores se juntam e carimbam "pronto"
    const G = F + .2;                                                   // segundo do carimbo
    NEX.aoTempo(janela, t => {
      const k = NEX.p(t, F, .26, NEX.E.vai);
      if (k <= 0) return;
      const s = 1 + .38 * k + NEX.p(t, G, 1, NEX.E.linear) * .03;
      janela.style.transform = `translate(${(540 - J.x - J.w / 2) * k}px,${(866 - J.y - J.h / 2) * k}px) scale(${s})`;
      for (const [el, x, y] of [[t1, 0, -560], [t2, 0, -700], [mesa.querySelector('.sub'), 0, -720], [cru, -420, 0], [lt, 0, 520], [onda, 0, 420]])
        el.style.translate = `${x * k}px ${y * k}px`;
      mesa.querySelectorAll('.ferramenta').forEach(b => { b.style.translate = `${-420 * k}px 0`; });
    });
    NEX.borrar(raiz, F, .26); NEX.som(raiz, F, 'whoosh', .55);
    const carimbo = NEX.el('div', 'pronto', D.rotulos.pronto, mesa);
    NEX.aoTempo(carimbo, t => {
      const k = NEX.p(t, G - .1, .1, NEX.E.entra);
      NEX.por(carimbo, { s: 2.6 - 1.6 * k + Math.sin(NEX.p(t, G, .24, NEX.E.linear) * Math.PI) * .09, r: -7, o: t < G - .1 ? 0 : 1 });
    });
    NEX.borrar(raiz, G - .1, .12); NEX.som(raiz, G, 'baque', .6); NEX.som(raiz, G + .04, 'sucesso', .45);

    // cursores: cada um descansa no seu canto; so o que age vai ate a coisa que muda dentro do video,
    // clica em cima dela (o botao da ferramenta acende junto) e volta
    const CANTO = { corte: { x: 34, y: 262 }, texto: { x: 1040, y: 262 }, cor: { x: 58, y: 1636 }, efeito: { x: 880, y: 1636 } };
    const ALVO = { corte: { x: 336, y: 1216 }, texto: { x: 918, y: 838 }, cor: { x: 272, y: 934 }, efeito: { x: 868, y: 1262 } };
    const FIM_ = { corte: { x: 300, y: 1300 }, texto: { x: 784, y: 1300 }, cor: { x: 300, y: 1432 }, efeito: { x: 784, y: 1432 } };
    const ir = (t, p, extra) => ({ t, ...p, ...extra });
    const rota = (k, cliques, espera) => {
      const r = [ir(0, CANTO[k])];
      cliques.forEach((c, i) => {
        const prox = cliques[i + 1];
        r.push(ir(c - .1, ALVO[k], { viagem: Math.min(.4, c - .1 - r.at(-1).t) }), ir(c, ALVO[k], { clique: true }));
        const volta = prox != null && prox - c < 1.1 ? espera : CANTO[k];
        r.push(ir(c + .08, ALVO[k]), ir(Math.min(c + .42, prox != null ? prox - .26 : 99), volta, { viagem: .26 }));
      });
      r.push(ir(G - .34, r.at(-1)), ir(G - .04, FIM_[k], { viagem: .3 }), ir(G, FIM_[k], { clique: true, ganho: .3 }), ir(D.dur, FIM_[k]));
      return r;
    };
    const esq = { corte: true, texto: true, cor: true };
    const PERTO = { corte: CANTO.corte, texto: { x: 1062, y: 416 }, cor: CANTO.cor, efeito: CANTO.efeito };
    for (const [k, c] of Object.entries({ corte: [C.corte, C.volta], texto: [C.texto1, C.texto2, C.texto3, C.texto4], cor: [C.cor], efeito: [C.efeito] })) {
      const cur = NEX.cursor(mesa, k.toUpperCase(), CORES[k], rota(k, c, PERTO[k]), { lado: k === 'texto' ? 'esquerda' : null });
      // a etiqueta troca de lado no fecho (as da esquerda apontam para fora do carimbo)
      NEX.aoTempo(cur, t => cur.classList.toggle('nx-esquerda', t >= G - .34 ? k === 'corte' || k === 'cor' : k === 'texto'));
    }

    NEX.aoTempo(brilhoFundo, t => {
      const u = todos.filter(c => t >= c[0]).pop();
      brilhoFundo.style.background = `radial-gradient(circle at 60% 52%, ${u ? CORES[u[1]] : '#2fbfa0'}66, transparent 62%)`;
    });
    NEX.camera(raiz, mesa, { foco: [540, 960], chaves: [{ t: 0, s: 1.0 }, { t: D.dur, s: 1.022, e: NEX.E.linear }],
      impactos: [{ t: C.corte, forca: 9, d: .18, som: false }, { t: C.cor, forca: 14, ganho: .4 }, { t: C.texto4, forca: 12, ganho: .45 }] });
    NEX.grao(raiz, { forca: .06 });
  });
})();

// Formato "palavra-atras": palavra gigante atras da pessoa, icones em profundidade, virada em preto e branco
// com fita, e fechamento com volume, contorno e notificacao. Uma cena so, tudo em funcao do tempo.
(() => {
  const D = window.DADOS;
  NEX.opcoes({ legenda: false });
  const g = n => NEX.quando(D.gatilhos[n][0], 1, D.gatilhos[n][1]);
  const T2 = g('dois'), TV = g('viragem'), TF = g('fim'), TA = g('aviso');
  const GENERICOS = [
    '<path d="M4 5h16v11H10l-5 4v-4H4z"/>', '<circle cx="11" cy="11" r="7"/><path d="M16 16l5 5"/>',
    '<rect x="3" y="3" width="18" height="18" rx="6"/><circle cx="12" cy="12" r="4"/>', '<path d="M3 17l6-7 4 4 8-9M15 5h6v6"/>'
  ].map(p => `<svg viewBox="0 0 24 24" fill="none" stroke="#14161a" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`);

  NEX.cena('palavra-atras', 0, D.dur, raiz => {
    const camada = (cls, pai) => NEX.el('div', 'camada ' + cls, null, pai || raiz);
    const fundo = camada('fundo'), claro = camada('claro'), cor = camada('cor'), atras = camada('atras'),
      gente = camada('gente'), frente = camada('frente');

    // pessoa e fundo usam o mesmo video e o mesmo deslocamento; o contorno vai no pai da pessoa
    const fundoDesce = camada('', fundo), genteDesce = camada('', gente), contorno = camada('', genteDesce), genteCor = camada('', contorno);
    NEX.video(fundoDesce, D.video, { estende: true });
    NEX.pessoa(genteCor, D.video);
    NEX.el('div', 'vinheta', null, fundo);
    NEX.aoTempo(raiz, t => {
      const y = t < TV ? D.descer.um : t < TF ? D.descer.viragem : D.descer.fim;
      fundoDesce.style.transform = genteDesce.style.transform = `translateY(${y}px)`;
      const k = NEX.p(t, T2 - .06, .22);
      fundo.style.filter = `brightness(${1 - .7 * k}) saturate(${1 - .45 * k})`;
      fundo.style.visibility = t >= TF + .2 ? 'hidden' : '';
      // cortinas: o claro abre em circulo a partir do rosto; a cor sobe de baixo
      claro.style.clipPath = `circle(${NEX.p(t, TV - .03, .2) * 1900}px at 570px 860px)`;
      cor.style.clipPath = `inset(${(1 - NEX.p(t, TF - .05, .2, NEX.E.vai)) * 100}% 0 0 0)`;
      genteCor.style.filter = t >= TV && t < TF ? 'grayscale(1) contrast(1.16) brightness(1.04)' : (t >= T2 && t < TV ? 'brightness(1.06)' : '');
    });
    NEX.borrar(raiz, TV - .03, .18); NEX.borrar(raiz, TF - .05, .2);
    NEX.som(raiz, TV - .35, 'subida', .28); NEX.som(raiz, TF - .05, 'whoosh', .55);
    NEX.brilho(contorno, TF + .12, { cor: '#fff', halo: '#59d4ff', grossura: 5 });

    // ---------- parte 1: palavra gigante subindo por tras ----------
    NEX.gigante(atras, D.um, { t: -.2, passo: .05, d: .42, de: 520, sai: T2 - .14, largura: 1000, cx: 540, y: 205, alto: 1.5, classe: 'nx-metal sombra' });
    const risco = NEX.el('div', 'risco', null, atras);
    NEX.aoTempo(risco, t => {
      const k = NEX.p(t, .38, .5, NEX.E.vai);
      risco.style.transform = `translateX(${-900 + k * 2100}px)`; risco.style.visibility = k <= 0 || k >= 1 ? 'hidden' : '';
    });
    NEX.som(raiz, 0, 'whoosh', .5); NEX.som(raiz, .42, 'brilho', .22);

    // ---------- parte 2: fundo escuro, icones em profundidade e linha de luz ----------
    const quando = p => NEX.quando(p, 1, T2);
    const [ta, tb, tc_] = D.dois.tempos.map(quando);
    const sai2 = TV - .2;
    NEX.texto(atras, D.dois.pequena, { t: ta, passo: .11, de: 60, sai: sai2, classe: 't2-peq', som: 'swish', ganho: .25 });
    NEX.gigante(atras, D.dois.grande, { t: tb, passo: .03, d: .3, de: 240, sai: sai2, largura: 940, cx: 540, y: 318, alto: 1.25, classe: 'ouro sombra', som: 'swish' });
    NEX.gigante(frente, D.dois.final, { t: tc_, passo: .045, d: .32, de: 200, sai: sai2, largura: 560, cx: 500, y: 1312, alto: 1.15, classe: 'branco sombra', som: 'baque', ganho: .45 });

    const pos = [[78, 690, 196, atras], [806, 668, 180, atras], [62, 1040, 208, frente], [742, 1020, 196, frente]];
    const quandoIc = [ta + .1, NEX.quando('que', 1, 1.42), NEX.quando('faz', 1, 1.68), tc_ + .06];
    const NS = 'http://www.w3.org/2000/svg';
    const linha = document.createElementNS(NS, 'svg'); linha.setAttribute('viewBox', '0 0 1080 1920'); linha.setAttribute('class', 'luz');
    const dLinha = 'M-40 900 C 90 800, 130 700, 195 738 S 600 520, 882 690 S 1020 1010, 840 1118 S 300 1330, 166 1144 S 60 950, -40 1010';
    linha.innerHTML = `<path d="${dLinha}" pathLength="1"/><path d="${dLinha}" pathLength="1" class="fio"/>`;
    atras.appendChild(linha);
    NEX.aoTempo(atras, t => {
      const k = NEX.p(t, ta + .1, tc_ - ta + .1, NEX.E.linear), f = NEX.p(t, sai2, .2, NEX.E.entra);
      for (const c of linha.querySelectorAll('path')) { c.style.strokeDasharray = `${k * (1 - f)} 2`; c.style.strokeDashoffset = -k * f; }
      linha.style.visibility = k <= 0 || f >= 1 ? 'hidden' : '';
    });
    D.icones.forEach((ic, i) => {
      const [x, y, tam, pai] = pos[i];
      NEX.icone(pai, ic.logo || GENERICOS[i], { x, y, tam, fundo: ic.fundo, t: quandoIc[i], sai: sai2, giro: i % 2 ? 18 : -18, dy: 130, classe: pai === atras ? 'longe' : 'perto' });
    });

    // ---------- parte 3: virada clara, pessoa em preto e branco, fita em volta ----------
    NEX.texto(atras, D.viragem.pequena, { t: TV, de: 50, sai: TF - .18, classe: 'v-peq', som: 'clique' });
    NEX.gigante(atras, D.viragem.grande, { t: NEX.quando(D.viragem.grande, 1, TV + .2) - .1, passo: .026, d: .3, de: 130, sai: TF - .18, largura: 975, cx: 540, y: 292, alto: 1.5, classe: 'serifa', som: 'swish' });
    // a fita entra de fora, passa por tras dela, volta pela frente e sai
    const fitaA = camada('fita-a', atras), fitaF = camada('fita-f', frente);
    atras.prepend(fitaA);                                               // atras das palavras
    NEX.fita(fitaA, fitaF, { t: TV + .02, d: .66, sai: TF - .1, dSai: .24, largura: 84,
      pontos: [[-220, 520, -1], [70, 700, -1], [40, 1000, -1], [240, 1190, -1], [660, 1230, -1], [990, 1090, -1], [1150, 1240, 0], [930, 1440, 1], [520, 1510, 1], [160, 1450, 1], [-240, 1220, 1]] });
    NEX.aoTempo(raiz, t => { const fora = t > TF + .16; fitaA.style.visibility = fitaF.style.visibility = fora ? 'hidden' : ''; });

    // ---------- parte 4: fechamento ----------
    const raios = NEX.el('div', 'raios', null, cor);
    NEX.aoTempo(raios, t => { raios.style.transform = `rotate(${t * 9}deg) scale(${1 + NEX.p(t, TF, 2) * .12})`; });
    NEX.texto(atras, D.fim.pequena, { t: TF + .02, passo: NEX.quando('novo', 1, TF + .1) - TF - .02, de: 70, classe: 'f-peq', som: 'swish', ganho: .25 });
    const grande = NEX.gigante(atras, D.fim.grande, { t: TA - .06, passo: .028, d: .34, de: 420, largura: 965, cx: 532, y: 336, alto: 1.42, classe: 'nx-volume branco', som: 'baque', ganho: .6 });
    NEX.aoTempo(grande, t => {
      // onda de luz passando letra por letra no segundo final (depois da entrada)
      grande.texto.pecas.forEach((l, i) => {
        const k = NEX.p(t, 4.3 + i * .055, .34, NEX.E.linear), vivo = k > 0 && k < 1;
        l.style.color = vivo ? '#ffe36b' : '';
        if (vivo) l.style.transform = `translateY(${-Math.sin(k * Math.PI) * 14}px)`;
      });
    });
    NEX.som(raiz, 4.32, 'brilho', .28);
    const clarao = NEX.gigante(atras, D.fim.grande, { t: 0, d: .01, de: 0, largura: 965, cx: 532, y: 336, alto: 1.42, classe: 'varre' });
    NEX.aoTempo(clarao, t => {
      const k = NEX.p(t, 3.86, .46, NEX.E.vai);
      clarao.style.visibility = k <= 0 || k >= 1 ? 'hidden' : '';
      clarao.style.clipPath = `polygon(${k * 1500 - 420}px 0, ${k * 1500 - 250}px 0, ${k * 1500 - 370}px 100%, ${k * 1500 - 540}px 100%)`;
      const pop = Math.sin(NEX.p(t, 4.22, .34, NEX.E.linear) * Math.PI) * .045;
      for (const g of [grande, clarao]) { g.style.transformOrigin = '0 0'; g.style.transform = `scale(${1 + pop}, ${1.42 * (1 + pop)})`; }
    });
    const avisos = camada('avisos');                                    // camada propria: quase nao amplia no fecho
    const aviso = NEX.notificacao(avisos, { x: 70, y: 1388, w: 875, app: D.aviso.app, titulo: D.aviso.titulo, texto: D.aviso.texto,
      logo: D.aviso.logo || GENERICOS[0], fundoIco: D.aviso.fundo, t: TA + .04, dy: 620 });
    const selo = NEX.el('div', 'selo', '1', aviso);
    NEX.mover(selo, 0, { entra: TA + .5, de: .2, dy: -30, sons: 'pop' });
    // fecho: chega outra mensagem (o cartao pula e o contador sobe), a palavra pulsa e um clarao a percorre
    const [n2, n3] = [4.22, 4.62];
    const miolo = aviso.querySelector('p'), titulo = aviso.querySelector('b');
    NEX.aoTempo(aviso, t => {
      const novo = t >= n2 ? D.aviso.depois : null;
      titulo.textContent = novo ? novo.titulo : D.aviso.titulo; miolo.textContent = novo ? novo.texto : D.aviso.texto;
      selo.textContent = t >= n3 ? '3' : t >= n2 ? '2' : '1';
      let salto = 0;
      for (const q of [n2, n3]) salto += Math.sin(NEX.p(t, q, .3, NEX.E.linear) * Math.PI);
      aviso.style.translate = `0 ${-salto * 42}px`; aviso.style.scale = 1 + salto * .04;
      selo.style.scale = 1 + salto * .5;
    });
    NEX.som(raiz, n2, 'ding', .5); NEX.som(raiz, n3, 'pop', .5); NEX.borrar(raiz, n2, .2); NEX.borrar(raiz, n3, .2);

    // ---------- camera e acabamento ----------
    NEX.camera(raiz, [[fundo, 1], [gente, 1], [atras, .6], [frente, 1.35], [avisos, .12]], {
      foco: [510, 820],
      chaves: [{ t: 0, s: 1 }, { t: T2 - .1, s: 1.1, e: NEX.E.linear }, { t: T2 + .12, s: 1.0, rapido: true },
        { t: TV - .12, s: 1.06, e: NEX.E.linear }, { t: TV, s: 1.14, rapido: true }, { t: TV + .22, s: 1.02, e: NEX.E.sai },
        { t: TF - .08, s: 1.05, e: NEX.E.linear }, { t: TF + .02, s: 1.13, rapido: true }, { t: TF + .3, s: 1.0, e: NEX.E.sai }, { t: 3.85, s: 1.012, e: NEX.E.linear }, { t: D.dur, s: 1.1, e: NEX.E.linear }],
      impactos: [{ t: TV, forca: 26 }, { t: TF, forca: 20, som: false }, { t: TA + .04, forca: 16 }]
    });
    NEX.grao(raiz, { forca: .07 });
  });
})();

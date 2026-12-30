// TIPOS de cena do palco-pessoa: TIPOS[nome] = (raiz, c). Textos e midias vem de c.dados; cores de c.estilo.
// Composicao comum: pessoa a direita (ou ao centro), objeto da vez a esquerda, fundo com significado.
(() => {
  const PP = window.PP;
  const TIPOS = window.TIPOS = window.TIPOS || {};

  // ancora na fala: dados.em = {nome: "palavra"} ou {nome: ["palavra", vez]}; sem ancora, fracao da cena
  const em = (c, nome, fracao) => {
    const a = c.dados.em && c.dados.em[nome];
    if (!a) return fracao * c.dur;
    return Array.isArray(a) ? c.quando(a[0], a[1]) : c.quando(a);
  };
  // nada de efeito automatico: so os poucos momentos que pedem som real, com o motivo (vira eventos.json)
  const momento = (raiz, t, o_que_acontece, som_sugerido, forca = 'leve') => {
    const ini = Number(raiz.closest('.cena')?.dataset.inicio || 0);
    (window.EVENTOS = window.EVENTOS || []).push({ t: Math.round((ini + Math.max(0, t)) * 1000) / 1000, o_que_acontece, som_sugerido, forca });
  };
  const sombra = c => ({ sombra: PP.tema(c.estilo, c.tema).sombra });

  // o fundo e um objeto que atravessa o video inteiro: cada cena parte da cor em que a anterior terminou
  function fundo(raiz, c, { tipo = 'onda', t = 0, dur = .7, origem = {} } = {}) {
    const h = c.herda('fundo');
    const antes = h ? h.estado.para : c.tema;
    const troca = antes !== c.tema;
    const chaves = troca
      ? [{ t: 0, de: antes, para: antes, p: 1, camada: 'fundo' },
        { t: t, de: antes, para: c.tema, p: 0, tipo, x: origem.x ?? 480, y: origem.y ?? 540, w: origem.w ?? 430, h: origem.h ?? 600 },
        { t: t + dur, p: 1, curva: 'vai' }]
      : [{ t: 0, de: c.tema, para: c.tema, p: 1, camada: 'fundo' }];
    c.objeto('fundo', { tipo: 'fundo', props: { estilo: c.estilo }, chaves });
   
  }

  // o que veio da cena anterior: vai para um canto, e empurrado para fora, ou fica onde esta
  function herdados(raiz, c, t = 0) {
    for (const [id, d] of Object.entries(c.dados.herdados || {})) {
      const h = c.herda(id);
      if (!h) continue;
      const t0 = t + (d.atraso || 0), dur = d.dur || .5;
      c.objeto(id, { tipo: h.tipo, props: h.props, chaves: [
        Object.assign({ t: 0 }, h.estado),
        Object.assign({ t: t0 }, h.estado),
        Object.assign({ t: t0 + dur, curva: d.curva || 'vai' }, d.para || { x: -600, giro: -25 })
      ] });
    }
  }

  // ---------------------------------------------------------------- so a pessoa
  // opiniao, confissao, reacao: ela, sem nada por cima. Entra e sai em corte seco
  TIPOS['so-pessoa'] = (raiz, c) => fundo(raiz, c);

  // ---------------------------------------------------------------- icones de app
  // variacoes: a = em volta da pessoa ao centro; b = fileira a esquerda; c = par grande
  TIPOS.icones = (raiz, c) => {
    fundo(raiz, c, { tipo: 'circulo' });
    const it = c.dados.itens || [], v = c.dados.variacao || 'a';
    const lugares = {
      a: [[430, 250, .8, -5, 'frente'], [1500, 250, .8, 5, 'frente'], [290, 520, .8, 4, 'frente'], [1640, 520, .8, -4, 'frente'], [360, 800, .8, -3, 'frente'], [1590, 800, .8, 3, 'frente']],
      d: [[330, 240, .8, -5, 'frente'], [720, 330, .8, 5, 'frente'], [260, 540, .8, 4, 'frente'], [620, 590, .8, -4, 'frente'], [390, 830, .8, -3, 'frente'], [830, 780, .8, 3, 'frente']],
      b: [[250, 520, .82, -6, 'frente'], [500, 450, .82, 4, 'frente'], [750, 520, .82, -4, 'frente'], [1000, 450, .82, 6, 'atras'], [375, 760, .7, 3, 'frente'], [625, 760, .7, -3, 'frente']],
      c: [[400, 520, 1.3, -7, 'frente'], [830, 560, 1.3, 7, 'frente']]
    }[v];
    it.forEach((d, i) => {
      const [x, y, s, giro, camada] = lugares[i % lugares.length];
      const t = d.palavra ? c.quando(d.palavra, d.vez) : .05 + i * Math.min(.45, c.dur / (it.length + 1));
      const t0 = i < 2 && !d.palavra ? -.55 + i * .2 : Math.max(0, t - .12);      // com palavra marcada, espera por ela
      c.objeto(d.id || 'icone' + i, { tipo: 'icone', props: Object.assign({ glifo: d.glifo, cores: d.cores, rotulo: d.rotulo, corRotulo: PP.tema(c.estilo, c.tema).texto }, sombra(c)), chaves: [
        { t: -1, x: 960, y: 700, escala: 0, ry: -160, rx: 20, giro: 0, camada: 'atras' },
        { t: t0, x: 960, y: 700, escala: 0 },
        { t: t0 + .22, x: (960 + x) / 2, y: y - 60, escala: s * .8, ry: -60, camada },
        { t: t0 + .62, x, y, escala: s, ry: x < 960 ? 20 : -20, rx: 4, giro, curva: 'volta' },
        { t: c.dur, x: x + (x < 960 ? -18 : 18), y: y - 24, ry: x < 960 ? -6 : 6, giro: -giro * .5, curva: 'linear' }
      ] });
     
    });
  };

  // ---------------------------------------------------------------- os itens da cena anterior viram um cartao
  // variacoes: a = converge e vira o cartao; b = cartao gira entrando pela esquerda
  TIPOS.cliente = (raiz, c) => {
    fundo(raiz, c, { tipo: 'circulo' });
    const v = c.dados.variacao || 'a', junta = em(c, 'junta', .1), abre = em(c, 'abre', .4), mais = em(c, 'mais', .6), certo = em(c, 'certo', .8);
    const cx = 610, cy = 545;
    (c.dados.reune || []).forEach((id, i) => {
      const h = c.herda(id);
      if (!h) return;
      c.objeto(id, { tipo: h.tipo, props: h.props, chaves: [
        Object.assign({ t: 0 }, h.estado),
        { t: junta + i * .04, x: h.estado.x, y: h.estado.y, escala: h.estado.escala },
        { t: junta + .3 + i * .025, x: cx + Math.cos(i * 1.05) * 130, y: cy + Math.sin(i * 1.05) * 130, escala: .62, ry: (i % 2 ? -28 : 28), camada: 'frente', curva: 'vai' },
        { t: abre - .06, x: cx + Math.cos(i * 1.05 + .7) * 105, y: cy + Math.sin(i * 1.05 + .7) * 105, escala: .58, curva: 'linear' },
        { t: abre + .14, x: cx, y: cy, escala: 0, ry: 90, curva: 'entra' }
      ] });
    });
   
    momento(raiz, abre + .3, 'tudo o que estava espalhado vira o cartao do novo cliente', 'encaixe curto e cheio', 'media');
    c.objeto('cliente', { tipo: 'cartao', props: Object.assign({ modelo: 'cliente', w: 430, h: 570, titulo: c.dados.titulo, botao: c.dados.botao }, sombra(c)), chaves: [
      { t: 0, x: cx, y: cy, escala: 0, ry: v === 'b' ? 100 : -110, rx: 12, giro: 0, camada: 'frente' },
      { t: abre - .05, x: v === 'b' ? -300 : cx, escala: 0 },
      { t: abre + .5, x: cx, escala: 1.12, ry: 16, rx: 3, giro: -3, curva: 'mola' },
      { t: certo, x: cx, escala: 1.12, ry: 2 },
      { t: certo + .14, escala: 1.21, ry: -6 },
      { t: certo + .45, escala: 1.12, ry: -12, giro: 2, curva: 'volta' }
    ] });
   
    if (c.dados.numero) {
      c.objeto('mais', { tipo: 'texto3d', props: Object.assign({ texto: c.dados.numero, tam: 150, frente: ['#3ee08f', '#10a95a'], lado: '#06663a', caixa: 600 }, sombra(c)), chaves: [
        { t: 0, x: cx + 260, y: 330, escala: 0, ry: -80, camada: 'frente' },
        { t: mais, escala: 0 },
        { t: mais + .5, x: cx + 300, y: 260, escala: 1, ry: -18, giro: 8, curva: 'volta' },
        { t: c.dur, y: 235, ry: 14, curva: 'linear' }
      ] });
     
    }
  };

  // ---------------------------------------------------------------- relogio e avisos acumulando (custo, demora)
  // variacoes: a = relogio grande e avisos por cima; b = relogio pequeno no alto e avisos em fila
  TIPOS.relogio = (raiz, c) => {
    const v = c.dados.variacao || 'a', vira = em(c, 'vira', .05), custo = em(c, 'custo', .3), tarde = em(c, 'tarde', .65);
    fundo(raiz, c, { tipo: 'onda', t: vira, dur: .8 });
    herdados(raiz, c, vira);
    const big = v === 'a';
    c.objeto('relogio', { tipo: 'relogio', props: Object.assign({ tam: 215 }, sombra(c)), chaves: [
      { t: 0, x: -500, y: 620, escala: 1, ry: 70, rx: 8, giro: -90, voltas: 0, camada: 'atras' },
      { t: vira + .05, x: -500 },
      { t: vira + .75, x: big ? 600 : 420, y: big ? 500 : 360, escala: big ? 1.08 : .62, ry: 22, giro: 0, voltas: .6, curva: 'volta' },
      { t: custo, voltas: 1.4, ry: -8 },
      { t: custo + .5, voltas: 3.6, curva: 'vai' },
      { t: tarde - .1, x: big ? 600 : 420, y: big ? 500 : 360, escala: big ? 1.08 : .62, voltas: 4.2, ry: -16 },
      { t: tarde + .4, x: big ? 560 : 420, y: big ? 320 : 360, escala: .62, voltas: 6.4, ry: 14, curva: 'vai' },
      { t: c.dur, voltas: 7.6, ry: -10, curva: 'linear' }
    ] });
   
    momento(raiz, tarde, 'a mensagem do cliente chega e fica sem resposta', 'notificacao de celular, uma vez', 'media');
    (c.dados.avisos || []).forEach((a, i) => {
      const t = tarde - .15 + i * .27, y = (big ? 580 : 560) + i * 164, x = (big ? 560 : 500) + [0, 46, -20][i % 3];
      c.objeto('aviso' + i, { tipo: 'cartao', props: Object.assign({ modelo: 'aviso', w: 760, h: 156, raio: 44, fundo: 22, titulo: a.titulo, texto: a.texto, glifo: a.glifo, caixa: 1000 }, sombra(c)), chaves: [
        { t: 0, x: x + 120, y: 1300, escala: 0, rx: -50, ry: 0, giro: 6, camada: 'frente' },
        { t: t, y: 1220, escala: .7 },
        { t: t + .46, x, y, escala: 1, rx: 0, ry: 10 - i * 8, giro: [-3, 2, -1][i % 3], curva: 'volta' },
        { t: c.dur, y: y - 14, ry: i * 4 - 6, curva: 'linear' }
      ] });
     
    });
  };

  // ---------------------------------------------------------------- abertura de capitulo, primeiro tempo: cartao ao lado
  TIPOS['capitulo-cartao'] = (raiz, c) => {
    fundo(raiz, c, { tipo: c.dados.transicao || 'circulo', origem: { x: 560, y: 330 }, dur: .65 });
    herdados(raiz, c, 0);
    const t = em(c, 'cartao', .02), extra = em(c, 'extra', .6), x = c.dados.variacao === 'b' ? 760 : 590;
    c.objeto('capitulo', { tipo: 'cartao', props: Object.assign({ modelo: 'capitulo', w: 480, h: 650, sobre: c.dados.sobre, titulo: c.dados.titulo, glifo: c.dados.glifo, caixa: 1200 }, sombra(c)), chaves: [
      { t: 0, x: 120, y: 700, escala: .3, ry: 110, rx: 14, giro: -16, camada: 'frente' },
      { t: t, escala: .3 },
      { t: t + .7, x, y: 540, escala: 1.1, ry: 17, rx: 3, giro: -2, curva: 'mola' },
      { t: c.dur - .35, escala: 1.14, x: x + 14, ry: -9, giro: 0, curva: 'linear' },
      { t: c.dur, x: x + 16, escala: 1.19, ry: 0, curva: 'vai' }
    ] });
   
    if (c.dados.satelite) {
      c.objeto('satelite', { tipo: 'icone', props: Object.assign({ glifo: c.dados.satelite, cores: ['#ffffff', '#dbe6ff'], corGlifo: '#2450e8', tam: 150, caixa: 420 }, sombra(c)), chaves: [
        { t: 0, x: x + 200, y: 430, escala: 0, ry: -90, camada: 'atras' },
        { t: extra, escala: 0 },
        { t: extra + .5, x: x + 392, y: 290, escala: 1, ry: -22, giro: 9, curva: 'volta' },
        { t: c.dur, y: 280, ry: 14, curva: 'linear' }
      ] });
     
    }
  };

  // segundo tempo: o cartao cresce ate virar a tela inteira, com a placa branca
  TIPOS['capitulo-tela'] = (raiz, c) => {
    const h = c.herda('capitulo');
    fundo(raiz, c, { tipo: 'painel', dur: .7, origem: h ? { x: h.estado.x, y: h.estado.y, w: 480 * h.estado.escala, h: 650 * h.estado.escala } : {} });
    herdados(raiz, c, 0);
    if (h) c.objeto('capitulo', { tipo: h.tipo, props: h.props, chaves: [
      Object.assign({ t: 0 }, h.estado),
      { t: .44, x: 960, y: 540, escala: 1.5, ry: 90, opacidade: 1, curva: 'vai' },
      { t: .45, escala: 0 }
    ] });
    c.objeto('placa', { tipo: 'placa', props: { sobre: c.dados.sobre, titulo: c.dados.titulo, glifo: c.dados.glifo }, chaves: [
      { t: 0, x: 960, y: 540, escala: 1, entra: 0, opacidade: 0, camada: 'interface' },
      { t: .32, opacidade: 0 },
      { t: .33, opacidade: 1, entra: 0 },
      { t: 1.1, entra: 1, curva: 'linear' },
      { t: c.dur, escala: 1.055, curva: 'linear' }
    ] });
   
  };

  // ---------------------------------------------------------------- tela de software; a pessoa sai e volta
  // dados.tela = {endereco, menu, titulo, campos:[{rotulo,valor}], botao, feito}; variacoes: a = frontal, b = inclinada
  TIPOS.tela = (raiz, c) => {
    fundo(raiz, c, { tipo: 'varre', dur: .55 });
    herdados(raiz, c, 0);
    const d1 = Math.max(.95, em(c, 'campo1', .2)), d2 = em(c, 'campo2', .45), pub = em(c, 'publica', .75), v = c.dados.variacao || 'a';
    if (c.dados.placaSai) {
      const p = c.herda('placa');
      if (p) c.objeto('placa', { tipo: 'placa', props: p.props, chaves: [
        Object.assign({ t: 0 }, p.estado, { camada: 'interface' }),
        { t: .46, x: -1100, escala: .8, curva: 'vai' }, { t: .47, opacidade: 0 }] });
    }
    // posicoes do cursor no sistema da janela
    const campo1 = { cx: 760, cy: 345 }, campo2 = { cx: 760, cy: 535 }, botao = { cx: 640, cy: 718 };
    const b = v === 'b' ? { ry: -9, rx: 4 } : { ry: 0, rx: 0 };
    const k = (t, o, curva) => Object.assign({ t, curva: curva || 'vai' }, o);
    const est = { x: 960, y: 548, escala: 1, ry: b.ry, rx: b.rx, zoom: 1, fx: 750, fy: 440, escurece: 0, foco: 0, d1: 0, d2: 0, clique: 0, ok: 0, cx: 1360, cy: 830, opacidade: 1, camada: 'interface' };
    const chaves = [];
    const poe = (t, o, curva) => { const { t: _t, curva: _c, ...ult } = chaves[chaves.length - 1] || est; chaves.push(k(t, Object.assign({}, ult, o), curva)); };
    poe(0, { x: 2900, ry: -38, escala: .86 });
    poe(.75, { x: 960, ry: b.ry, escala: 1 }, 'mola');
    poe(d1 - .45, {});
    poe(d1 - .05, { ...campo1, foco: 1, zoom: 1.55, fx: 950, fy: 405, escurece: 0, ry: 0, rx: 0 });
    poe(d1, { clique: 1, foco: 1 }, 'linear');
    poe(d1 + .02, { clique: 0 });
    poe(Math.min(d2 - .4, d1 + 1.25), { d1: 1, cx: 1000, cy: 420 }, 'linear');
    poe(d2 - .03, { ...campo2, fy: 458 });
    poe(d2 + .03, { clique: 1, foco: 2 }, 'linear');
    poe(d2 + .05, { clique: 0 });
    poe(Math.min(pub - .5, d2 + 1.2), { d2: 1, cx: 1010, cy: 610 }, 'linear');
    poe(pub - .05, { ...botao, zoom: 1.55, fx: 950, fy: 588, foco: 3 });
    poe(pub + .32, { clique: 1 }, 'linear');
    poe(pub + .36, { clique: 0 });
    poe(pub + .75, { ok: 1 }, 'linear');
    poe(pub + 1.05, {});
    poe(c.dur, { zoom: 1, fx: 750, fy: 440, escurece: 0, foco: 0, escala: .97, cx: 1100, cy: 860 });
    c.objeto('tela', { tipo: 'tela', props: c.dados.tela, chaves });
    momento(raiz, pub + .32, 'clique em Publicar', 'clique de mouse real', 'leve');
   
  };

  // ---------------------------------------------------------------- medidor, com a janela virando icone e a palavra passando atras
  // variacoes: a = com palavra 3D atravessando; b = so o medidor, maior
  TIPOS.medidor = (raiz, c) => {
    fundo(raiz, c, { tipo: 'circulo', origem: { x: 960, y: 540 }, dur: .7 });
    const passa = em(c, 'passa', .15), entra = em(c, 'entra', .4), cheio = em(c, 'cheio', .75), v = c.dados.variacao || 'a';
    const tela = c.herda('tela');
    if (tela) c.objeto('tela', { tipo: 'tela', props: tela.props, chaves: [
      Object.assign({ t: 0 }, tela.estado),
      Object.assign({}, tela.estado, { t: .65, x: 235, y: 146, escala: .18, zoom: 1, ry: 24, rx: 4, curva: 'vai' }),
      Object.assign({}, tela.estado, { t: c.dur, x: 244, y: 140, escala: .178, zoom: 1, ry: -12, curva: 'linear' })
    ] });
   
    if (v === 'a' && c.dados.palavra) {
      c.objeto('palavra', { tipo: 'texto3d', props: Object.assign({ texto: c.dados.palavra, tam: 270, larguraMax: 900, caixa: 1400, frente: ['#ffffff', '#b9c9ff'], lado: '#3d55c8' }, sombra(c)), chaves: [
        { t: 0, x: 2500, y: 470, escala: 1, ry: -30, camada: 'atras' },
        { t: passa - .25, x: 2300 },
        { t: passa + .4, x: 660, ry: 14, curva: 'sai' },
        { t: entra - .25, x: 590, ry: 6, curva: 'linear' },
        { t: entra + .15, x: 420, y: -400, ry: -30, giro: -10, curva: 'entra' }
      ] });
     
    }
    c.objeto('medidor', { tipo: 'medidor', props: Object.assign({ fim: c.dados.fim, meio: c.dados.meio, rotulo: c.dados.rotulo, tracos: 36, tam: 265 }, sombra(c)), chaves: [
      { t: 0, x: 540, y: 1600, escala: .5, ry: -170, rx: 30, giro: -120, enche: 0, camada: 'frente' },
      { t: entra - .05, x: 540, y: 1500 },
      { t: entra + .65, x: v === 'b' ? 610 : 650, y: v === 'b' ? 540 : 580, escala: v === 'b' ? 1.24 : 1.08, ry: 20, rx: 4, giro: 0, curva: 'mola' },
      { t: entra + .75, enche: 0 },
      { t: cheio + .5, enche: 1, ry: -6, curva: 'vai' },
      { t: cheio + .62, escala: v === 'b' ? 1.33 : 1.18 },
      { t: cheio + .92, escala: v === 'b' ? 1.24 : 1.08, ry: -14, curva: 'volta' },
      { t: c.dur, ry: -4, curva: 'linear' }
    ] });
   
   
  };

  // ---------------------------------------------------------------- a resposta publicada chega para quem perguntou
  // dados: {pergunta:{titulo,texto}, resposta:{titulo,texto}}; a janela da cena anterior encolhe e vira a resposta
  TIPOS.resposta = (raiz, c) => {
    fundo(raiz, c, { tipo: 'circulo', origem: { x: 700, y: 640 } });
    herdados(raiz, c, 0);
    const pergunta = em(c, 'pergunta', .15), chega = em(c, 'chega', .45), x = 570;
    const tela = c.herda('tela');
    if (tela) c.objeto('tela', { tipo: 'tela', props: tela.props, chaves: [
      Object.assign({ t: 0 }, tela.estado, { camada: 'interface' }),
      Object.assign({}, tela.estado, { t: .5, x: 610, y: 660, escala: .34, zoom: 1, curva: 'vai' }),
      Object.assign({}, tela.estado, { t: Math.max(.55, chega - .05), x: 610, y: 660, escala: .34, zoom: 1 }),
      Object.assign({}, tela.estado, { t: chega + .2, x: 660, y: 660, escala: .05, zoom: 1, opacidade: 0, curva: 'entra' })
    ] });
    const balao = (id, d, t, y, dx, extra) => c.objeto(id, { tipo: 'cartao', props: Object.assign({ modelo: 'aviso', w: 860, h: 196, raio: 56, fundo: 24, caixa: 1200 }, d, extra, sombra(c)), chaves: [
      { t: 0, x: x + dx, y: y + 90, escala: 0, rx: -40, ry: 0, giro: 0, camada: 'frente' },
      { t: t - .02, escala: 0 },
      { t, escala: .3 },
      { t: t + .45, x: x + dx, y, escala: 1, rx: 0, ry: 8 - dx / 8, curva: 'volta' },
      { t: c.dur, y: y - 10, ry: 2, curva: 'linear' }
    ] });
    balao('pergunta', c.dados.pergunta, pergunta, 390, -30, { glifo: 'usuario', cores: ['#8a97b8', '#5a6788'] });
    balao('resposta', c.dados.resposta, chega, 640, 40, { glifo: 'raio', cores: ['#ffffff', '#dbe6ff'], escuro: true });
    momento(raiz, chega + .1, 'a resposta automatica chega na hora', 'envio de mensagem (curto)', 'media');
  };

  // ---------------------------------------------------------------- gancho: o proximo capitulo trancado
  TIPOS.proximo = (raiz, c) => {
    fundo(raiz, c, { tipo: 'onda', dur: .75 });
    herdados(raiz, c, 0);
    const t = em(c, 'cartao', .08), x = c.dados.variacao === 'b' ? 780 : 600;
    const chaves = [
      { t: 0, x: -400, y: 640, escala: .5, ry: -120, rx: 10, giro: -14, camada: 'frente' },
      { t: t, escala: .5 },
      { t: t + .7, x, y: 540, escala: 1, ry: -16, rx: 3, giro: 2, curva: 'mola' },
      { t: c.dur, x: x + 12, escala: 1.08, ry: 12, giro: 0, curva: 'linear' }];
    c.objeto('proximo', { tipo: 'cartao', props: Object.assign({ modelo: 'trancado', w: 470, h: 640, sobre: c.dados.sobre, titulo: c.dados.titulo, caixa: 1200 }, sombra(c)), chaves });
   
  };

  // ---------------------------------------------------------------- um objeto protagonista, tres composicoes
  // a = entra girando pela esquerda; b = atravessa por tras da pessoa e assenta a esquerda; c = sobe de baixo, mais proximo da camera
  // nas tres a pessoa fica a direita (lugar "direita" no mapa)
  // dados: {...props do objeto, variacao, em:{entra, age}}; o estado interno vai de 0 a 1 entre `entra` e `age`
  function protagonista(nome, obj, campo, base = {}) {
    TIPOS[nome] = (raiz, c) => {
      fundo(raiz, c, { tipo: c.dados.transicao || 'circulo' });
      herdados(raiz, c, 0);
      const v = c.dados.variacao || 'a', entra = em(c, 'entra', .05), age = em(c, 'age', .7), s = base.escala ?? 1;
      const x = base.x ?? 590, y = base.y ?? 540;
      const comp = {
        a: [{ x: -500, y: y + 120, ry: 75, giro: -20, camada: 'frente' }, { x, y, escala: s, ry: 16 }],
        b: [{ x: 2300, y: y - 40, ry: -70, giro: 12, camada: 'atras' }, { x: x - 30, y, escala: s, ry: 14 }],
        c: [{ x: x - 40, y: 1600, ry: 40, giro: -12, camada: 'frente' }, { x: x - 30, y: y + 70, escala: s * 1.08, ry: 20 }]
      }[v];
      const chaves = [
        Object.assign({ t: 0, escala: s * .7, rx: 8, [campo]: 0, fase: 0 }, comp[0]),
        { t: entra, escala: s * .7 },
        Object.assign({ t: entra + .75, rx: 3, giro: 0, curva: 'mola' }, comp[1]),
        { t: entra + .8, [campo]: 0 },
        { t: Math.max(age, entra + 1.2), [campo]: 1, ry: -8, curva: 'vai' },
        { t: c.dur, ry: -15, fase: c.dur, escala: comp[1].escala * 1.04, curva: 'linear' }
      ];
      if (campo === 'fase') { chaves[3].fase = 0; chaves[4].fase = age; chaves[4].curva = 'linear'; }
      c.objeto(c.dados.id || nome, { tipo: obj, props: Object.assign({}, base, c.dados, sombra(c)), chaves });
     
    };
  }
  protagonista('numero', 'texto3d', 'fase', { tam: 300, larguraMax: 820, caixa: 1300, frente: ['#5b86ff', '#1f46d8'], lado: '#0f2a93' });
  protagonista('livro', 'livro', 'aberto', { x: 610, som: 'papel' });
  protagonista('balanca', 'balanca', 'inclina', {});
  protagonista('colunas', 'colunas', 'cresce', { x: 560, y: 520 });
  protagonista('camadas', 'camadas', 'abre', {});
  protagonista('pastas', 'pasta', 'aberta', { y: 580, som: 'papel' });
  protagonista('linha', 'linha', 'anda', { x: 590, escala: .86 });
  protagonista('onda', 'onda', 'fase', { x: 570, escala: .92 });
  protagonista('tira', 'tira', 'entra', { x: 590, escala: 1.08, som: 'papel' });
  protagonista('mapa', 'mapa', 'rota', { x: 560, escala: .85 });

  // pessoa a esquerda: a cena e escrita com os objetos a esquerda e sai espelhada (posicao e giro; o texto nao vira)
  const vira = e => {
    const s = Object.assign({}, e);
    if (s.x != null) s.x = 1920 - s.x;
    for (const n of ['ry', 'giro']) if (s[n] != null) s[n] = -s[n];
    return s;
  };
  for (const [nome, fn] of Object.entries(window.TIPOS)) window.TIPOS[nome] = (raiz, c) => {
    if (c.pessoa?.lugar !== 'esquerda') return fn(raiz, c);
    fn(raiz, Object.assign({}, c, {
      herda: id => { const h = c.herda(id); return h && id !== 'fundo' ? Object.assign({}, h, { estado: vira(h.estado) }) : h; },
      objeto: (id, def) => c.objeto(id, Object.assign({}, def, { chaves: def.chaves.map(k => id === 'fundo' ? Object.assign({ espelho: 1 }, k) : vira(k)) }))
    }));
  };
})();

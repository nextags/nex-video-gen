// Lado da pagina do motor longo. Cada pagina monta UMA cena (ou duas, na emenda), em segundos da cena.
// Biblioteca: TIPOS['nome'] = (raiz, c) => {}  ·  cena do video: CENAS['id'] = (raiz, c) => {}
// Objetos que continuam: OBJETOS['tipo'] = { criar(raiz, props) -> el, desenhar(el, estado) }
window.CENAS = window.CENAS || {};
window.TIPOS = window.TIPOS || {};
window.OBJETOS = window.OBJETOS || {};
window.INSERCOES = [];
window.MOTOR_LONGO = (() => {
  const P = window.PEDIDO;
  const registro = window.CENAS, antigas = {};          // o base.js reusa o nome window.CENAS depois de montar
  const esperas = [], vivos = [];                        // objetos em cena
  let fila3d = Promise.resolve();                        // um kit 3D monta por vez
  const CAMADAS = ['fundo', 'atras', 'pessoa', 'frente', 'interface'];
  window.INTERVALOS = P.intervalos;
  const original = NEX.cena;
  // base antiga: NEX.cena(id, ini, fim, monta(raiz, tl, ctx)) vira uma CENAS[id]
  NEX.cena = (id, ini, fim, monta) => { antigas[id] = (raiz, c) => monta(c.camadas.frente, c.tl, { dur: c.dur, inicio: 0, rel: s => Math.max(0, s - ini) }); };
  let semente = P.semente || 1;                          // acaso com semente: mesma cena, mesmo desenho
  Math.random = () => ((semente = (semente * 16807) % 2147483647) - 1) / 2147483646;

  const principal = P.cenas[P.cenas.length - 1];
  window.WORDS = principal.palavras.map(p => ({ w: p.texto, s: p.de, e: p.ate }));
  const norm = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\p{L}\p{N}]/gu, '').toLowerCase();

  function variaveis() {
    const r = document.documentElement.style, e = P.estilo;
    for (const [k, v] of Object.entries(e.cores || {})) if (typeof v === 'string') r.setProperty('--cor-' + k, v);
    const fontes = { ...(e.fontes || {}), ...(e.tipografia?.fontes || {}) };
    for (const [k, v] of Object.entries(fontes)) {
      const familia = typeof v === 'string' ? v : v?.familia;
      if (!familia) continue;
      r.setProperty('--fonte-' + k, `'${familia}'`);
      if (v.arquivo) document.fonts.add(new FontFace(familia, `url("${P.base_fontes}${v.arquivo}")`, { weight: String(v.peso || 'normal'), style: v.estilo || 'normal' }));
    }
    const c = e.cartao || {};
    if (c.raio != null) r.setProperty('--raio', typeof c.raio === 'number' ? c.raio + 'px' : c.raio);
  }

  // ---------- objetos que continuam ----------
  // O motor interpola as chaves, escolhe a camada e guarda o estado; quem posiciona e pinta e o desenhar() do tipo.
  const curvas = {
    linear: u => u, entra: u => u * u * u, sai: u => 1 - (1 - u) ** 3,
    vai: u => u < .5 ? 4 * u * u * u : 1 - (-2 * u + 2) ** 3 / 2,
    mola: u => u >= 1 ? 1 : 1 - Math.exp(-7 * u) * Math.cos(9.5 * u) * (1 - u),
    volta: u => 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2
  };
  function avaliar(o, t) {
    const lista = o.lista;
    if (o.coasta) {                                        // sem chaves: segue o embalo e assenta
      const est = { ...lista[0] }, k = .2 * (1 - Math.exp(-Math.max(0, t) / .2));
      for (const [campo, v] of Object.entries(o.vel)) if (typeof est[campo] === 'number') est[campo] += v * k;
      return est;
    }
    let i = 0; while (i < lista.length - 1 && t >= lista[i + 1].t) i++;
    const a = lista[i], b = lista[i + 1];
    if (!b || t <= a.t) return { ...a };
    const d = b.t - a.t, u = (t - a.t) / d, saida = { ...a };
    for (const campo in b) {
      if (campo === 't' || campo === 'curva' || typeof b[campo] !== 'number' || typeof a[campo] !== 'number') continue;
      const v = a.t <= 1e-6 ? (o.vel[campo] || 0) : 0;     // so o primeiro trecho parte com o embalo herdado
      if (!v) saida[campo] = a[campo] + (b[campo] - a[campo]) * (curvas[b.curva] || curvas.vai)(u);
      else {                                               // Hermite: parte com a velocidade herdada e chega parado
        const u2 = u * u, u3 = u2 * u;
        saida[campo] = (2 * u3 - 3 * u2 + 1) * a[campo] + (u3 - 2 * u2 + u) * v * d + (-2 * u3 + 3 * u2) * b[campo];
      }
    }
    return saida;
  }
  function pintar(o, t) {
    const e = avaliar(o, t);
    delete e.t; delete e.curva;
    o.atual = e;
    const alvo = o.sobre && t < o.sobreAte ? o.sobre : o.camadas[e.camada] || o.camadas.frente;
    if (o.caixa.parentNode !== alvo) alvo.appendChild(o.caixa);
    o.tipo.desenhar(o.el, { ...e, tVideo: o.cena.inicio + t });
  }
  function criarObjeto(cena, camadas, id, def = {}) {
    const h = cena.herdados[id];
    const nomeTipo = def.tipo || h?.tipo;
    const tipo = window.OBJETOS[nomeTipo];
    if (!tipo) throw new Error(`cena ${cena.id}: objeto "${id}" pede o tipo "${nomeTipo}", que nao esta em OBJETOS (biblioteca do estilo ou objetos/*.js do projeto)`);
    const props = def.props || h?.props || {};
    const { lista, coasta } = trilha(h, def);
    const caixa = NEX.el('div', 'nx-obj', null, camadas[lista[0].camada] || camadas.frente);
    caixa.dataset.objeto = id;
    const o = { id, nomeTipo, tipo, props, lista, coasta, vel: h?.velocidade || {}, caixa, camadas, cena, atual: lista[0] };
    o.el = tipo.criar(caixa, props) || caixa;
    if (o.el instanceof Node && o.el !== caixa && !o.el.parentNode) caixa.appendChild(o.el);      // criar pode devolver so o proprio estado
    vivos.push(o);
    pintar(o, 0);
    return o;
  }
  function trilha(h, def) {
    const chaves = (def.chaves || []).map(k => ({ ...k })).sort((a, b) => a.t - b.t);
    // sem chave em t=0, o objeto parte do estado em que chegou (ou da primeira chave, se for novo)
    let ant = { ...(h ? h.estado : chaves[0] || {}), t: 0 };
    delete ant.curva;
    const lista = [];
    if (!chaves.length || chaves[0].t > 1e-6) lista.push(ant);
    for (const k of chaves) { ant = { ...ant, curva: undefined, ...k }; lista.push(ant); }
    return { lista, coasta: !chaves.length };
  }
  function redeclarar(o, def) {
    if ((def.tipo && def.tipo !== o.nomeTipo) || (def.props && JSON.stringify(def.props) !== JSON.stringify(o.props))) {
      vivos.splice(vivos.indexOf(o), 1); o.caixa.remove();
      return criarObjeto(o.cena, o.camadas, o.id, def);
    }
    Object.assign(o, trilha(o.cena.herdados[o.id], def));
    pintar(o, 0);
    return o;
  }
  // estado no instante t (segundos da cena) e a velocidade, para a proxima cena continuar o movimento
  function estados(fica, t, fps) {
    const meus = vivos.filter(o => o.cena === principal);
    for (const id of fica) if (!meus.some(o => o.id === id)) throw new Error(`cena ${principal.id}: o mapa pede que "${id}" continue, mas a cena nao o declarou com c.objeto('${id}', {...})`);
    return meus.map(o => {
      const a = avaliar(o, t), antes = avaliar(o, t - 1 / fps);
      const estado = {}, velocidade = {};
      for (const [k, v] of Object.entries(a)) {
        if (k === 't' || k === 'curva' || v === undefined) continue;
        estado[k] = typeof v === 'number' ? +v.toFixed(4) : v;
        if (typeof v === 'number' && typeof antes[k] === 'number' && Math.abs(v - antes[k]) > 1e-5) velocidade[k] = +((v - antes[k]) * fps).toFixed(3);
      }
      return { id: o.id, tipo: o.nomeTipo, props: o.props, estado, velocidade };
    });
  }
  // o que esta na tela agora (para os testes medirem a trajetoria na emenda)
  const naTela = () => vivos.filter(o => o.caixa.style.display !== 'none' && o.caixa.closest('.cena.ativa, #continua'))
    .map(o => ({ cena: o.cena.id, ...o.atual, id: o.id }));

  // ---------- contexto da cena ----------
  function contexto(cena, raiz, tl) {
    const temas = P.estilo.temas || {}, cores = P.estilo.cores || {};
    // o tema vale pelo nome ou pela funcao (um canal pode chamar de "azul" o tema cuja funcao e "capitulo")
    const porFuncao = f => Object.keys(temas).find(n => temas[n].funcao === f);
    const nomeDe = n => temas[n] ? n : porFuncao(n);
    const achado = cena.tema ? nomeDe(cena.tema) : nomeDe('explica') || Object.keys(temas)[0];
    let tema = achado ? temas[achado] : (typeof cores[cena.tema] === 'object' ? cores[cena.tema] : null);
    if (cena.tema && !tema) throw new Error(`cena ${cena.id}: o tema "${cena.tema}" nao existe no estilo.json. Temas: ${Object.keys(temas).join(', ')}`);
    const nomeTema = achado || cena.tema || 'explica';
    tema = tema || { fundo: cores.fundo || '#14141c', texto: cores.texto || '#fff', destaque: cores.destaque || '#ffd400' };
    const sala = window.PALCO && window.PALCO.sala(cena.pessoa);         // atras da pessoa ha um lugar escuro, e nao a cor do tema
    if (sala) tema = { ...tema, fundo: sala.cor, texto: '#f7f2ea' };
    const corFundo = tema.fundo ?? tema.bg;
    const fundo = Array.isArray(corFundo) ? `radial-gradient(ellipse at 50% 40%, ${corFundo.join(', ')})` : corFundo;
    for (const [k, v] of [['fundo', Array.isArray(corFundo) ? corFundo[1] || corFundo[0] : corFundo], ['texto', tema.texto], ['destaque', tema.destaque], ['cartao', tema.cartao]]) if (typeof v === 'string') raiz.style.setProperty('--cor-' + k, v);
    if (typeof tema.sombra === 'string') raiz.style.setProperty('--sombra', tema.sombra);
    const camadas = {};
    for (const nome of CAMADAS) camadas[nome] = NEX.el('div', 'nx-camada nx-' + nome, null, raiz);
    camadas.fundo.style.background = fundo ?? '';
    const meus = {};
    const c = {
      id: cena.id, tipo: cena.tipo, dur: cena.dur, dados: cena.dados, estilo: P.estilo, tema: nomeTema, temaDados: tema, palavras: cena.palavras, tl, camadas,
      inicio: cena.inicio, ultima: cena.ultima, muda: { deTema: cena.mudaTema },
      pessoa: cena.pessoa, capitulo: cena.capitulo, W: 1920, H: 1080,
      quando(palavra, vez = 1) {
        const partes = String(palavra).trim().split(/\s+/).map(norm), W = cena.palavras;
        let k = 0;
        for (let i = 0; i <= W.length - partes.length; i++) if (partes.every((x, j) => norm(W[i + j].texto) === x) && ++k === vez) return W[i].de;
        throw new Error(`cena ${cena.id}: a palavra "${palavra}" (vez ${vez}) nao esta na fala desta cena. Fala: ${W.map(w => w.texto).join(' ') || '(sem fala)'}`);
      },
      objeto(id, def) {                              // declarar de novo o mesmo id vale a ultima; mesmo tipo e props, mesma peca
        const o = meus[id];
        if (!o) return (meus[id] = criarObjeto(cena, camadas, id, def)).el;
        return def ? (meus[id] = redeclarar(o, def)).el : o.el;
      },
      herda(id) { const h = cena.herdados[id]; return h ? { ...h.estado, tipo: h.tipo, props: h.props, estado: { ...h.estado }, velocidade: { ...h.velocidade } } : null; },
      video(id, op = {}) {
        const m = cena.midia[id];
        if (!m) throw new Error(`cena ${cena.id}: video "${id}" nao preparado. Cadastre em midia.json e cite o id em dados ou em "midias" da cena no mapa`);
        const vel = op.velocidade ?? 1, entra = op.entra ?? 0;
        const el = NEX.video(op.em || camadas[op.camada || 'frente'], m.ident, { ...op, corte: (op.de ?? 0) - entra * vel, velocidade: vel });
        if (op.som && cena === principal) window.INSERCOES.push({ arquivo: m.arquivo, de: m.de + (op.de ?? 0), no_video: entra, dur: (op.sai ?? cena.dur) - entra, ganho: op.som === true ? 1 : op.som });
        return el;
      },
      esperar(promessa) { esperas.push(promessa); return promessa; },
      // cena em 3D, com o kit de motores/cena3d: monta(p, kit) e a funcao do plano; t em segundos da cena.
      // Na emenda, cada cena tem o seu kit e a sua tela, e a que sai continua de onde estava.
      cena3d(monta, op = {}) {
        const tela = NEX.el('canvas', null, null, camadas[op.camada || 'fundo']), entra = cena === principal, de = entra ? 0 : -cena.dur;
        const id = v => cena.midia[v]?.ident ?? v;         // o video de midia.json, pelo id dele
        return c.esperar(fila3d = fila3d.then(async () => {
          window.CENA3D_CANVAS = tela;
          const kit = await import(`../../cena3d-${entra ? 'a' : 'b'}/cena3d.js`);
          kit.plano(cena.id, de, de + cena.dur, p => {
            const mostra = p.tela, grava = p.pessoa;
            p.tela = o => mostra.call(p, o.video ? { ...o, video: id(o.video) } : o);
            p.pessoa = (v, o) => grava.call(p, id(v), o);
            return monta(p, kit);
          });
          await kit.filme();
        }));
      },
      _meus: meus
    };
    return c;
  }

  function montarCena(cena, inicio, fim) {
    original(cena.id, inicio, fim, (raiz, tl) => {
      raiz.dataset.inicio = '0';                     // quem anota window.EVENTOS soma isto ao tempo da cena
      const c = contexto(cena, raiz, tl);
      const fn = registro[cena.id] || antigas[cena.id] || window.TIPOS[cena.tipo];
      if (!fn) throw new Error(`cena ${cena.id}: nao ha cenas/${cena.id}.js (CENAS['${cena.id}']) nem TIPOS['${cena.tipo}'] na biblioteca`);
      fn(raiz, c);
      for (const id of cena.fica_de_antes) c.objeto(id);                          // o que o mapa mandou ficar e a cena nao pegou segue o embalo
      if (cena.pessoa) {
        if (window.PALCO_PESSOA) window.PALCO_PESSOA(c.camadas.pessoa, c);
        else console.log('[nex] a cena tem pessoa, mas motores/longo/pessoa/palco.js (window.PALCO_PESSOA) nao existe');
      }
      cena.c = c; cena.raiz = raiz;
    });
  }

  // ---------- transicao: a cena que sai fica por cima e vai embora; a que entra ja esta embaixo ----------
  function transicao(a, b, tr) {
    const d = tr.dur, dir = { esquerda: [-1, 0], direita: [1, 0], cima: [0, -1], baixo: [0, 1] }[tr.dir || 'esquerda'];
    a.raiz.style.zIndex = 2;
    const sobre = document.createElement('div'); sobre.id = 'continua'; document.getElementById('palco').appendChild(sobre);
    for (const o of vivos) {
      const continua = vivos.some(v => v.cena === b && v.id === o.id);
      if (o.cena === a && continua) o.caixa.style.display = 'none';                // um objeto so: quem desenha e a cena que entra
      if (o.cena === b && b.herdados[o.id]) { o.sobre = sobre; o.sobreAte = d; }
    }
    NEX.aoQuadro(t => {
      const k = NEX.p(t, 0, d, NEX.E.vai), s = a.raiz.style;
      if (tr.tipo === 'dissolve' || tr.tipo === 'transforma') s.opacity = 1 - k;
      else if (tr.tipo === 'zoom') { s.opacity = 1 - k; s.transform = `scale(${1 + k * .35})`; s.filter = k ? `blur(${k * 16}px)` : ''; }
      else if (tr.tipo === 'cortina') s.clipPath = dir[0] < 0 ? `inset(0 ${k * 100}% 0 0)` : dir[0] > 0 ? `inset(0 0 0 ${k * 100}%)` : dir[1] < 0 ? `inset(0 0 ${k * 100}% 0)` : `inset(${k * 100}% 0 0 0)`;
      else s.transform = `translate(${dir[0] * 1920 * k}px,${dir[1] * 1080 * k}px)`;
    });
    if (tr.tipo !== 'dissolve' && tr.tipo !== 'transforma') window.BORRAO.push([0, d]);
  }

  // ---------- conferencia de texto ----------
  function textos() {
    const palco = document.getElementById('palco'), achados = [];
    const tw = document.createTreeWalker(palco, NodeFilter.SHOW_TEXT);
    for (let n = tw.nextNode(); n; n = tw.nextNode()) {
      const texto = n.textContent.trim(), el = n.parentElement;
      if (texto.length < 2 || !el || el.closest('[data-livre], svg, style')) continue;
      let op = 1, escala = 1;
      for (let p = el; p && p !== palco; p = p.parentElement) {
        const cs = getComputedStyle(p);
        if (cs.visibility === 'hidden' || cs.display === 'none') { op = 0; break; }
        op *= Number(cs.opacity);
        if (cs.transform !== 'none') { const m = new DOMMatrix(cs.transform); escala *= Math.hypot(m.a, m.b); }
      }
      if (op < .5) continue;
      const range = document.createRange(); range.selectNodeContents(n); const r = range.getBoundingClientRect();
      if (!r.width || r.right <= 0 || r.bottom <= 0 || r.left >= 1920 || r.top >= 1080) continue;
      const tam = parseFloat(getComputedStyle(el).fontSize) * escala;
      const reg = tipo => achados.push({ tipo, texto: texto.slice(0, 50), x: Math.round(r.left), y: Math.round(r.top), tam: Math.round(tam) });
      if (tam < 29.5) reg('pequeno');
      if (r.left < 94 || r.top < 62 || r.right > 1826 || r.bottom > 962) reg('fora da area segura');
    }
    return achados;
  }

  async function montar() {
    try {
      variaveis();
      await Promise.all([...document.fonts].map(f => f.load().catch(() => {})));
      // bibliotecas com preparo proprio (fontes e classes) antes de montar
      if (typeof NEXL !== 'undefined' && NEXL.preparar) await NEXL.preparar(P.estilo, P.base_fontes);
      NEX.opcoes({ legenda: false });
      if (P.cenas.length === 2) { const [a, b] = P.cenas; montarCena(a, -a.dur, P.transicao.dur); montarCena(b, 0, b.dur); }
      else montarCena(principal, 0, principal.dur);
      NEX.aoQuadro(t => { for (const o of vivos) pintar(o, o.cena === principal ? t : t + o.cena.dur); });
      NEX.pronto();
      if (P.cenas.length === 2) transicao(P.cenas[0], P.cenas[1], P.transicao);
      await NEXL_ESPERA();
      window.renderAt(0);
      await NEXL_ESPERA();
      window.NEXL_PRONTO = true;
    } catch (e) { window.NEXL_FALHA = e.message; }
  }
  window.NEXL_ESPERA = async () => {
    await Promise.all(esperas.splice(0));
    if (window.NEX_ESPERA) await window.NEX_ESPERA();
    await Promise.all([...document.images].filter(i => i.getAttribute('src') && !i.complete).map(i => i.decode().catch(() => {})));
    await document.fonts.ready;
  };
  return { montar, estados, naTela, textos };
})();

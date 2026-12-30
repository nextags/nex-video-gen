// A pessoa no palco 16:9. E o unico arquivo que a desenha: lugar, entrada e saida, aproximacao nos cortes,
// sombra e luz de contorno (valores de estilo.pessoa) e os pontos para os objetos (rosto, maos, lado livre).
// O motor chama window.PALCO_PESSOA(c.camadas.pessoa, c). A cena pode chamar antes, para usar os pontos:
//     const p = PALCO.montar(c);                      // devolve sempre o mesmo por cena
//     const lugar = p.lugarObjeto(620, 420);          // {x, y, lado} no lado livre
//     c.camadas.atras / c.camadas.frente              // objeto atras ou na frente dela
// Tudo e funcao do tempo: o mesmo t desenha o mesmo quadro.
(() => {
  const L = 1920, A = 1080, FPS = 30;
  const LUGARES = { direita: { cx: 1440, rosto: 250 }, esquerda: { cx: 480, rosto: 250 }, centro: { cx: 960, rosto: 270 } };
  const feitos = new WeakMap();
  let pendentes = [], ligado = false;
  function ligarEspera() {                       // o motor espera os quadros antes de fotografar
    if (ligado) return;
    ligado = true;
    const antes = window.NEX_ESPERA;
    window.NEX_ESPERA = async () => { if (antes) await antes(); await Promise.all(pendentes.splice(0)); };
  }
  const n5 = i => String(i + 1).padStart(5, '0');
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  function dadosDe(c, p) {
    const m = p.medidas;
    if (m && m.cenas && m.cenas[c.id] != null) {          // recorte pronto pela peca da pessoa (nex.py pessoa recortar)
      return { pasta: `midia/${p.midia}`, n: m.n, w: m.largura, h: m.altura, offset: m.cenas[c.id], fundo: m.fundo, medidas: m,
        emendas: (m.emendas || {})[c.id] || [], pedaco: (m.pedacos || {})[c.id] || 0 };
    }
    const k = (window.MIDIA || {})[p.ident || p.midia];    // reserva: quadros preparados pelo motor
    if (!k) throw new Error(`cena ${c.id}: pessoa sem midia. Rode  nex.py pessoa recortar <projeto>`);
    return { pasta: `midia/${p.ident || p.midia}`, n: k.n, w: k.w, h: k.h, offset: 0, fundo: !k.pessoa, medidas: m || {}, emendas: [], pedaco: 0 };
  }

  // onde e de que tamanho a midia fica no palco (x, y = canto; k = escala)
  function geometria(d, lugar, escala) {
    const m = d.medidas, r = m.rosto || [.38, .2, .24, .18], cx = m.caixa || [0, .1, 1, 1];
    const alvo = LUGARES[lugar] || LUGARES.direita;
    let k = alvo.rosto * escala / (r[3] * d.h);
    const cortadaBaixo = cx[3] > .97;
    if (cortadaBaixo) k = Math.min(k, (A - 44) / ((1 - cx[1]) * d.h));                // a cabeca nunca sai por cima
    else k = Math.min(k, (A - 40) / ((cx[3] - cx[1]) * d.h));
    const w = d.w * k, h = d.h * k;
    const x = alvo.cx - (r[0] + r[2] / 2) * w;
    const y = cortadaBaixo ? A - h : A - cx[3] * h;
    return { x, y, k, w, h, rx: (r[0] + r[2] / 2) * w, ry: (r[1] + r[3] / 2) * h, rh: r[3] * h };
  }

  function escolherLado(d, op) {
    if (op.lugar && op.lugar !== 'auto') return op.lugar;
    const aponta = d.medidas.aponta;                        // onde ela olha ou aponta vai o objeto
    if (aponta === 'direita') return 'esquerda';
    if (aponta === 'esquerda') return 'direita';
    return op.lado || 'direita';
  }

  // O corpo sai pela lateral da filmagem? Entao recorte solto mostraria manga rasgada ou corte reto no ar.
  // Ordem: 1. encostada na borda da tela daquele lado; 2. (os dois lados) cartao grande com moldura;
  // 3. recorte solto so com os dois ombros inteiros. Braco de microfone fica na mascara e sai pela borda.
  // o lugar atras dela (nex.py pessoa cenario), quando ele ocupa a tela; no cartao e na moldura ele fica dentro do quadro
  function sala(p) {
    const s = p && p.cenario;
    return s && s.n && !['cartao', 'moldura'].includes(p.modo || 'recorte') && !['cartao'].includes(p.lugar) ? s : null;
  }
  function encaixe(medidas, modo, lugar, cen, deitado) {
    // fundo da propria gravacao, ou corpo cortado dos dois lados num quadro deitado: a tela cheia guarda o enquadramento dela
    const doisLados = medidas && medidas.encosta && medidas.encosta.esquerda && medidas.encosta.direita;
    if (modo === 'recorte' && cen && (cen.nome === 'original' || (cen.n && deitado && doisLados))) {
      const r = (medidas && medidas.rosto) || [.4, .2, .2, .2], x = r[0] + r[2] / 2;
      return { modo: 'cheia', lugar: x < .42 ? 'esquerda' : x > .58 ? 'direita' : 'centro', borda: null };
    }
    const cx = (medidas && medidas.caixa) || [.1, 0, .9, 1];
    const e = (medidas && medidas.encosta) || { esquerda: cx[0] < .012, direita: cx[2] > .988 };
    if (modo !== 'recorte' || (!e.esquerda && !e.direita)) return { modo, lugar, borda: null };
    if (e.esquerda && e.direita) return { modo: 'moldura', lugar, borda: null };
    const lado = e.esquerda ? 'esquerda' : 'direita';
    return { modo, lugar: lado, borda: lado };
  }

  function moldura(d, lugar, escala) {
    let h = Math.min(896, 860 * escala), w = h * d.w / d.h;
    const max = 1040 * Math.min(1, escala);
    if (w > max) { h *= max / w; w = max; }
    const r = d.medidas.rosto || [.38, .2, .24, .18], cx = (LUGARES[lugar] || LUGARES.direita).cx;
    return { x: clamp(cx - w / 2, 96, L - 96 - w), y: clamp(512 - h / 2, 64, A - 120 - h), w, h,
      rx: (r[0] + r[2] / 2) * w, ry: (r[1] + r[3] / 2) * h };
  }

  function sombraCss(s, luzNaEsquerda) {
    if (s === false || s === 'nenhuma') return '';
    if (typeof s === 'string') return `drop-shadow(${s})`;
    const o = { x: luzNaEsquerda ? 16 : -16, y: 14, desfoque: 36, cor: 'rgba(0,0,0,.34)', ...(s || {}) };
    return `drop-shadow(${o.x}px ${o.y}px ${o.desfoque}px ${o.cor})`;
  }

  function montar(a, b) {
    const c = b || (a && a.camadas ? a : null);
    const camada = b ? a : c.camadas.pessoa;
    if (!c || !c.pessoa) return null;
    if (feitos.has(c)) return feitos.get(c);
    ligarEspera();
    const estilo = (c.estilo && c.estilo.pessoa) || {};
    const op = { ...estilo, ...c.pessoa };
    const d = dadosDe(c, c.pessoa);
    let modo = op.modo || 'recorte', lugar = op.lugar;
    if (lugar === 'cheia' || lugar === 'cartao') { modo = lugar; lugar = 'auto'; }
    lugar = escolherLado(d, { ...op, lugar });
    const cen = c.pessoa.cenario || null, noLugar = cen && cen.n ? cen : null;
    const enc = encaixe(d.medidas, modo, lugar, cen, d.w >= d.h);
    if (enc.modo === 'moldura' || enc.borda) console.log(`[nex] cena ${c.id}: o corpo encosta na lateral da filmagem; ` +
      (enc.modo === 'moldura' ? 'uso um cartao com moldura' : `encosto na borda ${enc.borda}`));
    modo = enc.modo;
    lugar = enc.lugar;
    const escala = op.escala || 1;
    const tema = c.temaDados || {};
    const raiz = NEX.el('div', 'nx-pessoa-palco', null, camada);
    raiz.style.cssText = 'position:absolute;left:0;top:0;width:1920px;height:1080px';
    const caixa = NEX.el('div', null, null, raiz);
    caixa.style.cssText = 'position:absolute;left:0;top:0';
    const imagens = new Map();
    const carregar = src => {
      let e = imagens.get(src);
      if (!e) {
        const img = new Image();
        img.src = src;
        e = { img, pronta: img.decode().catch(() => { throw new Error('quadro da pessoa nao carregou: ' + src); }) };
        imagens.set(src, e);
        if (imagens.size > 20) imagens.delete(imagens.keys().next().value);
      }
      return e;
    };

    // ---- a caixa onde ela e desenhada, por modo ----
    let g, cv, tela, rim, rimCtx, fundoCv = null, lugarCv = null;
    const novoCanvas = (pai, w, h) => { const e = NEX.el('canvas', null, null, pai); e.width = Math.round(w); e.height = Math.round(h); e.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px`; return e; };
    if (modo === 'moldura') {
      const est = { raio: 28, borda: '8px solid rgba(255,255,255,.94)', sombra: '0 30px 70px rgba(0,0,0,.38)', fundo: '#1b2029',
        ...((c.estilo || {}).cartao || {}), ...(op.moldura || {}) };
      g = moldura(d, lugar, escala);
      Object.assign(caixa.style, { left: g.x + 'px', top: g.y + 'px', width: g.w + 'px', height: g.h + 'px', boxSizing: 'content-box',
        borderRadius: (est.raio ?? 28) + 'px', overflow: 'hidden', background: typeof est.fundo === 'string' ? est.fundo : '#1b2029',
        border: typeof est.borda === 'string' ? est.borda : '', boxShadow: typeof est.sombra === 'string' ? est.sombra : '0 30px 70px rgba(0,0,0,.38)' });
      cv = novoCanvas(caixa, g.w, g.h);
    } else if (modo === 'cartao') {
      const cart = { w: 430, h: 500, raio: 30, borda: '6px solid rgba(255,255,255,.92)', sombra: '0 24px 60px rgba(0,0,0,.35)',
        ...((c.estilo || {}).cartao || {}), ...(op.cartao || {}) };
      const x = op.lugar === 'esquerda' ? 96 : L - 96 - cart.w, y = A - 120 - cart.h;
      g = { x, y, w: cart.w, h: cart.h };
      Object.assign(caixa.style, { width: cart.w + 'px', height: cart.h + 'px', borderRadius: (cart.raio ?? 30) + 'px', overflow: 'hidden',
        border: typeof cart.borda === 'string' ? cart.borda : '', boxShadow: typeof cart.sombra === 'string' ? cart.sombra : '0 24px 60px rgba(0,0,0,.35)' });
      cv = novoCanvas(caixa, cart.w, cart.h);
    } else if (modo === 'cheia') {
      const deitado = d.w >= d.h;
      if (!noLugar) fundoCv = novoCanvas(caixa, L, A);
      if (!deitado && fundoCv) { fundoCv.style.filter = 'blur(34px) brightness(.55)'; fundoCv.style.transform = 'scale(1.08)'; }
      g = deitado ? { x: 0, y: 0, w: L, h: A } : (() => {
        const q = geometria(d, 'centro', escala * 1.15);
        return { ...q, x: L / 2 - q.rx };
      })();
      if (noLugar && deitado) {                                 // o mesmo enquadramento da gravacao, no lugar novo
        const k = Math.max(L / d.w, A / d.h), r = d.medidas.rosto || [.38, .2, .24, .18], w = d.w * k, h = d.h * k;
        g = { x: (L - w) / 2, y: (A - h) * .3, w, h, rx: (r[0] + r[2] / 2) * w, ry: (r[1] + r[3] / 2) * h };
      }
      if (!deitado || noLugar) { cv = novoCanvas(caixa, g.w, g.h); cv.style.left = g.x + 'px'; cv.style.top = g.y + 'px'; }
    } else {
      g = geometria(d, lugar, escala);
      if (enc.borda) g.x = enc.borda === 'esquerda' ? 0 : L - g.w;         // a borda da filmagem coincide com a da tela
      cv = novoCanvas(caixa, g.w, g.h);
      Object.assign(cv.style, { left: g.x + 'px', top: g.y + 'px' });
    }
    if (cv) tela = cv.getContext('2d');
    if (noLugar && (modo === 'recorte' || modo === 'cheia')) {   // embaixo dos objetos de tras, em cima da cor do tema
      const el = NEX.el('div', 'nx-lugar', null, c.camadas.fundo.parentNode);
      el.style.cssText = 'position:absolute;inset:0;overflow:hidden';
      c.camadas.fundo.after(el);
      lugarCv = novoCanvas(el, L, A);
    }

    // a luz vem do lado do conteudo
    // no lugar novo a borda so ganha um fio da luz dele, como a gravacao teria; na cor do tema ela separa a pessoa do fundo
    const pedida = noLugar ? c.pessoa.contorno : op.contorno;
    const luz = pedida === false ? null : { ...(noLugar ? { cor: noLugar.cor_luz, largura: 4, forca: .16, lado: noLugar.luz } : { cor: tema.contorno || tema.destaque || '#ffffff', largura: 7, forca: .45 }),
      ...(typeof pedida === 'object' ? pedida : {}) };
    const sombra = noLugar ? '' : null;                          // parede longe nao recebe sombra
    const luzNaEsquerda = luz && luz.lado ? luz.lado === 'esquerda' : lugar !== 'esquerda';
    if (modo === 'recorte') caixa.style.filter = sombra ?? sombraCss(op.sombra, luzNaEsquerda);
    if (luz && cv && (modo === 'recorte' || (noLugar && modo === 'cheia'))) { rim = document.createElement('canvas'); rim.width = cv.width; rim.height = cv.height; rimCtx = rim.getContext('2d'); }

    const cobre = (ctx, im, w, h) => { const k = Math.max(w / im.naturalWidth, h / im.naturalHeight); ctx.drawImage(im, (w - im.naturalWidth * k) / 2, (h - im.naturalHeight * k) / 2, im.naturalWidth * k, im.naturalHeight * k); };
    const tinta = noLugar && cv ? document.createElement('canvas') : null;
    function aquecer() {                                         // um pouco da luz do lugar na pessoa, sem pintar o que esta em volta
      tinta.width = cv.width; tinta.height = cv.height;
      const k = tinta.getContext('2d');
      k.drawImage(cv, 0, 0);
      k.globalCompositeOperation = 'soft-light';
      k.fillStyle = noLugar.cor_luz;
      k.fillRect(0, 0, cv.width, cv.height);
      tela.globalCompositeOperation = 'source-atop';
      tela.globalAlpha = op.ambiente ?? .14;
      tela.drawImage(tinta, 0, 0);
      tela.globalAlpha = 1;
      tela.globalCompositeOperation = 'source-over';
    }
    function aquecerSobre(lugarImg) {                            // no cartao, o lugar entra por tras dela no proprio quadro
      aquecer();
      tela.globalCompositeOperation = 'destination-over';
      cobre(tela, lugarImg, cv.width, cv.height);
      tela.globalCompositeOperation = 'source-over';
    }
    function pintar(img, fundo, lugarImg) {
      if (lugarCv && lugarImg) cobre(lugarCv.getContext('2d'), lugarImg, L, A);
      if (modo === 'cheia' && fundo && fundoCv) {
        const f = fundoCv.getContext('2d'), k = Math.max(L / fundo.naturalWidth, A / fundo.naturalHeight);
        f.drawImage(fundo, (L - fundo.naturalWidth * k) / 2, (A - fundo.naturalHeight * k) * .3, fundo.naturalWidth * k, fundo.naturalHeight * k);
      }
      if (!tela || (!img && !fundo)) return;
      tela.clearRect(0, 0, cv.width, cv.height);
      if (modo === 'moldura') {
        if (lugarImg) { tela.drawImage(img, 0, 0, cv.width, cv.height); aquecerSobre(lugarImg); return; }
        tela.drawImage(fundo || img, 0, 0, cv.width, cv.height);
        return;
      }
      if (modo === 'cartao') {
        const m = d.medidas.rosto || [.38, .2, .24, .18], W = img.naturalWidth, H = img.naturalHeight;
        const alto = Math.min(H, Math.max(m[3] * H * 3.1, 2)), largo = Math.min(W, alto * cv.width / cv.height), al = largo * cv.height / cv.width;
        tela.drawImage(img, clamp((m[0] + m[2] / 2) * W - largo / 2, 0, W - largo), clamp((m[1] + m[3] / 2) * H - al * .4, 0, H - al), largo, al, 0, 0, cv.width, cv.height);
        if (lugarImg) aquecerSobre(lugarImg);
        return;
      }
      tela.globalCompositeOperation = 'source-over';
      tela.drawImage(img, 0, 0, cv.width, cv.height);
      if (!rim) { if (noLugar) aquecer(); return; }
      fio(img, luz.cor, luz.forca, luz.largura);
      if (noLugar) { fio(img, '#3f69b5', luz.forca / 3.5, luz.largura, true); aquecer(); return; }      // do outro lado, a sombra azul-marinho
      tela.globalCompositeOperation = 'source-atop';
      tela.globalAlpha = op.ambiente ?? .05;                     // um pouco da cor do fundo na pessoa
      const bg = Array.isArray(tema.fundo) ? tema.fundo[1] || tema.fundo[0] : tema.fundo;
      if (typeof bg === 'string') { tela.fillStyle = bg; tela.fillRect(0, 0, cv.width, cv.height); }
      tela.globalAlpha = 1;
      tela.globalCompositeOperation = 'source-over';
    }
    function fio(img, cor, forca, largura, oposto) {             // um fio de luz na borda, do lado de onde a luz vem
      const dx = largura * (luzNaEsquerda !== !!oposto ? 1 : -1);
      rimCtx.globalCompositeOperation = 'source-over';
      rimCtx.clearRect(0, 0, rim.width, rim.height);
      rimCtx.drawImage(img, 0, 0, rim.width, rim.height);
      rimCtx.globalCompositeOperation = 'destination-out';
      rimCtx.filter = `blur(${largura * .6}px)`;
      rimCtx.drawImage(img, dx, largura * .4, rim.width, rim.height);
      rimCtx.filter = 'none';
      rimCtx.globalCompositeOperation = 'source-in';
      rimCtx.fillStyle = cor;
      rimCtx.fillRect(0, 0, rim.width, rim.height);
      const m = d.medidas.caixa || [0, 0, 1, 1];              // borda da filmagem nao ganha luz
      rimCtx.globalCompositeOperation = 'destination-out';
      if (m[0] < .015) rimCtx.fillRect(0, 0, largura * 3, rim.height);
      if (m[2] > .985) rimCtx.fillRect(rim.width - largura * 3, 0, largura * 3, rim.height);
      if (m[3] > .97) rimCtx.fillRect(0, rim.height - largura * 3, rim.width, largura * 3);
      tela.globalCompositeOperation = 'source-atop';
      tela.globalAlpha = forca;
      tela.drawImage(rim, 0, 0);
      tela.globalAlpha = 1;
      tela.globalCompositeOperation = 'source-over';
    }

    // ---- movimento ----
    const dur = c.dur, dEnt = op.duracao_entrada || .5, dSai = .36;
    const deLado = v => v === true ? (lugar === 'esquerda' ? 'esquerda' : 'direita') : v || null;
    const entra = deLado(op.entra), sai = deLado(op.sai);
    const desloc = lado => {
      if (lado === 'baixo') return [0, A - Math.min(g.y || 0, A - 200) + 40];
      return lado === 'esquerda' ? [-(g.x + g.w + 60), 0] : [L - g.x + 60, 0];
    };
    const vem = op.vem_de && op.vem_de !== lugar && modo === 'recorte' && !enc.borda ? geometria(d, op.vem_de, escala) : null;
    const zoom = modo === 'cartao' || modo === 'moldura' || op.aproxima === false ? 1 : 1 + (typeof op.aproxima === 'number' ? op.aproxima - 1 : Math.min(d.w, d.h) >= 1080 ? .12 : .08);
    if (entra) { NEX.borrar(camada, 0, dEnt * .7); NEX.som(camada, 0, 'whoosh', .3, entra === 'esquerda' ? -.4 : .4); }
    if (sai) { NEX.borrar(camada, dur - dSai, dSai); NEX.som(camada, dur - dSai, 'swish', .3, sai === 'esquerda' ? -.4 : .4); }
    if (vem) NEX.borrar(camada, 0, dEnt * .7);

    const quadro = t => clamp(d.offset + Math.round(t * FPS), 0, d.n - 1);
    const aproximacao = t => ((d.pedaco + d.emendas.filter(e => e <= t + 1e-4).length) % 2 ? zoom : 1);
    function posicao(t) {
      let x = 0, y = 0, blur = 0;
      if (entra) { const k = NEX.p(t, 0, dEnt, NEX.E.forte), [ox, oy] = desloc(entra); x += ox * (1 - k); y += oy * (1 - k); blur += (1 - NEX.p(t, 0, dEnt * .6)) * 14; }
      if (sai) { const k = NEX.p(t, dur - dSai, dSai, NEX.E.entra), [ox, oy] = desloc(sai); x += ox * k; y += oy * k; blur += k * 14; }
      if (vem) { const k = NEX.p(t, 0, dEnt, NEX.E.vai); x += (vem.x - g.x) * (1 - k); blur += Math.sin(Math.PI * k) * 9; }
      return { x, y, blur, s: aproximacao(t) };
    }
    NEX.aoTempo(caixa, t => {
      const i = quadro(t), q = posicao(t);
      const solta = modo === 'cartao' || modo === 'moldura';
      const orig = [g.x || 0, g.y || 0];
      const zx = modo === 'recorte' ? g.x + g.rx : modo === 'cheia' ? L / 2 : 0, zy = modo === 'recorte' ? g.y + g.ry : A * .38;
      if (solta) Object.assign(caixa.style, { left: orig[0] + 'px', top: orig[1] + 'px' });
      caixa.style.transformOrigin = solta ? '50% 100%' : `${zx}px ${zy}px`;
      if (modo === 'recorte') Object.assign(caixa.style, { width: L + 'px', height: A + 'px' });
      caixa.style.transform = `translate(${q.x}px,${q.y}px) scale(${q.s})`;
      if (lugarCv) { lugarCv.style.transformOrigin = `${zx}px ${zy}px`; lugarCv.style.transform = `scale(${q.s})`; }      // a camera chega: o lugar chega junto
      caixa.style.filter = [modo === 'recorte' ? sombra ?? sombraCss(op.sombra, luzNaEsquerda) : '', q.blur > .4 ? `blur(${q.blur}px)` : ''].join(' ').trim() || 'none';
      const usaRecorte = noLugar || modo === 'recorte' || (modo === 'cheia' && d.w < d.h);
      const usaFundo = !noLugar && modo !== 'recorte' && d.fundo;
      const semFundo = modo === 'moldura' && !d.fundo;                    // moldura sem o fundo original: recorte sobre cor
      if (!noLugar && modo !== 'recorte' && modo !== 'moldura' && !d.fundo) throw new Error(`cena ${c.id}: o modo "${modo}" precisa do fundo: ponha "modo" no mapa e rode  nex.py pessoa recortar  de novo`);
      const p = usaRecorte || semFundo ? carregar(`${d.pasta}/p/${n5(i)}.webp`) : null;
      const f = usaFundo ? carregar(`${d.pasta}/f/${n5(i)}.jpg`) : null;
      const v = noLugar ? carregar(`midia/_cenario/${n5(i % noLugar.n)}.jpg`) : null;
      pendentes.push(Promise.all([p && p.pronta, f && f.pronta, v && v.pronta]).then(() => {
        if (v) pintar(p.img, null, v.img);
        else if (modo === 'moldura') pintar(p && p.img, f && f.img);
        else if (modo === 'cartao') pintar(f.img);
        else if (modo === 'cheia' && !usaRecorte) pintar(null, f.img);
        else pintar(p.img, f && f.img);
      }));
    });

    // ---- pontos para a cena ----
    const amostraEm = t => {
      const i = quadro(t), lista = (d.medidas.amostras || []);
      let melhor = null;
      for (const s of lista) if (!melhor || Math.abs(s.q - i) < Math.abs(melhor.q - i)) melhor = s;
      return melhor;
    };
    const noPalco = (fx, fy, t) => {                              // fracao do quadro da midia -> pixel do palco
      if (modo !== 'recorte') return { x: g.x + fx * g.w, y: g.y + fy * g.h };
      const q = posicao(t), px = g.x + fx * g.w, py = g.y + fy * g.h, ox = g.x + g.rx, oy = g.y + g.ry;
      return { x: ox + (px - ox) * q.s + q.x, y: oy + (py - oy) * q.s + q.y };
    };
    const corpo = () => {
      if (modo === 'cartao' || modo === 'moldura') return { x0: g.x, y0: g.y, x1: g.x + g.w, y1: g.y + g.h };
      const b = d.medidas.caixa || [0, 0, 1, 1];
      return { x0: g.x + b[0] * g.w, y0: g.y + b[1] * g.h, x1: g.x + b[2] * g.w, y1: g.y + b[3] * g.h };
    };
    const ladoLivre = modo === 'cartao' ? (op.lugar === 'esquerda' ? 'direita' : 'esquerda')
      : modo === 'moldura' && lugar === 'centro' ? d.medidas.aponta || 'esquerda' : lugar === 'esquerda' ? 'direita' : lugar === 'direita' ? 'esquerda'
      : d.medidas.aponta || 'esquerda';
    const api = {
      el: raiz, modo, lugar, ladoLivre,
      /** caixa do palco que ela ocupa: {x0,y0,x1,y1} */
      area: corpo,
      /** 'rosto' | 'mao' | 'ombro' no segundo t da cena -> {x, y} (mao: null se nao aparece) */
      ponto(nome, t = 0) {
        const s = amostraEm(t), r = (s && s.rosto) || d.medidas.rosto || [.38, .2, .24, .18];
        if (nome === 'rosto') return noPalco(r[0] + r[2] / 2, r[1] + r[3] / 2, t);
        if (nome === 'ombro') return noPalco(r[0] + r[2] / 2 + (ladoLivre === 'esquerda' ? -r[2] : r[2]), r[1] + r[3] * 1.7, t);
        if (nome === 'mao') {
          const m = s && s.maos && s.maos.slice().sort((p, q) => p[1] - q[1])[0];
          return m ? noPalco(m[0], m[1], t) : null;
        }
        throw new Error('PALCO.ponto: use rosto, mao ou ombro');
      },
      /** onde por um objeto de w x h sem cobrir o rosto: no lado livre, na altura da mao se ela estiver levantada */
      lugarObjeto(w, h, t = 0) {
        const a = corpo(), esq = ladoLivre === 'esquerda';
        const de = esq ? 96 : Math.max(96, a.x1 - 40), ate = esq ? Math.min(L - 96, a.x0 + 40) : L - 96;
        const mao = api.ponto('mao', t);
        const meioY = mao && mao.y < 860 ? mao.y : 500;
        return { x: ate - de >= w ? de + (ate - de - w) / 2 : esq ? 96 : L - 96 - w, y: clamp(meioY - h / 2, 64, A - 120 - h),
          lado: ladoLivre, cabe: ate - de >= w, larguraMax: Math.max(0, ate - de) };
      }
    };
    feitos.set(c, api);
    return api;
  }

  window.PALCO = { montar, LUGARES, geometria, encaixe, moldura, sala };
  window.PALCO_PESSOA = (camada, c) => montar(camada, c);
})();

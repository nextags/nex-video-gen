/* Biblioteca "estudio-claro": o que todos os tipos de cena usam. Tudo e funcao do tempo (mesmo t = mesmo quadro).
   Tipos: TIPOS.<nome> = NEXL.tipo((raiz, c) => {...})  ·  objeto que atravessa cenas: OBJETOS['cartao-vivo'].
   O motor entrega c = {id, dur, dados, estilo, tema, palavras, quando, camadas, objeto, tl | a}. */
window.TIPOS = window.TIPOS || {};
window.OBJETOS = window.OBJETOS || {};
window.SONS = window.SONS || [];
window.BORRAO = window.BORRAO || [];
const NEXL = (() => {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  let EST = null, BASE = '';
  const AQUI = (document.currentScript && document.currentScript.src || '').replace(/[^/]*$/, '');

  /* le o estilo.json do contrato 8 (temas, tipografia, grade, profundidade, texturas, camera, movimento, som) em forma
     curta ou completa: fundo "#cor" ou [claro, escuro]; cartao "#cor" ou objeto; sombra CSS ou {cor, forca};
     familia sem arquivo usa a fonte da biblioteca de mesmo nome, ou a do sistema. */
  const hex = c => { const m = /^#?([0-9a-f]{6})$/i.exec(c || ''); return m ? [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16)) : [128, 128, 128]; };
  const mistura = (a, b, k) => '#' + hex(a).map((v, i) => Math.round(lerp(v, hex(b)[i], k)).toString(16).padStart(2, '0')).join('');
  const claro = c => { const [r, g, b] = hex(c); return .299 * r + .587 * g + .114 * b > 140; };
  const FONTES = { 'inter': 'fontes/Inter.ttf', 'instrument serif italic': 'fontes/InstrumentSerif-Italic.ttf', 'instrument serif': 'fontes/InstrumentSerif-Italic.ttf', 'poppins': 'fontes/Poppins-Bold.ttf', 'lora italic': 'fontes/Lora-Italic-Variable.ttf', 'lora': 'fontes/Lora-Italic-Variable.ttf' };
  function normalizar(e) {
    for (const n in e.temas) { const T = e.temas[n];
      if (typeof T.fundo === 'string') T.fundo = claro(T.fundo) ? [mistura(T.fundo, '#ffffff', .4), mistura(T.fundo, '#5a5040', .07)] : [mistura(T.fundo, '#ffffff', .07), mistura(T.fundo, '#000000', .34)];
      if (!T.cartao || typeof T.cartao === 'string') T.cartao = { cor: T.cartao || (claro(T.fundo[0]) ? '#ffffff' : '#1d1f26') };
      const k = T.cartao, c = claro(k.cor);
      k.texto = k.texto || (c ? '#14151a' : '#f0f2f6'); k.cor2 = k.cor2 || mistura(k.cor, k.texto, .06); k.suave = k.suave || mistura(k.texto, k.cor, .5);
      k.borda = k.borda || (c ? 'rgba(20,30,60,.07)' : 'rgba(255,255,255,.1)');
      k.destaque = k.destaque || (Math.abs(hex(T.destaque).reduce((s, v) => s + v, 0) - hex(k.cor).reduce((s, v) => s + v, 0)) > 210 ? T.destaque : mistura(T.destaque, c ? '#000000' : '#ffffff', .45));
      if (typeof T.sombra === 'string') { const m = T.sombra.match(/rgba?\(([^)]+)\)/), v = m ? m[1].split(',').map(Number) : [30, 42, 78, .17]; T.sombra = { cor: v.slice(0, 3).join(','), forca: v[3] ?? .17 }; }
      T.sombra = T.sombra || { cor: '30,42,78', forca: .17 }; T.bolha = T.bolha || (claro(T.fundo[0]) ? 'rgba(255,255,255,.13)' : 'rgba(255,255,255,.06)');
    }
    const f = e.tipografia = e.tipografia || {};
    for (const [n, fam, peso, esp] of [['titulo', 'Inter', 800, '-0.038em'], ['texto', 'Inter', 550, '-0.012em'], ['enfase', 'Instrument Serif Italic', 400, '-0.012em'], ['codigo', 'Menlo', 400, '0']]) {
      const x = f[n] = Object.assign({ familia: fam, peso, espaco: esp }, f[n]);
      x.arquivo = x.arquivo || FONTES[String(x.familia).toLowerCase()];
      if (n === 'enfase') x.escala = x.escala || (x.arquivo && x.arquivo.includes('Instrument') ? 1.14 : 1.05);
    }
    const g = e.grade || {}, tx = e.texturas || {};
    e.profundidade = Object.assign({ raio: g.raio ?? 30, vinheta: tx.vinheta ?? .15, luz: 0 }, e.profundidade);
    e.texturas = Object.assign({ grao: .035 }, tx);
    e.camera = Object.assign({ forca: e.camera && e.camera.deriva === false ? 0 : 1 }, e.camera);
    e.movimento = Object.assign({ amortecimento: .78, duracao: .65, borrao: true }, e.movimento);
    e.som = Object.assign({ ganho_efeitos: 1, permitidos: [] }, e.som);
    e.apoio = e.apoio || ['#7a63d8', '#f29d1f', '#e4573d', '#1ea97c', '#2f9fd8']; e.positivo = e.positivo || '#1c9a5b';
    return e;
  }
  /* tema pelo nome; se o canal nao tem esse nome, pelo papel (funcao) equivalente */
  function tema(n, e = EST) {
    const t = e.temas; if (t[n]) return t[n];
    const papeis = { creme: ['explica'], escuro: ['abertura', 'clima'], preto: ['abertura', 'clima'], clima: ['clima', 'capitulo'], azul: ['capitulo'], vermelho: ['falha', 'atencao'], falha: ['falha', 'atencao'] }[n] || [];
    for (const p2 of papeis) for (const k in t) if (t[k].funcao === p2) return t[k];
    return t.creme || Object.values(t)[0];
  }
  const E = {
    linear: k => k,
    sai: k => 1 - Math.pow(1 - k, 4),
    entra: k => k * k * k,
    vai: k => k < .5 ? 8 * k * k * k * k : 1 - Math.pow(-2 * k + 2, 4) / 2,
    mola: k => { if (k >= 1) return 1; const z = EST ? EST.movimento.amortecimento : .78, w = 11.5, wd = w * Math.sqrt(1 - z * z);
      return 1 - Math.exp(-z * w * k) * (Math.cos(wd * k) + z * w / wd * Math.sin(wd * k)); },
    antecipa: k => k * k * (2.9 * k - 1.9),
    recua: k => { if (k < .18) return -.035 * Math.sin(Math.PI * k / .18); const q = (k - .18) / .82; return q < .5 ? 8 * q ** 4 : 1 - Math.pow(-2 * q + 2, 4) / 2; }
  };
  const p = (t, t0, d = .5, e = E.sai) => t <= t0 ? 0 : t >= t0 + d ? 1 : e((t - t0) / d);
  const sorte = (s = 7) => () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  const norm = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\w]/g, '').toLowerCase();
  const el = (cls, pai, html, css) => { const e = document.createElement('div'); if (cls) e.className = cls; if (html != null) e.innerHTML = html; if (css) Object.assign(e.style, css); if (pai) pai.appendChild(e); return e; };
  const caixa = (pai, x, y, w, h, cls = '', html) => el(cls, pai, html, { position: 'absolute', left: x + 'px', top: y + 'px', width: w == null ? 'auto' : w + 'px', height: h == null ? 'auto' : h + 'px' });
  function por(e, { x = 0, y = 0, z = 0, s = 1, sx = 1, sy = 1, r = 0, rx = 0, ry = 0, o = 1, blur = 0, persp = 0, filtro = '' } = {}) {
    e.style.transform = `${persp ? `perspective(${persp}px) ` : ''}translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,${z.toFixed(1)}px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) rotate(${r.toFixed(2)}deg) scale(${(s * sx).toFixed(4)},${(s * sy).toFixed(4)})`;
    e.style.opacity = o; e.style.visibility = o <= .002 ? 'hidden' : '';
    e.style.filter = (blur > .35 ? `blur(${blur.toFixed(1)}px) ` : '') + filtro;
  }
  /* sombra que responde a altura do objeto */
  const sombra = (h, T) => { const c = T.sombra.cor, f = T.sombra.forca;
    return `0 0 0 1px ${T.cartao.borda}, 0 ${(2 + h * 3).toFixed(1)}px ${(5 + h * 6).toFixed(1)}px rgba(${c},${(f * .45).toFixed(3)}), 0 ${(10 + h * 34).toFixed(0)}px ${(24 + h * 66).toFixed(0)}px rgba(${c},${f})`; };
  const vars = (e, T) => { const k = T.cartao, s = e.style;
    s.setProperty('--tx', T.texto); s.setProperty('--dq', T.destaque); s.setProperty('--cb', k.cor); s.setProperty('--cb2', k.cor2);
    s.setProperty('--ctx', k.texto); s.setProperty('--sv', k.suave); s.setProperty('--cdq', k.destaque); };

  /* fontes e classes comuns; chame uma vez antes de montar as cenas (devolve promessa das fontes) */
  function preparar(estilo, base = '') {
    if (EST) return Promise.resolve();
    EST = normalizar(estilo); BASE = base;
    const f = EST.tipografia;
    let s = '';
    for (const n in f) if (f[n].arquivo) s += `@font-face{font-family:'${f[n].familia}';src:url('${BASE}${f[n].arquivo}');font-weight:100 900;}`;
    s += `.nl{font-family:'${f.texto.familia}',sans-serif;font-weight:${f.texto.peso};letter-spacing:${f.texto.espaco};-webkit-font-smoothing:antialiased;font-optical-sizing:auto;color:var(--tx)}
.nl div{box-sizing:border-box}
.camada{position:absolute;inset:0}
.cartao{background:var(--cb);color:var(--ctx);border-radius:${EST.profundidade.raio}px;overflow:hidden}
.luz{position:absolute;top:-10%;bottom:-10%;left:0;width:34%;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(255,255,255,.6),transparent);mix-blend-mode:soft-light;opacity:0}
.titulo{font-family:'${f.titulo.familia}';font-weight:${f.titulo.peso};letter-spacing:${f.titulo.espaco};color:var(--tx)}
.titulo .pal{display:inline-block;transform-origin:50% 80%}
.titulo .enf{font-family:'${f.enfase.familia}';font-weight:${f.enfase.peso};font-style:italic;color:var(--dq);font-size:${f.enfase.escala || 1}em;letter-spacing:${f.enfase.espaco};padding:0 .05em}
.traco{background:var(--dq);border-radius:9px;transform-origin:0 50%}
.enfase{font-family:'${f.enfase.familia}';font-weight:${f.enfase.peso};font-style:italic}
.forte{font-family:'${f.titulo.familia}';font-weight:${f.titulo.peso};letter-spacing:${f.titulo.espaco}}
.codigo{font-family:'${f.codigo.familia}',monospace;letter-spacing:0}
.suave{color:var(--sv)}
.pilula{display:inline-flex;align-items:center;gap:14px;white-space:nowrap;background:var(--cb);color:var(--ctx);border-radius:99px;padding:13px 30px;font-size:30px;font-weight:750;box-shadow:0 2px 6px rgba(20,20,40,.1),0 16px 40px rgba(20,20,40,.14)}
.pilula.cheia{background:var(--cdq);color:var(--cb)}
.caret{display:inline-block;width:3px;height:1.05em;background:var(--cdq);vertical-align:-.17em;margin-left:3px;border-radius:3px}
.abs{position:absolute}`;
    const st = document.createElement('style'); st.textContent = s; document.head.appendChild(st);
    return Promise.all(Object.values(f).filter(x => x.arquivo).map(x => document.fonts.load(`${x.peso} 40px '${x.familia}'`))).then(() => document.fonts.ready);
  }
  function ruido() { if (ruido.u) return ruido.u; const cv = document.createElement('canvas'); cv.width = cv.height = 220; const g = cv.getContext('2d'), d = g.createImageData(220, 220), r = sorte(99);
    for (let i = 0; i < d.data.length; i += 4) { const v = r() * 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); return (ruido.u = cv.toDataURL()); }

  const icones = {
    estrela: '<path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6-5.4-3-5.4 3 1.2-6-4.5-4.2 6.1-.7z"/>',
    revisar: '<path d="M20 11a8 8 0 1 0-2.3 6.3"/><path d="M20 5v6h-6"/>',
    testar: '<path d="M9 11.5l2.5 2.5L21 4.5"/><path d="M20 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h10"/>',
    dormir: '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z"/>',
    relogio: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    livro: '<path d="M12 6c-2-1.6-5-2-8-1.4V19c3-.6 6-.2 8 1.4 2-1.6 5-2 8-1.4V4.6C17 4 14 4.4 12 6z"/><path d="M12 6v14"/>',
    ideia: '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
    pasta: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    alerta: '<path d="M12 4L2.5 20h19z"/><path d="M12 10v4.5M12 17.3v.2"/>',
    seta: '<path d="M4 12h15M13 6l6 6-6 6"/>',
    faisca: '<path d="M12 3v5M12 16v5M3 12h5M16 12h5M6 6l3 3M15 15l3 3M18 6l-3 3M9 15l-3 3"/>'
  };
  const icone = (nome, cor, tam = 72) => `<svg width="${tam}" height="${tam}" viewBox="0 0 24 24" fill="none" stroke="${cor || 'currentColor'}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${icones[nome] || icones.estrela}</svg>`;

  /* ---------- protagonista: um cartao que atravessa o video e vira outras coisas ----------
     Estado (todo em dados, o motor pode grava-lo na emenda): x,y = centro · w,h · raio · giro · escala · elev · o
     · face {forma:'midia'|'campo'|'capitulo'|'etiqueta', ...} · digitado (letras) · clique (0..1) · foco (0..1 = desfocado ao fundo)
     Chave: {t, dur, ease, arco, ...estado} = a partir de t, vai para este estado em `dur` segundos. */
  /* folha de anotacoes (720 x 405): o que a fala chama de materia. desenha(lido 0..n passadas, grifo 0..1, apaga 0..1) */
  function nota(pai, { titulo = 'Anotações', linhas = [], cor = '#1d2b4a' } = {}) {
    const base = el('abs', pai, null, { left: 0, top: 0, width: '720px', height: '405px', background: 'linear-gradient(160deg,#fdfaf1,#f1e9d2)', overflow: 'hidden' });
    el('abs', base, '', { left: '70px', top: 0, width: '3px', height: '405px', background: '#e58f8f' });
    el('abs forte', base, titulo, { left: '98px', top: '30px', fontSize: '50px', color: cor, whiteSpace: 'nowrap' });
    const L = linhas.map((tx, i) => { const y = 118 + i * 66;
      el('abs', base, '', { left: 0, top: y + 54 + 'px', width: '720px', height: '2px', background: '#c3d0e6' });
      const m = el('abs', base, '', { left: '94px', top: y + 8 + 'px', height: '46px', width: 0, background: '#ffd93d', opacity: .8, borderRadius: '6px' });
      const s = el('abs enfase', base, tx, { left: '100px', top: y + 'px', fontSize: '44px', color: '#27334f', whiteSpace: 'nowrap' });
      const r = el('abs', base, '', { left: '100px', top: y + 52 + 'px', height: '6px', width: 0, borderRadius: '6px', background: '#0b64d8' });
      return { m, s, r }; });
    return (lido = 0, grifo = 0, apaga = 0) => L.forEach((l, i) => {
      if (l.s.offsetWidth > 590) l.s.style.fontSize = Math.floor(parseFloat(l.s.style.fontSize) * 590 / l.s.offsetWidth) + 'px'; /* fonte larga nao vaza da folha */
      const w = l.s.offsetWidth, n = L.length, passada = lido % 1 || (lido > 0 ? 1 : 0), k = clamp(passada * n - i);
      l.r.style.width = (lido > 0 ? w * k : 0) + 'px'; l.r.style.opacity = lido > 0 && passada < 1 ? 1 : 0;
      l.m.style.width = i < 2 ? (w + 14) * clamp(grifo * 2 - i) + 'px' : 0;
      const a = clamp(apaga * (n + 1.2) - i * .9);
      l.s.style.clipPath = a > 0 ? `inset(-20% -15% -20% ${a * 116}%)` : ''; l.s.style.visibility = a >= 1 ? 'hidden' : ''; l.s.style.filter = a > 0 && a < 1 ? 'blur(3px)' : ''; l.m.style.opacity = .8 * (1 - a);
    });
  }
  const faces = {
    nota: (f, s) => { f.nota = nota(f, s); return [720, 405]; },
    midia: (f, s, T) => { f.style.width = '720px'; f.style.height = '405px'; const c = { dur: 4, a: fn => (f.anima = f.anima || []).push(fn), E, p, lerp, clamp, sorte, el, tipografia: EST.tipografia }; miniatura(c, f, s.midia, s.indice || 0); return [720, 405]; },
    campo: (f, s, T) => { const k = T.cartao; el('abs', f, icone(s.icone || 'faisca', k.destaque, 54), { left: '44px', top: '39px' });
      f.txt = el('abs', f, '', { left: '128px', top: '40px', fontSize: '42px', lineHeight: '52px', whiteSpace: 'nowrap', fontWeight: 600 });
      f.bt = el('abs', f, icone('seta', '#fff', 46), { right: '22px', top: '22px', width: '88px', height: '88px', borderRadius: '50%', background: k.destaque, display: 'grid', placeItems: 'center' });
      f.bt.firstChild.style.transform = 'rotate(-90deg)'; return [s.larg || 1080, 132]; },
    capitulo: (f, s, T) => { const k = T.cartao, num = String(s.numero || 1).padStart(2, '0'), v = (s.variacao || 0) % 3;
      const nome = String(s.nome || '').replace(/\*([^*]+)\*/g, `<span class="enfase" style="color:${k.destaque};font-size:1.14em">$1</span>`);
      if (v === 1) el('abs forte', f, num, { right: '-20px', bottom: '-110px', fontSize: '520px', color: k.destaque, opacity: .09, lineHeight: 1 });
      if (v === 2) el('abs', f, '', { left: 0, top: 0, width: '30px', height: '620px', background: k.destaque });
      f.n = el('abs forte', f, num, { left: '96px', top: v === 1 ? '60px' : '76px', fontSize: v === 1 ? '160px' : '240px', color: k.destaque, lineHeight: 1 });
      el('abs forte', f, s.rotulo || 'CAPÍTULO', { left: v === 1 ? '370px' : '508px', top: v === 1 ? '120px' : '132px', fontSize: '34px', letterSpacing: '.34em', color: k.suave });
      f.regua = el('abs', f, '', { left: v === 1 ? '370px' : '508px', top: v === 1 ? '186px' : '198px', width: '380px', height: '9px', borderRadius: '9px', background: k.destaque, transformOrigin: '0 50%' });
      f.nm = el('abs forte', f, nome, { left: '100px', top: v === 1 ? '262px' : '350px', width: '1010px', fontSize: '92px', lineHeight: 1.04 }); return [1180, 620]; },
    etiqueta: (f, s, T) => { const k = T.cartao, num = String(s.numero || 1).padStart(2, '0');
      f.style.width = 'auto'; f.innerHTML = `<div style="display:flex;align-items:center;gap:20px;height:84px;padding:0 34px 0 14px;white-space:nowrap"><div class="forte" style="height:58px;padding:0 20px;border-radius:40px;background:${k.destaque};color:#fff;font-size:30px;line-height:58px">${num}</div><div class="forte" style="font-size:34px">${s.texto || ''}</div></div>`;
      return [f.firstChild.offsetWidth || 420, 84]; }
  };
  OBJETOS['cartao-vivo'] = {
    criar(raiz, props) { const e = el('cartao nl vivo', raiz); Object.assign(e.style, { position: 'absolute', left: 0, top: 0 }); e.faces = {}; e.luz = el('luz', e); return e; },
    /* estado.mix = [{face, k}] com o peso de cada face; estado.tema = tema da cena no ar; estado.vel = 0..1; estado.tempo = s */
    desenhar(e, s) {
      if (!s || (s.o ?? 1) <= .002) { e.style.visibility = 'hidden'; return; }
      const T = typeof s.tema === 'object' && s.tema ? s.tema : tema(s.tema || 'creme'); vars(e, T);
      e.style.visibility = ''; e.style.opacity = s.o ?? 1;
      e.style.width = s.w + 'px'; e.style.height = s.h + 'px'; e.style.borderRadius = Math.min(s.raio, s.h / 2) + 'px';
      const boia = Math.sin((s.tVideo ?? s.tempo ?? 0) * 1.4) * 3, foco = s.foco || 0;
      e.style.transform = `translate(${s.x - s.w / 2}px,${s.y - s.h / 2 + boia}px) perspective(1800px) rotateY(${s.ry || 0}deg) rotate(${s.giro || 0}deg) scale(${(s.escala ?? 1) * (1 + .03 * (s.vel || 0)) * (1 - .06 * foco)})`;
      e.style.boxShadow = sombra((s.elev ?? 1) + (s.vel || 0) * .8, T);
      e.style.filter = foco > .02 ? `blur(${foco * 12}px) opacity(${1 - foco * .5})` : '';
      for (const nome in e.faces) e.faces[nome].style.visibility = 'hidden';
      for (const { face, k } of s.mix || []) {
        if (k < .01) continue;
        const chave = JSON.stringify(face) + T.cartao.cor;
        let f = e.faces[chave];
        if (!f) { f = e.faces[chave] = el('', e, null, { position: 'absolute', left: '50%', top: '50%' }); const [w, h] = faces[face.forma](f, face, T); f.wh = [w, h]; f.style.width = w + 'px'; f.style.height = h + 'px'; }
        const [w, h] = f.wh;
        f.style.visibility = ''; f.style.opacity = k; f.style.filter = k < .98 ? `blur(${((1 - k) * 14).toFixed(1)}px)` : '';
        if (f.nota) f.nota(s.lido || 0, s.grifo || 0, s.apaga || 0);
        f.style.transform = `translate(-50%,-50%) scale(${face.forma === 'midia' || face.forma === 'nota' ? Math.max(s.w / w, s.h / h) : Math.min(s.w / w, s.h / h)})`;
        if (f.anima) f.anima.forEach(fn => fn(s.tempo || 0));
        if (f.txt) { const n = Math.floor(s.digitado || 0), tx = face.texto || ''; const pisca = n < tx.length || (s.tempo * 2.2) % 1 < .55;
          f.txt.innerHTML = (tx.slice(0, n) || (face.vazio ? `<span class="suave">${face.vazio}</span>` : '')).replace(/<(?!\/?span)/g, '&lt;') + (pisca && n > 0 ? '<i class="caret"></i>' : '');
          const c = Math.sin(Math.PI * clamp(s.clique || 0)); f.bt.style.transform = `scale(${1 - c * .22})`; f.bt.style.boxShadow = `0 0 0 ${clamp(s.clique || 0) * 36}px rgba(90,150,255,${.4 * c})`; }
        if (f.n) { const q = s.revela ?? 1; const a = E.mola(clamp(q * 1.6)), b = E.mola(clamp(q * 1.6 - .35));
          por(f.n, { y: (1 - a) * 160, s: lerp(.6, 1, a), blur: (1 - clamp(q * 3)) * 14, o: clamp(q * 6) });
          por(f.nm, { y: (1 - b) * 100, blur: (1 - clamp(q * 3 - .8)) * 12, o: clamp(q * 4 - .8) }); f.regua.style.transform = `scaleX(${E.vai(clamp(q * 1.4 - .3))})`; }
      }
      const L = ((s.tempo || 0) * .17) % 1; e.luz.style.transform = `translateX(${lerp(-160, 900, L)}%) skewX(-18deg)`; e.luz.style.opacity = EST.profundidade.luz * .5; e.appendChild(e.luz);
    }
  };

  /* ---------- miniaturas: midia real, ou desenho animado em codigo quando nao ha midia ---------- */
  function miniatura(c, pai, spec, i = 0) {
    const box = el('abs', pai, null, { inset: '0', overflow: 'hidden', borderRadius: 'inherit' });
    if (spec && spec.nota) { /* {nota:{titulo,linhas}, some: segundos} */
      const d = nota(box, spec.nota), ajusta = () => { const k = (pai.offsetWidth || 720) / 720; box.firstChild.style.transformOrigin = '0 0'; box.firstChild.style.transform = `scale(${k})`; };
      ajusta(); c.a(t => d(0, 0, spec.some == null ? 0 : p(t, spec.some, .75, E.vai))); return box; }
    if (spec && typeof spec === 'object' && (spec.img || spec.quadros)) {
      const im = new Image(); Object.assign(im.style, { position: 'absolute', width: '100%', height: '100%', objectFit: 'cover' }); box.appendChild(im);
      if (spec.img) { im.src = BASE + spec.img; c.a(t => im.style.transform = `scale(${1.02 + .08 * clamp(t / Math.max(1, c.dur))})`); }
      else { const url = k => BASE + spec.quadros.replace(/%0(\d)d/, (_, d) => String(k).padStart(+d, '0')); im.src = url(1);
        c.a(t => { const u = url(1 + (Math.floor(t * (spec.fps || 30)) % spec.n)); if (!im.src.endsWith(u)) im.src = u; }); }
      (window.NL_IMAGENS = window.NL_IMAGENS || []).push(im);
      return box;
    }
    NEXL.desenhos(c, box, typeof spec === 'number' ? spec : i);
    return box;
  }

  /* ---------- ampliar o contexto do motor com as operacoes da biblioteca ---------- */
  const NUM = ['x', 'y', 'w', 'h', 'raio', 'giro', 'ry', 'escala', 'elev', 'o', 'digitado', 'clique', 'foco', 'revela', 'lido', 'grifo', 'apaga'];
  function dobrar(chaves, t, base) {
    let s = { x: 960, y: 540, w: 10, h: 10, raio: 30, giro: 0, ry: 0, escala: 1, elev: 1, o: 0, digitado: 0, clique: 0, foco: 0, revela: 1, lido: 0, grifo: 0, apaga: 0 }, mix = [], vel = 0;
    if (base) { for (const k of NUM) if (base[k] != null) s[k] = base[k]; mix = base.mix || []; }
    for (const q of chaves) {
      if (t < q.t) break;
      const d = q.dur ?? .65, curva = E[q.ease] || E.mola, k = p(t, q.t, d, curva), m = p(t, q.t + d * .06, d * .45, E.vai), n = { ...s };
      for (const key of NUM) if (q[key] != null) n[key] = lerp(s[key], q[key], k);
      if (q.arco) n.y -= Math.sin(Math.PI * clamp(k)) * q.arco;
      if (q.face) { const chave = JSON.stringify(q.face); mix = mix.map(x => ({ ...x })); let alvo = mix.find(x => x.chave === chave); if (!alvo) mix.push(alvo = { chave, face: q.face, k: 0 });
        for (const x of mix) x.k = x === alvo ? x.k + (1 - x.k) * m : x.k * (1 - m); mix = mix.filter(x => x.k > .005); }
      const dist = Math.abs((q.x ?? s.x) - s.x) + Math.abs((q.y ?? s.y) - s.y), u = (t - q.t) / d;
      if (u > 0 && u < .7 && q.ease !== 'linear') vel = Math.max(vel, Math.sin(Math.PI * u / .7) * Math.min(1, dist / 500));
      s = n;
    }
    return { ...s, mix, vel };
  }
  function ampliar(c) {
    if (c.nl) return c;
    c.nl = true;
    if (!EST) preparar(c.estilo, AQUI);
    const T = c.tema && c.tema.cartao && typeof c.tema.cartao === 'object' ? c.tema : tema(typeof c.tema === 'string' ? c.tema : Object.keys(EST.temas).find(k => EST.temas[k] === c.tema) || 'creme');
    Object.assign(c, { T, K: { ...T.cartao, raio: EST.profundidade.raio }, E, p, clamp, lerp, por, el, caixa, sorte, icone, norm, tipografia: EST.tipografia, apoio: EST.apoio, positivo: EST.positivo });
    c.sombra = h => sombra(h, T);
    c.acento = i => [T.cartao.destaque, ...EST.apoio][i % (EST.apoio.length + 1)];
    if (!c.a) { const fns = []; c.a = fn => fns.push(fn); c.tl.to({}, { duration: c.dur + 2, ease: 'none', onUpdate() { const t = this.time(); fns.forEach(f => f(t)); } }, 0); }
    const acha = (pal, n = 1) => { const a = norm(pal); let k = 0; for (const w of c.palavras) if (norm(w.texto ?? w.w) === a && ++k === n) return w.de ?? w.s; return null; };
    c.acha = acha;
    /* ancora: numero em segundos, "palavra" ou "palavra:2" (palavra que nao esta na fala da cena e erro), ou o padrao */
    c.t = (v, padrao) => { if (v == null) return padrao; if (typeof v === 'number') return v; const [w, n] = String(v).split(':'); const r = acha(w, Number(n || 1)); if (r == null) throw new Error(`cena ${c.id}: a palavra "${v}" nao esta na fala`); return r; };
    const permitido = s => !EST.som.permitidos || EST.som.permitidos.includes(s);
    c.som = (t, som, ganho = .4, pan = 0) => { if (permitido(som)) window.SONS.push({ t: +((c.de || 0) + t).toFixed(3), som, ganho: +(ganho * EST.som.ganho_efeitos).toFixed(3), pan }); };
    c.borrar = (t, d = .25) => { if (EST.movimento.borrao) window.BORRAO.push([+((c.de || 0) + t).toFixed(3), +((c.de || 0) + t + d).toFixed(3)]); };
    /* protagonista: c.vivo([{t, dur, x, y, w, h, raio, face, ...}]) com t em segundos da cena */
    /* no motor longo (contexto com temaDados) as chaves "a partir de t, vai ate este estado em dur" sao dobradas aqui e
       entregues como uma amostra por quadro, partindo do estado herdado da cena anterior */
    c.vivo = chaves => { const id = c.dados.objeto || 'protagonista';
      if (!c.temaDados) return c.objeto(id, { tipo: 'cartao-vivo', chaves });
      const h = c.herda(id), base = h ? h.estado : null, L = chaves.map(k => ({ ...k })).sort((a, b) => a.t - b.t), dense = [];
      for (let f = 0; f <= Math.ceil(c.dur * 30); f++) dense.push({ t: f / 30, curva: 'linear', ...dobrar(L, f / 30, base), tema: c.tema });
      return c.objeto(id, { tipo: 'cartao-vivo', chaves: dense }); };
    /* entrada: chega de um deslocamento, com mola e borrao; nada entra so por transparencia */
    c.entra = (e, t0, { dx = 0, dy = 90, s = .86, r = 0, rx = 0, ry = 0, d = EST.movimento.duracao, sai = null, flutua = 3, fase = 0, som = null, ganho = .35, base = {}, borra = true } = {}) => {
      c.a(t => { const a = p(t, t0, d, E.mola), q = p(t, t0, d * .5), b = sai == null ? 0 : p(t, sai, .32, E.antecipa);
        por(e, { x: (base.x || 0) + (1 - a) * dx, y: (base.y || 0) + (1 - a) * dy - b * 220 + (flutua ? Math.sin((t + fase) * 1.5) * flutua * q : 0), s: (base.s || 1) * lerp(s, 1, a) * (1 - .12 * b),
          r: (base.r || 0) + (1 - a) * r, rx: (1 - a) * rx, ry: (base.ry || 0) + (1 - a) * ry, persp: rx || ry || base.ry ? 1600 : 0,
          o: t < t0 ? 0 : clamp(q * 2.5) * (1 - clamp(b * 1.3)), blur: (1 - q) * 14 + clamp(b) * 14 }); });
      if (borra && Math.abs(dx) + Math.abs(dy) > 60) c.borrar(t0, .22);
      if (som) c.som(t0 + .05, som, ganho);
      return e;
    };
    c.luz = (e, t0, d = 1.1) => { const l = el('luz', e); c.a(t => { const k = p(t, t0, d, E.vai); l.style.transform = `translateX(${lerp(-140, 300, k)}%) skewX(-18deg)`; l.style.opacity = k > 0 && k < 1 ? EST.profundidade.luz : 0; }); };
    c.cartao = (pai, x, y, w, h, { html, h: alt = 1, cls = '' } = {}) => { const e = caixa(pai, x, y, w, h, 'cartao ' + cls, html); e.style.boxShadow = c.sombra(alt); return e; };
    c.pilula = (pai, x, y, html, { cheia = false, centro = false } = {}) => { const e = caixa(pai, x, y, null, null, 'pilula' + (cheia ? ' cheia' : ''), html); if (centro) e.style.left = (x - e.offsetWidth / 2) + 'px'; return e; };
    /* titulo: cada palavra entra quando e dita; *palavra* vai na fonte de enfase e cor de destaque */
    c.titulo = (pai, texto, { x = 0, y = 90, w = 1920, tam = 104, t0 = .1, passo = .11, alinha = 'center', sublinha = false, sai = null, ancora = true, linha = 1.1, max = null } = {}) => {
      const box = caixa(pai, x, y, w, null, 'titulo'); box.style.textAlign = alinha; box.style.fontSize = tam + 'px'; box.style.lineHeight = linha;
      let dest = false, ult = -1; const palavras = [], usados = {};
      String(texto).split(/(\s+)/).forEach(tok => {
        if (tok.includes('\n')) { box.appendChild(document.createElement('br')); return; }
        if (!tok.trim()) { box.appendChild(document.createTextNode(' ')); return; }
        if (tok.startsWith('*')) dest = true;
        const fecha = /\*[.,!?:…]*$/.test(tok) && tok.length > 1;
        const sp = document.createElement('span'); sp.className = 'pal' + (dest ? ' enf' : ''); sp.textContent = tok.replace(/\*/g, ''); box.appendChild(sp);
        const chave = norm(sp.textContent); usados[chave] = (usados[chave] || 0) + 1;
        let ti = ancora ? acha(sp.textContent, usados[chave]) : null;
        ti = ti == null || ti < t0 - .1 || ti > t0 + 6 ? (ult < 0 ? t0 : ult + passo) : Math.max(ti - .08, ult + .04);
        ult = ti; palavras.push({ sp, t: ti, enf: dest });
        if (fecha) dest = false;
      });
      if (max) { let f = tam; while (box.offsetHeight > max && f > 56) box.style.fontSize = (f -= 4) + 'px'; }
      let traco = null;
      if (sublinha) { const en = palavras.filter(q => q.enf); if (en.length) { const a = en[0].sp, b = en[en.length - 1].sp;
        traco = caixa(box, a.offsetLeft, a.offsetTop + a.offsetHeight * .9, b.offsetLeft + b.offsetWidth - a.offsetLeft, Math.max(6, tam * .075), 'traco'); if (getComputedStyle(box).position !== 'absolute') box.style.position = 'absolute'; } }
      c.a(t => {
        palavras.forEach((q, i) => { const a = p(t, q.t, q.enf ? .75 : .55, E.mola), m = p(t, q.t, .3), b = sai == null ? 0 : p(t, sai + i * .025, .28, E.antecipa);
          por(q.sp, { y: (1 - a) * (q.enf ? -.55 : .46) * tam - b * .9 * tam, x: q.enf ? (1 - a) * 26 : 0, r: q.enf ? (1 - a) * 5 : 0, s: q.enf ? lerp(1.18, 1, a) : 1,
            o: t < q.t ? 0 : clamp(m * 2) * (1 - clamp(b)), blur: (1 - m) * 12 + clamp(b) * 12 }); });
        if (traco) { const k = p(t, ult + .25, .5, E.vai); traco.style.transform = `scaleX(${k}) rotate(-.4deg)`; traco.style.opacity = sai == null ? 1 : 1 - p(t, sai, .2); }
      });
      if (palavras.length) c.borrar(palavras[0].t, .2);
      return { box, palavras, fim: ult + .5 };
    };
    c.numero = (e, t0, d, de, ate, fmt = v => Math.round(v)) => c.a(t => { e.textContent = fmt(lerp(de, ate, p(t, t0, d, E.vai))); });
    c.digita = (e, texto, t0, cps = 26) => c.a(t => { e.textContent = texto.slice(0, clamp(Math.floor((t - t0) * cps), 0, texto.length)); });
    /* foco dentro da composicao: o que esta em `contexto` desfoca e apaga, sem sair de cena */
    c.foco = (contexto, de, ate = c.dur + 9, { forca = 1 } = {}) => { c.a(t => { const k = (p(t, de, .45, E.vai) - p(t, ate, .4, E.vai)) * forca;
      for (const e of contexto) { e.style.filter = k > .02 ? `blur(${14 * k}px) opacity(${1 - .62 * k})` : ''; e.style.scale = String(1 - .05 * k); } }); c.borrar(de, .25); };
    c.midia = (pai, spec, i = 0) => miniatura(c, pai, spec, i);
    return c;
  }

  /* fundo do tema, com luzes que andam, vinheta e grao; entra em circulo quando dados.origem pede */
  function fundo(c) {
    const f = el('camada', c.camadas.fundo), [a, b] = c.T.fundo;
    f.style.background = `radial-gradient(ellipse 82% 78% at 50% 40%, ${a} 0%, ${a} 22%, ${b} 100%)`;
    const bolhas = [0, 1].map(() => el('abs', f, null, { width: '1100px', height: '1100px', borderRadius: '50%', left: 0, top: 0, background: `radial-gradient(circle, ${c.T.bolha} 0%, transparent 62%)` }));
    el('camada', f, null, { background: `radial-gradient(ellipse 78% 72% at 50% 46%, transparent 55%, rgba(0,0,0,${EST.profundidade.vinheta}) 100%)` });
    const grao = el('abs', f, null, { left: '-200px', top: '-200px', width: '2320px', height: '1480px', opacity: EST.texturas.grao, mixBlendMode: 'overlay', backgroundImage: `url(${ruido()})` });
    c.a(t => {
      const T = t + (c.de || 0);
      bolhas.forEach((q, i) => { const g = T * (.13 + i * .04) + i * 2.6; q.style.transform = `translate(${420 + Math.cos(g) * 640 - 100 * i}px,${-60 + Math.sin(g * 1.3) * 420}px)`; });
      grao.style.transform = `translate(${(Math.floor(T * 12) * 73) % 180}px,${(Math.floor(T * 12) * 41) % 180}px)`;
      /* troca de tema: a superficie nova abre a partir do objeto (dados.origem = [x, y, largura, altura]) */
      if (c.circulo) { const k = p(t, c.circulo.t, .6, E.vai), [ox, oy, ow = 300, oh = 90] = c.circulo.o;
        const l = lerp(ox - ow / 2, 0, k), tp = lerp(oy - oh / 2, 0, k), r = lerp(1920 - ox - ow / 2, 0, k), b = lerp(1080 - oy - oh / 2, 0, k);
        f.style.clipPath = k >= 1 ? '' : `inset(${tp}px ${r}px ${b}px ${l}px round ${lerp(oh / 2, 0, k)}px)`; f.style.visibility = k > 0 ? '' : 'hidden'; }
    });
  }

  /* registra um tipo de cena: fundo do tema, camada propria, respiro de camera e saida */
  function tipo(fn) {
    return (raiz, cm) => {
      const c = ampliar(cm);
      const cam = c.camadas, caixaCena = [cam.atras, cam.frente, cam.interface];
      for (const k in cam) { cam[k].classList.add('nl'); vars(cam[k], c.T); }
      if (c.muda && c.muda.deTema) c.circulo = { t: 0, o: c.dados.origem || [960, 540] };
      fundo(c);
      const palco = el('camada', cam.frente);
      c.variacao = c.dados.variacao ?? c.variacao ?? 0;
      fn(palco, c);
      const forca = EST.camera.forca, sai = c.dados.sai || 'sobe';
      c.a(t => {
        const T = t + (c.de || 0), av = clamp(t / c.dur), k = c.ultima || sai === 'nada' ? 0 : p(t, c.dur - .18, .42, E.antecipa);
        por(palco, { x: Math.sin(T * .37) * 6 * forca + (sai === 'lado' ? -k * 900 : 0), y: Math.cos(T * .29) * 4 * forca - (sai === 'sobe' ? k * 260 : 0),
          s: (1 + .024 * av * forca) * (sai === 'entra' ? 1 + k * .5 : 1 - k * .08), o: 1 - clamp(k * 1.25), blur: clamp(k) * 18 });
      });
      if (!c.ultima && sai !== 'nada') c.borrar(c.dur - .1, .3);
    };
  }
  return { nota, tema, normalizar, tipo, ampliar, preparar, miniatura, icone, E, p, clamp, lerp, sorte, el, caixa, por, sombra, vars, desenhos: null, get estilo() { return EST; } };
})();

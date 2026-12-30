// Telas recriadas: uma descricao (tela.json) vira cena animada. Tudo e funcao do tempo da cena.
// No motor longo: TIPOS.tela (dados.tela = descricao), OBJETOS.tela (atravessa cenas) e TELAS.montar(camada, def, c).
window.TELAS = window.TELAS || (() => {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const vai = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  const sai = k => 1 - Math.pow(1 - k, 3);
  const inercia = k => 1 - Math.pow(1 - k, 4);
  const mola = k => k >= 1 ? 1 : 1 - Math.exp(-6.5 * k) * Math.cos(9 * k);
  const p = (t, t0, d = .3, e = sai) => t <= t0 ? 0 : t >= t0 + d ? 1 : e((t - t0) / d);
  const sorte = s => () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  const esc = s => String(s ?? '').replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const el = (cls, pai, html, tag = 'div') => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; if (pai) pai.appendChild(e); return e; };
  const CURSOR = '<svg viewBox="0 0 24 24" width="44" height="44"><path d="M4 2l15.5 11.2-7 1.1 3.9 7-3.1 1.6-3.8-7.1L4 20.5z" fill="#111" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  const MODOS = ['captura', 'reconstrucao', 'esquema'];
  // icones de linha, neutros, para menus e barras (nome -> desenho 24x24)
  const ICONES = {
    painel: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z', conversa: 'M4 5h16v11H9l-5 4z', fluxo: 'M4 4h6v6H4zM14 14h6v6h-6zM10 7h7v7',
    pessoas: 'M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM3 20c0-4 3-6 6-6s6 2 6 6M16 4.5a3.5 3.5 0 010 6.5M18 14.5c2 .8 3 2.7 3 5.5', brilho: 'M11 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 16v5M16.500 18.500h5',
    ferramenta: 'M14.500 6.500a4 4 0 015-3.500l-2.500 3 3 3 3-2.500a4 4 0 01-6 4.500L9 20l-3-3 9-8z', enviar: 'M3 11l18-8-7 18-3-7z', quadro: 'M4 4h16v16H4zM9 8v8M15 8v4',
    engrenagem: 'M12 9a3 3 0 100 6 3 3 0 000-6zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2', sino: 'M6 16V11a6 6 0 0112 0v5l2 2H4zM10 21h4',
    loja: 'M4 9l1-5h14l1 5M5 9v11h14V9M9 20v-6h6v6', cartao: 'M3 6h18v12H3zM3 10h18', caminhao: 'M3 6h11v10H3zM14 9h4l3 3v4h-7M7 19a2 2 0 100-4 2 2 0 000 4zM17 19a2 2 0 100-4 2 2 0 000 4z',
    globo: 'M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c3 3 3 15 0 18-3-3-3-15 0-18z', pino: 'M12 21s7-6.500 7-12a7 7 0 00-14 0c0 5.500 7 12 7 12zM12 11a2 2 0 100-4 2 2 0 000 4z',
    arquivo: 'M6 3h8l4 4v14H6zM14 3v4h4', cadeado: 'M6 11h12v9H6zM9 11V8a3 3 0 016 0v3', ponto: 'M12 9a3 3 0 100 6 3 3 0 000-6z',
    mais: 'M12 3a9 9 0 100 18 9 9 0 000-18zM12 8v8M8 12h8', link: 'M9 15l6-6M10 7l2-2a4.2 4.2 0 016 6l-2 2M14 17l-2 2a4.2 4.2 0 01-6-6l2-2', lupa: 'M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l5 5'
  };
  const ic = (n, t = 24) => `<svg class="tl-ic" width="${t}" height="${t}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${ICONES[n] || ICONES.ponto}"/></svg>`;
  const logo = (src, cls = 'tl-logo') => `<img class="${cls}" src="${esc(src)}" alt="">`;
  const TOCA = ['clicar', 'digitar', 'colar', 'abrir', 'escolher', 'ligar', 'desligar', 'arrastar'];   // exigem elemento confirmado

  function montar(raiz, def, c = {}, opcoes = {}) {
    const vertical = (def.formato || (c.formato)) === '9:16';
    const LW = vertical ? 1080 : 1920, LH = vertical ? 1920 : 1080;   // o quadro final
    // area: onde a tela e enquadrada. Com pessoa em cena, o lado livre dela; sem pessoa, o quadro todo.
    const ladoPessoa = c.pessoa && !vertical && c.pessoa.modo !== 'cheia';
    const area = def.area || c.dados?.area || (ladoPessoa ? { x: c.pessoa.lugar === 'esquerda' ? 730 : 0, y: 0, w: 1190, h: 1080 } : { x: 0, y: 0, w: LW, h: LH });
    const estreito = vertical || area.w < 1500;              // coluna estreita: desenha menor, amplia e usa os campos "estreito"
    const B = estreito ? 1.5 : 1, W = area.w / B, H = area.h / B;
    const adapta = o => (estreito && o && o.estreito ? { ...o, ...o.estreito } : o);
    const dur = c.dur ?? def.dur ?? 10;
    const est = c.estilo || {}, temaCena = (typeof c.tema === 'object' && c.tema) || {}, tema = def.tema || {};
    const erros = [], eventos = [], quadros = [];
    const tl = el('tl' + (vertical ? ' tl-vertical' : ''), raiz);
    tl.dataset.livre = '';                             // letra de interface e conferida aqui (34 px no foco), nao pela regra de titulo
    // cores do produto ficam como sao (def.tema); o entorno segue o tema da cena
    const vars = {
      fonte: tema.fonte || '-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif', mono: tema.mono || 'ui-monospace,Menlo,Consolas,monospace',
      cor: tema.cor || '#2e5bff', texto: tema.texto || '#16181d', suave: tema.suave || '#5f6675', linha: tema.linha || '#e2e5ec', papel: tema.papel || '#fff',
      conteudo: tema.conteudo || '#f5f6f9', barra: tema.barra || '#e9ebf0', menu: tema.menu || '#fff', 'menu-texto': tema.menuTexto || '#2a2e37',
      'menu-atual': tema.menuAtual || '#edf2ff', ligado: tema.ligado || '#16181d', destaque: temaCena.destaque || '#ffb020',
      'fundo-a': def.fundo?.[0] || temaCena.fundo || '#3a63d8', 'fundo-b': def.fundo?.[1] || (temaCena.fundo ? `color-mix(in srgb,${temaCena.fundo} 62%,#000)` : '#0d1c4f')
    };
    for (const k in vars) tl.style.setProperty('--tl-' + k, vars[k]);
    const fundo = el('tl-fundo', tl); if (def.transparente) fundo.style.display = 'none';
    const janela = el('tl-janela', tl);                 // recorta o mundo na area: o que passa dela some em degrade, sem corte seco
    if (area.w < LW) { const e0 = area.x, e1 = area.x + area.w, m = `linear-gradient(90deg,transparent ${e0}px,#000 ${e0 > 0 ? e0 + 70 : e0}px,#000 ${e1 < LW ? e1 - 70 : e1}px,transparent ${e1}px)`; janela.style.webkitMaskImage = janela.style.maskImage = m; }
    const mundo = el('tl-mundo', janela); mundo.style.width = W + 'px'; mundo.style.height = H + 'px';

    const porId = {};                                 // id -> {el, tela, def}
    const anota = (e, d, tela) => { if (d.id) { if (porId[d.id]) erros.push('id repetido: ' + d.id); porId[d.id] = { el: e, tela, def: d }; e.dataset.id = d.id; } };
    const ocultos = [];                               // comecam escondidos ate o passo "mostrar"

    // ---------- pecas ----------
    const P = {};
    function por(pai, d, tela) {
      if (d == null) return el('tl-oco', pai);
      if (typeof d === 'string') d = { tipo: 'texto', texto: d };
      const f = P[d.tipo];
      if (!f) { erros.push('peca desconhecida: ' + d.tipo); return el('tl-oco', pai); }
      const e = f(pai, d, tela);
      anota(e, d, tela);
      if (d.oculto) ocultos.push(d.id);
      if (d.largura && d.tipo !== 'foto') { e.style.width = d.largura + 'px'; e.style.maxWidth = '100%'; }
      if (d.cresce) e.style.flex = '1';
      return e;
    }
    const filhos = (pai, lista, tela) => (lista || []).forEach(x => por(pai, x, tela));
    P.titulo = (pai, d) => el('tl-titulo', pai, (d.icone ? ic(d.icone, 30) : '') + `<span>${esc(d.texto)}</span>`);
    P.subtitulo = (pai, d) => el('tl-sub', pai, esc(d.texto));
    P.texto = (pai, d) => el('tl-texto' + (d.mono ? ' tl-mono' : ''), pai, esc(d.texto));
    P.chip = (pai, d) => el('tl-chip' + (d.ok ? ' tl-ok' : ''), pai, esc(d.texto));
    P.espaco = (pai, d) => { const e = el('', pai); e.style.cssText = `flex:none;height:${d.h || 40}px`; return e; };
    P.linha = (pai, d, t) => { const e = el('tl-linha' + (d.alinha ? ' tl-' + d.alinha : ''), pai); filhos(e, d.itens, t); return e; };
    P.coluna = (pai, d, t) => { const e = el('', pai); e.style.cssText = 'display:flex;flex-direction:column;gap:18px'; filhos(e, d.itens, t); return e; };
    P.cartao = (pai, d, t) => { const e = el('tl-cartao', pai); if (d.titulo) el('tl-sub', e, esc(d.titulo)); if (d.texto) el('tl-texto', e, esc(d.texto)); filhos(e, d.itens, t); return e; };
    function campoBase(pai, d, area) {
      const g = el('', pai); if (d.rotulo) el('tl-rotulo', g, esc(d.rotulo), 'span');
      const cx = el('tl-caixa' + (area ? ' tl-area' : '') + (d.mono ? ' tl-codigo' : ''), g);
      const txt = el('', cx, '', 'span'), pisca = el('tl-pisca', cx, null, 'i');
      if (area && d.linhas) cx.style.minHeight = d.linhas * 33 + 36 + 'px';
      if (d.ajuda) { const a = el('tl-ajuda', g, esc(d.ajuda), 'span'); if (d.ajudaDepois) g.ajuda = a; }
      pisca.style.display = 'none';
      g.campo = { cx, txt, pisca, inicial: d.valor || '', dica: d.dica || '' };
      return g;
    }
    P.campo = (pai, d) => campoBase(pai, d, false);
    P.area = (pai, d) => campoBase(pai, d, true);
    P.lista = (pai, d) => {                            // lista suspensa
      const g = campoBase(pai, d, false), cx = g.campo.cx;
      el('tl-seta', cx, '&#9662;', 'span');
      const op = el('tl-opcoes' + (d.acima ? ' tl-acima' : ''), cx);
      g.opcoes = (d.itens || []).map(o => el('tl-opcao', op, esc(o)));
      g.painel = op; op.style.visibility = 'hidden';
      return g;
    };
    P.botao = (pai, d) => el('tl-botao' + (d.claro ? ' tl-claro' : '') + (d.redondo ? ' tl-redondo' : '') + (d.linha ? ' tl-fileira' : ''), pai,
      (d.icone ? ic(d.icone, d.redondo ? 32 : 26) : '') + (d.redondo ? '' : esc(d.texto)));
    P.toggle = (pai, d) => { const e = el('tl-toggle' + (d.ligado ? ' tl-ligado' : ''), pai); el('', e, null, 'b'); e.ligadoInicial = !!d.ligado; return e; };
    P.tabela = (pai, d, t) => {
      const e = el('tl-tabela' + (d.planilha ? ' tl-planilha' : ''), pai, null, 'table');
      const tr = el('', el('', e, null, 'thead'), null, 'tr'); (d.colunas || []).forEach(x => el('', tr, esc(x), 'th'));
      const tb = el('', e, null, 'tbody');
      (d.linhas || []).forEach(l => {
        const r = el('', tb, null, 'tr');
        (Array.isArray(l) ? l : l.celulas).forEach(x => { const td = el('', r, null, 'td'); if (x && typeof x === 'object') por(td, x, t); else td.textContent = x; });
        if (l.id) anota(r, l, t);
      });
      return e;
    };
    P.planilha = (pai, d, t) => P.tabela(pai, { ...d, planilha: true }, t);
    P.grafico = (pai, d) => {
      const e = el('tl-grafico', pai), max = Math.max(...d.valores.map(v => v[1]), 1);
      const cols = d.valores.map(([r, v]) => { const col = el('tl-coluna', e); const u = el('', col, null, 'u'); el('', col, esc(r), 'span'); return [u, v / max * 86]; });
      quadros.push(t => cols.forEach(([u, h], i) => { u.style.height = h * p(t, (d.entra ?? .3) + i * .1, .6) + '%'; }));
      return e;
    };
    P.terminal = (pai, d) => { const e = el('tl-terminal', pai); e.term = { linhas: d.linhas || [], eventos: [] }; return e; };
    P.editor = (pai, d) => {
      const e = el('tl-editor', pai), linhas = d.codigo.split('\n');
      el('tl-numeros', e, linhas.map((_, i) => i + 1).join('\n'));
      el('tl-fonte-codigo', e, esc(d.codigo).replace(/("[^"\n]*")(\s*:)?|\b(const|let|function|return|def|import|from|class|if|else|for)\b|\b(\d+)\b/g,
        (m, s, dp, k, n) => s ? `<span class="${dp ? 'k' : 's'}">${s}</span>${dp || ''}` : k ? `<span class="k">${k}</span>` : `<span class="n">${n}</span>`));
      return e;
    };
    function falas(pai, d, t) {
      const e = el('tl-conversa', pai);
      (d.mensagens || []).forEach(m => {
        const b = el('tl-fala' + (m.de === 'eu' ? ' tl-eu' : ''), e, esc(m.texto) + (d.hora ? `<span class="tl-hora">${esc(m.hora || d.hora)}</span>` : '') +
          (m.botoes || []).map(x => `<span class="tl-resposta">${esc(x)}</span>`).join(''));
        anota(b, m, t); if (m.oculto) ocultos.push(m.id);
      });
      return e;
    }
    P['conversa-ia'] = (pai, d, t) => { const e = el('', pai); e.style.cssText = 'flex:1;display:flex;flex-direction:column;min-height:0'; falas(e, d, t); if (d.campo) { const g = por(e, { tipo: 'campo', dica: 'Mensagem', ...d.campo }, t); g.style.margin = '0 44px 34px'; } return e; };
    P.formulario = (pai, d, t) => { const e = el('tl-cartao', pai); e.style.gap = '24px'; if (d.titulo) el('tl-sub', e, esc(d.titulo)); filhos(e, d.itens, t); return e; };
    P.email = (pai, d, t) => P.formulario(pai, { itens: [{ tipo: 'campo', rotulo: 'Para', valor: d.para, id: d.idPara }, { tipo: 'campo', rotulo: 'Assunto', valor: d.assunto, id: d.idAssunto }, { tipo: 'area', valor: d.corpo, id: d.idCorpo, linhas: 8 }, ...(d.itens || [])] }, t);
    P.arquivos = (pai, d, t) => {
      const e = el('tl-grade', pai);
      (d.itens || []).forEach(a => { const x = el('tl-arquivo' + (a.pasta === false ? ' tl-doc' : ''), e, `<u></u><span>${esc(a.nome)}</span>`); anota(x, a, t); if (a.oculto) ocultos.push(a.id); });
      return e;
    };
    P.permissao = (pai, d, t) => P.formulario(pai, { titulo: d.titulo, itens: [{ tipo: 'texto', texto: d.texto }, { tipo: 'linha', alinha: 'direita', itens: (d.botoes || []).map((b, i, a) => ({ tipo: 'botao', claro: i < a.length - 1, ...(typeof b === 'string' ? { texto: b } : b) })) }] }, t);
    P.loja = (pai, d, t) => {
      const e = el('tl-grade', pai);
      (d.produtos || []).forEach(q => { const x = el('tl-produto', e, `<u></u><div><b>${esc(q.nome)}</b><br>${esc(q.preco || '')}</div>`); if (q.foto) x.querySelector('u').style.background = `center/cover url("${q.foto}")`; anota(x, q, t); });
      return e;
    };
    P['linha-do-tempo'] = (pai, d, t) => {
      const e = el('tl-faixas', pai), total = d.total || 10;
      (d.faixas || []).forEach(fx => { const l = el('tl-faixa', e); fx.forEach(cl => { const b = el('tl-clipe', l, esc(cl.nome)); Object.assign(b.style, { left: cl.de / total * 100 + '%', width: (cl.ate - cl.de) / total * 100 + '%', background: cl.cor || 'var(--tl-destaque)' }); anota(b, cl, t); if (cl.oculto) ocultos.push(cl.id); }); });
      const ag = el('tl-agulha', e);
      quadros.push(tt => { ag.style.left = 18 + (e.clientWidth - 40) * clamp(tt / dur) + 'px'; });
      return e;
    };
    P.fluxo = (pai, d, t) => {                          // blocos {id,titulo,texto,x,y} e ligacoes [[de, ate]]
      const e = el('tl-fluxo', pai); e.style.height = (d.altura || 520) + 'px';
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); e.appendChild(svg);
      const bl = {};
      (d.blocos || []).forEach(b => { const x = el('tl-bloco', e, `<b>${esc(b.titulo)}</b>${esc(b.texto || '')}`); x.style.left = b.x + 'px'; x.style.top = b.y + 'px'; bl[b.id] = x; anota(x, b, t); if (b.oculto) ocultos.push(b.id); });
      const lig = (d.ligacoes || []).map(([a, b]) => { const c2 = document.createElementNS(svg.namespaceURI, 'path'); c2.setAttribute('fill', 'none'); c2.style.stroke = 'var(--tl-cor)'; c2.setAttribute('stroke-width', 5); svg.appendChild(c2); return [c2, a, b]; });
      quadros.push(() => lig.forEach(([path, a, b]) => {
        const A = bl[a], B = bl[b]; if (!A || !B) return;
        const x1 = A.offsetLeft + A.offsetWidth, y1 = A.offsetTop + A.offsetHeight / 2, x2 = B.offsetLeft, y2 = B.offsetTop + B.offsetHeight / 2;
        path.setAttribute('d', `M${x1} ${y1} C${x1 + 90} ${y1} ${x2 - 90} ${y2} ${x2} ${y2}`);
        const n = path.getTotalLength(), k = B.style.visibility === 'hidden' ? 0 : Number(B.dataset.k ?? 1);
        path.style.strokeDasharray = n; path.style.strokeDashoffset = n * (1 - k);
      }));
      return e;
    };
    P.foto = (pai, d, t) => {                            // modo fiel: a foto real e as partes recriadas por cima (em px da foto)
      const k = (estreito ? d.exibe916 || 530 : d.exibe || d.largura) / d.largura, e = el('tl-foto', pai);
      e.style.width = d.largura * k + 'px'; e.style.height = d.altura * k + 'px';
      el('', e, null, 'img').src = d.arquivo;
      (d.partes || []).forEach(q => {
        let x;
        if (q.tipo === 'tapar') { x = el('tl-parte', e); x.style.background = q.cor || '#fff'; if (q.redondo) x.style.borderRadius = '50%'; }
        else if (q.tipo === 'botao') { x = el('tl-parte tl-botao', e, esc(q.texto)); if (q.cor) x.style.background = q.cor; x.style.borderRadius = (q.raio ?? 14) * k + 'px'; }
        else if (q.tipo === 'campo') { x = campoBase(e, q, false); x.campo.cx.style.height = q.h * k + 'px'; }
        else if (q.tipo === 'toggle') { x = P.toggle(e, q); x.classList.add('tl-medida'); x.style.borderRadius = q.h * k / 2 + 'px'; x.style.setProperty('--h', q.h * k + 'px'); }
        else if (q.tipo === 'texto') { x = el('tl-parte', e, esc(q.texto)); x.style.background = q.cor || '#fff'; x.style.color = q.tinta || '#16181d'; if (q.peso) x.style.fontWeight = q.peso; }
        else x = el('tl-parte', e);                       // area: so um alvo
        Object.assign(x.style, { position: 'absolute', left: q.x * k + 'px', top: q.y * k + 'px', width: q.w * k + 'px', height: q.h * k + 'px' });
        if (q.fonte) x.style.fontSize = q.fonte * k + 'px';
        anota(x, q, t); if (q.oculto) ocultos.push(q.id);
      });
      return e;
    };

    // ---------- molduras ----------
    const emPe = H > W;
    const PADRAO = estreito ? { x: 16, y: emPe ? Math.round(H * .117) : 20, w: W - 32, h: emPe ? Math.round(H * .75) : H - 40 } : { x: 70, y: 46, w: W - 140, h: H - 92 };
    const lista = (def.telas || [def]).map(adapta);
    const telas = lista.map((d, i) => {
      const moldura = d.moldura || 'navegador';
      const r = { ...(moldura === 'celular' ? (emPe && estreito ? { x: 100, y: 170, w: 520, h: 1010 } : estreito ? { x: Math.round((W - 364) / 2), y: 10, w: 364, h: 700 } : { x: 690, y: 30, w: 540, h: 1040 }) : moldura === 'mesa' ? { x: 0, y: 0, w: W, h: H } : PADRAO), ...((estreito ? d.caixa916 : d.caixa) || {}) };
      const meta = { fonte: d.fonte ?? def.fonte, data: d.data ?? def.data, idioma: d.idioma ?? def.idioma, modo: d.modo ?? def.modo, confirmados: d.confirmados ?? def.confirmados ?? [] };
      const nome = d.id || 't' + i;
      for (const k of ['fonte', 'data', 'idioma', 'modo']) if (!meta[k]) erros.push(`tela "${nome}": falta "${k}"`);
      if (meta.modo && !MODOS.includes(meta.modo)) erros.push(`tela "${nome}": modo "${meta.modo}" (use ${MODOS.join(', ')})`);
      const e = el('tl-tela' + (estreito && moldura !== 'celular' ? ' tl-estreita' : '') + (d.escuro ? ' tl-escuro' : '') + (d.pele ? ' tl-pele-' + d.pele : ''), mundo);
      Object.assign(e.style, { left: r.x + 'px', top: r.y + 'px', width: r.w + 'px', height: r.h + 'px' });
      const tela = { id: nome, el: e, r, def: d, meta, i };
      porId[tela.id] = porId[tela.id] || { el: e, tela, def: d };
      for (const k in d.tema || {}) e.style.setProperty('--tl-' + k.replace(/[A-Z]/g, m => '-' + m.toLowerCase()), d.tema[k]);
      let corpo;
      if (moldura === 'celular') {
        const giro = d.inclinar ?? 0;
        const corpoCel = el('tl-celular', e, '<u></u><u></u><u></u>');
        const fator = Math.min(r.w / 540, r.h / 1040);
        Object.assign(corpoCel.style, { left: (r.w - 540 * fator) / 2 + 'px', top: '0px', width: '540px', height: '1040px', right: 'auto', bottom: 'auto', transformOrigin: '0 0', transform: `scale(${fator})` });
        if (giro) { const gira = `perspective(2400px) rotateY(${giro}deg) rotateX(2deg)`; corpoCel.style.transformOrigin = '50% 50%'; corpoCel.style.transform = `translate(${-270 * (1 - fator)}px,${-520 * (1 - fator)}px) scale(${fator}) ${gira}`; }
        const v = el('tl-visor', corpoCel);
        const status = `<div class="tl-status"><b>${esc(d.hora || '10:24')}</b><span><i></i><i></i><i></i></span></div>`;
        let chat = v;
        if (d.bloqueio) {                              // tela de bloqueio por cima; o toque na notificacao abre a conversa
          chat = el('tl-chat', v);
          const q = d.bloqueio, n = q.notificacao || {};
          const trava = el('tl-trava', v, status + `<div class="tl-data">${esc(q.data || '')}</div><div class="tl-relogio">${esc(q.hora || d.hora || '10:24')}</div>`);
          if (q.papel) trava.style.background = `center/cover url("${q.papel}")`;
          const nt = el('tl-notif', trava, `<div class="tl-notif-topo">${n.logo ? logo(n.logo) : ''}<b>${esc(n.app || 'WhatsApp')}</b><span>agora</span></div><div class="tl-notif-corpo">${n.foto ? logo(n.foto, 'tl-avatar') : `<i class="tl-avatar">${esc((n.titulo || '?').replace(/^Loja /, '')[0])}</i>`}<p><b>${esc(n.titulo || '')}</b>${esc(n.texto || '')}</p></div>`);
          anota(nt, { id: n.id }, tela); if (n.oculto) ocultos.push(n.id);
          tela.trava = trava; el('tl-toque', trava); tela.toque = trava.lastChild;
        }
        if (d.contato) el('tl-topo-zap', chat, status + `<div><b class="tl-volta">&#8249;</b>${d.avatar ? logo(d.avatar, 'tl-avatar') : `<i class="tl-avatar">${esc(d.contato.replace(/^Loja /, '')[0])}</i>`}<span>${esc(d.contato)}<small>${esc(d.sub || 'Conta comercial')}</small></span></div>`);
        const fl = falas(chat, { hora: d.hora || '10:24', mensagens: d.mensagens }, tela);
        if (d.contato) { fl.insertAdjacentHTML('afterbegin', '<div class="tl-dia">Hoje</div>'); el('tl-escreve', chat, '<span>Mensagem</span><i></i>'); }
        filhos(chat, d.conteudo, tela); corpo = v;
      } else if (moldura === 'mesa') {
        const m = el('tl-mesa', e); corpo = m;
        const pz = el('tl-pastas', m); pz.style.color = '#fff';
        (d.pastas || []).forEach(a => { const x = el('tl-arquivo' + (a.pasta === false ? ' tl-doc' : ''), pz, `<u></u><span>${esc(a.nome)}</span>`); anota(x, a, tela); });
        const dk = el('tl-doca', m);
        (d.doca || []).forEach(a => { const x = el('tl-app', dk, a.logo ? '' : esc(a.letra ?? (a.nome || '?')[0])); x.style.background = a.logo ? `#fff center/70% no-repeat url("${a.logo}")` : a.cor || 'var(--tl-cor)'; anota(x, a, tela); });
      } else if (moldura === 'vazio') {
        corpo = e;
      } else {
        const m = el('tl-moldura', e);
        if (moldura !== 'nenhuma') {
          const b = el('tl-barra', m, '<i></i><i></i><i></i>');
          const fav = d.favicon ? logo(d.favicon) : '';
          if (moldura === 'navegador') { if (d.aba) el('tl-aba', b, fav + esc(d.aba)); el('tl-endereco', b, esc(d.url || '')); } else el('tl-nome-janela', b, fav + esc(d.titulo || ''), 'b');
          if (d.topo) el('tl-topo-app', m, `${d.topo.logo ? logo(d.topo.logo) : ''}<span>${ic('lupa', 20)}${esc(d.topo.busca || '')}</span><b>${esc(d.topo.conta || '')}</b>`);
        }
        corpo = el('tl-corpo', m);
        if (d.menu) {
          const mn = el('tl-menu', corpo);
          if (d.marca || d.logo) el('tl-marca', mn, (d.logo ? logo(d.logo) : '') + `<span>${esc(d.marca || '')}</span>`);
          const item = (it, pai) => {                  // so entra item visto numa fonte: null (nao visto) nao desenha nada
            if (it == null) return;
            const o = typeof it === 'string' ? { texto: it } : it;
            anota(el('tl-item' + (o.atual ? ' tl-atual' : ''), pai, (o.logo ? logo(o.logo) : o.icone ? ic(o.icone) : '') + `<span>${esc(o.texto)}</span>`), o, tela);
          };
          d.menu.forEach(it => item(it, mn));
          if (d.pe) { const pe = el('tl-pe', mn); d.pe.forEach(it => item(it, pe)); }
        }
        if (['terminal', 'editor', 'conversa-ia'].includes(d.conteudo?.[0]?.tipo)) filhos(corpo, d.conteudo, tela);
        else {
          const rola = el('tl-rola', corpo), cont = el('tl-conteudo', rola);
          tela.rola = rola; tela.cont = cont; filhos(cont, d.conteudo, tela);
        }
        if (d.modal) {
          const veu = el('tl-veu', corpo), md = el('tl-modal', veu);
          if (d.modal.titulo) el('tl-sub', md, esc(d.modal.titulo));
          filhos(md, d.modal.itens, tela); anota(veu, { id: d.modal.id }, tela); ocultos.push(d.modal.id); porId[d.modal.id + '-caixa'] = { el: md, tela, def: {} };
        }
      }
      tela.corpo = corpo; tela.menu = e.querySelector('.tl-menu');
      // janela recortada no conteudo: sem meia tela em branco
      if (tela.cont && !(estreito ? d.caixa916?.h : d.caixa?.h) && !d.modal && !d.topo) {
        const extra = r.h - tela.rola.offsetHeight, mn = e.querySelector('.tl-menu');
        const precisa = Math.max(tela.cont.offsetHeight, mn ? [...mn.children].reduce((a, x) => a + x.offsetHeight + 6, 44) : 0) + extra;
        r.h = Math.round(Math.min(r.h, Math.max(precisa, moldura === 'nenhuma' ? 0 : estreito ? Math.min(620, H - 40) : 660))); r.y = Math.round((H - r.h) / 2) + (emPe ? 20 : 0);
        Object.assign(e.style, { top: r.y + 'px', height: r.h + 'px' });
      }
      return tela;
    });

    // ---------- tempos dos passos ----------
    let antes = 0;
    const passos = (def.passos || []).map(adapta).map((s, i) => {
      let t = null;
      if (typeof s.em === 'number') t = s.em;
      else if (typeof s.em === 'string') {
        const [w, n] = s.em.split('#');
        if (!c.quando) erros.push(`passo ${i + 1}: "em" usa palavra, mas a cena nao tem fala`);
        else t = c.quando(w, Number(n || 1));              // no motor, palavra ausente e erro (com cena e palavra)
      }
      t = (t ?? antes + .7) + (s.mais || 0);
      antes = t;
      return { ...s, t, n: i };
    }).sort((a, b) => a.t - b.t);

    const alvo = id => { const a = porId[id]; if (!a) erros.push('alvo que nao existe: ' + id); return a; };
    const evento = (t, o_que_acontece, som_sugerido, forca = 'baixa') => { if (t >= 0 && t < dur) eventos.push({ t: +t.toFixed(2), o_que_acontece, som_sugerido, forca }); };
    for (const s of passos) if (TOCA.includes(s.acao)) {
      const a = porId[s.alvo]; if (!a) continue;
      const ok = a.tela.meta.confirmados;
      for (const id of [s.alvo, s.para, s.item].filter(Boolean)) if (!ok.includes(id)) erros.push(`passo ${s.n + 1}: "${id}" nao esta em "confirmados" da tela "${a.tela.id}" (o cursor so mexe no que foi visto)`);
    }

    // ---------- troca de telas ----------
    const trocas = [{ t: -9, tela: telas[0], d: 0, tr: 'corte' }];
    passos.filter(s => s.acao === 'trocar').forEach(s => {
      const a = alvo(s.tela); if (!a) return;
      trocas.push({ t: s.t, tela: a.tela, d: s.d ?? .75, tr: s.transicao || 'deslizar', de: s.de, manter: s.manter });
    });

    // ---------- posicoes (em px do mundo, sem depender de transformacao) ----------
    const rolagens = new Map(telas.map(t => [t, [{ t: -9, y: 0, d: 0 }]]));
    const rolagemEm = (tela, t) => { const l = rolagens.get(tela); let y = 0; for (const k of l) if (t >= k.t) y = lerp(y, k.y, p(t, k.t, k.d, inercia)); return y; };
    function caixaDe(id, t) {
      const a = alvo(id); if (!a) return { x: W / 2, y: H / 2, w: 10, h: 10 };
      let e = a.el, x = 0, y = 0;
      while (e && e !== mundo) { x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; if (e && e !== mundo) { x += e.clientLeft; y += e.clientTop; } }
      if (a.tela.cont && a.tela.cont.contains(a.el)) y -= rolagemEm(a.tela, t);
      return { x, y, w: a.el.offsetWidth, h: a.el.offsetHeight };
    }
    const uniao = (ids, t) => {
      const r = [].concat(ids).map(i => caixaDe(i, t));
      const x = Math.min(...r.map(a => a.x)), y = Math.min(...r.map(a => a.y));
      return { x, y, w: Math.max(...r.map(a => a.x + a.w)) - x, h: Math.max(...r.map(a => a.y + a.h)) - y };
    };
    // posicoes sao medidas sem as transformacoes de animacao: nada foi transformado ainda
    passos.filter(s => s.acao === 'rolar').forEach(s => {
      const a = alvo(s.alvo); if (!a?.tela.cont) return;
      const tela = a.tela, atual = rolagemEm(tela, s.t), r = caixaDe(s.alvo, s.t), vista = caixaDe(tela.id, s.t);
      const topoRola = vista.y + tela.el.offsetHeight - tela.rola.offsetHeight;
      const y = clamp(r.y + atual - topoRola - (s.margem ?? 50), 0, Math.max(0, tela.cont.offsetHeight - tela.rola.clientHeight + (s.sobra ?? 260)));
      rolagens.get(tela).push({ t: s.t, y, d: s.d ?? .9 });
    });

    // ---------- cursor, campos, cliques ----------
    const pontos = [];                                   // {t, id, clique}
    const efeitos = {};                                  // id -> [{t, k, ...}]
    const ef = (id, o) => (efeitos[id] = efeitos[id] || []).push(o);
    const rnd = sorte(def.semente || 7);
    for (const s of passos) {
      const um = Array.isArray(s.alvo) ? s.alvo[0] : s.alvo;
      const a = um ? alvo(um) : null;
      if (um && !a) continue;
      if (s.acao === 'tocar') { ef(s.alvo, { t: s.t, k: 'toque' }); a.tela.abre = s.t + .22; evento(s.t, 'toque na notificacao', 'toque de tela', 'baixa'); }
      else if (s.acao === 'etiqueta' || s.acao === 'fio') { /* desenhados por cima do quadro */ }
      else if (s.acao === 'contornar') { /* so move o contorno */ }
      else if (s.acao === 'clicar') { pontos.push({ t: s.t, id: s.alvo, clique: true }); ef(s.alvo, { t: s.t, k: 'clique' }); evento(s.t, `clique em ${s.alvo}`, 'clique de mouse', 'media'); }
      else if (s.acao === 'apontar') pontos.push({ t: s.t, id: s.alvo });
      else if (s.acao === 'digitar' || s.acao === 'colar') {
        const texto = String(s.texto ?? '');
        pontos.push({ t: s.t - .12, id: s.alvo, clique: true, fx: .2, fy: .7 });
        ef(s.alvo, { t: s.t - .12, k: 'foco' });
        const tempos = [];
        if (s.acao === 'colar') { for (let i = 0; i < texto.length; i++) tempos.push(s.t + .14); }
        else {
          let x = 0;
          for (const ch of texto) { x += (.6 + rnd() * .9) / (s.cps || 17) + (/[ .,_/]/.test(ch) ? rnd() * .07 : 0); tempos.push(x); }
          // o proximo gesto so vem depois do texto pronto: se faltar tempo, digita mais depressa
          const prox = passos.find(o => o.t > s.t && (TOCA.includes(o.acao) || o.acao === 'apontar'));
          const cabe = prox ? Math.max(.35, prox.t - s.t - .5) : 1e9;
          const k = Math.min(s.dur ?? x, cabe) / x;
          for (let i = 0; i < tempos.length; i++) tempos[i] = s.t + tempos[i] * k;
          evento(s.t, `digitacao de ${(tempos[tempos.length - 1] - s.t).toFixed(1)} s em ${s.alvo}`, 'teclado real, um trecho continuo');
        }
        pontos[pontos.length - 1].ate = (tempos[tempos.length - 1] ?? s.t) + .08;   // o cursor espera o texto
        ef(s.alvo, { t: s.t, k: 'texto', texto, tempos, ate: (tempos[tempos.length - 1] ?? s.t) + .5 });
      }
      else if (s.acao === 'abrir') { pontos.push({ t: s.t, id: s.alvo, clique: true }); ef(s.alvo, { t: s.t, k: 'abrir' }); }
      else if (s.acao === 'escolher') {
        const g = a.el, i = (a.def.itens || []).indexOf(s.item);
        if (i < 0) { erros.push(`"${s.item}" nao esta na lista ${s.alvo}`); continue; }
        if (!(efeitos[s.alvo] || []).some(x => x.k === 'abrir' && x.t < s.t)) { pontos.push({ t: s.t - .65, id: s.alvo, clique: true }); ef(s.alvo, { t: s.t - .65, k: 'abrir' }); }
        const oid = s.alvo + '::' + i; porId[oid] = { el: g.opcoes[i], tela: a.tela, def: {} };
        pontos.push({ t: s.t, id: oid, clique: true }); ef(s.alvo, { t: s.t, k: 'escolha', texto: s.item });
      }
      else if (s.acao === 'ligar' || s.acao === 'desligar') { pontos.push({ t: s.t, id: s.alvo, clique: true }); ef(s.alvo, { t: s.t, k: s.acao }); }
      else if (s.acao === 'mostrar' || s.acao === 'esconder') { [].concat(s.alvo).forEach((id, i) => { ef(id, { t: s.t + i * (s.passo ?? .12), k: s.acao }); if (s.acao === 'mostrar' && porId[id]?.el.classList.contains('tl-notif')) evento(s.t, 'chega a notificacao', 'notificacao de celular', 'media'); }); }
      else if (s.acao === 'revelar') { ef(s.alvo, { t: s.t, k: 'mostrar' }); if (s.mascara) ef(s.alvo, { t: s.t, k: 'revelar', dur: s.dur ?? .7 }); }   // sem mascara o elemento entra inteiro
      else if (s.acao === 'carregar') ef(s.alvo, { t: s.t, k: 'carregar', dur: s.dur ?? .7 });
      else if (s.acao === 'arrastar') { const d = s.dur ?? .9; pontos.push({ t: s.t, id: s.alvo, segura: true }); pontos.push({ t: s.t + d, id: s.para, clique: true, arrasta: true }); ef(s.alvo, { t: s.t, k: 'arrastar', ate: s.t + d }); }
      else if (s.acao === 'comando') { a.el.term.eventos.push(s); }
      else if (s.acao === 'aviso' || s.acao === 'dica') {
        const id = s.acao + s.n, dd = s.dur ?? 1.4;
        const q = el('tl-' + s.acao, s.acao === 'aviso' ? a.tela.corpo : mundo, esc(s.texto)); porId[id] = { el: q, tela: a.tela, def: {} };
        if (s.acao === 'dica') { const r = caixaDe(um, s.t + .3); q.style.left = clamp(r.x + r.w / 2 - q.offsetWidth / 2, 8, W - q.offsetWidth - 8) + 'px'; q.style.top = r.y - q.offsetHeight - 12 + 'px'; }
        ef(id, { t: s.t, k: 'mostrar' }); ef(id, { t: s.t + dd, k: 'esconder' }); ocultos.push(id);
      }
      else if (!['focar', 'voltar', 'rolar', 'trocar'].includes(s.acao)) erros.push(`passo ${s.n + 1}: acao desconhecida "${s.acao}"`);
    }
    pontos.sort((a, b) => a.t - b.t);

    // ---------- camera ----------
    const cam = [{ t: -9, d: 0, s: 1, x: W / 2, y: H / 2 }];
    const focos = [];
    for (const s of passos) {
      if (s.acao === 'focar') {
        const d = s.d ?? .7, r = uniao(s.alvo, s.t + d);
        const fit = Math.min(W * (s.cabe ?? (vertical ? .94 : .86)) / r.w, H * (vertical ? .5 : .72) / r.h);
        const z = Math.min(s.zoom ?? clamp(fit, 1, s.max ?? 2.4), Math.max(1, W * .98 / r.w));   // o alvo nunca sai do quadro
        cam.push({ t: s.t, d, s: z, x: r.x + r.w / 2 + (s.dx || 0), y: r.y + r.h / 2 + (s.dy || 0) });
        focos.push({ n: s.n + 1, t: s.t, d, alvo: [].concat(s.alvo), zoom: z, desfocar: s.desfocar, fim: 1e9 });
      }
      if (s.acao === 'voltar' || s.acao === 'trocar') {
        const d = s.acao === 'trocar' ? Math.min(.45, s.d ?? .75) : s.d ?? .7;
        const t = s.acao === 'trocar' ? s.t - d * .7 : s.t;
        cam.push({ t, d, s: s.acao === 'voltar' ? s.zoom ?? 1 : 1, x: W / 2, y: H / 2 });
      }
      if (['focar', 'voltar', 'trocar'].includes(s.acao)) { const u = focos[focos.length - (s.acao === 'focar' ? 2 : 1)]; if (u && u.fim === 1e9) u.fim = s.t; }
    }
    cam.sort((a, b) => a.t - b.t);
    // desfoque de contexto: irmaos de tudo que leva ate o alvo
    for (const f of focos.filter(x => x.desfocar)) {
      const meus = f.alvo.map(id => porId[id].el), fora = [];
      for (const m of meus) for (let e = m; e && !e.classList.contains('tl-tela'); e = e.parentElement)
        for (const irmao of e.parentElement.children) if (irmao !== e && !meus.some(x => irmao === x || irmao.contains(x)) && !fora.includes(irmao)) fora.push(irmao);
      f.fora = fora;
    }
    // contorno luminoso: fica no elemento de que a fala trata (o focado ou o que o cursor usa).
    // Nunca viaja nem estica de um lugar a outro: apaga onde estava e acende no destino, sempre em volta do elemento inteiro.
    const marcas = [];                                   // {t, ids}
    for (const s of passos) {
      const um = [].concat(s.alvo ?? []);
      if (s.acao === 'focar') { if (s.contorno !== undefined) marcas.push({ t: s.t + (s.d ?? .7) * .8, ids: s.contorno === false ? [] : [].concat(s.contorno) }); }
      else if (s.acao === 'contornar') marcas.push({ t: s.t, ids: um });
      else if (['clicar', 'apontar', 'digitar', 'colar', 'escolher', 'ligar', 'desligar'].includes(s.acao)) marcas.push({ t: s.t - (s.acao === 'escolher' ? .65 : .3), ids: um });
      else if (s.acao === 'trocar') marcas.push({ t: s.t - .2, ids: [] });
      else if (s.acao === 'voltar' || (s.acao === 'mostrar' && um.some(id => porId[id]?.el.classList.contains('tl-veu')))) marcas.push({ t: s.t - .12, ids: [] });
    }
    marcas.sort((a, b) => a.t - b.t);
    const contorno = el('tl-contorno', mundo), penumbra = el('tl-penumbra', mundo);
    function marcar(t) {
      let i = -1; while (i + 1 < marcas.length && marcas[i + 1].t <= t) i++;
      const m = marcas[i], prox = marcas[i + 1];
      const igual = (x, y) => x && y && x.ids.join() === y.ids.join();
      let o = 0, r = null, raio = 12;
      if (m && m.ids.length) {
        let ini = i; while (igual(marcas[ini - 1], m)) ini--;
        o = clamp((t - marcas[ini].t) / .18);
        if (prox && !igual(prox, m)) o = Math.min(o, clamp((prox.t - t) / .14));
        r = uniao(m.ids, t);
        const alvoEl = porId[m.ids[0]]?.el;
        if (alvoEl) {
          if (getComputedStyle(alvoEl).visibility === 'hidden') o = 0;                  // inclui janela que ja fechou
          raio = parseFloat(getComputedStyle(alvoEl.campo ? alvoEl.campo.cx : alvoEl).borderRadius) || 10;
          if (alvoEl.campo && m.ids.length === 1) {                  // campo: contorna a caixa, nao o rotulo
            const dy = alvoEl.campo.cx.offsetTop - (alvoEl.campo.cx.offsetParent === alvoEl ? 0 : alvoEl.offsetTop);
            r = { x: r.x, y: r.y + dy, w: r.w, h: alvoEl.campo.cx.offsetHeight };
            const pn = alvoEl.painel; if (pn && pn.style.visibility === 'visible' && !pn.classList.contains('tl-acima')) r.h += pn.offsetHeight + 8;
          }
        }
      }
      for (const e of [contorno, penumbra]) e.style.visibility = o > .01 ? '' : 'hidden';
      if (o <= .01) return;
      contorno.style.setProperty('--tl-contorno', getComputedStyle(porId[m.ids[0]].el).getPropertyValue('--tl-contorno') || '');
      const f = 7, css = { left: r.x - f + 'px', top: r.y - f + 'px', width: r.w + f * 2 + 'px', height: r.h + f * 2 + 'px', borderRadius: raio + f + 'px', opacity: o };
      Object.assign(contorno.style, css); Object.assign(penumbra.style, css);
    }
    function camEm(t) {
      let a = { s: 1, x: W / 2, y: H / 2 };
      for (const k of cam) {
        if (t < k.t) break;
        const q = k.d ? vai(clamp((t - k.t) / k.d)) : 1;
        a = { s: a.s * Math.pow(k.s / a.s, q), x: lerp(a.x, k.x, q), y: lerp(a.y, k.y, q) };
      }
      return a;
    }

    // ---------- cursor ----------
    const cur = def.cursor === false || !pontos.length ? null : el('tl-cursor', mundo, CURSOR);
    const ondas = pontos.filter(q => q.clique).map(q => ({ q, e: el('tl-onda', mundo) }));
    const lugar = (q, t) => { const r = caixaDe(q.id, t); return { x: r.x + r.w * (q.fx ?? (r.w > 420 ? .3 : .55)), y: r.y + r.h * (q.fy ?? .6) }; };
    function cursorEm(t) {
      let i = pontos.findIndex(q => q.t > t); if (i < 0) i = pontos.length;
      const a = pontos[i - 1], b = pontos[i];
      const pa = a ? lugar(a, t) : { x: W * .8, y: H * .84 };
      if (!b) return { ...pa };
      const pb = lugar(b, b.t), dist = Math.hypot(pb.x - pa.x, pb.y - pa.y);
      const viagem = b.arrasta ? b.t - a.t - .12 : clamp(.28 + dist / 2100, .3, .85);
      const de = Math.max(a ? a.ate ?? a.t + (a.clique ? .14 : 0) : 0, b.t - viagem - .06);
      const q = vai(clamp((t - de) / Math.max(.05, b.t - .06 - de)));
      const lado = (i % 2 ? 1 : -1) * Math.min(.16, dist / 4000);
      const mx = (pa.x + pb.x) / 2 - (pb.y - pa.y) * lado, my = (pa.y + pb.y) / 2 + (pb.x - pa.x) * lado;
      return { x: (1 - q) ** 2 * pa.x + 2 * (1 - q) * q * mx + q * q * pb.x, y: (1 - q) ** 2 * pa.y + 2 * (1 - q) * q * my + q * q * pb.y, segura: !!b.arrasta };
    }
    const fantasmas = Object.entries(efeitos).flatMap(([id, l]) => l.filter(x => x.k === 'arrastar').map(x => {
      const g = porId[id].el.cloneNode(true); g.className += ' tl-fantasma'; g.style.width = porId[id].el.offsetWidth + 'px'; mundo.appendChild(g); return { x, g };
    }));

    // ---------- por cima do quadro: etiqueta do passo e o fio que liga os dois sistemas ----------
    const cima = el('tl-cima', tl); cima.style.cssText = `width:${LW}px;height:${LH}px`;
    const trocasT = passos.filter(s => s.acao === 'trocar').map(s => s.t);
    const etiquetas = passos.filter(s => s.acao === 'etiqueta').map(s => ({ ...s, e: el('tl-etiqueta', cima, (s.numero ?? '') !== '' ? `<i>${esc(s.numero)}</i><span>${esc(s.texto)}</span>` : `<span>${esc(s.texto)}</span>`) }));
    // a etiqueta vive so com a camera parada e fica numa area livre: nunca sobre texto, botao, campo ou cursor
    const movimentos = [...cam.filter(k => k.t >= 0 && k.d).map(k => [k.t, k.t + k.d]), ...passos.filter(s => s.acao === 'rolar').map(s => [s.t, s.t + (s.d ?? .9)])].sort((a, b) => a[0] - b[0]);
    etiquetas.forEach((q, i) => {
      let ini = q.t;
      for (const [m0, m1] of movimentos) if (m0 <= ini + .5 && m1 > ini) ini = m1 - .08;
      const prox = etiquetas[i + 1]?.t ?? 1e9, mexe = movimentos.find(m => m[0] > ini + .3)?.[0] ?? 1e9;
      q.t = ini; q.fim = Math.min(q.dur ? ini + q.dur : 1e9, prox - .12, mexe + .05, dur);
    });
    let medindo = false, medidas = !etiquetas.length;
    const OCUPA = '.tl-caixa,.tl-botao,.tl-toggle,.tl-item,.tl-foto,.tl-celular,.tl-opcoes,.tl-contorno,.tl-cursor,.tl-dica,.tl-aviso,.tl-lado>div,.tl-lado>b,.tl-doca-fio,.tl-pedido,.tl-chip-fio,.tl-logo';
    function ocupados(base, esc2) {
      const saida = [];
      const guarda = (r, el2) => {
        let x0 = r.left, y0 = r.top, x1 = r.right, y1 = r.bottom;
        const corte = el2.closest('.tl-rola,.tl-visor');
        if (corte) { const k = corte.getBoundingClientRect(); x0 = Math.max(x0, k.left); y0 = Math.max(y0, k.top); x1 = Math.min(x1, k.right); y1 = Math.min(y1, k.bottom); }
        if (x1 - x0 > 2 && y1 - y0 > 2) saida.push([(x0 - base.left) * esc2, (y0 - base.top) * esc2, (x1 - base.left) * esc2, (y1 - base.top) * esc2]);
      };
      const visivel = e => { for (let x = e; x && x !== tl; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.visibility === 'hidden' || cs.display === 'none' || Number(cs.opacity) < .15) return false; } return true; };
      for (const raiz2 of [mundo, fio?.g].filter(Boolean)) {
        const passeio = document.createTreeWalker(raiz2, NodeFilter.SHOW_TEXT);
        for (let n = passeio.nextNode(); n; n = passeio.nextNode()) {
          if (!n.textContent.trim() || !visivel(n.parentElement)) continue;
          const faixa = document.createRange(); faixa.selectNodeContents(n);
          for (const r of faixa.getClientRects()) guarda(r, n.parentElement);
        }
        for (const e of raiz2.querySelectorAll(OCUPA)) if (visivel(e)) guarda(e.getBoundingClientRect(), e);
      }
      return saida;
    }
    function medir() {
      const base = tl.getBoundingClientRect();
      if (!base.width || getComputedStyle(tl).visibility === 'hidden') return;
      medindo = true;
      const esc2 = LW / base.width, m = vertical ? 54 : 48;
      for (const q of etiquetas) {
        const caixas = [];
        for (let t = q.t + .1; t < q.fim; t += .2) { quadro(t); caixas.push(...ocupados(base, esc2)); }
        const x0 = area.x + m, x1 = area.x + area.w - m, y0 = 40, y1 = LH - 40;
        const prefere = { centro: [(x0 + x1) / 2, y0 + 30], direita: [x1, y0 + 30], baixo: [x1, y1] }[q.lado] || [x0, y0 + 30];
        let melhor = null;
        for (const escala of [1, .86]) {
          const w = q.e.offsetWidth * escala, h = q.e.offsetHeight * escala;
          for (let y = y0; y <= y1 - h; y += 16) for (let x = x0; x <= x1 - w; x += 24) {
            const folga = 14;
            if (caixas.some(r => x < r[2] + folga && x + w > r[0] - folga && y < r[3] + folga && y + h > r[1] - folga)) continue;
            const dist = Math.hypot(x + w / 2 - prefere[0], (y + h / 2 - prefere[1]) * 1.6);
            if (!melhor || dist < melhor.dist) melhor = { x, y, escala, dist };
          }
          if (melhor) break;
        }
        q.lugar = melhor;
        if (!melhor) erros.push(`etiqueta "${q.texto}" (${q.t.toFixed(1)} s): nao ha area livre. Enquadre com mais folga ou tire a etiqueta.`);
      }
      medindo = false; medidas = true;
    }

    const fios = passos.filter(s => s.acao === 'fio');
    let fio = null;
    if (fios.length) {
      if (!def.fio?.de || !def.fio?.para) erros.push('passo "fio" pede def.fio = {de: {logo, nome}, para: {logo, nome}}');
      else {
        const g = el('tl-fio', cima), svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('width', LW); svg.setAttribute('height', LH); g.appendChild(svg);
        const faz = (n, a) => { const x = document.createElementNS(svg.namespaceURI, n); for (const k in a) x.setAttribute(k, a[k]); svg.appendChild(x); return x; };
        const trilho = faz('path', { class: 'tl-trilho' }), linha = faz('path', { class: 'tl-linha-fio' }), saida = faz('path', { class: 'tl-linha-fio' }), bola = faz('circle', { r: 17, class: 'tl-bola' });
        const lado = q => el('tl-lado', g, `<div>${q.logo ? logo(q.logo) : ''}</div><b>${esc(q.nome || '')}</b>`);
        fio = { g, trilho, linha, saida, bola, a: lado(def.fio.de), b: lado(def.fio.para), chip: el('tl-chip-fio', g), cartao: el('tl-pedido', g), doca: el('tl-doca-fio', g) };
        g.insertBefore(fio.doca, svg);
        for (const s of fios) if (s.estado === 'ligar') evento(s.t + 1.25, 'as duas pontas se ligam', 'encaixe curto', 'media');
      }
    }
    function porCima(t) {
      for (const q of etiquetas) {
        const k = Math.min(p(t, q.t, .34, mola), 1 - p(t, q.fim - .2, .2, vai)), l = q.lugar;
        const on = !medindo && l && t >= q.t && t < q.fim;
        Object.assign(q.e.style, { visibility: on ? '' : 'hidden', opacity: clamp(k * 1.6) });
        if (l) Object.assign(q.e.style, { left: l.x + 'px', top: l.y + 'px', transformOrigin: '0 0', transform: `scale(${l.escala * (.86 + .14 * k)})` });
      }
      if (!fio) return;
      const s = [...fios].reverse().find(x => t >= x.t);
      let fim = -1;
      if (s) {
        const troca = trocasT.find(x => x > s.t + .5) ?? 1e9;
        const prox = fios.find(x => x.t > s.t)?.t ?? 1e9;
        fim = Math.min(s.dur ? s.t + s.dur : s.estado === 'pedido' ? 1e9 : s.estado === 'ligar' ? troca + .25 : s.t + 2.2, prox);
      }
      const on = s && t < fim;
      fio.g.style.visibility = on ? '' : 'hidden';
      if (!on) return;
      const u = t - s.t, dock = s.estado === 'copiar' || s.estado === 'colar', grande = s.estado === 'ligar';
      const x0 = area.x, aw = area.w, emColuna = estreito;
      const tam = dock ? 104 : grande ? (emColuna ? 290 : 340) : (vertical ? 150 : emColuna ? 190 : 250);
      let ax, bx, y;
      if (dock) { y = LH - (vertical ? 330 : 128); ax = x0 + aw / 2 - Math.min(440, aw / 2 - 150); bx = x0 + aw / 2 + Math.min(440, aw / 2 - 150); }
      else if (grande) { y = LH / 2 - 20; ax = x0 + aw * (emColuna ? .23 : .27); bx = x0 + aw * (emColuna ? .77 : .73); }
      else if (vertical) { y = 140; ax = 250; bx = LW - 250; }
      else { y = LH / 2 - 20; ax = x0 + aw * (emColuna ? .14 : .151); bx = x0 + aw * (emColuna ? .39 : .411); }
      const poe = (e, x, k) => Object.assign(e.style, { left: x - tam / 2 + 'px', top: y - tam / 2 + 'px', width: tam + 'px', height: tam + 'px', opacity: clamp(k * 2), transform: `scale(${lerp(.7, 1, k)})` });
      const entra = p(t, fim - .25, .25, vai);
      fio.g.style.opacity = 1 - (fim < 1e8 ? entra : 0);
      poe(fio.a, ax, grande ? p(t, s.t, .5, mola) : p(t, s.t, .3, mola));
      poe(fio.b, bx, grande ? p(t, s.t + .5, .5, mola) : p(t, s.t, .3, mola));
      const mini = dock || (vertical && s.estado === 'pedido');     // em pe, o celular fica logo abaixo: sem nome nas pontas
      fio.a.classList.toggle('tl-mini', mini); fio.b.classList.toggle('tl-mini', mini);
      const x1 = ax + tam / 2 + 14, x2 = bx - tam / 2 - 14, meio = (x1 + x2) / 2;
      fio.trilho.setAttribute('d', `M${x1} ${y}L${x2} ${y}`);
      // quanto do fio ja existe: ligar = inteiro (a ideia); copiar = sai do destino ate o meio; colar = do meio ate a origem
      let de = x1, ate = x2;
      if (grande) { de = x1; ate = lerp(x1, x2, p(t, s.t + .95, .5, vai)); }
      else if (s.estado === 'copiar') { de = lerp(x2, meio, p(t, s.t + .1, .7, vai)); ate = x2; }
      else if (s.estado === 'colar') { de = lerp(meio, x1, p(t, s.t + .1, .6, vai)); ate = x2; }
      fio.linha.setAttribute('d', `M${de} ${y}L${ate} ${y}`);
      fio.linha.style.visibility = ate - de > 2 ? '' : 'hidden';
      const chip = dock && s.texto && !(s.estado === 'colar' && u > .75);
      fio.chip.style.visibility = chip ? '' : 'hidden';
      if (chip) { fio.chip.innerHTML = ic('link', 30) + esc(s.texto); Object.assign(fio.chip.style, { left: de + 'px', top: y + 'px', opacity: clamp(u / .15) }); }
      Object.assign(fio.doca.style, dock ? { visibility: '', left: ax - 100 + 'px', top: y - 84 + 'px', width: bx - ax + 200 + 'px', height: '190px' } : { visibility: 'hidden' });
      // pedido: a bola percorre loja -> plataforma -> celular (o aviso aparece quando ela chega)
      const ped = s.estado === 'pedido';
      fio.cartao.style.visibility = ped && s.texto ? '' : 'hidden';
      fio.saida.style.visibility = fio.bola.style.visibility = ped ? '' : 'hidden';
      if (ped) {
        if (s.texto) { fio.cartao.innerHTML = `<b>${esc(s.texto)}</b><span>${esc(s.detalhe || '')}</span>`; const k = p(t, s.t + .15, .4, mola); Object.assign(fio.cartao.style, { left: (vertical ? (ax + bx) / 2 : ax) + 'px', top: y + (vertical ? -62 : tam / 2 + 74) + 'px', opacity: clamp(k * 2), transform: `translate(-50%,${(1 - k) * 30}px)` }); }
        const x3 = bx + tam / 2 + 14, x4 = vertical ? x3 : area.x + area.w * (estreito ? .53 : .617), k1 = p(t, s.t + .55, .55, vai), k2 = p(t, s.t + 1.1, .4, vai);
        fio.saida.setAttribute('d', `M${x3} ${y}L${lerp(x3, x4, k2)} ${y}`);
        fio.saida.style.visibility = k2 > 0 && !vertical ? '' : 'hidden';
        fio.bola.setAttribute('cx', k2 > 0 ? lerp(x3, x4, k2) : lerp(x1, x2, k1)); fio.bola.setAttribute('cy', y);
        fio.bola.style.visibility = k1 > 0 && k2 < 1 ? '' : 'hidden';
      }
    }

    // ---------- desenho de um instante ----------
    const interativos = Object.entries(porId);
    function quadro(t) {
      if (!medidas && !medindo) medir();
      const i = trocas.filter(x => x.t <= t).length - 1, atual = trocas[Math.max(0, i)], ant = trocas[i - 1];
      const k = atual.d ? clamp((t - atual.t) / atual.d) : 1;
      const fixas = atual.tr === 'encolher' && ant ? [{ de: ant.tela, troca: atual }] : [];   // fica no canto ate a proxima troca
      for (const tela of telas) Object.assign(tela.el.style, { visibility: 'hidden', transform: '', transformOrigin: '', opacity: 1, filter: '', zIndex: 1 });
      const mostra = (tela, tr, z = 1, o = 1, origem = '50% 50%', filtro = '') => Object.assign(tela.el.style, { visibility: 'visible', transform: tr, zIndex: z, opacity: o, transformOrigin: origem, filter: filtro });
      const canto = (tela, q) => { const cx = W * (vertical ? .74 : .83) - (tela.r.x + tela.r.w / 2), cy = H * (vertical ? .12 : .8) - (tela.r.y + tela.r.h / 2); return `translate(${cx * q}px,${cy * q}px) scale(${lerp(1, .24, q)})`; };
      const nova = atual.tela, velha = k < 1 && ant ? ant.tela : null;
      if (!velha) mostra(nova, '', 2);
      else {
        const q = vai(k);
        if (atual.tr === 'virar') {
          const enc = 1 - .12 * Math.sin(q * Math.PI);
          if (q < .5) mostra(velha, `perspective(2600px) rotateY(${-180 * q}deg) scale(${enc})`, 3);
          else mostra(nova, `perspective(2600px) rotateY(${180 * (1 - q)}deg) scale(${enc})`, 3);
        } else if (atual.tr === 'livro') {
          mostra(nova, `scale(${.94 + .06 * q})`, 2);
          if (q < .98) mostra(velha, `perspective(2600px) rotateY(${-105 * q}deg)`, 3, 1, '0% 50%', `brightness(${1 - .35 * q})`);
        } else if (atual.tr === 'nascer') {
          const de = atual.de ? caixaDe(atual.de, t) : { x: W / 2 - 30, y: H - 90, w: 60, h: 60 };
          const m = mola(k), dx = de.x + de.w / 2 - (nova.r.x + nova.r.w / 2), dy = de.y + de.h / 2 - (nova.r.y + nova.r.h / 2);
          mostra(velha, '', 1);
          mostra(nova, `translate(${dx * (1 - m)}px,${dy * (1 - m)}px) scale(${lerp(de.w / nova.r.w, 1, m)})`, 3, clamp(k * 6));
        } else if (atual.tr === 'encolher') mostra(nova, `translateY(${(1 - q) * H * .1}px) scale(${.9 + .1 * q})`, 2, clamp(q * 2));
        else if (atual.tr === 'fundir') { mostra(velha, '', 2, 1 - q); mostra(nova, `scale(${.97 + .03 * q})`, 3, q); }
        else { mostra(velha, `translateX(${-W * 1.05 * q}px)`, 2); mostra(nova, `translateX(${W * 1.05 * (1 - q)}px)`, 3); }
      }
      // "manter": a tela anterior fica atras, apagada (janela por cima de janela)
      if (atual.manter && ant && !velha) mostra(ant.tela, '', 1, 1, '50% 50%', 'brightness(.5) blur(3px)');
      else if (atual.manter && ant && atual.tr === 'nascer') Object.assign(ant.tela.el.style, { filter: `brightness(${1 - .5 * vai(k)}) blur(${3 * vai(k)}px)` });
      fixas.forEach(f => mostra(f.de, canto(f.de, f.troca === atual ? vai(k) : 1), 4));
      for (const tela of telas) if (tela.cont) tela.cont.style.transform = `translateY(${-rolagemEm(tela, t)}px)`;
      for (const tela of telas) if (tela.trava) {          // toque na notificacao: o bloqueio sobe e a conversa aparece
        const q = tela.abre == null ? 0 : p(t, tela.abre, .42, vai);
        tela.trava.style.transform = `translateY(${-q * 101}%)`; tela.trava.style.visibility = q >= 1 ? 'hidden' : '';
        const d2 = tela.abre == null ? -1 : t - (tela.abre - .22), nt = tela.trava.querySelector('.tl-notif');
        Object.assign(tela.toque.style, d2 >= 0 && d2 < .45 ? { visibility: '', left: nt.offsetLeft + nt.offsetWidth * .62 + 'px', top: nt.offsetTop + nt.offsetHeight * .66 + 'px', opacity: 1 - clamp((d2 - .25) / .2), transform: `translate(-50%,-50%) scale(${1.5 - .5 * sai(clamp(d2 / .18))})` } : { visibility: 'hidden' });
      }
      // elementos
      for (const [id, a] of interativos) {
        const l = efeitos[id] || [], e = a.el;
        if (e.classList.contains('tl-tela')) continue;
        const antigos = l.filter(x => t >= x.t);
        let vis = !ocultos.includes(id), tv = -9;
        for (const x of antigos) { if (x.k === 'mostrar') { vis = true; tv = x.t; } if (x.k === 'esconder') { vis = false; tv = x.t; } }
        let s = 1, y = 0;
        const rev = antigos.filter(x => x.k === 'revelar').pop();
        if (ocultos.includes(id) || l.some(x => x.k === 'esconder' || x.k === 'mostrar')) {
          const q = p(t, tv, .34, vis ? mola : sai), ap = vis ? clamp((t - tv) / .12) : 1 - clamp((t - tv) / .18);
          e.style.opacity = tv < 0 ? (vis ? 1 : 0) : ap; e.style.visibility = vis || (tv >= 0 && ap > .01) ? '' : 'hidden';
          const caixaM = e.classList.contains('tl-veu') ? e.firstChild : null;
          if (caixaM) caixaM.style.transform = `scale(${vis ? lerp(.94, 1, q) : 1})`;
          else if (vis && tv >= 0 && !rev) { s *= lerp(.94, 1, q); y = e.classList.contains('tl-notif') ? -(1 - q) * 90 : (1 - q) * 18; }
          e.dataset.k = vis ? (tv < 0 ? 1 : clamp((t - tv) / .5)) : 0;
          if (rev) { e.style.opacity = 1; e.style.clipPath = t - rev.t < rev.dur ? `inset(0 ${(1 - p(t, rev.t, rev.dur, vai)) * 100}% 0 0)` : ''; }
        }
        const clique = antigos.filter(x => x.k === 'clique').pop();
        if (clique && t - clique.t < .3) s *= 1 - .08 * Math.sin((t - clique.t) / .3 * Math.PI);
        if (e.classList.contains('tl-botao') || e.classList.contains('tl-item')) e.classList.toggle('tl-sobre', pontos.some(q => q.id === id && t > q.t - .18 && t < q.t + .35));
        if (e.classList.contains('tl-item') || e.classList.contains('tl-arquivo') || e.classList.contains('tl-app')) e.classList.toggle('tl-ligado', !!clique);
        if (!e.classList.contains('tl-dica')) e.style.transform = s !== 1 || y ? `translateY(${y}px) scale(${s})` : '';
        const lig = antigos.filter(x => x.k === 'ligar' || x.k === 'desligar').pop();
        if (l.some(x => x.k === 'arrastar')) e.style.visibility = antigos.some(x => x.k === 'arrastar' && t >= x.ate) ? 'hidden' : '';
        if (e.classList.contains('tl-toggle')) e.classList.toggle('tl-ligado', lig ? lig.k === 'ligar' : e.ligadoInicial);
        if (e.campo) {
          const { cx, txt, pisca, inicial, dica } = e.campo;
          let v = inicial, foco = false, digitando = false, flash = 0, fimTexto = 0;
          for (const x of antigos) {
            if (x.k === 'texto') { let n = 0; while (n < x.tempos.length && x.tempos[n] <= t) n++; v = x.texto.slice(0, n); fimTexto = x.tempos[x.tempos.length - 1]; foco = t < x.ate; digitando = n < x.texto.length; if (n && x.tempos[0] === fimTexto) flash = 1 - clamp((t - fimTexto) / .5); }
            if (x.k === 'foco' && t < x.t + .6) foco = true;
            if (x.k === 'escolha') { v = x.texto; fimTexto = x.t; }
          }
          txt.textContent = v || dica; txt.className = v ? '' : 'tl-vazio';
          txt.style.background = flash ? `color-mix(in srgb,var(--tl-cor) ${flash * 30}%,transparent)` : '';
          cx.classList.toggle('tl-foco', foco || !!(e.painel && e.painel.style.visibility === 'visible'));
          pisca.style.display = foco && (digitando || Math.floor(t * 2.4) % 2 === 0) ? '' : 'none';
          if (e.ajuda) e.ajuda.style.opacity = v ? clamp((t - fimTexto - .1) / .2) : 0;
        }
        if (e.painel) {
          const ab = antigos.filter(x => x.k === 'abrir').pop(), es = antigos.filter(x => x.k === 'escolha').pop();
          const fechando = es && ab && es.t >= ab.t;
          const q = ab ? p(t, ab.t + .05, .3, mola) : 0, f = fechando ? clamp((t - es.t - .16) / .07) : 0;
          e.painel.style.visibility = ab && f < 1 ? 'visible' : 'hidden';
          e.painel.style.opacity = clamp(q * 2) * (1 - f); e.painel.style.transform = `scaleY(${.6 + .4 * q})`;
          e.style.position = 'relative'; e.style.zIndex = ab && f < 1 ? 30 : '';
          e.opcoes.forEach((o, j) => o.classList.toggle('tl-sobre', pontos.some(z => z.id === id + '::' + j && t > z.t - .2)));
        }
        const car = l.find(x => x.k === 'carregar');
        if (car) {
          car.g = car.g || el('tl-gira', mundo);
          const on = t >= car.t && t < car.t + car.dur; car.g.style.display = on ? '' : 'none';
          if (on) { const r = caixaDe(id, t); Object.assign(car.g.style, { left: r.x + r.w / 2 - 22 + 'px', top: r.y + r.h / 2 - 22 + 'px', transform: `rotate(${(t - car.t) * 520}deg)` }); }
        }
        if (e.term) {
          let html = e.term.linhas.map(x => `<div class="tl-saida">${esc(x)}</div>`).join('');
          for (const s2 of e.term.eventos) {
            if (t < s2.t) continue;
            const n = Math.floor((t - s2.t) * (s2.cps || 20));
            html += `<div><span class="tl-prompt">$ </span>${esc(s2.texto.slice(0, n))}${n < s2.texto.length ? '<i class="tl-pisca"></i>' : ''}</div>`;
            const fim = s2.t + s2.texto.length / (s2.cps || 20) + .4;
            (s2.saida || []).forEach((x, j) => { if (t > fim + j * .18) html += `<div class="tl-saida">${esc(x)}</div>`; });
          }
          e.innerHTML = html;
        }
      }
      // desfoque de contexto
      for (const f of focos) if (f.fora) {
        const w = Math.min(p(t, f.t, f.d, vai), 1 - p(t, f.fim, .4, vai));
        for (const e of f.fora) { e.style.filter = w > .02 ? `blur(${3.5 * w}px)` : ''; }
      }
      // camera: segue o roteiro dos focos, com deriva minima
      const q = camEm(t), z = q.s * (def.deriva ? 1.004 + .005 * Math.sin(t * .55) : 1);
      let cx = q.x, cy = q.y;
      if (q.s > 1.001) { const m = clamp((q.s - 1) / .25); cx = lerp(cx, clamp(cx, W / 2 / q.s - W * .04, W - W / 2 / q.s + W * .04), m); cy = lerp(cy, clamp(cy, H / 2 / q.s - H * .04, H - H / 2 / q.s + H * .04), m); }
      mundo.style.transform = `translate(${area.x + area.w / 2 - cx * z * B}px,${area.y + area.h / 2 - cy * z * B}px) scale(${z * B})`;
      // menu cortado pela borda do enquadramento vira fundo desfocado, nunca palavra pela metade
      const esquerda = cx - area.x / (z * B) - W / 2 / z;
      for (const tela of telas) {
        const mn = tela.menu; if (!mn || tela.el.style.visibility === 'hidden') continue;
        let x = 0; for (let e2 = mn; e2 && e2 !== mundo; e2 = e2.offsetParent) x += e2.offsetLeft;
        const corte = esquerda > x + 6 && esquerda < x + mn.offsetWidth ? clamp((esquerda - x - 6) / 30) : 0;
        mn.style.filter = corte ? `blur(${5 * corte}px)` : '';
      }
      marcar(t); porCima(t);
      // cursor e cliques
      const tam = 1.2 / Math.pow(q.s, .55);
      if (cur) {
        const c2 = cursorEm(t), ult = pontos.filter(x => x.clique && t >= x.t).pop(), dc = ult ? t - ult.t : 9;
        const fora = !pontos.some(x => x.t > t - 1.5 && x.t < t + 1.2 && porId[x.id].tela === atual.tela) && !pontos.some(x => x.t <= t && x.t >= atual.t && porId[x.id].tela === atual.tela);
        cur.style.opacity = fora ? 0 : clamp((t - Math.max(0, pontos[0].t - 1)) / .2);
        cur.style.transform = `translate(${c2.x}px,${c2.y}px) scale(${tam * (dc < .18 ? 1 - .22 * Math.sin(dc / .18 * Math.PI) : c2.segura ? .9 : 1)})`;
        for (const { x, g } of fantasmas) {
          const on = t >= x.t && t < x.ate; g.style.display = on ? '' : 'none'; g.style.visibility = '';
          if (on) { g.style.left = c2.x - g.offsetWidth / 2 + 'px'; g.style.top = c2.y - g.offsetHeight / 2 + 'px'; g.style.opacity = .85; g.style.transform = 'rotate(-4deg)'; }
        }
      }
      for (const { q: pt, e } of ondas) {
        const d = t - pt.t;
        if (d < 0 || d > .4) { e.style.visibility = 'hidden'; continue; }
        const l = lugar(pt, pt.t), r = sai(d / .4);
        Object.assign(e.style, { visibility: '', opacity: 1 - r, transform: `translate(${l.x}px,${l.y}px) scale(${(.3 + r) * tam})` });
      }
      for (const fn of quadros) fn(t);
    }

    // conferencia: no auge de cada foco, a letra do alvo tem de chegar a 34 px no quadro
    function conferir() {
      const out = [...erros];
      for (const f of focos) {
        let menor = 1e9, quem = '';
        for (const id of f.alvo) {
          const a = porId[id]; if (!a) continue;
          const nos = [a.el, ...a.el.querySelectorAll('*')].filter(n => [...n.childNodes].some(x => x.nodeType === 3 && x.textContent.trim()) && !n.closest('.tl-opcoes,.tl-hora'));
          for (const n of nos) { const v = parseFloat(getComputedStyle(n).fontSize); if (v < menor) { menor = v; quem = n.textContent.trim().slice(0, 30); } }
        }
        const px = menor * f.zoom * B;
        f.px = menor < 1e9 ? Math.round(px) : null;
        if (menor < 1e9 && px < 33.5) out.push(`passo ${f.n} (${f.t.toFixed(1)} s): texto "${quem}" fica com ${px.toFixed(0)} px no foco (minimo 34). Foque uma parte menor ou use "zoom".`);
        const foto = f.alvo.map(id => porId[id]?.el.closest?.('.tl-foto')).find(Boolean);
        if (foto) { const img = foto.querySelector('img'); if (img.naturalWidth && f.zoom * B * foto.offsetWidth > img.naturalWidth * 1.35) out.push(`passo ${f.n}: zoom ${f.zoom.toFixed(1)}x amplia a foto alem da resolucao dela; capture em escala maior ou use o modo reconstrucao.`); }
      }
      return out;
    }

    // ---------- registro ----------
    const imagens = () => Promise.all([...tl.querySelectorAll('img')].map(i => i.decode().catch(() => { erros.push('imagem que nao abriu: ' + i.getAttribute('src')); })));
    const anterior = window.NEX_ESPERA;
    window.NEX_ESPERA = async () => { if (anterior) await anterior(); await imagens(); };
    quadro(0);
    if (!opcoes.manual) {
      if (c.tl && window.gsap) { const v = { k: 0 }; c.tl.to(v, { k: 1, duration: dur, ease: 'none', onUpdate: () => quadro(c.tl.time()) }, 0); }
      else if (window.NEX?.aoTempo) window.NEX.aoTempo(tl, quadro);
      const nex = window.NEX;                          // sem efeito sonoro aqui: os momentos saem em `eventos` para escolher som real
      if (nex?.borrar) for (const k of [...cam, ...trocas]) if (k.t >= 0 && k.d) nex.borrar(tl, k.t + k.d * .2, k.d * .6);
    }
    const avisos = telas.filter(x => x.meta.modo === 'esquema').map(x => `tela "${x.id}" e esquema (aparencia nao vista): diga isso ao usuario e em fontes.md`);
    return { el: tl, quadro, conferir, focos, eventos, erros, avisos, W: LW, H: LH };
  }
  return { montar };
})();
// tipo de cena do motor: dados.tela (ou os proprios dados) e a descricao
window.TIPOS = window.TIPOS || {};
window.TIPOS.tela = window.TIPOS.tela || ((raiz, c) => TELAS.montar((c.pessoa ? c.camadas?.atras : c.camadas?.interface) || raiz, c.dados.tela || c.dados, c));
// objeto que atravessa cenas: props {def, dur, estilo}; o estado "momento" e o segundo dentro do roteiro da tela
window.OBJETOS = window.OBJETOS || {};
window.OBJETOS.tela = window.OBJETOS.tela || {
  criar(raiz, props) {
    const casca = document.createElement('div'); casca.style.cssText = 'position:absolute;width:1920px;height:1080px'; raiz.appendChild(casca);
    casca.tela = TELAS.montar(casca, { transparente: true, ...props.def }, { dur: props.dur ?? 60, estilo: props.estilo, tema: props.tema }, { manual: true });
    return casca;
  },
  desenhar(el, estado) {
    // x,y = centro no quadro; se o motor ja posiciona a caixa, so o conteudo e desenhado
    if (!el.parentElement?.style.transform) {
      el.style.left = (estado.x ?? 960) + 'px'; el.style.top = (estado.y ?? 540) + 'px';
      el.style.transform = `translate(-50%,-50%) rotate(${estado.giro ?? 0}deg) scale(${estado.escala ?? 1})`;
    }
    el.tela.quadro(estado.momento ?? 0);
  }
};

// Pecas de interface: janela, cartao, campo que digita, botao, cursor com nome, linha do tempo, notificacao, icone.
(() => {
  const { E, p, lerp, clamp, chaves, aoTempo, borrar, som, por, mover } = NEX;
  const caixa = (pai, cls, o) => {
    const e = NEX.el('div', cls + ' ' + (o.classe || ''), null, pai);
    for (const [k, c] of [['x', 'left'], ['y', 'top'], ['w', 'width'], ['h', 'height']]) if (o[k] != null) e.style[c] = o[k] + 'px';
    if (o.css) e.style.cssText += o.css;
    return e;
  };
  const cartao = (pai, o = {}) => { const e = caixa(pai, 'nx-cartao', o); if (o.html) e.innerHTML = o.html; return e; };
  function janela(pai, o = {}) {
    const e = caixa(pai, 'nx-janela', o);
    NEX.el('div', 'nx-barra', `<i></i><i></i><i></i><b>${o.titulo || ''}</b>`, e);
    e.corpo = NEX.el('div', 'nx-corpo', o.html || null, e);
    return e;
  }
  // campo que digita a partir de t, `cps` letras por segundo
  function campo(pai, texto, o = {}) {
    const e = caixa(pai, 'nx-campo', o), s = NEX.el('span', null, null, e), c = NEX.el('i', 'nx-cursor-texto', null, e);
    const t0 = o.t ?? 0, cps = o.cps ?? 22;
    aoTempo(e, tc => { s.textContent = texto.slice(0, Math.max(0, Math.floor((tc - t0) * cps))); c.style.opacity = Math.floor(tc * 3) % 2 ? 0 : 1; });
    for (let i = 0; i < texto.length; i += 2) som(e, t0 + i / cps, 'tecla', .22);
    return e;
  }
  // botao que afunda quando clicado (tempos em `cliques`)
  function botao(pai, html, o = {}) {
    const e = caixa(pai, 'nx-botao', o); e.innerHTML = html;
    aoTempo(e, tc => {
      const c = (o.cliques ?? []).filter(t => tc >= t).pop();
      const k = c == null ? 1 : p(tc, c, .28, E.linear);
      e.style.transform = `scale(${1 - Math.sin(k * Math.PI) * .12})`;
      e.classList.toggle('ligado', c != null && tc - c < (o.aceso ?? .5));
    });
    return e;
  }
  // cursor com nome (lado: 'esquerda' poe a etiqueta a esquerda): pontos [{t, x, y, clique}]; o caminho faz curva e desacelera antes de chegar
  function cursor(pai, nome, cor, pontos, o = {}) {
    const e = NEX.el('div', 'nx-cursor', `<svg viewBox="0 0 24 24"><path d="M3 2l17 9.5-7.6 1.6L9 21z" fill="${cor}" stroke="#fff" stroke-width="1.6"/></svg><b style="background:${cor};color:${o.corTexto || '#10120f'}">${nome}</b>`, pai);
    if (o.lado === 'esquerda') e.classList.add('nx-esquerda');
    const anel = NEX.el('div', 'nx-anel', null, pai); anel.style.borderColor = cor;
    aoTempo(e, tc => {
      let i = 0; while (i < pontos.length - 1 && tc >= pontos[i + 1].t) i++;
      const a = pontos[i], b = pontos[i + 1] || a;
      const sai = a.espera ?? Math.max(a.t, b.t - (b.viagem ?? .42));
      const k = b === a ? 1 : E.vai(clamp((tc - sai) / Math.max(.01, b.t - sai)));
      const mx = (a.x + b.x) / 2 + (b.y - a.y) * .22 * (i % 2 ? -1 : 1), my = (a.y + b.y) / 2 - (b.x - a.x) * .22 * (i % 2 ? -1 : 1);
      const x = (1 - k) ** 2 * a.x + 2 * (1 - k) * k * mx + k * k * b.x + Math.sin(tc * 2.3 + pontos[0].x) * 4;
      const y = (1 - k) ** 2 * a.y + 2 * (1 - k) * k * my + k * k * b.y + Math.cos(tc * 2.9 + pontos[0].y) * 3;
      const c = pontos.filter(q => q.clique && tc >= q.t).pop(), dc = c ? tc - c.t : 9;
      e.style.transform = `translate(${x}px,${y}px) scale(${dc < .16 ? 1 - Math.sin(dc / .16 * Math.PI) * .2 : 1})`;
      if (dc < .34) {
        const r = E.sai(dc / .34);
        anel.style.opacity = 1 - r; anel.style.transform = `translate(${c.x}px,${c.y}px) scale(${.25 + r * 1.3})`;
      } else anel.style.opacity = 0;
    });
    pontos.forEach((q, i) => {
      if (q.clique) som(e, q.t, 'clique', q.ganho ?? .7);
      if (i && Math.hypot(q.x - pontos[i - 1].x, q.y - pontos[i - 1].y) > 200) borrar(e, q.t - (q.viagem ?? .42) * .7, (q.viagem ?? .42) * .45);
    });
    return e;
  }
  // linha do tempo com agulha: trilhas [{nome, cor}], blocos [{trilha, de, ate, rotulo}] (o bloco cresce no segundo `de`)
  function linhaDoTempo(pai, o = {}) {
    const e = caixa(pai, 'nx-tempo', o), dur = o.dur ?? 5, rot = o.rotulos ?? 130, util = o.w - rot - 16, alt = (o.h - 16) / o.trilhas.length;
    o.trilhas.forEach((tr, i) => {
      const l = NEX.el('div', 'nx-trilha', `<b style="color:${tr.cor}">${tr.nome}</b>`, e);
      Object.assign(l.style, { top: 8 + i * alt + 'px', height: alt - 5 + 'px' });
    });
    const blocos = (o.blocos ?? []).map(b => {
      const d = NEX.el('div', 'nx-bloco', b.rotulo || '', e), tr = o.trilhas[b.trilha];
      Object.assign(d.style, { left: rot + util * b.de / dur + 'px', top: 8 + b.trilha * alt + 'px', height: alt - 5 + 'px', background: tr.cor });
      return [d, b];
    });
    const ag = NEX.el('div', 'nx-agulha', null, e);
    aoTempo(e, tc => {
      ag.style.transform = `translateX(${rot + util * clamp(tc / dur)}px)`;
      for (const [d, b] of blocos) {
        d.style.width = util * (b.ate - b.de) / dur * p(tc, b.de, .26, E.ricochete) + 'px';
        d.style.visibility = tc < b.de ? 'hidden' : '';
        d.style.filter = tc - b.de < .18 ? 'brightness(1.7)' : '';
      }
    });
    return e;
  }
  // icone de app com o SVG de verdade (sem deformar). o.logo = caminho em web/ ; o.fundo = cor da placa
  function icone(pai, logo, o = {}) {
    const t = o.tam ?? 160, e = caixa(pai, 'nx-icone', { ...o, w: t, h: t });
    e.style.background = o.fundo ?? '#fff';
    if (/^<svg/.test(logo)) e.innerHTML = logo; else NEX.el('img', null, null, e).src = logo;
    if (o.t != null) mover(e, 0, { entra: o.t, sai: o.sai, dy: o.dy ?? 90, de: .2, giro: o.giro ?? -14, sons: o.som ?? 'pop', flutua: o.flutua ?? 8, fase: (o.x ?? 0) / 100 });
    return e;
  }
  // notificacao que entra com ricochete
  function notificacao(pai, o = {}) {
    const e = caixa(pai, 'nx-notificacao', o);
    e.innerHTML = `<div class="nx-ico"></div><div><small>${o.app || ''} <span>agora</span></small><b>${o.titulo || ''}</b><p>${o.texto || ''}</p></div>`;
    icone(e.firstChild, o.logo, { tam: o.tamIco ?? 112, fundo: o.fundoIco });
    if (o.t != null) mover(e, 0, { entra: o.t, sai: o.sai, dy: o.dy ?? 260, de: .8, d: .42, e: E.mola, sons: 'ding', flutua: 4 });
    return e;
  }
  Object.assign(NEX, { janela, cartao, campo, botao, cursor, linhaDoTempo, icone, notificacao });
})();

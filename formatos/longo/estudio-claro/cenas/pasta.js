/* Repositorio ou pasta que se abre. variacao 0 pasta solta arquivos · 1 janela com lista · 2 pasta a esquerda, arquivo aberto a direita.
   dados: titulo, nome, arquivos:[{nome,quando}], abre (ancora), conteudo[] (linhas do arquivo) */
TIPOS['pasta'] = NEXL.tipo((raiz, c) => {
  const { el, p, E, lerp, por } = c, d = c.dados, v = c.variacao % 3, K = c.K, L = d.arquivos || [{ nome: 'resumo' }, { nome: 'mapa' }, { nome: 'testes' }];
  const ta = c.t(d.abre, 1);
  if (d.titulo) c.titulo(raiz, d.titulo, { y: 100, tam: 96, sublinha: true });
  if (v === 1) {
    const j = c.cartao(raiz, 460, 280, 1000, 140 + L.length * 96, { h: 1.6 });
    ['#ff5f57', '#febc2e', '#28c840'].forEach((cor, i) => el('abs', j, '', { left: 36 + i * 32 + 'px', top: '36px', width: '20px', height: '20px', borderRadius: '10px', background: cor }));
    el('abs forte', j, d.nome || 'projeto', { left: '160px', top: '26px', fontSize: '36px' }); c.entra(j, .15, { dy: 500, rx: 20, som: 'whoosh' });
    L.forEach((k, i) => { const l = el('abs', j, `${c.icone('livro', c.acento(i), 48)}<span style="margin-left:22px">${k.nome}</span>`, { left: '58px', top: 118 + i * 96 + 'px', fontSize: '42px', display: 'flex', alignItems: 'center', fontWeight: 650 }); c.entra(l, c.t(k.quando, ta + i * .25), { dx: -90, dy: 0, som: 'clique', flutua: 0 }); });
    return;
  }
  const cx = v === 2 ? 480 : 960, W = 640, H = 430, y = 560;
  const fundo = el('abs', raiz, '', { left: cx - W / 2 + 'px', top: y + 'px', width: W + 'px', height: H - 60 + 'px', borderRadius: '30px', background: K.destaque, filter: 'brightness(.72)' });
  c.entra(fundo, .1, { dy: 500, s: .7, som: 'baque' });
  const arqs = L.map((k, i) => { const e = c.cartao(raiz, cx - 140, y + 30, 280, 320, { h: 1 }); e.innerHTML = `<div class="abs" style="left:30px;top:34px">${c.icone('livro', c.acento(i), 84)}</div>` + [0, 1, 2].map(q => `<div class="abs" style="left:32px;top:${146 + q * 30}px;width:${204 - q * 38}px;height:12px;border-radius:6px;background:${K.cor2}"></div>`).join('') + `<div class="abs forte" style="left:30px;bottom:34px;font-size:34px">${k.nome}</div>`; return e; });
  const frente = el('abs forte', raiz, d.nome || 'projeto', { left: cx - W / 2 - 14 + 'px', top: y + 120 + 'px', width: W + 28 + 'px', height: H - 160 + 'px', borderRadius: '30px', background: K.destaque, color: '#fff', fontSize: '58px', padding: '150px 44px 0', transformOrigin: '50% 100%', boxShadow: c.sombra(1.6) });
  c.a(t => {
    const ent = p(t, .1, .8, E.mola), ab = p(t, ta, .8, E.mola);
    por(frente, { y: (1 - ent) * 500, rx: -24 * ab, persp: 1400, o: Math.min(1, ent * 2), blur: (1 - p(t, .1, .35)) * 10 });
    arqs.forEach((e, i) => { const k = p(t, c.t(L[i].quando, ta + i * .18), .9, E.mola), u = i - (L.length - 1) / 2, passo = Math.min(310, (v === 2 ? 720 : 1500) / L.length);
      por(e, { x: u * passo * k, y: -370 * k + Math.abs(u) * 40 * k + Math.sin(t * 1.5 + i) * 4, r: u * 8 * k, o: Math.min(1, ent * 2), s: lerp(.75, 1, k) }); });
  });
  c.som(ta, 'whoosh', .3); c.borrar(ta, .4); L.forEach((_, i) => c.som(ta + i * .18, 'pop', .3));
  if (v === 2) { const t2 = c.cartao(raiz, 940, 300, 840, 640, { h: 1.6 }); c.entra(t2, ta + .5, { dx: 800, ry: -24, som: 'swish' });
    (d.conteudo || ['', '', '', '', '', '']).forEach((linha, i) => { const l = el('abs', t2, '', { left: '60px', top: 80 + i * 84 + 'px', fontSize: '38px', whiteSpace: 'nowrap', fontWeight: 650 });
      if (linha) c.digita(l, linha, ta + 1 + i * .35, 40); else l.style.cssText += `;width:${660 - (i % 3) * 110}px;height:22px;border-radius:11px;background:${K.cor2}`; }); }
});

// Tipografia em movimento: entrada por letra, palavra ou linha com mascara; palavra gigante; numero que rola.
(() => {
  const { E, p, por, aoTempo, borrar, som } = NEX;
  // quebra o texto em pedacos animaveis; *palavra* ganha a classe de destaque (troca de fonte)
  function partes(el, texto, modo) {
    el.textContent = '';
    const out = [];
    texto.split('\n').forEach(linha => {
      const l = NEX.el('span', 'nx-linha', null, el);
      const pedacos = modo === 'linha' ? [linha] : linha.split(' ');
      pedacos.forEach((palavra, i) => {
        const chave = /^\*.*\*$/.test(palavra); if (chave) palavra = palavra.slice(1, -1);
        const w = NEX.el('span', 'nx-palavra' + (chave ? ' nx-chave' : ''), null, l);
        if (modo === 'letra') for (const c of palavra) out.push(NEX.el('span', 'nx-peca', c, w));
        else { const s = NEX.el('span', 'nx-peca', null, w); s.textContent = palavra; out.push(s); }
        if (i < pedacos.length - 1) l.appendChild(document.createTextNode(' '));
      });
    });
    return out;
  }
  // NEX.texto(pai, 'duas *palavras*', {t: 0.5, por: 'letra'|'palavra'|'linha', passo, d, de: px, mascara, sai, tempos: []})
  function texto(pai, str, o = {}) {
    const el = NEX.el('div', 'nx-texto ' + (o.classe || ''), null, pai);
    if (o.css) el.style.cssText = o.css;
    const pecas = partes(el, str, o.por || 'palavra');
    const t0 = o.t ?? 0, passo = o.passo ?? (o.por === 'letra' ? .04 : .09), d = o.d ?? .34, de = o.de ?? 90;
    if (o.mascara) el.classList.add('nx-mascara');
    const quando = i => o.tempos ? o.tempos[i] : t0 + i * passo;
    aoTempo(el, tc => {
      const fim = o.sai == null ? 0 : p(tc, o.sai, .2, E.entra);
      el.style.visibility = tc < quando(0) || fim >= 1 ? 'hidden' : '';
      pecas.forEach((s, i) => {
        const a = p(tc, quando(i), d, o.e || E.ricochete);
        por(s, { y: (1 - a) * de - fim * Math.abs(de) * 1.6, o: tc < quando(i) ? 0 : 1, blur: (1 - p(tc, quando(i), d * .65)) * 10 + fim * 9 });
      });
      if (fim > 0) el.style.opacity = 1 - NEX.clamp((fim - .55) / .45); else el.style.opacity = '';
    });
    borrar(el, t0, d * .6 + (o.tempos ? 0 : passo * pecas.length));
    if (o.sai != null) borrar(el, o.sai, .2);
    if (o.som) pecas.forEach((_, i) => { if (i === 0 || o.tempos) som(el, quando(i), o.som, o.ganho ?? .35); });
    el.pecas = pecas;
    return el;
  }
  // ajusta o corpo para a palavra ter exatamente `largura` px (medir depois das fontes: o motor ja espera)
  function ajustar(el, largura, max = 900) {
    el.style.fontSize = '100px'; el.style.whiteSpace = 'nowrap'; el.style.width = 'max-content';
    const v = el.closest('.cena'), antes = v && v.style.visibility; if (v) v.style.visibility = 'visible';
    const w = el.offsetWidth; if (v) v.style.visibility = antes || '';
    el.style.fontSize = Math.min(max, 100 * largura / w) + 'px';
    return el;
  }
  // palavra gigante centrada em cx: NEX.gigante(pai, 'PENSE', {largura: 980, cx: 540, y: 240, alto: 1.3, classe: 'nx-metal', ...opcoes de texto})
  function gigante(pai, str, o = {}) {
    const caixa = NEX.el('div', 'nx-gigante', null, pai);
    const el = texto(caixa, str, { por: 'letra', ...o, classe: 'nx-titulo ' + (o.classe || '') });
    ajustar(el, o.largura ?? 980, o.max);
    el.style.marginLeft = -(el.offsetWidth || (o.largura ?? 980)) / 2 + 'px';
    Object.assign(caixa.style, { left: (o.cx ?? 540) + 'px', top: (o.y ?? 240) + 'px' });
    caixa.style.transform = `scaleY(${o.alto ?? 1})`;
    caixa.texto = el;
    return caixa;
  }
  // numero que rola digito por digito ate `valor`
  function numero(pai, valor, o = {}) {
    const el = NEX.el('div', 'nx-numero ' + (o.classe || ''), null, pai), t0 = o.t ?? 0, d = o.d ?? .8;
    const chars = String(valor).split('');
    const cols = chars.map(c => {
      if (!/\d/.test(c)) { NEX.el('span', 'nx-sinal', c, el); return null; }
      const jan = NEX.el('span', 'nx-digito', null, el);
      return NEX.el('span', 'nx-rolo', Array.from({ length: 30 }, (_, i) => `<i>${i % 10}</i>`).join(''), jan);
    });
    aoTempo(el, tc => cols.forEach((r, i) => {
      if (!r) return;
      const k = p(tc, t0 + i * .06, d, E.forte);
      r.style.transform = `translateY(${-(20 + Number(chars[i])) * k * 1.25}em)`;
    }));
    borrar(el, t0, d * .5); som(el, t0, 'tecla', .3);
    return el;
  }
  Object.assign(NEX, { texto, ajustar, gigante, numero });
})();

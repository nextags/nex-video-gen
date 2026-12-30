/* Numero gigante. variacao 0 central com legenda · 1 numero a esquerda e texto a direita · 2 anel de porcentagem.
   dados: valor, antes, depois, legenda (aceita *destaque*), conta (ancora), fonte */
TIPOS['numero'] = NEXL.tipo((raiz, c) => {
  const { caixa, p, E, lerp, clamp, por } = c, d = c.dados, v = c.variacao % 3, t0 = c.t(d.conta, .25), dec = (String(d.valor).split('.')[1] || '').length;
  const fmt = x => (d.antes || '') + x.toLocaleString('pt-BR', { minimumFractionDigits: dec, maximumFractionDigits: dec }) + (d.depois || '');
  if (v === 2) { const NS = 'http://www.w3.org/2000/svg', s = document.createElementNS(NS, 'svg'); s.setAttribute('width', 700); s.setAttribute('height', 700); s.style.cssText = 'position:absolute;left:610px;top:100px';
    s.innerHTML = `<circle cx="350" cy="350" r="300" fill="none" stroke="var(--tx)" stroke-opacity=".1" stroke-width="44"/><circle cx="350" cy="350" r="300" fill="none" stroke="var(--dq)" stroke-width="44" stroke-linecap="round" transform="rotate(-90 350 350)" stroke-dasharray="1885" stroke-dashoffset="1885"/>`; raiz.appendChild(s);
    c.a(t => s.lastChild.setAttribute('stroke-dashoffset', 1885 * (1 - p(t, t0, 1.2, E.vai) * clamp(Number(d.valor) / 100)))); }
  const n = caixa(raiz, v === 1 ? 60 : 0, v === 2 ? 325 : 190, v === 1 ? 900 : 1920, null, 'forte'); n.style.cssText += `;text-align:center;font-size:${v === 2 ? 200 : v === 1 ? 320 : 430}px;line-height:1.15;color:var(--dq);font-variant-numeric:tabular-nums;white-space:nowrap`;
  c.numero(n, t0, 1.2, 0, Number(d.valor), fmt);
  c.a(t => { const a = p(t, t0, .9, E.mola), fim = Math.sin(Math.PI * p(t, t0 + 1.15, .35, E.linear)); por(n, { y: (1 - a) * 220 + Math.sin(t * 1.4) * 4, s: lerp(.6, 1, a) * (1 + .06 * fim), blur: (1 - p(t, t0, .35)) * 24, o: t < t0 ? 0 : 1 }); });
  c.borrar(t0, .3); for (let k = 0; k < 9; k++) c.som(t0 + k * .12, 'tecla', .22); c.som(t0 + 1.2, 'baque', .45);
  if (d.legenda) c.titulo(raiz, d.legenda, v === 1 ? { x: 1010, y: 390, w: 800, tam: 88, alinha: 'left', t0: t0 + .7 } : { y: v === 2 ? 850 : 740, tam: 88, t0: t0 + .7, sublinha: true });
  if (d.fonte) c.entra(c.pilula(raiz, 960, 960, d.fonte, { centro: true }), t0 + 1.4, { dy: 50 });
});

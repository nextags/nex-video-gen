/* Cartao numerado de capitulo que encolhe para etiqueta no topo (e o protagonista que muda de forma).
   variacao 0 numero ao lado do nome · 1 numero vazado ao fundo · 2 faixa lateral.
   dados: numero, nome (aceita *destaque*), etiqueta, encolhe (ancora), frase, pergunta, perguntaEm, entra (palavra do cartao) */
TIPOS['capitulo'] = NEXL.tipo((raiz, c) => {
  const d = c.dados, v = c.variacao % 3, tEnc = c.t(d.encolhe, c.dur - .7);
  const texto = d.etiqueta || String(d.nome).replace(/\*/g, '');
  const m = c.el('abs forte', raiz, texto, { fontSize: '34px', whiteSpace: 'nowrap', visibility: 'hidden' }); const larg = m.offsetWidth + 176; m.remove();
  /* com pergunta: ela fica no ar ate a fala anunciar o capitulo, e so entao o cartao nasce (da etiqueta anterior) */
  const t0 = d.pergunta ? Math.max(.1, c.t(d.entra, 1) - .2) : -.1;
  if (d.pergunta) c.titulo(c.camadas.interface, d.pergunta, { y: 430, tam: 180, t0: c.t(d.perguntaEm, .05), sai: t0 - .05 });
  c.vivo([
    { t: t0, dur: .75, x: 960, y: 540, w: 1180, h: 620, raio: c.K.raio + 12, elev: 2.2, o: 1, escala: 1, giro: 0, foco: 0, face: { forma: 'capitulo', numero: d.numero, nome: d.nome, rotulo: d.rotulo, variacao: v }, revela: 0 },
    { t: t0 + .22, dur: d.pergunta ? .6 : 1.1, ease: 'linear', revela: 1 },
    { t: t0 + .9, dur: Math.max(.2, Math.min(tEnc, c.dur) - t0 - .9), ease: 'linear', escala: 1.06 },
    { t: tEnc, dur: .75, ease: 'recua', escala: 1, y: 100, w: larg, h: 84, raio: 42, elev: .6, arco: 30, face: { forma: 'etiqueta', numero: d.numero, texto } }]);
  c.borrar(Math.max(0, t0), .35); c.borrar(tEnc + .14, .42);
  c.som(Math.max(0, t0), 'whoosh', .25); c.som(t0 + .35, 'baque', .4); c.som(tEnc + .18, 'swish', .3);
  if (d.frase) c.titulo(raiz, d.frase, { y: 920, tam: 60, t0: .9, sai: tEnc });
});

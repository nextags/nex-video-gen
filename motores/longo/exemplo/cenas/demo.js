// Cena feita só para este vídeo: CENAS[id]. Ela vale antes de TIPOS[tipo].
CENAS['demo'] = (raiz, c) => {
  const t = NEX.el('h1', null, c.dados.titulo, c.camadas.frente);
  t.style.cssText = 'position:absolute;left:96px;top:96px;font:700 80px Poppins';
  c.tl.from(t, { y: 60, opacity: 0, duration: .5 }, .3);
  // o medidor chega da cena anterior com posição, velocidade e estado (c.herda); aqui só se diz para onde vai.
  // Sem chave em t=0 ele parte exatamente de onde estava, no mesmo embalo, e enche quando a voz diz "enche".
  const enche = c.quando('enche');
  c.objeto('medidor', { chaves: [{ t: enche, x: 960, y: 600, escala: 2, giro: 0, cheios: .5 }, { t: enche + .9, cheios: 1 }] });
  // Vídeo dentro da cena: declare em midia.json e use
  //   c.video('id', { som: true, entra: c.quando('palavra'), x: 96, y: 300, w: 1040, camada: 'atras' });
  // com som: true ele toca com o próprio som, e a música abaixa sozinha.
};

// A pessoa gravada ja esta na sala, no enquadramento certo e em sincronia com a voz. Falta a ideia.
// Tempos em segundos do video (PLANO.md); NEX.quando('palavra') da o segundo em que ela e dita.
NEX.cena('fala', 0, ROTEIRO.duracao, (raiz, tl, ctx) => {
  // planos: 'aberto', 'medio', 'perto'. {t, plano, lado: -1..1, d: segundos do movimento, 0 = corte seco}
  const sala = NEX.naSala(raiz, { camera: [{ t: 0, plano: 'medio' }] });

  // 1. NA PAREDE, atras dela, no plano 'aberto': sala.palavra('palavra', { t: 1, sai: 4 })  ou  NEX.el('div', 'classe', html, sala.parede)
  // 2. ATRAS DELA, no ar:     NEX.el('img', '', null, sala.atras).src = 'img/objeto.png'
  // 3. NA FRENTE do corpo:    NEX.el('img', '', null, sala.frente).src = 'img/objeto.png'   (nunca sobre o rosto: o rascunho avisa)
  //    sala.onde(t, true).maos da as caixas das maos no segundo t, para por algo perto delas
  // Coordenadas em px do quadro no primeiro enquadramento. Animacao em `tl` ou com NEX.mover(el, 0, { entra: 1, sai: 3, dy: 120 }).
});

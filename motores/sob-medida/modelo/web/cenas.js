// As cenas do filme. Uma por plano. Tempos em segundos do video (veja PLANO.md).
// NEX.cena(id, inicio, fim, (raiz, tl, ctx) => { ...cria elementos em `raiz`, anima em `tl`... })
//   - tl e uma linha do tempo GSAP pausada: use tl.from / tl.to / tl.fromTo com a posicao em segundos DA CENA.
//   - ctx.rel(segundoDoVideo) converte um tempo do video em tempo da cena; NEX.quando('palavra') da o segundo em que ela e dita.
//   - para o que nao e tween (canvas, three.js, contador), defina  NEX.cenas.at(-1).quadro = (tCena, tVideo) => {...}
// Este exemplo e so para conferir que o motor funciona: apague e escreva as cenas do seu formato.

NEX.cena('exemplo', 0, 4, (raiz, tl, ctx) => {
  const area = NEX.el('div', 'area', null, raiz);
  const titulo = NEX.el('h1', null, 'Formato <b style="color:var(--destaque)">sob medida</b>', area);
  titulo.style.cssText = 'font:700 120px/1.05 var(--fonte-titulo);margin-top:14vh;text-align:center';
  const cartao = NEX.el('div', 'cartao', 'Cada cena é uma função do tempo.', area);
  cartao.style.cssText = 'margin:90px auto 0;max-width:800px;padding:48px;font:500 52px/1.3 var(--fonte-texto);text-align:center';
  tl.from(titulo, { y: 80, opacity: 0, duration: 0.5, ease: 'power3.out' }, 0.1);
  tl.from(cartao, { scale: 0.7, opacity: 0, duration: 0.45, ease: 'back.out(1.6)' }, 0.8);
  tl.to(cartao, { rotate: 2, duration: 2.5, ease: 'sine.inOut' }, 1.3);
});

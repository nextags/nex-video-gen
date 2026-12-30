// Biblioteca deste exemplo. Numa biblioteca de verdade estes registros ficam em formatos/longo/<estilo>/.
// Tipo de cena: TIPOS[nome] = (raiz, c). Desenhe nas camadas: c.camadas.fundo, atras, pessoa, frente, interface.
TIPOS['titulo'] = (raiz, c) => {
  const t = NEX.el('h1', null, c.dados.titulo, c.camadas.frente);
  t.style.cssText = 'position:absolute;left:96px;top:200px;font:700 110px Poppins';
  const s = NEX.el('p', null, c.dados.linha, c.camadas.frente);
  s.style.cssText = 'position:absolute;left:96px;top:350px;font:500 48px Poppins;color:var(--cor-destaque)';
  c.tl.from(t, { y: 90, opacity: 0, duration: .6, ease: 'power3.out' }, .2);
  c.tl.from(s, { x: -120, opacity: 0, duration: .5, ease: 'power3.out' }, c.quando('medidor'));
  // objeto que continua na cena seguinte (o mapa pede em "fica"): chaves em segundos da cena
  c.objeto('medidor', { tipo: 'medidor', props: { cor: '#ffd400' }, chaves: [
    { t: 0, x: 300, y: 760, escala: .6, giro: 0, camada: 'frente', cheios: 0 },
    { t: 2.6, x: 500, y: 760, escala: 1, cheios: .5 },
    { t: c.dur, x: 860, y: 720, giro: 20, curva: 'entra' }        // sai acelerando: chega na emenda em movimento
  ] });
};
// Objeto que atravessa cenas. criar(raiz, props) monta; desenhar(el, estado) posiciona E pinta o estado de cada quadro
// (o motor so interpola as chaves, escolhe a camada e guarda o estado final com a velocidade).
OBJETOS['medidor'] = {
  criar(raiz, props) {
    const e = NEX.el('div', null, '<i></i><i></i><i></i><i></i><i></i><i></i>', raiz);
    e.style.cssText = `position:absolute;left:0;top:0;width:338px;height:168px;display:flex;gap:10px;padding:24px;border-radius:28px;background:#fff;box-shadow:0 24px 50px #0008;--c:${props.cor}`;
    for (const i of e.children) i.style.cssText = 'display:block;width:40px;height:120px;border-radius:8px';
    return e;
  },
  desenhar(el, s) {
    el.style.transform = `translate(${s.x - 169}px,${s.y - 84}px) rotate(${s.giro}deg) scale(${s.escala})`;
    [...el.children].forEach((i, k) => { i.style.background = k < Math.round(s.cheios * 6) ? 'var(--c)' : '#ddd'; });
  }
};

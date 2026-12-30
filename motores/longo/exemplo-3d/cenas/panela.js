// Cena 3D de um vídeo longo: um lugar só, câmera contínua, cada ação presa a uma palavra (c.quando).
// c.cena3d(monta): "monta" é a função do plano que o motores/cena3d/LEIA.md descreve; "k" traz as peças, matérias e ajudas dele.
CENAS['panela'] = (raiz, c) => {
  const ferve = c.quando('ferve'), pula = c.quando('pula');
  c.cena3d(async (p, k) => {
    await p.mundo({ ceu: ['#8fa6c0', '#f4d9b4', '#3a2a20'], fundo: '#5a4030', luzCeu: .55 });
    p.sol({ de: [-2, 1.2, .9], cor: '#ffe2b8', forca: 5, suave: 1.2, recorte: 'janela' });
    p.contorno({ cor: '#ffb27a', forca: 2, lado: 1 });
    const esmalte = k.esmalte('#a8321f'), preto = k.plastico('#1d1a19');
    const panela = k.torno([[0, 0], [.12, 0], [.13, .01], [.13, .15], [.136, .155], [.128, .155], [.124, .02], [0, .02]], esmalte);
    const tampa = k.torno([[0, .02], [.126, -.004], [.134, 0], [.11, .012], [.05, .032], [0, .035]], esmalte), botao = k.torno([[0, 0], [.012, 0], [.012, .012], [.024, .02], [.024, .03], [0, .034]], preto);
    botao.position.y = .034; tampa.add(botao);
    const cabos = [-1, 1].map(l => k.tubo([[l * .125, .11, -.035], [l * .17, .115, -.03], [l * .17, .115, .03], [l * .125, .11, .035]], .009, preto));
    const azulejo = k.esmalte('#d9cfbd'), parede = Array.from({ length: 80 }, (_, i) => { const a = k.caixa([.147, .147, .02], azulejo, { chanfro: .004 }); a.position.set((i % 16 - 7.5) * .15, Math.floor(i / 16) * .15, -.42); return a; });
    p.por(k.chao(k.fosco('#8a6448', { granulo: .3 }), { lado: 3 }), k.parede(k.fosco('#8d8371'), { largura: 4, z: -.42 }), ...parede, panela, tampa, ...cabos);
    p.nuvem({ em: [.1, .17, .05], cor: '#fff1df', tam: .09, sobe: .5, denso: .5, t: ferve });
    p.camera({ lente: 50, abertura: .035, foco: panela, mao: .15, trilho: [
      { t: 0, ...k.vista(panela, [-.7, .3, 1], .5, 50) }, { t: pula, ...k.vista(panela, [.1, .34, 1], .6, 50, { sobe: .12 }) }, { t: c.dur, ...k.vista(panela, [.3, .36, 1], .62, 50, { sobe: .12 }) }] });
    return t => {
      const treme = k.passo(ferve - .4, pula, t) * (t < pula ? 1 : .6), salto = t < pula ? 0 : Math.abs(Math.sin((t - pula) * 9)) * .05 * Math.exp(-(t - pula) * 2.2);
      tampa.position.y = .155 + salto + Math.abs(k.onda(t * 40)) * .003 * treme;
      tampa.rotation.set(k.onda(t * 31, 1) * .03 * treme + salto * 2.4, 0, k.onda(t * 27, 2) * .03 * treme - salto * 1.6);
    };
  });
};

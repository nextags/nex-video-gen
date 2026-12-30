// Acao: corda com peso na ponta. (balanco de pneu)
import { THREE, V, chao, fosco, materia, modelo, plano, tubo } from '../cena3d/cena3d.js';
plano('corda', 0, 4, async p => {
  await p.mundo({ ceu: 'autumn_park', fundo: 'ceu', giro: 40 }); p.sol({ de: 'ceu', cor: '#ffe6bd', forca: 4, suave: 2 });
  const angulo = t => .27 * Math.cos(t * 2.1), ponta = t => [Math.sin(angulo(t)) * 2.2, 3.4 - Math.cos(angulo(t)) * 2.2, 0];
  const pneu = await modelo('old_tyre', { maior: .72, centro: true }), g = new THREE.Group(); pneu.position.y = -.35; g.add(pneu);
  p.corda({ de: [0, 3.4, 0], ate: ponta, folga: 1.002, raio: .022, material: fosco('#c9a36a', { granulo: .15 }) });
  p.por(g, tubo([[-3, 3.35, .1], [-1, 3.45, 0], [1, 3.42, 0], [3, 3.6, -.1]], .11, await materia('bark_brown_02', { tamanho: .6 })), chao(await materia('forrest_ground_01', { tamanho: 2 }), { lado: 30, relevo: .06 }));
  p.cadaQuadro(t => { g.position.copy(V(ponta(t))); g.rotation.z = angulo(t); g.rotation.y = .5 + .3 * Math.sin(t * .8); });
  p.camera({ lente: 40, abertura: .025, foco: g, trilho: [{ t: 0, de: [.6, 1.0, 4.6], olha: [0, 1.6, 0] }, { t: 4, de: [-.5, .9, 4.0], olha: [0, 1.45, 0] }], mao: .5 });
});

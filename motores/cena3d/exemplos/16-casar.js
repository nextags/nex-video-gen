// Passagem: a bola que sai e a lua que entra estao no mesmo lugar, tamanho e velocidade. (futebol e noite)
import { chao, deslocar, materia, modelo, esfera, plano } from '../cena3d/cena3d.js';
plano('bola', 0, 2, async p => {
  await p.mundo({ ceu: 'autumn_park', fundo: 'ceu', giro: 40 }); p.sol({ de: 'ceu', cor: '#fff0d2', forca: 5 });
  const b = await modelo('football', { maior: .22, centro: true, parte: 'inflated' }); p.marca('bola', b); p.por(b, chao(await materia('forrest_ground_01', { tamanho: 2, cor: '#a8c07a' }), { lado: 40, relevo: .04 }));
  p.cadaQuadro(t => { b.position.set(-.3 + t * .22, .4 + 3.2 * t - 1.1 * t * t, -t * .6); b.rotation.set(-t * 5, t, 0); });
  p.camera({ lente: 50, abertura: .02, foco: b, de: [0, .5, 2.2], olha: t => [-.1 + t * .1, .7 + t * .85, 0] });
});
plano('lua', 2, 4, async p => {
  await p.mundo({ ceu: ['#0a1130', '#1b2348', '#04050c'], fundo: ['#070b20', '#1d2550'], luzCeu: .15 }); p.sol({ de: [-2, .7, .9], cor: '#fff6e4', forca: 6, suave: .4 });
  const l = deslocar(esfera(1, await materia('moon_03', { tamanho: 1.6 }), { centro: true }), .035); p.marca('lua', l); p.por(l); p.cadaQuadro(t => { l.rotation.y = t * .12; });
  p.camera({ lente: 50, abertura: 0, trilho: [{ t: 0, de: [.3, 0, 8], olha: [0, -.3, 0] }, { t: 2, de: [0, 0, 6.6], olha: [0, 0, 0] }] });
}, { casa: { com: 'bola', de: 'bola', para: 'lua', dura: 1.2 } });

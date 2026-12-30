// Gente sem manequim: alguem encosta a mao no vidro fosco; depois, so a sombra que passa na parede. (visita)
import { caixa, chao, cilindro, esfera, materia, metal, modelo, parede, plano } from '../cena3d/cena3d.js';
const ceu = ['#26304a', '#2a2630', '#14100e'];
plano('vidro', 0, 2.6, async p => {
  await p.mundo({ ceu, fundo: '#0c0d12', luzCeu: .5 }); p.painel({ de: [-1.6, 1.9, 1.8], olha: [0, 1.2, 0], tam: [.9, .9], cor: '#ffd2a0', forca: .8 });
  const mad = await materia('dark_wood', { tamanho: .9, veio: 'em pé' }), v = p.vulto({ vidro: [.74, 1.96], pose: 'mao', luz: '#e6eef4', roupa: '#4a3340', longe: .3, em: t => [.02 - .10 * Math.exp(-2.2 * t), 0] }); v.position.set(0, .06, 0);
  for (const x of [-.44, .44]) { const b = caixa([.14, 2.14, .07], mad); b.position.x = x; p.por(b); } for (const y of [0, 2.02]) { const b = caixa([.76, .10, .06], mad); b.position.y = y; p.por(b); }
  const eixo = cilindro(.009, .05, metal('latao')), bola = esfera(.032, metal('latao'), { centro: true }); eixo.rotation.x = Math.PI / 2; eixo.position.set(-.44, 1.0, .03); bola.position.set(-.44, 1.0, .095);
  p.por(v, eixo, bola, parede(await materia('beige_wall_001', { tamanho: 1.8, cor: '#8f7f88' }), { largura: 6, z: -.04 }));
  p.camera({ lente: 40, abertura: .02, foco: v, trilho: [{ t: 0, de: [-.35, 1.35, 2.35], olha: [.02, 1.22, 0] }, { t: 2.6, de: [-.16, 1.42, 1.75], olha: [.05, 1.32, 0] }] }); p.filme({ clima: 'media' });
});
plano('sombra', 2.6, 5.2, async p => {
  await p.mundo({ ceu, fundo: '#0c0d12', luzCeu: .9 }); p.sol({ de: [-1.0, .42, 1.5], cor: '#ffd2a2', forca: 5, suave: 1.4 }); p.poeira({ area: 1.2, em: [0, 1, .5], n: 90 });
  const pol = await modelo('ArmChair_01', { altura: .95 }); pol.position.set(.44, 0, .45); pol.rotation.y = -.7;
  p.por(parede(await materia('beige_wall_001', { tamanho: 1.8, cor: '#b8aca6' }), { largura: 8 }), chao(await materia('wood_floor', { tamanho: 1.5 }), { lado: 8 }), pol);
  p.vulto({ pose: 'andando', cabelo: 'coque', dist: .8, passa: 1.5 });
  p.camera({ lente: 35, abertura: .012, foco: pol, trilho: [{ t: 0, de: [.1, 1.15, 3.5], olha: [.05, .95, 0] }, { t: 2.6, de: [-.05, 1.12, 3.2], olha: [.05, .95, 0] }] });
});

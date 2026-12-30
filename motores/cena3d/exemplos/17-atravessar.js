// Passagem: a camera entra num objeto e ja esta no outro lugar. (boia e mar)
import { caixa, chao, esmalte, materia, modelo, parede, plano, raio, THREE } from '../cena3d/cena3d.js';
plano('cais', 0, 2, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: '#e9edf0' }); p.sol({ de: [-1.4, 1.6, 1.8], cor: '#fff2dc', forca: 5 });
  const fundo = parede(await materia('painted_plaster_wall', { tamanho: 1.6, cor: '#eef4f5' }), { largura: 10 });
  const b = await modelo('lifebuoy', { maior: .74, centro: true }), furo = new THREE.Mesh(new THREE.CircleGeometry(raio(b) * .42, 96), esmalte('#0d2b3a')); b.position.set(0, 1.5, .07); furo.position.set(0, 1.5, .02); p.por(fundo, b, furo, caixa([10, .12, .05], esmalte('#1f5d86')));
  p.atravessa(furo, 'mar', 2); p.camera({ lente: 40, abertura: .02, foco: b, trilho: [{ t: 0, de: [-.5, 1.42, 2.6], olha: [0, 1.5, 0] }, { t: 1.1, de: [-.12, 1.47, 1.3], olha: [0, 1.5, 0] }, { t: 2, de: [0, 1.5, .16], olha: [0, 1.5, 0] }] });
});
plano('mar', 2, 4, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: 'ceu' }); p.sol({ de: 'ceu', cor: '#fff0d8', forca: 5 });
  const m = p.mar({ cor: '#0d4a5c', onda: .5, escala: 5, lado: 900 }), n = await modelo('dutch_ship_medium', { maior: 14, giro: 60 }); p.por(n); p.cadaQuadro(t => { n.position.set(1 - t * .5, m.alturaEm(1, -18, t) - .9, -18); n.rotation.set(.03 * Math.sin(t * 1.3), 0, .05 * Math.sin(t)); });
  p.nevoa({ cor: '#b9cbd6', densidade: .3, alcance: 200, raios: 0 }); p.camera({ lente: 40, abertura: .008, foco: n, trilho: [{ t: -1, de: [0, 2.2, 6], olha: [0, 3.6, -18] }, { t: 2, de: [0, 2.6, 1.5], olha: [0, 4, -18] }] });
});

// Materia: pedra que molha, gotas que refratam, ouro. (joia na chuva)
import { THREE, agua, chao, esfera, materia, metal, passo, peca, plano, sorte } from '../cena3d/cena3d.js';
plano('materia', 0, 4, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: ['#8fa3ad', '#37474f'] });
  p.painel({ de: [-.5, .5, -.6], tam: [.6, .4], cor: '#eaf4ff', forca: 5 });
  const mp = await materia('rock_tile_floor', { tamanho: .5, relevo: 1.1, cor: '#8d97a0' }), pedra = chao(mp, { lado: 3, relevo: .007 });
  const anel = peca(new THREE.TorusGeometry(.05, .0075, 40, 160), metal('#f0b64a', { rugoso: .16 })); anel.rotation.x = -Math.PI / 2; anel.position.y = Math.max(...Array.from({ length: 60 }, (_, i) => pedra.alturaEm(.05 * Math.cos(i / 9.55), .05 * Math.sin(i / 9.55)))) + .0055;
  const r = sorte(5), gotas = []; for (let i = 0; i < 130; i++) { const x = (r() - .5) * .34, z = (r() - .5) * .44, s = .003 + r() ** 3 * .013; if (Math.abs(Math.hypot(x, z) - .05) < .014) continue; const g = esfera(s, agua({ funda: s * 2, redondo: true }), { centro: true }); g.scale.y = .72; g.position.set(x, pedra.alturaEm(x, z) + s * .45, z); g.userData.n = .3 + r() * 2.4; gotas.push(g); }
  p.por(pedra, anel, ...gotas);
  p.cadaQuadro(t => { mp.molhado(passo(.2, 2.6, t)); for (const g of gotas) { const k = passo(0, .12, t - g.userData.n); g.visible = k > 0; g.scale.set(k * (1 + .25 * (1 - k)), .72 * k, k); } });
  p.camera({ lente: 85, abertura: .06, foco: anel, trilho: [{ t: 0, de: [.14, .24, .50], olha: [0, .012, 0] }, { t: 4, de: [-.10, .19, .44], olha: [0, .01, 0] }] });
  p.filme({ sombras: '#5d7f92' });
});

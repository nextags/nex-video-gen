// Tela acesa que mostra um video de verdade e clareia a sala. (madrugada)  Antes: node cena3d.mjs video web arquivo.mp4 clipe
import { THREE, caixa, chao, materia, modelo, parede, plano } from '../cena3d/cena3d.js';
plano('tela', 0, 4, async p => {
  await p.mundo({ ceu: ['#16203a', '#0c1222', '#05070c'], fundo: '#04060b', luzCeu: .5 });
  p.sol({ de: [-1.5, 1.6, 2.2], cor: '#7f9ce0', forca: .8, suave: 1.5, recorte: { tipo: 'janela', tam: 1.4, dist: 4 } });
  const tv = await modelo('Television_01', { maior: .62 }), t = await p.tela({ video: 'clipe', tam: [.40, .31], brilho: 1.3, ilumina: 40, canto: .12 }), movel = new THREE.Group(); t.position.set(-.063, .085, .245); const cx = caixa([.9, .42, .5], await materia('dark_wood', { tamanho: .8 }), { chanfro: .008 }); tv.position.y = .42; t.position.y += .42; movel.add(cx, tv, t); movel.position.set(-.5, 0, -.1); movel.rotation.y = .75;
  const polt = await modelo('ArmChair_01', { altura: 1 }); polt.position.set(.5, 0, .1); polt.rotation.y = -.95; const vaso = await modelo('brass_vase_01', { altura: .5 }); vaso.position.set(.05, 0, -.5);
  p.por(parede(await materia('beige_wall_001', { tamanho: 2, cor: '#a99aa8' }), { largura: 8, z: -.8 }), chao(await materia('wood_floor', { tamanho: 1.5 }), { lado: 8 }), movel, polt, vaso);
  p.camera({ lente: 35, abertura: .012, foco: tv, trilho: [{ t: 0, de: [.75, 1.0, 2.2], olha: [-.12, .56, 0] }, { t: 4, de: [.55, .85, 1.7], olha: [-.2, .56, 0] }] });
  p.filme({ clima: 'escura', exposicao: 'auto+0.8' });
});

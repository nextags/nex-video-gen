// Acao: jato de particulas que nasce de um golpe. (forja)
import { E, THREE, caixa, chao, luminoso, materia, metal, modelo, passo, plano } from '../cena3d/cena3d.js';
const golpes = [.9, 2.1, 3.2], altura = t => { let h = 1; for (const g of golpes) h = Math.min(h, t < g ? E.sai(Math.min(1, (g - t) / .22)) : E.vai(Math.min(1, (t - g) / .7))); return h; };
plano('faisca', 0, 4, async p => {
  await p.mundo({ ceu: 'brown_photostudio_02', fundo: ['#1a0d08', '#050302'], luzCeu: .3 });
  p.contorno({ cor: '#6f9cd8', forca: 1.6, lado: -1 }); const pulso = t => golpes.reduce((s, g) => s + (t > g ? Math.exp(-(t - g) * 5) : 0), 0);
  p.lampada({ em: [.05, .16, .1], cor: '#ff7a2a', forca: t => 1.6 + 5 * pulso(t), alcance: .25, visivel: false, sombra: true });
  const bigorna = caixa([.5, .12, .2], await materia('rusty_metal_02', { tamanho: .4, molhado: .25 }), { chanfro: .012 }), ferro = caixa([.34, .025, .045], luminoso('#ff4a10', 1.6), { chanfro: .006 }); ferro.position.set(.1, .12, .02);
  const m = await modelo('cross_pein_hammer', { maior: .42 }), braco = new THREE.Group(); m.rotation.z = -Math.PI / 2; m.position.y = .055; braco.add(m); braco.position.set(-.34, .15, .02);
  p.por(bigorna, ferro, braco, chao(await materia('concrete_floor_worn_001', { tamanho: 1 }), { lado: 6 })); p.cadaQuadro(t => { const h = altura(t); braco.position.y = .15 + h * .06; braco.rotation.z = h * .55; });
  for (const [i, g] of golpes.entries()) p.jato({ de: [.05, .15, .03], para: [.2, .5, .5], n: 260, forca: 3.2, abre: 1.5, t: g, ate: g + .05, vida: 1.1, tam: .0022, material: luminoso('#ff9a40', 9), chao: .002, semente: 6 + i });
  p.camera({ lente: 60, abertura: .03, foco: [.05, .14, .05], mao: t => .4 + 3 * passo(.02, 0, Math.min(...golpes.map(g => Math.abs(t - g - .02)))), trilho: [{ t: 0, de: [-.5, .35, 1.1], olha: [.03, .17, 0] }, { t: 4, de: [-.1, .3, .95], olha: [.03, .17, 0] }] });
  p.filme({ clima: 'escura', brilho: .6 });
});

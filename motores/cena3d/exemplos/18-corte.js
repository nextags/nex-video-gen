// Materia por dentro: cortar mostra o recheio, com casca na borda. (melancia)
import { E, chao, cortar, fosco, massa, materia, organico, p as prog, plano, sorte, THREE, vista } from '../cena3d/cena3d.js';
plano('corte', 0, 4, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: ['#bfe3d0', '#7fc0a8'] }); p.sol({ de: [-1.6, 1.8, 1.4], cor: '#fff3da', forca: 5, suave: 1.5, recorte: { tipo: 'folhas', tam: .5, dist: 4, denso: .22 } });
  const verde = () => organico('#3f6a2a', { manchas: 1.2, granulo: .05, rugoso: .42, translucido: 0, cima: '#1c3f1a' }), polpa = () => organico('#e8323a', { manchas: .25, granulo: .16, translucido: .4 }), fruta = () => cortar(massa(.15, verde(), { irregular: .03, assenta: .1, estica: [1, .95, 1.15] }), polpa(), { borda: { larg: .10, cor: '#dfeec0' } });
  const a = new THREE.Group(), b = new THREE.Group(), r = sorte(2); for (const [g, s] of [[a, 1], [b, -1]]) { const f = fruta(); g.add(f); if (s < 0) f.rotation.y = Math.PI; for (let i = 0; i < 34; i++) { const k = .045 + .055 * Math.sqrt(r()), w = r() * 6.283, c = massa(.0042, fosco('#1d100a', { rugoso: .3 }), { irregular: 0, estica: [.7, 1.5, .5], assenta: 0, fino: 6, centro: true }); c.position.set(Math.cos(w) * k * s, .135 + Math.sin(w) * k, .0008 * s); c.rotation.z = w + Math.PI / 2; g.add(c); } }
  const tudo = new THREE.Group(); tudo.add(a, b); tudo.rotation.y = .95; p.por(tudo, chao(await materia('wood_table_worn', { tamanho: .9, cor: '#f3e6cc', tinge: .5 }), { lado: 6 }));
  p.cadaQuadro(t => { const k = prog(t, .5, 1.3, E.sai); a.position.set(-.02 * k, 0, -.13 * k); b.position.set(.05 * k, 0, .15 * k); b.rotation.y = 1.5 * k; a.rotation.y = -.35 * k; });
  p.camera({ lente: 60, abertura: .02, foco: a, mao: .3, trilho: [{ t: 0, ...vista(tudo, [.1, .45, 1], .62, 60, { sobe: -.12 }) }, { t: 4, ...vista(tudo, [-.12, .5, 1], .72, 60, { sobe: -.12 }) }] }); p.filme({ clima: 'clara' });
});

// Texto que mora na cena: letra solida, placa, etiqueta e fita. (barraca de feira)
import { agua, caixa, chao, cilindro, esmalte, etiqueta, letra, materia, metal, modelo, placa, plano, sorte, vidro, vista } from '../cena3d/cena3d.js';
plano('texto', 0, 4, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: ['#2f6b4f', '#17402f'] });
  p.sol({ de: [-1.5, 2, 1.6], cor: '#fff0cf', forca: 5, suave: 1.5, recorte: { tipo: 'folhas', tam: .5, dist: 4, denso: .25 } });
  const l = await letra('FEIRA', esmalte('#f2c230'), { fonte: 'ArchivoBlack-Regular', altura: .2, espessura: .07 }); l.position.set(0, .42, -.28);
  const pl = await placa('LIMÃO\n6,90', await materia('wood_table_worn', { tamanho: .4 }), { tam: [.3, .2], fonte: 'Poppins-Bold', cor: '#f7f3e6' }); pl.position.set(-.25, .0, .16); pl.rotation.set(-.15, .25, 0);
  const pote = cilindro(.055, .17, vidro({ fino: true })), mel = cilindro(.052, .14, agua({ cor: '#d98a1a', funda: .06 })), tampa = cilindro(.057, .022, metal('#caa04a')), et = await etiqueta('mel da\nserra', { tam: [.12, .08], raio: .0558, fonte: 'Lora-Variable', cor: '#3b2411', fundo: '#f1e6cc' }); tampa.position.y = .168; et.position.y = .045; for (const o of [pote, mel, tampa, et]) { o.position.x = .25; o.position.z = .16; }
  const cx = await modelo('wooden_crate_01', { maior: .8 }); cx.position.set(0, 0, -.25); const r = sorte(3), lim = []; for (let i = 0; i < 9; i++) { const m = await modelo('lemon', { maior: .095 }); m.position.set(-.05 + (i % 3) * .075 - .02 * r(), Math.floor(i / 6) * .05, .12 + Math.floor((i % 6) / 3) * .075); m.rotation.set(0, r() * 6, 0); lim.push(m); }
  p.por(chao(await materia('wood_table_worn', { tamanho: 1.4, cor: '#d9c2a0' }), { lado: 6 }), l, pl, pote, mel, tampa, et, cx, ...lim, caixa([.9, .02, .1], esmalte('#c33b2b'))); l.parent.children.at(-1).position.set(0, .4, -.28);
  await p.fita('fresquinho  •  da roça  •  ', [[-.75, .82, -.3], [-.35, .72, -.05], [0, .78, -.2], [.4, .70, -.05], [.75, .84, -.3]], { larg: .085, cor: '#d8432f', corTexto: '#fff3da', fonte: 'Poppins-Bold', ate: t => Math.min(1, .25 + t * .5) });
  p.camera({ lente: 45, abertura: .015, foco: [0, .3, .05], trilho: [{ t: 0, ...vista([l, cx], [-.3, .12, 1], .82, 45) }, { t: 4, ...vista([l, cx], [.2, .06, 1], .92, 45) }], mao: .3 });
});

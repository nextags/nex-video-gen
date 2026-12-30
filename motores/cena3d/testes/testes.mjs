#!/usr/bin/env node
// Prova do kit em cerca de um minuto: node testes/testes.mjs   (acha three, rapier e playwright nos mesmos lugares que o cena3d.mjs)
// Nada e baixado: a pagina roda com a rede cortada. Codigo de saida 0 = tudo certo.
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const aqui = path.dirname(fileURLToPath(import.meta.url)), raiz = path.dirname(aqui), t0 = Date.now();
const cli = path.join(raiz, 'cena3d.mjs'), roda = (args, env = {}, cwd = process.cwd()) => { const x = spawnSync(process.execPath, args, { cwd, encoding: 'utf8', env: { ...process.env, ...env } }); return { ok: x.status === 0, texto: x.stdout + x.stderr }; };
const onde = roda([cli, 'onde', 'playwright']); if (!onde.ok) { console.error(onde.texto); process.exit(1); }
const { chromium } = createRequire(import.meta.url)(onde.texto.trim());
const web = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'cena3d-')), 'web');
const ab = spawnSync(process.execPath, [path.join(raiz, 'cena3d.mjs'), 'abrir', web], { encoding: 'utf8' }); if (ab.status) { console.error(ab.stdout + ab.stderr); process.exit(1); }
fs.writeFileSync(path.join(web, 'filme.js'), `import { E, THREE, agua, caixa, chao, cortar, esfera, esmalte, etiqueta, filme, fosco, gelo, luminoso, massa, materia, metal, organico, papel, plano, plastico, sorte, tecido, vidro, vista } from './cena3d/cena3d.js';
const ceu = ['#cfe0ff', '#fff1dc', '#6b5a48'];
plano('foco', 0, 2, async p => {
  await p.mundo({ ceu, fundo: '#3a7d5c' }); p.sol({ de: [2, 3, 2], cor: '#fff2d8' });
  const f = [caixa([.5, .5, .5], fosco('#fff')), caixa([.5, .5, .5], fosco('#fff'))]; f[0].position.set(-.35, 0, 1.2); f[1].position.set(.55, 0, -2.2); f.forEach(o => { o.rotation.y = .7; });
  p.por(chao(fosco('#8a8f96'), { lado: 20 }), ...f);
  p.camera({ lente: 50, abertura: .06, de: [0, .6, 4.5], olha: [0, .3, 0], trilho: [{ t: 0, de: [0, .6, 4.5], olha: [0, .3, 0], foco: f[0] }, { t: 2, de: [0, .6, 4.5], olha: [0, .3, 0], foco: f[1] }] });
});
plano('queda', 2, 4, async p => {
  await p.mundo({ ceu, fundo: '#101418' }); p.sol({ de: [-2, 2, 1], cor: '#ffd9a8' }); const r = sorte(3);
  const c = Array.from({ length: 12 }, (_, i) => { const o = i % 2 ? esfera(.12, metal('#c0c4c8')) : caixa([.22, .22, .22], esmalte('#c33b2b')); o.position.set(r() * .6 - .3, .6 + i * .28, r() * .6 - .3); return o; });
  p.por(chao(fosco('#444a52')), ...c, esfera(.2, vidro({ redondo: true, espessura: .4 }))); await p.cair(c, { gira: 2 }); window.QUEDA = c;
  p.jato({ de: [0, .1, 0], para: [0, 1, 0], material: fosco('#ffcc33') }); p.poeira({ area: 1 }); p.nevoa({ cor: '#223', densidade: .2 });
  p.camera({ lente: 40, ...vista(c, [.3, .4, 1], .5, 40), abertura: .02, mao: 1 });
});
const bola = (id, a, b, x, cor, k, op) => plano(id, a, b, async p => { await p.mundo({ ceu, fundo: '#0a0a0c' }); p.sol({ de: [0, 1, 3], cor: '#fff' }); const o = esfera(k, luminoso(cor, 1), { centro: true }); p.marca(id, o); p.por(o); p.cadaQuadro(t => o.position.set(x + t * k, 0, 0)); p.camera({ lente: 50, abertura: 0, de: [0, 0, k * 9], olha: [0, 0, 0] }); }, op);
bola('sai', 4, 5, -.4, '#ff2a1a', .3); bola('entra', 5, 6, 2, '#ff2a1a', 1.5, { casa: { com: 'sai', de: 'sai', para: 'entra', dura: .8 } });
plano('mostruario', 6, 7, async p => {
  await p.mundo({ ceu, fundo: '#808080' }); p.sol({ de: [1, 2, 3], cor: '#fff', forca: 3 }); const tex = new THREE.DataTexture(new Uint8Array([200, 190, 170, 255]), 1, 1); tex.needsUpdate = true;
  const m = [fosco('#a04030'), esmalte('#3050a0'), plastico('#30a050'), metal('#c0a060'), papel('#e0d8c8'), tecido('#7a3a6a'), organico('#c08050', { poros: { tam: .3 }, cima: '#603010' }), organico('#c08050', { brilhoInterno: '#ff8040' }), vidro({ fino: true }), vidro({}), vidro({ redondo: true, espessura: .8 }), agua({ cor: '#3080a0' }), agua({ cor: '#a06030', turva: .5 }), await materia('teste', { translucido: .5 }), await materia('teste', { molhado: 1 }), gelo({ tam: .8 })];
  const o = [...m.map(x => esfera(.4, x, { centro: true })), await etiqueta('', { tex, tam: [.8, .8], fundo: '#e0d8c8' }), cortar(massa(.4, fosco('#446633'), { centro: true }), organico('#cc4444', { poros: .2 }), { borda: { larg: .1, cor: '#e0e0c0' } })];
  o.forEach((x, i) => x.position.set((i % 3 - 1) * 1, 2.5 - Math.floor(i / 3), 0)); p.por(...o); p.camera({ lente: 50, abertura: 0, de: [0, 0, 11], olha: [0, 0, 0] });
});
plano('tv', 7, 8, async p => { await p.mundo({ ceu, fundo: '#000000' }); const t = await p.tela({ video: 'teste', tam: [1, 1] }); p.por(t); p.camera({ lente: 50, abertura: 0, de: [0, .5, 3], olha: [0, .5, 0] }); p.filme({ exposicao: 1 }); });
await filme();`);
// um clipe de mentira: cada quadro mais claro que o anterior
const cl = path.join(web, 'midia/teste/f'); fs.mkdirSync(cl, { recursive: true }); spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=128x128:r=30:d=1,format=gray,geq=lum=N*8,format=yuvj420p', path.join(cl, '%05d.jpg')]); fs.writeFileSync(path.join(web, 'midia/midia.js'), 'window.MIDIA={"teste":{"fps":30,"n":30,"w":128,"h":128,"pessoa":false}};\n');
// uma textura lisa, para provar materia() sem baixar nada
const px = path.join(web, 'materiais/textura/teste'); fs.mkdirSync(px, { recursive: true }); for (const [n, c] of [['cor', '0x9a8a70'], ['nor', '0x8080ff'], ['rug', '0x909090']]) spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', `color=c=${c}:s=64x64`, '-frames:v', '1', path.join(px, n + '.jpg')]); fs.writeFileSync(path.join(px, 'info.json'), JSON.stringify({ nome: 'teste', origem: 'local', licenca: 'CC0', mapas: { cor: 'cor.jpg', nor: 'nor.jpg', rug: 'rug.jpg' }, tamanho: 1 }));
const tipos = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => { const f = path.join(web, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!f.startsWith(web) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': tipos[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, '127.0.0.1', ok)); const casa = `http://127.0.0.1:${srv.address().port}/`;
const nav = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: ['--enable-gpu', '--ignore-gpu-blocklist'] });
const fora = []; let falhou = 0;
const diz = (ok, nome, det = '') => { if (!ok) falhou++; console.log(`${ok ? 'certo ' : 'FALHOU'}  ${nome}${det ? '  ' + det : ''}`); };
async function abre(pagina = 'index.html', [width, height] = [1080, 1920]) {
  const c = await nav.newContext({ viewport: { width, height }, deviceScaleFactor: .5 }); await c.route('**/*', r => r.request().url().startsWith(casa) || /^(data|blob):/.test(r.request().url()) ? r.continue() : (fora.push(r.request().url()), r.abort()));
  const pg = await c.newPage(), erros = []; pg.on('pageerror', e => erros.push(e.message)); await pg.goto(casa + pagina); await pg.waitForFunction(() => typeof window.renderAt === 'function', null, { timeout: 30000 }).catch(() => {}); if (erros.length) { console.error(erros.join('\n')); process.exit(1); } await pg.evaluate(async () => { await window.NEX_ESPERA?.(); });
  await pg.evaluate(() => { window.ve = async t => { window.renderAt(t); await window.NEX_ESPERA?.(); const f = document.getElementById('filme'), c = document.createElement('canvas'); c.width = f.width; c.height = f.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(f, 0, 0); return x.getImageData(0, 0, c.width, c.height); };
    window.soma = async t => { const d = (await window.ve(t)).data; let a = 2166136261, m = 0; for (let i = 0; i < d.length; i++) { a = Math.imul(a ^ d[i], 16777619); if (i % 4 !== 3) m += d[i]; } return [a >>> 0, m / d.length * 4 / 3]; };
    window.nitidez = async (t, x0, y0, x1, y1) => { const { data: d, width: w } = await window.ve(t); let s = 0; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * w + x) * 4; s = Math.max(s, Math.abs(d[i + 1] - d[i - 7])); } return s; };
    window.miolo = async t => { const { data: d, width: w, height: h } = await window.ve(t); let n = 0, X = 0, Y = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; if (d[i] > 90) { n++; X += x; Y += y; } } return [X / n, Y / n, Math.sqrt(n / Math.PI) * 2]; }; });
  return pg;
}
const A = await abre(), B = await abre(); console.log('placa:', await A.evaluate(() => window.CENA3D.placa));
const zero = await A.evaluate(() => window.soma(0)); diz(zero[1] > 8, 'quadro 0 tem imagem', `media ${zero[1].toFixed(0)} de 255`);
const seq = await A.evaluate(async () => { const r = []; for (const t of [.5, 1, 2.4, 3.3, 5.1]) r.push((await window.soma(t))[0]); return r; }), inv = await B.evaluate(async () => { const r = []; for (const t of [5.1, 3.3, 2.4, 1, .5]) r.unshift((await window.soma(t))[0]); return r; });
diz(seq.join() === inv.join(), 'mesmo t, mesmo quadro (duas paginas, ordem trocada)');
diz((await A.evaluate(() => window.soma(0)))[0] === zero[0] && (await B.evaluate(() => window.soma(0)))[0] === zero[0], 'quadro 0 igual na primeira e na ultima vez');
const vao = await A.evaluate(async () => { await window.ve(2.4); const n = window.CENA3D.feitas; await window.ve(2.415); return [n, window.CENA3D.feitas]; }); diz(vao[0] === vao[1], 'foto entre dois quadros sai com a mesma qualidade', `${vao[0]} e ${vao[1]} amostras`);
const cx = await A.evaluate(async () => { const { data: d, width: w } = await window.ve(1); const i = (150 * w + w / 2) * 4; return [d[i], d[i + 1], d[i + 2]]; }); diz(Math.hypot(cx[0] - 58, cx[1] - 125, cx[2] - 92) < 22, 'cor do fundo sai como pedida', `#3a7d5c virou rgb(${cx})`);

const n = async (t, r) => A.evaluate(([t, r]) => window.nitidez(t, ...r), [t, r]), perto = [40, 400, 230, 640], longe = [290, 400, 420, 560], v = [await n(0, perto), await n(1.99, perto), await n(0, longe), await n(1.99, longe)];
diz(v[0] > v[1] * 1.5 && v[3] > v[2] * 1.5, 'foco animado chega ao quadro', `perto ${v[0]} > ${v[1]}, longe ${v[2]} < ${v[3]}`);
const alt = await A.evaluate(async () => { await window.ve(3.99); return window.QUEDA.map(o => o.position.y); }); diz(Math.min(...alt) > -.03 && Math.max(...alt) < .75, 'corpos caem e assentam sem atravessar o chao', `alturas ${Math.min(...alt).toFixed(2)} a ${Math.max(...alt).toFixed(2)}`);
const a = await A.evaluate(() => window.miolo(5 - 1 / 30)), b = await A.evaluate(() => window.miolo(5)); diz(Math.hypot(a[0] - b[0], a[1] - b[1]) < 9 && Math.abs(a[2] / b[2] - 1) < .08, 'corte casa posicao e tamanho', `pulo ${Math.hypot(a[0] - b[0], a[1] - b[1]).toFixed(1)} px, tamanho ${(b[2] / a[2]).toFixed(2)}x`);
const est = await A.evaluate(async () => { const { data: d, width: w, height: h } = await window.ve(6.5), r = []; for (let k = 0; k < 18; k++) { const x0 = Math.round(w / 2 + (k % 3 - 1) * w * .355), y0 = Math.round(h / 2 - (2.5 - Math.floor(k / 3)) * w * .355), m = Math.round(w * .11); let n = 0, t = 0; for (let y = y0 - m; y < y0 + m; y += 2) for (let x = x0 - m; x < x0 + m; x += 2) { const i = (y * w + x) * 4; t++; if (Math.min(d[i], d[i + 1], d[i + 2]) > 248 || Math.max(d[i], d[i + 1], d[i + 2]) < 4) n++; } if (n / t > .12) r.push(k); } return r; }); diz(!est.length, 'nenhuma materia estourada nem preta', est.length ? 'itens ' + est : '18 vistas');
if (process.env.FOTO) { await A.evaluate(() => window.ve(6.5)); await A.screenshot({ path: process.env.FOTO }); }
const tv = await B.evaluate(async () => { const meio = d => { const i = (Math.round(d.height / 2) * d.width + Math.round(d.width / 2)) * 4; return d.data[i]; }, ini = meio(await window.ve(7.1)); window.renderAt(7.4); const a = window.NEX_ESPERA(); window.renderAt(7.8); const b = window.NEX_ESPERA(); await Promise.all([a, b]); const corrida = meio(await window.ve(7.8)); await window.ve(7.2); return [ini, corrida, meio(await window.ve(7.8))]; }); diz(tv[1] === tv[2] && tv[2] > tv[0] + 30, 'video na tela acompanha t, mesmo com pedidos atropelados', tv.join(' '));

// ------------------------------------------------------------------ o que o teste cego pegou
for (const [n, f] of [['listra', 'lum=128+90*sin(X/3)'], ['mancha', 'lum=128+random(1)*60-30']]) { const d = path.join(web, 'materiais/textura', n); fs.mkdirSync(d, { recursive: true }); spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', `color=c=gray:s=256x256,format=gray,geq=${f}`, '-frames:v', '1', path.join(d, 'cor.jpg')]); for (const [k, c] of [['nor', '0x8080ff'], ['rug', '0xc0c0c0']]) spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', `color=c=${c}:s=64x64`, '-frames:v', '1', path.join(d, k + '.jpg')]); fs.writeFileSync(path.join(d, 'info.json'), JSON.stringify({ ...JSON.parse(fs.readFileSync(path.join(px, 'info.json'))), nome: n, tamanho: 1 })); }
fs.writeFileSync(path.join(web, 'index2.html'), fs.readFileSync(path.join(web, 'index.html'), 'utf8').replace('src="filme.js"', 'src="filme2.js"'));
fs.writeFileSync(path.join(web, 'filme2.js'), `import { caixa, chao, filme, fosco, materia, metal, parede, plano } from './cena3d/cena3d.js';
const liso = ['#8a8f98', '#8a8f98', '#8a8f98'], frente = { lente: 50, abertura: 0, de: [0, 0, 5], olha: [0, 0, 0] }, por = (x, m, t = .8) => { const c = caixa([t, t, .1], m, { centro: true }); c.position.x = x; return c; };
plano('veio', 0, 1, async p => { await p.mundo({ ceu: liso, fundo: '#202020' }); p.sol({ de: [0, 1, 3], cor: '#fff' }); const o = [por(-.45, await materia('listra')), por(.45, await materia('listra', { veio: 'deitado' }))]; o[0].position.y = o[1].position.y = .9; const m = por(0, await materia('mancha')); m.position.y = -.4; p.por(...o, m); window.DIR = [...o, m].map(x => [x.material.userData.direcao?.linhas || '', x.material.userData.k3.tri.uGira.value]); p.camera(frente); });
for (const [id, a, so] of [['so', 1, true], ['todos', 2, false]]) plano(id, a, a + 1, async p => { await p.mundo({ ceu: liso, fundo: '#202020', luzCeu: .4 }); const e = por(-.45, fosco('#777')), d = por(.45, fosco('#777')); p.por(e, d); p.painel({ de: [0, .5, 2], olha: [0, 0, 0], tam: [.6, .6], cor: '#fff', forca: 1.5, ...(so ? { so: [e] } : {}) }); p.camera(frente); p.filme({ exposicao: 1 }); });
plano('estouro', 3, 4, async p => { await p.mundo({ ceu: liso, fundo: '#202020', luzCeu: .4 }); const forno = por(0, fosco('#eee')); p.por(forno); p.painel({ de: [0, 0, 1.5], olha: [0, 0, 0], tam: [.6, .6], cor: '#fff', forca: 30 }); p.camera(frente); p.filme({ exposicao: 1 }); });
plano('po', 4, 7, async p => { await p.mundo({ ceu: liso, fundo: '#202020' }); p.sol({ de: [1, 2, 1], cor: '#fff' }); p.por(chao(fosco('#555'), { lado: 5 })); window.PO = p.jato({ de: [0, 1, 0], para: [1, 0, 0], material: 'farinha', t: 0, ate: .1, n: 200 }); window.CAI = p.jato({ de: [0, 1, .3], para: [1, 0, 0], material: metal('#ccc'), t: 0, ate: .1, n: 200, vida: 4 }); p.camera({ ...frente, de: [0, 1, 5], olha: [0, 1, 0] }); });
plano('quadro', 7, 10, async p => { await p.mundo({ ceu: liso, fundo: '#202020' }); p.sol({ de: [1, 2, 3], cor: '#fff' }); const caneca = por(0, fosco('#a43')); p.por(caneca); p.cadaQuadro(t => { caneca.position.x = t < 1 ? 0 : 3; }); p.camera({ ...frente, foco: caneca }); });
for (const [id, a, refletor] of [['latao', 10, true], ['sem', 11, false]]) plano(id, a, a + 1, async p => { await p.mundo({ ceu: ['#050505', '#050505', '#050505'], fundo: '#050505', refletor }); p.sol({ de: [-3, 1, -1], cor: '#fff' }); p.por(por(0, metal('latao'))); p.camera(frente); p.filme({ exposicao: 1 }); });
plano('vulto', 12, 14, async p => { await p.mundo({ ceu: liso, fundo: '#202020', luzCeu: .4 }); p.sol({ de: [0, .2, 2], cor: '#fff', forca: 4 }); p.por(parede(fosco('#999'), { largura: 8 })); p.vulto({ em: [0, 0, 0], dist: .5, pose: 'andando', passa: 1 }); p.camera({ lente: 35, abertura: 0, de: [0, 1.1, 5], olha: [0, 1.1, 0] }); p.filme({ exposicao: 1 }); });
await filme(); window.NOME = await (async () => { try { metal('latinha'); } catch (e) { return e.message; } })();`);
const C = await abre('index2.html');
const grad = await C.evaluate(async () => { const { data: d, width: w } = await window.ve(.5), lado = (x0, y0) => { let gx = 0, gy = 0; for (let y = y0 - 40; y < y0 + 40; y++) for (let x = x0 - 40; x < x0 + 40; x++) { const i = (y * w + x) * 4; gx += Math.abs(d[i + 5] - d[i - 3]); gy += Math.abs(d[i + w * 4 + 1] - d[i - w * 4 + 1]); } return gx / gy; }, m = w / 2, e = Math.round(w * .45 / 5 * (50 / 20.25)); return [lado(m - e, m * 16 / 9 - e * 2), lado(m + e, m * 16 / 9 - e * 2), window.DIR]; });
diz(grad[0] > 1.5 && grad[1] < .67 && !grad[2][0][1] && !grad[2][1][1] && grad[2][2][1], 'textura com veio nao gira e o veio obedece', `em pe ${grad[0].toFixed(1)}, deitado ${grad[1].toFixed(1)}, sem veio gira: ${!!grad[2][2][1]}`);
const claro = (t, x) => C.evaluate(async ([t, x]) => { const { data: d, width: w, height: h } = await window.ve(t); let s = 0; for (let j = -15; j < 15; j++) for (let i = -15; i < 15; i++) s += d[((h / 2 + j) * w + Math.round(w / 2 + x * w * .2) + i) * 4 + 1]; return s / 900; }, [t, x]);
const lz = [await claro(1.5, -1), await claro(1.5, 1), await claro(2.5, -1), await claro(2.5, 1)]; diz(Math.abs(lz[0] - lz[2]) < 12 && lz[1] < lz[3] * .8, 'refletor com so: ilumina a peca indicada e nao a outra', `indicada ${lz[0].toFixed(0)} (sem so ${lz[2].toFixed(0)}), outra ${lz[1].toFixed(0)} (sem so ${lz[3].toFixed(0)})`);
const lt = [await claro(10.5, 0), await claro(11.5, 0)]; diz(lt[0] > lt[1] + 25, 'metal sem nada para refletir ganha refletor', `verde medio ${lt[0].toFixed(0)}; desligado ${lt[1].toFixed(0)}`);
const nm = await C.evaluate(() => window.NOME || ''); diz(/latao/.test(nm) && /cobre/.test(nm), 'metal com nome errado diz os nomes certos');
const po = await C.evaluate(async () => { const y = m => { const a = m.instanceMatrix.array; let s = 0, n = 0, b = 9, x = -9; for (let i = 0; i < m.count; i++) { if (!a[i * 16]) continue; n++; s += a[i * 16 + 13]; } return s / n; }, x = m => Array.from({ length: m.count }, (_, i) => m.instanceMatrix.array[i * 16 + 12]); await window.ve(5); const r = [y(window.PO), y(window.CAI)], a = x(window.PO); await window.ve(5 + 1 / 30); const b = x(window.PO); r.push(Math.max(...a.map((v, i) => Math.abs(v - b[i])).filter(v => v < 1))); return r; });
diz(po[0] > .8 && po[1] < .2 && po[2] < .02, 'po flutua, grao pesado cai', `depois de 1 s: farinha a ${po[0].toFixed(2)} m, metal a ${po[1].toFixed(2)} m; a farinha anda ${(po[2] * 1000).toFixed(1)} mm por quadro`);
for (const t of [3.2, 3.8]) await C.evaluate(t => window.ve(t), t); const av = await C.evaluate(() => window.CENA3D.avisos()), es = av.find(x => x.tipo === 'estouro' && /'forno'/.test(x.texto)), qd = av.find(x => x.tipo === 'fora');
diz(es && /p\.painel \(filme2\.js/.test(es.texto), 'aviso de peca estourada diz a peca e a luz', es?.texto.slice(0, 90)); diz(qd && /'caneca'/.test(qd.texto) && Math.abs(qd.t - 8) < .3, 'aviso de assunto fora do quadro diz a peca e o segundo', qd?.texto.slice(0, 80)); diz(av.filter(x => ['fora', 'corte', 'texto'].includes(x.tipo)).length === 1, 'nenhum alarme falso de enquadramento');
const vu = [await claro(13, 0), await claro(12.1, 0), await claro(13, 0)]; diz(vu[0] < vu[1] * .6 && vu[0] === vu[2], 'sombra de pessoa passa na parede na hora marcada', `${vu[0].toFixed(0)} quando cruza, ${vu[1].toFixed(0)} antes`);
// quadro deitado e cena escura demais
fs.writeFileSync(path.join(web, 'index3.html'), fs.readFileSync(path.join(web, 'index.html'), 'utf8').replace('src="filme.js"', 'src="filme3.js"'));
fs.writeFileSync(path.join(web, 'filme3.js'), `import { esfera, filme, fosco, luminoso, plano, vista } from './cena3d/cena3d.js';
plano('deitado', 0, 1, async p => { await p.mundo({ ceu: ['#111', '#111', '#111'], fundo: '#0a0a0a' }); p.sol({ de: [0, 1, 3], cor: '#fff' }); const bola = esfera(.5, luminoso('#ff2a1a', 1), { centro: true }); p.por(bola); p.camera({ lente: 50, abertura: 0, foco: bola, ...vista(bola, [0, 0, 1], .6, 50) }); p.filme({ exposicao: 1 }); });
for (const [id, a, escuro] of [['breu', 1, false], ['apagao', 4, true]]) plano(id, a, a + 3, async p => { await p.mundo({ ceu: ['#010101', '#010101', '#010101'], fundo: '#010101', luzCeu: .02 }); p.sol({ de: [-2, 1, 1], cor: '#fff', forca: .01 }); const o = esfera(.5, fosco('#777'), { centro: true }); p.por(o); p.camera({ lente: 50, abertura: 0, de: [0, 0, 5], olha: [0, 0, 0], foco: o }); p.filme({ exposicao: 1, escuro }); });
await filme();`);
const D = await abre('index3.html', [1920, 1080]), de = await D.evaluate(async () => { const { width: w, height: h } = await window.ve(.5), m = await window.miolo(.5); return [w, h, m[0] / w, m[1] / h, m[2] / h]; });
diz(de[0] === 960 && de[1] === 540 && Math.abs(de[2] - .5) < .01 && Math.abs(de[3] - .5) < .01 && de[4] > .5 && de[4] < .75, 'quadro deitado: assunto no meio e do tamanho pedido', `${de[0]}x${de[1]}, ocupa ${(de[4] * 100).toFixed(0)}% da altura`);
for (let t = 1.1; t < 7; t += .5) await D.evaluate(t => window.ve(t), t); const ne = (await D.evaluate(() => window.CENA3D.avisos())).filter(x => x.tipo === 'escuro');
diz(ne.length === 1 && /'breu'/.test(ne[0].texto) && /luzCeu/.test(ne[0].texto), 'cena escura demais avisa; apagao de proposito, nao', ne.map(x => x.texto.slice(0, 80)).join(' | '));
// a camera desce e o fundo liso escuro vira faixa preta: avisa. Fundo claro, parede atras, tela escura e preto de proposito, nao
fs.writeFileSync(path.join(web, 'index4.html'), fs.readFileSync(path.join(web, 'index.html'), 'utf8').replace('src="filme.js"', 'src="filme4.js"'));
fs.writeFileSync(path.join(web, 'filme4.js'), `import { caixa, chao, filme, fosco, parede, plano } from './cena3d/cena3d.js';
const desce = (id, a, fundo, { atras, escuro } = {}) => plano(id, a, a + 2, async p => { await p.mundo({ ceu: ['#dbe2ec', '#ebe6de', '#6a5646'], fundo }); p.sol({ de: [-1.2, .9, -.5], cor: '#ffe0b8' }); const pao = caixa([.2, .06, .1], fosco('#c98a4a')); p.por(chao(fosco('#8a6a4c'), { lado: 3 }), pao); if (atras) p.por(await atras(p)); if (escuro) p.filme({ escuro });
  p.camera({ lente: 50, abertura: 0, trilho: [{ t: 0, de: [0, .8, .12], olha: [0, 0, 0], foco: pao }, { t: 1, de: [0, .07, .6], olha: [0, .06, 0], foco: pao }] }); });
desce('vazio', 0, '#1a120d'); desce('claro', 2, '#c8a888'); desce('muro', 4, '#1a120d', { atras: () => parede(fosco('#a07c58'), { largura: 8, z: -1 }) }); desce('noite', 6, '#1a120d', { escuro: true });
desce('televisao', 8, '#c8a888', { atras: async p => { const t = await p.tela({ video: 'teste', tam: [3, 3] }); t.position.set(0, 0, -.5); return t; } });
await filme();`);
const F = await abre('index4.html'); for (let t = 0; t < 10; t += .5) await F.evaluate(t => window.ve(t), t + .01); const fx = (await F.evaluate(() => window.CENA3D.avisos())).filter(x => x.tipo === 'vazio');
diz(fx.length === 1 && /'vazio'/.test(fx[0].texto) && fx[0].t > .4 && /parede/.test(fx[0].texto), 'faixa preta de fundo avisa; fundo claro, parede, tela e escuro de proposito, nao', fx.map(x => x.texto.slice(0, 90)).join(' | '));
// buscar, com a internet de mentira: tamanhos diferentes, uma miniatura quebrada e uma que nao vem
const tb = path.join(path.dirname(web), 'busca'); fs.mkdirSync(tb); const nomes = ['wood_a', 'wood_big', 'wood_cinza', 'wood_que_falha', 'wood_quebrada']; for (const [n, c, f] of [['wood_a', '64x64', 'rgb24'], ['wood_big', '300x120', 'rgba'], ['wood_cinza', '90x200', 'gray']]) spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', `color=c=white:s=${c},format=${f}`, '-frames:v', '1', path.join(tb, n + '.png')]);
fs.writeFileSync(path.join(tb, 'rede.mjs'), `import fs from 'node:fs'; const cat = Object.fromEntries(${JSON.stringify(nomes)}.map((n, i) => [n, { name: n, tags: ['wood'], categories: ['wood'], download_count: 99 - i }]));
globalThis.fetch = async u => { u = String(u); const m = u.match(/thumbs\\/(\\w+)\\.png/); if (!m) return new Response(JSON.stringify(/ambientcg/.test(u) ? { foundAssets: [] } : cat)); if (m[1] === 'wood_que_falha') return new Response('', { status: 500 }); return new Response(m[1] === 'wood_quebrada' ? Buffer.from('nao sou imagem') : fs.readFileSync(${JSON.stringify(tb)} + '/' + m[1] + '.png')); };`);
const bs = roda(['--import', path.join(tb, 'rede.mjs'), cli, 'buscar', 'textura', 'wood', '--saida', path.join(tb, 'b.jpg')], { CENA3D_CACHE: path.join(tb, 'cache') }), cru = spawnSync('ffmpeg', ['-v', 'error', '-i', path.join(tb, 'b.jpg'), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { maxBuffer: 1e8 }).stdout, larg = 264 * 5, conta = (k, y0, y1, min) => { let n = 0; for (let y = y0; y < y1; y++) for (let x = k * 264 + 8; x < k * 264 + 256; x++) if (cru[y * larg + x] > min) n++; return n; };
if (process.env.FOTO) fs.copyFileSync(path.join(tb, 'b.jpg'), process.env.FOTO + '.busca.jpg');
const cheia = nomes.map((_, k) => conta(k, 10, 254, 200) > 5000), escrito = nomes.map((_, k) => conta(k, 264, cru.length / larg, 170) > 100); diz(bs.ok && cheia.join() === 'true,true,true,false,false' && escrito.every(Boolean) && /sem imagem: wood_que_falha, wood_quebrada/.test(bs.texto), 'buscar: nome embaixo de cada miniatura, falha vira quadro vazio', bs.ok ? '' : bs.texto.slice(0, 200));
// kit sem node_modules ao lado: acha os modulos pelo NODE_PATH; sem nada, ensina a instalar
const so = path.join(path.dirname(web), 'solto'), mods = path.join(path.dirname(web), 'mods'); fs.cpSync(raiz, so, { recursive: true, filter: f => !/node_modules/.test(path.relative(raiz, f)) }); for (const n of ['three', '@dimforge/rapier3d-compat']) { fs.mkdirSync(path.dirname(path.join(mods, n)), { recursive: true }); fs.symlinkSync(roda([cli, 'onde', n]).texto.trim(), path.join(mods, n)); }
const vz = path.join(path.dirname(web), 'casa'); fs.mkdirSync(vz); const amb = { HOME: vz, USERPROFILE: vz, CENA3D_MODULOS: '', NEX_VIDEO_GEN_HOME: '' }, com = roda([path.join(so, 'cena3d.mjs'), 'abrir', path.join(so, 'web')], { ...amb, NODE_PATH: mods }, so), sem = roda([path.join(so, 'cena3d.mjs'), 'abrir', path.join(so, 'web2')], { ...amb, NODE_PATH: '' }, so);
diz(com.ok && fs.existsSync(path.join(so, 'web/cena3d/vendor/three.module.js')) && !sem.ok && /npm i /.test(sem.texto), 'modulos em outra pasta funcionam; sem eles, o erro ensina a instalar', com.ok ? '' : com.texto.slice(0, 200));

diz(!fora.length, 'nenhum pedido para fora', fora.slice(0, 3).join(' '));
const leia = path.join(raiz, 'LEIA.md'); if (fs.existsSync(leia)) { const t = fs.readFileSync(leia, 'utf8'), pal = t.split(/\s+/).filter(x => /[\p{L}\d]/u.test(x)).length, nomes = await A.evaluate(async () => Object.keys(await import('./cena3d/cena3d.js'))), falta = nomes.filter(x => !new RegExp(`\\b${x}\\b`).test(t)); diz(pal <= 900, 'LEIA.md ate 900 palavras', `${pal}`); diz(!falta.length, 'LEIA.md cita tudo que o kit exporta', falta.join(' ')); }
await nav.close(); srv.close(); fs.rmSync(path.dirname(web), { recursive: true, force: true });
console.log(`${falhou ? falhou + ' falha(s)' : 'tudo certo'} em ${((Date.now() - t0) / 1000).toFixed(0)} s`); process.exit(falhou ? 1 : 0);

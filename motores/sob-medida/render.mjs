// Fotos e video do motor sob medida. Rode dentro da pasta do estudio:
//   node render.mjs stills 0.5,3,7.2 [pasta]       -> JPG
//   node render.mjs video silent.mp4 [fps]         -> video sem audio
//   node render.mjs sons                           -> efeitos declarados pelas cenas
// Opcoes: --tamanho 1920x1080 (o quadro em que as cenas foram desenhadas; padrao 1080x1920) · --de 1 --ate 4 (trecho)
//         --largura 540 (sai menor, com o mesmo desenho) · --fps 30 · --paginas 3 · --borrao 6 (0 desliga)
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), 'x.js'));
const { chromium } = require('playwright');

const pos = [], op = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a.startsWith('--')) op[a.slice(2)] = process.argv[++i]; else pos.push(a);
}
const [modo, a1, a2] = pos;

// a foto do navegador vem em faixa cheia e bt601; o video sai na faixa comum e em bt709, convertido e marcado, como todo video do motor
const COR = ['-vf', 'scale=in_range=auto:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
  '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709'];

const RAIZ = path.resolve('web');
const tipos = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.ttf': 'font/ttf', '.woff2': 'font/woff2',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.json': 'application/json' };
const srv = http.createServer((req, res) => {
  const p = path.resolve(RAIZ, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0])));
  if (p !== RAIZ && !p.startsWith(RAIZ + path.sep)) { res.writeHead(403); res.end(); return; }
  fs.readFile(p, (e, d) => { if (e) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'content-type': tipos[path.extname(p)] || 'application/octet-stream' }); res.end(d); });
}).listen(0, '127.0.0.1');
await new Promise(ok => srv.once('listening', ok));

const GL = process.env.GL === 'swiftshader' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--enable-gpu'];
const erros = [], abertos = [];
const [W, H] = String(op.tamanho || '1080x1920').split('x').map(Number);
const largura = Number(op.largura || (modo === 'sons' ? W / 4 : W));       // so para ler a lista de sons, a imagem pode ser pequena
const ditos = new Set(), avisar = m => { if (!ditos.has(m)) { ditos.add(m); console.log(m); } };                       // avisos do kit 3D: peca cortada, estourada, escura
const sair = async cod => { await Promise.all(abertos.map(b => b.close())); srv.close(); process.exit(cod); };

// so o 127.0.0.1 atende: o resto cai num proxy que nao existe, e a cena nao depende da internet
const SO_AQUI = { server: 'http://127.0.0.1:9', bypass: '<-loopback>,127.0.0.1' };
const fora = u => { if (/^https?:/.test(u) && new URL(u).hostname !== '127.0.0.1') erros.push(`barrei ${u}: a cena nao busca nada na internet. Baixe para a pasta web/ do estudio e use o caminho do arquivo`); };

async function abrir() {
  const browser = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: [...GL, '--ignore-gpu-blocklist'], proxy: SO_AQUI });
  abertos.push(browser);
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: largura / W });
  page.on('request', r => fora(r.url()));
  page.on('pageerror', e => erros.push(e.message));
  page.on('console', m => { if (m.type() === 'error' && !m.text().includes('Failed to load resource')) erros.push(m.text()); else if (m.text().startsWith('[cena3d]')) avisar(m.text()); });
  page.on('response', r => { if (r.status() === 404 && !r.url().endsWith('favicon.ico')) erros.push('arquivo nao encontrado: ' + r.url().split('/').slice(3).join('/')); });
  await page.goto(`http://127.0.0.1:${srv.address().port}/index.html`);
  await page.evaluate(() => document.fonts.ready);
  // formatos com o kit so montam as cenas depois de carregar as fontes
  if (!erros.length) await page.waitForFunction(() => typeof window.renderAt === 'function', null, { timeout: 20000 }).catch(() => {});
  if (erros.length || !(await page.evaluate(() => typeof window.renderAt === 'function'))) {
    console.log('[err] a pagina nao carregou as cenas:\n' + erros.map(e => '[err] ' + e).join('\n')); await sair(1);
  }
  await page.evaluate(async () => { if (window.NEX_ESPERA) await window.NEX_ESPERA(); });
  // cena feita para outra proporcao sairia cortada ou com vazio: melhor parar aqui
  const [l, a] = await page.evaluate(() => { const p = document.getElementById('palco'); return p ? [p.offsetWidth, p.offsetHeight] : [0, 0]; });
  if (l && (Math.abs(l - W) > 2 || Math.abs(a - H) > 2)) {
    console.log(`[err] as cenas foram desenhadas em ${l}x${a} e o projeto pede ${W}x${H}. No estilo.css, use 100vw e 100vh em html, body, #palco e .cena, e reposicione as pecas; ou volte a proporcao do brief.json`); await sair(1);
  }
  return { browser, page };
}

const um = await abrir(), janelas = [um];
const dur = await um.page.evaluate(() => window.DUR);
async function foto(page, t, qualidade = 97) {
  await page.evaluate(async x => {
    window.renderAt(x);
    if (window.NEX_ESPERA) await window.NEX_ESPERA();
  }, t);
  const pronta = await page.screenshot({ type: 'jpeg', quality: qualidade });
  await legivel(page, t);
  return pronta;
}
// a palavra escrita na parede tem de aparecer contra o que esta atras dela NESTE quadro, seja a sala ou uma luz que a cena pos.
// Tres recortes pequenos (como esta, sem a palavra e com ela marcada) dizem o contraste da letra; uma vez a cada 0,25 s
const lidas = new Map();
async function legivel(page, t) {
  for (const { i, texto, caixa: [x, y, l, a] } of await page.evaluate(() => (window.NEX_NA_PAREDE ? window.NEX_NA_PAREDE() : []))) {
    if (Math.abs((lidas.get(texto) ?? -9) - t) < .24) continue;
    const clip = { x: Math.max(0, x), y: Math.max(0, y) }; clip.width = Math.min(W, x + l) - clip.x; clip.height = Math.min(H, y + a) - clip.y;
    if (clip.width < 8 || clip.height < 8) continue;
    lidas.set(texto, t);
    const recortes = [];
    for (const modo of ['', 'some', 'marca']) {
      if (modo) await page.evaluate(([n, m]) => window.NEX_NA_PAREDE(n, m), [i, modo]);
      recortes.push((await page.screenshot({ type: 'png', clip })).toString('base64'));
    }
    await page.evaluate(n => window.NEX_NA_PAREDE(n, null), i);
    const ruim = await page.evaluate(async lista => {
      const [com, sem, marca] = await Promise.all(lista.map(async s => {
        const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode();
        const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
        const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0); return g.getImageData(0, 0, c.width, c.height);
      }));
      const lin = v => ((v / 255) ** 2.2), luz = (d, k) => .2126 * lin(d[k]) + .7152 * lin(d[k + 1]) + .0722 * lin(d[k + 2]);
      const fatias = Array.from({ length: 8 }, () => [0, 0, 0]);
      for (let k = 0, n = 0; k < com.data.length; k += 4, n++) {
        const falta = Math.abs(marca.data[k + 1] - sem.data[k + 1]) + Math.abs(marca.data[k] - sem.data[k]) + Math.abs(marca.data[k + 2] - sem.data[k + 2]);
        if (falta < 200) continue;                                     // fora da letra, ou atras da cabeca
        const f = fatias[Math.floor((n % com.width) / com.width * 8)]; f[0]++; f[1] += luz(com.data, k); f[2] += luz(sem.data, k);
      }
      const cheias = fatias.filter(f => f[0] > com.width * com.height * .002);
      const some = cheias.filter(([n, u, v]) => (Math.max(u, v) / n + .05) / (Math.min(u, v) / n + .05) < 2);
      return cheias.length > 1 && some.length >= cheias.length * .25;
    }, recortes);
    if (ruim) await page.evaluate(([q, m]) => NEX.avisar(q, m), [t, `a palavra "${texto}" quase nao se le: a parede atras dela esta da mesma claridade que a letra. Tire a luz dali, ou mude x, y ou a cor (css)`]);
  }
}
// borrao de movimento: media de subquadros (obturador de 180 graus), somados num canvas a parte
async function borrado(w, t, fps, n) {
  const quadros = [];
  for (let k = 0; k < n; k++) quadros.push((await foto(w.page, Math.min(dur, t + (k / n) * 0.5 / fps), 95)).toString('base64'));
  w.mistura = w.mistura || await w.browser.newPage();
  const b64 = await w.mistura.evaluate(async lista => {
    const imgs = await Promise.all(lista.map(async s => createImageBitmap(await (await fetch('data:image/jpeg;base64,' + s)).blob())));
    const c = document.createElement('canvas'); c.width = imgs[0].width; c.height = imgs[0].height;
    const g = c.getContext('2d');
    imgs.forEach((im, i) => { g.globalAlpha = 1 / (i + 1); g.drawImage(im, 0, 0); });
    return c.toDataURL('image/jpeg', 0.97).split(',')[1];
  }, quadros);
  return Buffer.from(b64, 'base64');
}

if (modo === 'stills') {
  const pasta = a2 || 'stills'; fs.mkdirSync(pasta, { recursive: true });
  for (const t of a1.split(',').map(Number)) { fs.writeFileSync(path.join(pasta, `s_${t.toFixed(2).padStart(6, '0')}.jpg`), await foto(um.page, Math.min(t, dur))); console.log('foto', t); }
} else if (modo === 'video') {
  const fps = Number(op.fps || a2 || 30);
  const ini = Math.round(Number(op.de || 0) * fps), fim = Math.round(Math.min(dur, Number(op.ate ?? dur)) * fps);
  if (!a1 || fim <= ini) { console.log('[err] trecho vazio ou sem arquivo de saida'); await sair(1); }
  const n = op.borrao == null ? 6 : Number(op.borrao);
  const faixas = await um.page.evaluate(() => window.BORRAO || []);
  const paginas = Math.max(1, Number(op.paginas || Math.min(3, Math.max(1, Math.floor(os.cpus().length / 3)))));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'nex-quadros-'));
  const comeco = Date.now();
  let prox = ini, feitos = 0, borrados = 0;
  const trabalhar = async w => {
    while (prox < fim) {
      const f = prox++, t = f / fps;
      const rapido = n > 1 && faixas.some(([a, b]) => t + 0.5 / fps > a && t < b);
      if (rapido) borrados++;
      fs.writeFileSync(path.join(tmp, String(f - ini).padStart(6, '0') + '.jpg'), rapido ? await borrado(w, t, fps, n) : await foto(w.page, t));
      if (++feitos % 30 === 0) console.log(`quadro ${feitos}/${fim - ini}`);
    }
  };
  const outros = await Promise.all(Array.from({ length: paginas - 1 }, abrir));
  janelas.push(...outros);
  let falha = null;
  try { await Promise.all([um, ...outros].map(trabalhar)); } catch (e) { falha = 'o quadro nao foi desenhado: ' + e.message; }
  if (!falha && !erros.length) {
    falha = await new Promise(ok => {
      const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-framerate', String(fps), '-i', path.join(tmp, '%06d.jpg'), '-c:v', 'libx264', '-preset', 'medium',
        '-crf', '16', ...COR, a1], { stdio: ['ignore', 'inherit', 'pipe'] });
      let msg = '';
      ff.stderr.on('data', d => { msg += d; });
      ff.on('error', e => ok('nao consegui rodar o ffmpeg: ' + e.message));
      ff.on('close', c => ok(c === 0 ? null : `o ffmpeg falhou (codigo ${c}): ${msg.slice(-800)}`));
    });
  }
  fs.rmSync(tmp, { recursive: true, force: true });
  if (falha || erros.length) { console.log([falha, ...erros].filter(Boolean).map(e => '[err] ' + e).join('\n')); await sair(1); }
  console.log(`${fim - ini} quadros (${borrados} com borrao), ${paginas} pagina(s), ${((Date.now() - comeco) / 1000).toFixed(1)} s`);
} else if (modo === 'sons') {
  console.log('DUR=' + dur);
  console.log('SONS=' + JSON.stringify(await um.page.evaluate(() => window.SONS || [])));
  console.log('CLIPES=' + JSON.stringify(await um.page.evaluate(() => window.CLIPES || [])));
} else { console.log('uso: node render.mjs stills 1,2,3 [pasta] | video saida.mp4 [fps] | sons   [--tamanho LxA --de s --ate s --largura px --fps n --paginas n --borrao n]'); }
// a trava do rosto e do pe (kit/lugar.js): junta os quadros seguidos num trecho so
if (modo !== 'sons') {
  const ditas = new Map(), seg = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
  for (const w of janelas) for (const [t, m] of await w.page.evaluate(() => window.NEX_AVISOS || []).catch(() => [])) ditas.set(m, (ditas.get(m) || new Set()).add(t));
  for (const [m, ts] of ditas) {
    const trechos = []; for (const t of [...ts].sort((a, b) => a - b)) { const u = trechos.at(-1); if (u && t - u[1] < .3) u[1] = t; else trechos.push([t, t]); }
    avisar('[nex] ' + trechos.slice(0, 6).map(([a, b]) => b - a > .1 ? `${seg(a)} a ${seg(b)}` : seg(a)).join(', ') + ': ' + m);
  }
}
for (const a of await um.page.evaluate(() => window.CENA3D?.avisos() ?? []).catch(() => [])) if (a.tipo !== 'nota') avisar('[cena3d] ' + a.texto);      // e os que so aparecem no quadro pronto
if (erros.length) console.log(erros.map(e => '[err] ' + e).join('\n'));
await sair(0);

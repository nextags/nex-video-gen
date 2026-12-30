// Navegador do motor longo. O Python (motor/nexmotor/longo.py) manda um trabalho por linha (JSON) na entrada;
// cada resposta sai numa linha que comeca com @@. Um navegador por trabalhador, um contexto novo por bloco.
//   node render.mjs <trabalhadores>
// Trabalho: {job, op, rotas: [[prefixo, [pastas]]], virtuais: {nome: texto}, largura, fps, ...}
//   video: {t0, n, borrao, saida}   estado: {t, fica}   fotos: {tempos, saidas}   textos: {tempos}   trajetoria: {tempos}
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import { spawn } from 'node:child_process';
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), 'x.js'));
const { chromium } = require('playwright');

const PALCO = { width: 1920, height: 1080 };
const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.ttf': 'font/ttf', '.otf': 'font/otf', '.woff2': 'font/woff2', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.mp4': 'video/mp4' };
const trabalhos = new Map();

// endereco /j/<job>/<resto> -> arquivo nas rotas daquele trabalho
function resolver(t, resto) {
  for (const [prefixo, pastas] of t.rotas) {
    if (!resto.startsWith(prefixo)) continue;
    for (const pasta of pastas) {
      const raiz = path.resolve(pasta), p = path.resolve(raiz, './' + resto.slice(prefixo.length));
      if (p.startsWith(raiz + path.sep) && fs.existsSync(p) && fs.statSync(p).isFile()) return p;
    }
  }
  return null;
}
const srv = http.createServer((req, res) => {
  const partes = path.posix.normalize(decodeURIComponent(req.url.split('?')[0])).split('/');
  const reg = partes[1] === 'j' && trabalhos.get(partes[2]);
  const resto = partes.slice(3).join('/');
  if (!reg) { res.writeHead(404); res.end(); return; }
  const v = reg.t.virtuais?.[resto];
  if (v != null) { res.writeHead(200, { 'content-type': tipos[path.extname(resto)] || 'text/plain' }); res.end(v); return; }
  const arq = resolver(reg.t, resto);
  if (!arq) { res.writeHead(404); res.end(); return; }
  reg.usados.add(arq);
  fs.readFile(arq, (e, d) => { if (e) { res.writeHead(500); res.end(); return; } res.writeHead(200, { 'content-type': tipos[path.extname(arq).toLowerCase()] || 'application/octet-stream' }); res.end(d); });
}).listen(0, '127.0.0.1');
await new Promise(ok => srv.once('listening', ok));

const GL = process.env.GL === 'swiftshader' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--enable-gpu'];
// so o 127.0.0.1 atende: o resto cai num proxy que nao existe, e a cena nao depende da internet
const SO_AQUI = { server: 'http://127.0.0.1:9', bypass: '<-loopback>,127.0.0.1' };
const lancar = () => chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: [...GL, '--ignore-gpu-blocklist', '--hide-scrollbars'], proxy: SO_AQUI });

async function abrir(w, t) {
  if (w.usos > 40) { await w.browser.close(); w.browser = null; }        // navegador novo de vez em quando: memoria
  if (!w.browser) { w.browser = await lancar(); w.usos = 0; w.mistura = null; }
  w.usos++;
  const ctx = await w.browser.newContext({ viewport: PALCO, deviceScaleFactor: t.largura / PALCO.width });
  const page = await ctx.newPage(), erros = [], avisos = [];
  page.on('pageerror', e => erros.push(e.message));
  const cdpErros = await ctx.newCDPSession(page);                        // erro de sintaxe: diz o arquivo e a linha
  await cdpErros.send('Runtime.enable');
  cdpErros.on('Runtime.exceptionThrown', ({ exceptionDetails: d }) => { if (d.url) erros.push(`em ${d.url.split('/').slice(5).join('/')}, linha ${d.lineNumber + 1}`); });
  page.on('console', m => { if (m.type() === 'error' && !m.text().includes('Failed to load resource')) erros.push(m.text()); else if (/^\[(nex|cena3d)\]/.test(m.text())) avisos.push(m.text().replace('[nex] ', '')); });
  page.on('response', r => { if (r.status() >= 400 && !r.url().endsWith('favicon.ico')) erros.push('arquivo nao encontrado: ' + r.url().split('/').slice(5).join('/')); });
  const fora = u => { if (/^https?:/.test(u) && new URL(u).hostname !== '127.0.0.1') { erros.push(`barrei ${u}: a cena nao busca nada na internet. Baixe para a pasta do projeto e use o caminho do arquivo`); quebrou(); } };
  page.on('request', r => fora(r.url()));
  let quebrou; const quebra = new Promise(ok => { quebrou = () => setTimeout(ok, 500); });
  page.on('pageerror', () => quebrou());
  await page.goto(`http://127.0.0.1:${srv.address().port}/j/${t.job}/index.html`);
  await Promise.race([quebra, page.waitForFunction(() => window.NEXL_PRONTO === true || window.NEXL_FALHA, null, { timeout: 180000 }).catch(() => {})]);
  const falha = await page.evaluate(() => window.NEXL_FALHA || (window.NEXL_PRONTO === true ? '' : 'a cena nao ficou pronta em 180 s'));
  if (falha) erros.unshift(falha);
  if (erros.length) { await ctx.close(); throw new Error(erros.join('\n')); }
  const cdp = await ctx.newCDPSession(page);
  return { ctx, page, cdp, erros, avisos };
}
const desenhar = (p, t) => p.page.evaluate(async x => { window.renderAt(x); await window.NEXL_ESPERA(); }, t);
// forma mais rapida medida sem perda visivel: captura direta do CDP, JPG 97 otimizado para velocidade
const capturar = async p => Buffer.from((await p.cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 97, optimizeForSpeed: true })).data, 'base64');
const foto = async (p, t) => { await desenhar(p, t); return capturar(p); };

// borrao de movimento: media de subquadros (obturador de 180 graus)
async function borrado(w, p, t, fps, n) {
  const quadros = [];
  for (let k = 0; k < n; k++) quadros.push((await foto(p, t + (k / n) * 0.5 / fps)).toString('base64'));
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

function codificador(saida, fps) {
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-bf', '0', '-g', String(fps * 2), '-video_track_timescale', '90000',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-f', 'mp4', saida], { stdio: ['pipe', 'ignore', 'pipe'] });
  let msg = '', morto = false;
  ff.stderr.on('data', d => { msg += d; });
  ff.stdin.on('error', () => { morto = true; });
  const fim = new Promise((ok, nao) => { ff.on('error', nao); ff.on('close', c => c === 0 ? ok() : nao(new Error('ffmpeg: ' + msg.slice(-600)))); });
  fim.catch(() => { morto = true; });
  return {
    async escrever(buf) { if (!morto && !ff.stdin.write(buf)) await Promise.race([new Promise(r => ff.stdin.once('drain', r)), fim]); },
    async fechar() { ff.stdin.end(); await fim; },
    matar() { ff.kill('SIGKILL'); }
  };
}

async function fazer(w, t) {
  const comeco = Date.now();
  const p = await abrir(w, t);
  const r = {};
  try {
    const conferir = () => { if (p.erros.length) throw new Error(p.erros.join('\n')); };
    if (t.op === 'video') {
      const faixas = t.borrao > 1 ? await p.page.evaluate(() => window.BORRAO || []) : [];
      const ff = codificador(t.saida, t.fps);
      let borrados = 0;
      try {
        for (let i = 0; i < t.n; i++) {
          const s = t.t0 + i / t.fps;
          const rapido = faixas.some(([a, b]) => s + 0.5 / t.fps > a && s < b);
          if (rapido) borrados++;
          await ff.escrever(rapido ? await borrado(w, p, s, t.fps, t.borrao) : await foto(p, s));
          conferir();
        }
        await ff.fechar();
      } catch (e) { ff.matar(); throw e; }
      r.quadros = t.n; r.borrados = borrados;
    } else if (t.op === 'estado') {
      await desenhar(p, t.t);
      r.objetos = await p.page.evaluate(([ids, s, fps]) => window.MOTOR_LONGO.estados(ids, s, fps), [t.fica, t.t, t.fps]);
    } else if (t.op === 'fotos') {
      for (let i = 0; i < t.tempos.length; i++) fs.writeFileSync(t.saidas[i], await foto(p, t.tempos[i]));
    } else if (t.op === 'trajetoria') {
      r.pontos = [];
      for (const s of t.tempos) { await desenhar(p, s); r.pontos.push(await p.page.evaluate(() => window.MOTOR_LONGO.naTela())); }
    } else if (t.op === 'textos') {
      r.textos = [];
      for (const s of t.tempos) {
        await desenhar(p, s); const a = await p.page.evaluate(() => window.MOTOR_LONGO.textos());
        await desenhar(p, s + 0.25); const b = await p.page.evaluate(() => window.MOTOR_LONGO.textos());
        // so vale o que continua com o mesmo problema no mesmo lugar (animacao de entrada nao conta)
        r.textos.push({ t: s, problemas: a.filter(x => b.some(y => y.texto === x.texto && y.tipo === x.tipo && Math.abs(y.x - x.x) < 6 && Math.abs(y.y - x.y) < 6)) });
      }
    }
    conferir();
    r.sons = await p.page.evaluate(() => [...(window.SONS || []), ...(window.EVENTOS || [])]);   // momentos que pedem som real
    r.insercoes = await p.page.evaluate(() => window.INSERCOES || []);
    for (const a of await p.page.evaluate(() => window.CENA3D?.avisos() ?? [])) if (a.tipo !== 'nota') p.avisos.push('[cena3d] ' + a.texto);
    r.avisos = [...new Set(p.avisos)];
    r.segundos = (Date.now() - comeco) / 1000;
    return r;
  } finally { await p.ctx.close().catch(() => {}); }
}

const fila = [], livres = [];
const N = Math.max(1, Number(process.argv[2] || 2));
const responder = o => process.stdout.write('@@' + JSON.stringify(o) + '\n');
let fechado = false;
async function trabalhador() {
  const w = { browser: null, usos: 0 };
  for (;;) {
    if (!fila.length) {
      if (fechado) break;
      await new Promise(ok => livres.push(ok));
      continue;
    }
    const t = fila.shift(), reg = { t, usados: new Set() };
    trabalhos.set(t.job, reg);
    try {
      const r = await fazer(w, t);
      responder({ job: t.job, ok: true, deps: [...reg.usados], ...r });
    } catch (e) {
      responder({ job: t.job, ok: false, erro: e.message });
      await w.browser?.close().catch(() => {}); w.browser = null;
    }
    trabalhos.delete(t.job);
  }
  await w.browser?.close().catch(() => {});
}
const acordar = () => livres.splice(0).forEach(f => f());
readline.createInterface({ input: process.stdin }).on('line', l => { if (l.trim()) { fila.push(JSON.parse(l)); acordar(); } })
  .on('close', () => { fechado = true; acordar(); });
await Promise.all(Array.from({ length: N }, trabalhador));
srv.close();
process.exit(0);

// Previa e render avulso das telas (fora do motor longo). Serve a pasta montada por `nex.py telas` e tira os quadros.
//   node render.mjs <pasta> conferir
//   node render.mjs <pasta> fotos 1,2.5 <destino>
//   node render.mjs <pasta> video <saida.mp4> [--fps 30] [--paginas 2] [--de 0] [--ate 9]
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), 'x.js'));
const { chromium } = require('playwright');

const pos = [], op = {};
for (let i = 2; i < process.argv.length; i++) { const a = process.argv[i]; if (a.startsWith('--')) op[a.slice(2)] = process.argv[++i]; else pos.push(a); }
const [pasta, modo, a1, a2] = pos;
const RAIZ = path.resolve(pasta);
const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.gif': 'image/gif' };
const srv = http.createServer((req, res) => {
  const p = path.resolve(RAIZ, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0])));
  if (!p.startsWith(RAIZ + path.sep)) { res.writeHead(403); res.end(); return; }
  fs.readFile(p, (e, d) => { if (e) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'content-type': tipos[path.extname(p).toLowerCase()] || 'application/octet-stream' }); res.end(d); });
}).listen(0, '127.0.0.1');
await new Promise(ok => srv.once('listening', ok));
const info = JSON.parse(fs.readFileSync(path.join(RAIZ, 'palco.json'), 'utf8'));
const navegadores = [], erros = [];
async function abrir() {
  const b = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  navegadores.push(b);
  const page = await b.newPage({ viewport: { width: info.W, height: info.H } });
  page.on('pageerror', e => erros.push(e.message));
  page.on('response', r => { if (r.status() === 404 && !r.url().endsWith('favicon.ico')) erros.push('arquivo nao encontrado: ' + r.url().split('/').slice(3).join('/')); });
  await page.goto(`http://127.0.0.1:${srv.address().port}/index.html`);
  await page.waitForFunction(() => window.PRONTO || window.FALHA, null, { timeout: 30000 }).catch(() => {});
  const falha = await page.evaluate(() => window.FALHA || (window.PRONTO ? '' : 'a pagina nao ficou pronta'));
  if (falha) throw new Error(falha);
  return { page, cdp: await page.context().newCDPSession(page) };
}
const foto = async (w, t) => {
  await w.page.evaluate(async x => { window.renderAt(x); if (window.NEX_ESPERA) await window.NEX_ESPERA(); }, t);
  return Buffer.from((await w.cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 96, optimizeForSpeed: true })).data, 'base64');
};
let codigo = 0;
try {
  const um = await abrir();
  if (modo === 'conferir') {
    console.log('CONFERE=' + JSON.stringify(await um.page.evaluate(() => ({ problemas: window.R.conferir(), avisos: window.R.avisos, focos: window.R.focos.map(f => ({ passo: f.n, t: +f.t.toFixed(2), zoom: +f.zoom.toFixed(2), px: f.px })), eventos: window.R.eventos }))));
  } else if (modo === 'fotos') {
    fs.mkdirSync(a2, { recursive: true });
    for (const t of a1.split(',').map(Number)) fs.writeFileSync(path.join(a2, `s_${t.toFixed(2).padStart(6, '0')}.jpg`), await foto(um, t));
  } else if (modo === 'video') {
    const fps = Number(op.fps || 30), ini = Math.round(Number(op.de || 0) * fps), fim = Math.round(Number(op.ate || info.dur) * fps);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
      // a foto do navegador vem em faixa cheia e bt601; o video sai na faixa comum e em bt709, como todo video do motor
      '-vf', 'scale=in_range=auto:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
      '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', a1], { stdio: ['pipe', 'inherit', 'inherit'] });
    const acabou = new Promise((ok, nao) => ff.on('close', c => c ? nao(new Error('o ffmpeg falhou')) : ok()));
    const todos = [um, ...await Promise.all(Array.from({ length: Number(op.paginas || 2) - 1 }, abrir))];
    const t0 = Date.now();
    for (let f = ini; f < fim; f += todos.length) {                    // lote de um quadro por navegador, escrito em ordem
      const lote = await Promise.all(todos.slice(0, fim - f).map((w, i) => foto(w, (f + i) / fps)));
      for (const q of lote) if (!ff.stdin.write(q)) await new Promise(ok => ff.stdin.once('drain', ok));
    }
    ff.stdin.end(); await acabou;
    console.log(`${fim - ini} quadros em ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  }
  if (erros.length) { console.log([...new Set(erros)].map(e => '[err] ' + e).join('\n')); codigo = 1; }
} catch (e) { console.log('[err] ' + e.message); codigo = 1; }
await Promise.all(navegadores.map(b => b.close())); srv.close(); process.exit(codigo);

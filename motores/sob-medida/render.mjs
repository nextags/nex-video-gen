// Fotos e video do motor sob medida. Rode dentro da pasta do estudio:
//   node render.mjs stills 0.5,3,7.2 [pasta]      -> JPG
//   node render.mjs video silent.mp4 [fps]         -> quadros para o ffmpeg (sem audio)
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), 'x.js'));
const { chromium } = require('playwright');

const RAIZ = path.resolve('web');
const tipos = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.ttf': 'font/ttf', '.woff2': 'font/woff2',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.json': 'application/json' };
const srv = http.createServer((req, res) => {
  const p = path.resolve(RAIZ, '.' + path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0])));
  if (p !== RAIZ && !p.startsWith(RAIZ + path.sep)) { res.writeHead(403); res.end(); return; }
  fs.readFile(p, (e, d) => { if (e) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'content-type': tipos[path.extname(p)] || 'application/octet-stream' }); res.end(d); });
}).listen(0, '127.0.0.1');
await new Promise(ok => srv.once('listening', ok));

const GL = process.env.GL === 'swiftshader' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--enable-gpu'];
const browser = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: [...GL, '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
const erros = [];
page.on('pageerror', e => erros.push(e.message));
page.on('console', m => { if (m.type() === 'error' && !m.text().includes('Failed to load resource')) erros.push(m.text()); });
page.on('response', r => { if (r.status() === 404 && !r.url().endsWith('favicon.ico')) erros.push('arquivo nao encontrado: ' + r.url().split('/').slice(3).join('/')); });
await page.goto(`http://127.0.0.1:${srv.address().port}/index.html`);
await page.evaluate(() => document.fonts.ready);
const sair = async cod => { await browser.close(); srv.close(); process.exit(cod); };
if (erros.length || !(await page.evaluate(() => typeof window.renderAt === 'function'))) {
  console.log('[err] a pagina nao carregou as cenas:\n' + erros.map(e => '[err] ' + e).join('\n')); await sair(1);
}
const dur = await page.evaluate(() => window.DUR);
const foto = async t => { await page.evaluate(x => window.renderAt(x), t); return page.screenshot({ type: 'jpeg', quality: 92 }); };

const [modo, a1, a2] = process.argv.slice(2);
if (modo === 'stills') {
  const pasta = a2 || 'stills'; fs.mkdirSync(pasta, { recursive: true });
  for (const t of a1.split(',').map(Number)) { fs.writeFileSync(path.join(pasta, `s_${t.toFixed(2).padStart(6, '0')}.jpg`), await foto(Math.min(t, dur))); console.log('foto', t); }
} else if (modo === 'video') {
  const fps = Number(a2 || 30), total = Math.round(dur * fps);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
    '-crf', '17', '-pix_fmt', 'yuv420p', a1], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < total; f++) {
    if (!ff.stdin.write(await foto(f / fps))) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 150 === 0) console.log(`quadro ${f}/${total}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
} else if (modo === 'sons') {
  console.log('SONS=' + JSON.stringify(await page.evaluate(() => window.SONS || [])));
} else { console.log('uso: node render.mjs stills 1,2,3 [pasta] | video saida.mp4 [fps]'); }
if (erros.length) console.log(erros.map(e => '[err] ' + e).join('\n'));
await sair(0);

#!/usr/bin/env node
// Segundos por quadro desta maquina: node testes/tempo.mjs <web> [quadros=20] [modos=padrao,metal,vulkan,d3d11,swiftshader]
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright'), web = path.resolve(process.argv[2] || 'web'), n = Number(process.argv[3] || 20), modos = (process.argv[4] || 'padrao').split(',');
const tipos = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm' };
const srv = http.createServer((q, r) => { const f = path.join(web, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!f.startsWith(web) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': tipos[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); });
await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
for (const m of modos) for (const [nome, escala] of m === 'swiftshader' ? [['final', 1]] : [['rascunho', .5], ['final', 1]]) {
  const nav = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: m === 'swiftshader' ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--enable-gpu', '--ignore-gpu-blocklist', ...(m === 'padrao' ? [] : ['--use-angle=' + m])] });
  try { const pg = await nav.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: escala }); await pg.goto(`http://127.0.0.1:${srv.address().port}/index.html`); await pg.waitForFunction(() => window.CENA3D, null, { timeout: 120000 }); await pg.evaluate(() => window.NEX_ESPERA());
    const quadros = m === 'swiftshader' ? Math.min(3, n) : n, t0 = Date.now(); for (let i = 0; i < quadros; i++) { await pg.evaluate(async t => { window.renderAt(t); await window.NEX_ESPERA(); }, i * window_dur(await pg.evaluate(() => window.DUR), quadros)); await pg.screenshot({ type: 'jpeg', quality: 97 }); }
    console.log(`${m.padEnd(12)} ${nome.padEnd(9)} ${((Date.now() - t0) / 1000 / quadros).toFixed(2)} s/quadro   ${await pg.evaluate(() => window.CENA3D.placa)}`); } catch (e) { console.log(`${m.padEnd(12)} ${nome.padEnd(9)} nao rodou: ${e.message.split('\n')[0]}`); }
  await nav.close();
}
srv.close();
function window_dur(d, q) { return Math.max(0, d - .04) / q; }

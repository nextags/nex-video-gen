// Captura de pagina publica: fotos em alta, textos, cores, fontes, medidas e posicoes, sem aviso de cookies.
// Nao faz login nem clica em nada que aceite termos: avisos sao retirados da pagina antes da foto.
//   node captura.mjs <url> <pasta> [--largura 1440] [--altura 900] [--escala 2] [--celular] [--espera 1500] [--seletor css]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), 'x.js'));
const { chromium, devices } = require('playwright');

const pos = [], op = {};
for (let i = 2; i < process.argv.length; i++) {
  const a = process.argv[i];
  if (a === '--celular') op.celular = true;
  else if (a.startsWith('--')) op[a.slice(2)] = process.argv[++i]; else pos.push(a);
}
const [url, pasta] = pos;
if (!/^https?:\/\//.test(url || '') || !pasta) { console.log('uso: node captura.mjs https://... pasta'); process.exit(1); }
fs.mkdirSync(path.join(pasta, 'imagens'), { recursive: true });

const L = Number(op.largura || 1440), A = Number(op.altura || 900), ESC = Number(op.escala || 2);
const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
try {
  const ctx = await browser.newContext(op.celular ? { ...devices['iPhone 14'], deviceScaleFactor: 3, locale: 'pt-BR' }
    : { viewport: { width: L, height: A }, deviceScaleFactor: ESC, locale: 'pt-BR' });
  const page = await ctx.newPage();
  const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForLoadState('networkidle', { timeout: 12000 }).catch(() => {});
  const status = resp ? resp.status() : 0;
  // rola para carregar o que e preguicoso e volta
  await page.evaluate(async () => {
    for (let y = 0; y < Math.min(document.body.scrollHeight, 16000); y += innerHeight * .8) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); }
    scrollTo(0, 0);
  });
  await page.waitForTimeout(Number(op.espera || 1200));
  const retirados = await page.evaluate(() => {
    let n = 0;
    const sinais = /cookie|consent|lgpd|gdpr|privacidade|privacy/i;
    for (const e of document.querySelectorAll('#onetrust-consent-sdk,#onetrust-banner-sdk,#CybotCookiebotDialog,#shopify-pc__banner,[id*="cookie" i],[class*="cookie" i],[id*="consent" i],[class*="consent" i],[aria-label*="cookie" i]')) {
      if (e === document.body || e === document.documentElement || !e.isConnected) continue;
      const s = getComputedStyle(e);
      if (s.position === 'fixed' || s.position === 'sticky' || e.getAttribute('role') === 'dialog' || /banner|popup|modal|sdk/i.test(e.id + e.className)) { e.remove(); n++; }
    }
    for (const e of document.querySelectorAll('body *')) {
      const s = getComputedStyle(e);
      if ((s.position === 'fixed') && sinais.test(e.innerText || '')) { e.remove(); n++; }
    }
    document.documentElement.style.overflow = ''; document.body.style.overflow = '';
    return n;
  });
  await page.waitForTimeout(250);
  const dados = await page.evaluate(seletor => {
    const rgb = c => { const m = c.match(/[\d.]+/g); if (!m || (m[3] !== undefined && +m[3] < .5)) return null; return '#' + m.slice(0, 3).map(v => (+v | 0).toString(16).padStart(2, '0')).join(''); };
    const fundos = {}, textos = {}, fontes = {}, els = [];
    const raiz = (seletor && document.querySelector(seletor)) || document.body;
    for (const e of [raiz, ...raiz.querySelectorAll('*')]) {
      const r = e.getBoundingClientRect(); if (r.width < 4 || r.height < 4) continue;
      const s = getComputedStyle(e); if (s.visibility === 'hidden' || s.display === 'none' || +s.opacity < .05) continue;
      const bg = rgb(s.backgroundColor); if (bg) fundos[bg] = (fundos[bg] || 0) + r.width * r.height;
      const proprio = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
      const controle = e.matches('a,button,input,select,textarea,summary,[role=button],[role=tab],[role=menuitem],h1,h2,h3,label,th,img');
      if (proprio) { const c = rgb(s.color); if (c) textos[c] = (textos[c] || 0) + proprio.length; const f = s.fontFamily.split(',')[0].replace(/["']/g, ''); fontes[f] = (fontes[f] || 0) + proprio.length; }
      if ((proprio || controle) && els.length < 900) els.push({ tag: e.tagName.toLowerCase(), papel: e.getAttribute('role') || undefined,
        texto: (proprio || e.innerText || e.getAttribute('aria-label') || e.getAttribute('alt') || e.getAttribute('placeholder') || '').replace(/\s+/g, ' ').trim().slice(0, 200),
        x: Math.round(r.left + scrollX), y: Math.round(r.top + scrollY), w: Math.round(r.width), h: Math.round(r.height),
        fonte: parseFloat(s.fontSize), peso: +s.fontWeight, cor: rgb(s.color), fundo: bg, raio: parseFloat(s.borderTopLeftRadius) || 0 });
    }
    const top = o => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 8).map(x => x[0]);
    const imagens = [...raiz.querySelectorAll('img')].filter(i => i.currentSrc && i.naturalWidth >= 240).map(i => {
      const r = i.getBoundingClientRect();
      return { src: i.currentSrc, alt: i.alt || '', legenda: (i.closest('figure')?.innerText || '').trim().slice(0, 300), largura: i.naturalWidth, altura: i.naturalHeight,
        x: Math.round(r.left + scrollX), y: Math.round(r.top + scrollY), w: Math.round(r.width), h: Math.round(r.height) };
    });
    return { titulo: document.title, cabecalhos: [...document.querySelectorAll('h1,h2,h3')].map(h => h.innerText.trim()).filter(Boolean).slice(0, 40),
      cores: { fundos: top(fundos), textos: top(textos) }, fontes: top(fontes), pagina: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight }, elementos: els, imagens };
  }, op.seletor || null);
  await page.screenshot({ path: path.join(pasta, 'tela.png') });
  const altura = Math.min(dados.pagina.h, 9000);
  await page.screenshot({ path: path.join(pasta, 'pagina.png'), fullPage: true, clip: { x: 0, y: 0, width: op.celular ? 390 : L, height: altura } });
  let k = 0;
  for (const img of dados.imagens.slice(0, 30)) {
    try {
      const r = await page.request.get(img.src, { timeout: 15000 });
      const tipo = (r.headers()['content-type'] || '').split(';')[0];
      const ext = { 'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/gif': '.gif', 'image/avif': '.avif', 'image/svg+xml': '.svg' }[tipo];
      if (!r.ok() || !ext) continue;
      img.arquivo = 'imagens/' + String(++k).padStart(2, '0') + ext;
      fs.writeFileSync(path.join(pasta, img.arquivo), await r.body());
    } catch { /* imagem que nao baixa fica so no registro */ }
  }
  const saida = { url: page.url(), pedido: url, status, quando: new Date().toISOString().slice(0, 10), escala: op.celular ? 3 : ESC,
    janela: op.celular ? { w: 390, h: 664 } : { w: L, h: A }, avisos_retirados: retirados, ...dados };
  fs.writeFileSync(path.join(pasta, 'captura.json'), JSON.stringify(saida, null, 1));
  console.log(JSON.stringify({ status, titulo: saida.titulo, url: saida.url, avisos_retirados: retirados, elementos: saida.elementos.length, imagens: k }));
} finally { await browser.close(); }

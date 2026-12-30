// Fotografa um cartao de carrossel escrito em HTML: node foto.mjs <cartao.html> <saida.png> <pasta permitida> <largura> <altura>
// Sem rede: a pagina so le arquivo de dentro da pasta permitida.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const require = createRequire(path.join(process.env.NODE_PATH || process.cwd(), 'x.js'));
const { chromium } = require('playwright');

const [html, saida, pasta, W, H] = process.argv.slice(2);
const RAIZ = fs.realpathSync(pasta) + path.sep;
const fora = [];
let navegador, codigo = 0;
try {
  navegador = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  const contexto = await navegador.newContext({ viewport: { width: +W, height: +H }, offline: true, serviceWorkers: 'block' });
  await contexto.route('**/*', rota => {
    const url = rota.request().url();
    if (url.startsWith('data:')) return rota.continue();
    if (url.startsWith('file:')) {
      try { if (fs.realpathSync(fileURLToPath(url.split(/[?#]/)[0])).startsWith(RAIZ)) return rota.continue(); } catch { /* nao existe */ }
    }
    fora.push(url);
    return rota.abort();
  });
  const pagina = await contexto.newPage();
  const faltou = [];
  pagina.on('requestfailed', r => faltou.push(decodeURIComponent(r.url().split('/').pop())));
  await pagina.goto(pathToFileURL(path.resolve(html)).href, { waitUntil: 'load', timeout: 30000 });
  const problema = await pagina.evaluate(async ([W, H]) => {
    for (const f of document.fonts) { try { await f.load(); } catch { return 'a letra ' + f.family + ' nao carregou'; } }
    await document.fonts.ready;
    await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
    const andar = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let no = andar.nextNode(); no; no = andar.nextNode()) {
      const texto = no.textContent.trim(), pai = no.parentElement;
      if (!texto || ['SCRIPT', 'STYLE'].includes(pai.tagName) || getComputedStyle(pai).visibility === 'hidden') continue;
      const faixa = document.createRange();
      faixa.selectNodeContents(no);
      if ([...faixa.getClientRects()].some(r => r.left < -1 || r.top < -1 || r.right > W + 1 || r.bottom > H + 1))
        return 'o texto "' + texto.slice(0, 60) + '" (<' + pai.tagName.toLowerCase() + '>) sai do cartao de ' + W + 'x' + H;
    }
    return '';
  }, [+W, +H]);
  if (problema) throw new Error(problema);
  const coberto = await pagina.evaluate(() => {              // texto com alguma coisa na frente: pode ser de proposito, entao so avisa
    const achados = [], andar = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let no = andar.nextNode(); no; no = andar.nextNode()) {
      const texto = no.textContent.trim(), pai = no.parentElement;
      if (!texto || ['SCRIPT', 'STYLE'].includes(pai.tagName)) continue;
      const faixa = document.createRange();
      faixa.selectNodeContents(no);
      let pontos = 0, tapados = 0, quem = '';
      for (const r of faixa.getClientRects()) for (let x = 1; x < 12; x++) for (const y of [0.35, 0.65]) {
        const e = document.elementFromPoint(r.left + r.width * x / 12, r.top + r.height * y);
        pontos++;
        if (e && !e.contains(pai) && !pai.contains(e)) { tapados++; quem = e.className || e.tagName.toLowerCase(); }
      }
      if (pontos && tapados / pontos > 0.15) achados.push('"' + texto.slice(0, 40) + '" (atras de ' + quem + ')');
    }
    return achados.slice(0, 3).join('; ');
  });
  if (coberto) console.log('[aviso] ha algo na frente do texto ' + coberto + ': confira se ainda se le');
  if (fora.length || faltou.length) throw new Error('arquivo que o cartao pede e nao pode ser lido (fora da pasta, na internet ou inexistente): ' + [...new Set([...fora, ...faltou])].slice(0, 3).join(', '));
  await pagina.screenshot({ path: saida, type: 'png' });
  await pagina.addStyleTag({ content: '*{text-transform:none!important}' });          // o texto como foi escrito, para comparar com o aprovado
  console.log('[texto] ' + JSON.stringify(await pagina.evaluate(() => document.body.innerText)));
} catch (e) { console.log('[err] ' + e.message.split('\n')[0]); codigo = 1; }
if (navegador) await navegador.close();
process.exit(codigo);

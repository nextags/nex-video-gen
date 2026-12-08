// Formato dialogo-3d: uma pessoa conversa com uma IA num cenario 3D low-poly com neon.
// O filme inteiro sai do roteiro (window.ROTEIRO): cada bloco e um plano. Campos do bloco:
//   quem: "voce" | "ia"            camera: close | medio | aberto | painel
//   emocao: neutro | feliz | surpreso | desconfiado | pensando | bravo
//   destaque: ["palavra", ...]     selos: ["texto", ...]     painel: {titulo, tipo, itens}     capitulo: indice
// No topo do roteiro: personagens {voce:{...}, ia:{...}}, capitulos [...], chip "texto", no_ar true/false.
// Tudo e funcao do tempo: nada de relogio, nada de Math.random sem semente.
import * as THREE from './vendor/three.module.js';

const R = window.ROTEIRO || { blocos: [], duracao: 4 };
const W = window.WORDS || [];
const B = R.blocos.map((b, i) => Object.assign({ quem: i % 2 ? 'ia' : 'voce' }, b));
const FIM = (R.duracao || 4) + 0.7;
B.forEach((b, i) => { b.t0 = i === 0 ? 0 : Math.max(0, b.inicio - 0.1); });
B.forEach((b, i) => { b.t1 = i + 1 < B.length ? B[i + 1].t0 : FIM; });
const P = Object.assign({ voce: {}, ia: {} }, R.personagens || {});
const PV = Object.assign({ nome: 'VOCÊ', pele: '#e9b08f', cabelo: '#2a1722', cabelo_estilo: 'cacheado', roupa: '#1fa58c' }, P.voce);
const PI = Object.assign({ nome: 'IA', cor: '#7a5cff', olhos: '#7df9ff' }, P.ia);
const norm = s => String(s).normalize('NFKD').replace(/[^\w]/g, '').toLowerCase();
const suave = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
const sai = x => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
const mix = (a, b, k) => a + (b - a) * k;
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

// ---------------------------------------------------------------- cena 3D
const canvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setSize(1080, 1920, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.92;
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#0d020d');
const cam = new THREE.PerspectiveCamera(30, 1080 / 1920, 0.1, 100);
const css = getComputedStyle(document.documentElement);
const NEON1 = (R.tema && R.tema.neon1) || css.getPropertyValue('--neon1').trim() || '#ff2fa0';
const NEON2 = (R.tema && R.tema.neon2) || css.getPropertyValue('--neon2').trim() || '#27f5c8';

function textura(w, h, pinta) { const c = document.createElement('canvas'); c.width = w; c.height = h; pinta(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
const mat = (cor, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: cor, roughness: 0.75, metalness: 0.02, flatShading: true }, o));
const liso = (cor, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: cor, roughness: 0.6 }, o));
const luz = cor => new THREE.MeshBasicMaterial({ color: cor });
const malha = (g, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); return o; };

function cenario(x0, comSol) {
  const g = new THREE.Group(); g.position.x = x0;
  // fundo desfocado: bolhas de luz (faz o papel da profundidade de campo)
  const r = rng(comSol ? 77 : 11);
  const fundo = textura(512, 1024, (c, w, h) => {
    const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#1a0626'); gr.addColorStop(0.6, '#2a0a3a'); gr.addColorStop(1, '#0d020d'); c.fillStyle = gr; c.fillRect(0, 0, w, h);
    c.filter = 'blur(9px)';
    for (let i = 0; i < 150; i++) { c.globalAlpha = 0.25 + r() * 0.5; c.fillStyle = [NEON1, '#b44dff', '#7a3cff', NEON2, '#ff7ad1'][Math.floor(r() * 5)]; const s = 8 + r() * 26; c.beginPath(); c.arc(r() * w, r() * h * 0.62, s, 0, 7); c.fill(); }
  });
  g.add(malha(new THREE.PlaneGeometry(26, 46), new THREE.MeshBasicMaterial({ map: fundo }), 0, 4, -11));
  g.add(malha(new THREE.BoxGeometry(22, 0.1, 0.1), luz(NEON1), 0, -0.9, -4.5));
  g.add(malha(new THREE.BoxGeometry(22, 0.16, 0.1), luz(NEON2), 0, 0.35, -6));
  g.add(malha(new THREE.BoxGeometry(22, 0.05, 0.1), luz('#ff8ad8'), 0, -1.25, -3.2));
  const chao = malha(new THREE.PlaneGeometry(30, 30), new THREE.MeshStandardMaterial({ color: '#12061a', roughness: 0.35, metalness: 0.4 }), 0, -1.42, 0); chao.rotation.x = -Math.PI / 2; g.add(chao);
  if (comSol) {
    const sol = textura(512, 512, (c, w, h) => { const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#ffe9a8'); gr.addColorStop(0.55, '#ffb347'); gr.addColorStop(1, NEON1); c.fillStyle = gr; c.beginPath(); c.arc(w / 2, h / 2, w / 2 - 4, 0, 7); c.fill(); c.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 6; i++) c.fillRect(0, h * 0.58 + i * 34, w, 6 + i * 3); });
    g.add(malha(new THREE.PlaneGeometry(3.4, 3.4), new THREE.MeshBasicMaterial({ map: sol, transparent: true }), 0, 0.75, -7));
  } else {
    const tela = textura(512, 300, (c, w, h) => { c.fillStyle = '#16061f'; c.fillRect(0, 0, w, h); const gr = c.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#3a0d4f'); gr.addColorStop(1, '#16061f'); c.fillStyle = gr; c.fillRect(0, 0, w, h * 0.55); c.strokeStyle = NEON1; c.lineWidth = 2; for (let i = -12; i <= 12; i++) { c.beginPath(); c.moveTo(w / 2 + i * 8, h * 0.55); c.lineTo(w / 2 + i * 60, h); c.stroke(); } for (let i = 0; i < 7; i++) { const y = h * 0.55 + Math.pow(i / 7, 1.8) * h * 0.45; c.beginPath(); c.moveTo(0, y); c.lineTo(w, y); c.stroke(); } c.fillStyle = '#ffb347'; for (let i = 0; i < 16; i++) c.fillRect(120 + i * 18, h * 0.55 - 14 - ((i * 37) % 46), 12, 14 + ((i * 37) % 46)); });
    const m = malha(new THREE.PlaneGeometry(3.6, 2.1), new THREE.MeshBasicMaterial({ map: tela }), 0.2, 1.75, -3.6); g.add(m);
    g.add(malha(new THREE.BoxGeometry(3.8, 2.3, 0.08), mat('#2a1038'), 0.2, 1.75, -3.7));
    const mesa = malha(new THREE.BoxGeometry(5, 0.14, 1.6), mat('#1c0b26'), 0, -1.15, 0.6); g.add(mesa);
  }
  scene.add(g); return g;
}
cenario(0, false); cenario(40, true);
scene.add(new THREE.AmbientLight('#b9a6d6', 0.62));
const chave = new THREE.DirectionalLight('#fff1e0', 1.25); chave.position.set(2.5, 3, 6); scene.add(chave);
for (const x0 of [0, 40]) {
  const a = new THREE.PointLight(NEON1, 30, 14); a.position.set(x0 - 3, 1.5, -2); scene.add(a);
  const b = new THREE.PointLight(NEON2, 26, 14); b.position.set(x0 + 3, 1.8, -2); scene.add(b);
  const c = new THREE.DirectionalLight('#fff1e0', 0.75); c.position.set(x0 + 2, 3, 6); c.target.position.set(x0, 0, 0); scene.add(c); scene.add(c.target);
}

// ---------------------------------------------------------------- personagens
function humano(c) {
  const g = new THREE.Group(), cab = new THREE.Group(); g.add(cab);
  const roupa = mat(c.roupa);
  g.add(malha(new THREE.CylinderGeometry(0.66, 0.84, 1.0, 7), roupa, 0, -1.12, 0));
  const omb = malha(new THREE.IcosahedronGeometry(0.82, 0), roupa, 0, -0.74, 0); omb.scale.set(1.2, 0.5, 0.82); g.add(omb);
  g.add(malha(new THREE.CylinderGeometry(0.36, 0.44, 0.2, 8), mat(new THREE.Color(c.roupa).multiplyScalar(0.8)), 0, -0.47, 0.02));
  const pele = liso(c.pele, { roughness: 0.55 });
  const cabeca = malha(new THREE.SphereGeometry(0.62, 40, 28), pele, 0, 0.15, 0); cabeca.scale.set(1.05, 0.97, 0.98); cab.add(cabeca);
  const olhos = [], sobr = [];
  for (const s of [-1, 1]) {
    const o = new THREE.Group(); o.position.set(s * 0.245, 0.2, 0.545);
    o.add(malha(new THREE.SphereGeometry(0.092, 20, 16), liso('#0b0b10', { roughness: 0.12 })));
    o.add(malha(new THREE.SphereGeometry(0.034, 10, 8), luz('#ffffff'), 0.03, 0.038, 0.076));
    o.add(malha(new THREE.SphereGeometry(0.016, 8, 6), luz('#ffffff'), -0.026, -0.03, 0.084));
    cab.add(o); olhos.push(o);
    const b = malha(new THREE.BoxGeometry(0.19, 0.042, 0.04), luz('#1a0f14'), s * 0.245, 0.41, 0.565); cab.add(b); sobr.push(b);
  }
  cab.add(malha(new THREE.SphereGeometry(0.032, 10, 8), liso(new THREE.Color(c.pele).multiplyScalar(0.72)), 0, 0.07, 0.635));
  const boca = new THREE.Group(); boca.position.set(0, -0.1, 0.6); cab.add(boca);
  const linha = malha(new THREE.BoxGeometry(0.13, 0.026, 0.02), luz('#3a0d14')); boca.add(linha);
  const aberta = malha(new THREE.SphereGeometry(0.075, 16, 10), luz('#3a0d14')); aberta.scale.set(1, 0.6, 0.25); boca.add(aberta);
  const sorriso = malha(new THREE.TorusGeometry(0.09, 0.018, 6, 14, Math.PI), luz('#3a0d14')); sorriso.rotation.z = Math.PI; sorriso.position.y = 0.06; boca.add(sorriso);
  const fio = mat(c.cabelo, { roughness: 0.38, metalness: 0 });
  const r = rng(5);
  if (c.cabelo_estilo === 'cacheado') {
    for (let i = 0; i < 84; i++) {
      const a = r() * Math.PI * 2, e = 0.02 + r() * 1.45, rr = 0.68;
      let x = rr * Math.cos(a) * Math.cos(e) * 1.06, y = 0.17 + rr * Math.sin(e), z = rr * Math.sin(a) * Math.cos(e) * 0.96 - 0.03;
      if (z > 0.3 && y < 0.62) { y = 0.62 + r() * 0.14; z = 0.3 + r() * 0.22; }          // nada de cacho em cima do rosto: vira franja
      const m = malha(new THREE.IcosahedronGeometry(0.17 + r() * 0.12, 0), fio, x, y, z); m.rotation.set(r() * 3, r() * 3, r() * 3); cab.add(m);
    }
  } else if (c.cabelo_estilo !== 'careca') {
    const capa = malha(new THREE.SphereGeometry(0.66, 10, 7, 0, Math.PI * 2, 0, Math.PI * 0.52), fio, 0, 0.19, -0.03); capa.scale.set(1.06, 1.02, 1.04); cab.add(capa);
    if (c.cabelo_estilo === 'liso') { const fr = malha(new THREE.BoxGeometry(0.9, 0.2, 0.2), fio, 0, 0.6, 0.48); fr.rotation.x = 0.5; cab.add(fr); for (const s of [-1, 1]) cab.add(malha(new THREE.BoxGeometry(0.16, 0.7, 0.5), fio, s * 0.62, 0.0, -0.05)); }
    if (c.cabelo_estilo === 'coque') cab.add(malha(new THREE.IcosahedronGeometry(0.26, 0), fio, 0, 0.92, -0.15));
    if (c.cabelo_estilo === 'bone') { const aba = malha(new THREE.CylinderGeometry(0.5, 0.5, 0.05, 12, 1, false, -Math.PI / 2, Math.PI), mat(c.cabelo), 0, 0.5, 0.42); aba.rotation.x = 0.12; cab.add(aba); }
  }
  return { g, cab, olhos, sobr, linha, aberta, sorriso, tipo: 'humano' };
}

function robo(c) {                      // desenho proprio: um orbe facetado com visor, olhos de luz e um anel
  const g = new THREE.Group(), cab = new THREE.Group(); g.add(cab);
  cab.add(malha(new THREE.IcosahedronGeometry(0.62, 1), mat(c.cor, { roughness: 0.5, metalness: 0.1 })));
  const visor = malha(new THREE.SphereGeometry(0.5, 28, 18), liso('#120a1c', { roughness: 0.15, metalness: 0.3 }), 0, 0.03, 0.2); visor.scale.set(1.0, 0.46, 0.92); cab.add(visor);
  const olhos = [];
  for (const s of [-1, 1]) { const o = malha(new THREE.SphereGeometry(0.075, 14, 10), luz(c.olhos), s * 0.18, 0.04, 0.655); o.scale.set(1, 1.5, 0.35); cab.add(o); olhos.push(o); }
  for (const s of [-1, 1]) cab.add(malha(new THREE.OctahedronGeometry(0.13, 0), mat(new THREE.Color(c.cor).multiplyScalar(0.7)), s * 0.72, 0, 0));
  const anel = malha(new THREE.TorusGeometry(0.9, 0.022, 8, 56), luz(c.olhos)); g.add(anel);
  const brilho = malha(new THREE.CircleGeometry(0.55, 24), new THREE.MeshBasicMaterial({ color: c.cor, transparent: true, opacity: 0.16 }), 0, -1.38, 0); brilho.rotation.x = -Math.PI / 2; g.add(brilho);
  return { g, cab, olhos, anel, brilho, tipo: 'robo' };
}
const voce = humano(PV); scene.add(voce.g);
const amigo = robo(PI); amigo.g.position.set(-1.25, -0.6, 0.9); amigo.g.scale.setScalar(0.42); scene.add(amigo.g);   // o robo pequeno na mesa
const ia = robo(PI); ia.g.position.set(40, 0, 0); scene.add(ia.g);                                                    // o robo no plano dele

const EMO = {            // inclinacao das sobrancelhas (interna para baixo = +), altura, olho, boca, cabeca
  neutro: { s: 0, sy: 0, olho: 1, boca: 'linha', tilt: 0, nod: 0 },
  feliz: { s: -0.1, sy: 0.03, olho: 1, boca: 'sorriso', tilt: 0.05, nod: 0.03 },
  surpreso: { s: -0.18, sy: 0.09, olho: 1.22, boca: 'aberta', tilt: 0, nod: -0.05 },
  desconfiado: { s: 0.3, sy: -0.03, olho: 0.82, boca: 'linha', tilt: -0.1, nod: 0.02, assim: 0.25 },
  pensando: { s: -0.12, sy: 0.05, olho: 0.92, boca: 'linha', tilt: 0.12, nod: 0.06, assim: -0.2 },
  bravo: { s: 0.45, sy: -0.05, olho: 0.9, boca: 'linha', tilt: 0, nod: 0.05 },
};
const emoDe = b => EMO[b && b.emocao] || EMO.neutro;
function blocoEm(t) { for (let i = 0; i < B.length; i++) if (t < B[i].t1) return i; return B.length - 1; }
function falando(t, quem) { for (const w of W) if (t >= w.s - 0.02 && t <= w.e + 0.04) return B[w.line] && B[w.line].quem === quem; return false; }
function emocao(t, quem) {              // mistura a emocao do bloco anterior com a do atual nos primeiros 0,25 s
  const i = blocoEm(t), b = B[i]; if (!b) return EMO.neutro;
  const de = q => { const e = emoDe(q); return (q && q.quem === quem) || !q ? e : (e === EMO.surpreso || e === EMO.feliz ? e : EMO.neutro); };
  const a = de(B[i - 1]), z = de(b), k = suave((t - b.t0) / 0.25), o = {};
  for (const key of ['s', 'sy', 'olho', 'tilt', 'nod']) o[key] = mix(a[key] || 0, z[key] || 0, k);
  o.assim = mix(a.assim || 0, z.assim || 0, k); o.boca = k > 0.5 ? z.boca : a.boca; return o;
}
function animaHumano(h, t) {
  const e = emocao(t, 'voce'), fala = falando(t, 'voce');
  const pisca = ((t + 0.7) % 3.3) < 0.11 ? 0.12 : 1;
  h.olhos.forEach(o => o.scale.set(e.olho, e.olho * pisca, 1));
  h.sobr.forEach((b, k) => { const s = k ? 1 : -1; b.rotation.z = -s * (e.s + (k ? e.assim : -e.assim) * 0.6); b.position.y = 0.41 + e.sy + (k ? e.assim : -e.assim) * 0.05; });
  const ab = fala ? 0.35 + 0.65 * Math.abs(Math.sin(t * 19)) : (e.boca === 'aberta' ? 0.8 : 0);
  h.aberta.visible = ab > 0.01; h.aberta.scale.set(0.85 + ab * 0.25, 0.18 + ab * 0.6, 0.25);
  h.sorriso.visible = !h.aberta.visible && e.boca === 'sorriso'; h.linha.visible = !h.aberta.visible && !h.sorriso.visible;
  h.cab.rotation.z = e.tilt + 0.02 * Math.sin(t * 1.3); h.cab.rotation.x = e.nod + (fala ? 0.03 * Math.sin(t * 7) : 0); h.cab.rotation.y = 0.05 * Math.sin(t * 0.9);
  h.g.scale.y = 1 + 0.008 * Math.sin(t * 2.2);
}
function animaRobo(r, t, y0, esc) {
  const e = emocao(t, 'ia'), fala = falando(t, 'ia');
  const pisca = ((t + 1.9) % 4.1) < 0.1 ? 0.1 : 1;
  const feliz = e.boca === 'sorriso' ? 0.5 : 1;
  r.olhos.forEach((o, k) => o.scale.set(1 * e.olho, 1.5 * e.olho * pisca * feliz * (fala ? 0.85 + 0.25 * Math.abs(Math.sin(t * 16)) : 1), 0.35));
  r.olhos.forEach((o, k) => { o.position.y = 0.04 + e.sy * 0.8; o.position.x = (k ? 1 : -1) * 0.18 + e.assim * 0.08; });
  r.g.position.y = y0 + 0.07 * esc * Math.sin(t * 2.1);
  r.cab.rotation.z = e.tilt * 1.4 + 0.04 * Math.sin(t * 1.1); r.cab.rotation.x = e.nod; r.cab.rotation.y = 0.12 * Math.sin(t * 0.8);
  r.anel.rotation.set(1.25 + 0.15 * Math.sin(t * 0.9), t * (fala ? 2.6 : 1.1), 0.2);
  r.cab.scale.setScalar(1 + (fala ? 0.025 * Math.sin(t * 16) : 0));
}

// ---------------------------------------------------------------- camera
const CAMS = {
  voce: { close: [[0.25, 0.45, 6.5], [0, 0.42, 0]], medio: [[0.55, 0.6, 8.6], [0, 0.2, 0]], aberto: [[0, 0.8, 9.6], [-0.3, -0.25, 0]], painel: [[0, 0.2, 11.5], [0, 0.72, 0]] },
  ia: { close: [[40.15, 0.12, 4.2], [40, 0.0, 0]], medio: [[40.4, 0.3, 6.2], [40, -0.1, 0]], aberto: [[0, 0.8, 9.6], [-0.3, -0.25, 0]], painel: [[40, 0.2, 11.5], [40, 0.72, 0]] },
};
function planoDe(b, i) { if (b.camera && CAMS.voce[b.camera]) return b.camera; if (b.painel) return 'painel'; if (i === 0) return 'close'; const n = String(b.fala || '').split(/\s+/).length; return n <= 4 ? 'close' : (i % 3 === 1 ? 'medio' : 'close'); }
B.forEach((b, i) => { b.plano_cam = planoDe(b, i); });
function camera(t) {
  const i = blocoEm(t), b = B[i]; if (!b) return;
  const [p, a] = (CAMS[b.quem] || CAMS.voce)[b.plano_cam], k = (t - b.t0) / Math.max(b.t1 - b.t0, 0.1);
  const dir = new THREE.Vector3(a[0] - p[0], a[1] - p[1], a[2] - p[2]).normalize();
  const emp = 0.06 * p[2] * suave(k) * (i % 2 ? 1 : 0.7);                   // empurrao lento: nada fica parado
  const lado = (i % 2 ? 1 : -1) * 0.1 * (k - 0.5);
  cam.position.set(p[0] + dir.x * emp + lado + 0.012 * Math.sin(t * 1.7), p[1] + dir.y * emp + 0.01 * Math.sin(t * 2.3), p[2] + dir.z * emp);
  cam.fov = 30 + 2.6 * (1 - sai((t - b.t0) / 0.2)) * (i ? 1 : 0);          // soco de zoom no corte
  cam.updateProjectionMatrix(); cam.lookAt(a[0], a[1], a[2]);
}

// ---------------------------------------------------------------- sobreposicoes (HTML)
const hud = document.getElementById('hud'), leg = document.getElementById('legenda');
const el = (tag, cls, html, pai) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; (pai || hud).appendChild(e); return e; };
const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const tl = gsap.timeline({ paused: true });
const SONS = [];
const quandoNoBloco = (b, texto, padrao) => { const alvo = norm(String(texto).split(/\s+/)[0] || ''); for (const w of W) if (B[w.line] === b && norm(w.w) === alvo && alvo.length > 2) return Math.max(b.t0, w.s - 0.08); return padrao; };

function painel(b) {
  const d = b.painel, p = el('div', 'painel'); p.dataset.n = b.n;
  el('div', 'barra', `<span><i></i>${esc(d.rotulo || R.titulo || '')}</span><span>${esc(d.canto || '')}</span>`, p);
  if (d.titulo) el('h2', null, esc(d.titulo), p);
  const itens = d.itens || [], dur = b.t1 - b.t0, quando = (it, k) => quandoNoBloco(b, typeof it === 'object' ? (it.rotulo || it.texto || '') : it, b.t0 + 0.35 + (dur - 0.9) * k / Math.max(itens.length, 1));
  let filhos = [];
  if (d.tipo === 'cartoes') { const g = el('div', 'grade', null, p); filhos = itens.map(it => { const [v, tx] = String(it).includes('|') ? String(it).split('|') : ['', it]; return el('div', 'cartao', (v ? `<em>${esc(v)}</em>` : '') + esc(tx), g); }); }
  else if (d.tipo === 'fluxo') { const g = el('div', 'fluxo', null, p); itens.forEach((it, k) => { if (k) filhos.push(el('s', null, '→', g)); filhos.push(el('div', k === itens.length - 1 ? 'fim' : null, esc(it), g)); }); }
  else if (d.tipo === 'numero') { filhos = [el('div', 'numero', esc(d.valor), p), el('p', null, esc(d.texto || ''), p)]; }
  else if (d.tipo === 'barras') { const g = el('div', 'barras', null, p), mx = Math.max(...itens.map(it => +it.valor || 0), 1); filhos = itens.map(it => { const c = el('div', null, `<u>${esc(it.mostra != null ? it.mostra : it.valor)}</u><span>${esc(it.rotulo || '')}</span>`, g); c.style.height = (12 + 88 * (+it.valor || 0) / mx) + '%'; return c; }); }
  else filhos = itens.map((it, k) => el('div', 'linha', `<b>${k + 1}</b><span>${esc(it)}</span>`, p));
  tl.fromTo(p, { autoAlpha: 0, y: 70, scale: 0.94 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.42, ease: 'back.out(1.5)' }, b.t0 + 0.02);
  tl.to(p, { autoAlpha: 0, y: -40, duration: 0.16, ease: 'power2.in' }, b.t1 - 0.16);
  filhos.forEach((f, k) => {
    const t = d.tipo === 'fluxo' ? b.t0 + 0.4 + k * 0.22 : quando(itens[k] != null ? itens[k] : '', k);
    if (d.tipo === 'barras') tl.fromTo(f, { scaleY: 0 }, { scaleY: 1, duration: 0.5, ease: 'power3.out' }, t);
    else tl.fromTo(f, { autoAlpha: 0, y: 26, scale: 0.92 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.3, ease: 'back.out(1.8)' }, t);
    if (f.tagName !== 'S') SONS.push({ t: +t.toFixed(2), som: 'clique', ganho: 0.4, pan: (k % 2 ? 0.3 : -0.3) });
  });
}
function selos(b) {
  (b.selos || []).slice(0, 3).forEach((txt, k) => {
    const s = el('div', 'selo s' + (k + 1), esc(txt));
    const esq = k % 2 === 0; s.style.cssText += `${esq ? 'left' : 'right'}:${60 + k * 14}px; top:${470 + k * 150}px;`;
    const t = quandoNoBloco(b, txt, b.t0 + 0.5 + k * 0.5), rot = (esq ? -1 : 1) * (5 + k * 2);
    tl.fromTo(s, { autoAlpha: 0, scale: 0.3, rotate: rot * 3, x: esq ? -80 : 80 }, { autoAlpha: 1, scale: 1, rotate: rot, x: 0, duration: 0.36, ease: 'back.out(2.2)' }, t);
    tl.to(s, { y: -10, duration: 1.1, ease: 'sine.inOut', yoyo: true, repeat: Math.ceil((b.t1 - t) / 1.1) }, t + 0.36);
    tl.to(s, { autoAlpha: 0, scale: 0.8, duration: 0.14 }, b.t1 - 0.14);
    SONS.push({ t: +t.toFixed(2), som: 'pop', ganho: 0.5, pan: esq ? -0.4 : 0.4 });
  });
}
const clarao = el('div', 'clarao');
let barra = null;
if ((R.capitulos || []).length) { barra = el('div', 'capitulos', R.capitulos.map(c => `<span>${esc(c)}</span>`).join('') + (R.chip ? `<div class="chip"><b>${esc(R.chip)}</b></div>` : '')); tl.fromTo(barra, { autoAlpha: 0, y: 40 }, { autoAlpha: 1, y: 0, duration: 0.4, ease: 'power3.out' }, 0.6); }
B.forEach((b, i) => {
  if (b.painel) painel(b);
  selos(b);
  if (i) { tl.fromTo(clarao, { opacity: 0.22 }, { opacity: 0, duration: 0.14, ease: 'power1.out' }, b.t0); SONS.push({ t: +Math.max(0, b.t0 - 0.1).toFixed(2), som: B[i - 1].quem === b.quem ? 'swish' : 'whoosh', ganho: 0.32 }); }
  if (b.quem === 'ia' && (!i || B[i - 1].quem !== 'ia')) SONS.push({ t: +(b.inicio).toFixed(2), som: 'bolha', ganho: 0.35 });
  if (b.emocao === 'surpreso') SONS.push({ t: +(b.t0 + 0.12).toFixed(2), som: 'baque', ganho: 0.4 });
  if (b.parte === 'cta' && (!i || B[i - 1].parte !== 'cta')) SONS.push({ t: +(b.t0 + 0.25).toFixed(2), som: 'sucesso', ganho: 0.45 });
});
if (R.no_ar) { const n = el('div', 'noar', 'NO AR'); tl.fromTo(n, { autoAlpha: 0.55 }, { autoAlpha: 1, duration: 0.7, yoyo: true, repeat: Math.ceil(FIM / 0.7) }, 0); }
window.SONS = SONS.sort((a, b) => a.t - b.t);

// legenda: a frase do trecho aparece palavra por palavra; a palavra-chave em amarelo
const TRECHOS = [];
B.forEach((b, i) => { const ws = W.filter(w => w.line === i); let cur = null, n = 0; ws.forEach(w => { if (!cur || n + w.w.length > 44 || /[.!?…]$/.test(cur[cur.length - 1].w)) { cur = []; n = 0; TRECHOS.push({ b, ws: cur }); } cur.push(w); n += w.w.length + 1; }); });
TRECHOS.forEach((tr, k) => { tr.ini = tr.ws[0].s - 0.12; const prox = TRECHOS[k + 1]; tr.fim = prox && prox.b === tr.b ? prox.ws[0].s - 0.12 : Math.min(tr.b.t1, tr.ws[tr.ws.length - 1].e + 0.9); });
let trechoAtual = null;
function legenda(t) {
  if (!leg.firstChild) trechoAtual = null;
  const tr = TRECHOS.find(x => t >= x.ini && t < x.fim) || null;
  if (tr !== trechoAtual) {
    trechoAtual = tr;
    if (!tr || tr.b.painel && tr.b.plano_cam === 'painel' && false) { leg.innerHTML = ''; }
    else { const chaves = (tr.b.destaque || []).map(norm); leg.innerHTML = `<span class="quem ${tr.b.quem === 'ia' ? 'ia' : 'voce'}">${esc(tr.b.quem === 'ia' ? PI.nome : PV.nome)}</span><span class="frase">${tr.ws.map(w => `<span class="${chaves.includes(norm(w.w)) ? 'chave' : ''}">${esc(w.w)}</span>`).join(' ')}</span>`; }
  }
  if (!tr) { leg.innerHTML = ''; trechoAtual = null; return; }
  const pn = tr.b.plano_cam === 'painel' && document.querySelector('.painel[data-n="' + tr.b.n + '"]');
  leg.style.top = (pn ? pn.offsetTop + pn.offsetHeight + 34 : 238) + 'px';
  const spans = leg.querySelectorAll('.frase span');
  tr.ws.forEach((w, k) => spans[k] && spans[k].classList.toggle('dita', t >= w.s - 0.06));
}

// ---------------------------------------------------------------- quadro
NEX.opcoes({ legenda: false });
NEX.cena('filme', 0, FIM, () => {});
NEX.pronto();
const base = window.renderAt;
window.DUR = FIM;
window.renderAt = t => {
  base(t);
  const b = B[blocoEm(t)];
  animaHumano(voce, t); animaRobo(amigo, t, -0.6, 0.42); animaRobo(ia, t, 0, 1);
  amigo.g.visible = !!b && (b.plano_cam === 'medio' || b.plano_cam === 'aberto') && b.quem === 'voce' || (!!b && b.plano_cam === 'aberto');
  camera(t); tl.time(t, false); legenda(t);
  if (barra) barra.querySelectorAll('span').forEach((s, k) => s.classList.toggle('ativo', !!b && (b.capitulo || 0) === k));
  renderer.render(scene, cam);
};
window.renderAt(0);

// palco-pessoa: base da biblioteca. Desenho das artes (canvas), materiais e o renderizador 3D.
// Tudo e funcao do estado recebido: nada de relogio nem acaso sem semente.
(() => {
  const T = window.THREE;
  const PP = window.PP = {};
  const clamp = PP.clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  PP.lerp = (a, b, k) => a + (b - a) * k;
  PP.E = {
    linear: k => k,
    sai: k => 1 - Math.pow(1 - k, 3),
    entra: k => k * k * k,
    vai: k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2,
    mola: k => k >= 1 ? 1 : 1 - Math.exp(-7 * k) * Math.cos(9.5 * k) * (1 - k),
    volta: k => 1 + 2.4 * Math.pow(k - 1, 3) + 1.4 * Math.pow(k - 1, 2)
  };
  PP.p = (t, t0, d = .4, e = PP.E.sai) => (t <= t0 ? 0 : t >= t0 + d ? 1 : e((t - t0) / d));
  PP.sorte = (s = 7) => () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
  PP.tema = (estilo, nome) => {
    const t = estilo.temas[nome];
    if (!t) throw new Error(`tema "${nome}" nao existe no estilo.json`);
    return t;
  };

  // ---------------------------------------------------------------- arte em canvas
  PP.tela2d = (w, h) => { const c = document.createElement('canvas'); c.width = Math.round(w); c.height = Math.round(h); return c; };
  PP.arredondado = (g, x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, Math.max(0, Math.min(r, w / 2, h / 2))); };
  PP.grad = (g, x0, y0, x1, y1, cores) => {
    const l = g.createLinearGradient(x0, y0, x1, y1);
    cores.forEach((c, i) => l.addColorStop(i / Math.max(1, cores.length - 1), c));
    return l;
  };
  // texto quebrado em linhas; devolve a altura usada
  PP.texto = (g, txt, x, y, { tam = 48, peso = 800, familia = 'PPTitulo', cor = '#000', largura = 1e4, alinha = 'left', linha = 1.08, espaco = -0.01 } = {}) => {
    g.font = `${peso} ${tam}px ${familia}`;
    g.letterSpacing = `${espaco * tam}px`;
    g.fillStyle = cor; g.textAlign = alinha; g.textBaseline = 'alphabetic';
    const linhas = [];
    for (const par of String(txt).split('\n')) {
      let atual = '';
      for (const pal of par.split(' ')) {
        const teste = atual ? atual + ' ' + pal : pal;
        if (atual && g.measureText(teste).width > largura) { linhas.push(atual); atual = pal; } else atual = teste;
      }
      linhas.push(atual);
    }
    linhas.forEach((l, i) => g.fillText(l, x, y + i * tam * linha));
    g.letterSpacing = '0px';
    return linhas.length * tam * linha;
  };
  // glifos proprios, num quadrado de lado s centrado em (x,y)
  PP.glifo = (g, nome, x, y, s, cor = '#fff', fundo = null) => {
    g.save(); g.translate(x, y); g.scale(s / 100, s / 100);
    g.fillStyle = cor; g.strokeStyle = cor; g.lineWidth = 9; g.lineCap = 'round'; g.lineJoin = 'round';
    const rr = (a, b, c, d, r) => { PP.arredondado(g, a, b, c, d, r); };
    const vaz = fundo || 'rgba(0,0,0,.28)';
    const bola = (a, b, r) => { g.beginPath(); g.arc(a, b, r, 0, 7); g.fill(); };
    const poli = pts => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); g.fill(); };
    switch (nome) {
      case 'chat': rr(-46, -38, 92, 66, 28); g.fill(); poli([[-28, 20], [-36, 46], [-4, 26]]); g.fillStyle = vaz; bola(-20, -5, 7); bola(0, -5, 7); bola(20, -5, 7); break;
      case 'megafone': poli([[-40, -12], [24, -40], [24, 36], [-40, 12]]); rr(-48, -14, 16, 28, 7); g.fill(); rr(-30, 8, 16, 36, 7); g.fill(); g.beginPath(); g.arc(28, -2, 18, -1, 1); g.stroke(); break;
      case 'calendario': rr(-42, -36, 84, 80, 16); g.fill(); g.fillStyle = vaz; g.fillRect(-42, -16, 84, 7); for (let i = 0; i < 6; i++) bola(-22 + (i % 3) * 22, 6 + Math.floor(i / 3) * 21, 7); g.fillStyle = cor; rr(-28, -48, 11, 22, 5); g.fill(); rr(17, -48, 11, 22, 5); g.fill(); break;
      case 'camera': rr(-46, -28, 92, 66, 16); g.fill(); rr(-22, -42, 44, 22, 8); g.fill(); g.fillStyle = vaz; bola(0, 6, 22); g.fillStyle = cor; bola(0, 6, 12); break;
      case 'raio': poli([[10, -50], [-30, 8], [-4, 8], [-12, 50], [30, -10], [4, -10]]); break;
      case 'doc': poli([[-32, -46], [12, -46], [34, -24], [34, 46], [-32, 46]]); g.fillStyle = vaz; poli([[12, -46], [12, -24], [34, -24]]); for (let i = 0; i < 4; i++) g.fillRect(-20, -12 + i * 14, i === 3 ? 26 : 42, 6); break;
      case 'envelope': rr(-46, -30, 92, 62, 12); g.fill(); g.strokeStyle = vaz; g.beginPath(); g.moveTo(-40, -24); g.lineTo(0, 8); g.lineTo(40, -24); g.stroke(); break;
      case 'usuario': bola(0, -20, 22); g.beginPath(); g.arc(0, 46, 40, Math.PI, 0); g.closePath(); g.fill(); break;
      case 'check': g.lineWidth = 17; g.beginPath(); g.moveTo(-30, 2); g.lineTo(-8, 24); g.lineTo(32, -22); g.stroke(); break;
      case 'mais': rr(-7, -34, 14, 68, 7); g.fill(); rr(-34, -7, 68, 14, 7); g.fill(); break;
      case 'cadeado': g.lineWidth = 11; g.beginPath(); g.arc(0, -14, 21, Math.PI, 0); g.lineTo(21, 4); g.moveTo(-21, -14); g.lineTo(-21, 4); g.stroke(); rr(-34, -4, 68, 50, 12); g.fill(); g.fillStyle = vaz; bola(0, 16, 8); g.fillRect(-4, 16, 8, 16); break;
      case 'interrogacao': PP.texto(g, '?', 0, 32, { tam: 96, cor, alinha: 'center' }); break;
      case 'relogio': g.lineWidth = 10; g.beginPath(); g.arc(0, 0, 40, 0, 7); g.stroke(); g.beginPath(); g.moveTo(0, -22); g.lineTo(0, 0); g.lineTo(17, 10); g.stroke(); break;
      case 'loja': poli([[-44, -16], [-34, -40], [34, -40], [44, -16]]); rr(-36, -12, 72, 54, 6); g.fill(); g.fillStyle = vaz; g.fillRect(-10, 10, 20, 32); break;
      case 'grafico': for (const [a, h] of [[-36, 30], [-9, 52], [18, 78]]) { rr(a, 42 - h, 18, h, 6); g.fill(); } break;
      default: bola(0, 0, 30);
    }
    g.restore();
  };

  // ---------------------------------------------------------------- 3D
  let renderer, env;
  const LADO = 1600;
  function iniciar() {
    if (renderer) return;
    renderer = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(1); renderer.setSize(LADO, LADO, false);
    renderer.setClearColor(0x000000, 0);
    const pm = new T.PMREMGenerator(renderer);
    env = pm.fromScene(new T.RoomEnvironment(), 0.04).texture;
  }
  // cada objeto tem sua cena e seu canvas: centro do canvas = posicao do objeto na tela
  PP.palco3d = (raiz, caixa = 800) => {
    iniciar();
    const canvas = PP.tela2d(caixa, caixa);
    Object.assign(canvas.style, { position: 'absolute', left: '0px', top: '0px' });
    raiz.appendChild(canvas);
    const scene = new T.Scene();
    scene.environment = env; scene.environmentIntensity = 0.42;
    const fov = 20, cam = new T.PerspectiveCamera(fov, 1, 10, 20000);
    cam.position.set(0, 0, caixa / 2 / Math.tan(fov * Math.PI / 360));
    scene.add(new T.HemisphereLight(0xffffff, 0x8a9ac8, 1.5));
    const sol = new T.DirectionalLight(0xffffff, 1.7); sol.position.set(-600, 800, 900); scene.add(sol);
    const volta = new T.DirectionalLight(0xbcd2ff, 0.9); volta.position.set(800, 100, -300); scene.add(volta);
    const grupo = new T.Group(); scene.add(grupo);
    const ctx = canvas.getContext('2d');
    return {
      canvas, grupo, caixa,
      desenhar() {
        renderer.setViewport(0, 0, caixa, caixa); renderer.setScissor(0, 0, caixa, caixa); renderer.setScissorTest(true);
        renderer.render(scene, cam);
        ctx.clearRect(0, 0, caixa, caixa);
        ctx.drawImage(renderer.domElement, 0, LADO - caixa, caixa, caixa, 0, 0, caixa, caixa);
      }
    };
  };
  PP.tex = canvas => { const t = new T.CanvasTexture(canvas); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t; };
  PP.mat = (cor, o = {}) => new T.MeshPhysicalMaterial(Object.assign({ color: new T.Color(cor), roughness: .34, metalness: 0, clearcoat: .8, clearcoatRoughness: .22 }, o));
  function contorno(w, h, r) {
    const s = new T.Shape(), x = -w / 2, y = -h / 2;
    r = Math.max(0.1, Math.min(r, w / 2, h / 2));
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0);
    s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2);
    s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI);
    s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5);
    return s;
  }
  // placa com espessura e borda arredondada; arte (canvas) na frente, sem perder a cor
  PP.placa = (w, h, { r = 40, fundo = 24, chanfro = 6, cor = '#fff', lado = null, arte = null, mat = {} } = {}) => {
    const g = new T.Group();
    const geo = new T.ExtrudeGeometry(contorno(w - 2 * chanfro, h - 2 * chanfro, r - chanfro), { depth: fundo, bevelEnabled: true, bevelThickness: chanfro, bevelSize: chanfro, bevelSegments: 5, curveSegments: 24 });
    geo.translate(0, 0, -fundo - chanfro);
    const corpo = new T.Mesh(geo, [PP.mat(cor, mat), PP.mat(lado || cor, mat)]);
    g.add(corpo);
    if (arte) {
      const fg = new T.ShapeGeometry(contorno(w - 2 * chanfro, h - 2 * chanfro, r - chanfro), 24);
      const pos = fg.attributes.position, uv = fg.attributes.uv;
      for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) / w + .5, pos.getY(i) / h + .5);
      const tx = PP.tex(arte);
      // a cor da arte entra quase toda como luz propria, com um resto de luz da cena para o brilho
      const m = new T.MeshPhysicalMaterial({ color: 0x222222, emissive: 0xffffff, emissiveMap: tx, emissiveIntensity: .9, map: tx, roughness: .3, clearcoat: .6, clearcoatRoughness: .15, transparent: true, envMapIntensity: .5 });
      const face = new T.Mesh(fg, m); face.position.z = .6; g.add(face);
      g.userData.face = face; g.userData.textura = tx;
    }
    g.userData.corpo = corpo;
    return g;
  };
  // texto 3D de verdade (extrusao com chanfro); degrade vertical na frente
  PP.texto3d = (txt, tam, { frente = ['#5b86ff', '#1f46d8'], lado = '#0f2a93', fundo = .26 } = {}) => {
    const geo = new T.TextGeometry(txt, { font: window.PP_FONTE3D, size: tam, depth: tam * fundo, curveSegments: 10, bevelEnabled: true, bevelThickness: tam * .03, bevelSize: tam * .014, bevelSegments: 4 });
    geo.computeBoundingBox();
    const b = geo.boundingBox;
    geo.translate(-(b.max.x + b.min.x) / 2, -(b.max.y + b.min.y) / 2, -tam * fundo / 2);
    const a = new T.Color(frente[0]), c = new T.Color(frente[1]), pos = geo.attributes.position, cores = [];
    const alt = b.max.y - b.min.y;
    for (let i = 0; i < pos.count; i++) { const k = clamp(pos.getY(i) / alt + .5); const x = c.clone().lerp(a, k); cores.push(x.r, x.g, x.b); }
    geo.setAttribute('color', new T.Float32BufferAttribute(cores, 3));
    const mf = new T.MeshPhysicalMaterial({ vertexColors: true, roughness: .28, clearcoat: 1, clearcoatRoughness: .1 });
    const m = new T.Mesh(geo, [mf, PP.mat(lado, { roughness: .42 })]);
    m.userData.largura = b.max.x - b.min.x;
    return m;
  };
  PP.arte = (w, h, fn) => { const c = PP.tela2d(w, h); fn(c.getContext('2d'), w, h, c); return c; };
})();

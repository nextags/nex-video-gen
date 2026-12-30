// OBJETOS 3D do palco-pessoa. Contrato: OBJETOS[tipo] = {criar(raiz, props) -> el, desenhar(el, estado)}.
// estado: x, y (centro na tela), escala, giro (graus), rx, ry (graus), opacidade e o estado interno de cada tipo.
(() => {
  const T = window.THREE, PP = window.PP, { clamp, lerp } = PP;
  const O = window.OBJETOS = window.OBJETOS || {};
  const rad = g => g * Math.PI / 180;

  // fabrica: monta(grupo, props) devolve atualizar(estado)
  function tipo(nome, caixa, monta) {
    O[nome] = {
      criar(raiz, props) {
        const p3 = PP.palco3d(raiz, props.caixa || caixa);
        const eixo = new T.Group(); p3.grupo.add(eixo);
        const atualizar = monta(eixo, props) || (() => {});
        p3.canvas.style.filter = `drop-shadow(0 ${props.sombraY ?? 30}px ${props.sombraBlur ?? 36}px ${props.sombra || 'rgba(10,24,80,.30)'})`;
        return { el: p3.canvas, p3, eixo, atualizar };
      },
      desenhar(o, e) {
        const op = e.opacidade ?? 1, s = e.escala ?? 1;
        o.el.style.display = op <= .001 || s <= .001 ? 'none' : '';
        if (o.el.style.display === 'none') return;
        o.el.style.opacity = op;
        o.el.style.transform = `translate(${(e.x ?? 960) - o.p3.caixa / 2}px,${(e.y ?? 540) - o.p3.caixa / 2}px)`;
        o.eixo.scale.setScalar(s);
        o.eixo.rotation.set(rad(e.rx || 0), rad(e.ry || 0), rad(-(e.giro || 0)), 'YXZ');
        o.atualizar(e);
        o.p3.desenhar();
      }
    };
  }

  // icone de aplicativo com espessura e brilho
  tipo('icone', 620, (g, p) => {
    const L = p.tam || 250, cores = p.cores || ['#5b8cff', '#1f41d6'];
    const arte = PP.arte(512, 512, (c, w, h) => {
      c.fillStyle = PP.grad(c, 0, 0, w * .4, h, cores); c.fillRect(0, 0, w, h);
      const l = c.createRadialGradient(w * .25, 0, 10, w * .25, 0, w);
      l.addColorStop(0, 'rgba(255,255,255,.35)'); l.addColorStop(.6, 'rgba(255,255,255,0)'); c.fillStyle = l; c.fillRect(0, 0, w, h);
      c.shadowColor = 'rgba(0,0,30,.30)'; c.shadowBlur = 24; c.shadowOffsetY = 14;
      PP.glifo(c, p.glifo || 'chat', w / 2, h / 2, w * .54, p.corGlifo || '#fff', cores[1]);
    });
    g.add(PP.placa(L, L, { r: L * .24, fundo: L * .16, chanfro: L * .035, cor: cores[1], lado: cores[1], arte }));
    if (p.rotulo) {                 // o nome da tarefa, com as palavras do assunto
      const txt = PP.arte(700, 130, (c, W) => PP.texto(c, p.rotulo, W / 2, 90, { tam: 76, cor: p.corRotulo || '#0b1a4a', alinha: 'center' }));
      const n = new T.Mesh(new T.PlaneGeometry(L * 1.4, L * .26), new T.MeshBasicMaterial({ map: PP.tex(txt), transparent: true }));
      n.position.y = -L * .7; g.add(n);
    }
  });

  // cartao generico: capitulo, cliente, aviso, trancado
  const artes = {
    capitulo(c, w, h, p) {
      c.fillStyle = PP.grad(c, 0, 0, 0, h, ['#ffffff', '#dfeaff']); c.fillRect(0, 0, w, h);
      const d = w * .5, x = (w - d) / 2, y = h * .09;
      c.save(); c.shadowColor = 'rgba(20,50,140,.35)'; c.shadowBlur = 36; c.shadowOffsetY = 18;
      PP.arredondado(c, x, y, d, d, d * .24); c.fillStyle = PP.grad(c, x, y, x + d, y + d, ['#5b8cff', '#1f41d6']); c.fill(); c.restore();
      PP.glifo(c, p.glifo || 'raio', w / 2, y + d / 2, d * .58, '#fff', '#1f41d6');
      PP.texto(c, p.sobre || '', w * .09, h * .66, { tam: w * .068, peso: 700, cor: '#2450e8', espaco: .14 });
      PP.texto(c, p.titulo || '', w * .09, h * .66 + w * .125, { tam: w * .108, cor: '#0b1a4a', largura: w * .84, linha: 1.02 });
    },
    cliente(c, w, h, p) {
      c.fillStyle = PP.grad(c, 0, 0, 0, h, ['#ffffff', '#eef3ff']); c.fillRect(0, 0, w, h);
      const r = w * .17; c.beginPath(); c.arc(w / 2, h * .28, r, 0, 7); c.fillStyle = PP.grad(c, 0, h * .1, 0, h * .46, ['#6fa0ff', '#2450e8']); c.fill();
      PP.glifo(c, 'usuario', w / 2, h * .285, r * 1.25, '#fff');
      PP.texto(c, p.titulo || 'Novo cliente', w / 2, h * .62, { tam: w * .12, cor: '#0b1a4a', alinha: 'center' });
      c.fillStyle = '#d5dff5'; PP.arredondado(c, w * .18, h * .69, w * .64, h * .035, 20); c.fill();
      PP.arredondado(c, w * .28, h * .755, w * .44, h * .035, 20); c.fill();
      PP.arredondado(c, w * .2, h * .83, w * .6, h * .11, h * .055); c.fillStyle = '#16b364'; c.fill();
      PP.texto(c, p.botao || 'conquistado', w / 2, h * .906, { tam: w * .075, peso: 700, cor: '#fff', alinha: 'center' });
    },
    aviso(c, w, h, p) {
      const esc = p.escuro;
      c.fillStyle = esc ? '#2450e8' : '#ffffff'; c.fillRect(0, 0, w, h);
      PP.arredondado(c, h * .14, h * .14, h * .72, h * .72, h * .2); c.fillStyle = PP.grad(c, 0, 0, h, h, p.cores || ['#ffa03c', '#f2530f']); c.fill();
      PP.glifo(c, p.glifo || 'chat', h * .5, h * .5, h * .46, esc ? '#2450e8' : '#fff', esc ? '#fff' : (p.cores || [0, '#f2530f'])[1]);
      PP.texto(c, p.titulo || '', h * 1.04, h * .43, { tam: h * .24, cor: esc ? '#fff' : '#22130c', largura: w - h * 1.1 });
      PP.texto(c, p.texto || '', h * 1.04, h * .73, { tam: h * .19, peso: 500, familia: 'PPTexto', cor: esc ? '#c9d8ff' : '#6b5a55' });
    },
    trancado(c, w, h, p) {
      c.fillStyle = PP.grad(c, 0, 0, w, h, ['#1f41d6', '#0a1566']); c.fillRect(0, 0, w, h);
      c.strokeStyle = 'rgba(255,255,255,.16)'; c.lineWidth = 3; PP.arredondado(c, w * .06, w * .06, w * .88, h - w * .12, w * .07); c.stroke();
      PP.glifo(c, 'cadeado', w / 2, h * .34, w * .42, '#8fe9ff', '#10248a');
      PP.texto(c, p.sobre || '', w / 2, h * .66, { tam: w * .08, peso: 700, cor: '#8fe9ff', alinha: 'center', espaco: .16 });
      PP.texto(c, p.titulo || '?', w / 2, h * .66 + w * .15, { tam: w * .118, cor: '#fff', alinha: 'center', largura: w * .82, linha: 1.02 });
    },
    imagem(c, w, h, p) { c.drawImage(p.imagem, 0, 0, w, h); }
  };
  tipo('cartao', 1000, (g, p) => {
    const w = p.w || 430, h = p.h || 600;
    const arte = PP.arte(w * 2, h * 2, (c, W, H) => (artes[p.modelo || 'capitulo'])(c, W, H, p));
    const escuro = p.modelo === 'trancado' || p.escuro;
    g.add(PP.placa(w, h, { r: p.raio || Math.min(46, h * .24), fundo: p.fundo || 26, chanfro: 7, cor: escuro ? '#10248a' : '#e9f0ff', lado: escuro ? '#0a1566' : '#b9c9ee', arte }));
  });

  // numero, preco ou palavra em 3D
  tipo('texto3d', 1200, (g, p) => {
    const linhas = String(p.texto).split('\n'), tam = p.tam || 200;
    linhas.forEach((l, i) => {
      const m = PP.texto3d(l, tam, { frente: p.frente, lado: p.lado });
      const k = Math.min(1, (p.larguraMax || 900) / m.userData.largura);
      m.scale.setScalar(k); m.position.y = ((linhas.length - 1) / 2 - i) * tam * 1.02;
      g.add(m);
    });
  });

  // relogio: estado.voltas gira os ponteiros
  tipo('relogio', 900, (g, p) => {
    const R = p.tam || 210;
    const aro = new T.Mesh(new T.TorusGeometry(R, R * .11, 36, 96), PP.mat(p.aro || '#ffffff', { roughness: .2 }));
    const disco = new T.Mesh(new T.CylinderGeometry(R, R, R * .16, 96), PP.mat(p.disco || '#fff6ee'));
    disco.rotation.x = Math.PI / 2; disco.position.z = -R * .09;
    const fundo = new T.Mesh(new T.CylinderGeometry(R * 1.02, R * .96, R * .2, 96), PP.mat('#e8743a'));
    fundo.rotation.x = Math.PI / 2; fundo.position.z = -R * .24;
    g.add(fundo, disco, aro);
    for (let i = 0; i < 12; i++) {
      const m = new T.Mesh(new T.CapsuleGeometry(R * (i % 3 ? .018 : .028), R * (i % 3 ? .05 : .11), 6, 12), PP.mat('#3a1c10'));
      const a = i / 12 * Math.PI * 2; m.position.set(Math.sin(a) * R * .74, Math.cos(a) * R * .74, R * .02); m.rotation.z = -a; g.add(m);
    }
    const ponteiro = (comp, esp, cor, z) => {
      const piv = new T.Group(); const m = new T.Mesh(new T.CapsuleGeometry(esp, comp, 8, 16), PP.mat(cor));
      m.position.y = comp / 2; piv.add(m); piv.position.z = z; g.add(piv); return piv;
    };
    const h = ponteiro(R * .4, R * .042, '#3a1c10', R * .08), m = ponteiro(R * .62, R * .03, '#f2530f', R * .14);
    const pino = new T.Mesh(new T.SphereGeometry(R * .07, 32, 16), PP.mat('#3a1c10')); pino.position.z = R * .16; g.add(pino);
    const sino = x => { const s = new T.Mesh(new T.SphereGeometry(R * .2, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), PP.mat('#ffffff', { roughness: .2 })); s.position.set(x * R * .76, R * .93, -R * .1); s.rotation.z = -x * .7; g.add(s); };
    sino(-1); sino(1);
    return e => { m.rotation.z = -(e.voltas || 0) * Math.PI * 2; h.rotation.z = -(e.voltas || 0) * Math.PI / 6 - 2.1; };
  });

  // medidor: tracos que enchem um a um (estado.enche 0..1)
  tipo('medidor', 1000, (g, p) => {
    const R = p.tam || 270, n = p.tracos || 40, abre = Math.PI * 1.5;
    const base = new T.Mesh(new T.CylinderGeometry(R * 1.2, R * 1.2, 40, 120), PP.mat('#ffffff', { roughness: .25 }));
    base.rotation.x = Math.PI / 2; base.position.z = -40; g.add(base);
    const aro = new T.Mesh(new T.TorusGeometry(R * 1.2, 12, 24, 140), PP.mat('#c7d5fb')); aro.position.z = -20; g.add(aro);
    const tr = [];
    const azul = new T.Color('#2450e8'), ciano = new T.Color('#19cfe0');
    for (let i = 0; i < n; i++) {
      const k = i / (n - 1), a = -abre / 2 + abre * k;
      const m = new T.Mesh(new T.CapsuleGeometry(R * .030, R * .13, 6, 12), PP.mat('#dbe3f7'));
      m.position.set(Math.sin(a) * R, Math.cos(a) * R, -6); m.rotation.z = -a; g.add(m);
      tr.push({ m, k, cor: azul.clone().lerp(ciano, k) });
    }
    const centro = PP.arte(600, 420, () => {});
    const face = new T.Mesh(new T.PlaneGeometry(R * 1.45, R * 1.015), new T.MeshBasicMaterial({ map: PP.tex(centro), transparent: true }));
    face.position.z = 2; face.position.y = -R * .04; g.add(face);
    const c = centro.getContext('2d'); let ult = '';
    const apagado = new T.Color('#dbe3f7');
    return e => {
      const v = clamp(e.enche || 0);
      tr.forEach(t => { const on = t.k <= v + 1e-6 && v > 0; t.m.material.color.copy(on ? t.cor : apagado); t.m.scale.setScalar(on ? 1.12 : 1); t.m.position.z = on ? 8 : -6; });
      const txt = e.enche >= .999 ? (p.fim || '100%') : (p.meio || Math.round(v * 100) + '%');
      const chave = txt + Math.round(v * 100);
      if (chave !== ult) {
        ult = chave; c.clearRect(0, 0, 600, 420);
        PP.texto(c, txt, 300, 245, { tam: txt.length > 6 ? 108 : 150, cor: '#0b1a4a', alinha: 'center' });
        PP.texto(c, p.rotulo || '', 300, 335, { tam: 46, peso: 600, familia: 'PPTexto', cor: '#5a6c9c', alinha: 'center' });
        face.material.map.needsUpdate = true;
      }
    };
  });

  // livro que abre (estado.aberto 0..1); paginas com titulo e linhas
  tipo('livro', 1200, (g, p) => {
    const w = p.w || 380, h = p.h || 500;
    const pagina = (titulo, itens, sobre) => PP.arte(w * 2, h * 2, (c, W, H) => {
      c.fillStyle = PP.grad(c, 0, 0, W, 0, ['#e8eefc', '#ffffff', '#ffffff']); c.fillRect(0, 0, W, H);
      PP.texto(c, sobre || '', W * .1, H * .12, { tam: W * .055, peso: 700, cor: '#2450e8', espaco: .12 });
      const a = PP.texto(c, titulo || '', W * .1, H * .24, { tam: W * .11, cor: '#0b1a4a', largura: W * .8 });
      (itens || []).forEach((t, i) => {
        const y = H * .26 + a + i * H * .105;
        c.fillStyle = '#e1e8f8'; c.fillRect(W * .1, y + H * .04, W * .8, 3);
        PP.texto(c, t, W * .1, y + H * .012, { tam: W * .062, peso: 600, familia: 'PPTexto', cor: '#26366b' });
        PP.texto(c, String(i + 1), W * .9, y + H * .012, { tam: W * .062, cor: '#2450e8', alinha: 'right' });
      });
    });
    const capa = PP.arte(w * 2, h * 2, (c, W, H) => {
      c.fillStyle = PP.grad(c, 0, 0, W, H, ['#3f6cff', '#152fae']); c.fillRect(0, 0, W, H);
      c.fillStyle = 'rgba(255,255,255,.10)'; c.fillRect(W * .06, 0, W * .025, H);
      PP.glifo(c, p.glifo || 'doc', W / 2, H * .34, W * .36, '#fff', '#2b4fd0');
      PP.texto(c, p.titulo || '', W / 2, H * .68, { tam: W * .11, cor: '#fff', alinha: 'center', largura: W * .8 });
    });
    const d = PP.placa(w, h, { r: 26, fundo: 40, chanfro: 5, cor: '#eef2fd', lado: '#c3cfee', arte: pagina(p.direita || p.titulo, p.itens, p.sobre) });
    d.position.x = w / 2; g.add(d);
    const piv = new T.Group(); g.add(piv); piv.position.z = 8;
    const frente = PP.placa(w, h, { r: 26, fundo: 8, chanfro: 4, cor: '#2346cc', arte: capa }); frente.position.x = w / 2; frente.position.z = 6;
    const verso = PP.placa(w, h, { r: 26, fundo: 1, chanfro: 1, cor: '#eef2fd', arte: pagina(p.esquerda || '', p.itensEsquerda, p.sobre) });
    verso.rotation.y = Math.PI; verso.position.x = w / 2; verso.position.z = -12;
    piv.add(frente, verso);
    return e => {
      const a = clamp(e.aberto || 0);
      piv.rotation.y = -Math.PI * .985 * a; g.position.x = lerp(-w / 2, 0, a);
    };
  });

  // balanca (estado.inclina -1..1)
  tipo('balanca', 1100, (g, p) => {
    const metal = PP.mat('#e7ecfa', { metalness: .55, roughness: .24 }), azul = PP.mat('#2450e8');
    const cil = (r, h, m, y) => { const x = new T.Mesh(new T.CylinderGeometry(r, r, h, 48), m); x.position.y = y; g.add(x); return x; };
    cil(130, 34, azul, -260); cil(26, 470, metal, -20);
    const trave = new T.Group(); trave.position.y = 215; g.add(trave);
    const barra = new T.Mesh(new T.CapsuleGeometry(16, 600, 8, 24), metal); barra.rotation.z = Math.PI / 2; trave.add(barra);
    const eixo = new T.Mesh(new T.SphereGeometry(34, 40, 20), azul); trave.add(eixo);
    const pratos = [-1, 1].map((s, i) => {
      const q = new T.Group();
      for (const dx of [-95, 95]) { const fio = new T.Mesh(new T.CylinderGeometry(4, 4, 230, 12), metal); fio.position.set(dx / 2, -105, 0); fio.rotation.z = Math.atan2(dx, 210); q.add(fio); }
      const prato = new T.Mesh(new T.CylinderGeometry(130, 100, 26, 64), metal); prato.position.y = -212; q.add(prato);
      const it = (p.itens || [])[i] || {};
      const arte = PP.arte(400, 260, (c, W, H) => {
        c.fillStyle = i ? '#2450e8' : '#ffffff'; c.fillRect(0, 0, W, H);
        PP.glifo(c, it.glifo || 'relogio', W / 2, H * .34, H * .44, i ? '#fff' : '#2450e8', i ? '#2450e8' : '#fff');
        PP.texto(c, it.nome || '', W / 2, H * .83, { tam: 62, cor: i ? '#fff' : '#0b1a4a', alinha: 'center' });
      });
      const peso = PP.placa(200, 130, { r: 24, fundo: 60, chanfro: 6, cor: i ? '#1f41d6' : '#e9f0ff', arte }); peso.position.set(0, -132, 30); q.add(peso);
      q.position.x = s * 300; g.add(q); return { q, s };
    });
    return e => {
      const a = (e.inclina || 0) * .22; trave.rotation.z = -a;
      pratos.forEach(({ q, s }) => { q.position.set(s * 300 * Math.cos(a), 215 - s * 300 * Math.sin(a), 0); });
    };
  });

  // colunas com logo no topo (estado.cresce 0..1)
  tipo('colunas', 1200, (g, p) => {
    const it = p.itens || [], n = it.length, L = Math.min(170, 760 / Math.max(1, n));
    const cols = it.map((d, i) => {
      const q = new T.Group(); q.position.x = (i - (n - 1) / 2) * (L + 26); q.position.y = -380; g.add(q);
      const corpo = PP.placa(L, 100, { r: 26, fundo: 70, chanfro: 7, cor: d.forte ? '#2040c8' : '#f4f7ff', lado: d.forte ? '#14288c' : '#b9c9ee' });
      corpo.position.z = 35; q.add(corpo);
      const arte = PP.arte(300, 300, (c, W, H) => {
        c.fillStyle = PP.grad(c, 0, 0, 0, H, d.cores || ['#5b8cff', '#1f41d6']); c.fillRect(0, 0, W, H);
        PP.glifo(c, d.glifo || 'chat', W / 2, H / 2, W * .56, '#fff', '#1f41d6');
      });
      const ic = PP.placa(L * .86, L * .86, { r: L * .2, fundo: 30, chanfro: 6, cor: (d.cores || ['', '#1f41d6'])[1], arte }); ic.position.z = 60; q.add(ic);
      const nome = PP.arte(300, 90, (c, W) => PP.texto(c, d.nome || '', W / 2, 66, { tam: 52, cor: d.forte ? '#fff' : '#0b1a4a', alinha: 'center' }));
      const nm = new T.Mesh(new T.PlaneGeometry(L, L * .3), new T.MeshBasicMaterial({ map: PP.tex(nome), transparent: true })); nm.position.set(0, 50, 46); q.add(nm);
      return { corpo, ic, h: 620 * (d.v ?? (i + 1) / n), i };
    });
    return e => cols.forEach(c => {
      const k = PP.E.volta(clamp((e.cresce || 0) * (1 + .12 * n) - .12 * c.i)), h = Math.max(30, c.h * k);
      c.corpo.scale.y = h / 100; c.corpo.position.y = h / 2; c.ic.position.y = h + L * .5;
    });
  });

  // pilha de camadas (estado.abre 0..1)
  tipo('camadas', 1100, (g, p) => {
    const it = p.itens || [], n = it.length, cores = ['#ffffff', '#cfe0ff', '#7fa4ff', '#3a63f0', '#1f37b8'];
    const inner = new T.Group(); inner.rotation.set(.5, -.5, .06); g.add(inner);
    const cs = it.map((nome, i) => {
      const esc = i > 2;
      const arte = PP.arte(900, 300, (c, W, H) => {
        c.fillStyle = cores[i % cores.length]; c.fillRect(0, 0, W, H);
        PP.texto(c, nome, 70, H * .62, { tam: 96, cor: esc || i === 2 ? '#fff' : '#0b1a4a' });
      });
      const s = PP.placa(560, 190, { r: 30, fundo: 36, chanfro: 8, cor: cores[i % cores.length], arte }); inner.add(s); return s;
    });
    return e => cs.forEach((s, i) => {
      const a = PP.E.volta(clamp((e.abre || 0) * (1 + .2 * n) - .2 * i));
      s.position.set(0, ((n - 1) / 2 - i) * lerp(24, 150, a), lerp(i * 4, 0, a));
    });
  });

  // pasta que abre e solta arquivos (estado.aberta 0..1)
  tipo('pasta', 1000, (g, p) => {
    const tras = PP.placa(520, 360, { r: 36, fundo: 24, chanfro: 7, cor: '#2f8fd8' }); tras.position.z = -40; g.add(tras);
    const aba = PP.placa(220, 90, { r: 26, fundo: 24, chanfro: 7, cor: '#2f8fd8' }); aba.position.set(-138, 190, -40); g.add(aba);
    const arqs = (p.arquivos || ['MP4', 'TXT', 'MP3']).map((nome, i, l) => {
      const arte = PP.arte(300, 390, (c, W, H) => {
        c.fillStyle = '#fff'; c.fillRect(0, 0, W, H);
        PP.glifo(c, 'doc', W / 2, H * .4, W * .55, '#9db4e8', '#fff');
        PP.texto(c, nome, W / 2, H * .84, { tam: 62, cor: '#3a55a8', alinha: 'center' });
      });
      const a = PP.placa(160, 208, { r: 20, fundo: 10, chanfro: 3, cor: '#dfe8ff', arte }); g.add(a); return { a, k: i - (l.length - 1) / 2, i };
    });
    const frente = new T.Group(); frente.position.y = -180; g.add(frente);
    const fr = PP.placa(540, 320, { r: 36, fundo: 24, chanfro: 8, cor: '#63c2f5', lado: '#3b9fdc' }); fr.position.set(0, 160, 40); frente.add(fr);
    return e => {
      const a = clamp(e.aberta || 0); frente.rotation.x = a * .34;
      arqs.forEach(({ a: m, k, i }) => {
        const v = PP.E.volta(clamp(a * 1.5 - i * .18));
        m.position.set(k * 165 * v, lerp(-20, 205 - Math.abs(k) * 26, v), -12 + i); m.rotation.z = -k * .18 * v;
      });
    };
  });

  // linha do tempo com blocos (estado.anda 0..1)
  tipo('linha', 1300, (g, p) => {
    const it = p.itens || [], n = it.length, W = 1040;
    const base = PP.placa(W + 60, 190, { r: 40, fundo: 30, chanfro: 8, cor: '#ffffff', lado: '#c3cfee' }); g.add(base);
    const bs = it.map((nome, i) => {
      const w = W / n - 18;
      const arte = PP.arte(w * 2, 260, (c, L, H) => { c.fillStyle = PP.grad(c, 0, 0, 0, H, ['#5b8cff', '#1f41d6']); c.fillRect(0, 0, L, H); PP.texto(c, nome, L / 2, H * .6, { tam: 74, cor: '#fff', alinha: 'center' }); });
      const b = PP.placa(w, 130, { r: 24, fundo: 34, chanfro: 6, cor: '#1f41d6', arte }); b.position.set((i - (n - 1) / 2) * (W / n), 0, 34); g.add(b); return b;
    });
    const ag = new T.Mesh(new T.CapsuleGeometry(8, 240, 8, 16), PP.mat('#ff6d1f')); ag.position.z = 100; g.add(ag);
    return e => {
      const a = clamp(e.anda || 0); ag.position.x = lerp(-W / 2, W / 2, a);
      bs.forEach((b, i) => { const on = PP.E.volta(clamp(a * n * 1.15 - i + .35)); b.scale.setScalar(Math.max(.001, on)); b.position.z = 34 + (a * n > i && a * n < i + 1 ? 30 : 0); });
    };
  });

  // onda de som (estado.fase em segundos, estado.forca 0..1)
  tipo('onda', 1200, (g, p) => {
    const n = p.barras || 34, r = PP.sorte(p.semente || 5), bs = [];
    for (let i = 0; i < n; i++) {
      const m = new T.Mesh(new T.CapsuleGeometry(11, 100, 8, 16), PP.mat(i / n < .5 ? '#2f62f5' : '#19b8e0'));
      m.position.x = (i - (n - 1) / 2) * 31; g.add(m); bs.push({ m, a: r() * 6, b: .4 + r() * .6, i });
    }
    return e => bs.forEach(b => {
      const env = Math.sin(Math.PI * (b.i + .5) / n);
      b.m.scale.y = .25 + (e.forca ?? 1) * env * b.b * (1.6 + 1.3 * Math.sin((e.fase || 0) * 7 + b.a) * Math.sin((e.fase || 0) * 2.3 + b.i * .5));
    });
  });

  // tira de papel com a frase (estado.entra 0..1)
  tipo('tira', 1300, (g, p) => {
    const W = p.w || 900, H = 130;
    const arte = PP.arte(W * 2, H * 2, (c, L, A) => {
      c.fillStyle = '#fff'; c.fillRect(0, 0, L, A);
      c.fillStyle = '#c9d4ee'; for (let x = 20; x < L; x += 44) { c.fillRect(x, 14, 22, 8); c.fillRect(x, A - 22, 22, 8); }
      PP.texto(c, p.texto || '', L / 2, A * .63, { tam: 100, cor: '#0b1a4a', alinha: 'center' });
    });
    const geo = new T.PlaneGeometry(W, H, 80, 1), pos = geo.attributes.position, x0 = Float32Array.from(pos.array);
    const tx = PP.tex(arte);
    const m = new T.Mesh(geo, new T.MeshStandardMaterial({ map: tx, emissive: 0xffffff, emissiveMap: tx, emissiveIntensity: .55, color: 0x777777, side: T.DoubleSide, roughness: .7 })); g.add(m);
    return e => {
      const a = clamp(e.entra ?? 1);
      for (let i = 0; i < pos.count; i++) {
        const x = x0[i * 3], k = x / W + .5;
        pos.setZ(i, Math.sin(k * 6.3 + a * 5) * lerp(120, 48, a));
        pos.setY(i, x0[i * 3 + 1] + Math.sin(k * 3.1) * lerp(80, 26, a));
      }
      pos.needsUpdate = true; geo.computeVertexNormals();
      geo.setDrawRange(0, Math.round(80 * clamp(a * 1.4)) * 6);
    };
  });

  // mapa estilizado com pinos e rota (estado.rota 0..1). Nao e um mapa real: sao blocos para situar lugares.
  tipo('mapa', 1300, (g, p) => {
    const inner = new T.Group(); inner.rotation.x = -.62; g.add(inner);
    const base = PP.placa(1000, 660, { r: 50, fundo: 30, chanfro: 8, cor: '#e8f0ff', lado: '#b9c9ee' }); inner.add(base);
    const r = PP.sorte(p.semente || 11);
    const lugares = p.lugares || [];
    for (let k = 0; k < 150; k++) {
      const x = (r() - .5) * 900, y = (r() - .5) * 560;
      if (!lugares.some(l => Math.hypot(l.x - x, l.y - y) < 190) && r() < .8) continue;
      const h = new T.Mesh(new T.CylinderGeometry(34, 34, 14 + r() * 10, 6), PP.mat('#8fb0f6')); h.rotation.x = Math.PI / 2; h.position.set(Math.round(x / 58) * 58, Math.round(y / 66) * 66 + (Math.round(x / 58) % 2) * 33, 8); inner.add(h);
    }
    const pinos = lugares.map((l, i) => {
      const q = new T.Group(); q.position.set(l.x, l.y, 20); inner.add(q);
      const bola = new T.Mesh(new T.SphereGeometry(38, 40, 20), PP.mat(i ? '#ff6d1f' : '#2450e8')); bola.position.z = 100;
      const haste = new T.Mesh(new T.CylinderGeometry(6, 6, 90, 16), PP.mat('#ffffff')); haste.rotation.x = Math.PI / 2; haste.position.z = 45;
      const arte = PP.arte(360, 100, (c, W, H) => { c.fillStyle = '#fff'; c.fillRect(0, 0, W, H); PP.texto(c, l.nome, W / 2, 68, { tam: 52, cor: '#0b1a4a', alinha: 'center' }); });
      const et = PP.placa(200, 56, { r: 20, fundo: 10, chanfro: 3, cor: '#fff', arte }); et.position.set(0, 0, 180); et.rotation.x = .62;
      q.add(bola, haste, et); return q;
    });
    let tubo = null;
    if (lugares.length > 1) {
      const pts = [];
      lugares.forEach((l, i) => { if (i) { const a = lugares[i - 1]; pts.push(new T.Vector3((a.x + l.x) / 2, (a.y + l.y) / 2, 240)); } pts.push(new T.Vector3(l.x, l.y, 40)); });
      tubo = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 160, 7, 12), PP.mat('#2450e8')); inner.add(tubo);
    }
    return e => {
      const a = clamp(e.rota || 0);
      if (tubo) tubo.geometry.setDrawRange(0, Math.floor(160 * a) * 12 * 6);
      pinos.forEach((q, i) => q.scale.setScalar(Math.max(.001, PP.E.volta(clamp(a * pinos.length * 1.3 - i + .5)))));
    };
  });
})();

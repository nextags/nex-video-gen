// OBJETOS 2D do palco-pessoa: fundo com luz, grao e transicoes; tela de software redesenhada; placa de capitulo.
(() => {
  const PP = window.PP, { clamp, lerp } = PP;
  const O = window.OBJETOS = window.OBJETOS || {};
  const W = 1920, H = 1080;

  // ---------------------------------------------------------------- fundo
  let graos = null;
  function grao() {
    if (graos) return graos;
    const r = PP.sorte(91);
    graos = [0, 1, 2].map(() => PP.arte(512, 512, c => {
      const d = c.createImageData(512, 512);
      for (let i = 0; i < d.data.length; i += 4) { const v = r() * 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; }
      c.putImageData(d, 0, 0);
    }));
    return graos;
  }
  // um fundo inteiro: degrade com um ponto de luz, chao mais fundo, vinheta e textura suave em movimento
  function pintar(g, t, seg, espelho) {
    const [a, b, c] = t.fundo;
    const lx = (espelho ? W - 560 : 560) + Math.sin(seg * .42) * 130, ly = 300 + Math.cos(seg * .31) * 70;
    const r = g.createRadialGradient(lx, ly, 30, lx + 120, ly + 160, 1600);
    r.addColorStop(0, a); r.addColorStop(.46, b); r.addColorStop(1, c);
    g.fillStyle = r; g.fillRect(0, 0, W, H);
    const chao = g.createLinearGradient(0, H * .66, 0, H);
    chao.addColorStop(0, 'rgba(0,0,0,0)'); chao.addColorStop(1, t.funcao === 'explica' ? 'rgba(50,90,200,.12)' : 'rgba(0,0,30,.22)');
    g.fillStyle = chao; g.fillRect(0, H * .66, W, H * .34);
    const halo = g.createRadialGradient(espelho ? 450 : 1470, 520, 40, espelho ? 450 : 1470, 520, 720);
    halo.addColorStop(0, t.funcao === 'explica' ? 'rgba(255,255,255,.75)' : 'rgba(255,255,255,.17)'); halo.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = halo; g.fillRect(0, 0, W, H);
  }
  function forma(g, tipo, k, e) {
    const x = e.x ?? 500, y = e.y ?? 540;
    g.beginPath();
    if (tipo === 'circulo') {
      const R = Math.hypot(Math.max(x, W - x), Math.max(y, H - y)) * 1.04;
      g.arc(x, y, Math.max(1, R * k), 0, 7);
    } else if (tipo === 'painel') {
      const w = e.w ?? 430, h = e.h ?? 600;
      const L = lerp(w, W + 80, k), A = lerp(h, H + 80, k), cx = lerp(x, W / 2, k), cy = lerp(y, H / 2, k);
      g.roundRect(cx - L / 2, cy - A / 2, L, A, lerp(46, 0, k));
    } else if (tipo === 'varre') {
      const px = lerp(-500, W + 500, k);
      g.moveTo(-600, -20); g.lineTo(px + 260, -20); g.quadraticCurveTo(px + 40, H / 2, px - 260, H + 20); g.lineTo(-600, H + 20); g.closePath();
    } else {                                     // onda: liquido subindo
      const base = lerp(H + 190, -190, k), amp = 70 * Math.sin(Math.PI * clamp(k)) + 12;
      g.moveTo(-20, H + 40);
      for (let i = -20; i <= W + 20; i += 20) g.lineTo(i, base + Math.sin(i / 190 + k * 9) * amp * .7 + Math.sin(i / 83 - k * 13) * amp * .3);
      g.lineTo(W + 20, H + 40); g.closePath();
    }
  }
  O.fundo = {
    criar(raiz, props) {
      const c = PP.tela2d(W, H); Object.assign(c.style, { position: 'absolute', left: '0px', top: '0px' }); raiz.appendChild(c);
      return { el: c, g: c.getContext('2d'), estilo: props.estilo };
    },
    desenhar(o, e) {
      const g = o.g, seg = e.tVideo || 0, k = clamp(e.p ?? 1);
      g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.filter = 'none';
      const novo = PP.tema(o.estilo, e.para || 'explica');
      if (k >= 1) pintar(g, novo, seg, e.espelho);
      else {
        pintar(g, PP.tema(o.estilo, e.de || e.para), seg, e.espelho);
        const tipo = e.tipo || 'onda';
        // duas camadas atrasadas dao espessura a transicao, com a cor do fundo que chega
        for (const [atraso, alfa] of [[0.0, .35], [.07, .6]]) {
          g.save(); forma(g, tipo, clamp((k - atraso) / (1 - .14)), e); g.globalAlpha = alfa; g.fillStyle = novo.fundo[1]; g.fill(); g.restore();
        }
        g.save(); forma(g, tipo, clamp((k - .14) / .86), e); g.clip(); pintar(g, novo, seg, e.espelho); g.restore();
        g.save(); forma(g, tipo, clamp((k - .14) / .86), e); g.lineWidth = 7; g.strokeStyle = 'rgba(255,255,255,.55)'; g.shadowColor = 'rgba(0,10,60,.45)'; g.shadowBlur = 50; g.stroke(); g.restore();
      }
      const q = grao()[Math.floor(seg * 15) % 3];
      g.save(); g.globalCompositeOperation = 'overlay'; g.globalAlpha = .075;
      g.fillStyle = g.createPattern(q, 'repeat'); g.fillRect(0, 0, W, H); g.restore();
    }
  };

  // ---------------------------------------------------------------- tela de software (reconstrucao generica, marca inventada)
  const el = (cls, pai, html) => { const d = document.createElement('div'); if (cls) d.className = cls; if (html != null) d.innerHTML = html; if (pai) pai.appendChild(d); return d; };
  const CSS = `
  .pp-jan{position:absolute;left:0;top:0;width:1500px;height:880px;border-radius:30px;overflow:hidden;background:#f6f8fe;font-family:PPTexto;color:#0b1a4a;transform-origin:50% 50%;box-shadow:0 50px 90px rgba(18,36,110,.34),0 8px 22px rgba(18,36,110,.20)}
  .pp-jan .barra{height:66px;background:#fff;border-bottom:2px solid #e4eafb;display:flex;align-items:center;gap:12px;padding:0 26px}
  .pp-jan .barra i{width:18px;height:18px;border-radius:9px;background:#d5ddf2}
  .pp-jan .barra span{margin-left:28px;font:600 28px PPTexto;color:#62719e}
  .pp-jan .menu{position:absolute;left:0;top:68px;bottom:0;width:330px;background:#0e1b5c;padding:34px 24px;box-sizing:border-box}
  .pp-jan .menu div{font:600 31px PPTexto;color:#aab8f0;padding:20px 22px;border-radius:16px;margin-bottom:8px}
  .pp-jan .menu div.on{background:#2450e8;color:#fff}
  .pp-jan .miolo{position:absolute;left:330px;right:0;top:68px;bottom:0}
  .pp-jan h1{position:absolute;left:70px;top:48px;margin:0;font:800 60px PPTitulo;letter-spacing:-1px}
  .pp-jan .rot{position:absolute;left:70px;font:700 30px PPTexto;color:#62719e}
  .pp-jan .campo{position:absolute;left:70px;width:1030px;height:104px;border-radius:22px;border:3px solid #d8e0f6;background:#fff;box-sizing:border-box;font:600 42px/98px PPTexto;padding:0 32px;white-space:nowrap}
  .pp-jan .campo.on{border-color:#2450e8;box-shadow:0 0 0 9px rgba(36,80,232,.16)}
  .pp-jan .cur{display:inline-block;width:4px;height:48px;background:#2450e8;vertical-align:-9px;margin-left:3px}
  .pp-jan .btn{position:absolute;left:70px;top:585px;width:340px;height:108px;border-radius:26px;background:#2450e8;color:#fff;font:800 44px/108px PPTitulo;text-align:center;box-shadow:0 18px 34px rgba(36,80,232,.36)}
  .pp-jan .ok{position:absolute;left:446px;top:600px;height:78px;border-radius:39px;background:#e3f8ec;color:#0c7a44;font:800 38px/78px PPTitulo;padding:0 36px}
  .pp-jan .sombra{position:absolute;inset:0;pointer-events:none}
  .pp-cursor{position:absolute;left:0;top:0;width:62px;height:62px;filter:drop-shadow(0 8px 10px rgba(0,0,40,.35))}
  .pp-anel{position:absolute;width:90px;height:90px;margin:-45px;border-radius:45px;border:6px solid #2450e8}
  `;
  let estiloPosto = false;
  const posta = () => { if (!estiloPosto) { el(null, document.head).remove(); const s = document.createElement('style'); s.textContent = CSS; document.head.appendChild(s); estiloPosto = true; } };
  // estado: x, y, escala, ry, rx, opacidade, zoom (1..), fx, fy (foco em px da janela), escurece 0..1,
  //         d1, d2 (fracao digitada), clique 0..1, ok 0..1, cx, cy (cursor em px da janela), foco (0..2)
  O.tela = {
    criar(raiz, p) {
      posta();
      const j = el('pp-jan', raiz);
      j.innerHTML = `<div class="barra"><i></i><i></i><i></i><span>${p.endereco || ''}</span></div>` +
        `<div class="menu">${(p.menu || []).map((m, i) => `<div class="${i === (p.ativo || 0) ? 'on' : ''}">${m}</div>`).join('')}</div>`;
      const m = el('miolo', j);
      el(null, m, `<h1>${p.titulo || ''}</h1>`);
      const campos = (p.campos || []).slice(0, 2).map((c, i) => {
        const r = el('rot', m, c.rotulo); r.style.top = 165 + i * 190 + 'px';
        const q = el('campo', m); q.style.top = 215 + i * 190 + 'px'; return { q, valor: c.valor || '' };
      });
      const btn = el('btn', m, p.botao || 'Publicar'), ok = el('ok', m, p.feito || 'Publicado');
      const vel = el('sombra', j);
      const anel = el('pp-anel', j), cur = el('pp-cursor', j, '<svg viewBox="0 0 24 24" width="62" height="62"><path d="M4 2l16 11-7 1-4 7z" fill="#111a3f" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>');
      return { el: j, campos, btn, ok, vel, anel, cur };
    },
    desenhar(o, e) {
      const op = e.opacidade ?? 1;
      o.el.style.display = op <= .001 ? 'none' : '';
      if (op <= .001) return;
      const z = e.zoom ?? 1, s = (e.escala ?? 1), fx = e.fx ?? 750, fy = e.fy ?? 440;
      // o zoom leva o ponto de foco para o centro da janela; usar `zoom` do CSS mantem o texto nitido
      const k = clamp((z - 1) / .5);
      o.el.style.opacity = op;
      o.el.style.transform = `translate(${(e.x ?? 960) - 750 + (750 - fx) * s * z * k}px,${(e.y ?? 540) - 440 + (440 - fy) * s * z * k}px) perspective(2400px) rotateX(${e.rx || 0}deg) rotateY(${e.ry || 0}deg) scale(${s * z})`;
      o.campos.forEach((c, i) => {
        const d = clamp(i ? e.d2 || 0 : e.d1 || 0), n = Math.round(c.valor.length * d), on = Math.round(e.foco ?? 0) === i + 1;
        const html = c.valor.slice(0, n) + (on ? '<span class="cur"></span>' : '');
        if (c.q.dataset.v !== html) { c.q.innerHTML = html; c.q.dataset.v = html; }
        c.q.classList.toggle('on', on);
      });
      const cl = clamp(e.clique || 0), aperta = Math.sin(Math.PI * clamp(cl * 2.2));
      o.btn.style.transform = `scale(${1 - .08 * aperta})`;
      const ok = clamp(e.ok || 0); o.ok.style.opacity = ok > 0 ? 1 : 0; o.ok.style.transform = `scale(${PP.E.volta(ok)})`;
      const foco = Math.round(e.foco ?? 0), esc = clamp(e.escurece || 0);
      const caixa = foco === 1 ? [378, 222, 1074, 164] : foco === 2 ? [378, 412, 1074, 164] : [378, 640, 720, 140];
      o.vel.style.cssText = `left:${caixa[0]}px;top:${caixa[1]}px;width:${caixa[2]}px;height:${caixa[3]}px;right:auto;bottom:auto;border-radius:30px;box-shadow:0 0 0 2000px rgba(14,30,110,${.32 * esc})`;
      o.cur.style.transform = `translate(${e.cx ?? 1300}px,${e.cy ?? 800}px) scale(${1 - .14 * aperta})`;
      o.anel.style.left = (e.cx ?? 0) + 'px'; o.anel.style.top = (e.cy ?? 0) + 'px';
      o.anel.style.opacity = cl > 0 && cl < 1 ? 1 - cl : 0; o.anel.style.transform = `scale(${.3 + cl * 1.6})`;
    }
  };

  // ---------------------------------------------------------------- placa de capitulo em tela cheia
  O.placa = {
    criar(raiz, p) {
      const b = el(null, raiz);
      b.style.cssText = 'position:absolute;left:0;top:0;width:1920px;height:1080px';
      const sobre = el(null, b, p.sobre || '');
      sobre.style.cssText = 'position:absolute;left:0;width:1920px;top:370px;text-align:center;font:700 44px PPTitulo;letter-spacing:12px;color:#cfe0ff';
      const cx = el(null, b); cx.style.cssText = 'position:absolute;left:0;width:1920px;top:460px;display:flex;justify-content:center';
      const branco = el(null, cx);
      branco.style.cssText = 'height:168px;border-radius:42px;background:linear-gradient(#fff,#eef3ff);display:flex;align-items:center;gap:34px;padding:0 54px 0 34px;box-shadow:0 0 0 14px rgba(255,255,255,.14),0 0 0 30px rgba(255,255,255,.07),0 44px 80px rgba(0,8,60,.45);overflow:hidden;white-space:nowrap';
      const ic = PP.arte(104, 104, (c) => { c.fillStyle = PP.grad(c, 0, 0, 104, 104, ['#5b8cff', '#1f41d6']); PP.arredondado(c, 0, 0, 104, 104, 26); c.fill(); PP.glifo(c, p.glifo || 'raio', 52, 52, 62, '#fff', '#1f41d6'); });
      branco.appendChild(ic);
      const palavras = String(p.titulo || '').split(' ');
      const h = el(null, branco); h.style.cssText = 'display:flex;gap:22px;font:800 84px/120px PPTitulo;letter-spacing:-2px;color:#1d3fd0;overflow:hidden';
      const tam = Math.min(84, 1300 / Math.max(10, String(p.titulo || '').length) * 1.75); h.style.fontSize = tam + 'px';
      const ps = palavras.map(t => { const s = el(null, h, t); return s; });
      return { el: b, sobre, branco, ps };
    },
    desenhar(o, e) {
      const op = e.opacidade ?? 1;
      o.el.style.display = op <= .001 ? 'none' : '';
      if (op <= .001) return;
      o.el.style.opacity = op;
      o.el.style.transform = `translate(${(e.x ?? 960) - 960}px,${(e.y ?? 540) - 540}px) scale(${e.escala ?? 1})`;
      const a = clamp(e.entra ?? 1);
      o.branco.style.transform = `scale(${lerp(.55, 1, PP.E.volta(clamp(a * 1.7)))})`;
      o.sobre.style.opacity = clamp(a * 2 - .5); o.sobre.style.transform = `translateY(${lerp(40, 0, PP.E.sai(clamp(a * 1.5 - .2)))}px)`;
      o.ps.forEach((s, i) => { const k = PP.E.volta(clamp(a * (1.5 + o.ps.length * .2) - .35 - i * .2)); s.style.transform = `translateY(${lerp(140, 0, k)}px)`; });
    }
  };
})();

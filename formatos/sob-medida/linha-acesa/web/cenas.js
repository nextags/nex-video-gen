// Exemplo curto do estilo, para aprender a tecnica: APAGUE e escreva a cena do seu video.
// O que ele mostra: o desenho nasce na ordem fisica (chao, casa, caixa, cano, agua); a causa que todos supoem e mexida e nada
// muda; a causa certa se mexe e a agua responde 0,2 s depois; so a linha da resposta fica acesa.
NEX.cena('agua', 0, 6, raiz => {
  const { risca, pr, mix, E } = GIZ, emPe = NEX.H > NEX.W, q = (p, padrao) => NEX.quando(p, 1, padrao);
  const k = emPe ? .82 : 1, dx = emPe ? -430 : 0, dy = emPe ? 520 : 0;                    // o mesmo desenho cabe em pe e deitado
  const CANO = q('cano', 2.4), SOBE = q('altura', 3.7) - .34, CHAO = 940, LAJE = 552, XC = 1330, CH = [1080, 672];
  const tela = GIZ.tela(raiz, 1130 * k + dx, 640 * k + dy), { c } = tela;
  const textos = [
    GIZ.texto(raiz, 'la-titulo', emPe ? 100 : 132, emPe ? 240 : 108, [['De onde ', .4], ['vem ', .55], ['a força?', .7]]),
    GIZ.texto(raiz, 'la-rotulo', (emPe ? 1346 : 1366) * k + dx, 690 * k + dy, [['cano', CANO - .2]]),
    GIZ.texto(raiz, 'la-rotulo la-resposta', emPe ? 760 : 1648, emPe ? 470 : 366, [['altura', SOBE + .24]])];

  NEX.cenas.at(-1).quadro = t => {
    const base = 520 - 262 * pr(t, SOBE, .95, E.pousa), topo = base - 124;                // a caixa d'agua
    const grosso = 3 + 13 * pr(t, CANO - .2, .42, E.vai) * (1 - pr(t, CANO + .55, .35, E.vai));      // a hipotese errada, que volta atras
    const forca = pr(t, SOBE + .22, .8, E.sai);
    tela.limpa(); c.setTransform(k, 0, 0, k, dx, dy);
    const r = (d, ini, dur, w = 3.4, o = {}) => risca(c, d, { t, ini, dur, w, semente: Math.round(ini * 50) + w * 10, ...o });
    r(`M560 ${CHAO}H1800`, -.2, .9, 3.2, { a: .5 });
    r(`M830 ${CHAO}V${LAJE}H1500V${CHAO}`, .1, .7, 3.8);
    for (const d of [-1, 1]) {
      r(`M${XC + 74 * d} ${LAJE}V${base}`, .7, .14, 3.2, { a: .8, semente: 5 + d });      // os pes esticam: e a mesma peca
      r(`M${XC} ${base}H${XC + 90 * d}L${XC + 112 * d} ${topo}`, .82, .3, 4, { semente: 9 + d });
      const g = grosso * d; r(`M${XC + g} ${base}V${CH[1] - 30 + g}H${CH[0] + g}V${CH[1] - 4}`, 1.04, .4, 3, { semente: 12 + d });
    }
    r(`M${XC - 126} ${topo}H${XC + 126}`, 1.06, .22, 4);
    r(`M${CH[0] - 44} ${CH[1] + 14}Q${CH[0]} ${CH[1] - 26} ${CH[0] + 44} ${CH[1] + 14}Z`, 1.38, .2, 3.6);
    // a agua: queda, abertura e quantidade seguem a forca. E o que continua vivo no descanso
    for (let i = 0; t > 1.5 && i < 13; i++) {
      const u = i / 6 - 1; if (Math.abs(u) > .34 + forca * .8) continue;
      for (let j = 0; j < Math.round(mix(3, 7, forca)); j++) {
        const f = ((t - 1.5) * mix(1.15, 2.5, forca) + j / 8 + GIZ.ruido(i * 3.1, 3) * .5 + 1) % 1, y0 = CH[1] + 24, y = y0 + (CHAO - y0 - 6) * f, x = CH[0] + u * (30 + mix(16, 64, forca) * f);
        c.strokeStyle = `rgba(236,230,218,${mix(.5, .8, forca)})`; c.lineWidth = 3; c.lineCap = 'round';
        c.beginPath(); c.moveTo(x, y); c.lineTo(x + u * 4, Math.min(CHAO - 5, y + mix(13, 52, forca))); c.stroke();
      }
    }
    r(`M1356 740Q1420 728 1484 735`, CANO + .4, .22, 3.2, { a: .8 });                     // risca o nome da causa errada
    const ia = SOBE + .44;
    r(`M1570 ${CH[1]}H1610`, ia - .1, .12, 4, { acesa: 1 });
    r(`M1590 ${CH[1]}V${topo + 20}`, ia, .55, 4.6, { acesa: 1, curva: E.sai });
    r(`M1570 ${topo + 20}H1610`, ia + .46, .14, 4, { acesa: 1 });
    textos.forEach(f => f(t));
  };
});

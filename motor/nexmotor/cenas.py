"""Os tipos de cena. Cada funcao recebe o bloco do roteiro (com 'inicio', 'fim' e 'palavras') e o formato,
e devolve a lista de elementos animados. O texto sempre se ajusta sozinho para caber; quando nem assim cabe,
a cena registra um aviso (aparece no QA)."""
import math
from pathlib import Path

from PIL import Image, ImageDraw

from .desenho import (Din, El, brilho, caixa, colar, compor_texto, disco, elastico, fonte, lim, palavra_img,
                      sai_rapido, suave, traco)
from .util import L, cor, falhar, ler, no_projeto, norm, sem_emoji

AX0, AX1 = 110, 970                 # area util na horizontal
AY0 = 300                           # topo da area util
LARG = AX1 - AX0
CAMPOS = {
    'titulo': {'obrig': ['tela'], 'opc': ['rotulo', 'destaque']},
    'frase': {'obrig': ['tela'], 'opc': ['rotulo', 'destaque']},
    'lista': {'obrig': ['itens'], 'opc': ['titulo', 'marcador', 'destaque']},
    'numero': {'obrig': ['valor'], 'opc': ['prefixo', 'sufixo', 'rotulo', 'de', 'casas', 'tela']},
    'comparacao': {'obrig': ['antes', 'depois'], 'opc': ['titulo']},
    'grafico': {'obrig': ['valores'], 'opc': ['rotulos', 'titulo', 'prefixo', 'sufixo', 'casas']},
    'prova': {'obrig': ['texto'], 'opc': ['autor', 'estrelas']},
    'imagem': {'obrig': ['arquivo'], 'opc': ['tela', 'destaque']},
    'chat': {'obrig': ['mensagens'], 'opc': ['titulo']},
    'cta': {'obrig': ['tela'], 'opc': ['botao', 'sub', 'destaque']},
    'clipe': {'obrig': ['arquivo'], 'opc': ['ajuste']},
}


def base_y(t):
    """limite de baixo da area util: sobe quando ha legenda"""
    return 1250 if t['legenda'] else 1420


def caixa_alta(t, s):
    return s.upper() if t['maiusculas'] else s


def separar(texto, destaque=None):
    """'Seu anuncio *nao* e ruim' -> palavras + conjunto das destacadas (por *asteriscos* ou pela lista 'destaque')"""
    marc = {norm(d) for d in (destaque or [])}
    palavras, dest, dentro = [], [], False
    for bruto in sem_emoji(str(texto)).split():
        abre = bruto.startswith('*')
        fecha = bruto.rstrip('.,!?;:…').endswith('*')
        limpo = bruto.replace('*', '')
        if not limpo:
            continue
        d = dentro or abre or norm(limpo) in marc
        dentro = (dentro or abre) and not fecha
        palavras.append(limpo)
        dest.append(d)
    i = 0
    while i < len(palavras) - 1:          # 'R$' nunca fica sozinho no fim da linha
        if palavras[i] in ('R$', 'US$', '$', '€'):
            palavras[i:i + 2] = [palavras[i] + '\u00a0' + palavras[i + 1]]
            dest[i:i + 2] = [dest[i] or dest[i + 1]]
        i += 1
    return palavras, dest


def tempos_tela(palavras, bloco, ini=0.0, fim=0.82):
    """quando cada palavra da tela aparece: junto da mesma palavra falada; senao, espalhadas no bloco"""
    t0, t1 = bloco['inicio'], bloco['fim']
    faladas = bloco.get('palavras') or []
    n = len(palavras)
    padrao = [t0 + (t1 - t0) * (ini + (fim - ini) * (i / max(n, 1))) for i in range(n)]
    if not faladas:
        return padrao
    out, j, achou = [], 0, 0
    for i, p in enumerate(palavras):
        alvo, t = norm(p), None
        for k in range(j, len(faladas)):
            if alvo and norm(faladas[k]['p']) == alvo:
                t, j, achou = faladas[k]['i'], k + 1, achou + 1
                break
        out.append(t)
    if achou < max(1, n // 2):          # tela muito diferente da fala: espalha
        return padrao
    for i in range(n):                   # preenche os buracos entre vizinhos conhecidos
        if out[i] is None:
            ant = next((out[k] for k in range(i - 1, -1, -1) if out[k] is not None), t0)
            prox = next((out[k] for k in range(i + 1, n) if out[k] is not None), None)
            out[i] = ant + 0.12 if prox is None else ant + (prox - ant) / 2
    return [max(t0, min(x - 0.04, t1 - 0.25)) for x in out]


def momento(bloco, texto, k, n, ini=0.12, fim=0.85):
    """quando o item k de n aparece: na primeira palavra dele se ela for falada; senao, espalhado"""
    t0, t1 = bloco['inicio'], bloco['fim']
    padrao = t0 + (t1 - t0) * (ini + (fim - ini) * k / max(n, 1))
    chaves = [norm(w) for w in str(texto).replace('*', '').split() if len(norm(w)) > 3][:2]
    for f in bloco.get('palavras') or []:
        if chaves and norm(f['p']) == chaves[0] and f['i'] >= t0 + 0.05 * k:
            return max(t0, f['i'] - 0.06)
    return padrao


def bloco_texto(t, texto, x, y, larg, alt, tam_max, qual='f_texto', destaque=None, tempos=None, t0=0.0, alinh='centro',
                cor_txt=None, anim=None, passo=0.05, avisos=None, onde='', max_linhas=None, tam_min=34, realce=True):
    """monta um texto palavra por palavra dentro da caixa (x, y, larg, alt). Devolve (elementos, altura usada)."""
    nome, peso = t[qual]
    palavras, dest = separar(caixa_alta(t, texto) if qual != 'f_leve' else texto, destaque)
    if not palavras:
        return [], 0
    tam, linhas, larguras, alt_linha, coube = compor_texto(palavras, nome, larg, alt, tam_max, tam_min, peso,
                                                           max_linhas=max_linhas)
    if not coube and avisos is not None:
        avisos.append(f'texto longo demais em {onde or "uma cena"}: "{" ".join(palavras)[:60]}". Encurte o texto da tela.')
    f = fonte(nome, tam, peso)
    esp = f.getlength(' ')
    cor_txt = cor_txt or t['texto']
    anim = anim or t['anim']
    els, fundo_els, i = [], [], 0
    total = alt_linha * len(linhas)
    yy = y + max(0, (alt - total) / 2) if alinh != 'topo-esq' and alinh != 'topo' else y
    for ln, lw in zip(linhas, larguras):
        xx = x + (larg - lw) / 2 if alinh in ('centro', 'topo') else x
        for p in ln:
            quando = tempos[i] if tempos else t0 + passo * i
            d = dest[i] and realce
            lp = f.getlength(p)
            estilo = t['realce'] if d else None
            c = cor_txt
            if estilo in ('cor', 'brilho'):
                c = t['destaque']
            elif estilo == 'caixa':
                c = t['sobre_destaque']
            img, m = palavra_img(p, nome, tam, c, peso)
            sobe, desce = f.getmetrics()
            if estilo == 'caixa':
                bx = caixa(lp + tam * .34, (sobe + desce) * .98, tam * .14, t['destaque'])
                fundo_els.append(El(bx, xx - tam * .17, yy + (sobe + desce) * .02, quando, 'pop', 0.26))
            elif estilo == 'marca':
                bx = caixa(lp + tam * .16, (sobe + desce) * .46, 6, t['destaque'])
                fundo_els.append(El(bx, xx - tam * .08, yy + (sobe + desce) * .44, quando + 0.05, 'revela', 0.3))
            elif estilo == 'sublinha':
                w = lp + 12
                pts = [(6 + w * k / 14, 10 + 5 * math.sin(k * 1.7)) for k in range(15)]
                bx = traco(pts, t['destaque'], max(6, tam * .07), w + 12, 26)
                fundo_els.append(El(bx, xx - 6, yy + sobe + desce * .15, quando + 0.08, 'revela', 0.32))
            elif estilo == 'brilho':
                g = brilho(int(lp * 1.7 + 120), t['destaque'], 0.28)
                fundo_els.append(El(g, xx + lp / 2 - g.width / 2, yy + (sobe + desce) / 2 - g.height / 2, quando, 'fade', 0.4))
            els.append(El(img, xx - m, yy - m, quando, anim, 0.30 if anim != 'pop' else 0.26))
            xx += lp + esp
            i += 1
        yy += alt_linha
    return fundo_els + els, total


def rotulo_el(t, texto, y, t0):
    nome, peso = t['f_leve']
    txt = sem_emoji(str(texto)).upper()
    f = fonte(nome, 40, peso)
    w = f.getlength(txt)
    img, m = palavra_img(txt, nome, 40, t['sobre_destaque'], peso)
    cx = L / 2
    return [El(caixa(w + 56, 76, 38, t['destaque']), cx - w / 2 - 28, y, t0, 'fade', 0.3),
            El(img, cx - w / 2 - m, y + 12 - m, t0, 'fade', 0.3)]


# ---------------------------------------------------------------- cenas
def cena_texto(b, t, av, grande):
    t0 = b['inicio']
    y0, y1 = AY0, base_y(t)
    els = []
    if b.get('rotulo'):
        els += rotulo_el(t, b['rotulo'], y0 + 10, t0)
        y0 += 130
    palavras, _ = separar(b['tela'], b.get('destaque'))
    tm = tempos_tela(palavras, b)
    e, _h = bloco_texto(t, b['tela'], AX0, y0, LARG, y1 - y0, t['tam_titulo'] if grande else t['tam_frase'],
                        'f_titulo' if grande else 'f_texto', b.get('destaque'), tm, avisos=av,
                        onde=f'bloco {b["n"]} ({b["cena"]})', max_linhas=6 if grande else 8, tam_min=56 if grande else 44)
    return els + e


def marcador_img(t, tipo, k, d=84):
    if tipo == 'x':
        fundo, traco_cor = t['negativo'], '#FFFFFF'
    elif tipo == 'check':
        fundo, traco_cor = t['positivo'], '#FFFFFF' if t['id'] != 'neon' else t['sobre_destaque']
    else:
        fundo, traco_cor = t['destaque'], t['sobre_destaque']
    img = disco(d, fundo).copy()
    if tipo == 'numero':
        nome, peso = t['f_texto']
        n, m = palavra_img(str(k + 1), nome, int(d * .52), traco_cor, peso)
        f = fonte(nome, int(d * .52), peso)
        sobe, desce = f.getmetrics()
        img.alpha_composite(n, (int(d / 2 - f.getlength(str(k + 1)) / 2 - m), int(d / 2 - (sobe + desce) / 2 - m)))
    elif tipo == 'check':
        img.alpha_composite(traco([(d * .28, d * .52), (d * .44, d * .68), (d * .73, d * .34)], traco_cor, d * .11, d, d))
    elif tipo == 'x':
        img.alpha_composite(traco([(d * .32, d * .32), (d * .68, d * .68)], traco_cor, d * .11, d, d))
        img.alpha_composite(traco([(d * .68, d * .32), (d * .32, d * .68)], traco_cor, d * .11, d, d))
    else:
        img = disco(int(d * .4), fundo)
    return img


def cena_lista(b, t, av):
    itens = [str(i) for i in b['itens']][:6]
    if len(b['itens']) > 6:
        av.append(f'bloco {b["n"]}: a lista tem {len(b["itens"])} itens, so cabem 6. Divida em dois blocos.')
    t0 = b['inicio']
    y, y1 = AY0, base_y(t)
    els = []
    if b.get('titulo'):
        e, h = bloco_texto(t, b['titulo'], AX0, y, LARG, 300, int(t['tam_frase'] * .95), 'f_titulo', b.get('destaque'),
                           t0=t0, alinh='topo', avisos=av, onde=f'titulo da lista do bloco {b["n"]}', max_linhas=3)
        els += e
        y += h + 60
    n = len(itens)
    vao = 26
    alt_item = min(210, (y1 - y - vao * (n - 1)) / n)
    tipo = b.get('marcador', 'numero')
    d = 84 if tipo != 'ponto' else 34
    y += max(0, (y1 - y - (alt_item * n + vao * (n - 1))) / 2) if not b.get('titulo') else 0
    for k, it in enumerate(itens):
        tk = momento(b, it, k, n)
        mi = marcador_img(t, tipo, k)
        els.append(El(mi, AX0 + (84 - mi.width) / 2, y + (alt_item - mi.height) / 2, tk, 'pop', 0.28))
        e, _ = bloco_texto(t, it, AX0 + 84 + 34, y, LARG - 84 - 34, alt_item, int(t['tam_frase'] * .8), 'f_texto',
                           b.get('destaque'), t0=tk + 0.04, alinh='esq', passo=0.03, avisos=av,
                           onde=f'item {k + 1} da lista do bloco {b["n"]}', max_linhas=3, anim='esq' if t['anim'] == 'pop' else None)
        els += e
        y += alt_item + vao
    return els


def fmt_num(v, casas=0):
    s = f'{v:,.{casas}f}'
    return s.replace(',', '_').replace('.', ',').replace('_', '.')


def cena_numero(b, t, av):
    t0, t1 = b['inicio'], b['fim']
    try:
        alvo, de = float(b['valor']), float(b.get('de', 0))
    except (TypeError, ValueError):
        falhar(f'bloco {b["n"]}: "valor" da cena numero precisa ser um numero (sem R$ nem %). Use "prefixo" e "sufixo".')
    casas = int(b.get('casas', 0))
    pre, suf = str(b.get('prefixo', '')), str(b.get('sufixo', ''))
    nome, peso = t['f_titulo']
    final = pre + fmt_num(alvo, casas) + suf
    tam, *_ = compor_texto([final.replace(' ', ' ')], nome, LARG, 420, 330, 90, peso)
    f = fonte(nome, tam, peso)
    sobe, desce = f.getmetrics()
    y0, y1 = AY0, base_y(t)
    tem_rot = bool(b.get('rotulo') or b.get('tela'))
    bloco_h = sobe + desce + (190 if tem_rot else 0)
    yn = y0 + (y1 - y0 - bloco_h) / 2
    dur = max(0.5, min(1.5, (t1 - t0) * 0.55))
    larg_final = f.getlength(final)

    def desenha(q, tt, a, dx, dy):
        p = sai_rapido((tt - t0 - 0.1) / dur)
        txt = pre + fmt_num(de + (alvo - de) * p, casas) + suf
        img, m = palavra_img(txt, nome, tam, t['destaque'] if t['realce'] != 'caixa' else t['texto'], peso)
        esc = 1 + 0.06 * math.sin(lim((tt - t0 - 0.1 - dur) / 0.3) * math.pi)
        colar(q, img, L / 2 - larg_final / 2 - m + dx, yn - m + dy, a * lim((tt - t0) / 0.2), esc)

    els = [Din(desenha, t0)]
    if tem_rot:
        e, _ = bloco_texto(t, b.get('rotulo') or b['tela'], AX0, yn + sobe + desce + 20, LARG, 170, int(t['tam_frase'] * .7),
                           'f_texto', t0=t0 + 0.25, alinh='topo', avisos=av, onde=f'rotulo do numero do bloco {b["n"]}',
                           max_linhas=3, anim='fade')
        els += e
    return els


def cartao_img(t, w, h, borda=None, esp=4):
    return caixa(w, h, t['raio'], t['cartao'], borda or t['borda'], esp)


def cena_comparacao(b, t, av):
    t0, t1 = b['inicio'], b['fim']
    y, y1 = AY0, base_y(t)
    els = []
    if b.get('titulo'):
        e, h = bloco_texto(t, b['titulo'], AX0, y, LARG, 220, int(t['tam_frase'] * .85), 'f_titulo', t0=t0, alinh='topo',
                           avisos=av, onde=f'titulo da comparacao do bloco {b["n"]}', max_linhas=2)
        els += e
        y += h + 50
    vao = 40
    hc = (y1 - y - vao) / 2
    lados = [('antes', 'x', t['negativo'], t0 + 0.05), ('depois', 'check', t['positivo'], None)]
    for k, (chave, marc, c, tk) in enumerate(lados):
        dado = b[chave] if isinstance(b[chave], dict) else {'texto': str(b[chave])}
        if tk is None:
            tk = momento(b, dado.get('titulo') or dado.get('texto', ''), 1, 2, 0.1, 0.9)
            tk = max(tk, t0 + (t1 - t0) * 0.35)
        yy = y + k * (hc + vao)
        els.append(El(cartao_img(t, LARG, hc, c if k else None, 6 if k else 4), AX0, yy, tk, 'sobe', 0.34))
        mi = marcador_img(t, marc, 0, 76)
        els.append(El(mi, AX0 + 36, yy + 36, tk + 0.1, 'pop', 0.28))
        nome, peso = t['f_leve']
        rot = sem_emoji(str(dado.get('titulo') or ('Antes' if k == 0 else 'Depois'))).upper()
        ri, m = palavra_img(rot, nome, 40, t['apagado'] if t['id'] != 'pop' else '#555555', peso)
        els.append(El(ri, AX0 + 36 + 76 + 22 - m, yy + 36 + 14 - m, tk + 0.1, 'fade', 0.3))
        e, _ = bloco_texto(t, dado.get('texto', ''), AX0 + 44, yy + 140, LARG - 88, hc - 170, int(t['tam_frase'] * .78),
                           'f_texto', t0=tk + 0.14, alinh='esq', passo=0.03, cor_txt=t['texto_cartao'], avisos=av,
                           onde=f'cartao "{chave}" do bloco {b["n"]}', max_linhas=4, anim='fade',
                           realce=t['realce'] not in ('caixa',))
        els += e
    return els


def cena_grafico(b, t, av):
    t0, t1 = b['inicio'], b['fim']
    try:
        vals = [float(v) for v in b['valores']]
    except (TypeError, ValueError):
        falhar(f'bloco {b["n"]}: "valores" do grafico precisa ser uma lista de numeros.')
    if len(vals) < 2:
        falhar(f'bloco {b["n"]}: o grafico precisa de pelo menos 2 valores.')
    y, y1 = AY0, base_y(t)
    els = []
    if b.get('titulo'):
        e, h = bloco_texto(t, b['titulo'], AX0, y, LARG, 200, int(t['tam_frase'] * .8), 'f_texto', t0=t0, alinh='topo-esq',
                           avisos=av, onde=f'titulo do grafico do bloco {b["n"]}', max_linhas=2, cor_txt=t['apagado'])
        els += e
        y += h + 20
    nome, peso = t['f_titulo']
    pre, suf, casas = str(b.get('prefixo', '')), str(b.get('sufixo', '')), int(b.get('casas', 0))
    final = pre + fmt_num(vals[-1], casas) + suf
    tam, *_ = compor_texto([final.replace(' ', ' ')], nome, LARG, 240, 210, 80, peso)
    f = fonte(nome, tam, peso)
    sobe, desce = f.getmetrics()
    yn = y
    gy0, gy1 = y + sobe + desce + 50, y1 - 70
    gw, gh = LARG, gy1 - gy0
    vmax, vmin = max(vals), min(0.0, min(vals))
    faixa = (vmax - vmin) or 1.0
    pts = [(gw * i / (len(vals) - 1), gh - gh * (v - vmin) / faixa) for i, v in enumerate(vals)]
    fino = []                                  # curva suavizada (Catmull-Rom)
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s in range(16):
            u = s / 16
            fino.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u
                                     + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in (0, 1)))
    fino.append(pts[-1])
    fino = [(x, min(max(yv, 0), gh)) for x, yv in fino]
    linha = traco([(x + 12, yv + 12) for x, yv in fino], t['destaque'], 12, gw + 24, gh + 24)
    eixo = caixa(gw, 4, 2, t['borda'])
    dur = max(0.8, min(2.2, (t1 - t0) * 0.6))
    ponta = disco(40, t['destaque'], t['fundo'] if not t.get('rodizio') else '#FFFFFF', 6)
    rot = b.get('rotulos') or []
    nl, pl = t['f_leve']
    for i, r in enumerate(rot[:len(vals)]):
        if len(rot) > 7 and i % 2:
            continue
        ri, m = palavra_img(sem_emoji(str(r)), nl, 34, t['apagado'], pl)
        fx = fonte(nl, 34, pl).getlength(str(r))
        x = AX0 + gw * i / (len(vals) - 1) - fx / 2
        els.append(El(ri, min(max(x, AX0), AX1 - fx) - m, gy1 + 16 - m, t0 + 0.1, 'fade', 0.3))

    def desenha(q, tt, a, dx, dy):
        p = suave((tt - t0 - 0.15) / dur)
        colar(q, eixo, AX0 + dx, gy1 + dy, a * lim((tt - t0) / 0.2))
        colar(q, linha, AX0 - 12 + dx, gy0 - 12 + dy, a, corte=(12 + gw * p) / (gw + 24))
        k = p * (len(fino) - 1)
        i0 = min(int(k), len(fino) - 2)
        fr = k - i0
        px = fino[i0][0] + (fino[i0 + 1][0] - fino[i0][0]) * fr
        py = fino[i0][1] + (fino[i0 + 1][1] - fino[i0][1]) * fr
        colar(q, ponta, AX0 + px - 20 + dx, gy0 + py - 20 + dy, a * lim((tt - t0) / 0.2))
        v = vmin + (gh - py) / gh * faixa if p < 1 else vals[-1]
        img, m = palavra_img(pre + fmt_num(v, casas) + suf, nome, tam, t['texto'], peso)
        colar(q, img, AX0 - m + dx, yn - m + dy, a * lim((tt - t0) / 0.2))

    return els + [Din(desenha, t0)]


def estrela(d, cor_hex):
    k = 3
    img = Image.new('RGBA', (d * k, d * k), (0, 0, 0, 0))
    c = d * k / 2
    pts = []
    for i in range(10):
        r = c * (0.96 if i % 2 == 0 else 0.42)
        ang = -math.pi / 2 + i * math.pi / 5
        pts.append((c + r * math.cos(ang), c + r * math.sin(ang)))
    ImageDraw.Draw(img).polygon(pts, fill=cor(cor_hex))
    return img.resize((d, d), Image.LANCZOS)


def cena_prova(b, t, av):
    t0 = b['inicio']
    y0, y1 = AY0, base_y(t)
    hc = min(820, y1 - y0)
    yy = y0 + (y1 - y0 - hc) / 2
    els = [El(cartao_img(t, LARG, hc), AX0, yy, t0, 'sobe', 0.36)]
    nome, peso = t['f_titulo']
    aspas, m = palavra_img('“', nome, 220, t['destaque'] if t['id'] != 'pop' else '#111111', peso)
    els.append(El(aspas, AX0 + 44 - m, yy + 10 - m, t0 + 0.1, 'fade', 0.3))
    n = int(lim(float(b.get('estrelas', 0)), 0, 5))
    base = 0
    if b.get('autor'):
        nl, pl = t['f_leve']
        ai, m2 = palavra_img('— ' + sem_emoji(str(b['autor'])), nl, 38, t['apagado'] if t['id'] != 'pop' else '#555555', pl)
        els.append(El(ai, AX0 + 52 - m2, yy + hc - 100 - m2, t0 + 0.5, 'fade', 0.3))
        base += 80
    if n:
        est = estrela(54, '#FFB400')
        for i in range(n):
            els.append(El(est, AX0 + 52 + i * 62, yy + hc - 100 - base - 30, t0 + 0.35 + i * 0.07, 'pop', 0.26))
        base += 80
    e, _ = bloco_texto(t, b['texto'], AX0 + 52, yy + 190, LARG - 104, hc - 250 - base, int(t['tam_frase'] * .8), 'f_texto',
                       t0=t0 + 0.2, alinh='esq', passo=0.035, cor_txt=t['texto_cartao'], avisos=av,
                       onde=f'depoimento do bloco {b["n"]}', max_linhas=7, anim='fade', realce=False)
    return els + e


def cena_imagem(b, t, av, pasta):
    t0, t1 = b['inicio'], b['fim']
    arq = no_projeto(pasta, str(b['arquivo']))
    if not arq.exists():
        falhar(f'bloco {b["n"]}: a imagem "{b["arquivo"]}" nao esta na pasta do projeto ({pasta}). '
               f'Coloque o arquivo la (ex.: midia/produto.png) ou troque o tipo da cena.')
    try:
        foto = Image.open(arq).convert('RGBA')
    except Exception:
        falhar(f'bloco {b["n"]}: nao consegui abrir "{arq.name}" como imagem. Use PNG ou JPG.')
    y0, y1 = AY0, base_y(t)
    tem_txt = bool(b.get('tela'))
    hi = (y1 - y0) - (260 if tem_txt else 0)
    k = max(LARG / foto.width, hi / foto.height) * 1.08
    foto = foto.resize((int(foto.width * k), int(foto.height * k)), Image.LANCZOS)
    masc = caixa(LARG, int(hi), t['raio'], '#FFFFFF').getchannel('A')
    moldura = caixa(LARG, int(hi), t['raio'], None, t['borda'], 4)

    def desenha(q, tt, a, dx, dy):
        p = lim((tt - t0) / max(t1 - t0, 0.1))
        ox = (foto.width - LARG) / 2 + (foto.width - LARG) * 0.3 * (p - 0.5)
        oy = (foto.height - hi) / 2 - (foto.height - hi) * 0.3 * (p - 0.5)
        rec = foto.crop((int(ox), int(oy), int(ox) + LARG, int(oy) + int(hi)))
        rec.putalpha(masc)
        colar(q, rec, AX0 + dx, y0 + dy, a * suave((tt - t0) / 0.3))
        colar(q, moldura, AX0 + dx, y0 + dy, a * suave((tt - t0) / 0.3))

    els = [Din(desenha, t0)]
    if tem_txt:
        palavras, _ = separar(b['tela'], b.get('destaque'))
        e, _ = bloco_texto(t, b['tela'], AX0, y0 + hi + 30, LARG, 230, int(t['tam_frase'] * .85), 'f_texto', b.get('destaque'),
                           tempos_tela(palavras, b), avisos=av, onde=f'legenda da imagem do bloco {b["n"]}', max_linhas=3)
        els += e
    return els


def cena_chat(b, t, av):
    msgs = b['mensagens'][:5]
    if len(b['mensagens']) > 5:
        av.append(f'bloco {b["n"]}: a conversa tem {len(b["mensagens"])} mensagens, so cabem 5.')
    t0 = b['inicio']
    y, y1 = AY0, base_y(t)
    els = []
    if b.get('titulo'):
        e, h = bloco_texto(t, b['titulo'], AX0, y, LARG, 180, int(t['tam_frase'] * .8), 'f_titulo', t0=t0, alinh='topo',
                           avisos=av, onde=f'titulo da conversa do bloco {b["n"]}', max_linhas=2)
        els += e
        y += h + 50
    n = len(msgs)
    vao = 30
    hm = min(260, (y1 - y - vao * (n - 1)) / n)
    nome, peso = t['f_leve']
    wmax = LARG * 0.84
    prontos = []
    for k, mg in enumerate(msgs):
        mg = mg if isinstance(mg, dict) else {'texto': str(mg)}
        palavras, _ = separar(mg.get('texto', ''))
        tam, linhas, larguras, alt_linha, coube = compor_texto(palavras, nome, wmax - 80, hm - 50, 56, 32, peso, 1.2)
        if not coube:
            av.append(f'mensagem {k + 1} do bloco {b["n"]} e longa demais para um balao. Encurte.')
        prontos.append((mg, tam, linhas, alt_linha, max(larguras) + 80, alt_linha * len(linhas) + 50))
    y += max(0, (y1 - y - sum(p[5] for p in prontos) - vao * (n - 1)) / 2)
    for k, (mg, tam, linhas, alt_linha, bw, bh) in enumerate(prontos):
        meu = str(mg.get('de', 'eles')).lower() in ('eu', 'voce', 'você', 'marca', 'direita')
        x = AX1 - bw if meu else AX0
        tk = momento(b, mg.get('texto', ''), k, n, 0.05, 0.85)
        fundo = t['destaque'] if meu else t['cartao']
        ctxt = t['sobre_destaque'] if meu else t['texto_cartao']
        els.append(El(caixa(bw, bh, 40, fundo, None if meu else t['borda'], 0 if meu else 3), x, y, tk, 'pop', 0.3))
        f = fonte(nome, tam, peso)
        yy = y + 25
        for ln in linhas:
            xx = x + 40
            for p in ln:
                img, m = palavra_img(p, nome, tam, ctxt, peso)
                els.append(El(img, xx - m, yy - m, tk + 0.08, 'fade', 0.2))
                xx += f.getlength(p) + f.getlength(' ')
            yy += alt_linha
        y += bh + vao
    return els


def cena_cta(b, t, av):
    t0 = b['inicio']
    y0, y1 = AY0, base_y(t)
    tem_botao = bool(b.get('botao'))
    alt_txt = (y1 - y0) - (360 if tem_botao else 0) - (110 if b.get('sub') else 0)
    palavras, _ = separar(b['tela'], b.get('destaque'))
    els, h = bloco_texto(t, b['tela'], AX0, y0, LARG, alt_txt, int(t['tam_titulo'] * .82), 'f_titulo', b.get('destaque'),
                         tempos_tela(palavras, b, 0, 0.5), avisos=av, onde=f'CTA do bloco {b["n"]}', max_linhas=5)
    y = y0 + alt_txt
    if tem_botao:
        nome, peso = t['f_texto']
        txt = caixa_alta(t, sem_emoji(str(b['botao'])))
        tam, *_ = compor_texto([txt.replace(' ', ' ')], nome, LARG - 160, 120, 72, 36, peso)
        f = fonte(nome, tam, peso)
        sobe, desce = f.getmetrics()
        bw, bh = f.getlength(txt) + 150, 170
        claro = t['id'] == 'pop'
        bt = caixa(bw, bh, bh / 2, t['cartao'] if claro else t['destaque'], t['borda'] if claro else None, 6 if claro else 0).copy()
        li, m = palavra_img(txt, nome, tam, '#111111' if claro else t['sobre_destaque'], peso)
        bt.alpha_composite(li, (int(bw / 2 - f.getlength(txt) / 2 - m), int(bh / 2 - (sobe + desce) / 2 - m)))
        tb = t0 + max(0.3, (b['fim'] - t0) * 0.4)
        seta = traco([(30, 10), (30, 90), (8, 66), (30, 90), (52, 66)], t['texto'], 10, 60, 100)

        def desenha(q, tt, a, dx, dy, yb=y):
            e = elastico((tt - tb) / 0.4)
            pulso = 1 + 0.035 * math.sin((tt - tb) * 5.2)
            colar(q, bt, L / 2 - bw / 2 + dx, yb + 150 + dy, a * lim((tt - tb) / 0.15), (0.6 + 0.4 * e) * pulso)
            colar(q, seta, L / 2 - 30 + dx, yb + 20 + 14 * math.sin((tt - tb) * 6) + dy, a * lim((tt - tb) / 0.25))

        els.append(Din(desenha, tb))
        y += 360
    if b.get('sub'):
        e, _ = bloco_texto(t, b['sub'], AX0, y, LARG, 100, 42, 'f_leve', t0=t0 + (b['fim'] - t0) * 0.55, alinh='topo',
                           cor_txt=t['apagado'], avisos=av, onde=f'linha pequena do CTA do bloco {b["n"]}', max_linhas=2,
                           anim='fade', realce=False)
        els += e
    return els


def cena_clipe(b, t, av, pasta):
    """um video (ex.: clipe de um motor de animacao) em tela cheia durante o bloco"""
    import hashlib
    import subprocess
    t0, t1 = b['inicio'], b['fim']
    arq = no_projeto(pasta, str(b['arquivo']))
    if not arq.exists():
        falhar(f'bloco {b["n"]}: o clipe "{b["arquivo"]}" nao esta na pasta do projeto. Gere o clipe (nex.py rapido) ou corrija o caminho.')
    chave = hashlib.sha1(f'{arq}{arq.stat().st_mtime}{arq.stat().st_size}'.encode()).hexdigest()[:10]
    dest = no_projeto(pasta, f'saida/.clipes/{chave}', escrita=True)
    if not list(dest.glob('f_*.jpg')):
        dest.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(arq), '-vf',
                            f'fps=30,scale={L}:1920:force_original_aspect_ratio=increase,crop={L}:1920', '-q:v', '3',
                            str(dest / 'f_%05d.jpg')], capture_output=True)
        if r.returncode != 0:
            falhar(f'bloco {b["n"]}: nao consegui ler o clipe "{arq.name}":\n' + r.stderr.decode(errors='replace')[-400:])
    quadros = sorted(dest.glob('f_*.jpg'))
    n = len(quadros)
    dur_clipe, dur_bloco = n / 30, max(t1 - t0, 0.1)
    modo = b.get('ajuste') or ('esticar' if 0.6 <= dur_clipe / dur_bloco <= 1.7 else 'parar')
    if modo not in ('esticar', 'parar', 'repetir', 'fala'):
        falhar(f'bloco {b["n"]}: "ajuste" pode ser esticar, parar, repetir ou fala')
    ini = t0
    if modo == 'fala':          # pessoa falando: velocidade original, contada do comeco do audio daquela parte
        inicios = ler(Path(pasta) / 'audio' / 'partes.json', padrao={}).get('inicios', {})
        parte = b.get('parte') if b.get('parte') in inicios or len(inicios) != 1 else next(iter(inicios))      # roteiro livre: uma parte so
        if parte not in inicios:
            falhar(f'bloco {b["n"]}: "ajuste": "fala" precisa do som do clipe importado como voz da parte: '
                   f'nex.py audio <projeto> {b["arquivo"]} --parte {b.get("parte", "body")}')
        ini = inicios[parte]
    if modo == 'parar' and dur_clipe > dur_bloco * 1.15:
        av.append(f'bloco {b["n"]}: o clipe tem {dur_clipe:.1f}s e a fala {dur_bloco:.1f}s; o fim do clipe nao aparece. '
                  f'Use "ajuste": "esticar" ou alongue a fala.')
    cache = {}

    def desenha(q, tt, a, dx, dy):
        p = tt - ini
        i = int(p / dur_bloco * (n - 1)) if modo == 'esticar' else int(p * 30) % n if modo == 'repetir' else min(int(p * 30 + 1e-6), n - 1)
        i = max(0, min(i, n - 1))
        if i not in cache:
            cache.clear()
            cache[i] = Image.open(quadros[i]).convert('RGB')
        q.paste(cache[i], (0, 0))

    return [Din(desenha, t0)]


def sons_dos_clipes(pasta, blocos):
    """o audio dos blocos de cena "clipe", com o mesmo corte e velocidade da imagem. Ficam de fora os com "som": false e os com
    "ajuste": "fala", em que o som do clipe ja e a voz do projeto."""
    from .decupagem import info
    narracao = (Path(pasta) / 'audio' / 'voz.wav').exists()
    out = []
    for b in blocos:
        if b.get('cena') != 'clipe' or b.get('som', True) is False or b.get('ajuste') == 'fala':
            continue
        arq = no_projeto(pasta, str(b.get('arquivo')))
        if not arq.exists():
            continue
        inf = info(arq)
        if not inf['audio']:
            continue
        dur_clipe, dur_bloco = inf['duracao'], max(b['fim'] - b['inicio'], 0.1)
        modo = b.get('ajuste') or ('esticar' if 0.6 <= dur_clipe / dur_bloco <= 1.7 else 'parar')
        if modo == 'parar' and not narracao and dur_clipe > dur_bloco + 1.0:
            falhar(f'bloco {b["n"]}: o som do clipe tem {dur_clipe:.1f}s e a cena {dur_bloco:.1f}s; a fala seria cortada. '
                   'Use "ajuste": "esticar", de um "dur" maior ao bloco ou descarte com "som": false.')
        vel = dur_clipe / dur_bloco if modo == 'esticar' else 1.0
        out.append({'arq': arq, 't': b['inicio'], 'vel': vel, 'dur': dur_bloco if modo != 'parar' else min(dur_clipe, dur_bloco),
                    'rep': modo == 'repetir'})
    return out


def montar(b, t, av, pasta):
    """devolve os elementos da cena do bloco b"""
    tipo = b.setdefault('cena', 'frase')
    if tipo not in CAMPOS:
        falhar(f'bloco {b["n"]}: tipo de cena "{tipo}" nao existe. Tipos: {", ".join(CAMPOS)}')
    if tipo == 'titulo':
        return cena_texto(b, t, av, True)
    if tipo == 'frase':
        return cena_texto(b, t, av, False)
    if tipo == 'imagem':
        return cena_imagem(b, t, av, pasta)
    if tipo == 'clipe':
        return cena_clipe(b, t, av, pasta)
    return {'lista': cena_lista, 'numero': cena_numero, 'comparacao': cena_comparacao, 'grafico': cena_grafico,
            'prova': cena_prova, 'chat': cena_chat, 'cta': cena_cta}[tipo](b, t, av)

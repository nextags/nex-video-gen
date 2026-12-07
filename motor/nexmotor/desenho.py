"""Primitivas de desenho: fontes, texto que se ajusta, formas com borda lisa, animacao e colagem."""
import functools
import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .util import FONTES, cor, falhar


# ---------- curvas ----------
def lim(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def suave(x):                       # entra e sai devagar
    x = lim(x)
    return x * x * (3 - 2 * x)


def sai_rapido(x):                  # chega rapido e freia (easeOutCubic)
    x = lim(x)
    return 1 - (1 - x) ** 3


def elastico(x):                    # passa um pouco do ponto e volta (easeOutBack)
    x = lim(x)
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ---------- fontes e texto ----------
@functools.lru_cache(maxsize=512)
def fonte(nome, tam, peso=None):
    caminho = FONTES / nome
    if not caminho.exists():
        falhar(f'fonte nao encontrada: {caminho}. A pasta motor/fontes veio inteira?')
    f = ImageFont.truetype(str(caminho), int(tam))
    if peso:
        try:
            f.set_variation_by_axes([peso])
        except OSError:
            pass
    return f


@functools.lru_cache(maxsize=4096)
def palavra_img(txt, nome, tam, cor_hex, peso=None, contorno=0, cor_contorno='#000000'):
    """uma palavra numa imagem transparente, com a altura da linha inteira (para alinhar pela base)"""
    f = fonte(nome, tam, peso)
    sobe, desce = f.getmetrics()
    m = contorno + 4
    larg = int(math.ceil(f.getlength(txt))) + 2 * m
    img = Image.new('RGBA', (max(larg, 2), sobe + desce + 2 * m), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((m, m), txt, font=f, fill=cor(cor_hex), stroke_width=contorno,
                             stroke_fill=cor(cor_contorno))
    return img, m


def quebrar(palavras, f, larg_max):
    esp = f.getlength(' ')
    linhas, atual, w = [], [], 0.0
    for p in palavras:
        lp = f.getlength(p)
        if atual and w + esp + lp > larg_max:
            linhas.append(atual)
            atual, w = [p], lp
        else:
            w = lp if not atual else w + esp + lp
            atual.append(p)
    if atual:
        linhas.append(atual)
    return linhas


def compor_texto(palavras, nome, larg_max, alt_max, tam_max, tam_min=34, peso=None, entrelinha=1.12, max_linhas=None):
    """acha o maior tamanho de letra em que o texto cabe. Devolve (tam, linhas, larguras, alt_linha, coube)"""
    tam = int(tam_max)
    while True:
        f = fonte(nome, tam, peso)
        linhas = quebrar(palavras, f, larg_max)
        sobe, desce = f.getmetrics()
        alt_linha = (sobe + desce) * entrelinha
        larguras = [sum(f.getlength(p) for p in ln) + f.getlength(' ') * (len(ln) - 1) for ln in linhas]
        cabe = (max(larguras, default=0) <= larg_max and alt_linha * len(linhas) <= alt_max
                and (max_linhas is None or len(linhas) <= max_linhas))
        if cabe or tam <= tam_min:
            return tam, linhas, larguras, alt_linha, cabe
        tam = max(tam_min, int(tam * 0.93))


# ---------- formas ----------
@functools.lru_cache(maxsize=512)
def caixa(w, h, raio, preench, borda=None, esp=0, alfa=255):
    """retangulo arredondado desenhado em 3x e reduzido: borda lisa"""
    w, h = max(2, int(w)), max(2, int(h))
    k = 3
    img = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(min(raio, w / 2, h / 2) * k)
    d.rounded_rectangle([0, 0, w * k - 1, h * k - 1], r, fill=cor(preench, alfa) if preench else None,
                        outline=cor(borda) if borda else None, width=int(esp * k))
    return img.resize((w, h), Image.LANCZOS)


@functools.lru_cache(maxsize=128)
def disco(d, preench, borda=None, esp=0):
    return caixa(d, d, d, preench, borda, esp)


@functools.lru_cache(maxsize=64)
def brilho(d, cor_hex, forca=0.6):
    """mancha de luz borrada, para fundos"""
    p = max(8, d // 8)
    img = Image.new('RGBA', (p, p), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse([p * .2, p * .2, p * .8, p * .8], fill=cor(cor_hex, int(255 * forca)))
    return img.filter(ImageFilter.GaussianBlur(p * .16)).resize((d, d), Image.BICUBIC)


def traco(pontos, cor_hex, esp, w, h):
    """linha grossa com pontas redondas, lisa (desenha em 2x)"""
    k = 2
    img = Image.new('RGBA', (int(w * k), int(h * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(x * k, y * k) for x, y in pontos]
    if len(pts) > 1:
        d.line(pts, fill=cor(cor_hex), width=int(esp * k), joint='curve')
    r = esp * k / 2
    for x, y in (pts[0], pts[-1]) if pts else ():
        d.ellipse([x - r, y - r, x + r, y + r], fill=cor(cor_hex))
    return img.resize((int(w), int(h)), Image.LANCZOS)


def sombra_de(img, desloc=10, borrao=18, alfa=90):
    """sombra macia de uma imagem com transparencia"""
    m = borrao * 2
    s = Image.new('RGBA', (img.width + 2 * m, img.height + 2 * m), (0, 0, 0, 0))
    preto = Image.new('RGBA', img.size, (0, 0, 0, alfa))
    s.paste(preto, (m, m + desloc), img.getchannel('A'))
    return s.filter(ImageFilter.GaussianBlur(borrao)), m


# ---------- colagem ----------
def colar(quadro, img, x, y, alfa=1.0, escala=1.0, corte=None):
    """cola img (RGBA) no quadro (RGB). corte=(0..1) revela da esquerda para a direita"""
    if alfa <= 0.004:
        return
    if corte is not None:
        larg = int(img.width * lim(corte))
        if larg < 1:
            return
        img = img.crop((0, 0, larg, img.height))
    if abs(escala - 1.0) > 0.004:
        nw, nh = max(1, int(img.width * escala)), max(1, int(img.height * escala))
        x -= (nw - img.width) / 2
        y -= (nh - img.height) / 2
        img = img.resize((nw, nh), Image.BILINEAR)
    if alfa < 0.996:
        a = img.getchannel('A').point(lambda v, k=alfa: int(v * k))
        quadro.paste(img, (int(round(x)), int(round(y))), a)
    else:
        quadro.paste(img, (int(round(x)), int(round(y))), img)


class El:
    """um elemento da cena: imagem + posicao final + quando e como entra"""

    def __init__(self, img, x, y, t0=0.0, anim='sobe', dur=0.32):
        self.img, self.x, self.y, self.t0, self.anim, self.dur = img, x, y, t0, anim, dur

    def desenhar(self, quadro, t, alfa_g=1.0, dx=0.0, dy=0.0):
        if t < self.t0:
            return
        p = (t - self.t0) / self.dur if self.dur > 0 else 1.0
        a, x, y, esc, corte = alfa_g, self.x + dx, self.y + dy, 1.0, None
        if p < 1.0:
            an = self.anim
            if an == 'sobe':
                e = sai_rapido(p); a *= lim(p * 2.2); y += 46 * (1 - e)
            elif an == 'pop':
                e = elastico(p); a *= lim(p * 3); esc = 0.55 + 0.45 * e
            elif an == 'fade':
                a *= suave(p)
            elif an == 'esq':
                e = sai_rapido(p); a *= lim(p * 2.2); x -= 90 * (1 - e)
            elif an == 'dir':
                e = sai_rapido(p); a *= lim(p * 2.2); x += 90 * (1 - e)
            elif an == 'revela':
                corte = sai_rapido(p)
            elif an == 'cai':
                e = elastico(p); a *= lim(p * 3); y -= 60 * (1 - e)
        colar(quadro, self.img, x, y, a, esc, corte)


class Din:
    """elemento desenhado a cada quadro por uma funcao f(quadro, t, alfa, dx, dy)"""

    def __init__(self, f, t0=0.0):
        self.f, self.t0 = f, t0

    def desenhar(self, quadro, t, alfa_g=1.0, dx=0.0, dy=0.0):
        if t >= self.t0:
            self.f(quadro, t, alfa_g, dx, dy)

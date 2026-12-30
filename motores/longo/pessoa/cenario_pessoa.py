"""O lugar atras da pessoa quando o fundo da gravacao e trocado: uma sala so no video inteiro.
Aqui a foto vira fundo de verdade: desfoque de lente, preto e granulado iguais aos da gravacao e a luz do mesmo lado do rosto.
A cor padrao e luz laranja, que manda, e azul-marinho so no canto da sombra ("cores" no catalogo; a marca pode ter as dela).
As salas do catalogo (cenarios/cenarios.json) ja vem com desfoque, luz e cor prontos, em dois formatos: o motor escolhe o formato pela saida,
o lado do abajur pela luz que ja existe no rosto e a sala aberta quando a pessoa aparece menor no quadro.
Para somar um cenario, ponha a imagem na pasta e uma linha no arquivo."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

PASTA = Path(__file__).resolve().parent / 'cenarios'
SEM_SALA = {'original': 'o fundo da propria gravacao', 'tema': 'a cor do tema da cena'}
GRAOS = 8                                        # versoes do fundo, cada uma com um granulado: o palco alterna a cada quadro
LONGE = .183                                     # rosto menor que isto (parte do lado maior do quadro): a sala aberta combina mais
RAIO = 40                                        # raio do desfoque com --desfoque 1, em px de uma tela de 1080 de altura
Y = np.array([.2126, .7152, .0722], np.float32)


def catalogo():
    return json.loads((PASTA / 'cenarios.json').read_text(encoding='utf-8'))


def achar(nome=None):
    """ficha do cenario: nada escolhido = o padrao do catalogo; aceita nome, arquivo de imagem, original ou tema"""
    cat = catalogo()
    nome = str(nome or cat['padrao'])
    if nome in SEM_SALA:
        return {'nome': nome}
    for c in cat['cenarios']:
        if c['nome'] == nome:
            return {**c, 'arquivo': str(PASTA / c['arquivo'])}
    p = Path(nome).expanduser()
    if p.is_file():
        return {'nome': p.stem, 'arquivo': str(p.resolve()), 'luz': None, 'origem': 'imagem da pessoa'}
    raise ValueError(f'nao achei o cenario "{nome}". Use: {", ".join(c["nome"] for c in cat["cenarios"])}, original, tema ou o caminho de uma imagem')


def escolher(ficha, w, h, luz_rosto=None, rosto=None):
    """a sala que combina com esta gravacao -> (ficha com o arquivo certo, espelhar). rosto: [x, y, w, h] no quadro de saida, em fracao"""
    if not ficha.get('pronta'):
        return ficha, False
    cat = [c for c in catalogo()['cenarios'] if c.get('pronta')]
    c = next(c for c in cat if c['nome'] == ficha['nome'])
    if c['nome'] == catalogo()['padrao']:                                           # sem pedido: ela decide sozinha
        lado = luz_rosto or ('esquerda' if rosto and rosto[0] + rosto[2] / 2 > .62 else c['luz'])       # luz de frente: o abajur fica onde sobra espaco
        longe = bool(rosto) and max(rosto[2] * w, rosto[3] * h) / max(w, h) < LONGE
        c = next((x for x in cat if bool(x.get('aberta')) == longe and x['luz'] == lado), None) or next(x for x in cat if bool(x.get('aberta')) == longe)
    else:
        lado = c['luz']
    em_pe = w < h and c.get('em_pe')
    return {**ficha, **c, 'cores': ficha.get('cores'), 'arquivo': str(PASTA / (c['em_pe'] if em_pe else c['arquivo'])), 'abajur': c['abajur_em_pe' if em_pe else 'abajur']}, lado != c['luz']


def mostrar_abajur(abajur, rosto, w, h):
    """a parte da sala que aparece, em fracao [x, y, lado]: inteira, ou um pouco mais perto se o corpo estiver na frente do abajur"""
    if not rosto or not abajur:
        return 0.0, 0.0, 1.0
    x, y, rw, rh = rosto
    cx = x + rw / 2
    u, v = np.meshgrid(np.linspace(abajur[0], abajur[2], 9), np.linspace(abajur[1], abajur[3], 9))
    melhor, menor = (0.0, 0.0, 1.0), 9.0
    for z in (1.0, 1.08, 1.16, 1.24, 1.32):
        folga = 1 - 1 / z
        for x0 in np.linspace(0, folga, 1 if z == 1 else 5):
            for y0 in np.linspace(0, folga, 1 if z == 1 else 5):
                p, q = (u - x0) * z, (v - y0) * z
                atras = (np.hypot((p - cx) / (rw * .78), (q - y - rh * .35) / (rh * 1.05)) < 1) | ((q > y + rh * 1.35) & (np.abs(p - cx) < rw * 1.3))
                fora = (p < .02) | (p > .98)
                custo = 2 * float((atras | fora).mean()) + (z - 1) * .9 + .1 * abs(y0 - folga / 2)
                if custo < menor - 1e-6:
                    melhor, menor = (float(x0), float(y0), 1 / z), custo
    return melhor


def lado_da_luz(x):
    """de que lado a imagem (HxWx3, 0..1) e mais clara; None se for parelha"""
    l = x @ Y
    t = max(1, l.shape[1] // 3)
    e, d = float(np.percentile(l[:, :t], 95)), float(np.percentile(l[:, -t:], 95))
    return None if abs(e - d) < .06 * max(e, d, .01) else 'esquerda' if e > d else 'direita'


def _lente(x, r):
    """desfoque de lente (disco), somado em luz linear: ponto claro vira bolha, como na camera"""
    if r < .5:
        return x
    n = int(np.ceil(r))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    k = np.clip(r + .5 - np.hypot(xx, yy), 0, 1)
    k /= k.sum()
    p = np.pad(x ** 2.2, ((n, n), (n, n), (0, 0)), mode='reflect')
    h, w = p.shape[0] + 2 * n, p.shape[1] + 2 * n
    K = np.fft.rfft2(k, (h, w))
    y = np.stack([np.fft.irfft2(np.fft.rfft2(p[..., c], (h, w)) * K, (h, w)) for c in range(3)], axis=2)
    return np.clip(y[2 * n:2 * n + x.shape[0], 2 * n:2 * n + x.shape[1]], 0, 1).astype(np.float32) ** (1 / 2.2)


def _rgb(cor):
    c = str(cor).lstrip('#')
    if len(c) != 6 or set(c.lower()) - set('0123456789abcdef'):
        raise ValueError(f'cor invalida: {cor} (use algo como #111d32)')
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def _suave(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def _colorir(x, sombra, quente, luz):
    """a luz manda: ela esquenta o que e claro; a cor da sombra so pega o canto oposto, e entre as duas o escuro e neutro.
    O quanto cada ponto e claro quase nao muda; frio solto no meio da parede perde a cor."""
    l = (x @ Y)[..., None]
    d = np.linspace(0, 1, x.shape[1], dtype=np.float32)[None, :, None]              # 0 no lado da luz, 1 no canto da sombra
    d = d if luz == 'esquerda' else 1 - d
    frio = np.clip((x[..., 2:] - x[..., :1]) / np.maximum(l, .02), 0, 1)
    neutro = l * np.array([1.05, .99, .92], np.float32)
    x = x + (neutro - x) * frio
    x = x + (l * quente / (quente @ Y) - x) * .3 * _suave((l - .1) / .3) * (1 - d)
    canto = _suave((d - .68) / .32) * _suave(1.25 - l / .3)
    return np.clip(x + (np.minimum(l, .125) * sombra / (sombra @ Y) - x) * .85 * canto, 0, 1)


def lugar(ficha, w, h, desfoque=1.0, preto=.02, grao=0.0, luz_rosto=None, pele=None, cores=None, rosto=None):
    """-> (fundo HxWx3 0..1 sem grao, dados). preto, pele: luma 0..1 da gravacao; rosto: onde ele fica na saida"""
    ficha, vira = escolher(ficha, w, h, luz_rosto, rosto)
    if ficha.get('pronta'):
        im = Image.open(ficha['arquivo']).convert('RGB')
        aba, luz = ficha['abajur'], ficha['luz']
        if vira:
            im, aba, luz = ImageOps.mirror(im), [1 - aba[2], aba[1], 1 - aba[0], aba[3]], 'esquerda' if luz == 'direita' else 'direita'
        x0, y0, z = mostrar_abajur(aba, rosto, w, h)
        if z < 1:
            im = im.crop((round(x0 * im.width), round(y0 * im.height), round((x0 + z) * im.width), round((y0 + z) * im.height)))
        x = np.asarray(ImageOps.fit(im, (w // 2, h // 2), Image.BOX, centering=(.4 if luz == 'esquerda' else .6, .5)), np.float32) / 255
        # ela ja vem desfocada: o padrao so tira o grao da imagem, e o que passa disso soma
        x = _lente(x, max(.6 * min(1, desfoque), (min(1, desfoque) * 3 + RAIO * max(0, desfoque ** 2 - 1) ** .5) * h / 1080 / 2))
        x = _preto(x, preto)
        pedidas = {**(ficha.get('cores') or {}), **(cores or {})}
        if pedidas:
            c = {**catalogo()['cores'], **pedidas}
            x = _colorir(x, _rgb(c['sombra']), _rgb(c['luz']), luz)
        return _dados(x, w, h, luz, sala=Path(ficha['arquivo']).stem)
    im = ImageOps.exif_transpose(Image.open(ficha['arquivo'])).convert('RGB')
    luz = ficha.get('luz') or lado_da_luz(np.asarray(im.resize((96, 54)), np.float32) / 255)
    if luz and luz_rosto and luz != luz_rosto and ficha.get('espelhar', True):      # a luz do lugar vem do lado que ilumina o rosto
        im, luz = ImageOps.mirror(im), luz_rosto
    x = np.asarray(ImageOps.fit(im, (w // 2, h // 2), Image.LANCZOS, centering=(.4 if luz == 'esquerda' else .6, .5)), np.float32) / 255
    x = _lente(x, RAIO * desfoque * h / 1080 / 2)
    l = x @ Y
    claro = float(np.median(l))
    if pele and claro > .5 * pele:                                                  # o rosto continua sendo o mais claro
        x = x * (.5 * pele / claro)
    x = _preto(x, preto)
    cores = {**catalogo()['cores'], **(ficha.get('cores') or {}), **(cores or {})}
    sombra, quente = _rgb(cores['sombra']), _rgb(cores['luz'])
    luz = luz or 'direita'
    return _dados(_colorir(x, sombra, quente, luz), w, h, luz)


def _preto(x, preto):
    """o preto do lugar e o preto da gravacao"""
    l = x @ Y
    base = float(np.percentile(l, 1))
    novo = np.clip((l - base) / max(.05, 1 - base), 0, 1) * (1 - preto) + preto
    return np.clip(x * (novo / np.maximum(l, 1e-3))[..., None], 0, 1)


def _dados(x, w, h, luz, **mais):
    l = x @ Y
    ponto = x[l >= np.percentile(l, 99)].mean(axis=0)
    grande = np.stack([np.asarray(Image.fromarray(np.ascontiguousarray(x[..., c], np.float32)).resize((w, h), Image.BICUBIC)) for c in range(3)], axis=2)
    return np.clip(grande, 0, 1), {'luz': luz, 'cor_luz': _hex(ponto), 'cor': _hex(np.median(x.reshape(-1, 3), axis=0)), **mais}


def preparar(ficha, w, h, desfoque=1.0, preto=.02, grao=0.0, **m):
    """-> (fundos uint8 HxWx3, dados). grao: desvio do ruido da gravacao em 0..255"""
    grande, dados = lugar(ficha, w, h, desfoque, preto, grao, **m)
    fundos, sorte = [], np.random.default_rng(7)
    for _ in range(GRAOS if grao > .2 else 1):
        ruido = 0
        if grao > .2:
            n = sorte.standard_normal((h, w), np.float32)
            n = n * .8 + (np.roll(n, 1, 0) + np.roll(n, 1, 1)) * .3                 # ruido de camera nao e ponto isolado
            ruido = (n / n.std() * grao / 255)[..., None]
        fundos.append((np.clip(grande + ruido, 0, 1) * 255 + .5).astype(np.uint8))
    return fundos, dados


def _hex(c):
    return '#%02x%02x%02x' % tuple(int(np.clip(v, 0, 1) * 255 + .5) for v in c)

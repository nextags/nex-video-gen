"""O acabamento de quem fala dentro da sala: tira o resto do fundo antigo, iguala a pele, poe a luz do abajur na borda e o grao.
Nada aqui muda o formato do rosto nem do corpo: so a borda do recorte, a cor da mao e dos labios e a luz.
Tudo e medido na propria pessoa e na propria gravacao; nenhuma cor de pele e fixa. Com OpenCV sai completo; sem ele, sai a sala
com o contorno e o grao (SEM_CV2 diz o que faltou). Cores em RGB; "linear" = luz somavel (gama 2,2)."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None

SEM_CV2 = 'a cor da mao nao foi igualada a do rosto e o resto do fundo antigo ficou na borda. Para o acabamento completo:  python3 -m pip install opencv-python-headless'
LARANJA = np.array([1, .60, .32], np.float32)          # a luz do abajur, linear
MARINHO = np.array([.17, .42, 1], np.float32)
LUZ, SOMBRA = .075, .075 / 3.5                         # quanto o contorno soma na borda, linear: 3,5 para 1
GRAO = 1.5                                             # niveis em 255
LIN = (np.arange(256, dtype=np.float32) / 255) ** 2.2


def s_(x, a, b):
    """0 abaixo de a, 1 acima de b, macio entre os dois"""
    v = np.clip((x - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


def reduz(x, w, h):
    if cv2:
        return cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA if w < x.shape[1] else cv2.INTER_LINEAR)
    from PIL import Image
    x = np.asarray(x, np.float32)
    f = lambda c: np.asarray(Image.fromarray(c).resize((w, h), Image.BILINEAR), np.float32)      # noqa: E731
    return f(x) if x.ndim == 2 else np.stack([f(np.ascontiguousarray(x[..., k])) for k in range(x.shape[2])], axis=2)


def borra(x, s):
    """desfoque gaussiano; o que e grande e feito em tamanho menor"""
    x = np.asarray(x, np.float32)
    h, w = x.shape[:2]
    k = int(s // 4)
    if k >= 2 and min(h, w) // k >= 8:
        return reduz(borra(reduz(x, max(1, w // k), max(1, h // k)), s / k), w, h)
    if cv2:
        return cv2.GaussianBlur(x, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
    r = max(1, round(s * .97))                         # tres medias seguidas = quase uma gaussiana
    for eixo in (0, 1) * 3:
        p = np.pad(x, [(r + 1, r) if k_ == eixo else (0, 0) for k_ in range(x.ndim)], mode='edge').cumsum(axis=eixo, dtype=np.float64)
        n = x.shape[eixo]
        x = ((np.take(p, range(2 * r + 1, 2 * r + 1 + n), eixo) - np.take(p, range(n), eixo)) / (2 * r + 1)).astype(np.float32)
    return x


def lin8(x):
    return cv2.LUT(x, LIN) if cv2 else LIN[x]


def tela8(x):
    """linear -> 0..1 de tela"""
    x = np.clip(x, 0, 1).astype(np.float32)
    return cv2.pow(x, 1 / 2.2) if cv2 else x ** (1 / 2.2)


def _dil(x, r):
    return cv2.dilate(x, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))


def _ero(x, r):
    return cv2.erode(x, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))


def _lab(x):
    return cv2.cvtColor(np.clip(x, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)


def _matiz(L):
    return np.degrees(np.arctan2(L[..., 2], L[..., 1])), np.hypot(L[..., 1], L[..., 2])


def _volta(d):
    return (d + 180) % 360 - 180


def _elipse(h, w, cx, cy, rx, ry):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.sqrt(((xx - cx) / max(rx, 1)) ** 2 + ((yy - cy) / max(ry, 1)) ** 2)


# ------------------------------------------------------------------ o fundo antigo

class Placa:
    """a parede da gravacao sem a pessoa: mediana no tempo do que aparece fora do recorte. amostras: [(rgb uint8, alfa uint8)]"""

    def __init__(self, amostras):
        self.serve, self.motivo = False, ''
        n = len(amostras)
        h, w = amostras[0][1].shape
        e = max(w, h) / 1920
        livre = np.stack([_dil(a, max(4, round(12 * e))) < 3 for _, a in amostras])
        conta = livre.sum(0)
        if n < 6 or (conta >= 3).mean() < .08:
            self.motivo = 'a pessoa cobre quase todo o fundo' if n >= 6 else 'a gravacao e curta demais'
            return
        B = np.zeros((h, w, 3), np.uint8)
        for y in range(0, h, 48):                                   # em faixas, para nao encher a memoria
            q = np.stack([r[y:y + 48] for r, _ in amostras])
            q[~livre[:, y:y + 48]] = 255
            q.sort(axis=0)
            B[y:y + 48] = np.take_along_axis(q, (conta[y:y + 48] // 2)[None, :, :, None], axis=0)[0]
        falta = conta < 3
        k = 4                                                       # onde a parede nunca apareceu, continua a de perto
        peq = cv2.resize(np.where(falta[..., None], 0, B).astype(np.uint8), (w // k, h // k), interpolation=cv2.INTER_AREA)
        buraco = (reduz(falta.astype(np.float32), w // k, h // k) > .01).astype(np.uint8)
        cheio = borra(cv2.inpaint(peq, buraco, 5, cv2.INPAINT_TELEA).astype(np.float32), 2)
        self.B = np.where(falta[..., None], reduz(cheio, w, h), B).astype(np.float32) / 255
        self.B = cv2.GaussianBlur(self.B, (0, 0), .8)
        dist = cv2.distanceTransform(falta.astype(np.uint8), cv2.DIST_L2, 5)
        self.peq = reduz(self.B, w // k, h // k)
        # atras dela a parede e um palpite: numa parede lisa ele vale longe; perto de luminaria, planta e livro, quase nada
        visto = (buraco == 0).astype(np.float32)
        luz = self.peq.mean(-1)
        desenho = borra(np.abs(luz - borra(luz, 24 * e / k)) * visto, 40 * e / k) / np.maximum(borra(visto, 40 * e / k), .02)
        liso = 1 - reduz(s_(desenho, .012, .05).astype(np.float32), w, h)
        self.certeza = (1 - s_(dist, (1 + 13 * liso) * e, (7 + 53 * liso) * e)).astype(np.float32)
        self.erros = [self.agora(r, a)[2] for r, a in amostras]
        self.tipico = float(np.median(self.erros))
        self.serve = self.tipico < .045
        if not self.serve:
            self.motivo = 'a camera se mexe ou o fundo muda'

    def agora(self, rgb, a8, e=None):
        """a parede deste quadro: a conhecida, mais a luz e os reflexos de agora, medidos no que esta a vista em volta da pessoa (quadro
        branco, vidro e parede lisa espelham quem passa na frente). -> (parede, certeza, erro), as duas primeiras em 1/4 do tamanho"""
        h, w = self.peq.shape[:2]
        e = e or max(rgb.shape[:2]) / 1920
        I, a = reduz(rgb, w, h).astype(np.float32) / 255, reduz(_dil(a8, 9), w, h)
        fora = a < 3
        nada = self.peq, np.zeros((h, w), np.float32), 1.0
        if fora.sum() < 400:
            return nada
        g = np.clip(np.median(I[fora] / np.maximum(self.peq[fora], .04), axis=0), .8, 1.25).astype(np.float32)
        d = I - self.peq * g
        outro = cv2.dilate((np.abs(d).max(-1) > .25).astype(np.uint8), np.ones((5, 5), np.uint8))      # a mao que o recorte perdeu nao e parede
        vale = (fora & (outro == 0)).astype(np.float32)
        if vale.sum() < .5 * fora.sum():
            return nada
        D, peso = np.zeros_like(d), np.zeros((h, w), np.float32)
        for r in (3, 9, 27, 70):                                    # o que se ve mais perto manda
            v = borra(vale, r * e)
            t = np.clip((v - .05) / .25, 0, 1) * (1 - peso)
            D += borra(d * vale[..., None], r * e) * (t / np.maximum(v, 1e-4))[..., None]
            peso += t
        P = self.peq * g + D / np.maximum(peso, 1e-3)[..., None]
        resto = np.abs(I - P).max(-1)
        media = lambda x, r: borra(x * vale, r * e) / np.maximum(borra(vale, r * e), .02)      # noqa: E731
        luz = I.mean(-1)
        liso = 1 - s_(media(np.abs(luz - media(luz, 5)), 8), .012, .05)
        dist = cv2.distanceTransform((vale < .5).astype(np.uint8), cv2.DIST_L2, 5) * rgb.shape[1] / w / e
        return P, (liso * (1 - s_(dist, 25, 110)) * (1 - s_(media(resto, 6), .03, .08))).astype(np.float32), float(np.percentile(resto[vale > 0], 85))


def mao_perdida(placa, rgb, rec, cor, rosto, parede):
    """a mao que o recorte perdeu, inteira ou em parte, num quadro: um pedaco grande, da cor de pele, onde a parede conhecida nao aparece -> (alfa, cor)"""
    H, W = rec.shape
    h, w = placa.peq.shape[:2]
    I = reduz(rgb, w, h).astype(np.float32) / 255
    a = reduz(rec, w, h)
    dif = np.abs(I - parede).max(-1)
    pele = I[..., 0] > 1.15 * I[..., 1] + .01
    m = ((dif > .12) & (a < 200) & (reduz(placa.certeza, w, h) > .5)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, rot, est, _ = cv2.connectedComponentsWithStats(m)
    piso = .04 * (rosto[2] * w) ** 2 if rosto else .002 * w * h
    fica = [i for i in range(1, n) if est[i, 4] > piso and pele[rot == i].mean() > .7]
    if not fica:
        return rec, cor
    onde = reduz(borra(_dil(np.isin(rot, fica).astype(np.float32), 3), 1), W, H)
    d = np.abs(rgb.astype(np.float32) / 255 - placa.B - reduz(parede - placa.peq, W, H)).max(-1)
    cheio = float(np.median(dif[np.isin(rot, fica)]))
    novo = (np.clip(onde * 1.5, 0, 1) * s_(borra(d, 1), .35 * cheio, .8 * cheio) * 255).astype(np.uint8)
    falta = (rec < 200) & (novo > rec)
    return np.where(falta, novo, rec), np.where((falta | (novo > 200))[..., None], rgb, cor)


def limpar(placa, rgb, rec, cor, rosto):
    """refaz a borda com a parede conhecida. rgb: o quadro da gravacao; rec, cor: alfa e cor do recorte (uint8).
    -> (cor linear, alfa 0..1, o que sobrou do fundo antigo: ver _sobra) ou None se a parede nao vale neste quadro (a camera mexeu)"""
    H, W = rec.shape
    parede, vista, erro = placa.agora(rgb, rec)
    if erro > max(.05, placa.tipico * 2.5):
        return None
    rec, cor = mao_perdida(placa, rgb, rec, cor, rosto, parede)
    e = float(np.clip(rosto[2] * W / 410 if rosto else max(W, H) / 1920, .3, 2))      # tudo em px de um rosto de 410 px de largura
    px = lambda v: max(1, round(v * e))                             # noqa: E731
    ys, xs = np.nonzero(rec[::8, ::8] > 8)
    if not len(ys):
        return lin8(cor), rec.astype(np.float32) / 255, None
    m = px(28)                                                      # so o retangulo da pessoa
    y0, y1, x0, x1 = (int(v) // 2 * 2 for v in (max(0, ys.min() * 8 - m), min(H, ys.max() * 8 + 8 + m), max(0, xs.min() * 8 - m), min(W, xs.max() * 8 + 8 + m)))
    q = np.s_[y0:y1, x0:x1]
    a = rec[q].astype(np.float32) / 255
    h, w = a.shape
    B = np.clip(placa.B[q] + reduz(parede - placa.peq, W, H)[q], 0, 1)
    Il, Bl, certeza = lin8(rgb[q]), cv2.pow(B, 2.2), np.maximum(placa.certeza[q], reduz(vista, W, H)[q])
    df = cv2.absdiff(rgb[q].astype(np.float32) / 255, B)
    dif = cv2.GaussianBlur(cv2.max(cv2.max(df[..., 0], df[..., 1]), df[..., 2]), (0, 0), .8)
    # a cor da frente: cada ponto vale pelo recorte e por quanto difere da parede; onde vale pouco, usa a dos vizinhos
    ws = s_(a, .55, .95) * np.clip((dif - .05) / .08, 0, 1)
    miolo = s_(_ero(a, max(2, px(3))), .75, .95)                            # os 3 primeiros px da borda ainda tem parede misturada
    forte = (ws * ws * miolo).astype(np.float32)
    w2, h2 = w // 2, h // 2
    f2, c2 = reduz(forte, w2, h2), reduz(Il * forte[..., None], w2, h2)
    F, peso = np.zeros((h2, w2, 3), np.float32), np.zeros((h2, w2), np.float32)
    for s in (1, 2, 4, 9, 22):
        v = borra(f2, s * e)
        t = np.clip((v - .02) / .06, 0, 1) * (1 - peso)
        F += borra(c2, s * e) * (t / np.maximum(v, 1e-5))[..., None]
        peso += t
    F = reduz(F / np.maximum(peso, 1e-3)[..., None], w, h)
    peso = reduz(peso, w, h)
    proprio = np.clip(ws * 1.05, 0, 1) * miolo
    F += (Il - F) * proprio[..., None]
    # quanto de cada ponto e parede: a posicao dele na reta entre as duas cores
    d = F - Bl
    dd = cv2.transform(d * d, np.ones((1, 3), np.float32))
    ak = np.clip(cv2.transform((Il - Bl) * d, np.ones((1, 3), np.float32)) / np.maximum(dd, 1e-4), 0, 1)
    piso = .05 + .13 * np.clip(1 - dd / .35, 0, 1)                  # cores parecidas: o ruido vale mais, a conta comeca mais alta
    ak = np.clip((ak - piso) / (.97 - piso), 0, 1) * np.clip(borra(_dil(a, px(5)), 4 * e) * 4, 0, 1)
    faixa = (_dil(a, max(3, px(8))) > .02) & (_ero(a, max(3, px(4))) < .98)
    vale = cv2.GaussianBlur((np.clip((dd - .06) / .16, 0, 1) * faixa * certeza * np.clip(peso * 1.5, 0, 1)).astype(np.float32), (0, 0), 1.2)
    n = a + (ak - a) * vale
    n = np.where(proprio > .95, np.maximum(n, a), n)
    vao = parado = None
    if rosto:
        parado, vao = _vaos(a, dif, dd, certeza, Il, Bl, rgb[q], [(rosto[0] * W - x0) / 2, (rosto[1] * H - y0) / 2, rosto[2] * W / 2, rosto[3] * H / 2], e)
        if vao is not None:
            vao, av, dali, na_pele = vao
            n = np.minimum(n, 1 - vao * (1 - av))
            n += (av - n) * na_pele
            F += (dali - F) * vao[..., None]
    # pele contra parede clara: a conta nao separa bem, entao a borda aperta um pouco
    n = np.clip(n * vale + (n * .5 + s_(n, .10, .92) * .5) * (1 - vale), 0, 1).astype(np.float32)
    # a cor sem a parede: resolve a mistura onde da, e nunca passa muito do que a pessoa tem ali perto
    conf = np.clip((n - .25) / .6, 0, 1) * np.clip((dd - .06) / .12, 0, 1)
    So = np.clip((Il - (1 - n[..., None]) * Bl) / np.maximum(n, .12)[..., None], 0, 1)
    borda = np.minimum(F + (So - F) * conf[..., None], F * 1.5 + .003)
    k = np.clip((1 - _ero(n, px(2))) * 5, 0, 1) * certeza
    c = lin8(cor[q])
    c += (borda - c) * k[..., None]
    if vao is not None:                                             # no borrado do vao fica a cor de quem esta ali, sem o claro da parede
        c += (np.minimum(dali, np.maximum(c, .002)) - c) * (vao * (1 - s_(av, .93, 1)))[..., None]
        limpo = np.clip((Il - (1 - av[..., None]) * Bl) / np.maximum(av, .3)[..., None], 0, dali * 1.1 + .003)      # no dedo, a gravacao menos a parede
        c += (dali + (limpo - dali) * s_(av, .6, .95)[..., None] - c) * na_pele[..., None]
    fora_c, fora_a = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    fora_c[q], fora_a[q] = c, n
    return fora_c, fora_a, _sobra(parado, n, e, x0, y0, W, H)


def _sobra(parado, n, e, x0, y0, W, H):
    """a maior mancha do fundo antigo que continuou na pessoa: (area em px de um rosto de 410 px, [x, y] em fracao) ou None"""
    if parado is None:
        return None
    h2, w2 = parado.shape
    qtd, _, est, meio = cv2.connectedComponentsWithStats((parado & (reduz(n, w2, h2) > .5)).astype(np.uint8))
    if qtd < 2:
        return None
    i = 1 + int(est[1:, 4].argmax())
    return float(est[i, 4] * 4 / (e * e)), [float((x0 + meio[i][0] * 2) / W), float((y0 + meio[i][1] * 2) / H)]


def _vaos(a, dif, dd, certeza, Il, Bl, rgb, rosto, e):
    """o fundo antigo preso dentro da pessoa: o vao entre os dedos, o furo do cacho e o borrado claro em volta deles. O vao e liso, da cor da
    parede e longe da cor da pele ou do cabelo ao redor; dele, e de fora, a limpeza anda so por onde a cor e mais parede do que gente.
    Anel, pulseira e relogio tem desenho; brilho de cabelo, olho e dente nao chegam na cor da parede: ficam.
    -> (onde parece parede, None ou (onde mexer 0..1, quanto ali e pessoa 0..1, a cor de quem esta em volta, onde quem esta em volta e pele 0..1))"""
    h, w = a.shape
    w2, h2 = w // 2, h // 2
    dif, dd, a2, certo = (reduz(x.astype(np.float32), w2, h2) for x in (dif, dd, a, certeza))
    luma = reduz(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), w2, h2).astype(np.float32) / 255
    igual = (dif < .10).astype(np.float32)                          # o desenho e medido so no que tem a cor da parede, sem a beirada
    media = borra(luma * igual, 1.6 * e) / np.maximum(borra(igual, 1.6 * e), .05)
    desenho = borra(np.abs(luma - media) * igual, 1.6 * e) / np.maximum(borra(igual, 1.6 * e), .05)
    x, y, rw, rh = rosto
    olhos_e_dentes = _elipse(h2, w2, x + rw / 2, y + rh * .5, rw * .42, rh * .5)
    I2, B2 = reduz(Il, w2, h2), reduz(Bl, w2, h2)
    parede = (1 - s_(dif, .045, .10)) * (1 - s_(desenho, .012, .024)) * s_(olhos_e_dentes, .95, 1.1) * (certo > .5)
    pele = I2[..., 0] > 1.35 * I2[..., 1]
    escuro = ~pele & (I2.mean(-1) < .3 * B2.mean(-1))               # cabelo e roupa escura. O resto e mistura: nao diz a cor de ninguem
    cabelo = (_elipse(h2, w2, x + rw / 2, y + rh * .15, rw * .95, rh * .85) < 1) & (np.mgrid[0:h2, 0:w2][0] < y + rh * .8)
    longe = cv2.distanceTransform((a2 > .12).astype(np.uint8), cv2.DIST_L2, 5)
    # quem esta em volta: pele, ou cabelo e roupa escura. Cada ponto fica com o que melhor explica a cor dele como mistura com a parede
    melhor, t, F, onde = np.full((h2, w2), 9, np.float32), np.ones((h2, w2), np.float32), I2.copy(), np.zeros((h2, w2), bool)
    dedo, vp = onde, 0
    for quem, ate in ((pele, 120), (escuro, np.where(cabelo, 45, 12))):
        cheio = _dil((dif * (quem & (a2 > .9))).astype(np.float32), max(1, round(7 * e)))      # a cor cheia dele, sem o borrado
        g = (s_(dif / np.maximum(cheio, .05), .55, .8) * (quem & (dif > .12) & (a2 > .5))).astype(np.float32)
        v = borra(g, 6 * e)
        f = borra(I2 * g[..., None], 6 * e) / np.maximum(v, .002)[..., None]
        d = f - B2
        n = (d * d).sum(-1)
        u = np.clip(((I2 - B2) * d).sum(-1) / np.maximum(n, 1e-3), 0, 1)
        erra = np.abs(I2 - B2 - d * u[..., None]).max(-1)
        fica = (v > .004) & (n > .09) & (longe < ate * e) & (erra < melhor)
        if quem is pele:
            dedo, vp = fica, v
        else:                                                       # pele nunca e mistura de parede com preto
            fica &= ~pele & (v > 2 * vp)
            dedo = dedo & ~fica
        melhor, t, F, onde = np.where(fica, erra, melhor), np.where(fica, u, t), np.where(fica[..., None], f, F), onde | fica
    # roupa clara contra parede clara tem a cor dela, mas e larga: um vao nunca passa de uns 50 px de largura
    claro = ((dif < .25) & (a2 > .5) & ~pele).astype(np.uint8)
    larga = _ero(cv2.copyMakeBorder(claro, 1, 1, 1, 1, cv2.BORDER_REPLICATE), max(3, round(13 * e)))[1:-1, 1:-1]
    if larga.any():
        _, rot, _, _ = cv2.connectedComponentsWithStats(claro)
        onde &= ~(np.isin(rot, np.unique(rot[larga > 0])) & (rot > 0))
    k = max(1, round(2.5 * e))
    f = borra(I2[..., :2] * ((dif > .12) & (a2 > .5))[..., None].astype(np.float32), 9 * e)
    perto = (longe < 12 * e) | ((f[..., 0] > 1.35 * f[..., 1] + 1e-5) & (longe < 120 * e)) | onde      # em volta tem pele, de qualquer tom: a estampa da camiseta fica
    vao = cv2.morphologyEx((parede * s_(dd, .03, .09) * (a2 > .3)).astype(np.float32), cv2.MORPH_OPEN, np.ones((k, k)))
    qtd, rot, est, _ = cv2.connectedComponentsWithStats((vao > .4).astype(np.uint8))
    grandes = np.zeros(qtd, bool)
    grandes[1:] = (est[1:, 4] > 11 * e * e) & (np.bincount(rot[perto], minlength=qtd)[1:] > .3 * est[1:, 4])
    solto = ~onde & ~pele & ~escuro & (_dil((grandes[rot] & ~onde).astype(np.uint8), max(2, round(4 * e))) > 0)      # parede inteira, sem ninguem em volta para misturar
    t[solto] = 0
    onde |= solto
    vale = onde & (melhor < .09 + .12 * t) & (certo > .5) & (olhos_e_dentes > .85) & ((dif > .10) | (desenho < .035))
    fio = vale & cabelo & (t < .3) & ~pele                          # entre um fio e outro cabe so um risco de parede
    anda = (grandes[rot] | (a2 < .12) | fio).astype(np.uint8)
    for ate, quanto in ((22, .5), (8, .96)):                        # primeiro o que e parede; depois o borrado, ate a cor cheia de quem esta ali
        passa = (vale & (t < quanto)).astype(np.uint8)
        for _ in range(max(3, round(ate * e))):
            anda = np.maximum(cv2.dilate(anda, np.ones((3, 3), np.uint8)) & passa, anda)
    parado = onde & (B2.mean(-1) > .12) & (dif < .07) & (desenho < .024) & (olhos_e_dentes > 1.05) & (np.where(cabelo, 45, 120) * e > longe)      # parece parede: limpo ou nao, a conferencia olha
    dentro = (cv2.morphologyEx(anda, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0) & (a2 > .02) & onde
    if not dentro.any():
        return parado, None
    vao = borra(_dil(dentro.astype(np.float32), 1) * onde, .7 * e)
    na_pele = borra(_dil((dentro & dedo).astype(np.float32), 1 + round(2 * e)) * (dedo & (a2 > .02)), .7 * e)      # ali a conta vale mais que o recorte
    return parado, (np.clip(reduz(vao, w, h), 0, 1), np.clip((reduz(t, w, h) - .06) / .9, 0, 1), reduz(F.astype(np.float32), w, h), np.clip(reduz(na_pele, w, h), 0, 1))


# ------------------------------------------------------------------ pele

def _zonas(L, a, rosto, ref):
    """em tamanho pequeno: cabeca e pescoco (0..1) e o que parece a pele desta pessoa"""
    h, w = a.shape
    x, y, rw, rh = rosto[0] * w, rosto[1] * h, rosto[2] * w, rosto[3] * h
    cx = x + rw / 2
    cab = np.minimum(_elipse(h, w, cx, y + rh * .30, rw * .66, rh * .82), _elipse(h, w, cx, y + rh * 1.0, rw * .50, rh * .55))
    return 1 - s_(cab, .92, 1.08), parece_pele(L, ref) * a


def parece_pele(L, ref):
    """0..1: distancia ate a bochecha da propria pessoa. Metal, tatuagem, caneta e tecido saem por matiz ou por falta de cor"""
    hu, c = _matiz(L)
    d = _volta(hu - ref[0])
    return s_(d, -50, -34) * (1 - s_(d, 12, 22)) * s_(c, .30 * ref[1], .52 * ref[1]) * (1 - s_(c, 1.8 * ref[1], 2.3 * ref[1])) * s_(L[..., 0], .28 * ref[2], .45 * ref[2])


def medir_bochecha(rgb, a, rosto):
    """(matiz, croma, luz) da bochecha num quadro pequeno; None se estiver coberta"""
    h, w = a.shape
    x, y, rw, rh = rosto[0] * w, rosto[1] * h, rosto[2] * w, rosto[3] * h
    z = np.minimum(_elipse(h, w, x + rw * .24, y + rh * .52, rw * .13, rh * .12), _elipse(h, w, x + rw * .76, y + rh * .52, rw * .13, rh * .12))
    m = (z < 1) & (a > .95)
    if m.sum() < 40:
        return None
    p = _lab(rgb)[m]
    p = p[p[:, 0] >= np.percentile(p[:, 0], 30)]                    # barba, cabelo e sombra saem
    A, B = np.median(p[:, 1]), np.median(p[:, 2])
    return [float(np.degrees(np.arctan2(B, A))), float(np.hypot(A, B)), float(np.median(p[:, 0]))]


def mascara_mao(rgb, a, rosto, ref, maos=()):
    """mao e braco a vista, num quadro pequeno: da cor da pele desta pessoa, liso e fora da cabeca. maos: pontos [x, y] achados pelo Mac"""
    h, w = a.shape
    L = _lab(rgb)
    cab, pele = _zonas(L, a, rosto, ref)
    face = rosto[2] * w
    textura = borra(np.abs(L[..., 0] - borra(L[..., 0], face * .022)), face * .03)
    m = pele * (1 - cab) * (1 - s_(textura, 3.2, 5.5))              # cabelo loiro tem o matiz da pele, mas tem fio
    k = max(1, round(face * .02))
    m = cv2.morphologyEx(m.astype(np.float32), cv2.MORPH_OPEN, np.ones((2 * k + 1, 2 * k + 1)))
    n, rot, est, _ = cv2.connectedComponentsWithStats((m > .35).astype(np.uint8))
    fica = np.zeros(n, np.float32)
    for i in range(1, n):
        if est[i, 4] < .02 * face * face:
            continue
        x0, y0, bw, bh = est[i, :4]
        fica[i] = not maos or any(x0 - face * .4 < px * w < x0 + bw + face * .4 and y0 - face * .4 < py * h < y0 + bh + face * .4 for px, py in maos)
    m = m * _dil(fica[rot], k)
    if m.max() > .5:                                                # mao na frente do rosto: ali vale o que se parece mais com ela do que com a bochecha
        p = np.median(L[m > .5], axis=0)
        perto = 1 - s_(cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5), face * .45, face * .75)
        dm, df = (np.sqrt((((L - np.float32(q)) * np.float32([.6, 1, 1])) ** 2).sum(-1)) for q in (p, _ponto(ref)))
        na_cara = pele * cab * perto * (1 - s_(textura, 3.2, 5.5)) * s_((df - dm) / (df + dm + 1), .05, .40)
        na_cara = cv2.morphologyEx(na_cara.astype(np.float32), cv2.MORPH_OPEN, np.ones((k, k)))
        n, rot, _, _ = cv2.connectedComponentsWithStats((na_cara > .25).astype(np.uint8))
        liga = np.isin(rot, np.unique(rot[_dil((m > .3).astype(np.uint8), k + 1) > 0]))      # so o que continua a mao: o pescoco nao entra
        m = np.maximum(m, na_cara * _dil((liga & (rot > 0)).astype(np.float32), 1))
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(.8, k * .7))


def _ponto(m):
    """[matiz, croma, luz] -> L, a, b"""
    return m[2], m[1] * np.cos(np.radians(m[0])), m[1] * np.sin(np.radians(m[0]))


def medir_mao(rgb, m):
    if m is None or (m > .6).sum() < 60:
        return None
    p = _lab(rgb)[m > .6]
    A, B = np.median(p[:, 1]), np.median(p[:, 2])
    return [float(np.degrees(np.arctan2(B, A))), float(np.hypot(A, B)), float(np.median(p[:, 0]))]


def alisar(serie, cortes=(), passo=5.0, mediana=0):
    """medidas por quadro (lista ou None) alisadas no tempo, sem atravessar emenda; None se nao houver nada por perto"""
    n = len(serie)
    lim = [0, *sorted(c for c in cortes if 0 < c < n), n]
    fora = [None] * n
    for a, b in zip(lim, lim[1:]):
        idx = np.array([i for i in range(a, b) if serie[i] is not None])
        if not len(idx):
            continue
        v = np.array([serie[i] for i in idx], np.float32)
        if mediana:
            v = np.stack([np.median(v[np.abs(idx - i) <= mediana], axis=0) for i in idx])
        for i in range(a, b):
            w = np.exp(-((idx - i) / passo) ** 2)
            if w.max() > .02:
                fora[i] = [float(x) for x in (v * w[:, None]).sum(0) / w.sum()]
    return fora


def neutro(cor, rosto, y0=0, x0=0, tam=None):
    """o escuro quase sem cor (camiseta preta, cabelo) perde a dominante da camera; o rosto e o que tem cor de verdade ficam. cor 0..1 (tela)"""
    H, W = tam or cor.shape[:2]
    h, w = cor.shape[:2]
    L = _lab(cor)
    c = cv2.magnitude(L[..., 1], L[..., 2])
    m = .65 * (1 - s_(c, 8, 16)) * (1 - s_(L[..., 0], 34, 52)) * (1 - s_(L[..., 2], -1.5, 2))      # so o roxo e o azul: sombra quente de cabelo e pele e natural
    if rosto:
        z = _elipse(max(2, h // 8), max(2, w // 8), ((rosto[0] + rosto[2] / 2) * W - x0) / 8, ((rosto[1] + rosto[3] * .52) * H - y0) / 8, rosto[2] * W * .47 / 8, rosto[3] * H * .56 / 8)
        m = m * reduz(s_(z, .85, 1.1).astype(np.float32), w, h)
    L[..., 1:] *= (1 - m)[..., None].astype(np.float32)
    return np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB), 0, 1)


def igualar(cor, boch, mao, m_peq, labios):
    """cor 0..1 (tela): leva o matiz da mao ate o da bochecha do mesmo quadro e tira 15% da saturacao dos labios. O brilho nao muda."""
    H, W = cor.shape[:2]
    if boch and mao and m_peq is not None and m_peq.max() > .3:
        ys, xs = np.nonzero(m_peq > .02)
        k = W / m_peq.shape[1]
        y0, y1, x0, x1 = (int(v) for v in (max(0, ys.min() * k - 4), min(H, (ys.max() + 1) * k + 4), max(0, xs.min() * k - 4), min(W, (xs.max() + 1) * k + 4)))
        L = _lab(cor[y0:y1, x0:x1])
        hu, c = _matiz(L)
        # por ponto: anel, relogio e tatuagem ficam como estao
        m = cv2.resize(m_peq, (W, H), interpolation=cv2.INTER_LINEAR)[y0:y1, x0:x1] * cv2.GaussianBlur(parece_pele(L, boch).astype(np.float32), (0, 0), .8)
        dh = float(np.clip(_volta(boch[0] - mao[0]), -30, 30))
        dh *= float(s_(abs(dh), .5, 3))
        novo = hu + m * .9 * dh
        novo += m * .40 * np.clip(_volta(boch[0] - novo), -22, 22) * float(s_(abs(dh), .5, 3))
        c = c * (1 + m * .45 * (float(np.clip(boch[1] / max(mao[1], 1), .72, 1.35)) - 1))
        r = np.radians(novo)
        cor = cor.copy()
        cor[y0:y1, x0:x1] = np.clip(cv2.cvtColor(np.dstack([L[..., 0], c * np.cos(r), c * np.sin(r)]).astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1)
    if boch and labios:
        bw, bh = (labios[2] - labios[0]) * W, max((labios[3] - labios[1]) * H, (labios[2] - labios[0]) * W * .28)
        cx, cy = (labios[0] + labios[2]) / 2 * W, (labios[1] + labios[3]) / 2 * H
        y0, y1, x0, x1 = int(max(0, cy - bh)), int(min(H, cy + bh)), int(max(0, cx - bw * .8)), int(min(W, cx + bw * .8))
        if y1 - y0 > 4 and x1 - x0 > 4:
            L = _lab(cor[y0:y1, x0:x1])
            hu, c = _matiz(L)
            z = 1 - s_(_elipse(y1 - y0, x1 - x0, cx - x0, cy - y0, bw * .60, bh * .72), .85, 1.15)
            m = cv2.GaussianBlur((z * s_(_volta(boch[0] - hu), 5, 14) * s_(c, .5 * boch[1], .8 * boch[1])).astype(np.float32), (0, 0), 1.2)
            L[..., 1:] *= (1 - .15 * m)[..., None]
            cor = cor.copy()
            cor[y0:y1, x0:x1] = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2RGB), 0, 1)
    return cor


# ------------------------------------------------------------------ luz e quadro final

def contorno(a, luz, rosto=None, forca=1.0):
    """a luz do lugar na borda da pessoa, linear HxWx3 em metade do tamanho: laranja do lado do abajur, marinho do outro.
    Onde a filmagem corta o corpo nao ha borda; no meio do rosto, nada"""
    H, W = a.shape
    h, w = max(2, H // 2), max(2, W // 2)
    e = (rosto[2] * W / 410 if rosto else max(W, H) / 1920) / 2
    e = float(np.clip(e, .2, 1.2))
    A = reduz(np.asarray(a, np.float32), w, h)
    fino, largo = borra(A, 2.6 * e), borra(A, 9 * e)
    gy, gx = np.gradient(borra(A, 6 * e))
    f = np.sqrt(gx * gx + gy * gy) + 1e-4
    lado = 1.0 if luz == 'direita' else -1.0
    para_luz = (-gx * lado * .96 + gy * .28) / f                    # o abajur esta de um lado, um pouco acima do ombro
    borda = (np.clip(A - fino, 0, 1) * 1.5 + np.clip(A - largo, 0, 1) * .5) * s_(f * e * 6, .05, .4)
    if rosto:
        borda = borda * s_(_elipse(h, w, (rosto[0] + rosto[2] / 2) * w, (rosto[1] + rosto[3] * .52) * h, rosto[2] * w * .60, rosto[3] * h * .68), .92, 1.12)
    quente, frio = s_(para_luz, .05, .95) * borda, s_(-para_luz, .05, .95) * borda
    return ((quente * LUZ)[..., None] * LARANJA + (frio * SOMBRA)[..., None] * MARINHO) * forca


def ganho_do_lugar(cor):
    """a cor do lugar (linear) no corpo: no maximo 3,5%"""
    amb = (cor / max(float(np.mean(cor)), 1e-4)) ** .5
    return np.clip(1 + (amb - 1) * .08, .965, 1.035).astype(np.float32)


def iluminar(cor, a, luz, ganho, rosto=None):
    """a pessoa (linear) com a luz do lugar no corpo e na borda"""
    H, W = a.shape
    fio = contorno(a, luz, rosto)
    claro = reduz(cor, W // 2, H // 2).mean(-1)
    fio = fio * (.45 + 1.4 * np.sqrt(np.clip(claro, 0, .4)))[..., None]             # o fio claro do cabelo pega mais luz que o vao escuro
    return cor * ganho + reduz(fio.astype(np.float32), W, H)


def colar(cor, a, fundo, luz, ganho, rosto=None):
    """a pessoa (linear) sobre o lugar (linear), com a luz dele na borda -> 0..1 de tela"""
    al = a[..., None]
    return tela8(iluminar(cor, a, luz, ganho, rosto) * al + fundo * (1 - al))


class Sala:
    """junta tudo num quadro. fundo: HxWx3 0..1 (tela), sem grao; dados: cenario.json (luz, medidas)"""

    def __init__(self, fundo, dados, lugar=(1.0, 0.0, 0.0)):
        self.H, self.W = fundo.shape[:2]
        self.fundo = np.clip(fundo, 0, 1).astype(np.float32) ** 2.2
        self.luz = dados['luz']
        self.k, self.dx, self.dy = lugar                            # escala e canto da gravacao no quadro de saida
        self.cor = np.median(np.asarray(fundo)[::8, ::8].reshape(-1, 3), axis=0)
        self.ganho = ganho_do_lugar(np.median(self.fundo[::8, ::8].reshape(-1, 3), axis=0))
        sorte = np.random.default_rng(11)
        gr = float((dados.get('medidas') or {}).get('grao') or 0)
        n = self._ruido(sorte, (self.H + 64, self.W + 64))
        self.grao = n * (GRAO / 255)
        self.grao_fundo = self._ruido(sorte, (self.H + 64, self.W + 64)) * (min(gr, 6.0) / 255) if gr > .2 else None
        self.atras = None                                           # a sala vista de cada ponto da gravacao, para a pessoa em camada

    @staticmethod
    def _ruido(sorte, tam):
        """ruido fino de camera: quase todo no brilho, um pouco na cor"""
        y, c = sorte.standard_normal((*tam, 1), np.float32), sorte.standard_normal((*tam, 3), np.float32)
        n = y * .8 + c * .6
        n = n * .8 + (np.roll(n, 1, 0) + np.roll(n, 1, 1)) * .3
        return (n / n.std()).astype(np.float32)

    def levar(self, cor, a):
        """a gravacao (cor linear, alfa) no enquadramento da saida"""
        if (self.k, self.dx, self.dy) == (1.0, 0.0, 0.0) and a.shape == (self.H, self.W):
            return cor, a
        p = np.dstack([cor * a[..., None], a]).astype(np.float32)
        if cv2:
            M = np.float32([[self.k, 0, self.dx + (self.k - 1) / 2], [0, self.k, self.dy + (self.k - 1) / 2]])
            q = cv2.warpAffine(p, M, (self.W, self.H), flags=cv2.INTER_CUBIC if self.k > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT)
        else:
            h, w = a.shape
            q0 = reduz(p, round(w * self.k), round(h * self.k))
            q = np.zeros((self.H, self.W, 4), np.float32)
            x, y = round(self.dx), round(self.dy)
            x0, y0, x1, y1 = max(0, x), max(0, y), min(self.W, x + q0.shape[1]), min(self.H, y + q0.shape[0])
            q[y0:y1, x0:x1] = q0[y0 - y:y1 - y, x0 - x:x1 - x]
        al = np.clip(q[..., 3], 0, 1)
        return np.clip(q[..., :3] / np.maximum(q[..., 3:], 1e-3), 0, 1), al

    def rosto_na_saida(self, r, w, h):
        return r and [(r[0] * w * self.k + self.dx) / self.W, (r[1] * h * self.k + self.dy) / self.H, r[2] * w * self.k / self.W, r[3] * h * self.k / self.H]

    def juntar(self, cor, a, rosto=None, i=0):
        """cor linear e alfa ja no enquadramento de saida -> quadro uint8"""
        H, W = self.H, self.W
        im, al = colar(cor, a, self.fundo, self.luz, self.ganho, rosto), a[..., None]
        oy, ox = (i * 37) % 64, (i * 23) % 64
        n = self.grao[oy:oy + H, ox:ox + W]
        if self.grao_fundo is not None:
            n = n + self.grao_fundo[ox:ox + H, oy:oy + W] * (1 - al)
        return (np.clip(im + n * (.55 + .9 * np.sqrt(np.clip(im * (1 - im), 0, 1))), 0, 1) * 255 + .5).astype(np.uint8)


    def preparar_camada(self, w, h):
        """a sala que fica atras de cada ponto da gravacao (w x h), no enquadramento desta sala"""
        x = np.clip(np.round(np.arange(w) * self.k + self.dx), 0, self.W - 1).astype(int)
        y = np.clip(np.round(np.arange(h) * self.k + self.dy), 0, self.H - 1).astype(int)
        self.atras = self.fundo[y][:, x]
        self.atras_tela = tela8(self.atras)
        self.grao_camada = self._ruido(np.random.default_rng(13), (h + 64, w + 64)) * (GRAO / 255)

    def camada(self, cor, a, rosto=None, i=0):
        """a pessoa sozinha (RGBA uint8, no tamanho da gravacao), ja com a luz da sala. O navegador junta as camadas em cor de tela, e
        nao em luz: o alfa da borda vai corrigido para dar o mesmo resultado sobre esta sala"""
        h, w = a.shape
        al, c = a[..., None], iluminar(cor, a, self.luz, self.ganho, rosto)
        tela = tela8(c)
        d = tela - self.atras_tela
        q = (d * d).sum(-1)
        novo = ((tela8(c * al + self.atras * (1 - al)) - self.atras_tela) * d).sum(-1) / np.maximum(q, 1e-4)
        certo = s_(q, .004, .04) * ((a > .004) & (a < .996))         # cor quase igual a da parede: a conta nao vale, fica o alfa que veio
        novo = a + (np.clip(novo, 0, 1) - a) * certo
        oy, ox = (i * 37) % 64, (i * 23) % 64
        tela = tela + self.grao_camada[oy:oy + h, ox:ox + w] * (.55 + .9 * np.sqrt(np.clip(tela * (1 - tela), 0, 1)))
        return (np.clip(np.dstack([tela, novo]), 0, 1) * 255 + .5).astype(np.uint8)


# ------------------------------------------------------------------ o filme

def caixas_da_mao(m):
    """[[x, y, w, h], ...] em fracao do quadro, da mascara pequena da mao: no maximo duas, a maior primeiro"""
    if m is None or not cv2:
        return []
    h, w = m.shape
    n, _, est, _ = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8))
    maiores = sorted((e for e in est[1:n] if e[4] > .0006 * w * h), key=lambda e: -e[4])[:2]
    return [[round(float(v), 4) for v in (e[0] / w, e[1] / h, e[2] / w, e[3] / h)] for e in maiores]


def resto_na_borda(cor, a, rgb, a8, rosto, sala_cor):
    """quanto da borda (0..1) ainda tem a cor do fundo antigo, e onde. cor: tela 0..1, ja limpa; rgb, a8: a gravacao e o recorte"""
    H, W = a.shape
    k = max(1, round((rosto[2] * W if rosto else W / 5) / 200))
    h, w = H // k, W // k
    c, al, I = reduz(cor.astype(np.float32), w, h), reduz(a.astype(np.float32), w, h), reduz(rgb, w, h).astype(np.float32) / 255
    fora = reduz((a8 < 3).astype(np.float32), w, h) > .99
    fora = _ero(fora.astype(np.uint8), 2).astype(np.float32)
    dentro = _ero((al > .97).astype(np.uint8), 5).astype(np.float32)

    def perto(x, m, s):
        p = borra(m, s)
        return borra(x * m[..., None], s) / np.maximum(p, 1e-3)[..., None], p
    B, pb = perto(I, fora, 9)
    F, pf = perto(c, dentro, 7)
    miolo = _ero((al > .97).astype(np.uint8), 5) > 0
    claro = (pb > .02) & (pf > .02) & (np.abs(B - F).max(-1) > .22) & (np.abs(B - np.float32(sala_cor)).max(-1) > .18)
    volta = (al > .5) & ~miolo
    volta[-3:] = volta[:, :3] = volta[:, -3:] = False               # onde a filmagem corta o corpo nao ha borda
    anel = volta & claro
    d = B - F
    t = ((c - F) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-3)   # 0 = a cor dela ali perto, 1 = a cor do fundo antigo
    ruim = (t > .25) & (np.abs(c - F - d * t[..., None]).max(-1) < .10)
    dentro_perto = miolo & claro & (_dil((~miolo).astype(np.uint8), 7) > 0)
    if anel.sum() < 100:
        return 0.0, None
    # fio claro de cabelo e brilho da pele tambem caem no meio do caminho: desconta o que ja existe logo para dentro da borda
    normal = float(ruim[dentro_perto].mean()) if dentro_perto.sum() > 100 else 0.0
    ys, xs = np.nonzero(ruim & anel)
    parte = float(anel.sum() / volta.sum())                         # fundo de varias cores: so um pedaco da borda da para comparar
    return max(0.0, float(ruim[anel].mean()) - normal) * parte, [float(np.median(xs)) / w, float(np.median(ys)) / h] if len(xs) else None


def filme(n, base, rec, rostos, parede, sala, cortes=(), conta=None, linhas=4, camada=None):
    """os quadros prontos (uint8), em ordem. base: iterador dos quadros da gravacao; rec(i): recorte RGBA uint8; rostos[i]: {r, boca} ou None;
    parede(i): Placa ou None; conta: recebe as medidas que a conferencia usa; camada(i, rgba): recebe so a pessoa tratada, no lugar do quadro"""
    conta = {} if conta is None else conta
    conta.update(sem_parede=[], borda=[], resto=[], mao=[], maos={})
    r0 = [x['r'] for x in rostos if x]
    meio = [float(v) for v in np.median(np.float32(r0), axis=0)] if r0 else None
    caixa = [r or meio for r in alisar([x and x['r'] for x in rostos], cortes, 2)]
    boca = alisar([x and x.get('boca') for x in rostos], cortes, 1)
    peq = {}                                                        # a mascara da mao, comprimida
    boch, mao = [None] * n, [None] * n
    with ThreadPoolExecutor(linhas) as pool:
        if cv2 and meio:
            def pequeno(i):
                p = rec(i)
                H, W = p.shape[:2]
                k = max(1.0, meio[2] * W / 137)
                w, h = round(W / k), round(H / k)
                return reduz(p[..., :3], w, h).astype(np.float32) / 255, reduz(p[..., 3], w, h).astype(np.float32) / 255

            def cara(i):
                return medir_bochecha(*pequeno(i), caixa[i])
            amostra = [x for x in pool.map(cara, range(0, n, max(1, n // 24))) if x]
            ref = [float(v) for v in np.median(np.float32(amostra), axis=0)] if amostra else None

            def mede(i):
                p, a = pequeno(i)
                b = medir_bochecha(p, a, caixa[i])
                if b and abs(_volta(b[0] - ref[0])) > 12:           # a mao passou na frente da bochecha
                    b = None
                m = mascara_mao(p, a, caixa[i], b or ref)
                peq[i] = cv2.imencode('.png', (m * 255 + .5).astype(np.uint8))[1]
                return b, medir_mao(p, m)
            if ref:
                boch, mao = map(list, zip(*pool.map(mede, range(n))))
                boch = [b or ref for b in alisar(boch, cortes, 12, 7)]
                mao = alisar(mao, cortes, 3.5, 2)
        limite = {0, *cortes}

        def mascara(i):
            """a de agora com um pouco das vizinhas: a cor nao pisca"""
            if i not in peq:
                return None
            abre = lambda j: cv2.imdecode(peq[j], 0).astype(np.float32) / 255      # noqa: E731
            m = abre(i)
            antes = abre(i - 1) if i > 0 and i not in limite else m
            depois = abre(i + 1) if i + 1 < n and i + 1 not in limite else m
            return m * .5 + antes * .25 + depois * .25

        def pronto(i, rgb):
            p = rec(i)
            cor8, a8, r = p[..., :3], p[..., 3], caixa[i]
            H, W = a8.shape
            pl = parede(i) if parede else None
            q = limpar(pl, rgb, a8, cor8, r) if cv2 and pl is not None and pl.serve else None
            if cv2 and pl is not None and pl.serve and q is None:
                conta['sem_parede'].append(i)
            if q and q[2]:
                conta['resto'].append([i, *q[2]])
            cor, a = q[:2] if q else (lin8(cor8), a8.astype(np.float32) / 255)
            olha = i % 6 == 0
            if cv2:
                m = mascara(i)
                conta['maos'][i] = caixas_da_mao(m)
                t = neutro(igualar(tela8(cor), boch[i], mao[i], m, boca[i]), r)
                cor = cv2.pow(t, 2.2)
                if olha:
                    conta['borda'].append([i, *resto_na_borda(t, a, rgb, a8, r, sala.cor)])
                    if boch[i] and m is not None and (m > .6).sum() > 250:
                        h, w = m.shape
                        d = medir_mao(reduz(t, w, h), m)
                        ys, xs = np.nonzero(m > .6)
                        conta['mao'].append([i, float(_volta(d[0] - boch[i][0])), [float(np.median(xs)) / w, float(np.median(ys)) / h]])
            if camada:
                return camada(i, sala.camada(cor, a, r, i))
            cor, a = sala.levar(cor, a)
            return sala.juntar(cor, a, sala.rosto_na_saida(r, W, H), i)
        fila = deque()
        for i, rgb in zip(range(n), base):
            fila.append(pool.submit(pronto, i, rgb))
            if len(fila) > linhas + 1:
                yield fila.popleft().result()
        while fila:
            yield fila.popleft().result()

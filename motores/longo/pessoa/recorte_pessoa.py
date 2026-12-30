"""Acabamento do recorte: borda fina (filtro guiado), sem tremer e sem a cor do fundo antigo nos fios.
Inclui o caminho fora do Mac: BiRefNet (licenca MIT) rodando pelo onnxruntime. So numpy + Pillow; com OpenCV instalado, a mesma conta sai umas 5 vezes mais rapida."""
import os
from pathlib import Path

import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    cv2 = None

MODELO_URL = 'https://huggingface.co/onnx-community/BiRefNet_lite-ONNX/resolve/main/onnx/model.onnx'


def caixa(a, r):
    """media numa janela (2r+1) x (2r+1), por somas acumuladas"""
    if cv2:
        return cv2.blur(np.ascontiguousarray(a, np.float32), (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REPLICATE)
    p = np.pad(a, ((r + 1, r), (r + 1, r)) + ((0, 0),) * (a.ndim - 2), mode='edge')
    c = p.cumsum(axis=0, dtype=np.float64)
    c = c[2 * r + 1:] - c[:-2 * r - 1]
    c = c.cumsum(axis=1)
    c = c[:, 2 * r + 1:] - c[:, :-2 * r - 1]
    return (c / (2 * r + 1) ** 2).astype(np.float32)


def _tam(a, w, h):
    if cv2:
        return cv2.resize(np.ascontiguousarray(a, np.float32), (w, h), interpolation=cv2.INTER_AREA if w < a.shape[1] else cv2.INTER_LINEAR)
    return np.asarray(Image.fromarray(np.ascontiguousarray(a, np.float32)).resize((w, h), Image.BILINEAR), np.float32)


def refinar(rgb, m):
    """rgb HxWx3 e m HxW em 0..1 -> alfa. So a faixa de borda e recalculada, guiada pela imagem."""
    h, w = m.shape
    cinza = (rgb[..., 0] * .299 + rgb[..., 1] * .587 + rgb[..., 2] * .114).astype(np.float32)
    hw, hh = w // 2, h // 2
    I, p = _tam(cinza, hw, hh), _tam(m, hw, hh)
    r = max(2, round(max(w, h) / 260))
    mI, mp = caixa(I, r), caixa(p, r)
    a = (caixa(I * p, r) - mI * mp) / (caixa(I * I, r) - mI * mI + 2e-4)
    b = mp - a * mI
    q = _tam(caixa(a, r), w, h) * cinza + _tam(caixa(b, r), w, h)
    viz = _tam(caixa(p, max(3, r * 2)), w, h)
    borda = (viz > .02) & (viz < .98)
    alfa = np.where(borda, np.clip(q, 0, 1) * .7 + m * .3, m)
    return ate_a_borda(np.clip((alfa - .1) / .85, 0, 1).astype(np.float32))      # aperta um pouco: o halo do fundo sai


def ate_a_borda(alfa):
    """a mascara desbota nos ultimos px do quadro: onde o corpo sai pela borda da filmagem, ele vai ate o fim"""
    n = max(4, round(max(alfa.shape) / 200))
    for a in (alfa, alfa[::-1], alfa.T, alfa.T[::-1]):              # vistas do mesmo quadro: a troca vale nele
        dentro = a[n:2 * n].min(axis=0)
        a[:n] = np.maximum(a[:n], np.where(dentro > .75, dentro, 0))
    return alfa


def estabilizar(ant, atual, prox, i_ant, i_atual, i_prox):
    """mediana de 3 quadros so onde a imagem quase nao se mexe: tira o cintilar sem borrar a mao"""
    med = np.maximum(np.minimum(ant, atual), np.minimum(np.maximum(ant, atual), prox))
    h, w = atual.shape
    if cv2:
        d = cv2.max(cv2.absdiff(i_atual, i_ant), cv2.absdiff(i_atual, i_prox))
        mov = cv2.max(cv2.max(d[..., 0], d[..., 1]), d[..., 2])
    else:
        mov = np.maximum(np.abs(i_atual - i_ant).max(axis=2), np.abs(i_atual - i_prox).max(axis=2))
    k = np.clip((.09 - _tam(caixa(_tam(mov, w // 2, h // 2), 3), w, h)) / .05, 0, 1)
    return atual + (med - atual) * k


def descontaminar(rgb, alfa, _dentro=False):
    """nos pixels de borda, troca a cor misturada com o fundo antigo pela cor da propria pessoa ali perto"""
    h, w = alfa.shape
    faixa = (alfa > .01) & (alfa < .995)
    if not faixa.any():
        return rgb
    if cv2 and not _dentro:                                       # so o retangulo onde a pessoa esta
        ys, xs = np.nonzero(cv2.resize((alfa > .01).astype(np.uint8), (w // 4, h // 4), interpolation=cv2.INTER_AREA))
        if len(ys):
            m = 48
            y0, y1, x0, x1 = max(0, ys.min() * 4 - m), min(h, ys.max() * 4 + m), max(0, xs.min() * 4 - m), min(w, xs.max() * 4 + m)
            out = rgb.copy()
            out[y0:y1, x0:x1] = descontaminar(rgb[y0:y1, x0:x1], alfa[y0:y1, x0:x1], True)
            return out
    sw, sh = max(8, w // 3), max(8, h // 3)
    peq = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((sw, sh), Image.BOX), np.float32) / 255
    a = _tam(alfa, sw, sh)

    def espalha(peso, raios):
        est, ok = np.zeros_like(peq), np.zeros((sh, sw), bool)
        for r in raios:
            den = caixa(peso, r)
            num = caixa(peq * peso[..., None], r)
            novo = (~ok) & (den > .015)
            est[novo] = num[novo] / den[novo][:, None]
            ok |= novo
        est[~ok] = peq[~ok]
        return est

    def sobe(x):
        if cv2:
            return cv2.resize(np.clip(x, 0, 1).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
        return np.asarray(Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), np.float32) / 255

    F = sobe(espalha((a > .93).astype(np.float32), (2, 6, 16, 40)))
    B = sobe(espalha((a < .05).astype(np.float32), (2, 6, 16, 50)))
    al = alfa[..., None]
    sem_mistura = np.clip((rgb - (1 - al) * B) / np.maximum(al, .35), 0, 1)
    alvo = sem_mistura * .3 + F * .7
    k = np.clip((1 - alfa) * 1.7, 0, 1)[..., None]
    return np.where(faixa[..., None], rgb + (alvo - rgb) * k, rgb).astype(np.float32)


class Onnx:
    """recorte fora do Mac (ou para conferir): BiRefNet lite. Baixa o modelo uma vez para ~/.cache/nex-video-gen."""

    def __init__(self, modelo=None):
        import onnxruntime as ort
        modelo = Path(modelo or os.environ.get('NEX_RECORTE_MODELO') or Path.home() / '.cache' / 'nex-video-gen' / 'birefnet_lite.onnx')
        if not modelo.exists():
            import urllib.request
            modelo.parent.mkdir(parents=True, exist_ok=True)
            print(f'baixando o modelo de recorte (MIT, uma vez so): {MODELO_URL}')
            tmp = modelo.with_suffix('.parte')
            urllib.request.urlretrieve(MODELO_URL, tmp)
            tmp.rename(modelo)
        o = ort.SessionOptions()
        o.log_severity_level = 3
        provs = [p for p in ('CUDAExecutionProvider', 'CPUExecutionProvider') if p in ort.get_available_providers()]
        self.s = ort.InferenceSession(str(modelo), o, providers=provs)
        self.nome = self.s.get_inputs()[0].name

    def mascara(self, rgb):
        h, w = rgb.shape[:2]
        x = np.asarray(Image.fromarray((rgb * 255).astype(np.uint8)).resize((1024, 1024), Image.BILINEAR), np.float32) / 255
        x = (x - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
        y = self.s.run(None, {self.nome: x.transpose(2, 0, 1)[None].astype(np.float32)})[-1][0, 0]
        if y.min() < -.01 or y.max() > 1.01:
            y = 1 / (1 + np.exp(-y))
        return _tam(y.astype(np.float32), w, h)

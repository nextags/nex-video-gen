"""Foto que vira plano: a camera anda dentro dela, a luz acende na batida, o vapor sobe, o foco troca de lugar.

Vale para um plano do montagem.json cujo "clipe" e uma foto (as chaves abaixo entram no proprio plano) e para o comando:
  nex.py foto <projeto> olhar a.jpg b.jpg                     folha com a grade de coordenadas, a profundidade e ate que zoom a foto aguenta
  nex.py foto <projeto> clipe a.jpg --dur 2 --de 0.2,0.4,3 --ate 0.7,0.5,1.5  [--receita receita.json]  [--rascunho]

{
 "camera": [{"t": -0.2, "foco": [0.2, 0.4], "zoom": 3}, {"t": 0.8, "foco": [0.5, 0.45], "zoom": 2, "passo": "segue"},
            {"t": "b6", "foco": [0.7, 0.4], "zoom": 1.2, "giro": 0, "passo": "freia"}],
 "luz": [{"em": [0.13, 0.28], "raio": 0.1, "acende": "b1", "apaga": "b26", "so_aqui": false}],
 "vapor": [{"em": [0.5, 0.2], "raio": 0.2, "para": [0, -1], "forca": 1}],
 "nitido": [{"t": 0, "em": [0.2, 0.4]}, {"t": 1.2, "em": [0.7, 0.5]}],
 "cor": {"luz": 1.1, "calor": 0.3, "saturacao": 0.9},
 "rostos": [[0.43, 0.2, 0.06]],
 "profundidade": 1,
 "entra": "esquerda", "sai": "esquerda"
}
Pontos em fracoes da foto (0,0 = alto a esquerda); raio em fracoes da largura (um numero, ou [horizontal, vertical]).
"t", "acende" e "apaga" em numero contam do comeco do plano; no mapa valem tambem b4, c2, virada. Chave de camera antes de 0 ou
depois do fim: o plano entra e sai andando.
camera: "passo" suave, linear, arranca, freia, ou "segue" (passa pela chave sem parar). "giro" em graus.
luz: antes de acender, aquele pedaco esta de noite; o resto da foto acompanha a media das luzes ("so_aqui" deixa o resto como esta).
  Sem "acende" nem "apaga", e uma luz que ja estava acesa: marque-a para o pedaco dela nao escurecer.
vapor: so onde a foto ja tem fumaca ou vapor. Borda, objeto e rosto nao andam.
nitido: o olho vai de um ponto ao outro pelo desfoque. O que ja saiu desfocado na foto nao fica nitido.
rostos: cada rosto visivel, [x, y, raio]. Dentro dele a camera move tudo junto: nada se deforma.
profundidade: 0 desliga, 1 e o normal. O movimento diminui sozinho antes de aparecer borda esticada ou fora da foto.
entra / sai: a camera atravessa uma parede escura, para aquele lado (no mapa, "atravessa" num plano faz os dois lados da passagem).

Profundidade: Depth Anything V2 Small (codigo e pesos Apache-2.0; os modelos Base e Large sao de uso nao comercial e nao entram aqui).
Sem ele, tudo funciona com planos simples (embaixo mais perto que em cima):  nex.py preparar --foto
Exige numpy, scipy, Pillow e ffmpeg. O opencv e opcional: sem ele, o render demora mais.
"""
import math
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .util import CASA, FONTES, Erro, cor_comum, diga, falhar, ler, no_projeto, precisa, soma, temporario, trocando

FPS = 30
OBTURADOR = 0.55                 # fracao do quadro em que a camera "ve": e o borrao de movimento
FOTOS = ('.jpg', '.jpeg', '.png', '.webp')
CHAVES = ('luz', 'vapor', 'nitido', 'cor', 'rostos', 'profundidade', 'entra', 'sai')
LADOS = ('esquerda', 'direita', 'cima', 'baixo')
PAREDE = (8, 10, 16)
MODELO = {'arquivo': 'depth-anything-v2-small.onnx', 'mb': 95,
          'url': 'https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/4472b7362082ad9968fee890ca0f1e5aca36b93d/onnx/model.onnx',
          'sha256': 'afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c'}
HOSTS = ('huggingface.co', 'us.aws.cdn.hf.co', 'cdn-lfs.huggingface.co', 'cdn-lfs-us-1.huggingface.co', 'cdn-lfs-eu-1.huggingface.co',
         'cas-bridge.xethub.hf.co')


def _np():
    try:
        import numpy
        import scipy.ndimage  # noqa: F401
        return numpy
    except ImportError:
        falhar('a foto com vida precisa do numpy e do scipy:  python3 -m pip install numpy scipy')


def _cv2():
    try:
        import cv2
        return cv2
    except ImportError:
        return None


def abrir(arq):
    """a foto em RGB e em pe: a do celular vem deitada, com a rotacao so anotada no arquivo"""
    with Image.open(arq) as im:
        return ImageOps.exif_transpose(im).convert('RGB')


# ------------------------------------------------------------------ camera
PASSOS = {'suave': lambda x: x * x * (3 - 2 * x), 'linear': lambda x: x,
          'arranca': lambda x: x ** 3, 'freia': lambda x: 1 - (1 - x) ** 3}


def trajeto(ch, t, extra=None):
    """(zoom, centro, giro, extra) em cada instante de `t`. O zoom anda em razao, para nao acelerar sozinho."""
    np = _np()
    t = np.asarray(t, float)
    kt = np.asarray([float(c['t']) for c in ch])
    v = np.asarray([[math.log(max(1.0, float(c.get('zoom', 1)))), *map(float, c.get('foco', [0.5, 0.5])), float(c.get('giro', 0)),
                     float(extra[i]) if extra is not None else 0.0] for i, c in enumerate(ch)])
    for c in ch:
        if c.get('passo', 'suave') not in (*PASSOS, 'segue'):
            falhar(f'passo de camera "{c["passo"]}" nao existe: {", ".join((*PASSOS, "segue"))}.')
    tang = np.zeros_like(v)
    segue = [c.get('passo') == 'segue' for c in ch]
    if any(segue) and len(ch) > 1:
        from scipy.interpolate import PchipInterpolator
        kk = kt + np.arange(len(kt)) * 1e-6                                  # duas chaves no mesmo t: degrau
        d = PchipInterpolator(kk, v, axis=0).derivative()(kk)
        tang[segue] = d[segue]
    out = np.tile(v[0], (len(t), 1))
    for i in range(1, len(ch)):
        ja = t >= kt[i - 1] - 1e-6
        h = max(1e-6, kt[i] - kt[i - 1])
        x = np.clip((t[ja] - kt[i - 1]) / h, 0, 1)[:, None]
        a, b = v[i - 1], v[i]
        if segue[i - 1] or segue[i]:                                         # curva que passa pela chave com velocidade
            x2, x3 = x * x, x * x * x
            out[ja] = (2 * x3 - 3 * x2 + 1) * a + (x3 - 2 * x2 + x) * h * tang[i - 1] + (3 * x2 - 2 * x3) * b + (x3 - x2) * h * tang[i]
            continue
        p = PASSOS[ch[i].get('passo', 'suave')](x)
        r = a + (b - a) * p
        if abs(b[0] - a[0]) > 1e-6:                                          # ao aproximar, a camera vai reto para o ponto, sem curva
            w = (np.exp(-r[:, 0]) - math.exp(-a[0])) / (math.exp(-b[0]) - math.exp(-a[0]))
            r[:, 1:3] = a[1:3] + (b[1:3] - a[1:3]) * w[:, None]
        out[ja] = r
    return np.exp(out[:, 0]), out[:, 1:3], out[:, 3], out[:, 4]


# ------------------------------------------------------------------ profundidade
def modelo():
    """onde o modelo esta instalado, ou None"""
    p = CASA / 'modelos' / MODELO['arquivo']
    return p if p.exists() else None


def falta():
    """o que falta para a profundidade de verdade, em uma frase; None se esta tudo aqui"""
    import importlib.util as il
    f = [] if modelo() else ['o modelo de profundidade']
    f += [] if il.find_spec('onnxruntime') else ['o onnxruntime (python3 -m pip install onnxruntime)']
    return ' e '.join(f) or None


def preparar():
    """baixa o modelo de profundidade (95 MB, Apache-2.0) para a pasta da pessoa e confere a assinatura"""
    destino = CASA / 'modelos' / MODELO['arquivo']
    if not modelo():
        import hashlib

        from . import rede
        rede.DOMINIOS.setdefault('huggingface', HOSTS)
        diga(f'baixando o modelo de profundidade ({MODELO["mb"]} MB, licenca Apache-2.0) ...')
        try:
            dados = rede.baixar(MODELO['url'], 'huggingface', 2 * MODELO['mb'], prazo=1200)
        except Erro as e:
            falhar(f'nao consegui baixar o modelo ({e}). Baixe pelo navegador {MODELO["url"]} e guarde como {destino}')
        if hashlib.sha256(dados).hexdigest() != MODELO['sha256']:
            falhar('o modelo baixado nao confere com a assinatura; nao guardei. Rode de novo.')
        destino.parent.mkdir(parents=True, exist_ok=True)
        with temporario(destino) as tmp:
            tmp.write_bytes(dados)
            os.replace(tmp, destino)
    resta = falta()
    diga(f'modelo de profundidade em {destino}.' + (f' Ainda falta {resta}.' if resta else ' Pronto:  nex.py foto <projeto> olhar foto.jpg'))
    if not _cv2():
        diga('Opcional, para o render sair bem mais rapido:  python3 -m pip install opencv-python-headless')


def _planos_simples(w, h):
    """sem modelo: embaixo mais perto que em cima, sem degrau nenhum (nada estica)"""
    np = _np()
    y = (np.arange(h, dtype='f4') + 0.5) / h
    return np.repeat((0.15 + 0.7 * y ** 1.5)[:, None], w, axis=1).astype('f4')


def profundidade(arq, guardar=None):
    """(mapa 0 longe a 1 perto, com 1000 de largura; se veio do modelo). `guardar`: pasta onde o mapa pronto fica"""
    np = _np()
    im = abrir(arq)
    w, h = 1000, max(2, round(1000 * im.height / im.width))
    if falta():
        return _planos_simples(w, h), False
    pronto = Path(guardar) / f'{soma(arq)[:16]}.npy' if guardar else None
    if pronto and pronto.exists():
        return np.load(pronto), True
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 4
    so.log_severity_level = 3
    s = ort.InferenceSession(str(modelo()), so, providers=['CPUExecutionProvider'])
    lado = 14 * 37
    k = lado / min(im.size)
    W, H = (max(14, min(14 * 74, round(v * k / 14) * 14)) for v in im.size)
    x = np.asarray(im.resize((W, H), Image.BICUBIC), 'f4') / 255
    x = (x - np.asarray([.485, .456, .406], 'f4')) / np.asarray([.229, .224, .225], 'f4')
    d = np.squeeze(s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0])
    lo, hi = np.percentile(d, 1), np.percentile(d, 99)
    d = np.clip((d - lo) / max(1e-6, hi - lo), 0, 1).astype('f4')
    d = np.clip(np.asarray(Image.fromarray(d).resize((w, h), Image.BICUBIC)), 0, 1).astype('f4')
    if pronto:
        pronto.parent.mkdir(parents=True, exist_ok=True)
        with temporario(pronto) as tmp:
            np.save(tmp, d)
            os.replace(tmp, pronto)
    return d, True


# ------------------------------------------------------------------ amostragem e luz
def _sobe(a, b, x):
    np = _np()
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _ler(im, x, y, fino=False, borda='espelho'):
    """a imagem nos pontos x, y (em pixels, centro do pixel em +0,5), como float"""
    np = _np()
    cv2 = _cv2()
    x, y = np.asarray(x - 0.5, 'f4'), np.asarray(y - 0.5, 'f4')
    if cv2:
        return cv2.remap(im, x, y, cv2.INTER_CUBIC if fino else cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT_101 if borda == 'espelho' else cv2.BORDER_REPLICATE).astype('f4')
    from scipy.ndimage import map_coordinates
    modo = 'mirror' if borda == 'espelho' else 'nearest'
    canais = im[..., None] if im.ndim == 2 else im
    faixas = np.array_split(np.arange(x.shape[0]), 4 if x.size > 1e5 else 1)
    r = np.empty((*x.shape, canais.shape[2]), 'f4')

    def uma(q):
        c, f = q
        r[f[0]:f[-1] + 1, :, c] = map_coordinates(canais[..., c], [y[f], x[f]], output='f4', order=1, mode=modo, prefilter=False)
    trabalhos = [(c, f) for c in range(canais.shape[2]) for f in faixas]
    if len(trabalhos) > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(min(6, os.cpu_count() or 1)) as fila:
            list(fila.map(uma, trabalhos))
    else:
        uma(trabalhos[0])
    return r[..., 0] if im.ndim == 2 else r


def _ampliar(a, W, H):
    np = _np()
    cv2 = _cv2()
    a = np.asarray(a, 'f4')
    return cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR) if cv2 else np.asarray(Image.fromarray(a).resize((W, H), Image.BILINEAR))


def _desfocar(a, sigma):
    np = _np()
    cv2 = _cv2()
    if cv2:
        return cv2.GaussianBlur(np.asarray(a, 'f4'), (0, 0), sigma)
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(np.asarray(a, 'f4'), sigma)


def _reduzir(a, tam):
    np = _np()
    return np.asarray(Image.fromarray(np.asarray(a, 'f4')).resize(tam, Image.BOX))


def _tabelas():
    np = _np()
    x = np.arange(256) / 255.0
    lin = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
    y = np.arange(65536) / 65535.0
    tela = 255 * np.where(y <= .0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - .055)
    return (lin * 65535 + 0.5).astype('u2'), tela.astype('f4')


def aceso(l, t):
    """quanto a luz esta acesa em t: o filamento passa do ponto e assenta; ao apagar, morre em poucos quadros"""
    a, b = l.get('acende'), l.get('apaga')
    v = 1.0 if a is None or (b is not None and b < a and t < b) else 0.0
    if a is not None and t >= a and not (b is not None and a < b <= t):
        d = t - a
        return min(1.0, d / .035) * (1 + .75 * math.exp(-d / .07)) * (1 - .45 * math.exp(-((d - .10) / .022) ** 2))
    if b is not None and t >= b:
        return math.exp(-(t - b) / .055)
    return v


def _par(v):
    return (float(v), float(v)) if isinstance(v, (int, float)) else (float(v[0]), float(v[1]))


# ------------------------------------------------------------------ conferencia da receita
def e_foto(arq):
    return Path(arq).suffix.lower() in FOTOS


def viva(p):
    """este plano usa este modulo? (foto com camera ou com alguma chave daqui; quem traz os proprios recortes em "camadas" fica com eles)"""
    return e_foto(p['clipe']) and not p.get('camadas') and bool(p.get('camera') or any(p.get(k) for k in CHAVES))


def conferir(p, onde=''):
    """a receita faz sentido? Os tempos ja vem resolvidos, em segundos do plano"""
    def ponto(v, nome):
        if not (isinstance(v, (list, tuple)) and len(v) >= 2 and all(isinstance(x, (int, float)) and -0.001 <= x <= 1.001 for x in v[:2])):
            falhar(f'{onde}"{nome}" pede um ponto da foto, em fracoes de 0 a 1 (ex.: [0.3, 0.6]). Veio {v}.')

    for c in p.get('camera') or []:
        ponto(c.get('foco', [0.5, 0.5]), 'foco')
    for l in p.get('luz') or []:
        ponto(l.get('em'), 'luz.em')
    if p.get('luz') and all(l.get('acende') is None and l.get('apaga') is None for l in p['luz']):
        falhar(f'{onde}nenhuma "luz" tem "acende" ou "apaga": diga em que batida ou fato ela muda.')
    for v in p.get('vapor') or []:
        ponto(v.get('em'), 'vapor.em')
    n = p.get('nitido') or []
    for x in n:
        ponto(x.get('em'), 'nitido.em')
    if any(b['t'] < a['t'] for a, b in zip(n, n[1:])):
        falhar(f'{onde}as chaves de "nitido" precisam estar em ordem de tempo.')
    for r in p.get('rostos') or []:
        ponto(r, 'rostos')
        if len(r) != 3:
            falhar(f'{onde}cada rosto e [x, y, raio]. Veio {r}.')
    for lado in ('entra', 'sai', 'atravessa'):
        if p.get(lado) and p[lado] not in LADOS:
            falhar(f'{onde}"{lado}": {", ".join(LADOS)} (o lado para onde a camera vai).')
    c = set(p.get('cor') or {}) - {'luz', 'calor', 'saturacao'}
    if c:
        falhar(f'{onde}"cor" aceita luz, calor e saturacao. Veio {", ".join(sorted(c))}.')


# ------------------------------------------------------------------ o plano
class Viva:
    """uma foto pronta para dar quadros: v = Viva(plano, 1080, 1920, dur); v.quadro(0.4) -> uint8 (alt, larg, 3)"""

    def __init__(s, p, W, H, dur, guardar=None):
        np = _np()
        from scipy.ndimage import gaussian_filter, maximum_filter
        s.np, s.p, s.W, s.H, s.dur = np, p, W, H, float(dur)
        s.ch = [dict(c) for c in p.get('camera') or [{'t': 0}]]
        im = abrir(p['clipe'])
        s.W0, s.H0 = im.size
        s.k0 = max(W / s.W0, H / s.H0)
        ks = min(1.0, s.k0 * max(max(1.0, float(c.get('zoom', 1))) for c in s.ch) * 1.1)           # so a resolucao que vai ser usada
        im = im if ks == 1 else im.resize((round(s.W0 * ks), round(s.H0 * ks)), Image.LANCZOS)
        lin, s.tela = _tabelas()
        s.nivel = [lin[np.asarray(im)]]
        s.miudo = np.asarray(im.resize((1000, max(2, round(1000 * s.H0 / s.W0))), Image.LANCZOS))
        del im
        s.prof, s.do_modelo = profundidade(p['clipe'], guardar)
        h, w = s.prof.shape
        s.un = s.W0 / w                                                      # pixels da foto por unidade do mapa
        yy, xx = np.mgrid[0:h, 0:w].astype('f4')
        s.xx, s.yy = xx + .5, yy + .5
        s.rosto = np.zeros((h, w), 'f4')
        d = gaussian_filter(maximum_filter(s.prof, 11), 2.2)                 # a borda do que esta perto leva junto um pouco do fundo
        for x, y, r in p.get('rostos') or []:
            q = np.hypot((s.xx - x * w) / (r * w), (s.yy - y * h) / (r * w * 1.3))
            if (q < 1).any():
                peso = 1 - _sobe(1.1, 1.8, q)
                d = d * (1 - peso) + float(np.median(d[q < 1])) * peso       # o rosto anda inteiro, sem se deformar
                s.rosto = np.maximum(s.rosto, 1 - _sobe(1.4, 2.2, q))
        s.d = d.astype('f4')
        s.d0 = [float(_ler(s.d, np.asarray([[c.get('foco', [.5, .5])[0] * w]]), np.asarray([[c.get('foco', [.5, .5])[1] * h]]), borda='')[0, 0]) for c in s.ch]
        ts = np.linspace(0, s.dur, 25)
        zoom, centro, _, _ = trajeto(s.ch, ts)
        s.c_ref = (centro.min(0) + centro.max(0)) / 2 * [s.W0, s.H0]
        s.z_ref = math.sqrt(zoom.min() * zoom.max())
        s.vapores = [s._vapor(v) for v in p.get('vapor') or []]
        s.anda = None
        for q in s.vapores:                                                  # onde dois se cruzam vale o maior: a soma passaria da borda
            s.anda = q if s.anda is None else {c: np.where(q['amp'] > s.anda['amp'], q[c], s.anda[c]) for c in ('dx', 'dy', 'amp')}
        s.pedida = float(p.get('profundidade', 1))
        s.forca = s._limite(ts) if s.pedida else 0.0
        rng = np.random.default_rng(5)
        s.pontilhado = rng.uniform(-.5, .5, (H, W, 1)).astype('f4')          # degrade escuro sem faixas

    # ---- geometria
    def _resolver(s, X, Y, c, forca):
        """tela -> foto (em unidades do mapa de profundidade), por ponto fixo: o que esta perto anda mais que o fundo"""
        np = s.np
        k = c['k'] * s.un
        cx, cy = c['c'][0] / s.un, c['c'][1] / s.un
        co, se = math.cos(c['r']), math.sin(c['r'])
        px, py = (0.22 * forca * k * (s.c_ref / s.un - (cx, cy))).tolist()
        pz = 0.35 * forca * math.log(c['z'] / s.z_ref)
        dd = np.float32(0)
        for i in range(7):
            a, b, e = X - px * dd, Y - py * dd, k * (1 + pz * dd)
            u, v = (a * co + b * se) / e + cx, (b * co - a * se) / e + cy
            if i == 6 or not (px or py or pz):
                break
            dd = .35 * dd + .65 * (_ler(s.d, u, v, borda='') - c['d0'])
        return u, v

    def _estado(s, t, forca):
        """a camera em t, ja corrigida para nunca mostrar fora da foto"""
        np = s.np
        z, c, g, d0 = trajeto(s.ch, [t], s.d0)
        e = {'k': s.k0 * z[0], 'z': z[0], 'c': c[0] * [s.W0, s.H0], 'r': math.radians(g[0]), 'd0': d0[0], 'folga': 1.0}
        X, Y = np.meshgrid(np.linspace(-s.W / 2, s.W / 2, 19, dtype='f4'), np.linspace(-s.H / 2, s.H / 2, 33, dtype='f4'))
        for _ in range(3):
            u, v = (q * s.un for q in s._resolver(X, Y, e, forca))
            a = max(float(np.ptp(u)) / s.W0, float(np.ptp(v)) / s.H0, 1.0)
            if a > 1.0005:
                e['k'] *= a
                e['folga'] *= a
                continue
            dx = max(0.0, -float(u.min())) - max(0.0, float(u.max()) - s.W0)
            dy = max(0.0, -float(v.min())) - max(0.0, float(v.max()) - s.H0)
            if abs(dx) + abs(dy) < 0.5:
                break
            e['c'] = e['c'] + [dx, dy]
        return e

    def _esticado(s, t, forca):
        """fracao da tela em que a foto estica, encolhe demais ou dobra; pesa menos quando a camera passa correndo"""
        np = s.np
        g = max(8, s.W // 108)
        X, Y = np.meshgrid(np.arange(-s.W / 2, s.W / 2, g, dtype='f4'), np.arange(-s.H / 2, s.H / 2, g, dtype='f4'))
        e = s._estado(t, forca)
        u, v = s._resolver(X, Y, e, forca)
        k = e['k'] * s.un / g
        det = (np.diff(u, axis=1)[:-1] * np.diff(v, axis=0)[:, :-1] - np.diff(v, axis=1)[:-1] * np.diff(u, axis=0)[:, :-1]) * k * k
        u2, v2 = s._resolver(X, Y, s._estado(t + 1 / FPS, forca), forca)
        corre = float(np.median(np.hypot(u2 - u, v2 - v))) * e['k'] * s.un * 1080 / s.W
        return float(((det < .5) | (det > 2.2)).mean()) / (1 + corre / 25), e['folga']

    def _limite(s, ts):
        """a maior profundidade, ate a pedida, em que nada estica nem sai da foto"""
        ts = ts[::3]
        base = [s._estado(t, 0.0)['folga'] for t in ts]

        def passa(f):
            r = [s._esticado(t, f) for t in ts]
            return max(x for x, _ in r) < 0.006 and max(b / a for (_, b), a in zip(r, base)) < 1.06
        if passa(s.pedida):
            return s.pedida
        lo, hi = 0.0, s.pedida
        for _ in range(5):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if passa(m) else (lo, m)
        return lo

    def _campo(s, t):
        np = s.np
        gw, gh = max(2, s.W // 4), max(2, s.H // 4)
        X, Y = np.meshgrid(((np.arange(gw, dtype='f4') + .5) / gw - .5) * s.W, ((np.arange(gh, dtype='f4') + .5) / gh - .5) * s.H)
        e = s._estado(t, s.forca)
        return (*s._resolver(X, Y, e, s.forca), e['k'] * s.un)

    # ---- vapor
    def _vapor(s, v):
        """quanto cada ponto pode andar (em unidades do mapa) sem alcancar uma borda, um objeto de outra distancia ou um rosto"""
        np = s.np
        from scipy.ndimage import distance_transform_edt, find_objects, gaussian_filter, label
        h, w = s.prof.shape
        x, y = v['em'][0] * w, v['em'][1] * h
        rx, ry = (r * w for r in _par(v.get('raio', .2)))
        q = np.hypot((s.xx - x) / rx, (s.yy - y) / ry)
        cinza = gaussian_filter(s.miudo.astype('f4').mean(2), 1.6)
        g = np.hypot(*np.gradient(cinza))
        # fumaca da traco curto e solto; objeto da traco comprido
        nomes, _ = label(g > max(8.0, 1.6 * float(np.percentile(g[q < 1], 75)) if (q < 1).any() else 8.0), np.ones((3, 3)))
        longos = [i for i, f in enumerate(find_objects(nomes), 1) if max(a.stop - a.start for a in f) >= 40]
        duro = np.isin(nomes, longos) | (s.rosto > .05)
        if s.do_modelo:
            alvo = float(np.median(s.prof[q < .35])) if (q < .35).any() else float(s.prof[int(min(y, h - 1)), int(min(x, w - 1))])
            duro |= (np.abs(s.prof - alvo) > .22) | (np.hypot(*np.gradient(gaussian_filter(s.prof, 1))) > .02)
        livre = distance_transform_edt(~duro)
        amp = np.minimum(48 * float(v.get('forca', 1)), .8 * np.maximum(0, livre - 3)) * (1 - _sobe(.7, 1.0, q))
        amp = np.minimum(gaussian_filter(amp, 5), .9 * livre)
        area = float((amp > 8)[q < .85].mean()) if (q < .85).any() else 0.0
        if area < .06:
            falhar(f'nao achei vapor livre em volta de {v["em"]}: quase tudo ali e borda ou objeto, e isso nao pode andar. '
                   'Escolha um ponto dentro da fumaca (nex.py foto <projeto> olhar <foto>) ou tire o "vapor".')
        r = np.random.default_rng(3)
        n = [gaussian_filter(r.standard_normal((h // 4 + 1, w // 4 + 1)).astype('f4'), 7) for _ in range(2)]
        n = [_ampliar(a / a.std(), w, h) for a in n]
        px, py = (float(a) for a in v.get('para', [0, -1]))
        m = math.hypot(px, py) or 1.0
        return {'dx': (amp * (px / m + .28 * n[0])).astype('f4'), 'dy': (amp * (py / m + .22 * n[1])).astype('f4'), 'area': area, 'amp': amp}

    # ---- um quadro
    def _amostra(s, u, v, k, fino, t):
        """a foto pelos pontos (u, v), em luz linear 0-1. O vapor sao duas fases que se revezam: nunca se ve o recomeco"""
        np = s.np
        i = max(0, min(5, int(math.floor(math.log2(max(1e-6, s.nivel[0].shape[1] / s.W0 * s.un / k)) + .4))))
        while len(s.nivel) <= i:                                             # foto grande vista de longe: le a versao menor, sem cintilar
            a = s.nivel[-1]
            a = a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2].astype('u4')
            s.nivel.append(((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) // 4).astype('u2'))
        im = s.nivel[i]
        h, w = s.prof.shape
        fx, fy = im.shape[1] / w, im.shape[0] / h
        if s.anda is None:
            return _ler(im, u * fx, v * fy, fino) / 65535
        dx, dy = _ler(s.anda['dx'], u, v, borda=''), _ler(s.anda['dy'], u, v, borda='')
        out = 0
        for f in (0, .5):
            p = (t / 1.1 + f) % 1
            out = out + (1 - abs(2 * p - 1)) * _ler(im, (u - dx * (2 * p - 1)) * fx, (v - dy * (2 * p - 1)) * fy, fino)
        return out / 65535

    def _com_foco(s, a, u, v, t):
        """desfoca o que esta longe do ponto nitido. Cada nivel so mistura quem tambem esta desfocado: o assunto nao vaza no fundo"""
        np = s.np
        n = s.p['nitido']
        h, w = s.prof.shape
        ts = [float(x['t']) for x in n]
        i = max(0, sum(x <= t for x in ts) - 1)
        j = min(i + 1, len(n) - 1)
        m = 0.0 if i == j else float(_sobe(0, 1, np.float64((t - ts[i]) / max(1e-6, ts[j] - ts[i]))))
        (xa, ya), (xb, yb) = ((n[q]['em'][0] * w, n[q]['em'][1] * h) for q in (i, j))
        if s.do_modelo:
            da, db = (float(np.median(s.prof[max(0, int(y) - 12):int(y) + 13, max(0, int(x) - 12):int(x) + 13])) for x, y in ((xa, ya), (xb, yb)))
            longe = np.clip((np.abs(_ler(s.d, u, v, borda='') - (da + (db - da) * m)) - .07) / .45, 0, 1)
        else:
            x, y = xa + (xb - xa) * m, ya + (yb - ya) * m
            longe = _sobe(.10, .45, np.hypot(u - x, v - y) / w)
        sig = _ampliar(longe * float(s.p.get('desfoque', 1)) * .013 * s.W, s.W, s.H)
        for nivel in (.0028, .0065, .013):
            alvo = nivel * s.W
            red = max(1, int(alvo / 2))
            tam = (max(2, s.W // red), max(2, s.H // red))
            peso = np.clip(sig / alvo, 0.02, 1)
            base = _desfocar(_reduzir(peso, tam), alvo / red)
            borrado = np.stack([_ampliar(_desfocar(_reduzir(a[..., c] * peso, tam), alvo / red) / base, s.W, s.H) for c in range(3)], axis=2)
            m_ = _sobe(.35, 1.0, sig / alvo)[..., None]
            a = a * (1 - m_) + borrado * m_
        return a

    def _com_luz(s, a, u, v, t):
        np = s.np
        h, w = s.prof.shape
        luzes = s.p['luz']
        g = []
        for l in luzes:
            rx, ry = _par(l.get('raio', .12))
            g.append(np.exp(-(((u - l['em'][0] * w) / (rx * w)) ** 2 + ((v - l['em'][1] * h) / (ry * w)) ** 2) / 2))
        on = [aceso(l, t + 1 / FPS) for l in luzes]                          # a batida cai dentro deste quadro: ja sai aceso nele
        tot = np.maximum(1, sum(g))
        juntas = [o for o, l in zip(on, luzes) if not l.get('so_aqui')]
        resto = sum(juntas) / len(juntas) if juntas else 1.0
        quanto = _ampliar(sum(o * x for o, x in zip(on, g)) / tot + resto * (1 - sum(g) / tot), s.W, s.H)[..., None]
        L = (a @ np.asarray([.2126, .7152, .0722], 'f4'))[..., None]
        noite = (L + .2 * (a - L)) * np.asarray([.030, .044, .078], 'f4') + np.asarray([.0012, .002, .005], 'f4')
        out = noite * np.clip(1 - quanto, 0, 1) + a * quanto
        passou = max(0.0, max(on) - 1)
        if passou:                                                           # so no clarao: brilho que vaza e ombro no branco
            halo = _ampliar(sum(max(0.0, o - 1) * x ** 3 for o, x in zip(on, g)), s.W, s.H)[..., None]
            out = out + halo * np.asarray([.10, .065, .033], 'f4')
            m = min(1.0, passou * 4)
            out = np.where(out > .7, out * (1 - m) + (.7 + .3 * (1 - np.exp(-(out - .7) / .3))) * m, out)
        return out

    def quadro(s, t):
        np = s.np
        A, B = s._campo(t), s._campo(t + OBTURADOR / FPS)
        # borrao de movimento: tantas imagens quantas o deslocamento pede, somadas em luz linear
        anda = float(np.percentile(np.hypot(A[0] - B[0], A[1] - B[1]), 95)) * A[2]
        n = int(np.clip(math.ceil(anda / 3.4), 1, 24))
        ua, va = _ampliar(A[0], s.W, s.H), _ampliar(A[1], s.W, s.H)
        if n > 1:
            du, dv = _ampliar(B[0] - A[0], s.W, s.H), _ampliar(B[1] - A[1], s.W, s.H)
        a = 0
        for i in range(n):
            f = (i + .5) / n
            a = a + (s._amostra(ua + du * f, va + dv * f, A[2], n < 4, t) if n > 1 else s._amostra(ua, va, A[2], True, t))
        a = np.clip(a / n, 0, 1).astype('f4')
        u, v = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
        if s.p.get('nitido'):
            a = s._com_foco(a, u, v, t)
        if s.p.get('luz'):
            a = s._com_luz(a, u, v, t)
        c = s.p.get('cor')
        if c:
            L = (a @ np.asarray([.2126, .7152, .0722], 'f4'))[..., None]
            q = float(c.get('calor', 0))
            a = (L + float(c.get('saturacao', 1)) * (a - L)) * np.asarray([1 + .14 * q, 1, 1 - .16 * q], 'f4') * float(c.get('luz', 1))
        out = s.tela[(np.clip(a, 0, 1) * 65535 + .5).astype('u2')] + s.pontilhado
        return np.clip(out + .5, 0, 255).astype('u1')

    def avisos(s):
        """o que quem edita precisa saber antes de ver"""
        out = []
        if not s.do_modelo and s.pedida:
            out.append(f'sem profundidade de verdade: falta {falta()}. Usei planos simples (embaixo mais perto). Para instalar:  nex.py preparar --foto')
        elif s.forca < .5 * s.pedida:
            out.append(f'a profundidade caiu para {s.forca:.2f}: mais que isso esticaria uma borda ou sairia da foto')
        z = max(max(1.0, float(c.get('zoom', 1))) for c in s.ch)
        if s.k0 * z > 1.6:
            out.append(f'zoom {z:g} amplia a foto {s.k0 * z:.1f}x: vai parecer mole. Ela aguenta ate {max(1.0, 1.3 / s.k0):.1f}')
        for v, q in zip(s.p.get('vapor') or [], s.vapores):
            out.append(f'vapor em {v["em"]}: anda em {q["area"]:.0%} da area pedida' + ('; ha rosto na foto? marque em "rostos" ([] se nao ha)' if s.p.get('rostos') is None else ''))
        n = s.p.get('nitido') or []
        if n:
            np = s.np
            h, w = s.prof.shape
            c = s.miudo.astype('f4').mean(2)
            det = np.abs(c - _desfocar(c, 1.5))
            teto = float(np.percentile(det, 97)) or 1
            for x in n:
                cx, cy = int(x['em'][0] * w), int(x['em'][1] * h)
                if float(np.percentile(det[max(0, cy - 40):cy + 40, max(0, cx - 40):cx + 40], 97)) < .3 * teto:
                    out.append(f'o ponto {x["em"]} de "nitido" ja esta desfocado na foto: a troca de foco nao o deixa nitido')
        return out


def parede(img, p, t, dur):
    """a camera atravessa uma parede escura: a borda dela cobre o fim do plano (`sai`) ou descobre o comeco (`entra`)"""
    np = _np()
    passagens = []
    if p.get('sai') and t > dur - .21:
        passagens.append((p['sai'], (t - (dur - .20)) / .22 * 1.5 - .25, True))
    if p.get('entra') and t < .23:
        passagens.append((p['entra'], (t + .02) / .24 * 1.5 - .25, False))
    for lado, borda, cobre in passagens:
        eixo = 1 if lado in ('esquerda', 'direita') else 0
        n = img.shape[eixo]
        x = (np.arange(n, dtype='f4') + .5) / n
        x = x if lado in ('esquerda', 'cima') else 1 - x                     # a camera vai para la: a parede entra por la
        passou = 1 - _sobe(borda - .22, borda, x)
        ve = 1 - passou if cobre else passou
        ve = ve[None, :, None] if eixo else ve[:, None, None]
        img = np.clip(img * ve + np.asarray(PAREDE, 'f4') * (1 - ve) + .5, 0, 255).astype('u1')
    return img


# ------------------------------------------------------------------ comandos
FORMATOS = {'9:16': (1080, 1920), '1:1': (1080, 1080), '16:9': (1920, 1080)}


def achar(projeto, arq):
    """a foto, pelo caminho dentro do projeto ou por onde a pessoa esta"""
    for p in (Path(projeto) / arq, Path(projeto) / 'midia' / arq, Path(arq)):
        if p.is_file():
            if not e_foto(p):
                falhar(f'{p.name} nao e foto ({", ".join(FOTOS)}).')
            return p.resolve()
    falhar(f'foto nao encontrada: {arq}')


def guardados(projeto):
    return no_projeto(projeto, 'saida/.fotos', escrita=True)


def olhar(projeto, fotos, trocar=False):
    """uma folha por foto: a grade das coordenadas, a profundidade, o tamanho e ate que zoom ela aguenta"""
    np = _np()
    f = ImageFont.truetype(str(FONTES / 'Poppins-Medium.ttf'), 20)
    saidas = []
    for arq in (achar(projeto, a) for a in fotos):
        im = abrir(arq)
        W0, H0 = im.size
        d, ok = profundidade(arq, guardados(projeto))
        lar = 1100 if W0 >= H0 else 720
        alt = round(lar * H0 / W0)
        folha = Image.new('RGB', (lar * 2 + 8, alt + 34), (18, 18, 20))
        folha.paste(im.resize((lar, alt), Image.LANCZOS), (0, 0))
        folha.paste(Image.fromarray((d * 255).astype('u1')).resize((lar, alt)).convert('RGB'), (lar + 8, 0))
        t = ImageDraw.Draw(folha, 'RGBA')
        for lado in (0, lar + 8):
            for i in range(1, 10):
                x, y = lado + lar * i / 10, alt * i / 10
                t.line((x, 0, x, alt), fill=(255, 220, 90, 110))
                t.line((lado, y, lado + lar, y), fill=(255, 220, 90, 110))
                t.text((x + 3, 2), f'{i / 10:g}', font=f, fill=(255, 220, 90, 255), stroke_width=2, stroke_fill=(0, 0, 0, 200))
                t.text((lado + 3, y + 1), f'{i / 10:g}', font=f, fill=(255, 220, 90, 255), stroke_width=2, stroke_fill=(0, 0, 0, 200))
        k = max(1080 / W0, 1920 / H0)
        t.text((6, alt + 4), f'{arq.name}   {W0}x{H0}   em 9:16, zoom ate {max(1.0, 1.3 / k):.1f}', font=f, fill=(230, 230, 235, 255))
        t.text((lar + 14, alt + 4), 'claro = perto' if ok else 'SEM O MODELO: planos simples', font=f, fill=(230, 230, 235, 255))
        nome = f'saida/olhar-{arq.stem}.jpg'
        with trocando(projeto, nome, trocar) as tmp:
            folha.save(tmp, quality=88)
        saidas.append(Path(projeto) / nome)
        diga(f'{saidas[-1]}: {W0}x{H0}, zoom ate {max(1.0, 1.3 / k):.1f} em 9:16')
    if falta():
        diga(f'AVISO: falta {falta()}. A camera funciona com planos simples; para profundidade de verdade:  nex.py preparar --foto')
    return saidas


def gravar_clipe(p, dur, saida, W=1080, H=1920, guardar=None):
    """a receita vira um MP4 mudo. Devolve os avisos"""
    precisa('ffmpeg')
    conferir(p)
    v = Viva(p, W, H, dur, guardar)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', *cor_comum(), '-threads', '4', '-movflags', '+faststart',
                            str(saida)], stdin=subprocess.PIPE)
    for n in range(round(dur * FPS)):
        enc.stdin.write(parede(v.quadro(n / FPS), p, n / FPS, dur).tobytes())
    enc.stdin.close()
    if enc.wait():
        falhar('o ffmpeg nao conseguiu gravar o clipe.')
    return v.avisos()


def _ponto_e_zoom(texto, nome):
    try:
        x, y, z = (float(a) for a in texto.split(','))
        return {'foco': [x, y], 'zoom': z}
    except ValueError:
        falhar(f'--{nome} pede x,y,zoom (ex.: 0.2,0.4,3). Veio "{texto}".')


def registrar(sub):
    p = sub.add_parser('foto', help='foto com vida: olhar (coordenadas e profundidade) ou clipe (camera, luz, vapor, foco)')
    p.add_argument('projeto')
    p.add_argument('acao', choices=['olhar', 'clipe'])
    p.add_argument('fotos', nargs='+')
    p.add_argument('--receita', help='JSON com camera, luz, vapor, nitido, cor (formato no comeco de motor/nexmotor/foto.py)')
    p.add_argument('--de', help='de onde a camera sai: x,y,zoom'); p.add_argument('--ate', help='onde ela chega: x,y,zoom')
    p.add_argument('--dur', type=float, help='segundos do clipe'); p.add_argument('--formato', choices=list(FORMATOS), default='9:16')
    p.add_argument('--saida', help='padrao: midia/<foto>-viva.mp4'); p.add_argument('--rascunho', action='store_true', help='um terco do tamanho')
    p.add_argument('--trocar', action='store_true', help='substitui um arquivo que a pessoa editou')


def executar(a):
    if a.cmd != 'foto':
        return None
    if a.acao == 'olhar':
        olhar(a.projeto, a.fotos, a.trocar)
        return 0
    if len(a.fotos) != 1:
        falhar('um clipe por vez: nex.py foto <projeto> clipe foto.jpg --dur 2 --de ... --ate ...')
    arq = achar(a.projeto, a.fotos[0])
    rec = {}
    if a.receita:
        caminho = Path(a.projeto) / a.receita
        rec = ler(caminho if caminho.exists() else a.receita)
    dur = a.dur or rec.get('dur')
    if not dur or dur < .2:
        falhar('diga a duracao do clipe:  --dur 2')
    if a.de or a.ate:
        if not (a.de and a.ate):
            falhar('--de e --ate andam juntos: de um detalhe a outro.')
        rec['camera'] = [{'t': 0, **_ponto_e_zoom(a.de, 'de')}, {'t': dur, **_ponto_e_zoom(a.ate, 'ate')}]
    if not viva({**rec, 'clipe': arq}):
        falhar('diga de que detalhe a que detalhe a camera vai (--de e --ate) ou passe --receita. Foto parada com zoom lento e slide.')
    for k in ('camera', 'luz', 'nitido'):
        for c in rec.get(k) or []:
            if any(isinstance(c.get(t), str) for t in ('t', 'acende', 'apaga')):
                falhar(f'"{k}": no clipe avulso os tempos sao em segundos. Batida e virada valem no montagem.json.')
    W, H = (round(v / (3 if a.rascunho else 1) / 2) * 2 for v in FORMATOS[a.formato])
    with trocando(a.projeto, a.saida or f'midia/{arq.stem}-viva.mp4', a.trocar) as tmp:
        for aviso in gravar_clipe({**rec, 'clipe': arq}, dur, tmp, W, H, guardados(a.projeto)):
            diga(f'AVISO: {aviso}')
    diga(f'pronto: {Path(a.projeto) / (a.saida or f"midia/{arq.stem}-viva.mp4")}')
    return 0

"""Pessoa editada: da gravacao simples a pessoa cortada, com voz e imagem tratadas e recortada.

    nex.py pessoa <etapa> <projeto> [opcoes]

Etapas (cada uma pode ser refeita sozinha; o original so e lido):
  exame        olha a gravacao, da nota e diz o que tem conserto        (--video arquivo.mp4)
  transcrever  fala/bruto.json, palavra por palavra
  cortar       fala/decisao.json, montagem.json, palavras.json e o texto editavel fala/corte.txt
  voz          ruido, eco leve, timbre; mede antes e depois
  imagem       correcao de cor e luz medida na pele e no fundo (uma so para o video inteiro)
  base         pessoa/base.mp4: cortado, corrigido e com a voz tratada
  conferir     retranscreve o base.mp4 e compara: nenhum corte comeu palavra
  recortar     midia/<id>/ para as cenas do mapa (--mapa ou --trecho id:de:ate)
  cenario      troca o lugar atras dela: --cenario nome|imagem|original|tema, --desfoque N, --cores sombra,luz; --filme gera o video inteiro (--formato 9:16) e confere;
               --camadas deixa a pessoa tratada e a sala separadas, para o estudio sob medida
  amostra      pessoa/amostra.mp4, 7 s de antes e depois
  folha        pessoa/folha.jpg, recorte e cor sobre fundo claro, escuro e laranja
  autorizar    registra a autorizacao para IA em autorizacao.md
  tudo         exame, cortar, base, conferir, amostra
"""
import argparse
import datetime
import difflib
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import voz as voz_motor
from . import vozestudio
from .util import RAIZ, Erro, alheios, cor_comum, diga, falhar, gravar, ler, no_projeto, norm, perfil, precisa, rodar, sair_com_erro, soma, trocando, trocando_pasta

PECAS = RAIZ / 'motores' / 'longo' / 'pessoa'
FPS = 30
SR = 48000
VERSAO_RECORTE = 3
QUADROS_DA_PESSOA = r'(p|f)/\d{5}\.(webp|jpg)|(meta|pessoa)\.json'      # o que o motor grava em midia/<id>/
QUADROS_DO_BLOCO = r'\d{5}\.webp|dados\.json'                              # e em pessoa/recorte/<chave>/
ETAPAS = ['exame', 'transcrever', 'cortar', 'voz', 'imagem', 'base', 'conferir', 'recortar', 'cenario', 'amostra', 'folha', 'autorizar', 'tudo']


def _peca(nome):
    spec = importlib.util.spec_from_file_location(nome, PECAS / f'{nome}.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _np():
    try:
        import numpy as np
        return np
    except ImportError:
        falhar('a edicao de pessoa precisa do numpy:  python3 -m pip install numpy')


def _hash(*partes):
    return hashlib.sha1(json.dumps(partes, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _sha_arq(p):
    return soma(p) if Path(p).exists() else None


# ------------------------------------------------------------------ projeto

class Projeto:
    def __init__(self, nome, videos=None):
        from .projeto import achar
        p = achar(nome, criar=bool(videos))
        if (p / 'mapa.json').exists() and p.name == 'longo':              # apontaram direto para a pasta longo/
            p = p.parent
        self.raiz = p
        self.d = p / 'pessoa'
        self.longo = p if (p / 'mapa.json').exists() else p / 'longo'     # fala/ e midia/ moram no projeto longo
        self.fala = self.longo / 'fala'
        self.d.mkdir(parents=True, exist_ok=True)
        cfg = ler(self.d / 'projeto.json', {})
        if videos:
            arqs = []
            for v in videos:
                v = Path(v).expanduser().resolve()
                if not v.is_file():
                    falhar(f'video nao encontrado: {v}')
                if self.d in v.parents:
                    falhar('passe a gravacao original, nao um arquivo gerado dentro de pessoa/')
                arqs.append(str(v))
            cfg['originais'] = arqs
            gravar(self.d / 'projeto.json', cfg)
        if not cfg.get('originais'):
            falhar('diga qual e a gravacao:  nex.py pessoa exame <projeto> --video gravacao.mp4')
        for a in cfg['originais']:
            if not Path(a).exists():
                falhar(f'a gravacao original sumiu: {a}')
        self.originais = cfg['originais']

    def marca(self, a):
        s = os.stat(a)
        return [a, s.st_size, int(s.st_mtime)]


def info(video):
    r = rodar(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video])
    j = json.loads(r.stdout)
    v = next((s for s in j['streams'] if s['codec_type'] == 'video'), None)
    if not v:
        falhar(f'{video} nao tem imagem')
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)

    def frac(s):
        x, y = s.split('/')
        return float(x) / float(y) if float(y) else 0.0
    rot = 0
    for sd in v.get('side_data_list', []):
        if 'rotation' in sd:
            rot = int(sd['rotation']) % 360
    w, h = v['width'], v['height']
    if rot in (90, 270):
        w, h = h, w
    rf, af = frac(v.get('r_frame_rate', '0/1')), frac(v.get('avg_frame_rate', '0/1'))
    ini = float(j['format'].get('start_time', 0) or 0)
    return {'w': w, 'h': h, 'rotacao': rot, 'fps': round(af or rf, 3), 'vfr': bool(af and rf and abs(rf - af) / rf > .01),
            'duracao': float(j['format'].get('duration', 0)), 'codec': v.get('codec_name'), 'tem_audio': bool(a),
            'atraso_audio': max(0.0, float(a.get('start_time', 0) or 0) - ini) if a else 0.0,
            'cor_hdr': v.get('color_transfer') in ('smpte2084', 'arib-std-b67')}


def tamanho_trabalho(inf):
    w, h = inf['w'], inf['h']
    k = min(1.0, 1920 / max(w, h))
    return int(round(w * k / 2)) * 2, int(round(h * k / 2)) * 2


def quadros_de(video, vf, w, h, extra=()):
    """quadros rgb (HxWx3 uint8) direto do ffmpeg, sem arquivo temporario"""
    np = _np()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', *extra, '-i', str(video), '-an', '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)      # parar de ler no meio nao e erro
    n = w * h * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        if p.poll() is None:
            p.kill()
        p.wait()


def olho():
    """compila o olho.swift uma vez (Mac). Devolve None fora do Mac."""
    if sys.platform != 'darwin' or not shutil.which('swiftc') or os.environ.get('NEX_SEM_VISION'):
        return None
    fonte = PECAS / 'olho.swift'
    alvo = Path(tempfile.gettempdir()) / f'nex-olho-{os.getuid()}-{_hash(fonte.read_text(encoding='utf-8'))}'
    if not alvo.exists():
        diga('compilando o olho da pessoa (so na primeira vez) ...')
        rodar(['swiftc', '-O', fonte, '-o', alvo])
    return alvo


def analisar_video(video, saida, passo):
    o = olho()
    if not o:
        return None
    rodar([o, 'analisar', video, saida, str(passo)])
    return ler(saida)


# ------------------------------------------------------------------ exame

def proxy(pj, arq, inf, n=60):
    """n quadros espalhados pelo video, ja girados, num video de 1 quadro por segundo"""
    alvo = pj.d / 'proxy.mp4'
    w, h = tamanho_trabalho(inf)
    k = min(1.0, 960 / max(w, h))
    w, h = int(w * k) // 2 * 2, int(h * k) // 2 * 2
    n = max(8, min(n, int(inf['duracao'] * 2)))
    passo = inf['duracao'] / n
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{(i + .5) * passo:.3f}', '-i', arq, '-frames:v', '1', '-vf', f'scale={w}:{h}', f'{tmp}/{i:04d}.png'])
        rodar(['ffmpeg', '-v', 'error', '-y', '-framerate', '1', '-i', f'{tmp}/%04d.png', '-c:v', 'libx264', '-crf', '6', '-pix_fmt', 'yuv420p', alvo])
    return alvo, w, h


def rosto_por_pele(rgb):
    """reserva fora do Mac: maior mancha cor de pele na parte de cima"""
    np = _np()
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    cb = 128 - .169 * r - .331 * g + .5 * b
    cr = 128 + .5 * r - .419 * g - .081 * b
    m = (cb > 77) & (cb < 127) & (cr > 135) & (cr < 175)
    h, w = m.shape
    m[int(h * .65):] = False
    if m.mean() < .005:
        return None
    ys, xs = np.nonzero(m)
    x0, x1 = np.percentile(xs, [20, 80])
    y0, y1 = np.percentile(ys, [10, 70])
    return {'x': x0 / w, 'y': y0 / h, 'w': (x1 - x0) / w, 'h': (y1 - y0) / h}


def recorte_rosto(img, f, folga=0.0):
    h, w = img.shape[:2]
    x0 = int(max(0, (f['x'] + f['w'] * folga) * w))
    x1 = int(min(w, (f['x'] + f['w'] * (1 - folga)) * w))
    y0 = int(max(0, (f['y'] + f['h'] * folga) * h))
    y1 = int(min(h, (f['y'] + f['h'] * (1 - folga)) * h))
    return img[y0:y1, x0:x1]


def medir_imagem(quadros, rostos):
    np = _np()

    def luma(x):
        return x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722
    todos, pele, neutros, claros, focos = [], [], [], [], []
    for img, f in zip(quadros, rostos):
        x = img.astype(np.float32) / 255
        Y = luma(x)
        todos.append(Y[::4, ::4].ravel())
        mx, mn = x.max(axis=2), x.min(axis=2)
        sat = (mx - mn) / (mx + 1e-6)
        meio = (mx > .18) & (mx < .95)
        # neutros provaveis: os menos saturados do fundo (com luz colorida ate o branco parece colorido)
        neutro = meio & (sat < min(.55, float(np.percentile(sat[meio], 15)) if meio.any() else .2))
        claro = (mx > .5) & (mx < .95) & (sat < .32)               # reserva: roupa, parede ou objeto quase branco
        if claro.mean() > .02:
            claros.append(np.median(x[claro], axis=0))
        if f:
            hh, ww = Y.shape
            neutro[int(max(0, f['y'] - f['h'] * .6) * hh):, int(max(0, f['x'] - f['w'] * .35) * ww):int(min(1, f['x'] + 1.35 * f['w']) * ww)] = False
            c = recorte_rosto(x, f, .2)
            if c.size:
                pele.append(np.median(c.reshape(-1, 3), axis=0))
                g = luma(c)
                lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
                focos.append(float(np.percentile(np.abs(lap), 95)) / (float(np.percentile(g, 95) - np.percentile(g, 5)) + .05))
        if neutro.mean() > .004:
            neutros.append(np.median(x[neutro], axis=0))
    Y = np.concatenate(todos)
    out = {'luz_p1': float(np.percentile(Y, 1)), 'luz_mediana': float(np.median(Y)), 'luz_p99': float(np.percentile(Y, 99)),
           'estourado_pct': float((Y > .985).mean() * 100), 'preto_pct': float((Y < .02).mean() * 100),
           'foco': float(np.median(focos)) if focos else None}
    out['neutro_rgb'] = [float(v) for v in np.median(np.array(neutros), axis=0)] if neutros else None
    out['neutro_incerto'] = not neutros and bool(claros)
    if out['neutro_incerto']:
        out['neutro_rgb'] = [float(v) for v in np.median(np.array(claros), axis=0)]
    if pele:
        p = np.median(np.array(pele), axis=0)
        out['pele_rgb'] = [float(v) for v in p]
        out['pele_luz'] = float(luma(p))
    return out


def medir_ruido(arq, inf):
    """desvio do ruido (0..255) no quadro em tamanho real, so nas areas lisas (Immerkaer)"""
    np = _np()
    w, h = tamanho_trabalho(inf)
    vals = []
    for frac in (.15, .35, .5, .65, .85):
        for img in quadros_de(arq, f'scale={w}:{h}', w, h, ['-ss', f'{inf["duracao"] * frac:.2f}', '-t', '0.04']):
            Y = img @ np.array([.2126, .7152, .0722], np.float32)
            k = (Y[:-2, :-2] - 2 * Y[:-2, 1:-1] + Y[:-2, 2:] - 2 * Y[1:-1, :-2] + 4 * Y[1:-1, 1:-1] - 2 * Y[1:-1, 2:] + Y[2:, :-2] - 2 * Y[2:, 1:-1] + Y[2:, 2:])
            vals.append(float(np.percentile(np.abs(k), 40)) / 6 / .524)
    return float(np.median(vals)) if vals else 0.0


def deslocamento(a, b):
    np = _np()
    h, w = a.shape
    jan = np.outer(np.hanning(h), np.hanning(w))
    A, B = np.fft.rfft2((a - a.mean()) * jan), np.fft.rfft2((b - b.mean()) * jan)
    R = B * np.conj(A)
    r = np.fft.irfft2(R / (np.abs(R) + 1e-3), s=a.shape)
    y, x = np.unravel_index(int(r.argmax()), r.shape)

    def sub(v0, v1, v2):
        d = v0 - 2 * v1 + v2
        return 0 if abs(d) < 1e-9 else .5 * (v0 - v2) / d
    dx = x + sub(r[y, (x - 1) % w], r[y, x], r[y, (x + 1) % w])
    dy = y + sub(r[(y - 1) % h, x], r[y, x], r[(y + 1) % h, x])
    return [float(dx - w if dx > w / 2 else dx), float(dy - h if dy > h / 2 else dy)]


def medir_tremor(arq, inf):
    """deslocamento entre quadros seguidos (correlacao de fase) em 3 janelas; tremor em % da largura"""
    np = _np()
    w, h = tamanho_trabalho(inf)
    lw = 240
    lh = int(h * lw / w) // 2 * 2
    vals = []
    for frac in (.2, .5, .8):
        ant, traj = None, []
        for img in quadros_de(arq, f'fps={FPS},scale={lw}:{lh}', lw, lh, ['-ss', f'{inf["duracao"] * frac:.2f}', '-t', '2']):
            g = img.mean(axis=2).astype(np.float32)
            if ant is not None:
                traj.append(deslocamento(ant, g))
            ant = g
        if len(traj) > 20:
            t = np.cumsum(np.array(traj), axis=0)
            k = np.ones(15) / 15
            suave = np.stack([np.convolve(np.pad(t[:, i], 7, mode='edge'), k, 'valid') for i in range(2)], axis=1)
            vals.append(float(np.sqrt(((t - suave) ** 2).sum(axis=1).mean())))
    return float(np.median(vals)) / lw * 100 if vals else 0.0


def exame(pj, _a):
    np = _np()
    precisa('ffmpeg', 'ffprobe')
    arq = pj.originais[0]
    inf = info(arq)
    px, pw, ph = proxy(pj, arq, inf)
    quadros = [q.copy() for q in quadros_de(px, 'format=rgb24', pw, ph)]
    an = analisar_video(px, pj.d / 'analise.json', 1)
    if an:
        rostos = [(s.get('rostos') or [None])[0] for s in an['amostras']]
    else:
        rostos = [rosto_por_pele(q) for q in quadros]
        gravar(pj.d / 'analise.json', {'w': pw, 'h': ph, 'amostras': [{'t': i, 'rostos': [r] if r else []} for i, r in enumerate(rostos)]})
    rostos = (rostos + [None] * len(quadros))[:len(quadros)]
    im = medir_imagem(quadros, rostos)
    im['ruido'] = medir_ruido(arq, inf)
    tremor = medir_tremor(arq, inf)
    voz = None
    if inf['tem_audio']:
        V = _peca('voz_pessoa')
        voz = V.medir(V.ler(arq))
    itens = []

    def item(assunto, sit, texto, peso=0):
        itens.append({'assunto': assunto, 'situacao': sit, 'texto': texto, 'desconto': peso})

    curto = min(inf['w'], inf['h'])
    if curto >= 1080:
        item('resolucao', 'bom', f'{inf["w"]}x{inf["h"]}')
    elif curto >= 720:
        item('resolucao', 'limite', f'{inf["w"]}x{inf["h"]}: serve; a aproximacao nos cortes fica em no maximo 10%', .5)
    else:
        item('resolucao', 'sem conserto', f'{inf["w"]}x{inf["h"]}: vai aparecer pequeno; grave em 1080p', 2.5)
    item('quadros', 'conserto' if inf['vfr'] else 'bom', f'{inf["fps"]} por segundo' + (' variaveis: viram 30 fixos' if inf['vfr'] else ''))
    if inf['rotacao']:
        item('rotacao', 'conserto', f'gravado deitado no arquivo (girado {inf["rotacao"]} graus): ja e corrigido')
    if inf['cor_hdr']:
        item('cor', 'limite', 'gravado em HDR: a cor pode sair diferente; desligue o HDR do celular', 1)
    luz = im.get('pele_luz', im['luz_mediana'])
    if im['estourado_pct'] > 4:
        item('estouro', 'sem conserto', f'{im["estourado_pct"]:.0f}% da imagem estourada (branco sem detalhe)', 1.5)
    if luz < .28:
        item('exposicao', 'conserto', f'rosto escuro (luz {luz * 100:.0f} de 100): clareio, mas o ruido sobe junto', 1.5)
    elif luz < .40 and im['luz_p99'] < .85:
        item('exposicao', 'conserto', 'um pouco escuro: clareio', .7)
    elif luz > .76:
        item('exposicao', 'conserto', 'claro demais: baixo um pouco', .7)
    else:
        item('exposicao', 'bom', f'luz do rosto {luz * 100:.0f} de 100')
    n = im['neutro_rgb']
    if n:
        desvio = (n[0] - n[2]) / (sum(n) / 3 + 1e-6)
        if abs(desvio) > .1:
            item('branco', 'conserto', f'branco puxando para o {"amarelo/laranja" if desvio > 0 else "azul"}: corrijo', .8)
        else:
            item('branco', 'bom', 'cores neutras')
    if im['ruido'] > 4:
        item('ruido da imagem', 'conserto', 'granulado forte: limpo de leve, sem alisar a pele', 1)
    elif im['ruido'] > 2:
        item('ruido da imagem', 'conserto', 'um pouco de grao: limpo de leve', .3)
    if im['foco'] is not None:
        if im['foco'] < .10:
            item('foco', 'sem conserto', 'rosto fora de foco: nitidez nao volta; toque no rosto na tela antes de gravar', 2)
        elif im['foco'] < .18:
            item('foco', 'limite', 'foco macio: ganha uma nitidez leve', .5)
        else:
            item('foco', 'bom', 'rosto nitido')
    if tremor > .25:
        item('tremor', 'conserto', 'camera treme: estabilizo (corto uns 3% das bordas)', .7)
    # ombros: o corpo sai pela lateral? (medido nas caixas que o Vision achou)
    try:
        caixas = [s_.get('caixa') for s_ in ler(pj.d / 'analise.json', {}).get('amostras', [])]
    except AttributeError:
        caixas = []
    encosta = encosta_nas_laterais(caixas, pw)
    lados = [k for k, v in encosta.items() if v]
    if lados:
        item('ombros', 'limite', f'o corpo encosta na lateral {" e ".join(lados)}: ' +
             ('a pessoa entra em um cartao com moldura (sem recorte solto)' if len(lados) == 2 else f'a pessoa fica encostada na borda {lados[0]} da tela'), .6)
    elif any(caixas):
        item('ombros', 'bom', 'os dois ombros inteiros: da para recortar solto')
    if inf['h'] > inf['w']:
        item('enquadramento', 'limite', 'gravado em pe: serve, mas o video longo e deitado; na proxima grave na horizontal', 0)
    validos = [r for r in rostos if r]
    pos = None
    if not validos:
        item('posicao', 'sem conserto', 'nao achei rosto na maior parte do video', 1)
    else:
        med = {k: float(np.median([r[k] for r in validos])) for k in 'xywh'}
        pos = {**med, 'presenca': len(validos) / len(rostos)}
        cx = med['x'] + med['w'] / 2
        if med['y'] < .02:
            item('posicao', 'sem conserto', 'o alto da cabeca encosta na borda: afaste o celular', 1)
        elif med['h'] < .08:
            item('posicao', 'limite', 'rosto pequeno no quadro: chegue mais perto', .5)
        else:
            item('posicao', 'bom', f'rosto {"ao centro" if .35 < cx < .65 else "de lado (tudo bem, a montagem escolhe o lugar)"}')
    if voz is None:
        item('audio', 'sem conserto', 'o video nao tem som', 5)
    else:
        snr = voz['relacao_sinal_ruido_db']
        if snr < 15:
            item('ruido do audio', 'limite', f'barulho alto (so {snr:.0f} dB abaixo da voz): limpo parte; sobra um pouco', 2)
        elif snr < 40:
            item('ruido do audio', 'conserto', f'barulho de fundo ({snr:.0f} dB de folga): limpo', .6)
        else:
            item('ruido do audio', 'bom', f'{snr:.0f} dB de folga')
        if voz['queda_apos_fala_db'] < 14:
            item('eco', 'limite', 'muito eco: suavizo, mas nao some; grave perto do microfone, em lugar com tecido', 1.5)
        elif voz['queda_apos_fala_db'] < 24:
            item('eco', 'conserto', 'eco leve: suavizo', .5)
        if voz['estourado_pct'] > .1:
            item('volume', 'sem conserto', 'audio estourado em alguns pontos: afaste o microfone', 1.5)
        elif voz['lufs'] < -24:
            item('volume', 'conserto', f'volume baixo ({voz["lufs"]:.0f} LUFS): acerto em -14', .3)
    nota = max(0, round(10 - sum(i['desconto'] for i in itens), 1))
    dicas_por = {'ombros': 'Grave na horizontal, com os dois ombros inteiros e um palmo de sobra de cada lado.',
                 'exposicao': 'Grave de frente para uma janela ou uma luz, nunca de costas para ela.',
                 'estouro': 'Tire janela e lampada do enquadramento.',
                 'ruido do audio': 'Desligue ventilador e ar; use o fone com microfone a um palmo da boca.',
                 'eco': 'Grave num comodo com cortina, sofa ou cama; parede lisa devolve a voz.',
                 'volume': 'Faca um teste de 10 s falando alto e ouca antes de gravar tudo.',
                 'foco': 'Trave o foco no rosto (segure o dedo na tela) e limpe a lente.',
                 'tremor': 'Apoie o celular em tripe, livro ou parede.',
                 'posicao': 'Celular na altura dos olhos, com um palmo de folga acima da cabeca.',
                 'resolucao': 'Use a camera de tras em 1080p ou 4K, 30 quadros por segundo.',
                 'ruido da imagem': 'Mais luz no rosto tira o granulado.',
                 'branco': 'Use uma so cor de luz: ou a janela, ou a lampada.'}
    dicas = []
    for i in sorted(itens, key=lambda i: -i['desconto']):
        if i['desconto'] and i['assunto'] in dicas_por and dicas_por[i['assunto']] not in dicas:
            dicas.append(dicas_por[i['assunto']])
    res = {'arquivo': arq, 'marca': pj.marca(arq), 'info': inf, 'imagem': im, 'tremor_pct': round(tremor, 3), 'audio': voz,
           'rosto': pos, 'encosta': encosta, 'itens': itens, 'nota': nota, 'dicas': dicas[:3]}
    gravar(pj.d / 'exame.json', res)
    nomes = {'bom': 'bom', 'conserto': 'conserto', 'limite': 'melhora em parte', 'sem conserto': 'sem conserto'}
    md = [f'# Exame da gravacao: nota {nota} de 10', '', f'{Path(arq).name}, {inf["duracao"] / 60:.1f} min', '']
    md += [f'- **{i["assunto"]}** ({nomes[i["situacao"]]}): {i["texto"]}' for i in itens]
    if dicas:
        md += ['', '## Para a proxima gravacao'] + [f'- {d}' for d in dicas[:3]]
    (pj.d / 'exame.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    diga('\n'.join(md))
    return res


def _exame(pj, a):
    e = ler(pj.d / 'exame.json', None)
    if not e or e.get('marca') != pj.marca(pj.originais[0]):
        e = exame(pj, a)
    return e


# ------------------------------------------------------------------ transcricao

def blocos_de_fala(fala, maximo=24.0, junta=.9):
    out = []
    for a, b in fala:
        if out and a - out[-1][1] < junta and b - out[-1][0] <= maximo:
            out[-1][1] = b
        else:
            out.append([a, b])
    return out


def transcrever_audio(arquivo, modelo_nome=None, fala=None, atraso=0.0):
    """[(texto, de, ate)] por palavra, um bloco de fala por vez (o arquivo inteiro esconde as retomadas).
    Falhou, para: em gravacao de pessoa tempo estimado nunca serve para cortar."""
    np = _np()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        falhar('falta o transcritor:  python3 -m pip install faster-whisper\n'
               '(ou grave fala/bruto.json com outra ferramenta: [{"id","texto","de","ate","arquivo"}])')
    V = _peca('voz_pessoa')
    try:
        y = np.array(voz_motor.audio_16k(arquivo), np.float32)
        if atraso:
            y = np.concatenate([np.zeros(int(atraso * 16000), np.float32), y])
        fala = V.regioes_de_fala(y, 16000) if fala is None else fala
        pico = float(np.percentile(np.abs(y), 99.9)) + 1e-6
        y = y * min(8.0, .6 / pico)
        nome = modelo_nome or os.environ.get('NEX_WHISPER', 'medium')
        modelo = WhisperModel(nome, compute_type='int8', cpu_threads=min(8, os.cpu_count() or 4))
        out = []
        blocos = blocos_de_fala(fala)
        for k, (a, b) in enumerate(blocos):
            a0, b0 = max(0, a - .2), min(len(y) / 16000, b + .2)
            zero = np.zeros(3200, np.float32)
            ped = np.concatenate([zero, y[int(a0 * 16000):int(b0 * 16000)], zero]).astype(np.float32)
            segs, _ = modelo.transcribe(ped, language=os.environ.get('NEX_IDIOMA', 'pt'), word_timestamps=True, condition_on_previous_text=False,
                                        initial_prompt='É... hum, tipo, eu, eu ia dizer... hã, então, vou repetir.', beam_size=5, vad_filter=False,
                                        hallucination_silence_threshold=1.0)
            for s in segs:
                if s.no_speech_prob > .8 and s.avg_logprob < -1:
                    continue
                for w in s.words or []:
                    t = w.word.strip()
                    if t:
                        de, ate = w.start - .2 + a0, w.end - .2 + a0
                        out.append((t, max(a0, de), min(b0, max(ate, de + .04))))
            if (k + 1) % 10 == 0:
                diga(f'  transcrevendo: bloco {k + 1} de {len(blocos)}')
    except Exception as e:
        falhar(f'a transcricao falhou em {Path(arquivo).name}: {e}\nSem ela nao ha corte (tempo estimado nao serve).')
    return out


def transcrever(pj, a):
    V = _peca('voz_pessoa')
    marcas = [pj.marca(x) for x in pj.originais]
    est = ler(pj.d / 'transcricao.json', {})
    if (pj.fala / 'bruto.json').exists() and est.get('marcas') in (marcas, None) and not (getattr(a, 'refazer', False) and a.etapa == 'transcrever'):
        return ler(pj.fala / 'bruto.json')
    bruto, regioes = [], {}
    t0 = time.time()
    for arq in pj.originais:
        inf = info(arq)
        if not inf['tem_audio']:
            falhar(f'{Path(arq).name} nao tem som')
        fala = V.regioes_de_fala(V.ler(arq))
        regioes[arq] = fala
        ant = 0.0
        for texto, de, ate in transcrever_audio(arq, getattr(a, 'modelo', None), fala, inf['atraso_audio']):
            de = max(de, ant)
            ate = max(ate, de + .04)
            ant = ate
            bruto.append({'id': f'p{len(bruto) + 1:05d}', 'texto': texto, 'de': round(de, 3), 'ate': round(ate, 3), 'arquivo': arq})
    if not bruto:
        falhar('nao ouvi fala nenhuma na gravacao')
    pj.fala.mkdir(parents=True, exist_ok=True)
    gravar(pj.fala / 'bruto.json', bruto)
    gravar(pj.d / 'transcricao.json', {'marcas': marcas, 'fala': regioes, 'segundos': round(time.time() - t0, 1)})
    diga(f'transcritas {len(bruto)} palavras em {time.time() - t0:.0f} s -> fala/bruto.json')
    return bruto


# ------------------------------------------------------------------ corte

PREENCHE = re.compile(r'^(é{2,}|e{3,}|h[ãa]+|a+h+n*|ahn+|ãh+|eh+|h+m+|h+u+m+|uh+m*|éh+|ham+|ahm+)$')
ANTES_DE_TIPO = {'um', 'uma', 'o', 'que', 'esse', 'este', 'qualquer', 'todo', 'outro', 'mesmo', 'novo', 'cada', 'nenhum', 'algum', 'aquele',
                 'meu', 'seu', 'do', 'no', 'ao', 'primeiro', 'segundo', 'unico', 'qual', 'de', 'por'}
ENFASE = {'nao', 'muito', 'bem', 'ja', 'sim', 'mais', 'muita', 'tao', 'so', 'vai', 'tchau'}
ABERTAS = {'e', 'que', 'de', 'o', 'a', 'um', 'uma', 'para', 'pra', 'com', 'do', 'da', 'no', 'na', 'como', 'mais', 'seu', 'sua', 'se', 'os', 'as', 'em', 'por', 'mas'}
MARCA = re.compile(r'\b(pera ?ai|perai|espera ai|nao espera|espera nao|errei|vou repetir|repetindo|vou falar de novo|corta isso|nao de novo|de novo nao|vamos de novo|vou de novo)\b')


def _cru(t):
    return re.sub(r'[^\wà-ú]', '', t.lower())


def frases(palavras, pausa=.55):
    out = []
    for i, p in enumerate(palavras):
        ant = palavras[i - 1] if i else None
        if not out or ant['arquivo'] != p['arquivo'] or p['de'] - ant['ate'] > pausa or re.search(r'[.!?…]$', ant['texto']):
            out.append([])
        out[-1].append(i)
    return out


def decidir(W):
    """proposta de corte sem roteiro: {indice: motivo} das palavras que saem"""
    fora = {}
    cru = [_cru(p['texto']) for p in W]
    tok = [norm(p['texto']) for p in W]
    for i, p in enumerate(W):
        c = cru[i]
        antes = p['de'] - W[i - 1]['ate'] if i else 1
        depois = W[i + 1]['de'] - p['ate'] if i + 1 < len(W) else 1
        pontua = p['texto'].rstrip()[-1:] in (',', '…') or p['texto'].endswith('..')
        if PREENCHE.match(c):
            fora[i] = 'vicio de fala'
        elif c in ('um', 'uhul', 'uhum', 'aham', 'ahã') and antes > .4 and depois > .4:
            fora[i] = 'vicio de fala'
        elif c in ('é', 'ê') and (p['texto'].endswith(('..', '…')) or (pontua and (antes > .12 or i == 0)) or (p['ate'] - p['de'] > .45 and depois > .12)):
            fora[i] = 'vicio de fala ("é...")'
        elif c == 'tipo' and (i == 0 or tok[i - 1] not in ANTES_DE_TIPO) and (i + 1 >= len(W) or tok[i + 1] != 'de') \
                and (pontua or antes > .15 or depois > .15 or (i - 1) in fora):
            fora[i] = 'vicio de fala ("tipo")'
    fr = frases(W)

    def vivos(f):
        return [i for i in f if i not in fora]

    def tira(f, motivo):
        for i in f:
            fora.setdefault(i, motivo)

    for k, f in enumerate(fr):                    # avisos de erro: "nao, espera, vou repetir"
        v = vivos(f)
        if v and len(v) <= 8 and MARCA.search(' '.join(tok[i] for i in v)):
            tira(v, 'aviso de erro')
            ant = next((vivos(g) for g in reversed(fr[:k]) if vivos(g)), None)
            prox = next((vivos(g) for g in fr[k + 1:] if vivos(g)), None)
            if ant and prox and tok[ant[0]] == tok[prox[0]]:
                tira(ant, 'refeita depois do aviso')
    for k, f in enumerate(fr):                    # frase refeita e falso comeco: fica a ultima
        A_i = vivos(f)
        if len(A_i) < 2:
            continue
        A = [tok[i] for i in A_i]
        fim = W[A_i[-1]]['texto']
        completo = re.search(r'[.!?]$', fim) and not fim.endswith(('..', '…')) and A[-1] not in ABERTAS
        vistos = 0
        for g in fr[k + 1:]:
            B_i = vivos(g)
            if not B_i:
                continue
            vistos += 1
            if vistos > 3 or W[B_i[0]]['de'] - W[A_i[-1]]['ate'] > 30 or W[B_i[0]]['arquivo'] != W[A_i[0]]['arquivo']:
                break
            B = [tok[i] for i in B_i]
            r = difflib.SequenceMatcher(None, A, B[:len(A)], autojunk=False).ratio()
            if len(A) >= 3 and r >= .78 and len(B) >= len(A) - 1:
                tira(A_i, 'frase repetida (ficou a ultima)')
                break
            # refeita com uma palavra trocada: quase a mesma frase, com o mesmo fim
            if len(A) >= 5 and A[-1] == B[-1] and difflib.SequenceMatcher(None, ' '.join(A), ' '.join(B), autojunk=False).ratio() >= .86:
                tira(A_i, 'frase repetida (ficou a ultima)')
                break
            if not completo and len(A) <= 12 and A[:2] == B[:2] and len(B) >= len(A) and r >= .5:
                tira(A_i, 'falso comeco')
                break
    v = [i for i in range(len(W)) if i not in fora]     # gagueira e retomada dentro da frase
    k = 0
    while k < len(v):
        for n in range(6, 0, -1):
            if k + 2 * n > len(v):
                continue
            a, b = [tok[i] for i in v[k:k + n]], [tok[i] for i in v[k + n:k + 2 * n]]
            if a == b and all(a) and not (n == 1 and a[0] in ENFASE) and W[v[k + n]]['de'] - W[v[k + n - 1]]['ate'] < 2.0:
                for i in v[k:k + n]:
                    fora[i] = 'repeticao'
                k += n - 1
                break
        k += 1
    return fora


def intervalos(idx):
    out = []
    for i in idx:
        if out and i == out[-1][1] + 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


def decisao_de(W, ordem, fora):
    out = []
    for a, b in intervalos(ordem):
        m, j = [], a - 1
        while j >= 0 and j in fora:
            if fora[j] not in m:
                m.append(fora[j])
            j -= 1
        out.append({'de_palavra': W[a]['id'], 'ate_palavra': W[b]['id'], 'motivo': 'depois de cortar: ' + ', '.join(reversed(m)) if m else 'mantido'})
    return out


def ordem_de(W, decisao):
    pos = {p['id']: i for i, p in enumerate(W)}
    out = []
    for d in decisao:
        if d.get('de_palavra') not in pos or d.get('ate_palavra') not in pos or pos[d['ate_palavra']] < pos[d['de_palavra']]:
            falhar(f'fala/decisao.json: intervalo invalido {d.get("de_palavra")}..{d.get("ate_palavra")} (veja os ids em fala/bruto.json)')
        out += range(pos[d['de_palavra']], pos[d['ate_palavra']] + 1)
    if len(set(out)) != len(out):
        falhar('fala/decisao.json repete palavras em dois intervalos')
    if not out:
        falhar('a decisao nao mantem nenhuma palavra')
    return out


CABECA = """# Texto do corte. Apague uma linha (ou palavras) e o video perde aquele trecho: depois rode  nex.py pessoa cortar <projeto>
# O que esta entre {chaves} esta fora; tire as chaves para trazer de volta. Trocar a ordem das linhas troca a ordem do video.
# Corrigir a grafia de uma palavra nao corta nada (so arruma a legenda). O [codigo] no comeco da linha fica.
"""


def escrever_texto(pj, W, ordem, fora):
    pos = {i: k for k, i in enumerate(ordem)}
    linhas = []
    ant = -1.0
    for n, f in enumerate(frases(W)):
        chave = min((pos[i] for i in f if i in pos), default=None)
        ant = chave if chave is not None else ant + 1e-3
        partes, motivos, aberto = [], [], []
        for i in f:
            if i in pos:
                if aberto:
                    partes.append('{' + ' '.join(aberto) + '}')
                    aberto = []
                partes.append(W[i].get('corrigido', W[i]['texto']))
            else:
                aberto.append(W[i]['texto'].replace('{', '').replace('}', ''))
                m = fora.get(i, 'fora na decisao')
                if m not in motivos:
                    motivos.append(m)
        if aberto:
            partes.append('{' + ' '.join(aberto) + '}')
        linhas.append((ant, n, f'[{W[f[0]]["id"]}-{W[f[-1]]["id"]}] ' + ' '.join(partes) + ('   # ' + ', '.join(motivos) if motivos else '')))
    (pj.fala / 'corte.txt').write_text(CABECA + '\n'.join(x[2] for x in sorted(linhas)) + '\n', encoding='utf-8')


def ler_texto(pj, W):
    """devolve (ordem, correcoes) a partir do texto editado"""
    pos = {p['id']: i for i, p in enumerate(W)}
    ordem, corr = [], {}
    for n, linha in enumerate((pj.fala / 'corte.txt').read_text(encoding='utf-8').splitlines(), 1):
        linha = linha.strip()
        if not linha or linha.startswith('#'):
            continue
        m = re.match(r'^\[(p\d+)-(p\d+)\]\s*(.*?)(?:\s+#\s.*)?$', linha)
        if not m or m.group(1) not in pos or m.group(2) not in pos:
            falhar(f'fala/corte.txt linha {n}: falta o codigo [p00001-p00009] no comeco, ou ele foi alterado')
        a, b = pos[m.group(1)], pos[m.group(2)]
        fica, dentro = [], True
        for pedaco in re.split(r'([{}])', m.group(3)):
            if pedaco == '{':
                dentro = False
            elif pedaco == '}':
                dentro = True
            elif dentro:
                fica += pedaco.split()
        orig = [norm(W[i]['texto']) or W[i]['texto'] for i in range(a, b + 1)]
        novo = [norm(t) or t for t in fica]
        # casa de tras para frente: de duas copias da mesma palavra vale a ultima (a boa)
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, orig[::-1], novo[::-1], autojunk=False).get_opcodes()[::-1]:
            if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
                for i, j in list(zip(range(i1, i2), range(j1, j2)))[::-1]:
                    oi, nj = len(orig) - 1 - i, len(novo) - 1 - j
                    ordem.append(a + oi)
                    if fica[nj] != W[a + oi]['texto']:
                        corr[W[a + oi]['id']] = fica[nj]
            elif tag in ('replace', 'insert') and j2 > j1:
                falhar(f'fala/corte.txt linha {n}: palavra nova "{" ".join(fica[len(novo) - j2:len(novo) - j1])}" nao existe na gravacao. '
                       'Da para cortar e corrigir grafia; frase nova precisa ser gravada (ou veja references/ia-avancada.md).')
    vistos = set()
    ordem = [i for i in ordem if not (i in vistos or vistos.add(i))]
    if not ordem:
        falhar('o texto ficou vazio: nada sobraria no video')
    return ordem, corr


class Energia:
    def __init__(self, x):
        V = _peca('voz_pessoa')
        np = _np()
        self.e = V.db(V.envelope(x))
        piso = float(np.percentile(self.e, 8))
        teto = float(np.percentile(self.e, 97))
        self.lim = max(piso + 8, teto - 34)
        self.fim = len(x) / SR

    def _i(self, t):
        return max(0, min(len(self.e) - 1, int(t * 100)))

    def estende_fim(self, t, ate, maximo=.35):
        lim = min(ate, t + maximo, self.fim)
        while t < lim and self.e[self._i(t)] > self.lim:
            t += .01
        return t

    def estende_ini(self, t, desde, maximo=.3):
        lim = max(desde, t - maximo, 0)
        while t > lim and self.e[self._i(t - .01)] > self.lim:
            t -= .01
        return t

    def vale(self, a, b):
        """ponto mais silencioso entre a e b"""
        i, j = self._i(a), self._i(b)
        if j <= i:
            return a
        return (i + int(self.e[i:j].argmin()) + .5) / 100


def montar(W, ordem, energias, fala, duracoes, pausa_max=.42):
    """pedacos [arquivo, q0, q1, [indices]] em quadros de 30/s do original"""
    pecas, grupos, avisos = [], [], []
    for i in ordem:
        g = grupos[-1] if grupos else None
        if g and i == g[-1] + 1 and W[i]['arquivo'] == W[g[-1]]['arquivo']:
            fim_frase = re.search(r'[.!?…]$', W[g[-1]]['texto'])
            if W[i]['de'] - W[g[-1]]['ate'] <= (pausa_max + .13 if fim_frase else pausa_max):
                g.append(i)
                continue
        grupos.append([i])
    for g in grupos:
        a, b = W[g[0]], W[g[-1]]
        arq = a['arquivo']
        E = energias[arq]
        ant = W[g[0] - 1] if g[0] > 0 and W[g[0] - 1]['arquivo'] == arq else None
        dep = W[g[-1] + 1] if g[-1] + 1 < len(W) and W[g[-1] + 1]['arquivo'] == arq else None
        fim_frase = bool(re.search(r'[.!?…]$', b['texto']))
        lim = dep['de'] if dep else duracoes[arq]           # o fim: ate a voz morrer, mais um respiro
        fim = E.estende_fim(b['ate'], lim)
        if dep and lim - fim < .06:                         # palavras coladas: corta no vale entre elas
            fim = E.vale(max(b['de'] + .05, b['ate'] - .08), min(dep['ate'], dep['de'] + .08))
        else:
            fim = min(lim - .02 if dep else lim, fim + (.2 if fim_frase else .09))
        lim = ant['ate'] if ant else 0.0
        ini = E.estende_ini(a['de'], lim)
        if ant and ini - lim < .06:
            ini = E.vale(max(ant['de'], ant['ate'] - .08), min(a['ate'] - .05, a['de'] + .08))
        else:
            ini = max(lim + .02 if ant else 0, ini - .1)
        q0 = int(ini * FPS)
        q1 = min(max(q0 + 2, math.ceil(fim * FPS - 1e-6)), int(duracoes[arq] * FPS))
        p = pecas[-1] if pecas else None
        if p and p[0] == arq and p[3][-1] + 1 == g[0] and q0 <= p[2]:          # emenda que nao corta nada
            p[2] = max(p[2], q1)
            p[3] += g
            continue
        if p and p[0] == arq and p[1] <= q0 < p[2] and p[3][-1] < g[0]:
            q0 = p[2]
        pecas.append([arq, q0, max(q1, q0 + 2), list(g)])
    # som de voz sem palavra transcrita e longo: avisar (pode ser palavra que o transcritor perdeu)
    for arq, reg in fala.items():
        for ra, rb in reg:
            if rb - ra >= .8 and not any(p['arquivo'] == arq and p['ate'] > ra and p['de'] < rb for p in W):
                avisos.append((arq, ra, rb))
    return pecas, avisos


def relogio(s):
    return f'{int(s // 60)}:{s % 60:04.1f}'


def cortar(pj, a):
    V = _peca('voz_pessoa')
    W = transcrever(pj, a)
    txt, dec, est_f = pj.fala / 'corte.txt', pj.fala / 'decisao.json', pj.d / 'corte.estado.json'
    est = ler(est_f, {})
    ids = _hash([(p['id'], p['texto']) for p in W])
    fora_p = decidir(W)
    corr = est.get('correcoes', {}) if est.get('ids') == ids else {}
    mudou_txt = txt.exists() and est.get('txt') not in (None, _sha_arq(txt))
    mudou_dec = dec.exists() and est.get('dec') != _sha_arq(dec)
    automatico = [i for i in range(len(W)) if i not in fora_p]
    if getattr(a, 'refazer', False) and a.etapa == 'cortar':
        ordem, origem, corr = automatico, 'proposta da pessoa', {}
    elif mudou_txt and est.get('ids') == ids:
        ordem, corr = ler_texto(pj, W)
        origem = 'texto editado'
    elif dec.exists() and (mudou_dec or est.get('ids') == ids):
        ordem = ordem_de(W, ler(dec))
        origem = 'decisao do roteiro' if mudou_dec else est.get('origem', 'decisao do roteiro')
    else:
        ordem, origem, corr = automatico, 'proposta da pessoa', {}
    for p in W:
        if p['id'] in corr:
            p['corrigido'] = corr[p['id']]
    dentro = set(ordem)
    fora = {i: fora_p.get(i) or 'cortado: ' + origem for i in range(len(W)) if i not in dentro}
    pj.fala.mkdir(parents=True, exist_ok=True)
    gravar(dec, decisao_de(W, ordem, fora))
    escrever_texto(pj, W, ordem, fora)

    tr = ler(pj.d / 'transcricao.json', {})
    energias, fala, duracoes = {}, {}, {}
    for arq in sorted({p['arquivo'] for p in W}):
        x = V.ler(arq)
        energias[arq] = Energia(x)
        fala[arq] = tr.get('fala', {}).get(arq) or V.regioes_de_fala(x)
        duracoes[arq] = min(len(x) / SR, info(arq)['duracao'])
    pecas, avisos = montar(W, ordem, energias, fala, duracoes, getattr(a, 'pausa', None) or .42)
    montagem, palavras, t = [], [], 0
    for k, (arq, q0, q1, idx) in enumerate(pecas):
        montagem.append({'id': f'm{k + 1:04d}', 'arquivo': arq, 'inicio_original': round(q0 / FPS, 4), 'fim_original': round(q1 / FPS, 4),
                         'inicio_final': t, 'fim_final': t + q1 - q0})
        for i in idx:
            de = max(0, W[i]['de'] - q0 / FPS) + t / FPS
            ate = min((q1 - q0) / FPS, W[i]['ate'] - q0 / FPS) + t / FPS
            palavras.append({'id': W[i]['id'], 'texto': W[i].get('corrigido', W[i]['texto']), 'de': round(de, 3), 'ate': round(max(ate, de + .03), 3)})
        t += q1 - q0
    gravar(pj.fala / 'montagem.json', montagem)
    gravar(pj.fala / 'palavras.json', palavras)
    gravar(est_f, {'txt': _sha_arq(txt), 'dec': _sha_arq(dec), 'ids': ids, 'origem': origem, 'correcoes': corr})

    total = sum(duracoes.values())
    final = t / FPS
    grupos = []
    for x0, x1 in intervalos(sorted(fora)):
        g = []
        for i in range(x0, x1 + 1):
            if g and fora[i] != fora[g[-1]]:
                grupos.append(g)
                g = []
            g.append(i)
        grupos.append(g)
    md = [f'# O que saiu ({origem})', '', f'De {total / 60:.1f} min para {final / 60:.1f} min ({total - final:.0f} s a menos, {len(montagem)} pedacos).', '']
    rem = []
    for g in grupos:
        rem.append({'de': W[g[0]]['de'], 'ate': W[g[-1]]['ate'], 'motivo': fora[g[0]], 'texto': ' '.join(W[i]['texto'] for i in g)})
        md.append(f'- {relogio(rem[-1]["de"])}  **{rem[-1]["motivo"]}**: "{rem[-1]["texto"]}"')
    sobra = total - final - sum(r['ate'] - r['de'] for r in rem)
    md += ['', f'Silencios e sobras entre as falas: cerca de {max(0, sobra):.0f} s.']
    if avisos:
        md += ['', '## Conferir: som de voz que o transcritor nao escreveu']
        md += [f'- {relogio(x)} a {relogio(y)} em {Path(q).name}' for q, x, y in avisos]
    (pj.d / 'cortes.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    gravar(pj.d / 'removidos.json', rem)
    diga('\n'.join(md[:40]) + ('\n... (lista completa em pessoa/cortes.md)' if len(md) > 40 else ''))
    diga(f'\ntexto para editar: {txt}')
    return montagem


def _montagem(pj, a):
    est = ler(pj.d / 'corte.estado.json', {})
    m = ler(pj.fala / 'montagem.json', None)
    if m is None or est.get('txt') != _sha_arq(pj.fala / 'corte.txt') or est.get('dec') != _sha_arq(pj.fala / 'decisao.json'):
        m = cortar(pj, a)
    return m


# ------------------------------------------------------------------ voz

def voz(pj, a):
    V = _peca('voz_pessoa')
    forca = getattr(a, 'forca', None)
    forca = 1.0 if forca is None else forca
    saida = []
    for k, arq in enumerate(pj.originais):
        alvo = pj.d / f'voz-{k}.wav'
        ant = ler(pj.d / f'voz-{k}.json', {})
        if getattr(a, 'forca', None) is None and ant:
            forca = ant.get('forca', 1.0)
        ligada = vozestudio.ligada(pj.raiz)
        chave = _hash(pj.marca(arq), forca, vozestudio.versao(), bool(vozestudio.isolador()), ligada)
        if alvo.exists() and ant.get('chave') == chave and not (getattr(a, 'refazer', False) and a.etapa == 'voz'):
            saida.append(alvo)
            continue
        x = V.ler(arq)
        if not ligada or vozestudio.ja_pronta(arq):      # a gravacao ja passou pelo  nex voz-estudio, ou o brief.json pede o som cru
            y, antes, feito, fala = x, V.medir(x), ['ja estava pronta' if ligada else 'sem tratamento, como pede o brief.json'], V.regioes_de_fala(x)
            como = 'pronta' if ligada else 'desligada'
        else:
            y, antes, feito, fala, como = vozestudio.tratar(x, forca)
        V.gravar(alvo, y)
        depois = V.medir(y, fala)
        gravar(pj.d / f'voz-{k}.json', {'chave': chave, 'forca': forca, 'como': como, 'antes': antes, 'depois': depois, 'feito': feito})
        diga(f'voz de {Path(arq).name}: ' + '; '.join(feito))
        for nome, c in (('folga sobre o ruido (dB)', 'relacao_sinal_ruido_db'), ('ruido nas pausas (dBFS)', 'ruido_dbfs'),
                        ('queda apos a fala, eco (dB)', 'queda_apos_fala_db'), ('volume (LUFS)', 'lufs'), ('pico (dBTP)', 'pico_dbtp')):
            diga(f'  {nome:<28} antes {antes[c]:>7}   depois {depois[c]:>7}')
        diga('  (o volume final em -14 LUFS entra no video cortado)')
        saida.append(alvo)
    return saida


# ------------------------------------------------------------------ imagem

def _cube(caminho, ganhos, preto, branco, gama, contraste, sat, n=33):
    np = _np()
    g = np.linspace(0, 1, n)
    B, G, R = np.meshgrid(g, g, g, indexing='ij')              # no .cube o vermelho varia mais rapido
    x = np.stack([R, G, B], axis=-1)
    lin = x ** 2.2 * np.array(ganhos)                          # branco: ganho em luz linear
    lin = np.where(lin > .8, .8 + .2 * np.tanh((lin - .8) / .2), lin)      # o claro nao estoura
    x = np.clip(lin, 0, 1) ** (1 / 2.2)
    x = np.clip((x - preto) / (branco - preto), 0, 1)
    x = x ** gama
    x = x + contraste * x * (1 - x) * (2 * x - 1)              # S suave
    Y = x @ np.array([.2126, .7152, .0722])
    x = np.clip(Y[..., None] + (x - Y[..., None]) * sat, 0, 1)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write(f'LUT_3D_SIZE {n}\n')
        f.write('\n'.join(f'{a:.5f} {b:.5f} {c:.5f}' for a, b, c in x.reshape(-1, 3)))
        f.write('\n')


def imagem(pj, a):
    np = _np()
    e = _exame(pj, a)
    m = e['imagem']
    ganhos = [1.0, 1.0, 1.0]
    n = m.get('neutro_rgb')
    if n:
        lin = np.array(n) ** 2.2
        g = np.clip((lin.mean() / lin) ** (.35 if m.get('neutro_incerto') else .7), .82, 1.22)      # sem parede neutra: meia forca
        ganhos = [float(v) for v in g / (g @ np.array([.2126, .7152, .0722]))]
    if m.get('pele_rgb'):                                     # a pele nao pode sair azulada nem verde
        p = np.array(m['pele_rgb']) * np.array(ganhos) ** (1 / 2.2)
        if p[0] < p[2] * 1.12 or p[0] < p[1] * 1.04:
            ganhos = [1 + (v - 1) * .4 for v in ganhos]
    preto = float(np.clip(m['luz_p1'] - .012, 0, .06))
    branco = float(np.clip(m['luz_p99'] + .05, .86, 1.0))
    # exposicao: so corrige fora da faixa natural (pele escura nao vira pele clara)
    luz = m.get('pele_luz', m['luz_mediana'])
    luz = max(.05, min(.95, (luz - preto) / (branco - preto)))
    alvo = luz
    if luz < .40:
        alvo = min(.46, luz + (.46 - luz) * (.75 if m['luz_p99'] < .85 else .4))
    elif luz > .70:
        alvo = luz - (luz - .66) * .6
    gama = float(np.clip(math.log(alvo) / math.log(luz), .68, 1.25))
    sat = 1.05 if m['luz_mediana'] < .5 else 1.03
    _cube(pj.d / 'cor.cube', ganhos, preto, branco, gama, .14, sat)
    filtros = []
    if m['ruido'] > 4:
        filtros.append('hqdn3d=3:2.5:4:4')
    elif m['ruido'] > 2:
        filtros.append('hqdn3d=1.5:1.2:3:3')
    depois = []
    if m['foco'] is not None and m['foco'] < .2 and m['ruido'] <= 4:
        depois.append('cas=0.3')
    elif m['ruido'] <= 2:
        depois.append('cas=0.12')
    cor = {'ganhos': [round(v, 3) for v in ganhos], 'preto': round(preto, 3), 'branco': round(branco, 3), 'gama': round(gama, 3),
           'saturacao': sat, 'antes_do_lut': filtros, 'depois_do_lut': depois, 'estabilizar': e['tremor_pct'] > .25,
           'cube': _sha_arq(pj.d / 'cor.cube'), 'marca': e['marca'], 'medidas': _hash(e['imagem'], e['tremor_pct'])}
    gravar(pj.d / 'cor.json', cor)
    px = pj.d / 'proxy.mp4'
    meio = max(0, int(info(px)['duracao'] / 2))
    rodar(['ffmpeg', '-v', 'error', '-y', '-ss', str(meio), '-i', px, '-frames:v', '1', '-filter_complex',
           f'[0:v]split[a][b];[b]{filtro_cor(pj, cor)},format=yuv420p[c];[a][c]hstack', '-q:v', '2', pj.d / 'cor.jpg'])
    diga(f'cor: branco x{cor["ganhos"]}, gama {cor["gama"]}, preto {cor["preto"]}, branco {cor["branco"]} -> pessoa/cor.jpg (antes | depois)')
    return cor


def _esc(p):
    return str(p).replace('\\', '/').replace(':', '\\:').replace("'", "\\'")


def filtro_cor(pj, cor):
    return ','.join(cor['antes_do_lut'] + [f"lut3d=file='{_esc(pj.d / 'cor.cube')}':interp=tetrahedral"] + cor['depois_do_lut'])


def _cor(pj, a):
    c = ler(pj.d / 'cor.json', None)
    e = _exame(pj, a)
    if not c or c.get('marca') != pj.marca(pj.originais[0]) or c.get('medidas') != _hash(e['imagem'], e['tremor_pct']) or c.get('cube') != _sha_arq(pj.d / 'cor.cube'):
        c = imagem(pj, a)
    return c


# ------------------------------------------------------------------ base

def comandos_estabilizar(arq, q0, n, W, H, destino):
    """sendcmd para o crop seguir o tremor do trecho (so translacao)"""
    np = _np()
    lw = 240
    lh = int(H * lw / W) // 2 * 2
    ant, traj = None, [[0.0, 0.0]]
    for img in quadros_de(arq, f'fps={FPS},scale={lw}:{lh}', lw, lh, ['-ss', f'{q0 / FPS:.4f}', '-t', f'{n / FPS:.4f}']):
        g = img.mean(axis=2).astype(np.float32)
        if ant is not None:
            d = deslocamento(ant, g)
            traj.append([traj[-1][0] + d[0], traj[-1][1] + d[1]])
        ant = g
    t = np.array(traj)
    jan = max(1, min(31, (len(t) - 1) // 2 * 2 + 1))
    k = np.ones(jan) / jan
    suave = np.stack([np.convolve(np.pad(t[:, i], jan // 2, mode='edge'), k, 'valid') for i in range(2)], axis=1)
    d = (t - suave) * (W / lw)
    cw, ch = int(W * .97) // 2 * 2, int(H * .97) // 2 * 2
    mx, my = (W - cw) / 2, (H - ch) / 2
    linhas = [f'{max(0, (i - .5) / FPS):.4f} crop@estab x {mx + max(-mx, min(mx, dx)):.2f}, crop@estab y {my + max(-my, min(my, dy)):.2f};' for i, (dx, dy) in enumerate(d)]
    destino.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    return f"sendcmd=f='{_esc(destino)}',crop@estab=w={cw}:h={ch}:x={mx:.0f}:y={my:.0f},scale={W}:{H}:flags=lanczos"


def registrar_voz(pj):
    """a voz tratada vira a faixa de voz do video longo (as outras faixas do audio.json ficam)"""
    arq = pj.longo / 'audio.json'
    audio = ler(arq, {})
    audio['voz'] = [{'arquivo': os.path.relpath(pj.d / 'base.wav', pj.longo), 'no_video': 0}]
    pj.longo.mkdir(parents=True, exist_ok=True)
    gravar(arq, audio)


def registrar_midia(pj, ids):
    """o motor longo acha a imagem ja corrigida (e nao recorta de novo: o recorte daqui vem pronto em midia/<id>/p)"""
    arq = pj.longo / 'midia.json'
    cat = ler(arq, [])
    lista = cat if isinstance(cat, list) else cat.get('midias', cat.get('itens', []))
    lista[:] = [m for m in lista if m.get('id') not in ids]
    lista += [{'id': i, 'para_que': 'pessoa', 'origem': 'gravacao do usuario', 'arquivo': os.path.relpath(pj.d / 'base.mp4', pj.longo),
               'licenca': 'do usuario', 'recorte': False, 'situacao': 'pronto'} for i in ids]
    gravar(arq, cat)


def base(pj, a):
    np = _np()
    V = _peca('voz_pessoa')
    montagem = _montagem(pj, a)
    cor = _cor(pj, a)
    wavs = voz(pj, a)
    W, H = tamanho_trabalho(info(pj.originais[0]))
    segs = no_projeto(pj.raiz, pj.d / 'segmentos', escrita=True)
    segs.mkdir(exist_ok=True)
    feitos, reaproveitados, lista = 0, 0, []
    t0 = time.time()
    for m in montagem:
        arq = m['arquivo']
        q0, n = round(m['inicio_original'] * FPS), m['fim_final'] - m['inicio_final']
        chave = _hash(pj.marca(arq), q0, n, W, H, cor['cube'], cor['antes_do_lut'], cor['depois_do_lut'], cor['estabilizar'], 3)
        alvo = segs / f'{chave}.mp4'
        lista.append(alvo)
        if alvo.exists():
            reaproveitados += 1
            continue
        vf = [f'fps={FPS}', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos', f'crop={W}:{H}']
        if cor['estabilizar']:
            vf.append(comandos_estabilizar(arq, q0, n, W, H, segs / f'{chave}.cmd'))
        vf.append(filtro_cor(pj, cor))
        vf += ['tpad=stop_mode=clone:stop_duration=1', 'format=yuv420p']
        tmp = segs / f'{chave}.parte.mp4'
        rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{q0 / FPS:.4f}', '-i', arq, '-an', '-vf', ','.join(vf), '-frames:v', str(n),
               '-c:v', 'libx264', '-preset', 'fast', '-crf', '15', '-g', str(FPS), '-video_track_timescale', '15360', tmp])
        tmp.rename(alvo)
        feitos += 1
        if feitos % 50 == 0:
            diga(f'  {feitos + reaproveitados} de {len(montagem)} pedacos')
    nomes = {p.stem for p in lista}
    for velho in segs.iterdir():                     # cortes antigos nao acumulam; o que nao tem nome dado pelo motor e da pessoa e fica
        if re.fullmatch(r'[0-9a-f]{16}(\.parte\.mp4|\.mp4|\.cmd)', velho.name) and velho.stem not in nomes and not velho.is_dir():
            velho.unlink()
    (segs / 'lista.txt').write_text(''.join(f"file '{p.name}'\n" for p in lista), encoding='utf-8')
    mudo = pj.d / 'base.mudo.mp4'
    rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', segs / 'lista.txt', '-c', 'copy', mudo])
    audios = {arq: V.ler(w) for arq, w in zip(pj.originais, wavs)}
    partes = []
    por_q = SR // FPS
    for m in montagem:
        x = audios[m['arquivo']]
        s0, n = round(m['inicio_original'] * FPS) * por_q, (m['fim_final'] - m['inicio_final']) * por_q
        ped = np.zeros(n, np.float32)
        tr = x[s0:s0 + n]
        ped[:len(tr)] = tr
        f = min(int(.012 * SR), n // 2)
        rampa = np.sin(np.linspace(0, np.pi / 2, f)) ** 2
        ped[:f] *= rampa
        ped[-f:] *= rampa[::-1]
        partes.append(ped)
    tmpw = pj.d / 'base.cru.wav'
    V.gravar(tmpw, np.concatenate(partes))
    med = V.volume_final(tmpw, pj.d / 'base.wav')
    tmpw.unlink()
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', mudo, '-i', pj.d / 'base.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
           '-c:a', 'aac', '-b:a', '256k', '-metadata', f'comment={V.MARCA}', '-movflags', '+faststart', pj.d / 'base.mp4'])
    mudo.unlink()
    total = montagem[-1]['fim_final']
    gravar(pj.d / 'base.json', {'w': W, 'h': H, 'fps': FPS, 'quadros': total, 'emendas': [m['inicio_final'] for m in montagem[1:]],
                                'chaves': [p.stem for p in lista], 'lufs': med['lufs'], 'pico_dbtp': med['pico_dbtp'],
                                'montagem': _sha_arq(pj.fala / 'montagem.json'), 'vozes': _chaves_da_voz(pj)})
    registrar_voz(pj)
    diga(f'base pronta: pessoa/base.mp4 ({W}x{H}, {total / FPS:.1f} s, {med["lufs"]} LUFS, pico {med["pico_dbtp"]} dBTP); '
         f'{feitos} pedacos feitos, {reaproveitados} reaproveitados, {time.time() - t0:.0f} s')
    return pj.d / 'base.mp4'


def _chaves_da_voz(pj):
    return [ler(pj.d / f'voz-{k}.json', {}).get('chave') for k in range(len(pj.originais))]


def _base(pj, a):
    _montagem(pj, a)
    b = ler(pj.d / 'base.json', None)
    if not (b and (pj.d / 'base.mp4').exists() and b.get('montagem') == _sha_arq(pj.fala / 'montagem.json')
            and b.get('vozes', _chaves_da_voz(pj)) == _chaves_da_voz(pj)):           # `pessoa voz --forca` refez a voz: a base antiga nao serve
        base(pj, a)
        b = ler(pj.d / 'base.json')
    return b


# ------------------------------------------------------------------ conferir

def conferir(pj, a):
    V = _peca('voz_pessoa')
    _base(pj, a)
    esperado = ler(pj.fala / 'palavras.json')
    x = V.ler(pj.d / 'base.wav')
    ouvido = transcrever_audio(pj.d / 'base.wav', getattr(a, 'modelo', None))
    A = [norm(p['texto']) for p in esperado]
    B = [norm(t) for t, _, _ in ouvido]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    iguais = sum(b.size for b in sm.get_matching_blocks())
    difs = voz_motor.trocas([(p['texto'], p['de']) for p in esperado], [o[0] for o in ouvido])
    reg = V.regioes_de_fala(x)
    pausas = [b[0] - a_[1] for a_, b in zip(reg, reg[1:])]
    res = {'palavras_esperadas': len(A), 'ouvidas_iguais': iguais, 'pct': round(100 * iguais / max(1, len(A)), 1),
           'maior_pausa_s': round(max(pausas, default=0), 2), 'diferencas': difs}
    gravar(pj.d / 'conferencia.json', res)
    diga(f'conferencia do corte: {iguais} de {len(A)} palavras reconhecidas de novo ({res["pct"]}%), maior pausa {res["maior_pausa_s"]} s')
    for d in difs[:12]:
        diga(f'  ouvir em {relogio(d["t"])}: era "{d["esperado"]}", ouvi "{d["ouvido"]}"')
    return res


# ------------------------------------------------------------------ recorte

def cenas_com_pessoa(pj, a, total):
    if getattr(a, 'trecho', None):
        out = []
        for s in a.trecho:
            p = s.split(':')
            if len(p) != 3:
                falhar('--trecho e  id:de:ate  em segundos do video final, ex.: abertura:0:8')
            de, ate = max(0, round(float(p[1]) * FPS)), min(total, round(float(p[2]) * FPS))
            if ate <= de:
                falhar(f'trecho vazio: {s}')
            out.append({'cena': p[0], 'midia': p[0], 'de': de, 'ate': ate, 'modo': getattr(a, 'modo', None) or 'recorte'})
        return out
    arq = Path(a.mapa) if getattr(a, 'mapa', None) else (pj.longo / 'mapa.json' if (pj.longo / 'mapa.json').exists() else pj.raiz / 'mapa.json')
    mapa = ler(arq)
    out = []
    for c in mapa.get('cenas', []):
        p = c.get('pessoa')
        if not p:
            continue
        de, ate = int(c['de']), int(c['ate'])
        if de >= total:
            falhar(f'a cena {c["id"]} comeca depois do fim da fala ({total} quadros)')
        out.append({'cena': c['id'], 'midia': p.get('midia') or c['id'], 'de': de, 'ate': min(ate, total), 'modo': p.get('modo', 'recorte')})
    if not out:
        falhar(f'nenhuma cena com pessoa em {arq}')
    return out


def fatiar(de, ate, maximo=12 * FPS):
    n = ate - de
    k = max(1, math.ceil(n / maximo))
    passo = math.ceil(n / k)
    return [(x, min(ate, x + passo)) for x in range(de, ate, passo)]


def webp(caminho, rgba):
    from PIL import Image
    Image.fromarray(rgba, 'RGBA').save(caminho, quality=94, method=2, alpha_quality=100)


def _rede(R):
    try:
        return R.Onnx()
    except ImportError:
        falhar('neste computador o recorte usa o onnxruntime:  python3 -m pip install onnxruntime\n'
               'Se voce ja tem outro recortador, defina NEX_RECORTADOR="comando {entrada} {saida}".')
    except OSError as e:
        falhar(f'nao consegui baixar o modelo de recorte ({e}). Confira a internet e rode de novo, ou baixe voce mesmo\n{R.MODELO_URL}\ne aponte NEX_RECORTE_MODELO para o arquivo.')


def recortar_bloco(pj, a, b, de, ate, W, H, destino):
    """quadros [de, ate) do base.mp4 -> destino/NNNNN.webp. Tudo em fluxo: nada de PNG no disco."""
    np = _np()
    R = _peca('recorte_pessoa')
    ov = 10
    d0, d1 = max(0, de - ov), min(b['quadros'], ate + ov)
    destino.mkdir(parents=True, exist_ok=True)
    onnx = getattr(a, 'recortador', None) == 'onnx'
    olhos = olho()
    with tempfile.TemporaryDirectory(prefix='nex-recorte-') as tmp:
        tmp = Path(tmp)
        ped = tmp / 'p.mp4'
        rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{d0 / FPS:.4f}', '-i', pj.d / 'base.mp4', '-an', '-frames:v', str(d1 - d0),
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-pix_fmt', 'yuv420p', ped])
        analise = analisar_video(ped, tmp / 'a.json', .2) or {'amostras': []}
        externo = os.environ.get('NEX_RECORTADOR')
        rede = None
        if externo and not onnx:
            import shlex
            rodar([x.replace('{entrada}', str(ped)).replace('{saida}', str(tmp / 'm.mp4')) for x in shlex.split(externo)])
        elif olhos and not onnx:
            r = rodar([olhos, 'mascara', ped, tmp / 'm.mp4', shutil.which('ffmpeg'), 'pessoa' if getattr(a, 'sem_objetos', False) else 'frente'])
            diga('  ' + r.stdout.decode(errors='replace').strip())
        else:
            rede = _rede(R)
        mascaras = None if rede else quadros_de(tmp / 'm.mp4', f'scale={W}:{H}:in_range=pc:out_range=pc,format=rgb24', W, H)
        areas = []

        def alfas():
            for img in quadros_de(ped, f'scale={W}:{H}', W, H):
                x = img.astype(np.float32) / 255
                m = rede.mascara(x) if rede else next(mascaras)[..., 0].astype(np.float32) / 255
                yield x, R.refinar(x, m)

        with ThreadPoolExecutor(4) as pool:
            tarefas = []

            def solta(i, ant, atual, prox):
                if not de <= d0 + i < ate:
                    return
                x, al = atual
                al = R.estabilizar(ant[1], al, prox[1], ant[0], x, prox[0])
                cor = x if getattr(a, 'sem_descontaminar', False) else R.descontaminar(x, al)
                al8 = (al * 255 + .5).astype(np.uint8)
                rgba = np.dstack([(np.clip(cor, 0, 1) * 255 + .5).astype(np.uint8), al8])
                rgba[al8 < 3] = 0
                mini = al8[::4, ::4]
                ys, xs = np.nonzero(mini > 128)
                areas.append({'q': d0 + i - de, 'area': round(float(len(xs)) / mini.size, 4),
                              'caixa': [round(float(v), 4) for v in (xs.min() * 4 / W, ys.min() * 4 / H, min(1, (xs.max() + 1) * 4 / W), min(1, (ys.max() + 1) * 4 / H))] if len(xs) else None})
                tarefas.append(pool.submit(webp, destino / f'{d0 + i - de + 1:05d}.webp', rgba))
                while len(tarefas) > 8:
                    tarefas.pop(0).result()

            janela, i = [], 0
            for par in alfas():
                janela.append(par)
                if len(janela) == 2 and i == 0:
                    solta(0, janela[0], janela[0], janela[1])
                    i = 1
                elif len(janela) == 3:
                    solta(i, *janela)
                    janela.pop(0)
                    i += 1
            if janela:
                solta(i, janela[0], janela[-1], janela[-1])
            for t in tarefas:
                t.result()
    faltam = [k for k in range(ate - de) if not (destino / f'{k + 1:05d}.webp').exists()]
    if faltam:
        falhar(f'o recorte nao gerou {len(faltam)} quadros do trecho {de}..{ate}')
    if not areas or max(x['area'] for x in areas) < .01:
        falhar(f'nao achei pessoa no trecho {de / FPS:.1f}s..{ate / FPS:.1f}s')
    amostras = []
    for s in analise['amostras']:
        q = d0 + round(s['t'] * FPS) - de
        if 0 <= q < ate - de:
            f = (s.get('rostos') or [None])[0]
            amostras.append({'q': q, 'rosto': [round(f[k], 4) for k in 'xywh'] if f else None, 'olhar': round(f.get('olhar', 0), 3) if f else 0,
                             'maos': [[round(h['x'], 4), round(h['y'], 4), round(h.get('dx', 0), 3), round(h.get('dy', 0), 3)] for h in s.get('maos', [])]})
    areas.sort(key=lambda x: x['q'])
    gravar(destino / 'dados.json', {'amostras': amostras, 'areas': areas})


def encosta_nas_laterais(caixas, larg):
    """o corpo (ou um objeto que cruza o corpo) sai pela lateral da filmagem? caixas [x0,y0,x1,y1] em fracao do quadro.
    Vale quando acontece em 5% dos quadros ou mais: o recorte solto mostraria um corte reto no ar."""
    caixas = [c for c in caixas if c]
    margem = max(.008, 5 / max(1, larg))
    return {'esquerda': bool(caixas) and sum(c[0] <= margem for c in caixas) >= .05 * len(caixas),
            'direita': bool(caixas) and sum(c[2] >= 1 - margem for c in caixas) >= .05 * len(caixas)}


def resumo_pessoa(amostras, areas, w, h):
    np = _np()
    rostos = [s['rosto'] for s in amostras if s.get('rosto')]
    caixas = [x['caixa'] for x in areas if x['caixa']]
    rosto = [round(float(v), 4) for v in np.median(np.array(rostos), axis=0)] if rostos else None
    caixa = [round(float(v), 4) for v in (min(c[0] for c in caixas), float(np.percentile([c[1] for c in caixas], 3)), max(c[2] for c in caixas), max(c[3] for c in caixas))]
    olhar = float(np.median([s['olhar'] for s in amostras])) if amostras else 0.0
    cx = rosto[0] + rosto[2] / 2 if rosto else .5
    voto = 0.0                                                  # mao levantada para um lado conta mais que o olhar
    for s in amostras:
        for x, y, _dx, _dy in s.get('maos', []):
            if rosto and y < rosto[1] + rosto[3] * 3 and abs(x - cx) > rosto[2] * .7:
                voto += 1 if x > cx else -1
    voto /= max(1, len(amostras))
    pede = 'direita' if voto > .25 else 'esquerda' if voto < -.25 else 'direita' if olhar > .06 else 'esquerda' if olhar < -.06 else None
    return {'rosto': rosto, 'caixa': caixa, 'olhar': round(olhar, 3), 'aponta': pede, 'w': w, 'h': h,
            'encosta': encosta_nas_laterais(caixas, w)}


def midia_js(raiz, pasta):
    from .midia import gravar_catalogo
    todos = {d.parent.name: ler(d) for d in sorted(pasta.glob('*/meta.json')) if not d.parent.name.startswith('.')}
    gravar_catalogo(raiz, pasta / 'midia.js', todos, 'window.MIDIA=Object.assign(window.MIDIA||{},%s);\n')


# ------------------------------------------------------------------ cenario

def escolha_cenario(pj, a):
    """o que vale, nesta ordem: o pedido agora, o que o projeto ja usa, o estilo do canal e o padrao do catalogo"""
    guardado = ler(pj.d / 'cenario.json', {})
    canal = (ler(pj.longo / 'estilo.json', {}) or {}).get('pessoa') or {}
    pedido, desf = getattr(a, 'cenario', None), getattr(a, 'desfoque', None)
    nome = pedido or guardado.get('cenario') or canal.get('cenario')
    if desf is None:
        desf = guardado.get('desfoque', canal.get('desfoque', 1.0))
    if not 0 <= float(desf) <= 3:
        falhar('--desfoque vai de 0 (nitido) a 3; o padrao e 1')
    try:
        ficha = _peca('cenario_pessoa').achar(nome)
    except ValueError as e:
        falhar(str(e))
    cores = getattr(a, 'cores', None)
    if cores:
        par = [x.strip() for x in cores.split(',')]
        if len(par) != 2 or not all(re.fullmatch(r'#[0-9a-fA-F]{6}', x) for x in par):
            falhar('--cores e a cor da sombra e a da luz, ex.: --cores "#111d32,#e8a35c"')
        cores = {'sombra': par[0], 'luz': par[1]}
    cores = cores or guardado.get('cores') or canal.get('cores')
    if ficha.get('origem') == 'imagem da pessoa' and pj.raiz.resolve() not in Path(ficha['arquivo']).parents:
        copia = pj.d / f'cenario-{_sha_arq(ficha["arquivo"])[:8]}{Path(ficha["arquivo"]).suffix.lower()}'      # o projeto nao depende de arquivo de fora
        copia.parent.mkdir(parents=True, exist_ok=True)
        if not copia.exists():
            shutil.copy(ficha['arquivo'], copia)
        ficha['arquivo'] = str(copia.resolve())
    if pedido or cores != guardado.get('cores') or getattr(a, 'desfoque', None) is not None:
        gravar(pj.d / 'cenario.json', {'cenario': ficha.get('arquivo') if ficha.get('origem') == 'imagem da pessoa' else ficha['nome'], 'desfoque': float(desf),
                                       **({'cores': cores} if cores else {})})
    return {**ficha, **({'cores': {**(ficha.get('cores') or {}), **cores}} if cores else {})}, float(desf), bool(nome)


FORMATOS = {'16:9': (1920, 1080), '9:16': (1080, 1920), '1:1': (1080, 1080), '4:5': (1080, 1350)}


def onde_ela_esta(pj, b):
    """o rosto [x, y, w, h] e o corpo [x0, y0, x1, y1] no quadro da gravacao, em fracao; None no que nao deu para achar"""
    np = _np()
    am = ler(pj.d / 'analise.json', {}).get('amostras', [])
    rostos = [[s['rostos'][0][k] for k in 'xywh'] for s in am if s.get('rostos')]
    if not rostos:
        w, h = b['w'] // 4 * 2, b['h'] // 4 * 2
        achados = [rosto_por_pele(x) for k in (.2, .35, .5, .65, .8)
                   for x in quadros_de(pj.d / 'base.mp4', f'scale={w}:{h}', w, h, ['-ss', f'{b["quadros"] / FPS * k:.3f}', '-t', '0.02'])]
        rostos = [[f[k] for k in 'xywh'] for f in achados if f]
    caixas = [s['caixa'] for s in am if s.get('caixa')]
    return ([round(float(v), 4) for v in np.median(np.array(rostos), axis=0)] if rostos else None,
            [round(float(v), 4) for v in np.median(np.array(caixas), axis=0)] if caixas else None)


def enquadrar(w, h, rosto, corpo, formato=None):
    """-> (W, H, [escala, x, y]) da gravacao no quadro de saida, e um aviso. Quem fala fica centrado, o pe da filmagem no pe do quadro,
    e o corte lateral da filmagem nunca aparece se der para esconder"""
    W, H = FORMATOS[formato] if formato else (w, h)
    if abs(W / H - w / h) < .02:
        return W, H, [W / w, 0.0, 0.0], None
    x, y, rw, rh = rosto or [.38, .25, .24, .24 * w / h * 1.1]
    if W < w * H / h:                                                               # em pe manda a largura do rosto: 51% do quadro, ate 57% se os olhos ficarem baixos
        k = min(.57 * W / (rw * w), max(.51 * W / (rw * w), .50 * H / ((1 - y - rh * .4) * h)))
    else:
        k = .40 * H / (rh * h)
    lados = [bool(corpo) and corpo[0] < .01, bool(corpo) and corpo[2] > .99]
    teto = .60 * H / (rh * h)
    if corpo and corpo[1] < .01:                                                    # o cabelo sai por cima da filmagem
        k = max(k, min(teto, H / h))
    cx = (x + rw / 2) * w
    precisa_de = max([W / 2 / cx] * lados[0] + [W / 2 / (w - cx)] * lados[1], default=0)
    k = max(k, min(teto, precisa_de))
    dx, dy = W / 2 - cx * k, max(H - h * k, .43 * H - (y + rh * .4) * h * k)
    if lados[0]:
        dx = min(dx, 0)
    if lados[1]:
        dx = max(dx, W - w * k)
    sobra = [n for n, falta in (('esquerda', lados[0] and dx > 1), ('direita', lados[1] and dx + w * k < W - 1)) if falta]
    aviso = (f'neste formato o corte lateral da filmagem aparece ({" e ".join(sobra)}): o corpo sai pelo lado do quadro original. '
             f'Prefira o formato da gravacao') if sobra else None
    return W, H, [round(float(v), 4) for v in (k, dx, dy)], aviso


def no_quadro(rosto, w, h, W, H, lugar):
    k, dx, dy = lugar
    return rosto and [round(v, 4) for v in ((rosto[0] * w * k + dx) / W, (rosto[1] * h * k + dy) / H, rosto[2] * w * k / W, rosto[3] * h * k / H)]


# em pe: largura do rosto no quadro (ao menos) e os olhos, no maximo, a esta altura; deitado: a altura do rosto
PLANOS = {True: {'aberto': (.34, .50), 'medio': (.44, .415), 'perto': (.58, .41)}, False: {'aberto': (.31, .53), 'medio': (.37, .50), 'perto': (.52, .44)}}
NITIDEZ = 2.2                                              # cada ponto da gravacao vira no maximo isto de largura num quadro de 1080


def rosto_provavel(w, h):
    """onde costuma estar o rosto de quem fala, quando nenhum foi achado (de costas, coberto)"""
    return [.38, .25, .24, round(.24 * w / h * 1.1, 4)]


def planos(w, h, W, H, rosto, olhos, corpo):
    """-> ({'aberto'|'medio'|'perto': [escala, x, y]} da gravacao no quadro W x H, avisos). O pe da filmagem nunca fica acima do pe do quadro:
    se a gravacao acaba perto do rosto, a camera chega mais perto em vez de deixar vazio"""
    x, y, rw, rh = rosto or rosto_provavel(w, h)
    olho = olhos if olhos else y + rh * .25
    em_pe, corpo = W < H, corpo or [.2, .1, .8, 1]
    limite = max(NITIDEZ * min(W, H) / 1080, W / w, H / h)
    lados = [corpo[0] < .01, corpo[2] > .99]
    cx, fora, avisos = (x + rw / 2) * w, {}, []
    for nome, (tam, teto) in PLANOS[em_pe].items():
        k = max(tam * W / (rw * w) if em_pe else tam * H / (rh * h), (1 - teto) * H / ((1 - olho) * h))
        if nome == 'perto':
            k = max(k, fora['medio'][0] * 1.16)
        k = max(k, W / 2 / cx if lados[0] else 0, W / 2 / (w - cx) if lados[1] else 0)       # o corte lateral da filmagem nao aparece
        k = min(k, limite)
        dx, dy = W / 2 - cx * k, max(H - h * k, (teto - .03) * H - olho * h * k)
        dx = max(dx, W - w * k) if lados[1] else dx
        dx = min(dx, 0) if lados[0] else dx
        if corpo[1] < .01:                                                          # o cabelo sai por cima da filmagem
            dy = min(dy, 0)
        fora[nome] = [round(float(v), 4) for v in (k, dx, dy)]
    altura = (olho * h * fora['medio'][0] + fora['medio'][2]) / H
    if em_pe and altura > .425:
        avisos.append(f'no plano medio os olhos ficam a {altura:.0%} da altura (o bom e 34% a 42%): a gravacao acaba perto do rosto e aproximar mais perderia nitidez')
    return fora, avisos


def medir_gravacao(pj, b, rosto=None):
    """preto, ruido, luz da pele e o lado que ilumina o rosto, no video ja corrigido"""
    np = _np()
    W, H, pesos = b['w'], b['h'], np.array([.2126, .7152, .0722], np.float32)
    f = dict(zip('xywh', rosto)) if rosto else None
    preto, pele, lados = [], [], []
    for k in (.2, .5, .8):
        for img in quadros_de(pj.d / 'base.mp4', f'scale={W}:{H}', W, H, ['-ss', f'{b["quadros"] / FPS * k:.3f}', '-t', '0.02']):
            l = img @ pesos / 255
            preto.append(float(np.percentile(l, 1)))
            r = f or rosto_por_pele(img)
            c = recorte_rosto(l, r, .12) if r else None
            if c is not None and c.size > 64:
                m = c.shape[1] // 2
                pele.append(float(np.median(c)))
                lados.append((float(np.median(c[:, :m])) - float(np.median(c[:, m:]))) / max(.05, pele[-1]))
    lado = float(np.median(lados)) if lados else 0.0
    return {'preto': min(.08, float(np.median(preto))) if preto else .02, 'grao': min(8.0, medir_ruido(pj.d / 'base.mp4', info(pj.d / 'base.mp4'))),
            'pele': float(np.median(pele)) if pele else None, 'luz_rosto': 'esquerda' if lado > .08 else 'direita' if lado < -.08 else None}


def preparar_cenario(pj, a, b, w=1920, h=1080, dest=None, lugar=None):
    """deixa em midia/_cenario/ o lugar que o palco usa em todas as cenas com pessoa; refaz so se algo mudou.
    Com `dest` a pessoa fica onde foi gravada (ou em `lugar`), e a sala e escolhida para o tamanho dela no quadro"""
    from PIL import Image
    solto, dest = bool(dest), dest or pj.longo / 'midia' / '_cenario'
    ficha, desf, escolhido = escolha_cenario(pj, a)
    lugar = lugar or [1.0, 0.0, 0.0]
    chave = _hash(ficha, desf, w, h, solto, lugar, b['chaves'], _sha_arq(PECAS / 'cenario_pessoa.py'), _sha_arq(ficha['arquivo']) if ficha.get('arquivo') else None)
    pronto = ler(dest / 'cenario.json', None)
    if pronto and pronto.get('versao') == chave:
        return pronto
    dados = {'nome': ficha['nome'], 'versao': chave, 'n': 0}
    with trocando_pasta(dest, r'\d{5}\.jpg|cenario\.json|fundo\.npy', getattr(a, 'trocar', False), antiga=bool(pronto)) as nova:
        if ficha.get('arquivo'):
            C, rosto = _peca('cenario_pessoa'), onde_ela_esta(pj, b)[0]
            m = medir_gravacao(pj, b, rosto)
            onde = no_quadro(rosto, b['w'], b['h'], w, h, lugar) if solto else None         # no palco ela muda de lugar a cada cena
            fundos, luz = C.preparar(ficha, w, h, desf, **m, rosto=onde)
            if solto:
                _np().save(nova / 'fundo.npy', C.lugar(ficha, w, h, desf, **m, rosto=onde)[0].astype('float16'))
            for i, x in enumerate(fundos):
                Image.fromarray(x).save(nova / f'{i + 1:05d}.jpg', quality=95, subsampling=0)
            dados.update(n=len(fundos), desfoque=desf, rosto=onde, **luz, medidas={k: round(v, 4) if isinstance(v, float) else v for k, v in m.items()})
        gravar(nova / 'cenario.json', dados)
    if not solto or not (pj.longo / 'midia' / '_cenario' / 'cenario.json').exists():      # o palco ja disse
        diga(f'cenario: {ficha["nome"]}' + ('' if escolhido else ' (o padrao; se o fundo da gravacao ja e bom, use --cenario original)'))
    return dados


def compor(rec, fundo, cen):
    """a pessoa recortada (RGBA) sobre o lugar, com a luz dele na borda"""
    from PIL import Image
    np, S = _np(), _peca('sala_pessoa')
    p, f = np.asarray(rec.convert('RGBA')), S.lin8(np.asarray(fundo.convert('RGB')))
    im = S.colar(S.lin8(p[..., :3]), p[..., 3].astype(np.float32) / 255, f, cen['luz'], S.ganho_do_lugar(np.median(f[::8, ::8].reshape(-1, 3), axis=0)), cen.get('rosto'))
    return Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8))


def rostos_no_tempo(pj, b, q0, n, pasta):
    """[{r, boca, abre} ou None] de cada quadro; fora do Mac, so o lugar aproximado do rosto"""
    o = olho()
    chave = _hash(b['chaves'], q0, n, _sha_arq(PECAS / 'olho.swift'), bool(o))
    pronto = ler(pasta / 'rostos.json', {})
    if pronto.get('versao') == chave:
        return pronto['quadros']
    if o:
        with tempfile.TemporaryDirectory(prefix='nex-rosto-') as tmp:
            ped = pj.d / 'base.mp4'
            if n < b['quadros']:
                ped = Path(tmp) / 'p.mp4'
                rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{q0 / FPS:.4f}', '-i', pj.d / 'base.mp4', '-an', '-frames:v', str(n), '-c:v', 'libx264', '-crf', '8',
                       '-preset', 'veryfast', '-pix_fmt', 'yuv420p', ped])
            rodar([o, 'rosto', ped, Path(tmp) / 'r.json'])
            q = ler(Path(tmp) / 'r.json')['quadros'][:n]
    else:
        w, h = b['w'] // 4 * 2, b['h'] // 4 * 2
        q = [f and {'r': [float(f[k]) for k in 'xywh']} for f in map(rosto_por_pele, quadros_de(pj.d / 'base.mp4', f'scale={w}:{h}', w, h, ['-ss', f'{q0 / FPS:.4f}', '-t', f'{n / FPS:.4f}']))][:n]
    q += [None] * (n - len(q))
    gravar(pasta / 'rostos.json', {'versao': chave, 'quadros': q})
    return q


def paredes(pj, a, b, S, rec=None, n=0):
    """{gravacao: Placa}, o fundo antigo sem a pessoa, tirado de quadros espalhados pelo video. Fora do Mac usa o recorte pronto (so no --filme)"""
    np = _np()
    W, H, fora = b['w'], b['h'], {}
    o = None if getattr(a, 'recortador', None) or os.environ.get('NEX_RECORTADOR') else olho()
    if not o and n < b['quadros']:
        return {}
    por = {}
    for m in ler(pj.fala / 'montagem.json'):
        por.setdefault(m['arquivo'], []).extend(range(m['inicio_final'], m['fim_final']))
    for arq, qs in por.items():
        qs = [qs[round(i)] for i in np.linspace(0, len(qs) - 1, min(32, len(qs)))]
        pares = [(q, next(quadros_de(pj.d / 'base.mp4', f'scale={W}:{H}', W, H, ['-ss', f'{q / FPS:.4f}']), None)) for q in qs]
        pares = [(q, x) for q, x in pares if x is not None]
        if o:
            with tempfile.TemporaryDirectory(prefix='nex-parede-') as tmp:
                ped, saida = Path(tmp) / 'p.mp4', Path(tmp) / 'm.mp4'
                rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '8',
                       '-preset', 'veryfast', '-pix_fmt', 'yuv420p', ped], entrada=b''.join(x.tobytes() for _, x in pares))
                rodar([o, 'mascara', ped, saida, shutil.which('ffmpeg'), 'frente'])
                masc = [x[..., 0].copy() for x in quadros_de(saida, f'scale={W}:{H}:in_range=pc:out_range=pc,format=rgb24', W, H)]
        else:
            masc = [rec(q)[..., 3] for q, _ in pares]
        fora[arq] = S.Placa([(x, m) for (_, x), m in zip(pares, masc)]) if masc else None
    return fora


def camadas(pj, a):
    """a pessoa ja tratada (fundo transparente) e a sala, separadas, em pessoa/camadas/. O estudio sob medida abre com elas"""
    from PIL import Image
    from . import midia
    t0 = time.time()
    np, S = _np(), _peca('sala_pessoa')
    b = _base(pj, a)
    w, h, n = b['w'], b['h'], b['quadros']
    W, H = w, h
    if getattr(a, 'formato', None):
        W, H = FORMATOS[a.formato]
    elif (pj.raiz / 'brief.json').exists():                                         # o mesmo quadro que o estudio vai usar
        W, H = (perfil(pj.raiz)[k] for k in ('largura', 'altura'))
    rosto, corpo = onde_ela_esta(pj, b)
    if not rosto:
        diga('AVISO: nao achei o rosto na gravacao. O enquadramento usa o lugar mais provavel, e a trava do rosto fica desligada: olhe as fotos antes de renderizar.')
    pasta = no_projeto(pj.raiz, os.path.abspath(pj.d / 'cenario_midia'), escrita=True)
    recortar(pj, a, cenas=[{'cena': 'tudo', 'midia': 'tudo', 'de': 0, 'ate': n, 'modo': 'recorte'}], pasta=pasta, depois=PESO_DAS_CAMADAS)
    rostos = rostos_no_tempo(pj, b, 0, n, pasta)
    olhos = [(o[0][1] + o[0][3] + o[1][1] + o[1][3]) / 4 for o in (x['olhos'] for x in rostos if x and len(x.get('olhos') or []) == 2)]
    olho_y = round(float(np.median(olhos)), 4) if olhos else None
    lugares, avisos = planos(w, h, W, H, rosto, olho_y, corpo)
    cen = preparar_cenario(pj, a, b, W, H, pasta / '_sala', lugares['medio'])
    if not cen['n']:
        falhar('as camadas precisam de uma sala: use --cenario sala-quente (o padrao) ou --cenario foto.jpg')
    dest = no_projeto(pj.raiz, pj.d / 'camadas', escrita=True)
    corte = midia.corte_atual(pj.raiz)
    versao = _hash(b['chaves'], cen['versao'], lugares, W, H, [_sha_arq(PECAS / x) for x in ('sala_pessoa.py', 'recorte_pessoa.py', 'olho.swift')], bool(S.cv2),
                   ler(pasta / 'tudo' / 'pessoa.json')['versao'], corte, 4)
    if ler(dest / 'meta.json', {}).get('versao') == versao:
        diga('as camadas ja estao prontas: pessoa/camadas/')
    else:
        cabe(pj, PESO_DAS_CAMADAS * sum(f.stat().st_size for f in (pasta / 'tudo' / 'p').iterdir()), 'as camadas')

        def rec(i):
            return np.asarray(Image.open(pasta / 'tudo' / 'p' / f'{i + 1:05d}.webp').convert('RGBA'))
        muros = _muros(pj, a, b, S, rec, n)
        fundo = np.load(pasta / '_sala' / 'fundo.npy').astype(np.float32)
        sala = S.Sala(fundo, cen, tuple(lugares['medio']))
        sala.preparar_camada(w, h)
        conta, topos = {}, {}
        with trocando_pasta(dest, r'p/\d{5}\.webp|sala/\d{5}\.jpg|(meta|caixas)\.json', getattr(a, 'trocar', False), antiga=(dest / 'meta.json').exists()) as nova:
            (nova / 'p').mkdir()
            (nova / 'sala').mkdir()

            def guarda(i, rgba):
                Image.fromarray(rgba).save(nova / 'p' / f'{i + 1:05d}.webp', quality=94, method=1)
                cheio = np.flatnonzero((rgba[..., 3] > 200).sum(1) > w * .02)
                topos[i] = float(cheio[0] / h) if len(cheio) else None
            base_q = quadros_de(pj.d / 'base.mp4', f'scale={w}:{h}', w, h)
            for _ in S.filme(n, base_q, rec, rostos, muros, sala, [e for e in b['emendas'] if 0 < e < n], conta, camada=guarda):
                pass
            if len(topos) != n:
                falhar(f'as camadas sairam com {len(topos)} de {n} quadros. Refaca a base (nex.py pessoa base <projeto>) e rode de novo.')
            nada = np.zeros((H, W), np.float32)
            for k in range(6):                                                      # a sala vazia, com o mesmo granulado do --filme, que muda a cada quadro
                Image.fromarray(sala.juntar(np.zeros((H, W, 3), np.float32), nada, None, k)).save(nova / 'sala' / f'{k + 1:05d}.jpg', quality=95, subsampling=0)
            # quanto a parede e clara em cada ponto: a palavra escrita nela pega a mesma luz
            claro = np.asarray(Image.fromarray((np.clip(fundo, 0, 1) * 255).astype(np.uint8)).convert('L').resize((16, 9), Image.BOX)) / 255
            caixas = [{'rosto': [round(float(v), 4) for v in x['r']] if x else None, 'maos': conta['maos'].get(i, [])} for i, x in enumerate(rostos)]
            topo = [v for v in topos.values() if v is not None]
            gravar(nova / 'caixas.json', {'coordenadas': 'fracao do quadro da gravacao [x, y, largura, altura]; um item por quadro', 'fps': FPS, 'quadros': caixas})
            gravar(nova / 'meta.json', {'fps': FPS, 'n': n, 'w': w, 'h': h, 'pessoa': True, 'audio': False, 'fonte': versao, 'versao': versao, 'camadas': {
                'quadro': [W, H], 'planos': lugares, 'sala': 6, 'luz': cen['luz'], 'cor_luz': cen['cor_luz'], 'corte': corte,
                'rosto': rosto or rosto_provavel(w, h), 'sem_rosto': not rosto, 'olho': olho_y,
                'topo': round(float(np.median(topo)), 4) if topo else None, 'encosta': [bool(corpo and corpo[0] < .01), bool(corpo and corpo[2] > .99)],
                'parede': [[round(float(v), 3) for v in linha] for linha in claro]}})
        gravar(pj.d / 'conferencia-camadas.json', {'versao': versao, 'achados': sorted(achados_da_pessoa(conta, rostos), key=lambda x: x['segundo'])})
        diga(f'camadas prontas em pessoa/camadas/: {n} quadros {w}x{h} e a sala {W}x{H}, em {time.time() - t0:.0f} s')
    conferido = ler(pj.d / 'conferencia-camadas.json', {})
    if conferido.get('versao') == versao:
        diga('conferencia: nada estranho nas medidas; veja em movimento uma vez' if not conferido['achados'] else 'conferencia, olhe estes pontos:')
        for x in conferido['achados']:
            diga(f'  {relogio(x["segundo"])}  {x["olhe"]}')
    for x in avisos:
        diga('AVISO ' + x)
    est = pj.raiz / 'estudio' / 'sobmedida' / 'web'
    if est.is_dir():
        if midia.por_camadas(pj.raiz, est, getattr(a, 'trocar', False)):
            diga('o estudio que ja estava aberto recebeu as camadas (kit/LEIA.md, "A pessoa na sala")')
            midia.dizer_o_que_falta(est)
    else:
        diga('agora:  nex.py estudio <projeto> sobmedida   (ja abre com a pessoa na sala)')
    return dest


def _muros(pj, a, b, S, rec, n, q0=0):
    """parede(i) para S.filme: o fundo antigo conhecido em cada quadro, ou None"""
    muros, donos = {}, [m['arquivo'] for m in ler(pj.fala / 'montagem.json') for _ in range(m['fim_final'] - m['inicio_final'])]
    if S.cv2:
        muros = paredes(pj, a, b, S, rec, n)
        for m in muros.values():
            if m is not None and not m.serve:
                diga(f'o resto do fundo antigo na borda ficou como o recorte deixou: {m.motivo}, e sem parede conhecida eu nao arrisco')
    else:
        diga('falta o OpenCV: ' + S.SEM_CV2)
    return lambda i: muros.get(donos[q0 + i])


def cenario(pj, a):
    """prova em pessoa/cenario.jpg; com --filme, a gravacao inteira no lugar novo, em pessoa/cenario.mp4; com --camadas, pessoa e sala separadas"""
    if getattr(a, 'camadas', False):
        return camadas(pj, a)
    from PIL import Image
    t0 = time.time()
    np, S = _np(), _peca('sala_pessoa')
    b = _base(pj, a)
    w, h = b['w'], b['h']
    formato = getattr(a, 'formato', None)
    W, H, lugar, aviso = enquadrar(w, h, *onde_ela_esta(pj, b), formato)
    if pj.longo.is_dir():
        preparar_cenario(pj, a, b)                                                 # o que as cenas do video longo usam
    pasta = no_projeto(pj.raiz, os.path.abspath(pj.d / 'cenario_midia'), escrita=True)
    cen = preparar_cenario(pj, a, b, W, H, pasta / '_cenario', lugar)
    if not cen['n']:
        diga('sem lugar novo para mostrar: vale ' + _peca('cenario_pessoa').SEM_SALA[cen['nome']])
        return None
    if aviso:
        diga(aviso)
    n = b['quadros'] if getattr(a, 'filme', False) else min(2, b['quadros'])
    q0 = 0 if n == b['quadros'] else max(0, min(b['quadros'] - 2, round((a.em if getattr(a, 'em', None) is not None else b['quadros'] / FPS / 2) * FPS)))
    recortar(pj, a, cenas=[{'cena': 'tudo', 'midia': 'tudo', 'de': q0, 'ate': q0 + n, 'modo': 'recorte'}], pasta=pasta)

    def rec(i):
        return np.asarray(Image.open(pasta / 'tudo' / 'p' / f'{i + 1:05d}.webp').convert('RGBA'))
    rostos = rostos_no_tempo(pj, b, q0, n, pasta)
    muros = _muros(pj, a, b, S, rec, n, q0)
    sala = S.Sala(np.load(pasta / '_cenario' / 'fundo.npy').astype(np.float32), cen, tuple(lugar))
    base_q = quadros_de(pj.d / 'base.mp4', f'scale={w}:{h}', w, h, ['-ss', f'{q0 / FPS:.4f}'])
    conta = {}
    quadros = S.filme(n, base_q, rec, rostos, muros, sala, [e - q0 for e in b['emendas'] if q0 < e < q0 + n], conta)
    if n < b['quadros']:
        Image.fromarray(next(quadros)).save(pj.d / 'cenario.jpg', quality=93)
        quadros.close()
        diga('prova: pessoa/cenario.jpg. Olhe a borda do cabelo e se o lugar parece real; na duvida, --desfoque 1.4')
        return pj.d / 'cenario.jpg'
    with trocando(pj.raiz, pj.d / 'cenario.mp4', getattr(a, 'trocar', False)) as tmp:
        _filme_no_lugar(pj, quadros, W, H, tmp)
        achados = conferir_cenario(pj, b, tmp, conta, rostos, S, cen, W, H, lugar)
    diga(f'video no lugar novo: pessoa/cenario.mp4 ({W}x{H}, {n / FPS:.1f} s, feito em {time.time() - t0:.0f} s)')
    diga('conferencia: nada estranho nas medidas; veja o video em movimento uma vez' if not achados else 'conferencia, olhe estes pontos:')
    for x in achados:
        diga(f'  {relogio(x["segundo"])}  {x["olhe"]}')
    return pj.d / 'cenario.mp4'


def _grupos(qs, vao=FPS):
    """quadros proximos juntos, o grupo maior primeiro"""
    g = []
    for q in sorted(qs):
        if g and q - g[-1][-1] <= vao:
            g[-1].append(q)
        else:
            g.append([q])
    return sorted(g, key=len, reverse=True)


def _achado(tipo, q, olhe):
    return {'tipo': tipo, 'segundo': round(q / FPS, 2), 'olhe': olhe}


def achados_da_pessoa(conta, rostos):
    """o que a limpeza da pessoa mediu e merece uma olhada, com o segundo: vale para o --filme e para as --camadas"""
    achados = []

    def soma_achado(tipo, q, olhe):
        achados.append(_achado(tipo, q, olhe))

    def parte(i, p):
        f = (rostos[i] or {}).get('r')
        if not f or not p:
            return 'no contorno'
        return 'no cabelo' if p[1] < f[1] + f[3] * .9 else 'na mao ou no ombro'

    # 1. borda e 2. mao, medidas em cada quadro durante a montagem
    resto = [x for x in conta.get('resto', []) if x[1] > 60]                # do tamanho de um vao de dedo: menos que isso nao se ve
    for g in _grupos([x[0] for x in resto])[:3]:
        i, _, p = max((x for x in resto if x[0] in g), key=lambda x: x[1])
        soma_achado('resto', i, f'sobrou um pedaco do fundo antigo {parte(i, p).replace("na mao ou no ombro", "entre os dedos ou junto da mao")}')
    borda = [x for x in conta.get('borda', []) if x[1] > .016]     # medido: parede clara por limpar da de 1,6% a 7%; limpo, ate 1,4%
    for g in _grupos([x[0] for x in borda])[:3]:
        i, v, p = max((x for x in borda if x[0] in g), key=lambda x: x[1])
        soma_achado('borda', i, f'borda com a cor do fundo antigo {parte(i, p)} ({v:.0%} do contorno)')
    maos = [x for x in conta.get('mao', []) if abs(x[1]) > 6]
    for g in _grupos([x[0] for x in maos])[:2]:
        i, v, _ = max((x for x in maos if x[0] in g), key=lambda x: abs(x[1]))
        soma_achado('mao', i, f'a mao ainda esta mais {"amarelada" if v > 0 else "avermelhada"} que o rosto ({abs(v):.0f} graus)')
    if conta.get('sem_parede'):
        g = _grupos(conta['sem_parede'])[0]
        soma_achado('camera', g[0], f'a camera mexeu ou a luz mudou em {len(conta["sem_parede"])} quadros: ali a borda ficou como o recorte deixou')
    return achados


def conferir_cenario(pj, b, video, conta, rostos, S, cen, W, H, lugar):
    """mede o video pronto e devolve [{segundo, olhe}], do que mais merece uma olhada. Nao reprova nada"""
    np = _np()
    n, achados = b['quadros'], achados_da_pessoa(conta, rostos)

    def soma_achado(tipo, q, olhe):
        achados.append(_achado(tipo, q, olhe))

    # 3. faixas: grandes manchas de cor sem nenhuma variacao no fundo pronto
    pior = (0, 0)
    for k in (.15, .5, .85):
        q = int(n * k)
        for x in quadros_de(video, f'scale={W}:{H}', W, H, ['-ss', f'{q / FPS:.3f}', '-frames:v', '1']):
            l = x[:H // 3 // 8 * 8, :W // 8 * 8, 1]
            bl = l.reshape(l.shape[0] // 8, 8, -1, 8).transpose(0, 2, 1, 3).reshape(-1, 64)
            bl = bl[(bl.max(1) < 200) & (bl.max(1).astype(int) - bl.min(1) < 12)]
            pior = max(pior, (float((bl.max(1) == bl.min(1)).mean()) if len(bl) else 0, q))
    if pior[0] > .5:
        soma_achado('faixa', pior[1], f'faixa no fundo: {pior[0]:.0%} dele ficou chapado, sem o grao')

    # 4. quadros: contagem, repetidos e salto que a gravacao nao tem
    def passos(arq):
        ant, lista = None, []
        for x in quadros_de(arq, 'scale=192:192:flags=area', 192, 192):
            x = x.astype(np.float32)
            lista.append(0.0 if ant is None else float(np.abs(x - ant).mean()))
            ant = x
        return np.array(lista)
    antes, depois = passos(pj.d / 'base.mp4'), passos(video)
    if len(depois) != n:
        soma_achado('quadro', min(n, len(depois)), f'faltam {n - len(depois)} quadros no video pronto' if len(depois) < n else f'sobram {len(depois) - n} quadros no video pronto')
    m, emendas = min(len(antes), len(depois)), set(b['emendas'])
    viz = lambda v, i: float(np.median(v[max(1, i - 6):i + 7]))      # noqa: E731
    saltos = [i for i in range(1, m) if not {i, i + 1, i - 1} & emendas and depois[i] > 2.6 * viz(depois, i) + .15 and antes[i] < 1.8 * viz(antes, i) + .15]
    for g in _grupos(saltos)[:2]:
        soma_achado('salto', g[0], 'a borda ou o fundo pula de um quadro para o outro')
    parados = [i for i in range(1, m) if antes[i] < .02 and viz(antes, i) > .12]
    if parados:
        soma_achado('quadro', parados[0], f'{len(parados)} quadros repetidos, ja na gravacao')

    # 5. voz e boca: a imagem pronta anda junto com a da gravacao, que tem a mesma voz; e, em fala longa, a boca com a propria voz
    if m > 45:
        u, v = np.minimum(antes[1:m], 4 * np.median(antes[1:m]) + .1), np.minimum(depois[1:m], 4 * np.median(depois[1:m]) + .1)
        r = {d: float(np.corrcoef(u[max(0, -d):m - 1 - max(0, d)], v[max(0, d):m - 1 + min(0, d)])[0, 1]) for d in range(-10, 11)} if u.std() and v.std() else {0: 1}
        d = max(r, key=r.get)
        if d and r[d] > .5 and r[d] > r[0] + .15:
            soma_achado('sincronia', 0, f'a imagem esta {abs(d)} quadros {"atrasada" if d > 0 else "adiantada"} em relacao a gravacao e a voz')
    atraso = _atraso_da_boca(pj, rostos, n)
    if atraso:
        soma_achado('sincronia', atraso[2], f'a boca parece {abs(atraso[0]) / FPS:.2f} s {"atrasada" if atraso[0] > 0 else "adiantada"} em relacao a voz')
    dur = info(video)
    if abs(dur['atraso_audio']) > .05:
        soma_achado('sincronia', 0, f'a voz comeca {dur["atraso_audio"]:.2f} s depois da imagem')
    achados.sort(key=lambda x: x['segundo'])
    gravar(pj.d / 'conferencia-cenario.json', {'quadros': int(len(depois)), 'esperados': n, 'sala': cen.get('sala'), 'enquadramento': lugar, 'achados': achados,
                                               'borda': {'pior': max((x[1] for x in conta['borda']), default=None), 'media': float(np.mean([x[1] for x in conta['borda']])) if conta['borda'] else None},
                                               'mao_graus': [round(x[1], 1) for x in conta['mao']], 'chapado': round(pior[0], 3), 'boca_e_voz': atraso})
    return achados


def _atraso_da_boca(pj, rostos, n):
    """(quadros de atraso, certeza, quadro) se a abertura da boca e a forca da voz combinam claramente fora do lugar; None se nao da para dizer.
    Em fala normal a boca abre uns 3 quadros antes do som, e a semelhanca e fraca: em poucos segundos qualquer numero e acaso"""
    np = _np()
    boca = np.array([(x or {}).get('abre', np.nan) for x in rostos], np.float32)
    if n < 600 or np.isfinite(boca).mean() < .7:
        return None
    x = _peca('voz_pessoa').ler(pj.d / 'base.wav')
    voz_ = np.array([float(np.sqrt(np.mean(x[i * SR // FPS:(i + 1) * SR // FPS] ** 2) + 1e-9)) if len(x) > i * SR // FPS else 1e-5 for i in range(n)])
    voz_ = np.clip(20 * np.log10(voz_ + 1e-5), -55, 0)
    boca = np.where(np.isfinite(boca), boca, np.nanmedian(boca))

    def limpo(v):
        v = np.convolve(np.pad(v, 1, mode='edge'), [.25, .5, .25], 'valid')
        v = v - np.convolve(np.pad(v, 15, mode='edge'), np.ones(31) / 31, 'valid')
        return v / (v.std() + 1e-6)
    u, v = limpo(boca), limpo(voz_)
    r = {d: float(np.mean(u[max(0, d):n + min(0, d)] * v[max(0, -d):n - max(0, d)])) for d in range(-12, 13)}
    d = max(r, key=r.get)
    perto = max(r[k] for k in range(-6, 3))
    return (d + 2, round(r[d], 2), int(n // 2)) if not -6 <= d <= 2 and r[d] > 4 / (n / 6) ** .5 and r[d] > perto * 1.3 else None


def _filme_no_lugar(pj, quadros, W, H, tmp):
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(pj.d / 'base.wav'),
                            '-map', '0:v', '-map', '1:a', *cor_comum(), '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-c:a', 'aac', '-b:a', '256k',
                            '-movflags', '+faststart', str(tmp)], stdin=subprocess.PIPE)
    try:
        for x in quadros:
            enc.stdin.write(x.tobytes())
    finally:
        enc.stdin.close()
        ruim = enc.wait()
    if ruim:
        falhar('o ffmpeg nao montou o video no lugar novo')


PESO_DAS_CAMADAS = 1.3                                     # a pessoa tratada e a sala, em relacao ao recorte (medido: 31 MB para 25 MB)


def cabe(pj, bytes_, o_que):
    """diz, uma vez so, quanto a etapa deve ocupar, e para se nao couber no disco"""
    livre, em = shutil.disk_usage(pj.d).free, lambda v: f'{v / 1e9:.1f} GB' if v > 1e9 else f'{max(1, v / 1e6):.0f} MB'
    if bytes_ > livre:
        falhar(f'o disco tem {em(livre)} livres, e faltam cerca de {em(bytes_)} para {o_que}. Libere espaco, ou corte a fala, e rode de novo: o que ja foi feito continua valendo.')
    if not getattr(pj, 'disse_o_disco', False):
        diga(f'disco: cerca de {em(bytes_)} para {o_que}; ha {em(livre)} livres')
        pj.disse_o_disco = True


def recortar(pj, a, cenas=None, pasta=None, depois=0):
    """depois: quanto a etapa seguinte ainda grava, em relacao ao recorte (so para a conta do disco)"""
    b = _base(pj, a)
    W, H = b['w'], b['h']
    proprio = pasta is None                                  # as cenas do video, e nao uma prova
    do_mapa = cenas is None and not getattr(a, 'trecho', None)
    cenas = cenas or cenas_com_pessoa(pj, a, b['quadros'])
    pasta = pasta or (Path(a.midia) if getattr(a, 'midia', None) else pj.longo / 'midia')
    raiz = pj.raiz if Path(os.path.abspath(pasta)).is_relative_to(os.path.abspath(pj.raiz)) else pasta          # --midia pode apontar para fora
    no_projeto(raiz, os.path.abspath(pasta), escrita=True)
    cen = preparar_cenario(pj, a, b, dest=pasta / '_cenario') if proprio else {}
    fundo_real = cen.get('nome') == 'original'
    cache = no_projeto(pj.raiz, os.path.abspath(pj.d / 'recorte'), escrita=True)
    usados = set()
    por_midia = {}
    for c in cenas:
        por_midia.setdefault(c['midia'], []).append(c)
    ini_pedacos = [0] + b['emendas'] + [b['quadros']]
    for mid, lista in por_midia.items():
        if not re.match(r'^[\w-]+$', mid):
            falhar(f'nome de midia invalido: {mid} (use letras, numeros, - e _)')
        faixas = []
        for c in sorted(lista, key=lambda c: c['de']):
            if faixas and c['de'] <= faixas[-1][1] + 15:
                faixas[-1][1] = max(faixas[-1][1], c['ate'])
            else:
                faixas.append([c['de'], c['ate']])
        with trocando_pasta(pasta / mid, QUADROS_DA_PESSOA, getattr(a, 'trocar', False), antiga=ler(pasta / mid / 'meta.json', {}).get('pessoa')) as dest:
            (dest / 'p').mkdir()
            com_fundo = fundo_real or any(c['modo'] != 'recorte' for c in lista)
            offsets, amostras, areas, n = [], [], [], 0
            t0 = time.time()

            def bloco_de(x, y):
                # a chave so muda se o conteudo destes quadros mudar
                conteudo = [(b['chaves'][k], max(x, ini_pedacos[k]) - ini_pedacos[k], min(y, ini_pedacos[k + 1]) - ini_pedacos[k])
                            for k in range(len(b['chaves'])) if ini_pedacos[k + 1] > x and ini_pedacos[k] < y]
                return cache / _hash(conteudo, getattr(a, 'sem_objetos', False), getattr(a, 'sem_descontaminar', False), getattr(a, 'recortador', None),
                                     os.environ.get('NEX_RECORTADOR'), VERSAO_RECORTE, _sha_arq(PECAS / 'recorte_pessoa.py'), _sha_arq(PECAS / 'olho.swift'))
            for de, ate in faixas:
                offsets.append((de, ate, n))
                for x, y in fatiar(de, ate):
                    bloco = bloco_de(x, y)
                    usados.add(bloco.name)
                    if not (bloco / 'dados.json').exists():
                        with trocando_pasta(bloco, QUADROS_DO_BLOCO, getattr(a, 'trocar', False), antiga=bloco.exists()) as novo:
                            recortar_bloco(pj, a, b, x, y, W, H, novo)
                        falta = sum(y2 - x2 for d2, a2 in faixas for x2, y2 in fatiar(d2, a2) if not (bloco_de(x2, y2) / 'dados.json').exists())
                        if falta:                                                       # o primeiro pedaco diz quanto pesa cada quadro
                            por_quadro = sum(f.stat().st_size for f in bloco.glob('*.webp')) / (y - x)
                            total = sum(a2 - d2 for d2, a2 in faixas)
                            cabe(pj, por_quadro * (falta + depois * total) + (W * H * .1 * total if com_fundo else 0), 'o recorte da pessoa' + (' com as camadas' if depois else ''))
                    dados = ler(bloco / 'dados.json')
                    for k in range(y - x):
                        origem, alvo = bloco / f'{k + 1:05d}.webp', dest / 'p' / f'{n + k + 1:05d}.webp'
                        try:
                            os.link(origem, alvo)
                        except OSError:
                            shutil.copy(origem, alvo)
                    amostras += [{**s, 'q': s['q'] + n} for s in dados['amostras']]
                    areas += [{**s, 'q': s['q'] + n} for s in dados['areas']]
                    n += y - x
            res = resumo_pessoa(amostras, areas, W, H)
            lados = [k for k, v in res['encosta'].items() if v]
            if lados and not cen.get('n') and not fundo_real:
                diga(f'  o corpo encosta na lateral {" e ".join(lados)} da filmagem: ' +
                     ('vai para um cartao com moldura' if len(lados) == 2 else f'no palco ela fica encostada na borda {lados[0]}'))
            com_fundo = com_fundo or len(lados) == 2             # a moldura mostra o fundo original
            if com_fundo:
                (dest / 'f').mkdir()
                q = 1
                for de, ate, _ in offsets:
                    rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{de / FPS:.4f}', '-i', pj.d / 'base.mp4', '-frames:v', str(ate - de),
                           '-start_number', str(q), '-q:v', '2', dest / 'f' / '%05d.jpg'])
                    q += ate - de
            meta_cenas, emendas, pedacos = {}, {}, {}
            for c in lista:
                for de, ate, off in offsets:
                    if de <= c['de'] < ate:
                        meta_cenas[c['cena']] = off + c['de'] - de
                emendas[c['cena']] = [round((e - c['de']) / FPS, 3) for e in b['emendas'] if c['de'] < e < c['ate']]
                pedacos[c['cena']] = sum(1 for e in b['emendas'] if e <= c['de'])
            meta = {'fps': FPS, 'n': n, 'pessoa': True, 'fundo': com_fundo, **res, 'cenas': meta_cenas, 'emendas': emendas, 'pedacos': pedacos,
                    'faixas': [[de, ate, off] for de, ate, off in offsets], 'trilha': amostras}
            gravar(dest / 'meta.json', meta)
            gravar(dest / 'pessoa.json', {'fps': FPS, 'n': n, 'largura': W, 'altura': H, 'coordenadas': 'fracao do quadro da midia, origem em cima a esquerda; q = quadro da midia',
                                          'faixas_no_video_final': meta['faixas'], **res, 'cenas': meta_cenas, 'emendas': emendas, 'pedacos': pedacos,
                                          'fundo': com_fundo, 'versao': _hash(sorted(x for x in usados), meta_cenas), 'amostras': amostras, 'areas': areas[::6]})
            tam = sum(f.stat().st_size for f in (dest / 'p').iterdir()) / 1e6
            diga(f'midia "{mid}": {n} quadros recortados ({tam:.0f} MB) em {time.time() - t0:.0f} s; rosto {res["rosto"]}, aponta {res["aponta"]}')
    midia_js(raiz, pasta)
    if pasta == pj.longo / 'midia' and pj.longo.is_dir():
        registrar_midia(pj, list(por_midia))
    if do_mapa and cache.exists():
        for d in cache.iterdir():                    # blocos de mapas antigos nao acumulam; so sai o que o motor fez
            if d.name not in usados and re.fullmatch(r'[0-9a-f]{16}', d.name) and not d.is_symlink() and (d / 'dados.json').is_file() and not alheios(d, QUADROS_DO_BLOCO, True):
                shutil.rmtree(d, ignore_errors=True)
    return pasta


# ------------------------------------------------------------------ amostra e folha

def _fonte(tam):
    from PIL import ImageFont
    from .util import FONTES
    return ImageFont.truetype(str(FONTES / 'Poppins-Bold.ttf'), tam)


def _original_em(montagem, q):
    m = next(m for m in montagem if m['inicio_final'] <= q < m['fim_final'])
    return m['arquivo'], m['inicio_original'] + (q - m['inicio_final']) / FPS


def _escolher_janela(pj, b, dur):
    pal = ler(pj.fala / 'palavras.json')
    total = b['quadros'] / FPS
    ini = [0] + [e / FPS for e in b['emendas']]
    cands = [t for t in ini if t + dur <= total] or [0]
    return max(cands, key=lambda t: sum(min(p['ate'], t + dur) - max(p['de'], t) for p in pal if p['ate'] > t and p['de'] < t + dur))


def amostra(pj, a):
    np = _np()
    from PIL import Image, ImageDraw
    b = _base(pj, a)
    montagem = ler(pj.fala / 'montagem.json')
    dur = min(3.4, b['quadros'] / FPS)
    t = getattr(a, 'em', None)
    t = _escolher_janela(pj, b, dur) if t is None else max(0, min(t, b['quadros'] / FPS - dur))
    q0, n = round(t * FPS), round(dur * FPS)
    n = min(n, next(m['fim_final'] for m in montagem if m['inicio_final'] <= q0 < m['fim_final']) - q0 + 10 ** 6)
    pasta = pj.d / 'amostra_midia'
    recortar(pj, a, cenas=[{'cena': 'amostra', 'midia': 'amostra', 'de': q0, 'ate': q0 + n, 'modo': 'recorte'}], pasta=pasta)
    W, H = b['w'], b['h']
    if H > W:
        ph = 940
        pw = int(ph * W / H) // 2 * 2
        caixas = [(960 - pw * 3 // 2 - 20, 100), (960 - pw // 2, 100), (960 + pw // 2 + 20, 100)]
    else:
        pw = 930
        ph = int(pw * H / W) // 2 * 2
        caixas = [(20, 90), (970, 90), (495, min(1080 - ph, 110 + ph))]
    fundo = Image.new('RGB', (1920, 1080), (18, 19, 22))
    # o "antes" anda junto com o "depois", inclusive atravessando emendas
    pecas = []
    q = q0
    while q < q0 + n:
        m = next(m for m in montagem if m['inicio_final'] <= q < m['fim_final'])
        k = min(q0 + n, m['fim_final']) - q
        pecas.append((m['arquivo'], m['inicio_original'] + (q - m['inicio_final']) / FPS, k))
        q += k

    def originais():
        for arq, ini, k in pecas:
            ult = None
            it = quadros_de(arq, f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}', W, H, ['-ss', f'{ini:.4f}'])
            for _ in range(k):
                ult = next(it, ult)
                yield ult
            it.close()
    orig = originais()
    trat = quadros_de(pj.d / 'base.mp4', f'scale={W}:{H}', W, H, ['-ss', f'{q0 / FPS:.4f}'])
    cor_fundo = getattr(a, 'fundo', None)
    cen = {} if cor_fundo else preparar_cenario(pj, a, b, W, H, pasta / '_cenario')
    salas = [Image.open(pasta / '_cenario' / f'{i + 1:05d}.jpg').convert('RGB') for i in range(cen.get('n', 0))]
    quadros = []
    for i in range(n):
        antes = next(orig)
        depois = next(trat)
        rec = Image.open(pasta / 'amostra' / 'p' / f'{i + 1:05d}.webp').convert('RGBA')
        if salas:
            liso = compor(rec, salas[i % len(salas)], cen)
        else:
            liso = Image.new('RGB', (W, H), cor_fundo or '#f26a1b')
            liso.paste(rec, (0, 0), rec)
        tela = fundo.copy()
        for (x, y), im in zip(caixas, (Image.fromarray(antes), Image.fromarray(depois), liso)):
            tela.paste(im.resize((pw, ph), Image.LANCZOS), (x, y))
        d = ImageDraw.Draw(tela)
        for (x, y), nome in zip(caixas, ('ANTES', 'DEPOIS', 'NO LUGAR NOVO' if salas else 'RECORTADA')):
            d.rounded_rectangle([x + 14, y + 14, x + 44 + d.textlength(nome, _fonte(32)), y + 68], 12, fill=(0, 0, 0))
            d.text((x + 29, y + 19), nome, font=_fonte(32), fill=(255, 255, 255))
        quadros.append(tela)
    mudo = pj.d / 'amostra.mudo.mp4'
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-',
                            *cor_comum(), '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', str(mudo)], stdin=subprocess.PIPE)
    for som in ('som ORIGINAL', 'som TRATADO'):            # duas voltas: primeiro o som original, depois o tratado
        for quadro in quadros:
            tela = quadro.copy()
            d = ImageDraw.Draw(tela)
            d.text((960 - d.textlength(som, _fonte(40)) / 2, 24), som, font=_fonte(40), fill=(255, 214, 80))
            enc.stdin.write(tela.tobytes())
    enc.stdin.close()
    if enc.wait():
        falhar('o ffmpeg nao montou a amostra')
    V = _peca('voz_pessoa')
    por_q = SR // FPS
    lidos = {arq: V.ler(arq) for arq in {p[0] for p in pecas}}
    x0 = np.concatenate([lidos[arq][int(ini * SR):int(ini * SR) + k * por_q] for arq, ini, k in pecas])
    x1 = V.ler(pj.d / 'base.wav')[q0 * por_q:(q0 + n) * por_q]
    ns = n * por_q
    V.gravar(pj.d / 'amostra.wav', np.concatenate([np.pad(x0, (0, max(0, ns - len(x0))))[:ns], np.pad(x1, (0, max(0, ns - len(x1))))[:ns]]))
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', mudo, '-i', pj.d / 'amostra.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', pj.d / 'amostra.mp4'])
    mudo.unlink()
    (pj.d / 'amostra.wav').unlink()
    quadros[len(quadros) // 2].save(pj.d / 'amostra.jpg', quality=90)
    diga(f'amostra de {2 * n / FPS:.1f} s (a partir de {t:.1f}s do video cortado): pessoa/amostra.mp4 e amostra.jpg')
    return pj.d / 'amostra.mp4'


def folha(pj, a):
    np = _np()
    from PIL import Image, ImageDraw
    b = _base(pj, a)
    montagem = ler(pj.fala / 'montagem.json')
    W, H = b['w'], b['h']
    t = getattr(a, 'em', None)
    tempos = [t] if t is not None else [b['quadros'] / FPS * f for f in (.2, .7)]
    pasta = pj.d / 'folha_midia'
    cols = ['original', 'cor corrigida', 'fundo claro', 'fundo escuro', 'fundo laranja']
    fundos = [(236, 238, 243), (13, 20, 38), (242, 106, 27)]
    ph = 620
    pw = int(ph * W / H)
    if pw > 640:
        pw, ph = 640, int(640 * H / W)
    linhas, zooms = [], []
    for k, t in enumerate(tempos):
        q = max(0, min(b['quadros'] - 3, round(t * FPS)))
        recortar(pj, a, cenas=[{'cena': f'f{k}', 'midia': f'f{k}', 'de': q, 'ate': q + 2, 'modo': 'recorte'}], pasta=pasta)
        rec = Image.open(pasta / f'f{k}' / 'p' / '00001.webp').convert('RGBA')
        arq, to = _original_em(montagem, q)
        orig = Image.fromarray(next(quadros_de(arq, f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}', W, H, ['-ss', f'{to:.4f}'])))
        cor = Image.fromarray(next(quadros_de(pj.d / 'base.mp4', f'scale={W}:{H}', W, H, ['-ss', f'{q / FPS:.4f}'])))

        def sobre(fg, c):
            tela = Image.new('RGB', (W, H), c)
            tela.paste(fg, (0, 0), fg)
            return tela
        ims = [orig, cor] + [sobre(rec, c) for c in fundos]
        linhas.append([im.resize((pw, ph), Image.LANCZOS) for im in ims])
        if k == 0:                                  # zoom no cabelo ao lado da cabeca, com e sem limpar a cor da borda
            meta = ler(pasta / f'f{k}' / 'meta.json')
            al = np.asarray(rec)[..., 3] / 255
            f = meta['rosto'] or [.4, .2, .2, .2]
            cy = int(min(H - 1, (f[1] + f[3] * 1.15) * H))
            xs = np.nonzero(al[cy] > .5)[0]
            x_borda = int(xs.min()) if len(xs) else int(f[0] * W)
            lado = max(90, int(f[2] * W * .55))
            x0, y0 = max(0, x_borda - lado // 2), max(0, cy - lado // 2)
            sujo = cor.convert('RGBA')
            sujo.putalpha(rec.getchannel('A'))
            for nome, fg in (('sem limpar a cor da borda', sujo), ('como sai', rec)):
                zooms.append((nome, [sobre(fg, c).crop((x0, y0, x0 + lado, y0 + lado)).resize((460, 460), Image.BICUBIC) for c in fundos]))
    larg = len(cols) * (pw + 12) + 12
    alt = 60 + len(linhas) * (ph + 12) + 500 * len(zooms) + 20
    pg = Image.new('RGB', (larg, alt), (32, 33, 38))
    d = ImageDraw.Draw(pg)
    for i, c in enumerate(cols):
        d.text((12 + i * (pw + 12), 12), c, font=_fonte(28), fill=(255, 255, 255))
    y = 60
    for linha in linhas:
        for i, im in enumerate(linha):
            pg.paste(im, (12 + i * (pw + 12), y))
        y += ph + 12
    for nome, ims in zooms:
        d.text((12, y + 2), f'borda ampliada: {nome}', font=_fonte(26), fill=(255, 214, 80))
        for i, im in enumerate(ims):
            pg.paste(im, (12 + i * 472, y + 36))
        y += 500
    pg.save(pj.d / 'folha.jpg', quality=92)
    diga('folha de prova: pessoa/folha.jpg')
    return pj.d / 'folha.jpg'


# ------------------------------------------------------------------ autorizacao

def autorizar(pj, a):
    if not a.quem or not a.usos or not a.como:
        falhar('registre assim:  nex.py pessoa autorizar <projeto> --quem "nome" --usos voz,labial --como "eu mesmo" | "mensagem de 29/12 guardada em ..."')
    arq = pj.raiz / 'autorizacao.md'
    if not arq.exists():
        arq.write_text('# Autorizacoes para IA neste projeto\n\nCada linha e uma permissao dada por quem aparece. Revogou? Apague a linha e o que foi gerado.\n\n'
                       '| Data | Quem aparece | Usos permitidos | Como foi dada |\n|---|---|---|---|\n', encoding='utf-8')
    with open(arq, 'a', encoding='utf-8') as f:
        f.write(f'| {datetime.date.today().isoformat()} | {a.quem.replace("|", "/")} | {a.usos.replace("|", "/")} | {a.como.replace("|", "/")} |\n')
    diga(f'autorizacao registrada em {arq}')


# ------------------------------------------------------------------ comandos

def tudo(pj, a):
    _exame(pj, a)
    cortar(pj, a)
    base(pj, a)
    conferir(pj, a)
    amostra(pj, a)


def registrar(sub):
    p = sub.add_parser('pessoa', help='gravacao simples -> pessoa cortada, tratada e recortada (etapas: ' + ', '.join(ETAPAS) + ')',
                       description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('etapa', choices=ETAPAS)
    p.add_argument('projeto', help='pasta do projeto (criada se vier --video)')
    p.add_argument('--video', nargs='+', help='gravacao(oes) original(is); so na primeira vez')
    p.add_argument('--refazer', action='store_true', help='refaz esta etapa do zero (no corte: volta a proposta automatica)')
    p.add_argument('--modelo', help='modelo do whisper (padrao medium; small e mais rapido)')
    p.add_argument('--pausa', type=float, help='maior silencio mantido dentro da fala, em s (padrao 0.42)')
    p.add_argument('--forca', type=float, help='forca da limpeza de voz, 0 a 1.5 (padrao 1)')
    p.add_argument('--mapa', help='mapa.json (padrao longo/mapa.json)')
    p.add_argument('--midia', help='pasta de saida do recorte (padrao longo/midia)')
    p.add_argument('--trocar', action='store_true', help='recortar e cenario: substitui o que a pessoa mudou a mao')
    p.add_argument('--trecho', action='append', help='id:de:ate em segundos do video final (repita)')
    p.add_argument('--modo', choices=['recorte', 'cheia', 'cartao'], help='com --trecho: cheia e cartao tambem guardam o fundo')
    p.add_argument('--sem-objetos', dest='sem_objetos', action='store_true', help='recorta so a pessoa (sem microfone, cadeira...)')
    p.add_argument('--sem-descontaminar', dest='sem_descontaminar', action='store_true')
    p.add_argument('--recortador', choices=['onnx'], help='usa o BiRefNet (e o padrao fora do Mac)')
    p.add_argument('--em', type=float, help='amostra/folha: segundo do video cortado')
    p.add_argument('--fundo', help='amostra: cor do fundo do recorte, ex.: #0d1426')
    p.add_argument('--cenario', help='o lugar atras da pessoa: nome do catalogo, uma imagem, original (o da gravacao) ou tema (a cor da cena)')
    p.add_argument('--desfoque', type=float, help='desfoque do lugar, 0 a 3 (padrao 1)')
    p.add_argument('--cores', help='cor da sombra e da luz do lugar, ex.: "#111d32,#e8a35c" (o padrao: azul-marinho e laranja)')
    p.add_argument('--formato', choices=list(FORMATOS), help='cenario: formato do video no lugar novo (padrao: o da gravacao)')
    p.add_argument('--filme', action='store_true', help='cenario: gera pessoa/cenario.mp4, a gravacao inteira no lugar novo')
    p.add_argument('--camadas', action='store_true', help='cenario: a pessoa tratada e a sala, separadas, para editar no estudio sob medida')
    p.add_argument('--quem')
    p.add_argument('--usos')
    p.add_argument('--como')
    p.set_defaults(comeca=lambda a: bool(a.video))
    return p


def executar(a):
    """devolve None quando o comando nao e desta peca"""
    if getattr(a, 'cmd', None) != 'pessoa':
        return None
    try:
        precisa('ffmpeg', 'ffprobe')
        pj = Projeto(a.projeto, a.video)
        {'exame': exame, 'transcrever': transcrever, 'cortar': cortar, 'voz': voz, 'imagem': imagem, 'base': base, 'conferir': conferir,
         'recortar': recortar, 'cenario': cenario, 'amostra': amostra, 'folha': folha, 'autorizar': autorizar, 'tudo': tudo}[a.etapa](pj, a)
        return 0
    except Erro as e:
        sair_com_erro(e)
    except subprocess.CalledProcessError as e:
        sair_com_erro(f'um programa falhou: {" ".join(map(str, e.cmd[:6]))} ...\n{(e.stderr or b"").decode(errors="replace")[-600:]}')


if __name__ == '__main__':                        # uso direto:  cd motor && python3 -m nexmotor.pessoa pessoa exame <projeto>
    ap = argparse.ArgumentParser()
    registrar(ap.add_subparsers(dest='cmd'))
    sys.exit(executar(ap.parse_args()) or 0)

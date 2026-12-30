"""Montagem no tempo da musica: o quadro do gesto (o chute, a porta, a ignicao) cai no golpe.

Recebe o trecho editado (audio + trecho-N.json), os clipes ou fotos e o mapa (montagem.json). Cada plano diz a
IDEIA que mostra; sem ideia, nao entra. O corte pode cair no meio do gesto, fora da batida: o que cai na batida e
o "golpe" dentro do plano. Tremor, clarao e zoom so no golpe principal.
Saidas: com-musica.mp4, sem-musica.mp4 (so os sons reais), faixa-editada.wav/.mp3 e tira.jpg (8 quadros por segundo).

Exige numpy, scipy, Pillow e ffmpeg.

Uso:  nex.py montar <projeto> [--so-conferir | --rascunho | --amostra]     o mapa e <projeto>/montagem.json, a saida e <projeto>/saida/
O video inteiro so sai com a amostra aprovada:  nex.py aprovar <projeto> amostra

montagem.json
{
 "trecho": "musica/trecho-1.json",           # o .wav fica ao lado; ou "audio": "x.wav"
 "formato": "9:16" | "1:1" | "16:9",
 "planos": [
   {"ate": "c2", "clipe": "a.mp4", "ideia": "preparacao: o foguete vai para a plataforma",
    "gesto": 12.4 | {"tipo": "clarao|movimento|impacto|olhar", "janela": [10, 14]},
    "golpe": "c1", "foco": "auto" | 0.5 | [0.5, 0.4], "zoom": 1.2,
    "camera": [{"t": 0, "zoom": 1, "foco": [0.5, 0.5]}, {"t": "virada", "zoom": 6, "foco": [0.7, 0.3], "passo": "arranca"}],
    "velocidade": 1.0 | [[-1.0, 2.0], [0, 1.0], [0.4, 0]],
    "rampa": {"no_golpe": 0.5, "fora": 2.0, "janela": 0.6}, "principal": false,
    "camadas": [{"arquivo": "frente.png", "perto": 1.6, "centro": [0.5, 0.6], "largura": 0.8}],
    "ligacao": "o que liga com o plano anterior: movimento, forma ou cor", "som_db": -8, "lugar": "cozinha",
    "atravessa": "esquerda"},
   {"ate": "c4", "clipe": "foto.jpg", "ideia": "...", "camera": [...], "luz": [...], "vapor": [...], "nitido": [...]}
 ],
 "igualar_cor": 0.3,
 "som_real": [{"arquivo": "a.mp4", "de": 30, "t": "virada", "dur": 3, "db": -8, "motivo": "o motor de verdade"}],
 "textos": [{"de": "b4", "ate": "b5", "texto": "3", "tam": 300, "y": 0.5, "motivo": "contagem"}],
 "efeitos": {"tremor": 14, "clarao": 0.35, "zoom": 0.06},
 "recursos": [{"tipo": "abafar", "de": "c3", "ate": "virada", "motivo": "..."}],
 "fala": {"arquivo": "base.mp4", "palavras": "tempos.json", "em": 0.9, "sob_db": 18, "volta": "virada"}
}
Tempos: segundos, "cN" (compasso N do trecho, a partir de 0), "bN" (batida), "virada", "fim", com +-segundos.
camera: "t" em numero conta do comeco do plano; "passo" (como chega na chave): suave, linear, arranca, freia, segue (passa sem parar).
foto: com "camera", ganha profundidade e borrao de movimento; "luz", "vapor", "nitido", "cor" e "rostos" estao no comeco de foto.py.
atravessa: a camera cruza uma parede escura entre este plano e o proximo, para esquerda, direita, cima ou baixo.
igualar_cor: aproxima preto, branco e cor das fontes (0 desliga). Se o contraste entre lugares e a ideia, de "lugar" aos planos:
so se igualam os do mesmo lugar. Plano com "cor" propria fica como voce pediu.
velocidade em lista: [segundos em volta do golpe, velocidade]; 0 congela o quadro. Dois itens no mesmo t = degrau.
recursos: abafar (de_hz, ate_hz), silencio, volume (de_db, ate_db), desacelerar, acelerar, inverter, instrumental, voz.
"clipe": "fala" mostra a pessoa da fala, sempre com a boca na voz, em qualquer ponto do video.
camadas (foto ou cena parada): PNG com transparencia que anda "perto" vezes a camera do fundo: a foto ganha profundidade.
"""
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import aprovacao, foto, musica, voz as voz_motor, vozestudio
from .util import FONTES, conferir_video, cor_comum, diga, escrever, falhar, gravar, ler, no_projeto, pode_gravar, precisa, publicar, rodar, sha

FORMATOS = {'9:16': (1080, 1920), '1:1': (1080, 1080), '16:9': (1920, 1080)}
FPS = 30
FOTOS = foto.FOTOS


def _np():
    return musica._np()


# ------------------------------------------------------------------ tempos
def tempo(v, meta, dur):
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r'\s*(c\d+|b\d+|virada|fim|inicio)\s*([+-]\s*[\d.]+)?\s*', str(v))
    if not m:
        falhar(f'tempo "{v}" nao entendido: use segundos, c2, b7, virada, fim (com +0.2 se quiser).')
    nome, soma = m.group(1), float((m.group(2) or '0').replace(' ', ''))
    if nome == 'fim':
        t = dur
    elif nome == 'inicio':
        t = 0.0
    elif nome == 'virada':
        if meta.get('virada') is None:
            falhar('este trecho nao tem virada: use c, b ou segundos.')
        t = meta['virada']
    else:
        lista = meta['compassos' if nome[0] == 'c' else 'batidas']
        k = int(nome[1:])
        if k >= len(lista):
            falhar(f'"{nome}" nao existe: o trecho tem {len(lista)} {"compassos" if nome[0] == "c" else "batidas"}.')
        t = lista[k]['t']
    return t + soma


def preparar(mapa, base):
    """le o trecho, resolve os tempos e confere as regras antes de gastar render"""
    mapa = dict(mapa)
    base = Path(base).resolve()

    def cam(p):
        return str((base / p) if not Path(p).is_absolute() else Path(p))

    meta = ler(cam(mapa['trecho']))
    audio = cam(mapa.get('audio') or str(Path(mapa['trecho']).with_suffix('.wav')))
    dur = float(mapa.get('duracao') or meta['duracao'])
    if mapa.get('formato', '9:16') not in FORMATOS:
        falhar(f'formato "{mapa.get("formato")}" nao previsto: {", ".join(FORMATOS)}')
    fala = mapa.get('fala')
    if fala:
        fala = mapa['fala'] = {**fala, 'em': tempo(fala.get('em', 0), meta, dur)}
        if fala.get('volta') is not None:
            fala['volta'] = tempo(fala['volta'], meta, dur)
    if mapa.get('som_real'):
        mapa['som_real'] = [{**e, 't': tempo(e['t'], meta, dur)} for e in mapa['som_real']]
    planos, t0, principais = [], 0.0, 0
    if not mapa.get('planos'):
        falhar('o mapa nao tem planos.')
    for k, p in enumerate(mapa['planos'], 1):
        p = {**p, '_do_mapa': [*p]}                                              # o que a pessoa escreveu, separado do que o programa calcula
        if not str(p.get('ideia', '')).strip():
            falhar(f'plano {k} sem "ideia": escreva o que esta frase da musica mostra, ou tire o plano.')
        p['t0'] = t0
        p['t1'] = tempo(p.get('ate', 'fim'), meta, dur) if k < len(mapa['planos']) else dur
        p['n0'], p['n1'] = round(p['t0'] * FPS), round(p['t1'] * FPS)
        if p['n1'] - p['n0'] < 6:
            falhar(f'plano {k} dura menos de 0,2 s ({p["t0"]:.2f}-{p["t1"]:.2f}).')
        p['golpe_t'] = tempo(p['golpe'], meta, dur) if p.get('golpe') is not None else None
        if p['golpe_t'] is not None and not p['t0'] - 0.02 <= p['golpe_t'] < p['t1']:
            falhar(f'plano {k}: o golpe ({p["golpe_t"]:.2f}s) cai fora do plano ({p["t0"]:.2f}-{p["t1"]:.2f}).')
        principais += bool(p.get('principal'))
        if p.get('principal') and p['golpe_t'] is None:
            falhar(f'plano {k}: o golpe principal precisa de "golpe".')
        p['da_fala'] = p['clipe'] == 'fala'
        if p['da_fala'] and not fala:
            falhar(f'plano {k}: "clipe": "fala" precisa do bloco "fala" no mapa.')
        p['clipe'] = cam(fala['arquivo'] if p['da_fala'] else p['clipe'])
        if p.get('camera'):
            p['camera'] = [{**c, 't': tempo(c['t'], meta, dur) - p['t0'] if isinstance(c['t'], str) else float(c['t'])}
                           for c in p['camera']]
            if any(b['t'] < a['t'] for a, b in zip(p['camera'], p['camera'][1:])):
                falhar(f'plano {k}: as chaves de "camera" precisam estar em ordem de tempo.')
        def local(v):                                                        # em numero ja conta do comeco do plano
            return tempo(v, meta, dur) - p['t0'] if isinstance(v, str) else float(v)

        if p.get('luz'):
            p['luz'] = [{**x, **{q: local(x[q]) for q in ('acende', 'apaga') if x.get(q) is not None}} for x in p['luz']]
        if p.get('nitido'):
            p['nitido'] = [{**x, 't': local(x['t'])} for x in p['nitido']]
        foto.conferir(p, f'plano {k}: ')
        so_de_foto = [q for q in ('luz', 'vapor', 'nitido', 'cor', 'rostos', 'profundidade') if p.get(q)]
        if so_de_foto and not foto.e_foto(p['clipe']):
            falhar(f'plano {k}: "{so_de_foto[0]}" so existe em foto, e {Path(p["clipe"]).name} e um clipe.')
        if so_de_foto and p.get('camadas'):
            falhar(f'plano {k}: "camadas" e "{so_de_foto[0]}" nao andam juntas. Sem "camadas", a profundidade sai da propria foto.')
        if p.get('atravessa'):
            if k == len(mapa['planos']):
                falhar(f'plano {k}: "atravessa" leva ao plano seguinte, e este e o ultimo.')
            p['sai'] = p['atravessa']
        if planos and planos[-1].get('atravessa'):
            p['entra'] = planos[-1]['atravessa']
        for c in p.get('camadas', []):
            c['arquivo'] = cam(c['arquivo'])
        if not Path(p['clipe']).exists():
            falhar(f'plano {k}: clipe nao encontrado: {p["clipe"]}')
        planos.append(p)
        t0 = p['t1']
    if principais > 1:
        falhar('so um plano pode ser "principal": tremor, clarao e zoom sao do golpe principal.')
    textos = [{**x, 't0': tempo(x['de'], meta, dur), 't1': tempo(x['ate'], meta, dur)} for x in mapa.get('textos', [])]
    recursos = [{**r, 'de': tempo(r['de'], meta, dur), 'ate': tempo(r['ate'], meta, dur)} for r in mapa.get('recursos', [])]
    return {**mapa, 'meta': meta, 'audio': audio, 'duracao': dur, 'planos': planos, 'textos': textos,
            'recursos': recursos, 'base': base, 'cam': cam}


# ------------------------------------------------------------------ quadros
def sondar(arq):
    from .decupagem import info
    if Path(arq).suffix.lower() in FOTOS:
        w, h = foto.abrir(arq).size
        return {'largura': w, 'altura': h, 'fps': FPS, 'duracao': 1e9, 'audio': False, 'foto': True}
    return {**info(arq), 'foto': False}


def quadros(arq, de, ate, larg, alt, fps=None, inf=None):
    """quadros RGB (n, alt, larg, 3) do intervalo, ja no tamanho pedido (e no fps da fonte, sem inventar quadro)"""
    np = _np()
    inf = inf or sondar(arq)
    if inf['foto']:
        return np.asarray(foto.abrir(arq).resize((larg, alt), Image.LANCZOS))[None]
    fps = fps or inf['fps']
    r = rodar(['ffmpeg', '-v', 'error', '-ss', f'{max(0, de):.4f}', '-i', arq, '-t', f'{max(2 / fps, ate - de):.4f}',
               '-vf', f'fps={fps},scale={larg}:{alt}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    n = len(r.stdout) // (larg * alt * 3)
    if not n:
        falhar(f'nao consegui ler quadros de {arq} entre {de:.2f} e {ate:.2f}s.')
    return np.frombuffer(r.stdout, np.uint8)[:n * larg * alt * 3].reshape(n, alt, larg, 3)


def _pequeno(inf, lado=192):
    w, h = inf['largura'], inf['altura']
    k = lado / max(w, h)
    return max(2, round(w * k / 2) * 2), max(2, round(h * k / 2) * 2)


def sinais(q):
    """por quadro: claridade do que brilha, movimento e quanto da imagem mudou de lugar"""
    np = _np()
    g = q.astype('float32') @ np.asarray([0.2126, 0.7152, 0.0722], dtype='float32')
    achatado = g.reshape(len(g), -1)
    brilho = np.sort(achatado, axis=1)[:, int(achatado.shape[1] * 0.9):].mean(axis=1)
    claro = 0.5 * brilho + 0.5 * achatado.mean(axis=1)
    mov = np.concatenate([[0.0], np.abs(np.diff(g, axis=0)).reshape(len(g) - 1, -1).mean(axis=1)]) if len(g) > 1 else np.zeros(len(g))
    return claro, mov


def achar_gesto(q, tipo='movimento'):
    """indice do quadro do gesto e a confianca 0-1.
    clarao: primeiro quadro do maior salto de luz (ignicao, flash, porta que abre para fora)
    movimento: onde o movimento arranca. impacto: onde o movimento para de repente (chute, batida de porta)
    olhar: o pico de mudanca (virada de cabeca)"""
    np = _np()
    claro, mov = sinais(q)
    n = len(q)
    if n < 4:
        return 0, 0.0
    if tipo == 'clarao':
        d = np.diff(claro, prepend=claro[0])
        lento = claro[2:] - claro[:-2]
        pico = int(np.argmax(lento)) + 1
        k = pico
        while k > 1 and d[k - 1] > 0.25 * max(d[pico], lento[pico - 1] / 2):
            k -= 1
        while k < n - 1 and d[k] < 0.25 * max(d[pico], lento[pico - 1] / 2):
            k += 1
        conf = float(np.clip(lento.max() / (np.percentile(np.abs(lento), 90) * 3 + 1.0), 0, 1))
        return k, round(conf, 2)
    suave = np.convolve(mov, np.ones(3) / 3, mode='same')
    d = np.diff(suave, prepend=suave[0])
    if tipo == 'impacto':
        k = int(np.argmin(d[2:-1])) + 2
    elif tipo == 'movimento':
        pico = int(np.argmax(suave[1:])) + 1
        base = float(np.percentile(suave[1:], 20))
        meio = base + 0.35 * (suave[pico] - base)
        k = pico
        while k > 1 and suave[k - 1] > meio:
            k -= 1
    elif tipo == 'olhar':
        k = int(np.argmax(suave[1:])) + 1
    else:
        falhar(f'tipo de gesto "{tipo}" nao existe: clarao, movimento, impacto, olhar (ou o segundo exato).')
    conf = float(np.clip((suave.max() - np.median(suave)) / (suave.max() + 1e-6), 0, 1))
    return k, round(conf, 2)


def gesto_de(p, inf):
    """segundo do clipe em que o gesto acontece"""
    g = p.get('gesto')
    if isinstance(g, (int, float)):
        return float(g), 'marcado a mao', 1.0
    if inf['foto']:
        return 0.0, 'foto', 1.0
    g = g or {'tipo': 'movimento'}
    a, b = g.get('janela') or (0, min(inf['duracao'], 12))
    w, h = _pequeno(inf, 128)
    q = quadros(p['clipe'], a, b, w, h, inf=inf)
    k, conf = achar_gesto(q, g.get('tipo', 'movimento'))
    return a + k / inf['fps'], g.get('tipo', 'movimento'), conf


# ------------------------------------------------------------------ velocidade
def curva(p, fps_fonte):
    """para cada quadro de saida do plano, o segundo da fonte. No golpe, exatamente o gesto."""
    np = _np()
    n0, n1 = p['n0'], p['n1']
    gn = round(p['golpe_t'] * FPS) if p['golpe_t'] is not None else n0
    gn = min(max(gn, n0), n1 - 1)
    t = np.arange(n0, n1) / FPS
    vel = p.get('velocidade', 1.0)
    if isinstance(vel, (list, tuple)):                                       # [[t em volta do golpe, v], ...]
        kt, kv = [float(a) for a, _ in vel], [float(b) for _, b in vel]
        for i in range(1, len(kt)):                                          # mesmo t: degrau
            kt[i] = max(kt[i], kt[i - 1] + 1e-6)
        v = np.interp(t - gn / FPS, kt, kv)
    else:
        v = np.full(len(t), float(vel))
    r = p.get('rampa')
    if r:
        d = np.abs(t - gn / FPS)
        x = np.clip(d / float(r.get('janela', 0.6)), 0, 1)
        x = x * x * (3 - 2 * x)
        v = float(r.get('no_golpe', 1.0)) + (float(r.get('fora', 1.0)) - float(r.get('no_golpe', 1.0))) * x
    minimo = min(1.0, FPS / fps_fonte)                                      # 60 fps aguenta 0,5x; 30 fps, so 1x
    lento = (v > 1e-3) & (v < minimo - 1e-3)                                 # congelar (0) pode; arrastar repetindo, nao
    if lento.sum() > 0.2 * FPS:
        falhar(f'velocidade {v[lento].min():.2f}x num clipe de {fps_fonte:g} fps repetiria quadros (trava). '
               f'Minimo aqui: {minimo:.2f}x. Use um clipe com mais quadros por segundo.')
    s = np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2) / FPS])
    return s - s[gn - n0], gn


# ------------------------------------------------------------------ enquadramento e cor
def trajetoria(p, inf, fontes, larg, alt):
    """centro do recorte por quadro (fracoes). Segue o assunto; se ele quase nao anda, fica parado."""
    np = _np()
    n = len(fontes)
    foco = p.get('foco', 'auto')
    if foco != 'auto':
        if isinstance(foco, (int, float)):
            return np.tile([float(foco), 0.5], (n, 1))
        if isinstance(foco[0], (list, tuple)):                              # [[t,x,y], ...] chaves a mao
            k = np.asarray(foco, float)
            t = np.arange(n) / FPS
            return np.stack([np.interp(t, k[:, 0], k[:, i]) for i in (1, 2)], axis=1)
        return np.tile([float(foco[0]), float(foco[1])], (n, 1))
    w, h = _pequeno(inf, 160)
    q = quadros(p['clipe'], float(min(fontes)), float(max(fontes)) + 2 / inf['fps'], w, h, inf=inf)
    ini = float(min(fontes))
    idx = np.clip(np.round((fontes - ini) * inf['fps']).astype(int), 0, len(q) - 1)
    g = q.astype('float32').mean(axis=3)
    xs, ys = (np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h
    centros, pesos = [], []
    for i in idx:
        f = g[i]
        borda = np.abs(np.diff(f, axis=1, prepend=f[:, :1])) + np.abs(np.diff(f, axis=0, prepend=f[:1]))
        mov = np.abs(f - g[max(0, i - 2)])
        claro = np.maximum(0, f - np.percentile(f, 92))
        s = borda + 2.0 * mov + 1.5 * claro
        s = np.maximum(0, s - np.percentile(s, 80))
        tot = s.sum()
        centros.append([float((s.sum(axis=0) * xs).sum() / tot), float((s.sum(axis=1) * ys).sum() / tot)] if tot > 0 else [0.5, 0.5])
        pesos.append(float(tot))
    c = np.asarray(centros)
    pw = np.asarray(pesos) + 1e-6
    med = (c * pw[:, None]).sum(axis=0) / pw.sum()
    sig = 0.45 * FPS
    k = np.exp(-0.5 * (np.arange(-int(3 * sig), int(3 * sig) + 1) / sig) ** 2)
    k /= k.sum()
    pad = len(k) // 2
    out = np.stack([np.convolve(np.pad(c[:, j], pad, mode='edge'), k, mode='valid')[:n] for j in (0, 1)], axis=1)
    for j in (0, 1):
        if np.ptp(out[:, j]) < 0.05:
            out[:, j] = med[j]
    return out


def medidas_de_cor(arq, inf, de, ate):
    np = _np()
    w, h = _pequeno(inf, 96)
    q = quadros(arq, de, ate, w, h, fps=None if inf['foto'] else 3, inf=inf).reshape(-1, 3).astype('float32')
    return np.percentile(q, [2, 50, 98], axis=0)


def tabelas_de_cor(medidas, forca=0.3):
    """leva preto, meio e branco de cada fonte um pouco em direcao ao conjunto (nao muda a noite em dia)"""
    np = _np()
    if len(medidas) < 2:
        return [None] * len(medidas)
    m = np.stack(medidas)
    lum = m @ np.asarray([0.2126, 0.7152, 0.0722])
    alvo_l = np.median(lum, axis=0)
    out = []
    for i in range(len(m)):
        dom = m[i] - lum[i][:, None]                                         # desvio de cor (branco)
        dom_alvo = np.median(m - lum[:, :, None], axis=0)
        novo_l = lum[i] + np.clip((alvo_l - lum[i]) * forca, -14, 14)
        novo = novo_l[:, None] + dom + np.clip((dom_alvo - dom) * forca, -10, 10)
        lut = np.zeros((3, 256), dtype='uint8')
        for c in range(3):
            xp = np.maximum.accumulate(np.concatenate([[0], m[i][:, c], [255]]))
            fp = np.concatenate([[0], novo[:, c], [255]])
            lut[c] = np.clip(np.interp(np.arange(256), xp + np.arange(5) * 1e-3, fp), 0, 255)
        out.append(lut)
    return out


def igualar(m, medidas):
    """a tabela de cor de cada plano. So se igualam os planos do mesmo "lugar"; quem tem "cor" propria nao se mexe"""
    forca, planos = float(m.get('igualar_cor', 0.3)), m['planos']
    luts = [None] * len(planos)
    if not forca:
        return luts
    soltos = [i for i, p in enumerate(planos) if not p.get('cor')]
    for lugar in {planos[i].get('lugar') for i in soltos}:
        grupo = [i for i in soltos if planos[i].get('lugar') == lugar]
        for i, t in zip(grupo, tabelas_de_cor([medidas[i] for i in grupo], forca)):
            luts[i] = t
    np = _np()
    if len(soltos) > 1 and not any(p.get('lugar') for p in planos):          # quente contra frio, claro contra escuro: pode ser a ideia
        cor = np.stack([medidas[i][1] - medidas[i][1].mean() for i in soltos])
        if float(np.ptp(cor[:, 0] - cor[:, 2])) > 45:
            diga(f'AVISO: ha planos quentes e planos frios, e "igualar_cor" ({forca:g}) esta aproximando uns dos outros. '
                 'Se esse contraste e a ideia, de "lugar" a cada plano, ou "igualar_cor": 0.')
    return luts


QUASE_PARADO = 2.2      # medido: foguete na torre 0,8 a 2,0; pessoa falando 1,2 a 3; queda de cabine 5 a 20


def camera(p, n):
    """(zoom, centro) por quadro do plano, a partir das chaves"""
    zoom, centro, _, _ = foto.trajeto(p['camera'], _np().arange(n) / FPS)
    return zoom, centro


def recorte(inf, larg, alt, zoom=1.0):
    """tamanho em que a fonte e lida: nativa, ou menor quando sobra resolucao"""
    k = min(1.0, max(larg / inf['largura'], alt / inf['altura']) * max(1.0, zoom))
    return max(2, round(inf['largura'] * k / 2) * 2), max(2, round(inf['altura'] * k / 2) * 2)


def cortar_quadro(img, centro, larg, alt, zoom=1.0):
    """janela em volta do centro, com precisao de fracao de pixel (sem tremer) e uma so mudanca de tamanho"""
    H, W = img.shape[:2]
    k = max(larg / W, alt / H) * max(1.0, zoom)
    bw, bh = min(W, larg / k), min(H, alt / k)
    x = min(max(centro[0] * W - bw / 2, 0), W - bw)
    y = min(max(centro[1] * H - bh / 2, 0), H - bh)
    return Image.fromarray(img).resize((larg, alt), Image.BICUBIC, box=(x, y, x + bw, y + bh))


def por_camadas(img, camadas, zoom, centro, z0, c0):
    """recortes na frente de uma imagem parada: andam mais que o fundo quando a camera anda (profundidade)"""
    W, H = img.size
    img = img.convert('RGBA')
    for c in camadas:
        im = c.setdefault('_im', Image.open(c['arquivo']).convert('RGBA'))
        perto = float(c.get('perto', 1.4))
        x0, y0 = c.get('centro', [0.5, 0.5])
        z = 1 + (zoom / z0 - 1) * perto
        lar = W * float(c.get('largura', 1.0)) * z
        alt = lar * im.height / im.width
        px = W * (0.5 + (x0 - 0.5) * z - (centro[0] - c0[0]) * perto * zoom)
        py = H * (0.5 + (y0 - 0.5) * z - (centro[1] - c0[1]) * perto * zoom)
        k = im.width / lar
        cam = im.transform((W, H), Image.AFFINE, (k, 0, (lar / 2 - px) * k, 0, k, (alt / 2 - py) * k), resample=Image.BICUBIC)
        img = Image.alpha_composite(img, cam)
    return img.convert('RGB')


# ------------------------------------------------------------------ texto e efeitos
def desenhar_texto(img, x, t, escala=1.0):
    W, H = img.size
    ent = min(1.0, (t - x['t0']) / 0.12)
    sai = min(1.0, max(0.0, (x['t1'] - t) / 0.1))
    a = min(ent, sai)
    if a <= 0:
        return img
    tam = int(x.get('tam', 120) * escala)
    f = ImageFont.truetype(str(FONTES / x.get('fonte', 'Anton-Regular.ttf')), tam)
    linhas = str(x['texto']).split('\n')
    camada = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    y = H * float(x.get('y', 0.5)) - len(linhas) * tam * 0.6 + (1 - ent) ** 2 * 40 * escala
    for ln in linhas:
        w = d.textlength(ln, font=f)
        if w > W * 0.86:
            falhar(f'o texto "{ln}" nao cabe na largura: diminua "tam" ou quebre a linha.')
        d.text(((W - w) / 2, y), ln, font=f, fill=x.get('cor', '#FFFFFF'),
               stroke_width=max(2, tam // 60), stroke_fill=(0, 0, 0, 170))
        y += tam * 1.2
    # halo escuro atras das letras: texto branco continua legivel sobre fogo, ceu ou parede clara
    halo = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    halo.putalpha(camada.getchannel('A').filter(ImageFilter.GaussianBlur(tam / 9)).point(lambda v: min(215, v * 3)))
    camada = Image.alpha_composite(halo, camada)
    if a < 1:
        camada.putalpha(camada.getchannel('A').point(lambda v: int(v * a)))
    return Image.alpha_composite(img.convert('RGBA'), camada).convert('RGB')


def golpe_principal(img, dt, ef, semente, escala=1.0):
    """tremor que morre, clarao de poucos quadros e zoom que assenta: so a partir do golpe principal"""
    W, H = img.size
    if dt < 0 or dt > 0.6:
        return img
    z = 1 + ef.get('zoom', 0.06) * math.exp(-dt / 0.14)
    amp = ef.get('tremor', 14) * escala * math.exp(-dt / 0.13)
    dx = amp * math.sin(2 * math.pi * 13 * dt + semente)
    dy = amp * math.sin(2 * math.pi * 17 * dt + 1.7)
    z = max(z, 1 + 2 * max(abs(dx) / W, abs(dy) / H) + 0.002)
    k = 1 / z
    img = img.transform((W, H), Image.AFFINE, (k, 0, W / 2 * (1 - k) + dx, 0, k, H / 2 * (1 - k) + dy), resample=Image.BICUBIC)
    c = ef.get('clarao', 0.35) * math.exp(-dt / 0.05)
    if c > 0.01:
        img = Image.blend(img, Image.new('RGB', (W, H), (255, 244, 225)), min(0.8, c))
    return img


# ------------------------------------------------------------------ render
def planejar(m):
    """acha os gestos, as curvas de velocidade e as distancias gesto-golpe (sem renderizar)"""
    np = _np()
    for k, p in enumerate(m['planos'], 1):
        inf = p['inf'] = sondar(p['clipe'])
        if p.get('da_fala'):
            if p.get('velocidade', 1.0) != 1.0 or p.get('rampa'):
                falhar(f'plano {k}: a pessoa da fala nao muda de velocidade (a boca sairia da voz).')
            g, tipo, conf = (p['golpe_t'] if p['golpe_t'] is not None else p['n0'] / FPS) - m['fala']['em'], 'fala', 1.0
        else:
            g, tipo, conf = gesto_de(p, inf)
        s, gn = curva(p, inf['fps'])
        fontes = g + s
        if inf['foto']:
            fontes = np.zeros_like(fontes)
        elif fontes[0] < -1e-3 or fontes[-1] > inf['duracao'] - 0.5 / inf['fps']:      # o ultimo quadro comeca 1/fps antes do fim: meio de folga
            falhar(f'plano {k}: o clipe nao tem material. Precisa de {fontes[0]:.2f}s a {fontes[-1]:.2f}s '
                   f'e o clipe vai de 0 a {inf["duracao"]:.2f}s. Mude o gesto, a velocidade ou o plano.')
        p.update(gesto_s=round(float(g), 4), gesto_tipo=tipo, gesto_conf=conf, fontes=fontes, golpe_n=gn)
        if p['golpe_t'] is not None:
            # o quadro da fonte escolhido no golpe contra o quadro do gesto, em quadros de saida
            escolhido = round(float(fontes[gn - p['n0']]) * inf['fps']) / inf['fps']
            i = gn - p['n0']                                                  # a velocidade que o clipe tem no golpe
            v = 1.0 if len(fontes) < 2 else float(fontes[min(i + 1, len(fontes) - 1)] - fontes[min(i + 1, len(fontes) - 1) - 1]) * FPS
            erro = abs(gn / FPS - p['golpe_t']) * FPS + abs(escolhido - g) / max(v, 0.5) * FPS
            p['dist_quadros'] = 0.0 if inf['foto'] else round(float(erro), 2)
    return m


def renderizar_video(m, saida_mp4, de=0.0, ate=None, escala=1.0):
    np = _np()
    W, H = (round(v * escala / 2) * 2 for v in FORMATOS[m.get('formato', '9:16')])
    ate = m['duracao'] if ate is None else ate
    ef = m.get('efeitos', {})
    medidas = []
    for p in m['planos']:
        inf = p['inf']
        medidas.append(medidas_de_cor(p['clipe'], inf, float(p['fontes'][0]), float(p['fontes'][-1]) + 0.3))
    luts = igualar(m, medidas)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-preset', 'medium' if escala == 1 else 'veryfast', '-crf', '18',
                            *cor_comum(), '-threads', '6', '-movflags', '+faststart', str(saida_mp4)], stdin=subprocess.PIPE)
    n_ini, n_fim = round(de * FPS), round(ate * FPS)
    principal = next((p for p in m['planos'] if p.get('principal')), None)
    # a luz que acende no golpe ja e o clarao: um veu branco por cima so lavaria a imagem
    acende = principal and any(abs(x['acende'] + principal['t0'] - principal['golpe_t']) < 0.1 for x in principal.get('luz') or [] if x.get('acende') is not None)
    ef_principal = {'clarao': 0, **ef} if acende else ef

    def acabar(img, p, n, lut, enquadre=None):
        """o que vale para todo plano, depois do enquadramento: cor, camadas, parede, golpe, texto e fim em preto"""
        t = n / FPS
        if lut is not None and not p.get('da_fala'):
            img = Image.fromarray(np.stack([lut[c][np.asarray(img)[..., c]] for c in range(3)], axis=2))
        if p.get('camadas'):
            img = por_camadas(img, p['camadas'], *enquadre)
        if p.get('entra') or p.get('sai'):
            img = Image.fromarray(foto.parede(np.asarray(img), p, (n - p['n0']) / FPS, (p['n1'] - p['n0']) / FPS))
        if principal is p:
            img = golpe_principal(img, (n - p['golpe_n']) / FPS, ef_principal, 0.6, escala)
        for x in m['textos']:
            if x['t0'] <= t < x['t1']:
                img = desenhar_texto(img, x, t, escala)
        fade = m.get('fim_em_preto', 0)
        if fade and t > m['duracao'] - fade:
            img = Image.eval(img, lambda v, k=max(0.0, (m['duracao'] - t) / fade): int(v * k))
        return img

    for p, lut in zip(m['planos'], luts):
        a, b = max(p['n0'], n_ini), min(p['n1'], n_fim)
        if a >= b:
            continue
        inf = p['inf']
        if foto.viva(p):
            v = foto.Viva(p, W, H, (p['n1'] - p['n0']) / FPS, foto.guardados(m['base']))
            for aviso in v.avisos():
                diga(f'AVISO: plano {m["planos"].index(p) + 1}: {aviso}')
            for n in range(a, b):
                enc.stdin.write(acabar(Image.fromarray(v.quadro((n - p['n0']) / FPS)), p, n, lut).tobytes())
            continue
        if p.get('camera'):
            zooms, centros = camera(p, p['n1'] - p['n0'])
        else:
            centros = trajetoria(p, inf, p['fontes'], W, H)
            zooms = np.full(len(centros), float(p.get('zoom', 1.0)))
            if inf['foto']:                                                  # foto sem camera anda devagar, sem parar
                zooms = zooms * np.linspace(1, 1.05, len(zooms))
        z_ini, c_ini = zooms[0], centros[0]
        zooms, centros = zooms[a - p['n0']:b - p['n0']], centros[a - p['n0']:b - p['n0']]
        sw, sh = recorte(inf, W, H, float(zooms.max()))
        sel = p['fontes'][a - p['n0']:b - p['n0']]
        ini = float(sel.min())
        q = None if inf['foto'] else _ler_janela(p['clipe'], inf, sel, sw, sh)
        parada = quadros(p['clipe'], 0, 0, sw, sh, inf=inf)[0] if inf['foto'] else None
        for j, n in enumerate(range(a, b)):
            bruto = parada if parada is not None else q[int(round((sel[j] - ini) * inf['fps']))]
            img = cortar_quadro(bruto, centros[j], W, H, zooms[j])
            enc.stdin.write(acabar(img, p, n, lut, (zooms[j], centros[j], z_ini, c_ini)).tobytes())
        if q is not None:
            q.fechar()
    enc.stdin.close()
    if enc.wait():
        falhar('o ffmpeg nao conseguiu gravar o video.')
    return saida_mp4


def _ler_janela(arq, inf, sel, sw, sh):
    """quadros nativos da janela usada, lidos em fluxo (a fonte so anda para a frente): um quadro na memoria.
    Devolve um indexavel por round((t - min) * fps)."""
    np = _np()
    ini = float(sel.min())
    fps = inf['fps']
    tam = sw * sh * 3
    n = int(round((float(sel.max()) - ini) * fps)) + 1
    proc = subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-ss', f'{ini:.4f}', '-i', str(arq), '-vf',
                             f'fps={fps},scale={sw}:{sh}:flags=lanczos', '-frames:v', str(n), '-f', 'rawvideo',
                             '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)

    class Janela:
        pos, atual = -1, None

        def __getitem__(self, i):
            while self.pos < i:
                b = proc.stdout.read(tam)
                if len(b) < tam:
                    break
                self.pos, self.atual = self.pos + 1, np.frombuffer(b, np.uint8).reshape(sh, sw, 3)
            if self.atual is None:
                falhar(f'nao consegui ler quadros de {arq}.')
            return self.atual

        def fechar(self):
            proc.stdout.close()
            proc.kill()
            proc.wait()
    return Janela()


SOBE_NO_MAXIMO = 18.0      # dB: acima disso, uma gravacao quase muda vira chiado


def sons_dos_clipes(m):
    """o som real de cada clipe, alinhado pelo golpe e em velocidade normal (som acelerado nao e som real)"""
    out = []
    for p in m['planos']:
        if p.get('som_db') is None or not p['inf']['audio']:
            continue
        g_out = p['golpe_n'] / FPS
        g_src = p['gesto_s']
        t0, t1 = p['t0'] - float(p.get('som_antes', 0)), p['t1'] + float(p.get('som_depois', 0.06))
        t0 = max(0.0, t0, g_out - g_src)
        t1 = min(m['duracao'], t1, g_out + p['inf']['duracao'] - g_src)
        a = g_src + (t0 - g_out)
        x = musica.carregar(p['clipe'])
        seg = x[int(a * musica.SR):int((a + t1 - t0) * musica.SR)]
        pico = float(abs(seg).max()) if len(seg) else 0
        if pico < 1e-4:
            continue
        nivel = -20.0 - musica.rms_db(seg)                                   # todos partem do mesmo nivel
        nivel = min(nivel, 20 * math.log10(0.9 / pico), SOBE_NO_MAXIMO)
        out.append({'x': seg, 't': t0, 'db': nivel + float(p['som_db']), 'fade': float(p.get('som_fade', 0.05))})
    for e in m.get('som_real', []):                                          # som gravado que passa por cima do corte
        if not str(e.get('motivo', '')).strip():
            falhar('cada item de "som_real" precisa de "motivo".')
        t0, dur = e['t'], float(e['dur'])
        x = musica.carregar(m['cam'](e['arquivo']))
        seg = x[int(float(e['de']) * musica.SR):int((float(e['de']) + dur) * musica.SR)]
        if not len(seg) or float(abs(seg).max()) < 1e-4:
            falhar(f'som_real: {e["arquivo"]} nao tem som a partir de {e["de"]}s.')
        nivel = min(-20.0 - musica.rms_db(seg), 20 * math.log10(0.9 / float(abs(seg).max())), SOBE_NO_MAXIMO)
        out.append({'x': seg, 't': t0, 'db': nivel + float(e.get('db', -10)), 'fade': float(e.get('fade', 0.08))})
    return out


def mixar(m, pasta):
    """(com.wav, sem.wav, faixa-editada.wav) e os numeros"""
    np = _np()
    pasta = Path(pasta)
    n = int(round(m['duracao'] * musica.SR))
    mus = musica.carregar(m['audio'])
    stems = None
    fala_cfg = m.get('fala')
    precisa_stems = any(r['tipo'] in ('voz', 'instrumental') for r in m['recursos'])
    if fala_cfg and m['meta'].get('canta'):
        precisa_stems = True
    if precisa_stems:
        stems = musica.separar(mus)
        if stems is None:
            falhar('este mapa pede a voz separada da musica: instale openunmix.')
    mus = musica.aplicar_recursos(mus, m['recursos'], stems)
    fala, falas, volta = None, None, (fala_cfg or {}).get('volta')
    if fala_cfg:
        em = float(fala_cfg.get('em', 0))
        fala = musica.carregar(vozestudio.tratada(m['cam']('.'), m['cam'](fala_cfg['arquivo']))[0])
        falas = [[p['i'] + em, p['f'] + em] for p in voz_motor.ler_palavras_externas(m['cam'](fala_cfg['palavras']))]
        nivel = np.abs(fala).max(axis=1)                                     # o transcritor costuma adiantar a primeira palavra
        soa = np.flatnonzero(nivel > max(0.05 * nivel.max(), 1e-4))
        if not len(soa):
            falhar(f'a gravacao da fala esta muda: {fala_cfg["arquivo"]}')
        falas[0][0] = min(max(falas[0][0], soa[0] / musica.SR + em), falas[0][1] - 0.05)
        fala = np.concatenate([np.zeros((int(round(em * musica.SR)), 2), 'float32'), fala])[:n]
        ativo = np.zeros(len(fala), bool)
        for a, b in falas:
            ativo[int(a * musica.SR):int(b * musica.SR)] = True
        fala = fala * 10 ** ((-18 - musica.rms_db(fala[ativo])) / 20)
    sons = sons_dos_clipes(m)
    com, sem = musica.mixar(n, mus, sons, fala, falas, float(m.get('musica_db', 0)),
                            float((fala_cfg or {}).get('sob_db', 18)), stems[1] if stems else None, volta)
    antes = musica.medir(com)['lufs']
    com_n = musica.normalizar(com)
    ganho = musica.ALVO_LUFS - antes
    if np.abs(sem).max() > 1e-4:                                             # mesmo ganho: a camada soa igual nas duas
        sem_n = musica.normalizar(sem) if fala is not None else musica.limitar(sem * 10 ** (ganho / 20), musica.TETO_DB - 0.7)
    else:
        sem_n = sem
    faixa = musica.normalizar(mus[:n])
    for nome, x in (('com.wav', com_n), ('sem.wav', sem_n), ('faixa-editada.wav', faixa)):
        musica.salvar(x, pasta / nome)
    musica.salvar(faixa, pasta / 'faixa-editada.mp3')
    num = {'com': musica.medir(com_n), 'faixa': musica.medir(faixa)}
    if fala is not None:
        # o que da para medir sem ouvir: a voz contra a musica que ficou embaixo dela
        so_mus = com - sem
        num['voz_acima_da_musica_db'] = round(musica.rms_db((sem)[:len(ativo)][ativo]) - musica.rms_db(so_mus[:len(ativo)][ativo]), 1)
        ult = max(b for _, b in falas)
        num['musica_antes_da_virada_db'] = round(musica.rms_db(so_mus[int((ult - 1) * musica.SR):int(ult * musica.SR)]), 1)
        v = volta if volta is not None else m['meta'].get('virada')
        if v and v < m['duracao']:
            num['musica_na_virada_db'] = round(musica.rms_db(so_mus[int(v * musica.SR):int((v + 1) * musica.SR)]), 1)
            num['virada_apos_ultima_palavra_s'] = round(v - ult, 2)
    return num


def juntar(video, wav, saida):
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', wav, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
           '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', saida])
    return saida


def conferir(m, video, pasta):
    """olha o video pronto: folha com o quadro antes, no e depois de cada golpe, e o gesto medido na saida"""
    np = _np()
    W, H = FORMATOS[m.get('formato', '9:16')]
    tw, th = round(360 * min(1.0, W / H * 1.0) if W < H else 480), 0
    th = round(tw * H / W)
    linhas, rel = [], []
    for k, p in enumerate(m['planos'], 1):
        if p['golpe_t'] is None:
            continue
        gn = p['golpe_n']
        ts = [(gn + d) / FPS for d in (-2, -1, 0, 1, 2) if p['n0'] - 2 <= gn + d < round(m['duracao'] * FPS)]
        imgs = []
        for t in ts:
            r = rodar(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t - 0.001):.4f}', '-i', video, '-frames:v', '1',
                       '-vf', f'scale={tw}:{th}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], verificar=False)
            if len(r.stdout) >= tw * th * 3:
                imgs.append((t, Image.frombytes('RGB', (tw, th), r.stdout[:tw * th * 3])))
        linhas.append((k, p, imgs))
        item = {'plano': k, 'golpe_s': round(p['golpe_t'], 3), 'quadro_do_golpe': gn, 'gesto_no_clipe_s': p['gesto_s'],
                'tipo': p['gesto_tipo'], 'confianca_do_gesto': p['gesto_conf'], 'distancia_quadros': p['dist_quadros'],
                'principal': bool(p.get('principal'))}
        # medida independente, no arquivo pronto (so da para ver o salto se o plano comeca antes do golpe)
        if p['gesto_tipo'] == 'clarao' and gn - p['n0'] >= 3:
            a = max(p['n0'], gn - 15)
            b = min(p['n1'], gn + 15)
            sw, sh = _pequeno({'largura': W, 'altura': H}, 128)
            q = quadros(video, a / FPS, b / FPS, sw, sh, fps=FPS, inf={'foto': False})
            i, _ = achar_gesto(q, 'clarao')
            item['medido_no_video_quadros'] = a + i - gn
        rel.append(item)
    if linhas:
        folha = Image.new('RGB', (5 * (tw + 8) + 8, len(linhas) * (th + 34) + 8), (20, 20, 22))
        d = ImageDraw.Draw(folha)
        f = ImageFont.truetype(str(FONTES / 'Poppins-Medium.ttf'), 18)
        for li, (k, p, imgs) in enumerate(linhas):
            y = 8 + li * (th + 34)
            for c, (t, im) in enumerate(imgs):
                folha.paste(im, (8 + c * (tw + 8), y))
                d.text((12 + c * (tw + 8), y + th + 6), f'{t:.3f}s' + ('  GOLPE' if round(t * FPS) == p['golpe_n'] else ''),
                       font=f, fill=(255, 210, 90) if round(t * FPS) == p['golpe_n'] else (220, 220, 225))
        folha.save(Path(pasta) / 'golpes.jpg', quality=88)
    cortes = [p['n0'] / FPS for p in m['planos'][1:]]
    meta = m['meta']
    fortes = [g['t'] for g in meta['golpes'] if g['forca'] >= 0.6]
    com_corte = sum(1 for t in fortes if any(abs(t - c) <= 1.5 / FPS for c in cortes))
    return {'golpes': rel, 'cortes': len(cortes),
            'cortes_na_batida': sum(1 for c in cortes if any(abs(b['t'] - c) <= 1 / FPS for b in meta['batidas'])),
            'golpes_fortes': len(fortes), 'golpes_fortes_com_corte': com_corte,
            'golpes_fortes_sem_corte': len(fortes) - com_corte,
            'duracao_dos_planos_s': [round((p['n1'] - p['n0']) / FPS, 2) for p in m['planos']]}


# ------------------------------------------------------------------ ver em movimento
def fluxo(a, b, raio=8, bloco=12):
    """para onde a imagem vai entre dois quadros cinza pequenos: (dx, dy) por bloco e o peso de cada bloco"""
    np = _np()
    from scipy.ndimage import uniform_filter
    h, w = (a.shape[0] // bloco) * bloco, (a.shape[1] // bloco) * bloco
    a, b = a[:h, :w].astype('float32'), b[:h, :w].astype('float32')
    meio = (slice(bloco // 2, None, bloco), slice(bloco // 2, None, bloco))
    melhor, vx, vy = None, None, None
    ordem = sorted(((x, y) for y in range(-raio, raio + 1) for x in range(-raio, raio + 1)), key=lambda d: d[0] ** 2 + d[1] ** 2)
    parado = None
    for dx, dy in ordem:                                                     # do menor passo ao maior: empate fica parado
        e = uniform_filter(np.abs(np.roll(b, (-dy, -dx), (0, 1)) - a), bloco)[meio]
        if melhor is None:
            melhor, parado, vx, vy = e.copy(), e.copy(), np.zeros_like(e), np.zeros_like(e)
            continue
        ganha = e < melhor - 0.05
        melhor[ganha], vx[ganha], vy[ganha] = e[ganha], dx, dy
    return vx, vy, np.maximum(0, parado - melhor)


def _direcao(dx, dy):
    if math.hypot(dx, dy) < 0.6:
        return 'parado'
    nomes = ['direita', 'direita-baixo', 'baixo', 'esquerda-baixo', 'esquerda', 'esquerda-cima', 'cima', 'direita-cima']
    return nomes[round(math.degrees(math.atan2(dy, dx)) / 45) % 8]


def olhar_o_video(m, video):
    """o que se mede sem julgar gosto: onde cada corte larga e pega o olho, para que lado o gesto ia e segue,
    e quanto tempo a imagem fica sem mudar"""
    np = _np()
    W, H = FORMATOS[m.get('formato', '9:16')]
    w, h = _pequeno({'largura': W, 'altura': H}, 192)
    q = quadros(video, 0, m['duracao'], w, h, fps=FPS, inf={'foto': False}).astype('float32').mean(axis=3)
    xs, ys = (np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h
    batidas = [b['t'] for b in m['meta']['batidas']]

    def lado(a, b):
        a, b = max(0, a), min(len(q) - 1, b)
        if b - a < 1:
            return None, (0.0, 0.0)
        d = np.abs(q[b] - q[a])
        d = np.maximum(0, d - np.percentile(d, 85))
        olho = None if d.sum() < 50 else [round(float((d.sum(0) * xs).sum() / d.sum()), 2), round(float((d.sum(1) * ys).sum() / d.sum()), 2)]
        vx, vy, peso = fluxo(q[a], q[b])
        t = peso.sum()
        return olho, (float((vx * peso).sum() / t), float((vy * peso).sum() / t)) if t > 1 else (0.0, 0.0)

    cortes = []
    for k, p in enumerate(m['planos'][1:], 2):
        n = p['n0']
        oa, va = lado(n - 3, n - 1)
        ob, vb = lado(n, n + 2)
        cortes.append({'para_o_plano': k, 's': round(n / FPS, 2),
                       'da_batida_ms': round(min((n / FPS - b for b in batidas), key=abs) * 1000),
                       'olho_sai': oa, 'olho_entra': ob,
                       'salto_do_olho': round(math.dist([oa[0] * W / H, oa[1]], [ob[0] * W / H, ob[1]]), 2) if oa and ob else None,
                       'ia_para': _direcao(*va), 'segue_para': _direcao(*vb)})
    # movimento a cada quarto de segundo, sem contar a troca de plano
    dif = np.abs(np.diff(q, axis=0)).mean(axis=(1, 2))
    for p in m['planos'][1:]:
        if 0 < p['n0'] <= len(dif):
            dif[p['n0'] - 1] = 0
    marcas = [round(i * FPS / 4) for i in range(int(len(dif) / FPS * 4) + 2)]
    mov = [round(float(dif[i:j].max()), 2) for i, j in zip(marcas, marcas[1:]) if i < len(dif)]
    parados, ini = [], None
    for i, v in enumerate(mov + [99]):
        if v < QUASE_PARADO and ini is None:
            ini = i
        elif v >= QUASE_PARADO and ini is not None:
            if i - ini >= 6:
                parados.append([round(ini / 4, 2), round(i / 4, 2)])
            ini = None
    return {'cortes': cortes, 'movimento_por_quarto_de_s': mov, 'quase_parado_s': parados,
            'primeiro_segundo': round(float(np.mean(mov[:4])), 2)}


def tira(m, video, destino, qps=8, colunas=None, larg=150):
    """o video inteiro em 8 quadros por segundo, com o tempo, o corte (traco vermelho) e o golpe (traco amarelo)"""
    W, H = FORMATOS[m.get('formato', '9:16')]
    if W > H:
        larg = 260
    alt = round(larg * H / W / 2) * 2
    colunas = colunas or (16 if W <= H else 8)
    q = quadros(video, 0, m['duracao'], larg, alt, fps=qps, inf={'foto': False})
    linhas = (len(q) + colunas - 1) // colunas
    folha = Image.new('RGB', (colunas * (larg + 3), linhas * (alt + 22)), (18, 18, 20))
    d = ImageDraw.Draw(folha)
    f = ImageFont.truetype(str(FONTES / 'Poppins-Medium.ttf'), 13)
    cortes, golpes = [p['t0'] for p in m['planos'][1:]], [p['golpe_t'] for p in m['planos'] if p['golpe_t'] is not None]
    for i, im in enumerate(q):
        x, y, t = (i % colunas) * (larg + 3), (i // colunas) * (alt + 22), i / qps
        folha.paste(Image.fromarray(im), (x, y + 19))
        perto = [cor for lista, cor in ((cortes, (235, 70, 60)), (golpes, (255, 210, 70))) if any(t - 0.5 / qps < c <= t + 0.5 / qps for c in lista)]
        for j, cor in enumerate(perto):
            d.rectangle((x, y + 14 + 3 * j, x + larg, y + 16 + 3 * j), fill=cor)
        d.text((x + 3, y - 2), f'{t:.2f}', font=f, fill=(225, 225, 230))
    folha.save(destino, quality=86)
    return destino


def mapa_md(m):
    L = ['# Mapa', '', '| Tempo | Musica | Ideia | Clipe | Gesto no golpe | Ligacao |', '|---|---|---|---|---|---|']
    for p in m['planos']:
        partes = sorted({c['parte'] for c in m['meta']['compassos'] if p['t0'] - 0.1 <= c['t'] < p['t1'] - 0.1})
        L.append(f"| {p['t0']:.2f}-{p['t1']:.2f} | {', '.join(partes) or '-'} | {p['ideia']} | {Path(p['clipe']).name} | "
                 f"{'%.2f s (%s)' % (p['golpe_t'], p['gesto_tipo']) if p['golpe_t'] is not None else '-'} | {p.get('ligacao', '-')} |")
    return '\n'.join(L) + '\n'


def _visto_na_amostra(m, de, ate):
    """o que a pessoa aprova: a musica, os efeitos e os planos que aparecem no trecho. Mexer num plano de fora nao derruba o sim.
    Entra tudo que o mapa manda fazer, com cada arquivo pelo conteudo: chave nova no mapa ja conta, sem lista para esquecer."""
    soma = lambda arq: sha(arq) if Path(arq).is_file() else None                         # noqa: E731
    recado = ('ideia', 'motivo', 'ligacao', 'nota')                                      # o que e so anotacao de quem edita

    def tudo(d):
        return {k: soma(m['cam'](v)) if k in ('clipe', 'arquivo', 'palavras') else [tudo(c) for c in v] if k == 'camadas' else v
                for k, v in d.items() if k not in recado and not k.startswith('_')}
    planos = [[round(p['n0'] / FPS - de, 2), round(p['n1'] / FPS - de, 2), p['golpe_t'], tudo({k: p[k] for k in p['_do_mapa'] if k not in ('ate', 'golpe')})]
              for p in m['planos'] if p['t0'] < ate and p['t1'] > de]
    textos = [tudo(x) for x in m['textos'] if x['t0'] < ate and x['t1'] > de]
    return {'a musica': [soma(m['audio']), [tudo(r) for r in m['recursos']], m.get('musica_db')], 'o formato': [m.get('formato', '9:16'), m['duracao']],
            'os efeitos': [m.get(k) for k in ('efeitos', 'igualar_cor', 'fim_em_preto')], 'a voz': tudo(m['fala']) if m.get('fala') else None,
            'o som real': [tudo(e) for e in m.get('som_real', [])], 'os planos do trecho': planos, 'o texto na tela': textos}


def _ficha(m, de, ate):
    import json
    return json.loads(json.dumps(_visto_na_amostra(m, de, ate)))                          # como volta do arquivo


def problema(projeto):
    """por que o video inteiro ainda nao pode sair; None se a amostra aprovada vale"""
    projeto = Path(projeto)
    ficha, video = ler(projeto / 'saida' / 'amostra.json', padrao=None), projeto / 'saida' / 'amostra.mp4'
    if not ficha or not video.exists():
        return 'ainda nao ha amostra'
    if (ler(projeto / 'estado.json', padrao={}).get('aprovado') or {}).get('montagem') != ficha['video'] or sha(video) != ficha['video']:
        return 'a pessoa ainda nao aprovou a amostra'
    arq = projeto / 'montagem.json'
    return aprovacao.mudou(ficha['visto'], _ficha(planejar(preparar(ler(arq), projeto)), *ficha['trecho']))


def exigir(projeto, sem_amostra=False):
    if sem_amostra:
        diga('AVISO: montando sem amostra aprovada, a pedido (--sem-amostra).')
        return
    motivo = problema(projeto)
    if motivo:
        falhar(f'parei antes do video inteiro: {motivo}. Rode  nex.py montar <projeto> --amostra  , mostre a pessoa e  nex.py aprovar <projeto> amostra'
               '  (--sem-amostra so se ela pedir para pular).')


def aprovar(projeto, recusar=None):
    from . import projeto as pj
    projeto = Path(projeto)
    ficha = ler(projeto / 'saida' / 'amostra.json', padrao=None)
    if not ficha or not (projeto / 'saida' / 'amostra.mp4').exists():
        falhar('ainda nao ha amostra. Gere com  nex.py montar <projeto> --amostra  e mostre a pessoa antes de aprovar.')
    if recusar is not None:
        est = pj.registrar(projeto, f'amostra da montagem NAO aprovada: {recusar or "sem motivo anotado"}')
        est.setdefault('aprovado', {}).pop('montagem', None)
        gravar(projeto / 'estado.json', est)
        diga('amostra nao aprovada. Ajuste, gere outra e mostre de novo.')
        return
    est = pj.registrar(projeto, 'amostra da montagem aprovada pelo usuario')
    est.setdefault('aprovado', {})['montagem'] = ficha['video']
    gravar(projeto / 'estado.json', est)
    motivo = problema(projeto)
    if motivo:
        est['aprovado'].pop('montagem')
        gravar(projeto / 'estado.json', est)
        falhar(f'nao da para aprovar: {motivo}. Gere outra amostra, mostre a pessoa e aprove essa.')
    diga('amostra aprovada. O video inteiro pode ser montado:  nex.py montar <projeto>')


def montar(arq_mapa, saida, amostra=False, so_conferir=False, rascunho=False, trocar=False):
    precisa('ffmpeg', 'ffprobe')
    arq_mapa = Path(arq_mapa).resolve()
    saida, projeto = Path(saida).resolve(), arq_mapa.parent
    saida.mkdir(parents=True, exist_ok=True)
    m = planejar(preparar(ler(arq_mapa), projeto))
    escrever(saida / 'MAPA.md', mapa_md(m))
    for k, p in enumerate(m['planos'], 1):
        diga(f"plano {k}: {p['t0']:5.2f}-{p['t1']:5.2f}  gesto {p['gesto_s']:7.2f}s ({p['gesto_tipo']}, conf {p['gesto_conf']})"
             + (f"  golpe {p['golpe_t']:.2f}s  dist {p['dist_quadros']}q" if p['golpe_t'] is not None else ''))
        if p['inf']['foto'] and not p.get('camera'):
            diga(f'AVISO: plano {k}: foto sem "camera" so ganha um zoom lento, e isso e slide. Diga de que detalhe a que detalhe ela vai.')
    if so_conferir:
        return m
    nomes = ['rascunho.mp4', 'tira.jpg'] if rascunho else ['amostra.mp4'] if amostra else \
        ['com-musica.mp4', 'sem-musica.mp4', 'faixa-editada.wav', 'faixa-editada.mp3', 'golpes.jpg', 'tira.jpg']
    for nome in nomes:                                                       # antes de gastar render
        pode_gravar(projeto, saida / nome, trocar)
    tmp = Path(tempfile.mkdtemp(prefix='.montagem-', dir=saida))             # tudo se faz ao lado e so entao troca
    try:
        fazer = _rascunho if rascunho else _amostra if amostra else _inteiro
        fichas = fazer(m, tmp)
        for nome in nomes:
            if (tmp / nome).exists():
                if nome.endswith('.mp4'):
                    conferir_video(tmp / nome)
                publicar(projeto, tmp / nome, saida / nome, trocar)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for nome, conteudo in fichas.items():
        if nome == 'amostra.json':
            conteudo = {'video': sha(saida / 'amostra.mp4'), **conteudo}
        (escrever if nome.endswith('.md') else gravar)(saida / nome, conteudo)
    diga(f'pronto: {saida / nomes[0]}' + (f' e {saida / "tira.jpg"}' if rascunho else ''))
    return m


def _rascunho(m, tmp):
    """o filme inteiro, pequeno, para julgar a edicao"""
    mixar(m, tmp)
    renderizar_video(m, tmp / 'mudo.mp4', escala=1 / 3)
    juntar(tmp / 'mudo.mp4', tmp / 'com.wav', tmp / 'rascunho.mp4')
    tira(m, tmp / 'rascunho.mp4', tmp / 'tira.jpg')
    v = olhar_o_video(m, tmp / 'rascunho.mp4')
    x = musica.carregar(tmp / 'com.wav')
    v['som_db_por_meio_s'] = [round(musica.rms_db(x[i:i + musica.SR // 2])) for i in range(0, len(x) - 100, musica.SR // 2)]
    for c in v['cortes']:
        diga(f"corte {c['s']:5.2f}s ({c['da_batida_ms']:+d} ms da batida): olho {c['olho_sai']} -> {c['olho_entra']}, "
             f"ia para {c['ia_para']}, segue para {c['segue_para']}")
    diga(f"primeiro segundo: movimento {v['primeiro_segundo']}; (quase parado: abaixo de {QUASE_PARADO}); 1,5 s ou mais quase parado: {v['quase_parado_s'] or 'nenhum'}")
    diga('som (dB) a cada meio segundo: ' + ' '.join(str(d) for d in v['som_db_por_meio_s']))
    return {'rascunho.json': v}


def _amostra(m, tmp):
    """6 s com acabamento final, em volta da virada (ou do golpe principal, ou do comeco)"""
    v = m['meta'].get('virada')
    if v is None:
        v = next((p['golpe_t'] for p in m['planos'] if p.get('principal')), 3.0)
    de = max(0.0, min(v - 3.0, m['duracao'] - 6.0))
    ate = min(m['duracao'], de + 6.0)
    mixar(m, tmp)
    renderizar_video(m, tmp / 'mudo.mp4', de, ate)
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', tmp / 'mudo.mp4', '-ss', f'{round(de * FPS) / FPS:.4f}', '-t', f'{ate - de:.4f}',
           '-i', tmp / 'com.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
           '-shortest', tmp / 'amostra.mp4'])
    diga(f'amostra de {de:.2f} a {ate:.2f}s, momento principal em {v - de:.2f}s')
    return {'amostra.json': {'trecho': [de, ate], 'visto': _ficha(m, de, ate)}}


def _inteiro(m, tmp):
    numeros = mixar(m, tmp)
    renderizar_video(m, tmp / 'mudo.mp4')
    juntar(tmp / 'mudo.mp4', tmp / 'com.wav', tmp / 'com-musica.mp4')
    juntar(tmp / 'mudo.mp4', tmp / 'sem.wav', tmp / 'sem-musica.mp4')
    rel = conferir(m, tmp / 'com-musica.mp4', tmp)
    rel['em_movimento'] = olhar_o_video(m, tmp / 'com-musica.mp4')
    tira(m, tmp / 'com-musica.mp4', tmp / 'tira.jpg')
    rel['audio'] = {**numeros, 'com-musica.mp4': musica.medir(tmp / 'com-musica.mp4')}
    meta, seg = m['meta'], m['meta']['segmentos']
    rel['faixa_original'] = {'arquivo': meta['faixa'], 'trechos_s': seg, 'comecar_no_video_em_s': 0.0, 'comecar_na_faixa_original_em_s': seg[0][0]}
    entrega = '\n'.join([
        '# Saídas', '- `com-musica.mp4`: pronto para publicar.',
        f'- `sem-musica.mp4`: só os sons reais. Ponha a `faixa-editada.mp3` no segundo 0,000 do vídeo. '
        f'Usando a música original pelo aplicativo: comece a faixa em {seg[0][0]:.3f} s dela'
        + (' (há emenda: o aplicativo não reproduz o corte; use a editada).' if len(seg) > 1 else '.'),
        '- `faixa-editada.wav` e `.mp3`: a música editada sozinha.', '',
        'Conta comercial pode ter faixa silenciada pela plataforma. Nesse caso, publique a `sem-musica.mp4` e aplique a música pelo próprio aplicativo.']) + '\n'
    return {'entrega.json': rel, 'ENTREGA.md': entrega}


def registrar(sub):
    p = sub.add_parser('montar', help='monta o video no tempo da musica, a partir do montagem.json do projeto')
    p.add_argument('projeto')
    p.add_argument('--rascunho', action='store_true', help='o video inteiro em 360 de largura, com a tira de 8 quadros por segundo')
    p.add_argument('--amostra', action='store_true', help='so 6 s em volta da virada, com acabamento final, para a pessoa aprovar')
    p.add_argument('--so-conferir', action='store_true', help='acha os gestos e confere o mapa, sem render')
    p.add_argument('--sem-amostra', action='store_true', help='so se a pessoa pedir para pular a aprovacao')
    p.add_argument('--trocar', action='store_true', help='substitui um arquivo que a pessoa editou')


def executar(a):
    if a.cmd != 'montar':
        return None
    from . import projeto as pj
    projeto = Path(a.projeto)
    mapa = no_projeto(projeto, 'montagem.json')
    if not mapa.exists():
        falhar('falta o montagem.json no projeto (formato no comeco de motor/nexmotor/montagem.py; skill nex-musica).')
    if not (a.rascunho or a.amostra or a.so_conferir):
        exigir(projeto, a.sem_amostra)
    montar(mapa, no_projeto(projeto, 'saida', escrita=True), a.amostra, a.so_conferir, a.rascunho, a.trocar)
    if not (a.rascunho or a.amostra or a.so_conferir):
        pj.registrar(projeto, 'video montado no tempo da musica')
    return 0

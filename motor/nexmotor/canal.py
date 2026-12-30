"""Canal: aprende o estilo de um canal (varios videos), guarda como projeto local em canais/<nome>/
e confere cada video novo contra ele. So usa Pillow e ffmpeg; yt-dlp e faster-whisper sao opcionais.

    nex.py canal novo|estudar|ver|conferir     (ligacao: registrar(sub) e executar(a))

estilo.json segue o contrato 8 do video longo: temas com funcao, tipografia, grade, profundidade,
texturas, camera, movimento, ritmo, legendas, som, pessoa, estados.
"""
import base64
import colorsys
import copy
import datetime
import html
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from .util import FONTES, RAIZ, diga, do_motor, duracao, falhar, gravar, ler, norm, precisa, rodar, slug, soma, trocando

FPS_MED, QW, QH = 15, 96, 54
JUNTA = 0.3                       # deteccoes mais proximas que isto contam como uma so
SECOES_AI = ('Quem fala', 'Com quem', 'Promessa', 'Tom', 'O que torna reconhecível')
SECAO_MUDA, SECAO_INTEIRO = 'Muda de um vídeo para o outro', 'O que mudou ao ver o canal inteiro'
ROTULOS = {'explicacao': 'explicação', 'capitulo': 'capítulo', 'comparacao': 'comparação', 'numero': 'número', 'atencao': 'atenção',
           'demonstracao': 'demonstração', 'climax': 'clímax', 'proximo': 'próximo', 'titulo': 'título', 'cartoes': 'cartões', 'video': 'vídeo',
           'camera': 'câmera', 'cartao': 'cartão'}
DONO = 'a marca, a voz e o rosto são os do dono do canal; logos, telas e materiais públicos do assunto são usados normalmente'
FUNCOES = {'explica': 'explicação', 'capitulo': 'capítulo e abertura', 'clima': 'clima: tensão, demonstração, respiro',
           'atencao': 'atenção ou custo', 'falha': 'falha, erro, o que deu errado'}
CABECALHO_VIDEOS = '| data | vídeo | cenas usadas | abertura | assunto | resultado |\n|---|---|---|---|---|---|\n'
EFEITOS = ['pop', 'clique', 'swish', 'whoosh', 'papel', 'tecla']


# ------------------------------------------------------------------ pastas
def raiz_canais():
    return Path(os.environ.get('NEX_CANAIS') or Path.cwd() / 'canais')


def _canais():
    r = raiz_canais()
    return sorted(p for p in r.glob('*') if (p / 'canal.json').exists()) if r.exists() else []


def localizar(nome, perto=None):
    """pasta do canal pelo nome ou caminho, ou None. perto = pasta de um projeto: vale tambem canais/ ao lado de nex-videos/"""
    raizes = [raiz_canais()] + ([Path(perto).parent.parent / 'canais'] if perto else [])
    for p in [Path(nome)] + [r / n for r in raizes for n in (nome, slug(nome))]:
        if (p / 'canal.json').exists():
            return p
    return None


def achar(nome):
    p = localizar(nome)
    if p:
        return p
    ex = [p.name for p in _canais()]
    falhar(f'não achei o canal "{nome}". ' + (f'Existem: {", ".join(ex)}' if ex else 'Crie com  nex.py canal novo <nome>'))


def estilos_prontos():
    """estilos que servem ao curto e ao longo: pecas, letras e numeros medidos (formatos/sob-medida/<nome>/tokens.json)"""
    return {p.parent.name: p.parent for p in sorted((RAIZ / 'formatos' / 'sob-medida').glob('*/tokens.json'))}


def _trazer(de, para, longo):
    """copia uma peca do canal para o video. O que a pessoa mudou neste video fica como ela deixou"""
    if de.is_dir():
        for f in sorted(de.iterdir()):
            _trazer(f, para / f.name, longo)
    elif para.exists() and not do_motor(longo, para) and soma(para) != soma(de):
        diga(f'  {para.relative_to(longo)} foi mudado neste video: mantive. Para usar o do canal, apague esse arquivo e rode de novo.')
    else:
        with trocando(longo, para, trocar=True) as tmp:
            shutil.copyfile(de, tmp)


def levar(pasta, longo):
    """o que um video novo usa do canal: estilo.json e marca/, e em voz alta o que ja esta decidido"""
    longo = Path(longo)
    if (pasta / 'estilo.json').is_file():
        shutil.copy(pasta / 'estilo.json', longo / 'estilo.json')         # quem chama ja conferiu que a pessoa nao mexeu nele
        pronto = estilos_prontos().get(ler(pasta / 'estilo.json').get('visual'))
        if pronto:                                          # as pecas do estilo; o exemplo dele nao vai
            for f in ('pecas.js', 'pecas.css', 'fonts', 'img'):
                if (pronto / 'web' / f).exists():
                    _trazer(pronto / 'web' / f, longo / 'web' / f, longo)
            diga(f'pecas do estilo {pronto.name} em {longo / "web"}. Leia antes de escrever as cenas: {pronto / "FORMATO.md"}')
    if (pasta / 'marca').is_dir():
        _trazer(pasta / 'marca', longo / 'midia' / 'marca', longo)
    c = ler(pasta / 'canal.json')
    if c.get('aprovado'):
        diga(f'canal "{c["nome"]}" aprovado em {c["aprovado"]}: o que ele define nao se pergunta de novo.')
        for k, v in (c.get('decisoes') or {}).items():
            diga(f'  ja decidido, {k}: {v}')
    else:
        diga(f'AVISO: o canal "{c["nome"]}" ainda nao foi aprovado. Mostre a folha de estilo ({pasta / "folha-de-estilo.html"}) e, com o sim, '
             f'rode  nex.py canal ver "{c["nome"]}" --aprovar')


def aprovado(pasta):
    """data em que a pessoa aprovou o estilo do canal, ou None"""
    return ler(pasta / 'canal.json').get('aprovado')


def registrar_sim(pasta, como='folha de estilo'):
    c = ler(pasta / 'canal.json')
    c.update(aprovado=hoje(), aprovado_por=como)
    gravar(pasta / 'canal.json', c)
    return c


def hoje():
    return datetime.date.today().isoformat()


def mmss(t):
    return f'{int(t // 60)}:{int(t % 60):02d}'


def _t(s):
    if isinstance(s, (int, float)):
        return float(s)
    out = 0.0
    for parte in str(s).split(':'):
        out = out * 60 + float(parte)
    return out


# ------------------------------------------------------------------ cor
def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexa(c):
    return '#%02X%02X%02X' % tuple(max(0, min(255, round(v))) for v in c)


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(rgb(a), rgb(b))) ** 0.5


def hsv(h):
    return colorsys.rgb_to_hsv(*[v / 255 for v in rgb(h)])


def lum(h):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def clarear(h, q):
    return hexa([v + (255 - v) * q for v in rgb(h)])


def escurecer(h, q):
    return hexa([v * (1 - q) for v in rgb(h)])


def sobre(h):
    return '#FFFFFF' if contraste('#FFFFFF', h) >= contraste('#15161A', h) else '#15161A'


def agrupar(cores, perto=55):
    """[(hex, peso)] -> junta cores parecidas, da mais pesada para a menos"""
    grupos = []
    for h, p in sorted(cores, key=lambda x: -x[1]):
        for g in grupos:
            if dist(g[0], h) < perto:
                g[1] += p
                break
        else:
            grupos.append([h, p])
    return [(h, p) for h, p in sorted(grupos, key=lambda g: -g[1])]


# ------------------------------------------------------------------ medir um video
def _fundo_do_quadro(im):
    """cor do fundo pela moldura (topo, lateral esquerda, canto direito). Devolve (hex, firmeza)."""
    w, h = im.size
    px = []
    for caixa in ((0, 0, w, 5), (0, 5, 6, h - 14), (w - 6, 0, w, h // 3)):
        px += list(im.crop(caixa).getdata())
    baldes = {}
    for p in px:
        baldes.setdefault((p[0] >> 5, p[1] >> 5, p[2] >> 5), []).append(p)
    maior = max(baldes.values(), key=len)
    ref = [sum(c[i] for c in maior) / len(maior) for i in range(3)]
    perto = sum(1 for p in px if sum((p[i] - ref[i]) ** 2 for i in range(3)) < 45 ** 2)
    return hexa(ref), perto / len(px)


def _vivas(im):
    """pixels saturados do quadro, em baldes: {hex: quantos}"""
    out = {}
    for n, (r, g, b) in im.getcolors(QW * QH) or []:
        mx, mn = max(r, g, b), min(r, g, b)
        if mx > 110 and (mx - mn) / mx > 0.6:
            s = out.setdefault((r >> 5, g >> 5, b >> 5), [0, 0, 0, 0])
            s[0] += n; s[1] += r * n; s[2] += g * n; s[3] += b * n
    return {hexa((s[1] / s[0], s[2] / s[0], s[3] / s[0])): s[0] for s in out.values()}


def _dif(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


def _parte_mudada(a, b):
    """fracao da tela (blocos) que mudou de verdade entre dois quadros"""
    d = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 22 else 0)
    return ImageStat.Stat(d).mean[0] / 255


def _cortes(difs, partes):
    """corte: mais da metade da tela troca em ate 0,2 s (inclui o corte com desfoque de 2 ou 3 quadros)"""
    n, out = len(difs), []
    for i in range(1, n - 1):
        x = difs[i]
        if x < 7 or x < max(difs[max(0, i - 3):i + 4]):
            continue
        limite, a, b = max(2.5, 0.2 * x), i, i
        while a > 0 and difs[a - 1] > limite:
            a -= 1
        while b < n - 1 and difs[b + 1] > limite:
            b += 1
        if b - a <= 2 and sum(difs[a:b + 1]) > 14 and max(partes[i:i + FPS_MED // 2]) > 0.5:
            out.append(i / FPS_MED)
    return _juntar_tempos(t for t in out if t > 0.5)


def _juntar_tempos(ts):
    out = []
    for t in sorted(ts):
        if not out or t - out[-1] >= JUNTA:
            out.append(round(t, 2))
    return out


def _passada(arquivo, pasta, passo, tem_som, por_quadro):
    """uma unica decodificacao: quadros pequenos (por cano), quadros da folha, volume e pausas da voz"""
    cmd = ['ffmpeg', '-v', 'info', '-nostats', '-hide_banner', '-y', '-i', str(arquivo), '-filter_complex',
           f'[0:v]split=2[a][c];[a]fps={FPS_MED},scale={QW}:{QH}:flags=area,format=rgb24[q];'
           f'[c]fps=1/{passo:.3f},scale=384:216:force_original_aspect_ratio=decrease,pad=384:216:-1:-1[f]',
           '-map', '[q]', '-f', 'rawvideo', 'pipe:1', '-map', '[f]', '-q:v', '4', str(pasta / 'f_%04d.jpg')]
    if tem_som:
        cmd += ['-map', '0:a:0', '-af', 'ebur128=framelog=quiet,silencedetect=n=-35dB:d=0.6', '-f', 'null', '-']
    tam = QW * QH * 3
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log)
        while True:
            b = p.stdout.read(tam)
            if len(b) < tam:
                break
            por_quadro(Image.frombytes('RGB', (QW, QH), b))
        p.wait()
        log.seek(0)
        texto = log.read().decode(errors='replace')
    if p.returncode != 0:
        falhar(f'o ffmpeg não conseguiu ler {arquivo}:\n{texto[-800:]}')
    return texto


def medir(arquivo, pasta, folhas=True):
    """mede um video. Separa corte, troca de composicao, movimento interno e pausa."""
    precisa('ffmpeg', 'ffprobe')
    arquivo, pasta = Path(arquivo), Path(pasta)
    if not arquivo.exists():
        falhar(f'não achei o vídeo: {arquivo}')
    pasta.mkdir(parents=True, exist_ok=True)
    tipos = rodar(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', arquivo]).stdout.decode()
    if 'video' not in tipos:
        falhar(f'{arquivo.name} não tem imagem')
    dur = duracao(arquivo)
    passo = max(2.0, round(dur / 108 * 2) / 2)
    for v in pasta.glob('f_*.jpg'):
        v.unlink()

    meio = FPS_MED // 2
    janela, difs, curtas, partes, fundos, vivas = [], [], [], [], [], {}

    def quadro(im):
        i = len(difs)
        if janela:
            difs.append(_dif(im, janela[-1]))                      # passo a passo: cortes
            curtas.append(_dif(im, janela[-min(3, len(janela))]))  # 0,2 s: alguma coisa se mexe?
            partes.append(_parte_mudada(im, janela[-min(meio, len(janela))]))  # 0,5 s: quanto da tela trocou
        else:
            difs.append(0.0); curtas.append(0.0); partes.append(0.0)
        janela.append(im)
        if len(janela) > meio:
            janela.pop(0)
        if i % FPS_MED == 0:
            h, firme = _fundo_do_quadro(im)
            v = _vivas(im)
            fundos.append((h if firme > 0.55 else None, v))
            for k, q in v.items():
                vivas[k] = vivas.get(k, 0) + q

    log = _passada(arquivo, pasta, passo, 'audio' in tipos, quadro)
    n = len(difs)

    cortes = _cortes(difs, partes)
    # troca de composicao: mais de um quarto da tela muda em meio segundo, sem ser corte seco
    trocas, ativo = [], False
    for i, x in enumerate(partes):
        if not ativo and x > 0.25:
            ativo = True
            trocas.append(max(0.0, (i - meio / 2) / FPS_MED))
        elif ativo and x < 0.12:
            ativo = False
    trocas = [t for t in _juntar_tempos(trocas) if all(abs(t - c) > 0.45 for c in cortes)]
    eventos = _juntar_tempos(cortes + trocas)
    # pausa: nada se mexe por 1 s ou mais. movimento interno: algo se mexe sem trocar a composicao
    pausas, ini = [], None
    for i, x in enumerate(curtas + [99]):
        if x < 0.35:
            ini = i if ini is None else ini
        elif ini is not None:
            if (i - ini) / FPS_MED >= 1:
                pausas.append([round(ini / FPS_MED, 1), round((i - ini) / FPS_MED, 1)])
            ini = None
    perto = set()
    for t in eventos:
        perto.update(range(int((t - 0.3) * FPS_MED), int((t + 0.6) * FPS_MED)))
    interno = sum(1 for i, x in enumerate(curtas) if x >= 0.35 and i not in perto)

    lufs = re.findall(r'\bI:\s+(-?[\d.]+) LUFS', log)
    lra = re.findall(r'\bLRA:\s+(-?[\d.]+) LU\b', log)
    silencios = [float(x) for x in re.findall(r'silence_duration: ([\d.]+)', log)]

    nf = max(len(fundos), 1)
    soma = {}
    for h, _ in fundos:
        if h:
            soma[h] = soma.get(h, 0) + 1
    lista = []
    for h, p in agrupar(list(soma.items()), 55):
        onde = [i for i, (f, _) in enumerate(fundos) if f and dist(f, h) < 55]
        seguidos = max((b - a for a, b in _faixas(onde, 1)), default=0)
        if p / nf >= 0.015 or seguidos >= 3:
            lista.append({'cor': h, 'parte': round(p / nf, 3), 'vistos': [mmss(a) for a, b in _faixas(onde, 2)][:5]})
    total = QW * QH * nf
    acentos = [{'cor': h, 'parte': round(p / total, 4)} for h, p in agrupar(list(vivas.items()), 90)[:6] if p / total >= 0.002]

    med = {'arquivo': str(arquivo.resolve()), 'duracao': round(dur, 1),
           'mudanca_a_cada_s': round(dur / max(len(eventos), 1), 2),
           'cortes': len(cortes), 'cortes_por_min': round(len(cortes) / dur * 60, 1),
           'trocas_sem_corte': len(trocas), 'trocas_por_min': round(len(trocas) / dur * 60, 1),
           'movimento_interno_pct': round(100 * interno / max(n, 1)),
           'pausas_visuais': len(pausas), 'pausa_visual_pct': round(100 * sum(d for _, d in pausas) / dur),
           'parado_max_s': max((d for _, d in pausas), default=0.0), 'paradas': pausas,
           'eventos': eventos, 'tempos_de_corte': cortes,
           'lufs': float(lufs[-1]) if lufs else None, 'variacao_lu': float(lra[-1]) if lra else None,
           'silencios_por_min': round(len(silencios) / dur * 60, 1), 'silencio_max_s': round(max(silencios, default=0), 1),
           'fundos': lista, 'sem_fundo_liso_pct': round(100 * sum(1 for f, _ in fundos if not f) / nf),
           'acentos': acentos, 'passo_folha': passo}
    med['_fundos_por_segundo'] = fundos
    if folhas:
        med['folhas'] = _folhas(arquivo, pasta, passo, dur)
    for v in pasta.glob('f_*.jpg'):
        v.unlink()
    return med


def _montar(quadros, tempos, saida, colunas=6):
    w, h = quadros[0].size
    linhas = -(-len(quadros) // colunas)
    tela = Image.new('RGB', (colunas * (w + 4), linhas * (h + 4)), '#C0182B')
    d = ImageDraw.Draw(tela)
    fonte = FONTES / 'Poppins-Medium.ttf'
    f = ImageFont.truetype(str(fonte), 16) if fonte.exists() else ImageFont.load_default()
    for i, (im, t) in enumerate(zip(quadros, tempos)):
        x, y = (i % colunas) * (w + 4), (i // colunas) * (h + 4)
        tela.paste(im, (x, y))
        d.rectangle((x, y, x + 54, y + 22), fill='black')
        d.text((x + 5, y + 1), mmss(t), fill='#FFE14D', font=f)
    tela.save(saida, quality=82)
    return str(saida)


def _folhas(arquivo, pasta, passo, dur):
    for v in list(pasta.glob('folha-*.jpg')) + list(pasta.glob('abertura.jpg')):
        v.unlink()
    arqs = sorted(pasta.glob('f_*.jpg'))
    saidas = []
    for k in range(0, len(arqs), 36):
        grupo = arqs[k:k + 36]
        saidas.append(_montar([Image.open(a).convert('RGB') for a in grupo], [(k + i) * passo for i in range(len(grupo))],
                              pasta / f'folha-{k // 36 + 1}.jpg'))
    with tempfile.TemporaryDirectory() as tmp:
        rodar(['ffmpeg', '-v', 'error', '-y', '-t', f'{min(30, dur):.2f}', '-i', arquivo, '-an', '-vf',
               'fps=1/1.25,scale=384:216:force_original_aspect_ratio=decrease,pad=384:216:-1:-1', '-q:v', '4', f'{tmp}/a_%03d.jpg'])
        ab = sorted(Path(tmp).glob('a_*.jpg'))[:24]
        if ab:
            saidas.append(_montar([Image.open(a).convert('RGB') for a in ab], [i * 1.25 for i in range(len(ab))], pasta / 'abertura.jpg'))
    return saidas


# ------------------------------------------------------------------ fala
def _palavras_json3(arq):
    d = json.loads(Path(arq).read_text(encoding='utf-8'))
    out = []
    for e in d.get('events', []):
        t0 = e.get('tStartMs', 0) / 1000
        for s in e.get('segs') or []:
            for k, p in enumerate(s.get('utf8', '').split()):
                out.append({'p': p, 'i': t0 + s.get('tOffsetMs', 0) / 1000 + k * 0.25})
    return out


def _whisper(arquivo, dur):
    """sem legenda pronta: ouve 3 trechos (abertura, meio, fim) para caber no tempo. Falhou: segue sem fala."""
    try:
        import numpy as np
        from faster_whisper import WhisperModel
        modelo = WhisperModel(os.environ.get('NEX_WHISPER', 'base'), compute_type='int8')
        trechos = [(0, min(dur, 60))]
        if dur > 150:
            trechos += [(dur / 2 - 30, 60), (dur - 40, 40)]
        palavras, ouvidos = [], []
        for ini, d in trechos:
            r = rodar(['ffmpeg', '-v', 'error', '-ss', f'{ini:.2f}', '-t', f'{d:.2f}', '-i', arquivo, '-vn', '-ac', '1',
                       '-ar', '16000', '-f', 'f32le', 'pipe:1'], verificar=False)
            if r.returncode != 0 or len(r.stdout) < 32000:
                continue
            segs, _ = modelo.transcribe(np.frombuffer(r.stdout, np.float32), word_timestamps=True)
            palavras += [{'p': w.word.strip(), 'i': ini + w.start} for s in segs for w in (s.words or [])]
            ouvidos.append((ini, d))
        return palavras, ouvidos
    except Exception as e:
        diga(f'AVISO: sem transcrição ({type(e).__name__}: {str(e)[:120]}). O resto foi medido.')
        return [], []


def fala(video, pasta, dur, legenda=None, ouvir=True):
    """grava falas.txt e devolve {palavras_por_min, abertura, ctas, fonte_fala}"""
    palavras, fonte, ouvidos = [], None, []
    if legenda:
        palavras, fonte = _palavras_json3(legenda), 'legenda do video'
    if not palavras and ouvir:
        palavras, ouvidos = _whisper(video, dur)
        fonte = 'transcricao de 3 trechos' if palavras else None
    if not palavras:
        return {'palavras_por_min': None, 'abertura': '', 'ctas': [], 'fonte_fala': None}
    total = sum(d for _, d in ouvidos) if ouvidos else dur
    linhas, ult = [], -99
    for w in palavras:
        if w['i'] - ult > 15:
            linhas.append(f'\n[{mmss(w["i"])}]'); ult = w['i']
        linhas.append(w['p'])
    (Path(pasta) / 'falas.txt').write_text(' '.join(linhas).strip() + '\n', encoding='utf-8')
    padrao = re.compile(r'description|descri[cç]|subscri|inscrev|comment|coment|\blink|\blike')
    ctas, ult = [], -99
    for i, w in enumerate(palavras):
        if padrao.search(w['p'].lower()) and w['i'] - ult > 20:
            ult = w['i']
            ctas.append([round(w['i']), ' '.join(p['p'] for p in palavras[max(0, i - 8):i + 8])])
    return {'palavras_por_min': round(len(palavras) / total * 60), 'fonte_fala': fonte,
            'abertura': ' '.join(w['p'] for w in palavras if w['i'] < 30), 'ctas': ctas[:8]}


# ------------------------------------------------------------------ baixar (yt-dlp)
def ytdlp():
    cand = os.environ.get('NEX_YTDLP') or shutil.which('yt-dlp')
    if cand:
        return [cand]
    if subprocess.run([sys.executable, '-I', '-c', 'import yt_dlp'], capture_output=True).returncode == 0:
        return [sys.executable, '-I', '-m', 'yt_dlp']
    falhar('para usar link preciso do yt-dlp (gratuito). Instale com  python3 -m pip install yt-dlp  '
           '(ou brew install yt-dlp), ou baixe os vídeos você mesmo e me mande os arquivos.')


def eh_link(s):
    return s.startswith(('http://', 'https://'))


def eh_canal(url):
    return bool(re.search(r'youtube\.com/(@|channel/|c/|user/)', url)) and 'watch?' not in url


def escolher(url, maximo=5):
    """lista o canal e escolhe os videos: os mais recentes (estilo atual) + os que mais renderam"""
    base = url.split('?')[0].rstrip('/')
    base = re.sub(r'/(videos|featured|shorts|streams|playlists|about)$', '', base) + '/videos'
    r = subprocess.run(ytdlp() + ['-J', '--flat-playlist', '--playlist-end', '40', '--extractor-args',
                                  'youtubetab:approximate_date', '--', base], capture_output=True)
    if r.returncode != 0:
        falhar('não consegui listar o canal: ' + r.stderr.decode(errors='replace')[-300:] +
               '\nMande os links de 3 a 5 vídeos ou os arquivos.')
    todos = [e for e in json.loads(r.stdout).get('entries', []) if e.get('id') and e.get('view_count') is not None]
    if not todos:
        falhar('o canal não mostrou vídeos públicos. Mande os links dos vídeos ou os arquivos.')
    longos = [e for e in todos if (e.get('duration') or 0) >= 240]
    base_v = longos if len(longos) >= 3 else todos
    mediana = statistics.median(e['view_count'] for e in base_v) or 1
    maximo = max(3, min(6, maximo))
    recentes = base_v[:maximo - 2] if maximo > 3 else base_v[:2]
    escolhidos = [(e, 'recente: mostra o estilo de agora') for e in recentes]
    for e in sorted((e for e in base_v if e not in recentes), key=lambda e: -e['view_count']):
        if len(escolhidos) >= maximo or (len(escolhidos) >= 3 and e['view_count'] < mediana * 1.2):
            break
        escolhidos.append((e, 'entre os que mais renderam'))
    out = []
    for e, motivo in escolhidos:
        views = f'{e["view_count"]:,}'.replace(',', '.')
        out.append({'id': e['id'], 'url': f'https://www.youtube.com/watch?v={e["id"]}', 'titulo': e.get('title', ''),
                    'duracao': e.get('duration'), 'views': e['view_count'],
                    'motivo': f'{motivo}; {views} views, {e["view_count"] / mediana:.1f}x a mediana dos últimos {len(base_v)}'})
    return out


def _ficha(info):
    ficha = {k: info.get(k) for k in ('id', 'title', 'channel', 'duration', 'view_count', 'upload_date', 'channel_follower_count')}
    ficha['capitulos'] = [[c.get('start_time'), c.get('end_time'), c.get('title')] for c in info.get('chapters') or []]
    return ficha


def baixar(url, destino):
    """baixa video (ate 720p), ficha e legenda em uma pasta so dele"""
    r = subprocess.run(ytdlp() + ['-J', '--no-playlist', '--', url], capture_output=True)
    if r.returncode != 0:
        falhar(f'não consegui abrir {url}: {r.stderr.decode(errors="replace")[-300:]}\nMande o arquivo do vídeo.')
    info = json.loads(r.stdout)
    pasta = destino / slug(info.get('title') or info['id'])
    pasta.mkdir(parents=True, exist_ok=True)
    lingua = (info.get('language') or 'pt').split('-')[0]
    if not (pasta / 'video.mp4').exists():
        subprocess.run(ytdlp() + ['--no-playlist', '-f', 'bv*[height<=720]+ba/b[height<=720]/b', '--merge-output-format', 'mp4',
                                  '-o', str(pasta / 'video.%(ext)s'), '--write-subs', '--write-auto-subs', '--sub-format', 'json3',
                                  '--sub-langs', f'{lingua}-orig,{lingua},{lingua}-BR,{lingua}-US', '--ignore-errors', '--', url],
                       capture_output=True)
    video = next((p for p in pasta.glob('video.*') if p.suffix in ('.mp4', '.mkv', '.webm')), None)
    if not video:
        falhar(f'o download de {url} falhou. Mande o arquivo do vídeo.')
    gravar(pasta / 'ficha.json', dict(_ficha(info), url=url))
    return video, pasta


def _local(arquivo, destino):
    """arquivo do usuario: aproveita .info.json que esteja do lado"""
    a = Path(arquivo).expanduser()
    if not a.exists():
        falhar(f'não achei o arquivo: {a}')
    info = a.with_suffix('.info.json')
    ficha = _ficha(ler(info)) if info.exists() else {}
    pasta = destino / slug(ficha.get('title') or a.stem)
    pasta.mkdir(parents=True, exist_ok=True)
    gravar(pasta / 'ficha.json', ficha)
    return a, pasta


# ------------------------------------------------------------------ juntar os videos
NUMEROS = [('mudanca_a_cada_s', 'corte ou troca de composição a cada (s)'), ('cortes_por_min', 'cortes secos por minuto'),
           ('trocas_por_min', 'trocas sem corte por minuto'), ('movimento_interno_pct', 'tempo com movimento dentro da composição (%)'),
           ('pausa_visual_pct', 'tempo em pausa (%)'), ('parado_max_s', 'maior pausa (s)'), ('lufs', 'volume (LUFS)'),
           ('variacao_lu', 'variação de volume (LU)'), ('palavras_por_min', 'palavras por minuto'), ('duracao', 'duração (s)')]


def num(v):
    return f'{v:g}'.replace('.', ',') if isinstance(v, float) else str(v)


def frequencia(por_min):
    """um hábito medido vira frequência, não proibição"""
    nome = 'quase nunca' if por_min < 0.15 else 'raro' if por_min < 1.5 else 'às vezes' if por_min < 5 else 'frequente'
    return f'{nome}: {num(round(float(por_min), 1))} por minuto'


def variacao(videos):
    """frases sobre o que muda de um vídeo para o outro, para o canal não engessar"""
    if len(videos) < 2:
        return []
    out = []
    for k, rotulo, fator, casas in (('cortes_por_min', 'cortes secos por minuto', 1, 1), ('mudanca_a_cada_s', 'segundos entre trocas de tela', 1, 1),
                                    ('parado_max_s', 'pausa mais longa (s)', 1, 1), ('movimento_interno_pct', 'movimento dentro da composição (%)', 1, 0),
                                    ('palavras_por_min', 'palavras por minuto', 1, 0), ('duracao', 'duração (min)', 1 / 60, 1)):
        vals = [v[k] * fator for v in videos if v.get(k) is not None]
        if len(vals) > 1 and max(vals) - min(vals) > 0.15 * (statistics.median(vals) or 1):
            faixa = [num(round(x, casas) if casas else round(x)) for x in (min(vals), max(vals))]
            out.append(f'{rotulo}: de {faixa[0]} a {faixa[1]}')
    return out


def juntar(videos):
    """o que e do canal (sistema), o que varia e o que e de um video so"""
    n = len(videos)
    nums = {}
    for k, nome in NUMEROS:
        vals = [v[k] for v in videos if v.get(k) is not None]
        if not vals:
            continue
        med = statistics.median(vals)
        abre = (max(vals) - min(vals)) / (abs(med) or 1)
        limite = 0.1 if k == 'lufs' else 0.35
        classe = 'suposicao' if len(vals) < 2 else 'sistema' if abre <= limite or (k == 'cortes_por_min' and max(vals) < 2) else 'varia'
        nums[k] = {'nome': nome, 'mediana': round(med, 2), 'min': min(vals), 'max': max(vals), 'classe': classe}
    fundos = []
    for h, _ in agrupar([(f['cor'], f['parte'] + 0.001) for v in videos for f in v['fundos']], 55):
        iguais = [[f for f in v['fundos'] if dist(f['cor'], h) < 55] for v in videos]
        em = sum(1 for x in iguais if x)
        classe = 'suposicao' if n < 2 else 'sistema' if em == n else 'varia' if em > n / 2 else 'de um video so'
        fundos.append({'cor': h, 'parte': round(sum(f['parte'] for x in iguais for f in x) / n, 3), 'em': em, 'classe': classe,
                       'vistos': next((x[0]['vistos'] for x in iguais if x), [])})
    fundos.sort(key=lambda f: -f['parte'])
    ac = agrupar([(a['cor'], a['parte']) for v in videos for a in v['acentos']], 90)
    return {'videos': n, 'suposicao': n < 2, 'numeros': nums, 'fundos': fundos, 'muda': variacao(videos),
            'acentos': [{'cor': h, 'parte': round(p / n, 4)} for h, p in ac[:6]]}


# ------------------------------------------------------------------ temas
def _tipo_de_cor(h):
    mat, sat, val = hsv(h)
    if val < 0.16:
        return 'preto'
    if sat > 0.5 and (mat < 0.025 or mat > 0.93):
        return 'vermelho'
    if sat > 0.55 and mat < 0.16:
        return 'laranja'
    if lum(h) > 0.55 and sat < 0.25:
        return 'creme' if 0.05 < mat < 0.2 and sat > 0.02 else 'claro'
    if sat > 0.45:
        return 'verde' if mat < 0.45 else 'ciano' if mat < 0.55 else 'azul' if mat < 0.72 else 'roxo'
    return 'escuro' if lum(h) < 0.12 else 'cinza'


def _tema(fundo, funcao, acentos, proposto=False, vistos=()):
    escuro = lum(fundo) < 0.25
    texto = sobre(fundo)
    destaque = next((c for c in acentos if contraste(c, fundo) >= 3 and dist(c, fundo) > 100), None) or \
        (clarear(fundo, 0.75) if escuro and hsv(fundo)[1] > 0.4 else '#FFD23F' if escuro else '#1F5BD8')
    cartao = '#FFFFFF' if not escuro or hsv(fundo)[1] > 0.45 else clarear(fundo, 0.09)
    t = {'funcao': funcao, 'fundo': fundo, 'texto': texto, 'destaque': destaque, 'cartao': cartao,
         'sombra': '0 22px 60px rgba(0,0,0,0.42)' if escuro else '0 18px 48px rgba(30,42,78,0.16)'}
    if proposto:
        t['proposto'] = True
    if vistos:
        t['vistos'] = list(vistos)
    return t


def temas_de(est):
    """um tema por fundo que aparece, com funcao. O que o video nao mostrou entra como proposto."""
    fundos = [f for f in est.get('fundos', []) if f['classe'] != 'de um video so' or f['parte'] >= 0.03]
    acentos = [a['cor'] for a in est.get('acentos', [])]
    usados, temas = [], {}

    def por(funcao, filtro, padrao=None):
        f = next((f for f in fundos if f not in usados and filtro(_tipo_de_cor(f['cor']), f)), None)
        if f:
            usados.append(f)
            nome = _tipo_de_cor(f['cor'])
            temas[nome if nome not in temas else nome + '-2'] = _tema(f['cor'], funcao, acentos, vistos=f.get('vistos', ()))
        elif padrao:
            temas[funcao] = _tema(padrao, funcao, acentos, proposto=True)

    claros = ('claro', 'creme', 'cinza')
    por('explica', lambda k, f: k in claros)
    if not temas:
        por('explica', lambda k, f: True, '#F5F2EA')
    destaque = next((c for c in acentos if hsv(c)[1] > 0.5), '#1F5BD8')
    por('capitulo', lambda k, f: k in ('azul', 'ciano', 'roxo', 'verde') and f['parte'] >= 0.01, escurecer(destaque, 0.15))
    por('clima', lambda k, f: k in ('preto', 'escuro'), '#0E0F13')
    por('atencao', lambda k, f: k == 'laranja', '#E8641A')
    por('falha', lambda k, f: k == 'vermelho')
    if not any(t['funcao'] == 'falha' for t in temas.values()):   # quase sempre a falha e um vermelho sobre o fundo de explicar
        base = next(t for t in temas.values() if t['funcao'] == 'explica')
        temas['falha'] = dict(_tema(base['fundo'], 'falha', acentos, proposto=True), destaque='#D2372A' if lum(base['fundo']) > 0.3 else '#FF6B5E')
    for f in list(fundos):
        if f not in usados and f['parte'] >= 0.06 and len(temas) < 7:
            k = _tipo_de_cor(f['cor'])
            por('clima' if k in ('preto', 'escuro') else 'explica' if k in claros else 'capitulo', lambda a, b: b is f)
    return temas


def temas_da_marca(ref, principal, secundaria=None):
    """mesmas funcoes e claridade da referencia, com as cores do usuario. Falha e clima preto ficam."""
    temas = copy.deepcopy(ref)
    forte = principal
    while contraste(forte, '#FFFFFF') < 4.5 and lum(forte) > 0.02:
        forte = escurecer(forte, 0.08)
    for t in temas.values():
        escuro = lum(t['fundo']) < 0.25
        if t['funcao'] == 'capitulo':
            t['fundo'] = forte
        elif t['funcao'] == 'explica':
            t['fundo'] = escurecer(principal, 0.88) if escuro else clarear(principal, 0.95)
        elif t['funcao'] == 'atencao' and secundaria:
            t['fundo'] = secundaria
        if t['funcao'] == 'falha':                                  # o vermelho fica; o fundo acompanha o de explicar
            base = next((x for x in ref.values() if x['funcao'] == 'explica'), None)
            if base and t['fundo'] == base['fundo']:
                t['fundo'] = escurecer(principal, 0.88) if escuro else clarear(principal, 0.95)
            continue
        t['texto'] = sobre(t['fundo'])
        d = principal
        for _ in range(24):
            if contraste(d, t['fundo']) >= 3:
                break
            d = clarear(d, 0.1) if lum(t['fundo']) < 0.25 else escurecer(d, 0.08)
        t['destaque'] = d
        if t['funcao'] in ('explica', 'capitulo'):
            t['cartao'] = '#FFFFFF' if t['funcao'] == 'capitulo' or lum(t['fundo']) > 0.25 else clarear(t['fundo'], 0.09)
    return temas


def estilo_base(temas, est=None):
    n = (est or {}).get('numeros', {})

    def m(k, padrao):
        return n[k]['mediana'] if k in n else padrao
    cortes, mud = m('cortes_por_min', 3), m('mudanca_a_cada_s', 3.0)
    quase_sem_corte = cortes < 4
    varios = not (est or {}).get('suposicao', True) and {'mudanca_a_cada_s', 'parado_max_s'} <= set(n)
    return {
        'ajustado': False, 'suposicao': (est or {}).get('suposicao', True),
        'temas': temas,
        'tipografia': {'titulo': {'familia': 'Poppins', 'peso': 700}, 'enfase': {'familia': 'Lora Italic', 'peso': 500},
                       'texto': {'familia': 'Poppins', 'peso': 400}, 'codigo': {'familia': 'JetBrains Mono', 'peso': 500},
                       'titulo_min': 64, 'texto_min': 30},
        'grade': {'margem_lado': 96, 'margem_topo': 64, 'margem_base': 120, 'colunas': 12, 'raio': 24, 'borda': 'none'},
        'profundidade': {'camadas': ['fundo', 'atras', 'pessoa', 'frente', 'interface'], 'desfoque_contexto': 10, 'escurece_contexto': 0.45},
        'texturas': {'grao': 0.03, 'vinheta': 0.14},
        'camera': {'movimentos': ['aproximar', 'deslizar'], 'zoom_no_item': 1.6, 'deriva': True},
        'movimento': {'curva': 'cubic-bezier(0.2, 0.8, 0.2, 1)', 'duracao': 0.55, 'escalonamento': 0.09,
                      'transicoes': ['morfar', 'deslizar', 'zoom'] if quase_sem_corte else ['corte', 'zoom', 'deslizar'],
                      'borrao': quase_sem_corte, 'corte': frequencia(cortes)},
        # com varios videos a faixa e a que o canal mostrou; com um so, uma folga em volta do numero
        'ritmo': {'mudanca_a_cada_s': ([round(n['mudanca_a_cada_s']['min'], 1), round(n['mudanca_a_cada_s']['max'], 1)] if varios
                                       else [round(max(0.8, mud * 0.6), 1), round(mud * 1.8, 1)]),
                  'parado_max_s': max(3.0, min(10.0, n['parado_max_s']['max']) if varios else min(8.0, m('parado_max_s', 5.0))),
                  'cortes_por_min': cortes,
                  'palavras_por_min': m('palavras_por_min', 160),
                  'por_tipo': {'abertura': [6, 30], 'capitulo': [2, 6], 'explicacao': [3, 12], 'tela': [4, 25],
                               'comparacao': [4, 12], 'numero': [2, 6], 'cta': [5, 14], 'fechamento': [8, 25]}},
        'legendas': {'usar': False, 'palavras': 4},
        'som': {'trilha': 0.16, 'permitidos': list(EFEITOS), 'lufs': -14},
        'pessoa': {'lugares': ['direita', 'centro', 'cartao'], 'escala': 1.0, 'sombra': 0.35, 'contorno': 0.2, 'correcao': 'natural'},
        'estados': {'atual': 'destaque do tema', 'feito': 'marca de concluído', 'pendente': 'apagado 40%', 'erro': 'tema de falha'},
    }


BASES = ['claro', 'escuro', 'vivo']
CATALOGO_PADRAO = [
    ('abertura', 'mostra o resultado e a promessa', 'primeiros 30 s', 'zoom'),
    ('capitulo', 'cartão que abre o assunto', 'a cada assunto novo', 'vira etiqueta no topo'),
    ('explicacao', 'o objeto da vez se monta junto com a fala', 'conceito ou causa', 'monta por partes'),
    ('tela', 'tela recriada com zoom no que importa', 'quando a fala é um passo', 'cursor e zoom'),
    ('comparacao', 'antes e depois lado a lado', 'duas opções', 'divisória que anda'),
    ('numero', 'um número grande sozinho', 'dado que importa', 'conta até o valor'),
    ('cta', 'o pedido como passo da história', 'depois de uma entrega', 'cartão que entra pela lateral'),
    ('fechamento', 'paga a promessa e leva ao próximo vídeo', 'fim', 'junta o que apareceu')]


# ------------------------------------------------------------------ projeto do canal
def criar(nome, marca=None):
    p = raiz_canais() / slug(nome)
    for s in ('cenas', 'referencias', 'marca'):
        (p / s).mkdir(parents=True, exist_ok=True)
    if not (p / 'canal.json').exists():
        gravar(p / 'canal.json', {'nome': nome, 'criado': hoje(), 'fontes': [], 'aprovado': None, 'decisoes': {}})
    modelos = {
        'canal.md': f'# {nome}\n\n' + ''.join(f'## {s}\n(preencher)\n\n' for s in SECOES_AI) + '<!-- medido:inicio -->\n<!-- medido:fim -->\n',
        'regras.md': f'## Sempre\n- o que está na tela age enquanto a voz fala, e algo passa de uma cena para a outra\n- {DONO}\n\n## Varia\n- o lugar, o objeto e a ação, conforme o assunto\n\n'
                     '## Nunca\n- enfeite que não mostra o que a frase diz\n',
        'videos.md': f'# Vídeos do canal\n\nAnote em "resultado" o que o usuário contar (views, retenção, comentário).\n\n{CABECALHO_VIDEOS}',
        'roteiro.md': '# Como o roteiro é montado\n\n## Abertura\n(preencher)\n\n## Como um capítulo puxa o outro\n(preencher)\n\n## CTA\n(preencher)\n\n'
                      '<!-- medido:inicio -->\n<!-- medido:fim -->\n'}
    for arq, texto in modelos.items():
        if not (p / arq).exists():
            (p / arq).write_text(texto, encoding='utf-8')
    if not (p / 'cenas' / 'catalogo.json').exists():
        gravar(p / 'cenas' / 'catalogo.json', [])
    if marca:
        m = ler(p / 'marca' / 'marca.json', padrao={'nome': nome, 'logo': None, 'rosto': None, 'voz': None,
                                                    'usar_cores': None, 'principal': None, 'secundaria': None})
        m.update({k: v for k, v in marca.items() if v})
        for k in ('principal', 'secundaria'):
            if m.get(k) and not re.fullmatch(r'#[0-9a-fA-F]{6}', m[k]):
                falhar(f'--{k} precisa ser no formato #RRGGBB')
        if m.get('usar_cores') == 'marca' and not m.get('principal'):
            falhar('para usar as cores da marca, informe --principal "#RRGGBB"')
        gravar(p / 'marca' / 'marca.json', m)
    return p


def aplicar_cores(p):
    """temas do estilo.json com as cores da referencia ou da marca, conforme marca.json"""
    e = ler(p / 'estilo.json', padrao=None)
    if not e:
        return
    m = ler(p / 'marca' / 'marca.json', padrao={})
    ref = ler(p / 'estudo.json', padrao={}).get('temas_referencia') or e['temas']
    if m.get('usar_cores') == 'marca':
        e['temas'] = temas_da_marca(e['temas'] if e.get('ajustado') and e.get('cores_de') != 'marca' else ref,
                                    m['principal'], m.get('secundaria'))
        e['cores_de'] = 'marca'
    elif m.get('usar_cores') == 'referencia' and e.get('cores_de') == 'marca':
        e['temas'], e['cores_de'] = ref, 'referencia'
    gravar(p / 'estilo.json', e)


def novo(nome, base=None, marca=None):
    p = criar(nome, marca)
    sem_estilo = not (p / 'estilo.json').exists()
    if sem_estilo and base in estilos_prontos():
        pronto = estilos_prontos()[base]
        tk = ler(pronto / 'tokens.json')
        e = estilo_base(tk['temas'])
        letra, apoio = tk['fontes']['titulo'], tk['fontes']['rotulo']
        e['tipografia'].update(titulo={'familia': letra['familia'], 'peso': letra.get('peso', 400)}, enfase={'familia': letra['familia'], 'peso': letra.get('peso', 400)},
                               texto={'familia': apoio['familia'], 'peso': apoio.get('peso', 400)})
        e.update(visual=base, ajustado=True)
        gravar(p / 'estilo.json', e)
        gravar(p / 'estudo.json', {'videos': 0, 'suposicao': True, 'temas_referencia': tk['temas'], 'numeros': {}, 'fundos': []})
        if not ler(p / 'cenas' / 'catalogo.json'):
            gravar(p / 'cenas' / 'catalogo.json', tk['cenas'])
        diga(f'estilo {base}: leia {pronto / "FORMATO.md"} (o que ele e, como se move, quando nao usar)')
    elif sem_estilo and (base or (marca and marca.get('principal'))):
        fundo = {'claro': '#F5F2EA', 'escuro': '#101014', 'vivo': '#1F4FD8'}[base or 'claro']
        temas = temas_de({'fundos': [{'cor': fundo, 'parte': 1, 'classe': 'sistema'}]})
        if base in ('escuro', 'vivo'):
            primeiro = _tema(fundo, 'explica', [], proposto=True)
            temas = {'base': primeiro, **{k: v for k, v in temas.items() if v['fundo'] != fundo}}
        gravar(p / 'estilo.json', estilo_base(temas))
        gravar(p / 'estudo.json', {'videos': 0, 'suposicao': True, 'temas_referencia': temas, 'numeros': {}, 'fundos': []})
        if not ler(p / 'cenas' / 'catalogo.json'):
            gravar(p / 'cenas' / 'catalogo.json', [{'tipo': t, 'funcao': f, 'quando': q, 'movimento': mv} for t, f, q, mv in CATALOGO_PADRAO])
    aplicar_cores(p)
    diga(f'canal: {p}')
    if not (p / 'estilo.json').exists():
        diga(f'proximo: nex.py canal estudar {p.name} <link do canal | links | arquivos>   (sem referencia: canal novo {p.name} --base {"|".join(BASES + [*estilos_prontos()])})')
    else:
        diga(f'proximo: preencha canal.md e regras.md e rode  nex.py canal ver {p.name}')
    return p


def _bloco_medido(arq, texto):
    s = arq.read_text(encoding='utf-8')
    bloco = f'<!-- medido:inicio -->\n{texto}\n<!-- medido:fim -->'
    if '<!-- medido:inicio -->' in s:
        s = re.sub(r'<!-- medido:inicio -->.*?<!-- medido:fim -->', lambda _: bloco, s, flags=re.S)
    else:
        s += '\n' + bloco + '\n'
    arq.write_text(s, encoding='utf-8')


def estudar(nome, fontes, maximo=5, so_escolher=False, ouvir=True, marca=None, so_medir=False, refazer=False):
    p = criar(nome, marca)
    destino = p / 'referencias'
    lista, escolha = [], []
    for f in fontes:
        if eh_link(f) and eh_canal(f):
            sel = escolher(f, maximo)
            escolha += sel
            lista += [s['url'] for s in sel]
        else:
            lista.append(f)
    if escolha:
        diga('vídeos escolhidos:')
        for s in escolha:
            diga(f'  {mmss(s["duracao"] or 0):>6}  {s["titulo"][:70]}\n          {s["motivo"]}\n          {s["url"]}')
        gravar(destino / 'escolha.json', escolha)
    if so_escolher:
        return p
    for f in lista:
        ini = datetime.datetime.now()
        video, pasta = baixar(f, destino) if eh_link(f) else _local(f, destino)
        ja = ler(pasta / 'medidas.json', padrao=None)
        if ja and not refazer and ja.get('arquivo') == str(Path(video).resolve()):
            diga(f'já medido: {pasta.name}')
            continue
        med = medir(video, pasta)
        legs = sorted(pasta.glob('*.json3'), key=lambda x: ('-orig' not in x.name, x.name))
        if not eh_link(f):
            legs += sorted(Path(video).parent.glob(Path(video).stem + '*.json3'))
        med.update(fala(video, pasta, med['duracao'], legs[0] if legs else None, ouvir))
        med['ficha'] = ler(pasta / 'ficha.json', padrao={})
        med.pop('_fundos_por_segundo')
        med['gasto_s'] = round((datetime.datetime.now() - ini).total_seconds())
        gravar(pasta / 'medidas.json', med)
        diga(f'medido em {med["gasto_s"]} s: {pasta.name} ({mmss(med["duracao"])}; {med["cortes"]} cortes, '
             f'{med["trocas_sem_corte"]} trocas sem corte, mudança a cada {med["mudanca_a_cada_s"]} s, movimento interno '
             f'{med["movimento_interno_pct"]}%, maior pausa {med["parado_max_s"]} s, {med["lufs"]} LUFS, {med["palavras_por_min"] or "?"} palavras/min)')
    if so_medir:
        return p
    _consolidar(p, lista)
    return p


def _consolidar(p, novas):
    pastas = sorted(d for d in (p / 'referencias').iterdir() if (d / 'medidas.json').exists())
    videos = [ler(d / 'medidas.json') for d in pastas]
    est = juntar(videos)
    est['temas_referencia'] = temas_de(est)
    gravar(p / 'estudo.json', est)
    atual = ler(p / 'estilo.json', padrao=None)
    proposto = estilo_base(est['temas_referencia'], est)
    if atual and atual.get('ajustado'):
        atual['suposicao'] = est['suposicao']
        for k in ('mudanca_a_cada_s', 'parado_max_s', 'cortes_por_min', 'palavras_por_min'):
            atual['ritmo'][k] = proposto['ritmo'][k]
        atual['movimento']['corte'] = proposto['movimento']['corte']
        gravar(p / 'estilo.json', atual)
    else:
        gravar(p / 'estilo.json', proposto)
    aplicar_cores(p)
    c = ler(p / 'canal.json')
    c['fontes'] = sorted(set(c['fontes']) | {str(f) for f in novas})
    c['aprovado'] = None
    gravar(p / 'canal.json', c)

    linhas = ['## Medido' + (' (UM VÍDEO SÓ: o estilo ainda é suposição; mande mais 2 ou 3)' if est['suposicao'] else f' em {est["videos"]} vídeos'), '',
              '| o que | típico | de - até | é do canal? |', '|---|---|---|---|']
    classes = {'suposicao': 'suposição', 'sistema': 'sistema', 'varia': 'varia', 'de um video so': 'de um vídeo só'}
    linhas += [f'| {v["nome"]} | {num(v["mediana"])} | {num(v["min"])} - {num(v["max"])} | {classes[v["classe"]]} |' for v in est['numeros'].values()]
    if len(videos) > 1:
        linhas += ['', '| vídeo | duração | cortes/min | troca a cada | pausa máx | movimento | palavras/min | LUFS |', '|---|---|---|---|---|---|---|---|']
        linhas += [f'| {v.get("ficha", {}).get("title") or d.name} | {mmss(v["duracao"])} | {num(v["cortes_por_min"])} | {num(v["mudanca_a_cada_s"])} s | '
                   f'{num(v["parado_max_s"])} s | {v["movimento_interno_pct"]}% | {v.get("palavras_por_min") or "?"} | {num(v["lufs"] or 0)} |'
                   for d, v in zip(pastas, videos)]
    linhas += ['', 'Fundos vistos: ' + ', '.join(f'{f["cor"]} {f["parte"]:.0%} em {f["em"]} de {len(videos)} vídeos ({classes[f["classe"]]})' for f in est['fundos'][:9]), '',
               'Folhas para olhar: ' + ', '.join(f'referencias/{d.name}/' for d in pastas)]
    _bloco_medido(p / 'canal.md', '\n'.join(linhas))
    rot = []
    for d, v in zip(pastas, videos):
        rot += [f'### {v.get("ficha", {}).get("title") or d.name} ({mmss(v["duracao"])})',
                f'- abertura (30 s): {v.get("abertura") or "(sem fala medida)"}']
        caps = v.get('ficha', {}).get('capitulos') or []
        if caps:
            rot.append('- capítulos (min): ' + '; '.join(f'{mmss(a)} {t} ({((b or a) - a) / 60:.1f})' for a, b, t in caps))
        if v.get('ctas'):
            rot.append('- possíveis CTAs: ' + '; '.join(f'{mmss(t)} "{x}"' for t, x in v['ctas']))
        rot.append('')
    _bloco_medido(p / 'roteiro.md', '## Medido nas referências\n\n' + '\n'.join(rot))
    diga(f'\ncanal: {p}')
    if est['suposicao']:
        diga('ATENÇÃO: com um vídeo só, o estilo ainda é suposição. Mais 2 ou 3 vídeos separam o que é do canal do que foi acaso.')
    diga('agora OLHE as folhas e a abertura de cada referência:')
    for v in videos:
        for f in v.get('folhas', []):
            diga('  ' + f)
    diga('depois preencha canal.md, regras.md, roteiro.md e cenas/catalogo.json, ajuste estilo.json e rode  nex.py canal ver ' + p.name)


# ------------------------------------------------------------------ folha de estilo (ver)
def exemplos(p):
    """tira do video de referencia a foto de cada tipo de cena pedido no catalogo"""
    cat = ler(p / 'cenas' / 'catalogo.json', padrao=[])
    for c in cat:
        ex = c.get('exemplo')
        if not ex:
            continue
        med = ler(p / 'referencias' / str(ex.get('video')) / 'medidas.json', padrao=None)
        if not med or not Path(med['arquivo']).exists():
            diga(f'AVISO: cena "{c["tipo"]}": não achei o vídeo de referencias/{ex.get("video")}')
            continue
        rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{_t(ex.get("t", 0)):.2f}', '-i', med['arquivo'], '-frames:v', '1',
               '-vf', 'scale=640:-2', '-q:v', '4', p / 'cenas' / f'{slug(c["tipo"])}.jpg'], verificar=False)
    return cat


def _arquivo_da_fonte(familia, peso=400):
    italico = 'italic' in familia.lower()
    chave = re.sub(r'(italic|regular)', '', familia.lower()).replace(' ', '').replace('-', '')
    pastas = [FONTES] + sorted(RAIZ.glob('formatos/longo/*/fontes*')) + sorted(RAIZ.glob('formatos/sob-medida/*/web/fonts')) + [RAIZ / 'motores' / 'animacao' / 'kit' / 'fonts']
    cands = []
    for pasta in pastas:
        for a in sorted(pasta.glob('*.*')) if pasta.exists() else []:
            n = a.stem.lower().replace('-', '').replace('latin', '')
            if a.suffix not in ('.ttf', '.woff2', '.otf') or not n.startswith(chave) or ('italic' in n) != italico:
                continue
            m = re.search(r'(\d00)', n)
            w = int(m.group(1)) if m else 700 if 'bold' in n else 500 if 'medium' in n else 400
            cands.append((0 if 'variable' in n or n == chave else abs(w - peso), len(n), str(a)))
    return Path(min(cands)[2]) if cands else None


def _b64(a, mime):
    return f'data:{mime};base64,' + base64.b64encode(Path(a).read_bytes()).decode()


def _md(p, arq):
    """secoes '## X' -> linhas (sem o bloco medido)"""
    s = re.sub(r'<!-- medido:inicio -->.*?<!-- medido:fim -->', '', (p / arq).read_text(encoding='utf-8'), flags=re.S)
    out, atual = {}, None
    for linha in s.splitlines():
        if linha.startswith('## '):
            atual = linha[3:].strip(); out[atual] = []
        elif atual and linha.strip():
            out[atual].append(linha.strip())
    return out


def _secao(secoes, nome):
    return next((v for k, v in secoes.items() if norm(k) == norm(nome)), [])


def folha_estilo(p):
    e = ler(p / 'estilo.json')
    est = ler(p / 'estudo.json', padrao={})
    c = ler(p / 'canal.json')
    cat = exemplos(p)
    temas, tip, grade, mov, r = e['temas'], e['tipografia'], e['grade'], e['movimento'], e['ritmo']
    esc = html.escape
    faces, faltam = [], []
    papeis = [k for k in ('titulo', 'enfase', 'texto', 'codigo') if k in tip]
    for papel in papeis:
        a = _arquivo_da_fonte(tip[papel]['familia'], tip[papel].get('peso', 400))
        if a:
            faces.append(f"@font-face{{font-family:'f-{papel}';font-weight:100 900;src:url({_b64(a, 'font/' + a.suffix[1:])})}}")
        else:
            faltam.append(tip[papel]['familia'])

    def fam(papel):
        nome = esc(tip[papel]['familia'].replace(' Italic', ''))
        return f"'f-{papel}','{nome}',{'monospace' if papel == 'codigo' else 'sans-serif'}"
    base = next((t for t in temas.values() if t['funcao'] == 'explica'), next(iter(temas.values())))
    palcos = ''
    for nome, t in temas.items():
        tc = sobre(t['cartao'])
        marca_txt = t['destaque'] if contraste(t['destaque'], t['cartao']) >= 3 else tc
        solto = t['destaque'] if contraste(t['destaque'], t['fundo']) >= 3 else t['texto']
        chips = ''.join(f'<span><i style="background:{t[k]}"></i>{ROTULOS.get(k, k)} <code>{t[k]}</code></span>' for k in ('fundo', 'texto', 'destaque', 'cartao'))
        nota = 'proposto: a referência não mostrou' if t.get('proposto') else ('visto em ' + ', '.join(t.get('vistos', [])[:3]) if t.get('vistos') else '')
        palcos += (f'<figure><div class="palco" style="background:{t["fundo"]};color:{t["texto"]}">'
                   f'<div style="font-family:{fam("titulo")};font-weight:{tip["titulo"].get("peso", 700)};font-size:21px">A ideia em <em style="font-family:{fam("enfase")};color:{solto};font-size:{tip["enfase"].get("escala", 1)}em">uma</em> linha</div>'
                   f'<div style="background:{t["cartao"]};color:{tc};border-radius:{grade["raio"] * 0.6:.0f}px;box-shadow:{t["sombra"]};border:{grade["borda"]};padding:12px 20px;font-family:{fam("texto")};font-size:14px">'
                   f'Cartão com <b style="color:{marca_txt}">o item da vez</b></div></div>'
                   f'<figcaption><b>{esc(ROTULOS.get(nome, nome))}</b> · {FUNCOES.get(t["funcao"], esc(t["funcao"]))}<small>{nota}</small><div class="chips">{chips}</div></figcaption></figure>')
    tipos = ''
    for papel, txt, css in (('titulo', 'Um título curto e direto', 'font-size:40px'),
                            ('enfase', 'a palavra que importa', f'font-size:{40 * tip["enfase"].get("escala", 1):.0f}px;color:{base["destaque"]};{"font-style:italic" if "Italic" in tip["enfase"]["familia"] else ""}'),
                            ('texto', 'Texto de apoio em frases curtas, legível no celular.', 'font-size:22px'),
                            ('codigo', 'nex.py canal ver', 'font-size:20px')):
        if papel in tip:
            tipos += (f'<div class="bloco"><small>{dict(titulo="título", enfase="ênfase", codigo="código").get(papel, papel)} · {esc(tip[papel]["familia"])} {tip[papel].get("peso", "")}</small>'
                      f'<p style="font-family:{fam(papel)};font-weight:{tip[papel].get("peso", 400)};letter-spacing:{tip[papel].get("espaco", "normal")};{css};line-height:1.2">{txt}</p></div>')
    cartoes = ''
    for item in cat:
        foto = p / 'cenas' / f'{slug(item["tipo"])}.jpg'
        img = f'<img src="{_b64(foto, "image/jpeg")}" alt="">' if foto.exists() else f'<div class="semfoto" style="background:{base["fundo"]};color:{base["texto"]}">sem exemplo ainda</div>'
        a, b = item.get('vezes_min'), item.get('vezes_max')
        vezes = '' if b is None else f'{a} a {b} por vídeo' if a != b else f'{a} por vídeo'
        faixa = r.get('por_tipo', {}).get(item['tipo'])
        extra = ' · '.join(x for x in (vezes, f'{faixa[0]} a {faixa[1]} s' if faixa else '', item.get('movimento', '')) if x)
        cartoes += (f'<article>{img}<h3>{esc(item.get("rotulo") or ROTULOS.get(item["tipo"], item["tipo"]))}</h3><p>{esc(item.get("funcao", ""))}</p>'
                    f'<p class="q">Quando: {esc(item.get("quando", ""))}</p><p class="q">{esc(extra)}</p></article>')
    anima = {'morfar': ('o objeto vira o próximo', 'morfar'), 'deslizar': ('a cena sai e a outra entra deslizando', 'deslizar'),
             'zoom': ('aproxima no que é o próximo assunto', 'zoom'), 'corte': (f'troca seca, na palavra ({frequencia(r["cortes_por_min"])})', 'corte')}
    transicoes = list(mov['transicoes']) + (['corte'] if 'corte' not in mov['transicoes'] and r['cortes_por_min'] >= 0.15 else [])
    movimentos = ''.join(f'<div><div class="tela" style="background:{base["fundo"]}"><i class="{anima.get(t, ("", "deslizar"))[1]}" '
                         f'style="background:{base["destaque"]};border-radius:{grade["raio"] / 2:.0f}px"></i></div><b>{esc(t)}</b><p class="q">{esc(anima.get(t, ("", ""))[0])}</p></div>'
                         for t in transicoes)
    textos = _md(p, 'canal.md')
    identidade = ''.join(f'<div class="bloco"><small>{esc(s)}</small><p>{esc(" ".join(_secao(textos, s) or ["(preencher)"]))}</p></div>' for s in SECOES_AI)

    def lista(itens):
        return '<ul>' + ''.join(f'<li>{esc(x.lstrip("- "))}</li>' for x in itens) + '</ul>'
    muda = _secao(textos, SECAO_MUDA) + est.get('muda', [])
    muda = muda or ['com um vídeo só ainda não dá para saber: mande mais 2 ou 3']
    inteiro = _secao(textos, SECAO_INTEIRO)
    inteiro = f'<h2>{SECAO_INTEIRO}</h2><div class="bloco">{lista(inteiro)}</div>' if inteiro else ''
    regras = ''.join(f'<div class="bloco"><h3>{esc(k)}</h3><ul>' + ''.join(f'<li>{esc(x.lstrip("- "))}</li>' for x in v) + '</ul></div>' for k, v in _md(p, 'regras.md').items())
    mud = r['mudanca_a_cada_s']
    corte = frequencia(r['cortes_por_min']).split(': ')
    numeros = [(f'{num(mud[0])} a {num(mud[1])} s', 'entre trocas de composição'), (corte[0], f'corte seco: {corte[1]}'),
               (f'{num(r["parado_max_s"])} s', 'pausa mais longa'), (f'{r["palavras_por_min"]}', 'palavras por minuto'), (f'{e["som"]["lufs"]}', 'LUFS no fim')]
    n_v = est.get('videos', 0)
    selo = (f'<span class="selo alerta">SUPOSIÇÃO: {"um vídeo só" if n_v == 1 else "sem vídeo de referência"}</span>' if est.get('suposicao', True)
            else f'<span class="selo">medido em {n_v} vídeos</span>')
    m = ler(p / 'marca' / 'marca.json', padrao={})
    dono = {'marca': 'cores da sua marca', 'referencia': 'cores da referência'}.get(m.get('usar_cores'), 'cores da referência (falta decidir: suas ou dela?)')
    pagina = f'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Folha de estilo · {esc(c["nome"])}</title><style>{"".join(faces)}
body{{margin:0;background:#E9E9E6;color:#15161A;font:15px/1.45 -apple-system,Segoe UI,sans-serif}}main{{max-width:1100px;margin:auto;padding:28px 24px}}
h1{{margin:0 0 6px;font-size:32px}}h2{{font-size:13px;letter-spacing:.12em;text-transform:uppercase;margin:28px 0 10px;color:#55565c}}h3{{margin:8px 0 2px;font-size:16px}}
p{{margin:4px 0}}small{{color:#6b6c72;display:block}}.g{{display:grid;gap:12px;grid-template-columns:repeat(var(--c),minmax(0,1fr))}}.selo{{display:inline-block;padding:3px 10px;border-radius:20px;background:#15161A;color:#fff;font-size:12px;margin-right:8px}}.alerta{{background:#B54708}}
.bloco,article,figure{{background:#fff;border-radius:14px;padding:12px;margin:0;min-width:0}}
.palco{{border-radius:10px;aspect-ratio:16/9;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px}}figcaption{{padding-top:8px}}
.chips{{display:grid;grid-template-columns:1fr 1fr;gap:2px 8px;margin-top:6px;font-size:11px}}.chips i{{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:4px;vertical-align:-2px;border:1px solid rgba(0,0,0,.15)}}
article img,.semfoto{{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px;display:flex;align-items:center;justify-content:center}}.q{{color:#6b6c72;font-size:13px}}
.num b{{display:block;font-size:26px}}ul{{padding-left:18px;margin:6px 0}}
.tela{{aspect-ratio:16/9;border-radius:12px;overflow:hidden;position:relative;border:1px solid rgba(0,0,0,.1)}}
.tela i{{position:absolute;left:35%;top:30%;width:30%;height:40%;animation-duration:2.4s;animation-iteration-count:infinite;animation-timing-function:{mov["curva"]}}}
.morfar{{animation-name:mf}}.deslizar{{animation-name:ds}}.zoom{{animation-name:zm}}.corte{{animation-name:ct;animation-timing-function:steps(1)!important}}
@keyframes mf{{0%,20%{{transform:none}}55%,80%{{transform:translate(95%,-55%) scale(.35);border-radius:50%}}}}
@keyframes ds{{0%{{transform:translateX(230%)}}22%,75%{{transform:none}}100%{{transform:translateX(-230%)}}}}
@keyframes zm{{0%,20%{{transform:none}}70%,100%{{transform:scale(3.4)}}}}@keyframes ct{{0%{{opacity:1}}50%{{transform:translate(60%,30%) scale(.6)}}}}
@media(max-width:700px){{.g{{grid-template-columns:1fr 1fr}}}}
</style></head><body><main>
<h1>{esc(c["nome"])}</h1>{selo}<span class="selo">{dono}</span>
<h2>Quem é o canal</h2><div class="g" style="--c:3">{identidade}</div>
<h2>Temas: cada fundo quer dizer uma coisa</h2><div class="g" style="--c:3">{palcos}</div>
<h2>Fontes</h2><div class="g" style="--c:2">{tipos}</div>{f'<p class="q">Sem arquivo para mostrar: {esc(", ".join(faltam))}</p>' if faltam else ''}
<h2>Tipos de cena</h2><div class="g" style="--c:4">{cartoes or '<p>(catálogo vazio)</p>'}</div>
<h2>Movimentos ({mov["duracao"]} s)</h2><div class="g" style="--c:4">{movimentos}</div>
<h2>Ritmo e som</h2><div class="g num" style="--c:5">{"".join(f'<div class="bloco"><b>{a}</b>{b}</div>' for a, b in numeros)}</div>
<p class="q">Efeitos permitidos: {esc(", ".join(e["som"]["permitidos"]))}</p>
<h2>Regras</h2><div class="g" style="--c:3">{regras}</div>
<h2>De um vídeo para o outro muda</h2><div class="bloco">{lista(muda)}</div>{inteiro}
</main></body></html>'''
    saida = p / 'folha-de-estilo.html'
    saida.write_text(pagina, encoding='utf-8')
    return saida, faltam


def pendencias(p):
    """o que falta para o canal poder ser aprovado, pela folha de estilo ou pela entrega de um video"""
    md = _md(p, 'canal.md') if (p / 'canal.md').is_file() else {}
    falta = [s for s in SECOES_AI if not _secao(md, s) or '(preencher)' in ' '.join(_secao(md, s))]
    falta = [f'canal.md sem preencher: {", ".join(falta)}'] if falta else []
    if not ler(p / 'cenas' / 'catalogo.json', padrao=[]):
        falta.append('cenas/catalogo.json vazio')
    if not ler(p / 'marca' / 'marca.json', padrao={}).get('usar_cores'):
        falta.append('pergunte uma vez: as cores do estilo (ou da referência) ou as da marca dele? (--cores referencia|marca --principal "#...")')
    return falta


def ver(nome=None, aprovar=False, marca=None):
    if not nome:
        for p in _canais():
            c = ler(p / 'canal.json')
            diga(f'  {p.name:<28} {"aprovado em " + c["aprovado"] if c["aprovado"] else "falta aprovar"}')
        if not _canais():
            diga('nenhum canal em ./canais. Crie com  nex.py canal novo <nome>')
        return
    p = achar(nome)
    if marca:
        criar(ler(p / 'canal.json')['nome'], marca)
        aplicar_cores(p)
    if not (p / 'estilo.json').exists():
        falhar('o canal ainda não tem estilo. Rode  canal estudar  ou  canal novo <nome> --base claro')
    saida, faltam = folha_estilo(p)
    pend = pendencias(p)
    linhas = [l for l in (p / 'regras.md').read_text(encoding='utf-8').splitlines() if l.strip()]
    diga(f'folha de estilo (mostre ao usuario): {saida}')
    avisos = list(pend)
    if len(linhas) > 15:
        avisos.append(f'regras.md tem {len(linhas)} linhas; o limite é 15')
    if faltam:
        avisos.append(f'fontes sem arquivo: {", ".join(faltam)}')
    for a in avisos:
        diga('AVISO: ' + a)
    c = ler(p / 'canal.json')
    if aprovar:
        if pend:
            falhar('antes de aprovar: preencha canal.md e o catálogo de cenas e registre a escolha das cores')
        c = registrar_sim(p)
    if c['aprovado']:
        diga(f'estilo aprovado em {c["aprovado"]}: o que o canal já define não se pergunta de novo.')
        for k, v in c.get('decisoes', {}).items():
            diga(f'  decidido · {k}: {v}')


# ------------------------------------------------------------------ conferir
def _faixas(segundos, minimo):
    """[1,2,3,9] -> [(1,4)] com duracao >= minimo"""
    out, ini, ant = [], None, None
    for s in list(segundos) + [None]:
        if ini is not None and (s is None or s - ant > 1):
            if ant + 1 - ini >= minimo:
                out.append((ini, ant + 1))
            ini = None
        if s is not None:
            ini = s if ini is None else ini
            ant = s
    return out


def _linhas_videos(p):
    out = []
    for l in (p / 'videos.md').read_text(encoding='utf-8').splitlines():
        cel = [x.strip() for x in l.strip().strip('|').split('|')]
        if l.startswith('|') and len(cel) >= 6 and cel[0] != 'data' and not set(cel[0]) <= set('-: '):
            out.append(cel)
    return out


def _mapa(projeto):
    """devolve (pasta do mapa, cenas, fps). de/ate do mapa sao quadros."""
    if not projeto:
        return None, [], 30
    base = Path(projeto)
    base = base / 'longo' if (base / 'longo' / 'mapa.json').exists() else base
    if not (base / 'mapa.json').exists():
        falhar(f'não achei mapa.json em {projeto}')
    m = ler(base / 'mapa.json')
    return base, m.get('cenas', []), m.get('fps', 30)


def conferir(nome, video, projeto=None, registrar=False, assunto=''):
    p = achar(nome)
    e = ler(p / 'estilo.json')
    cat = ler(p / 'cenas' / 'catalogo.json', padrao=[])
    base, cenas, fps = _mapa(projeto)
    with tempfile.TemporaryDirectory() as tmp:
        m = medir(video, tmp, folhas=False)
    r, dur = e['ritmo'], m['duracao']
    desvios, avisos = [], []

    def d(t, o_que, como, lista=desvios):
        lista.append({'t': t, 'o_que': o_que, 'como': como})

    # ritmo: a pausa curta e permitida; acusa o que passa da faixa do canal
    alvo = r['mudanca_a_cada_s'][1]
    if m['mudanca_a_cada_s'] > alvo:
        d(None, f'ritmo lento no geral: uma troca a cada {m["mudanca_a_cada_s"]} s (canal: até {alvo} s)', 'divida as cenas longas')
    janela = 30
    for i in range(0, max(0, int(dur - janela)) + 1, janela):
        if dur >= janela and sum(1 for t in m['eventos'] if i <= t < i + janela) < janela / alvo * 0.4:
            d(i, f'trecho {mmss(i)}-{mmss(i + janela)} quase não troca de composição', 'troque o enquadramento, o objeto ou o tema', avisos)
    for t, dd in m['paradas']:
        if dd > r['parado_max_s'] + 0.5:
            d(t, f'parado por {dd} s (pausa máxima do canal: {r["parado_max_s"]} s)', 'se não for pausa de propósito, ponha movimento')
    if r['cortes_por_min'] < 4 and m['cortes_por_min'] > max(6, r['cortes_por_min'] * 3):
        d(m['tempos_de_corte'][0], f'{m["cortes_por_min"]} cortes secos por minuto; o canal quase não corta', 'transforme ou deslize de uma cena para a outra')
    if m['lufs'] is None:
        d(None, 'vídeo sem som', 'mixe a voz e a trilha')
    elif abs(m['lufs'] - e['som']['lufs']) > 1.5:
        d(None, f'volume {m["lufs"]} LUFS (alvo {e["som"]["lufs"]})', 'normalize o áudio final')
    # cores, pelo que aparece na tela
    paleta = [t[k] for t in e['temas'].values() for k in ('fundo', 'texto', 'destaque', 'cartao')] + ['#FFFFFF', '#000000']
    matizes = [hsv(c)[0] for c in paleta if hsv(c)[1] > 0.35 and hsv(c)[2] > 0.2]

    def fora_matiz(h):
        a = hsv(h)[0]
        return all(min(abs(a - b), 1 - abs(a - b)) > 0.08 for b in matizes)
    fundo_fora, cor_fora = [], []
    for s, (h, vivas) in enumerate(m.pop('_fundos_por_segundo')):
        if h and min(dist(h, c) for c in paleta) > 70:
            fundo_fora.append((s, h))
        if sum(q for c, q in vivas.items() if fora_matiz(c)) > QW * QH * 0.12:
            cor_fora.append(s)
    for a, b in _faixas([s for s, _ in fundo_fora], 3):
        h = next(h for s, h in fundo_fora if s >= a)
        d(a, f'fundo {h} fora dos temas do canal ({mmss(a)}-{mmss(b)})', 'use um tema do estilo.json; se for vídeo ou tela real, ignore', avisos)
    for a, b in _faixas(cor_fora, 4):
        d(a, f'cor forte fora da paleta ({mmss(a)}-{mmss(b)})', 'troque pela cor do canal; cor de produto e de tela real fica como é', avisos)
    # projeto: estilo, cores a mao, variedade, duracao por tipo, repeticao
    tipos = []
    if base:
        pe = ler(base / 'estilo.json', padrao=None)
        if not pe:
            d(None, 'projeto sem o estilo.json do canal', 'copie o estilo.json do canal')
        else:
            for k, v in e['temas'].items():
                outro = pe.get('temas', {}).get(k, {})
                dif = [c for c in ('fundo', 'texto', 'destaque', 'cartao') if str(outro.get(c, '')).lower() != v[c].lower()]
                if dif:
                    d(None, f'tema "{k}" do vídeo difere do canal em {", ".join(dif)}', 'use o estilo do canal')
            for k, v in e['tipografia'].items():
                if isinstance(v, dict) and pe.get('tipografia', {}).get(k, {}).get('familia') != v['familia']:
                    d(None, f'fonte de {k} do vídeo difere do canal ({v["familia"]})', 'use o estilo do canal')

        def seg(c):
            return c.get('de', 0) / fps
        inicio = {c.get('id'): seg(c) for c in cenas}
        for arq in sorted((base / 'cenas').glob('*.js')):
            for i, linha in enumerate(arq.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                achado = re.search(r'''#[0-9a-fA-F]{6}\b|font-?[fF]amily\s*[:=]\s*['"](?![^'"]*var\()[^'"$]+''', linha)
                if achado and achado.group(0).upper() not in ('#FFFFFF', '#000000'):
                    d(inicio.get(arq.stem), f'{arq.name}:{i} tem cor ou fonte escrita à mão ({achado.group(0)[:40]})',
                      'leia de c.estilo / c.tema (cor original de produto pode ficar)', avisos)
        tipos = [c.get('tipo', '?') for c in cenas]
        ant = {}
        for c in cenas:
            if c.get('tipo') == ant.get('tipo') and not ant.get('fica'):
                d(seg(c), f'duas cenas "{c.get("tipo")}" seguidas, sem nada que passe de uma para a outra', 'ligue as duas (campo fica) ou mude a composição', avisos)
            ant = c
            faixa = r.get('por_tipo', {}).get(c.get('tipo'))
            if faixa and 'ate' in c:
                dura = (c['ate'] - c['de']) / fps
                if not faixa[0] * 0.8 <= dura <= faixa[1] * 1.25:
                    d(seg(c), f'cena "{c["tipo"]}" dura {dura:.1f} s (faixa do canal: {faixa[0]} a {faixa[1]} s)', 'divida ou junte', avisos)
        nomes = {x['tipo'] for x in cat}
        for x in cat:
            usos = [c for c in cenas if c.get('tipo') == x['tipo']]
            limite = x.get('vezes_max')
            if limite is not None:
                limite = int(limite * max(1.0, dur / 60 / 12))
                if len(usos) > limite:
                    d(seg(usos[limite]), f'"{x["tipo"]}" aparece {len(usos)} vezes (limite deste canal: {limite})', 'veja se cada repetição tem motivo na cena; se não tiver, mude', avisos)
        for t in sorted(set(tipos) - nomes) if nomes else []:
            d(seg(next(c for c in cenas if c.get('tipo') == t)), f'tipo de cena "{t}" não está no catálogo do canal', 'use um do catálogo ou acrescente lá', avisos)
        minimo = min(6, len(cat), max(2, int(dur / 60)))
        if cenas and len(set(tipos)) < minimo:
            d(None, f'só {len(set(tipos))} tipos de cena no vídeo todo', 'se é um mundo só que muda, está certo; se são telas parecidas uma depois da outra, volte ao CENA.md', avisos)
        for linha in _linhas_videos(p)[-3:]:
            usadas = {x.strip() for x in linha[2].split(',') if x.strip() and x.strip() != '-'}
            if usadas and linha[1] != Path(video).stem and set(tipos) == usadas and linha[3] == (tipos[0] if tipos else ''):
                d(0, f'mesma abertura e mesmos tipos de cena de "{linha[1]}"', 'mude a abertura ou troque pelo menos um tipo de cena')
    else:
        d(None, 'sem --projeto: fontes, variedade de cenas e repetição não foram conferidas', 'rode com --projeto <pasta do vídeo>', avisos)

    def mostra(titulo, lista):
        if lista:
            diga(f'\n{titulo}:')
            for x in sorted(lista, key=lambda x: (x['t'] is not None, x['t'] or 0))[:40]:
                diga(f'  {mmss(x["t"]) if x["t"] is not None else "geral":>6}  {x["o_que"]}  -> {x["como"]}')
    diga(f'{Path(video).name}: {mmss(dur)}; {m["cortes"]} cortes, {m["trocas_sem_corte"]} trocas sem corte, uma a cada {m["mudanca_a_cada_s"]} s; '
         f'movimento interno {m["movimento_interno_pct"]}%; maior pausa {m["parado_max_s"]} s; {m["lufs"]} LUFS')
    mostra('DESVIOS', desvios)
    mostra('PARA OLHAR', avisos)
    if not desvios:
        diga('\ndentro do estilo do canal.')
    if registrar:
        nome_v = Path(video).stem
        antigas = [l for l in (p / 'videos.md').read_text(encoding='utf-8').splitlines() if f'| {nome_v} |' not in l]
        antigas.append(f'| {hoje()} | {nome_v} | {", ".join(dict.fromkeys(tipos)) or "-"} | {tipos[0] if tipos else "-"} | {assunto.replace("|", "/") or "-"} | - |')
        (p / 'videos.md').write_text('\n'.join(antigas) + '\n', encoding='utf-8')
        diga(f'registrado em {p / "videos.md"}')
    gravar(p / 'ultima-conferencia.json', {'video': str(video), 'desvios': desvios, 'avisos': avisos})
    return 2 if desvios else 0


# ------------------------------------------------------------------ linha de comando
def registrar(sub):
    p = sub.add_parser('canal', help='estilo de um canal: novo, estudar, ver, conferir')
    s = p.add_subparsers(dest='acao', required=True)

    def marca(x):
        x.add_argument('--cores', choices=['referencia', 'marca']); x.add_argument('--principal'); x.add_argument('--secundaria')
    x = s.add_parser('novo', help='cria o projeto do canal'); x.add_argument('nome'); x.add_argument('--base', choices=BASES + [*estilos_prontos()], help='sem referencia: comeca um estilo'); marca(x)
    x = s.add_parser('estudar', help='mede os videos de referencia'); x.add_argument('nome'); x.add_argument('fontes', nargs='+', help='link do canal, links ou arquivos')
    x.add_argument('--max', type=int, default=5, help='videos a escolher do canal (3 a 6)'); x.add_argument('--so-escolher', action='store_true'); x.add_argument('--sem-fala', action='store_true'); marca(x)
    x.add_argument('--so-medir', action='store_true', help='mede e guarda, sem juntar (para medir vários em paralelo)')
    x.add_argument('--refazer', action='store_true', help='mede de novo o que já foi medido')
    x = s.add_parser('ver', help='gera a folha de estilo (sem nome: lista os canais)'); x.add_argument('nome', nargs='?'); x.add_argument('--aprovar', action='store_true'); marca(x)
    x = s.add_parser('conferir', help='compara um video pronto com o estilo'); x.add_argument('nome'); x.add_argument('video')
    x.add_argument('--projeto'); x.add_argument('--registrar', action='store_true', help='anota o video em videos.md'); x.add_argument('--assunto', default='')


def executar(a):
    if getattr(a, 'cmd', None) != 'canal':
        return None
    marca = {'usar_cores': getattr(a, 'cores', None), 'principal': getattr(a, 'principal', None), 'secundaria': getattr(a, 'secundaria', None)}
    marca = marca if any(marca.values()) else None
    if a.acao == 'novo':
        novo(a.nome, a.base, marca)
    elif a.acao == 'estudar':
        estudar(a.nome, a.fontes, a.max, a.so_escolher, not a.sem_fala, marca, a.so_medir, a.refazer)
    elif a.acao == 'ver':
        ver(a.nome, a.aprovar, marca)
    elif a.acao == 'conferir':
        return conferir(a.nome, a.video, a.projeto, a.registrar, a.assunto)
    return 0

"""Decupagem: desmonta um video (referencia) em planos, cortes, palavras, batidas, cores e volume.
Le video e audio em fluxo (ffmpeg -> pipe), entao um arquivo de 20 min nao e carregado na memoria.
So exige Pillow e ffmpeg. numpy e librosa, se existirem, melhoram a batida."""
import array
import math
import os
import re
import shutil
import statistics
import subprocess
import tempfile
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat

from . import voz
from .util import dentro, diga, falhar, gravar, ler, no_projeto, precisa, reservar, rodar, sha, slug

VIDEOS = ('.mp4', '.mov', '.mkv', '.webm', '.m4v', '.avi')
LADO = 96                       # lado maior do quadro de analise
SR, PASSO = 11025, 221          # audio: passo de ~20 ms
BLOCO_PADRAO = 120              # video com mais de 3 min e analisado por blocos deste tamanho
JUNTO = 0.3                     # deteccoes a menos disto contam uma vez
CLAREZA = 0.3                   # abaixo disto a batida e so hipotese
POR_TIRA = 48


def info(arquivo):
    """largura, altura (ja com a rotacao), fps, duracao e se tem audio"""
    import json
    precisa('ffmpeg', 'ffprobe')
    r = rodar(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', arquivo])
    d = json.loads(r.stdout.decode() or '{}')
    v = next((s for s in d.get('streams', []) if s.get('codec_type') == 'video'), None)
    if not v:
        falhar(f'{arquivo} nao tem imagem de video.')
    w, h = int(v['width']), int(v['height'])
    rot = next((x.get('rotation') for x in v.get('side_data_list', []) if 'rotation' in x), v.get('tags', {}).get('rotate', 0))
    if int(float(rot or 0)) % 180:
        w, h = h, w
    a, b = (v.get('avg_frame_rate') or '30/1').split('/')
    fps = float(a) / float(b) if float(b) else 30.0
    dur = float(d.get('format', {}).get('duration') or v.get('duration') or 0)
    if dur <= 0:
        falhar(f'nao consegui ler a duracao de {arquivo}. O arquivo esta inteiro?')
    return {'largura': w, 'altura': h, 'fps': round(fps, 3) or 30.0, 'duracao': dur,
            'audio': any(s.get('codec_type') == 'audio' for s in d.get('streams', []))}


def proporcao(w, h):
    r = w / h
    for nome, alvo in (('9:16', 9 / 16), ('4:5', 4 / 5), ('1:1', 1.0), ('16:9', 16 / 9)):
        if abs(r - alvo) / alvo < 0.04:
            return nome
    return f'{w}x{h}'


# ------------------------------------------------------------------ imagem
def _fluxo(arquivo, filtro, pix, tam_bloco):
    """blocos de bytes de tamanho fixo saindo do ffmpeg; erro do ffmpeg para o processo"""
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(arquivo), *filtro, '-f', pix, '-'], stdout=subprocess.PIPE, stderr=err)
        try:
            while True:
                b = p.stdout.read(tam_bloco)
                if not b:
                    break
                yield b
        finally:
            p.stdout.close()
            cod = p.wait()
        if cod:
            err.seek(0)
            falhar(f'o ffmpeg falhou ao ler {arquivo}:\n{err.read().decode(errors="replace")[-800:]}')


def _medir_imagem(arquivo, inf):
    """diferenca media e fracao de area mudada entre quadros vizinhos, e uma miniatura a cada 0,5 s.
    Devolve (fps, d1, (area, dw), minis); dw = diferenca a ~0,4 s (transicao gradual)."""
    r = min(30.0, inf['fps'])
    k = LADO / max(inf['largura'], inf['altura'])
    w, h = max(2, round(inf['largura'] * k / 2) * 2), max(2, round(inf['altura'] * k / 2) * 2)
    janela = max(2, round(0.4 * r))
    d1, area, dw, minis, fila = [], [], [], [], deque(maxlen=janela)
    passo_mini = max(1, round(r / 2))

    def dist(a, b):
        return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3

    for i, b in enumerate(_fluxo(arquivo, ['-an', '-vf', f'fps={r},scale={w}:{h}', '-pix_fmt', 'rgb24'], 'rawvideo', w * h * 3)):
        if len(b) < w * h * 3:
            break
        q = Image.frombytes('RGB', (w, h), b)
        if fila:
            d = ImageChops.difference(q, fila[-1])
            d1.append(sum(ImageStat.Stat(d).mean) / 3)
            area.append(sum(d.convert('L').histogram()[18:]) / (w * h))
        else:
            d1.append(0.0)
            area.append(0.0)
        dw.append(dist(q, fila[0]) if len(fila) == janela else 0.0)
        fila.append(q)
        if i % passo_mini == 0:
            minis.append((i / r, q.resize((max(1, w // 3), max(1, h // 3)))))
    if not d1:
        falhar(f'nao saiu nenhum quadro de {arquivo}.')
    return r, d1, (area, dw), minis


def _mediana(v):
    return statistics.median(v) if v else 0.0


def detectar(r, d1, medidas):
    """tres listas. cortes: troca seca de quase todo o quadro (so eles separam planos). movimentos: area grande
    mudando por 0,3 s ou mais (camera, transicao). eventos: mudanca localizada (algo entra, a interface muda)."""
    area, dw = medidas
    n = len(d1)
    cortes, quadros = [], set()
    for i in range(1, n):
        viz = max(d1[max(1, i - 3):i] + d1[i + 1:i + 4], default=0.0)
        if area[i] >= 0.3 and (d1[i] >= max(12.0, 2.0 * viz) or d1[i] >= max(60.0, 1.3 * viz)):
            t = i / r
            quadros.add(i)
            if t > 0.1 and (not cortes or t - cortes[-1] >= JUNTO):
                cortes.append(round(t, 3))

    def perto_de_corte(a, b):
        return any(a - JUNTO < c < b + JUNTO for c in cortes)

    trechos, ini, fim = [], None, None
    for i in range(1, n):
        if area[i] >= 0.12 and i not in quadros:
            if ini is not None and i - fim > 3:
                trechos.append((ini, fim))
                ini = None
            ini, fim = i if ini is None else ini, i
    if ini is not None:
        trechos.append((ini, fim))
    movimentos = [{'inicio': round(a / r, 3), 'fim': round((b + 1) / r, 3)} for a, b in trechos if (b - a + 1) / r >= JUNTO]
    meia, um = round(0.2 * r), max(1, round(r))
    for i in range(n):                                       # transicao gradual: quase nada por quadro, muito em 0,4 s
        v = dw[i]
        if v < 26 or v < max(dw[max(0, i - um // 2):i + um // 2 + 1]) or v < 1.6 * _mediana(dw[max(0, i - 2 * um):i + 2 * um]):
            continue
        a, b = max(0.0, (i - 2 * meia) / r), i / r
        if max(d1[max(0, i - 2 * meia):i + 1]) < 12 and not perto_de_corte(a, b) \
                and all(b < m['inicio'] - JUNTO or a > m['fim'] + JUNTO for m in movimentos):
            movimentos.append({'inicio': round(a, 3), 'fim': round(b, 3)})
    movimentos.sort(key=lambda m: m['inicio'])

    eventos = []
    for i in range(1, n):
        antes = area[max(1, i - 5):i]
        if area[i] < 0.02 or area[i] < 3 * _mediana(antes) + 0.015:
            continue
        t = i / r
        if perto_de_corte(t, t) or any(m['inicio'] - JUNTO < t < m['fim'] + JUNTO for m in movimentos):
            continue
        if not eventos or t - eventos[-1] >= JUNTO:
            eventos.append(round(t, 3))
    return {'cortes': cortes, 'movimentos': movimentos, 'eventos': eventos}


def _cores(imgs, n=4):
    if not imgs:
        return []
    w, h = imgs[0].size
    faixa = Image.new('RGB', (w * len(imgs), h))
    for i, im in enumerate(imgs):
        faixa.paste(im, (w * i, 0))
    q = faixa.quantize(n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    total = faixa.width * faixa.height
    return [{'cor': '#%02X%02X%02X' % tuple(pal[i * 3:i * 3 + 3]), 'parte': round(c / total, 2)} for c, i in sorted(q.getcolors(), reverse=True)]


# ------------------------------------------------------------------ audio
def _medir_audio(arquivo):
    """energia (rms) e forca de ataque a cada ~20 ms. numpy: fluxo espectral; sem ele: variacao de energia."""
    try:
        import numpy as np
    except ImportError:
        np = None
    rms, ataque, resto, ant = [], [], b'', None
    for bloco in _fluxo(arquivo, ['-vn', '-ac', '1', '-ar', str(SR), '-c:a', 'pcm_s16le'], 's16le', PASSO * 2 * 500):
        dados = resto + bloco
        n = len(dados) // (PASSO * 2)
        resto = dados[n * PASSO * 2:]
        if not n:
            continue
        if np is not None:
            x = np.frombuffer(dados[:n * PASSO * 2], dtype='<i2').astype('float32').reshape(n, PASSO) / 32768
            e = np.sqrt((x ** 2).mean(axis=1))
            esp = np.log1p(20 * np.abs(np.fft.rfft(x * np.hanning(PASSO), 512, axis=1)))
            junto = np.vstack([esp[:1] if ant is None else ant, esp])
            ant = esp[-1:]
            rms += e.tolist()
            ataque += np.maximum(0, np.diff(junto, axis=0)).sum(axis=1).tolist()
        else:
            x = array.array('h', dados[:n * PASSO * 2])
            for i in range(n):
                e = math.sqrt(sum(v * v for v in x[i * PASSO:(i + 1) * PASSO:2]) / (PASSO / 2)) / 32768
                lg = math.log1p(200 * e)
                ataque.append(max(0.0, lg - (ant if ant is not None else lg)))
                ant = lg
                rms.append(e)
    return rms, ataque


def batidas(ataque, taxa=SR / PASSO):
    """(bpm, tempos das batidas, metodo, clareza 0-1). librosa se existir; senao autocorrelacao + programacao dinamica."""
    n = len(ataque)
    if n < taxa * 4 or max(ataque, default=0) <= 0:
        return None, [], 'sem audio suficiente', 0.0
    janela = int(taxa / 2)
    soma, acum = [0.0], 0.0
    for v in ataque:
        acum += v
        soma.append(acum)
    o = [max(0.0, ataque[i] - (soma[min(n, i + janela)] - soma[max(0, i - janela)]) / (min(n, i + janela) - max(0, i - janela))) for i in range(n)]
    esc = math.sqrt(sum(v * v for v in o) / n) or 1.0
    o = [v / esc for v in o]
    amostra = o[:int(taxa * 120)]                           # o andamento sai dos primeiros 2 min
    m = len(amostra)

    def corr(lag):
        return sum(amostra[i] * amostra[i - lag] for i in range(lag, m)) / (m - lag)

    lags = range(int(taxa * 60 / 200), int(taxa * 60 / 60) + 2)
    ac = {lg: corr(lg) for lg in lags if lg < m}
    if not ac:
        return None, [], 'sem audio suficiente', 0.0
    suave = {lg: ac.get(lg - 1, 0) * .5 + ac[lg] + ac.get(lg + 1, 0) * .5 for lg in ac}
    melhor = max(suave, key=lambda lg: suave[lg] * math.exp(-0.5 * (math.log2(60 * taxa / lg / 120) / 0.9) ** 2))
    a, b, c = suave.get(melhor - 1, 0), suave[melhor], suave.get(melhor + 1, 0)
    periodo = melhor + (0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0)
    media = sum(amostra) / m                                # sem tirar a media, qualquer ruido parece ter andamento
    clareza = round(min(1.0, max(0.0, (ac[melhor] - media ** 2) / (sum(v * v for v in amostra) / m - media ** 2 or 1))), 2)
    try:
        import librosa
        import numpy as np
        _, q = librosa.beat.beat_track(onset_envelope=np.asarray(o, dtype='float32'), sr=SR, hop_length=PASSO, bpm=60 * taxa / periodo)
        ts = [round(float(i) / taxa, 3) for i in q]
        metodo = 'librosa'
    except ImportError:
        p = max(2, int(round(periodo)))
        custo = {d: -100 * math.log(d / periodo) ** 2 for d in range(max(1, p // 2), p * 2 + 1)}
        nota, volta = o[:], [-1] * n
        for i in range(n):
            val, de = 0.0, -1
            for d, c_ in custo.items():
                if i >= d and nota[i - d] + c_ > val:
                    val, de = nota[i - d] + c_, i - d
            nota[i] += val
            volta[i] = de
        i = max(range(max(0, n - p * 2), n), key=nota.__getitem__)
        ts = []
        while i >= 0:
            ts.append(round(i / taxa, 3))
            i = volta[i]
        ts.reverse()
        metodo = 'aproximada (energia; instale librosa para mais precisao)'
    return round(60 * taxa / periodo, 1), ts, metodo, clareza


def _db(v):
    if not v:
        return -90.0
    return round(20 * math.log10(max(math.sqrt(sum(x * x for x in v) / len(v)), 3e-5)), 1)


# ------------------------------------------------------------------ tiras
def quadro_em(arquivo, t, altura=None, largura=None):
    """um quadro do video no segundo t, sem deformar; None se nao houver quadro ali"""
    vf = f'scale={largura}:-2' if largura else f'scale=-2:{altura or 360}'
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'q.png'                           # png: o jpg do ffmpeg recusa alguns videos (faixa de cor)
        rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, t):.3f}', '-i', arquivo, '-frames:v', '1', '-vf', vf, out])
        return Image.open(out).convert('RGB') if out.exists() else None


def fonte_tira(tam=18):
    from .desenho import fonte
    return fonte('Poppins-Medium.ttf', tam)


def _tira(arquivo, inf, marcas, saida):
    """marcas: [(t, comeca_plano, ...)]. Grade com o segundo de cada quadro; a faixa amarela marca inicio de plano."""
    w, h = inf['largura'], inf['altura']
    ch = 360 if h >= w else 220
    cw = max(2, round(ch * w / h))
    col = max(2, min(8, len(marcas), 2000 // (cw + 8)))
    lin = math.ceil(len(marcas) / col)
    img = Image.new('RGB', (col * (cw + 8) + 8, lin * (ch + 36) + 8), (22, 22, 26))
    d = ImageDraw.Draw(img)
    for i, (t, novo, *_) in enumerate(marcas):
        q = quadro_em(arquivo, t, altura=ch)
        x, y = 8 + (i % col) * (cw + 8), 8 + (i // col) * (ch + 36)
        if q:
            img.paste(q.resize((cw, ch)), (x, y))           # mesma proporcao do original: so arredondamento
        if novo:
            d.rectangle([x, y + ch, x + cw, y + ch + 4], fill=(255, 205, 60))
        d.text((x + 2, y + ch + 8), f'{t:.2f}s', font=fonte_tira(), fill=(235, 235, 240))
    img.save(saida, quality=86)
    return saida


def _marcas(planos, a, b):
    """[(t, comeca_plano, numero)]: todo plano que aparece no bloco, um quadro no comeco e mais um a cada ~1,5 s"""
    out = []
    for p in planos:
        s, e = max(a, p['inicio']), min(b, p['fim'])
        if e <= s:
            continue
        k = max(1, int(math.ceil((e - s) / 1.5)))
        out += [(s + min(0.02, (e - s) / 3) + i * (e - s) / k, i == 0 and p['inicio'] >= a, p['n']) for i in range(k)]
    return out


def _paginas(marcas, por=POR_TIRA):
    return [marcas[i:i + por] for i in range(0, len(marcas), por)]


# ------------------------------------------------------------------ decupar um video
CAMPOS = ['camadas (fundo, assunto, interface, texto, cursor, particula)', 'o que entra e como', 'transicao', 'midia externa usada', 'som', 'por que funciona']


def decupar_um(arquivo, destino, bloco=BLOCO_PADRAO, palavras=None, ouvir=True):
    """grava em 'destino'. Monta tudo ao lado antes: se falhar, o que havia fica intacto; o que havia e guardado
    em versoes/<k>/ e a ficha (DECUPAGEM.md) nunca e escrita por cima."""
    arquivo, destino = Path(arquivo).resolve(), Path(destino)
    if not arquivo.exists():
        falhar(f'nao achei o video: {arquivo}')
    inf = info(arquivo)
    dur = round(inf['duracao'], 3)
    if palavras:
        palavras = voz.ler_palavras_externas(palavras)
        if max((w.get('f', w['i']) for w in palavras), default=0) > dur + 1.5:
            falhar(f'as palavras passam do fim do video ({dur:.1f}s): os tempos sao de outro arquivo.')
    destino.mkdir(parents=True, exist_ok=True)
    if any(x.is_symlink() for x in (destino, destino / 'versoes', *(destino / 'versoes').glob('*'))):
        falhar(f'ha um link simbolico dentro de {destino}; apague o link antes de decupar.')
    with tempfile.TemporaryDirectory(prefix='.novo-', dir=destino) as tmp:
        dados = _decupar(arquivo, inf, dur, Path(tmp), destino, bloco, palavras, ouvir)
        velhos = [p for p in (destino / 'decupagem.json', *destino.glob('tira-*.jpg')) if p.exists()]
        if velhos:
            (destino / 'versoes').mkdir(exist_ok=True)
            k = 1
            while (destino / 'versoes' / str(k)).exists():
                k += 1
            (destino / 'versoes' / str(k)).mkdir()
            for v in velhos:
                v.replace(destino / 'versoes' / str(k) / v.name)
        for novo in Path(tmp).iterdir():
            novo.replace(destino / novo.name)
    md = destino / 'DECUPAGEM.md'
    try:
        md.open('x').close()
    except FileExistsError:
        md = reservar(destino, 'DECUPAGEM.{n}.md', inicio=2)
    md.write_text(_markdown(dados), encoding='utf-8')
    d = dados
    diga(f'\n{arquivo.name}: {dur:.1f}s · {d["proporcao"]} · {len(d["cortes"])} cortes, {len(d["movimentos"])} movimentos, {len(d["eventos"])} eventos'
         f' · plano mediano {d["plano_mediano"]}s' + (f' · ~{d["bpm"]:.0f} bpm{"" if d["batida"] == "confirmada" else " (hipotese)"}' if d['bpm'] else '')
         + (f' · {len(d["palavras"])} palavras' if d['palavras'] else ' · sem transcricao'))
    diga(f'  medidas: {destino / "decupagem.json"}')
    diga(f'  preencher olhando as tiras: {md}')
    for b in d['blocos']:
        for t in b['tiras']:
            diga(f'  tira {b["n"]}: {t}')
    return dados


def _decupar(arquivo, inf, dur, tmp, destino, bloco, palavras, ouvir):
    r, d1, medidas, minis = _medir_imagem(arquivo, inf)
    achados = detectar(r, d1, medidas)
    cortes, movimentos, eventos = achados['cortes'], achados['movimentos'], achados['eventos']
    marcos = [(0.0, 'inicio')] + [(c, 'corte') for c in cortes if c >= JUNTO and dur - c >= 0.15]
    rms, ataque = _medir_audio(arquivo) if inf['audio'] else ([], [])
    taxa = SR / PASSO
    bpm, bat, metodo, clareza = batidas(ataque) if rms else (None, [], 'video sem audio', 0.0)
    confirmada = bool(bat) and clareza >= CLAREZA
    if not palavras and ouvir and inf['audio']:
        with tempfile.TemporaryDirectory() as t2:
            wav = Path(t2) / 'a.wav'
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', arquivo, '-vn', '-ac', '1', '-ar', '16000', wav])
            palavras = voz.ouvir_whisper(wav)
    palavras = palavras or []

    planos = []
    for i, (a, tipo) in enumerate(marcos):
        b = marcos[i + 1][0] if i + 1 < len(marcos) else dur
        ims = [m for t, m in minis if a <= t < b] or [min(minis, key=lambda x: abs(x[0] - a))[1]]
        planos.append({'n': i + 1, 'inicio': round(a, 2), 'fim': round(b, 2), 'dur': round(b - a, 2), 'entra_por': tipo,
                       'cores': _cores(ims[:40]), 'volume_db': _db(rms[int(a * taxa):int(b * taxa) + 1]) if rms else None,
                       'palavras': ' '.join(w['p'] for w in palavras if a <= w['i'] < b),
                       'batida_no_corte': (i > 0 and min(abs(a - x) for x in bat) <= 0.12) if confirmada else None})

    tam = bloco if dur > 180 or bloco < BLOCO_PADRAO else dur
    faixas = [[i * tam, min(dur, (i + 1) * tam)] for i in range(max(1, math.ceil(dur / tam - 0.02)))]
    faixas[-1][1] = dur
    blocos = []
    for k, (a, b) in enumerate(faixas, 1):
        ds = [min(b, p['fim']) - max(a, p['inicio']) for p in planos if p['fim'] > a and p['inicio'] < b]
        nomes = []
        for j, pagina in enumerate(_paginas(_marcas(planos, a, b) or [(a + 0.02, False, 0)]), 1):
            nome = f'tira-{k:02d}.jpg' if j == 1 else f'tira-{k:02d}-{j}.jpg'
            _tira(arquivo, inf, pagina, tmp / nome)
            nomes.append(str(destino / nome))
        bpm_b, _, _, clar_b = batidas(ataque[int(a * taxa):int(b * taxa) + 1]) if rms else (None, [], '', 0.0)
        blocos.append({'n': k, 'inicio': round(a, 2), 'fim': round(b, 2), 'planos': len(ds), 'plano_mediano': round(_mediana(ds), 2),
                       'cortes': sum(a <= c < b for c in cortes), 'movimentos': sum(a <= m['inicio'] < b for m in movimentos),
                       'eventos': sum(a <= e < b for e in eventos), 'bpm': bpm_b,
                       'batida': 'confirmada' if bpm_b and clar_b >= CLAREZA else 'hipotese',
                       'volume_db': _db(rms[int(a * taxa):int(b * taxa) + 1]) if rms else None,
                       'palavras': sum(a <= w['i'] < b for w in palavras), 'tira': nomes[0], 'tiras': nomes})

    ds = [p['dur'] for p in planos]
    mudancas = sorted(cortes + eventos + [m['inicio'] for m in movimentos])
    seg = [_db(rms[int(s * taxa):int((s + 1) * taxa)]) for s in range(int(math.ceil(dur)))] if rms else []
    dados = {'arquivo': str(arquivo), 'sha': sha(arquivo), 'largura': inf['largura'], 'altura': inf['altura'],
             'proporcao': proporcao(inf['largura'], inf['altura']), 'fps': inf['fps'], 'duracao': round(dur, 2),
             'cortes': cortes, 'movimentos': movimentos, 'eventos': eventos,
             'n_planos': len(planos), 'plano_mediano': round(_mediana(ds), 2), 'plano_mais_curto': min(ds), 'plano_mais_longo': max(ds),
             'primeiro_corte': cortes[0] if cortes else None, 'primeira_mudanca': mudancas[0] if mudancas else None,
             'bpm': bpm, 'batidas': bat, 'batida': ('confirmada' if confirmada else 'hipotese') if bpm else None,
             'batidas_na_entrada': sum(bool(p['batida_no_corte']) for p in planos) if confirmada else None,
             'batida_metodo': metodo, 'batida_clareza': clareza,
             'volume_db': _db(rms) if rms else None, 'volume_por_segundo': seg,
             'palavras': palavras, 'palavras_por_segundo': round(len(palavras) / dur, 2) if palavras else None,
             'planos': planos, 'blocos': blocos}
    gravar(tmp / 'decupagem.json', dados)
    return dados


def _markdown(d):
    if not d['bpm']:
        bat = d['batida_metodo']
    elif d['batida'] == 'confirmada':
        bat = f'~{d["bpm"]:.0f} bpm ({d["batida_metodo"]}; clareza {d["batida_clareza"]}), {d["batidas_na_entrada"]} planos entram na batida'
    else:
        bat = f'hipotese de ~{d["bpm"]:.0f} bpm (clareza {d["batida_clareza"]}, baixa): nao conte corte na batida a partir dela'
    out = [f'# Decupagem: {Path(d["arquivo"]).name}', '', '## Medido pelo motor (nao altere)', '',
           f'- {d["duracao"]}s · {d["largura"]}x{d["altura"]} ({d["proporcao"]}) · {d["fps"]} fps',
           f'- {d["n_planos"]} planos · mediano {d["plano_mediano"]}s · de {d["plano_mais_curto"]}s a {d["plano_mais_longo"]}s · primeira mudanca em {d["primeira_mudanca"]}s',
           f'- {len(d["cortes"])} cortes (separam planos), {len(d["movimentos"])} movimentos e {len(d["eventos"])} eventos dentro dos planos',
           f'- Batida: {bat}', f'- Volume medio: {d["volume_db"]} dBFS',
           f'- Fala: {d["palavras_por_segundo"] or "sem transcritor; leia a legenda nas tiras ou passe --palavras"}' + (' palavras/s' if d['palavras_por_segundo'] else ''),
           '', 'Cores e volume sao medidos; camadas, entradas e o motivo sao preenchidos por quem dirige, plano a plano.',
           'Movimento e evento sao medidas aproximadas: confira nas tiras.']
    for b in d['blocos']:
        out += ['', f'## Bloco {b["n"]}: {b["inicio"]}s a {b["fim"]}s ({b["planos"]} planos, mediano {b["plano_mediano"]}s, '
                    f'{b["movimentos"]} movimentos, {b["eventos"]} eventos)', '',
                'Tiras: ' + ', '.join(f'`{Path(t).name}`' for t in b['tiras']), '',
                '| plano | inicio | dur | entra por | cores | dB | fala | ' + ' | '.join(CAMPOS) + ' |', '|' + '---|' * (7 + len(CAMPOS))]
        for p in d['planos']:
            if p['fim'] > b['inicio'] and p['inicio'] < b['fim']:
                cores = ' '.join(c['cor'] for c in p['cores'][:3])
                out.append(f'| {p["n"]} | {p["inicio"]} | {p["dur"]} | {p["entra_por"]} | {cores} | {p["volume_db"]} | {p["palavras"].replace("|", "/")} |' + '  |' * len(CAMPOS))
    out += ['', '## Sintese (preencha)', '', '- O que acontece no primeiro segundo:', '- O que se repete (a gramatica do estilo):',
            '- Quantas camadas vivas por vez:', '- Uma acao a cada quantos segundos:', '- Materiais reais que aparecem:', '- O que faz a pessoa ficar ate o fim:']
    return '\n'.join(out) + '\n'


def referencia(pasta):
    """o video de referencia escolhido para o projeto, ou None"""
    rel = ler(Path(pasta) / 'referencia.json', padrao={}).get('arquivo')
    if not rel:
        return None
    no_projeto(pasta, rel)
    arq = Path(pasta) / rel
    return arq if arq.exists() else None


def cortes(video, limiar):
    """os segundos em que a imagem troca de uma vez"""
    r = rodar(['ffmpeg', '-v', 'info', '-i', video, '-vf', f"select='gt(scene,{limiar})',showinfo", '-an', '-f', 'null', '-'], verificar=False)
    return [float(x) for x in re.findall(r'pts_time:([\d.]+)', r.stderr.decode(errors='replace'))]


def escolher_referencia(pasta, video):
    if dentro(video, pasta):
        rel = video.resolve().relative_to(pasta.resolve()).as_posix()
    else:
        base = no_projeto(pasta, 'referencia', escrita=True)
        base.mkdir(parents=True, exist_ok=True)
        nome, i = base / f'{slug(video.stem)}{video.suffix.lower()}', 2
        while nome.exists() and sha(nome) != sha(video):
            nome, i = base / f'{slug(video.stem)}-{i}{video.suffix.lower()}', i + 1
        if not nome.exists():
            shutil.copy(video, nome)
        rel = f'referencia/{nome.name}'
    gravar(no_projeto(pasta, 'referencia.json', escrita=True), {'arquivo': rel, 'sha': sha(video)})


def decupar(pasta, arquivos=None, bloco=BLOCO_PADRAO, palavras=None, idioma=None, principal=False):
    """um resultado por video: referencia/decupagem/<nome>/; os videos do proprio projeto, saida/decupagem/<nome>/"""
    pasta = Path(pasta)
    pasta = Path(pasta).resolve()
    if idioma:
        os.environ['NEX_IDIOMA'] = idioma
    arquivos = [Path(a) for a in (arquivos or [])]
    if not arquivos:
        arquivos = [p for p in sorted((pasta / 'referencia').glob('*')) if p.suffix.lower() in VIDEOS]
    if not arquivos:
        falhar('nao ha video para decupar. Passe o arquivo:  nex.py decupar <projeto> <video>')
    if palavras and len(arquivos) > 1:
        falhar('--palavras vale para um video por vez.')
    if bloco < 10:
        falhar('--bloco precisa ser de pelo menos 10 segundos.')
    usados, out = set(), []
    for a in arquivos:
        if not a.is_file():
            falhar(f'nao achei o video: {a}')
        nosso = dentro(a, pasta / 'saida') or dentro(a, pasta / 'estudio')
        raiz = no_projeto(pasta, 'saida/decupagem' if nosso else 'referencia/decupagem', escrita=True)
        marca = sha(a)
        nome, i = slug(a.stem), 2
        while nome in usados or (not nosso and ler(raiz / nome / 'decupagem.json', padrao={}).get('sha', marca) != marca):
            nome, i = f'{slug(a.stem)}-{i}', i + 1
        usados.add(nome)
        destino = no_projeto(pasta, (raiz / nome).relative_to(Path(os.path.realpath(pasta))).as_posix(), escrita=True)
        out.append(decupar_um(a, destino, bloco, palavras))
        if not nosso and (principal or not referencia(pasta)):
            escolher_referencia(pasta, a)
    return out


def ultima(pasta):
    """a decupagem mais recente do projeto, ou None"""
    ps = sorted((Path(pasta) / 'referencia' / 'decupagem').glob('*/decupagem.json'), key=lambda p: p.stat().st_mtime)
    return ler(ps[-1]) if ps else None

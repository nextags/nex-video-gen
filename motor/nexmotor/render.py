"""Linha do tempo e render: roteiro.json + tempos.json (+ estilo.json, + audio) -> quadros -> mp4."""
import math
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw

from . import cenas, temas
from .desenho import Din, caixa, colar, fonte, lim, palavra_img, suave
from .util import (A, FPS, L, SEG_BASE, SEG_LADO, SEG_TOPO, Erro, diga, duracao, falhar, gravar, ler, norm, precisa,
                   rodar)

CAUDA = 0.7            # segundos de respiro depois da ultima palavra
ANTECIPA = 0.10        # a imagem chega um pouco antes da palavra
SAIDA = 0.18           # duracao da saida de uma cena


class Filme:
    def __init__(self, pasta, formato=None, legendas=None):
        self.pasta = Path(pasta)
        rot = ler(self.pasta / 'roteiro.json')
        tp = ler(self.pasta / 'tempos.json', padrao={})
        if not tp:
            falhar('falta o tempos.json. Rode antes:  nex.py sincronizar <projeto>   '
                   '(ou com --estimar para uma previa sem voz)')
        if len(tp.get('blocos', [])) != len(rot.get('blocos', [])):
            falhar('o roteiro mudou depois da sincronizacao (numero de blocos diferente). '
                   'Rode de novo:  nex.py sincronizar <projeto>')
        brief = ler(self.pasta / 'brief.json', padrao={})
        nome = formato or rot.get('formato') or brief.get('formato') or 'impacto'
        from . import anim
        if str(nome).startswith('extra:'):
            falhar(f'o formato "{nome}" e de um motor extra: produza nele (nex.py motor onde {str(nome)[6:]}) e registre com  nex.py importar-video.')
        if nome in anim.ESTUDIOS:
            falhar(f'o formato "{nome}" e de estudio (animacao escrita cena a cena). Use:  nex.py estudio <projeto> {anim.ESTUDIOS[nome]}, '
                   f'depois  estudio-fotos  e  estudio-render. Para ver o roteiro em texto animado, passe --formato limpo.')
        estilo = ler(self.pasta / 'estilo.json', padrao={})
        if not formato and estilo.get('base'):
            nome = estilo['base']
        self.t = temas.aplicar_estilo(temas.tema(nome), estilo)
        if legendas is None:
            legendas = rot.get('legendas')
        if legendas is not None:
            self.t['legenda'] = bool(legendas)
        self.avisos = []
        self.blocos = []
        n = len(rot['blocos'])
        for i, (b, tb) in enumerate(zip(rot['blocos'], tp['blocos'])):
            nb = dict(b)
            nb['n'] = i + 1
            nb['palavras'] = tb.get('palavras', [])
            nb['inicio'] = 0.0 if i == 0 else max(0.0, tb['inicio'] - ANTECIPA)
            self.blocos.append(nb)
        for i, nb in enumerate(self.blocos):
            nb['fim'] = self.blocos[i + 1]['inicio'] if i + 1 < n else tp['duracao'] + CAUDA
            if nb['fim'] - nb['inicio'] < 0.35:
                self.avisos.append(f'bloco {nb["n"]} dura so {nb["fim"] - nb["inicio"]:.2f}s: rapido demais para ler. '
                                   f'Junte com o bloco vizinho.')
        self.dur = self.blocos[-1]['fim']
        self.qualidade_tempos = tp.get('qualidade', '?')
        self.els = [cenas.montar(b, self.t, self.avisos, self.pasta) for b in self.blocos]
        self.fundos = [temas.pintar_fundo(self.t, i) for i in range(n)]
        self.globais = [Din(self._barra)]
        if self.t['legenda']:
            self.trechos = self._trechos()
            self.globais.append(Din(self._legenda))

    # ----- elementos globais
    def _barra(self, q, t, a, dx, dy):
        w = L - 2 * 110
        trilho = caixa(w, 8, 4, self.t['borda'])
        colar(q, trilho, 110, 1462)
        cheio = caixa(w, 8, 4, self.t['destaque'] if self.t['id'] != 'pop' else '#FFFFFF')
        colar(q, cheio, 110, 1462, corte=lim(t / self.dur))

    def _trechos(self):
        """agrupa as palavras faladas em pedacos de ate 3 palavras para a legenda"""
        out = []
        for b in self.blocos:
            atual = []
            for p in b['palavras']:
                txt = ''.join(x['p'] for x in atual)
                if atual and (len(atual) >= 3 or len(txt) + len(p['p']) > 16 or p['i'] - atual[-1]['f'] > 0.45
                              or atual[-1]['p'][-1:] in '.!?…:'):
                    out.append(atual)
                    atual = []
                atual.append(p)
            if atual:
                out.append(atual)
        return out

    def _legenda(self, q, t, a, dx, dy):
        tr = next((x for x in self.trechos if x[0]['i'] - 0.05 <= t < x[-1]['f'] + 0.22), None)
        if not tr:
            return
        nome, peso = 'Poppins-Bold.ttf', None
        tam = 58
        f = fonte(nome, tam, peso)
        esp = f.getlength(' ')
        larg = sum(f.getlength(p['p']) for p in tr) + esp * (len(tr) - 1)
        sobe, desce = f.getmetrics()
        x, y = L / 2 - larg / 2, 1345 - (sobe + desce) / 2
        colar(q, caixa(larg + 64, sobe + desce + 30, 28, '#000000', alfa=215), x - 32, y - 15)
        viva = self.t['destaque'] if temas.luminancia(self.t['destaque']) > 0.5 else '#FFD400'
        for p in tr:
            ativa = p['i'] - 0.03 <= t
            img, m = palavra_img(p['p'], nome, tam, viva if (ativa and t < p['f'] + 0.05) else '#FFFFFF', peso)
            colar(q, img, x - m, y - m, 1.0 if ativa else 0.55)
            x += f.getlength(p['p']) + esp

    # ----- um quadro
    def indice(self, t):
        for i, b in enumerate(self.blocos):
            if t < b['fim']:
                return i
        return len(self.blocos) - 1

    def quadro(self, t):
        i = self.indice(t)
        b = self.blocos[i]
        q = self.fundos[i].copy()
        alfa, dx = 1.0, 0.0
        tr = self.t['transicao']
        if tr != 'corte' and i < len(self.blocos) - 1 and t > b['fim'] - SAIDA:
            p = (t - (b['fim'] - SAIDA)) / SAIDA
            alfa = 1 - suave(p)
            dx = -160 * p * p if tr == 'desliza' else 0.0
        dy = -12 * lim((t - b['inicio']) / max(b['fim'] - b['inicio'], 0.1))      # deriva lenta: nada fica parado
        for e in self.els[i]:
            e.desenhar(q, t, alfa, dx, dy)
        for g in self.globais:
            g.desenhar(q, t)
        return q

    def tempos_de_conferencia(self):
        """um instante por bloco, com a cena ja montada (85% do bloco)"""
        return [b['inicio'] + (b['fim'] - b['inicio']) * 0.85 for b in self.blocos]


# ------------------------------------------------------------------ saidas
def folha(quadros, saida, colunas=None, rotulos=None):
    """folha de contato: os quadros lado a lado, com a area segura das redes marcada em vermelho"""
    tw, th = 270, 480
    k = tw / L
    colunas = colunas or min(len(quadros), 6)
    linhas = math.ceil(len(quadros) / colunas)
    img = Image.new('RGB', (colunas * (tw + 10) + 10, linhas * (th + 44) + 10), (24, 24, 28))
    d = ImageDraw.Draw(img)
    f = fonte('Poppins-Medium.ttf', 20)
    for i, q in enumerate(quadros):
        x, y = 10 + (i % colunas) * (tw + 10), 10 + (i // colunas) * (th + 44)
        img.paste(q.resize((tw, th), Image.LANCZOS), (x, y))
        d.rectangle([x + SEG_LADO * k, y + SEG_TOPO * k, x + (L - SEG_LADO) * k, y + SEG_BASE * k], outline=(255, 60, 60), width=2)
        if rotulos:
            d.text((x + 4, y + th + 8), rotulos[i], font=f, fill=(230, 230, 235))
    Path(saida).parent.mkdir(parents=True, exist_ok=True)
    img.save(saida, quality=88)
    return saida


def quadros(pasta, tempos=None, formato=None):
    """fotos de conferencia, sem render completo"""
    fm = Filme(pasta, formato)
    tempos = tempos or fm.tempos_de_conferencia()
    fora = [x for x in tempos if x < 0 or x > fm.dur]
    if fora:
        falhar(f'tempo(s) fora do video ({fm.dur:.1f}s): {fora}')
    out = Path(pasta) / 'saida' / 'quadros'
    out.mkdir(parents=True, exist_ok=True)
    for velho in out.glob('q_*.jpg'):
        velho.unlink()
    imgs = []
    for x in tempos:
        q = fm.quadro(x)
        q.save(out / f'q_{x:06.2f}.jpg', quality=90)
        imgs.append(q)
    sufixo = f'-{formato}' if formato else ''
    fl = folha(imgs, Path(pasta) / 'saida' / f'folha-previa{sufixo}.jpg', rotulos=[f'{x:.1f}s' for x in tempos])
    diga(f'{len(imgs)} quadros em {out}')
    diga(f'folha: {fl}')
    for av in fm.avisos:
        diga('AVISO:', av)
    return fl, fm.avisos


def _sfx(caminho, instantes, dur, sr=48000):
    """um 'tic' curto e discreto em cada troca de cena, feito em codigo"""
    n = int(dur * sr)
    buf = [0.0] * n
    for t0 in instantes:
        i0 = int(t0 * sr)
        for k in range(int(0.07 * sr)):
            if i0 + k < n:
                env = math.exp(-k / (0.012 * sr))
                buf[i0 + k] += 0.5 * env * math.sin(2 * math.pi * (620 + 500 * env) * k / sr)
    with wave.open(str(caminho), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v)) * 32767)) for v in buf))


def mixar(fm, trilha=None, sfx=False):
    """voz + trilha baixa + tics -> saida/mix.wav. Sem voz, a faixa sai muda (previa)."""
    pasta = fm.pasta
    out = pasta / 'saida' / 'mix.wav'
    out.parent.mkdir(parents=True, exist_ok=True)
    voz = pasta / 'audio' / 'voz.wav'
    entradas, filtros, rot = [], [], []
    if voz.exists():
        entradas += ['-i', voz]
        filtros.append(f'[{len(rot)}:a]loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad[v]')
        rot.append('[v]')
    if trilha:
        if not Path(trilha).exists():
            falhar(f'trilha nao encontrada: {trilha}')
        entradas += ['-stream_loop', '-1', '-i', trilha]
        filtros.append(f'[{len(rot)}:a]aresample=48000,volume={0.10 if voz.exists() else 0.5},afade=t=in:d=0.4,'
                       f'afade=t=out:st={max(0, fm.dur - 0.8):.2f}:d=0.8[m]')
        rot.append('[m]')
    if sfx:
        arq = pasta / 'saida' / 'sfx.wav'
        _sfx(arq, [b['inicio'] for b in fm.blocos[1:]], fm.dur)
        entradas += ['-i', arq]
        filtros.append(f'[{len(rot)}:a]volume=0.35[s]')
        rot.append('[s]')
    if not rot:
        rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', f'{fm.dur:.3f}', out])
        return out, False
    fc = ';'.join(filtros) + ';' + ''.join(rot) + f'amix=inputs={len(rot)}:duration=longest:normalize=0,alimiter=limit=0.95[a]'
    rodar(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', fc, '-map', '[a]', '-t', f'{fm.dur:.3f}',
           '-ar', '48000', '-ac', '2', out])
    return out, voz.exists()


def renderizar(pasta, formato=None, rascunho=False, trilha=None, sfx=False, saida=None, legendas=None):
    precisa('ffmpeg', 'ffprobe')
    fm = Filme(pasta, formato, legendas)
    pasta = Path(pasta)
    nome = saida or (f'video-{fm.t["id"]}.mp4' if formato else 'video.mp4')
    out = pasta / 'saida' / (('rascunho-' + nome) if rascunho else nome)
    out.parent.mkdir(parents=True, exist_ok=True)
    mix, tem_voz = mixar(fm, trilha, sfx)
    total = int(round(fm.dur * FPS))
    vf = ['-vf', 'scale=540:960:flags=bilinear'] if rascunho else []
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{L}x{A}', '-r', str(FPS), '-i', '-',
           '-i', str(mix), '-map', '0:v:0', '-map', '1:a:0', *vf, '-c:v', 'libx264', '-preset',
           'veryfast' if rascunho else 'medium', '-crf', '27' if rascunho else '18', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', str(out)]
    diga(f'renderizando {out.name}: {fm.dur:.1f}s, {total} quadros, formato {fm.t["id"]}'
         f'{" (rascunho 540x960)" if rascunho else ""} ...')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for n in range(total):
            proc.stdin.write(fm.quadro(n / FPS).tobytes())
            if n and n % (FPS * 5) == 0:
                diga(f'  {n / FPS:.0f}s de {fm.dur:.0f}s')
        proc.stdin.close()
    except BrokenPipeError:
        pass
    erro = proc.stderr.read().decode(errors='replace')
    if proc.wait() != 0 or not out.exists():
        falhar(f'o ffmpeg nao conseguiu gravar o video:\n{erro[-1500:]}')
    tc = fm.tempos_de_conferencia()
    fl = folha([fm.quadro(x) for x in tc], pasta / 'saida' / (out.stem + '.folha.jpg'), rotulos=[f'{x:.1f}s' for x in tc])
    rel = {'video': str(out), 'folha': str(fl), 'duracao': round(duracao(out), 2), 'formato': fm.t['id'],
           'com_voz': tem_voz, 'tempos': fm.qualidade_tempos, 'avisos': fm.avisos, 'rascunho': rascunho}
    gravar(pasta / 'saida' / (out.stem + '.render.json'), rel)
    diga(f'pronto: {out}')
    diga(f'folha de conferencia: {fl}')
    if not tem_voz:
        diga('AVISO: sem audio/voz.wav, o video saiu sem voz (previa).')
    for av in fm.avisos:
        diga('AVISO:', av)
    return rel


def conferir(pasta, arquivo=None):
    """QA do mp4 final: tamanho, duracao, tela preta, tela parada, volume"""
    precisa('ffmpeg', 'ffprobe')
    pasta = Path(pasta)
    v = Path(arquivo) if arquivo else pasta / 'saida' / 'video.mp4'
    if not v.exists():
        falhar(f'nao achei {v}. Renderize antes:  nex.py render <projeto>')
    info = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate',
                  '-of', 'csv=p=0', v]).stdout.decode().strip().split(',')
    w, h = int(info[0]), int(info[1])
    dur = duracao(v)
    r = rodar(['ffmpeg', '-v', 'info', '-i', v, '-vf', 'blackdetect=d=0.4:pix_th=0.06,freezedetect=n=-60dB:d=2.5',
               '-af', 'volumedetect', '-f', 'null', '-'], verificar=False).stderr.decode(errors='replace')
    pretos = r.count('black_start')
    parados = r.count('freeze_start')
    vol = next((float(x.split('mean_volume:')[1].split('dB')[0]) for x in r.splitlines() if 'mean_volume:' in x), None)
    render = ler(pasta / 'saida' / (v.stem + '.render.json'), padrao={})
    itens = [
        ('1080x1920 (vertical)', w == 1080 and h == 1920, f'{w}x{h}'),
        ('duracao entre 8 e 90 s', 8 <= dur <= 90, f'{dur:.1f}s'),
        ('sem trecho de tela preta', pretos == 0, f'{pretos} trecho(s)'),
        ('sem tela parada por mais de 2,5 s', parados == 0, f'{parados} trecho(s)'),
        ('tem voz (volume medio acima de -35 dB)', vol is not None and vol > -35, f'{vol} dB' if vol is not None else 'sem audio'),
        ('nenhum texto estourou a tela', not render.get('avisos'), f'{len(render.get("avisos", []))} aviso(s)'),
        ('legenda sincronizada de verdade (nao estimada)', render.get('tempos') in ('alinhamento', 'whisper', 'palavras'),
         str(render.get('tempos', '?'))),
    ]
    diga(f'\nQA de {v.name}')
    ok = True
    for nome, passou, det in itens:
        diga(f'  [{"ok" if passou else "!!"}] {nome}: {det}')
        ok = ok and passou
    for av in render.get('avisos', []):
        diga('       -', av)
    gravar(pasta / 'saida' / (v.stem + '.qa.json'), {'ok': ok, 'itens': [{'item': a, 'passou': bool(b), 'valor': c} for a, b, c in itens]})
    diga('\nRESULTADO:', 'tudo certo' if ok else 'ha pontos para olhar (marcados com !!)')
    return ok


DEMO = {'blocos': [
    {'parte': 'hook', 'fala': 'Seu anúncio não é ruim. Ele só começa errado.', 'cena': 'titulo',
     'tela': 'Seu anúncio *não* é ruim', 'rotulo': 'Tráfego pago'},
    {'parte': 'body', 'fala': 'Três coisas matam um vídeo nos dois primeiros segundos.', 'cena': 'lista',
     'titulo': 'O que mata seu vídeo', 'itens': ['Demora pra dizer o *assunto*', 'Frase que precisa reler', 'Zero curiosidade']},
    {'parte': 'body', 'fala': 'Antes você explicava. Depois você mostra.', 'cena': 'comparacao',
     'antes': {'titulo': 'Antes', 'texto': 'Oi gente, hoje eu vim falar de...'},
     'depois': {'titulo': 'Depois', 'texto': 'Você perde *R$ 300* por dia nesse erro'}},
    {'parte': 'cta', 'fala': 'Comenta quero que eu te mando o modelo.', 'cena': 'cta', 'tela': 'Comenta *QUERO*',
     'botao': 'Quero o modelo', 'sub': 'Mando no seu direct'}]}


def galeria(destino):
    """gera as imagens de escolha de formato: formatos/<id>.jpg e formatos/galeria.jpg"""
    import tempfile

    from . import voz
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    fq = fonte('Poppins-Bold.ttf', 34)
    fp = fonte('Poppins-Medium.ttf', 21)
    tw, th = 270, 480
    capa = Image.new('RGB', (len(temas.ORDEM) * (tw + 16) + 16, 2 * (th + 12) + 150), (18, 18, 22))
    d = ImageDraw.Draw(capa)
    with tempfile.TemporaryDirectory() as tmp:
        for k, nome in enumerate(temas.ORDEM):
            p = Path(tmp) / nome
            p.mkdir()
            gravar(p / 'roteiro.json', dict(DEMO, formato=nome))
            voz.sincronizar(p, estimar=True, quieto=True)
            fm = Filme(p)
            qs = [fm.quadro(x) for x in fm.tempos_de_conferencia()]
            folha(qs, destino / f'{nome}.jpg', colunas=4, rotulos=['hook', 'lista', 'comparacao', 'cta'])
            x = 16 + k * (tw + 16)
            d.text((x, 14), f'{k + 1}. {fm.t["nome"]}', font=fq, fill=(255, 255, 255))
            d.text((x, 62), f'formato: {nome}', font=fp, fill=(160, 160, 172))
            capa.paste(qs[0].resize((tw, th), Image.LANCZOS), (x, 110))
            capa.paste(qs[1].resize((tw, th), Image.LANCZOS), (x, 110 + th + 12))
    capa.save(destino / 'galeria.jpg', quality=90)
    diga(f'galeria: {destino / "galeria.jpg"}')
    return destino / 'galeria.jpg'

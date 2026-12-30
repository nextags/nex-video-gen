"""Midia do motor sob medida: extrai os quadros de um video (e o recorte da pessoa) antes do render.

Recorte: no Mac, pelo Vision (motores/sob-medida/kit/recorta.swift, compilado na primeira vez).
Em outro sistema nao ha recortador embutido: passe --mascara mascara.mp4 (branco = pessoa, mesmo tamanho e fps)
ou aponte NEX_RECORTADOR para um comando com {entrada} e {saida}."""
import hashlib
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
from pathlib import Path

from .decupagem import info
from .projeto import achar
from .util import RAIZ, anotar, diga, escrever, falhar, guardar_editado, ler, no_projeto, precisa, rodar, sha, slug, soma, trocando_pasta

KIT = RAIZ / 'motores' / 'sob-medida' / 'kit'


def web_de(projeto):
    """pasta web/ onde a midia vai: a do proprio caminho (estudio solto) ou a do estudio sob medida do projeto"""
    p = achar(projeto)
    est = p if (p / 'web').is_dir() else p / 'estudio' / 'sobmedida'
    if not (est / 'web').is_dir():
        falhar('abra o estudio antes:  nex.py estudio <projeto> sobmedida')
    return est / 'web'


def _mascara(video, saida):
    externo = os.environ.get('NEX_RECORTADOR')
    if externo:
        rodar([x.replace('{entrada}', str(video)).replace('{saida}', str(saida)) for x in shlex.split(externo)])
    elif sys.platform == 'darwin' and shutil.which('swiftc'):
        bin_ = Path(tempfile.gettempdir()) / f'nex-recorta-{os.getuid()}-{int((KIT / "recorta.swift").stat().st_mtime)}'
        if not bin_.exists():
            diga('compilando o recortador (so na primeira vez) ...')
            rodar(['swiftc', '-O', KIT / 'recorta.swift', '-o', bin_])
        r = rodar([bin_, video, saida, shutil.which('ffmpeg')])
        diga(r.stdout.decode(errors='replace').strip())
    else:
        falhar('o recorte automatico so existe no Mac (Vision; precisa do Xcode Command Line Tools: xcode-select --install).\n'
               'Em outro sistema: gere uma mascara (branco = pessoa) com o recortador que voce tiver e passe  --mascara mascara.mp4,\n'
               'ou defina NEX_RECORTADOR="comando {entrada} {saida}".')
    if not Path(saida).exists():
        falhar('o recortador terminou sem gerar a mascara')


def preparar(projeto, video, ident=None, recorte=False, mascara=None, manter=None, largura=None, trocar=False):
    precisa('ffmpeg', 'ffprobe')
    video = Path(video).resolve()
    if not video.exists():
        falhar(f'video nao encontrado: {video}')
    web = web_de(projeto)
    ident = slug(ident or video.stem)
    final = no_projeto(web.parent, f'web/midia/{ident}', escrita=True)
    marca = sha(video)
    if final.exists() and not trocar and ler(final / 'meta.json', padrao={}).get('fonte') != marca:
        falhar(f'a midia "{ident}" ja existe e veio de outro video. Use outro id, ou --trocar para substituir.')
    with trocando_pasta(final, r'(f|p)/\d{5}\.\w+|meta\.json|audio\.wav', trocar, antiga=(final / 'meta.json').exists()) as dest:
        _quadros(video, dest, recorte, mascara, manter, largura, marca)
    m = catalogar(achar(projeto), web)[ident]
    diga(f'midia "{ident}" pronta: {m["n"]} quadros {m["w"]}x{m["h"]}{", com recorte" if recorte else ""}'
         f'{", com o audio do clipe (som: false na cena descarta)" if m["audio"] else ""} em {final}')
    return final


def catalogar(pasta, web):
    """atualiza midia/midia.js com tudo o que ha em midia/ (e as caixas de rosto e mao de quem veio em camadas)"""
    todos = {}
    for d in sorted((web / 'midia').glob('*/meta.json')):
        if not d.parent.name.startswith('.'):
            caixas = ler(d.parent / 'caixas.json', padrao={}).get('quadros')
            todos[d.parent.name] = {**ler(d), **({'caixas': caixas} if caixas else {})}
    return gravar_catalogo(pasta, web / 'midia' / 'midia.js', todos)


def gravar_catalogo(pasta, arq, novos, modelo='window.MIDIA=%s;'):
    """grava o midia.js sem perder o que veio de outro lugar (o importador 3D, a mao). Se algo escrito ali fosse mudar e nao foi o motor
    que escreveu, a versao da pessoa fica guardada ao lado"""
    arq, antes = no_projeto(pasta, arq, escrita=True), {}
    velho = arq.read_text(encoding='utf-8') if arq.exists() else None
    if velho is not None:
        m = re.fullmatch(r'\s*window\.MIDIA\s*=\s*(?:Object\.assign\(window\.MIDIA\s*\|\|\s*\{\},\s*)?(\{.*\})\s*\)?\s*;?\s*', velho, re.S)
        try:
            antes = json.loads(m[1]) if m else None
        except ValueError:
            antes = None
    todos = {**{k: v for k, v in (antes or {}).items() if (arq.parent / k).is_dir()}, **novos}
    texto = modelo % json.dumps(todos)
    if texto != velho:
        if velho is not None and (antes is None or any(todos.get(k) != v for k, v in antes.items())):
            guardar_editado(pasta, arq)
        anotar(pasta, escrever(arq, texto))
    return todos


REFAZER = 'nex.py pessoa cenario <projeto> --camadas'


def corte_atual(projeto):
    """a assinatura da fala cortada que vale agora (montagem e base); None se a base nao acompanha a montagem"""
    p = Path(projeto)
    b, fala = ler(p / 'pessoa' / 'base.json', padrao={}), (p if (p / 'mapa.json').exists() else p / 'longo') / 'fala' / 'montagem.json'
    if not b or not fala.is_file() or b.get('montagem') != soma(fala):
        return None
    return hashlib.sha256(json.dumps([b['montagem'], b.get('chaves')]).encode()).hexdigest()[:16]


def conferir_corte(projeto, web=None):
    """para se a pessoa em camadas (a do projeto, ou a que ja esta no estudio) e de um corte anterior da fala: a boca sairia trocada"""
    p = Path(projeto)
    cam = ler((web / 'midia' / 'pessoa' if web else p / 'pessoa' / 'camadas') / 'meta.json', padrao={}).get('camadas')
    if not cam or not (p / 'pessoa' / 'base.json').exists():                    # sem a base (apagada para liberar espaco) nao ha com o que comparar
        return
    if not cam.get('corte'):
        diga(f'AVISO: as camadas da pessoa sao de antes da conferencia de corte. Se a fala mudou depois delas, refaca:  {REFAZER}')
    elif cam['corte'] != corte_atual(p):
        falhar(f'a pessoa em camadas e de um corte anterior da fala, e a boca sairia fora da voz. Refaca as camadas:  {REFAZER}')


def por_camadas(projeto, web, trocar=False):
    """leva pessoa/camadas/ (nex pessoa cenario --camadas) para o estudio, como a midia "pessoa". Devolve False se nao levou"""
    de = Path(projeto) / 'pessoa' / 'camadas'
    meta = ler(de / 'meta.json', padrao={})
    if not meta.get('camadas'):
        return False
    final = no_projeto(projeto, web / 'midia' / 'pessoa', escrita=True)
    atual = ler(final / 'meta.json', padrao={})
    if final.exists() and not atual.get('camadas') and not trocar:
        diga('AVISO: o estudio ja tem uma midia "pessoa" que nao veio das camadas, e ela ficou como estava. Para usar as camadas, tire midia/pessoa do estudio e rode de novo.')
        return False
    if atual.get('versao') != meta['versao']:
        with trocando_pasta(final, r'(f|p|sala)/\d{5}\.\w+|(meta|caixas)\.json|audio\.wav', trocar, antiga=(final / 'meta.json').exists()) as dest:
            for f in sorted(de.glob('p/*.webp')) + sorted(de.glob('sala/*.jpg')) + [de / 'caixas.json', de / 'meta.json']:
                alvo = dest / f.relative_to(de)
                alvo.parent.mkdir(exist_ok=True)
                try:
                    os.link(f, alvo)
                except OSError:
                    shutil.copy(f, alvo)
    for f in [*KIT.glob('*.js'), *KIT.glob('*.css')]:                             # o estudio pode ser de antes desta peca do kit
        alvo = no_projeto(projeto, web / 'kit' / f.name, escrita=True)
        if not alvo.exists():
            alvo.parent.mkdir(exist_ok=True)
            shutil.copy(f, alvo)
    catalogar(projeto, web)
    return True


def falta_na_pagina(web):
    """as linhas que o index.html do estudio ainda nao tem para usar NEX.naSala; a pagina e da pessoa, entao so dizemos"""
    pagina = web / 'index.html'
    if (web / 'cena3d').is_dir() or not pagina.exists():                         # no 3D a pessoa entra por p.pessoa
        return []
    html = re.sub(r'<!--.*?-->', '', pagina.read_text(encoding='utf-8'), flags=re.S)
    linhas = ['<link rel="stylesheet" href="kit/kit.css">'] + [f'<script src="{x}"></script>' for x in ('midia/midia.js', 'kit/nucleo.js', 'kit/midia.js', 'kit/texto.js', 'kit/lugar.js')]
    return [x for x in linhas if not re.search(r'["\'](\./)?' + re.escape(x.split('"')[-2]) + r'["\'?]', html)]


def dizer_o_que_falta(web):
    falta = falta_na_pagina(web)
    if falta:
        diga(f'o estudio ja estava aberto, e nao mexi na pagina. Para usar NEX.naSala, ponha em {web / "index.html"}, depois de base.js e antes de cenas.js, nesta ordem:')
        for x in falta:
            diga('  ' + x)


def _quadros(video, dest, recorte, mascara, manter, largura, marca):
    (dest / 'f').mkdir()
    inf = info(video)                                   # ja com a rotacao do celular
    w, h, fps = inf['largura'], inf['altura'], inf['fps']
    L = round(min(largura or w, w, 3840, w * 3840 / h) / 2) * 2                     # a resolucao da gravacao: quem fecha o quadro precisa dela inteira
    A = round(h * L / w / 2) * 2
    ritmo = f'fps={fps},'                               # celular grava em taxa variavel: imagem, mascara e meta.json seguem o mesmo relogio
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vf', f'{ritmo}scale={L}:{A}:flags=lanczos', '-q:v', '2', dest / 'f' / '%05d.jpg'])
    quadros = sorted((dest / 'f').glob('*.jpg'))
    if inf['audio']:
        rodar(['ffmpeg', '-v', 'error', '-y', '-i', video, '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0',      # o som que comeca depois da imagem continua depois
               '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', dest / 'audio.wav'])
    if recorte:
        from PIL import Image, ImageChops, ImageDraw, ImageFilter
        with tempfile.TemporaryDirectory() as tmp:
            m = Path(mascara).resolve() if mascara else Path(tmp) / 'mascara.mp4'
            if not mascara:                  # o recortador recebe o video ja girado e em taxa constante: ele nao le a rotacao do celular
                pronto = Path(tmp) / 'pronto.mp4'
                rodar(['ffmpeg', '-v', 'error', '-y', '-i', video, '-an', '-vf', f'{ritmo}scale={L}:{A}:flags=lanczos', '-c:v', 'libx264', '-preset', 'veryfast',
                       '-crf', '8', '-pix_fmt', 'yuv420p', pronto])
                _mascara(pronto, m)
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', m, '-vf', f'{ritmo if mascara else ""}scale={L}:{A}:flags=bicubic,format=gray', Path(tmp) / '%05d.png'])
            tem = len(list(Path(tmp).glob('*.png')))
            if tem < len(quadros) - 2:
                falhar(f'a mascara tem {tem} quadros e o video {len(quadros)}: ela precisa ter a mesma duracao e a mesma taxa do video')
            fixo = None
            if manter:                       # objetos parados na frente da pessoa (ex.: microfone): poligonos em px do video
                fixo = Image.new('L', (L, A), 0)
                d = ImageDraw.Draw(fixo)
                for poli in json.loads(Path(manter).read_text(encoding='utf-8')):
                    d.polygon([(x * L / w, y * A / h) for x, y in poli], fill=255)
                fixo = fixo.filter(ImageFilter.GaussianBlur(1.0))
            (dest / 'p').mkdir()
            for i, q in enumerate(quadros):
                a = Image.open(Path(tmp) / f'{min(i + 1, tem):05d}.png')
                # aperta a borda 1 px e suaviza, para nao levar halo do fundo antigo
                a = a.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
                a = a.point(lambda v: 0 if v < 24 else (255 if v > 232 else int((v - 24) * 255 / 208)))
                if fixo:
                    a = ImageChops.lighter(a, fixo)
                im = Image.open(q).convert('RGB')
                im.putalpha(a)
                im.save(dest / 'p' / f'{q.stem}.webp', quality=93, method=1)
    (dest / 'meta.json').write_text(json.dumps({'fps': fps, 'n': len(quadros), 'w': L, 'h': A, 'pessoa': recorte, 'audio': inf['audio'],
                                              'fonte': marca}), encoding='utf-8')

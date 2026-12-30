"""Amostra: um trecho curto do video com acabamento final, comparado com a referencia, que o usuario aprova
antes do render completo. A aprovacao vale para aquela amostra e para o que a gerou (as falas e cenas do trecho,
a voz, os materiais, o estilo e o som); mudanca fora do trecho nao derruba."""
import hashlib
import json
import os
import random
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

from . import anim, cenas, decupagem, projeto, render, som, temas
from .util import (COR_COMUM, FPS, conferir_video, cor_comum, dentro, diga, duracao, falhar, gravar, ler, no_projeto, perfil, precisa, reservar, rodar,
                   rodar_texto, sha, teto_de_taxa)

MAXIMO = 15.0
GERADOS_AO_RENDER = {'silent.mp4', 'amostra_mudo.mp4', 'PLANO.md', 'CAPTIONS.txt'}
FORA = {'node_modules', 'out', 'seg', 'stills', '.git', '__pycache__'}


# ------------------------------------------------------------------ assinatura: uma so para quem renderiza e quem aprova
# A amostra aprovada e o registro do que a pessoa viu e ouviu. Para saber se ainda vale:
#   1. o que entra no audio e nas opcoes do trecho (voz, trilha, efeitos, clipes, motor, formato, perfil) tem de ser igual;
#   2. a imagem: se nenhum arquivo do projeto mudou, vale; se mudou, o trecho e desenhado de novo e comparado quadro a quadro
#      com o video da amostra. Assim, mudar uma cena fora do trecho nao derruba, e trocar qualquer arquivo de dentro derruba.
def _hash(x):
    return hashlib.sha1(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _soma(pasta, arq):
    """sha do conteudo; arquivo grande fica guardado com tamanho e data para nao ser lido toda vez"""
    arq = Path(arq)
    if not arq.is_file():
        return None
    st = arq.stat()
    if st.st_size < 5_000_000:
        return sha(arq)
    memo = Path(pasta) / 'saida' / '.somas.json'
    d = ler(memo, padrao={})
    chave, marca = str(arq.resolve()), [st.st_size, st.st_mtime_ns]
    if d.get(chave, [None])[:2] != marca:
        d[chave] = marca + [sha(arq)]
        memo.parent.mkdir(parents=True, exist_ok=True)
        gravar(memo, d)
    return d[chave][2]


def _motor_do_projeto(pasta):
    rot = ler(pasta / 'roteiro.json', padrao={})
    fmt = rot.get('formato') or ler(pasta / 'brief.json', padrao={}).get('formato') or 'impacto'
    if fmt in anim.ESTUDIOS:
        return anim.ESTUDIOS[fmt]
    if fmt in anim.formatos_salvos():
        return 'sobmedida'
    if str(fmt).startswith('extra:'):
        return 'extra'
    return 'texto'


def contexto(pasta, motor, formato=None, comp=None, arquivo=None, legendas=None, trilha=None, sfx=None, barra=True):
    """o que identifica um render: quem desenha, em que formato e com que opcoes"""
    pasta = Path(pasta)
    if arquivo:
        motor = 'extra'
    elif motor in temas.TEMAS:
        motor, formato = 'texto', formato or motor
    elif motor != 'texto':
        motor = anim._motor(motor)
    rot = ler(pasta / 'roteiro.json', padrao={})
    return {'motor': motor, 'formato': formato, 'comp': comp if motor == 'desenho' else None, 'legendas': legendas,
            'arquivo': str(Path(arquivo).resolve()) if arquivo else None, 'trilha': str(trilha) if trilha else None, 'sfx': sfx,
            'barra': barra,
            'do_roteiro': rot.get('formato') or ler(pasta / 'brief.json', padrao={}).get('formato') or 'impacto'}


def _filme(pasta, ctx):
    return render.Filme(pasta, ctx['formato'], ctx['legendas'], ctx.get('barra', True))


def _blocos(pasta):
    """[hash de cada bloco] e os tempos (vazio se o roteiro nao esta sincronizado)"""
    bl = ler(pasta / 'roteiro.json', padrao={}).get('blocos') or []
    tp = ler(pasta / 'tempos.json', padrao={}).get('blocos') or []
    return [_hash(b) for b in bl], tp if len(tp) == len(bl) else []


def trecho(pasta, ctx, de, ate):
    """os blocos que aparecem em [de, ate] e onde o trecho comeca dentro deles"""
    ids, tp = _blocos(pasta)
    if ctx['motor'] == 'extra' or not tp:
        return {'blocos': [], 'desloc': de}
    idx = [i for i, t in enumerate(tp) if t['inicio'] < ate and (tp[i + 1]['inicio'] if i + 1 < len(tp) else 1e9) > de] or [len(tp) - 1]
    return {'blocos': [ids[i] for i in idx], 'desloc': round(de - tp[idx[0]]['inicio'], 3)}


def _inicio(pasta, am):
    """onde o trecho aprovado comeca hoje; None se as falas ou cenas dele mudaram"""
    if not am['blocos']:
        return am['desloc']
    ids, tp = _blocos(pasta)
    n = len(am['blocos'])
    i = next((i for i in range(len(ids) - n + 1) if ids[i:i + n] == am['blocos']), None)
    return None if i is None or not tp else tp[i]['inicio'] + am['desloc']


def _voz(pasta, ctx, de, dur):
    """o pedaco exato do audio de fala que o trecho usa"""
    if ctx['motor'] == 'extra':
        arq = Path(ctx['arquivo'])
        if not arq.is_file() or not decupagem.info(arq)['audio']:
            return None
        r = rodar(['ffmpeg', '-v', 'error', '-ss', f'{de:.3f}', '-i', arq, '-t', f'{dur:.3f}', '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', '-'])
        return hashlib.sha1(r.stdout).hexdigest()[:16]
    arq = pasta / 'audio' / 'voz.wav'
    if not arq.exists():
        return None
    try:
        with wave.open(str(arq), 'rb') as w:
            r = w.getframerate()
            w.setpos(min(w.getnframes(), round(de * r)))
            return hashlib.sha1(w.readframes(round(dur * r))).hexdigest()[:16]
    except (wave.Error, EOFError):
        return _soma(pasta, arq)


def _clipes(pasta, ctx):
    """o audio de clipe que o render de hoje usaria (no sob medida, perguntando a pagina)"""
    if ctx['motor'] == 'texto':
        return cenas.sons_dos_clipes(pasta, _filme(pasta, ctx).blocos)
    if ctx['motor'] == 'sobmedida' and (pasta / 'estudio' / 'sobmedida').exists():
        return anim.preparar_render(pasta, 'sobmedida', anim.pasta_estudio(pasta, 'sobmedida'), anim.ambiente())
    return []


def _ouvido(pasta, ctx, de, dur, clipes):
    """as opcoes ja resolvidas e tudo o que se ouve no trecho, com o nome que aparece na mensagem de quem for barrado"""
    externo = ctx['motor'] == 'extra'                       # no video de fora o som vai dentro do MP4
    musica = None if externo else som.trilha_do_projeto(pasta, ctx['trilha'])[0]
    efeitos, bib = [], None
    if not externo and (som.opcoes(pasta)['sfx'] if ctx['sfx'] is None else ctx['sfx']):
        bib = som.biblioteca(pasta)
    if bib:
        for ini, corte, arq, volume, pan in som.escolher(som.eventos(pasta), bib, 1e9):
            if de - 1 <= ini < de + dur:
                efeitos.append([round(ini - de, 2), round(corte, 2), _soma(pasta, arq), round(volume, 3), pan])
    lugar = None if externo else som.ambiente(pasta)
    formato = None
    if ctx['motor'] == 'texto':
        fm = _filme(pasta, ctx)
        formato = [fm.t['id'], bool(fm.t['legenda']), ctx.get('barra', True)]
    elif not externo:
        formato = [ctx['do_roteiro']]
    p = perfil(pasta)
    return {'o motor': ctx['motor'], 'o formato': formato, 'a composicao': ctx['comp'], 'o perfil': [p['proporcao'], p['legenda']],
            'a voz': _voz(pasta, ctx, de, dur), 'a trilha': [_soma(pasta, musica), som.volume_da_trilha(pasta)] if musica else None,
            'o som ambiente': [_soma(pasta, lugar[0]), lugar[1]] if lugar else None,
            'os efeitos sonoros': efeitos,
            'o som de um clipe': [[round(c['t'] - de, 1), round(c['dur'], 1), round(c.get('ini', 0), 2), round(c['vel'], 2), bool(c.get('rep')),
                                   _soma(pasta, c['arq'])] for c in clipes if c['t'] < de + dur and c['t'] + c['dur'] > de]}


def _fontes(pasta, ctx):
    """soma de todo arquivo que pode aparecer na imagem (atalho: se nada mudou, nao precisa desenhar de novo)"""
    if ctx['motor'] == 'extra':
        return _soma(pasta, ctx['arquivo'])
    arqs = [pasta / n for n in ('roteiro.json', 'estilo.json', 'brief.json', 'tempos.json')]
    for b in ler(pasta / 'roteiro.json', padrao={}).get('blocos', []):
        if b.get('arquivo'):
            arqs.append(no_projeto(pasta, str(b['arquivo'])))
    est = pasta / 'estudio' / ctx['motor']
    if est.is_dir():
        for raiz, pastas, nomes in os.walk(est):
            pastas[:] = [x for x in pastas if x not in FORA]
            arqs += [Path(raiz) / n for n in nomes if n not in GERADOS_AO_RENDER and not n.endswith('.log')]
    return _hash({str(a.relative_to(pasta)) if pasta in a.parents else str(a): _soma(pasta, a) for a in arqs})


def _mudo(pasta, ctx, de, ate, tmp):
    """desenha o trecho, sem som: a mesma funcao para a amostra e para conferir a aprovacao.
    Devolve (video, segundos a pular no comeco dele, clipes com som)."""
    motor = ctx['motor']
    if motor == 'extra':
        conferir_video(ctx['arquivo'])
        return Path(ctx['arquivo']), de, []
    if motor == 'texto':
        render.exigir_vertical(pasta)
        fm = _filme(pasta, ctx)
        if de >= fm.dur:
            falhar(f'o trecho comeca depois do fim do video ({fm.dur:.1f}s)')
        out = Path(tmp) / 'mudo.mp4'
        _mudo_texto(pasta, de, min(ate, fm.dur), out, fm)
        return out, 0.0, cenas.sons_dos_clipes(pasta, fm.blocos)
    out, clipes = _mudo_estudio(pasta, motor, de, ate, ctx['comp'])
    return out, 0.0, clipes


def _quadros(video, pular, dur):
    r = rodar(['ffmpeg', '-v', 'error', '-ss', f'{pular:.3f}', '-i', video, '-t', f'{dur:.3f}', '-an', '-vf', 'fps=10,scale=180:320,format=rgb24',
               '-f', 'rawvideo', '-'])
    n = 180 * 320 * 3
    return [r.stdout[i:i + n] for i in range(0, len(r.stdout) - n + 1, n)]


def _imagem_mudou(amostra_mp4, novo, pular, dur):
    """segundo (dentro do trecho) do primeiro quadro diferente, ou None"""
    a, b = _quadros(amostra_mp4, 0, dur), _quadros(novo, pular, dur)
    for i, (x, y) in enumerate(zip(a, b)):
        r, g, bl = ImageChops.difference(Image.frombytes('RGB', (180, 320), x), Image.frombytes('RGB', (180, 320), y)).split()
        d = ImageChops.lighter(ImageChops.lighter(r, g), bl)             # por canal de cor: vermelho e verde tem a mesma luz
        if sum(d.histogram()[25:]) > 40:
            return i / 10
    return min(len(a), len(b)) / 10 if abs(len(a) - len(b)) > 1 else None


def diferenca(pasta, am, ctx):
    """None se a amostra 'am' ainda representa o que seria renderizado com 'ctx'; senao, o que mudou"""
    pasta = Path(pasta).resolve()
    video = no_projeto(pasta, am['video'])
    if not video.exists() or sha(video) != am['sha']:
        return f'o arquivo da amostra {am["n"]} mudou ou sumiu'
    if ctx['motor'] == 'extra' and not Path(ctx['arquivo']).is_file():
        return 'o video de origem sumiu'
    de = _inicio(pasta, am)
    if de is None:
        return 'uma fala ou cena do trecho aprovado mudou'
    dur = am['ate'] - am['de']
    agora = _ouvido(pasta, ctx, de, dur, _clipes(pasta, ctx))
    mudou = [k for k, v in am['ouvido'].items() if agora.get(k) != v]
    if mudou:
        return f'mudou {", ".join(mudou)} em relacao a amostra {am["n"]}'
    if _fontes(pasta, ctx) == am['fontes'] and abs(de - am['de']) < 0.05:
        return None
    diga(f'conferindo se o trecho aprovado (amostra {am["n"]}) continua igual ...')
    with tempfile.TemporaryDirectory() as tmp:
        novo, pular, _ = _mudo(pasta, ctx, de, de + dur, tmp)
        t = _imagem_mudou(video, novo, pular, dur)
    return None if t is None else f'a imagem do trecho aprovado mudou (aos {t:.1f}s da amostra {am["n"]})'


def _feitas(pasta):
    """{n: registro} das amostras do projeto"""
    out = {}
    for p in (Path(pasta) / 'saida').glob('amostra-*.json'):
        d = ler(p, padrao={})
        if isinstance(d, dict) and 'n' in d and 'ouvido' in d:
            out[d['n']] = d
    return out


def _aprovadas(pasta):
    ap = ler(Path(pasta) / 'estado.json', padrao={}).get('aprovado', {}).get('amostra')
    return ap if isinstance(ap, dict) else {}


def problema(pasta, ctx=None):
    """por que o filme nao esta liberado (uma frase), ou None. ctx: o render pedido (None = o da propria amostra)."""
    pasta = Path(pasta)
    ap, feitas = _aprovadas(pasta), _feitas(pasta)
    tipos = perfil(pasta)['tipos_de_cena']
    motivos = []
    for tipo in tipos or sorted(ap, key=lambda t: -ap[t].get('n', 0)) or ['geral']:
        a = ap.get(tipo, {})
        am = feitas.get(a.get('n'))
        de_tipo = f' de "{tipo}"' if tipos else ''
        if a.get('recusada') is not None:
            motivo = f'a amostra {a["n"]}{de_tipo} foi recusada'
        elif not am or am['sha'] != a.get('sha'):
            motivo = f'nao ha amostra aprovada{de_tipo}'
        else:
            motivo = diferenca(pasta, am, ctx or am['ctx'])
        if motivo:
            motivos.append(motivo)
        if not tipos and not motivo:                        # sem tipos declarados, basta uma valida
            return None
        if tipos and motivo:
            return motivo
    return motivos[0] if motivos and not tipos else None


def aprovada(pasta):
    return problema(pasta) is None


def exigir(pasta, sem_amostra=False, **render_):
    """portao do video inteiro: para se nao houver amostra aprovada para exatamente este render"""
    if sem_amostra:
        diga('AVISO: renderizando sem amostra aprovada, a pedido (--sem-amostra).')
        return
    motivo = problema(pasta, contexto(pasta, **render_))
    if motivo:
        falhar(f'parei antes do video inteiro: {motivo}. Rode  nex.py amostra <projeto>  , mostre a pessoa e  nex.py aprovar <projeto> amostra'
               '  (--sem-amostra so se ela pedir para pular).')


def aprovar(pasta, recusar=None, n=None):
    pasta = Path(pasta)
    feitas = _feitas(pasta)
    if n is None:
        n = max(feitas, default=None)
    am = feitas.get(n)
    if not am:
        falhar(f'nao ha a amostra {n}.' if n else 'ainda nao ha amostra. Gere com  nex.py amostra <projeto>  e mostre ao usuario antes de aprovar.')
    if recusar is None:
        video = no_projeto(pasta, am['video'])
        conferir_video(video)
        motivo = diferenca(pasta, am, am['ctx'])
        if motivo:
            falhar(f'nao da para aprovar: {motivo}. Gere outra com  nex.py amostra <projeto>  , mostre a pessoa e aprove essa.')
        est = projeto.registrar(pasta, f'amostra {n} aprovada pelo usuario ({am["tipo"]}, {am["de"]:g}-{am["ate"]:g}s)')
        registro = {'n': n, 'sha': am['sha']}
    else:
        est = projeto.registrar(pasta, f'amostra {n} NAO aprovada: {recusar or "sem motivo anotado"}')
        registro = {'n': n, 'recusada': recusar}
    ap = est.setdefault('aprovado', {}).get('amostra')
    ap = ap if isinstance(ap, dict) else {}
    ap[am['tipo']] = registro
    est['aprovado']['amostra'] = ap
    gravar(pasta / 'estado.json', est)
    if recusar is not None:
        diga('amostra nao aprovada. Ajuste, gere outra e mostre de novo.')
        return
    falta = [t for t in perfil(pasta)['tipos_de_cena'] if t not in ap or 'recusada' in ap[t]]
    diga(f'amostra {n} aprovada.' + (f' Ainda falta aprovar: {", ".join(falta)}.' if falta else ' O video inteiro pode ser renderizado.'))


# ------------------------------------------------------------------ gerar
def _mudo_texto(pasta, de, ate, destino, fm):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
           *cor_comum(), '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', str(destino)]
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err)
        try:
            for n in range(int(round(de * FPS)), int(round(ate * FPS))):
                p.stdin.write(fm.quadro(n / FPS).tobytes())
            p.stdin.close()
        except BrokenPipeError:
            pass
        if p.wait():
            err.seek(0)
            falhar(f'o ffmpeg nao conseguiu gravar a amostra:\n{err.read().decode(errors="replace")[-800:]}')


def _rodar_motor(cmd, cwd, env):
    return rodar_texto(cmd, cwd=cwd, env=env)


def _mudo_estudio(pasta, motor, de, ate, comp):
    est = anim.pasta_estudio(pasta, motor)
    if not est.exists():
        falhar(f'abra o estudio antes:  nex.py estudio <projeto> {motor}')
    env = anim.ambiente()
    clipes = anim.preparar_render(pasta, motor, est, env) or []
    mudo = no_projeto(pasta, f'estudio/{motor}/amostra_mudo.mp4', escrita=True)
    mudo.unlink(missing_ok=True)
    if motor == 'sobmedida':
        cmd = ['node', str(anim.SOB / 'render.mjs'), 'video', mudo.name, '30', '--de', f'{de}', '--ate', f'{ate}', *anim.tamanho(pasta)]
    elif motor == 'cartoon3d':
        cmd = ['node', 'render.mjs', 'video', mudo.name, '30', f'{de}', f'{ate}']
    elif motor == 'palito':
        cmd = ['node', str(anim.ESTILOS / 'stick-figure' / 'engine' / 'tools' / 'render.js'), 'video', mudo.name, f'{de}', f'{ate}']
    else:
        if not comp:
            falhar('diga a composicao do Remotion:  --comp <NomeDaComposicao>')
        cmd = [shutil.which('npx') or 'npx', 'remotion', 'render', 'src/index.ts', comp, mudo.name, '--codec', 'h264', '--crf', '16', '--gl=angle',
               f'--frames={int(round(de * 30))}-{int(round(ate * 30)) - 1}']
        chrome = env.get('CHROME') or anim.chrome_do_sistema()
        if chrome:
            cmd += ['--browser-executable', chrome]
    cmd += anim.args_de_paginas(motor)
    diga(f'renderizando a amostra ({motor}, {de:g}s a {ate:g}s) ...')
    r = _rodar_motor(cmd, cwd=est, env=env)
    if r.returncode != 0 or not mudo.exists():
        falhar('o render da amostra falhou:\n' + (r.stdout + r.stderr)[-1500:])
    anim.avisos_3d(r.stdout)
    saiu = conferir_video(mudo)
    if saiu < ate - de - 0.2:
        falhar(f'a imagem do estudio acaba antes do trecho: saiu {saiu:.1f}s de {ate - de:.1f}s. Ajuste as cenas ou o --ate.')
    return mudo, clipes


def _juntar(video, audio, de, dur, saida, pular=0.0):
    """[de, de+dur] do audio do filme com o video; 'pular' corta o comeco do video"""
    inf = decupagem.info(video)
    ent = ['-ss', f'{pular:.3f}', '-i', video]
    mapa = ['-map', '0:v:0']
    if audio:
        ent += ['-ss', f'{de:.3f}', '-i', audio]
        mapa += ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '256k']
    rodar(['ffmpeg', '-v', 'error', '-y', *ent, *mapa, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', *teto_de_taxa(inf['largura'], inf['altura']),
           *cor_comum(video=video), '-t', f'{dur:.3f}', '-movflags', '+faststart', saida])


def _instantes(video, dur, tmp, n=8):
    """quadros espacados mais 3 em cada entrada rapida (de 0,1 em 0,1 s)"""
    r, d1, areas, _ = decupagem._medir_imagem(video, decupagem.info(video))
    achados = decupagem.detectar(r, d1, areas)
    entradas = sorted(achados['cortes'] + achados['eventos'] + [m['inicio'] for m in achados['movimentos']])[:6]
    ts = [dur * (i + 0.5) / n for i in range(n)]
    ts += [t + k / 10 for t in entradas for k in range(3)]
    out = []
    for t in sorted(t for t in ts if 0 <= t < dur - 0.03):
        if not out or t - out[-1] > 0.05:
            out.append(round(t, 3))
    return out


def _referencia(pasta, ref):
    if ref:
        return Path(ref)
    r = decupagem.referencia(pasta)
    if r:
        return r
    return next((p for p in sorted((pasta / 'referencia').glob('video.*')) if dentro(p, pasta)), None)


def tiras(pasta, video, n, de, ref=None, ref_de=None):
    """tira da amostra em cima da referencia, a versao as cegas (A/B sorteado) e o video lado a lado"""
    inf = decupagem.info(video)
    dur = inf['duracao']
    ref = _referencia(pasta, ref)
    saidas = {nome: no_projeto(pasta, f'saida/{nome}', escrita=True) for nome in
              (f'amostra-{n}-tira.jpg', f'amostra-{n}-cego.jpg', f'gabarito-amostra-{n}.json', f'amostra-{n}-lado.mp4')}
    with tempfile.TemporaryDirectory() as tmp:
        ts = _instantes(video, dur, tmp)
        nossos = [decupagem.quadro_em(video, t, altura=480) for t in ts]
        cw = round(480 * inf['largura'] / inf['altura'])
        deles = base = None
        if ref:
            dr = decupagem.info(ref)['duracao']
            base = max(0.0, min(de if ref_de is None else ref_de, dr - dur))
            deles = [decupagem.quadro_em(ref, min(dr - 0.05, base + t), altura=480) for t in ts]

        def montar(linhas, arq):
            col = min(len(ts), 10)
            faixas = (len(ts) + col - 1) // col
            img = Image.new('RGB', (col * (cw + 8) + 8, len(linhas) * faixas * 520 + 8), (22, 22, 26))
            d = ImageDraw.Draw(img)
            for j, (rotulo, qs) in enumerate(linhas):
                for i, q in enumerate(qs):
                    x, y = 8 + (i % col) * (cw + 8), 8 + (j * faixas + i // col) * 520
                    if i == 0:
                        d.text((8, y), rotulo, font=decupagem.fonte_tira(22), fill=(255, 210, 80))
                    if q:                                     # mesma celula para os dois, sem deformar
                        img.paste(ImageOps.pad(q, (cw, 480), color=(0, 0, 0)), (x, y + 34))
                    d.text((x + 4, y + 36), f'{ts[i]:.1f}s', font=decupagem.fonte_tira(18), fill=(255, 255, 255), stroke_width=2,
                           stroke_fill=(0, 0, 0))
            img.save(arq, quality=88)
            return arq

        tira = montar([('NOSSO', nossos)] + ([('REFERENCIA', deles)] if deles else []), saidas[f'amostra-{n}-tira.jpg'])
        cego = lado = None
        if deles:
            par = [('nosso', nossos, video, 0.0), ('referencia', deles, ref, base)]
            random.shuffle(par)
            cego = montar([('A', par[0][1]), ('B', par[1][1])], saidas[f'amostra-{n}-cego.jpg'])
            gravar(saidas[f'gabarito-amostra-{n}.json'], {'A': par[0][0], 'B': par[1][0]})
            w = max(2, round(960 * inf['largura'] / inf['altura'] / 2) * 2)
            ent, fil = [], []
            for i, (letra, (_, _, arq, ini)) in enumerate(zip('AB', par)):
                placa = Path(tmp) / f'{letra}.png'
                p = Image.new('RGBA', (56, 56), (0, 0, 0, 200))
                ImageDraw.Draw(p).text((16, 8), letra, font=decupagem.fonte_tira(34), fill=(255, 255, 255))
                p.save(placa)
                ent += ['-ss', f'{ini:.3f}', '-i', arq, '-i', placa]
                fil.append(f'[{2 * i}:v]fps=30,{cor_comum(video=arq)[1]},scale={w}:960:force_original_aspect_ratio=decrease,pad={w}:960:(ow-iw)/2:(oh-ih)/2,setsar=1,'
                           f'tpad=stop_mode=clone:stop_duration={dur:.3f}[v{i}];[v{i}][{2 * i + 1}:v]overlay=12:12[l{i}]')
            lado = saidas[f'amostra-{n}-lado.mp4']
            rodar(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex', ';'.join(fil) + ';[l0][l1]hstack=inputs=2,' + COR_COMUM + '[v]', '-map', '[v]', '-an',
                   '-t', f'{dur:.3f}', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', *cor_comum()[2:], '-movflags', '+faststart', lado])
    return tira, cego, lado, ts


def amostra(pasta, motor=None, de=0.0, ate=6.0, trilha=None, arquivo=None, comp=None, ref=None, ref_de=None, tipo='geral', sfx=None, legendas=None,
            barra=True):
    precisa('ffmpeg', 'ffprobe')
    pasta = Path(pasta)
    de, ate = float(de), float(ate)
    if not 0 <= de < ate:
        falhar('o trecho precisa de 0 <= --de < --ate')
    if ate - de > MAXIMO:
        falhar(f'amostra e um trecho curto (5 a 7 s; no maximo {MAXIMO:g}). Para outro tipo de cena, gere outra amostra.')
    if arquivo and (trilha or sfx):
        falhar('com --arquivo o som vai dentro do MP4: mixe a trilha e os efeitos no motor de fora e tire a amostra do MP4 final '
               '(sem --trilha e --sfx), o mesmo que vai para  importar-video.')
    ctx = contexto(pasta, motor or _motor_do_projeto(pasta), comp=comp, arquivo=arquivo, trilha=trilha, sfx=sfx, legendas=legendas, barra=barra)
    video = reservar(pasta, 'saida/amostra-{n}.mp4')
    n = int(video.stem.split('-')[1])
    pronto = False
    try:
        with tempfile.TemporaryDirectory(dir=video.parent) as tmp:
            tmp = Path(tmp)
            tp = ler(pasta / 'tempos.json', padrao={})
            vz = pasta / 'audio' / 'voz.wav'
            total = max(tp['duracao'] + 0.7 if tp.get('duracao') else 0, duracao(vz) + 0.7 if vz.exists() else 0, ate)
            mudo, pular, clipes = _mudo(pasta, ctx, de, ate, tmp)
            if ctx['motor'] == 'extra':                            # MP4 ja feito por um motor de fora (com o som dele)
                inf = decupagem.info(arquivo)
                audio = arquivo if inf['audio'] else None
            else:
                if ctx['motor'] == 'texto':
                    total = _filme(pasta, ctx).dur
                    ate = min(ate, total)
                audio, _ = som.faixa(pasta, total, trilha, sfx, clipes=clipes)
            _juntar(mudo, audio, de, ate - de, tmp / 'amostra.mp4', pular)
            conferir_video(tmp / 'amostra.mp4')
            reg = {'n': n, 'video': f'saida/{video.name}', 'sha': sha(tmp / 'amostra.mp4'), 'motor': ctx['motor'], 'de': de, 'ate': round(ate, 2),
                   'tipo': tipo, 'ctx': ctx, **trecho(pasta, ctx, de, ate)}
            reg['ouvido'] = _ouvido(pasta, ctx, de, reg['ate'] - de, clipes)
            reg['fontes'] = _fontes(pasta, ctx)
            reg['sfx'] = bool(som.opcoes(pasta)['sfx'])
            gravar(no_projeto(pasta, f'saida/amostra-{n}.json', escrita=True), reg)      # registro e video, juntos
            (tmp / 'amostra.mp4').replace(video)
        pronto = True
    finally:
        if not pronto:
            video.unlink(missing_ok=True)
            (video.parent / f'amostra-{n}.json').unlink(missing_ok=True)
    tira, cego, lado, reg['instantes'] = tiras(pasta, video, n, de, ref, ref_de)
    gravar(no_projeto(pasta, f'saida/amostra-{n}.json', escrita=True), reg)
    projeto.registrar(pasta, f'amostra {n} ({ctx["motor"]}, {tipo}, {de:g}-{ate:g}s)')
    muda = None if arquivo or som.opcoes(pasta)['trilha'] else som.sem_musica(pasta)
    faltam = [] if arquivo else [x for x, ok in (('voz (use uma provisoria e sincronize)', (pasta / 'audio' / 'voz.wav').exists()),
                                                 ('musica de verdade (--trilha)', bool(muda or som.opcoes(pasta)['trilha']))) if not ok]
    diga(f'\namostra {n}: {video}')
    diga(f'tira{" comparada com a referencia" if cego else ""}: {tira}')
    if cego:
        diga(f'as cegas para o critico: {cego} e {lado} (nao mostre ao critico o gabarito-amostra-{n}.json)')
    else:
        diga('sem referencia no projeto: a tira saiu so com o nosso (decupe uma com  nex.py decupar).')
    if muda:
        diga(f'sem musica, como a direcao pede ({muda}).')
    if faltam:
        diga('AVISO: falta para a amostra valer como acabamento final: ' + '; '.join(faltam))
    if not 5 <= ate - de <= 7:
        diga(f'AVISO: a amostra tem {ate - de:.1f}s; o padrao e de 5 a 7 s.')
    diga('Mostre ao usuario e pergunte: avancar, ajustar ou ver outro caminho visual. Com o "avancar":  nex.py aprovar <projeto> amostra')
    return video

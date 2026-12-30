"""Ponte para os motores de animacao (three.js, HyperFrames, Remotion) em motores/.
- rapidos: um estilo pronto, descrito por um JSON pequeno -> mp4 de poucos segundos (graph, low-poly, minecraft...)
- estudio: um filme inteiro escrito cena a cena em codigo (palito, cartoon3d, desenho), com a voz e os tempos do projeto"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import decupagem, midia, som, voz
from .util import (CASA, RAIZ, anotar, carga, conferir_video, cor_comum, diga, duracao, escrever, falhar, gravar, ler, memoria_livre, no_projeto, perfil,
                   pode_gravar, precisa, rodar, rodar_texto, sha, teto_de_taxa, trocando)

MOTORES = RAIZ / 'motores'
ANIM = MOTORES / 'animacao'
KIT = ANIM / 'kit'                                    # so leitura: vem com a skill
ESTILOS = ANIM / 'estilos'
DESENHO = MOTORES / 'desenho'
SOB = MOTORES / 'sob-medida'
CENA3D = MOTORES / 'cena3d'                            # cena com camera, luz e materia: um sob medida que ja abre com o kit 3D
RAPIER = '@dimforge/rapier3d-compat'
DA_SKILL = RAIZ / 'formatos' / 'sob-medida'            # formatos que vem prontos
SALVOS = CASA / 'formatos'                             # formatos que a pessoa salvou
RAPIDOS = {'graph': 'graph', 'grafico-linha': 'graph', 'map-route': 'map-route', 'rota-mapa': 'map-route',
           'breakdown': 'breakdown', 'explodido': 'breakdown', 'minimalistic-graphics': 'minimalistic-graphics',
           'degraus': 'minimalistic-graphics', 'dan-koe': 'dan-koe', 'arvore': 'dan-koe', 'kurzgesagt': 'kurzgesagt',
           'espaco': 'kurzgesagt', 'low-poly': 'low-poly', 'minecraft': 'minecraft', 'blocos': 'minecraft'}
ESTUDIOS = {'palito': 'palito', 'stick-figure': 'palito', 'cartoon-3d': 'cartoon3d', 'cartoon3d': 'cartoon3d',
            'zach-d-films': 'cartoon3d', 'desenho-2d': 'desenho', 'desenho-3d': 'desenho', 'desenho': 'desenho',
            'sobmedida': 'sobmedida', 'sob-medida': 'sobmedida', 'cena3d': 'sobmedida'}               # cena3d: o sob medida que ja abre com o kit 3D
CHROMES = ['/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
           '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
           'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe']


def chrome_do_sistema():
    for c in CHROMES:
        if Path(c).exists():
            return c
    return shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chrome')


def chromium_do_playwright():
    for base in (Path.home() / '.cache' / 'ms-playwright', Path.home() / 'Library' / 'Caches' / 'ms-playwright',
                 Path(os.environ.get('LOCALAPPDATA', '/nao-existe')) / 'ms-playwright'):
        if base.exists() and any((d / 'INSTALLATION_COMPLETE').exists() for d in base.glob('chromium*')):
            return True
    return False


def preparado():
    """onde estao three.js, Playwright, GSAP e a escolha do navegador. Fica na casa do usuario: trocar a versao da skill nao desfaz.
    Quem preparou numa versao antiga, dentro da skill, continua usando aquele ate rodar `preparar` de novo."""
    novo = CASA / 'motores' / f'animacao-{sha(KIT / "package-lock.json")[:12]}'
    return KIT if not (novo / 'ambiente.json').exists() and (KIT / 'ambiente.json').exists() else novo


def modulos(*nomes):
    """a pasta node_modules que tem todos estes pacotes: a do `preparar`, a da skill ou uma do NODE_PATH. None se nenhuma tem"""
    lugares = [preparado() / 'node_modules', KIT / 'node_modules', *(Path(p) for p in os.environ.get('NODE_PATH', '').split(os.pathsep) if p)]
    return next((p for p in lugares if all((p / n).is_dir() for n in nomes)), None)


def gsap():
    no_node = modulos('gsap')
    lugares = [*([Path(os.environ['NEX_GSAP'])] if os.environ.get('NEX_GSAP') else []), preparado() / 'vendor' / 'gsap.min.js', KIT / 'vendor' / 'gsap.min.js', *([no_node / 'gsap' / 'dist' / 'gsap.min.js'] if no_node else [])]
    return next((p for p in lugares if p.exists()), None)


def navegador():
    """(tem navegador, caminho do Chrome quando nao e o Chromium do Playwright)"""
    cfg = ler(preparado() / 'ambiente.json', padrao={})
    ch = os.environ.get('NEX_CHROME') or cfg.get('chrome')
    do_playwright = chromium_do_playwright()
    if not ch and not do_playwright:
        ch = chrome_do_sistema()
    return bool(ch or do_playwright or cfg.get('navegador')), ch


def ambiente():
    """variaveis para os motores acharem o navegador e os pacotes"""
    env, casa = dict(os.environ), preparado()
    env['NEX_KIT'] = str(casa)
    env['NODE_PATH'] = str(modulos('playwright', 'three') or modulos('playwright') or casa / 'node_modules')      # uma pasta so: os motores leem assim
    tres, g = modulos('three'), gsap()
    if tres:
        env['NEX_THREE'] = str(tres / 'three')
    if g:
        env['NEX_GSAP'] = str(g)
    cfg = ler(casa / 'ambiente.json', padrao={})
    ch = navegador()[1]
    if ch:
        env.setdefault('HYPERFRAMES_BROWSER_PATH', ch)
        env.setdefault('CHROME', ch)
        env.setdefault('ANIM_BROWSER', 'chrome')
    if cfg.get('gl') and 'GL' not in env:
        env['GL'] = cfg['gl']
    return env


def pronto():
    return [nome for nome, tem in (('GSAP', gsap()), ('three.js', modulos('three')), ('Playwright', modulos('playwright')), ('navegador', navegador()[0])) if not tem]


GB_POR_PAGINA = 2                                        # folga para uma cena 3D em 1080x1920
CARGA_ALTA = 1.5                                         # tarefas por nucleo: daqui para cima, outra pagina so disputa lugar


def paginas(pedido=None, teto=None):
    """quantas paginas do navegador abrir juntas: o que a pessoa pediu (--paginas ou NEX_PAGINAS) ou o que cabe na memoria livre agora
    (uma so, se o computador ja esta ocupado)"""
    pedido = os.environ.get('NEX_PAGINAS') if pedido is None else pedido
    if pedido not in (None, ''):
        if not str(pedido).isdigit() or int(pedido) < 1:
            falhar('--paginas precisa ser um numero inteiro, 1 ou mais.')
        return int(pedido)
    teto = teto or min(3, max(1, (os.cpu_count() or 3) // 3))
    livre, ocupado = memoria_livre(), carga() > CARGA_ALTA
    n = 1 if ocupado else teto if livre is None else max(1, min(teto, int(livre // GB_POR_PAGINA)))
    if n < teto:
        diga(f'{"computador ocupado com outros programas" if ocupado else f"pouca memoria livre ({livre:.1f} GB)"}: vou desenhar {n} pagina(s) por vez, mais devagar. Para escolher:  --paginas N')
    return n


def args_de_paginas(motor):
    if motor == 'sobmedida':
        return ['--paginas', str(paginas())]
    if motor == 'desenho':                               # o Remotion abre metade dos nucleos, ate 8
        return [f'--concurrency={paginas(teto=min(8, max(1, (os.cpu_count() or 2) // 2)))}']
    return []


def exigir():
    precisa('ffmpeg', 'ffprobe', 'node', 'npm')
    f = pronto()
    if f:
        falhar(f'os motores de animacao ainda nao foram preparados (falta: {", ".join(f)}). Rode uma vez:  nex.py preparar')


def preparar(gl=None):
    """instala three.js, Playwright e GSAP na casa do usuario e acha um navegador. Seguro rodar de novo."""
    precisa('ffmpeg', 'node', 'npm')
    npm = shutil.which('npm')
    casa = CASA / 'motores' / f'animacao-{sha(KIT / "package-lock.json")[:12]}'
    casa.mkdir(parents=True, exist_ok=True)
    for nome in ('package.json', 'package-lock.json'):
        shutil.copy(KIT / nome, casa / nome)
    diga(f'instalando three.js e Playwright em {casa} ...')
    r = rodar_texto([npm, 'install', '--silent', '--no-audit', '--no-fund'], cwd=casa)
    if r.returncode != 0:
        falhar('o npm install falhou (sem internet ou sem acesso ao registro npm?):\n' + r.stderr[-800:])
    (casa / 'vendor').mkdir(exist_ok=True)
    gsap = casa / 'vendor' / 'gsap.min.js'
    if not gsap.exists():
        diga('buscando o GSAP ...')
        subprocess.run([npm, 'install', '--silent', '--no-audit', '--no-fund', '--no-save', 'gsap@3.12.5'], cwd=casa, capture_output=True)
        origem = casa / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js'
        if origem.exists():
            shutil.copy(origem, gsap)
        else:
            falhar('nao consegui baixar o GSAP. Baixe gsap.min.js (versao 3.12) e ponha em ' + str(gsap.parent))
    cfg = {'navegador': None, 'chrome': None}
    if not chromium_do_playwright():
        diga('instalando o Chromium do Playwright (pode levar um minuto) ...')
        subprocess.run([shutil.which('npx'), '--yes', 'playwright', 'install', 'chromium'], cwd=casa, capture_output=True, timeout=900)
    if chromium_do_playwright():
        cfg['navegador'] = 'chromium do playwright'
    ch = os.environ.get('NEX_CHROME') or chrome_do_sistema()
    if not cfg['navegador'] and ch:
        cfg.update(navegador='chrome do sistema', chrome=ch)
    elif ch and not chromium_do_playwright():
        cfg['chrome'] = ch
    if not cfg['navegador']:
        falhar('nao achei navegador: o download do Chromium falhou e nao ha Google Chrome instalado. '
               'Instale o Google Chrome (ou defina NEX_CHROME com o caminho do executavel) e rode  nex.py preparar  de novo.')
    if gl:
        cfg['gl'] = gl
    gravar(casa / 'ambiente.json', cfg)
    diga(f'navegador: {cfg["navegador"]}' + (f' ({cfg["chrome"]})' if cfg['chrome'] else ''))
    diga('aquecendo o HyperFrames (a primeira vez baixa o pacote) ...')
    subprocess.run([shutil.which('npx'), '--yes', 'hyperframes@0.8.34', '--version'], capture_output=True, env=ambiente(), timeout=600)
    diga('motores de animacao prontos: estilos rapidos, palito, cartoon 3D, sob medida e cena 3D.')
    diga('o desenho animado (Remotion) instala os pacotes dele na primeira vez que voce abrir um estudio "desenho".')


# ------------------------------------------------------------------ estilos rapidos
def rapido(pasta, estilo, spec=None, fotos=None, trocar=False):
    """roda o build.py de um estilo rapido. O spec e <projeto>/anim/<nome>.json; o mp4 sai ao lado, ou no "out" do spec."""
    if estilo not in RAPIDOS:
        falhar(f'estilo rapido "{estilo}" nao existe. Estilos: {", ".join(sorted(set(RAPIDOS.values())))}')
    exigir()
    nome = RAPIDOS[estilo]
    pasta = Path(pasta)
    spec = Path(spec) if spec else pasta / 'anim' / f'{nome}.json'
    if not spec.is_absolute() and not spec.exists():
        spec = pasta / spec
    if not spec.exists():
        falhar(f'falta a especificacao {spec}. Escreva o JSON conforme motores/animacao/estilos/{nome}/GUIA.md (secao "Spec").')
    spec = no_projeto(pasta, spec.resolve())
    saida = ler(spec).get('out') or spec.with_suffix('.mp4').name
    if not str(saida).lower().endswith('.mp4'):
        falhar(f'"out" em {spec.name} precisa ser um nome terminado em .mp4 (veio {saida!r}).')
    mp4 = no_projeto(pasta, spec.resolve().parent / saida, escrita=True)
    folha = no_projeto(pasta, mp4.with_suffix('.sheet.jpg'), escrita=True)
    no_projeto(pasta, mp4.with_suffix('.snaps'), escrita=True)
    if not fotos:
        for f in (mp4, folha):
            pode_gravar(pasta, f, trocar)
    cmd = [sys.executable, str(ESTILOS / nome / 'build.py'), str(spec)] + (['--snap', fotos, *(['--trocar'] if trocar else [])] if fotos else [])
    diga(f'construindo {nome} ({"fotos" if fotos else "video"}) ...')
    r = rodar_texto(cmd, env=ambiente())
    saida = (r.stdout + r.stderr).strip()
    if r.returncode != 0:
        falhar(f'o construtor do estilo {nome} falhou:\n{saida[-1500:]}')
    diga(saida[-600:])
    if not fotos and mp4.exists():
        for f in (mp4, folha):
            anotar(pasta, f)
        diga(f'clipe: {mp4} ({duracao(mp4):.1f}s). Para usar dentro do video: cena "clipe" com "arquivo": "{mp4.relative_to(pasta)}"')
    return mp4


# ------------------------------------------------------------------ estudios
def palavras_do_projeto(pasta):
    """as palavras do tempos.json no formato dos motores: [{w, s, e, line}]"""
    tp = ler(Path(pasta) / 'tempos.json', padrao={})
    if not tp:
        falhar('falta o tempos.json: gere/importe a voz e rode  nex.py sincronizar <projeto>  antes de abrir o estudio '
               '(ou  sincronizar --estimar  para planejar sem voz).')
    return [{'w': w['p'], 's': w['i'], 'e': w['f'], 'line': i} for i, b in enumerate(tp['blocos']) for w in b['palavras']], tp


def pasta_estudio(pasta, motor):
    return Path(pasta) / 'estudio' / motor


def para_abrir(formato):
    """o nome que o comando `estudio` pede para este formato"""
    return formato if formato == 'cena3d' else ESTUDIOS[formato]


def _motor(nome):
    if nome not in ESTUDIOS:
        if str(nome).startswith('sob-medida:') or nome in formatos_salvos():
            return 'sobmedida'
        falhar(f'motor "{nome}" nao existe. Motores de estudio: palito, cartoon3d, desenho, sobmedida, cena3d')
    return ESTUDIOS[nome]


def estudio_abrir(pasta, motor, formato=None):
    """copia o exemplo pronto do motor para <projeto>/estudio/<motor>/ e poe la roteiro, voz e tempos"""
    if motor in formatos_salvos():          # nex.py estudio <projeto> dialogo-3d  ==  sobmedida --formato dialogo-3d
        formato = formato or motor
    em_3d = motor == 'cena3d'
    motor = _motor(motor)
    pasta = Path(pasta)
    if motor == 'sobmedida' and not formato and not em_3d:
        formato = ler(pasta / 'roteiro.json', padrao={}).get('formato_salvo')
    est = pasta_estudio(pasta, motor)
    no_projeto(pasta, f'estudio/{motor}/web', escrita=True)
    if motor != 'desenho':
        exigir()
    if motor == 'sobmedida':
        em_3d = em_3d or (est if est.exists() else pasta_formato(formato or '-')).joinpath('web', 'planos').is_dir()
    if em_3d:
        exigir_3d()
    com_pessoa = motor == 'sobmedida' and not (formato or em_3d or est.exists()) and bool(ler(pasta / 'pessoa' / 'camadas' / 'meta.json', padrao={}).get('camadas'))
    ja_aberto = est.exists() and not formato
    if est.exists():
        diga(f'o estudio ja existe ({est}); so atualizei roteiro, voz e tempos.')
    elif motor == 'palito':
        shutil.copytree(ESTILOS / 'stick-figure' / 'engine' / 'template', est)
        for f in (est / 'audio').glob('*'):
            f.unlink()
    elif motor == 'cartoon3d':
        shutil.copytree(ESTILOS / 'zach-d-films' / 'engine', est)
        (est / 'audio').mkdir(exist_ok=True)
        mods = modulos('three', 'playwright') or falhar('o cartoon 3D precisa do three.js e do Playwright na mesma pasta. Rode uma vez:  nex.py preparar')
        try:
            os.symlink(mods, est / 'node_modules', target_is_directory=True)
        except OSError:
            shutil.copytree(mods, est / 'node_modules')
    elif motor == 'sobmedida':
        if formato:
            if formato not in formatos_salvos():
                falhar(f'formato sob medida "{formato}" nao existe. Salvos: {", ".join(formatos_salvos())}')
            shutil.copytree(pasta_formato(formato), est)
        else:
            shutil.copytree(SOB / 'modelo', est)
            if com_pessoa:                                               # nex pessoa cenario --camadas: ja abre com ela na sala
                shutil.copytree(SOB / 'pessoa', est / 'web', dirs_exist_ok=True)
            if em_3d:
                shutil.copy(CENA3D / 'estudio' / 'cenas.js', est / 'web' / 'cenas.js')
        (est / 'web' / 'vendor').mkdir(exist_ok=True)
        (est / 'web' / 'fonts').mkdir(exist_ok=True)
        shutil.copy(gsap(), est / 'web' / 'vendor' / 'gsap.min.js')
        for nome_tres in ('three.module.js', 'three.core.js'):
            tres = modulos('three') / 'three' / 'build' / nome_tres
            if tres.exists():
                shutil.copy(tres, est / 'web' / 'vendor' / nome_tres)
        shutil.copy(SOB / 'modelo' / 'web' / 'base.js', est / 'web' / 'base.js')       # o motor e sempre o atual
        shutil.copytree(SOB / 'kit', est / 'web' / 'kit', dirs_exist_ok=True,           # o kit de edicao tambem
                        ignore=shutil.ignore_patterns('*.swift', '*.md'))
        (est / 'web' / 'midia').mkdir(exist_ok=True)
        if not (est / 'web' / 'midia' / 'midia.js').exists():
            (est / 'web' / 'midia' / 'midia.js').write_text('window.MIDIA={};', encoding='utf-8')
        for f in (RAIZ / 'motor' / 'fontes').glob('*.ttf'):
            if not (est / 'web' / 'fonts' / f.name).exists():
                shutil.copy(f, est / 'web' / 'fonts' / f.name)
    else:
        precisa('node', 'npm', 'ffmpeg')
        shutil.copytree(DESENHO / 'templates' / 'projeto', est)
        for v in ('pisa', 'bridge', 'dumont3d'):
            shutil.copytree(DESENHO / 'templates' / v, est / 'src' / 'videos' / v)
        for f in (DESENHO / 'templates' / 'scripts').glob('*'):
            if not (est / 'scripts' / f.name).exists():
                shutil.copy(f, est / 'scripts' / f.name)
        (est / 'public').mkdir(exist_ok=True)
        diga('instalando Remotion e three.js do desenho animado (uns minutos, so na primeira vez) ...')
        r = rodar_texto([shutil.which('npm'), 'install', '--silent', '--no-audit', '--no-fund'], cwd=est)
        if r.returncode != 0:
            falhar('o npm install do desenho animado falhou:\n' + r.stderr[-800:])
    if em_3d:
        _por_kit_3d(est / 'web')
    estudio_sinc(pasta, motor)
    if ja_aberto and motor == 'sobmedida' and ler(est / 'web' / 'midia' / 'pessoa' / 'meta.json', padrao={}).get('camadas'):
        midia.dizer_o_que_falta(est / 'web')
    if com_pessoa:
        diga('a pessoa ja esta na sala, em web/cenas.js: acrescente na parede, atras dela ou na frente do corpo (kit: motores/sob-medida/kit/LEIA.md, "A pessoa na sala")')
    guia = {'palito': ESTILOS / 'stick-figure' / 'GUIA.md', 'cartoon3d': ESTILOS / 'zach-d-films' / 'GUIA.md', 'desenho': DESENHO / 'GUIA.md',
            'sobmedida': est / 'FORMATO.md' if (est / 'FORMATO.md').exists() else CENA3D / 'LEIA.md' if em_3d else RAIZ / 'skills' / 'nex-recriar' / 'references' / 'motor-sob-medida.md'}[motor]
    diga(f'estudio pronto: {est}')
    diga(f'guia do motor (leia antes de escrever as cenas): {guia}')
    return est


def exigir_3d():
    """os pacotes que o kit de cena 3D usa, na pasta do `preparar`"""
    if not (modulos('three') and modulos(RAPIER)):
        falhar('o kit de cena 3D precisa do three.js e do Rapier. Rode uma vez:  nex.py preparar')
    return modulos('three'), modulos(RAPIER)


def _por_kit_3d(web):
    """poe (ou atualiza) o kit 3D na pagina do sob medida. Os planos que ja existem ficam como estao"""
    if not (web / 'planos').is_dir():                    # o ponto de partida: um plano que roda, no tempo da fala
        shutil.copytree(CENA3D / 'estudio' / 'planos', web / 'planos')
        if not (web / 'filme.js').exists():
            shutil.copy(CENA3D / 'estudio' / 'filme.js', web / 'filme.js')
    r = rodar_texto(['node', CENA3D / 'cena3d.mjs', 'abrir', web], env={**os.environ, 'NODE_PATH': os.pathsep.join(map(str, exigir_3d()))})
    if r.returncode != 0:
        falhar('nao consegui por o kit 3D no estudio:\n' + (r.stdout + r.stderr)[-800:])


def avisos_3d(saida):
    """repete na tela os avisos do kit 3D (peca cortada, estourada, preta, cena escura) e os da pessoa na sala (rosto coberto, vazio no pe)"""
    for x in dict.fromkeys(l for l in saida.splitlines() if l.startswith(('[cena3d]', '[nex]'))):
        diga('AVISO ' + x)


def estudio_sinc(pasta, motor):
    """reescreve no estudio o roteiro, a voz e o tempo de cada palavra a partir do projeto"""
    motor = _motor(motor)
    pasta = Path(pasta)
    est = pasta_estudio(pasta, motor)
    if not est.exists():
        falhar(f'o estudio nao existe. Abra antes:  nex.py estudio <projeto> {motor}')
    no_projeto(pasta, f'estudio/{motor}/web', escrita=True)
    if motor == 'sobmedida':
        midia.conferir_corte(pasta)
    rot = ler(pasta / 'roteiro.json')
    palavras, tp = palavras_do_projeto(pasta)
    falas = [voz.limpo(b.get('fala', '')) for b in rot['blocos']]
    vz = pasta / 'audio' / 'voz.wav'
    gravar(est / 'script.json', falas)
    linhas = [f'# {rot.get("titulo", pasta.name)}', '', f'Duracao da voz: {tp["duracao"]}s · sincronia: {tp.get("qualidade")}', '',
              '| # | parte | inicio | fim | fala | plano (o que se ve) |', '|---|---|---|---|---|---|']
    for i, (b, t) in enumerate(zip(rot['blocos'], tp['blocos'])):
        linhas.append(f'| {i + 1} | {b.get("parte", "")} | {t["inicio"]:.2f} | {t["fim"]:.2f} | {voz.limpo(b.get("fala", ""))} | {b.get("plano", "")} |')
    linhas += ['', '## Tempo de cada palavra', '']
    for i, t in enumerate(tp['blocos']):
        linhas.append(f'{i + 1}. ' + '  '.join(f'{w["p"]}@{w["i"]:.2f}' for w in t['palavras']))
    (est / 'PLANO.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    if motor == 'palito':
        (est / 'audio').mkdir(exist_ok=True)
        if not (est / 'captions.json').exists() or ler(est / 'captions.json', padrao={}) == {'twenty five': '25'}:
            gravar(est / 'captions.json', {})
        gravar(est / 'audio' / 'words_new.json', palavras)
        gravar(est / 'audio' / 'words_ref.json', palavras)
        (est / 'audio' / 'warp.json').unlink(missing_ok=True)
        (est / 'web' / 'words.js').write_text('const WORDS=' + json.dumps(palavras, ensure_ascii=False) + ';', encoding='utf-8')
        (est / 'web' / 'warp.js').write_text('window.WARP=null;', encoding='utf-8')
        if vz.exists():
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', vz, '-ac', '1', '-ar', '44100', est / 'audio' / 'vo.wav'])
    elif motor == 'cartoon3d':
        gravar(est / 'audio' / 'vo.words.json', palavras)
        r = rodar_texto([sys.executable, 'captions.py', 'audio/vo.words.json'], cwd=est)
        if r.returncode or 'CAPTIONS' not in r.stdout:
            falhar('nao consegui montar as legendas; o CAPTIONS.txt anterior ficou como estava:\n' + r.stderr[-600:])
        escrever(est / 'CAPTIONS.txt', r.stdout)
        if vz.exists():
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', vz, '-ac', '1', '-ar', '44100', est / 'audio' / 'vo.wav'])
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', vz, '-c:a', 'aac', '-b:a', '128k', est / 'audio.m4a'])
    elif motor == 'sobmedida':
        (est / 'web' / 'words.js').write_text('window.WORDS=' + json.dumps(palavras, ensure_ascii=False) + ';', encoding='utf-8')
        blocos = [dict(b, inicio=t['inicio'], fim=t['fim'], n=i) for i, (b, t) in enumerate(zip(rot['blocos'], tp['blocos']))]
        dados = {k: v for k, v in rot.items() if k != 'blocos'}
        dados.update(blocos=blocos, duracao=tp['duracao'], brief=ler(pasta / 'brief.json', padrao={}))
        (est / 'web' / 'roteiro.js').write_text('window.ROTEIRO=' + json.dumps(dados, ensure_ascii=False) + ';', encoding='utf-8')
        if midia.por_camadas(pasta, est / 'web'):
            m = ler(pasta / 'pessoa' / 'camadas' / 'meta.json')
            if abs(m['n'] / m['fps'] - tp['duracao']) > .15:
                diga(f'AVISO: a gravacao tem {m["n"] / m["fps"]:.1f} s e a voz do projeto {tp["duracao"]:.1f} s. Para a boca bater, a voz e a da gravacao:  nex.py audio <projeto> pessoa/base.wav')
    else:
        gravar(est / 'public' / 'words.json', palavras)
        if vz.exists():
            shutil.copy(vz, est / 'public' / 'voice.wav')
    diga(f'estudio sincronizado com o projeto: {len(falas)} falas, {len(palavras)} palavras, {tp["duracao"]}s. Plano: {est / "PLANO.md"}')
    if motor == 'cartoon3d':
        diga(f'legendas prontas para colar em src/shots.js (CAPTIONS e DURATION): {est / "CAPTIONS.txt"}')
    if not vz.exists():
        diga('AVISO: ainda nao ha voz; os tempos sao estimados. Rode  estudio-sinc  de novo quando a voz existir.')


def tamanho(pasta):
    """o quadro em que o sob medida desenha: o da proporcao do projeto"""
    p = perfil(pasta)
    return ['--tamanho', f'{p["largura"]}x{p["altura"]}']


def expandir_tempos(tempos):
    """'1.5,3' fica igual; '3.0-4.0' vira uma foto a cada 0,2 s (tira de acao)"""
    out = []
    for parte in str(tempos).split(','):
        if '-' in parte.strip()[1:]:
            a, b = [float(x) for x in parte.split('-', 1)]
            k = a
            while k <= b + 1e-6:
                out.append(round(k, 2)); k += 0.2
        else:
            out.append(float(parte))
    return ','.join(f'{x:g}' for x in out)


def estudio_fotos(pasta, motor, tempos, comp=None):
    tempos = expandir_tempos(tempos)
    motor = _motor(motor)
    est = pasta_estudio(pasta, motor)
    if not est.exists():
        falhar(f'abra o estudio antes:  nex.py estudio <projeto> {motor}')
    env = ambiente()
    if motor == 'palito':
        cmd = ['node', str(ESTILOS / 'stick-figure' / 'engine' / 'tools' / 'render.js'), 'stills', tempos]
        out = est / 'stills'
    elif motor == 'cartoon3d':
        cmd = ['node', 'render.mjs', 'stills', tempos, 'stills']
        out = est / 'stills'
    elif motor == 'sobmedida':
        midia.conferir_corte(pasta, est / 'web')
        out = no_projeto(pasta, f'estudio/{motor}/stills', escrita=True)
        for velha in out.glob('s_*.jpg'):                    # so as fotos do motor; o que mais houver na pasta e da pessoa
            velha.unlink()
        cmd = ['node', str(SOB / 'render.mjs'), 'stills', tempos, 'stills', *tamanho(pasta)]
    else:
        if comp:
            env['COMP'] = comp
        if not env.get('CHROME'):
            env['CHROME'] = chrome_do_sistema() or ''
        if not env['CHROME']:
            falhar('o desenho animado renderiza com o Google Chrome: instale o Chrome ou defina NEX_CHROME com o caminho dele.')
        quadros = ','.join(str(int(round(float(x) * 30))) for x in tempos.split(','))
        (est / 'out' / 'fotos').mkdir(parents=True, exist_ok=True)
        cmd = ['node', 'scripts/bridge-stills.mjs', 'out/fotos/x_', quadros, '0.5']
        out = est / 'out' / 'fotos'
    r = rodar_texto(cmd, cwd=est, env=env)
    saida = (r.stdout + r.stderr).strip()
    erros = [l for l in saida.splitlines() if '[err]' in l or 'Error' in l]
    if r.returncode != 0 or erros or not list(out.glob('*.*')):
        falhar('as fotos falharam; o erro do codigo das cenas esta abaixo:\n' + ('\n'.join(erros) or saida)[-1500:])
    avisos_3d(saida)
    arqs = sorted(out.glob('*.*'), key=lambda p: p.stat().st_mtime)[-len(tempos.split(',')):]
    try:
        from PIL import Image
        from .render import folha
        q = perfil(pasta)
        imgs = [Image.open(a).convert('RGB').resize((q['largura'], q['altura'])) for a in arqs]
        fl = folha(imgs, Path(pasta) / 'saida' / f'folha-estudio-{motor}.jpg', rotulos=[a.stem for a in arqs])
        diga(f'folha das fotos (olhe esta imagem): {fl}')
    except Exception as e:
        diga(f'fotos em {out} (nao consegui montar a folha: {e})')
    return out


def estudio_render(pasta, motor, comp=None, trilha=None, sfx=None, trocar=False, rascunho=False):
    """renderiza o filme do estudio e junta com a voz do projeto -> saida/video.mp4
    rascunho: previa pequena em movimento, com o som -> saida/rascunho.mp4 (nao conta como video final)"""
    from .render import assinaturas
    motor = _motor(motor)
    pasta = Path(pasta)
    est = pasta_estudio(pasta, motor)
    if not est.exists():
        falhar(f'abra o estudio antes:  nex.py estudio <projeto> {motor}')
    env = ambiente()
    clipes = preparar_render(pasta, motor, est, env)
    final = no_projeto(pasta, 'saida/rascunho.mp4' if rascunho else 'saida/video.mp4', escrita=True)
    pode_gravar(pasta, final, trocar)
    mudo = no_projeto(pasta, f'estudio/{motor}/silent.mp4', escrita=True)
    mudo.unlink(missing_ok=True)                 # um render antigo nunca passa por novo
    diga(f'renderizando o filme ({motor}); pode levar alguns minutos ...')
    if motor == 'palito':
        cmd = ['node', str(ESTILOS / 'stick-figure' / 'engine' / 'tools' / 'render.js'), 'video', 'silent.mp4']
    elif motor == 'cartoon3d':
        cmd = ['node', 'render.mjs', 'video', 'silent.mp4', '30']
    elif motor == 'sobmedida':
        cmd = ['node', str(SOB / 'render.mjs'), 'video', 'silent.mp4', '15' if rascunho else '30', *tamanho(pasta)]
    else:
        if not comp:
            falhar('diga a composicao do Remotion:  --comp <NomeDaComposicao>  (a que voce registrou em src/Root.tsx)')
        cmd = [shutil.which('npx'), 'remotion', 'render', 'src/index.ts', comp, 'silent.mp4', '--codec', 'h264', '--crf', '16', '--gl=angle']
        env.setdefault('CHROME', chrome_do_sistema() or '')
        if env.get('CHROME'):
            cmd += ['--browser-executable', env['CHROME']]
    if rascunho and motor == 'sobmedida':                    # menos pixels, menos quadros, sem borrao
        cmd += ['--largura', str(perfil(pasta)['largura'] // 3), '--borrao', '0']
    elif rascunho and motor == 'desenho':
        cmd += ['--scale', '0.3333']
    cmd += args_de_paginas(motor)
    if motor == 'palito':
        # como o make.sh original: os planos sao renderizados em paralelo e depois colados
        import re
        n = len(re.findall(r'SHOTS\.push', (est / 'web' / 'shots.js').read_text(encoding='utf-8')))
        trab = min(n, paginas(os.environ.get('WORKERS'), min(6, os.cpu_count() or 2)))      # um navegador por grupo de planos
        no_projeto(pasta, f'estudio/{motor}/seg', escrita=True).mkdir(exist_ok=True)
        for velho in (est / 'seg').glob('shot_*.mp4'):       # um plano antigo nunca passa por novo
            velho.unlink()
        procs = []
        for w in range(trab):
            ids = ','.join(str(i) for i in range(w, n, trab))
            log = open(est / 'seg' / f'log{w}.txt', 'wb')
            procs.append(subprocess.Popen(['node', cmd[1], 'segments', ids], cwd=est, env=env, stdout=log, stderr=subprocess.STDOUT))
        for pr in procs:
            pr.wait()
        segs = sorted((est / 'seg').glob('shot_??.mp4'))
        if len(segs) != n:
            logs = '\n'.join(f.read_text(encoding='utf-8', errors='replace')[-400:] for f in (est / 'seg').glob('log*.txt'))
            falhar(f'{n - len(segs)} plano(s) nao renderizaram. Erros:\n{logs[-1500:]}')
        (est / 'seg' / 'list.txt').write_text(''.join(f"file '{s_.resolve()}'\n" for s_ in segs), encoding='utf-8')
        rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', est / 'seg' / 'list.txt', '-c', 'copy', mudo])
    else:
        r = rodar_texto(cmd, cwd=est, env=env)
        if r.returncode != 0 or not mudo.exists():
            falhar('o render falhou:\n' + (r.stdout + r.stderr)[-1500:])
        avisos_3d(r.stdout)
    dur = conferir_video(mudo)
    conferir_duracao(pasta, dur)
    voz_sha = voz.a_sincronizada(pasta)                                       # de novo: o desenho demora, e e esta voz que entra no video
    audio, info = som.faixa(pasta, dur, trilha, sfx, clipes=clipes)          # a mesma mixagem da amostra
    p = perfil(pasta)
    if rascunho:
        p = dict(p, largura=p['largura'] // 3, altura=p['altura'] // 3)
    m = decupagem.info(mudo)
    if abs(m['largura'] / m['altura'] - p['largura'] / p['altura']) > 0.02:
        falhar(f'o filme saiu {m["largura"]}x{m["altura"]} e o perfil pede {p["proporcao"]}: ajuste a composicao.')
    w, h = p['largura'], p['altura']
    with trocando(pasta, final, trocar) as out:
        rodar(['ffmpeg', '-v', 'error', '-y', '-i', mudo, '-i', audio, '-map', '0:v:0', '-map', '1:a:0',
               *cor_comum(f'scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1'),
               '-c:v', 'libx264', '-crf', '17', *teto_de_taxa(w, h), '-c:a', 'aac', '-b:a', '256k', '-t', f'{dur:.3f}',
               '-movflags', '+faststart', out])
        conferir_video(out)
        lufs, pico = som.medir(out)
    if not info['voz']:
        diga('AVISO: sem voz no projeto.')
    out = final
    if rascunho:
        diga(f'previa (rascunho, nao e o video final): {out}')
        return out
    tp = ler(pasta / 'tempos.json', padrao={})
    gravar(pasta / 'saida' / 'video.render.json', {'video': str(out), 'duracao': round(duracao(out), 2), 'formato': motor,
                                                  'com_voz': bool(voz_sha), 'voz_sha': voz_sha, 'tempos': tp.get('qualidade', '?'), 'avisos': [],
                                                  'rascunho': False, 'lufs': lufs, 'pico_db': pico, 'vozes': info['vozes'], 'trocas': trocas_da_imagem(pasta, out, tp), **assinaturas(pasta, out)})
    diga(f'pronto: {out} ({duracao(out):.1f}s, {out.stat().st_size / 1e6:.0f} MB, som em {lufs:.1f} LUFS com pico de {pico:.1f} dB)')
    return out


def trocas_da_imagem(pasta, video, tp):
    """em que instante a imagem ja e a de cada parte, para o `campanha --cortar`: a troca de cena mais perto da primeira fala da
    parte. Sem troca seca por ali (a cena e continua), a propria fala."""
    inicio, cortes = {}, decupagem.cortes(video, .2)
    for b, t in zip(ler(Path(pasta) / 'roteiro.json')['blocos'], tp.get('blocos', [])):
        inicio.setdefault(b.get('parte'), t['inicio'])
    antes, out = 0.0, {}
    for parte, fala in inicio.items():
        perto = [c for c in cortes if antes < c and fala - 1 <= c <= fala + .6]
        antes = out[parte] = 0.0 if not out else round(min(perto, key=lambda c: abs(c - fala), default=fala), 3)
    return out


def preparar_render(pasta, motor, est, env):
    """antes de desenhar: recusa o que o motor nao faz e, no sob medida, confere a duracao. Devolve o som dos clipes."""
    if motor not in ('desenho', 'sobmedida'):
        from .render import exigir_vertical
        exigir_vertical(pasta)
    voz.a_sincronizada(pasta)
    if motor != 'sobmedida':
        return []
    midia.conferir_corte(pasta, est / 'web')
    visual, clipes = _eventos_do_formato(pasta, est, env) or (None, [])
    if visual:
        conferir_duracao(pasta, visual)
    return clipes


def conferir_duracao(pasta, visual):
    """imagem e narracao precisam terminar juntas: nada e cortado sem querer"""
    vz = Path(pasta) / 'audio' / 'voz.wav'
    if vz.exists() and abs(visual - duracao(vz)) > 1.5:
        falhar(f'a imagem tem {visual:.1f}s e a narracao {duracao(vz):.1f}s. Ajuste os tempos das cenas (ou rode  estudio-sinc) antes de renderizar.')


def _eventos_do_formato(pasta, est, env):
    """le da pagina a duracao, os clipes com som e o que o formato declara (window.SONS), que vira momentos em
    eventos.json. Um eventos.json escrito ou editado a mao nao e tocado."""
    r = rodar_texto(['node', SOB / 'render.mjs', 'sons', *tamanho(pasta)], cwd=est, env=env)
    if r.returncode != 0:
        falhar('nao consegui ler as cenas:\n' + (r.stdout + r.stderr)[-800:])
    lido = dict(l.split('=', 1) for l in r.stdout.splitlines() if l.startswith(('DUR=', 'SONS=', 'CLIPES=')))
    clipes = [{'arq': no_projeto(pasta, f'estudio/sobmedida/web/midia/{c["id"]}/audio.wav'), 't': c['t'], 'dur': c['dur'], 'ini': c['ini'], 'vel': c['vel']}
              for c in json.loads(lido.get('CLIPES', '[]'))]
    arq, marca = pasta / 'eventos.json', pasta / 'saida' / '.eventos-auto'
    ev = json.loads(lido.get('SONS', '[]'))
    antigo = ler(pasta / 'sons.json', padrao=[]) and not (pasta / 'saida' / '.sons-auto').exists()
    nosso = not arq.exists() or (marca.exists() and marca.read_text(encoding='utf-8').strip() == sha(arq))
    if nosso and not antigo and (ev or arq.exists()):       # lista vazia tambem atualiza o que o motor gerou
        gravar(arq, [{'t': e['t'], 'o_que_acontece': f'momento declarado pelo formato ({e.get("som", "")})', 'som_sugerido': e.get('som', ''),
                      'forca': e.get('ganho', 0.5), 'pan': e.get('pan', 0)} for e in sorted(ev, key=lambda e: e['t'])])
        marca.parent.mkdir(exist_ok=True)
        marca.write_text(sha(arq), encoding='utf-8')
    return float(lido['DUR']) if 'DUR' in lido else None, clipes


def salvar_formato(pasta, nome, trocar=False):
    """guarda o estudio sob medida como um formato reutilizavel, na casa do usuario"""
    from .util import slug
    pasta = Path(pasta)
    est = pasta_estudio(pasta, 'sobmedida')
    if not (est / 'web' / 'cenas.js').exists():
        falhar('nao ha estudio sob medida neste projeto. Abra com  nex.py estudio <projeto> sobmedida')
    nome = slug(nome)
    final = SALVOS / nome
    if (DA_SKILL / nome).exists():
        falhar(f'"{nome}" e o nome de um formato que ja vem pronto. Escolha outro.')
    if final.exists() and not trocar:
        falhar(f'o formato "{nome}" ja existe. Use outro nome, ou --trocar para substituir ({final}).')
    SALVOS.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix=f'.{nome}-', dir=SALVOS))     # monta ao lado e so entao troca
    try:
        (dest / 'web').mkdir()
        for f in (est / 'web').glob('*'):
            if f.is_file() and f.name not in ('words.js', 'roteiro.js', 'base.js'):      # o base.js e sempre o do motor
                shutil.copy(f, dest / 'web' / f.name)
        for sub in ('fonts', 'img', 'planos', 'materiais'):
            if (est / 'web' / sub).exists():
                shutil.copytree(est / 'web' / sub, dest / 'web' / sub)
        for f in (dest / 'web' / 'fonts').glob('*') if (dest / 'web' / 'fonts').exists() else []:
            if (RAIZ / 'motor' / 'fontes' / f.name).exists():      # as fontes do motor voltam sozinhas ao abrir o estudio
                f.unlink()
        if not (est / 'ESPECIALISTA.md').exists():
            diga('AVISO: falta estudio/sobmedida/ESPECIALISTA.md (a ficha do especialista deste estilo, skill nex-edicao).')
        for doc in (pasta / 'referencia' / 'estudo' / 'ESTUDO.md', est / 'FORMATO.md', est / 'ESPECIALISTA.md'):
            if doc.exists():
                shutil.copy(doc, dest / doc.name)
        fl = pasta / 'saida' / 'folha-estudio-sobmedida.jpg'
        if fl.exists():
            shutil.copy(fl, dest / 'amostra.jpg')
        dest.chmod(0o755)
        antigo = None
        if final.exists():
            antigo = Path(tempfile.mkdtemp(prefix=f'.{nome}-antigo-', dir=SALVOS))
            final.replace(antigo)
        dest.replace(final)
        if antigo:
            shutil.rmtree(antigo)
    finally:
        shutil.rmtree(dest, ignore_errors=True)                # so sobra algo se falhou no meio
    dest = final
    diga(f'formato salvo: {dest}')
    diga(f'para usar em outro video:  nex.py estudio <projeto> sobmedida --formato {nome}   (as cenas vem como modelo; reescreva o conteudo)')
    return dest


def pasta_formato(nome):
    return SALVOS / nome if (SALVOS / nome / 'web' / 'cenas.js').exists() else DA_SKILL / nome


def formatos_salvos():
    """os que vem prontos e os que a pessoa salvou"""
    return sorted({p.name for d in (DA_SKILL, SALVOS) if d.exists() for p in d.glob('*') if (p / 'web' / 'cenas.js').exists() and not p.name.startswith('.')})

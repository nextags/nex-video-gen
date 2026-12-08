"""Ponte para os motores de animacao (three.js, HyperFrames, Remotion) em motores/.
- rapidos: um estilo pronto, descrito por um JSON pequeno -> mp4 de poucos segundos (graph, low-poly, minecraft...)
- estudio: um filme inteiro escrito cena a cena em codigo (palito, cartoon3d, desenho), com a voz e os tempos do projeto"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import voz
from .util import RAIZ, diga, duracao, falhar, gravar, ler, palavras_de, precisa, rodar

MOTORES = RAIZ / 'motores'
ANIM = MOTORES / 'animacao'
KIT = ANIM / 'kit'
ESTILOS = ANIM / 'estilos'
DESENHO = MOTORES / 'desenho'
SOB = MOTORES / 'sob-medida'
SALVOS = RAIZ / 'formatos' / 'sob-medida'
RAPIDOS = {'graph': 'graph', 'grafico-linha': 'graph', 'map-route': 'map-route', 'rota-mapa': 'map-route',
           'breakdown': 'breakdown', 'explodido': 'breakdown', 'minimalistic-graphics': 'minimalistic-graphics',
           'degraus': 'minimalistic-graphics', 'dan-koe': 'dan-koe', 'arvore': 'dan-koe', 'kurzgesagt': 'kurzgesagt',
           'espaco': 'kurzgesagt', 'low-poly': 'low-poly', 'minecraft': 'minecraft', 'blocos': 'minecraft'}
ESTUDIOS = {'palito': 'palito', 'stick-figure': 'palito', 'cartoon-3d': 'cartoon3d', 'cartoon3d': 'cartoon3d',
            'zach-d-films': 'cartoon3d', 'desenho-2d': 'desenho', 'desenho-3d': 'desenho', 'desenho': 'desenho',
            'sobmedida': 'sobmedida', 'sob-medida': 'sobmedida'}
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


def ambiente():
    """variaveis para os motores acharem o navegador e os pacotes"""
    env = dict(os.environ)
    env['NODE_PATH'] = str(KIT / 'node_modules')
    cfg = ler(KIT / 'ambiente.json', padrao={})
    ch = env.get('NEX_CHROME') or cfg.get('chrome')
    if ch:
        env.setdefault('HYPERFRAMES_BROWSER_PATH', ch)
        env.setdefault('CHROME', ch)
        env.setdefault('ANIM_BROWSER', 'chrome')
    if cfg.get('gl') and 'GL' not in env:
        env['GL'] = cfg['gl']
    return env


def pronto(tres=False):
    falta = []
    if not (KIT / 'vendor' / 'gsap.min.js').exists():
        falta.append('GSAP')
    if not (KIT / 'node_modules' / 'three').exists():
        falta.append('three.js')
    if not (KIT / 'node_modules' / 'playwright').exists():
        falta.append('Playwright')
    if not ler(KIT / 'ambiente.json', padrao={}).get('navegador'):
        falta.append('navegador')
    return falta


def exigir():
    precisa('ffmpeg', 'ffprobe', 'node', 'npm')
    f = pronto()
    if f:
        falhar(f'os motores de animacao ainda nao foram preparados (falta: {", ".join(f)}). Rode uma vez:  nex.py preparar')


def preparar(gl=None):
    """instala three.js, Playwright e GSAP no kit e acha um navegador. Seguro rodar de novo."""
    precisa('ffmpeg', 'node', 'npm')
    npm = shutil.which('npm')
    diga('instalando three.js e Playwright em motores/animacao/kit ...')
    r = subprocess.run([npm, 'install', '--silent', '--no-audit', '--no-fund'], cwd=KIT, capture_output=True, text=True)
    if r.returncode != 0:
        falhar('o npm install falhou (sem internet ou sem acesso ao registro npm?):\n' + r.stderr[-800:])
    (KIT / 'vendor').mkdir(exist_ok=True)
    gsap = KIT / 'vendor' / 'gsap.min.js'
    if not gsap.exists():
        diga('buscando o GSAP ...')
        subprocess.run([npm, 'install', '--silent', '--no-audit', '--no-fund', '--no-save', 'gsap@3.12.5'], cwd=KIT, capture_output=True)
        origem = KIT / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js'
        if origem.exists():
            shutil.copy(origem, gsap)
        else:
            falhar('nao consegui baixar o GSAP. Baixe gsap.min.js (versao 3.12) e ponha em motores/animacao/kit/vendor/')
    cfg = {'navegador': None, 'chrome': None}
    if not chromium_do_playwright():
        diga('instalando o Chromium do Playwright (pode levar um minuto) ...')
        subprocess.run([shutil.which('npx'), '--yes', 'playwright', 'install', 'chromium'], cwd=KIT, capture_output=True, timeout=900)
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
    gravar(KIT / 'ambiente.json', cfg)
    diga(f'navegador: {cfg["navegador"]}' + (f' ({cfg["chrome"]})' if cfg['chrome'] else ''))
    diga('aquecendo o HyperFrames (a primeira vez baixa o pacote) ...')
    subprocess.run([shutil.which('npx'), '--yes', 'hyperframes@0.8.34', '--version'], capture_output=True, env=ambiente(), timeout=600)
    diga('motores de animacao prontos: estilos rapidos, palito e cartoon 3D.')
    diga('o desenho animado (Remotion) instala os pacotes dele na primeira vez que voce abrir um estudio "desenho".')


# ------------------------------------------------------------------ estilos rapidos
def rapido(pasta, estilo, spec=None, fotos=None):
    """roda o build.py de um estilo rapido. O spec e <projeto>/anim/<nome>.json; o mp4 sai ao lado."""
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
    ler(spec)
    cmd = [sys.executable, str(ESTILOS / nome / 'build.py'), str(spec)] + (['--snap', fotos] if fotos else [])
    diga(f'construindo {nome} ({"fotos" if fotos else "video"}) ...')
    r = subprocess.run(cmd, env=ambiente(), capture_output=True, text=True)
    saida = (r.stdout + r.stderr).strip()
    if r.returncode != 0:
        falhar(f'o construtor do estilo {nome} falhou:\n{saida[-1500:]}')
    diga(saida[-600:])
    mp4 = spec.with_suffix('.mp4')
    if not fotos and mp4.exists():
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


def _motor(nome):
    if nome not in ESTUDIOS:
        if str(nome).startswith('sob-medida:') or nome in formatos_salvos():
            return 'sobmedida'
        falhar(f'motor "{nome}" nao existe. Motores de estudio: palito, cartoon3d, desenho, sobmedida')
    return ESTUDIOS[nome]


def estudio_abrir(pasta, motor, formato=None):
    """copia o exemplo pronto do motor para <projeto>/estudio/<motor>/ e poe la roteiro, voz e tempos"""
    if motor in formatos_salvos():          # nex.py estudio <projeto> dialogo-3d  ==  sobmedida --formato dialogo-3d
        formato = formato or motor
    motor = _motor(motor)
    pasta = Path(pasta)
    if motor == 'sobmedida' and not formato:
        formato = ler(pasta / 'roteiro.json', padrao={}).get('formato_salvo')
    est = pasta_estudio(pasta, motor)
    if motor != 'desenho':
        exigir()
    if est.exists():
        diga(f'o estudio ja existe ({est}); so atualizei roteiro, voz e tempos.')
    elif motor == 'palito':
        shutil.copytree(ESTILOS / 'stick-figure' / 'engine' / 'template', est)
        for f in (est / 'audio').glob('*'):
            f.unlink()
    elif motor == 'cartoon3d':
        shutil.copytree(ESTILOS / 'zach-d-films' / 'engine', est)
        (est / 'audio').mkdir(exist_ok=True)
        try:
            os.symlink(KIT / 'node_modules', est / 'node_modules', target_is_directory=True)
        except OSError:
            shutil.copytree(KIT / 'node_modules', est / 'node_modules')
    elif motor == 'sobmedida':
        if formato:
            origem = SALVOS / formato / 'web'
            if not origem.exists():
                tem = ', '.join(p.name for p in SALVOS.glob('*') if p.is_dir()) or 'nenhum ainda'
                falhar(f'formato sob medida "{formato}" nao existe. Salvos: {tem}')
            shutil.copytree(SALVOS / formato, est)
        else:
            shutil.copytree(SOB / 'modelo', est)
        (est / 'web' / 'vendor').mkdir(exist_ok=True)
        (est / 'web' / 'fonts').mkdir(exist_ok=True)
        shutil.copy(KIT / 'vendor' / 'gsap.min.js', est / 'web' / 'vendor' / 'gsap.min.js')
        for nome_tres in ('three.module.js', 'three.core.js'):
            tres = KIT / 'node_modules' / 'three' / 'build' / nome_tres
            if tres.exists():
                shutil.copy(tres, est / 'web' / 'vendor' / nome_tres)
        shutil.copy(SOB / 'modelo' / 'web' / 'base.js', est / 'web' / 'base.js')       # o motor e sempre o atual
        for f in (RAIZ / 'motor' / 'fontes').glob('*.ttf'):
            if not (est / 'web' / 'fonts' / f.name).exists():
                shutil.copy(f, est / 'web' / 'fonts' / f.name)
    else:
        precisa('node', 'npm', 'ffmpeg')
        shutil.copytree(DESENHO / 'templates' / 'projeto', est)
        for v in ('pisa', 'bridge', 'dumont3d'):
            shutil.copytree(DESENHO / 'templates' / v, est / 'src' / 'videos' / v)
        shutil.copytree(DESENHO / 'templates' / 'audio', est / 'audio_tools')
        for f in (DESENHO / 'templates' / 'scripts').glob('*'):
            if not (est / 'scripts' / f.name).exists():
                shutil.copy(f, est / 'scripts' / f.name)
        (est / 'public').mkdir(exist_ok=True)
        diga('instalando Remotion e three.js do desenho animado (uns minutos, so na primeira vez) ...')
        r = subprocess.run([shutil.which('npm'), 'install', '--silent', '--no-audit', '--no-fund'], cwd=est, capture_output=True, text=True)
        if r.returncode != 0:
            falhar('o npm install do desenho animado falhou:\n' + r.stderr[-800:])
    estudio_sinc(pasta, motor)
    guia = {'palito': ESTILOS / 'stick-figure' / 'GUIA.md', 'cartoon3d': ESTILOS / 'zach-d-films' / 'GUIA.md', 'desenho': DESENHO / 'GUIA.md',
            'sobmedida': 'a skill nex-recriar (e o FORMATO.md do estudio, se o formato ja foi salvo)'}[motor]
    diga(f'estudio pronto: {est}')
    diga(f'guia do motor (leia antes de escrever as cenas): {guia}')
    return est


def estudio_sinc(pasta, motor):
    """reescreve no estudio o roteiro, a voz e o tempo de cada palavra a partir do projeto"""
    motor = _motor(motor)
    pasta = Path(pasta)
    est = pasta_estudio(pasta, motor)
    if not est.exists():
        falhar(f'o estudio nao existe. Abra antes:  nex.py estudio <projeto> {motor}')
    rot = ler(pasta / 'roteiro.json')
    palavras, tp = palavras_do_projeto(pasta)
    falas = [voz.limpo(b['fala']) for b in rot['blocos']]
    vz = pasta / 'audio' / 'voz.wav'
    gravar(est / 'script.json', falas)
    linhas = [f'# {rot.get("titulo", pasta.name)}', '', f'Duracao da voz: {tp["duracao"]}s · sincronia: {tp.get("qualidade")}', '',
              '| # | parte | inicio | fim | fala | plano (o que se ve) |', '|---|---|---|---|---|---|']
    for i, (b, t) in enumerate(zip(rot['blocos'], tp['blocos'])):
        linhas.append(f'| {i + 1} | {b["parte"]} | {t["inicio"]:.2f} | {t["fim"]:.2f} | {voz.limpo(b["fala"])} | {b.get("plano", "")} |')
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
        r = subprocess.run([sys.executable, 'captions.py', 'audio/vo.words.json'], cwd=est, capture_output=True, text=True)
        (est / 'CAPTIONS.txt').write_text(r.stdout, encoding='utf-8')
        if vz.exists():
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', vz, '-ac', '1', '-ar', '44100', est / 'audio' / 'vo.wav'])
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', vz, '-c:a', 'aac', '-b:a', '128k', est / 'audio.m4a'])
    elif motor == 'sobmedida':
        (est / 'web' / 'words.js').write_text('window.WORDS=' + json.dumps(palavras, ensure_ascii=False) + ';', encoding='utf-8')
        blocos = [dict(b, inicio=t['inicio'], fim=t['fim'], n=i) for i, (b, t) in enumerate(zip(rot['blocos'], tp['blocos']))]
        dados = {k: v for k, v in rot.items() if k != 'blocos'}
        dados.update(blocos=blocos, duracao=tp['duracao'], brief=ler(pasta / 'brief.json', padrao={}))
        (est / 'web' / 'roteiro.js').write_text('window.ROTEIRO=' + json.dumps(dados, ensure_ascii=False) + ';', encoding='utf-8')
    else:
        gravar(est / 'public' / 'words.json', palavras)
        if vz.exists():
            shutil.copy(vz, est / 'public' / 'voice.wav')
    diga(f'estudio sincronizado com o projeto: {len(falas)} falas, {len(palavras)} palavras, {tp["duracao"]}s. Plano: {est / "PLANO.md"}')
    if motor == 'cartoon3d':
        diga(f'legendas prontas para colar em src/shots.js (CAPTIONS e DURATION): {est / "CAPTIONS.txt"}')
    if not vz.exists():
        diga('AVISO: ainda nao ha voz; os tempos sao estimados. Rode  estudio-sinc  de novo quando a voz existir.')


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
        env.setdefault('CHROME', chrome_do_sistema() or '') if not chromium_do_playwright() else None
        shutil.rmtree(est / 'stills', ignore_errors=True)
        cmd = ['node', str(SOB / 'render.mjs'), 'stills', tempos, 'stills']
        out = est / 'stills'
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
    r = subprocess.run(cmd, cwd=est, env=env, capture_output=True, text=True)
    saida = (r.stdout + r.stderr).strip()
    erros = [l for l in saida.splitlines() if '[err]' in l or 'Error' in l]
    if r.returncode != 0 or erros or not list(out.glob('*.*')):
        falhar('as fotos falharam; o erro do codigo das cenas esta abaixo:\n' + ('\n'.join(erros) or saida)[-1500:])
    arqs = sorted(out.glob('*.*'), key=lambda p: p.stat().st_mtime)[-len(tempos.split(',')):]
    try:
        from PIL import Image
        from .render import folha
        imgs = [Image.open(a).convert('RGB').resize((1080, 1920)) for a in arqs]
        fl = folha(imgs, Path(pasta) / 'saida' / f'folha-estudio-{motor}.jpg', rotulos=[a.stem for a in arqs])
        diga(f'folha das fotos (olhe esta imagem): {fl}')
    except Exception as e:
        diga(f'fotos em {out} (nao consegui montar a folha: {e})')
    return out


def estudio_render(pasta, motor, comp=None, trilha=None):
    """renderiza o filme do estudio e junta com a voz do projeto -> saida/video.mp4"""
    motor = _motor(motor)
    pasta = Path(pasta)
    est = pasta_estudio(pasta, motor)
    if not est.exists():
        falhar(f'abra o estudio antes:  nex.py estudio <projeto> {motor}')
    env = ambiente()
    mudo = est / 'silent.mp4'
    diga(f'renderizando o filme ({motor}); pode levar alguns minutos ...')
    if motor == 'palito':
        cmd = ['node', str(ESTILOS / 'stick-figure' / 'engine' / 'tools' / 'render.js'), 'video', 'silent.mp4']
    elif motor == 'cartoon3d':
        cmd = ['node', 'render.mjs', 'video', 'silent.mp4', '30']
    elif motor == 'sobmedida':
        env.setdefault('CHROME', chrome_do_sistema() or '') if not chromium_do_playwright() else None
        cmd = ['node', str(SOB / 'render.mjs'), 'video', 'silent.mp4', '30']
    else:
        if not comp:
            falhar('diga a composicao do Remotion:  --comp <NomeDaComposicao>  (a que voce registrou em src/Root.tsx)')
        cmd = [shutil.which('npx'), 'remotion', 'render', 'src/index.ts', comp, 'silent.mp4', '--codec', 'h264', '--crf', '16', '--gl=angle']
        env.setdefault('CHROME', chrome_do_sistema() or '')
        if env.get('CHROME'):
            cmd += ['--browser-executable', env['CHROME']]
    if motor == 'palito':
        # como o make.sh original: os planos sao renderizados em paralelo e depois colados
        import re
        n = len(re.findall(r'SHOTS\.push', (est / 'web' / 'shots.js').read_text(encoding='utf-8')))
        trab = max(1, min(int(os.environ.get('WORKERS', os.cpu_count() or 2)), 6, n))
        shutil.rmtree(est / 'seg', ignore_errors=True)
        (est / 'seg').mkdir()
        procs = []
        for w in range(trab):
            ids = ','.join(str(i) for i in range(w, n, trab))
            log = open(est / 'seg' / f'log{w}.txt', 'w')
            procs.append(subprocess.Popen(['node', cmd[1], 'segments', ids], cwd=est, env=env, stdout=log, stderr=subprocess.STDOUT))
        for pr in procs:
            pr.wait()
        segs = sorted((est / 'seg').glob('shot_??.mp4'))
        if len(segs) != n:
            logs = '\n'.join(f.read_text(errors='replace')[-400:] for f in (est / 'seg').glob('log*.txt'))
            falhar(f'{n - len(segs)} plano(s) nao renderizaram. Erros:\n{logs[-1500:]}')
        (est / 'seg' / 'list.txt').write_text(''.join(f"file '{s_.resolve()}'\n" for s_ in segs), encoding='utf-8')
        rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', est / 'seg' / 'list.txt', '-c', 'copy', mudo])
    else:
        r = subprocess.run(cmd, cwd=est, env=env, capture_output=True, text=True)
        if r.returncode != 0 or not mudo.exists():
            falhar('o render falhou:\n' + (r.stdout + r.stderr)[-1500:])
    vz = pasta / 'audio' / 'voz.wav'
    som = None
    if motor == 'sobmedida':
        _sons_do_formato(pasta, est, env)
    pronto_mix = pasta / 'saida' / 'mix.wav'
    if pronto_mix.exists() and (pasta / 'sons.json').exists() and pronto_mix.stat().st_mtime >= (pasta / 'sons.json').stat().st_mtime:
        som = pronto_mix                                  # mix feito por  nex.py som  (voz + efeitos + trilha)
    if som is None and motor == 'palito' and vz.exists():           # trilha e efeitos do proprio motor, se as bibliotecas existirem
        r = subprocess.run([sys.executable, 'audio.py'], cwd=est, capture_output=True, text=True)
        if r.returncode == 0 and (est / 'audio' / 'mix.wav').exists():
            som = est / 'audio' / 'mix.wav'
        else:
            diga('AVISO: a trilha e os efeitos do motor palito precisam de numpy, scipy e soundfile '
                 '(pip install numpy scipy soundfile). Sem eles, o video sai so com a voz.')
    out = pasta / 'saida' / 'video.mp4'
    out.parent.mkdir(exist_ok=True)
    if not vz.exists() and som is None:
        shutil.copy(mudo, out)
        diga('AVISO: sem voz no projeto; o video saiu mudo.')
    else:
        ent = ['-i', mudo, '-i', som or vz]
        fc = '[1:a]loudnorm=I=-14:TP=-1.5:LRA=9,apad[a]'
        if trilha:
            ent += ['-stream_loop', '-1', '-i', trilha]
            fc = '[1:a]loudnorm=I=-14:TP=-1.5:LRA=9,apad[v];[2:a]volume=0.10[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]'
        rodar(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex', fc, '-map', '0:v', '-map', '[a]',
               '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p',
               '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
    tp = ler(pasta / 'tempos.json', padrao={})
    gravar(pasta / 'saida' / 'video.render.json', {'video': str(out), 'duracao': round(duracao(out), 2), 'formato': motor,
                                                  'com_voz': vz.exists(), 'tempos': tp.get('qualidade', '?'), 'avisos': [], 'rascunho': False})
    diga(f'pronto: {out} ({duracao(out):.1f}s)')
    return out


def _sons_do_formato(pasta, est, env):
    """se o formato declara os efeitos (window.SONS), grava sons.json e faz a mixagem. Um sons.json editado a mao nao e tocado."""
    from . import som
    arq = pasta / 'sons.json'
    marca = pasta / 'saida' / '.sons-auto'
    if arq.exists() and not marca.exists():
        if not (pasta / 'saida' / 'mix.wav').exists() or (pasta / 'saida' / 'mix.wav').stat().st_mtime < arq.stat().st_mtime:
            som.mixar(pasta)
        return
    r = subprocess.run(['node', str(SOB / 'render.mjs'), 'sons'], cwd=est, env=env, capture_output=True, text=True)
    linha = next((l for l in r.stdout.splitlines() if l.startswith('SONS=')), None)
    if not linha:
        return
    ev = json.loads(linha[5:])
    if not ev:
        return
    gravar(arq, ev)
    marca.parent.mkdir(exist_ok=True)
    marca.write_text('gerado pelo formato; apague este arquivo para editar o sons.json a mao', encoding='utf-8')
    try:
        som.mixar(pasta)
    except Exception as e:
        diga(f'AVISO: nao consegui gerar os efeitos sonoros ({e}); o video sai so com a voz.')


def salvar_formato(pasta, nome):
    """guarda o estudio sob medida como um formato reutilizavel em formatos/sob-medida/<nome>/"""
    from .util import slug
    pasta = Path(pasta)
    est = pasta_estudio(pasta, 'sobmedida')
    if not (est / 'web' / 'cenas.js').exists():
        falhar('nao ha estudio sob medida neste projeto. Abra com  nex.py estudio <projeto> sobmedida')
    nome = slug(nome)
    dest = SALVOS / nome
    if dest.exists():
        shutil.rmtree(dest)
    (dest / 'web').mkdir(parents=True)
    for f in (est / 'web').glob('*'):
        if f.is_file() and f.name not in ('words.js', 'roteiro.js'):
            shutil.copy(f, dest / 'web' / f.name)
    for sub in ('fonts', 'img'):
        if (est / 'web' / sub).exists():
            shutil.copytree(est / 'web' / sub, dest / 'web' / sub)
    for f in (dest / 'web' / 'fonts').glob('*') if (dest / 'web' / 'fonts').exists() else []:
        if (RAIZ / 'motor' / 'fontes' / f.name).exists():      # as fontes do motor voltam sozinhas ao abrir o estudio
            f.unlink()
    for doc in (pasta / 'referencia' / 'estudo' / 'ESTUDO.md', est / 'FORMATO.md'):
        if doc.exists():
            shutil.copy(doc, dest / doc.name)
    fl = pasta / 'saida' / 'folha-estudio-sobmedida.jpg'
    if fl.exists():
        shutil.copy(fl, dest / 'amostra.jpg')
    diga(f'formato salvo: {dest}')
    diga(f'para usar em outro video:  nex.py estudio <projeto> sobmedida --formato {nome}   (as cenas vem como modelo; reescreva o conteudo)')
    return dest


def formatos_salvos():
    return sorted(p.name for p in SALVOS.glob('*') if (p / 'web' / 'cenas.js').exists()) if SALVOS.exists() else []

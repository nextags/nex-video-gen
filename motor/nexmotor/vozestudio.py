"""Voz de estudio em todos os caminhos: quem mixa pede `tratada(arquivo)` e recebe a mesma fala, no mesmo tempo, pronta para o filme.
O original nunca muda. As tomadas prontas ficam em <projeto>/audio/estudio/ e so sao refeitas quando a gravacao ou o tratamento mudam.
Desligar num projeto: "voz_estudio": false no brief.json."""
import functools
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .util import CASA, RAIZ, diga, falhar, gravar, ler, no_projeto, rodar, sha, slug, temporario

PECAS = RAIZ / 'motores' / 'longo' / 'pessoa'
ALVO_LUFS = -15.0                    # na mixagem; o filme pronto vai a -14
DIFICIL_DB = 30.0                    # limpeza da gravacao: abaixo disso a IA pode comer palavra, e a conferencia entra
PERDA = 0.05                         # menos que isso e variacao do proprio transcritor


@functools.lru_cache(1)
def peca():
    """a cadeia (voz_pessoa.py), ou None sem numpy"""
    if not importlib.util.find_spec('numpy'):
        return None
    spec = importlib.util.spec_from_file_location('voz_pessoa', PECAS / 'voz_pessoa.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@functools.lru_cache(1)
def isolador():
    """o programa que isola a voz por IA, compilado uma vez. None fora do Mac, sem as ferramentas da Apple ou num macOS antigo"""
    if sys.platform != 'darwin' or os.environ.get('NEX_SEM_IA_VOZ') or not shutil.which('swiftc'):
        return None
    fonte = PECAS / 'isola.swift'
    alvo = CASA / 'voz-estudio' / f'isola-{sha(fonte)}'
    if not alvo.exists():
        diga('preparando a IA de voz do Mac (so na primeira vez) ...')
        alvo.parent.mkdir(parents=True, exist_ok=True)
        with temporario(alvo) as tmp:
            r = subprocess.run(['swiftc', '-O', str(fonte), '-o', str(tmp)], capture_output=True)
            if r.returncode or not tmp.stat().st_size:
                diga('AVISO: nao consegui preparar a IA de voz do Mac. Rode  xcode-select --install  e tente de novo.')
                return None
            tmp.chmod(0o755)
            os.replace(tmp, alvo)
    return alvo


@functools.lru_cache(1)
def versao():
    """muda quando qualquer peca do tratamento muda: a tomada antiga nao serve mais"""
    return hashlib.sha256(b''.join(p.read_bytes() for p in (PECAS / 'voz_pessoa.py', PECAS / 'isola.swift', Path(__file__)))).hexdigest()[:6]


def tem_som(arq):
    return bool(rodar(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', arq], verificar=False).stdout.strip())


def ja_pronta(arq):
    """a voz ja saiu daqui? (a marca vai nos metadados do arquivo; na voz montada por partes, em partes.json)"""
    if Path(arq).name == 'voz.wav' and ler(Path(arq).with_name('partes.json'), padrao={}).get('estudio'):
        return True
    r = rodar(['ffprobe', '-v', 'error', '-show_entries', 'format_tags=comment:stream_tags=comment', '-of', 'default=nw=1:nk=1', arq], verificar=False)
    return b'nex: voz de estudio' in r.stdout


def _ouvinte():
    """uma funcao que diz quantas palavras se entendem num arquivo (a soma da certeza de cada uma), ou None sem o transcritor"""
    from . import voz
    try:
        from faster_whisper import WhisperModel
        modelo = WhisperModel(os.environ.get('NEX_WHISPER', 'small'), compute_type='int8')
    except Exception:
        return None

    def ouve(arq):
        segs, _ = modelo.transcribe(voz.audio_16k(arq), language=os.environ.get('NEX_IDIOMA', 'pt'), word_timestamps=True)
        return sum(p.probability for s in segs for p in (s.words or []))
    return ouve


def tratar(x, forca=1.0, conferir=True, devolver=None):
    """(voz, medida de antes, [o que foi feito], fala, 'ia' ou 'filtros'). Em gravacao dificil, compara as palavras antes e depois: se a IA
    comeu fala, metade do som original volta."""
    V, prog = peca(), isolador()
    try:
        y, antes, feito, fala = V.tratar(x, forca, programa=prog, devolver=devolver)
    except subprocess.CalledProcessError as e:
        diga(f'AVISO: a IA de voz do Mac falhou ({(e.stderr or b"").decode(errors="replace").strip()[-160:]}); usei os filtros.')
        prog = None
        y, antes, feito, fala = V.tratar(x, forca)
    limpeza = antes.get('limpeza_db', 60)
    ouvinte = _ouvinte() if conferir and prog and devolver is None and limpeza < DIFICIL_DB and fala else None
    if ouvinte:
        with temporario(CASA / 'voz-estudio' / 'conferir.wav') as tmp:
            def entende(z):
                V.gravar(tmp, V.no_volume(z, -18)[0])
                return ouvinte(tmp)
            a, b = entende(x), entende(y)
            if a - b > a * PERDA:
                y2 = V.tratar(x, forca, fala=fala, programa=prog, devolver=.5)[0]
                c = entende(y2)
                if c > b:
                    y, b = y2, c
                    feito[0] = 'voz isolada por IA, com metade do som original por baixo para nao perder palavra'
                feito.append(f'ATENCAO: ha som alto por tras da voz (so {limpeza:.0f} dB abaixo) e o tratamento ficou com {b / a * 100:.0f}% da clareza das '
                             'palavras. Ouca antes de entregar; se der, grave de novo sem esse som')
    return y, antes, feito, fala, 'ia' if prog else 'filtros'


def ligada(pasta):
    p = Path(pasta)
    if p.name == 'longo' and not (p / 'brief.json').exists():        # o video longo mora dentro do projeto
        p = p.parent
    return ler(p / 'brief.json', padrao={}).get('voz_estudio', True) is not False


def tratada(pasta, arq, devolver=None):
    """(arquivo pronto para a mixagem, ficha). A ficha diz como: 'ia', 'filtros', 'pronta', 'sem-fala', 'desligada' ou 'nenhum'"""
    pasta, arq = Path(pasta), Path(arq)
    if not ligada(pasta):
        return arq, {'como': 'desligada'}
    if not tem_som(arq):
        return arq, {'como': 'sem-fala'}
    if ja_pronta(arq):
        return arq, {'como': 'pronta'}
    V = peca()
    if V is None:
        diga('AVISO: sem o numpy a voz entra como foi gravada. Para a qualidade de estudio:  python3 -m pip install numpy')
        return arq, {'como': 'nenhum'}
    de_onde = os.path.relpath(os.path.realpath(arq), os.path.realpath(pasta))
    nome = f'{slug(f"{arq.parent.name}-{arq.stem}" if arq.stem == "audio" else arq.stem) or "voz"}-{hashlib.sha256(de_onde.encode()).hexdigest()[:6]}'
    casa, conteudo, resto = no_projeto(pasta, 'audio/estudio', escrita=True), sha(arq), '' if devolver is None else int(devolver * 100)

    def lugar(modo):
        c = f'{nome}-{conteudo}-{versao()}{modo}{resto}'
        return casa / f'{c}.wav', casa / f'{c}.json'
    alvo, ficha = lugar('i' if isolador() else 'f')
    if ficha.exists() and (alvo.exists() or ler(ficha).get('como') == 'sem-fala'):
        f = ler(ficha)
        return (alvo if f['como'] != 'sem-fala' else arq), f
    casa.mkdir(parents=True, exist_ok=True)
    x = V.ler(arq)
    fala = V.regioes_de_fala(x) if len(x) else []
    if sum(b - a for a, b in fala) < .4:                             # som do lugar, mar, maquina: nao e voz, entra como e
        f = {'como': 'sem-fala'}
    else:
        y, antes, feito, fala, como = tratar(x, devolver=devolver)
        alvo, ficha = lugar('i' if como == 'ia' else 'f')            # a IA falhou desta vez: a proxima tenta de novo
        y, _ = V.no_volume(y, ALVO_LUFS, -1.5)
        with temporario(alvo) as tmp:
            V.gravar(tmp, y, marca=V.MARCA)
            os.replace(tmp, alvo)
        depois = V.medir(y, fala)
        f = {'como': como, 'sha': sha(alvo), 'feito': feito, 'antes': antes, 'depois': depois}
        contar(arq.name, f)
    for velha in casa.glob(f'{nome}-*.json'):                        # a tomada anterior deste mesmo arquivo sai; a que alguem editou fica
        som_dela = velha.with_suffix('.wav')
        if velha != ficha and re.fullmatch(re.escape(nome) + r'-[0-9a-f]{16}-[0-9a-f]{6}[if]\d*\.json', velha.name) and not velha.is_symlink():
            if not som_dela.exists() or not som_dela.is_symlink() and ler(velha, padrao={}).get('sha') == sha(som_dela):
                som_dela.unlink(missing_ok=True)
                velha.unlink(missing_ok=True)
    gravar(ficha, f)
    return (arq if f['como'] == 'sem-fala' else alvo), f


def contar(nome, f):
    diga(f'voz de estudio, {nome}: ' + '; '.join(f['feito']))
    for rotulo, c in (('fundo abaixo da voz (dB)', 'relacao_sinal_ruido_db'), ('volume (LUFS)', 'lufs'), ('pico real (dBTP)', 'pico_dbtp')):
        diga(f'  {rotulo:<28} antes {f["antes"][c]:>7}   depois {f["depois"][c]:>7}')
    if 'limpeza_db' in f['antes']:
        diga(f'  limpeza logo apos a palavra: {f["antes"]["limpeza_db"]:.0f} dB antes (45 ou mais e estudio; menos de 30 tem eco ou fundo alto)')


# ------------------------------------------------------------------ comando
def registrar(sub):
    p = sub.add_parser('voz-estudio', help='deixa a voz de uma gravacao (audio ou video) com qualidade de estudio e entrega o antes e depois para ouvir')
    p.add_argument('arquivo')
    p.add_argument('--saida', help='padrao: <nome>-estudio, ao lado do original')
    p.add_argument('--original', type=float, metavar='0-1', help='quanto do som original fica por baixo (padrao: decide pela medida)')


def executar(a):
    if a.cmd != 'voz-estudio':
        return None
    arq = Path(a.arquivo)
    if not arq.is_file():
        falhar(f'nao achei {arq}')
    if a.original is not None and not 0 <= a.original <= 1:
        falhar('--original vai de 0 (so a voz) a 1 (tudo).')
    V = peca() or falhar('a voz de estudio precisa do numpy:  python3 -m pip install numpy')
    video = bool(rodar(['ffprobe', '-v', 'error', '-select_streams', 'V', '-show_entries', 'stream=index', '-of', 'csv=p=0', arq]).stdout.strip())
    saida = Path(a.saida) if a.saida else arq.with_name(f'{arq.stem}-estudio{arq.suffix if video else ".wav"}')
    if saida.exists():
        falhar(f'{saida} ja existe. Escolha outro nome com  --saida')
    x = V.ler(arq) if tem_som(arq) else []
    if not len(x) or sum(q - p for p, q in V.regioes_de_fala(x)) < .4:
        falhar(f'nao encontrei fala em {arq.name}.')
    y, antes, feito, fala, _ = tratar(x, devolver=a.original)
    y, _ = V.no_volume(y)
    if saida.exists():                                               # apareceu enquanto eu tratava
        falhar(f'{saida} ja existe. Escolha outro nome com  --saida')
    with temporario(saida.with_suffix('.wav')) as w:
        V.gravar(w, y, marca=V.MARCA)
        if video:
            with temporario(saida) as tmp:
                rodar(['ffmpeg', '-v', 'error', '-y', '-i', arq, '-i', w, '-map', '0:V', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                       '-metadata', f'comment={V.MARCA}', '-movflags', '+faststart', tmp])
                os.replace(tmp, saida)
        else:
            os.replace(w, saida)
    contar(arq.name, {'feito': feito, 'antes': antes, 'depois': V.medir(y, fala)})
    diga(f'pronto: {saida} (o original nao mudou)')
    return 0

"""Utilidades comuns: caminhos, JSON, texto, ffmpeg. So biblioteca padrao."""
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

MOTOR = Path(__file__).resolve().parent.parent      # .../motor
RAIZ = MOTOR.parent                                  # raiz do repositorio
FONTES = MOTOR / 'fontes'
L, A, FPS = 1080, 1920, 30
# o que o Instagram/TikTok cobrem: topo ~220 px, base ~420 px, laterais ~100 px
SEG_TOPO, SEG_BASE, SEG_LADO = 220, 1500, 100
PARTES = ('hook', 'body', 'cta')


class Erro(Exception):
    """Erro que o usuario consegue resolver. A mensagem diz o que fazer."""


def falhar(msg):
    raise Erro(msg)


_NADA = object()


def ler(caminho, padrao=_NADA):
    p = Path(caminho)
    if not p.exists():
        if padrao is not _NADA:
            return padrao
        falhar(f'arquivo nao encontrado: {p}')
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        falhar(f'{p} nao e um JSON valido (linha {e.lineno}, coluna {e.colno}): {e.msg}. '
               f'Corrija o arquivo e rode de novo.')


def gravar(caminho, dados):
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return p


def slug(texto, limite=40):
    s = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return (s[:limite].strip('-')) or 'video'


def norm(palavra):
    """minusculas, sem acento e sem pontuacao: para comparar palavra falada com palavra escrita"""
    s = unicodedata.normalize('NFKD', palavra).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', s)


def palavras_de(texto):
    """separa em palavras mantendo a pontuacao grudada ('Oi, tudo bem?' -> ['Oi,', 'tudo', 'bem?'])"""
    return [w for w in re.sub(r'\[[^\]]*\]', ' ', texto).split() if norm(w) or re.search(r'\d', w)]


EMOJI = re.compile('[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0000FE0F\U0000200D]')


def sem_emoji(texto):
    return EMOJI.sub('', texto).replace('  ', ' ').strip()


def precisa(*programas):
    faltam = [p for p in programas if not shutil.which(p)]
    if faltam:
        dica = {'ffmpeg': 'Mac: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg | Windows: winget install ffmpeg',
                'ffprobe': 'vem junto com o ffmpeg'}
        falhar('falta instalar: ' + ', '.join(f'{p} ({dica.get(p, "instale e tente de novo")})' for p in faltam))


def rodar(cmd, entrada=None, verificar=True):
    r = subprocess.run([str(c) for c in cmd], input=entrada, capture_output=True)
    if verificar and r.returncode != 0:
        falhar(f'o comando falhou: {" ".join(str(c) for c in cmd[:6])} ...\n{r.stderr.decode(errors="replace")[-1500:]}')
    return r


def duracao(arquivo):
    precisa('ffprobe')
    r = rodar(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', arquivo])
    try:
        return float(r.stdout.decode().strip())
    except ValueError:
        falhar(f'nao consegui ler a duracao de {arquivo}. O arquivo esta inteiro?')


def cor(hexa, alfa=255):
    h = hexa.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alfa)


def luminancia(hexa):
    r, g, b, _ = cor(hexa)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def diga(*a):
    try:
        print(*a, flush=True)
    except BrokenPipeError:
        sys.exit(0)


def sair_com_erro(e):
    print(f'\nERRO: {e}\n', file=sys.stderr)
    sys.exit(1)

"""Arquivos que custaram dinheiro ou trabalho (voz, geracao, campanha): nada segue link simbolico, o que foi gravado nao se
reescreve, trava do sistema operacional e conferencia de midia pelo conteudo. O basico (temporario, soma, gravar, publicar)
esta em util.py. Fora do alcance, por decisao: outro programa do proprio usuario trocando arquivos no meio de uma escrita."""
import contextlib
import itertools
import json
import os
import shutil
import wave
from pathlib import Path

from .util import falhar, no_projeto, rodar, sem_link, soma, temporario  # noqa: F401  (quem usa este modulo pega tudo daqui)

MIME = {'.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.mp4': 'video/mp4', '.mov': 'video/quicktime',
        '.webm': 'video/webm', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4'}


def pasta_de(projeto, nome):
    """<projeto>/<nome>, criada se faltar, sem link no meio do caminho"""
    p = no_projeto(projeto, nome, escrita=True)
    p.mkdir(parents=True, exist_ok=True)
    return p


def firmar(caminho):
    """so volta quando o arquivo (ou a lista de uma pasta) esta mesmo no disco"""
    if os.name == 'nt':                 # la nao da para abrir uma pasta
        return
    fd = os.open(caminho, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def assumir(tmp, destino):
    """o temporario passa a ser `destino`, que ainda nao pode existir"""
    if os.path.lexists(destino):
        falhar(f'{destino} ja existe; nao gravo por cima')
    firmar(tmp)
    os.replace(tmp, destino)
    firmar(Path(destino).parent)
    return Path(destino)


def acrescentar(destino, dados, modo=0o600):
    """grava um arquivo novo, so do usuario. Nunca reescreve."""
    with temporario(destino, modo) as tmp:
        tmp.write_bytes(dados.encode() if isinstance(dados, str) else dados)
        return assumir(tmp, destino)


def versao(destino, dados):
    """o arquivo com este conteudo: `destino`, ou nome-2, nome-3... se la ja houver outra coisa. O que existe fica como esta."""
    destino = Path(destino)
    for n in itertools.count(1):
        f = sem_link(destino if n == 1 else destino.with_stem(f'{destino.stem}-{n}'))
        if not f.exists():
            return acrescentar(f, dados, 0o666)
        if f.is_file() and f.read_bytes() == dados:
            return f


def copiar(origem, destino):
    with temporario(destino) as tmp:
        shutil.copyfile(origem, tmp)
        os.replace(tmp, sem_link(destino))


@contextlib.contextmanager
def trava(arquivo, aviso):
    """um processo por vez. A trava e do sistema: vale enquanto o processo vive e se solta sozinha quando ele morre"""
    fd = os.open(sem_link(arquivo), os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o666)
    try:
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            falhar(aviso)
        yield
    finally:
        os.close(fd)                    # fechar solta a trava; o arquivo fica (apagar abriria corrida)


# ------------------------------------------------------------------ midia
def _extensao(c):
    """pelos primeiros bytes"""
    if c[:4] == b'RIFF':
        return {b'WEBP': '.webp', b'WAVE': '.wav'}.get(c[8:12])
    if c[4:8] in (b'ftyp', b'moov', b'mdat', b'wide'):
        return '.m4a' if c[8:11] == b'M4A' else '.mov' if c[4:8] != b'ftyp' or c[8:12] == b'qt  ' else '.mp4'
    for inicio, ext in ((b'\x89PNG\r\n\x1a\n', '.png'), (b'\xff\xd8\xff', '.jpg'), (b'\x1aE\xdf\xa3', '.webm'), (b'ID3', '.mp3'),
                        (b'\xff\xfb', '.mp3'), (b'\xff\xf3', '.mp3'), (b'\xff\xf2', '.mp3')):
        if c.startswith(inicio):
            return ext
    return None


def conferir(arquivo):
    """(tipo, extensao) pelo CONTEUDO, decodificando o arquivo inteiro. tipo: imagem, video ou audio.
    (None, None) se nao for midia integra: configuracao, texto, chave, arquivo cortado."""
    with open(arquivo, 'rb') as f:
        ext = _extensao(f.read(16))
    tipo = {'image': 'imagem', 'video': 'video', 'audio': 'audio', None: None}[ext and MIME[ext].split('/')[0]]
    if tipo == 'imagem':
        from PIL import Image
        try:
            with Image.open(arquivo) as im:
                im.verify()
            with Image.open(arquivo) as im:
                im.load()
        except Exception:
            return None, None
    elif tipo and not decodifica(arquivo, tipo == 'video'):
        return None, None
    return tipo, ext


def decodifica(arquivo, video=True):
    """o arquivo inteiro, imagem e som (ou so som), sem um erro"""
    r = rodar(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file', '-i', arquivo,
               *(('-map', '0:v:0', '-map', '0:a?') if video else ('-map', '0:a:0')), '-f', 'null', '-'], verificar=False)
    return not r.returncode and not r.stderr.strip()


def _numero(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def medir(arquivo):
    """largura, altura, som e a duracao da IMAGEM (nao a do conteiner)"""
    d = json.loads(rodar(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-of', 'json', '-show_entries',
                          'stream=codec_type,width,height:stream_side_data=rotation:packet=codec_type,pts_time,duration_time',
                          arquivo]).stdout)
    v = next(s for s in d['streams'] if s.get('codec_type') == 'video')
    w, h = v['width'], v['height']
    if any(abs(int(x.get('rotation', 0))) % 180 == 90 for x in v.get('side_data_list', [])):
        w, h = h, w
    tempos = [(_numero(p.get('pts_time')), _numero(p.get('duration_time'))) for p in d.get('packets', []) if p.get('codec_type') == 'video']
    return {'w': w, 'h': h, 'som': any(s.get('codec_type') == 'audio' for s in d['streams']),
            'dur': max((i + t for i, t in tempos), default=0) - min((i for i, _t in tempos), default=0)}


def diferencas(pediu, arquivo):
    """o que o arquivo tem de diferente do pedido, para os dois lados"""
    m, out = medir(arquivo), []
    if pediu['tipo'] == 'video':
        if pediu.get('duracao') and not -0.15 <= m['dur'] - pediu['duracao'] <= 0.5:
            out.append(f'a imagem dura {m["dur"]:.1f} s e o pedido era {pediu["duracao"]} s')
        if pediu.get('som') is not None and pediu['som'] != m['som']:
            out.append('veio com som e o pedido era sem' if m['som'] else 'veio sem som e o pedido era com')
    a, b = (int(x) for x in pediu['proporcao'].split(':'))
    if abs(m['w'] / m['h'] - a / b) > 0.03 * a / b:
        out.append(f'veio {m["w"]}x{m["h"]} e o pedido era {pediu["proporcao"]} (vai cortar as bordas)')
    return '; '.join(out)


def ler_wav(arquivo):
    """as amostras; recusa arquivo cortado (o cabecalho promete mais do que ha)"""
    with wave.open(str(arquivo), 'rb') as w:
        dados = w.readframes(w.getnframes())
        if len(dados) != w.getnframes() * w.getnchannels() * w.getsampwidth():
            falhar(f'{Path(arquivo).name} esta cortado')
    return dados


def sondar(f):
    """(duracao da imagem contada do comeco do arquivo, tem som)"""
    r = rodar(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type:format=start_time', '-of', 'json', f], verificar=False)
    d = json.loads(r.stdout or b'{}') if not r.returncode else {}
    fluxos = [s.get('codec_type') for s in d.get('streams', [])]
    if 'video' not in fluxos:
        falhar('o arquivo esta quebrado ou nao tem video')
    pacotes = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pts_time,duration_time',
                     '-of', 'csv=p=0', f], verificar=False).stdout.decode().split()
    fins = [sum(float(x) for x in linha.split(',')[:2] if x and x != 'N/A') for linha in pacotes]
    dur = max(fins, default=0.0) - float(d['format'].get('start_time') or 0)
    if dur < 0.2:
        falhar('video curto demais')
    return dur, 'audio' in fluxos

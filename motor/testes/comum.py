"""Apoio dos testes: videos sinteticos, projeto de exemplo e uma rede de mentira (nenhum teste sai para a internet)."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'motor'))

from nexmotor import voz, vozestudio  # noqa: E402
from nexmotor.util import gravar  # noqa: E402

TEM_FFMPEG = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
try:
    import numpy  # noqa: F401
    TEM_NUMPY = True
except ImportError:
    TEM_NUMPY = False


def ff(*a):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, a)], check=True)


def calado(f, *a, **k):
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        r = f(*a, **k)
    return r, saida.getvalue()


@unittest.skipUnless(TEM_FFMPEG, 'sem ffmpeg')
class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='nex-teste-')).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        sem = mock.patch.object(voz, 'ouvir_whisper', lambda *_: None)    # nao carrega (nem baixa) modelo de fala
        sem.start()
        self.addCleanup(sem.stop)
        surdo = mock.patch.object(vozestudio, '_ouvinte', lambda: None)
        surdo.start()
        self.addCleanup(surdo.stop)

    def projeto(self, nome='p', voz_dur=None):
        """copia do exemplo com tempos estimados; com voz_dur, grava uma voz de tom"""
        p = self.tmp / nome
        shutil.copytree(RAIZ / 'exemplos' / 'carrinho', p)
        (p / 'saida').mkdir(exist_ok=True)
        calado(voz.sincronizar, p, estimar=True, quieto=True)
        if voz_dur:
            (p / 'audio').mkdir(exist_ok=True)
            ff('-f', 'lavfi', '-i', f'sine=f=300:d={voz_dur}', p / 'audio' / 'voz.wav')
        return p


class Web:
    """rede de mentira: rotas {url_sem_query: corpo | (status, cabecalhos, corpo)}; guarda o que foi pedido"""
    def __init__(self, rotas):
        self.rotas, self.pedidos = rotas, []

    def __call__(self, url, cabecalhos, prazo):
        self.pedidos.append((url, dict(cabecalhos)))
        r = self.rotas.get(url.split('?')[0])
        if r is None:
            return 404, {}, io.BytesIO(b'')
        if isinstance(r, bytes):
            r = (200, {'Content-Length': str(len(r))}, r)
        return r[0], r[1], io.BytesIO(r[2])


def ligar(caso, rotas, ips=('93.184.216.34',)):
    """troca o transporte e a resolucao de nomes do modulo de rede pela Web de mentira"""
    from nexmotor import rede
    web = Web(rotas)
    for nome, falso in (('_abrir', web), ('_ips', lambda host: list(ips))):
        m = mock.patch.object(rede, nome, falso)
        m.start()
        caso.addCleanup(m.stop)
    return web

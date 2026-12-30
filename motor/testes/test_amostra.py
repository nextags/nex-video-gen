"""Amostra igual ao filme, tiras e o comando de cada motor (itens 13 e 25)."""
import array
import math
import unittest
from unittest import mock

from comum import Base, TEM_NUMPY, calado, ff

from PIL import Image

from nexmotor import amostra, anim, decupagem, render, som
from nexmotor.util import gravar, ler


def pcm(arq, de=0, dur=None):
    import subprocess
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(de), '-i', str(arq), *(['-t', str(dur)] if dur else []), '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', '-']
    return array.array('h', subprocess.run(cmd, capture_output=True, check=True).stdout)


def freq(x, sr=8000):
    """frequencia dominante aproximada pelos cruzamentos de zero"""
    return sum((a < 0) != (b < 0) for a, b in zip(x, x[1:])) * sr / 2 / max(1, len(x))


class Som(Base):
    def test_amostra_do_meio_e_recorte_do_filme(self):
        p = self.projeto()
        dur = 12
        ff('-f', 'lavfi', '-i', f'sine=f=200:d=3', '-f', 'lavfi', '-i', 'sine=f=1200:d=20', '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1', self.tmp / 'trilha.wav')
        calado(render.renderizar, p, rascunho=True, trilha=self.tmp / 'trilha.wav')
        v, _ = calado(amostra.amostra, p, de=4, ate=6, trilha=self.tmp / 'trilha.wav')
        self.assertGreater(freq(pcm(v)), 900)                   # a musica do segundo 4, nao a do comeco
        filme, trecho = pcm(p / 'saida' / 'rascunho-video.mp4', 4, 2), pcm(v)
        rms = lambda x: math.sqrt(sum(s * s for s in x) / len(x))       # noqa: E731
        self.assertAlmostEqual(rms(trecho) / rms(filme), 1.0, delta=0.12)
        gab = ler(p / 'saida' / 'amostra-1.json')
        self.assertFalse(gab['sfx'])                            # mesma escolha do render: sem efeitos se ninguem pediu

    def test_duracao_da_mixagem_sem_tempos(self):
        if not TEM_NUMPY:
            self.skipTest('sem numpy')
        (self.tmp / 'audio').mkdir()
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=3', self.tmp / 'audio' / 'voz.wav')
        gravar(self.tmp / 'sons.json', [{'t': 2, 'som': 'pop'}])
        mix, _ = calado(som.mixar, self.tmp)
        self.assertGreater(len(pcm(mix)) / 8000, 3.5)

    def test_tira_com_entradas_rapidas_e_lado_a_lado(self):
        p = self.projeto()
        ref = self.tmp / 'ref.mp4'
        ff('-f', 'lavfi', '-i', 'color=0x223344:s=360x640:r=30:d=6', '-pix_fmt', 'yuv420p', ref)
        nosso = self.tmp / 'n.mp4'
        ff('-f', 'lavfi', '-i', 'color=black:s=360x640:r=30:d=3', '-vf', "drawbox=x=60:y=200:w=150:h=100:color=white:t=fill:enable='gte(t,1.2)'",
           '-pix_fmt', 'yuv420p', nosso)
        calado(amostra.amostra, p, arquivo=nosso, de=0, ate=3, ref=ref)
        am = ler(p / 'saida' / 'amostra-1.json')
        ts = am['instantes']
        self.assertTrue(any(abs(ts[i + 1] - ts[i] - 0.1) < 0.02 and 1.0 < ts[i] < 1.4 for i in range(len(ts) - 1)), ts)
        lado = p / 'saida' / 'amostra-1-lado.mp4'
        inf = decupagem.info(lado)
        self.assertGreater(inf['largura'], inf['altura'])
        self.assertAlmostEqual(inf['duracao'], 3, delta=0.2)
        self.assertEqual(sorted(ler(p / 'saida' / 'gabarito-amostra-1.json').values()), ['nosso', 'referencia'])


class Motores(Base):
    """o comando que cada motor recebe na amostra (sem abrir navegador)"""
    def comando(self, motor, **k):
        p = self.projeto(voz_dur=8)
        est = p / 'estudio' / motor
        est.mkdir(parents=True)
        vistos = []

        def falso(cmd, **kw):
            vistos.append([str(c) for c in cmd])
            out = next(c for c in cmd if str(c).endswith('.mp4'))
            alvo = kw['cwd'] / out
            import subprocess as sp
            real(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=red:s=270x480:r=30:d=2', '-pix_fmt', 'yuv420p', str(alvo)], check=True)
            return sp.CompletedProcess(cmd, 0, '', '')

        import subprocess
        real = subprocess.run
        with mock.patch.object(amostra, '_rodar_motor', falso), mock.patch.object(anim, '_eventos_do_formato', lambda *a: None):
            v, _ = calado(amostra.amostra, p, motor, de=1, ate=3, **k)
        self.assertAlmostEqual(decupagem.info(v)['duracao'], 2, delta=0.15)
        return vistos[0]

    def test_palito(self):
        self.assertEqual(self.comando('palito')[-3:], ['amostra_mudo.mp4', '1.0', '3.0'])

    def test_cartoon3d(self):
        self.assertEqual(self.comando('cartoon3d')[-4:], ['amostra_mudo.mp4', '30', '1.0', '3.0'])

    def test_desenho(self):
        c = self.comando('desenho', comp='Filme')
        self.assertIn('--frames=30-89', c)
        self.assertIn('Filme', c)

    def test_quadrado(self):
        p = self.projeto()
        ff('-f', 'lavfi', '-i', 'color=red:s=480x480:r=30:d=3', '-pix_fmt', 'yuv420p', self.tmp / 'q.mp4')
        v, _ = calado(amostra.amostra, p, arquivo=self.tmp / 'q.mp4', de=0, ate=2)
        inf = decupagem.info(v)
        self.assertEqual((inf['largura'], inf['altura']), (480, 480))


if __name__ == '__main__':
    unittest.main()

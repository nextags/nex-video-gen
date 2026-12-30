"""Andamento em duvida, corte livre e recursos emendados. Faixa sintetica de 128 bpm; nada sai para a rede."""
import os
import shutil
import tempfile
import unittest
from argparse import ArgumentParser
from pathlib import Path
from unittest import mock

import test_musica as tm
from comum import Base, calado, gravar

try:
    import numpy as np
except ImportError:
    np = None

from nexmotor.util import Erro, ler

ERRADO = 60 / 128 * 3 / 4                                                    # o detector batendo de 3 em 3 semicolcheias: 170,7 bpm


def detector_errado(*_):
    """batidas em 4/3 do andamento, com o primeiro tempo a cada 4 delas, tremidas como quando a rede nao tem certeza"""
    r = np.random.default_rng(4)
    b = [tm.ATRASO + i * ERRADO + float(r.uniform(-.06, .06)) for i in range(int(44 / ERRADO))]
    return b, b[::4]


@unittest.skipUnless(tm.TEM, 'sem librosa/numpy/scipy/ffmpeg')
class Corte(Base):
    @classmethod
    def setUpClass(cls):
        from nexmotor import musica
        cls.m = musica
        cls.dir = Path(tempfile.mkdtemp(prefix='nex corte '))                # pasta com espaco
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.proj = cls.dir / 'meu projeto'
        cls.proj.mkdir()
        x = tm.faixa_sintetica()
        i = round((tm.ATRASO + 22 * tm.BARRA) * 48000)                       # o golpe final cai no compasso 23 e a faixa morre
        x[i + 9600:] *= np.exp(-np.arange(len(x) - i - 9600) / 12000)[:, None].astype('f4')
        cls.x = musica.salvar(x, cls.proj / 'minha faixa.wav')
        with mock.patch.object(musica, '_batidas_beat_this', lambda *_: None):
            cls.a = musica.analisar(cls.x, cls.proj / 'musica', vozes=False)

    def nex(self, *a):
        p = ArgumentParser()
        self.m.registrar(p.add_subparsers(dest='cmd'))
        antes = os.getcwd()
        os.chdir(self.dir)
        try:
            return calado(self.m.executar, p.parse_args(['musica', 'meu projeto', *a]))
        finally:
            os.chdir(antes)

    def _mono(self):
        return self.m.carregar(self.x).mean(axis=1)

    def test_detector_sem_certeza_perde_para_o_encaixe(self):
        with mock.patch.object(self.m, '_batidas_beat_this', detector_errado):
            g = self.m.grade(self._mono())
        self.assertAlmostEqual(g['bpm'], tm.BPM, delta=.2)
        self.assertIn('encaixa melhor', g['metodo'])
        certas = tm.ATRASO + np.arange(60) * tm.BEAT
        self.assertLess(float(np.median([np.abs(certas - b).min() for b in g['batidas'][:60]])), .02)
        self.assertGreaterEqual(g['confianca']['batida'], .6)

    def test_em_duvida_para_e_pergunta_e_o_bpm_informado_responde(self):
        dois = [(128.0, .5, .5), (170.7, .48, .47)]
        pasta = self.proj / 'musica'
        with mock.patch.object(self.m, '_batidas_beat_this', detector_errado), mock.patch.object(self.m, 'candidatos', lambda *_: dois):
            with self.assertRaises(Erro) as e:
                self.m.analisar(self.x, pasta, vozes=False)
        for parte in ('128.0', '170.7', '--bpm', 'confere-128bpm.mp3'):
            self.assertIn(parte, str(e.exception))
        self.assertTrue((pasta / 'confere-171bpm.mp3').exists())
        with mock.patch.object(self.m, '_batidas_beat_this', detector_errado):
            self.nex('analisar', 'meu projeto/minha faixa.wav', '--sem-voz', '--bpm', '128')
        a = ler(pasta / 'analise.json')
        self.assertAlmostEqual(a['bpm'], tm.BPM, delta=.2)
        self.assertIn('informado', a['metodo'])

    def test_corte_livre_com_o_final_da_musica(self):
        self.assertEqual(self.m.golpe_final(self.a), 22)
        self.nex('cortar', '--compassos', '9-12,final:2', '--virada', '9', '--duracao', '13')
        t = ler(self.proj / 'musica' / 'trecho-livre.json')
        self.assertAlmostEqual(t['duracao'], 13, delta=.01)
        self.assertAlmostEqual(t['virada'], 0, delta=.01)
        self.assertAlmostEqual(t['segmentos'][1][1], tm.ATRASO + 22 * tm.BARRA, delta=.03)
        e = t['emendas'][0]
        self.assertAlmostEqual(e['t'], 4 * tm.BARRA, delta=.03)
        self.assertLess(abs(e['salto_db']), 3)
        self.assertLess(abs(e['erro_de_fase_ms'] or 0), 15)
        y = self.m.carregar(self.proj / 'musica' / 'trecho-livre.wav')
        n = int(6 * tm.BARRA * 48000)
        self.assertGreater(self.m.rms_db(y[n:n + 9600]), self.m.rms_db(y[-9600:]) + 15, 'o golpe final soa e morre')
        self.assertTrue((self.proj / 'musica' / 'trecho-livre.mp3').exists())
        self.assertIn('9-12,final:2', (self.proj / 'musica' / 'TRECHOS.md').read_text(encoding='utf-8'))

    def test_corte_livre_recusa_o_que_nao_existe_e_avisa_a_frase_quebrada(self):
        for ruim in (('--compassos', '3-99'), ('--compassos', 'refrao'), ('--compassos', '9-12', '--duracao', '3'),
                     ('--compassos', '9-12', '--virada', '15'), ('--compassos', '9-12', '--laco'), ()):
            with self.assertRaises(Erro):
                self.nex('cortar', *ruim)
        self.nex('cortar', '--compassos', '9-10,12-14')
        self.assertIn('frase', (self.proj / 'musica' / 'TRECHOS.md').read_text(encoding='utf-8'))

    def test_abafar_em_seguida_nao_deixa_escapar_musica_crua(self):
        from scipy.signal import butter, sosfilt
        x = np.repeat((np.random.default_rng(1).standard_normal(48000 * 4) * .2).astype('f4')[:, None], 2, axis=1)
        m = {'motivo': 'a luz cai'}
        y = self.m.aplicar_recursos(x, [{'tipo': 'silencio', 'de': 3, 'ate': 3.4, **m}, {'tipo': 'abafar', 'de': 1, 'ate': 2, 'ate_hz': 600, **m},
                                        {'tipo': 'abafar', 'de': 2, 'ate': 3, 'ate_hz': 300, **m}])
        agudo = sosfilt(butter(4, 3000, 'high', fs=48000, output='sos'), y[:, 0])
        em = lambda a, b: self.m.rms_db(agudo[int(a * 48000):int(b * 48000)])           # noqa: E731
        self.assertLess(em(1.985, 2.015), em(1.0, 1.05) - 40, 'na troca de um para o outro')
        self.assertLess(em(2.985, 3.0), em(1.0, 1.05) - 40, 'antes do silencio')
        self.assertGreater(em(3.5, 3.6), em(1.0, 1.05) - 6, 'depois volta inteira')
        y = self.m.aplicar_recursos(np.ones((48000 * 3, 2), 'f4'), [{'tipo': 'volume', 'de': 0, 'ate': 1, 'ate_db': -12, **m},
                                                                   {'tipo': 'volume', 'de': 1, 'ate': 2, 'ate_db': 0, **m}])
        self.assertLess(float(np.abs(np.diff(y[:int(1.9 * 48000), 0])).max()), .001, 'o volume nao salta na troca')

    def test_o_corte_livre_entra_no_mapa(self):
        from nexmotor import montagem
        self.nex('cortar', '--compassos', '7-10', '--virada', '9')
        from comum import ff
        ff('-f', 'lavfi', '-i', 'testsrc=s=180x320:r=30:d=8', '-pix_fmt', 'yuv420p', self.proj / 'c.mp4')
        gravar(self.proj / 'montagem.json', {})
        m = montagem.preparar({'trecho': 'musica/trecho-livre.json', 'planos': [{'ate': 'virada', 'clipe': 'c.mp4', 'ideia': 'a'},
                                                                                {'clipe': 'c.mp4', 'ideia': 'b'}]}, self.proj)
        self.assertAlmostEqual(m['planos'][1]['t0'], 2 * tm.BARRA, delta=.03)


if __name__ == '__main__':
    unittest.main()

"""Nenhum som gerado por codigo chega ao video. Efeito, so de arquivo da biblioteca e so quando pedido."""
import array
import re
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from comum import Base, RAIZ, TEM_FFMPEG, calado, ff

from nexmotor import amostra, anim, render, som, voz
from nexmotor.util import Erro, gravar, ler


def pico(arq, de=0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(de), '-i', str(arq), *(['-t', str(dur)] if dur else []), '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', '-']
    return max((abs(x) for x in array.array('h', subprocess.run(cmd, capture_output=True, check=True).stdout)), default=0)


class Silencio(Base):
    """voz muda, sem trilha: se algo aparecer no audio, foi feito por codigo"""
    def mudo(self):
        p = self.projeto(voz_dur=6)
        ff('-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', '6', p / 'audio' / 'voz.wav')
        calado(voz.sincronizar, p, estimar=True, quieto=True)
        gravar(p / 'eventos.json', [{'t': t, 'o_que_acontece': 'x', 'som_sugerido': s, 'forca': 'forte'}
                                    for t, s in ((0.2, 'whoosh'), (1.0, 'bolha'), (2.0, 'baque'))])
        return p

    def test_filme_e_amostra_sem_som_sintetizado(self):
        p = self.mudo()
        with mock.patch.dict('os.environ', {'HOME': str(self.tmp / 'casa')}):
            _, saida = calado(render.renderizar, p, rascunho=True)
            self.assertEqual(pico(p / 'saida' / 'rascunho-video.mp4'), 0)
            self.assertIn('sem efeito', saida)
            v, _ = calado(amostra.amostra, p, de=0, ate=2.5)
            self.assertEqual(pico(v), 0)
            calado(som.mixar, p, trilha='cama')                    # trilha de codigo nao existe mais
            self.assertEqual(pico(p / 'saida' / 'mix.wav'), 0)
            with self.assertRaises(Erro):
                som.faixa(p, 3, sfx=True)                          # --sfx exige biblioteca

    def test_efeito_so_da_biblioteca_e_so_quando_pedido(self):
        p = self.mudo()
        (p / 'sons').mkdir()
        ff('-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-f', 'lavfi', '-i', 'sine=f=500:d=0.2', '-filter_complex',
           '[0:a]atrim=0:0.1[s];[s][1:a]concat=n=2:v=0:a=1', p / 'sons' / 'pop.wav')
        gravar(p / 'sons' / 'biblioteca.json', [{'arquivo': 'pop.wav', 'tipo': 'bolha', 'licenca': 'CC0', 'ganho': 1.0, 'inicio_real': 0.1}])
        mix, _ = calado(som.faixa, p, 4)
        self.assertEqual(pico(mix[0]), 0)
        mix, saida = calado(som.faixa, p, 4, sfx=True)
        self.assertEqual(pico(mix[0], 0, 0.9), 0)
        self.assertGreater(pico(mix[0], 1.02, 0.1), 500)          # o comeco real do som cai no momento (1,0 s)
        self.assertEqual(pico(mix[0], 1.6, 2), 0)                 # momentos sem som na biblioteca ficam mudos

    def test_formato_da_biblioteca_com_impacto(self):
        p = self.mudo()
        (p / 'sons').mkdir()
        ff('-f', 'lavfi', '-i', 'sine=f=500:d=0.6', p / 'sons' / 'w.wav')
        gravar(p / 'sons' / 'biblioteca.json', {'sfx': [{'arquivo': 'w.wav', 'tipo': 'whoosh_curto', 'impacto_s': 0.2,
                                                         'volume_rms50_dbfs': -12.0, 'licenca': 'CC0'}], 'musica': []})
        ini, corte, arq, volume, _ = som.escolher([{'t': 1.0, 'som_sugerido': 'vento rapido', 'forca': 'media'}], som.biblioteca(p), 4)[0]
        self.assertEqual((round(ini, 2), corte, arq.name), (0.8, 0.0, 'w.wav'))
        self.assertAlmostEqual(volume, 10 ** (-18 / 20), places=3)

    def test_efeito_na_biblioteca_nao_sai_da_pasta(self):
        p = self.mudo()
        (p / 'sons').mkdir()
        gravar(p / 'sons' / 'biblioteca.json', [{'arquivo': '../audio/voz.wav', 'tipo': 'bolha'}])
        with self.assertRaises(Erro):
            calado(som.faixa, p, 4, sfx=True)

    def test_estudio_sem_som_do_motor(self):
        p = self.mudo()
        est = p / 'estudio' / 'cartoon3d'
        est.mkdir(parents=True)
        (est / 'audio.py').write_text('raise SystemExit("o audio.py sintetiza e nao pode rodar")', encoding='utf-8')
        real = subprocess.run

        def falso(cmd, **kw):
            c = [str(x) for x in cmd]
            if c[0] != 'node':
                return real(cmd, **kw)
            real(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=red:s=270x480:r=30:d=6', '-pix_fmt', 'yuv420p',
                  str(est / 'silent.mp4')], check=True)
            return subprocess.CompletedProcess(cmd, 0, '', '')

        with mock.patch.object(anim.subprocess, 'run', falso):
            calado(anim.estudio_render, p, 'cartoon3d')
        self.assertEqual(pico(p / 'saida' / 'video.mp4'), 0)


class SemGerador(unittest.TestCase):
    def test_nenhum_codigo_de_sintese_no_motor(self):
        proibido = re.compile(r'aevalsrc|anoisesrc|sine=|sintetizar\(|def cama\b|def _sfx\b.*sr|writeframes[^\n]*np\.|sf\.write\([^\n]*mix')
        achados = []
        for base in ('motor', 'motores'):
            for p in (RAIZ / base).rglob('*.py'):
                if 'testes' not in p.parts and 'node_modules' not in p.parts and proibido.search(p.read_text(encoding='utf-8', errors='replace')):
                    achados.append(str(p.relative_to(RAIZ)))
        self.assertEqual(achados, [])
        for morto in ('motores/desenho/templates/audio', 'motores/animacao/estilos/stick-figure/engine/template/audio.py'):
            self.assertFalse((RAIZ / morto).exists(), morto)


if __name__ == '__main__':
    unittest.main()

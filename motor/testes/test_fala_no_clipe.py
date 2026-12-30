"""Clipe com a pessoa falando: a imagem anda na velocidade e no tempo do audio."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nexmotor import cenas  # noqa: E402


@unittest.skipUnless(shutil.which('ffmpeg'), 'precisa de ffmpeg')
class FalaNoClipe(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        (self.p / 'audio').mkdir()

    def cena(self, comeca, inicio, fim, *entrada):
        subprocess.run(['ffmpeg', '-v', 'error', *entrada, '-pix_fmt', 'yuv420p', str(self.p / 'fala.mp4')], check=True)
        (self.p / 'audio/partes.json').write_text(json.dumps({'modo': 'partes', 'inicios': {'body': comeca}}))
        return cenas.cena_clipe({'n': 1, 'cena': 'clipe', 'ajuste': 'fala', 'arquivo': 'fala.mp4', 'parte': 'body',
                                 'inicio': inicio, 'fim': fim}, {}, [], self.p)[0]

    def test_toca_na_velocidade_e_no_tempo_do_audio(self):
        d, abertos, real = self.cena(2.0, 2.5, 7.0, '-f', 'lavfi', '-i', 'testsrc=s=90x160:r=30:d=4'), [], cenas.Image.open
        with mock.patch.object(cenas.Image, 'open', side_effect=lambda f: abertos.append(Path(f).name) or real(f)):
            for t in (2.5, 4.0):
                (d.f if hasattr(d, 'f') else d.desenha)(mock.Mock(), t, 1, 0, 0)
        self.assertEqual(abertos, ['f_00016.jpg', 'f_00061.jpg'])

    def test_preserva_o_atraso_inicial_da_imagem(self):
        self.cena(0.0, 0.0, 1.5, '-itsoffset', '0.5', '-f', 'lavfi', '-i', 'testsrc=s=90x160:r=30:d=1', '-f', 'lavfi', '-i', 'sine=d=1.5')
        self.assertAlmostEqual(len(list((self.p / 'saida/.clipes').rglob('f_*.jpg'))), 45, delta=2)


if __name__ == '__main__':
    unittest.main()

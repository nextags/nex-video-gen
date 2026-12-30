"""Planos, movimentos e eventos, tiras, batida, referencia e fala (itens 4, 5, 14, 15, 16 e 17)."""
import json
import unittest
from unittest import mock

from comum import Base, calado, ff

from nexmotor import decupagem, voz
from nexmotor.util import Erro, gravar, ler


class Ficha(Base):
    def um(self, video, **k):
        (d,), _ = calado(decupagem.decupar, self.tmp / 'p', [video], **k)
        return d

    def test_camera_andando_nao_e_corte(self):
        v = self.tmp / 'pan.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc2=s=1280x640:r=30:d=5', '-vf', "crop=360:640:'if(between(t,1.5,3),(t-1.5)*500,if(gt(t,3),750,0))':0",
           '-pix_fmt', 'yuv420p', v)
        d = self.um(v)
        self.assertEqual((d['cortes'], d['n_planos']), ([], 1), d['movimentos'])
        self.assertTrue(any(1.2 < m['inicio'] < 2.2 for m in d['movimentos']), d['movimentos'])

    def test_cartao_que_entra_e_evento_e_nao_plano(self):
        v = self.tmp / 'ev.mp4'
        ff('-f', 'lavfi', '-i', 'color=0x202030:s=360x640:r=30:d=4', '-vf',
           "drawbox=x=60:y=200:w=150:h=100:color=white:t=fill:enable='gte(t,1.5)',drawbox=x=60:y=400:w=150:h=60:color=orange:t=fill:enable='gte(t,1.65)'",
           '-pix_fmt', 'yuv420p', v)
        d = self.um(v)
        self.assertEqual(d['n_planos'], 1)
        self.assertEqual(len(d['eventos']), 1, d['eventos'])          # 0,15 s de distancia: conta uma vez
        self.assertAlmostEqual(d['eventos'][0], 1.5, delta=0.15)

    def test_tiras_paginadas_e_blocos_de_um_plano_so(self):
        planos = [{'n': i + 1, 'inicio': float(i), 'fim': i + 1.0, 'dur': 1.0} for i in range(60)]
        marcas = decupagem._marcas(planos, 0, 60)
        self.assertEqual({m[2] for m in marcas}, set(range(1, 61)))
        longo = [{'n': 1, 'inicio': 0.0, 'fim': 240.0, 'dur': 240.0}]
        a, b = decupagem._marcas(longo, 0, 120), decupagem._marcas(longo, 120, 240)
        self.assertTrue(all(0 <= t < 120 for t, *_ in a) and all(120 <= t < 240 for t, *_ in b))
        self.assertLess(a[0][0], 0.1)
        self.assertAlmostEqual(b[0][0], 120, delta=0.1)
        self.assertEqual(len(decupagem._paginas(marcas * 2, 48)), 3)

    def test_video_longo_de_verdade(self):
        v = self.tmp / 'longo.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc2=s=160x90:r=10:d=250', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', v)
        d = self.um(v)
        self.assertEqual([b['inicio'] for b in d['blocos']], [0, 120, 240])
        for b in d['blocos']:
            self.assertTrue(b['tiras'])
        self.assertEqual(d['proporcao'], '16:9')

    def test_mediana_par_e_batida_como_hipotese(self):
        self.assertEqual(decupagem._mediana([1, 2, 3, 4]), 2.5)
        v = self.tmp / 'm.mp4'
        ff('-f', 'lavfi', '-i', 'color=red:s=90x160:r=30:d=3', '-f', 'lavfi', '-i', 'color=blue:s=90x160:r=30:d=3', '-f', 'lavfi', '-i',
           'anoisesrc=d=6:a=0.3:r=22050:seed=3', '-filter_complex', '[0:v][1:v]concat=n=2:v=1:a=0[v]', '-map', '[v]', '-map', '2:a',
           '-pix_fmt', 'yuv420p', '-c:a', 'aac', v)
        d = self.um(v)
        self.assertEqual(d['batida'], 'hipotese', d['batida_clareza'])
        self.assertIsNone(d['batidas_na_entrada'])
        self.assertTrue(all(p['batida_no_corte'] is None for p in d['planos']))
        md = (self.tmp / 'p' / 'referencia' / 'decupagem' / 'm' / 'DECUPAGEM.md').read_text(encoding='utf-8')
        self.assertIn('hipotese', md)
        self.assertNotIn('entram na batida', md)

    def curto(self, nome, cor, dur=2):
        v = self.tmp / nome
        v.parent.mkdir(parents=True, exist_ok=True)
        ff('-f', 'lavfi', '-i', f'color={cor}:s=90x160:r=30:d={dur}', '-pix_fmt', 'yuv420p', v)
        return v

    def test_terceira_decupagem_nao_apaga_nada(self):
        v = self.curto('a.mp4', 'red')
        self.um(v)
        pasta = self.tmp / 'p' / 'referencia' / 'decupagem' / 'a'
        (pasta / 'DECUPAGEM.md').write_text('um', encoding='utf-8')
        self.um(v)
        segunda = next(x for x in pasta.glob('DECUPAGEM.*.md'))
        segunda.write_text('dois', encoding='utf-8')
        self.um(v)
        self.assertEqual((pasta / 'DECUPAGEM.md').read_text(encoding='utf-8'), 'um')
        self.assertEqual(segunda.read_text(encoding='utf-8'), 'dois')
        self.assertEqual(len(list(pasta.glob('DECUPAGEM*.md'))), 3)
        self.assertEqual(len(list(pasta.glob('versoes/*/decupagem.json'))), 2)

    def test_falha_no_meio_preserva_o_que_havia(self):
        v = self.curto('a.mp4', 'red')
        self.um(v)
        pasta = self.tmp / 'p' / 'referencia' / 'decupagem' / 'a'
        antes = {x.name: x.read_bytes() for x in pasta.glob('*') if x.is_file()}
        with mock.patch.object(decupagem, '_tira', side_effect=Erro('quebrou')):
            with self.assertRaises(Erro):
                self.um(v)
        self.assertEqual({x.name: x.read_bytes() for x in pasta.glob('*') if x.is_file()}, antes)

    def test_mesmo_nome_e_nosso_video_nao_viram_referencia(self):
        a, b = self.curto('um/video.mp4', 'red'), self.curto('dois/video.mp4', 'blue')
        self.um(a)
        ref = decupagem.referencia(self.tmp / 'p')
        self.um(b)
        self.assertEqual(len(list((self.tmp / 'p' / 'referencia' / 'decupagem').glob('*/decupagem.json'))), 2)
        nosso = self.curto('p/saida/video.mp4', 'green')
        self.um(nosso)
        self.assertEqual(len(list((self.tmp / 'p' / 'saida' / 'decupagem').glob('*/decupagem.json'))), 1)
        self.assertEqual(len(list((self.tmp / 'p' / 'referencia' / 'decupagem').glob('*/decupagem.json'))), 2)
        self.assertEqual(decupagem.referencia(self.tmp / 'p'), ref)
        self.assertEqual(ref.read_bytes(), a.read_bytes())
        self.assertTrue(ref.is_relative_to(self.tmp / 'p'))
        self.um(b, principal=True)
        self.assertEqual(decupagem.referencia(self.tmp / 'p').read_bytes(), b.read_bytes())

    def test_tempos_json_do_motor(self):
        p = self.projeto()
        dur = ler(p / 'tempos.json')['duracao']
        palavras = voz.ler_palavras_externas(p / 'tempos.json')
        self.assertEqual(palavras[0]['p'], 'Você')
        v = self.curto('r.mp4', 'red', dur)
        d = self.um(v, palavras=p / 'tempos.json')
        self.assertEqual(len(d['palavras']), len(palavras))
        with self.assertRaises(Erro):                       # fala mais longa que o video: tempos de outro arquivo
            self.um(self.curto('c.mp4', 'red', 3), palavras=p / 'tempos.json')


if __name__ == '__main__':
    unittest.main()

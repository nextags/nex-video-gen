"""Foto com vida: camera com profundidade, luz, vapor, foco e parede, no comando e no mapa. Sem rede e sem o modelo instalado."""
import os
import unittest
from argparse import ArgumentParser
from unittest import mock

import test_musica as tm
from comum import TEM_FFMPEG, Base, calado, ff, gravar

try:
    import numpy as np
    import scipy  # noqa: F401
    TEM = TEM_FFMPEG
except ImportError:
    TEM = False

from PIL import Image

from nexmotor import foto
from nexmotor.util import Erro

NOME = 'minha foto.jpg'                                                      # nome com espaco, como vem da camera


def cena(arq, w=900, h=1200):
    """parede com textura miuda e, no meio, uma caixa clara; metade de baixo e fumaca macia"""
    r = np.random.default_rng(2)
    a = 90 + 12 * r.standard_normal((h, w, 1)) + np.array([10, 0, -10])
    a[int(h * .35):int(h * .5), int(w * .4):int(w * .6)] = (215, 205, 190)
    y, x = np.mgrid[0:h, 0:w]
    a[int(h * .6):] = (120 + 40 * np.sin(x / 45) * np.cos(y / 38))[int(h * .6):, :, None]
    Image.fromarray(np.clip(a, 0, 255).astype('u1')).save(arq, quality=95)
    return arq


def perto_no_meio(arq, guardar=None):
    """profundidade conhecida: a caixa esta perto, o resto longe"""
    d = np.full((1333, 1000), .15, 'f4')
    d[466:666, 400:600] = .95
    return d, True


@unittest.skipUnless(TEM, 'sem numpy/scipy/ffmpeg')
class Foto(Base):
    def setUp(self):
        super().setUp()
        self.p = self.tmp / 'meu projeto'
        (self.p / 'midia').mkdir(parents=True)
        self.arq = cena(self.p / 'midia' / NOME)
        sem = mock.patch.object(foto, 'modelo', lambda: None)                # como numa maquina sem o modelo
        sem.start()
        self.addCleanup(sem.stop)

    def viva(self, dur=1.0, funda=False, W=180, H=320, **receita):
        with mock.patch.object(foto, 'profundidade', perto_no_meio) if funda else mock.patch.dict({}):
            return foto.Viva({'clipe': self.arq, 'camera': [{'t': 0, 'foco': [.5, .5], 'zoom': 1.2}], **receita}, W, H, dur)

    def nex(self, *a):
        """o comando, como a pessoa digita: de dentro da pasta de cima, com caminho relativo"""
        p = ArgumentParser()
        foto.registrar(p.add_subparsers(dest='cmd'))
        antes = os.getcwd()
        os.chdir(self.tmp)
        try:
            return calado(foto.executar, p.parse_args(['foto', *a]))
        finally:
            os.chdir(antes)

    def test_comando_olha_e_grava_com_caminho_relativo_e_espaco_no_nome(self):
        _, disse = self.nex('meu projeto', 'olhar', NOME)
        self.assertTrue((self.p / 'saida' / 'olhar-minha foto.jpg').exists())
        self.assertIn('preparar --foto', disse, 'sem o modelo, diz o que falta')
        _, disse = self.nex('meu projeto', 'clipe', f'meu projeto/midia/{NOME}', '--dur', '0.4', '--de', '.3,.4,1.5', '--ate', '.6,.45,1.2', '--rascunho')
        self.assertIn('planos simples', disse)
        saida = self.p / 'midia' / 'minha foto-viva.mp4'
        self.assertTrue(saida.exists())
        ff('-i', saida, self.tmp / 'c%03d.png')
        quadros = sorted(self.tmp.glob('c*.png'))
        self.assertEqual((len(quadros), foto.abrir(quadros[0]).size), (12, (360, 640)))
        for errado in (('--dur', '1'), ('--dur', '1', '--de', '.3,.4,1.5'), ('--de', '0,0,1', '--ate', '1,1,1')):
            with self.assertRaises(Erro):                                    # sem trajeto e slide; sem duracao nao ha clipe
                self.nex('meu projeto', 'clipe', NOME, *errado)

    def test_o_que_esta_perto_anda_mais_que_o_fundo(self):
        ch = [{'t': 0, 'foco': [.42, .3], 'zoom': 1.5}, {'t': 1, 'foco': [.58, .3], 'zoom': 1.5, 'passo': 'linear'}]      # a mira esta no fundo

        def andou(**k):
            v = self.viva(camera=ch, **k)
            borda = []
            for t in (0, .95):
                claro = v.quadro(t).astype(float).mean(2)[180:230] > 160     # a caixa clara, na altura dela
                borda.append(np.nonzero(claro)[1].mean())
            return borda[0] - borda[1]
        plano, fundo = andou(profundidade=0), andou(funda=True)
        self.assertGreater(fundo, plano + 2, 'a caixa da frente tinha de andar mais')

    def test_a_camera_nunca_mostra_fora_da_foto_nem_estica(self):
        v = self.viva(funda=True, profundidade=6, camera=[{'t': 0, 'foco': [0, 0], 'zoom': 1}, {'t': 1, 'foco': [1, 1], 'zoom': 1.6, 'giro': 8}])
        self.assertLess(v.forca, 6, 'profundidade absurda tem de ser reduzida sozinha')
        self.assertTrue(any('profundidade caiu' in x for x in v.avisos()))
        for t in (0, .5, .95):
            x, y, _ = v._campo(t)
            h, w = v.prof.shape
            self.assertGreater(min(x.min(), y.min()), -2)
            self.assertLess(max(x.max() - w, y.max() - h), 2)

    def test_borrao_de_movimento_so_quando_a_camera_corre(self):
        def nitidez(foco):
            v = self.viva(dur=.2, camera=[{'t': 0, 'foco': [.3, .3], 'zoom': 2}, {'t': .2, 'foco': foco, 'zoom': 2, 'passo': 'linear'}])
            return float(np.abs(np.diff(v.quadro(.1).astype(float).mean(2), axis=1)).mean())
        self.assertLess(nitidez([.7, .3]), .6 * nitidez([.302, .3]))

    def test_luz_acende_no_instante_e_so_naquele_pedaco(self):
        v = self.viva(luz=[{'em': [.5, .42], 'raio': .1, 'acende': .5}, {'em': [.5, .95], 'raio': .1, 'acende': .9}])
        antes, depois = v.quadro(.4).astype(float), v.quadro(.7).astype(float)
        self.assertGreater(depois[120:140, 80:100].mean(), 3 * antes[120:140, 80:100].mean())
        self.assertLess(depois[300:].mean(), .5 * depois[120:140, 80:100].mean(), 'o canto da outra luz ainda esta apagado')
        self.assertAlmostEqual(foto.aceso({'acende': .5}, .49), 0, delta=.05)
        self.assertAlmostEqual(foto.aceso({'apaga': .5}, 1.0), 0, delta=.02)
        with self.assertRaises(Erro):
            foto.conferir({'clipe': self.arq, 'luz': [{'em': [.5, .5]}]})

    def test_vapor_anda_e_nao_mexe_no_objeto_nem_no_rosto(self):
        v = self.viva(vapor=[{'em': [.5, .8], 'raio': .3}], rostos=[[.75, .75, .06]])
        a, b = v.quadro(0).astype(float), v.quadro(.4).astype(float)
        dif = np.abs(a - b).mean(2)
        self.assertGreater(dif[215:300, 60:120].mean(), 2, 'a fumaca ficou parada')
        self.assertLess(dif[:180].mean(), .5, 'a caixa e a parede nao podem andar')
        h, w = v.prof.shape
        self.assertLess(float(v.vapores[0]['amp'][int(.75 * h), int(.75 * w)]), .5, 'rosto nao anda')
        with self.assertRaises(Erro):                                        # em cima de um objeto nao ha vapor
            self.viva(funda=True, vapor=[{'em': [.4, .42], 'raio': .02}])

    def test_foco_troca_de_um_detalhe_a_outro(self):
        v = self.viva(funda=True, nitido=[{'t': 0, 'em': [.5, .42]}, {'t': .8, 'em': [.2, .2]}])

        def nitidez(t):
            q = v.quadro(t).astype(float).mean(2)
            return float(np.abs(np.diff(q[20:70, 20:70], axis=1)).mean())
        self.assertGreater(nitidez(.9), 2 * nitidez(0), 'a parede do fundo so fica nitida quando o foco chega nela')

    def test_chave_segue_passa_sem_parar_e_foto_deitada_fica_em_pe(self):
        ch = [{'t': 0, 'foco': [.2, .5]}, {'t': 1, 'foco': [.5, .5], 'passo': 'segue'}, {'t': 2, 'foco': [.8, .5]}]
        t = np.arange(0, 2, 1 / 30)
        _, c, _, _ = foto.trajeto(ch, t)
        v = np.diff(c[:, 0]) * 30
        self.assertGreater(v[29], .2, 'parou na chave do meio')
        self.assertTrue((v > -1e-6).all())
        im = Image.open(self.arq)
        ex = im.getexif()
        ex[274] = 6
        im.save(self.p / 'midia' / 'deitada.jpg', exif=ex)
        self.assertEqual(foto.abrir(self.p / 'midia' / 'deitada.jpg').size, im.size[::-1])

    def test_sem_opencv_o_quadro_e_o_mesmo(self):
        if not foto._cv2():
            self.skipTest('sem opencv')
        a = self.viva(funda=True).quadro(.3).astype(float)
        with mock.patch.object(foto, '_cv2', lambda: None):
            b = self.viva(funda=True).quadro(.3).astype(float)
        self.assertLess(np.abs(a - b).mean(), 1.5)


@unittest.skipUnless(tm.TEM and TEM, 'sem librosa/numpy/scipy/ffmpeg')
class FotoNoMapa(Foto):
    """a foto viva dentro da montagem, no tempo da musica"""
    for _n in [n for n in dir(Foto) if n.startswith('test_')]:
        locals()[_n] = None                                                  # os testes de cima nao rodam de novo

    def setUp(self):
        super().setUp()
        bat = [{'t': round(i * .5, 3), 'um': i % 4 == 0} for i in range(8)]
        gravar(self.p / 'musica' / 'trecho-livre.json', {
            'faixa': 'faixa.wav', 'nome': 't', 'motivo': 't', 'duracao': 4.0, 'fim_musical': 4.0, 'virada': 2.0, 'bpm': 120, 'periodo': .5, 'segmentos': [[0, 4]],
            'emendas': [], 'batidas': bat, 'compassos': [{'t': 0.0, 'parte': 'subida'}, {'t': 2.0, 'parte': 'virada'}], 'golpes': [{'t': b['t'], 'forca': .8} for b in bat], 'voz': [], 'canta': False})
        ff('-f', 'lavfi', '-i', 'sine=f=200:d=4:r=48000', '-ac', '2', self.p / 'musica' / 'trecho-livre.wav')

    def mapa(self, *planos, **mais):
        from nexmotor import montagem
        return montagem.preparar({'trecho': 'musica/trecho-livre.json', 'planos': list(planos), **mais}, self.p)

    def test_batida_e_virada_viram_tempo_do_plano(self):
        cam = [{'t': 0, 'foco': [.3, .4], 'zoom': 1.6}, {'t': 'virada', 'foco': [.6, .4], 'zoom': 1.2}]
        m = self.mapa({'ate': 1.0, 'clipe': f'midia/{NOME}', 'ideia': 'chega', 'camera': cam[:1], 'atravessa': 'esquerda'},
                      {'clipe': f'midia/{NOME}', 'ideia': 'acende', 'camera': cam, 'luz': [{'em': [.5, .4], 'acende': 'virada'}],
                       'nitido': [{'t': 0, 'em': [.5, .4]}, {'t': 'virada', 'em': [.2, .2]}]}, duracao=3)
        a, b = m['planos']
        self.assertEqual((a['sai'], b['entra']), ('esquerda', 'esquerda'))
        self.assertAlmostEqual(b['luz'][0]['acende'], 1.0, places=2)
        self.assertAlmostEqual(b['nitido'][1]['t'], 1.0, places=2)
        self.assertTrue(foto.viva(b))

    def test_efeito_de_foto_em_clipe_e_parede_no_fim_sao_recusados(self):
        ff('-f', 'lavfi', '-i', 'testsrc=s=180x320:r=30:d=4', '-pix_fmt', 'yuv420p', self.p / 'c.mp4')
        with self.assertRaises(Erro):
            self.mapa({'clipe': 'c.mp4', 'ideia': 'i', 'luz': [{'em': [.5, .5], 'acende': 1}]}, duracao=2)
        with self.assertRaises(Erro):
            self.mapa({'clipe': f'midia/{NOME}', 'ideia': 'i', 'camera': [{'t': 0}], 'atravessa': 'cima'}, duracao=2)

    def test_o_video_sai_com_a_foto_viva_e_a_parede_escura_no_corte(self):
        from nexmotor import montagem
        cam = [{'t': 0, 'foco': [.4, .4], 'zoom': 1.6}, {'t': 1, 'foco': [.6, .45], 'zoom': 1.3}]
        gravar(self.p / 'montagem.json', {'trecho': 'musica/trecho-livre.json', 'duracao': 2, 'planos': [
            {'ate': 1.0, 'clipe': f'midia/{NOME}', 'ideia': 'a', 'camera': cam, 'atravessa': 'direita'},
            {'clipe': f'midia/{NOME}', 'ideia': 'b', 'camera': cam, 'cor': {'luz': .9, 'calor': .3}}]})
        antes = os.getcwd()
        os.chdir(self.tmp)
        try:
            calado(montagem.montar, 'meu projeto/montagem.json', 'meu projeto/saida')
        finally:
            os.chdir(antes)
        v = self.p / 'saida' / 'com-musica.mp4'
        ff('-i', v, '-vf', 'scale=90:160', self.tmp / 'q%03d.png')
        luz = [np.asarray(Image.open(q).convert('L')).mean() for q in sorted(self.tmp.glob('q*.png'))]
        self.assertEqual(len(luz), 60)
        self.assertLess(min(luz[28:32]), .45 * luz[15], 'o corte passa pela parede escura')
        self.assertGreater(luz[45], 60)

    def test_luz_que_acende_no_golpe_ja_sai_acesa_e_sem_veu_branco(self):
        from nexmotor import montagem
        cam = [{'t': 0, 'foco': [.5, .42], 'zoom': 1.5}]
        gravar(self.p / 'montagem.json', {'trecho': 'musica/trecho-livre.json', 'duracao': 3, 'planos': [
            {'ate': 'virada-0.01', 'clipe': f'midia/{NOME}', 'ideia': 'a', 'camera': cam, 'cor': {'luz': .02}},
            {'clipe': f'midia/{NOME}', 'ideia': 'b', 'camera': cam, 'golpe': 'virada', 'principal': True, 'luz': [{'em': [.5, .42], 'raio': .3, 'acende': 'virada'}]}]})
        calado(montagem.montar, self.p / 'montagem.json', self.p / 'saida')
        ff('-i', self.p / 'saida' / 'com-musica.mp4', '-vf', 'scale=90:160', self.tmp / 'q%03d.png')
        q = [np.asarray(foto.abrir(f).convert('L')).astype(float) for f in sorted(self.tmp.glob('q*.png'))]
        self.assertLess(q[58].mean(), 30)
        self.assertGreater(q[60][70:90, 40:50].mean(), 150, 'no quadro do golpe a luz ja esta acesa')
        self.assertGreater(np.ptp(q[60]), .8 * np.ptp(q[75]), 'o contraste nao pode sumir sob um veu')

    def test_so_se_iguala_a_cor_dentro_do_mesmo_lugar(self):
        from nexmotor import montagem
        medir = lambda *m: [tuple(np.asarray(v, float) for v in x) for x in m]          # noqa: E731
        frio, quente = ([5] * 3, [60, 90, 150], [200] * 3), ([20] * 3, [160, 100, 50], [250] * 3)
        planos = [{'clipe': 'a'}, {'clipe': 'b'}]
        luts, disse = calado(montagem.igualar, {'planos': planos}, medir(frio, quente))
        self.assertIsNotNone(luts[0])
        self.assertIn('lugar', disse)
        luts, disse = calado(montagem.igualar, {'planos': [{'lugar': 'rua'}, {'lugar': 'forno'}]}, medir(frio, quente))
        parado = np.arange(256)
        for t in luts:
            self.assertTrue(t is None or np.abs(np.asarray(t).astype(int) - parado).max() <= 1, 'lugares diferentes nao se misturam')
        self.assertEqual(disse, '')
        self.assertEqual(montagem.igualar({'planos': planos, 'igualar_cor': 0}, medir(frio, quente)), [None, None])
        self.assertIsNone(calado(montagem.igualar, {'planos': [{'cor': {'luz': 1}}, {}]}, medir(frio, quente))[0][0])

    def test_clipe_com_a_duracao_exata_serve(self):
        from nexmotor import montagem
        ff('-f', 'lavfi', '-i', 'testsrc=s=180x320:r=30:d=2', '-pix_fmt', 'yuv420p', self.p / 'dois segundos.mp4')
        plano = {'clipe': 'dois segundos.mp4', 'ideia': 'i', 'gesto': 0, 'golpe': 0}
        m = montagem.planejar(self.mapa(plano, duracao=2))
        self.assertAlmostEqual(float(m['planos'][0]['fontes'][-1]), 59 / 30, delta=.01)
        with self.assertRaises(Erro):
            montagem.planejar(self.mapa(plano, duracao=2.2))


if __name__ == '__main__':
    unittest.main()

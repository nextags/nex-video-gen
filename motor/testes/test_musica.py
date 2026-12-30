"""Musica e montagem, com faixa sintetica de batida conhecida (128 bpm, virada no compasso 9) e clipes sinteticos."""
import shutil
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from comum import TEM_FFMPEG, Base, calado, ff, gravar

try:
    import librosa  # noqa: F401
    import numpy as np
    import scipy  # noqa: F401
    TEM = TEM_FFMPEG
except ImportError:
    TEM = False

from nexmotor.util import Erro, ler

BPM, BEAT, BARRA, VIRADA_COMPASSO, COMPASSOS = 128, 60 / 128, 240 / 128, 8, 24
ATRASO = 0.2                                                                 # o primeiro tempo nao esta no zero


def faixa_sintetica(sr=48000):
    """entrada e subida sem grave ate o compasso 9; dai, bumbo forte e baixo. Acorde muda a cada compasso."""
    rng = np.random.default_rng(3)
    x = np.zeros(int((ATRASO + COMPASSOS * BARRA + 0.5) * sr))

    def por(t0, som):
        i = int(round(t0 * sr))
        x[i:i + len(som)] += som[:len(x) - i]

    tt = np.arange(int(0.18 * sr)) / sr
    bumbo = np.sin(2 * np.pi * (50 + 110 * np.exp(-tt / 0.03)) * tt) * np.exp(-tt / 0.06)
    caixa = rng.standard_normal(int(0.08 * sr)) * np.exp(-np.arange(int(0.08 * sr)) / (0.015 * sr))
    prato = np.diff(rng.standard_normal(int(0.03 * sr) + 1)) * np.exp(-np.arange(int(0.03 * sr)) / (0.006 * sr))
    notas = [220.0, 174.6, 261.6, 196.0]
    for c in range(COMPASSOS):
        forte = c >= VIRADA_COMPASSO
        t = np.arange(int(BARRA * sr)) / sr
        f = notas[c % 4]
        por(ATRASO + c * BARRA, 0.07 * (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.5 * t)) * np.minimum(1, t * 40))
        for b in range(4):
            t0 = ATRASO + c * BARRA + b * BEAT
            por(t0, bumbo * (0.85 if forte else 0.22) * (1.15 if b == 0 else 1.0))
            if b % 2:
                por(t0, caixa * (0.25 if forte else 0.08))
            por(t0 + BEAT / 2, prato * 0.12)
            if forte:
                s = np.arange(int(BEAT * 0.8 * sr)) / sr
                por(t0 + BEAT * 0.12, 0.3 * np.sin(2 * np.pi * f / 4 * s) * np.minimum(1, s * 100))
    x = (0.8 * x / np.abs(x).max()).astype('float32')
    return np.stack([x, x], axis=1)


@unittest.skipUnless(TEM, 'sem librosa/numpy/scipy/ffmpeg')
class Musica(Base):
    @classmethod
    def setUpClass(cls):
        import tempfile

        from nexmotor import musica
        cls.m = musica
        cls.dir = Path(tempfile.mkdtemp(prefix='nex-musica-'))
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.faixa = musica.salvar(faixa_sintetica(), cls.dir / 'faixa.wav')
        with mock.patch.object(musica, '_batidas_beat_this', lambda *_: None):    # o teste nao baixa modelo
            cls.a = musica.analisar(cls.faixa, cls.dir / 'an', vozes=False)
            cls.trechos = musica.cortar(cls.faixa, 15, cls.dir / 'an', analise=cls.a)

    def test_acerta_andamento_batidas_compasso_e_virada(self):
        a = self.a
        self.assertAlmostEqual(a['bpm'], BPM, delta=0.3)
        certas = [ATRASO + i * BEAT for i in range(COMPASSOS * 4)]
        perto = [min(abs(b - c) for c in certas) for b in a['batidas'] if ATRASO - 0.1 < b < certas[-1] + 0.1]
        self.assertGreater(len(perto), len(certas) - 4)
        self.assertLess(float(np.percentile(perto, 95)), 0.025, 'batida a mais de 25 ms')
        um = min(a['compassos'], key=lambda c: abs(c[0] - (ATRASO + 4 * BARRA)))[0]
        self.assertAlmostEqual(um, ATRASO + 4 * BARRA, delta=0.03, msg='primeiro tempo do compasso errado')
        self.assertAlmostEqual(a['virada']['t'], ATRASO + VIRADA_COMPASSO * BARRA, delta=0.03)
        self.assertIn('virada', [p['nome'] for p in a['partes']])
        self.assertTrue((self.dir / 'an' / 'confere.mp3').exists())

    def test_tres_trechos_emendas_sem_salto(self):
        self.assertEqual(len(self.trechos), 3)
        for t in self.trechos:
            self.assertAlmostEqual(t['duracao'], 15, delta=1.2)
            self.assertTrue(t['motivo'])
            for p, q in t['blocos']:
                self.assertLess(p, q)
            for e in t['emendas']:
                self.assertLess(abs(e['salto_db']), 3.5)
                self.assertLess(e['estalo_x'], 1.6)
                self.assertLess(abs(e['erro_de_fase_ms']), 15)

    def test_emenda_fora_de_fase_e_acusada(self):
        x = self.m.carregar(self.faixa)
        seg = [(ATRASO, ATRASO + 4 * BARRA), (ATRASO + 12 * BARRA + 0.11, ATRASO + 16 * BARRA)]
        y, em, _ = self.m.montar_trecho(x, seg)
        self.assertGreater(abs(self.m.medir_emenda(y, em[0]['t'], BEAT)['erro_de_fase_ms']), 60)

    def test_recurso_sem_motivo_nao_entra(self):
        x = self.m.carregar(self.faixa)
        with self.assertRaises(Erro):
            self.m.aplicar_recursos(x, [{'tipo': 'abafar', 'de': 1, 'ate': 2}])
        y = self.m.aplicar_recursos(x, [{'tipo': 'silencio', 'de': 2, 'ate': 2.2, 'motivo': 'o ar some antes do golpe'}])
        self.assertLess(float(np.abs(y[int(2.05 * 48000):int(2.19 * 48000)]).max()), 1e-4)
        self.assertTrue(np.allclose(y[:int(1.9 * 48000)], x[:int(1.9 * 48000)]))

    def test_volume_final_e_musica_abaixa_na_fala(self):
        x = self.m.carregar(self.faixa)[:6 * 48000]
        y = self.m.normalizar(x)
        v = self.m.medir(y)
        self.assertAlmostEqual(v['lufs'], -14, delta=0.5)
        self.assertLessEqual(v['pico_db'], -1.0)
        t = np.arange(6 * 48000) / 48000
        fala = np.stack([0.1 * np.sin(2 * np.pi * 300 * t) * ((t > 1) & (t < 2.5))] * 2, axis=1)
        mix, sem = self.m.mixar(len(x), x, fala=fala, falas=[(1.0, 2.5)], sob_a_voz_db=18, musica_volta_em=3.0)
        fundo = mix - sem
        dentro, depois = self.m.rms_db(fundo[int(1.3 * 48000):int(2.3 * 48000)]), self.m.rms_db(fundo[int(3.1 * 48000):int(4 * 48000)])
        self.assertLess(dentro, self.m.rms_db(sem[int(1.3 * 48000):int(2.3 * 48000)]) - 15)
        self.assertGreater(depois - dentro, 10)

    def test_antes_da_primeira_palavra_a_musica_toca_cheia(self):
        x = self.m.carregar(self.faixa)[:6 * 48000]
        t = np.arange(6 * 48000) / 48000
        fala = np.stack([0.1 * np.sin(2 * np.pi * 300 * t) * ((t > 2) & (t < 3))] * 2, axis=1)
        mix, sem = self.m.mixar(len(x), x, fala=fala, falas=[(2.0, 3.0)], sob_a_voz_db=18, musica_volta_em=4.0)
        fundo = mix - sem
        self.assertTrue(np.allclose(fundo[:int(1.7 * 48000)], x[:int(1.7 * 48000)], atol=1e-4))
        depois_da_frase = self.m.rms_db(fundo[int(3.2 * 48000):int(3.9 * 48000)]) - self.m.rms_db(x[int(3.2 * 48000):int(3.9 * 48000)])
        self.assertLess(depois_da_frase, -6, 'a musica voltou antes da virada')
        y = self.m.aplicar_recursos(x, [{'tipo': 'volume', 'de': 1, 'ate': 2, 'de_db': -12, 'ate_db': 0, 'motivo': 'vem de dentro da casa'}])
        self.assertTrue(np.allclose(y[int(1.01 * 48000)], x[int(1.01 * 48000)] * 10 ** (-11.88 / 20), atol=1e-4))

    def test_montagem_poe_o_gesto_no_golpe(self):
        from nexmotor import montagem
        clarao = self.dir / 'clarao.mp4'                                     # fica claro aos 3,0 s
        ff('-f', 'lavfi', '-i', 'color=c=0x101010:s=320x180:r=30:d=8', '-vf',
           "drawbox=x=120:y=40:w=80:h=100:color=white:t=fill:enable='gte(t,3)'", '-pix_fmt', 'yuv420p', clarao)
        movel = self.dir / 'movel.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc=s=320x180:r=30:d=8', '-pix_fmt', 'yuv420p', movel)
        trecho = next(t for t in self.trechos if t['virada'])
        k = self.trechos.index(trecho) + 1
        mapa = {'trecho': f'an/trecho-{k}.json', 'formato': '9:16', 'duracao': round(trecho['virada'] + 1.0, 2), 'planos': [
            {'ate': 'virada-0.9', 'clipe': 'movel.mp4', 'ideia': 'preparacao', 'gesto': 1.0},
            {'clipe': 'clarao.mp4', 'ideia': 'a virada acende tudo', 'golpe': 'virada', 'principal': True,
             'gesto': {'tipo': 'clarao', 'janela': [1, 5]}, 'rampa': {'no_golpe': 1.0, 'fora': 1.6, 'janela': 0.4}}]}
        gravar(self.dir / 'mapa.json', mapa)
        m, _ = calado(montagem.montar, self.dir / 'mapa.json', self.dir / 'saida')
        p = m['planos'][1]
        self.assertAlmostEqual(p['gesto_s'], 3.0, delta=0.05)
        r = ler(self.dir / 'saida' / 'entrega.json')
        golpe = r['golpes'][0]
        self.assertLessEqual(golpe['distancia_quadros'], 1.0)
        self.assertLessEqual(abs(golpe['medido_no_video_quadros']), 1, 'no video pronto o clarao nao caiu no golpe')
        for nome in ('com-musica.mp4', 'sem-musica.mp4', 'faixa-editada.wav', 'golpes.jpg', 'tira.jpg', 'MAPA.md', 'ENTREGA.md'):
            self.assertTrue((self.dir / 'saida' / nome).exists(), nome)
        self.assertAlmostEqual(r['audio']['com']['lufs'], -14, delta=0.5)

    def test_portao_da_amostra_e_arquivo_editado(self):
        from nexmotor import montagem, projeto
        p = self.tmp / 'edit'
        for f in ('an', 'saida'):
            (p / f).mkdir(parents=True)
        k = self.trechos.index(next(t for t in self.trechos if t['virada'])) + 1
        for ext in ('json', 'wav'):
            shutil.copy(self.dir / 'an' / f'trecho-{k}.{ext}', p / 'an' / f't.{ext}')
        ff('-f', 'lavfi', '-i', 'testsrc=s=320x180:r=30:d=8', '-pix_fmt', 'yuv420p', p / 'a.mp4')
        ff('-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=30:d=8', '-pix_fmt', 'yuv420p', p / 'b.mp4')
        v = ler(p / 'an' / 't.json')['virada']
        mapa = {'trecho': 'an/t.json', 'duracao': v + 1, 'planos': [{'ate': v - 5.1, 'clipe': 'a.mp4', 'ideia': 'antes', 'gesto': 1.0, 'foco': .5},
                                                                    {'clipe': 'b.mp4', 'ideia': 'o golpe', 'golpe': 'virada', 'gesto': 5.5, 'foco': .5}]}
        gravar(p / 'montagem.json', mapa)
        gravar(p / 'estado.json', {'aprovado': {}, 'historico': []})
        pedir = lambda **o: montagem.executar(SimpleNamespace(cmd='montar', projeto=str(p), **{'rascunho': False, 'amostra': False, 'so_conferir': False,      # noqa: E731
                                                                                                'sem_amostra': False, 'trocar': False, **o}))
        with self.assertRaises(Erro):
            calado(pedir)                                                    # sem amostra o video inteiro nao sai
        calado(pedir, amostra=True)
        self.assertIn('nao aprovou', montagem.problema(p))
        calado(montagem.aprovar, p)
        self.assertEqual(projeto.proximo(p)[0], 'Video')
        mapa['planos'][0].update(ideia='outra ideia', gesto=2.0)             # fora do trecho mostrado: o sim continua
        gravar(p / 'montagem.json', mapa)
        self.assertIsNone(montagem.problema(p))
        calado(pedir)
        calado(projeto.concluir, p)
        final = p / 'saida' / 'com-musica.mp4'
        final.write_bytes(final.read_bytes() + b'editado')
        with self.assertRaises(Erro):
            calado(pedir)                                                    # nao passa por cima do que a pessoa editou
        self.assertTrue(final.read_bytes().endswith(b'editado'))
        self.assertEqual([x.name for x in (p / 'saida').iterdir() if x.name.startswith('.montagem')], [])
        mapa['planos'][1]['zoom'] = 1.4
        gravar(p / 'montagem.json', mapa)
        self.assertIn('planos', montagem.problema(p))                        # mudou o que ela viu: pede outra amostra

    def test_a_curva_da_musica_e_uma_so(self):
        from nexmotor import som
        g = self.m.abaixar_na_fala(4 * 48000, [(1.0, 1.4), (1.7, 2.0)], -14)
        em = lambda t: round(20 * float(np.log10(g[int(t * 48000)])), 1)     # noqa: E731
        self.assertEqual([em(.8), em(1.2), em(1.55), em(1.9), em(2.5)], [0, -14, -14, -14, 0])      # pausa curta nao faz a musica pular
        self.assertEqual(len(som.juntar_falas([(1.0, 1.4), (1.7, 2.0)])), 1)
        t = np.arange(4 * 48000) / 48000
        tom = np.stack([.2 * np.sin(2 * np.pi * 440 * t)] * 2, axis=1)
        a = self.m.salvar(tom, self.tmp / 'a.wav')
        ff('-i', a, '-af', som._filtro_da_musica([(1.0, 1.4), (1.7, 2.0)], -14), '-c:a', 'pcm_f32le', self.tmp / 'b.wav')
        b = self.m.carregar(self.tmp / 'b.wav')
        for de, ate in ((.2, .8), (1.05, 1.95), (2.5, 3.5)):
            i, j = int(de * 48000), int(ate * 48000)
            self.assertAlmostEqual(self.m.rms_db(b[i:j]), self.m.rms_db(tom[i:j] * g[i:j, None]), delta=.3)

    def test_mapa_sem_ideia_ou_com_dois_principais_e_recusado(self):
        from nexmotor import montagem
        meta = {'trecho': 'an/trecho-1.json'}
        (self.dir / 'c.mp4').write_bytes(b'x')
        with self.assertRaises(Erro):
            montagem.preparar({**meta, 'planos': [{'clipe': 'c.mp4'}]}, self.dir)
        um = {'clipe': 'c.mp4', 'ideia': 'i', 'principal': True}
        with self.assertRaises(Erro):
            montagem.preparar({**meta, 'planos': [{**um, 'ate': 3, 'golpe': 1}, {**um, 'golpe': 4}]}, self.dir)

    def test_camera_lenta_que_travaria_e_recusada(self):
        from nexmotor import montagem
        with self.assertRaises(Erro):
            montagem.curva({'n0': 0, 'n1': 60, 'golpe_t': 1.0, 'velocidade': 0.3}, 30)
        s, gn = montagem.curva({'n0': 0, 'n1': 60, 'golpe_t': 1.0, 'rampa': {'no_golpe': 0.5, 'fora': 2.0}}, 60)
        self.assertEqual(float(s[gn]), 0.0)
        self.assertTrue((np.diff(s) > 0).all())

    # ---- o que a edicao pede dentro do plano
    def _mapa(self, nome, planos, **mais):
        k = self.trechos.index(next(t for t in self.trechos if t['virada'])) + 1
        gravar(self.dir / nome, {'trecho': f'an/trecho-{k}.json', 'formato': '9:16', 'planos': planos, **mais})
        return self.dir / nome

    def test_camera_vai_reto_ao_alvo_e_chega_na_chave(self):
        from nexmotor import montagem
        p = {'camera': [{'t': 0, 'zoom': 1, 'foco': [0.5, 0.5]}, {'t': 1.0, 'zoom': 4, 'foco': [0.8, 0.3], 'passo': 'arranca'},
                        {'t': 2.0, 'zoom': 4, 'foco': [0.6, 0.3], 'passo': 'linear'}]}
        zoom, centro = montagem.camera(p, 61)
        self.assertAlmostEqual(zoom[30], 4, places=3)
        self.assertTrue(np.allclose(centro[30], [0.8, 0.3], atol=1e-3))
        self.assertTrue(np.allclose(centro[60], [0.6, 0.3], atol=1e-3))
        self.assertTrue(np.isfinite(centro).all() and (np.diff(zoom[:31]) > 0).all())
        # em linha reta: o ponto fixo da aproximacao nao sai do lugar na tela
        fixo = (np.array([0.8, 0.3]) * 4 - 0.5) / 3
        tela = (fixo - centro[1:30]) * zoom[1:30, None]
        self.assertLess(float(np.ptp(tela, axis=0).max()), 1e-3)
        quadro = np.zeros((200, 200, 3), 'uint8')
        quadro[58:63, 158:163] = 255
        img = np.asarray(montagem.cortar_quadro(quadro, [0.8, 0.3], 100, 100, 4)).astype(float).sum(axis=2)
        y, x = np.unravel_index(img.argmax(), img.shape)
        self.assertLess(max(abs(x - 50), abs(y - 50)), 8, 'o foco tem de ficar no meio da tela')
        with self.assertRaises(Erro):
            montagem.camera({'camera': [{'t': 0}, {'t': 1, 'passo': 'pula'}]}, 30)

    def test_velocidade_muda_dentro_do_plano_e_o_toque_continua_no_golpe(self):
        from nexmotor import montagem
        s, gn = montagem.curva({'n0': 0, 'n1': 60, 'golpe_t': 1.0, 'velocidade': [[-0.5, 2], [0, 2], [0, 1], [0.5, 1], [0.5, 0]]}, 30)
        self.assertEqual((gn, float(s[gn])), (30, 0.0))
        v = np.diff(s) * 30
        self.assertAlmostEqual(v[20], 2, places=2)
        self.assertAlmostEqual(v[35], 1, places=2)
        self.assertTrue(np.allclose(v[47:], 0, atol=1e-6), 'zero congela')
        with self.assertRaises(Erro):
            montagem.curva({'n0': 0, 'n1': 60, 'golpe_t': 1.0, 'velocidade': [[0, 1], [0.2, 0.4]]}, 30)

    def test_foto_ganha_profundidade_a_frente_anda_mais_que_o_fundo(self):
        from PIL import Image
        from nexmotor import montagem
        png = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
        png.paste((255, 0, 0, 255), (45, 45, 55, 55))
        png.save(self.dir / 'frente.png')

        def onde(foco):
            fundo = Image.new('RGB', (200, 200))
            im = montagem.por_camadas(fundo, [{'arquivo': self.dir / 'frente.png', 'perto': 1.5}], 1.2, foco, 1.2, [0.5, 0.5])
            return float(np.nonzero(np.asarray(im)[..., 0] > 128)[1].mean())
        andou = onde([0.5, 0.5]) - onde([0.6, 0.5])
        self.assertAlmostEqual(andou, 0.1 * 1.2 * 200 * 1.5, delta=1.5)

    def test_pessoa_da_fala_fica_com_a_boca_na_voz(self):
        from nexmotor import montagem, musica
        pessoa = self.dir / 'pessoa.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc=s=180x320:r=30:d=4', '-f', 'lavfi', '-i', 'sine=f=300:d=4', '-pix_fmt', 'yuv420p', '-shortest', pessoa)
        gravar(self.dir / 'pal.json', [{'w': 'oi', 's': 0.0, 'e': 1.5}])
        fala = {'arquivo': 'pessoa.mp4', 'palavras': 'pal.json', 'em': 0.8}
        planos = [{'ate': 1.4, 'clipe': 'pessoa.mp4', 'ideia': 'a imagem chega antes da voz', 'gesto': 2.0},
                  {'clipe': 'fala', 'ideia': 'ela fala'}]
        arq = self._mapa('fala.json', planos, duracao=3, fala=fala)
        m = montagem.planejar(montagem.preparar(ler(arq), self.dir))
        self.assertAlmostEqual(float(m['planos'][1]['fontes'][0]), 1.4 - 0.8, delta=0.02)
        (self.dir / 'mix').mkdir(exist_ok=True)
        montagem.mixar(m, self.dir / 'mix')
        sem = musica.carregar(self.dir / 'mix' / 'sem.wav')
        self.assertLess(float(np.abs(sem[:int(0.75 * 48000)]).max()), 1e-3, 'a voz entrou antes da hora')
        self.assertGreater(float(np.abs(sem[int(0.9 * 48000):int(1.2 * 48000)]).max()), 0.02)
        planos[1]['velocidade'] = 1.5
        with self.assertRaises(Erro):
            montagem.planejar(montagem.preparar(ler(self._mapa('fala2.json', planos, duracao=3, fala=fala)), self.dir))

    def test_rascunho_mostra_a_edicao_e_acusa_o_que_ficou_parado(self):
        from nexmotor import montagem
        ff('-f', 'lavfi', '-i', 'color=c=0x303030:s=320x180:r=30:d=4', '-pix_fmt', 'yuv420p', self.dir / 'parado.mp4')
        ff('-f', 'lavfi', '-i', 'color=c=0x202020:s=320x180:r=30:d=4', '-f', 'lavfi', '-i', 'testsrc=s=60x60:r=30:d=4', '-filter_complex',
           "[0][1]overlay=x='20+70*t':y=60", '-pix_fmt', 'yuv420p', self.dir / 'anda.mp4')
        planos = [{'ate': 2.0, 'clipe': 'parado.mp4', 'ideia': 'nada', 'gesto': 0.5, 'foco': 0.5},
                  {'clipe': 'anda.mp4', 'ideia': 'vai para a direita', 'gesto': 1.0, 'foco': 0.5}]
        calado(montagem.montar, self._mapa('ras.json', planos, duracao=4), self.dir / 'ras', rascunho=True)
        for nome in ('rascunho.mp4', 'tira.jpg', 'rascunho.json'):
            self.assertTrue((self.dir / 'ras' / nome).exists(), nome)
        r = ler(self.dir / 'ras' / 'rascunho.json')
        self.assertEqual(len(r['quase_parado_s']), 1)
        a, b = r['quase_parado_s'][0]
        self.assertEqual(a, 0.0)
        self.assertAlmostEqual(b, 2.0, delta=0.26)
        self.assertEqual(len(r['cortes']), 1)
        self.assertIn('direita', r['cortes'][0]['segue_para'])
        self.assertEqual(len(r['som_db_por_meio_s']), 8)


if __name__ == '__main__':
    unittest.main()

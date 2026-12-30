"""O acabamento de quem fala dentro da sala: escolha da sala, enquadramento, contorno, parede limpa, cor da mao, grao e conferencia."""
import json
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

from comum import Base, RAIZ, TEM_FFMPEG, TEM_NUMPY, calado, ff

from nexmotor import pessoa as P
from nexmotor.util import Erro

try:
    import cv2  # noqa: F401
    TEM_CV2 = True
except ImportError:
    TEM_CV2 = False
PECAS = RAIZ / 'motores' / 'longo' / 'pessoa'


def boneco(np, w=640, h=360, mao=None, fundo=(.80, .82, .80), bochecha=(.80, .56, .44), dx=0):
    """uma pessoa de formas simples: (rgb uint8, alfa 0..1, rosto em fracao)"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xx = xx - dx
    corpo = (np.abs(xx - w / 2) < w * .19) & (yy > h * .62)
    rosto = ((xx - w / 2) / (w * .075)) ** 2 + ((yy - h * .40) / (h * .20)) ** 2 < 1
    x = np.empty((h, w, 3), np.float32)
    x[:] = fundo
    x[corpo] = (.10, .10, .11)
    x[rosto] = bochecha
    a = corpo | rosto
    if mao is not None:
        m = ((xx - w * .72) / (w * .04)) ** 2 + ((yy - h * .55) / (h * .12)) ** 2 < 1
        x[m], a = mao, a | m
    r = np.random.default_rng(3).normal(0, .004, x.shape)
    return (np.clip(x + r, 0, 1) * 255).astype(np.uint8), a.astype(np.float32), [.425, .20, .15, .40]


@unittest.skipUnless(TEM_NUMPY, 'a sala pede numpy')
class Escolha(unittest.TestCase):
    def setUp(self):
        self.C = P._peca('cenario_pessoa')

    def test_formato_lado_e_distancia(self):
        ficha, C = self.C.achar(), self.C
        nome = lambda *a: P.Path(C.escolher(ficha, *a)[0]['arquivo']).name      # noqa: E731
        perto, longe = [.4, .3, .21, .38], [.45, .4, .10, .18]
        self.assertEqual(nome(1920, 1080, 'direita', perto), 'sala-quente-16x9.jpg')
        self.assertEqual(nome(1080, 1920, 'direita', [.3, .3, .5, .29]), 'sala-quente-9x16.jpg')
        self.assertEqual(nome(1920, 1080, 'esquerda', perto), 'sala-quente-esquerda-16x9.jpg')
        self.assertEqual(nome(1920, 1080, None, longe), 'sala-quente-aberta-16x9.jpg')
        arq, vira = C.escolher(ficha, 1080, 1920, 'esquerda', [.4, .3, .2, .12])
        self.assertTrue(arq['arquivo'].endswith('sala-quente-aberta-9x16.jpg') and vira)                 # a aberta so tem o abajur a direita: espelha
        self.assertEqual(C.escolher(C.achar('sala-quente-esquerda'), 1920, 1080, 'direita', perto)[0]['luz'], 'esquerda')      # o pedido manda

    def test_seis_salas_com_licenca_e_sem_a_foto_da_pessoa(self):
        nomes = sorted(p.name for p in self.C.PASTA.iterdir() if not p.name.startswith('.'))
        self.assertEqual(sum(n.endswith('.jpg') for n in nomes), 6)
        self.assertIn('LICENCAS.md', nomes)
        self.assertNotIn('prova.jpg', nomes)
        for c in self.C.catalogo()['cenarios']:
            self.assertTrue((self.C.PASTA / c['em_pe']).is_file())

    def test_abajur_escapa_de_tras_do_corpo(self):
        x, y, z = self.C.mostrar_abajur([.70, .46, .84, .535], [.55, .35, .30, .17], 1080, 1920)
        self.assertLess(z, 1)
        self.assertTrue(0 <= x <= 1 - z + 1e-6 and 0 <= y <= 1 - z + 1e-6)
        self.assertEqual(self.C.mostrar_abajur([.75, .39, .85, .54], [.35, .3, .2, .37], 1920, 1080), (0.0, 0.0, 1.0))

    def test_enquadramento(self):
        rosto, corpo = [.45, .337, .213, .379], [.26, .14, .87, 1]
        self.assertEqual(P.enquadrar(1920, 1080, rosto, corpo), (1920, 1080, [1.0, 0.0, 0.0], None))
        W, H, (k, dx, dy), aviso = P.enquadrar(1920, 1080, rosto, corpo, '9:16')
        self.assertEqual((W, H, aviso), (1080, 1920, None))
        self.assertGreaterEqual(dy + 1080 * k, H - 1)                                                    # o pe da filmagem nunca aparece no ar
        self.assertAlmostEqual((rosto[0] + rosto[2] / 2) * 1920 * k + dx, W / 2, delta=1)
        r = P.no_quadro(rosto, 1920, 1080, W, H, (k, dx, dy))
        self.assertLess(r[2], .58)
        self.assertAlmostEqual(r[2] * W / (r[3] * H), rosto[2] * 1920 / (rosto[3] * 1080), places=2)     # a escala e uma so: o rosto nao deforma
        self.assertIsNotNone(P.enquadrar(720, 1280, [.34, .22, .36, .2], [0, .12, 1, 1], '16:9')[3])     # corpo cortado dos dois lados: avisa


@unittest.skipUnless(TEM_NUMPY, 'a sala pede numpy')
class Luz(unittest.TestCase):
    def setUp(self):
        import numpy as np
        self.np, self.S = np, P._peca('sala_pessoa')

    def contorno(self, luz):
        _, a, rosto = boneco(self.np, 1920, 1080)
        return self.S.contorno(self.S.borra(a, 1.5), luz, rosto), a, rosto

    def test_laranja_do_lado_do_abajur_e_marinho_do_outro(self):
        np = self.np
        for luz in ('direita', 'esquerda'):
            c, a, _ = self.contorno(luz)
            c = c if luz == 'direita' else c[:, ::-1]
            h, w = c.shape[:2]
            c = c[int(h * .75):int(h * .90)]                                                             # o lado do corpo, reto dos dois lados
            dir_, esq = c[:, w // 2:].reshape(-1, 3), c[:, :w // 2].reshape(-1, 3)
            q, f = dir_[dir_.sum(1).argmax()], esq[esq.sum(1).argmax()]
            self.assertGreater(q[0], q[2] * 2)
            self.assertGreater(f[2], f[0] * 2)
            self.assertAlmostEqual(float(dir_.max(1).sum() / esq.max(1).sum()), 3.5, delta=.6)
            self.assertLess(float(c.max()), .16)                                                         # discreto

    def test_nada_no_meio_do_rosto_nem_onde_a_filmagem_corta(self):
        c, a, r = self.contorno('direita')
        h, w = c.shape[:2]
        meio = c[int((r[1] + .15 * r[3]) * h):int((r[1] + .85 * r[3]) * h), int((r[0] + .15 * r[2]) * w):int((r[0] + .85 * r[2]) * w)]
        self.assertLess(float(meio.max()), .004)
        self.assertLess(float(c[-2:, int(w * .40):int(w * .60)].max()), .01)

    def test_quadro_pronto_tem_grao_e_o_corpo_quase_a_mesma_cor(self):
        np, S = self.np, self.S
        rgb, a, rosto = boneco(np)
        fundo = np.full((360, 640, 3), .12, np.float32)
        sala = S.Sala(fundo, {'luz': 'direita', 'medidas': {'grao': 1}})
        x, y = sala.juntar(S.lin8(rgb), a, rosto, 0), sala.juntar(S.lin8(rgb), a, rosto, 1)
        self.assertEqual((x.shape, x.dtype), ((360, 640, 3), np.uint8))
        self.assertFalse(np.array_equal(x, y))                                                           # o grao anda
        chapa = x[10:60, 10:60].astype(np.float32)
        self.assertTrue(.5 < float(chapa.std()) < 4)
        miolo = np.s_[130:160, 305:335]
        self.assertLess(float(np.abs(x[miolo].mean((0, 1)) - rgb[miolo].mean((0, 1))).max()), 6)

    def test_sem_opencv_ainda_sai_e_a_dica_ensina(self):
        prova = ("import sys; sys.modules['cv2'] = None; sys.path.insert(0, %r); import numpy as np, sala_pessoa as S\n"
                 "assert S.cv2 is None and 'opencv' in S.SEM_CV2\n"
                 "s = S.Sala(np.full((90, 160, 3), .1, np.float32), {'luz': 'direita'}); p = np.zeros((90, 160, 4), np.uint8); p[30:, 60:100] = (200, 140, 110, 255)\n"
                 "q = list(S.filme(3, iter([p[..., :3]] * 3), lambda i: p, [{'r': [.4, .3, .2, .3]}] * 3, None, s))\n"
                 "assert len(q) == 3 and q[0].shape == (90, 160, 3) and q[0][60, 80, 0] > 150") % str(PECAS)
        r = subprocess.run([sys.executable, '-B', '-c', prova], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


@unittest.skipUnless(TEM_CV2, 'a limpeza e a cor da mao pedem o OpenCV')
class Pele(unittest.TestCase):
    TONS = {'clara': ((.86, .66, .56), (.80, .52, .48)), 'media': ((.74, .52, .40), (.70, .42, .36)), 'escura': ((.36, .235, .175), (.34, .19, .155))}

    def setUp(self):
        import numpy as np
        self.np, self.S = np, P._peca('sala_pessoa')

    def test_a_mao_vai_para_o_matiz_do_rosto_em_qualquer_tom(self):
        np, S = self.np, self.S
        for tom, (bochecha, mao) in self.TONS.items():
            with self.subTest(tom):
                rgb, a, r = boneco(np, mao=mao, bochecha=bochecha)
                x = rgb.astype(np.float32) / 255
                x[190:205, 440:480] = (.55, .56, .58)                                                    # um relogio de metal em cima da mao
                b = S.medir_bochecha(x, a, r)
                m = S.mascara_mao(x, a, r, b)
                antes = S.medir_mao(x, m)
                self.assertGreater(abs(S._volta(antes[0] - b[0])), 6)
                y = S.igualar(x, b, antes, m, None)
                self.assertLess(abs(S._volta(S.medir_mao(y, m)[0] - b[0])), 3)
                self.assertLess(float(np.abs(y[193:202, 445:475] - x[193:202, 445:475]).max()), .02)      # o relogio fica
                self.assertLess(float(np.abs(y[100:180, 300:340] - x[100:180, 300:340]).max()), .01)      # o rosto fica
                brilho = lambda v: float(S._lab(v[180:188, 455:465])[..., 0].mean())      # noqa: E731
                self.assertLess(abs(brilho(y) - brilho(x)), 1.5)

    def test_medida_alisada_nao_atravessa_emenda(self):
        s = [[10.0]] * 20 + [[50.0]] * 20
        v = [x[0] for x in self.S.alisar(s, [20], 5)]
        self.assertAlmostEqual(v[19], 10, places=3)
        self.assertAlmostEqual(v[20], 50, places=3)
        self.assertLess(self.S.alisar(s, [], 5)[25][0], 50)


@unittest.skipUnless(TEM_CV2, 'a limpeza e a cor da mao pedem o OpenCV')
class Parede(unittest.TestCase):
    def setUp(self):
        import numpy as np
        self.np, self.S = np, P._peca('sala_pessoa')

    def amostras(self, mexe=0):
        np = self.np
        sorte, fora = np.random.default_rng(5), []
        for i in range(12):
            rgb, a, _ = boneco(np, dx=(i - 6) * 3)
            if mexe:
                rgb = rgb.copy()
                listra = (np.arange(640) // 40 % 2 * 90).astype(np.uint8)
                rgb[a < .5] = np.roll(np.broadcast_to(listra[None, :, None], rgb.shape), int(sorte.integers(0, 80)), axis=1)[a < .5]
            fora.append((rgb, (a * 255).astype(np.uint8)))
        return fora

    def test_camera_fixa_serve_e_camera_na_mao_avisa(self):
        p = self.S.Placa(self.amostras())
        self.assertTrue(p.serve)
        self.assertLess(float(self.np.abs(p.B[20:60] - self.np.float32([.80, .82, .80])).max()), .03)
        q = self.S.Placa(self.amostras(mexe=1))
        self.assertFalse(q.serve)
        self.assertIn('camera', q.motivo)

    def test_tira_a_parede_que_o_recorte_deixou(self):
        np, S = self.np, self.S
        placa = S.Placa(self.amostras())
        rgb, a, r = boneco(np)
        gordo = S._dil((a * 255).astype(np.uint8), 2)                                                    # um recorte com 2 px de parede em volta
        cor, novo, mudou = S.limpar(placa, rgb, gordo, rgb, r)
        borda = (gordo > 200) & (S._dil(a, 1) < .5)
        borda[-6:] = False
        self.assertLess(float(novo[borda].mean()), .25)
        self.assertGreater(float(novo[S._ero(a, 3) > .5].min()), .97)                                    # e por dentro nada some
        outra = np.roll(rgb, 60, axis=1).copy()
        outra[:, :300] = 40
        self.assertIsNone(S.limpar(placa, outra, gordo, outra, r))                                       # a camera mexeu neste quadro: nao arrisca

    def test_mao_que_o_recorte_perdeu_volta(self):
        np, S = self.np, self.S
        placa = S.Placa(self.amostras())
        rgb, a, r = boneco(np, mao=(.78, .52, .42))
        so_corpo = boneco(np)[1]
        cor, novo, _ = S.limpar(placa, rgb, (so_corpo * 255).astype(np.uint8), rgb, r)
        mao = S._ero(((a > .5) & (so_corpo < .5)).astype(np.uint8), 4) > 0
        self.assertGreater(float(novo[mao].min()), .9)
        azul = boneco(np, mao=(.2, .3, .8))[0]                                                           # um objeto que nao e pele nao entra sozinho
        self.assertLess(float(S.limpar(placa, azul, (so_corpo * 255).astype(np.uint8), azul, r)[1][mao].max()), .1)

    def cena(self, vao=22, sombra=None):
        """numa parede clara, um cacho com furo na beira do cabelo e dois dedos borrados com um vao entre eles; o recorte pegou tudo junto"""
        np, S = self.np, self.S
        W, H = 1280, 720
        x, a, r = boneco(np, W, H)
        x = x.astype(np.float32) / 255
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        parede = np.float32([.80, .82, .80]) * (np.ones((H, W, 1), np.float32) if sombra is None else sombra(xx, yy)[..., None])
        x[a == 0] = parede[a == 0]
        bola = lambda cx, cy, q: (xx - cx) ** 2 + (yy - cy) ** 2 < q * q      # noqa: E731
        cabelo = bola(570, 190, 62) | bola(520, 215, 26)
        furo = bola(518, 215, 11)
        x[cabelo] = .05, .04, .04
        x[furo] = parede[furo]
        brilho = (np.abs(yy - 190 - (xx - 590) * .3) < 2) & (np.abs(xx - 590) < 16)                      # o fio que brilha, bem dentro do cabelo
        x[brilho] = .46
        dente = (np.abs(yy - 350) < 4) & (np.abs(xx - 640) < 14)
        x[dente] = (.78, .79, .76)
        x0, x1 = 790, 820
        dedos = (yy > 330) & (yy < 460) & (xx > x0) & (xx < x1 + vao + 30) & ~((xx > x1) & (xx < x1 + vao) & (yy < 440))
        mao = x.copy()
        mao[dedos] = (.78, .52, .42)
        area = (yy > 300) & (yy < 440) & (xx > x0 - 12) & (xx < x1 + vao + 42)
        x[area] = S.borra(mao, 4)[area]                                    # a mao em movimento: a borda mistura com a parede
        x[(yy >= 440) & dedos] = (.78, .52, .42)
        rec = a.astype(bool) | cabelo | dedos | ((yy > 326) & (yy < 460) & (xx > x0 - 4) & (xx < x1 + vao + 34))
        lugar = {'furo': bola(518, 215, 8), 'vao': (yy > 345) & (yy < 425) & (xx > x1 + 1) & (xx < x1 + vao - 1), 'brilho': brilho, 'dente': dente,
                 'dedo': (yy > 350) & (yy < 455) & (np.abs(xx - x0 - 15) < 4)}
        return (np.clip(x, 0, 1) * 255).astype(np.uint8), (rec * 255).astype(np.uint8), r, lugar

    def placa_da_cena(self):
        np = self.np
        return self.S.Placa([(x, (a * 255).astype(np.uint8)) for x, a, _ in (boneco(np, 1280, 720, dx=(i - 6) * 4) for i in range(12))])

    def test_o_branco_preso_nos_cachos_e_entre_os_dedos_sai(self):
        np, S = self.np, self.S
        placa, (rgb, rec, r, lugar) = self.placa_da_cena(), self.cena()
        cor, a, sobra = S.limpar(placa, rgb, rec, rgb, r)
        escuro = np.float32([.012, .009, .007])                                                          # sobre a sala escura, o que era parede tem de escurecer
        z = S.tela8(cor * a[..., None] + escuro * (1 - a[..., None])).min(-1)
        for onde in ('furo', 'vao'):
            self.assertLess(float(z[lugar[onde]].mean()), .30, onde)
            self.assertLess(float(np.percentile(z[lugar[onde]], 95)), .47, onde)                          # nem o borrado em volta: a pele tem .42 no azul
        for onde in ('brilho', 'dente', 'dedo'):
            self.assertGreater(float(a[lugar[onde]].min()), .95, onde)
        self.assertLess(float(np.abs(S.tela8(cor)[lugar['brilho']] - .46).mean()), .05)
        self.assertTrue(sobra is None or sobra[0] < 60)

    def test_reflexo_que_anda_na_parede_nao_desliga_a_limpeza(self):
        np, S = self.np, self.S
        sombra = lambda x, y: 1 - .24 * np.exp(-((x - 300) / 260) ** 2 - ((y - 420) / 260) ** 2)           # noqa: E731  o quadro branco espelha quem passa
        placa, (rgb, rec, r, lugar) = self.placa_da_cena(), self.cena(sombra=sombra)
        q = S.limpar(placa, rgb, rec, rgb, r)
        self.assertIsNotNone(q)
        self.assertLess(float(q[1][lugar['furo']].mean()), .3)

    def test_o_que_sobrar_a_conferencia_diz_o_segundo(self):
        np, S = self.np, self.S
        placa, (rgb, rec, r, _) = self.placa_da_cena(), self.cena()
        linhas = 60
        rgb, rec = rgb.copy(), rec.copy()                                                                # uma mancha de parede larga demais para ser vao: nao arrisca, mas conta
        rgb[330:440, 850:930], rec[330:450, 850:940] = (np.float32([.80, .82, .80]) * 255).astype(np.uint8), 255
        rgb[330:450, 930:940] = rgb[440:450, 850:940] = (np.float32([.78, .52, .42]) * 255).astype(np.uint8)
        sobra = S.limpar(placa, rgb, rec, rgb, r)[2]
        conta = {'resto': [[237, 220.0, [.5, .6]]] + ([[linhas, *sobra]] if sobra else [])}
        rostos = [{'r': r}] * 300
        achados = P.achados_da_pessoa(conta, rostos)
        self.assertIn(7.9, [x['segundo'] for x in achados])
        self.assertIn('fundo antigo', achados[0]['olhe'])

    def test_a_conferencia_ve_a_borda_suja_e_nao_a_limpa(self):
        np, S = self.np, self.S
        rgb, a, r = boneco(np)
        gordo = S._dil((a * 255).astype(np.uint8), 4)
        x = rgb.astype(np.float32) / 255
        sala = [.12, .10, .09]
        sujo, onde = S.resto_na_borda(x, gordo / 255., rgb, S._dil(gordo, 2), r, sala)
        limpo, _ = S.resto_na_borda(x, S._ero(a, 1), rgb, gordo, r, sala)
        self.assertGreater(sujo, .15)
        self.assertLess(limpo, .025)
        self.assertEqual(len(onde), 2)


@unittest.skipUnless(TEM_NUMPY and TEM_FFMPEG, 'pede numpy e ffmpeg')
class Conferencia(Base):
    def test_quadro_faltando_e_lista_guardada(self):
        d = self.tmp / 'pessoa com espaco'
        d.mkdir()
        ff('-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=30:d=2', '-f', 'lavfi', '-i', 'sine=f=300:d=2', '-pix_fmt', 'yuv420p', d / 'base.mp4')
        ff('-i', d / 'base.mp4', '-frames:v', '50', '-c:a', 'copy', d / 'pronto.mp4')
        ff('-i', d / 'base.mp4', '-vn', d / 'base.wav')
        pj = SimpleNamespace(d=d, raiz=d)
        conta = {'sem_parede': [], 'borda': [[0, 0, None], [6, .2, [.5, .1]]], 'mao': [[12, 11.0, [.5, .5]]]}
        rostos = [{'r': [.4, .3, .2, .3]}] * 60
        r, _ = calado(P.conferir_cenario, pj, {'quadros': 60, 'emendas': []}, d / 'pronto.mp4', conta, rostos, P._peca('sala_pessoa'), {'sala': 'x'}, 320, 180, [1, 0, 0])
        tipos = {x['tipo']: x for x in r}
        self.assertTrue({'quadro', 'borda', 'mao'} <= set(tipos))
        self.assertIn('faltam 10', tipos['quadro']['olhe'])
        self.assertIn('cabelo', tipos['borda']['olhe'])
        self.assertEqual(tipos['mao']['segundo'], .4)
        self.assertEqual(json.loads((d / 'conferencia-cenario.json').read_text())['esperados'], 60)

    def test_boca_fora_da_voz(self):
        import numpy as np
        d = self.tmp / 'p'
        d.mkdir()
        n, sorte = 900, np.random.default_rng(2)
        fala = np.clip(np.convolve(sorte.random(n) > .6, np.ones(4) / 4, 'same'), .02, 1)
        x = np.repeat(fala, 1600) * np.sin(np.arange(n * 1600) * .05) * .5
        P._peca('voz_pessoa').gravar(d / 'base.wav', x.astype(np.float32))
        pj = SimpleNamespace(d=d)
        boca = lambda k: [{'abre': float(v)} for v in np.roll(fala, k)]      # noqa: E731
        self.assertIsNone(P._atraso_da_boca(pj, boca(-3), n))                                            # o normal: a boca abre um pouco antes do som
        self.assertIsNone(P._atraso_da_boca(pj, [{'abre': float(v)} for v in sorte.random(n)], n))       # sem relacao clara: nao inventa
        self.assertIsNone(P._atraso_da_boca(pj, boca(8)[:240], 240))                                     # curto demais para afirmar
        self.assertEqual(P._atraso_da_boca(pj, boca(8), n)[0], 10)

    def test_imagem_deslocada_da_gravacao(self):
        d = self.tmp / 'p'
        d.mkdir()
        ff('-f', 'lavfi', '-i', "color=gray:s=192x192:r=30:d=3,geq=lum='128+60*sin(N*N/90)*sin(X/9)':cb=128:cr=128", '-f', 'lavfi', '-i', 'sine=f=300:d=3', '-pix_fmt', 'yuv420p', d / 'base.mp4')
        ff('-i', d / 'base.mp4', '-vf', 'tpad=start=5:start_mode=clone', '-frames:v', '90', d / 'atrasado.mp4')
        pj, conta = SimpleNamespace(d=d, raiz=d), {'sem_parede': [], 'borda': [], 'mao': []}
        ver = lambda v: [x['olhe'] for x in calado(P.conferir_cenario, pj, {'quadros': 90, 'emendas': []}, d / v, conta, [None] * 90, None, {}, 192, 192, [1, 0, 0])[0]      # noqa: E731
                         if x['tipo'] == 'sincronia']
        self.assertEqual(ver('base.mp4'), [])
        self.assertIn('5 quadros atrasada', ver('atrasado.mp4')[0])


@unittest.skipUnless(TEM_NUMPY, 'a base pede numpy')
class LimpezaDosPedacos(Base):
    """pessoa/segmentos/: a limpeza de cortes antigos so apaga o que o motor gerou, e nunca atravessa um link simbolico"""
    class Parou(Exception):
        pass

    def rodar_base(self):
        raiz = self.tmp / 'proj'
        pj = SimpleNamespace(raiz=raiz, d=raiz / 'pessoa', longo=raiz / 'longo', originais=['fala.mov'], marca=lambda arq: 'marca')
        cor = {'cube': None, 'antes_do_lut': '', 'depois_do_lut': '', 'estabilizar': False}

        def rodar(args, **k):
            if 'concat' in args:
                raise self.Parou                                     # a limpeza ja passou; o resto nao interessa aqui
            args[-1].write_bytes(b'pedaco')
        with mock.patch.multiple(P, _montagem=lambda *x: [{'arquivo': 'fala.mov', 'inicio_original': 0, 'inicio_final': 0, 'fim_final': 30}],
                                 _cor=lambda *x: cor, voz=lambda *x: [], info=lambda *x: {}, tamanho_trabalho=lambda *x: (64, 36),
                                 filtro_cor=lambda *x: 'null', rodar=rodar):
            calado(P.base, pj, SimpleNamespace())

    def test_so_apaga_o_que_o_motor_gerou(self):
        segs = self.tmp / 'proj' / 'pessoa' / 'segmentos'
        segs.mkdir(parents=True)
        velhos = ['0123456789abcdef' + f for f in ('.mp4', '.cmd', '.parte.mp4')]
        da_pessoa = ['meu video.mp4', 'notas.txt', 'abc.mp4', '0123456789abcdef.jpg', '0123456789abcdef.mp4.bak']
        for nome in velhos + da_pessoa:
            (segs / nome).write_bytes(b'x')
        (segs / 'guardado').mkdir()
        self.assertRaises(self.Parou, self.rodar_base)
        ficaram = {p.name for p in segs.iterdir()}
        self.assertEqual(ficaram & set(velhos), set())
        self.assertLessEqual({*da_pessoa, 'guardado'}, ficaram)
        self.assertEqual(len([n for n in ficaram if n.endswith('.mp4') and n not in da_pessoa]), 1)      # o pedaco do corte atual

    def test_nao_atravessa_link_simbolico(self):
        fora = self.tmp / 'fora'
        fora.mkdir()
        (fora / '0123456789abcdef.mp4').write_bytes(b'x')
        (self.tmp / 'proj' / 'pessoa').mkdir(parents=True)
        (self.tmp / 'proj' / 'pessoa' / 'segmentos').symlink_to(fora, target_is_directory=True)
        self.assertRaises(Erro, self.rodar_base)
        self.assertEqual([p.name for p in fora.iterdir()], ['0123456789abcdef.mp4'])


if __name__ == '__main__':
    unittest.main()

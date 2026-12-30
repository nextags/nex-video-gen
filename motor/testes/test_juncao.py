"""O que so aparece quando as partes se encontram: variacao com a cena, peca sem barra, fala dentro do clipe e som do lugar no longo."""
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from comum import Base, TEM_NUMPY, calado, ff

from nexmotor import amostra, anim, cenas, decupagem, longo, projeto, voz
from nexmotor.util import Erro, gravar, ler


class Variacao(Base):
    def test_leva_a_cena_o_mapa_o_estudio_e_as_licencas(self):
        p = self.projeto()
        for nome in ('CENA.md', 'EDICAO.md', 'materiais.md'):
            (p / nome).write_text(nome, encoding='utf-8')
        (p / 'estudio/sobmedida/web').mkdir(parents=True)
        (p / 'estudio/sobmedida/web/cenas.js').write_text('// cena', encoding='utf-8')
        (p / 'estudio/sobmedida/out').mkdir()
        (p / 'estudio/sobmedida/out/velho.png').write_bytes(b'x')
        nova = {e: calado(projeto.variacao, p, e)[0] or p.parent / f'p--v2-{e}' for e in ('hook', 'formato', 'nicho')}
        self.assertEqual((nova['hook'] / 'CENA.md').read_text(encoding='utf-8'), 'CENA.md')
        self.assertTrue((nova['hook'] / 'EDICAO.md').exists() and (nova['hook'] / 'estudio/sobmedida/web/cenas.js').exists())
        self.assertFalse((nova['hook'] / 'estudio/sobmedida/out').exists())           # o que o render gerou nao vai
        self.assertTrue((nova['formato'] / 'CENA.md').exists())
        self.assertFalse((nova['formato'] / 'estudio').exists())                      # formato novo, estudio novo
        self.assertFalse((nova['nicho'] / 'CENA.md').exists())                        # outro assunto pede outra cena
        for n in nova.values():
            self.assertTrue((n / 'materiais.md').exists())                            # a midia foi junto: a licenca dela tambem


class PecaSemBarra(Base):
    def test_amostra_com_barra_nao_libera_render_sem_barra(self):
        p = self.projeto()
        calado(amostra.amostra, p, de=0, ate=2, legendas=True, barra=False)
        calado(amostra.aprovar, p)
        amostra.exigir(p, False, motor='texto', legendas=True, barra=False)
        with self.assertRaises(Erro):
            amostra.exigir(p, False, motor='texto', legendas=True, barra=True)


class FalaNoClipe(Base):
    def test_o_som_do_clipe_entra_uma_vez_so(self):
        (self.tmp / 'audio').mkdir()
        ff('-f', 'lavfi', '-i', 'testsrc=s=90x160:r=30:d=2', '-f', 'lavfi', '-i', 'sine=d=2', '-pix_fmt', 'yuv420p', self.tmp / 'c.mp4')
        ff('-f', 'lavfi', '-i', 'sine=d=2', self.tmp / 'audio/voz.wav')
        bloco = {'n': 1, 'cena': 'clipe', 'arquivo': 'c.mp4', 'inicio': 0, 'fim': 2}
        self.assertEqual(len(cenas.sons_dos_clipes(self.tmp, [bloco])), 1)            # clipe comum: som baixo, por tras da narracao
        self.assertEqual(cenas.sons_dos_clipes(self.tmp, [dict(bloco, ajuste='fala')]), [])      # a voz do projeto ja e este som
        self.assertEqual(cenas.sons_dos_clipes(self.tmp, [dict(bloco, som=False)]), [])


@unittest.skipUnless(TEM_NUMPY, 'sem numpy')
class SomDoLugar(Base):
    def test_ambiente_do_longo_repete_e_nao_abaixa_sob_a_fala(self):
        import numpy as np
        d = self.tmp / 'longo'
        d.mkdir()
        gravar(d / 'mapa.json', {'fps': 30, 'largura': 1920, 'altura': 1080, 'cenas': [{'id': 'a', 'de': 0, 'ate': 600}]})
        gravar(d / 'estilo.json', {'temas': {'explica': {'fundo': '#14141c', 'texto': '#ffffff'}}, 'som': {'trilha': 1.0}})
        ff('-f', 'lavfi', '-i', 'sine=f=300:r=48000:d=4', d / 'voz.wav')
        ff('-f', 'lavfi', '-i', 'sine=f=5000:r=48000:d=3', '-af', 'volume=0.1', d / 'chuva.wav')
        ff('-f', 'lavfi', '-i', 'sine=f=1500:r=48000:d=20', '-af', 'volume=0.4', d / 'musica.wav')
        audio = {'voz': [{'arquivo': 'voz.wav', 'no_video': 8}], 'insercoes': [], 'efeitos': [],
                 'trilha': [{'arquivo': 'musica.wav', 'no_video': 0}], 'ambiente': [{'arquivo': 'chuva.wav', 'no_video': 0}]}
        wav, _ = calado(longo.mixar, longo.Projeto(d), audio, d / 'mix.wav')
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(wav), '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'],
                                         capture_output=True, check=True).stdout, dtype='float32')

        def nivel(t, f):
            y = x[int(t * 48000):int((t + 1) * 48000)]
            return abs(np.dot(y, np.exp(-2j * np.pi * f * np.arange(len(y)) / 48000)))
        self.assertGreater(nivel(16, 5000), 0)                                        # o arquivo tem 3 s: repetiu
        self.assertAlmostEqual(20 * np.log10(nivel(10, 5000) / nivel(5, 5000)), 0, delta=3)                    # o que muda aqui e so o limitador
        self.assertLess(20 * np.log10(nivel(10, 1500) / nivel(5, 1500)), -6)          # a musica abaixa; o lugar nao
        self.assertEqual(ler(d / 'mapa.json')['fps'], 30)


MODULOS = os.environ.get('NODE_PATH') or str(anim.preparado() / 'node_modules')
QUADRO = {'9:16': (1080, 1920), '16:9': (1920, 1080), '1:1': (1080, 1080)}


@unittest.skipUnless(shutil.which('node') and (Path(MODULOS) / 'playwright').exists(), 'sem os motores preparados (nex.py preparar)')
class Proporcao(Base):
    def setUp(self):
        super().setUp()
        casa = self.tmp / 'casa'                                   # os motores ja preparados desta maquina
        (casa / 'vendor').mkdir(parents=True)
        shutil.copy(Path(MODULOS) / 'gsap' / 'dist' / 'gsap.min.js', casa / 'vendor')
        os.symlink(MODULOS, casa / 'node_modules', target_is_directory=True)
        for nome, falso in (('preparado', lambda: casa), ('exigir', lambda *a: None)):
            m = mock.patch.object(anim, nome, falso)
            m.start()
            self.addCleanup(m.stop)

    def estudio(self, prop, formato=None):
        p = self.projeto('p' + prop.replace(':', 'x') + str(formato))
        gravar(p / 'brief.json', {**ler(p / 'brief.json'), 'perfil': {'proporcao': prop}})
        calado(anim.estudio_abrir, p, 'sobmedida', formato)
        return p

    def filma(self, p, ate=.4):
        calado(amostra._mudo_estudio, p, 'sobmedida', 0, ate, None)
        i = decupagem.info(p / 'estudio/sobmedida/amostra_mudo.mp4')
        return i['largura'], i['altura']

    def test_cada_proporcao_sai_no_tamanho_do_projeto(self):
        for prop, quadro in QUADRO.items():
            with self.subTest(prop):
                self.assertEqual(self.filma(self.estudio(prop)), quadro)

    def test_formato_so_vertical_avisa_em_vez_de_cortar(self):
        with self.assertRaisesRegex(Erro, '1080x1920 e o projeto pede 1920x1080'):
            self.filma(self.estudio('16:9', 'painel-escuro'))

    def test_os_dois_estilos_desenham_deitado_e_em_pe(self):
        from PIL import Image
        for nome in ('mesa-de-papel', 'linha-acesa'):
            for prop in ('16:9', '9:16'):
                with self.subTest(f'{nome} {prop}'):
                    p = self.estudio(prop, nome)
                    r = subprocess.run(['node', str(anim.SOB / 'render.mjs'), 'stills', '0.3,4', 'f', *anim.tamanho(p)], cwd=p / 'estudio/sobmedida',
                                       env=anim.ambiente(), capture_output=True, text=True)
                    self.assertNotIn('[err]', r.stdout + r.stderr)
                    a, b = (Image.open(x).convert('L') for x in sorted((p / 'estudio/sobmedida/f').glob('*.jpg')))
                    self.assertEqual(a.size, QUADRO[prop])
                    self.assertNotEqual(a.tobytes(), b.tobytes())


class VozConferida(unittest.TestCase):
    def test_dinheiro_escrito_em_algarismo_nao_e_erro_de_fala(self):
        roteiro = [(w, i) for i, w in enumerate('são sete reais na mesa'.split())]
        self.assertEqual(voz.trocas(roteiro, ['são', 'R', '$7', 'na', 'mesa.']), [])
        self.assertEqual(voz.trocas(roteiro, ['são', 'R$', '7', 'na', 'mesa.']), [])
        self.assertEqual([d['esperado'] for d in voz.trocas(roteiro, ['são', 'R', '$7', 'na', 'missa.'])], ['mesa'])


class EstiloNoCanal(Base):
    def test_canal_novo_parte_de_um_estilo_e_leva_as_pecas_para_o_video(self):
        from nexmotor import canal
        with mock.patch.object(canal, 'raiz_canais', lambda: self.tmp / 'canais'):
            for nome in ('mesa-de-papel', 'linha-acesa'):
                p, _ = calado(canal.novo, 'c ' + nome, nome)
                est = ler(p / 'estilo.json')
                self.assertEqual({t['funcao'] for t in est['temas'].values()} >= {'explica', 'capitulo'}, True)
                self.assertIsNotNone(canal._arquivo_da_fonte(est['tipografia']['titulo']['familia'], 400))
                destino = self.tmp / nome
                (destino / 'web').mkdir(parents=True)
                (destino / 'web' / 'meu.js').write_text('1', encoding='utf-8')
                calado(canal.levar, p, destino)
                for f in ('pecas.js', 'pecas.css', 'fonts', 'meu.js'):
                    self.assertTrue((destino / 'web' / f).exists(), f)
                self.assertFalse((destino / 'web' / 'cenas.js').exists())             # o exemplo do estilo nao vira cena do video
                falta = ' '.join(canal.pendencias(p))                                 # so o que e da pessoa: quem fala, para quem, cores
                self.assertIn('canal.md sem preencher', falta)
                self.assertNotIn('catalogo', falta)
                with self.assertRaisesRegex(Erro, 'antes de aprovar'):
                    calado(canal.ver, p.name, True)


if __name__ == '__main__':
    unittest.main()

"""Nada que nao foi criado pela propria ferramenta, naquele lugar, e apagado ou sobrescrito; o sim vale para aquele preco; e o navegador
do render nao sai desta maquina. Nada pago, nada na internet: os downloads usam um fetch de mentira."""
import contextlib
import http.server
import os
import shutil
import stat
import subprocess
import threading
import unittest
from pathlib import Path
from unittest import mock

import test_revisao_juncao as juncao
import test_revisao_juncao2 as juncao2
from comum import RAIZ, TEM_NUMPY, Base, calado, ff
from test_longo import CENA, criar

from nexmotor import anim, longo, ref, voz
from nexmotor.util import Erro, gravar, ler

KIT_3D = RAIZ / 'motores' / 'cena3d' / 'cena3d.mjs'
MODULOS = Path(os.environ.get('NODE_PATH') or anim.preparado() / 'node_modules')
SEM_3D = not shutil.which('node') or not (MODULOS / anim.RAPIER).exists()
SEM_NAVEGADOR = bool(os.environ.get('NEX_SEM_NAVEGADOR')) or SEM_3D or not (MODULOS / 'playwright').exists()
REDE = """globalThis.fetch = async u => { u = String(u);
  if (/assets\\?t=/.test(u)) return new Response(JSON.stringify({ madeira: { authors: { Ana: 1 }, dimensions: [1000], categories: ['wood'] } }));
  if (/\\/files\\//.test(u)) return new Response(JSON.stringify({ Diffuse: { '1k': { jpg: { url: 'https://dl.polyhaven.org/x.jpg' } } } }));
  return new Response('imagem');
};"""


class Kit3D(Base):
    def setUp(self):
        super().setUp()
        self.web, self.cache = self.tmp / 'p' / 'web', self.tmp / 'cache'
        self.web.mkdir(parents=True)
        (self.web / 'index.html').write_text('<html><head></head><body></body></html>')
        (self.tmp / 'rede.mjs').write_text(REDE)
        self.fora = self.tmp / 'fora'
        (self.fora / 'cena3d').mkdir(parents=True)
        for f in (self.fora / 'nota.txt', self.fora / 'cena3d' / 'nota.txt'):
            f.write_text('minha')

    def kit(self, *a, ok=True):
        r = subprocess.run(['node', '--import', str(self.tmp / 'rede.mjs'), str(KIT_3D), *map(str, a)], capture_output=True, text=True, cwd=self.tmp,
                           env={**os.environ, 'CENA3D_CACHE': str(self.cache), 'NODE_PATH': str(MODULOS)})
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertEqual([str(x) for x in self.tmp.rglob('.novo-*')], [])                 # nenhuma sobra pelo caminho
        return r.stdout + r.stderr

    def intacta(self):
        self.assertEqual(sorted(x.relative_to(self.fora).as_posix() for x in self.fora.rglob('*')), ['cena3d', 'cena3d/nota.txt', 'nota.txt'])

    # ------------------------------------------------------------ 1
    def test_1_resolucao_ou_tipo_de_fora_da_lista_nao_leva_a_outra_pasta(self):
        self.kit('baixar', self.web, 'textura', 'madeira', '/../../../fora', ok=False)
        self.intacta()
        self.assertRegex(self.kit('baixar', self.web, 'textura', 'madeira', '16k', ok=False), '1k, 2k, 4k ou 8k')
        self.assertRegex(self.kit('baixar', self.web, '../fora', 'cena3d', ok=False), 'textura, ceu ou modelo')
        self.intacta()

    def test_1_material_baixado_de_novo_guarda_o_que_a_pessoa_editou(self):
        self.kit('baixar', self.web, 'textura', 'madeira', '1k')
        d = self.web / 'materiais' / 'textura' / 'madeira'
        self.assertEqual((d / 'cor.jpg').read_text(), 'imagem')
        (d / 'cor.jpg').write_text('editada')
        (d / 'nota.txt').write_text('minha')
        self.assertIn('_guardado', self.kit('baixar', self.web, 'textura', 'madeira', '1k'))
        self.assertEqual([(d / n).read_text() for n in ('cor.jpg', 'nota.txt')], ['imagem', 'minha'])
        self.assertEqual((d.parent / '_guardado' / 'madeira-1' / 'cor.jpg').read_text(), 'editada')
        self.assertNotIn('_guardado', self.kit('baixar', self.web, 'textura', 'madeira', '1k'))        # so o que e dela vai para la

    def test_1_atalho_no_caminho_do_material_para_antes(self):
        (self.web / 'materiais').mkdir()
        (self.fora / 'madeira').mkdir()
        (self.web / 'materiais' / 'textura').symlink_to(self.fora, target_is_directory=True)
        (self.fora / 'madeira' / 'meu.txt').write_text('minha')
        self.assertIn('link simbolico', self.kit('baixar', self.web, 'textura', 'madeira', ok=False))
        self.assertEqual((self.fora / 'madeira' / 'meu.txt').read_text(), 'minha')

    # ------------------------------------------------------------ 2
    @unittest.skipIf(SEM_3D, 'sem o three.js e o Rapier (nex.py preparar)')
    def test_2_abrir_nao_segue_atalho(self):
        for nome in ('web', 'proj'):                                                      # o proprio web/, ou uma pasta acima dele no projeto
            p = self.tmp / f'atalho-{nome}'
            p.mkdir()
            gravar(p / 'brief.json', {})
            alvo = p / 'web' if nome == 'web' else p / 'estudio'
            alvo.symlink_to(self.fora, target_is_directory=True)
            (self.fora / 'web').mkdir()
            self.assertIn('link simbolico', self.kit('abrir', p / 'web' if nome == 'web' else p / 'estudio' / 'web', ok=False))
            (self.fora / 'web').rmdir()                                                   # continua vazia
            self.intacta()

    @unittest.skipIf(SEM_3D, 'sem o three.js e o Rapier (nex.py preparar)')
    def test_2_reabrir_atualiza_o_kit_e_guarda_o_que_a_pessoa_mexeu(self):
        self.kit('abrir', self.web)
        d = self.web / 'cena3d'
        bom = d / 'nucleo.js'
        cru = bom.read_bytes()
        (d / 'nota.txt').write_text('minha')
        bom.write_text('// editado')
        self.assertIn('_guardado', self.kit('abrir', self.web))
        self.assertEqual((bom.read_bytes(), (d / 'nota.txt').read_text()), (cru, 'minha'))
        self.assertEqual((self.web / '_guardado' / 'cena3d-1' / bom.name).read_text(), '// editado')
        self.kit('abrir', self.web)
        self.assertEqual([x.name for x in (self.web / '_guardado').iterdir()], ['cena3d-1'])

    # ------------------------------------------------------------ 3
    def test_3_o_video_original_dentro_da_pasta_do_clipe_fica(self):
        d = self.web / 'midia' / 'clipe'
        d.mkdir(parents=True)
        original = d / 'original.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc=s=64x64:r=30:d=1', original)
        antes = original.read_bytes()
        self.assertIn('clipe: 30 quadros', self.kit('video', self.web, original, 'clipe'))
        self.assertEqual((original.read_bytes(), len(list((d / 'f').iterdir()))), (antes, 30))
        self.kit('video', self.web, original, 'clipe', '--dur', '.5')                     # refazer mais curto nao deixa quadro velho
        self.assertEqual((original.read_bytes(), len(list((d / 'f').iterdir()))), (antes, 15))

    def test_3_conversao_que_falha_nao_leva_a_anterior(self):
        ff('-f', 'lavfi', '-i', 'testsrc=s=64x64:r=30:d=1', self.tmp / 'v.mp4')
        self.kit('video', self.web, self.tmp / 'v.mp4', 'clipe')
        antes = (self.web / 'midia' / 'midia.js').read_text()
        self.kit('video', self.web, self.tmp / 'v.mp4', 'clipe', '--de', '9', ok=False)
        self.assertEqual(len(list((self.web / 'midia' / 'clipe' / 'f').iterdir())), 30)
        self.assertEqual((self.web / 'midia' / 'midia.js').read_text(), antes)

    def test_3_quadro_trocado_pela_pessoa_vai_para_guardado(self):
        ff('-f', 'lavfi', '-i', 'testsrc=s=64x64:r=30:d=1', self.tmp / 'v.mp4')
        self.kit('video', self.web, self.tmp / 'v.mp4', 'clipe')
        (self.web / 'midia' / 'clipe' / 'f' / '00003.jpg').write_text('retocado')
        self.kit('video', self.web, self.tmp / 'v.mp4', 'clipe')
        self.assertEqual((self.web / 'midia' / '_guardado' / 'clipe-1' / 'f' / '00003.jpg').read_text(), 'retocado')

    # ------------------------------------------------------------ 7 e 6
    @unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar)')
    def test_7_pagina_do_sob_medida_ganha_o_catalogo_de_videos(self):
        shutil.copy(RAIZ / 'motores' / 'sob-medida' / 'modelo' / 'web' / 'index.html', self.web / 'index.html')
        for nome in ('words.js', 'roteiro.js', 'base.js', 'cenas.js', 'estilo.css', 'vendor/gsap.min.js'):
            (self.web / nome).parent.mkdir(exist_ok=True)
            (self.web / nome).write_text('window.NEX = window.NEX || { pronto() {} };')
        self.kit('abrir', self.web)
        html = (self.web / 'index.html').read_text()
        self.assertEqual(html.count('midia/midia.js'), 1)
        self.kit('abrir', self.web)
        self.assertEqual((self.web / 'index.html').read_text(), html)                     # uma vez so
        ff('-f', 'lavfi', '-i', 'color=c=white:s=64x64:r=30:d=1', self.tmp / 'v.mp4')
        self.kit('video', self.web, self.tmp / 'v.mp4', 'clipe')
        self.plano("const t = await p.tela({ video: 'clipe', tam: [1, 1] }); p.por(t); p.camera({ lente: 50, abertura: 0, de: [0, .5, 3], olha: [0, .5, 0] });")
        self.assertIn('fotos:', self.kit('conferir', self.web, '0.5'))

    def plano(self, corpo):
        (self.web / 'filme.js').write_text(
            "import { filme, modelo, plano } from './cena3d/cena3d.js';\n"
            f"plano('a', 0, 1, async p => {{ await p.mundo({{ ceu: ['#888', '#888', '#888'], fundo: '#444' }}); {corpo} }});\nawait filme();\n")

    @unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar)')
    def test_6_modelo_so_do_projeto_e_nada_sai_da_maquina(self):
        self.kit('abrir', self.web)
        with servidor() as (porta, pedidos):
            for url in (f'http://localhost:{porta}/x.glb', f'//localhost:{porta}/x.gltf'):
                self.plano(f"p.por(await modelo('{url}', {{ altura: 1 }}));")
                self.assertRegex(self.kit('conferir', self.web, '0', ok=False), 'de fora do projeto')
            self.plano(f"await fetch('http://localhost:{porta}/dados.json').catch(() => 0);")
            self.assertRegex(self.kit('conferir', self.web, '0', ok=False), rf'barrei http://localhost:{porta}/dados.json')
        self.assertEqual(pedidos, [])


@contextlib.contextmanager
def servidor():
    """um lugar que nao e o 127.0.0.1 do render (atende por localhost): (porta, o que chegou nele)"""
    pedidos = []

    class Atende(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            pedidos.append(self.path)
            self.send_response(200)
            self.send_header('access-control-allow-origin', '*')
            self.end_headers()

        def log_message(self, *_):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Atende)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield srv.server_address[1], pedidos
    finally:
        srv.shutdown()
        srv.server_close()


@unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar)')
class RedeDoRender(Base):                                                                 # 6
    def test_6_sob_medida(self):
        web = self.tmp / 'e' / 'web'
        web.mkdir(parents=True)
        with servidor() as (porta, pedidos):
            pagina = '<body style="background:#383"><img src="data:image/gif;base64,R0lGODlhAQABAAAAACwAAAAAAQABAAA="><script>window.DUR=.2;window.renderAt=()=>{%s}</script></body>'
            for corpo, ok in (('', True), (f"new Image().src='http://localhost:{porta}/fonte.png'", False), (f"new WebSocket('ws://localhost:{porta}/ws')", False)):
                (web / 'index.html').write_text(pagina % corpo)
                r = subprocess.run(['node', str(anim.SOB / 'render.mjs'), 'video', 's.mp4', '10', '--tamanho', '320x320', '--paginas', '1'], cwd=web.parent,
                                   env={**os.environ, 'NODE_PATH': str(MODULOS)}, capture_output=True, text=True)
                self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
                if not ok:
                    self.assertRegex(r.stdout, rf'barrei http://localhost:{porta}/fonte.png|ws://localhost:{porta}/ws')
        self.assertEqual(pedidos, [])

    @unittest.skipUnless(TEM_NUMPY, 'sem numpy')
    def test_6_e_8_longo(self):
        with mock.patch.dict(os.environ, {'NODE_PATH': str(MODULOS), 'NEX_GSAP': str(MODULOS / 'gsap/dist/gsap.min.js')}), servidor() as (porta, pedidos):
            d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 6, 'dados': {'titulo': 'Um'}}])
            (d / 'cenas' / 'a.js').write_text(CENA % ('a', f"new Image().src = 'http://localhost:{porta}/logo.png';"))
            with self.assertRaisesRegex(Erro, rf'barrei http://localhost:{porta}/logo.png'):
                calado(longo.montar, longo.Projeto(d), (320, 30, 0), 't', 'v', 1)
            self.assertEqual(pedidos, [])
            for chamada in ('c.cena3d (', "c['cena3d'](", 'const { cena3d } = c; cena3d('):
                (d / 'cenas' / 'a.js').write_text(CENA % ('a', chamada + "async (p, k) => { await p.mundo({ ceu: ['#888', '#888', '#888'], fundo: '#444' });"
                                                               " p.por(k.esfera(.3, k.fosco('#a33'))); p.camera({ lente: 50, abertura: 0, de: [0, .3, 3], olha: [0, .3, 0] }); });"))
                saiu, _ = calado(longo.montar, longo.Projeto(d), (320, 30, 0), 't', 'v', 1)
                self.assertTrue(saiu.is_file(), chamada)


class Atalhos(Base):                                                                      # 2
    def fora(self):
        d = self.tmp / 'fora'
        for sub in ('cena3d', 'tmp', 'planos'):
            (d / sub).mkdir(parents=True)
            (d / sub / 'minha.jpg').write_text('minha')
        self.addCleanup(lambda: self.assertEqual(sorted(x.relative_to(d).as_posix() for x in d.rglob('*') if x.is_file()),
                                                 ['cena3d/minha.jpg', 'planos/minha.jpg', 'tmp/minha.jpg']))
        return d

    def test_2_estudio_com_web_em_outra_pasta(self):
        p, fora = self.projeto(), self.fora()
        (p / 'estudio' / 'sobmedida').mkdir(parents=True)
        (p / 'estudio' / 'sobmedida' / 'web').symlink_to(fora, target_is_directory=True)
        with mock.patch.object(anim, 'exigir', lambda: None), mock.patch.object(anim, 'exigir_3d', lambda: (MODULOS, MODULOS)):
            for f in (lambda: anim.estudio_abrir(p, 'cena3d'), lambda: anim.estudio_sinc(p, 'sobmedida')):
                with self.assertRaisesRegex(Erro, 'link simbolico'):
                    calado(f)

    def navegar(self, d):
        class Falso:
            def __init__(self, *_, **__):
                self.stdin = self.stdout = mock.Mock()

            def wait(self, **_):
                pass
            kill = wait
        with mock.patch.object(longo.subprocess, 'Popen', Falso), mock.patch.object(longo.anim, 'ambiente', dict):
            pr = longo.Projeto(d)
            with longo.Navegador(pr, 1) as nav:
                self.assertTrue(nav.tmp.is_dir())
            self.assertFalse(nav.tmp.exists())

    def test_2_longo_com_cache_em_outra_pasta(self):
        d, fora = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 30}]), self.fora()
        (d / 'cache').symlink_to(fora, target_is_directory=True)
        with self.assertRaisesRegex(Erro, 'link simbolico'):
            self.navegar(d)

    def test_2_a_previa_so_apaga_o_temporario_dela(self):
        d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 30}])
        (d / 'cache' / 'tmp').mkdir(parents=True)
        (d / 'cache' / 'tmp' / 'nota.txt').write_text('minha')
        self.navegar(d)
        self.assertEqual((d / 'cache' / 'tmp' / 'nota.txt').read_text(), 'minha')

    @unittest.skipUnless(TEM_NUMPY, 'sem numpy')
    def test_2_a_mixagem_so_apaga_o_temporario_dela(self):
        d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 30}])
        (d / 'saida' / '.som').mkdir(parents=True)
        (d / 'saida' / '.som' / 'nota.txt').write_text('minha')
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=1', d / 'voz.wav')
        audio = {k: [] for k in ('voz', 'trilha', 'ambiente', 'efeitos', 'insercoes')}
        calado(longo.mixar, longo.Projeto(d), {**audio, 'voz': [{'arquivo': 'voz.wav'}]}, d / 'saida' / 'v.wav')
        self.assertEqual(sorted(x.name for x in (d / 'saida').iterdir()), ['.som', 'v.wav'])
        self.assertEqual((d / 'saida' / '.som' / 'nota.txt').read_text(), 'minha')

    def test_2_estudo_da_referencia(self):
        p, v = self.projeto(), self.tmp / 'v.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc=s=108x192:r=10:d=2', v)
        planos = p / 'referencia' / 'estudo' / 'planos'
        planos.mkdir(parents=True)
        (planos / 'meu print.jpg').write_text('minha')
        for _ in range(2):
            calado(ref.estudar, p, v)
            self.assertEqual((planos / 'meu print.jpg').read_text(), 'minha')
        n = len(list(planos.glob('p*.jpg')))
        ff('-f', 'lavfi', '-i', 'testsrc=s=108x192:r=10:d=1', v)
        calado(ref.estudar, p, v)
        self.assertLess(len(list(planos.glob('p*.jpg'))), n)                              # os quadros do estudo anterior saem
        shutil.rmtree(p / 'referencia')
        (p / 'referencia').mkdir()
        (p / 'referencia' / 'estudo').symlink_to(self.fora(), target_is_directory=True)
        with self.assertRaisesRegex(Erro, 'link simbolico'):
            calado(ref.estudar, p, v)

    def test_2_fotos_e_trechos_do_estudio(self):
        p = self.projeto(voz_dur=1)
        for motor, sub, dela, do_motor in (('sobmedida', 'stills', 'foto.jpg', 's_001.00.jpg'), ('palito', 'seg', 'nota.txt', 'shot_00.mp4')):
            d = p / 'estudio' / motor / sub
            d.mkdir(parents=True)
            for n in (dela, do_motor):
                (d / n).write_text('minha')
            (p / 'estudio' / motor / 'web').mkdir()
            (p / 'estudio' / motor / 'web' / 'shots.js').write_text('SHOTS.push(1)')
            with mock.patch.object(anim, 'rodar_texto', lambda *_a, **_k: subprocess.CompletedProcess([], 1, '', 'parou')), \
                    mock.patch.object(anim, 'preparar_render', lambda *_: []), mock.patch.object(anim, 'paginas', lambda *_: 1), \
                    mock.patch.object(anim.subprocess, 'Popen', lambda *_a, **_k: mock.Mock()), self.assertRaises(Erro):
                calado(anim.estudio_fotos if sub == 'stills' else anim.estudio_render, p, motor, *(['1'] if sub == 'stills' else []))
            self.assertTrue((d / dela).exists(), sub)
            self.assertFalse((d / do_motor).exists(), sub)


class PrecoDoSim(juncao2.Voz):                                                            # 4
    def test_4_preco_que_mudou_no_meio_pede_outro_sim(self):
        self.aprovar()
        precos = ler(voz.MOTOR / 'precos.json')
        op = next(o for o in precos['opcoes'] if o['id'] == 'openai')

        def tabela(vezes):
            gravar(self.p / 'precos.json', {**precos, 'opcoes': [{**op, 'usd_por_1000_caracteres': op['usd_por_1000_caracteres'] * vezes}]})
        with mock.patch.object(voz, 'MOTOR', self.p):
            tabela(1)
            r = self.pedir()
            self.respostas = ['recusa']
            with self.assertRaises(Erro):
                self.pedir(pagar=r['codigo'])
            for vezes in (2, .5):                                                         # mais caro ou mais barato: o sim era para outro valor
                tabela(vezes)
                self.recusado(juncao2.NAO_VALE, pagar=r['codigo'])
            novo = self.pedir()
            self.assertNotEqual(novo['codigo'], r['codigo'])
            tabela(1)
            self.recusado(juncao2.NAO_VALE, pagar=novo['codigo'])
            self.respostas = []
            antes = len(self.enviados)
            self.pedir(pagar=r['codigo'])                                                 # no preco aprovado, o mesmo codigo segue valendo
            self.assertGreater(len(self.enviados), antes)


@unittest.skipIf(os.name == 'nt', 'o npx de mentira e um script de terminal')
class FotosDoClipe(juncao.ClipeRapido):                                                   # 5
    locals().update(dict.fromkeys(n for n in dir(juncao.ClipeRapido) if n.startswith('test_')))      # so o preparo vem de la

    def setUp(self):
        super().setUp()
        npx = self.tmp / 'bin' / 'npx'                                                    # o snapshot grava em <pasta>/snapshots
        npx.write_text(f'#!/bin/sh\nwhile [ "$1" != "snapshot" ]; do shift; done\nmkdir -p "$2/snapshots"\ncat "{self.tmp}/cor" > "$2/snapshots/frame-00-at-1.0s.png"\n')
        npx.chmod(npx.stat().st_mode | stat.S_IEXEC)
        (self.tmp / 'cor').write_text('azul')
        self.espec()

    def test_5_foto_editada_so_sai_com_trocar(self):
        snaps = self.p / 'anim' / 'graph.snaps'
        foto = snaps / 'frame-00-at-1.0s.png'
        calado(anim.rapido, self.p, 'graph', fotos='1')
        (self.tmp / 'cor').write_text('verde')
        calado(anim.rapido, self.p, 'graph', fotos='1')                                   # a que a ferramenta fez, ela refaz
        self.assertEqual(foto.read_text(), 'verde')
        foto.write_text('editada')
        with self.assertRaisesRegex(Erro, r'frame-00-at-1\.0s\.png.*--trocar'):
            calado(anim.rapido, self.p, 'graph', fotos='1')
        self.assertEqual(foto.read_text(), 'editada')
        calado(anim.rapido, self.p, 'graph', fotos='1', trocar=True)
        self.assertEqual(foto.read_text(), 'verde')
        calado(anim.rapido, self.p, 'graph', fotos='1')


if __name__ == '__main__':
    unittest.main(verbosity=2)

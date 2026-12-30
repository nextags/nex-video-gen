"""O caminho inteiro de cada tipo de video pelo nex.py, como a skill ensina: a partir da pasta de trabalho, com o projeto dito pelo
caminho relativo e pelo nome com espaco e acento. Voz de mentira e videos de poucos segundos."""
import json
import os
import shutil
import stat
import subprocess
import sys
import unittest
from pathlib import Path

from comum import RAIZ, Base, ff
from nexmotor import anim
from nexmotor.decupagem import info
from nexmotor.util import gravar, ler
from test_campanha import video
from test_longo import CENA
from test_musica import TEM as TEM_MUSICA

MODULOS = Path(os.environ.get('NODE_PATH') or anim.preparado() / 'node_modules')
SEM_NAVEGADOR = os.environ.get('NEX_SEM_NAVEGADOR') or not shutil.which('node') or not (MODULOS / 'playwright').exists()
SEM_3D = SEM_NAVEGADOR or not (MODULOS / anim.RAPIER).exists()
NOME = 'Ação Livre'
BREU = "p.filme({ exposicao: 1 }); await p.mundo({ ceu: ['#010101', '#010101', '#010101'], fundo: '#010101', luzCeu: .02 });"
ROTEIRO_LONGO = '''---
titulo: Teste
ppm: 150
---
## Caso
- quem: Ana
- onde: na loja
- origem: exemplo

## Entregas
- E1: a loja aberta

## Loops
- L1: abrir a loja

## Abertura
### B01 · abre L1, plano único
Aparece: a porta, sem corte
> Ana chegou na loja e a porta não abria de jeito nenhum.

## Capítulo 1: A porta
### B02 · entrega E1, fecha L1, retoma
Aparece: a loja aberta
> Quando achou a chave, abriu a loja e entrou.
'''


@unittest.skipIf(os.name == 'nt', 'o Python de mentira e um script de terminal')
class Percurso(Base):
    def setUp(self):
        super().setUp()
        self.casa, pacotes, modelo = self.tmp / 'casa', self.tmp / 'pacotes', self.tmp / 'modelo'
        self.aqui = self.tmp / 'pasta de trabalho'
        for d in (self.casa, pacotes, modelo, self.aqui):
            d.mkdir()
        for perto in ('Library/Caches', '.cache'):                       # o navegador ja instalado, sem ler nada mais da casa da pessoa
            real = Path.home() / perto / 'ms-playwright'
            if real.is_dir():
                (self.casa / perto).mkdir(parents=True)
                (self.casa / perto / 'ms-playwright').symlink_to(real, target_is_directory=True)
        (pacotes / 'faster_whisper.py').write_text('raise ImportError\n')            # nao carrega nem baixa modelo de fala
        (pacotes / 'kokoro_onnx.py').write_text(
            'import math\nclass Kokoro:\n    def __init__(self, *a): pass\n    def create(self, texto, voice, speed, lang):\n'
            '        return [int(9000 * math.sin(k / 9)) for k in range(24000)], 24000\n')
        (pacotes / 'soundfile.py').write_text(
            'import struct, wave\ndef write(arq, x, sr):\n    with wave.open(str(arq), "wb") as w:\n        w.setnchannels(1); w.setsampwidth(2)\n'
            '        w.setframerate(sr); w.writeframes(struct.pack(f"<{len(x)}h", *x))\n')
        for n in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
            (modelo / n).write_bytes(b'x')
        py = self.tmp / 'python-da-voz'
        py.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
        py.chmod(py.stat().st_mode | stat.S_IEXEC)
        self.env = {**{k: v for k, v in os.environ.items() if not k.endswith('_API_KEY')}, 'HOME': str(self.casa), 'PYTHONPATH': str(pacotes),
                    'NEX_KOKORO_PYTHON': str(py), 'NEX_KOKORO_DIR': str(modelo), 'NODE_PATH': str(MODULOS), 'NEX_PAGINAS': '1',
                    'NEX_GSAP': str(MODULOS / 'gsap/dist/gsap.min.js')}

    def nex(self, *a, cod=0):
        r = subprocess.run([sys.executable, '-B', str(RAIZ / 'motor' / 'nex.py'), *map(str, a)], capture_output=True, cwd=self.aqui, env=self.env)
        tela = (r.stdout + r.stderr).decode('utf-8', 'replace')
        self.assertEqual(r.returncode, cod, f'nex {" ".join(map(str, a))}\n{tela[-2500:]}')
        return tela

    def dos_dois_jeitos(self, percurso):
        """o mesmo percurso num projeto dito pelo nome e em outro dito pelo caminho relativo"""
        for jeito in ('nome', 'caminho'):
            with self.subTest(jeito):
                shutil.rmtree(self.aqui)
                self.aqui.mkdir()
                percurso(jeito)
                self.no_lugar()

    def no_lugar(self):
        """nada foi parar numa segunda pasta do projeto, nem solto na pasta de trabalho"""
        self.assertEqual([x.name for x in self.aqui.iterdir()], ['nex-videos'])
        self.assertEqual(len(list((self.aqui / 'nex-videos').iterdir())), 1)
        self.assertEqual([str(x) for x in (self.aqui / 'nex-videos').rglob('nex-videos')], [])

    def novo(self, jeito):
        """(a pasta, como dizer o projeto nos comandos)"""
        self.nex('novo', NOME)
        p = next((self.aqui / 'nex-videos').iterdir())
        return p, NOME if jeito == 'nome' else p.relative_to(self.aqui)

    def curto(self, jeito, **extra):
        p, dito = self.novo(jeito)
        gravar(p / 'roteiro.json', {'titulo': 'x', 'formato': 'limpo', **extra, 'blocos': [
            {'parte': parte, 'fala': fala, 'cena': 'titulo', 'tela': fala} for parte, fala in
            (('hook', 'Olha isto aqui'), ('body', 'Separe três tarefas hoje'), ('cta', 'Salve este vídeo'))]})
        gravar(p / 'estilo.json', {'transicao': 'corte'})
        self.nex('status', dito)
        self.nex('validar', dito)
        self.nex('aprovar', dito)
        self.nex('voz', dito, '--opcao', 'kokoro-local')
        self.assertTrue((p / 'audio' / 'voz.wav').is_file())
        self.nex('sincronizar', dito, '--aproximado')
        self.assertEqual(ler(p / 'tempos.json')['voz_sha'] is None, False)
        return p, dito

    def test_curto(self):
        def percurso(jeito):
            p, dito = self.curto(jeito)
            self.nex('render', dito, cod=1)                               # sem amostra aprovada para
            self.nex('amostra', dito, '--de', 0, '--ate', 1)
            self.nex('aprovar', dito, 'amostra')
            self.nex('render', dito)
            self.nex('render', dito)                                      # repetir o comando tambem
            self.assertGreater(info(p / 'saida' / 'video.mp4')['duracao'], 3)
            self.assertIn('[ok] 1080x1920', self.nex('qa', dito, cod=2))              # 2: curto demais e legenda estimada, de proposito
        self.dos_dois_jeitos(percurso)

    @unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar)')
    def test_curto_no_estudio(self):
        def percurso(jeito):
            p, dito = self.curto(jeito, formato='sob-medida')
            self.nex('estudio', dito, 'sobmedida')
            self.nex('estudio-sinc', dito, 'sobmedida')
            self.nex('estudio-render', dito, 'sobmedida', cod=1)
            self.nex('amostra', dito, '--de', 0, '--ate', .5)
            self.nex('aprovar', dito, 'amostra')
            self.nex('estudio-render', dito, 'sobmedida')
            self.assertTrue((p / 'saida' / 'video.mp4').is_file())
        self.dos_dois_jeitos(percurso)

    @unittest.skipUnless(TEM_MUSICA, 'sem librosa/numpy/scipy/ffmpeg')
    def test_musica(self):
        def percurso(jeito):
            p, dito = self.novo(jeito)
            (p / 'musica').mkdir()
            ff('-f', 'lavfi', '-i', 'testsrc=s=180x320:r=30:d=3', '-pix_fmt', 'yuv420p', p / 'midia' / 'a.mp4')
            ff('-f', 'lavfi', '-i', 'sine=f=200:d=2', p / 'musica' / 'trecho-1.wav')
            gravar(p / 'musica' / 'trecho-1.json', {'faixa': 'x.mp3', 'segmentos': [[0, 2]], 'duracao': 2, 'virada': 1, 'canta': False,
                                                    'compassos': [{'t': 0, 'parte': 'virada'}], 'batidas': [{'t': 0}, {'t': 1}], 'golpes': [{'t': 1, 'forca': 1}]})
            gravar(p / 'montagem.json', {'trecho': 'musica/trecho-1.json', 'planos': [
                {'clipe': 'midia/a.mp4', 'ideia': 'x', 'golpe': 'virada', 'gesto': 1.5, 'foco': .5}]})
            self.nex('montar', dito, '--rascunho')
            self.nex('montar', dito, cod=1)                               # sem amostra aprovada para
            self.nex('montar', dito, '--amostra')
            self.nex('aprovar', dito, 'amostra')
            self.nex('montar', dito)
            self.assertAlmostEqual(info(p / 'saida' / 'com-musica.mp4')['duracao'], 2, delta=.1)
        self.dos_dois_jeitos(percurso)

    @unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar)')
    def test_longo(self):
        def percurso(jeito):
            dito = NOME if jeito == 'nome' else 'nex-videos/teste'
            self.nex('longo', 'produzir', dito, '--ideia', 'teste')
            self.nex('longo', 'produzir', dito)
            d = next((self.aqui / 'nex-videos').iterdir()) / 'longo'
            gravar(d / 'estilo.json', {'temas': {'explica': {'fundo': '#14141c', 'texto': '#ffffff'}}, 'movimento': {'borrao': 0}})
            gravar(d / 'mapa.json', {'fps': 30, 'largura': 1920, 'altura': 1080, 'cenas': [{'id': 'a', 'tipo': 'a', 'de': 0, 'ate': 12, 'dados': {'titulo': 'Um'}}]})
            (d / 'cenas').mkdir(exist_ok=True)
            (d / 'cenas' / 'a.js').write_text(CENA % ('a', ''))
            self.nex('longo', 'render', dito, cod=1)                      # sem amostra aprovada para
            self.nex('longo', 'amostra', dito)
            self.nex('longo', 'produzir', dito, '--aprovar', 'amostra')
            self.nex('longo', 'render', dito)
            self.assertAlmostEqual(info(d / 'saida' / 'video.mp4')['duracao'], .4, delta=.1)
        self.dos_dois_jeitos(percurso)

    @unittest.skipIf(SEM_3D, 'sem o kit 3D preparado (nex.py preparar)')
    def test_curto_em_cena3d(self):
        def percurso(jeito):
            p, dito = self.curto(jeito, formato='sob-medida')
            self.assertIn('motores/cena3d/LEIA.md', self.nex('estudio', dito, 'cena3d'))
            web = p / 'estudio' / 'sobmedida' / 'web'
            plano = web / 'planos' / '1-comece.js'
            cru = plano.read_text(encoding='utf-8')
            plano.write_text(cru.replace("p.sol({", BREU + " p.sol({").replace('forca: 5', 'forca: .01'), encoding='utf-8')
            self.assertIn('escura demais', self.nex('estudio-render', dito, 'cena3d', '--rascunho'))      # o aviso do kit chega a tela
            plano.write_text(cru, encoding='utf-8')
            self.nex('estudio', dito, 'cena3d')                           # abrir de novo atualiza o kit e nao mexe nos planos
            self.assertEqual(plano.read_text(encoding='utf-8'), cru)
            self.assertNotIn('AVISO [cena3d]', self.nex('estudio-fotos', dito, 'cena3d', '0.5,2.5'))
            self.assertRegex(self.nex('salvar-formato', dito, 'vaso'), 'formato salvo')
            shutil.rmtree(p / 'estudio')
            self.nex('estudio', dito, 'vaso')                             # o formato salvo volta com os planos e o kit
            self.assertEqual(plano.read_text(encoding='utf-8'), cru)
            self.assertTrue((web / 'cena3d' / 'cena3d.js').is_file())
            shutil.rmtree(self.casa / '.nex-video-gen' / 'formatos')
            self.nex('estudio-render', dito, 'cena3d', cod=1)             # sem amostra aprovada para
            self.nex('amostra', dito, 'cena3d', '--de', 0, '--ate', .3)
            self.nex('aprovar', dito, 'amostra')
        self.dos_dois_jeitos(percurso)

    def longo_pronto(self, jeito, cenas, palavras):
        dito = NOME if jeito == 'nome' else 'nex-videos/teste'
        self.nex('longo', 'produzir', dito, '--ideia', 'teste')
        d = next((self.aqui / 'nex-videos').iterdir()) / 'longo'
        shutil.copytree(RAIZ / 'motores' / 'longo' / 'exemplo-3d', d, dirs_exist_ok=True)
        gravar(d / 'mapa.json', {'fps': 30, 'largura': 1920, 'altura': 1080, 'cenas': cenas})
        gravar(d / 'fala' / 'palavras.json', palavras)
        return d, dito

    @unittest.skipIf(SEM_3D, 'sem o kit 3D preparado (nex.py preparar)')
    def test_longo_com_duas_cenas_3d_emendadas(self):
        falas = ler(RAIZ / 'motores' / 'longo' / 'exemplo-3d' / 'fala' / 'palavras.json')
        falas += [{**w, 'id': 'b' + w['id'], 'de': w['de'] + 4, 'ate': w['ate'] + 4} for w in falas]

        def percurso(jeito):
            d, dito = self.longo_pronto(jeito, [
                {'id': 'panela', 'tipo': 'panela', 'de': 0, 'ate': 120, 'tema': 'explica', 'transicao': {'tipo': 'dissolve', 'quadros': 12}},
                {'id': 'breu', 'tipo': 'breu', 'de': 120, 'ate': 240, 'tema': 'explica'}], falas)
            cena = (d / 'cenas' / 'panela.js').read_text(encoding='utf-8').replace("CENAS['panela']", "CENAS['breu']")
            (d / 'cenas' / 'breu.js').write_text(cena.replace("    p.sol({", BREU + " p.sol({").replace('forca: 5', 'forca: .01').replace('forca: 2', 'forca: .01')
                                                 .replace("k.fosco('#8a6448', { granulo: .3 })", "await k.materia('teste')"), encoding='utf-8')
            self.assertIn("textura 'teste' nao baixada", self.nex('longo', 'previa', dito, cod=1))
            tex = d / 'materiais' / 'textura' / 'teste'
            tex.mkdir(parents=True)
            for n, cor in (('cor', '0x9a8a70'), ('nor', '0x8080ff'), ('rug', '0x909090')):
                ff('-f', 'lavfi', '-i', f'color=c={cor}:s=64x64', '-frames:v', 1, tex / f'{n}.jpg')
            gravar(tex / 'info.json', {'nome': 'teste', 'origem': 'local', 'licenca': 'CC0', 'tamanho': 1, 'mapas': {'cor': 'cor.jpg', 'nor': 'nor.jpg', 'rug': 'rug.jpg'}})
            r = subprocess.run(['node', RAIZ / 'motores' / 'cena3d' / 'cena3d.mjs', 'baixar', d.relative_to(self.aqui)], capture_output=True, text=True, cwd=self.aqui, env=self.env)
            self.assertEqual(r.returncode, 0, r.stderr)                   # le cenas/ e nao baixa o que ja esta la
            tela = self.nex('longo', 'previa', dito)
            self.assertRegex(tela, r"\(breu\): \[cena3d\].*plano 'breu': a imagem inteira esta escura demais")
            self.assertNotIn("plano 'panela'", tela)
            v, cru = d / 'saida' / 'previa.mp4', self.tmp / 'q.raw'
            luz = []
            for t in (3.6, 4.2, 5):                                       # a cena que sai, a emenda, a que entra
                ff('-ss', t, '-i', v, '-frames:v', 1, '-vf', 'scale=32:18,format=gray', '-f', 'rawvideo', cru)
                luz.append(sum(cru.read_bytes()) / 576)
            self.assertGreater(luz[0], luz[1] + 8)
            self.assertGreater(luz[1], luz[2] + 8)
        self.dos_dois_jeitos(percurso)

    @unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar)')
    def test_longo_so_com_a_voz_da_abertura(self):
        ff('-f', 'lavfi', '-i', 'sine=300:r=48000:d=4', self.tmp / 'voz de teste.wav')

        def percurso(jeito):
            dito = NOME if jeito == 'nome' else 'nex-videos/teste'
            self.nex('longo', 'produzir', dito, '--ideia', 'teste')
            p = next((self.aqui / 'nex-videos').iterdir())
            (p / 'roteiro-longo.md').write_text(ROTEIRO_LONGO, encoding='utf-8')
            r = subprocess.run([sys.executable, '-B', RAIZ / 'skills' / 'nex-roteiro-longo' / 'scripts' / 'conferir.py', p.relative_to(self.aqui) / 'roteiro-longo.md'],
                               capture_output=True, text=True, cwd=self.aqui, env=self.env)
            self.assertTrue((p / 'roteiro.json').is_file(), r.stdout + r.stderr)
            self.assertIn('ainda sem voz: p02', self.nex('audio', dito, self.tmp / 'voz de teste.wav', '--parte', 'p01'))
            self.nex('sincronizar', dito, '--aproximado')
            d = p / 'longo'
            self.assertEqual({w['id'][:3] for w in ler(d / 'fala' / 'palavras.json')}, {'b01'})
            gravar(d / 'estilo.json', {'temas': {'explica': {'fundo': '#14141c', 'texto': '#ffffff'}}, 'movimento': {'borrao': 0}})
            gravar(d / 'mapa.json', {'fps': 30, 'largura': 1920, 'altura': 1080, 'cenas': [{'id': 'a', 'tipo': 'a', 'de': 0, 'ate': 12, 'dados': {'titulo': 'Um'}}]})
            (d / 'cenas').mkdir(exist_ok=True)
            (d / 'cenas' / 'a.js').write_text(CENA % ('a', ''))
            self.nex('longo', 'amostra', dito)
            self.nex('longo', 'produzir', dito, '--aprovar', 'amostra')
            self.assertIn('falta a voz de p02', self.nex('longo', 'render', dito, cod=1))
            self.nex('audio', dito, self.tmp / 'voz de teste.wav', '--parte', 'p02')
            self.nex('sincronizar', dito, '--aproximado')
            self.assertEqual({w['id'][:3] for w in ler(d / 'fala' / 'palavras.json')}, {'b01', 'b02'})
            self.assertNotIn('falta a voz', self.nex('longo', 'produzir', dito))
        self.dos_dois_jeitos(percurso)

    def test_campanha(self):
        def percurso(jeito):
            dito = Path('nex-videos') / ('Campanha de Ação' if jeito == 'nome' else 'campanha-teste')
            c = self.aqui / dito
            for sub, i, f in (('hooks', 'H01', 440), ('hooks', 'H02', 600), ('bodies', 'B01', 330), ('ctas', 'C01', 700)):
                (c / sub).mkdir(parents=True, exist_ok=True)
                video(c / sub / f'{i}.mp4', 1.0, tam='180x320', freq=f)
            (c / 'campanha.json').write_text(json.dumps({'largura': 180, 'altura': 320, 'preset': 'ultrafast'}))
            onde = dito if jeito == 'nome' else dito.name                 # a pasta, ou so o nome dela, como nos outros comandos
            self.nex('campanha', onde, '--plano')
            self.nex('campanha', onde, '--montar')
            self.nex('campanha', onde, '--montar', cod=1)                 # sem o sim para
            self.nex('campanha', onde, '--aprovar')
            self.nex('campanha', onde, '--montar')
            self.assertEqual(len(list((c / 'anuncios').glob('*.mp4'))), 2)
            self.assertIn('H02', self.nex('campanha', onde, '--atual'))
        self.dos_dois_jeitos(percurso)


if __name__ == '__main__':
    unittest.main()

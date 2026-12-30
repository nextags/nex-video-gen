"""Testes do metodo de edicao: decupagem, proporcao, materiais, amostra e travas do render.
So biblioteca padrao (mais o que o motor ja pede). Rode:  python3 -m unittest discover -s motor/testes -p 'test_edicao*.py'"""
import json
import os
import shutil
import subprocess
import unittest
from unittest import mock
from pathlib import Path

from comum import Base, RAIZ, TEM_FFMPEG, TEM_NUMPY, calado, ff, ligar

from PIL import Image

from nexmotor import amostra, anim, decupagem, material, projeto, ref, som, voz
from nexmotor.util import Erro, gravar, ler


DURACOES = [1.4, 2.0, 0.8, 1.6, 1.2, 2.2]                      # cortes em 1.4 3.4 4.2 5.8 7.0
CORES = ['red', 'blue', 'white', 'green', 'black', 'yellow']


def video_conhecido(saida, tam):
    """planos de cor com duracao conhecida e um bumbo a cada 0,5 s (120 bpm)"""
    ent, rot = [], []
    for i, (d, c) in enumerate(zip(DURACOES, CORES)):
        ent += ['-f', 'lavfi', '-i', f'color={c}:s={tam}:r=30:d={d}']
        rot.append(f'[{i}:v]')
    ent += ['-f', 'lavfi', '-i', f"aevalsrc='0.8*sin(2*PI*90*t)*exp(-30*mod(t\\,0.5))':s=22050:d={sum(DURACOES)}"]
    ff(*ent, '-filter_complex', ''.join(rot) + f'concat=n={len(rot)}:v=1:a=0[v]', '-map', '[v]', '-map', f'{len(rot)}:a',
       '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', saida)


@unittest.skipUnless(TEM_FFMPEG, 'sem ffmpeg')
class Base(Base):                                              # sem whisper de verdade (ver comum)
    pass


class Decupagem(Base):
    def test_cortes_batidas_e_blocos(self):
        video_conhecido(self.tmp / 'a.mp4', '180x320')
        gravar(self.tmp / 'p.json', [{'w': 'oi', 's': 0.2, 'e': 0.6}, {'w': 'tchau', 's': 7.5, 'e': 8.0}])
        (d,), _ = calado(decupagem.decupar, self.tmp / 'proj', [self.tmp / 'a.mp4'], palavras=self.tmp / 'p.json')
        esperado = [1.4, 3.4, 4.2, 5.8, 7.0]
        self.assertEqual(len(d['cortes']), 5, d['cortes'])
        erro = max(abs(a - b) for a, b in zip(d['cortes'], esperado))
        self.assertLessEqual(erro, 0.07, d['cortes'])
        self.assertEqual(d['n_planos'], 6)
        self.assertAlmostEqual(d['bpm'], 120, delta=4)
        meio = [t for t in d['batidas'] if 1 < t < 8]
        self.assertLessEqual(max(abs(t - round(t * 2) / 2) for t in meio), 0.08, meio)
        self.assertEqual(d['planos'][0]['palavras'], 'oi')
        cor = d['planos'][0]['cores'][0]['cor']                 # o primeiro plano e vermelho
        r, g, b = (int(cor[i:i + 2], 16) for i in (1, 3, 5))
        self.assertTrue(r > 200 and g < 60 and b < 60, cor)
        pasta = self.tmp / 'proj' / 'referencia' / 'decupagem' / 'a'
        md = pasta / 'DECUPAGEM.md'
        self.assertIn('por que funciona', md.read_text(encoding='utf-8'))
        self.assertTrue((pasta / 'tira-01.jpg').exists())
        md.write_text('preenchido', encoding='utf-8')          # rodar de novo nao apaga o que foi escrito
        calado(decupagem.decupar_um, self.tmp / 'a.mp4', pasta, ouvir=False, bloco=10)
        self.assertEqual(md.read_text(encoding='utf-8'), 'preenchido')

    def test_video_longo_em_blocos_e_varios_videos(self):
        video_conhecido(self.tmp / 'a.mp4', '180x320')
        ff('-stream_loop', '2', '-i', self.tmp / 'a.mp4', '-c', 'copy', self.tmp / 'b.mp4')
        r, _ = calado(decupagem.decupar, self.tmp / 'proj', [self.tmp / 'a.mp4', self.tmp / 'b.mp4'], bloco=10)
        self.assertEqual([len(x['blocos']) for x in r], [1, 3])
        self.assertEqual(len(list((self.tmp / 'proj' / 'referencia' / 'decupagem').glob('*/decupagem.json'))), 2)

    def test_16x9_sem_deformar(self):
        v = self.tmp / 'w.mp4'                                  # quadrado branco no meio de um quadro 16:9
        ff('-f', 'lavfi', '-i', 'color=black:s=640x360:r=30:d=3', '-vf', 'drawbox=x=260:y=120:w=120:h=120:color=white:t=fill', '-pix_fmt', 'yuv420p', v)

        def quadrado(img, caixa):
            b = img.crop(caixa).convert('L').point(lambda p: 255 if p > 200 else 0).getbbox()
            self.assertAlmostEqual((b[2] - b[0]) / (b[3] - b[1]), 1.0, delta=0.06)

        calado(ref.analisar, self.tmp / 'p', v, so_estilo=True)
        folha = Image.open(self.tmp / 'p' / 'referencia' / 'folha.jpg')
        quadrado(folha, (10, 10, 490, 280))                     # celula 480x270
        (d,), _ = calado(decupagem.decupar, self.tmp / 'p', [v])
        self.assertEqual(d['proporcao'], '16:9')
        tira = Image.open(d['blocos'][0]['tira'])
        quadrado(tira, (8, 8, 8 + 391, 8 + 220))


SVG = b'''<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" onload="x()" viewBox="0 0 10 10">
<script>alert(1)</script><foreignObject><p/></foreignObject><style>@import url(https://fora/x.css);</style>
<a xlink:href="javascript:alert(1)"><rect width="10" height="10" style="fill:url(https://fora/a)" onclick="y()"/></a>
<image href="https://fora/i.png"/><path d="M0 0h10v10z" fill="#123456"/></svg>'''


class Material(Base):
    def setUp(self):
        super().setUp()
        base = 'https://svgl.app/library'
        self.web = ligar(self, {
            'https://api.svgl.app': json.dumps([{'title': 'Acme', 'route': base + '/acme.svg', 'url': 'https://acme.exemplo'}]).encode(),
            base + '/acme.svg': SVG,
            'https://commons.wikimedia.org/w/api.php': json.dumps({'query': {'pages': {'1': {'index': 1, 'imageinfo': [
                {'thumburl': 'https://upload.wikimedia.org/falsa.png', 'descriptionurl': 'https://commons.wikimedia.org/pagina'}]}}}}).encode(),
            'https://upload.wikimedia.org/falsa.png': b'<html>bloqueado</html>' * 50,
        })
        amb = mock.patch.dict(os.environ, {'PEXELS_API_KEY': '', 'PIXABAY_API_KEY': ''})
        amb.start()
        self.addCleanup(amb.stop)

    def test_logo_limpo_e_registrado(self):
        (arq,), _ = calado(material.buscar, self.tmp, 'logo', 'Acme', cena='2')
        texto = arq.read_text(encoding='utf-8')
        for ruim in ('script', 'onload', 'onclick', 'javascript', 'foreignObject', 'fora/', '@import'):
            self.assertNotIn(ruim, texto)
        self.assertIn('#123456', texto)
        md = (self.tmp / 'materiais.md').read_text(encoding='utf-8')
        self.assertIn('midia/logo-acme-1.svg', md)
        self.assertIn('svgl', md)
        self.assertEqual({c['User-Agent'] for _, c in self.web.pedidos}, {material.AGENTE})
        self.assertEqual(self.web.pedidos[0][0], 'https://api.svgl.app?search=Acme')

    def test_svg_com_entidade(self):
        with self.assertRaises(Erro):
            material.limpar_svg(b'<!DOCTYPE svg [<!ENTITY a "aaaa">]><svg xmlns="http://www.w3.org/2000/svg">&a;</svg>')

    def test_arquivo_que_nao_e_imagem(self):
        with self.assertRaises(Erro) as e:
            calado(material.buscar, self.tmp, 'foto', 'praia')
        self.assertIn('nao e jpg', str(e.exception))
        self.assertFalse((self.tmp / 'materiais.md').exists())
        self.assertEqual(list((self.tmp / 'midia').iterdir()), [])

    def test_falha_de_rede(self):
        from nexmotor import rede
        with mock.patch.object(rede, '_abrir', side_effect=OSError('sem rede')):
            with self.assertRaises(Erro) as e:
                calado(material.buscar, self.tmp, 'logo', 'acme')
        self.assertIn('falha de rede', str(e.exception))
        self.assertFalse((self.tmp / 'materiais.md').exists())


class AmostraEAprovacao(Base):
    def test_aprovada_desaprovada_e_mudanca_de_formato(self):
        p = self.tmp / 'p'
        shutil.copytree(RAIZ / 'exemplos' / 'carrinho', p)
        (p / 'saida').mkdir(exist_ok=True)
        calado(voz.sincronizar, p, estimar=True, quieto=True)
        with self.assertRaises(Erro):
            amostra.aprovar(p)                                  # sem amostra nao ha o que aprovar
        self.assertIn('nao ha amostra aprovada', amostra.problema(p))
        video, saida = calado(amostra.amostra, p, de=0, ate=1.2, ref=None)
        self.assertEqual(video.name, 'amostra-1.mp4')
        self.assertTrue((p / 'saida' / 'amostra-1-tira.jpg').exists())
        calado(amostra.aprovar, p)
        self.assertIsNone(amostra.problema(p))
        calado(amostra.aprovar, p, 'quero outra cor')
        self.assertFalse(amostra.aprovada(p))
        self.assertIn('NAO aprovada', ' '.join(ler(p / 'estado.json')['historico']))
        video, _ = calado(amostra.amostra, p, de=0, ate=1, ref=video)
        self.assertTrue((p / 'saida' / 'amostra-2-cego.jpg').exists())
        calado(amostra.aprovar, p)
        gravar(p / 'estilo.json', {'base': 'pop'})              # mudou o visual: a aprovacao cai
        self.assertFalse(amostra.aprovada(p))
        with self.assertRaises(Erro):
            amostra.amostra(p, de=0, ate=40)


class Travas(Base):
    def test_salvar_formato_nao_sobrescreve(self):
        web = self.tmp / 'p' / 'estudio' / 'sobmedida' / 'web'
        web.mkdir(parents=True)
        (web / 'cenas.js').write_text('novo', encoding='utf-8')
        with mock.patch.object(anim, 'SALVOS', self.tmp / 'salvos'):
            calado(anim.salvar_formato, self.tmp / 'p', 'meu')
            alvo = self.tmp / 'salvos' / 'meu' / 'web' / 'cenas.js'
            alvo.write_text('antigo', encoding='utf-8')
            with self.assertRaises(Erro):
                anim.salvar_formato(self.tmp / 'p', 'meu')
            self.assertEqual(alvo.read_text(encoding='utf-8'), 'antigo')
            calado(anim.salvar_formato, self.tmp / 'p', 'meu', True)
            self.assertEqual(alvo.read_text(encoding='utf-8'), 'novo')
            (web / 'cenas.js').write_text('terceiro', encoding='utf-8')
            with mock.patch.object(anim.shutil, 'copy', side_effect=OSError('disco cheio')), self.assertRaises(OSError):
                calado(anim.salvar_formato, self.tmp / 'p', 'meu', True)      # falha no meio: o anterior fica
            self.assertEqual(alvo.read_text(encoding='utf-8'), 'novo')
            self.assertEqual([p.name for p in (self.tmp / 'salvos').iterdir()], ['meu'])

    def test_video_falso_nao_conclui(self):
        (self.tmp / 'saida').mkdir()
        for conteudo in (b'', b'isto nao e um video' * 200):
            (self.tmp / 'saida' / 'video.mp4').write_bytes(conteudo)
            with self.assertRaises(Erro):
                projeto.concluir(self.tmp)

    @unittest.skipUnless(TEM_NUMPY, 'os efeitos pedem numpy')
    def test_mix_velho_e_erro_de_audio(self):
        (self.tmp / 'audio').mkdir()
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=1', self.tmp / 'audio' / 'voz.wav')
        gravar(self.tmp / 'sons.json', [{'t': 0.2, 'som': 'pop'}])
        ff('-f', 'lavfi', '-i', 'sine=f=200:d=1', self.tmp / 't.wav')
        calado(som.mixar, self.tmp, self.tmp / 't.wav')
        guardada = self.tmp / som.opcoes(self.tmp)['trilha']      # a trilha de fora e copiada para o projeto
        self.assertEqual(guardada.read_bytes(), (self.tmp / 't.wav').read_bytes())
        (self.tmp / 'ruim.mp3').write_bytes(b'nada' * 100)
        with self.assertRaises(Erro):
            calado(som.mixar, self.tmp, self.tmp / 'ruim.mp3')

    def test_render_do_navegador_para_no_erro_do_ffmpeg(self):
        modulos = os.environ.get('NODE_PATH') or str(anim.preparado() / 'node_modules')
        if not (shutil.which('node') and (Path(modulos) / 'playwright').exists()):
            self.skipTest('sem node/playwright (defina NODE_PATH)')
        (self.tmp / 'web').mkdir()
        (self.tmp / 'web' / 'index.html').write_text('<script>window.DUR=1;window.renderAt=t=>{document.body.textContent=t}</script>', encoding='utf-8')
        env = dict(os.environ, NODE_PATH=modulos)
        cmd = ['node', str(anim.SOB / 'render.mjs'), 'video']
        bom = subprocess.run(cmd + ['ok.mp4', '10', '--de', '0.2', '--ate', '0.7'], cwd=self.tmp, env=env, capture_output=True, text=True, timeout=40)
        self.assertEqual(bom.returncode, 0, bom.stdout + bom.stderr)
        self.assertAlmostEqual(decupagem.info(self.tmp / 'ok.mp4')['duracao'], 0.5, delta=0.11)
        ruim = subprocess.run(cmd + [str(self.tmp / 'nao-existe' / 'x.mp4'), '10'], cwd=self.tmp, env=env, capture_output=True, text=True, timeout=40)
        self.assertNotEqual(ruim.returncode, 0, ruim.stdout)


if __name__ == '__main__':
    unittest.main()

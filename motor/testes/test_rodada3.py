"""Terceira revisao da juncao: um teste por item, mais os defeitos do teste de primeira viagem."""
import io
import json
import os
import shutil
import subprocess
import unittest
import zipfile
from unittest import mock

from comum import Base, RAIZ, calado, ff, ligar

from PIL import Image

from nexmotor import amostra, anim, decupagem, extras, material, projeto, render, som, voz
from nexmotor.util import Erro, gravar, ler
from test_bloqueios import curto, nex
from test_bloqueios2 import pcm


def wav(arq, dur=4, f=300):
    ff('-f', 'lavfi', '-i', f'sine=f={f}:d={dur}', arq)
    return arq


class Arquivos(Base):
    def test_01_som_nao_apaga_a_propria_entrada(self):
        p = self.projeto(voz_dur=4)
        calado(som.mixar, p)
        mix = p / 'saida' / 'mix.wav'
        wav(mix, 3, 900)                                           # editada a mao
        editada = mix.read_bytes()
        calado(som.mixar, p, str(mix))
        self.assertIn(editada, [a.read_bytes() for a in p.rglob('*.wav')])

    def test_03_decupar_com_caminho_relativo(self):
        self.projeto()
        ff('-f', 'lavfi', '-i', 'color=red:s=90x160:r=30:d=2', '-pix_fmt', 'yuv420p', self.tmp / 'v.mp4')
        ant = os.getcwd()
        os.chdir(self.tmp)
        try:
            calado(decupagem.decupar, 'p', ['v.mp4'])
        finally:
            os.chdir(ant)


class RoteiroSemParte(Base):
    def livre(self, voz_dur=4, **perfil):
        p = self.projeto()
        gravar(p / 'brief.json', {'perfil': dict(estrutura='livre', **perfil)})
        gravar(p / 'roteiro.json', {'formato': 'limpo', 'blocos': [{'fala': 'primeira fala do video', 'tela': 'um'}, {'fala': 'segunda fala do video', 'tela': 'dois'}]})
        if voz_dur:
            calado(voz.importar, p, wav(self.tmp / 'v.wav', voz_dur))
        return p

    def test_04_sincronizar_voz_por_partes(self):
        p = self.livre(voz_dur=None)
        calado(voz.importar, p, wav(self.tmp / 'a.wav'), 'body')
        calado(voz.sincronizar, p, aproximado=True)
        self.assertEqual(len(ler(p / 'tempos.json')['blocos'][1]['palavras']), 4)

    def test_05_roteiro_md(self):
        p = self.livre()
        calado(projeto.roteiro_md, p)
        self.assertIn('segunda fala', (p / 'roteiro.md').read_text())
        q = self.projeto('q')
        gravar(q / 'brief.json', {'perfil': {'voz': False}})
        gravar(q / 'roteiro.json', {'blocos': [{'parte': 'hook', 'tela': 'oi'}]})
        calado(projeto.roteiro_md, q)

    def test_06_colar_exportar_custo(self):
        p = self.livre()
        out, _ = calado(voz.colar, p)
        self.assertIn('segunda fala', out.read_text())
        out, _ = calado(voz.exportar, p)
        self.assertIn('segunda fala', (out / 'SCRIPT.md').read_text())
        _, s = calado(voz.custo, p)
        self.assertNotIn('Roteiro: 0 caracteres', s)

    def test_todos_os_comandos_nos_tres_roteiros(self):
        a = self.livre()
        b = self.projeto('mudo')
        gravar(b / 'brief.json', {'perfil': {'voz': False}})
        rot = ler(b / 'roteiro.json')
        for bl in rot['blocos']:
            bl.pop('fala', None)
            bl['dur'] = 1
        gravar(b / 'roteiro.json', rot)
        c = self.projeto('sem-legenda')
        gravar(c / 'brief.json', {'perfil': {'legenda': False}})
        calado(voz.importar, c, wav(self.tmp / 'c.wav', 8))
        for p in (a, b, c):
            sinc = ['sincronizar', p] + (['--aproximado'] if p == a else [])
            for cmd in (sinc, ['validar', p], ['roteiro-md', p], ['custo', p], ['colar', p], ['exportar', p], ['status', p], ['srt', p],
                        ['quadros', p, '--tempos', '0.5'], ['variacao', p, 'hook']):
                cod, s = nex(*cmd)
                self.assertNotIn('Traceback', s, f'{p.name}: {cmd[0]}\n{s}')
                self.assertEqual(cod, 0, f'{p.name}: {cmd[0]}\n{s}')


class AmostraEFinal(Base):
    def video(self, nome, cor):
        v = self.tmp / nome
        ff('-f', 'lavfi', '-i', f'color={cor}:s=270x480:r=30:d=3', '-f', 'lavfi', '-i', 'sine=f=300:d=3', '-pix_fmt', 'yuv420p', '-shortest', v)
        return v

    def aprovar(self, p, **kw):
        calado(amostra.amostra, p, de=0, ate=2, **kw)
        calado(amostra.aprovar, p)

    def test_07_mesma_luz_outra_cor(self):
        p = self.projeto()
        self.aprovar(p, arquivo=self.video('a.mp4', 'red'))
        v = self.video('v.mp4', 'green')
        self.assertIsNotNone(amostra.problema(p, amostra.contexto(p, 'extra', arquivo=v)))

    def test_08_clipe_desligado_na_pagina(self):
        p = self.projeto(voz_dur=4)
        (p / 'estudio' / 'sobmedida' / 'web' / 'midia' / 'c').mkdir(parents=True)
        wav(p / 'estudio' / 'sobmedida' / 'web' / 'midia' / 'c' / 'audio.wav', 4, 700)
        pagina = p / 'estudio' / 'sobmedida' / 'web' / 'cenas.js'
        pagina.write_text('[{"id": "c", "t": 0, "dur": 4, "ini": 0, "vel": 1}]')
        real = subprocess.run

        def falso(cmd, **kw):
            c = [str(x) for x in cmd]
            if c[0] != 'node':
                return real(cmd, **kw)
            if 'sons' in c:
                return subprocess.CompletedProcess(cmd, 0, f'DUR=4\nSONS=[]\nCLIPES={pagina.read_text()}\n', '')
            real(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=red:s=270x480:r=30:d=2', '-pix_fmt', 'yuv420p',
                  str(kw['cwd'] / c[3])], check=True)
            return subprocess.CompletedProcess(cmd, 0, '', '')

        with mock.patch.object(anim.subprocess, 'run', falso), mock.patch.object(anim, 'ambiente', lambda: dict(os.environ)):
            self.aprovar(p, motor='sobmedida')
            self.assertIsNone(amostra.problema(p))
            pagina.write_text('[]')
            self.assertIn('clipe', amostra.problema(p))

    def test_09_10_legenda_resolvida_num_lugar_so(self):
        p = curto(self.projeto(voz_dur=8))
        gravar(p / 'brief.json', {'perfil': {'legenda': False}})
        self.assertFalse(render.Filme(p).t['legenda'])
        self.aprovar(p)
        self.assertIsNone(amostra.problema(p, amostra.contexto(p, 'texto', legendas=False)))
        cod, s = nex('amostra', p, '--de', '0', '--ate', '2', '--com-legenda')
        self.assertEqual(cod, 0, s)
        calado(amostra.aprovar, p)
        self.assertIsNone(amostra.problema(p, amostra.contexto(p, 'texto', legendas=True)))

    def test_11_trilha_em_video_de_fora(self):
        p = self.projeto()
        with self.assertRaises(Erro) as e:
            calado(amostra.amostra, p, arquivo=self.video('a.mp4', 'red'), de=0, ate=2, trilha=wav(self.tmp / 'm.wav'))
        self.assertIn('MP4', str(e.exception))

    def test_12_ultimo_efeito_removido(self):
        p = self.projeto()
        for sons in ('[{"t": 1, "som": "pop"}]', '[]'):
            with mock.patch.object(anim.subprocess, 'run', lambda *a, **k: subprocess.CompletedProcess([], 0, f'SONS={sons}', '')):
                calado(anim._eventos_do_formato, p, p, {})
        self.assertEqual(ler(p / 'eventos.json'), [])

    def test_13_clipe_muito_esticado(self):
        p = self.projeto()
        calado(som.faixa, p, 5, clipes=[{'arq': wav(self.tmp / 'c.wav', 1), 't': 0, 'vel': 0.2, 'dur': 5}])

    def test_ajustar_nova_amostra_aprovar_render(self):
        p = curto(self.projeto(voz_dur=8))
        passos = lambda: nex('amostra', p, '--de', '0', '--ate', '2')
        self.assertEqual(passos()[0], 0)
        rot = ler(p / 'roteiro.json')
        rot['blocos'][0]['tela'] = 'ajuste pedido na *revisao*'
        gravar(p / 'roteiro.json', rot)
        cod, s = nex('aprovar', p, 'amostra')
        self.assertNotEqual(cod, 0, s)
        self.assertIn('nex.py amostra', s)
        for cmd in (passos, lambda: nex('aprovar', p, 'amostra'), lambda: nex('render', p)):
            cod, s = cmd()
            self.assertEqual(cod, 0, s)


class PrimeiraViagem(Base):
    def test_env_do_projeto(self):
        p = self.projeto()
        (p / '.env').write_text('NEX_KOKORO_DIR=/modelo\nNEX_CHROME=/tmp/x\nNEX_RECORTADOR=rm\n')
        with mock.patch.dict(os.environ, {'HOME': str(self.tmp)}):
            for k in ('NEX_KOKORO_DIR', 'NEX_CHROME', 'NEX_RECORTADOR'):
                os.environ.pop(k, None)
            voz.carregar_env(p)
            self.assertEqual(os.environ.get('NEX_KOKORO_DIR'), '/modelo')
            self.assertNotIn('NEX_CHROME', os.environ)          # programa so pelo arquivo da pasta do usuario
            self.assertNotIn('NEX_RECORTADOR', os.environ)

    def test_estimativa_de_voz_neural(self):
        # medido: voz local (Kokoro) falou em 15,1 s o que a conta antiga dava como 18,2 s
        rot = {'blocos': [{'fala': 'O cheiro de chuva que voce ama e feito por bacterias. Elas vivem na terra, e cada gota que cai prende bolhas de ar, '
                                   'que sobem e estouram feito champanhe, jogando esse perfume pra cima. E o seu nariz sente ate uma colherinha dele em duzentas piscinas olimpicas.'}]}
        self.assertTrue(13.8 < voz.estimar_duracao(rot) < 16.4, voz.estimar_duracao(rot))

    def test_sincronia_estimada_para_e_explica(self):
        p = self.projeto(voz_dur=20)
        rot = ler(p / 'roteiro.json')
        gravar(p / 'audio' / 'partes.json', {'modo': 'inteiro', 'texto': voz.assinatura(voz.texto_parte(rot))})
        antes = (p / 'tempos.json').read_bytes()
        with self.assertRaises(Erro) as e:
            calado(voz.sincronizar, p)
        self.assertIn('faster-whisper', str(e.exception))
        self.assertIn('--aproximado', str(e.exception))
        self.assertEqual((p / 'tempos.json').read_bytes(), antes)
        calado(voz.sincronizar, p, aproximado=True)

    def test_textura_completa_hdri_e_modelo(self):
        def jpg():
            b = io.BytesIO()
            Image.new('RGB', (1024, 1024), 'gray').save(b, 'JPEG')
            return b.getvalue()
        d = 'https://dl.polyhaven.org/f/'
        api = 'https://api.polyhaven.com/'
        u = lambda n: {'2k': {'jpg': {'url': d + n}}}
        ids = {'dry_mud': {'name': 'Dry Mud', 'tags': ['cracked'], 'download_count': 1},
               'brick': {'name': 'Brick', 'tags': ['dry', 'mud', 'cracked'], 'download_count': 99}}
        rotas = {api + 'assets': json.dumps(ids).encode(),
                 api + 'files/dry_mud': json.dumps({'Diffuse': u('c.jpg'), 'nor_gl': u('n.jpg'), 'Rough': u('r.jpg'), 'Displacement': u('h.jpg'),
                                                    'hdri': {'2k': {'hdr': {'url': d + 'ceu.hdr'}}},
                                                    'gltf': {'2k': {'gltf': {'url': d + 'm.gltf', 'include': {'textures/c.jpg': {'url': d + 'c.jpg'},
                                                                                                             'm.bin': {'url': d + 'm.bin'}}}}}}).encode(),
                 d + 'c.jpg': jpg(), d + 'n.jpg': jpg(), d + 'r.jpg': jpg(), d + 'h.jpg': jpg(), d + 'm.bin': b'bin',
                 d + 'ceu.hdr': b'#?RADIANCE\n' + b'0' * 2000, d + 'm.gltf': b'{"asset": {"version": "2.0"}}'}
        ligar(self, rotas)
        p = self.projeto()
        _, s = calado(material.buscar, p, 'textura', 'dry mud', fonte='polyhaven')
        pasta = p / 'midia' / 'textura-dry_mud'                  # o nome que bate vem antes do mais baixado
        self.assertEqual(sorted(x.name for x in pasta.iterdir()), ['cor.jpg', 'deslocamento.jpg', 'relevo.jpg', 'rugosidade.jpg'])
        self.assertIn('brick', s)                                # os outros nomes, para a IA escolher
        self.assertIn('CC0', (p / 'materiais.md').read_text())
        calado(material.buscar, p, 'hdri', 'dry_mud')
        self.assertTrue(list((p / 'midia').glob('hdri-dry_mud/*.hdr')))
        calado(material.buscar, p, 'modelo', 'dry_mud')
        self.assertTrue((p / 'midia' / 'modelo-dry_mud' / 'textures' / 'c.jpg').exists())

    def test_trilha_com_volume_abaixa_na_fala_e_sai_em_14(self):
        p = self.projeto()
        (p / 'audio').mkdir(exist_ok=True)
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=6', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-filter_complex',
           '[0:a]volume=4[f];[1:a]atrim=0:6[s];[f][s]concat=n=2:v=0:a=1', p / 'audio' / 'voz.wav')
        musica = wav(self.tmp / 'm.wav', 3, 1500)

        def nivel(de):                                           # so a musica (1500 Hz)
            r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(de), '-t', '2', '-i', str(p / 'saida' / 'mix.wav'), '-af',
                                'bandpass=f=1500:width_type=h:w=50,bandpass=f=1500:width_type=h:w=50', '-ac', '1', '-f', 's16le', '-'], capture_output=True, check=True)
            import array
            return max(abs(x) for x in array.array('h', r.stdout)[4000:])

        calado(som.faixa, p, 12, trilha=musica)
        sob, pausa = nivel(2), nivel(9)
        self.assertGreater(pausa, sob * 1.6)
        r = subprocess.run(['ffmpeg', '-i', str(p / 'saida' / 'mix.wav'), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
        lufs = float(r.stderr.rsplit('I:', 1)[1].split('LUFS')[0])
        self.assertTrue(-16.5 < lufs < -12, lufs)
        gravar(p / 'brief.json', {'trilha_volume': 0.05})
        calado(som.faixa, p, 12)
        self.assertLess(nivel(9), pausa * 0.6)

    def test_rascunho_do_estudio_sem_aprovacao(self):
        p = self.projeto(voz_dur=4)
        (p / 'estudio' / 'sobmedida').mkdir(parents=True)
        real = subprocess.run
        pedidos = []

        def falso(cmd, **kw):
            c = [str(x) for x in cmd]
            if c[0] != 'node':
                return real(cmd, **kw)
            if 'sons' in c:
                return subprocess.CompletedProcess(cmd, 0, 'DUR=4\nSONS=[]\nCLIPES=[]\n', '')
            pedidos.append(c)
            real(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=red:s=360x640:r=15:d=4', '-pix_fmt', 'yuv420p',
                  str(kw['cwd'] / c[3])], check=True)
            return subprocess.CompletedProcess(cmd, 0, '', '')

        with mock.patch.object(anim.subprocess, 'run', falso), mock.patch.object(anim, 'ambiente', lambda: dict(os.environ)):
            calado(anim.estudio_render, p, 'sobmedida', rascunho=True)
        self.assertIn('--largura', pedidos[0])
        self.assertGreater(max(map(abs, pcm(p / 'saida' / 'rascunho.mp4'))), 500)
        self.assertFalse((p / 'saida' / 'video.mp4').exists())


if __name__ == '__main__':
    unittest.main()

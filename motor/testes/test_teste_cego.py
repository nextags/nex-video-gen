"""O que travou quem usou a skill inteira pela primeira vez, sem ajuda: um teste para cada parada. Nada pago, nada na rede."""
import io
import json
import os
import stat
import subprocess
import sys
import unittest
import urllib.request
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from comum import RAIZ, Base, calado, ff, ligar

from nexmotor import amostra, anim, material, rede, render, som, voz
from nexmotor.util import Erro, gravar, ler


def trocar(caso, alvo, nome, valor):
    m = mock.patch.object(alvo, nome, valor)
    m.start()
    caso.addCleanup(m.stop)


class ModulosDeNode(Base):
    """playwright, three e gsap instalados fora da skill e apontados pelo NODE_PATH"""

    def setUp(self):
        super().setUp()
        self.mods = self.tmp / 'mods'
        for arq in ('playwright/package.json', 'three/build/three.module.js', 'three/build/three.core.js', 'gsap/dist/gsap.min.js'):
            (self.mods / arq).parent.mkdir(parents=True, exist_ok=True)
            (self.mods / arq).write_text('{}')
        trocar(self, anim, 'preparado', lambda: self.tmp / 'nada')
        trocar(self, anim, 'chromium_do_playwright', lambda: True)
        m = mock.patch.dict(os.environ, {'NODE_PATH': os.pathsep.join([str(self.tmp / 'vazia'), str(self.mods)])})
        m.start()
        self.addCleanup(m.stop)

    def test_o_estudio_abre_com_os_modulos_do_node_path(self):
        self.assertEqual(anim.pronto(), [])
        p = self.projeto()
        calado(anim.estudio_abrir, p, 'sobmedida')
        vendor = p / 'estudio' / 'sobmedida' / 'web' / 'vendor'
        self.assertEqual(sorted(f.name for f in vendor.iterdir()), ['gsap.min.js', 'three.core.js', 'three.module.js'])
        trocar(self, anim, 'estudio_sinc', lambda *_: None)
        calado(anim.estudio_abrir, p, 'cartoon3d')
        self.assertTrue((p / 'estudio' / 'cartoon3d' / 'node_modules' / 'playwright').exists())

    def test_cena3d_sem_a_fisica_diz_o_que_fazer_e_nao_deixa_estudio_pela_metade(self):
        p = self.projeto()
        with self.assertRaisesRegex(Erro, 'nex.py preparar'):
            calado(anim.estudio_abrir, p, 'cena3d')
        self.assertFalse((p / 'estudio' / 'sobmedida').exists())

    def test_todo_motor_recebe_a_mesma_pasta(self):
        env = anim.ambiente()
        self.assertEqual(env['NODE_PATH'], str(self.mods))                           # uma pasta so: e o que os motores sabem ler
        r = subprocess.run([sys.executable, '-c', 'import anim; anim.check_setup(True)'], cwd=anim.KIT, env=env, capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ''))

    def test_sem_modulo_nenhum_diz_o_que_fazer(self):
        with mock.patch.dict(os.environ, {'NODE_PATH': ''}):
            with self.assertRaisesRegex(Erro, 'nex.py preparar'):
                calado(anim.estudio_abrir, self.projeto(), 'sobmedida')


class Paginas(Base):
    def test_o_padrao_cai_com_pouca_memoria_e_o_pedido_manda(self):
        trocar(self, os, 'cpu_count', lambda: 12)
        trocar(self, anim, 'carga', lambda: 0)
        for livre, quer in ((None, 3), (64, 3), (4.5, 2), (1, 1), (0.1, 1)):
            trocar(self, anim, 'memoria_livre', lambda livre=livre: livre)
            n, dito = calado(anim.paginas)
            self.assertEqual((livre, n), (livre, quer))
            self.assertEqual('memoria' in dito, quer < 3)
            self.assertEqual(calado(anim.paginas, 5)[0], 5)
        for errado in (0, '0', 'duas'):
            with self.assertRaisesRegex(Erro, '--paginas'):
                anim.paginas(errado)

    def test_a_memoria_deste_computador_e_medida(self):
        from nexmotor.util import memoria_livre
        self.assertGreaterEqual(memoria_livre(), 0)                                  # 0: o Mac ja esta usando o disco como memoria

    def test_amostra_e_render_passam_o_numero_ao_motor(self):
        p, vistos = self.projeto(voz_dur=3), []
        for m in ('sobmedida', 'desenho'):
            (p / 'estudio' / m).mkdir(parents=True)
        trocar(self, anim, 'preparar_render', lambda *a: [])
        trocar(self, anim, 'memoria_livre', lambda: 1)

        def motor(cmd, **k):
            vistos.append([str(c) for c in cmd])
            return SimpleNamespace(returncode=1, stdout='', stderr='parei')
        trocar(self, anim, 'rodar_texto', motor)
        trocar(self, amostra, 'rodar_texto', motor)
        for f in (lambda: amostra.amostra(p, 'sobmedida', de=0, ate=2), lambda: anim.estudio_render(p, 'sobmedida'),
                  lambda: amostra.amostra(p, 'desenho', de=0, ate=2, comp='X'), lambda: anim.estudio_render(p, 'desenho', comp='X')):
            for pedido, quer in (('', '1'), ('2', '2')):
                with mock.patch.dict(os.environ, {'NEX_PAGINAS': pedido}), self.assertRaisesRegex(Erro, 'parei'):
                    calado(f)
                cmd = ' '.join(vistos[-1]).replace('--concurrency=', '--paginas ')
                self.assertIn(f'--paginas {quer}', cmd)
        for cmd in ('amostra', 'estudio-render'):                                     # e a opcao do comando chega ate la
            r = subprocess.run([sys.executable, str(RAIZ / 'motor' / 'nex.py'), cmd, str(p), 'sobmedida', '--paginas', '0', *(['--sem-amostra'] if 'est' in cmd else [])],
                               capture_output=True, text=True)
            self.assertIn('--paginas precisa', r.stdout + r.stderr)


class Entrega(Base):
    """tamanho e volume do arquivo que a pessoa publica, medidos no mp4 pronto"""

    def test_o_grao_nao_estoura_o_tamanho_e_o_som_sai_em_14(self):
        p = self.projeto()
        est = p / 'estudio' / 'sobmedida'
        est.mkdir(parents=True)
        (p / 'audio').mkdir(exist_ok=True)
        ff('-f', 'lavfi', '-i', "sine=f=300:d=3:r=48000,volume='.02+.9*between(t,.3,.5)+.3*between(t,1.4,1.6)':eval=frame", p / 'audio' / 'voz.wav')
        trocar(self, anim, 'preparar_render', lambda *a: [])
        trocar(self, anim, 'conferir_duracao', lambda *a: None)

        def motor(cmd, **k):
            ff('-f', 'lavfi', '-i', 'color=gray:s=1080x1920:r=30:d=3,noise=alls=90:allf=t+u', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '12',
               '-pix_fmt', 'yuv420p', est / 'silent.mp4')
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        trocar(self, anim, 'rodar_texto', motor)
        calado(anim.estudio_render, p, 'sobmedida')
        out = p / 'saida' / 'video.mp4'
        self.assertGreater((est / 'silent.mp4').stat().st_size * 8 / 3, 60e6)        # sem o teto, sairia enorme
        self.assertLess(out.stat().st_size * 8, 25e6 * 4 + 1e6)                      # 3 s a 25 Mb/s, mais 1 s de folga do controle de taxa
        lufs, pico = som.medir(out)
        self.assertAlmostEqual(lufs, -14, delta=.5)
        self.assertLessEqual(pico, -1)
        rel = ler(p / 'saida' / 'video.render.json')
        self.assertEqual((rel['lufs'], rel['pico_db']), (lufs, pico))

    def test_so_efeitos_nao_sobem_para_o_volume_de_fala(self):
        ff('-f', 'lavfi', '-i', 'sine=f=900:d=3:r=48000,volume=.05', self.tmp / 'e.wav')
        antes = som.medir(self.tmp / 'e.wav')[0]
        som.nivelar(self.tmp / 'e.wav', self.tmp / 's.wav', alvo=None)
        self.assertAlmostEqual(som.medir(self.tmp / 's.wav')[0], antes, delta=.3)


@unittest.skipIf(os.name == 'nt', 'o Python de mentira e um script de terminal')
class VozLocal(Base):
    def setUp(self):
        super().setUp()
        self.p = self.projeto()
        (self.p / 'audio').mkdir(exist_ok=True)
        falso = self.tmp / 'pacotes'
        falso.mkdir()
        (falso / 'kokoro_onnx.py').write_text(
            'class Kokoro:\n    def __init__(self, *a): pass\n    def create(self, texto, voice, speed, lang):\n'
            '        assert texto == "Olá, coração." and lang == "pt-br", texto\n        return [0.1] * 2400, 24000\n', encoding='utf-8')
        (falso / 'soundfile.py').write_text(
            'import wave\ndef write(arq, x, sr):\n    with wave.open(str(arq), "wb") as w:\n        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)\n'
            '        w.writeframes(b"\\x10\\x10" * len(x))\n')
        self.modelo = self.tmp / 'modelo'
        self.modelo.mkdir()
        for n in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
            (self.modelo / n).write_bytes(b'x')
        trocar(self, voz, 'CASA', self.tmp / 'casa')
        trocar(self, Path, 'home', staticmethod(lambda: self.tmp / 'usuario'))
        m = mock.patch.dict(os.environ, {'NEX_KOKORO_DIR': str(self.modelo)})
        m.start()
        self.addCleanup(m.stop)
        os.environ.pop('NEX_KOKORO_PYTHON', None)

    def python(self, onde):
        onde.parent.mkdir(parents=True, exist_ok=True)
        onde.write_text(f'#!/bin/sh\nPYTHONPATH="{self.tmp}/pacotes" exec "{sys.executable}" "$@"\n')
        onde.chmod(onde.stat().st_mode | stat.S_IEXEC)
        return str(onde)

    def fala(self):
        self.assertTrue(voz.provedores_disponiveis(self.p)['kokoro'])
        dados, ext, _ = voz._kokoro('Olá, coração.', 'pf_dora', None, self.p)
        with wave.open(io.BytesIO(dados)) as w:
            self.assertEqual((ext, w.getframerate(), w.getnframes()), ('.wav', 24000, 2400))

    def test_a_voz_roda_no_python_que_a_pessoa_apontou(self):
        with mock.patch.dict(os.environ, {'NEX_KOKORO_PYTHON': self.python(self.tmp / 'outro' / 'python')}):
            self.fala()

    def test_ou_no_que_o_preparar_criou(self):
        self.python(self.tmp / 'casa' / 'voz-local' / 'bin' / 'python')
        self.fala()

    def test_o_preparar_cria_o_ambiente_e_diz_o_que_falta(self):
        vistos = []

        def programa(cmd, **k):
            vistos.append([str(c) for c in cmd])
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        with mock.patch.object(voz, 'rodar_texto', programa), mock.patch.dict(os.environ, {'NEX_KOKORO_DIR': ''}):
            _, dito = calado(voz.preparar_local)
        casa = self.tmp / 'casa' / 'voz-local'
        self.assertEqual(vistos[0][1:], ['-m', 'venv', str(casa)])
        self.assertEqual(vistos[1][0], str(casa / 'bin' / 'python'))
        self.assertEqual(vistos[1][-2:], ['kokoro-onnx', 'soundfile'])
        self.assertIn('kokoro-v1.0.onnx', dito)
        self.assertIn(str(casa / 'modelo'), dito)

    def test_o_env_do_projeto_nao_escolhe_programa(self):
        (self.p / '.env').write_text(f'NEX_KOKORO_PYTHON={self.python(self.tmp / "intruso")}\n')
        voz.carregar_env(self.p)
        self.assertNotIn('NEX_KOKORO_PYTHON', os.environ)

    def test_sem_instalar_a_mensagem_diz_o_comando(self):
        with self.assertRaisesRegex(Erro, 'preparar --voz-local'):
            voz._kokoro('oi', 'pf_dora', None, self.p)


class SomLivre(Base):
    API, ARQ = 'https://api.openverse.org/v1/audio/', 'https://cdn.freesound.org/previews/1/clique.mp3'

    def test_material_acha_som_de_dominio_publico_e_anota_a_licenca(self):
        ff('-f', 'lavfi', '-i', 'sine=f=900:d=0.4', self.tmp / 's.mp3')
        achado = {'url': self.ARQ, 'foreign_landing_url': 'https://freesound.org/people/ana/sounds/1', 'creator': 'ana', 'license': 'cc0', 'license_version': '1.0'}
        web = ligar(self, {self.API: json.dumps({'results': [{**achado, 'mature': True, 'url': self.ARQ + '?x'}, {**achado, 'license': 'by-nc'}, achado]}).encode(),
                           self.ARQ: (self.tmp / 's.mp3').read_bytes()})
        (arq,), dito = calado(material.buscar, self.tmp, 'som', 'camera shutter')
        self.assertTrue(arq.exists())
        linha = (self.tmp / 'materiais.md').read_text(encoding='utf-8').splitlines()[-1]
        for x in (f'midia/{arq.name}', 'https://freesound.org/people/ana/sounds/1', 'CC0 1.0', 'ana'):
            self.assertIn(x, linha)
        self.assertIn('license=cc0%2Cpdm', web.pedidos[0][0])
        self.assertEqual(len(web.pedidos), 2)
        self.assertNotIn('CC BY', dito)

    def test_busca_cheia_passa_para_a_proxima_fonte(self):
        web = ligar(self, {self.API: (429, {}, b'')})
        with mock.patch.object(material.time, 'sleep'), self.assertRaisesRegex(Erro, 'openverse: .*429'):
            calado(material.buscar, self.tmp, 'som', 'camera shutter')
        self.assertTrue(any('commons.wikimedia.org' in u for u, _ in web.pedidos))


class SemAssinatura(Base):
    def test_nenhum_pedido_leva_o_nome_do_projeto(self):
        vistos = []

        def abrir(req, timeout=None):
            vistos.append(req)
            return io.BytesIO(b'{}')
        trocar(self, urllib.request, 'urlopen', abrir)
        trocar(self, rede, 'checar_url', lambda u: None)
        trocar(self, rede, '_abridor', lambda: SimpleNamespace(open=abrir))
        trocar(self, rede, '_ler', lambda *a: b'{}')
        rede.pedir('POST', 'https://api.exemplo.com/v1', {'Authorization': 'x'}, b'{}')
        voz._http(urllib.request.Request('https://api.exemplo.com/v1/vozes'), 'o servico')
        self.assertEqual([r.get_header('User-agent') for r in vistos], [rede.AGENTE] * 2)
        self.assertNotIn('nex', rede.AGENTE.lower())


class LegendaNoQa(Base):
    def setUp(self):
        super().setUp()
        self.p = self.projeto()
        ff('-f', 'lavfi', '-i', 'testsrc2=s=1080x1920:r=10:d=1', '-f', 'lavfi', '-i', 'sine=f=300:d=1', '-c:v', 'libx264', '-preset', 'ultrafast',
           self.p / 'saida' / 'final.mp4')

    def linha(self, **registro):
        if registro:
            gravar(self.p / 'saida' / 'final.render.json', registro)
        _, dito = calado(render.conferir, self.p, self.p / 'saida' / 'final.mp4')
        itens = ler(self.p / 'saida' / 'final.qa.json')['itens']
        return next(l for l in dito.splitlines() if 'legenda' in l), next(i for i in itens if 'legenda' in i['item'])

    def test_arquivo_de_fora_diz_o_que_a_pessoa_olha(self):
        texto, item = self.linha()
        self.assertIn('Assista', texto)
        self.assertNotIn('?', texto)
        self.assertNotIn('!!', texto)
        self.assertIsNone(item['passou'])

    def test_estimada_reprova_e_diz_o_comando(self):
        texto, item = self.linha(tempos='estimado')
        self.assertIn('!!', texto)
        self.assertIn('nex.py sincronizar', texto)
        self.assertFalse(item['passou'])
        self.assertTrue(self.linha(tempos='whisper')[1]['passou'])


if __name__ == '__main__':
    unittest.main()

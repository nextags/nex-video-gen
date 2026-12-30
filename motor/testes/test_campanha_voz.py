"""Voz da campanha: nada e cobrado duas vezes e a gravacao anterior so sai quando a nova esta completa."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
import wave
from pathlib import Path
from unittest import mock

from test_campanha import ff, json_, video
from nexmotor import aprovacao, projeto, voz
from nexmotor.util import Erro


class Ouvir(unittest.TestCase):
    def test_whisper_recebe_o_audio_lido_pelo_ffmpeg(self):
        visto = []

        class Modelo:
            def __init__(self, *a, **k):
                pass

            def transcribe(self, audio, **k):
                visto.append(audio)
                return [], None
        import numpy  # noqa: F401  (fora do patch.dict, que desfaz o que se importa dentro dele)
        with tempfile.TemporaryDirectory() as t:
            video(Path(t) / 'a.mp4', 1.0, tam='180x320')
            with mock.patch.dict(sys.modules, faster_whisper=types.SimpleNamespace(WhisperModel=Modelo)):
                voz.ouvir_whisper(Path(t) / 'a.mp4')
        self.assertNotIsInstance(visto[0], str)
        self.assertEqual(visto[0].dtype.name, 'float32')
        self.assertAlmostEqual(len(visto[0]) / 16000, 1.0, delta=0.1)


def wav_bytes(segundos):
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes(bytes(int(segundos * 48000) * 2))
    return b.getvalue()


class RedeFalsa(unittest.TestCase):
    """a rede e trocada por um falso: `respostas` diz o que acontece em cada envio"""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)
        json_(self.p / 'roteiro.json', {'blocos': [{'parte': p, 'fala': f, 'quem': q} for p, f, q in (
            ('hook', 'oi', 'a'), ('body', 'tudo bem', 'a'), ('body', 'sim', 'b'))]})
        self.enviados, self.respostas, self.segundos, self.vozes = [], [], 0.5, []
        self.env = mock.patch.dict(os.environ, OPENAI_API_KEY='sk-falsa')
        self.env.start()
        self.addCleanup(self.env.stop)

    def urlopen(self, req, timeout=None):
        self.enviados.append(json.loads(req.data)['input'])
        self.vozes.append(json.loads(req.data)['voice'])
        r = self.respostas.pop(0) if self.respostas else 'ok'
        if r == 'sem resposta':
            raise TimeoutError('timed out')
        if r == 'recusa':
            raise urllib.error.HTTPError(req.full_url, 402, 'x', {}, io.BytesIO(b''))
        if r == 'sem rede':
            raise urllib.error.URLError(ConnectionRefusedError())
        return contextlib.closing(io.BytesIO(wav_bytes(self.segundos)))

    def aprovar(self):
        """o sim da pessoa para o texto que esta la"""
        est = projeto.ler(self.p / 'estado.json', padrao={})
        est.setdefault('aprovado', {})['falas'] = aprovacao.falas(self.p)
        est['aprovado']['roteiro'] = aprovacao.sha_roteiro(self.p)
        json_(self.p / 'estado.json', est)

    def gerar(self, **k):
        """os dois passos: ver o preco e, com o codigo dele, pagar"""
        self.aprovar()
        with mock.patch('urllib.request.urlopen', self.urlopen), contextlib.redirect_stdout(io.StringIO()):
            antes = len(self.enviados)
            r = voz.gerar(self.p, 'openai', **k)
            self.assertEqual(len(self.enviados), antes)                 # sem codigo nada sai
            return voz.gerar(self.p, 'openai', pagar=r['codigo'], **k) if 'codigo' in r else r


class Voz(RedeFalsa):
    def test_queda_no_body_nao_cobra_o_hook_de_novo_nem_reenvia(self):
        self.respostas = ['ok', 'sem resposta']
        with self.assertRaises(Erro):
            self.gerar()
        with self.assertRaisesRegex(Erro, '--reenviar'):
            self.gerar()
        with self.assertRaisesRegex(Erro, '--reenviar'):
            self.gerar(so=['body'])
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim'])
        self.gerar(reenviar=True)
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim', 'tudo bem sim'])
        self.gerar()
        self.assertEqual(len(self.enviados), 3)

    def test_recusa_ou_sem_conexao_pode_rodar_de_novo(self):
        for falha in ('recusa', 'sem rede'):
            with self.subTest(falha):
                for nome in ('audio', 'pagos'):
                    shutil.rmtree(self.p / nome, ignore_errors=True)
                self.enviados, self.respostas = [], [falha]
                with self.assertRaises(Erro):
                    self.gerar()
                self.gerar()
                self.assertEqual(self.enviados, ['oi', 'oi', 'tudo bem sim'])

    def test_dialogo_nao_repete_o_trecho_ja_pago(self):
        vozes = {'a': 'x', 'b': 'y'}
        self.respostas = ['ok', 'ok', 'sem resposta']
        with self.assertRaises(Erro):
            self.gerar(vozes=vozes)
        with self.assertRaisesRegex(Erro, '--reenviar'):
            self.gerar(vozes=vozes)
        self.gerar(vozes=vozes, reenviar=True)
        self.assertEqual(self.enviados, ['oi', 'tudo bem', 'sim', 'sim'])

    def test_repetir_so_o_hook_depois_de_falha_ao_juntar_nao_paga_de_novo(self):         # bloqueio 1
        for _ in range(2):
            with self.assertRaisesRegex(Erro, 'falta o audio da parte "body"'):
                self.gerar(so=['hook'])
        self.assertEqual(self.enviados, ['oi'])

    def test_outra_tomada_so_com_pedido_explicito_e_a_anterior_fica(self):               # bloqueio 1
        self.gerar()
        antes = (self.p / 'audio/hook.wav').read_bytes()
        self.gerar(reenviar=True)                                      # sem dizer a parte nao refaz o que esta pronto
        self.assertEqual(len(self.enviados), 2)
        self.respostas = ['recusa']
        with self.assertRaises(Erro):
            self.gerar(so=['hook'], reenviar=True)
        self.gerar()                                                   # a tomada recusada nao vira cobranca escondida
        self.assertEqual(self.enviados[2:], ['oi'])
        self.segundos = 0.7
        self.gerar(so=['hook'], reenviar=True)
        self.assertEqual(self.enviados[2:], ['oi', 'oi'])
        self.assertNotEqual((self.p / 'audio/hook.wav').read_bytes(), antes)
        self.assertIn(antes, [f.read_bytes() for f in (self.p / 'audio').glob('hook-*.wav')])

    def test_voltar_ao_texto_ja_pago_nao_paga(self):
        rot = json.loads((self.p / 'roteiro.json').read_text())
        for fala in ('oi', 'opa', 'oi'):
            rot['blocos'][0]['fala'] = fala
            json_(self.p / 'roteiro.json', rot)
            self.gerar()
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim', 'opa'])

    def test_duas_execucoes_ao_mesmo_tempo_enviam_uma_vez(self):                         # bloqueio 2
        self.respostas = ['sem resposta']
        with self.assertRaises(Erro):                                  # as duas retomam o mesmo envio perdido
            self.gerar()
        self.enviados.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            codigo = voz.gerar(self.p, 'openai', reenviar=True)['codigo']
        chegou, solta, erros = threading.Event(), threading.Event(), []

        def lento(req, timeout=None):
            chegou.set()
            solta.wait(10)
            return self.urlopen(req)

        def um():
            try:
                voz.gerar(self.p, 'openai', reenviar=True, pagar=codigo)
            except Erro as e:
                erros.append(str(e))
        with mock.patch('urllib.request.urlopen', lento), contextlib.redirect_stdout(io.StringIO()):
            a, b = threading.Thread(target=um), threading.Thread(target=um)
            a.start()
            chegou.wait(10)
            b.start()
            b.join(1)
            solta.set()
            a.join()
            b.join()
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim'])
        self.assertEqual(len(erros), 1)
        self.assertIn('esta rodando', erros[0])

    def test_dialogo_incompleto_nao_apaga_a_gravacao_anterior(self):                     # bloqueio 3
        self.gerar()
        antes = (self.p / 'audio/body.wav').read_bytes()
        self.respostas = ['ok', 'sem resposta']
        with self.assertRaises(Erro):
            self.gerar(so=['body'], vozes={'a': 'x', 'b': 'y'})
        self.assertEqual((self.p / 'audio/body.wav').read_bytes(), antes)
        self.gerar(so=['body'], vozes={'a': 'x', 'b': 'y'}, reenviar=True)
        self.assertGreater(len((self.p / 'audio/body.wav').read_bytes()), len(antes))

    def falar(self, hook, pasta=None):
        rot = json.loads(((pasta or self.p) / 'roteiro.json').read_text())
        rot['blocos'][0]['fala'] = hook
        json_((pasta or self.p) / 'roteiro.json', rot)

    def variar(self, eixo='hook'):
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            nova = projeto.variacao(self.p, eixo)
        self.addCleanup(shutil.rmtree, nova)
        self.p, self.tela = nova, saida.getvalue()

    def test_variacao_sem_dizer_a_voz_paga_so_a_parte_nova_na_voz_do_original(self):     # revisao 5, item 1
        json_(self.p / 'brief.json', {})
        original = self.p
        for voz_id in ('alloy', 'nova'):
            with self.subTest(voz_id):
                self.p = original
                self.gerar(voz_id=voz_id)
                self.variar()
                self.enviados.clear(); self.vozes.clear()
                self.falar(f'opa {voz_id}')
                self.gerar()                                           # sem --voz e ate sem --so
                self.assertEqual((self.enviados, self.vozes), ([f'opa {voz_id}'], [voz_id]))
                self.falar('oi')
                self.gerar(so=['hook'])                                # a fala do original ja foi paga la
                self.assertEqual(len(self.enviados), 1)

    def test_projeto_antigo_sem_voz_anotada_nao_paga_de_novo(self):
        self.gerar()
        reg = json.loads((self.p / 'audio/partes.json').read_text())
        for parte in reg['partes'].values():                           # como a versao 3.0 gravava
            parte['voz'] = None
            del parte['tomadas']
        json_(self.p / 'audio/partes.json', reg)
        shutil.rmtree(self.p / 'pagos')
        self.gerar()
        self.assertEqual(len(self.enviados), 2)
        self.gerar(voz_id='nova')                                      # outra voz, dita agora: ai sim
        self.assertEqual(self.vozes[2:], ['nova', 'nova'])

    def test_troca_recusada_nao_apaga_o_que_ja_foi_pago(self):                           # revisao 5, item 2
        self.gerar()
        for falha in ('recusa', 'sem rede', 'sem resposta'):
            with self.subTest(falha):
                self.falar('oi')
                self.gerar()
                self.enviados.clear()
                self.respostas = [falha]
                with self.assertRaises(Erro):
                    self.gerar(so=['hook'], reenviar=True)
                self.falar(f'outra {falha}')
                self.gerar()
                self.falar('oi')
                self.gerar()                                           # voltou para a fala paga
                self.assertEqual(self.enviados, ['oi', f'outra {falha}'])

    def test_outra_tomada_de_dialogo_que_parou_no_meio_continua_de_onde_estava(self):
        vozes = {'a': 'x', 'b': 'y'}
        self.gerar(vozes=vozes)
        self.enviados.clear()
        self.respostas = ['ok', 'recusa']
        with self.assertRaises(Erro):
            self.gerar(so=['body'], reenviar=True)                     # as vozes do dialogo sao as do projeto
        self.gerar()                                                   # sem pedir, nada sai
        self.gerar(so=['body'], reenviar=True)
        self.assertEqual((self.enviados, self.vozes[-3:]), (['tudo bem', 'sim', 'sim'], ['x', 'y', 'y']))

    def test_apagar_o_audio_nao_faz_pagar_de_novo(self):
        self.gerar()
        shutil.rmtree(self.p / 'audio')
        self.gerar()
        self.assertEqual(len(self.enviados), 2)

    def test_resposta_guardada_que_nao_abre_nao_reenvia_sozinha(self):
        self.gerar()
        for f in (self.p / 'pagos').glob('*.resposta.json'):
            f.write_text('{')
        (self.p / 'audio/hook.wav').unlink()
        with self.assertRaisesRegex(Erro, '--reenviar'):
            self.gerar()
        self.assertEqual(len(self.enviados), 2)

    def test_gravacao_inteira_do_original_e_separada_na_variacao(self):                  # revisao 5, item 10
        json_(self.p / 'brief.json', {})
        partes = {'oi': (0.1, 0.5), 'tudo': (0.9, 1.1), 'bem': (1.1, 1.4), 'sim': (1.5, 1.8)}
        fala = '+'.join(f'between(t,{a},{b})' for a, b in partes.values())
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', f"sine=d=2:r=48000,volume='0.5*({fala})':eval=frame", self.p / 'fala.wav')
        json_(self.p / 'palavras.json', [{'p': w, 'i': a, 'f': b} for w, (a, b) in partes.items()])
        with contextlib.redirect_stdout(io.StringIO()):
            voz.importar(self.p, self.p / 'fala.wav')
            voz.sincronizar(self.p, palavras=self.p / 'palavras.json')
        original = self.p
        self.variar()
        self.assertIn('foi separada', self.tela)
        self.falar('opa')
        (self.p / 'hook-novo.wav').write_bytes(wav_bytes(0.7))
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(voz, 'ouvir_whisper', lambda f: [{'p': 'opa', 'i': 0.1, 'f': 0.6}]):
            voz.importar(self.p, self.p / 'hook-novo.wav', 'hook')
            self.assertEqual(voz.sincronizar(self.p), 'whisper')       # so a parte nova precisa ser ouvida
        blocos = json.loads((self.p / 'tempos.json').read_text())['blocos']
        self.assertAlmostEqual(blocos[1]['inicio'], 0.7 + 0.18 + 0.11, delta=0.03)      # a pausa de antes: 0,4 s, metade para cada lado
        self.assertAlmostEqual(blocos[2]['fim'] - blocos[1]['inicio'], 0.9, delta=0.02)
        self.p = original                                              # sem os tempos de verdade: avisa em vez de prometer
        (self.p / 'tempos.json').unlink()
        self.variar()
        self.assertIn('Importe um arquivo para cada parte', self.tela)


if __name__ == '__main__':
    unittest.main()

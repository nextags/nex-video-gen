"""Geracao paga: um teste por bloqueio da terceira revisao (o numero e o de la). Tudo contra o servidor falso."""
import base64
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse as u
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nexmotor import arquivos, gerar, manual, rede  # noqa: E402
from nexmotor.util import Erro  # noqa: E402
from servidor_falso import Falso, abrir, png  # noqa: E402

SEGREDOS = {'OPENROUTER_API_KEY': 'sk-or-SEGREDO-111', 'FAL_KEY': 'fal-SEGREDO-222', 'HF_API_KEY_ID': 'hfid-SEGREDO-333',
            'HF_API_KEY_SECRET': 'hfsec-SEGREDO-444', 'GEMINI_API_KEY': 'gm-SEGREDO-555'}
CENA = {'id': 'cena', 'tipo': 'video', 'provedor': 'openrouter', 'modelo': 'x/video', 'prompt': 'pessoa abre a caixa', 'duracao': 4,
        'proporcao': '9:16'}
FOTO = {'id': 'foto', 'tipo': 'imagem', 'provedor': 'openrouter', 'modelo': 'x/img', 'prompt': 'caneca'}
FONTE = {'preco_usd': 0.9, 'fonte_preco': 'https://ai.google.dev/pricing'}
CENAS = {'openrouter': CENA, 'fal': dict(CENA, provedor='fal', modelo='fal-ai/x/video'), 'higgsfield': dict(CENA, provedor='higgsfield'),
         'google': dict(CENA, provedor='google', modelo='x-video', **FONTE)}


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'precisa de ffmpeg')
class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = abrir()
        threading.Thread(target=cls.srv.serve_forever, kwargs={'poll_interval': 0.02}, daemon=True).start()
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=90x160:r=10:d=4', '-f', 'lavfi', '-i', 'sine=d=4',
                            '-shortest', '-pix_fmt', 'yuv420p', f'{t}/v.mp4'], check=True)
            cls.video = Path(t, 'v.mp4').read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        self.falso = self.srv.falso = Falso(self.video)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p, self.saida = Path(tmp.name), ''
        (self.p / 'brief.json').write_text('{}')
        self.env = {f'NEX_GERAR_BASE_{n.upper()}': self.srv.base for n in gerar.ADAPTADORES}
        self.env.update(SEGREDOS, NEX_GERAR_ESPERA='0.01', NEX_GERAR_LIMITE='5', NEX_GERAR_HTTP_TIMEOUT='5', GOOGLE_API_KEY='')
        for m in (mock.patch.dict(os.environ, self.env), mock.patch.object(rede, 'PERMITIR_LOCAL', True)):
            m.start()
            self.addCleanup(m.stop)

    def plano(self, *itens):
        (self.p / 'plano-geracao.json').write_text(json.dumps({'itens': itens}))

    def faz(self, fn, *a, **k):
        """roda um comando guardando a saida; nenhum alem de `pagar` pode cobrar"""
        buf, antes = io.StringIO(), len(self.falso.posts)
        try:
            with contextlib.redirect_stdout(buf):
                return fn(self.p, *a, **k)
        finally:
            self.saida += buf.getvalue()
            if fn is not gerar.pagar:
                self.assertEqual(len(self.falso.posts), antes, f'{fn.__name__} gastou')

    def recusa(self, fn, *a, texto='', **k):
        """o comando para com um Erro e nada e cobrado"""
        antes = len(self.falso.posts)
        with self.assertRaisesRegex(Erro, texto) as e:
            self.faz(fn, *a, **k)
        self.assertEqual(len(self.falso.posts), antes)
        return str(e.exception)

    def codigos(self, *quais, **k):
        return list(self.faz(gerar.ver, quais, **k).values())

    def paga(self, *itens, **k):
        if itens:
            self.plano(*itens)
        self.faz(gerar.pagar, self.codigos(**k))

    def pedidos(self):
        return gerar.pedidos_de(self.p)

    def estados(self):
        return [p.estado for p in self.pedidos()]


class Bloqueios(Base):
    def test_01_o_que_era_gratis_nao_vira_pago(self):
        (self.p / 'foto.png').write_bytes(png(1))
        self.plano(dict(CENA, anexos=[{'arquivo': 'foto.png', 'papel': 'inicial'}]))
        velho = self.codigos()
        self.faz(gerar.pagar, velho)
        self.faz(gerar.buscar)
        (self.p / 'foto.png').write_bytes(png(2))                 # troca a foto usada pelo video ja pago
        self.assertEqual(self.faz(gerar.buscar), [])
        self.recusa(gerar.pagar, velho, texto='nao vale')
        self.assertEqual(len(self.falso.posts), 1)

    def test_02_preco_que_sobe_derruba_o_codigo_e_nada_sai(self):
        self.plano(dict(CENA, id='a'), dict(CENA, id='b', prompt='outra'))
        codigos = self.codigos()
        self.assertIn('| **soma** | **US$ 0.800** |', self.saida)
        self.falso.modelo['pricing_skus']['duration_seconds_with_audio'] = '0.175'
        self.recusa(gerar.pagar, codigos, texto='nao vale')
        self.falso.modelo['pricing_skus'] = {'video_tokens': '0.1'}      # ficou sem preco
        self.recusa(gerar.pagar, codigos, texto='nao consegui calcular')
        self.assertEqual(self.pedidos(), [])

    def test_03_duvida_trava_todo_pagamento(self):
        self.falso.modo = 'cai'
        self.paga(dict(CENA, id='a'), dict(CENA, id='b', prompt='outra'))
        self.assertEqual((len(self.falso.posts), self.estados()), (1, ['sem resposta']))      # nem o segundo do mesmo comando
        self.falso.modo = 'ok'
        self.recusa(gerar.pagar, self.codigos('b'), texto='sem desfecho')
        self.faz(gerar.buscar)
        self.recusa(gerar.pagar, self.codigos('b'), texto='sem desfecho')
        self.recusa(gerar.encerrar, '0001', ' ', texto='motivo')
        self.faz(gerar.encerrar, '1', 'nao consta no painel')
        self.faz(gerar.pagar, self.codigos('b'))
        self.assertEqual(self.estados(), ['encerrado', 'enviado'])

    def test_04_igual_ja_pago_em_qualquer_pasta_pede_outra(self):
        self.falso.modo = 'cai'
        self.paga(dict(CENA, id='rascunho'))
        self.faz(gerar.encerrar, '0001', 'desisti')
        self.falso.modo = 'ok'
        self.plano(dict(CENA, id='final'))
        self.assertEqual(self.codigos(), [])
        self.assertIn('0001-rascunho: encerrado', self.saida)
        outra = self.codigos('final', outra=True)
        self.faz(gerar.pagar, outra)
        self.faz(gerar.buscar)
        self.recusa(gerar.pagar, outra, texto='ja foi feito')            # cada codigo vale um envio
        self.assertEqual(len(self.falso.posts), 2)

    def test_05_preco_pela_configuracao_efetiva(self):
        def total(item, **modelo):
            self.falso.modelo.update(modelo)
            self.plano(item)
            self.codigos()
            return self.saida.rpartition('preco maximo: US$ ')[2].split()[0]
        skus = {'duration_seconds': '0.40', 'duration_seconds_4k': '0.60'}
        self.assertEqual(total(CENA, default_resolution='4K', pricing_skus=skus), '2.400')
        self.assertEqual(total(dict(CENA, resolucao='720p')), '1.600')
        self.assertEqual(total(CENA, default_resolution=None), '2.400')                     # o modelo nao diz: o maior
        self.assertEqual(total(CENA, default_resolution='720p'), '1.600')
        for ordem in (1, -1):
            skus = dict([('cents_per_second', '10'), ('duration_seconds_with_audio', '0.30')][::ordem])
            self.assertEqual(total(dict(CENA, som=True), pricing_skus=skus), '1.200')
            self.assertEqual(total(dict(CENA, som=False)), '0.400')
        (self.p / 'f.png').write_bytes(png())
        com_foto = dict(CENA, anexos=[{'arquivo': 'f.png', 'papel': 'inicial'}])
        skus = {'duration_seconds': '0.10', 'cents_per_image_input': '5', 'minimum_cents_per_generation': '30'}
        self.assertEqual(total(com_foto, pricing_skus=skus), '0.450')
        self.assertEqual(total(com_foto, pricing_skus=dict(skus, minimum_cents_per_generation='100')), '1.000')
        self.falso.precos_imagem = [{'billable': 'output_image', 'unit': 'image', 'cost_usd': c, 'variant': v}
                                    for c, v in ((0.04, '1k'), (0.09, 'high_4k'), (0.05, '1024x1024'))]
        self.assertEqual(total(FOTO), '0.090')
        self.assertEqual(total(dict(FOTO, resolucao='1K')), '0.050')

    def test_06_conta_com_chave_do_fornecedor_vale_a_estimativa(self):
        self.falso.uso = self.falso.uso_imagem = {'cost': 0, 'is_byok': True}
        self.paga(CENA, FOTO)
        self.faz(gerar.buscar)
        self.assertEqual([p.custo for p in self.pedidos()], [Decimal('0.4'), Decimal('0.05')])
        self.falso.uso = {'cost': 0.02, 'is_byok': True}
        self.paga(dict(CENA, prompt='outra'))
        self.faz(gerar.buscar)
        self.assertEqual(self.pedidos()[-1].custo, Decimal('0.4'))

    def test_07_so_parametro_conhecido(self):
        for item, ruins in ((FOTO, ({'stream': True}, {'output_format': 'gif'}, {'frame_count': 8}, {'n': 4}, {'seed': '1'}, {'seed': True},
                                    {'response_format': 'url'}, {'provider': {}})),
                            (CENAS['higgsfield'], ({'draft': True}, {'duration': 9}, {'image_url': 'https://x'}, {'num_videos': 2})),
                            (CENAS['google'], ({'seed': 1}, {'response_format': {}}))):
            for ruim in ruins:
                with self.subTest(ruim):
                    self.plano(dict(item, parametros=ruim))
                    self.recusa(gerar.ver, texto='parametros')
        self.paga(dict(FOTO, parametros={'seed': 7, 'output_format': 'webp'}))
        self.assertEqual(self.falso.posts[0][1]['seed'], 7)

    def test_08_um_preco_so_e_o_maior_vale(self):
        for velho in ({'preco_usd_s': 0.2}, {'rascunho': {'modelo': 'y'}}, {'depende': ['foto']}):
            self.plano(dict(CENA, **velho))
            self.recusa(gerar.ver, texto='campo desconhecido')
        fonte = 'https://openrouter.ai/x'
        for dito, vale in ((0.10, '0.400'), (0.80, '0.800')):
            self.plano(dict(CENA, preco_usd=dito, fonte_preco=fonte))
            self.codigos()
            self.assertIn(f'preco maximo: US$ {vale}', self.saida)
        for ruim in ({'preco_usd': 0}, {'preco_usd': -1}, {'preco_usd': ''}, {'preco_usd': True}, {'preco_usd': 9, 'fonte_preco': 'de cabeca'},
                     {'fonte_preco': 'https://ai.google.dev.exemplo.com/p'}, {'fonte_preco': 'http://ai.google.dev/p'}, {'fonte_preco': None}):
            with self.subTest(ruim):
                self.plano(dict(CENAS['google'], **ruim))
                self.assertEqual(self.codigos(), [])

    def test_09_o_anexo_e_o_arquivo_escolhido(self):
        self.paga(FOTO)
        self.faz(gerar.buscar)
        self.falso.modo = 'recusa'
        self.faz(gerar.pagar, self.codigos('foto', outra=True))
        self.assertEqual(self.estados(), ['pronto', 'recusado'])
        self.falso.modo = 'ok'
        self.plano(dict(CENA, anexos=[{'arquivo': 'geracao/0002-foto/resultado.png', 'papel': 'inicial'}]))
        self.assertEqual(self.codigos(), [])                             # a recusada nao tem arquivo, e nada toma o lugar dela
        self.assertIn('nao esta no projeto', self.saida)
        self.paga(dict(CENA, anexos=[{'arquivo': 'geracao/0001-foto/resultado.png', 'papel': 'inicial'}]))
        self.assertEqual(self.pedidos()[-1].dados['anexos'][0]['sha256'], arquivos.soma(self.pedidos()[0].resultado))

    def test_10_queda_depois_de_cada_gravacao(self):
        for item, custo in ((CENA, '0.31'), (FOTO, '0.04')):
            for n in range(1, 7):                                        # pedido, a pasta dele, registro, resposta, resultado, recibo
                for antes in (True, False):
                    with self.subTest(item=item['id'], gravacao=n, antes=antes):
                        for nome in ('geracao', 'pagos'):
                            shutil.rmtree(self.p / nome, ignore_errors=True)
                        self.falso.posts.clear()
                        self.plano(item)
                        codigos, real, feitas = self.codigos(), arquivos.assumir, []

                        def assumir(*a):
                            feitas.append(a)
                            if antes and len(feitas) == n:
                                raise KeyboardInterrupt
                            r = real(*a)
                            if len(feitas) == n:
                                raise KeyboardInterrupt
                            return r
                        with mock.patch.object(arquivos, 'assumir', assumir), self.assertRaises(KeyboardInterrupt):
                            self.faz(gerar.pagar, codigos)
                            self.faz(gerar.buscar)
                        pagos = len(self.falso.posts)
                        self.faz(gerar.buscar)
                        if self.estados() == ['sem resposta']:           # caiu antes de guardar a resposta
                            self.recusa(gerar.pagar, codigos, texto='sem desfecho')
                            if pagos and item['tipo'] == 'video':
                                self.faz(gerar.buscar, ['1'], no_painel='n1')
                            else:
                                self.faz(gerar.encerrar, '1', 'x')
                        if pagos:
                            perdida = n == 4 and antes and item is FOTO  # imagem sem resposta: nao ha o que consultar
                            self.assertEqual(self.estados(), ['encerrado' if perdida else 'pronto'], self.saida)
                            self.assertEqual(self.pedidos()[0].custo, Decimal('0.05' if perdida else custo))
                            self.recusa(gerar.pagar, codigos, texto='nao vale')
                        self.assertLessEqual(len(self.falso.posts), 1)

    def test_10b_processo_morto_de_verdade(self):
        self.plano(CENA)
        codigo = self.codigos()[0]
        script = ('import os, sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv[1])\nfrom nexmotor import arquivos, gerar, rede\n'
                  'rede.PERMITIR_LOCAL = True\nreal, n = arquivos.assumir, []\n'
                  'def assumir(*a):\n    n.append(1)\n    os._exit(9) if len(n) == int(sys.argv[4]) else None\n    return real(*a)\n'
                  'arquivos.assumir = assumir\ngerar.pagar(Path(sys.argv[2]), [sys.argv[3]])\n')
        for n, estado in ((2, []), (4, ['sem resposta'])):
            r = subprocess.run([sys.executable, '-c', script, str(Path(gerar.__file__).parents[1]), str(self.p), codigo, str(n)],
                               capture_output=True, env=dict(os.environ, **self.env))
            self.assertEqual(r.returncode, 9, r.stderr)
            self.assertEqual(self.estados(), estado)                     # a pasta pela metade nao conta, a trava se soltou
        self.assertEqual(self.faz(gerar.buscar, ['0001'], no_painel='n1'), ['0001'])
        self.assertEqual(len(self.falso.posts), 1)

    def test_11_url_vencida_consulta_e_pega_outra(self):
        url = f'{self.srv.base}/vencida.mp4'
        self.falso.troca['/vencida.mp4'] = (403, {})
        self.falso.troca['/interactions'] = (200, {'id': 'n9', 'status': 'completed', 'steps': [
            {'type': 'model_output', 'content': [{'type': 'video', 'uri': url}]}]})
        self.paga(CENAS['google'])
        self.assertEqual(self.faz(gerar.buscar), ['0001'])
        self.assertEqual(self.pedidos()[0].resultado.read_bytes(), self.video)

    def test_12_encerrar_um_numero_nao_toca_nos_outros(self):
        self.falso.modo = 'andando'
        self.paga(dict(CENA, id='a'), dict(CENA, id='b', prompt='outra'))
        self.faz(gerar.encerrar, '0001', 'cansei')
        self.assertEqual(self.estados(), ['encerrado', 'enviado'])
        self.falso.modo = 'ok'
        self.assertEqual(self.faz(gerar.buscar), ['0002'])
        self.assertEqual(self.faz(gerar.buscar, ['0001']), ['0001'])     # encerrado ainda da para buscar, se pedirem
        self.recusa(gerar.encerrar, '0001', 'x', texto='nao esta em aberto')
        self.recusa(gerar.buscar, ['0009'], texto='nao ha pedido')

    def test_13_so_midia_sai_do_projeto(self):
        (self.p / '.env').write_text('FAL_KEY=abc\n' * 50)
        shutil.copy(self.p / '.env', self.p / 'foto.png')
        (self.p / 'corte.png').write_bytes(png()[:60])
        (self.p / 'ruim.mp4').write_bytes(b'\0\0\0\x18ftypmp42' + (self.p / '.env').read_bytes())
        for nome in ('.env', 'brief.json', 'plano-geracao.json', 'foto.png', 'corte.png', 'ruim.mp4'):
            for prov in ('fal', 'openrouter', 'higgsfield', 'google'):
                with self.subTest(nome, prov=prov):
                    self.plano(dict(CENAS[prov], anexos=[{'arquivo': nome}]))
                    self.assertEqual(self.codigos(), [])
            self.recusa(manual.instrucoes, texto='de verdade')
        self.assertFalse((self.p / 'para-enviar').exists())
        self.assertFalse(any(b'RkFMX0tF' in c or b'FAL_KEY=' in c for _m, _p, _h, c in self.falso.pedidos))
        self.assertEqual(self.saida.count('So midia sai do projeto'), 24)

    def test_14_endereco_com_a_chave_dentro_nao_e_acessado(self):
        k = SEGREDOS['OPENROUTER_API_KEY']
        formas = [k, u.quote(u.quote(k.replace('-', '%2D'))), base64.b64encode(b'x' + k.encode()).decode(), k.encode().hex(),
                  u.quote(base64.b64encode(f'Bearer {k}'.encode()).decode(), safe='')]
        with mock.patch('socket.getaddrinfo', side_effect=AssertionError('procurou o endereco')):
            for f in formas:
                for url in (f'https://outro.exemplo/a.mp4?t={f}', f'https://outro.exemplo/{f}/a.mp4'):
                    with self.subTest(url), self.assertRaisesRegex(rede.Recusado, 'chave dentro'):
                        rede.pedir('GET', url)
        self.falso.troca['/arquivo/a.mp4'] = (302, {}, {'Location': f'{self.srv.base}/outro?t={k}'})
        self.paga(CENA)
        self.assertEqual(self.faz(gerar.buscar), [])                     # nem por redirecionamento
        self.assertNotIn('/outro', ' '.join(p for _m, p, _h, _c in self.falso.pedidos))
        self.assertEqual(self.estados(), ['enviado'])


if __name__ == '__main__':
    unittest.main()

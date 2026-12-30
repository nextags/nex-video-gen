"""Geracao paga: os quatro provedores do comeco ao fim, sigilo, falhas, rede e o caminho sem API."""
import base64
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from test_gerar import CENA, CENAS, FONTE, FOTO, SEGREDOS, Base, arquivos, gerar, manual, png, rede
from nexmotor import provedores
from nexmotor.util import Erro


class Fluxo(Base):
    def test_quatro_provedores_do_ver_ao_resultado(self):
        self.falso.modo = 'andando'
        for n, (prov, item) in enumerate(CENAS.items(), 1):
            with self.subTest(prov):
                self.paga(item)
                self.assertEqual(self.estados()[-1], 'enviado', self.saida)
                self.falso.modo = 'andando'
                with mock.patch.dict(os.environ, NEX_GERAR_LIMITE='0.03'):
                    self.assertEqual(self.faz(gerar.buscar), [])
                self.falso.modo = 'ok'
                self.assertEqual(self.faz(gerar.buscar), [f'{n:04d}'], self.saida)
                self.assertEqual(self.pedidos()[-1].resultado.read_bytes(), self.video)
                self.assertEqual(self.codigos(), [])
                self.assertEqual(len(self.falso.posts), n)
        self.assertEqual([str(p.custo) for p in self.pedidos()], ['0.31', '0.5', '0.5', '0.9'])
        self.plano(FOTO, dict(FOTO, id='f2', provedor='google', modelo='x-img', **FONTE))
        self.faz(gerar.pagar, self.codigos())
        self.assertEqual(len(self.faz(gerar.buscar)), 2)

    def test_chave_so_no_cabecalho_do_provedor_e_em_nenhum_arquivo(self):
        (self.p / 'f.png').write_bytes(png())
        for item in CENAS.values():
            self.paga(dict(item, anexos=[{'arquivo': 'f.png', 'papel': 'inicial'}]))
            self.faz(gerar.buscar)
        self.assertEqual(self.estados(), ['pronto'] * 4, self.saida)
        for metodo, caminho, h, corpo in self.falso.pedidos:
            self.assertNotIn(b'SEGREDO', caminho.encode() + corpo)
            if metodo == 'PUT':
                self.assertFalse({'Authorization', 'X-goog-api-key'} & set(h))
        self.falso.modo, item = 'recusa', dict(CENA, prompt='nova')      # o servidor repete a chave no erro
        self.paga(item)
        self.falso.modo = 'ok'
        self.falso.troca['/videos'] = (200, {'id': SEGREDOS['OPENROUTER_API_KEY']})
        self.paga()
        tudo = self.saida.encode() + b''.join(f.read_bytes() for f in self.p.rglob('*') if f.is_file())
        self.assertNotIn(b'SEGREDO', tudo)
        if os.name != 'nt':
            self.assertEqual({f.stat().st_mode & 0o777 for f in self.p.glob('geracao/*/*.json')}, {0o600})

    def test_falha_e_recusa(self):
        self.falso.modo = 'falha'
        for prov, item in CENAS.items():
            self.paga(item)
            self.faz(gerar.buscar)
            self.assertEqual(self.estados()[-1], 'falhou')
            self.assertEqual(bool(self.codigos()), prov == 'higgsfield')      # so ela garante que falha nao e cobrada
        self.falso.modo = 'recusa'
        self.paga(FOTO, dict(FOTO, id='f2', prompt='b'))
        self.assertEqual((self.pedidos()[-1].estado, self.pedidos()[-1].custo), ('recusado', 0))
        self.assertIn('erro 402', self.saida)
        self.assertIn('Nao enviei: f2-', self.saida)                     # um problema: para ali
        self.falso.modo = 'ok'
        self.faz(gerar.pagar, self.codigos())                            # recusado nao trava nem conta como pago
        self.assertEqual(len(self.faz(gerar.buscar)), 2)

    def test_codigos_do_mesmo_pedido_ou_inventados(self):
        self.plano(dict(CENA, id='a'), dict(CENA, id='b'), FOTO)
        a, b, foto = self.codigos()
        self.recusa(gerar.pagar, [a, b], texto='mesmo pedido')
        self.recusa(gerar.pagar, [foto, 'a-00000000'], texto='nao vale')
        self.recusa(gerar.pagar, [foto, 'nada'], texto='nao vale')
        self.faz(gerar.pagar, [foto, foto])
        self.assertEqual(len(self.falso.posts), 1)

    def test_cobranca_acima_do_aprovado_para_e_avisa(self):
        self.falso.uso_imagem = {'cost': 0.9}
        self.paga(FOTO, dict(FOTO, id='f2', prompt='b'))
        self.assertEqual(len(self.falso.posts), 1)
        self.assertIn('mais que o aprovado', self.saida)
        self.faz(gerar.buscar)
        self.assertEqual(self.pedidos()[0].custo, Decimal('0.9'))

    def test_sem_chave_ou_config_que_o_modelo_nao_faz(self):
        self.plano(CENA)
        codigos = self.codigos()
        with mock.patch.dict(os.environ, OPENROUTER_API_KEY=''):
            msg = self.recusa(gerar.pagar, codigos, texto='falta a variavel')
        self.assertIn('read -rs OPENROUTER_API_KEY', msg)
        self.assertNotIn('OPENROUTER_API_KEY=', msg)
        self.plano(dict(CENA, duracao=5, preco_usd=9, fonte_preco='https://openrouter.ai/x'))
        self.assertEqual(self.codigos(), [])
        self.assertIn('Aceita: 4, 8', self.saida)
        self.assertEqual(self.pedidos(), [])

    def test_resposta_que_nao_se_entende_fica_guardada_e_trava(self):
        for n, (cod, corpo) in enumerate(((200, b'<html>'), (200, [1]), (200, {'status': 'ok'}), (500, {}), (302, {})), 1):
            with self.subTest(corpo):
                self.falso.troca['/videos'] = (cod, corpo, {'Location': f'{self.srv.base}/nada'})
                self.paga(dict(CENA, prompt=str(n)))
                self.assertTrue(self.pedidos()[-1].aberto)
                self.assertEqual(self.faz(gerar.buscar), [])
                self.faz(gerar.encerrar, str(n), 'x')
        resposta = self.p / 'geracao/0001-cena/resposta.json'
        self.assertRaisesRegex(Erro, 'ja existe', arquivos.acrescentar, resposta, 'outra')
        self.assertEqual(resposta.read_bytes(), b'<html>')

    def test_numero_do_painel(self):
        self.falso.modo = 'cai'
        for n, (prov, item) in enumerate(CENAS.items(), 1):
            with self.subTest(prov):
                self.paga(item)
                self.falso.modo = 'ok'
                self.falso.troca = {f'{c}/x9{s}': (404, {}) for c, s in (('/videos', ''), ('/interactions', ''), ('/requests', '/status'),
                                                                        ('/fal-ai/x/requests', '/status'))}
                self.recusa(gerar.buscar, [str(n)], no_painel='x9', texto='nao achei')
                self.assertEqual(self.faz(gerar.buscar, [str(n)], no_painel=f'n{n}'), [f'{n:04d}'], self.saida)
                self.falso.modo = 'cai'
        self.paga(FOTO)
        self.recusa(gerar.buscar, ['5'], no_painel='abc', texto='nao tem consulta')
        self.recusa(gerar.buscar, ['1'], no_painel='abc', texto='ja terminou')

    def test_arquivo_com_defeito_e_guardado_e_nao_vira_resultado(self):
        for lixo in (b'<html>erro</html>', png(), self.video[:-3000]):
            with self.subTest(lixo[:8]):
                for nome in ('geracao', 'pagos'):
                    shutil.rmtree(self.p / nome, ignore_errors=True)
                self.falso.troca = {'/arquivo/a.mp4': (200, lixo)}
                self.paga(CENA)
                self.assertEqual(self.faz(gerar.buscar), [])
                self.assertEqual([f.read_bytes() for f in self.p.glob('geracao/*/com-defeito*')], [lixo])
                self.falso.troca = {}
                self.assertEqual(self.faz(gerar.buscar), ['0001'])

    def test_avisa_o_que_veio_diferente(self):
        self.falso.modelo['supported_durations'] = [2, 4, 8]
        for extra, aviso in (({'duracao': 8}, 'dura 4.0 s'), ({'duracao': 2}, 'dura 4.0 s'), ({'som': False}, 'era sem'),
                             ({'proporcao': '16:9'}, 'cortar as bordas'), ({'som': True}, '')):
            self.paga(dict(CENA, **extra))
            self.faz(gerar.buscar)
            self.assertIn(aviso, self.pedidos()[-1].recibo['aviso'])
        self.assertEqual(self.pedidos()[-1].recibo['aviso'], '')

    def test_google_ordena_os_quadros_e_nao_promete_som(self):
        for n in (1, 2, 3):
            (self.p / f'{n}.png').write_bytes(png(n))
        papeis = {'3.png': 'final', '2.png': 'referencia', '1.png': 'inicial'}
        self.paga(dict(CENAS['google'], anexos=[{'arquivo': f, 'papel': p} for f, p in papeis.items()]))
        self.assertEqual([base64.b64decode(x['data']) for x in self.falso.posts[0][1]['input'][:3]], [png(n) for n in (1, 2, 3)])
        self.plano(dict(CENAS['google'], som=False))
        self.assertEqual(self.codigos(), [])
        self.assertIn('no texto do prompt', self.saida)

    def test_trava_link_e_pasta_mexida(self):
        self.plano(CENA)
        with gerar.um_por_vez(self.p):
            for fn, args in ((gerar.pagar, (['x'],)), (gerar.buscar, ()), (gerar.encerrar, ('1', 'x')), (manual.receber, ())):
                self.recusa(fn, *args, texto='rodando')
        self.paga()
        self.faz(gerar.buscar)
        (self.p / 'geracao/0001-cena/recibo.json').write_text('{')
        self.assertEqual(self.estados(), ['ilegivel'])
        self.recusa(gerar.pagar, ['x'], texto='sem desfecho')
        self.faz(gerar.buscar)
        self.assertIn('nao consigo ler', self.saida)
        with tempfile.TemporaryDirectory() as fora:
            shutil.rmtree(self.p / 'geracao')
            (self.p / 'geracao').symlink_to(fora)
            (self.p / 'fora.png').symlink_to(Path(fora, 'x.png'))
            Path(fora, 'x.png').write_bytes(png())
            self.recusa(gerar.ver, texto='link')
            (self.p / 'geracao').unlink()
            self.plano(dict(CENA, anexos=[{'arquivo': 'fora.png'}]))
            self.assertEqual(self.codigos(), [])
            self.assertIn('dentro da pasta', self.saida)

    def test_plano_ruim(self):
        for ruim in ({'id': '../x'}, {'tipo': 'audio'}, {'prompt': ' '}, {'pessoa_real': True}, {'duracao': 4.5}, {'duracao': True}, {'som': 'sim'},
                     {'proporcao': 'x'}, {'modelo': '../files'}, {'modelo': 'a?b'}, {'provedor': 'outro'}, {'anexos': [{'item': 'foto'}]},
                     {'anexos': [{'arquivo': 'a.png', 'campo': 'prompt'}]}, {'anexos': {}}, {'parametros': []}):
            with self.subTest(ruim):
                self.plano(dict(CENA, **ruim))
                self.recusa(gerar.ver, texto='item')


class Rede(Base):
    def test_so_endereco_publico_ate_no_redirecionamento(self):
        for ip in ('fec0::1', '::ffff:8.8.8.8', '10.0.0.1', '100.64.0.1', '224.0.0.1', '2002:a00:1::'):
            self.assertFalse(rede._ip_publico(ip), ip)
        self.assertTrue(rede._ip_publico('8.8.8.8'))
        for destino in ('http://169.254.169.254/latest', 'https://192.168.0.1/a', 'ftp://127.0.0.1/a', 'file:///etc/hosts'):
            self.falso.troca['/vai'] = (302, {}, {'Location': destino})
            with self.subTest(destino), self.assertRaisesRegex(rede.Recusado, 'publico'):
                rede.pedir('GET', f'{self.srv.base}/vai')
        with mock.patch.object(rede, 'PERMITIR_LOCAL', False):
            with self.assertRaisesRegex(rede.Recusado, 'publico'):
                rede.pedir('GET', f'{self.srv.base}/arquivo/a.png')
            with self.assertRaises(Erro):
                provedores.Fal()

    def test_limites_proxy_e_sem_conexao(self):
        with mock.patch.object(rede, 'LIMITE_JSON', 50), self.assertRaisesRegex(rede.Incerto, 'grande demais'):
            rede.pedir('GET', f'{self.srv.base}/videos/models')
        self.paga(FOTO)
        with mock.patch.object(rede, 'LIMITE_BYTES', 50):
            self.assertEqual(self.faz(gerar.buscar), [])
        self.assertIn('grande demais', self.saida)
        ruim = 'http://127.0.0.1:9'
        with mock.patch.dict(os.environ, http_proxy=ruim, https_proxy=ruim, no_proxy=''):
            self.assertEqual(self.faz(gerar.buscar), ['0001'])
        self.plano(CENAS['google'])
        codigos = self.codigos()
        with mock.patch.dict(os.environ, NEX_GERAR_BASE_GOOGLE=ruim):
            self.faz(gerar.pagar, codigos)                               # nada saiu do computador: recusado, nao duvida
        self.assertEqual(self.estados(), ['pronto', 'recusado'])


class Manual(Base):
    def test_instrucoes_e_receber(self):
        (self.p / 'ref.png').write_bytes(png())
        foto = {'id': 'foto', 'tipo': 'imagem', 'prompt': 'foto da caixa', 'anexos': [{'arquivo': 'ref.png'}]}
        cena = {'id': 'cena', 'tipo': 'video', 'prompt': 'ela abre', 'duracao': 30, 'anexos': [{'arquivo': 'entrada/foto.png', 'papel': 'inicial'}]}
        self.plano(cena, foto)
        self.recusa(manual.instrucoes, texto='nao esta no projeto')      # a foto vem antes
        self.plano(foto, cena, {'id': 'resta', 'tipo': 'imagem', 'prompt': 'y'})
        self.faz(manual.instrucoes)
        md = (self.p / 'GERAR.md').read_text()
        for trecho in ('no passo 1 (`entrada/foto.png`)', '`para-enviar/01-foto/1-ref.png`', 'Kling', 'Veo', 'Higgsfield', 'me avise', 'créditos'):
            self.assertIn(trecho, md)
        (self.p / 'entrada/foto.png').write_bytes(png())
        (self.p / 'entrada/cena.mp4').write_bytes(self.video)
        (self.p / 'entrada/resta.png').write_bytes(self.video)           # video com nome de imagem
        self.assertEqual(self.faz(manual.receber), ['0001', '0002'])
        self.assertIn('dura 4.0 s e o pedido era 30 s', self.saida)
        self.assertIn('nao aceitei resta.png', self.saida)
        self.assertEqual(self.faz(manual.receber), ['0001', '0002'])     # de novo: nao duplica
        self.assertEqual((self.estados(), sum(p.custo for p in self.pedidos())), (['pronto', 'pronto'], 0))

    def test_comando(self):
        self.plano(CENA)
        raiz = Path(gerar.__file__).parents[2]
        for args, cod, texto in ((['encerrar', self.p, '1', 'x'], 1, 'nao ha pedido 1'), (['ver', self.p, 'nada'], 1, 'nao esta no plano'),
                                 (['pagar', self.p], 2, 'codigos'), (['manual', self.p], 0, 'escrevi')):
            r = subprocess.run([sys.executable, str(raiz / 'skills/nex-gerar/scripts/nex.py'), 'gerar', *map(str, args)], capture_output=True, text=True)
            self.assertEqual(r.returncode, cod, r.stderr)
            self.assertIn(texto, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()

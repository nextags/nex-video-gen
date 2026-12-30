"""Geracao paga: um teste por ponto da quinta revisao (seis bloqueios e as melhoras)."""
import base64
import json
import os
import re
import shutil
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from test_gerar import CENA, CENAS, FONTE, FOTO, SEGREDOS, Base, arquivos, gerar, manual, png, rede
from nexmotor import provedores

FOTO_GOOGLE = dict(FOTO, provedor='google', modelo='x-img', **FONTE)


class Revisao5(Base):
    def test_1_codigo_de_um_projeto_nao_vale_em_outro(self):
        self.plano(FOTO)
        codigos, primeiro = self.codigos(), self.p
        with tempfile.TemporaryDirectory() as outro:
            shutil.copytree(primeiro, outro, dirs_exist_ok=True)
            self.p = Path(outro)
            self.recusa(gerar.pagar, codigos, texto='nao vale')
        self.p = primeiro
        self.faz(gerar.pagar, codigos)
        self.assertEqual(len(self.falso.posts), 1)

    def test_2_preco_e_conferido_antes_de_cada_envio(self):
        real = provedores.OpenRouter.enviar
        for n, novo in enumerate(([{'billable': 'output_image', 'unit': 'image', 'cost_usd': 0.45}], [{'unit': 'token'}]), 1):
            with self.subTest(novo):
                self.falso.precos_imagem = [{'billable': 'output_image', 'unit': 'image', 'cost_usd': 0.05}]
                self.saida = ''

                def enviar(ad, item, corpo):
                    self.falso.precos_imagem = novo                      # a tabela muda enquanto o primeiro e gerado
                    return real(ad, item, corpo)
                self.plano(dict(FOTO, prompt=f'a{n}'), dict(FOTO, id='f2', prompt=f'b{n}'))
                codigos = self.codigos()
                with mock.patch.object(provedores.OpenRouter, 'enviar', enviar):
                    self.faz(gerar.pagar, codigos)
                self.assertEqual((len(self.falso.posts), len(self.pedidos())), (n, n))
                self.assertIn('f2: nada foi pedido', self.saida)
                self.faz(gerar.buscar)

    def test_3_disco_cheio_espera_e_grava_a_resposta_paga(self):
        self.plano(FOTO)
        codigos, real, vezes = self.codigos(), arquivos.acrescentar, []

        def cheio(f, dados):
            if f.name == 'resposta.json':
                vezes.append(1)
                if len(vezes) < 4:
                    raise OSError(28, 'No space left on device')
            return real(f, dados)
        with mock.patch.object(arquivos, 'acrescentar', cheio):
            self.faz(gerar.pagar, codigos)
        self.assertEqual((len(vezes), len(self.falso.posts)), (4, 1))
        self.assertIn('Libere espaco', self.saida)
        self.assertEqual(self.faz(gerar.buscar), ['0001'])

    def test_4_consulta_falhou_usa_o_endereco_ja_guardado(self):
        def resposta(url):
            return (200, {'id': 'n9', 'status': 'completed', 'steps': [{'type': 'model_output', 'content': [{'type': 'image', 'uri': url}]}]})
        self.falso.troca = {'/interactions': resposta(f'{self.srv.base}/arquivo/i.png'), '/interactions/n9': (404, {})}
        self.paga(FOTO_GOOGLE)
        self.assertEqual(self.faz(gerar.buscar), ['0001'], self.saida)
        self.assertEqual(self.pedidos()[0].resultado.read_bytes(), png(7))

    def test_5_a_chave_nao_vai_para_o_disco_nem_codificada(self):
        k = SEGREDOS['OPENROUTER_API_KEY']
        b64 = base64.b64encode(f'Bearer {k}'.encode()).decode()
        escapada = json.dumps({'id': 'n1', 'eco': 'X'}).replace('X', k.replace('-', '\\u002d')).encode()
        formas = [{'id': 'n1', 'status': 'pending', 'polling_url': f'{self.srv.base}/videos/n1?t={b64}', 'x': [{'eco': k.encode().hex()}]},
                  escapada, f'<html>{b64}</html>'.encode()]
        for n, forma in enumerate(formas, 1):
            with self.subTest(forma):
                self.falso.troca['/videos'] = (200, forma)
                self.paga(dict(CENA, prompt=str(n)))
                texto = (self.pedidos()[-1].pasta / 'resposta.json').read_text()
                for legivel in (texto, texto.encode().decode('unicode_escape')):
                    self.assertFalse(rede.tem_chave(legivel), texto)
                self.assertEqual(self.faz(gerar.buscar), [f'{n:04d}'] if n < 3 else [], self.saida)       # o numero do pedido ficou
        self.falso.troca = {'/arquivo/a.mp4': (200, f'<html>{b64}</html>'.encode())}
        self.faz(gerar.encerrar, '3', 'x')
        self.paga(dict(CENA, prompt='defeito'))
        self.faz(gerar.buscar)
        self.assertFalse(any(rede.tem_chave(f.read_text(errors='replace')) for f in self.p.glob('geracao/*/com-defeito*')))

    def test_6_dois_anexos_no_mesmo_campo_unico_sao_recusados(self):
        for nome in ('a.png', 'b.png'):
            (self.p / nome).write_bytes(png(len(nome)))
        a, b = {'arquivo': 'a.png', 'papel': 'inicial'}, {'arquivo': 'b.png', 'papel': 'inicial'}
        for prov, item in CENAS.items():
            with self.subTest(prov):
                self.plano(dict(item, anexos=[a, b]))
                self.recusa(gerar.ver, texto='so um')
        for par in ([a, dict(b, papel='referencia', campo='image_url')], [dict(a, campo='video_url'), dict(b, papel='final', campo='video_url')]):
            self.plano(dict(CENAS['fal'], anexos=par))
            self.assertEqual(self.codigos(), [])
            self.assertIn('aceita um so', self.saida)
        self.assertFalse(any('_estimativa' in p for _m, p, _h, _c in self.falso.pedidos))      # recusou antes do orcamento
        self.plano(dict(CENAS['fal'], anexos=[dict(a, papel='referencia'), dict(b, papel='referencia')]))
        self.faz(gerar.pagar, self.codigos())
        self.assertEqual(len(self.falso.posts[0][1]['image_urls']), 2)

    def test_7_o_que_esta_no_disco_volta_sem_chave_e_sem_recibo_novo(self):
        self.paga(FOTO, CENA)
        with mock.patch.dict(os.environ, OPENROUTER_API_KEY=''):
            self.assertEqual(self.faz(gerar.buscar), ['0001'])
        self.assertIn('falta a variavel', self.saida)                    # o video precisa consultar: esse pede a chave
        foto = self.pedidos()[0]
        recibo, imagem = (foto.pasta / 'recibo.json').read_bytes(), foto.resultado.read_bytes()
        foto.resultado.unlink()
        self.codigos()
        self.assertIn('o arquivo sumiu', self.saida)
        with mock.patch.dict(os.environ, OPENROUTER_API_KEY=''):
            self.assertEqual(self.faz(gerar.buscar, ['1']), ['0001'])
        foto = self.pedidos()[0]
        self.assertEqual((foto.resultado.read_bytes(), (foto.pasta / 'recibo.json').read_bytes()), (imagem, recibo))

    def test_8_arquivo_ja_baixado_vale_mais_que_o_provedor_agora(self):
        real = gerar.Pedido.fechar
        for n, (prov, modo) in enumerate((('openrouter', 'falha'), ('higgsfield', 'falha'), ('fal', 'andando')), 1):
            with self.subTest(prov):
                self.falso.modo = 'ok'
                self.paga(CENAS[prov])
                with mock.patch.object(gerar.Pedido, 'fechar', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                    self.faz(gerar.buscar)
                self.falso.modo = modo                                   # expirou no provedor
                with mock.patch.object(gerar.Pedido, 'fechar', real):
                    self.assertEqual(self.faz(gerar.buscar), [f'{n:04d}'], self.saida)
                self.assertEqual(self.pedidos()[-1].estado, 'pronto')
                self.assertGreater(self.pedidos()[-1].custo, Decimal(0))

    def test_9_diz_de_onde_vem_o_preco_e_que_nao_e_garantido(self):
        self.plano(CENA, dict(CENAS['fal'], id='b'), dict(CENAS['google'], id='c'))
        self.codigos()
        tabela = [x for x in self.saida.splitlines() if x.startswith('| ')]
        for linha, origem in zip(tabela[1:], ('tabela do provedor', 'estimativa do provedor', 'informado no plano')):
            self.assertIn(origem, linha)
        self.assertIn('Nao e garantia do provedor', self.saida)

    def test_10_o_exemplo_da_skill_roda_como_esta(self):
        skill = Path(gerar.__file__).parents[2] / 'skills/nex-gerar'
        exemplo = re.search(r'```json\n(.*?)```', (skill / 'SKILL.md').read_text(encoding='utf-8'), re.S)[1]
        (self.p / 'plano-geracao.json').write_text(exemplo, encoding='utf-8')
        self.faz(manual.instrucoes)
        self.assertIn('## Passo 1', (self.p / 'GERAR.md').read_text(encoding='utf-8'))
        self.assertEqual(len(self.codigos()), 1, self.saida)
        texto = (skill / 'SKILL.md').read_text(encoding='utf-8')
        self.assertLess(texto.index('nex doutor'), texto.index('nex gerar ver'))


if __name__ == '__main__':
    unittest.main()

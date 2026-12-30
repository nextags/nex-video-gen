"""Geracao paga: a regra do "ja foi pago?" (pago.py), o plano relido antes de cada envio e o caminho sem API. O numero e o do item
na quinta revisao da campanha."""
import json
import shutil
import unittest
from unittest import mock

from test_gerar import CENA, FOTO, Base, gerar, manual, png
from nexmotor import projeto, provedores


class Revisao6(Base):
    def test_3_pasta_retirada_nao_devolve_o_codigo_usado(self):
        self.plano(FOTO)
        codigos = self.codigos()
        self.faz(gerar.pagar, codigos)
        self.faz(gerar.buscar)
        (self.p / 'geracao/0001-foto/recibo.json').write_text('{')
        self.faz(gerar.buscar)
        self.assertIn('tire a pasta', self.saida)
        shutil.move(self.p / 'geracao/0001-foto', self.p / 'fora')       # o que o comando mandou fazer
        self.recusa(gerar.pagar, codigos, texto='ja foi feito')
        self.assertEqual(self.codigos(), [])
        self.assertIn('foi retirada', self.saida)
        self.faz(gerar.pagar, self.codigos('foto', outra=True))          # outra, so com outro sim
        self.assertEqual(len(self.falso.posts), 2)

    def test_3b_sem_o_registro_as_pastas_ainda_contam(self):
        self.plano(FOTO)
        codigos = self.codigos()
        self.faz(gerar.pagar, codigos)
        self.faz(gerar.buscar)
        shutil.rmtree(self.p / 'pagos')
        self.recusa(gerar.pagar, codigos, texto='ja foi feito')

    def test_4_item_retirado_ou_mudado_durante_o_envio_nao_sai(self):
        (self.p / 'f.png').write_bytes(png(1))
        a, b = dict(FOTO, id='a', prompt='a'), dict(FOTO, id='b', prompt='b', anexos=[{'arquivo': 'f.png'}])
        real = provedores.OpenRouter.enviar
        mudancas = {'saiu do plano': lambda: self.plano(a), 'outro prompt': lambda: self.plano(a, dict(b, prompt='c')),
                    'outro anexo': lambda: (self.p / 'f.png').write_bytes(png(2)),
                    'plano pela metade': lambda: (self.p / 'plano-geracao.json').write_text('{')}
        for nome, mudar in mudancas.items():
            with self.subTest(nome):
                for pasta in ('geracao', 'pagos'):
                    shutil.rmtree(self.p / pasta, ignore_errors=True)
                self.falso.posts.clear()
                self.saida = ''
                (self.p / 'f.png').write_bytes(png(1))
                self.plano(a, b)
                codigos = self.codigos()

                def enviar(ad, item, corpo):
                    mudar()
                    return real(ad, item, corpo)
                with mock.patch.object(provedores.OpenRouter, 'enviar', enviar):
                    self.faz(gerar.pagar, codigos)
                self.assertEqual((len(self.falso.posts), len(self.pedidos())), (1, 1))
                self.assertIn('b: nada foi pedido', self.saida)

    def test_7_o_que_a_pessoa_editou_fica(self):
        (self.p / 'ref.png').write_bytes(png(1))
        self.plano(dict(FOTO, anexos=[{'arquivo': 'ref.png'}]))
        self.faz(manual.instrucoes)
        self.faz(manual.instrucoes)                                      # nada mudou: nada de novo
        guia, copia = self.p / 'GERAR.md', self.p / 'para-enviar/01-foto/1-ref.png'
        self.assertEqual([len(list(f.parent.glob(f'{f.stem}*'))) for f in (guia, copia)], [1, 1])
        guia.write_text('minhas notas')
        copia.write_bytes(png(9))
        self.saida = ''
        self.faz(manual.instrucoes)
        self.assertEqual((guia.read_text(), copia.read_bytes()), ('minhas notas', png(9)))
        self.assertIn('GERAR-2.md', self.saida)
        self.assertIn('`para-enviar/01-foto/1-ref-2.png`', (self.p / 'GERAR-2.md').read_text())
        self.assertEqual(copia.with_name('1-ref-2.png').read_bytes(), png(1))

    def test_8_receber_traz_de_volta_o_arquivo_que_sumiu(self):
        self.plano(FOTO)
        (self.p / 'entrada').mkdir()
        (self.p / 'entrada/foto.png').write_bytes(png(3))
        self.faz(manual.receber)
        r = self.pedidos()[0].resultado
        recibo = (r.parent / 'recibo.json').read_bytes()
        r.unlink()
        self.assertEqual(self.faz(manual.receber), ['0001'])
        self.assertEqual((r.read_bytes(), (r.parent / 'recibo.json').read_bytes()), (png(3), recibo))
        r.write_bytes(png(4))                                            # trocado por outro: fica, e o certo ganha pasta nova
        self.assertEqual(self.faz(manual.receber), ['0002'])
        self.assertEqual((r.read_bytes(), self.pedidos()[1].resultado.read_bytes()), (png(4), png(3)))

    def test_9_variacao_leva_a_midia_do_roteiro_e_o_que_ja_foi_pago(self):
        self.paga(FOTO, dict(CENA, prompt='nao usada'))
        self.faz(gerar.buscar)
        (self.p / 'fotos').mkdir()
        (self.p / 'fotos/a.png').write_bytes(png(5))
        citados = ['geracao/0001-foto/resultado.png', 'fotos/a.png']
        (self.p / 'roteiro.json').write_text(json.dumps({'blocos': [
            {'parte': p, 'fala': 'oi', 'cena': 'imagem', 'arquivo': a} for p, a in zip(('hook', 'body'), citados)] + [{'parte': 'cta', 'fala': 'x'}]}))
        plano, primeiro = (self.p / 'plano-geracao.json').read_text(), self.p
        nova = self.faz(projeto.variacao, 'hook')
        self.addCleanup(shutil.rmtree, nova)
        for a in citados:
            self.assertEqual((nova / a).read_bytes(), (primeiro / a).read_bytes())
        self.assertFalse((nova / 'geracao/0002-cena').exists())
        self.p, self.saida = nova, ''
        (nova / 'plano-geracao.json').write_text(plano)
        self.assertEqual(self.codigos(), [])                             # os dois ja foram pagos no original
        self.assertIn('0001-foto: pronto', self.saida)
        self.assertIn(str((primeiro / 'geracao/0002-cena').resolve()), self.saida)
        self.paga(dict(FOTO, prompt='outra'))                            # e a variacao pode pagar coisa nova
        self.assertEqual(self.estados(), ['pronto', 'enviado'])


if __name__ == '__main__':
    unittest.main()

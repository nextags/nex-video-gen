"""A segunda revisao da juncao: um teste (ou mais) para cada defeito apontado. Os achados 7, 8 e 9 (a pasta do projeto) estao em
test_percurso.py; o 1, o 2 e o 12, junto dos parentes em test_revisao_juncao.py. Nada pago, nada na rede."""
import contextlib
import io
import struct
import subprocess
import sys
import unittest
from unittest import mock

import test_campanha as campanha_base
import test_campanha_voz as campanha_voz
from comum import RAIZ, Base, calado, ff

from nexmotor import anim, aprovacao, arquivos, campanha, producao, voz
from nexmotor.util import Erro, gravar, ler

NAO_VALE = 'nao vale mais'


class Voz(campanha_voz.RedeFalsa):
    def pedir(self, *a, **k):
        """so o comando, sem aprovar nem repetir com o codigo"""
        s = io.StringIO()
        try:
            with mock.patch('urllib.request.urlopen', self.urlopen), contextlib.redirect_stdout(s):
                return voz.gerar(self.p, 'openai', *a, **k)
        finally:
            self.tela = s.getvalue()

    def recusado(self, motivo, **k):
        antes = len(self.enviados)
        with self.assertRaisesRegex(Erro, motivo):
            self.pedir(**k)
        self.assertEqual(len(self.enviados), antes)


class Cobrar(Voz):
    DUAS = {'so': ['hook', 'body'], 'reenviar': True}

    def setUp(self):
        super().setUp()
        self.gerar()                                                              # as duas partes prontas e pagas
        self.enviados.clear()

    def test_03_o_codigo_so_paga_o_que_estava_na_conta(self):
        hook = self.p / 'audio' / 'hook.wav'
        bom = hook.read_bytes()
        hook.unlink()                                                             # o hook ja pago volta de graca: a conta e so do body
        r = self.pedir(**self.DUAS)
        self.assertIn('12 caracteres', self.tela)
        hook.write_bytes(bom)
        self.recusado(NAO_VALE, pagar=r['codigo'], **self.DUAS)                   # agora sairiam as duas
        self.assertIn('14 caracteres', self.tela)
        self.pedir(pagar=self.pedir(**self.DUAS)['codigo'], **self.DUAS)
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim'])

    def test_03_a_conta_nao_cresce_no_meio_de_um_pagamento(self):
        hook = self.p / 'audio' / 'hook.wav'
        bom = hook.read_bytes()
        hook.unlink()
        codigo = self.pedir(**self.DUAS)['codigo']
        self.respostas = ['recusa']
        with self.assertRaises(Erro):
            self.pedir(pagar=codigo, **self.DUAS)
        self.assertEqual(self.enviados, ['tudo bem sim'])
        reg = ler(self.p / 'audio' / 'partes.json')                               # o hook volta a ser uma parte pronta
        reg['pedido']['feitas'] = []
        gravar(self.p / 'audio' / 'partes.json', reg)
        hook.write_bytes(bom)
        self.recusado(NAO_VALE, pagar=codigo, **self.DUAS)

    def test_06_duas_quedas_nao_cobram_a_parte_pronta(self):
        self.respostas = ['ok', 'sem resposta']
        with self.assertRaises(Erro):
            self.pedir(pagar=self.pedir(**self.DUAS)['codigo'], **self.DUAS)
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim'])
        self.respostas = ['recusa']
        with self.assertRaises(Erro):
            self.pedir(pagar=self.pedir(**self.DUAS)['codigo'], **self.DUAS)
        codigo = self.pedir(**self.DUAS)['codigo']
        self.assertIn('12 caracteres', self.tela)                                 # so o body: o hook ja saiu neste pedido
        self.pedir(pagar=codigo, **self.DUAS)
        self.assertEqual(self.enviados, ['oi'] + ['tudo bem sim'] * 3)
        self.assertNotIn('pedido', ler(self.p / 'audio' / 'partes.json'))
        self.pedir(**self.DUAS)                                                   # terminou: outra tomada das duas e outra conta
        self.assertIn('14 caracteres', self.tela)

    def test_06_so_a_parte_pronta_e_outro_pedido(self):
        self.respostas = ['ok', 'sem resposta']
        with self.assertRaises(Erro):
            self.pedir(pagar=self.pedir(**self.DUAS)['codigo'], **self.DUAS)
        self.pedir(so=['hook'], reenviar=True)
        self.assertIn('2 caracteres', self.tela)


class VozAntiga(Voz):                                                             # achado 4
    def test_04_mudar_so_o_cabecalho_tambem_e_editar(self):
        self.gerar()
        wav, reg = self.p / 'audio' / 'voz.wav', self.p / 'saida' / '.motor.json'
        bom = wav.read_bytes()
        for editado in (bom[:24] + struct.pack('<II', 44100, 88200) + bom[32:],                               # outra taxa, as mesmas amostras
                        bom[:4] + struct.pack('<I', len(bom)) + bom[8:] + b'LIST\x00\x00\x00\x00'):           # uma etiqueta a mais no fim
            wav.write_bytes(editado)
            reg.unlink(missing_ok=True)                                           # projeto de antes da anotacao
            self.gerar()
            self.gerar()
            self.assertEqual(wav.read_bytes(), editado)
        wav.write_bytes(bom)
        reg.unlink(missing_ok=True)
        self.gerar()                                                              # e o que o motor fez, ele reconhece
        self.assertTrue(voz.do_motor(self.p, wav))


class FalaDoLongo(Voz):                                                           # achado 5
    ROTEIRO = RAIZ / 'skills' / 'nex-roteiro-longo'

    def test_05_a_fala_enviada_e_a_do_roteiro_aprovado(self):
        md = self.p / 'roteiro-longo.md'
        md.write_text('roteiro', encoding='utf-8')
        falas = [{'parte': 'p01', 'fala': 'oi gente'}, {'parte': 'p02', 'fala': 'tudo bem'}]
        prog = ('import sys, pathlib; sys.path.insert(0, sys.argv[1]); import conferir; '
                'conferir.para_a_voz(pathlib.Path(sys.argv[2]), {}, [], [dict(id=str(i), secao=str(i), fala=f, marcas=[]) for i, f in enumerate(sys.argv[4:])], sys.argv[3])')
        r = subprocess.run([sys.executable, '-B', '-c', prog, str(self.ROTEIRO / 'scripts'), str(self.p), producao.soma(md), *[x['fala'] for x in falas]], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        for est in ({'aprovacoes': {'roteiro': producao.soma(md)}}, {'modo': 'automatica'}):
            gravar(self.p / 'longo' / 'producao.json', est)
            bom = ler(self.p / 'roteiro.json')
            self.assertIn('codigo', self.pedir())
            gravar(self.p / 'roteiro.json', {**bom, 'blocos': [{**bom['blocos'][0], 'fala': 'outra fala'}, bom['blocos'][1]]})
            self.recusado('conferir.py')
            gravar(self.p / 'roteiro.json', bom)

    def test_05_com_gravacao_o_sim_tambem_prende_a_fala(self):
        dec = self.p / 'longo' / 'fala' / 'decisao.json'
        gravar(dec, [])
        gravar(self.p / 'longo' / 'producao.json', {'comeco': 'gravacao', 'aprovacoes': {}})
        pr = producao.Projeto(self.p)
        calado(producao.aprovar, pr, pr.estado(), 'roteiro')
        self.assertIn('codigo', self.pedir())
        rot = ler(self.p / 'roteiro.json')
        rot['blocos'][0]['fala'] = 'outra fala'
        gravar(self.p / 'roteiro.json', rot)
        self.assertIn('mudou depois do sim', aprovacao.roteiro(self.p))
        self.recusado('mudou depois do sim')


class AmostraTrocada(campanha_base.Base):                                         # achado 10
    def test_10_o_sim_e_para_o_anuncio_que_foi_mostrado(self):
        quieto = campanha_base.quieto
        self.copia('hooks', 'H02')
        quieto(campanha.montar, self.p)
        quieto(campanha.aprovar, self.p)
        quieto(campanha.montar, self.p)                                           # H01 e H02 prontos
        quieto(campanha.montar, self.p, amostra=True)
        self.copia('hooks', 'H01', b'nova')                                       # a amostra que ela viu nao existe mais
        self.copia('hooks', 'H03')
        for _ in range(2):
            with self.assertRaisesRegex(Erro, '--montar --amostra'):
                quieto(campanha.aprovar, self.p)
            with self.assertRaisesRegex(Erro, '--montar --amostra'):
                quieto(campanha.montar, self.p)
        self.assertEqual(self.anuncios('H03'), [])
        quieto(campanha.montar, self.p, amostra=True)                             # mostrou a substituta
        quieto(campanha.aprovar, self.p)
        quieto(campanha.montar, self.p)
        self.assertEqual(len(self.anuncios('H03')), 1)

    def test_10_o_video_mostrado_tambem_conta(self):
        quieto = campanha_base.quieto
        quieto(campanha.montar, self.p)
        anuncio = self.anuncios()[0]
        anuncio.write_bytes(anuncio.read_bytes() + b'outro')
        with self.assertRaisesRegex(Erro, '--montar'):
            quieto(campanha.aprovar, self.p)


class VozDoEstudio(Base):                                                         # achado 11
    def setUp(self):
        super().setUp()
        self.p = self.projeto(voz_dur=2)
        self.wav = self.p / 'audio' / 'voz.wav'
        self.tempos(arquivos.soma(self.wav))
        est = self.p / 'estudio' / 'sobmedida'
        est.mkdir(parents=True)
        self.no_render = lambda: None

        def programa(cmd, **k):
            self.no_render()
            ff('-f', 'lavfi', '-i', 'testsrc=s=108x192:r=10:d=2', '-pix_fmt', 'yuv420p', est / 'silent.mp4')
            return subprocess.CompletedProcess(cmd, 0, '', '')
        for nome, falso in (('ambiente', dict), ('_eventos_do_formato', lambda *a: (2, [])), ('rodar_texto', programa)):
            m = mock.patch.object(anim, nome, falso)
            m.start()
            self.addCleanup(m.stop)

    def tempos(self, sha):
        gravar(self.p / 'tempos.json', {**ler(self.p / 'tempos.json'), 'voz_sha': sha})

    def outra_voz(self):
        ff('-f', 'lavfi', '-i', 'sine=f=900:d=2', self.wav)

    def render(self):
        calado(anim.estudio_render, self.p, 'sobmedida', rascunho=True)
        return ler(self.p / 'saida' / 'rascunho.render.json', padrao={})

    def test_11_a_voz_do_video_e_a_da_sincronizacao(self):
        self.render()
        self.outra_voz()
        with self.assertRaisesRegex(Erro, 'sincronizar'):
            self.render()
        with self.assertRaisesRegex(Erro, 'sincronizar'):                         # nem a amostra
            anim.preparar_render(self.p, 'sobmedida', None, None)

    def test_11_voz_trocada_enquanto_desenhava(self):
        self.no_render = self.outra_voz
        with self.assertRaisesRegex(Erro, 'sincronizar'):
            self.render()

    def test_11_a_ficha_assina_a_voz_que_foi_mixada(self):
        self.tempos(None)                                                         # tempos de antes da assinatura
        calado(anim.estudio_render, self.p, 'sobmedida')
        self.assertEqual(ler(self.p / 'saida' / 'video.render.json')['voz_sha'], arquivos.soma(self.wav))


if __name__ == '__main__':
    unittest.main()

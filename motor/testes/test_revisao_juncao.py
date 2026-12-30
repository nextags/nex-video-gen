"""A revisao da juncao: um teste (ou mais) para cada defeito apontado, na ordem da lista. Nada pago, nada na rede."""
import contextlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import test_campanha as campanha_base
import test_campanha_voz as campanha_voz
import test_longo_producao as longo_producao
from comum import RAIZ, Base, calado, ff

from nexmotor import anim, aprovacao, campanha, canal, longo, montagem, pessoa, producao, projeto, ref, telas, voz
from nexmotor.util import Erro, gravar, ler

NEX = RAIZ / 'motor' / 'nex.py'

ESPEC = {'values': [1, 2, 3], 'label': 'x', 'final': 3}


@unittest.skipIf(os.name == 'nt', 'o npx de mentira e um script de terminal')
class ClipeRapido(Base):                                                          # achado 1
    """o construtor de verdade, com um npx de mentira que grava um video (ou falha)"""

    def setUp(self):
        super().setUp()
        self.p = self.projeto()
        (self.p / 'anim').mkdir()
        kit, prog = self.tmp / 'kit', self.tmp / 'bin'
        (kit / 'vendor').mkdir(parents=True)
        (kit / 'vendor' / 'gsap.min.js').write_text('//')
        prog.mkdir()
        ff('-f', 'lavfi', '-i', 'color=s=108x192:r=10:d=1', self.tmp / 'pronto.mp4')
        npx = prog / 'npx'
        npx.write_text(f'#!/bin/sh\n[ -e "{self.tmp}/falhe" ] && exit 1\nwhile [ "$1" != "-o" ]; do shift; done\ncp "{self.tmp}/pronto.mp4" "$2"\n')
        npx.chmod(npx.stat().st_mode | stat.S_IEXEC)
        env = {**os.environ, 'NEX_KIT': str(kit), 'PATH': f'{prog}{os.pathsep}{os.environ["PATH"]}'}
        for nome, falso in (('exigir', lambda: None), ('ambiente', lambda: env)):
            m = mock.patch.object(anim, nome, falso)
            m.start()
            self.addCleanup(m.stop)

    def espec(self, **k):
        gravar(self.p / 'anim' / 'graph.json', {**ESPEC, **k})

    def test_01_arquivo_de_fora_do_projeto_nao_e_tocado(self):
        fora = self.tmp / 'original.mp4'
        fora.write_bytes(b'meu video')
        self.espec(out='../../original.mp4')
        for falha in (True, False):
            (self.tmp / 'falhe').touch() if falha else (self.tmp / 'falhe').unlink()
            with self.assertRaisesRegex(Erro, 'fora do projeto'):
                calado(anim.rapido, self.p, 'graph')
            self.assertEqual(fora.read_bytes(), b'meu video')

    def test_01_dentro_do_projeto_so_troca_o_que_o_motor_fez(self):
        meu = self.p / 'midia' / 'meu.mp4'
        meu.parent.mkdir(exist_ok=True)
        meu.write_bytes(b'meu video')
        self.espec(out='../midia/meu.mp4')
        with self.assertRaisesRegex(Erro, '--trocar'):
            calado(anim.rapido, self.p, 'graph')
        self.assertEqual(meu.read_bytes(), b'meu video')
        self.espec()
        clipe = calado(anim.rapido, self.p, 'graph')[0]
        self.assertEqual(clipe, self.p / 'anim' / 'graph.mp4')
        bom = clipe.read_bytes()
        (self.tmp / 'falhe').touch()                                             # render que falha nao leva o clipe pronto
        with self.assertRaises(Erro):
            calado(anim.rapido, self.p, 'graph')
        self.assertEqual(clipe.read_bytes(), bom)
        (self.tmp / 'falhe').unlink()
        calado(anim.rapido, self.p, 'graph')                                     # o que o motor fez, ele refaz
        clipe.write_bytes(b'editado')
        with self.assertRaisesRegex(Erro, '--trocar'):
            calado(anim.rapido, self.p, 'graph')
        calado(anim.rapido, self.p, 'graph', trocar=True)
        self.assertEqual(clipe.read_bytes(), bom)

    def test_01_nome_de_saida_estranho_nao_apaga_a_pasta(self):
        (self.p / 'anim' / '.work').mkdir()
        (self.p / 'anim' / 'nota.txt').write_text('minha')
        for nome in ('...mp4', '..', 'clipe'):
            self.espec(out=nome)
            with contextlib.suppress(Erro):
                calado(anim.rapido, self.p, 'graph')
            self.assertTrue((self.p / 'anim' / 'nota.txt').exists(), nome)

    def fora(self, nome):
        """uma pasta da pessoa fora do projeto, com um arquivo dentro"""
        d = self.tmp / 'minha' / nome
        d.mkdir(parents=True)
        (d / 'nota.txt').write_text('minha')
        self.addCleanup(lambda: self.assertEqual([x.read_text() for x in d.iterdir()], ['minha']))
        return d

    def test_01_atalho_para_fora_nao_leva_o_que_e_da_pessoa(self):                # achado 1 da segunda revisao
        self.espec()
        (self.p / 'anim' / '.work').symlink_to(self.fora('graph').parent, target_is_directory=True)
        calado(anim.rapido, self.p, 'graph')
        self.assertEqual((self.tmp / 'minha' / 'graph' / 'nota.txt').read_text(), 'minha')
        self.assertEqual([x.name for x in (self.p / 'anim').iterdir() if x.name.startswith('.') and x.name != '.work'], [])

    def test_01_folha_e_fotos_so_dentro_do_projeto(self):
        self.espec()
        meu = self.tmp / 'minha.jpg'
        meu.write_bytes(b'minha foto')
        folha = self.p / 'anim' / 'graph.sheet.jpg'
        folha.symlink_to(meu)
        with self.assertRaises(Erro):
            calado(anim.rapido, self.p, 'graph')
        self.assertEqual(meu.read_bytes(), b'minha foto')
        folha.unlink()
        folha.write_bytes(b'minha foto')                                         # uma dela, com o mesmo nome
        with self.assertRaisesRegex(Erro, '--trocar'):
            calado(anim.rapido, self.p, 'graph')
        self.assertEqual(folha.read_bytes(), b'minha foto')
        (self.p / 'anim' / 'graph.snaps').symlink_to(self.fora('fotos'), target_is_directory=True)
        with self.assertRaisesRegex(Erro, 'fora do projeto'):
            calado(anim.rapido, self.p, 'graph', fotos='1')


class RecorteDePessoa(Base):                                                      # achado 2
    def setUp(self):
        super().setUp()
        self.pj = SimpleNamespace(raiz=self.tmp, d=self.tmp / 'pessoa', longo=self.tmp / 'longo', fala=self.tmp / 'longo' / 'fala')
        self.pj.d.mkdir()
        self.dest = self.pj.longo / 'midia' / 'abertura'
        self.dest.mkdir(parents=True)
        self.a = SimpleNamespace(trecho=['abertura:0:0.1'], modo=None, midia=None, trocar=False)
        self.quebra, self.cor = False, b'quadro'

        def recortar_bloco(pj, a, b, x, y, W, H, pasta):
            if self.quebra:
                raise Erro('o recorte falhou')
            pasta.mkdir(parents=True, exist_ok=True)
            for k in range(y - x):
                (pasta / f'{k + 1:05d}.webp').write_bytes(self.cor)
            gravar(pasta / 'dados.json', {'amostras': [], 'areas': [{'q': k, 'area': .3, 'caixa': [.2, .1, .8, 1]} for k in range(y - x)]})
        falsos = {'_base': lambda pj, a: {'w': 90, 'h': 160, 'quadros': 60, 'emendas': [], 'chaves': [self.cor.decode()]},
                  'preparar_cenario': lambda *_a, **_k: {'nome': 'tema', 'n': 0}, 'recortar_bloco': recortar_bloco}
        for nome, falso in falsos.items():
            m = mock.patch.object(pessoa, nome, falso)
            m.start()
            self.addCleanup(m.stop)

    def recortar(self, **k):
        return calado(pessoa.recortar, self.pj, SimpleNamespace(**{**vars(self.a), **k}))

    def test_02_o_que_a_pessoa_guardou_na_pasta_fica(self):
        (self.dest / 'gravacao.mp4').write_bytes(b'minha gravacao')
        self.quebra = True
        with self.assertRaises(Erro):
            self.recortar()
        self.assertEqual((self.dest / 'gravacao.mp4').read_bytes(), b'minha gravacao')
        self.quebra = False
        for cor in (b'quadro', b'outro'):                                         # da primeira vez e ao refazer
            self.cor = cor
            self.recortar()
            self.assertEqual((self.dest / 'gravacao.mp4').read_bytes(), b'minha gravacao')
            self.assertEqual((self.dest / 'p' / '00001.webp').read_bytes(), cor)
        self.assertEqual(ler(self.dest / 'meta.json')['n'], 3)
        self.assertEqual(sorted(x.name for x in self.dest.parent.iterdir()), ['abertura', 'midia.js'])

    def test_02_nome_igual_ao_do_motor_so_com_trocar(self):
        (self.dest / 'p').mkdir()
        meu = self.dest / 'p' / '00001.webp'
        meu.write_bytes(b'minha foto')
        with self.assertRaisesRegex(Erro, '--trocar'):
            self.recortar()
        self.assertEqual(meu.read_bytes(), b'minha foto')
        self.recortar(trocar=True)
        self.assertEqual(meu.read_bytes(), b'quadro')
        meu.unlink()
        meu.write_bytes(b'minha.')                                                # mexido, com os mesmos bytes de tamanho
        with self.assertRaisesRegex(Erro, '--trocar'):
            self.recortar()
        self.recortar(trocar=True)
        meu.unlink()
        meu.write_bytes(b'retocado')                                              # quadro do motor que a pessoa mexeu
        with self.assertRaisesRegex(Erro, '--trocar'):
            self.recortar()
        self.assertEqual(meu.read_bytes(), b'retocado')

    def test_02_recorte_de_antes_da_lista_fica_guardado(self):                    # achado 2 da segunda revisao
        (self.dest / 'p').mkdir()
        (self.dest / 'p' / '99999.webp').write_bytes(b'minha foto')
        gravar(self.dest / 'meta.json', {'pessoa': True, 'n': 1})
        self.recortar()
        self.assertEqual((self.dest / 'p' / '00001.webp').read_bytes(), b'quadro')
        self.assertFalse((self.dest / 'p' / '99999.webp').exists())
        self.assertIn(b'minha foto', [f.read_bytes() for f in self.dest.parent.rglob('99999.webp')])
        self.assertNotIn('guardad', (self.dest.parent / 'midia.js').read_text())
        self.recortar()                                                           # agora ha lista: nao guarda de novo
        self.assertEqual(len(list(self.dest.parent.rglob('99999.webp'))), 1)


class Entrega(longo_producao.Base):                                               # achado 6
    video = longo_producao.Fluxo.video

    def test_06_corte_editado_nao_e_trocado(self):
        self.direcao[1]['corte'] = 'meio'
        self.por('direcao.json', self.direcao)
        self.rodar('--mapa')
        self.video('video.mp4', 25)
        self.rodar('--entregar')
        e = self.proj / 'entrega'
        pub = e / 'publicacao.md'
        pub.write_text(pub.read_text(encoding='utf-8').replace('PREENCHER', 'ok'), encoding='utf-8')
        self.assertEqual(self.rodar('--entregar'), 0, self.saida)
        self.assertEqual(self.rodar('--entregar'), 0, self.saida)                 # o que o motor fez, ele refaz
        for nome in ('cortes/corte-1.mp4', 'cortes.json'):
            bom = (e / nome).read_bytes()
            (e / nome).write_bytes(b'editado por mim')
            self.assertEqual(self.rodar('--entregar'), 1)
            self.assertIn('--trocar', self.saida)
            self.assertEqual((e / nome).read_bytes(), b'editado por mim')
            self.assertEqual(self.rodar('--entregar', '--trocar'), 0, self.saida)
            self.assertNotEqual((e / nome).read_bytes(), b'editado por mim')
            if nome.endswith('json'):
                self.assertEqual((e / nome).read_bytes(), bom)


class VozEditada(campanha_voz.RedeFalsa):                                         # achado 5
    def tela(self, **k):
        s = io.StringIO()
        with mock.patch('urllib.request.urlopen', self.urlopen), contextlib.redirect_stdout(s):
            voz.gerar(self.p, 'openai', **k)
        return s.getvalue()

    def editar(self):
        self.wav = self.p / 'audio' / 'voz.wav'
        d = self.wav.read_bytes()
        self.wav.write_bytes(d[:-2000] + b'\x01\x02' * 1000)
        return self.wav.read_bytes()

    def test_05_repetir_o_comando_mantem_a_edicao(self):
        self.gerar()
        meu = self.editar()
        self.assertIn('editado', self.tela())
        self.assertEqual((self.wav.read_bytes(), len(self.enviados)), (meu, 2))
        reg = json.loads((self.p / 'audio/partes.json').read_text())             # projeto de antes desta conferencia
        reg.pop('voz_sha', None)
        gravar(self.p / 'audio/partes.json', reg)
        self.gerar()
        self.assertEqual(self.wav.read_bytes(), meu)

    def test_05_parte_nova_para_antes_de_pagar_e_com_trocar_guarda_a_editada(self):
        self.gerar()
        meu = self.editar()
        rot = json.loads((self.p / 'roteiro.json').read_text())
        rot['blocos'][0]['fala'] = 'opa'
        gravar(self.p / 'roteiro.json', rot)
        with self.assertRaisesRegex(Erro, '--trocar'):
            self.gerar()
        self.assertEqual((self.wav.read_bytes(), len(self.enviados)), (meu, 2))
        self.gerar(trocar=True)
        self.assertEqual(self.enviados[2:], ['opa'])
        self.assertNotEqual(self.wav.read_bytes(), meu)
        self.assertIn(meu, [f.read_bytes() for f in (self.p / 'audio').glob('voz-*.wav')])

    def test_05_gravacao_importada_inteira_nao_vira_voz_paga_por_engano(self):
        (self.p / 'minha.wav').write_bytes(campanha_voz.wav_bytes(1.2))
        with contextlib.redirect_stdout(io.StringIO()):
            voz.importar(self.p, self.p / 'minha.wav')
        antes = (self.p / 'audio/voz.wav').read_bytes()
        with self.assertRaisesRegex(Erro, '--trocar'):
            self.gerar()
        self.assertEqual(((self.p / 'audio/voz.wav').read_bytes(), self.enviados), (antes, []))


class PagarVoz(campanha_voz.RedeFalsa):                                           # achados 3 e 4
    def pedir(self, *a, **k):
        """so o comando, sem aprovar nem repetir com o codigo"""
        s = io.StringIO()
        with mock.patch('urllib.request.urlopen', self.urlopen), contextlib.redirect_stdout(s):
            r = voz.gerar(self.p, 'openai', *a, **k)
        self.tela = s.getvalue()
        return r

    def fala(self, texto):
        rot = json.loads((self.p / 'roteiro.json').read_text())
        rot['blocos'][0]['fala'] = texto
        gravar(self.p / 'roteiro.json', rot)

    def recusado(self, motivo, **k):
        with self.assertRaisesRegex(Erro, motivo):
            self.pedir(**k)
        self.assertEqual(self.enviados, [])

    def test_03_so_sai_o_que_foi_mostrado_e_aprovado(self):
        self.recusado('nao aprovou o roteiro')
        self.aprovar()
        codigo = self.pedir()['codigo']
        self.assertEqual(self.enviados, [])
        for dito in ('gpt-4o-mini-tts', '14 caracteres', 'US$ 0.000', 'alloy', codigo):
            self.assertIn(dito, self.tela)
        self.recusado('nada foi enviado|Nada foi enviado', pagar='outro')
        self.recusado('nao vale mais', pagar=codigo, voz_id='nova')              # outra voz
        self.recusado('nao vale mais', pagar=codigo, so=['hook'])                 # outras partes
        self.fala('texto que ninguem leu')
        self.recusado('mudou depois do sim', pagar=codigo)                        # o texto mudou depois do sim
        self.aprovar()
        self.recusado('nao vale mais', pagar=codigo)                              # aprovado de novo, mas o preco e outro
        self.pedir(pagar=self.pedir()['codigo'])
        self.assertEqual(self.enviados, ['texto que ninguem leu', 'tudo bem sim'])

    def test_03_mexer_so_na_cena_nao_derruba_o_sim_da_fala(self):
        self.aprovar()
        codigo = self.pedir()['codigo']
        rot = json.loads((self.p / 'roteiro.json').read_text())
        rot['blocos'][0]['plano'] = 'outra cena'
        gravar(self.p / 'roteiro.json', rot)
        self.pedir(pagar=codigo)
        self.assertEqual(len(self.enviados), 2)

    def test_03_o_modelo_da_variavel_vale_para_o_preco_e_para_o_codigo(self):
        self.aprovar()
        codigo = self.pedir()['codigo']
        with mock.patch.dict(os.environ, NEX_MODELO_VOZ='modelo-novo'):          # fora da tabela: ninguem sabe quanto custa
            self.recusado('nao sei quanto custa', pagar=codigo)
            self.assertIn('nao tem preco', calado(voz.custo, self.p)[1])
        precos = ler(voz.MOTOR / 'precos.json')
        precos['opcoes'].append({**next(o for o in precos['opcoes'] if o['id'] == 'openai'), 'id': 'caro', 'modelo': 'modelo-caro', 'usd_por_1000_caracteres': 50})
        gravar(self.p / 'precos.json', precos)
        with mock.patch.object(voz, 'MOTOR', self.p), mock.patch.dict(os.environ, NEX_MODELO_VOZ='modelo-caro'):
            self.recusado('nao vale mais', pagar=codigo)
            self.assertAlmostEqual(self.pedir()['usd'], .7)
            self.assertIn('US$ 0.700', calado(voz.custo, self.p)[1])
        with mock.patch.dict(os.environ, NEX_MODELO_VOZ='eleven_v3'):            # de outro provedor: nao e para esta opcao
            self.assertEqual(self.pedir()['codigo'], codigo)

    def test_03_video_longo_usa_a_aprovacao_dele(self):
        (self.p / 'longo').mkdir()
        (self.p / 'roteiro-longo.md').write_text('roteiro', encoding='utf-8')
        lido = json.loads((self.p / 'roteiro.json').read_text())
        gravar(self.p / 'roteiro.json', {**lido, 'origem': producao.soma(self.p / 'roteiro-longo.md'), 'falas': aprovacao.falas(self.p)})
        est = self.p / 'longo' / 'producao.json'
        gravar(est, {'modo': 'guiada', 'aprovacoes': {}})
        self.recusado('--aprovar roteiro')
        gravar(est, {'modo': 'guiada', 'aprovacoes': {'roteiro': producao.soma(self.p / 'roteiro-longo.md')}})
        self.assertIn('codigo', self.pedir())
        gravar(est, {'modo': 'automatica'})                                       # canal aprovado: a pessoa so para na previa
        self.assertIn('codigo', self.pedir())
        (self.p / 'roteiro-longo.md').write_text('outro roteiro', encoding='utf-8')
        self.recusado('conferir.py')
        dec = self.p / 'longo' / 'fala' / 'decisao.json'                          # com gravacao, o sim e para a decisao do corte
        gravar(dec, [])
        gravar(est, {'comeco': 'gravacao', 'aprovacoes': {'roteiro': 'outra'}})
        self.recusado('mudou depois do sim')
        gravar(est, {'comeco': 'gravacao', 'aprovacoes': {'roteiro': producao.soma(dec), 'falas': aprovacao.falas(self.p)}})
        self.assertIn('codigo', self.pedir())

    def test_04_retomar_nao_paga_de_novo_o_que_saiu(self):
        self.gerar()
        self.enviados.clear()
        self.respostas = ['ok', 'recusa']
        k = {'so': ['hook', 'body'], 'reenviar': True}
        codigo = self.pedir(**k)['codigo']
        with self.assertRaises(Erro):
            self.pedir(pagar=codigo, **k)
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim'])
        self.pedir(pagar=codigo, **k)                                             # o mesmo comando: so o que falta
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim', 'tudo bem sim'])
        self.recusado_agora = len(self.enviados)
        with self.assertRaisesRegex(Erro, 'nao vale mais'):                       # terminou: outra tomada e outro sim
            self.pedir(pagar=codigo, **k)
        self.assertEqual(len(self.enviados), self.recusado_agora)

    def test_04_retomada_sem_resposta_pede_outro_sim(self):
        self.gerar()
        self.enviados.clear()
        self.respostas = ['ok', 'sem resposta']
        k = {'so': ['hook', 'body'], 'reenviar': True}
        codigo = self.pedir(**k)['codigo']
        with self.assertRaises(Erro):
            self.pedir(pagar=codigo, **k)
        with self.assertRaisesRegex(Erro, 'nao vale mais'):                       # o envio perdido pode ter sido cobrado
            self.pedir(pagar=codigo, **k)
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim'])
        self.pedir(pagar=self.pedir(**k)['codigo'], **k)
        self.assertEqual(self.enviados, ['oi', 'tudo bem sim', 'tudo bem sim'])


class Aprovar(Base):                                                              # achado 7
    def nex(self, *a):
        r = subprocess.run([sys.executable, str(NEX), *map(str, a)], capture_output=True, cwd=self.tmp)
        return r.returncode, (r.stdout + r.stderr).decode('utf-8', 'replace')

    def test_07_recusa_sem_dizer_o_que_nao_aprova_o_roteiro(self):
        p = self.projeto()
        for opcao in (('--nao', 'ficou escuro'), ('--n', '2'), ('roteiro', '--nao', 'x')):
            cod, tela = self.nex('aprovar', p, *opcao)
            self.assertEqual(cod, 1, tela)
            self.assertIn('aprovar <projeto> amostra --nao', tela)
            self.assertFalse(ler(p / 'estado.json', padrao={}).get('aprovado', {}).get('roteiro'), tela)
        self.assertEqual(self.nex('aprovar', p)[0], 0)
        self.assertTrue(ler(p / 'estado.json')['aprovado']['roteiro'])


class AmostraDaCampanha(campanha_base.Base):                                      # achado 8
    def test_08_o_lote_so_sai_com_o_sim_para_esta_amostra(self):
        self.copia('hooks', 'H02')
        quieto = campanha_base.quieto
        with self.assertRaisesRegex(Erro, 'ainda nao ha amostra'):
            quieto(campanha.aprovar, self.p)
        quieto(campanha.montar, self.p)
        for _ in range(2):
            with self.assertRaisesRegex(Erro, '--aprovar'):
                quieto(campanha.montar, self.p)
        self.assertEqual(len(self.anuncios()), 1)
        quieto(campanha.aprovar, self.p)
        self.copia('hooks', 'H01', b'nova')                                       # a amostra aprovada nao existe mais
        self.assertTrue(quieto(campanha.montar, self.p)['amostra'])
        self.assertEqual(len(self.anuncios()), 2)
        with self.assertRaisesRegex(Erro, '--aprovar'):
            quieto(campanha.montar, self.p)
        quieto(campanha.aprovar, self.p)
        quieto(campanha.montar, self.p)
        self.assertEqual(len(self.anuncios('H02')), 1)
        self.copia('hooks', 'H03')                                                # peca nova: a amostra segue valendo
        quieto(campanha.montar, self.p)
        self.assertEqual(len(self.anuncios('H03')), 1)


class PreviaInteira(longo_producao.Base):                                         # achado 9
    video = longo_producao.Fluxo.video

    def test_09_no_automatico_so_a_previa_inteira_libera(self):
        (self.proj / 'CENA.md').write_text('x')
        (self.proj / 'roteiro-longo.md').write_text('roteiro')
        self.rodar('--modo', 'automatica')
        self.rodar('--mapa')
        self.video('amostra.mp4', 2)
        self.assertEqual(self.rodar('--aprovar', 'amostra'), 1)
        self.assertIn('--aprovar previa', self.saida)
        est = producao.Projeto(str(self.proj)).estado()                           # um sim antigo, de quando era guiada
        est['aprovacoes'] = {'amostra': producao.soma(self.proj / 'longo/saida/amostra.mp4')}
        producao.Projeto(str(self.proj)).salvar(est)
        self.assertEqual(self.estado()['proxima'], 'previa')
        pr = longo.Projeto(self.proj)
        with self.assertRaisesRegex(Erro, 'longo previa'):
            calado(longo.exigir, pr)
        self.video('previa.mp4')
        self.assertEqual(self.rodar('--aprovar', 'previa'), 0, self.saida)
        calado(longo.exigir, pr)
        self.assertEqual(self.estado()['proxima'], 'render')
        self.rodar('--modo', 'guiada')                                            # e na guiada, a amostra
        with self.assertRaisesRegex(Erro, 'longo amostra'):
            calado(longo.exigir, pr)


class VistoNaMontagem(Base):                                                      # achado 10
    def test_10_o_que_muda_a_imagem_ou_o_som_derruba_o_sim(self):
        from PIL import Image
        Image.new('RGBA', (90, 160), 'red').save(self.tmp / 'frente.png')
        ff('-f', 'lavfi', '-i', 'color=s=90x160:r=30:d=4', '-pix_fmt', 'yuv420p', self.tmp / 'a.mp4')
        for nome, f in (('t', 200), ('chuva', 300)):
            ff('-f', 'lavfi', '-i', f'sine=f={f}:d=4', self.tmp / f'{nome}.wav')
        gravar(self.tmp / 't.json', {'duracao': 4, 'virada': 2, 'compassos': [], 'batidas': []})
        mapa = {'trecho': 't.json', 'planos': [{'clipe': 'a.mp4', 'ideia': 'x', 'golpe': 2, 'gesto': 2.0, 'som_db': -3, 'camadas': [{'arquivo': 'frente.png'}]}],
                'som_real': [{'arquivo': 'chuva.wav', 'de': 0, 't': 0, 'dur': 2, 'motivo': 'chove'}]}

        def visto(**k):
            m = json.loads(json.dumps(mapa))
            m['planos'][0].update(k.pop('plano', {}))
            m['planos'][0]['camadas'][0].update(k.pop('camada', {}))
            m['som_real'][0].update(k.pop('som', {}))
            m.update(k)
            return montagem._ficha(calado(montagem.preparar, m, self.tmp)[0], 0, 4)
        antes = visto()
        self.assertEqual(visto(), antes)
        self.assertEqual(visto(som={'motivo': 'outro motivo'}), antes)
        for k in ({'camada': {'centro': [.2, .5]}}, {'camada': {'largura': .5}}, {'camada': {'perto': 2}}, {'som': {'fade': 1}}, {'plano': {'som_antes': .3}},
                  {'igualar_cor': 0}, {'fim_em_preto': 1}):
            self.assertNotEqual(visto(**json.loads(json.dumps(k))), antes, k)
        ff('-f', 'lavfi', '-i', 'sine=f=900:d=4', self.tmp / 'chuva.wav')
        self.assertNotEqual(visto(), antes)

    def test_10_o_tempo_dito_pelo_nome_conta_em_segundos(self):                   # achado 12 da segunda revisao
        ff('-f', 'lavfi', '-i', 'color=s=90x160:r=30:d=4', '-pix_fmt', 'yuv420p', self.tmp / 'a.mp4')
        for nome in ('t', 'chuva', 'voz'):
            ff('-f', 'lavfi', '-i', 'sine=f=200:d=4', self.tmp / f'{nome}.wav')
        gravar(self.tmp / 'palavras.json', [])

        def visto(b2):
            gravar(self.tmp / 't.json', {'duracao': 4, 'virada': 2, 'compassos': [], 'batidas': [{'t': 0}, {'t': b2}]})
            m = {'trecho': 't.json', 'planos': [{'clipe': 'a.mp4', 'ideia': 'x', 'golpe': 2, 'gesto': 2.0}], **json.loads(json.dumps(self.extra))}
            return montagem._ficha(calado(montagem.preparar, m, self.tmp)[0], 0, 4)
        for self.extra in ({'som_real': [{'arquivo': 'chuva.wav', 'de': 0, 't': 'b1', 'dur': 2, 'motivo': 'chove'}]},
                           {'fala': {'arquivo': 'voz.wav', 'palavras': 'palavras.json', 'volta': 'b1'}}):
            self.assertEqual(visto(1), visto(1))
            self.assertNotEqual(visto(1), visto(1.5), self.extra)


class Velocidade(Base):                                                           # achado 11
    def test_11_velocidade_que_nao_anda_nao_trava(self):
        p = self.projeto()
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=2', p / 'c.wav')
        prog = ('import sys; sys.path.insert(0, sys.argv[1]); from nexmotor import som; '
                'som.faixa(sys.argv[2], 2, clipes=[{"arq": sys.argv[2] + "/c.wav", "t": 0, "dur": 1, "ini": 0, "vel": float(sys.argv[3])}])')
        for vel, cod in (('0', 0), ('-1', 1), ('nan', 1)):
            r = subprocess.run([sys.executable, '-c', prog, str(RAIZ / 'motor'), str(p), vel], capture_output=True, timeout=60)
            self.assertEqual(bool(r.returncode), bool(cod), (vel, r.stderr[-300:]))

    @unittest.skipUnless(shutil.which('node'), 'sem node')
    def test_11_a_cena_recusa_velocidade_sem_sentido(self):
        js = (RAIZ / 'motores/sob-medida/kit/midia.js').read_text(encoding='utf-8')
        prog = f"""
const estilo = () => ({{ style: {{}}, closest: () => ({{ dataset: {{ fim: '5' }} }}) }});
globalThis.window = globalThis; globalThis.NEX = {{ W: 1080, el: estilo, inicioDe: () => 0, aoTempo: () => 0 }};
window.MIDIA = {{ c: {{ w: 9, h: 16, n: 60, fps: 30, audio: true }} }};
{js}
const r = [1, 0, -1, NaN, 'x'].map(velocidade => {{ window.CLIPES.length = 0; try {{ NEX.video(null, 'c', {{ velocidade }}); return window.CLIPES.length; }} catch (e) {{ return e.message.includes('velocidade'); }} }});
console.log(JSON.stringify(r));"""
        r = subprocess.run(['node', '-e', prog], capture_output=True)
        self.assertEqual(json.loads(r.stdout or b'null'), [1, 0, True, True, True], r.stderr.decode())


class CortarDoEstudio(Base):                                                      # achado 12
    def test_12_o_piloto_de_estudio_vira_peca(self):
        p = self.projeto()
        gravar(p / 'roteiro.json', {'formato': 'limpo', 'blocos': [{'parte': x, 'fala': x, 'cena': 'titulo', 'tela': x} for x in ('hook', 'body', 'cta')]})
        est = p / 'estudio' / 'sobmedida'
        est.mkdir(parents=True)
        ff('-f', 'lavfi', '-i', "sine=f=300:d=3:r=48000,volume='between(t,.1,.8)+between(t,1.2,1.8)+between(t,2.2,2.8)':eval=frame", p / 'v.wav')
        gravar(p / 'palavras.json', [{'p': w, 'i': i, 'f': f} for w, i, f in (('hook', .1, .8), ('body', 1.2, 1.8), ('cta', 2.2, 2.8))])
        calado(voz.importar, p, p / 'v.wav')
        calado(voz.sincronizar, p, palavras=p / 'palavras.json')
        real = subprocess.run

        def rodar(cmd, *a, **k):
            if cmd[0] != 'node':
                return real(cmd, *a, **k)
            if 'sons' in cmd:
                return SimpleNamespace(returncode=0, stdout='DUR=3.0\nSONS=[]\nCLIPES=[]\n', stderr='')
            ff('-f', 'lavfi', '-i', 'color=white:s=270x480:r=30:d=0.9', '-f', 'lavfi', '-i', 'color=black:s=270x480:r=30:d=1.1',
               '-f', 'lavfi', '-i', 'color=white:s=270x480:r=30:d=1', '-filter_complex', '[0][1][2]concat=n=3', '-pix_fmt', 'yuv420p', est / 'silent.mp4')
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        with mock.patch.object(subprocess, 'run', rodar):
            calado(anim.estudio_render, p, 'sobmedida')
        rel = ler(p / 'saida' / 'video.render.json')
        self.assertAlmostEqual(rel['trocas']['body'], .9, delta=.05)              # onde a imagem troca, nao onde a fala comeca
        self.assertAlmostEqual(rel['trocas']['cta'], 2.0, delta=.05)
        c = self.tmp / 'campanha'
        self.assertEqual(len(calado(campanha.cortar, c, p, 'H01,B01,C01')[0]), 3)
        (p / 'saida' / 'video.mp4').write_bytes((p / 'saida' / 'video.mp4').read_bytes() + b'x')
        with self.assertRaisesRegex(Erro, 'corte recusado'):
            calado(campanha.cortar, c, p, 'H02,B02,C02')


class AcharOPlaywright(Base):                                                     # achado 13
    def test_13_telas_e_captura_usam_o_que_o_preparar_instalou(self):
        casa = self.tmp / 'casa'
        for n in ('playwright', 'three'):
            (casa / 'node_modules' / n).mkdir(parents=True)
        vistos = []

        def falso(cmd, **k):
            vistos.append(k.get('env') or {})
            return SimpleNamespace(returncode=0, stdout='CONFERE={}\n', stderr='')
        with mock.patch.object(anim, 'preparado', lambda: casa), mock.patch.object(subprocess, 'run', falso):
            telas._conferir(self.tmp)
            telas._node('captura.mjs', 'x', self.tmp)
        self.assertEqual([v.get('NODE_PATH') for v in vistos], [str(casa / 'node_modules')] * 2)


class UmaPastaSo(Base):                                                           # achado 14
    def setUp(self):
        super().setUp()
        antes = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, antes)

    def test_14_o_mesmo_nome_e_o_mesmo_projeto(self):
        (self.tmp / 'g.mp4').write_bytes(b'x')
        a = producao.Projeto('Ação Livre', criar=True).pasta
        b = pessoa.Projeto('Ação Livre', [self.tmp / 'g.mp4']).raiz
        self.assertEqual((a, b), (self.tmp / 'nex-videos' / 'acao-livre',) * 2)
        self.assertEqual({producao.Projeto(n).pasta for n in ('Ação Livre', 'acao-livre')} | {pessoa.Projeto('Ação Livre').raiz}, {a})
        self.assertEqual(projeto.achar('Ação Livre').resolve(), a)

    def test_14_a_ordem_contraria_e_a_pasta_que_ja_existe(self):
        (self.tmp / 'g.mp4').write_bytes(b'x')
        b = pessoa.Projeto('Outra Ação', [self.tmp / 'g.mp4']).raiz
        self.assertEqual(producao.Projeto('Outra Ação', criar=True).pasta, b)
        velha = self.tmp / 'nex-videos' / 'Vídeo Antigo'                          # criada antes, com o nome como foi escrito
        velha.mkdir()
        self.assertEqual(producao.Projeto('Vídeo Antigo', criar=True).pasta, velha)
        self.assertEqual(pessoa.Projeto('Vídeo Antigo', [self.tmp / 'g.mp4']).raiz, velha)

    def test_14_nomes_diferentes_nao_caem_na_mesma_pasta(self):
        longo_nome = 'como eu organizo a minha semana inteira de trabalho '
        pastas = {producao.Projeto(n, criar=True).pasta for n in ('日本語', '中文', longo_nome + 'parte 1', longo_nome + 'parte 2')}
        self.assertEqual(len(pastas), 4)


class LegendasEmQualquerTela(Base):                                               # achado 15
    def test_15_o_texto_das_legendas_e_sempre_utf8(self):
        cap = RAIZ / 'motores/animacao/estilos/zach-d-films/engine/captions.py'
        (self.tmp / 'w.json').write_text(json.dumps([{'w': 'SAÍDA', 's': 0, 'e': 1}, {'w': 'já.', 's': 1, 'e': 2}], ensure_ascii=False), encoding='utf-8')
        env = {**os.environ, 'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp1252', 'LC_ALL': 'C', 'PYTHONCOERCECLOCALE': '0'}      # como um Windows
        r = subprocess.run([sys.executable, '-c', PADRAO_CP1252, str(cap), str(self.tmp / 'w.json')], capture_output=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors='replace'))
        self.assertIn("'SAÍDA já'", r.stdout.decode('utf-8'))

    def estudio(self):
        p = self.projeto()
        est = p / 'estudio' / 'cartoon3d'
        (est / 'audio').mkdir(parents=True)
        shutil.copy(RAIZ / 'motores/animacao/estilos/zach-d-films/engine/captions.py', est / 'captions.py')
        return p, est

    def test_15_o_estudio_grava_o_acento_num_computador_sem_utf8(self):
        p, est = self.estudio()
        rot = ler(p / 'roteiro.json')
        rot['blocos'][0]['fala'] = 'Ação já'
        gravar(p / 'roteiro.json', rot)
        calado(voz.sincronizar, p, estimar=True, quieto=True)
        r = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1]); from nexmotor import anim; anim.estudio_sinc(sys.argv[2], "cartoon3d")',
                            str(RAIZ / 'motor'), str(p)], capture_output=True, env={**os.environ, 'LC_ALL': 'C', 'PYTHONUTF8': '0', 'PYTHONCOERCECLOCALE': '0'})
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors='replace'))
        self.assertIn('Ação', (est / 'CAPTIONS.txt').read_text(encoding='utf-8'))

    def test_15_legenda_que_falhou_nao_vira_arquivo(self):
        p, est = self.estudio()
        calado(anim.estudio_sinc, p, 'cartoon3d')
        bom = (est / 'CAPTIONS.txt').read_text(encoding='utf-8')
        self.assertIn('CAPTIONS = [', bom)
        (est / 'captions.py').write_text('import sys; print("metade"); sys.exit(3)', encoding='utf-8')
        with self.assertRaisesRegex(Erro, 'legendas'):
            calado(anim.estudio_sinc, p, 'cartoon3d')
        self.assertEqual((est / 'CAPTIONS.txt').read_text(encoding='utf-8'), bom)


PADRAO_CP1252 = """
import builtins, sys, runpy
real = builtins.open
builtins.open = lambda f, m='r', *a, **k: real(f, m, *a, **({'encoding': 'cp1252', **k} if 'b' not in m else k))
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
"""


class MesmoRisco(Base):                                                           # os mesmos padroes no resto do motor
    def test_estudar_outra_referencia_guarda_a_primeira(self):
        p = self.projeto()
        for nome, cor in (('a', 'red'), ('b', 'blue')):
            ff('-f', 'lavfi', '-i', f'color={cor}:s=180x320:r=10:d=3', '-pix_fmt', 'yuv420p', self.tmp / f'{nome}.mp4')
        dentro = p / 'referencia' / 'video.mp4'
        dentro.parent.mkdir(exist_ok=True)
        shutil.copy(self.tmp / 'a.mp4', dentro)
        meu = dentro.read_bytes()
        calado(ref.estudar, p, dentro)                                            # a que ja esta no projeto
        calado(ref.estudar, p, self.tmp / 'b.mp4')
        self.assertEqual(dentro.read_bytes(), meu)
        self.assertTrue((p / 'referencia' / 'b.mp4').exists())

    def test_tela_nao_passa_por_cima_de_cena_nem_de_eventos_escritos_a_mao(self):
        p = self.projeto()
        for d in ('telas', 'longo/cenas'):
            (p / d).mkdir(parents=True)
        gravar(p / 'telas' / 'abertura.json', {'tipo': 'janela'})
        cena = p / 'longo' / 'cenas' / 'abertura.js'
        cena.write_text('// minha cena')
        gravar(p / 'eventos.json', [{'t': 1}])

        def rodar(acao, *mais):
            import argparse
            ap = argparse.ArgumentParser()
            telas.registrar(ap.add_subparsers(dest='cmd'))
            a = ap.parse_args(['telas', acao, str(p / 'telas' / 'abertura.json'), *map(str, mais)])
            return calado(telas.cena, a) if acao == 'cena' else calado(telas.video, a, self.tmp)

        def node(script, pasta, modo, *resto):
            if modo == 'video':
                Path(resto[0]).write_bytes(b'video')
            return 'CONFERE={"problemas": [], "eventos": []}'
        with mock.patch.object(telas, '_ler_def', lambda arq: ler(arq)), mock.patch.object(telas, '_node', node):
            for acao, mais, arq in (('cena', [p], cena), ('video', [p / 'previa.mp4'], p / 'eventos.json')):
                antes = arq.read_bytes()
                with self.assertRaisesRegex(Erro, '--trocar'):
                    rodar(acao, *mais)
                self.assertEqual(arq.read_bytes(), antes)
                rodar(acao, *mais, '--trocar')
                self.assertNotEqual(arq.read_bytes(), antes)
                rodar(acao, *mais)                                                # o que o comando fez, ele refaz

    def test_o_canal_nao_desfaz_o_que_a_pessoa_mudou_no_video(self):
        c, v = self.tmp / 'canais' / 'meu', self.tmp / 'v' / 'longo'
        (c / 'marca').mkdir(parents=True)
        v.mkdir(parents=True)
        gravar(c / 'canal.json', {'nome': 'meu', 'aprovado': None})
        gravar(c / 'estilo.json', {'cor': 'azul'})
        (c / 'marca' / 'logo.svg').write_text('logo do canal')
        calado(canal.levar, c, v)
        logo = v / 'midia' / 'marca' / 'logo.svg'
        (c / 'marca' / 'logo.svg').write_text('logo novo do canal')
        calado(canal.levar, c, v)                                                 # sem edicao, acompanha o canal
        self.assertEqual(logo.read_text(), 'logo novo do canal')
        logo.write_text('logo deste video')
        tela = calado(canal.levar, c, v)[1]
        self.assertEqual(logo.read_text(), 'logo deste video')
        self.assertIn('logo.svg', tela)


if __name__ == '__main__':
    unittest.main()

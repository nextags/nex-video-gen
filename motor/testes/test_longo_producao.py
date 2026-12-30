"""Coordenador do video longo: contratos, mapa, continuidade, voz, etapas, correcao e entrega. Dados inventados, sem rede."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from comum import RAIZ

from nexmotor import longo, producao as P, voz

ESTILO = {'temas': {n: {'fundo': '#fff', 'texto': '#111', 'destaque': '#06c'} for n in ('explica', 'capitulo', 'atencao')}}


def palavras(n=60, passo=0.5):
    return [{'id': f'p{i:05d}', 'texto': f'w{i}', 'de': round(i * passo, 3), 'ate': round(i * passo + 0.4, 3)} for i in range(n)]


def linha(a, b, cena, tipo='cartao', comp=None, **k):
    d = {'palavras': [f'p{i:05d}' for i in range(a, b)], 'fala': ' '.join(f'w{i}' for i in range(a, b)), 'cena': cena,
         'intencao': 'explicacao', 'imagem': 'um objeto', 'acao': 'entra; muda; sai', 'tipo': tipo, 'composicao': comp or cena, 'tema': 'explica'}
    d.update(k)
    return d


class Base(unittest.TestCase):
    def setUp(self):
        real = P.tipos_da_biblioteca
        P.tipos_da_biblioteca = lambda _: {'cartao'}
        self.addCleanup(setattr, P, 'tipos_da_biblioteca', real)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.proj = self.tmp / 'videos' / 'v1'
        self.proj.mkdir(parents=True)
        self.rodar('--ideia', 'teste', '--estilo', 'motion')
        self.por('estilo.json', ESTILO)
        self.por('fala/palavras.json', palavras())
        self.por('midia.json', [])
        self.direcao = [linha(0, 20, 'c1', fica=['obj'], objetos=['obj'], capitulo='Um'), linha(20, 40, 'c2', objetos=['obj'], capitulo='Dois'),
                        linha(40, 60, 'c3', capitulo='Tres')]
        self.por('direcao.json', self.direcao)

    def por(self, rel, d):
        P.gravar(self.proj / 'longo' / rel, d)

    def ler(self, rel):
        return P.ler(self.proj / 'longo' / rel)

    def rodar(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            try:
                cod = P.executar(_args(str(self.proj), *args))
            except P.Erro as e:
                cod, _ = 1, s.write(f'ERRO {e}')
        self.saida = s.getvalue()
        return cod

    def estado(self):
        self.rodar('--json')
        return json.loads(self.saida[self.saida.index('{'):])


def _args(*a):
    import argparse
    ap = argparse.ArgumentParser()
    P.registrar(ap.add_subparsers(dest='cmd'))
    return ap.parse_args(['longo', 'produzir', *a])


class Validador(Base):
    def test_limpo(self):
        self.assertEqual(self.rodar('--validar'), 0, self.saida)

    def acusa(self, trecho, erro=True):
        cod = self.rodar('--validar')
        self.assertIn(trecho, self.saida)
        if erro:
            self.assertEqual(cod, 2, self.saida)

    def test_json_quebrado(self):
        (self.proj / 'longo/direcao.json').write_text('[{')
        self.acusa('nao e um JSON valido')

    def test_fala_sem_imagem(self):
        self.por('direcao.json', self.direcao[:2])
        self.acusa('fala sem imagem', erro=False)

    def test_palavra_inexistente_e_tema(self):
        self.direcao[0]['palavras'].append('p99999')
        self.direcao[1]['tema'] = 'roxo'
        self.por('direcao.json', self.direcao)
        self.acusa('p99999 nao existe')
        self.assertIn('tema "roxo" nao existe', self.saida)

    def test_tema_vale_pelo_nome_ou_pela_funcao(self):
        estilo = json.loads(json.dumps(ESTILO))
        estilo['temas'] = {'creme': {**estilo['temas']['explica'], 'funcao': 'explica'}}
        self.por('estilo.json', estilo)
        self.assertEqual(self.rodar('--validar'), 0, self.saida)          # a direcao diz "explica"
        self.direcao[1]['tema'] = 'creme'
        self.por('direcao.json', self.direcao)
        self.assertEqual(self.rodar('--validar'), 0, self.saida)

    def test_textura_que_se_repete_nao_pede_tamanho(self):
        for n in ('papel', 'foto'):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=gray:s=1024x1024', '-frames:v', '1', str(self.proj / 'longo' / f'{n}.png')], check=True)
        self.por('midia.json', [{'id': n, 'para_que': q, 'situacao': 'pronto', 'arquivo': f'{n}.png', 'origem': 'o', 'licenca': 'CC0'}
                                for n, q in (('papel', 'textura do papel'), ('foto', 'a loja'))])
        self.rodar('--validar')
        self.assertIn('foto: so 1024 px', self.saida)
        self.assertNotIn('papel: so', self.saida)

    def test_objeto_que_some(self):
        self.direcao[1].update(fica=['medidor'], objetos=['medidor'])
        self.por('direcao.json', self.direcao)
        self.acusa('objeto que some: medidor', erro=False)

    def test_composicao_que_continua_nao_e_cobrada_e_slide_e(self):
        """repetir a composicao para o objeto continuar e bom; uma tela por frase, sem nada passando, nao"""
        ls = [linha(i * 6, i * 6 + 6, f's{i}', comp='x') for i in range(10)]
        self.por('direcao.json', ls)
        self.acusa('isso vira slide', erro=False)
        for x in ls:
            x['objetos'] = ['porta']
        self.por('direcao.json', ls)
        self.assertEqual(self.rodar('--validar'), 0, self.saida)
        self.assertNotIn('slide', self.saida)
        self.assertNotIn('repetida', self.saida)
        self.assertNotIn('varie', self.saida.lower())

    def test_tipo_que_nao_existe_e_sob_medida(self):
        self.direcao[2]['tipo'] = 'foguete'
        self.por('direcao.json', self.direcao)
        self.acusa('tipo "foguete" nao existe')
        self.direcao[2]['sob_medida'] = True
        self.por('direcao.json', self.direcao)
        self.assertEqual(self.rodar('--validar'), 0, self.saida)
        self.assertIn('falta escrever longo/cenas/c3.js', self.saida)

    def test_material_sem_arquivo_e_pedidos(self):
        self.por('midia.json', [{'id': 'm1', 'para_que': 'foto', 'situacao': 'pronto', 'arquivo': 'midia/x.jpg', 'origem': 'o', 'licenca': 'CC0'},
                                {'id': 'm2', 'para_que': 'foto da loja', 'situacao': 'falta', 'alternativa': 'desenho'}])
        self.acusa('material sem arquivo')
        self.rodar('--pedidos')
        self.assertIn('foto da loja', self.saida)

    def test_contratos_de_fala(self):
        self.por('fala/montagem.json', [{'id': 't1', 'arquivo': 'x.mp4', 'inicio_original': 0, 'fim_original': 2, 'inicio_final': 0, 'fim_final': 60},
                                        {'id': 't2', 'arquivo': 'x.mp4', 'inicio_original': 3, 'fim_original': 4, 'inicio_final': 70, 'fim_final': 100}])
        self.por('fala/bruto.json', palavras(5))
        self.por('fala/decisao.json', [{'de_palavra': 'p00003', 'ate_palavra': 'p00001', 'motivo': 'x'}])
        self.acusa('sem buraco nem sobreposicao')
        self.assertIn('trecho ao contrario', self.saida)
        self.assertIn('[conserta: nex-pessoa]', self.saida)

    def test_estilo_sem_tema(self):
        self.por('estilo.json', {'fontes': {}})
        self.acusa('sem "temas"')


class Mapa(Base):
    def test_quadros_continuos_e_transicao(self):
        self.assertEqual(self.rodar('--mapa'), 0, self.saida)
        m = self.ler('mapa.json')
        c = m['cenas']
        self.assertEqual((m['fps'], c[0]['de']), (30, 0))
        self.assertTrue(all(isinstance(x['de'], int) and x['ate'] > x['de'] for x in c))
        self.assertEqual([x['ate'] for x in c[:-1]], [x['de'] for x in c[1:]])
        self.assertEqual(c[1]['de'], round((10.0 - 0.1) * 30))
        self.assertEqual(c[0]['transicao']['quadros'], 12)
        self.assertEqual(self.rodar('--validar'), 0, self.saida)

    def test_objeto_nas_duas_cenas_atravessa_sozinho(self):
        del self.direcao[0]['fica']
        self.por('direcao.json', self.direcao)
        self.assertEqual(self.rodar('--mapa'), 0, self.saida)
        a, b, _ = self.ler('mapa.json')['cenas']
        self.assertEqual((a['fica'], a['fica_auto'], a['transicao']['tipo']), (['obj'], True, 'transforma'))
        self.assertEqual((a['dados']['objeto'], b['dados']['objeto']), ('obj', 'obj'))
        self.assertIn('c1 e c2: obj esta nas duas', self.saida)
        self.assertNotIn('transicao', b)                                    # c2 e c3 nao dividem nada: o motor pergunta, nao inventa
        self.assertIn('c2 e c3: nada continua. c2 termina em "um objeto"', self.saida)

    def test_corte_de_proposito_nao_e_cobrado(self):
        self.direcao[0]['fica'] = self.direcao[1]['fica'] = []
        self.por('direcao.json', self.direcao)
        self.rodar('--mapa')
        self.assertNotIn('Continuidade', self.saida)
        self.assertNotIn('transicao', self.ler('mapa.json')['cenas'][0])

    def test_mapa_leva_biblioteca_capitulo_e_voz(self):
        (self.proj / 'longo/fala/voz.wav').write_bytes(b'x')
        self.rodar('--mapa')
        m = self.ler('mapa.json')
        self.assertEqual((m['formato'], m['voz'], m['cenas'][0]['capitulo']), ('estudio-claro', 'fala/voz.wav', 'Um'))

    def test_mapa_editado_a_mao(self):
        self.rodar('--mapa')
        m = self.ler('mapa.json')
        m['cenas'][0]['dados']['x'] = 1
        self.por('mapa.json', m)
        self.assertEqual(self.rodar('--mapa'), 1)
        self.assertIn('alterado a mao', self.saida)
        self.assertEqual(self.rodar('--mapa', '--forcar'), 0, self.saida)

    def test_pessoa(self):
        self.direcao[0]['pessoa'] = 'recorte:centro'
        self.por('direcao.json', self.direcao)
        self.rodar('--mapa')
        p = self.ler('mapa.json')['cenas'][0]['pessoa']
        self.assertEqual((p['modo'], p['lugar'], p['midia']), ('recorte', 'centro', 'pessoa'))


class Voz(Base):
    """os comandos de voz do video curto servem ao longo"""
    def test_roteiro_vira_voz_e_volta_com_os_tempos(self):
        (self.proj / 'roteiro-longo.md').write_text("""---
titulo: Teste
ppm: 150
---
## Caso
- quem: Ana
- onde: na loja
- origem: exemplo

## Entregas
- E1: a loja aberta

## Loops
- L1: abrir a loja

## Abertura
### B01 · abre L1
Aparece: a porta
> Ana chegou na loja e a porta não abria de jeito nenhum.

### B02 · pausa 1.5s
Aparece: a chave
> Ela procurou a chave certa.

## Capítulo 1: A porta
### B03 · entrega E1, fecha L1, retoma
Aparece: a loja aberta
> Quando achou, abriu a loja e entrou.
""", encoding='utf-8')
        r = subprocess.run([sys.executable, str(RAIZ / 'skills/nex-roteiro-longo/scripts/conferir.py'), str(self.proj / 'roteiro-longo.md')],
                           capture_output=True, text=True)
        self.assertTrue((self.proj / 'roteiro.json').exists(), r.stdout + r.stderr)
        rot = P.ler(self.proj / 'roteiro.json')
        self.assertEqual([(b['id'], b['parte']) for b in rot['blocos']], [('B01', 'p01'), ('B02', 'p01'), ('B03', 'p02')])
        self.assertEqual(rot['pausas'], {'p01': 1.5})
        self.assertEqual(voz.partes_de(rot), ('p01', 'p02'))
        au = self.proj / 'audio'
        au.mkdir()
        for parte, seg in (('p01', 4), ('p02', 2)):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'sine=300:r=48000:d={seg}', str(self.tmp / 'x.wav')], check=True)
            with contextlib.redirect_stdout(io.StringIO()):
                voz.importar(self.proj, self.tmp / 'x.wav', parte)
        self.assertAlmostEqual(P.duracao(au / 'voz.wav'), 7.5, delta=.05)                 # a pausa marcada entrou na voz
        self.assertAlmostEqual(P.ler(au / 'partes.json')['inicios']['p02'], 5.5, delta=.05)
        with contextlib.redirect_stdout(io.StringIO()):
            voz.sincronizar(self.proj, aproximado=True)
            P.trazer_voz(self.proj)
        ws = self.ler('fala/palavras.json')
        self.assertEqual((ws[0]['id'], ws[0]['texto'], ws[-1]['id'][:3]), ('b01-001', 'Ana', 'b03'))
        self.assertGreaterEqual(next(w for w in ws if w['id'] == 'b03-001')['de'], 5.4)
        self.assertTrue((self.proj / 'longo/fala/voz.wav').exists())
        self.assertIsNotNone(P.v_palavras(P.Projeto(str(self.proj)), P.Laudo()))

    def test_bloco_que_e_um_plano_unico_pode_ser_grande(self):
        arq = self.proj / 'roteiro-longo.md'
        for marca, avisa in (('', True), (', plano único', False)):
            arq.write_text(f'---\ntitulo: T\nppm: 160\n---\n## Loops\n- L1: x\n\n## Abertura\n### B01 · abre L1{marca}\nAparece: a rua\n> {"palavra " * 65}\n', encoding='utf-8')
            r = subprocess.run([sys.executable, str(RAIZ / 'skills/nex-roteiro-longo/scripts/conferir.py'), str(arq), '--parcial'], capture_output=True, text=True)
            self.assertEqual('65 palavras num bloco' in r.stdout + r.stderr, avisa, r.stdout + r.stderr)
            self.assertNotIn('marca desconhecida', r.stdout + r.stderr)

    def test_video_curto_nao_ganha_pasta_longo(self):
        curto = self.tmp / 'curto'
        curto.mkdir()
        P.trazer_voz(curto)
        self.assertEqual(list(curto.iterdir()), [])


class Fluxo(Base):
    def video(self, nome, seg=40):
        d = self.proj / 'longo/saida' / nome
        if shutil.which('ffmpeg'):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=s=320x180:r=10:d={seg}', '-pix_fmt', 'yuv420p', str(d)], check=True)
        else:
            d.write_bytes(b'x')
        if nome != 'video.mp4':                                             # a ficha que o motor grava ao lado
            longo.anotar(longo.Projeto(self.proj), nome[:-4])

    def test_guiada_ate_a_entrega_e_canal_vira_automatico(self):
        P.gravar(self.tmp / 'canais' / 'meu' / 'canal.json', {'nome': 'meu', 'aprovado': None})
        self.rodar('--canal', 'meu')
        self.assertEqual(self.estado()['proxima'], 'cena')                  # a cena antes do roteiro
        (self.proj / 'CENA.md').write_text('a porta que nao abria')
        self.assertEqual(self.estado()['proxima'], 'roteiro')
        (self.proj / 'roteiro-longo.md').write_text('roteiro')
        self.assertEqual(self.estado()['proxima'], 'aprova-roteiro')
        self.rodar('--aprovar', 'roteiro')
        self.assertEqual(self.estado()['proxima'], 'mapa')
        self.rodar('--mapa')
        self.assertEqual(self.estado()['proxima'], 'amostra')
        self.assertEqual(self.rodar('--aprovar', 'amostra'), 1)             # nao ha o que aprovar
        self.video('amostra.mp4', 2)
        self.assertEqual(self.rodar('--aprovar', 'amostra'), 0, self.saida)
        self.assertEqual(self.estado()['proxima'], 'render')
        self.video('video.mp4')
        self.rodar('--feito', 'conferencia')
        self.assertEqual(self.estado()['proxima'], 'entrega')
        self.assertEqual(self.rodar('--entregar'), 1)
        pub = self.proj / 'entrega/publicacao.md'
        pub.write_text(pub.read_text().replace('PREENCHER', 'ok'))
        self.direcao[1]['corte'] = 'meio'
        self.por('direcao.json', self.direcao)
        self.rodar('--mapa')
        self.video('video.mp4')
        if not shutil.which('ffmpeg'):
            self.skipTest('sem ffmpeg')
        self.assertEqual(self.rodar('--entregar'), 0, self.saida)
        e = self.proj / 'entrega'
        self.assertEqual((e / 'capitulos.txt').read_text(), '0:00 Um\n0:09 Dois\n0:19 Tres\n')
        self.assertIn('-->', (e / 'legenda.srt').read_text())
        self.assertTrue((e / 'cortes/corte-1.mp4').stat().st_size > 0)
        (e / 'descricao.txt').write_text('a pessoa mexeu')                   # o que ela editou nao e trocado
        self.assertEqual(self.rodar('--entregar'), 1)
        self.assertEqual((e / 'descricao.txt').read_text(), 'a pessoa mexeu')
        self.assertEqual(self.rodar('--entregar', '--trocar', '--sem-cortes'), 0, self.saida)
        meu = self.tmp / 'canais' / 'meu'
        self.assertIn('canal.md sem preencher', self.saida)                  # entrega o video, mas nao aprova um canal vazio
        self.assertIsNone(P.ler(meu / 'canal.json')['aprovado'])
        (meu / 'canal.md').write_text('\n'.join(f'## {s}\nok\n' for s in P.canais.SECOES_AI), encoding='utf-8')
        P.gravar(meu / 'cenas' / 'catalogo.json', [{'tipo': 'abertura'}])
        P.gravar(meu / 'marca' / 'marca.json', {'usar_cores': 'marca'})
        self.assertEqual(self.rodar('--entregar', '--trocar', '--sem-cortes'), 0, self.saida)
        self.assertTrue(P.ler(meu / 'canal.json')['aprovado'])
        # proximo video do mesmo canal
        self.proj = self.tmp / 'videos' / 'v2'
        self.rodar('--ideia', 'outro', '--canal', 'meu')
        self.assertIn('automatica', self.saida + str(P.ler(self.proj / 'longo/producao.json')))

    def test_sem_canal_comeca_com_o_estilo_da_biblioteca(self):
        self.proj = self.tmp / 'videos' / 'v9'
        self.rodar('--ideia', 'x')
        base = RAIZ / 'formatos/longo/estudio-claro/estilo.json'
        self.assertEqual(self.ler('estilo.json'), P.ler(base))
        P.gravar(self.tmp / 'canais' / 'meu' / 'canal.json', {'nome': 'meu', 'aprovado': None})
        P.gravar(self.tmp / 'canais' / 'meu' / 'estilo.json', ESTILO)
        self.rodar('--canal', 'meu')                                        # chegou depois: troca o emprestado
        self.assertEqual(self.ler('estilo.json'), ESTILO)
        meu = {**ESTILO, 'nome': 'mexi'}
        self.por('estilo.json', meu)
        self.rodar('--canal', 'meu')                                        # o que a pessoa mexeu fica
        self.assertEqual(self.ler('estilo.json'), meu)

    def test_sim_cai_quando_o_arquivo_muda(self):
        (self.proj / 'CENA.md').write_text('cena')
        (self.proj / 'roteiro-longo.md').write_text('a')
        self.rodar('--aprovar', 'roteiro')
        (self.proj / 'roteiro-longo.md').write_text('b')
        self.assertEqual(self.estado()['proxima'], 'aprova-roteiro')

    def test_gravacao_comeca_pela_pessoa(self):
        g = self.tmp / 'g.mp4'
        g.write_bytes(b'x')
        self.proj = self.tmp / 'videos' / 'v3'
        self.rodar('--gravacao', str(g))
        e = P.ler(self.proj / 'longo/producao.json')
        self.assertEqual((e['comeco'], e['estilo']), ('gravacao', 'pessoa'))

    def test_correcao_pelo_tempo(self):
        self.rodar('--mapa')
        self.rodar('--em', '0:15', '--nota', 'estranho')
        self.assertIn('cena c2', self.saida)
        c = self.ler('producao.json')['correcoes'][0]
        self.assertEqual((c['cena'], c['resolvida']), ('c2', False))
        self.rodar('--resolver', '1')
        self.assertTrue(self.ler('producao.json')['correcoes'][0]['resolvida'])
        self.assertEqual(self.rodar('--em', '9:00'), 1)


class Biblioteca(unittest.TestCase):
    def test_le_as_formas_de_registro(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        d = tmp / 'formatos' / 'longo' / 'x' / 'web'
        d.mkdir(parents=True)
        (d / 'a.js').write_text("// TIPOS['nao'] = 1\n/* TIPOS.nem = 2 */\nTIPOS.um = f; TIPOS['dois-x'] = f;\n  tipo('tres', f); protagonista('quatro', 'o'); if (TIPOS.um == f) {}")
        antes, P.RAIZ = P.RAIZ, tmp
        self.addCleanup(setattr, P, 'RAIZ', antes)
        self.assertEqual(P.tipos_da_biblioteca('x'), {'um', 'dois-x', 'tres', 'quatro'})

    def test_biblioteca_nova_entra_sozinha(self):
        """uma pasta com FORMATO.md em formatos/longo/ ja vira opcao de --estilo"""
        self.assertEqual(P.estilos(), ['motion', 'pessoa'])
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        for n in ('estudio-claro', 'maquete'):
            (tmp / 'formatos/longo' / n).mkdir(parents=True)
            (tmp / 'formatos/longo' / n / 'FORMATO.md').write_text('x')
        antes, P.RAIZ = P.RAIZ, tmp
        self.addCleanup(setattr, P, 'RAIZ', antes)
        self.assertEqual(P.estilos(), ['motion', 'pessoa', 'maquete'])


class Registro(unittest.TestCase):
    def test_junta_ao_longo_que_ja_existe(self):
        import argparse
        ap = argparse.ArgumentParser()
        sub = ap.add_subparsers(dest='cmd')
        outro = sub.add_parser('longo').add_subparsers(dest='acao')
        outro.add_parser('render')
        P.registrar(sub)
        self.assertTrue(P.executar(ap.parse_args(['longo', 'render'])) is None)
        a = ap.parse_args(['longo', 'produzir', 'x'])
        self.assertTrue(a._nex_producao)
        self.assertNotEqual(a.cmd, 'longo')

    def test_pelo_nex_py(self):
        nex = RAIZ / 'motor' / 'nex.py'
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        r = subprocess.run([sys.executable, '-B', str(nex), 'longo', 'produzir', str(tmp / 'v'), '--ideia', 'teste'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('PROXIMA', r.stdout)


if __name__ == '__main__':
    unittest.main()

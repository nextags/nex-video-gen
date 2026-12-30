"""O carrossel do perfil a entrega, com um Codex de mentira: nenhuma chamada sai do computador."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from comum import RAIZ, calado

from PIL import Image

from nexmotor import carrossel, carrossel_arte, codex
from nexmotor.util import Erro, gravar

# o "Codex": cada cartao e uma cor lisa (a cor diz o numero) e a leitura devolve o texto que foi pedido para aquela cor
FALSO = r'''
import json, os, re, sys
from pathlib import Path
from PIL import Image
casa = Path(__file__).parent
ctl = json.loads((casa / 'ctl.json').read_text())
args = sys.argv[1:]
if args[:2] == ['login', 'status']:
    sys.exit(ctl.get('login', 0))
pedido = sys.stdin.buffer.read().decode('utf-8')
with open(casa / 'chamadas.jsonl', 'a', encoding='utf-8') as f:
    f.write(json.dumps({'args': args, 'pedido': pedido}) + '\n')
if ctl.get('antigo') and '--effort' in args:
    print("error: unexpected argument '--effort' found"); sys.exit(2)
pasta = Path(args[args.index('-C') + 1])
anexos = []
for x in args[args.index('-i') + 1:] if '-i' in args else []:
    if x.startswith('-'):
        break
    anexos.append(x)
textos = {f.stem[6:]: f.read_text(encoding='utf-8') for f in casa.glob('texto-*.txt')}      # um arquivo por cartao: varios rodam juntos
cor = lambda f: str(Image.open(f).convert('RGB').getpixel((5, 5))[0] // 10)
if '--output-schema' in args:
    out = [{'arquivo': f'ref-{k}', 'texto': ctl.get('leitura', {}).get(cor(a), textos.get(cor(a), ''))} for k, a in enumerate(anexos, 1)]
    Path(args[args.index('-o') + 1]).write_text(json.dumps({'imagens': out}), encoding='utf-8')
    sys.exit(0)
achou = re.search(r'cartão (\d+) de', pedido)
n = achou[1] if achou else cor(anexos[0])
if ctl.get('limite') and n in ctl['limite']:
    print('ERROR: You have hit your usage limit. Try again in 3 hours 5 minutes.'); sys.exit(1)
if n in ctl.get('cheio', []) and not (casa / f'passou-{n}').exists():
    (casa / f'passou-{n}').write_text('1')
    print('unexpected status 429 Too Many Requests'); sys.exit(1)
if n in ctl.get('falhar', []):
    print('nao deu'); sys.exit(1)
linhas = re.findall(r'^(?:Título|Texto|Lista, um item por linha): (.*)$', pedido, re.M)
(casa / f'texto-{n}.txt').write_text('\n'.join(x.strip('"').replace('" / "', '\n') for x in linhas), encoding='utf-8')
vezes = casa / f'vezes-{n}'
vezes.write_text(vezes.read_text() + '.' if vezes.exists() else '.')
im = Image.new('RGB', tuple(ctl.get('tamanho', [1122, 1402])), (int(n) * 10 + 5, 90, 90))
if 'FUNDO TRANSPARENTE' in pedido and n not in ctl.get('opaco', []):
    solto = Image.new('RGBA', im.size)
    solto.paste(im.crop((0, 0, 400, 300)), (200, 500))
    if n in ctl.get('furado', []) or (n in ctl.get('furado_uma_vez', []) and len(vezes.read_text()) == 1):
        solto.putalpha(solto.getchannel('A').point(lambda v: v // 2))
    im = solto
im.save(pasta / 'saida.png')
if n in ctl.get('demora', []):
    import time; time.sleep(20)
'''

LIMPAS = ('CODEX_THREAD_ID', 'CODEX_SANDBOX', 'CODEX_CI')


class Caso(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='nex-carrossel-t-')).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        antes = os.getcwd()
        self.trabalho = self.tmp / 'meu trabalho'
        self.trabalho.mkdir()
        os.chdir(self.trabalho)
        self.addCleanup(os.chdir, antes)
        casa = self.tmp / 'falso'
        casa.mkdir()
        (casa / 'codex.py').write_text(FALSO, encoding='utf-8')
        self.casa = casa
        self.controle()
        env = mock.patch.dict(os.environ, {'NEX_CODEX': str(casa / 'codex.py')})
        env.start()
        self.addCleanup(env.stop)
        for x in LIMPAS:
            os.environ.pop(x, None)

    def controle(self, **d):
        (self.casa / 'ctl.json').write_text(json.dumps(d))

    def chamadas(self, imagem=True):
        f = self.casa / 'chamadas.jsonl'
        todas = [json.loads(x) for x in f.read_text(encoding='utf-8').splitlines()] if f.exists() else []
        return [c for c in todas if ('--output-schema' not in c['args']) == imagem]

    def montar(self, **mais):
        calado(carrossel.abrir_perfil, 'Ateliê Fio')
        self.perfil = self.trabalho / 'carrosseis' / 'atelie-fio'
        self.json(self.perfil / 'perfil.json', persona='quem borda', objetivo='vender aulas')
        self.json(self.perfil / 'sistema.json', cores={'fundo': '#FFFFFF', 'texto': '#111111', 'destaque': '#C04000', 'apoio': ''},
                  composicao='título no alto')
        calado(carrossel.novo, 'Ateliê Fio', 'Ponto atrás')
        self.pasta = self.perfil / '001-ponto-atras'
        dados = {'cartoes': [{'papel': 'capa', 'titulo': 'Seu ponto está torto?', 'imagem': 'mãos bordando'},
                             {'papel': 'miolo', 'titulo': 'Olhe o avesso', 'texto': 'Ele mostra a tensão.'},
                             {'papel': 'miolo', 'titulo': 'Passos', 'texto': 'Faça assim, sem pressa nenhuma hoje.', 'itens': ['Trave o tecido', 'Puxe de leve']},
                             {'papel': 'final', 'titulo': 'Salve para depois', 'imagem': 'bastidor pronto'}],
                 'legenda': 'Três ajustes para hoje.', 'exemplo': [1, 3], **mais}
        self.json(self.pasta / 'carrossel.json', **dados)

    def json(self, f, **mais):
        gravar(f, {**json.loads(f.read_text(encoding='utf-8')), **mais})

    def ler(self, rel='cartoes/atual.json'):
        return json.loads((self.pasta / rel).read_text(encoding='utf-8'))

    def c(self):
        return carrossel.Carrossel('001-ponto-atras')

    def gerar(self, **k):
        return calado(carrossel.gerar, self.c(), **k)

    def aprovado(self):
        self.montar()
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'exemplo')


class Carrossel(Caso):
    def test_perfil_novo_e_o_que_ja_foi_feito(self):
        self.montar(formato='lista', tipo_de_capa='pergunta')
        self.assertEqual(json.loads((self.perfil / 'sistema.json').read_text(encoding='utf-8'))['tamanho'], [1080, 1350])
        _, s = calado(carrossel.abrir_perfil, 'Ateliê Fio')
        self.assertIn('Seu ponto está torto?', s)
        self.assertIn('lista', s)
        _, s = calado(carrossel.novo, 'atelie-fio', 'Outro tema')
        self.assertIn('pergunta', s)
        self.assertTrue((self.perfil / '002-outro-tema' / 'carrossel.json').is_file())

    def test_pedido_traz_o_texto_exato_os_anexos_e_some_com_o_vazio(self):
        self.montar()
        (self.trabalho / 'material').mkdir()
        Image.new('RGB', (400, 400), 'red').save(self.trabalho / 'material' / 'linha.png')
        d = self.ler('carrossel.json')
        d['cartoes'][2]['anexos'] = [{'arquivo': 'material/linha.png', 'funcao': 'produto real: preserve a cor'}]
        gravar(self.pasta / 'carrossel.json', d)
        self.gerar()
        p = (self.pasta / 'pedidos' / '03.md').read_text(encoding='utf-8')
        for trecho in ('cartão 3 de 4 de um carrossel de instagram', 'Título: "Passos"', 'Texto: "Faça assim, sem pressa nenhuma hoje."',
                       'Lista, um item por linha: "Trave o tecido" / "Puxe de leve"', '- ref-2: produto real: preserve a cor', '- ref-1: cartão já aprovado',
                       '- Cores: fundo #FFFFFF; texto #111111; destaque #C04000.', 'copie o arquivo original'.capitalize()[:6]):
            self.assertIn(trecho, p)
        for sumiu in ('Letra do título', 'Elemento da marca', 'Jeito', 'Nunca:', 'Direção visual', 'apoio'):
            self.assertNotIn(sumiu, p)
        cartao = [c for c in self.chamadas() if 'cartão 3 de' in c['pedido']][0]['args']
        self.assertEqual(cartao[cartao.index('-s') + 1], 'workspace-write')
        self.assertEqual(cartao[-1], '-')
        self.assertNotIn('--dangerously-bypass-approvals-and-sandbox', cartao)
        self.assertEqual([Path(x).name for x in cartao[cartao.index('-i') + 1:cartao.index('-o')]], ['ref-1.png', 'ref-2.png'])

    def test_cada_cartao_tem_a_sua_arrumacao(self):
        self.montar()
        _, avisos = carrossel.conferir(self.c())
        self.assertTrue([x for x in avisos if 'arranjo' in x])
        d = self.ler('carrossel.json')
        for k, a in zip(d['cartoes'], ('foto ocupa tudo', 'só letra', 'faixa estreita no meio', 'objeto no canto')):
            k['arranjo'] = a
        gravar(self.pasta / 'carrossel.json', d)
        self.assertFalse([x for x in carrossel.conferir(self.c())[1] if 'arranjo' in x])
        texto, _ = self.c().pedido(2, self.c().refs_de_serie(2))
        self.assertIn('- Arrumação: só letra', texto)
        self.gerar()
        self.assertFalse(self.c().mudou(1))
        d['cartoes'][0]['arranjo'] = 'título na base'
        gravar(self.pasta / 'carrossel.json', d)
        self.assertTrue(self.c().mudou(1))

    def test_portao_do_exemplo_e_continuar(self):
        self.montar()
        _, s = self.gerar(cartoes='2,3')
        self.assertIn('so saem depois', s)
        self.assertEqual(sorted(self.ler()['pedidos']), ['03-v1.png'])
        _, s = self.gerar()
        self.assertEqual({k for k in self.ler() if k.isdigit()}, {'01', '03'})
        self.assertIn('PARE aqui', s)
        calado(carrossel.aprovar, self.c(), 'exemplo')
        sistema = json.loads((self.perfil / 'sistema.json').read_text(encoding='utf-8'))
        self.assertEqual((sistema['travado'], sistema['mestres']), (True, ['referencias/mestre-1.png', 'referencias/mestre-2.png']))
        self.gerar()
        self.assertEqual({k for k in self.ler() if k.isdigit()}, {'01', '02', '03', '04'})
        antes = len(self.chamadas())
        self.gerar()
        self.assertEqual(len(self.chamadas()), antes)                   # nada mudou: nada e pedido de novo
        d = self.ler('carrossel.json')
        d['cartoes'][1]['titulo'] = 'Vire o avesso'
        gravar(self.pasta / 'carrossel.json', d)
        self.gerar()
        self.assertEqual(len(self.chamadas()), antes + 1)
        self.assertEqual(self.ler()['02'], '02-v2.png')
        self.assertTrue((self.pasta / 'cartoes' / '02-v1.png').is_file())

    def test_encaixe_sem_distorcer(self):
        self.montar()
        self.controle(tamanho=[1092, 1440])
        _, s = self.gerar()
        self.assertIn('cortei 5% da altura', s)
        with Image.open(self.pasta / 'cartoes' / '01-v1.png') as im:
            self.assertEqual(im.size, (1080, 1350))
        redondo = Image.new('RGB', (1000, 2000), 'white')
        redondo.paste((0, 0, 0), (400, 900, 600, 1100))
        redondo.save(self.tmp / 'q.png')
        carrossel_arte.encaixar(self.tmp / 'q.png', self.tmp / 'r.png', (1080, 1350))
        caixa = Image.open(self.tmp / 'r.png').convert('L').point(lambda v: 255 - v).getbbox()
        self.assertAlmostEqual((caixa[2] - caixa[0]) / (caixa[3] - caixa[1]), 1, delta=0.02)

    def test_ajuste_edita_a_versao_atual(self):
        self.aprovado()
        self.gerar(cartoes='3', ajuste='o fundo mais claro.')
        c = self.chamadas()[-1]
        self.assertIn('Mude SOMENTE isto: o fundo mais claro.', c['pedido'])
        self.assertIn('Título: "Passos"', c['pedido'])
        self.assertIn('-i', c['args'])
        self.assertEqual(self.ler()['03'], '03-v2.png')
        calado(carrossel.voltar, self.c(), '3', '1')
        self.assertEqual(self.ler()['03'], '03-v1.png')

    def test_falha_de_um_nao_perde_os_outros(self):
        self.aprovado()
        self.controle(falhar=['2'])
        r, s = self.gerar()
        self.assertEqual(r, 2)
        self.assertIn('FALHOU cartao 2', s)
        self.assertIn('04', self.ler())
        self.assertEqual(sum('cartão 2 de' in c['pedido'] for c in self.chamadas()), 2)          # uma nova tentativa
        self.controle()
        antes = len(self.chamadas())
        self.gerar()
        self.assertEqual(len(self.chamadas()), antes + 1)

    def test_capa_que_falha_segura_as_outras(self):
        self.montar()
        self.controle(falhar=['1'])
        _, s = self.gerar()
        self.assertIn('a capa nao saiu', s)
        self.assertFalse(any('cartão 3 de' in c['pedido'] for c in self.chamadas()))

    def test_limite_do_plano(self):
        self.aprovado()
        self.controle(limite=['4'])
        with self.assertRaisesRegex(Erro, 'limite do plano ChatGPT.*3 hours 5 minutes'):
            self.gerar()
        self.assertEqual(sum('cartão 4 de' in c['pedido'] for c in self.chamadas()), 1)

    def test_codex_antigo_e_sem_login(self):
        self.montar()
        self.controle(antigo=True)
        self.gerar()
        ultima = self.chamadas()[-1]['args']
        self.assertIn('model_reasoning_effort="low"', ultima)
        self.assertIn('--ignore-user-config', ultima)
        self.controle(login=1)
        d = self.ler('carrossel.json')
        d['cartoes'][0]['titulo'] = 'Outro'
        gravar(self.pasta / 'carrossel.json', d)
        with self.assertRaisesRegex(Erro, 'codex login'):
            self.gerar()

    def test_leitura_com_divergencia_e_conferi(self):
        self.aprovado()
        self.controle(leitura={'2': 'Olhe o avesso\nEle mostra a tensao. EXTRA'})
        _, s = self.gerar()
        self.assertIn('esperado "tensão.", na imagem "tensao."', s)
        self.assertIn('a mais na imagem: "EXTRA"', s)
        leitor = self.chamadas(imagem=False)[-1]
        self.assertEqual(leitor['args'][leitor['args'].index('-s') + 1], 'read-only')
        self.assertNotIn('tensão', leitor['pedido'])
        with self.assertRaisesRegex(Erro, '--conferi'):
            calado(carrossel.aprovar, self.c(), 'final')
        calado(carrossel.aprovar, self.c(), 'final', conferi='olhei, esta certo')
        calado(carrossel.entregar, self.c())

    def test_comparar(self):
        self.assertEqual(carrossel.comparar(['Pão de “casa”', '1. um'], '1 um\nPÃO DE\n"CASA"'.lower().replace('pão', 'Pão')), [])
        self.assertEqual(carrossel.comparar(['Pão quente'], 'PÃO QUENTE'), [])
        self.assertEqual(carrossel.comparar(['pão'], 'pao'), ['esperado "pão", na imagem "pao"'])
        self.assertEqual(carrossel.comparar(['um dois'], ''), ['faltou "um dois"'])

    def test_dentro_do_codex_nao_chama_ninguem(self):
        self.montar()
        os.environ['CODEX_THREAD_ID'] = 'x'
        self.addCleanup(os.environ.pop, 'CODEX_THREAD_ID', None)
        _, s = self.gerar()
        self.assertEqual(self.chamadas(), [])
        self.assertIn('entrada/01.png'.replace('/', os.sep), s)
        self.assertNotIn('cartao 3: pedido', s)                          # a capa primeiro: ela e a referencia
        Image.new('RGB', (1122, 1402), 'blue').save(self.pasta / 'entrada' / '01.png')
        _, s = calado(carrossel.receber, self.c())
        self.assertIn('confira com os proprios olhos', s)
        self.assertEqual(self.ler()['01'], '01-v1.png')
        _, s = self.gerar()
        self.assertIn('cartao 3: pedido', s)
        self.assertIn('abrir como ref-1', s)
        calado(carrossel.receber, self.c())                              # o mesmo arquivo nao vira versao de novo
        self.assertEqual(self.ler()['01'], '01-v1.png')
        self.assertEqual(self.chamadas(), [])

    def test_receber_da_api(self):
        self.montar()
        calado(carrossel.gerar, self.c(), api=True)
        plano = self.ler('plano-geracao.json')
        self.assertEqual([i['id'] for i in plano['itens']], ['cartao-01', 'cartao-03'])
        self.assertNotIn('saida.png', plano['itens'][0]['prompt'])
        from nexmotor import gerar
        gerar.carregar_plano(self.pasta)                                  # o plano e valido para "nex gerar"
        d = self.pasta / 'geracao' / '0001-cartao-01'
        d.mkdir(parents=True)
        gravar(d / 'pedido.json', {'item': 'cartao-01'})
        Image.new('RGB', (1122, 1402), 'blue').save(d / 'resultado.png')
        calado(carrossel.receber, self.c())
        self.assertEqual(self.ler()['01'], '01-v1.png')
        self.assertEqual(self.chamadas(), [])

    def test_direcoes_e_escolher(self):
        self.montar(direcoes=[{'nome': 'clara', 'imagem': '', 'sistema': {'cores': {'fundo': '#FAFAFA'}}},
                              {'nome': 'escura', 'imagem': 'linha na sombra', 'sistema': {'cores': {'fundo': '#101010', 'texto': '#FFFFFF'}}}])
        calado(carrossel.direcoes, self.c())
        self.assertEqual(len(self.chamadas()), 2)
        self.assertTrue((self.pasta / 'exemplos' / 'direcoes.png').is_file())
        calado(carrossel.direcoes, self.c())
        self.assertEqual(len(self.chamadas()), 2)
        calado(carrossel.escolher, self.c(), 2)
        s = json.loads((self.perfil / 'sistema.json').read_text(encoding='utf-8'))
        self.assertEqual((s['travado'], s['cores']['fundo'], s['cores']['destaque']), (True, '#101010', '#C04000'))
        self.assertEqual(s['mestres'], ['referencias/mestre-1.png'])
        self.gerar()
        self.assertEqual(self.ler()['01'], '01-v1.png')                   # a capa escolhida vale; so o outro exemplo e gerado
        self.assertEqual(len(self.chamadas()), 3)

    def test_mudar_de_ideia_entre_direcoes_nao_gera_de_novo(self):
        self.montar(direcoes=[{'nome': 'clara', 'sistema': {'cores': {'fundo': '#FAFAFA'}}},
                              {'nome': 'escura', 'imagem': 'linha na sombra', 'arranjo': 'título na base',
                               'sistema': {'cores': {'fundo': '#101010', 'texto': '#FFFFFF'}, 'elemento': 'risco'}}])
        calado(carrossel.direcoes, self.c())
        self.assertIn('Arrumação: título na base', (self.pasta / 'pedidos' / 'direcao-2.md').read_text(encoding='utf-8'))
        calado(carrossel.escolher, self.c(), 2)
        self.assertEqual(self.ler('carrossel.json')['cartoes'][0]['imagem'], 'linha na sombra')
        calado(carrossel.escolher, self.c(), 1)
        self.assertEqual(self.ler('carrossel.json')['cartoes'][0]['imagem'], 'mãos bordando')
        s = json.loads((self.perfil / 'sistema.json').read_text(encoding='utf-8'))
        self.assertEqual((s['cores']['fundo'], s['cores']['texto'], s['elemento']), ('#FAFAFA', '#111111', ''))
        self.assertEqual(len(self.chamadas()), 2)

    def test_o_mestre_e_a_versao_aprovada_e_nao_a_capa_crua_da_direcao(self):
        self.montar(direcoes=[{'nome': 'clara', 'sistema': {'cores': {'fundo': '#FAFAFA'}}}])
        calado(carrossel.direcoes, self.c())
        calado(carrossel.escolher, self.c(), 1)
        self.controle(tamanho=[1000, 1250])                              # o ajuste sai com outro conteudo
        self.gerar(cartoes='1', ajuste='menos desgaste na tinta')
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'exemplo')
        s = json.loads((self.perfil / 'sistema.json').read_text(encoding='utf-8'))
        self.assertEqual([(self.perfil / m).read_bytes() for m in s['mestres']],
                         [(self.pasta / 'cartoes' / self.ler()[n]).read_bytes() for n in ('01', '03')])
        calado(carrossel.novo, 'atelie-fio', 'Segundo')                  # os proximos usam os mestres e nao os trocam
        dois = carrossel.Carrossel('002-segundo')
        d = json.loads((dois.pasta / 'carrossel.json').read_text(encoding='utf-8'))
        d.update(cartoes=[{'papel': 'capa', 'titulo': 'Outra capa', 'imagem': 'x'}, {'papel': 'final', 'titulo': 'Fim', 'imagem': 'y'}], legenda='Oi.')
        gravar(dois.pasta / 'carrossel.json', d)
        calado(carrossel.gerar, carrossel.Carrossel('002-segundo'))
        calado(carrossel.aprovar, carrossel.Carrossel('002-segundo'), 'exemplo')
        self.assertEqual(json.loads((self.perfil / 'sistema.json').read_text(encoding='utf-8'))['mestres'], s['mestres'])

    def test_elemento_da_marca_so_onde_tem_funcao(self):
        self.montar(direcao='filme antigo (ISO 400)')
        self.json(self.perfil / 'sistema.json', elemento='contorno do que falta')
        d = self.ler('carrossel.json')
        d['cartoes'][2]['elemento'] = 'o contorno da agulha'
        gravar(self.pasta / 'carrossel.json', d)
        c = self.c()
        um, dois, tres = (c.pedido(i, [])[0] for i in (1, 2, 3))
        self.assertIn('- Elemento da marca: contorno do que falta', um)
        self.assertNotIn('Elemento da marca', dois)
        self.assertIn('contorno do que falta. Neste cartão: o contorno da agulha', tres)
        self.assertIn('- Direção visual: filme antigo (ISO 400)', um)

    def test_pedidos_demais_ao_mesmo_tempo_espera_e_repete(self):
        self.montar()
        self.controle(cheio=['1'])
        with mock.patch.object(codex, 'ESPERAS', (0,)), mock.patch.object(codex.random, 'random', return_value=0):
            r, s = self.gerar()
        self.assertEqual(r, 0)
        self.assertNotIn('FALHOU', s)

    def test_avisa_marca_ausente_e_whatsapp_sem_caminho(self):
        self.montar(legenda='Chama no WhatsApp.')
        avisos = ' '.join(carrossel.conferir(self.c())[1])
        self.assertIn('a marca nao aparece', avisos)
        self.assertIn('por onde', avisos)
        self.json(self.perfil / 'perfil.json', contato='link do perfil')
        self.montar_final('Ateliê Fio: chama no WhatsApp')
        avisos = ' '.join(carrossel.conferir(self.c())[1])
        self.assertNotIn('a marca nao aparece', avisos)
        self.assertNotIn('por onde', avisos)

    def montar_final(self, texto):
        d = self.ler('carrossel.json')
        d['cartoes'][-1]['texto'] = texto
        gravar(self.pasta / 'carrossel.json', d)

    def test_por_dentro_a_leitura_vem_do_arquivo_ao_lado_da_imagem(self):
        self.montar()
        os.environ['CODEX_THREAD_ID'] = 'x'
        self.addCleanup(os.environ.pop, 'CODEX_THREAD_ID', None)
        _, s = self.gerar()
        self.assertNotIn('PARE', s)                                       # nada chegou ainda: nao ha o que mostrar
        self.assertIn(str(self.pasta / 'entrada' / '01.png'), (self.pasta / 'pedidos' / '01.md').read_text(encoding='utf-8'))
        entrada = self.pasta / 'entrada'
        Image.new('RGB', (1122, 1402), 'blue').save(entrada / '01.png')
        (entrada / '01.txt').write_text('Seu ponto esta torto?', encoding='utf-8')
        _, s = calado(carrossel.receber, self.c())
        self.assertIn('DIVERGENCIA cartao 1', s)
        self.assertIn('para fechar o exemplo falta: 3', s)
        self.gerar()
        Image.new('RGB', (1122, 1402), 'green').save(entrada / '03.png')
        (entrada / '03.txt').write_text('de outra imagem', encoding='utf-8')
        os.utime(entrada / '03.txt', (1, 1))                              # leitura mais velha que a imagem nao vale
        _, s = calado(carrossel.receber, self.c())
        self.assertIn('confira com os proprios olhos', s)
        self.assertIn('PARE aqui', s)

    def test_assinatura_folha_e_entrega(self):
        self.aprovado()
        Image.new('RGBA', (300, 100), (0, 255, 0, 255)).save(self.perfil / 'referencias' / 'logo.png')
        self.json(self.perfil / 'sistema.json', assinatura={'arquivo': 'referencias/logo.png', 'onde': 'último cartão', 'largura': 180})
        with self.assertRaisesRegex(Erro, 'faltam os cartoes'):
            calado(carrossel.entregar, self.c())
        self.gerar()
        self.assertTrue((self.pasta / 'saida' / 'folha.png').is_file())
        with self.assertRaisesRegex(Erro, 'falta o sim'):
            calado(carrossel.entregar, self.c())
        calado(carrossel.aprovar, self.c(), 'final')
        calado(carrossel.entregar, self.c())
        canto = (150, 1350 - 95 - 30)
        with Image.open(self.pasta / 'entrega' / '04.jpg') as im:
            self.assertEqual((im.size, im.mode), ((1080, 1350), 'RGB'))
            self.assertGreater(im.getpixel(canto)[1], 200)
        with Image.open(self.pasta / 'entrega' / '03.jpg') as im:
            self.assertLess(im.getpixel(canto)[1], 200)
        self.assertEqual((self.pasta / 'entrega' / 'legenda.txt').read_text(encoding='utf-8'), 'Três ajustes para hoje.\n')
        self.assertIn('4. Texto: Salve para depois', (self.pasta / 'entrega' / 'texto-alternativo.txt').read_text(encoding='utf-8'))
        self.assertFalse((self.pasta / 'entrega' / 'carrossel.pdf').exists())
        feitos = json.loads((self.perfil / 'perfil.json').read_text(encoding='utf-8'))['feitos']
        self.assertEqual(feitos[0]['titulo_da_capa'], 'Seu ponto está torto?')
        calado(carrossel.entregar, self.c(), pdf=True)
        self.assertEqual((self.pasta / 'entrega' / 'carrossel.pdf').read_bytes()[:4], b'%PDF')
        (self.pasta / 'entrega' / 'legenda.txt').write_text('a minha legenda', encoding='utf-8')
        with self.assertRaisesRegex(Erro, 'mudado fora daqui'):
            calado(carrossel.entregar, self.c())
        d = self.ler('carrossel.json')
        d['legenda'] = 'outra'
        gravar(self.pasta / 'carrossel.json', d)
        with self.assertRaisesRegex(Erro, 'mudou depois da aprovacao'):
            calado(carrossel.entregar, self.c())

    def test_linkedin_so_pdf(self):
        self.montar(destino='linkedin', exemplo=[1, 2, 3, 4])
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'exemplo')
        calado(carrossel.aprovar, self.c(), 'final')
        calado(carrossel.entregar, self.c())
        self.assertEqual(sorted(f.name for f in (self.pasta / 'entrega').iterdir()), ['01.jpg', '02.jpg', '03.jpg', '04.jpg', 'carrossel.pdf', 'legenda.txt', 'texto-alternativo.txt'])

    def test_conferir_erros_e_avisos(self):
        self.montar(exemplo=[9])
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'modo': 'xyz'}
        d['cartoes'][2] = {'modo': 'html'}
        d['cartoes'][3] = {}
        d['legenda'] = ''
        gravar(self.pasta / 'carrossel.json', d)
        self.json(self.perfil / 'perfil.json', persona='')
        self.json(self.perfil / 'sistema.json', cores={'fundo': '#FFFFFF', 'texto': '#EEEEEE', 'destaque': 'azul'})
        erros, avisos = carrossel.conferir(self.c())
        for x in ('persona', 'exemplo', 'modo desconhecido', 'cartoes/03.html', 'cartao 4: sem "imagem"', 'nao e #RRGGBB'):
            self.assertTrue(any(x in e for e in erros), x)
        self.assertTrue(any('contraste' in a for a in avisos) and any('legenda' in a for a in avisos))
        with self.assertRaisesRegex(Erro, 'tem erros'):
            self.gerar()

    def test_caminho_para_fora_e_json_quebrado(self):
        self.montar()
        Image.new('RGB', (300, 300)).save(self.tmp / 'fora.png')
        d = self.ler('carrossel.json')
        d['cartoes'][0]['anexos'] = [str(self.tmp / 'fora.png')]
        gravar(self.pasta / 'carrossel.json', d)
        erros, _ = carrossel.conferir(self.c())
        self.assertTrue(any('fora da pasta de trabalho' in e for e in erros))
        (self.pasta / 'carrossel.json').write_text('{"tema": ', encoding='utf-8')
        with self.assertRaisesRegex(Erro, 'nao e um JSON valido'):
            self.c()

    def test_modo_pronto(self):
        self.montar(exemplo=[1, 2])
        Image.new('RGB', (900, 900), 'green').save(self.pasta / 'foto.jpg')
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'papel': 'miolo', 'modo': 'pronto', 'anexos': ['foto.jpg']}
        gravar(self.pasta / 'carrossel.json', d)
        self.gerar()
        with Image.open(self.pasta / 'cartoes' / '02-v1.png') as im:
            self.assertEqual(im.size, (1080, 1350))
        self.assertEqual(len(self.chamadas()), 1)


@unittest.skipIf(carrossel_arte.falta_para_html(), 'sem Node, Playwright ou navegador')
class Html(Caso):
    def cartao(self, html):
        self.montar(exemplo=[1, 2])
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'papel': 'miolo', 'modo': 'html', 'titulo': 'Em código', 'imagem': 'linho'}
        gravar(self.pasta / 'carrossel.json', d)
        (self.pasta / 'cartoes').mkdir(exist_ok=True)
        (self.pasta / 'cartoes' / '02.html').write_text(
            '<meta charset="utf-8"><link rel="stylesheet" href="sistema.css">' + html, encoding='utf-8')

    def test_html_com_fundo_sem_texto(self):
        self.cartao('<body style="background:url({{fundo}})"><h1 style="font-family:Titulo;color:var(--texto)">Em código</h1>')
        r, s = self.gerar()
        self.assertEqual(r, 0, s)
        fundo = [c['pedido'] for c in self.chamadas() if 'Sem nenhuma letra' in c['pedido']][0]
        self.assertNotIn('TEXTO:', fundo)
        self.assertNotIn('Letra do', fundo)
        self.assertTrue((self.pasta / 'cartoes' / '02-fundo-v1.png').is_file())
        with Image.open(self.pasta / 'cartoes' / '02-v1.png') as im:
            self.assertEqual(im.size, (1080, 1350))
        antes = len(self.chamadas())
        self.gerar()
        self.assertEqual(self.ler()['02'], '02-v1.png')
        self.assertEqual(len(self.chamadas()), antes)

    def test_recorte_kit_e_logo(self):
        Image.new('RGBA', (60, 40), 'red').save(self.trabalho / 'logo da casa.png')
        self.cartao('<link rel="stylesheet" href="kit.css"><body class="escuro grao"><h1>Em <em>código</em></h1><i class="i busca"></i>'
                        '<img class="obj" src="{{recorte}}" style="position:absolute;left:0;top:600px"><img src="{{logo}}" style="position:absolute;right:0;bottom:0">')
        d = self.ler('carrossel.json')
        d['cartoes'][1]['recorte'] = True
        gravar(self.pasta / 'carrossel.json', d)
        self.json(self.perfil / 'sistema.json', assinatura={'arquivo': 'logo da casa.png', 'onde': 'todos', 'largura': 60})
        rc, s = self.gerar(cartoes='2')
        self.assertEqual((rc, 'ATENCAO cartao 2' in s), (0, False), s)
        pedido = self.chamadas()[-1]['pedido']
        self.assertIn('FUNDO TRANSPARENTE', pedido)
        self.assertNotIn('título no alto', pedido)                        # a arrumacao do cartao nao vai no objeto solto
        with Image.open(self.pasta / 'cartoes' / self.ler()['fundo']['02']) as im:
            self.assertEqual((im.mode, im.size), ('RGBA', (400, 300)))
        with Image.open(self.pasta / 'cartoes' / self.ler()['02']) as im:
            self.assertEqual((im.size, im.convert('RGB').getpixel((1070, 1340))), ((1080, 1350), (255, 0, 0)))
            self.assertLess(max(im.convert('RGB').getpixel((5, 5))), 60)       # body.escuro: o fundo e a cor do texto da marca
        self.assertTrue((self.pasta / 'cartoes' / 'fontes' / 'kit-serifa.ttf').is_file())
        c = self.c()
        self.assertEqual((c.ja_tem_logo(2), c.ja_tem_logo(1)), (True, False))
        antes = c.assinatura(2)
        Image.new('RGBA', (60, 40), 'blue').save(self.trabalho / 'logo da casa.png')
        self.assertNotEqual(self.c().assinatura(2), antes)

    def test_recorte_que_veio_com_fundo_avisa(self):
        self.controle(opaco=['2'])
        self.cartao('<img src="{{recorte}}">')
        d = self.ler('carrossel.json')
        d['cartoes'][1]['recorte'] = True
        gravar(self.pasta / 'carrossel.json', d)
        self.assertIn('veio com fundo', self.gerar(cartoes='2')[1])
        self.controle(furado=['2'])
        self.assertIn('meio transparente', self.gerar(cartoes='2', ajuste='opaco')[1])
        d['cartoes'][1]['recorte'] = False
        gravar(self.pasta / 'carrossel.json', d)
        self.assertIn('ponha "recorte": true', self.gerar(cartoes='2')[1])

    def test_recorte_ruim_e_pedido_de_novo_sozinho(self):
        self.controle(furado_uma_vez=['2'])
        self.cartao('<img src="{{recorte}}"><h1>Em código</h1>')
        d = self.ler('carrossel.json')
        d['cartoes'][1]['recorte'] = True
        gravar(self.pasta / 'carrossel.json', d)
        rc, s = self.gerar(cartoes='2')
        self.assertEqual((rc, 'ATENCAO cartao 2' in s, len(self.chamadas())), (0, False, 2), s)
        self.assertIn('a tentativa anterior saiu com defeito', self.chamadas()[-1]['pedido'])
        self.controle(furado=['2'])                                                     # ruim nas duas: fica a primeira, e os dois avisos aparecem
        (self.pasta / 'cartoes' / '02.html').write_text('<meta charset="utf-8"><h1>Em código</h1><img src="{{recorte}}" style="position:absolute;inset:0;width:900px;height:900px">', encoding='utf-8')
        s = self.gerar(cartoes='2', ajuste='mais alto')[1]
        self.assertIn('meio transparente', s)
        self.assertIn('ha algo na frente do texto', s)

    def test_texto_trocado_no_html_segura_a_aprovacao(self):
        self.cartao('<h1 style="text-transform:uppercase">Em <em>código</em></h1><p>texto da peça</p>')
        self.assertNotIn('DIVERGENCIA', self.gerar()[1])                                # texto a mais, da interface, pode
        f = self.pasta / 'cartoes' / '02.html'
        f.write_text(f.read_text(encoding='utf-8').replace('código', 'codigo'), encoding='utf-8')
        s = self.gerar()[1]
        self.assertIn('DIVERGENCIA cartao 2: esperado "código", na imagem "codigo"', s)
        self.assertIn('acerte cartoes/NN.html', s)
        with self.assertRaisesRegex(Erro, 'codigo'):
            calado(carrossel.aprovar, self.c(), 'exemplo')
        self.assertNotIn('exemplo', self.c().aprovado())
        f.write_text(f.read_text(encoding='utf-8').replace('codigo', 'não código'), encoding='utf-8')       # palavra enfiada no meio inverte o sentido
        self.assertIn('a mais na imagem: "não"', self.gerar()[1])
        calado(carrossel.aprovar, self.c(), 'exemplo', conferi='olhei')
        self.assertEqual(self.c().diferencas(), {})                                     # o que foi olhado nao volta a travar...
        d = self.ler('carrossel.json')
        d['cartoes'][1]['titulo'] = 'Em outra'
        gravar(self.pasta / 'carrossel.json', d)
        self.assertIn(2, self.c().diferencas())                                         # ...enquanto o texto aprovado for o mesmo

    def test_trocar_a_fonte_com_o_mesmo_nome_refaz_e_mudar_o_lugar_do_recorte_nao_pede_imagem(self):
        fonte = self.trabalho / 'marca.ttf'
        shutil.copyfile(carrossel.FONTES / 'Poppins-Bold.ttf', fonte)
        self.cartao('<h1 style="font-family:Titulo">Em código</h1><img src="{{recorte}}">')
        self.json(self.perfil / 'sistema.json', letras={'arquivo_titulo': 'marca.ttf'})
        d = self.ler('carrossel.json')
        d['cartoes'][1].update(recorte=True, arranjo='objeto à direita')
        gravar(self.pasta / 'carrossel.json', d)
        self.gerar()
        antes = len(self.chamadas())
        d['cartoes'][1]['arranjo'] = 'objeto à esquerda'
        gravar(self.pasta / 'carrossel.json', d)
        shutil.copyfile(carrossel.FONTES / 'Poppins-Regular.ttf', fonte)
        self.gerar()
        self.assertEqual((len(self.chamadas()), self.ler()['02']), (antes, '02-v2.png'))

    def test_html_ja_pronto_nao_trava_o_receber_sem_navegador(self):
        self.cartao('<h1>Em código</h1>')
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'exemplo')
        self.assertFalse(self.c().mudou(2))
        (self.pasta / 'entrada').mkdir(exist_ok=True)
        Image.new('RGB', (1122, 1402), (15, 90, 90)).save(self.pasta / 'entrada' / '01.png')
        with mock.patch.dict(os.environ, {'CODEX_THREAD_ID': 'x'}), mock.patch.object(carrossel_arte, 'fotografar', side_effect=Erro('o navegador nao abre')):
            rc, s = calado(carrossel.receber, self.c())
        self.assertIn('01.png -> 01-v2.png', s)

    def test_dentro_do_codex_o_aviso_da_montagem_aparece(self):
        self.cartao('<h1>Em código</h1><img src="{{recorte}}" style="position:absolute;inset:0;width:900px;height:900px">')
        d = self.ler('carrossel.json')
        d['cartoes'][1]['recorte'] = True
        gravar(self.pasta / 'carrossel.json', d)
        (self.pasta / 'entrada').mkdir()
        solto = Image.new('RGBA', (900, 900))
        solto.paste((200, 90, 90, 255), (100, 100, 800, 800))
        solto.save(self.pasta / 'entrada' / '02-fundo.png')
        self.assertIn('ha algo na frente do texto', calado(carrossel.receber, self.c())[1])

    def test_mudar_o_css_ou_a_foto_que_o_html_usa_refaz_o_cartao(self):
        self.cartao('<link rel="stylesheet" href="marca.css"><h1>Em código</h1><img src="../foto%20um.png">')
        (self.pasta / 'cartoes' / 'marca.css').write_text('h1{color:red}')
        Image.new('RGB', (40, 40), 'red').save(self.pasta / 'foto um.png')
        self.gerar()
        self.assertEqual(self.ler()['02'], '02-v1.png')
        self.gerar()
        self.assertEqual(self.ler()['02'], '02-v1.png')
        (self.pasta / 'cartoes' / 'marca.css').write_text('h1{color:blue}')
        self.gerar()
        self.assertEqual(self.ler()['02'], '02-v2.png')
        Image.new('RGB', (40, 40), 'blue').save(self.pasta / 'foto um.png')
        self.gerar()
        self.assertEqual(self.ler()['02'], '02-v3.png')

    def test_cores_do_kit_se_leem_em_qualquer_marca(self):
        c = carrossel_arte.contraste
        for fundo, texto, forte in (('#F7F9FC', '#07122B', '#2F5BFF'), ('#0B0D08', '#F2F4EA', '#C2FF1F'), ('#FFF1DC', '#141310', '#FF5F14'),
                                    ('#FFFFFF', '#0B1220', '#0B2A5B'), ('#FFFFFF', '#222222', '#FFD400')):
            k = carrossel_arte.cores_do_kit({'fundo': fundo, 'texto': texto, 'destaque': forte})
            self.assertLess(c(k['tinta'], '#000000'), c(k['papel'], '#000000'))
            for a, b, minimo in (('no-claro', 'papel', 3), ('no-escuro', 'tinta', 4.5), ('sobre-claro', 'no-claro', 3), ('sobre-escuro', 'no-escuro', 3)):
                self.assertGreaterEqual(c(k[a], k[b]), minimo, (forte, a, b, k))
            self.assertGreaterEqual(c(k['sobre-destaque'], forte), 3, (forte, k))
        vazio = carrossel_arte.cores_do_kit({'fundo': '#FFFFFF', 'texto': '#111111', 'destaque': ''})
        self.assertGreater(c(vazio['destaque'], vazio['sobre-destaque']), 4.5)

    def test_texto_tampado_avisa_e_ainda_monta(self):
        self.cartao('<h1 style="position:absolute;top:200px;left:100px">Em código</h1><div class="tampa" style="position:absolute;inset:0;background:#ccc"></div>')
        rc, s = self.gerar(cartoes='2')
        self.assertEqual(rc, 0, s)
        self.assertIn('ha algo na frente do texto "Em código" (atras de tampa)', s)

    def test_texto_que_vaza_e_arquivo_de_fora(self):
        self.cartao('<div style="position:absolute;left:1000px;white-space:nowrap">passa da borda do cartao</div>')
        _, s = self.gerar()
        self.assertIn('passa da borda', s)
        Image.new('RGB', (10, 10)).save(self.tmp / 'fora.png')
        (self.pasta / 'cartoes' / '02.html').write_text(f'<img src="{(self.tmp / "fora.png").as_uri()}">', encoding='utf-8')
        _, s = self.gerar()
        self.assertIn('nao pode ser lido', s)


class Consertos(Caso):
    def atalho(self, destino, em):
        try:
            os.symlink(destino, em, target_is_directory=Path(destino).is_dir())
        except OSError:
            self.skipTest('sem link simbolico')

    def png(self, f, cor='blue'):
        f.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (1122, 1402), cor).save(f)
        return f

    def por_dentro(self):
        os.environ['CODEX_THREAD_ID'] = 'x'
        self.addCleanup(os.environ.pop, 'CODEX_THREAD_ID', None)

    def pronto(self):
        self.aprovado()
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'final')

    def test_01_direcoes_json_apontando_para_fora_nao_mexe_no_original(self):
        self.montar(direcoes=[{'nome': 'a', 'sistema': {}}])
        fora = self.png(self.tmp / 'original.png')
        (self.pasta / 'exemplos').mkdir()
        gravar(self.pasta / 'exemplos' / 'direcoes.json', {'1': {'arquivo': '../../../../../original.png', 'falta': True}})
        r, s = calado(carrossel.receber, self.c())
        self.assertEqual(r, 2, s)
        with Image.open(fora) as im:
            self.assertEqual(im.size, (1122, 1402))

    def test_02_perfil_que_e_atalho_nao_e_trocado_por_um_vazio(self):
        self.montar()
        real = self.tmp / 'guardado'
        self.perfil.rename(real)
        self.atalho(real, self.perfil)
        with self.assertRaisesRegex(Erro, 'link simbolico'):
            calado(carrossel.abrir_perfil, 'Ateliê Fio')
        self.assertIn('quem borda', (real / 'perfil.json').read_text(encoding='utf-8'))

    def test_03_nome_curto_nao_aceita_carrossel_atalho(self):
        self.montar()
        real = self.tmp / 'fora-do-trabalho'
        self.pasta.rename(real)
        self.atalho(real, self.pasta)
        with self.assertRaisesRegex(Erro, 'link simbolico'):
            self.c()

    def test_04_codex_posto_na_pasta_atual_nao_e_o_escolhido(self):
        nome = 'codex.cmd' if os.name == 'nt' else 'codex'
        for d in (self.trabalho, self.tmp / 'bin'):
            d.mkdir(exist_ok=True)
            (d / nome).write_text('x')
            (d / nome).chmod(0o755)
        os.environ.pop('NEX_CODEX')
        with mock.patch.dict(os.environ, {'PATH': os.pathsep.join(['.', str(self.trabalho), str(self.tmp / 'bin')])}):
            self.assertEqual(Path(codex.achar()), self.tmp / 'bin' / nome)

    def test_05_pasta_de_letras_atalho_nao_grava_fora(self):
        self.montar()
        fora = self.tmp / 'letras'
        fora.mkdir()
        (self.pasta / 'cartoes').mkdir()
        self.atalho(fora, self.pasta / 'cartoes' / 'fontes')
        with self.assertRaisesRegex(Erro, 'link simbolico'):
            carrossel_arte.css(self.c().onde, {}, {'Titulo': self.casa / 'codex.py'})
        self.assertEqual(list(fora.iterdir()), [])

    def test_06_imagem_trocada_com_o_mesmo_nome_perde_o_sim_e_a_leitura(self):
        self.pronto()
        self.png(self.pasta / 'cartoes' / '01-v1.png', 'red')
        self.assertEqual(self.c().nao_lidos(), [1])
        with self.assertRaisesRegex(Erro, 'mudou depois da aprovacao'):
            calado(carrossel.entregar, self.c())

    def test_07_pedido_antigo_que_chega_tarde_entra_desatualizado(self):
        self.montar()
        self.por_dentro()
        self.gerar()
        d = self.ler('carrossel.json')
        d['cartoes'][0]['titulo'] = 'Titulo novo'
        gravar(self.pasta / 'carrossel.json', d)
        self.png(self.pasta / 'entrada' / '01.png')
        _, s = calado(carrossel.receber, self.c())
        self.assertIn('desatualizada', s)
        self.assertTrue(self.c().mudou(1))

    def test_08_voltar_mantem_a_assinatura_e_avisa(self):
        self.aprovado()
        d = self.ler('carrossel.json')
        d['cartoes'][2]['imagem'] = 'outra cena'
        gravar(self.pasta / 'carrossel.json', d)
        self.gerar(cartoes='3')
        antes = self.ler()['pedidos']['03-v1.png']
        _, s = calado(carrossel.voltar, self.c(), '3', '1')
        self.assertIn('outro pedido', s)
        self.assertEqual(self.ler()['pedidos']['03-v1.png'], antes)
        self.assertFalse(self.c().mudou(3))

    def test_08_voltar_no_html_com_texto_velho_fica_desatualizado(self):
        self.montar()
        (self.pasta / 'cartoes').mkdir()
        (self.pasta / 'cartoes' / '02.html').write_text('um')
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'modo': 'html', 'titulo': 'um'}
        gravar(self.pasta / 'carrossel.json', d)
        calado(self.c().instalar, 2, self.png(self.tmp / 'a.png'))
        (self.pasta / 'cartoes' / '02.html').write_text('dois')
        _, s = calado(carrossel.voltar, self.c(), '2', '1')
        self.assertIn('desatualizada', s)
        self.assertTrue(self.c().mudou(2))

    def test_09_fundo_de_html_desatualizado_nao_passa(self):
        self.montar()
        (self.pasta / 'cartoes').mkdir()
        (self.pasta / 'cartoes' / '02.html').write_text('um')
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'modo': 'html', 'imagem': 'linho'}
        gravar(self.pasta / 'carrossel.json', d)
        c = self.c()
        calado(c.instalar, 2, self.png(self.tmp / 'a.png'), fundo=True)
        calado(c.instalar, 2, self.tmp / 'a.png')
        self.assertFalse(self.c().velho(2))
        d['cartoes'][1]['imagem'] = 'seda'
        gravar(self.pasta / 'carrossel.json', d)
        self.assertTrue(self.c().velho(2))

    def test_10_direcao_mudada_depois_da_imagem_nao_e_escolhida(self):
        self.montar(direcoes=[{'nome': 'a', 'sistema': {}}])
        calado(carrossel.direcoes, self.c())
        d = self.ler('carrossel.json')
        d['direcoes'][0]['sistema'] = {'cores': {'fundo': '#000000'}}
        gravar(self.pasta / 'carrossel.json', d)
        with self.assertRaisesRegex(Erro, 'mudou depois'):
            calado(carrossel.escolher, self.c(), 1)

    def test_11_perfil_em_uso_por_outro_carrossel_espera(self):
        self.pronto()
        c = self.c()
        with carrossel._trava_perfil(c), self.assertRaisesRegex(Erro, 'gravando agora'):
            calado(carrossel.entregar, c)

    def test_12_so_a_capa_nao_aprova_o_exemplo_sem_o_cartao_longo(self):
        self.montar(exemplo=[])
        self.gerar(cartoes='1')
        with self.assertRaisesRegex(Erro, 'faltam os cartoes 3'):
            calado(carrossel.aprovar, self.c(), 'exemplo')

    def test_15_ajuste_que_falha_em_parte_diz_o_comando_so_dos_que_faltam(self):
        self.aprovado()
        self.controle(falhar=['3'])
        _, s = self.gerar(cartoes='1,3', ajuste='mais claro')
        self.assertIn('--cartoes 3 --ajuste "mais claro"', s)

    def test_16_o_mesmo_arquivo_serve_a_dois_cartoes(self):
        self.montar()
        for n in ('01', '03'):
            self.png(self.pasta / 'entrada' / f'{n}.png')
        calado(carrossel.receber, self.c())
        self.assertEqual((self.ler().get('01'), self.ler().get('03')), ('01-v1.png', '03-v1.png'))

    def test_17_receber_com_arquivo_ruim_devolve_erro_e_guarda_o_bom(self):
        self.montar()
        self.png(self.pasta / 'entrada' / '01.png')
        (self.pasta / 'entrada' / '03.png').write_text('nao e imagem')
        r, _ = calado(carrossel.receber, self.c())
        self.assertEqual((r, self.ler()['01']), (2, '01-v1.png'))

    def test_18_direcao_ja_salva_nao_e_pedida_de_novo(self):
        self.montar(direcoes=[{'nome': 'a', 'sistema': {}}])
        self.por_dentro()
        calado(carrossel.direcoes, self.c())
        self.png(self.pasta / 'exemplos' / 'direcao-1.png')
        _, s = calado(carrossel.direcoes, self.c())
        self.assertNotIn('direcao 1: pedido', s)
        self.assertNotIn('falta', self.ler('exemplos/direcoes.json')['1'])

    def test_19_com_o_limite_nao_ha_leitura(self):
        self.aprovado()
        lidas = len(self.chamadas(imagem=False))
        self.controle(limite=['4'])
        with self.assertRaisesRegex(Erro, 'limite do plano'):
            self.gerar()
        self.assertEqual(len(self.chamadas(imagem=False)), lidas)

    def test_20_imagem_pronta_no_estouro_do_prazo_vale(self):
        self.controle(demora=['1'])
        with mock.patch.object(codex, 'PRAZO', 5):
            codex.gerar(os.environ['NEX_CODEX'], 'o cartão 1 de 2', [], self.tmp / 'saida.png')
        self.assertTrue((self.tmp / 'saida.png').is_file())
        self.assertEqual(len(self.chamadas()), 1)

    def test_21_folha_velha_e_refeita_e_nao_aprova(self):
        self.aprovado()
        self.gerar()
        Image.new('RGBA', (300, 100), 'green').save(self.perfil / 'referencias' / 'logo.png')
        self.json(self.perfil / 'sistema.json', assinatura={'arquivo': 'referencias/logo.png'})
        with self.assertRaisesRegex(Erro, 'folha estava velha'):
            calado(carrossel.aprovar, self.c(), 'final')
        calado(carrossel.aprovar, self.c(), 'final')

    def test_22_entrega_interrompida_pode_ser_retomada(self):
        self.pronto()
        copiar, feitas = shutil.copyfile, []

        def cai(a, b):
            if feitas:
                raise KeyboardInterrupt
            feitas.append(1)
            return copiar(a, b)

        with mock.patch.object(carrossel.shutil, 'copyfile', cai), self.assertRaises(KeyboardInterrupt):
            calado(carrossel.entregar, self.c())
        (self.pasta / 'entrega' / '01.jpg').stat()
        calado(carrossel.entregar, self.c())
        self.assertEqual(self.ler('aprovado.json')['pendente'], {})

    def test_23_barra_ordem_da_lista_e_acento_decomposto(self):
        self.assertTrue(carrossel.comparar(['10 / 20'], '10 20'))
        itens = ['1. um', '2. dois']
        self.assertEqual(carrossel.comparar(itens, '2. dois\n1. um', itens), ['os itens da lista sairam fora de ordem'])
        self.assertEqual(carrossel.comparar(['T', *itens], '— 1. um\n— 2. dois\nT', itens), [])
        self.assertEqual(carrossel.comparar(['P\u00e3o'], 'Pa\u0303o'), [])

    def test_24_console_sem_o_caractere_nao_derruba(self):
        r = subprocess.run([sys.executable, '-c', 'from nexmotor.util import diga; diga("ok \\U0001F600")'], cwd=RAIZ / 'motor',
                           env={**os.environ, 'PYTHONIOENCODING': 'cp1252', 'PYTHONUTF8': '0'}, capture_output=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, b'ok ?'))

    def test_25_png_transparente_com_perfil_de_cor_fica_branco(self):
        from PIL import ImageCms
        icc = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
        Image.new('RGBA', (300, 300), (0, 0, 0, 0)).save(self.tmp / 't.png', icc_profile=icc)
        self.assertEqual(carrossel_arte.abrir(self.tmp / 't.png').getpixel((5, 5)), (255, 255, 255))

    def test_26_variavel_vazia_do_codex_ja_vale(self):
        with mock.patch.dict(os.environ, {'CODEX_CI': ''}):
            self.assertTrue(codex.por_dentro())

    def test_r2_01_comando_aberto_antes_nao_apaga_versao_do_outro(self):
        self.montar()
        velho = self.c()
        calado(self.c().instalar, 1, self.png(self.tmp / 'a.png'))
        with carrossel._trava(velho):
            self.assertEqual(velho.atual.get('01'), '01-v1.png')

    def test_r2_02_trocar_de_direcao_guarda_a_cena_editada_a_mao(self):
        self.montar(direcoes=[{'nome': 'a', 'imagem': 'cena a', 'sistema': {}}, {'nome': 'b', 'arranjo': 'na base', 'sistema': {}}])
        calado(carrossel.direcoes, self.c())
        calado(carrossel.escolher, self.c(), 1)
        d = self.ler('carrossel.json')
        d['cartoes'][0]['imagem'] = 'minha cena'
        gravar(self.pasta / 'carrossel.json', d)
        calado(carrossel.direcoes, self.c())
        calado(carrossel.escolher, self.c(), 2)
        self.assertEqual(self.ler('carrossel.json')['cartoes'][0]['imagem'], 'minha cena')

    def test_r2_04_txt_antigo_nao_vale_para_outro_cartao_recebido(self):
        self.montar()
        self.por_dentro()
        self.png(self.pasta / 'entrada' / '01.png')
        calado(carrossel.receber, self.c())
        (self.pasta / 'entrada' / '01.txt').write_text('Seu ponto está torto?', encoding='utf-8')
        self.png(self.pasta / 'cartoes' / '01-v1.png', 'red')
        self.png(self.pasta / 'entrada' / '03.png', 'green')
        calado(carrossel.receber, self.c())
        self.assertIn(1, self.c().nao_lidos())

    def test_r2_06_perfil_ocupado_nao_deixa_exemplo_aprovado_pela_metade(self):
        self.montar()
        self.gerar()
        c = self.c()
        with carrossel._trava_perfil(c), self.assertRaisesRegex(Erro, 'gravando agora'):
            calado(carrossel.aprovar, c, 'exemplo')
        self.assertFalse(c.aprovado().get('exemplo'))

    def test_r2_07_txt_atalho_e_imagem_de_fora_sao_recusados(self):
        self.montar(direcoes=[{'nome': 'a', 'sistema': {}}])
        self.png(self.tmp / 'fora.png')
        (self.tmp / 'fora.txt').write_text('x')
        for d in ('entrada', 'exemplos'):
            (self.pasta / d).mkdir()
        gravar(self.pasta / 'exemplos' / 'direcoes.json', {'1': {'arquivo': '../../../../../fora.png', 'pedido': 'x'}})
        _, s = calado(carrossel._folha_direcoes, self.c(), self.ler('exemplos/direcoes.json'))
        self.assertIn('ATENCAO', s)
        self.atalho(self.tmp / 'fora.txt', self.pasta / 'entrada' / '01.txt')
        self.por_dentro()
        with self.assertRaisesRegex(Erro, 'link simbolico'):
            self.gerar()

    def test_r2_08_repetir_direcoes_depois_de_escolher_nao_gera_de_novo(self):
        self.montar(direcoes=[{'nome': 'a', 'sistema': {'cores': {'fundo': '#FAFAFA'}}},
                              {'nome': 'b', 'sistema': {'elemento': 'risco'}}])
        calado(carrossel.direcoes, self.c())
        calado(carrossel.escolher, self.c(), 1)
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'exemplo')
        antes = len(self.chamadas())
        calado(carrossel.direcoes, self.c())
        self.assertEqual(len(self.chamadas()), antes)
        calado(carrossel.escolher, self.c(), 2)

    def test_r2_09_voltar_em_cartao_pronto_com_titulo_velho_fica_desatualizado(self):
        self.montar()
        self.png(self.pasta / 'foto.png')
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'modo': 'pronto', 'titulo': 'um', 'anexos': ['foto.png']}
        gravar(self.pasta / 'carrossel.json', d)
        calado(self.c().montar_local, 2)
        d['cartoes'][1]['titulo'] = 'dois'
        gravar(self.pasta / 'carrossel.json', d)
        _, s = calado(carrossel.voltar, self.c(), '2', '1')
        self.assertIn('desatualizada', s)

    def test_r2_10_ajuste_de_fundo_feito_nao_e_recomendado_de_novo(self):
        self.montar()
        (self.pasta / 'cartoes').mkdir()
        (self.pasta / 'cartoes' / '03.html').write_text('x')
        d = self.ler('carrossel.json')
        d['cartoes'][2] = {'modo': 'html', 'imagem': 'linho'}
        gravar(self.pasta / 'carrossel.json', d)
        calado(self.c().instalar, 3, self.png(self.tmp / 'a.png', (35, 90, 90)), fundo=True)
        with mock.patch.object(carrossel.Carrossel, 'montar_html', side_effect=Erro('html quebrado')):
            _, s = self.gerar(cartoes='3', ajuste='mais claro')
        self.assertIn('ja foi ajustado', s)
        self.assertNotIn('--cartoes 3', s)

    def test_r2_11_receber_monta_o_html_que_e_o_cartao_mais_longo(self):
        self.montar(exemplo=[])
        (self.pasta / 'cartoes').mkdir()
        (self.pasta / 'cartoes' / '03.html').write_text('x')
        d = self.ler('carrossel.json')
        d['cartoes'][2].update(modo='html', imagem='linho')
        gravar(self.pasta / 'carrossel.json', d)
        self.png(self.pasta / 'entrada' / '03-fundo.png')
        with mock.patch.object(carrossel.Carrossel, 'montar_html', side_effect=Erro('montou')):
            _, s = calado(carrossel.receber, self.c())
        self.assertIn('montou', s)

    def test_r2_13_ordem_da_lista_nao_reaproveita_palavra_do_titulo(self):
        itens = ['café', 'chá']
        self.assertEqual(carrossel.comparar(['Escolha café', *itens], 'Escolha café\nchá\ncafé', itens), ['os itens da lista sairam fora de ordem'])

    def test_r2_14_transparencia_em_trns_fica_branca(self):
        Image.new('RGB', (300, 300), (0, 0, 0)).save(self.tmp / 't.png', transparency=(0, 0, 0))
        self.assertEqual(carrossel_arte.abrir(self.tmp / 't.png').getpixel((5, 5)), (255, 255, 255))


class TerceiraRevisao(Caso):
    png, por_dentro = Consertos.png, Consertos.por_dentro

    def test_r3_01_imagem_do_modo_antigo_nao_vira_fundo(self):
        self.aprovado()
        self.por_dentro()
        self.gerar()
        self.png(self.pasta / 'entrada' / '02.png')
        calado(carrossel.receber, self.c())
        d = self.ler('carrossel.json')
        d['cartoes'][1].update(modo='html', imagem='linho')
        gravar(self.pasta / 'carrossel.json', d)
        (self.pasta / 'cartoes' / '02.html').write_text('<p>oi</p>', encoding='utf-8')
        calado(carrossel.receber, self.c())
        self.assertNotIn('02', self.ler().get('fundo', {}))

    def test_r3_02_entregar_conta_os_cartoes_depois_da_trava(self):
        self.aprovado()
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'final')
        velho = self.c()
        velho.dados['cartoes'].pop()                                   # como se tivesse sido aberto antes de o quarto existir
        calado(carrossel.entregar, velho)
        self.assertTrue((self.pasta / 'entrega' / '04.jpg').is_file())

    def test_r3_03_trocar_a_direcao_pede_um_novo_sim(self):
        self.montar(direcoes=[{'nome': 'a', 'imagem': 'linho'}, {'nome': 'b', 'imagem': 'agulha'}])
        calado(carrossel.direcoes, self.c())
        calado(carrossel.escolher, self.c(), 1)
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'exemplo')
        self.assertTrue(self.c().aprovado()['exemplo'])
        _, s = calado(carrossel.escolher, self.c(), 2)
        self.assertIn('novo sim', s)
        _, s = self.gerar(cartoes='2')
        self.assertIn('so saem depois', s)

    def test_r3_04_sem_os_mestres_o_exemplo_nao_fica_aprovado(self):
        self.montar()
        self.gerar()
        with mock.patch.object(carrossel, '_copiar_mestre', side_effect=OSError('disco cheio')), self.assertRaises(OSError):
            calado(carrossel.aprovar, self.c(), 'exemplo')
        self.assertFalse(self.c().aprovado().get('exemplo'))

    def test_r3_05_a_leitura_ao_lado_e_so_da_imagem_de_entrada(self):
        self.montar()
        self.por_dentro()
        self.gerar()
        self.png(self.pasta / 'entrada' / '01.png')
        calado(carrossel.receber, self.c())
        (self.pasta / 'entrada' / '01.txt').write_text('Seu ponto está torto?', encoding='utf-8')
        calado(carrossel.gerar, self.c(), cartoes='1', ajuste='mais claro', api=True)
        geracao = self.pasta / 'geracao' / 'x'
        self.png(geracao / 'resultado.png', 'green')
        (geracao / 'pedido.json').write_text('{"item": "cartao-01"}', encoding='utf-8')
        _, s = calado(carrossel.receber, self.c())
        self.assertIn('confira com os proprios olhos', s)

    def test_r3_06_a_capa_pronta_nao_e_trocada_pela_previa(self):
        self.montar(direcoes=[{'nome': 'a', 'imagem': 'linho'}])
        self.png(self.trabalho / 'foto.png', 'green')
        d = self.ler('carrossel.json')
        d['cartoes'][0].update(modo='pronto', anexos=[{'arquivo': 'foto.png', 'funcao': 'a capa'}])
        gravar(self.pasta / 'carrossel.json', d)
        calado(carrossel.direcoes, self.c())
        _, s = calado(carrossel.escolher, self.c(), 1)
        self.assertIn('rode gerar', s)
        self.gerar()
        with Image.open(self.pasta / 'cartoes' / self.ler()['01']) as im:
            self.assertEqual(im.convert('RGB').getpixel((9, 9)), (0, 128, 0))

    def test_r3_08_mudar_o_elemento_so_refaz_quem_o_recebe(self):
        self.aprovado()
        self.gerar()
        self.json(self.perfil / 'sistema.json', elemento='contorno do que falta')
        self.assertEqual([self.c().mudou(i) for i in (1, 2, 3, 4)], [True, False, False, False])

    def test_r3_09_ordem_da_lista_com_titulo_dentro_do_texto(self):
        ruins = carrossel.comparar(['Café', 'Café com leite', 'leite', 'chá'], 'Café com leite\nCafé\nchá\nleite', ['leite', 'chá'])
        self.assertTrue([x for x in ruins if 'fora de ordem' in x])

    def test_r3_10_o_429_do_titulo_nao_e_recusa(self):
        self.assertFalse(codex._cheio('user\nTítulo: "HTTP 429"\nfalhou', 'Título: "HTTP 429"'))
        self.assertTrue(codex._cheio('unexpected status 429 Too Many Requests', 'Título: "HTTP 429"'))

    def test_r3_12_texto_alternativo_guarda_a_pontuacao(self):
        self.aprovado()
        d = self.ler('carrossel.json')
        d['cartoes'][3].update(titulo='Oi...', alt='bastidor na mesa')
        gravar(self.pasta / 'carrossel.json', d)
        self.gerar()
        calado(carrossel.aprovar, self.c(), 'final')
        calado(carrossel.entregar, self.c())
        self.assertIn('4. bastidor na mesa. Texto: Oi...\n', (self.pasta / 'entrega' / 'texto-alternativo.txt').read_text(encoding='utf-8'))

    def test_o_logo_entra_onde_a_pessoa_escreveu(self):
        self.montar()
        for onde, quais in (('capa e último cartão', {1, 4}), ('último cartão', {4}), ('capa', {1}), ('todos', {1, 2, 3, 4}), ([1, 3], {1, 3}), ('2', {2})):
            self.json(self.perfil / 'sistema.json', assinatura={'arquivo': 'logo.png', 'onde': onde})
            self.assertEqual(self.c().com_logo(), quais, onde)

    def test_o_logo_vai_para_o_canto_pedido(self):
        Image.new('RGBA', (100, 50), 'red').save(self.tmp / 'l.png')
        base = Image.new('RGB', (1000, 1000), 'white')
        for canto, onde in (('', (95, 925)), ('embaixo à direita', (905, 925)), ('em cima à direita', (905, 75)), ('em cima à esquerda', (95, 75))):
            self.assertEqual(carrossel_arte.com_logo(base, self.tmp / 'l.png', 100, canto).getpixel(onde), (255, 0, 0), canto)

    def test_o_html_que_vem_depois_do_exemplo_nao_trava_o_exemplo(self):
        self.montar()
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'papel': 'miolo', 'titulo': 'Olhe o avesso', 'modo': 'html'}
        gravar(self.pasta / 'carrossel.json', d)
        rc, s = self.gerar()
        self.assertEqual(rc, 0, s)
        self.assertIn('falta o arquivo cartoes/02.html (so depois do exemplo)', s)
        calado(carrossel.aprovar, self.c(), 'exemplo')
        with self.assertRaisesRegex(Erro, 'cartoes/02.html'):
            self.gerar()

    def test_dentro_do_codex_o_navegador_e_testado_antes_de_pedir_imagem(self):
        self.montar(exemplo=[1, 2])
        d = self.ler('carrossel.json')
        d['cartoes'][1] = {'papel': 'miolo', 'titulo': 'Em código', 'modo': 'html', 'imagem': 'linho'}
        gravar(self.pasta / 'carrossel.json', d)
        (self.pasta / 'cartoes').mkdir(exist_ok=True)
        (self.pasta / 'cartoes' / '02.html').write_text('x')
        with mock.patch.dict(os.environ, {'CODEX_THREAD_ID': 'x'}), \
                mock.patch.object(carrossel_arte, 'fotografar', side_effect=Erro('o navegador nao abre')):
            for f in (lambda: self.gerar(), lambda: calado(carrossel.receber, self.c())):
                with self.assertRaisesRegex(Erro, 'navegador nao abre'):
                    f()
        self.assertFalse((self.pasta / 'pedidos').exists())

    def test_recorte_so_no_html(self):
        self.montar()
        d = self.ler('carrossel.json')
        d['cartoes'][0]['recorte'] = True
        gravar(self.pasta / 'carrossel.json', d)
        self.assertIn('"recorte" e do modo html', ' '.join(carrossel.conferir(self.c())[0]))

    def test_a_imagem_paga_so_entra_no_modo_em_que_foi_pedida(self):
        self.montar()
        calado(carrossel.gerar, self.c(), api=True)
        d = self.pasta / 'geracao' / '0001-cartao-01'
        d.mkdir(parents=True)
        gravar(d / 'pedido.json', {'item': 'cartao-01'})
        Image.new('RGB', (1122, 1402), 'blue').save(d / 'resultado.png')
        dados = self.ler('carrossel.json')
        Image.new('RGB', (1080, 1350), 'green').save(self.pasta / 'foto.png')
        dados['cartoes'][0] = {'papel': 'capa', 'titulo': 'Seu ponto está torto?', 'modo': 'pronto', 'anexos': [{'arquivo': 'foto.png', 'funcao': 'capa'}]}
        gravar(self.pasta / 'carrossel.json', dados)
        calado(carrossel.receber, self.c())
        with Image.open(self.pasta / 'cartoes' / self.ler()['01']) as im:
            self.assertEqual(im.getpixel((9, 9)), (0, 128, 0))
        with mock.patch.dict(os.environ, {'CODEX_THREAD_ID': 'x'}):
            _, s = calado(carrossel._portao, self.c())
        self.assertNotIn('esperando a imagem de: 1,', s)                  # o pedido velho da capa nao prende o exemplo

    def test_dentro_do_codex_diz_que_espera_a_imagem(self):
        self.montar()
        self.por_dentro()
        _, s = self.gerar()
        self.assertIn('esperando a imagem de: 1', s)
        self.assertNotIn('PARE', s)


if __name__ == '__main__':
    unittest.main()

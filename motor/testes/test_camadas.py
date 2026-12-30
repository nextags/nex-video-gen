"""A pessoa e a sala em camadas: enquadramento, recorte do corpo para o navegador, midia do estudio, ponto de partida e trava do rosto."""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from comum import Base, RAIZ, TEM_NUMPY, calado, ff
from test_sala import TEM_CV2, boneco

from nexmotor import anim, amostra, midia, pessoa as P
from nexmotor.util import Erro, gravar, ler, soma

MODULOS = anim.gsap() and anim.modulos('playwright')


class Planos(unittest.TestCase):
    # (w, h, W, H, rosto, olhos, corpo): deitada, de pe, longe, encostada na lateral
    CASOS = [(1920, 1080, 1080, 1920, [.44, .34, .21, .38], .447, [.1, .14, .9, 1]), (720, 1280, 1080, 1920, [.3, .25, .4, .25], .33, [.02, .1, .98, 1]),
             (3840, 2160, 1080, 1920, [.45, .25, .1, .18], .30, [.3, .2, .7, 1]), (1920, 1080, 1920, 1080, [.4, .3, .2, .36], .39, [.1, .1, .9, 1]),
             (1920, 1080, 1080, 1920, [.7, .3, .2, .36], .39, [.5, .1, 1, 1])]

    def test_o_corpo_sai_pelo_pe_e_a_filmagem_cobre_a_lateral_cortada(self):
        for w, h, W, H, rosto, olhos, corpo in self.CASOS:
            fora, _ = P.planos(w, h, W, H, rosto, olhos, corpo)
            for nome, (k, x, y) in fora.items():
                with self.subTest(caso=(w, h, W, H), plano=nome):
                    self.assertGreaterEqual(y + h * k, H - .6)
                    self.assertLessEqual(k, max(P.NITIDEZ * min(W, H) / 1080, W / w, H / h) + 1e-3)
                    if corpo[2] > .99:
                        self.assertGreaterEqual(x + w * k, W - .6)
            self.assertLessEqual(fora['aberto'][0], fora['medio'][0])
            self.assertLessEqual(fora['medio'][0], fora['perto'][0])

    def test_olhos_na_altura_certa_em_pe(self):
        for w, h, W, H, rosto, olhos, corpo in self.CASOS[:3]:
            fora, avisos = P.planos(w, h, W, H, rosto, olhos, corpo)
            k, _, y = fora['medio']
            self.assertTrue(.34 <= (olhos * h * k + y) / H <= .425, (w, h, (olhos * h * k + y) / H))
            self.assertEqual(avisos, [])

    def test_gravacao_que_acaba_no_rosto_avisa(self):
        self.assertTrue(P.planos(1920, 1080, 1080, 1920, [.4, .5, .2, .36], .62, [.1, .4, .9, 1])[1])


@unittest.skipUnless(TEM_NUMPY, 'a sala pede numpy')
class Camada(unittest.TestCase):
    def test_no_navegador_da_a_mesma_imagem_que_o_filme(self):
        import numpy as np
        S = P._peca('sala_pessoa')
        rgb, a, rosto = boneco(np)
        a = np.float32(sum(np.roll(a, (dy, dx), (0, 1)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9)              # borda macia
        yy, xx = np.mgrid[0:360, 0:640].astype(np.float32)
        fundo = np.dstack([.03 + .30 * xx / 640, .03 + .16 * xx / 640, .05 + .05 * yy / 360]).astype(np.float32)
        sala = S.Sala(fundo, {'luz': 'direita', 'medidas': {'grao': 0}, 'rosto': rosto}, (1.0, 0.0, 0.0))
        sala.preparar_camada(640, 360)
        cor = S.lin8(rgb)
        so = sala.camada(cor, a, rosto).astype(np.float32) / 255
        junto = so[..., :3] * so[..., 3:] + S.tela8(sala.atras) * (1 - so[..., 3:])
        certo = S.colar(cor, a, sala.atras, sala.luz, sala.ganho, rosto)
        borda = (a > .02) & (a < .98)
        self.assertLess(float(np.abs(junto - certo)[borda].mean()), .03)
        crua = S.tela8(S.iluminar(cor, a, sala.luz, sala.ganho, rosto)) * a[..., None] + S.tela8(sala.atras) * (1 - a[..., None])          # sem acertar o alfa
        self.assertLess(float(np.abs(junto - certo)[borda].mean()), float(np.abs(crua - certo)[borda].mean()))
        self.assertEqual(int(so[a < .001][..., 3].max() * 255), 0)

    @unittest.skipUnless(TEM_CV2, 'a mao pede OpenCV')
    def test_caixas_das_duas_maos(self):
        import numpy as np
        S, m = P._peca('sala_pessoa'), np.zeros((100, 200), np.float32)
        m[50:70, 20:60] = 1
        m[40:80, 120:180] = 1
        m[5:6, 5:7] = 1                                               # sujeira
        self.assertEqual(S.caixas_da_mao(m), [[.6, .4, .3, .4], [.1, .5, .2, .2]])
        self.assertEqual(S.caixas_da_mao(None), [])


def camadas_de_mentira(p, W=360, H=640, n=8):
    """um projeto com camadas prontas: corpo solido ate o pe, rosto conhecido"""
    d = p / 'pessoa' / 'camadas'
    (d / 'p').mkdir(parents=True)
    (d / 'sala').mkdir()
    ff('-f', 'lavfi', '-i', 'color=0x806050:s=640x360:r=30:d=1', '-frames:v', '1', '-vf',
       "format=rgba,geq=r=128:g=96:b=80:a='255*gt(gt(Y,216)*lt(abs(X-320),170)+lt(pow((X-320)/70,2)+pow((Y-150)/85,2),1),0)'", d / 'p' / '00001.png')
    from PIL import Image
    im = Image.open(d / 'p' / '00001.png')
    (d / 'p' / '00001.png').unlink()
    for i in range(n):
        im.save(d / 'p' / f'{i + 1:05d}.webp', quality=90)
    Image.new('RGB', (W, H), (30, 24, 20)).save(d / 'sala' / '00001.jpg')
    rosto, corpo = [.4, .2, .2, .42], [.23, .18, .77, 1]
    gravar(d / 'caixas.json', {'fps': 30, 'quadros': [{'rosto': rosto, 'maos': []}] * n})
    gravar(d / 'meta.json', {'fps': 30, 'n': n, 'w': 640, 'h': 360, 'pessoa': True, 'audio': False, 'fonte': 'v1', 'versao': 'v1', 'camadas': {
        'quadro': [W, H], 'planos': P.planos(640, 360, W, H, rosto, .32, corpo)[0], 'sala': 1, 'luz': 'direita', 'rosto': rosto, 'olho': .32, 'topo': .18,
        'encosta': [False, False], 'parede': [[.1] * 9] * 16}})
    return d


@unittest.skipUnless(TEM_NUMPY, 'as camadas de mentira pedem Pillow')
class NoEstudio(Base):
    def test_as_camadas_viram_a_midia_pessoa(self):
        p = self.projeto()
        web = p / 'estudio' / 'sobmedida' / 'web'
        (web / 'kit').mkdir(parents=True)
        self.assertFalse(midia.por_camadas(p, web))                       # sem camadas, nada muda
        self.assertFalse((web / 'midia').exists())
        camadas_de_mentira(p)
        self.assertTrue(midia.por_camadas(p, web))
        m = json.loads((web / 'midia' / 'midia.js').read_text(encoding='utf-8')[len('window.MIDIA='):-1])['pessoa']
        self.assertEqual((m['w'], m['n'], len(m['caixas'])), (640, 8, 8))
        self.assertTrue((web / 'kit' / 'lugar.js').exists() and (web / 'midia' / 'pessoa' / 'p' / '00008.webp').exists())

    def test_midia_pessoa_de_outra_origem_fica(self):
        p = self.projeto()
        web = p / 'estudio' / 'sobmedida' / 'web'
        gravar(web / 'midia' / 'pessoa' / 'meta.json', {'n': 1, 'fonte': 'outra'})
        camadas_de_mentira(p)
        feito, disse = calado(midia.por_camadas, p, web)
        self.assertFalse(feito)
        self.assertIn('AVISO', disse)
        self.assertEqual(ler(web / 'midia' / 'pessoa' / 'meta.json')['fonte'], 'outra')

    def test_recorte_na_resolucao_da_gravacao(self):
        ff('-f', 'lavfi', '-i', 'testsrc2=s=1920x1080:r=10:d=0.3', '-pix_fmt', 'yuv420p', self.tmp / 'v.mp4')
        (self.tmp / 'est' / 'web').mkdir(parents=True)
        calado(midia.preparar, self.tmp / 'est', self.tmp / 'v.mp4', 'eu')
        m = ler(self.tmp / 'est' / 'web' / 'midia' / 'eu' / 'meta.json')
        self.assertEqual((m['w'], m['h']), (1920, 1080))                  # era 1080 x 608

    def abrir(self, dur=.26):
        p = self.projeto(voz_dur=dur)
        camadas_de_mentira(p)
        with mock.patch.object(anim, 'exigir', lambda: None):
            _, disse = calado(anim.estudio_abrir, p, 'sobmedida')
        return p, p / 'estudio' / 'sobmedida' / 'web', disse

    @unittest.skipUnless(MODULOS, 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_abre_com_a_pessoa_na_sala(self):
        p, web, disse = self.abrir()
        self.assertIn('NEX.naSala', (web / 'cenas.js').read_text(encoding='utf-8'))
        self.assertIn('kit/lugar.js', (web / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('na sala', disse)
        (web / 'cenas.js').write_text('minha', encoding='utf-8')
        with mock.patch.object(anim, 'exigir', lambda: None):
            calado(anim.estudio_abrir, p, 'sobmedida')                    # abrir de novo nao mexe na cena escrita
        self.assertEqual((web / 'cenas.js').read_text(encoding='utf-8'), 'minha')

    @unittest.skipUnless(MODULOS, 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_sem_camadas_abre_em_branco(self):
        p = self.projeto(voz_dur=1)
        with mock.patch.object(anim, 'exigir', lambda: None):
            calado(anim.estudio_abrir, p, 'sobmedida')
        self.assertNotIn('naSala', (p / 'estudio' / 'sobmedida' / 'web' / 'cenas.js').read_text(encoding='utf-8'))

    @unittest.skipIf(os.environ.get('NEX_SEM_NAVEGADOR') or not MODULOS or not shutil.which('node'), 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_trava_do_rosto_e_do_pe(self):
        p, web, _ = self.abrir()
        (web / 'words.js').write_text('window.WORDS=[];', encoding='utf-8')
        (web / 'roteiro.js').write_text('window.ROTEIRO={duracao:2,falas:[]};', encoding='utf-8')
        cena = """NEX.cena('a', 0, 2, (raiz, tl) => {
          const sala = NEX.naSala(raiz, { camera: [{ t: 0, plano: 'aberto' }, { t: 1, plano: 'perto', lado: 1, d: 0 }] }), H = NEX.H;
          const caixa = (pai, y, a, b) => { const e = NEX.el('div', '', null, pai); e.style.cssText = `position:absolute;left:30%;width:40%;height:8%;top:${y * 100}%;background:#fff`;
            NEX.aoTempo(e, t => { e.style.visibility = t >= a && t < b ? '' : 'hidden'; }); };
          CENA });"""
        casos = {'': [], "caixa(sala.frente, .75, 0, 2); caixa(sala.atras, .4, 0, 2); caixa(sala.parede, .4, 0, 2);": [],                        # no peito e atras: pode
                 "caixa(sala.frente, .36, .4, .6);": ['cobre o rosto'], "caixa(raiz, .36, .4, .6);": ['cobre o rosto'],
                 "NEX.aoTempo(raiz, t => { if (t > .4 && t < .6) sala.corpo.style.transform += ' translateY(-120px)'; });": ['vazio no pe'],
                 "sala.palavra('oi', { t: 0, sai: .9 });": ['menos de 1 s']}
        for dentro, espera in casos.items():
            with self.subTest(cena=dentro):
                (web / 'cenas.js').write_text(cena.replace('CENA', dentro), encoding='utf-8')
                r = subprocess.run(['node', anim.SOB / 'render.mjs', 'stills', '0.1,0.5,1.5', self.tmp / 'fotos', '--tamanho', '360x640'], capture_output=True, text=True,
                                   cwd=web.parent, env=anim.ambiente(), timeout=120)
                self.assertEqual(r.returncode, 0, r.stderr[-600:])
                avisos = [x for x in (r.stdout + r.stderr).splitlines() if x.startswith('[nex]')]
                self.assertEqual(len(avisos), len(espera), avisos)
                for a, e in zip(avisos, espera):
                    self.assertIn(e, a)
                    self.assertIn('0:00.' if 'palavra' in a else '0:00.5', a)

    def fotos(self, cena, tempos, quadros=None, words='[]', dur=2):
        """as fotos de uma cena na sala: (avisos do rascunho, o que a cena disse, pasta)"""
        p, web, _ = self.abrir()
        if quadros:
            m = web / 'midia' / 'midia.js'
            d = json.loads(m.read_text(encoding='utf-8')[len('window.MIDIA='):-1])
            d['pessoa']['caixas'] = quadros
            m.write_text(f'window.MIDIA={json.dumps(d)};', encoding='utf-8')
        (web / 'words.js').write_text(f'window.WORDS={words};', encoding='utf-8')
        (web / 'roteiro.js').write_text('window.ROTEIRO={duracao:%s,falas:[]};' % dur, encoding='utf-8')
        (web / 'cenas.js').write_text(cena, encoding='utf-8')
        r = subprocess.run(['node', anim.SOB / 'render.mjs', 'stills', tempos, self.tmp / 'fotos', '--tamanho', '360x640'], capture_output=True, text=True,
                           cwd=web.parent, env=anim.ambiente(), timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        linhas = (r.stdout + r.stderr).splitlines()
        return [x for x in linhas if x.startswith('[nex]')], [x[len('[cena3d] '):] for x in linhas if x.startswith('[cena3d] ')], self.tmp / 'fotos'

    @unittest.skipIf(os.environ.get('NEX_SEM_NAVEGADOR') or not MODULOS or not shutil.which('node'), 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_a_legenda_fica_abaixo_do_queixo_mais_baixo(self):
        parado, baixo = {'rosto': [.4, .2, .2, .42], 'maos': []}, {'rosto': [.4, .27, .2, .42], 'maos': []}
        avisos, disse, _ = self.fotos("""NEX.opcoes({ legenda: true }); document.documentElement.style.setProperty('--legenda-tam', '20px');
          NEX.cena('a', 0, 2, raiz => { const sala = NEX.naSala(raiz, { camera: [{ t: 0, plano: 'medio' }], respira: 0 });
            NEX.aoQuadro(t => { const r = sala.onde(t).rosto; console.log('[cena3d] ' + JSON.stringify([t, document.getElementById('legenda').getBoundingClientRect().top, r[1] + r[3]])); }); });""",
                                      '0.05,0.15,0.22', [parado] * 4 + [baixo] * 2 + [parado] * 2, "[{w:'uma',s:0,e:1.9,line:0}]")
        self.assertEqual(avisos, [])                                                # antes: a legenda cobre o rosto
        medidas = [json.loads(x) for x in disse]
        alturas = {round(y, 1) for t, y, _ in medidas if t > 0}
        self.assertEqual(len(alturas), 1, 'a legenda nao pode pular de altura no meio')
        self.assertGreater(alturas.pop(), max(q for _, _, q in medidas))
        self.assertGreater(max(q for *_, q in medidas) - min(q for *_, q in medidas), 20)

    @unittest.skipIf(os.environ.get('NEX_SEM_NAVEGADOR') or not MODULOS or not shutil.which('node'), 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_palavra_na_parede_com_luz_da_cena_atras(self):
        cena = """NEX.cena('a', 0, 2, raiz => { const sala = NEX.naSala(raiz, { camera: [{ t: 0, plano: 'aberto' }] });
          const luz = NEX.el('div', '', null, sala.parede); luz.style.cssText = 'position:absolute;inset:0;background:rgb(172,158,142)';
          NEX.aoTempo(raiz, t => { luz.style.opacity = t >= 1 ? 1 : 0; });
          sala.palavra('clientes', { t: 0 }); });"""
        avisos, _, _ = self.fotos(cena, '0.7,1.5')
        self.assertEqual(len(avisos), 1, avisos)                                     # no escuro se le; quando a luz acende, a letra some
        self.assertIn('"clientes" quase nao se le', avisos[0])
        self.assertIn('0:01.5', avisos[0])
        self.assertNotIn('0:00.7', avisos[0])
        self.assertEqual(self.fotos_de_novo(cena.replace('172,158,142', '52,44,36')), [])

    def fotos_de_novo(self, cena):
        web = self.tmp / 'p' / 'estudio' / 'sobmedida' / 'web'
        (web / 'cenas.js').write_text(cena, encoding='utf-8')
        r = subprocess.run(['node', anim.SOB / 'render.mjs', 'stills', '0.7,1.5', self.tmp / 'fotos', '--tamanho', '360x640'], capture_output=True, text=True,
                           cwd=web.parent, env=anim.ambiente(), timeout=120)
        return [x for x in r.stdout.splitlines() if x.startswith('[nex]')]


SEM_NAVEGADOR = os.environ.get('NEX_SEM_NAVEGADOR') or not MODULOS or not shutil.which('node')


@unittest.skipUnless(TEM_NUMPY, 'pede numpy e Pillow')
class DozeAchados(Base):
    """os achados da revisao das camadas, na numeracao dela"""
    def setUp(self):
        super().setUp()
        self.p = self.projeto(voz_dur=.26)
        self.web = self.p / 'estudio' / 'sobmedida' / 'web'
        self.pj = SimpleNamespace(raiz=self.p, d=self.p / 'pessoa', longo=self.p / 'longo', fala=self.p / 'longo' / 'fala')
        self.a = SimpleNamespace(trecho=['ap:0:0.1'], modo=None, midia=None, trocar=False)

    def falsear(self, alvo=P, **nomes):
        for nome, falso in nomes.items():
            m = mock.patch.object(alvo, nome, falso)
            m.start()
            self.addCleanup(m.stop)

    def recorte_de_mentira(self, quadros=60, peso=10):
        self.pj.d.mkdir(exist_ok=True)
        self.vez = 'a'

        def bloco(pj, a, b, x, y, W, H, pasta):
            pasta.mkdir(parents=True, exist_ok=True)
            for k in range(y - x):
                (pasta / f'{k + 1:05d}.webp').write_bytes(self.vez.encode() * peso)
            gravar(pasta / 'dados.json', {'amostras': [], 'areas': [{'q': k, 'area': .3, 'caixa': [.2, .1, .8, 1]} for k in range(y - x)]})
        self.falsear(_base=lambda pj, a: {'w': 90, 'h': 160, 'quadros': quadros, 'emendas': [], 'chaves': ['c']}, recortar_bloco=bloco,
                     preparar_cenario=lambda *_a, **_k: {'nome': 'tema', 'n': 0})

    def fala_cortada(self, ordem=(1, 2)):
        gravar(self.pj.fala / 'montagem.json', [{'arquivo': 'v.mp4', 'inicio_final': 4 * i, 'fim_final': 4 * i + 4, 'fala': x} for i, x in enumerate(ordem)])
        gravar(self.pj.d / 'base.json', {'quadros': 8, 'chaves': [f'c{x}' for x in ordem], 'montagem': soma(self.pj.fala / 'montagem.json')})

    def abrir(self):
        self.falsear(anim, exigir=lambda: None)
        return calado(anim.estudio_abrir, self.p, 'sobmedida')[1]

    # ------------------------------------------------ apagar e sobrescrever
    def test_01_o_recorte_nao_apaga_o_que_nao_fez(self):
        self.recorte_de_mentira()
        calado(P.recortar, self.pj, self.a)
        bloco = next(x for x in (self.pj.d / 'recorte').iterdir())
        fora = self.tmp / 'minhas-coisas'
        (self.pj.d / 'recorte').rename(fora)
        (fora / bloco.name / 'dados.json').unlink()
        (fora / bloco.name / 'notas.txt').write_text('minhas')
        (self.pj.d / 'recorte').symlink_to(fora, target_is_directory=True)
        with self.assertRaisesRegex(Erro, 'link simbolico|fora do projeto'):
            calado(P.recortar, self.pj, self.a)
        self.assertEqual((fora / bloco.name / 'notas.txt').read_text(), 'minhas')
        (self.pj.d / 'recorte').unlink()
        fora.rename(self.pj.d / 'recorte')                                 # a mesma pasta, agora dentro do projeto: refaz e as notas ficam
        calado(P.recortar, self.pj, self.a)
        self.assertEqual((bloco / 'notas.txt').read_text(), 'minhas')
        self.assertTrue((bloco / 'dados.json').exists())

    def test_02_catalogo_nao_segue_link_nem_perde_edicao(self):
        camadas_de_mentira(self.p)
        fora = self.tmp / 'fora.js'
        fora.write_text('meu arquivo')
        (self.web / 'midia').mkdir(parents=True)
        for arq, grava in ((self.web / 'midia' / 'midia.js', lambda: midia.por_camadas(self.p, self.web)),
                           (self.pj.d / 'cenario_midia' / 'midia.js', lambda: P.recortar(self.pj, self.a, pasta=self.pj.d / 'cenario_midia'))):
            self.recorte_de_mentira()
            arq.parent.mkdir(exist_ok=True)
            arq.symlink_to(fora)
            with self.subTest(arq.parent.parent.name), self.assertRaisesRegex(Erro, 'link simbolico|fora do projeto'):
                calado(grava)
            self.assertEqual(fora.read_text(), 'meu arquivo')
            arq.unlink()
            arq.write_text('window.MIDIA={"pessoa":{"n":3}}; // ajustei a mao')
            calado(grava)
            self.assertIn('ajustei a mao', arq.with_name('midia-guardado-1.js').read_text())
            calado(grava)
            self.assertFalse(arq.with_name('midia-guardado-2.js').exists())       # o que o motor escreveu ele troca sem copiar

    @unittest.skipUnless(MODULOS, 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_03_camadas_de_um_corte_anterior_param_o_estudio_e_o_render(self):
        self.fala_cortada((1, 2))
        self.gerar()
        self.abrir()
        self.falsear(anim, _eventos_do_formato=lambda *a: None, rodar_texto=mock.Mock(side_effect=AssertionError('desenhou')))
        self.falsear(anim.voz, a_sincronizada=lambda *a: 'x')
        self.fala_cortada((2, 1))                                          # as mesmas falas, na outra ordem, com a mesma duracao
        for nome, faz in {'sinc': lambda: anim.estudio_sinc(self.p, 'sobmedida'), 'fotos': lambda: anim.estudio_fotos(self.p, 'sobmedida', '0.1'),
                          'render': lambda: anim.estudio_render(self.p, 'sobmedida', rascunho=True), 'amostra': lambda: amostra._mudo_estudio(self.p, 'sobmedida', 0, .1, None)}.items():
            with self.subTest(nome), self.assertRaisesRegex(Erro, 'corte anterior.*nex.py pessoa cenario <projeto> --camadas'):
                calado(faz)

    def test_03_montagem_nova_com_a_base_velha_tambem_conta(self):
        self.fala_cortada((1, 2))
        self.assertTrue(midia.corte_atual(self.p))
        gravar(self.pj.fala / 'montagem.json', [])
        self.assertIsNone(midia.corte_atual(self.p))

    @unittest.skipUnless(shutil.which('node'), 'sem node')
    def test_04_a_midia_do_importador_3d_continua(self):
        self.web.mkdir(parents=True)
        (self.web / 'index.html').write_text('<html></html>')
        ff('-f', 'lavfi', '-i', 'color=red@0.5:s=64x64:r=30:d=0.2,format=argb', '-c:v', 'qtrle', self.tmp / 'a.mov')
        for ident in ('logo', 'pessoa'):
            subprocess.run(['node', RAIZ / 'motores' / 'cena3d' / 'cena3d.mjs', 'video', self.web, self.tmp / 'a.mov', ident], check=True, capture_output=True)
            self.assertTrue(ler(self.web / 'midia' / ident / 'meta.json')['pessoa'])
        quadro = next((self.web / 'midia' / 'pessoa' / 'p').iterdir())
        antes = quadro.read_bytes()
        (self.web / 'midia' / 'logo' / 'meta.json').unlink()               # importada antes deste conserto
        (self.web / 'midia' / 'pessoa' / 'meta.json').unlink()
        camadas_de_mentira(self.p)
        self.assertFalse(calado(midia.por_camadas, self.p, self.web)[0])
        self.assertEqual(quadro.read_bytes(), antes)
        shutil.rmtree(self.web / 'midia' / 'pessoa')
        self.assertTrue(calado(midia.por_camadas, self.p, self.web)[0])
        m = json.loads((self.web / 'midia' / 'midia.js').read_text(encoding='utf-8')[len('window.MIDIA='):-1])
        self.assertEqual(sorted(m), ['logo', 'pessoa'])
        self.assertTrue(m['pessoa']['camadas'])

    # ------------------------------------------------ relogio e rotacao
    def test_05_taxa_variavel_nao_congela(self):
        ff('-f', 'lavfi', '-i', 'testsrc2=s=160x90:r=60:d=4', '-vf', "select='if(lt(t,2),not(mod(n,2)),1)'", '-fps_mode', 'vfr', '-pix_fmt', 'yuv420p', self.tmp / 'v.mp4')
        masc = []

        def recorta(video, saida):
            masc.append(midia.info(video))
            ff('-i', video, '-vf', 'format=gray,format=yuv420p', saida)
        self.web.mkdir(parents=True)
        self.falsear(midia, _mascara=recorta)
        calado(midia.preparar, self.p, self.tmp / 'v.mp4', 'eu', recorte=True)
        m = ler(self.web / 'midia' / 'eu' / 'meta.json')
        self.assertAlmostEqual(m['n'] / m['fps'], 4, delta=.1)
        self.assertEqual(len(list((self.web / 'midia' / 'eu' / 'p').iterdir())), m['n'])
        self.assertAlmostEqual(masc[0]['fps'], m['fps'], delta=.01)

    def test_06_o_recortador_recebe_o_video_ja_girado(self):
        ff('-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=10:d=1', '-pix_fmt', 'yuv420p', self.tmp / 'h.mov')
        ff('-display_rotation', '90', '-i', self.tmp / 'h.mov', '-c', 'copy', self.tmp / 'v.mov')
        visto = []

        def recorta(video, saida):
            r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height:stream_side_data=rotation', '-of', 'json', video], capture_output=True)
            visto.append(json.loads(r.stdout)['streams'][0])
            ff('-i', video, saida)
        self.web.mkdir(parents=True)
        self.falsear(midia, _mascara=recorta)
        calado(midia.preparar, self.p, self.tmp / 'v.mov', 'eu', recorte=True)
        self.assertEqual((visto[0]['width'], visto[0]['height'], visto[0].get('side_data_list')), (180, 320, None))

    # ------------------------------------------------ a geracao inteira, com a pessoa de mentira
    def gerar(self, rosto=(.4, .2, .2, .42), formato=None, **op):
        """roda P.camadas com o calculo da imagem trocado por um quadro liso"""
        import numpy as np
        rgba = np.zeros((90, 160, 4), np.uint8)
        rgba[20:, 40:120] = (90, 70, 60, 255)
        b = {'w': 160, 'h': 90, 'quadros': 3, 'emendas': [], 'chaves': ['c']}

        def recortar(pj, a, cenas, pasta, **_):
            (pasta / 'tudo' / 'p').mkdir(parents=True, exist_ok=True)
            for i in range(3):
                P.webp(pasta / 'tudo' / 'p' / f'{i + 1:05d}.webp', rgba)
            gravar(pasta / 'tudo' / 'pessoa.json', {'versao': 'sem' if getattr(a, 'sem_objetos', False) else 'com'})

        def cenario(pj, a, b, W, H, dest, lugar):
            dest.mkdir(parents=True, exist_ok=True)
            np.save(dest / 'fundo.npy', np.full((H, W, 3), .05, np.float16))
            return {'n': 1, 'versao': 'v', 'luz': 'direita', 'cor_luz': '#d8bca4', 'medidas': {'grao': 0}, 'rosto': None}

        def filme(n, base, rec, rostos, muros, sala, cortes, conta, camada):
            conta['maos'] = {}
            for i in range(n):
                camada(i, rec(i))
                yield i
        self.falsear(_base=lambda pj, a: b, recortar=recortar, preparar_cenario=cenario, onde_ela_esta=lambda pj, b: (rosto and list(rosto), [.25, .2, .75, 1]),
                     rostos_no_tempo=lambda *a: [rosto and {'r': list(rosto)}] * 3, _muros=lambda *a: None, quadros_de=lambda *a, **k: iter(()))
        S = P._peca('sala_pessoa')
        self.falsear(S, filme=filme)
        self.falsear(_peca=lambda nome: S)
        self.pj.d.mkdir(exist_ok=True)
        disse = calado(P.camadas, self.pj, SimpleNamespace(**{'formato': formato, 'trocar': False, **op}))[1]
        return ler(self.pj.d / 'camadas' / 'meta.json'), disse

    @unittest.skipIf(SEM_NAVEGADOR, 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_07_sem_rosto_o_estudio_abre(self):
        m, disse = self.gerar(rosto=None)
        self.assertEqual(len(m['camadas']['rosto']), 4)
        self.assertIn('nao achei o rosto', disse)
        self.abrir()
        r = subprocess.run(['node', anim.SOB / 'render.mjs', 'stills', '0.05', self.tmp / 'f', '--tamanho', '1080x1920'], capture_output=True, text=True, cwd=self.web.parent,
                           env=anim.ambiente(), timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        self.assertNotIn('rosto', r.stdout + r.stderr)

    def test_08_mudar_o_recorte_refaz_as_camadas(self):
        com = self.gerar()[0]['versao']
        self.assertIn('ja estao prontas', self.gerar()[1])
        self.assertNotEqual(self.gerar(sem_objetos=True)[0]['versao'], com)

    def test_09_o_quadro_e_o_do_perfil(self):
        for prop, quadro in {'1:1': [1080, 1080], '4:5': [1080, 1350], '16:9': [1920, 1080]}.items():
            gravar(self.p / 'brief.json', {**ler(self.p / 'brief.json'), 'perfil': {'proporcao': prop}})
            self.assertEqual(self.gerar()[0]['camadas']['quadro'], quadro)
        self.assertEqual(self.gerar(formato='9:16')[0]['camadas']['quadro'], [1080, 1920])       # o pedido manda

    # ------------------------------------------------ disco, fora do Mac e estudio ja aberto
    def test_10_diz_quanto_ocupa_e_para_se_nao_couber(self):
        self.recorte_de_mentira(quadros=1200, peso=1000)
        cheio = lambda livre: mock.patch.object(P.shutil, 'disk_usage', lambda _: SimpleNamespace(free=livre))      # noqa: E731
        cena = [{'cena': 'tudo', 'midia': 'tudo', 'de': 0, 'ate': 1200, 'modo': 'recorte'}]
        with cheio(500_000), self.assertRaisesRegex(Erro, 'disco tem 1 MB livres'):
            calado(P.recortar, self.pj, self.a, cena, self.pj.d / 'cenario_midia')
        self.assertEqual(len([x for x in (self.pj.d / 'recorte').iterdir() if not x.name.startswith('.')]), 1)      # so o pedaco que serviu de medida
        with cheio(50_000_000):
            disse = calado(P.recortar, self.pj, self.a, cena, self.pj.d / 'cenario_midia', depois=1.3)[1]
        self.assertEqual(disse.count('disco:'), 1)
        self.assertIn('ha 50 MB livres', disse)

    def test_11_sem_onnxruntime_diz_o_que_instalar(self):
        ff('-f', 'lavfi', '-i', 'testsrc2=s=64x64:r=30:d=0.2', '-pix_fmt', 'yuv420p', self.pj.raiz / 'x.mp4')
        self.pj.d.mkdir()
        shutil.move(self.pj.raiz / 'x.mp4', self.pj.d / 'base.mp4')
        self.falsear(olho=lambda: None, analisar_video=lambda *a: None)
        R = P._peca('recorte_pessoa')
        self.falsear(_peca=lambda nome: R)
        faz = lambda: calado(P.recortar_bloco, self.pj, SimpleNamespace(), {'quadros': 6}, 0, 6, 64, 64, self.tmp / 'b')      # noqa: E731
        with mock.patch.dict(os.environ), mock.patch.dict('sys.modules', {'onnxruntime': None}):
            os.environ.pop('NEX_RECORTADOR', None)
            with self.assertRaisesRegex(Erro, 'pip install onnxruntime'):
                faz()
            self.falsear(R, Onnx=mock.Mock(side_effect=OSError('sem rede')))
            with self.assertRaisesRegex(Erro, 'nao consegui baixar o modelo.*sem rede'):
                faz()

    @unittest.skipUnless(MODULOS, 'sem os motores preparados (nex.py preparar, ou NODE_PATH)')
    def test_trocar_passa_por_cima_do_quadro_que_a_pessoa_consertou(self):
        self.abrir()
        self.gerar()
        meu = self.web / 'midia' / 'pessoa' / 'p' / '00002.webp'
        meu.unlink()                                                       # e o mesmo arquivo das camadas: troca, nao escreve por cima
        meu.write_bytes(b'minha')
        with self.assertRaisesRegex(Erro, 'passe --trocar'):
            self.gerar(sem_objetos=True)
        self.assertEqual(meu.read_bytes(), b'minha')
        self.gerar(sem_objetos=True, trocar=True)                          # antes: parava de novo, pedindo o --trocar que ja veio
        self.assertNotEqual(meu.read_bytes(), b'minha')

    def test_12_estudio_ja_aberto_diz_as_linhas_que_faltam(self):
        self.abrir()
        pagina, cenas = self.web / 'index.html', self.web / 'cenas.js'
        (self.web / 'kit' / 'lugar.js').unlink()                           # aberto antes desta peca existir
        antes = pagina.read_text(encoding='utf-8'), cenas.read_text(encoding='utf-8')
        disse = self.gerar()[1]
        self.assertIn('<script src="kit/lugar.js"></script>', disse)
        self.assertIn('<script src="kit/nucleo.js"></script>', disse)
        self.assertEqual((pagina.read_text(encoding='utf-8'), cenas.read_text(encoding='utf-8')), antes)
        falta = [x.strip() for x in disse.splitlines() if x.strip().startswith('<')]
        pagina.write_text(antes[0].replace('<script src="cenas.js">', '\n'.join(falta) + '\n<script src="cenas.js">'), encoding='utf-8')
        self.assertEqual(midia.falta_na_pagina(self.web), [])
        shutil.rmtree(self.web / 'midia' / 'pessoa')
        gravar(self.web / 'midia' / 'pessoa' / 'meta.json', {'n': 1})      # outra midia com o nome: nao levou, entao nao diz que levou
        self.assertNotIn('recebeu as camadas', self.gerar()[1])
        if not SEM_NAVEGADOR:
            shutil.rmtree(self.web / 'midia' / 'pessoa')
            calado(midia.por_camadas, self.p, self.web)
            (self.web / 'kit' / 'kit.css').write_text('.nx-quadro{position:absolute}.nx-midia{position:absolute}')       # um kit.css antigo
            cenas.write_text("NEX.cena('a', 0, 2, raiz => { const s = NEX.naSala(raiz); if (getComputedStyle(s.frente).position !== 'absolute') throw new Error('sem estilo'); });", encoding='utf-8')
            r = subprocess.run(['node', anim.SOB / 'render.mjs', 'stills', '0.05', self.tmp / 'f', '--tamanho', '1080x1920'], capture_output=True, text=True, cwd=self.web.parent,
                               env=anim.ambiente(), timeout=120)
            self.assertEqual((r.returncode, '[err]' in r.stdout + r.stderr), (0, False), (r.stdout + r.stderr)[-400:])


if __name__ == '__main__':
    unittest.main()

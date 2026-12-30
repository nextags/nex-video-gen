"""Pessoa gravada: corpo encostando nas laterais, a escolha do palco e o lugar atras dela."""
import json
import shutil
import subprocess
import unittest
from types import SimpleNamespace

from comum import Base, RAIZ, TEM_NUMPY, calado

from nexmotor import pessoa as P
from nexmotor.util import Erro, gravar


class Laterais(unittest.TestCase):
    def test_medida(self):
        inteiro, esq, ambos = [.2, .1, .8, 1], [0, .1, .8, 1], [0, .1, 1, 1]
        self.assertEqual(P.encosta_nas_laterais([inteiro] * 20, 720), {'esquerda': False, 'direita': False})
        self.assertEqual(P.encosta_nas_laterais([esq] * 20, 720), {'esquerda': True, 'direita': False})
        self.assertEqual(P.encosta_nas_laterais([ambos] * 20, 720), {'esquerda': True, 'direita': True})
        # um quadro so (mao que passa) nao muda o enquadramento
        self.assertEqual(P.encosta_nas_laterais([inteiro] * 39 + [ambos], 720), {'esquerda': False, 'direita': False})
        self.assertEqual(P.encosta_nas_laterais([None, None], 720), {'esquerda': False, 'direita': False})

    def test_resultado_da_analise(self):
        r = P.resumo_pessoa([], [{'caixa': [0, .1, .7, 1]}] * 10, 720, 1280)
        self.assertEqual(r['encosta'], {'esquerda': True, 'direita': False})

    @unittest.skipUnless(shutil.which('node'), 'sem node')
    def test_palco(self):
        js = ("global.window={};require(%s);const e=window.PALCO.encaixe,m=(a,b)=>({encosta:{esquerda:a,direita:b}});"
              "console.log(JSON.stringify([e(m(false,false),'recorte','centro'),e(m(true,false),'recorte','direita'),"
              "e(m(false,true),'recorte','centro'),e(m(true,true),'recorte','direita'),e(m(true,true),'cheia','centro')]))") % json.dumps(str(RAIZ / 'motores' / 'longo' / 'pessoa' / 'palco.js'))
        solto, esq, dir_, ambos, cheia = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(solto, {'modo': 'recorte', 'lugar': 'centro', 'borda': None})
        self.assertEqual(esq, {'modo': 'recorte', 'lugar': 'esquerda', 'borda': 'esquerda'})
        self.assertEqual(dir_['borda'], 'direita')
        self.assertEqual(ambos['modo'], 'moldura')
        self.assertEqual(cheia['modo'], 'cheia')

    @unittest.skipUnless(shutil.which('node'), 'sem node')
    def test_palco_com_lugar(self):
        js = ("global.window={};require(%s);const {encaixe:e,sala:s}=window.PALCO,m=(a,b)=>({encosta:{esquerda:a,direita:b},rosto:[.1,.2,.2,.2]});"
              "const cen={nome:'x',n:8};console.log(JSON.stringify([e(m(false,false),'recorte','centro',cen,true),e(m(true,true),'recorte','centro',cen,true),"
              "e(m(true,true),'recorte','centro',cen,false),e(m(false,false),'recorte','centro',{nome:'original',n:0},true),"
              "[{cenario:cen},{cenario:cen,modo:'cartao'},{cenario:{nome:'tema',n:0}},{}].map(p=>!!s(p))]))") % json.dumps(str(RAIZ / 'motores' / 'longo' / 'pessoa' / 'palco.js'))
        solto, cortada, em_pe, original, salas = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(solto['modo'], 'recorte')
        self.assertEqual((cortada['modo'], cortada['lugar']), ('cheia', 'esquerda'))      # corpo cortado dos dois lados: o quadro inteiro, sem moldura
        self.assertEqual(em_pe['modo'], 'moldura')
        self.assertEqual(original['modo'], 'cheia')                                       # fundo bom fica: nada e recortado
        self.assertEqual(salas, [True, False, False, False])


@unittest.skipUnless(TEM_NUMPY, 'o cenario pede numpy')
class Cenario(Base):
    def setUp(self):
        super().setUp()
        self.C = P._peca('cenario_pessoa')
        self.pj = SimpleNamespace(raiz=self.tmp, d=self.tmp / 'pessoa', longo=self.tmp / 'longo')
        self.pj.d.mkdir()
        self.pj.longo.mkdir()

    def escolha(self, **a):
        return calado(P.escolha_cenario, self.pj, SimpleNamespace(**a))[0]

    def test_o_padrao_entra_sozinho_e_o_pedido_fica_guardado(self):
        ficha, desfoque, escolhido = self.escolha()
        self.assertEqual((ficha['nome'], desfoque, escolhido), (self.C.catalogo()['padrao'], 1.0, False))
        self.assertFalse((self.pj.d / 'cenario.json').exists())
        gravar(self.pj.longo / 'estilo.json', {'pessoa': {'cenario': 'original', 'desfoque': 2}})
        self.assertEqual((self.escolha()[0]['nome'], self.escolha()[1]), ('original', 2.0))          # o canal manda no padrao
        self.escolha(cenario='tema')
        self.assertEqual(self.escolha()[0]['nome'], 'tema')                                          # e o pedido manda no canal
        for ruim in ({'cenario': 'nao-existe'}, {'desfoque': 9}, {'cores': 'azul'}):
            with self.assertRaises(Erro):
                self.escolha(**ruim)

    def test_catalogo_tem_arquivo_origem_e_licenca(self):
        cat = self.C.catalogo()
        for c in cat['cenarios']:
            self.assertTrue((self.C.PASTA / c['arquivo']).is_file())
            self.assertTrue(c['licenca'] and c['origem'] and c['luz'] in ('esquerda', 'direita'))
        self.assertIn(cat['padrao'], [c['nome'] for c in cat['cenarios']])

    def test_imagem_da_pessoa_e_copiada_para_o_projeto(self):
        from PIL import Image
        fora = self.tmp.parent / f'{self.tmp.name}-sala.png'
        self.addCleanup(fora.unlink, True)
        Image.linear_gradient('L').rotate(90).convert('RGB').resize((320, 180)).save(fora)
        ficha = self.escolha(cenario=str(fora))[0]
        self.assertIn(self.tmp, P.Path(ficha['arquivo']).parents)
        self.assertEqual(self.escolha()[0]['arquivo'], ficha['arquivo'])

    def test_laranja_manda_e_o_marinho_fica_no_canto(self):
        import numpy as np
        for rosto in ('esquerda', 'direita'):
            fundos, d = self.C.preparar(self.C.achar(), 480, 270, preto=.03, grao=2, luz_rosto=rosto, pele=.5)
            self.assertEqual((d['luz'], len(fundos)), (rosto, self.C.GRAOS))                          # a luz do lugar vem do lado que ilumina o rosto
            self.assertFalse(np.array_equal(fundos[0], fundos[1]))
            x = np.mean([f.astype(np.float32) for f in fundos], axis=0)
            x = x if rosto == 'esquerda' else x[:, ::-1]
            luz, meio, canto = x[:, :160].reshape(-1, 3), x[:, 200:290].reshape(-1, 3), x[60:210, 455:].mean(axis=(0, 1))
            quente = luz[luz.sum(1) >= np.percentile(luz.sum(1), 95)].mean(0)
            self.assertGreater(quente[0], quente[2] * 1.3)
            self.assertGreater(canto[2], canto[0])                                                    # azul-marinho: azul acima do verde, escuro
            self.assertGreater(canto[2] - canto[1], (canto[1] - canto[0]) * .5)
            self.assertLess(canto.max(), 80)
            self.assertLess(meio.mean(0)[2] - meio.mean(0)[0], 3)                                     # no meio o escuro e neutro, sem azul solto
            luma = x @ self.C.Y / 255
            self.assertLess(abs(float(np.percentile(luma, 1)) - .03), .02)                            # o preto e o da gravacao
            self.assertLess(float(np.median(luma)), .5 * .5 + .02)                                    # o rosto continua o mais claro

    def test_desfoque_esconde_o_desenho(self):
        import numpy as np
        borda = lambda d: float(np.abs(np.diff(self.C.preparar(self.C.achar(), 480, 270, d)[0][0].astype(int), axis=1)).mean())      # noqa: E731
        self.assertLess(borda(1), borda(0))
        self.assertLessEqual(borda(2), borda(1))


if __name__ == '__main__':
    unittest.main()

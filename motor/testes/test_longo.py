"""Motor do video longo. Precisa de numpy, ffmpeg e dos motores preparados (nex.py preparar, ou NODE_PATH com playwright e gsap).
Os testes com navegador desenham videos de poucos segundos; NEX_SEM_NAVEGADOR=1 os pula."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from comum import RAIZ

from nexmotor import longo
from nexmotor import som
from nexmotor.util import Erro, gravar, rodar

CENA = """CENAS['%s'] = (raiz, c) => {
  const t = NEX.el('h1', null, c.dados.titulo, c.camadas.frente); t.style.cssText = 'position:absolute;left:200px;top:200px;font:700 90px Poppins';
  %s
};"""
BOLA = """OBJETOS.bola = {
  criar(r) { const e = NEX.el('div', null, null, r); e.style.cssText = 'position:absolute;left:-60px;top:-60px;width:120px;height:120px;border-radius:60px;background:#fc0'; return e; },
  desenhar(e, s) { e.style.transform = `translate(${s.x}px,${s.y}px)`; }
};"""


def criar(pasta, cenas, **extra):
    d = pasta / 'longo'
    for sub in ('cenas', 'objetos', 'fala'):
        (d / sub).mkdir(parents=True)
    gravar(d / 'mapa.json', {'fps': 30, 'largura': 1920, 'altura': 1080, 'cenas': cenas, **extra})
    gravar(d / 'estilo.json', {'temas': {'explica': {'fundo': '#14141c', 'texto': '#ffffff'}}, 'som': {'trilha': 1.0}})
    return d


def clique(arq):
    """arquivo de teste: um estalo curto, para medir tempo (nao vai para video de ninguem)"""
    rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=1500:sample_rate=48000:duration=0.08', arq])
    return arq


def calado(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as s:
        r = f(*a, **k)
    return r, s.getvalue()


class SemNavegador(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='nex-longo-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_mapa_em_quadros_sem_buraco(self):
        d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 30}, {'id': 'b', 'de': 31, 'ate': 60}])
        with self.assertRaisesRegex(Erro, 'sem buraco'):
            longo.Projeto(d)

    def test_blocos_e_janelas(self):
        d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 100, 'transicao': {'tipo': 'dissolve', 'quadros': 10}}, {'id': 'b', 'de': 100, 'ate': 200}])
        pr = longo.Projeto(d)
        self.assertEqual(longo.blocos(pr), [(0, False, 0, 100), (1, True, 0, 10), (1, False, 10, 100)])
        self.assertEqual(longo.blocos(pr, [(90, 105)]), [(0, False, 90, 100), (1, True, 0, 5)])

    def test_capitulos_e_srt(self):
        caps, avisos = longo.capitulos([{'de': 0, 'ate': 360, 'capitulo': 'Um'}, {'de': 360, 'ate': 720, 'capitulo': 'Dois'},
                                        {'de': 720, 'ate': 1080, 'capitulo': 'Três'}])
        self.assertEqual((longo.texto_capitulos(caps), avisos), ('0:00 Um\n0:12 Dois\n0:24 Três\n', []))
        self.assertIn('00:00:00,500 --> 00:00:01,500\nOlá mundo.',
                      longo.srt([{'texto': 'Olá', 'de': .5, 'ate': 1}, {'texto': 'mundo.', 'de': 1, 'ate': 1.5}]))

    def test_mixagem_no_volume_e_no_tempo(self):
        d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 1950}])        # 65 s: passa por 3 blocos da mixagem
        pr = longo.Projeto(d)
        clique(d / 'clique.wav')
        audio = {'voz': [], 'insercoes': [], 'trilha': [], 'efeitos': [{'arquivo': 'clique.wav', 't': t, 'ganho': .8} for t in (1, 30.0, 61.5)]}
        wav = longo.mixar(pr, audio, d / 'saida' / 'mix.wav')
        import numpy as np
        raw = rodar(['ffmpeg', '-v', 'error', '-i', wav, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-']).stdout
        x = np.abs(np.frombuffer(raw, dtype='float32'))
        self.assertEqual(len(x), 65 * 48000)
        for t in (1, 30.0, 61.5):
            ini = int((t - .05) * 48000)
            onset = (ini + np.argmax(x[ini:ini + 9600] > x.max() * .2)) / 48000
            self.assertAlmostEqual(onset, t, delta=1 / 30)
        self.assertAlmostEqual(som.medir(wav)[0], -14, delta=1.5)

    def test_conferir_acha_parado_e_vazio(self):
        d = criar(self.tmp, [{'id': 'a', 'de': 0, 'ate': 300}])
        (d / 'saida').mkdir()
        rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=gray:size=320x180:rate=30:duration=10', '-pix_fmt', 'yuv420p', d / 'saida' / 'video.mp4'])
        ok, saida = calado(longo.conferir, longo.Projeto(d), None, False)
        self.assertFalse(ok)
        self.assertIn('tela vazia', saida)
        self.assertIn('parado por', saida)

    def test_longo_produzir_chega_no_coordenador(self):
        r = subprocess.run([sys.executable, str(RAIZ / 'motor' / 'nex.py'), 'longo', 'produzir', str(self.tmp / 'novo'), '--ideia', 'um video de teste'],
                           capture_output=True, text=True, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.tmp / 'novo' / 'longo' / 'producao.json').exists(), r.stdout + r.stderr)

    def test_canal_leva_estilo_marca_e_decisoes(self):
        c = self.tmp / 'canais' / 'meu'
        estilo = {'temas': {'clima': {'fundo': '#010203', 'texto': '#ffffff', 'destaque': '#ff0000'}}, 'som': {'trilha': .5}}
        gravar(c / 'estilo.json', estilo)
        gravar(c / 'marca' / 'marca.json', {'nome': 'meu'})
        gravar(c / 'canal.json', {'nome': 'meu', 'aprovado': None, 'decisoes': {'cores': 'as da marca'}})

        def comecar(nome):
            r = subprocess.run([sys.executable, str(RAIZ / 'motor' / 'nex.py'), 'longo', 'produzir', nome, '--ideia', 'x', '--canal', 'meu'],
                               capture_output=True, text=True, cwd=self.tmp)
            self.assertEqual(r.returncode, 0, r.stderr)
            d = self.tmp / 'nex-videos' / nome / 'longo'
            self.assertEqual(json.loads((d / 'estilo.json').read_text()), estilo)
            self.assertTrue((d / 'midia' / 'marca' / 'marca.json').exists())
            return r.stdout, json.loads((d / 'producao.json').read_text())['modo']
        saida, modo = comecar('um')
        self.assertIn('ainda nao foi aprovado', saida)
        self.assertEqual(modo, 'guiada')
        gravar(c / 'canal.json', {'nome': 'meu', 'aprovado': '2026-01-02', 'decisoes': {'cores': 'as da marca'}})
        saida, modo = comecar('dois')
        self.assertIn('aprovado em 2026-01-02', saida)
        self.assertIn('ja decidido, cores: as da marca', saida)
        self.assertEqual(modo, 'automatica')

    def test_formatos_so_lista_biblioteca_que_tem_guia(self):
        r = subprocess.run([sys.executable, str(RAIZ / 'motor' / 'nex.py'), 'formatos'], capture_output=True, text=True, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        for p in (RAIZ / 'formatos' / 'longo').glob('*'):
            if p.is_dir():
                self.assertEqual(p.name in r.stdout, (p / 'FORMATO.md').exists(), p.name)


class Portao(unittest.TestCase):
    """o video inteiro so sai do que a pessoa aprovou"""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='nex-longo-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.d = criar(self.tmp, [{'id': 'a', 'tipo': 't1', 'de': 0, 'ate': 60}])
        (self.d / 'saida').mkdir()

    def aprovar(self, nome='amostra', video=b'video'):
        (self.d / 'saida' / f'{nome}.mp4').write_bytes(video)
        longo.anotar(longo.Projeto(self.d), nome)
        gravar(self.d / 'producao.json', {'modo': 'automatica' if nome == 'previa' else 'guiada',
                                          'aprovacoes': {nome: longo.soma(self.d / 'saida' / f'{nome}.mp4')}})

    def portao(self, **k):
        return calado(longo.exigir, longo.Projeto(self.d), **k)[1]

    def mudar(self, arq, **k):
        gravar(self.d / arq, {**json.loads((self.d / arq).read_text()), **k})

    def test_sem_amostra_nao_renderiza(self):
        with self.assertRaisesRegex(Erro, 'ainda nao aprovou'):
            self.portao()
        self.assertIn('a pedido', self.portao(sem_amostra=True))
        r = subprocess.run([sys.executable, str(RAIZ / 'motor' / 'nex.py'), 'longo', 'render', str(self.d)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('parei antes do video inteiro', r.stderr + r.stdout)

    def test_aprovada_vale_e_correcao_de_cena_nao_derruba(self):
        for nome in ('amostra', 'previa'):
            self.aprovar(nome)
            self.assertEqual(self.portao(), '')
        self.mudar('mapa.json', cenas=[{'id': 'a', 'tipo': 't1', 'de': 0, 'ate': 90, 'dados': {'titulo': 'outro'}}])
        self.assertEqual(self.portao(), '')

    def test_estilo_borrao_trilha_ou_video_trocado_derrubam(self):
        self.aprovar()
        estilo = json.loads((self.d / 'estilo.json').read_text())
        self.mudar('estilo.json', movimento={'borrao': 0})
        with self.assertRaisesRegex(Erro, 'mudou depois do sim: estilo, acabamento'):
            self.portao()
        gravar(self.d / 'estilo.json', estilo)
        self.assertEqual(self.portao(), '')
        (self.d / 'musica.wav').write_bytes(b'x')
        gravar(self.d / 'audio.json', {'trilha': [{'arquivo': 'musica.wav'}]})
        with self.assertRaisesRegex(Erro, 'trilha'):
            self.portao()
        (self.d / 'audio.json').unlink()
        (self.d / 'saida' / 'amostra.mp4').write_bytes(b'outro')
        with self.assertRaisesRegex(Erro, 'refeita depois do sim'):
            self.portao()

    def test_tipo_novo_e_voz_nova_avisam(self):
        self.aprovar()
        (self.d / 'voz.wav').write_bytes(b'v')
        self.mudar('mapa.json', voz='voz.wav', cenas=[{'id': 'a', 'tipo': 't2', 'de': 0, 'ate': 60}])
        saida = self.portao()
        self.assertIn('nao estavam no que foi aprovado: t2', saida)
        self.assertIn('a voz mudou', saida)

    def test_amostra_e_video_final_usam_o_mesmo_acabamento(self):
        self.mudar('estilo.json', movimento={'borrao': 3})
        chamadas = []
        real, longo.montar = longo.montar, lambda pr, perfil, *a, **k: chamadas.append(perfil)
        self.addCleanup(setattr, longo, 'montar', real)
        self.addCleanup(setattr, longo, 'anotar', longo.anotar)
        longo.anotar = lambda *a: None
        import argparse
        ap = argparse.ArgumentParser()
        longo.registrar(ap.add_subparsers(dest='cmd'))
        calado(longo.executar, ap.parse_args(['longo', 'amostra', str(self.d)]))
        calado(longo.executar, ap.parse_args(['longo', 'render', str(self.d), '--sem-amostra']))
        self.assertEqual(chamadas, [(1920, 30, 3)] * 2)

    def test_video_que_a_pessoa_pos_na_saida_nao_e_trocado(self):
        (self.d / 'saida' / 'video.mp4').write_bytes(b'editado por ela')
        with self.assertRaisesRegex(Erro, 'nao foi o motor que fez'):
            calado(longo.montar, longo.Projeto(self.d), (320, 30, 0), 'final', 'video', 1)


MODULOS = Path(os.environ.get('NODE_PATH') or longo.anim.preparado() / 'node_modules')


@unittest.skipIf(os.environ.get('NEX_SEM_NAVEGADOR') or not (MODULOS / 'playwright').exists(), 'sem os motores preparados (nex.py preparar)')
class ComNavegador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='nex-longo-nav-'))
        d = cls.d = criar(cls.tmp, [
            {'id': 'a', 'de': 0, 'ate': 30, 'dados': {'titulo': 'Um'}, 'fica': ['bola'], 'transicao': {'tipo': 'dissolve', 'quadros': 6}},
            {'id': 'b', 'de': 30, 'ate': 60, 'dados': {'titulo': 'Dois'}}])
        clique(d / 'clique.wav')
        (d / 'objetos' / 'bola.js').write_text(BOLA)
        (d / 'cenas' / 'a.js').write_text(CENA % ('a', "c.objeto('bola', {tipo:'bola', chaves:[{t:0,x:300,y:700},{t:c.dur,x:900,y:700,curva:'linear'}]});"))
        (d / 'cenas' / 'b.js').write_text(CENA % ('b', "c.objeto('bola', {chaves:[{t:.8,x:1500,y:700}]});"))
        cls.perfil = (320, 30, 0)
        cls.primeiro = cls.render()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    @classmethod
    def render(cls):
        pr = longo.Projeto(cls.d)
        return calado(longo.montar, pr, cls.perfil, 't', 'v', 2)

    def test_o_som_que_a_pessoa_corrigiu_fica_guardado(self):
        wav = self.d / 'saida' / 'v.wav'
        self.assertTrue(wav.exists())
        with open(wav, 'ab') as f:
            f.write(b'corrigido por ela')
        dela = wav.read_bytes()
        self.render()
        self.assertEqual((self.d / 'saida' / 'v-guardado-1.wav').read_bytes(), dela)

    def quadros(self, arq):
        r = rodar(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', arq])
        return int(r.stdout.decode().strip().strip(','))

    def test_1_video_completo_e_cache(self):
        self.assertEqual(self.quadros(self.primeiro[0]), 60)
        self.assertIn('0 bloco(s) prontos no cache, 3 a renderizar', self.primeiro[1])
        self.assertIn('3 bloco(s) prontos no cache, 0 a renderizar', self.render()[1])

    def test_2_so_o_som_nao_refaz_imagem(self):
        m = json.loads((self.d / 'mapa.json').read_text())
        m['cenas'][1]['sons'] = [{'t': .2, 'arquivo': 'clique.wav', 'ganho': .5}]
        gravar(self.d / 'mapa.json', m)
        self.assertIn('0 a renderizar', self.render()[1])
        som = json.loads((self.d / 'saida' / 'audio.json').read_text())
        self.assertEqual([e['arquivo'] for e in som['efeitos']], ['clique.wav'])       # nada gerado por codigo
        self.assertTrue(any(e['som_sugerido'] == 'passagem' for e in json.loads((self.d / 'saida' / 'eventos.json').read_text())))

    def test_3_muda_uma_cena_so_ela_e_a_emenda(self):
        m = json.loads((self.d / 'mapa.json').read_text())
        m['cenas'][1]['dados'] = {'titulo': 'Outro'}
        gravar(self.d / 'mapa.json', m)
        self.assertIn('1 bloco(s) prontos no cache, 2 a renderizar', self.render()[1])

    def test_4_arquivo_truncado_e_refeito(self):
        seg = self.d / 'cache' / 't' / 'a.mp4'
        seg.write_bytes(seg.read_bytes()[:500])
        out, txt = self.render()
        self.assertIn('2 bloco(s) prontos no cache, 1 a renderizar', txt)
        self.assertEqual(self.quadros(out), 60)

    def test_5_objeto_atravessa_sem_salto(self):
        pr = longo.Projeto(self.d)
        x = []
        with longo.Navegador(pr, 1) as nav:
            est = longo.estados(pr, nav)
            for i, emenda, tempos in ((0, False, [k / 30 for k in range(24, 30)]), (1, True, [k / 30 for k in range(6)])):
                nav.enviar(longo.Trabalho(pr, i, est, emenda), 320, 30, {'op': 'trajetoria', 'tempos': tempos})
                _, r = nav.receber()
                self.assertTrue(r['ok'], r.get('erro'))
                for p in r['pontos']:
                    bolas = [o for o in p if o['id'] == 'bola' and (not emenda or o['cena'] == 'b')]
                    self.assertEqual(len(bolas), 1, p)
                    x.append(bolas[0]['x'])
        passos = [b - a for a, b in zip(x, x[1:])]
        self.assertAlmostEqual(passos[4], 20, delta=.5)          # 600 px/s antes da emenda
        self.assertAlmostEqual(passos[5], passos[4], delta=1)    # o passo da emenda e igual
        self.assertTrue(all(p > 10 for p in passos), passos)     # sem salto nem travada
        self.assertLess(max(abs(b - a) for a, b in zip(passos, passos[1:])), 8, passos)

    def test_6_palavra_que_nao_existe_e_erro(self):
        b = self.d / 'cenas' / 'b.js'
        self.addCleanup(b.write_text, b.read_text())
        (self.d / 'cenas' / 'b.js').write_text(CENA % ('b', "c.quando('nunca');"))
        with self.assertRaisesRegex(Erro, 'cena b: a palavra "nunca"'):
            self.render()


    def test_7_objeto_que_a_cena_nao_declara(self):
        m = json.loads((self.d / 'mapa.json').read_text())
        m['cenas'][0]['fica'] = ['bola', 'cubo']
        gravar(self.d / 'mapa.json', m)
        with self.assertRaisesRegex(Erro, 'cena a: "cubo" deveria seguir'):
            self.render()
        m['cenas'][0]['fica_auto'] = True                         # sugestao do motor: avisa e segue com o que existe
        gravar(self.d / 'mapa.json', m)
        out, txt = self.render()
        self.assertIn('AVISO: cena a: "cubo"', txt)
        self.assertEqual(self.quadros(out), 60)


if __name__ == '__main__':
    unittest.main(verbosity=2)

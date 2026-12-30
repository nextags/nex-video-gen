"""Montagem de verdade: 3 hooks x 2 bodies x 1 CTA com videos criados pelo ffmpeg, um com fps, tamanho e volume
diferentes e um com defeito. Mede os arquivos montados. Os outros testes da campanha usam os ajudantes daqui."""
import array
import contextlib
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nexmotor import campanha  # noqa: E402
from nexmotor.util import Erro, gravar  # noqa: E402


def ff(*a):
    return subprocess.run(['ffmpeg', '-nostdin', *map(str, a)], check=True, capture_output=True)


def video(arq, seg, fps=30, tam='360x640', volume=0.3, freq=440, silencio=0.0):
    """barulho com `silencio` segundos mudos em cada ponta"""
    total = seg + 2 * silencio
    som = f'sine=f={freq}:r=48000:d={seg},volume={volume},adelay={int(silencio * 1000)}:all=1,apad=whole_dur={total}'
    ff('-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=s={tam}:r={fps}:d={total}', '-f', 'lavfi', '-i', som,
       '-t', total, '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', arq)


def sonda(arq):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                        'stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration,color_space', '-of', 'json', str(arq)],
                       check=True, capture_output=True)
    return {s['codec_type']: s for s in json.loads(r.stdout)['streams']}


def lufs(arq):
    r = subprocess.run(['ffmpeg', '-nostdin', '-i', str(arq), '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       check=True, capture_output=True).stderr.decode()
    return float(re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', r).group(1))


def amostras(arq):
    r = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(arq), '-ac', '1', '-ar', '48000', '-f', 's16le', '-'],
                       check=True, capture_output=True)
    return array.array('h', r.stdout)


def quieto(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def dito(fn, *a, **k):
    """o que o comando escreveu na tela"""
    with contextlib.redirect_stdout(io.StringIO()) as saida:
        fn(*a, **k)
    return saida.getvalue()


def json_(f, d):
    f.write_text(json.dumps(d), encoding='utf-8')


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'precisa de ffmpeg')
class Base(unittest.TestCase):
    """uma campanha pequena nova por teste: H01, B01 e C01 de 1 s"""

    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.base.cleanup)
        for n, f in (('hooks', 440), ('bodies', 330), ('ctas', 700)):
            video(Path(cls.base.name) / f'{n}.mp4', 1.0, tam='180x320', freq=f)

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)
        for d, i in (('hooks', 'H01'), ('bodies', 'B01'), ('ctas', 'C01')):
            (self.p / d).mkdir()
            self.copia(d, i)
        self.cfg()

    def copia(self, plural, i, versao=b' '):
        """uma peca com conteudo proprio: o id e a versao vao no fim do arquivo"""
        (self.p / plural / f'{i}.mp4').write_bytes((Path(self.base.name) / f'{plural}.mp4').read_bytes() + b'\0\0\0\x0cfree' + i.encode() + versao)

    def cfg(self, **k):
        json_(self.p / 'campanha.json', dict({'largura': 180, 'altura': 320, 'preset': 'ultrafast'}, **k))

    def montar(self, **k):
        """como na skill: a amostra, o sim da pessoa para ela e o lote"""
        try:
            quieto(campanha.aprovar, self.p)
        except Erro as e:                                       # ainda sem amostra: nada a aprovar
            if '--amostra' in str(e):                           # a peca da amostra mudou: a pessoa ve outra
                quieto(campanha.montar, self.p, amostra=True)
                quieto(campanha.aprovar, self.p)
        return quieto(campanha.montar, self.p, **k)

    def tudo(self):
        self.montar()
        return self.montar()

    def fingir(self, *mais):
        """mais pecas e os anuncios vigentes todos no lugar, sem gastar ffmpeg: so para o que le nomes e planilha"""
        for i in mais:
            self.copia({'H': 'hooks', 'B': 'bodies', 'C': 'ctas'}[i[0]], i)
        dentro, _ = campanha.matriz(*campanha.carregar(self.p))
        (self.p / 'anuncios').mkdir(exist_ok=True)
        for d in dentro:
            f = self.p / 'anuncios' / f'{d[0]}.mp4'
            if not f.exists():
                f.write_text(d[0])
                gravar(self.p / 'anuncios/.montados' / f'{d[0]}.json', campanha._marca(f))
        campanha.anotar(self.p, dentro)

    def anuncios(self, nome='', ext='mp4'):
        """os arquivos desse trio, do mais antigo ao mais novo, qualquer que seja a versao"""
        return sorted((self.p / 'anuncios').glob(f'{nome}*.{ext}'), key=lambda f: f.stat().st_mtime_ns)

    def linhas(self):
        with (self.p / 'campanha.csv').open(encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def medir(self, *medidas):
        """preenche o campanha.csv com uma linha por medicao: (trio ou nome completo, {coluna: valor})"""
        nomes = {x['anuncio'].split('-')[0]: x for x in self.linhas()}
        cols = list(dict.fromkeys([*self.linhas()[0], *(c for _n, m in medidas for c in m)]))
        with (self.p / 'campanha.csv').open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            w.writerows(dict(nomes.get(n, {'anuncio': n}), **m) for n, m in medidas)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'precisa de ffmpeg')
class Montagem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        p = cls.p = Path(cls.tmp.name)
        for d in ('hooks', 'bodies', 'ctas'):
            (p / d).mkdir()
        video(p / 'hooks/H01.mp4', 1.5, silencio=0.5)
        video(p / 'hooks/H02.mp4', 1.2, fps=24, tam='640x360', volume=0.03, freq=600)        # o diferente
        (p / 'hooks/H03.mp4').write_bytes((p / 'hooks/H01.mp4').read_bytes()[:3000])           # o com defeito
        video(p / 'bodies/B01.mp4', 2.0, freq=330)
        video(p / 'bodies/B02.mp4', 1.6, volume=0.8, freq=520)
        video(p / 'ctas/C01.mp4', 1.0, freq=700)
        (p / 'hooks/H01.srt').write_text('1\n00:00:00,500 --> 00:00:01,900\nprimeiro\n', encoding='utf-8')
        (p / 'bodies/B01.srt').write_text('1\n00:00:00,100 --> 00:00:01,800\nsegundo\n', encoding='utf-8')
        (p / 'campanha.json').write_text(json.dumps({'largura': 360, 'altura': 640, 'preset': 'ultrafast', 'hooks': [{'id': 'H01', 'familia': 'cena'}]}))
        cls.log = io.StringIO()
        with contextlib.redirect_stdout(cls.log):
            cls.plano = campanha.mostrar_plano(p)
            cls.primeira = campanha.montar(p)
            cls.depois_da_amostra = sorted(x.name.split('-')[0] for x in (p / 'anuncios').glob('*.mp4'))
            campanha.aprovar(p)
            cls.lote1 = campanha.montar(p, lote=2)
            cls.lote2 = campanha.montar(p, lote=50)
            cls.lote3 = campanha.montar(p)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def peca(self, i):
        return json.loads(next((self.p / 'pecas-prontas').glob(f'{i}-*.json')).read_text())

    def test_matriz_e_amostra(self):
        self.assertEqual((self.plano['pecas'], self.plano['videos']), (6, 6))
        self.assertEqual(self.depois_da_amostra, ['H01_B01_C01'])
        self.assertTrue(self.primeira['amostra'])
        self.assertEqual(len(self.lote1['feitos']), 2)                     # lote
        self.assertEqual([x.split('-')[0] for x in self.lote2['feitos']], ['H02_B02_C01'])            # continua de onde parou
        self.assertEqual(self.lote3['feitos'], [])

    def test_defeito_nao_derruba_o_resto(self):
        self.assertIn('H03', self.lote1['defeito'] | self.lote2['defeito'])
        nomes = sorted(x.stem for x in (self.p / 'anuncios').glob('*.mp4'))
        self.assertTrue(all(re.fullmatch(r'H\d\d_B\d\d_C\d\d-[0-9a-f]{8}', x) for x in nomes), nomes)
        self.assertEqual([x.split('-')[0] for x in nomes], ['H01_B01_C01', 'H01_B02_C01', 'H02_B01_C01', 'H02_B02_C01'])
        self.assertEqual(list((self.p / 'anuncios').glob('.tmp*')), [])

    def test_medidas(self):
        print('\n  anuncio        duracao  soma-pecas  fps  tamanho    LUFS')
        for arq in sorted((self.p / 'anuncios').glob('*.mp4')):
            partes = arq.stem.split('-')[0].split('_')
            soma = sum(self.peca(i)['duracao'] for i in partes)
            s = sonda(arq)
            v, a = s['video'], s['audio']
            vol = lufs(arq)
            print(f'  {arq.stem}  {float(v["duration"]):.3f}    {soma:.3f}     {v["r_frame_rate"]}  {v["width"]}x{v["height"]}  {vol:.1f}')
            with self.subTest(arq.stem):
                decod = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(arq), '-f', 'null', '-'], capture_output=True)
                self.assertEqual(decod.stderr, b'')                     # junta sem re-render e decodifica limpo
                tol = 2 / 30                                            # 1 quadro por emenda
                self.assertAlmostEqual(float(v['duration']), soma, delta=tol)
                self.assertAlmostEqual(float(a['duration']), soma, delta=tol)
                self.assertEqual(int(v['nb_read_frames']), sum(self.peca(i)['quadros'] for i in partes))
                self.assertEqual((v['r_frame_rate'], v['width'], v['height'], v['color_space']), ('30/1', 360, 640, 'bt709'))
                self.assertAlmostEqual(vol, -14, delta=1.0)
                x, pos = amostras(arq), 0.0
                for i in partes[:-1]:                                   # emenda: sem buraco e sem estalo
                    pos += self.peca(i)['duracao']
                    c = int(pos * 48000)
                    janela = x[c - 24000:c + 24000]                     # 1 s em volta da emenda
                    mudo, maior = 0, 0
                    for k in range(0, len(janela) - 240, 240):          # blocos de 5 ms
                        mudo = mudo + 1 if max(map(abs, janela[k:k + 240])) < 200 else 0
                        maior = max(maior, mudo)
                    self.assertLessEqual(maior * 5, 200, f'buraco de {maior * 5} ms')
                    salto = max(abs(janela[k + 1] - janela[k]) for k in range(len(janela) - 1))
                    pico = max(map(abs, janela))
                    self.assertLess(salto, pico * 0.25 + 200, 'estalo')

    def test_silencio_nas_pontas_aparado(self):
        self.assertAlmostEqual(self.peca('H01')['duracao'], 1.66, delta=0.1)      # 2,5 s com 0,5 s mudos por ponta

    def test_legenda_continua(self):
        linhas = campanha.ler_srt(next((self.p / 'anuncios').glob('H01_B01_C01-*.srt')))
        self.assertEqual([t for _a, _b, t in linhas], ['primeiro', 'segundo'])
        self.assertAlmostEqual(linhas[1][0], self.peca('H01')['duracao'] + 0.1 - self.peca('B01')['corte'][0], delta=0.02)

    def test_nao_encaixa(self):
        cfg, pecas = campanha.carregar(self.p)
        dentro, fora = campanha.matriz(dict(cfg, nao_encaixa=[['H01', 'B02', 'repete a mesma frase']]), pecas)
        self.assertEqual(len(dentro), 5)
        self.assertEqual(fora, [('H01_B02_C01', 'repete a mesma frase')])

    def test_csv_e_leitura(self):
        f = self.p / 'campanha.csv'
        linhas = list(csv.DictReader(io.StringIO(f.read_text(encoding='utf-8'))))
        self.assertEqual(sorted(x['anuncio'] for x in linhas), sorted(x.stem for x in (self.p / 'anuncios').glob('*.mp4')))
        self.assertEqual(linhas[0]['familia_hook'], 'cena')
        for x in linhas:
            bom = x['hook'] == 'H02'
            x.update(gasto='R$ 20,00', impressoes='2.000', retencao_3s='38%' if bom else '21,5%',
                     cliques='80' if x['body'] == 'B02' else '30', vendas='2')
        with f.open('w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(linhas[0]), delimiter=';')
            w.writeheader()
            w.writerows(linhas)
        antes = f.read_bytes()
        quieto(campanha.montar, self.p)
        r = quieto(campanha.resultado, self.p)
        pouco = quieto(campanha.resultado, self.p, min_impressoes=10 ** 6, min_cliques=10 ** 6)
        self.assertEqual((r['hook'], r['body'], r['cta']), ('H02', 'B02', None))      # um CTA so: nao ha com quem comparar
        self.assertEqual(pouco, {'hook': None, 'body': None, 'cta': None})
        self.assertEqual(f.read_bytes(), antes)                                        # o preenchido fica


if __name__ == '__main__':
    unittest.main()

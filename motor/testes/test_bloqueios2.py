"""Um teste por bloqueio da revisao da juncao: som do clipe (8, 9) e os itens 10-12, 14, 15, 17 e 18."""
import array
import os
import shutil
import subprocess
import unittest
from unittest import mock

from comum import Base, RAIZ, calado, ff

from nexmotor import amostra, anim, decupagem, midia, ref, render, som, voz
from nexmotor.util import Erro, gravar, ler
from test_bloqueios import nex


def pcm(arq, de=0, dur=None):
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(de), '-i', str(arq), *(['-t', str(dur)] if dur else []), '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', '-']
    return array.array('h', subprocess.run(cmd, capture_output=True, check=True).stdout)


def pico(*a, hz=None):
    if not hz:
        return max((abs(x) for x in pcm(*a)), default=0)
    so = f'bandpass=f={hz}:width_type=h:w=40,bandpass=f={hz}:width_type=h:w=40'
    arq, de, dur = a
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(de), '-i', str(arq), '-t', str(dur), '-vn', '-af', so, '-ac', '1', '-ar', '8000',
                        '-f', 's16le', '-'], capture_output=True, check=True)
    return max(abs(x) for x in array.array('h', r.stdout)[800:])


class SomDoClipe(Base):
    def clipe(self):
        p = self.projeto()
        (p / 'midia').mkdir(exist_ok=True)
        rot = ler(p / 'roteiro.json')
        rot['blocos'][0].update(cena='clipe', arquivo='midia/c.mp4')
        rot['blocos'][0].pop('tela', None)
        rot['blocos'] = [rot['blocos'][0], rot['blocos'][-1]]
        gravar(p / 'roteiro.json', rot)
        calado(voz.sincronizar, p, estimar=True, quieto=True)
        dur = ler(p / 'tempos.json')['blocos'][1]['inicio']            # clipe do tamanho da cena
        ff('-f', 'lavfi', '-i', f'color=red:s=270x480:r=30:d={dur}', '-f', 'lavfi', '-i', f'sine=f=500:d={dur}',
           '-pix_fmt', 'yuv420p', '-shortest', p / 'midia' / 'c.mp4')
        return p

    def test_08_fala_do_clipe_entra(self):
        p = self.clipe()
        _, s = calado(render.renderizar, p, rascunho=True)
        self.assertGreater(pico(p / 'saida' / 'rascunho-video.mp4', 0.3, 1), 1000)
        self.assertIn('som do clipe', s)
        (p / 'audio').mkdir(exist_ok=True)
        ff('-f', 'lavfi', '-i', f'sine=f=200:d={ler(p / "tempos.json")["duracao"]}', p / 'audio' / 'voz.wav')
        calado(render.renderizar, p, rascunho=True)
        baixo = pico(p / 'saida' / 'rascunho-video.mp4', 0.3, 1, hz=500)        # com narracao, por tras
        voz_ = pico(p / 'saida' / 'rascunho-video.mp4', 0.3, 1, hz=200)
        self.assertTrue(50 < baixo < voz_ / 2, (baixo, voz_))
        rot = ler(p / 'roteiro.json')
        rot['blocos'][0]['som'] = False
        gravar(p / 'roteiro.json', rot)
        calado(render.renderizar, p, rascunho=True)
        self.assertLess(pico(p / 'saida' / 'rascunho-video.mp4', 0.3, 1, hz=500), baixo / 3)

    def test_09_narracao_maior_que_o_visual_para(self):
        p = self.projeto(voz_dur=10)
        est = p / 'estudio' / 'sobmedida'
        est.mkdir(parents=True)
        real = subprocess.run

        def falso(cmd, **kw):
            c = [str(x) for x in cmd]
            if c[0] != 'node':
                return real(cmd, **kw)
            if 'sons' in c:
                return subprocess.CompletedProcess(cmd, 0, 'DUR=4\nSONS=[]\nCLIPES=[]\n', '')
            real(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=red:s=270x480:r=30:d=4', '-pix_fmt', 'yuv420p',
                  str(kw['cwd'] / c[3])], check=True)
            return subprocess.CompletedProcess(cmd, 0, '', '')

        with mock.patch.object(anim.subprocess, 'run', falso):
            for f in (lambda: anim.estudio_render(p, 'sobmedida'), lambda: amostra.amostra(p, 'sobmedida', de=0, ate=4)):
                with self.assertRaises(Erro) as e:
                    calado(f)
                self.assertIn('4.0', str(e.exception))
                self.assertIn('10.0', str(e.exception))
        self.assertFalse((p / 'saida' / 'video.mp4').exists())


class Outros(Base):
    def test_10_efeito_com_pan(self):
        p = self.projeto(voz_dur=4)
        (p / 'sons').mkdir()
        ff('-f', 'lavfi', '-i', 'sine=f=500:d=0.2', p / 'sons' / 'pop.wav')
        gravar(p / 'sons' / 'biblioteca.json', [{'arquivo': 'pop.wav', 'tipo': 'pop'}])
        gravar(p / 'eventos.json', [{'t': 1, 'som_sugerido': 'pop', 'pan': 0.5}])
        (mix, i), _ = calado(som.faixa, p, 3, sfx=True)
        self.assertEqual(i['efeitos'], 1)

    def test_11_roteiro_livre_nao_apaga_a_voz(self):
        p = self.projeto()
        gravar(p / 'brief.json', {'perfil': {'estrutura': 'livre'}})
        gravar(p / 'roteiro.json', {'blocos': [{'fala': 'primeira fala'}, {'fala': 'segunda fala'}]})
        self.assertIn('primeira', voz.texto_parte(ler(p / 'roteiro.json'), voz.partes_de(ler(p / 'roteiro.json'))[0]))
        gravar(p / 'roteiro.json', {'blocos': []})
        (p / 'audio').mkdir(exist_ok=True)
        (p / 'audio' / 'voz.wav').write_bytes(b'gravacao anterior')
        gravar(p / 'audio' / 'partes.json', {'modo': 'partes', 'partes': {}})
        with self.assertRaises(Erro):
            calado(voz.juntar, p)
        self.assertEqual((p / 'audio' / 'voz.wav').read_bytes(), b'gravacao anterior')

    def test_12_amostra_externa_em_projeto_novo(self):
        ant = os.getcwd()
        os.chdir(self.tmp)
        try:
            cod, s = nex('novo', 'teste')
            self.assertEqual(cod, 0, s)
            p = next((self.tmp / 'nex-videos').iterdir())
            ff('-f', 'lavfi', '-i', 'color=red:s=270x480:r=30:d=3', '-pix_fmt', 'yuv420p', self.tmp / 'f.mp4')
            cod, s = nex('amostra', p, '--arquivo', self.tmp / 'f.mp4', '--de', '0', '--ate', '2')
            self.assertEqual(cod, 0, s)
            self.assertTrue((p / 'saida' / 'amostra-1.json').exists())
        finally:
            os.chdir(ant)

    def test_14_proporcao_que_o_motor_nao_faz(self):
        p = self.projeto()
        gravar(p / 'brief.json', {'perfil': {'proporcao': '16:9'}})
        with self.assertRaises(Erro) as e:
            calado(render.renderizar, p, rascunho=True)
        self.assertIn('estudio <projeto> sobmedida', str(e.exception))     # e diz quem faz (test_juncao.Proporcao)
        (p / 'estudio' / 'palito').mkdir(parents=True)
        with self.assertRaises(Erro):
            calado(anim.estudio_render, p, 'palito')

    def test_15_legenda_do_grupo_mais_novo(self):
        trechos = [[{'p': 'a', 'i': 0.0, 'f': 0.6}], [{'p': 'b', 'i': 0.6, 'f': 0.8}]]
        self.assertIs(render.grupo_no_ar(trechos, 0.62), trechos[1])
        js = """const el = () => ({ style: {}, dataset: {}, classList: { toggle(){}, contains(){return false} }, appendChild(){}, innerHTML: '' });
const box = el(); global.window = { WORDS: [{w:'um',s:0,e:.2},{w:'dois',s:.2,e:.4},{w:'tres',s:.4,e:.6},{w:'quatro',s:.6,e:.8}] };
global.document = { getElementById: i => i === 'legenda' ? box : el(), createElement: el };
const NEX = eval(require('fs').readFileSync(process.argv[1], 'utf8') + ';NEX'); NEX.pronto(); window.renderAt(.62); console.log('sem:' + box.innerHTML); NEX.opcoes({legenda: true}); window.renderAt(.62); console.log(box.innerHTML);"""
        if not shutil.which('node'):
            self.skipTest('sem node')
        r = subprocess.run(['node', '-e', js, str(RAIZ / 'motores' / 'sob-medida' / 'modelo' / 'web' / 'base.js')], capture_output=True, text=True)
        self.assertTrue(r.stdout.startswith('sem:\n'), r.stdout + r.stderr)          # no estudio sob medida a legenda so entra quando pedida
        self.assertIn('quatro', r.stdout, r.stderr)

    def test_17_comparar_usa_a_referencia_escolhida(self):
        p = self.projeto()
        v = self.tmp / 'exemplo.mp4'
        ff('-f', 'lavfi', '-i', 'color=red:s=90x160:r=30:d=2', '-pix_fmt', 'yuv420p', v)
        calado(decupagem.decupar, p, [v], principal=True)
        nossos = self.tmp / 'n'
        nossos.mkdir()
        ff('-f', 'lavfi', '-i', 'color=blue:s=90x160:d=1', '-frames:v', '1', nossos / 'a.jpg')
        with mock.patch.object(anim, 'estudio_fotos', lambda *a: nossos):
            fl, _ = calado(ref.comparar, p, 'sobmedida', '1')
        self.assertTrue(fl.exists())

    def test_18_mov_de_celular_de_pe(self):
        ff('-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=10:d=1', '-pix_fmt', 'yuv420p', self.tmp / 'h.mov')
        ff('-display_rotation', '90', '-i', self.tmp / 'h.mov', '-c', 'copy', self.tmp / 'v.mov')
        (self.tmp / 'est' / 'web').mkdir(parents=True)
        calado(midia.preparar, self.tmp / 'est', self.tmp / 'v.mov', 'eu', largura=180)
        m = ler(self.tmp / 'est' / 'web' / 'midia' / 'eu' / 'meta.json')
        self.assertEqual((m['w'], m['h']), (180, 320))


if __name__ == '__main__':
    unittest.main()

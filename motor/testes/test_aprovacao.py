"""Aprovacao presa a amostra e ao que a gerou (item 6)."""
import unittest
from unittest import mock

from comum import Base, calado, ff

from PIL import Image

from nexmotor import amostra
from nexmotor.util import Erro, gravar, ler


class Aprovacao(Base):
    def amostra(self, p, **k):
        k.setdefault('de', 0)
        k.setdefault('ate', 1.2)
        v, saida = calado(amostra.amostra, p, **k)
        return v, saida

    def aprovado(self, **k):
        p = self.projeto(voz_dur=8)
        self.amostra(p, **k)
        calado(amostra.aprovar, p)
        self.assertTrue(amostra.aprovada(p))
        return p

    def mexer(self, p, f):
        rot = ler(p / 'roteiro.json')
        f(rot)
        gravar(p / 'roteiro.json', rot)
        calado(__import__('nexmotor.voz').voz.sincronizar, p, estimar=True, quieto=True)

    def test_mudanca_fora_do_trecho_nao_derruba_e_dentro_derruba(self):
        p = self.aprovado()
        original = ler(p / 'roteiro.json')
        self.mexer(p, lambda r: r['blocos'][-1].update(tela='Outro *texto*'))
        self.assertTrue(amostra.aprovada(p))
        self.mexer(p, lambda r: r['blocos'][0].update(tela='Outro *texto*'))
        self.assertFalse(amostra.aprovada(p))
        gravar(p / 'roteiro.json', original)
        self.mexer(p, lambda r: r['blocos'][0].update(fala='Fala trocada depois da aprovacao.'))
        self.assertFalse(amostra.aprovada(p))

    def test_voz_material_mp4_e_efeitos(self):
        p = self.projeto(voz_dur=8)
        (p / 'midia').mkdir(exist_ok=True)
        Image.new('RGB', (800, 800), 'red').save(p / 'midia' / 'f.png')
        self.mexer(p, lambda r: r['blocos'].__setitem__(0, {'parte': 'hook', 'fala': r['blocos'][0]['fala'], 'cena': 'imagem', 'arquivo': 'midia/f.png'}))
        v, _ = self.amostra(p)
        calado(amostra.aprovar, p)
        for muda, desfaz in (
                (lambda: Image.new('RGB', (800, 800), 'blue').save(p / 'midia' / 'f.png'), lambda: Image.new('RGB', (800, 800), 'red').save(p / 'midia' / 'f.png')),
                (lambda: ff('-f', 'lavfi', '-i', 'sine=f=900:d=8', p / 'audio' / 'voz.wav'), lambda: ff('-f', 'lavfi', '-i', 'sine=f=300:d=8', p / 'audio' / 'voz.wav'))):
            muda()
            self.assertFalse(amostra.aprovada(p))
            desfaz()
            self.assertTrue(amostra.aprovada(p))
        gravar(p / 'eventos.json', [{'t': 0.3, 'som_sugerido': 'bolha'}])   # sem --sfx, momento nao muda a amostra
        self.assertTrue(amostra.aprovada(p))
        v.write_bytes(v.read_bytes() + b'x')
        self.assertFalse(amostra.aprovada(p))
        with self.assertRaises(Erro):
            amostra.aprovar(p)

    def test_estudio_so_o_trecho_derruba(self):
        p = self.projeto(voz_dur=8)
        web = p / 'estudio' / 'cartoon3d' / 'src'
        web.mkdir(parents=True)

        def cenas(dentro, fora):                              # o "estudio": uma cor ate 4 s, outra depois
            (web / 'cenas.txt').write_text(f'{dentro} {fora}', encoding='utf-8')

        import subprocess
        real = subprocess.run

        def falso(cmd, **kw):
            c = [str(x) for x in cmd]
            dentro, _ = (web / 'cenas.txt').read_text(encoding='utf-8').split()
            real(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color={dentro}:s=270x480:r=30:d={float(c[-1]) - float(c[-2])}',
                  '-pix_fmt', 'yuv420p', str(kw['cwd'] / c[3])], check=True)
            return subprocess.CompletedProcess(cmd, 0, '', '')

        with mock.patch.object(amostra, '_rodar_motor', falso):
            cenas('red', 'blue')
            self.amostra(p, motor='cartoon3d')
            calado(amostra.aprovar, p)
            cenas('red', 'green')                             # mudou uma cena de fora do trecho
            self.assertTrue(amostra.aprovada(p))
            cenas('yellow', 'green')
            self.assertIn('imagem', amostra.problema(p))

    def test_numero_e_tipo_de_cena(self):
        p = self.projeto(voz_dur=8)
        brief = ler(p / 'brief.json')
        brief['tipos_de_cena'] = ['abertura', 'tela']
        gravar(p / 'brief.json', brief)
        self.amostra(p, tipo='abertura')
        self.amostra(p, tipo='tela', de=2, ate=3.2)
        calado(amostra.aprovar, p, n=1)
        self.assertFalse(amostra.aprovada(p))                   # falta a cena de tela
        self.assertIn('tela', amostra.problema(p))
        calado(amostra.aprovar, p, n=2)
        self.assertTrue(amostra.aprovada(p))
        with self.assertRaises(Erro):
            amostra.aprovar(p, n=7)
        calado(amostra.aprovar, p, 'refazer', n=2)
        self.assertFalse(amostra.aprovada(p))
        self.assertIn('abertura', ler(p / 'estado.json')['aprovado']['amostra'])

    def test_amostras_ao_mesmo_tempo_nao_se_sobrescrevem(self):
        from nexmotor import util
        (self.tmp / 'saida').mkdir()
        a, b = util.reservar(self.tmp, 'saida/amostra-{n}.mp4'), util.reservar(self.tmp, 'saida/amostra-{n}.mp4')
        self.assertNotEqual(a, b)


if __name__ == '__main__':
    unittest.main()

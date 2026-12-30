"""Um teste por bloqueio da revisao da juncao: portao do render e assinatura (1-4) e arquivos (5-7, 16)."""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

from comum import Base, RAIZ, calado, ff

from PIL import Image

from nexmotor import amostra, anim, decupagem, midia, som, voz
from nexmotor.util import Erro, gravar, ler


def nex(*a, **amb):
    r = subprocess.run([sys.executable, str(RAIZ / 'motor' / 'nex.py'), *map(str, a)], capture_output=True, text=True,
                       env=dict(os.environ, **amb))
    return r.returncode, r.stdout + r.stderr


def curto(p):
    """o exemplo com dois blocos so: os renders inteiros do teste ficam rapidos"""
    rot = ler(p / 'roteiro.json')
    rot['blocos'] = [next(b for b in rot['blocos'] if b['parte'] == x) for x in ('hook', 'body', 'cta')]
    gravar(p / 'roteiro.json', rot)
    calado(voz.sincronizar, p, estimar=True, quieto=True)
    return p


class Portao(Base):
    def video(self, nome, cor, dur=3, som_=300):
        v = self.tmp / nome
        ff('-f', 'lavfi', '-i', f'color={cor}:s=270x480:r=30:d={dur}', '-f', 'lavfi', '-i', f'sine=f={som_}:d={dur}',
           '-pix_fmt', 'yuv420p', '-shortest', v)
        return v

    def test_01_render_sem_aprovacao_para(self):
        p = curto(self.projeto(voz_dur=8))
        cod, s = nex('render', p)
        self.assertNotEqual(cod, 0, s)
        self.assertIn('nex.py amostra', s)
        self.assertFalse((p / 'saida' / 'video.mp4').exists())
        cod, s = nex('importar-video', p, self.video('a.mp4', 'red'))
        self.assertNotEqual(cod, 0, s)
        self.assertEqual(nex('render', p, '--rascunho')[0], 0)
        self.assertEqual(nex('importar-video', p, self.tmp / 'a.mp4', '--sem-amostra')[0], 0)

    def test_02_aprovacao_de_outro_video(self):
        p = self.projeto(voz_dur=8)
        a, b = self.video('a.mp4', 'red'), self.video('b.mp4', 'blue')
        calado(amostra.amostra, p, arquivo=a, de=0, ate=2)
        calado(amostra.aprovar, p)
        cod, s = nex('importar-video', p, b)
        self.assertNotEqual(cod, 0, s)
        cod, s = nex('importar-video', p, a)
        self.assertEqual(cod, 0, s)
        calado(amostra.amostra, p, de=0, ate=2)
        calado(amostra.aprovar, p)
        cod, s = nex('render', p, '--formato', 'pop')
        self.assertNotEqual(cod, 0, s)
        self.assertIn('formato', s)

    def test_03_voz_do_trecho_inteiro(self):
        p = self.projeto(voz_dur=30)
        tp = ler(p / 'tempos.json')
        corte = tp['blocos'][1]['inicio']
        au = p / 'audio'                                             # voz por partes: so a primeira era lida
        ff('-i', au / 'voz.wav', '-ar', '48000', au / 'v48.wav')
        ff('-i', au / 'v48.wav', au / 'hook.wav')
        gravar(au / 'partes.json', {'modo': 'partes', 'partes': {}, 'inicios': {'hook': 0.0}})
        calado(amostra.amostra, p, de=0, ate=corte + 2)
        calado(amostra.aprovar, p)
        ff('-f', 'lavfi', '-i', f'sine=f=300:d={corte + 0.5}', '-f', 'lavfi', '-i', 'sine=f=900:d=30', '-filter_complex',
           '[0:a][1:a]concat=n=2:v=0:a=1,atrim=0:30', au / 'voz.wav')
        self.assertFalse(amostra.aprovada(p))

    def test_04_efeito_e_material_trocados(self):
        p = self.projeto(voz_dur=8)
        (p / 'sons').mkdir()
        ff('-f', 'lavfi', '-i', 'sine=f=500:d=0.2', p / 'sons' / 'pop.wav')
        gravar(p / 'sons' / 'biblioteca.json', [{'arquivo': 'pop.wav', 'tipo': 'pop'}])
        gravar(p / 'eventos.json', [{'t': 0.5, 'som_sugerido': 'pop'}])
        calado(amostra.amostra, p, de=0, ate=2, sfx=True)
        calado(amostra.aprovar, p)
        self.assertTrue(amostra.aprovada(p))
        ff('-f', 'lavfi', '-i', 'sine=f=900:d=0.2', p / 'sons' / 'pop.wav')
        self.assertFalse(amostra.aprovada(p))


class NadaSome(Base):
    def test_05_saida_nao_apaga_o_que_existe(self):
        p = curto(self.projeto(voz_dur=8))
        for nome, extra in (('notas.txt', ['--saida', 'notas.txt']), ('video.mp4', [])):
            (p / 'saida' / nome).write_bytes(b'meu trabalho')
            cod, s = nex('render', p, '--sem-amostra', *extra)
            self.assertNotEqual(cod, 0, s)
            self.assertEqual((p / 'saida' / nome).read_bytes(), b'meu trabalho')
        self.assertEqual(nex('render', p, '--sem-amostra', '--trocar')[0], 0)
        self.assertEqual(nex('render', p, '--sem-amostra')[0], 0)          # o que o motor fez, ele troca sozinho
        self.assertEqual(sorted(x.name for x in (p / 'saida').glob('.*parte*')), [])

    def test_06_recorte_que_falha_nao_apaga(self):
        v = self.tmp / 'c.mp4'
        ff('-f', 'lavfi', '-i', 'testsrc2=s=180x320:r=10:d=1', '-pix_fmt', 'yuv420p', v)
        est = self.tmp / 'estudio'
        (est / 'web').mkdir(parents=True)
        calado(midia.preparar, est, v, 'eu')
        antes = sorted(x.name for x in (est / 'web' / 'midia' / 'eu').rglob('*'))
        with self.assertRaises(Erro):
            calado(midia.preparar, est, v, 'eu', recorte=True, mascara=self.tmp / 'nao-existe.mp4', trocar=True)
        self.assertEqual(sorted(x.name for x in (est / 'web' / 'midia' / 'eu').rglob('*')), antes)
        outro = self.tmp / 'd.mp4'
        ff('-f', 'lavfi', '-i', 'color=red:s=180x320:r=10:d=1', '-pix_fmt', 'yuv420p', outro)
        with self.assertRaises(Erro):
            calado(midia.preparar, est, outro, 'eu')

    def test_07_decupagem_nao_escreve_fora_por_link(self):
        p = self.projeto()
        v = self.tmp / 'a.mp4'
        ff('-f', 'lavfi', '-i', 'color=red:s=90x160:r=30:d=2', '-pix_fmt', 'yuv420p', v)
        fora = self.tmp / 'fora'
        fora.mkdir()
        (fora / 'tira-01.jpg').write_bytes(b'x')
        base = p / 'referencia' / 'decupagem'
        base.mkdir(parents=True)
        for alvo in ('a', 'b/versoes'):
            (base / alvo).parent.mkdir(exist_ok=True)
            (base / alvo).symlink_to(fora, target_is_directory=True)
        (base / 'b' / 'decupagem.json').write_text(json.dumps({'sha': __import__('nexmotor.util').util.sha(v)}))
        (self.tmp / 'b.mp4').write_bytes(v.read_bytes())
        for video in (v, self.tmp / 'b.mp4'):
            with self.assertRaises(Erro):
                calado(decupagem.decupar, p, [video])
        self.assertEqual([x.name for x in fora.iterdir()], ['tira-01.jpg'])

    def test_16_eventos_editados_a_mao_ficam(self):
        p = self.projeto()
        saida = lambda t: subprocess.CompletedProcess([], 0, 'SONS=[{"t": %s, "som": "pop"}]' % t, '')      # noqa: E731
        with mock.patch.object(anim.subprocess, 'run', lambda *a, **k: saida(1)):
            calado(anim._eventos_do_formato, p, p, {})
        with mock.patch.object(anim.subprocess, 'run', lambda *a, **k: saida(2)):
            calado(anim._eventos_do_formato, p, p, {})
        self.assertEqual(ler(p / 'eventos.json')[0]['t'], 2)          # o gerado e atualizado
        gravar(p / 'eventos.json', [{'t': 7, 'som_sugerido': 'ding'}])
        with mock.patch.object(anim.subprocess, 'run', lambda *a, **k: saida(3)):
            calado(anim._eventos_do_formato, p, p, {})
        self.assertEqual(ler(p / 'eventos.json')[0]['t'], 7)


if __name__ == '__main__':
    unittest.main()

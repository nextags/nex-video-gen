"""Perfil do video no brief: proporcao, duracao, voz, legenda e estrutura (item 19)."""
import unittest

from comum import Base, calado, ff

from nexmotor import projeto, render, voz
from nexmotor.util import Erro, gravar, ler


class Perfil(Base):
    def test_padrao_continua_curto_vertical(self):
        p = self.projeto()
        self.assertEqual(projeto.perfil(p), {'proporcao': '9:16', 'largura': 1080, 'altura': 1920, 'duracao': [8, 90],
                                             'voz': True, 'legenda': True, 'estrutura': 'hook-body-cta', 'tipos_de_cena': []})

    def test_documentario_horizontal_sem_voz_nem_hook(self):
        p = self.projeto()
        gravar(p / 'brief.json', {'perfil': {'proporcao': '16:9', 'duracao': 600, 'voz': False, 'legenda': False, 'estrutura': 'livre'}})
        gravar(p / 'roteiro.json', {'formato': 'sob-medida', 'blocos': [{'plano': 'mapa', 'dur': 4}, {'plano': 'arquivo', 'dur': 6}]})
        (erros, avisos), _ = calado(projeto.validar, p)
        self.assertEqual(erros, [])
        self.assertFalse(any('9:16' in a for a in avisos))            # o sob medida desenha em qualquer proporcao
        gravar(p / 'roteiro.json', {'formato': 'palito', 'blocos': [{'plano': 'mapa', 'dur': 4}, {'plano': 'arquivo', 'dur': 6}]})
        (_, avisos), _ = calado(projeto.validar, p)
        self.assertTrue(any('so desenha em 9:16' in a for a in avisos))
        gravar(p / 'roteiro.json', {'formato': 'sob-medida', 'blocos': [{'plano': 'mapa', 'dur': 4}, {'plano': 'arquivo', 'dur': 6}]})
        calado(voz.sincronizar, p, quieto=True)
        tp = ler(p / 'tempos.json')
        self.assertEqual((tp['duracao'], tp['blocos'][1]['inicio']), (10, 4))
        (p / 'saida').mkdir(exist_ok=True)
        
        ff('-f', 'lavfi', '-i', 'testsrc2=s=1920x1080:r=2:d=520', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', p / 'saida' / 'video.mp4')
        ok, saida = calado(render.conferir, p)
        self.assertTrue(ok, saida)
        self.assertNotIn('1080x1920', saida)
        self.assertNotIn('voz', saida.lower())

    def test_qa_reprova_o_que_foge_do_perfil(self):
        p = self.projeto()
        gravar(p / 'brief.json', {'perfil': {'proporcao': '1:1', 'voz': False}})
        ff('-f', 'lavfi', '-i', 'testsrc2=s=1080x1920:r=10:d=10', '-pix_fmt', 'yuv420p', '-preset', 'ultrafast', p / 'saida' / 'video.mp4')
        ok, saida = calado(render.conferir, p)
        self.assertFalse(ok)
        self.assertIn('1080x1080', saida)

    def test_perfil_invalido(self):
        p = self.projeto()
        gravar(p / 'brief.json', {'perfil': {'proporcao': '3:7'}})
        with self.assertRaises(Erro):
            projeto.perfil(p)


if __name__ == '__main__':
    unittest.main()

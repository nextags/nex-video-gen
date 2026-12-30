"""O que a pessoa instala e salva mora na casa dela: atualizar a skill nao desfaz nada, e a pasta da skill nao e escrita."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest import mock

from comum import Base, RAIZ, calado

from nexmotor import anim
from nexmotor.util import Erro, gravar


def npm_falso(cmd, cwd=None, **k):
    """faz o que o npm faria, na pasta em que foi chamado"""
    cwd = Path(cwd or '.')
    if 'install' in cmd and '--silent' in cmd:
        for nome in ('three', 'playwright', 'gsap/dist'):
            (cwd / 'node_modules' / nome).mkdir(parents=True, exist_ok=True)
        (cwd / 'node_modules' / 'gsap' / 'dist' / 'gsap.min.js').write_text('window.gsap={}', encoding='utf-8')
    return subprocess.CompletedProcess(cmd, 0, '', '')


class Casa(Base):
    def setUp(self):
        super().setUp()
        self.kit = self.tmp / 'skill' / 'kit'
        self.kit.mkdir(parents=True)
        for nome in ('package.json', 'package-lock.json'):
            shutil.copy(RAIZ / 'motores' / 'animacao' / 'kit' / nome, self.kit)
        nada = {'chromium_do_playwright': lambda: False, 'chrome_do_sistema': lambda: None}           # computador limpo: sem navegador
        for alvo, valor in (('KIT', self.kit), ('CASA', self.tmp / 'casa'), *nada.items()):
            m = mock.patch.object(anim, alvo, valor)
            m.start()
            self.addCleanup(m.stop)
        m = mock.patch.dict(os.environ, {'NODE_PATH': '', 'NEX_CHROME': ''})                           # e sem pacotes apontados
        m.start()
        self.addCleanup(m.stop)

    def preparar(self):
        with mock.patch.object(anim.subprocess, 'run', side_effect=npm_falso) as r, mock.patch.object(anim, 'precisa'), \
                mock.patch.object(anim.shutil, 'which', side_effect=lambda x: x), mock.patch.object(anim, 'chromium_do_playwright', return_value=True):
            calado(anim.preparar)
        return r.call_args_list

    def test_prepara_fora_da_skill_e_reaproveita_na_atualizacao(self):
        antes = sorted(p.name for p in self.kit.iterdir())
        self.assertEqual(len(anim.pronto()), 4)
        self.preparar()
        self.assertEqual(sorted(p.name for p in self.kit.iterdir()), antes)          # a pasta da skill ficou como veio
        self.assertEqual(anim.pronto(), [])
        casa = anim.preparado()
        self.assertIn(self.tmp / 'casa', casa.parents)
        nova = self.tmp / 'skill-nova' / 'kit'                                       # chegou uma atualizacao, com os mesmos pacotes
        shutil.copytree(self.kit, nova)
        shutil.rmtree(self.kit)
        with mock.patch.object(anim, 'KIT', nova):
            self.assertEqual((anim.preparado(), anim.pronto()), (casa, []))
            env = anim.ambiente()
            self.assertEqual((env['NODE_PATH'], env['NEX_KIT']), (str(casa / 'node_modules'), str(casa)))
            (nova / 'package-lock.json').write_text('{}', encoding='utf-8')          # pacotes novos: pede para preparar, sem misturar
            self.assertEqual(len(anim.pronto()), 4)

    def test_quem_preparou_na_versao_antiga_continua(self):
        gravar(self.kit / 'ambiente.json', {'navegador': 'x'})
        self.assertEqual(anim.preparado(), self.kit)
        self.preparar()
        self.assertNotEqual(anim.preparado(), self.kit)

    def test_estilo_rapido_acha_os_pacotes_na_casa(self):
        casa = self.tmp / 'pacotes'
        (casa / 'vendor').mkdir(parents=True)
        cmd = [sys.executable, '-c', 'import anim,json;print(json.dumps(str(anim.PREPARADO)))']
        r = subprocess.run(cmd, cwd=RAIZ / 'motores' / 'animacao' / 'kit', env=dict(os.environ, NEX_KIT=str(casa), PYTHONDONTWRITEBYTECODE='1'),
                           capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(r.stdout), str(casa))

    def test_formato_salvo_vai_para_a_casa_e_soma_aos_prontos(self):
        web = self.tmp / 'p' / 'estudio' / 'sobmedida' / 'web'
        web.mkdir(parents=True)
        (web / 'cenas.js').write_text('x', encoding='utf-8')
        prontos = anim.formatos_salvos()
        self.assertIn('nanquim', prontos)
        with mock.patch.object(anim, 'SALVOS', self.tmp / 'casa' / 'formatos'):
            calado(anim.salvar_formato, self.tmp / 'p', 'meu')
            self.assertEqual(anim.formatos_salvos(), sorted([*prontos, 'meu']))
            self.assertEqual(anim.pasta_formato('meu'), self.tmp / 'casa' / 'formatos' / 'meu')
            self.assertEqual(anim.pasta_formato('nanquim'), RAIZ / 'formatos' / 'sob-medida' / 'nanquim')
            with self.assertRaises(Erro):
                anim.salvar_formato(self.tmp / 'p', 'nanquim', True)                 # nao cobre um formato que veio pronto

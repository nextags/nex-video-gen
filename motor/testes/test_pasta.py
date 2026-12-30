"""A pasta de videos fica pronta para o Claude e o Codex, e o que a pessoa ja tinha nela nao muda."""
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from comum import Base, RAIZ, calado

from nexmotor import pasta
from nexmotor.util import Erro

COM_LINK = unittest.skipIf(os.name == 'nt', 'link simbolico pede administrador no Windows, e a juncao guarda o caminho inteiro')


class Pasta(Base):
    def setUp(self):
        super().setUp()
        self.p = self.tmp / 'meus videos'
        self.motor = self.p / '.nex-video-gen'
        for nome in ('novo-video', 'nex-voz'):
            (self.motor / 'skills' / nome / 'scripts').mkdir(parents=True)
            (self.motor / 'skills' / nome / 'SKILL.md').write_text(nome, encoding='utf-8')
            shutil.copy(RAIZ / 'skills/novo-video/scripts/nex.py', self.motor / 'skills' / nome / 'scripts/nex.py')
        (self.motor / 'motor').mkdir()
        (self.motor / 'motor/nex.py').write_text('import sys; print("motor da pasta", *sys.argv[1:])', encoding='utf-8')

    def fazer(self, raiz=None):
        return calado(pasta.preparar, self.p, raiz or self.motor)[1]

    def test_claude_e_codex_acham_as_skills_e_o_motor(self):
        self.fazer()
        for onde in ('.claude/skills', '.agents/skills'):
            self.assertEqual((self.p / onde / 'novo-video/SKILL.md').read_text(encoding='utf-8'), 'novo-video')
            r = subprocess.run([sys.executable, self.p / onde / 'nex-voz/scripts/nex.py', 'lista'], capture_output=True, text=True, cwd=self.p,
                               env={k: v for k, v in os.environ.items() if k != 'NEX_VIDEO_GEN_HOME'})
            self.assertEqual(r.stdout.strip(), 'motor da pasta lista')
        for lugar in ('marcas', 'material', 'nex-videos'):
            self.assertTrue((self.p / lugar).is_dir())
        self.assertIn('novo-video', (self.p / 'AGENTS.md').read_text(encoding='utf-8'))
        self.assertEqual((self.p / 'CLAUDE.md').read_text(encoding='utf-8').strip(), '@AGENTS.md')

    @COM_LINK
    def test_a_pasta_pode_mudar_de_lugar(self):
        self.fazer()
        outra = self.tmp / 'outro lugar'
        self.p.rename(outra)
        self.assertTrue((outra / '.agents/skills/novo-video/SKILL.md').is_file())

    def test_o_que_a_pessoa_escreveu_fica(self):
        self.p.joinpath('AGENTS.md').write_text('Fale comigo em portugues.\n', encoding='utf-8')
        self.p.joinpath('CLAUDE.md').write_text('Regra minha.\n', encoding='utf-8')
        self.p.joinpath('.gitignore').write_text('segredo.txt\n.env', encoding='utf-8')
        (self.p / '.claude/skills/nex-voz').mkdir(parents=True)
        (self.p / '.claude/skills/nex-voz/SKILL.md').write_text('a minha', encoding='utf-8')
        saida = self.fazer()
        self.assertIn('.claude/skills/nex-voz', saida)
        self.assertEqual((self.p / '.claude/skills/nex-voz/SKILL.md').read_text(encoding='utf-8'), 'a minha')
        with open(self.p / 'AGENTS.md', 'a', encoding='utf-8') as f:
            f.write('\nDepois do trecho.\n')
        antes = {n: (self.p / n).read_text(encoding='utf-8') for n in ('AGENTS.md', 'CLAUDE.md', '.gitignore')}
        self.fazer()
        self.assertEqual(antes, {n: (self.p / n).read_text(encoding='utf-8') for n in antes})              # rodar de novo nao repete nada
        self.assertTrue(antes['AGENTS.md'].startswith('Fale comigo em portugues.\n') and antes['AGENTS.md'].endswith('\nDepois do trecho.\n'))
        self.assertTrue(antes['CLAUDE.md'].startswith('Regra minha.\n') and '@AGENTS.md' in antes['CLAUDE.md'])
        self.assertEqual(antes['.gitignore'].splitlines().count('.env'), 1)
        self.assertTrue(antes['.gitignore'].startswith('segredo.txt\n'))

    @COM_LINK
    def test_atalho_de_outra_skill_com_o_mesmo_nome_fica(self):
        minha = self.tmp / 'minhas/nex-voz'
        minha.mkdir(parents=True)
        (self.p / '.agents/skills').mkdir(parents=True)
        os.symlink(minha, self.p / '.agents/skills/nex-voz')
        self.assertIn('.agents/skills/nex-voz', self.fazer())
        self.assertEqual((self.p / '.agents/skills/nex-voz').resolve(), minha.resolve())

    @COM_LINK
    def test_nada_e_gravado_fora_da_pasta(self):
        fora = self.tmp / 'fora'
        (fora / 'skills').mkdir(parents=True)
        (fora / 'regras.md').write_text('de todos os projetos', encoding='utf-8')
        for nome, alvo in (('AGENTS.md', fora / 'regras.md'), ('.claude', fora), ('.gitignore', fora / 'nao-existe'), ('.git', fora), ('.gitignore', self.p / 'outro'),
                           ('AGENTS.md', self.p / '.agents/skills/novo-video/SKILL.md'), ('marcas', self.motor / 'skills')):
            os.symlink(alvo, self.p / nome)
            with self.assertRaisesRegex(Erro, 'Nada foi mudado'):
                self.fazer()
            (self.p / nome).unlink()
        self.assertEqual(sorted(x.name for x in fora.rglob('*')), ['regras.md', 'skills'])
        self.assertEqual((fora / 'regras.md').read_text(encoding='utf-8'), 'de todos os projetos')
        self.assertEqual([x.name for x in self.p.iterdir()], ['.nex-video-gen'])

    def test_marca_do_trecho_estragada_nao_apaga_texto(self):
        self.fazer()
        arq = self.p / 'AGENTS.md'
        inteiro = arq.read_text(encoding='utf-8')
        for ruim in (inteiro.replace(pasta.FIM, '') + 'texto meu', inteiro + 'texto meu\n' + inteiro, pasta.FIM + 'texto meu' + pasta.INICIO):
            arq.write_text(ruim, encoding='utf-8')
            with self.assertRaisesRegex(Erro, 'Nada foi mudado'):
                self.fazer()
            self.assertEqual(arq.read_text(encoding='utf-8'), ruim)

    @COM_LINK
    def test_atalho_da_pessoa_fica_e_o_nosso_quebrado_sai(self):
        onde = self.p / '.claude/skills'
        onde.mkdir(parents=True)
        outro = self.tmp / 'outro-clone'
        shutil.copytree(self.motor, outro)
        os.symlink(self.tmp / 'disco externo/minha', onde / 'minha')                                       # quebrado, mas e da pessoa
        os.symlink(outro / 'skills/nex-voz', onde / 'nex-voz')                                             # outra copia do nex, escolhida por ela
        os.symlink('/antes/.nex-video-gen/skills/novo-video', onde / 'novo-video')                         # a pasta mudou de lugar
        os.symlink('/antes/.nex-video-gen/skills/nex-saiu', onde / 'nex-saiu')                             # a skill nao existe mais
        os.symlink('/Volumes/backup/.nex-video-gen/skills/minha2', onde / 'minha2')                        # disco desligado
        (self.motor / 'skills/nex-resto/scripts/__pycache__').mkdir(parents=True)                          # a atualizacao tirou a skill e sobrou a pasta
        os.symlink('../../.nex-video-gen/skills/nex-resto', onde / 'nex-resto')
        self.assertIn('.claude/skills/nex-voz', self.fazer())
        self.assertFalse((onde / 'nex-resto').is_symlink())
        self.assertTrue((onde / 'minha').is_symlink() and (onde / 'minha2').is_symlink())
        self.assertEqual((onde / 'nex-voz').resolve(), (outro / 'skills/nex-voz').resolve())
        self.assertEqual((onde / 'novo-video').resolve(), (self.motor / 'skills/novo-video').resolve())
        self.assertFalse((onde / 'nex-saiu').is_symlink())

    @unittest.skipUnless(shutil.which('git'), 'sem git')
    def test_git_ve_o_material_e_as_skills_da_pessoa(self):
        self.fazer()
        some = lambda x: subprocess.run(['git', '-C', self.p, 'check-ignore', '-q', x]).returncode == 0      # noqa: E731
        self.assertFalse(some('material/gravacao.mp4') or some('.claude/skills/nex-minha/SKILL.md') or some('nex-videos/a/roteiro.md'))
        self.assertTrue(some('.env') and some('nex-videos/a/saida/video.mp4') and some('.nex-video-gen/motor/nex.py'))

    @COM_LINK
    def test_um_arquivo_so_para_os_dois(self):
        self.p.joinpath('CLAUDE.md').write_text('Regra minha.\n', encoding='utf-8')
        os.symlink('CLAUDE.md', self.p / 'AGENTS.md')
        self.fazer()
        texto = (self.p / 'CLAUDE.md').read_text(encoding='utf-8')
        self.assertTrue(texto.startswith('Regra minha.\n') and 'novo-video' in texto)
        self.assertNotIn('@AGENTS.md', texto)

    def test_com_plugin_so_a_pasta(self):
        raiz = self.tmp / 'plugins/cache/nex-video-gen/nex-video-gen/1'
        shutil.copytree(self.motor, raiz)
        shutil.rmtree(self.motor)
        self.fazer(raiz)
        self.assertFalse((self.p / '.claude').exists() or (self.p / '.agents').exists())
        self.assertIn('plugin', (self.p / 'AGENTS.md').read_text(encoding='utf-8'))
        with self.assertRaisesRegex(Erro, 'plugin'):
            calado(pasta.atualizar, self.p, raiz)

    def test_lugar_errado_nao_cria_nada(self):
        for ruim in (self.motor, self.motor / 'skills', Path.home()):
            with self.assertRaises(Erro):
                calado(pasta.preparar, ruim, self.motor)
        self.assertFalse((self.motor / 'marcas').exists())

    @unittest.skipIf(os.name == 'nt' or not hasattr(os, 'geteuid') or os.geteuid() == 0, 'permissao de pasta')
    def test_pasta_protegida_diz_o_que_fazer(self):
        (self.p / '.agents').mkdir()
        (self.p / '.agents').chmod(0o500)
        self.addCleanup((self.p / '.agents').chmod, 0o700)
        with self.assertRaisesRegex(Erro, 'liberacao'):
            calado(pasta.preparar, self.p, self.motor)

    def test_sem_pillow(self):
        falso = self.tmp / 'sem/PIL'
        falso.mkdir(parents=True)
        (falso / '__init__.py').write_text('raise ImportError', encoding='utf-8')
        r = subprocess.run([sys.executable, RAIZ / 'motor/nex.py', 'pasta', self.tmp / 'nova'], capture_output=True, text=True,
                           env={**os.environ, 'PYTHONPATH': str(falso.parent)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('Pillow', r.stdout)
        self.assertTrue((self.tmp / 'nova/.agents/skills/novo-video/SKILL.md').is_file())

    @COM_LINK
    def test_atalho_para_um_clone_que_sumiu_fica_e_avisa(self):
        fora = self.tmp / 'nex-video-gen'
        shutil.copytree(self.motor, fora)
        self.fazer(fora)                                                                                   # clone fora da pasta: atalho com o caminho inteiro
        fora.rename(self.tmp / 'guardado')
        self.assertIn('apague e rode de novo', self.fazer())
        self.assertTrue((self.p / '.claude/skills/nex-voz').is_symlink())

    @unittest.skipUnless(shutil.which('git'), 'sem git')
    def test_atualizar_traz_a_skill_nova(self):
        def git(onde, *a):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-C', onde, *a], check=True, capture_output=True)
        origem = self.tmp / 'origem'
        shutil.copytree(self.motor, origem)
        shutil.copy(RAIZ / 'motor/nex.py', origem / 'motor/nex.py')
        shutil.copytree(RAIZ / 'motor/nexmotor', origem / 'motor/nexmotor', ignore=shutil.ignore_patterns('__pycache__'))
        git(origem, 'init', '-q'); git(origem, 'add', '-A'); git(origem, 'commit', '-qm', '1')
        shutil.rmtree(self.motor)
        subprocess.run(['git', 'clone', '-q', origem, self.motor], check=True, capture_output=True)
        self.fazer()
        (origem / 'skills/nex-nova').mkdir()
        (origem / 'skills/nex-nova/SKILL.md').write_text('nova', encoding='utf-8')
        git(origem, 'add', '-A'); git(origem, 'commit', '-qm', '2')
        with mock.patch.object(subprocess, 'call', lambda c: subprocess.run(c, capture_output=True).returncode):
            r, _ = calado(pasta.atualizar, self.p, self.motor)
        self.assertEqual(r, 0)
        self.assertEqual((self.p / '.claude/skills/nex-nova/SKILL.md').read_text(encoding='utf-8'), 'nova')


if __name__ == '__main__':
    unittest.main()

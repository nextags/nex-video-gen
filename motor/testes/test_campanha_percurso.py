"""O caminho inteiro, com o render de verdade: video do motor com legenda queimada -> pecas -> lote -> troca de um hook ->
lote parcial -> leitura. E os comandos da skill, como estao escritos nela."""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_campanha import Base, campanha, dito, ff, json_, quieto, sha, video
from nexmotor import projeto, render, voz

RAIZ = Path(__file__).resolve().parent.parent.parent
SKILL = (RAIZ / 'skills/nex-campanha/SKILL.md').read_text(encoding='utf-8')
TUDO = SKILL + (RAIZ / 'skills/nex-campanha/references/montagem.md').read_text(encoding='utf-8')      # os comandos das pecas ficam la
COMANDOS = [c.split('#')[0].strip() for bloco in re.findall(r'```bash\n(.*?)```', TUDO, re.S) for linha in bloco.splitlines()
            for c in linha.split('&&') if re.match(r'\s*(nex|\$NEX) ', c)]


class Percurso(Base):
    TEMPOS = ((0.1, 0.6), (1.36, 1.44), (1.5, 1.8), (1.8, 2.0), (2.0, 2.3), (2.4, 2.8))      # a emenda tem 60 ms

    def gravar(self, proj, hook, freq):
        """roteiro, voz (um tom em cada fala), tempos e render, na ordem da skill"""
        falas = (('hook', hook), ('body', 'Separe tres tarefas'), ('cta', 'Salve'))
        json_(proj / 'roteiro.json', {'formato': 'limpo', 'blocos': [
            {'parte': p, 'fala': f, 'cena': 'titulo', 'tela': f} for p, f in falas]})
        json_(proj / 'estilo.json', {'transicao': 'corte'})
        fala = '+'.join(f'between(t,{a},{b})' for a, b in ((0.1, 1.44), (1.5, 2.3), (2.4, 2.8)))
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', f"sine=f={freq}:d=2.9:r=48000,volume='0.3*({fala})':eval=frame", proj / 'fala.wav')
        json_(proj / 'palavras.json', [{'p': w, 'i': i, 'f': f} for w, (i, f) in zip(' '.join(f for _p, f in falas).split(), self.TEMPOS)])
        quieto(voz.importar, proj, proj / 'fala.wav')
        quieto(voz.sincronizar, proj, palavras=proj / 'palavras.json')
        quieto(render.renderizar, proj, legendas=True, barra=False)

    def legenda(self, anuncio, t):
        """largura da caixa da legenda queimada, na faixa acima das letras"""
        linha = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', str(anuncio), '-frames:v', '1', '-vf', 'crop=iw:2:0:1290',
                                '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout[:1080]
        return sum(x < 70 for x in linha)

    def test_do_render_a_leitura(self):
        c, p = self.p / 'campanha', self.p / 'nex-videos/prova'
        p.mkdir(parents=True)
        self.gravar(p, 'Pare. Ja!', 440)
        quieto(campanha.cortar, c, p, 'H01,B01,C01')
        for plural, i, f in (('hooks', 'H02', 600), ('bodies', 'B02', 330)):                 # gravadas pelo usuario
            video(c / plural / f'{i}.mp4', 1.0, tam='540x960', freq=f)
        json_(c / 'campanha.json', {'preset': 'ultrafast'})
        self.p = c
        self.montar()
        self.assertEqual(len(self.anuncios()), 1)                                            # a amostra
        self.montar()
        antigos = {f: sha(f) for f in self.anuncios()}
        self.assertEqual(len(antigos), 4)
        self.medir(*[(f'{h}_{b}_C01', {'impressoes': '4000', 'retencao_3s': '70%' if h == 'H01' else '30%', 'cliques': '90'})
                     for h in ('H01', 'H02') for b in ('B01', 'B02')])
        self.assertIn('melhor: H01', dito(campanha.resultado, c))

        # troca de um hook: a voz e o render novos so mudam o H01
        nova = quieto(projeto.variacao, p, 'hook')
        self.gravar(nova, 'Olha. So!', 520)
        quieto(campanha.cortar, c, nova, 'H01,-,-', True)
        planilha = (c / 'campanha.csv').read_bytes()
        self.assertEqual(self.montar(lote=1)['resta'], 1)                                    # lote parcial
        self.assertEqual({f: sha(f) for f in antigos}, antigos)
        self.assertTrue((c / 'campanha.csv').read_bytes().startswith(planilha))
        vigentes = quieto(campanha.atual, c)
        self.assertEqual([n.split('-')[0] for n in vigentes], ['H01_B01_C01', 'H02_B01_C01', 'H02_B02_C01'])
        tela = dito(campanha.resultado, c)
        self.assertIn('ATENCAO: 2 linha(s)', tela)
        self.assertNotIn('melhor: H01', tela)
        self.medir(*[(x['anuncio'], dict(x, impressoes='4000', retencao_3s='60%' if x['anuncio'] == vigentes[0] else x['retencao_3s']))
                     for x in self.linhas()])
        self.assertIn('H01: 60.00%  (4000 impressoes)', dito(campanha.resultado, c))         # so o arquivo novo

        # legenda queimada: a do hook acaba com o hook, a do body ja esta certa no primeiro quadro dele
        for ad in self.anuncios('H01_B01_C01'):
            hook, body = (json.loads(next((c / 'pecas-prontas').glob(f'{i}-*.json')).read_text()) for i in ('H01', 'B01'))
            emenda = hook['duracao']
            self.assertGreater(self.legenda(ad, 0.2), 60)
            cheia = self.legenda(ad, emenda + body['duracao'] / 2)
            self.assertGreater(cheia, 300)
            self.assertAlmostEqual(self.legenda(ad, emenda + 0.04), cheia, delta=6)
            self.assertLess(self.legenda(ad, emenda - 0.1), cheia - 60)


class Skill(unittest.TestCase):
    @unittest.skipUnless(shutil.which('zsh'), 'precisa de zsh')
    def test_primeiro_comando_da_skill_no_zsh(self):                                         # bloqueio 13
        with tempfile.TemporaryDirectory() as t:
            base = Path(t) / 'pasta com espaco'
            base.symlink_to(RAIZ / 'skills/nex-campanha')
            preparo = re.search(r'```bash\n(.*?)```', SKILL, re.S).group(1).replace('<pasta base desta skill>', str(base))
            comando = next(c for c in COMANDOS if '--plano' in c).replace('<pasta>', t)
            r = subprocess.run(['zsh', '-fc', preparo + comando], capture_output=True, text=True,
                               env={'PATH': f'{Path(sys.executable).parent}:/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin'})
            self.assertIn('0 hooks x 0 bodies', r.stdout, r.stderr)

    def test_todos_os_comandos_da_skill_existem(self):
        sys.path.insert(0, str(RAIZ / 'motor'))
        import nex
        soltos = re.findall(r'`(nex [^`]+)`', TUDO)
        opcoes = [f'nex campanha <p> {x}' for x in re.findall(r'`(--pecas=[^`]+)`', TUDO)]
        self.assertGreater(len(COMANDOS + soltos + opcoes), 12)
        for c in COMANDOS + soltos + opcoes:
            args = re.sub(r'<[^>]*>', '/nao-existe', c).split()
            with self.subTest(c), mock.patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()) as erro:
                with self.assertRaises(SystemExit) as saiu:
                    nex.main()
                self.assertEqual(saiu.exception.code, 1, erro.getvalue())       # 2 seria comando ou opcao que nao existe

    def test_avisos_que_a_skill_precisa_dar(self):
        self.assertTrue((RAIZ / 'skills/nex-campanha' / re.search(r'`(\S+escrita\.md)`', SKILL).group(1)).is_file())
        self.assertIn('"transicao": "corte"', TUDO)
        self.assertRegex(SKILL, r'repita esta linha')
        self.assertTrue(any('nex voz <variação>' in c and '--so hook' in c for c in COMANDOS), COMANDOS)     # revisao 5, item 1

    def test_numeros_ditos_pelo_usuario_dispensam_a_pergunta_da_escala(self):            # item 11: a escala do metodo nao muda
        self.assertIn('| cheia | 50 x 5 x 3 | 750 |', SKILL)
        self.assertRegex(SKILL, r'"50-3-5"\? Não pergunte')


if __name__ == '__main__':
    unittest.main()

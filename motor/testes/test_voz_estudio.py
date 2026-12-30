"""Voz de estudio: a mesma cadeia em todos os caminhos, no mesmo tempo do original e sem o volume balancar."""
import re
import unittest
from pathlib import Path
from unittest import mock

from comum import Base, calado, ff

from nexmotor import longo, midia, montagem, pessoa, projeto, render, som, voz, vozestudio
from nexmotor.util import MOTOR, gravar, ler

try:
    import numpy as np
except ImportError:
    np = None
SR = 48000
FALAS = [(.5, 1.6), (2.1, 3.4), (3.9, 5.2), (5.8, 7.5)]


def fala_falsa(dur=8.0, chiado=.0, semente=1):
    """silabas de harmonicos com a cor de uma voz abafada; a segunda metade e 10 dB mais baixa"""
    r, t = np.random.default_rng(semente), np.arange(int(dur * SR)) / SR
    tom = 2 * np.pi * np.cumsum(125 + 12 * np.sin(2 * np.pi * .7 * t)) / SR
    x = sum(np.sin(k * tom) / k ** 1.6 for k in range(1, 60))
    vale = np.zeros(len(t))
    for a, b in FALAS:
        m = (t >= a) & (t < b)
        vale[m] = np.abs(np.sin(np.pi * 4.2 * (t[m] - a))) ** .6 * (1 if a < 3.5 else .32)
    return (x * vale * .16 + chiado * r.standard_normal(len(t))).astype(np.float32)


@unittest.skipUnless(np, 'precisa do numpy')
class VozDeEstudio(Base):
    def setUp(self):
        super().setUp()
        self.V = vozestudio.peca()
        p = mock.patch.object(self.V, 'regioes_de_fala', lambda x, sr=SR: list(FALAS) if len(x) and float(np.abs(x).max()) > .02 else [])
        p.start()
        self.addCleanup(p.stop)

    def com_voz(self, x, nome='voz-curta'):
        p = self.projeto(nome)
        (p / 'audio').mkdir(exist_ok=True)
        self.V.gravar(p / 'audio' / 'voz.wav', x)
        return p

    def atraso(self, a, b):
        n = min(len(a), len(b))
        c = np.fft.irfft(np.fft.rfft(b[:n], 2 * n) * np.conj(np.fft.rfft(a[:n], 2 * n)))
        k = int(np.argmax(np.abs(c)))
        return k if k < n else k - 2 * n

    def test_mesmo_tempo_volume_certo_e_original_intacto(self):
        x = fala_falsa(chiado=.002)
        p = self.com_voz(x)
        antes = (p / 'audio' / 'voz.wav').read_bytes()
        (arq, f), texto = calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')
        y = self.V.ler(arq)
        self.assertEqual((p / 'audio' / 'voz.wav').read_bytes(), antes)
        self.assertEqual(len(y), len(x))
        self.assertLessEqual(abs(self.atraso(x, y)), SR // 500)                                     # 2 ms: a boca nao sai do lugar
        m = self.V.loudness(y)
        self.assertAlmostEqual(m['lufs'], -15, delta=.4)
        self.assertLessEqual(m['pico_dbtp'], -1.4)
        self.assertIn(f['como'], ('ia', 'filtros'))
        self.assertIn('voz de estudio', texto)

    def test_nao_refaz_e_nao_trata_duas_vezes(self):
        p = self.com_voz(fala_falsa())
        (arq, _), _t = calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')
        with mock.patch.object(vozestudio, 'tratar', side_effect=AssertionError('refez')):
            self.assertEqual(calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')[0][0], arq)
            self.assertEqual(calado(vozestudio.tratada, p, arq)[0], (arq, {'como': 'pronta'}))
            copia = self.tmp / 'copia.wav'                                                            # a marca passa pela importacao
            ff('-i', arq, '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', copia)
            self.assertTrue(vozestudio.ja_pronta(copia))
        self.V.gravar(p / 'audio' / 'voz.wav', fala_falsa(semente=2, chiado=.001))                    # gravacao nova: a tomada velha sai
        novo = calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')[0][0]
        self.assertNotEqual(novo, arq)
        self.assertEqual([f.name for f in (p / 'audio' / 'estudio').glob('*.wav')], [novo.name])

    def test_som_do_lugar_e_projeto_desligado_ficam_como_sao(self):
        p = self.com_voz(np.zeros(SR * 3, np.float32) + .001)
        self.assertEqual(calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')[0], (p / 'audio' / 'voz.wav', {'como': 'sem-fala'}))
        q = self.com_voz(fala_falsa(), 'outro')
        gravar(q / 'brief.json', {'voz_estudio': False})
        self.assertEqual(vozestudio.tratada(q, q / 'audio' / 'voz.wav')[1]['como'], 'desligada')

    def test_abafada_ganha_clareza_e_frase_baixa_sobe(self):
        x = fala_falsa()
        y = self.V.tratar(x, fala=FALAS)[0]
        c = list(self.V.CURVA)
        alto = [i for i, f in enumerate(c) if 2000 <= f <= 5000]
        self.assertGreater(np.mean((self.V.tercos(y) - self.V.tercos(x))[alto]), 1.5)
        nivel = lambda z, a, b: float(self.V.db(np.sqrt(np.mean(z[int(a * SR):int(b * SR)] ** 2))))      # noqa: E731
        antes, depois = (nivel(z, .5, 3.4) - nivel(z, 3.9, 7.5) for z in (x, y))
        self.assertGreater(antes - depois, 2.5)

    def test_gravacao_longa_passa_por_blocos_sem_emenda(self):
        x = np.tile(fala_falsa(), 9)                                                                  # 72 s: passa do bloco de um minuto
        y, _ = self.V.cor(x)
        com_emenda = self.V.conter_s(x)
        for z in (y, com_emenda):
            self.assertEqual(len(z), len(x))
            self.assertLess(float(np.abs(np.diff(z[SR * 60 - 200:SR * 60 + 200])).max()), float(np.abs(np.diff(z)).max()) + 1e-6)
        curto = self.V.conter_s(x[:SR * 60])
        self.assertLess(float(np.abs(curto[SR * 20:SR * 50] - com_emenda[SR * 20:SR * 50]).max()), .02)

    def test_quando_a_ia_come_palavra_metade_do_original_volta(self):
        if not vozestudio.isolador():
            self.skipTest('sem a IA do Mac')
        x, ouvidas = fala_falsa(chiado=.02), iter([80.0, 60.0, 74.0])
        with mock.patch.object(vozestudio, '_ouvinte', lambda: lambda arq: next(ouvidas)), mock.patch.object(self.V, 'limpeza', lambda *a: 12.0):
            (_y, _a, feito, _f, _c), _ = calado(vozestudio.tratar, x)
        self.assertIn('metade do som original', feito[0])
        self.assertIn('92%', feito[-1])

    def test_ia_que_falha_cai_nos_filtros(self):
        ruim = self.tmp / 'isola-ruim'
        ruim.write_text('#!/bin/sh\necho quebrou >&2\nexit 1\n')
        ruim.chmod(0o755)
        with mock.patch.object(vozestudio, 'isolador', lambda: ruim):
            (_y, _a, feito, _f, como), texto = calado(vozestudio.tratar, fala_falsa(chiado=.004))
        self.assertEqual(como, 'filtros')
        self.assertIn('quebrou', texto)

    def test_na_mixagem_a_voz_entra_tratada_e_a_musica_nao_respira(self):
        p, mus = self.com_voz(fala_falsa()), self.tmp / 'musica.wav'
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=12', '-af', "volume='if(lt(t,6),0.5,0.05)':eval=frame", mus)
        calado(som.faixa, p, 8.0)
        self.assertIn(ler(p / 'saida' / 'mix.json')['vozes'][0]['como'], ('ia', 'filtros'))
        (p / 'audio' / 'voz.wav').unlink()
        calado(som.faixa, p, 12.0, str(mus))
        z = self.V.ler(p / 'saida' / 'mix.wav')
        nivel = lambda a, b: float(self.V.db(np.sqrt(np.mean(z[int(a * SR):int(b * SR)] ** 2))))          # noqa: E731
        self.assertAlmostEqual(nivel(2, 5) - nivel(8, 11), 20, delta=1.0)                             # a musica fica com a dinamica que tem

    def test_comando_entrega_ao_lado_e_nao_escreve_por_cima(self):
        w, v = self.tmp / 'g.wav', self.tmp / 'g.mp4'
        self.V.gravar(w, fala_falsa())
        ff('-f', 'lavfi', '-i', 'color=c=gray:s=160x90:d=8', '-i', w, '-c:a', 'aac', v)
        antes = v.read_bytes()
        a = mock.Mock(cmd='voz-estudio', arquivo=str(v), saida=None, original=None)
        calado(vozestudio.executar, a)
        self.assertEqual(v.read_bytes(), antes)
        self.assertTrue(vozestudio.ja_pronta(self.tmp / 'g-estudio.mp4'))
        with self.assertRaises(Exception):
            calado(vozestudio.executar, a)

    def test_o_mestre_nao_passa_do_pico_nem_sem_compressao(self):
        p, estalo = self.projeto(), self.tmp / 'estalo.wav'
        r = np.random.default_rng(5)
        x = np.zeros(SR * 4, np.float32)
        for k in range(6):                                                                            # estalo seco: o pico real mora entre as amostras
            i = int((.4 + .55 * k) * SR)
            x[i:i + 900] += (r.standard_normal(900) * np.exp(-np.arange(900) / 90)).astype(np.float32) * .3
        self.V.gravar(estalo, x)
        lufs, _pico = som.nivelar(estalo, p / 'saida' / 'm.wav')
        self.assertLessEqual(som.medir(p / 'saida' / 'm.wav')[1], -.9)
        self.assertGreater(lufs, -30)

    def test_a_conferencia_final_acusa_voz_crua(self):
        for como, passou in (('nenhum', False), ('sem-fala', None), ('ia', True), ('filtros', True)):
            self.assertIs(render.voz_tratada([{'arquivo': 'audio/voz.wav', 'como': como}])[0], passou)
        self.assertIsNone(render.voz_tratada(None))                                                   # video de versao antiga: a ficha nao diz

    def test_dois_clipes_de_mesmo_nome_e_tomada_editada_ficam(self):
        p, tomadas = self.projeto(), []
        for k, pasta in enumerate(('a', 'b')):
            (p / 'midia' / pasta).mkdir(parents=True)
            self.V.gravar(p / 'midia' / pasta / 'entrevista.wav', fala_falsa(semente=k + 1, chiado=.001 * (k + 1)))
            tomadas.append(calado(vozestudio.tratada, p, p / 'midia' / pasta / 'entrevista.wav')[0][0])
        self.assertTrue(tomadas[0].exists() and tomadas[1].exists())
        with open(tomadas[0], 'ab') as f:
            f.write(b'mexi aqui')
        self.V.gravar(p / 'midia' / 'a' / 'entrevista.wav', fala_falsa(semente=7, chiado=.003))
        nova = calado(vozestudio.tratada, p, p / 'midia' / 'a' / 'entrevista.wav')[0][0]
        self.assertNotEqual(nova, tomadas[0])
        self.assertTrue(tomadas[0].exists(), 'a tomada que a pessoa editou sumiu')

    def test_falha_passageira_da_ia_nao_fica_guardada(self):
        p, ruim = self.com_voz(fala_falsa(chiado=.004)), self.tmp / 'isola-ruim'
        ruim.write_text('#!/bin/sh\nexit 1\n')
        ruim.chmod(0o755)
        with mock.patch.object(vozestudio, 'isolador', lambda: ruim):
            self.assertEqual(calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')[0][1]['como'], 'filtros')
            with mock.patch.object(vozestudio, 'tratar', side_effect=RuntimeError('tentou de novo')), self.assertRaisesRegex(RuntimeError, 'de novo'):
                calado(vozestudio.tratada, p, p / 'audio' / 'voz.wav')

    def test_desligar_no_brief_vale_para_o_video_longo(self):
        p = self.com_voz(fala_falsa())
        gravar(p / 'brief.json', {'voz_estudio': False})
        (p / 'longo').mkdir()
        self.assertFalse(vozestudio.ligada(p / 'longo'))

    def test_primeira_trilha_atraso_e_video_mudo(self):
        w, v, mudo = self.tmp / 'g.wav', self.tmp / 'duas.mp4', self.tmp / 'mudo.mp4'
        self.V.gravar(w, fala_falsa())
        cor = ('-f', 'lavfi', '-i', 'color=c=gray:s=160x90:d=8:r=30')
        ff(*cor, '-itsoffset', '0.5', '-i', w, '-f', 'lavfi', '-i', 'sine=f=900:d=8', '-map', '0:v', '-map', '1:a', '-map', '2:a',      # a 2a tem mais canais
           '-ac:a:0', '1', '-ac:a:1', '2', '-c:a', 'aac', v)
        x, y = self.V.ler(w), self.V.ler(v)
        self.assertAlmostEqual(self.atraso(x, y) / SR, .5, delta=.03)
        d = self.tmp / 'clipe'
        d.mkdir()
        midia._quadros(v, d, False, None, True, 160, '')
        self.assertAlmostEqual(self.atraso(x, self.V.ler(d / 'audio.wav')) / SR, .5, delta=.03)        # a boca continua junto da voz
        ff(*cor, mudo)
        self.assertEqual(vozestudio.tratada(self.projeto(), mudo), (mudo, {'como': 'sem-fala'}))
        with self.assertRaisesRegex(Exception, 'nao encontrei fala'):
            calado(vozestudio.executar, mock.Mock(cmd='voz-estudio', arquivo=str(mudo), saida=None, original=None))

    def test_base_e_refeita_quando_a_voz_muda(self):
        d, feitas = self.tmp / 'pessoa', []
        (d / 'fala').mkdir(parents=True)
        (d / 'fala' / 'montagem.json').write_text('[]')
        (d / 'base.mp4').write_bytes(b'x')
        pj = mock.Mock(d=d, fala=d / 'fala', originais=['g.mp4'])
        gravar(d / 'voz-0.json', {'chave': 'nova'})
        with mock.patch.object(pessoa, '_montagem'), mock.patch.object(pessoa, 'base', lambda *a: feitas.append(1)):
            for vozes, vezes in ((['nova'], 0), (['velha'], 1)):
                gravar(d / 'base.json', {'montagem': pessoa._sha_arq(d / 'fala' / 'montagem.json'), 'vozes': vozes})
                pessoa._base(pj, None)
                self.assertEqual(len(feitas), vezes)

    def test_partes_que_ja_vieram_tratadas_nao_passam_de_novo(self):
        p = self.projeto()
        q = self.com_voz(fala_falsa(), 'outro')
        pronta = calado(vozestudio.tratada, q, q / 'audio' / 'voz.wav')[0][0]
        for parte in voz.partes_de(ler(p / 'roteiro.json')):
            calado(voz.importar, p, pronta, parte)
        self.assertTrue(vozestudio.ja_pronta(p / 'audio' / 'voz.wav'))

    def test_a_orientacao_visual_e_cobrada_so_em_projeto_novo(self):
        p = self.projeto()                                                                            # o exemplo nao tem o campo
        self.assertNotIn('orientacao', dict((a, c) for a, _b, c in projeto.proximo(p)[1])['1 Briefing'])
        b = ler(p / 'brief.json')
        gravar(p / 'brief.json', {**b, 'orientacao': ''})
        self.assertIn('falta: orientacao', projeto.proximo(p)[1][0][2])
        self.assertIn('orientacao', projeto.CAMPOS_BRIEF)

    def test_nenhum_caminho_volta_ao_volume_que_balanca(self):
        """o loudnorm de uma passada muda o ganho no meio do som: so pode servir para medir"""
        for f in [*(MOTOR / 'nexmotor').glob('*.py'), *Path(vozestudio.PECAS).glob('*.py')]:
            for linha in f.read_text(encoding='utf-8').splitlines():
                if re.search(r'loudnorm=(?!print_format=json)', linha):
                    self.fail(f'{f.name}: {linha.strip()[:120]}')

    def test_os_caminhos_da_voz_passam_pelo_mesmo_lugar(self):
        for modulo, quantos in ((som, 2), (longo, 1), (montagem, 1)):
            self.assertEqual(Path(modulo.__file__).read_text(encoding='utf-8').count('vozestudio.tratada('), quantos, modulo.__name__)
        self.assertIn('vozestudio.tratar(', Path(pessoa.__file__).read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()

"""Defeitos apontados nas revisoes da montagem em escala: som, retomada, colisoes e leitura."""
import json
import shutil
import unittest
import wave
from unittest import mock

from test_campanha import Base, amostras, campanha, dito, ff, lufs, quieto, sonda, video
from nexmotor import util
from nexmotor.util import Erro


def mudo(*_a, **_k):
    raise OSError('disco cheio')


class ComPeca(Base):
    def padronizar(self, **peca):
        """(o que o motor anotou, caminho sem extensao) da peca H01"""
        self.cfg(hooks=[dict(peca, id='H01')])
        cfg, pecas = campanha.carregar(self.p)
        p = pecas['hooks'][0]
        return quieto(campanha.padronizar, self.p, cfg, p), self.p / 'pecas-prontas' / f'H01-{p["sig"]}'


class Sincronia(ComPeca):
    def test_audio_maior_que_a_imagem(self):
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=180x320:r=30:d=1', '-f', 'lavfi', '-i', 'sine=d=3:r=48000',
           '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-c:a', 'aac', self.p / 'hooks/H01.mp4')
        i, f = self.padronizar(aparar=False)
        self.assertEqual(int(sonda(f'{f}.mp4')['video']['nb_read_frames']), i['quadros'])
        self.assertAlmostEqual(i['quadros'], 90, delta=2)
        with wave.open(f'{f}.wav') as w:
            self.assertEqual(w.getnframes(), i['quadros'] * 1600)

    def test_deslocamento_entre_som_e_imagem_fica(self):
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=180x320:r=30:d=2', '-itsoffset', '0.5', '-f', 'lavfi', '-i',
           'sine=d=1.5:r=48000', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-c:a', 'aac', self.p / 'hooks/H01.mp4')
        x = amostras(f'{self.padronizar(aparar=False)[1]}.wav')
        comeco = next(i for i, v in enumerate(x) if abs(v) > 300) / 48000
        self.assertAlmostEqual(comeco, 0.5, delta=0.04)

    def test_volume_muito_baixo_nao_passa_calado(self):
        video(self.p / 'hooks/H01.mp4', 2.0, tam='180x320', volume=0.001)
        i, f = self.padronizar()
        self.assertTrue(i['aviso'] or abs(lufs(f'{f}.wav') + 14) < 1.5)
        video(self.p / 'hooks/H01.mp4', 2.0, tam='180x320', volume=0)
        self.assertTrue(self.padronizar()[0]['aviso'])


class Retomada(ComPeca):
    def test_peca_pronta_truncada_e_refeita(self):
        _i, f = self.padronizar()
        for ext in ('.wav', '.mp4'):
            pronta = f.with_suffix(ext)
            certo = pronta.read_bytes()
            pronta.write_bytes(certo[:len(certo) // 2])
            self.padronizar()
            self.assertEqual(pronta.read_bytes(), certo)

    def test_trocar_a_legenda_gera_outro_anuncio(self):
        srt = self.p / 'hooks/H01.srt'
        for texto in ('errado', 'certo'):
            srt.write_text(f'1\n00:00:00,100 --> 00:00:00,900\n{texto}\n', encoding='utf-8')
            self.montar()
        srt.unlink()
        self.montar()
        videos, legendas = self.anuncios(), self.anuncios(ext='srt')
        self.assertEqual(len({f.stem for f in videos}), 3)
        self.assertEqual([f.stem for f in legendas], [f.stem for f in videos[:2]])      # a ultima versao e sem legenda
        self.assertIn('errado', legendas[0].read_text())
        self.assertIn('certo', legendas[1].read_text())

    def test_arquivo_ilegivel_nao_derruba_o_lote(self):
        self.copia('hooks', 'H02')
        self.copia('hooks', 'H03')
        (self.p / 'hooks/H01.srt').write_bytes(b'1\n00:00:00,100 --> 00:00:00,900\n\xff\xfe\xfa\n')
        original = campanha.padronizar

        def estraga(pasta, cfg, p):
            i = original(pasta, cfg, p)
            if p['id'] == 'H02':
                next((self.p / 'pecas-prontas').glob('H02*.wav')).write_bytes(b'lixo')
            return i
        with mock.patch.object(campanha, 'padronizar', estraga):
            self.tudo()
        self.assertEqual([f.stem.split('-')[0] for f in self.anuncios()], ['H03_B01_C01'])

    def test_wav_cortado_no_meio_nao_vira_anuncio(self):
        original = campanha.padronizar

        def corta(pasta, cfg, p):
            i = original(pasta, cfg, p)
            wav = next((self.p / 'pecas-prontas').glob(f'{p["id"]}*.wav'))
            wav.write_bytes(wav.read_bytes()[:wav.stat().st_size // 2])
            return i
        with mock.patch.object(campanha, 'padronizar', corta):
            self.montar()
        self.assertEqual(self.anuncios(), [])

    def test_planilha_e_json_nao_se_perdem_na_queda(self):
        self.montar()
        self.copia('hooks', 'H02')
        antes = (self.p / 'campanha.csv').read_bytes()
        with mock.patch('csv.DictWriter.writerows', mudo), self.assertRaises(OSError):
            self.montar()
        self.assertEqual((self.p / 'campanha.csv').read_bytes(), antes)
        self.montar()
        self.assertEqual(len(self.linhas()), 2)                    # a linha que faltou entra na vez seguinte
        j = self.p / 'e.json'
        util.gravar(j, {'a': 1})
        with mock.patch('os.replace', mudo), self.assertRaises(OSError):
            util.gravar(j, {'a': 2})
        self.assertEqual(json.loads(j.read_text()), {'a': 1})
        self.assertEqual(list(self.p.rglob('.tmp-*')), [])

    def test_legenda_malformada_nao_vira_anuncio_sem_legenda(self):
        for nome, texto in (('seta errada', '1\n00:00:00,100 -> 00:00:00,900\noi\n'), ('vazia', ''),
                            ('um bloco ruim', '1\n00:00:00,100 --> 00:00:00,500\noi\n\n2\nsem tempo\n'),
                            ('tempo invertido', '1\n00:00:00,900 --> 00:00:00,100\noi\n')):
            with self.subTest(nome):
                (self.p / 'hooks/H01.srt').write_text(texto, encoding='utf-8')
                self.assertIn('H01.srt', dito(campanha.montar, self.p))
                self.assertEqual(self.anuncios(), [])

    def test_colisoes(self):
        self.cfg(hooks=[{'id': 'H01'}, {'id': 'H01', 'fora': 'x'}])
        with self.assertRaises(Erro):
            campanha.carregar(self.p)
        self.cfg()
        shutil.copy(self.p / 'hooks/H01.mp4', self.p / 'hooks/H01.mov')
        with self.assertRaises(Erro):
            campanha.carregar(self.p)


class Leitura(Base):
    def setUp(self):
        super().setUp()
        self.fingir('H02', 'B02', 'C02')

    def ler(self, *medidas):
        self.medir(*medidas)
        return quieto(campanha.resultado, self.p)

    def test_clique_em_branco_nao_e_zero(self):
        r = self.ler(('H01_B01_C01', {'impressoes': '1000', 'cliques': '10'}), ('H01_B02_C01', {'impressoes': '1000'}))
        self.assertIsNone(r['body'])

    def test_empate_ou_diferenca_que_cabe_no_acaso_nao_tem_vencedor(self):
        for a, b in (('10', '10'), ('11', '10'), ('20', '14')):
            with self.subTest((a, b)):
                r = self.ler(('H01_B01_C01', {'impressoes': '1000', 'retencao_3s': '30%', 'cliques': '100', 'vendas': a}),
                             ('H02_B02_C02', {'impressoes': '1000', 'retencao_3s': '30%', 'cliques': '100', 'vendas': b}))
                self.assertEqual(r, {'hook': None, 'body': None, 'cta': None})

    def test_retencao_com_tres_casas_nao_vira_milhar(self):
        r = self.ler(('H01_B01_C01', {'impressoes': '5000', 'retencao_3s': '20.125'}), ('H02_B01_C01', {'impressoes': '5000', 'retencao_3s': '35'}))
        self.assertEqual(r['hook'], 'H02')


if __name__ == '__main__':
    unittest.main()

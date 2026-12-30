"""O nome do anuncio carrega a versao: nada e sobrescrito, a metrica fica com o arquivo publicado e so os vigentes se comparam.
Um teste por bloqueio da quarta revisao (o numero vai ao lado)."""
import re
import shutil
import unittest

from test_campanha import Base, campanha, dito, ff, quieto, video
from nexmotor.util import Erro


class Arquivos(Base):
    def test_o_que_o_usuario_editou_ou_acrescentou_fica(self):                           # bloqueio 4
        self.montar()
        ad = self.anuncios()[0]
        ad.write_bytes(b'editado a mao')
        ad.with_suffix('.srt').write_text('legenda minha')
        (self.p / 'anuncios/meu.mp4').write_bytes(b'outro meu')
        self.montar()
        self.copia('hooks', 'H01', b'2')
        self.montar()
        self.assertEqual(ad.read_bytes(), b'editado a mao')
        self.assertEqual(ad.with_suffix('.srt').read_text(), 'legenda minha')
        self.assertEqual((self.p / 'anuncios/meu.mp4').read_bytes(), b'outro meu')
        self.assertEqual(len(self.anuncios('H01_B01_C01')), 2)                           # a versao nova e outro arquivo

    def test_tudo_que_muda_o_anuncio_muda_o_nome(self):                                  # bloqueio 8
        nomes = [self.nome()]
        self.cfg(hooks=[{'id': 'H01', 'aparar': False}])
        nomes.append(self.nome())
        self.cfg(margem_silencio=0.2)
        nomes.append(self.nome())
        self.cfg(preset='veryfast')
        nomes.append(self.nome())
        self.cfg()
        self.assertEqual(self.nome(), nomes[0])                                          # voltou: e a mesma versao
        (self.p / 'ctas/C01.srt').write_text('1\n00:00:00,100 --> 00:00:00,900\noi\n')
        nomes.append(self.nome())
        self.copia('bodies', 'B01', b'2')
        nomes.append(self.nome())
        self.assertEqual(len(set(nomes)), len(nomes), nomes)

    def nome(self):
        return campanha.matriz(*campanha.carregar(self.p))[0][0][0]

    def test_mudar_o_corte_tira_os_numeros_antigos_da_conta(self):                       # bloqueio 8
        self.fingir('H02')
        self.medir(('H01_B01_C01', {'impressoes': '5000', 'retencao_3s': '80%'}), ('H02_B01_C01', {'impressoes': '5000', 'retencao_3s': '20%'}))
        self.assertEqual(quieto(campanha.resultado, self.p)['hook'], 'H01')
        self.cfg(margem_silencio=0.3)
        self.fingir()
        self.assertIsNone(quieto(campanha.resultado, self.p)['hook'])

    def test_anuncio_trocado_com_o_mesmo_nome_sai_da_lista_e_da_conta(self):             # revisao 5, item 5
        video(self.p / 'hooks/H02.mp4', 1.2, tam='180x320', freq=600)
        self.tudo()
        self.medir(('H01_B01_C01', {'impressoes': '5000', 'retencao_3s': '80%'}), ('H02_B01_C01', {'impressoes': '5000', 'retencao_3s': '20%'}))
        self.assertEqual(quieto(campanha.resultado, self.p)['hook'], 'H01')
        h1, h2 = self.anuncios('H01')[0], self.anuncios('H02')[0]
        guardado = h1.read_bytes()
        shutil.copy2(h2, h1)
        self.assertEqual(quieto(campanha.atual, self.p), [h2.stem])
        tela = dito(campanha.resultado, self.p)
        self.assertNotIn('melhor: H01', tela)
        self.assertIn(h1.stem, tela)
        self.assertEqual(self.montar()['pulados'], [h1.stem])                            # nao grava por cima
        self.assertEqual(h1.read_bytes(), h2.read_bytes())
        h1.write_bytes(guardado)                                                         # o certo de volta, com outra data
        self.assertEqual(quieto(campanha.resultado, self.p)['hook'], 'H01')
        h1.unlink()                                                                      # apagou depois de subir: os numeros valem
        self.assertEqual(quieto(campanha.resultado, self.p)['hook'], 'H01')

    def test_silencio_longo_na_emenda(self):                                             # bloqueio 11
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=180x320:r=30:d=5', '-f', 'lavfi', '-i', 'sine=d=2:r=48000',
           '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', self.p / 'hooks/H01.mp4')
        for aparar, esperado in ((True, 2.08), (False, 5)):                              # de proposito, continua podendo
            self.cfg(hooks=[{'id': 'H01', 'aparar': aparar}])
            cfg, pecas = campanha.carregar(self.p)
            self.assertAlmostEqual(quieto(campanha.padronizar, self.p, cfg, pecas['hooks'][0])['duracao'], esperado, delta=0.1)

    def test_atual_lista_so_os_vigentes(self):
        self.fingir('H02')
        antigo = self.anuncios('H02')[0]
        self.copia('hooks', 'H02', b'2')
        self.assertEqual([n.split('-')[0] for n in quieto(campanha.atual, self.p)], ['H01_B01_C01'])
        self.fingir()
        tela = dito(campanha.atual, self.p)
        self.assertEqual(len(re.findall(r'\.mp4', tela)), 2)
        self.assertNotIn(antigo.stem, tela)
        self.assertTrue(antigo.exists())


class Planilha(Base):
    def test_o_motor_so_acrescenta_linhas(self):                                         # bloqueio 5
        self.fingir('H02')
        self.medir(('H01_B01_C01', {'impressoes': '3000', 'retencao_3s': '40%', 'dia': 'segunda'}),
                   ('H01_B01_C01', {'impressoes': '1000', 'retencao_3s': '20%', 'dia': 'terca'}),
                   ('H02_B01_C01', {'nota': 'a Ana gostou'}))
        antes = (self.p / 'campanha.csv').read_bytes()
        (self.p / 'hooks/H02.mp4').unlink()                                              # peca removida
        self.fingir('H03')                                                               # e peca nova
        depois = (self.p / 'campanha.csv').read_bytes()
        self.assertTrue(depois.startswith(antes))
        self.assertEqual(depois.count(b'H03_B01_C01'), 1)
        self.assertIn('H01: 35.00%  (4000 impressoes)', dito(campanha.resultado, self.p))   # 1200 + 200 pessoas em 4000

    def test_planilha_do_excel_continua_igual(self):
        self.fingir()
        nome = self.linhas()[0]['anuncio']
        for cod, antes in (('cp1252', f'anuncio;observação;impressoes\r\n{nome};ficou ótimo;1.000'), ('utf-8-sig', f'anuncio\tobservação\n{nome}\tção\n')):
            with self.subTest(cod):
                (self.p / 'campanha.csv').write_bytes(antes.encode(cod))
                self.fingir('H02')
                depois = (self.p / 'campanha.csv').read_bytes()
                self.assertTrue(depois.startswith(antes.encode(cod)))
                texto, sep, _cod, linhas = campanha._ler_csv(self.p / 'campanha.csv')
                self.assertEqual([x['anuncio'].split('-')[0] for x in linhas], ['H01_B01_C01', 'H02_B01_C01'])
        (self.p / 'campanha.csv').write_text('sem cabecalho\n')
        with self.assertRaisesRegex(Erro, 'coluna "anuncio"'):
            campanha.montar(self.p)

    def test_lote_parcial_so_anota_o_que_foi_montado(self):                              # bloqueio 7
        self.copia('hooks', 'H02')
        self.copia('bodies', 'B02')
        self.tudo()
        self.medir(*[(x['anuncio'].split('-')[0], {'impressoes': '5000', 'retencao_3s': '30%'}) for x in self.linhas()])
        antigos = {x['anuncio'] for x in self.linhas()}
        self.copia('hooks', 'H01', b'2')                                                 # afeta dois anuncios
        self.assertEqual(self.montar(lote=1)['resta'], 1)
        self.assertEqual(quieto(campanha.mostrar_plano, self.p)['montados'], 3)
        novos = {x['anuncio'] for x in self.linhas()} - antigos
        self.assertEqual(novos, {f.stem for f in self.anuncios()} - antigos)
        self.assertEqual([n.split('-')[0] for n in novos], ['H01_B01_C01'])
        # o H01_B02 antigo ainda esta na pasta e recebeu numeros: eles nao contam para o H01 novo
        self.assertNotIn('  H01: ', dito(campanha.resultado, self.p))

    def test_versao_desconhecida_fica_fora_e_o_relatorio_diz_quantas(self):              # bloqueio 6
        self.fingir('H02')
        self.medir(('H01_B01_C01', {'impressoes': '9000', 'retencao_3s': '80%'}), ('H02_B01_C01', {'impressoes': '9000', 'retencao_3s': '30%'}),
                   ('H02_B09_C01', {'impressoes': '9000', 'retencao_3s': '90%', 'hook': 'H02', 'body': 'B09', 'cta': 'C01'}))
        self.copia('hooks', 'H01', b'2')
        for passo in ('hook trocado', 'e body removido'):
            with self.subTest(passo):
                tela = dito(campanha.resultado, self.p)
                self.assertNotIn('melhor: H01', tela)
                self.assertRegex(tela, r'ATENCAO: [23] linha')
                (self.p / 'bodies/B01.mp4').unlink(missing_ok=True)
        self.assertIsNone(quieto(campanha.resultado, self.p)['hook'])


class Recomendacao(Base):
    def preparar(self, **k):
        """H01 e B02 vencem com folga em qualquer companhia; C01 e C02 empatam"""
        self.cfg(**k)
        self.fingir('H02', 'B02', 'B03', 'C02')
        self.medir(*[(n, {'impressoes': '9000', 'retencao_3s': '60%' if 'H01' in n else '30%', 'cliques': '900' if 'B02' in n else '300',
                          'vendas': '30'}) for n in sorted({x['anuncio'].split('-')[0] for x in self.linhas()})])

    def test_vencedores_que_nao_encaixam_nao_sao_recomendados_juntos(self):              # bloqueios 12 e 14
        for par in (['H01', 'B02', 'repete a frase'], ['B02', 'H01', ''], ['H01', 'B02']):
            with self.subTest(par):
                self.preparar(nao_encaixa=[par])
                tela = dito(campanha.resultado, self.p)
                self.assertIn('melhor: H01', tela)
                self.assertIn('melhor: B02', tela)
                self.assertRegex(tela, r'hook H01: .*Encaixa com: body B01, B03; cta C01, C02')
                self.assertRegex(tela, r'body B02: .*Encaixa com: hook H02; cta C01, C02')
                self.assertIn('B02 e H01 nao encaixam juntos', tela)

    def test_vencedores_que_encaixam(self):
        self.preparar()
        self.assertIn('os melhores juntos: H01_B02_C01, H01_B02_C02', dito(campanha.resultado, self.p))

    def test_par_proibido_vale_sem_motivo_e_par_mal_escrito_e_erro(self):                # bloqueio 14
        cfg, pecas = campanha.carregar(self.p)
        for par in (['H01', 'B01', ''], ['B01', 'H01'], ['H01', 'B01', None]):
            with self.subTest(par):
                dentro, fora = campanha.matriz(dict(cfg, nao_encaixa=[par]), pecas)
                self.assertEqual((dentro, len(fora)), ([], 1))
                self.assertTrue(fora[0][1])
        with self.assertRaises(Erro):
            campanha.matriz(dict(cfg, nao_encaixa=[['H1', 'B01']]), pecas)

    def test_poucos_dados_nao_conclui(self):
        self.fingir('H02')
        self.medir(('H01_B01_C01', {'impressoes': '300', 'retencao_3s': '80%'}), ('H02_B01_C01', {'impressoes': '300', 'retencao_3s': '10%'}))
        tela = dito(campanha.resultado, self.p)
        self.assertNotIn('melhor:', tela)
        self.assertEqual(tela.count('ainda nao da para concluir'), 4)


if __name__ == '__main__':
    unittest.main()

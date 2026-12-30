"""Cortar o video do motor em pecas: so com horario de verdade, com a voz do render e sem misturar as partes."""
import json
import subprocess
import unittest
import wave

from test_campanha import Base, amostras, campanha, ff, json_, quieto, sha, sonda, video
from nexmotor import render, voz
from nexmotor.util import Erro


class Corte(Base):
    PALAVRAS = [{'p': 'um', 'i': 0.1, 'f': 0.4}, {'p': 'dois', 'i': 1.0, 'f': 1.2}, {'p': 'tres', 'i': 1.3, 'f': 1.8},
                {'p': 'quatro', 'i': 2.1, 'f': 2.6}]

    def sincronizar(self, palavras, amostra=0):
        """projeto com a voz inteira (3 s) e os tempos de `palavras`, sincronizado de verdade"""
        proj = self.p / 'proj'
        (proj / 'audio').mkdir(parents=True, exist_ok=True)
        (proj / 'saida').mkdir(exist_ok=True)
        rot = {'blocos': [{'parte': p, 'fala': f, 'cena': 'titulo', 'tela': f} for p, f in (('hook', 'um dois'), ('body', 'tres'), ('cta', 'quatro'))]}
        json_(proj / 'roteiro.json', rot)
        self.voz(amostra)
        json_(proj / 'audio/partes.json', {'modo': 'inteiro', 'texto': voz.assinatura(voz.texto_parte(rot))})
        json_(proj / 'p.json', palavras)
        quieto(voz.sincronizar, proj, palavras=proj / 'p.json')
        return proj

    def voz(self, amostra):
        with wave.open(str(self.p / 'proj/audio/voz.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
            w.writeframes(bytes([amostra, 0]) * (3 * 48000))

    def projeto(self, palavras):
        """... e com a anotacao que o render deixa ao lado do video"""
        proj = self.sincronizar(palavras)
        video(proj / 'saida/video.mp4', 3.0, tam='180x320')
        json_(proj / 'saida/video.render.json', dict(
            render.assinaturas(proj, proj / 'saida/video.mp4'), com_voz=True, trocas={'hook': 0.0, 'body': 1.22, 'cta': 2.0},
            voz_sha=json.loads((proj / 'tempos.json').read_text()).get('voz_sha')))
        return proj

    def cortar(self, proj, ids='H01,B01,C01', substituir=True):
        return quieto(campanha.cortar, self.p / 'c', proj, ids, substituir=substituir)

    def test_corte_dentro_da_pausa(self):
        self.assertEqual(len(self.cortar(self.projeto(self.PALAVRAS))), 3)
        hook = len(amostras(self.p / 'c/hooks/H01.mp4')) / 48000
        self.assertGreaterEqual(hook, 1.2)                        # a ultima palavra fica no hook
        self.assertLessEqual(hook, 1.3)
        self.assertEqual([x[2] for x in campanha.ler_srt(self.p / 'c/bodies/B01.srt')], ['tres'])
        self.assertAlmostEqual(float(sonda(self.p / 'c/bodies/B01.mp4')['video']['duration']), 0.7, delta=0.07)

    def test_fim_da_palavra_que_soa_alem_do_horario_fica_na_peca_dela(self):
        palavras = [dict(w) for w in self.PALAVRAS]
        palavras[1].update(i=0.6, f=0.9)                          # o whisper anotou 0,9, mas o som vai ate 1,15
        proj = self.projeto(palavras)
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=180x320:r=30:d=3', '-f', 'lavfi', '-i',
           "sine=d=3:r=48000,volume='0.3*(lt(t,1.15)+gt(t,1.3))':eval=frame", '-pix_fmt', 'yuv420p', proj / 'saida/video.mp4')
        json_(proj / 'saida/video.render.json', dict(json.loads((proj / 'saida/video.render.json').read_text()),
                                                     video_sha=sha(proj / 'saida/video.mp4')))
        self.cortar(proj)
        self.assertLess(max(map(abs, amostras(self.p / 'c/bodies/B01.mp4')[:2000])), 200)      # nada do hook no comeco do body
        self.assertGreater(len(amostras(self.p / 'c/hooks/H01.mp4')) / 48000, 1.16)

    def test_id_que_aponta_para_outra_campanha_nao_e_cortado(self):                      # revisao 5, item 6
        proj, c = self.projeto(self.PALAVRAS), self.p / 'c'
        c.mkdir()
        json_(c / 'campanha.json', {'hooks': [{'id': 'H01', 'arquivo': '../hooks/H01.mp4'}]})
        with self.assertRaisesRegex(Erro, 'arquivo'):
            self.cortar(proj)
        self.assertEqual(sorted(f.name for f in c.iterdir()), ['campanha.json'])         # nem as outras partes
        json_(c / 'campanha.json', {'hooks': [{'id': 'H01', 'arquivo': 'hooks/H01.mp4'}]})
        self.assertEqual(len(self.cortar(proj)), 3)

    def test_recusa_sem_pausa_ou_com_horario_estimado(self):
        sem_fim = [dict(w) for w in self.PALAVRAS]
        del sem_fim[1]['f']                                       # ultima do hook sem fim
        colada = [dict(w) for w in self.PALAVRAS]
        colada[2]['i'] = 1.22
        for nome, palavras, motivo in (('sem fim', sem_fim, 'estimado'), ('sem pausa', colada, 'pausa'),
                                       ('interpolada', [w for w in self.PALAVRAS if w['p'] != 'tres'], 'estimado')):
            with self.subTest(nome), self.assertRaisesRegex(Erro, motivo):
                self.cortar(self.projeto(palavras))
        proj = self.projeto(self.PALAVRAS)
        quieto(voz.sincronizar, proj, estimar=True)
        with self.assertRaisesRegex(Erro, 'ultimo render'):       # sincronizou de novo e nao renderizou
            self.cortar(proj)
        self.assertEqual(list((self.p / 'c').rglob('*.mp4')), [])

    def test_fim_inventado_longe_da_emenda_nao_atrapalha(self):
        p = [dict(w) for w in self.PALAVRAS]
        del p[0]['f'], p[3]['f']
        self.assertEqual(len(self.cortar(self.projeto(p))), 3)

    def test_roteiro_mudado_depois_do_render(self):
        proj = self.projeto(self.PALAVRAS)
        rot = json.loads((proj / 'roteiro.json').read_text())
        rot['blocos'][1]['fala'] = 'outra'
        json_(proj / 'roteiro.json', rot)
        with self.assertRaisesRegex(Erro, 'ultimo render'):
            self.cortar(proj)

    def test_peca_e_legenda_existentes_so_com_substituir(self):
        proj = self.projeto(self.PALAVRAS)
        srt = self.p / 'c/hooks/H01.srt'
        srt.parent.mkdir(parents=True)
        srt.write_text('meu', encoding='utf-8')
        with self.assertRaises(Erro):
            self.cortar(proj, 'H01,-,-', substituir=False)
        self.assertEqual(srt.read_text(), 'meu')
        self.cortar(proj, 'H01,-,-')
        self.assertIn('um dois', srt.read_text())

    def test_voz_trocada_depois_de_sincronizar(self):                                    # bloqueio 10
        proj = self.sincronizar(self.PALAVRAS)
        render.Filme(proj)                                        # a mesma voz passa
        self.voz(3)
        with self.assertRaisesRegex(Erro, 'voz mudou'):
            render.Filme(proj)

    def test_render_sem_a_voz_da_sincronizacao_nao_e_cortado(self):                      # bloqueio 10
        proj = self.projeto(self.PALAVRAS)
        anotado = proj / 'saida/video.render.json'
        certo = json.loads(anotado.read_text())
        for nome, muda in (('sem voz', {'com_voz': False, 'voz_sha': None}), ('outra voz', {'voz_sha': 'outra'})):
            with self.subTest(nome):
                json_(anotado, dict(certo, **muda))
                with self.assertRaisesRegex(Erro, 'voz do video'):
                    self.cortar(proj)

    def test_legenda_do_hook_nao_entra_na_imagem_do_body(self):                          # bloqueio 9
        proj = self.p / 'proj'
        proj.mkdir()
        json_(proj / 'roteiro.json', {'formato': 'limpo', 'legendas': True, 'blocos': [
            {'parte': p, 'fala': f, 'cena': 'titulo', 'tela': 'x'} for p, f in (('hook', 'Pare. Ja!'), ('body', 'Separe tres tarefas'))]})
        json_(proj / 'tempos.json', {'duracao': 3.0, 'qualidade': 'palavras', 'blocos': [
            {'inicio': 0.1, 'fim': 1.44, 'palavras': [{'p': 'Pare.', 'i': 0.1, 'f': 0.6}, {'p': 'Ja!', 'i': 1.36, 'f': 1.44}]},
            {'inicio': 1.5, 'fim': 2.9, 'palavras': [{'p': 'Separe', 'i': 1.5, 'f': 1.9}, {'p': 'tres', 'i': 1.9, 'f': 2.2},
                                                     {'p': 'tarefas', 'i': 2.2, 'f': 2.9}]}]})
        fm = render.Filme(proj, barra=False)

        def largura(t):
            """da caixa preta da legenda, na faixa acima das letras"""
            q = fm.quadro(t).convert('L')
            return sum(q.getpixel((x, 1291)) < 60 for x in range(q.width))
        self.assertGreater(largura(1.38), 60)                     # o hook tem a legenda dele
        self.assertGreater(largura(2.0), largura(1.38) + 100)
        for t in (1.47, 1.5, 1.55, 1.6):                          # a palavra do hook acabou: aqui so a do body
            self.assertEqual(largura(t), largura(2.0), t)


class DoMotor(Base):
    def motor(self):
        """um video feito pelo proprio render, uma cor por parte"""
        proj = self.p / 'motor'
        proj.mkdir(exist_ok=True)
        for nome, cor in (('hook', 'red'), ('body', 'lime'), ('cta', 'blue')):
            ff('-v', 'error', '-y', '-f', 'lavfi', '-i', f'color={cor}:s=108x192:r=30:d=1.5', '-pix_fmt', 'yuv420p', proj / f'{nome}.mp4')
        (proj / 'roteiro.json').write_text(json.dumps({'blocos': [
            {'parte': p, 'fala': w, 'cena': 'clipe', 'arquivo': f'{p}.mp4', 'ajuste': 'parar'}
            for p, w in (('hook', 'um'), ('body', 'dois'), ('cta', 'tres'))]}))
        (proj / 'audio').mkdir()
        ff('-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=d=2.6:r=48000', proj / 'audio/voz.wav')
        (proj / 'tempos.json').write_text(json.dumps({'qualidade': 'palavras', 'duracao': 2.6, 'voz_sha': sha(proj / 'audio/voz.wav'), 'blocos': [
            {'inicio': i, 'fim': f, 'palavras': [{'p': w, 'i': i, 'f': f}]}
            for i, f, w in ((0.1, 0.99, 'um'), (1.1, 1.8, 'dois'), (1.9, 2.5, 'tres'))]}))
        quieto(render.renderizar, proj)
        return proj

    def cores(self, f):
        cru = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-vf', 'crop=8:8:0:0,scale=1:1', '-f', 'rawvideo',
                              '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
        return ['RGB'[max(range(3), key=lambda c: cru[i + c])] for i in range(0, len(cru), 3)]

    def test_corte_do_video_do_motor_nao_mistura_partes(self):
        proj = self.motor()
        quieto(campanha.cortar, self.p / 'c', proj, 'H01,B01,C01')
        for pasta, nome, cor in (('hooks', 'H01', 'R'), ('bodies', 'B01', 'G'), ('ctas', 'C01', 'B')):
            f = self.p / 'c' / pasta / f'{nome}.mp4'
            vistos = self.cores(f)
            self.assertEqual(set(vistos), {cor}, (nome, vistos))
            self.assertAlmostEqual(len(vistos) / 30, len(amostras(f)) / 48000, delta=0.05)


if __name__ == '__main__':
    unittest.main()

"""O que um teste cego achou: tempos da gravacao anterior, paginas demais, musica cobrada de quem escolheu silencio, chiado no fundo e busca cheia."""
import json
import os
import shutil
import subprocess
import unittest
from types import SimpleNamespace
from unittest import mock

from comum import TEM_NUMPY, Base, calado, ff, ligar

from nexmotor import amostra, anim, longo, material, som, util, voz
from nexmotor.util import Erro, gravar, ler


def db(arq, de, dur):
    """volume medio (RMS, em dB) de um pedaco do arquivo"""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-ss', str(de), '-t', str(dur), '-i', str(arq), '-af', 'volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True)
    return float(r.stderr.split('mean_volume:')[1].split('dB')[0])


class TemposDaVozEditada(Base):                                                           # 1
    def setUp(self):
        super().setUp()
        self.p, self.ouvidos, self.ouve = self.projeto(), [], True
        self.rot = ler(self.p / 'roteiro.json')
        m = mock.patch.object(voz, 'ouvir_whisper', self.ouvir)
        m.start()
        self.addCleanup(m.stop)
        for parte in voz.partes_de(self.rot):
            ff('-f', 'lavfi', '-i', 'sine=f=300:d=4', self.tmp / 'x.wav')
            calado(voz.importar, self.p, self.tmp / 'x.wav', parte)
        calado(voz.sincronizar, self.p)

    def ouvir(self, arq):
        """um transcritor de mentira: as palavras comecam onde o som comeca"""
        self.ouvidos.append(arq.name)
        if not self.ouve:
            return None
        parte = arq.stem if arq.stem in voz.partes_de(self.rot) else None
        ini = voz.trechos_com_som(arq)[0][0]
        return [{'p': w, 'i': ini + k * .2, 'f': ini + k * .2 + .15} for k, w in enumerate(voz.palavras_de(voz.texto_parte(self.rot, parte)))]

    def editar(self, nome):
        arq = self.p / 'audio' / nome
        ff('-i', arq, '-af', 'adelay=3000:all=1', self.tmp / 'e.wav')
        (self.tmp / 'e.wav').replace(arq)

    def inicio(self):
        return ler(self.p / 'tempos.json')['blocos'][0]['inicio']

    def test_ouve_de_novo_o_arquivo_editado(self):
        self.assertLess(self.inicio(), 1)
        self.ouvidos.clear()
        self.editar('voz.wav')
        _, dito = calado(voz.sincronizar, self.p)
        self.assertGreater(self.inicio(), 2.8)
        self.assertEqual(self.ouvidos, ['voz.wav'])
        self.assertIn('editado', dito)

    def test_sem_conseguir_ouvir_diz_e_para(self):
        for brief in ({}, {'perfil': {'legenda': False}}):                                # sem legenda, os tempos ainda mandam nas cenas
            gravar(self.p / 'brief.json', {**ler(self.p / 'brief.json', padrao={}), **brief})
            self.ouve, antes = False, (self.p / 'tempos.json').read_text(encoding='utf-8')
            self.editar('voz.wav')
            with self.assertRaisesRegex(Erro, r'voz\.wav foi editado.*faster-whisper'):
                calado(voz.sincronizar, self.p)
            self.assertEqual((self.p / 'tempos.json').read_text(encoding='utf-8'), antes)
        calado(voz.sincronizar, self.p, aproximado=True)                                  # a pessoa aceitou os silencios do arquivo novo
        self.assertGreater(self.inicio(), 2.8)

    def test_parte_editada_a_mao_para_e_a_receita_funciona(self):
        self.editar('hook.wav')
        with self.assertRaisesRegex(Erro, r'hook\.wav.*--parte hook'):
            calado(voz.sincronizar, self.p)
        calado(voz.importar, self.p, self.p / 'audio' / 'hook.wav', 'hook')
        calado(voz.sincronizar, self.p)
        self.assertGreater(self.inicio(), 2.8)


VM = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                               61035.
Pages active:                            476099.
Pages inactive:                          468972.
Pages speculative:                         5899.
Pages wired down:                        328626.
Pages purgeable:                           6104.
File-backed pages:                       366211.
Anonymous pages:                         751335.
"""


class PaginasDeVerdade(Base):                                                             # 2
    def trocar(self, alvo, nome, novo):
        m = mock.patch.object(alvo, nome, novo)
        m.start()
        self.addCleanup(m.stop)

    def mac(self, usada):
        self.trocar(util.sys, 'platform', 'darwin')
        self.trocar(util, 'rodar_texto', lambda cmd, **_: subprocess.CompletedProcess(
            cmd, 0, VM if cmd[0] == 'vm_stat' else f'total = 15360.00M  used = {usada}M  free = 882.06M  (encrypted)\n', ''))
        return util.memoria_livre()

    def test_no_mac_so_conta_o_que_esta_livre_mesmo(self):
        self.assertAlmostEqual(self.mac('0.00'), 7.1, delta=.05)                          # livre + arquivos em cache; a inativa de programas nao
        self.assertAlmostEqual(self.mac('2048,00'), 7.1 - 2.15, delta=.05)                # o que ja foi para o disco vai querer voltar
        self.assertEqual(self.mac('14477.94'), 0)

    def test_carga_alta_ou_memoria_no_disco_da_uma_pagina(self):
        self.trocar(os, 'cpu_count', lambda: 12)
        for livre, tarefas, quer, porque in ((64, 3, 3, ''), (64, 60, 1, 'ocupado'), (0, 3, 1, 'memoria')):
            self.trocar(anim, 'memoria_livre', lambda livre=livre: livre)
            self.trocar(os, 'getloadavg', lambda tarefas=tarefas: (tarefas, 1, 1))
            n, dito = calado(anim.paginas)
            self.assertEqual(n, quer)
            self.assertIn(porque, dito)
            self.assertEqual(bool(dito), quer < 3)
            self.assertEqual(calado(anim.paginas, 2), (2, ''))                            # o pedido da pessoa manda


class SilencioDeProposito(Base):                                                          # 3
    def cobra(self, **arquivos):
        p = self.p
        for nome in ('EDICAO.md', 'CENA.md'):
            (p / nome).unlink(missing_ok=True)
            if nome[:-3] in arquivos:
                (p / nome).write_text(arquivos[nome[:-3]], encoding='utf-8')
        gravar(p / 'brief.json', {**self.brief, **arquivos.get('brief', {})})
        return not som.sem_musica(p)

    def test_so_cobra_quando_a_direcao_nao_diz_nada(self):
        self.p = self.projeto(voz_dur=2)
        self.brief = ler(self.p / 'brief.json', padrao={})
        for nao in ({'EDICAO': 'Som do lugar: casca. Sem música: o estalo é o assunto.'}, {'CENA': '**Música:** nenhuma'},
                    {'EDICAO': '- O vídeo fica sem trilha, de propósito.'}, {'EDICAO': 'Não há música.'}, {'brief': {'trilha_volume': 0}}):
            self.assertFalse(self.cobra(**nao), nao)
        for sim in ({}, {'EDICAO': '| 11-14 | amanhece | sem música |'}, {'EDICAO': 'Nunca deixe a virada sem música.'},
                    {'EDICAO': 'Sem música até 3 s; depois ela entra.'}, {'EDICAO': 'Música: piano, baixo sob a fala.'}, {'brief': {'trilha_volume': .3}}):
            self.assertTrue(self.cobra(**sim), sim)

    def test_a_amostra_nao_cobra_e_diz_onde_leu(self):
        self.p = self.projeto(voz_dur=2)
        self.brief = ler(self.p / 'brief.json', padrao={})
        ditos = []
        for texto in ('Mapa.', 'Sem música: o estalo é o assunto.'):
            self.cobra(EDICAO=texto)
            ditos.append(calado(amostra.amostra, self.p, 'texto', de=0, ate=1)[1])
        self.assertIn('musica de verdade', ditos[0])
        self.assertNotIn('musica de verdade', ditos[1])
        self.assertIn('EDICAO.md', ditos[1])


class FundoSemChiado(Base):                                                               # 4
    def fundo(self, p, amplitude, dur=3):
        (p / 'midia').mkdir(exist_ok=True)
        ff('-f', 'lavfi', '-i', f'anoisesrc=c=pink:a={amplitude}:r=48000:d={dur}:s=7', '-c:a', 'pcm_s24le', p / 'midia' / 'fundo.wav')
        return p / 'midia' / 'fundo.wav'

    def com_voz(self, amplitude, **brief):
        """voz de 2 s e pausa ate 6 s: na pausa so ha o fundo"""
        p = self.projeto(f'p{amplitude}', voz_dur=2)
        arq = self.fundo(p, amplitude)
        gravar(p / 'brief.json', {**ler(p / 'brief.json', padrao={}), 'ambiente': 'midia/fundo.wav', **brief})
        (mix, _), dito = calado(som.faixa, p, 6)
        return db(arq, 0, 3), db(mix, 3, 2), dito

    def test_fundo_quase_mudo_continua_quase_mudo(self):
        antes, depois, dito = self.com_voz(.004)
        self.assertLess(antes, -55)
        self.assertLess(depois, antes)                                                    # +6 dB no maximo, e o volume 0,2 tira 14
        self.assertIn('ambiente_volume', dito)

    def test_fundo_normal_fica_no_lugar_de_sempre(self):
        for amplitude in (.5, 1):                                                         # precisa de menos de 6 dB, ou de descer
            _, depois, dito = self.com_voz(amplitude)
            self.assertAlmostEqual(depois, -32, delta=5)
            self.assertNotIn('ambiente_volume', dito)

    def test_silencio_continua_silencio(self):
        _, depois, _ = self.com_voz(0)
        self.assertLess(depois, -85)

    def test_so_o_fundo_no_video_tambem_nao_e_puxado(self):
        for amplitude, teto in ((.004, None), (.5, -10)):
            p = self.projeto(f'q{amplitude}')
            arq = self.fundo(p, amplitude, 6)
            gravar(p / 'brief.json', {**ler(p / 'brief.json', padrao={}), 'ambiente': 'midia/fundo.wav'})
            (mix, _), _ = calado(som.faixa, p, 6)
            self.assertLess(db(mix, 2, 2), db(arq, 2, 2) + 7 if teto is None else teto)
            if teto:
                self.assertGreater(db(mix, 2, 2), -24)                                    # o fundo normal, sozinho, se ouve

    def test_som_de_clipe_por_tras_da_narracao(self):
        p = self.projeto(voz_dur=2)
        arq = self.fundo(p, .004, 6)
        (mix, _), _ = calado(som.faixa, p, 6, clipes=[{'arq': arq, 't': 0, 'dur': 6, 'vel': 1}])
        self.assertLess(db(mix, 3, 2), db(arq, 3, 2))

    @unittest.skipUnless(TEM_NUMPY, 'sem numpy')
    def test_no_video_longo(self):
        d = self.tmp / 'longo'
        d.mkdir()
        gravar(d / 'mapa.json', {'fps': 30, 'largura': 1920, 'altura': 1080, 'cenas': [{'id': 'a', 'de': 0, 'ate': 180}]})
        gravar(d / 'estilo.json', {'temas': {'explica': {'fundo': '#14141c', 'texto': '#ffffff'}}})
        ff('-f', 'lavfi', '-i', 'sine=f=300:r=48000:d=2', d / 'voz.wav')
        arq = self.fundo(d, .004)
        audio = {'voz': [{'arquivo': 'voz.wav', 'no_video': 0}], 'insercoes': [], 'efeitos': [], 'trilha': [],
                 'ambiente': [{'arquivo': 'midia/fundo.wav', 'no_video': 0}]}
        wav, _ = calado(longo.mixar, longo.Projeto(d), audio, d / 'mix.wav')
        ganho = db(wav, .5, 1) - db(d / 'voz.wav', .5, 1)                                 # o que a voz ganhou, o fundo tambem ganha
        self.assertLess(db(wav, 3, 2) - max(0, ganho), db(arq, 0, 3) + 7)


class BuscaCheia(Base):                                                                   # 6
    ABERTA, COMMONS = 'https://api.openverse.org/v1/audio/', 'https://commons.wikimedia.org/w/api.php'
    ARQ, CDN = 'https://upload.wikimedia.org/forno.wav', 'https://cdn.freesound.org/previews/1/forno.wav'

    def buscar(self, *respostas, espera='7', **rotas):
        """o Openverse responde uma de cada vez; a ultima se repete"""
        ff('-f', 'lavfi', '-i', 'sine=f=900:d=0.4', self.tmp / 's.wav')
        wav = (self.tmp / 's.wav').read_bytes()
        pagina = {'title': 'File:forno.wav', 'imageinfo': [{'url': self.ARQ, 'descriptionurl': 'https://commons.wikimedia.org/wiki/File:Forno_quente.wav',
                                                            'extmetadata': {'LicenseShortName': {'value': 'CC0'}}}]}
        achado = {'url': self.CDN, 'foreign_landing_url': 'https://freesound.org/1', 'creator': 'ana', 'license': 'cc0', 'license_version': '1.0'}
        corpos = {429: (429, {'Retry-After': espera} if espera else {}, b''), 200: json.dumps({'results': [achado, {**achado, 'url': self.CDN + '?2'}]}).encode()}
        web = ligar(self, {self.COMMONS: json.dumps({'query': {'pages': {'1': pagina}}}).encode(), self.ARQ: wav, self.CDN: wav, **rotas})
        fila = list(respostas)

        def abrir(url, cab, prazo, real=web.__call__):
            if url.startswith(self.ABERTA):
                web.rotas[self.ABERTA] = corpos[fila.pop(0) if len(fila) > 1 else fila[0]]
            return real(url, cab, prazo)
        sonos, sono = [], material.time.sleep

        def dorme(s):
            sonos.append(s) if s >= 1 else sono(s)                                        # as curtas sao do subprocess, esperando o ffmpeg
        with mock.patch.object(material.rede, '_abrir', abrir), mock.patch.object(material.time, 'sleep', dorme):
            (arq,), dito = calado(material.buscar, self.tmp, 'som', 'oven')
        return arq, dito, sonos, [u for u, _ in web.pedidos]

    def test_espera_uma_vez_o_que_o_servidor_pediu(self):
        _, dito, sonos, pedidos = self.buscar(429, 200)
        self.assertEqual(sonos, [7])
        self.assertIn(self.CDN, pedidos)
        self.assertFalse([u for u in pedidos if self.COMMONS in u])

    def test_continua_cheia_segue_por_outra_e_diz_qual(self):
        for espera, sono in (('7', [7]), (None, []), ('3600', [])):                       # uma hora nao se espera
            _, dito, sonos, pedidos = self.buscar(429, espera=espera)
            self.assertEqual(sonos, sono)
            self.assertEqual(len([u for u in pedidos if self.ABERTA in u]), 1 + len(sono))
            self.assertRegex(dito, r'openverse.*429[^\n]*commons')

    def test_arquivo_recusado_por_limite_nao_vira_laco(self):
        _, dito, _, pedidos = self.buscar(200, **{self.CDN: (429, {}, b'')})
        self.assertEqual(len([u for u in pedidos if self.CDN in u]), 1)
        self.assertRegex(dito, r'openverse.*429[^\n]*commons')


class MiniaturaDoCommons(Base):                                                           # 7
    def test_a_miniatura_vem_de_outro_endereco_da_wikimedia(self):
        ff('-f', 'lavfi', '-i', 'testsrc=s=640x480', '-frames:v', '1', self.tmp / 'pao.jpg')
        mini = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/2/20/Pao.jpg/3840px-Pao.jpg'
        info = {'url': 'https://upload.wikimedia.org/wikipedia/commons/2/20/Pao.jpg', 'thumburl': mini + '?utm_source=x', 'descriptionurl':
                'https://commons.wikimedia.org/wiki/File:Pao.jpg', 'extmetadata': {'LicenseShortName': {'value': 'CC0'}}}
        web = ligar(self, {'https://commons.wikimedia.org/w/api.php': json.dumps({'query': {'pages': {'1': {'title': 'File:Pao.jpg', 'imageinfo': [info]}}}}).encode(),
                           mini: (self.tmp / 'pao.jpg').read_bytes()})
        (arq,), _ = calado(material.buscar, self.tmp, 'foto', 'bread', fonte='commons')
        self.assertTrue(arq.exists())
        self.assertIn(mini, web.pedidos[-1][0])


class PalavrasDaPessoa(Base):                                                             # 8
    def test_sincronizar_aceita_o_que_a_nex_pessoa_grava(self):
        p = self.projeto()
        gravar(p / 'roteiro.json', {'formato': 'limpo', 'blocos': [{'parte': x, 'fala': x, 'cena': 'titulo', 'tela': x} for x in ('hook', 'body', 'cta')]})
        ff('-f', 'lavfi', '-i', "sine=f=300:d=3:r=48000,volume='between(t,0,.8)+between(t,1.2,1.8)+between(t,2.2,2.8)':eval=frame", p / 'v.wav')
        calado(voz.importar, p, p / 'v.wav')
        tempos = {}
        for nome, chaves in (('motor', 'pif'), ('pessoa', ('texto', 'de', 'ate'))):
            gravar(p / f'{nome}.json', [dict(zip(chaves, q), id='p1') for q in (('hook', 0.0, .8), ('body', 1.2, 1.8), ('cta', 2.2, 2.8))])
            calado(voz.sincronizar, p, palavras=p / f'{nome}.json')
            tempos[nome] = ler(p / 'tempos.json')
        self.assertEqual(tempos['pessoa'], tempos['motor'])


class CorComum(Base):                                                                     # 9
    FAIXAS = [(222, 60, 40), (40, 170, 90), (30, 60, 200), (224, 164, 132), (24, 18, 14), (250, 250, 250)]

    def conferir_cor(self, video):
        """faixa comum e bt709 marcados, e a cor de cada quadro igual a da foto, medida sem o ffmpeg converter"""
        q = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
                                       'stream=width,height,pix_fmt,color_range,color_space,color_primaries,color_transfer', '-of', 'json', str(video)],
                                      capture_output=True, text=True).stdout)['streams'][0]
        self.assertEqual([q.get(k) for k in ('pix_fmt', 'color_range', 'color_space', 'color_primaries', 'color_transfer')], ['yuv420p', 'tv', 'bt709', 'bt709', 'bt709'])
        L, A = q['width'], q['height']
        cru = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-f', 'rawvideo', '-'], capture_output=True).stdout
        tam, pior = L * A * 3 // 2, 0
        self.assertGreaterEqual(len(cru) // tam, 3)
        for n in range(len(cru) // tam):
            for i, cor in enumerate(self.FAIXAS):
                x, y = int(L * (i + .5) / len(self.FAIXAS)), A // 2
                Y, U, V = (cru[n * tam + k] for k in (y * L + x, L * A + y // 2 * (L // 2) + x // 2, L * A * 5 // 4 + y // 2 * (L // 2) + x // 2))
                Y, U, V = (Y - 16) * 255 / 219, (U - 128) * 255 / 224, (V - 128) * 255 / 224
                r, b = Y + 1.5748 * V, Y + 1.8556 * U
                pior = max(pior, *(abs(a - c) for a, c in zip((r, (Y - .2126 * r - .0722 * b) / .7152, b), cor)))
        self.assertLess(pior, 5)                                                          # a foto em JPEG e os 8 bits do video ja custam ate 4

    def fotos(self, w=360, h=640):
        """quadros como o navegador entrega: JPEG, faixa cheia e bt601"""
        faixas = ';'.join(f'color=0x{r:02x}{g:02x}{b:02x}:s={w // 6}x{h}:r=30:d=0.4,format=rgb24[c{i}]' for i, (r, g, b) in enumerate(self.FAIXAS))
        ff('-filter_complex', faixas + ';' + ''.join(f'[c{i}]' for i in range(6)) + 'hstack=inputs=6', '-q:v', '1', '-pix_fmt', 'yuvj444p', self.tmp / 'f%03d.jpg')
        return self.tmp / 'f%03d.jpg'

    def test_o_video_do_estudio_sai_na_faixa_comum_com_a_mesma_cor(self):
        p = self.projeto(voz_dur=.4)
        est = p / 'estudio' / 'sobmedida'
        est.mkdir(parents=True)
        fotos, real = self.fotos(), subprocess.run

        def rodar(cmd, *a, **k):
            if cmd[0] != 'node':
                return real(cmd, *a, **k)
            if 'sons' in cmd:
                return SimpleNamespace(returncode=0, stdout='DUR=0.4\nSONS=[]\nCLIPES=[]\n', stderr='')
            ff('-framerate', '30', '-i', fotos, '-pix_fmt', 'yuv420p', '-crf', '4', est / 'silent.mp4')     # como um estudio antigo grava: sai yuvj420p
            return SimpleNamespace(returncode=0, stdout='', stderr='')
        with mock.patch.object(subprocess, 'run', rodar):
            calado(anim.estudio_render, p, 'sobmedida')
        self.conferir_cor(p / 'saida' / 'video.mp4')

    def test_a_amostra_sai_na_faixa_comum_com_a_mesma_cor(self):
        ff('-framerate', '30', '-i', self.fotos(), '-pix_fmt', 'yuv420p', '-crf', '4', self.tmp / 'm.mp4')
        amostra._juntar(self.tmp / 'm.mp4', None, 0, .3, self.tmp / 'a.mp4')
        self.conferir_cor(self.tmp / 'a.mp4')

    def test_video_de_fora_sem_marca_de_cor_nao_muda(self):
        ff('-framerate', '30', '-i', self.fotos(), '-vf', util.cor_comum()[1].split(',setparams')[0] + ',setparams=colorspace=unknown', '-crf', '4', self.tmp / 'm.mp4')
        amostra._juntar(self.tmp / 'm.mp4', None, 0, .3, self.tmp / 'a.mp4')
        self.conferir_cor(self.tmp / 'a.mp4')

    @unittest.skipIf(os.environ.get('NEX_SEM_NAVEGADOR') or not (anim.gsap() and anim.modulos('playwright')) or not shutil.which('node'), 'sem os motores preparados')
    def test_o_video_que_sai_do_navegador_ja_vem_certo(self):
        p = self.projeto(voz_dur=.4)
        with mock.patch.object(anim, 'exigir', lambda: None):
            calado(anim.estudio_abrir, p, 'sobmedida')
        web = p / 'estudio' / 'sobmedida' / 'web'
        divs = ''.join(f'<i style="position:absolute;top:0;height:100%;left:{i * 100 / 6}%;width:17%;background:rgb{c}"></i>' for i, c in enumerate(self.FAIXAS))
        (web / 'cenas.js').write_text(f"NEX.cena('a', 0, .2, raiz => {{ raiz.innerHTML = `{divs}`; }});", encoding='utf-8')
        r = subprocess.run(['node', anim.SOB / 'render.mjs', 'video', 'mudo.mp4', '--tamanho', '360x640', '--borrao', '0'], capture_output=True, text=True,
                           cwd=web.parent, env=anim.ambiente(), timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        self.conferir_cor(web.parent / 'mudo.mp4')


if __name__ == '__main__':
    unittest.main()

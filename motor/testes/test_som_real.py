"""Som gravado de verdade: achar no Commons, por no lugar da cena e no momento da acao. E a conferencia da voz."""
import json
import shutil
import unittest
from unittest import mock

from comum import Base, calado, ff, ligar
from test_som import pico

from nexmotor import amostra, material, som, voz
from nexmotor.util import Erro, gravar, ler

API, ARQ = 'https://commons.wikimedia.org/w/api.php', 'https://upload.wikimedia.org/'


def pagina(k, nome, licenca, autor='Ana'):
    return {'index': k, 'title': f'File:{nome}', 'imageinfo': [{'url': ARQ + nome, 'descriptionurl': f'https://commons.wikimedia.org/wiki/File:{nome}',
                                                                'extmetadata': {'LicenseShortName': {'value': licenca}, 'Artist': {'value': f'<a>{autor}</a>'}}}]}


class SomReal(Base):
    def tom(self, nome, dur=1, f=400, vol=1.0):
        arq = self.tmp / nome
        arq.parent.mkdir(parents=True, exist_ok=True)
        ff('-f', 'lavfi', '-i', f'sine=f={f}:d={dur}', '-af', f'volume={vol}', arq)
        return arq

    def commons(self, *paginas, **arquivos):
        resposta = json.dumps({'query': {'pages': {str(k): p for k, p in enumerate(paginas)}}}).encode()
        return ligar(self, {API: resposta, **{ARQ + k.replace('__', '.'): v for k, v in arquivos.items()}})

    def test_so_licenca_livre_e_registro_com_autor(self):
        p, bom = self.projeto(), self.tom('chuva.wav').read_bytes()
        nomes = ('Sharealike.wav', 'Naocomercial.wav', 'LL-Q1860_(eng)-rain.wav', 'En-us-rain.wav', 'Chuva_na_janela.wav')
        web = self.commons(pagina(1, nomes[0], 'CC BY-SA 4.0'), pagina(2, nomes[1], 'CC BY-NC 2.0'), pagina(3, nomes[2], 'CC0'),
                           pagina(4, nomes[3], 'Public domain'), pagina(5, nomes[4], 'CC BY 4.0', 'Rui | Sons'), Chuva_na_janela__wav=bom)
        (feitos, saida) = calado(material.buscar, p, 'som', 'rain window', 3)
        self.assertEqual([f.name for f in feitos], ['som-rain-window-1.wav'])
        self.assertFalse([u for u, _ in web.pedidos if any(n in u for n in nomes[:4])])       # licenca que obriga ou proibe nem e baixada
        linha = (p / 'materiais.md').read_text(encoding='utf-8').splitlines()[-1]
        for parte in ('midia/som-rain-window-1.wav', 'Chuva_na_janela.wav', 'CC BY 4.0', 'Rui / Sons'):
            self.assertIn(parte, linha)
        self.assertIn('ambiente', saida)

    def test_arquivo_que_nao_e_som_ou_esta_mudo_nao_entra(self):
        p = self.projeto()
        mudo = self.tom('mudo.wav', vol=0).read_bytes()
        self.commons(pagina(1, 'a.wav', 'CC0'), pagina(2, 'b.wav', 'CC0'), a__wav=mudo, b__wav=b'<html>nao</html>' * 40)
        with self.assertRaises(Erro) as e:
            calado(material.buscar, p, 'som', 'rain')
        self.assertIn('silencio', str(e.exception))
        self.assertEqual(list((p / 'midia').glob('som-*')), [])

    def test_cada_formato_de_som(self):
        for ext in ('wav', 'mp3', 'flac', 'ogg'):
            try:
                dados = self.tom(f'x.{ext}').read_bytes()
            except Exception:
                continue                                       # este ffmpeg nao grava este formato
            self.assertEqual(material.conferir(dados, 'som')[1], ext)

    def test_ambiente_tem_volume_proprio_e_nao_e_a_musica(self):
        p = self.projeto(voz_dur=4)
        ff('-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', '4', p / 'audio' / 'voz.wav')
        self.tom('p/midia/chuva.wav', 1)
        b = ler(p / 'brief.json', padrao={})
        gravar(p / 'brief.json', {**b, 'ambiente': 'midia/chuva.wav'})
        (mix, i), _ = calado(som.faixa, p, 4)
        self.assertEqual((i['ambiente'], i['trilha']), (True, False))
        self.assertGreater(pico(mix, 2.5, 1), 200)                # repete ate o fim do video
        cor = lambda: som.ambiente(p)[1]                          # noqa: E731
        self.assertEqual(cor(), 0.2)
        a = amostra._ouvido(p, amostra.contexto(p, 'texto'), 0, 2, [])['o som ambiente']
        gravar(p / 'brief.json', {**b, 'ambiente': 'midia/chuva.wav', 'ambiente_volume': 0.05})
        self.assertNotEqual(amostra._ouvido(p, amostra.contexto(p, 'texto'), 0, 2, [])['o som ambiente'], a)      # mudou o som, a amostra cai
        for ruim in ({'ambiente': 'midia/nao.wav'}, {'ambiente': '../fora.wav'}, {'ambiente': 'midia/chuva.wav', 'ambiente_volume': 3}):
            gravar(p / 'brief.json', {**b, **ruim})
            with self.assertRaises(Erro):
                calado(som.faixa, p, 4)

    def test_som_do_projeto_no_momento_da_acao_sem_biblioteca(self):
        p = self.projeto(voz_dur=4)
        ff('-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', '4', p / 'audio' / 'voz.wav')
        (p / 'midia').mkdir(exist_ok=True)
        ff('-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-f', 'lavfi', '-i', 'sine=f=500:d=0.3', '-filter_complex',
           '[0:a]atrim=0:0.5[s];[s][1:a]concat=n=2:v=0:a=1', p / 'midia' / 'sino.wav')
        gravar(p / 'eventos.json', [{'t': 2.0, 'o_que_acontece': 'o sino toca', 'arquivo': 'midia/sino.wav', 'forca': 'forte'}])
        with mock.patch.dict('os.environ', {'HOME': str(self.tmp / 'casa')}):
            (mix, i), _ = calado(som.faixa, p, 4, sfx=True)
        self.assertEqual(i['efeitos'], 1)
        self.assertEqual(pico(mix, 0, 1.9), 0)
        self.assertGreater(pico(mix, 2.02, 0.2), 500)              # meio segundo de silencio no comeco do arquivo foi descontado


class VozConferida(Base):
    def ouvindo(self, *palavras):
        m = mock.patch.object(voz, 'ouvir_whisper', side_effect=lambda f: [{'p': p, 'i': k * .5, 'f': k * .5 + .4} for k, p in enumerate(palavras)])
        self.addCleanup(m.stop)
        return m.start()

    def falar(self, *falas):
        p = self.projeto(voz_dur=6)
        gravar(p / 'roteiro.json', {'blocos': [{'parte': x, 'fala': f} for x, f in zip(('hook', 'body', 'cta'), falas)]})
        calado(voz.importar, p, p / 'audio' / 'voz.wav')
        return p

    def test_avisa_a_palavra_e_o_segundo(self):
        p = self.falar('Abra o painel da Zyntra.', 'Os clientes chegam.', 'Custa trinta reais.')
        ouviu = self.ouvindo('Abra', 'o', 'painel', 'da', 'cintura', 'os', 'cliente', 'chegam', 'custa', '30', 'reais')
        _, saida = calado(voz.sincronizar, p)
        self.assertIn('1.9s: o roteiro diz "Zyntra.", ouvi "cintura"', saida)
        self.assertIn('1 trecho', saida)                           # plural e algarismo nao sao erro de voz
        calado(voz.sincronizar, p)
        self.assertEqual(ouviu.call_count, 1)                      # o mesmo audio nao e transcrito de novo

    def test_palavra_que_faltou_e_voz_certa(self):
        p = self.falar('Um dois tres.', 'Quatro cinco seis.', 'Sete oito.')
        self.ouvindo('um', 'dois', 'tres', 'quatro', 'seis', 'sete', 'oito')
        self.assertIn('"cinco", nao ouvi nada', calado(voz.sincronizar, p)[1])
        shutil.rmtree(p)
        p = self.falar('Um dois tres.', 'Quatro cinco.', 'Seis.')
        self.ouvindo('um', 'dois', 'tres', 'quatro', 'cinco', 'seis')
        self.assertIn('voz conferida', calado(voz.sincronizar, p)[1])

    def test_sem_transcritor_diz_que_nao_conferiu(self):
        p = self.falar('Um dois.', 'Tres quatro.', 'Cinco.')
        self.assertIn('nao conferi', calado(voz.sincronizar, p, aproximado=True)[1])


if __name__ == '__main__':
    unittest.main()

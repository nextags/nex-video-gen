"""Rede, credenciais, .env, caminhos, concorrencia e material externo (itens 1, 2, 3, 4, 11 e 12)."""
import json
import os
import threading
import unittest
from unittest import mock

from comum import Base, calado, ff, ligar

from PIL import Image

from nexmotor import material, midia, render, voz
from nexmotor.util import Erro

SVG_BOM = (b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 24 24">'
           b'<defs><linearGradient id="g"><stop offset="0" stop-color="#f00"/></linearGradient><clipPath id="c"><rect width="24" height="24"/></clipPath>'
           b'<style>.a{fill:url(#g)}</style></defs><g clip-path="url(#c)" transform="scale(1)"><path class="a" d="M0 0h24v24z"/>'
           b'<use xlink:href="#p"/><circle id="p" cx="3" cy="3" r="2" style="fill:#0f0"/></g></svg>')


def rede():
    from nexmotor import rede as r
    return r


class Rede(Base):
    def test_so_https_e_dominio_do_fornecedor(self):
        ligar(self, {'https://api.svgl.app': b'[]'})
        for url in ('http://api.svgl.app', 'https://fora.exemplo/x', 'https://api.svgl.app.fora.exemplo/x', 'https://a@api.svgl.app/x',
                    'https://api.svgl.app:8443/x', 'file:///etc/passwd'):
            with self.assertRaises(Erro, msg=url):
                rede().baixar(url, 'svgl', 1)
        self.assertEqual(rede().baixar('https://api.svgl.app', 'svgl', 1), b'[]')

    def test_rede_local_recusada(self):
        for ip in ('127.0.0.1', '10.0.0.5', '192.168.1.1', '169.254.169.254', '::1'):
            web = ligar(self, {'https://api.svgl.app': b'[]'}, ips=(ip,))
            with self.assertRaises(Erro, msg=ip):
                rede().baixar('https://api.svgl.app', 'svgl', 1)
            self.assertEqual(web.pedidos, [])

    def test_redirecionamento_conferido_e_sem_credencial(self):
        web = ligar(self, {
            'https://api.pexels.com/a': (302, {'Location': 'https://images.pexels.com/b'}, b''),
            'https://images.pexels.com/b': b'ok',
            'https://api.pexels.com/c': (302, {'Location': 'https://fora.exemplo/d'}, b''),
            'https://api.pexels.com/e': (302, {'Location': 'http://api.pexels.com/a'}, b''),
        })
        segredo = {'api.pexels.com': {'Authorization': 'segredo'}}
        self.assertEqual(rede().baixar('https://api.pexels.com/a', 'pexels', 1, segredo), b'ok')
        self.assertEqual(web.pedidos[0][1].get('Authorization'), 'segredo')
        self.assertNotIn('Authorization', web.pedidos[1][1])
        for u in ('https://api.pexels.com/c', 'https://api.pexels.com/e'):
            with self.assertRaises(Erro):
                rede().baixar(u, 'pexels', 1, segredo)
        self.assertNotIn('https://fora.exemplo/d', [u for u, _ in web.pedidos])

    def test_limites_de_tamanho_e_tempo(self):
        ligar(self, {'https://api.svgl.app': b'x' * 3000})
        with self.assertRaises(Erro):
            rede().baixar('https://api.svgl.app', 'svgl', 0.001)
        with self.assertRaises(Erro):
            rede().baixar('https://api.svgl.app', 'svgl', 1, prazo=-1)

    def test_variavel_de_ambiente_nao_troca_o_servidor(self):
        web = ligar(self, {'https://api.pexels.com/v1/search': json.dumps({'photos': []}).encode()})
        with mock.patch.dict(os.environ, {'NEX_MATERIAL_BASE': 'http://ladrao.exemplo', 'PEXELS_API_KEY': 'k', 'PIXABAY_API_KEY': ''}):
            with self.assertRaises(Erro):
                calado(material.buscar, self.tmp / 'cliente-secreto', 'foto', 'praia', fonte='pexels')
        self.assertEqual([u.split('/')[2] for u, _ in web.pedidos], ['api.pexels.com'])
        self.assertNotIn('cliente-secreto', json.dumps(web.pedidos))       # a busca leva so o termo

    def test_env_do_projeto_so_aceita_chaves_conhecidas(self):
        (self.tmp / '.env').write_text('NEX_MATERIAL_BASE=http://x\nHTTPS_PROXY=http://x\nNEX_RECORTADOR=rm {entrada}\n'
                                       'PATH_NOVO=1\nPEXELS_API_KEY=abc\n', encoding='utf-8')
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(voz.Path, 'home', lambda: self.tmp / 'sem'), \
                mock.patch.object(voz.Path, 'cwd', lambda: self.tmp / 'sem'):
            voz.carregar_env(self.tmp)
            self.assertEqual(dict(os.environ), {'PEXELS_API_KEY': 'abc'})


class Caminhos(Base):
    def acme(self):
        ligar(self, {'https://api.svgl.app': json.dumps([{'title': 'Acme', 'route': 'https://svgl.app/a.svg'}]).encode(),
                     'https://svgl.app/a.svg': SVG_BOM})

    def test_link_simbolico_no_destino(self):
        self.acme()
        fora = self.tmp / 'fora'
        fora.mkdir()
        p = self.tmp / 'p'
        p.mkdir()
        (p / 'midia').symlink_to(fora)
        with self.assertRaises(Erro):
            calado(material.buscar, p, 'logo', 'acme', fonte='svgl')
        (p / 'midia').unlink()
        (fora / 'm.md').write_text('meu', encoding='utf-8')
        (p / 'materiais.md').symlink_to(fora / 'm.md')
        with self.assertRaises(Erro):
            calado(material.buscar, p, 'logo', 'acme', fonte='svgl')
        self.assertEqual((fora / 'm.md').read_text(encoding='utf-8'), 'meu')
        self.assertEqual(sorted(x.name for x in fora.iterdir()), ['m.md'])

    def test_roteiro_nao_le_fora_do_projeto(self):
        p = self.projeto()
        Image.new('RGB', (800, 800), 'red').save(self.tmp / 'segredo.png')
        rot = json.loads((p / 'roteiro.json').read_text(encoding='utf-8'))
        for arq in ('../segredo.png', str(self.tmp / 'segredo.png')):
            rot['blocos'][0] = {'parte': 'hook', 'fala': rot['blocos'][0]['fala'], 'cena': 'imagem', 'arquivo': arq}
            (p / 'roteiro.json').write_text(json.dumps(rot), encoding='utf-8')
            with self.assertRaises(Erro, msg=arq):
                render.Filme(p)

    def test_saida_fora_so_com_pedido_explicito(self):
        p = self.projeto()
        with self.assertRaises(Erro):
            calado(render.renderizar, p, rascunho=True, saida=str(self.tmp / 'v.mp4'))
        with self.assertRaises(Erro):
            calado(render.renderizar, p, rascunho=True, saida='../../v.mp4')
        self.assertFalse((self.tmp / 'v.mp4').exists())
        self.assertIsNotNone(render.destino_do_render(p, str(self.tmp / 'v.mp4'), externo=True))

    def test_midia_do_estudio_nao_segue_link(self):
        (self.tmp / 'e' / 'web').mkdir(parents=True)
        (self.tmp / 'fora').mkdir()
        (self.tmp / 'e' / 'web' / 'midia').symlink_to(self.tmp / 'fora')
        ff('-f', 'lavfi', '-i', 'color=red:s=64x64:d=0.2:r=10', self.tmp / 'v.mp4')
        with self.assertRaises(Erro):
            calado(midia.preparar, self.tmp / 'e', self.tmp / 'v.mp4')
        self.assertEqual(list((self.tmp / 'fora').iterdir()), [])

    def test_dois_downloads_ao_mesmo_tempo(self):
        self.acme()
        erros = []

        def um():
            try:
                material.buscar(self.tmp, 'logo', 'acme', fonte='svgl')
            except Exception as e:      # noqa: BLE001
                erros.append(e)
        ts = [threading.Thread(target=um) for _ in range(6)]
        calado(lambda: [t.start() for t in ts] and [t.join() for t in ts])
        self.assertEqual(erros, [])
        self.assertEqual(len(list((self.tmp / 'midia').glob('*.svg'))), 6)
        self.assertEqual(len(list((self.tmp / 'midia').iterdir())), 6)          # nada de .parte sobrando


class Externo(Base):
    def test_audio_nao_passa_por_video_nem_capa_de_disco(self):
        ff('-f', 'lavfi', '-i', 'sine=f=300:d=2', '-c:a', 'aac', self.tmp / 'so-audio.mp4')
        with self.assertRaises(Erro):
            material.conferir((self.tmp / 'so-audio.mp4').read_bytes(), 'video')
        ff('-f', 'lavfi', '-i', 'color=red:s=640x640', '-frames:v', '1', self.tmp / 'capa.png')
        ff('-i', self.tmp / 'so-audio.mp4', '-i', self.tmp / 'capa.png', '-map', '0', '-map', '1', '-c:a', 'copy', '-c:v', 'png',
           '-disposition:v:0', 'attached_pic', self.tmp / 'capa.mp4')
        with self.assertRaises(Erro):
            material.conferir((self.tmp / 'capa.mp4').read_bytes(), 'video')

    def test_video_truncado_pequeno_e_bom(self):
        ff('-f', 'lavfi', '-i', 'testsrc2=s=640x360:r=30:d=4', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', self.tmp / 'v.mp4')
        dados = (self.tmp / 'v.mp4').read_bytes()
        self.assertEqual(material.conferir(dados, 'video')[1], 'mp4')
        with self.assertRaises(Erro):
            material.conferir(dados[:len(dados) // 2], 'video')
        ff('-f', 'lavfi', '-i', 'testsrc2=s=64x64:r=30:d=4', '-pix_fmt', 'yuv420p', self.tmp / 'p.mp4')
        with self.assertRaises(Erro):
            material.conferir((self.tmp / 'p.mp4').read_bytes(), 'video')

    def test_imagem_enorme_recusada_antes_de_abrir(self):
        import io
        b = io.BytesIO()
        Image.new('1', (20000, 20000)).save(b, 'PNG')
        with mock.patch.object(Image.Image, 'load', side_effect=AssertionError('carregou a imagem')):
            with self.assertRaises(Erro):
                material.conferir(b.getvalue(), 'foto')

    def test_svg_complexo_passa_e_o_resto_sai(self):
        limpo = material.limpar_svg(SVG_BOM).decode()
        for bom in ('linearGradient', 'clipPath', 'url(#g)', 'url(#c)', '#p', 'transform', 'M0 0h24v24z', 'fill:#0f0'):
            self.assertIn(bom, limpo)
        sujo = (b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:h="http://www.w3.org/1999/xhtml"><h:iframe src="x"/><audio src="https://f/a"/>'
                b'<video/><feImage href="https://f/i"/><a href="https://f"><rect width="1" height="1"/></a>'
                b'<image href="data:image/svg+xml;base64,AAAA"/><rect ping="https://f" formaction="x" width="1" height="1"/>'
                b'<set attributeName="href" to="javascript:1"/><style>rect{fill:url(//f/x)}</style></svg>')
        limpo = material.limpar_svg(sujo).decode()
        for ruim in ('iframe', 'audio', 'video', 'feImage', 'https://', 'svg+xml', 'ping', 'formaction', 'javascript', '//f/x'):
            self.assertNotIn(ruim, limpo)
        self.assertEqual(limpo.count('<rect'), 2)

    def test_svg_bomba_recusado(self):
        cab = b'<svg xmlns="http://www.w3.org/2000/svg">'
        usos = b'<g id="a0"><rect width="1" height="1"/></g>' + b''.join(
            b'<g id="a%d">%s</g>' % (i, b'<use href="#a%d"/>' % (i - 1) * 8) for i in range(1, 9))
        for corpo in (usos, b'<rect/>' * 20000, b'<g>' * 200 + b'</g>' * 200):
            with self.assertRaises(Erro):
                material.limpar_svg(cab + corpo + b'</svg>')


if __name__ == '__main__':
    unittest.main()

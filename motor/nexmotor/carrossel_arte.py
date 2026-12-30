"""O que o carrossel desenha sem IA: encaixe no tamanho, logo, folha de conferencia, cartao em HTML e arquivos de entrega."""
import io
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from . import anim, codex
from .util import FONTES, RAIZ, escrever, falhar, rodar_texto, temporario

FOTO = RAIZ / 'motores' / 'carrossel' / 'foto.mjs'
KIT = RAIZ / 'motores' / 'carrossel' / 'kit'


def abrir(arquivo):
    """RGB em pe (respeita o EXIF) e em sRGB"""
    try:
        with Image.open(arquivo) as im:
            im = ImageOps.exif_transpose(im)
            perfil, alfa = im.info.get('icc_profile'), None
            if im.mode in ('RGBA', 'LA', 'P') or 'transparency' in im.info:
                im = im.convert('RGBA')
                alfa, im = im.getchannel('A'), im.convert('RGB')
            if perfil:
                try:
                    from PIL import ImageCms
                    im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(perfil)), ImageCms.createProfile('sRGB'),
                                                   outputMode='RGB')
                except Exception:           # perfil estranho: fica a cor como veio
                    pass
            im = im.convert('RGB')
            return Image.composite(im, Image.new('RGB', im.size, 'white'), alfa) if alfa else im
    except (OSError, ValueError, Image.DecompressionBombError):
        falhar(f'{arquivo} nao e uma imagem que eu consiga abrir')


def encaixar(origem, destino, tamanho):
    """cobre o tamanho sem distorcer: reduz e corta o centro. Devolve o aviso, se cortou muito"""
    w, h = tamanho
    im = abrir(origem)
    escala = max(w / im.width, h / im.height)
    nw, nh = max(w, round(im.width * escala)), max(h, round(im.height * escala))
    corte, lado = max((1 - w / nw, 'da largura'), (1 - h / nh, 'da altura'))
    im = im.resize((nw, nh), Image.LANCZOS)
    esq, topo = (nw - w) // 2, (nh - h) // 2
    im.crop((esq, topo, esq + w, topo + h)).save(destino, 'PNG')
    return f'cortei {corte:.0%} {lado} para chegar a {w}x{h}: confira as bordas' if corte > 0.04 else ''


def _com_alfa(origem):
    try:
        with Image.open(origem) as im:
            return ImageOps.exif_transpose(im).convert('RGBA')
    except (OSError, ValueError, Image.DecompressionBombError):
        falhar(f'{origem} nao e uma imagem que eu consiga abrir')


def defeito_do_recorte(im):
    """(quanto, aviso) do objeto que veio com fundo, vazio ou meio transparente por dentro; (0, '') se veio bom"""
    im = im if isinstance(im, Image.Image) else _com_alfa(im)
    h = im.getchannel('A').histogram()
    visivel = sum(h[25:])
    if not visivel:
        return 3, 'o objeto veio vazio'
    if sum(h[:25]) / (im.width * im.height) <= 0.03:
        return 2, 'o objeto veio com fundo, sem transparencia: peca de novo (--ajuste "fundo transparente de verdade, so o objeto")'
    furado = sum(h[25:230]) / visivel
    return (furado, 'o objeto saiu meio transparente por dentro: a letra vai aparecer atraves dele. Peca de novo (--ajuste "o objeto inteiro opaco")') \
        if furado > 0.12 else (0, '')


def recortar(origem, destino):
    """objeto em fundo transparente: tira a sobra em volta e guarda a transparencia. Devolve o aviso, se veio com defeito"""
    im = _com_alfa(origem)
    caixa = im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    if not caixa:
        falhar(f'{origem} veio vazia')
    im.crop(caixa).save(destino, 'PNG')
    return defeito_do_recorte(im)[1]


def contraste(a, b):
    def luz(cor):
        v = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, bl = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    maior, menor = sorted((luz(a), luz(b)), reverse=True)
    return (maior + 0.05) / (menor + 0.05)


def cores_do_kit(cores):
    """as cores da marca nos papeis do kit, sempre legiveis: marca de fundo preto nao inverte claro e escuro, e destaque claro nao vira letra no claro"""
    ok = lambda k, falta: str(cores.get(k) or '') if re.fullmatch(r'#[0-9A-Fa-f]{6}', str(cores.get(k) or '')) else falta          # noqa: E731
    fundo, texto = ok('fundo', '#FFFFFF'), ok('texto', '#0B0F1A')
    tinta, papel = sorted((fundo, texto), key=lambda x: contraste(x, '#000000'))
    forte = ok('destaque', tinta)
    mistura = lambda a, b, q: '#' + ''.join(f'{round(int(a[i:i + 2], 16) * (1 - q) + int(b[i:i + 2], 16) * q):02X}' for i in (1, 3, 5))          # noqa: E731
    no_escuro = next((x for x in (mistura(forte, '#FFFFFF', q) for q in (0, .28, .4, .5, .6)) if contraste(x, tinta) >= 4.5), papel)
    em_cima = lambda x: '#FFFFFF' if contraste('#FFFFFF', x) >= 3.5 or contraste('#FFFFFF', x) >= contraste(tinta, x) else tinta          # noqa: E731
    no_claro = next((x for x in (mistura(forte, tinta, q / 100) for q in range(0, 25, 4)) if contraste(x, papel) >= 3), tinta)          # laranja escurece um pouco; lima e amarelo, nao
    return {'destaque': forte, 'tinta': tinta, 'papel': papel, 'sobre-destaque': em_cima(forte), 'no-claro': no_claro,
            'sobre-claro': forte if no_claro == tinta != forte else em_cima(no_claro), 'no-escuro': no_escuro, 'sobre-escuro': em_cima(no_escuro)}


def com_logo(im, logo, largura, canto=''):
    """o logo real, na margem: embaixo a esquerda, ou no canto pedido ("em cima a direita")"""
    try:
        with Image.open(logo) as marca:
            marca = marca.convert('RGBA')
    except (OSError, ValueError):
        falhar(f'nao consegui abrir o logo {logo}. Use um PNG com fundo transparente')
    largura = max(1, min(int(largura), im.width // 2))
    marca = marca.resize((largura, max(1, round(marca.height * largura / marca.width))), Image.LANCZOS)
    im = im.convert('RGBA')
    lado, pe = round(im.width * 0.09), round(im.height * 0.07)
    im.alpha_composite(marca, (im.width - lado - marca.width if 'direita' in canto else lado,
                               pe if 'cima' in canto else max(0, im.height - pe - marca.height)))
    return im.convert('RGB')


def _letra(tam):
    return ImageFont.truetype(str(FONTES / 'Poppins-Bold.ttf'), tam)


def folha(destino, itens, tamanho, por_linha=5, capa_extra=True):
    """itens: [(rotulo, imagem ou None)]. Embaixo, a capa como na grade do perfil (3:4) e pequena, para julgar a leitura"""
    w, h = 540, round(540 * tamanho[1] / tamanho[0])
    m, faixa = 24, 48
    colunas = max(1, min(por_linha, len(itens)))
    linhas = (len(itens) + por_linha - 1) // por_linha
    capa = itens[0][1] if capa_extra and itens else None
    baixo = []
    if capa:
        grade = ImageOps.fit(capa, (min(tamanho[0], round(tamanho[1] * 3 / 4)), min(tamanho[1], round(tamanho[0] * 4 / 3))))
        baixo = [('capa na grade (3:4)', grade.resize((w, round(w * grade.height / grade.width)), Image.LANCZOS)),
                 ('capa pequena', capa.resize((360, round(360 * capa.height / capa.width)), Image.LANCZOS))]
    largura = max(m + colunas * (w + m), m + sum(i.width + m for _, i in baixo))
    altura = m + linhas * (faixa + h + m) + (faixa + max(i.height for _, i in baixo) + m if baixo else 0)
    tela = Image.new('RGB', (largura, altura), '#2b2b2b')
    d = ImageDraw.Draw(tela)
    for n, (rotulo, im) in enumerate(itens):
        x, y = m + (n % por_linha) * (w + m), m + (n // por_linha) * (faixa + h + m)
        d.text((x, y + 6), str(rotulo), font=_letra(26), fill='white')
        if im:
            tela.paste(im.resize((w, h), Image.LANCZOS), (x, y + faixa))
        else:
            d.rectangle((x, y + faixa, x + w - 1, y + faixa + h - 1), outline='#888888', width=3)
            d.text((x + w // 2, y + faixa + h // 2), str(rotulo), font=_letra(90), fill='#888888', anchor='mm')
    x, y = m, m + linhas * (faixa + h + m)
    for rotulo, im in baixo:
        d.text((x, y + 6), rotulo, font=_letra(26), fill='white')
        tela.paste(im, (x, y + faixa))
        x += im.width + m
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    with temporario(destino) as tmp:
        tela.save(tmp, 'PNG')
        os.replace(tmp, destino)
    return Path(destino)


def css(onde, sistema, letras, kit=False):
    """cartoes/sistema.css, com as letras copiadas para cartoes/fontes/. `letras`: {'Titulo': arquivo, 'Texto': arquivo}"""
    out = []
    for familia, origem in letras.items():
        nome = familia.lower() + Path(origem).suffix.lower()
        destino = onde(f'cartoes/fontes/{nome}')            # `onde` recusa atalho no caminho e cria a pasta
        with temporario(destino) as tmp:
            shutil.copyfile(origem, tmp)
            os.replace(tmp, destino)
        out.append(f'@font-face {{ font-family: "{familia}"; src: url("fontes/{nome}"); font-weight: 100 900; }}')        # sem a faixa, o navegador engorda a letra por conta propria
    cores = ' '.join(f'--{k}: {v};' for k, v in (sistema.get('cores') or {}).items() if re.fullmatch(r'#[0-9A-Fa-f]{6}', str(v)))
    w, h = sistema.get('tamanho') or (1080, 1350)
    cores += ''.join(f' --{k}: {v};' for k, v in cores_do_kit(sistema.get('cores') or {}).items())
    out += [f':root {{ {cores} }}', f'body {{ margin: 0; width: {w}px; height: {h}px; overflow: hidden; }}']
    escrever(onde('cartoes/sistema.css'), '\n'.join(out) + '\n')
    for f in [KIT / 'kit.css', *sorted((KIT / 'fontes').glob('kit-*'))] if kit else []:         # pecas de interface, so para quem usa
        destino = onde('cartoes/kit.css' if f.name == 'kit.css' else f'cartoes/fontes/{f.name}')
        with temporario(destino) as tmp:
            shutil.copyfile(f, tmp)
            os.replace(tmp, destino)


def falta_para_html():
    anim_tem, _ = anim.navegador()
    if not shutil.which('node') or not anim.modulos('playwright') or not anim_tem:
        return 'cartao em html precisa do Node, do Playwright e de um navegador. Rode uma vez:  nex.py preparar'
    return ''


def fotografar(html, destino, raiz, tamanho):
    """html -> png no tamanho exato, sem rede: so le arquivo de dentro de `raiz`. Devolve (aviso, o texto que esta no cartao)"""
    if falta_para_html():
        falhar(falta_para_html())
    r = rodar_texto(['node', FOTO, html, destino, raiz, *tamanho], env=anim.ambiente(), timeout=120)
    if r.returncode:
        erro = next((x[6:] for x in r.stdout.splitlines() if x.startswith('[err] ')), (r.stderr or r.stdout).strip()[-600:])
        if 'browserType.launch' in erro and codex.por_dentro():
            erro = 'o navegador nao abre dentro da area restrita do Codex: rode este mesmo comando pedindo permissao para sair dela'
        falhar(erro)
    da = lambda marca: next((x[len(marca):] for x in r.stdout.splitlines() if x.startswith(marca)), '')          # noqa: E731
    return da('[aviso] '), json.loads(da('[texto] ') or '""')


def exigir_navegador():
    """abre uma pagina vazia: dentro do Codex, descobre na hora se falta permissao"""
    with tempfile.TemporaryDirectory(prefix='nex-carrossel-') as tmp:
        pagina = Path(tmp) / 'vazia.html'
        pagina.write_text('<!doctype html>', encoding='utf-8')
        fotografar(pagina, Path(tmp) / 'vazia.png', Path(tmp), (64, 64))


def jpg(im, destino):
    extra = {}
    try:
        from PIL import ImageCms
        extra['icc_profile'] = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    except Exception:           # Pillow sem o littlecms
        pass
    im.save(destino, 'JPEG', quality=95, subsampling=0, **extra)


def pdf(imagens, destino):
    imagens[0].save(destino, 'PDF', save_all=True, append_images=imagens[1:], resolution=144.0, quality=95)

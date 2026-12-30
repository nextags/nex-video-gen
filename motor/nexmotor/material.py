"""Materiais reais para o video: logo, icone, foto, video, som e textura de fontes publicas, conferidos e registrados
em <projeto>/materiais.md. A requisicao leva so o termo procurado e um User-Agent generico.
Chaves opcionais no ambiente (ou .env): PEXELS_API_KEY, PIXABAY_API_KEY."""
import io
import json
import os
import re
import shutil
import tempfile
import time
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image

from . import rede, voz
from .util import Erro, diga, falhar, no_projeto, rodar, slug

AGENTE = rede.AGENTE
TIPOS = ('logo', 'icone', 'foto', 'video', 'som', 'textura', 'hdri', 'modelo')
# estes vem como conjunto, numa pasta por item
CONJUNTOS = ('textura', 'hdri', 'modelo')
MAPAS = {'cor': ('Diffuse', 'diffuse', '_color'), 'relevo': ('nor_gl', None, '_normalgl'), 'rugosidade': ('Rough', 'rough', '_roughness'),
         'deslocamento': ('Displacement', 'displacement', '_displacement')}
ACEITA = {'logo': ('svg', 'png', 'webp'), 'icone': ('svg',), 'foto': ('jpg', 'png', 'webp'),
          'video': ('mp4', 'webm', 'ogv'), 'som': ('ogg', 'mp3', 'wav', 'flac'), 'textura': ('jpg', 'png', 'webp')}
MAXIMO = {'hdri': 120, 'modelo': 120, 'logo': 8, 'icone': 2, 'foto': 40, 'video': 250, 'som': 60, 'textura': 60}      # MB


def _json(url, fornecedor, credenciais=None):
    try:
        try:
            dados = rede.baixar(url, fornecedor, 30, credenciais, prazo=60)
        except Erro as e:                                        # limite de pedidos: espera uma vez o que o servidor pediu, se for pouco
            pausa = str(getattr(e, 'espera', None) or '')
            if not getattr(e, 'cheio', False) or not pausa.isdigit() or int(pausa) > 60:
                raise
            diga(f'{fornecedor}: limite de pedidos. Espero {pausa} s, como o servidor pediu, e tento so mais uma vez.')
            time.sleep(int(pausa))
            dados = rede.baixar(url, fornecedor, 30, credenciais, prazo=60)
        return json.loads(dados.decode('utf-8'))
    except ValueError:
        raise Erro(f'{urllib.parse.urlsplit(url).netloc} nao devolveu JSON')


def tipo_de(d):
    if d[:8] == b'\x89PNG\r\n\x1a\n':
        return 'png'
    if d[:3] == b'\xff\xd8\xff':
        return 'jpg'
    if d[:4] == b'RIFF' and d[8:12] in (b'WEBP', b'WAVE'):
        return 'webp' if d[8:12] == b'WEBP' else 'wav'
    if d[:4] == b'fLaC':
        return 'flac'
    if d[:3] == b'ID3' or (d[:1] == b'\xff' and d[1:2] > b'\xe0' and d[1:2] != b'\xff'):
        return 'mp3'
    if d[4:8] == b'ftyp':
        return 'mp4'
    if d[:4] == b'\x1aE\xdf\xa3':
        return 'webm'
    if d[:4] == b'OggS':
        return 'ogv'
    ini = d[:2000].lstrip(b'\xef\xbb\xbf \r\n\t').lower()
    if ini.startswith(b'<svg') or (ini.startswith((b'<?xml', b'<!--', b'<!doctype svg')) and b'<svg' in d.lower()):
        return 'svg'
    return None


# so entra o que desenha; o resto sai
ELEMENTOS = {'svg', 'g', 'path', 'rect', 'circle', 'ellipse', 'line', 'polyline', 'polygon', 'text', 'tspan', 'textPath', 'defs',
             'linearGradient', 'radialGradient', 'stop', 'clipPath', 'mask', 'use', 'symbol', 'pattern', 'title', 'desc', 'marker',
             'style', 'image', 'a', 'switch', 'filter', 'feBlend', 'feColorMatrix', 'feComponentTransfer', 'feComposite',
             'feConvolveMatrix', 'feDiffuseLighting', 'feDisplacementMap', 'feDistantLight', 'feDropShadow', 'feFlood', 'feFuncA',
             'feFuncB', 'feFuncG', 'feFuncR', 'feGaussianBlur', 'feMerge', 'feMergeNode', 'feMorphology', 'feOffset',
             'fePointLight', 'feSpecularLighting', 'feSpotLight', 'feTile', 'feTurbulence'}
ATRIBUTOS = set("""
    id class style d x y x1 y1 x2 y2 cx cy r rx ry fx fy fr width height points viewBox preserveAspectRatio transform version
    baseProfile space lang fill fill-rule fill-opacity stroke stroke-width stroke-linecap stroke-linejoin stroke-miterlimit
    stroke-dasharray stroke-dashoffset stroke-opacity opacity color display visibility overflow enable-background clip-path
    clip-rule clipPathUnits mask maskUnits maskContentUnits mask-type gradientUnits gradientTransform spreadMethod offset
    stop-color stop-opacity patternUnits patternContentUnits patternTransform markerWidth markerHeight markerUnits refX refY
    orient marker-start marker-mid marker-end font-family font-size font-weight font-style font-variant font-stretch
    letter-spacing word-spacing text-anchor text-decoration dominant-baseline alignment-baseline baseline-shift dx dy rotate
    textLength lengthAdjust startOffset paint-order shape-rendering text-rendering image-rendering color-interpolation
    color-interpolation-filters vector-effect isolation mix-blend-mode filter filterUnits primitiveUnits in in2 result
    stdDeviation mode type values operator k1 k2 k3 k4 flood-color flood-opacity lighting-color surfaceScale diffuseConstant
    specularConstant specularExponent scale xChannelSelector yChannelSelector radius baseFrequency numOctaves seed
    stitchTiles order kernelMatrix divisor bias targetX targetY edgeMode kernelUnitLength preserveAlpha tableValues slope
    intercept amplitude exponent azimuth elevation z pointsAtX pointsAtY pointsAtZ limitingConeAngle href
""".split())
RASTER = ('data:image/png;base64,', 'data:image/jpeg;base64,', 'data:image/webp;base64,')
MAX_SVG, MAX_NOS, MAX_FUNDO, MAX_PIXELS = 3 * 1024 * 1024, 5000, 40, 40_000_000


def _fora(v):
    """o valor busca alguma coisa fora do arquivo?"""
    v = re.sub(r'[\x00-\x20]', '', v).lower()
    return '@' in v or 'javascript:' in v or '\\' in v or 'expression(' in v or 'image-set(' in v or '<' in v or any(
        not u.lstrip('\'"').startswith('#') for u in re.findall(r'url\(([^)]*)', v))


def limpar_svg(dados):
    """reescreve o SVG so com elementos e atributos graficos conhecidos e sem nada de fora. Devolve bytes."""
    if len(dados) > MAX_SVG:
        raise Erro('SVG grande demais')
    if re.search(rb'<!ENTITY', dados, re.I) or not dados.lstrip(b'\xef\xbb\xbf \r\n\t').startswith(b'<'):
        raise Erro('SVG com entidades XML ou em codificacao estranha: recusado')
    dados = re.sub(rb'<!DOCTYPE[^>]*>', b'', dados, flags=re.I)
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
    try:
        raiz = ET.fromstring(dados)
    except (ET.ParseError, ValueError, LookupError):
        raise Erro('SVG mal formado')
    ns = lambda t: str(t)[1:].split('}')[0] if str(t).startswith('{') else ''      # noqa: E731
    local = lambda t: str(t).rsplit('}', 1)[-1]                                    # noqa: E731
    nosso = lambda t: ns(t) in ('', 'http://www.w3.org/2000/svg') and local(t) in ELEMENTOS      # noqa: E731
    if local(raiz.tag) != 'svg' or not nosso(raiz.tag):
        raise Erro('nao e um SVG')
    nos, ids = 0, {}

    def andar(el, fundo):
        nonlocal nos
        nos += 1
        if nos > MAX_NOS or fundo > MAX_FUNDO:
            raise Erro('SVG complexo demais')
        for k in list(el.attrib):
            n, v = local(k), el.attrib[k]
            if n == 'href':
                ok = v.strip().startswith('#') or (local(el.tag) == 'image' and v.strip().startswith(RASTER))
            else:
                ok = ns(k) in ('', 'http://www.w3.org/XML/1998/namespace') and n in ATRIBUTOS and not _fora(v)
            if ok and n in ('width', 'height', 'viewBox') and any(float(x) > 20000 for x in re.findall(r'\d+(?:\.\d+)?', v)):
                raise Erro('SVG com dimensoes enormes')
            if not ok:
                del el.attrib[k]
        if el.get('id'):
            ids[el.get('id')] = el
        for filho in list(el):
            if not isinstance(filho.tag, str) or not nosso(filho.tag) or (local(filho.tag) == 'style' and _fora(filho.text or '')):
                el.remove(filho)
                continue
            andar(filho, fundo + 1)

    andar(raiz, 0)
    # <use> que puxa <use> em cascata multiplica o desenho sem fim
    custos = {}

    def custo(el, pilha):
        if id(el) in pilha:
            raise Erro('SVG com referencia em circulo')
        if id(el) not in custos:
            alvo = None
            if local(el.tag) == 'use':
                ref = next((v for k, v in el.attrib.items() if local(k) == 'href'), '')
                alvo = ids.get(ref.strip().lstrip('#'))
            total = 1 + sum(custo(f, pilha | {id(el)}) for f in el) + (custo(alvo, pilha | {id(el)}) if alvo is not None else 0)
            if total > 4 * MAX_NOS:
                raise Erro('SVG complexo demais')
            custos[id(el)] = total
        return custos[id(el)]

    custo(raiz, frozenset())
    # <a> vira grupo: desenha igual e nao leva a lugar nenhum
    for el in raiz.iter():
        if local(el.tag) == 'a':
            el.tag = '{http://www.w3.org/2000/svg}g' if ns(el.tag) else 'g'
            el.attrib = {k: v for k, v in el.attrib.items() if local(k) != 'href'}
    return ET.tostring(raiz, encoding='utf-8')


def conferir_midia(arquivo, prazo=60):
    """video externo: imagem de verdade, tamanho e duracao razoaveis e quadros que decodificam ate o fim"""
    lim = ['-protocol_whitelist', 'file']                   # um arquivo de fora nao manda o ffmpeg buscar outro endereco
    r = rodar(['ffprobe', '-v', 'error', *lim, '-show_entries',
               'stream=index,codec_type,width,height:stream_disposition=attached_pic:format=duration', '-of', 'json', arquivo], verificar=False, prazo=prazo)
    try:
        d = json.loads(r.stdout.decode() or '{}')
        dur = float(d.get('format', {}).get('duration') or 0)
    except ValueError:
        raise Erro('video ilegivel')
    v = next((s for s in d.get('streams', []) if s.get('codec_type') == 'video' and not s.get('disposition', {}).get('attached_pic')), None)
    if not v:
        raise Erro('o arquivo nao tem imagem de video (so audio ou capa)')
    w, h = int(v.get('width') or 0), int(v.get('height') or 0)
    if not 480 <= max(w, h) <= 7680 or w * h > MAX_PIXELS:
        raise Erro(f'resolucao recusada: {w}x{h} (lado maior de 480 a 7680)')
    if not 0.5 <= dur <= 3600:
        raise Erro(f'duracao recusada: {dur:.1f} s')
    for t in (0, dur / 2, max(0, dur - 0.5)):
        q = rodar(['ffmpeg', '-v', 'error', *lim, '-ss', f'{t:.2f}', '-i', arquivo, '-map', f'0:{v["index"]}', '-frames:v', '1', '-f', 'framemd5', '-'],
                  verificar=False, prazo=prazo)
        if q.returncode != 0 or not any(x[:1] != b'#' for x in q.stdout.splitlines()):
            raise Erro(f'o video esta cortado ou corrompido (sem quadro em {t:.1f} s)')
    return w, h, dur


def conferir_som(arquivo, prazo=60):
    """audio externo: decodifica ate o fim e nao e silencio. Devolve a duracao."""
    lim = ['-protocol_whitelist', 'file']
    r = rodar(['ffprobe', '-v', 'error', *lim, '-select_streams', 'a:0', '-show_entries', 'stream=codec_type:format=duration', '-of', 'json', arquivo],
              verificar=False, prazo=prazo)
    try:
        d = json.loads(r.stdout.decode() or '{}')
        dur = float(d.get('format', {}).get('duration') or 0)
    except ValueError:
        raise Erro('som ilegivel')
    if not d.get('streams') or not 0.05 <= dur <= 3600:
        raise Erro(f'som recusado: {dur:.1f} s' if d.get('streams') else 'o arquivo nao tem som')
    r = rodar(['ffmpeg', '-hide_banner', '-nostats', '-xerror', *lim, '-i', arquivo, '-map', '0:a:0', '-af', 'volumedetect', '-f', 'null', '-'], verificar=False, prazo=prazo)
    pico = re.search(rb'max_volume: (-?[\d.]+|-inf) dB', r.stderr)
    if r.returncode or not pico or pico[1] == b'-inf' or float(pico[1]) < -60:
        raise Erro('o som esta corrompido ou em silencio')
    return dur


def conferir(dados, tipo):
    """confere tipo e tamanho; devolve (dados limpos, extensao, descricao)"""
    ext = tipo_de(dados)
    if tipo == 'som' and ext == 'ogv':                      # o ogg serve para som e para video
        ext = 'ogg'
    if ext not in ACEITA[tipo]:
        raise Erro(f'o arquivo baixado nao e {"/".join(ACEITA[tipo])} (veio {ext or "outra coisa"})')
    if ext == 'svg':
        return limpar_svg(dados), ext, 'vetor'
    if tipo == 'video':
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / f'v.{ext}'
            arq.write_bytes(dados)
            w, h, dur = conferir_midia(arq)
        return dados, ext, f'{w}x{h}, {dur:.1f}s'
    if tipo == 'som':
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / f's.{ext}'
            arq.write_bytes(dados)
            return dados, ext, f'{conferir_som(arq):.1f}s'
    try:
        im = Image.open(io.BytesIO(dados))                  # so o cabecalho
        if im.width * im.height > MAX_PIXELS:
            raise Erro(f'imagem grande demais ({im.width}x{im.height})')
        im.load()
    except Erro:
        raise
    except Exception:
        raise Erro('imagem corrompida ou grande demais')
    minimo = 128 if tipo == 'logo' else 600
    if max(im.size) < minimo:
        raise Erro(f'imagem pequena demais ({im.width}x{im.height}); minimo {minimo} px no lado maior')
    return dados, ext, f'{im.width}x{im.height}'


# ------------------------------------------------------------------ fontes: cada uma devolve candidatos {url, origem, licenca, autor}
def _c(url, origem, licenca, autor='', **mais):
    return dict(url=url, origem=origem, licenca=licenca, autor=autor, **mais)


def f_svgl(q, n):
    r = _json('https://api.svgl.app?search=' + urllib.parse.quote(q), 'svgl')
    out = []
    lista = [x for x in r if isinstance(x, dict)] if isinstance(r, list) else []
    lista.sort(key=lambda x: str(x.get('title', '')).lower() != q.lower())      # o nome exato primeiro
    for x in lista:
        rota = x.get('route')
        for tema, u in (rota.items() if isinstance(rota, dict) else [('', rota)]):
            out.append(_c(u, f'svgl ({x.get("title")}{" " + tema if tema else ""}) {x.get("url", "")}', 'marca do dono'))
    return out


def f_simpleicons(q, n):
    s = re.sub(r'[^a-z0-9]', '', q.lower().replace('+', 'plus').replace('.', 'dot'))
    return [_c(f'https://cdn.simpleicons.org/{s}', f'Simple Icons ({s})', 'colecao CC0; marca do dono')] if s else []


def f_iconify(q, n):
    r = _json(f'https://api.iconify.design/search?limit={max(32, n)}&query=' + urllib.parse.quote(q), 'iconify')
    out = []
    for nome in r.get('icons', []):
        pre, ic = nome.split(':', 1)
        lic = (r.get('collections', {}).get(pre, {}).get('license') or {}).get('title', 'ver a colecao')
        out.append(_c(f'https://api.iconify.design/{urllib.parse.quote(pre)}/{urllib.parse.quote(ic)}.svg', f'Iconify {nome}', lic))
    return out


def f_commons(q, n, tipo='bitmap'):
    par = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'filetype:{tipo} {q}', 'gsrnamespace': 6,
           'gsrlimit': max(8, n * 3), 'prop': 'imageinfo', 'iiprop': 'url|mime|size|extmetadata', 'iiurlwidth': 2560}
    for espera in (0, 3, 8):                                 # a busca do Commons avisa quando esta cheia
        time.sleep(espera)
        r = _json('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(par), 'commons')
        if 'too-busy' not in str((r.get('error') or {}).get('code')):
            break
    if 'error' in r:
        raise Erro('o Wikimedia Commons recusou a busca agora; tente de novo em instantes')
    pag = sorted(r.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0))
    out = []
    for p in pag:
        ii = (p.get('imageinfo') or [{}])[0]
        md = ii.get('extmetadata', {})
        txt = lambda k: re.sub(r'<[^>]+>', '', str(md.get(k, {}).get('value', ''))).strip()[:80]      # noqa: E731
        u = ii.get('url') if tipo != 'bitmap' else ii.get('thumburl') or ii.get('url')
        if u:
            out.append(_c(u, ii.get('descriptionurl', p.get('title', 'Wikimedia Commons')), txt('LicenseShortName') or 'ver a pagina', txt('Artist')))
    return out


def f_commons_som(q, n):
    """gravacoes do Commons que podem entrar no video sem obrigar o video a mudar de licenca, e sem as pronuncias de palavra"""
    pode = lambda lic: re.fullmatch(r'cc0.*|public domain.*|pd|cc[ -]by[ -]\d.*', lic.strip(), re.I)      # noqa: E731
    verbete = lambda origem: re.search(r'/File:(LL-Q|[A-Z][a-z]{1,2}(-[a-z]{2,3})?-)', origem)            # noqa: E731
    return [c for c in f_commons(q, max(n, 10), 'audio') if pode(c['licenca']) and not verbete(c['origem'])]


def f_openverse_som(q, n):
    """efeitos do Freesound e do Commons em dominio publico (CC0 ou marca de dominio publico), sem chave"""
    r = _json('https://api.openverse.org/v1/audio/?' + urllib.parse.urlencode({'q': q, 'license': 'cc0,pdm', 'page_size': 20}), 'openverse')
    nome = {'cc0': 'CC0', 'pdm': 'Dominio publico'}
    return [_c(x['url'], x.get('foreign_landing_url') or 'Openverse', f'{nome[x["license"]]} {x.get("license_version") or ""}'.strip(), x.get('creator') or '')
            for x in r.get('results', []) if x.get('license') in nome and x.get('url') and not x.get('mature')]


def f_pexels(q, n, video=False):
    chave = os.environ.get('PEXELS_API_KEY')
    if not chave:
        return []
    base = 'https://api.pexels.com/videos/search' if video else 'https://api.pexels.com/v1/search'
    r = _json(f'{base}?per_page={max(5, n)}&query={urllib.parse.quote(q)}', 'pexels', {'api.pexels.com': {'Authorization': chave}})
    if not video:
        return [_c(x['src'].get('large2x') or x['src']['original'], x.get('url', 'Pexels'), 'Pexels License', x.get('photographer', '')) for x in r.get('photos', [])]
    out = []
    for x in r.get('videos', []):
        fs = [f for f in x.get('video_files', []) if f.get('file_type') == 'video/mp4' and max(f.get('width') or 0, f.get('height') or 0) <= 1920]
        if fs:
            f = max(fs, key=lambda f: (f.get('width') or 0) * (f.get('height') or 0))
            out.append(_c(f['link'], x.get('url', 'Pexels'), 'Pexels License', (x.get('user') or {}).get('name', '')))
    return out


def f_pixabay(q, n, video=False):
    chave = os.environ.get('PIXABAY_API_KEY')
    if not chave:
        return []
    r = _json(f'https://pixabay.com/api/{"videos/" if video else ""}?key={urllib.parse.quote(chave)}&per_page={max(5, n)}&q={urllib.parse.quote(q)}', 'pixabay')
    out = []
    for x in r.get('hits', []):
        u = ((x.get('videos') or {}).get('large') or {}).get('url') or ((x.get('videos') or {}).get('medium') or {}).get('url') if video else x.get('largeImageURL')
        if u:
            out.append(_c(u, x.get('pageURL', 'Pixabay'), 'Pixabay Content License', x.get('user', '')))
    return out


def _polyhaven(q, tipo):
    """[(id, nome)] da Poly Haven: nome exato primeiro, depois quem bate no nome, so depois quem bate nas etiquetas"""
    todos = _json(f'https://api.polyhaven.com/assets?t={ {"textura": "textures", "hdri": "hdris", "modelo": "models"}[tipo]}', 'polyhaven')
    termos, exato = q.lower().replace('_', ' ').split(), q.lower().replace(' ', '_')
    nome = lambda i, a: f'{i} {a.get("name", "")}'.lower().replace('_', ' ')      # noqa: E731
    achados = [(i, a) for i, a in todos.items()
               if i == exato or all(t in ' '.join([nome(i, a)] + a.get('tags', []) + a.get('categories', [])).lower() for t in termos)]
    achados.sort(key=lambda x: (x[0] != exato, -sum(t in nome(*x) for t in termos), -x[1].get('download_count', 0)))
    return [(i, a.get('name', i)) for i, a in achados]


def _pacote_polyhaven(ident, tipo):
    """{caminho na pasta: url} do conjunto em 2k"""
    fs = _json(f'https://api.polyhaven.com/files/{urllib.parse.quote(ident)}', 'polyhaven')
    tam = lambda no: (no or {}).get('2k') or (no or {}).get('1k') or {}      # noqa: E731
    if tipo == 'hdri':
        return {f'{slug(ident)}.hdr': tam(fs.get('hdri'))['hdr']['url']}
    if tipo == 'modelo':
        g = tam(fs.get('gltf'))['gltf']
        out = {f'{slug(ident)}.gltf': g['url']}
        for rel, f in g.get('include', {}).items():
            if not re.fullmatch(r'([\w-]+/)*[\w.-]+\.(bin|jpe?g|png)', rel, re.I) or '..' in rel:
                raise Erro(f'o modelo pede um arquivo com caminho estranho: {rel[:60]}')
            out[rel] = f['url']
        return out
    out = {}
    for nosso, (a, b, _z) in MAPAS.items():
        no = tam(fs.get(a) or fs.get(b))
        u = (no.get('jpg') or no.get('png') or {}).get('url')
        if u:
            out[f'{nosso}.{u.rsplit(".", 1)[-1].lower()}'] = u
    return out


def f_ambientcg(q, n):
    r = _json(f'https://ambientcg.com/api/v2/full_json?type=Material&include=downloadData&sort=Popular&limit={n + 2}&q={urllib.parse.quote(q)}', 'ambientcg')
    out = []
    for a in r.get('foundAssets', []):
        zips = (((a.get('downloadFolders', {}).get('default') or {}).get('downloadFiletypeCategories') or {}).get('zip') or {}).get('downloads', [])
        z = next((x for x in zips if x.get('attribute') == '2K-JPG'), None)
        if z:
            out.append((str(a.get('assetId')), z['downloadLink']))
    return out


def _mapas_do_zip(dados):
    try:
        z = zipfile.ZipFile(io.BytesIO(dados))
        out = {}
        for nosso, (_a, _b, fim) in MAPAS.items():
            m = next((m for m in z.namelist() if m.lower().endswith(fim + '.jpg')), None)
            if m:
                if z.getinfo(m).file_size > 60 * 1024 * 1024:
                    raise Erro('textura grande demais')
                out[f'{nosso}.jpg'] = z.read(m)
    except zipfile.BadZipFile:
        raise Erro('o pacote de textura veio corrompido')
    if 'cor.jpg' not in out:
        raise Erro('o pacote de textura nao tem o mapa de cor')
    return out


def _conferir_parte(nome, dados):
    fim = nome.rsplit('.', 1)[-1].lower()
    if fim in ('jpg', 'jpeg', 'png'):
        conferir(dados, 'textura')
    elif fim == 'hdr' and not dados.startswith((b'#?RADIANCE', b'#?RGBE')):
        raise Erro('o HDRI baixado nao e um arquivo .hdr')
    elif fim == 'gltf':
        try:
            d = json.loads(dados)
            fora = [x.get('uri', '') for x in d.get('images', []) + d.get('buffers', []) if '://' in x.get('uri', '')]
        except (ValueError, AttributeError, TypeError):
            raise Erro('o modelo baixado nao e um glTF')
        if 'asset' not in d or fora:
            raise Erro('o modelo baixado nao e um glTF completo')


def _conjuntos(pasta, destino, tipo, termo, n, fontes, cena):
    """um item = uma pasta midia/<tipo>-<id>/, montada ao lado e so entao publicada"""
    feitos, motivos, nomes = [], [], []
    for fonte in fontes:
        if len(feitos) >= n:
            break
        try:
            cands = _polyhaven(termo, tipo) if fonte == 'polyhaven' else f_ambientcg(termo, n)
        except (Erro, KeyError, TypeError, ValueError, AttributeError) as e:
            motivos.append(f'{fonte}: {e if isinstance(e, Erro) else "resposta inesperada"}')
            continue
        nomes += [f'{i} ({x})' if fonte == 'polyhaven' else i for i, x in cands[:8]]
        for ident, extra in cands[:n + 3]:
            if len(feitos) >= n:
                break
            tmp = Path(tempfile.mkdtemp(prefix='.novo-', dir=destino))
            try:
                if fonte == 'polyhaven':
                    partes = {rel: rede.baixar(u, fonte, MAXIMO[tipo]) for rel, u in _pacote_polyhaven(ident, tipo).items()}
                    origem = f'https://polyhaven.com/a/{ident}'
                else:
                    partes = _mapas_do_zip(rede.baixar(extra, fonte, MAXIMO[tipo]))
                    origem = f'https://ambientcg.com/view?id={ident}'
                if not partes:
                    raise Erro(f'{ident}: sem arquivos para baixar')
                for rel, dados in partes.items():
                    _conferir_parte(rel, dados)
                    (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                    (tmp / rel).write_bytes(dados)
                base = re.sub(r'[^\w-]+', '-', ident)
                arq, k = destino / f'{tipo}-{base}', 2
                while arq.exists():
                    arq, k = destino / f'{tipo}-{base}-{k}', k + 1
                tmp.chmod(0o755)
                tmp.replace(arq)
            except (Erro, KeyError, TypeError, ValueError, OSError) as e:
                motivos.append(f'{fonte}: {str(e).splitlines()[0] if isinstance(e, Erro) else ident + ": resposta inesperada"}')
                continue
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            registrar(pasta, f'midia/{arq.name}/', _c('', origem, 'CC0'), cena)
            diga(f'{arq}  ({", ".join(sorted(partes))}) · {origem} · CC0')
            feitos.append(arq)
    if nomes:
        diga('achados para este termo: ' + ', '.join(nomes[:12]) + '. Para escolher outro, rode de novo com o nome exato.')
    return feitos, motivos


FONTES = {
    'logo': [('svgl', f_svgl), ('simpleicons', f_simpleicons), ('commons', lambda q, n: f_commons(q + ' logo', n, 'drawing'))],
    'icone': [('iconify', f_iconify)],
    'foto': [('pexels', f_pexels), ('pixabay', f_pixabay), ('commons', f_commons)],
    'video': [('pexels', lambda q, n: f_pexels(q, n, True)), ('pixabay', lambda q, n: f_pixabay(q, n, True)),
              ('commons', lambda q, n: f_commons(q, n, 'video'))],
    'som': [('openverse', f_openverse_som), ('commons', f_commons_som)],
    'textura': [('polyhaven', None), ('ambientcg', None)],
    'hdri': [('polyhaven', None)],
    'modelo': [('polyhaven', None)],
}


def registrar(pasta, arquivo, c, cena):
    md = no_projeto(pasta, 'materiais.md', escrita=True)
    try:
        with md.open('x', encoding='utf-8') as f:
            f.write('# Materiais\n\n| arquivo | de onde veio | licenca | autor | cena |\n|---|---|---|---|---|\n')
    except FileExistsError:
        pass
    limpo = lambda s: ' '.join(str(s).split()).replace('|', '/')       # noqa: E731
    with md.open('a', encoding='utf-8') as f:
        f.write(f'| {arquivo} | {limpo(c["origem"])} | {limpo(c["licenca"])} | {limpo(c["autor"])} | {limpo(cena or "")} |\n')


def _publicar(destino, base, ext, todas, dados):
    """grava no primeiro nome livre, sem nunca sobrescrever (vale com dois downloads ao mesmo tempo)"""
    fd, tmp = tempfile.mkstemp(dir=destino, suffix='.parte')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(dados)
        os.chmod(tmp, 0o644)
        k = 1
        while True:
            arq = destino / f'{base}-{k}.{ext}'
            if not any((destino / f'{base}-{k}.{e}').exists() for e in todas):
                try:
                    arq.open('xb').close()
                    os.replace(tmp, arq)
                    return arq
                except FileExistsError:
                    pass
            k += 1
    finally:
        Path(tmp).unlink(missing_ok=True)


def buscar(pasta, tipo, termo, n=1, fonte=None, cena=None):
    """baixa ate n materiais para <projeto>/midia/ e escreve uma linha por item em materiais.md"""
    pasta = Path(pasta)
    termo = ' '.join(termo.split())
    if tipo not in TIPOS:
        falhar(f'tipo "{tipo}" nao existe. Tipos: {", ".join(TIPOS)}')
    if not termo:
        falhar('diga o que procurar.')
    voz.carregar_env(pasta)
    fontes = [(k, f) for k, f in FONTES[tipo] if not fonte or k == fonte]
    if not fontes:
        falhar(f'fonte "{fonte}" nao vale para {tipo}. Fontes: {", ".join(k for k, _ in FONTES[tipo])}')
    destino = no_projeto(pasta, 'midia', escrita=True)
    no_projeto(pasta, 'materiais.md', escrita=True)
    destino.mkdir(parents=True, exist_ok=True)
    n = max(1, min(int(n), 10))
    feitos, motivos, vistos, pede_nome, cheias = [], [], set(), False, []
    if tipo in CONJUNTOS:
        feitos, motivos = _conjuntos(pasta, destino, tipo, termo, n, [k for k, _ in fontes], cena)
        fontes = []
    for nome, f in fontes:
        if len(feitos) >= n:
            break
        try:
            cands = f(termo, n)
        except (Erro, KeyError, TypeError, ValueError, AttributeError) as e:
            motivos.append(f'{nome}: {e if isinstance(e, Erro) else "resposta inesperada"}')
            cheias += [motivos[-1]] if getattr(e, 'cheio', False) else []
            continue
        if not cands:
            motivos.append(f'{nome}: nada encontrado' + ('' if os.environ.get(f'{nome.upper()}_API_KEY') or nome not in ('pexels', 'pixabay') else ' (sem chave)'))
        for c in cands[:n + 6]:
            if len(feitos) >= n:
                break
            if c['url'] in vistos:
                continue
            if len(vistos) >= 4 * n + 8:                    # teto de downloads por busca
                break
            vistos.add(c['url'])
            try:
                dados = rede.baixar(c['url'], nome, MAXIMO[tipo])
                dados, ext, desc = conferir(dados, tipo)
                arq = _publicar(destino, f'{tipo}-{slug(termo)}', ext, ACEITA[tipo], dados)
            except Erro as e:
                motivos.append(f'{nome}: {str(e).splitlines()[0]}')
                if getattr(e, 'cheio', False):                   # os outros arquivos vem do mesmo lugar: nao insiste
                    cheias.append(motivos[-1])
                    break
                continue
            registrar(pasta, f'midia/{arq.name}', c, cena)
            diga(f'{arq}  ({desc}) · {c["origem"]} · {c["licenca"]}' + (f'\n  ({cheias.pop()}; usei outra fonte livre: {nome})' if cheias else ''))
            feitos.append(arq)
            pede_nome = pede_nome or c['licenca'].upper().startswith('CC BY')
    if feitos and tipo == 'som':
        diga('som de lugar (chuva, rua, sala): brief.json, "ambiente": "midia/<arquivo>" e "ambiente_volume" (0 a 1). '
             'Som de uma acao: no eventos.json, "arquivo": "midia/<arquivo>" no momento em que ela acontece.'
             + ('\nLicenca CC BY pede o nome do autor na descricao do post (esta em materiais.md).' if pede_nome else ''))
    if not feitos:
        falhar(f'nao consegui {tipo} para "{termo}".\n  ' + '\n  '.join(motivos[:8]) +
               ('\nTente em ingles, com o nome da coisa que faz o som ("rain window", "bicycle bell"), ou baixe a mao e ponha em midia/.' if tipo == 'som' else
                '\nTente outro termo, a fonte oficial da marca, ou peca o arquivo ao usuario.'))
    diga(f'registrado em {pasta / "materiais.md"}. Abra o arquivo e confira se e a coisa certa e a versao atual.')
    return feitos

"""Motor longo: video 16:9 de 8 a 20 minutos, cena por cena, com cache.

Cada cena vira um ou dois blocos (a emenda com a anterior e o corpo), renderizados sozinhos e guardados em
cache/ com um codigo calculado de tudo que os afeta. O som e montado a parte, uma vez, no fim."""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave
from pathlib import Path

from . import anim, aprovacao as regra, midia as midia_curta, som, vozestudio
from .util import (FONTES, RAIZ, diga, duracao, falhar, gravar, guardar_editado, ler, no_projeto, pode_gravar, precisa, publicar, rodar, slug, soma,
                   temporario, trocando)

MOTOR = RAIZ / 'motores' / 'longo'
FORMATOS = RAIZ / 'formatos' / 'longo'
KIT = RAIZ / 'motores' / 'sob-medida' / 'kit'
BASE = RAIZ / 'motores' / 'sob-medida' / 'modelo' / 'web'
CENA3D = RAIZ / 'motores' / 'cena3d' / 'kit'
FPS, SR = 30, 48000
VERSAO_CACHE = 1
VIDEO = ('.mp4', '.mov', '.m4v', '.webm', '.mkv')
BORRAO = 6                  # amostras por quadro so nos trechos rapidos (medido: ver LEIA.md; 2 e 3 mostram copias)
NAVEGADORES = 3             # medido nesta maquina; --paginas muda


# ---------------------------------------------------------------- projeto
def _sha(dados):
    return hashlib.sha1(dados if isinstance(dados, bytes) else json.dumps(dados, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


class Projeto:
    def __init__(self, caminho):
        from .projeto import achar
        p = achar(caminho)
        self.dir = next((c for c in (p / 'longo', p) if (c / 'mapa.json').exists()), None)
        if not self.dir:
            falhar(f'nao achei o projeto longo "{caminho}" (falta mapa.json). O mapa sai de  nex.py longo produzir <projeto> --mapa')
        d = self.dir
        self.cache, self.saida = (no_projeto(p, (d / x).relative_to(p), escrita=True) for x in ('cache', 'saida'))       # nada se apaga por um atalho
        self.mapa = ler(d / 'mapa.json')
        self.fps = int(self.mapa.get('fps', FPS))
        self.formato = self.mapa.get('formato')
        self.formato_dir = FORMATOS / self.formato if self.formato else None
        if self.formato and not self.formato_dir.is_dir():
            falhar(f'formato "{self.formato}" nao existe em {FORMATOS}')
        est = d / 'estilo.json'
        if not est.exists() and self.formato_dir:
            est = self.formato_dir / 'estilo.json'
        self.estilo = ler(est, padrao={})
        pal = ler(d / 'fala' / 'palavras.json', padrao=[])
        self.palavras = pal.get('palavras', []) if isinstance(pal, dict) else pal
        cat = ler(d / 'midia.json', padrao=[])
        cat = cat.get('midias', cat.get('itens', [])) if isinstance(cat, dict) else cat
        self.midias = {m['id']: m for m in cat}
        self.montagem = ler(d / 'fala' / 'montagem.json', padrao=[])
        self._shas = ler(self.cache / 'arquivos.json', padrao={})
        self.cenas = self._cenas()
        self.total = self.cenas[-1]['ate']
        fontes = [p for _, p in self.scripts()[1] + self.modulo()] + sorted((self.dir / 'cenas').glob('*.js'))
        self.usa_tempo_global = any(re.search(r'tVideo|c\.inicio', p.read_text(encoding='utf-8', errors='replace'))
                                    for p in fontes if 'vendor' not in p.parts and p.parent != MOTOR / 'telas')

    def _cenas(self):
        lista = self.mapa.get('cenas') or []
        if not lista:
            falhar('o mapa.json nao tem cenas')
        ids, fim, out = set(), 0, []
        for i, c in enumerate(lista):
            cid = c.get('id')
            if not cid or not re.fullmatch(r'[\w-]+', cid) or cid in ids:
                falhar(f'cena {i + 1} do mapa: "id" ausente, repetido ou com caracteres alem de letras, numeros, - e _ ({cid!r})')
            ids.add(cid)
            de, ate = c.get('de'), c.get('ate')
            if not isinstance(de, int) or not isinstance(ate, int):
                falhar(f'cena {cid}: "de" e "ate" sao em quadros inteiros do video final (30 por segundo)')
            if de != fim or ate <= de:
                falhar(f'cena {cid}: "de" deveria ser {fim} (sem buraco nem sobreposicao) e "ate" maior que "de"; veio [{de}, {ate})')
            fim = ate
            out.append({**c, 'tipo': c.get('tipo') or cid, 'n': ate - de})
        for i, c in enumerate(out):
            tr = c.get('transicao')
            tr = {'tipo': tr} if isinstance(tr, str) else dict(tr or {})
            q = int(tr.get('quadros', 12)) if tr and tr.get('tipo', 'corte') != 'corte' and i + 1 < len(out) else 0
            if q and q >= out[i + 1]['n']:
                falhar(f'cena {c["id"]}: a transicao ({q} quadros) e maior que a cena seguinte')
            c['q_sai'], c['tr'] = q, tr
        return out

    def sha_arquivo(self, p):
        p = Path(p)
        if not p.exists():
            return None
        s = p.stat()
        k, marca = str(p.resolve()), [s.st_size, s.st_mtime_ns]
        v = self._shas.get(k)
        if not v or v[:2] != marca:
            v = self._shas[k] = marca + [soma(p)[:20]]
        return v[2]

    def salvar_shas(self):
        gravar(self.cache / 'arquivos.json', self._shas)

    def rel(self, p):
        p = Path(p)
        for pre, raiz in (('P:', self.dir), ('R:', RAIZ)):
            try:
                return pre + p.resolve().relative_to(raiz).as_posix()
            except ValueError:
                pass
        return str(p)

    def abs(self, r):
        return self.dir / r[2:] if r.startswith('P:') else RAIZ / r[2:] if r.startswith('R:') else Path(r)

    # ------------------------------------------------------------ o que a pagina carrega
    def scripts(self):
        """(estilos, scripts) na ordem, como caminhos relativos ao servidor, e os arquivos deles"""
        css, js = [], []

        def pasta(prefixo, raiz, padrao, alvo):
            if raiz and raiz.is_dir():
                alvo.extend((prefixo + p.relative_to(raiz).as_posix(), p) for p in sorted(raiz.glob(padrao)))
        for sub in ('pessoa', 'telas'):
            pasta(f'motor/{sub}/', MOTOR / sub, '*.css', css)
            pasta(f'motor/{sub}/', MOTOR / sub, '*.js', js)
        for padrao in ('*.css', 'cenas/*.css'):
            pasta('formato/', self.formato_dir, padrao, css)
        for padrao in ('*.js', 'cenas/*.js'):
            lote = []
            pasta('formato/', self.formato_dir, padrao, lote)
            js += sorted(lote, key=_ordem)
        pasta('web/', self.dir / 'web', '*.css', css)
        pasta('web/', self.dir / 'web', '*.js', js)
        pasta('objetos/', self.dir / 'objetos', '*.js', js)
        return css, js

    def modulo(self):
        """biblioteca que precisa carregar antes (formato/web/carrega.js, um modulo): devolve os scripts dela, em ordem"""
        web = self.formato_dir / 'web' if self.formato_dir else None
        if not web or not (web / 'carrega.js').exists():
            return []
        return sorted((('formato/web/' + p.name, p) for p in web.glob('*.js') if p.name != 'carrega.js'), key=_ordem)


def _ordem(item):
    nome = item[1].name
    return (0 if nome.startswith(('nucleo', 'pp')) else 1 if nome.startswith('objetos') else 3 if nome.startswith('tipos') else 2, nome)


def _gsap(env):
    return Path(env['NEX_GSAP']) if env.get('NEX_GSAP') else falhar('falta o GSAP. Rode:  nex.py preparar')


# ---------------------------------------------------------------- o que entra em cada cena
def _palavras(pr, c):
    ini, fim = c['de'] / pr.fps, c['ate'] / pr.fps
    return [{'id': w.get('id'), 'texto': w['texto'], 'de': round(max(0, w['de'] - ini), 3), 'ate': round(w['ate'] - ini, 3)}
            for w in pr.palavras if ini - 1e-6 <= w['de'] < fim - 1e-6]


def _recorte_pronto(pr, mid, cena):
    m = ler(pr.dir / 'midia' / mid / 'pessoa.json', padrao=None)
    return bool(m and (m.get('cenas') or {}).get(cena) is not None)


def _midias_da_cena(pr, c):
    """ids de video que a cena usa -> ajustes do mapa"""
    fonte = pr.dir / 'cenas' / f'{c["id"]}.js'
    texto = json.dumps({k: c.get(k) for k in ('dados', 'pessoa', 'midias')}, ensure_ascii=False)
    if fonte.exists():
        texto += fonte.read_text(encoding='utf-8')
    usados = {}
    for m in c.get('midias') or []:
        m = {'id': m} if isinstance(m, str) else m
        usados[m['id']] = m
    for mid, m in pr.midias.items():
        if str(m.get('arquivo', '')).lower().endswith(VIDEO) and re.search(r'["\']' + re.escape(mid) + r'["\']', texto):
            usados.setdefault(mid, {})
    pessoa = (c.get('pessoa') or {}).get('midia')
    if pessoa and _recorte_pronto(pr, pessoa, c['id']):       # a peca da pessoa ja deixou os quadros em midia/<id>/
        usados.pop(pessoa, None)
    elif pessoa:
        usados.setdefault(pessoa, {})
    out = {}
    for mid, ajuste in usados.items():
        cat = pr.midias.get(mid, {})
        e = {**cat, **ajuste, 'id': mid}
        e_pessoa = mid == pessoa
        arq = e.get('arquivo')
        if e_pessoa and not arq and not pr.montagem:
            arq = f'midia/{mid}/video.mp4'
        if arq and arq != 'montagem':
            if not (pr.dir / arq).exists():
                falhar(f'cena {c["id"]}: o video "{mid}" aponta para {arq}, que nao existe')
        elif not (e_pessoa and pr.montagem):
            falhar(f'cena {c["id"]}: o video "{mid}" nao esta em midia.json (precisa de id e arquivo)')
        else:
            arq = None
        trecho = e.get('trecho')
        de = e.get('de', trecho[0] if isinstance(trecho, (list, tuple)) and trecho else None)
        if de is None:
            de = c['de'] / pr.fps if e_pessoa else 0          # a pessoa anda junto com o video final
        mascara = e.get('mascara')
        if not mascara and (pr.dir / 'midia' / mid / 'mascara.mp4').exists():
            mascara = f'midia/{mid}/mascara.mp4'
        recorte = bool(e.get('recorte', e_pessoa and (c['pessoa'].get('modo', 'recorte') == 'recorte')))
        out[mid] = {'ident': slug(f'{c["id"]}-{mid}', 80), 'arquivo': arq, 'de': float(de), 'recorte': recorte, 'mascara': mascara if recorte else None,
                    'manter': e.get('manter'), 'velocidade': float(e.get('velocidade', 1)), 'largura': int(e.get('largura', 1920)),
                    'dur': round((c['n'] + c['q_sai']) / pr.fps, 4)}
    return out


def _cenario(pr):
    """o lugar atras da pessoa, o mesmo no video inteiro (nex.py pessoa cenario)"""
    return ler(pr.dir / 'midia' / '_cenario' / 'cenario.json', padrao=None)


def _pedido_cena(pr, i, estados):
    c = pr.cenas[i]
    ant = pr.cenas[i - 1] if i else None
    herdados = {o['id']: {k: o[k] for k in ('tipo', 'props', 'estado', 'velocidade')} for o in estados.get(ant['id'], [])} if ant else {}
    if ant and ant.get('pessoa') and (_cenario(pr) or {}).get('n'):
        herdados.pop('fundo', None)                            # antes havia um lugar, e nao a cor do tema: nao ha cor de onde partir
    pessoa = c.get('pessoa')
    midias = _midias_da_cena(pr, c)
    if pessoa and pessoa.get('midia'):
        pessoa = {**pessoa, 'ident': (midias.get(pessoa['midia']) or {}).get('ident', pessoa['midia']),
                  'medidas': ler(pr.dir / 'midia' / pessoa['midia'] / 'pessoa.json', padrao=None), 'cenario': _cenario(pr)}
    return {'id': c['id'], 'tipo': c['tipo'], 'dur': round(c['n'] / pr.fps, 4), 'dados': c.get('dados', {}), 'tema': c.get('tema'),
            'pessoa': pessoa, 'capitulo': c.get('capitulo'), 'palavras': _palavras(pr, c), 'herdados': herdados,
            'fica_de_antes': [x for x in ant.get('fica') or [] if x in herdados] if ant else [], 'midia': midias, 'ultima': i + 1 == len(pr.cenas),
            'mudaTema': bool(ant) and ant.get('tema') != c.get('tema'),
            # o instante no video so entra quando alguma biblioteca o usa: senao, mover uma cena nao a refaz
            'inicio': round(c['de'] / pr.fps, 4) if pr.usa_tempo_global else 0}


def _arquivos_citados(pr, obj):
    if isinstance(obj, dict):
        obj = list(obj.values())
    if isinstance(obj, list):
        return [a for v in obj for a in _arquivos_citados(pr, v)]
    if isinstance(obj, str) and 0 < len(obj) < 250 and '\n' not in obj and '.' in obj:
        p = pr.dir / obj
        if p.is_file():
            return [(obj, pr.sha_arquivo(p))]
    return []


class Trabalho:
    """uma pagina a desenhar: cena sozinha, ou a emenda (cena que sai + cena que entra)"""

    def __init__(self, pr, i, estados, emenda=False):
        self.pr, self.i = pr, i
        idx = [i - 1, i] if emenda else [i]
        self.pedidos = [_pedido_cena(pr, k, estados) for k in idx]
        self.transicao = None
        if emenda:
            a = pr.cenas[i - 1]
            self.transicao = {'tipo': a['tr']['tipo'], 'dir': a['tr'].get('dir'), 'dur': round(a['q_sai'] / pr.fps, 4)}
        css, js = pr.scripts()
        cenas = [(f'cenas/{p["id"]}.js', pr.dir / 'cenas' / f'{p["id"]}.js') for p in self.pedidos]
        js = js + [x for x in cenas if x[1].exists()]
        self.estilos, self.lista_js = css, js
        self.em_3d = any('cena3d' in p.read_text(encoding='utf-8', errors='replace') for _, p in js if MOTOR not in p.parents)       # em qualquer grafia

    def virtuais(self, midia_js='window.MIDIA={};'):
        pr = self.pr
        modelo = pr.dir / 'web' / 'index.html'
        html = (modelo if modelo.exists() else MOTOR / 'web' / 'index.html').read_text(encoding='utf-8')
        kit = [f'kit/{n}.js' for n in ('nucleo', 'midia', 'texto', 'camera', 'interface', 'acabamento')]
        nomes = ['vendor/gsap.min.js', 'pedido.js', 'base/base.js', *kit, 'midia/midia.js', 'motor/web/longo.js', *[n for n, _ in self.lista_js], 'boot.js']
        estilos = '\n'.join(f'<link rel="stylesheet" href="{n}">' for n, _ in self.estilos)
        boot, mapa = 'MOTOR_LONGO.montar();', {}
        modulo = pr.modulo()
        if modulo:
            tres = pr.formato_dir / 'web' / 'vendor' / 'three.module.min.js'
            if tres.exists():
                mapa['imports'] = {'three': './formato/web/vendor/three.module.min.js'}
            boot = (f'window.PP_SCRIPTS={json.dumps([n for n, _ in modulo])};\n'
                    "import('./formato/web/carrega.js').then(() => MOTOR_LONGO.montar()).catch(e => { window.NEXL_FALHA = 'biblioteca do formato: ' + e.message; });")
        if self.em_3d:                                  # cada copia do kit com o seu three.js: ele remenda os shaders
            mapa['scopes'] = {f'./{pasta}-{x}/': {'three': f'./tres-{x}/build/three.module.js', 'three/addons/': f'./tres-{x}/examples/jsm/',
                                                  'rapier': './rapier/rapier.es.js'} for x in 'ab' for pasta in ('cena3d', 'tres')}
        if mapa:
            estilos += f'\n<script type="importmap">{json.dumps(mapa)}</script>'
        html = html.replace('<!--ESTILOS-->', estilos)
        html = html.replace('<!--SCRIPTS-->', '\n'.join(f'<script src="{n}"></script>' for n in nomes))
        # volume e efeitos permitidos sao aplicados na mixagem: a pagina ve um som neutro, e mudar o som nao refaz imagem
        estilo = {**pr.estilo, 'som': {'ganho_efeitos': 1}}
        pedido = {'cenas': self.pedidos, 'transicao': self.transicao, 'estilo': estilo,
                  'intervalos': {p['id']: {'inicio': 0, 'fim': p['dur'], 'dur': p['dur']} for p in self.pedidos},
                  'semente': int(_sha(self.pedidos[-1]['id'])[:6], 16) + 1, 'base_fontes': 'formato/' if pr.formato else ''}
        return {'index.html': html, 'pedido.js': 'window.PEDIDO=' + json.dumps(pedido, ensure_ascii=False) + ';',
                'midia/midia.js': midia_js, 'boot.js': boot}

    def chave(self, extra):
        pr = self.pr
        v = self.virtuais()
        v['modulo'] = [(n, pr.sha_arquivo(p)) for n, p in pr.modulo()]
        midias = [[(m['ident'], pr.sha_arquivo(pr.dir / m['arquivo']) if m['arquivo'] else _sha(pr.montagem), m['de'], m['dur'], m['velocidade'],
                    m['recorte'], m['largura'], pr.sha_arquivo(pr.dir / m['mascara']) if m['mascara'] else None) for m in p['midia'].values()] for p in self.pedidos]
        return _sha([VERSAO_CACHE, extra, v['index.html'], v['pedido.js'], v['boot.js'], v['modulo'], midias, _arquivos_citados(pr, [p['dados'] for p in self.pedidos]),
                     pr.sha_arquivo(MOTOR / 'render.mjs'), pr.sha_arquivo(MOTOR / 'web' / 'longo.js')])

    def rotas(self, env, tmp):
        pr = self.pr
        r = [['motor/', [MOTOR]], ['kit/', [KIT]], ['fonts/', [FONTES]], ['vendor/', [_gsap(env).parent]], ['base/', [BASE]],
             ['midia/', ([tmp / 'web' / 'midia'] if tmp else []) + [pr.dir / 'midia']]]
        if pr.formato_dir:
            r += [['formato/', [pr.formato_dir]]]
        if self.em_3d:
            tres, rapier = anim.exigir_3d()
            r += [[f'cena3d-{x}/', [CENA3D]] for x in 'ab'] + [[f'tres-{x}/', [tres / 'three']] for x in 'ab'] + [['rapier/', [rapier / anim.RAPIER]]]
        r += [['', [pr.dir / 'web', pr.dir]]]
        return [[p, [str(x) for x in ds]] for p, ds in r]


# ---------------------------------------------------------------- videos dentro das cenas
def _cortar(entrada, de, dur, saida, fps, velocidade=1.0):
    rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{max(0, de):.4f}', '-i', entrada, '-t', f'{dur * velocidade + 1 / fps:.4f}',
           '-vf', f'fps={fps}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', saida])


def _preparar_midia(pr, trabalho, tmp, escala, fps):
    """extrai so os trechos que a pagina usa, em tmp/web/midia; devolve o midia.js"""
    (tmp / 'web' / 'midia').mkdir(parents=True, exist_ok=True)
    feitos = {}
    for p in trabalho.pedidos:
        for mid, m in p['midia'].items():
            if m['ident'] in feitos:
                continue
            seg = tmp / f'{m["ident"]}.mp4'
            if m['arquivo']:
                _cortar(pr.dir / m['arquivo'], m['de'], m['dur'], seg, fps, m['velocidade'])
            else:                                       # pessoa: monta o trecho pela montagem (original -> final)
                partes, a, b = [], m['de'], m['de'] + m['dur']
                for k, x in enumerate(sorted(pr.montagem, key=lambda x: x['inicio_final'])):
                    i0, i1 = x['inicio_final'] / pr.fps, x['fim_final'] / pr.fps
                    if i1 <= a or i0 >= b:
                        continue
                    ini = x['inicio_original'] + max(0, a - i0)
                    parte = tmp / f'{m["ident"]}-{k}.mp4'
                    _cortar(pr.dir / x['arquivo'], ini, min(i1, b) - max(i0, a) - 1 / fps, parte, fps)
                    partes.append(parte)
                if not partes:
                    falhar(f'cena {p["id"]}: a montagem nao cobre o trecho da pessoa ({a:.2f} a {b:.2f} s)')
                lista = tmp / f'{m["ident"]}.txt'
                lista.write_text(''.join(f"file '{x}'\n" for x in partes), encoding='utf-8')
                rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-c', 'copy', seg])
            mascara = None
            if m['recorte']:
                if m['mascara']:
                    mascara = tmp / f'{m["ident"]}-mascara.mp4'
                    _cortar(pr.dir / m['mascara'], m['de'], m['dur'], mascara, fps, m['velocidade'])
                else:                                   # o recorte e caro: a mascara do trecho fica no cache
                    chave = _sha([pr.sha_arquivo(pr.dir / m['arquivo']) if m['arquivo'] else _sha(pr.montagem), m['de'], m['dur'], m['velocidade'], fps])
                    mascara = pr.cache / 'mascara' / f'{chave}.mp4'
                    if not mascara.exists():
                        mascara.parent.mkdir(parents=True, exist_ok=True)
                        parcial = mascara.with_name(mascara.stem + '.parcial.mp4')
                        midia_curta._mascara(seg, parcial)
                        parcial.replace(mascara)
            midia_curta.preparar(str(tmp), seg, m['ident'], m['recorte'], mascara, pr.dir / m['manter'] if m['manter'] else None,
                                 largura=max(2, int(m['largura'] * escala)))
            seg.unlink()
            feitos[m['ident']] = True
    metas = {d.parent.name: json.loads(d.read_text(encoding='utf-8')) for d in sorted((tmp / 'web' / 'midia').glob('*/meta.json'))}
    return 'window.MIDIA=' + json.dumps(metas) + ';'


# ---------------------------------------------------------------- o navegador
class Navegador:
    def __init__(self, pr, paginas):
        self.pr, self.paginas = pr, paginas
        precisa('node', 'ffmpeg', 'ffprobe')
        self.env = anim.ambiente()
        self.proc = None
        self.n = 0

    def __enter__(self):
        self.pr.cache.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(prefix='tmp-', dir=self.pr.cache))
        self.proc = subprocess.Popen(['node', str(MOTOR / 'render.mjs'), str(self.paginas)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     env=self.env, text=True, encoding='utf-8')
        self.pendentes = {}
        return self

    def __exit__(self, tipo, *_):
        try:
            self.proc.stdin.close()
            if tipo:
                self.proc.kill()
            self.proc.wait(timeout=60)
            self.proc.stdout.close()
        finally:
            shutil.rmtree(self.tmp, ignore_errors=True)

    def enviar(self, trabalho, largura, fps, extra, midia=True, dono=None):
        self.n += 1
        job = f't{self.n}'
        tmp, midia_js = None, 'window.MIDIA={};'
        if midia and any(p['midia'] for p in trabalho.pedidos):
            tmp = self.tmp / job
            midia_js = _preparar_midia(self.pr, trabalho, tmp, largura / 1920, fps)
        pedido = {'job': job, 'largura': largura, 'fps': fps, 'rotas': trabalho.rotas(self.env, tmp), 'virtuais': trabalho.virtuais(midia_js), **extra}
        self.pendentes[job] = (dono, tmp)
        self.proc.stdin.write(json.dumps(pedido) + '\n')
        self.proc.stdin.flush()

    def receber(self):
        while True:
            linha = self.proc.stdout.readline()
            if not linha:
                falhar('o navegador fechou sozinho (veja as mensagens acima; rode  nex.py preparar)')
            if linha.startswith('@@'):
                r = json.loads(linha[2:])
                dono, tmp = self.pendentes.pop(r['job'])
                if tmp:
                    shutil.rmtree(tmp, ignore_errors=True)
                return dono, r


def _deps(pr, caminhos):
    fora = str((pr.cache / 'tmp-').resolve())
    return {pr.rel(p): pr.sha_arquivo(p) for p in caminhos if not str(Path(p).resolve()).startswith(fora)}


def _vale(pr, manifesto, chave):
    return bool(manifesto) and manifesto.get('chave') == chave and all(pr.sha_arquivo(pr.abs(k)) == v for k, v in manifesto.get('deps', {}).items())


def _erro(r, cena):
    falhar(f'cena {cena}: ' + r['erro'])


def estados(pr, nav):
    """estado final dos objetos de cada cena (a seguinte pode herdar); um depende do anterior"""
    out = {}
    for i, c in enumerate(pr.cenas[:-1]):
        t = Trabalho(pr, i, out)
        chave = t.chave(['estado', c.get('fica')])
        arq = pr.cache / 'estado' / f'{c["id"]}.json'
        m = ler(arq, padrao=None) if arq.exists() else None
        if not _vale(pr, m, chave):
            nav.enviar(t, 640, pr.fps, {'op': 'estado', 't': c['n'] / pr.fps, 'fica': []}, dono=c['id'])
            _, r = nav.receber()
            if not r['ok']:
                _erro(r, c['id'])
            feitos = [o['id'] for o in r['objetos']]
            for x in [x for x in c.get('fica') or [] if x not in feitos]:
                msg = (f'cena {c["id"]}: "{x}" deveria seguir para a proxima cena, mas esta cena nao o declara com c.objeto(\'{x}\', {{...}}). '
                       f'Ela declara: {", ".join(feitos) or "nenhum"}')
                if not c.get('fica_auto'):                # pedido por quem dirigiu: sem ele a passagem nao existe
                    falhar(msg)
                diga('AVISO: ' + msg)
            m = {'chave': chave, 'deps': _deps(pr, r['deps']), 'objetos': r['objetos']}
            gravar(arq, m)
        out[c['id']] = m['objetos']
    return out


# ---------------------------------------------------------------- render por blocos
def blocos(pr, janelas=None):
    """[(indice, emenda?, q0, q1)] em quadros da cena; janelas = [(ini, fim)] em quadros do video"""
    out = []
    for ini, fim in janelas or [(0, pr.total)]:
        for i, c in enumerate(pr.cenas):
            q = pr.cenas[i - 1]['q_sai'] if i else 0
            for emenda, a, b in ((True, 0, q), (False, q, c['n'])):
                q0, q1 = max(a, ini - c['de']), min(b, fim - c['de'])
                if q1 > q0:
                    out.append((i, emenda, q0, q1))
    return out


def renderizar_blocos(pr, lista, perfil, pasta, paginas, limite=None, forcar=()):
    """perfil = (largura, fps, borrao). Devolve [(bloco, arquivo, manifesto)] ou None se o limite de tempo acabou."""
    largura, fps, borrao = perfil
    inicio = time.time()
    pasta = pr.cache / pasta
    pasta.mkdir(parents=True, exist_ok=True)
    prontos, fazer = {}, []
    with Navegador(pr, paginas) as nav:
        est = estados(pr, nav)
        for k, (i, emenda, q0, q1) in enumerate(lista):
            c = pr.cenas[i]
            t = Trabalho(pr, i, est, emenda)
            k0, k1 = round((c['de'] + q0) * fps / pr.fps), round((c['de'] + q1) * fps / pr.fps)
            if k1 <= k0:
                continue
            extra = {'op': 'video', 't0': k0 / fps - c['de'] / pr.fps, 'n': k1 - k0, 'borrao': borrao}
            chave = t.chave([largura, fps, extra])
            nome = f'{c["id"]}{".emenda" if emenda else ""}' + ('' if pasta.name not in ('amostra', 'trecho') else f'.{q0}-{q1}')
            arq, man = pasta / f'{nome}.mp4', pasta / f'{nome}.json'
            try:
                m = json.loads(man.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                m = None
            if c['id'] not in forcar and _vale(pr, m, chave) and arq.exists() and pr.sha_arquivo(arq) == m.get('video'):
                prontos[k] = (lista[k], arq, m)
            else:
                fazer.append((k, t, extra, chave, arq, man, c['id']))
        diga(f'{len(prontos)} bloco(s) prontos no cache, {len(fazer)} a renderizar')
        fila, voando, quadros = list(fazer), 0, 0
        falha = None
        while fila or voando:
            while fila and voando < paginas and not falha and (limite is None or time.time() - inicio < limite or not quadros + voando):
                k, t, extra, chave, arq, man, cid = fila.pop(0)
                parcial = arq.with_name(arq.stem + '.parcial.mp4')
                nav.enviar(t, largura, fps, {**extra, 'saida': str(parcial)}, dono=(k, chave, arq, man, parcial, cid))
                voando += 1
            if not voando:
                break
            (k, chave, arq, man, parcial, cid), r = nav.receber()
            voando -= 1
            if not r['ok']:
                falha = falha or (r, cid)
                fila = []
                continue
            parcial.replace(arq)
            m = {'chave': chave, 'deps': _deps(pr, r['deps']), 'video': pr.sha_arquivo(arq), 'quadros': r['quadros'],
                 'sons': r['sons'], 'insercoes': r['insercoes']}
            man.write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
            prontos[k] = (lista[k], arq, m)
            quadros += r['quadros']
            diga(f'  {arq.stem}: {r["quadros"]} quadros em {r["segundos"]:.1f} s' + (f' ({r["borrados"]} com borrao)' if r.get('borrados') else ''))
            for a in r['avisos']:
                diga(f'  AVISO ({cid}): {a}')
        pr.salvar_shas()
        if falha:
            _erro(*falha)
        if fila:
            diga(f'limite de tempo: faltam {len(fila)} bloco(s). Rode o mesmo comando de novo para continuar.')
            return None
    if quadros:
        s = time.time() - inicio
        diga(f'{quadros} quadros novos em {s:.1f} s ({quadros / s:.1f} quadros/s): 1 minuto de video leva {60 * fps * s / quadros / 60:.1f} min')
    return [prontos[k] for k in sorted(prontos)]


# ---------------------------------------------------------------- som
def _np():
    try:
        import numpy
        return numpy
    except ImportError:
        falhar('o som precisa do numpy:  python3 -m pip install numpy')


def _fonte(pr, arq, pasta, feitos):
    """decodifica uma vez para PCM em disco e le por pedacos"""
    np = _np()
    arq = Path(arq)
    if arq not in feitos:
        if not arq.exists():
            falhar(f'audio nao encontrado: {arq}')
        raw = pasta / f'{len(feitos)}.f32'
        r = rodar(['ffmpeg', '-v', 'error', '-y', '-i', arq, '-map', '0:a:0', '-ac', '2', '-ar', SR, '-f', 'f32le', raw], verificar=False)
        if r.returncode or not raw.exists() or not raw.stat().st_size:
            diga(f'AVISO: {arq.name} nao tem som que eu consiga ler; ignorado')
            feitos[arq] = None
        else:
            x = np.memmap(raw, dtype='float32', mode='r').reshape(-1, 2)
            pico = float(np.percentile(np.abs(x[::37]), 99.9)) or float(np.abs(x).max()) or 1.0
            feitos[arq] = (x, pico)
    return feitos[arq]


def audio_do_projeto(pr, prontos):
    """junta audio.json, mapa e o que as cenas declararam: {voz, trilha, ambiente, efeitos, insercoes} + eventos.

    Nenhum som gerado por codigo entra. efeitos = so arquivos reais {arquivo, t, ganho}, de audio.json ou de "sons"
    da cena no mapa. Os momentos que o kit, as bibliotecas e as transicoes marcam viram eventos (sugestoes), sem som."""
    ent = ler(pr.dir / 'audio.json', padrao={})
    total = pr.total / pr.fps
    a = {k: [dict(x) for x in ent.get(k, [])] for k in ('voz', 'trilha', 'ambiente', 'efeitos', 'insercoes')}
    if not a['voz'] and pr.mapa.get('voz'):
        a['voz'] = [{'arquivo': pr.mapa['voz'], 'no_video': 0}]
    if not a['voz'] and pr.montagem:
        a['voz'] = [{'arquivo': x['arquivo'], 'entra': x['inicio_original'], 'sai': x['fim_original'], 'no_video': x['inicio_final'] / pr.fps} for x in pr.montagem]
    for k in ('trilha', 'ambiente'):
        if not a[k] and pr.mapa.get(k):
            a[k] = [{'arquivo': pr.mapa[k], 'no_video': 0}]
    for x in [t for t in a['trilha'] if t.get('arquivo') == 'cama']:
        diga('AVISO: a trilha "cama" e som gerado por codigo e nao entra mais; aponte um arquivo de musica')
        a['trilha'].remove(x)
    eventos, vistos = [], set()
    for (i, emenda, q0, q1), _, m in prontos:
        c = pr.cenas[i]
        if c['id'] in vistos or emenda:
            continue
        vistos.add(c['id'])
        ini = c['de'] / pr.fps
        for e in c.get('sons') or []:
            if not e.get('arquivo'):
                falhar(f'cena {c["id"]}: cada item de "sons" precisa de "arquivo" (um som real) e "t"')
            a['efeitos'].append({**e, 't': round(ini + float(e.get('t', 0)), 4)})
        for e in m['sons']:
            eventos.append({'t': round(ini + e['t'], 3), 'o_que_acontece': e.get('o_que_acontece') or f'cena {c["id"]}: acao marcada pela biblioteca',
                            'som_sugerido': e.get('som_sugerido', e.get('som')), 'forca': e.get('forca', e.get('ganho', .5))})
        for x in m['insercoes']:
            a['insercoes'].append({'arquivo': x['arquivo'], 'entra': x['de'], 'sai': x['de'] + x['dur'], 'no_video': round(ini + x['no_video'], 4),
                                   'ganho': x['ganho'], 'prioridade': 1})
    for c in pr.cenas[:-1]:
        if c['q_sai']:
            eventos.append({'t': round(c['ate'] / pr.fps, 3), 'o_que_acontece': f'transicao "{c["tr"]["tipo"]}" depois da cena {c["id"]}',
                            'som_sugerido': 'passagem', 'forca': .3})
    a['efeitos'] = [e for e in a['efeitos'] if 0 <= float(e.get('t', e.get('no_video', 0))) < total]
    return a, sorted(eventos, key=lambda e: e['t'])


def mixar(pr, audio, saida):
    saida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.som-', dir=saida.parent, ignore_cleanup_errors=True) as tmp:
        return _mixar(pr, audio, saida, Path(tmp))


def _mixar(pr, audio, saida, tmp):
    """uma mixagem so, em blocos de 30 s; a trilha abaixa na fala e nas insercoes, o som do lugar nao; -14 LUFS"""
    np = _np()
    n = round(pr.total / pr.fps * SR)
    estilo = pr.estilo.get('som') or {}
    vol_trilha = float(estilo.get('trilha', 1.0)) if isinstance(estilo.get('trilha', 1.0), (int, float)) else 1.0
    vol_fx = float(estilo.get('ganho_efeitos', 1.0))
    fontes, itens = {}, []          # itens: (bus, inicio, tamanho, ler(a, b) -> amostras estereo)

    def de_arquivo(bus, x, alvo, repete=False):
        arq = pr.dir / x['arquivo']
        if bus == 'voz' and arq.exists():
            arq = vozestudio.tratada(pr.dir, arq)[0]
        f = _fonte(pr, arq, tmp, fontes)
        if f is None:
            return
        dados, pico = f
        a0 = min(len(dados), round(float(x.get('entra') or 0) * SR))
        a1 = min(len(dados), round(float(x['sai']) * SR)) if x.get('sai') is not None else len(dados)
        ini = round(float(x.get('no_video', 0)) * SR)
        tam = n - ini if repete else min(a1 - a0, n - ini)
        if tam <= 0 or a1 <= a0:
            return
        g = alvo / max(pico, 1e-3)
        g = (min(g, 10 ** (som.FUNDO_SOBE / 20)) if bus == 'ambiente' else g) * float(x.get('ganho', 1.0))          # fundo quase mudo nao vira chiado
        rampa = round((.4 if bus in ('trilha', 'ambiente') else .008) * SR)

        def ler_trecho(a, b):
            idx = np.arange(a, b)
            y = dados[a0 + (idx % (a1 - a0) if repete else idx)] * g
            borda = np.minimum(1, np.minimum(idx + 1, tam - idx) / rampa)
            return y * borda[:, None].astype('float32')
        itens.append((bus, ini, tam, ler_trecho))

    for x in audio['voz']:
        de_arquivo('voz', x, .7)
    for x in audio['insercoes']:
        de_arquivo('insercoes', x, .55)
    for x in audio['trilha']:
        de_arquivo('trilha', x, .22, repete=x.get('sai') is None and x.get('repete', True))
    for x in audio.get('ambiente', []):
        de_arquivo('ambiente', {**x, 'ganho': float(x.get('ganho', 1.0)) * float(estilo.get('ambiente', 1.0))}, .05, repete=x.get('sai') is None)
    for e in audio['efeitos']:
        if not e.get('arquivo'):
            falhar(f'efeito sem "arquivo" no audio.json: {e}')
        de_arquivo('efeitos', {**e, 'no_video': e.get('t', e.get('no_video', 0)), 'ganho': float(e.get('ganho', .5)) * vol_fx}, .6)

    def trecho(a, b, buses):
        y = np.zeros((b - a, 2), dtype='float32')
        for bus, ini, tam, ler_trecho in itens:
            x0, x1 = max(a, ini), min(b, ini + tam)
            if bus in buses and x1 > x0:
                y[x0 - a:x1 - a] += ler_trecho(x0 - ini, x1 - ini)
        return y

    bruto = tmp / 'bruto.wav'
    passo, jan = 30 * SR, SR // 50
    curva = None
    if any(x[0] == 'trilha' for x in itens):
        falas = []
        for a in range(0, n, passo):                                         # onde ha fala, em janelas de 20 ms
            v = np.abs(trecho(a, min(n, a + passo), ('voz', 'insercoes'))).mean(axis=1)
            alto = np.sqrt(np.add.reduceat(v ** 2, np.arange(0, len(v), jan)) / jan) > .012
            falas += [[(a + i * jan) / SR, (a + (i + 1) * jan) / SR] for i in np.flatnonzero(alto)]
        curva = np.array(som.curva_da_musica(falas, -11.0) or [(0.0, 0.0)])
    with wave.open(str(bruto), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        for a in range(0, n, passo):
            b = min(n, a + passo)
            y = trecho(a, b, ('voz', 'insercoes', 'efeitos', 'ambiente'))
            if curva is not None:
                db = np.interp(np.arange(a, b) / SR, curva[:, 0], curva[:, 1])
                y += trecho(a, b, ('trilha',)) * (vol_trilha * .5 * 10 ** (db / 20))[:, None].astype('float32')
            misturado = np.clip(y * .5, -1, 1) * 32767       # so arquivos reais somados, com 6 dB de folga: quem segura o pico e o limitador do fim
            w.writeframes(misturado.astype('<i2').tobytes())
    for k in list(fontes):
        fontes[k] = None
    itens.clear()
    som.nivelar(bruto, saida)
    return saida


# ---------------------------------------------------------------- montagem final
def juntar(pr, arquivos, audio_wav, saida, lista_nome='lista.txt', trocar=False):
    lista = pr.cache / lista_nome
    lista.write_text(''.join(f"file '{a.resolve()}'\n" for a in arquivos), encoding='utf-8')
    with trocando(pr.dir, saida, trocar) as tmp:
        rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-i', audio_wav, '-map', '0:v:0', '-map', '1:a:0',
               '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-ar', SR, '-movflags', '+faststart', tmp])
    return saida


def _recortar(pr, wav, janelas):
    """deixa no arquivo so os trechos pedidos, um depois do outro"""
    partes = ''.join(f'[0:a]atrim=start_sample={round(a / pr.fps * SR)}:end_sample={round(min(b, pr.total) / pr.fps * SR)},asetpts=N/SR/TB[a{k}];' for k, (a, b) in enumerate(janelas))
    with temporario(wav) as cortado:
        rodar(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-filter_complex', partes + ''.join(f'[a{k}]' for k in range(len(janelas))) + f'concat=n={len(janelas)}:v=0:a=1[a]',
               '-map', '[a]', cortado])
        os.replace(cortado, wav)


def montar(pr, perfil, pasta, nome, paginas, janelas=None, limite=None, forcar=(), trocar=False):
    lista = blocos(pr, janelas)
    if not lista:
        falhar('o trecho pedido esta fora do video')
    pode_gravar(pr.dir, pr.saida / f'{nome}.mp4', trocar)          # antes de gastar tempo de render
    prontos = renderizar_blocos(pr, lista, perfil, pasta, paginas, limite, forcar)
    if prontos is None:
        return None
    pr.saida.mkdir(exist_ok=True)
    audio, eventos = audio_do_projeto(pr, prontos)
    gravar(pr.saida / 'audio.json', audio)
    gravar(pr.saida / 'eventos.json', eventos)
    wav = pr.saida / f'{nome}.wav'
    with temporario(wav) as novo:
        mixar(pr, audio, novo)
        if janelas:                                   # recorta do mix inteiro os mesmos trechos da imagem
            _recortar(pr, novo, janelas)
        guardar_editado(pr.dir, wav)
        publicar(pr.dir, novo, wav)
    out = juntar(pr, [a for _, a, _ in prontos], wav, pr.saida / f'{nome}.mp4', f'lista-{nome}.txt', trocar)
    pr.salvar_shas()
    diga(f'pronto: {out}  ({duracao(out):.2f} s)')
    return out


# ---------------------------------------------------------------- o que foi aprovado e o que sai
def perfil_final(pr):
    """(largura, quadros por segundo, borrao) do acabamento: a amostra e o video final usam estes, e so estes"""
    b = (pr.estilo.get('movimento') or {}).get('borrao', BORRAO)
    return int(pr.mapa.get('largura', 1920)), pr.fps, BORRAO if b is True else int(b or 0)


def _faixa(pr, nome):
    """arquivos de uma faixa de som: os do audio.json ou, sem eles, o do mapa"""
    itens = [x.get('arquivo') for x in ler(pr.dir / 'audio.json', padrao={}).get(nome, [])] or [pr.mapa.get(nome)]
    return [pr.sha_arquivo(pr.dir / a) for a in itens if a]


def assinatura(pr):
    """o que a pessoa aprova ao ver a amostra: aparencia, acabamento e musica. Corrigir uma cena depois nao derruba o sim."""
    cen = _cenario(pr) if any(c.get('pessoa') for c in pr.cenas) else None
    return {'estilo': _sha(pr.estilo), 'cenario': (cen or {}).get('versao'), 'biblioteca': pr.formato, 'acabamento': list(perfil_final(pr)),
            'trilha': _faixa(pr, 'trilha'), 'ambiente': _faixa(pr, 'ambiente')}


def anotar(pr, nome):
    """ao lado da amostra ou da previa fica o que a gerou"""
    gravar(pr.saida / f'{nome}.json', {'video': soma(pr.saida / f'{nome}.mp4'), 'assinatura': assinatura(pr), 'voz': _faixa(pr, 'voz'),
                                       'tipos': sorted({c['tipo'] for c in pr.cenas})})


def _producao(pr):
    return {**ler(pr.dir.parent / 'producao.json', padrao={}), **ler(pr.dir / 'producao.json', padrao={})}


def aprovacao(pr):
    """(ficha do que a pessoa aprovou e ainda vale, motivo de nao valer). O que precisa do sim depende da forma de producao"""
    est = _producao(pr)
    nome = regra.exigida(est)
    sim, video, ficha = est.get('aprovacoes', {}).get(nome), pr.saida / f'{nome}.mp4', ler(pr.saida / f'{nome}.json', padrao={})
    if not sim:
        return None, f'a pessoa ainda nao aprovou a {nome}'
    if not video.is_file() or soma(video) != sim or ficha.get('video') != sim:
        return None, f'a {nome} foi refeita depois do sim'
    motivo = regra.mudou(ficha.get('assinatura'), assinatura(pr))
    return (None, motivo) if motivo else (ficha, None)


def exigir(pr, sem_amostra=False):
    """portao do video inteiro, igual ao do video curto"""
    from . import voz
    casa = pr.dir.parent if pr.dir.name == 'longo' else pr.dir
    faltam = voz.sem_voz(casa, ler(casa / 'roteiro.json', padrao={}))
    if faltam:
        falhar(f'ainda falta a voz de {", ".join(faltam)}: o video sairia so com uma parte. Gere ou importe a voz dessas partes, sincronize e complete '
               'a direcao e o mapa. Para entregar so o que esta pronto, tire os outros capitulos do roteiro-longo.md e rode o conferir.py de novo.')
    if sem_amostra:
        diga('AVISO: renderizando sem amostra aprovada, a pedido (--sem-amostra).')
        return
    ficha, motivo = aprovacao(pr)
    if motivo:
        nome = regra.exigida(_producao(pr))
        falhar(f'parei antes do video inteiro: {motivo}. Rode  nex.py longo {nome} <projeto>  , mostre a pessoa e, com o sim dela,  '
               f'nex.py longo produzir <projeto> --aprovar {nome}   (--sem-amostra so se ela pedir para pular).')
    novos = sorted({c['tipo'] for c in pr.cenas} - set(ficha['tipos']))
    if novos:
        diga(f'AVISO: tipos de cena que nao estavam no que foi aprovado: {", ".join(novos)}. Mostre uma previa desses trechos.')
    if ficha['voz'] != _faixa(pr, 'voz'):
        diga('AVISO: a voz mudou depois do sim. Se mudou quem fala, mostre outra amostra.')


# ---------------------------------------------------------------- comandos
def _quadros(pr, seg):
    return min(pr.total, max(0, round(float(seg) * pr.fps)))


def _tc(s):
    s = max(0, s)
    return f'{int(s // 60)}:{s % 60:05.2f}'


def fotos(pr, quadros_video, largura, pasta, paginas):
    """fotos em quadros escolhidos do video; devolve {quadro: arquivo}"""
    pasta.mkdir(parents=True, exist_ok=True)
    out = {}
    por_bloco = {}
    for q in quadros_video:
        i = next(i for i, c in enumerate(pr.cenas) if c['de'] <= q < c['ate'])
        local = q - pr.cenas[i]['de']
        emenda = bool(i) and local < pr.cenas[i - 1]['q_sai']
        por_bloco.setdefault((i, emenda), []).append((q, local))
    with Navegador(pr, paginas) as nav:
        est = estados(pr, nav)
        fila, voando = list(por_bloco.items()), 0
        while fila or voando:
            while fila and voando < paginas:
                (i, emenda), qs = fila.pop(0)
                saidas = [pasta / f'q{q:06d}.jpg' for q, _ in qs]
                out.update({q: s for (q, _), s in zip(qs, saidas)})
                nav.enviar(Trabalho(pr, i, est, emenda), largura, pr.fps,
                           {'op': 'fotos', 'tempos': [l / pr.fps for _, l in qs], 'saidas': [str(s) for s in saidas]}, dono=pr.cenas[i]['id'])
                voando += 1
            cid, r = nav.receber()
            voando -= 1
            if not r['ok']:
                _erro(r, cid)
    return out


def folha(pr, cada=None, paginas=NAVEGADORES):
    from PIL import Image, ImageDraw, ImageFont
    total = pr.total / pr.fps
    cada = cada or max(2.0, total / 120)
    qs = sorted({min(pr.total - 1, round((k + .5) * cada * pr.fps)) for k in range(max(1, math.ceil(total / cada)))})
    pasta = no_projeto(pr.dir, 'cache/folha', escrita=True)
    for velha in pasta.glob('q??????.jpg'):
        velha.unlink()
    arqs = fotos(pr, qs, 320, pasta, paginas)
    col, lw, lh, barra = 6, 320, 180, 24
    fonte = ImageFont.truetype(str(FONTES / 'Poppins-Medium.ttf'), 15)
    saidas = []
    pr.saida.mkdir(exist_ok=True)
    for n, ini in enumerate(range(0, len(qs), 60)):
        grupo = qs[ini:ini + 60]
        im = Image.new('RGB', (col * lw, math.ceil(len(grupo) / col) * (lh + barra)), '#202020')
        d = ImageDraw.Draw(im)
        for k, q in enumerate(grupo):
            x, y = (k % col) * lw, (k // col) * (lh + barra)
            im.paste(Image.open(arqs[q]).resize((lw, lh)), (x, y + barra))
            c = next(c for c in pr.cenas if c['de'] <= q < c['ate'])
            d.text((x + 6, y + 3), f'{_tc(q / pr.fps)}  {c["id"]}'[:38], font=fonte, fill='#fff')
        arq = pr.saida / ('folha.jpg' if not n else f'folha_{n + 1}.jpg')
        im.save(arq, quality=88)
        saidas.append(arq)
    diga('folha de quadros: ' + ', '.join(map(str, saidas)))
    return saidas


def amostra_janelas(pr, seg=6.0):
    vistos, janelas = set(), []
    for c in pr.cenas:
        if c['tipo'] in vistos:
            continue
        vistos.add(c['tipo'])
        tam = min(c['n'], round(seg * pr.fps))
        ini = c['de'] + max(0, min(c['n'] - tam, round(c['n'] * .2)))
        janelas.append((ini, ini + tam))
    return janelas


def _picos_de_quadro(arq):
    """[(tempo, mudanca %)] lendo o video pequeno em cinza, 10 por segundo"""
    np = _np()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(arq), '-vf', 'fps=10,scale=192:108,format=gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    ant, out, k = None, [], 0
    with p:
        while len(b := p.stdout.read(192 * 108)) == 192 * 108:
            x = np.frombuffer(b, dtype='uint8').astype('int16')
            mud = 0.0 if ant is None else float((np.abs(x - ant) > 10).mean() * 100)
            out.append((k / 10, mud, float(x.std())))
            ant, k = x, k + 1
    return out


def _faixas(amostras, cond, minimo):
    out, ini = [], None
    for a in amostras + [None]:
        if a is not None and cond(a):
            ini = a[0] if ini is None else ini
        elif ini is not None:
            fim = a[0] if a is not None else amostras[-1][0] + .1
            if fim - ini >= minimo:
                out.append((ini, fim))
            ini = None
    return out


def conferir(pr, arquivo=None, textos=True, paginas=NAVEGADORES):
    arq = Path(arquivo) if arquivo else pr.saida / 'video.mp4'
    if not arq.exists():
        falhar(f'nao achei {arq}. Rode  nex.py longo render  antes (ou passe --arquivo).')
    probs = []                                       # (tempo, gravidade, texto)
    total = pr.total / pr.fps
    mov = pr.estilo.get('movimento') or {}
    r = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pts_time', '-of', 'csv=p=0', arq])
    pts = sorted(float(x.split(',')[0]) for x in r.stdout.decode().split() if x.strip(', '))
    fps_v = (len(pts) - 1) / (pts[-1] - pts[0]) if len(pts) > 1 else pr.fps
    fps_v = min((10, 24, 25, 30, 60), key=lambda f: abs(f - fps_v))
    for a, b in zip(pts, pts[1:]):
        if b - a > 1.5 / fps_v:
            probs.append((a, 'erro', f'queda de quadro: buraco de {b - a:.2f} s'))
    if abs(len(pts) - round(total * fps_v)) > 1:
        probs.append((total, 'erro', f'duracao: {len(pts)} quadros, o mapa pede {round(total * fps_v)}'))
    q = _picos_de_quadro(arq)
    for a, b in _faixas(q, lambda x: x[2] < 3, .6):
        probs.append((a, 'erro', f'tela vazia (cor chapada) por {b - a:.1f} s'))
    limite = float(mov.get('parado_max', 6))
    for a, b in _faixas(q, lambda x: x[1] < .15, limite):
        probs.append((a, 'aviso', f'parado por {b - a:.1f} s (limite {limite:g} s; confira se a pausa e de proposito)'))
    cortes, trocas = [], []                           # deteccoes a menos de 0,3 s contam como uma
    for t, m, _ in q:
        for lista, lim in ((cortes, 45), (trocas, 12)):
            if m >= lim and (not lista or t - lista[-1][1] >= .3):
                lista.append([t, t])
            elif m >= lim:
                lista[-1][1] = t
    lufs, pico = som.medir(arq)
    if lufs <= -60:
        probs.append((0, 'aviso', 'video sem som'))
    elif abs(lufs + 14) > 1:
        probs.append((0, 'erro', f'volume em {lufs:.1f} LUFS (alvo -14)'))
    if pico > -.5:
        probs.append((0, 'erro', f'pico em {pico:.1f} dB (estoura)'))
    if textos:
        with Navegador(pr, paginas) as nav:
            est = estados(pr, nav)
            fila, voando = list(range(len(pr.cenas))), 0
            while fila or voando:
                while fila and voando < paginas:
                    i = fila.pop(0)
                    dur = pr.cenas[i]['n'] / pr.fps
                    nav.enviar(Trabalho(pr, i, est), 640, pr.fps, {'op': 'textos', 'tempos': [min(dur - .3, k + 1.0) for k in range(max(1, int(dur)))]}, dono=i)
                    voando += 1
                i, r = nav.receber()
                voando -= 1
                if not r['ok']:
                    _erro(r, pr.cenas[i]['id'])
                ditos = set()
                for am in r['textos']:
                    for p in am['problemas']:
                        if (p['tipo'], p['texto']) not in ditos:
                            ditos.add((p['tipo'], p['texto']))
                            probs.append((pr.cenas[i]['de'] / pr.fps + am['t'], 'erro' if p['tipo'] == 'pequeno' else 'aviso',
                                          f'texto {p["tipo"]}: "{p["texto"]}" ({p["tam"]} px em {p["x"]},{p["y"]})'))
    probs.sort()
    rel = {'arquivo': str(arq), 'duracao': round(total, 2), 'lufs': lufs, 'pico': pico, 'cortes': len(cortes), 'trocas_de_composicao': len(trocas),
           'movimento_interno_pct': round(100 * sum(.15 <= m < 12 for _, m, _ in q) / max(1, len(q))),
           'parado_pct': round(100 * sum(m < .15 for _, m, _ in q) / max(1, len(q))),
           'problemas': [{'t': round(t, 2), 'gravidade': g, 'o_que': x} for t, g, x in probs]}
    gravar(pr.saida / 'conferencia.json', rel)
    diga(f'{arq.name}: {_tc(total)} | {lufs:.1f} LUFS, pico {pico:.1f} dB | {len(cortes)} cortes, {len(trocas)} trocas de composicao, '
         f'{rel["movimento_interno_pct"]}% em movimento interno, {rel["parado_pct"]}% parado')
    for t, g, x in probs:
        diga(f'  {_tc(t):>8}  {g.upper():<5}  {x}')
    diga('sem problemas' if not probs else f'{sum(g == "erro" for _, g, _ in probs)} erro(s), {sum(g == "aviso" for _, g, _ in probs)} aviso(s)')
    return not any(g == 'erro' for _, g, _ in probs)


def _hms(s):
    s = int(s)
    return f'{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}' if s >= 3600 else f'{s // 60}:{s % 60:02d}'


def capitulos(cenas, fps=FPS):
    """[(segundo, nome)] a partir do campo "capitulo" das cenas do mapa, e os avisos do que o YouTube nao aceita"""
    fim = cenas[-1]['ate'] / fps
    caps = [(c['de'] / fps, c['capitulo']) for c in cenas if c.get('capitulo')]
    caps = [x for k, x in enumerate(caps) if not k or x[1] != caps[k - 1][1]]
    if not caps or caps[0][0] > 0:
        caps.insert(0, (0, 'Introdução'))
    avisos = [] if len(caps) >= 3 else ['o YouTube so mostra capitulos com pelo menos 3 (marque "capitulo" na direcao)']
    for (a, nome), b in zip(caps, [x[0] for x in caps[1:]] + [fim]):
        if b - a < 10:
            avisos.append(f'capitulo "{nome}" tem {b - a:.0f} s; o minimo do YouTube e 10 s')
    return caps, avisos


def texto_capitulos(caps):
    return ''.join(f'{_hms(t)} {n}\n' for t, n in caps)


def srt(palavras):
    """legenda para o YouTube: ate duas linhas, quebrando no fim da frase e na pausa"""
    linhas, cur = [], []
    for w in palavras:
        if cur and (len(' '.join(x['texto'] for x in cur + [w])) > 84 or w['de'] - cur[-1]['ate'] > .7 or w['ate'] - cur[0]['de'] > 6
                    or re.search(r'[.!?…]$', cur[-1]['texto'])):
            linhas.append(cur)
            cur = []
        cur.append(w)
    if cur:
        linhas.append(cur)

    def tempo(s):
        ms = round(s * 1000)
        return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
    out = []
    for k, ln in enumerate(linhas):
        t = ' '.join(x['texto'] for x in ln)
        if len(t) > 42:
            corte = min((i for i, ch in enumerate(t) if ch == ' '), key=lambda i: abs(i - len(t) / 2), default=None)
            t = t[:corte] + '\n' + t[corte + 1:] if corte else t
        out.append(f'{k + 1}\n{tempo(ln[0]["de"])} --> {tempo(ln[-1]["ate"])}\n{t}\n')
    return '\n'.join(out)


# ---------------------------------------------------------------- linha de comando
ACOES = ('render', 'previa', 'amostra', 'folha', 'conferir')


def registrar(sub):
    p = sub.add_parser('longo', help='video longo 16:9 por cenas, com cache', description='Video longo 16:9 (8 a 20 min) por cenas, com cache.')
    s = p.add_subparsers(dest='acao', required=True)

    def cmd(nome, ajuda):
        x = s.add_parser(nome, help=ajuda, description=ajuda)
        x.add_argument('projeto')
        x.add_argument('--paginas', type=int, help='navegadores em paralelo (padrao: o que cabe na memoria livre, ate 3)')
        return x
    x = cmd('render', 'renderiza o video inteiro (so o que mudou), depois da amostra ou da previa aprovada')
    x.add_argument('--limite', type=float, help='para de iniciar blocos depois de N segundos; rode de novo para continuar')
    x.add_argument('--forcar', help='ids de cenas a refazer, separados por virgula')
    x.add_argument('--sem-amostra', action='store_true', help='renderiza sem amostra aprovada (so se a pessoa pedir)')
    x.add_argument('--trocar', action='store_true', help='grava por cima de um video.mp4 que o motor nao fez')
    x = cmd('previa', 'previa rapida (640 px, 10 quadros/s), do video todo ou de um trecho')
    x.add_argument('--de', type=float, help='segundo inicial')
    x.add_argument('--ate', type=float, help='segundo final')
    x.add_argument('--largura', type=int, default=640)
    x.add_argument('--fps', type=int, default=10)
    x.add_argument('--limite', type=float)
    x = cmd('amostra', 'um trecho de 5 a 7 s de cada tipo de cena, em qualidade final')
    x = cmd('folha', 'folha de quadros com o tempo marcado')
    x.add_argument('--cada', type=float, help='segundos entre quadros')
    x = cmd('conferir', 'confere o video e aponta o tempo de cada problema')
    x.add_argument('--arquivo')
    x.add_argument('--sem-textos', action='store_true')


def executar(a):
    if a.cmd != 'longo' or a.acao not in ACOES:        # outro modulo (ex.: `longo produzir`) cuida
        return None
    pr = Projeto(a.projeto)
    if hasattr(a, 'paginas'):
        a.paginas = anim.paginas(a.paginas, NAVEGADORES)
    if a.acao == 'render':
        exigir(pr, a.sem_amostra)
        out = montar(pr, perfil_final(pr), 'final', 'video', a.paginas, limite=a.limite, forcar=tuple((a.forcar or '').split(',')), trocar=a.trocar)
        return 0 if out else 3
    if a.acao == 'previa':
        jan = None
        if a.de is not None or a.ate is not None:
            jan = [(_quadros(pr, a.de or 0), _quadros(pr, a.ate if a.ate is not None else pr.total / pr.fps))]
        out = montar(pr, (a.largura, a.fps, 0), 'trecho' if jan else f'previa-{a.largura}-{a.fps}', 'trecho' if jan else 'previa', a.paginas, jan, a.limite)
        if out and not jan:                               # um trecho serve para olhar uma correcao; so a previa inteira se aprova
            anotar(pr, 'previa')
        return 0 if out else 3
    if a.acao == 'amostra':
        jan = amostra_janelas(pr)
        for c in pr.cenas:
            for ini, fim in jan:
                if c['de'] <= ini < c['ate']:
                    diga(f'  {c["tipo"]:<16} cena {c["id"]}, {_tc(ini / pr.fps)} a {_tc(fim / pr.fps)}')
        montar(pr, perfil_final(pr), 'amostra', 'amostra', a.paginas, jan)
        anotar(pr, 'amostra')
    elif a.acao == 'folha':
        folha(pr, a.cada, a.paginas)
    elif a.acao == 'conferir':
        return 0 if conferir(pr, a.arquivo, not a.sem_textos, a.paginas) else 2
    return 0

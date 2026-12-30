"""Coordenador do video longo:  nex.py longo produzir <projeto>

Mostra a proxima etapa, retoma de onde parou, confere os arquivos de cada contrato, monta o mapa.json
a partir do direcao.json, acha a cena de uma correcao e fecha o pacote de entrega.
A direcao e decisao da IA; aqui so se confere e se monta.

Arquivos (em <projeto>/longo/, aceitos tambem na raiz do projeto):
  producao.json  estilo.json  direcao.json  midia.json  mapa.json  fala/  cenas/  midia/  saida/
"""
import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

from . import aprovacao, canal as canais, longo, util, voz
from .util import RAIZ, Erro, cor_comum, diga, duracao, escrever, falhar, gravar, guardar_editado, ler, pode_gravar, rodar, sair_com_erro, trocando

FPS = longo.FPS
ESTILOS = {'motion': 'estudio-claro', 'pessoa': 'palco-pessoa'}          # nome curto -> biblioteca em formatos/longo/
INTENCOES = ('abertura', 'promessa', 'preco', 'limite', 'comparacao', 'passo', 'lista', 'prova', 'objecao',
             'virada', 'emocao', 'explicacao', 'capitulo', 'abertura-de-capitulo', 'resumo', 'cta', 'proximo', 'pausa')
MODOS_PESSOA = ('recorte', 'cheia', 'cartao')
SECOES_ESTILO = ('tipografia', 'grade', 'profundidade', 'texturas', 'camera', 'movimento', 'ritmo', 'legendas', 'som', 'pessoa', 'estados')
QUEM = {'bruto': 'nex-pessoa', 'decisao': 'nex-roteiro-longo', 'montagem': 'nex-pessoa', 'palavras': 'nex-pessoa (gravacao) ou nex-audio (voz)',
        'estilo': 'nex-canal', 'direcao': 'nex-longo (direcao)', 'midia': 'nex-longo (material)', 'mapa': 'nex-longo: nex.py longo produzir <projeto> --mapa'}


def estilos():
    """os que da para pedir em --estilo: os nomes curtos e qualquer outra biblioteca com FORMATO.md em formatos/longo/"""
    pastas = sorted(p.parent.name for p in (RAIZ / 'formatos' / 'longo').glob('*/FORMATO.md'))
    return [*ESTILOS, *(p for p in pastas if p not in ESTILOS.values())]


class Laudo:
    """junta erros e avisos, cada um com o arquivo e quem conserta"""

    def __init__(self):
        self.erros, self.avisos = [], []

    def erro(self, arq, msg):
        self.erros.append(f'{arq}: {msg}  [conserta: {QUEM.get(Path(arq).stem, "nex-longo")}]')

    def aviso(self, arq, msg):
        self.avisos.append(f'{arq}: {msg}')

    def mostrar(self):
        for e in self.erros:
            diga('  ERRO  ' + e)
        for a in self.avisos:
            diga('  AVISO ' + a)


# ---------------------------------------------------------------- projeto

class Projeto:
    def __init__(self, nome, criar=False):
        from .projeto import achar
        try:
            self.pasta = achar(nome, criar)
        except Erro:
            falhar(f'nao achei o projeto "{nome}". Para comecar: nex.py longo produzir "{nome}" --ideia "..." ou --gravacao video.mp4')
        self.longo = self.pasta / 'longo'

    def arq(self, rel):
        """caminho do arquivo: longo/<rel>; se so existir na raiz do projeto, o da raiz"""
        a, b = self.longo / rel, self.pasta / rel
        return b if (not a.exists() and b.exists()) else a

    def rel(self, p):
        try:
            return str(Path(p).relative_to(self.pasta))
        except ValueError:
            return str(p)

    def estado(self):
        return ler(self.arq('producao.json'), {})

    def salvar(self, e):
        gravar(self.longo / 'producao.json', e)

    def canal(self, est):
        """pasta do canal deste video, ou None"""
        return canais.localizar(est['canal'], self.pasta) if est.get('canal') else None


def soma(p):
    return util.soma(p) if p and Path(p).is_file() else None


def lista_de(pr, rel, L, obrigatorios):
    """le um JSON que deve ser lista de objetos; devolve None se nao existe ou esta quebrado"""
    p = pr.arq(rel)
    if not p.exists():
        return None
    try:
        d = ler(p)
    except Erro as e:
        L.erro(rel, str(e))
        return None
    if not isinstance(d, list) or not all(isinstance(x, dict) for x in d):
        L.erro(rel, 'o arquivo deve ser uma lista de objetos')
        return None
    ruins = 0
    for i, x in enumerate(d):
        faltam = [k for k in obrigatorios if k not in x]
        if faltam:
            ruins += 1
            if ruins <= 3:
                L.erro(rel, f'item {i + 1} sem {", ".join(faltam)}')
    return None if ruins else d


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ---------------------------------------------------------------- validadores dos contratos

def v_palavras(pr, L, rel='fala/palavras.json'):
    d = lista_de(pr, rel, L, ('id', 'texto', 'de', 'ate'))
    if d is None:
        return None
    vistos, antes = set(), 0.0
    for x in d:
        if x['id'] in vistos:
            L.erro(rel, f'id repetido: {x["id"]}')
        vistos.add(x['id'])
        if not (num(x['de']) and num(x['ate'])) or x['ate'] < x['de'] or x['de'] < 0:
            L.erro(rel, f'tempo invalido em {x["id"]} (de {x["de"]} ate {x["ate"]}, em segundos)')
            return None
        if rel.endswith('palavras.json'):
            if x['de'] < antes - 0.05:
                L.erro(rel, f'{x["id"]} comeca antes da palavra anterior: os tempos sao os do video final')
                return None
            antes = x['de']
    if not d:
        L.erro(rel, 'nenhuma palavra')
        return None
    return d


def v_decisao(pr, L, bruto):
    rel = 'fala/decisao.json'
    d = lista_de(pr, rel, L, ('de_palavra', 'ate_palavra', 'motivo'))
    if d is None or bruto is None:
        return d
    pos = {w['id']: i for i, w in enumerate(bruto)}
    usados = set()
    for x in d:
        a, b = pos.get(x['de_palavra']), pos.get(x['ate_palavra'])
        if a is None or b is None:
            L.erro(rel, f'palavra que nao existe no bruto.json: {x["de_palavra"] if a is None else x["ate_palavra"]}')
        elif b < a:
            L.erro(rel, f'trecho ao contrario: {x["de_palavra"]} ate {x["ate_palavra"]}')
        else:
            if usados & set(range(a, b + 1)):
                L.aviso(rel, f'trecho usado duas vezes a partir de {x["de_palavra"]}')
            usados |= set(range(a, b + 1))
    return d


def v_montagem(pr, L):
    rel = 'fala/montagem.json'
    d = lista_de(pr, rel, L, ('id', 'arquivo', 'inicio_original', 'fim_original', 'inicio_final', 'fim_final'))
    if d is None:
        return None
    ant = 0
    for x in d:
        a, b = x['inicio_final'], x['fim_final']
        if not (isinstance(a, int) and isinstance(b, int)) or b <= a:
            L.erro(rel, f'{x["id"]}: inicio_final e fim_final sao quadros inteiros e fim > inicio')
            return None
        if a != ant:
            L.erro(rel, f'{x["id"]}: comeca no quadro {a}, o anterior termina em {ant} (sem buraco nem sobreposicao)')
        ant = b
        arq = Path(x['arquivo'])
        if not any(c.is_file() for c in (arq, pr.pasta / arq, pr.longo / arq)):
            L.aviso(rel, f'{x["id"]}: nao achei o arquivo {x["arquivo"]}')
    return d


def temas_de(estilo):
    """nomes de tema aceitos, como no motor: o nome ou a `funcao` de cada um em temas (contrato), ou em cores (bibliotecas)"""
    t = estilo.get('temas') or estilo.get('cores') or {}
    t = {k: v for k, v in t.items() if isinstance(v, dict)} if isinstance(t, dict) else {}
    return set(t) | {v['funcao'] for v in t.values() if isinstance(v.get('funcao'), str)}


def v_estilo(pr, L):
    rel = 'estilo.json'
    p = pr.arq(rel)
    if not p.exists():
        return None
    try:
        e = ler(p)
    except Erro as x:
        L.erro(rel, str(x))
        return None
    if not temas_de(e):
        L.erro(rel, 'sem "temas" (nem "cores"): as cenas nao tem de onde tirar cor')
        return None
    for nome, t in (e.get('temas') or {}).items():
        faltam = [k for k in ('texto', 'destaque') if k not in t] + ([] if ('fundo' in t or 'bg' in t) else ['fundo'])
        if faltam:
            L.erro(rel, f'tema "{nome}" sem {", ".join(faltam)}')
    faltam = [s for s in SECOES_ESTILO if s not in e]
    if faltam and soma(p) not in {soma(x) for x in longo.FORMATOS.glob('*/estilo.json')}:      # o da casa ja vale como esta
        L.aviso(rel, 'secoes do contrato ausentes: ' + ', '.join(faltam))
    return e


def v_midia(pr, L):
    rel = 'midia.json'
    d = lista_de(pr, rel, L, ('id', 'para_que', 'situacao'))
    if d is None:
        return None
    vistos = set()
    for x in d:
        i, s = x['id'], x['situacao']
        if i in vistos:
            L.erro(rel, f'id repetido: {i}')
        vistos.add(i)
        if s not in ('pronto', 'esquema', 'falta'):
            L.erro(rel, f'{i}: situacao deve ser pronto, esquema ou falta')
        elif s == 'pronto':
            for k in ('arquivo', 'origem', 'licenca'):
                if not x.get(k):
                    L.erro(rel, f'{i} marcado como pronto sem {k}')
            arq = x.get('arquivo')
            if arq:
                real = next((c for c in (pr.longo / arq, pr.pasta / arq, Path(arq)) if c.is_file()), None)
                if not real or real.stat().st_size == 0:
                    L.erro(rel, f'{i}: material sem arquivo ({arq})')
                else:
                    larg = largura_de(real)
                    if larg and larg < 1280 and 'textura' not in str(x.get('para_que')).lower():       # textura se repete: o tamanho nao importa
                        L.aviso(rel, f'{i}: so {larg} px de largura; use pequeno (cartao) ou ache um maior')
        elif s == 'falta' and not x.get('alternativa'):
            L.aviso(rel, f'{i}: falta e nao tem alternativa (diga o que entra se o usuario nao mandar)')
    return d


def largura_de(arq):
    ext = arq.suffix.lower()
    try:
        if ext in ('.jpg', '.jpeg', '.png', '.webp'):
            from PIL import Image
            with Image.open(arq) as im:
                return im.width
        if ext in ('.mp4', '.mov', '.webm', '.mkv') and shutil.which('ffprobe'):
            r = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width', '-of', 'csv=p=0', arq])
            return int(r.stdout.decode().strip().split(',')[0])
    except Exception:
        return None
    return None


# como as bibliotecas registram: TIPOS.x =, TIPOS['x'] =, CENAS['x'] =, e os ajudantes tipo('x', ...) e protagonista('x', ...)
REG = re.compile(r"""\b(?:TIPOS|CENAS)\s*(?:\[\s*['"]([\w-]+)['"]\s*\]|\.(\w+))\s*=(?!=)|(?<![\w.])(?:NEXL\.)?(?:tipo|protagonista)\(\s*['"]([\w-]+)['"]""")


def tipos_da_biblioteca(estilo_nome):
    pasta = RAIZ / 'formatos' / 'longo' / ESTILOS.get(estilo_nome, estilo_nome or '')
    nomes = set()
    if pasta.is_dir():
        for js in pasta.rglob('*.js'):
            if 'vendor' in js.parts:
                continue
            codigo = re.sub(r'/\*.*?\*/|^\s*//[^\n]*', '', js.read_text(encoding='utf-8', errors='replace'), flags=re.S | re.M)
            for m in REG.finditer(codigo):
                nomes.add(m.group(1) or m.group(2) or m.group(3))
    return nomes


def cenas_do_projeto(pr):
    return {p.stem for d in (pr.longo / 'cenas', pr.pasta / 'cenas') if d.is_dir() for p in d.glob('*.js')}


def agrupar(linhas):
    """linhas seguidas com o mesmo "cena" viram uma cena"""
    grupos = []
    for i, l in enumerate(linhas):
        cid = l.get('cena') or f'c{i + 1:03d}'
        if grupos and grupos[-1][0] == cid:
            grupos[-1][1].append(l)
        else:
            grupos.append((cid, [l]))
    return grupos


def primeiro(ls, chave, padrao=None):
    return next((l[chave] for l in ls if l.get(chave) not in (None, '', [])), padrao)


def v_direcao(pr, L, palavras=None, midia=None, estilo=None, estilo_nome=None):
    rel = 'direcao.json'
    d = lista_de(pr, rel, L, ('palavras', 'fala', 'intencao', 'imagem'))
    if d is None:
        return None
    pos = {w['id']: i for i, w in enumerate(palavras or [])}
    temas = temas_de(estilo or {})
    mids = {m['id'] for m in (midia or [])}
    usadas, ultimo = set(), -1
    for n, l in enumerate(d, 1):
        onde = f'linha {n} ("{str(l["fala"])[:40]}")'
        ws = l['palavras']
        if not isinstance(ws, list):
            L.erro(rel, f'{onde}: palavras deve ser lista de ids')
            return None
        if not ws and l['intencao'] != 'pausa':
            L.erro(rel, f'{onde}: sem palavras (so linha de intencao "pausa" pode)')
        for w in ws:
            if palavras is None:
                break
            if w not in pos:
                L.erro(rel, f'{onde}: palavra {w} nao existe no palavras.json')
                continue
            if w in usadas:
                L.erro(rel, f'{onde}: palavra {w} aparece em duas linhas')
            if pos[w] < ultimo:
                L.erro(rel, f'{onde}: fora da ordem da fala')
            usadas.add(w)
            ultimo = pos[w]
        if not str(l['imagem']).strip():
            L.aviso(rel, f'fala sem imagem na {onde}')
        if l['intencao'] not in INTENCOES:
            L.aviso(rel, f'{onde}: intencao "{l["intencao"]}" fora da lista ({", ".join(INTENCOES)})')
        if temas and l.get('tema') and l['tema'] not in temas:
            L.erro(rel, f'{onde}: tema "{l["tema"]}" nao existe no estilo ({", ".join(sorted(temas))})')
        p = l.get('pessoa')
        if p:
            modo = p.split(':')[0] if isinstance(p, str) else p.get('modo')
            if modo not in MODOS_PESSOA:
                L.erro(rel, f'{onde}: pessoa.modo deve ser {", ".join(MODOS_PESSOA)}')
            if estilo_nome == 'motion':
                L.aviso(rel, f'{onde}: estilo motion puro com pessoa')
        for m in l.get('material') or []:
            if midia is None:
                L.erro(rel, f'{onde}: cita material {m} mas nao ha midia.json')
            elif m not in mids:
                L.erro(rel, f'{onde}: material {m} nao esta no midia.json')
        e = l.get('energia')
        if e is not None and e not in (1, 2, 3, 4):
            L.erro(rel, f'{onde}: energia vai de 1 a 4')
    if palavras:
        soltas = [w for w in palavras if w['id'] not in usadas]
        if soltas:
            trecho = ' '.join(w['texto'] for w in soltas[:8])
            L.aviso(rel, f'fala sem imagem: {len(soltas)} palavras fora da direcao, a partir de {mmss(soltas[0]["de"])} ("{trecho}")')

    grupos = agrupar(d)
    ids = [g for g, _ in grupos]
    for g in sorted({g for g in ids if ids.count(g) > 1}):
        L.erro(rel, f'cena "{g}" aparece em pontos separados; linhas da mesma cena ficam juntas')
    lib = tipos_da_biblioteca(estilo_nome) if estilo_nome else set()
    feitas = cenas_do_projeto(pr)
    if not lib:
        L.aviso(rel, 'a biblioteca do estilo ainda nao registra tipos; nao conferi os nomes de tipo')
    ant, clima = None, []
    for k, (cid, ls) in enumerate(grupos):
        tipo = primeiro(ls, 'tipo', '')
        if not tipo:
            L.erro(rel, f'cena {cid}: a primeira linha precisa de "tipo"')
        if not primeiro(ls, 'tema'):
            L.erro(rel, f'cena {cid}: a primeira linha precisa de "tema"')
        if lib and tipo and tipo not in lib and cid not in feitas:
            if any(l.get('sob_medida') for l in ls):
                L.aviso(rel, f'cena {cid}: sob medida, falta escrever longo/cenas/{cid}.js')
            else:
                L.erro(rel, f'cena {cid}: tipo "{tipo}" nao existe na biblioteca. Use um destes: {", ".join(sorted(lib))}; '
                            f'ou marque "sob_medida": true e escreva longo/cenas/{cid}.js')
        fica_antes = set(ant or [])
        objetos = {o for l in ls for o in (l.get('objetos') or []) + (l.get('fica') or []) + (l.get('sai') or [])}
        sumiu = fica_antes - objetos
        if sumiu:
            L.aviso(rel, f'cena {cid}: objeto que some: {", ".join(sorted(sumiu))} vinha em "fica" e nao esta em objetos')
        ws = [pos[w] for l in ls for w in l['palavras'] if w in pos]
        if ws:
            seg = palavras[max(ws)]['ate'] - palavras[min(ws)]['de']
            so_pessoa = any(l.get('pessoa') for l in ls) and not any(l.get('objetos') for l in ls)      # opiniao e confissao: ela, sem nada por cima
            if seg > 8 and not so_pessoa and not any(str(l.get('acao') or '').strip() for l in ls):
                L.aviso(rel, f'cena {cid}: {seg:.0f} s sem "acao"; diga o que muda dentro dela')
            if seg < 1.0:
                L.aviso(rel, f'cena {cid}: {seg:.1f} s e curta demais para ler; junte com a vizinha')
            if primeiro(ls, 'energia') == 4:
                clima.append((cid, palavras[min(ws)]['de']))
        ant = [o for l in ls for o in (l.get('fica') or [])]
    soltas = sum(len(ls) == 1 for _, ls in grupos)
    if len(grupos) >= 6 and soltas > len(grupos) * .7 and not any(l.get('objetos') or l.get('fica') for l in d):
        L.aviso(rel, f'{soltas} de {len(grupos)} cenas tem uma fala so e nada passa de uma para a outra: isso vira slide. Junte na mesma "cena" '
                     'as falas que dividem uma acao, e diga em "objetos" o que continua')
    if len(clima) > 1:
        L.aviso(rel, f'{len(clima)} cenas com energia 4 ({", ".join(c for c, _ in clima)}): o climax e um so')
    if clima and palavras and clima[0][1] < palavras[-1]['ate'] * 0.5:
        L.aviso(rel, f'climax em {mmss(clima[0][1])}, antes da metade: guarde para depois')
    return d


def v_mapa(pr, L, estilo_nome=None):
    rel = 'mapa.json'
    p = pr.arq(rel)
    if not p.exists():
        return None
    try:
        m = ler(p)
    except Erro as e:
        L.erro(rel, str(e))
        return None
    cenas = m.get('cenas') if isinstance(m, dict) else None
    if not cenas:
        L.erro(rel, 'sem a lista "cenas"')
        return None
    if (m.get('fps'), m.get('largura'), m.get('altura')) != (FPS, 1920, 1080):
        L.erro(rel, 'o mapa deve ter fps 30, largura 1920 e altura 1080')
    lib = tipos_da_biblioteca(estilo_nome) if estilo_nome else set()
    feitas = cenas_do_projeto(pr)
    ant, vistos = 0, set()
    for c in cenas:
        cid = c.get('id', '?')
        if cid in vistos:
            L.erro(rel, f'id de cena repetido: {cid}')
        vistos.add(cid)
        de, ate = c.get('de'), c.get('ate')
        if not (isinstance(de, int) and isinstance(ate, int)) or ate <= de:
            L.erro(rel, f'cena {cid}: de e ate sao quadros inteiros e ate > de')
            return None
        if de != ant:
            L.erro(rel, f'cena {cid}: comeca no quadro {de}, deveria ser {ant} (sem buraco nem sobreposicao)')
        ant = ate
        if lib and c.get('tipo') not in lib and cid not in feitas:
            L.aviso(rel, f'cena {cid}: tipo "{c.get("tipo")}" nao existe e longo/cenas/{cid}.js ainda nao foi escrito')
        if c.get('fica') and not c.get('transicao'):
            L.erro(rel, f'cena {cid}: tem "fica" e nao tem "transicao"')
    return m


# ---------------------------------------------------------------- mapa

def midia_da_pessoa(pr):
    d = pr.longo / 'midia'
    achados = sorted(x.parent.name for x in d.glob('*/pessoa.json')) if d.is_dir() else []
    return achados[0] if achados else 'pessoa'


def bloco_pessoa(pr, p):
    if not p:
        return None
    if isinstance(p, str):
        modo, _, lugar = p.partition(':')
        p = {'modo': modo, 'lugar': lugar or None}
    return {'midia': p.get('midia') or midia_da_pessoa(pr), 'modo': p.get('modo'),
            'lugar': p.get('lugar') or ('centro' if p.get('modo') == 'cheia' else 'direita'),
            'escala': p.get('escala', 1.0), 'entra': p.get('entra'), 'sai': p.get('sai')}


def o_que_atravessa(antes, depois):
    """objetos citados nas duas cenas vizinhas, na ordem da primeira"""
    de = [o for l in antes for o in (l.get('objetos') or []) if o not in (antes[-1].get('sai') or [])]
    ate = {o for l in depois for o in (l.get('objetos') or [])}
    return [o for o in dict.fromkeys(de) if o in ate]


def montar_mapa(pr, direcao, palavras, midia=None, montagem=None, estilo=None):
    """(mapa, sugestoes de continuidade)"""
    tempo = {w['id']: w for w in palavras}
    grupos = agrupar(direcao)
    falas = []
    for _, ls in grupos:
        ws = [tempo[w] for l in ls for w in l['palavras'] if w in tempo]
        falas.append((min(w['de'] for w in ws), max(w['ate'] for w in ws)) if ws else None)
    inicios = []
    for k, f in enumerate(falas):
        if k == 0:
            q = 0
        elif f:
            q = max(round((f[0] - 0.1) * FPS), inicios[-1] + 1)
        else:  # pausa: comeca quando a fala anterior acaba
            fim = falas[k - 1][1] if falas[k - 1] else inicios[-1] / FPS
            q = max(round((fim + 0.1) * FPS), inicios[-1] + 1)
            prox = falas[k + 1] if k + 1 < len(falas) else None
            if prox and prox[0] - fim < 0.6:
                falhar(f'direcao.json: a cena {grupos[k][0]} e uma pausa, mas a fala so para {prox[0] - fim:.1f} s ali. '
                       'Tire a linha de pausa ou peca a pausa na montagem da fala.')
        inicios.append(q)
    ult = next((f for f in reversed(falas) if f), (0, 0))
    fim = max(round((ult[1] + 1.0) * FPS), inicios[-1] + FPS)
    if falas[-1] is None:
        fim = max(fim, inicios[-1] + round(float(primeiro(grupos[-1][1], 'segundos', 5)) * FPS))
    if montagem:
        fim = max(fim, max(x['fim_final'] for x in montagem))
    mids = {m['id']: m for m in midia or []}
    cenas, sugestoes = [], []
    for k, (cid, ls) in enumerate(grupos):
        prox = grupos[k + 1] if k + 1 < len(grupos) else None
        dados = {}
        for l in ls:
            dados.update(l.get('dados') or {})
        dados['composicao'] = primeiro(ls, 'composicao')
        dados['linhas'] = [{x: l.get(x) for x in ('fala', 'intencao', 'imagem', 'acao')} for l in ls]
        usados = list(dict.fromkeys(m for l in ls for m in l.get('material') or []))
        if usados:
            dados['material'] = [{'id': m, 'arquivo': mids.get(m, {}).get('arquivo'), 'situacao': mids.get(m, {}).get('situacao')} for m in usados]
        objetos = list(dict.fromkeys(o for l in ls for o in l.get('objetos') or []))
        if objetos:                                       # e com este id que a biblioteca declara o objeto principal da cena
            dados.setdefault('objeto', objetos[0])
        fica = list(dict.fromkeys(ls[-1].get('fica') or [])) if prox else []
        achados = o_que_atravessa(ls, prox[1]) if prox and ls[-1].get('fica') is None else []
        cena = {'id': cid, 'tipo': primeiro(ls, 'tipo'), 'de': inicios[k], 'ate': inicios[k + 1] if k + 1 < len(grupos) else fim,
                'fundo': primeiro(ls, 'tema'), 'tema': primeiro(ls, 'tema'), 'pessoa': bloco_pessoa(pr, primeiro(ls, 'pessoa')),
                'dados': dados, 'fica': fica or achados, 'sai': list(dict.fromkeys(o for l in ls for o in l.get('sai') or []))}
        if primeiro(ls, 'capitulo'):
            cena['capitulo'] = primeiro(ls, 'capitulo')
        if achados:
            cena['fica_auto'] = True
            sugestoes.append(f'{cid} e {prox[0]}: {", ".join(achados)} esta nas duas; pus em "fica" com a transicao "transforma"')
        elif prox and not fica and ls[-1].get('fica') is None and not primeiro(ls, 'transicao') \
                and 'so-pessoa' not in (primeiro(ls, 'tipo'), primeiro(prox[1], 'tipo')):              # nela o corte seco e a regra
            sugestoes.append(f'{cid} e {prox[0]}: nada continua. {cid} termina em "{ls[-1]["imagem"]}" e {prox[0]} comeca em "{prox[1][0]["imagem"]}": '
                             'o que de uma pode virar, empurrar ou revelar a outra? De o mesmo id em "objetos" as duas, ou escreva "fica": [] se o corte e a ideia')
        tr = primeiro(ls, 'transicao') or ({'tipo': 'transforma', 'quadros': 12} if cena['fica'] else None)
        if tr and prox:
            cena['transicao'] = tr
        cenas.append(cena)
    mapa = {'fps': FPS, 'largura': 1920, 'altura': 1080, 'cenas': cenas}
    biblioteca = ESTILOS.get(estilo, estilo)
    if biblioteca and (longo.FORMATOS / biblioteca).is_dir():
        mapa['formato'] = biblioteca
    if not montagem and pr.arq('fala/voz.wav').is_file():
        mapa['voz'] = 'fala/voz.wav'
    return mapa, sugestoes


# ---------------------------------------------------------------- etapas

def mmss(s):
    s = int(s)
    return f'{s // 60}:{s % 60:02d}'


def achar_video(pr, nome):
    """o video que o motor grava em longo/saida/: amostra, previa ou video"""
    p = pr.longo / 'saida' / f'{nome}.mp4'
    return p if p.is_file() else None


def novo_que(a, b):
    return bool(a) and (b is None or not Path(b).exists() or Path(a).stat().st_mtime >= Path(b).stat().st_mtime)


def conferir_tudo(pr, L, est):
    """confere o que existir e devolve o conteudo"""
    nome = est.get('estilo')
    d = {'bruto': v_palavras(pr, L, 'fala/bruto.json')}
    d['decisao'] = v_decisao(pr, L, d['bruto'])
    d['montagem'] = v_montagem(pr, L)
    d['palavras'] = v_palavras(pr, L)
    d['estilo'] = v_estilo(pr, L)
    d['midia'] = v_midia(pr, L)
    d['direcao'] = v_direcao(pr, L, d['palavras'], d['midia'], d['estilo'], nome)
    d['mapa'] = v_mapa(pr, L, nome)
    return d


def origem_mapa(pr):
    return [soma(pr.arq(x)) for x in ('direcao.json', 'fala/palavras.json', 'midia.json')]


def etapas(pr, est, d, L):
    """lista de (id, titulo, quem, feito, o_que_falta)"""
    grav = est.get('comeco', '').startswith('gravacao')
    guiada = est.get('modo') != 'automatica'
    proj = pr.pasta
    apr = est.get('aprovacoes', {})
    roteiro = aprovacao.arquivo_do_roteiro(pr.pasta, est)
    ruim = lambda arq: any(e.startswith(arq) for e in L.erros)
    out = []

    def e(i, titulo, quem, feito, falta):
        out.append((i, titulo, quem, bool(feito), '' if feito else falta))

    e('inicio', 'material de partida', 'nex-longo', est.get('comeco'),
      f'nex.py longo produzir {proj} --gravacao video.mp4 [--tela tela.mp4] | --ideia "..." [--referencia link] [--canal nome]')
    e('canal', 'estilo do canal', 'nex-canal', d['estilo'] and not ruim('estilo.json'),
      f'gravar {pr.longo / "estilo.json"} (do canal {est.get("canal") or "novo"}: skill nex-canal)')
    if grav:
        e('transcricao', 'exame e transcricao da gravacao', 'nex-pessoa', d['bruto'] and not ruim('fala/bruto.json'),
          'gerar fala/bruto.json (skill nex-pessoa)')
    e('cena', 'a cena: o que muda do comeco ao fim, e onde isso vive', 'nex-longo', (proj / 'CENA.md').is_file(),
      f'escrever {proj / "CENA.md"} antes do roteiro (nex-direcao/references/cena.md)')
    e('roteiro', 'o que entra e em que ordem' if grav else 'roteiro', 'nex-roteiro-longo',
      roteiro.exists() and not ruim('fala/decisao.json'),
      'gravar fala/decisao.json' if grav else 'gravar roteiro-longo.md e passar no conferir.py')
    if guiada:
        e('aprova-roteiro', 'usuario aprova o roteiro', 'usuario', apr.get('roteiro') and apr.get('roteiro') == soma(roteiro),
          'mostrar o roteiro; depois do sim: --aprovar roteiro' + (' (o roteiro mudou desde o sim)' if apr.get('roteiro') else ''))
    if grav:
        e('fala', 'corte e montagem da fala', 'nex-pessoa', d['montagem'] and d['palavras'] and not ruim('fala/montagem.json') and not ruim('fala/palavras.json'),
          'executar o corte: fala/montagem.json e fala/palavras.json')
    else:
        e('fala', 'voz e tempos por palavra', 'nex-audio', d['palavras'] and not ruim('fala/palavras.json'),
          f'gerar ou importar a voz e rodar  nex.py sincronizar {proj}  (os mesmos comandos do video curto; ele escreve longo/fala/)')
    e('direcao', 'direcao: cada fala vira imagem', 'nex-longo', d['direcao'] and not ruim('direcao.json'),
      'escrever direcao.json (references/direcao.md)' if not d['direcao'] else 'consertar os erros do direcao.json')
    pend = [m for m in d['midia'] or [] if m.get('situacao') == 'falta']
    e('material', 'material real', 'nex-longo', d['midia'] is not None and not pend and not ruim('midia.json'),
      'escrever midia.json (references/material.md)' if d['midia'] is None else
      f'{len(pend)} item(ns) faltando: pedir tudo numa lista so (--pedidos)' if pend else 'consertar os erros do midia.json')
    mapa_ok = d['mapa'] and not ruim('mapa.json') and est.get('mapa_origem') == origem_mapa(pr)
    e('mapa', 'mapa das cenas', 'programa', mapa_ok, f'nex.py longo produzir {proj} --mapa')
    feitas = cenas_do_projeto(pr)
    lib = tipos_da_biblioteca(est.get('estilo'))
    faltam = [c['id'] for c in (d['mapa'] or {}).get('cenas', []) if lib and c.get('tipo') not in lib and c['id'] not in feitas]
    e('cenas', 'cenas sob medida e telas', 'nex-longo e nex-telas', mapa_ok and not faltam,
      'escrever longo/cenas/<id>.js para: ' + ', '.join(faltam) if faltam else 'depois do mapa')
    mapa = pr.arq('mapa.json')
    motivo = longo.aprovacao(longo.Projeto(pr.pasta))[1] if mapa_ok and apr.get(aprovacao.exigida(est)) else ''
    if guiada:
        e('amostra', 'amostra unica aprovada', 'usuario', mapa_ok and motivo is None,
          f'nex.py longo amostra {proj}; mostrar e, depois do sim: --aprovar amostra' + (f' ({motivo})' if motivo else ''))
    else:
        e('previa', 'previa comentada do video inteiro', 'usuario', mapa_ok and motivo is None,
          f'nex.py longo previa {proj}; mostrar com os comentarios (--roteiro-da-previa) e, depois do sim: --aprovar previa' + (f' ({motivo})' if motivo else ''))
    vid = achar_video(pr, 'video')
    pronto = vid and novo_que(vid, mapa)
    mudas = voz.sem_voz(proj, ler(proj / 'roteiro.json', padrao={}))
    e('render', 'video final', 'motor', pronto and not mudas,
      (f'falta a voz de {", ".join(mudas)}: gerar, sincronizar e completar a direcao e o mapa; depois  ' if mudas else '') +
      f'nex.py longo render {proj}  (saida em longo/saida/video.mp4)')
    e('conferencia', 'conferencia do video', 'nex-longo', pronto and est.get('conferido') == soma(vid),
      f'nex.py longo conferir {proj}; olhar a folha; depois: --feito conferencia')
    e('entrega', 'pacote de entrega', 'nex-longo', pronto and est.get('entregue') == soma(vid), f'nex.py longo produzir {proj} --entregar')
    return out


def duracao_honesta(d):
    if not d.get('palavras'):
        return
    s = d['palavras'][-1]['ate']
    diga(f'  A fala rende {mmss(s)}.' + ('' if s >= 480 else
         ' Menos que 8 min: o video fica deste tamanho, sem encher. Diga ao usuario o que valeria gravar a mais '
         '(as frases "gravar" do roteiro) e deixe ele decidir.'))


def mostrar_estado(pr, como_json=False):
    est, L = pr.estado(), Laudo()
    d = conferir_tudo(pr, L, est)
    et = etapas(pr, est, d, L)
    prox = next((x for x in et if not x[3]), None)
    if como_json:
        diga(json.dumps({'proxima': prox and prox[0], 'falta': prox and prox[4], 'erros': L.erros, 'avisos': L.avisos,
                         'etapas': [{'id': x[0], 'feito': x[3]} for x in et]}, ensure_ascii=False, indent=1))
        return 0
    diga(f'Video longo: {pr.pasta.name}  |  comeco: {est.get("comeco", "?")}  |  estilo: {est.get("estilo", "?")}  |  '
         f'canal: {est.get("canal") or "-"}  |  forma: {est.get("modo", "guiada")}\n')
    for i, titulo, quem, ok, _ in et:
        diga(f'  [{"ok" if ok else "  "}] {i:<14} {titulo}  ({quem})' + ('   <- proxima' if prox and prox[0] == i else ''))
    duracao_honesta(d)
    if L.erros or L.avisos:
        diga('')
        L.mostrar()
    abertas = [c for c in est.get('correcoes', []) if not c.get('resolvida')]
    for c in abertas:
        diga(f'  CORRECAO ABERTA {c["n"]}: {mmss(c["t"])} cena {c["cena"]}: {c["nota"]}')
    diga('\nPROXIMA: ' + (f'{prox[1]} ({prox[2]})\n  {prox[4]}' if prox else 'nada. Video entregue.'))
    return 0


# ---------------------------------------------------------------- acoes

def iniciar(pr, a, est):
    novo = not est
    if a.gravacao:
        if not Path(a.gravacao).is_file():
            falhar(f'nao achei a gravacao {a.gravacao}')
        est['comeco'] = 'gravacao_tela' if a.tela else 'gravacao'
        est['gravacao'] = str(Path(a.gravacao).resolve())
    if a.tela:
        if not Path(a.tela).is_file():
            falhar(f'nao achei a gravacao de tela {a.tela}')
        est['tela'] = str(Path(a.tela).resolve())
        if est.get('comeco') == 'gravacao':
            est['comeco'] = 'gravacao_tela'
    if a.ideia:
        est['ideia'] = a.ideia
        est.setdefault('comeco', 'ideia')
    if a.referencia:
        est['referencia'] = a.referencia
        if est.get('comeco') in (None, 'ideia'):
            est['comeco'] = 'referencia'
    if not est.get('comeco'):
        falhar('diga de onde o video parte: --gravacao arquivo, --ideia "..." ou --referencia link')
    if a.canal:
        est['canal'] = a.canal
    if a.estilo:
        est['estilo'] = a.estilo
    est.setdefault('estilo', 'pessoa' if est['comeco'].startswith('gravacao') else 'motion')
    canal = pr.canal(est)
    if a.modo:
        est['modo'] = a.modo
    elif novo or a.canal:
        est['modo'] = 'automatica' if canal and canais.aprovado(canal) else 'guiada'
    for sub in ('fala', 'midia', 'cenas', 'saida'):
        (pr.longo / sub).mkdir(parents=True, exist_ok=True)
    if not (pr.longo / '.gitignore').exists():
        escrever(pr.longo / '.gitignore', 'cache/\nsaida/\n')
    # estilo: o do canal ou, sem canal, o da biblioteca. O que a pessoa ja mexeu nao e trocado
    dela = pr.longo / 'estilo.json'
    if not dela.exists() or soma(dela) == est.get('estilo_base'):
        base = longo.FORMATOS / ESTILOS.get(est['estilo'], est['estilo']) / 'estilo.json'
        if canal and (canal / 'estilo.json').is_file():
            canais.levar(canal, pr.longo)
        elif base.is_file():
            shutil.copy(base, dela)
        est['estilo_base'] = soma(dela)
    if est.get('canal') and not canal:
        diga(f'AVISO: o canal "{est["canal"]}" ainda nao existe. Crie com a skill nex-canal e rode de novo com --canal; ate la vale o estilo da biblioteca.')
    pr.salvar(est)


def trazer_voz(pasta):
    """a voz do video longo e feita pelos comandos do curto (custo, voz, audio, sincronizar) na mesma pasta. Aqui ela vira
    fala/voz.wav e fala/palavras.json, com o id do bloco no id da palavra: mexer num bloco nao muda o id das palavras dos outros"""
    pasta = Path(pasta)
    if not (pasta / 'longo' / 'producao.json').is_file():
        return
    rot, tp, wav = ler(pasta / 'roteiro.json'), ler(pasta / 'tempos.json'), pasta / 'audio' / 'voz.wav'
    fala = pasta / 'longo' / 'fala'
    lista = [{'id': f'{str(b.get("id") or f"b{n:02d}").lower()}-{k:03d}', 'texto': w['p'], 'de': w['i'], 'ate': w['f']}
             for n, (b, t) in enumerate(zip(rot['blocos'], tp['blocos']), 1) for k, w in enumerate(t['palavras'], 1)]
    novos = {'palavras.json': lambda t: gravar(t, lista)}
    if tp.get('voz_sha'):
        novos['voz.wav'] = lambda t: shutil.copyfile(wav, t)
    for nome, faz in novos.items():                                   # o que a pessoa corrigiu a mao fica guardado ao lado
        guardar_editado(pasta, fala / nome)
        with trocando(pasta, fala / nome) as tmp:
            faz(tmp)
    diga(f'voz e tempos por palavra em {fala}')


def fazer_mapa(pr, est, forcar=False):
    L = Laudo()
    d = conferir_tudo(pr, L, est)
    ruins = [e for e in L.erros if not e.startswith('mapa.json')]
    if d['direcao'] is None or d['palavras'] is None or ruins:
        L.mostrar()
        falhar('nao montei o mapa: ' + ('faltam direcao.json ou fala/palavras.json' if not ruins else 'conserte os erros acima'))
    atual = pr.arq('mapa.json')
    if atual.exists() and est.get('mapa_soma') and soma(atual) != est['mapa_soma'] and not forcar:
        falhar('o mapa.json foi alterado a mao desde a ultima montagem. Passe a mudanca para o direcao.json '
               '(e a fonte) ou rode com --forcar para substituir.')
    m, sugestoes = montar_mapa(pr, d['direcao'], d['palavras'], d['midia'], d['montagem'], est.get('estilo'))
    destino = gravar(pr.longo / 'mapa.json', m)
    est['mapa_soma'], est['mapa_origem'] = soma(destino), origem_mapa(pr)
    pr.salvar(est)
    for x in L.avisos:
        diga('  AVISO ' + x)
    diga(f'mapa.json: {len(m["cenas"])} cenas, {mmss(m["cenas"][-1]["ate"] / FPS)}')
    if sugestoes:
        diga('\nContinuidade entre as cenas:')
        for x in sugestoes:
            diga('  ' + x)


def aprovar(pr, est, etapa):
    precisa_de = aprovacao.exigida(est)
    if etapa not in ('roteiro', precisa_de):
        falhar(f'neste video quem libera o render e a {precisa_de}. Gere com  nex.py longo {precisa_de} {pr.pasta}  , mostre e, com o sim:  '
               f'nex.py longo produzir {pr.pasta} --aprovar {precisa_de}')
    if etapa == 'roteiro':
        arq = aprovacao.arquivo_do_roteiro(pr.pasta, est)
    else:
        arq = achar_video(pr, etapa)
    if not arq or not Path(arq).is_file():
        falhar(f'nada para aprovar: nao achei o arquivo de "{etapa}"')
    antes = dict(est.setdefault('aprovacoes', {}))
    if etapa == 'roteiro':
        est['aprovacoes'] = {**antes, etapa: soma(arq), 'falas': aprovacao.falas(pr.pasta)}
    else:
        est['aprovacoes'] = {**{k: v for k, v in antes.items() if k in ('roteiro', 'falas')}, etapa: soma(arq)}
    pr.salvar(est)
    if etapa != 'roteiro':
        motivo = longo.aprovacao(longo.Projeto(pr.pasta))[1]
        if motivo:
            est['aprovacoes'] = antes
            pr.salvar(est)
            falhar(f'nao da para aprovar: {motivo}. Gere de novo com  nex.py longo {etapa} {pr.pasta}  , mostre e aprove essa.')
    diga(f'aprovado: {etapa} ({pr.rel(arq)})')


def tempo(txt):
    try:
        partes = [float(x) for x in str(txt).replace(',', '.').split(':')]
    except ValueError:
        falhar(f'tempo "{txt}" nao entendido. Use 3:05 ou 185')
    s = 0
    for p in partes:
        s = s * 60 + p
    return s


def cena_no_tempo(pr, est, quando, nota=None, vale=None):
    m = ler(pr.arq('mapa.json'), None)
    if not m:
        falhar('ainda nao ha mapa.json')
    s = tempo(quando)
    q = int(s * FPS)
    cenas = m['cenas']
    k = next((i for i, c in enumerate(cenas) if c['de'] <= q < c['ate']), None)
    if k is None:
        falhar(f'{mmss(s)} esta fora do video (dura {mmss(cenas[-1]["ate"] / FPS)})')
    c = cenas[k]
    diga(f'{mmss(s)} = cena {c["id"]} ({c["tipo"]}, {mmss(c["de"] / FPS)} a {mmss(c["ate"] / FPS)}), tema {c.get("tema")}')
    for l in c.get('dados', {}).get('linhas', []):
        diga(f'  fala:   {l.get("fala")}\n  imagem: {l.get("imagem")}\n  acao:   {l.get("acao")}')
    viz = [cenas[i]['id'] for i in (k - 1, k + 1) if 0 <= i < len(cenas) and (cenas[min(i, k)].get('fica'))]
    diga('Mude so as linhas com "cena": "%s" no direcao.json (ou longo/cenas/%s.js), rode --mapa e a previa do trecho.' % (c['id'], c['id']))
    if viz:
        diga('Ha objeto que atravessa a emenda com: ' + ', '.join(viz) + ' (o motor refaz so a emenda).')
    if nota:
        lst = est.setdefault('correcoes', [])
        lst.append({'n': len(lst) + 1, 't': s, 'cena': c['id'], 'nota': nota, 'vale': vale or 'video', 'resolvida': False,
                    'em': time.strftime('%Y-%m-%d')})
        pr.salvar(est)
        diga(f'correcao {len(lst)} anotada.')
        canal = pr.canal(est)
        if vale == 'canal' and canal:
            diga(f'Vale para o canal: grave a regra em {canal / "regras.md"} (skill nex-canal).')
        elif not vale and est.get('canal'):
            diga('Se for gosto e nao erro deste video, pergunte se vale para o canal e rode de novo com --vale canal.')


def pedidos(pr):
    m = ler(pr.arq('midia.json'), [])
    f = [x for x in m if x.get('situacao') == 'falta']
    if not f:
        diga('Nada a pedir: todo o material esta resolvido.')
        return
    diga('Preciso de voce, tudo de uma vez:')
    for i, x in enumerate(f, 1):
        diga(f'  {i}. {x.get("para_que")}' + (f'  (se nao tiver: {x["alternativa"]})' if x.get('alternativa') else ''))


def comentar_previa(pr):
    m = ler(pr.arq('mapa.json'), None)
    if not m:
        falhar('ainda nao ha mapa.json')
    d = ler(pr.arq('direcao.json'), [])
    caps = {cid: primeiro(ls, 'capitulo') for cid, ls in agrupar(d)}
    for c in m['cenas']:
        if caps.get(c['id']):
            diga(f'\n{caps[c["id"]]}')
        imgs = ' / '.join(str(l.get('imagem')) for l in c.get('dados', {}).get('linhas', []))
        diga(f'  {mmss(c["de"] / FPS):>5}  {imgs}')


# ---------------------------------------------------------------- entrega

def cortes_de(mapa, direcao, caps):
    """trechos marcados com "corte" na direcao; sem marca, os capitulos de 20 a 60 s"""
    pos = {c['id']: (c['de'] / FPS, c['ate'] / FPS) for c in mapa['cenas']}
    marcas = {}
    for cid, ls in agrupar(direcao):
        nome = primeiro(ls, 'corte')
        if nome and cid in pos:
            a, b = marcas.get(nome, pos[cid])
            marcas[nome] = (min(a, pos[cid][0]), max(b, pos[cid][1]))
    if not marcas:
        fim = mapa['cenas'][-1]['ate'] / FPS
        for i, (t, nome) in enumerate(caps):
            b = caps[i + 1][0] if i + 1 < len(caps) else fim
            if 20 <= b - t <= 60:
                marcas[nome] = (t, b)
    return [{'nome': n, 'de': round(a, 2), 'ate': round(b, 2)} for n, (a, b) in marcas.items()]


MODELO = """# Publicacao

## Titulo
PREENCHER (ate 70 caracteres, a promessa do video)

## Descricao
PREENCHER (2 ou 3 frases; capitulos e creditos entram sozinhos abaixo)

## Miniaturas
1. PREENCHER (imagem, ate 4 palavras, emocao)
2. PREENCHER
3. PREENCHER
"""


def entregar(pr, est, arquivo_video=None, sem_cortes=False, trocar=False):
    vid = Path(arquivo_video) if arquivo_video else achar_video(pr, 'video')
    if not vid or not vid.is_file():
        falhar('nao achei o video final em longo/saida/ (ou passe --video arquivo.mp4)')
    L = Laudo()
    d = conferir_tudo(pr, L, est)
    if not (d['mapa'] and d['direcao'] and d['palavras']):
        L.mostrar()
        falhar('para entregar preciso de mapa.json, direcao.json e fala/palavras.json sem erro')
    ent = pr.pasta / 'entrega'
    ent.mkdir(exist_ok=True)
    pub = ent / 'publicacao.md'
    if not pub.exists():
        pub.write_text(MODELO, encoding='utf-8')
    if 'PREENCHER' in pub.read_text(encoding='utf-8'):
        falhar(f'preencha titulo, descricao e as 3 miniaturas em {pub} e rode --entregar de novo')
    caps, avisos = longo.capitulos(d['mapa']['cenas'], FPS)
    texto_caps = longo.texto_capitulos(caps)

    def por(nome, faz):                                   # arquivo que a pessoa editou depois da entrega anterior nao e trocado
        with trocando(pr.pasta, ent / nome, trocar) as tmp:
            faz(tmp)
    cortes = cortes_de(d['mapa'], d['direcao'], caps)
    dur = duracao(vid) if cortes and not sem_cortes and shutil.which('ffmpeg') else 0
    clipes = {f'cortes/corte-{i}.mp4': c for i, c in enumerate(cortes, 1) if c['de'] < dur}
    for nome in ('video.mp4', 'legenda.srt', 'capitulos.txt', 'descricao.txt', 'cortes.json', *clipes):        # tudo, antes de trocar o primeiro
        pode_gravar(pr.pasta, ent / nome, trocar)
    por('video.mp4', lambda t: shutil.copyfile(vid, t))
    por('legenda.srt', lambda t: t.write_text(longo.srt(d['palavras']), encoding='utf-8'))
    por('capitulos.txt', lambda t: t.write_text(texto_caps, encoding='utf-8'))
    usados = {m for l in d['direcao'] for m in l.get('material') or []}
    cred = [f'- {m["para_que"]}: {m.get("origem")} ({m.get("licenca")})' for m in d['midia'] or [] if m['id'] in usados and m.get('situacao') == 'pronto']
    desc = pub.read_text(encoding='utf-8').split('## Descricao', 1)[-1].split('## Miniaturas')[0].strip()
    por('descricao.txt', lambda t: t.write_text(desc + '\n\nCapítulos\n' + texto_caps + ('\nCréditos\n' + '\n'.join(cred) + '\n' if cred else ''), encoding='utf-8'))
    por('cortes.json', lambda t: t.write_text(json.dumps(cortes, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'))
    filtro = ('split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:2[f];'
              '[b]scale=1080:-2[v];[f][v]overlay=0:(H-h)/2')
    for nome, c in clipes.items():
        diga(f'{nome}: {c["nome"]} ({mmss(c["de"])} a {mmss(c["ate"])})')
        por(nome, lambda t, c=c: rodar(['ffmpeg', '-v', 'error', '-y', '-ss', c['de'], '-t', round(c['ate'] - c['de'], 2), '-i', vid, *cor_comum(filtro, vid), '-c:v',
                                        'libx264', '-crf', '18', '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '192k', t]))
    est['entregue'] = soma(vid)
    canal = pr.canal(est)
    if canal and not canais.aprovado(canal) and est.get('aprovacoes', {}).get('amostra'):
        falta = canais.pendencias(canal)
        if falta:
            avisos += [f'canal "{est["canal"]}": {x}' for x in falta] + ['com isso pronto, a proxima entrega aprova o canal']
        else:
            canais.registrar_sim(canal, f'video {pr.pasta.name}')
            diga(f'canal "{est["canal"]}" marcado como aprovado: o proximo video dele roda no automatico')
    pr.salvar(est)
    for x in avisos:
        diga('  AVISO ' + x)
    diga(f'entrega pronta em {ent}')


# ---------------------------------------------------------------- linha de comando

def _opcoes(p):
    p.add_argument('projeto', help='pasta ou nome do projeto')
    p.add_argument('--gravacao', help='video da pessoa falando')
    p.add_argument('--tela', help='gravacao de tela')
    p.add_argument('--ideia')
    p.add_argument('--referencia', help='link ou arquivo de referencia (video ou canal)')
    p.add_argument('--canal')
    p.add_argument('--estilo', choices=estilos())
    p.add_argument('--modo', choices=['guiada', 'automatica'])
    p.add_argument('--validar', action='store_true', help='confere todos os arquivos')
    p.add_argument('--mapa', action='store_true', help='monta o mapa.json a partir do direcao.json')
    p.add_argument('--forcar', action='store_true', help='com --mapa: substitui um mapa editado a mao')
    p.add_argument('--pedidos', action='store_true', help='lista unica do que falta o usuario mandar')
    p.add_argument('--roteiro-da-previa', action='store_true', help='comentarios da previa, com os tempos')
    p.add_argument('--aprovar', choices=['roteiro', 'amostra', 'previa'])
    p.add_argument('--feito', choices=['conferencia'])
    p.add_argument('--em', help='acha a cena nesse tempo (ex.: 3:05)')
    p.add_argument('--nota', help='com --em: anota a correcao pedida')
    p.add_argument('--vale', choices=['video', 'canal'])
    p.add_argument('--resolver', type=int, help='numero da correcao resolvida')
    p.add_argument('--entregar', action='store_true')
    p.add_argument('--video', help='com --entregar: video final em outro lugar')
    p.add_argument('--sem-cortes', action='store_true')
    p.add_argument('--trocar', action='store_true', help='com --entregar: troca arquivos da entrega que foram editados a mao')
    p.add_argument('--json', action='store_true')
    # `cmd` proprio: o executar do modulo que cria `longo` nao pode tomar este subcomando para si
    p.set_defaults(_nex_producao=True, cmd='longo-produzir', comeca=_comecando)


def _comecando(a):
    return bool(a.gravacao or a.tela or a.ideia or a.referencia)


def _filhos(parser):
    return next((x for x in parser._actions if isinstance(x, argparse._SubParsersAction)), None)


def registrar(sub):
    """acrescenta `longo produzir`. Aceita os subcomandos do topo ou os de `longo`; chame depois do modulo que cria `longo`."""
    if getattr(sub, '_prog_prefix', '').split()[-1:] == ['longo']:
        alvo = sub
    else:
        longo = sub.choices.get('longo') or sub.add_parser('longo', help='video longo de YouTube', description='video longo de YouTube')
        alvo = _filhos(longo) or longo.add_subparsers(dest='acao_longo')
    _opcoes(alvo.add_parser('produzir', help='proxima etapa do video longo, conferencias, mapa e entrega',
                            description='Coordena o video longo do material de partida a entrega.'))


def executar(a):
    if not getattr(a, '_nex_producao', False):
        return None
    comecando = _comecando(a)
    pr = Projeto(a.projeto, criar=comecando)
    est = pr.estado()
    if comecando or ((a.canal or a.estilo or a.modo) and est):
        iniciar(pr, a, est)
    if a.mapa:
        fazer_mapa(pr, est, a.forcar)
        return 0
    if a.validar:
        L = Laudo()
        conferir_tudo(pr, L, est)
        L.mostrar()
        diga(f'{len(L.erros)} erros, {len(L.avisos)} avisos.')
        return 2 if L.erros else 0
    if a.pedidos:
        pedidos(pr)
    elif a.roteiro_da_previa:
        comentar_previa(pr)
    elif a.aprovar:
        aprovar(pr, est, a.aprovar)
    elif a.feito:
        vid = achar_video(pr, 'video')
        if not vid:
            falhar('ainda nao ha video final')
        est['conferido'] = soma(vid)
        pr.salvar(est)
        diga('conferencia registrada')
    elif a.em:
        cena_no_tempo(pr, est, a.em, a.nota, a.vale)
    elif a.resolver:
        c = next((c for c in est.get('correcoes', []) if c['n'] == a.resolver), None)
        if not c:
            falhar(f'nao ha correcao {a.resolver}')
        c['resolvida'] = True
        pr.salvar(est)
        diga(f'correcao {a.resolver} resolvida')
    elif a.entregar:
        entregar(pr, est, a.video, a.sem_cortes, a.trocar)
    else:
        return mostrar_estado(pr, a.json)
    return 0


def main(argv=None):
    """uso direto, sem o nex.py:  python3 -m nexmotor.producao longo produzir <projeto>   (rodar de dentro de motor/)"""
    ap = argparse.ArgumentParser(prog='nex.py')
    registrar(ap.add_subparsers(dest='cmd'))
    a = ap.parse_args(argv)
    try:
        r = executar(a)
        if r is None:
            ap.print_help()
        return r or 0
    except Erro as e:
        sair_com_erro(e)


if __name__ == '__main__':
    sys.exit(main())

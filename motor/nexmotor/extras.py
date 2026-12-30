"""Motores extras: bibliotecas de estilos de terceiros, baixadas sob demanda do repositorio de origem."""
import shutil
from pathlib import Path

from .util import CASA, MOTOR, RAIZ, conferir_video, diga, duracao, falhar, gravar, ler, no_projeto, rodar_texto, trocando

BASE = CASA / 'motores'


def catalogo():
    return ler(RAIZ / 'motores' / 'extras.json')['motores']


def _achar(nome):
    m = next((x for x in catalogo() if x['id'] == nome), None)
    if not m:
        falhar(f'motor extra "{nome}" nao existe. Opcoes: {", ".join(x["id"] for x in catalogo())}')
    return m


def onde(nome):
    p = BASE / nome
    return p if (p / '.git').exists() or any(p.glob('*')) and p.exists() else None


def comando(acao, nome=None):
    if acao == 'listar':
        for m in catalogo():
            diga(f'\n{m["id"]}  ({m["nome"]})' + ('   [instalado em ' + str(onde(m['id'])) + ']' if onde(m['id']) else ''))
            diga(f'  {m["resumo"]}')
            diga(f'  quando usar: {m["quando"]}')
            diga(f'  licenca: {m["licenca"]}')
            diga(f'  tamanho: {m["tamanho"]} · galeria: {m["galeria"]}')
        diga('\ninstalar:  nex.py motor instalar <id>')
        return
    if not nome:
        falhar('diga o motor:  nex.py motor instalar <id>')
    m = _achar(nome)
    if acao == 'onde':
        p = onde(nome)
        diga(str(p) if p else f'nao instalado. Rode:  nex.py motor instalar {nome}')
        if p:
            diga('guias para ler: ' + ', '.join(str(p / g) for g in m['guia']))
        return
    if not shutil.which('git'):
        falhar('falta o git para baixar o motor (https://git-scm.com).')
    dest = BASE / nome
    BASE.mkdir(parents=True, exist_ok=True)
    if onde(nome):
        diga(f'{m["nome"]} ja instalado; atualizando ...')
        r = rodar_texto(['git', '-C', dest, 'pull', '--ff-only', '--depth', '1'])
    else:
        diga(f'baixando {m["nome"]} ({m["tamanho"]}) de {m["repo"]} ...')
        r = rodar_texto(['git', 'clone', '--depth', '1', m['repo'], dest])
    if r.returncode != 0:
        falhar(f'nao consegui baixar {m["repo"]} (sem internet ou sem acesso ao GitHub?):\n{r.stderr[-600:]}')
    diga(f'instalado em {dest}')
    diga(f'LICENCA: {m["licenca"]}')
    diga('guias para ler antes de produzir: ' + ', '.join(str(dest / g) for g in m['guia']))
    diga('ponte: exporte roteiro, voz e tempos com  nex.py exportar <projeto>  e, no fim, registre o filme com  nex.py importar-video <projeto> <mp4>')


def importar_video(pasta, arquivo, trocar=False):
    pasta, arquivo = Path(pasta), Path(arquivo)
    if not arquivo.exists():
        falhar(f'nao achei o video: {arquivo}')
    conferir_video(arquivo)
    out = no_projeto(pasta, 'saida/video.mp4', escrita=True)
    if arquivo.resolve() != out.resolve():
        with trocando(pasta, out, trocar) as temp:
            shutil.copyfile(arquivo, temp)
    tp = ler(pasta / 'tempos.json', padrao={})
    gravar(pasta / 'saida' / 'video.render.json', {'video': str(out), 'duracao': round(duracao(out), 2), 'formato': 'motor-extra',
                                                  'com_voz': True, 'tempos': tp.get('qualidade', '?'), 'avisos': [], 'rascunho': False})
    diga(f'video registrado: {out}. Agora:  nex.py qa <projeto>')


def _hms(t):
    h, r = divmod(max(t, 0), 3600)
    m, s = divmod(r, 60)
    return f'{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}'


def srt(pasta, trocar=False):
    """legenda em .srt: trechos de ate ~5 palavras, cada um seguro na tela por pelo menos 1 s"""
    pasta = Path(pasta)
    tp = ler(pasta / 'tempos.json')
    linhas, n = [], 0
    for b in tp['blocos']:
        atual = []
        for w in b['palavras'] + [None]:
            if w is None or (atual and (len(atual) >= 5 or atual[-1]['p'][-1:] in '.!?…' or w['i'] - atual[-1]['f'] > 0.5)):
                if atual:
                    n += 1
                    fim = max(atual[-1]['f'] + 0.15, atual[0]['i'] + 1.0)
                    linhas += [str(n), f'{_hms(atual[0]["i"])} --> {_hms(fim)}', ' '.join(x['p'] for x in atual), '']
                atual = []
            if w is not None:
                atual.append(w)
    out = no_projeto(pasta, 'saida/legenda_pt.srt', escrita=True)
    with trocando(pasta, out, trocar) as temp:
        temp.write_text('\n'.join(linhas), encoding='utf-8')
    diga(f'legenda: {out} ({n} linhas)')
    return out

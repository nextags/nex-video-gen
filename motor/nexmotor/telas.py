"""Telas recriadas: captura de pagina publica, conferencia, previa e cena para o motor longo.

Uso pelo motor (nex.py telas ...) ou direto, de dentro de motor/:  python3 -m nexmotor.telas telas ...
"""
import argparse
import json
import re
import shutil
import tempfile
import urllib.parse
from pathlib import Path

from . import anim, rede
from .util import RAIZ, Erro, diga, falhar, gravar, ler, norm, precisa, rodar, rodar_texto, trocando

BASE = RAIZ / 'motores' / 'longo' / 'telas'


def _node(script, *args):
    precisa('node')
    r = rodar_texto(['node', BASE / script, *args], env=anim.ambiente())
    if r.returncode:
        falhar(f'{script} falhou. {r.stdout + r.stderr}'.strip()[-900:] + '\nSe faltar o Playwright, rode uma vez:  nex.py preparar')
    return r.stdout


def _saida(a, destino):
    """a previa que o comando fez, ele refaz; arquivo da pessoa com o mesmo nome so com --trocar. O registro fica no projeto dela"""
    d = Path(destino).resolve()
    casa = next((p for p in d.parents if any((p / x).exists() for x in ('brief.json', 'roteiro.json', 'longo'))), d.parent)
    return trocando(casa, d, a.trocar)


# ---------- pesquisa e captura ----------
def capturar(url, pasta, celular=False, largura=1440, escala=2, fontes=None):
    pasta = Path(pasta)
    extra = ['--celular'] if celular else ['--largura', largura, '--escala', escala]
    info = json.loads(_node('captura.mjs', url, pasta, *extra).strip().splitlines()[-1])
    dados = ler(pasta / 'captura.json')
    recusou = info['status'] >= 400
    arq = Path(fontes) if fontes else pasta.parent / 'fontes.md'
    if not arq.exists():
        arq.write_text('# Fontes das telas\n\nUma entrada por pagina: endereco, data e o que foi visto.\n', encoding='utf-8')
    with arq.open('a', encoding='utf-8') as f:
        f.write(f'\n## {dados["titulo"] or url}\n- Endereco: {url}\n- Data: {dados["quando"]}\n')
        if recusou:
            f.write(f'- NAO VISTO: o site respondeu {info["status"]} ao acesso automatico. Use outra fonte ou peca um print.\n')
        else:
            f.write(f'- Visto: {"; ".join(dados["cabecalhos"][:8]) or "(sem cabecalhos)"}\n- Guardado em: {pasta}\n')
    diga(f'captura: {pasta} (status {info["status"]}, {info["elementos"]} elementos, {info["imagens"]} imagens, {info["avisos_retirados"]} avisos retirados)')
    if recusou:
        diga('AVISO: a pagina nao foi vista. Nao insista no mesmo site: procure outra fonte oficial ou peca ao usuario.')


# ---------- logos ----------
def logos(nomes, pasta, fontes=None):
    """logo publico de cada marca: svgl (simbolo e nome escrito); se nao tiver, Simple Icons"""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    arq = Path(fontes) if fontes else pasta.parent / 'fontes.md'
    achados = []
    for nome in nomes:
        chave = re.sub(r'[^a-z0-9]+', '', norm(nome))
        urls = {}
        try:
            lista = json.loads(rede.baixar('https://api.svgl.app?search=' + urllib.parse.quote(nome), 'svgl', 2))
            item = next((x for x in lista if re.sub(r'[^a-z0-9]+', '', norm(x['title'])) == chave), None)
            if item:
                for campo, sufixo in (('route', ''), ('wordmark', '-nome')):
                    v = item.get(campo)
                    if isinstance(v, dict):
                        for tom, u in v.items():
                            urls[f'{chave}{sufixo}-{tom}.svg'] = u
                    elif v:
                        urls[f'{chave}{sufixo}.svg'] = v
        except (Erro, OSError, ValueError, KeyError, TypeError):
            pass
        if not urls:
            urls[f'{chave}.svg'] = f'https://cdn.simpleicons.org/{chave}'
        for nome_arq, u in urls.items():
            try:
                dados = rede.baixar(u, 'svgl' if 'svgl' in u else 'simpleicons', 2)
            except (Erro, OSError):
                continue
            if b'<svg' not in dados[:600]:
                continue
            (pasta / nome_arq).write_bytes(dados)
            achados.append(nome_arq)
            with arq.open('a', encoding='utf-8') as f:
                f.write(f'\n- Logo {nome_arq}: {u}')
        if not any(x.startswith(chave) for x in achados):
            diga(f'logo de "{nome}": nao achei no svgl nem no Simple Icons. Pegue no site da marca (telas captura guarda as imagens).')
    diga(f'logos em {pasta}: {", ".join(achados) or "nenhum"}')


# ---------- tempo ----------
def estimar_palavras(texto, ppm=160, inicio=0.3):
    """tempos estimados (sem voz): proporcional ao tamanho da palavra, com pausa na pontuacao"""
    palavras = texto.split()
    media = sum(len(norm(p)) + 2 for p in palavras) / max(1, len(palavras))
    t, saida = inicio, []
    for i, p in enumerate(palavras):
        d = (len(norm(p)) + 2) / media * 60 / ppm
        saida.append({'id': f'p{i + 1:05d}', 'texto': p, 'de': round(t, 3), 'ate': round(t + d * .92, 3)})
        t += d + (.42 if re.search(r'[.!?]$', p) else .18 if re.search(r'[,:;]$', p) else 0)
    return saida


# ---------- montagem avulsa ----------
PAGINA = '''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><link rel="stylesheet" href="telas.css">
<style>html,body{margin:0;background:#000}#palco{position:relative;overflow:hidden;width:%(W)spx;height:%(H)spx}</style></head><body><div id="palco"></div>
<script src="telas.js"></script><script src="def.js"></script><script>
const norm = s => String(s).normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^\\p{L}\\p{N}]/gu, '').toLowerCase();
const quando = (palavra, vez = 1) => {
  const partes = String(palavra).split(/\\s+/).map(norm); let k = 0;
  for (let i = 0; i <= PALAVRAS.length - partes.length; i++) if (partes.every((x, j) => norm(PALAVRAS[i + j].texto) === x) && ++k === vez) return PALAVRAS[i].de;
  throw new Error('a palavra "' + palavra + '" (vez ' + vez + ') nao esta na fala');
};
(async () => {
  try {
    await document.fonts.ready;
    window.R = TELAS.montar(document.getElementById('palco'), DEF, { dur: %(dur)s, palavras: PALAVRAS, quando: PALAVRAS.length ? quando : null }, { manual: true });
    await window.NEX_ESPERA();
    window.renderAt = t => R.quadro(t); window.PRONTO = true;
  } catch (e) { window.FALHA = e.message; }
})();
</script></body></html>
'''


def _midias(no, base, destino, prefixo):
    """copia as imagens citadas (arquivo, logo, foto) para midia/ e reescreve o caminho"""
    if isinstance(no, list):
        return [_midias(x, base, destino, prefixo) for x in no]
    if not isinstance(no, dict):
        return no
    saida = {}
    for k, v in no.items():
        if k in ('arquivo', 'logo', 'foto', 'favicon', 'papel', 'avatar') and isinstance(v, str):
            origem = (base / v).expanduser()
            if not origem.is_file():
                falhar(f'imagem nao encontrada: {v} (o caminho vale a partir da pasta do tela.json)')
            destino.mkdir(parents=True, exist_ok=True)
            nome = re.sub(r'[^\w.-]', '_', f'{origem.parent.name}_{origem.name}')
            shutil.copyfile(origem, destino / nome)
            saida[k] = prefixo + nome
        else:
            saida[k] = _midias(v, base, destino, prefixo)
    return saida


def _ler_def(arq):
    d = ler(arq)
    if not isinstance(d, dict) or not (d.get('telas') or d.get('conteudo') or d.get('mensagens')):
        falhar(f'{arq}: esperava {{"telas": [...], "passos": [...]}} (veja skills/nex-telas/references/tela.md)')
    return d


def _palavras(a, d, arq):
    if getattr(a, 'palavras', None):
        return ler(a.palavras)
    if d.get('fala'):
        return estimar_palavras(d['fala'], d.get('ppm', 160))
    return []


def montar(a, pasta):
    arq = Path(a.tela)
    d = _ler_def(arq)
    pal = _palavras(a, d, arq)
    W, H = (1080, 1920) if d.get('formato') == '9:16' else (1920, 1080)
    dur = getattr(a, 'dur', None) or d.get('dur') or (round(pal[-1]['ate'] + 1.2, 2) if pal else 10)
    d = _midias(d, arq.resolve().parent, pasta / 'midia', 'midia/')
    for nome in ('telas.js', 'telas.css'):
        shutil.copyfile(BASE / nome, pasta / nome)
    (pasta / 'def.js').write_text(f'window.DEF={json.dumps(d, ensure_ascii=False)};window.PALAVRAS={json.dumps(pal, ensure_ascii=False)};', encoding='utf-8')
    (pasta / 'index.html').write_text(PAGINA % {'W': W, 'H': H, 'dur': dur}, encoding='utf-8')
    gravar(pasta / 'palco.json', {'W': W, 'H': H, 'dur': dur})
    return d, W, H, dur


def _conferir(pasta):
    saida = _node('render.mjs', pasta, 'conferir')
    return json.loads(next(x for x in saida.splitlines() if x.startswith('CONFERE='))[8:])


def conferir(a, pasta):
    r = _conferir(pasta)
    for f in r['focos']:
        diga(f'  foco no passo {f["passo"]} em {f["t"]} s: zoom {f["zoom"]}x, menor letra {f["px"]} px')
    for x in r.get('avisos', []):
        diga('  AVISO: ' + x)
    if r['problemas']:
        diga('PROBLEMAS:\n' + '\n'.join('  - ' + p for p in r['problemas']))
        falhar(f'{len(r["problemas"])} problema(s) na tela. Corrija o tela.json e confira de novo.')
    diga('tela conferida: nenhum problema.')
    return r


def video(a, pasta):
    r = _conferir(pasta)
    if r['problemas']:
        diga('AVISO, conferir apontou:\n' + '\n'.join('  - ' + p for p in r['problemas']))
    saida = Path(a.saida).resolve()
    precisa('ffmpeg')
    eventos, mudo = saida.parent / 'eventos.json', pasta / 'mudo.mp4'
    with _saida(a, saida) as tmp, _saida(a, eventos) as lista:                # confere os dois antes de renderizar
        print(_node('render.mjs', pasta, 'video', mudo, '--paginas', anim.paginas(a.paginas, 2)).strip())
        if a.voz:
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', mudo, '-i', a.voz, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', tmp])
        else:
            shutil.copyfile(mudo, tmp)
        gravar(lista, r['eventos'])
    diga(f'video: {saida} (sem efeitos sonoros)\neventos que pedem som real: {eventos} ({len(r["eventos"])})')


def folha(a, pasta, dur, W, H):
    n = max(4, min(40, int(dur / a.passo)))
    tempos = [round((i + .5) * dur / n, 2) for i in range(n)]
    _node('render.mjs', pasta, 'fotos', ','.join(map(str, tempos)), pasta / 'f')
    col = 4 if W > H else 6
    larg = 480 if W > H else 270
    lista = sorted((pasta / 'f').glob('s_*.jpg'))
    entradas = [x for f in lista for x in ('-i', str(f))]
    alt = int(larg * H / W)
    partes = ''.join(f'[{i}:v]scale={larg}:{alt},pad={larg + 6}:{alt + 6}:3:3:black[v{i}];' for i in range(len(lista)))
    pos = '|'.join(f'{(i % col) * (larg + 6)}_{(i // col) * (alt + 6)}' for i in range(len(lista)))
    filtro = partes + ''.join(f'[v{i}]' for i in range(len(lista))) + f'xstack=inputs={len(lista)}:layout={pos}:fill=black'
    with _saida(a, a.saida) as tmp:
        rodar(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', filtro, '-frames:v', '1', '-q:v', '3', tmp])
    diga(f'folha: {a.saida} (quadros em {", ".join(map(str, tempos))} s)')


# ---------- cena para o motor longo ----------
def cena(a):
    arq = Path(a.tela)
    d = _ler_def(arq)
    ident = re.sub(r'[^\w-]', '-', a.id or arq.stem)
    longo = Path(a.projeto) / 'longo'
    if not longo.is_dir():
        falhar(f'{a.projeto} nao tem longo/ (comece por  nex.py longo produzir)')
    d = _midias(d, arq.resolve().parent, longo / 'midia' / 'telas' / ident, f'midia/telas/{ident}/')
    d.pop('fala', None)                                   # no motor, o tempo vem da fala da cena
    texto = (f'// Cena de tela gerada de {arq.name} (nex.py telas cena). Edite o JSON e gere de novo.\n'
             f'window.CENAS = window.CENAS || {{}};\n'
             f'CENAS[{json.dumps(ident)}] = (raiz, c) => TELAS.montar(c.camadas?.interface || raiz, {json.dumps(d, ensure_ascii=False)}, c);\n')
    destino = longo / 'cenas' / f'{ident}.js'
    with trocando(longo, destino, a.trocar) as tmp:                   # cena escrita ou mexida a mao so sai com --trocar
        tmp.write_text(texto, encoding='utf-8')
    diga(f'cena: {destino}\nNo mapa.json: {{"id": "{ident}", "tipo": "tela", "de": <quadro>, "ate": <quadro>, "dados": {{}}}}')


# ---------- linha de comando ----------
def registrar(sub):
    p = sub.add_parser('telas', help='recria telas de software (captura, conferencia, previa e cena)')
    s = p.add_subparsers(dest='acao', required=True)
    c = s.add_parser('captura', help='fotografa uma pagina publica e guarda textos, cores e posicoes')
    c.add_argument('url'); c.add_argument('pasta'); c.add_argument('--celular', action='store_true')
    c.add_argument('--largura', type=int, default=1440); c.add_argument('--escala', type=int, default=2); c.add_argument('--fontes', help='fontes.md a completar')
    c = s.add_parser('logos', help='baixa o logo publico das marcas citadas (svgl, Simple Icons)')
    c.add_argument('nomes', nargs='+'); c.add_argument('--pasta', required=True); c.add_argument('--fontes')
    for nome, ajuda in (('conferir', 'confere fontes, cliques e tamanho da letra'), ('fotos', 'fotos em tempos escolhidos'),
                        ('folha', 'uma imagem com o video todo'), ('video', 'previa em MP4 (sem efeitos; escreve eventos.json)')):
        c = s.add_parser(nome, help=ajuda)
        c.add_argument('tela')
        if nome != 'conferir':
            c.add_argument('saida')
        c.add_argument('--palavras', help='palavras.json da fala'); c.add_argument('--dur', type=float)
        if nome in ('folha', 'video'):
            c.add_argument('--trocar', action='store_true', help='grava por cima de um arquivo que nao foi este comando que fez')
        if nome == 'fotos':
            c.add_argument('--em', required=True, help='segundos separados por virgula')
        if nome == 'folha':
            c.add_argument('--passo', type=float, default=1.2)
        if nome == 'video':
            c.add_argument('--paginas', type=int); c.add_argument('--voz', help='audio da fala para juntar na previa')
    c = s.add_parser('tempos', help='tempos estimados de uma fala escrita (sem voz)')
    c.add_argument('fala'); c.add_argument('saida'); c.add_argument('--ppm', type=int, default=160)
    c.add_argument('--trocar', action='store_true')
    c = s.add_parser('cena', help='gera longo/cenas/<id>.js a partir do tela.json')
    c.add_argument('tela'); c.add_argument('projeto'); c.add_argument('--id'); c.add_argument('--trocar', action='store_true')


def executar(a):
    if getattr(a, 'cmd', None) != 'telas':
        return None
    if a.acao == 'captura':
        capturar(a.url, a.pasta, a.celular, a.largura, a.escala, a.fontes)
    elif a.acao == 'logos':
        logos(a.nomes, a.pasta, a.fontes)
    elif a.acao == 'tempos':
        with _saida(a, a.saida) as tmp:
            gravar(tmp, estimar_palavras(Path(a.fala).read_text(encoding='utf-8'), a.ppm))
        diga(f'tempos estimados: {a.saida}')
    elif a.acao == 'cena':
        cena(a)
    else:
        with tempfile.TemporaryDirectory(prefix='nex-telas-') as tmp:
            pasta = Path(tmp)
            _, W, H, dur = montar(a, pasta)
            if a.acao == 'conferir':
                conferir(a, pasta)
            elif a.acao == 'fotos':
                _node('render.mjs', pasta, 'fotos', a.em, Path(a.saida).resolve())
                diga(f'fotos em {a.saida}')
            elif a.acao == 'folha':
                folha(a, pasta, dur, W, H)
            else:
                video(a, pasta)
    return 0


if __name__ == '__main__':
    from .util import Erro, sair_com_erro
    ap = argparse.ArgumentParser(prog='nexmotor.telas')
    registrar(ap.add_subparsers(dest='cmd', required=True))
    try:
        executar(ap.parse_args())
    except Erro as e:
        sair_com_erro(str(e))

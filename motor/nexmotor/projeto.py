"""O projeto de um video: pasta, estado, validacao do roteiro, aprovacoes e variacoes."""
import datetime
import hashlib
import os
import re
import shutil
from pathlib import Path

from . import aprovacao, cenas, pago, temas, voz
from .util import PARTES, Erro, conferir_video, diga, falhar, gravar, ler, no_projeto, norm, palavras_de, perfil, sem_emoji, slug

CAMPOS_BRIEF = ['produto', 'nicho', 'persona', 'angulo', 'orientacao', 'formato', 'hook', 'body', 'cta']
CAMPOS_ESCOLHA = ('hook', 'body')  # saem da escolha na etapa do roteiro, nao do briefing
EIXOS = {
    'hook': 'reescreva so os blocos do hook > valide > mostre e aprove > gere so o audio do hook > sincronize > renderize',
    'body': 'reescreva so os blocos do body > valide > mostre e aprove > gere so o audio do body > sincronize > renderize',
    'cta': 'reescreva so os blocos do cta > valide > mostre e aprove > gere so o audio do cta > sincronize > renderize',
    'formato': 'troque "formato" no roteiro.json (ou o estilo.json) > renderize. O audio e os tempos sao os mesmos: custo zero de voz',
    'nicho': 'refaca o briefing a partir do nicho (persona, angulo, cta) > escolha de hook e versoes > roteiro novo > audio inteiro > render',
    'persona': 'refaca o briefing a partir da persona (angulo, cta) > escolha de hook e versoes > roteiro novo > audio inteiro > render',
    'angulo': 'refaca angulo e cta > escolha de hook e versoes > roteiro novo > audio inteiro > render',
}
DO_MOTOR = ('brief.json', 'roteiro.json', 'longo', 'pessoa', 'mapa.json', 'campanha.json', 'hooks', 'web')      # o que so uma pasta nossa tem
ABERTURAS_FRACAS = ['oi gente', 'ola pessoal', 'olá pessoal', 'fala galera', 'fala pessoal', 'e ai pessoal', 'e aí pessoal',
                    'hoje eu vim', 'hoje eu vou', 'nesse video', 'neste video', 'nesse vídeo', 'neste vídeo', 'deixa eu te explicar',
                    'voce nao vai acreditar', 'você não vai acreditar', 'vamos falar sobre', 'ninguem fala sobre', 'ninguém fala sobre',
                    'voce sabia que', 'você sabia que']


def agora():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M')


def raiz_videos():
    return Path.cwd() / 'nex-videos'


def nome_da_pasta(nome):
    """o nome do projeto como pasta, sem espaco nem acento. O que se perderia nisso vira um final proprio: dois nomes, duas pastas"""
    s = slug(nome)
    inteiro = s == slug(nome, 999) and (s != 'video' or norm(nome) == 'video')
    return s if inteiro else f'{s}-{hashlib.sha256(nome.encode()).hexdigest()[:6]}'


def resolver(a):
    """acha a pasta de que o comando fala uma vez so, na entrada: daqui em diante a.projeto e um caminho absoluto, e ninguem procura de
    novo. `a.comeca`, de quem tambem cria projeto, diz se este comando esta comecando um."""
    if getattr(a, 'projeto', None):
        comeca = getattr(a, 'comeca', None)
        try:
            a.projeto = achar(a.projeto, bool(comeca and comeca(a)))
        except Erro:
            if not comeca:                                   # quem tambem cria diz, no erro dele, como comecar
                raise


def achar(nome, criar=False):
    """a pasta do projeto, em caminho absoluto: o caminho dela, ou o nome dentro de ./nex-videos. So se procura (e, com `criar`, cria) aqui"""
    return _achar(nome, criar).resolve()


def _criar(p):
    try:
        p.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        falhar(f'nao consegui criar a pasta {p} ({e.strerror}). Escolha outro lugar para o projeto')
    return p


def _achar(nome, criar):
    p, nome = Path(nome).expanduser(), str(nome)
    solto = len(p.parts) == 1 and not p.is_absolute() and nome not in ('.', '..')
    if p.is_dir() and (not solto or any((p / x).exists() for x in DO_MOTOR)):
        return p
    if not solto:
        if criar:
            return _criar(p)
        falhar(f'nao achei a pasta {p}. Veja os projetos que existem com  nex.py lista')
    base = raiz_videos()
    for q in (base / nome, base / nome_da_pasta(nome)):
        if q.is_dir():
            return q
    if criar:
        return _criar(base / nome_da_pasta(nome))
    if p.is_dir():
        return p
    cand = sorted(c for c in base.glob('*') if nome in c.name or nome_da_pasta(nome) in c.name) if base.exists() else []
    if len(cand) == 1:
        return cand[0]
    falhar(f'nao achei o projeto "{nome}". Veja os que existem com  nex.py lista' +
           (f'\nParecidos: {", ".join(c.name for c in cand)}' if cand else ''))


def novo(nome, modo='zero'):
    if modo not in ('zero', 'referencia'):
        falhar('modo precisa ser "zero" ou "referencia"')
    base = raiz_videos()
    pasta = base / f'{datetime.date.today().isoformat()}-{slug(nome)}'
    n = 2
    while pasta.exists():
        pasta = base / f'{datetime.date.today().isoformat()}-{slug(nome)}-{n}'
        n += 1
    for sub in ('audio', 'midia', 'referencia', 'saida'):
        (pasta / sub).mkdir(parents=True)
    gravar(pasta / 'brief.json', {'modo': modo, 'usar_da_referencia': [], 'plataforma': 'reels', 'duracao_alvo': 30,
                                  **{c: '' for c in CAMPOS_BRIEF}})
    gravar(pasta / 'estado.json', {'criado': agora(), 'aprovado': {}, 'concluido': None, 'historico': [f'{agora()} criado ({modo})']})
    diga(f'projeto criado: {pasta}')
    return pasta


def lista():
    base = raiz_videos()
    ps = sorted(p for p in base.iterdir() if (p / 'estado.json').exists()) if base.exists() else []
    if not ps:
        diga('nenhum projeto em ./nex-videos ainda. Crie com  nex.py novo "<nome>"')
    for p in ps:
        est = ler(p / 'estado.json', padrao={})
        diga(f'{"[concluido]" if est.get("concluido") else "[aberto]   "} {p.name}   -> {proximo(p)[0]}')
    return ps


def registrar(pasta, msg):
    est = ler(Path(pasta) / 'estado.json', padrao={'aprovado': {}, 'historico': []})
    est.setdefault('historico', []).append(f'{agora()} {msg}')
    gravar(Path(pasta) / 'estado.json', est)
    return est


# ------------------------------------------------------------------ validacao
def validar(pasta, quieto=False):
    """confere o roteiro.json. Devolve (erros, avisos). Erro impede seguir; aviso e recomendacao."""
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    brief = ler(pasta / 'brief.json', padrao={})
    erros, avisos = [], []
    pf = perfil(pasta)
    livre = pf['estrutura'] == 'livre'
    blocos = rot.get('blocos')
    if not isinstance(blocos, list) or not blocos:
        falhar('roteiro.json precisa de uma lista "blocos" com pelo menos um bloco. Veja o modelo em exemplos/.')
    formato = rot.get('formato') or brief.get('formato')
    from . import anim
    salvo = rot.get('formato_salvo') or (formato if formato in anim.formatos_salvos() else None)
    de_estudio = formato in anim.ESTUDIOS or str(formato).startswith('extra:') or bool(salvo and formato == salvo)
    if salvo and salvo not in anim.formatos_salvos():
        erros.append(f'formato_salvo "{salvo}" nao existe. Salvos: {", ".join(anim.formatos_salvos()) or "nenhum"}.')
    if formato and formato not in temas.TEMAS and not de_estudio:
        erros.append(f'formato "{formato}" nao existe. Formatos de texto: {", ".join(temas.ORDEM)}. Formatos de estudio: {", ".join(["sob-medida", "cena3d", "palito", "cartoon-3d", "desenho-2d", "desenho-3d", *anim.formatos_salvos()])}. '
                     f'Os estilos rapidos (low-poly, minecraft, graph...) entram como cena "clipe" dentro de um formato de texto.')
    ordem, ultima = [], -1
    for i, b in enumerate(blocos):
        n = i + 1
        if not isinstance(b, dict):
            erros.append(f'bloco {n}: precisa ser um objeto {{...}}')
            continue
        parte = b.get('parte')
        if livre and parte is None:
            pass
        elif parte not in PARTES:
            erros.append(f'bloco {n}: "parte" precisa ser hook, body ou cta (veio: {parte!r})')
        else:
            if PARTES.index(parte) < ultima and not livre:
                erros.append(f'bloco {n}: a ordem tem que ser hook > body > cta, e este "{parte}" veio depois de "{PARTES[ultima]}"')
            ultima = max(ultima, PARTES.index(parte))
            ordem.append(parte)
        fala = b.get('fala')
        if not pf['voz'] and fala is None:
            fala = ''
        elif not isinstance(fala, str) or not palavras_de(fala):
            erros.append(f'bloco {n}: falta a "fala" (o texto que a voz diz)')
            fala = ''
        if de_estudio:
            if salvo == 'dialogo-3d':
                if b.get('quem') not in ('voce', 'ia'):
                    erros.append(f'bloco {n}: no formato dialogo-3d todo bloco diz quem fala: "quem": "voce" ou "ia".')
                if len(palavras_de(fala)) > 20:
                    avisos.append(f'bloco {n}: fala longa para um plano de dialogo (mais de 20 palavras). Divida em dois blocos sem picar a frase, ou leve a explicacao para um painel.')
                if len((b.get('painel') or {}).get('itens') or []) > 4:
                    avisos.append(f'bloco {n}: painel com mais de 4 itens nao se le em 3 s. Corte ou divida.')
            if salvo == 'nanquim':
                tipos = ('paisagem', 'objetos', 'icones', 'roda', 'cartaz', 'baloes', 'numero', 'texto')
                if b.get('tipo') not in tipos:
                    erros.append(f'bloco {n}: no formato nanquim todo bloco tem "tipo": {", ".join(tipos)}.')
                if b.get('tipo') == 'numero' and not isinstance(b.get('valor'), (int, float)):
                    erros.append(f'bloco {n}: plano "numero" precisa de "valor" (numero).')
            if not str(b.get('plano', '')).strip() and not salvo:
                avisos.append(f'bloco {n}: falta o "plano" (o que se ve na tela enquanto a voz fala). Em formato de estudio, todo bloco descreve o plano.')
            if len(palavras_de(fala)) > 34:
                avisos.append(f'bloco {n}: fala longa para um plano so. Divida em dois blocos; a frase pode continuar no seguinte.')
            if re.search(r'\d', voz.limpo(fala)):
                avisos.append(f'bloco {n}: numero em algarismo na fala; escreva por extenso.')
            continue
        tipo = b.get('cena', 'frase')
        if tipo not in cenas.CAMPOS:
            erros.append(f'bloco {n}: cena "{tipo}" nao existe. Tipos: {", ".join(cenas.CAMPOS)}')
            continue
        spec = cenas.CAMPOS[tipo]
        for c in spec['obrig']:
            if b.get(c) in (None, '', []):
                erros.append(f'bloco {n}: a cena "{tipo}" precisa do campo "{c}"')
        sobras = set(b) - set(spec['obrig']) - set(spec['opc']) - {'parte', 'fala', 'cena', 'entonacao', 'nota', 'dur', 'tipo_cena'}
        if sobras:
            avisos.append(f'bloco {n}: campo(s) ignorado(s) pela cena "{tipo}": {", ".join(sorted(sobras))}')
        nf = len(palavras_de(fala))
        if nf > 34:
            avisos.append(f'bloco {n}: {nf} palavras numa cena so. Passa de ~10 s na mesma tela; divida em dois blocos; a frase pode continuar no seguinte.')
        achado = re.search(r'\S*\d\S*', voz.limpo(fala))
        if achado:
            avisos.append(f'bloco {n}: a fala tem numero em algarismo ("{achado.group(0)}"). '
                          f'Escreva por extenso na "fala" (a voz le melhor) e deixe o algarismo so na tela.')
        sigla = re.search(r'\b[A-Z]{2,5}\b', voz.limpo(fala))
        if sigla:
            avisos.append(f'bloco {n}: sigla "{sigla.group(0)}" na fala. Se a voz ler errado, escreva como se fala (ex.: "ce-pe-efe").')
        for campo, limite in (('tela', 9 if tipo in ('titulo', 'cta') else 16), ('titulo', 8), ('rotulo', 5), ('botao', 4)):
            v = b.get(campo)
            if isinstance(v, str):
                if len(v.replace('*', '').split()) > limite:
                    avisos.append(f'bloco {n}: "{campo}" tem {len(v.split())} palavras; o ideal na cena "{tipo}" e ate {limite}. Texto de tela e resumo, nao a fala inteira.')
                if sem_emoji(v) != v.strip():
                    avisos.append(f'bloco {n}: emoji em "{campo}" nao aparece no video (as fontes nao tem emoji); sera removido.')
                if v.count('*') % 2:
                    erros.append(f'bloco {n}: asterisco sem par em "{campo}". Destaque assim: *palavra*')
        if tipo == 'lista':
            its = b.get('itens') or []
            if not isinstance(its, list) or not all(isinstance(x, (str, int, float)) for x in its):
                erros.append(f'bloco {n}: "itens" precisa ser uma lista de textos')
            else:
                if not 2 <= len(its) <= 6:
                    avisos.append(f'bloco {n}: lista com {len(its)} itens; o que funciona na tela e de 2 a 5')
                for k, it in enumerate(its):
                    if len(str(it).split()) > 9:
                        avisos.append(f'bloco {n}: item {k + 1} da lista tem mais de 9 palavras; encurte')
            if b.get('marcador') and b['marcador'] not in ('numero', 'check', 'x', 'ponto'):
                erros.append(f'bloco {n}: "marcador" pode ser numero, check, x ou ponto')
        if tipo == 'comparacao':
            for lado in ('antes', 'depois'):
                v = b.get(lado)
                if v and not isinstance(v, (str, dict)):
                    erros.append(f'bloco {n}: "{lado}" precisa ser um texto ou {{"titulo": ..., "texto": ...}}')
        if tipo == 'chat' and not (isinstance(b.get('mensagens'), list) and b.get('mensagens')):
            erros.append(f'bloco {n}: "mensagens" precisa ser uma lista de {{"de": "eles" ou "eu", "texto": ...}}')
        if tipo == 'clipe' and b.get('arquivo') and not (pasta / str(b['arquivo'])).exists():
            erros.append(f'bloco {n}: o clipe "{b["arquivo"]}" ainda nao existe. Gere com  nex.py rapido <projeto> <estilo>')
        if tipo == 'imagem' and b.get('arquivo') and not (pasta / str(b['arquivo'])).exists():
            erros.append(f'bloco {n}: a imagem "{b["arquivo"]}" nao esta na pasta do projeto. Coloque em {pasta / "midia"} e use "midia/<nome>"')
        if tipo in ('numero',) and b.get('valor') is not None:
            try:
                float(b['valor'])
            except (TypeError, ValueError):
                erros.append(f'bloco {n}: "valor" precisa ser numero puro (ex.: 300). Use "prefixo": "R$ " e "sufixo": "%"')
        if tipo == 'grafico' and b.get('valores') is not None:
            try:
                assert len([float(x) for x in b['valores']]) >= 2
            except Exception:
                erros.append(f'bloco {n}: "valores" precisa ser uma lista com 2 ou mais numeros')
    for p in (() if livre else PARTES):
        if p not in ordem:
            erros.append(f'falta a parte "{p}". Todo roteiro tem hook, body e cta, nessa ordem.')
    livres = {'sob-medida', 'cena3d', *(p.parent.name for p in anim.DA_SKILL.glob('*/tokens.json'))}
    if pf['proporcao'] != '9:16' and formato not in livres and not str(formato).startswith('extra:'):
        avisos.append(f'perfil {pf["proporcao"]}: o formato "{formato}" so desenha em 9:16. Nas outras proporcoes, use {", ".join(sorted(livres))} ou um motor extra.')
    hook = voz.texto_parte(rot, 'hook')
    if hook and not livre:
        nh = len(palavras_de(hook))
        if nh > 45:
            avisos.append(f'o hook tem {nh} palavras (~{nh / 2.6:.0f}s). O assunto precisa ficar claro em ate 2 s; confira se o hook nao esta explicando o que cabe no body.')
        ini = voz.limpo(hook).lower()
        for fr in ABERTURAS_FRACAS:
            if ini.startswith(fr):
                avisos.append(f'o hook comeca com "{fr}": isso atrasa o assunto. Corte e comece pelo assunto.')
    est = voz.estimar_duracao(rot)
    alvo = float(brief.get('duracao_alvo') or 0)
    if alvo and pf['voz'] and not (alvo * 0.8 <= est <= alvo * 1.2):
        np_ = len(palavras_de(voz.texto_parte(rot)))
        avisos.append(f'duracao estimada {est:.0f}s para um alvo de {alvo:.0f}s ({np_} palavras; alvo ~{alvo * 3:.0f} palavras). '
                      f'{"Corte batidas do body." if est > alvo else "Ha espaco para mais uma batida no body."}')
    if not quieto:
        diga(f'\nValidacao do roteiro ({len(blocos)} blocos, ~{est:.0f}s):')
        for e in erros:
            diga('  [ERRO] ', e)
        for a in avisos:
            diga('  [aviso]', a)
        diga('  resultado:', 'ERROS para corrigir antes de seguir' if erros else ('ok, com avisos para considerar' if avisos else 'ok'))
    return erros, avisos


def roteiro_md(pasta):
    """roteiro.md: hook, body e cta separados, para o usuario ler e aprovar"""
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    nomes = {'hook': 'HOOK (os primeiros segundos)', 'body': 'BODY (o meio)', 'cta': 'CTA (a chamada final)'}
    out = [f'# Roteiro: {rot.get("titulo", pasta.name)}', '',
           f'Formato: **{rot.get("formato", "?")}** · duracao estimada: **~{voz.estimar_duracao(rot):.0f}s** · '
           f'{len(palavras_de(voz.texto_parte(rot)))} palavras', '']
    livre = len(voz.partes_de(rot)) == 1
    nomes['body'] = 'FALAS, na ordem' if livre else nomes['body']
    for p in voz.partes_de(rot):
        bl = [(i + 1, b) for i, b in enumerate(rot['blocos']) if livre or b.get('parte') == p]
        if not bl:
            continue
        tx = voz.texto_parte({'blocos': [b for _, b in bl]})
        out += [f'## {nomes[p]}', f'_{len(palavras_de(tx))} palavras, ~{voz.estimar_duracao({"blocos": [b for _, b in bl]}):.0f}s_', '']
        for n, b in bl:
            tela = b.get('tela') or b.get('titulo') or b.get('texto') or ''
            det = ''
            if b.get('itens'):
                det = ' · itens: ' + ' / '.join(str(x) for x in b['itens'])
            if b.get('cena') == 'comparacao':
                det = ' · ' + ' x '.join(str((b.get(k) or {}).get('texto', b.get(k)) if isinstance(b.get(k), dict) else b.get(k)) for k in ('antes', 'depois'))
            if b.get('cena') == 'numero':
                det = f' · {b.get("prefixo", "")}{b.get("valor")}{b.get("sufixo", "")}'
            out += [f'**{n}. Fala:** {b.get("fala", "")}', f'   _Tela ({b.get("cena", "frase")}):_ {tela}{det}', '']
    arq = pasta / 'roteiro.md'
    arq.write_text('\n'.join(out) + '\n', encoding='utf-8')
    diga(f'escrevi {arq}')
    return arq


# ------------------------------------------------------------------ estado
def proximo(pasta):
    """(proximo passo, lista de situacoes) calculado a partir dos arquivos que existem"""
    pasta = Path(pasta)
    brief = ler(pasta / 'brief.json', padrao={})
    est = ler(pasta / 'estado.json', padrao={})
    fim = ('Finalizacao', bool(est.get('concluido')), f'concluido em {est["concluido"]}' if est.get('concluido') else 'aberto')
    if (pasta / 'montagem.json').exists():                       # video no tempo da musica: o roteiro e o mapa
        from . import montagem
        motivo, pronto = montagem.problema(pasta), (pasta / 'saida' / 'com-musica.mp4').exists()
        sit = [('Mapa', True, 'montagem.json'), ('Amostra', not motivo, motivo or 'aprovada'), ('Video', pronto, 'montado' if pronto else 'nex.py montar <projeto>'), fim]
        return next((n for n, ok, _ in sit if not ok), 'tudo concluido: pode criar um video novo'), sit
    sit = []
    faltam = [c for c in CAMPOS_BRIEF if c not in CAMPOS_ESCOLHA and not str(brief.get(c, '')).strip()
              and (c != 'orientacao' or c in brief)]             # projeto de antes desse campo segue como estava
    sit.append(('1 Briefing', not faltam, 'completo' if not faltam else 'falta: ' + ', '.join(faltam)))
    tem_rot = (pasta / 'roteiro.json').exists()
    erros = validar(pasta, quieto=True)[0] if tem_rot else ['sem roteiro']
    aprovado = tem_rot and not aprovacao.roteiro(pasta)
    sit.append(('2 Roteiro', tem_rot and not erros and aprovado,
                'nao escrito' if not tem_rot else f'{len(erros)} erro(s) na validacao' if erros else 'aprovado' if aprovado else 'escrito, falta o usuario aprovar'))
    tem_audio, prob = voz.situacao_audio(pasta) if tem_rot else (False, [])
    sit.append(('3 Audio', tem_audio and not prob, 'pronto' if tem_audio and not prob else '; '.join(prob) if prob else 'sem voz ainda'))
    tp = ler(pasta / 'tempos.json', padrao={})
    tp_ok = bool(tp) and tem_rot and len(tp.get('blocos', [])) == len(ler(pasta / 'roteiro.json').get('blocos', [])) and \
        (not tem_audio or tp.get('qualidade') != 'estimado-sem-voz') and \
        (pasta / 'tempos.json').stat().st_mtime >= (pasta / 'roteiro.json').stat().st_mtime
    sit.append(('4 Sincronia', tp_ok, f'{tp.get("qualidade")}, {tp.get("duracao")}s' if tp_ok else 'falta sincronizar' if not tp else 'desatualizada: sincronize de novo'))
    vid = pasta / 'saida' / 'video.mp4'
    from . import anim as _an
    fmt = (ler(pasta / 'roteiro.json', padrao={}).get('formato') if tem_rot else None) or brief.get('formato')
    if fmt in _an.ESTUDIOS:
        m = _an.ESTUDIOS[fmt]
        sit.append(('4b Estudio', _an.pasta_estudio(pasta, m).exists(), f'aberto ({m})' if _an.pasta_estudio(pasta, m).exists() else f'abrir: nex.py estudio <projeto> {_an.para_abrir(fmt)}'))
    vid_ok = vid.exists() and tp_ok and vid.stat().st_mtime >= (pasta / 'tempos.json').stat().st_mtime
    from . import amostra as _am
    am = _am.aprovada(pasta)
    sit.append(('4c Amostra', am or vid_ok, 'aprovada' if am else 'video feito sem amostra aprovada' if vid_ok else 'gerar, mostrar e aprovar (5 a 7 s)'))
    sit.append(('5 Video', vid_ok, 'renderizado' if vid_ok else 'video antigo: renderize de novo' if vid.exists() else 'nao renderizado'))
    sit.append(('6 ' + fim[0], *fim[1:]))
    passo = next((n for n, ok, _ in sit if not ok), 'tudo concluido: pode criar um video novo')
    return passo, sit


def status(pasta):
    pasta = Path(pasta)
    passo, sit = proximo(pasta)
    diga(f'\nProjeto: {pasta.name}')
    var = ler(pasta / 'variacao.json', padrao=None)
    if var:
        diga(f'  variacao de "{var["de"]}" no eixo {var["eixo"]}. Caminho: {var["refazer"]}')
    for nome, ok, det in sit:
        diga(f'  [{"x" if ok else " "}] {nome:<14} {det}')
    diga(f'\nPROXIMO PASSO: {passo}')
    return passo


def aprovar(pasta, etapa='roteiro'):
    pasta = Path(pasta)
    if etapa != 'roteiro':
        falhar('so o roteiro tem aprovacao registrada. Use: nex.py aprovar <projeto>')
    erros, _ = validar(pasta, quieto=True)
    if erros:
        falhar('o roteiro ainda tem erros de validacao; corrija antes de aprovar:\n  ' + '\n  '.join(erros))
    est = registrar(pasta, 'roteiro aprovado pelo usuario')
    est.setdefault('aprovado', {}).update(roteiro=aprovacao.sha_roteiro(pasta), falas=aprovacao.falas(pasta))
    gravar(pasta / 'estado.json', est)
    diga('roteiro aprovado. Se o texto mudar, a aprovacao cai e precisa ser dada de novo.')


def concluir(pasta):
    pasta = Path(pasta)
    final = pasta / 'saida' / ('com-musica.mp4' if (pasta / 'montagem.json').exists() else 'video.mp4')
    if not final.exists():
        falhar(f'ainda nao ha saida/{final.name}. Renderize antes de concluir.')
    conferir_video(final)
    est = registrar(pasta, 'concluido')
    est['concluido'] = agora()
    gravar(pasta / 'estado.json', est)
    diga(f'projeto concluido. Video final: {final}')
    diga('Liberado para criar um video novo (/novo-video).')


def _levar_midia(pasta, nova):
    """os arquivos que o roteiro cita vao com o mesmo caminho; os de geracao/ levam a pasta do pedido, com o recibo"""
    for b in ler(nova / 'roteiro.json').get('blocos', []):
        rel = Path(str(b.get('arquivo') or ''))
        if not b.get('arquivo') or not (pasta / rel).is_file() or pasta.resolve() not in (pasta / rel).resolve().parents:
            continue
        if rel.parts[0] == 'geracao' and len(rel.parts) > 2:
            shutil.copytree(pasta / 'geracao' / rel.parts[1], nova / 'geracao' / rel.parts[1], dirs_exist_ok=True)
        elif not (nova / rel).exists():
            (nova / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(pasta / rel, nova / rel)


DO_RENDER = shutil.ignore_patterns('out', 'seg', 'stills', 'silent.mp4', 'amostra_mudo.mp4', '*.log', '.git', '__pycache__')


def _copiar(origem, destino):
    """as bibliotecas instaladas (centenas de MB) vao como o mesmo arquivo no disco; o resto e copia"""
    if 'node_modules' in Path(origem).parts:
        try:
            os.link(origem, destino)
            return destino
        except OSError:
            pass
    return shutil.copy2(origem, destino)


def _levar_direcao(pasta, nova, estudio):
    """a cena, o mapa e as cenas ja desenhadas: a variacao muda uma parte do mesmo mundo"""
    for nome in ('CENA.md', 'EDICAO.md'):
        if (pasta / nome).exists():
            shutil.copy2(no_projeto(pasta, nome), nova / nome)
    if estudio and (pasta / 'estudio').is_dir():
        shutil.copytree(no_projeto(pasta, 'estudio'), nova / 'estudio', symlinks=True, ignore=DO_RENDER, copy_function=_copiar)


def variacao(pasta, eixo):
    """copia o projeto para uma pasta irma e diz o que precisa ser refeito"""
    pasta = Path(pasta)
    if eixo not in EIXOS:
        falhar(f'eixo "{eixo}" invalido. Use: {", ".join(EIXOS)}')
    origem = ler(pasta / 'variacao.json', padrao={}).get('de') or pasta.name
    n = 2
    while (pasta.parent / f'{origem}--v{n}-{eixo}').exists():
        n += 1
    nova = pasta.parent / f'{origem}--v{n}-{eixo}'
    leva_tudo = eixo in ('hook', 'body', 'cta', 'formato')
    nova.mkdir(parents=True)
    for sub in ('audio', 'midia', 'referencia', 'saida'):
        (nova / sub).mkdir()
    for arq in ['brief.json', 'estilo.json', 'materiais.md'] + (['roteiro.json', 'opcoes.md'] if leva_tudo else []) + (['tempos.json'] if eixo == 'formato' else []):
        if (pasta / arq).exists():
            shutil.copy2(pasta / arq, nova / arq)
    (nova / pago.PASTA).mkdir()                                       # o que ja foi pago la nao se paga de novo aqui
    for sub in ['midia', 'referencia', pago.PASTA] + (['audio'] if leva_tudo else []):
        for f in (pasta / sub).glob('*'):
            if f.is_file():
                shutil.copy2(f, nova / sub / f.name)
    if leva_tudo:
        _levar_direcao(pasta, nova, estudio=eixo in PARTES)           # formato novo pede estudio novo
    if leva_tudo and (nova / 'roteiro.json').exists():
        _levar_midia(pasta, nova)
    if not leva_tudo:
        brief = ler(nova / 'brief.json')
        limpar = {'nicho': ['nicho', 'persona', 'angulo', 'hook', 'body', 'cta'], 'persona': ['persona', 'angulo', 'hook', 'body', 'cta'],
                  'angulo': ['angulo', 'hook', 'body', 'cta']}[eixo]
        brief['anterior'] = {c: brief.get(c, '') for c in limpar}
        for c in limpar:
            brief[c] = ''
        gravar(nova / 'brief.json', brief)
    gravar(nova / 'variacao.json', {'de': origem, 'eixo': eixo, 'refazer': EIXOS[eixo], 'criada': agora()})
    gravar(nova / 'estado.json', {'criado': agora(), 'aprovado': {}, 'concluido': None,
                                  'historico': [f'{agora()} variacao de {origem} no eixo {eixo}']})
    diga(f'variacao criada: {nova}')
    if eixo in PARTES and ler(pasta / 'audio' / 'partes.json', padrao={}).get('modo') == 'inteiro':
        try:
            voz.separar(pasta, nova)
            diga('a gravacao inteira foi separada em hook, body e cta: grave e importe so a parte nova')
        except Erro as e:
            diga(f'AVISO: a gravacao deste projeto e um arquivo so e nao deu para separar ({e}). Importe um arquivo para cada parte: '
                 f'nex.py audio {nova.name} <arquivo> --parte hook (depois body e cta)')
    diga(f'o que refazer: {EIXOS[eixo]}')
    return nova

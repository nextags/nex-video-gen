"""Pasta de trabalho: `nex pasta` deixa uma pasta comum pronta para o Claude Code e para o Codex fazerem video nela.
Liga as skills dentro dela, cria o lugar de cada coisa e escreve o AGENTS.md. O que a pessoa ja tinha fica como estava: rodar de novo
so refaz os atalhos e o trecho marcado."""
import argparse
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

from .util import RAIZ, Erro, diga, escrever, falhar, rodar_texto, sair_com_erro

LUGARES = ('marcas', 'material', 'nex-videos', 'carrosseis')
ONDE_AS_SKILLS = ('.agents/skills', '.claude/skills')           # Codex (que protege a dele: se faltar permissao, para antes de criar o resto) e Claude Code
INICIO, FIM = '<!-- nex-video-gen: inicio. O comando "pasta" reescreve este trecho; escreva o seu fora dele -->', '<!-- nex-video-gen: fim -->'
IGNORAR = ('.env', '.nex-video-gen/', *(f'nex-videos/**/{x}' for x in ('node_modules/', '*.mp4', '*.mov', '*.wav')))      # o material da pessoa fica fora disto
PY = 'py' if os.name == 'nt' else 'python3'

GUIA = '''# Pasta de vídeos

Aqui se fazem vídeos e carrosséis com as skills do nex-video-gen. Pedido de vídeo, anúncio, edição ou roteiro começa pela skill `novo-video` (no Claude, `/novo-video`; no Codex, `$novo-video`). Pedido de carrossel ou de post em cartões, pela `novo-carrossel`.

| Onde | O que fica |
|---|---|
| `marcas/<nome>.md` | cores, letras, logo, jeito de falar e o que evitar de cada marca |
| `material/` | fotos, logos, gravações e músicas que a pessoa trouxe |
| `nex-videos/` | um vídeo por pasta: roteiro, voz e MP4 |
| `carrosseis/` | um perfil por marca, com o design system e os carrosséis |
| `canais/` | canais do YouTube estudados, quando houver |

- **Guardar a marca é escrever o arquivo `marcas/<nome>.md`.** Vale também para o que a pessoa quer em todo vídeo ("sempre com legenda", "nunca neon"). Memória do assistente não serve: esta pasta é usada pelo Claude e pelo Codex, e um não lê a memória do outro.
- Trabalhe a partir desta pasta. Os comandos criam os projetos dentro dela.
- Antes de perguntar de cor, letra ou estilo, leia `marcas/`. Se houver mais de uma, pergunte de qual é o pedido.
- Antes de pedir um arquivo, olhe `material/`. Os originais ficam intactos: use uma cópia dentro do projeto do vídeo.
{motor}
**No Codex**, os comandos costumam rodar com travas: leem o computador, mas só gravam aqui e não abrem navegador nem internet. Aí precisam de liberação `preparar`, os downloads, as chamadas de voz e tudo o que desenha animação (`estudio-fotos`, `estudio-render`, `amostra`, `rapido`, `longo`, `telas`). Peça a liberação para aquele comando, com o motivo em uma linha, em vez de procurar outro caminho. `listen EPERM`, `MachPort` e `Operation not permitted` são essas travas, e não erro do vídeo.
'''


def registrar(sub):
    p = sub.add_parser('pasta', help='prepara uma pasta de videos para o Claude e o Codex', description=__doc__)
    p.add_argument('caminho', nargs='?', default='.', help='a pasta (padrao: a atual)')
    p.add_argument('--atualizar', action='store_true', help='baixa a versao nova do nex-video-gen antes')


def executar(a):
    if a.cmd != 'pasta':
        return None
    return atualizar(a.caminho) if a.atualizar else preparar(a.caminho)


def sozinho(args):
    """o mesmo comando sem o resto do motor, para quando ainda falta o Pillow"""
    ap = argparse.ArgumentParser(prog='nex.py')
    registrar(ap.add_subparsers(dest='cmd'))
    try:
        r = executar(ap.parse_args(['pasta', *args]))
    except Erro as e:
        sair_com_erro(e)
    diga(f'Falta a biblioteca Pillow para os videos:  {PY} -m pip install pillow')
    return r


def do_plugin(raiz):
    """instalado como plugin, o programa ja entrega as skills, e a pasta dele muda de lugar a cada versao"""
    return any(x == 'plugins' and y == 'cache' for x, y in zip(raiz.parts, raiz.parts[1:]))


def _e_juncao(p):
    """juncao: o atalho de pasta do Windows, que o Python so sabe perguntar pelo nome a partir do 3.12"""
    return os.path.lexists(p) and getattr(os.lstat(p), 'st_reparse_tag', 0) == getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', -1)


def _e_atalho(p):
    return p.is_symlink() or _e_juncao(p)


def _nosso_quebrado(atalho):
    """atalho que este comando fez e que ja nao leva a uma skill: a pasta mudou de lugar ou a skill saiu. Qualquer outro e da pessoa"""
    if not _e_atalho(atalho) or (atalho / 'SKILL.md').exists():
        return False
    alvo, nome = Path(os.readlink(atalho)).parts, atalho.name
    return len(alvo) > 2 and alvo[-1] == nome and (nome == 'novo-video' or nome.startswith('nex-')) and alvo[-2] == 'skills' and alvo[-3] == '.nex-video-gen'


def _apagar_atalho(p):
    p.unlink() if p.is_symlink() else os.rmdir(p)


def _ligar(atalho, skill, raiz, pasta):
    """True se o atalho ficou certo; False se ali ha algo da pessoa, que fica como esta"""
    if atalho.exists() and atalho.resolve() == skill.resolve():
        return True
    if _nosso_quebrado(atalho):
        _apagar_atalho(atalho)
    elif os.path.lexists(atalho):
        return False
    alvo = os.path.relpath(skill, atalho.parent.resolve()) if pasta in raiz.parents else str(skill)       # relativo: a pasta pode mudar de lugar
    try:
        os.symlink(alvo, atalho, target_is_directory=True)
    except OSError:
        if os.name != 'nt':
            raise
        import _winapi                                   # no Windows, link simbolico pede administrador; a juncao nao
        _winapi.CreateJunction(str(skill), str(atalho))
    return True


def _conferir(raiz, pasta):
    """antes de gravar qualquer coisa: nada do que vai ser escrito pode cair, por um atalho, fora desta pasta ou dentro do motor"""
    regras = [pasta / 'AGENTS.md', pasta / 'CLAUDE.md']                                   # um pode ser atalho para o outro
    ruins = [p for p in regras if p.is_symlink() and p.resolve() not in regras]
    ruins += [p for p in (pasta / '.gitignore', pasta / '.git') if _e_atalho(p)]        # o Git nao le um .gitignore que e atalho
    for nome in (*ONDE_AS_SKILLS, *LUGARES):
        real = (pasta / nome).resolve()
        if pasta not in real.parents or real == raiz or raiz in real.parents:
            ruins.append(pasta / nome)
    if ruins:
        falhar(f'{ruins[0]} e um atalho para outro lugar ({ruins[0].resolve()}). Nada foi mudado. Troque por um arquivo ou pasta de verdade e rode de novo.')
    agentes = pasta / 'AGENTS.md'
    texto = agentes.read_text(encoding='utf-8') if agentes.exists() else ''
    marcas = [m[0] for m in re.finditer(re.escape(INICIO) + '|' + re.escape(FIM), texto)]
    if marcas not in ([], [INICIO, FIM]):
        falhar(f'as marcas do nex-video-gen em {agentes} estao incompletas ou repetidas. Nada foi mudado. Deixe uma linha de inicio e uma de fim, '
               'ou apague as duas, e rode de novo.')


def _trecho(arq, texto):
    """poe o trecho marcado no arquivo, ou troca o que ja estava la. O resto nao muda"""
    arq = arq.resolve()                                  # AGENTS.md que e atalho para o CLAUDE.md: escreve no de verdade
    novo = f'{INICIO}\n{texto.strip()}\n{FIM}\n'
    antes = arq.read_text(encoding='utf-8') if arq.exists() else ''
    if INICIO in antes:
        resto = antes[antes.index(FIM) + len(FIM):]
        escrever(arq, antes[:antes.index(INICIO)] + novo + (resto[1:] if resto.startswith('\n') else resto))
    else:
        escrever(arq, (antes.rstrip() + '\n\n' if antes.strip() else '') + novo)


def _acrescentar(arq, linhas, titulo=''):
    arq = arq.resolve()
    antes = arq.read_text(encoding='utf-8') if arq.exists() else ''
    faltam = [x for x in linhas if x not in antes.splitlines()]
    if faltam:
        escrever(arq, (antes.rstrip() + '\n\n' if antes.strip() else '') + titulo + '\n'.join(faltam) + '\n')


def preparar(caminho='.', raiz=RAIZ):
    raiz, pasta = Path(raiz).resolve(), Path(caminho).expanduser().resolve()
    if pasta == raiz or raiz in pasta.parents:
        falhar(f'{pasta} e a pasta do proprio nex-video-gen, e a atualizacao mexe nela. Rode na pasta em que os videos vao ficar.')
    if pasta in (Path.home().resolve(), Path(pasta.anchor)):
        falhar('escolha uma pasta so para os videos, por exemplo  Documentos/meus-videos')
    if pasta.exists() and not pasta.is_dir():
        falhar(f'{pasta} e um arquivo. Escolha uma pasta.')
    _conferir(raiz, pasta)
    try:
        return _montar(raiz, pasta)
    except PermissionError as e:
        falhar(f'sem permissao para gravar em {e.filename}. No Codex, as pastas .agents e .git sao protegidas: peca liberacao para este comando e rode de novo.')


def _montar(raiz, pasta):
    plugin, ficaram = do_plugin(raiz), []
    if not plugin:
        for onde in ONDE_AS_SKILLS:
            (pasta / onde).mkdir(parents=True, exist_ok=True)
            for velho in [x for x in (pasta / onde).iterdir() if _nosso_quebrado(x)]:       # a pasta mudou de lugar, ou a skill saiu do repositorio
                _apagar_atalho(velho)
            for skill in sorted(p.parent for p in (raiz / 'skills').glob('*/SKILL.md')):
                if not _ligar(pasta / onde / skill.name, skill, raiz, pasta):
                    ficaram.append(f'{onde}/{skill.name}')
    for lugar in LUGARES:
        (pasta / lugar).mkdir(parents=True, exist_ok=True)
    dentro = pasta in raiz.parents
    mora = raiz.relative_to(pasta).as_posix() if dentro else str(raiz)
    motor = '- O nex-video-gen está instalado como plugin, num assistente só, e se atualiza por ele. Se a skill `novo-video` não existir no seu, diga à pessoa para instalar nele também: https://help.nextags.com.br/skills/nex-video-gen/\n' if plugin else (
        f'- `{mora}` é o motor: não edite nada lá, porque a atualização troca. Para atualizar: `{PY} "{mora}/motor/nex.py" pasta --atualizar`.\n')
    agentes, claude = pasta / 'AGENTS.md', pasta / 'CLAUDE.md'
    _trecho(agentes, GUIA.replace('{motor}', motor))
    if not (claude.exists() and claude.samefile(agentes)):
        _acrescentar(claude, ['@AGENTS.md'])
    if shutil.which('git') and not (pasta / '.git').exists() and rodar_texto(['git', '-C', pasta, 'rev-parse', '--is-inside-work-tree']).returncode:
        if rodar_texto(['git', 'init', '-q', pasta]).returncode:
            diga('AVISO: o git nao iniciou nesta pasta. Os videos funcionam do mesmo jeito; so falta o historico.')
    _acrescentar(pasta / '.gitignore', IGNORAR, '# nex-video-gen: chaves, motor e arquivos pesados\n')
    diga(f'pasta pronta: {pasta}')
    diga('  marcas/       cores, letras e jeito de cada marca')
    diga('  material/     fotos, logos, gravacoes e musicas')
    diga('  nex-videos/   um video por pasta')
    diga('  carrosseis/   um perfil por marca, com o design system e os carrosseis')
    if ficaram:
        diga('AVISO: ja havia outra coisa com o mesmo nome, e ficou como estava: ' + ', '.join(ficaram) + '. Se for um atalho antigo, apague e rode de novo.')
    if plugin:
        diga('As skills vem do plugin. Para usar esta pasta tambem no outro assistente, instale nele tambem.')
    if not plugin:
        diga('Falta deixar o computador pronto, nesta ordem:')
        diga(f'  {PY} "{mora}/motor/nex.py" doutor      instale o que vier com !!')
        diga(f'  {PY} "{mora}/motor/nex.py" preparar    pecas de animacao, uma vez por computador (se o doutor disser que faltam)')
    diga('Depois, abra uma conversa nova nesta pasta, porque as skills carregam no comeco. No Claude,  /novo-video ; no Codex,  $novo-video')
    return 0


def atualizar(caminho='.', raiz=RAIZ):
    raiz = Path(raiz).resolve()
    if do_plugin(raiz) or not (raiz / '.git').exists():
        falhar('este nex-video-gen nao veio de um clone do GitHub. Atualize pelo plugin: no Claude, /plugin marketplace update nex-video-gen ; '
               'no Codex, codex plugin marketplace upgrade nex-video-gen')
    r = rodar_texto(['git', '-C', raiz, 'pull', '--ff-only'])
    if r.returncode:
        falhar(f'nao consegui baixar a versao nova. Nada mudou.\n{r.stderr.strip()[-600:]}')
    diga(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else 'atualizado')
    return subprocess.call([sys.executable, str(raiz / 'motor' / 'nex.py'), 'pasta', str(Path(caminho).expanduser().resolve())])      # com o codigo que acabou de chegar

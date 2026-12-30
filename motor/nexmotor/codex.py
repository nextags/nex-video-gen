"""O Codex como gerador de imagem (image_gen nativo, no plano do ChatGPT) e como leitor do que saiu escrito.
Cada chamada roda numa pasta temporaria propria, com copia dos anexos com nome neutro, e nunca sem sandbox."""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from PIL import Image

from .util import Erro, falhar

PRAZO = 300
ACABOU = threading.Event()              # o limite do plano bateu: quem espera a vez desiste
ESPERAS = (20, 45, 90)                 # segundos, quando o servidor recusa por excesso de pedidos ao mesmo tempo (429)
NO_APP = '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex'
BASE = ['exec', '-s', '{sandbox}', '--ephemeral', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check']
SEM_LOGIN = 'o Codex nao esta conectado. Abra o aplicativo do ChatGPT (e entre na sua conta) ou rode:  codex login'


class Limite(Erro):
    """o limite do plano acabou: nada mais deve ser chamado"""


def por_dentro():
    """rodando dentro do proprio Codex, que gera com a ferramenta dele: aqui nao se chama outro"""
    return any(x in os.environ for x in ('CODEX_THREAD_ID', 'CODEX_SANDBOX', 'CODEX_CI'))


def _no_path():
    """sem a pasta atual: no Windows o shutil.which a olha primeiro, e um codex.cmd posto ali rodaria no lugar do instalado"""
    nomes = ('codex.exe', 'codex.cmd', 'codex.bat') if os.name == 'nt' else ('codex',)
    aqui = os.path.realpath(os.getcwd())
    for d in os.environ.get('PATH', '').split(os.pathsep):
        if os.path.isabs(d) and os.path.realpath(d) != aqui:
            for f in (os.path.join(d, n) for n in nomes):
                if os.path.isfile(f) and os.access(f, os.X_OK):
                    return f
    return None


def achar():
    """o caminho do executavel, ou None"""
    pedido = os.environ.get('NEX_CODEX')
    if pedido:
        return pedido if Path(pedido).is_file() else None
    no_path = _no_path()
    if no_path:
        return no_path
    local, appdata = os.environ.get('LOCALAPPDATA'), os.environ.get('APPDATA')
    lugares = [Path(NO_APP)]
    if appdata:
        lugares.append(Path(appdata) / 'npm' / 'codex.cmd')
    if local:
        lugares += [Path(local) / 'Programs' / 'ChatGPT' / 'resources' / 'codex-cli' / 'bin' / 'codex.exe',
                    Path(local) / 'Programs' / 'OpenAI' / 'Codex' / 'bin' / 'codex.exe']
    return next((str(p) for p in lugares if p.is_file()), None)


def _comando(exe):
    return [sys.executable, exe] if exe.lower().endswith('.py') else [exe]


def situacao():
    """(executavel, o que falta ou '')"""
    exe = achar()
    if not exe:
        return None, 'Codex nao encontrado. Instale o aplicativo do ChatGPT ou o Codex CLI e rode:  codex login'
    try:
        r = subprocess.run([*_comando(exe), 'login', 'status'], capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return exe, 'o Codex nao respondeu. ' + SEM_LOGIN
    return exe, SEM_LOGIN if r.returncode else ''


def exigir():
    exe, falta = situacao()
    if falta:
        falhar(falta)
    ACABOU.clear()
    return exe


def _tentativas(sandbox):
    """as opcoes mudam de versao para versao: a mais nova primeiro, e so se recua em "unexpected argument" """
    base = [x.format(sandbox=sandbox) for x in BASE]
    antigo = ['-c', 'model_reasoning_effort="low"']
    return [[*base, '--effort', 'low'], [*base, *antigo],
            [x for x in base if x not in ('--ephemeral', '--ignore-user-config', '--ignore-rules')] + antigo]


def _encerrar(p):
    """no Windows o codex.cmd e so a casca: sem a arvore inteira, o gerador continua trabalhando"""
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    p.kill()
    p.wait()


def _rodar(exe, sandbox, pasta, prompt, anexos, extras=()):
    """uma chamada. Devolve tudo o que o Codex escreveu (saida e erros)"""
    log = pasta / '.log'
    for opcoes in _tentativas(sandbox):
        cmd = [*_comando(exe), *opcoes, '-C', str(pasta)]
        if anexos:
            cmd += ['-i', *anexos]                  # -i engole o que vem depois: o pedido entra pelo stdin, com "-" no fim
        cmd += [*extras, '-o', str(pasta / 'resposta.txt'), '-']
        with open(log, 'wb') as f:                  # arquivo, e nao cano: um processo neto nao prende a espera
            try:
                r = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=f, stderr=subprocess.STDOUT)
                r.communicate(prompt.encode('utf-8'), timeout=PRAZO)
            except subprocess.TimeoutExpired:
                _encerrar(r)
                falhar(f'o Codex passou de {PRAZO} s sem terminar')
            except OSError as e:
                falhar(f'nao consegui rodar o Codex ({e.strerror})')
        texto = log.read_text(encoding='utf-8', errors='replace')
        if not (r.returncode and 'unexpected argument' in texto):
            return texto
    return texto


def _sem_pedido(texto, pedido):
    for linha in pedido.splitlines():               # o Codex repete o pedido no que escreve
        if linha.strip():
            texto = texto.replace(linha, '')
    return texto


def _limite(texto, pedido):
    texto = _sem_pedido(texto, pedido)
    if re.search(r'(usage|rate)[ _-]?limit', texto, re.I):
        quando = re.search(r'(try again [^\n]{0,80}?|resets? (in|at) [^\n]{0,60}?)(?=\.\s|\.?$|["}\]])', texto, re.I | re.M)
        ACABOU.set()
        raise Limite('o limite do plano ChatGPT acabou. ' + (f'O Codex diz: "{quando[0].strip()}".' if quando else 'Tente de novo mais tarde.') +
                     ' O que ja ficou pronto foi guardado; depois rode o mesmo comando.')


def _cheio(texto, pedido):
    return bool(re.search(r'too many requests|\b(status|error|http)\W{0,3}429\b', _sem_pedido(texto, pedido), re.I))


def _copiar_anexos(pasta, anexos):
    nomes = []
    for n, a in enumerate(anexos, 1):
        nome = f'ref-{n}{Path(a).suffix.lower()}'
        shutil.copyfile(a, pasta / nome)
        nomes.append(nome)
    return [str(pasta / n) for n in nomes]


def _valida(f):
    if f.is_symlink() or not f.is_file():
        return False
    try:
        with Image.open(f) as im:
            im.load()
            return min(im.size) >= 256
    except Exception:
        return False


def gerar(exe, prompt, anexos, destino):
    """uma imagem em `destino`; uma nova tentativa se nao vier saida.png valida, e uma espera quando ha pedidos demais ao mesmo tempo"""
    ultimo, falhas, esperas = '', 0, list(ESPERAS)
    while falhas < 2:
        with tempfile.TemporaryDirectory(prefix='nex-codex-') as tmp:
            pasta = Path(tmp).resolve()
            try:
                texto = _rodar(exe, 'workspace-write', pasta, prompt, _copiar_anexos(pasta, anexos))
            except Erro as e:
                ultimo, texto = str(e), ''
            if _valida(pasta / 'saida.png'):             # mesmo estourando o prazo: a imagem pronta nao e pedida de novo
                shutil.copyfile(pasta / 'saida.png', destino)
                return
            if texto:
                _limite(texto, prompt)
                if _cheio(texto, prompt):
                    if not esperas:
                        falhar('o Codex recusou por excesso de pedidos ao mesmo tempo. Rode um carrossel de cada vez e repita o comando em alguns minutos')
                    if ACABOU.wait(esperas.pop(0) + random.random() * 10):
                        raise Limite('nao foi tentado: o limite acabou')
                    continue
                ultimo = 'o Codex terminou sem entregar uma saida.png valida: ' + ' '.join(texto.split())[-300:]
        falhas += 1
    falhar(ultimo)


ESQUEMA = {'type': 'object', 'additionalProperties': False, 'required': ['imagens'], 'properties': {'imagens': {'type': 'array', 'items': {
    'type': 'object', 'additionalProperties': False, 'required': ['arquivo', 'texto'],
    'properties': {'arquivo': {'type': 'string'}, 'texto': {'type': 'string'}}}}}}


def ler(exe, imagens):
    """o texto que esta escrito em cada imagem, na ordem. Quem le nao sabe o que era esperado"""
    pedido = ('Não use image_gen nem rode comandos. Para cada imagem anexa, transcreva literalmente todo o texto visível nela, letra por letra, '
              'sem corrigir erros de grafia, acento ou pontuação e sem completar nada. Se não houver texto, deixe vazio. '
              f'Responda no formato pedido, com "arquivo" igual a ref-1, ref-2... na ordem dos anexos ({len(imagens)} no total).')
    with tempfile.TemporaryDirectory(prefix='nex-codex-') as tmp:
        pasta = Path(tmp).resolve()
        (pasta / 'esquema.json').write_text(json.dumps(ESQUEMA), encoding='utf-8')
        texto = _rodar(exe, 'read-only', pasta, pedido, _copiar_anexos(pasta, imagens), ['--output-schema', str(pasta / 'esquema.json')])
        try:
            dados = json.loads((pasta / 'resposta.txt').read_text(encoding='utf-8'))
            lidos = {Path(str(i['arquivo'])).stem.lower(): str(i['texto']) for i in dados['imagens']}
            return [lidos[f'ref-{n}'] for n in range(1, len(imagens) + 1)]
        except (OSError, ValueError, KeyError, TypeError):
            _limite(texto, pedido)
            falhar('o Codex nao devolveu a leitura: ' + ' '.join(texto.split())[-300:])

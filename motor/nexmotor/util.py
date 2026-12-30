"""Utilidades comuns: caminhos, JSON, texto, ffmpeg. So biblioteca padrao.
Gravar com seguranca e sempre daqui: `trocando` (um arquivo) e `trocando_pasta` (uma pasta de quadros). O destino fica dentro
do projeto, o novo e feito ao lado e so entao troca de lugar, e o que a pessoa fez ou editou nunca sai sem --trocar."""
import contextlib
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

MOTOR = Path(__file__).resolve().parent.parent      # .../motor
RAIZ = MOTOR.parent                                  # raiz do repositorio
CASA = Path(os.environ.get('NEX_CASA') or Path.home() / '.nex-video-gen')      # o que a pessoa instala e salva: sobrevive a atualizacao da skill
FONTES = MOTOR / 'fontes'
L, A, FPS = 1080, 1920, 30
# o que o Instagram/TikTok cobrem: topo ~220 px, base ~420 px, laterais ~100 px
SEG_TOPO, SEG_BASE, SEG_LADO = 220, 1500, 100
PARTES = ('hook', 'body', 'cta')


class Erro(Exception):
    """Erro que o usuario consegue resolver. A mensagem diz o que fazer."""


def falhar(msg):
    raise Erro(msg)


_NADA = object()


def ler(caminho, padrao=_NADA):
    p = Path(caminho)
    if not p.exists():
        if padrao is not _NADA:
            return padrao
        falhar(f'arquivo nao encontrado: {p}')
    try:
        return json.loads(p.read_text(encoding='utf-8'))
    except json.JSONDecodeError as e:
        falhar(f'{p} nao e um JSON valido (linha {e.lineno}, coluna {e.colno}): {e.msg}. '
               f'Corrija o arquivo e rode de novo.')


def no_projeto(pasta, caminho, escrita=False):
    """caminho (relativo ao projeto, ou absoluto) que tem de ficar dentro da pasta. Para escrever, nenhum
    pedaco dele dentro do projeto pode ser um link simbolico."""
    base = os.path.realpath(pasta)
    bruto = os.path.join(os.path.abspath(pasta), str(caminho))
    real = os.path.realpath(bruto)
    if real != base and not real.startswith(base + os.sep):
        falhar(f'caminho fora do projeto: {caminho}. ' + ('Se for um link simbolico, troque por uma pasta de verdade e rode de novo.' if escrita
                                                          else f'Copie o arquivo para dentro de {pasta}.'))
    if escrita:
        rel = os.path.relpath(os.path.normpath(bruto), os.path.abspath(pasta))
        if rel.startswith('..'):                      # veio ja resolvido
            rel = os.path.relpath(os.path.normpath(bruto), base)
        if rel.startswith('..') or real != os.path.normpath(os.path.join(base, rel)):
            falhar(f'destino de escrita passa por um link simbolico: {caminho}. Troque por uma pasta de verdade e rode de novo.')
    return Path(pasta) / os.path.relpath(real, base)


def dentro(caminho, pasta):
    real, base = os.path.realpath(caminho), os.path.realpath(pasta)
    return real == base or real.startswith(base + os.sep)


def reservar(pasta, modelo, inicio=1):
    """cria, sem sobrescrever nada, o primeiro arquivo livre do modelo ('saida/amostra-{n}.mp4')"""
    n = inicio
    while True:
        p = no_projeto(pasta, modelo.format(n=n), escrita=True)
        p.parent.mkdir(parents=True, exist_ok=True)
        try:
            p.open('xb').close()
            return p
        except FileExistsError:
            n += 1


def soma(arquivo):
    """a assinatura do conteudo de um arquivo"""
    h = hashlib.sha256()
    with open(arquivo, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def sha(arquivo):
    return soma(arquivo)[:16]


def sem_link(caminho):
    p = Path(caminho)
    if p.is_symlink():
        falhar(f'{p} e um link simbolico; nao uso. Troque por um arquivo ou pasta de verdade.')
    return p


@contextlib.contextmanager
def temporario(destino, modo=0o666):
    """caminho novo ao lado do destino, com a mesma extensao; some se ninguem o trocar de lugar"""
    d = Path(destino)
    tmp = d.parent / f'.tmp-{secrets.token_hex(8)}{d.suffix}'
    os.close(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, modo))
    try:
        yield tmp
    finally:
        tmp.unlink(missing_ok=True)


def escrever(caminho, texto):
    """o texto aparece inteiro ou nao aparece: uma queda no meio nao destroi o que ja existia"""
    p = Path(caminho)
    if p.is_symlink():
        falhar(f'nao gravo por cima de um link simbolico: {p}')
    p.parent.mkdir(parents=True, exist_ok=True)
    with temporario(p) as tmp:
        with open(tmp, 'w', encoding='utf-8', newline='') as f:
            f.write(texto)
        os.replace(tmp, p)
    return p


def gravar(caminho, dados):
    return escrever(caminho, json.dumps(dados, ensure_ascii=False, indent=2) + '\n')


def rodar_texto(cmd, env=None, **k):
    """roda um programa que responde em texto e devolve a resposta em UTF-8, tambem no Windows. Quem chama confere o returncode"""
    return subprocess.run([str(c) for c in cmd], capture_output=True, encoding='utf-8', errors='replace', env={**(env or os.environ), 'PYTHONUTF8': '1'}, **k)


def memoria_livre():
    """memoria que ainda da para usar, em GB; None se este sistema nao diz. No Mac: a livre e a de arquivos em cache, menos o que ja
    foi para o disco por falta de lugar (a "inativa" tem programas dentro, e usa-la manda mais coisa para o disco)"""
    try:
        if sys.platform == 'darwin':
            r = rodar_texto(['vm_stat']).stdout
            pagina = int(re.search(r'page size of (\d+)', r)[1])
            livre = sum(int(x) for x in re.findall(r'(?:Pages free|Pages purgeable|File-backed pages):\s+(\d+)', r)) * pagina
            disco = re.search(r'used = ([\d.,]+)M', rodar_texto(['sysctl', '-n', 'vm.swapusage']).stdout)
            return max(0.0, livre - (float(disco[1].replace(',', '.')) * 2 ** 20 if disco else 0)) / 1e9
        if os.name == 'nt':
            import ctypes
            m = (ctypes.c_ulonglong * 8)(64)                 # MEMORYSTATUSEX: tamanho e uso no primeiro, livre no terceiro
            ctypes.windll.kernel32.GlobalMemoryStatusEx(m)
            return m[2] / 1e9 or None
        return int(re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text())[1]) * 1024 / 1e9
    except (OSError, TypeError, ValueError):
        return None


def carga():
    """quantas tarefas disputam cada nucleo do processador agora (1 = todos ocupados); 0 se este sistema nao diz"""
    try:
        return os.getloadavg()[0] / (os.cpu_count() or 1)
    except (AttributeError, OSError):                        # Windows
        return 0.0


def teto_de_taxa(largura, altura):
    """limite do H.264 no arquivo que a pessoa publica: 25 Mb/s em 1080x1920. Sem ele, o grao faz o arquivo passar de 100 MB"""
    k = max(2000, round(25000 * largura * altura / (1080 * 1920)))
    return ['-maxrate', f'{k}k', '-bufsize', f'{k}k']


COR_COMUM = ('scale=in_range=auto:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p,'
             'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')


def cor_comum(filtro='', video=None):
    """argumentos do ffmpeg para o video que sai do motor: yuv420p, faixa comum (16 a 235) e bt709, convertido e marcado. As fotos do
    navegador chegam em faixa cheia e bt601: sem isto o arquivo sai yuvj420p, e celular e rede social erram o preto e a cor.
    Os `flags` sao o arredondamento certo: sem eles a conversao tira 1,5 do vermelho e do azul (em 255); com eles, 0,1.
    `video`: o arquivo que entra. Sem marca de cor, todo tocador o mostra em bt709 (o ffmpeg suporia bt601 e mudaria a cor)"""
    cor = COR_COMUM
    if video is not None and rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_space', '-of', 'csv=p=0', video],
                                   verificar=False).stdout.decode(errors='replace').strip().strip(',') in ('', 'unknown'):
        cor = cor.replace(':out_color_matrix', ':in_color_matrix=bt709:out_color_matrix')
    return ['-vf', f'{filtro},{cor}' if filtro else cor, '-pix_fmt', 'yuv420p',
            '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']


def slug(texto, limite=40):
    s = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', '-', s).strip('-')
    return (s[:limite].strip('-')) or 'video'


def norm(palavra):
    """minusculas, sem acento e sem pontuacao: para comparar palavra falada com palavra escrita"""
    s = unicodedata.normalize('NFKD', palavra).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', s)


def palavras_de(texto):
    """separa em palavras mantendo a pontuacao grudada ('Oi, tudo bem?' -> ['Oi,', 'tudo', 'bem?'])"""
    return [w for w in re.sub(r'\[[^\]]*\]', ' ', texto).split() if norm(w) or re.search(r'\d', w)]


EMOJI = re.compile('[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0000FE0F\U0000200D]')


def sem_emoji(texto):
    return EMOJI.sub('', texto).replace('  ', ' ').strip()


def precisa(*programas):
    faltam = [p for p in programas if not shutil.which(p)]
    if faltam:
        dica = {'ffmpeg': 'Mac: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg | Windows: winget install ffmpeg',
                'ffprobe': 'vem junto com o ffmpeg'}
        falhar('falta instalar: ' + ', '.join(f'{p} ({dica.get(p, "instale e tente de novo")})' for p in faltam))


def rodar(cmd, entrada=None, verificar=True, prazo=None):
    try:
        r = subprocess.run([str(c) for c in cmd], input=entrada, capture_output=True, timeout=prazo)
    except subprocess.TimeoutExpired:
        falhar(f'o comando passou de {prazo} s: {cmd[0]}')
    if verificar and r.returncode != 0:
        falhar(f'o comando falhou: {" ".join(str(c) for c in cmd[:6])} ...\n{r.stderr.decode(errors="replace")[-1500:]}')
    return r


def duracao(arquivo):
    precisa('ffprobe')
    r = rodar(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', arquivo])
    try:
        return float(r.stdout.decode().strip())
    except ValueError:
        falhar(f'nao consegui ler a duracao de {arquivo}. O arquivo esta inteiro?')


def conferir_video(arquivo):
    """video de verdade: existe, tem imagem, duracao e pelo menos um quadro que decodifica. Devolve a duracao."""
    precisa('ffmpeg', 'ffprobe')
    p = Path(arquivo)
    if not p.exists() or p.stat().st_size < 1000:
        falhar(f'video inexistente ou vazio: {p}')
    r = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width', '-of', 'csv=p=0', p], verificar=False)
    q = rodar(['ffmpeg', '-v', 'error', '-i', p, '-map', '0:v:0', '-frames:v', '1', '-f', 'framemd5', '-'], verificar=False)
    ok = r.returncode == 0 and r.stdout.strip() and q.returncode == 0 and any(l[:1] != b'#' for l in q.stdout.splitlines())
    d = duracao(p) if ok else 0
    if not ok or d < 0.2:
        falhar(f'{p} nao e um video valido (sem imagem, sem duracao ou corrompido).')
    return d


def _chave(pasta, destino):
    d, base = Path(destino).resolve(), Path(pasta).resolve()
    return d.relative_to(base).as_posix() if base in d.parents else str(d)


def do_motor(pasta, destino):
    """True: foi o motor que fez e ninguem mexeu. False: mexeram depois. None: o motor nunca anotou este arquivo"""
    d = Path(destino)
    feito = ler(Path(pasta) / 'saida' / '.motor.json', padrao={}).get(_chave(pasta, d))
    if feito:
        return feito == sha(d)
    ficha = d.with_name(d.stem + '.render.json')           # video de uma versao anterior do motor: tem a ficha do render
    if ficha.exists() and ler(ficha, padrao={}).get('video') == str(d) and d.stat().st_mtime <= ficha.stat().st_mtime + 2:
        return True
    return None


def pode_gravar(pasta, destino, trocar=False):
    """para antes de escrever por cima de arquivo que o motor nao fez (ou que foi editado depois)"""
    d = Path(destino)
    if not trocar and d.exists() and not do_motor(pasta, d):
        falhar(f'{d} ja existe e nao foi o motor que fez (ou foi editado depois). Use outro nome ou passe --trocar.')


def anotar(pasta, destino):
    """este arquivo, como esta agora, foi o motor que fez"""
    reg = Path(pasta) / 'saida' / '.motor.json'
    reg.parent.mkdir(parents=True, exist_ok=True)
    d = ler(reg, padrao={})
    d[_chave(pasta, destino)] = sha(destino)
    gravar(reg, d)
    return Path(destino)


def publicar(pasta, temp, destino, trocar=False):
    """troca o destino pelo arquivo ja pronto e conferido, e anota que foi o motor que fez"""
    pode_gravar(pasta, destino, trocar)
    os.replace(temp, destino)
    return anotar(pasta, destino)


def guardar_editado(pasta, destino):
    """antes de refazer um arquivo que o motor tira de outros (a voz juntada, a mixagem): o que a pessoa editou fica ao lado"""
    d = Path(destino)
    if d.exists() and not do_motor(pasta, d):
        copia = reservar(d.parent, f'{d.stem}-guardado-{{n}}{d.suffix}')
        d.replace(copia)
        diga(f'o {d.name} que estava ai nao foi o motor que fez: guardei em {copia.name}')


@contextlib.contextmanager
def trocando(pasta, destino, trocar=False):
    """with trocando(projeto, 'saida/x.mp4') as tmp: grave em tmp. Confere antes de comecar e so troca se nada falhou"""
    d = no_projeto(pasta, destino, escrita=True)
    pode_gravar(pasta, d, trocar)
    d.parent.mkdir(parents=True, exist_ok=True)
    with temporario(d) as tmp:
        yield tmp
        publicar(pasta, tmp, d, trocar)


FEITOS = '.motor.json'                                     # numa pasta de quadros, a lista do que o motor pos nela


def _dentro_de(pasta):
    return {f.relative_to(pasta).as_posix(): f for f in Path(pasta).rglob('*') if f.is_symlink() or f.is_file()}


def alheios(pasta, nomes, antiga=False):
    """{caminho: arquivo} do que esta na pasta e o motor nao fez (ou mudou depois). `antiga`: a pasta e do motor, mas de antes da lista"""
    feitos = ler(Path(pasta) / FEITOS, padrao=None)

    def meu(rel, f):
        if rel == FEITOS:
            return True
        if f.is_symlink():
            return False
        return bool(antiga and re.fullmatch(nomes, rel)) if feitos is None else rel in feitos and feitos[rel] == soma(f)
    return {rel: f for rel, f in _dentro_de(pasta).items() if not meu(rel, f)}


@contextlib.contextmanager
def trocando_pasta(destino, nomes, trocar=False, antiga=False):
    """o mesmo de `trocando`, para uma pasta de quadros. `nomes`: a expressao dos caminhos que o motor grava nela. O que a pessoa
    guardou ali com outro nome continua la; arquivo dela com um nome do motor para o comando antes de comecar. De uma pasta `antiga`,
    sem lista, nao da para saber o que e dela: a pasta inteira fica guardada ao lado, em _guardado/."""
    d = sem_link(destino)
    guardar = antiga and d.is_dir() and not (d / FEITOS).exists()
    choque = [rel for rel in alheios(d, nomes, antiga) if re.fullmatch(nomes, rel)]
    if choque and not trocar:
        falhar(f'{d / choque[0]} nao foi o motor que fez (ou foi editado depois), e eu gravaria por cima. Guarde esse arquivo em '
               'outra pasta e rode de novo, ou passe --trocar.')
    d.parent.mkdir(parents=True, exist_ok=True)
    marca = secrets.token_hex(6)
    nova, velha = d.with_name(f'.novo-{marca}'), d.with_name(f'.velho-{marca}')
    nova.mkdir()
    try:
        yield nova
        gravar(nova / FEITOS, {rel: soma(f) for rel, f in _dentro_de(nova).items()})
        for rel, f in alheios(d, nomes, antiga).items():
            if not re.fullmatch(nomes, rel):
                (nova / rel).parent.mkdir(parents=True, exist_ok=True)
                try:
                    os.link(f, nova / rel, follow_symlinks=False)
                except (OSError, NotImplementedError):
                    shutil.copy2(f, nova / rel, follow_symlinks=False)
        if d.exists():
            d.rename(velha)
        try:
            nova.rename(d)
        except OSError:
            if velha.exists():
                velha.rename(d)
            raise
    finally:
        shutil.rmtree(nova, ignore_errors=True)
    if guardar:
        n, base = 1, sem_link(d.with_name('_guardado'))
        while (base / f'{d.name}-{n}').exists():
            n += 1
        base.mkdir(exist_ok=True)
        velha.rename(base / f'{d.name}-{n}')
        diga(f'a pasta {d.name} era de uma versao anterior: guardei a antiga em {base / f"{d.name}-{n}"}. Se nao mexeu nela, pode apagar.')
    shutil.rmtree(velha, ignore_errors=True)


PROPORCOES = {'9:16': (1080, 1920), '16:9': (1920, 1080), '1:1': (1080, 1080), '4:5': (1080, 1350)}


def perfil(pasta):
    """o que o video deve ser (brief.json, campo "perfil"). Sem nada: curto vertical, com voz e legenda."""
    brief = ler(Path(pasta) / 'brief.json', padrao={})
    p = brief.get('perfil') or {}
    prop = p.get('proporcao') or brief.get('proporcao') or '9:16'
    if prop not in PROPORCOES:
        falhar(f'proporcao "{prop}" no brief.json nao vale. Use: {", ".join(PROPORCOES)}')
    d = p.get('duracao')
    alvo = float(brief.get('duracao_alvo') or 0)
    if isinstance(d, (list, tuple)) and len(d) == 2:
        faixa_ = [d[0], d[1]]
    elif d or alvo > 75:
        faixa_ = [round(float(d or alvo) * 0.8, 1), round(float(d or alvo) * 1.2, 1)]
    else:
        faixa_ = [8, 90]
    estrutura = p.get('estrutura') or 'hook-body-cta'
    if estrutura not in ('hook-body-cta', 'livre'):
        falhar('perfil.estrutura no brief.json: use "hook-body-cta" ou "livre"')
    tipos = p.get('tipos_de_cena') or brief.get('tipos_de_cena')
    if not tipos:
        tipos = sorted({b['tipo_cena'] for b in ler(Path(pasta) / 'roteiro.json', padrao={}).get('blocos', []) if isinstance(b, dict) and b.get('tipo_cena')})
    return {'proporcao': prop, 'largura': PROPORCOES[prop][0], 'altura': PROPORCOES[prop][1], 'duracao': faixa_,
            'voz': p.get('voz', True) is not False, 'legenda': p.get('legenda', True) is not False, 'estrutura': estrutura,
            'tipos_de_cena': list(tipos)}


def cor(hexa, alfa=255):
    h = hexa.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alfa)


def luminancia(hexa):
    r, g, b, _ = cor(hexa)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def diga(*a):
    try:
        try:
            print(*a, flush=True)
        except UnicodeEncodeError:              # console que nao tem o caractere (Windows redirecionado): sai com "?"
            cod = sys.stdout.encoding or 'ascii'
            print(*[str(x).encode(cod, 'replace').decode(cod) for x in a], flush=True)
    except BrokenPipeError:
        sys.exit(0)


def sair_com_erro(e):
    print(f'\nERRO: {e}\n', file=sys.stderr)
    sys.exit(1)

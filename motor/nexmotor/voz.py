"""Voz: custo, geracao por API (por parte: hook, body, cta), importacao de audio pronto e sincronizacao
palavra por palavra. A voz e gerada POR PARTE para que uma variacao de hook so pague o hook de novo."""
import base64
import difflib
import functools
import hashlib
import http.client
import io
import itertools
import json
import os
import re
import shutil
import socket
import ssl
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path

from . import aprovacao, arquivos, pago, rede
from .util import (CASA, MOTOR, PARTES, RAIZ, Erro, anotar, diga, do_motor, duracao, falhar, gravar, guardar_editado, ler, norm, palavras_de, perfil,
                   precisa, rodar, rodar_texto, trocando)

VAO = 0.18          # silencio entre hook, body e cta
SR = 48000
MODELO_LOCAL = ('kokoro-v1.0.onnx', 'voices-v1.0.bin')
TEMPOS_REAIS = ('alinhamento', 'whisper', 'palavras')          # o resto e estimativa


# ------------------------------------------------------------------ texto
def falas(rot, parte=None):
    return [b.get('fala', '') for b in (rot['blocos'] if parte is None else blocos_da_parte(rot, parte))]


def partes_de(rot):
    """hook, body e cta. No video longo ("longo": true), os trechos que o roteiro marcou, na ordem.
    Roteiro livre (bloco sem "parte", ou partes fora da ordem hook/body/cta): uma parte so, com todos os blocos na ordem"""
    if rot.get('longo'):
        partes = tuple(dict.fromkeys(b['parte'] for b in rot['blocos']))
        if not all(re.fullmatch(r'[\w-]+', p) for p in partes) or [p for p, _ in itertools.groupby(b['parte'] for b in rot['blocos'])] != list(partes):
            falhar('roteiro.json do video longo: cada "parte" e um nome simples e os blocos dela ficam juntos. Rode de novo o conferir.py da nex-roteiro-longo.')
        return partes
    ordem = [PARTES.index(b['parte']) if b.get('parte') in PARTES else None for b in rot.get('blocos', [])]
    return ('body',) if None in ordem or ordem != sorted(ordem) else PARTES


def parte_do_bloco(rot, bloco):
    partes = partes_de(rot)
    return partes[0] if len(partes) == 1 else bloco['parte']


def blocos_da_parte(rot, parte):
    return [b for b in rot['blocos'] if parte_do_bloco(rot, b) == parte]


def texto_parte(rot, parte=None):
    """o que a voz fala: o roteiro inteiro, ou uma parte dele"""
    return ' '.join(b.get('fala', '') for b in (rot['blocos'] if parte is None else blocos_da_parte(rot, parte))).strip()


def limpo(texto):
    """sem as marcacoes [entre colchetes] (tags de entonacao)"""
    return re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', ' ', texto)).strip()


def assinatura(texto):
    return hashlib.sha1(limpo(texto).encode('utf-8')).hexdigest()[:12]


# um .env que veio junto com o projeto so entrega chaves de API, preferencias e pastas de dados; o arquivo da pasta do
# usuario tambem pode apontar programas (navegador, recortador). Nada de servidor, proxy ou comando vindo do projeto.
CHAVES_ENV = {'ELEVENLABS_API_KEY', 'OPENAI_API_KEY', 'PEXELS_API_KEY', 'PIXABAY_API_KEY', 'ELEVEN_VOICE_ID', 'ELEVEN_STABILITY',
              'ELEVEN_STYLE', 'NEX_OPENAI_VOICE', 'NEX_MODELO_VOZ', 'NEX_OPENAI_INSTRUCOES', 'NEX_IDIOMA', 'NEX_WHISPER',
              'NEX_KOKORO_VEL', 'NEX_KOKORO_DIR', 'NEX_BIBLIOTECA'}
CHAVES_DO_USUARIO = CHAVES_ENV | {'NEX_CHROME', 'NEX_RECORTADOR', 'NEX_KOKORO_PYTHON'}


def carregar_env(pasta=None):
    casa = Path.home() / '.nex-video-gen.env'
    for p in [Path(pasta) / '.env' if pasta else None, Path.cwd() / '.env', casa]:
        if p and p.exists():
            for linha in p.read_text(encoding='utf-8').splitlines():
                if '=' in linha and not linha.strip().startswith('#'):
                    k, v = linha.strip().split('=', 1)
                    if k.strip() in (CHAVES_DO_USUARIO if p == casa else CHAVES_ENV):
                        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# ------------------------------------------------------------------ custo
def provedores_disponiveis(pasta=None):
    carregar_env(pasta)
    disp = {'elevenlabs': bool(os.environ.get('ELEVENLABS_API_KEY')), 'openai': bool(os.environ.get('OPENAI_API_KEY'))}
    disp['kokoro'] = bool(_modelo_local() and _python_local())
    return disp


# ------------------------------------------------------------------ voz local
def _casa_local():
    return CASA / 'voz-local'


def _modelo_local():
    """a pasta com os dois arquivos do modelo, ou None"""
    for d in (os.environ.get('NEX_KOKORO_DIR'), _casa_local() / 'modelo'):
        if d and all((Path(d) / n).exists() for n in MODELO_LOCAL):
            return Path(d)
    return None


def _python_local():
    """o Python que tem a voz local: o que a pessoa apontou, o que o `preparar` criou ou o do proprio motor. None se nenhum tem"""
    casa = _casa_local()
    for p in (os.environ.get('NEX_KOKORO_PYTHON'), casa / 'bin' / 'python', casa / 'Scripts' / 'python.exe', sys.executable):
        if p and Path(p).exists():
            teste = 'import importlib.util as i, sys; sys.exit(not (i.find_spec("kokoro_onnx") and i.find_spec("soundfile")))'
            if rodar_texto([p, '-c', teste]).returncode == 0:
                return str(p)
    return None


def preparar_local():
    """instala a voz gratuita num ambiente so dela, para nao mexer no Python da pessoa"""
    casa = _casa_local()
    py = casa / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    diga(f'instalando a voz local em {casa} ...')
    for cmd, dica in (([sys.executable, '-m', 'venv', casa], 'nao consegui criar o ambiente da voz local. No Ubuntu:  sudo apt install python3-venv'),
                      ([py, '-m', 'pip', 'install', '--quiet', 'kokoro-onnx', 'soundfile'], 'nao consegui baixar a voz local. Confira a internet e rode de novo')):
        r = rodar_texto(cmd)
        if r.returncode:
            falhar(f'{dica}\n{r.stderr[-600:]}')
    if _modelo_local():
        diga('voz local pronta:  nex.py voz <projeto> --opcao kokoro-local --voz pf_dora')
        return
    (casa / 'modelo').mkdir(parents=True, exist_ok=True)
    diga(f'Falta o modelo: baixe {" e ".join(MODELO_LOCAL)} em https://github.com/thewh1teagle/kokoro-onnx/releases e ponha os dois em {casa / "modelo"}')


def _efetiva(op, precos):
    """a opcao como ela vai mesmo para o provedor. NEX_MODELO_VOZ troca o modelo e, com ele, o preco e o que o modelo aceita"""
    outro = os.environ.get('NEX_MODELO_VOZ')
    if not outro or op['provedor'] not in CHAVES:
        return op
    linhas = [o for o in precos['opcoes'] if o.get('modelo') == outro]
    if not linhas:                                                   # fora da tabela: ninguem sabe quanto custa
        return {**op, 'modelo': outro, 'usd_por_1000_caracteres': None}
    return next(({**o, 'id': op['id']} for o in linhas if o['provedor'] == op['provedor']), op)


def _enviado(op, texto):
    """o texto como vai para o provedor, e como ele cobra: as marcacoes [assim] so contam onde o modelo as le"""
    return texto if op.get('aceita_tags') else limpo(texto)


def _em_dinheiro(usd, precos):
    cambio = precos.get('usd_brl')
    return f'US$ {usd:.3f}' + (f' (~R$ {usd * cambio:.2f})' if cambio else '')


def custo(pasta):
    rot = ler(Path(pasta) / 'roteiro.json')
    precos = ler(MOTOR / 'precos.json')
    disp = provedores_disponiveis(pasta)
    por_parte = {p: len(limpo(texto_parte(rot, p))) for p in partes_de(rot)}
    total = sum(por_parte.values())
    palavras = len(palavras_de(texto_parte(rot)))
    cambio = precos.get('usd_brl')
    diga(f'\nRoteiro: {total} caracteres, {palavras} palavras (~{estimar_duracao(rot):.0f}s falados)')
    diga('  ' + ' | '.join(f'{p}: {n} caracteres' for p, n in por_parte.items()))
    diga(f'\nPrecos de tabela conferidos em {precos["conferido_em"]} (confirme na pagina oficial antes de prometer valor):\n')
    linhas = []
    for o in (_efetiva(o, precos) for o in precos['opcoes']):
        if o['usd_por_1000_caracteres'] is None:
            diga(f'  {o["id"]:<22} o modelo {o["modelo"]} (NEX_MODELO_VOZ) nao tem preco em motor/precos.json')
            continue
        usd = sum(len(_enviado(o, texto_parte(rot, p))) for p in por_parte) / 1000 * o['usd_por_1000_caracteres']
        pronto = 'sem custo de API' if o['provedor'] == 'manual' else ('chave configurada' if disp.get(o['provedor']) else 'falta configurar')
        linhas.append({'id': o['id'], 'provedor': o['provedor'], 'modelo': o.get('modelo'), 'usd': round(usd, 4),
                       'brl': round(usd * cambio, 2) if cambio else None, 'pronto': disp.get(o['provedor'], o['provedor'] == 'manual'),
                       'sincronia': o['sincronia'], 'obs': o['obs']})
        valor = 'gratis' if usd == 0 else _em_dinheiro(usd, precos)
        diga(f'  {o["id"]:<22} {valor:<26} {pronto:<18} sincronia: {o["sincronia"]}')
        diga(f'  {"":<22} {o["obs"]}')
    diga('\nCada nova tomada (regerar) custa o mesmo valor de novo. Variar so o hook custa so os caracteres do hook.')
    gravar(Path(pasta) / 'audio' / 'custo.json', {'caracteres': total, 'por_parte': por_parte, 'opcoes': linhas})
    return linhas


# ------------------------------------------------------------------ APIs
class SemResposta(Erro):
    """o pedido pode ter chegado (e sido cobrado) sem que a resposta voltasse"""


def _http(req, quem, timeout=180):
    req.add_header('User-Agent', rede.AGENTE)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors='replace')[:400]
        dica = {401: 'a chave de API esta errada ou vencida', 402: 'acabou o saldo/creditos da conta',
                403: 'a rede deste ambiente bloqueou o acesso, ou a chave nao tem permissao',
                404: 'voz ou modelo nao encontrado: confira o ID', 422: 'a API recusou o texto ou o modelo: confira o nome do modelo',
                429: 'limite de uso atingido: espere um pouco ou veja o plano'}.get(e.code, 'veja a mensagem abaixo')
        recusou = e.code in (400, 401, 402, 403, 404, 413, 415, 422, 429)
        raise (Erro if recusou else SemResposta)(
            f'{quem} respondeu erro {e.code}: {dica}.\n{corpo}\n'
            f'Saida sem API: gere no site e importe com  nex.py audio <projeto> <arquivo>') from None
    except (urllib.error.URLError, TimeoutError, OSError, http.client.HTTPException) as e:
        nao_saiu = isinstance(getattr(e, 'reason', None), (ConnectionRefusedError, socket.gaierror, ssl.SSLCertVerificationError))
        raise (Erro if nao_saiu else SemResposta)(
            f'nao consegui falar com {quem} ({e}). Se voce esta num ambiente de nuvem, a rede pode estar bloqueada.\n'
            f'Saida sem API: rode  nex.py colar <projeto>, gere no site e importe com  nex.py audio <projeto> <arquivo>') from None


def vozes(pasta=None, busca=None):
    carregar_env(pasta)
    chave = os.environ.get('ELEVENLABS_API_KEY')
    if not chave:
        falhar('falta a ELEVENLABS_API_KEY. Ponha  ELEVENLABS_API_KEY=...  num arquivo .env na pasta do projeto.')
    dados = json.loads(_http(urllib.request.Request('https://api.elevenlabs.io/v1/voices', headers={'xi-api-key': chave}), 'a ElevenLabs'))
    out = []
    for v in dados.get('voices', []):
        rot = v.get('labels') or {}
        linha = {'id': v.get('voice_id'), 'nome': v.get('name'), 'genero': rot.get('gender'), 'idade': rot.get('age'),
                 'sotaque': rot.get('accent'), 'idioma': rot.get('language'), 'uso': rot.get('use_case'),
                 'tom': rot.get('description') or rot.get('descriptive')}
        if busca and busca.lower() not in json.dumps(linha, ensure_ascii=False).lower():
            continue
        out.append(linha)
    for v in out:
        diga(f'{v["id"]}  {v["nome"]:<28} {v["genero"] or "-":<8} {v["idade"] or "-":<12} {v["sotaque"] or v["idioma"] or "-":<14} {v["tom"] or ""} / {v["uso"] or ""}')
    diga(f'\n{len(out)} voz(es). Escolha pela persona do briefing e passe o ID em --voz.')
    return out


def _elevenlabs(texto, voz_id, modelo, pasta):
    corpo = json.dumps({'text': texto, 'model_id': modelo, 'voice_settings': {
        'stability': float(os.environ.get('ELEVEN_STABILITY', 0.45)), 'similarity_boost': 0.75,
        'style': float(os.environ.get('ELEVEN_STYLE', 0.3)), 'use_speaker_boost': True}}).encode()
    req = urllib.request.Request(
        f'https://api.elevenlabs.io/v1/text-to-speech/{voz_id}/with-timestamps?output_format=mp3_44100_128',
        data=corpo, headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    d = json.loads(_http(req, 'a ElevenLabs'))
    al = d.get('alignment') or d.get('normalized_alignment') or {}
    ouvidas, atual = [], None
    for ch, a, b in zip(al.get('characters', []), al.get('character_start_times_seconds', []), al.get('character_end_times_seconds', [])):
        if ch.isspace():
            atual = None
        elif atual is None:
            atual = {'p': ch, 'i': a, 'f': b}
            ouvidas.append(atual)
        else:
            atual['p'] += ch
            atual['f'] = b
    return base64.b64decode(d['audio_base64']), '.mp3', ouvidas


def _openai(texto, voz_id, modelo, pasta):
    corpo = {'model': modelo, 'voice': voz_id, 'input': limpo(texto), 'response_format': 'mp3'}
    if os.environ.get('NEX_OPENAI_INSTRUCOES'):
        corpo['instructions'] = os.environ['NEX_OPENAI_INSTRUCOES']
    req = urllib.request.Request('https://api.openai.com/v1/audio/speech', data=json.dumps(corpo).encode(),
                                 headers={'Authorization': 'Bearer ' + os.environ['OPENAI_API_KEY'], 'Content-Type': 'application/json'})
    return _http(req, 'a OpenAI'), '.mp3', None


def _kokoro(texto, voz_id, modelo, pasta):
    modelo, py = _modelo_local(), _python_local()
    if not modelo or not py:
        falhar('a voz local ainda nao esta pronta' + (' (falta o modelo)' if py else '') + '. Rode uma vez:  nex.py preparar --voz-local')
    with arquivos.temporario(Path(pasta) / 'audio' / 'voz-local.wav') as tmp:
        r = rodar_texto([py, RAIZ / 'motores' / 'voz-local' / 'falar.py', modelo, voz_id, os.environ.get('NEX_KOKORO_VEL') or 1.05, tmp], input=limpo(texto))
        if r.returncode or not tmp.stat().st_size:
            falhar(f'a voz local falhou. Confira o nome da voz ("{voz_id}"):\n{r.stderr[-600:]}')
        return tmp.read_bytes(), '.wav', None


MOTORES = {'elevenlabs': _elevenlabs, 'openai': _openai, 'kokoro': _kokoro}
CHAVES = {'elevenlabs': 'ELEVENLABS_API_KEY', 'openai': 'OPENAI_API_KEY'}           # o que nao esta aqui e de graca


def para_wav(origem, destino):
    """48 kHz mono; o destino so muda quando a conversao termina"""
    precisa('ffmpeg')
    with arquivos.temporario(destino) as tmp:
        rodar(['ffmpeg', '-v', 'error', '-y', '-i', origem, '-map', '0:a:0', '-af', 'aresample=async=1:first_pts=0',   # video: mantem o atraso do som
               '-ac', '1', '-ar', SR, '-c:a', 'pcm_s16le', tmp])
        os.replace(tmp, destino)


def _em_wav(dados):
    """o arquivo como o motor grava, byte a byte"""
    f = io.BytesIO()
    with wave.open(f, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(dados)
    return f.getvalue()


def _gravar_wav(destino, dados):
    with arquivos.temporario(destino) as tmp:
        tmp.write_bytes(_em_wav(dados))
        os.replace(tmp, destino)


def _trechos_por_quem(rot, parte):
    """falas seguidas da mesma personagem viram um trecho: [(quem, texto), ...]"""
    out = []
    for b in blocos_da_parte(rot, parte):
        if not b.get('fala', '').strip():
            continue
        quem = b.get('quem') or ''
        if out and out[-1][0] == quem:
            out[-1][1] += ' ' + b['fala'].strip()
        else:
            out.append([quem, b['fala'].strip()])
    return out


def _um_por_vez(fn):
    """duas execucoes no mesmo projeto pagariam a mesma fala duas vezes: a segunda para antes de enviar"""
    @functools.wraps(fn)
    def f(pasta, *a, **k):
        au = arquivos.pasta_de(pasta, 'audio')
        with arquivos.trava(au / '.trava', 'outra geracao ou importacao de voz deste projeto esta rodando. Espere ela terminar.'):
            return fn(Path(pasta), *a, **k)
    return f


def _assinar(op, texto, voz_id):
    return pago.assinar('voz', op['provedor'], op.get('modelo'), texto, voz_id)


def _ja_pago(pasta, sig, usadas):
    """a tomada paga que ainda nao entrou em uso (0 se nao ha), quantas ja podem ter sido cobradas e quantas ficaram sem resposta.
    `usadas`: as tomadas da gravacao que se quer trocar"""
    ja = pago.envios(pasta, sig)
    prontas = [n for n, que in ja.items() if que == 'resposta' and pago.ler(pasta, sig, n, que)]
    n, cobradas = max(prontas, default=0), pago.cobrados(ja)
    return n if n > usadas.get(sig, 0) else 0, len(cobradas), len(set(cobradas) - set(prontas))


def _pedir(op, texto, voz_id, pasta, usadas, autorizadas):
    """((audio, extensao, palavras ouvidas), {assinatura: tomada}) de uma fala. O que ja foi pago (pago.py) nao e cobrado de novo, e so
    sai para o provedor o que o codigo de pagamento autorizou."""
    motor, chave, modelo = MOTORES[op['provedor']], CHAVES.get(op['provedor']), op.get('modelo')
    if not chave:
        return motor(texto, voz_id, modelo, pasta), {}
    sig = _assinar(op, texto, voz_id)
    n = _ja_pago(pasta, sig, usadas)[0]
    if not n:
        if sig not in autorizadas:
            falhar('esta fala nao estava no valor aprovado; nada foi enviado. Rode o comando de novo para ver o preco.')
        n = max(pago.envios(pasta, sig), default=0) + 1
        pago.registrar(pasta, sig, n, {'oque': limpo(texto), 'provedor': op['provedor'], 'modelo': modelo, 'voz': voz_id})
        try:
            dados, ext, ouvidas = motor(texto, voz_id, modelo, pasta)
        except SemResposta:
            raise
        except Erro as e:                                       # recusado, ou nem saiu
            pago.desfecho(pasta, sig, n, 'nao-cobrado', {'motivo': str(e)})
            raise
        except (ValueError, KeyError) as e:
            raise SemResposta(f'a resposta do provedor veio ilegivel ({e!r}). O envio pode ter sido cobrado.') from None
        pago.desfecho(pasta, sig, n, 'resposta', {'ext': ext, 'audio': base64.b64encode(dados).decode(), 'ouvidas': ouvidas})
    d = pago.ler(pasta, sig, n, 'resposta')
    return (base64.b64decode(d['audio']), d['ext'], d['ouvidas']), {sig: n}


def _voz_padrao(op):
    return {'elevenlabs': os.environ.get('ELEVEN_VOICE_ID'), 'openai': os.environ.get('NEX_OPENAI_VOICE') or 'alloy',
            'kokoro': 'pf_dora'}[op['provedor']]


def _voz_efetiva(op, reg, rot, parte, voz_id, vozes):
    """a voz que vai mesmo no pedido: a escolhida agora, a que ja fala neste projeto pela mesma opcao, a do .env ou a padrao do
    provedor. Num dialogo, um JSON com a voz de cada personagem."""
    antes = next((p.get('voz') for p in map(reg['partes'].get, (parte, *PARTES, *reg['partes'])) if p and p.get('opcao') == op['id']), None)
    voz_id = voz_id or (None if vozes else antes) or _voz_padrao(op)
    if voz_id and voz_id[0] == '{':
        voz_id, vozes = _voz_padrao(op), json.loads(voz_id)
    if vozes:
        vozes = {**{b.get('quem') or '': voz_id for b in rot['blocos'] if b.get('fala', '').strip()}, **vozes}
        sem = [q for q in vozes if not vozes[q]]
        if sem:
            falhar(f'falta a voz de "{sem[0]}": passe  --vozes {sem[0]}=<ID>  (uma por personagem).')
        return json.dumps(vozes, sort_keys=True)
    return voz_id or falhar('escolha a voz: rode  nex.py vozes <projeto>  e passe o ID em --voz (ou defina ELEVEN_VOICE_ID no .env).')


def _publicar(au, parte, wav, velho, ouvidas=None, tomada=False):
    """a gravacao pronta toma o lugar da anterior, junto com o alinhamento dela. A anterior fica guardada se e outra tomada da mesma
    fala ou se alguem a editou. Devolve o que se anota dela."""
    alinh, atual = au / f'{parte}.alinh.json', au / f'{parte}.wav'
    antes = arquivos.soma(atual) if atual.exists() else None
    if antes and antes != arquivos.soma(wav) and (tomada or antes != velho.get('sha')):
        copia = au / f'{parte}-{antes[:8]}.wav'
        shutil.copy2(atual, copia)
        diga(f'  {parte}: a gravacao anterior fica em {copia} (para voltar: nex.py audio <projeto> <esse arquivo> --parte {parte})')
    alinh.unlink(missing_ok=True)
    os.replace(wav, atual)
    if ouvidas:
        gravar(alinh, [w for w in ouvidas if not re.fullmatch(r'\[.*\]', w['p'])])
    return {'dur': round(duracao(atual), 3), 'sha': arquivos.soma(atual)}


VOZ_EDITADA = ('audio/voz.wav foi editado ou importado inteiro, e o motor o refaria a partir das partes. Nada foi gasto nem trocado. '
               'Para refazer mesmo assim, rode com  --trocar  (a versao de agora fica guardada ao lado).')


def _voz_editada(pasta):
    """o voz.wav e outro que nao a juncao das partes? (gravacao inteira importada, ou limpa em outro programa)"""
    wav = pasta / 'audio' / 'voz.wav'
    if not wav.exists():
        return False
    if do_motor(pasta, wav) is None:                                 # projeto de antes da anotacao: compara com as partes
        try:
            igual = ler(pasta / 'audio' / 'partes.json', padrao={}).get('modo') == 'partes' and _em_wav(_emendar(pasta)[0]) == wav.read_bytes()
        except (Erro, wave.Error, EOFError):
            igual = False
        if igual:
            anotar(pasta, wav)
    return not do_motor(pasta, wav)


def _trechos(op, rot, x):
    """[(texto enviado, voz)] de uma parte: um so, ou um por personagem"""
    elenco = json.loads(x['voz']) if x['voz'][0] == '{' else None
    falado = _trechos_por_quem(rot, x['parte']) if elenco else [('', texto_parte(rot, x['parte']))]
    return [(_enviado(op, tx), elenco[quem] if elenco else x['voz']) for quem, tx in falado]


def _codigo(pasta, op, conta, usd):
    """vale para este projeto e para esta conta: cada fala que sera cobrada (com o que ja saiu dela), o preco e o total. Mudou algo, e outro"""
    return pago.assinar(str(pasta.resolve()), op['usd_por_1000_caracteres'], conta, round(usd, 6))[:8]


def _autorizar(pasta, op, precos, fazer, aberto, reenviar, pagar):
    """({assinatura: caracteres} do que pode sair, pedido a anotar), ou (None, orcamento) quando falta o sim da pessoa. Nada sai daqui."""
    sigs = {_assinar(op, *t): (len(t[0]), x['usadas'], t[0]) for x in fazer for t in x['trechos']}
    situacao = {s: _ja_pago(pasta, s, usadas) for s, (_n, usadas, _t) in sigs.items()}
    comprar = {s: n for s, (n, _u, _t) in sigs.items() if not situacao[s][0]}
    if not comprar:
        return {}, None
    duvida = next((sigs[s][2] for s in comprar if situacao[s][2]), None)
    if duvida and not reenviar:
        falhar(f'um envio de "{limpo(duvida)[:60]}" ficou sem resposta e pode ter sido cobrado. Nao reenvio sozinho. '
               f'Olhe o historico no site do provedor: se o audio esta la, baixe e importe com  nex.py audio <projeto> '
               f'<arquivo> --parte <parte>. Para enviar e pagar de novo, rode com  --reenviar')
    chave = CHAVES[op['provedor']]
    if not os.environ.get(chave):
        falhar(f'falta a {chave} (arquivo .env na pasta do projeto).')
    motivo = aprovacao.roteiro(pasta, so_a_fala=True)
    if motivo:
        falhar(f'voz paga so depois do roteiro aprovado: {motivo}')
    if op['usd_por_1000_caracteres'] is None:
        falhar(f'nao sei quanto custa o modelo {op["modelo"]} (NEX_MODELO_VOZ). Ponha o preco dele em motor/precos.json ou apague essa variavel.')
    usd = sum(comprar.values()) / 1000 * op['usd_por_1000_caracteres']
    conta = {s: [n, *situacao[s][1:]] for s, n in comprar.items()}   # caracteres, quantas ja podem ter sido cobradas, quantas sem resposta
    preco = op['usd_por_1000_caracteres']
    if aberto and aberto.get('preco') == preco and all(aberto['conta'].get(s) == c for s, c in conta.items()):
        pedido = aberto                                              # so o resto da conta que a pessoa ja aprovou, no mesmo preco: o mesmo codigo
    else:                                                            # outra conta, outro sim; o que ja saiu neste pedido continua feito
        pedido = {'codigo': _codigo(pasta, op, conta, usd), 'preco': preco, 'conta': conta, 'feitas': aberto.get('feitas', []),
                  'partes': {**aberto.get('partes', {}), **{x['parte']: x['falas'] for x in fazer}}}
    if pagar == pedido['codigo']:
        return comprar, pedido
    diga('Voz a pagar (nada foi enviado ainda):')
    for x in fazer:
        diga(f'  {x["parte"]}: "{limpo(x["trechos"][0][0])[:70]}..." voz {x["voz"]}')
    diga(f'  {op["id"]}, modelo {op["modelo"]}: {sum(comprar.values())} caracteres, {_em_dinheiro(usd, precos)} pela tabela')
    if duvida:
        diga('  ATENCAO: um envio anterior ficou sem resposta e pode ter sido cobrado; este paga outra vez.')
    if pagar:
        falhar(f'o codigo {pagar} nao vale mais: mudou o texto, a voz, o modelo ou o preco, ou ele ja foi usado. Nada foi enviado. '
               f'Mostre o valor acima a pessoa; com o sim dela, repita com  --pagar {pedido["codigo"]}')
    diga(f'Mostre este valor a pessoa. Com o sim dela, repita o comando com  --pagar {pedido["codigo"]}')
    return None, {'codigo': pedido['codigo'], 'usd': usd}


@_um_por_vez
def gerar(pasta, opcao, voz_id=None, so=None, vozes=None, reenviar=False, pagar=None, trocar=False):
    """gera a voz por API, uma parte por vez. 'opcao' e um id do precos.json. 'so' limita as partes (ex.: ['hook']).
    'vozes' = {'voce': id, 'ia': id}: uma voz por personagem (campo `quem` dos blocos), para videos de dialogo.
    'reenviar' pede de novo: o que ficou sem resposta e, se a parte pronta foi citada em 'so', outra tomada dela.
    Voz paga tem dois passos: sem 'pagar', mostra o preco e um codigo e nao envia nada; com o codigo, envia exatamente aquilo."""
    carregar_env(pasta)
    rot, precos = ler(pasta / 'roteiro.json'), ler(MOTOR / 'precos.json')
    op = next((o for o in precos['opcoes'] if o['id'] == opcao), None)
    if not op or op['provedor'] not in MOTORES:
        falhar(f'opcao de voz "{opcao}" nao existe. Opcoes por API: ' + ', '.join(o['id'] for o in precos['opcoes'] if o['provedor'] in MOTORES))
    precisa('ffmpeg', 'ffprobe')                                     # antes de pagar
    op, au = _efetiva(op, precos), pasta / 'audio'
    reg, itens = _registro(au), []
    for parte in partes_de(rot):
        texto = texto_parte(rot, parte)
        if not texto or (so and parte not in so):
            continue
        velho, marca = reg['partes'].get(parte, {}), _voz_efetiva(op, reg, rot, parte, voz_id, vozes)
        novo = {'texto': assinatura(texto), 'opcao': opcao, 'voz': marca}
        pronto = (au / f'{parte}.wav').exists() and novo == {k: velho.get(k) or _voz_padrao(op) for k in novo}      # sem voz anotada, foi a padrao
        x = {'parte': parte, 'voz': marca, 'novo': novo, 'velho': velho, 'pronto': pronto, 'usadas': velho.get('tomadas', {}) if pronto else {},
             'texto': limpo(texto)}
        x['trechos'] = _trechos(op, rot, x)
        itens.append({**x, 'falas': [_assinar(op, *t) for t in x['trechos']]})
    aberto = reg.get('pedido') or {}                                 # um pagamento que parou no meio: as partes feitas nao se pedem de novo
    feitas = [x['parte'] for x in itens if x['parte'] in aberto.get('feitas', []) and aberto['partes'][x['parte']] == x['falas']]
    if len(feitas) == len(itens):                                    # so pediu o que ja saiu: quer outra tomada, e outro pedido
        aberto, feitas = {}, []
    fazer = []
    for x in itens:
        if x['parte'] in feitas:
            diga(f'  {x["parte"]}: ja saiu neste pedido, nao pago de novo')
        elif x['pronto'] and not (so and reenviar):
            diga(f'  {x["parte"]}: ja esta pronto, nao gerei de novo (nao gastou nada). Para pagar outra tomada:  --so {x["parte"]} --reenviar')
        else:
            fazer.append(x)
    editada = _voz_editada(pasta)
    if editada and not trocar:
        if fazer:
            falhar(VOZ_EDITADA)
        diga('  mantive o audio/voz.wav, que foi editado ou importado inteiro. Para refaze-lo a partir das partes:  --trocar')
        return reg
    pode, pedido = _autorizar(pasta, op, precos, fazer, aberto, reenviar, pagar) if op['provedor'] in CHAVES else ({}, None)
    if pode is None:
        return pedido
    if pedido:
        reg['pedido'] = pedido
        gravar(au / 'partes.json', reg)
    for x in fazer:
        if ler(pasta / 'roteiro.json') != rot:
            falhar(f'o roteiro mudou durante a geracao: parei antes de enviar "{x["parte"]}". Rode de novo.')
        parte, wav = x['parte'], au / f'{x["parte"]}.wav'
        pcm, ouvidas, pos, tomadas = [], [], 0.0, {}
        for tx, fala_com in x['trechos']:
            (dados, ext, ouv), tomada = _pedir(op, tx, fala_com, pasta, x['usadas'], pode)
            tomadas.update(tomada)
            with arquivos.temporario(au / f'bruto{ext}') as bruto, arquivos.temporario(wav) as tmp:
                bruto.write_bytes(dados)
                para_wav(bruto, tmp)
                trecho = arquivos.ler_wav(tmp)
            if pcm:
                pcm.append(b'\x00\x00' * int(VAO * SR)); pos += VAO      # respiro na troca de quem fala
            ouvidas = None if ouv is None or ouvidas is None else ouvidas + [
                {'p': o['p'], 'i': round(o['i'] + pos, 3), 'f': round(o['f'] + pos, 3)} for o in ouv]
            pcm.append(trecho); pos += len(trecho) / 2 / SR
        with arquivos.temporario(wav) as tmp:                           # so com todos os trechos a gravacao anterior sai
            _gravar_wav(tmp, b''.join(pcm))
            reg['partes'][parte] = dict(x['novo'], tomadas=tomadas, caracteres=len(x['texto']), **_publicar(au, parte, tmp, x['velho'], ouvidas, x['pronto']))
        if reg.get('pedido'):
            reg['pedido']['partes'][parte] = x['falas']
            reg['pedido']['feitas'].append(parte)
        gravar(au / 'partes.json', reg)                              # parte pronta fica registrada ja
        diga(f'  {parte}: {len(x["texto"])} caracteres -> {reg["partes"][parte]["dur"]:.1f}s (voz {x["voz"]})')
    juntar(pasta, trocar)
    reg = ler(au / 'partes.json')
    pedido = reg.get('pedido')
    if pedido and set(pedido['partes']) <= set(pedido['feitas']):     # terminou: outra tomada agora e outro pedido
        del reg['pedido']
        gravar(au / 'partes.json', reg)
    return reg


def sem_voz(pasta, rot):
    """as partes do roteiro longo que ainda nao tem gravacao: a amostra sai com as que ja tem"""
    if not rot.get('longo') or ler(pasta / 'audio' / 'partes.json', padrao={}).get('modo') != 'partes':
        return []
    return [p for p in partes_de(rot) if texto_parte(rot, p) and not (pasta / 'audio' / f'{p}.wav').exists()]


def _registro(au):
    reg = ler(au / 'partes.json', padrao={})
    return reg if reg.get('modo') == 'partes' else {'modo': 'partes', 'partes': {}}


@_um_por_vez
def importar(pasta, arquivo, parte=None, trocar=False):
    """traz um audio pronto (gravado pelo usuario ou baixado da ElevenLabs). Inteiro, ou de uma parte so."""
    arquivo, au = Path(arquivo), pasta / 'audio'
    if not arquivo.exists():
        falhar(f'nao achei o audio: {arquivo}')
    rot = ler(pasta / 'roteiro.json')
    if parte:
        if parte not in partes_de(rot):
            falhar(f'parte "{parte}" nao vale neste roteiro. Use: {", ".join(partes_de(rot))} (ou o audio inteiro, sem --parte)')
        if _voz_editada(pasta) and not trocar:
            falhar(VOZ_EDITADA)
        reg = _registro(au)
        with arquivos.temporario(au / f'{parte}.wav') as tmp:
            para_wav(arquivo, tmp)
            reg['partes'][parte] = {'texto': assinatura(texto_parte(rot, parte)), 'opcao': 'importado', 'voz': None,
                                    **_publicar(au, parte, tmp, reg['partes'].get(parte, {}))}
        gravar(au / 'partes.json', reg)
        faltam = [p for p in partes_de(rot) if texto_parte(rot, p) and not (au / f'{p}.wav').exists()]
        if faltam and not rot.get('longo'):
            diga(f'importei {parte}. Ainda falta(m): {", ".join(faltam)}')
        else:
            juntar(pasta, trocar)
        return
    wav, antes = au / 'voz.wav', ler(au / 'partes.json', padrao={})
    with arquivos.temporario(wav) as tmp:
        para_wav(arquivo, tmp)
        if _voz_editada(pasta) and arquivos.soma(wav) not in (antes.get('sha'), arquivos.soma(tmp)):       # editada aqui: so existe aqui
            guardar_editado(pasta, wav)
        os.replace(tmp, wav)
    gravar(au / 'partes.json', {'modo': 'inteiro', 'texto': assinatura(texto_parte(rot)), 'dur': round(duracao(wav), 3), 'sha': arquivos.soma(wav)})
    dur, est = duracao(au / 'voz.wav'), estimar_duracao(rot)
    diga(f'audio importado: {dur:.1f}s (o roteiro previa ~{est:.0f}s)')
    if dur < est * 0.6 or dur > est * 1.6:
        diga('AVISO: a duracao esta bem diferente do previsto. Confira se e o audio certo e se o roteiro inteiro foi falado.')


def separar(pasta, nova):
    """a gravacao importada inteira vira hook.wav, body.wav e cta.wav no projeto `nova`: a variacao so precisa da parte que mudou"""
    rot, tp, wav = ler(pasta / 'roteiro.json'), ler(pasta / 'tempos.json', padrao={}), pasta / 'audio' / 'voz.wav'
    if tp.get('qualidade') not in TEMPOS_REAIS or tp.get('voz_sha') != arquivos.soma(wav) or situacao_audio(pasta)[1]:
        falhar('ela nao esta sincronizada palavra por palavra')
    dur, blocos, partes = duracao(wav), list(zip(rot['blocos'], tp['blocos'])), [p for p in partes_de(rot) if texto_parte(rot, p)]
    mudos, pontas = silencios(wav, dur), [0.0]
    for par in zip(partes, partes[1:]):
        a, b = emenda(blocos, *par, mudos)
        meio = (a + b) / 2
        pontas += [max(a, meio - VAO / 2), min(b, meio + VAO / 2)]            # `juntar` devolve o respiro
    dados, reg = arquivos.ler_wav(wav), {'modo': 'partes', 'partes': {}}
    for parte, a, b in zip(partes, pontas[::2], [*pontas[1::2], dur]):
        _gravar_wav(nova / 'audio' / f'{parte}.wav', dados[int(a * SR) * 2:int(b * SR) * 2])
        gravar(nova / 'audio' / f'{parte}.alinh.json', [dict(w, i=round(max(w['i'] - a, 0), 3), f=round(w['f'] - a, 3))
                                                        for x, t in blocos if parte_do_bloco(rot, x) == parte for w in t['palavras']])
        reg['partes'][parte] = {'texto': assinatura(texto_parte(rot, parte)), 'opcao': 'importado', 'voz': None, 'dur': round(b - a, 3)}
    gravar(nova / 'audio' / 'partes.json', reg)
    (nova / 'audio' / 'voz.wav').unlink(missing_ok=True)                      # era copia da inteira; agora a voz e a soma das partes
    juntar(nova)


def _emendar(pasta):
    """(amostras, inicio de cada parte, segundos) das gravacoes das partes, uma depois da outra"""
    au, rot = pasta / 'audio', ler(pasta / 'roteiro.json')
    quadros, pos, usadas, faltam = [], 0.0, {}, sem_voz(pasta, rot)
    for parte in partes_de(rot):
        if not texto_parte(rot, parte) or parte in faltam:
            continue
        arq = au / f'{parte}.wav'
        if not arq.exists():
            falhar(f'falta o audio da parte "{parte}" ({arq.name}). Gere ou importe essa parte.')
        with wave.open(str(arq), 'rb') as w:
            if w.getframerate() != SR or w.getnchannels() != 1 or w.getsampwidth() != 2:
                falhar(f'{arq.name} nao esta em 48 kHz mono. Importe de novo com  nex.py audio <projeto> <arquivo> --parte {parte}')
            dados = arquivos.ler_wav(arq)
        if quadros:
            vao = float((rot.get('pausas') or {}).get(list(usadas)[-1], VAO))
            quadros.append(b'\x00\x00' * int(vao * SR))
            pos += vao
        usadas[parte] = round(pos, 3)
        quadros.append(dados)
        pos += len(dados) / 2 / SR
    if not quadros:
        falhar('o roteiro nao tem fala para montar a voz; o voz.wav anterior foi mantido.')
    return b''.join(quadros), usadas, pos


def juntar(pasta, trocar=False):
    """hook.wav + body.wav + cta.wav -> voz.wav, com um respiro entre as partes (ou a pausa que o roteiro longo marcou)"""
    pasta = Path(pasta)
    au = pasta / 'audio'
    amostras, usadas, pos = _emendar(pasta)
    if _voz_editada(pasta):
        if not trocar:
            falhar(VOZ_EDITADA)
        guardar_editado(pasta, au / 'voz.wav')
    with trocando(pasta, au / 'voz.wav') as tmp:
        _gravar_wav(tmp, amostras)
    reg = ler(au / 'partes.json')
    reg['inicios'] = usadas
    reg['dur'] = round(pos, 3)
    from .vozestudio import ja_pronta
    reg['estudio'] = all(ja_pronta(au / f'{p}.wav') for p in usadas)          # todas vieram do  nex voz-estudio: a mixagem nao trata outra vez
    gravar(au / 'partes.json', reg)
    diga(f'voz.wav montado: {pos:.1f}s ({", ".join(usadas)})')
    faltam = sem_voz(pasta, ler(pasta / 'roteiro.json'))
    if faltam:
        diga(f'ainda sem voz: {", ".join(faltam)}. Sincronize assim mesmo: a previa e a amostra saem com o que ja tem; o video inteiro espera todas.')


def situacao_audio(pasta):
    """devolve (tem_audio, lista de problemas) comparando o audio com o texto atual do roteiro"""
    pasta = Path(pasta)
    au = pasta / 'audio'
    if not (au / 'voz.wav').exists():
        return False, []
    rot = ler(pasta / 'roteiro.json', padrao={'blocos': []})
    reg = ler(au / 'partes.json', padrao={})
    prob = []
    if reg.get('modo') == 'inteiro':
        if reg.get('texto') != assinatura(texto_parte(rot)):
            prob.append('o texto do roteiro mudou depois que o audio foi importado: o audio esta desatualizado')
    else:
        faltam = sem_voz(pasta, rot)
        for parte in partes_de(rot):
            tx = texto_parte(rot, parte)
            if tx and parte not in faltam and reg.get('partes', {}).get(parte, {}).get('texto') != assinatura(tx):
                prob.append(f'o texto do {parte} mudou depois do audio: regere so essa parte')
    return True, prob


# ------------------------------------------------------------------ tempos
RITMO = 0.85        # medido em pt-BR: voz neural local ~0,8 da conta crua (3,2 palavras/s), vozes do Mac ~1,0 (2,5)


def estimar_palavra(p):
    letras = len(norm(p)) or 2
    return (0.085 + 0.062 * letras) * RITMO


def pausa_depois(p):
    return (0.30 if p[-1:] in '.!?…' else 0.13 if p[-1:] in ',;:' else 0.0) * RITMO


def estimar_duracao(rot):
    return sum(estimar_palavra(p) + pausa_depois(p) for p in palavras_de(texto_parte(rot)))


def tempos_estimados(tokens, t0=0.0):
    out, t = [], t0
    for p in tokens:
        d = estimar_palavra(p)
        out.append({'p': p, 'i': round(t, 3), 'f': round(t + d, 3)})
        t += d + pausa_depois(p)
    return out


def silencios(f, dur, filtro='noise=-45dB:d=0.05'):
    """[(inicio, fim)] de cada trecho mudo, pelo silencedetect do ffmpeg"""
    r = rodar(['ffmpeg', '-v', 'info', '-i', f, '-vn', '-af', f'silencedetect={filtro}', '-f', 'null', '-'],
              verificar=False).stderr.decode(errors='replace')
    ini, fim = ([float(x) for x in re.findall(rf'silence_{p}: (-?[\d.]+)', r)] for p in ('start', 'end'))
    return list(zip(ini, fim + [dur] * (len(ini) - len(fim))))


def emenda(blocos, antes, depois, mudos):
    """(inicio, fim) da pausa entre a ultima palavra de `antes` e a primeira de `depois`. Dentro dela vale o maior silencio
    de verdade, porque o fim de uma palavra costuma soar um pouco alem do horario anotado."""
    palavras = {parte: [w for b, t in blocos if b['parte'] == parte for w in t.get('palavras', [])] for parte in (antes, depois)}
    if not all(palavras.values()):
        falhar(f'corte recusado: {antes} ou {depois} esta sem o tempo de cada palavra. Sincronize de novo.')
    ultima = max(palavras[antes], key=lambda w: w['f'])
    primeira = min(palavras[depois], key=lambda w: w['i'])
    ruins = [w['p'] for w in (ultima, palavras[antes][-1]) if 'f' in w.get('est', '')] + \
        [w['p'] for w in (primeira, palavras[depois][0]) if 'i' in w.get('est', '')]
    if ruins:
        falhar(f'corte recusado: o horario de "{ruins[0]}", na emenda {antes}/{depois}, foi estimado. Complete o inicio e o '
               f'fim dessa palavra nos tempos (ou use a voz com alinhamento), sincronize e renderize de novo.')
    fim, ini = ultima['f'], primeira['i']
    if ini - fim < 0.06 - 1e-9:
        falhar(f'corte recusado: nao ha pausa de 60 ms entre {antes} e {depois} ({(ini - fim) * 1000:.0f} ms). '
               f'Grave ou gere a voz com uma respiracao ali e renderize de novo.')
    return max(((max(a, fim), min(b, ini)) for a, b in mudos if min(b, ini) - max(a, fim) > 0.02),
               key=lambda s: s[1] - s[0], default=(fim, ini))


def trechos_com_som(arquivo):
    """[(inicio, fim)] do que nao e silencio; vazio se o audio for mudo"""
    dur = duracao(arquivo)
    sil = silencios(arquivo, dur, 'noise=-34dB:d=0.16')
    fala, pos = [], 0.0
    for a, b in sil:
        if a - pos > 0.05:
            fala.append((max(pos, 0.0), a))
        pos = b
    if dur - pos > 0.05:
        fala.append((pos, dur))
    return fala


def trechos_de_fala(arquivo):
    """onde ha voz no audio (o resto e silencio)"""
    return trechos_com_som(arquivo) or [(0.0, duracao(arquivo))]


def tempos_por_silencio(tokens, arquivo):
    """sem alinhamento de verdade: espalha as palavras pelos trechos com voz, pelo tamanho de cada palavra"""
    fala = trechos_de_fala(arquivo)
    total_fala = sum(b - a for a, b in fala)
    pesos = [estimar_palavra(p) for p in tokens]
    k = total_fala / (sum(pesos) or 1)

    def no_audio(x):                     # posicao x (em segundos de fala) -> tempo no arquivo
        for a, b in fala:
            if x <= b - a + 1e-6:
                return a + x
            x -= b - a
        return fala[-1][1]

    out, pos = [], 0.0
    for p, w in zip(tokens, pesos):
        out.append({'p': p, 'i': round(no_audio(pos), 3), 'f': round(no_audio(pos + w * k), 3)})
        pos += w * k
    return out


def casar(tokens, ouvidas):
    """da a cada palavra do roteiro o tempo da palavra ouvida correspondente; o que nao casar e interpolado"""
    if not ouvidas:
        return None
    a, b = [norm(x) for x in tokens], [norm(x['p']) for x in ouvidas]
    tempos = [None] * len(tokens)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            o = ouvidas[blk.b + k]
            tempos[blk.a + k] = (o['i'], o['f'], o.get('est', ''))
    if sum(x is not None for x in tempos) < len(tokens) * 0.5:
        return None
    fim_total = ouvidas[-1]['f']
    i = 0
    while i < len(tokens):
        if tempos[i] is None:
            j = i
            while j < len(tokens) and tempos[j] is None:
                j += 1
            ini = tempos[i - 1][1] if i else ouvidas[0]['i']
            fim = tempos[j][0] if j < len(tokens) else fim_total
            passo = max(fim - ini, 0.01) / (j - i)
            for k in range(i, j):
                tempos[k] = (ini + passo * (k - i), ini + passo * (k - i + 1), 'if')
            i = j
        else:
            i += 1
    out, ant = [], 0.0
    for p, (x, y, est) in zip(tokens, tempos):
        if x < ant:
            x, est = ant, est + 'i'
        if y < x + 0.04:
            y, est = x + 0.04, est + 'f'
        out.append({'p': p, 'i': round(x, 3), 'f': round(y, 3), **({'est': est} if est else {})})
        ant = x
    return out


def audio_16k(arquivo):
    """som em 16 kHz mono pelo ffmpeg: o leitor do faster-whisper quebra com PyAV novo (metadata_errors)"""
    import subprocess

    import numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(arquivo), '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                       capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError('o ffmpeg nao leu o audio: ' + r.stderr.decode('utf-8', 'replace')[-300:])
    return np.frombuffer(r.stdout, np.float32)


def ouvir_whisper(arquivo):
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    try:
        modelo = WhisperModel(os.environ.get('NEX_WHISPER', 'small'), compute_type='int8')
        segs, _ = modelo.transcribe(audio_16k(arquivo), language=os.environ.get('NEX_IDIOMA', 'pt'), word_timestamps=True)
        return [{'p': w.word.strip(), 'i': float(w.start), 'f': float(w.end)} for s in segs for w in (s.words or []) if w.word.strip()]
    except Exception as e:
        diga(f'AVISO: o whisper falhou ({e}); usando estimativa.')
        return None


def ouvir(arquivo):
    """a transcricao fica ao lado do audio (hook.ouvido.json) e so e refeita quando ele muda"""
    arquivo = Path(arquivo)
    guardado, soma = arquivo.with_suffix('.ouvido.json'), arquivos.soma(arquivo)
    velho = ler(guardado, padrao={})
    if velho.get('voz_sha') == soma:
        return velho['palavras']
    ouvidas = ouvir_whisper(arquivo)
    if ouvidas is not None:
        gravar(guardado, {'voz_sha': soma, 'palavras': ouvidas})
    return ouvidas


def trocas(esperado, ouvido):
    """as palavras que nao foram entendidas: [{t, esperado, ouvido}]. esperado: [(palavra, segundo)]; ouvido: [palavra].
    Plural, palavra colada ou separada e numero em algarismo nao contam."""
    juntas = []                                              # o transcritor escreve "sete reais" como "R" e "$7": vira um numero so
    for p in ouvido:
        if juntas and (p.strip().startswith('$') or juntas[-1].endswith('$')):
            juntas[-1] += p
        else:
            juntas.append(p.strip())
    ouvido = juntas
    A, B, out = [norm(p) for p, _ in esperado], [norm(p) for p in ouvido], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == 'equal' or i1 == i2:
            continue
        pares = [(i, i + 1, j1 + i - i1, j1 + i - i1 + 1) for i in range(i1, i2)] if i2 - i1 == j2 - j1 else [(i1, i2, j1, j2)]
        for a0, a1, b0, b1 in pares:
            a, b = ''.join(A[a0:a1]), ''.join(B[b0:b1])
            if max(len(a), len(b)) > 2 and a and not re.search(r'\d', a + b) and difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() < .8:
                out.append({'t': esperado[a0][1], 'esperado': ' '.join(p for p, _ in esperado[a0:a1]), 'ouvido': ' '.join(ouvido[b0:b1])})
    return out


def _conferir_fala(palavras, ouvidas):
    if ouvidas is None:
        diga('nao conferi se a voz disse tudo certo: falta o faster-whisper (pip install faster-whisper). Ouca o audio inteiro antes de seguir.')
        return
    erradas = trocas([(w['p'], w['i']) for w in palavras], [o['p'] for o in ouvidas])
    if not erradas:
        diga('voz conferida: todas as palavras do roteiro foram entendidas.')
        return
    diga(f'AVISO: {len(erradas)} trecho(s) da voz que a transcricao nao entendeu. Ouca nestes segundos:')
    for d in erradas[:12]:
        diga(f'  {d["t"]:.1f}s: o roteiro diz "{d["esperado"]}", ' + (f'ouvi "{d["ouvido"]}"' if d['ouvido'] else 'nao ouvi nada'))
    diga('Se soar errado, escreva a palavra na fala do jeito que se le e refaca so aquela parte (voz paga: pergunte antes).')


def ler_palavras_externas(arquivo):
    """aceita [{p,i,f}], [{w,s,e}], [{word,start,end}], [{texto,de,ate}] (o palavras.json da nex-pessoa) ou o JSON do whisper (segments[].words[])"""
    d = ler(arquivo)
    if isinstance(d, dict):                      # tempos.json do motor: blocos[].palavras
        d = d.get('words') or [w for s in d.get('segments', []) or d.get('blocos', []) for w in s.get('words') or s.get('palavras', [])]
    out = []
    for w in d or []:
        p = w.get('p') or w.get('w') or w.get('word') or w.get('text') or w.get('texto')
        i = w.get('i', w.get('s', w.get('start', w.get('de'))))
        f = w.get('f', w.get('e', w.get('end', w.get('ate'))))
        if p is not None and i is not None:
            out.append({'p': str(p).strip(), 'i': float(i), 'f': float(f if f is not None else float(i) + 0.2),
                        **({'est': 'f'} if f is None else {})})
    if not out:
        falhar(f'nao entendi o formato de {arquivo}. Esperado: lista de palavras com inicio e fim em segundos.')
    return out


def _segmento(tokens, wav, alinh=None, externas=None):
    """tempos das palavras de um arquivo de audio, do melhor metodo disponivel para o pior"""
    for nome, ouvidas in (('palavras', externas), ('alinhamento', alinh)):
        if ouvidas:
            r = casar(tokens, ouvidas)
            if r:
                return r, nome
    ouv = ouvir(wav)
    if ouv:
        r = casar(tokens, ouv)
        if r:
            return r, 'whisper'
    return tempos_por_silencio(tokens, wav), 'estimado'


def a_sincronizada(pasta):
    """a assinatura do voz.wav que vai para o video (None sem voz). Para, se ele nao e o da ultima sincronizacao"""
    pasta = Path(pasta)
    wav = pasta / 'audio' / 'voz.wav'
    agora = arquivos.soma(wav) if wav.exists() else None
    if ler(pasta / 'tempos.json', padrao={}).get('voz_sha') not in (None, agora):
        falhar('a voz mudou depois da sincronizacao: a imagem sairia nos tempos da gravacao antiga. Rode de novo:  nex.py sincronizar <projeto>')
    return agora


def sincronizar(pasta, estimar=False, palavras=None, quieto=False, aproximado=False):
    """escreve tempos.json: o inicio e o fim de cada bloco e de cada palavra"""
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    au = pasta / 'audio'
    blocos = rot['blocos']
    tk_bloco = [palavras_de(b.get('fala', '')) for b in blocos]
    vazios = [i + 1 for i, t in enumerate(tk_bloco) if not t]
    if vazios and perfil(pasta)['voz']:
        falhar(f'bloco(s) {vazios} sem fala. Todo bloco precisa de uma "fala" (o que a voz diz).')
    qualidades, voz_sha, ouvidas = [], None, []
    if vazios:                                   # video sem voz: cada bloco dura o seu "dur" (3 s se nao disser)
        out, t = [], 0.0
        for b in blocos:
            d = float(b.get('dur') or 3)
            out.append({'inicio': round(t, 3), 'fim': round(t + d, 3), 'palavras': []})
            t += d
        gravar(pasta / 'tempos.json', {'duracao': round(t, 3), 'qualidade': 'sem-voz', 'voz_sha': None, 'blocos': out})
        if not quieto:
            diga(f'tempos.json: {len(out)} blocos, {t:.1f}s, sem voz (tempo de cada bloco pelo campo "dur")')
        return 'sem-voz'
    if estimar or not (au / 'voz.wav').exists():
        if not estimar:
            falhar('nao ha audio/voz.wav. Gere ou importe a voz, ou rode com --estimar para uma previa sem voz.')
        todas = tempos_estimados([p for t in tk_bloco for p in t], 0.15)
        dur, qualidades = todas[-1]['f'], ['estimado-sem-voz']
    else:
        precisa('ffmpeg', 'ffprobe')
        _tem, prob = situacao_audio(pasta)
        if prob:
            falhar('o audio nao bate com o roteiro atual: ' + '; '.join(prob) + '. Regere/importe o audio antes de sincronizar.')
        reg = ler(au / 'partes.json', padrao={'modo': 'inteiro'})
        mudas = sem_voz(pasta, rot)                                     # video longo: os blocos sem voz ficam sem palavras
        tk_bloco = [[] if parte_do_bloco(rot, b) in mudas else t for b, t in zip(blocos, tk_bloco)]
        ext = ler_palavras_externas(palavras) if palavras else None
        voz_sha = arquivos.soma(au / 'voz.wav')                         # o render e o corte conferem se a voz ainda e esta
        dur = duracao(au / 'voz.wav')
        editada = reg.get('modo') == 'partes' and not ext and _voz_editada(pasta)       # os tempos das partes sao da gravacao anterior
        if reg.get('modo') == 'partes' and not ext and not editada:
            todas = []
            for parte in partes_de(rot):
                toks = [p for b in blocos_da_parte(rot, parte) for p in palavras_de(b.get('fala', ''))]
                if not toks or parte in mudas:
                    continue
                if (reg['partes'].get(parte) or {}).get('sha') not in (None, arquivos.soma(au / f'{parte}.wav')):
                    falhar(f'audio/{parte}.wav foi editado, mas o voz.wav ainda tem a gravacao anterior dessa parte. Para usar a nova:  '
                           f'nex.py audio <projeto> {au / parte}.wav --parte {parte}   e sincronize de novo.')
                r, q = _segmento(toks, au / f'{parte}.wav', ler(au / f'{parte}.alinh.json', padrao=[]))
                off = reg['inicios'][parte]
                todas += [dict(w, i=round(w['i'] + off, 3), f=round(w['f'] + off, 3)) for w in r]
                qualidades.append(q)
                if not quieto:
                    ouv = ouvir(au / f'{parte}.wav')
                    ouvidas = None if ouv is None or ouvidas is None else ouvidas + ouv
        else:
            if editada and not quieto:
                diga('audio/voz.wav foi editado depois de montado: vou ouvir o arquivo de agora, inteiro.')
            todas, q = _segmento([p for t in tk_bloco for p in t], au / 'voz.wav', externas=ext)
            if editada and q == 'estimado' and not aproximado:
                falhar('audio/voz.wav foi editado e nao consegui ouvir a versao nova: os tempos que existem sao da gravacao anterior. '
                       'Instale o faster-whisper (python3 -m pip install faster-whisper) e sincronize de novo, ou passe  --palavras. '
                       'So se a pessoa aceitar tempos pelos silencios do audio:  nex.py sincronizar <projeto> --aproximado')
            qualidades.append(q)
            ouvidas = None if quieto else ouvir(au / 'voz.wav')
    out, k = [], 0
    for t in tk_bloco:
        ws, fim = todas[k:k + len(t)], out[-1]['fim'] if out else 0.0
        k += len(t)
        out.append({'inicio': ws[0]['i'], 'fim': ws[-1]['f'], 'palavras': ws} if ws else {'inicio': fim, 'fim': fim, 'palavras': []})
    ordem = ['estimado-sem-voz', 'estimado', 'whisper', 'alinhamento', 'palavras']
    qual = min(qualidades, key=ordem.index)
    if qual == 'estimado' and not aproximado and perfil(pasta)['legenda']:
        falhar('nao consegui alinhar a legenda com o audio: os tempos seriam chute, e a legenda sairia fora da fala. Conserte com  '
               'python3 -m pip install faster-whisper  e sincronize de novo (ou gere a voz pela API da ElevenLabs, ou passe  --palavras). '
               'So se a pessoa aceitar a legenda aproximada:  nex.py sincronizar <projeto> --aproximado')
    gravar(pasta / 'tempos.json', {'duracao': round(max(dur, out[-1]['fim']), 3), 'qualidade': qual, 'voz_sha': voz_sha, 'blocos': out})
    if not quieto:
        diga(f'tempos.json: {len(out)} blocos, {round(max(dur, out[-1]["fim"]), 1)}s, sincronia: {qual}')
        if qual == 'estimado':
            diga('AVISO: tempos estimados pelos silencios do audio: as cenas ficam no lugar, a legenda pode adiantar ou atrasar.')
        if qual == 'estimado-sem-voz':
            diga('PREVIA SEM VOZ: os tempos sao uma estimativa de leitura. Sincronize de novo quando o audio existir.')
        else:
            _conferir_fala(todas, ouvidas)
    return qual


# ------------------------------------------------------------------ roteiro para colar na ElevenLabs
def colar(pasta):
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    linhas = ['ROTEIRO PARA COLAR NA ELEVENLABS', '=' * 34, '',
              'Como usar: abra elevenlabs.io > Text to Speech, escolha a voz, cole o texto de UM dos blocos abaixo,',
              'gere, escute, baixe o MP3 e mande o arquivo de volta.',
              '',
              'Opcao A (recomendada): gere 3 audios, um por parte (hook, body, cta). Assim uma variacao de hook',
              'so precisa de um audio novo. Opcao B: gere um audio so com o TEXTO INTEIRO.', '']
    for titulo, com_tags in (('VERSAO COM TAGS (modelos que aceitam [tags], ex.: Eleven v3)', True),
                             ('VERSAO SEM TAGS (Multilingual v2, Flash, Turbo: tags seriam lidas em voz alta)', False)):
        linhas += ['', '#' * 70, '# ' + titulo, '#' * 70]
        partes_txt = {}
        for parte in partes_de(rot):
            fs = []
            for b in blocos_da_parte(rot, parte):
                if not b.get('fala'):
                    continue
                tag = f'[{b["entonacao"]}] ' if (com_tags and b.get('entonacao')) else ''
                fs.append(tag + (b['fala'] if com_tags else limpo(b['fala'])))
            if fs:
                partes_txt[parte] = '\n'.join(fs)
                linhas += ['', f'--- {parte.upper()} ({len(limpo(" ".join(fs)))} caracteres) ---', partes_txt[parte]]
        linhas += ['', '--- TEXTO INTEIRO ---', '\n\n'.join(partes_txt.values())]
    out = pasta / 'audio' / 'roteiro-para-elevenlabs.txt'
    out.parent.mkdir(exist_ok=True)
    out.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    diga(f'escrevi {out}')
    return out


def exportar(pasta):
    """entrega roteiro, voz e tempos no formato que as skills externas de animacao usam (script.json, vo.wav, vo.words.json)"""
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    out = pasta / 'saida' / 'externo'
    (out / 'audio').mkdir(parents=True, exist_ok=True)
    gravar(out / 'script.json', [limpo(b.get('fala', '')) for b in rot['blocos']])
    tp = ler(pasta / 'tempos.json', padrao={})
    if tp:
        gravar(out / 'audio' / 'vo.words.json', [{'w': w['p'], 's': w['i'], 'e': w['f']} for b in tp['blocos'] for w in b['palavras']])
    if (pasta / 'audio' / 'voz.wav').exists():
        shutil.copy2(pasta / 'audio' / 'voz.wav', out / 'audio' / 'vo.wav')
    linhas = [f'# {rot.get("titulo", pasta.name)}', '']
    for b, t in zip(rot['blocos'], tp.get('blocos', [{}] * len(rot['blocos']))):
        linhas.append(f'- [{b.get("parte", "body")}] {t.get("inicio", "?")}s: {limpo(b.get("fala", ""))}  (tela: {b.get("tela") or b.get("titulo") or "-"})')
    (out / 'SCRIPT.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    diga(f'pacote para skill externa em {out}: script.json, SCRIPT.md' + (', audio/vo.wav' if (out / "audio" / "vo.wav").exists() else '') + (', audio/vo.words.json' if tp else ''))
    return out

"""Voz: custo, geracao por API (por parte: hook, body, cta), importacao de audio pronto e sincronizacao
palavra por palavra. A voz e gerada POR PARTE para que uma variacao de hook so pague o hook de novo."""
import base64
import difflib
import hashlib
import json
import os
import re
import urllib.error
import urllib.request
import wave
from pathlib import Path

from .util import MOTOR, PARTES, Erro, diga, duracao, falhar, gravar, ler, norm, palavras_de, precisa, rodar

VAO = 0.18          # silencio entre hook, body e cta
SR = 48000


# ------------------------------------------------------------------ texto
def falas(rot, parte=None):
    return [b['fala'] for b in rot['blocos'] if parte is None or b.get('parte') == parte]


def texto_parte(rot, parte=None):
    return ' '.join(f.strip() for f in falas(rot, parte) if f.strip())


def limpo(texto):
    """sem as marcacoes [entre colchetes] (tags de entonacao)"""
    return re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', ' ', texto)).strip()


def assinatura(texto):
    return hashlib.sha1(limpo(texto).encode('utf-8')).hexdigest()[:12]


def carregar_env(pasta=None):
    for p in [Path(pasta) / '.env' if pasta else None, Path.cwd() / '.env', Path.home() / '.nex-video-gen.env']:
        if p and p.exists():
            for linha in p.read_text(encoding='utf-8').splitlines():
                if '=' in linha and not linha.strip().startswith('#'):
                    k, v = linha.strip().split('=', 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# ------------------------------------------------------------------ custo
def provedores_disponiveis(pasta=None):
    carregar_env(pasta)
    disp = {'elevenlabs': bool(os.environ.get('ELEVENLABS_API_KEY')), 'openai': bool(os.environ.get('OPENAI_API_KEY'))}
    try:
        import kokoro_onnx  # noqa: F401
        disp['kokoro'] = bool(os.environ.get('NEX_KOKORO_DIR'))
    except Exception:
        disp['kokoro'] = False
    return disp


def custo(pasta):
    rot = ler(Path(pasta) / 'roteiro.json')
    precos = ler(MOTOR / 'precos.json')
    disp = provedores_disponiveis(pasta)
    por_parte = {p: len(limpo(texto_parte(rot, p))) for p in PARTES}
    total = sum(por_parte.values())
    palavras = len(palavras_de(texto_parte(rot)))
    cambio = precos.get('usd_brl')
    diga(f'\nRoteiro: {total} caracteres, {palavras} palavras (~{estimar_duracao(rot):.0f}s falados)')
    diga('  ' + ' | '.join(f'{p}: {n} caracteres' for p, n in por_parte.items()))
    diga(f'\nPrecos de tabela conferidos em {precos["conferido_em"]} (confirme na pagina oficial antes de prometer valor):\n')
    linhas = []
    for o in precos['opcoes']:
        usd = total / 1000 * o['usd_por_1000_caracteres']
        pronto = 'sem custo de API' if o['provedor'] == 'manual' else ('chave configurada' if disp.get(o['provedor']) else 'falta configurar')
        linhas.append({'id': o['id'], 'provedor': o['provedor'], 'modelo': o.get('modelo'), 'usd': round(usd, 4),
                       'brl': round(usd * cambio, 2) if cambio else None, 'pronto': disp.get(o['provedor'], o['provedor'] == 'manual'),
                       'sincronia': o['sincronia'], 'obs': o['obs']})
        valor = 'gratis' if usd == 0 else f'US$ {usd:.3f}' + (f' (~R$ {usd * cambio:.2f})' if cambio else '')
        diga(f'  {o["id"]:<22} {valor:<26} {pronto:<18} sincronia: {o["sincronia"]}')
        diga(f'  {"":<22} {o["obs"]}')
    diga('\nCada nova tomada (regerar) custa o mesmo valor de novo. Variar so o hook custa so os caracteres do hook.')
    gravar(Path(pasta) / 'audio' / 'custo.json', {'caracteres': total, 'por_parte': por_parte, 'opcoes': linhas})
    return linhas


# ------------------------------------------------------------------ APIs
def _http(req, quem, timeout=180):
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors='replace')[:400]
        dica = {401: 'a chave de API esta errada ou vencida', 402: 'acabou o saldo/creditos da conta',
                403: 'a rede deste ambiente bloqueou o acesso, ou a chave nao tem permissao',
                404: 'voz ou modelo nao encontrado: confira o ID', 422: 'a API recusou o texto ou o modelo: confira o nome do modelo',
                429: 'limite de uso atingido: espere um pouco ou veja o plano'}.get(e.code, 'veja a mensagem abaixo')
        falhar(f'{quem} respondeu erro {e.code}: {dica}.\n{corpo}\n'
               f'Saida sem API: gere no site e importe com  nex.py audio <projeto> <arquivo>')
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        falhar(f'nao consegui falar com {quem} ({e}). Se voce esta num ambiente de nuvem, a rede pode estar bloqueada.\n'
               f'Saida sem API: rode  nex.py colar <projeto>, gere no site e importe com  nex.py audio <projeto> <arquivo>')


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
    chave = os.environ.get('ELEVENLABS_API_KEY')
    if not chave:
        falhar('falta a ELEVENLABS_API_KEY (arquivo .env na pasta do projeto).')
    if not voz_id:
        falhar('escolha a voz: rode  nex.py vozes <projeto>  e passe o ID em --voz (ou defina ELEVEN_VOICE_ID no .env).')
    corpo = json.dumps({'text': texto, 'model_id': modelo, 'voice_settings': {
        'stability': float(os.environ.get('ELEVEN_STABILITY', 0.45)), 'similarity_boost': 0.75,
        'style': float(os.environ.get('ELEVEN_STYLE', 0.3)), 'use_speaker_boost': True}}).encode()
    req = urllib.request.Request(
        f'https://api.elevenlabs.io/v1/text-to-speech/{voz_id}/with-timestamps?output_format=mp3_44100_128',
        data=corpo, headers={'xi-api-key': chave, 'Content-Type': 'application/json'})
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
    chave = os.environ.get('OPENAI_API_KEY')
    if not chave:
        falhar('falta a OPENAI_API_KEY (arquivo .env na pasta do projeto).')
    corpo = {'model': modelo, 'voice': voz_id or os.environ.get('NEX_OPENAI_VOICE', 'alloy'), 'input': limpo(texto), 'response_format': 'mp3'}
    if os.environ.get('NEX_OPENAI_INSTRUCOES'):
        corpo['instructions'] = os.environ['NEX_OPENAI_INSTRUCOES']
    req = urllib.request.Request('https://api.openai.com/v1/audio/speech', data=json.dumps(corpo).encode(),
                                 headers={'Authorization': f'Bearer {chave}', 'Content-Type': 'application/json'})
    return _http(req, 'a OpenAI'), '.mp3', None


def _kokoro(texto, voz_id, modelo, pasta):
    try:
        import soundfile as sf
        from kokoro_onnx import Kokoro
    except Exception:
        falhar('a voz local (Kokoro) nao esta instalada:  pip install kokoro-onnx soundfile  e baixe os modelos (veja docs/voz-local.md).')
    d = Path(os.environ.get('NEX_KOKORO_DIR', ''))
    if not (d / 'kokoro-v1.0.onnx').exists():
        falhar('defina NEX_KOKORO_DIR com a pasta que tem kokoro-v1.0.onnx e voices-v1.0.bin (veja docs/voz-local.md).')
    k = Kokoro(str(d / 'kokoro-v1.0.onnx'), str(d / 'voices-v1.0.bin'))
    amostras, sr = k.create(limpo(texto), voice=voz_id or 'pf_dora', speed=float(os.environ.get('NEX_KOKORO_VEL', 1.05)), lang='pt-br')
    tmp = Path(pasta) / 'audio' / '_kokoro.wav'
    sf.write(tmp, amostras, sr)
    dados = tmp.read_bytes()
    tmp.unlink()
    return dados, '.wav', None


MOTORES = {'elevenlabs': _elevenlabs, 'openai': _openai, 'kokoro': _kokoro}


def para_wav(origem, destino):
    precisa('ffmpeg')
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', origem, '-ac', '1', '-ar', SR, '-c:a', 'pcm_s16le', destino])


def _trechos_por_quem(rot, parte):
    """falas seguidas da mesma personagem viram um trecho: [(quem, texto), ...]"""
    out = []
    for b in rot['blocos']:
        if b.get('parte') != parte or not b.get('fala', '').strip():
            continue
        quem = b.get('quem') or ''
        if out and out[-1][0] == quem:
            out[-1][1] += ' ' + b['fala'].strip()
        else:
            out.append([quem, b['fala'].strip()])
    return out


def _gerar_dialogo(trechos, vozes, voz_id, motor, modelo, usar_tags, pasta, destino):
    """gera cada trecho com a voz de quem fala e cola tudo num wav so; devolve o alinhamento somado"""
    pcm, ouvidas, pos, tmp = [], [], 0.0, destino.with_suffix('.tmp')
    for k, (quem, texto) in enumerate(trechos):
        vz = vozes.get(quem) or voz_id
        if not vz and motor is _elevenlabs:
            falhar(f'falta a voz de "{quem}": passe  --vozes {quem}=<ID>  (uma por personagem).')
        dados, ext, ouv = motor(texto if usar_tags else limpo(texto), vz, modelo, pasta)
        bruto = tmp.with_suffix(ext if ext != '.wav' else '.orig.wav')
        bruto.write_bytes(dados)
        para_wav(bruto, tmp.with_suffix('.wav'))
        bruto.unlink()
        with wave.open(str(tmp.with_suffix('.wav')), 'rb') as w:
            trecho = w.readframes(w.getnframes())
        tmp.with_suffix('.wav').unlink()
        if k:
            pcm.append(b'\x00\x00' * int(0.18 * SR)); pos += 0.18      # respiro na troca de quem fala
        if ouv is None:
            ouvidas = None
        elif ouvidas is not None:
            ouvidas += [{'p': o['p'], 'i': round(o['i'] + pos, 3), 'f': round(o['f'] + pos, 3)} for o in ouv]
        pcm.append(trecho); pos += len(trecho) / 2 / SR
    with wave.open(str(destino), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(pcm))
    return ouvidas


def gerar(pasta, opcao, voz_id=None, so=None, vozes=None):
    """gera a voz por API, uma parte por vez. 'opcao' e um id do precos.json. 'so' limita as partes (ex.: ['hook']).
    'vozes' = {'voce': id, 'ia': id}: uma voz por personagem (campo `quem` dos blocos), para videos de dialogo."""
    pasta = Path(pasta)
    carregar_env(pasta)
    rot = ler(pasta / 'roteiro.json')
    precos = ler(MOTOR / 'precos.json')
    op = next((o for o in precos['opcoes'] if o['id'] == opcao), None)
    if not op or op['provedor'] not in MOTORES:
        falhar(f'opcao de voz "{opcao}" nao existe. Opcoes por API: ' + ', '.join(o['id'] for o in precos['opcoes'] if o['provedor'] in MOTORES))
    modelo = os.environ.get('NEX_MODELO_VOZ') or op.get('modelo')
    voz_id = voz_id or (os.environ.get('ELEVEN_VOICE_ID') if op['provedor'] == 'elevenlabs' else None)
    au = pasta / 'audio'
    au.mkdir(exist_ok=True)
    reg = ler(au / 'partes.json', padrao={'modo': 'partes', 'partes': {}})
    if reg.get('modo') != 'partes':
        reg = {'modo': 'partes', 'partes': {}}
    usar_tags = bool(op.get('aceita_tags'))
    for parte in PARTES:
        texto = texto_parte(rot, parte)
        if not texto or (so and parte not in so):
            continue
        ass = assinatura(texto)
        velho = reg['partes'].get(parte, {})
        marca = voz_id if not vozes else json.dumps(vozes, sort_keys=True)
        if not so and velho.get('texto') == ass and velho.get('opcao') == opcao and velho.get('voz') == marca and (au / f'{parte}.wav').exists():
            diga(f'  {parte}: texto igual ao audio que ja existe, nao gerei de novo (nao gastou nada)')
            continue
        if vozes:
            ouvidas = _gerar_dialogo(_trechos_por_quem(rot, parte), vozes, voz_id, MOTORES[op['provedor']], modelo, usar_tags, pasta, au / f'{parte}.wav')
        else:
            envio = texto if usar_tags else limpo(texto)
            dados, ext, ouvidas = MOTORES[op['provedor']](envio, voz_id, modelo, pasta)
            bruto = au / f'{parte}{ext if ext != ".wav" else ".orig.wav"}'
            bruto.write_bytes(dados)
            para_wav(bruto, au / f'{parte}.wav')
        if ouvidas:
            gravar(au / f'{parte}.alinh.json', [w for w in ouvidas if not re.fullmatch(r'\[.*\]', w['p'])])
        elif (au / f'{parte}.alinh.json').exists():
            (au / f'{parte}.alinh.json').unlink()
        reg['partes'][parte] = {'texto': ass, 'opcao': opcao, 'voz': marca, 'caracteres': len(limpo(texto)),
                                'dur': round(duracao(au / f'{parte}.wav'), 3)}
        diga(f'  {parte}: {len(limpo(texto))} caracteres -> {reg["partes"][parte]["dur"]:.1f}s')
    gravar(au / 'partes.json', reg)
    juntar(pasta)
    return reg


def importar(pasta, arquivo, parte=None):
    """traz um audio pronto (gravado pelo usuario ou baixado da ElevenLabs). Inteiro, ou de uma parte so."""
    pasta, arquivo = Path(pasta), Path(arquivo)
    if not arquivo.exists():
        falhar(f'nao achei o audio: {arquivo}')
    rot = ler(pasta / 'roteiro.json')
    au = pasta / 'audio'
    au.mkdir(exist_ok=True)
    if parte:
        if parte not in PARTES:
            falhar(f'parte "{parte}" invalida. Use: {", ".join(PARTES)}')
        reg = ler(au / 'partes.json', padrao={'modo': 'partes', 'partes': {}})
        if reg.get('modo') != 'partes':
            reg = {'modo': 'partes', 'partes': {}}
        para_wav(arquivo, au / f'{parte}.wav')
        (au / f'{parte}.alinh.json').unlink(missing_ok=True)
        reg['partes'][parte] = {'texto': assinatura(texto_parte(rot, parte)), 'opcao': 'importado', 'voz': None,
                                'dur': round(duracao(au / f'{parte}.wav'), 3)}
        gravar(au / 'partes.json', reg)
        faltam = [p for p in PARTES if texto_parte(rot, p) and not (au / f'{p}.wav').exists()]
        if faltam:
            diga(f'importei {parte}. Ainda falta(m): {", ".join(faltam)}')
        else:
            juntar(pasta)
        return
    para_wav(arquivo, au / 'voz.wav')
    gravar(au / 'partes.json', {'modo': 'inteiro', 'texto': assinatura(texto_parte(rot)), 'dur': round(duracao(au / 'voz.wav'), 3)})
    dur, est = duracao(au / 'voz.wav'), estimar_duracao(rot)
    diga(f'audio importado: {dur:.1f}s (o roteiro previa ~{est:.0f}s)')
    if dur < est * 0.6 or dur > est * 1.6:
        diga('AVISO: a duracao esta bem diferente do previsto. Confira se e o audio certo e se o roteiro inteiro foi falado.')


def juntar(pasta):
    """hook.wav + body.wav + cta.wav -> voz.wav, com um respiro entre as partes"""
    pasta = Path(pasta)
    au = pasta / 'audio'
    rot = ler(pasta / 'roteiro.json')
    reg = ler(au / 'partes.json')
    quadros, pos, usadas = [], 0.0, {}
    for parte in PARTES:
        if not texto_parte(rot, parte):
            continue
        arq = au / f'{parte}.wav'
        if not arq.exists():
            falhar(f'falta o audio da parte "{parte}" ({arq.name}). Gere ou importe essa parte.')
        with wave.open(str(arq), 'rb') as w:
            if w.getframerate() != SR or w.getnchannels() != 1 or w.getsampwidth() != 2:
                falhar(f'{arq.name} nao esta em 48 kHz mono. Importe de novo com  nex.py audio <projeto> <arquivo> --parte {parte}')
            dados = w.readframes(w.getnframes())
        if quadros:
            quadros.append(b'\x00\x00' * int(VAO * SR))
            pos += VAO
        usadas[parte] = round(pos, 3)
        quadros.append(dados)
        pos += len(dados) / 2 / SR
    with wave.open(str(au / 'voz.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(quadros))
    reg['inicios'] = usadas
    reg['dur'] = round(pos, 3)
    gravar(au / 'partes.json', reg)
    diga(f'voz.wav montado: {pos:.1f}s ({", ".join(usadas)})')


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
        for parte in PARTES:
            tx = texto_parte(rot, parte)
            if tx and reg.get('partes', {}).get(parte, {}).get('texto') != assinatura(tx):
                prob.append(f'o texto do {parte} mudou depois do audio: regere so essa parte')
    return True, prob


# ------------------------------------------------------------------ tempos
def estimar_palavra(p):
    letras = len(norm(p)) or 2
    return 0.085 + 0.062 * letras


def pausa_depois(p):
    return 0.30 if p[-1:] in '.!?…' else 0.13 if p[-1:] in ',;:' else 0.0


def estimar_duracao(rot):
    return sum(estimar_palavra(p) + pausa_depois(p) for p in palavras_de(texto_parte(rot)))


def tempos_estimados(tokens, t0=0.0):
    out, t = [], t0
    for p in tokens:
        d = estimar_palavra(p)
        out.append({'p': p, 'i': round(t, 3), 'f': round(t + d, 3)})
        t += d + pausa_depois(p)
    return out


def trechos_de_fala(arquivo):
    """onde ha voz no audio (o resto e silencio), pelo silencedetect do ffmpeg"""
    r = rodar(['ffmpeg', '-v', 'info', '-i', arquivo, '-af', 'silencedetect=noise=-34dB:d=0.16', '-f', 'null', '-'],
              verificar=False).stderr.decode(errors='replace')
    dur = duracao(arquivo)
    ini = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', r)]
    fim = [float(x) for x in re.findall(r'silence_end: (-?[\d.]+)', r)]
    sil = list(zip(ini, fim + [dur] * (len(ini) - len(fim))))
    fala, pos = [], 0.0
    for a, b in sil:
        if a - pos > 0.05:
            fala.append((max(pos, 0.0), a))
        pos = b
    if dur - pos > 0.05:
        fala.append((pos, dur))
    return fala or [(0.0, dur)]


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
            tempos[blk.a + k] = (o['i'], o['f'])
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
                tempos[k] = (ini + passo * (k - i), ini + passo * (k - i + 1))
            i = j
        else:
            i += 1
    out, ant = [], 0.0
    for p, (x, y) in zip(tokens, tempos):
        x = max(x, ant)
        y = max(y, x + 0.04)
        out.append({'p': p, 'i': round(x, 3), 'f': round(y, 3)})
        ant = x
    return out


def ouvir_whisper(arquivo):
    try:
        from faster_whisper import WhisperModel
    except Exception:
        return None
    try:
        modelo = WhisperModel(os.environ.get('NEX_WHISPER', 'small'), compute_type='int8')
        segs, _ = modelo.transcribe(str(arquivo), language=os.environ.get('NEX_IDIOMA', 'pt'), word_timestamps=True)
        return [{'p': w.word.strip(), 'i': float(w.start), 'f': float(w.end)} for s in segs for w in (s.words or []) if w.word.strip()]
    except Exception as e:
        diga(f'AVISO: o whisper falhou ({e}); usando estimativa.')
        return None


def ler_palavras_externas(arquivo):
    """aceita [{p,i,f}], [{w,s,e}], [{word,start,end}] ou o JSON do whisper (segments[].words[])"""
    d = ler(arquivo)
    if isinstance(d, dict):
        d = d.get('words') or [w for s in d.get('segments', []) for w in s.get('words', [])]
    out = []
    for w in d or []:
        p = w.get('p') or w.get('w') or w.get('word') or w.get('text')
        i = w.get('i', w.get('s', w.get('start')))
        f = w.get('f', w.get('e', w.get('end')))
        if p is not None and i is not None:
            out.append({'p': str(p).strip(), 'i': float(i), 'f': float(f if f is not None else i + 0.2)})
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
    ouv = ouvir_whisper(wav)
    if ouv:
        r = casar(tokens, ouv)
        if r:
            return r, 'whisper'
    return tempos_por_silencio(tokens, wav), 'estimado'


def sincronizar(pasta, estimar=False, palavras=None, quieto=False):
    """escreve tempos.json: o inicio e o fim de cada bloco e de cada palavra"""
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    au = pasta / 'audio'
    blocos = rot['blocos']
    tk_bloco = [palavras_de(b.get('fala', '')) for b in blocos]
    vazios = [i + 1 for i, t in enumerate(tk_bloco) if not t]
    if vazios:
        falhar(f'bloco(s) {vazios} sem fala. Todo bloco precisa de uma "fala" (o que a voz diz).')
    qualidades = []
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
        ext = ler_palavras_externas(palavras) if palavras else None
        dur = duracao(au / 'voz.wav')
        if reg.get('modo') == 'partes' and not ext:
            todas = []
            for parte in PARTES:
                toks = [p for b, t in zip(blocos, tk_bloco) if b.get('parte') == parte for p in t]
                if not toks:
                    continue
                r, q = _segmento(toks, au / f'{parte}.wav', ler(au / f'{parte}.alinh.json', padrao=[]))
                off = reg['inicios'][parte]
                todas += [{'p': w['p'], 'i': round(w['i'] + off, 3), 'f': round(w['f'] + off, 3)} for w in r]
                qualidades.append(q)
        else:
            todas, q = _segmento([p for t in tk_bloco for p in t], au / 'voz.wav', externas=ext)
            qualidades.append(q)
    out, k = [], 0
    for t in tk_bloco:
        ws = todas[k:k + len(t)]
        k += len(t)
        out.append({'inicio': ws[0]['i'], 'fim': ws[-1]['f'], 'palavras': ws})
    ordem = ['estimado-sem-voz', 'estimado', 'whisper', 'alinhamento', 'palavras']
    qual = min(qualidades, key=ordem.index)
    gravar(pasta / 'tempos.json', {'duracao': round(max(dur, out[-1]['fim']), 3), 'qualidade': qual, 'blocos': out})
    if not quieto:
        diga(f'tempos.json: {len(out)} blocos, {round(max(dur, out[-1]["fim"]), 1)}s, sincronia: {qual}')
        if qual == 'estimado':
            diga('AVISO: sem alinhamento real, os tempos foram estimados pelos silencios do audio. As cenas ficam no lugar certo, '
                 'mas a legenda palavra a palavra pode adiantar ou atrasar um pouco. Para precisao: gere pela API da ElevenLabs '
                 '(ja vem com os tempos) ou instale  pip install faster-whisper.')
        if qual == 'estimado-sem-voz':
            diga('PREVIA SEM VOZ: os tempos sao uma estimativa de leitura. Sincronize de novo quando o audio existir.')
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
        for parte in PARTES:
            fs = []
            for b in rot['blocos']:
                if b.get('parte') != parte:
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
    import shutil
    pasta = Path(pasta)
    rot = ler(pasta / 'roteiro.json')
    out = pasta / 'saida' / 'externo'
    (out / 'audio').mkdir(parents=True, exist_ok=True)
    gravar(out / 'script.json', [limpo(b['fala']) for b in rot['blocos']])
    tp = ler(pasta / 'tempos.json', padrao={})
    if tp:
        gravar(out / 'audio' / 'vo.words.json', [{'w': w['p'], 's': w['i'], 'e': w['f']} for b in tp['blocos'] for w in b['palavras']])
    if (pasta / 'audio' / 'voz.wav').exists():
        shutil.copy2(pasta / 'audio' / 'voz.wav', out / 'audio' / 'vo.wav')
    linhas = [f'# {rot.get("titulo", pasta.name)}', '']
    for b, t in zip(rot['blocos'], tp.get('blocos', [{}] * len(rot['blocos']))):
        linhas.append(f'- [{b["parte"]}] {t.get("inicio", "?")}s: {limpo(b["fala"])}  (tela: {b.get("tela") or b.get("titulo") or "-"})')
    (out / 'SCRIPT.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    diga(f'pacote para skill externa em {out}: script.json, SCRIPT.md' + (', audio/vo.wav' if (out / "audio" / "vo.wav").exists() else '') + (', audio/vo.words.json' if tp else ''))
    return out

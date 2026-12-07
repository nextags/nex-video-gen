"""Som: efeitos sonoros feitos em codigo, colocados no quadro exato, e a mixagem final
(voz + efeitos + trilha com a musica abaixando sob a voz), normalizada em -14 LUFS."""
import json
import math
import wave
from pathlib import Path

from .util import diga, duracao, falhar, gravar, ler, precisa, rodar

SR = 48000
SONS = {
    'clique': 'toque seco e curto: botao, selecao, item que encaixa',
    'pop': 'estalo redondo: balao, etiqueta ou cartao que aparece',
    'whoosh': 'ar passando: troca de plano, objeto que entra rapido',
    'swish': 'whoosh curto e agudo: movimento pequeno, braco, deslize de cartao',
    'baque': 'pancada grave: objeto que cai ou pousa, impacto',
    'ding': 'sino curto: acerto, confirmacao, ideia',
    'sucesso': 'duas notas subindo: tarefa concluida, selo verde',
    'erro': 'zumbido curto descendo: falha, X, alerta',
    'subida': 'tensao crescendo (0,8 s): antes da virada ou da revelacao',
    'brilho': 'cintilar agudo: destaque, estrela, magia',
    'tecla': 'tecla de teclado: digitacao (use varias em sequencia)',
    'bolha': 'gota/bolha: personagem fofo, mensagem chegando',
    'passo': 'passo leve em madeira: personagem andando',
    'papel': 'folha: documento, pagina, cartao de papel',
}


def _np():
    try:
        import numpy as np
        return np
    except ImportError:
        falhar('os efeitos sonoros precisam do numpy:  python3 -m pip install numpy')


def _env(np, n, ataque, queda):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(ataque, 1e-4)) * np.exp(-t / queda)


def _passa_baixa(np, x, k):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += k * (x[i] - acc)
        y[i] = acc
    return y


def sintetizar(nome, semente=0):
    """devolve o som (mono, float) pelo nome"""
    np = _np()
    rng = np.random.default_rng(1234 + semente)
    t = lambda d: np.arange(int(d * SR)) / SR                                   # noqa: E731
    if nome == 'clique':
        x = t(0.05); return 0.7 * np.sin(2 * np.pi * (1900 - 9000 * x) * x) * _env(np, len(x), .001, .008)
    if nome == 'pop':
        x = t(0.12); return 0.8 * np.sin(2 * np.pi * (420 + 900 * np.exp(-x / .02)) * x) * _env(np, len(x), .002, .03)
    if nome in ('whoosh', 'swish'):
        d = 0.42 if nome == 'whoosh' else 0.2
        x = t(d); r = rng.standard_normal(len(x))
        k = 0.02 + 0.25 * np.sin(np.pi * x / d) ** 2 * (1 if nome == 'whoosh' else 1.6)
        y = np.empty_like(r); acc = 0.0
        for i in range(len(r)):
            acc += min(k[i], .9) * (r[i] - acc); y[i] = acc
        return 0.9 * y * np.sin(np.pi * x / d) ** 1.5
    if nome == 'baque':
        x = t(0.3); return 0.95 * np.sin(2 * np.pi * (55 + 90 * np.exp(-x / .03)) * x) * _env(np, len(x), .002, .07) + \
            0.2 * _passa_baixa(np, rng.standard_normal(len(x)), .2) * _env(np, len(x), .001, .015)
    if nome == 'ding':
        x = t(0.7); return 0.5 * (np.sin(2 * np.pi * 1320 * x) + .5 * np.sin(2 * np.pi * 2640 * x) + .25 * np.sin(2 * np.pi * 3960 * x)) * _env(np, len(x), .002, .16)
    if nome == 'sucesso':
        a, b = t(0.5), t(0.5)
        n1 = np.sin(2 * np.pi * 880 * a) * _env(np, len(a), .003, .09)
        n2 = np.sin(2 * np.pi * 1318.5 * b) * _env(np, len(b), .003, .14)
        y = np.zeros(int(0.62 * SR)); y[:len(n1)] += .45 * n1; i0 = int(.11 * SR); y[i0:i0 + len(n2)] += .5 * n2[:len(y) - i0]; return y
    if nome == 'erro':
        x = t(0.28); f = 220 - 90 * x / .28
        return 0.45 * np.sign(np.sin(2 * np.pi * f * x)) * _env(np, len(x), .004, .12) * .6 + 0.3 * np.sin(2 * np.pi * f * x) * _env(np, len(x), .004, .12)
    if nome == 'subida':
        x = t(0.8); r = _passa_baixa(np, rng.standard_normal(len(x)), .12)
        return (0.5 * r + 0.35 * np.sin(2 * np.pi * (180 + 900 * (x / .8) ** 2) * x)) * (x / .8) ** 2
    if nome == 'brilho':
        x = t(0.6); y = np.zeros(len(x))
        for k, f in enumerate((2093, 2637, 3136, 3951, 4186)):
            i0 = int(k * .045 * SR); seg = x[:len(x) - i0]
            y[i0:] += .28 * np.sin(2 * np.pi * f * seg) * _env(np, len(seg), .002, .09)
        return y
    if nome == 'tecla':
        x = t(0.045); return 0.6 * _passa_baixa(np, rng.standard_normal(len(x)), .5) * _env(np, len(x), .0005, .006) + 0.3 * np.sin(2 * np.pi * 2400 * x) * _env(np, len(x), .0005, .004)
    if nome == 'bolha':
        x = t(0.16); return 0.7 * np.sin(2 * np.pi * (500 + 1400 * (x / .16) ** 2) * x) * _env(np, len(x), .004, .05)
    if nome == 'passo':
        x = t(0.1); return 0.7 * np.sin(2 * np.pi * (140 + 60 * np.exp(-x / .01)) * x) * _env(np, len(x), .001, .022) + .15 * _passa_baixa(np, rng.standard_normal(len(x)), .3) * _env(np, len(x), .001, .01)
    if nome == 'papel':
        x = t(0.22); r = rng.standard_normal(len(x)); return 0.5 * (r - _passa_baixa(np, r, .25)) * np.sin(np.pi * x / .22) ** 2
    falhar(f'som "{nome}" nao existe. Sons: {", ".join(SONS)}')


def _ler_wav(np, arq):
    tmp = Path(arq).with_suffix('.tmp48.wav')
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', arq, '-ac', '2', '-ar', SR, '-c:a', 'pcm_s16le', tmp])
    with wave.open(str(tmp), 'rb') as w:
        d = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype('float32') / 32768
    tmp.unlink()
    return d.reshape(-1, 2)


def eventos_automaticos(pasta):
    """ponto de partida: um whoosh em cada troca de bloco e um ding no CTA"""
    tp = ler(Path(pasta) / 'tempos.json')
    rot = ler(Path(pasta) / 'roteiro.json')
    ev = []
    for i, (b, t) in enumerate(zip(rot['blocos'], tp['blocos'])):
        if i:
            ev.append({'t': round(max(0, t['inicio'] - 0.12), 2), 'som': 'whoosh', 'ganho': 0.35})
        if b.get('parte') == 'cta':
            ev.append({'t': round(t['inicio'] + 0.3, 2), 'som': 'ding', 'ganho': 0.4})
    return ev


def mixar(pasta, trilha=None, auto=False, dur=None):
    """<projeto>/sons.json + voz (+ trilha) -> saida/mix.wav. Devolve o caminho."""
    np = _np()
    precisa('ffmpeg', 'ffprobe')
    pasta = Path(pasta)
    arq = pasta / 'sons.json'
    if not arq.exists():
        if not auto:
            falhar(f'falta o {arq.name}: a lista de efeitos [{{"t": 1.2, "som": "pop", "ganho": 0.5}}]. '
                   f'Escreva-a a partir do PLANO.md (um som para cada acao visivel) ou rode com --auto para um ponto de partida.')
        gravar(arq, eventos_automaticos(pasta))
    ev = ler(arq)
    tp = ler(pasta / 'tempos.json', padrao={})
    vz = pasta / 'audio' / 'voz.wav'
    total = dur or (tp.get('duracao', 0) + 0.7) or (duracao(vz) + 0.7 if vz.exists() else 10)
    n = int(total * SR)
    mix = np.zeros((n, 2), dtype='float32')
    voz = np.zeros((n, 2), dtype='float32')
    if vz.exists():
        v = _ler_wav(np, vz)[:n]
        pico = float(np.abs(v).max()) or 1.0
        voz[:len(v)] = v / pico * 0.8
    fora = 0
    for k, e in enumerate(ev):
        if not isinstance(e, dict) or 't' not in e or 'som' not in e:
            falhar(f'evento {k + 1} do sons.json invalido: cada um precisa de "t" (segundos) e "som"')
        s = sintetizar(e['som'], k) * float(e.get('ganho', 0.5))
        i0 = int(float(e['t']) * SR)
        if i0 >= n or i0 < 0:
            fora += 1
            continue
        s = s[:n - i0]
        pan = max(-1.0, min(1.0, float(e.get('pan', 0))))
        mix[i0:i0 + len(s), 0] += s * (1 - max(0, pan))
        mix[i0:i0 + len(s), 1] += s * (1 + min(0, pan))
    if trilha:
        if not Path(trilha).exists():
            falhar(f'trilha nao encontrada: {trilha}')
        m = _ler_wav(np, trilha)
        m = np.tile(m, (n // len(m) + 1, 1))[:n]
        jan = int(0.08 * SR)                                   # a musica abaixa quando ha voz
        env = np.convolve(np.abs(voz).mean(axis=1), np.ones(jan) / jan, mode='same')
        ganho = 0.32 - 0.22 * np.clip(env / 0.05, 0, 1)
        fade = np.minimum(1, np.minimum(np.arange(n) / (0.4 * SR), (n - np.arange(n)) / (1.0 * SR)))
        mix += m * (ganho * fade)[:, None]
    mix += voz
    mix = np.tanh(mix * 1.05)
    out = pasta / 'saida' / 'mix.wav'
    out.parent.mkdir(exist_ok=True)
    bruto = out.with_name('mix.bruto.wav')
    with wave.open(str(bruto), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype('<i2').tobytes())
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', bruto, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', SR, out])
    bruto.unlink()
    diga(f'mix: {out} ({total:.1f}s; {len(ev) - fora} efeitos' + (', com trilha' if trilha else '') + (', com voz' if vz.exists() else ', SEM voz') + ', -14 LUFS)')
    if fora:
        diga(f'AVISO: {fora} efeito(s) com tempo fora do video foram ignorados.')
    return out


def lista():
    for k, v in SONS.items():
        diga(f'  {k:<9} {v}')

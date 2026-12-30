"""Musica na base do video: ouvir a faixa (batida, compasso, frases, partes, virada, golpes, voz), editar
(trechos, emendas em ponto equivalente, recursos com motivo) e mixar em -14 LUFS.

Trabalha em 48 kHz com ponto flutuante; so a saida e comprimida. Exige numpy, scipy, librosa e soundfile.
Opcionais: beat_this (batida e primeiro tempo; codigo e pesos MIT), openunmix com os pesos `umxhq` (voz;
pesos MIT no Zenodo. O `umxl`, padrao da biblioteca, e NAO comercial e nao e usado aqui) e faster-whisper (letra).

Tudo fica em <projeto>/musica/:  nex.py musica <projeto> analisar faixa.mp3   e   nex.py musica <projeto> cortar --duracao 15
Andamento em duvida: o motor compara o detectado com 1/2, 2/3, 3/4, 4/3, 3/2 e 2 vezes ele e fica com o que encaixa nos ataques da
faixa; se dois encaixam igual, para e pergunta (--bpm N responde). Corte a escolha: cortar --compassos 18-22,final:2
"""
import math
from pathlib import Path

from . import som
from .util import diga, falhar, gravar, ler, no_projeto, precisa, rodar, trocando

SR = som.SR
ALVO_LUFS, TETO_DB = -14.0, -1.0
RECURSOS = ('abafar', 'silencio', 'volume', 'desacelerar', 'acelerar', 'inverter', 'instrumental', 'voz')


def _np():
    try:
        import numpy
        return numpy
    except ImportError:
        falhar('a parte de musica precisa do numpy:  python3 -m pip install numpy scipy librosa soundfile')


def _librosa():
    try:
        import librosa
        return librosa
    except ImportError:
        falhar('a analise de musica precisa do librosa:  python3 -m pip install librosa scipy soundfile')


# ------------------------------------------------------------------ arquivo
def carregar(arquivo, sr=SR):
    """audio de qualquer arquivo (ou video) -> float32 (n, 2)"""
    np = _np()
    precisa('ffmpeg')
    if not Path(arquivo).exists():
        falhar(f'arquivo nao encontrado: {arquivo}')
    r = rodar(['ffmpeg', '-v', 'error', '-i', arquivo, '-map', '0:a:0', '-ac', '2', '-ar', sr, '-f', 'f32le', '-'])
    x = np.frombuffer(r.stdout, dtype='<f4').reshape(-1, 2).copy()
    if not len(x):
        falhar(f'{arquivo} nao tem som.')
    return x


def salvar(x, arquivo, sr=SR):
    """wav em float (sem perda) ou, pela extensao, mp3/m4a (so para ouvir e entregar)"""
    np = _np()
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    cod = {'.wav': ['-c:a', 'pcm_f32le'], '.mp3': ['-c:a', 'libmp3lame', '-b:a', '256k'],
           '.m4a': ['-c:a', 'aac', '-b:a', '256k']}.get(arquivo.suffix.lower())
    if not cod:
        falhar(f'formato de audio nao previsto: {arquivo.suffix}')
    rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', sr, '-i', '-', *cod, arquivo],
          entrada=np.asarray(x, dtype='<f4').tobytes())
    return arquivo


# ------------------------------------------------------------------ batidas e compasso
def _batidas_beat_this(mono, sr):
    try:
        from beat_this.inference import Audio2Beats
    except ImportError:
        return None
    try:
        b, d = Audio2Beats(checkpoint_path='final0', device='cpu', dbn=False)(mono, sr)
    except Exception as e:                                                  # sem pesos e sem rede
        diga(f'AVISO: beat_this nao rodou ({type(e).__name__}); usando librosa.')
        return None
    return [float(t) for t in b], [float(t) for t in d]


def _concordancia(a, b, tol=0.07):
    """F das duas listas de batidas: quanto um metodo confirma o outro"""
    np = _np()
    if not len(a) or not len(b):
        return 0.0
    b = np.asarray(b)
    ac = sum(1 for t in a if np.min(np.abs(b - t)) <= tol)
    p, r = ac / len(a), min(1.0, ac / len(b))
    return 2 * p * r / (p + r) if p + r else 0.0


def _no_sr(vals, tempos, quadros):
    np = _np()
    return np.asarray([float(np.max(vals[max(0, q - 2):q + 3])) if q < len(vals) else 0.0 for q in quadros])


def _primeiro_tempo(mono, sr, hop, batidas, ataque, por_compasso=4):
    """sem modelo: o primeiro tempo e a fase em que a harmonia mais muda e o grave mais bate"""
    np, lr = _np(), _librosa()
    q = lr.time_to_frames(np.asarray(batidas), sr=sr, hop_length=hop)
    croma = lr.feature.chroma_stft(y=mono, sr=sr, hop_length=hop, n_fft=4096)
    ch = lr.util.sync(croma, q, aggregate=np.median)
    muda = np.zeros(len(batidas))
    for i in range(1, len(batidas)):
        a, b = ch[:, min(i, ch.shape[1] - 1)], ch[:, min(i + 1, ch.shape[1] - 1)]
        muda[i] = 1 - float(a @ b) / (float(np.linalg.norm(a) * np.linalg.norm(b)) or 1)
    grave = np.abs(lr.stft(mono, n_fft=2048, hop_length=hop))[:12].sum(axis=0)
    g = _no_sr(grave, batidas, q)
    f = _no_sr(ataque, batidas, q)
    nota = []
    for fase in range(por_compasso):
        sel = slice(fase, None, por_compasso)
        nota.append(muda[sel].mean() / (muda.mean() or 1) + 0.5 * g[sel].mean() / (g.mean() or 1) +
                    0.3 * f[sel].mean() / (f.mean() or 1))
    ordem = sorted(range(por_compasso), key=lambda i: -nota[i])
    margem = (nota[ordem[0]] - nota[ordem[1]]) / (abs(nota[ordem[0]]) or 1)
    return ordem[0], float(min(1.0, margem * 8))


RAZOES = (1, 1 / 2, 2, 2 / 3, 3 / 2, 3 / 4, 4 / 3)
ENCAIXE_MINIMO = 0.12                                                       # medido em 9 faixas: o andamento certo passa de 0,2


def encaixe(ataque, passo):
    """nota(bpm, folga) -> (bpm afinado, 0 a 1): quanto os ataques da faixa inteira caem na grade desse andamento, na batida ou
    nas divisoes dela (2 e 4; 3 e 6 valem menos). Andamento errado nao encaixa em divisao nenhuma."""
    np = _np()
    e = np.maximum(0, ataque - np.convolve(ataque, np.ones(round(1 / passo)) * passo, 'same'))
    N = 1 << 20
    S = np.abs(np.fft.rfft(e, N)) / (float(e.sum()) or 1.0)
    f = np.fft.rfftfreq(N, passo) * 60

    def nota(bpm, folga=0.03):
        achados = []
        for d, peso in ((1, 1.0), (2, 1.0), (4, 0.95), (3, 0.6), (6, 0.45)):
            a, b = np.searchsorted(f, [d * bpm * (1 - folga), d * bpm * (1 + folga)])
            if a < b < len(S):
                i = a + int(np.argmax(S[a:b]))
                achados.append((peso * float(S[i]), float(f[i]) / d))
        n, certo = max(achados, default=(0.0, bpm))
        return certo, n
    return nota


def candidatos(nota, bpm):
    """[(bpm, encaixe, preferencia)], do melhor ao pior. Entre dobro e metade, que encaixam igual, vale o que se bate com o pe"""
    out = []
    for r in RAZOES:
        if 55 <= bpm * r <= 215:
            certo, n = nota(bpm * r)
            if not any(abs(certo / c - 1) < 0.01 for c, _, _ in out):
                out.append((certo, n, n * math.exp(-0.5 * (math.log2(certo / 118) / 0.55) ** 2)))
    return sorted(out, key=lambda c: -c[2])


def _oitava(a, b):
    x = abs(math.log2(a / b))
    return abs(x - round(x)) < 0.02


def _batidas_no_andamento(ataque, grave, passo, bpm, dur, vistas):
    """grade reta neste andamento. A fase cai nos ataques, no grave (o bumbo esta na batida; o prato, no meio) e no que o detector viu"""
    np = _np()
    T = 60 / bpm
    vistas = np.asarray(vistas)
    melhor = (-1.0, 0.0)
    vozes = [(e, float(np.percentile(e, 98)) or 1.0) for e in (ataque, grave, grave)]
    for fase in np.arange(0, T, 0.01):
        g = np.arange(fase, dur, T)
        forca = sum(float(np.minimum(1, np.interp(g, np.arange(len(e)) * passo, e) / teto).mean()) for e, teto in vozes) / 2
        perto = float((np.abs(vistas[np.clip(np.searchsorted(vistas, g), 1, len(vistas) - 1)] - g) < 0.05).mean() / 2 +
                      (np.abs(vistas[np.clip(np.searchsorted(vistas, g) - 1, 0, len(vistas) - 1)] - g) < 0.05).mean() / 2) if len(vistas) > 1 else 0.0
        melhor = max(melhor, (forca + perto, float(fase)))
    # o baixo soa um pouco depois do bumbo: o ajuste fino e so pelos ataques
    perto = [melhor[1] + d for d in np.arange(-0.06, 0.061, 0.005)]
    forca = [float(np.minimum(1, np.interp(np.arange(f + T, dur, T), np.arange(len(ataque)) * passo, ataque) / vozes[0][1]).mean()) for f in perto]
    return [float(t) for t in np.arange(perto[int(np.argmax(forca))] % T, dur, T)]


def grade(mono, sr=SR, bpm=None):
    """batidas, compassos, andamento e a confianca de cada um. `bpm`: o andamento que a pessoa informou"""
    np, lr = _np(), _librosa()
    hop = 480                                                               # 10 ms
    ataque = lr.onset.onset_strength(y=mono, sr=sr, hop_length=hop)
    bpm_lr, q = lr.beat.beat_track(onset_envelope=ataque, sr=sr, hop_length=hop, trim=False)
    b_lr = [float(t) for t in lr.frames_to_time(q, sr=sr, hop_length=hop)]
    bt = _batidas_beat_this(mono, sr)
    if bt and len(bt[0]) >= 4:
        batidas, descidas, metodo = bt[0], bt[1], 'beat_this (conferido com librosa)'
    else:
        batidas, descidas, metodo = b_lr, [], 'librosa'
    if len(batidas) < 8:
        falhar('nao achei batida suficiente nesta faixa (menos de 8). Sem pulso nao ha edicao no tempo: '
               'sincronize pela fala ou por golpes marcados a mao.')
    b_lr = [float(t) for t in b_lr]
    passo, dur, vistas = hop / sr, len(mono) / sr, batidas
    nota = encaixe(ataque, passo)
    trocado = False

    def na_grade(b):
        mel = lr.feature.melspectrogram(y=mono, sr=sr, n_fft=2048, hop_length=hop, n_mels=6, fmax=160)
        return _batidas_no_andamento(ataque, lr.onset.onset_strength(S=lr.power_to_db(mel, ref=np.max), sr=sr, hop_length=hop), passo, b, dur, vistas)

    def regular_(bat):
        """andamento, se e fixo e quanto a batida e igual do comeco ao fim"""
        iv = np.diff(bat)
        periodo = float(np.median(iv))
        # o detector marca em passos de 20 ms: a mediana erra o periodo; a media dos intervalos normais, nao
        periodo = float(iv[(iv > 0.85 * periodo) & (iv < 1.15 * periodo)].mean())
        n = np.concatenate([[0], np.cumsum(np.maximum(1, np.round(iv / periodo)))])
        a, b = np.polyfit(n, bat, 1)                                         # faixa de estudio: a reta por todas as batidas tira o tremor
        fixo = float(np.mean(np.abs(np.asarray(bat) - (a * n + b)) < 0.03)) > 0.9
        if fixo:
            periodo, bat = float(a), [float(a * k + b) for k in np.arange(n.min(), n.max() + 1)]
        return periodo, bat, fixo, float(np.mean(np.abs(np.diff(bat) - periodo) < 0.04))

    def outro_metodo(bat):
        v = _concordancia(b_lr, bat)
        if bt and v < 0.5:                                                   # meio tempo ou contratempo do librosa
            meio = [x for i in range(len(bat) - 1) for x in (bat[i], (bat[i] + bat[i + 1]) / 2)]
            v = max(v, _concordancia(b_lr, meio), _concordancia(b_lr, bat[::2]))
        return v

    periodo, batidas, fixo, regular = regular_(batidas)
    lista = candidatos(nota, bpm or 60 / periodo)
    if bpm:
        certo, n_ = nota(bpm, 0.015)
        if n_ >= ENCAIXE_MINIMO:
            metodo, periodo, fixo, regular = f'{bpm:g} bpm informado', 60 / certo, True, 1.0
            batidas, trocado = na_grade(certo), abs(certo * float(np.median(np.diff(vistas))) / 60 - 1) > 0.05
        else:                                                                # ao vivo: o andamento oscila, e a batida vai atras dele
            _, q = lr.beat.beat_track(onset_envelope=ataque, sr=sr, hop_length=hop, trim=False, bpm=bpm)
            batidas = [float(t) for t in lr.frames_to_time(q, sr=sr, hop_length=hop)]
            if len(batidas) < 8:
                falhar(f'nao achei batida a {bpm:g} bpm nesta faixa.')
            periodo, batidas, fixo, regular = regular_(batidas)
            metodo = f'librosa em volta de {bpm:g} bpm informado'
    else:
        n_ = nota(60 / periodo, 0.01)[1]
        duvida = regular * (0.5 + 0.5 * outro_metodo(batidas)) < 0.5 or (lista and lista[0][1] > 0.2 and n_ < 0.5 * lista[0][1])
        if duvida and lista:
            certo, n_ = lista[0][:2]
            rival = next((c for c in lista[1:] if not _oitava(c[0], certo)), None)
            if n_ < ENCAIXE_MINIMO or (rival and rival[2] > 0.75 * lista[0][2]):
                raise AndamentoEmDuvida([c[0] for c in lista[:3]], [c[1] for c in lista[:3]],
                                        na_grade)
            if abs(certo * periodo / 60 - 1) > 0.01 or not fixo:
                metodo += f'; o detector dizia {60 / periodo:.2f} bpm, e {certo:.2f} encaixa melhor'
                periodo, fixo, regular = 60 / certo, True, 1.0
                batidas, trocado = na_grade(certo), abs(certo * float(np.median(np.diff(vistas))) / 60 - 1) > 0.05
    descidas = [min(batidas, key=lambda t: abs(t - d)) for d in descidas] if fixo else descidas
    # fase: a grade encosta nos ataques de verdade (o detector pode andar alguns centesimos adiantado ou atrasado)
    batidas = list(batidas)
    ataques = [p['t'] for p in golpes(mono, sr, 0.35)]
    g_ = np.asarray(batidas)
    d = np.asarray([t - g_[int(np.argmin(np.abs(g_ - t)))] for t in ataques])
    d = d[np.abs(d) < 0.06]
    ajuste = float(np.median(d)) if len(d) >= 8 and float(np.mean(np.abs(d - np.median(d)) < 0.015)) > 0.4 else 0.0
    batidas = [max(0.0, t + ajuste) for t in batidas]
    descidas = [t + ajuste for t in descidas]
    outro = outro_metodo(batidas)
    conf = regular * (0.5 + 0.5 * outro)
    if 'bpm' in metodo:                                                      # escolhido ou informado: vale o encaixe na faixa inteira
        conf = max(conf, min(0.95, 0.6 + n_)) if n_ >= ENCAIXE_MINIMO else conf
    # compasso
    idx = sorted({int(np.argmin(np.abs(np.asarray(batidas) - d))) for d in descidas})
    passos = [b2 - a2 for a2, b2 in zip(idx, idx[1:])]
    por = max(set(passos), key=passos.count) if passos else 4
    if trocado or por not in (2, 3, 4, 6):
        por = 4
    if idx:
        fases = [i % por for i in idx]
        fase = max(set(fases), key=fases.count)
        c_comp = fases.count(fase) / len(fases)
    if not idx or (trocado and c_comp < 0.6):                                # o detector errou o andamento: o compasso dele so vale se concordar
        fase, c_comp = _primeiro_tempo(mono, sr, hop, batidas, ataque, por)
    return {'bpm': round(60 / periodo, 2), 'periodo': periodo, 'batidas': [round(t, 4) for t in batidas],
            'por_compasso': por, 'primeira': int(fase), 'andamento_fixo': fixo, 'metodo': metodo,
            'ajuste_de_fase_ms': round(ajuste * 1000, 1), 'encaixe': [[round(c[0], 2), round(c[1], 2)] for c in lista[:4]],
            'confianca': {'batida': round(conf, 2), 'compasso': round(float(c_comp), 2),
                          'concordancia_entre_metodos': round(outro, 2)}}


class AndamentoEmDuvida(Exception):
    """dois andamentos encaixam igual, ou nenhum: quem ouve decide"""
    def __init__(self, bpms, notas, batidas):
        super().__init__(', '.join(f'{b:.1f}' for b in bpms))
        self.bpms, self.notas, self.batidas = bpms, notas, batidas


def nivel(c):
    return 'alta' if c >= 0.75 else 'media' if c >= 0.5 else 'baixa (hipotese)'


# ------------------------------------------------------------------ partes, virada, golpes
def _por_compasso(mono, sr, comp):
    """medidas de cada compasso: volume, grave, agudo, ataques e timbre"""
    np, lr = _np(), _librosa()
    hop = 480
    S = np.abs(lr.stft(mono, n_fft=2048, hop_length=hop))
    f = lr.fft_frequencies(sr=sr, n_fft=2048)
    rms = lr.feature.rms(S=S, frame_length=2048)[0]
    ataque = lr.onset.onset_strength(y=mono, sr=sr, hop_length=hop)
    croma = lr.feature.chroma_stft(S=S ** 2, sr=sr)
    mfcc = lr.feature.mfcc(S=lr.power_to_db(lr.feature.melspectrogram(S=S ** 2, sr=sr, n_mels=64)), n_mfcc=13)[1:]
    out, vet = [], []
    for t0, t1 in comp:
        a = min(S.shape[1] - 1, int(t0 * sr / hop))
        b = max(a + 1, int(t1 * sr / hop))
        out.append({'rms': float(np.sqrt(np.mean(rms[a:b] ** 2))), 'grave': float(S[f < 150, a:b].mean()),
                    'agudo': float(S[f > 4000, a:b].mean()), 'ataques': float(ataque[a:b].mean())})
        vet.append(np.concatenate([croma[:, a:b].mean(axis=1) * 2, mfcc[:, a:b].mean(axis=1) / 40]))
    vet = np.asarray(vet)
    for k in ('rms', 'grave', 'agudo', 'ataques'):
        v = np.asarray([x[k] for x in out])
        teto = float(np.percentile(v, 95)) or 1.0
        for x in out:
            x[k] = round(min(1.5, x[k] / teto), 3)
    for x in out:
        x['energia'] = round(0.45 * x['rms'] + 0.35 * x['grave'] + 0.1 * x['agudo'] + 0.1 * x['ataques'], 3)
    return out, vet


def partes(med, vet):
    """frases de 4 em 4 (ancoradas onde a musica mais muda), virada e o papel de cada parte"""
    np = _np()
    n = len(med)
    e = np.asarray([m['energia'] for m in med])
    g = np.asarray([m['grave'] for m in med])
    nov = np.zeros(n)
    for i in range(1, n):
        a, b = vet[max(0, i - 4):i].mean(axis=0), vet[i:i + 4].mean(axis=0)
        nov[i] = float(np.linalg.norm(a - b)) + 2.0 * abs(float(e[i:i + 4].mean() - e[max(0, i - 4):i].mean()))
    ancora = max(range(min(4, n)), key=lambda f: float(sum(nov[i] for i in range(f, n, 4) if i)))
    # virada: maior salto de grave e energia; vale mais em comeco de frase
    salto = np.full(n, -9.0)
    for i in range(2, n - 1):
        antes, depois = slice(max(0, i - 4), i), slice(i, min(n, i + 4))
        salto[i] = (g[depois].mean() - g[antes].mean()) + (e[depois].mean() - e[antes].mean()) + \
            0.6 * (g[i] - g[i - 1]) + 0.4 * (e[i] - e[i - 1]) + (0.15 if (i - ancora) % 4 == 0 else 0) + 0.2 * e[depois].mean()
    virada, conf_v = None, 0.0
    if n >= 4:
        virada = int(np.argmax(salto))
        resto = [salto[i] for i in range(n) if abs(i - virada) > 3]
        # o quanto ela passa do segundo melhor salto: duas viradas parecidas = escolha discutivel
        conf_v = float(np.clip(0.5 + (salto[virada] - max(resto, default=0)) / 0.8, 0, 1))
        if salto[virada] < 0.25:
            conf_v = min(conf_v, 0.3)
    # limites: comecos de frase onde a novidade passa do comum, mais a virada
    lim = {0, n}
    corte = float(np.percentile(nov[1:], 60)) if n > 1 else 0
    for i in range(ancora, n, 4):
        if i and nov[i] >= corte:
            lim.add(i)
    if virada:
        lim.add(virada)
    lim = sorted(lim)
    lim = [x for k, x in enumerate(lim) if not k or x - lim[k - 1] >= 2 or x in (virada, n)]
    secoes = [[a, b, float(e[a:b].mean())] for a, b in zip(lim, lim[1:])]
    if not secoes:
        secoes = [[0, n, float(e.mean())]]
    alto = float(np.percentile(e, 80))
    out = []
    for k, (a, b, en) in enumerate(secoes):
        sobe = b - a >= 2 and (np.mean(e[(a + b) // 2:b]) > np.mean(e[a:(a + b) // 2]) * 1.08 or
                               np.mean([m['agudo'] for m in med[(a + b) // 2:b]]) > 1.15 * np.mean([m['agudo'] for m in med[a:(a + b) // 2]]))
        if virada is not None and a == virada:
            nome = 'virada'
        elif virada is not None and b == virada:
            nome = 'subida' if (sobe or en < alto) else 'verso'
        elif k == 0:
            nome = 'entrada'
        elif k == len(secoes) - 1 and en < alto:
            nome = 'fim'
        elif en < 0.6 * alto:
            nome = 'respiro'
        else:
            nome = 'refrao' if en >= alto else 'verso'
        out.append({'nome': nome, 'de': int(a), 'ate': int(b), 'energia': round(en, 3)})
    return out, virada, round(conf_v, 2), int(ancora)


def golpes(mono, sr=SR, minimo=0.25):
    """ataques que se ouvem, com forca 0-1 (o grave pesa mais: e o que o corpo sente)"""
    np, lr = _np(), _librosa()
    hop = 240                                                               # 5 ms
    S = np.abs(lr.stft(mono, n_fft=1024, hop_length=hop))
    fluxo = np.maximum(0, np.diff(np.log1p(20 * S), axis=1, prepend=np.log1p(20 * S[:, :1])))
    f = lr.fft_frequencies(sr=sr, n_fft=1024)
    env = fluxo.mean(axis=0) + 1.5 * fluxo[f < 160].mean(axis=0)
    picos = lr.util.peak_pick(env, pre_max=10, post_max=10, pre_avg=40, post_avg=40, delta=float(env.std()) * 0.5, wait=20)
    if not len(picos):
        return []
    teto = float(np.percentile(env[picos], 98)) or 1.0
    out = []
    for p in picos:
        forca = min(1.0, float(env[p]) / teto)
        if forca >= minimo:
            a, b = max(0, int(p * hop - 0.02 * sr)), int(p * hop + 0.02 * sr)
            janela = np.abs(mono[a:b])
            ini = a + int(np.argmax(janela > 0.5 * janela.max())) if janela.size and janela.max() > 0 else p * hop
            t = ini / sr if abs(ini / sr - p * hop / sr) < 0.025 else p * hop / sr
            out.append({'t': round(float(t), 4), 'forca': round(forca, 2)})
    return out


# ------------------------------------------------------------------ voz e letra
def separar(x, sr=SR):
    """(voz, instrumental) no mesmo tamanho de x, com open-unmix umxhq; None se nao estiver instalado"""
    np = _np()
    try:
        import torch
        from openunmix import umxhq
        import soxr
    except ImportError:
        return None
    try:
        modelo = umxhq(targets=['vocals'], residual=True, device='cpu').eval()
    except Exception as e:
        diga(f'AVISO: nao carreguei o separador de voz ({type(e).__name__}).')
        return None
    y = soxr.resample(x, sr, 44100).astype('float32')
    bloco, borda = 44100 * 30, 44100                                        # blocos de 30 s: memoria sob controle
    voz = np.zeros_like(y)
    peso = np.zeros((len(y), 1), dtype='float32')
    for i in range(0, len(y), bloco - borda):
        seg = y[i:i + bloco]
        if len(seg) < 4410:
            break
        with torch.no_grad():
            est = modelo(torch.from_numpy(seg.T.copy())[None])
        v = est[0, 0].numpy().T[:len(seg)]
        jan = np.ones((len(seg), 1), dtype='float32')
        r = min(borda, len(seg))
        if i:
            jan[:r, 0] = np.linspace(0, 1, r)
        if i + bloco < len(y):
            jan[-r:, 0] *= np.linspace(1, 0, r)
        voz[i:i + len(seg)] += v * jan[:len(v)]
        peso[i:i + len(seg)] += jan
    voz /= np.maximum(peso, 1e-6)
    v48 = soxr.resample(voz, 44100, sr).astype('float32')
    v48 = np.pad(v48, ((0, max(0, len(x) - len(v48))), (0, 0)))[:len(x)]
    return v48, x - v48


def trechos_de_voz(voz, mix, sr=SR, passo=0.1):
    np = _np()
    n = int(passo * sr)
    k = len(mix) // n
    v = np.sqrt(np.mean(voz[:k * n].reshape(k, -1) ** 2, axis=1))
    m = np.sqrt(np.mean(mix[:k * n].reshape(k, -1) ** 2, axis=1))
    on = (v > 0.02) & (v > 0.22 * m)
    out = []
    for i, ligado in enumerate(on):
        if ligado:
            if out and i * passo - out[-1][1] <= 0.4:
                out[-1][1] = (i + 1) * passo
            else:
                out.append([i * passo, (i + 1) * passo])
    return [[round(a, 2), round(b, 2)] for a, b in out if b - a >= 0.6]


def letra_de(voz, sr, intervalos, idioma=None, modelo='small'):
    """palavras cantadas com tempo. Voz cantada engana o transcritor: a probabilidade vai junto."""
    np = _np()
    try:
        from faster_whisper import WhisperModel
        import soxr
    except ImportError:
        return None
    y = soxr.resample(voz.mean(axis=1), sr, 16000).astype('float32')
    m = WhisperModel(modelo, compute_type='int8')
    segs, info = m.transcribe(y, language=idioma, word_timestamps=True, vad_filter=False,
                              condition_on_previous_text=False)
    pal = []
    for s in segs:
        if s.no_speech_prob > 0.7:
            continue
        for w in s.words or []:
            meio = (w.start + w.end) / 2
            if any(a - 0.3 <= meio <= b + 0.3 for a, b in intervalos):
                pal.append({'w': w.word.strip(), 's': round(w.start, 2), 'e': round(w.end, 2), 'p': round(w.probability, 2)})
    conf = float(np.mean([p['p'] for p in pal])) if pal else 0.0
    return {'idioma': info.language, 'palavras': pal, 'confianca': round(conf, 2)}


# ------------------------------------------------------------------ analisar
def compassos_de(g, dur):
    """[(inicio, fim)] de cada compasso inteiro"""
    b, p, por = g['batidas'], g['primeira'], g['por_compasso']
    ini = [b[i] for i in range(p, len(b), por)]
    fim = ini[1:] + [min(dur, ini[-1] + por * g['periodo'])] if ini else []
    return [(a, z) for a, z in zip(ini, fim) if z - a > 0.6 * por * g['periodo']]


def _perguntar(x, d, pasta):
    """grava um clique para cada andamento possivel e para, com a pergunta pronta"""
    feitos = []
    for b in d.bpms[:2] if pasta else []:
        nome = Path(pasta) / f'confere-{b:.0f}bpm.mp3'
        salvar(clique(x[:SR * 30], {'batidas': d.batidas(b), 'primeira': 0, 'por_compasso': 4}), nome)
        feitos.append(nome.name)
    falhar('nao tenho certeza do andamento: ' + ' ou '.join(f'{b:.1f} bpm (encaixe {n:.2f})' for b, n in zip(d.bpms, d.notas)) + '. '
           + (f'Mande {" e ".join(feitos)} para a pessoa: em qual o clique cai na batida? ' if feitos else '') + 'Depois repita com  --bpm N')


def analisar(faixa, pasta=None, vozes=True, idioma=None, confere=True, bpm=None):
    """faixa -> <pasta>/analise.json, ANALISE.md e confere.mp3"""
    np = _np()
    x = carregar(faixa)
    mono = x.mean(axis=1)
    dur = len(x) / SR
    try:
        g = grade(mono, bpm=bpm)
    except AndamentoEmDuvida as d:
        _perguntar(x, d, pasta)
    comp = compassos_de(g, dur)
    med, vet = _por_compasso(mono, SR, comp)
    secoes, virada, conf_v, ancora = partes(med, vet)
    for s in secoes:
        s['t0'], s['t1'] = round(comp[s['de']][0], 3), round(comp[s['ate'] - 1][1], 3)
    a = {'faixa': str(Path(faixa).resolve()), 'duracao': round(dur, 3), **g,
         'compassos': [[round(a, 4), round(b, 4)] for a, b in comp], 'medidas': med, 'ancora_da_frase': ancora,
         'frases': {str(k): [round(comp[i][0], 3) for i in range(ancora, len(comp), k)] for k in (4, 8, 16)},
         'partes': secoes, 'virada': None, 'golpes': golpes(mono), 'voz': None, 'letra': None}
    if virada is not None:
        a['virada'] = {'compasso': virada, 't': round(comp[virada][0], 4), 'confianca': conf_v}
    if vozes:
        sep = separar(x)
        if sep:
            iv = trechos_de_voz(sep[0], x)
            a['voz'] = {'trechos': iv, 'fracao': round(sum(b - c for c, b in iv) / dur, 2)}
            if sum(b - c for c, b in iv) > 2:
                a['letra'] = letra_de(sep[0], SR, iv, idioma)
    if pasta:
        pasta = Path(pasta)
        gravar(pasta / 'analise.json', a)
        (pasta / 'ANALISE.md').write_text(resumo(a), encoding='utf-8')
        if confere:
            salvar(clique(x, a), pasta / 'confere.mp3')
    return a


def clique(x, a):
    """a faixa mais baixa com um clique em cada batida (agudo no primeiro tempo), para conferir de ouvido"""
    np = _np()
    y = x * 0.55
    t = np.arange(int(0.035 * SR)) / SR
    env = np.exp(-t / 0.007)
    for i, b in enumerate(a['batidas']):
        um = (i - a['primeira']) % a['por_compasso'] == 0
        som = (0.6 if um else 0.35) * np.sin(2 * np.pi * (2200 if um else 1300) * t) * env
        i0 = int(b * SR)
        n = min(len(som), len(y) - i0)
        if i0 >= 0 and n > 0:
            y[i0:i0 + n] += som[:n, None]
    return np.clip(y, -1, 1)


def resumo(a):
    c = a['confianca']
    L = [f"# Analise: {Path(a['faixa']).name}", '',
         f"- {a['duracao']:.1f} s, {a['bpm']} bpm, {a['por_compasso']}/4, andamento {'fixo' if a['andamento_fixo'] else 'variavel'}",
         f"- confianca da batida: {nivel(c['batida'])} ({c['batida']}); do primeiro tempo: {nivel(c['compasso'])} ({c['compasso']})",
         f"- metodo: {a['metodo']}"]
    v = a['virada']
    L.append(f"- virada: {v['t']:.2f} s (compasso {v['compasso'] + 1}), confianca {nivel(v['confianca'])} ({v['confianca']})"
             if v else '- virada: nao ha parte que se destaque')
    if a['voz'] is None:
        L.append('- voz: nao analisada (separador ausente ou desligado)')
    else:
        L.append(f"- voz cantada em {a['voz']['fracao']:.0%} da faixa: {a['voz']['trechos'][:8]}")
    L += ['', '## Partes', '| Parte | Compassos | Tempo | Energia |', '|---|---|---|---|']
    L += [f"| {p['nome']} | {p['de'] + 1}-{p['ate']} | {p['t0']:.2f}-{p['t1']:.2f} | {p['energia']:.2f} |" for p in a['partes']]
    if a['letra'] and a['letra']['palavras']:
        L += ['', f"## Letra ({a['letra']['idioma']}, confianca {a['letra']['confianca']}: confira)",
              ' '.join(f"{p['w']}@{p['s']}" for p in a['letra']['palavras'])]
    L += ['', 'Ouca o `confere.mp3` por 10 s: o clique tem de cair na batida, o agudo no "um".', '']
    return '\n'.join(L)


# ------------------------------------------------------------------ editar
def _fade(n, subindo=True):
    np = _np()
    r = np.sin(np.linspace(0, np.pi / 2, max(1, n))) ** 2
    return (r if subindo else r[::-1])[:, None].astype('float32')


def montar_trecho(x, segmentos, emenda=0.024, cauda=0.0, entrada=0.004, laco=False):
    """junta segmentos [(t0, t1)] da faixa. A troca acontece ANTES do tempo forte, para o ataque do
    destino entrar inteiro. `cauda` segundos depois do ultimo corte: o ultimo golpe soa e morre."""
    np = _np()
    n = int(emenda * SR)
    pre = int(0.006 * SR)                                                    # a emenda termina 6 ms antes do golpe
    saida, emendas, pos = [], [], 0
    for k, (t0, t1) in enumerate(segmentos):
        a, b = int(round(t0 * SR)), int(round(t1 * SR))
        a_, b_ = a - (n + pre if k else 0), b - (pre if k < len(segmentos) - 1 else 0)
        seg = x[max(0, a_):b_].copy()
        if a_ < 0:
            seg = np.concatenate([np.zeros((-a_, 2), 'float32'), seg])
        if k:
            ant = saida[-1]
            cor = float(np.corrcoef(ant[-n:].ravel(), seg[:n].ravel())[0, 1]) if n > 8 else 0.0
            cor = 0.0 if not np.isfinite(cor) else max(0.0, min(1.0, cor))
            sobe = _fade(n)
            # material parecido soma em fase (ganho linear); material diferente, potencia igual
            fs = sobe * cor + np.sqrt(sobe) * (1 - cor)
            fd = (1 - sobe) * cor + np.sqrt(1 - sobe) * (1 - cor)
            ant[-n:] = ant[-n:] * fd + seg[:n] * fs
            seg = seg[n:]
            emendas.append({'t': round((pos + pre) / SR, 4), 'de': round(segmentos[k - 1][1], 4), 'para': round(t0, 4),
                            'correlacao': round(cor, 2)})
        saida.append(seg)
        pos += len(seg)
    y = np.concatenate(saida)
    fim_musical = len(y) / SR
    if cauda > 0:
        b = int(round(segmentos[-1][1] * SR))
        resto = x[b:b + int(cauda * SR)].copy()
        resto = np.concatenate([resto, np.zeros((int(cauda * SR) - len(resto), 2), 'float32')])
        t = np.arange(len(resto)) / SR
        queda = np.exp(-np.maximum(0, t - 0.12) / (cauda / 4.5)) * np.minimum(1, (cauda - t) / 0.08)
        seca = resto * queda[:, None]
        y = np.concatenate([y, (seca + _sala(seca[:int(0.25 * SR)], len(resto)) * 0.35 * np.minimum(1, (cauda - t) / 0.3)[:, None]).astype('float32')])
    ne = int(entrada * SR)
    if ne:
        y[:ne] *= _fade(ne)
    if laco:
        m = int(0.012 * SR)                                                  # o fim leva ao comeco sem estalo
        a = int(round(segmentos[0][0] * SR))
        if a >= m:
            w = _fade(m)
            y[-m:] = y[-m:] * np.sqrt(1 - w) + x[a - m:a] * np.sqrt(w)
    elif not cauda:
        ns = int(0.02 * SR)
        y[-ns:] *= _fade(ns, False)
    return y, emendas, fim_musical


def _sala(x, n, t60=1.2):
    """reverberacao simples (ruido que decai), para o ultimo golpe terminar de verdade"""
    np = _np()
    from scipy.signal import fftconvolve
    rng = np.random.default_rng(7)
    t = np.arange(int(t60 * SR)) / SR
    ir = rng.standard_normal((len(t), 2)).astype('float32') * np.exp(-6.9 * t / t60)[:, None]
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    out = np.stack([fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], axis=1)
    return np.pad(out, ((0, max(0, n - len(out))), (0, 0)))[:n].astype('float32')


def medir_emenda(y, t, periodo):
    """o que se mede sem ouvir: salto de volume em volta da emenda, estalo e erro de fase da batida"""
    np = _np()
    i = int(t * SR)

    def db(a, b):
        s = y[max(0, a):max(1, b)]
        return 20 * math.log10(float(np.sqrt(np.mean(s ** 2))) + 1e-9)

    # o mesmo tempo do compasso, um tempo antes e depois: compara pulso com pulso
    p = int(periodo * SR)
    salto = db(i, i + p) - db(i - p, i)
    d = np.abs(np.diff(y[max(0, i - int(0.04 * SR)):i + int(0.01 * SR)].mean(axis=1)))
    perto = np.abs(np.diff(y[max(0, i - p):i + p].mean(axis=1)))
    estalo = float(d.max() / (np.percentile(perto, 99.9) + 1e-9)) if len(d) and len(perto) else 0.0
    fase = None
    lr = _librosa()
    a, b = max(0, i - 4 * p), min(len(y), i + 4 * p)
    env = lr.onset.onset_strength(y=y[a:b].mean(axis=1), sr=SR, hop_length=240)
    if len(env) > 20:
        tt = np.arange(len(env)) * 240 / SR + a / SR
        desl = np.arange(-periodo / 2, periodo / 2, 0.005)

        def pulso(m):
            """quanto cada deslocamento da batida cai em ataque, deste lado da emenda (0 a 1)"""
            if m.sum() < 10:
                return None
            nota = np.array([np.interp(t + d0 + periodo * np.arange(-4, 5), tt[m], env[m], left=0, right=0).sum() for d0 in desl])
            if nota.max() < 1.6 * float(np.median(nota)) + 1e-9:              # sem pulso claro, nao ha fase a medir
                return None
            return nota / nota.max()
        u, v = pulso(tt < t - 0.03), pulso(tt >= t - 0.03)
        if u is not None and v is not None:
            i, j = int(np.argmax(u)), int(np.argmax(v))
            junto = int(np.argmax(np.minimum(u, v)))
            if min(u[junto], v[junto]) > 0.6:                                # os dois lados batem na mesma grade: so o acento mudou de lugar
                viz = np.arange(junto - 4, junto + 5) % len(desl)
                i, j = int(viz[np.argmax(u[viz])]), int(viz[np.argmax(v[viz])])
            fase = round(float((desl[j] - desl[i] + periodo / 2) % periodo - periodo / 2) * 1000, 1)
    return {'salto_db': round(salto, 2), 'estalo_x': round(estalo, 2), 'erro_de_fase_ms': fase}


def _eventos(a, segmentos, total, deslocamento=0.0):
    """leva batidas, compassos, golpes e partes da faixa para o tempo do trecho"""
    bat, comp, gol, pos = [], [], [], 0.0
    por, fase = a['por_compasso'], a['primeira']
    for k, (t0, t1) in enumerate(segmentos):
        ult = k == len(segmentos) - 1
        fim = t1 + (0.05 if ult else -0.02)
        for i, b in enumerate(a['batidas']):
            if t0 - 0.02 <= b < fim:
                bat.append({'t': round(b - t0 + pos, 4), 'um': (i - fase) % por == 0})
        for i, (c0, _) in enumerate(a['compassos']):
            if t0 - 0.02 <= c0 < fim:
                nome = next((p['nome'] for p in a['partes'] if p['de'] <= i < p['ate']), '')
                comp.append({'t': round(c0 - t0 + pos, 4), 'original': i, 'parte': nome,
                             'energia': a['medidas'][i]['energia']})
        gol += [{'t': round(g['t'] - t0 + pos, 4), 'forca': g['forca']} for g in a['golpes'] if t0 - 0.02 <= g['t'] < fim]
        pos += t1 - t0
    virada = None
    if a['virada']:
        virada = next((c['t'] for c in comp if c['original'] == a['virada']['compasso']), None)
    return {'batidas': bat, 'compassos': comp, 'golpes': [g for g in gol if g['t'] < total], 'virada': virada}


def propor(a, duracao, laco=False, quantos=3):
    """3 trechos para a duracao pedida: [{nome, motivo, segmentos, cauda, nota}]"""
    np = _np()
    comp = a['compassos']
    n = len(comp)
    bar = a['por_compasso'] * a['periodo']
    if n < 2:
        falhar('a faixa tem menos de 2 compassos; nao ha o que cortar.')
    cauda = 0.0 if laco else min(1.6, max(0.7, duracao * 0.09))
    nb = max(1, min(n - 1, int(round((duracao - cauda) / bar))))
    cauda = 0.0 if laco else max(0.5, min(2.5, duracao - nb * bar))
    anc = a['ancora_da_frase']
    v = a['virada']['compasso'] if a['virada'] else max(range(n), key=lambda i: a['medidas'][i]['energia'])
    conf = a['virada']['confianca'] if a['virada'] else 0
    e = [m['energia'] for m in a['medidas']]

    def t(i):
        return comp[i][0] if i < n else comp[-1][1]

    def cand(nome, motivo, compassos, extra=0.0):
        """compassos: lista de blocos (i, j) de compassos originais"""
        seg = [(t(i), t(j)) for i, j in compassos]
        idx = [k for i, j in compassos for k in range(i, j)]
        nota = extra + float(np.mean([e[k] for k in idx]))
        if v in idx:
            p = idx.index(v) / len(idx)
            nota += 1.2 * max(0.3, conf) * (1 - abs(p - 0.5))
        nota += 0.3 * ((compassos[0][0] - anc) % 4 == 0) + 0.2 * ((compassos[-1][1] - anc) % 4 == 0)
        nota += 0.3 * ((idx[-1] - idx[0] + 1) == len(idx))                   # sem emenda, sem risco
        return {'nome': nome, 'motivo': motivo, 'segmentos': [[round(a_, 4), round(b_, 4)] for a_, b_ in seg],
                'blocos': compassos, 'cauda': round(cauda, 3), 'laco': laco, 'nota': round(nota, 3),
                'virada_em': round(idx.index(v) * bar, 2) if v in idx else None}

    c = []
    if nb == 1:
        ordem = sorted(range(n), key=lambda i: -e[i])[:3]
        return [cand(f'compasso {i + 1}', 'um compasso inteiro de mais energia', [(i, i + 1)]) for i in ordem]
    # 1) subida e virada corridas
    for antes, rot, porque in ((max(1, round(nb * 0.5)), 'subida e virada',
                                'corre sem emenda: metade prepara, a virada abre a segunda metade'),
                               (max(1, round(nb * 0.72)), 'virada no fim',
                                'a subida e longa e a virada vira o remate, perto do fim')):
        i = v - antes
        if i >= 0 and i + nb <= n:
            c.append(cand(rot, porque, [(i, i + nb)]))
    if v + nb <= n:
        c.append(cand('direto na virada', 'entra ja no que interessa: o primeiro quadro ja e o golpe principal', [(v, v + nb)]))
    # 2) emenda: comeco reconhecivel + salto para a subida, no mesmo lugar da frase de 4
    depois = max(2, nb // 2)
    antes = nb - depois
    if antes >= 2 and v + depois <= n:
        h = antes // 2
        ini = v - antes + h                                                  # onde a subida e retomada
        j = v - antes
        while j - 4 >= 0:
            j -= 4                                                           # mesmo compasso da frase de 4
        if h >= 1 and j >= 0 and j + h < ini:
            c.append(cand('comeco da musica + virada', 'abre com o tema da entrada e salta, no mesmo tempo da frase, '
                          'para o fim da subida: corta o meio que nao conta nada', [(j, j + h), (ini, v + depois)]))
    # 3) termina com o fim de verdade da faixa
    if n - v >= 1 and nb >= 2:
        fim_n = max(1, nb // 3)
        frente = nb - fim_n
        i = v - frente // 2
        if i >= 0 and i + frente <= n - fim_n and (n - fim_n - (i + frente)) % 4 == 0 and e[n - 1] > 0.15:
            c.append(cand('virada + final da faixa', 'emenda no fechamento composto pelo proprio autor, na mesma '
                          'posicao da frase', [(i, i + frente), (n - fim_n, n)]))
    # reserva: trechos corridos de mais energia em comeco de frase
    for i in sorted(range(anc, n - nb + 1, 4), key=lambda i: -float(np.mean(e[i:i + nb]))):
        c.append(cand(f'frase a partir do compasso {i + 1}', 'frase inteira de mais energia', [(i, i + nb)], -0.5))
    for i in range(0, n - nb + 1):
        c.append(cand(f'a partir do compasso {i + 1}', 'trecho corrido', [(i, i + nb)], -1.0))
    visto, out = set(), []
    for x in sorted(c, key=lambda x: -x['nota']):
        chave = tuple(map(tuple, x['blocos']))
        if chave not in visto:
            visto.add(chave)
            out.append(x)
        if len(out) == quantos:
            break
    return out


def para_fala(a, duracao, virada_apos):
    """trecho corrido em que a virada cai na primeira batida depois de `virada_apos` (o fim da palavra, em s)"""
    if not a['virada']:
        falhar('a faixa nao tem virada clara: escolha outra faixa ou corte pelos compassos.')
    p, v = a['periodo'], a['virada']['t']
    k = int(math.ceil((virada_apos + 0.05) / p))
    ini = v - k * p
    if ini < 0:
        falhar(f'a virada da faixa esta a {v:.1f}s do comeco: nao ha {k * p:.1f}s de musica antes dela.')
    cauda = max(0.5, min(1.6, duracao * 0.09))
    fim = ini + p * int(round((duracao - cauda - k * p) / p)) + k * p
    cauda = duracao - (fim - ini)
    return {'nome': f'virada {k} batidas depois do comeco', 'motivo': f'a virada cai {k * p - virada_apos:.2f}s depois da frase',
            'segmentos': [[round(ini, 4), round(fim, 4)]], 'cauda': round(cauda, 3), 'laco': False, 'entrada': 0.25,
            'virada_em': round(k * p, 3)}


def golpe_final(a):
    """o compasso do ultimo golpe: dali em diante o volume cai e nao volta. Faixa que acaba no alto: o fim do ultimo compasso"""
    np = _np()
    r = [m['rms'] for m in a['medidas']]
    n = len(r)
    for i in range(max(4, n - 10), n):
        if max(r[i:]) < 0.65 * float(np.median(r[i - 4:i])) and r[i] > 0.05:
            return i
    return n


def livre(a, texto, duracao=None, cauda=None, virada=None):
    """'18-22,final:2' -> trecho com esses compassos, contados a partir de 1 como na ANALISE.md. `final:2` sao os 2 compassos antes
    do ultimo golpe da faixa, e a cauda e o proprio golpe morrendo"""
    n, fim = len(a['compassos']), golpe_final(a)
    blocos, no_fim = [], False
    for parte in str(texto).replace(' ', '').split(','):
        try:
            if parte.startswith('final'):
                q = int(parte.split(':')[1]) if ':' in parte else 1
                i, j, no_fim = fim - q, fim, True
            else:
                i, j = (int(v) for v in (parte.split('-') if '-' in parte else (parte, parte)))
                i, no_fim = i - 1, False
        except (ValueError, IndexError):
            falhar(f'--compassos: nao entendi "{parte}". Use 18-22 (do 18 ao 22), 30 (um so) ou final:2 (os 2 ultimos e o golpe final).')
        if not 0 <= i < j <= n:
            falhar(f'--compassos: "{parte}" nao existe. A faixa tem {n} compassos' + (f', e o golpe final esta no {fim + 1}.' if no_fim else '.'))
        blocos.append((i, j))
    t = lambda i: a['compassos'][i][0] if i < n else a['compassos'][-1][1]                # noqa: E731
    seg = [[round(t(i), 4), round(t(j), 4)] for i, j in blocos]
    total = sum(q - p for p, q in seg)
    if cauda is None:
        cauda = duracao - total if duracao else 1.6
    if not 0 <= cauda <= 6:
        falhar(f'esses compassos somam {total:.2f} s: com a duracao pedida, a cauda seria de {cauda:.2f} s. Mude os compassos ou a duracao.')
    idx = [k for i, j in blocos for k in range(i, j)]
    v = virada - 1 if virada else a['virada']['compasso'] if a['virada'] else None
    if virada and v not in idx:
        falhar(f'--virada {virada}: esse compasso nao esta no corte.')
    fora = [f'{p[1]}->{q[0] + 1}' for p, q in zip(blocos, blocos[1:]) if (q[0] - p[1]) % 4]
    return {'nome': f'compassos {texto}', 'motivo': 'escolhido a mao' + (', fecha no golpe final da propria faixa' if no_fim else ''),
            'segmentos': seg, 'blocos': blocos, 'cauda': round(cauda, 3), 'laco': False, 'virada_compasso': v,
            'virada_em': round(sum(t(k + 1) - t(k) for k in idx[:idx.index(v)]), 3) if v in idx else None, 'fora_da_frase': fora}


def renderizar_trecho(x, a, cand):
    """(audio, meta) de um candidato: emendas medidas e eventos ja no tempo do trecho"""
    y, emendas, fim = montar_trecho(x, cand['segmentos'], cauda=cand.get('cauda', 0), laco=cand.get('laco', False),
                                    entrada=cand.get('entrada', 0.004))
    for em in emendas:
        em.update(medir_emenda(y, em['t'], a['periodo']))
    total = len(y) / SR
    meta = {**cand, 'duracao': round(total, 3), 'fim_musical': round(fim, 3), 'emendas': emendas,
            'bpm': a['bpm'], 'periodo': a['periodo'], 'faixa': a['faixa'], **_eventos(a, cand['segmentos'], total),
            **({'virada': cand['virada_em']} if 'virada_compasso' in cand else {}),
            'canta': sum(max(0, min(q, v1) - max(p, v0)) for p, q in cand['segmentos']
                         for v0, v1 in (a['voz'] or {}).get('trechos', [])) > 0.3}
    return y, meta


def _guardar(y, pasta, nome):
    """trecho-N.wav e .mp3, sem passar por cima do que a pessoa editou"""
    pasta = Path(pasta).absolute()
    for fim in ('.wav', '.mp3'):
        with trocando(pasta.parent, pasta / (nome + fim)) as tmp:
            salvar(y, tmp)


def _numeros(meta):
    return '; '.join(f"emenda em {e['t']:.2f}s: salto {e['salto_db']} dB, fase {e['erro_de_fase_ms']} ms" for e in meta['emendas'])


def _emenda_ruim(meta):
    return any(abs(e['salto_db']) > 4 or e['estalo_x'] > 1.6 or abs(e['erro_de_fase_ms'] or 0) > 20 for e in meta['emendas'])


def cortar_livre(faixa, pasta, analise, compassos, duracao=None, cauda=None, virada=None):
    """um trecho so, com os compassos escolhidos: trecho-livre"""
    pasta = Path(pasta)
    y, meta = renderizar_trecho(carregar(faixa), analise, livre(analise, compassos, duracao, cauda, virada))
    _guardar(y, pasta, 'trecho-livre')
    gravar(pasta / 'trecho-livre.json', meta)
    L = ['# Trecho livre', '', f"Compassos {compassos}: {meta['duracao']:.2f} s, " + (f"virada em {meta['virada']:.2f} s, " if meta['virada'] is not None else 'sem virada (marque com --virada N), ')
         + f"{meta['motivo']}. {_numeros(meta)}"]
    if _emenda_ruim(meta):
        L.append('AVISO: a emenda se percebe (salto, estalo ou batida fora do lugar). Ouca antes de montar.')
    if meta['fora_da_frase']:
        L.append(f"AVISO: a emenda {', '.join(meta['fora_da_frase'])} troca de lugar na frase de 4 compassos: pode soar como tropeco.")
    (pasta / 'TRECHOS.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    return [meta]


def cortar(faixa, duracao, pasta, laco=False, analise=None, virada_apos=None):
    """grava trecho-1..3 (.wav, .mp3, .json) e TRECHOS.md; com virada_apos (fala), um trecho so: trecho-fala"""
    pasta = Path(pasta)
    a = analise or ler(pasta / 'analise.json', padrao=None) or analisar(faixa, pasta)
    x = carregar(faixa)
    if virada_apos is not None:
        y, meta = renderizar_trecho(x, a, para_fala(a, duracao, virada_apos))
        _guardar(y, pasta, 'trecho-fala')
        gravar(pasta / 'trecho-fala.json', meta)
        (pasta / 'TRECHOS.md').write_text(f"# Trecho para a fala\n\n{meta['motivo']}; na faixa: {meta['segmentos'][0][0]:.2f}-"
                                          f"{meta['segmentos'][0][1]:.2f} s.\n", encoding='utf-8')
        return [meta]
    linhas, out = [f'# 3 trechos de {duracao:g} s', ''], []
    bons, ruins = [], []
    for c in propor(a, duracao, laco, 10):
        y, meta = renderizar_trecho(x, a, c)
        (ruins if _emenda_ruim(meta) else bons).append((c, y, meta))               # emenda que se mede mal fica por ultimo
        if len(bons) == 3:
            break
    for k, (c, y, meta) in enumerate((bons + ruins)[:3], 1):
        _guardar(y, pasta, f'trecho-{k}')
        gravar(pasta / f'trecho-{k}.json', meta)
        linhas.append(f"{k}. **{c['nome']}** ({meta['duracao']:.1f} s): {c['motivo']}. "
                      f"Na faixa: {', '.join(f'{p:.1f}-{q:.1f}' for p, q in c['segmentos'])}. {_numeros(meta)}")
        out.append(meta)
    (pasta / 'TRECHOS.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    return out


# ------------------------------------------------------------------ recursos
def _varispeed(seg, v0, v1):
    """fita: a velocidade vai de v0 a v1 e o trecho continua com a mesma duracao"""
    np = _np()
    n = len(seg)
    v = np.linspace(v0, v1, n)
    pos = np.cumsum(v)
    pos *= min(1.0, (n - 1) / pos[-1])
    return np.stack([np.interp(pos, np.arange(n), seg[:, c]) for c in (0, 1)], axis=1).astype('float32')


def _emendar(recursos):
    """dois `abafar` (ou dois `volume`) encostados viram um so, com a curva inteira: na troca nao escapa musica crua. O silencio
    vem por ultimo e cobre o fim de quem encosta nele."""
    out = []
    for r in recursos or []:
        r = dict(r)
        campos = {'abafar': ('de_hz', 'ate_hz', 9000, 350), 'volume': ('de_db', 'ate_db', 0, 0)}.get(r.get('tipo'))
        if campos and str(r.get('motivo', '')).strip():
            de, ate, p0, p1 = campos
            antes = next((x for x in out if x.get('tipo') == r['tipo'] and x.get('curva') and abs(x['ate'] - r['de']) <= 0.03), None)
            comeco = float(r.get(de, antes['curva'][-1][1] if antes else p0))
            curva = [[float(r['de']), comeco], [float(r['ate']), float(r.get(ate, p1))]]
            if antes:
                antes['curva'] += curva
                antes['ate'] = r['ate']
                continue
            r['curva'] = curva
        out.append(r)
    mudos = [r for r in out if r.get('tipo') == 'silencio']
    for r in out:
        if r.get('curva') and any(abs(s['de'] - r['ate']) <= 0.03 for s in mudos):
            r['ate'] = r['ate'] + 0.03
    return [r for r in out if r.get('tipo') != 'silencio'] + mudos


def aplicar_recursos(y, recursos, stems=None):
    """[{tipo, de, ate, motivo}] no tempo do trecho. Sem motivo, nao entra."""
    np = _np()
    from scipy.signal import butter, sosfilt
    y = y.copy()
    for r in _emendar(recursos):
        tipo = r.get('tipo')
        if tipo not in RECURSOS:
            falhar(f'recurso "{tipo}" nao existe. Recursos: {", ".join(RECURSOS)}')
        if not str(r.get('motivo', '')).strip():
            falhar(f'o recurso "{tipo}" esta sem motivo: diga que ideia da historia ele serve, ou tire.')
        a, b = max(0, int(r['de'] * SR)), min(len(y), int(r['ate'] * SR))
        if b - a < int(0.05 * SR):
            falhar(f'recurso "{tipo}": o intervalo {r["de"]}-{r["ate"]} e curto demais ou esta fora do trecho.')
        seg = y[a:b].copy()
        m = min(int(0.006 * SR), (b - a) // 4)
        if tipo == 'abafar':                                                 # passa-baixa fechando ate o golpe
            passo = int(0.01 * SR)
            novo, zi = np.zeros_like(seg), np.zeros((2, 2, 2))
            kt, kv = np.asarray(r['curva']).T
            for i in range(0, len(seg), passo):
                sos = butter(4, float(np.exp(np.interp((a + i) / SR, kt, np.log(kv)))), 'low', fs=SR, output='sos')
                for c in (0, 1):
                    novo[i:i + passo, c], zi[c] = sosfilt(sos, seg[i:i + passo, c], zi=zi[c])
        elif tipo == 'silencio':
            novo = np.zeros_like(seg)
        elif tipo == 'volume':                                               # de um nivel ao outro, em dB
            kt, kv = np.asarray(r['curva']).T
            novo = seg * 10 ** (np.interp(np.arange(a, b) / SR, kt, kv)[:, None] / 20)
        elif tipo == 'desacelerar':
            novo = _varispeed(seg, 1.0, float(r.get('ate_vel', 0.25)))
        elif tipo == 'acelerar':
            fonte = y[a:min(len(y), a + 2 * (b - a))]
            v = np.linspace(1.0, float(r.get('ate_vel', 1.8)), len(seg))
            pos = np.minimum(np.cumsum(v), len(fonte) - 1)
            novo = np.stack([np.interp(pos, np.arange(len(fonte)), fonte[:, c]) for c in (0, 1)], axis=1).astype('float32')
        elif tipo == 'inverter':                                             # o golpe seguinte ao contrario, puxando
            fim = y[b:b + (b - a)]
            fim = np.pad(fim, ((0, (b - a) - len(fim)), (0, 0)))
            novo = seg * 0.6 + fim[::-1] * np.linspace(0, 0.8, len(seg))[:, None] ** 2
        else:
            if stems is None:
                falhar(f'o recurso "{tipo}" precisa da voz separada (openunmix).')
            novo = stems[0 if tipo == 'voz' else 1][a:b].copy()
        novo = novo.astype('float32')
        if m > 1:
            sobe = _fade(m)
            novo[:m] = seg[:m] * (1 - sobe) + novo[:m] * sobe
            if tipo != 'silencio':                                           # o silencio termina seco, no golpe
                novo[-m:] = novo[-m:] * (1 - sobe) + seg[-m:] * sobe
            else:
                k = int(0.002 * SR)
                novo[-k:] = seg[-k:] * _fade(k)
        y[a:b] = novo
    return y


# ------------------------------------------------------------------ mixar
def medir(x_ou_arquivo):
    """{lufs, pico_db} do som pronto"""
    lufs, pico = som.medir(x_ou_arquivo if isinstance(x_ou_arquivo, (str, Path)) else _np().asarray(x_ou_arquivo))
    return {'lufs': lufs, 'pico_db': pico}


def limitar(x, teto_db):
    """limitador com antecipacao, olhando o pico entre amostras (4x)"""
    np = _np()
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    teto = 10 ** (teto_db / 20)
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(axis=1)
    pico = up[:len(x) * 4].reshape(-1, 4).max(axis=1)
    g = np.minimum(1.0, teto / np.maximum(pico, 1e-9))
    j = int(0.004 * SR)
    g = uniform_filter1d(minimum_filter1d(g, 2 * j + 1), j)
    return (x * g[:, None]).astype('float32')


def normalizar(x, alvo=ALVO_LUFS, teto=TETO_DB):
    """leva a -14 LUFS com pico verdadeiro ate o teto (folga de 0,7 dB para a compressao da saida)"""
    np = _np()
    if not np.abs(x).max() > 1e-5:
        return x
    ganho = alvo - medir(x)['lufs']
    for _ in range(5):
        y = limitar(x * 10 ** (ganho / 20), teto - 0.7)
        erro = alvo - medir(y)['lufs']
        if abs(erro) < 0.15:
            break
        ganho += erro
    return y


def abaixar_na_fala(n, falas, fundo_db=-16.0):
    """ganho da musica, amostra por amostra: a mesma curva dos outros videos (som.curva_da_musica)"""
    np = _np()
    p = np.array(som.curva_da_musica(falas, fundo_db) or [(0.0, 0.0)])
    return (10 ** (np.interp(np.arange(n) / SR, p[:, 0], p[:, 1]) / 20)).astype('float32')


def rms_db(x):
    np = _np()
    return 20 * math.log10(float(np.sqrt(np.mean(x ** 2))) + 1e-9)


def mixar(n, musica=None, sons=(), fala=None, falas=None, musica_db=0.0, sob_a_voz_db=18.0, instrumental=None,
          musica_volta_em=None):
    """n amostras. sons: [{x, t, db, fade}] (som real dos clipes, em camada). fala: audio da voz;
    falas: [(ini, fim)]. Sob a voz entra o instrumental (se houver), `sob_a_voz_db` abaixo dela.
    musica_volta_em: a partir daqui a musica fica cheia (a virada depois da frase). Devolve (mix, sem_musica)."""
    np = _np()

    def soma(dest, x, t):
        i = int(round(t * SR))
        a, b = max(0, i), min(n, i + len(x))
        if b > a:
            dest[a:b] += x[a - i:b - i]

    base = np.zeros((n, 2), 'float32')
    for s in sons:
        x = np.asarray(s['x'], 'float32').copy()
        k = min(int(s.get('fade', 0.04) * SR), len(x) // 2)
        if k > 1:
            x[:k] *= _fade(k)
            x[-k:] *= _fade(k, False)
        soma(base, x * 10 ** (s.get('db', 0) / 20), s.get('t', 0))
    voz = np.zeros((n, 2), 'float32')
    if fala is not None:
        soma(voz, np.asarray(fala, 'float32'), 0)
    sem = base + voz
    if musica is None:
        return sem, sem
    m = np.zeros((n, 2), 'float32')
    soma(m, musica * 10 ** (musica_db / 20), 0)
    if falas:
        if instrumental is not None:
            inst = np.zeros((n, 2), 'float32')
            soma(inst, instrumental * 10 ** (musica_db / 20), 0)
        else:
            inst = m
        ativo = np.zeros(n, bool)
        for a, b in falas:
            ativo[int(a * SR):int(b * SR)] = True
        fundo = -12.0
        if ativo.any() and rms_db(inst[ativo]) > -80:
            fundo = min(0.0, (rms_db(voz[ativo]) - sob_a_voz_db) - rms_db(inst[ativo]))
        g = abaixar_na_fala(n, falas, fundo)
        w = 1 - np.clip((1 - g) / max(1e-6, 1 - 10 ** (fundo / 20)), 0, 1)     # 0 sob a voz, 1 nas pausas
        if musica_volta_em is not None:
            t = np.arange(n) / SR
            cheio = np.clip((t - (musica_volta_em - 0.012)) / 0.012, 0, 1).astype('float32')
            g = g * (1 - cheio) + cheio
            w = w * (1 - cheio) + cheio
            preso = (t >= min(a for a, _ in falas)) & (t < musica_volta_em - 0.012)              # nao volta antes da hora
            g = np.where(preso, np.minimum(g, 10 ** (fundo / 20)), g)
            w = np.where(preso, 0, w)
        m = (inst * (1 - w[:, None]) + m * w[:, None]) * g[:, None]
    return sem + m, sem


# ------------------------------------------------------------------ comando
def registrar(sub):
    p = sub.add_parser('musica', help='ouve a faixa (analisar) e corta (cortar): 3 trechos, ou os compassos escolhidos')
    p.add_argument('projeto')
    s = p.add_subparsers(dest='acao', required=True)
    a = s.add_parser('analisar', help='andamento, batidas, compasso, frases, partes, virada, golpes, voz e letra')
    a.add_argument('faixa'); a.add_argument('--sem-voz', action='store_true'); a.add_argument('--idioma')
    a.add_argument('--bpm', type=float, help='o andamento, quando a pessoa sabe ou quando o motor ficou em duvida')
    c = s.add_parser('cortar', help='3 trechos da duracao pedida, cada um com motivo e mp3; ou os compassos escolhidos')
    c.add_argument('--duracao', type=float)
    c.add_argument('--compassos', help='corte livre, como na ANALISE.md: 18-22,final:2 (final = ate o ultimo golpe da faixa)')
    c.add_argument('--cauda', type=float, help='corte livre: segundos em que o ultimo golpe morre (padrao 1.6)')
    c.add_argument('--virada', type=int, help='corte livre: o compasso da faixa que e a virada')
    c.add_argument('--laco', action='store_true', help='volta perfeita ao comeco, sem cauda')
    c.add_argument('--virada-apos', type=float, help='fala: a virada cai na primeira batida depois deste segundo')


def executar(a):
    if a.cmd != 'musica':
        return None
    pasta = no_projeto(a.projeto, 'musica', escrita=True)
    if a.acao == 'analisar':
        diga(resumo(analisar(a.faixa, pasta, not a.sem_voz, a.idioma, bpm=a.bpm)))
    else:
        analise = ler(pasta / 'analise.json', padrao=None)
        if not analise:
            falhar('ouca a faixa antes:  nex.py musica <projeto> analisar faixa.mp3')
        if a.compassos:
            if a.laco or a.virada_apos is not None:
                falhar('--compassos nao combina com --laco nem com --virada-apos: marque a virada com --virada N.')
            cortar_livre(analise['faixa'], pasta, analise, a.compassos, a.duracao, a.cauda, a.virada)
        elif not a.duracao:
            falhar('diga  --duracao 15  (3 sugestoes) ou  --compassos 18-22,final:2  (o corte que voce escolheu).')
        else:
            cortar(analise['faixa'], a.duracao, pasta, a.laco, analise, a.virada_apos)
        diga((pasta / 'TRECHOS.md').read_text(encoding='utf-8'))
    diga(f'arquivos em {pasta}')
    return 0

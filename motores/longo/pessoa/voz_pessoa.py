"""Voz de estudio, a mesma para toda voz do motor (gravada, importada, gerada ou de clipe):
  1. a IA isola a voz (isola.swift no Mac; fora dele, filtros) e um resto do ar da sala volta por baixo, para nao soar recortada;
  2. a cor do som vai para perto da media de narradores profissionais; 3. as frases ficam no mesmo volume; 4. o "s" e contido;
  5. compressao leve em dois passos; 6. volume final com o pico real preso.
So numpy + ffmpeg. 48 kHz mono, com o mesmo tamanho e o mesmo tempo da entrada: legenda e boca nao saem do lugar."""
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SR = 48000
N, H = 2048, 512                                 # janela e salto da analise (43 ms / 11 ms)
MARCA = 'nex: voz de estudio'                    # vai nos metadados do arquivo: voz pronta nao passa duas vezes
VOZ_DB = -20.0                                   # nivel da voz entre um passo e outro
# energia por terco de oitava, em dB sobre a faixa de 300 a 3000 Hz: a media de seis canais de narracao profissional
CURVA = {160: -12, 200: -8, 250: -8, 315: -7, 400: -6.5, 500: -7, 630: -8, 800: -12, 1000: -13.5, 1250: -14, 1600: -15, 2000: -17, 2500: -17,
         3150: -18, 4000: -18.5, 5000: -19, 6300: -19.5, 8000: -21, 10000: -24, 12500: -29}


def ler(arquivo, sr=SR):
    """qualquer audio ou video -> float32 mono. Comeca no tempo zero do arquivo (compensa atraso da trilha). So a primeira trilha: celular novo
    grava uma segunda, de som espacial, que o ffmpeg escolheria sozinho."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(arquivo), '-map', '0:a:0', '-af', f'aresample={sr}:async=1:first_pts=0',
                        '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def gravar(arquivo, x, sr=SR, marca=None):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-c:a', 'pcm_s24le',
                    *(['-metadata', f'comment={marca}'] if marca else []), str(arquivo)],
                   input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)


def db(v):
    return 20 * np.log10(np.maximum(v, 1e-7))


def envelope(x, sr=SR, passo=0.01):
    n = int(sr * passo)
    m = len(x) // n
    return np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1) + 1e-12)


def regioes_de_fala(x, sr=SR):
    """[(ini, fim)] em segundos. Silero (vem com o faster-whisper); sem ele, por energia."""
    if len(x) < sr * .12:
        return []
    try:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        m = len(x) // 3 * 3
        y = x[:m].reshape(-1, 3).mean(axis=1) if sr == 48000 else x
        pico = np.percentile(np.abs(y), 99.9) + 1e-6
        y = (y * min(8.0, 0.5 / pico)).astype(np.float32)          # gravacao baixa engana o detector
        r = get_speech_timestamps(y, VadOptions(threshold=0.45, min_silence_duration_ms=220, speech_pad_ms=60, min_speech_duration_ms=120))
        return [(s['start'] / 16000, s['end'] / 16000) for s in r]
    except ImportError:
        e = db(envelope(x, sr))
        lim = max(np.percentile(e, 10) + 9, np.percentile(e, 95) - 28)
        out, ini = [], None
        for i, on in enumerate(list(e > lim) + [False]):
            if on and ini is None:
                ini = i
            elif not on and ini is not None:
                if out and ini * .01 - out[-1][1] < .22:
                    out[-1] = (out[-1][0], i * .01)
                elif (i - ini) >= 12:
                    out.append((ini * .01, i * .01))
                ini = None
        return out


def _mascara_fala(n, fala, passo):
    m = np.zeros(n, bool)
    for a, b in fala:
        m[max(0, int(a / passo)):int(b / passo) + 1] = True
    return m


def loudness(x, sr=SR):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-',
                        '-af', 'loudnorm=print_format=json', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True)
    t = r.stderr.decode(errors='replace')
    j = json.loads(t[t.rindex('{'):t.rindex('}') + 1])
    return {'lufs': float(j['input_i']), 'pico_dbtp': float(j['input_tp']), 'faixa_lu': float(j['input_lra'])}


def medir(x, fala=None, sr=SR):
    fala = regioes_de_fala(x, sr) if fala is None else fala
    e = envelope(x, sr)
    vm = _mascara_fala(len(e), fala, .01)
    ruido = float(db(np.percentile(e[~vm], 30))) if (~vm).sum() > 20 else float(db(np.percentile(e, 5)))
    voz = float(db(np.sqrt(np.mean(e[vm] ** 2)))) if vm.any() else float(db(np.sqrt(np.mean(e ** 2))))
    # eco: depois que a fala para, quanto a energia cai em 100 a 220 ms
    sobras = []
    for k, (a, b) in enumerate(fala):
        prox = fala[k + 1][0] if k + 1 < len(fala) else len(x) / sr
        i = int(b / .01)
        if prox - b > .35 and i + 24 < len(e) and i > 30:
            antes = db(np.percentile(e[i - 30:i], 85))
            depois = db(np.mean(e[i + 10:i + 22]))
            sobras.append(float(antes - depois) if depois > ruido + 6 else 45.0)
    queda = float(np.median(sobras)) if sobras else 45.0
    P = np.abs(_stft(x[:sr * 300])) ** 2
    f = np.fft.rfftfreq(N, 1 / sr)
    tot = P.sum(axis=1) + 1e-12
    alta = P[:, (f >= 5000) & (f < 9500)].sum(axis=1) / tot
    ativos = tot > np.percentile(tot, 60) / 4
    sib = float(np.percentile(alta[ativos], 95)) if ativos.any() else 0.0
    A = P[ativos] if ativos.any() else P
    grave = A[:, (f >= 150) & (f < 400)].sum() / (A[:, (f >= 1000) & (f < 3000)].sum() + 1e-12)
    espec = A.mean(axis=0)
    acima = np.where(10 * np.log10(espec + 1e-20) > 10 * np.log10(espec.max() + 1e-20) - 55)[0]
    return {'voz_dbfs': round(voz, 1), 'ruido_dbfs': round(ruido, 1), 'relacao_sinal_ruido_db': round(voz - ruido, 1),
            'queda_apos_fala_db': round(queda, 1), 'sibilancia': round(sib, 3), 'grave_sobre_presenca': round(float(grave), 2),
            'estourado_pct': round(float(np.mean(np.abs(x) > .985) * 100), 3), 'agudo_ate_hz': int(f[acima.max()]) if len(acima) else 0,
            **loudness(x, sr)}


_JAN = np.hanning(N + 1)[:-1].astype(np.float32)


def _stft(x):
    x = np.concatenate([np.zeros(N - H, np.float32), x.astype(np.float32), np.zeros(N, np.float32)])
    m = 1 + (len(x) - N) // H
    out = np.empty((m, N // 2 + 1), np.complex64)
    for a in range(0, m, 2000):
        idx = np.arange(N)[None, :] + H * np.arange(a, min(m, a + 2000))[:, None]
        out[a:a + 2000] = np.fft.rfft(x[idx] * _JAN, axis=1)
    return out


def _istft(S, n):
    q = np.fft.irfft(S, N, axis=1).astype(np.float32) * _JAN
    out = np.zeros(H * (len(S) - 1) + N, np.float32)
    for i, fr in enumerate(q):
        out[i * H:i * H + N] += fr
    out /= 1.5                                   # soma de hann^2 com 75% de sobreposicao
    return out[N - H:N - H + n]


def _suaviza_f(g, k):
    c = np.cumsum(np.pad(g, ((0, 0), (k // 2 + 1, k // 2)), mode='edge'), axis=1, dtype=np.float64)
    return ((c[:, k:] - c[:, :-k])[:, :g.shape[1]] / k).astype(np.float32)


def limpar(x, fala, med, forca=1.0, sr=SR):
    """reducao de ruido por Wiener com memoria, eco tardio e sibilancia. Os pisos de ganho evitam o som metalico."""
    feito = []
    bloco = sr * 60                              # um minuto por vez: memoria estavel em gravacao de 30 min
    snr = med['relacao_sinal_ruido_db']
    reducao = 0 if snr > 55 else float(np.clip((55 - snr) * .6, 6, 18)) * forca
    eco = med['queda_apos_fala_db'] < 24
    f = np.fft.rfftfreq(N, 1 / sr)
    pedacos, tot, ant = [], 0.0, 0.0             # perfil do ruido: trechos sem fala do arquivo todo
    for a, b in list(fala) + [(len(x) / sr, len(x) / sr)]:
        if a - ant > .3:
            pedacos.append(x[int((ant + .1) * sr):int((a - .08) * sr)][:int((31 - tot) * sr)])
            tot += len(pedacos[-1]) / sr
        ant = b
        if tot > 30:
            break
    perfil = None
    if pedacos and tot > .4:
        P = np.abs(_stft(np.concatenate(pedacos))) ** 2
        perfil = np.percentile(P, 60, axis=0).astype(np.float32)
    out = np.empty_like(x)
    for ini in range(0, len(x), bloco):
        a, b = max(0, ini - sr), min(len(x), ini + bloco + sr)
        S = _stft(x[a:b])
        P = (np.abs(S) ** 2).astype(np.float32)
        ganho = np.ones_like(P)
        if reducao:
            prof = perfil if perfil is not None else np.percentile(P, 12, axis=0)
            pos = P / (prof * 1.5 + 1e-12)
            ant_q = None
            for i in range(len(P)):              # razao "decidida": a memoria e o que evita o chiado musical
                inst = np.maximum(pos[i] - 1, 0)
                xi = inst if ant_q is None else .96 * ant_q + .04 * inst
                g = xi / (1 + xi)
                ganho[i] = g
                ant_q = (g ** 2) * pos[i]
            ganho = np.maximum(_suaviza_f(ganho, 5), 10 ** (-reducao / 20)).astype(np.float32)
        if eco:
            limpo = P * ganho ** 2
            tarde = np.zeros_like(P)
            acc = np.zeros(P.shape[1], np.float32)
            for i in range(5, len(P)):           # ~53 ms de atraso: so a cauda, a voz direta fica
                acc = .72 * acc + .28 * limpo[i - 5]
                tarde[i] = acc
            gr = np.sqrt(np.maximum(1 - .5 * forca * tarde / (limpo + 1e-12), 0))
            ganho = ganho * np.maximum(_suaviza_f(gr, 7), 10 ** (-7 / 20))
        faixa = (f >= 4800) & (f < 10500)        # "s": so quando domina o quadro, ate 6 dB, so na faixa dele
        Q = P * ganho ** 2
        razao = Q[:, faixa].sum(axis=1) / (Q.sum(axis=1) + 1e-12)
        lim = max(.28, min(.5, med['sibilancia'] * .65))
        corte = np.clip((razao - lim) / .35, 0, 1) * 6 * forca
        ganho[:, faixa] *= (10 ** (-corte / 20)).astype(np.float32)[:, None]
        y = _istft(S * ganho, b - a)
        n = min(bloco, len(x) - ini)
        out[ini:ini + n] = y[ini - a:ini - a + n]
    if reducao:
        feito.append(f'ruido reduzido em ate {reducao:.0f} dB')
    if eco:
        feito.append('eco tardio suavizado')
    feito.append('"s" contido quando passa do ponto')
    return out, feito


def _ffmpeg(x, filtro, sr=SR):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af', filtro, '-ar', str(sr),
                        '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return _do_tamanho(np.frombuffer(r.stdout, np.float32), len(x))


def _do_tamanho(y, n):
    out = np.zeros(n, np.float32)
    out[:min(n, len(y))] = y[:n]
    return out


def _por_blocos(x, f, bloco=SR * 60, margem=SR // H * H):
    """um minuto por vez, com um segundo de folga dos dois lados: memoria estavel em gravacao longa"""
    out = np.empty_like(x)
    for ini in range(0, len(x), bloco):
        a, b = max(0, ini - margem), min(len(x), ini + bloco + margem)
        n = min(bloco, len(x) - ini)
        out[ini:ini + n] = f(x[a:b])[ini - a:ini - a + n]
    return out


def _nivel(x, fala, alvo=VOZ_DB):
    e = envelope(x)
    m = _mascara_fala(len(e), fala, .01)
    v = float(db(np.sqrt(np.mean((e[m] if m.any() else e) ** 2)))) if len(e) else alvo
    return x * np.float32(10 ** (np.clip(alvo - v, -40, 40) / 20))


def isolar(x, programa):
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / 'a.wav', Path(d) / 'b.wav'
        pico = float(np.abs(x).max()) + 1e-9
        gravar(a, x * min(1.0, .95 / pico))
        subprocess.run([str(programa), str(a), str(b)], check=True, capture_output=True)
        return _do_tamanho(ler(b), len(x)) * np.float32(max(1.0, pico / .95))


def limpeza(x, voz):
    """quantos dB o que sobra logo depois de cada palavra (eco, vento, musica, chiado) fica abaixo da fala. `voz`: a mesma fala ja isolada,
    que diz onde a pessoa parou. 45 ou mais e estudio; menos de 30, sala com eco ou fundo alto"""
    a, b = db(envelope(x)), db(envelope(voz))
    viva = b > np.percentile(b, 90) - 32
    i = np.arange(len(b))
    desde = i - np.maximum.accumulate(np.where(viva, i, -999))
    vem = np.convolve(viva[::-1], np.ones(6), 'full')[:len(viva)][::-1] > 0
    perto = (desde >= 6) & (desde <= 18) & ~vem                      # de 60 a 180 ms depois da voz, longe da proxima palavra
    return round(float(np.percentile(a, 90) - np.median(a[perto])), 1) if perto.sum() >= 5 else 60.0


def tercos(x):
    """a cor do som: energia por terco de oitava, em dB, so nos quadros com voz (ate 5 minutos)"""
    f = np.fft.rfftfreq(N, 1 / SR)
    P = np.abs(_stft(x[:SR * 300])) ** 2
    e = P.sum(axis=1)
    P = P[e >= np.percentile(e, 60) / 10].mean(axis=0)
    ref = P[(f >= 300) & (f < 3000)].sum() + 1e-20
    return np.array([10 * np.log10(P[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() / ref + 1e-9) for c in CURVA])


def cor(x, forca=1.0):
    """equalizacao medida: sete decimos do caminho ate a media dos narradores, com teto por faixa, para a voz continuar sendo a da pessoa"""
    c = np.array(list(CURVA), float)
    dif = np.array(list(CURVA.values()), float) - tercos(x)
    g = np.convolve(np.pad(dif, 1, mode='edge'), [.25, .5, .25], 'valid') * .7 * min(forca, 1.2)
    g = np.clip(g, -np.where(c < 1500, 5, 6), np.where(c < 250, 2.5, np.where(c < 1500, 4, 7)))
    n = 4096
    f = np.fft.rfftfreq(n, 1 / SR)
    G = np.interp(np.log2(np.maximum(f, 20)), np.log2(c), g)
    G = np.where(f < 65, -30, np.where(f < 85, -30 + (f - 65) / 20 * (30 + g[0]), G))         # abaixo da voz so ha batida e zumbido
    G = np.where(f > 14000, np.maximum(G - (f - 14000) / 1000, -20), G)
    h = np.roll(np.fft.irfft(10 ** (G / 20), n), n // 2) * np.hanning(n)

    def passa(y):
        m = 1 << (len(y) + n - 1).bit_length()
        return np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(h, m), m)[n // 2:n // 2 + len(y)].astype(np.float32)
    return _por_blocos(x, passa), g


def nivelar_frases(x, fala, teto=4.0):
    """frase baixa sobe e frase alta desce, devagar: ganho lento, medido so na fala"""
    p = .05
    e = envelope(x, passo=p)
    m = _mascara_fala(len(e), fala, p)
    k = np.hanning(49)
    if len(e) < len(k) or not m.any():
        return x
    den = np.convolve(m.astype(float), k, 'same')
    L = 10 * np.log10(np.convolve(e ** 2 * m, k, 'same') / np.maximum(den, 1e-3) + 1e-12)
    ok = np.flatnonzero(den > 1.5)
    if not len(ok) or not m[ok].any():
        return x
    g = np.clip((np.median(L[ok][m[ok]]) - L[ok]) * .55, -teto, teto)
    g = np.interp(np.arange(len(e)), ok, g)
    j = np.hanning(13) / np.hanning(13).sum()
    g = np.convolve(np.pad(g, 6, mode='edge'), j, 'valid')
    y, bloco = np.empty_like(x), SR * 60
    for a in range(0, len(x), bloco):
        i = np.arange(a, min(len(x), a + bloco))
        y[a:a + len(i)] = x[a:a + len(i)] * (10 ** (np.interp(i, (np.arange(len(g)) + .5) * p * SR, g) / 20)).astype(np.float32)
    return y


def conter_s(x, forca=1.0, teto=10.0):
    """o "s" e comparado com a voz cheia, nao com o proprio quadro: segura so o que passa de 14 dB abaixo dela"""
    f = np.fft.rfftfreq(N, 1 / SR)
    faixa = (f >= 4500) & (f < 11000)
    t = (np.abs(_stft(x[:SR * 300])) ** 2).sum(axis=1)
    voz = 10 * np.log10(np.percentile(t[t >= np.percentile(t, 60) / 10], 75) + 1e-12)

    def passa(y):
        S = _stft(y)
        s = 10 * np.log10((np.abs(S[:, faixa]) ** 2).sum(axis=1) + 1e-12)
        c = np.clip((s - (voz - 14)) * .7 * forca, 0, teto)
        c = np.maximum(c, np.append(c[1:], 0) * .7)                                          # comeca a fechar um quadro antes
        G = np.ones((len(S), len(f)), np.float32)
        G[:, faixa] = (10 ** (-c / 20))[:, None]
        return _istft(S * _suaviza_f(G, 9), len(y))
    return _por_blocos(x, passa)


COMPRESSAO = ('acompressor=threshold=-22dB:ratio=1.5:attack=30:release=250:knee=6:makeup=1,'       # segura a frase
              'acompressor=threshold=-12dB:ratio=2:attack=8:release=90:knee=4:makeup=1')           # e depois a silaba que salta


def tratar(x, forca=1.0, fala=None, programa=None, devolver=None):
    """(voz pronta em VOZ_DB, medida de antes, [o que foi feito], fala). `programa`: o isolador ja compilado; None = filtros.
    `devolver`: quanto do som original fica por baixo (0 a 1); None = decide pela medida."""
    fala = regioes_de_fala(x) if fala is None else fala
    antes = medir(x, fala)
    if forca <= 0:
        return x, antes, ['nada: forca 0'], fala
    if programa:
        so_voz = isolar(x, programa)
        antes['limpeza_db'] = sobra = limpeza(x, so_voz)
        sala = float(np.clip(10 ** ((sobra - 62) / 20), 0, .22)) if devolver is None else float(devolver)      # quanto mais suja, menos volta
        sala = max(sala, 1 - min(forca, 1))
        if sobra > 50 and devolver is None:
            y, feito = x, ['gravacao ja limpa: sem isolamento']
        else:
            y = (1 - sala) * so_voz + sala * x
            feito = ['voz isolada por IA' + (f', com {sala * 100:.0f}% do som original por baixo' if sala >= .01 else '')]
    else:
        y, feito = limpar(x, fala, antes, forca)
    y, g = cor(_nivel(y, fala), forca)
    c = np.array(list(CURVA))
    feito.append(f'cor de narrador (corpo {g[c < 700].mean():+.1f} dB, clareza {g[(c >= 1500) & (c < 6000)].mean():+.1f} dB, brilho {g[c >= 6000].mean():+.1f} dB)')
    y = conter_s(nivelar_frases(y, fala), forca)
    y = _nivel(_ffmpeg(_nivel(y, fala), COMPRESSAO), fala)
    return y.astype(np.float32), antes, feito + ['frases no mesmo volume, "s" contido e compressao leve'], fala


def no_volume(x, alvo=-14.0, pico=-1.0):
    """um ganho so, do comeco ao fim (nada bombeia), e o limitador trabalhando a 192 kHz para o pico real nao passar. (audio, medida)"""
    ganho = alvo - loudness(x)['lufs']
    if not np.isfinite(ganho):                       # mudo: nao ha o que levar ao volume
        return x, {'lufs': -70.0, 'pico_dbtp': -70.0, 'faixa_lu': 0.0}
    for _ in range(4):
        y = _ffmpeg(x, f'volume={ganho:.2f}dB,aresample=192000,alimiter=limit={10 ** ((pico - .3) / 20):.4f}:attack=3:release=60:level=false:'
                       f'latency=1,aresample={SR}')
        m = loudness(y)
        if abs(m['lufs'] - alvo) <= .2:
            break
        ganho += alvo - m['lufs']
    return y, m


def volume_final(entrada, saida, alvo=-14.0):
    y, m = no_volume(ler(entrada), alvo)
    gravar(saida, y, marca=MARCA)
    return m

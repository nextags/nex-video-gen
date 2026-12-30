"""Campanha: muitos anuncios com poucas pecas. Cada peca (hook, body, cta) e padronizada UMA vez; cada anuncio
e a juncao delas sem renderizar o video de novo. So biblioteca padrao + ffmpeg.

O nome carrega a versao: H01_B01_C01-1a2b3c4d.mp4 termina com a assinatura de tudo que entrou nele. Conteudo novo e
arquivo novo, e arquivo que ja existe nunca e reescrito. anuncios/.montados/<nome>.json guarda a soma do video que saiu daqui:
trocado por outro com o mesmo nome, ele deixa de valer."""
import csv
import hashlib
import io
import json
import math
import os
import re
import wave
from pathlib import Path

from . import aprovacao, arquivos
from .render import assinaturas
from .util import FPS, Erro, cor_comum, diga, escrever, falhar, gravar, ler, precisa, rodar
from .voz import TEMPOS_REAIS, emenda, silencios

SR = 48000
TIPOS = (('hooks', 'H', 'hook'), ('bodies', 'B', 'body'), ('ctas', 'C', 'cta'))
VIDEOS = ('.mp4', '.mov', '.m4v', '.webm', '.mkv')
LUFS = -14.0
MEDIDAS = ['gasto', 'impressoes', 'retencao_3s', 'cliques', 'vendas']
COLUNAS = ['anuncio', 'periodo', *MEDIDAS, 'hook', 'body', 'cta', 'familia_hook']
FALHAS = (Erro, OSError, ValueError, EOFError, wave.Error)      # o que um arquivo ruim causa
MONTAGEM = 3            # aumente quando a montagem mudar de resultado: os nomes mudam junto


# ------------------------------------------------------------------ plano
def _sig(*dados):
    return hashlib.sha256(json.dumps(dados).encode()).hexdigest()[:8]


def _formato(cfg):
    L, A, fps = int(cfg.get('largura', 1080)), int(cfg.get('altura', 1920)), int(cfg.get('fps', FPS))
    if SR % fps:
        falhar(f'fps {fps} nao e suportado: use 24, 25, 30, 50 ou 60')
    return L, A, fps, float(cfg.get('margem_silencio', 0.08)), cfg.get('preset', 'medium')


def _assinar(pasta, cfg, peca):
    """assinatura de tudo que muda a imagem e o som da peca; None se ela ainda nao foi produzida"""
    f = Path(pasta) / peca['arquivo']
    return _sig(MONTAGEM, LUFS, arquivos.soma(f), _formato(cfg), peca.get('aparar', True)) if f.is_file() else None


def carregar(pasta):
    """campanha.json (opcional) + o que houver em hooks/ bodies/ ctas/. Cada peca sai com `sig` (a versao dela) e `srt`
    (os bytes da legenda, ou None)"""
    pasta = Path(pasta)
    if not pasta.is_dir():
        falhar(f'nao achei a pasta da campanha: {pasta}')
    cfg = ler(pasta / 'campanha.json', padrao={})
    pecas = {}
    for plural, letra, _ in TIPOS:
        lista = {}
        for p in cfg.get(plural, []):
            if p['id'] in lista:
                falhar(f'{plural}: o id {p["id"]} aparece duas vezes no campanha.json')
            lista[p['id']] = dict(p)
        achados = {}
        for f in sorted((pasta / plural).glob('*')):
            if f.suffix.lower() in VIDEOS and not f.name.startswith('.'):
                achados.setdefault(f.stem, []).append(f.name)
        for i, nomes in achados.items():
            p = lista.setdefault(i, {'id': i})
            if len(nomes) > 1 and not p.get('arquivo'):
                falhar(f'{plural}: {" e ".join(nomes)} seriam a mesma peca {i}. Deixe um so, ou diga qual em "arquivo".')
            p['arquivo'] = p.get('arquivo') or f'{plural}/{nomes[0]}'
        for i, p in lista.items():
            if not re.fullmatch(letra + r'\d{2,3}', i):
                falhar(f'{plural}: o id {i!r} precisa ser {letra}01, {letra}02... (e o nome do arquivo tambem)')
            p['arquivo'] = p.get('arquivo') or f'{plural}/{i}.mp4'
            legenda = (pasta / p['arquivo']).with_suffix('.srt')
            p.update(sig=_assinar(pasta, cfg, p), srt=legenda.read_bytes() if legenda.is_file() else None)
        pecas[plural] = [lista[k] for k in sorted(lista, key=lambda x: int(x[1:]))]
    return cfg, pecas


def matriz(cfg, pecas):
    """([(nome, hook, body, cta)] das combinacoes que encaixam, [(nome, motivo)] das que ficam de fora). O nome termina
    com a versao; sem versao, falta produzir alguma peca."""
    nao = {}
    for par in cfg.get('nao_encaixa', []):
        if len(par) < 2 or not all(re.fullmatch(r'[HBC]\d{2,3}', str(i)) for i in par[:2]):
            falhar(f'"nao_encaixa": {par!r} nao e um par de pecas. Use ["H03", "B02", "motivo"]')
        nao[frozenset(par[:2])] = ' '.join(map(str, par[2:])) or 'a emenda nao encaixa'
    dentro, fora = [], []
    for tres in ((h, b, c) for h in pecas['hooks'] for b in pecas['bodies'] for c in pecas['ctas']):
        h, b, c = ids = [p['id'] for p in tres]
        nome = '_'.join(ids)
        motivos = [f'{p["id"]}: {p["fora"] or "marcada como fora"}' for p in tres if p.get('fora') not in (None, False)]
        motivos += [nao[k] for k in map(frozenset, ((h, b), (b, c), (h, c))) if k in nao]
        if motivos:
            fora.append((nome, motivos[0]))
        else:
            if all(p['sig'] for p in tres):
                nome += '-' + _sig(*((p['sig'], p['srt'] is not None and hashlib.sha256(p['srt']).hexdigest()) for p in tres))
            dentro.append((nome, *tres))
    return dentro, fora


def _marca(f):
    """o que o motor anota de cada anuncio. Tamanho e data iguais dispensam ler o video inteiro de novo"""
    return {'soma': arquivos.soma(f), 'tamanho': f.stat().st_size, 'data': f.stat().st_mtime_ns}


def montados(pasta, dentro):
    """(os vigentes, os trocados). Vigente: o anuncio com as pecas, o corte e as legendas de agora existe e e o que o motor
    montou. Trocado: tem o nome, mas o conteudo e outro."""
    bons, trocados = [], []
    for d in dentro:
        f = Path(pasta) / 'anuncios' / f'{d[0]}.mp4'
        if '-' in d[0] and f.is_file():
            marca = ler(f.parent / '.montados' / f'{d[0]}.json', padrao={})
            igual = marca and ((marca['tamanho'], marca['data']) == (f.stat().st_size, f.stat().st_mtime_ns) or marca['soma'] == arquivos.soma(f))
            (bons if igual else trocados).append(d)
    for d in trocados:
        diga(f'  ATENCAO {d[0]}.mp4: o conteudo nao e o que foi montado com esse nome, entao nao entra na lista nem na conta. Para mudar '
             'um anuncio, mude a peca; para refazer este, tire o arquivo de anuncios/ e monte de novo.')
    return bons, trocados


def atual(pasta):
    dentro, _ = matriz(*carregar(pasta))
    nomes, saida = [d[0] for d in montados(pasta, dentro)[0]], Path(pasta) / 'anuncios'
    for n in nomes:
        diga(saida / f'{n}.mp4')
    outros = sum(f.stem not in nomes for f in saida.glob('*.mp4'))
    diga(f'\n{len(nomes)} anuncio(s) vigente(s) | faltam montar: {len(dentro) - len(nomes)} | '
         f'de versoes anteriores ou seus, na mesma pasta: {outros}')
    return nomes


def mostrar_plano(pasta):
    pasta = Path(pasta)
    cfg, pecas = carregar(pasta)
    dentro, fora = matriz(cfg, pecas)
    n = [len(pecas[p]) for p, _, _ in TIPOS]
    diga(f'\nCampanha {cfg.get("nome", pasta.name)}: {n[0]} hooks x {n[1]} bodies x {n[2]} CTAs\n')
    diga('| peca | tipo | familia | arquivo | situacao | entra em |')
    diga('|---|---|---|---|---|---|')
    faltam = []
    for plural, _, tipo in TIPOS:
        for p in pecas[plural]:
            usos = sum(p in d[1:] for d in dentro)
            if not p['sig']:
                faltam.append(p['id'])
            situacao = 'pronta' if p['sig'] else 'falta produzir'
            if p.get('fora') not in (None, False):
                situacao = f'fora: {p["fora"]}'
            diga(f'| {p["id"]} | {tipo} | {p.get("familia", "-")} | {p["arquivo"]} | {situacao} | {usos} |')
    prontos, feitos = sum('-' in d[0] for d in dentro), len(montados(pasta, dentro)[0])
    diga(f'\nPecas a produzir: {sum(n)} ({len(faltam)} ainda faltam)  ->  videos: {len(dentro)}')
    diga(f'Podem ser montados agora: {prontos} | ja montados: {feitos} | fora por nao encaixar: {len(fora)}')
    for nome, motivo in fora[:10]:
        diga(f'  fora {nome}: {motivo}')
    if len(fora) > 10:
        diga(f'  ... e mais {len(fora) - 10}')
    return {'pecas': sum(n), 'videos': len(dentro), 'prontos': prontos, 'montados': feitos, 'fora': len(fora), 'faltam': faltam}


# ------------------------------------------------------------------ padronizar uma peca
def _pontas(f, dur, margem):
    """(inicio, fim) sem o silencio das pontas"""
    a, b = 0.0, dur
    for x, y in silencios(f, dur):
        if x <= 0.05:
            a = max(a, y - margem)
        if y >= dur - 0.08:
            b = min(b, x + margem)
    return (a, b) if b - a >= 0.3 else (0.0, dur)          # tudo mudo: nao corta


def _volume(f, a=None, b=None):
    """volume integrado em LUFS, ou None se nao ha som mensuravel"""
    corte = [] if a is None else ['-ss', f'{a:.4f}', '-t', f'{b - a:.4f}']
    r = rodar(['ffmpeg', '-v', 'info', *corte, '-i', f, '-vn', '-af',
               'aresample=48000,aformat=channel_layouts=stereo,loudnorm=print_format=json', '-f', 'null', '-'],
              verificar=False).stderr.decode(errors='replace')
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+|-?inf)"', r)
    return None if not m or 'inf' in m.group(1) else float(m.group(1))


def _quadros(f):
    r = rodar(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
               '-of', 'csv=p=0', f], verificar=False)
    return int(r.stdout.decode().strip().strip(',') or 0)


def _amostras(f):
    return len(arquivos.ler_wav(f)) // 4          # estereo de 16 bits


def padronizar(pasta, cfg, peca):
    """pecas-prontas/<id>-<versao>.mp4 (so video) + .wav (48 kHz estereo, -14 LUFS), com a mesma duracao exata.
    Imagem e som ficam na mesma linha do tempo do original (o atraso de um em relacao ao outro nao some)."""
    if not peca['sig']:
        falhar('falta produzir')
    origem = Path(pasta) / peca['arquivo']
    L, A, fps, margem, preset = _formato(cfg)
    out = arquivos.pasta_de(pasta, 'pecas-prontas')
    video, som, marca = (arquivos.sem_link(out / f'{peca["id"]}-{peca["sig"]}{e}') for e in ('.mp4', '.wav', '.json'))
    velho = ler(marca, padrao={})
    if velho and velho['sha'] == [arquivos.soma(f) if f.is_file() else None for f in (video, som)]:
        return velho
    dur_v, tem_som = arquivos.sondar(origem)
    spq = SR // fps
    with arquivos.temporario(out / 'faixa.wav') as cheio, arquivos.temporario(video) as tv, arquivos.temporario(som) as ts:
        total = dur_v
        if tem_som:          # som que comeca depois da imagem, ou acaba antes dela, ganha silencio na ponta que falta
            rodar(['ffmpeg', '-v', 'error', '-xerror', '-y', '-i', origem, '-map', '0:a:0', '-vn', '-af',
                   'aresample=48000:async=1:first_pts=0,aformat=sample_fmts=s16:channel_layouts=stereo,'
                   f'apad=whole_dur={dur_v:.4f}', '-c:a', 'pcm_s16le', cheio])
            total = max(dur_v, _amostras(cheio) / SR)
        a, b = _pontas(cheio, total, margem) if tem_som and peca.get('aparar', True) else (0.0, total)
        q0 = int(a * fps + 1e-6)
        quadros = max(1, round(b * fps) - q0)
        amostras, seg = quadros * spq, quadros / fps
        vf = (f'scale={L}:{A}:force_original_aspect_ratio=increase:in_range=auto:out_range=tv:out_color_matrix=bt709'
              ':flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,'
              f'crop={L}:{A},setsar=1,fps={fps}:start_time=0,format=yuv420p,tpad=stop_mode=clone:stop_duration={total + 1:.3f},'
              f'trim=start_frame={q0}:end_frame={q0 + quadros},setpts=PTS-STARTPTS')
        rodar(['ffmpeg', '-v', 'error', '-xerror', '-y', '-i', origem, '-map', '0:v:0', '-an', '-vf', vf,
               '-frames:v', quadros, '-c:v', 'libx264', '-preset', preset, '-crf', '18', '-g', fps * 2,
               '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
               '-video_track_timescale', '15360', tv])
        nivel = _volume(cheio, q0 / fps, (q0 + quadros) / fps) if tem_som else None
        ajuste = f'volume={LUFS - nivel:.2f}dB,alimiter=limit=0.84:level=false,' if nivel is not None else ''
        fades = f'afade=t=in:st=0:d=0.010,afade=t=out:st={max(seg - 0.015, 0):.4f}:d=0.015'      # emenda sem estalo
        if tem_som:
            filtro = (f'atrim=start_sample={q0 * spq},asetpts=N/SR/TB,{ajuste}apad=whole_len={amostras},'
                      f'atrim=end_sample={amostras},{fades}')
            rodar(['ffmpeg', '-v', 'error', '-xerror', '-y', '-i', cheio, '-af', filtro, '-ar', SR, '-ac', '2',
                   '-c:a', 'pcm_s16le', ts])
        else:
            with wave.open(str(ts), 'wb') as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes(bytes(amostras * 4))
        if _quadros(tv) != quadros or _amostras(ts) != amostras:
            falhar(f'a peca saiu com {_quadros(tv)} quadros e {_amostras(ts)} amostras, em vez de {quadros} e {amostras}')
        avisos = []
        if total - dur_v > 0.5:
            avisos.append(f'o som dura {total - dur_v:.1f} s a mais que a imagem: o ultimo quadro fica parado')
        if tem_som:
            depois = _volume(ts)
            if nivel is None or depois is None:
                avisos.append('o som e praticamente mudo: confira a gravacao')
            elif abs(depois - LUFS) > 1.5:
                avisos.append(f'o volume ficou em {depois:.1f} LUFS, fora de {LUFS:.0f}: regrave mais alto e sem estouro')
            elif nivel < -45:
                avisos.append(f'gravacao muito baixa ({nivel:.0f} LUFS): o ganho traz o ruido junto, escute antes')
        if _assinar(pasta, cfg, peca) != peca['sig']:
            falhar('o arquivo mudou durante a montagem: rode de novo')
        info = {'quadros': quadros, 'fps': fps, 'duracao': seg, 'corte': [round(q0 / fps, 4), round((q0 + quadros) / fps, 4)],
                'lufs_antes': nivel, 'com_som': tem_som, 'sha': [arquivos.soma(tv), arquivos.soma(ts)], 'aviso': '; '.join(avisos)}
        for f, novo in ((video, tv), (som, ts)):
            if f.exists():                              # nao e mais o que o motor gravou: sai do caminho sem ser apagado
                os.replace(f, f.with_name(f'antigo-{arquivos.soma(f)[:8]}-{f.name}'))
            os.replace(novo, f)
    gravar(marca, info)
    return info


# ------------------------------------------------------------------ legenda
def _t(s):
    h, m, resto = s.strip().replace('.', ',').split(':')
    seg, ms = resto.split(',')
    return int(h) * 3600 + int(m) * 60 + int(seg) + int(ms[:3].ljust(3, '0')) / 1000


def _ts(x):
    ms = max(0, round(x * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def ler_srt(f, dados=None):
    """[(inicio, fim, texto)]. Legenda que existe e nao se entende inteira e erro, nunca anuncio sem legenda."""
    f, out = Path(f), []
    texto = (f.read_bytes() if dados is None else dados).decode('utf-8-sig')
    for n, bloco in enumerate(re.split(r'\n\s*\n', texto.replace('\r', '').strip()), 1):
        m = re.fullmatch(r'\s*(?:\d+[ \t]*\n)?(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)[^\n]*\n(.+)', bloco, re.S)
        if not m or _t(m.group(2)) <= _t(m.group(1)):
            falhar(f'legenda malformada em {f.parent.name}/{f.name}, bloco {n}: conserte ou apague esse .srt')
        out.append((_t(m.group(1)), _t(m.group(2)), m.group(3).strip()))
    return out


def gravar_srt(f, linhas):
    escrever(f, ''.join(f'{n}\n{_ts(a)} --> {_ts(b)}\n{t}\n\n' for n, (a, b, t) in enumerate(linhas, 1)))


def _srt_junto(pecas, infos):
    """legenda continua: a de cada peca, deslocada pelo corte do silencio e pela posicao na montagem"""
    linhas, pos = [], 0.0
    for p, info in zip(pecas, infos):
        corte = info['corte'][0]
        for a, b, t in ler_srt(Path(p['arquivo']).with_suffix('.srt'), p['srt']) if p['srt'] is not None else []:
            a, b = max(a - corte, 0), min(b - corte, info['duracao'])
            if b > a:
                linhas.append((pos + a, pos + b, t))
        pos += info['duracao']
    return linhas


# ------------------------------------------------------------------ montar
def _curta(e):
    return (str(e).splitlines() or [type(e).__name__])[-1][:160]


def _juntar(pasta, nome, pecas, infos):
    """anuncios/<nome>.mp4, que ainda nao existe, e o .srt se ha legenda (um que ja esteja la fica como esta)"""
    out = arquivos.pasta_de(pasta, 'anuncios')
    destino, srt = arquivos.sem_link(out / f'{nome}.mp4'), arquivos.sem_link(out / f'{nome}.srt')
    prontas = [Path(pasta) / 'pecas-prontas' / f'{p["id"]}-{p["sig"]}.mp4' for p in pecas]
    linhas = _srt_junto(pecas, infos)
    with arquivos.temporario(out / 'lista.txt') as lista, arquivos.temporario(out / 'som.wav') as som, \
            arquivos.temporario(destino) as parcial:
        lista.write_text(''.join("file '{}'\n".format(str(f.resolve()).replace("'", "'\\''")) for f in prontas), encoding='utf-8')
        with wave.open(str(som), 'wb') as w:                   # som colado amostra por amostra: sem buraco na emenda
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            for f in prontas:
                w.writeframes(arquivos.ler_wav(f.with_suffix('.wav')))
        rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-i', som, '-map', '0:v:0', '-map', '1:a:0',
               '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', parcial])
        quadros = sum(i['quadros'] for i in infos)
        if _quadros(parcial) != quadros:
            falhar(f'o anuncio saiu com {_quadros(parcial)} quadros em vez de {quadros}')
        if not arquivos.decodifica(parcial):
            falhar('o anuncio saiu com defeito: nao decodifica por inteiro')
        if destino.exists():
            falhar('apareceu um arquivo com esse nome durante a montagem: nao gravo por cima')
        if linhas and not srt.exists():
            gravar_srt(srt, linhas)
        gravar(arquivos.pasta_de(out, '.montados') / f'{nome}.json', _marca(parcial))
        os.replace(parcial, destino)


def _sem_o_sim(pasta, ja):
    """por que o lote ainda nao pode sair; None se a pessoa aprovou uma amostra que continua valendo, com o mesmo video"""
    sim = ler(Path(pasta) / 'aprovacao.json', padrao={})
    if not ja:
        return 'ainda nao ha amostra. Rode  nex.py campanha <pasta> --montar  e mostre o anuncio que sair'
    if sim.get('amostra') not in [d[0] for d in ja]:
        return ('o anuncio que a pessoa viu como amostra nao vale mais (uma peca dele mudou). Rode  nex.py campanha <pasta> --montar --amostra  , '
                'mostre o que sair e, com o sim dela:  --aprovar')
    video = Path(pasta) / 'anuncios' / f'{sim["amostra"]}.mp4'
    if sim.get('aprovada') and not aprovacao.mudou({'o video': sim['aprovada']}, {'o video': arquivos.soma(video)}):
        return None
    return f'a pessoa ainda nao aprovou a amostra. Mostre {video} e, com o sim dela:  nex.py campanha <pasta> --aprovar'


def aprovar(pasta):
    """o sim da pessoa fica preso ao video que ela viu: peca, corte ou legenda dele mudou, precisa mostrar e aprovar outro"""
    pasta = Path(pasta)
    ja = montados(pasta, matriz(*carregar(pasta))[0])[0]
    nome = ler(pasta / 'aprovacao.json', padrao={}).get('amostra')
    if not ja or nome not in [d[0] for d in ja]:
        falhar(_sem_o_sim(pasta, ja))
    gravar(pasta / 'aprovacao.json', {'amostra': nome, 'aprovada': arquivos.soma(pasta / 'anuncios' / f'{nome}.mp4')})
    diga(f'amostra {nome} aprovada. Para montar o lote:  nex.py campanha <pasta> --montar')
    return nome


def montar(pasta, lote=50, amostra=False):
    """sem amostra vigente: monta uma e para. Com o sim da pessoa para ela: monta ate `lote` dos que ainda nao existem."""
    precisa('ffmpeg', 'ffprobe')
    pasta = Path(pasta)
    cfg, pecas = carregar(pasta)
    dentro, _fora = matriz(cfg, pecas)
    if not dentro:
        falhar('nenhuma combinacao para montar: confira as pecas e o "nao_encaixa"')
    ja, trocados = montados(pasta, dentro)
    primeira = amostra or not ja
    _ler_csv(pasta / 'campanha.csv')                    # planilha estragada para aqui, antes de montar
    if not primeira and _sem_o_sim(pasta, ja):
        falhar(_sem_o_sim(pasta, ja))
    infos, defeito, pulados = {}, {}, [d[0] for d in trocados]
    feitos = [ja[0][0]] if amostra and ja else []

    def info(p):
        if p['id'] not in infos:
            infos[p['id']] = None
            try:
                infos[p['id']] = padronizar(pasta, cfg, p)
                if infos[p['id']]['aviso']:
                    diga(f'  ATENCAO {p["id"]}: {infos[p["id"]]["aviso"]}')
            except FALHAS as e:
                defeito[p['id']] = 'falta produzir' if str(e) == 'falta produzir' else f'arquivo com defeito ({_curta(e)})'
                diga(f'  peca {p["id"]}: {defeito[p["id"]]}')
        return infos[p['id']]

    with arquivos.trava(pasta / '.trava', 'outra montagem desta campanha esta rodando. Espere ela terminar.'):
        for nome, *tres in dentro:
            if len(feitos) >= (1 if primeira else lote):
                break
            if (nome, *tres) in ja + trocados:
                continue
            ii = [info(p) for p in tres]
            try:
                if all(ii):
                    _juntar(pasta, nome, tres, ii)
                    diga(f'  {nome}.mp4  ({sum(i["duracao"] for i in ii):.2f} s)')
                (feitos if all(ii) else pulados).append(nome)
            except FALHAS as e:                     # um arquivo ruim nao derruba o lote
                pulados.append(nome)
                diga(f'  {nome}: nao montou ({_curta(e)})')
        agora = [d for d in dentro if d in ja or d[0] in feitos]
        anotar(pasta, agora)
    resta = len(dentro) - len(agora)
    if primeira and feitos:
        if ler(pasta / 'aprovacao.json', padrao={}).get('amostra') != feitos[0]:
            gravar(pasta / 'aprovacao.json', {'amostra': feitos[0]})
        diga(f'\nAMOSTRA: {pasta / "anuncios" / (feitos[0] + ".mp4")}\nMostre a pessoa. Com o sim dela:  nex.py campanha <pasta> --aprovar  e depois --montar para o lote.')
    else:
        diga(f'\nmontados agora: {len(feitos)} | ja estavam prontos: {len(ja)} | pulados: {len(pulados)} | faltam: {resta}')
        if resta > len(pulados):
            diga('Rode --montar de novo para o proximo lote.')
    return {'feitos': feitos, 'pulados': pulados, 'defeito': defeito, 'resta': resta, 'amostra': primeira}


# ------------------------------------------------------------------ resultado
def _ler_csv(f):
    """(texto, separador, codificacao, leitor): a planilha pode voltar do Excel com ; ou tab e em outra codificacao"""
    bruto, cod = f.read_bytes() if f.exists() else b'', 'utf-8'
    try:
        texto = bruto.decode('utf-8-sig')
    except UnicodeDecodeError:
        cod = 'cp1252'
        texto = bruto.decode(cod, 'replace')
    sep = max(',;\t', key=texto.split('\n', 1)[0].count)
    leitor = csv.DictReader(io.StringIO(texto, newline=''), delimiter=sep)
    if texto and 'anuncio' not in (leitor.fieldnames or []):
        falhar(f'{f.name} esta sem a coluna "anuncio" na primeira linha: devolva o cabecalho e rode de novo')
    return texto, sep, cod, leitor


def anotar(pasta, feitos):
    """acrescenta no fim do campanha.csv uma linha em branco para cada anuncio montado que ainda nao aparece nele. O que
    ja esta escrito (linhas, colunas, numeros) nunca e regravado: cada linha e de um arquivo, e o nome diz a versao."""
    f = arquivos.sem_link(Path(pasta) / 'campanha.csv')
    texto, sep, cod, leitor = _ler_csv(f)
    ja = {_nome(x) for x in leitor}
    novas = [dict(zip(('anuncio', 'hook', 'body', 'cta', 'familia_hook'), (nome, h['id'], b['id'], c['id'], h.get('familia', ''))))
             for nome, h, b, c in feitos if nome not in ja]
    if novas:
        fim = '\n' if texto and '\r\n' not in texto else '\r\n'
        saida = io.StringIO(newline='')
        w = csv.DictWriter(saida, leitor.fieldnames or COLUNAS, delimiter=sep, extrasaction='ignore', lineterminator=fim)
        if not texto:
            w.writeheader()
        elif not texto.endswith('\n'):
            saida.write(fim)
        w.writerows(novas)
        with open(f, 'ab') as fh:
            fh.write(saida.getvalue().encode(cod, 'replace'))


def _nome(linha):
    """o nome completo do anuncio, tambem quando a linha traz o arquivo (anuncios/<nome>.mp4)"""
    return Path((linha.get('anuncio') or '').strip()).name.removesuffix('.mp4')


def numero(s, taxa=False):
    """aceita 1234.5, 1.234,50, R$ 12,30, 35% e 1.000 (mil; numa taxa, 38.125 e 38 virgula 125)"""
    s = re.sub(r'[^\d,.\-]', '', str(s or ''))
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    elif ',' in s:
        s = s.replace(',', '.')
    elif not taxa and re.fullmatch(r'-?[1-9]\d{0,2}(\.\d{3})+', s):
        s = s.replace('.', '')
    try:
        return float(s)
    except ValueError:
        return None


def _somar(linhas, vigentes):
    """({tipo: {peca: [soma, base]}}, nomes que ficaram de fora). Contagens somam; a retencao, que e taxa, entra como
    pessoas (taxa x impressoes). Campo em branco fica fora daquela conta: branco nao e zero."""
    conta, fora = {tipo: {} for _, _, tipo in TIPOS}, []
    for x in linhas:
        if not any((x.get(m) or '').strip() for m in MEDIDAS):
            continue
        if _nome(x) not in vigentes:
            fora.append(_nome(x) or '(sem nome)')
            continue
        imp, cli, ven = (numero(x.get(c)) for c in ('impressoes', 'cliques', 'vendas'))
        ret = numero(x.get('retencao_3s'), taxa=True)
        if ret is not None and (ret > 1 or '%' in x['retencao_3s']):
            ret /= 100
        ficou = None if ret is None or imp is None else ret * imp
        for (_, _, tipo), p, (soma, base) in zip(TIPOS, vigentes[_nome(x)], ((ficou, imp), (cli, imp), (ven, cli))):
            if soma is not None and base:
                s = conta[tipo].setdefault(p['id'], [0, 0])
                s[0] += soma
                s[1] += base
    return conta, fora


def resultado(pasta, min_impressoes=1000, min_cliques=100):
    pasta = Path(pasta)
    if not (pasta / 'campanha.csv').exists():
        falhar('nao ha campanha.csv: monte a campanha primeiro')
    dentro, _ = matriz(*carregar(pasta))
    trocados = montados(pasta, dentro)[1]
    conta, fora = _somar(_ler_csv(pasta / 'campanha.csv')[3], {d[0]: d[1:] for d in dentro if '-' in d[0] and d not in trocados})
    if fora:
        diga(f'\nATENCAO: {len(fora)} linha(s) com numeros ficaram fora da comparacao, porque o anuncio nao e vigente (versao '
             f'anterior, desconhecida, trocada depois de montada, ou par que nao encaixa mais): {", ".join(sorted(set(fora))[:5])}{" ..." if len(set(fora)) > 5 else ""}')
    diga('\nResultado por peca (soma dos anuncios vigentes em que ela aparece)')
    saida = {}
    for tipo, titulo, minimo, unidade in (('hook', 'retencao em 3 s', min_impressoes, 'impressoes'),
                                          ('body', 'cliques por impressao', min_impressoes, 'impressoes'),
                                          ('cta', 'vendas por clique', min_cliques, 'cliques')):
        notas = sorted(((n / base, p, base) for p, (n, base) in conta[tipo].items() if base >= minimo), reverse=True)
        diga(f'\n{tipo.upper()} ({titulo}; minimo de {minimo} {unidade} por peca)')
        for v, p, base in notas[:5]:
            diga(f'  {p}: {v * 100:.2f}%  ({base:.0f} {unidade})')
        (a, _p, na), (b, _q, nb) = (notas + [(0, '', 1)] * 2)[:2]
        porque = ('amostra insuficiente' if not notas else 'so uma peca tem amostra, falta com quem comparar' if len(notas) < 2
                  else 'todas zeradas' if a <= 0
                  # diferenca de menos de 10%, ou que cabe no acaso para esse tanto de gente (1,64 desvio)
                  else 'empate, a diferenca para a segunda e pequena para essa amostra'
                  if b >= a * 0.9 or a - b < 1.64 * math.sqrt(a / na + b / nb) else '')
        saida[tipo] = None if porque else notas[0][1]
        diga(f'  ainda nao da para concluir: {porque}' if porque else f'  melhor: {saida[tipo]}')
    diga('\nProxima rodada: variar o vencedor, uma coisa por vez.')
    conselho = {'hook': '5 a 10 variacoes dele (mesma forma, outra cena, outra pessoa, outra primeira imagem)',
                'body': 'manter e testar um caminho diferente contra ele', 'cta': 'manter'}
    combinam, melhores = [[p['id'] for p in d[1:]] for d in dentro], {i for i in saida.values() if i}
    for tipo, i in saida.items():
        if i:
            pares = zip(saida, map(sorted, map(set, zip(*(ids for ids in combinam if i in ids)))))
            diga(f'  - {tipo} {i}: {conselho[tipo]}. Encaixa com: {"; ".join(f"{t} " + ", ".join(p) for t, p in pares if t != tipo)}')
    if len(melhores) > 1:
        juntos = ['_'.join(ids) for ids in combinam if melhores <= set(ids)]
        diga(f'  - os melhores juntos: {", ".join(juntos[:3])}' if juntos else
             f'  - ATENCAO: {" e ".join(sorted(melhores))} nao encaixam juntos ("nao_encaixa"): use cada um com os parceiros dele')
    if not melhores:
        diga('  - ainda nao da para concluir: deixe rodar ate as pecas passarem do minimo')
    return saida


# ------------------------------------------------------------------ cortar um video do motor em pecas
def _trocas(projeto, video, tp):
    """o que o render anotou: em que instante a imagem passa a ser a do body e a do CTA"""
    rel = ler(video.with_name('video.render.json'), padrao={})
    if any(rel.get(k) != v for k, v in assinaturas(projeto, video).items()):
        falhar('corte recusado: o video, os tempos ou o roteiro nao sao os do ultimo render. Renderize de novo.')
    if tp.get('qualidade') not in TEMPOS_REAIS:
        falhar('corte recusado: os tempos da fala sao estimados. Sincronize pela voz de verdade e renderize de novo.')
    if not rel.get('com_voz') or not tp.get('voz_sha') or rel.get('voz_sha') != tp['voz_sha']:
        falhar('corte recusado: a voz do video nao e a mesma da sincronizacao. Sincronize e renderize de novo.')
    return rel['trocas']


def cortar(pasta, projeto, ids, substituir=False):
    """separa saida/video.mp4 de um projeto em hook, body e cta: o som corta na pausa da fala e a imagem na troca
    de cena que o render anotou. ids ex.: H01,B01,C01 (use - para pular uma parte)"""
    precisa('ffmpeg', 'ffprobe')
    pasta, projeto = Path(pasta), Path(projeto)
    video = projeto / 'saida' / 'video.mp4'
    if not video.exists():
        falhar(f'{video} nao existe: renderize o projeto antes')
    rot, tp = ler(projeto / 'roteiro.json'), ler(projeto / 'tempos.json')
    ids = [x.strip() for x in ids.split(',')]
    if len(ids) != 3:
        falhar('passe tres ids em --pecas, na ordem hook,body,cta (ex.: H01,B01,C01 ou H02,-,-)')
    blocos = list(zip(rot['blocos'], tp['blocos']))
    if {t for _, _, t in TIPOS} - {b.get('parte') for b, _x in blocos}:
        falhar('o roteiro precisa ter hook, body e cta')
    cfg = ler(pasta / 'campanha.json', padrao={})
    for (plural, letra, _tipo), i in zip(TIPOS, ids):          # confere tudo antes de escrever qualquer coisa
        if i in ('-', ''):
            continue
        if not re.fullmatch(letra + r'\d{2,3}', i):
            falhar(f'id {i!r} invalido para {plural}')
        usa = next((p['arquivo'] for p in cfg.get(plural, []) if p.get('id') == i and p.get('arquivo')), f'{plural}/{i}.mp4')
        if (pasta / usa).resolve() != (pasta / plural / f'{i}.mp4').resolve():
            falhar(f'{i} usa "arquivo": "{usa}" no campanha.json, e a montagem continuaria com ele. Corte com outro id, ou tire o '
                   f'"arquivo" de {i} (a peca passa a ser {plural}/{i}.mp4) e rode de novo.')
        ja = [f.name for f in (pasta / plural).glob(f'{i}.*') if f.suffix.lower() in VIDEOS + ('.srt',)]
        if ja and (not substituir or set(ja) - {f'{i}.mp4', f'{i}.srt'}):
            falhar(f'{plural}/{ja[0]} ja existe. Use outro id, ou --substituir para trocar o .mp4 e a legenda.')
    trocas = _trocas(projeto, video, tp)
    total, q = arquivos.sondar(video)[0], lambda x: round(x * FPS)
    mudos = silencios(video, total)
    som = [0.0, *(sum(emenda(blocos, *par, mudos)) / 2 for par in (('hook', 'body'), ('body', 'cta'))), total]
    imagem = [0, q(trocas['body']), q(trocas['cta']), q(total)]
    feitos = []
    for k, ((plural, _letra, tipo), i) in enumerate(zip(TIPOS, ids)):
        if i in ('-', ''):
            continue
        a, b = som[k], som[k + 1]
        # so quadros da propria parte, no tempo do som; o que faltar repete o primeiro ou o ultimo dela
        antes, n = max(imagem[k] - q(a), 0), q(b) - q(a)
        vf = (f'trim=start_frame={max(imagem[k], q(a))}:end_frame={min(imagem[k + 1], q(b))},setpts=PTS-STARTPTS,'
              f'tpad=start={antes}:start_mode=clone:stop={n}:stop_mode=clone,trim=end_frame={n},setpts=PTS-STARTPTS')
        out = arquivos.pasta_de(pasta, plural) / f'{i}.mp4'
        with arquivos.temporario(out) as tmp:
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', video, *cor_comum(vf, video), '-af', f'atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS',
                   '-c:v', 'libx264', '-crf', '17', '-c:a', 'aac', '-b:a', '256k', tmp])
            os.replace(tmp, out)
        palavras = [w for bl, x in blocos if bl['parte'] == tipo for w in x.get('palavras', [])]
        gravar_srt(out.with_suffix('.srt'), [(g[0]['i'] - a, g[-1]['f'] - a, ' '.join(w['p'] for w in g))
                                             for g in (palavras[n:n + 4] for n in range(0, len(palavras), 4))])
        feitos.append(str(out))
        diga(f'  {out}  ({b - a:.2f} s)')
    return feitos


def registrar(sub):
    ajuda = 'muitos anuncios com poucas pecas: plano, montagem sem re-render e leitura de resultado'
    p = sub.add_parser('campanha', help=ajuda, description=ajuda)
    p.add_argument('projeto', metavar='pasta')
    p.set_defaults(comeca=lambda a: bool(a.cortar))
    g = p.add_mutually_exclusive_group()
    g.add_argument('--plano', action='store_true', help='a matriz e o que falta produzir (o mesmo que sem opcao)')
    g.add_argument('--cortar', metavar='PROJETO', help='separa o video de um projeto em pecas (com --pecas)')
    g.add_argument('--montar', action='store_true', help='a primeira vez monta uma amostra; com ela aprovada, um lote')
    g.add_argument('--aprovar', action='store_true', help='registra o sim da pessoa para a amostra')
    g.add_argument('--atual', action='store_true', help='lista so os anuncios vigentes: sao estes que sobem')
    g.add_argument('--ler', action='store_true', help='le o campanha.csv e diz o melhor hook, body e CTA')
    p.add_argument('--pecas', default='', help='ids na ordem hook,body,cta, ex.: H01,B01,C01 ou H02,-,-')
    p.add_argument('--substituir', action='store_true', help='com --cortar: troca peca que ja existe')
    p.add_argument('--amostra', action='store_true', help='com --montar: so uma combinacao')
    p.add_argument('--lote', type=int, default=50)
    p.add_argument('--min-impressoes', type=int, default=1000)
    p.add_argument('--min-cliques', type=int, default=100)


def executar(a):
    if a.cmd != 'campanha':
        return None
    from .projeto import achar
    pasta = Path(a.projeto)
    if a.cortar:
        cortar(pasta, achar(a.cortar), a.pecas, a.substituir)
    elif a.aprovar:
        aprovar(pasta)
    elif a.montar:
        montar(pasta, max(1, a.lote), a.amostra)
    elif a.atual:
        atual(pasta)
    elif a.ler:
        resultado(pasta, a.min_impressoes, a.min_cliques)
    else:
        mostrar_plano(pasta)
    return 0

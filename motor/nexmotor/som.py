"""Som do filme. Nenhum som e gerado por codigo: entram a voz, uma trilha de arquivo e, so quando pedido
(--sfx ou o comando `som`), efeitos de ARQUIVO escolhidos numa biblioteca. A mesma funcao (faixa) monta o audio
do filme inteiro e o da amostra, que e um recorte dele.

eventos.json   momentos que pedem som, no instante em que se ve o impacto:
               [{"t": 1.2, "o_que_acontece": "...", "som_sugerido": "whoosh", "forca": "fraca|media|forte"}]
               com "arquivo": "midia/som-x-1.ogg" entra aquele som do projeto, sem precisar de biblioteca
ambiente       brief.json "ambiente" (arquivo do projeto) e "ambiente_volume": o som do lugar, por baixo de tudo e
               separado da musica; nao abaixa quando alguem fala
biblioteca     biblioteca.json: {"sfx": [{"arquivo", "tipo", "licenca", "impacto_s", "volume_rms50_dbfs"}]} ou uma lista
               com {"arquivo", "tipo", "licenca", "ganho", "inicio_real"}; arquivos dentro da mesma pasta.
               Procurada em NEX_BIBLIOTECA, <projeto>/sons/ e ~/.nex-video-gen/sons/."""
import functools
import os
import math
import re
import shutil
from pathlib import Path

from . import voz, vozestudio
from .util import (diga, duracao, falhar, gravar, guardar_editado, ler, no_projeto, precisa, publicar, rodar, sha, temporario,
                   slug)

SR = 48000
SOB_A_FALA_DB = -14.0                                          # quanto a trilha desce no video curto
ENTRE_EFEITOS = 0.35          # nunca dois efeitos juntos
NIVEL = {'fraca': -18.0, 'media': -15.0, 'forte': -11.0}      # dB em relacao a voz (pico de 50 ms)
VOZ_DB = -15.0                                                 # onde a voz fica depois do nivelamento
AR_DO_CLIPE = 0.12                                             # do som do lugar que fica por baixo da fala de um clipe (18 dB abaixo do que era)
FORCAS = {'fraca': 'fraca', 'fraco': 'fraca', 'leve': 'fraca', 'baixa': 'fraca', 'media': 'media', 'medio': 'media', 'forte': 'forte',
          'alta': 'forte'}
PALAVRAS = [('carimbo|selo', 'carimbo'), ('mensagem-nasc|nasc.*mensagem', 'mensagem-nasce'), ('notifica|mensagem', 'notificacao'),
            ('recolh|converg|puxa|suga', 'puxao-cartoes'), ('whoosh.*long|long.*whoosh', 'whoosh-longo'), ('whoosh|vento', 'whoosh'),
            ('swish|desliz', 'swish'), ('transic', 'transicao'), ('mouse|cliq|click', 'clique'), ('toque|selec', 'toque-tela'),
            ('teclad|tecla|digit', 'teclado'), ('pop|bolha|estalo', 'pop'), ('caixa|registrad|dinheiro|moeda', 'caixa-registradora'),
            ('obturador|foto|camera', 'obturador'), ('papel|pagina|folha', 'papel'), ('impacto|baque|batida|grave|pouso', 'impacto'),
            ('riser|subida|tensao', 'riser'), ('aplaus|palma', 'aplauso'), ('arranh|disco', 'arranhado'), ('ding|sino|acerto|check|sucesso', 'ding')]


# ------------------------------------------------------------------ biblioteca e momentos
@functools.lru_cache(256)
def _medir(arq, _mudou):
    """(pico de 50 ms em dB, silencio do comeco em s) de um som avulso"""
    r = rodar(['ffmpeg', '-hide_banner', '-nostats', '-i', arq, '-vn', '-af', 'silencedetect=noise=-45dB:d=0.02,astats=length=0.05', '-f', 'null', '-'])
    txt = r.stderr.decode('utf-8', 'replace')
    pico, comeco = re.findall(r'RMS peak dB: (-?[\d.]+)', txt), re.search(r'silence_start: (-?[\d.]+)[\s\S]*?silence_end: ([\d.]+)', txt)
    return float(pico[-1]) if pico else VOZ_DB, float(comeco[2]) if comeco and float(comeco[1]) <= 0.01 else 0.0


def biblioteca(pasta=None):
    """(pasta da biblioteca, lista de sons) ou None. Os sons do projeto citados no eventos.json entram na lista."""
    bib, avulsos = _biblioteca(pasta), []
    for nome in sorted({str(e['arquivo']) for e in (eventos(pasta) if pasta else []) if e.get('arquivo')}):
        arq = no_projeto(pasta, nome)
        if arq.is_file():
            db, comeco = _medir(arq, arq.stat().st_mtime_ns)
            avulsos.append({'arquivo': nome, 'tipo': 'do-projeto', 'raiz': Path(pasta), 'volume_rms50_dbfs': db, 'inicio_real': comeco})
    return (bib[0] if bib else Path(pasta), avulsos + (bib[1] if bib else [])) if avulsos else bib


def _biblioteca(pasta):
    voz.carregar_env(pasta)
    lugares = [os.environ.get('NEX_BIBLIOTECA'), Path(pasta) / 'sons' if pasta else None, Path.home() / '.nex-video-gen' / 'sons']
    for lugar in filter(None, lugares):
        p = Path(lugar)
        p = p / 'biblioteca.json' if p.suffix != '.json' else p
        if not p.exists():
            continue
        d = ler(p)
        lista = d if isinstance(d, list) else d.get('sfx') or d.get('sons') or []
        lista = [x for x in lista if isinstance(x, dict) and x.get('arquivo') and x.get('tipo')]
        if lista:
            return p.parent, lista
    return None


def eventos(pasta, converter=False):
    """os momentos que pedem som. Um sons.json de projeto antigo vira eventos.json."""
    pasta = Path(pasta)
    arq = pasta / 'eventos.json'
    if not arq.exists() and (pasta / 'sons.json').exists() and not (pasta / 'saida' / '.sons-auto').exists():
        ev = [{'t': e['t'], 'o_que_acontece': 'marcado no sons.json antigo', 'som_sugerido': e.get('som', ''),
               'forca': e.get('ganho', 0.5), 'pan': e.get('pan', 0)} for e in ler(pasta / 'sons.json', padrao=[]) if isinstance(e, dict) and 't' in e]
        if converter and ev:
            gravar(arq, ev)
            diga('projeto antigo: sons.json virou eventos.json (momentos; o som sintetizado nao existe mais).')
    else:
        ev = ler(arq, padrao=[])
        ev = ev.get('eventos', []) if isinstance(ev, dict) else ev
    for k, e in enumerate(ev, 1):
        if not isinstance(e, dict) or not isinstance(e.get('t'), (int, float)):
            falhar(f'evento {k} do eventos.json invalido: cada um precisa de "t" (segundos)')
    return sorted(ev, key=lambda e: e['t'])


def forca(e):
    """'fraca', 'media' ou 'forte' (numero de 0 a 1 dos projetos antigos tambem vale)"""
    f = e.get('forca')
    if isinstance(f, (int, float)):
        return 'fraca' if f < 0.45 else 'media' if f < 0.85 else 'forte'
    return FORCAS.get(slug(str(f or 'media')), 'media')


def _candidatos(e, lista):
    if e.get('arquivo'):
        nome = Path(str(e['arquivo'])).stem
        return [s for s in lista if s['arquivo'] == e['arquivo']] or [s for s in lista if Path(s['arquivo']).stem == nome]
    pedido = slug(str(e.get('tipo') or e.get('som_sugerido') or ''))
    if not pedido or pedido.startswith('silencio'):
        return []
    achados = [(m.start(), i, t) for i, (rx, t) in enumerate(PALAVRAS) if (m := re.search(rx, pedido))]
    for nome in (pedido, min(achados)[2] if achados else pedido):
        cands = [s for s in lista if slug(str(s['tipo'])) == nome or slug(str(s['tipo'])).startswith(nome + '-')]
        if cands:
            return cands
    return []


def _volume(som, f):
    if 'ganho' not in som and 'ganho_db' not in som and isinstance(som.get('volume_rms50_dbfs'), (int, float)):
        return 10 ** ((VOZ_DB + NIVEL[f] - som['volume_rms50_dbfs']) / 20)
    g = float(som.get('ganho', 1.0))
    if 'ganho_db' in som or g < 0:
        g = 10 ** (float(som.get('ganho_db', g)) / 20)
    return g * 10 ** ((NIVEL[f] - NIVEL['forte']) / 20)


def escolher(evs, bib, dur):
    """[(inicio em s, corte do comeco do arquivo, arquivo, volume, pan)]: um som por momento, variando o arquivo,
    com o impacto (ou o comeco real) no instante do evento e nunca dois juntos"""
    raiz, lista = bib
    peso = {'fraca': 0, 'media': 1, 'forte': 2}
    aceitos = []
    for e in sorted(evs, key=lambda e: (-peso[forca(e)], e['t'])):
        if 0 <= e['t'] < dur and all(abs(e['t'] - a['t']) >= ENTRE_EFEITOS for a in aceitos):
            aceitos.append(e)
    vez, out, sem = {}, [], []
    for e in sorted(aceitos, key=lambda e: e['t']):
        cands = _candidatos(e, lista)
        if not cands:
            sem.append(e)
            continue
        chave = str(e.get('arquivo') or cands[0]['tipo'])
        s = cands[vez.get(chave, 0) % len(cands)]
        vez[chave] = vez.get(chave, 0) + 1
        arq = no_projeto(s.get('raiz') or raiz, s['arquivo'])
        if not arq.exists():
            falhar(f'a biblioteca cita um arquivo que nao existe: {arq}')
        ini = e['t'] - max(0.0, float(s.get('inicio_real', s.get('impacto_s', 0)) or 0))
        out.append((max(0.0, ini), max(0.0, -ini), arq, _volume(s, forca(e)), max(-1.0, min(1.0, float(e.get('pan') or 0)))))
    if sem:
        diga(f'AVISO: {len(sem)} momento(s) sem som correspondente ficaram sem efeito: '
             + '; '.join(f'{e["t"]:.1f}s {e.get("arquivo") or e.get("som_sugerido") or e.get("tipo") or "?"}' for e in sem[:6]))
    return out


# ------------------------------------------------------------------ escolhas guardadas
def opcoes(pasta):
    d = ler(Path(pasta) / 'saida' / 'mix.json', padrao={})
    return {'trilha': d.get('trilha'), 'sfx': bool(d.get('sfx'))}


def _volume_do_brief(pasta, campo, padrao):
    v = ler(Path(pasta) / 'brief.json', padrao={}).get(campo, padrao)
    if not isinstance(v, (int, float)) or not 0 <= v <= 1:
        falhar(f'"{campo}" no brief.json: um numero de 0 a 1.')
    return float(v)


def volume_da_trilha(pasta):
    """brief.json "trilha_volume" (0 a 1): o quanto a musica aparece nas pausas; sob a fala ela ainda abaixa"""
    return _volume_do_brief(pasta, 'trilha_volume', 0.35)


def ambiente(pasta):
    """(arquivo, volume) do som do lugar, ou None"""
    nome = ler(Path(pasta) / 'brief.json', padrao={}).get('ambiente')
    if not nome:
        return None
    arq = no_projeto(pasta, str(nome))
    if not arq.is_file():
        falhar(f'"ambiente" no brief.json aponta para um arquivo que nao existe: {arq}')
    return arq, _volume_do_brief(pasta, 'ambiente_volume', 0.2)


def _guardar_trilha(pasta, trilha):
    """o projeto so guarda caminho de dentro dele: trilha de fora e copiada para audio/"""
    t = Path(trilha).resolve()
    base = Path(pasta).resolve()
    if base in t.parents and base / 'saida' not in t.parents:          # a propria mixagem vira copia, nunca fonte
        return t.relative_to(base).as_posix()
    dest = no_projeto(pasta, f'audio/trilha-{sha(t)[:8]}{t.suffix.lower()}', escrita=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        shutil.copy(t, dest)
    return dest.relative_to(pasta).as_posix()


def trilha_do_projeto(pasta, trilha=None):
    """a trilha pedida agora, ou a da ultima mixagem. Devolve (arquivo ou None, o que guardar)."""
    if trilha == 'cama' or (trilha is None and opcoes(pasta)['trilha'] == 'cama'):
        diga('AVISO: a trilha "cama" (feita por codigo) foi removida; o video segue sem musica. Use --trilha com uma musica de verdade.')
        return None, None
    if trilha:
        if not Path(trilha).is_file():
            falhar(f'trilha nao encontrada: {trilha}')
        rel = _guardar_trilha(pasta, trilha)
        return Path(pasta) / rel, rel
    rel = opcoes(pasta)['trilha']
    if not rel:
        return None, None
    arq = no_projeto(pasta, rel)
    if not arq.exists():
        diga(f'AVISO: a trilha guardada ({rel}) sumiu; o video segue sem musica.')
        return None, None
    return arq, rel


SEM_MUSICA = re.compile(r'(?:^|-)(?:(?:sem|nao-(?:ha|tem|tera|leva|entra))-(?:nenhuma-)?(?:musica|trilha)|(?:musica|trilha)-(?:nenhuma|nao))(?=-|$)')
SO_UM_TRECHO = re.compile(r'-(?:ate|nos|nas|entre|durante|enquanto|quando|depois|antes|so|aqui|nes[st]\w*|\d+|no-(?:comeco|inicio|fim|final|meio|trecho)'
                          r'|na-(?:cena|primeira|ultima|abertura|virada))(?:-|$)')


def sem_musica(pasta):
    """onde a direcao diz que o video nao tem musica, ou None: "trilha_volume": 0 no brief.json, ou "Sem musica" escrito na EDICAO.md ou
    na CENA.md. Linha de tabela fala de um trecho so, e "nunca sem musica" pede musica"""
    if ler(Path(pasta) / 'brief.json', padrao={}).get('trilha_volume') == 0:
        return 'brief.json, "trilha_volume": 0'
    for arq in (Path(pasta) / 'EDICAO.md', Path(pasta) / 'CENA.md'):
        texto = arq.read_text(encoding='utf-8', errors='replace') if arq.is_file() else ''
        for frase in (f for linha in texto.splitlines() if not linha.lstrip().startswith('|') for f in re.split(r'(?<=[.;!?])\s+', linha)):
            s = slug(frase, 999)
            m = SEM_MUSICA.search(s)
            if m and not re.search(r'(?:^|-)(?:nao|nunca|jamais|evit\w+)(?:-|$)', s[:m.start()]) and not SO_UM_TRECHO.match(s[m.end():]):
                return f'{arq.name}, "{frase.strip()[:80]}"'
    return None


# ------------------------------------------------------------------ musica sob a fala
# A regra vale para os tres jeitos de mixar (video curto, video longo e video no tempo da musica): a musica desce um
# pouco antes da palavra, fica parada enquanto se fala e so volta numa pausa de verdade.
ANTES, DEPOIS, JUNTAR = 0.14, 0.30, 0.45


def juntar_falas(falas):
    """[[inicio, fim]] sem as pausas curtas demais para a musica voltar"""
    out = []
    for a, b in sorted(falas):
        if out and a - out[-1][1] < JUNTAR:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def curva_da_musica(falas, fundo_db):
    """[(segundo, ganho em dB)] da musica: 0 longe da fala, fundo_db embaixo dela, em linha reta entre os pontos"""
    return [p for a, b in juntar_falas(falas) for p in ((a - ANTES, 0.0), (a, fundo_db), (b, fundo_db), (b + DEPOIS, 0.0))]


def _filtro_da_musica(falas, fundo_db):
    """a mesma curva, escrita para o ffmpeg"""
    partes = [f'min(clip((t-{a - ANTES:.3f})/{ANTES},0,1),clip(({b + DEPOIS:.3f}-t)/{DEPOIS},0,1))' for a, b in juntar_falas(falas)]
    return f"asetnsamples=n=256:p=0,volume='pow(10,{fundo_db / 20:.4f}*({'+'.join(partes)}))':eval=frame"


def medir(entrada):
    """(LUFS, pico real em dB) de um arquivo ou de amostras (n, 2) em float32 a 48 kHz; (-70, -70) se nao ha som"""
    arquivo = isinstance(entrada, (str, Path))
    if arquivo and not rodar(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', entrada]).stdout.strip():
        return -70.0, -70.0
    r = rodar(['ffmpeg', '-nostats', '-hide_banner', *(['-i', entrada] if arquivo else ['-f', 'f32le', '-ac', '2', '-ar', SR, '-i', '-']),
               '-map', '0:a:0', '-af', 'ebur128=peak=true:framelog=verbose', '-f', 'null', '-'], entrada=None if arquivo else entrada.astype('<f4').tobytes())
    txt = r.stderr.decode(errors='replace')
    txt = txt[txt.rfind('Summary:'):]
    i, p = re.search(r'I:\s+(-?[\d.]+|-inf) LUFS', txt), re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', txt)
    return (max(-70.0, float(i[1])) if i else -70.0), (max(-70.0, float(p[1])) if p else -70.0)


ALVO_LUFS, TETO_DB = -14.0, -1.0


FUNDO_LUFS, FUNDO_SOBE = -16.0, 6.0


def ganho_do_fundo(arq):
    """dB, sempre os mesmos do comeco ao fim, que poem um som de fundo no volume de referencia. Gravacao baixa sobe no maximo 6 dB: mais que
    isso e chiado. O que e silencio fica silencio"""
    lufs, _ = medir(arq)
    falta = FUNDO_LUFS - lufs
    if falta > 12:
        diga(f'AVISO: {Path(arq).name} e quase mudo ({lufs:.0f} LUFS) e subiu so {FUNDO_SOBE:g} dB, para nao virar chiado. Se ele precisa ser ouvido, '
             'use uma gravacao mais alta ou aumente o "ambiente_volume" no brief.json.')
    return min(falta, FUNDO_SOBE)


def ganho_fixo(arq, alvo):
    """dB, um valor so para o arquivo inteiro, que levam o som ao volume pedido. (O loudnorm de uma passada muda o volume no meio: a musica
    respira e a voz bombeia.) A soma e em ponto flutuante: quem segura o pico e o limitador do `nivelar`"""
    lufs, _ = medir(arq)
    return 0.0 if lufs <= -60 else min(alvo - lufs, 24.0)


def nivelar(entrada, saida, alvo=ALVO_LUFS, teto=TETO_DB, sobe=None):
    """leva o som ao volume das redes com um ganho so (a musica nao sobe e desce) e um limitador que trabalha a 192 kHz, para o
    pico entre as amostras tambem nao passar. Quem manda e a medida do som ja codificado: o AAC passa do limitador. alvo None: so segura o pico. sobe: quantos dB pode subir. Devolve (LUFS, pico) do que vai para o video"""
    lufs, _ = medir(entrada)
    alvo = alvo if sobe is None or alvo is None else min(alvo, lufs + sobe)
    calado = lufs <= -60                                     # sem som nenhum: fica em silencio
    ganho, limite = 0.0 if calado or alvo is None else alvo - lufs, teto - 0.5
    with temporario(Path(saida).with_suffix('.m4a')) as aac:
        for _ in range(6):
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', entrada, '-af',
                   f'volume={ganho:.2f}dB,aresample=192000,alimiter=limit={10 ** (limite / 20):.4f}:attack=3:release=60:level=false:latency=true,aresample={SR}',
                   '-ar', SR, '-c:a', 'pcm_s16le', saida])
            rodar(['ffmpeg', '-v', 'error', '-y', '-i', saida, '-c:a', 'aac', '-b:a', '256k', aac])
            lufs, pico = medir(aac)
            pico = max(pico, medir(saida)[1])                    # o arquivo sem compressao tambem e entregue
            falta = 0 if calado or alvo is None else alvo - lufs
            if abs(falta) <= .3 and pico <= teto:
                break
            ganho += falta
            limite -= max(0, pico - teto + .1) if pico > teto else 0
    return lufs, pico


# ------------------------------------------------------------------ mixagem
def faixa(pasta, dur, trilha=None, sfx=None, clipes=()):
    """o audio do filme inteiro -> saida/mix.wav. dur: segundos do filme. trilha/sfx: None = o que foi usado por
    ultimo. base: audio pronto (de um motor de fora) no lugar da voz. Devolve (arquivo, info)."""
    precisa('ffmpeg', 'ffprobe')
    pasta = Path(pasta)
    out = no_projeto(pasta, 'saida/mix.wav', escrita=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    musica, guardar = trilha_do_projeto(pasta, trilha)
    bib, evs = biblioteca(pasta), eventos(pasta, converter=True)
    ligado = opcoes(pasta)['sfx'] if sfx is None else bool(sfx)
    if sfx and not bib:
        falhar('--sfx precisa de sons reais: baixe com  nex.py material <projeto> som <busca>  e cite o arquivo no eventos.json, '
               'ou aponte uma biblioteca (biblioteca.json em <projeto>/sons/, ~/.nex-video-gen/sons/ ou NEX_BIBLIOTECA).')
    efeitos = escolher(evs, bib, dur) if ligado and bib else []
    if evs and not efeitos:
        diga(f'AVISO: {len(evs)} momento(s) em eventos.json sem efeito sonoro'
             + (' (sem biblioteca de sons).' if not bib else ' (use --sfx para usar a biblioteca).' if not ligado else '.'))
    fala = pasta / 'audio' / 'voz.wav'
    tem_voz = fala.exists()
    ent, filtros, rot, falas = [], [], [], []
    for c in clipes:
        if not (math.isfinite(c['vel']) and c['vel'] >= 0):
            falhar(f'velocidade {c["vel"]} nao existe no clipe {Path(c["arq"]).parent.name}. Use 1 (normal), 0.5 (metade) ou 0 (parado, sem som).')
    clipes = [c for c in clipes if c['vel'] > 0]              # quadro parado nao tem som

    def entrada(arq, filtro, *antes, grupo=rot):
        nome = f'[a{len(ent_n)}]'
        filtros.append(f'[{len(ent_n)}:a]{filtro}{nome}')
        ent.extend([*antes, '-i', arq])
        ent_n.append(arq)
        grupo.append(nome)

    ent_n = []
    vozes = []                                                # como cada fala do filme foi tratada
    if tem_voz:
        fala, ficha = vozestudio.tratada(pasta, fala)
        vozes.append({'arquivo': 'audio/voz.wav', 'como': ficha['como']})
        entrada(fala, f'volume={ganho_fixo(fala, VOZ_DB):.2f}dB,aresample={SR},aformat=channel_layouts=stereo,apad', grupo=falas)
    narracao = tem_voz
    for c in clipes:                                      # a fala do proprio clipe, no tempo da cena
        ms, vel = int(round(c['t'] * 1000)), c['vel']
        tempos = []                                       # o atempo nao aceita menos de 0,5 por passo
        while vel < 0.5:
            tempos.append(0.5)
            vel /= 0.5
        tempo = ','.join(f'atempo={x:.4f}' for x in tempos + [vel])
        vel = c['vel']
        som_dele = c['arq']
        if narracao:                                      # por tras da narracao, e fundo
            nivel = f'volume={ganho_do_fundo(som_dele):.2f}dB'
        else:                                             # a pessoa fala no clipe: voz de estudio, com um pouco do lugar por baixo
            som_dele, ficha = vozestudio.tratada(pasta, som_dele, devolver=AR_DO_CLIPE)
            vozes.append({'arquivo': str(c['arq']), 'como': ficha['como']})
            nivel = f'volume={ganho_fixo(som_dele, VOZ_DB):.2f}dB'
        entrada(som_dele, f"atrim=0:{c['dur'] * vel:.3f},asetpts=PTS-STARTPTS,{tempo},{nivel},aresample={SR},"
                          f"aformat=channel_layouts=stereo,volume={0.12 if narracao else 1},adelay={ms}|{ms},apad",
                *(['-stream_loop', '-1'] if c.get('rep') else []), '-ss', f"{c.get('ini', 0):.3f}", grupo=falas)
        tem_voz = True
    if clipes:
        diga(f'som do clipe: {len(clipes)} trecho(s), ' + ('baixo, por tras da narracao.' if narracao else 'como voz principal.')
             + ' Para descartar: "som": false no clipe.')
    so_falas, cama = len(ent), []
    if musica:
        entrada(musica, f'volume={ganho_fixo(musica, FUNDO_LUFS):.2f}dB,aresample={SR},aformat=channel_layouts=stereo,volume={volume_da_trilha(pasta) if tem_voz else 1},'
                        f'afade=t=in:d=0.4,afade=t=out:st={max(0, dur - 0.8):.2f}:d=0.8', '-stream_loop', '-1', grupo=cama)
    lugar = ambiente(pasta)
    if lugar:
        entrada(lugar[0], f'volume={ganho_do_fundo(lugar[0]):.2f}dB,aresample={SR},aformat=channel_layouts=stereo,volume={lugar[1]},'
                          f'afade=t=in:d=0.6,afade=t=out:st={max(0, dur - 0.8):.2f}:d=0.8', '-stream_loop', '-1')
    for ini, corte, arq, volume, pan in efeitos:
        ms = int(round(ini * 1000))
        lados = f'pan=stereo|c0={1 - max(0, pan):.3f}*c0|c1={1 + min(0, pan):.3f}*c1,' if pan else ''
        entrada(arq, f'atrim=start={corte:.3f},asetpts=PTS-STARTPTS,aresample={SR},aformat=channel_layouts=stereo,'
                     f'volume={volume:.3f},{lados}adelay={ms}|{ms},apad')
    junta = lambda nomes: ''.join(nomes) + (f'amix=inputs={len(nomes)}:duration=longest:normalize=0,' if len(nomes) > 1 else '')      # noqa: E731
    with temporario(out) as destino:
        if falas and cama:                                    # a musica abaixa enquanto alguem fala e volta nas pausas
            so_fala = destino.with_name('.fala-' + destino.name)
            try:
                k = len(falas)                                # as falas sao as primeiras entradas
                rodar(['ffmpeg', '-v', 'error', '-y', *ent[:so_falas], '-filter_complex', ';'.join(filtros[:k]) + ';' + junta(falas) + 'anull[a]',
                       '-map', '[a]', '-t', f'{dur:.3f}', '-ac', '1', '-c:a', 'pcm_s16le', so_fala])
                onde = voz.trechos_com_som(so_fala)
            finally:
                so_fala.unlink(missing_ok=True)
            if onde:
                filtros.append(f'{cama[0]}{_filtro_da_musica(onde, SOB_A_FALA_DB)}[cama]')
                cama = ['[cama]']
        rot = falas + cama + rot
        if not rot:
            rodar(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'anullsrc=r={SR}:cl=stereo', '-t', f'{dur:.3f}', destino])
        else:                                                 # com fala ou musica o filme sai em -14 LUFS
            fc = ';'.join(filtros) + ';' + junta(rot) + 'anull[a]'
            with temporario(destino) as soma:                 # 32 bits: a soma pode passar de 0 dB antes de nivelar
                rodar(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex', fc, '-map', '[a]', '-t', f'{dur:.3f}', '-ar', SR, '-ac', '2',
                       '-c:a', 'pcm_f32le', soma])
                so_fundo = lugar and not (falas or cama)      # sem fala nem musica por cima, o fundo so recupera o que o volume dele tirou
                nivelar(soma, destino, ALVO_LUFS if falas or cama or lugar else None,
                        sobe=-20 * math.log10(max(lugar[1], .01)) if so_fundo else None)
        if not destino.exists() or destino.stat().st_size < 1000:
            falhar('a mixagem saiu vazia; confira o ffmpeg e os arquivos de audio.')
        guardar_editado(pasta, out)
        publicar(pasta, destino, out)
    gravar(out.with_name('mix.json'), {'trilha': guardar, 'sfx': ligado, 'vozes': vozes})
    return out, {'voz': tem_voz, 'trilha': bool(musica), 'ambiente': bool(lugar), 'efeitos': len(efeitos), 'sfx': ligado, 'vozes': vozes}


def mixar(pasta, trilha=None, auto=False, sfx=None, dur=None):
    """o comando `som`: voz + trilha + (com biblioteca) efeitos -> saida/mix.wav"""
    pasta = Path(pasta)
    if auto:
        diga('AVISO: --auto nao inventa mais efeitos. Escreva eventos.json a partir do que a fala diz.')
    if sfx is None and biblioteca(pasta) and eventos(pasta):
        sfx = True                                # quem roda `som` com biblioteca e momentos quer os efeitos
    tp = ler(pasta / 'tempos.json', padrao={})
    vz = pasta / 'audio' / 'voz.wav'
    total = dur or (tp['duracao'] + 0.7 if tp.get('duracao') else duracao(vz) + 0.7 if vz.exists() else
                    max([e['t'] for e in eventos(pasta)] + [9]) + 1)
    rot = ler(pasta / 'roteiro.json', padrao={}).get('blocos', [])
    clipes = []
    if rot and len(tp.get('blocos', [])) == len(rot):
        from . import cenas
        clipes = cenas.sons_dos_clipes(pasta, [dict(b, n=i + 1, inicio=t['inicio'], fim=t['fim']) for i, (b, t) in enumerate(zip(rot, tp['blocos']))])
    out, i = faixa(pasta, total, trilha, sfx, clipes=clipes)
    diga(f'mix: {out} ({total:.1f}s; {i["efeitos"]} efeitos' + (', com trilha' if i['trilha'] else '') + (', com ambiente' if i['ambiente'] else '') + (', com voz' if i['voz'] else ', SEM voz') + ')')
    return out


def lista():
    bib = biblioteca()
    if not bib:
        diga('Sem biblioteca de sons. Para um som livre, com a licenca anotada:  nex.py material <projeto> som "camera shutter"\n'
             'Para ter uma biblioteca sua: biblioteca.json (arquivo, tipo, licenca, ganho, inicio_real) em ~/.nex-video-gen/sons/ ou NEX_BIBLIOTECA.')
        return
    diga(f'biblioteca: {bib[0]}')
    for t in sorted({str(s['tipo']) for s in bib[1]}):
        itens = [s for s in bib[1] if str(s['tipo']) == t]
        diga(f'  {t:<20} {len(itens)} arquivo(s) · {", ".join(sorted({str(s.get("licenca", "?")) for s in itens}))}')

"""Referencias: tira quadros de um video/imagem de referencia, mede cores e ritmo, e propoe um estilo.json."""
import colorsys
from pathlib import Path

from PIL import Image, ImageOps

from . import decupagem, render, voz
from .util import cor, diga, duracao, falhar, gravar, luminancia, no_projeto, precisa, rodar

IMAGENS = ('.png', '.jpg', '.jpeg', '.webp')
QUADRO = 'p[0-9][0-9]*[ab]_[0-9][0-9][0-9].[0-9][0-9].jpg'     # como o estudo nomeia os quadros de cada plano


def _quadros(arquivo, destino, maximo=24):
    arquivo = Path(arquivo)
    if not arquivo.exists():
        falhar(f'nao achei a referencia: {arquivo}. Mande o arquivo do video (ou prints) para a conversa.')
    destino.mkdir(parents=True, exist_ok=True)
    for v in destino.glob('r_*.jpg'):
        v.unlink()
    if arquivo.suffix.lower() in IMAGENS:
        Image.open(arquivo).convert('RGB').save(destino / 'r_001.jpg', quality=90)
        return [destino / 'r_001.jpg'], 0.0, 0
    precisa('ffmpeg', 'ffprobe')
    dur = duracao(arquivo)
    passo = max(dur / maximo, 0.5)
    rodar(['ffmpeg', '-v', 'error', '-y', '-i', arquivo, '-vf', f'fps=1/{passo:.3f},scale=540:-2', '-frames:v', maximo,
           '-q:v', '3', destino / 'r_%03d.jpg'])
    return sorted(destino.glob('r_*.jpg')), dur, len(decupagem.cortes(arquivo, .28))


def _paleta(arqs):
    """cores dominantes de varios quadros: [(hex, fracao)], da mais presente para a menos"""
    faixa = Image.new('RGB', (64 * len(arqs), 114))
    for i, a in enumerate(arqs):
        faixa.paste(Image.open(a).convert('RGB').resize((64, 114)), (64 * i, 0))
    q = faixa.quantize(8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:24]
    total = faixa.width * faixa.height
    out = [('#%02X%02X%02X' % tuple(pal[i * 3:i * 3 + 3]), n / total) for n, i in sorted(q.getcolors(), reverse=True)]
    return out


def _sat(h):
    r, g, b, _ = cor(h)
    return colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[1]


def analisar(pasta, arquivo, so_estilo=False):
    """referencia/ ganha: quadros, folha.jpg, analise.json. Devolve a proposta de estilo."""
    pasta = Path(pasta)
    dest = pasta / 'referencia'
    arqs, dur, cortes = _quadros(arquivo, no_projeto(pasta, 'referencia/quadros', escrita=True))
    if not arqs:
        falhar('nao consegui tirar quadros da referencia. O arquivo e um video ou imagem validos?')
    imgs = [Image.open(a).convert('RGB') for a in arqs]          # a folha respeita a proporcao
    passo = dur / len(arqs) if dur else 0
    fl = render.folha(imgs, dest / 'folha.jpg', colunas=6, rotulos=[f'{i * passo:.0f}s' for i in range(len(imgs))])
    pal = _paleta(arqs)
    fundo = pal[0][0]
    escuro = luminancia(fundo) < 0.5
    cand = [(h, f) for h, f in pal[1:] if f > 0.01]
    texto = max(cand, key=lambda x: abs(luminancia(x[0]) - luminancia(fundo)), default=('#FFFFFF' if escuro else '#111111', 0))[0]
    if abs(luminancia(texto) - luminancia(fundo)) < 0.6:
        texto = '#FFFFFF' if escuro else '#111111'
    vivas = [(h, f) for h, f in cand if _sat(h) > 0.45 and h != texto]
    destaque = max(vivas, key=lambda x: _sat(x[0]) * (0.3 + x[1]), default=(None, 0))[0]
    if _sat(fundo) > 0.55 and 0.25 < luminancia(fundo) < 0.8:
        base = 'pop'
    elif escuro:
        base = 'neon' if destaque and colorsys.rgb_to_hsv(*[c / 255 for c in cor(destaque)[:3]])[0] > 0.45 else 'impacto'
    else:
        base = 'editorial' if _sat(fundo) > 0.08 else 'limpo'
    ritmo = round(cortes / dur, 2) if dur else None
    estilo = {'base': base, 'fundo': fundo, 'texto': texto}
    if destaque:
        estilo['destaque'] = destaque
    analise = {'arquivo': str(arquivo), 'duracao': round(dur, 1), 'cortes': cortes, 'cortes_por_segundo': ritmo,
               'paleta': [{'cor': h, 'parte': round(f, 3)} for h, f in pal], 'estilo_proposto': estilo, 'folha': str(fl)}
    trans = None
    if not so_estilo and dur:
        wav = dest / 'audio.wav'
        r = rodar(['ffmpeg', '-v', 'error', '-y', '-i', arquivo, '-vn', '-ac', '1', '-ar', '16000', wav], verificar=False)
        if r.returncode == 0 and wav.exists() and wav.stat().st_size > 2000:
            ouv = voz.ouvir_whisper(wav)
            if ouv:
                trans = ' '.join(w['p'] for w in ouv)
                (dest / 'transcricao.txt').write_text(trans + '\n', encoding='utf-8')
                gravar(dest / 'palavras.json', ouv)
                analise['palavras_por_segundo'] = round(len(ouv) / dur, 2)
        analise['transcricao'] = 'referencia/transcricao.txt' if trans else None
    gravar(dest / 'analise.json', analise)
    diga(f'\nReferencia: {Path(arquivo).name}' + (f' ({dur:.1f}s, {cortes} cortes' + (f', {ritmo}/s)' if ritmo is not None else ')') if dur else ''))
    diga(f'folha de quadros (olhe esta imagem): {fl}')
    diga('paleta: ' + '  '.join(f'{h} {f:.0%}' for h, f in pal[:6]))
    diga(f'estilo proposto: {estilo}')
    if not so_estilo:
        diga(f'transcricao: {dest / "transcricao.txt"}' if trans else
             'transcricao: nao disponivel aqui (sem faster-whisper). Leia o texto da tela na folha de quadros, '
             'ou peca ao usuario para colar a transcricao/legenda do video.')
    return analise


def gravar_estilo(pasta, analise):
    p = Path(pasta) / 'estilo.json'
    gravar(p, analise['estilo_proposto'])
    diga(f'escrevi {p} (ajuste as cores e a "base" depois de olhar a folha)')
    return p


# ------------------------------------------------------------------ estudo para recriar um formato
def estudar(pasta, arquivo, maximo=40):
    """mede uma referencia para recria-la: cortes, um quadro grande por plano, paleta, ritmo, e um ESTUDO.md para preencher"""
    precisa('ffmpeg', 'ffprobe')
    pasta, arquivo = Path(pasta), Path(arquivo)
    if not arquivo.exists():
        falhar(f'nao achei a referencia: {arquivo}')
    planos_dir = no_projeto(pasta, 'referencia/estudo/planos', escrita=True)
    dest = planos_dir.parent
    planos_dir.mkdir(parents=True, exist_ok=True)
    for v in planos_dir.glob(QUADRO):                             # so os quadros do estudo anterior
        v.unlink()
    decupagem.escolher_referencia(pasta, arquivo)                             # a referencia anterior continua na pasta
    dur = duracao(arquivo)
    info = rodar(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', arquivo]).stdout.decode().strip().split(',')
    cortes = [0.0] + [x for x in decupagem.cortes(arquivo, .22) if 0.15 < x < dur - 0.1]
    limpos = []
    for c in cortes:                                   # junta cortes a menos de 0,3 s (flash, transicao)
        if not limpos or c - limpos[-1] >= 0.3:
            limpos.append(round(c, 2))
    planos = [{'n': i + 1, 'inicio': a, 'fim': b, 'dur': round(b - a, 2)} for i, (a, b) in enumerate(zip(limpos, limpos[1:] + [round(dur, 2)]))]
    if len(planos) < 3:                                # video sem cortes secos (movimento continuo): amostra a cada 2 s
        passo = max(2.0, dur / maximo)
        planos = [{'n': i + 1, 'inicio': round(i * passo, 2), 'fim': round(min(dur, (i + 1) * passo), 2), 'dur': round(passo, 2), 'amostra': True}
                  for i in range(int(dur / passo) + (1 if dur % passo > 0.5 else 0))]
    usar = planos if len(planos) <= maximo else [planos[int(i * len(planos) / maximo)] for i in range(maximo)]
    imgs, rot = [], []
    for p in usar:
        for tag, t in (('a', p['inicio'] + min(0.25, p['dur'] * 0.3)), ('b', p['inicio'] + p['dur'] * 0.75)):
            out = planos_dir / f'p{p["n"]:02d}{tag}_{t:06.2f}.jpg'
            rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', arquivo, '-frames:v', '1', '-vf', 'scale=720:-2', '-q:v', '3', out], verificar=False)
            if out.exists():
                imgs.append(Image.open(out).convert('RGB'))
                rot.append(f'p{p["n"]}{tag} {t:.1f}s')
    folhas = []
    for k in range(0, len(imgs), 12):
        folhas.append(str(render.folha(imgs[k:k + 12], dest / f'folha-{k // 12 + 1}.jpg', colunas=6, rotulos=rot[k:k + 12])))
    pal = _paleta(sorted(planos_dir.glob(QUADRO))[:60])
    durs = sorted(p['dur'] for p in planos)
    dados = {'arquivo': arquivo.name, 'duracao': round(dur, 2), 'largura': int(info[0]), 'altura': int(info[1]), 'fps': info[2],
             'planos': planos, 'n_planos': len(planos), 'plano_mediano': durs[len(durs) // 2], 'plano_mais_curto': durs[0], 'plano_mais_longo': durs[-1],
             'paleta': [{'cor': h, 'parte': round(f, 3)} for h, f in pal], 'folhas': folhas}
    wav = dest / 'audio.wav'
    rr = rodar(['ffmpeg', '-v', 'error', '-y', '-i', arquivo, '-vn', '-ac', '1', '-ar', '16000', wav], verificar=False)
    if rr.returncode == 0 and wav.exists() and wav.stat().st_size > 2000:
        ouv = voz.ouvir_whisper(wav)
        if ouv:
            (dest / 'transcricao.txt').write_text(' '.join(w['p'] for w in ouv) + '\n', encoding='utf-8')
            gravar(dest / 'palavras.json', ouv)
            dados['palavras_por_segundo'] = round(len(ouv) / dur, 2)
        dados['trechos_de_fala'] = len(voz.trechos_de_fala(wav))
    gravar(dest / 'estudo.json', dados)
    md = dest / 'ESTUDO.md'
    if not md.exists():
        linhas = [f'# Estudo da referencia: {arquivo.name}', '',
                  '## Medido pelo motor (nao altere)', '',
                  f'- Duracao: {dur:.1f}s · {info[0]}x{info[1]} · {info[2]} fps',
                  f'- Planos: {len(planos)} · mediano {dados["plano_mediano"]}s · mais curto {durs[0]}s · mais longo {durs[-1]}s',
                  f'- Paleta (cor e parte da tela): ' + ', '.join(f'{h} {f:.0%}' for h, f in pal[:8]),
                  f'- Fala: {dados.get("palavras_por_segundo", "sem transcritor; conte pela legenda")} palavras/s',
                  '', '| plano | inicio | fim | dur | o que se ve (preencha) | movimento (preencha) |', '|---|---|---|---|---|---|']
        linhas += [f'| {p["n"]} | {p["inicio"]} | {p["fim"]} | {p["dur"]} |  |  |' for p in planos]
        linhas += ['', '## Preencha olhando as folhas (numeros e nomes, nao adjetivos)', '',
                   '### 1. Estrutura da tela', '- Zonas fixas (cabecalho, barra, personagem, legenda): onde ficam (y de/ate em 1920) e o que mostram:', '- O que muda de plano para plano e o que nunca muda:', '',
                   '### 2. Cores', '- Fundo:  · Texto:  · Destaque:  · Secundarias:', '- Cartoes/paineis: preenchimento, borda (cor e espessura), raio, sombra/brilho:', '',
                   '### 3. Letras', '- Titulos: familia parecida, peso, caixa alta?, tamanho em px a 1080, cor, contorno/sombra:', '- Texto corrido:', '- Legenda: posicao y, tamanho, quantas palavras por vez, como marca a palavra dita:', '',
                   '### 4. Componentes (um por linha: nome, o que e, tamanho e posicao aproximados)', '- ', '',
                   '### 5. Movimento', '- Como um elemento entra (direcao, distancia, duracao em quadros, tem ricochete?):', '- Como sai:', '- Transicao entre planos (corte seco, fade, deslize, zoom):', '- Movimento continuo (camera, fundo, particulas, personagem em loop):', '',
                   '### 6. Som', '- Voz (ritmo, tom):  · Trilha:  · Efeitos em quais eventos:', '',
                   '### 7. Materiais', '- Logos, telas, fotos, videos, memes, musica e efeitos que a referencia usa: de onde vem cada um (nex.py material) e em que cena entra.',
                   '- O que faltou e o que entrou no lugar (uma linha por item):', '',
                   '### 8. Notas da comparacao lado a lado (0 a 10 por area, a cada rodada)', '| rodada | estrutura | cores | letras | componentes | movimento | o que corrigir |', '|---|---|---|---|---|---|---|']
        md.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    diga(f'\nEstudo da referencia: {dur:.1f}s, {len(planos)} planos (mediano {dados["plano_mediano"]}s), {info[0]}x{info[1]}')
    diga('folhas para olhar (dois quadros por plano): ' + ', '.join(folhas))
    diga(f'quadros grandes de cada plano: {dest / "planos"}')
    diga(f'ficha para preencher: {md}')
    return dados


def comparar(pasta, motor, ref_t, nosso_t=None):
    """monta a referencia e o nosso quadro lado a lado, para conferir a recriacao"""
    from . import anim
    pasta = Path(pasta)
    ref = decupagem.referencia(pasta) or next(iter(sorted((pasta / 'referencia').glob('video.*'))), None)
    if not ref:
        falhar('nao ha referencia neste projeto. Rode antes:  nex.py decupar <projeto> <video>  (ou estudar)')
    tr = [float(x) for x in str(ref_t).split(',')]
    tn = [float(x) for x in str(nosso_t).split(',')] if nosso_t else tr
    if len(tr) != len(tn):
        falhar('passe a mesma quantidade de tempos para a referencia e para o nosso video')
    tmp = pasta / 'saida' / '.comparar'
    tmp.mkdir(parents=True, exist_ok=True)
    pares = []
    out = anim.estudio_fotos(pasta, motor, ','.join(str(x) for x in tn))
    nossos = sorted(out.glob('*.*'), key=lambda p: p.stat().st_mtime)[-len(tn):]
    for i, t in enumerate(tr):
        f = tmp / f'ref_{i}.jpg'
        rodar(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', ref, '-frames:v', '1', '-q:v', '3', f])
        pares.append((ImageOps.pad(Image.open(f).convert('RGB'), (540, 960)), ImageOps.pad(Image.open(nossos[i]).convert('RGB'), (540, 960)), t, tn[i]))
    img = Image.new('RGB', (len(pares) * 1100 + 10, 960 + 70), (20, 20, 24))
    from PIL import ImageDraw
    from .desenho import fonte
    d = ImageDraw.Draw(img)
    for i, (a, b, t1, t2) in enumerate(pares):
        x = 10 + i * 1100
        img.paste(a, (x, 60)); img.paste(b, (x + 545, 60))
        d.text((x, 14), f'REFERENCIA {t1:.1f}s', font=fonte('Poppins-Bold.ttf', 28), fill=(255, 210, 80))
        d.text((x + 545, 14), f'NOSSO {t2:.1f}s', font=fonte('Poppins-Bold.ttf', 28), fill=(120, 220, 255))
    n = len(list((pasta / 'saida').glob('lado-a-lado-*.jpg'))) + 1
    fl = pasta / 'saida' / f'lado-a-lado-{n:02d}.jpg'
    img.save(fl, quality=88)
    diga(f'lado a lado (olhe esta imagem e de nota por area): {fl}')
    return fl

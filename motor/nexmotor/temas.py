"""Os formatos visuais nativos do motor. Cada um e um dicionario de cores, fontes e jeito de animar,
mais um pintor de fundo. Um estilo.json no projeto troca qualquer valor (veja aplicar_estilo)."""
import functools
import random

from PIL import Image, ImageDraw

from .desenho import brilho
from .util import A, L, cor, falhar, luminancia

ANTON, ARCHIVO = 'Anton-Regular.ttf', 'ArchivoBlack-Regular.ttf'
POP_B, POP_M, POP_R = 'Poppins-Bold.ttf', 'Poppins-Medium.ttf', 'Poppins-Regular.ttf'
LORA, COMIC_B, COMIC_R = 'Lora-Variable.ttf', 'ComicRelief-Bold.ttf', 'ComicRelief-Regular.ttf'

TEMAS = {
    'impacto': dict(
        nome='Impacto', resumo='Letras gigantes em fundo escuro, uma palavra em amarelo. Corte seco.',
        quando='Oferta direta, promessa forte, anuncio de resposta direta, publico frio.',
        fundo='#0B0B10', texto='#FFFFFF', apagado='#8E8EA0', destaque='#FFD400', sobre_destaque='#0B0B10',
        cartao='#181822', borda='#2C2C3A', negativo='#FF5252', positivo='#2EE6A6',
        f_titulo=(ANTON, None), f_texto=(POP_B, None), f_leve=(POP_M, None),
        maiusculas=True, realce='cor', anim='pop', transicao='corte', raio=26, legenda=False, pintor='brilho',
        tam_titulo=200, tam_frase=104),
    'limpo': dict(
        nome='Limpo', resumo='Fundo claro, muito respiro, uma cor de destaque. Entra subindo, sai em fade.',
        quando='Marca premium, SaaS, servico, explicacao calma, autoridade.',
        fundo='#F7F6F2', texto='#111114', apagado='#7B7B86', destaque='#2F5BFF', sobre_destaque='#FFFFFF',
        cartao='#FFFFFF', borda='#E1DFD8', negativo='#E5484D', positivo='#17A673',
        f_titulo=(POP_B, None), f_texto=(POP_M, None), f_leve=(POP_R, None),
        maiusculas=False, realce='cor', anim='sobe', transicao='fade', raio=30, legenda=True, pintor='limpo',
        tam_titulo=128, tam_frase=84),
    'editorial': dict(
        nome='Editorial', resumo='Papel creme, letra serifada, marca-texto amarelo. Cara de materia de revista.',
        quando='Historia, bastidor, opiniao, educacional, infoproduto com tom serio.',
        fundo='#F2EADB', texto='#1C1A17', apagado='#857C6E', destaque='#FFDD55', sobre_destaque='#1C1A17',
        cartao='#FBF6EA', borda='#D8CDB8', negativo='#B3402F', positivo='#2F7D4F',
        f_titulo=(LORA, 700), f_texto=(LORA, 600), f_leve=(POP_M, None),
        maiusculas=False, realce='marca', anim='fade', transicao='fade', raio=10, legenda=True, pintor='papel',
        tam_titulo=132, tam_frase=88),
    'neon': dict(
        nome='Neon', resumo='Degrade azul-roxo com grade, cartoes de vidro, destaque ciano com brilho.',
        quando='Tecnologia, IA, apps, cripto, games, lancamento.',
        fundo='#0A0B24', texto='#F4F6FF', apagado='#8C92C8', destaque='#3CF2FF', sobre_destaque='#07081C',
        cartao='#161A44', borda='#3A43A8', negativo='#FF4D8D', positivo='#3CFFB0',
        f_titulo=(ARCHIVO, None), f_texto=(POP_B, None), f_leve=(POP_M, None),
        maiusculas=True, realce='brilho', anim='esq', transicao='desliza', raio=34, legenda=True, pintor='neon',
        tam_titulo=128, tam_frase=88),
    'caderno': dict(
        nome='Caderno', resumo='Folha pautada, letra de mao, sublinhado de caneta vermelha.',
        quando='Dica rapida, passo a passo, professor, tom pessoal e proximo.',
        fundo='#FBF7EA', texto='#22252B', apagado='#7D8087', destaque='#E0312F', sobre_destaque='#FFFFFF',
        cartao='#FFFDF6', borda='#D5CFBD', negativo='#E0312F', positivo='#1F8A4C',
        f_titulo=(COMIC_B, None), f_texto=(COMIC_B, None), f_leve=(COMIC_R, None),
        maiusculas=False, realce='sublinha', anim='fade', transicao='fade', raio=14, legenda=True, pintor='caderno',
        tam_titulo=124, tam_frase=86),
    'pop': dict(
        nome='Pop', resumo='Cor chapada que troca a cada cena, letra grossa, palavra dentro de etiqueta preta.',
        quando='Varejo, moda, comida, produto fisico, publico jovem, promocao.',
        fundo='#FF5A36', texto='#FFFFFF', apagado='#FFE3DA', destaque='#111111', sobre_destaque='#FFE14D',
        cartao='#FFFFFF', borda='#111111', negativo='#111111', positivo='#111111',
        f_titulo=(ARCHIVO, None), f_texto=(POP_B, None), f_leve=(POP_M, None),
        maiusculas=True, realce='caixa', anim='cai', transicao='desliza', raio=22, legenda=True, pintor='pop',
        tam_titulo=132, tam_frase=90, rodizio=['#FF5A36', '#2B59FF', '#00A870', '#8A3FFC', '#F0A000'],
        texto_cartao='#111111'),
}
ORDEM = ['impacto', 'limpo', 'editorial', 'neon', 'caderno', 'pop']
TROCAVEIS = ('fundo', 'texto', 'apagado', 'destaque', 'sobre_destaque', 'cartao', 'borda', 'negativo', 'positivo',
             'maiusculas', 'realce', 'anim', 'transicao', 'legenda', 'pintor', 'raio', 'tam_titulo', 'tam_frase',
             'rodizio')


def misturar(a, b, k):
    ca, cb = cor(a), cor(b)
    return '#%02X%02X%02X' % tuple(int(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))


def tema(nome):
    if nome not in TEMAS:
        falhar(f'formato "{nome}" nao existe no motor. Use um destes: {", ".join(ORDEM)}')
    t = dict(TEMAS[nome])
    t['id'] = nome
    t.setdefault('texto_cartao', t['texto'])
    return t


def aplicar_estilo(t, estilo):
    """estilo.json: troca cores/opcoes do formato base. Se o fundo muda, recalcula o que depende dele."""
    if not estilo:
        return t
    t = dict(t)
    for k, v in estilo.items():
        if k in TROCAVEIS and v is not None:
            t[k] = v
    if 'fundo' in estilo:
        escuro = luminancia(t['fundo']) < 0.5
        t.setdefault('texto', '#FFFFFF' if escuro else '#111111')
        if 'texto' not in estilo:
            t['texto'] = '#FFFFFF' if escuro else '#111114'
        if 'cartao' not in estilo:
            t['cartao'] = misturar(t['fundo'], t['texto'], 0.07)
        if 'borda' not in estilo:
            t['borda'] = misturar(t['fundo'], t['texto'], 0.2)
        if 'apagado' not in estilo:
            t['apagado'] = misturar(t['fundo'], t['texto'], 0.55)
        if 'pintor' not in estilo:
            t['pintor'] = 'liso'
        t['texto_cartao'] = t['texto']
        t.pop('rodizio', None) if 'rodizio' not in estilo else None
    if 'destaque' in estilo and 'sobre_destaque' not in estilo:
        t['sobre_destaque'] = '#111111' if luminancia(t['destaque']) > 0.55 else '#FFFFFF'
    return t


def fundo_do_bloco(t, i):
    rod = t.get('rodizio')
    return rod[i % len(rod)] if rod else t['fundo']


@functools.lru_cache(maxsize=64)
def _pintar(pintor, fundo, destaque, texto, borda):
    img = Image.new('RGB', (L, A), cor(fundo)[:3])
    d = ImageDraw.Draw(img, 'RGBA')
    if pintor == 'brilho':
        img.paste(brilho(1500, destaque, 0.16), (380, -520), brilho(1500, destaque, 0.16))
        img.paste(brilho(1300, '#3355FF', 0.14), (-620, 1180), brilho(1300, '#3355FF', 0.14))
    elif pintor == 'limpo':
        d.rectangle([110, 236, 110 + 64, 236 + 8], fill=cor(destaque))
        for y in range(0, A, 4):
            pass
    elif pintor == 'papel':
        ruido = Image.effect_noise((L // 2, A // 2), 14).resize((L, A)).convert('RGB')
        img = Image.blend(img, ruido, 0.05)
        d = ImageDraw.Draw(img, 'RGBA')
        d.rectangle([110, 238, 970, 241], fill=cor(texto, 200))
        d.rectangle([110, 248, 970, 249], fill=cor(texto, 200))
    elif pintor == 'neon':
        topo, base = cor(fundo), cor(misturar(fundo, '#7A2BFF', 0.42))
        for y in range(A):
            k = y / A
            d.line([(0, y), (L, y)], fill=tuple(int(topo[i] + (base[i] - topo[i]) * k) for i in range(3)) + (255,))
        for x in range(0, L + 1, 108):
            d.line([(x, 0), (x, A)], fill=cor(texto, 12), width=2)
        for y in range(0, A + 1, 108):
            d.line([(0, y), (L, y)], fill=cor(texto, 12), width=2)
        g = brilho(1400, destaque, 0.18)
        img.paste(g, (-500, -500), g)
        g2 = brilho(1500, '#FF3CAC', 0.16)
        img.paste(g2, (300, 1100), g2)
    elif pintor == 'caderno':
        for y in range(300, A, 92):
            d.line([(0, y), (L, y)], fill=(120, 160, 210, 70), width=3)
        d.line([(84, 0), (84, A)], fill=(224, 49, 47, 110), width=4)
    elif pintor == 'pop':
        rnd = random.Random(fundo)
        claro = misturar(fundo, '#FFFFFF', 0.13)
        escuro = misturar(fundo, '#000000', 0.10)
        for _ in range(3):
            r = rnd.randint(260, 520)
            x, y = rnd.choice([-80, L + 80]), rnd.randint(100, A - 100)
            d.ellipse([x - r, y - r, x + r, y + r], fill=cor(rnd.choice([claro, escuro])))
    return img


def pintar_fundo(t, i=0):
    return _pintar(t['pintor'], fundo_do_bloco(t, i), t['destaque'], t['texto'], t['borda'])

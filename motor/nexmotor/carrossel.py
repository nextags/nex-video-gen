"""Carrossel: perfil da marca e design system, um pedido de imagem por cartao (gerado pelo Codex, sem API), conferencia do
texto que saiu escrito, folha para olhar e os arquivos prontos para postar.

  carrosseis/<perfil>/perfil.json, sistema.json, referencias/, 001-<tema>/carrossel.json

Nada e sobrescrito: cada versao de cartao e um arquivo novo, e cartoes/atual.json diz qual vale."""
import contextlib
import datetime
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import tempfile
import threading
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import quote, unquote

from . import arquivos, codex
from . import carrossel_arte as arte
from .util import FONTES, Erro, dentro, diga, escrever, falhar, gravar, ler, no_projeto, reservar, sem_link, slug, soma, temporario

PASTA = 'carrosseis'
IMAGEM = ('.png', '.jpg', '.jpeg', '.webp')
LIMITES = {'instagram': 20, 'anuncio': 10, 'tiktok': 35, 'linkedin': 35}
MODOS = ('gpt', 'html', 'pronto')
SISTEMA = {'travado': False, 'tamanho': [1080, 1350], 'personalidade': ['', '', ''], 'nunca': [],
           'cores': {'fundo': '', 'texto': '', 'destaque': '', 'apoio': ''},
           'letras': {'titulo': '', 'texto': '', 'arquivo_titulo': None, 'arquivo_texto': None},
           'composicao': '', 'imagem': '', 'elemento': '',
           'assinatura': {'arquivo': None, 'onde': 'último cartão', 'largura': 180}, 'mestres': []}
PERFIL = {'nome': '', 'quem': '', 'persona': '', 'objetivo': '', 'voz': '', 'provas': [], 'restricoes': [], 'contato': '', 'destino': 'instagram',
          'feitos': []}
CARTAO = {'papel': 'capa', 'titulo': '', 'texto': '', 'itens': [], 'arranjo': '', 'imagem': '', 'elemento': '', 'modo': 'gpt', 'anexos': [], 'alt': ''}
CARROSSEL = {'tema': '', 'objetivo': '', 'nivel': '', 'formato': '', 'direcao': '', 'tipo_de_capa': '', 'destino': 'instagram',
             'exemplo': [], 'direcoes': [], 'cartoes': [CARTAO], 'legenda': '', 'pedido_final': ''}
SERIE = ('cartão já aprovado desta série. Siga dela só a letra, as cores, a luz, a textura, a margem e o acabamento. '
         'Não repita a cena, o texto nem a arrumação dela: este cartão tem a sua própria, descrita abaixo.')
COMECO = 'Use a ferramenta nativa image_gen, sem API e sem script de desenho. '
FIM = ('Não acrescente logotipo, @, selo, ícone, seta, numeração, rodapé, marca d\'água nem palavra que não esteja no TEXTO.\n'
       'Copie o arquivo original gerado, sem redimensionar nem converter, para ./saida.png. Responda só: ok.')

DE_NOVO = ('ATENÇÃO: a tentativa anterior saiu com defeito no recorte. O contorno do objeto tem de ser limpo, tudo em volta 100% transparente e tudo dentro dele '
           '100% opaco: as partes pretas, cinzas e brancas do objeto têm cor cheia, sem deixar ver através.')


def _para_ca(texto, destino):
    """o mesmo pedido, para quem gera dentro do proprio Codex: a copia vai direto para o lugar certo"""
    return texto.replace(FIM.splitlines()[-1], f'Copie o arquivo original gerado, sem redimensionar nem converter, para {destino}')


def _agora():
    return datetime.datetime.now().isoformat(timespec='seconds')


def _hoje():
    return datetime.date.today().isoformat()


def _marca(dados):
    return hashlib.sha256(json.dumps(dados, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _linha(v):
    """uma linha de texto a partir de texto ou lista"""
    if isinstance(v, (list, tuple)):
        return '; '.join(x for x in map(_linha, v) if x)
    return ' '.join(str(v).split()) if v else ''


def _paragrafos(v):
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if x and str(x).strip()]


def _itens(c):
    """como foram escritos: quem quer lista numerada escreve o numero"""
    return _paragrafos(c.get('itens') or [])


def _textos(c):
    """os blocos de texto que tem de aparecer no cartao, na ordem"""
    return [*_paragrafos(c.get('titulo')), *_paragrafos(c.get('texto')), *_itens(c)]


def _modo(c):
    return c.get('modo') or 'gpt'


def _anexos(c):
    """[(caminho, funcao)]"""
    saida = []
    for a in c.get('anexos') or []:
        a = a if isinstance(a, dict) else {'arquivo': a}
        saida.append((str(a.get('arquivo') or ''), _linha(a.get('funcao')) or 'referência: use o que ela mostra'))
    return saida


def _juntar(base, trocas):
    novo = dict(base)
    for k, v in (trocas or {}).items():
        novo[k] = _juntar(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return novo


def _objeto(caminho):
    d = ler(caminho)
    if not isinstance(d, dict):
        falhar(f'{caminho} precisa ser um objeto JSON ({{ ... }})')
    return d


# ------------------------------------------------------------------ pastas
def raiz():
    return Path.cwd() / PASTA


def perfis():
    return sorted(p.parent for p in raiz().glob('*/perfil.json'))


def _sem_atalho(p):
    """o carrossel, o perfil e a pasta carrosseis/ tem de ser de verdade: um atalho mudaria onde se le e grava"""
    p = Path(os.path.abspath(p))
    for x in (p, p.parent, p.parent.parent):
        if x == p or x.name == PASTA or (x == p.parent and (x / 'perfil.json').is_file()):
            sem_link(x)
    return p.resolve()


def achar_perfil(nome):
    p = Path(nome).expanduser()
    for cand in (p, raiz() / nome, raiz() / slug(nome)):
        if (cand / 'perfil.json').is_file():
            return _sem_atalho(cand)
    falhar(f'perfil "{nome}" nao existe. Crie com:  carrossel perfil "{nome}"   | existentes: ' + (', '.join(x.name for x in perfis()) or 'nenhum'))


def achar_pasta(nome):
    p = Path(nome).expanduser()
    for cand in (p, raiz() / nome):
        if (cand / 'carrossel.json').is_file():
            return _sem_atalho(cand)
    achados = [d for d in raiz().glob(f'*/{Path(nome).name}') if (d / 'carrossel.json').is_file()] if len(p.parts) == 1 else []
    if len(achados) == 1:
        return _sem_atalho(achados[0])
    falhar(f'ha mais de um carrossel chamado {nome}: diga  <perfil>/{nome}' if achados else
           f'carrossel "{nome}" nao existe. Crie com:  carrossel novo <perfil> "<tema>"')


def feitos(perfil_dir):
    """[(pasta, carrossel.json)] na ordem"""
    out = []
    for d in sorted(perfil_dir.glob('[0-9][0-9][0-9]-*'), key=lambda d: d.name):
        try:
            c = json.loads((d / 'carrossel.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(c, dict):
            out.append((d, c))
    return out


def _resumo(d, c):
    cartoes = c.get('cartoes') or [{}]
    capa = cartoes[0] if isinstance(cartoes[0], dict) else {}
    return (f'  {d.name}: tema "{c.get("tema", "")}" | formato {c.get("formato") or "-"} | direcao {c.get("direcao") or "-"} | '
            f'capa {c.get("tipo_de_capa") or "-"} | titulo "{_linha(capa.get("titulo"))}"')


def abrir_perfil(nome):
    try:
        pasta = achar_perfil(nome)
    except Erro:
        if Path(nome).is_absolute() or len(Path(nome).parts) > 1:
            raise
        pasta = raiz() / slug(nome)
        if pasta.is_symlink() or raiz().is_symlink() or os.path.lexists(pasta / 'perfil.json'):
            raise                                   # existe e foi recusado: nada de criar um vazio por cima
        (pasta / 'referencias').mkdir(parents=True, exist_ok=True)
        gravar(pasta / 'perfil.json', {**PERFIL, 'nome': nome})
        if not (pasta / 'sistema.json').exists():
            gravar(pasta / 'sistema.json', SISTEMA)
        diga(f'perfil criado: {pasta}')
        diga('  preencha perfil.json (persona e objetivo sao obrigatorios) e sistema.json (o design system da sessao)')
        return 0
    perfil, sistema = _objeto(pasta / 'perfil.json'), _objeto(pasta / 'sistema.json')
    diga(f'perfil: {pasta}')
    diga(f'  objetivo: {_linha(perfil.get("objetivo")) or "(falta preencher)"}')
    diga(f'  persona: {_linha(perfil.get("persona")) or "(falta preencher)"}')
    diga(f'  design system: {"travado" if sistema.get("travado") else "aberto"}')
    ja = feitos(pasta)
    diga(f'carrosseis: {len(ja)}')
    for d, c in ja:
        diga(_resumo(d, c))
    return 0


def novo(nome, tema):
    perfil_dir = achar_perfil(nome)
    antes = feitos(perfil_dir)
    n = max((int(d.name[:3]) for d in perfil_dir.glob('[0-9][0-9][0-9]-*')), default=0) + 1
    pasta = perfil_dir / f'{n:03d}-{slug(tema)}'
    pasta.mkdir()
    destino = _objeto(perfil_dir / 'perfil.json').get('destino') or 'instagram'
    gravar(pasta / 'carrossel.json', {**CARROSSEL, 'tema': tema, 'destino': destino})
    diga(f'carrossel criado: {pasta}')
    if antes:
        diga('os ultimos deste perfil (varie formato, direcao e capa):')
        for d, c in antes[-3:]:
            diga(_resumo(d, c))
    return 0


# ------------------------------------------------------------------ o carrossel aberto
def _recorte(cartao):
    """no html, a imagem gerada e um objeto solto, em fundo transparente, para sobrepor a letra"""
    return _modo(cartao) == 'html' and cartao.get('recorte') is True


def _elemento(sistema, cartao, i):
    """o elemento da marca so entra onde tem funcao: na capa, ou no cartao que diz como ele aparece"""
    aqui = _linha(cartao.get('elemento'))
    return '. Neste cartão: '.join(x.rstrip('.') for x in (_linha(sistema.get('elemento')), aqui) if x) if aqui or (i == 1 and not _recorte(cartao)) else ''


class Carrossel:
    def __init__(self, nome):
        self.pasta = achar_pasta(nome)
        self.perfil_dir = self.pasta.parent
        acima = self.perfil_dir.parent
        self.trabalho = acima.parent if acima.name == PASTA else acima
        self.recarregar()

    def recarregar(self):
        self.dados = _objeto(self.pasta / 'carrossel.json')
        self.perfil = _objeto(self.perfil_dir / 'perfil.json')
        self.sistema = _objeto(self.perfil_dir / 'sistema.json')
        cartoes = self.dados.get('cartoes') or []
        if not isinstance(cartoes, list) or not all(isinstance(c, dict) for c in cartoes):
            falhar('em carrossel.json, "cartoes" e uma lista de objetos')
        self.cartoes = cartoes
        self.atual = ler(self.pasta / 'cartoes' / 'atual.json', padrao={})

    # ---- basico
    @property
    def destino(self):
        return self.dados.get('destino') or self.perfil.get('destino') or 'instagram'

    @property
    def tamanho(self):
        t = self.sistema.get('tamanho') or [1080, 1350]
        if not (isinstance(t, list) and len(t) == 2 and all(type(x) is int and 256 <= x <= 4096 for x in t)):
            falhar('em sistema.json, "tamanho" e [largura, altura] em pixels')
        return tuple(t)

    def onde(self, rel):
        f = no_projeto(self.pasta, rel, escrita=True)
        f.parent.mkdir(parents=True, exist_ok=True)
        return f

    def salvar(self):
        gravar(self.onde('cartoes/atual.json'), self.atual)

    def aprovado(self):
        return ler(self.pasta / 'aprovado.json', padrao={})

    def aprovar_em(self, chave, valor):
        d = self.aprovado()
        d[chave] = valor
        gravar(self.onde('aprovado.json'), d)

    def arquivo(self, caminho):
        """anexo, logo, letra ou mestre: procura no carrossel, no perfil e na pasta de trabalho. None se nao existe"""
        if not caminho:
            return None
        for base in (self.pasta, self.perfil_dir, self.trabalho):
            f = base / Path(str(caminho)).expanduser()
            if f.is_file():
                if not dentro(f, self.trabalho):
                    falhar(f'{caminho} esta fora da pasta de trabalho ({self.trabalho}). Copie o arquivo para dentro dela.')
                return sem_link(f)
        return None

    def precisa_de(self, caminho):
        return self.arquivo(caminho) or falhar(f'arquivo nao encontrado: {caminho}')

    def mestres(self):
        return [self.precisa_de(m) for m in self.sistema.get('mestres') or []]

    def numero(self, i):
        return f'{i:02d}'

    def cartao(self, i):
        return self.cartoes[i - 1]

    def atual_de(self, i, fundo=False):
        grupo = self.atual.get('fundo', {}) if fundo else self.atual
        nome = grupo.get(self.numero(i))
        f = self.pasta / 'cartoes' / str(nome) if nome else None
        return f if f and f.is_file() and dentro(f, self.pasta) else None

    def exemplo(self):
        """os cartoes que a pessoa ve antes do resto"""
        longo = max(range(1, len(self.cartoes) + 1), key=lambda i: len(' '.join(_textos(self.cartao(i))).split()))
        return self.dados.get('exemplo') or sorted({1, longo})

    # ---- assinaturas: o que, mudando, pede cartao novo
    def _visual(self, sistema):
        return {k: sistema.get(k) for k in ('tamanho', 'cores', 'letras', 'composicao', 'imagem', 'personalidade', 'nunca')}

    def _somas(self, c):
        return [(soma(f) if f else caminho, funcao) for caminho, funcao in _anexos(c) for f in [self.arquivo(caminho)]]

    def _usa_no_html(self, f):
        """[(arquivo, soma)] do que o html chama e a pessoa pode mudar sem mexer nele: css dela, foto, letra"""
        achados, fila = {}, [f] if f.is_file() else []
        while fila:
            pagina = fila.pop()
            for x in re.findall(r"""(?:src|href)\s*=\s*["']([^"']+)|url\(\s*["']?([^"')]+)""", pagina.read_text(encoding='utf-8', errors='replace')):
                nome = unquote(re.split(r'[?#]', x[0] or x[1])[0])
                alvo = pagina.parent / nome
                if not nome or '{{' in nome or ':' in nome or nome in achados or alvo.name in ('sistema.css', 'kit.css') or not alvo.is_file() or not dentro(alvo, self.trabalho):
                    continue
                achados[nome] = soma(alvo)
                if alvo.suffix.lower() == '.css':
                    fila.append(alvo)
        return sorted(achados.items())

    def assinatura(self, i, fundo=False):
        c, modo = self.cartao(i), _modo(self.cartao(i))
        base = {'modo': modo, 'sistema': self._visual(self.sistema)}
        if modo == 'pronto':
            return _marca({'modo': modo, 'tamanho': self.tamanho, 'anexos': self._somas(c), 'textos': _textos(c)})
        if modo == 'html' and not fundo:
            f = self.pasta / 'cartoes' / f'{self.numero(i)}.html'
            com = self.atual_de(i, fundo=True)
            if self.ja_tem_logo(i):
                logo = self.arquivo((self.sistema.get('assinatura') or {}).get('arquivo'))
                base['logo'] = soma(logo) if logo else ''
            letras = self.sistema.get('letras') or {}
            usa = self._usa_no_html(f) + [(k, soma(a)) for k in ('arquivo_titulo', 'arquivo_texto') for a in [self.arquivo(letras.get(k))] if a]          # a fonte corrigida com o mesmo nome
            return _marca({**base, 'html': soma(f) if f.is_file() else '', 'fundo': com.name if com else '', 'textos': _textos(c), **({'usa': usa} if usa else {})})
        base.update(imagem=_linha(c.get('imagem')), arranjo='' if fundo and _recorte(c) else _linha(c.get('arranjo')), elemento=_elemento(self.sistema, c, i), direcao=_linha(self.dados.get('direcao')), anexos=self._somas(c))
        if not fundo:
            base['textos'] = _textos(c)
        elif _recorte(c):
            base['recorte'] = True
        return _marca(base)

    def mudou(self, i, fundo=False):
        f = self.atual_de(i, fundo)
        if not f:
            return True
        agora = self.assinatura(i, fundo)           # "escolhidas": a versao que a pessoa quis de volta vale para o pedido de entao
        return agora not in (self.atual.get('pedidos', {}).get(f.name), self.atual.get('escolhidas', {}).get(f.name))

    def velho(self, i):
        """o cartao, ou o fundo dele no html, foi feito com outro pedido"""
        com_fundo = _modo(self.cartao(i)) == 'html' and bool(_linha(self.cartao(i).get('imagem')))
        return self.mudou(i) or (com_fundo and self.mudou(i, fundo=True))

    def instalar(self, i, origem, fundo=False, marca=None):
        """guarda `origem`, ja encaixado no tamanho, como versao nova e passa a valer. Devolve (arquivo, aviso)"""
        sufixo = '-fundo' if fundo else ''
        destino = reservar(self.pasta, f'cartoes/{self.numero(i)}{sufixo}-v{{n}}.png')
        try:
            with temporario(destino) as tmp:
                aviso = arte.recortar(origem, tmp) if fundo and _recorte(self.cartao(i)) else arte.encaixar(origem, tmp, self.tamanho)
                os.replace(tmp, destino)
        except BaseException:
            destino.unlink(missing_ok=True)
            raise
        (self.atual.setdefault('fundo', {}) if fundo else self.atual)[self.numero(i)] = destino.name
        self.atual.setdefault('pedidos', {})[destino.name] = marca or self.assinatura(i, fundo)
        self.salvar()
        return destino, aviso

    # ---- o pedido
    def pedido(self, i, refs, sistema=None, cartao=None, direcao=None, fundo=False, ajuste=''):
        """(texto do pedido, [arquivos anexos na ordem ref-1, ref-2...])"""
        s, c = sistema or self.sistema, cartao or self.cartao(i)
        direcao = _linha(self.dados.get('direcao')) if direcao is None else direcao
        w, h = self.tamanho
        g = math.gcd(w, h)
        anexos = [*refs, *[(self.precisa_de(a), funcao) for a, funcao in _anexos(c)]]
        cartao_de = f'o cartão {i} de {len(self.cartoes)} de um carrossel de {self.destino}'
        solto = fundo and _recorte(c)
        textos = []
        if not fundo:
            textos.append('TEXTO: escreva exatamente isto, com todos os acentos e a pontuação, e nenhuma outra palavra:')
            if _paragrafos(c.get('titulo')):
                textos.append('Título: "%s"' % '\n'.join(_paragrafos(c.get('titulo'))))
            if _paragrafos(c.get('texto')):
                textos.append('Texto: "%s"' % '\n\n'.join(_paragrafos(c.get('texto'))))
            if _itens(c):
                textos.append('Lista, um item por linha: ' + ' / '.join(f'"{x}"' for x in _itens(c)))
            if len(textos) == 1:
                textos = ['SEM TEXTO: nenhuma letra, número ou palavra na imagem.']
        blocos = []
        if ajuste:
            blocos.append(COMECO + f'Edite a imagem ref-1. Mude SOMENTE isto: {ajuste}. Todo o resto fica igual: foto, luz, cores, letra, '
                          'posições e os outros textos.' + (' A imagem continua sem nenhuma letra, número ou palavra.' if fundo else '') +
                          (' Ela é um objeto solto em FUNDO TRANSPARENTE de verdade (PNG com canal alfa), e por dentro ele é opaco.' if solto else ''))
        else:
            blocos.append(COMECO + (f'Gere UMA imagem de um objeto recortado, com FUNDO TRANSPARENTE de verdade (PNG com canal alfa), para {cartao_de}. Só o objeto, '
                                    'sem chão, sem cenário e sem sombra no chão. Por dentro ele é opaco, inclusive nas partes brancas, cinzas e pretas.' if solto else f'Gere UMA imagem vertical {w // g}:{h // g}: {cartao_de}.'))
        if anexos:
            blocos.append('IMAGENS ANEXAS\n' + '\n'.join(f'- ref-{n}: {funcao}' for n, (_, funcao) in enumerate(anexos, 1)))
        if not ajuste:
            cores = s.get('cores') or {}
            letras = s.get('letras') or {}
            composicao = _linha(s.get('composicao'))
            marca = [('Cores', '; '.join(f'{k} {cores[k]}' for k in ('fundo', 'texto', 'destaque', 'apoio') if cores.get(k)) + '.'
                      if any(cores.get(k) for k in ('fundo', 'texto', 'destaque', 'apoio')) else ''),
                     ('Letra do título', '' if fundo else _linha(letras.get('titulo'))),
                     ('Letra do texto', '' if fundo else _linha(letras.get('texto'))),
                     ('Margem e alinhamento', '' if solto else composicao), ('Imagem', _linha(s.get('imagem'))),
                     ('Jeito', ', '.join(x for x in map(_linha, s.get('personalidade') or []) if x)),
                     ('Nunca', _linha(s.get('nunca')))]
            if any(v for _, v in marca):
                blocos.append('A MARCA (igual em todos os cartões)\n' + '\n'.join(f'- {k}: {v}' for k, v in marca if v))
            este = [('Direção visual', direcao), ('Elemento da marca', _elemento(s, c, i)), ('Arrumação', '' if solto else _linha(c.get('arranjo'))), ('O que se vê', _linha(c.get('imagem')))]
            if any(v for _, v in este):
                blocos.append('ESTE CARTÃO\n' + '\n'.join(f'- {k}: {v}' for k, v in este if v))
        if textos:
            blocos.append('\n'.join(textos))
        if fundo:
            calma = _linha(c.get('arranjo')) or _linha(s.get('composicao'))
            blocos.append('Sem nenhuma letra, número ou palavra na imagem.' + (' O fundo é transparente: a cor de fundo da marca não aparece.' if solto else
                          ' Deixe área calma onde o texto vai entrar' + (f': {calma}' if calma else '.')))
        elif not ajuste:
            blocos.append('LEITURA NO CELULAR\n'
                          '- O título é o maior elemento e se lê com a imagem do tamanho de um selo. O texto menor tem letras de pelo '
                          'menos 4% da altura da imagem.\n'
                          '- Nenhuma letra a menos de 9% das laterais ou de 7% do topo e da base. Nenhum texto no canto superior direito.\n'
                          '- Contraste forte atrás de cada letra. Nenhuma linha termina com uma palavra curta sozinha.')
        blocos.append(FIM)
        return '\n\n'.join(blocos) + '\n', [a for a, _ in anexos]

    def refs_de_serie(self, i):
        mestres = self.mestres()
        if not mestres and i != 1 and self.atual_de(1):
            mestres = [self.atual_de(1)]
        return [(m, SERIE) for m in (mestres[:1] if i == 1 else mestres)]

    def pedido_do_cartao(self, i, ajuste=''):
        """para o que passa pelo image_gen: (texto, anexos, e_fundo)"""
        fundo = _modo(self.cartao(i)) == 'html'
        if not ajuste:
            return (*self.pedido(i, self.refs_de_serie(i), fundo=fundo), fundo)
        base = self.atual_de(i, fundo)
        if not base:
            falhar(f'cartao {i}: ainda nao ha versao para ajustar')
        return (*self.pedido(i, [(base, 'a imagem a editar.')], fundo=fundo, ajuste=_linha(ajuste).rstrip('.')), fundo)

    # ---- html e pronto (sem IA)
    def montar_html(self, i):
        nn, cartoes = self.numero(i), self.pasta / 'cartoes'
        origem = cartoes / f'{nn}.html'
        self.onde(f'cartoes/{nn}.html')                          # cartoes/ nao pode ser atalho
        html = origem.read_text(encoding='utf-8')
        fundo = self.atual_de(i, fundo=True)
        for vaga in ('{{fundo}}', '{{recorte}}'):
            if vaga in html:
                if not fundo:
                    falhar(f'cartao {i}: o html usa {vaga} e nao ha imagem (preencha "imagem" no cartao)')
                if vaga == '{{recorte}}' and not _recorte(self.cartao(i)):
                    falhar(f'cartao {i}: o html usa {{{{recorte}}}}: ponha "recorte": true no cartao')
                html = html.replace(vaga, fundo.name)
        if '{{logo}}' in html:
            logo = self.precisa_de((self.sistema.get('assinatura') or {}).get('arquivo'))
            html = html.replace('{{logo}}', quote(Path(os.path.relpath(logo, cartoes)).as_posix()))
        letras = self.sistema.get('letras') or {}
        arte.css(self.onde, self.sistema, {
            'Titulo': self.arquivo(letras.get('arquivo_titulo')) or FONTES / 'Poppins-Bold.ttf',
            'Texto': self.arquivo(letras.get('arquivo_texto')) or FONTES / 'Poppins-Regular.ttf'}, kit='kit.css' in html)
        with temporario(origem) as pagina, tempfile.TemporaryDirectory() as tmp:
            pagina.write_text(html, encoding='utf-8')
            foto = Path(tmp) / 'foto.png'
            aviso, escrito = arte.fotografar(pagina, foto, self.trabalho, self.tamanho)
            arquivo, corte = self.instalar(i, foto)
            self.atual.setdefault('leitura', {})[soma(arquivo)] = escrito
            self.salvar()
            return arquivo, aviso or corte

    def montar_local(self, i):
        if _modo(self.cartao(i)) == 'html':
            return self.montar_html(i)
        anexos = _anexos(self.cartao(i))
        return self.instalar(i, self.precisa_de(anexos[0][0] if anexos else ''))

    # ---- saidas
    def com_assinatura(self, i, im):
        a = self.sistema.get('assinatura') or {}
        return arte.com_logo(im, self.precisa_de(a['arquivo']), a.get('largura') or 180, _linha(a.get('canto'))) if a.get('arquivo') and i in self.com_logo() and not self.ja_tem_logo(i) else im

    def ja_tem_logo(self, i):
        """o html que usa {{logo}} poe o logo onde quer"""
        f = self.pasta / 'cartoes' / f'{self.numero(i)}.html'
        return _modo(self.cartao(i)) == 'html' and f.is_file() and '{{logo}}' in f.read_text(encoding='utf-8', errors='replace')

    def com_logo(self):
        """em que cartoes o logo entra: "capa e ultimo cartao", "todos", [1, 3]..."""
        onde = (self.sistema.get('assinatura') or {}).get('onde') or 'último cartão'
        o, n = slug(' '.join(map(str, onde)) if isinstance(onde, list) else str(onde)), len(self.cartoes)
        if 'todos' in o:
            return set(range(1, n + 1))
        return {int(x) for x in re.findall(r'\d+', o)} | ({1} if 'capa' in o or 'primeiro' in o else set()) | ({n} if 'ultimo' in o or 'final' in o else set())

    def final(self, i):
        return self.com_assinatura(i, arte.abrir(self.atual_de(i)))

    def folha(self):
        itens = [(i, self.final(i) if self.atual_de(i) else None) for i in range(1, len(self.cartoes) + 1)]
        f = arte.folha(self.onde('saida/folha.png'), itens, self.tamanho)
        gravar(self.onde('saida/folha.json'), {'marca': self.mostrado()})
        diga(f'folha: {f}')
        return f

    def diferencas(self):
        """{cartao: [o que saiu diferente]} dos cartoes ja lidos"""
        out = {}
        for i, c in enumerate(self.cartoes, 1):
            f = self.atual_de(i)
            lido = self.atual.get('leitura', {}).get(soma(f)) if f and _modo(c) != 'pronto' else None
            if lido is not None:
                d = comparar(_textos(c), lido, _itens(c), sobra=_modo(c) != 'html')
                if d and self._olhado(i) not in self.atual.get('conferidos', {}):
                    out[i] = d
        return out

    def _olhado(self, i):
        """esta imagem com este texto: o que a pessoa ja olhou e aceitou com --conferi nao volta a travar"""
        return _marca([soma(self.atual_de(i)), _textos(self.cartao(i))])

    def nao_lidos(self):
        return [i for i, c in enumerate(self.cartoes, 1) if _modo(c) == 'gpt' and self.atual_de(i)
                and soma(self.atual_de(i)) not in self.atual.get('leitura', {})]

    def a_conferir(self, quais):
        diga('confira com os proprios olhos, letra por letra (acentos e pontuacao), e que nao ha palavra a mais:')
        for i in quais:
            diga(f'  cartao {i} ({self.atual_de(i)}): ' + (' | '.join(f'"{t}"' for t in _textos(self.cartao(i))) or 'nenhum texto'))

    def _leitura_de_dentro(self, i):
        """o Codex que gerou escreve o que leu em entrada/NN.txt. Vale se for mais novo que a imagem ao lado"""
        txt = self.pasta / 'entrada' / f'{self.numero(i)}.txt'
        if txt.is_symlink():
            return
        txt = self.onde(f'entrada/{txt.name}')
        fotos = [f for f in (txt.with_suffix(x) for x in IMAGEM) if f.is_file()]
        if not txt.is_file() or not fotos or txt.stat().st_mtime_ns < max(f.stat().st_mtime_ns for f in fotos):
            return
        self.atual.setdefault('leitura', {})[soma(self.atual_de(i))] = txt.read_text(encoding='utf-8', errors='replace')
        self.salvar()

    def leitura(self, exe, sem, chegaram=()):
        for i in [i for i in self.nao_lidos() if i in chegaram and codex.por_dentro()]:
            self._leitura_de_dentro(i)
        novos = self.nao_lidos()
        if novos and (sem or codex.por_dentro()):
            self.a_conferir(novos)
        elif novos:
            try:
                lidos = codex.ler(exe or codex.exigir(), [self.atual_de(i) for i in novos])
                for i, texto in zip(novos, lidos):
                    self.atual.setdefault('leitura', {})[soma(self.atual_de(i))] = texto
                self.salvar()
            except Erro as e:
                diga(f'ATENCAO: a leitura do texto falhou: {e}')
                self.a_conferir(novos)
        difs = self.diferencas()
        for i, d in difs.items():
            for x in d:
                diga(f'DIVERGENCIA cartao {i}: {x}')
        if any(_modo(self.cartao(i)) == 'html' for i in difs):
            diga('  no cartao em html o texto e lido do arquivo: acerte cartoes/NN.html e rode gerar')
        if any(_modo(self.cartao(i)) == 'gpt' for i in difs):
            diga('  a leitura tambem erra: amplie a imagem e olhe a palavra antes de gerar de novo. Se ela estiver certa:  aprovar ... --conferi "olhei: ..."')

    def mostrado(self):
        """a marca do que a folha mostra: o conteudo das versoes, os textos e o logo"""
        a = self.sistema.get('assinatura') or {}
        logo = self.arquivo(a.get('arquivo'))
        return _marca({'cartoes': [(soma(self.atual_de(i)) if self.atual_de(i) else '', _textos(c)) for i, c in enumerate(self.cartoes, 1)],
                       'logo': [soma(logo), a.get('onde'), a.get('largura')] if logo else None})

    def versoes_aprovadas(self):
        return _marca([self.mostrado(), self.dados.get('legenda'), self.destino])


# ------------------------------------------------------------------ leitura do texto
def _palavras(texto):
    texto = unicodedata.normalize('NFC', texto)
    for de, para in (('“', '"'), ('”', '"'), ('‘', "'"), ('’', "'"), ('…', '...')):
        texto = texto.replace(de, para)
    return [re.sub(r'^(\d+)[.)]$', r'\1', p) for p in texto.split() if p not in ('•', '-', '–', '—', '·', '*', '"', "'", '□', '☐', '☑', '✓', '✔')]


def _onde(fita, trecho, de=0):
    return next((n for n in range(de, len(fita) - len(trecho) + 1) if fita[n:n + len(trecho)] == trecho), None)


def comparar(esperados, lido, itens=(), sobra=True):
    """cada bloco esperado tem de estar inteiro na imagem, em qualquer ordem (os itens da lista, na deles); o que sobrar e palavra a mais
    (`sobra=False`: no html, o texto da peca de interface; a palavra enfiada no meio do bloco aprovado aponta sempre)"""
    caixa = str.casefold if lido.isupper() else str
    resto = _palavras(caixa(lido))
    blocos = [p for p in (_palavras(caixa(t)) for t in esperados) if p]
    difs, faltando = [], []
    pos, fita = 0, list(resto)                  # a ordem da lista se olha sem as palavras do titulo e do texto
    for b in sorted(blocos[:len(blocos) - len(itens)], key=len, reverse=True):
        n = _onde(fita, b)
        if n is not None:
            del fita[n:n + len(b)]
    for item in (_palavras(caixa(t)) for t in itens):
        n = _onde(fita, item, pos)
        if n is not None:
            pos = n + len(item)
        elif _onde(fita, item) is not None:
            difs.append('os itens da lista sairam fora de ordem')
            break
    for b in sorted(blocos, key=len, reverse=True):
        n = _onde(resto, b)
        if n is None:
            faltando.append(b)
        else:
            del resto[n:n + len(b)]
    for b in faltando:
        iguais = [m for m in difflib.SequenceMatcher(None, b, resto, autojunk=False).get_matching_blocks() if m.size]
        if iguais:
            ini = max(0, iguais[0].b - iguais[0].a)
            fim = min(len(resto), iguais[-1].b + iguais[-1].size + len(b) - iguais[-1].a - iguais[-1].size)
        else:                                       # nenhuma palavra igual: procura a mais parecida (uma palavra errada sozinha)
            perto = [(difflib.SequenceMatcher(None, ' '.join(b), ' '.join(resto[n:n + len(b)])).ratio(), n) for n in range(len(resto))]
            nota, ini = max(perto, default=(0, 0))
            if nota < 0.5:
                difs.append(f'faltou "{" ".join(b)}"')
                continue
            fim = ini + len(b)
        trecho = resto[ini:fim]
        for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, b, trecho, autojunk=False).get_opcodes():
            quer, veio = ' '.join(b[a1:a2]), ' '.join(trecho[b1:b2])
            if op == 'replace':
                difs.append(f'esperado "{quer}", na imagem "{veio}"')
            elif op == 'delete':
                difs.append(f'faltou "{quer}"')
            elif op == 'insert':
                difs.append(f'a mais na imagem: "{veio}"')
        del resto[ini:fim]
    if resto and sobra:
        difs.append(f'a mais na imagem: "{" ".join(resto)}"')
    return difs


# ------------------------------------------------------------------ conferir
def conferir(c):
    erros, avisos = [], []
    n, destino = len(c.cartoes), c.destino
    if not n:
        erros.append('sem cartoes')
    elif n < 2:
        erros.append('um carrossel precisa de pelo menos 2 cartoes')
    if n > LIMITES.get(destino, 20):
        erros.append(f'{n} cartoes: o maximo para {destino} e {LIMITES.get(destino, 20)}')
    for campo in ('persona', 'objetivo'):
        if not _linha(c.perfil.get(campo)):
            erros.append(f'o perfil esta sem {campo}: preencha {c.perfil_dir / "perfil.json"}')
    c.tamanho
    trocas = [d.get('sistema') or {} for d in c.dados.get('direcoes') or [] if isinstance(d, dict)]
    for cores in [c.sistema.get('cores') or {}, *[t.get('cores') or {} for t in trocas]]:
        for k, v in cores.items():
            if v and not re.fullmatch(r'#[0-9A-Fa-f]{6}', str(v)):
                erros.append(f'cor "{k}" nao e #RRGGBB: {v}')

    def existe(caminho, onde):
        try:
            if not c.arquivo(caminho):
                erros.append(f'{onde}: arquivo nao existe: {caminho or "(vazio)"}')
        except Erro as e:
            erros.append(f'{onde}: {e}')

    letras, logo = c.sistema.get('letras') or {}, (c.sistema.get('assinatura') or {}).get('arquivo')
    for caminho, onde in [(logo, 'assinatura'), (letras.get('arquivo_titulo'), 'letra do titulo'), (letras.get('arquivo_texto'), 'letra do texto'),
                          *[(m, 'mestre') for m in c.sistema.get('mestres') or []]]:
        if caminho:
            existe(caminho, onde)
    exemplo = c.dados.get('exemplo')
    if exemplo and (not isinstance(exemplo, list) or not all(type(x) is int and 1 <= x <= n for x in exemplo)):
        erros.append(f'"exemplo" aponta para cartao que nao existe: {exemplo} (ha {n})')
        mostra = range(1, n + 1)
    else:
        mostra = c.exemplo() if n else []
    finais = avisados = 0
    anterior = None
    for i, k in enumerate(c.cartoes, 1):
        modo, textos = _modo(k), _textos(k)
        if modo not in MODOS:
            erros.append(f'cartao {i}: modo desconhecido "{modo}" (gpt, html ou pronto)')
        if modo == 'gpt' and not _linha(k.get('imagem')) and not textos:
            erros.append(f'cartao {i}: sem "imagem" e sem texto')
        if modo == 'html' and not (c.pasta / 'cartoes' / f'{c.numero(i)}.html').is_file():
            agora = c.aprovado().get('exemplo') or i in mostra
            (erros if agora else avisos).append(f'cartao {i}: falta o arquivo cartoes/{c.numero(i)}.html' + ('' if agora else ' (so depois do exemplo)'))
        if k.get('recorte') and (modo != 'html' or not _linha(k.get('imagem'))):
            erros.append(f'cartao {i}: "recorte" e do modo html e precisa de "imagem" (o objeto a recortar)')
        if modo == 'pronto' and not _anexos(k):
            erros.append(f'cartao {i}: modo pronto precisa de um anexo')
        for caminho, _ in _anexos(k):
            existe(caminho, f'cartao {i}')
        palavras = len(' '.join(_textos({**k, 'itens': _paragrafos(k.get('itens') or [])})).split())
        teto = 60 if destino == 'linkedin' else 50
        if i == 1 and len(_linha(k.get('titulo')).split()) > 12:
            avisos.append('a capa tem mais de 12 palavras no titulo')
        if palavras > teto:
            avisos.append(f'cartao {i}: {palavras} palavras (ate {teto})')
        titulo = _linha(k.get('titulo')).casefold()
        if titulo and titulo == anterior:
            avisos.append(f'cartoes {i - 1} e {i} tem o mesmo titulo')
        anterior = titulo
        finais += k.get('papel') == 'final'
        junto = ' '.join(textos).casefold()
        avisados += bool('...' in junto or '…' in junto or 'arrasta' in junto)
    da_ia = [_linha(k.get('arranjo')).casefold() for k in c.cartoes if _modo(k) == 'gpt']
    escolhendo = bool(c.dados.get('direcoes')) and not c.sistema.get('travado')           # as cenas do miolo vem depois da escolha
    if not escolhendo and len(da_ia) > 2 and len(set(da_ia)) < min(3, len(da_ia)):
        avisos.append('os cartoes tem quase todos o mesmo "arranjo" (ou nenhum): vao sair iguais, com outra foto. Diga em cada um onde entram texto e imagem')
    if not escolhendo and n > 3 and _linha(c.sistema.get('elemento')) and not any(_linha(k.get('elemento')) for k in c.cartoes[1:]):
        avisos.append('o elemento da marca so vai aparecer na capa: diga em "elemento" como ele entra em um ou dois dos outros cartoes')
    if finais > 1:
        avisos.append('mais de um cartao com papel "final"')
    if avisados > 1:
        avisos.append('reticencias ou "arrasta" em mais de um cartao')
    tudo = ' '.join([*[' '.join(_textos(k)) for k in c.cartoes], _linha(c.dados.get('legenda'))]).casefold()
    if n and not logo and _linha(c.perfil.get('nome')) and _linha(c.perfil.get('nome')).casefold() not in tudo:
        avisos.append('a marca nao aparece em lugar nenhum: sem logo em "assinatura", ponha o nome no texto do ultimo cartao')
    if 'whatsapp' in tudo and not _linha(c.perfil.get('contato')) and not re.search(r'\d{4}[- ]?\d{4}|link|bio|perfil', tudo):
        avisos.append('o carrossel chama no WhatsApp e nao diz por onde: pergunte o numero ou o link e guarde em "contato", no perfil')
    legenda, capa = _linha(c.dados.get('legenda')), _linha(c.cartoes[0].get('titulo')) if n else ''
    if not legenda:
        avisos.append('a legenda esta vazia')
    elif capa and legenda.casefold().startswith(capa.casefold().rstrip('.!?')):
        avisos.append('a legenda comeca repetindo o titulo da capa')
    antes = [d for p, d in feitos(c.perfil_dir) if p.name < c.pasta.name]
    if antes and c.dados.get('formato') and c.dados.get('tipo_de_capa') and \
            all(antes[-1].get(x) == c.dados.get(x) for x in ('formato', 'tipo_de_capa')):
        avisos.append('mesmo formato e mesmo tipo de capa do carrossel anterior')
    cores = c.sistema.get('cores') or {}
    if all(re.fullmatch(r'#[0-9A-Fa-f]{6}', str(cores.get(x) or '')) for x in ('texto', 'fundo')):
        r = arte.contraste(cores['texto'], cores['fundo'])
        if r < 4.5:
            avisos.append(f'contraste do texto com o fundo e {r:.1f}:1 (o minimo para ler e 4,5:1)')
    return erros, avisos


def exigir_certo(c):
    erros, avisos = conferir(c)
    for a in avisos:
        diga(f'ATENCAO: {a}')
    if erros:
        falhar('o carrossel tem erros:\n  ' + '\n  '.join(erros))


# ------------------------------------------------------------------ gerar
def _em_paralelo(tarefas, feito):
    """tarefas: {chave: funcao que devolve um arquivo}. `feito(chave, arquivo, erro)` roda aqui, um de cada vez. Devolve o limite, se bateu"""
    parou = threading.Event()
    limite = None

    def uma(f):
        if parou.is_set():
            raise codex.Limite('nao foi tentado: o limite acabou')
        try:
            return f()
        except codex.Limite:
            parou.set()
            raise

    with ThreadPoolExecutor(4) as ex:
        futuros = {ex.submit(uma, f): k for k, f in tarefas.items()}
        for fut in as_completed(futuros):
            try:
                feito(futuros[fut], fut.result(), None)
            except codex.Limite as e:
                limite = limite if limite and 'nao foi tentado' in str(e) else e
                feito(futuros[fut], None, e)
            except Erro as e:
                feito(futuros[fut], None, e)
            except OSError as e:
                feito(futuros[fut], None, Erro(f'erro no disco ({e.strerror})'))
    return limite


def _lista(texto, total):
    try:
        quais = sorted({int(x) for x in str(texto).split(',') if x.strip()})
    except ValueError:
        quais = []
    if not quais or not all(1 <= x <= total for x in quais):
        falhar(f'--cartoes como 2,5 (ha {total} cartoes)')
    return quais


@contextlib.contextmanager
def _trava(c):
    with arquivos.trava(c.onde('.gerando'), 'ja ha um comando mexendo neste carrossel. Espere terminar e rode de novo.'):
        c.recarregar()          # outro comando pode ter gravado entre a abertura e a trava: tudo se decide com o que esta no disco agora
        yield


def _trava_perfil(c):
    """sistema.json e perfil.json sao de todos os carrosseis da marca: quem grava trava e le de novo"""
    return arquivos.trava(c.perfil_dir / '.trava', 'ha outro carrossel deste perfil gravando agora. Rode de novo em instantes.')


def _pedir(exe, texto, anexos, destino, recorte=False):
    """uma imagem pelo Codex. O recorte com fundo ou furado e pedido mais uma vez, sozinho, e fica o melhor dos dois"""
    codex.gerar(exe, texto, anexos, destino)
    quanto = arte.defeito_do_recorte(destino)[0] if recorte else 0
    if quanto:
        outra = destino.with_name(f'{destino.stem}-outra.png')
        try:
            codex.gerar(exe, f'{texto}\n{DE_NOVO}\n', anexos, outra)
            if arte.defeito_do_recorte(outra)[0] < quanto:
                os.replace(outra, destino)
        except (Erro, OSError):          # sem a segunda, vale a primeira, com o aviso
            pass
    return destino


def gerar(c, cartoes=None, ajuste='', api=False, sem_leitura=False):
    with _trava(c):
        exigir_certo(c)
        total = len(c.cartoes)
        pedidos = _lista(cartoes, total) if cartoes else None
        if ajuste and not pedidos:
            falhar('--ajuste vai junto com --cartoes, dizendo quais mudar')
        quais = pedidos or list(range(1, total + 1))
        liberado = bool(c.aprovado().get('exemplo'))
        if not liberado:
            exemplo = c.exemplo()
            fora = [i for i in pedidos or [] if i not in exemplo]
            if fora:
                diga(f'os cartoes {", ".join(map(str, fora))} so saem depois de o exemplo ser aprovado.')
            quais = [i for i in quais if i in exemplo]
        if ajuste:
            for i in quais:
                modo = _modo(c.cartao(i))
                if modo == 'pronto' or (modo == 'html' and not _linha(c.cartao(i).get('imagem'))):
                    falhar(f'cartao {i} e {modo}: mude o arquivo dele e rode gerar (sem --ajuste)')
        por_ia = lambda i: _modo(c.cartao(i)) == 'gpt' or (_modo(c.cartao(i)) == 'html' and bool(_linha(c.cartao(i).get('imagem'))))      # noqa: E731
        pedir = [i for i in quais if por_ia(i) and (ajuste or c.mudou(i, fundo=_modo(c.cartao(i)) == 'html'))]
        locais = [i for i in quais if _modo(c.cartao(i)) != 'gpt' and (i in pedir or c.mudou(i))]

        if api:
            return plano_api(c, pedir, ajuste)
        dentro_do_codex = codex.por_dentro()
        if dentro_do_codex and any(_modo(c.cartao(i)) == 'html' for i in {*pedir, *locais}):
            arte.exigir_navegador()          # antes de gastar uma imagem que nao daria para montar
        exe = codex.exigir() if pedir and not dentro_do_codex else None
        falhas, avisos, prontos, ajustados = {}, {}, [], set()

        def anotar(i, resultado):
            arquivo, aviso = resultado
            prontos.append(i)
            if aviso:
                avisos[i] = '; '.join(x for x in (avisos.get(i), aviso) if x)          # o do recorte e o da montagem
            diga(f'  cartao {i}: {arquivo}')

        def local(i):
            try:
                anotar(i, c.montar_local(i))
            except Erro as e:
                falhas[i] = str(e)

        limite = None
        # sem mestre, a capa sai primeiro e sozinha: e a referencia das outras
        ondas = [[1], [i for i in sorted({*pedir, *locais}) if i != 1]] if not c.sistema.get('mestres') and 1 in {*pedir, *locais} \
            else [sorted({*pedir, *locais})]
        for n_onda, onda in enumerate(ondas):
            if n_onda and (limite or c.mudou(1)):
                presos, onda = [i for i in onda if i in pedir], [i for i in onda if i not in pedir]          # o html sem imagem nao depende da capa
                if presos and not dentro_do_codex:
                    diga(f'  a capa nao saiu: os cartoes {", ".join(map(str, presos))} ficam para a proxima vez (ela e a referencia deles).')
                elif presos:
                    diga('  depois de ' + ('receber' if 1 in pedir else 'resolver') + ' a capa, rode gerar de novo para os outros cartoes.')
            da_ia = [i for i in onda if i in pedir]
            if dentro_do_codex:
                for i in da_ia:
                    _para_dentro(c, i, ajuste)
            elif da_ia:
                diga(f'gerando pelo Codex (40 a 60 s cada): cartao {", ".join(map(str, da_ia))}')
                with tempfile.TemporaryDirectory(prefix='nex-carrossel-') as tmp:
                    tarefas, fundos = {}, {}
                    for i in da_ia:
                        try:
                            texto, anexos, fundo = c.pedido_do_cartao(i, ajuste)
                        except Erro as e:
                            falhas[i] = str(e)
                            continue
                        escrever(c.onde(f'pedidos/{c.numero(i)}.md'), texto)
                        destino, fundos[i] = Path(tmp) / f'{i}.png', (fundo, c.assinatura(i, fundo))
                        tarefas[i] = lambda t=texto, a=anexos, d=destino, r=fundo and _recorte(c.cartao(i)): _pedir(exe, t, a, d, r)

                    def feito(i, arquivo, erro):
                        if erro:
                            falhas[i] = str(erro)
                            return
                        fundo, marca = fundos[i]
                        resultado = c.instalar(i, arquivo, fundo=fundo, marca=marca)
                        ajustados.add(i)
                        if fundo:
                            if resultado[1]:
                                avisos[i] = resultado[1]
                        else:
                            anotar(i, resultado)

                    limite = _em_paralelo(tarefas, feito) or limite
            for i in onda:
                if i in locais and i not in falhas and not (dentro_do_codex and i in pedir):
                    local(i)
        if dentro_do_codex and pedir:
            diga(f'gere cada imagem com a sua ferramenta image_gen, copie o original para o destino e rode:  nex carrossel receber {c.pasta}')
        if prontos and not limite:          # com o limite, a leitura fica para a proxima vez
            c.leitura(exe, sem_leitura)
        if prontos or not dentro_do_codex:
            c.folha()

    for i, a in sorted(avisos.items()):
        diga(f'ATENCAO cartao {i}: {a}')
    for i, e in sorted(falhas.items()):
        diga(f'FALHOU cartao {i}: {e}')
    resto = [i for i in pedir if i not in ajustados]
    feitos_sem_montar = [i for i in sorted(ajustados) if i in falhas]
    if ajuste and feitos_sem_montar:
        diga(f'o fundo de {", ".join(map(str, feitos_sem_montar))} ja foi ajustado: corrija o html e rode gerar sem --ajuste')
    if ajuste and resto and not dentro_do_codex:
        diga(f'para terminar o ajuste, so nos que faltam:  carrossel gerar {c.pasta.name} --cartoes {",".join(map(str, resto))} '
             f'--ajuste "{ajuste.replace(chr(34), chr(39))}"')
    if limite:
        falhar(str(limite))
    falta = [i for i in range(1, total + 1) if not c.atual_de(i)]
    diga(f'cartoes feitos agora: {", ".join(map(str, sorted(prontos))) or "nenhum"} | faltam: {", ".join(map(str, falta)) or "nenhum"}' +
         (f' | falharam: {len(falhas)} (rode de novo para continuar)' if falhas else ''))
    _portao(c)
    return 2 if falhas else 0


def _portao(c):
    if c.aprovado().get('exemplo'):
        return
    falta = [i for i in c.exemplo() if not c.atual_de(i)]
    esperando = [i for i in c.exemplo() if _modo(c.cartao(i)) != 'pronto' and _chave(c, i) in c.atual.get('emitidos', {})] if codex.por_dentro() else []
    if esperando:
        diga(f'esperando a imagem de: {", ".join(map(str, esperando))}. Gere pelo pedido, salve no destino e rode receber.')
    elif not falta:
        diga(f'PARE aqui: mostre o exemplo a pessoa. Com o sim dela:  carrossel aprovar {c.pasta.name} exemplo   e depois  gerar')
    elif 1 not in falta:
        diga(f'para fechar o exemplo falta: {", ".join(map(str, falta))}. Rode gerar de novo.')


def _chave(c, i):
    return c.numero(i) + ('-fundo' if _modo(c.cartao(i)) == 'html' else '')


def _emitido(c, i, fundo):
    """o pedido saiu para ser atendido por fora: guarda a marca de agora, para conferir o que voltar"""
    c.atual.setdefault('emitidos', {})[c.numero(i) + ('-fundo' if fundo else '')] = c.assinatura(i, fundo)
    c.salvar()


def _para_dentro(c, i, ajuste):
    texto, anexos, fundo = c.pedido_do_cartao(i, ajuste)
    destino = c.onde(f'entrada/{c.numero(i)}{"-fundo" if fundo else ""}.png')
    leitura = None if fundo else c.onde(f'entrada/{c.numero(i)}.txt')
    escrever(c.onde(f'pedidos/{c.numero(i)}.md'), _para_ca(texto, destino))
    diga(f'cartao {i}: pedido em {c.pasta / "pedidos" / (c.numero(i) + ".md")}')
    for n, a in enumerate(anexos, 1):
        diga(f'  abrir como ref-{n}: {a}')
    diga(f'  destino: {destino}')
    if not fundo:
        diga(f'  leitura: so depois de salvar, olhe a imagem e escreva em {leitura} o que esta escrito NELA, letra por letra')
    _emitido(c, i, fundo)


def plano_api(c, quais, ajuste):
    """o mesmo pedido no formato da nex-gerar, para quem quiser pagar API. Aqui nada e gasto"""
    if not quais:
        diga('nada a pedir: os cartoes que dependem de imagem ja estao prontos.')
        return 0
    plano = ler(c.pasta / 'plano-geracao.json', padrao={})
    itens = {i.get('id'): i for i in plano.get('itens') or [] if isinstance(i, dict)}
    w, h = c.tamanho
    for i in quais:
        texto, anexos, fundo = c.pedido_do_cartao(i, ajuste)
        _emitido(c, i, fundo)
        texto = texto.replace(COMECO, '').replace('\n' + FIM.splitlines()[-1], '')
        dentro_do_projeto = []
        for a in anexos:
            destino = c.onde(f'referencias-api/{soma(a)[:12]}{a.suffix.lower()}')
            if not destino.exists():
                shutil.copyfile(a, destino)
            dentro_do_projeto.append({'arquivo': destino.relative_to(c.pasta).as_posix(), 'papel': 'referencia'})
        nome = f'cartao-{c.numero(i)}'
        g = math.gcd(w, h)
        itens[nome] = {**itens.get(nome, {}), 'id': nome, 'tipo': 'imagem', 'prompt': texto.strip(), 'proporcao': f'{w // g}:{h // g}',
                       'anexos': dentro_do_projeto}
    gravar(c.onde('plano-geracao.json'), {**plano, 'itens': list(itens.values())})
    diga(f'escrevi {c.pasta / "plano-geracao.json"}: ponha "provedor" e "modelo" (skill nex-gerar) e siga com  nex gerar ver {c.pasta}')
    diga(f'nada foi gasto. Depois de buscar:  nex carrossel receber {c.pasta}')
    return 0


def receber(c):
    with _trava(c):
        exigir_certo(c)
        liberados = range(1, len(c.cartoes) + 1) if c.aprovado().get('exemplo') else c.exemplo()
        if codex.por_dentro() and any(_modo(c.cartao(i)) == 'html' and (c.mudou(i) or _chave(c, i) in c.atual.get('emitidos', {})) for i in liberados):          # so se ha html a montar agora
            arte.exigir_navegador()
        vistos, novos, falhas = c.atual.setdefault('recebidos', {}), [], 0
        de_dentro = set()                    # so a imagem que veio de entrada/ tem a leitura escrita ao lado
        da_api = {}
        for p in sorted(c.pasta.glob('geracao/*/pedido.json')):
            try:
                item = json.loads(p.read_text(encoding='utf-8')).get('item', '')
            except (OSError, ValueError, AttributeError):
                continue
            for f in sorted(p.parent.glob('resultado.*')):
                if re.fullmatch(r'cartao-\d\d', str(item)) and f.suffix.lower() in IMAGEM:
                    da_api[int(item[-2:])] = f
        entrada = c.pasta / 'entrada'
        for i in range(1, len(c.cartoes) + 1):
            modo, nn = _modo(c.cartao(i)), c.numero(i)
            fundo = modo == 'html'
            chave = _chave(c, i)
            achados = [f for f in sorted(entrada.glob('*')) if f.stem == chave and f.suffix.lower() in IMAGEM] if entrada.is_dir() and modo != 'pronto' else []
            paga = [da_api[i]] if i in da_api and modo != 'pronto' and chave in c.atual.get('emitidos', {}) else []        # so a que foi pedida neste modo
            for f in paga + achados:            # a de entrada/ por ultimo: e a que fica
                if f.is_symlink() or not dentro(f, c.pasta):
                    diga(f'  nao aceitei {f.name}: e um atalho para outro lugar')
                    falhas += 1
                    continue
                marca = f'{chave}:{soma(f)}'
                if any(f'{k}:{soma(f)}' in vistos for k in (nn, nn + '-fundo')):          # ja entrou, mesmo que o modo do cartao fosse outro
                    continue
                emitida = c.atual.get('emitidos', {}).get(chave)
                try:
                    arquivo, aviso = c.instalar(i, f, fundo=fundo, marca=emitida)
                except Erro as e:
                    diga(f'  nao aceitei {f.name}: {e}')
                    falhas += 1
                    continue
                vistos[marca] = arquivo.name
                c.atual.get('emitidos', {}).pop(chave, None)
                if emitida and c.mudou(i, fundo):
                    diga(f'  ATENCAO cartao {i}: o pedido mudou depois de emitido; {arquivo.name} entrou como versao desatualizada. Rode gerar.')
                c.salvar()
                novos.append(i)
                de_dentro.update({i} if f in achados else ())
                diga(f'  cartao {i}: {f.name} -> {arquivo.name}' + (f'\n    ATENCAO: {aviso}' if aviso else ''))
            if modo != 'gpt' and c.mudou(i) and (not _linha(c.cartao(i).get('imagem')) or c.atual_de(i, True) or modo == 'pronto'):
                if modo == 'html' and not c.aprovado().get('exemplo') and i not in c.exemplo():
                    continue
                try:
                    arquivo, aviso = c.montar_local(i)
                    diga(f'  cartao {i}: {arquivo.name}' + (f'\n    ATENCAO: {aviso}' if aviso else ''))
                    novos.append(i)
                except Erro as e:
                    diga(f'FALHOU cartao {i}: {e}')
                    falhas += 1
        direcoes, ruins = _receber_direcoes(c)
        falhas += ruins
        if novos:
            c.leitura(None, False, de_dentro)
            c.folha()
            _portao(c)
        elif not direcoes and not falhas:
            diga('nada novo em entrada/.')
    return 2 if falhas else 0


# ------------------------------------------------------------------ direcoes
def _lista_direcoes(c):
    d = c.dados.get('direcoes') or []
    if not isinstance(d, list) or not d or not all(isinstance(x, dict) for x in d):
        falhar('preencha "direcoes" em carrossel.json: [{"nome": "", "imagem": "", "sistema": {}}]')
    return d


def _sem_a_escolha(sistema):
    return _marca({k: v for k, v in sistema.items() if k not in ('mestres', 'travado', 'origem')})


def _base(c):
    """(sistema, capa) como eram antes de uma escolha deste carrossel; o que a pessoa mudou depois dela fica"""
    sistema, capa, antes = c.sistema, dict(c.cartao(1)), c.atual.get('escolha') or {}
    if antes.get('depois') == _sem_a_escolha(c.sistema):
        sistema = antes['sistema']
        capa.update({k: v for k, v in antes['capa'].items() if capa.get(k, '') == antes['aplicada'].get(k)})
    return sistema, capa


def _capa_da_direcao(capa, d):
    return {**capa, **{k: d[k] for k in ('imagem', 'arranjo') if _linha(d.get(k))}}


def _pedido_de_direcao(c, d):
    sistema, capa = _base(c)
    capa = _capa_da_direcao(capa, d)
    sistema = _juntar(sistema, d.get('sistema'))
    texto, anexos = c.pedido(1, [], sistema=sistema, cartao=capa, direcao=_linha(d.get('nome')) or None)
    return texto, anexos, _marca([texto, [soma(a) for a in anexos]])


def _direcoes_json(c):
    return ler(c.pasta / 'exemplos' / 'direcoes.json', padrao={})


def _imagem_da_direcao(c, d):
    """o nome vem de um JSON: None se falta ou se aponta para fora do projeto"""
    if not d or d.get('falta'):
        return None
    try:
        f = c.onde(f'exemplos/{d.get("arquivo")}')
    except Erro as e:
        diga(f'ATENCAO: {e}')
        return None
    return f if f.is_file() else None


def _folha_direcoes(c, feitas):
    total = len(_lista_direcoes(c))
    itens = []
    for n in range(1, total + 1):
        f = _imagem_da_direcao(c, feitas.get(str(n)))
        itens.append((n, arte.abrir(f) if f else None))
    diga(f'folha das direcoes: {arte.folha(c.onde("exemplos/direcoes.png"), itens, c.tamanho, capa_extra=False)}')


def direcoes(c):
    with _trava(c):
        exigir_certo(c)
        lista = _lista_direcoes(c)
        _receber_direcoes(c)                 # o que ja chegou nao e pedido de novo
        feitas = _direcoes_json(c)
        pedir = {}
        for n, d in enumerate(lista, 1):
            texto, anexos, marca = _pedido_de_direcao(c, d)
            velha = feitas.get(str(n))
            if velha and velha.get('pedido') == marca and _imagem_da_direcao(c, velha):
                continue
            nome, v = f'direcao-{n}.png', 2
            while (c.pasta / 'exemplos' / nome).exists():
                nome, v = f'direcao-{n}-v{v}.png', v + 1
            pedir[n] = (texto, anexos, marca, nome)
            escrever(c.onde(f'pedidos/direcao-{n}.md'), texto)
        falhas, limite = {}, None

        def guardar(n, **mais):
            feitas[str(n)] = {'arquivo': pedir[n][3], 'pedido': pedir[n][2], **mais}
            gravar(c.onde('exemplos/direcoes.json'), feitas)

        if codex.por_dentro():
            for n, (texto, anexos, _m, nome) in pedir.items():
                guardar(n, falta=True)
                escrever(c.onde(f'pedidos/direcao-{n}.md'), _para_ca(texto, c.onde('exemplos/' + nome)))
                diga(f'direcao {n}: pedido em {c.pasta / "pedidos" / f"direcao-{n}.md"}')
                for k, a in enumerate(anexos, 1):
                    diga(f'  abrir como ref-{k}: {a}')
                diga(f'  destino: {c.onde("exemplos/" + nome)}')
            if pedir:
                diga(f'gere cada imagem com a sua ferramenta image_gen, copie o original para o destino e rode:  nex carrossel receber {c.pasta}')
                return 0
        elif pedir:
            exe = codex.exigir()
            diga(f'gerando pelo Codex (40 a 60 s cada): direcoes {", ".join(map(str, pedir))}')
            with tempfile.TemporaryDirectory(prefix='nex-carrossel-') as tmp:
                tarefas = {n: (lambda t=p[0], a=p[1], d=Path(tmp) / f'{n}.png': codex.gerar(exe, t, a, d) or d) for n, p in pedir.items()}

                def feito(n, arquivo, erro):
                    if erro:
                        falhas[n] = str(erro)
                        return
                    destino = c.onde('exemplos/' + pedir[n][3])
                    with temporario(destino) as t:
                        aviso = arte.encaixar(arquivo, t, c.tamanho)
                        os.replace(t, destino)
                    guardar(n)
                    diga(f'  direcao {n}: {destino}' + (f'\n    ATENCAO: {aviso}' if aviso else ''))

                limite = _em_paralelo(tarefas, feito)
        _folha_direcoes(c, feitas)
    for n, e in sorted(falhas.items()):
        diga(f'FALHOU direcao {n}: {e}')
    if limite:
        falhar(str(limite))
    diga(f'mostre a folha a pessoa. Com a escolha dela:  carrossel escolher {c.pasta.name} <numero>')
    return 2 if falhas else 0


def _receber_direcoes(c):
    feitas, chegou, ruins = _direcoes_json(c), False, 0
    for n, d in feitas.items():
        if not d.get('falta'):
            continue
        try:
            f = c.onde(f'exemplos/{d.get("arquivo")}')           # o nome vem de um JSON: nada fora do projeto
            if not f.is_file():
                continue
            with temporario(f) as tmp:
                aviso = arte.encaixar(f, tmp, c.tamanho)           # o destino pedido recebeu o original: fica no tamanho final
                os.replace(tmp, f)
        except Erro as e:
            diga(f'  nao aceitei a direcao {n}: {e}')
            ruins += 1
            continue
        d.pop('falta')
        chegou = True
        diga(f'  direcao {n}: recebida' + (f'\n    ATENCAO: {aviso}' if aviso else ''))
    if chegou:
        gravar(c.onde('exemplos/direcoes.json'), feitas)
        _folha_direcoes(c, feitas)
    return chegou, ruins


def _copiar_mestre(c, origem):
    destino = reservar(c.perfil_dir, 'referencias/mestre-{n}.png')
    shutil.copyfile(origem, destino)
    return destino.relative_to(c.perfil_dir).as_posix()


def escolher(c, n):
    with _trava(c), _trava_perfil(c):
        lista = _lista_direcoes(c)
        d = _direcoes_json(c).get(str(n))
        f = _imagem_da_direcao(c, d)
        if not 1 <= n <= len(lista) or not f:
            falhar(f'a direcao {n} ainda nao foi gerada. Rode:  carrossel direcoes {c.pasta.name}')
        if d.get('pedido') != _pedido_de_direcao(c, lista[n - 1])[2]:
            falhar(f'a direcao {n} mudou depois da imagem. Rode  carrossel direcoes {c.pasta.name}  e mostre de novo')
        sistema, capa = _base(c)                                     # mudou de ideia: parte do que havia antes da outra escolha
        antes = {'sistema': sistema, 'capa': {k: capa.get(k, '') for k in ('imagem', 'arranjo')}}
        c.sistema = _juntar(sistema, lista[n - 1].get('sistema'))
        c.sistema['mestres'] = [_copiar_mestre(c, f)]
        c.sistema['travado'] = True
        c.sistema['origem'] = c.pasta.name                           # o carrossel de onde saem os mestres
        gravar(c.perfil_dir / 'sistema.json', c.sistema)
        c.cartoes[0].update(_capa_da_direcao(capa, lista[n - 1]))    # a cena escolhida passa a ser a da capa
        gravar(c.pasta / 'carrossel.json', c.dados)
        c.atual['escolha'] = {**antes, 'aplicada': {k: c.cartao(1).get(k, '') for k in antes['capa']}, 'depois': _sem_a_escolha(c.sistema)}
        c.atual['direcao_escolhida'] = _linha(lista[n - 1].get('nome'))
        if c.aprovado().get('exemplo'):
            c.aprovar_em('exemplo', None)                            # o sim era para a outra cara
            diga('o exemplo precisa de um novo sim: a cara mudou.')
        if _modo(c.cartao(1)) == 'gpt':
            capa_nova = c.instalar(1, f)[0].name
        else:                                                        # capa com a foto ou o html da pessoa: a previa so mostra a direcao
            c.salvar()
            capa_nova = f'ainda por montar ({_modo(c.cartao(1))}): rode gerar'
    diga(f'direcao {n} escolhida: design system travado, mestre em {c.sistema["mestres"][0]}, capa = {capa_nova}')
    return 0


# ------------------------------------------------------------------ aprovar, voltar, entregar
def _sem_divergencia(c, conferi, quais=None):
    difs = {i: d for i, d in c.diferencas().items() if not quais or i in quais}
    if difs and not conferi:
        falhar('o texto na imagem esta diferente do pedido:\n  ' + '\n  '.join(f'cartao {i}: {x}' for i, d in difs.items() for x in d) +
               '\nCorrija com  gerar --cartoes N --ajuste "..."  ou, se olhou e esta certo, repita com  --conferi "motivo"')
    if difs:
        c.atual.setdefault('conferidos', {}).update({c._olhado(i): conferi for i in difs})
        c.salvar()


def _prontos(c, quais):
    falta = [i for i in quais if not c.atual_de(i)]
    velhos = [i for i in quais if c.atual_de(i) and c.velho(i)]
    if falta or velhos:
        falhar((f'faltam os cartoes {", ".join(map(str, falta))}. ' if falta else '') +
               (f'os cartoes {", ".join(map(str, velhos))} mudaram depois de gerados. ' if velhos else '') + 'Rode gerar.')


def aprovar(c, etapa, conferi=None):
    with _trava(c):
        exigir_certo(c)
        if etapa == 'exemplo':
            quais = c.exemplo()
            _prontos(c, quais)
            _sem_divergencia(c, conferi, quais)          # o exemplo vira referencia dos outros: texto trocado nele se espalha
            with _trava_perfil(c):
                c.sistema = _objeto(c.perfil_dir / 'sistema.json')
                if not c.sistema.get('travado') or c.sistema.get('origem') == c.pasta.name:         # a escolha travou com a capa crua: vale a aprovada
                    miolo = next((i for i in quais if i != 1 and _modo(c.cartao(i)) != 'pronto'), None)
                    c.sistema['mestres'] = [_copiar_mestre(c, c.atual_de(i)) for i in (1 if 1 in quais else None, miolo) if i]
                    c.sistema.update(travado=True, origem=c.pasta.name)
                    gravar(c.perfil_dir / 'sistema.json', c.sistema)
                    diga(f'design system travado. Mestres: {", ".join(c.sistema["mestres"])}')
                c.aprovar_em('exemplo', {'quando': _agora(), 'cartoes': {
                    c.numero(i): {'arquivo': c.atual_de(i).name, 'textos': _textos(c.cartao(i))} for i in quais}})
            diga('exemplo aprovado. Agora:  gerar  faz os outros cartoes.')
            return 0
        _prontos(c, range(1, len(c.cartoes) + 1))
        _sem_divergencia(c, conferi)
        if ler(c.pasta / 'saida' / 'folha.json', padrao={}).get('marca') != c.mostrado():
            c.folha()
            falhar('a folha estava velha e foi refeita: mostre a pessoa e, com o sim, rode  aprovar <pasta> final  de novo')
        if c.nao_lidos():
            c.a_conferir(c.nao_lidos())
        c.aprovar_em('final', {'quando': _agora(), 'assinatura': c.versoes_aprovadas(), 'conferi': conferi})
    diga('final aprovado. Agora:  entregar')
    return 0


def voltar(c, cartao, versao):
    try:
        i = int(cartao)
        n = int(re.search(r'(?:^|v)(\d+)(?:\.png)?$', str(versao))[1])
    except (ValueError, TypeError):
        falhar('use  voltar <pasta> <cartao> <versao>, por exemplo  voltar 001-tema 2 1')
    if not 1 <= i <= len(c.cartoes):
        falhar(f'cartao {i} nao existe')
    f = c.pasta / 'cartoes' / f'{c.numero(i)}-v{n}.png'
    if not f.is_file():
        falhar(f'cartao {i} nao tem versao {n}')
    with _trava(c):
        c.atual[c.numero(i)] = f.name
        if c.atual.get('pedidos', {}).get(f.name) != c.assinatura(i):
            if _modo(c.cartao(i)) == 'gpt':
                c.atual.setdefault('escolhidas', {})[f.name] = c.assinatura(i)          # a pessoa escolheu: gerar nao refaz por cima
                diga(f'ATENCAO cartao {i}: a versao {n} foi feita com outro pedido. Olhe antes de aprovar.')
            else:
                diga(f'ATENCAO cartao {i}: o conteudo mudou desde a versao {n}; ela fica como desatualizada e gerar faz outra.')
        c.salvar()
        c.folha()
    diga(f'cartao {i} voltou para a versao {n}')
    for x in c.diferencas().get(i, []):
        diga(f'DIVERGENCIA cartao {i}: {x}')
    return 0


def entregar(c, pdf=False, conferi=None):
    with _trava(c):
        exigir_certo(c)
        total = len(c.cartoes)
        _prontos(c, range(1, total + 1))
        aprovado = c.aprovado()
        final = aprovado.get('final') or falhar('falta o sim da pessoa para a versao final:  aprovar <pasta> final')
        if final.get('assinatura') != c.versoes_aprovadas():
            falhar('o carrossel mudou depois da aprovacao final. Mostre de novo e rode  aprovar <pasta> final')
        _sem_divergencia(c, conferi or final.get('conferi'))
        for nn, a in (aprovado.get('exemplo') or {}).get('cartoes', {}).items():
            i = int(nn)
            if i > total or c.atual_de(i).name != a.get('arquivo') or _textos(c.cartao(i)) != a.get('textos'):
                diga(f'ATENCAO: o cartao {i} mudou desde o exemplo aprovado')
        imagens = [c.final(i) for i in range(1, total + 1)]
        nosso = aprovado.get('entrega') or {}
        with tempfile.TemporaryDirectory(prefix='nex-entrega-') as tmp:
            tmp = Path(tmp)
            for i, im in enumerate(imagens, 1):
                arte.jpg(im, tmp / f'{c.numero(i)}.jpg')
            if pdf or c.destino == 'linkedin':
                arte.pdf(imagens, tmp / 'carrossel.pdf')
            legenda = str(c.dados.get('legenda') or '').strip()
            alt = [f'{i}. ' + ' '.join(x for x in (re.sub(r'(?<![.!?])$', '.', _linha(k.get('alt'))) if _linha(k.get('alt')) else '',
                                                   'Texto: ' + ' / '.join(_textos(k)) if _textos(k) else '') if x)
                   for i, k in enumerate(c.cartoes, 1)]                   # o que se ve e o que esta escrito: quem usa leitor de tela so tem isto
            (tmp / 'legenda.txt').write_text(legenda + '\n', encoding='utf-8')          # so o que se cola no post
            (tmp / 'texto-alternativo.txt').write_text('\n'.join(alt) + '\n', encoding='utf-8')
            novos = {f.name: soma(f) for f in sorted(tmp.iterdir())}
            destino = c.onde('entrega/legenda.txt').parent
            meio = aprovado.get('pendente') or {}                # de uma entrega interrompida
            for nome in {*novos, *nosso, *meio}:                 # arquivo que a pessoa mexeu nao e apagado nem trocado
                f = c.onde(f'entrega/{Path(nome).name}')
                if f.exists() and soma(f) not in (nosso.get(nome), novos.get(nome), *meio.get(nome, [])):
                    falhar(f'{f} foi mudado fora daqui. Mude o nome ou tire de entrega/ e rode de novo.')
            c.aprovar_em('pendente', {k: [*meio.get(k, []), *[x for x in [novos.get(k)] if x]] for k in {*meio, *novos}})
            for nome in {*nosso, *meio} - set(novos):
                c.onde(f'entrega/{Path(nome).name}').unlink(missing_ok=True)
            for nome in novos:
                f = c.onde(f'entrega/{nome}')
                with temporario(f) as t:
                    shutil.copyfile(tmp / nome, t)
                    os.replace(t, f)
        c.aprovar_em('entrega', novos)
        c.aprovar_em('pendente', {})
        registro = {'pasta': c.pasta.name, 'tema': c.dados.get('tema', ''), 'formato': c.dados.get('formato', ''),
                    'direcao': c.dados.get('direcao') or c.atual.get('direcao_escolhida', ''), 'tipo_de_capa': c.dados.get('tipo_de_capa', ''),
                    'titulo_da_capa': _linha(c.cartao(1).get('titulo')), 'data': _hoje()}
        with _trava_perfil(c):
            perfil = _objeto(c.perfil_dir / 'perfil.json')
            perfil['feitos'] = [x for x in perfil.get('feitos') or [] if x.get('pasta') != c.pasta.name] + [registro]
            gravar(c.perfil_dir / 'perfil.json', perfil)
    diga(f'entrega pronta em {destino}: {", ".join(novos)}')
    return 0


# ------------------------------------------------------------------ comandos
def registrar(sub):
    ajuda = 'carrossel: perfil da marca, design system, cartoes pelo Codex, folha e entrega'
    p = sub.add_parser('carrossel', help=ajuda, description=ajuda)
    s = p.add_subparsers(dest='acao', required=True)

    def acao(nome, ajuda, *posicionais):
        q = s.add_parser(nome, help=ajuda, description=ajuda)
        for x in posicionais:
            q.add_argument(x)
        return q

    acao('perfil', 'cria ou abre o perfil de uma marca', 'perfil')
    acao('perfis', 'lista os perfis')
    acao('novo', 'cria um carrossel no perfil', 'perfil', 'tema')
    acao('conferir', 'confere o carrossel.json antes de gerar', 'pasta')
    acao('direcoes', 'gera a capa uma vez para cada direcao', 'pasta')
    acao('escolher', 'trava o design system na direcao escolhida', 'pasta').add_argument('n', type=int)
    q = acao('gerar', 'gera os cartoes (primeiro so os de exemplo)', 'pasta')
    q.add_argument('--cartoes', help='so estes, ex.: 2,5')
    q.add_argument('--ajuste', help='com --cartoes: edita a versao atual, mudando so isto')
    q.add_argument('--api', action='store_true', help='em vez do Codex, escreve o plano para "nex gerar" (pago)')
    q.add_argument('--sem-leitura', action='store_true', help='nao confere o texto pelo Codex')
    q = acao('aprovar', 'registra o sim da pessoa', 'pasta')
    q.add_argument('etapa', choices=['exemplo', 'final'])
    q.add_argument('--conferi', metavar='MOTIVO', help='aceita divergencia de texto que foi olhada')
    acao('voltar', 'volta um cartao para uma versao anterior', 'pasta', 'cartao', 'versao')
    acao('receber', 'pega o que chegou em entrada/ (ou em geracao/)', 'pasta')
    acao('folha', 'refaz a folha', 'pasta')
    q = acao('entregar', 'faz os arquivos para postar', 'pasta')
    q.add_argument('--pdf', action='store_true', help='tambem em PDF (no LinkedIn ele ja sai)')
    q.add_argument('--conferi', metavar='MOTIVO')


def executar(a):
    if a.cmd != 'carrossel':
        return None
    if a.acao == 'perfil':
        return abrir_perfil(a.perfil)
    if a.acao == 'perfis':
        for p in perfis():
            diga(f'{p.name}: {len(feitos(p))} carrossel(s)')
        if not perfis():
            diga('nenhum perfil. Crie com:  carrossel perfil "<nome>"')
        return 0
    if a.acao == 'novo':
        return novo(a.perfil, a.tema)
    c = Carrossel(a.pasta)
    if a.acao == 'conferir':
        erros, avisos = conferir(c)
        for x in erros:
            diga(f'ERRO: {x}')
        for x in avisos:
            diga(f'ATENCAO: {x}')
        diga(f'{len(erros)} erro(s), {len(avisos)} aviso(s)')
        return 1 if erros else 0
    if a.acao == 'gerar':
        return gerar(c, a.cartoes, a.ajuste or '', a.api, a.sem_leitura)
    if a.acao == 'folha':
        c.folha()
        return 0
    if a.acao == 'direcoes':
        return direcoes(c)
    if a.acao == 'escolher':
        return escolher(c, a.n)
    if a.acao == 'aprovar':
        return aprovar(c, a.etapa, a.conferi)
    if a.acao == 'voltar':
        return voltar(c, a.cartao, a.versao)
    if a.acao == 'receber':
        return receber(c)
    return entregar(c, a.pdf, a.conferi)

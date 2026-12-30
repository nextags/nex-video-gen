"""Geracao paga de imagem e video. Um pedido pago = uma pasta, geracao/0007-cena/, onde so se acrescenta:

  pedido.json     o corpo exato, a assinatura dos anexos e o preco maximo aprovado. Gravado ANTES do envio
  resposta.json   o que o provedor devolveu, gravado antes de interpretar (resposta-do-painel.json: a consulta pelo
                  numero que a pessoa achou no painel, quando o envio ficou sem resposta)
  resultado.*     a imagem ou o video, conferido
  recibo.json     como terminou e quanto custou
  encerrado.json  a pessoa desistiu de esperar

O estado e os arquivos que existem. Nao ha estado global. Gastar tem dois passos: `ver` mostra o preco e um codigo;
`pagar <codigo>` envia exatamente aquilo. So `pagar` gasta; `buscar` so consulta e baixa o que ja foi pago.
Rede em rede.py, provedores em provedores.py, arquivos em arquivos.py, caminho sem API em manual.py."""
import argparse
import datetime
import hashlib
import json
import re
import secrets
import time
import urllib.parse
from decimal import ROUND_CEILING, Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace

from . import arquivos, pago, rede
from .provedores import ADAPTADORES, NaoAceita, ajuste, dolar
from .rede import Incerto, Recusado, limpar
from .util import Erro, diga, falhar, ler, precisa, sair_com_erro

PLANO, GERACAO = 'plano-geracao.json', 'geracao'
CAMPOS = {'id', 'tipo', 'prompt', 'provedor', 'modelo', 'duracao', 'duracao_texto', 'proporcao', 'resolucao', 'som', 'anexos',
          'parametros', 'preco_usd', 'fonte_preco', 'pessoa_real', 'autorizacao',
          'oque', 'cena', 'reaproveita', 'onde', 'conferir', 'se_errar'}            # estes seis so orientam a pessoa
CAMPO_DE_MIDIA = re.compile(r'(\w+_)?(image|video|audio|frame|images|videos|audios|frames)(_urls?)?')
# o que pode sair errado ao ler o que um servidor escreveu
ESTRANHO = (Incerto, Recusado, KeyError, IndexError, ValueError, TypeError, AttributeError, ArithmeticError, OSError)


def _motivo(e):
    """o que dizer de um erro. Texto do servidor nunca aparece."""
    return limpar(e) if isinstance(e, (Erro, Incerto, Recusado)) else f'erro no disco ({e.strerror})' \
        if isinstance(e, OSError) else 'a resposta veio num formato inesperado'


# ------------------------------------------------------------------ plano
def carregar_plano(pasta):
    f = Path(pasta) / PLANO
    if not f.exists():
        falhar(f'falta o {PLANO} no projeto. A skill nex-gerar descreve o formato (references/plano.md).')
    plano = ler(f)
    itens = plano.get('itens') if isinstance(plano, dict) else None
    if not isinstance(itens, list) or not itens or not all(isinstance(i, dict) for i in itens):
        falhar(f'{PLANO} precisa de uma lista "itens".')
    for it in itens:
        for campo, padrao in (('provedor', plano.get('provedor')), ('proporcao', plano.get('proporcao', '9:16')), ('anexos', []),
                              ('parametros', {})):
            it.setdefault(campo, padrao)
        _validar(it)
    ids = [i['id'].lower() for i in itens]
    if len(set(ids)) < len(ids):
        falhar('ha dois itens com o mesmo "id" no plano')
    return itens


def _validar(it):
    i = it.get('id')

    def exige(certo, msg):
        if not certo:
            falhar(f'item {i}: {msg}')
    exige(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,60}', str(i)), '"id" com letras, numeros, - e _ (vira nome de pasta)')
    estranhos = sorted(set(it) - CAMPOS)
    exige(not estranhos, f'campo desconhecido: {", ".join(estranhos)}')
    exige(it.get('tipo') in ('imagem', 'video'), '"tipo" e imagem ou video')
    exige(isinstance(it['anexos'], list) and isinstance(it['parametros'], dict), '"anexos" e uma lista e "parametros", um objeto')
    exige(str(it.get('prompt') or '').strip(), 'falta o "prompt"')
    exige(re.fullmatch(r'[1-9]\d?:[1-9]\d?', str(it['proporcao'])), '"proporcao" como 9:16')
    exige(it.get('som') in (None, True, False), '"som" e true ou false')
    if it['tipo'] == 'video':
        d = it.get('duracao')
        exige(type(d) is int and 0 < d <= 120, 'video precisa de "duracao" em segundos inteiros')
    else:
        exige(not it.get('duracao') and it.get('som') is None, 'imagem nao tem "duracao" nem "som"')
    exige(not it.get('pessoa_real') or str(it.get('autorizacao') or '').strip(),
          'pessoa real so com a imagem que a propria pessoa mandou e autorizou. Preencha "autorizacao" (quem e quando) ou tire a pessoa.')
    if it.get('modelo') or it.get('provedor'):
        exige(it['provedor'] in ADAPTADORES, f'"provedor" e um destes: {", ".join(ADAPTADORES)}')
        exige(re.fullmatch(r'\w[\w.:-]*(/\w[\w.:-]*)*', str(it.get('modelo') or 'x')), '"modelo" e o nome do catalogo, sem endereco')
        aceitos = ADAPTADORES[it['provedor']].parametros[it['tipo']]
        for k, v in it['parametros'].items():
            exige(k in aceitos, f'"parametros.{k}" nao e aceito aqui. O que da: {", ".join(aceitos) or "nada"}. Duracao, resolucao, '
                                f'proporcao, som e anexo sao campos do item.')
            regra = aceitos[k]
            certo = v in regra if isinstance(regra, tuple) else type(v) in ((int, float) if regra is float else (regra,))
            exige(certo, f'"parametros.{k}" precisa ser ' + (' ou '.join(regra) if isinstance(regra, tuple) else regra.__name__))
    for a in it['anexos']:
        exige(isinstance(a, dict) and a.get('arquivo') and set(a) <= {'arquivo', 'papel', 'campo'},
              'cada anexo tem "arquivo" (caminho dentro do projeto), "papel" e, se o modelo pedir, "campo"')
        exige(a.setdefault('papel', 'referencia') in ('referencia', 'inicial', 'final'), '"papel" e referencia, inicial ou final')
        exige(a['papel'] == 'referencia' or [b.get('papel') for b in it['anexos']].count(a['papel']) == 1, f'so um anexo pode ser "{a["papel"]}"')
        exige('campo' not in a or CAMPO_DE_MIDIA.fullmatch(str(a['campo'])), f'"campo" {a.get("campo")!r} nao e um campo de imagem, video ou audio')


def do_projeto(pasta, relativo):
    """caminho de um anexo: tem de cair dentro do projeto, mesmo seguindo links"""
    f = Path(pasta) / relativo
    if Path(pasta).resolve() not in f.resolve().parents:
        falhar(f'o anexo {relativo} precisa estar dentro da pasta do projeto')
    return f


# ------------------------------------------------------------------ pastas dos pedidos
def _agora():
    return datetime.datetime.now().isoformat(timespec='seconds')


def _json(dados):
    return json.dumps(dados, ensure_ascii=False, indent=2) + '\n'


class Pedido:
    """uma pasta geracao/0007-cena. O estado sai dos arquivos que existem nela."""

    def __init__(self, pasta):
        self.pasta, self.numero, self.erros = arquivos.sem_link(pasta), pasta.name.split('-')[0], 0
        self.dados, self.recibo = self.ler('pedido.json', 'preco_maximo'), self.ler('recibo.json', 'situacao')
        self.legivel = bool(self.dados) and bool(self.recibo) == self.tem('recibo.json')

    def tem(self, nome):
        return (self.pasta / nome).exists()

    def ler(self, nome, campo=None):
        """{} se falta, nao e JSON ou nao traz o campo"""
        try:
            d = json.loads((self.pasta / nome).read_bytes())
        except (OSError, ValueError):
            return {}
        return d if isinstance(d, dict) and (not campo or campo in d) else {}

    @property
    def resposta(self):
        return self.ler('resposta-do-painel.json') or self.ler('resposta.json')

    @property
    def respondido(self):
        return self.tem('resposta.json') or self.tem('resposta-do-painel.json')

    @property
    def estado(self):
        return 'ilegivel' if not self.legivel else self.recibo['situacao'] if self.recibo else \
            'encerrado' if self.tem('encerrado.json') else 'enviado' if self.respondido else 'sem resposta'

    @property
    def aberto(self):
        """sem desfecho conhecido: trava qualquer pagamento"""
        return self.estado in ('enviado', 'sem resposta', 'ilegivel')

    @property
    def custo(self):
        """o custo real; sem ele, o maximo aprovado"""
        real = self.recibo.get('custo')
        return Decimal(self.dados.get('preco_maximo', 0) if real is None else real)

    @property
    def resultado(self):
        return next(iter(sorted(self.pasta.glob('resultado.*'))), None)

    def fechar(self, situacao, custo=None, **mais):
        """o recibo. Custo que nao veio, ou zero num pedido pronto (conta com chave do fornecedor), fica em branco: vale o maximo"""
        custo = _positivo(custo) or (0 if custo == 0 and situacao != 'pronto' else None)
        if custo == 0:
            pago.desfecho(self.pasta.parent.parent, self.dados['assinatura'], self.dados['tentativa'], 'nao-cobrado', mais)
        self.recibo = {'situacao': situacao, 'custo': None if custo is None else str(custo), 'quando': _agora(), **mais}
        arquivos.acrescentar(self.pasta / 'recibo.json', _json(self.recibo))

    @property
    def sumiu(self):
        return self.estado == 'pronto' and self.respondido and not self.resultado

    def __str__(self):
        fim = f' -> {GERACAO}/{self.pasta.name}/{self.resultado.name}' if self.resultado else \
            f'; o arquivo sumiu: gerar buscar <projeto> {self.numero}' if self.sumiu else ''
        return f'{self.pasta.name}: {self.estado}, {usd(self.custo)}{fim}'


def pedidos_de(pasta):
    raiz = arquivos.sem_link(Path(pasta) / GERACAO)
    achados = [d for d in raiz.glob('*') if re.match(r'\d{4,}-', d.name)] if raiz.exists() else []
    return [Pedido(d) for d in sorted(achados, key=lambda d: int(d.name.split('-')[0]))]


def um_por_vez(pasta):
    return arquivos.trava(Path(pasta) / '.gerando', 'ja existe um comando "gerar" rodando neste projeto. Espere terminar e rode de novo.')


def nova_pasta(pasta, item, encher):
    """a pasta do proximo numero aparece inteira ou nao aparece. `encher(dir)` grava o que ela traz."""
    raiz = arquivos.pasta_de(pasta, GERACAO)
    n = max((int(p.numero) for p in pedidos_de(pasta)), default=0) + 1
    tmp = raiz / f'.tmp-{secrets.token_hex(8)}'
    tmp.mkdir()
    encher(tmp)
    return Pedido(arquivos.assumir(tmp, raiz / f'{n:04d}-{item}'))


# ------------------------------------------------------------------ preco e codigo
def usd(v):
    """nunca mostra menos do que e: arredonda para cima na 6a casa"""
    inteiro, casas = f'{v.quantize(Decimal("0.000001"), rounding=ROUND_CEILING):f}'.split('.')
    return f'US$ {inteiro}.{casas.rstrip("0").ljust(3, "0")}'


def _positivo(v):
    try:
        d = Decimal(str(v))
    except InvalidOperation:
        return None
    return d if d.is_finite() and d > 0 and not isinstance(v, bool) else None


def _preco(ad, it, corpo):
    """(maximo, de onde vem, conta): o maior entre o que o provedor calcula e o que a pessoa informou, com a fonte oficial"""
    dito = None
    if it.get('preco_usd') is not None or it.get('fonte_preco'):
        dito, fonte = _positivo(it.get('preco_usd')), urllib.parse.urlsplit(str(it.get('fonte_preco') or ''))
        oficial = fonte.scheme == 'https' and any(('.' + str(fonte.hostname)).endswith('.' + d) for d in ad.dominios)
        if not dito or not oficial:
            falhar(f'"preco_usd" e o preco total desta geracao, maior que zero, e "fonte_preco" e a pagina de precos em '
                   f'https://{ad.dominios[0]}')
    vivo, motivo = None, ''
    try:
        vivo = ad.preco(it, corpo)
    except NaoAceita as e:
        falhar(str(e))
    except ESTRANHO + (Erro,) as e:
        motivo = f' ({_motivo(e)})'
    if vivo and _positivo(vivo[0]) and vivo[0] >= (dito or 0):
        return vivo[0], ad.origem, f'{vivo[1]}; fonte: {ad.nome}, consultado agora'
    if dito:
        return dito, 'informado no plano', f'fonte: {it["fonte_preco"]}'
    falhar(f'nao consegui calcular o preco{motivo}. Veja a pagina de precos em {" ou ".join(ad.dominios)} e ponha no item '
           f'"preco_usd" (total desta geracao: se for por segundo, multiplique pela duracao) e "fonte_preco" (o endereco da pagina)')


def _proposta(pasta, it):
    """o pedido como sairia agora, ainda sem preco: corpo, assinatura e os envios iguais que ja sairam (pago.py)"""
    if not it.get('provedor') or not it.get('modelo'):
        falhar('falta "provedor" e "modelo" (so o caminho por API precisa)')
    ad, anexos = ADAPTADORES[it['provedor']](), []
    for a in it['anexos']:
        f = do_projeto(pasta, a['arquivo'])
        if not f.is_file():
            falhar(f'o anexo {a["arquivo"]} nao esta no projeto')
        tipo, ext = arquivos.conferir(f)
        if tipo not in ad.anexos:
            falhar(f'o anexo {a["arquivo"]} nao e {" ou ".join(ad.anexos)} de verdade. So midia sai do projeto.')
        dados = f.read_bytes()                               # o que foi assinado e o que sai
        anexos.append(dict(a, dados=dados, ext=ext, mime=arquivos.MIME[ext], sha256=hashlib.sha256(dados).hexdigest()))
    corpo = ad.corpo(it, anexos, lambda a: f'https://example.com/anexo-{a["sha256"]}{a["ext"]}')
    assinatura = pago.assinar(ad.nome, ad.rota(it), corpo)
    return SimpleNamespace(pasta=Path(pasta), it=it, ad=ad, anexos=anexos, corpo=corpo, assinatura=assinatura,
                           ja=pago.envios(pasta, assinatura))


def _orcar(prop):
    """preco e codigo. O codigo muda com o projeto, o corpo, os anexos, o preco e quantas vezes isto ja foi pedido: vale um envio."""
    prop.valor, prop.origem, prop.conta = _preco(prop.ad, prop.it, prop.corpo)
    prop.tentativa = max(prop.ja, default=0) + 1
    prop.codigo = f'{prop.it["id"]}-{pago.assinar(str(prop.pasta.resolve()), prop.assinatura, dolar(prop.valor), prop.tentativa)[:8]}'
    return prop


def _ultimo(prop, n):
    """como ficou a tentativa n deste mesmo pedido"""
    p = next((p for p in pedidos_de(prop.pasta) if (p.dados.get('assinatura'), p.dados.get('tentativa')) == (prop.assinatura, n)), None)
    d = pago.ler(prop.pasta, prop.assinatura, n, 'envio')
    fica = f'o resultado esta em {d["onde"]}' if d.get('onde') and Path(d['onde']).is_dir() else 'a pasta do resultado foi retirada'
    return str(p) if p else f'enviado em {d.get("quando")}; {fica}'


def _valer(pasta, codigo):
    """o pedido que o codigo aprovou, relido agora: plano, anexos, preco e o que ja foi pago. Mudou qualquer coisa, nao vale."""
    it = next((i for i in carregar_plano(pasta) if i['id'] == codigo.rpartition('-')[0]), None)
    prop = it and _orcar(_proposta(pasta, it))
    if not prop or prop.codigo != codigo:
        motivo = 'o item nao esta no plano' if not prop else f'este pedido ja foi feito -> {_ultimo(prop, max(prop.ja))}' if prop.ja \
            else 'o pedido, um anexo ou o preco mudou'
        falhar(f'o codigo {codigo} nao vale: {motivo}. Rode  gerar ver <projeto>  e aprove o que aparecer la.')
    return prop


# ------------------------------------------------------------------ ver
def _resumo(it):
    som = {None: 'som: padrao do modelo', True: 'com som', False: 'sem som'}[it.get('som')]
    partes = [f'{it["duracao"]} s', som] if it['tipo'] == 'video' else []
    partes += [it['proporcao'], it.get('resolucao') or 'resolucao padrao do modelo', *(f'{k}={v}' for k, v in it['parametros'].items())]
    papel = {'inicial': 'primeiro quadro', 'final': 'ultimo quadro', 'referencia': 'referencia'}
    return ', '.join(partes) + '; anexos: ' + (', '.join(f'{a["arquivo"]} ({papel[a["papel"]]})' for a in it['anexos']) or 'nenhum')


def ver(pasta, quais=(), outra=False):
    """mostra preco e codigo de cada item. Nao gasta e nao grava nada."""
    itens, pedidos = carregar_plano(pasta), pedidos_de(pasta)
    fora = set(quais) - {i['id'] for i in itens}
    if fora:
        falhar('item que nao esta no plano: ' + ', '.join(sorted(fora)))
    if outra and not quais:
        falhar('--outra pede de quais itens: gerar ver <projeto> <item> --outra')
    itens = [i for i in itens if not quais or i['id'] in quais]
    contam = sorted({i['provedor'] for i in itens if i.get('modelo') and i['provedor'] in ('fal', 'higgsfield')})
    if contam:
        diga(f'Para calcular o preco, o modelo e os parametros, inclusive o texto do prompt, vao para {" e ".join(contam)} (os anexos '
             'nao). Essa consulta nao e cobrada.')
    linhas = []
    for it in itens:
        diga(f'\n{it["id"]} ({it["tipo"]}{", " + it["oque"] if it.get("oque") else ""})')
        diga(f'  pedido: {it.get("provedor") or "sem provedor"}, {it.get("modelo") or "sem modelo"}; {_resumo(it)}')
        prompt = ' '.join(it['prompt'].split())
        diga(f'  prompt: {prompt[:160]}{"..." if len(prompt) > 160 else ""}')
        try:
            prop = _proposta(pasta, it)
            pagos = pago.cobrados(prop.ja)
            if pagos and not outra:
                diga(f'  igual a um pedido ja feito, sem codigo -> {_ultimo(prop, pagos[-1])}\n  Para pagar outra tentativa: gerar ver <projeto> '
                     f'{it["id"]} --outra')
                continue
            linhas.append(_orcar(prop))
        except Erro as e:
            diga(f'  sem codigo: {limpar(e)}')
            continue
        diga(f'  preco maximo: {usd(prop.valor)} ({prop.origem}: {prop.conta})')
        diga(f'  codigo: {prop.codigo}' + (f'   (tentativa {prop.tentativa} deste mesmo pedido)' if prop.tentativa > 1 else ''))
    if linhas:
        diga('\n| item | preco maximo | de onde vem | codigo |\n|---|---|---|---|')
        for p in linhas:
            diga(f'| {p.it["id"]} | {usd(p.valor)} | {p.origem} | {p.codigo} |')
        diga(f'| **soma** | **{usd(sum(p.valor for p in linhas))}** | | |')
        diga('E o maximo pela conta acima. Nao e garantia do provedor, sobretudo em estimativa e preco informado: se ele cobrar mais, eu '
             'paro e aviso.')
    if pedidos:
        diga('\nPedidos deste projeto:')
        for p in pedidos:
            diga(f'  {p}')
        diga(f'  gasto ate agora: {usd(sum(p.custo for p in pedidos))} (sem custo informado, conta o maximo aprovado)')
    if any(p.aberto for p in pedidos):
        diga('  Ha pedido sem desfecho: nada pode ser pago ate  gerar buscar <projeto>  ou  gerar encerrar <projeto> <numero> "motivo"')
    diga('\nNada foi cobrado.' + (' Com o sim da pessoa: gerar pagar <projeto> <codigo> [<codigo> ...]' if linhas else ''))
    return {p.it['id']: p.codigo for p in linhas}


# ------------------------------------------------------------------ pagar: a unica acao que gasta
def pagar(pasta, codigos):
    """envia exatamente o que os codigos aprovaram. Um codigo que nao vale: nada sai. Um problema: para ali."""
    precisa('ffmpeg', 'ffprobe')                             # sem eles nao da para conferir o que for pago
    with um_por_vez(pasta):
        abertos = [str(p) for p in pedidos_de(pasta) if p.aberto]
        if abertos:
            falhar('nada foi enviado. Ha pedido sem desfecho conhecido, que pode ter sido cobrado:\n  ' + '\n  '.join(abertos) +
                   '\nPrimeiro  gerar buscar <projeto>  (nao gasta). Se nao resolver:  gerar encerrar <projeto> <numero> "motivo"')
        codigos = list(dict.fromkeys(codigos))
        try:
            props = [_valer(pasta, c) for c in codigos]
            for prop in props:
                rede.chave(prop.ad.nome)
        except Erro as e:
            falhar(f'nada foi enviado: {e}')
        if len({p.assinatura for p in props}) < len(props):
            falhar('nada foi enviado: dois destes codigos sao do mesmo pedido. Pague um e use o mesmo arquivo.')
        while codigos and _enviar(pasta, codigos.pop(0)):
            pass
        if codigos:
            diga('Parei aqui. Nao enviei: ' + ', '.join(codigos))
        if any(p.estado == 'enviado' for p in pedidos_de(pasta)):
            diga('\nAgora:  gerar buscar <projeto>  (espera, baixa e confere; nao gasta)')


def _enviar(pasta, codigo):
    """pedido.json e o registro em pagos/ no disco, envio, resposta.json no disco, e so entao a leitura. False: melhor nao enviar
    o proximo."""
    item = codigo.rpartition('-')[0]
    try:
        prop = _valer(pasta, codigo)                         # a pessoa pode ter mexido no plano durante o envio anterior
        corpo = prop.ad.corpo(prop.it, prop.anexos, prop.ad.anexo)      # pode subir anexo; ainda nao custa
        prop = _valer(pasta, codigo) if prop.anexos else prop           # subir demora
    except ESTRANHO + (Erro,) as e:
        diga(f'{item}: nada foi pedido: {_motivo(e)}')
        return False
    it, ad = prop.it, prop.ad
    dados = {'item': it['id'], 'tipo': it['tipo'], 'provedor': ad.nome, 'modelo': it['modelo'], 'rota': ad.rota(it), 'corpo': prop.corpo,
             'anexos': [{k: a[k] for k in ('arquivo', 'papel', 'sha256')} for a in prop.anexos], 'assinatura': prop.assinatura,
             'preco_maximo': f'{prop.valor:f}', 'conta': f'{prop.origem}: {prop.conta}', 'codigo': prop.codigo, 'tentativa': prop.tentativa,
             'pediu': {k: it.get(k) for k in ('tipo', 'duracao', 'proporcao', 'som')}, 'quando': _agora()}
    p = nova_pasta(pasta, it['id'], lambda d: arquivos.acrescentar(d / 'pedido.json', _json(dados)))
    pago.registrar(pasta, prop.assinatura, prop.tentativa, {'oque': it['prompt'], 'provedor': ad.nome, 'modelo': it['modelo'],
                                                            'codigo': codigo, 'onde': str(p.pasta.resolve())})
    diga(f'{p.pasta.name}: enviando para {ad.nome}, ate {usd(prop.valor)}')
    try:
        bruto = ad.enviar(it, corpo)
    except Recusado as e:
        p.fechar('recusado', custo=0, motivo=limpar(e))
        diga(f'  recusado, nada cobrado: {limpar(e)}')
        return False
    except Incerto as e:
        diga(f'  {limpar(e)}\n{_duvida(p)}')
        return False
    pago.guardar(p.pasta / 'resposta.json', rede.sem_chave(bruto))
    try:
        r = ad.ler(json.loads(bruto), dados)
        if not r['consulta'] and not r.get('saida'):
            raise Incerto('a resposta veio sem o numero do pedido e sem o arquivo')
        if not r.get('custo') or Decimal(str(r['custo'])) <= prop.valor:
            return True
        diga(f'  ATENCAO: o provedor cobrou {usd(Decimal(str(r["custo"])))}, mais que o aprovado')
    except ESTRANHO as e:
        diga(f'  {_motivo(e)}\n{_duvida(p)}')
    return False


def _duvida(p):
    return (f'  {p.numero}: sem resposta clara; PODE ter sido cobrado ({usd(p.custo)} contados) e nao reenvio. Confira no painel do '
            f'{p.dados["provedor"]} um pedido de {p.dados["modelo"]} por volta de {p.dados["quando"]}:\n'
            f'    achou o numero dele: gerar buscar <projeto> {p.numero} --numero-no-painel <numero>\n'
            f'    achou o arquivo pronto: baixe em entrada/{p.dados["item"]}.(png|mp4), rode  gerar receber <projeto>  e encerre o {p.numero}\n'
            f'    nao achou: gerar encerrar <projeto> {p.numero} "nao consta no painel"')


# ------------------------------------------------------------------ buscar: nunca gasta
def _achar(pasta, numero):
    n = str(numero).split('-')[0]
    p = next((p for p in pedidos_de(pasta) if n.isdigit() and int(p.numero) == int(n)), None)
    return p or falhar(f'nao ha pedido {numero} em {GERACAO}/')


def buscar(pasta, numeros=(), no_painel=None):
    """consulta e baixa o que ja foi pago, sem enviar pedido nenhum"""
    precisa('ffmpeg', 'ffprobe')
    with um_por_vez(pasta):
        fila = [_achar(pasta, n) for n in numeros] or [p for p in pedidos_de(pasta) if p.aberto]
        if no_painel is not None:
            if len(numeros) != 1:
                falhar('--numero-no-painel vale para um pedido: gerar buscar <projeto> 0007 --numero-no-painel <numero>')
            _adotar(pasta, fila[0], no_painel)
        for p in fila[:]:
            if p.legivel and p.respondido and (not p.recibo or p.sumiu):
                continue
            fila.remove(p)
            diga(f'  {p}' if p.recibo else _duvida(p) if p.legivel else
                 f'  {p.pasta.name}: nao consigo ler esta pasta. Confira no painel do provedor e tire a pasta de {GERACAO}/ '
                 '(o envio continua contado em pagos/)')
        fim, prontos = time.monotonic() + ajuste('NEX_GERAR_LIMITE', 1200), []
        while fila:
            fila = [p for p in fila if not _avancar(p, prontos)]
            if fila and time.monotonic() > fim:
                diga('Ainda sem resultado: ' + ', '.join(p.numero for p in fila) + '. Rode  gerar buscar <projeto>  mais tarde.')
                break
            time.sleep(ajuste('NEX_GERAR_ESPERA', 10) if fila else 0)
        diga(f'Prontos: {", ".join(p.numero for p in prontos) or "nenhum"}. Esta busca nao gastou nada.')
    return [p.numero for p in prontos]


def _numeros(d):
    return {d.get('id'), d.get('request_id')} - {None}


def _adotar(pasta, p, no_painel):
    """o envio ficou sem resposta e a pessoa achou o numero no painel: guarda o que a consulta por ele devolve"""
    if not p.legivel or p.recibo or _numeros(p.resposta) or not re.fullmatch(r'[\w:-][\w.:-]{0,200}', no_painel):
        falhar(f'{p.numero} ja tem numero ou ja terminou, ou "{no_painel}" nao parece um numero de pedido')
    if any(no_painel in _numeros(x.resposta) for x in pedidos_de(pasta)):
        falhar(f'o numero {no_painel} ja e de outro pedido deste projeto')
    ad = ADAPTADORES[p.dados['provedor']]()
    url = ad.consulta(p.dados, urllib.parse.quote(no_painel, safe=''))
    if not url:
        falhar('imagem do OpenRouter nao tem consulta por numero. Se achar o arquivo, use  gerar receber')
    try:
        d = ad.json('GET', url)
    except ESTRANHO as e:
        falhar(f'nao achei {no_painel} no {ad.nome}: {_motivo(e)}')
    arquivos.acrescentar(p.pasta / 'resposta-do-painel.json', rede.sem_chave(_json(dict(d, id=no_painel, request_id=no_painel)).encode()))


def _avancar(p, prontos):
    """um passo de um pedido. True quando nao ha mais o que fazer agora."""
    custo = None
    try:
        r = _perguntar(p)
        if not p.resultado:                                  # um arquivo que ja esta aqui vale mais que o que o provedor diga agora
            if r['situacao'] == 'andando':
                p.erros = 0
                return False
            if r['situacao'] == 'falhou' and not p.recibo:
                p.fechar('falhou', r.get('custo'), motivo=r.get('motivo') or 'o provedor informou falha na geracao')
                diga(f'  {p.numero}: a geracao falhou: {p.recibo["motivo"]} ({usd(p.custo)} contados)')
                return True
            _baixar(p, r['saida'])
        custo = r.get('custo')
    except Erro as e:                                        # falta a chave: os outros pedidos podem nao precisar dela
        diga(f'  {p.numero}: {limpar(e)}')
        return True
    except ESTRANHO as e:
        p.erros += 1
        if p.erros < 3:
            return False
        if not p.resultado:
            diga(f'  {p.numero}: {_motivo(e)}\n    O pedido continua guardado: rode  gerar buscar  de novo. Se nao der mais:  gerar encerrar '
                 f'<projeto> {p.numero} "motivo"')
            return True
    f = p.resultado
    if not p.recibo:
        p.fechar('pronto', custo, arquivo=f.name, sha256=arquivos.soma(f), aviso=arquivos.diferencas(p.dados['pediu'], f))
    prontos.append(p)
    diga(f'  {p}' + (f'\n    aviso: {p.recibo["aviso"]}' if p.recibo['aviso'] else ''))
    if p.custo > Decimal(p.dados['preco_maximo']):
        diga(f'    ATENCAO: custou mais que o aprovado ({usd(Decimal(p.dados["preco_maximo"]))}). Confira a tabela do provedor antes do proximo.')
    return True


def _perguntar(p):
    """o que o provedor diz agora: o endereco do arquivo vence, entao pede sempre um novo. Sem resposta, vale o guardado."""
    ad = ADAPTADORES[p.dados['provedor']]()
    r = ad.ler(p.resposta, p.dados)
    if not r['consulta'] and not r.get('saida'):
        raise Incerto('a resposta guardada nao traz o numero do pedido nem o arquivo')
    if r['consulta'] and not (r.get('saida') or {}).get('b64'):
        try:
            return ad.consultar(r['consulta'], p.dados)
        except ESTRANHO:
            if not r.get('saida'):
                raise
    return r


def _baixar(p, saida):
    with arquivos.temporario(p.pasta / 'resultado') as tmp:
        ADAPTADORES[p.dados['provedor']]().baixar(saida, tmp)
        tipo, ext = arquivos.conferir(tmp)
        if tipo == p.dados['tipo']:
            arquivos.assumir(tmp, p.pasta / f'resultado{ext}')
            return
        guardado = p.pasta / f'com-defeito-{arquivos.soma(tmp)[:8]}{ext or ".bin"}'
        if not guardado.exists():
            arquivos.acrescentar(guardado, rede.sem_chave(tmp.read_bytes()))      # foi pago: nao se joga fora
    raise Incerto(f'o que chegou nao passou na conferencia ({p.dados["tipo"]} inteiro). Guardei em {guardado.name}: olhe; se servir, use assim')


def encerrar(pasta, numero, motivo):
    """a pessoa desiste de esperar. A pasta fica, o maximo continua contado, e `buscar <numero>` ainda pode trazer o arquivo."""
    if not motivo.strip():
        falhar('diga o motivo entre aspas')
    with um_por_vez(pasta):
        p = _achar(pasta, numero)
        if p.estado not in ('enviado', 'sem resposta'):
            falhar(f'{p.numero} nao esta em aberto ({p.estado})')
        arquivos.acrescentar(p.pasta / 'encerrado.json', _json({'motivo': limpar(motivo), 'quando': _agora()}))
    diga(f'{p.numero} encerrado; {usd(p.custo)} continuam contados. Se o arquivo aparecer: gerar buscar <projeto> {p.numero}')


# ------------------------------------------------------------------ comando
def main(argv=None):
    from . import manual, projeto                            # manual.py usa este modulo
    ap = argparse.ArgumentParser(prog='gerar', description='Imagem e video por IA. So "pagar" gasta.')
    sp = ap.add_subparsers(dest='acao', required=True)

    def acao(nome, faz, ajuda):
        p = sp.add_parser(nome, help=ajuda, description=ajuda)
        p.add_argument('projeto')
        p.set_defaults(faz=faz)
        return p
    p = acao('ver', lambda p, a: ver(p, a.itens, a.outra), 'mostra cada item, o preco maximo e o codigo de aprovacao; nao gasta')
    p.add_argument('itens', nargs='*')
    p.add_argument('--outra', action='store_true', help='outra tentativa de um pedido ja pago')
    p = acao('pagar', lambda p, a: pagar(p, a.codigos), 'GASTA: envia exatamente o que os codigos aprovaram')
    p.add_argument('codigos', nargs='+')
    p = acao('buscar', lambda p, a: buscar(p, a.numeros, a.numero_no_painel), 'consulta e baixa o que ja foi pago; nunca gasta')
    p.add_argument('numeros', nargs='*')
    p.add_argument('--numero-no-painel', help='numero do pedido achado no painel do provedor')
    p = acao('encerrar', lambda p, a: encerrar(p, a.numero, a.motivo), 'desiste de esperar um pedido; a pasta fica')
    p.add_argument('numero')
    p.add_argument('motivo')
    acao('manual', lambda p, a: manual.instrucoes(p), 'escreve GERAR.md, para gerar em qualquer site, sem chave')
    acao('receber', lambda p, a: manual.receber(p), 'confere o que voltou em entrada/ e guarda')
    a = ap.parse_args(argv)
    try:
        projeto.resolver(a)
        a.faz(a.projeto, a)
    except (Erro, OSError) as e:
        sair_com_erro(_motivo(e))
    except KeyboardInterrupt:
        sair_com_erro('parei. Se um pedido ja tinha saido, veja como ficou:  gerar buscar <projeto>')
    return 0

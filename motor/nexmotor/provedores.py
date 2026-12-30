"""Adaptadores OpenRouter, fal, Higgsfield e Google. Um contrato so:

corpo(item, anexos, valor)   o pedido como sai; `valor(anexo)` diz o que entra no lugar de cada arquivo
preco(item, corpo)           (maximo em US$, a conta) pela configuracao efetiva; None em duvida: a pessoa informa
enviar(item, corpo)          os bytes da resposta. E a UNICA funcao que gasta
ler(d, pedido)               uma resposta (do envio ou da consulta) -> {situacao, consulta, saida, custo, motivo}
consultar(url, pedido)       pergunta de novo, sem gastar, e devolve o mesmo que `ler`
baixar(saida, destino)       grava o resultado"""
import base64
import json
import os
import re
import urllib.parse
from decimal import Decimal
from pathlib import Path

from . import rede
from .rede import Incerto, Recusado
from .util import falhar

IMAGEM = ('png', 'jpeg', 'webp')         # os formatos de imagem que sabemos receber
FAIXA = r'\d+(\.\d+)?k|512|768'          # resolucoes de imagem no catalogo do OpenRouter


class NaoAceita(Recusado):
    """o modelo nao faz isto: nem com preco informado se envia"""


def ajuste(nome, padrao):
    return float(os.environ.get(nome) or padrao)


def dolar(v):
    return f'US$ {Decimal(v).normalize():f}'


def _objeto(bruto):
    try:
        d = json.loads(bruto)
    except ValueError:
        d = None
    if not isinstance(d, dict):
        raise Incerto('a resposta veio num formato inesperado')
    return d


def _sem_nulos(corpo):
    return {k: v for k, v in corpo.items() if v is not None}


class Adaptador:
    nome = base = ''
    dominios = ()                        # onde fica a pagina oficial de precos (fonte_preco)
    origem = 'estimativa do provedor'    # de onde vem o preco
    parametros = {'video': {}, 'imagem': {}}      # extras permitidos: nome -> tipo, ou lista dos valores
    anexos = ('imagem',)                 # tipos de midia que sabemos mandar

    def __init__(self):
        v = os.environ.get(f'NEX_GERAR_BASE_{self.nome.upper()}')
        if v:
            if not (rede.PERMITIR_LOCAL and urllib.parse.urlsplit(v).hostname in rede.LOCAIS):
                falhar('o endereco alternativo de API so existe nos testes automaticos (servidor local). Apague a variavel '
                       f'NEX_GERAR_BASE_{self.nome.upper()}.')
            self.base = v.rstrip('/')

    # ----- o que muda em cada um
    def chave(self):
        raise NotImplementedError

    def rota(self, item):
        return item['modelo']

    def consulta(self, pedido, numero):
        """endereco de consulta a partir do numero do pedido; None se o provedor nao tem"""
        raise NotImplementedError

    # ----- igual em todos
    def json(self, metodo, url, corpo=None):
        return _objeto(self._pedir(metodo, url, corpo))

    def _pedir(self, metodo, url, corpo=None, padrao=120, com_chave=True, destino=None):
        """a chave so vai no cabecalho, e so para o proprio provedor"""
        h = self.chave() if com_chave and rede.origem(url) == rede.origem(self.base) else {}
        if corpo is not None:
            h['Content-Type'] = 'application/json'
            corpo = json.dumps(corpo).encode()
        return rede.pedir(metodo, url, h, corpo, ajuste('NEX_GERAR_HTTP_TIMEOUT', padrao), destino)

    def enviar(self, item, corpo):
        return self._pedir('POST', f'{self.base}/{self.rota(item)}', corpo, padrao=600)

    def consultar(self, url, pedido):
        return self.ler(self.json('GET', url), pedido)

    def _consulta(self, pedido, url, numero):
        """o endereco que o provedor deu, se e do dominio dele; senao, o montado pelo numero"""
        if url and rede.origem(url) == rede.origem(self.base):
            return url
        return self.consulta(pedido, urllib.parse.quote(str(numero), safe='')) if numero else None

    def anexo(self, a):
        return f'data:{a["mime"]};base64,{base64.b64encode(a["dados"]).decode()}'

    def baixar(self, saida, destino):
        if saida.get('b64') is not None:
            if len(saida['b64']) * 3 // 4 > rede.LIMITE_BYTES:
                raise Incerto('arquivo grande demais')
            Path(destino).write_bytes(base64.b64decode(saida['b64']))
        else:
            with open(destino, 'wb') as f:
                self._pedir('GET', saida['url'], destino=f)


class OpenRouter(Adaptador):
    nome, base = 'openrouter', 'https://openrouter.ai/api/v1'
    dominios = ('openrouter.ai',)
    origem = 'tabela do provedor'
    parametros = {'video': {'seed': int}, 'imagem': {'seed': int, 'quality': ('low', 'medium', 'high'), 'output_format': IMAGEM,
                                                     'background': ('auto', 'opaque', 'transparent')}}

    def chave(self):
        return {'Authorization': f'Bearer {rede.chave("openrouter")[0]}'}

    def rota(self, item):
        return 'videos' if item['tipo'] == 'video' else 'images'

    def consulta(self, pedido, numero):
        return f'{self.base}/videos/{numero}' if pedido['tipo'] == 'video' else None

    def corpo(self, item, anexos, valor):
        def img(a):
            return {'type': 'image_url', 'image_url': {'url': valor(a)}}
        video = item['tipo'] == 'video'
        quadros = [dict(img(a), frame_type='first_frame' if a['papel'] == 'inicial' else 'last_frame')
                   for a in anexos if video and a['papel'] != 'referencia']
        refs = [img(a) for a in anexos if not video or a['papel'] == 'referencia']
        return _sem_nulos({'model': item['modelo'], 'prompt': item['prompt'], 'aspect_ratio': item['proporcao'],
                           'resolution': item.get('resolucao'), 'duration': item.get('duracao'), 'generate_audio': item.get('som'),
                           'frame_images': quadros or None, 'input_references': refs or None, **item['parametros']})

    def preco(self, item, corpo):
        """o maior preco do catalogo que a configuracao efetiva (com os padroes do modelo) nao desmente"""
        n = len(corpo.get('frame_images', [])) + len(corpo.get('input_references', []))
        return self._preco_video(corpo, n) if item['tipo'] == 'video' else self._preco_imagem(corpo, n)

    def _catalogo(self, caminho):
        return _objeto(self._pedir('GET', f'{self.base}/{caminho}', com_chave=False))

    def _preco_video(self, corpo, n):
        modelo = next((m for m in self._catalogo('videos/models').get('data', []) if m.get('id') == corpo['model']), None)
        if not modelo:
            raise Recusado(f'o modelo {corpo["model"]} nao esta na lista de video do OpenRouter')
        for campo, lista in (('duration', 'supported_durations'), ('resolution', 'supported_resolutions'),
                             ('aspect_ratio', 'supported_aspect_ratios')):
            if modelo.get(lista) and campo in corpo and corpo[campo] not in modelo[lista]:
                aceita = ', '.join(str(v) for v in modelo[lista] if re.fullmatch(r'[\w:.]{1,12}', str(v)))
                raise NaoAceita(f'{corpo["model"]} nao aceita {campo} = {corpo[campo]}. Aceita: {aceita}')
        tamanho = str(corpo.get('resolution') or modelo.get('default_resolution') or '').lower()
        som = corpo.get('generate_audio', modelo.get('generate_audio'))          # None: o modelo nao diz
        por_segundo, por_anexo, minimo = [], Decimal(0), Decimal(0)
        for nome, v in (modelo.get('pricing_skus') or {}).items():
            v = Decimal(str(v)) / (100 if 'cents' in nome else 1)
            m = re.fullmatch(r'(?:duration_seconds|cents_per_(?:video_)?second(?:_output)?)(_with_audio|_without_audio)?(?:_(\d+[pk]))?',
                             nome.lower())
            if m:
                outro_som = m[1] and som is not None and (m[1] == '_with_audio') != som
                if not outro_som and not (m[2] and tamanho and m[2] != tamanho):
                    por_segundo.append(v)
            elif re.fullmatch(r'(cents_per_)?image_input', nome):
                por_anexo = v
            elif re.fullmatch(r'minimum_(cents_)?per_generation', nome):
                minimo = v
            else:
                return None                                  # componente que nao conhecemos
        if not por_segundo:
            return None
        conta = f'{dolar(max(por_segundo))}/s x {corpo["duration"]} s em {tamanho or "qualquer resolucao"}'
        conta += f' + {n} anexo x {dolar(por_anexo)}' if n and por_anexo else ''
        total = max(por_segundo) * corpo['duration'] + por_anexo * n
        return (total, conta) if total >= minimo else (minimo, f'{conta}; minimo por geracao de {dolar(minimo)}')

    def _preco_imagem(self, corpo, n):
        d = self._catalogo(f'images/models/{urllib.parse.quote(corpo["model"])}/endpoints')
        tamanho = str(corpo.get('resolution') or '').lower()
        saida, entrada = [], [Decimal(0)]
        for p in (p for e in d.get('endpoints', []) for p in e.get('pricing', [])):
            if p.get('unit') != 'image' or p.get('billable') not in ('output_image', 'input_image', 'input_reference'):
                return None                                  # por token, megapixel ou algo novo: nao da para prever
            faixas = [x for x in re.split(r'[^a-z0-9.]+', str(p.get('variant') or '').lower()) if re.fullmatch(FAIXA, x)]
            if faixas and re.fullmatch(FAIXA, tamanho) and tamanho not in faixas:
                continue                                     # preco de outra resolucao
            (saida if p['billable'] == 'output_image' else entrada).append(Decimal(str(p['cost_usd'])))
        if not saida:
            return None
        conta = f'{dolar(max(saida))} por imagem' + (f' + {n} anexo x {dolar(max(entrada))}' if n and max(entrada) else '')
        return max(saida) + max(entrada) * n, conta

    def ler(self, d, pedido):
        uso = d.get('usage') or {}
        custo = None if uso.get('is_byok') else uso.get('cost')      # chave propria do fornecedor: ele cobra por fora
        if pedido['tipo'] == 'imagem':                               # volta na propria resposta; nao ha consulta
            img = (d.get('data') or [{}])[0]
            saida = {'b64': img['b64_json']} if img.get('b64_json') else {'url': img['url']} if img.get('url') else None
            return {'situacao': 'pronto', 'consulta': None, 'saida': saida, 'custo': custo}
        consulta = self._consulta(pedido, d.get('polling_url'), d.get('id'))
        if d.get('status') == 'completed':
            url = (d.get('unsigned_urls') or d.get('urls') or [None])[0]
            return {'situacao': 'pronto', 'consulta': consulta, 'saida': url and {'url': url}, 'custo': custo}
        falhou = d.get('status') in ('failed', 'cancelled', 'expired')
        return {'situacao': 'falhou' if falhou else 'andando', 'consulta': consulta, 'custo': custo}


class _PorUrl(Adaptador):
    """fal e Higgsfield: cada modelo tem os seus nomes de campo, e o anexo pode dizer o dele em "campo" """
    anexos = ('imagem', 'video', 'audio')
    _comuns = {'seed': int, 'negative_prompt': str, 'cfg_scale': float, 'guidance_scale': float, 'enhance_prompt': bool}
    parametros = {'video': _comuns, 'imagem': dict(_comuns, output_format=IMAGEM)}

    def corpo(self, item, anexos, valor):
        d = item.get('duracao')
        inicial = any(a['papel'] == 'inicial' for a in anexos)
        campos = {'prompt': item['prompt'], 'resolution': item.get('resolucao'), 'generate_audio': item.get('som'),
                  'duration': str(d) if d and item.get('duracao_texto') else d,
                  'aspect_ratio': None if inicial and self.nome == 'higgsfield' else item['proporcao'], **item['parametros']}
        for a in anexos:
            campo = a.get('campo') or {'inicial': 'image_url', 'final': 'end_image_url', 'referencia': 'image_urls'}[a['papel']]
            if campo.endswith('s'):
                campos.setdefault(campo, []).append(valor(a))
            elif campo in campos:
                falhar(f'dois anexos vao para "{campo}", que aceita um so')
            else:
                campos[campo] = valor(a)
        return _sem_nulos(campos)


def _arquivo(d):
    """o endereco do resultado, onde quer que o modelo o ponha"""
    for k in ('video', 'image', 'videos', 'images'):
        x = d.get(k)
        x = x[0] if isinstance(x, list) and x else x
        if isinstance(x, dict) and x.get('url'):
            return {'url': x['url']}
    raise Incerto('o pedido terminou, mas a resposta nao traz o arquivo')


class Fal(_PorUrl):
    nome, base = 'fal', 'https://queue.fal.run'
    dominios = ('fal.ai',)
    estimativa = 'https://api.fal.ai/v1/models/pricing/estimate'

    def chave(self):
        return {'Authorization': f'Key {rede.chave("fal")[0]}'}

    def consulta(self, pedido, numero):
        return f'{self.base}/{"/".join(pedido["modelo"].split("/")[:2])}/requests/{numero}/status'

    def preco(self, item, corpo):
        """a estimativa e outro dominio do proprio fal; vale o preco de tabela, sem contar com desconto"""
        url = self.estimativa if self.base == Fal.base else f'{self.base}/_estimativa'
        h = dict(self.chave(), **{'Content-Type': 'application/json'})
        dados = json.dumps({'items': [{'endpoint_id': item['modelo'], 'input': corpo}]}).encode()
        d = _objeto(rede.pedir('POST', url, h, dados, ajuste('NEX_GERAR_HTTP_TIMEOUT', 120)))
        valores = [Decimal(str(d[k])) for k in ('cost_total', 'cost_subtotal') if d.get(k) is not None]
        if not valores or d.get('status') == 'partial' or any(i.get('error') for i in d.get('items', [])):
            return None
        return max(valores), 'para este pedido'

    def ler(self, d, pedido):
        r = {'situacao': 'andando', 'consulta': self._consulta(pedido, d.get('status_url'), d.get('request_id'))}
        if d.get('status') == 'COMPLETED':
            r['situacao'] = 'falhou' if d.get('error') else 'pronto'
        return r

    def consultar(self, url, pedido):
        r = super().consultar(url, pedido)
        if r['situacao'] == 'pronto':                        # o resultado fica em outro endereco: .../requests/<numero>
            r['saida'] = _arquivo(self.json('GET', url.rsplit('/status', 1)[0]))
        return r


class Higgsfield(_PorUrl):
    nome, base = 'higgsfield', 'https://api.higgsfield.ai'
    dominios = ('higgsfield.ai',)

    def chave(self):
        i, s = rede.chave('higgsfield')
        return {'Authorization': f'Key {i}:{s}'}

    def consulta(self, pedido, numero):
        return f'{self.base}/requests/{numero}/status'

    def anexo(self, a):
        """sobe o arquivo (nao e cobrado) e usa o endereco publico; a chave nao vai para o armazenamento"""
        d = self.json('POST', f'{self.base}/files/generate-upload-url', {'content_type': a['mime']})
        rede.pedir('PUT', d['upload_url'], d.get('upload_headers') or {'Content-Type': a['mime']}, a['dados'],
                   ajuste('NEX_GERAR_HTTP_TIMEOUT', 120))
        return d['public_url']

    def preco(self, item, corpo):
        v = self.json('POST', f'{self.base}/estimate/{item["modelo"]}', corpo).get('usd')
        return None if v is None else (Decimal(str(v)), 'para este pedido')

    def ler(self, d, pedido):
        r = {'situacao': 'andando', 'consulta': self._consulta(pedido, d.get('status_url'), d.get('request_id'))}
        if d.get('status') == 'completed':
            r.update(situacao='pronto', saida=_arquivo(d))
        elif d.get('status') in ('failed', 'nsfw', 'canceled'):      # a documentacao diz que estes nao sao cobrados
            r.update(situacao='falhou', custo=0, motivo='barrado pela moderacao' if d['status'] == 'nsfw' else None)
        return r


class Google(Adaptador):
    nome, base = 'google', 'https://generativelanguage.googleapis.com/v1beta'
    dominios = ('ai.google.dev', 'cloud.google.com')

    def chave(self):
        return {'x-goog-api-key': rede.chave('google')[0]}

    def rota(self, item):
        return 'interactions'

    def consulta(self, pedido, numero):
        return f'{self.base}/interactions/{numero}'

    def anexo(self, a):
        return base64.b64encode(a['dados']).decode()

    def corpo(self, item, anexos, valor):
        """nao ha campo para som nem para o papel do anexo: o prompt descreve, e a ordem e primeiro quadro, referencias, ultimo"""
        if item.get('som') is not None:
            falhar('no Google o som se pede no texto do prompt; tire o campo "som"')
        anexos = sorted(anexos, key=lambda a: ('inicial', 'referencia', 'final').index(a['papel']))
        video = item['tipo'] == 'video'
        formato = {'type': 'video' if video else 'image', 'aspect_ratio': item['proporcao'],
                   'resolution' if video else 'image_size': item.get('resolucao'),
                   'duration': f'{item["duracao"]}s' if video else None}
        entrada = [{'type': 'image', 'mime_type': a['mime'], 'data': valor(a)} for a in anexos]
        return {'model': item['modelo'], 'input': [*entrada, {'type': 'text', 'text': item['prompt']}],
                'response_format': _sem_nulos(formato)}

    def preco(self, item, corpo):
        return None                                          # cobra por token e nao tem estimativa: a pessoa informa

    def ler(self, d, pedido):
        r = {'situacao': 'andando', 'consulta': self._consulta(pedido, None, d.get('id'))}
        if d.get('status') == 'completed':
            tipo = 'video' if pedido['tipo'] == 'video' else 'image'
            c = next((c for p in d.get('steps', []) if p.get('type') == 'model_output' for c in p.get('content') or []
                      if c.get('type') == tipo and (c.get('data') or c.get('uri'))), None)
            if not c:
                return dict(r, situacao='falhou', motivo='a resposta veio sem arquivo (pode ter sido barrado pela moderacao)')
            r.update(situacao='pronto', saida={'b64': c['data']} if c.get('data') else {'url': c['uri']})
        elif d.get('status') in ('failed', 'cancelled', 'incomplete', 'budget_exceeded'):
            r['situacao'] = 'falhou'
        return r


ADAPTADORES = {a.nome: a for a in (OpenRouter, Fal, Higgsfield, Google)}

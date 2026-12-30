"""Toda conversa com a internet passa por aqui, por dois caminhos:

  baixar   material publico (logo, foto, textura): so os dominios do fornecedor, conferidos a cada redirecionamento,
           com limite de tamanho e de tempo. Credencial so para o dominio oficial.
  pedir    API que pode cobrar: chave so no cabecalho e so para o dominio do provedor, conexao no IP conferido, limite em toda
           resposta, e nada do que o servidor escreve num erro chega a tela.

Nos dois: so HTTPS e so endereco publico, nunca a rede local."""
import base64
import functools
import http.client
import io
import ipaddress
import json
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

from .util import Erro, falhar

AGENTE = 'Mozilla/5.0 (compatible; media-fetch/1.0)'      # em todo pedido: nada que diga quem e a pessoa ou qual e o programa
PERMITIR_LOCAL = False                  # SO os testes ligam: aceita o servidor falso em 127.0.0.1
LOCAIS = ('127.0.0.1', 'localhost')
LIMITE_BYTES = 800 * 1024 * 1024        # arquivo baixado ou decodificado
LIMITE_JSON = 200 * 1024 * 1024         # resposta de API (ha as que trazem o arquivo em base64)

CHAVES = {'openrouter': [('OPENROUTER_API_KEY',)], 'fal': [('FAL_KEY',)],
          'higgsfield': [('HF_API_KEY_ID',), ('HF_API_KEY_SECRET',)], 'google': [('GEMINI_API_KEY', 'GOOGLE_API_KEY')]}

# respostas em que o provedor garante que NAO aceitou o pedido; qualquer outro erro e duvida
RECUSAS = {400: 'pedido recusado: confira o modelo e os parametros', 401: 'chave errada ou vencida', 402: 'sem saldo na conta',
           403: 'sem permissao, ou o limite de gasto da chave acabou', 404: 'modelo ou endereco nao encontrado',
           413: 'anexo grande demais', 415: 'formato de anexo nao aceito', 422: 'parametro nao aceito pelo modelo',
           429: 'limite de uso atingido: espere um pouco'}


class Recusado(Exception):
    """o servidor respondeu que NAO aceitou, ou nada chegou a sair: nao ha cobranca. Texto sempre nosso."""


class Incerto(Exception):
    """nao sabemos se o servidor aceitou. Texto sempre nosso."""


# ------------------------------------------------------------------ chave dos provedores de imagem e video
def chave(provedor):
    out = []
    for alternativas in CHAVES[provedor]:
        v = next((os.environ[n].strip() for n in alternativas if os.environ.get(n, '').strip()), None)
        if not v:
            n = alternativas[0]
            falhar(f'falta a variavel de ambiente {" ou ".join(alternativas)}. Defina no SEU terminal, sem escrever o valor no '
                   f'comando (ele ficaria no historico):\n'
                   f'  Mac/Linux:  read -rs {n} && export {n}      (cole a chave e aperte Enter; nada aparece)\n'
                   f"  PowerShell: $env:{n} = [Net.NetworkCredential]::new('', (Read-Host -AsSecureString)).Password\n"
                   f'Ela so vale nesse terminal: abra o Claude Code por ele, ou rode voce mesmo este comando nele. Nao cole a chave na '
                   f'conversa nem em arquivo do projeto.\n'
                   f'Sem chave: use o comando  gerar manual <projeto>')
        out.append(v)
    return out


def _valores():
    todos = {os.environ.get(n, '').strip() for grupo in CHAVES.values() for alt in grupo for n in alt}
    return sorted((v for v in todos if len(v) >= 6), key=len, reverse=True)


def limpar(texto):
    """uma mensagem para a tela, com *** no lugar de qualquer chave"""
    texto = str(texto)
    for v in _valores():
        for forma in (v, urllib.parse.quote(v, safe=''), base64.b64encode(v.encode()).decode()):
            texto = texto.replace(forma, '***')
    return texto


def _leituras(texto):
    """o texto e o que ele diz em base64 e em hexadecimal"""
    yield texto.encode('utf-8', 'replace')
    for t in re.findall(r'[\w+/-]{8,}', texto, re.A):
        for i in range(4):                                   # a chave pode comecar em qualquer posicao do trecho
            s = t[i:].replace('+', '-').replace('/', '_')
            s = s[:-1] if len(s) % 4 == 1 else s
            yield base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
    for t in re.findall(r'[0-9a-fA-F]{12,}', texto):
        for i in range(2):
            yield bytes.fromhex(t[i:len(t) - (len(t) - i) % 2])


def tem_chave(texto):
    """alguma chave aparece no texto, literal ou codificada (URL, base64, hexadecimal)?"""
    valores = [v.encode() for v in _valores()]
    for _ in range(6):                                       # %2525...: decodifica ate parar de mudar
        if any(v in lido for lido in _leituras(texto) for v in valores):
            return True
        texto, antes = urllib.parse.unquote(texto), texto
        if texto == antes:
            return False
    return True                                              # camadas demais: nao da para garantir


def sem_chave(bruto):
    """a resposta como pode ir para o disco: igual, mas com *** no lugar de cada texto que traga a chave"""
    def varrer(x):
        if isinstance(x, dict):
            return {varrer(k): varrer(v) for k, v in x.items()}
        if isinstance(x, list):
            return [varrer(v) for v in x]
        return '***' if isinstance(x, str) and tem_chave(x) else x
    try:
        dados = json.loads(bruto)
        limpo = varrer(dados)
        return bruto if limpo == dados else json.dumps(limpo).encode()
    except (ValueError, RecursionError):
        return b'***' if tem_chave(bruto.decode('utf-8', 'replace')) else bruto


def origem(url):
    p = urllib.parse.urlsplit(url)
    return p.scheme, p.netloc


# ------------------------------------------------------------------ so endereco publico
def _ip_publico(ip):
    """global de verdade: fora mapeado, tunelado, site-local, reservado e multicast"""
    a = ipaddress.ip_address(ip.split('%')[0])
    if a.version == 6 and (a.ipv4_mapped or a.sixtofour or a.teredo or a in ipaddress.ip_network('fec0::/10')):
        return False
    return a.is_global and not (a.is_multicast or a.is_reserved)


def _resolver(host, porta):
    """enderecos do host; recusa se QUALQUER um nao for publico"""
    try:
        achados = socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise Recusado('sem conexao (nao achei o endereco do servidor); nada saiu daqui') from None
    if not (PERMITIR_LOCAL and host in LOCAIS) and not (achados and all(_ip_publico(x[4][0]) for x in achados)):
        raise Recusado('o endereco nao e publico; nao acessei')
    return achados


def checar_url(url):
    try:
        p = urllib.parse.urlsplit(url)
        porta = p.port
    except ValueError:
        raise Recusado('o endereco nao e um https publico; nao acessei') from None
    if tem_chave(url):
        raise Recusado('o endereco veio com uma chave dentro; nao acessei')
    local = PERMITIR_LOCAL and p.hostname in LOCAIS and p.scheme == 'http'
    if not p.hostname or p.username or not (p.scheme == 'https' or local):
        raise Recusado('o endereco nao e um https publico; nao acessei')
    _resolver(p.hostname, porta or (443 if p.scheme == 'https' else 80))


def _conectar(endereco, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None):
    """conecta no IP que acabou de ser conferido (o DNS nao pode trocar entre a conferencia e a conexao)"""
    for *_x, destino in _resolver(*endereco):
        try:
            return socket.create_connection(destino[:2], timeout, source_address)
        except OSError:
            pass
    raise Recusado('sem conexao com o servidor; nada saiu daqui')


def _conexao(classe):
    class Conferida(classe):
        def connect(self):
            self._create_connection = _conectar
            super().connect()
    return Conferida


class _HTTP(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_conexao(http.client.HTTPConnection), req)


class _HTTPS(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_conexao(http.client.HTTPSConnection), req, context=self._context)


class _Redirecionar(urllib.request.HTTPRedirectHandler):
    def http_error_302(self, req, fp, code, msg, headers):
        fp.read(65536)                           # o urllib leria o corpo inteiro, sem limite
        fp.close()
        if req.get_method() != 'GET':
            raise Incerto('o servidor desviou um envio para outro endereco; nao segui')
        destino = headers.get('location') or headers.get('uri')
        if destino:                              # confere antes do urllib, que aceita ftp
            checar_url(urllib.parse.urljoin(req.full_url, destino))
        return super().http_error_302(req, io.BytesIO(), code, msg, headers)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        checar_url(newurl)
        novo = super().redirect_request(req, fp, code, msg, headers, newurl)
        if novo is not None and origem(newurl) != origem(req.full_url):      # a chave nao segue para outro dominio
            for h in [h for h in novo.headers if h.lower() in ('authorization', 'x-goog-api-key')]:
                del novo.headers[h]
        return novo


@functools.lru_cache(None)
def _abridor():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _HTTP, _HTTPS, _Redirecionar)      # sem proxy


def _ler(r, limite, destino):
    """le em blocos ate o limite; confere o Content-Length antes e depois"""
    try:
        esperado = int(r.headers.get('Content-Length') or 0)
    except ValueError:
        esperado = 0
    pedacos, total = [], 0
    while esperado <= limite and total <= limite:
        bloco = r.read(1 << 20)
        if not bloco:
            if esperado and total != esperado:
                raise Incerto(f'resposta incompleta ({total} de {esperado} bytes)')
            return b''.join(pedacos)
        total += len(bloco)
        (destino.write if destino else pedacos.append)(bloco)
    raise Incerto('resposta grande demais')


def pedir(metodo, url, cabecalhos=None, corpo=None, timeout=120, destino=None):
    """bytes da resposta (ou grava em `destino`, um arquivo aberto). Erros viram Recusado/Incerto com texto nosso."""
    try:
        checar_url(url)
        req = urllib.request.Request(url, data=corpo, headers=cabecalhos or {}, method=metodo)
        req.add_header('User-Agent', AGENTE)
        with _abridor().open(req, timeout=timeout) as r:
            return _ler(r, LIMITE_BYTES if destino else LIMITE_JSON, destino)
    except (Incerto, Recusado):
        raise
    except urllib.error.HTTPError as e:
        e.close()
        if e.code in RECUSAS:
            raise Recusado(f'erro {e.code}: {RECUSAS[e.code]}') from None
        raise Incerto(f'erro {e.code}: o servidor respondeu com erro') from None
    except Exception as e:                  # rede, timeout, conexao cortada
        raise Incerto(f'sem resposta ({type(e).__name__})') from None


# ------------------------------------------------------------------ material publico
DOMINIOS = {
    'svgl': ('api.svgl.app', 'svgl.app'),
    'simpleicons': ('cdn.simpleicons.org',),
    'iconify': ('api.iconify.design',),
    'commons': ('commons.wikimedia.org', 'upload.wikimedia.org', 'thumb.wikimedia.org'),
    'openverse': ('api.openverse.org', 'cdn.freesound.org', 'upload.wikimedia.org', 'thumb.wikimedia.org'),
    'pexels': ('api.pexels.com', 'images.pexels.com', 'videos.pexels.com'),
    'pixabay': ('pixabay.com', 'cdn.pixabay.com'),
    'polyhaven': ('api.polyhaven.com', 'dl.polyhaven.org'),
    'ambientcg': ('ambientcg.com', 'acg-download.struffelproductions.com'),
}
SALTOS = 4
PRAZO = 120          # tempo total de um download, em segundos


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _abrir(url, cabecalhos, prazo):
    """uma requisicao, sem seguir redirecionamento: (status, cabecalhos, arquivo)"""
    abridor = urllib.request.build_opener(_SemRedirecionar)
    try:
        r = abridor.open(urllib.request.Request(url, headers=cabecalhos), timeout=prazo)
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e
    return r.status, r.headers, r


def _ips(host):
    return [i[4][0] for i in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)]


def conferir_url(url, fornecedor):
    """devolve o host, ou recusa o endereco"""
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or '').lower()
    try:
        porta = p.port
    except ValueError:
        porta = -1
    if p.scheme != 'https' or p.username or p.password or porta not in (None, 443):
        raise Erro(f'endereco recusado (so HTTPS comum): {url[:80]}')
    if host not in DOMINIOS.get(fornecedor, ()):
        raise Erro(f'endereco recusado: {host or "sem host"} nao e um dominio de {fornecedor}')
    try:
        ips = _ips(host)
    except OSError:
        raise Erro(f'falha de rede em {host}: o nome nao resolveu')
    if not ips or not all(_ip_publico(i) for i in ips):
        raise Erro(f'endereco recusado: {host} aponta para a rede local')
    return host


def baixar(url, fornecedor, limite_mb, credenciais=None, prazo=PRAZO):
    """bytes do endereco. credenciais = {host oficial: {cabecalho: valor}}: so vao para o proprio host."""
    fim = time.monotonic() + prazo
    limite = int(limite_mb * 1024 * 1024)
    for _ in range(SALTOS + 1):
        host = conferir_url(url, fornecedor)
        cab = {'User-Agent': AGENTE, **((credenciais or {}).get(host) or {})}
        resta = fim - time.monotonic()
        if resta <= 0:
            raise Erro(f'{host}: passou do tempo limite do download')
        try:
            status, resp, arq = _abrir(url, cab, min(40, resta))
            with arq:
                if status in (301, 302, 303, 307, 308):
                    destino = resp.get('Location')
                    if not destino:
                        raise Erro(f'{host}: redirecionamento sem destino')
                    url = urllib.parse.urljoin(url, destino)
                    continue
                if status != 200:
                    e = Erro(f'falha de rede em {host}: {status}' + (' (limite de pedidos)' if status == 429 else ''))
                    e.cheio, e.espera = status == 429, resp.get('Retry-After')
                    raise e
                partes, total = [], 0
                while True:
                    b = arq.read(1 << 16)
                    if not b:
                        break
                    total += len(b)
                    if total > limite:
                        raise Erro(f'arquivo maior que {limite_mb} MB')
                    if time.monotonic() > fim:
                        raise Erro(f'{host}: passou do tempo limite do download')
                    partes.append(b)
                esperado = resp.get('Content-Length')
        except Erro:
            raise
        except Exception as e:
            raise Erro(f'falha de rede em {host}: {type(e).__name__}')
        if esperado and total < int(esperado):
            raise Erro('download incompleto')
        return b''.join(partes)
    raise Erro('redirecionamentos demais')

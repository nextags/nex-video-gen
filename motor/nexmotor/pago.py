"""Isto ja foi pago? A regra e uma so, para voz, imagem e video, e esta aqui.

Cada pedido tem uma assinatura: o provedor, o modelo, o texto, a voz e os anexos (pelo conteudo), como vao para o provedor.
Cada envio vira um arquivo em pagos/ ANTES de sair, e o desfecho e outro arquivo ao lado. Nada aqui e reescrito nem apagado:

  pagos/<assinatura>-0001.envio.json        saiu: conta como pago ate prova em contrario
  pagos/<assinatura>-0001.nao-cobrado.json  o provedor garante que nao cobrou
  pagos/<assinatura>-0001.resposta.json     o que voltou (so a voz; imagem e video ficam em geracao/)

O que se sabe esta no NOME dos arquivos: um conteudo estragado, ou uma pasta de resultado apagada, nao zera a conta."""
import datetime
import hashlib
import json
import os
import time
from pathlib import Path

from . import arquivos
from .util import diga

PASTA = 'pagos'


def assinar(*dados):
    return hashlib.sha256(json.dumps(dados, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _arquivo(projeto, assinatura, n, que):
    return Path(projeto) / PASTA / f'{assinatura[:32]}-{n:04d}.{que}.json'


def _lido(f):
    try:
        d = json.loads(f.read_bytes())
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def envios(projeto, assinatura):
    """{tentativa: 'envio', 'nao-cobrado' ou 'resposta'} de tudo que ja saiu com essa assinatura. 'envio' e sem desfecho"""
    vistos = {}
    for f in Path(projeto).glob('geracao/[0-9]*/pedido.json'):            # um pedido conta tambem sem o registro dele
        d = _lido(f)
        if d.get('assinatura') == assinatura:
            vistos[d.get('tentativa', 1)] = 'envio'
    for f in sorted((Path(projeto) / PASTA).glob(f'{assinatura[:32]}-*.json')):      # envio < nao-cobrado < resposta
        n, que = f.name.split('-', 1)[1].split('.')[:2]
        vistos[int(n)] = que
    return vistos


def cobrados(ja):
    """as tentativas que podem ter sido cobradas, da mais antiga a mais nova"""
    return sorted(n for n, que in ja.items() if que != 'nao-cobrado')


def registrar(projeto, assinatura, n, dados):
    """antes do envio. Se nao couber no disco, da erro aqui e nada sai"""
    arquivos.pasta_de(projeto, PASTA)
    dados = dict(dados, quando=datetime.datetime.now().isoformat(timespec='seconds'))
    arquivos.acrescentar(_arquivo(projeto, assinatura, n, 'envio'), json.dumps(dados, ensure_ascii=False) + '\n')


def desfecho(projeto, assinatura, n, que, dados):
    f = _arquivo(projeto, assinatura, n, que)
    if not f.exists():
        arquivos.pasta_de(projeto, PASTA)
        guardar(f, json.dumps(dados, ensure_ascii=False) + '\n')


def ler(projeto, assinatura, n, que):
    """{} se falta ou nao abre"""
    return _lido(_arquivo(projeto, assinatura, n, que))


def guardar(destino, dados):
    """o que foi pago nao se perde por falta de espaco: fica na memoria ate caber. Nada e enviado de novo."""
    while True:
        try:
            return arquivos.acrescentar(destino, dados)
        except OSError as e:
            diga(f'  ATENCAO: erro no disco ({e.strerror}), e a resposta ja paga so esta na memoria. Libere espaco e NAO feche este '
                 'comando: tento de novo sozinho, sem reenviar.')
            time.sleep(float(os.environ.get('NEX_GERAR_ESPERA') or 10))

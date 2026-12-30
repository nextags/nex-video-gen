"""Servidor falso dos quatro provedores, em 127.0.0.1. Nenhuma chamada nem chave de verdade."""
import base64
import json
import struct
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def png(cor=0, w=9, h=16):
    def bloco(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    linhas = b''.join(b'\x00' + bytes([cor, 90, 200]) * w for _ in range(h))
    return (b'\x89PNG\r\n\x1a\n' + bloco(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
            bloco(b'IDAT', zlib.compress(linhas)) + bloco(b'IEND', b''))


class Falso:
    """`modo`: ok, andando, falha, recusa ou cai (aceita, cobra e nao responde). `posts` e o que foi cobrado. `troca`
    muda a resposta de um endereco: caminho -> (codigo, dados[, cabecalhos])."""

    def __init__(self, video=b''):
        self.video, self.modo, self.posts, self.pedidos, self.troca = video, 'ok', [], [], {}
        self.uso, self.uso_imagem = {'cost': 0.31}, {'cost': 0.04}
        self.estimativa = 0.5
        self.modelo = {'id': 'x/video', 'supported_durations': [4, 8], 'supported_resolutions': ['720p', '4K'], 'default_resolution': '720p',
                       'pricing_skus': {'duration_seconds_with_audio': '0.10', 'duration_seconds_without_audio': '0.05'}}
        self.precos_imagem = [{'billable': 'output_image', 'unit': 'image', 'cost_usd': 0.05}]


class _Servidor(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responde(self, cod, dados, cabecalhos=()):
        corpo = dados if isinstance(dados, bytes) else json.dumps(dados).encode()
        self.send_response(cod)
        for k, v in dict({'Content-Length': str(len(corpo))}, **dict(cabecalhos)).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def tratar(self):
        f, base, p, metodo = self.server.falso, self.server.base, self.path, self.command
        corpo = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        f.pedidos.append((metodo, p, dict(self.headers), corpo))
        if p in f.troca:
            return self.responde(*f.troca[p])
        if metodo == 'PUT':
            return self.responde(200, {})
        corpo = json.loads(corpo or b'{}')
        livre = {'/videos/models': {'data': [f.modelo]}, '/_estimativa': {'cost_total': f.estimativa},
                 '/files/generate-upload-url': {'upload_url': f'{base}/subir', 'public_url': 'https://cdn.exemplo/anexo.png'}}
        if p in livre:
            return self.responde(200, livre[p])
        if p.startswith('/images/models/'):
            return self.responde(200, {'endpoints': [{'pricing': f.precos_imagem}]})
        if p.startswith('/estimate/'):
            return self.responde(200, {'usd': f.estimativa})
        if p.startswith('/arquivo/'):
            return self.responde(200, f.video if p.endswith('mp4') else png(7))
        return self.pago(f, base, p, corpo) if metodo == 'POST' else self.consulta(f, base, p)

    do_GET = do_POST = do_PUT = tratar

    def pago(self, f, base, p, corpo):
        if f.modo == 'recusa':
            return self.responde(402, {'error': 'sem saldo para ' + str(self.headers.get('Authorization'))})
        f.posts.append((p, corpo))
        n = len(f.posts)
        if f.modo == 'cai':
            self.close_connection = True
            return None
        if p == '/images':
            return self.responde(200, {'data': [{'b64_json': base64.b64encode(png(n)).decode()}], 'usage': f.uso_imagem})
        if p == '/interactions' and corpo['response_format']['type'] == 'image':
            return self.responde(200, self.google(f'n{n}', 'image', png(n)))
        return self.responde(200, {'id': f'n{n}', 'status': 'in_progress'} if p in ('/videos', '/interactions') else
                             {'request_id': f'n{n}', 'status': 'IN_QUEUE' if p.startswith('/fal-ai/') else 'queued'})

    def consulta(self, f, base, p):
        partes = p.strip('/').split('/')
        fila_fal, estado = p.startswith('/fal-ai/'), {'andando': 'in_progress', 'falha': 'failed'}.get(f.modo, 'completed')
        if fila_fal and partes[-1] != 'status':
            return self.responde(200, {'video': {'url': f'{base}/arquivo/b.mp4'}})
        if fila_fal:
            return self.responde(200, {'andando': {'status': 'IN_PROGRESS'}, 'falha': {'status': 'COMPLETED', 'error': 'x'}}.get(
                f.modo, {'status': 'COMPLETED'}))
        if partes[0] == 'interactions' and estado == 'completed':
            return self.responde(200, self.google(partes[1], 'video', f.video))
        if partes[0] in ('videos', 'interactions'):
            fim = {'unsigned_urls': [f'{base}/arquivo/a.mp4'], 'usage': f.uso} if estado == 'completed' else {}
            return self.responde(200, {'id': partes[1], 'status': estado, **fim})
        if partes[0] == 'requests':
            return self.responde(200, {'request_id': partes[1], 'status': estado, 'video': {'url': f'{base}/arquivo/c.mp4'}})
        return self.responde(404, {})

    @staticmethod
    def google(numero, tipo, dados):
        return {'id': numero, 'status': 'completed', 'steps': [{'type': 'model_output', 'content': [
            {'type': tipo, 'data': base64.b64encode(dados).decode()}]}]}


def abrir(porta=0):
    srv = ThreadingHTTPServer(('127.0.0.1', porta), _Servidor)
    srv.daemon_threads = True
    srv.base, srv.falso = f'http://127.0.0.1:{srv.server_address[1]}', Falso()
    return srv

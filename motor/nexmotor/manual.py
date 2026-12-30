"""Sem chave ou sem querer gastar pela API: GERAR.md com os prompts prontos para colar em qualquer site, os anexos separados,
e `receber`, que confere o que voltou em entrada/ e guarda como os pedidos pagos, em geracao/0007-cena/."""
from pathlib import Path

from . import arquivos, gerar
from .util import diga, falhar, precisa

ONDE = {'imagem': ['Gemini', 'ChatGPT', 'Higgsfield'], 'video': ['Higgsfield', 'Veo (no Gemini ou no Flow do Google)', 'Kling']}
CONFERIR = {'imagem': ['o rosto, as mãos e o produto estão certos, sem deformação', 'não há texto, letra ou marca inventada',
                       'o assunto não está colado na borda'],
            'video': ['o movimento parece natural e nada derrete nem muda de forma', 'rosto, roupa e produto continuam iguais do começo ao fim',
                      'não apareceu texto ou legenda na imagem']}
SE_ERRAR = ('Gere de novo mudando UMA coisa por vez no prompt. Errou a pessoa ou o produto: anexe de novo a imagem base. '
            'Depois de 3 tentativas ruins, me conte o que saiu errado.')
PAPEL = {'inicial': 'primeiro quadro', 'final': 'último quadro', 'referencia': 'referência'}


def _anexos(pasta, itens, n, it):
    """as linhas de "Anexe": o arquivo copiado para para-enviar/, ou o que sai de um passo anterior"""
    antes = {f'entrada/{x["id"]}': k for k, x in enumerate(itens[:n - 1], 1)}
    for k, a in enumerate(it['anexos'], 1):
        f = gerar.do_projeto(pasta, a['arquivo'])
        passo = antes.get(Path(a['arquivo']).with_suffix('').as_posix())
        if f.is_file():
            if not arquivos.conferir(f)[0]:
                falhar(f'item {it["id"]}: o anexo {a["arquivo"]} nao e imagem, video ou audio de verdade')
            copia = arquivos.versao(arquivos.pasta_de(pasta, f'para-enviar/{n:02d}-{it["id"]}') / f'{k}-{f.name}', f.read_bytes())
            yield f'- `{copia.relative_to(pasta).as_posix()}`, como {PAPEL[a["papel"]]}'
        elif passo:
            yield f'- o arquivo que você salvou no passo {passo} (`{a["arquivo"]}`), como {PAPEL[a["papel"]]}'
        else:
            falhar(f'item {it["id"]}: o anexo {a["arquivo"]} nao esta no projeto')


def instrucoes(pasta):
    precisa('ffmpeg')
    pasta = Path(pasta)
    itens = gerar.carregar_plano(pasta)
    arquivos.pasta_de(pasta, 'entrada')
    out = ['# O que gerar', '', f'Total de passos: {len(itens)}. Siga na ordem e salve cada arquivo com o nome pedido, na pasta `entrada/`.', '',
           'Atenção: cada tentativa pode gastar créditos ou dinheiro no site que você usar. Veja o preço e o saldo lá antes.', '']
    for n, it in enumerate(itens, 1):
        cfg = ['imagem' if it['tipo'] == 'imagem' else 'vídeo', f'formato {it["proporcao"]}', it.get('duracao') and f'{it["duracao"]} segundos',
               it.get('resolucao') and f'resolução {it["resolucao"]}', {True: 'com som', False: 'sem som'}.get(it.get('som'))]
        cerca = '~~~' if '```' in it['prompt'] else '```'
        out += [f'## Passo {n}: {it.get("oque", it["id"])}', '',
                f'**Onde gerar (escolha um):** {", ".join(it.get("onde") or ONDE[it["tipo"]])}', '',
                f'**Configuração:** {", ".join(c for c in cfg if c)}', '',
                '**Prompt (copie inteiro):**', '', cerca + 'text', it['prompt'].strip(), cerca, '',
                '**Anexe:**', *(list(_anexos(pasta, itens, n, it)) or ['- nada']), '',
                '**Ficou bom se:**', *[f'- {c}' for c in it.get('conferir') or CONFERIR[it['tipo']]], '',
                f'**Se sair errado:** {it.get("se_errar") or SE_ERRAR}', '',
                f'**Salve como:** `entrada/{it["id"]}{".png" if it["tipo"] == "imagem" else ".mp4"}`', '']
    out += ['---', '', 'Quando terminar, **me avise**: eu confiro os arquivos e sigo com o vídeo.', '']
    guia = arquivos.versao(pasta / 'GERAR.md', '\n'.join(out).encode())
    diga(f'escrevi {guia} (anexos, se houver, em para-enviar/).' + ('' if guia.name == 'GERAR.md' else
         ' Os guias anteriores ficaram como estavam: siga este.') +
         f'\nO que voltar vai em {pasta / "entrada"}, e depois: gerar receber <projeto>')


def receber(pasta):
    """confere cada entrada/<item>.* e guarda numa pasta nova de geracao/. Nada em entrada/ e apagado."""
    precisa('ffmpeg', 'ffprobe')
    with gerar.um_por_vez(pasta):
        itens, entrada, feitos, faltam = gerar.carregar_plano(pasta), arquivos.pasta_de(pasta, 'entrada'), [], []
        for it in itens:
            achados = sorted(f for f in entrada.iterdir() if f.stem.lower() == it['id'].lower())
            if not achados:
                faltam.append(it['id'])
            for f in achados:
                if f.is_symlink() or not f.is_file() or arquivos.conferir(f)[0] != it['tipo']:
                    diga(f'  nao aceitei {f.name}: esta quebrado ou nao e {it["tipo"]} de verdade')
                    continue
                marca = arquivos.soma(f)
                p = next((p for p in gerar.pedidos_de(pasta) if p.dados.get('item') == it['id'] and p.recibo.get('sha256') == marca
                          and (not p.resultado or arquivos.soma(p.resultado) == marca)), None) or _guardar(pasta, it, f, marca)
                if not p.resultado:                          # o arquivo guardado sumiu: volta para o mesmo lugar
                    arquivos.copiar(f, p.pasta / p.recibo['arquivo'])
                feitos.append(p.numero)
                diga(f'  {p}' + (f'\n    aviso: {p.recibo["aviso"]}' if p.recibo['aviso'] else ''))
        if faltam:
            diga('  ainda nao chegou em entrada/: ' + ', '.join(faltam))
    return feitos


def _guardar(pasta, it, f, marca):
    pediu = {k: it.get(k) for k in ('tipo', 'duracao', 'proporcao', 'som')}

    def encher(d):
        arquivos.acrescentar(d / 'pedido.json', gerar._json({'item': it['id'], 'tipo': it['tipo'], 'provedor': 'manual', 'preco_maximo': '0',
                                                             'prompt': it['prompt'], 'pediu': pediu, 'quando': gerar._agora()}))
        novo = d / f'resultado{arquivos.conferir(f)[1]}'
        arquivos.copiar(f, novo)
        gerar.Pedido(d).fechar('pronto', arquivo=novo.name, sha256=marca, aviso=arquivos.diferencas(pediu, novo))
    return gerar.nova_pasta(pasta, it['id'], encher)

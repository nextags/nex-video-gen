#!/usr/bin/env python3
"""Confere roteiro-longo.md e grava loops.md, fala.txt, capitulos.txt e medir.md ao lado dele; sem erro nem medida pendente, também o roteiro.json da voz.
Uso: conferir.py roteiro-longo.md [--bruto fala/bruto.json] [--parcial] [--impaciente]   (formato em references/metodo.md)
     conferir.py --listar fala/bruto.json                                  (frases com os ids das palavras)"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

LISTA = [r'agora vamos (para|pro)', r'vamos (para o|pro) próximo', r'o próximo (passo|item|ponto) é', r'e por (último|fim),',
         r'para finalizar', r'pra finalizar', r'então é isso', r'sem mais delongas', r'fala,? (pessoal|galera)', r'neste capítulo']
VAZIOS = r'\b(incr[íi]ve(l|is)|insan[oa]s?|surreal|absurd[oa]|loucura|revolucion[áa]ri[oa]|poderos[oa]s?|sensacional)\b'
PEDIDO = r'\b(descrição|comentários?|comenta|me conta|conta aqui|inscrev\w+|curt[ae]|link)\b'
# segundos que uma entrega completa sustenta (references/anatomia.md)
ENTREGA_MIN, ENTREGA_MAX, INTERVALO = 45, 90, 100
NUMERO = (r'\b(\d+(?:[.,:]\d+)*|dois|duas|três|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|catorze|quatorze|quinze|'
          r'dezesseis|dezessete|dezoito|dezenove|vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa|cento|cem|mil)\b'
          r'(?: e (?:um|uma|dois|duas|três|quatro|cinco|seis|sete|oito|nove|vinte)\b)*')
erros, avisos = [], []


def mmss(s):
    s = int(s)
    return f'{s // 60}:{s % 60:02d}'


def palavras(t):
    t = unicodedata.normalize('NFD', t.lower())
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.findall(r'[a-z0-9]+', t)


def ler(caminho):
    meta, loops, entregas, secoes, blocos, caso = {}, {}, {}, [], [], {}
    texto = caminho.read_text(encoding='utf-8')
    m = re.match(r'---\n(.*?)\n---\n', texto, re.S)
    if m:
        for linha in m.group(1).splitlines():
            k, _, v = linha.partition(':')
            meta[k.strip()] = v.strip()
        texto = texto[m.end():]
    secao, bloco = None, None
    for linha in texto.splitlines():
        if linha.startswith('## '):
            secao, bloco = linha[3:].strip(), None
            if secao.lower() not in ('loops', 'caso', 'entregas'):
                secoes.append(secao)
        elif linha.startswith('### '):
            partes = [p.strip() for p in re.split(r'[·|]', linha[4:])]
            marcas = ','.join(partes[1:])
            bloco = {'id': partes[0], 'secao': secao, 'marcas': [x.strip() for x in marcas.split(',') if x.strip()],
                     'fala': [], 'aparece': '', 'palavras': '', 'motivo': ''}
            blocos.append(bloco)
        elif secao and secao.lower() == 'loops':
            m = re.match(r'-\s*(L\w+)\s*:\s*(.+)', linha)
            if m:
                loops[m.group(1)] = {'promessa': m.group(2), 'abre': None, 'fecha': None}
        elif secao and secao.lower() == 'entregas':
            m = re.match(r'-\s*(E\w+)\s*:\s*([^|]+)(?:\|\s*(mas|por isso)\s*:\s*(.+))?$', linha)
            if m:
                entregas[m.group(1)] = {'pronto': m.group(2).strip(), 'liga': m.group(3) or '', 'proxima': m.group(4) or '', 'bloco': None}
            elif linha.startswith('-'):
                erros.append(f"entrega fora do formato '- E1: o que fica pronto | mas: o que ainda falta': {linha}")
        elif secao and secao.lower() == 'caso':
            m = re.match(r'-\s*(\w+)\s*:\s*(.+)', linha)
            if m:
                caso[m.group(1).lower()] = m.group(2).strip()
        elif bloco and linha.startswith(('Aparece:', 'Palavras:', 'Motivo:')):
            k, _, v = linha.partition(':')
            bloco[k.lower()] = v.strip()
        elif bloco and linha.startswith('>'):
            bloco['fala'].append(linha[1:].strip())
    for b in blocos:
        b['fala'] = ' '.join(x for x in b['fala'] if x)
        b['medir'] = re.findall(r'\[medir(?::\s*([^\]]*))?\]', b['fala'])
        b['fala'] = re.sub(r'\[medir(?::\s*([^\]]*))?\]', lambda m: m.group(1) or '____', b['fala'])
    return meta, loops, entregas, secoes, blocos, caso


def cronometrar(blocos, ppm):
    t = 0.0
    for b in blocos:
        pausa = sum(float(m.group(1).replace(',', '.')) for x in b['marcas'] if (m := re.match(r'pausa\s+([\d.,]+)', x)))
        b['de'], b['n'] = t, len(b['fala'].split())
        t += b.get('segundos', b['n'] * 60 / ppm) + pausa
        b['ate'] = t
    return t


def conferir(loops, entregas, blocos, total, parcial=False, gravacao=False):
    ids = [b['id'] for b in blocos]
    for i in sorted({x for x in ids if ids.count(x) > 1}):
        erros.append(f'bloco {i} aparece duas vezes')
    for b in blocos:
        onde = f"{b['id']} ({mmss(b['de'])})"
        if not b['aparece']:
            erros.append(f'{onde}: falta a linha Aparece:')
        if not b['fala'] and not any(x.startswith('pausa') for x in b['marcas']):
            erros.append(f'{onde}: bloco sem fala e sem pausa')
        if b['n'] > 60 and 'plano único' not in b['marcas']:
            avisos.append(f"{onde}: {b['n']} palavras num bloco só; divida para a tela mudar (se é uma imagem contínua, marque: plano único)")
        for x in b['marcas']:
            m = re.match(r'(abre|fecha|entrega)\s+([LE]\w+)$', x)
            if m:
                acao, l = m.groups()
                lista, chave = (entregas, 'bloco') if acao == 'entrega' else (loops, acao)
                if l not in lista:
                    erros.append(f'{onde}: {l} não está na lista')
                elif lista[l][chave]:
                    erros.append(f'{onde}: {l} marcado duas vezes')
                else:
                    lista[l][chave] = b
            elif not re.match(r'(forma \w.*|plano único|retoma|cta (passo|pergunta|ponte|final)|pausa\s+[\d.,]+\s*s?)$', x):
                erros.append(f"{onde}: marca desconhecida '{x}'")

    ordem = {b['id']: i for i, b in enumerate(blocos)}
    abertura = [b for b in blocos if b['secao'] == blocos[0]['secao']]
    if abertura[-1]['ate'] > 31:
        (avisos if gravacao else erros).append(f"abertura com {abertura[-1]['ate']:.0f} s; o limite é 30 s")
    for l, d in loops.items():
        a, f = d['abre'], d['fecha']
        if not a or not (f or parcial):
            erros.append(f"{l} ({d['promessa']}): {'nunca abre' if not a else 'nunca fecha'}")
        elif f and ordem[f['id']] <= ordem[a['id']]:
            erros.append(f'{l}: fecha no mesmo bloco em que abre, ou antes')
    if not any(b in abertura for d in loops.values() if (b := d['abre'])):
        erros.append('nenhuma promessa abre na abertura')

    def abertas(b):
        return [l for l, d in loops.items() if d['abre'] and ordem[d['abre']['id']] <= ordem[b['id']]
                and (not d['fecha'] or ordem[b['id']] < ordem[d['fecha']['id']])]
    cheio = next((b for b in blocos if len(abertas(b)) > 3), None)
    if cheio:
        erros.append(f"{cheio['id']}: {len(abertas(cheio))} promessas abertas ao mesmo tempo; o limite é 3")
    metade = next(b for b in blocos if b['ate'] >= total / 2)
    if not parcial and not abertas(metade):
        avisos.append(f"{metade['id']} ({mmss(metade['de'])}): na metade do vídeo não há promessa aberta")

    meio = [(i, b) for i, b in enumerate(blocos) if any(re.match('cta (passo|pergunta|ponte)$', x) for x in b['marcas'])]
    if len(meio) > 1:
        erros.append(f'{len(meio)} pedidos no meio; fica um só')
    for i, b in meio:
        if b in abertura:
            erros.append(f"{b['id']}: pedido dentro da abertura")
        if 'cta passo' not in b['marcas'] and not any(x.startswith('entrega') for x in blocos[i - 1]['marcas'] + b['marcas']):
            erros.append(f"{b['id']}: pedido que não é passo entra logo depois de uma entrega")
        ultima = (re.findall(r'[^.!?…]+[.!?…]+', b['fala']) or [b['fala']])[-1]
        if re.search(PEDIDO, ultima, re.I) and not re.search(r'\b(porque|enquanto|que o)\b', ultima, re.I):
            avisos.append(f"{b['id']}: o bloco acaba no pedido e soa como fim de vídeo; termine com o que acontece em seguida")
    if not parcial and not any('retoma' in b['marcas'] for b in blocos[-2:]):
        (avisos if gravacao else erros).append("o fim não volta à cena da abertura (marca 'retoma' num dos dois últimos blocos)")


def conferir_entregas(entregas, blocos, total, parcial=False, gravacao=False):
    """O tema sustenta esta duração? E cada entrega puxa a próxima?"""
    grave = avisos if gravacao else erros
    if not entregas:
        grave.append('falta a seção ## Entregas (metodo.md, seção 1)')
        return
    faltam = [e for e, d in entregas.items() if not d['bloco']]
    if faltam and not parcial:
        grave.append(f"entregas que nenhum bloco mostra: {', '.join(faltam)}")
    feitas = [(e, d) for e, d in entregas.items() if d['bloco']]
    if [d['bloco']['de'] for _, d in feitas] != sorted(d['bloco']['de'] for _, d in feitas):
        grave.append('as entregas estão fora da ordem da lista')
    for e, d in list(entregas.items())[:-1]:
        if not d['liga']:
            grave.append(f"{e}: não liga na próxima. Escreva '| mas: ...' ou '| por isso: ...'; se só couber 'e então', corte ou troque a ordem")
    if not feitas or parcial:
        return
    marcos = [('o começo', blocos[0]['de'])] + [(e, d['bloco']['ate']) for e, d in feitas] + [('o fim', total)]
    for (a, x), (b, y) in zip(marcos, marcos[1:]):
        if y - x > INTERVALO:
            (grave if y - x > INTERVALO * 1.4 else avisos).append(
                f'{mmss(x)} a {mmss(y)}: {y - x:.0f} s entre {a} e {b} sem nada ficar pronto; o alvo é {ENTREGA_MIN} a {ENTREGA_MAX} s')
    n = len(feitas)
    print(f'{n} entregas: o tema sustenta de {mmss(n * ENTREGA_MIN)} a {mmss(n * ENTREGA_MAX)}')
    if total > n * ENTREGA_MAX + 30:
        grave.append(f'{mmss(total)} para {n} entregas: vídeo esticado. Encurte ou ache um tema maior')


def conferir_caso(caso, gravacao=False):
    onde = avisos if gravacao else erros
    faltam = [k for k in ('quem', 'onde', 'origem') if not caso.get(k)]
    if faltam:
        onde.append(f"falta no ## Caso: {', '.join(faltam)}")
    origem = palavras(caso.get('origem', ''))[:1]
    if origem and origem[0] not in ('experiencia', 'demonstracao', 'publico', 'exemplo'):
        onde.append('origem do caso: experiência, demonstração, público ou exemplo')
    if origem == ['publico'] and not caso.get('fonte'):
        onde.append('caso público sem fonte')


def conferir_texto(blocos):
    perguntas = sum(b['fala'].count('?') for b in blocos)
    if perguntas > blocos[-1]['ate'] / 60 + 1:
        avisos.append(f'{perguntas} perguntas na fala; mais de uma por minuto soa montado')
    so_que = sum(len(re.findall(r'\bsó que\b', b['fala'], re.I)) for b in blocos)
    if so_que > 1 + blocos[-1]['ate'] / 240:
        avisos.append(f"'só que' {so_que} vezes; troque a ligação por um acontecimento")
    for b in blocos:
        for m in re.finditer(VAZIOS, b['fala'], re.I):
            avisos.append(f"{b['id']}: adjetivo que serve para tudo: '{m.group(0)}'")
        m = re.search(r'\b(antes de \w+[^.!?]{0,30}\bquero|vou (te )?mostrar como|a primeira coisa que|vale (a pena )?(descobrir|entender)|então eu (vou )?test)', b['fala'], re.I)
        if m:
            avisos.append(f"{b['id']}: anuncia em vez de fazer: '{m.group(0)}'")
        if re.search(r'\bnão é [^.,;!?]{2,40}, (é|e sim|mas sim)\b', b['fala'], re.I):
            avisos.append(f"{b['id']}: oposição montada ('não é..., é...')")
        baixa = b['fala'].lower()
        for p in LISTA:
            m = re.search(p, baixa)
            if m:
                avisos.append(f"{b['id']}: '{m.group(0)}' soa como lista, despedida ou apresentação")
        curtas = 0
        for frase in re.findall(r'[^.!?…]+[.!?…]+', b['fala']):
            curtas = curtas + 1 if len(frase.split()) <= 6 else 0
            if curtas == 3:
                avisos.append(f"{b['id']}: três frases curtas seguidas")
        for citado in re.findall(r'["“]([^"”]+)["”]', b['aparece']):
            p = palavras(citado)
            if len(p) >= 4 and ' '.join(p) in ' '.join(palavras(b['fala'])):
                avisos.append(f"{b['id']}: o texto que aparece repete a fala ('{citado}')")


def conferir_ritmo(blocos, gravacao=False):
    """Formas repetidas, números demais e frases seguidas que começam igual."""
    formas = [next((x[6:] for x in b['marcas'] if x.startswith('forma ')), '') for b in blocos]
    for (a, x), (b, y) in zip(zip(blocos, formas), zip(blocos[1:], formas[1:])):
        if x and x == y:
            avisos.append(f"{a['id']} e {b['id']}: dois blocos seguidos com a forma '{x}'")
    if not gravacao and '' in formas:
        avisos.append(f"{formas.count('')} blocos sem 'forma' (metodo.md, seção 4)")
    for i in range(len(formas) - 5):
        dupla = formas[i:i + 2]
        if all(dupla) and dupla[0] != dupla[1] and formas[i:i + 6] == dupla * 3:
            avisos.append(f"{blocos[i]['id']} a {blocos[i + 5]['id']}: '{dupla[0]}' e '{dupla[1]}' três vezes seguidas; vira fórmula")
    minutos = {}
    for b in blocos:
        minutos.setdefault(int(b['de'] // 60), []).extend(m.group(0) for m in re.finditer(NUMERO, b['fala'], re.I))
    for m, n in sorted(minutos.items()):
        if len(n) > 6:
            avisos.append(f"minuto {m}:00: {len(n)} números na fala; fique só com os que mudam uma decisão")
    if gravacao:
        return
    antes = None
    for b in blocos:
        for frase in re.split(r'(?<=[.!?…])["”]?\s+', b['fala']):
            p = re.findall(r'\w+', frase.lower())
            if not p:
                continue
            chave = ' '.join(p[:2] if p[0] in ('e', 'então', 'aí', 'só', 'mas') else p[:1])
            if chave == antes:
                avisos.append(f"{b['id']}: frases seguidas começam com '{chave}'")
            antes = chave


def listar(caminho):
    frase = []
    bruto = json.loads(caminho.read_text(encoding='utf-8'))
    for i, p in enumerate(bruto):
        frase.append(p)
        prox = bruto[i + 1] if i + 1 < len(bruto) else None
        if (not prox or re.search(r'[.!?…]$', p['texto'].strip()) or prox['arquivo'] != p['arquivo']
                or prox['de'] - p['ate'] > 0.8 or len(frase) >= 30):
            print(f"{frase[0]['id']}-{p['id']}  {mmss(frase[0]['de'])}  {' '.join(x['texto'].strip() for x in frase)}")
            frase = []


def montar_fala(blocos, bruto):
    """Fala e duração de cada bloco saem das palavras citadas em 'Palavras:'. Devolve a decisão de corte."""
    pos = {p['id']: i for i, p in enumerate(bruto)}
    decisao, usadas = [], set()
    for b in blocos:
        if not b['palavras']:
            if not any(x.startswith('pausa') for x in b['marcas']):
                erros.append(f"{b['id']}: falta a linha Palavras:")
            continue
        if b['fala']:
            erros.append(f"{b['id']}: use só Palavras:, sem escrever a fala")
        textos, segundos = [], 0.0
        for faixa in filter(None, (x.strip() for x in b['palavras'].split(','))):
            a, _, z = faixa.partition('-')
            z = z or a
            if a not in pos or z not in pos or pos[z] < pos[a]:
                erros.append(f"{b['id']}: faixa inválida '{faixa}'")
                continue
            trecho = bruto[pos[a]:pos[z] + 1]
            ids = {p['id'] for p in trecho}
            if len({p['arquivo'] for p in trecho}) > 1:
                erros.append(f"{b['id']}: a faixa '{faixa}' atravessa dois arquivos")
            if usadas & ids:
                erros.append(f"{b['id']}: a faixa '{faixa}' repete palavras já usadas")
            usadas.update(ids)
            textos += [p['texto'].strip() for p in trecho]
            segundos += trecho[-1]['ate'] - trecho[0]['de']
            decisao.append({'de_palavra': a, 'ate_palavra': z, 'motivo': b['motivo'] or b['secao']})
        fala = ' '.join(textos)
        b['fala'], b['segundos'] = fala[:1].upper() + fala[1:], segundos
    print(f'corte: {len(usadas)} de {len(bruto)} palavras ficam')
    return decisao


def saidas(pasta, meta, loops, entregas, secoes, blocos, total):
    linhas = [f"# Promessas e entregas: {meta.get('titulo', '')}", '', f"Tempos estimados a {meta.get('ppm', 150)} palavras por minuto. Total {mmss(total)}.", '',
              '| Promessa | Abre | Fecha |', '|---|---|---|']
    for l, d in loops.items():
        a, f = d['abre'], d['fecha']
        linhas.append(f"| {l}: {d['promessa']} | {mmss(a['de']) + ' ' + a['id'] if a else 'FALTA'} | {mmss(f['ate']) + ' ' + f['id'] if f else 'aberta'} |")
    linhas += ['', '| Entrega | Fica pronta | Desde a anterior | Liga na próxima |', '|---|---|---|---|']
    antes = 0.0
    for e, d in entregas.items():
        ate = d['bloco']['ate'] if d['bloco'] else None
        linhas.append(f"| {e}: {d['pronto']} | {mmss(ate) if ate else 'FALTA'} | {f'{ate - antes:.0f} s' if ate else '-'} | {(d['liga'] + ': ' + d['proxima']) if d['liga'] else '-'} |")
        antes = ate or antes
    (pasta / 'loops.md').write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    (pasta / 'fala.txt').write_text('\n\n'.join(b['fala'] for b in blocos if b['fala']) + '\n', encoding='utf-8')
    caps = []
    for s in secoes:
        dentro = [b for b in blocos if b['secao'] == s]
        if not dentro:
            continue
        nome = re.sub(r'^Capítulo \d+:\s*', '', s)
        caps.append(f"{mmss(dentro[0]['de'])} {nome}")
        if dentro[-1]['ate'] - dentro[0]['de'] < 10:
            avisos.append(f"capítulo '{s}' com menos de 10 s (o YouTube não aceita)")
    medir = [f"- {b['id']} ({mmss(b['de'])}): {v or 'sem valor de ensaio'} | {b['fala']}" for b in blocos for v in b['medir']]
    (pasta / 'medir.md').write_text('# Falta medir na gravação\n\n' + ('\n'.join(medir) or 'Nada.') + '\n', encoding='utf-8')
    if medir:
        avisos.append(f'faltam {len(medir)} medidas (medir.md); não gere voz nem publique com número de ensaio')
    (pasta / 'capitulos.txt').write_text('\n'.join(caps) + '\n', encoding='utf-8')


def para_a_voz(pasta, meta, secoes, blocos, origem):
    """roteiro.json: o mesmo texto do jeito que os comandos de voz leem. Uma parte por capítulo, e outra depois de cada pausa marcada:
    corrigir um trecho regrava só aquele trecho, e a pausa entra na voz."""
    itens, pausas, n, nova, antes = [], {}, 0, True, None
    for b in blocos:
        pausa = sum(float(m.group(1).replace(',', '.')) for x in b['marcas'] if (m := re.match(r'pausa\s+([\d.,]+)', x)))
        if b['fala']:
            if nova or b['secao'] != antes:
                n += 1
            itens.append({'id': b['id'], 'parte': f'p{n:02d}', 'fala': b['fala']})
            nova, antes = False, b['secao']
        if pausa and itens:
            pausas[f'p{n:02d}'] = round(pausas.get(f'p{n:02d}', 0) + pausa, 2)
            nova = True
    falas = hashlib.sha256('\n'.join(f': {" ".join(b["fala"].split())}' for b in itens).encode()).hexdigest()[:16]      # aprovacao.falas confere
    destino = pasta / 'roteiro.json'
    destino.write_text(json.dumps({'titulo': meta.get('titulo', ''), 'longo': True, 'origem': origem, 'falas': falas, 'pausas': pausas, 'blocos': itens}, ensure_ascii=False, indent=2) + '\n',
                       encoding='utf-8')
    print(f'gravado: {destino} (para a voz)')


def impaciente(pasta, blocos):
    destino = pasta / 'impaciente.md'
    if destino.exists():
        print(f'já existe, não mexi: {destino}')
        return
    linhas = ['# Espectador impaciente', '', '| Segundo | O que vê e ouve | Sairia? | Por quê | Conserto |', '|---|---|---|---|---|']
    for b in blocos:
        linhas.append(f"| {mmss(b['de'])} {b['id']} | {b['aparece'].replace('|', '/')} \"{' '.join(b['fala'].split()[:9])}...\" | | | |")
    destino.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
    print(f'para preencher: {destino}')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('roteiro', type=Path, nargs='?')
    ap.add_argument('--bruto', type=Path, help='fala/bruto.json da nex-pessoa')
    ap.add_argument('--listar', type=Path, help='mostra o bruto.json em frases com ids')
    ap.add_argument('--parcial', action='store_true', help='roteiro ainda sem o fim: não cobra fechamentos, intervalos nem a volta à abertura')
    ap.add_argument('--impaciente', action='store_true', help='cria impaciente.md, a tabela do espectador impaciente para preencher')
    a = ap.parse_args()
    if a.listar:
        return listar(a.listar)
    if not a.roteiro:
        ap.error('informe o roteiro-longo.md')
    meta, loops, entregas, secoes, blocos, caso = ler(a.roteiro)
    if not blocos:
        sys.exit('ERRO: nenhum bloco "### B01 · tipo" no arquivo')
    ppm = float(meta.get('ppm') or 150)
    decisao = montar_fala(blocos, json.loads(a.bruto.read_text(encoding='utf-8'))) if a.bruto else None
    total = cronometrar(blocos, ppm)
    conferir(loops, entregas, blocos, total, a.parcial, bool(a.bruto))
    conferir_entregas(entregas, blocos, total, a.parcial, bool(a.bruto))
    conferir_caso(caso, bool(a.bruto))
    if not a.bruto:
        conferir_texto(blocos)
    conferir_ritmo(blocos, bool(a.bruto))
    saidas(a.roteiro.parent, meta, loops, entregas, secoes, blocos, total)
    if a.impaciente:
        impaciente(a.roteiro.parent, blocos)
    n = sum(b['n'] for b in blocos)
    print(f'{len(blocos)} blocos, {n} palavras, {mmss(total)} a {ppm:.0f} palavras/min, {len(loops)} promessas')
    if decisao is not None and not erros:
        destino = a.bruto.parent / 'decisao.json'
        destino.write_text(json.dumps(decisao, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'gravado: {destino}')
    if not a.bruto and not a.parcial and not erros and not any(b['medir'] for b in blocos):
        para_a_voz(a.roteiro.parent, meta, secoes, blocos, hashlib.sha256(a.roteiro.read_bytes()).hexdigest())
    for x in erros:
        print('ERRO ', x)
    for x in avisos:
        print('AVISO', x)
    print(f'{len(erros)} erros, {len(avisos)} avisos. Gravados: loops.md, fala.txt, capitulos.txt, medir.md')
    sys.exit(1 if erros else 0)


if __name__ == '__main__':
    main()

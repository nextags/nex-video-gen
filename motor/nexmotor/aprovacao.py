"""Qual sim vale? A regra e uma so e esta aqui: o sim da pessoa fica preso ao que ela leu ou viu. Mudou, o sim cai.
Quem mostra o andamento, quem registra o sim e quem abre o portao (voz paga, video inteiro, lote) perguntam a estas funcoes."""
import hashlib
from pathlib import Path

from .util import ler, soma


def mudou(visto, agora):
    """o que ja nao e como a pessoa viu, em palavras; None se o sim ainda vale"""
    dif = [k for k, v in agora.items() if v != (visto or {}).get(k)]
    return f'mudou depois do sim: {", ".join(dif)}' if dif else None


def sha_roteiro(pasta):
    p = Path(pasta) / 'roteiro.json'
    return hashlib.sha1(p.read_bytes()).hexdigest()[:12] if p.exists() else None


def falas(pasta):
    """assinatura so do que a voz diz: mexer na cena depois do sim nao segura a voz"""
    blocos = ler(Path(pasta) / 'roteiro.json', padrao={}).get('blocos') or []
    return hashlib.sha256('\n'.join(f'{b.get("quem") or ""}: {" ".join(str(b.get("fala") or "").split())}' for b in blocos).encode()).hexdigest()[:16]


def _do_longo(pasta):
    """o producao.json do video longo, ou None"""
    return next((p for p in (pasta / 'longo' / 'producao.json', pasta / 'producao.json') if p.exists()), None)


def arquivo_do_roteiro(pasta, est):
    """no video longo, o que a pessoa le e aprova: o roteiro escrito ou, com gravacao, a decisao do corte"""
    rel = 'fala/decisao.json' if est.get('comeco', '').startswith('gravacao') else 'roteiro-longo.md'
    pastas = (pasta / 'longo', pasta) if rel.startswith('fala') else (pasta, pasta / 'longo')
    return next((p / rel for p in pastas if (p / rel).is_file()), pastas[0] / rel)


def exigida(est):
    """a aprovacao que libera o video longo inteiro. Guiado: a amostra. Automatico, que nao parou antes: a previa inteira"""
    return 'previa' if est.get('modo') == 'automatica' else 'amostra'


def roteiro(pasta, so_a_fala=False):
    """por que o roteiro de hoje ainda nao tem o sim da pessoa (e o que fazer); None se tem"""
    pasta = Path(pasta)
    longo = _do_longo(pasta)
    if longo:
        est = ler(longo)
        lido = arquivo_do_roteiro(pasta, est)
        voz = ler(pasta / 'roteiro.json', padrao={})
        if lido.suffix == '.md' and lido.exists() and (voz.get('origem'), voz.get('falas')) != (soma(lido), falas(pasta)):
            return ('a fala do roteiro.json nao e a do roteiro-longo.md de agora. Mude o texto no roteiro-longo.md e rode de novo o '
                    'conferir.py da nex-roteiro-longo')
        if est.get('modo') == 'automatica':                               # canal aprovado: a pessoa so para na previa
            return None
        sim, como = est.get('aprovacoes', {}).get('roteiro'), 'nex.py longo produzir <projeto> --aprovar roteiro'
        vale = lido.exists() and sim == soma(lido) and (lido.suffix == '.md' or est['aprovacoes'].get('falas') == falas(pasta))
    else:
        feito = ler(pasta / 'estado.json', padrao={}).get('aprovado') or {}
        sim, como = feito.get('roteiro'), 'nex.py aprovar <projeto>'
        vale = bool(sim) and (sim == sha_roteiro(pasta) or so_a_fala and feito.get('falas') == falas(pasta))
    if vale:
        return None
    return f'{"o roteiro mudou depois do sim" if sim else "a pessoa ainda nao aprovou o roteiro"}. Mostre o texto e, com o sim dela:  {como}'

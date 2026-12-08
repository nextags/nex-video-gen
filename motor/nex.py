#!/usr/bin/env python3
"""nex.py: o comando unico do nex-video-gen.

    python3 nex.py <comando> [argumentos]      |      python3 nex.py <comando> -h

Projeto:    novo  lista  status  validar  roteiro-md  aprovar  variacao  concluir
Formato:    formatos  galeria  referencia  estilo
Voz:        custo  vozes  voz  colar  audio  sincronizar  exportar
Video:      quadros  render  qa
Animacao:   preparar  rapido  estudio  estudio-sinc  estudio-fotos  estudio-render
Recriar:    estudar  comparar  salvar-formato
Som:        sons  som  srt
Extras:     motor listar|instalar|onde   importar-video
Ambiente:   doutor
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if sys.version_info < (3, 9):
    sys.exit('ERRO: o nex-video-gen precisa de Python 3.9 ou mais novo. Voce tem ' + sys.version.split()[0])
try:
    import PIL  # noqa: F401
except ImportError:
    sys.exit('ERRO: falta a biblioteca Pillow. Rode:  python3 -m pip install pillow   '
             '(se reclamar de "externally-managed", acrescente  --break-system-packages  ou use um venv)')

from nexmotor import VERSAO, anim, extras, projeto, ref, render, som, temas, voz  # noqa: E402
from nexmotor.util import FONTES, RAIZ, Erro, diga, sair_com_erro  # noqa: E402


def doutor(_a):
    ok = True
    diga(f'nex-video-gen {VERSAO}\n')

    def item(nome, passou, det, obrig=True):
        nonlocal ok
        diga(f'  [{"ok" if passou else ("!!" if obrig else "--")}] {nome}: {det}')
        ok = ok and (passou or not obrig)

    item('Python 3.9+', True, sys.version.split()[0])
    item('Pillow', True, PIL.__version__)
    for prog in ('ffmpeg', 'ffprobe'):
        item(prog, bool(shutil.which(prog)), shutil.which(prog) or 'NAO ENCONTRADO. Mac: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg | Windows: winget install ffmpeg')
    fontes = sorted(p.name for p in FONTES.glob('*.ttf'))
    item('fontes do motor', len(fontes) >= 7, f'{len(fontes)} arquivos em motor/fontes')
    voz.carregar_env()
    d = voz.provedores_disponiveis()
    item('chave ElevenLabs (opcional)', d['elevenlabs'], 'configurada' if d['elevenlabs'] else 'sem chave: a voz pode ser colada no site ou gravada', False)
    item('chave OpenAI (opcional)', d['openai'], 'configurada' if d['openai'] else 'sem chave', False)
    item('voz local Kokoro (opcional)', d['kokoro'], 'instalada' if d['kokoro'] else 'nao instalada', False)
    try:
        import faster_whisper  # noqa: F401
        fw = True
    except Exception:
        fw = False
    item('faster-whisper (opcional)', fw, 'instalado: sincronia exata de qualquer audio' if fw else 'nao instalado: audio importado usa sincronia estimada (pip install faster-whisper)', False)
    falta = anim.pronto()
    item('Node.js (motores de animacao)', bool(shutil.which('node')), shutil.which('node') or 'nao instalado: so os formatos de texto funcionam (https://nodejs.org)', False)
    item('motores de animacao', not falta, 'prontos' if not falta else 'nao preparados: rode  nex.py preparar', False)
    diga('\n' + ('Pronto para gerar videos.' if ok else 'Resolva os itens marcados com !! e rode o doutor de novo.'))
    return 0 if ok else 1


def formatos(_a):
    from nexmotor.util import ler
    cat = ler(RAIZ / 'formatos' / 'formatos.json')['formatos']
    titulos = {'texto': 'TEXTO ANIMADO (tipografia e graficos; render em segundos, sem navegador)',
               'estudio': 'ESTUDIO DE ANIMACAO (filme inteiro escrito cena a cena: three.js, canvas, Remotion; uma sessao de trabalho)',
               'rapido': 'CLIPES RAPIDOS (um estilo pronto de animacao em poucos segundos; entram no video como cena "clipe")'}
    for fam in ('texto', 'estudio', 'rapido'):
        diga('\n' + titulos[fam])
        for f in [x for x in cat if x['familia'] == fam]:
            diga(f'  {f["id"]:<22} {f["resumo"]}')
            diga(f'  {"":<22} bom para: {f["quando"]}' + (f'  | guia: {f["guia"]}' if f.get('guia') else ''))
    salvos = anim.formatos_salvos()
    diga('\nSOB MEDIDA (formatos recriados a partir de um video de referencia)')
    diga('  ' + (', '.join(salvos) if salvos else 'nenhum salvo ainda') + '   | novo: mande o video na pergunta do formato (skill nex-recriar)')
    diga('\nMOTORES EXTRAS (bibliotecas de estilos instaladas sob demanda:  nex.py motor listar)')
    for m in extras.catalogo():
        diga(f'  {m["id"]:<14} {m["resumo"]}' + ('   [instalado]' if extras.onde(m['id']) else ''))
    diga(f'\nImagens para o usuario escolher: {RAIZ / "formatos" / "galeria-animacao.jpg"} (animacao) e {RAIZ / "formatos" / "galeria.jpg"} (texto)')
    return 0


def main():
    ap = argparse.ArgumentParser(prog='nex.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd')

    def cmd(nome, ajuda):
        return sp.add_parser(nome, help=ajuda, description=ajuda)

    cmd('doutor', 'confere se o computador tem tudo para gerar videos')
    p = cmd('novo', 'cria a pasta de um video novo em ./nex-videos'); p.add_argument('nome'); p.add_argument('--modo', default='zero', choices=['zero', 'referencia'])
    cmd('lista', 'lista os projetos e o proximo passo de cada um')
    for n, a in (('status', 'mostra em que etapa o projeto esta e o proximo passo'), ('validar', 'confere o roteiro.json'),
                 ('roteiro-md', 'escreve roteiro.md com hook, body e cta separados'), ('aprovar', 'registra que o usuario aprovou o roteiro'),
                 ('concluir', 'marca o projeto como concluido'), ('custo', 'mostra o custo da voz em cada opcao'),
                 ('colar', 'escreve o roteiro pronto para colar no site da ElevenLabs'), ('exportar', 'empacota roteiro, voz e tempos para uma skill externa de animacao'), ('qa', 'confere o video final')):
        p = cmd(n, a); p.add_argument('projeto')
        if n == 'qa':
            p.add_argument('--arquivo')
    p = cmd('variacao', 'cria uma variacao do projeto num eixo'); p.add_argument('projeto'); p.add_argument('eixo', choices=list(projeto.EIXOS))
    cmd('formatos', 'lista os formatos visuais')
    p = cmd('galeria', 'regera as imagens de exemplo dos formatos'); p.add_argument('--destino', default=str(RAIZ / 'formatos'))
    p = cmd('referencia', 'analisa um video de referencia (quadros, ritmo, cores, transcricao)'); p.add_argument('projeto'); p.add_argument('arquivo')
    p = cmd('estilo', 'copia so o estilo visual de um video/imagem para o estilo.json'); p.add_argument('projeto'); p.add_argument('arquivo')
    p = cmd('vozes', 'lista as vozes da sua conta ElevenLabs'); p.add_argument('projeto', nargs='?'); p.add_argument('--busca')
    p = cmd('voz', 'gera a voz por API (por parte)'); p.add_argument('projeto'); p.add_argument('--opcao', required=True)
    p.add_argument('--voz'); p.add_argument('--so', help='so estas partes, separadas por virgula (ex.: hook)')
    p.add_argument('--vozes', help='dialogo: uma voz por personagem, ex.: voce=ID1,ia=ID2 (usa o campo quem dos blocos)')
    p = cmd('audio', 'importa um audio pronto (inteiro ou de uma parte)'); p.add_argument('projeto'); p.add_argument('arquivo'); p.add_argument('--parte', choices=['hook', 'body', 'cta'])
    p = cmd('sincronizar', 'calcula o tempo de cada bloco e palavra'); p.add_argument('projeto'); p.add_argument('--estimar', action='store_true', help='previa sem voz')
    p.add_argument('--palavras', help='JSON de tempos por palavra feito por outra ferramenta')
    p = cmd('quadros', 'fotos de conferencia sem renderizar o video'); p.add_argument('projeto'); p.add_argument('--tempos', help='ex.: 1.5,4,9'); p.add_argument('--formato')
    p = cmd('render', 'renderiza o video'); p.add_argument('projeto'); p.add_argument('--formato'); p.add_argument('--rascunho', action='store_true')
    p.add_argument('--trilha'); p.add_argument('--sfx', action='store_true'); p.add_argument('--saida'); p.add_argument('--sem-legenda', action='store_true'); p.add_argument('--com-legenda', action='store_true')
    p = cmd('preparar', 'instala e confere os motores de animacao (three.js, Playwright, GSAP, navegador)'); p.add_argument('--gl', choices=['swiftshader'], help='WebGL por software, para maquina sem placa de video')
    p = cmd('rapido', 'constroi um clipe de um estilo rapido (graph, low-poly, minecraft, kurzgesagt, dan-koe, map-route, breakdown, minimalistic-graphics)')
    p.add_argument('projeto'); p.add_argument('estilo'); p.add_argument('--spec'); p.add_argument('--fotos', help='so fotos nesses segundos, ex.: 1.5,3')
    p = cmd('estudio', 'abre o estudio de um motor (palito, cartoon3d, desenho, sobmedida) com roteiro, voz e tempos do projeto'); p.add_argument('projeto'); p.add_argument('motor'); p.add_argument('--formato', help='so para sobmedida: um formato ja salvo')
    p = cmd('estudar', 'mede um video de referencia para recriar o formato dele (planos, quadros, paleta, ritmo)'); p.add_argument('projeto'); p.add_argument('arquivo')
    p = cmd('comparar', 'poe a referencia e o nosso quadro lado a lado'); p.add_argument('projeto'); p.add_argument('motor'); p.add_argument('--ref', required=True, help='segundos na referencia, ex.: 1.5,8'); p.add_argument('--nosso', help='segundos no nosso video (padrao: os mesmos)')
    p = cmd('salvar-formato', 'guarda o estudio sob medida como formato reutilizavel'); p.add_argument('projeto'); p.add_argument('nome')
    p = cmd('estudio-sinc', 'atualiza roteiro, voz e tempos dentro do estudio'); p.add_argument('projeto'); p.add_argument('motor')
    p = cmd('estudio-fotos', 'fotos do filme do estudio nos segundos pedidos'); p.add_argument('projeto'); p.add_argument('motor'); p.add_argument('tempos'); p.add_argument('--comp')
    p = cmd('estudio-render', 'renderiza o filme do estudio e junta com a voz'); p.add_argument('projeto'); p.add_argument('motor'); p.add_argument('--comp'); p.add_argument('--trilha')
    p = cmd('som', 'efeitos sonoros (sons.json) + voz + trilha -> saida/mix.wav em -14 LUFS'); p.add_argument('projeto'); p.add_argument('--trilha'); p.add_argument('--auto', action='store_true', help='cria um sons.json inicial')
    cmd('sons', 'lista os efeitos sonoros disponiveis')
    p = cmd('motor', 'motores extras: listar, instalar (baixa do repositorio de origem) ou ver onde esta'); p.add_argument('acao', choices=['listar', 'instalar', 'onde']); p.add_argument('nome', nargs='?')
    p = cmd('importar-video', 'registra no projeto um MP4 feito por um motor extra'); p.add_argument('projeto'); p.add_argument('arquivo')
    p = cmd('srt', 'exporta a legenda do projeto em .srt'); p.add_argument('projeto')
    a = ap.parse_args()
    if not a.cmd:
        ap.print_help()
        return 0
    try:
        if a.cmd == 'doutor':
            return doutor(a)
        if a.cmd == 'formatos':
            return formatos(a)
        if a.cmd == 'galeria':
            render.galeria(a.destino); return 0
        if a.cmd == 'sons':
            som.lista(); return 0
        if a.cmd == 'motor':
            extras.comando(a.acao, a.nome); return 0
        if a.cmd == 'preparar':
            anim.preparar(a.gl); return 0
        if a.cmd == 'novo':
            projeto.novo(a.nome, a.modo); return 0
        if a.cmd == 'lista':
            projeto.lista(); return 0
        if a.cmd == 'vozes':
            voz.vozes(projeto.achar(a.projeto) if a.projeto else None, a.busca); return 0
        pasta = projeto.achar(a.projeto)
        if a.cmd == 'status':
            projeto.status(pasta)
        elif a.cmd == 'validar':
            erros, _ = projeto.validar(pasta)
            if not erros:
                projeto.roteiro_md(pasta)
            return 1 if erros else 0
        elif a.cmd == 'roteiro-md':
            projeto.roteiro_md(pasta)
        elif a.cmd == 'aprovar':
            projeto.aprovar(pasta)
        elif a.cmd == 'concluir':
            projeto.concluir(pasta)
        elif a.cmd == 'variacao':
            projeto.variacao(pasta, a.eixo)
        elif a.cmd == 'custo':
            voz.custo(pasta)
        elif a.cmd == 'colar':
            voz.colar(pasta)
        elif a.cmd == 'exportar':
            voz.exportar(pasta)
        elif a.cmd == 'voz':
            voz.gerar(pasta, a.opcao, a.voz, a.so.split(',') if a.so else None, dict(x.split('=', 1) for x in a.vozes.split(',')) if a.vozes else None)
            projeto.registrar(pasta, f'voz gerada ({a.opcao}{", so " + a.so if a.so else ""})')
        elif a.cmd == 'audio':
            voz.importar(pasta, a.arquivo, a.parte)
            projeto.registrar(pasta, f'audio importado ({a.parte or "inteiro"})')
        elif a.cmd == 'sincronizar':
            voz.sincronizar(pasta, a.estimar, a.palavras)
        elif a.cmd == 'referencia':
            ref.analisar(pasta, a.arquivo)
        elif a.cmd == 'estilo':
            ref.gravar_estilo(pasta, ref.analisar(pasta, a.arquivo, so_estilo=True))
        elif a.cmd == 'rapido':
            anim.rapido(pasta, a.estilo, a.spec, a.fotos)
        elif a.cmd == 'estudio':
            anim.estudio_abrir(pasta, a.motor, a.formato)
        elif a.cmd == 'som':
            som.mixar(pasta, a.trilha, a.auto)
        elif a.cmd == 'importar-video':
            extras.importar_video(pasta, a.arquivo)
        elif a.cmd == 'srt':
            extras.srt(pasta)
        elif a.cmd == 'estudar':
            ref.estudar(pasta, a.arquivo)
        elif a.cmd == 'comparar':
            ref.comparar(pasta, a.motor, a.ref, a.nosso)
        elif a.cmd == 'salvar-formato':
            anim.salvar_formato(pasta, a.nome)
        elif a.cmd == 'estudio-sinc':
            anim.estudio_sinc(pasta, a.motor)
        elif a.cmd == 'estudio-fotos':
            anim.estudio_fotos(pasta, a.motor, a.tempos, a.comp)
        elif a.cmd == 'estudio-render':
            anim.estudio_render(pasta, a.motor, a.comp, a.trilha)
            projeto.registrar(pasta, f'render de estudio ({a.motor})')
        elif a.cmd == 'quadros':
            render.quadros(pasta, [float(x) for x in a.tempos.split(',')] if a.tempos else None, a.formato)
        elif a.cmd == 'render':
            erros, _ = projeto.validar(pasta, quieto=True)
            if erros:
                raise Erro('o roteiro tem erros; rode  nex.py validar <projeto>  e corrija:\n  ' + '\n  '.join(erros))
            leg = False if a.sem_legenda else True if a.com_legenda else None
            render.renderizar(pasta, a.formato, a.rascunho, a.trilha, a.sfx, a.saida, leg)
            projeto.registrar(pasta, f'render ({a.formato or "formato do roteiro"}{", rascunho" if a.rascunho else ""})')
        elif a.cmd == 'qa':
            return 0 if render.conferir(pasta, a.arquivo) else 2
        return 0
    except Erro as e:
        sair_com_erro(e)
    except KeyboardInterrupt:
        sair_com_erro('interrompido')


if __name__ == '__main__':
    sys.exit(main())

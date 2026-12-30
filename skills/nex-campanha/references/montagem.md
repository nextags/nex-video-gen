# Pasta da campanha e `campanha.json`

```
campanha-<nome>/
  campanha.json
  hooks/H01.mp4   (H01.srt opcional)
  bodies/B01.mp4
  ctas/C01.mp4
  pecas-prontas/  (do motor: cada peça padronizada uma vez; para mudar uma peça, mude o arquivo em hooks/, bodies/ ou ctas/)
  anuncios/       H01_B01_C01-1a2b3c4d.mp4
  campanha.csv
```

```json
{
  "nome": "brotinho",
  "largura": 1080, "altura": 1920, "fps": 30,
  "hooks": [
    {"id": "H01", "familia": "cena do dia a dia", "texto": "..."},
    {"id": "H02", "familia": "cena do dia a dia", "texto": "...", "fora": "não passou na revisão"}
  ],
  "bodies": [{"id": "B01", "texto": "..."}],
  "ctas": [{"id": "C01", "texto": "..."}],
  "nao_encaixa": [["H03", "B02", "o body repete a frase do hook"]]
}
```

- Os ids são a letra e dois ou três dígitos. Arquivo sem entrada no JSON também conta (`hooks/H07.mp4` vira `H07`). `arquivo` aponta para outro lugar, inclusive peças de outra campanha; nesse id o `--cortar` recusa, porque a montagem continuaria com o arquivo apontado.
- Peça listada sem arquivo aparece no `--plano` como "falta produzir".
- `nao_encaixa` aceita qualquer par (hook e body, body e CTA, hook e CTA). O par vale mesmo sem motivo escrito. `fora` também: para a peça voltar, apague o campo.
- `"aparar": false` numa peça mantém o começo ou fim mudo de propósito (ex.: abertura só visual).
- `margem_silencio` (padrão 0,08 s) é o respiro deixado em cada ponta.

## Peças do motor

O projeto usa corte seco (`{"transicao": "corte"}` no `estilo.json`) e sai sem barra de progresso, porque será emendado:

```bash
nex render <projeto> --sem-barra                         # em estúdio: nex estudio-render <projeto> <motor>
nex campanha <pasta> --cortar <projeto> --pecas H01,B01,C01
nex variacao <projeto> hook                              # outro hook: edite o roteiro.json da pasta nova
nex aprovar <variação>                                   # só com o sim do usuário para o texto novo
nex voz <variação> --opcao <id> --so hook                # mostra o preço e o código
nex voz <variação> --opcao <id> --so hook --pagar <código> && nex sincronizar <variação>
nex amostra <variação> --sem-barra                       # confira em tiras; o usuário aprova o primeiro de cada família
nex aprovar <variação> amostra                           # só com o sim dele
nex render <variação> --sem-barra
nex campanha <pasta> --cortar <variação> --pecas H02,-,-
```

- **Aprovação:** cada projeto tem o próprio portão. Se o usuário disser que o piloto basta para todas as peças do mesmo visual, use `--sem-amostra` nas variações.
- **Voz:** a variação paga só a parte de `--so`, com a voz do original. Fala já paga é reaproveitada: o registro fica em `pagos/`, que não se apaga. Outra tomada da mesma fala, só com `--so hook --reenviar`: outro preço, outro código. Voz gravada: em vez de `voz`, `nex audio <variação> <arquivo> --parte hook`.
- **Corte:** exige tempos de verdade (ElevenLabs ou `faster-whisper` instalado) e a mesma voz na sincronização e no render. Trocou a gravação, sincronize e renderize de novo. O som corta na pausa da fala (mínimo 60 ms) e a imagem na troca de cena; se recusar, siga a mensagem.
- **Body ou CTA novo:** igual, com `nex variacao <projeto> body` (ou `cta`) e `--so body` (ou `cta`). Quando a lista começa com `-`, use o `=`: `--pecas=-,B02,-` e `--pecas=-,-,C02`.
- Peça ou `.srt` existente só com `--substituir`; id que aponta para outro lugar no `campanha.json` (`arquivo`) é recusado.

## Versão no nome

O final do nome (`-1a2b3c4d`) é a assinatura de tudo que entrou no anúncio: os três arquivos, o corte (`aparar`, `margem_silencio`), tamanho, fps e as legendas. Mudou qualquer um, o próximo `--montar` cria outro arquivo ao lado do antigo. Voltou ao que era, volta a valer o arquivo antigo. As versões anteriores podem ser apagadas quando não servirem mais; `campanha <pasta> --atual` mostra quais valem. O motor anota a soma de cada vídeo que monta: outro vídeo com o mesmo nome fica fora da lista e da conta, com aviso.

## Legenda

Se o anúncio leva legenda, ela vai queimada em cada peça (`--com-legenda` no render de texto): fica contínua na junção. Com um `.srt` ao lado de cada peça, cada anúncio ganha um `.srt` único, com os tempos corrigidos.

## Leitura do resultado

Uma linha do `campanha.csv` é uma medição de um arquivo, com o nome completo dele em `anuncio` (a coluna `periodo` é livre). Linhas do mesmo anúncio se somam:

- `gasto`, `impressoes`, `cliques` e `vendas` são contagens: somam direto. Por isso cada linha leva só o período dela. Se o relatório é acumulado desde o começo, troque os números da linha em vez de criar outra.
- `retencao_3s` é taxa e não se soma: cada linha vira pessoas (taxa x impressões da própria linha), as pessoas somam e a conta final divide pelas impressões. 40% em 3000 e 20% em 1000 dão 35%, não 60% nem 30%. Preencha `impressoes` na mesma linha, senão a retenção dela não entra. Aceita `38`, `38%` ou a fração `0,38`.
- Campo em branco fica fora daquela conta: branco não é zero.

Os números são somados por peça em todos os anúncios vigentes em que ela aparece. Mínimos padrão: 1000 impressões (hook e body) e 100 cliques (CTA), ajustáveis com `--min-impressoes` e `--min-cliques`. Só há "melhor" quando a diferença para a segunda passa de 10% e não cabe no acaso para aquele tanto de gente. Continua sendo tendência: a verba é distribuída de forma desigual.

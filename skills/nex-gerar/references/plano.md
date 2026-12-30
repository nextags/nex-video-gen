# O plano: `<projeto>/plano-geracao.json`

```json
{
  "provedor": "openrouter",
  "proporcao": "9:16",
  "itens": [
    {"id": "personagem", "oque": "a apresentadora, de frente", "tipo": "imagem", "modelo": "bytedance-seed/seedream-4.5",
     "prompt": "mulher de 30 anos, cabelo preso, camiseta branca, de frente, cozinha clara, luz da manhã, lente 50 mm"},
    {"id": "cena1", "oque": "ela abre a caixa na cozinha", "tipo": "video", "modelo": "google/veo-3.1",
     "duracao": 4, "resolucao": "720p", "som": true,
     "prompt": "a mulher abre a caixa de papelão devagar e sorri, câmera parada na altura do peito, luz da manhã",
     "anexos": [{"arquivo": "geracao/0001-personagem/resultado.png", "papel": "inicial"},
                {"arquivo": "midia/produto.jpg", "papel": "referencia"}]}
  ]
}
```

Comece só com `personagem`. `cena1` entra depois que a imagem existir e for aprovada, com a foto do produto já em `midia/`. Os modelos são exemplos da documentação do OpenRouter e mudam: se o `ver` não achar um deles, escolha outro no catálogo abaixo.

| Campo | Para quê |
|---|---|
| `id`, `tipo`, `prompt` | obrigatórios. O `id` vira nome de pasta; `tipo` é `imagem` ou `video` |
| `provedor`, `modelo` | só para API: `openrouter`, `fal`, `higgsfield` ou `google`. O do item vale sobre o do plano |
| `duracao` | segundos inteiros, obrigatória em vídeo |
| `proporcao`, `resolucao`, `som` | sem eles: `9:16`, e o padrão do modelo |
| `anexos` | foto, vídeo ou áudio de dentro do projeto; `papel`: `referencia` (quantas quiser), `inicial` ou `final` (uma de cada). OpenRouter e Google: só foto |
| `parametros` | extras do modelo, de uma lista curta (`seed`, `negative_prompt`...). O comando diz quais aceita |
| `preco_usd` + `fonte_preco` | preço **total** desta geração e o `https` da página oficial, quando não dá para calcular. Por segundo? Multiplique pela duração |
| `pessoa_real`, `autorizacao` | juntos, quando há pessoa de verdade: quem autorizou e quando |
| `oque`, `onde`, `conferir`, `se_errar` | textos do `GERAR.md`; `onde` e `conferir` são listas |
| `cena`, `reaproveita` | anotações suas: a cena do roteiro e em quantos vídeos se usa |

## Modelos e preços (leia na hora)

| Provedor | Onde ver | Preço no `ver` |
|---|---|---|
| OpenRouter | `https://openrouter.ai/api/v1/videos/models` e `/images/models`, sem chave | do catálogo; modelo cobrado por token pede `preco_usd` |
| fal | página do modelo em fal.ai (`modelo` é o caminho, ex.: `fal-ai/.../image-to-video`) | estimativa do fal, com chave |
| Higgsfield | `https://docs.higgsfield.ai/docs/llms.txt` (`modelo` é o caminho do endpoint) | estimativa do Higgsfield, com chave |
| Google | documentação e preços da API Gemini em ai.google.dev | sempre `preco_usd` |

Conta com chave própria do fornecedor (BYOK): ele cobra por fora, então conta a estimativa.

**Campos do fal e do Higgsfield.** O anexo vai como `image_url` (inicial), `end_image_url` (final) ou `image_urls` (referências). Se a página do modelo pede outro nome, ponha `"campo": "nome_certo"` no anexo. Se pede a duração como texto, `"duracao_texto": true` no item.

**Google.** Não há campo de som nem de papel do anexo: diga no prompt como é o som e o que fazer com cada imagem.

## Prompt que funciona

Nesta ordem: **sujeito** (quem ou o quê, idade, roupa, material) · **ação** (uma por cena, com começo e fim) · **câmera** (distância, ângulo, movimento) · **luz** · **lente** · **fundo** · **não pode mudar** (rosto, roupa, rótulo, cor do produto). Texto na tela, legenda e logotipo entram na edição, nunca no prompt. Fala vai entre aspas, com o idioma ("fala em português do Brasil").

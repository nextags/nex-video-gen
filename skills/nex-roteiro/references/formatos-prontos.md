# Roteiro para dialogo-3d e nanquim (consulta)

Nestes formatos o filme sai inteiro do `roteiro.json`: a qualidade se decide aqui. Campos de cada bloco: `formatos/sob-medida/<formato>/FORMATO.md`. Modelos para ver os campos preenchidos: `exemplos/dialogo-3d/roteiro.json` e `exemplos/nanquim/roteiro.json`. Use a estrutura dos campos, não a história deles.

Adapte a cena ao que o formato faz e diga ao usuário o que se perde: os dois trocam de plano a cada bloco, então o mundo contínuo tem de vir do enredo. Decida o que atravessa o filme (um objeto, uma intenção, uma pergunta) e faça cada bloco mudar o estado dele.

## dialogo-3d (você pergunta, a IA responde)

- A pessoa fala como gente, com a desconfiança que o público tem. A IA responde claro, sem jargão e sem vender, e não faz monólogo.
- A conversa muda de lugar: quem começa desconfiado termina decidindo. `emocao` acompanha essa mudança; tudo em `neutro` é vídeo morto.
- `painel` só quando a fala tem algo que se vê melhor do que se ouve. Até 4 itens; cada item contém uma palavra dita, que dispara a entrada dele.
- `selos` até 3 palavras; `capitulos` de 1 ou 2 palavras.
- `personagens`: nome, cabelo e roupa parecidos com a persona; robô na cor da marca.

## nanquim (história em tinta)

- Texto de ensaio, com imagem concreta: "aluguel, fornecedor, conta de luz" rende desenho; "os custos são muitos" não rende nada.
- Um bloco é um plano e pode levar mais de uma frase. O validador avisa quando dois blocos seguidos têm o mesmo `tipo`.
- A personagem carrega a história: mude a pose quando algo mudou para ela, não por variedade.
- Em `objetos` e `icones`, use ícones que existem (lista no FORMATO.md) e faça a fala dizer o rótulo.
- O vermelho (`destaque`) fica na palavra que carrega o sentido. `numero` precisa de fonte.

Ficou fraco? Conserte nesta ordem: o roteiro (fala, `emocao`, `painel`, `tipo`), os dados do formato (cores, nomes, pose) e só então o código em `estudio/sobmedida/web/`. Melhoria que serve a todo vídeo volta com `nex salvar-formato`.

`nex validar <projeto>` acusa bloco sem `quem` ou sem `tipo`, fala longa e painel cheio.

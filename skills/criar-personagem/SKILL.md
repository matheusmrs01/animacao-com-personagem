---
name: criar-personagem
description: Cria um personagem novo para os vídeos animados 2D do estúdio, sempre no mesmo estilo flat do João (cabeça de quadrado arredondado, olhos de ponto, sombra suave). Faz perguntas, mostra grades de variações e paletas pra escolher e gera a folha final. Use quando o usuário pedir pra criar, desenhar ou definir um personagem/mascote/apresentador para animação, ou quando a skill criar-video precisar de um personagem que ainda não existe.
---

# Criar personagem

Todo personagem do estúdio é desenhado pelo mesmo motor (`estudio/personagem.py`). **Nunca invente outro estilo
de desenho**: as escolhas mudam só proporções, cabelo, roupa, pernas, acessórios, estampa e cores. O resultado é
salvo em `personagens/<id>/` no projeto do usuário (`personagem.json` + `folha.png`).

## Como rodar os comandos
Rode sempre a partir da pasta do projeto do usuário:
```
python "${CLAUDE_PLUGIN_ROOT}/estudio/cli.py" <comando> ...
```
(Se `CLAUDE_PLUGIN_ROOT` não existir, use o caminho da pasta do plugin; dentro do próprio repositório,
`python -m estudio.cli <comando>`.) `listar` mostra todas as opções válidas.
Precisa de Python com `pycairo numpy pillow` e de `ffmpeg`.

## Passo a passo (rodadas curtas, sempre mostrando imagem)
1. **Perguntas** (use AskUserQuestion quando fizer sentido; no máximo 4 por vez):
   nome, idade, o que faz / personalidade, e qualquer coisa que já imagine da aparência (cabelo, roupa, cores,
   acessório). Se o usuário não souber, ofereça escolhas.
2. **Grade de formas** (4 a 6 opções no estilo do João). Escreva um `opcoes.json` temporário e rode
   `grade opcoes.json <saida.png>`. Varie **corpo** (alto/baixinho/largo), **cabeça** (mais quadrada ou mais
   redonda), **cabelo**, **roupa** e **pernas**, coerentes com as respostas. Leia a imagem, confira que está boa e
   mostre ao usuário. Ele escolhe, mistura ("a B com o cabelo da D") ou pede ajustes. Repita se preciso.
3. **Grade de paletas** (3 a 4 opções) com a forma escolhida. Cada paleta tem uma **cor de assinatura**
   (`acento`/`assinatura`) que aparece no fone, tênis e estampa. Varie também o tom de pele se o usuário não definiu.
4. **Acessórios e estampa**: fone com microfone, fone, óculos, brinco; estampa controle/estrela/coração/raio/nenhuma.
   Pode entrar na mesma grade das paletas.
5. **Voz** (opcional): pergunte se quer uma voz específica da ElevenLabs (`vozes` lista as da conta;
   `voz-teste <voice_id> "<frase>"` gera um teste curto). Sem resposta, fica a voz padrão do estúdio.
6. **Salvar e folha final**: grave `personagens/<id>/personagem.json` e rode `folha <id>`. Mostre a
   `folha.png` (poses, cores, expressões, bocas, mãos, sentado). Ajuste até aprovar.

`<id>`: minúsculo, sem acento nem espaço (ex.: `ana`, `dona-lucia`).

## Formato do `opcoes.json` (grade)
```json
{ "titulo": "Ana · formas", "subtitulo": "todas no estilo do João", "base": "joao",
  "itens": [
    {"rotulo": "A · alta, cabelo longo", "mudancas": {"cabelo": "longo", "roupa": "camiseta",
      "corpo": {"perna": 260, "ombro": 110}}},
    {"rotulo": "B · coque, avental", "mudancas": {"cabelo": "coque", "roupa": "avental", "acessorios": []}}
  ] }
```
`base` pode ser um id de personagem ou uma spec inteira. `mudancas` mescla com a base (dicionários são mesclados).

## Formato do `personagem.json`
```json
{ "nome": "Ana", "idade": 30, "descricao": "Cozinheira animada, dona de um canal de receitas.",
  "voz": null,
  "corpo": {"cabeca": [105, 110], "canto_cabeca": 0.5, "perna": 240, "tronco": 235,
            "ombro": 120, "quadril": 100, "braco": 50},
  "cabelo": "coque", "roupa": "avental", "pernas": "calca",
  "acessorios": ["brinco"], "estampa": null,
  "cores": {"pele": "#c98a5a", "cabelo": "#2a1d18", "roupa": "#36c98a", "roupa_detalhe": "#2bb57a",
            "calca": "#34405e", "sapato": "#f5f5fa", "acento": "#ff8a65", "assinatura": "#ff8a65",
            "estampa": "#ffffff", "avental": "#ffffff"} }
```
Faixas que mantêm o estilo (não saia delas):
| campo | faixa | efeito |
|---|---|---|
| `cabeca` [rx, ry] | 90–125, 95–125 | tamanho da cabeça (o João é 105×110) |
| `canto_cabeca` | 0.3–0.6 | 0.3 = mais quadrada, 0.6 = mais redonda |
| `perna` | 180–300 | altura das pernas |
| `tronco` | 200–260 | altura do tronco |
| `ombro` / `quadril` | 95–140 / 75–120 | largura |
| `braco` | 38–58 | grossura dos braços |

Valores válidos: cabelo `cacheado, volumoso, baguncado, liso, reto, longo, coque, rabo, careca, bone, capuz, ombros`;
roupa `moletom, camiseta, camisa, avental, jaleco, vestido, tunica`; pernas `calca, bermuda, saia`;
acessórios `fone_mic, fone, oculos, brinco, barba, barba_curta, manto, veu`; estampa `controle, estrela, coracao, raio`
ou `null`; `calcado` `tenis, sandalia, descalco` (padrão: `sandalia` com túnica e `tenis` com as outras roupas).
Cores: `roupa_detalhe` é um tom um pouco mais escuro da `roupa`; `acento` colore fone/boné/brinco;
`assinatura` colore a listra do tênis; `avental` só vale com roupa avental.

**Personagens de época (bíblicos, históricos):** `roupa: "tunica"` vai até o tornozelo, com listras e barra na cor
`roupa_detalhe` e cinto de pano na cor `faixa`. `manto` passa pelo ombro na diagonal e cai atrás do corpo (cor `manto`).
`veu` cobre o cabelo e cai atrás dos ombros (cor `veu`). `barba` é cheia e `barba_curta` é rente; a cor vem de `barba`
e, se faltar, é a do `cabelo`. Com barba, o motor deixa uma área de pele em volta da boca pra boca continuar legível
na fala. Com `sandalia`, a cor `sapato` pinta a sola e as tiras. Proporções de adulto: `perna` 240–270 e `tronco` 230–255.

`"expressao_padrao"` (ex.: `"sereno"`) define a expressão usada quando a cena não diz nenhuma (padrão `feliz`).
`sereno` tem sobrancelhas retas e um sorriso leve, bom para personagens calmos. A folha mostra a expressão padrão primeiro.

## Dicas
- Contraste: a roupa deve se destacar do ambiente onde o personagem vai aparecer.
- Pele: ofereça tons variados (ex.: `#f2c39c`, `#e8a87c`, `#c98a5a`, `#9c6440`, `#6e4630`).
- Sempre olhe as imagens geradas antes de mostrar; se algo saiu estranho (cabelo cobrindo olho, cores sem
  contraste), ajuste antes.

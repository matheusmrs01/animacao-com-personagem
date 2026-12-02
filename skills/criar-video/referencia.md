# Referência do `video.json`

## Topo
| campo | o que é |
|---|---|
| `titulo` | nome do vídeo (só informativo) |
| `elenco` | `{"joao": {"voz": null}, "ana": {"voz": "<voice_id>"}}` ou lista `["joao", "ana"]` |
| `legendas` | `true` (padrão) / `false` |
| `legenda_y` | altura das legendas (padrão 1660) |
| `cor_transicao` | cor da faixa entre cenas (padrão `#ff8a65`) |
| `trilha` | `"auto"` (padrão: trilha gerada pelo código, sem licença), `"nenhuma"` ou caminho de um MP3/WAV (relativo à pasta do vídeo; repete em loop) |
| `volume_trilha` | padrão `0.45`. A trilha abaixa sozinha quando alguém fala e sobe nas pausas |
| `bpm` | ritmo da trilha automática (padrão 100) |
| `sons` | `true` (padrão) / `false`: efeitos sonoros automáticos |
| `cenas` | lista de cenas (abaixo) |

## Cena
| campo | o que é |
|---|---|
| `id` | nome curto |
| `ambiente` | id em `ambientes/` |
| `plano` | `"frontal"` (padrão), `"sentado_pc"` (precisa de `mesa_pc`) ou lista com troca: `[{"tipo": "sentado_pc", "ate": 1.0}, {"tipo": "frontal"}]` |
| `em_cena` | `{"joao": "centro"}` ou `{"joao": {"x": "esquerda", "expressao": "feliz", "segurando": "celular"}}`. `x`: nome em `posicoes` do ambiente, âncora ou número |
| `fala` | `{"quem": "joao", "texto": "..."}` (ou só o texto: fala o primeiro do elenco). Sem fala: cena muda com `duracao_min` |
| `acoes` | lista de ações (abaixo) |
| `efeitos` | lista de efeitos (abaixo) |
| `cards` | lista de cards (abaixo) |
| `camera` | lista de movimentos `{"zoom": 1.2, "foco": "monitor" | "joao" | [x, y], "em"/"na_palavra": ..., "dur": 0.6}` |
| `cortes` | cortes de câmera (abaixo) |
| `sons` | efeitos sonoros extras: `[{"tipo": "ding", "na_palavra": "pronto", "volume": 0.5}]` (abaixo) |
| `camera_fixa` | `true` desliga o empurrão sutil automático |
| `enfase` | palavras que fazem a tela tremer: `["inteirinho"]` |
| `tela` | conteúdo do monitor: `"chat"`, `"codigo"`, `"video"` (passa o personagem acenando), `"apagada"` |
| `escala`, `pe_y` | tamanho e altura dos pés (padrão 1.3 com 1 personagem, 1.05 com 2, 0.9 com 3) |
| `pausa_antes`, `pausa_depois`, `duracao_min` | ritmo (padrões 0.2 / 0.2 / 1.2 s) |
| `legendas`, `legenda_y` | por cena |

## Tempo (vale pra ações, efeitos, cards e câmera)
- `"em": 0.8` → segundos desde o início da cena.
- `"na_palavra": "inteirinho"` → começo da palavra na fala (sem acento/pontuação, por prefixo). `"atraso": 0.1` soma.
- Fim: `"ate": 1.5` | `"ate": "palavra"` | `"ate": "fim"` | `"dur": 0.6`. Sem fim, a pose fica até o fim da cena.

## Ações (`{"quem": "joao", "tipo": ..., tempo, ...}`)
| tipo | parâmetros | o que faz |
|---|---|---|
| `andar_ate` | `alvo` (posição, âncora, x ou outro personagem), `dur`, `distancia` | anda até lá (passos + braços balançando) |
| `pular_entrada` | — | cai de um pulo, achata no chão (tremida), braços pra cima |
| `comemorar_pulo` | — | pula de alegria com os braços pra cima |
| `comemorar` | `expressao` | braços pra cima sem pular |
| `acenar` | `ate` | acena com a mão direita |
| `contar` | `n` (1–4) | mostra n dedos |
| `joinha`, `apontar_si` | — | joinha / polegar apontando pro próprio peito |
| `apontar` | `alvo` (âncora ou personagem) | braço mira o alvo e aponta |
| `tocar` | `alvo` | estica o braço até o alvo, brilho no toque |
| `bater_tecla` | `alvo` (padrão `teclado`) | levanta o braço e bate: tela pisca e tudo treme |
| `pegar` | `objeto` (hoje: `celular`), `depois`: `celular` (perto da boca) / `mostra` | pega da mesa |
| `mostrar` | — | mostra o celular na frente do peito |
| `entregar` | `para`, `objeto` | entrega o objeto pro outro personagem |
| `high_five` | `com` | os dois batem a mão no alto (estrelas + tremida) |
| `olhar` | `alvo` (âncora, personagem ou `camera`) | olhos viram pro alvo |
| `expressao` | `nome`: feliz, surpreso, piscadinha, concentrado, orgulhoso, triste, bravo, falando | troca a cara |
| `pose` | `braco` (ver `listar`), `lado`: direita/esquerda | pose livre do braço |

Automático: quem fala balança ao falar e a boca segue a voz; quem escuta olha pro falante e acena de leve com
a cabeça; todos piscam e balançam de leve quando de pé. Todo gesto de braço **recua antes**, **passa do ponto e
assenta**; o corpo balança junto, a cabeça vem atrasada e o cabelo mais ainda; antes de pular ele agacha.
Os gestos começam ~0,1 s antes da palavra pra "bater" nela.

## Cortes de câmera (`"cortes": [...]`)
`{"plano": "aberto" | "medio" | "close" | "detalhe", "foco": "joao" | âncora | [x, y], tempo, "trans": "seco" | "rapido"}`
- `aberto` = cenário inteiro; `medio` = da cintura pra cima; `close` = rosto; `detalhe` = uma âncora de perto.
- `foco` padrão: quem fala. O enquadramento segue o personagem se ele andar e nunca mostra fora do cenário.
- `trans: "rapido"` = zoom rápido (0,18 s, com whoosh) em vez de corte seco. `zoom` troca o zoom do plano.
- Combina com `camera` (o movimento seguinte parte do plano atual).
- Ritmo bom: um corte a cada 2–3 s; close na palavra mais forte da fala.
- **Cuidado**: deixe em `aberto` enquanto rolam cards que saem de objetos do cenário (`lista` com `de_ancora`,
  `moldura`, pulo de entrada) e não dê close quando um card grande ocupa o lado do rosto.

## Som (automático)
Trilha + efeitos sonoros sintetizados, sem arquivos. Saem sozinhos: transição (whoosh), pulo (whoosh + impacto),
`comemorar_pulo` (boing), `bater_tecla` (tecla), `tocar`/`pegar` (pop), `high_five` (palmas), `apontar`/`joinha`
(swish), cards (pop, inclusive cada item da lista), `botao_seguir` (clique + ding), `flash`, `zoom_punch`, `glitch`,
`estrelas`/`confete` (brilho), `enfase` (impacto leve), corte `rapido` (whoosh).
Sons pra `"sons"` da cena: `whoosh`, `whoosh_curto`, `swish`, `pop`, `click`, `tecla`, `ding`, `brilho`, `impacto`,
`boing`, `palmas`, `glitch`.

## Efeitos (`{"tipo": ..., tempo}`)
`flash`, `glitch` (`dur`), `zoom_punch` (`forca`), `zoom_entrada` (zoom rápido pra trocar de plano),
`impacto` (`forca`, tremida), `estrelas` (`pontos`), `confete` (`x`, `y`), `onda_audio` (painel REC com barras
que seguem a voz; `ate`), `escurecer` (`alfa`).

## Cards (`{"tipo": ..., tempo}`)
| tipo | campos |
|---|---|
| `titulo` | `linhas` (1–3), `cores`, `tamanhos`, `y`, `rot` |
| `badge` | `numero` (vira "PASSO N") ou `rotulo`, `texto`, `cor` |
| `selo` | `texto`, `cor`, `x`, `y`, `rot` |
| `chip` | `texto`, `x`, `y`, `cor` |
| `check` | `x`, `y` |
| `chat` | `mensagem`, `resposta` (título do card de resposta; `""` tira), `de_tela` (sai do monitor) |
| `lista` | `titulo`, `itens` [{`rotulo`, `valor`, `na_palavra`}] (até 3), `de_ancora` (ex.: `poster`: o pôster gira e vira o card), `x`, `y`, `cor` |
| `editor` | `personagem`, `de_tela`, `palavras`: {`silhueta`, `cor`, `vivo`, `legenda`} — código + personagem sendo desenhado |
| `moldura` | `de` (personagem que segura o celular), `pose`, `chip`, `check` — celular voa e vira moldura 9:16 |
| `botao_seguir` | `clique` (tempo), `texto`, `texto_depois`, `y` — mãozinha clica, confete |

## Exemplo com dois personagens e dois ambientes
```json
{ "elenco": {"joao": {}, "ana": {"voz": "<voice_id>"}},
  "cenas": [
    { "ambiente": "quarto", "em_cena": {"joao": "centro"},
      "fala": {"quem": "joao", "texto": "Hoje a Ana vai me ensinar a cozinhar!"},
      "acoes": [{"quem": "joao", "tipo": "pular_entrada", "em": 0}],
      "efeitos": [{"tipo": "flash", "em": 0.3}],
      "cards": [{"tipo": "titulo", "linhas": ["AULA DE", "COZINHA"], "em": 0.2}] },
    { "ambiente": "cozinha", "em_cena": {"ana": "direita", "joao": {"x": "esquerda", "expressao": "surpreso"}},
      "fala": {"quem": "ana", "texto": "Primeiro, olha essa panela fervendo!"},
      "acoes": [{"quem": "ana", "tipo": "apontar", "alvo": "panela", "na_palavra": "panela"},
                {"quem": "joao", "tipo": "olhar", "alvo": "panela", "na_palavra": "panela"}],
      "efeitos": [{"tipo": "zoom_punch", "na_palavra": "fervendo"}] } ] }
```

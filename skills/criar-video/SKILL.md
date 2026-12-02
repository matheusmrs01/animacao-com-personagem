---
name: criar-video
description: Cria vídeos animados 2D verticais (Reels/TikTok/Shorts, 1080x1920) com um ou vários personagens, um ou vários cenários, voz por IA da ElevenLabs, legendas palavra a palavra, boca sincronizada e motion. Escreve o roteiro, planeja as cenas, chama as skills criar-personagem e criar-ambiente quando faltar algo, gera quadros de teste e renderiza o MP4. Use quando o usuário pedir um vídeo animado, um Reels/TikTok animado, uma animação com personagem ou "faz um vídeo sobre X".
---

# Criar vídeo

Um vídeo é um arquivo `videos/<slug>/video.json` no projeto do usuário. O motor lê esse arquivo e gera
`videos/<slug>/saida/<slug>.mp4`. O exemplo completo está em `videos/como-fazer-video-com-ia/video.json`
do plugin. Leia `referencia.md` (nesta pasta) para todos os campos, ações, efeitos e cards.

## Como rodar os comandos
Da pasta do projeto do usuário: `python "${CLAUDE_PLUGIN_ROOT}/estudio/cli.py" <comando>` (dentro do repositório:
`python -m estudio.cli <comando>`). Comandos: `listar`, `quadros <slug>`, `custo <slug>`, `capa <slug>`, `render <slug>`,
`vozes`, `voz-teste <voice_id> "<frase>"`. Precisa de `pycairo numpy pillow` e `ffmpeg`.

## Passo a passo
1. **Roteiro.** Tema → 6 a 9 falas curtas (30–45 s no total). Fala 1 é o **gancho** (pergunta ou promessa forte);
   a última é a **chamada pra ação**. Uma ideia por fala. Se tiver vários personagens, decida quem fala cada
   fala (diálogo funciona bem). Mostre o roteiro e ajuste com o usuário.
2. **Elenco e cenários.** Rode `listar`. Pra cada personagem que não existe em `personagens/`, use a skill
   **criar-personagem**. Pra cada cenário que não existe em `ambientes/`, use **criar-ambiente**. João e quarto
   já vêm prontos.
3. **Plano de cenas** — mostre ao usuário uma tabela antes de escrever o JSON:
   | fala | ambiente | quem está em cena | quem fala | ação (com alvo e palavra) | efeito forte | card |
   Regras do estúdio (são o que deixa o vídeo bom):
   - **Ninguém fica parado**: em toda fala o personagem interage com algo do cenário ou com outro personagem
     (anda até, aponta, toca, bate na tecla, pega o objeto, pula, comemora, entrega, high five).
     Quem não está falando também reage (olha pro outro, muda a expressão, gesticula).
   - **Um efeito forte por fala** (flash, glitch, zoom, tremida, estrelas, confete, card saindo do monitor,
     pôster virando card, celular virando moldura...). Sem empilhar vários ao mesmo tempo.
   - **Tudo preso a palavras** (`na_palavra`), não a segundos: a voz real muda o tempo e o vídeo acompanha.
   - **Cortes de câmera** (`cortes`): um a cada 2–3 s, alternando aberto / médio / close; close na palavra mais
     forte. Aberto quando a ação precisa de espaço (pulo, andar, card saindo de objeto do cenário).
   - **Som** já vem automático (trilha que abaixa na fala + efeitos nas ações e cards). Pergunte se o usuário
     tem uma música própria (`trilha`); senão fica a automática.
   - Cards não cobrem o rosto de quem fala por muito tempo; títulos no alto (y≈200), legendas embaixo (y≈1660).
   - Passos numerados ganham `badge` ("PASSO 1"...). Gancho ganha `titulo`. Final ganha `botao_seguir` ou CTA.
   - **Capa** junto com o plano: título curto (~5 palavras, uma `*palavra*` em destaque), personagem com
     expressão e gesto fortes, objeto principal à vista, etiqueta (TUTORIAL, DICA...) e subtítulo com a promessa.
     Tudo entre y 250 e 1680 (o grid do Instagram corta as pontas). Ver "Capa" em `referencia.md`.
4. **Escrever o `video.json`** (formato em `referencia.md`). O texto da fala precisa conter as palavras citadas
   em `na_palavra`.
5. **Quadros de teste**: `quadros <slug>` (não gasta crédito; usa tempos estimados se a voz não existir).
   **Olhe a imagem**: personagem cortado, card em cima do rosto, objeto atrás da cabeça, braço errado → corrija.
   Inclua tempos logo depois de cada corte pra conferir o enquadramento.
   Pode passar tempos específicos: `quadros <slug> 1.2,3.4`. Mostre a grade ao usuário.
   Rode também `capa <slug>` e mostre `saida/capa.png`.
6. **Voz.** `custo <slug>` diz quantos créditos da ElevenLabs faltam gerar (cada fala fica em cache em
   `cache/voz/`; editar uma fala só paga aquela). Informe o custo e confirme antes do render. Voz de cada
   personagem: `elenco.<id>.voz` > `voz` no personagem.json > padrão **Lendario Midias sociais**
   (`4za2kOXGgUd57HRSQ1fn`). A chave vem de `ELEVENLABS_API_KEY` ou do arquivo `.env` do projeto
   (nunca peça a chave no chat nem a escreva em arquivos do vídeo). Sem chave, o vídeo sai mudo com tempos
   estimados — avise o usuário.
7. **Render**: `render <slug>` (ou `render <slug> --sem-voz`). Depois extraia 3–4 quadros do MP4 com ffmpeg e
   confira antes de entregar. Entregue o caminho do MP4 e o da `saida/capa.png` (pra subir como capa no
   Reels/TikTok/Shorts; ela também já vai embutida no MP4 como miniatura).

## Ajustes comuns
- "Ficou parado": acrescente ação com alvo (âncora ou outro personagem) e `olhar`/`expressao` em quem escuta.
- "Muito rápido/lento": `pausa_antes`/`pausa_depois`/`duracao_min` na cena.
- "Câmera parada / sem ritmo": mais `cortes` (close nas palavras fortes, médio nos gestos).
- "Música alta/baixa": `volume_trilha` (padrão 0.45); `"trilha": "nenhuma"` tira; `"sons": false` tira os efeitos.
- "Boca estranha": confira se a voz foi gerada (a boca segue cada letra do áudio); sem voz ela é estimada.
- Dois personagens: `em_cena` com `esquerda`/`direita`; escala automática 1.05 (ou `escala` na cena).

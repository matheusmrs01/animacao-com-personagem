# Animação com personagem

Estúdio de animação 2D feito **100% em código** (Python + Cairo + ffmpeg) para criar vídeos verticais
(Reels, TikTok, Shorts) com personagens, cenários vivos, **voz por IA** (ElevenLabs), legendas palavra a palavra,
boca sincronizada e motion. Vem como **plugin do Claude Code** com três skills: você conversa e o Claude cria
o personagem, o cenário e o vídeo.

<p align="center">
  <img src="docs/demo.gif" width="240" alt="João pulando da cadeira, apontando pro monitor e cortes pra close">
  &nbsp;&nbsp;
  <img src="docs/dialogo.gif" width="240" alt="João e Ana batendo um high five na cozinha">
</p>

## O que dá pra fazer
- **Criar personagens** no mesmo estilo flat (cabeça de quadrado arredondado, olhos de ponto, sombra suave):
  11 cabelos, 6 roupas, 3 tipos de perna, acessórios, estampas, proporções e cores. Cada um vira uma pasta
  `personagens/<nome>/` com uma folha completa (poses, expressões, bocas, mãos, sentado).
- **Criar ambientes** com objetos que se mexem sozinhos (fita de LED, janela com estrelas ou nuvens, fans RGB,
  vapor da panela, planta, relógio...) e **âncoras** onde os personagens interagem (monitor, pôster, panela...).
- **Criar vídeos** com **vários personagens e vários cenários**: eles andam, pulam, apontam, tocam, batem no
  teclado, pegam e entregam objetos, batem high five. Tudo preso às **palavras da fala**, então o vídeo
  continua sincronizado com a voz real.
- **Voz por IA** com o tempo de cada letra: legendas exatas e boca que segue A, O/U, E/I, M/B/P, F/V.
- **Som completo sem arquivos**: trilha gerada pelo código (ou a sua música) que abaixa sozinha quando alguém fala,
  e efeitos sonoros sintetizados (whoosh, pop, impacto, tecla, palmas, brilho...) disparados pelas próprias ações.
- **Câmera com cortes**: planos aberto, médio e close presos às palavras, com corte seco ou zoom rápido.
- **Movimento com mola**: todo gesto recua antes, passa do ponto e assenta; cabeça e cabelo vêm atrasados.
- **Capa pronta**: thumbnail 1080x1920 com título, destaque e o personagem posando, embutida no MP4.

<p align="center"><img src="personagens/joao/folha.png" width="520" alt="Folha do personagem João"></p>

## Instalação
1. Python 3.10+ e as bibliotecas:
   ```
   pip install pycairo numpy pillow
   ```
2. [ffmpeg](https://ffmpeg.org) no PATH (Windows: `winget install Gyan.FFmpeg`).
3. Fontes (opcional, recomendado): [Archivo Black](https://fonts.google.com/specimen/Archivo+Black) e
   [Poppins](https://fonts.google.com/specimen/Poppins). Sem elas o estúdio usa Segoe UI / DejaVu.
4. No Claude Code:
   ```
   /plugin marketplace add matheusmrs01/animacao-com-personagem
   /plugin install animacao-com-personagem
   ```
5. Voz (opcional): crie uma chave na [ElevenLabs](https://elevenlabs.io) com as permissões
   **Text to Speech: Access** e **Voices: Read**, e coloque num arquivo `.env` na pasta do seu projeto:
   ```
   ELEVENLABS_API_KEY=sua_chave
   ```
   Sem chave o vídeo sai mudo, com tempos estimados.

## Como usar (conversando com o Claude)
- *"Cria um personagem: a Ana, cozinheira de 30 anos, animada"* → skill **criar-personagem** (perguntas,
  grades de opções, folha final).
- *"Cria uma cozinha clara de dia"* → skill **criar-ambiente** (preview com as âncoras marcadas + 2 s de motion).
- *"Faz um Reels do João e da Ana ensinando uma receita"* → skill **criar-video** (roteiro → plano de cenas →
  quadros de teste → custo da voz → render).

## Linha de comando
Rode na pasta do seu projeto (onde ficam `personagens/`, `ambientes/`, `videos/`):
```
python <plugin>/estudio/cli.py listar                      # tudo que existe: personagens, ambientes, ações, props...
python <plugin>/estudio/cli.py folha joao                  # personagens/joao/folha.png
python <plugin>/estudio/cli.py grade opcoes.json saida.png # grade de variações pra escolher
python <plugin>/estudio/cli.py preview-ambiente quarto joao
python <plugin>/estudio/cli.py quadros como-fazer-video-com-ia   # quadros de teste (não gasta crédito)
python <plugin>/estudio/cli.py custo como-fazer-video-com-ia     # créditos de voz que faltam
python <plugin>/estudio/cli.py capa como-fazer-video-com-ia      # videos/<v>/saida/capa.png (não gasta crédito)
python <plugin>/estudio/cli.py render como-fazer-video-com-ia    # videos/<v>/saida/<v>.mp4 (com a capa embutida)
python <plugin>/estudio/cli.py vozes                       # vozes da sua conta ElevenLabs
```
Dentro deste repositório também funciona `python -m estudio.cli <comando>`.

## Como é um vídeo
Um vídeo é um `videos/<slug>/video.json`. Exemplo de uma cena:
```json
{ "ambiente": "cozinha", "em_cena": {"ana": "direita", "joao": "esquerda"},
  "fala": {"quem": "ana", "texto": "Primeiro, olha essa panela fervendo!"},
  "acoes": [{"quem": "ana", "tipo": "apontar", "alvo": "panela", "na_palavra": "olha"},
            {"quem": "joao", "tipo": "expressao", "nome": "surpreso", "na_palavra": "fervendo"}],
  "efeitos": [{"tipo": "zoom_punch", "na_palavra": "fervendo"}] }
```
Referência completa: [`skills/criar-video/referencia.md`](skills/criar-video/referencia.md).
Exemplos prontos: [`videos/como-fazer-video-com-ia`](videos/como-fazer-video-com-ia/video.json) (1 personagem,
8 cenas) e [`videos/aula-de-cozinha`](videos/aula-de-cozinha/video.json) (2 personagens, 2 ambientes).

## Capa
Sem capa, players e redes mostram o 1º quadro do vídeo. O campo `capa` do `video.json` monta uma thumbnail
com o cenário, o personagem posando e o texto por cima:
```json
"capa": { "em_cena": {"joao": {"x": 400, "expressao": "piscadinha", "pose": "joinha"}}, "tela": "video",
          "etiqueta": "TUTORIAL", "titulo": ["DESENHO ANIMADO", "*COM IA*"],
          "subtitulo": "Só conversando com o Claude" }
```
Sai em `saida/capa.png` (pra subir como capa no Reels/TikTok/Shorts) e vai embutida no MP4. Sem o campo, a capa é
o fim da 1ª cena sem legenda. Deixe o importante entre y 250 e 1680: o grid do Instagram corta as pontas.

<p align="center"><img src="docs/capa.jpg" width="240" alt="Capa do vídeo de exemplo: João fazendo joinha e o título DESENHO ANIMADO COM IA"></p>

## Ritmo, legenda, voz e som (0.4.0)
Tudo opcional no `video.json`; sem esses campos o vídeo sai como antes.
- **Cortes automáticos**: `"cortes_auto": true` (ou `{"a_cada": 2.5, "reacao": true}`) troca de plano a cada ~2,5 s,
  sempre no começo de uma palavra: quem fala alterna médio e close, e uma cena longa ganha um plano de reação de
  quem escuta. Uma cena com `cortes` próprios não muda.
- **Legenda de palavra única**: `"legenda_modo": "palavra"` mostra uma palavra grande no meio da tela (as de
  `enfase` saem em amarelo); `"frase_no_alto": true` mostra a frase inteira, pequena, no alto.
- **Selo de referência**: `"selo": "MATEUS 11,28"` numa cena mostra a etiqueta enquanto a fala dura.
- **Volume final**: o áudio sai normalizado em **-14 LUFS** (o padrão das redes). `"lufs": null` desliga.
- **Trilha mais presente**: `trilha_db` (padrão -27) e `abaixar_trilha` (padrão 0.45). A trilha pode ser um
  arquivo na pasta do vídeo ou do projeto (`"trilha": "trilhas/piano.mp3"`) `"trilha_inicio": 24` começa a
  música no segundo 24 (pula uma introdução muito baixa).
- **Som de ambiente**: `"som_ambiente": "vento" | "passaros" | "multidao" | "fogueira" | "noite" | "agua"`
  no vídeo, na cena ou no `ambiente.json` do cenário (`"som"`). Fica por baixo de tudo e acaba com os buracos
  de silêncio. Volume: `volume_ambiente` (padrão 0.5).
- **Voz mais natural**: `"voz_contexto": true` manda junto a fala anterior e a seguinte da mesma pessoa (a entonação
  não "recomeça" a cada frase); `"modelo_voz": "eleven_v3"` e `"ajustes_voz"` (no vídeo, ou `"ajustes"` por
  personagem no elenco). Mudar essas opções gera as falas de novo (gasta crédito); sem elas o cache antigo vale.

## Custo da voz
Cada caractere da fala gasta 1 crédito da ElevenLabs (modelo `eleven_multilingual_v2`). Um vídeo de 40 s tem
uns 480 caracteres. Cada fala fica em cache em `cache/voz/`: refazer o vídeo ou mudar só uma fala não paga de novo
o resto. Voz padrão: **Lendario Midias sociais** (pt-BR); cada personagem pode ter a sua.

## Estrutura
```
estudio/        motor: base, personagem, folha, props, ambiente, acoes, efeitos, cards, fala, voz, som, video, cli
skills/         criar-personagem, criar-ambiente, criar-video (+ referencia.md)
personagens/    joao/, ana/            (itens iniciais)
ambientes/      quarto/, cozinha/      (itens iniciais)
videos/         como-fazer-video-com-ia/, aula-de-cozinha/
```
Objetos novos de cenário: crie `ambientes/<nome>/props.py` com uma função registrada por `@prop('nome')`
(ver [`skills/criar-ambiente/SKILL.md`](skills/criar-ambiente/SKILL.md)).

## Contribuindo
Ideias bem-vindas: novos props, roupas e cabelos (sempre no mesmo estilo), ações, cards, formatos 16:9 e 1:1.
Mantenha o estilo flat e a regra de ouro: **ninguém fica parado em cena**.

## Licença
MIT

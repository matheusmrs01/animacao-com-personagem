# animacao-com-personagem

Estúdio de animação 2D em código (plugin do Claude Code). Responder em português (Brasil).
Nasceu do projeto `../matheus-animacao` (lá estão as versões antigas e o histórico das decisões).

## Arquitetura
- `estudio/` é o motor. Tudo é dirigido por JSON:
  `personagens/<id>/personagem.json`, `ambientes/<id>/ambiente.json`, `videos/<slug>/video.json`.
- `personagem.py`: um único estilo (o do João). Variações só por proporções/cabelo/roupa/pernas/acessórios/cores.
  Poses de braço em `ARMS` (feitas pro corpo do João e escaladas por `escala_pose`); `braco_ate` = IK pra mirar alvos.
- `props.py`: catálogo de objetos com motion + âncoras (`@prop`). `ambiente.py` monta e carrega `props.py` local.
- `acoes.py`: ações presas a palavras (`na_palavra`) mirando âncoras/personagens. `video.py`: timeline pela voz,
  estados, câmera, desenho. `cards.py`/`efeitos.py`: overlays. `fala.py`: legendas + boca por letra.
- `voz.py`: ElevenLabs `/with-timestamps`, uma chamada por fala, cache em `cache/voz/` (hash texto+voz+modelo).
  Chave em `ELEVENLABS_API_KEY` ou `.env` (nunca commitar). Voz padrão Lendario (`4za2kOXGgUd57HRSQ1fn`).
- `som.py`: efeitos sonoros e trilha sintetizados em numpy (sem arquivos), pistas automáticas a partir de
  ações/efeitos/cards/cortes, mixagem estéreo com ducking da trilha pela voz. A boca usa só a voz, nunca a mix.
- Cortes de câmera (`cortes` na cena, `Vista.enquadrar`) e gestos com antecipação/mola (`acoes.curva_gesto`,
  `acoes.reacao` pra corpo/cabeça/cabelo atrasados).

## Regras do estúdio
Só flat, só 9:16. Ninguém parado em cena; um efeito forte por fala; tudo preso a palavras; quadros de teste
antes do render; mostrar custo de voz antes de gerar.

## Testes rápidos
```
python -m estudio.cli quadros como-fazer-video-com-ia
python -m estudio.cli quadros aula-de-cozinha
python -m estudio.cli folha joao
```
No ffmpeg: sempre `-nostdin`; converter áudio pra AAC antes de juntar com `-c copy`.

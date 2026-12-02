---
name: criar-ambiente
description: Cria um cenário (ambiente) para os vídeos animados 2D do estúdio, no estilo flat, montado com objetos do catálogo que têm movimento próprio (LED, nuvens, vapor, planta balançando...), com âncoras onde os personagens podem interagir. Use quando o usuário pedir um cenário, ambiente, lugar ou fundo para animação (quarto, cozinha, escritório, sala de aula...), ou quando a skill criar-video precisar de um ambiente que ainda não existe.
---

# Criar ambiente

O ambiente é salvo em `ambientes/<id>/ambiente.json` no projeto do usuário, com `preview.png` (âncoras marcadas)
e `preview.mp4` (2 s mostrando o movimento). Ele não depende do personagem: o mesmo ambiente serve para qualquer
personagem e o mesmo vídeo pode passar por vários ambientes.

## Como rodar os comandos
Da pasta do projeto do usuário: `python "${CLAUDE_PLUGIN_ROOT}/estudio/cli.py" <comando>` (dentro do repositório:
`python -m estudio.cli <comando>`). `listar` mostra props e ambientes existentes.

## Passo a passo
1. **Entender o lugar**: o que é, dia/noite, clima (aconchegante, profissional, divertido), e o que os
   personagens vão **fazer** ali (mexer no PC, cozinhar, apontar um quadro...). Isso define as âncoras.
2. **Montar** o `ambiente.json` com props do catálogo (`listar`). Se faltar um objeto, crie um prop novo
   (ver abaixo). Regras:
   - Tela 1080×1920. Parede de y=0 até `chao_y` (1330). Personagens de pé ficam com os pés em `pe_y` (1500),
     cabeça por volta de y 520–700, ocupando x≈200–650 (um personagem) ou o vídeo todo (dois).
   - Coloque objetos nas laterais e no alto pra não ficarem atrás do rosto; o centro (x 250–600, y 450–1300)
     fica relativamente limpo.
   - **Motion obrigatório**: pelo menos 2 coisas vivas (fita_led, janela com estrelas/nuvens, fogão com vapor,
     planta, relógio, luminária, mesa_pc com fans e tela, ímãs da geladeira...).
   - Paleta: parede e chão em tons que contrastem com a roupa dos personagens; um acento quente ajuda.
3. **Preview**: `preview-ambiente <id> [personagem]`. Olhe o png (as âncoras aparecem marcadas em amarelo) e
   mostre ao usuário. Ajuste posições/cores até aprovar.

## Formato
```json
{ "nome": "Cozinha", "descricao": "Cozinha clara de dia, com fogão soltando vapor.",
  "cores": {"parede": "#ffe3c9", "parede_topo": "#ffd3b0", "chao": "#e8b796", "chao_linha": "#d9a483",
            "rodape": "#f2c4a3", "cadeira": "#ff8a80"},
  "chao_y": 1330, "pe_y": 1500, "topo_y": 300,
  "props": [
    {"tipo": "janela", "x": 80, "y": 380, "w": 330, "h": 300, "periodo": "dia"},
    {"tipo": "armario", "x": 560, "y": 330, "w": 460, "h": 230},
    {"tipo": "bancada", "x0": 520, "x1": 1080, "y": 1080},
    {"tipo": "fogao", "x": 800, "y": 1080}
  ],
  "posicoes": {"esquerda": 250, "centro": 420, "direita": 780, "perto_fogao": 620},
  "ancoras": {"receita": [300, 900]} }
```
- `chao_linha` (linhas do piso) e `parede_topo` (faixa no alto) são opcionais.
- `posicoes`: x nomeados pra usar em `em_cena` e `andar_ate`.
- Âncoras vêm sozinhas dos props (ex.: `mesa_pc` → `monitor`, `teclado`, `celular`, `mesa`; `fogao` → `panela`,
  `fogao`; `poster`/`quadro`/`janela`/`geladeira` → o próprio `id`). `ancoras` acrescenta pontos extras.
- Cada prop aceita `id` (pra ter mais de um do mesmo tipo) e cores próprias (`cor`, `moldura`, `mesa`...).
  Veja os parâmetros no código de `estudio/props.py`.
- O plano `sentado_pc` (personagem sentado digitando, em 3/4) só funciona em ambientes com `mesa_pc`.

## Prop novo
Crie `ambientes/<id>/props.py` (é carregado junto com o ambiente) seguindo o padrão:
```python
from estudio.props import prop
from estudio.base import hexc, rrect, ellipse, fill_out
import math

@prop('aquario', lambda pr: {pr.get('id', 'aquario'): (pr['x'], pr['y'])})
def aquario(c, t, pr, est):
    x, y = pr['x'], pr['y']
    rrect(c, x - 120, y - 80, 240, 160, 20); fill_out(c, hexc('#8fd3ff'))
    px = x - 60 + 50 * math.sin(t * 1.5)                  # peixinho nadando = motion
    ellipse(c, px, y, 22, 14); c.set_source_rgb(*hexc('#ff8a65')); c.fill()
```
Estilo: formas simples, sem contorno, cores chapadas, `fill_out` (sombra suave) nos volumes, e algum
movimento em função de `t`.

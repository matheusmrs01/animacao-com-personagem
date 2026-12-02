"""Linha de comando do estúdio. Rode a partir da pasta do projeto (onde ficam personagens/, ambientes/, videos/).

  python -m estudio.cli folha <personagem>                 -> personagens/<p>/folha.png
  python -m estudio.cli grade <opcoes.json> <saida.png>    -> grade de variações/paletas pra escolher
  python -m estudio.cli preview-ambiente <ambiente> [personagem]  -> ambientes/<a>/preview.png + preview.mp4
  python -m estudio.cli listar                             -> personagens, ambientes, ações, props, cards, efeitos
  python -m estudio.cli quadros <video> [t1,t2,...]        -> videos/<v>/teste/quadros.png (não gasta crédito)
  python -m estudio.cli custo <video>                      -> créditos que a voz ainda vai gastar
  python -m estudio.cli capa <video>                       -> videos/<v>/saida/capa.png + capa.jpg (não gasta crédito)
  python -m estudio.cli render <video> [--sem-voz]        -> videos/<v>/saida/<v>.mp4
  python -m estudio.cli vozes                              -> vozes da conta ElevenLabs
  python -m estudio.cli voz-teste <voice_id> "<frase>"     -> cache/voz-teste.mp3 (gasta só a frase)
"""
import os, sys, json, subprocess, shutil
if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); __package__ = 'estudio'
from .base import (nova_tela, raiz_projeto, RAIZ_PLUGIN, ler_json, achar, pasta_de, find_ffmpeg, W, H, FPS)

def _nomes(tipo):
    out = set()
    for raiz in (raiz_projeto(), RAIZ_PLUGIN):
        d = os.path.join(raiz, tipo)
        if os.path.isdir(d): out |= {n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n))}
    return sorted(out)

def cmd_folha(nome):
    from .personagem import Personagem; from .folha import folha
    p = Personagem.carregar(nome); out = os.path.join(pasta_de('personagens', nome), 'folha.png'); folha(p, out); print(out)

def cmd_grade(arq, saida):
    """opcoes.json: {"titulo": "...", "subtitulo": "...", "base": "joao" | {spec},
                    "itens": [{"rotulo": "A · cacheado", "mudancas": {"cabelo": "cacheado", "cores": {...}}}, ...]}"""
    from .folha import grade, mesclar
    d = ler_json(arq); base = d.get('base', 'joao')
    base = ler_json(achar('personagens', base, 'personagem.json')) if isinstance(base, str) else base
    itens = [(i.get('rotulo', f'opção {k + 1}'), mesclar(base, i.get('mudancas'))) for k, i in enumerate(d['itens'])]
    grade(itens, saida, d.get('titulo', 'opções'), d.get('subtitulo', ''), d.get('colunas')); print(saida)

def cmd_preview_ambiente(nome, quem=None):
    from .ambiente import Ambiente; from .personagem import Personagem
    a = Ambiente.carregar(nome); p = Personagem.carregar(quem) if quem else None
    pasta = pasta_de('ambientes', nome); png = os.path.join(pasta, 'preview.png'); mp4 = os.path.join(pasta, 'preview.mp4')
    def quadro(c, t):
        a.desenhar(c, t)
        if p:
            from .base import ellipse
            ellipse(c, a.x_de('centro'), a.pe_y, 190, 24); c.set_source_rgba(0, 0, 0, .16); c.fill()
            p.de_pe(c, a.x_de('centro'), a.pe_y, 1.3, arm_r='aceno', wave=t, blink=(t % 3.7) < .1)
        for nome_, (x, y) in a.ancoras.items():          # marca as âncoras no png
            pass
    s, c = nova_tela(); quadro(c, 1.0)
    from .base import ellipse, text, YEL, INK
    s2, c2 = nova_tela(); quadro(c2, 1.0)
    for nome_, (x, y) in a.ancoras.items():
        ellipse(c2, x, y, 14, 14); c2.set_source_rgb(*YEL); c2.fill(); text(c2, nome_, x, y - 34, 30, YEL, stroke=6)
    s2.write_to_png(png)
    pr = subprocess.Popen([find_ffmpeg(), '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', mp4],
                          stdin=subprocess.PIPE)
    for f in range(FPS * 2):
        c.save(); quadro(c, f / FPS); c.restore(); s.flush(); pr.stdin.write(bytes(s.get_data()))
    pr.stdin.close(); pr.wait(); print(png); print(mp4)

def cmd_listar():
    from .acoes import TODAS; from .props import PROPS; from .cards import CARDS
    from .personagem import CABELOS, ROUPAS, PERNAS, ACESSORIOS, CALCADOS, ESTAMPAS, EXPRESSOES, ARMS
    print("personagens:", _nomes('personagens')); print("ambientes:", _nomes('ambientes')); print("vídeos:", _nomes('videos'))
    print("ações:", TODAS); print("poses de braço:", sorted(ARMS)); print("expressões:", EXPRESSOES)
    print("props:", sorted(PROPS)); print("cards:", sorted(CARDS))
    print("efeitos:", ['flash', 'glitch', 'zoom_punch', 'zoom_entrada', 'impacto', 'estrelas', 'confete', 'onda_audio', 'escurecer', 'luz'])
    print("cabelos:", CABELOS); print("roupas:", ROUPAS); print("pernas:", PERNAS); print("acessórios:", ACESSORIOS); print("calçados:", CALCADOS)
    print("estampas:", ESTAMPAS)

def cmd_quadros(ref, tempos=None):
    from .video import Video
    v = Video(ref); out, ts = v.quadros(tempos=[float(x) for x in tempos.split(',')] if tempos else None)
    print(out); print("cenas:", [(sc['id'], round(sc['start'], 2), round(sc['dur'], 2)) for sc in v.cenas])
    print("tempos:", [round(t, 2) for t in ts])

def cmd_custo(ref):
    from .video import Video
    v = Video(ref); print(f"{v.custo_voz()} créditos ainda não gerados (o resto está no cache)")

def cmd_capa(ref):
    from .video import Video
    print(Video(ref).capa())

def cmd_render(ref, *flags):
    from .video import Video
    v = Video(ref); print(v.render(gerar_voz='--sem-voz' not in flags))

def cmd_vozes():
    from .voz import vozes
    for n, i, cat, extra in vozes(): print(f"{n:<34} {i}  [{cat}] {extra}")

def cmd_voz_teste(voice_id, frase="Oi! Essa é a minha voz pro vídeo."):
    from .voz import gerar_fala
    mp3, _ = gerar_fala(frase, voice_id); out = os.path.join(raiz_projeto(), 'cache', 'voz-teste.mp3')
    shutil.copy(mp3, out); print(out, f"({len(frase)} créditos)")

CMDS = {'folha': cmd_folha, 'grade': cmd_grade, 'preview-ambiente': cmd_preview_ambiente, 'listar': cmd_listar,
        'quadros': cmd_quadros, 'custo': cmd_custo, 'capa': cmd_capa, 'render': cmd_render, 'vozes': cmd_vozes, 'voz-teste': cmd_voz_teste}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in CMDS: sys.exit(__doc__)
    CMDS[sys.argv[1]](*sys.argv[2:])

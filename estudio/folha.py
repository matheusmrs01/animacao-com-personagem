"""Imagens de escolha: folha final do personagem e grades de variações/paletas."""
import copy, math
from .base import (hexc, darker, rrect, ellipse, text, nova_tela, FT, FT2, C)
from .personagem import Personagem, mao, EXPR

INK, SUB, BG = hexc('#2b2540'), hexc('#5a5368'), hexc('#f4efe6')
PAREDE, CHAO = hexc('#c9c2f0'), hexc('#e8cfc0')

def _painel(c, x, y, w, h, cor=PAREDE, chao=None):
    c.save(); rrect(c, x, y, w, h, 28); c.clip()
    c.rectangle(x, y, w, h); c.set_source_rgb(*cor); c.fill()
    if chao is not None:
        c.rectangle(x, chao, w, h); c.set_source_rgb(*CHAO); c.fill()

def _titulo(c, s, x, y): text(c, s, x, y, 44, INK, font=FT, anchor='l')
def _rotulo(c, s, x, y, size=28): text(c, s, x, y, size, SUB, font=FT2)

def _altura(p):
    rx, ry = p.d['head']; return -p.head_y() + ry * 1.25 + 40

def folha(p, path):
    """folha final: cores, de pé/andando/acenando, expressões, bocas, mãos e sentado"""
    W, H, M = 2160, 2900, 40
    s, c = nova_tela(W, H); c.set_source_rgb(*BG); c.paint()
    text(c, f"{p.spec.get('nome', p.id).upper()} · FOLHA DO PERSONAGEM", M, 70, 64, hexc('#e0663f'), font=FT, anchor='l')
    text(c, p.spec.get('descricao', ''), M, 140, 30, SUB, font=FT2, anchor='l')
    # 1. poses + cores
    _titulo(c, "1   Poses e cores", M, 230)
    y0, ph = 270, 760
    for i, (lab, kw) in enumerate((("de pé", {}), ("acenando", dict(arm_r='aceno', expr='feliz', wave=.4)),
                                   ("andando", dict(walk=1.2)), ("comemorando", dict(arm_r='up', arm_l='up', expr='orgulhoso')))):
        x0 = M + i * 525
        _painel(c, x0, y0, 505, ph, chao=y0 + 640)
        ellipse(c, x0 + 252, y0 + 690, 140, 16); c.set_source_rgba(0, 0, 0, .13); c.fill()
        sc = min(.85, 610 / _altura(p))
        p.de_pe(c, x0 + 252, y0 + 690, sc, **kw); c.restore()
        _rotulo(c, lab, x0 + 252, y0 + ph + 35)
    ks = [('pele', 'skin'), ('cabelo', 'hair'), ('roupa', 'hoodie'), ('detalhe', 'pocket'), ('calça', 'jeans'),
          ('acento', 'accent'), ('assinatura', 'sig')]
    p.usar()
    for j, (lab, k) in enumerate(ks):
        cx = M + 60 + j * 160
        ellipse(c, cx, y0 + ph + 110, 30, 30); c.set_source_rgb(*C(k)); c.fill_preserve()
        c.set_source_rgba(0, 0, 0, .15); c.set_line_width(2); c.stroke()
        _rotulo(c, lab, cx, y0 + ph + 165, 24)
    # 2. expressões
    y0 = 1300; hy = p.head_y()
    _titulo(c, "2   Expressões", M, y0 - 40)
    pad = p.expr_padrao
    lista = ['feliz', 'surpreso', 'piscadinha', 'concentrado', 'orgulhoso', 'triste', 'bravo']
    if pad != 'feliz': lista = [pad] + [e for e in lista if e not in (pad, 'piscadinha')]
    for i, ex in enumerate(lista):
        x0 = M + i * 297
        _painel(c, x0, y0, 280, 300)
        p.de_pe(c, x0 + 140, y0 + 150 - hy * .9, .9, expr=ex); c.restore()
        _rotulo(c, ex, x0 + 140, y0 + 330, 24)
    # 3. bocas
    y0 = 1740
    _titulo(c, "3   Bocas pra fala", M, y0 - 40)
    for i, (bk, lab) in enumerate((('fechada', 'M, B, P'), ('meia', 'meio aberta'), ('aberta', 'A'), ('O', 'O / U'), ('E', 'E / I'))):
        x0 = M + i * 420
        _painel(c, x0, y0, 400, 300)
        p.de_pe(c, x0 + 200, y0 + 140 - hy * 1.15, 1.15, expr='falando' if p.expr_padrao == 'feliz' else p.expr_padrao, b=(bk, 1.0)); c.restore()
        _rotulo(c, lab, x0 + 200, y0 + 330, 24)
    # 4. mãos
    y0 = 2180
    _titulo(c, "4   Mãos", M, y0 - 40)
    _painel(c, M, y0, 1030, 330); c.restore()
    for i, (k, lab) in enumerate((('aceno', 'aceno'), ('punho', 'punho'), ('aponta', 'apontando'), ('joinha', 'joinha'),
                                  ('conta2', 'contando'))):
        cx = M + 105 + i * 205; p.mao(c, cx, y0 + 175, 62, 0, k); _rotulo(c, lab, cx, y0 + 365, 24)
    # 5. sentado
    x0 = 1090
    _titulo(c, "5   Sentado no PC (3/4)", x0, y0 - 40)
    _painel(c, x0, y0, 1030, 640, chao=y0 + 570)
    p.sentado_pc(c, x0 + 200, y0 + 600, .72); c.restore()
    s.write_to_png(path)

def grade(itens, path, titulo='', subtitulo='', colunas=None):
    """itens: lista de (rótulo, spec do personagem). Desenha cada um de corpo inteiro, lado a lado."""
    n = len(itens); colunas = colunas or min(n, 4); linhas = math.ceil(n / colunas)
    pw, ph, M = 500, 760, 40
    W = M * 2 + colunas * pw + (colunas - 1) * 20; H = 200 + linhas * (ph + 150)
    s, c = nova_tela(W, H); c.set_source_rgb(*BG); c.paint()
    text(c, titulo.upper(), M, 70, 56, hexc('#e0663f'), font=FT, anchor='l')
    text(c, subtitulo, M, 130, 28, SUB, font=FT2, anchor='l')
    for i, (lab, spec) in enumerate(itens):
        p = Personagem(spec); x0 = M + (i % colunas) * (pw + 20); y0 = 180 + (i // colunas) * (ph + 150)
        _painel(c, x0, y0, pw, ph, chao=y0 + 630)
        ellipse(c, x0 + pw / 2, y0 + 680, 140, 16); c.set_source_rgba(0, 0, 0, .13); c.fill()
        p.de_pe(c, x0 + pw / 2, y0 + 680, min(.85, 600 / _altura(p)), arm_r='aceno', wave=.3); c.restore()
        text(c, lab, x0 + pw / 2, y0 + ph + 40, 32, INK, font=FT)
        p.usar()
        for j, k in enumerate(('skin', 'hair', 'hoodie', 'jeans', 'accent')):
            cx = x0 + pw / 2 + (j - 2) * 56
            ellipse(c, cx, y0 + ph + 100, 20, 20); c.set_source_rgb(*C(k)); c.fill_preserve()
            c.set_source_rgba(0, 0, 0, .15); c.set_line_width(2); c.stroke()
    s.write_to_png(path)

def mesclar(base, mudancas):
    """copia a spec base aplicando mudanças (dicionários são mesclados, o resto substitui)"""
    out = copy.deepcopy(base)
    for k, v in (mudancas or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict): out[k].update(v)
        else: out[k] = v
    return out

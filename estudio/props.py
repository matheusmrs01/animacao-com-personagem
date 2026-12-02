"""Catálogo de objetos do cenário (estilo flat). Cada um tem motion próprio pra nada ficar 100% parado.

Cada prop é registrado com:
  desenhar(c, t, pr, est)  -> desenha (pr = dados do JSON, est = estado da cena)
  ancoras(pr)              -> {nome: (x, y)} pontos que as ações podem mirar
Pra criar um prop novo: escreva as duas funções e registre com @prop('nome').
"""
import math, random, colorsys
from .base import (hexc, darker, rrect, ellipse, smooth, poly, fill_out, line, text, CORAL, YEL, LIL, GREEN, DARK, WHITE)

PROPS = {}
def prop(nome, ancoras=None):
    def reg(f): PROPS[nome] = (f, ancoras or (lambda pr: {})); return f
    return reg

def cor(pr, k, padrao): return hexc(pr.get(k, padrao))

# ---------------- telas (monitor) ----------------
def tela_chat(c, x, y, w, h, t, est=None):
    off = (t * 20) % 56
    for i in range(7):
        yy = y + 14 + i * 56 - off; bw = w * (.42 + .18 * ((i * 37) % 3) / 2)
        x0 = x + 16 if i % 2 == 0 else x + w - 16 - bw
        rrect(c, x0, yy, bw, 34, 17); c.set_source_rgb(*(CORAL if i % 2 else hexc('#e9e6f5'))); c.fill()

def tela_codigo(c, x, y, w, h, t, est=None):
    rnd = random.Random(5); cols = [CORAL, LIL, GREEN, YEL, hexc('#e9e6f5')]
    c.set_source_rgb(*hexc('#1e1b33')); c.rectangle(x, y, w, h); c.fill()
    n = int(h // 23)
    for i in range(n):
        x0 = x + 14 + rnd.choice((0, 1, 2)) * 16
        for _ in range(rnd.randint(1, 3)):
            wd = rnd.randint(25, 70)
            if x0 + wd > x + w - 10: break
            rrect(c, x0, y + 14 + i * 23, wd, 11, 5); c.set_source_rgb(*rnd.choice(cols)); c.fill(); x0 += wd + 8

def tela_video(c, x, y, w, h, t, est=None):
    from .personagem import Personagem
    c.set_source_rgb(*hexc('#3b3570')); c.rectangle(x, y, w, h); c.fill()
    c.rectangle(x, y + h - 40, w, 40); c.set_source_rgb(*hexc('#574a85')); c.fill()
    quem = (est or {}).get('tela_personagem')
    if quem:
        p = quem if not isinstance(quem, str) else Personagem.carregar(quem)
        p.de_pe(c, x + w / 2, y + h - 12, .2, arm_r='aceno', wave=t)
    c.rectangle(x, y + h - 6, w, 6); c.set_source_rgb(*DARK); c.fill()
    c.rectangle(x, y + h - 6, w * ((t * .15) % 1), 6); c.set_source_rgb(*CORAL); c.fill()

def tela_apagada(c, x, y, w, h, t, est=None):
    c.set_source_rgb(*hexc('#202033')); c.rectangle(x, y, w, h); c.fill()

TELAS = dict(chat=tela_chat, codigo=tela_codigo, video=tela_video, apagada=tela_apagada)

# ---------------- paredes ----------------
@prop('fita_led')
def fita_led(c, t, pr, est):
    y = pr.get('y', 300)
    r, g, b = colorsys.hsv_to_rgb((t * .12) % 1, .5, 1)
    for lw, a in ((46, .12), (24, .25), (9, 1)):
        c.move_to(0, y); c.line_to(1080, y); c.set_source_rgba(r, g, b, a); c.set_line_width(lw); c.stroke()

def _janela_anc(pr): return {pr.get('id', 'janela'): (pr['x'] + pr.get('w', 330) / 2, pr['y'] + pr.get('h', 330) / 2)}

@prop('janela', _janela_anc)
def janela(c, t, pr, est):
    x, y, w, h = pr['x'], pr['y'], pr.get('w', 330), pr.get('h', 330)
    moldura = cor(pr, 'moldura', '#d9d3f0'); noite = pr.get('periodo', 'noite') == 'noite'
    rrect(c, x, y, w, h, 18); c.set_source_rgb(*moldura); c.fill()
    ceu = hexc('#1e2350') if noite else hexc('#8fd3ff')
    rrect(c, x + 20, y + 20, w - 40, h - 40, 10); c.set_source_rgb(*ceu); c.fill()
    c.save(); c.rectangle(x + 20, y + 20, w - 40, h - 40); c.clip()
    if noite:
        ellipse(c, x + w * .73, y + h * .27, 38, 38); c.set_source_rgb(*hexc('#fff3c4')); c.fill()
        ellipse(c, x + w * .78, y + h * .23, 32, 32); c.set_source_rgb(*ceu); c.fill()
        rnd = random.Random(3)
        for i in range(14):   # estrelas piscando
            sx, sy = rnd.uniform(x + 30, x + w - 30), rnd.uniform(y + 30, y + h - 30); tw = .5 + .5 * math.sin(t * 3 + i)
            ellipse(c, sx, sy, 2.5 + 2 * tw, 2.5 + 2 * tw); c.set_source_rgba(1, 1, .85, .45 + .5 * tw); c.fill()
    else:
        ellipse(c, x + w * .75, y + h * .28, 40, 40); c.set_source_rgb(*hexc('#ffe27a')); c.fill()
        for i in range(3):    # nuvens andando
            cx = x + ((t * 18 + i * 140) % (w + 200)) - 100; cy = y + 70 + i * 70
            for dx, r in ((-30, 26), (0, 34), (32, 24)): ellipse(c, cx + dx, cy, r, r * .8)
            c.set_source_rgba(1, 1, 1, .92); c.fill()
    c.restore()
    c.rectangle(x + w / 2 - 5, y + 20, 10, h - 40); c.rectangle(x + 20, y + h / 2 - 5, w - 40, 10)
    c.set_source_rgb(*moldura); c.fill()

DESENHOS = {}
def _desenho(c, tipo, cor_):
    if tipo == 'controle':
        rrect(c, -80, -30, 160, 90, 40); c.set_source_rgb(*hexc('#2b2540')); c.fill()
        ellipse(c, -40, 15, 14, 14); c.set_source_rgb(1, 1, 1); c.fill()
        for dx, dy in ((40, 2), (55, 22)): ellipse(c, dx, dy, 9, 9); c.set_source_rgb(*YEL); c.fill()
    elif tipo == 'estrela':
        c.move_to(0, -70)
        for i in range(1, 10):
            a = -math.pi / 2 + i * math.pi / 5; rr = 70 if i % 2 == 0 else 30
            c.line_to(rr * math.cos(a), rr * math.sin(a))
        c.close_path(); c.set_source_rgb(*YEL); c.fill()
    elif tipo == 'coracao':
        c.move_to(0, 60); c.curve_to(-95, 0, -40, -75, 0, -25); c.curve_to(40, -75, 95, 0, 0, 60)
        c.set_source_rgb(1, 1, 1); c.fill()
    elif tipo == 'montanha':
        poly(c, [(-95, 60), (-30, -40), (10, 10), (40, -20), (95, 60)]); c.set_source_rgb(*hexc('#2b2540')); c.fill()
        ellipse(c, 50, -50, 18, 18); c.set_source_rgb(*YEL); c.fill()

def _poster_anc(pr): return {pr.get('id', 'poster'): (pr['x'], pr['y'])}

@prop('poster', _poster_anc)
def poster(c, t, pr, est):
    if pr.get('id', 'poster') in est.get('ocultar', ()): return
    c.save(); c.translate(pr['x'], pr['y']); c.rotate(pr.get('rot', .05) + .006 * math.sin(t * 1.3))
    desenhar_poster(c, pr); c.restore()

def desenhar_poster(c, pr):
    rrect(c, -125, -150, 250, 300, 14); fill_out(c, cor(pr, 'cor', '#ff8a65'))
    _desenho(c, pr.get('desenho', 'controle'), None)
    if pr.get('texto'): text(c, pr['texto'], 0, -95, 40)

@prop('quadro', lambda pr: {pr.get('id', 'quadro'): (pr['x'], pr['y'])})
def quadro(c, t, pr, est):
    c.save(); c.translate(pr['x'], pr['y']); c.rotate(pr.get('rot', -.03))
    rrect(c, -120, -95, 240, 190, 10); fill_out(c, cor(pr, 'moldura', '#f4efe6'))
    c.rectangle(-102, -77, 204, 154); c.set_source_rgb(*cor(pr, 'cor', '#8fd3ff')); c.fill()
    c.save(); c.rectangle(-102, -77, 204, 154); c.clip(); _desenho(c, pr.get('desenho', 'montanha'), None); c.restore()
    c.restore()

@prop('relogio', lambda pr: {pr.get('id', 'relogio'): (pr['x'], pr['y'])})
def relogio(c, t, pr, est):
    x, y, r = pr['x'], pr['y'], pr.get('r', 60)
    ellipse(c, x, y, r, r); fill_out(c, cor(pr, 'cor', '#ffffff'))
    ellipse(c, x, y, r * .85, r * .85); c.set_source_rgb(*hexc('#f4efe6')); c.fill()
    for ang, L, lw in ((t * .5, .5, 7), (t * 6, .72, 4)):     # ponteiros andando
        line(c, [(x, y), (x + math.sin(ang) * r * L, y - math.cos(ang) * r * L)], hexc('#2b2540'), lw)
    ellipse(c, x, y, 6, 6); c.set_source_rgb(*CORAL); c.fill()

@prop('prateleira', lambda pr: {pr.get('id', 'prateleira'): (pr['x'] + pr.get('w', 260) / 2, pr['y'] - 40)})
def prateleira(c, t, pr, est):
    x, y, w = pr['x'], pr['y'], pr.get('w', 260)
    rrect(c, x, y, w, 18, 6); fill_out(c, cor(pr, 'cor', '#a07a64'))
    rnd = random.Random(pr.get('semente', 2)); xx = x + 14
    for i in range(pr.get('itens', 5)):
        tipo = rnd.choice(('pote', 'livro', 'livro', 'vaso'))
        col = rnd.choice((CORAL, LIL, GREEN, YEL, hexc('#ff5c8a'), hexc('#5ee6ff')))
        if tipo == 'livro':
            hh = rnd.randint(55, 80); rrect(c, xx, y - hh, 22, hh, 4); c.set_source_rgb(*col); c.fill(); xx += 26
        elif tipo == 'pote':
            rrect(c, xx, y - 52, 40, 52, 10); c.set_source_rgb(*col); c.fill()
            rrect(c, xx - 3, y - 60, 46, 12, 5); c.set_source_rgb(*darker(col, .8)); c.fill(); xx += 50
        else:
            ellipse(c, xx + 20, y - 26, 20, 26); c.set_source_rgb(*col); c.fill()
            for k in range(3):     # florzinha balançando
                a = -1.2 + k * .6 + .08 * math.sin(t * 2 + k)
                line(c, [(xx + 20, y - 50), (xx + 20 + math.cos(a) * 30, y - 50 + math.sin(a) * 30)], GREEN, 5)
            xx += 48
        if xx > x + w - 30: break

@prop('estante', lambda pr: {pr.get('id', 'estante'): (pr['x'] + pr.get('w', 220) / 2, pr['y'] + pr.get('h', 500) / 2)})
def estante(c, t, pr, est):
    x, y, w, h = pr['x'], pr['y'], pr.get('w', 220), pr.get('h', 500)
    rrect(c, x, y, w, h, 12); fill_out(c, cor(pr, 'cor', '#a07a64'))
    n = max(2, int(h // 130)); rnd = random.Random(pr.get('semente', 4))
    for k in range(n):
        yy = y + 20 + k * (h - 30) / n; xx = x + 16; base = yy + (h - 30) / n - 14
        c.rectangle(x + 10, base, w - 20, 10); c.set_source_rgb(*darker(cor(pr, 'cor', '#a07a64'), .8)); c.fill()
        while xx < x + w - 40:
            hh = rnd.randint(50, 85); ww = rnd.randint(16, 26)
            rrect(c, xx, base - hh, ww, hh, 4)
            c.set_source_rgb(*rnd.choice((CORAL, LIL, GREEN, YEL, hexc('#ff5c8a'), hexc('#e9e6f5')))); c.fill(); xx += ww + 4

@prop('luminaria', lambda pr: {pr.get('id', 'luminaria'): (pr['x'], pr['y'])})
def luminaria(c, t, pr, est):
    x, y = pr['x'], pr['y']; glow = .25 + .08 * math.sin(t * 2.2)
    line(c, [(x, 0), (x, y - 40)], DARK, 5)
    for r, a in ((260, glow * .35), (170, glow * .6), (90, glow)):
        ellipse(c, x, y + 30, r, r); c.set_source_rgba(1, .92, .6, a * .5); c.fill()
    poly(c, [(x - 30, y - 40), (x + 30, y - 40), (x + 70, y + 20), (x - 70, y + 20)]); fill_out(c, cor(pr, 'cor', '#ffd166'))
    ellipse(c, x, y + 22, 26, 12); c.set_source_rgb(1, .97, .8); c.fill()

# ---------------- chão ----------------
@prop('tapete')
def tapete(c, t, pr, est):
    x, y = pr['x'], pr['y']; rx, ry = pr.get('rx', 360), pr.get('ry', 70); col = cor(pr, 'cor', '#e9737f')
    ellipse(c, x, y, rx, ry); c.set_source_rgb(*col); c.fill()
    ellipse(c, x, y, rx * .83, ry * .74); c.set_source_rgb(*[min(1, v * 1.08) for v in col]); c.fill()

@prop('planta', lambda pr: {pr.get('id', 'planta'): (pr['x'], pr['y'] - 200 * pr.get('escala', 1))})
def planta(c, t, pr, est):
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1)
    c.save(); c.translate(x, y); c.scale(s, s)
    for k in range(7):     # folhas balançando
        a = -math.pi / 2 + (k - 3) * .32 + .06 * math.sin(t * 1.6 + k)
        L = 150 + 40 * (k % 2)
        c.save(); c.rotate(a + math.pi / 2); ellipse(c, 0, -L / 2 - 60, 26, L / 2); c.restore()
    fill_out(c, cor(pr, 'folha', '#3ecf8e'))
    poly(c, [(-60, -90), (60, -90), (45, 0), (-45, 0)]); fill_out(c, cor(pr, 'vaso', '#ff8a65'))
    c.restore()

@prop('sofa', lambda pr: {pr.get('id', 'sofa'): (pr['x'], pr['y'] - 160)})
def sofa(c, t, pr, est):
    x, y = pr['x'], pr['y']; col = cor(pr, 'cor', '#5ec2b7')
    rrect(c, x - 260, y - 320, 520, 200, 50); fill_out(c, darker(col, .9))
    rrect(c, x - 250, y - 160, 500, 110, 36); fill_out(c, col)
    for sx in (-1, 1): rrect(c, x + sx * 250 - 45, y - 230, 90, 200, 40); fill_out(c, darker(col, .85))
    for sx in (-1, 1): c.rectangle(x + sx * 210 - 10, y - 50, 20, 50); c.set_source_rgb(*DARK); c.fill()

# ---------------- mesa com PC ----------------
def _pc_anc(pr):
    x = pr.get('x', 640); dy = pr.get('y', 1080) - 1080
    return {'monitor': (x + 180, 895 + dy), 'tela': (x + 180, 895 + dy), 'teclado': (x + 135, 1068 + dy),
            'celular': (x + 268, 1072 + dy), 'mesa': (x + 230, 1080 + dy), 'pc': (x + 355, 1200 + dy)}

def tela_rect(pr):
    x = pr.get('x', 640); dy = pr.get('y', 1080) - 1080
    return (x + 24, 794 + dy, 312, 202)

@prop('mesa_pc', _pc_anc)
def mesa_pc(c, t, pr, est):
    if pr.get('id', 'pc') in est.get('ocultar', ()): return
    x = pr.get('x', 640); dy = pr.get('y', 1080) - 1080; c.save(); c.translate(x - 640, dy)
    rrect(c, 930, 1080, 130, 240, 14); fill_out(c, hexc('#26243a'))
    for i, fy in enumerate((1140, 1250)):     # fans RGB girando
        r, g, b = colorsys.hsv_to_rgb((t * .3 + i * .3) % 1, .6, 1)
        ellipse(c, 995, fy, 38, 38); c.set_source_rgb(r, g, b); c.set_line_width(8); c.stroke()
        for k in range(3):
            a = t * 9 + k * 2.09; c.move_to(995, fy); c.line_to(995 + 30 * math.cos(a), fy + 30 * math.sin(a))
        c.set_source_rgba(r, g, b, .8); c.set_line_width(6); c.stroke()
    mesa = cor(pr, 'mesa', '#8f7aa8')
    c.rectangle(680, 1110, 24, 210); c.set_source_rgb(*darker(mesa, .8)); c.fill()
    rrect(c, 640, 1080, 460, 30, 10); fill_out(c, mesa)
    import cairo
    g = cairo.RadialGradient(820, 900, 40, 820, 900, 380)
    g.add_color_stop_rgba(0, .55, .6, 1, .3); g.add_color_stop_rgba(1, .55, .6, 1, 0)
    c.set_source(g); c.rectangle(420, 500, 660, 820); c.fill()
    c.rectangle(805, 1000, 26, 82); c.set_source_rgb(*DARK); c.fill()
    rrect(c, 760, 1070, 116, 12, 6); c.set_source_rgb(*DARK); c.fill()
    rrect(c, 650, 780, 340, 230, 16); fill_out(c, DARK)
    c.rectangle(664, 794, 312, 202); c.set_source_rgb(*cor(pr, 'tela_cor', '#5566c8')); c.fill()
    modo = est.get('tela', {}).get(pr.get('id', 'pc'), pr.get('tela', 'chat'))
    c.save(); c.rectangle(664, 794, 312, 202); c.clip(); TELAS[modo](c, 664, 794, 312, 202, t, est); c.restore()
    fl = est.get('flash_tela', 0)
    if fl > 0: c.rectangle(664, 794, 312, 202); c.set_source_rgba(1, 1, 1, fl); c.fill()
    rrect(c, 690, 1060, 170, 20, 8); c.set_source_rgb(*DARK); c.fill()
    c.rectangle(698, 1066, 154, 4); c.set_source_rgb(*CORAL); c.fill()
    if 'celular' not in est.get('pegos', ()):
        rrect(c, 880, 1066, 56, 14, 6); c.set_source_rgb(*DARK); c.fill()
    c.restore()

# ---------------- cozinha ----------------
@prop('armario', lambda pr: {pr.get('id', 'armario'): (pr['x'] + pr.get('w', 400) / 2, pr['y'] + pr.get('h', 220) / 2)})
def armario(c, t, pr, est):
    x, y, w, h = pr['x'], pr['y'], pr.get('w', 400), pr.get('h', 220); col = cor(pr, 'cor', '#f4efe6')
    rrect(c, x, y, w, h, 14); fill_out(c, col)
    n = max(1, int(w // 160))
    for k in range(n):
        xx = x + 12 + k * (w - 24) / n; ww = (w - 24) / n - 10
        rrect(c, xx, y + 12, ww, h - 24, 10); c.set_source_rgb(*darker(col, .95)); c.fill()
        rrect(c, xx + ww / 2 - 4, y + h - 70, 8, 40, 4); c.set_source_rgb(*darker(col, .7)); c.fill()

def _bancada_anc(pr):
    x0, x1, y = pr.get('x0', 0), pr.get('x1', 1080), pr.get('y', 1180)
    return {pr.get('id', 'bancada'): ((x0 + x1) / 2, y - 10)}

@prop('bancada', _bancada_anc)
def bancada(c, t, pr, est):
    x0, x1, y = pr.get('x0', 0), pr.get('x1', 1080), pr.get('y', 1180); col = cor(pr, 'cor', '#f4efe6')
    rrect(c, x0, y + 20, x1 - x0, 1330 - y - 20, 6); fill_out(c, darker(col, .95))
    n = max(1, int((x1 - x0) // 170))
    for k in range(n):
        xx = x0 + 14 + k * (x1 - x0 - 28) / n; ww = (x1 - x0 - 28) / n - 12
        rrect(c, xx, y + 40, ww, 1330 - y - 60, 10); c.set_source_rgb(*darker(col, .9)); c.fill()
        rrect(c, xx + ww / 2 - 22, y + 60, 44, 8, 4); c.set_source_rgb(*darker(col, .65)); c.fill()
    rrect(c, x0 - 10, y, x1 - x0 + 20, 30, 8); fill_out(c, cor(pr, 'tampo', '#ff8a65'))

def _fogao_anc(pr): return {'panela': (pr['x'], pr.get('y', 1180) - 70), 'fogao': (pr['x'], pr.get('y', 1180))}

@prop('fogao', _fogao_anc)
def fogao(c, t, pr, est):
    x, y = pr['x'], pr.get('y', 1180)
    rrect(c, x - 130, y, 260, 1330 - y, 10); fill_out(c, hexc('#d9d6e4'))
    rrect(c, x - 100, y + 60, 200, 120, 12); c.set_source_rgb(*hexc('#2b2540')); c.fill()
    rrect(c, x - 140, y - 10, 280, 22, 8); fill_out(c, hexc('#bfbccc'))
    for sx in (-1, 1): ellipse(c, x + sx * 60, y + 36, 12, 12); c.set_source_rgb(*hexc('#2b2540')); c.fill()
    if pr.get('panela', True):
        rrect(c, x - 85, y - 110, 170, 100, 26); fill_out(c, cor(pr, 'cor_panela', '#e9737f'))
        rrect(c, x - 95, y - 118, 190, 18, 9); c.set_source_rgb(*darker(cor(pr, 'cor_panela', '#e9737f'), .8)); c.fill()
        for k in range(4):     # vapor subindo
            ph = (t * .5 + k / 4) % 1
            sx = x - 45 + k * 30 + 12 * math.sin(t * 3 + k)
            ellipse(c, sx, y - 125 - ph * 220, 16 + 18 * ph, 16 + 18 * ph); c.set_source_rgba(1, 1, 1, .55 * (1 - ph)); c.fill()

@prop('geladeira', lambda pr: {pr.get('id', 'geladeira'): (pr['x'], pr.get('y', 760) + 300)})
def geladeira(c, t, pr, est):
    x, y = pr['x'], pr.get('y', 760); col = cor(pr, 'cor', '#e9f3ff')
    rrect(c, x - 140, y, 280, 1330 - y, 26); fill_out(c, col)
    c.rectangle(x - 140, y + 210, 280, 8); c.set_source_rgb(*darker(col, .8)); c.fill()
    for yy in (y + 60, y + 280): rrect(c, x + 95, yy, 14, 110, 7); c.set_source_rgb(*darker(col, .7)); c.fill()
    for k, (dx, dy, cc) in enumerate(((-70, 80, CORAL), (-20, 120, YEL), (-80, 330, LIL))):   # ímãs
        rrect(c, x + dx, y + dy + 3 * math.sin(t * 2 + k), 34, 34, 8); c.set_source_rgb(*cc); c.fill()

@prop('azulejo')
def azulejo(c, t, pr, est):
    y0, y1 = pr.get('y0', 900), pr.get('y1', 1180); col = cor(pr, 'cor', '#ffffff'); a = pr.get('alfa', .18)
    s = pr.get('lado', 60)
    for yy in range(int(y0), int(y1), s):
        for xx in range(0, 1080, s):
            c.rectangle(xx + 3, yy + 3, s - 6, s - 6); c.set_source_rgba(*col, a); c.fill()

@prop('porta', lambda pr: {pr.get('id', 'porta'): (pr['x'], 1330 - 330)})
def porta(c, t, pr, est):
    x = pr['x']; col = cor(pr, 'cor', '#a07a64')
    rrect(c, x - 130, 1330 - 660, 260, 660, 12); fill_out(c, col)
    rrect(c, x - 100, 1330 - 620, 200, 260, 10); c.set_source_rgb(*darker(col, .9)); c.fill()
    rrect(c, x - 100, 1330 - 330, 200, 260, 10); c.set_source_rgb(*darker(col, .9)); c.fill()
    ellipse(c, x + 85, 1330 - 330, 14, 14); c.set_source_rgb(*YEL); c.fill()

# props de exterior e de época (registram-se no mesmo catálogo)
from . import props_exterior  # noqa: E402,F401

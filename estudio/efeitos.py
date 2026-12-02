"""Efeitos de motion: flash, glitch, tremida, zoom punch, estrelas, confete, brilho, onda de áudio, transição."""
import cairo, math, random
from .base import (W, H, hexc, rrect, ellipse, star, text, clamp01, eio, eout, lerp, CORAL, YEL, LIL, GREEN, WHITE, INK)

CONFETE = [CORAL, YEL, LIL, GREEN, hexc('#ff5c8a'), WHITE]

def dim(c, a=.7): c.set_source_rgba(.07, .05, .16, a); c.paint()

def layer(fn):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); fn(cairo.Context(s)); return s

def rect_tf(c, src, dst, k):
    """o que for desenhado pra caber em dst aparece no retângulo entre src e dst (ex.: janela saindo do monitor)"""
    x, y, w, h = (lerp(a, b, k) for a, b in zip(src, dst))
    c.translate(x, y); c.scale(w / dst[2], h / dst[3]); c.translate(-dst[0], -dst[1])

def tremida(lt, eventos):
    sx = sy = 0.0
    for ev in eventos:
        if ev['tipo'] == 'impacto':
            d = lt - ev['t']
            if 0 <= d < .45:
                a = ev.get('forca', 16) * math.exp(-d * 9); sx += a * math.sin(d * 95); sy += a * math.cos(d * 80)
    return sx, sy

def zoom_punch(lt, t0, forca=.12):
    d = lt - t0
    return 1 + forca * (1 - eout(d / .35)) if 0 <= d < .35 else 1.0

def flash(c, lt, t0, dur=.24):
    a = 1 - abs(lt - t0) / (dur / 2)
    if a > 0: c.set_source_rgba(1, 1, 1, a); c.paint()

def glitch(c, surf, lt, t0, dur=.35, seed=0):
    d = lt - t0
    if not (0 <= d < dur): return
    amount = 1 - d / dur
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); tc = cairo.Context(tmp); tc.set_source_surface(surf); tc.paint()
    rnd = random.Random(int(lt * 30) + seed)
    for _ in range(int(6 + 12 * amount)):
        y = rnd.uniform(0, H); h = rnd.uniform(15, 150); dx = rnd.uniform(-90, 90) * amount
        c.save(); c.rectangle(0, y, W, h); c.clip(); c.set_source_surface(tmp, dx, 0); c.paint(); c.restore()
        if rnd.random() < .5:
            c.rectangle(0, y, W, h * .3); c.set_source_rgba(*(CORAL if rnd.random() < .5 else hexc('#5ee6ff')), .35 * amount); c.fill()

def estrelas(c, lt, t0, pontos=None, gt=0.0):
    from .base import ease_out_back
    pontos = pontos or [(150, 560), (930, 600), (130, 1180), (940, 1250), (560, 420)]
    for i, (sx, sy) in enumerate(pontos):
        ph = clamp01((lt - t0 - i * .08) / .25)
        if ph > 0: star(c, sx, sy, 42 * ease_out_back(ph) * (.85 + .15 * math.sin(gt * 8 + i)))

def confete(c, lt, t0, ox, oy, n=46):
    dt = lt - t0
    if dt < 0 or dt > 1.8: return
    rnd = random.Random(11)
    for i in range(n):
        a = rnd.uniform(-math.pi * .95, -math.pi * .05); v = rnd.uniform(700, 1500)
        x = ox + math.cos(a) * v * dt; y = oy + math.sin(a) * v * dt + 1600 * dt * dt
        c.save(); c.translate(x, y); c.rotate(dt * rnd.uniform(-12, 12))
        c.rectangle(-9, -5, 18, 10); c.set_source_rgba(*CONFETE[i % len(CONFETE)], clamp01(1.8 - dt)); c.fill(); c.restore()

def brilho(c, lt, t0, x, y):
    if abs(lt - t0) < .25:
        p = (lt - t0 + .25) / .5
        ellipse(c, x, y, 20 + 60 * p, 20 + 60 * p); c.set_source_rgba(*YEL, 1 - p); c.set_line_width(8); c.stroke()

def onda_audio(c, lt, t0, nivel, gt, x=880, y=700, t1=None):
    if lt < t0 or (t1 is not None and lt > t1): return
    a = clamp01((lt - t0) / .3)
    c.save(); c.translate(x, y); c.scale(a, a); c.translate(-880, -700)
    rrect(c, 700, 500, 360, 400, 36); c.set_source_rgba(*INK, .85); c.fill()
    n = 11; amp = .25 + .75 * nivel
    for i in range(n):
        hh = 30 + 190 * amp * abs(math.sin(gt * 7 + i * .9)) * (1 - abs(i - n / 2) / (n * .75))
        rrect(c, 722 + i * 30, 760 - hh / 2, 18, hh, 9); c.set_source_rgb(*(YEL if i % 2 else CORAL)); c.fill()
    if int(gt * 2) % 2: ellipse(c, 745, 560, 16, 16); c.set_source_rgb(*hexc('#ff4d5e')); c.fill()
    text(c, "REC", 812, 560, 40, WHITE, stroke=7)
    c.restore()

def transicao(c, lt, dur, primeira, ultima, cor=CORAL):
    """faixa colorida varrendo a tela entre as cenas"""
    if not primeira and lt < .22:
        c.rectangle(W * eio(lt / .22), 0, W, H); c.set_source_rgb(*cor); c.fill()
    if not ultima and lt > dur - .16:
        c.rectangle(0, 0, W * eio((lt - (dur - .16)) / .16), H); c.set_source_rgb(*cor); c.fill()

def luz(c, lt, t0, x, y, dur=1.6, gt=0.0, cor=(1, .95, .75), raio=260):
    """luz serena (cura, presença): brilho que cresce e some, raios girando devagar e partículas subindo"""
    d = lt - t0
    if not (0 <= d < dur): return
    a = clamp01(d / .35) * clamp01((dur - d) / .5)
    for r, al in ((raio * 1.25, .10), (raio * .85, .18), (raio * .5, .3)):
        ellipse(c, x, y, r * (.85 + .15 * a), r * (.85 + .15 * a)); c.set_source_rgba(*cor, al * a); c.fill()
    c.save(); c.translate(x, y); c.rotate(gt * .25)
    for i in range(10):
        c.save(); c.rotate(i * math.pi / 5); c.move_to(0, 0); c.line_to(raio * 1.6, -18); c.line_to(raio * 1.6, 18); c.close_path()
        c.set_source_rgba(*cor, .10 * a); c.fill(); c.restore()
    c.restore()
    rnd = random.Random(21)
    for i in range(18):
        px = x + rnd.uniform(-raio * .8, raio * .8); py = y + raio * .4 - ((d * rnd.uniform(90, 180) + rnd.uniform(0, 200)) % (raio * 1.4))
        ellipse(c, px, py, 5, 5); c.set_source_rgba(*cor, .8 * a); c.fill()

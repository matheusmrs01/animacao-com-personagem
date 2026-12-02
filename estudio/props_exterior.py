"""Props de exterior e de época (céu, colinas, grama, oliveira, rocha, areia, casa de pedra, chuva, enchente).

Genéricos: servem para qualquer cenário ao ar livre (campo, vilarejo, histórias antigas).
Props com evento no tempo (casa que cai, chuva que começa, água que sobe) usam o tempo da cena
(`est['lt']`, em segundos desde o começo da cena); no preview, sem cena, usam o tempo global.
"""
import math, random
from .props import prop, cor
from .base import hexc, darker, rrect, ellipse, smooth, poly, fill_out, clamp01, eio, lerp

def _lt(t, est): return (est or {}).get('lt', t)

def _mix(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))

# ---------------- céu ----------------
CEUS = {
    'dia': ('#8fd3ff', '#d8f1ff', '#ffe27a'),
    'tarde': ('#f6a96b', '#ffe0b0', '#fff1c4'),
    'noite': ('#1e2350', '#3b3f7a', '#fff3c4'),
    'tempestade': ('#4a5068', '#7a8094', None),
}

def _nuvem(c, cx, cy, s, col, a=1.0):
    for dx, dy, r in ((-60, 8, 42), (-15, -14, 56), (40, 0, 46), (80, 14, 32)):
        ellipse(c, cx + dx * s, cy + dy * s, r * s, r * s * .82)
    c.set_source_rgba(*col, a); c.fill()

@prop('ceu')
def ceu(c, t, pr, est):
    """céu do topo até `ate` (padrão 1330): periodo dia/tarde/noite/tempestade; nuvens andando;
    `relampagos`: lista de tempos da cena com clarão (só na tempestade)"""
    per = pr.get('periodo', 'dia'); topo, baixo, astro = CEUS.get(per, CEUS['dia'])
    ate = pr.get('ate', 1330); topo, baixo = hexc(pr.get('topo', topo)), hexc(pr.get('baixo', baixo))
    n = 24
    for i in range(n):
        c.rectangle(0, ate * i / n, 1080, ate / n + 1); c.set_source_rgb(*_mix(topo, baixo, i / (n - 1))); c.fill()
    if astro and pr.get('astro', True):
        ax, ay = pr.get('astro_x', 820), pr.get('astro_y', 300)
        for r, a in ((120, .12), (90, .2)): ellipse(c, ax, ay, r, r); c.set_source_rgba(*hexc(astro), a); c.fill()
        ellipse(c, ax, ay, 64, 64); c.set_source_rgb(*hexc(astro)); c.fill()
    rnd = random.Random(pr.get('semente', 4)); ncl = pr.get('nuvens', 4 if per != 'tempestade' else 7)
    ncol = hexc('#ffffff') if per != 'tempestade' else hexc('#5d6378')
    vel = 14 if per != 'tempestade' else 38
    for i in range(ncl):
        y = rnd.uniform(120, ate * .45); s = rnd.uniform(.8, 1.5) if per != 'tempestade' else rnd.uniform(1.4, 2.2)
        x = (rnd.uniform(0, 1400) + t * vel * (.7 + .3 * s)) % 1500 - 210
        _nuvem(c, x, y, s, ncol, .9 if per != 'noite' else .25)
    if per == 'noite':
        for i in range(30):
            sx, sy = rnd.uniform(20, 1060), rnd.uniform(30, ate * .6); tw = .5 + .5 * math.sin(t * 3 + i)
            ellipse(c, sx, sy, 2.5 + 2 * tw, 2.5 + 2 * tw); c.set_source_rgba(1, 1, .85, .4 + .5 * tw); c.fill()
    if per == 'tempestade':
        lt = _lt(t, est)
        for tr in pr.get('relampagos', []):
            d = lt - tr
            if 0 <= d < .35:
                a = (1 - d / .35) * (.55 if int(d * 20) % 2 == 0 else .25)
                c.rectangle(0, 0, 1080, ate); c.set_source_rgba(1, 1, .95, a); c.fill()

# ---------------- terreno ----------------
@prop('colinas')
def colinas(c, t, pr, est):
    """2 ou 3 camadas de morros até o chão; `y` = linha do horizonte; cores `longe`, `meio`, `perto`"""
    y = pr.get('y', 1000); base = pr.get('base', 1340)
    camadas = [('longe', '#a7c99a', 0, 90), ('meio', '#8bbd7e', 1, 140), ('perto', '#79ad6a', 2, 200)]
    for k, padrao, i, amp in camadas[:pr.get('camadas', 3)]:
        yy = y + i * 90; ph = pr.get('fase', 0) + i * 1.7
        pts = [(-40, base + 400), (-40, yy)]
        for j in range(0, 13):
            x = -40 + j * 100; pts.append((x, yy - amp * .5 * (1 + math.sin(j * .9 + ph)) * (.6 + .4 * math.sin(j * .37 + i))))
        pts += [(1120, yy), (1120, base + 400)]
        poly(c, pts); c.set_source_rgb(*cor(pr, k, padrao)); c.fill()

@prop('monte')
def monte(c, t, pr, est):
    """um monte grande ao fundo (para 'subiu ao monte'), com caminho em zigue-zague"""
    x, y, w, h = pr.get('x', 540), pr.get('y', 1330), pr.get('w', 1100), pr.get('h', 640)
    smooth(c, [(x - w / 2, y), (x - w * .28, y - h * .55), (x - w * .06, y - h), (x + w * .14, y - h * .92),
               (x + w * .34, y - h * .5), (x + w / 2, y), (x, y + 60)])
    fill_out(c, cor(pr, 'cor', '#9bb57f'), sombra=False)
    c.set_source_rgba(1, 1, 1, .25); c.set_line_width(10)
    c.move_to(x - w * .2, y - 20); c.line_to(x + w * .08, y - h * .3); c.line_to(x - w * .1, y - h * .55); c.line_to(x, y - h * .8)
    c.stroke()

@prop('grama')
def grama(c, t, pr, est):
    """tufos de grama balançando ao vento numa faixa (x0..x1, y); `vento` aumenta o balanço"""
    rnd = random.Random(pr.get('semente', 2)); y = pr.get('y', 1330); vento = pr.get('vento', 1.0)
    col = cor(pr, 'cor', '#5f9a52')
    for i in range(pr.get('n', 26)):
        x = rnd.uniform(pr.get('x0', 0), pr.get('x1', 1080)); yy = y + rnd.uniform(0, pr.get('faixa', 60))
        for k in (-1, 0, 1):
            sw = (.12 + .1 * vento) * math.sin(t * (1.4 + .8 * vento) + i * .7)
            L = 34 + 10 * (k == 0)
            c.move_to(x + k * 9 - 5, yy); c.line_to(x + k * 9 + 5, yy)
            c.line_to(x + k * 14 + L * math.sin(sw + k * .35), yy - L * math.cos(sw + k * .35)); c.close_path()
        c.set_source_rgb(*col); c.fill()

@prop('rocha', lambda pr: {pr.get('id', 'rocha'): (pr['x'], pr['y'] - pr.get('h', 160))})
def rocha(c, t, pr, est):
    x, y, w, h = pr['x'], pr['y'], pr.get('w', 360), pr.get('h', 160)
    col = cor(pr, 'cor', '#8d8a96')
    smooth(c, [(x - w / 2, y), (x - w * .42, y - h * .7), (x - w * .1, y - h), (x + w * .3, y - h * .85), (x + w / 2, y - h * .2), (x + w * .45, y)])
    fill_out(c, col)
    poly(c, [(x - w * .1, y - h), (x + w * .3, y - h * .85), (x + w * .1, y - h * .55)]); c.set_source_rgba(1, 1, 1, .14); c.fill()
    for dx in (-.2, .15):
        c.move_to(x + w * dx, y - h * .6); c.line_to(x + w * (dx + .07), y - h * .3)
        c.set_source_rgb(*darker(col, .8)); c.set_line_width(5); c.stroke()

@prop('areia')
def areia(c, t, pr, est):
    """faixa/monte de areia (x0..x1) com grãos se movendo devagar"""
    x0, x1, y, h = pr.get('x0', 0), pr.get('x1', 1080), pr['y'], pr.get('h', 90)
    col = cor(pr, 'cor', '#e8cf95')
    smooth(c, [(x0, y + 40), (x0 + (x1 - x0) * .2, y - h * .7), (x0 + (x1 - x0) * .55, y - h), (x0 + (x1 - x0) * .85, y - h * .6), (x1, y + 40), ((x0 + x1) / 2, y + 120)])
    fill_out(c, col, sombra=False)
    rnd = random.Random(9)
    for i in range(18):
        gx = x0 + ((rnd.uniform(0, 1) * (x1 - x0) + t * 6) % (x1 - x0)); gy = y - rnd.uniform(0, h * .6) + 20
        ellipse(c, gx, gy, 3, 3); c.set_source_rgb(*darker(col, .85)); c.fill()

# ---------------- árvores ----------------
@prop('oliveira', lambda pr: {pr.get('id', 'oliveira'): (pr['x'], pr['y'] - 300 * pr.get('escala', 1))})
def oliveira(c, t, pr, est):
    """oliveira: tronco retorcido e copa cinza-esverdeada balançando"""
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1); vento = pr.get('vento', 1.0)
    c.save(); c.translate(x, y); c.scale(s, s)
    tronco = cor(pr, 'tronco', '#7a5a3e')
    poly(c, [(-26, 0), (-14, -90), (-34, -170), (-6, -240), (14, -240), (2, -170), (26, -100), (30, 0)]); fill_out(c, tronco)
    sw = (.025 + .02 * vento) * math.sin(t * (1.1 + .5 * vento))
    c.rotate(sw)
    folha = cor(pr, 'folha', '#8aa476')
    for dx, dy, rx, ry in ((-90, -270, 90, 62), (0, -320, 110, 74), (95, -275, 92, 62), (-40, -230, 80, 50), (55, -235, 84, 52)):
        ellipse(c, dx, dy, rx, ry)
    fill_out(c, folha)
    rnd = random.Random(1)
    for i in range(16):
        lx, ly = rnd.uniform(-150, 150), rnd.uniform(-360, -220)
        ellipse(c, lx, ly, 14, 7); c.set_source_rgb(*darker(folha, .82)); c.fill()
    c.restore()

@prop('palmeira', lambda pr: {pr.get('id', 'palmeira'): (pr['x'], pr['y'] - 420 * pr.get('escala', 1))})
def palmeira(c, t, pr, est):
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1)
    c.save(); c.translate(x, y); c.scale(s, s)
    for i in range(9):
        rrect(c, -18 + i * 1.5, -46 * (i + 1), 36, 50, 14); fill_out(c, cor(pr, 'tronco', '#9a7650'), sombra=(i == 0))
    c.translate(12, -430)
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * .5 + .07 * math.sin(t * 1.3 + k)
        c.save(); c.rotate(a + math.pi / 2); ellipse(c, 0, -95, 26, 100); c.restore()
    fill_out(c, cor(pr, 'folha', '#4f9a5a'))
    c.restore()

# ---------------- construções ----------------
def _casa_anc(pr):
    s = pr.get('escala', 1); return {pr.get('id', 'casa'): (pr['x'], pr['y'] - 200 * s), pr.get('id', 'casa') + '_porta': (pr['x'] - 40 * s, pr['y'])}

@prop('casa_pedra', _casa_anc)
def casa_pedra(c, t, pr, est):
    """casa de pedra de teto plano (estilo antigo). `cai_em` (s da cena): a casa entorta, afunda e desmorona,
    soltando poeira; `treme_de` (s): começa a tremer antes de cair"""
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1); lt = _lt(t, est)
    parede, pedra = cor(pr, 'parede', '#d9c4a0'), cor(pr, 'pedra', '#c2a982')
    cai = pr.get('cai_em'); k = clamp01((lt - cai) / 1.2) if cai is not None else 0
    treme = pr.get('treme_de')
    dx = 0
    if treme is not None and lt >= treme and k == 0: dx = 4 * math.sin(lt * 60)
    c.save(); c.translate(x + dx, y); c.scale(s, s)
    if k > 0:   # entorta e afunda
        c.translate(0, 120 * eio(k)); c.rotate(.35 * eio(k) * pr.get('lado', 1)); c.scale(1, 1 - .45 * eio(k))
    rrect(c, -170, -300, 340, 300, 10); fill_out(c, parede)
    rnd = random.Random(pr.get('semente', 3))
    for i in range(14):
        bx, by = rnd.uniform(-150, 110), rnd.uniform(-280, -30)
        rrect(c, bx, by, rnd.uniform(34, 56), rnd.uniform(18, 26), 6); c.set_source_rgb(*pedra); c.fill()
    rrect(c, -190, -330, 380, 40, 8); fill_out(c, cor(pr, 'teto', '#9c7a52'))
    rrect(c, -70, -150, 70, 150, 30); c.set_source_rgb(*cor(pr, 'porta', '#6e4a2c')); c.fill()
    rrect(c, 50, -230, 70, 60, 10); c.set_source_rgb(*hexc('#3a2a1e')); c.fill()
    c.restore()
    if cai is not None and 0 < lt - cai < 2.2:   # pedras e poeira
        d = lt - cai; rnd = random.Random(7)
        for i in range(14):
            px = x + rnd.uniform(-160, 160) * s + rnd.uniform(-120, 120) * d; py = y - rnd.uniform(80, 300) * s + 500 * d * d
            if py < y + 30:
                rrect(c, px, py, 26 * s, 18 * s, 5); c.set_source_rgb(*pedra); c.fill()
        a = clamp01(1 - d / 2.2) * .55
        for i in range(8):
            ellipse(c, x + (i - 3.5) * 60 * s, y - 30 - 60 * d, (60 + 80 * d) * s, (40 + 40 * d) * s); c.set_source_rgba(*hexc('#d8cbb3'), a); c.fill()

# ---------------- clima ----------------
@prop('chuva')
def chuva(c, t, pr, est):
    """chuva inclinada pelo vento. `de`/`ate` (s da cena), `forca` 0..1 (sobe em 1 s), `vento` (inclinação)"""
    lt = _lt(t, est); de, ate = pr.get('de', 0), pr.get('ate', 1e9)
    k = clamp01((lt - de) / 1.0) * clamp01((ate - lt) / .6) * pr.get('forca', 1.0)
    if k <= 0: return
    vento = pr.get('vento', .25); n = int(160 * k); rnd = random.Random(5)
    c.set_line_width(4); c.set_source_rgba(*hexc(pr.get('cor', '#dfe9ff')), .55)
    for i in range(n):
        sp = rnd.uniform(1500, 2100); x0 = rnd.uniform(-200, 1180); ph = rnd.uniform(0, 1)
        yy = ((ph * 2100 + t * sp) % 2100) - 100; xx = x0 + vento * yy
        c.move_to(xx, yy); c.line_to(xx + vento * 46, yy + 46)
    c.stroke()

@prop('enchente')
def enchente(c, t, pr, est):
    """água que sobe a partir de `de` (s da cena) até `nivel` px acima de `y`, em `dur` s, com ondas andando"""
    lt = _lt(t, est); de = pr.get('de', 0); k = eio(clamp01((lt - de) / pr.get('dur', 2.5)))
    if k <= 0: return
    y = pr.get('y', 1500); top = y - pr.get('nivel', 160) * k; x0, x1 = pr.get('x0', 0), pr.get('x1', 1080)
    col = cor(pr, 'cor', '#6a8fb8')
    pts = [(x0, 1920)]
    for j in range(0, 23):
        xx = x0 + (x1 - x0) * j / 22; pts.append((xx, top + 12 * math.sin(xx / 60 - t * 4)))
    pts.append((x1, 1920)); poly(c, pts); c.set_source_rgba(*col, .92); c.fill()
    for j in range(6):
        xx = x0 + ((j * 190 + t * 90) % (x1 - x0)); c.move_to(xx, top + 30); c.line_to(xx + 60, top + 30)
    c.set_source_rgba(1, 1, 1, .5); c.set_line_width(6); c.stroke()

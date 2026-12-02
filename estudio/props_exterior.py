"""Props de exterior e de época (céu, colinas, grama, oliveira, rocha, areia, casa de pedra, chuva, enchente).

Genéricos: servem para qualquer cenário ao ar livre (campo, vilarejo, histórias antigas).
Props com evento no tempo (casa que cai, chuva que começa, água que sobe) usam o tempo da cena
(`est['lt']`, em segundos desde o começo da cena); no preview, sem cena, usam o tempo global.
"""
import math, random
from .props import prop, cor
from .base import hexc, darker, rrect, ellipse, smooth, poly, fill_out, line, clamp01, eio, lerp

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

# ---------------- interior antigo ----------------
@prop('pedras_parede')
def pedras_parede(c, t, pr, est):
    """textura de pedras numa parede (x0..x1, y0..y1)"""
    rnd = random.Random(pr.get('semente', 6)); col = cor(pr, 'cor', '#c9b089')
    for i in range(pr.get('n', 40)):
        x = rnd.uniform(pr.get('x0', 0), pr.get('x1', 1080)); y = rnd.uniform(pr.get('y0', 0), pr.get('y1', 1300))
        rrect(c, x, y, rnd.uniform(50, 90), rnd.uniform(26, 38), 10); c.set_source_rgb(*col); c.fill()

@prop('janela_arco', lambda pr: {pr.get('id', 'janela'): (pr['x'], pr['y'])})
def janela_arco(c, t, pr, est):
    """janela em arco sem vidro, com céu e nuvens andando; `periodo` dia/tarde/noite"""
    x, y, w, h = pr['x'], pr['y'], pr.get('w', 220), pr.get('h', 300)
    borda = cor(pr, 'borda', '#a88d66'); topo, baixo, _ = CEUS.get(pr.get('periodo', 'dia'), CEUS['dia'])
    def arco(m):
        c.move_to(x - w / 2 + m, y + h / 2 - m); c.line_to(x - w / 2 + m, y - h / 2 + w / 2)
        c.arc(x, y - h / 2 + w / 2, w / 2 - m, math.pi, 0); c.line_to(x + w / 2 - m, y + h / 2 - m); c.close_path()
    arco(0); fill_out(c, borda)
    c.save(); arco(18); c.clip()
    for i in range(12):
        c.rectangle(x - w, y - h / 2 + h * i / 12, 2 * w, h / 12 + 1); c.set_source_rgb(*_mix(hexc(topo), hexc(baixo), i / 11)); c.fill()
    _nuvem(c, x - w / 2 + ((t * 16) % (w + 160)) - 40, y - h * .15, .55, (1, 1, 1), .85)
    c.restore()

@prop('porta_arco', lambda pr: {pr.get('id', 'porta'): (pr['x'], pr.get('y', 1330) - pr.get('h', 520) / 2)})
def porta_arco(c, t, pr, est):
    """vão de porta em arco, com luz de fora entrando e poeira dourada flutuando"""
    x, y, w, h = pr['x'], pr.get('y', 1330), pr.get('w', 280), pr.get('h', 520)
    def arco(m):
        c.move_to(x - w / 2 + m, y); c.line_to(x - w / 2 + m, y - h + w / 2)
        c.arc(x, y - h + w / 2, w / 2 - m, math.pi, 0); c.line_to(x + w / 2 - m, y); c.close_path()
    arco(-20); c.set_source_rgb(*cor(pr, 'borda', '#a88d66')); c.fill()
    arco(0); c.set_source_rgb(*cor(pr, 'luz', '#fff1c9')); c.fill()
    rnd = random.Random(3)
    for i in range(10):
        px = x + rnd.uniform(-w / 2 + 20, w / 2 - 20) + 12 * math.sin(t * .8 + i); py = y - ((rnd.uniform(0, h) + t * 14) % h)
        ellipse(c, px, py, 4, 4); c.set_source_rgba(*hexc('#e8c46a'), .6); c.fill()

@prop('lamparina', lambda pr: {pr.get('id', 'lamparina'): (pr['x'], pr['y'] - 40)})
def lamparina(c, t, pr, est):
    """lamparina de barro com chama tremulando e halo"""
    x, y = pr['x'], pr['y']; fl = 1 + .12 * math.sin(t * 13) + .06 * math.sin(t * 29)
    for r, a in ((110, .10), (70, .16)): ellipse(c, x, y - 40, r * fl, r * fl); c.set_source_rgba(1, .85, .45, a); c.fill()
    smooth(c, [(x - 50, y), (x - 34, y - 26), (x + 30, y - 26), (x + 56, y - 14), (x + 36, y + 4)]); fill_out(c, cor(pr, 'barro', '#b9744a'))
    c.save(); c.translate(x + 44, y - 26); c.scale(1, fl)
    smooth(c, [(0, 0), (-12, -16), (0, -44), (12, -16)]); c.set_source_rgb(*hexc('#ffb347')); c.fill()
    smooth(c, [(0, 0), (-6, -10), (0, -26), (6, -10)]); c.set_source_rgb(*hexc('#fff1a8')); c.fill()
    c.restore()

@prop('cantaro', lambda pr: {pr.get('id', 'cantaro'): (pr['x'], pr['y'] - 110 * pr.get('escala', 1))})
def cantaro(c, t, pr, est):
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1); col = cor(pr, 'cor', '#c07a4e')
    c.save(); c.translate(x, y); c.scale(s, s)
    smooth(c, [(-30, -190), (-22, -160), (-70, -100), (-58, -10), (0, 0), (58, -10), (70, -100), (22, -160), (30, -190)]); fill_out(c, col)
    c.move_to(-60, -110); c.line_to(60, -110); c.set_source_rgb(*darker(col, .82)); c.set_line_width(8); c.stroke()
    c.restore()

@prop('banco')
def banco(c, t, pr, est):
    x, y, w = pr['x'], pr.get('y', 1420), pr.get('w', 300); col = cor(pr, 'cor', '#8a6a46')
    rrect(c, x - w / 2, y - 90, w, 30, 8); fill_out(c, col)
    for dx in (-w / 2 + 30, w / 2 - 50): rrect(c, x + dx, y - 64, 22, 64, 6); fill_out(c, darker(col, .85))

# ---------------- vilarejo ----------------
@prop('poco', lambda pr: {pr.get('id', 'poco'): (pr['x'], pr['y'] - 160)})
def poco(c, t, pr, est):
    """poço de pedra com balde balançando na corda"""
    x, y = pr['x'], pr['y']; pedra = cor(pr, 'pedra', '#b8a07c')
    rrect(c, x - 130, y - 150, 260, 150, 16); fill_out(c, pedra)
    rnd = random.Random(2)
    for i in range(8): rrect(c, x - 115 + rnd.uniform(0, 190), y - 135 + rnd.uniform(0, 110), 44, 22, 6); c.set_source_rgb(*darker(pedra, .88)); c.fill()
    ellipse(c, x, y - 150, 130, 26); c.set_source_rgb(*hexc('#3a3040')); c.fill()
    for dx in (-110, 110): rrect(c, x + dx - 10, y - 330, 20, 190, 6); fill_out(c, hexc('#7a5a3e'))
    rrect(c, x - 125, y - 340, 250, 20, 8); fill_out(c, hexc('#7a5a3e'))
    sw = 10 * math.sin(t * 1.3)
    c.move_to(x, y - 330); c.line_to(x + sw, y - 220); c.set_source_rgb(*hexc('#5a4630')); c.set_line_width(4); c.stroke()
    rrect(c, x + sw - 24, y - 222, 48, 40, 8); fill_out(c, hexc('#8a6a46'))

@prop('estrada')
def estrada(c, t, pr, est):
    """caminho de terra em perspectiva, do horizonte (y0) até embaixo"""
    y0, x0, larg = pr.get('y0', 1150), pr.get('x', 620), pr.get('largura', 520)
    poly(c, [(x0 - 30, y0), (x0 + 30, y0), (x0 + larg / 2 + 200, 1920), (x0 - larg / 2 - 100, 1920)])
    c.set_source_rgb(*cor(pr, 'cor', '#d8c08e')); c.fill()
    rnd = random.Random(4)
    for i in range(14):
        yy = y0 + rnd.uniform(40, 700); k = (yy - y0) / 770
        ellipse(c, x0 + rnd.uniform(-.4, .4) * larg * k, yy, 8 + 14 * k, 4 + 6 * k); c.set_source_rgb(*hexc('#bda271')); c.fill()

# ---------------- campo ----------------
def _espiga(c, x, y, L, ang, col, grao):
    tx, ty = x + L * math.sin(ang), y - L * math.cos(ang)
    c.move_to(x, y); c.line_to(tx, ty); c.set_source_rgb(*col); c.set_line_width(4); c.stroke()
    c.save(); c.translate(tx, ty); c.rotate(ang)
    for i in range(5):
        for sx in (-1, 1):
            ellipse(c, sx * 6, -i * 11, 6, 9)
    ellipse(c, 0, -58, 5, 9); c.set_source_rgb(*grao); c.fill()
    c.restore()

@prop('trigal')
def trigal(c, t, pr, est):
    """plantação de trigo maduro (y0 = começo, ao fundo; y1 = frente) com ondas de vento passando"""
    y0, y1 = pr.get('y0', 1150), pr.get('y1', 1500); x0, x1 = pr.get('x0', -40), pr.get('x1', 1120)
    col = cor(pr, 'cor', '#d9b55a'); haste = darker(col, .8); grao = cor(pr, 'grao', '#e8c46a')
    poly(c, [(x0, y0 + 30), (x1, y0 + 30), (x1, 1920), (x0, 1920)]); c.set_source_rgb(*darker(col, .92)); c.fill()
    rnd = random.Random(pr.get('semente', 12)); vento = pr.get('vento', 1.0)
    linhas = pr.get('linhas', 6)
    for r in range(linhas):
        k = r / max(1, linhas - 1); y = lerp(y0, y1, k); L = lerp(50, 120, k)
        n = int(lerp(34, 16, k))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + rnd.uniform(-.3, .3)) / n
            onda = math.sin(x / 140 - t * 2.2 * vento + r * .4)
            _espiga(c, x, y + rnd.uniform(-8, 8), L, .08 * vento * onda + rnd.uniform(-.05, .05), haste, darker(grao, .9 + .1 * k))

# ---------------- água ----------------
@prop('rio', lambda pr: {pr.get('id', 'rio'): (pr.get('x_ancora', 540), (pr.get('y0', 1300) + pr.get('y1', 1560)) / 2)})
def rio(c, t, pr, est):
    """rio atravessando a tela (faixa y0..y1, margens onduladas) com a água correndo e brilhos"""
    y0, y1 = pr.get('y0', 1300), pr.get('y1', 1560); col = cor(pr, 'cor', '#5f9cc2')
    top = [(x, y0 + 14 * math.sin(x / 170 + 1)) for x in range(-40, 1161, 60)]
    bot = [(x, y1 + 18 * math.sin(x / 210)) for x in range(1160, -41, -60)]
    poly(c, top + bot); c.set_source_rgb(*col); c.fill()
    poly(c, top + [(x, y + 26) for x, y in reversed(top)]); c.set_source_rgba(*darker(col, .8), .6); c.fill()
    rnd = random.Random(14); vel = pr.get('velocidade', 60) * pr.get('sentido', 1)
    for i in range(16):
        yy = rnd.uniform(y0 + 40, y1 - 20); L = rnd.uniform(40, 110)
        xx = (rnd.uniform(0, 1300) + t * vel * (.6 + .6 * (yy - y0) / (y1 - y0))) % 1300 - 110
        c.move_to(xx, yy); c.line_to(xx + L, yy)
    c.set_source_rgba(1, 1, 1, .45); c.set_line_width(6); c.stroke()
    for i in range(8):
        bx, by = rnd.uniform(0, 1080), rnd.uniform(y0 + 30, y1 - 20); a = .5 + .5 * math.sin(t * 3 + i * 1.7)
        ellipse(c, bx, by, 5 * a + 1, 5 * a + 1); c.set_source_rgba(1, 1, .9, .7 * a); c.fill()

@prop('junco')
def junco(c, t, pr, est):
    """touceira de juncos/caniços na beira da água, balançando"""
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1); col = cor(pr, 'cor', '#6f9a4e')
    c.save(); c.translate(x, y); c.scale(s, s)
    for k in range(7):
        a = (k - 3) * .12 + .06 * math.sin(t * 1.5 + k); L = 170 + 40 * (k % 3)
        c.save(); c.rotate(a)
        rrect(c, -5, -L, 10, L, 5); c.set_source_rgb(*col); c.fill()
        if k % 2 == 0: rrect(c, -10, -L - 10, 20, 54, 10); c.set_source_rgb(*hexc('#8a5a36')); c.fill()
        c.restore()
    c.restore()

# ---------------- leito e telhado ----------------
_CACHE_P = {}
def _personagem(pid):
    if pid not in _CACHE_P:
        from .personagem import Personagem
        _CACHE_P[pid] = Personagem.carregar(pid)
    return _CACHE_P[pid]

def _leito_y(pr, lt):
    y = pr['y']; de = pr.get('desce_de')
    if de is None: return y
    alto = pr.get('y_alto', 300); k = eio(clamp01((lt - de) / pr.get('desce_dur', 2.5)))
    return lerp(alto, y, k)

@prop('leito', lambda pr: {pr.get('id', 'leito'): (pr['x'], pr['y'] - 60)})
def leito(c, t, pr, est):
    """esteira/maca de madeira e pano. `deitado`: id do personagem deitado nela (some a partir de `levanta_em`).
    `desce_de` (s da cena): o leito desce do alto (`y_alto`) pendurado em cordas até `y`, em `desce_dur` s"""
    lt = _lt(t, est); x = pr['x']; y = _leito_y(pr, lt); w = pr.get('w', 520)
    if pr.get('desce_de') is not None and lt < pr['desce_de']: return     # ainda lá em cima, fora de vista
    pano, pau = cor(pr, 'pano', '#e6d6b4'), cor(pr, 'madeira', '#8a6a46')
    if pr.get('desce_de') is not None and y < pr['y'] - 2 or pr.get('cordas'):
        for dx in (-w / 2 + 20, w / 2 - 20):
            c.move_to(x + dx, y - 30); c.line_to(x + dx * .6, -50)
        c.set_source_rgb(*hexc('#6e5a40')); c.set_line_width(5); c.stroke()
    quem = pr.get('deitado'); lev = pr.get('levanta_em')
    if quem and (lev is None or lt < lev):
        p = _personagem(quem); s = pr.get('escala_p', .72)
        c.save(); c.translate(x + w * .42, y - 52); c.rotate(-math.pi / 2)
        p.de_pe(c, 0, 0, s, expr=pr.get('expressao', p.expr_padrao), blink=(t % 4.1) < .1)
        c.restore()
        rrect(c, x - w / 2 + 60, y - 100, w * .62, 60, 22); fill_out(c, cor(pr, 'coberta', '#b9a27a'))   # coberta nas pernas
    rrect(c, x - w / 2, y - 36, w, 32, 10); fill_out(c, pano)
    for dx in (-w / 2 - 30, w / 2 - 10):
        rrect(c, x + dx, y - 26, 40, 16, 8); fill_out(c, pau)
    rrect(c, x - w / 2 - 20, y - 14, w + 40, 12, 6); c.set_source_rgb(*pau); c.fill()

@prop('telhado_aberto')
def telhado_aberto(c, t, pr, est):
    """forro de vigas e telhas no alto da sala; a partir de `abre_em` (s da cena) as telhas do meio saem
    (caem pedaços) e abre um buraco com o céu e a luz entrando"""
    lt = _lt(t, est); y = pr.get('y', 0); h = pr.get('h', 170); cx, larg = pr.get('x', 540), pr.get('largura', 420)
    viga, telha = cor(pr, 'viga', '#7a5a3e'), cor(pr, 'telha', '#b5653f')
    c.rectangle(0, y, 1080, h); c.set_source_rgb(*telha); c.fill()
    for i in range(10):
        c.rectangle(0, y + 14 + i * 18, 1080, 5); c.set_source_rgb(*darker(telha, .85)); c.fill()
    ab = pr.get('abre_em'); k = eio(clamp01((lt - ab) / 1.2)) if ab is not None else 0
    if k > 0:
        w = larg * k
        c.rectangle(cx - w / 2, y, w, h); c.set_source_rgb(*hexc('#9fd8ff')); c.fill()
        poly(c, [(cx - w / 2, y + h), (cx + w / 2, y + h), (cx + w * .9, 1330), (cx - w * .9, 1330)])
        c.set_source_rgba(1, .96, .8, .16 * k); c.fill()
        rnd = random.Random(5); d = lt - ab
        for i in range(10):
            py = y + h + 700 * (d - i * .1) ** 2 if d > i * .1 else -100
            if 0 < py < 1300:
                rrect(c, cx + rnd.uniform(-larg / 2, larg / 2), py, 34, 18, 6); c.set_source_rgb(*telha); c.fill()
    for i in range(6):
        c.rectangle(i * 216 - 10, y, 22, h + 10); c.set_source_rgb(*viga); c.fill()
    c.rectangle(0, y + h - 6, 1080, 26); c.set_source_rgb(*viga); c.fill()

# ---------------- carga ----------------
@prop('fardo', lambda pr: {pr.get('id', 'fardo'): (pr['x'], pr['y'] - 90 * pr.get('escala', 1))})
def fardo(c, t, pr, est):
    """trouxa de pano amarrada (carga pesada), com leve balanço; `escala` aumenta o peso visual"""
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1); col = cor(pr, 'cor', '#a8875e')
    c.save(); c.translate(x, y); c.scale(s, s); c.rotate(.03 * math.sin(t * 1.2 + x))
    smooth(c, [(-110, 0), (-120, -90), (-60, -170), (40, -175), (115, -100), (110, 0)]); fill_out(c, col)
    line(c, [(-100, -110), (0, -95), (105, -115)], darker(col, .7), 9)
    line(c, [(-10, -175), (-4, -95), (6, 0)], darker(col, .7), 9)
    smooth(c, [(-20, -175), (-40, -215), (0, -200), (40, -220), (20, -172)]); fill_out(c, darker(col, .85))
    c.restore()

@prop('jugo', lambda pr: {pr.get('id', 'jugo'): (pr['x'], pr['y'] - 60 * pr.get('escala', 1))})
def jugo(c, t, pr, est):
    """jugo de madeira (a peça que une dois bois para puxarem juntos), com as duas alças em U"""
    x, y, s = pr['x'], pr['y'], pr.get('escala', 1); col = cor(pr, 'cor', '#9a7048')
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -260, -110, 520, 46, 22); fill_out(c, col)
    for dx in (-150, 150):
        c.move_to(dx - 60, -70); c.curve_to(dx - 60, 10, dx + 60, 10, dx + 60, -70)
        c.set_source_rgb(*darker(col, .8)); c.set_line_width(16); c.stroke()
    ellipse(c, 0, -88, 16, 16); c.set_source_rgb(*darker(col, .7)); c.fill()
    c.restore()

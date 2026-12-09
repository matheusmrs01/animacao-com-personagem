"""Personagem no estilo do estúdio (flat, cabeça de quadrado arredondado, olhos de ponto), lido de um JSON.

Todo personagem é desenhado pelas mesmas funções; o JSON muda só proporções, cabelo, roupa, acessórios e cores.
Uso:  p = Personagem.carregar('joao');  p.de_pe(c, x, y, escala, ...);  p.sentado_pc(c, ...)
"""
import random, cairo, math
from .base import (hexc, darker, C, COR, rrect, ellipse, smooth, poly, fill_out, limb, line, achar, ler_json)

OC, BOCA, LINGUA = hexc('#2a1d2e'), hexc('#5b1616'), hexc('#e0606a')
ESCURO = hexc('#2a2a33')

CABELOS = ['cacheado', 'volumoso', 'baguncado', 'liso', 'reto', 'longo', 'coque', 'rabo', 'careca', 'bone', 'capuz',
           'ombros']
ROUPAS = ['moletom', 'camiseta', 'camisa', 'avental', 'jaleco', 'vestido', 'tunica', 'pele']
PERNAS = ['calca', 'bermuda', 'saia']
ACESSORIOS = ['fone_mic', 'fone', 'oculos', 'brinco', 'barba', 'barba_curta', 'manto', 'veu', 'filacterio', 'asas', 'bigode', 'sardas']
CALCADOS = ['tenis', 'sandalia', 'descalco']
ESTAMPAS = ['controle', 'estrela', 'coracao', 'raio', 'folha', None]
EXPRESSOES = ['feliz', 'surpreso', 'piscadinha', 'concentrado', 'orgulhoso', 'triste', 'bravo', 'falando', 'sereno',
              'olhos_fechados', 'orando', 'serio']

# brow = (sobe/desce esq, inclinação esq, sobe/desce dir, inclinação dir)
EXPR = {
    'feliz':       dict(eyes=('dot', 'dot'), brow=(0, 5, 0, 5), mouth='aberta'),
    'surpreso':    dict(eyes=('big', 'big'), brow=(-16, -4, -16, -4), mouth='O'),
    'piscadinha':  dict(eyes=('fechado', 'dot'), brow=(4, 6, -14, 2), mouth='canto'),
    'concentrado': dict(eyes=('estreito', 'estreito'), brow=(6, 10, 6, 10), mouth='lingua'),
    'orgulhoso':   dict(eyes=('fechado', 'fechado'), brow=(-8, 1, -8, 1), mouth='sorriso', blush=0.6),
    'triste':      dict(eyes=('dot', 'dot'), brow=(-4, -9, -4, -9), mouth='triste'),
    'bravo':       dict(eyes=('estreito', 'estreito'), brow=(8, 14, 8, 14), mouth='fechada_reta'),
    'falando':     dict(eyes=('dot', 'dot'), brow=(-2, 4, -2, 4), mouth='meia'),
    'sereno':      dict(eyes=('dot', 'dot'), brow=(-7, -1, -7, -1), mouth='leve', blush=.25),
    'olhos_fechados': dict(eyes=('baixo', 'baixo'), brow=(-6, -6, -6, -6), mouth='leve', blush=.2),   # quem não enxerga
    'orando':      dict(eyes=('baixo', 'baixo'), brow=(-4, 0, -4, 0), mouth='leve', blush=.3),
    'serio':       dict(eyes=('dot', 'dot'), brow=(4, 5, 4, 5), mouth='fechada_reta', blush=.15),
}

# chaves de cor do JSON -> chaves internas
MAPA_COR = dict(pele='skin', cabelo='hair', roupa='hoodie', roupa_detalhe='pocket', calca='jeans', sapato='shoe',
                acento='accent', assinatura='sig', estampa='estampa', avental='avental',
                faixa='faixa', manto='manto', veu='veu', barba='barba')

D = {}          # proporções do personagem ativo (usar() preenche)

class Personagem:
    def __init__(self, spec, id_=None):
        self.spec = spec; self.id = id_ or spec.get('id') or spec.get('nome', 'x').lower()
        cp = spec.get('corpo', {})
        self.d = dict(head=tuple(cp.get('cabeca', (105, 110))), corner=cp.get('canto_cabeca', .5),
                      leg=cp.get('perna', 240), torso=cp.get('tronco', 235), sw=cp.get('ombro', 120),
                      hip=cp.get('quadril', 100), limbw=cp.get('braco', 50),
                      hair=spec.get('cabelo', 'cacheado'), roupa=spec.get('roupa', 'moletom'),
                      pernas=spec.get('pernas', 'calca'), acess=set(spec.get('acessorios', [])),
                      estampa=spec.get('estampa'),
                      calcado=spec.get('calcado', 'sandalia' if spec.get('roupa') in ('tunica', 'pele') else 'tenis'))
        cores = dict(pele='#e8a87c', cabelo='#3b2a4a', roupa='#7c8cf0', roupa_detalhe='#6a7ae0', calca='#4a5578',
                     sapato='#f5f5fa', acento='#ff8a65', assinatura='#ff8a65', estampa='#ffffff', avental='#ffffff',
                     faixa='#c9a227', manto='#a8453c', veu='#4a6fb5')
        cores.update(spec.get('cores', {}))
        cores.setdefault('barba', cores['cabelo'])
        self.cores = {MAPA_COR.get(k, k): v for k, v in cores.items()}

    @classmethod
    def carregar(cls, nome):
        return cls(ler_json(achar('personagens', nome, 'personagem.json')), nome)

    @property
    def voz(self): return self.spec.get('voz')

    @property
    def expr_padrao(self):
        """expressão de quando a cena não diz nenhuma ("expressao_padrao" no JSON; padrão feliz)"""
        return self.spec.get('expressao_padrao', 'feliz')

    def usar(self):
        COR.clear(); COR.update(self.cores); D.clear(); D.update(self.d)

    def head_y(self):
        d = self.d; return -(d['leg'] + 20 + d['torso'] + 22 + d['head'][1] * .88)

    def ombro(self):
        d = self.d; return (d['sw'] * .88, -d['leg'] - 20 - d['torso'] + 40)

    def de_pe(self, c, x, y, s, **kw):
        kw.setdefault('expr', self.expr_padrao)
        self.usar(); draw_full(c, x, y, s, **kw)

    def sentado_pc(self, c, x, y, s, **kw):
        self.usar(); draw_sentado(c, x, y, s, **kw)

    def cabeca(self, c, **kw):
        self.usar(); cabeca(c, **kw)

    def mao(self, c, *a, **kw):
        self.usar(); mao(c, *a, **kw)

# ---------------- cabeça e cabelo ----------------
def head_path(c):
    rx, ry = D['head']; rrect(c, -rx, -ry, 2 * rx, 2 * ry, rx * D['corner'])

def hair_col():
    return C('hair') if D['hair'] != 'careca' else darker(C('skin'), .55)

def hair_back(c):
    rx, ry = D['head']; h = D['hair']; col = C('hair')
    if h == 'baguncado':
        ellipse(c, 0, -ry * .25, rx * 1.1, ry * .95); fill_out(c, col)
    elif h == 'cacheado':
        for a in range(-200, 21, 20):
            r = math.radians(a); ellipse(c, math.cos(r) * rx * .98, -ry * .2 + math.sin(r) * ry * .95, rx * .36, rx * .36)
        fill_out(c, col)
    elif h == 'volumoso':
        for a in range(-210, 31, 24):
            r = math.radians(a); ellipse(c, math.cos(r) * rx * 1.05, -ry * .25 + math.sin(r) * ry, rx * .42, rx * .42)
        fill_out(c, col)
    elif h == 'longo':
        rrect(c, -rx * 1.18, -ry * 1.12, rx * 2.36, ry * 2.45, rx * .7); fill_out(c, col)
    elif h == 'coque':
        ellipse(c, 0, -ry * 1.22, rx * .46, rx * .42); fill_out(c, col)
    elif h == 'rabo':
        smooth(c, [(rx * .6, -ry * .6), (rx * 1.35, -ry * .2), (rx * 1.45, ry * .7), (rx * 1.15, ry * 1.1), (rx * .95, ry * .2)])
        fill_out(c, col)
    elif h == 'ombros':
        rrect(c, -rx * 1.16, -ry * 1.08, rx * 2.32, ry * 2.22, rx * .55); fill_out(c, col)
    elif h == 'capuz':
        smooth(c, [(0, -ry * 1.3), (rx * 1.3, -ry * .7), (rx * 1.35, ry * .5), (rx * .9, ry * 1.25),
                   (-rx * .9, ry * 1.25), (-rx * 1.35, ry * .5), (-rx * 1.3, -ry * .7)])
        fill_out(c, C('hoodie'))

def hair_front(c):
    rx, ry = D['head']; h = D['hair']; col = C('hair')
    if h == 'baguncado':
        poly(c, [(-rx * 1.05, -ry * .1), (-rx * 1.02, -ry * .6), (-rx * .6, -ry * 1.05), (0, -ry * 1.12),
                 (rx * .6, -ry * 1.05), (rx * 1.05, -ry * .55), (rx * 1.04, -ry * .05), (rx * .8, -ry * .4),
                 (rx * .55, -ry * .28), (rx * .35, -ry * .5), (rx * .05, -ry * .3), (-rx * .2, -ry * .52),
                 (-rx * .45, -ry * .3), (-rx * .7, -ry * .5), (-rx * .85, -ry * .25)]); fill_out(c, col)
    elif h == 'bone':
        c.move_to(-rx, -ry * .38); c.curve_to(-rx, -ry * 1.3, rx, -ry * 1.3, rx, -ry * .38); c.close_path()
        fill_out(c, C('accent'))
        rrect(c, -rx * 1.04, -ry * .5, rx * 2.08, ry * .15, ry * .07); fill_out(c, darker(C('accent'), .8))
        poly(c, [(rx * .85, -ry * .92), (rx * 1.35, -ry * .8), (rx * 1.3, -ry * .66), (rx * .95, -ry * .68)])
        fill_out(c, darker(C('accent'), .8))
        poly(c, [(-rx * .75, -ry * .36), (-rx * .55, -ry * .2), (-rx * .45, -ry * .36), (-rx * .25, -ry * .22), (-rx * .15, -ry * .36)])
        fill_out(c, col)
    elif h == 'cacheado':
        for a in range(-170, -9, 22):
            r = math.radians(a); ellipse(c, math.cos(r) * rx * .75, -ry * .45 + math.sin(r) * ry * .5, rx * .3, rx * .3)
        fill_out(c, col)
    elif h == 'volumoso':
        for i, x in enumerate((-.75, -.4, -.05, .3, .65)):
            ellipse(c, rx * x, -ry * (.55 + .08 * (i % 2)), rx * .32, ry * .3)
        fill_out(c, col)
    elif h == 'capuz':
        poly(c, [(-rx * .85, -ry * .45), (-rx * .5, -ry * .75), (rx * .1, -ry * .82), (rx * .7, -ry * .62),
                 (rx * .9, -ry * .35), (rx * .5, -ry * .48), (rx * .2, -ry * .35), (-rx * .2, -ry * .5), (-rx * .6, -ry * .3)])
        fill_out(c, col)
    elif h == 'reto':
        rrect(c, -rx * 1.06, -ry * 1.28, rx * 2.12, ry * .62, rx * .15); fill_out(c, col)
        for sx in (-1, 1):
            poly(c, [(sx * rx * 1.06, -ry * .75), (sx * rx * 1.06, -ry * .2), (sx * rx * .9, -ry * .2), (sx * rx * .9, -ry * .68)])
            fill_out(c, col)
    elif h == 'ombros':
        # repartido no meio, emoldurando o rosto
        c.move_to(-rx * 1.1, ry * .15); c.line_to(-rx * 1.1, -ry * .6)
        c.curve_to(-rx * 1.12, -ry * 1.24, rx * 1.12, -ry * 1.24, rx * 1.1, -ry * .6)
        c.line_to(rx * 1.1, ry * .15); c.line_to(rx * .96, ry * .15)
        c.curve_to(rx * .95, -ry * .35, rx * .5, -ry * .55, rx * .06, -ry * .8)
        c.line_to(-rx * .06, -ry * .8)
        c.curve_to(-rx * .5, -ry * .55, -rx * .95, -ry * .35, -rx * .96, ry * .15); c.close_path()
        fill_out(c, col)
    elif h in ('liso', 'longo', 'coque', 'rabo'):
        # topo arredondado com franja de lado
        c.move_to(-rx * 1.08, -ry * .05); c.line_to(-rx * 1.08, -ry * .65)
        c.curve_to(-rx * 1.1, -ry * 1.22, rx * 1.1, -ry * 1.22, rx * 1.08, -ry * .65)
        c.line_to(rx * 1.08, -ry * .1); c.line_to(rx * 1.0, -ry * .1)
        c.curve_to(rx * .7, -ry * .55, -rx * .1, -ry * .35, -rx * .55, -ry * .62)
        c.curve_to(-rx * .7, -ry * .4, -rx * .9, -ry * .25, -rx * .95, -ry * .05); c.close_path()
        fill_out(c, col)

# ---------------- rosto ----------------
def olho(c, k, ex, ey, rx):
    if k == 'dot':
        ellipse(c, ex, ey, rx * .085, rx * .11); c.set_source_rgb(*OC); c.fill()
    elif k == 'big':
        ellipse(c, ex, ey, rx * .12, rx * .15); c.set_source_rgb(*OC); c.fill()
        ellipse(c, ex + rx * .04, ey - rx * .05, rx * .04, rx * .045); c.set_source_rgb(1, 1, 1); c.fill()
    elif k == 'fechado':
        r = rx * .13
        line(c, [(ex - r, ey + 5), (ex - r * .5, ey - 10), (ex + r * .5, ey - 10), (ex + r, ey + 5)], OC, 7)
    elif k == 'baixo':                     # pálpebra fechada e relaxada (arco pra baixo)
        r = rx * .12
        line(c, [(ex - r, ey - 2), (ex - r * .5, ey + 8), (ex + r * .5, ey + 8), (ex + r, ey - 2)], OC, 7)
    elif k == 'estreito':
        ellipse(c, ex, ey + 3, rx * .1, rx * .055); c.set_source_rgb(*OC); c.fill()

def boca(c, k, my, mw, ab=1.0):
    """ab (0..1) = quanto a boca está aberta; muda o tamanho de forma contínua"""
    ab = max(0.0, min(1.0, ab))
    def taca(dep):
        c.move_to(-mw, my - 6); c.curve_to(-mw * .6, my + mw * dep, mw * .6, my + mw * dep, mw, my - 6); c.close_path()
    if k == 'fechada':
        line(c, [(-mw * .7, my - 2), (-mw * .3, my + mw * .3), (mw * .3, my + mw * .3), (mw * .7, my - 2)], BOCA, 7)
    elif k == 'fechada_reta':
        line(c, [(-mw * .55, my + 4), (mw * .55, my + 4)], BOCA, 7)
    elif k == 'triste':
        line(c, [(-mw * .6, my + 12), (-mw * .25, my - 4), (mw * .25, my - 4), (mw * .6, my + 12)], BOCA, 7)
    elif k == 'canto':
        line(c, [(-mw * .5, my + 4), (-mw * .1, my + mw * .25), (mw * .4, my + mw * .15), (mw * .8, my - 10)], BOCA, 7)
    elif k == 'lingua':
        ellipse(c, mw * .3, my + 12, mw * .24, mw * .3); c.set_source_rgb(*LINGUA); c.fill()
        line(c, [(-mw * .5, my + 2), (-mw * .1, my + 8), (mw * .3, my + 8), (mw * .65, my)], BOCA, 7)
    elif k in ('meia', 'aberta'):
        dep = (.45 if k == 'meia' else .9) * (.3 + .7 * ab)
        taca(dep); c.set_source_rgb(*BOCA); c.fill()
        c.save(); taca(dep); c.clip()
        c.rectangle(-mw, my - 8, 2 * mw, mw * .22); c.set_source_rgb(1, 1, 1); c.fill()
        if dep > .5: ellipse(c, 0, my + mw * dep * .83, mw * .55, mw * .3); c.set_source_rgb(*LINGUA); c.fill()
        c.restore()
    elif k == 'O':
        orx, ory = mw * .42 * (.75 + .25 * ab), mw * .55 * (.45 + .55 * ab)
        ellipse(c, 0, my + 10, orx, ory); c.set_source_rgb(*BOCA); c.fill()
        c.save(); ellipse(c, 0, my + 10, orx, ory); c.clip()
        ellipse(c, 0, my + 10 + ory * .8, orx * .83, ory * .45); c.set_source_rgb(*LINGUA); c.fill(); c.restore()
    elif k == 'E':
        eh = mw * .5 * (.5 + .5 * ab)
        rrect(c, -mw * .85, my - 6, mw * 1.7, eh, min(mw * .22, eh / 2)); c.set_source_rgb(*BOCA); c.fill()
        c.save(); rrect(c, -mw * .85, my - 6, mw * 1.7, eh, min(mw * .22, eh / 2)); c.clip()
        c.rectangle(-mw, my - 8, 2 * mw, mw * .24); c.set_source_rgb(1, 1, 1); c.fill(); c.restore()
    elif k == 'leve':
        line(c, [(-mw * .6, my - 2), (-mw * .25, my + mw * .2), (mw * .25, my + mw * .2), (mw * .6, my - 2)], BOCA, 7)
    elif k == 'sorriso':
        line(c, [(-mw * .95, my - 8), (-mw * .5, my + mw * .55), (mw * .5, my + mw * .55), (mw * .95, my - 8)], BOCA, 8)

def oculos(c, xs, ey, rx, far=1.0):
    for i, ex in enumerate(xs):
        k = 1 if i == 0 else far
        rrect(c, ex - rx * .22 * k, ey - rx * .17, rx * .44 * k, rx * .34, rx * .1)
        c.set_source_rgba(1, 1, 1, .18); c.fill_preserve(); c.set_source_rgb(*ESCURO); c.set_line_width(6); c.stroke()
    line(c, [(xs[0] + rx * .22, ey - rx * .05), (xs[1] - rx * .22 * far, ey - rx * .05)], ESCURO, 5)

def rosto(c, expr='feliz', b=None, xs=None, far=1.0, mx=0, nx=0, mwf=1.0, blush=None, blink=False, look=0.0):
    rx, ry = D['head']; e = EXPR.get(expr, EXPR['feliz'])
    ey = -ry * .02; brow_y = ey - ry * .32
    xs = xs or (-rx * .42, rx * .42)
    for i, (ex, sx) in enumerate(((xs[0], -1), (xs[1], 1))):
        k = 1.0 if i == 0 else far
        kind = e['eyes'][i]
        if blink and kind in ('dot', 'big', 'estreito'):
            line(c, [(ex - rx * .1 * k + look * rx * .07, ey + 2), (ex + rx * .1 * k + look * rx * .07, ey + 2)], OC, 7)
        else:
            olho(c, kind, ex + look * rx * .07, ey, rx * k)
        dy, tilt = e['brow'][2 * i], e['brow'][2 * i + 1]
        line(c, [(ex - sx * rx * .18 * k, brow_y + dy + tilt), (ex + sx * rx * .16 * k, brow_y + dy - tilt)], hair_col(), 16 * k)
    if 'oculos' in D['acess']: oculos(c, xs, ey, rx, far)
    if 'filacterio' in D['acess']:            # caixinha de couro na testa, presa por tira
        line(c, [(-rx * .95, brow_y - ry * .2), (rx * .95, brow_y - ry * .2)], hexc('#2a2420'), 7)
        rrect(c, -rx * .14, brow_y - ry * .36, rx * .28, ry * .22, 6); c.set_source_rgb(*hexc('#2a2420')); c.fill()
    ny = ey + ry * .28
    line(c, [(nx, ny - 20), (nx, ny + 6)], darker(C('skin'), .72), 6)
    for bx in (blush or (-rx * .6, rx * .6)):
        ellipse(c, bx, ey + ry * .35, rx * .17, ry * .08); c.set_source_rgba(1, .4, .5, e.get('blush', .35)); c.fill()
    if 'sardas' in D['acess']: sardas(c, blush or (-rx * .6, rx * .6), ey + ry * .3, rx, nx)
    c.save(); c.translate(mx, 0)
    if tem_barba():
        ellipse(c, 0, ey + ry * .62, rx * .36 * mwf, ry * .2); c.set_source_rgb(*C('skin')); c.fill()   # boca legível
        bw = rx * .3 * mwf; by = ey + ry * .43
        smooth(c, [(-bw * 1.15, by + 6), (-bw * .6, by - 9), (0, by - 4), (bw * .6, by - 9), (bw * 1.15, by + 6),
                   (bw * .5, by + 3), (0, by + 6), (-bw * .5, by + 3)]); fill_out(c, C('barba'))
    k, ab = b if isinstance(b, tuple) else (b or e['mouth'], 1.0)
    boca(c, k, ey + ry * .55, rx * .32 * mwf, ab)
    if 'bigode' in D['acess']: bigode(c, ey + ry * .34, rx * .36 * mwf, ab if b else 0)
    c.restore()

def sardas(c, bochechas, y, rx, nx=0):
    """pintinhas nas bochechas e no nariz (sempre no mesmo lugar)"""
    c.set_source_rgba(*darker(C('skin'), .7), .75)
    for bx in bochechas:
        for dx, dy in ((-.13, -.06), (0, -.1), (.13, -.05), (-.07, .04), (.07, .05), (.17, .07), (-.18, .06)):
            ellipse(c, bx + dx * rx, y + dy * rx, rx * .026, rx * .026); c.fill()
    for dx, dy in ((-.07, -.02), (.07, -.03), (0, .03)):
        ellipse(c, nx + dx * rx, y - rx * .08 + dy * rx, rx * .022, rx * .022); c.fill()

def bigode(c, by, bw, ab=0.0):
    """bigode cheio com as pontas viradas pra cima; sobe um pouco quando a boca abre"""
    by -= 4 * min(1, ab or 0)
    for sx in (-1, 1):
        c.move_to(0, by - 8)
        c.curve_to(sx * bw * .35, by - 20, sx * bw * .8, by - 16, sx * bw * 1.1, by - 4)
        c.curve_to(sx * bw * 1.3, by + 4, sx * bw * 1.55, by - 2, sx * bw * 1.62, by - 22)
        c.curve_to(sx * bw * 1.7, by + 6, sx * bw * 1.4, by + 22, sx * bw * 1.0, by + 16)
        c.curve_to(sx * bw * .6, by + 12, sx * bw * .25, by + 16, 0, by + 8); c.close_path()
        fill_out(c, C('barba'), sombra=False)

# ---------------- fone / microfone / brinco ----------------
def tem_fone(): return 'fone_mic' in D['acess'] or 'fone' in D['acess']

def arco_fone(c):
    rx, ry = D['head']
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.save(); c.translate(0, -ry * .05); c.scale(rx * 1.15, ry * 1.12); c.arc(0, 0, 1, math.pi * 1.05, math.pi * 1.95); c.restore()
    c.set_source_rgb(*ESCURO); c.set_line_width(18); c.stroke()

def concha(c, sx, cor=None):
    rx, ry = D['head']
    rrect(c, sx * rx * 1.08 - 22, -ry * .25, 44, 80, 18); fill_out(c, cor or C('accent'))

def microfone(c, tip):
    rx, ry = D['head']; x0, y0 = -rx * 1.08, ry * .42
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y0); c.curve_to(x0 + 4, ry * .8, tip[0] - 50, tip[1] + 18, tip[0], tip[1])
    c.set_source_rgb(*ESCURO); c.set_line_width(8); c.stroke()
    ellipse(c, tip[0], tip[1], 13, 11); c.set_source_rgb(*ESCURO); c.fill()
    ellipse(c, tip[0] + 3, tip[1] - 3, 4, 3); c.set_source_rgba(1, 1, 1, .5); c.fill()

def brinco(c, x, y):
    ellipse(c, x, y, 9, 9); c.set_source_rgb(*C('accent')); c.fill()

# ---------------- barba / véu ----------------
def tem_barba(): return 'barba' in D['acess'] or 'barba_curta' in D['acess']

def barba(c, ox=0.0):
    """barba no queixo e nas laterais; o bigode e a boca vêm por cima (rosto)"""
    rx, ry = D['head']; curta = 'barba' not in D['acess']
    queixo = ry * (1.12 if curta else 1.34); lado = .9 if curta else 1.0; dentro = .84 if curta else .8
    c.move_to(-rx * 1.0, -ry * .05)
    c.curve_to(-rx * 1.02, ry * .55, -rx * .7 * lado, queixo, ox, queixo)
    c.curve_to(rx * .7 * lado, queixo, rx * 1.02, ry * .55, rx * 1.0, -ry * .05)
    c.line_to(rx * dentro, -ry * .02)
    c.curve_to(rx * .78, ry * .4, rx * .45, ry * .38, ox, ry * .36)
    c.curve_to(-rx * .45, ry * .38, -rx * .78, ry * .4, -rx * dentro, -ry * .02); c.close_path()
    fill_out(c, C('barba'))

def veu_tras(c):
    rx, ry = D['head']
    smooth(c, [(0, -ry * 1.32), (rx * 1.3, -ry * .9), (rx * 1.42, ry * .6), (rx * 1.55, ry * 1.75), (-rx * 1.55, ry * 1.75),
               (-rx * 1.42, ry * .6), (-rx * 1.3, -ry * .9)])
    fill_out(c, darker(C('veu'), .88))

def veu_frente(c):
    rx, ry = D['head']
    c.move_to(-rx * 1.2, ry * .75); c.line_to(-rx * 1.24, -ry * .55)
    c.curve_to(-rx * 1.2, -ry * 1.42, rx * 1.2, -ry * 1.42, rx * 1.24, -ry * .55)
    c.line_to(rx * 1.2, ry * .75); c.line_to(rx * .98, ry * .6); c.line_to(rx * .98, -ry * .35)
    c.curve_to(rx * .9, -ry * .95, -rx * .9, -ry * .95, -rx * .98, -ry * .35)
    c.line_to(-rx * .98, ry * .6); c.close_path()
    fill_out(c, C('veu'))

def cabeca(c, expr='feliz', b=None, blink=False, look=0.0, cabelo=0.0, veu_atras=True):
    """veu_atras=False quando o corpo já desenhou a parte de trás do véu (draw_full), pra ela ficar atrás do tronco"""
    rx, ry = D['head']; veu = 'veu' in D['acess']
    if veu and veu_atras:
        c.save(); c.translate(cabelo, abs(cabelo) * .3); veu_tras(c); c.restore()
    if not veu:      # com véu o cabelo de trás fica escondido
        c.save(); c.translate(cabelo, abs(cabelo) * .3); hair_back(c); c.restore()
    if not veu:
        for sx in (-1, 1): ellipse(c, sx * rx * .98, ry * .05, rx * .17, ry * .2); fill_out(c, C('skin'))
    if 'brinco' in D['acess'] and not tem_fone() and not veu:
        for sx in (-1, 1): brinco(c, sx * rx * .99, ry * .27)
    head_path(c); fill_out(c, C('skin'))
    if tem_barba(): barba(c)
    rosto(c, expr, b, blink=blink, look=look)
    hair_front(c)
    if veu: veu_frente(c)
    if tem_fone():
        arco_fone(c)
        for sx in (-1, 1): concha(c, sx)
        if 'fone_mic' in D['acess']: microfone(c, (-rx * .44, ry * .64))

def cabeca34(c, expr='concentrado', b=None, blink=False):
    """cabeça em 3/4 virada pra direita"""
    rx, ry = D['head']
    hair_back(c)
    if tem_fone(): rrect(c, rx * .98 - 16, -ry * .22, 32, 70, 14); fill_out(c, darker(C('accent'), .85))
    ellipse(c, -rx * .95, ry * .08, rx * .17, ry * .2); fill_out(c, C('skin'))
    if 'brinco' in D['acess'] and not tem_fone(): brinco(c, -rx * .96, ry * .3)
    head_path(c); fill_out(c, C('skin'))
    if tem_barba(): barba(c, ox=rx * .3)
    rosto(c, expr, b, xs=(-rx * .05, rx * .55), far=.85, mx=rx * .3, nx=rx * .5, mwf=.85, blush=(-rx * .38, rx * .8), blink=blink)
    hair_front(c)
    if 'veu' in D['acess']: veu_frente(c)
    if tem_fone():
        arco_fone(c); concha(c, -1)
        if 'fone_mic' in D['acess']: microfone(c, (0, ry * .66))

# ---------------- mãos ----------------
def mao(c, x, y, r, ang=0, k='punho', flip=1):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(flip, 1)
    sk = C('skin'); dk = darker(sk, .82)
    punho = [(0, -r), (r * .9, -r * .6), (r, r * .3), (r * .4, r), (-r * .5, r * .9), (-r, r * .1), (-r * .8, -r * .7)]
    if k == 'punho':
        smooth(c, punho); ellipse(c, -r * .95, -r * .15, r * .38, r * .5); fill_out(c, sk)
        for yy in (-.25, .2): line(c, [(r * .25, r * yy), (r * .75, r * yy)], dk, max(2, r * .07))
    elif k == 'aceno':
        ellipse(c, 0, r * .2, r * .85, r * .8)
        for i, fx in enumerate((-.55, -.18, .18, .55)):
            h = 1.3 + (.15 if i in (1, 2) else 0); rrect(c, fx * r - r * .17, -r * (h - .05), r * .34, r * 1.2, r * .17)
        c.save(); c.translate(-r * .7, r * .3); c.rotate(-.8); rrect(c, -r * .18, -r * .95, r * .36, r * .95, r * .18); c.restore()
        fill_out(c, sk)
    elif k == 'aponta':
        smooth(c, [(0, -r * .6), (r * .9, -r * .4), (r, r * .4), (r * .4, r), (-r * .5, r * .9), (-r, r * .1), (-r * .8, -r * .5)])
        rrect(c, r * .05, -r * 2.0, r * .38, r * 1.7, r * .19); ellipse(c, -r * .9, -r * .05, r * .36, r * .48)
        fill_out(c, sk)
        for yy in (.1, .5): line(c, [(r * .5, r * yy), (r * .85, r * yy)], dk, max(2, r * .07))
    elif k == 'joinha':
        rrect(c, -r * .8, -r * .45, r * 1.7, r * 1.35, r * .45); rrect(c, -r * .82, -r * 1.6, r * .44, r * 1.3, r * .22)
        fill_out(c, sk)
        for yy in (-.1, .25, .6): line(c, [(r * .35, r * yy), (r * .85, r * yy)], dk, max(2, r * .07))
    elif k == 'celular':
        rrect(c, -r * .75, -r * 2.4, r * 1.5, r * 2.7, r * .3); c.set_source_rgb(*ESCURO); c.fill()
        rrect(c, -r * .6, -r * 2.25, r * 1.2, r * 2.2, r * .2); c.set_source_rgb(*hexc('#5566c8')); c.fill()
        ellipse(c, 0, -r * 1.55, r * .22, r * .22); c.set_source_rgb(*hexc('#ff4d5e')); c.fill()
        smooth(c, punho); ellipse(c, -r * .95, -r * .15, r * .38, r * .5); fill_out(c, sk)
    elif k == 'xicara':          # caneca segurada por baixo; marca na cor 'estampa'
        cr = hexc('#ece3cc')
        c.arc(r * 1.45, -r * 1.35, r * .55, -math.pi / 2, math.pi / 2); c.set_source_rgb(*darker(cr, .85)); c.set_line_width(r * .3); c.stroke()
        rrect(c, -r * 1.35, -r * 2.5, r * 2.7, r * 2.4, r * .45); fill_out(c, cr)
        ellipse(c, 0, -r * 2.5, r * 1.35, r * .3); c.set_source_rgb(*hexc('#6b4430')); c.fill()
        c.save(); c.translate(0, -r * 1.35); c.rotate(-.15)
        c.move_to(-r * .7, 0); c.curve_to(-r * .35, -r * .45, r * .35, -r * .45, r * .65, 0)
        c.curve_to(r * .35, r * .45, -r * .35, r * .45, -r * .7, 0); c.set_source_rgb(*C('estampa')); c.fill(); c.restore()
        smooth(c, punho); ellipse(c, -r * .95, -r * .15, r * .38, r * .5); fill_out(c, sk)
    elif k.startswith('conta'):
        n = int(k[5:])
        ellipse(c, 0, r * .25, r * .82, r * .75)
        for i, fx in enumerate((-.55, -.18, .18, .55)):
            if i < n:
                h = 1.3 + (.15 if i in (1, 2) else 0); rrect(c, fx * r - r * .17, -r * (h - .05), r * .34, r * 1.2, r * .17)
            else:
                ellipse(c, fx * r, -r * .3, r * .2, r * .24)
        fill_out(c, sk)
        ellipse(c, -r * .05, r * .3, r * .55, r * .22); c.set_source_rgb(*dk); c.fill()
        ellipse(c, -r * .05, r * .26, r * .5, r * .18); c.set_source_rgb(*sk); c.fill()
    c.restore()

# ---------------- braços ----------------
# poses prontas do braço da DIREITA da tela (o outro é espelhado): (cotovelo, mão, ângulo da mão, tipo de mão)
ARMS = {
    'baixo':  ((134, -343), (126, -215), .15, 'punho'),
    'aceno':  ((186, -466), (214, -610), -.3, 'aceno'),
    'aponta': ((190, -420), (300, -450), math.pi / 2, 'aponta'),
    'self':   ((175, -330), (70, -405), -math.pi / 2, 'joinha'),
    'mic':    ((195, -385), (170, -525), -math.pi / 2, 'aponta'),
    'joinha': ((185, -380), (205, -500), 0, 'joinha'),
    'up':     ((195, -560), (235, -690), -.2, 'punho'),
    'conta1': ((175, -330), (170, -485), 0, 'conta1'),
    'conta2': ((175, -330), (170, -485), 0, 'conta2'),
    'conta3': ((175, -330), (170, -485), 0, 'conta3'),
    'conta4': ((175, -330), (170, -485), 0, 'conta4'),
    'aponta_alto': ((200, -520), (270, -650), math.pi / 4, 'aponta'),
    'tecla_alto':  ((215, -520), (250, -650), 0, 'punho'),
    'celular':     ((215, -400), (168, -540), -.15, 'celular'),
    'mostra':      ((175, -300), (90, -395), 0, 'celular'),
    'mostra_vazio': ((175, -300), (90, -395), 0, 'punho'),
    'xicara_boca':   ((215, -400), (150, -520), -.1, 'xicara'),     # xícara perto da boca (gole)
    'xicara_mostra': ((175, -300), (90, -395), 0, 'xicara'),        # xícara na frente do peito
    'xicara_alto':   ((215, -520), (250, -650), 0, 'xicara'),       # brinde, xícara pro alto
    'pensando':    ((175, -330), (60, -470), -.4, 'punho'),
}

def escala_pose(spec, d=None):
    """as poses foram feitas pro corpo do João; ajusta pra proporção do personagem ativo"""
    d = d or D
    if isinstance(spec, str): spec = ARMS[spec]
    el, ha, ang, kind = spec
    ky = (d['leg'] + 20 + d['torso']) / 495.0; kx = d['sw'] / 120.0
    return ((el[0] * kx, el[1] * ky), (ha[0] * kx, ha[1] * ky), ang, kind)

def arm_mix(a, b, k, livre=False):
    """mistura duas poses; livre=True deixa k sair de 0..1 (recuar antes / passar do ponto)"""
    a = ARMS[a] if isinstance(a, str) else a; b = ARMS[b] if isinstance(b, str) else b
    k = k if livre else max(0, min(1, k)); L = lambda p, q: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    return (L(a[0], b[0]), L(a[1], b[1]), a[2] + (b[2] - a[2]) * k, b[3] if k > .5 else a[3])

def braco_ate(alvo, mao_tipo='aponta', d=None):
    """IK de 2 segmentos: pose do braço da direita alcançando 'alvo' (coordenadas locais do corpo, ESCALA João)"""
    sh = (120 * .88, -455); L1 = L2 = 135
    dx, dy = alvo[0] - sh[0], alvo[1] - sh[1]; dist = math.hypot(dx, dy) or 1
    m = L1 + L2 - 4
    if dist > m: dx, dy, dist = dx * m / dist, dy * m / dist, m
    dist = max(dist, 40)
    a = (L1 ** 2 - L2 ** 2 + dist ** 2) / (2 * dist); h = math.sqrt(max(0, L1 ** 2 - a ** 2))
    mx, my = sh[0] + a * dx / dist, sh[1] + a * dy / dist
    p1, p2 = (mx - h * dy / dist, my + h * dx / dist), (mx + h * dy / dist, my - h * dx / dist)
    el = p1 if (p1[1] - p2[1]) + .6 * (p1[0] - p2[0]) > 0 else p2     # cotovelo pra baixo/fora
    ha = (sh[0] + dx, sh[1] + dy)
    ang = math.atan2(ha[1] - el[1], ha[0] - el[0]) + math.pi / 2
    return (el, ha, ang, mao_tipo)

def manga_curta(): return D['roupa'] in ('camiseta', 'avental', 'vestido')

def braco(c, spec, sh, lw, wave=0.0, swing=0.0):
    el, ha, ang, kind = escala_pose(spec)
    ang += .35 * math.sin(wave * 12) if wave else 0
    el, ha = (el[0] + swing * .5, el[1]), (ha[0] + swing, ha[1] - abs(swing) * .3)
    if manga_curta():
        limb(c, [sh, el, ha], C('skin'), lw * .82)
        mx, my = sh[0] + (el[0] - sh[0]) * .45, sh[1] + (el[1] - sh[1]) * .45
        limb(c, [sh, (mx, my)], C('hoodie'), lw + 6)
    else:
        limb(c, [sh, el, ha], C('hoodie'), lw)
    mao(c, ha[0], ha[1], lw * .55, ang, kind)

# ---------------- corpo ----------------
def estampa(c, cx, cy, u, tipo=None):
    tipo = tipo if tipo is not None else D.get('estampa')
    if not tipo: return
    col = C('estampa'); fundo = C('hoodie')
    if tipo == 'controle':
        rrect(c, cx - u, cy - u * .55, 2 * u, 1.1 * u, u * .5); c.set_source_rgb(*col); c.fill()
        c.rectangle(cx - u * .72, cy - u * .1, u * .5, u * .2); c.rectangle(cx - u * .57, cy - u * .25, u * .2, u * .5)
        c.set_source_rgb(*fundo); c.fill()
        for bx, by in ((.38, -.12), (.62, .1)): ellipse(c, cx + u * bx, cy + u * by, u * .12, u * .12); c.set_source_rgb(*fundo); c.fill()
    elif tipo == 'estrela':
        c.move_to(cx, cy - u)
        for i in range(1, 10):
            a = -math.pi / 2 + i * math.pi / 5; rr = u if i % 2 == 0 else u * .45
            c.line_to(cx + rr * math.cos(a), cy + rr * math.sin(a))
        c.close_path(); c.set_source_rgb(*col); c.fill()
    elif tipo == 'coracao':
        c.move_to(cx, cy + u * .8)
        c.curve_to(cx - u * 1.3, cy - u * .1, cx - u * .5, cy - u * 1.1, cx, cy - u * .35)
        c.curve_to(cx + u * .5, cy - u * 1.1, cx + u * 1.3, cy - u * .1, cx, cy + u * .8); c.set_source_rgb(*col); c.fill()
    elif tipo == 'folha':        # folha deitada com nervuras (cor 'estampa'; nervuras na cor do fundo)
        c.save(); c.translate(cx, cy); c.rotate(-.12)
        c.move_to(-u * 1.35, 0); c.curve_to(-u * .7, -u * .75, u * .7, -u * .75, u * 1.2, 0)
        c.curve_to(u * .7, u * .75, -u * .7, u * .75, -u * 1.35, 0); c.close_path(); c.set_source_rgb(*col); c.fill()
        line(c, [(-u * 1.55, u * .05), (u * 1.05, 0)], col, u * .14)
        for k in range(4):
            x0 = -u * .8 + k * u * .5
            for sy in (-1, 1): line(c, [(x0, 0), (x0 + u * .32, sy * u * .38)], fundo, u * .09)
        c.restore()
    elif tipo == 'raio':
        poly(c, [(cx + u * .2, cy - u), (cx - u * .5, cy + u * .1), (cx, cy + u * .1), (cx - u * .2, cy + u),
                 (cx + u * .5, cy - u * .15), (cx, cy - u * .15)]); c.set_source_rgb(*col); c.fill()

def tenis(c, cx, sx):
    def forma():
        c.move_to(cx - sx * 45, -50); c.line_to(cx + sx * 40, -50)
        c.curve_to(cx + sx * 95, -45, cx + sx * 100, 5, cx + sx * 70, 8); c.line_to(cx - sx * 45, 8); c.close_path()
    forma(); fill_out(c, C('shoe'))
    c.save(); forma(); c.clip()
    c.rectangle(cx - 140, -31, 280, 12); c.set_source_rgb(*C('sig')); c.fill()
    c.rectangle(cx - 140, -2, 280, 12); c.set_source_rgba(0, 0, 0, .15); c.fill()
    c.restore()

def pernas(c, hip_y, hip, lw, lift):
    tipo = 'saia' if D['roupa'] in ('vestido', 'tunica', 'pele') else D['pernas']
    for sx in (-1, 1):
        l = lift[sx]
        pts = [(sx * 8, hip_y), (sx * hip, hip_y), (sx * hip * .75, -40 - l), (sx * (hip * .75 - lw * 1.15), -40 - l)]
        poly(c, pts); fill_out(c, C('skin') if tipo == 'saia' else C('jeans'))
        if tipo == 'bermuda':
            c.save(); poly(c, pts); c.clip()
            c.rectangle(-400, hip_y + (-40 - l - hip_y) * .5, 800, 400); c.set_source_rgb(*C('skin')); c.fill(); c.restore()

def tronco(c, top_y, hip_y, tor, sw, hip, rx):
    roupa = D['roupa']; hem = hip_y + 15
    if roupa == 'jaleco': hem = hip_y + 95
    if roupa == 'tunica': return tunica(c, top_y, hip_y, tor, sw, hip, rx)
    if roupa == 'pele': return pele(c, top_y, hip_y, tor, sw, hip, rx)
    if roupa == 'vestido':
        poly(c, [(-hip * 1.05, hip_y - 20), (hip * 1.05, hip_y - 20), (hip * 1.5, hip_y + 115), (-hip * 1.5, hip_y + 115)])
        fill_out(c, C('hoodie'))
    if roupa == 'moletom':
        ellipse(c, 0, top_y + 5, sw * .65, 32); fill_out(c, C('pocket'))
    forma = [(-sw * .5, top_y - 4), (sw * .5, top_y - 4), (sw * .95, top_y + 28), (sw, top_y + tor * .5),
             (hip * 1.15, hem), (0, hem + 6), (-hip * 1.15, hem), (-sw, top_y + tor * .5), (-sw * .95, top_y + 28)]
    smooth(c, forma); fill_out(c, C('hoodie'))
    c.save(); smooth(c, forma); c.clip()
    if roupa == 'moletom':
        rrect(c, -hip * 1.12, hem - 30, hip * 2.24, 36, 14); fill_out(c, C('pocket'))
        rrect(c, -hip * .75, hem - tor * .42, hip * 1.5, tor * .3, 18); fill_out(c, C('pocket'))
        for sx in (-1, 1): line(c, [(sx * 20, top_y + 8), (sx * 24, top_y + tor * .35)], (1, 1, 1), 5)
    elif roupa in ('camiseta', 'avental', 'vestido'):
        ellipse(c, 0, top_y - 6, rx * .42, 26); c.set_source_rgb(*C('skin')); c.fill()
        if roupa != 'vestido':
            c.rectangle(-sw * 1.2, hem - 16, sw * 2.4, 30); c.set_source_rgb(*C('pocket')); c.fill()
    elif roupa == 'camisa':
        for sx in (-1, 1):
            poly(c, [(0, top_y + 30), (sx * rx * .42, top_y - 8), (sx * rx * .55, top_y + 22)]); c.set_source_rgb(*C('pocket')); c.fill()
        line(c, [(0, top_y + 30), (0, hem)], darker(C('hoodie'), .85), 4)
        for k in range(4): ellipse(c, 0, top_y + 60 + k * (hem - top_y - 80) / 3, 5, 5); c.set_source_rgb(1, 1, 1); c.fill()
    elif roupa == 'jaleco':
        poly(c, [(-rx * .35, top_y - 6), (rx * .35, top_y - 6), (rx * .25, hem), (-rx * .25, hem)])
        c.set_source_rgb(*C('pocket')); c.fill()
        for sx in (-1, 1):
            line(c, [(sx * rx * .35, top_y - 6), (sx * rx * .12, top_y + tor * .45)], darker(C('hoodie'), .8), 5)
            rrect(c, sx * sw * .62 - 32, hip_y - 30, 64, 52, 10); c.set_source_rgb(*darker(C('hoodie'), .92)); c.fill()
    c.restore()
    if roupa == 'avental':
        top = top_y + tor * .28
        line(c, [(-hip * .55, top), (0, top_y - 4), (hip * .55, top)], C('avental'), 6)
        rrect(c, -hip * .8, top, hip * 1.6, hem - top + 70, 22); fill_out(c, C('avental'))
        rrect(c, -hip * .45, top + (hem - top) * .55, hip * .9, 55, 12); c.set_source_rgb(*darker(C('avental'), .92)); c.fill()
        if D.get('estampa'):
            COR['hoodie_bak'] = COR['hoodie']; COR['hoodie'] = COR['avental']        # nervuras na cor do avental
            estampa(c, 0, top + 62, 28); COR['hoodie'] = COR.pop('hoodie_bak')
        return
    if roupa != 'jaleco':
        estampa(c, -sw * .5, top_y + tor * .24, 24)

def tunica(c, top_y, hip_y, tor, sw, hip, rx):
    """túnica até perto do tornozelo, com listras, barra e cinto de pano (cor 'faixa')"""
    hem = hip_y * .2
    forma = [(-sw * .5, top_y - 4), (sw * .5, top_y - 4), (sw * .95, top_y + 28), (sw, top_y + tor * .5),
             (hip * 1.12, hip_y), (hip * 1.32, hem), (0, hem + 6), (-hip * 1.32, hem), (-hip * 1.12, hip_y),
             (-sw, top_y + tor * .5), (-sw * .95, top_y + 28)]
    smooth(c, forma); fill_out(c, C('hoodie'))
    c.save(); smooth(c, forma); c.clip()
    c.rectangle(-sw * 2, hem - 26, sw * 4, 40); c.set_source_rgb(*C('pocket')); c.fill()
    for sx in (-1, 1):
        c.rectangle(sx * sw * .42 - 7, top_y, 14, hem - top_y); c.set_source_rgb(*C('pocket')); c.fill()
    c.restore()
    poly(c, [(-rx * .42, top_y - 8), (rx * .42, top_y - 8), (0, top_y + 46)]); c.set_source_rgb(*C('skin')); c.fill()
    ellipse(c, 0, top_y - 6, rx * .42, 22); c.set_source_rgb(*C('skin')); c.fill()
    rrect(c, -hip * 1.16, hip_y - 26, hip * 2.32, 30, 12); fill_out(c, C('faixa'))
    for k in (0, 1):
        rrect(c, -hip * .5 + k * 26, hip_y - 4, 18, 70 - k * 14, 8); fill_out(c, darker(C('faixa'), .9))

def pele(c, top_y, hip_y, tor, sw, hip, rx):
    """roupa rústica de pele de animal até o joelho, num ombro só, barra em franja e cinto de couro (cor 'faixa')"""
    hem = hip_y * .55; n = 9
    barra = [(hip * 1.25 - 2 * hip * 1.25 * i / n, hem + (14 if i % 2 else -6)) for i in range(n + 1)]
    forma = [(-sw * .2, top_y - 6), (sw * .5, top_y - 4), (sw * .95, top_y + 28), (sw, top_y + tor * .5),
             (hip * 1.12, hip_y)] + barra + [(-hip * 1.12, hip_y), (-sw * .95, top_y + tor * .45), (-sw * .55, top_y + tor * .2)]
    poly(c, forma); fill_out(c, C('hoodie'))
    c.save(); poly(c, forma); c.clip()
    rnd = random.Random(8)
    for i in range(26):     # tufos de pelo
        x, y = rnd.uniform(-sw, sw), rnd.uniform(top_y, hem)
        line(c, [(x, y), (x + 8, y + 16), (x + 2, y + 30)], C('pocket'), 6)
    c.restore()
    poly(c, [(-sw * .95, top_y + 24), (-sw * .2, top_y - 6), (-sw * .55, top_y + tor * .2)]); c.set_source_rgb(*C('skin')); c.fill()
    rrect(c, -hip * 1.16, hip_y - 26, hip * 2.32, 28, 8); fill_out(c, C('faixa'))
    rrect(c, -18, hip_y - 30, 36, 36, 6); c.set_source_rgb(*darker(C('faixa'), .75)); c.fill()

def pe(c, cx, sx):
    c.move_to(cx - sx * 38, -42); c.line_to(cx + sx * 30, -42)
    c.curve_to(cx + sx * 82, -36, cx + sx * 88, 2, cx + sx * 62, 4); c.line_to(cx - sx * 40, 4); c.close_path()

def calcado(c, cx, sx):
    k = D.get('calcado', 'tenis')
    if k == 'tenis': return tenis(c, cx, sx)
    if k == 'sandalia':
        rrect(c, min(cx - sx * 46, cx + sx * 94), -6, 140, 16, 8); fill_out(c, C('shoe'))
    pe(c, cx, sx); fill_out(c, C('skin'))
    if k == 'sandalia':
        for x0, x1 in ((-30, 22), (8, 50)):
            line(c, [(cx + sx * x0, -38), (cx + sx * x1, 0)], C('shoe'), 9)
        line(c, [(cx - sx * 34, -26), (cx + sx * 40, -26)], C('shoe'), 9)

def manto_tras(c, top_y, hip_y, sw, hip):
    smooth(c, [(-sw * .7, top_y - 6), (sw * .7, top_y - 6), (sw * 1.12, top_y + 40), (hip * 1.6, hip_y * .45),
               (hip * 1.3, hip_y * .38), (-hip * 1.3, hip_y * .38), (-hip * 1.6, hip_y * .45), (-sw * 1.12, top_y + 40)])
    fill_out(c, darker(C('manto'), .8))

def manto_frente(c, top_y, hip_y, tor, sw, hip):
    """manto no ombro esquerdo (da tela), caindo na diagonal até o quadril direito"""
    baixo = hip_y * .5
    forma = [(-sw * 1.02, top_y + 26), (-sw * .7, top_y - 8), (-sw * .25, top_y - 6), (sw * .1, top_y + tor * .4),
             (hip * 1.1, hip_y - 30), (hip * 1.28, baixo), (hip * .6, baixo + 14), (hip * .3, hip_y + 20),
             (-sw * .35, top_y + tor * .75), (-sw * 1.0, top_y + tor * .62)]
    smooth(c, forma); fill_out(c, C('manto'))
    c.save(); smooth(c, forma); c.clip()
    line(c, [(-sw * .55, top_y + 10), (hip * .2, hip_y - 40), (hip * .85, baixo)], darker(C('manto'), .85), 8)
    c.restore()

def asas(c, top_y, hip_y, sw, mov=0.0):
    """par de asas atrás dos ombros (cor 'asa'): arco alto, penas longas em leque embaixo; mov abre/fecha um pouco"""
    col = C('asa') if 'asa' in COR else hexc('#f6f1e4')
    for sx in (-1, 1):
        c.save(); c.translate(sx * sw * .5, top_y + 40); c.rotate(sx * (.08 + .05 * mov)); c.scale(sx * .85, .85)
        for k in range(6):                     # penas longas (de trás pra frente)
            a = -.15 + k * .2; L = 330 - k * 28
            c.save(); c.rotate(a); ellipse(c, 70, L * .5 - 40, 46, L * .5); c.restore()
        c.set_source_rgb(*darker(col, .86)); c.fill()
        smooth(c, [(0, 20), (20, -90), (110, -230), (230, -280), (290, -220), (270, -80), (200, 40), (90, 90)])
        fill_out(c, col)
        for k in range(4):                     # fileira de penas curtas
            ellipse(c, 90 + k * 45, -150 + k * 45, 34, 60); c.set_source_rgb(*darker(col, .95)); c.fill()
        c.restore()

def draw_full(c, x, y, s, expr='feliz', b=None, arm_r='baixo', arm_l='baixo', blink=False, look=0.0, bob=0.0,
              wave=0.0, walk=None, squash=1.0, rot=0.0, rot_cabeca=0.0, cabelo=0.0):
    """de frente, em pé. arm_r/arm_l: nome em ARMS, tupla de arm_mix() ou braco_ate().
    walk: fase do passo; squash <1 achata, >1 estica; rot inclina; wave balança a mão direita.
    rot_cabeca: a cabeça inclina por conta própria (atrasada em relação ao corpo); cabelo: o cabelo atrasa (px)."""
    d = D
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s / math.sqrt(squash), s * squash)
    leg, tor, sw, hip, lw = d['leg'], d['torso'], d['sw'], d['hip'], d['limbw']
    rx, ry = d['head']
    hip_y = -leg - 20; top_y = hip_y - tor; neck = 22
    head_cy = top_y - neck - ry * .88
    lift = {-1: 0.0, 1: 0.0}; swing = 0.0
    if walk is not None:
        lift = {-1: max(0, math.sin(walk)) * 30, 1: max(0, math.sin(walk + math.pi)) * 30}
        bob -= abs(math.sin(walk)) * 8; swing = 16 * math.sin(walk)
    if 'asas' in D['acess']:
        c.save(); c.translate(0, bob); asas(c, top_y, hip_y, sw, math.sin(bob * .3) + cabelo * .02); c.restore()
    if 'manto' in D['acess']:
        c.save(); c.translate(0, bob); manto_tras(c, top_y, hip_y, sw, hip); c.restore()
    if 'veu' in D['acess']:
        c.save(); c.translate(cabelo, head_cy + bob * 1.5 + abs(cabelo) * .3); veu_tras(c); c.restore()
    pernas(c, hip_y, hip, lw, lift)
    for sx in (-1, 1):
        c.save(); c.translate(0, -lift[sx]); calcado(c, sx * hip * .62, sx); c.restore()
    c.translate(0, bob)
    tronco(c, top_y, hip_y, tor, sw, hip, rx)
    if 'manto' in D['acess']: manto_frente(c, top_y, hip_y, tor, sw, hip)
    sh = (sw * .88, top_y + 40)
    c.save(); c.scale(-1, 1); braco(c, arm_l, sh, lw, swing=swing); c.restore()
    braco(c, arm_r, sh, lw, wave, swing=-swing)
    c.rectangle(-rx * .28, top_y - neck - 30, rx * .56, neck + 34); fill_out(c, C('skin'))
    c.save(); c.translate(0, top_y - neck + bob * .5); c.rotate(rot_cabeca); c.translate(0, head_cy - (top_y - neck))
    cabeca(c, expr, b, blink, look, cabelo, veu_atras=False); c.restore()
    c.restore()

# ---------------- sentado no PC (3/4, olhando pra direita) ----------------
MOVEIS_PADRAO = dict(cadeira='#ff8a80', mesa='#8f7aa8', tela='#5566c8')

def draw_sentado(c, x, y, s, expr='concentrado', b=None, blink=False, digita=0.0, bob=0.0, tela=None, moveis=None):
    """sentado na cadeira, mexendo no PC. tela(c, x, y, w, h) desenha o monitor; moveis = cores de cadeira/mesa/tela"""
    mv = dict(MOVEIS_PADRAO); mv.update(moveis or {}); mv = {k: hexc(v) if isinstance(v, str) else v for k, v in mv.items()}
    c.save(); c.translate(x, y); c.scale(s, s)
    chair, lw = mv['cadeira'], D['limbw']
    c.save(); c.translate(-95, -200); c.rotate(-.1)
    rrect(c, -70, -430, 125, 445, 55); fill_out(c, chair)
    rrect(c, -40, -400, 65, 110, 28); c.set_source_rgba(1, 1, 1, .25); c.fill()
    c.restore()
    c.rectangle(-50, -175, 24, 130); c.set_source_rgb(*ESCURO); c.fill()
    line(c, [(-160, -42), (90, -42)], ESCURO, 20)
    for wx in (-155, -38, 85): ellipse(c, wx, -20, 20, 20); c.set_source_rgb(*ESCURO); c.fill()
    rrect(c, -150, -205, 240, 38, 18); fill_out(c, darker(chair, .85))
    perna = C('skin') if D['pernas'] == 'saia' or D['roupa'] in ('vestido', 'tunica', 'pele') else C('jeans')
    rrect(c, 125, -60, 160, 58, 28); fill_out(c, darker(C('shoe'), .9))
    limb(c, [(-35, -228), (150, -240)], darker(perna, .88), 90); limb(c, [(150, -240), (172, -55)], darker(perna, .88), 78)
    limb(c, [(-55, -215), (125, -222)], perna, 94); limb(c, [(125, -222), (135, -50)], perna, 80)
    c.save(); c.translate(135, 0)
    rrect(c, -45, -60, 165, 60, 29); fill_out(c, C('shoe'))
    c.save(); rrect(c, -45, -60, 165, 60, 29); c.clip(); c.rectangle(-60, -40, 200, 12); c.set_source_rgb(*C('sig')); c.fill(); c.restore()
    c.restore()
    desk = mv['mesa']
    rrect(c, 150, -318, 620, 28, 10); fill_out(c, desk)
    c.rectangle(705, -292, 26, 292); c.set_source_rgb(*darker(desk, .8)); c.fill()
    c.rectangle(492, -415, 26, 100); c.set_source_rgb(*ESCURO); c.fill()
    rrect(c, 437, -327, 136, 12, 6); c.set_source_rgb(*ESCURO); c.fill()
    rrect(c, 330, -690, 350, 280, 18); fill_out(c, ESCURO)
    c.rectangle(346, -674, 318, 248); c.set_source_rgb(*mv['tela']); c.fill()
    if tela:
        c.save(); c.rectangle(346, -674, 318, 248); c.clip(); tela(c, 346, -674, 318, 248); c.restore()
    rrect(c, 180, -340, 190, 22, 8); c.set_source_rgb(*ESCURO); c.fill()
    c.rectangle(190, -323, 170, 4); c.set_source_rgb(*C('accent')); c.fill()
    ellipse(c, 410, -330, 24, 13); c.set_source_rgb(*ESCURO); c.fill()
    curta = manga_curta(); braco_cor = C('skin') if curta else C('hoodie')
    dy1 = 4 * math.sin(digita * 9) if digita else 0
    limb(c, [(5, -430), (140, -300), (385, -342 + dy1 * .4)], darker(braco_cor, .85), lw * (.82 if curta else 1))
    mao(c, 400, -345 + dy1 * .4, lw * .5, 1.4, 'punho')
    c.translate(0, bob)
    forma = [(-95, -462), (20, -470), (72, -410), (82, -300), (72, -212), (-60, -200), (-122, -250), (-128, -385)]
    if D['roupa'] == 'moletom': ellipse(c, -62, -452, 68, 28); fill_out(c, C('pocket'))
    smooth(c, forma); fill_out(c, C('hoodie'))
    c.save(); smooth(c, forma); c.clip()
    c.rectangle(-160, -245, 280, 42); c.set_source_rgb(*C('pocket')); c.fill()
    if D['roupa'] == 'avental':
        rrect(c, -20, -400, 110, 220, 18); c.set_source_rgb(*C('avental')); c.fill()
    c.restore()
    if D['roupa'] == 'moletom': line(c, [(42, -445), (50, -375)], (1, 1, 1), 5)
    if D['roupa'] not in ('avental', 'jaleco'): estampa(c, -78, -320, 20)
    dy2 = 6 * math.sin(digita * 11 + 1.5) if digita else 0
    if curta:
        limb(c, [(-55, -420), (75, -290), (225, -350 + dy2)], C('skin'), lw * .82); limb(c, [(-55, -420), (5, -360)], C('hoodie'), lw + 6)
    else:
        limb(c, [(-55, -420), (75, -290), (225, -350 + dy2)], C('hoodie'), lw)
    mao(c, 240, -352 + dy2, lw * .5, 1.6, 'punho')
    c.rectangle(-70, -505, 52, 60); fill_out(c, C('skin'))
    c.save(); c.translate(-38, -580 + bob * .5); cabeca34(c, expr, b, blink); c.restore()
    c.restore()

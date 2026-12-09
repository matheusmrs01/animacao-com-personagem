"""Cards de informação por cima da cena: título, badge de passo, selo, chip, chat, lista com checks,
editor de código com o personagem se desenhando, moldura 9:16 voando da mão, botão seguir."""
import math, random
from .base import (W, H, hexc, darker, rrect, ellipse, text, text_w, fill_out, check_mark, clamp01, eio, eout, lerp,
                   ease_out_back, FT2, CORAL, YEL, LIL, GREEN, WHITE, INK, DARK)
from .efeitos import dim, rect_tf, layer, confete

def _k(lt, t0, d=.3): return ease_out_back((lt - t0) / d)

def titulo(c, it, lt, t0, t1, v):
    k = _k(lt, t0, .35)
    if k <= 0: return
    linhas = it['linhas']; cores = [hexc(x) for x in it.get('cores', [])] or [WHITE] + [YEL] * 5
    tam = it.get('tamanhos') or ([80, 120] if len(linhas) == 2 else [96] * len(linhas))
    c.save(); c.translate(W / 2 + v.tremida[0], it.get('y', 210)); c.scale(k, k); c.rotate(it.get('rot', -.03))
    y = -(len(linhas) - 1) * 53
    for i, ln in enumerate(linhas):
        text(c, ln, 0, y, tam[i % len(tam)], cores[i % len(cores)], stroke=12 + 2 * (i > 0)); y += 107
    c.restore()

def badge(c, it, lt, t0, t1, v):
    k = _k(lt, t0)
    if k <= 0: return
    c.save(); c.translate(W / 2, it.get('y', 200)); c.scale(k, k)
    rot = f"PASSO {it['numero']}" if 'numero' in it else it.get('rotulo', '')
    w = text_w(c, rot, 60) + 80
    rrect(c, -w / 2, -50, w, 100, 50); fill_out(c, hexc(it.get('cor', '#ff8a65')))
    text(c, rot, 0, 0, 60)
    if it.get('texto'): text(c, it['texto'], 0, 118, 56, stroke=10)
    c.restore()

def selo(c, it, lt, t0, t1, v):
    k = _k(lt, t0)
    if k <= 0: return
    c.save(); c.translate(it.get('x', W / 2), it.get('y', 270)); c.rotate(it.get('rot', .04)); c.scale(k, k)
    w = text_w(c, it['texto'], 64) + 80
    rrect(c, -w / 2, -60, w, 120, 30); fill_out(c, hexc(it.get('cor', '#ff8a65')))
    text(c, it['texto'], 0, 0, 64)
    c.restore()

def chip(c, it, lt, t0, t1, v):
    k = _k(lt, t0)
    if k <= 0: return
    k *= it.get('escala', 1)
    c.save(); c.translate(it.get('x', 270), it.get('y', 560)); c.rotate(it.get('rot', -.1)); c.scale(k, k)
    w = text_w(c, it['texto'], 46) + 60
    rrect(c, -w / 2, -40, w, 80, 40); c.set_source_rgb(*hexc(it.get('cor', '#ff8a65'))); c.fill(); text(c, it['texto'], 0, 0, 46)
    c.restore()

def check(c, it, lt, t0, t1, v):
    k = _k(lt, t0)
    if k <= 0: return
    c.save(); c.translate(it.get('x', 820), it.get('y', 520)); c.scale(k, k)
    ellipse(c, 0, 0, 90, 90); c.set_source_rgb(*GREEN); c.fill(); check_mark(c, 0, 0, 100)
    c.restore()

def _janela(c, x, y, w, h):
    rrect(c, x, y, w, h, 34); fill_out(c, hexc('#f6f3ff'))
    c.save(); rrect(c, x, y, w, 90, 34); c.clip(); c.rectangle(x, y, w, 90); c.set_source_rgb(*hexc('#e6e0f5')); c.fill(); c.restore()
    for i, col in enumerate(('#ff5f57', '#febc2e', '#28c840')):
        ellipse(c, x + 50 + i * 45, y + 45, 14, 14); c.set_source_rgb(*hexc(col)); c.fill()

def _entrada(c, it, lt, t0, v, dst):
    """anima a entrada do card: saindo da tela do monitor (de_tela) ou subindo de baixo"""
    k = eout((lt - t0) / .35)
    dim(c, it.get('escurecer', .65) * k)
    if it.get('de_tela') and v.monitor_rect():
        rect_tf(c, v.monitor_rect(), dst, k)
    else:
        c.translate(0, (1 - k) * 900)

def chat(c, it, lt, t0, t1, v):
    if lt < t0: return
    c.save(); _entrada(c, it, lt, t0, v, (90, 470, 900, 900))
    _janela(c, 90, 470, 900, 900)
    msg = it.get('mensagem', '')
    n = int(clamp01((lt - t0 - .3) / max(.6, len(msg) * .025)) * len(msg))
    lines, cur = [], ""
    for wd in msg[:n].split(" "):
        if text_w(c, cur + " " + wd, 46, FT2) > 620: lines.append(cur); cur = wd
        else: cur = (cur + " " + wd).strip()
    lines.append(cur)
    bh = 70 + 60 * len(lines)
    rrect(c, 280, 620, 670, bh, 30); c.set_source_rgb(*LIL); c.fill()
    for i, ln in enumerate(lines):
        cur_ = "|" if i == len(lines) - 1 and int(v.gt * 3) % 2 else ""
        text(c, ln + cur_, 315, 680 + i * 60, 46, WHITE, font=FT2, anchor='l')
    t_r = t0 + .3 + max(.6, len(msg) * .025) + .2
    if it.get('resposta', 'ROTEIRO') and lt > t_r:
        yy = 660 + bh; k2 = ease_out_back((lt - t_r) / .3)
        c.save(); c.translate(140, yy); c.scale(k2, k2)
        rrect(c, 0, 0, 640, 380, 30); fill_out(c, WHITE)
        text(c, it.get('resposta', 'ROTEIRO'), 40, 60, 44, CORAL, anchor='l')
        for i in range(4):
            pi_ = clamp01((lt - t_r - .1 - i * .2) / .25)
            if pi_ > 0:
                rrect(c, 40, 120 + i * 58, (380 + 150 * ((i * 7) % 3) / 2) * pi_, 26, 13); c.set_source_rgb(*hexc('#d4cfe6')); c.fill()
        c.restore()
    c.restore()

def _lista_corpo(c, it, lt, v):
    rrect(c, -230, -260, 460, 560, 28); fill_out(c, hexc('#fffaf0'))
    c.save(); rrect(c, -230, -260, 460, 560, 28); c.clip()
    c.rectangle(-230, -260, 460, 100); c.set_source_rgb(*hexc(it.get('cor', '#ff8a65'))); c.fill(); c.restore()
    text(c, it.get('titulo', ''), 0, -210, 50)
    for i, item in enumerate(it.get('itens', [])[:3]):
        tt = v.t_de(item.get('na_palavra', item.get('em', 0)))
        p = clamp01((lt - tt) / .2)
        if p > 0:
            yy = -80 + i * 140
            c.save(); c.translate(-175, yy + 5); c.scale(ease_out_back(p), ease_out_back(p))
            ellipse(c, 0, 0, 34, 34); c.set_source_rgb(*GREEN); c.fill(); check_mark(c, 0, 0, 40); c.restore()
            text(c, item.get('rotulo', ''), -115, yy - 24, 30, hexc('#8a7f9a'), font=FT2, anchor='l')
            val = item.get('valor', '')
            text(c, val, -115, yy + 24, 44 if len(val) < 10 else 36, INK, anchor='l')

def lista(c, it, lt, t0, t1, v):
    """card com até 3 itens com check. de_ancora: 'poster' faz o pôster da parede girar e virar o card"""
    if lt < t0: return
    from .props import desenhar_poster
    px, py = it.get('x', 790), it.get('y', 790); esc = it.get('escala', .86)
    anc = it.get('de_ancora')
    if anc:
        pr = next((p for p in v.amb.props if p.get('id') == anc), None)
        fl = clamp01((lt - t0) / .5)
        ox, oy = (pr['x'], pr['y']) if pr else v.amb.ancora(anc)
        c.save(); c.translate(lerp(ox, px, eout(fl)), lerp(oy, py, eout(fl))); c.rotate(.05 - .01 * fl)
        c.scale(max(.02, abs(math.cos(math.pi * fl))), 1)
        if fl < .5 and pr: desenhar_poster(c, pr)
        elif fl >= .5:
            k = lerp(.54, esc, ease_out_back((fl - .5) / .5)); c.scale(k, k); _lista_corpo(c, it, lt, v)
        c.restore()
    else:
        k = _k(lt, t0, .35)
        c.save(); c.translate(px, py); c.rotate(.04); c.scale(k * esc, k * esc); _lista_corpo(c, it, lt, v); c.restore()

def editor(c, it, lt, t0, t1, v):
    """editor de código + personagem sendo desenhado (guias -> silhueta -> cor -> vivo) + chip LEGENDA"""
    if lt < t0: return
    from .personagem import Personagem
    c.save(); _entrada(c, dict(it, escurecer=.75), lt, t0, v, (50, 470, 980, 880))
    rrect(c, 50, 470, 480, 880, 28); c.set_source_rgb(*hexc('#1e1b33')); c.fill()
    for i, col in enumerate(('#ff5f57', '#febc2e', '#28c840')):
        ellipse(c, 95 + i * 36, 510, 11, 11); c.set_source_rgb(*hexc(col)); c.fill()
    rnd = random.Random(7); cols = [CORAL, LIL, GREEN, YEL, hexc('#c792ea'), hexc('#e9e6f5')]
    nl = int(clamp01((lt - t0 - .2) / 2.0) * 18)
    for i in range(nl):
        x0 = 130 + rnd.choice((0, 0, 1, 2)) * 34
        text(c, str(i + 1), 105, 572 + i * 42, 22, hexc('#5d5a80'), font=FT2, anchor='r')
        for _ in range(rnd.randint(1, 3)):
            wdt = rnd.randint(40, 110)
            if x0 + wdt > 510: break
            rrect(c, x0, 562 + i * 42, wdt, 20, 10); c.set_source_rgb(*rnd.choice(cols)); c.fill(); x0 += wdt + 14
    if nl < 18 and int(v.gt * 4) % 2: c.rectangle(130, 562 + nl * 42, 12, 24); c.set_source_rgb(1, 1, 1); c.fill()
    rrect(c, 550, 470, 480, 880, 28); c.set_source_rgb(*hexc('#f6f3ff')); c.fill()
    p = Personagem.carregar(it['personagem']) if isinstance(it.get('personagem'), str) else v.elenco_lista()[0]
    pal = it.get('palavras', {})
    t_sil = v.t_de(pal.get('silhueta'), t0 + .4); t_cor = v.t_de(pal.get('cor'), t_sil + 1.0)
    t_vivo = v.t_de(pal.get('vivo'), t_cor + .9); t_lg = v.t_de(pal.get('legenda'), t_vivo + 1.0) - .2
    hy = p.head_y() * .8; ph = lt - t_sil
    if ph > -.4:
        ga = clamp01((ph + .4) / .3) * (1 - clamp01((ph - .2) / .3))
        if ga > 0:
            c.set_dash([14, 10]); c.set_source_rgba(*LIL, ga); c.set_line_width(4)
            ellipse(c, 790, 1240 + hy, 95, 100); c.stroke()
            rrect(c, 700, 1240 + hy + 120, 180, 190, 30); c.stroke()
            c.move_to(760, 1240 + hy + 310); c.line_to(750, 1240); c.move_to(820, 1240 + hy + 310); c.line_to(830, 1240); c.stroke()
            c.set_dash([])
        vivo = lt > t_vivo
        b = v.boca_de(p.id) if vivo else ('fechada', 0)
        lv = layer(lambda cc: p.de_pe(cc, 790, 1240, .8, expr='feliz', b=b, arm_r='aceno' if vivo else 'baixo',
                                      wave=v.gt if vivo else 0, blink=v.pisca(0), rot=.03 * math.sin(v.gt * 3) if vivo else 0))
        if ph > 0:
            ks = ease_out_back(ph / .3)
            c.save(); c.translate(790, 1000); c.scale(ks, ks); c.translate(-790, -1000)
            c.set_source_rgb(*hexc('#d8d3f5')); c.mask_surface(lv, 0, 0)
            rv = eio((lt - t_cor) / .8)
            if rv > 0:
                ytop = 1260 - rv * 720
                c.save(); c.rectangle(0, ytop, W, H); c.clip(); c.set_source_surface(lv, 0, 0); c.paint(); c.restore()
                if rv < 1: c.rectangle(560, ytop - 3, 460, 6); c.set_source_rgba(*CORAL, .9); c.fill()
            c.restore()
    if it.get('legenda', True) and lt > t_lg:
        k2 = ease_out_back((lt - t_lg) / .3)
        c.save(); c.translate(790, 1290); c.scale(k2, k2)
        rrect(c, -165, -36, 330, 72, 36); c.set_source_rgb(*INK); c.fill(); text(c, "LEGENDA", 0, 0, 42, YEL)
        c.restore()
    c.restore()

def moldura(c, it, lt, t0, t1, v):
    """o celular voa da mão do personagem e encaixa no centro como moldura 9:16 (com a cena dentro)"""
    if lt < t0: return
    k = clamp01((lt - t0) / .5)
    quem = it.get('de'); hx, hy = v.mao_de(quem) if quem else (W / 2, 1400)
    dim(c, .7 * eout(k))
    pw, ph_ = 460, 818; iw, ih = 420, 746
    s_ = lerp(.12, 1.0, ease_out_back(k)); rot = .3 * (1 - eout(k))
    c.save(); c.translate(lerp(hx, W / 2, eout(k)), lerp(hy, 900, eout(k))); c.rotate(rot); c.scale(s_, s_)
    rrect(c, -pw / 2, -ph_ / 2, pw, ph_, 56); fill_out(c, hexc('#18171f'))
    c.save(); rrect(c, -iw / 2, -ih / 2, iw, ih, 36); c.clip()
    c.translate(-iw / 2, -ih / 2); c.scale(iw / W, ih / H); v.mini_cena(c, it.get('pose', 'joinha'))
    c.restore()
    rrect(c, -60, -ph_ / 2 + 22, 120, 22, 11); c.set_source_rgb(*hexc('#18171f')); c.fill()
    c.restore()
    t_snap = t0 + .5
    if t_snap < lt < t_snap + .5:
        p = (lt - t_snap) / .5
        rrect(c, W / 2 - pw / 2 - 60 * p, 900 - ph_ / 2 - 60 * p, pw + 120 * p, ph_ + 120 * p, 56 + 30 * p)
        c.set_source_rgba(*CORAL, 1 - p); c.set_line_width(10); c.stroke()
    if it.get('chip', '9:16'): chip(c, dict(texto=it.get('chip', '9:16')), lt, t_snap + .1, None, v)
    if it.get('check', True): check(c, {}, lt, t_snap + .35, None, v)

def botao_seguir(c, it, lt, t0, t1, v):
    """botão 'Seguir' com mãozinha clicando (no tempo 'clique') e confete"""
    if lt < t0: return
    t_ck = v.t_de(it.get('clique'), t0 + 1.1)
    followed = lt > t_ck; press = .9 if t_ck - .12 < lt < t_ck + .08 else 1.0
    y = it.get('y', 1530)
    c.save(); c.translate(W / 2, y); c.scale(press, press)
    td = it.get('texto_depois', 'SEGUINDO')                      # botão cresce com o texto
    larg = max(440, text_w(c, td, 54) + 190 if followed else text_w(c, it.get('texto', 'SEGUIR'), 58) + 110)
    rrect(c, -larg / 2, -62, larg, 124, 62); fill_out(c, WHITE if followed else CORAL)
    if followed:
        text(c, td, 38, 0, 54, INK)
        cx = -larg / 2 + 70; ellipse(c, cx, 0, 30, 30); c.set_source_rgb(*GREEN); c.fill(); check_mark(c, cx, 0, 34)
    else:
        text(c, it.get('texto', 'SEGUIR'), 0, 0, 58)
    c.restore()
    confete(c, lt, t_ck, W / 2, y - 30)
    if lt < t_ck + .5:
        from .personagem import mao
        m = eout((lt - (t_ck - .85)) / .7)
        v.elenco_lista()[0].mao(c, lerp(930, W / 2 + 70, m), lerp(1900, y + 55, m), 42, -.35, 'aponta')

def rodape(c, it, lt, t0, t1, v):
    """faixa discreta de texto no rodapé (crédito, fonte): aparece com fade e some com fade antes de t1"""
    a = clamp01((lt - t0) / .3)
    if t1 is not None: a *= clamp01((t1 - lt) / .4)
    if a <= 0: return
    tam = it.get('tamanho', 30); w = text_w(c, it['texto'], tam) + 70; y = it.get('y', 1840)
    c.push_group()
    rrect(c, W / 2 - w / 2, y - 28, w, 56, 28); c.set_source_rgba(*INK, .55); c.fill()
    text(c, it['texto'], W / 2, y, tam, WHITE)
    c.pop_group_to_source(); c.paint_with_alpha(a)

def _quebrar(c, texto, tam, larg):
    linhas, atual = [], ''
    for w in texto.split():
        t = (atual + ' ' + w).strip()
        if atual and text_w(c, t, tam) > larg: linhas.append(atual); atual = w
        else: atual = t
    return linhas + ([atual] if atual else [])

def citacao(c, it, lt, t0, t1, v):
    """citação em destaque (frase do dia): texto entre aspas quebrado em linhas dentro de um painel escuro,
    com a referência embaixo. `tamanho` diminui sozinho até caber em `max_linhas` (padrão 6)"""
    a = clamp01((lt - t0) / .45)
    if t1 is not None: a *= clamp01((t1 - lt) / .35)
    if a <= 0: return
    if it.get('escurecer', .45): dim(c, it.get('escurecer', .45) * a)
    tam, larg = it.get('tamanho', 60), it.get('largura', 860)
    txt = it['texto'] if it.get('sem_aspas') else '“' + it['texto'] + '”'
    linhas = _quebrar(c, txt, tam, larg)
    while len(linhas) > it.get('max_linhas', 6) and tam > 34: tam -= 3; linhas = _quebrar(c, txt, tam, larg)
    lh = tam * 1.22; ref = it.get('ref'); h = len(linhas) * lh + (tam * 1.3 if ref else 0) + 90
    y0 = it.get('y', 900) - h / 2; k = .94 + .06 * eout((lt - t0) / .5)
    c.save(); c.translate(W / 2, it.get('y', 900)); c.scale(k, k); c.translate(-W / 2, -it.get('y', 900))
    c.push_group()
    rrect(c, W / 2 - larg / 2 - 50, y0, larg + 100, h, 40); c.set_source_rgba(*INK, .72); c.fill()
    y = y0 + 45 + lh / 2
    for ln in linhas: text(c, ln, W / 2, y, tam, WHITE); y += lh
    if ref: text(c, ref, W / 2, y + tam * .2, tam * .72, hexc(it.get('cor_ref', '#ffd54a')))
    c.pop_group_to_source(); c.paint_with_alpha(a); c.restore()

CARDS = dict(citacao=citacao, rodape=rodape, titulo=titulo, badge=badge, selo=selo, chip=chip, check=check, chat=chat, lista=lista, editor=editor,
             moldura=moldura, botao_seguir=botao_seguir)

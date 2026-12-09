"""Legendas palavra a palavra e boca sincronizada por letra + volume."""
import re
from .base import text, text_w, ease_out_back, clamp01, rrect, YEL, WHITE, INK, W

VOG = r'[aeiouáéíóúâêôãõàü]+'
UNAC = {'á': 'a', 'â': 'a', 'ã': 'a', 'à': 'a', 'é': 'e', 'ê': 'e', 'í': 'i', 'ó': 'o', 'ô': 'o', 'õ': 'o', 'ú': 'u', 'ü': 'u'}
LABIAIS, DENTES = set('mbp'), set('fv')

def silabas(w):
    w = re.sub(r'[^a-záéíóúâêôãõàçü]', '', w.lower())
    return max(1, len(re.findall(VOG, w)))

def vis_vogal(ch):
    return {'a': 'aberta', 'o': 'O', 'u': 'O', 'e': 'E', 'i': 'E'}.get(UNAC.get(ch, ch))

def boca_em(chars, t, nivel=None):
    """(nível 0-1, (forma, abertura) ou None) pra quem está falando.
    chars = [(letra, início, fim)] em tempo global; nivel(t) = volume do áudio (ou None sem áudio)."""
    t2 = t + .03                                   # a boca adianta um pouco o som
    if not chars or not (chars[0][1] <= t2 < chars[-1][2]): return 0.0, None
    lvl = nivel(t2) if nivel else .8
    ab = clamp01((lvl - .06) / .6)
    i = next((k for k, (ch, a, e) in enumerate(chars) if a <= t2 < e), None)
    if i is None: return lvl, ('fechada', 0)
    ch = chars[i][0].lower()
    if not ch.isalpha():
        return lvl, (('meia', .25) if lvl > .3 and ch.isspace() else ('fechada', 0))
    if ch in LABIAIS: return lvl, ('fechada', 0)
    if ch in DENTES: return lvl, ('E', .15)
    v = vis_vogal(ch)
    if v: return lvl, (v, max(.25, ab))
    for ch2, _, _ in chars[i + 1:i + 4]:          # consoante: já vai pra forma da próxima vogal
        if not ch2.isalpha(): break
        v2 = vis_vogal(ch2.lower())
        if v2: return lvl, (v2, ab * .45)
    return lvl, ('meia', ab * .5)

def palavras_de(chars):
    """[(palavra, início, fim)] a partir das letras"""
    out, cur, i0 = [], "", None
    for i, (ch, a, e) in enumerate(chars + [(' ', 0, 0)]):
        if ch.isspace():
            if cur: out.append((cur, chars[i0][1], chars[i - 1][2])); cur = ""
        else:
            if not cur: i0 = i
            cur += ch
    return out

def estimar_letras(texto, inicio=0.0):
    """sem voz gerada: tempos estimados (sílabas) pra cada letra"""
    out, t = [], inicio
    for w in texto.split():
        d = .16 * silabas(w) + .05
        for j, ch in enumerate(w): out.append((ch, t + j * d / len(w), t + (j + 1) * d / len(w)))
        t += d
        pausa = .18 if w[-1] in ',:' else .32 if w[-1] in '.?!' else 0
        out.append((' ', t, t + pausa + .02)); t += pausa + .02
    return out[:-1] if out else out

def blocos(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w[0][-1] in ',.?!:': out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def legendas(c, words, t, y=1660, tamanho=88, ativa=YEL, normal=WHITE):
    """blocos de até 3 palavras; a palavra falada fica destacada e dá um 'pop'"""
    for ch in blocos(words):
        if ch[0][1] - .05 <= t < ch[-1][2] + .25:
            size = tamanho; labels = [w[0].upper() for w in ch]
            ws = [text_w(c, l, size) for l in labels]; gap = 34; total = sum(ws) + gap * (len(ws) - 1)
            if total > W - 80:
                size *= (W - 80) / total; ws = [text_w(c, l, size) for l in labels]; total = sum(ws) + gap * (len(ws) - 1)
            x = (W - total) / 2
            for (wd, s0, e0), lab, wv in zip(ch, labels, ws):
                if t >= s0 - .05:
                    pop = ease_out_back((t - s0) / .15) if t < s0 + .15 else 1
                    on = s0 <= t < e0 + .05
                    text(c, lab, x + wv / 2, y, size, ativa if on else normal, stroke=11, scale=(.85 + .15 * pop) * (1.08 if on else 1))
                x += wv + gap
            break

def _norm(w): return re.sub(r'[^\w]', '', w.lower())

def legenda_palavra(c, words, t, y=1240, tamanho=150, enfase=(), ativa=YEL, normal=WHITE):
    """uma palavra por vez, grande, no meio da tela (estilo Shorts). Palavras de `enfase` saem em amarelo."""
    atual = None
    for w, a, e in words:
        if a - .04 <= t: atual = (w, a, e)
        else: break
    if not atual or t > atual[2] + .35: return
    w, a, e = atual; lab = re.sub(r'[,.;:!?…"“”«»]+$', '', w.upper()) or w.upper()
    size = tamanho; wd = text_w(c, lab, size)
    if wd > W - 90: size *= (W - 90) / wd
    pop = ease_out_back((t - a) / .14) if t < a + .14 else 1
    cor = ativa if _norm(w) in {_norm(x) for x in enfase} else normal
    text(c, lab, W / 2, y, size, cor, stroke=14, scale=.82 + .18 * pop)

def frase_no_alto(c, words, t, y=560, tamanho=50):
    """a frase inteira que está sendo dita, pequena, no alto (ajuda quem assiste sem som)"""
    frases, cur = [], []
    for wd in words:
        cur.append(wd)
        if wd[0][-1] in '.?!:;' or (wd[0][-1] == ',' and len(cur) >= 4) or len(cur) >= 9: frases.append(cur); cur = []
    if cur: frases.append(cur)
    for fr in frases:
        if fr[0][1] - .05 <= t < fr[-1][2] + .3:
            linhas, lin = [], []
            for w in fr:
                lin.append(w[0].upper())
                if text_w(c, ' '.join(lin), tamanho) > W - 120 and len(lin) > 1: linhas.append(lin[:-1]); lin = lin[-1:]
            linhas.append(lin)
            for k, l in enumerate(linhas):
                text(c, ' '.join(l), W / 2, y + (k - (len(linhas) - 1) / 2) * tamanho * 1.15, tamanho, WHITE, stroke=8)
            return

def selo(c, texto, y=400, tamanho=40, alfa=1.0):
    """selo escuro com a referência (ex. MATEUS 11,28), como etiqueta de citação"""
    lab = texto.upper(); wd = text_w(c, lab, tamanho) + 56; h = tamanho * 1.6
    c.save(); c.push_group()
    rrect(c, W / 2 - wd / 2, y - h / 2, wd, h, h / 2); c.set_source_rgba(*INK, .78); c.fill()
    text(c, lab, W / 2, y, tamanho, WHITE)
    c.pop_group_to_source(); c.paint_with_alpha(alfa); c.restore()

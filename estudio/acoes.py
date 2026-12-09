"""Catálogo de ações dos personagens. Toda ação começa num tempo ('em' em segundos ou 'na_palavra')
e pode mirar âncoras do ambiente ('monitor', 'poster', 'teclado'...) ou outro personagem do elenco.

Ações:  pose, acenar, contar, joinha, apontar_si, comemorar, expressao, olhar, andar_ate, pular_entrada,
        comemorar_pulo, apontar, tocar, bater_tecla, pegar, mostrar, entregar, high_five
"""
import math, re, unicodedata
from .base import lerp, eio, clamp01
from .personagem import ARMS, arm_mix, braco_ate

ARM_T = .2

def _norm(w):
    w = unicodedata.normalize('NFD', w.lower()); w = ''.join(ch for ch in w if unicodedata.category(ch) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)

def palavra(cena, pref):
    """início (tempo local) da primeira palavra da fala que começa com pref"""
    p = _norm(pref)
    for w, a, e in cena['words']:
        if _norm(w).startswith(p): return a
    raise KeyError(f"a palavra '{pref}' não está na fala da cena '{cena.get('id', '?')}': {[w for w, _, _ in cena['words']]}")

def t_de(cena, ref, padrao=None):
    if ref is None: return padrao
    if isinstance(ref, (int, float)): return float(ref)
    if isinstance(ref, str): return cena['dur'] if ref == 'fim' else palavra(cena, ref)
    if isinstance(ref, dict): return t_de(cena, ref.get('na_palavra', ref.get('em')), padrao) + ref.get('atraso', 0)
    return padrao

def inicio(cena, it):
    base = palavra(cena, it['na_palavra']) if 'na_palavra' in it else float(it.get('em', 0))
    return base + it.get('atraso', 0)

def fim(cena, it, t0, padrao=None):
    if 'ate' in it: return t_de(cena, it['ate'])
    if 'dur' in it: return t0 + it['dur']
    return padrao

def landing(d):
    """achata e estica depois de pousar (d = tempo desde o pouso)"""
    return 1 - .2 * math.exp(-d * 9) * math.cos(d * 26) if d >= 0 else 1.08

# ---------------- estado ----------------
def estado_inicial(x, expr='feliz', segura=None):
    arm = {'celular': 'mostra', 'xicara': 'xicara_mostra'}.get(segura, 'baixo')
    return dict(x=x, expr=expr, arm_r=arm, arm_l='baixo', look=0.0, walk=None, jump=0.0, squash=1.0, wave=0.0,
                visivel=True, segura=segura)

ANT = .09      # antecipação: o braço recua um pouco antes do gesto (começa um pouco antes da palavra)
RECUO = .14    # quanto recua (fração do caminho)

def back(x, s=1.70158):
    """vai até 1 passando um pouco do ponto e volta (s = quanto passa)"""
    x = clamp01(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2

def curva_gesto(t, dur):
    """t = tempo desde o início do gesto (a palavra). Recua antes, vai com força, passa do ponto e assenta."""
    if t < -ANT: return 0.0
    if t < 0: return -RECUO * math.sin(math.pi / 2 * (t + ANT) / ANT)
    return -RECUO + (1 + RECUO) * back(t / dur)

def impulso(d):
    """reação do corpo a um gesto: balança e assenta (d = tempo desde o gesto)"""
    return math.exp(-d * 5.5) * math.sin(d * 13) if d > 0 else 0.0

def set_braco(st, lado, pose, lt, t0, t1=None, dur=ARM_T, volta='baixo'):
    mola = dur >= .1
    if lt < t0 - (ANT if mola else 0): return
    k = 'arm_r' if lado == 'direita' else 'arm_l'
    prev = st[k]
    if mola:
        v = arm_mix(prev, pose, curva_gesto(lt - t0, dur * 1.5), livre=True)
        st.setdefault('impulsos', []).append((t0, 1 if lado == 'direita' else -1, 1.0))
    else:
        v = arm_mix(prev, pose, (lt - t0) / dur) if dur > 0 else pose
    if t1 is not None and lt > t1:
        v = arm_mix(pose, volta, back((lt - t1) / (ARM_T * 1.4), .9), livre=True)
        if mola: st['impulsos'].append((t1, -1 if lado == 'direita' else 1, .5))
    st[k] = v

def reacao(st, lt):
    """inclinação do corpo, da cabeça (atrasada) e do cabelo (mais atrasado) a partir dos gestos"""
    imps = st.get('impulsos', [])
    corpo = sum(a * s * .03 * impulso(lt - t) for t, s, a in imps)
    cabeca = sum(a * s * .055 * impulso(lt - t - .06) for t, s, a in imps)
    cabelo = sum(-a * s * 9 * impulso(lt - t - .12) for t, s, a in imps)
    return corpo, cabeca, cabelo

class Ctx:
    """o que as ações precisam saber pra calcular o quadro"""
    def __init__(self, cena, lt, amb, elenco, escala, pe_y):
        self.cena, self.lt, self.amb, self.elenco, self.s, self.pe_y = cena, lt, amb, elenco, escala, pe_y
        self.st = {}; self.eventos = []

    def ponto(self, alvo, quem=None):
        """posição global de uma âncora, de outro personagem (cabeça) ou [x, y]"""
        if isinstance(alvo, (list, tuple)): return tuple(alvo)
        if alvo in self.st:
            p = self.elenco[alvo]; return (self.st[alvo]['x'], self.pe_y + p.head_y() * self.s)
        return self.amb.ancora(alvo)

    def local(self, quem, g):
        """global -> local do corpo (escala João, pro braco_ate); devolve (lado, (x, y))"""
        p = self.elenco[quem]; st = self.st[quem]
        lx, ly = (g[0] - st['x']) / self.s, (g[1] - (self.pe_y - st['jump'])) / self.s
        kx = p.d['sw'] / 120.0; ky = (p.d['leg'] + 20 + p.d['torso']) / 495.0
        lx, ly = lx / kx, ly / ky
        return ('direita', (lx, ly)) if lx >= 0 else ('esquerda', (-lx, ly))

    def evento(self, tipo, t, **kw): self.eventos.append(dict(tipo=tipo, t=t, **kw))

# ---------------- ações ----------------
def a_pose(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; lado = it.get('lado', 'direita'); pose = it['braco']
    volta = it.get('volta') or ({'xicara': 'xicara_mostra', 'celular': 'mostra'}.get(st.get('segura'), 'baixo') if lado == 'direita' else 'baixo')
    set_braco(st, lado, pose, ctx.lt, t0, t1, volta=volta)
    if pose == 'aceno' and lado == 'direita' and t0 <= ctx.lt < (t1 if t1 is not None else 1e9): st['wave'] = ctx.lt

def a_acenar(ctx, quem, it, t0, t1): a_pose(ctx, quem, dict(it, braco='aceno'), t0, t1)
def a_contar(ctx, quem, it, t0, t1): a_pose(ctx, quem, dict(it, braco=f"conta{int(it.get('n', 1))}"), t0, t1)
def a_joinha(ctx, quem, it, t0, t1): a_pose(ctx, quem, dict(it, braco='joinha'), t0, t1)
def a_apontar_si(ctx, quem, it, t0, t1): a_pose(ctx, quem, dict(it, braco='self'), t0, t1)

def a_comemorar(ctx, quem, it, t0, t1):
    st = ctx.st[quem]
    set_braco(st, 'direita', 'up', ctx.lt, t0, t1); set_braco(st, 'esquerda', 'up', ctx.lt, t0, t1)
    if ctx.lt >= t0 and (t1 is None or ctx.lt < t1): st['expr'] = it.get('expressao', 'orgulhoso')

def a_expressao(ctx, quem, it, t0, t1):
    if t0 <= ctx.lt < (t1 if t1 is not None else 1e9): ctx.st[quem]['expr'] = it['nome']

def a_olhar(ctx, quem, it, t0, t1):
    if not (t0 <= ctx.lt < (t1 if t1 is not None else 1e9)): return
    st = ctx.st[quem]
    if it.get('alvo', 'camera') == 'camera': st['look'] = 0.0; return
    gx = ctx.ponto(it['alvo'])[0]; st['look'] = .7 if gx > st['x'] else -.7

def x_andar(ctx, quem, it, t0, x_atual):
    """posição x durante/depois do andar_ate (calculada antes das outras ações)"""
    alvo = it['alvo']
    xt = ctx.amb.x_de(alvo) if not (isinstance(alvo, str) and alvo in ctx.elenco) else ctx.st[alvo]['x']
    xt += it.get('distancia', 0)
    dur = it.get('dur', max(.5, abs(xt - x_atual) / 320))
    k = (ctx.lt - t0) / dur
    walk = (ctx.lt - t0) * 13 if 0 <= k < 1 else None
    return (x_atual if k < 0 else lerp(x_atual, xt, eio(k))), walk, xt

def a_pular_entrada(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; d = ctx.lt - t0; tl = .3
    if d < 0: st['visivel'] = False; return
    st['jump'] = 520 * (1 - (d / tl) ** 2) if d < tl else 0
    st['squash'] = landing(d - tl)
    set_braco(st, 'direita', 'up', ctx.lt, t0, t0 + tl + .15, dur=.01); set_braco(st, 'esquerda', 'up', ctx.lt, t0, t0 + tl + .15, dur=.01)
    ctx.evento('impacto', t0 + tl, forca=16)

def a_comemorar_pulo(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; d = ctx.lt - t0; tj = .5
    if -.14 <= d < 0: st['squash'] = 1 - .12 * math.sin(math.pi * (d + .14) / .14 * .5)   # agacha antes de pular
    if 0 <= d < tj: st['jump'] = 260 * math.sin(math.pi * d / tj); st['squash'] = 1.06
    elif d >= tj: st['squash'] = landing(d - tj)
    a_comemorar(ctx, quem, it, t0, t1)
    ctx.evento('impacto', t0 + tj, forca=10)

def _mirar(ctx, quem, alvo, mao):
    lado, loc = ctx.local(quem, ctx.ponto(alvo, quem))
    return lado, braco_ate(loc, mao)

def a_apontar(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; lado, pose = _mirar(ctx, quem, it['alvo'], 'aponta')
    set_braco(st, lado, pose, ctx.lt, t0, t1)
    if t0 <= ctx.lt < (t1 if t1 is not None else 1e9): st['look'] = .7 if lado == 'direita' else -.7

def a_tocar(ctx, quem, it, t0, t1):
    t1 = t1 if t1 is not None else t0 + .7
    a_apontar(ctx, quem, it, t0, t1)
    g = ctx.ponto(it['alvo']); ctx.evento('brilho', t0 + .25, x=g[0], y=g[1]); ctx.evento('tocou', t0 + .25, alvo=it['alvo'])

def a_bater_tecla(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; alvo = it.get('alvo', 'teclado')
    lado, pose = _mirar(ctx, quem, alvo, 'punho')
    set_braco(st, lado, 'tecla_alto', ctx.lt, t0 - .25, dur=.17)
    set_braco(st, lado, pose, ctx.lt, t0 - .08, t1 if t1 is not None else t0 + .6, dur=.08)
    if t0 <= ctx.lt < t0 + .1: st['squash'] = .97
    st['look'] = .6 if lado == 'direita' else -.6
    ctx.evento('flash_tela', t0); ctx.evento('impacto', t0, forca=16)

def a_pegar(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; obj = it.get('objeto', 'celular')
    lado, pose = _mirar(ctx, quem, it.get('alvo', obj), 'punho')
    depois = it.get('depois', 'celular')         # 'celular' = perto da boca, 'mostra' = na frente do peito
    set_braco(st, lado, pose, ctx.lt, t0, dur=.2)
    if ctx.lt >= t0 + .25:
        set_braco(st, lado, depois, ctx.lt, t0 + .25, t1, dur=.35); st['segura'] = obj
    if ctx.lt < t0 + .25: st['look'] = .5 if lado == 'direita' else -.5
    ctx.evento('pegou', t0 + .25, objeto=obj)

def a_mostrar(ctx, quem, it, t0, t1):
    a_pose(ctx, quem, dict(it, braco='mostra' if ctx.st[quem].get('segura') else 'mostra_vazio'), t0, t1)

def a_entregar(ctx, quem, it, t0, t1):
    st = ctx.st[quem]; outro = it['para']; so = ctx.st[outro]
    meio = ((st['x'] + so['x']) / 2, ctx.pe_y - 470 * ctx.s)
    lado, pose = ctx.local(quem, meio)[0], braco_ate(ctx.local(quem, meio)[1], 'celular')
    outro_lado = 'esquerda' if lado == 'direita' else 'direita'
    if (st['arm_r'] if outro_lado == 'direita' else st['arm_l']) in ('mostra', 'celular'):
        set_braco(st, outro_lado, 'baixo', ctx.lt, t0, dur=.2)       # larga do outro braço pra não ter 2 celulares
    set_braco(st, lado, pose, ctx.lt, t0, t0 + .45, dur=.3)
    if ctx.lt >= t0 + .45: st['segura'] = None
    lado2, pose2 = ctx.local(outro, meio)[0], braco_ate(ctx.local(outro, meio)[1], 'punho')
    set_braco(so, lado2, pose2, ctx.lt, t0 + .2, dur=.25)
    if ctx.lt >= t0 + .45:
        set_braco(so, lado2, 'mostra', ctx.lt, t0 + .45, t1, dur=.3); so['segura'] = it.get('objeto', 'celular')

def a_high_five(ctx, quem, it, t0, t1):
    outro = it['com']; a, b = ctx.st[quem], ctx.st[outro]
    meio = ((a['x'] + b['x']) / 2, ctx.pe_y - 690 * ctx.s)
    for q in (quem, outro):
        lado, loc = ctx.local(q, meio)
        set_braco(ctx.st[q], lado, braco_ate(loc, 'aceno'), ctx.lt, t0 - .25, t0 + .35, dur=.25)
    ctx.evento('impacto', t0, forca=12); ctx.evento('estrelas', t0, x=meio[0], y=meio[1])

ACOES = dict(pose=a_pose, acenar=a_acenar, contar=a_contar, joinha=a_joinha, apontar_si=a_apontar_si,
             comemorar=a_comemorar, expressao=a_expressao, olhar=a_olhar, pular_entrada=a_pular_entrada,
             comemorar_pulo=a_comemorar_pulo, apontar=a_apontar, tocar=a_tocar, bater_tecla=a_bater_tecla,
             pegar=a_pegar, mostrar=a_mostrar, entregar=a_entregar, high_five=a_high_five)
TODAS = sorted(list(ACOES) + ['andar_ate'])

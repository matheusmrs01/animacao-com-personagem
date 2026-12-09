"""Som do vídeo: efeitos sonoros sintetizados (nenhum arquivo, nenhuma licença), trilha de fundo procedural
(ou um arquivo seu) e a mixagem com a voz. A trilha abaixa sozinha quando alguém fala (ducking).

No video.json (tudo opcional):
  "trilha": "auto" | "reflexiva" | "nenhuma" | "caminho/musica.mp3" (na pasta do vídeo ou do projeto, ex. "trilhas/piano.mp3"; "trilha_inicio": 24 começa a música no segundo 24),   "volume_trilha": 0.45,   "sons": true
  "trilha_db": -27 (volume médio da trilha antes de abaixar),   "abaixar_trilha": 0.45 (quanto a trilha abaixa na fala, 0-1)
  "som_ambiente": "vento" | "passaros" | "multidao" | "fogueira" | "noite" | "agua" | "nenhum",   "volume_ambiente": 0.5
     (também por cena, ou no ambiente.json do cenário como "som"; a cena vale mais que o cenário, que vale mais que o vídeo)
  "lufs": -14 (volume final integrado, padrão das redes; null desliga a normalização)
  e em cada cena: "sons": [{"tipo": "ding", "na_palavra": "pronto", "volume": 0.5}]
Os efeitos saem sozinhos a partir das ações, efeitos, cards, cortes e transições (ver pistas()).
"""
import os, math, functools, wave
import numpy as np
from .voz import SR, decodificar

# ---------------- síntese ----------------
def _t(dur): return np.arange(int(dur * SR)) / SR

def _ruido(dur, seed=0): return np.random.default_rng(seed).uniform(-1, 1, int(dur * SR))

def _decai(n, queda, ataque=.003):
    t = np.arange(n) / SR
    return np.minimum(1, t / ataque) * np.exp(-t / queda)

def _passa_baixa(x, corte):
    """filtro de 1 polo; corte em Hz (número ou um valor por amostra)"""
    corte = np.broadcast_to(np.asarray(corte, float), x.shape)
    a = 1 - np.exp(-2 * np.pi * corte / SR); y = np.empty_like(x); v = 0.0
    for i in range(len(x)): v += a[i] * (x[i] - v); y[i] = v
    return y

def _passa_alta(x, corte): return x - _passa_baixa(x, corte)

def _norm(x, pico=1.0):
    m = np.abs(x).max()
    return x * (pico / m) if m > 0 else x

def _seno_varrido(f0, f1, dur, curva=2.0):
    t = _t(dur); k = (t / dur) ** (1 / curva); f = f0 + (f1 - f0) * k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

@functools.lru_cache(None)
def efeito(nome):
    """devolve o som (mono, float) de um efeito do catálogo"""
    if nome in ('whoosh', 'whoosh_curto', 'swish'):
        dur = {'whoosh': .42, 'whoosh_curto': .24, 'swish': .16}[nome]
        n = int(dur * SR); u = np.linspace(0, 1, n)
        corte = 500 + 5000 * np.sin(np.pi * u) ** 2
        x = _passa_baixa(_ruido(dur, 1), corte) * np.sin(np.pi * u) ** 1.5
        return _norm(x, .9 if nome != 'swish' else .5)
    if nome == 'pop':
        x = _seno_varrido(380, 950, .09, 3) * _decai(int(.09 * SR), .028)
        return _norm(x, .8)
    if nome == 'click':
        n = int(.03 * SR)
        x = _passa_alta(_ruido(.03, 2), 2500) * _decai(n, .004) + .4 * np.sin(2 * np.pi * 1900 * _t(.03)) * _decai(n, .006)
        return _norm(x, .7)
    if nome == 'tecla':
        n = int(.12 * SR)
        x = _passa_alta(_ruido(.12, 3), 1800) * _decai(n, .008) + .9 * np.sin(2 * np.pi * 160 * _t(.12)) * _decai(n, .035)
        return _norm(x, .9)
    if nome == 'ding':
        t = _t(.9)
        x = (np.sin(2 * np.pi * 1568 * t) * _decai(len(t), .38) + .5 * np.sin(2 * np.pi * 2349 * t) * _decai(len(t), .22)
             + .25 * np.sin(2 * np.pi * 3136 * t) * _decai(len(t), .12))
        return _norm(x, .6)
    if nome == 'brilho':
        x = np.zeros(int(.55 * SR))
        for i, f in enumerate((2093, 2637, 3136, 4186)):
            s = np.sin(2 * np.pi * f * _t(.3)) * _decai(int(.3 * SR), .07); i0 = int(i * .045 * SR); x[i0:i0 + len(s)] += s
        return _norm(x, .5)
    if nome == 'impacto':
        n = int(.4 * SR)
        x = _seno_varrido(130, 38, .4, .5) * _decai(n, .11) + .35 * _passa_baixa(_ruido(.4, 4), 900) * _decai(n, .05)
        return _norm(x, 1.0)
    if nome == 'boing':
        t = _t(.32); f = 170 + 520 * (t / .32) ** .7 + 25 * np.sin(2 * np.pi * 18 * t)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / .32) ** .5
        return _norm(x, .55)
    if nome == 'palmas':
        x = np.zeros(int(.2 * SR))
        for k, atraso in enumerate((0, .011, .019)):
            n = int(.15 * SR); s = _passa_alta(_passa_baixa(_ruido(.15, 5 + k), 3500), 700) * _decai(n, .03)
            i0 = int(atraso * SR); x[i0:i0 + n] += s
        return _norm(x, .9)
    if nome == 'glitch':
        n = int(.32 * SR); rng = np.random.default_rng(6)
        passo = rng.integers(60, 400, 40); niveis = rng.uniform(-1, 1, 40)
        x = np.repeat(niveis, passo)[:n]; x = np.pad(x, (0, n - len(x)))
        x *= (rng.random(n // 1200 + 1) > .3).repeat(1200)[:n]
        x += .4 * np.sign(np.sin(2 * np.pi * 220 * _t(.32)))
        return _norm(x * np.linspace(1, .2, n), .45)
    raise KeyError(f"som desconhecido '{nome}'. Existem: {SONS}")

SONS = ['whoosh', 'whoosh_curto', 'swish', 'pop', 'click', 'tecla', 'ding', 'brilho', 'impacto', 'boing', 'palmas', 'glitch']

# ---------------- trilha procedural ----------------
NOTA = lambda n: 440 * 2 ** ((n - 69) / 12)        # número MIDI -> Hz

def trilha_auto(dur, bpm=100, seed=0):
    """loop alegre e leve (lo-fi pop): pad, arpejo, baixo e bateria. Estéreo (n, 2)."""
    batida = 60 / bpm; compasso = 4 * batida; n = int(dur * SR) + 1
    L = np.zeros(n); R = np.zeros(n)
    acordes = [(48, [60, 64, 67, 71]), (43, [59, 62, 67, 74]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 76])]   # Cmaj7 G Am7 Fmaj7

    def poe(dest, t0, s, vol=1.0):
        i0 = int(t0 * SR)
        if i0 >= n: return
        s = s[:n - i0]; dest[i0:i0 + len(s)] += vol * s

    t_pad = _t(compasso + .6)
    env_pad = np.minimum(1, t_pad / .35) * np.minimum(1, (compasso + .6 - t_pad) / .5)
    bumbo = _seno_varrido(115, 42, .3, .4) * _decai(int(.3 * SR), .09)
    caixa = (_passa_alta(_ruido(.2, 7), 1200) * _decai(int(.2 * SR), .05) * .8
             + np.sin(2 * np.pi * 185 * _t(.2)) * _decai(int(.2 * SR), .03) * .5)
    chimbal = _passa_alta(_ruido(.05, 8), 6000) * _decai(int(.05 * SR), .012)
    k = 0
    while k * compasso < dur:
        t0 = k * compasso; baixo, notas = acordes[k % 4]
        for j, m in enumerate(notas[:3]):              # pad: 3 notas, um pouco desafinadas entre os lados
            for dest, det in ((L, -.0035), (R, .0035)):
                f = NOTA(m) * (1 + det * (1 if j % 2 else -1))
                s = (np.sin(2 * np.pi * f * t_pad) + .25 * np.sin(4 * np.pi * f * t_pad)) * env_pad
                poe(dest, t0, s, .055)
        for b in range(8):                              # arpejo em colcheias
            m = notas[[0, 1, 2, 3, 2, 1, 2, 3][b]] + 12; f = NOTA(m); tt = _t(.4)
            s = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(6 * np.pi * f * tt)) * _decai(len(tt), .12)
            pan = .5 + .35 * math.sin(b * 1.3)
            poe(L, t0 + b * batida / 2, s, .05 * (1 - pan) * 2); poe(R, t0 + b * batida / 2, s, .05 * pan * 2)
        for tb in (0, 1.5, 2):                          # baixo
            tt = _t(.55); f = NOTA(baixo)
            s = (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * _decai(len(tt), .22, .01)
            for dest in (L, R): poe(dest, t0 + tb * batida, s, .2)
        if k > 0 or dur < compasso * 2:                 # bateria entra no 2º compasso
            for tb in (0, 2, 2.5):
                for dest in (L, R): poe(dest, t0 + tb * batida, bumbo, .38)
            for tb in (1, 3):
                for dest in (L, R): poe(dest, t0 + tb * batida, caixa, .16)
            for h in range(8):
                vol = .07 if h % 2 else .045
                poe(L, t0 + h * batida / 2, chimbal, vol * 1.1); poe(R, t0 + h * batida / 2, chimbal, vol * .9)
        k += 1
    est = np.stack([L, R], 1)[:n]
    return est / (np.abs(est).max() or 1)

def trilha_reflexiva(dur, bpm=66, seed=0):
    """trilha calma e contemplativa: pad suave, piano espaçado com eco e baixo longo, sem bateria.
    Progressão I–V–vi–IV em Ré maior (D, A/C#, Bm, G), dois compassos por acorde. Estéreo (n, 2)."""
    batida = 60 / bpm; compasso = 4 * batida; n = int(dur * SR) + 1
    L = np.zeros(n); R = np.zeros(n)
    acordes = [(38, [62, 66, 69, 74, 78]), (37, [61, 64, 69, 73, 76]), (35, [62, 66, 71, 74, 78]), (31, [62, 67, 71, 74, 79])]

    def poe(dest, t0, s, vol=1.0):
        i0 = int(t0 * SR)
        if i0 < 0: s = s[-i0:]; i0 = 0
        if i0 >= n: return
        s = s[:n - i0]; dest[i0:i0 + len(s)] += vol * s

    bloco = 2 * compasso
    t_pad = _t(bloco + 2.5)
    env_pad = np.minimum(1, t_pad / 1.6) * np.clip((bloco + 2.5 - t_pad) / 2.2, 0, 1)

    def piano(f, d=2.6):
        tt = _t(d); e = _decai(len(tt), .75, .006)
        return (np.sin(2 * np.pi * f * tt) + .35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3)
                + .12 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 5)) * e

    padroes = [[0, 2, 1, 3], [4, 2, 3, 1], [0, 3, 2, 4], [1, 2, 4, 3]]
    rnd = np.random.default_rng(seed)
    k = 0
    while k * bloco < dur + bloco:
        t0 = k * bloco - .4; baixo, notas = acordes[k % 4]
        for j, m in enumerate(notas[:3]):                   # pad largo, um pouco desafinado entre os lados
            for dest, det in ((L, -.003), (R, .003)):
                f = NOTA(m) * (1 + det * (1 if j % 2 else -1))
                s = (np.sin(2 * np.pi * f * t_pad) + .15 * np.sin(4 * np.pi * f * t_pad)) * env_pad
                poe(dest, t0, s, .04)
        tt = _t(bloco + 1.5); fb = NOTA(baixo)               # baixo longo
        sb = np.sin(2 * np.pi * fb * tt) * np.minimum(1, tt / .8) * np.clip((bloco + 1.5 - tt) / 1.5, 0, 1)
        for dest in (L, R): poe(dest, t0, sb, .12)
        pd = padroes[k % 4]
        for b in range(8):                                  # piano: uma nota por batida, às vezes respira
            if b in (3, 7) and rnd.random() < .5: continue
            m = notas[pd[b % 4]] + (12 if b >= 4 and b % 2 == 0 else 0)
            s = piano(NOTA(m)); pan = .5 + .3 * math.sin(b * 1.7 + k)
            tb = k * bloco + b * batida + rnd.uniform(-.015, .015)
            poe(L, tb, s, .07 * (1 - pan) * 2); poe(R, tb, s, .07 * pan * 2)
        k += 1
    for dly, fbk in ((.75 * batida, .32), (1.5 * batida, .18)):    # eco pingue-pongue (sensação de espaço)
        d = int(dly * SR); L2, R2 = L.copy(), R.copy()
        L[d:] += fbk * R2[:-d]; R[d:] += fbk * L2[:-d]
    est = np.stack([L, R], 1)[:n] * np.minimum(1, np.arange(n) / (SR * 1.5))[:, None]
    return est / (np.abs(est).max() or 1)

TRILHAS = {'auto': trilha_auto, 'alegre': trilha_auto, 'reflexiva': trilha_reflexiva}

def trilha_arquivo(caminho, dur, inicio=0.0):
    """inicio: segundo da música em que o vídeo começa (pula introduções muito baixas); o loop recomeça dali"""
    x = decodificar(caminho).astype(float)
    if inicio and len(x) - int(inicio * SR) > 2 * SR: x = x[int(inicio * SR):]
    if len(x) == 0: return np.zeros((int(dur * SR) + 1, 2))
    reps = int(math.ceil((dur * SR + 1) / len(x)))
    x = np.tile(x, reps)[:int(dur * SR) + 1]
    x = x / (np.sqrt((x ** 2).mean()) * 4.5 or 1)       # mesmo "volume" médio da trilha automática
    return np.stack([x, x], 1)

# ---------------- ambiente sonoro (cama contínua por cenário) ----------------
def _banda(x, lo=None, hi=None):
    """filtro passa-faixa suave no domínio da frequência (rápido, sem scipy)"""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if lo: g /= 1 + (lo / np.maximum(f, 1e-3)) ** 4
    if hi: g /= 1 + (f / hi) ** 4
    return np.fft.irfft(X * g, len(x))

def _lento(n, rng, ciclo=4.0, minimo=.4):
    """envelope lento e irregular entre `minimo` e 1 (rajada de vento, ondas, murmúrio)"""
    k = max(3, int(n / (ciclo * SR)) + 3)
    pts = rng.uniform(minimo, 1, k); x = np.linspace(0, k - 1, n)
    i = np.floor(x).astype(int); fr = x - i; fr = (1 - np.cos(np.pi * fr)) / 2
    return pts[np.minimum(i, k - 1)] * (1 - fr) + pts[np.minimum(i + 1, k - 1)] * fr

def _rms1(x): return x / (np.sqrt((x ** 2).mean()) or 1)

def _amb_vento(n, rng):
    x = _banda(rng.standard_normal(n), 60, 520) + .35 * _banda(rng.standard_normal(n), 400, 1400)
    return _rms1(x * _lento(n, rng, 5, .25))

def _amb_agua(n, rng):
    x = _banda(rng.standard_normal(n), 120, 900) + .4 * _banda(rng.standard_normal(n), 1500, 5000)
    return _rms1(x * _lento(n, rng, 2.6, .35))

def _amb_multidao(n, rng):
    x = np.zeros(n)
    for _ in range(6):                                # várias "vozes" de murmúrio sem palavra
        x += _banda(rng.standard_normal(n), 250, 1100) * _lento(n, rng, rng.uniform(.25, .6), .05)
    return _rms1(x + .3 * _banda(rng.standard_normal(n), 80, 300))

def _amb_passaros(n, rng):
    x = .55 * _amb_vento(n, rng); t = 0.0
    while True:
        t += rng.uniform(1.2, 3.8)
        if t * SR >= n: break
        f0 = rng.uniform(2400, 3800)
        for j in range(rng.integers(2, 5)):           # 2-4 piados curtos subindo
            d = rng.uniform(.05, .1); tt = np.arange(int(d * SR)) / SR
            fr = f0 * (1 + rng.uniform(.15, .4) * tt / d)
            s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.sin(np.pi * tt / d) ** 2
            i0 = int((t + j * (d + .04)) * SR)
            if i0 + len(s) < n: x[i0:i0 + len(s)] += rng.uniform(1.2, 2.2) * s
    return _rms1(x)

def _amb_fogueira(n, rng):
    x = .8 * _banda(rng.standard_normal(n), 40, 260) * _lento(n, rng, 1.5, .6)
    estalos = np.zeros(n); k = rng.poisson(7 * n / SR)
    for i in rng.integers(0, n - 2000, k):
        d = int(rng.uniform(.004, .02) * SR); estalos[i:i + d] += rng.uniform(.5, 3) * rng.standard_normal(d) * np.exp(-np.arange(d) / (d / 4))
    return _rms1(x + _banda(estalos, 900, 7000))

def _amb_noite(n, rng):
    x = .35 * _amb_vento(n, rng); t = 0.0; f = rng.uniform(4200, 4700)
    while t * SR < n:                                 # grilo: trinados de 3 pulsos
        for j in range(3):
            d = .022; tt = np.arange(int(d * SR)) / SR; i0 = int((t + j * .045) * SR)
            s = np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / d)
            if i0 + len(s) < n: x[i0:i0 + len(s)] += .9 * s
        t += rng.uniform(.45, .8)
    return _rms1(x)

AMBIENTES_SOM = {'vento': _amb_vento, 'agua': _amb_agua, 'multidao': _amb_multidao, 'passaros': _amb_passaros,
                 'fogueira': _amb_fogueira, 'noite': _amb_noite}

@functools.lru_cache(maxsize=16)
def som_ambiente(nome, dur, seed=0):
    """cama estéreo (n, 2) com RMS 1; os dois lados com sementes diferentes (som largo)"""
    if nome not in AMBIENTES_SOM: raise KeyError(f"som de ambiente desconhecido '{nome}'. Existem: {sorted(AMBIENTES_SOM)}")
    n = int(dur * SR) + 1
    L = AMBIENTES_SOM[nome](n, np.random.default_rng(seed)); R = AMBIENTES_SOM[nome](n, np.random.default_rng(seed + 1))
    return np.stack([L, R], 1)

def _ambiente_da_cena(video, cena):
    sc = cena['spec']
    if 'som_ambiente' in sc: return sc['som_ambiente']
    nome = sc.get('ambiente')
    if nome:
        try: som = video.amb(nome).spec.get('som')
        except Exception: som = None
        if som: return som
    return video.spec.get('som_ambiente')

AMB_DB = -36          # volume médio do ambiente com volume_ambiente 0.5

def pista_ambiente(video, n):
    """ambiente de cada cena, com troca suave (0,6 s) entre cenas"""
    out = np.zeros((n, 2)); xf = int(.6 * SR); usado = False
    for i, cena in enumerate(video.cenas):
        nome = _ambiente_da_cena(video, cena)
        if not nome or nome == 'nenhum': continue
        vol = cena['spec'].get('volume_ambiente', video.spec.get('volume_ambiente', .5))
        a = max(0, int(cena['start'] * SR) - xf // 2); b = min(n, int((cena['start'] + cena['dur']) * SR) + xf // 2)
        cama = som_ambiente(nome, round(video.total + 1, 1), seed=sorted(AMBIENTES_SOM).index(nome))[a:b]
        env = np.ones(b - a); k = min(xf, (b - a) // 2)
        if i > 0: env[:k] = np.linspace(0, 1, k)
        if i < len(video.cenas) - 1: env[-k:] = np.linspace(1, 0, k)
        out[a:b] += cama * (env * 10 ** (AMB_DB / 20) * vol / .5)[:, None]; usado = True
    return out if usado else None

# ---------------- pistas: quando tocar cada efeito ----------------
SOM_ACAO = {'pular_entrada': [(0, 'whoosh_curto', .45), (.3, 'impacto', .7)],
            'comemorar_pulo': [(-.05, 'boing', .5), (.5, 'impacto', .45)],
            'bater_tecla': [(0, 'tecla', .8)], 'tocar': [(.25, 'pop', .55)], 'pegar': [(.22, 'pop', .45)],
            'entregar': [(0, 'whoosh_curto', .3), (.45, 'pop', .5)], 'high_five': [(0, 'palmas', .9)],
            'apontar': [(0, 'swish', .35)], 'joinha': [(0, 'swish', .3)], 'mostrar': [(0, 'swish', .3)],
            'comemorar': [(0, 'swish', .3)]}
SOM_EFEITO = {'flash': ('whoosh_curto', .35), 'zoom_punch': ('impacto', .55), 'zoom_entrada': ('whoosh_curto', .45),
              'glitch': ('glitch', .45), 'estrelas': ('brilho', .5), 'confete': ('brilho', .55), 'impacto': ('impacto', .5),
              'onda_audio': ('pop', .4)}

def pistas(video):
    """lista de (tempo_global, efeito, volume) a partir do que acontece no vídeo"""
    from . import acoes as A
    out = []
    for i, cena in enumerate(video.cenas):
        sc, T = cena['spec'], cena['start']
        def t_it(it):
            try: return T + A.inicio(cena, it)
            except KeyError: return None
        if i > 0: out.append((T - .2, 'whoosh', .45))                 # faixa de transição
        for it in sc.get('acoes', []):
            t = t_it(it)
            if t is None: continue
            for dt, nome, vol in SOM_ACAO.get(it['tipo'], []): out.append((t + dt, nome, vol))
        for ef in sc.get('efeitos', []):
            t = t_it(ef)
            if t is not None and ef['tipo'] in SOM_EFEITO: out.append((t,) + SOM_EFEITO[ef['tipo']])
        for w in sc.get('enfase', []):
            try: out.append((T + A.palavra(cena, w), 'impacto', .3))
            except KeyError: pass
        for card in sc.get('cards', []):
            t = t_it(card)
            if t is None: continue
            out.append((t, 'pop', .4))
            for item in card.get('itens', []):
                if isinstance(item, dict) and 'na_palavra' in item:
                    tt = t_it(item)
                    if tt is not None: out.append((tt, 'pop', .35))
            if card['tipo'] == 'botao_seguir' and 'clique' in card:
                out += [(T + A.t_de(cena, card['clique']), 'click', .7), (T + A.t_de(cena, card['clique']) + .05, 'ding', .45)]
        for ct in sc.get('cortes', []):
            if ct.get('trans') == 'rapido':
                t = t_it(ct)
                if t is not None: out.append((t - .08, 'whoosh_curto', .35))
        for s in sc.get('sons', []):
            t = t_it(s)
            if t is not None: out.append((t, s['tipo'], s.get('volume', .5)))
    out.sort()
    limpo = []                                                        # não repete o mesmo som colado
    for p in out:
        if not any(q[1] == p[1] and abs(q[0] - p[0]) < .12 for q in limpo[-6:]): limpo.append(p)
    return limpo

# ---------------- mixagem ----------------
def _envelope_voz(voz, n):
    """0..1 suave: sobe rápido quando alguém fala e desce devagar"""
    hop = SR // 100; m = len(voz) // hop
    if m == 0: return np.zeros(n)
    rms = np.sqrt((voz[:m * hop].reshape(m, hop) ** 2).mean(1)); alvo = np.clip(rms / .05, 0, 1)
    env = np.zeros(m); v = 0.0
    for i, a in enumerate(alvo):
        v += (a - v) * (.5 if a > v else .04); env[i] = v
    return np.interp(np.arange(n), np.arange(m) * hop, env)

def _limitar(x, teto=.8):
    a = np.abs(x); y = np.where(a < teto, x, np.sign(x) * (teto + (1 - teto) * np.tanh((a - teto) / (1 - teto))))
    return y * .89                                    # deixa ~1 dB de folga pro AAC

VOZ_DB = -16          # volume médio (RMS) da fala, em dBFS (o volume final ainda é ajustado para "lufs")
TRILHA_DB = -27       # volume médio da trilha (antes de abaixar na fala): cama presente, como nos Shorts/Reels
ABAIXAR = .45         # quanto a trilha abaixa quando alguém fala (0 = nada, 1 = some)
LUFS = -14            # volume final integrado (Instagram, TikTok e YouTube tocam perto disso)

def mixar(video):
    """áudio final estéreo (n, 2): voz + trilha (abaixando na fala) + efeitos"""
    spec = video.spec; n = int(video.total * SR) + 1
    voz = np.zeros(n)
    if video.audio is not None: m = min(n, len(video.audio)); voz[:m] = video.audio[:m]
    fala = np.abs(voz) > .01
    if fala.any():                                   # toda voz no mesmo volume, não importa qual seja
        rms = np.sqrt((voz[fala] ** 2).mean()); voz *= 10 ** (VOZ_DB / 20) / rms
    mix = np.stack([voz, voz], 1)
    tr = spec.get('trilha', 'auto')
    if tr and tr != 'nenhuma':
        if tr in TRILHAS: musica = TRILHAS[tr](video.total, spec.get('bpm', 66 if tr == 'reflexiva' else 100))
        else:
            cam = tr if os.path.isabs(tr) else os.path.join(video.pasta, tr)
            if not os.path.exists(cam):                       # "trilhas/reflexiva.mp3" na pasta do projeto
                from .base import raiz_projeto
                cam = os.path.join(raiz_projeto(), tr)
            if not os.path.exists(cam): raise FileNotFoundError(f"trilha não encontrada: {tr} (nem na pasta do vídeo nem na do projeto)")
            musica = trilha_arquivo(cam, video.total, spec.get('trilha_inicio', 0))
        rms_m = np.sqrt((musica ** 2).mean()) or 1        # trilha sempre na mesma distância da voz
        musica = musica[:n] * (10 ** (spec.get('trilha_db', TRILHA_DB) / 20) / rms_m) * spec.get('volume_trilha', .45) / .45
        duck = 1 - spec.get('abaixar_trilha', ABAIXAR) * _envelope_voz(voz, n)
        fade = np.minimum(1, np.minimum(np.arange(n) / (SR * .3), (n - np.arange(n)) / (SR * 1.2)))
        mix[:len(musica)] += musica * (duck * fade)[:len(musica), None]
    amb = pista_ambiente(video, n)
    if amb is not None: mix += amb * (1 - .25 * _envelope_voz(voz, n))[:, None]
    if spec.get('sons', True):
        for t, nome, vol in pistas(video):
            s = efeito(nome) * vol * .5 * spec.get('volume_sons', 1.0); i0 = int(max(0, t) * SR)
            if i0 >= n: continue
            s = s[:n - i0]; mix[i0:i0 + len(s)] += s[:, None]
    return _limitar(mix)

def salvar_wav(audio, caminho):
    est = audio if audio.ndim == 2 else np.stack([audio, audio], 1)
    with wave.open(caminho, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(est, -1, 1) * 32767).astype(np.int16).tobytes())

def normalizar_lufs(ff, wav, alvo=LUFS, pico=-1.0):
    """ajusta o volume final para `alvo` LUFS integrado (EBU R128, 2 passadas do loudnorm do ffmpeg, modo linear:
    só muda o ganho, sem comprimir). Reescreve o wav. Devolve (antes, depois) em LUFS."""
    import subprocess, json as _json, re as _re, os as _os
    r = subprocess.run([ff, '-nostdin', '-hide_banner', '-i', wav, '-af', f'loudnorm=I={alvo}:TP={pico}:LRA=11:print_format=json',
                        '-f', 'null', '-'], capture_output=True, text=True, errors='ignore', stdin=subprocess.DEVNULL)
    m = _json.loads(_re.findall(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr)[-1])
    tmp = wav[:-4] + '_lufs.wav'
    filtro = (f"loudnorm=I={alvo}:TP={pico}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
              f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', wav, '-af', filtro, '-ar', str(SR), tmp],
                   check=True, stdin=subprocess.DEVNULL)
    _os.replace(tmp, wav)
    return float(m['input_i']), alvo

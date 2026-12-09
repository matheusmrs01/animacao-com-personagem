"""Capa do vídeo (thumbnail 1080x1920): campo "capa" no topo do video.json.

{ "capa": { "ambiente": "quarto",                       (padrão: o da 1ª cena)
            "em_cena": {"joao": {"x": "centro", "expressao": "surpreso", "pose": "joinha"}},   (padrão: o da 1ª cena)
            "acoes": [...], "cards": [...], "tela": "video",  (como numa cena; ficam no estado final)
            "corte": "medio" | "close" | "aberto", "foco": "joao",
            "etiqueta": "TUTORIAL" | {"texto", "cor", "y"},
            "titulo": "Desenho animado *só conversando*" | ["LINHA 1", "*LINHA 2*"],   (*palavra* = destaque)
            "y_titulo": 1400, "tamanho_titulo": 128, "cor_titulo": "#ffffff", "cor_destaque": "#ffd166", "caixa": "alta",
            "subtitulo": "...", "y_subtitulo": 1640,
            "no_inicio": 0,       (segundos mostrando a capa no começo do vídeo; 0 = desligado)
            "t": 1.2 } }          (instante do movimento dos objetos/personagem)
Sem "capa": o fim da 1ª cena, sem legenda e sem transição.
"""
import cairo
from .base import W, H, FT, hexc, rrect, fill_out, text, text_w, INK, YEL, WHITE, CORAL
from . import acoes as A

def _cor(x, padrao):
    return hexc(x) if isinstance(x, str) else padrao

def _cena(v, cp):
    """cena sintética parada, montada com os campos da capa"""
    sc0 = v.cenas[0]['spec']
    em = cp.get('em_cena') or sc0.get('em_cena') or {next(iter(v.elenco)): 'centro'}
    if isinstance(em, list): em = {k: pos for k, pos in zip(em, ('esquerda', 'direita', 'centro'))}
    acoes = []
    for q, cfg in em.items():
        pose = cfg.get('pose') if isinstance(cfg, dict) else None
        if pose: acoes.append({'quem': q, 'tipo': pose, 'em': 0} if pose in A.ACOES else
                              {'quem': q, 'tipo': 'pose', 'braco': pose, 'em': 0})
    spec = dict(ambiente=cp.get('ambiente', sc0['ambiente']), em_cena=em, acoes=acoes + cp.get('acoes', []),
                cards=cp.get('cards', []), camera_fixa=True, legendas=False)
    for k in ('tela', 'escala', 'pe_y', 'plano', 'tela_personagem', 'ajustes_ambiente'):
        if k in cp: spec[k] = cp[k]
        elif k == 'tela' and 'tela' in sc0: spec[k] = sc0[k]
    if cp.get('corte'): spec['cortes'] = [dict(plano=cp['corte'], em=0, **({'foco': cp['foco']} if 'foco' in cp else {}))]
    return dict(spec=spec, id='capa', start=0.0, dur=99.0, chars=[], words=[], gwords=[], quem=None)

def _partes(linha):
    """'Faz *isso* hoje' -> [('Faz', False), ('isso', True), ('hoje', False)]"""
    out, dest = [], False
    for k, pedaco in enumerate(linha.split('*')):
        dest = k % 2 == 1
        out += [(w, dest) for w in pedaco.split()]
    return out

def _quebrar(c, texto, tam, larg):
    linhas, atual = [], []
    for w, d in _partes(texto):
        prova = ' '.join(x for x, _ in atual + [(w, d)])
        if atual and text_w(c, prova, tam) > larg: linhas.append(atual); atual = []
        atual.append((w, d))
    return linhas + ([atual] if atual else [])

def _linha(c, partes, y, tam, cor, dest, caixa, stroke):
    """uma linha com palavras em destaque, todas na mesma linha de base"""
    ws = [w.upper() if caixa else w for w, _ in partes]
    c.save(); c.select_font_face(FT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(tam)
    sp = c.text_extents(' ')[4]; avs = [c.text_extents(w)[4] for w in ws]
    _, yb, _, th, _, _ = c.text_extents('H'); base = y - yb - th / 2
    x = W / 2 - (sum(avs) + sp * (len(ws) - 1)) / 2
    for w, (_, d), av in zip(ws, partes, avs):
        c.move_to(x, base); c.text_path(w)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(*INK); c.set_line_width(stroke * 2); c.stroke_preserve()
        c.set_source_rgb(*(dest if d else cor)); c.fill(); x += av + sp
    c.restore()

def _titulo(c, cp):
    tit = cp['titulo']; caixa = cp.get('caixa', 'alta') == 'alta'
    tam = cp.get('tamanho_titulo', 128); larg = 960
    cor, dest = _cor(cp.get('cor_titulo'), WHITE), _cor(cp.get('cor_destaque'), YEL)
    while True:                                      # diminui até caber em até 3 linhas
        if isinstance(tit, list): linhas = [_partes(l) for l in tit]
        else: linhas = _quebrar(c, tit.upper() if caixa else tit, tam, larg)
        maior = max(text_w(c, ' '.join(w.upper() if caixa else w for w, _ in l), tam) for l in linhas)
        if (maior <= larg and len(linhas) <= 3) or tam <= 64: break
        tam -= 6
    alt = tam * 1.02; y0 = cp.get('y_titulo', 1400) - (len(linhas) - 1) * alt / 2
    for k, l in enumerate(linhas): _linha(c, l, y0 + k * alt, tam, cor, dest, caixa, stroke=max(8, tam // 10))

def _faixa(c, y0, y1):
    """escurece o fundo atrás do texto pra ler bem no feed"""
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(.35, *INK, .55); g.add_color_stop_rgba(1, *INK, .75)
    c.rectangle(0, y0, W, y1 - y0); c.set_source(g); c.fill()

def desenhar(v, c, surf):
    from .video import Vista
    cp = v.spec.get('capa')
    if not cp:
        sc = v.cenas[0]; Vista(v, 0, sc['start'] + sc['dur'] - .25).desenhar(c, surf, legenda_=False, transicao_=False); return
    Vista(v, None, cp.get('t', 1.2), cena=_cena(v, cp)).desenhar(c, surf, legenda_=False, transicao_=False)
    if (cp.get('titulo') or cp.get('subtitulo')) and cp.get('faixa', True):
        topo = min(cp.get('y_titulo', 1400), cp.get('y_subtitulo', 1640)) - 330; _faixa(c, topo, H)
    if cp.get('etiqueta'):
        et = cp['etiqueta'] if isinstance(cp['etiqueta'], dict) else {'texto': cp['etiqueta']}
        tam = et.get('tamanho', 60); w = text_w(c, et['texto'], tam) + 90
        c.save(); c.translate(W / 2, et.get('y', 300)); c.rotate(et.get('rot', -.03))
        rrect(c, -w / 2, -tam * .9, w, tam * 1.8, tam * .9); fill_out(c, _cor(et.get('cor'), CORAL))
        text(c, et['texto'], 0, 0, tam); c.restore()
    if cp.get('titulo'): _titulo(c, cp)
    if cp.get('subtitulo'):
        tam = cp.get('tamanho_subtitulo', 52); linhas = _quebrar(c, cp['subtitulo'], tam, 940)
        y0 = cp.get('y_subtitulo', 1640) - (len(linhas) - 1) * tam * .6
        for k, l in enumerate(linhas):
            _linha(c, l, y0 + k * tam * 1.2, tam, _cor(cp.get('cor_subtitulo'), YEL), WHITE, False, stroke=7)

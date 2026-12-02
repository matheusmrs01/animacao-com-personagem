"""Primitivas do estilo flat: cores, formas, texto, easing, caminhos e ffmpeg."""
import cairo, math, os, glob, json, shutil, sys

W, H, FPS = 1080, 1920, 30

# ---------------- caminhos ----------------
RAIZ_PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def raiz_projeto():
    """onde ficam personagens/, ambientes/ e videos/ do usuário (pasta atual, ou ESTUDIO_DADOS)"""
    return os.path.abspath(os.environ.get('ESTUDIO_DADOS', os.getcwd()))

def achar(tipo, nome, arquivo):
    """procura <tipo>/<nome>/<arquivo> no projeto do usuário e depois nos itens iniciais do plugin"""
    for raiz in (raiz_projeto(), RAIZ_PLUGIN):
        p = os.path.join(raiz, tipo, nome, arquivo)
        if os.path.exists(p): return p
    raise FileNotFoundError(f"não achei {tipo}/{nome}/{arquivo} (nem no projeto nem no plugin)")

def pasta_de(tipo, nome):
    p = os.path.join(raiz_projeto(), tipo, nome); os.makedirs(p, exist_ok=True); return p

def ler_json(p):
    with open(p, encoding='utf-8') as f: return json.load(f)

def salvar_json(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False, indent=2)

def find_ffmpeg(nome='ffmpeg'):
    f = shutil.which(nome)
    if f: return f
    if os.name == 'nt':
        g = glob.glob(os.path.expandvars(rf'%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin\{nome}.exe'))
        if g: return g[0]
    return nome

# ---------------- fontes ----------------
def _tem_fonte(trecho):
    dirs = [r'C:\Windows\Fonts', os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Fonts'),
            os.path.expanduser('~/.fonts'), os.path.expanduser('~/.local/share/fonts'), '/usr/share/fonts',
            '/Library/Fonts', os.path.expanduser('~/Library/Fonts')]
    for d in dirs:
        if os.path.isdir(d):
            for _, _, fs in os.walk(d):
                if any(trecho.lower() in f.lower() for f in fs): return True
    return False

_WIN = sys.platform.startswith('win')
FT = 'Archivo Black' if _tem_fonte('ArchivoBlack') else ('Segoe UI Black' if _WIN else 'DejaVu Sans')
FT2 = 'Poppins' if _tem_fonte('Poppins') else ('Segoe UI' if _WIN else 'DejaVu Sans')

# ---------------- cores ----------------
def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

def darker(col, f=0.8): return tuple(v * f for v in col)

INK, YEL, CORAL = hexc('#1d1a33'), hexc('#ffd166'), hexc('#ff8a65')
LIL, GREEN, WHITE, DARK = hexc('#7c8cf0'), hexc('#3ecf8e'), (1, 1, 1), hexc('#2a2a33')

COR = {}                         # cores do personagem ativo (personagem.usar() preenche)
def C(k): return hexc(COR[k]) if isinstance(COR[k], str) else COR[k]

SOMBRA = (0, 14, 0.12)           # sombra suave do estilo flat (dx, dy, alfa)

# ---------------- formas ----------------
def rrect(c, x, y, w, h, r):
    r = max(0.01, min(r, w / 2, h / 2))
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()

def ellipse(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(max(rx, .01), max(ry, .01)); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()

def smooth(c, pts):
    """caminho fechado suave (Catmull-Rom -> Bézier)"""
    n = len(pts); c.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c.curve_to(*c1, *c2, *p2)
    c.close_path()

def poly(c, pts):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()

def fill_out(c, col, sombra=True):
    """preenche o caminho atual com a cor e a sombra suave do estilo"""
    path = c.copy_path()
    if sombra:
        dx, dy, a = SOMBRA
        c.save(); c.new_path(); c.translate(dx, dy); c.append_path(path); c.set_source_rgba(0, 0, 0, a); c.fill(); c.restore()
        c.new_path(); c.append_path(path)
    c.set_source_rgb(*col); c.fill()

def fill(c, col, a=1.0):
    c.set_source_rgba(*col, a); c.fill()

def limb(c, pts, col, w=58, sombra=True):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    if sombra:
        dx, dy, a = SOMBRA
        c.move_to(pts[0][0] + dx, pts[0][1] + dy); [c.line_to(p[0] + dx, p[1] + dy) for p in pts[1:]]
        c.set_source_rgba(0, 0, 0, a); c.set_line_width(w); c.stroke()
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
    c.set_source_rgb(*col); c.set_line_width(w); c.stroke()

def line(c, pts, col, lw, a=1.0):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    if len(pts) == 4: c.curve_to(*pts[1], *pts[2], *pts[3])
    else: [c.line_to(*p) for p in pts[1:]]
    c.set_source_rgba(*col, a); c.set_line_width(lw); c.stroke()

def star(c, x, y, r, col=YEL):
    c.move_to(x, y - r)
    for i in range(1, 8):
        a = -math.pi / 2 + i * math.pi / 4; rr = r if i % 2 == 0 else r * .32
        c.line_to(x + rr * math.cos(a), y + rr * math.sin(a))
    c.close_path(); c.set_source_rgb(*col); c.fill()

def check_mark(c, x, y, s, col=WHITE):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(x - s * .5, y); c.line_to(x - s * .12, y + s * .38); c.line_to(x + s * .55, y - s * .45)
    c.set_source_rgb(*col); c.set_line_width(s * .2); c.stroke()

# ---------------- texto ----------------
def text(c, s, x, y, size, col=WHITE, stroke=0, anchor='c', scale=1.0, font=None, scol=INK):
    c.save(); c.select_font_face(font or FT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    xb, yb, tw, th, _, _ = c.text_extents(s)
    c.translate(x, y); c.scale(scale, scale)
    c.move_to({'c': -tw / 2 - xb, 'l': -xb, 'r': -tw - xb}[anchor], -yb - th / 2); c.text_path(s)
    if stroke:
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(*scol); c.set_line_width(stroke * 2); c.stroke_preserve()
    c.set_source_rgb(*col); c.fill(); c.restore()
    return tw * scale

def text_w(c, s, size, font=None):
    c.select_font_face(font or FT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    return c.text_extents(s)[4]

# ---------------- easing ----------------
def clamp01(x): return max(0.0, min(1.0, x))
def lerp(a, b, k): return a + (b - a) * k
def eio(x): x = clamp01(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp01(x); return 1 - (1 - x) ** 3
def ease_out_back(x):
    x = clamp01(x); k = 1.70158
    return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2

def nova_tela(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h)); return s, cairo.Context(s)

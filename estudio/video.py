"""Monta e renderiza um vídeo a partir de videos/<slug>/video.json.

Formato (resumo; ver README):
{ "elenco": {"joao": {"voz": null}, "ana": {}},
  "cenas": [ { "id": "gancho", "ambiente": "quarto",
               "plano": "frontal" | "sentado_pc" | [{"tipo": "sentado_pc", "ate": 1.0}, {"tipo": "frontal"}],
               "em_cena": {"joao": "centro"}  (ou {"joao": {"x": "esquerda", "expressao": "feliz", "segurando": "celular"}}),
               "fala": {"quem": "joao", "texto": "..."},
               "acoes": [{"quem": "joao", "tipo": "acenar", "na_palavra": "sabia"}],
               "efeitos": [{"tipo": "flash", "em": 1.0}], "cards": [{"tipo": "titulo", "linhas": ["..."]}],
               "camera": [{"zoom": 1.2, "foco": "monitor", "na_palavra": "esse", "dur": .6}],
               "enfase": ["inteirinho"], "tela": "video" } ] }
"""
import os, math, subprocess, json
import numpy as np
from .base import (W, H, FPS, nova_tela, ellipse, lerp, eout, eio, clamp01, hexc, raiz_projeto, ler_json, find_ffmpeg, CORAL)
from .personagem import Personagem, escala_pose, ARMS
from .ambiente import Ambiente
from .props import TELAS
from . import acoes as A, efeitos as E, cards as K, fala as F, voz as VZ, som as SOM, capa as CP

SENTADO = (230, 1480, 1.05)       # posição/escala do plano sentado_pc
MON_SENTADO = (230 + 346 * 1.05, 1480 - 674 * 1.05, 318 * 1.05, 248 * 1.05)
PLANOS = {'aberto': (1.0, .5), 'medio': (1.4, .55), 'close': (1.75, .45), 'detalhe': (1.8, .45)}   # zoom, altura na tela

def achar_video(ref):
    if os.path.isfile(ref): return ref
    for p in (os.path.join(ref, 'video.json'), os.path.join(raiz_projeto(), 'videos', ref, 'video.json')):
        if os.path.exists(p): return p
    raise FileNotFoundError(f"não achei o vídeo '{ref}'")

class Video:
    def __init__(self, ref):
        self.path = achar_video(ref); self.pasta = os.path.dirname(os.path.abspath(self.path))
        self.slug = os.path.basename(self.pasta); self.spec = ler_json(self.path)
        el = self.spec['elenco']; el = {k: {} for k in el} if isinstance(el, list) else el
        self.elenco = {k: Personagem.carregar(k) for k in el}
        self.vozes = {k: (v or {}).get('voz') or self.elenco[k].voz or VZ.VOZ_PADRAO for k, v in el.items()}
        self._amb = {}; self.cenas = []; self.audio = None; self.env = None

    def amb(self, nome, ajustes=None):
        """ambiente da cena. `ajustes` ({id ou tipo do prop: {campos}}) muda props só naquela cena:
        ex. {"leito": {"desce_de": null, "levanta_em": 0}} ({campo: null} apaga o campo; {prop: false} tira o prop)"""
        if nome not in self._amb: self._amb[nome] = Ambiente.carregar(nome)
        if not ajustes: return self._amb[nome]
        chave = (nome, json.dumps(ajustes, sort_keys=True))
        if chave not in self._amb:
            base = self._amb[nome]; spec = json.loads(json.dumps(base.spec)); props = []
            for pr in spec.get('props', []):
                aj = ajustes.get(pr.get('id'), ajustes.get(pr['tipo']))
                if aj is False: continue
                for k, x in (aj or {}).items():
                    if x is None: pr.pop(k, None)
                    else: pr[k] = x
                props.append(pr)
            spec['props'] = props; self._amb[chave] = Ambiente(spec, nome)
        return self._amb[chave]

    @staticmethod
    def _fala(sc, elenco):
        f = sc.get('fala')
        if not f: return None
        if isinstance(f, str): f = dict(quem=next(iter(elenco)), texto=f)
        return f

    def custo_voz(self):
        """caracteres (= créditos) que ainda vão ser gerados na ElevenLabs"""
        n = 0
        for sc in self.spec['cenas']:
            f = self._fala(sc, self.elenco)
            if f and not VZ.no_cache(f['texto'], self.vozes[f['quem']]): n += len(f['texto'])
        return n

    def montar(self, gerar=False):
        """linha do tempo. gerar=True chama a ElevenLabs pro que faltar (se tiver chave); senão usa cache ou estimativa"""
        tem_chave = bool(VZ.api_key(obrigatoria=False))
        t, pedacos, self.cenas, alguma_voz = 0.0, [], [], False
        n = len(self.spec['cenas'])
        for i, sc in enumerate(self.spec['cenas']):
            f = self._fala(sc, self.elenco); lead = sc.get('pausa_antes', .2); letras, audio = [], None
            if f:
                voz = self.vozes[f['quem']]
                if VZ.no_cache(f['texto'], voz) or (gerar and tem_chave):
                    mp3, letras = VZ.gerar_fala(f['texto'], voz); audio = VZ.decodificar(mp3); alguma_voz = True
                else:
                    letras = F.estimar_letras(f['texto'])
            dur_fala = letras[-1][2] if letras else 0
            dur = max(sc.get('duracao_min', 1.2), lead + dur_fala + sc.get('pausa_depois', .9 if i == n - 1 else .2))
            chars = [(ch, t + lead + a, t + lead + b) for ch, a, b in letras]
            words = [(w, a - t, b - t) for w, a, b in F.palavras_de(chars)]
            self.cenas.append(dict(spec=sc, id=sc.get('id', f'cena{i + 1}'), start=t, dur=dur, chars=chars,
                                   words=words, gwords=F.palavras_de(chars), quem=f['quem'] if f else None))
            if audio is not None: pedacos.append((t + lead, audio))
            t += dur
        self.total = t
        if alguma_voz:
            buf = np.zeros(int((t + 1) * VZ.SR), np.float32)
            for t0, a in pedacos:
                i0 = int(t0 * VZ.SR); buf[i0:i0 + len(a)] += a[:len(buf) - i0]
            self.audio = buf; self.env = VZ.Envelope(buf)
        else:
            self.audio = None; self.env = None
        return self

    def mixar(self):
        """áudio final estéreo: voz + trilha + efeitos sonoros (ver som.py)"""
        return SOM.mixar(self)

    def cena_em(self, gt):
        for i, sc in enumerate(self.cenas):
            if sc['start'] <= gt < sc['start'] + sc['dur']: return i
        return len(self.cenas) - 1

    def quadro(self, c, surf, gt):
        if gt < (self.spec.get('capa') or {}).get('no_inicio', 0): CP.desenhar(self, c, surf); return   # capa nos 1ºs quadros
        i = self.cena_em(gt); Vista(self, i, gt).desenhar(c, surf)

    def capa(self, saida=None):
        """saida/capa.png + capa.jpg (1080x1920) — pra subir como capa no Instagram/TikTok/Shorts"""
        from PIL import Image
        if not self.cenas: self.montar(gerar=False)
        s, c = nova_tela(); CP.desenhar(self, c, s)
        saida = saida or os.path.join(self.pasta, 'saida', 'capa.png'); os.makedirs(os.path.dirname(saida), exist_ok=True)
        s.write_to_png(saida)
        Image.open(saida).convert('RGB').save(saida[:-4] + '.jpg', quality=92)
        return saida

    # ---------------- saída ----------------
    def render(self, saida=None, gerar_voz=True):
        self.montar(gerar=gerar_voz)
        saida = saida or os.path.join(self.pasta, 'saida', f'{self.slug}.mp4'); os.makedirs(os.path.dirname(saida), exist_ok=True)
        audio = self.mixar()
        if not np.abs(audio).any(): audio = None
        ff = find_ffmpeg(); mudo = saida if audio is None else saida.replace('.mp4', '_mudo.mp4')
        p = subprocess.Popen([ff, '-nostdin', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
                              '-pix_fmt', 'yuv420p', mudo], stdin=subprocess.PIPE)
        s, c = nova_tela(); nf = round(self.total * FPS)
        for f in range(nf):
            c.save(); self.quadro(c, s, f / FPS); c.restore(); s.flush(); p.stdin.write(bytes(s.get_data()))
            if f % (FPS * 5) == 0: print(f"  {f / FPS:5.1f}s / {self.total:.1f}s", flush=True)
        p.stdin.close(); p.wait()
        if audio is not None:
            wav = saida.replace('.mp4', '_som.wav'); m4a = saida.replace('.mp4', '_som.m4a')
            SOM.salvar_wav(audio[:int(self.total * VZ.SR)], wav)
            subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', wav, '-c:a', 'aac', '-b:a', '192k', m4a], check=True, stdin=subprocess.DEVNULL)
            subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', mudo, '-i', m4a, '-map', '0:v', '-map', '1:a', '-c', 'copy', saida],
                           check=True, stdin=subprocess.DEVNULL)
            for x in (wav, m4a, mudo): os.remove(x)
        capa = self.capa(os.path.join(os.path.dirname(saida), 'capa.png'))      # capa embutida no MP4 (miniatura)
        tmp = saida.replace('.mp4', '_capa.mp4')                                 # JPG: PNG não vira attached_pic no MP4
        r = subprocess.run([ff, '-nostdin', '-y', '-v', 'error', '-i', saida, '-i', capa[:-4] + '.jpg', '-map', '0', '-map', '1',
                            '-c', 'copy', '-disposition:v:1', 'attached_pic', tmp], stdin=subprocess.DEVNULL)
        if r.returncode == 0: os.replace(tmp, saida)
        elif os.path.exists(tmp): os.remove(tmp)
        return saida

    def quadros(self, saida=None, tempos=None, por_cena=1):
        """grade de quadros de teste (padrão: o meio de cada cena) — não gasta crédito"""
        from PIL import Image
        self.montar(gerar=False)
        if tempos is None:
            tempos = [sc['start'] + sc['dur'] * (k + 1) / (por_cena + 1) for sc in self.cenas for k in range(por_cena)]
        ims = []
        for t in tempos:
            s, c = nova_tela(); self.quadro(c, s, t)
            ims.append(Image.frombuffer('RGBA', (W, H), bytes(s.get_data()), 'raw', 'BGRA', 0, 1).convert('RGB').resize((360, 640)))
        cols = min(6, len(ims)); rows = math.ceil(len(ims) / cols)
        g = Image.new('RGB', (cols * 360, rows * 640), 'white')
        for k, im in enumerate(ims): g.paste(im, ((k % cols) * 360, (k // cols) * 640))
        saida = saida or os.path.join(self.pasta, 'teste', 'quadros.png'); os.makedirs(os.path.dirname(saida), exist_ok=True)
        g.save(saida); return saida, tempos

class Vista:
    """um quadro de uma cena: calcula estados e desenha"""
    def __init__(self, v, i, gt, cena=None):
        self.v, self.i, self.gt = v, i, gt
        self.sc = cena or v.cenas[i]; self.spec = self.sc['spec']; self.lt = gt - self.sc['start']
        self.amb = v.amb(self.spec['ambiente'], self.spec.get('ajustes_ambiente'))
        ec = self.spec['em_cena'] if 'em_cena' in self.spec else {self.sc['quem'] or next(iter(v.elenco)): 'centro'}   # {} = cena sem ninguém (ilustração)
        if isinstance(ec, list): ec = {k: pos for k, pos in zip(ec, ('esquerda', 'direita', 'centro'))}
        self.em_cena = {k: (x if isinstance(x, dict) else {'x': x}) for k, x in ec.items()}
        n = len(self.em_cena)
        self.s = self.spec.get('escala', 1.3 if n == 1 else 1.05 if n == 2 else .9)
        self.pe_y = self.spec.get('pe_y', self.amb.pe_y)
        self.ctx = A.Ctx(self.sc, self.lt, self.amb, v.elenco, self.s, self.pe_y)
        self.lvl, self.boca = F.boca_em(self.sc['chars'], gt, v.env)
        self._estados(); self._camera()

    # ---- ajudantes usados pelos cards ----
    def t_de(self, ref, padrao=None): return A.t_de(self.sc, ref, padrao)
    def elenco_lista(self): return [self.v.elenco[k] for k in self.em_cena]
    def pisca(self, k): return ((self.gt + k * 1.3) % 3.7) < .1
    def boca_de(self, quem): return self.boca if quem == self.sc['quem'] else None

    def plano(self):
        pl = self.spec.get('plano', 'frontal')
        if isinstance(pl, str): return pl
        for p in pl:
            if self.lt < self.t_de(p.get('ate'), 1e9): return p['tipo']
        return pl[-1]['tipo']

    def monitor_rect(self):
        r = MON_SENTADO if self.plano() == 'sentado_pc' else self.amb.tela_monitor()
        if not r: return None
        z, (fx, fy) = self.z, self.foco
        return (fx + (r[0] - fx) * z, fy + (r[1] - fy) * z, r[2] * z, r[3] * z)

    def mao_de(self, quem):
        st = self.ctx.st[quem]; p = self.v.elenco[quem]; p.usar()
        el, ha, ang, kind = escala_pose(st['arm_r'] if st.get('segura') or True else st['arm_r'])
        return (st['x'] + ha[0] * self.s, self.pe_y - st['jump'] + ha[1] * self.s - 40 * self.s)

    def mini_cena(self, c, pose='joinha'):
        self.amb.desenhar(c, self.gt, self.est)
        quem = self.sc['quem'] or next(iter(self.em_cena))
        self.v.elenco[quem].de_pe(c, self.amb.x_de('centro'), self.amb.pe_y, 1.3, expr=self.v.elenco[quem].expr_padrao, b=self.boca,
                                  arm_r=pose, blink=self.pisca(0), bob=-7 * self.lvl, rot=.014 * math.sin(self.gt * 1.4))

    # ---- estados ----
    def _estados(self):
        ctx, lt = self.ctx, self.lt
        for q, cfg in self.em_cena.items():
            ctx.st[q] = A.estado_inicial(self.amb.x_de(cfg.get('x', 'centro')), cfg.get('expressao', self.v.elenco[q].expr_padrao), cfg.get('segurando'))
        acs = []
        for it in self.spec.get('acoes', []):
            if it['quem'] not in ctx.st: raise KeyError(f"'{it['quem']}' faz uma ação mas não está em 'em_cena' na cena {self.sc['id']}")
            t0 = A.inicio(self.sc, it); acs.append((t0, it))
        acs.sort(key=lambda a: a[0])
        # 1) quem fala, quem escuta
        quem = self.sc['quem']
        for q, st in ctx.st.items():
            if quem and q != quem and quem in ctx.st: st['look'] = .7 if ctx.st[quem]['x'] > st['x'] else -.7
        # 2) andar (muda x antes das outras ações)
        xc = {q: st['x'] for q, st in ctx.st.items()}
        for t0, it in acs:
            if it['tipo'] != 'andar_ate': continue
            q = it['quem']; xi, walk, xt = A.x_andar(ctx, q, it, t0, xc[q])
            if lt >= t0:
                ctx.st[q]['x'] = xi
                if walk is not None: ctx.st[q]['walk'] = walk; ctx.st[q]['dir_andar'] = 1 if xt > xc[q] else -1
            xc[q] = xt
        # 3) as outras ações, em ordem
        for t0, it in acs:
            if it['tipo'] == 'andar_ate': continue
            if it['tipo'] not in A.ACOES: raise KeyError(f"ação desconhecida '{it['tipo']}'. Existem: {A.TODAS}")
            A.ACOES[it['tipo']](ctx, it['quem'], it, t0, A.fim(self.sc, it, t0))
        # 4) estado do ambiente (tela, objetos pegos, pôster que virou card, flash)
        tela = self.spec.get('tela'); est = dict(tela={}, pegos=set(), ocultar=set(), flash_tela=0.0, lt=lt)
        if isinstance(tela, str): est['tela'] = {p.get('id', 'pc'): tela for p in self.amb.props if p['tipo'] == 'mesa_pc'}
        elif isinstance(tela, dict): est['tela'] = tela
        est['tela_personagem'] = self.v.elenco[self.spec.get('tela_personagem', quem or next(iter(self.em_cena), None) or next(iter(self.v.elenco)))]
        for q, st in ctx.st.items():
            if self.em_cena[q].get('segurando'): est['pegos'].add(self.em_cena[q]['segurando'])
        for ev in ctx.eventos:
            if ev['tipo'] == 'pegou' and lt >= ev['t']: est['pegos'].add(ev['objeto'])
            if ev['tipo'] == 'flash_tela': est['flash_tela'] = max(est['flash_tela'], clamp01(1 - abs(lt - ev['t'] - .05) / .15))
        for it in self.spec.get('cards', []):
            if it['tipo'] == 'lista' and it.get('de_ancora') and lt >= A.inicio(self.sc, it): est['ocultar'].add(it['de_ancora'])
        self.est = est

    def enquadrar(self, ct):
        """corte: plano 'aberto' | 'medio' | 'close' | 'detalhe' num personagem ou âncora -> (zoom, foco)"""
        pl = ct.get('plano', 'medio'); z = ct.get('zoom', PLANOS[pl][0]); tela_y = PLANOS[pl][1] * H
        if pl == 'aberto' and 'foco' not in ct: return z, (W / 2, H / 2)
        alvo = ct.get('foco', self.sc['quem'] or next(iter(self.em_cena), None))
        if alvo is None or (isinstance(alvo, str) and alvo not in self.ctx.st and alvo not in self.amb.ancoras):
            alvo = [W / 2, H / 2]     # quem fala está fora de cena (narrador, voz em off)
        if isinstance(alvo, str) and alvo in self.ctx.st:
            p = self.v.elenco[alvo]
            if self.plano() == 'sentado_pc':
                hx, hy = SENTADO[0] - 38 * SENTADO[2], SENTADO[1] - 580 * SENTADO[2]
                cx, cy = (hx + 60, hy + 40) if pl == 'close' else (hx + 230, hy + 260)
            else:
                st = self.ctx.st[alvo]; hy = self.pe_y + p.head_y() * self.s
                cx = st['x']; cy = hy if pl == 'close' else hy + (self.pe_y - hy) * .38
        else:
            cx, cy = self.ctx.ponto(alvo)
        if z <= 1.001: return 1.0, (W / 2, H / 2)
        tx = min(0, max(W - z * W, W / 2 - z * cx)); ty = min(0, max(H - z * H, tela_y - z * cy))   # não mostra fora do cenário
        return z, (tx / (1 - z), ty / (1 - z))

    def _camera(self):
        z, foco = 1.0, (W / 2, H / 2)
        movs = [(A.inicio(self.sc, mv), 0, mv) for mv in self.spec.get('camera', [])]
        movs += [(A.inicio(self.sc, ct), 1, ct) for ct in self.spec.get('cortes', [])]
        for t0, corte, mv in sorted(movs, key=lambda m: (m[0], m[1])):
            if self.lt < t0: continue
            if corte:
                z2, f2 = self.enquadrar(mv)
                if mv.get('trans') == 'rapido':          # zoom rápido até o novo plano em vez de corte seco
                    k = eio((self.lt - t0) / .18); z, foco = lerp(z, z2, k), (lerp(foco[0], f2[0], k), lerp(foco[1], f2[1], k))
                else: z, foco = z2, f2
                continue
            k = eout((self.lt - t0) / mv.get('dur', .5))
            alvo = mv.get('foco')
            if alvo is not None:
                if isinstance(alvo, str) and alvo in self.ctx.st:
                    p = self.v.elenco[alvo]; f2 = (self.ctx.st[alvo]['x'], self.pe_y + p.head_y() * self.s * .6)
                else: f2 = self.ctx.ponto(alvo)
                foco = (lerp(foco[0], f2[0], k), lerp(foco[1], f2[1], k))
            z = lerp(z, mv.get('zoom', z), k)
        if not self.spec.get('camera_fixa'): z *= 1 + .025 * self.lt / max(1, self.sc['dur'])    # empurrão sutil
        for ef in self.spec.get('efeitos', []):
            if ef['tipo'] == 'zoom_punch': z *= E.zoom_punch(self.lt, A.inicio(self.sc, ef), ef.get('forca', .12))
            if ef['tipo'] == 'zoom_entrada':      # entra na câmera rápido (como corte com zoom)
                t0 = A.inicio(self.sc, ef); z *= 1 + 1.4 * eio((self.lt - t0) / .15) if t0 <= self.lt < t0 + .15 else 1
        for w in self.spec.get('enfase', []):
            self.ctx.evento('impacto', A.palavra(self.sc, w), forca=16)
        for ef in self.spec.get('efeitos', []):
            if ef['tipo'] == 'impacto': self.ctx.evento('impacto', A.inicio(self.sc, ef), forca=ef.get('forca', 16))
        self.tremida = E.tremida(self.lt, self.ctx.eventos); self.z, self.foco = z, foco

    # ---- desenho ----
    def desenhar(self, c, surf, legenda_=True, transicao_=True):
        lt, gt, ctx = self.lt, self.gt, self.ctx
        c.save()
        fx, fy = self.foco
        c.translate(fx + self.tremida[0], fy + self.tremida[1]); c.scale(self.z, self.z); c.translate(-fx, -fy)
        if self.plano() == 'sentado_pc':
            self.amb.desenhar(c, gt, self.est, sem=('mesa_pc',))
            q = next(iter(self.em_cena)); st = ctx.st[q]
            modo = next(iter(self.est['tela'].values()), None) or (self.amb.prop('mesa_pc') or {}).get('tela', 'chat')
            tela = lambda cc, x, y, w, h: TELAS[modo](cc, x, y, w, h, gt, self.est)
            self.v.elenco[q].sentado_pc(c, *SENTADO, expr=st['expr'] if st['expr'] != 'feliz' else 'concentrado',
                                        b=self.boca_de(q), blink=self.pisca(0), digita=gt, bob=-4 * self.lvl, tela=tela,
                                        moveis=self.amb.moveis())
        else:
            self.amb.desenhar(c, gt, self.est)
            for k, (q, st) in enumerate(ctx.st.items()):
                if not st['visivel']: continue
                p = self.v.elenco[q]; fala = q == self.sc['quem']
                corpo, rcab, cabelo = A.reacao(st, lt)
                if st['walk'] is not None: corpo += .035 * st.get('dir_andar', 0); cabelo -= 6 * st.get('dir_andar', 0)
                sk = 1 / (1 + st['jump'] / 300)
                ellipse(c, st['x'], self.pe_y, 190 * self.s / 1.3 * sk, 24 * sk); c.set_source_rgba(0, 0, 0, .16); c.fill()
                p.de_pe(c, st['x'], self.pe_y - st['jump'], self.s, expr=st['expr'], b=self.boca if fala else None,
                        arm_r=st['arm_r'], arm_l=st['arm_l'], blink=self.pisca(k), look=st['look'],
                        bob=-(7 if fala else 2.5) * self.lvl, wave=st['wave'], walk=st['walk'], squash=st['squash'],
                        rot=.014 * math.sin(gt * 1.4 + k * 1.7) + corpo, rot_cabeca=rcab, cabelo=cabelo)
        for ev in ctx.eventos:
            if ev['tipo'] == 'brilho': E.brilho(c, lt, ev['t'], ev['x'], ev['y'])
        c.restore()
        # efeitos por cima
        for ev in ctx.eventos:
            if ev['tipo'] == 'estrelas': E.estrelas(c, lt, ev['t'], [(ev['x'] - 80, ev['y'] - 60), (ev['x'] + 90, ev['y'] - 40), (ev['x'], ev['y'] - 120)], gt)
        for ef in self.spec.get('efeitos', []):
            t0 = A.inicio(self.sc, ef); tp = ef['tipo']
            if tp == 'flash': E.flash(c, lt, t0, ef.get('dur', .24))
            elif tp == 'glitch': E.glitch(c, surf, lt, t0, ef.get('dur', .35))
            elif tp == 'estrelas': E.estrelas(c, lt, t0, ef.get('pontos'), gt)
            elif tp == 'confete': E.confete(c, lt, t0, ef.get('x', W / 2), ef.get('y', 900))
            elif tp == 'onda_audio': E.onda_audio(c, lt, t0, self.lvl, gt, ef.get('x', 880), ef.get('y', 700), A.fim(self.sc, ef, t0))
            elif tp == 'luz':
                lx, ly = self.ctx.ponto(ef['alvo']) if 'alvo' in ef else (ef.get('x', W / 2), ef.get('y', 900))
                E.luz(c, lt, t0, lx, ly, ef.get('dur', 1.6), gt, hexc(ef['cor']) if 'cor' in ef else (1, .95, .75), ef.get('raio', 260))
            elif tp == 'escurecer': E.dim(c, ef.get('alfa', .6) * clamp01((lt - t0) / .3))
        for it in self.spec.get('cards', []):
            t0 = A.inicio(self.sc, it); t1 = A.fim(self.sc, it, t0)
            if t1 is not None and lt > t1: continue
            c.save(); K.CARDS[it['tipo']](c, it, lt, t0, t1, self); c.restore()
        if legenda_ and self.v.spec.get('legendas', True) and self.spec.get('legendas', True):
            F.legendas(c, self.sc['gwords'], gt, y=self.spec.get('legenda_y', self.v.spec.get('legenda_y', 1660)))
        if transicao_: E.transicao(c, lt, self.sc['dur'], self.i == 0, self.i == len(self.v.cenas) - 1,
                    hexc(self.v.spec.get('cor_transicao', '#ff8a65')))

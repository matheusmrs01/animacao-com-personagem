"""Ambiente lido de ambientes/<nome>/ambiente.json: fundo + props do catálogo + âncoras + posições.
Se existir ambientes/<nome>/props.py, ele é carregado antes (pra registrar objetos novos com @prop)."""
import os, importlib.util
from .base import hexc, achar, ler_json, W, H
from .props import PROPS, tela_rect, TELAS

class Ambiente:
    def __init__(self, spec, id_=None):
        self.spec = spec; self.id = id_ or spec.get('id', 'ambiente')
        self.cores = spec.get('cores', {})
        self.chao_y = spec.get('chao_y', 1330)
        self.pe_y = spec.get('pe_y', self.chao_y + 170)
        self.props = spec.get('props', [])
        self.posicoes = dict(esquerda=250, centro=420, direita=780)
        self.posicoes.update(spec.get('posicoes', {}))
        self.ancoras = {}
        for pr in self.props:
            if pr['tipo'] not in PROPS: raise ValueError(f"prop desconhecido: {pr['tipo']}")
            self.ancoras.update(PROPS[pr['tipo']][1](pr))
        self.ancoras.update({k: tuple(v) for k, v in spec.get('ancoras', {}).items()})

    @classmethod
    def carregar(cls, nome):
        arq = achar('ambientes', nome, 'ambiente.json')
        extra = os.path.join(os.path.dirname(arq), 'props.py')     # objetos novos desse ambiente
        if os.path.exists(extra):
            spec = importlib.util.spec_from_file_location(f'props_{nome}', extra)
            mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return cls(ler_json(arq), nome)

    def cor(self, k, padrao): return hexc(self.cores.get(k, padrao))

    def tem(self, tipo): return any(p['tipo'] == tipo for p in self.props)

    def prop(self, tipo): return next((p for p in self.props if p['tipo'] == tipo), None)

    def ancora(self, nome):
        if nome not in self.ancoras: raise KeyError(f"o ambiente '{self.id}' não tem a âncora '{nome}'. Tem: {sorted(self.ancoras)}")
        return self.ancoras[nome]

    def x_de(self, pos):
        if isinstance(pos, (int, float)): return float(pos)
        if pos in self.posicoes: return float(self.posicoes[pos])
        if pos in self.ancoras: return float(self.ancoras[pos][0])
        raise KeyError(f"posição desconhecida: {pos}")

    def moveis(self):
        pc = self.prop('mesa_pc') or {}
        return dict(cadeira=self.cores.get('cadeira', '#ff8a80'), mesa=pc.get('mesa', '#8f7aa8'), tela=pc.get('tela_cor', '#5566c8'))

    def tela_monitor(self):
        pc = self.prop('mesa_pc'); return tela_rect(pc) if pc else None

    def desenhar(self, c, t, est=None, sem=()):
        """fundo + props (todos atrás dos personagens). sem = tipos de prop pra não desenhar"""
        est = est or {}
        c.set_source_rgb(*self.cor('parede', '#3b3570')); c.paint()
        if 'parede_topo' in self.cores:
            c.rectangle(0, 0, W, self.spec.get('topo_y', 300)); c.set_source_rgb(*self.cor('parede_topo', '#342f66')); c.fill()
        cy = self.chao_y
        c.rectangle(0, cy, W, H - cy); c.set_source_rgb(*self.cor('chao', '#574a85')); c.fill()
        if 'chao_linha' in self.cores:
            c.set_source_rgb(*self.cor('chao_linha', '#4d4178')); c.set_line_width(4)
            for dy in (90, 200, 330, 480): c.move_to(0, cy + dy); c.line_to(W, cy + dy); c.stroke()
        c.rectangle(0, cy - 12, W, 16); c.set_source_rgb(*self.cor('rodape', '#6a5d9c')); c.fill()
        for pr in self.props:
            if pr['tipo'] in sem: continue
            PROPS[pr['tipo']][0](c, t, pr, est)

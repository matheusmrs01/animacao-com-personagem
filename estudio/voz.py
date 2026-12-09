"""Voz por IA (ElevenLabs) com o tempo de cada letra.

- Uma chamada por fala, guardada em cache (cache/voz/<hash>.mp3 + .json): editar uma fala só paga aquela fala.
- Voz: a do elenco no video.json > a do personagem.json > padrão "Lendario Midias sociais".
- Chave: variável ELEVENLABS_API_KEY ou arquivo .env do projeto (nunca no código).
- Sem chave: o vídeo sai com tempos estimados e sem áudio.
"""
import os, sys, json, base64, hashlib, subprocess, urllib.request, urllib.error
import numpy as np
from .base import raiz_projeto, find_ffmpeg

API = "https://api.elevenlabs.io/v1"
MODELO = "eleven_multilingual_v2"
VOZ_PADRAO = "4za2kOXGgUd57HRSQ1fn"            # Lendario Midias sociais (pt-BR)
AJUSTES = dict(stability=0.45, similarity_boost=0.8, style=0.35, use_speaker_boost=True)
SR = 44100

def ler_env():
    for raiz in (raiz_projeto(), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))):
        p = os.path.join(raiz, '.env')
        if os.path.exists(p):
            out = {}
            for ln in open(p, encoding='utf-8-sig'):
                ln = ln.strip()
                if ln and not ln.startswith('#') and '=' in ln:
                    k, v = ln.split('=', 1); out[k.strip().removeprefix('export ').strip()] = v.strip().strip('"').strip("'")
            return out
    return {}

def api_key(obrigatoria=True):
    k = os.environ.get('ELEVENLABS_API_KEY') or ler_env().get('ELEVENLABS_API_KEY')
    if not k and os.name == 'nt':
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as h: k = winreg.QueryValueEx(h, 'ELEVENLABS_API_KEY')[0]
        except OSError: pass
    if not k and obrigatoria: sys.exit("Falta a chave: crie ELEVENLABS_API_KEY no ambiente ou no arquivo .env do projeto.")
    return k

def chamar(caminho, corpo=None):
    req = urllib.request.Request(API + caminho, method='POST' if corpo else 'GET',
                                 headers={'xi-api-key': api_key(), 'Content-Type': 'application/json'},
                                 data=json.dumps(corpo).encode() if corpo else None)
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs respondeu {e.code}: {e.read().decode(errors='replace')[:400]}")

def vozes():
    out = []
    for v in chamar("/voices")['voices']:
        lb = v.get('labels') or {}
        out.append((v['name'], v['voice_id'], v.get('category', ''),
                    ", ".join(x for x in (lb.get('accent'), lb.get('age'), lb.get('gender'), lb.get('language')) if x)))
    return out

def _pasta_cache():
    p = os.path.join(raiz_projeto(), 'cache', 'voz'); os.makedirs(p, exist_ok=True); return p

def ajustes_de(extra=None, modelo=None):
    """ajustes da voz: padrão do estúdio + o que o vídeo pedir (stability, similarity_boost, style, speed...).
    No eleven_v3 a stability só aceita 0 (criativa), 0.5 (natural) ou 1 (estável): arredonda pro mais perto."""
    aj = dict(AJUSTES, **(extra or {}))
    if (modelo or '').startswith('eleven_v3'): aj['stability'] = min((0.0, 0.5, 1.0), key=lambda v: abs(v - aj['stability']))
    return aj

def _contexto(modelo):
    """previous_text/next_text (entonação contínua entre falas) não existe no eleven_v3"""
    return not (modelo or MODELO).startswith('eleven_v3')

def chave_cache(texto, voz, modelo=None, ajustes=None, antes=None, depois=None):
    """sem ajustes, modelo ou contexto novos a chave é a mesma de antes (o cache antigo continua valendo)"""
    modelo = modelo or MODELO; aj = ajustes_de(ajustes, modelo)
    extra = '' if aj == AJUSTES else '|' + json.dumps(aj, sort_keys=True)
    if _contexto(modelo) and (antes or depois): extra += f"|ctx|{antes or ''}|{depois or ''}"
    return hashlib.sha1(f"{modelo}|{voz}|{texto}{extra}".encode('utf-8')).hexdigest()[:16]

def no_cache(texto, voz, ajustes=None, modelo=None, antes=None, depois=None):
    base = os.path.join(_pasta_cache(), chave_cache(texto, voz, modelo, ajustes, antes, depois)); return os.path.exists(base + '.json')

def gerar_fala(texto, voz, ajustes=None, modelo=None, antes=None, depois=None):
    """(caminho do mp3, [(letra, início, fim)]) — gera na ElevenLabs só se não estiver no cache.
    antes/depois: texto da fala anterior e da seguinte (a voz não "recomeça" a entonação a cada frase)."""
    modelo = modelo or MODELO
    base = os.path.join(_pasta_cache(), chave_cache(texto, voz, modelo, ajustes, antes, depois))
    if not os.path.exists(base + '.json'):
        corpo = dict(text=texto, model_id=modelo, voice_settings=ajustes_de(ajustes, modelo))
        if _contexto(modelo):
            if antes: corpo['previous_text'] = antes
            if depois: corpo['next_text'] = depois
        r = chamar(f"/text-to-speech/{voz}/with-timestamps?output_format=mp3_44100_128", corpo)
        if not r.get('alignment'): sys.exit(f"O modelo {modelo} não devolveu o tempo das letras (boca e legenda dependem disso).")
        open(base + '.mp3', 'wb').write(base64.b64decode(r['audio_base64']))
        json.dump(dict(texto=texto, voz=voz, modelo=modelo, ajustes=ajustes_de(ajustes, modelo), antes=antes, depois=depois,
                       alinhamento=r['alignment']), open(base + '.json', 'w', encoding='utf-8'), ensure_ascii=False)
    al = json.load(open(base + '.json', encoding='utf-8'))['alinhamento']
    letras = list(zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']))
    return base + '.mp3', letras

def decodificar(mp3):
    raw = subprocess.run([find_ffmpeg(), '-nostdin', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

class Envelope:
    """volume da voz ao longo do tempo (pra abrir a boca)"""
    def __init__(self, audio, fps=60):
        hop = SR // fps; n = max(1, len(audio) // hop); self.fps = fps
        rms = np.sqrt((audio[:n * hop].reshape(n, hop) ** 2).mean(1)) if len(audio) >= hop else np.zeros(1)
        ref = np.percentile(rms[rms > .01], 90) if (rms > .01).any() else 1
        env = np.clip(rms / ref, 0, 1); self.env = np.convolve(env, np.ones(3) / 3, mode='same'); self.n = len(self.env)
    def __call__(self, t): return float(self.env[min(self.n - 1, int(t * self.fps))]) if t >= 0 else 0.0

def salvar_wav(audio, caminho):
    import wave
    with wave.open(caminho, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())

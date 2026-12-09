#!/usr/bin/env python3
"""Motor de CENA do Homem-Aranhudo: história com câmera que ANDA dentro do cenário (2.5D), 1920x1080, 24 fps.

O que ele faz (e o motor_longo não fazia):
  - cenário em camadas com profundidade: fundo, meio, atores e primeiro plano andam em velocidades diferentes
    (parallax), então a câmera "entra" no cenário em vez de só dar zoom numa imagem;
  - PLANOS por fala (roteiro.txt -> @PLANO): G geral, A Aranhudo, K Kelly, AK os dois, Z zumbis, P ponto;
    modificadores: + aproxima devagar, - afasta (revela), ~ gira em volta (órbita), ! virada rápida (whip);
  - toda troca de plano é uma VIRADA de câmera em curva: a câmera faz um arco (parallax de órbita) e respira
    para trás no meio do caminho, sem corte seco; a virada rápida tem motion blur e "whoosh";
  - Aranhudo LIVE ACTION (recorte de foto com borda de papel): poses trocadas pelo humor da fala, rosto com
    piscada de 4 quadros e boca pelas letras (pose "frente"), cabeça de fantoche presa no pescoço;
  - Kelly e zumbis em desenho; cartão de DIA entre as cenas; onomatopeias nos eventos; tremor de impacto
    em mola (curva, nunca tranco seco); legenda palavra a palavra (do motor_longo);
  - modo RASCUNHO (animatic): metade da resolução e notas de storyboard na tela.

    python3 motor_cena.py <episodio> --previa 3,40,120          # PNGs
    python3 motor_cena.py <episodio> --rascunho                  # animatic 960x540 com notas
    python3 motor_cena.py <episodio>                              # final 1920x1080

O episódio precisa de: roteiro.json (converter.py), timeline.json (montar_timeline.py), trilha.wav,
cenarios.py (CENARIOS, APELIDO, TROCAS, SEM_KELLY) e mundos.py (ponte para o motor_longo).
"""
import argparse
import bisect
import json
import math
import os
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import cairo
import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
VIDEOS = AQUI.parent
BANCO = VIDEOS.parent


def _ep():
    for a in sys.argv[1:]:
        if not a.startswith("-"):
            return Path(a).resolve()
    if os.environ.get("EPISODIO"):
        return Path(os.environ["EPISODIO"]).resolve()
    raise SystemExit("uso: motor_cena.py <pasta_do_episodio> ...")


EP = _ep()
os.environ["EPISODIO"] = str(EP)
_argv = sys.argv
sys.argv = [_argv[0], str(EP)]
sys.path.insert(0, str(VIDEOS / "motor_longo"))
import motor as M  # noqa: E402  (falas, boca, piscada, legenda, texto, cartão final)
sys.argv = _argv
from motor import TAU, back_out, clamp, ease, hexrgb, lerp, rnd, ss  # noqa: E402

sys.path.insert(0, str(BANCO / "live_action" / "teste"))
import rosto as ROSTO  # noqa: E402
from alinhar_rosto import matte  # noqa: E402

sys.path.insert(0, str(BANCO / "live_action" / "boneco"))
import rig as RIG  # noqa: E402  (boneco de recorte: braços com juntas, gestos por fala)

import importlib.util  # noqa: E402


def _modulo(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


K3 = _modulo("kelly_ep03", VIDEOS / "ep03_mercado" / "mundos.py")       # a Kelly desenhada do ep. 3
K3.KELLY_HUMOR.update({"surprised": (0.95, 0.8, 0.1, 0.1), "gasps": (1.0, 0.9, -0.2, 0.0),
                       "sad": (0.65, 0.6, -0.4, 0.0), "laughs": (0.2, 0.3, 1.0, 0.4),
                       "crying": (0.75, 0.9, -0.6, 0.2), "screaming": (0.05, 0.9, -0.3, 0.0),
                       "nervous": (0.85, 0.7, -0.2, 0.1), "serious": (0.55, -0.3, 0.0, 0.0),
                       "whispers": (0.55, 0.2, 0.2, 0.3)})
for _k in ("panicking", "screaming"):
    M.EXPR.setdefault(_k, M.EXPR["panicking"])
CEN = _modulo("cenarios_ep", EP / "cenarios.py")

W, H, FPS = M.W, M.H, M.FPS
ROT, TL = M.ROT, M.TL
NIVEIS, FALAS = M.NIVEIS, M.FALAS
RITMO = ROT.get("ritmo", {})
DIR = {nv["id"]: nv for nv in ROT["niveis"]}

# ================================================================== cenário de cada fala
for f in FALAS:
    d = DIR[f["nivel"]]
    nome = CEN.APELIDO.get(d.get("cenario", ""), d.get("cenario"))
    for i0, novo in sorted(CEN.TROCAS.get(f["nivel"], {}).items()):
        if f["i"] < i0:
            break
        nome = novo
    f["cenario"] = nome
    f["plano"] = d.get("planos", {}).get(str(f["i"]))
    f["pose"] = d.get("poses", {}).get(str(f["i"]))
    f["nota"] = d.get("notas", {}).get(str(f["i"]))
    f["eventos"] = [e[3] for e in ROT.get("eventos", []) if e[0] == f["nivel"] and e[1] == f["i"]]
FALAS_NV = {nv["id"]: [f for f in FALAS if f["nivel"] == nv["id"]] for nv in NIVEIS}


def evento(nome):
    return M.EV.get(nome)


def nivel_em(s):
    for nv in NIVEIS:
        if s < (nv["zoom"][1] if nv["zoom"] else nv["t1"]):
            return nv
    return None


def cenario_em(s, nv):
    fs = FALAS_NV[nv["id"]]
    nome = fs[0]["cenario"]
    for f in fs:
        if f["t0"] - 0.6 <= s:
            nome = f["cenario"]
    return nome


# ================================================================== ARANHUDO live action
POSES = {"frente": "frente_falando", "apontando": "apontando", "assustado": "assustado", "charme": "charme",
         "correndo": "correndo", "sentado": "sentado"}
ALTURA = {"frente": 700, "apontando": 700, "assustado": 690, "charme": 700, "correndo": 520, "sentado": 560}
HUMOR_POSE = {"panicking": "assustado", "shocked": "assustado", "nervous": "assustado", "screaming": "assustado",
              "gasps": "assustado", "flirty": "charme", "proud": "charme", "excited": "apontando",
              "shouting": "apontando", "determined": "apontando", "offended": "apontando", "sad": "sentado",
              "crying": "sentado"}
RES = 1.0          # resolução dos recortes (0,5 no rascunho)
BORDA = 9


def com_borda(rgba, borda):
    a = rgba[..., 3]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * borda + 1,) * 2)
    ab = cv2.GaussianBlur(cv2.dilate((a > 0.5).astype(np.float32), k), (0, 0), 1.2)
    papel = np.array([0.97, 0.96, 0.93], np.float32)
    rgb = rgba[..., :3] * a[..., None] + papel * (1 - a[..., None])
    return np.dstack([rgb, ab])


_VIVOS = {}


def superficie(rgba):
    """RGBA float (RGB) -> cairo.ImageSurface ARGB32 pré-multiplicada (mantém o array vivo junto)."""
    h, w = rgba.shape[:2]
    a = rgba[..., 3:4]
    bgra = np.empty((h, w, 4), np.uint8)
    bgra[..., :3] = np.clip(rgba[..., 2::-1] * a * 255 + 0.5, 0, 255)
    bgra[..., 3] = np.clip(a[..., 0] * 255 + 0.5, 0, 255)
    sf = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, w, h, w * 4)
    _VIVOS[id(sf)] = bgra                                          # o array precisa viver junto com a superfície
    return sf


def sombra(rgba, raio):
    a = cv2.GaussianBlur(rgba[..., 3], (0, 0), raio)
    z = np.zeros(rgba.shape[:2] + (4,), np.float32)
    z[..., :3] = (0.05, 0.06, 0.12)
    z[..., 3] = a * 0.45
    return z


class Pose:
    """Um recorte de pose: superfície + sombra + âncora dos pés e escala para a altura no mundo."""

    def __init__(self, nome):
        img = cv2.imread(str(BANCO / "live_action" / "originais" / "poses" / f"{POSES[nome]}.png"))
        alfa = matte(img)
        ys, xs = np.nonzero(alfa > 128)
        self.y_pe, self.y_top = ys.max(), ys.min()
        self.cx = (xs.min() + xs.max()) / 2
        rgba = np.dstack([img[..., ::-1].astype(np.float32) / 255, alfa.astype(np.float32) / 255])
        self.img, self.alfa = img, alfa
        self.r = RES
        self.cabeca = None
        if nome == "frente":
            self._prepara_rosto(img, alfa, rgba)
            rgba = self._sem_cabeca(rgba)
        rgba = cv2.resize(rgba, None, fx=RES, fy=RES, interpolation=cv2.INTER_AREA)
        rgba = com_borda(np.pad(rgba, ((40, 40), (40, 40), (0, 0))), max(2, int(BORDA * RES)))
        self.sf = superficie(rgba)
        self.sm = superficie(sombra(rgba, 10 * RES))
        self.esc = ALTURA[nome] / (self.y_pe - self.y_top)      # unidades de mundo por pixel original

    # ---- rosto (só na pose de frente): a cabeça desenhada da ficha vira fantoche preso no pescoço
    def _prepara_rosto(self, img, alfa, rgba):
        red = (img[..., 2] > 120) & (img[..., 1] < 90) & (img[..., 0] < 90) & (alfa > 128)
        red[:, :300] = False
        red[:, 720:] = False
        ys, xs = np.nonzero(red[:420])
        self.ph_x0, self.ph_x1, self.ph_y0 = xs.min(), xs.max(), ys.min()
        self.corte = 392
        ra = ROSTO.BASE[..., 3]
        rys, rxs = np.nonzero(ra > 0.5)
        self.rh_cx, self.rh_y0 = (rxs.max() + rxs.min()) / 2, rys.min()
        self.esc_cab = (self.ph_x1 - self.ph_x0) * 1.07 / (rxs.max() - rxs.min())
        cxh = (self.ph_x0 + self.ph_x1) / 2
        self.pino = (cxh, self.corte + 10)                         # pescoço, em pixels da pose
        self.cab_xy = (cxh - self.rh_cx * self.esc_cab, self.ph_y0 - 6 - self.rh_y0 * self.esc_cab)

    def _sem_cabeca(self, rgba):
        rgba = rgba.copy()
        a = rgba[..., 3]
        a[:self.corte] = 0
        a[self.corte:self.corte + 30] *= np.linspace(0, 1, 30)[:, None]
        return rgba


@lru_cache(maxsize=160)
def cabeca_sf(olhos, k_olho, boca, boca2, k_boca, esc_cab):
    img = ROSTO.compor("abertos", boca, boca2, k_boca)
    if k_olho > 0:
        img = img * (1 - k_olho) + ROSTO.compor(olhos, boca, boca2, k_boca) * k_olho
    e = esc_cab * RES
    img = cv2.resize(img[..., [2, 1, 0, 3]], None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    return superficie(com_borda(np.pad(img, ((30, 30), (30, 30), (0, 0))), max(2, int(BORDA * RES))))


_POSES = {}


def pose_obj(nome):
    if nome not in _POSES:
        _POSES[nome] = Pose(nome)
    return _POSES[nome]


# ---- fala do Aranhudo: letras com tempo (boca) e humor por fala
def _letras():
    out = []
    for f in FALAS:
        if f["quem"] != "A":
            continue
        js = json.loads((EP / "audio" / "vozes" / f"{f['id']}.json").read_text(encoding="utf-8"))["alinhamento"]
        dentro = False
        sussurro = f["humor"] == "whispers"
        for c, a, b in zip(js["characters"], js["character_start_times_seconds"], js["character_end_times_seconds"]):
            if c == "[":
                dentro = True
            elif c == "]":
                dentro = False
            elif not dentro and c.strip():
                out.append((f["arquivo_t0"] + a, f["arquivo_t0"] + b, c.lower(), sussurro))
    out.sort()
    return out


LETRAS = _letras()
L_T0 = [x[0] for x in LETRAS]
VOGAL = {**{c: "aberta" for c in "aáàãâ"}, **{c: "o" for c in "oóôõuú"}, **{c: "entre" for c in "eéêií"}}
SORRI = {"proud", "flirty", "laughs", "excited", "hopeful"}
FALAS_A = [f for f in FALAS if f["quem"] == "A"]


def boca_letra(s):
    i = bisect.bisect_right(L_T0, s + 0.02) - 1
    if i >= 0:
        a, b, c, sus = LETRAS[i]
        if s < b + 0.03:
            if c in "mbp":
                return "fechada"
            v = VOGAL.get(c)
            if v is None:
                return "entre"
            return "entre" if (sus and v == "aberta") else v
    for f in FALAS_A:                                     # depois de uma fala alegre, fica sorrindo um pouco
        if f["t1"] <= s < f["t1"] + 0.9 and f["humor"] in SORRI:
            return "sorriso"
    return "fechada"


def boca_quadro(s):
    b, b0 = boca_letra(s), boca_letra(s - 1 / FPS)
    return (b0, b, 0.5) if b != b0 else (b, None, 0.0)


def olhos_quadro(s):
    for f in FALAS_A:
        if f["humor"] == "flirty" and f["t0"] + 0.2 <= s < f["t0"] + 0.75:
            return "esq", (0.5 if s < f["t0"] + 0.28 or s > f["t0"] + 0.67 else 1.0)
        if f["humor"] in ("laughs", "proud") and f["t0"] <= s < min(f["t1"], f["t0"] + 0.8):
            return "fechados", 1.0
    k = M.piscar(s, 1, M.TROCAS.get("A", ()))
    return ("fechados", k) if k > 0 else ("abertos", 0.0)


def pose_em(s, nv):
    """Pose do Aranhudo: a última pose pedida (ou sugerida pelo humor da fala dele) até agora, com a troca
    chegando 2 quadros antes da fala (LEAD)."""
    atual, t_troca, ant = "frente", -9.0, "frente"
    for f in FALAS_NV[nv["id"]]:
        t = f["t0"] - M.LEAD - M.TROCA
        if t > s:
            break
        nova = f["pose"] or (HUMOR_POSE.get(f["humor"], "frente") if f["quem"] == "A" else None)
        if nova and nova != atual:
            ant, atual, t_troca = atual, nova, t
    return atual, ant, t_troca


def desenha_pose(ctx, s, p, x, y, alfa, nome, sq):
    """Desenha a pose `p` com os pés em (x, y)."""
    e = p.esc / p.r
    fala = M.boca_em(s, "A")
    resp = 1 + 0.006 * math.sin(TAU * s / 3.6)
    estica = resp * (1 + (0.012 if nome == "frente" else 0.022) * fala) * sq
    ox, oy = (p.cx * p.r + 40), (p.y_pe * p.r + 40)
    corre = nome == "correndo"
    ctx.save()
    ctx.translate(x + (40 * math.sin(TAU * s * 1.6) if corre else 0), y - (abs(math.sin(TAU * s * 3.2)) * 18 if corre else 0))
    ctx.rotate(0.012 * math.sin(TAU * s / 4.1) + (0.03 * fala if nome != "frente" else 0))
    ctx.scale(e * (2 - estica) ** 0.5, e * estica)
    ctx.translate(-ox, -oy)
    ctx.set_source_surface(p.sm, 14 / e, 10 / e)                  # sombra de papel
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alfa)
    ctx.set_source_surface(p.sf, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alfa)
    if p.cabeca is None and nome == "frente":
        olhos, k_olho = olhos_quadro(s)
        b, b2, kb = boca_quadro(s)
        cab = cabeca_sf(olhos, k_olho, b, b2, kb, p.esc_cab)
        hum, _ = M.humor_em(s)
        ang = math.radians(hum[4]) * 0.6 + 0.035 * math.sin(TAU * s / 3.1)
        px, py = p.pino[0] * p.r + 40, p.pino[1] * p.r + 40
        ctx.translate(px, py)
        ctx.rotate(ang)
        ctx.translate(-px, -py)
        cx, cy = p.cab_xy[0] * p.r + 40 - 30, p.cab_xy[1] * p.r + 40 - 30
        ctx.set_source_surface(cab, cx, cy)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(alfa)
    ctx.restore()


ALTURA_BONECO = 720
_BONECO = {}


def _boneco():
    """Rig + chaves de gesto de todas as falas do Aranhudo (montado na primeira vez)."""
    if not _BONECO:
        falas, batidas = [], []
        for f in FALAS_A:
            js = json.loads((EP / "audio" / "vozes" / f"{f['id']}.json").read_text(encoding="utf-8"))["alinhamento"]
            pal, cur, t0, dentro = [], "", 0.0, False
            for c, a in zip(js["characters"], js["character_start_times_seconds"]):
                if c == "[":
                    dentro = True
                elif c == "]":
                    dentro = False
                elif not dentro and c.isalpha():
                    if not cur:
                        t0 = f["arquivo_t0"] + a
                    cur += c.lower()
                elif cur:
                    pal.append((t0, cur))
                    cur = ""
            if cur:
                pal.append((t0, cur))
            batidas += [t for t, w in pal if len(w) >= 4]
            falas.append({"id": f["id"], "t0": f["t0"], "t1": f["t1"], "humor": f["humor"], "pose": f["pose"],
                          "palavras": pal})
        chaves = RIG.planeja_gestos(falas, T_IMPACTOS)
        _BONECO.update(rig=RIG.Rig(), chaves=chaves, t=[c[0] for c in chaves], batidas=sorted(batidas))
    return _BONECO


def aranhudo(ctx, s, x, y):
    """Aranhudo de recorte: gestos pela fala (mola + balanço), boca pelas letras, piscada; corre e senta."""
    B = _boneco()
    atual, _, _ = pose_em(s, ESTADO.nv)
    corre = atual == "correndo"
    g = RIG.gesto(s, B["chaves"], B["t"], B["batidas"], correndo=corre)
    olhos, k_olho = olhos_quadro(s)
    b, b2, kb = boca_quadro(s)
    cab = B["rig"].cabeca(olhos, k_olho, b, b2, kb)
    dx = 40 * math.sin(TAU * s * 1.6) if corre else 0.0
    B["rig"].desenha(ctx, x + dx, y, altura_a(ESTADO.cen), g, cab, s, agacha=1.0 if atual == "sentado" else 0.0)


def altura_a(cen):
    """Altura do boneco no cenário (foto de longe = boneco menor, para bater com a perspectiva)."""
    return CEN.CENARIOS.get(cen, {}).get("hA", ALTURA_BONECO)


def topo_aranhudo(s, nv, x, y):
    return y - altura_a(ESTADO.cen)


# ================================================================== estado que os cenários consultam
class Estado:
    nv = None

    @staticmethod
    def evento(nome):
        return evento(nome)

    @staticmethod
    def aranhudo(ctx, s, x, y):
        aranhudo(ctx, s, x, y)

    @staticmethod
    def kelly(ctx, s, x, y, esc):
        nv = ESTADO.nv
        if nv["id"] in CEN.SEM_KELLY or ESTADO.cen == "rua":
            return
        ax = CEN.CENARIOS[ESTADO.cen]["A"][0]
        lado = 1.0 if ax > x else -1.0
        K3.kelly(ctx, s, x, y, esc, olhar=(lado * (0.55 + 0.15 * math.sin(TAU * s / 5.1)), 0.1))

    @staticmethod
    def luz(s):
        nv = ESTADO.nv
        if nv["id"] == "dia21" and evento("dia21.luz") is not None:
            t = s - evento("dia21.luz")
            return 1.0 if t < 0 else 0.55 + 0.45 * (math.sin(TAU * t * 3.1) * math.sin(TAU * t * 0.9) > -0.2)
        if nv["id"] == "dia25":
            t = evento("dia25.apagou")
            return 1.0 if t is None or s < t else 1 - 0.75 * ss(t, t + 0.6, s)
        if nv["id"] in ("dia29",):
            return 0.35
        return 1.0

    @staticmethod
    def trancado(s):
        t = evento("dia1.tranca")
        return ESTADO.nv["id"] != "dia1" or (t is not None and s >= t)

    @staticmethod
    def tem_zumbis_porta(s):
        nv = ESTADO.nv["id"]
        if nv == "dia1":
            t = evento("dia1.tranca")
            return t is not None and s >= t + 1.0
        return nv in ("dia2", "dia10", "dia15", "abertura")

    @staticmethod
    def zumbis_dentro(s):
        nv = ESTADO.nv["id"]
        if nv == "dia1":
            a, b = evento("dia1.cliente"), evento("dia1.tranca")
            if a is not None and a - 0.3 <= s < (b or 1e9) + 0.6:
                u = ss(a, a + 6, s)
                (x0, y0, e0), (x1, y1, e1) = CEN.CAMINHO_Z["dia1"]
                return [(lerp(x0, x1, u), lerp(y0, y1, u), lerp(e0, e1, u))]
        if nv == "dia15":
            a, b = evento("dia15.grade"), evento("dia15.etiqueta")
            if a is not None and a + 1.5 <= s < (b or 1e9) + 5:
                u = ss(a + 1.5, a + 3.5, s)
                (x0, y0, e0), (x1, y1, e1) = CEN.CAMINHO_Z["dia15"]
                return [(lerp(x0, x1, u), lerp(y0, y1, u), lerp(e0, e1, u))]
        return []


ESTADO = Estado()
CEN.E = ESTADO
CEN.L = K3

# ================================================================== CÂMERA
CENA_DE = {}


def _alvo(f, cod, cen, nv, s):
    """(x, y, zoom) do plano `cod` na cena `cen` (sem modificadores)."""
    C = CEN.CENARIOS[cen]
    gx, gy, gz = C["geral"]
    ax, ay = C["A"]
    hA = altura_a(cen)
    r = hA / 700
    top = ay - hA
    A = (ax, top + 230 * r, 2.2 / r)
    K = None
    if C.get("K") and nv["id"] not in CEN.SEM_KELLY and cen != "rua":
        kx, ky, ke = C["K"]
        K = (kx, ky - 200 * ke, clamp(2.5 * 0.42 / ke, 2.0, 3.6))
    if cod == "A":
        return A
    if cod == "K":
        return K or A
    if cod == "AK":
        if not K:
            return (ax, top + 330 * r, 1.5 / r)
        dx = abs(A[0] - K[0])
        return ((A[0] + K[0]) / 2, (A[1] + K[1]) / 2 + 60, clamp(1450 / (dx + 900), 1.05, 1.7))
    if cod == "Z":
        zx, zy = C["Z"]
        return (zx, zy, 1.6)
    if cod == "P":
        alvos = C["alvos"]
        for ev in f["eventos"]:
            nome = ev.split(".", 1)[1]
            if nome in alvos:
                return alvos[nome]
        if f.get("p_ant") in alvos:
            return alvos[f["p_ant"]]
        return next(iter(alvos.values()))
    return (gx, gy, gz)


def _monta_planos():
    """Uma entrada por fala: código, modificadores e o intervalo em que vale."""
    planos = []
    for nv in NIVEIS:
        ant_cod = "G"
        p_ant = None
        fs = FALAS_NV[nv["id"]]
        for j, f in enumerate(fs):
            bruto = f["plano"]
            if not bruto:
                bruto = {"A": "A", "K": "K"}.get(f["quem"], ant_cod)
            mods = "".join(c for c in bruto if c in "+-~!")
            cod = bruto.strip("+-~!") or "G"
            if cod == "P":
                for ev in f["eventos"]:
                    if ev.split(".", 1)[1] in CEN.CENARIOS[f["cenario"]]["alvos"]:
                        p_ant = ev.split(".", 1)[1]
            f["p_ant"] = p_ant
            whip = "!" in mods
            t_ini = f["t0"] - (0.22 if whip else 0.55)
            if j == 0:
                t_ini = nv["t0"] - REVELA * RITMO.get("zoom_s", 2.6) if nv["n"] else 0.0
            planos.append({"f": f, "nv": nv, "cod": cod, "mods": mods, "t0": t_ini,
                           "dur_tr": 0.3 if whip else 0.95, "cen": f["cenario"], "primeiro": j == 0})
            ant_cod = cod
    for a, b in zip(planos, planos[1:]):
        a["t1"] = b["t0"] if b["nv"] is a["nv"] else (a["nv"]["t1"] + 0.5)
    planos[-1]["t1"] = planos[-1]["nv"]["t1"] + 2
    return planos


REVELA = 0.3          # último trecho do cartão de DIA, quando a cena nova aparece por baixo dele
PLANOS = _monta_planos()
P_T0 = [p["t0"] for p in PLANOS]


def _estado_plano(p, s):
    """Estado de câmera (x, y, z, órbita, giro) do plano p no tempo s, com os modificadores em curva."""
    x, y, z = _alvo(p["f"], p["cod"], p["cen"], p["nv"], s)
    u = clamp((s - p["t0"]) / max(0.5, p["t1"] - p["t0"]))
    e = ease(u)
    orb, roll = 0.0, 0.0
    m = p["mods"]
    if "+" in m:
        z *= 1 + 0.16 * e
    if "-" in m:
        z *= 1.24 - 0.24 * e
    if "~" in m:
        orb = 300 * (2 * e - 1)
        roll = math.radians(1.2) * math.sin(math.pi * e - math.pi / 2)
        z *= 1.05
    if p["primeiro"] and "-" not in m:                            # cena nova: abre afastando um pouco
        z *= 1.12 - 0.12 * ss(p["t0"], p["t0"] + 3.0, s)
    return [x, y, z, orb, roll]


def _limita(cam, cen):
    x, y, z, orb, roll = cam
    C = CEN.CENARIOS[cen]
    meia_w, meia_h = W / (2 * z), H / (2 * z)
    x = clamp(x, C["x0"] + meia_w, C["x1"] - meia_w) if C["x1"] - C["x0"] > 2 * meia_w else (C["x0"] + C["x1"]) / 2
    y = clamp(y, -60 + meia_h, 1140 - meia_h) if 1200 > 2 * meia_h else 540
    return [x, y, z, orb, roll]


def camera(s):
    """Câmera em s: o plano atual vindo do anterior por uma VIRADA em curva (arco de órbita + respiro)."""
    i = max(0, bisect.bisect_right(P_T0, s) - 1)
    p = PLANOS[i]
    alvo = _limita(_estado_plano(p, s), p["cen"])
    if i == 0 or p["primeiro"]:
        return alvo, p, 0.0
    q = PLANOS[i - 1]
    de = _limita(_estado_plano(q, p["t0"]), q["cen"])
    if q["cod"] == p["cod"] and not p["mods"] and abs(de[2] - alvo[2]) < 0.02:
        return alvo, p, 0.0
    u = clamp((s - p["t0"]) / p["dur_tr"])
    if u >= 1:
        return alvo, p, 0.0
    e = ease(u) if "!" not in p["mods"] else ss(0, 1, u) ** 0.8
    zl = math.exp(lerp(math.log(de[2]), math.log(alvo[2]), e))
    dx = (alvo[0] - de[0]) * zl
    respiro = 1 - (0.10 if "!" not in p["mods"] else 0.0) * math.sin(math.pi * e)   # afasta no meio da virada
    arco = -0.35 * dx * math.sin(math.pi * e) if "!" not in p["mods"] else 0.0       # órbita: arco lateral
    cam = [lerp(de[0], alvo[0], e), lerp(de[1], alvo[1], e), zl * respiro,
           lerp(de[3], alvo[3], e) + arco, lerp(de[4], alvo[4], e) + math.radians(0.8) * math.sin(math.pi * e) * (1 if dx > 0 else -1)]
    vel = abs(dx) / (p["dur_tr"] * FPS) if "!" in p["mods"] else 0.0
    return cam, p, vel


# ---- tremor de impacto (mola: curva amortecida, nunca tranco seco)
IMPACTO = {"alarme": 1.0, "tranca": 0.6, "extintor": 0.8, "mordida": 1.4, "entortou": 0.7, "fogo": 1.0,
           "apagou": 0.8, "destrava": 0.8, "rodinha": 0.4, "arranhao": 0.6, "laranja": 0.5, "tropeca": 0.6,
           "heli": 0.5, "grade": 0.4}
T_IMPACTOS = sorted((t, IMPACTO[k.split(".", 1)[1]]) for k, t in M.EV.items() if k.split(".", 1)[1] in IMPACTO)


def tremor(s):
    x = y = 0.0
    for t, g in T_IMPACTOS:
        d = s - t
        if 0 <= d < 1.2:
            a = g * math.exp(-4.5 * d)
            x += 16 * a * math.sin(TAU * 7.0 * d)
            y += 10 * a * math.sin(TAU * 5.3 * d + 1.1)
    return x, y


def respira(s):
    return 1 + 0.004 * math.sin(TAU * s / 7.3), 3 * math.sin(TAU * s / 9.1), 2 * math.sin(TAU * s / 6.7)


def foto_camada(cen, i):
    """Se existir fotos/<cenario>_<i>.jpg no episódio, ela substitui o desenho da camada i (fundo real)."""
    for ext in ("jpg", "png", "webp"):
        p = EP / "fotos" / f"{cen}_{i}.{ext}"
        if p.exists():
            return _foto(str(p))
    return None


@lru_cache(maxsize=16)
def _foto(caminho):
    img = cv2.imread(caminho, cv2.IMREAD_UNCHANGED)
    if img.shape[2] == 3:
        img = np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    rgba = img[..., [2, 1, 0, 3]].astype(np.float32) / 255
    return superficie(rgba), img.shape[1], img.shape[0]


def desenha_cena(ctx, s, nv, cam, cen):
    x, y, z, orb, roll = cam
    tx, ty = tremor(s)
    rz, rx, ry = respira(s)
    C = CEN.CENARIOS[cen]
    hx, hy, _ = C["geral"]
    for i, (p, fn) in enumerate(C["camadas"]):
        zp = (z * rz) ** p
        cx = hx + (x + rx - hx) * p
        cy = hy + (y + ry - hy) * p
        ctx.save()
        ctx.translate(W / 2, H / 2)
        ctx.rotate(roll)
        ctx.translate(orb * (1 - p) + tx, ty)
        ctx.scale(zp, zp)
        ctx.translate(-cx, -cy)
        foto = foto_camada(cen, i)
        if foto:
            sf, fw, fh = foto
            esc = (C["x1"] - C["x0"] + 800) / fw
            ctx.translate(C["x0"] - 400, 540 - fh * esc / 2)
            ctx.scale(esc, esc)
            ctx.set_source_surface(sf, 0, 0)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
        elif p > 1:                                                # primeiro plano: some quando a câmera passa por ele
            a = 1 - ss(1.5, 2.1, z)
            if a > 0.01:
                ctx.push_group()
                fn(ctx, s, nv)
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(a)
        else:
            fn(ctx, s, nv)
        ctx.restore()


def para_tela(cam, wx, wy, p=1.0):
    x, y, z, orb, roll = cam
    zp = z ** p
    sx, sy = (wx - x) * zp + orb * (1 - p), (wy - y) * zp
    c, si = math.cos(roll), math.sin(roll)
    return W / 2 + c * sx - si * sy, H / 2 + si * sx + c * sy


# ================================================================== camadas de tela
ONOMATO = {"arranhao": ("SCRATCH!", "#FF8A2A"), "alarme": ("TRIIIIM!", "#FF3030"), "extintor": ("FSSSHHH!", "#FFFFFF"),
           "mordida": ("NHAC!", "#9CC48A"), "entortou": ("BOING!", "#F2C94A"), "fogo": ("FWOOSH!", "#FF8A2A"),
           "telefone": ("TRIM TRIM", "#4FA3E0"), "tranca": ("CLANK!", "#C9C9C9"), "rodinha": ("VRUUUM...", "#9AA3AD"),
           "apagou": ("CLICK.", "#FFFFFF"), "laranja": ("PAF!", "#F28A2E"), "fita": ("RRRRIP!", "#C9C9C9"),
           "etiqueta": ("TEC TEC TEC", "#F2C94A"), "grade": ("CRÉÉÉC", "#C9C9C9"), "radio": ("CHHHH...", "#FFFFFF"),
           "heli": ("TÁ-TÁ-TÁ-TÁ", "#F2C94A"), "gato": ("MIAU!", "#F29A3A"), "riu": ("HAHA!", "#FF8AD8"),
           "destrava": ("CLACK!", "#C9C9C9"), "isqueiro": ("PLIM!", "#F2C94A")}


def onomatopeias(ctx, s, cam, nv, cen):
    alvos = CEN.CENARIOS[cen]["alvos"]
    for k, t in M.EV.items():
        niv, nome = k.split(".", 1)
        if niv != nv["id"] or nome not in ONOMATO or not (t <= s < t + 1.6):
            continue
        txt, cor = ONOMATO[nome]
        wx, wy, _ = alvos.get(nome, (cam[0], cam[1] - 250, 1))
        x, y = para_tela(cam, wx, wy)
        x, y = clamp(x, 260, W - 260), clamp(y - 120, 140, H - 260)
        d = s - t
        k_pop = back_out(d / 0.3)
        fora = 1 - ss(1.1, 1.6, d)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(-0.12 + 0.05 * math.sin(TAU * d * 2.5))
        ctx.scale(k_pop, k_pop)
        M.texto(ctx, txt, 0, 0, 96, hexrgb(cor), 14, alpha=fora)
        ctx.restore()


def hud_dia(ctx, s, nv):
    if nv["id"] == "final":
        return
    dia = nv["nome"]
    k = ss(nv["t0"] - 0.3, nv["t0"] + 0.4, s) if nv["n"] else ss(0.0, 0.5, s)
    ctx.save()
    ctx.translate(-260 * (1 - k), 0)
    M.ret_arredondado(ctx, 34, 34, 260, 98, 16)
    ctx.set_source_rgba(0.08, 0.05, 0.04, 0.72)
    ctx.fill()
    M.texto(ctx, dia, 164, 92, 54, hexrgb("#FED643"), 6)
    sup = (nv.get("sup") or "").upper()
    M.texto(ctx, sup, 164, 124, 22, (1, 1, 1), 0)
    ctx.restore()


def nota_storyboard(ctx, s):
    f = next((f for f in FALAS if f.get("nota") and f["t0"] - 0.2 <= s <= max(f["t1"], f["t0"] + 2.5)), None)
    if not f:
        return
    palavras = ("STORYBOARD: " + f["nota"]).upper().split()
    linhas, atual = [], ""
    for w in palavras:
        if len(atual) + len(w) > 46:
            linhas.append(atual)
            atual = w
        else:
            atual = (atual + " " + w).strip()
    linhas.append(atual)
    h = 30 + 34 * len(linhas)
    ctx.save()
    M.ret_arredondado(ctx, W - 760, 34, 726, h, 12)
    ctx.set_source_rgba(1, 0.97, 0.75, 0.92)
    ctx.fill()
    for i, l in enumerate(linhas):
        M.texto(ctx, l, W - 740, 74 + 34 * i, 28, hexrgb("#3A2A10"), 0, anc="l")
    ctx.restore()


def cartao_dia(ctx, s, nv_novo, k):
    """Cartão de DIA: papel kraft com letras recortadas que entram em mola."""
    ctx.save()
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hexrgb("#C9A27A"))
    g.add_color_stop_rgb(1, *hexrgb("#A8805A"))
    ctx.push_group()
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(g)
    ctx.fill()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(k)
    titulo = nv_novo["nome"]
    sup = (nv_novo.get("sup") or "").upper()
    t0 = nv_novo["t0"] - RITMO.get("zoom_s", 2.6)
    tam = 220 if len(titulo) < 9 else 120
    larg = sum(M.largura_texto(ctx, c, tam) + 26 for c in titulo)
    x = W / 2 - larg / 2
    cores = ["#FFFFFF", "#FED643", "#FF7A7A", "#9AD0F0", "#FFFFFF", "#B6F0A0"]
    for i, c in enumerate(titulo):
        lw = M.largura_texto(ctx, c, tam)
        d = s - (t0 + 0.35 + 0.06 * i)
        p = back_out(d / 0.35) if d > 0 else 0.0
        if c != " " and p > 0:
            ctx.save()
            ctx.translate(x + lw / 2, H / 2 - 20)
            ctx.rotate(0.12 * (rnd(i, 3) - 0.5))
            ctx.scale(p, p)
            M.ret_arredondado(ctx, -lw / 2 - 14, -tam * 0.72, lw + 28, tam * 0.92, 8)
            ctx.set_source_rgba(*hexrgb(["#1A1A1A", "#D7262E", "#2E6BD8", "#1A1A1A", "#F2E8D0"][i % 5]), k)
            ctx.fill()
            M.texto(ctx, c, 0, 0, tam, hexrgb(cores[i % len(cores)]) if i % 5 != 4 else hexrgb("#1A1A1A"), 0, alpha=k)
            ctx.restore()
        x += lw + 26
    d = s - (t0 + 0.9)
    if d > 0:
        M.texto(ctx, sup, W / 2, H / 2 + 150, 64, (1, 1, 1), 8, alpha=k * ss(0, 0.3, d))
    ctx.restore()


# ================================================================== quadro
NOTAS = False


def desenha_tempo(ctx, s):
    """Tudo o que muda com a câmera (para o motion blur poder fazer média de sub-quadros)."""
    nv = nivel_em(s)
    ESTADO.nv = nv
    if nv is None:
        return None, None, 0.0
    cam, p, vel = camera(s)
    ESTADO.cen = p["cen"]
    desenha_cena(ctx, s, nv, cam, p["cen"])
    return cam, p, vel


def render_quadro(surface, fr):
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_GOOD)
    esc = surface.get_width() / W
    ctx.scale(esc, esc)
    s = fr / FPS
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    nv = nivel_em(s)
    if nv is None:
        M.cartao_final(ctx, s)
        return
    em_cartao = nv["zoom"] is not None and s >= nv["t1"]
    if em_cartao:                                                  # cartão de DIA entre as cenas
        u = (s - nv["t1"]) / (nv["zoom"][1] - nv["t1"])
        novo = NIVEIS[nv["n"] + 1]
        if u < 0.25:                                               # cena velha: empurra e escurece
            ESTADO.nv = nv
            cam, p, _ = camera(nv["t1"])
            cam = list(cam)
            cam[2] *= 1 + 0.35 * ease(u / 0.25)
            ESTADO.cen = p["cen"]
            desenha_cena(ctx, s, nv, cam, p["cen"])
        sobe = 0.0
        if u > 1 - REVELA:                                         # cena nova por baixo, cartão sobe em curva
            ESTADO.nv = novo
            t_cam = max(s, PLANOS[next(i for i, p in enumerate(PLANOS) if p["nv"] is novo)]["t0"])
            cam, p, _ = camera(t_cam)
            ESTADO.cen = p["cen"]
            desenha_cena(ctx, s, novo, cam, p["cen"])
            sobe = ease((u - (1 - REVELA)) / REVELA)
        ctx.save()
        ctx.translate(0, -H * sobe)
        cartao_dia(ctx, s, novo, ss(0.05, 0.25, u))
        ctx.restore()
        legenda_e_hud(ctx, s, novo if sobe > 0 else None)
        return
    cam, p, vel = desenha_tempo(ctx, s)
    if vel > 6:                                                    # virada rápida: motion blur por sub-quadros
        n = 4
        for k in range(1, n):
            ctx.push_group()
            desenha_tempo(ctx, s - k * 0.33 / FPS)
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(1.0 / (k + 1))
        desenha_tempo(ctx, s)
    ESTADO.nv = nv
    onomatopeias(ctx, s, cam, nv, p["cen"])
    vinheta(ctx)
    legenda_e_hud(ctx, s, nv)


def vinheta(ctx):
    g = cairo.RadialGradient(W / 2, H / 2, 520, W / 2, H / 2, 1250)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.45)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(g)
    ctx.fill()


def legenda_e_hud(ctx, s, nv):
    if nv is not None:
        hud_dia(ctx, s, nv)
    if NOTAS:
        nota_storyboard(ctx, s)
    M.legenda(ctx, s)


def _janela_cartao(s):
    for nv in NIVEIS:
        if nv["zoom"] and nv["t1"] <= s < nv["zoom"][1]:
            return nv
    return None


# ================================================================== efeitos automáticos (whoosh das viradas)
def efeitos_auto():
    ef = []
    for p in PLANOS:
        if "!" in p["mods"] and not p["primeiro"]:
            ef.append(["whoosh", round(p["t0"] - 0.05, 3), 0.35])
    (EP / "efeitos_auto.json").write_text(json.dumps(ef), encoding="utf-8")
    return len(ef)


# ================================================================== saída
LARG = W


def trecho(args):
    f0, f1, saida, larg = args
    alt = larg * H // W
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, larg, alt)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{larg}x{alt}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast", saida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in range(f0, f1):
        render_quadro(surf, fr)
        surf.flush()
        proc.stdin.write(bytes(surf.get_data()))
        if (fr - f0) % 480 == 0:
            print(f"  [{Path(saida).name}] {fr}/{f1}", flush=True)
    proc.stdin.close()
    proc.wait()
    return saida


def main():
    global RES, NOTAS
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--rascunho", action="store_true", help="960x540, recortes leves e notas de storyboard")
    ap.add_argument("--previa", default=None)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--processos", type=int, default=4)
    ap.add_argument("--de", type=float, default=0.0)
    ap.add_argument("--ate", type=float, default=None)
    ap.add_argument("--so_efeitos", action="store_true", help="só grava efeitos_auto.json (whoosh) e sai")
    args = ap.parse_args()
    print(f"{len(PLANOS)} planos, {efeitos_auto()} viradas rápidas, {TL['total_s']:.1f} s")
    if args.so_efeitos:
        return
    larg = 960 if args.rascunho else W
    if args.rascunho:
        RES, NOTAS = 0.5, True
    if args.previa:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, larg, larg * H // W)
        for t in [float(x) for x in args.previa.split(",")]:
            render_quadro(surf, int(round(t * FPS)))
            nome = EP / f"previa_{t:07.2f}.png"
            surf.write_to_png(str(nome))
            print("ok", nome)
        return
    saida = args.saida or str(EP / ("rascunho.mp4" if args.rascunho else "video.mp4"))
    f0 = int(round(args.de * FPS))
    f1 = TL["n_frames"] if args.ate is None else int(round(args.ate * FPS))
    pasta = EP / "_partes"
    pasta.mkdir(exist_ok=True)
    n = args.processos * 3
    cortes = [f0 + (f1 - f0) * i // n for i in range(n + 1)]
    tarefas = [(cortes[i], cortes[i + 1], str(pasta / f"parte_{i:03d}.mp4"), larg) for i in range(n)]
    with Pool(args.processos) as pool:
        partes = pool.map(trecho, tarefas, chunksize=1)
    lista = pasta / "lista.txt"
    lista.write_text("".join(f"file '{Path(p).resolve()}'\n" for p in partes))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                    "-ss", f"{args.de:.3f}", "-i", str(EP / "trilha.wav"), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", saida],
                   check=True)
    for p in partes:
        Path(p).unlink()
    lista.unlink()
    print("OK:", saida)


if __name__ == "__main__":
    main()

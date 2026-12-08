#!/usr/bin/env python3
"""Motor dos vídeos longos do Homem-Aranhudo (modelo "Viagem ao centro"), 1920x1080, 24 fps, vetor (pycairo).

O motor faz tudo o que é da SÉRIE; o episódio só desenha os seus mundos (<episodio>/mundos.py):
  - personagem e curvas da meleca infinita (../meleca_infinita/gerar_meleca.py);
  - expressão de cada fala ([tags] do roteiro) e boca sincronizada (Aranhudo e narrador);
  - câmera: aproximação suave (creep) + mergulho de zoom K^u em espiral com motion blur;
  - portal: o próximo mundo desenhado em miniatura dentro do anterior (emenda sem costura);
  - legenda palavra por palavra, balão "AO VIVO" do Aranhudo, título do nível, contador de zoom, cartão final.

    python3 motor.py <pasta_do_episodio> --previa 10,60      # PNGs (tempos em segundos)
    python3 motor.py <pasta_do_episodio> --processos 4       # vídeo final

mundos.py precisa definir MUNDOS = {id: f(ctx, s, nv, prof, u)} e GEOS = {id: f(s, nv) -> (cx, cy, rx, ry, rot)}
(o portal de cada nível, menos o último). Pode usar tudo daqui com `import motor as M`.
"""
import argparse
import bisect
import importlib.util
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import cairo

sys.modules.setdefault("motor", sys.modules[__name__])
MOTOR = Path(__file__).resolve().parent
sys.path.insert(0, str(MOTOR.parent / "meleca_infinita"))
import gerar_meleca as GM  # noqa: E402
from gerar_meleca import (TAU, blob_pts, caminho_suave, clamp, contorno, ease, hexrgb, lerp,  # noqa: E402,F401
                          lerp2, mola, radial, ss, tubo)


def _episodio():
    if os.environ.get("EPISODIO"):
        return Path(os.environ["EPISODIO"]).resolve()
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        return Path(sys.argv[1]).resolve()
    raise SystemExit("uso: motor.py <pasta_do_episodio> ...")


EP = _episodio()
os.environ["EPISODIO"] = str(EP)
W, H, FPS = 1920, 1080, 24
SUB = 5                 # sub-amostras de motion blur no zoom
BLUR = 0.5
CREEP = 0.06            # a câmera se aproxima devagar do portal durante o nível (6%)
FONTE = "Bangers"
PRETO = (0.07, 0.04, 0.03)

TL = json.loads((EP / "timeline.json").read_text(encoding="utf-8"))
ROT = json.loads((EP / "roteiro.json").read_text(encoding="utf-8"))
NIVEIS = TL["niveis"]
EV = TL["eventos"]
BOCAS = {k[5:]: v for k, v in TL.items() if k.startswith("boca_")}
ROT_ZOOM = math.radians(ROT.get("giro_graus", 12))   # giro da câmera no meio do zoom
CORES_FALA = {"N": "#FED643", "A": "#FF7A7A", **ROT.get("cores_legenda", {})}
FALAS = TL["falas"]
for _f in FALAS:
    _f["t1"] = _f["palavras"][-1]["t1"] if _f["palavras"] else _f["t0"] + _f["dur"]
    _f["t1"] = max(_f["t1"], _f["t0"] + _f["dur"] - 0.1)
FALAS_POR_ID = {f["id"]: f for f in FALAS}

# ================================================================== movimento (regras medidas no estudo de referência)
LEAD = 2 / FPS            # reação (expressão/gesto) chega 2 quadros ANTES da palavra
TROCA = 4 / FPS           # a troca de expressão leva 4 quadros e fica escondida por uma piscada
BOCA_LEAD = 1 / FPS       # a boca adianta 1 quadro em relação à voz
LID = (0.5, 1.0, 1.0, 0.5)  # piscada de 4 quadros: meio, fechado, fechado, meio
ENFASE_HUMOR = set(ROT.get("enfase_humor", ["shocked", "panicking", "excited", "laughs", "offended", "hopeful", "gasps", "shouting", "surprised", "amazed"]))
ENFASE_Z = ROT.get("enfase_zoom", 0.045)   # empurrão de câmera nas falas fortes (+4,5% em ~1,5 s)


def _trocas(quem):
    """Instantes em que a expressão de `quem` muda (início das falas e volta ao neutro)."""
    fs = sorted((f for f in FALAS if f["quem"] == quem), key=lambda f: f["t0"])
    ts = []
    for i, f in enumerate(fs):
        ts.append(f["t0"] - LEAD - TROCA / 2)
        prox = fs[i + 1]["t0"] if i + 1 < len(fs) else 1e9
        if prox - f["t1"] > 0.9:
            ts.append(f["t1"] + 0.3 + 1.5 * TROCA)
    out = []
    for x in ts:
        if not out or x - out[-1] > 0.45:
            out.append(x)
    return out


TROCAS = {q: _trocas(q) for q in {f["quem"] for f in FALAS}}
_AGENDA = {}


def _agenda_piscar(semente):
    if semente not in _AGENDA:
        ts, t, n = [], -2.0 * rnd(semente, 9), 0
        while t < TL["total_s"] + 10:
            ts.append(t)
            t += 1.0 + 2.2 * rnd(semente * 31 + n, 13)      # intervalo de 1,0 a 3,2 s
            n += 1
        _AGENDA[semente] = ts
    return _AGENDA[semente]


def piscar(s, semente=0, trocas=()):
    """Pálpebra 0 (aberta) .. 1 (fechada). Piscada de 4 quadros, em intervalos variados, e uma em cada troca de
    expressão (os quadros fechados escondem a troca)."""
    for t0 in trocas:
        k = math.floor((s - (t0 - 1.5 / FPS)) * FPS + 1e-6)
        if 0 <= k < 4:
            return LID[k]
    ag = _agenda_piscar(semente)
    i = bisect.bisect_right(ag, s) - 1
    if i >= 0:
        k = math.floor((s - ag[i]) * FPS + 1e-6)
        if 0 <= k < 4:
            return LID[k]
    return 0.0


def enfase(s):
    """Empurrão lento de câmera (push-in) nas falas fortes; sobe em ~1,5 s e volta em ~1,2 s, sempre em curva."""
    z = 0.0
    for f in FALAS:
        if f["humor"] in ENFASE_HUMOR:
            a = f["t0"] - LEAD - 0.5
            z = max(z, ss(a, a + 1.5, s) * (1 - ss(f["t1"] + 0.2, f["t1"] + 1.4, s)))
    return 1 + ENFASE_Z * z


IMPACTOS = [TL["eventos"][e] for e in ROT.get("impactos", []) if e in TL["eventos"]]


def tranco(s):
    """Tranco de impacto: o quadro pula de lado e troca de sinal a cada quadro, some em 6 quadros."""
    a = 0.0
    for t0 in IMPACTOS:
        n = math.floor((s - t0) * FPS + 1e-6)
        if 0 <= n < 6:
            a += (-1 if n % 2 else 1) * (1 - n / 6) ** 1.5
    return a


# ================================================================== utilidades
def rnd(i, k=0.0):
    x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return x - math.floor(x)


def back_out(x, c=1.70158):
    x = clamp(x)
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def integra_ease(t, a, d):
    """Integral de ease((tau-a)/d) de -inf até t (para velocidades que mudam em curva)."""
    if t <= a:
        return 0.0
    x = (t - a) / d
    if x >= 1:
        return d * 0.5 + (t - a - d)
    return d * (x / 2 - math.sin(math.pi * x) / (2 * math.pi))


def preencher(ctx, fonte):
    ctx.rectangle(-8 * W, -8 * H, 17 * W, 17 * H)
    ctx.set_source(fonte)
    ctx.fill()


def grad_radial(cx, cy, r, paradas, r0=0.0):
    g = cairo.RadialGradient(cx, cy, r0, cx, cy, r)
    for o, c in paradas:
        g.add_color_stop_rgb(o, *hexrgb(c))
    return g


def vinheta(ctx, cx=960, cy=540, forca=0.55, r0=520, r1=1250):
    v = cairo.RadialGradient(cx, cy, r0, cx, cy, r1)
    v.add_color_stop_rgba(0, 0, 0, 0, 0)
    v.add_color_stop_rgba(1, 0, 0, 0, forca)
    preencher(ctx, v)


def brilho(ctx, x, y, r, cor, a=0.5):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    c = hexrgb(cor)
    g.add_color_stop_rgba(0, *c, a)
    g.add_color_stop_rgba(0.4, *c, a * 0.45)
    g.add_color_stop_rgba(1, *c, 0)
    ctx.arc(x, y, r, 0, TAU)
    ctx.set_source(g)
    ctx.fill()


def texto(ctx, s, x, y, tam, cor=(1, 1, 1), lw=8, cor_lw=PRETO, anc="c", alpha=1.0):
    ctx.select_font_face(FONTE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(tam)
    e = ctx.text_extents(s)
    x0 = {"c": x - e.width / 2 - e.x_bearing, "l": x - e.x_bearing, "r": x - e.width - e.x_bearing}[anc]
    ctx.new_path()
    ctx.move_to(x0, y)
    ctx.text_path(s)
    if lw:
        ctx.set_source_rgba(*cor_lw, alpha)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*cor, alpha)
    ctx.fill()
    return e.x_advance


def largura_texto(ctx, s, tam):
    ctx.select_font_face(FONTE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(tam)
    return ctx.text_extents(s).x_advance


def ret_arredondado(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -TAU / 4, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, TAU / 4)
    ctx.arc(x + r, y + h - r, r, TAU / 4, TAU / 2)
    ctx.arc(x + r, y + r, r, TAU / 2, 3 * TAU / 4)
    ctx.close_path()


def etiqueta(ctx, s, x, y, t_ev, tnow, tam=34, cor_fundo="#FFF4D6", cor_txt="#2A1A12", ang=-0.04):
    """Plaquinha de museu que entra em mola quando a palavra é dita."""
    k = back_out((tnow - t_ev) / 0.45)
    if tnow < t_ev or k <= 0.01:
        return
    w = largura_texto(ctx, s, tam) + 36
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang + 0.03 * math.sin(TAU * tnow / 3.1 + x))
    ctx.scale(k, k)
    ret_arredondado(ctx, -w / 2, -tam * 0.95, w, tam * 1.45, 12)
    ctx.set_source_rgb(*hexrgb(cor_fundo))
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(5)
    ctx.stroke()
    texto(ctx, s, 0, tam * 0.32, tam, hexrgb(cor_txt), 0)
    ctx.restore()


# ================================================================== falas, humor e boca
def boca_em(s, quem="A"):
    B = BOCAS[quem]
    f = (s + BOCA_LEAD) * FPS
    i = int(math.floor(f))
    a = B[min(max(i, 0), len(B) - 1)]
    b = B[min(max(i + 1, 0), len(B) - 1)]
    return lerp(a, b, f - i)


EXPR = {   # olho_e, olho_d, sorriso, abre_base, inclinação (graus), olhar (x, y) ou None, tremor
    "neutro": (1.0, 1.0, 0.6, 0.12, 0, None, 0),
    "offended": (0.75, 0.55, -0.6, 0.12, 5, None, 0.2),
    "suspicious": (0.4, 1.05, 0.0, 0.10, -4, (14, 0), 0),
    "nervous": (1.3, 1.25, -0.3, 0.15, 0, (10, -2), 0.6),
    "whispers": (0.9, 0.85, 0.2, 0.10, 3, (-14, 2), 0),
    "laughs": (0.25, 0.25, 1.0, 0.30, -5, None, 0.35),
    "defensive": (0.8, 0.6, -0.2, 0.10, 4, None, 0),
    "shocked": (1.45, 1.40, -0.2, 0.60, 0, None, 0.25),
    "proud": (0.55, 0.60, 1.0, 0.10, -6, None, 0),
    "embarrassed": (0.55, 0.50, 0.15, 0.10, 6, (-8, 10), 0),
    "yawns": (0.2, 0.2, 0.0, 0.90, -8, None, 0),
    "hopeful": (1.3, 1.3, 0.9, 0.15, -3, (0, -10), 0),
    "annoyed": (0.5, 0.45, -0.6, 0.10, 5, None, 0.3),
    "serious": (0.7, 0.7, 0.05, 0.10, 0, (0, 0), 0),
    "panicking": (1.45, 1.45, -0.7, 0.50, 0, None, 1.0),
    "thinking": (0.75, 1.0, 0.2, 0.10, -5, (10, -14), 0),
    "excited": (1.2, 1.2, 1.0, 0.20, -4, None, 0.3),
    "confused": (0.8, 1.2, -0.1, 0.12, 6, (-10, -6), 0),
    "sighs": (0.4, 0.4, 0.0, 0.15, 4, (0, 8), 0),
}


def humor_em(s):
    """Mistura suave (fusão) entre a expressão neutra e a da fala do Aranhudo."""
    base = list(EXPR["neutro"])
    alvo, peso, p_incl = None, 0.0, 0.0
    for f in FALAS:
        if f["quem"] != "A":
            continue
        a = f["t0"] - LEAD - TROCA
        sai = 1 - ss(f["t1"] + 0.3, f["t1"] + 0.3 + 3 * TROCA, s)
        w = ss(a, a + TROCA, s) * sai
        if w > peso:
            alvo, peso = EXPR.get(f["humor"], EXPR["neutro"]), w
            p_incl = back_out((s - a) / (6 * TROCA)) * sai      # gesto com impulso: passa um pouco e assenta
    if alvo is None:
        return base, 0.0
    out = []
    for i in range(5):
        out.append(lerp(base[i], alvo[i], p_incl if i == 4 else peso))
    ol = alvo[5]
    out.append(ol if ol is None else (ol[0] * peso, ol[1] * peso))
    out.append(alvo[6] * peso)
    return out, peso


# ================================================================== personagem (motor da meleca)
_mao_original = GM.mao
MAO = {"tau": None}


def _mao(tau, p):
    return _mao_original(MAO["tau"] if MAO["tau"] is not None else tau, p)


GM.mao = _mao


def pose_aranhudo(s, t_mao=0.0, calma=0.0, falando=True, fase=0.0, humor=True):
    """Pose contínua: respiração/balanço do motor + expressão da fala + boca sincronizada."""
    tau = 200 + s * FPS + fase
    p = GM.pose(tau)
    ph = GM.pose(t_mao)
    for k in ("dig", "lingua", "nariz", "olhar_mao"):
        p[k] = ph[k]
    amp = 1 - calma
    p["bob"] *= amp
    p["sway"] *= amp
    p["tilt"] = math.radians(2.2) * math.sin(TAU * tau / 72 + 1.4) * amp + math.radians(-6) * ph["dig"]
    if humor:
        (oe, od, so, ab, incl, olhar, trem), _ = humor_em(s)
    else:
        oe, od, so, ab, incl, olhar, trem = EXPR["neutro"]
    p["tilt"] += math.radians(incl) + trem * math.radians(2.5) * math.sin(TAU * 6.5 * s)
    p["bob"] += trem * 6 * math.sin(TAU * 5.3 * s + 1)
    if olhar is not None:
        p["olhar_idle"] = (lerp(p["olhar_idle"][0] * 0.4, olhar[0], 0.8), lerp(p["olhar_idle"][1] * 0.4, olhar[1], 0.8))
    piscada = 1 - 0.86 * piscar(s, 1, TROCAS.get("A", ()) if humor else ())
    p["olho_e"], p["olho_d"], p["sorriso"] = oe * piscada, od * piscada, so
    b = boca_em(s) if falando else 0.0
    p["abre"] = max(ab, 0.12 + 0.95 * b)
    # cutucando o nariz: usa as expressões do próprio motor da meleca, misturadas em curva
    k = ss(0, 12, t_mao)
    if k > 0:
        for chave in ("olho_e", "olho_d", "sorriso", "abre"):
            p[chave] = lerp(p[chave], ph[chave], k)
    return p, tau


def desenhar_aranhudo(ctx, var, s, t_mao=0.0, calma=0.0, falando=True, fase=0.0, humor=True, com_meleca=True,
                      p=None):
    if p is None:
        p, tau = pose_aranhudo(s, t_mao, calma, falando, fase, humor)
    else:
        tau = 200 + s * FPS + fase
    MAO["tau"] = t_mao
    dedo, _, _ = GM.mao(t_mao, p)
    inv = GM.cabeca_xf(p)
    inv.invert()
    p["alvo_local"] = inv.transform_point(*dedo)
    GM.corpo(ctx, var, tau, p)
    GM.braco_esq(ctx, var, tau, p)
    GM.cabeca(ctx, var, tau, p)
    GM.mao_direita(ctx, var, tau, p)
    if com_meleca:
        GM.meleca(ctx, var, t_mao, p, 9, 0.0)
    MAO["tau"] = None
    return p


# ================================================================== portal genérico
def abrir_portal(ctx, s, nv, prof, u, geo):
    """Desenha o próximo mundo em miniatura dentro da janela do portal (só durante o zoom)."""
    if prof > 0 or u <= 0:
        return
    revela = ss(0.0, 0.3, u)
    cx, cy, rx, ry, rot = geo
    K = K_DE[nv["n"]]
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    caminho_suave(ctx, blob_pts(0, 0, rx, ry, lambda a: 1 + 0.035 * math.sin(4 * a + s * 2), 48))
    ctx.restore()
    ctx.save()
    ctx.clip()
    ctx.push_group()
    ctx.translate(cx, cy)
    ctx.scale(1 / K, 1 / K)
    ctx.translate(-W / 2, -H / 2)
    prox = PROXIMO[nv["n"]]
    MUNDOS[NIVEIS[prox]["id"]](ctx, s, NIVEIS[prox], 1, 0.0)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(revela)
    ctx.restore()



# ================================================================== N0 / N10: o quarto
def xf_personagem(cx, cy_cabeca, esc):
    """Matriz que leva o personagem (coordenadas retrato do motor da meleca) para a tela 16:9."""
    m = cairo.Matrix()
    m.translate(cx - 540 * esc, cy_cabeca - 760 * esc)
    m.scale(esc, esc)
    return m


def cenario_quarto(ctx, s):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *hexrgb("#5E3D2B"))
    g.add_color_stop_rgb(0.8, *hexrgb("#3B281E"))
    g.add_color_stop_rgb(1, *hexrgb("#2C1E16"))
    preencher(ctx, g)
    ctx.set_source_rgba(0, 0, 0, 0.06)                       # listras do papel de parede
    for x in range(-40, W + 80, 90):
        ctx.rectangle(x, -200, 34, 1100)
        ctx.fill()
    ctx.rectangle(-8 * W, 900, 17 * W, 9 * H)              # chão
    ctx.set_source_rgb(*hexrgb("#24170F"))
    ctx.fill()
    ctx.set_source_rgba(1, 0.8, 0.5, 0.06)
    for i in range(7):
        ctx.move_to(-100 + i * 330, 900)
        ctx.line_to(-600 + i * 420, H + 200)
        ctx.set_line_width(5)
        ctx.stroke()
    ctx.rectangle(-8 * W, 893, 17 * W, 14)
    ctx.set_source_rgb(*hexrgb("#1A100A"))
    ctx.fill()
    # janela com a noite
    ret_arredondado(ctx, 140, 130, 420, 430, 18)
    gj = cairo.LinearGradient(0, 130, 0, 560)
    gj.add_color_stop_rgb(0, *hexrgb("#151A44"))
    gj.add_color_stop_rgb(1, *hexrgb("#3D3A78"))
    ctx.set_source(gj)
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    for i in range(30):
        x, y = 150 + rnd(i) * 400, 140 + rnd(i, 1) * 300
        ctx.arc(x, y, 1.5 + rnd(i, 2) * 2, 0, TAU)
        ctx.set_source_rgba(1, 1, 0.9, 0.4 + 0.5 * (0.5 + 0.5 * math.sin(s * (1 + rnd(i, 3) * 2) + i)))
        ctx.fill()
    brilho(ctx, 455, 245, 120, "#F4F1D0", 0.35)
    ctx.arc(455, 245, 44, 0, TAU)
    ctx.set_source_rgb(*hexrgb("#F4F1D0"))
    ctx.fill()
    for (dx, dy, r) in ((-12, -8, 9), (14, 12, 6), (8, -18, 4)):
        ctx.arc(455 + dx, 245 + dy, r, 0, TAU)
        ctx.set_source_rgba(0.8, 0.78, 0.6, 0.7)
        ctx.fill()
    ctx.set_source_rgb(*hexrgb("#0E1028"))                  # prédios
    for i, (x, w, h) in enumerate([(140, 70, 120), (205, 60, 170), (262, 90, 95), (350, 55, 150), (402, 80, 110),
                                   (478, 90, 160)]):
        ctx.rectangle(x, 560 - h, w, h)
        ctx.fill()
        for j in range(6):
            if rnd(i * 7 + j) > 0.55:
                ctx.rectangle(x + 10 + (j % 2) * 26, 560 - h + 16 + (j // 2) * 30, 12, 14)
                ctx.set_source_rgba(1, 0.85, 0.45, 0.8)
                ctx.fill()
                ctx.set_source_rgb(*hexrgb("#0E1028"))
    ctx.restore()
    ret_arredondado(ctx, 140, 130, 420, 430, 18)
    ctx.set_source_rgb(*hexrgb("#E8D8B8"))
    ctx.set_line_width(22)
    ctx.stroke()
    ctx.move_to(350, 130)
    ctx.line_to(350, 560)
    ctx.move_to(140, 345)
    ctx.line_to(560, 345)
    ctx.set_line_width(14)
    ctx.stroke()
    for lado in (-1, 1):                                      # cortina balançando em onda
        x0 = 140 if lado < 0 else 560
        pts = []
        for k in range(12):
            y = 100 + k * 44
            pts.append((x0 + lado * (-20 + 50 * (k / 11) ** 1.5) + 10 * math.sin(TAU * s / 5 + k * 0.5),
                        y))
        ctx.move_to(x0 - lado * 70, 100)
        for x, y in pts:
            ctx.line_to(x, y)
        ctx.line_to(x0 - lado * 70, 600)
        ctx.close_path()
        ctx.set_source_rgb(*hexrgb("#8E2A2A"))
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(6)
        ctx.stroke()
    # pôster torto do herói
    ctx.save()
    ctx.translate(1600, 360)
    ctx.rotate(math.radians(-5))
    ctx.rectangle(-160, -220, 320, 430)
    ctx.set_source_rgb(*hexrgb("#F3E3C3"))
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.rectangle(-140, -200, 280, 300)
    ctx.set_source_rgb(*hexrgb("#D7262E"))
    ctx.fill()
    GM.aranha_desenhada(ctx, 0, -60, 1.25)
    texto(ctx, "ARANHUDO", 0, 168, 64, hexrgb("#D7262E"), 6)
    for (x, y, a) in ((-150, -215, 0.6), (150, -215, -0.6), (-150, 205, -0.5), (150, 205, 0.5)):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(a)
        ctx.rectangle(-34, -12, 68, 24)
        ctx.set_source_rgba(0.75, 0.75, 0.75, 0.85)
        ctx.fill()
        ctx.restore()
    ctx.restore()
    # prateleira com caixa de pizza e troféu de 2º lugar
    ctx.rectangle(1260, 690, 330, 18)
    ctx.set_source_rgb(*hexrgb("#7A4E32"))
    ctx.fill()
    ctx.rectangle(1280, 640, 160, 50)
    ctx.set_source_rgb(*hexrgb("#C9A47A"))
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(4)
    ctx.stroke()
    texto(ctx, "PIZZA", 1360, 678, 30, hexrgb("#B5341F"), 0)
    ctx.move_to(1500, 690)
    ctx.line_to(1480, 640)
    ctx.line_to(1550, 640)
    ctx.line_to(1530, 690)
    ctx.close_path()
    ctx.set_source_rgb(*hexrgb("#C0C6CC"))
    ctx.fill()
    ctx.arc(1515, 615, 30, 0, TAU)
    ctx.fill()
    texto(ctx, "VICE", 1515, 626, 24, hexrgb("#555555"), 0)
    # poeira na luz, flutuando em ondas
    for i in range(22):
        x = (rnd(i) * W + 30 * math.sin(TAU * s / 9 + i)) % W
        y = (rnd(i, 1) * 880 + 25 * math.cos(TAU * s / 7 + i * 1.3))
        ctx.arc(x, y, 3 + rnd(i, 2) * 5, 0, TAU)
        ctx.set_source_rgba(1, 0.8, 0.5, 0.08)
        ctx.fill()



def calc_K(nv):
    _, _, rx, ry, _ = GEOS[nv["id"]](nv["t1"], nv)
    return 1.18 * math.hypot(W / 2 / rx, H / 2 / ry)


def _carregar_episodio():
    spec = importlib.util.spec_from_file_location("mundos_episodio", EP / "mundos.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


EPM = _carregar_episodio()
MUNDOS, GEOS = EPM.MUNDOS, EPM.GEOS
PROXIMO = getattr(EPM, "PROXIMO", {i: i + 1 for i in range(len(NIVEIS) - 1)})
K_DE = {nv["n"]: calc_K(nv) for nv in NIVEIS if nv["zoom"]}
ZOOM_ACUM = [1.0]
for _nv in NIVEIS:
    ZOOM_ACUM.append(ZOOM_ACUM[-1] * K_DE.get(_nv["n"], 1.0))


# ================================================================== câmera
def nivel_em(s):
    for nv in NIVEIS:
        if s < (nv["zoom"][1] if nv["zoom"] else nv["t1"]):
            return nv
    return None


def _empurra(m, s, d):
    """Empurrão de ênfase (em volta do centro da tela) e tranco de impacto, aplicados antes da câmera do nível."""
    e = 1 + (enfase(s) - 1) * d
    k = tranco(s)
    m.translate(960 + 5.0 * k, 560 + 2.0 * k)
    m.rotate(math.radians(0.3) * k)
    m.scale(e, e)
    m.translate(-960, -560)


def camera(s, nv):
    """Creep suave até o portal durante o nível; depois zoom exponencial K^u em espiral até o mundo de dentro."""
    lt = s - nv["t0"]
    dur = nv["t1"] - nv["t0"]
    if not nv["zoom"]:                                        # último nível: só a aproximação suave
        z = 1 + CREEP * ease(lt / dur)
        m = cairo.Matrix()
        _empurra(m, s, 1.0)
        m.translate(960, 540)
        m.scale(z, z)
        m.translate(-960, -540)
        return m, 0.0, z
    K = K_DE[nv["n"]]
    cx, cy, _, _, _ = GEOS[nv["id"]](s, nv)
    if s < nv["t1"]:
        u = 0.0
        z = 1 + CREEP * ease(lt / dur)
        th = 0.0
        d = ss(0, 1.2, lt) * (1 - ss(dur - 1.6, dur, lt))
    else:
        u = ease((s - nv["t1"]) / (nv["zoom"][1] - nv["t1"]))
        z = (1 + CREEP) * (K / (1 + CREEP)) ** u
        th = ROT_ZOOM * math.sin(math.pi * u)
        d = 0.0
    ox, oy = cx - W / (2 * K), cy - H / (2 * K)
    fx, fy = ox * K / (K - 1), oy * K / (K - 1)
    m = cairo.Matrix()
    _empurra(m, s, d)
    m.translate(fx, fy)
    m.rotate(th)
    m.scale(z, z)
    m.translate(-fx, -fy)
    return m, u, z


# ================================================================== camadas de tela (HUD, legenda, PIP)
def blocos_legenda(f):
    blocos, atual = [], []
    for p in f["palavras"]:
        atual.append(p)
        txt = " ".join(x["w"] for x in atual)
        if len(atual) >= 5 or len(txt) > 24 or p["w"][-1] in ".,!?…:":
            blocos.append(atual)
            atual = []
    if atual:
        blocos.append(atual)
    return blocos


for _f in FALAS:
    _f["blocos"] = blocos_legenda(_f)


def legenda(ctx, s):
    f = next((f for f in FALAS if f["t0"] - 0.05 <= s <= f["t1"] + 0.35), None)
    if not f:
        return
    bl = f["blocos"]
    i = 0
    for k, b in enumerate(bl):
        if b[0]["t0"] - 0.05 <= s:
            i = k
    b = bl[i]
    pop = back_out((s - b[0]["t0"] + 0.05) / 0.18)
    tam = 66
    palavras = [p["w"].upper() for p in b]
    esp = 0.3 * tam
    larg = sum(largura_texto(ctx, w, tam) for w in palavras) + esp * (len(palavras) - 1)
    destaque = hexrgb(CORES_FALA.get(f["quem"], "#FFFFFF"))
    ctx.save()
    ctx.translate(960, 1000)
    ctx.scale(0.85 + 0.15 * pop, 0.85 + 0.15 * pop)
    x = -larg / 2
    for p, w in zip(b, palavras):
        falada = p["t0"] <= s
        atual = falada and (s < p["t1"] + 0.05 or p is b[-1])
        cor = destaque if atual else (1, 1, 1)
        ctx.save()
        lw = largura_texto(ctx, w, tam)
        if atual:
            ctx.translate(x + lw / 2, -tam * 0.35)
            ctx.scale(1.08, 1.08)
            ctx.translate(-(x + lw / 2), tam * 0.35)
        texto(ctx, w, x, 0, tam, cor, 12, anc="l")
        ctx.restore()
        x += lw + esp
    ctx.restore()


def intervalos_pip():
    ids_quarto = set(ROT.get("sem_pip", []))
    iv = []
    for f in FALAS:
        if f["quem"] != "A" or f["nivel"] in ids_quarto:
            continue
        a, b = f["t0"] - 0.55, f["t1"] + 0.6
        if iv and a - iv[-1][1] < 2.5:
            iv[-1][1] = b
        else:
            iv.append([a, b])
    return iv


PIP = intervalos_pip()


def pip(ctx, s):
    for a, b in PIP:
        if a <= s <= b + 0.5:
            k = back_out((s - a) / 0.55) * (1 - ease((s - b) / 0.45))
            break
    else:
        return
    if k <= 0.01:
        return
    cx, cy, R = 1700, 820, 180
    ctx.save()
    ctx.translate(cx + 260 * (1 - min(k, 1)), cy)
    ctx.scale(k, k)
    ctx.arc(0, 0, R, 0, TAU)
    ctx.save()
    ctx.clip()
    preencher(ctx, grad_radial(0, 0, R, [(0, "#FFC46B"), (1, "#E8632B")]))
    for i in range(14):                                       # raios girando devagar
        a = TAU * i / 14 + s * 0.25
        ctx.move_to(0, 0)
        ctx.arc(0, 0, R * 1.5, a, a + TAU / 28)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.12)
        ctx.fill()
    ctx.translate(0, 40)
    ctx.scale(0.5, 0.5)
    ctx.translate(-540, -760)
    desenhar_aranhudo(ctx, "A", s)
    ctx.restore()
    ctx.arc(0, 0, R, 0, TAU)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(18)
    ctx.stroke()
    ctx.arc(0, 0, R, 0, TAU)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(8)
    ctx.stroke()
    ret_arredondado(ctx, -110, -R - 26, 220, 50, 25)
    ctx.set_source_rgb(*hexrgb("#D7262E"))
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.arc(-78, -R - 1, 9, 0, TAU)
    ctx.set_source_rgba(1, 1, 1, 0.55 + 0.45 * math.sin(TAU * s / 1.2))
    ctx.fill()
    texto(ctx, "AO VIVO", 12, -R + 13, 38, (1, 1, 1), 0)
    ctx.restore()


def titulo_nivel(ctx, s, nv):
    t0 = nv["t0"] + (0.2 if nv["n"] == 0 else 0.15)
    t1 = t0 + 4.8
    if not (t0 <= s <= t1 + 0.6):
        return
    k_in = back_out((s - t0) / 0.6)
    k_out = ease((s - t1) / 0.5)
    if nv["n"] == 0:
        sup, nome = ROT.get("abertura", ["UM DOCUMENTÁRIO", ROT["titulo"].upper()])
    else:
        sup, nome = nv.get("sup") or f"NÍVEL {nv['n']}", nv["nome"]
    w = max(largura_texto(ctx, nome, 66), largura_texto(ctx, sup, 40)) + 70
    ctx.save()
    ctx.translate(-w * (1 - k_in) - w * k_out, 0)
    ret_arredondado(ctx, 40, 44, w, 140, 18)
    ctx.set_source_rgba(0.05, 0.03, 0.03, 0.62)
    ctx.fill()
    ctx.rectangle(40, 60, 12, 108)
    ctx.set_source_rgb(*hexrgb("#D7262E"))
    ctx.fill()
    texto(ctx, sup, 76, 100, 40, hexrgb("#FED643"), 0, anc="l")
    texto(ctx, nome, 76, 162, 66, (1, 1, 1), 0, anc="l")
    ctx.restore()


def fmt_zoom(M):
    if M < 10:
        return f"×{M:.1f}".replace(".", ",")
    if M < 1000:
        return f"×{M:.0f}"
    nomes = [(1e3, "mil", "mil"), (1e6, "milhão", "milhões"), (1e9, "bilhão", "bilhões"),
             (1e12, "trilhão", "trilhões"), (1e15, "quatrilhão", "quatrilhões"),
             (1e18, "quintilhão", "quintilhões"), (1e21, "sextilhão", "sextilhões"),
             (1e24, "septilhão", "septilhões"), (1e27, "octilhão", "octilhões"), (1e30, "nonilhão", "nonilhões"),
             (1e33, "decilhão", "decilhões")]
    base, sing, plur = [n for n in nomes if M >= n[0]][-1]
    v = M / base
    nome = sing if v < 2 and sing != "mil" else plur
    return (f"×{v:.1f} {nome}" if v < 10 else f"×{v:.0f} {nome}").replace(".", ",")


def hud_zoom(ctx, s, nv, z):
    M = ZOOM_ACUM[nv["n"]] * z
    ctx.save()
    ret_arredondado(ctx, W - 470, 44, 430, 126, 18)
    ctx.set_source_rgba(0.05, 0.03, 0.03, 0.55)
    ctx.fill()
    texto(ctx, "ZOOM", W - 440, 92, 36, hexrgb("#FED643"), 0, anc="l")
    texto(ctx, fmt_zoom(M), W - 440, 150, 54, (1, 1, 1), 0, anc="l")
    n_tot = len(NIVEIS)
    for i in range(n_tot):                                    # profundidade: bolinhas dos níveis
        x = W - 230 + i * 17
        atual = i == nv["n"]
        ctx.arc(x, 82, 7 if atual else 5, 0, TAU)
        ctx.set_source_rgba(*(hexrgb("#D7262E") if i <= nv["n"] else (1, 1, 1)), 1 if i <= nv["n"] else 0.35)
        ctx.fill()
    ctx.restore()


def cartao_final(ctx, s):
    c0, c1 = TL["cartao_fim"]
    a = ss(c0, c0 + 0.7, s)
    ctx.save()
    ctx.push_group()
    preencher(ctx, grad_radial(960, 540, 1100, [(0, "#4A1418"), (0.7, "#140607"), (1, "#050202")]))
    for i in range(16):
        ang = TAU * i / 16 + s * 0.15
        ctx.move_to(960, 420)
        ctx.arc(960, 420, 1500, ang, ang + TAU / 32)
        ctx.close_path()
        ctx.set_source_rgba(1, 0.4, 0.3, 0.05)
        ctx.fill()
    kc = back_out((s - c0 - 0.3) / 0.7)
    ctx.save()
    ctx.translate(960, 380 + 12 * math.sin(TAU * s / 2.4))
    ctx.scale(0.62 * kc, 0.62 * kc)
    ctx.translate(-540, -760)
    p, tau = pose_aranhudo(s, humor=False, falando=False)
    p["olho_d"] = 0.15
    p["sorriso"] = 1.0
    p["lingua"] = 1.0
    p["olhar_mao"] = 0.0
    p["alvo_local"] = (0, 0)
    GM.cabeca(ctx, "A", tau, p)
    ctx.restore()
    kt = back_out((s - c0 - 0.6) / 0.6)
    ctx.save()
    ctx.translate(960, 800)
    ctx.scale(kt, kt)
    tit, sub = ROT.get("cartao", ["HOMEM-ARANHUDO", "INSCREVA-SE PRA DESCER MAIS FUNDO"])
    texto(ctx, tit, 0, 0, 150, hexrgb("#D7262E"), 16, hexrgb("#FED643"))
    ctx.restore()
    texto(ctx, sub, 960, 920, 60, (1, 1, 1), 9,
          alpha=ss(c0 + 1.0, c0 + 1.6, s))
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()


# ================================================================== render
def render_tempo(ctx, s):
    """Desenha o mundo no tempo s (sem as camadas de tela)."""
    nv = nivel_em(s)
    if nv is None:                                            # cartão final por cima do último mundo
        ult = NIVEIS[-1]
        if ult["zoom"]:
            alvo = NIVEIS[PROXIMO[ult["n"]]]
            MUNDOS[alvo["id"]](ctx, s, alvo, 1, 0.0)
        else:
            m, _, _ = camera(ult["t1"] - 1e-3, ult)
            ctx.save()
            ctx.transform(m)
            MUNDOS[ult["id"]](ctx, s, ult, 0, 0.0)
            ctx.restore()
        return None, 1.0
    m, u, z = camera(s, nv)
    ctx.save()
    ctx.transform(m)
    MUNDOS[nv["id"]](ctx, s, nv, 0, u)
    ctx.restore()
    return nv, z


def render_frame(surface, frame):
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    s = frame / FPS
    ctx.set_operator(cairo.OPERATOR_SOURCE)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    nv = nivel_em(s)
    em_zoom = nv is not None and nv["zoom"] is not None and s >= nv["t1"]
    n = SUB if em_zoom else 1
    z_meio = 1.0
    for k in range(n):
        t = s + ((k - (n - 1) / 2) / n * BLUR / FPS if n > 1 else 0.0)
        if em_zoom:
            t = clamp(t, nv["t1"], nv["zoom"][1] - 1e-4)
        ctx.save()
        ctx.push_group()
        nv_k, z = render_tempo(ctx, t)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1.0 / (k + 1))                  # média progressiva = motion blur
        ctx.restore()
        if k == n // 2:
            z_meio = z
    if nv is None:
        cartao_final(ctx, s)
        return
    titulo_nivel(ctx, s, nv)
    if hasattr(EPM, "HUD"):                                  # HUD próprio do episódio (ex.: paixômetro)
        EPM.HUD(ctx, s, nv, z_meio)
    elif ROT.get("hud", "zoom") == "zoom":
        hud_zoom(ctx, s, nv, z_meio)
    pip(ctx, s)
    legenda(ctx, s)


def render_trecho(args):
    f0, f1, saida = args
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", saida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        render_frame(surf, f)
        surf.flush()
        proc.stdin.write(bytes(surf.get_data()))
        if (f - f0) % 240 == 0:
            print(f"  [{saida[-12:]}] frame {f}/{f1}", flush=True)
    proc.stdin.close()
    proc.wait()
    return saida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--saida", default=str(EP / "video.mp4"))
    ap.add_argument("--previa", default=None, help="tempos em segundos separados por vírgula: salva PNGs e sai")
    ap.add_argument("--processos", type=int, default=4)
    ap.add_argument("--de", type=float, default=0.0)
    ap.add_argument("--ate", type=float, default=None)
    ap.add_argument("--pasta_tmp", default=str(EP / "_partes"))
    ap.add_argument("--sem_audio", action="store_true")
    ap.add_argument("--pasta_previa", default=".")
    args = ap.parse_args()
    print("K de cada nível:", {NIVEIS[i]["id"]: round(k, 1) for i, k in K_DE.items()})
    if args.previa:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        for t in [float(x) for x in args.previa.split(",")]:
            render_frame(surf, int(round(t * FPS)))
            nome = str(Path(args.pasta_previa) / f"previa_{t:07.2f}.png")
            surf.write_to_png(nome)
            print("ok", nome)
        return
    f0 = int(round(args.de * FPS))
    f1 = TL["n_frames"] if args.ate is None else int(round(args.ate * FPS))
    pasta = Path(args.pasta_tmp)
    pasta.mkdir(parents=True, exist_ok=True)
    n = max(1, args.processos * 3)
    cortes = [f0 + (f1 - f0) * i // n for i in range(n + 1)]
    tarefas = [(cortes[i], cortes[i + 1], str(pasta / f"parte_{i:03d}.mp4")) for i in range(n)]
    with Pool(args.processos) as pool:
        partes = pool.map(render_trecho, tarefas, chunksize=1)
    lista = pasta / "lista.txt"
    lista.write_text("".join(f"file '{Path(p).resolve()}'\n" for p in partes))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista)]
    if not args.sem_audio:
        cmd += ["-ss", f"{args.de:.3f}", "-i", str(EP / "trilha.wav"), "-map", "0:v", "-map", "1:a",
                "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", args.saida]
    subprocess.run(cmd, check=True)
    for p in partes:
        Path(p).unlink()
    lista.unlink()
    print("OK:", args.saida)


if __name__ == "__main__":
    main()


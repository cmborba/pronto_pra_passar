#!/usr/bin/env python3
"""Viagem ao centro do Homem-Aranhudo: vídeo longo 16:9 (1920x1080, 24 fps), todo em vetor (pycairo).

Usa o motor e o personagem da meleca infinita (../meleca_infinita/gerar_meleca.py) e as regras de
movimento do banco (banco.json -> estilo_movimento): tudo em curvas e ondas, ease-in-out senoidal,
molas amortecidas, zoom exponencial com espiral que volta a 0° e motion blur de sub-amostras.

Estrutura: 11 "mundos" encaixados. Cada mundo tem um portal (narina, meleca, núcleo, ...). No fim de
cada nível a câmera mergulha no portal (escala K^u em torno do ponto fixo) e o mundo seguinte, que já
estava desenhado lá dentro em miniatura, vira o mundo de fora sem costura.

    python3 montar_timeline.py                 # antes: falas -> timeline.json + trilha.wav
    python3 gerar_viagem.py --previa 10,60,130 # PNGs de conferência (tempos em segundos)
    python3 gerar_viagem.py --saida viagem.mp4 [--processos 4] [--de 0 --ate 30]
"""
import argparse
import json
import math
import re
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import cairo

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "meleca_infinita"))
import gerar_meleca as GM  # noqa: E402
from gerar_meleca import (TAU, blob_pts, caminho_suave, clamp, contorno, ease, hexrgb, lerp,  # noqa: E402
                          mola, radial, ss)

W, H, FPS = 1920, 1080, 24
SUB = 5                 # sub-amostras de motion blur no zoom
BLUR = 0.5
ROT_ZOOM = math.radians(12)
CREEP = 0.06            # a câmera se aproxima devagar do portal durante o nível (6%)
FONTE = "Bangers"
PRETO = (0.07, 0.04, 0.03)

TL = json.loads((AQUI / "timeline.json").read_text(encoding="utf-8"))
ROT = json.loads((AQUI / "roteiro.json").read_text(encoding="utf-8"))
NIVEIS = TL["niveis"]
EV = TL["eventos"]
BOCA = TL["boca_A"]
FALAS = TL["falas"]
for _f in FALAS:
    _txt = next(n for n in ROT["niveis"] if n["id"] == _f["nivel"])["falas"][_f["i"]][1]
    _m = re.match(r"\s*\[(\w+)\]", _txt)
    _f["humor"] = _m.group(1) if _m else "neutro"
    _f["t1"] = _f["palavras"][-1]["t1"] if _f["palavras"] else _f["t0"] + _f["dur"]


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
def boca_em(s):
    f = s * FPS
    i = int(math.floor(f))
    a = BOCA[min(max(i, 0), len(BOCA) - 1)]
    b = BOCA[min(max(i + 1, 0), len(BOCA) - 1)]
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
}


def humor_em(s):
    """Mistura suave (fusão) entre a expressão neutra e a da fala do Aranhudo."""
    base = list(EXPR["neutro"])
    alvo, peso = None, 0.0
    for f in FALAS:
        if f["quem"] != "A":
            continue
        w = ss(f["t0"] - 0.35, f["t0"] + 0.15, s) * (1 - ss(f["t1"] + 0.3, f["t1"] + 0.9, s))
        if w > peso:
            alvo, peso = EXPR.get(f["humor"], EXPR["neutro"]), w
    if alvo is None:
        return base, 0.0
    out = []
    for i in range(5):
        out.append(lerp(base[i], alvo[i], peso))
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
    piscada = 1 - 0.9 * math.exp(-((s % 4.3) - 4.15) ** 2 / 0.003)       # piscar = curva gaussiana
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
SQ = 0.56
XF_Q = cairo.Matrix()
XF_Q.translate(960 - 540 * SQ, 470 - 760 * SQ)
XF_Q.scale(SQ, SQ)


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


def narina_geo(p):
    cab = GM.cabeca_xf(p)
    nar = cairo.Matrix()
    nar.translate(12, 78)
    nar.scale(p["nariz"], p["nariz"])
    tot = nar.multiply(cab).multiply(XF_Q)
    cx, cy = tot.transform_point(-16, 15)
    rx = (11 + 4 * p["dig"]) * p["nariz"] * SQ
    ang = math.atan2(tot.yx, tot.xx)
    return (cx, cy, rx * 0.92, rx * 0.62 * 0.92, ang)


def meleca_geo(p, t_mao):
    MAO["tau"] = t_mao
    info = GM.meleca_info(t_mao, p)
    MAO["tau"] = None
    c = XF_Q.transform_point(*info["c"])
    r = max(info["r"], 1) * SQ * 0.72
    return (c[0], c[1], r, r * 0.92, 0.0)


def t_mao_final(s, nv):
    if nv["id"] != "quarto_fim":
        return 0.0
    return clamp((s - nv["cutuca"]) * 26, 0, 92)


def calma_quarto(s, nv):
    return ss(nv["t1"] - 1.2, nv["t1"] + 0.6, s)


def pose_quarto(s, nv):
    t_m = t_mao_final(s, nv)
    p, _ = pose_aranhudo(s, t_m, calma_quarto(s, nv))
    if nv["id"] == "quarto":           # o nariz coça no fim do nível 0 (mola amortecida)
        tc = FALAS_POR_ID["quarto_5_A"]["t1"] - 0.6
        p["nariz"] *= 1 + 0.10 * mola(s - tc, 2.6, 1.6) + 0.06 * ss(tc, tc + 1.5, s)
    return p, t_m


def geo_quarto(s, nv):
    p, t_m = pose_quarto(s, nv)
    if nv["id"] == "quarto_fim":
        return meleca_geo(p, max(t_m, 92))
    return narina_geo(p)


def mundo_quarto(ctx, s, nv, prof, u):
    cenario_quarto(ctx, s)
    p, t_m = pose_quarto(s, nv)
    ctx.save()
    ctx.transform(XF_Q)
    desenhar_aranhudo(ctx, "A", s, t_m, p=p)
    ctx.restore()
    abrir_portal(ctx, s, nv, prof, u, geo_quarto(s, nv))
    vinheta(ctx, forca=0.45)


# ================================================================== N1: caverna nasal
def pelo(ctx, base, direc, L, w0, curva, cor="#2E1A12"):
    bx, by = base
    dx, dy = direc
    px, py = -dy, dx
    p0 = (bx, by)
    p1 = (bx + dx * L * 0.35 + px * curva * L * 0.15, by + dy * L * 0.35 + py * curva * L * 0.15)
    p2 = (bx + dx * L * 0.7 + px * curva * L * 0.5, by + dy * L * 0.7 + py * curva * L * 0.5)
    p3 = (bx + dx * L + px * curva * L * 0.85, by + dy * L + py * curva * L * 0.85)
    pts, nrm = [], []
    n = 18
    for i in range(n + 1):
        t = i / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t * t
        d = t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    for i in range(n + 1):
        q0, q1 = pts[max(i - 1, 0)], pts[min(i + 1, n)]
        tx, ty = q1[0] - q0[0], q1[1] - q0[1]
        m = math.hypot(tx, ty) or 1
        nrm.append((-ty / m, tx / m))
    esq = [(x + nx * w0 * (1 - 0.85 * i / n) / 2, y + ny * w0 * (1 - 0.85 * i / n) / 2)
           for i, ((x, y), (nx, ny)) in enumerate(zip(pts, nrm))]
    dir_ = [(x - nx * w0 * (1 - 0.85 * i / n) / 2, y - ny * w0 * (1 - 0.85 * i / n) / 2)
            for i, ((x, y), (nx, ny)) in enumerate(zip(pts, nrm))]
    ctx.move_to(*esq[0])
    for q in esq[1:]:
        ctx.line_to(*q)
    for q in reversed(dir_):
        ctx.line_to(*q)
    ctx.close_path()
    ctx.set_source_rgb(*hexrgb(cor))
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.move_to(*pts[1])
    for q in pts[2:n - 3]:
        ctx.line_to(q[0] + nrm[0][0] * w0 * 0.15, q[1] + nrm[0][1] * w0 * 0.15)
    ctx.set_source_rgba(1, 0.8, 0.7, 0.18)
    ctx.set_line_width(max(2, w0 * 0.18))
    ctx.stroke()
    return pts


def melequinha(ctx, x, y, r, t, k=0):
    caminho_suave(ctx, blob_pts(x, y, r, r * 0.9, lambda a: 1 + 0.08 * math.sin(3 * a + t * 1.5 + k), 30))
    contorno(ctx, radial(x, y, r, "#D9F07A", "#9BC53D", "#4F7A1E"), max(3, r * 0.14))
    ctx.save()
    ctx.translate(x - r * 0.35, y - r * 0.4)
    ctx.rotate(-0.6)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, r * 0.22, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(1, 1, 1, 0.7)
    ctx.fill()


PORTAL_NARIZ = (1180, 800, 80)


def geo_nariz(s, nv):
    x, y, r = PORTAL_NARIZ
    return (x, y, r * 0.72, r * 0.66, 0.0)


def mundo_nariz(ctx, s, nv, prof, u):
    resp = math.sin(TAU * s / 4.2)
    preencher(ctx, grad_radial(980, 540, 1300, [(0, "#B8435A"), (0.45, "#74203A"), (1, "#22060F")]))
    brilho(ctx, -150, 520, 900, "#FFC2CC", 0.30)
    # paredes de cima e de baixo, respirando
    for lado in (-1, 1):
        ctx.move_to(-300, 540 + lado * 1200)
        for x in range(-300, W + 320, 40):
            if lado < 0:
                y = 175 + 70 * math.sin(x / 260 + 0.6) + 22 * resp * math.sin(x / 420)
            else:
                y = 880 + 55 * math.sin(x / 300 + 2) - 18 * resp * math.sin(x / 380 + 1)
            ctx.line_to(x, y)
        ctx.line_to(W + 320, 540 + lado * 1200)
        ctx.close_path()
        cy = -100 if lado < 0 else 1200
        contorno(ctx, grad_radial(960, cy, 1100, [(0, "#E07384"), (0.6, "#A8344A"), (1, "#5E1424")]), 10)
        ctx.set_source_rgba(1, 1, 1, 0.22)                 # brilho molhado
        ctx.set_line_width(7)
        for k in range(6):
            x0 = 120 + k * 330
            yb = (175 + 70 * math.sin(x0 / 260 + 0.6)) if lado < 0 else (880 + 55 * math.sin(x0 / 300 + 2))
            ctx.move_to(x0, yb - lado * 28)
            ctx.curve_to(x0 + 40, yb - lado * 36, x0 + 90, yb - lado * 34, x0 + 120, yb - lado * 24)
            ctx.stroke()
    # gotículas indo e voltando com a respiração
    for i in range(30):
        x = (rnd(i) * (W + 200) + 60 * resp + 25 * math.sin(s * 0.7 + i)) % (W + 200) - 100
        y = 260 + rnd(i, 1) * 560 + 30 * math.sin(s * 0.5 + i * 2)
        ctx.arc(x, y, 2 + rnd(i, 2) * 5, 0, TAU)
        ctx.set_source_rgba(1, 0.85, 0.9, 0.18)
        ctx.fill()
    # floresta de pelos balançando em onda
    pelos = []
    for i in range(17):
        de_baixo = i % 2 == 0
        x = -60 + i * 125 + rnd(i) * 50
        if de_baixo:
            base = (x, 900 + 55 * math.sin(x / 300 + 2) + 10)
            direc = (0.15 * (rnd(i, 4) - 0.5), -1)
            L = 330 + rnd(i, 1) * 260
        else:
            base = (x, 160 + 70 * math.sin(x / 260 + 0.6) - 10)
            direc = (0.15 * (rnd(i, 4) - 0.5), 1)
            L = 220 + rnd(i, 1) * 200
        curva = 0.35 * math.sin(TAU * s / 4.2 + i * 0.35) + 0.12 * math.sin(TAU * s / 2.3 + i)
        pelos.append((base, direc, L, 26 + rnd(i, 2) * 22, curva, i))
    for base, direc, L, w0, curva, i in pelos:
        pts = pelo(ctx, base, direc, L, w0, curva)
        if i % 3 == 1:
            q = pts[int(len(pts) * 0.55)]
            melequinha(ctx, q[0] + 8, q[1], 20 + rnd(i, 5) * 14, s, i)
    # a meleca-portal, parada no chão
    x, y, r = PORTAL_NARIZ
    caminho_suave(ctx, blob_pts(x, y, r, r * 0.92,
                                lambda a: 1 + 0.06 * math.sin(3 * a + s * 1.2) + 0.03 * math.sin(5 * a - s), 48))
    contorno(ctx, radial(x, y, r, "#E6F78C", "#9BC53D", "#4F7A1E"), 9)
    abrir_portal(ctx, s, nv, prof, u, geo_nariz(s, nv))
    ctx.save()
    ctx.translate(x - r * 0.35, y - r * 0.42)
    ctx.rotate(-0.6)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, r * 0.22, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(1, 1, 1, 0.7 * (1 - ss(0, 0.3, u)))
    ctx.fill()
    vinheta(ctx, forca=0.6)


# ================================================================== N2: dentro da meleca
PORTAL_MELECA = (1010, 620, 58)


def geo_meleca(s, nv):
    x, y, r = PORTAL_MELECA
    return (x, y, r * 0.82, r * 0.82, 0.0)


def salgadinho(ctx, x, y, ang):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    pts = [(-150, 30), (-90, -40), (-10, 10), (60, -50), (140, -10)]
    for w, c in ((92, PRETO), (76, hexrgb("#F08A24"))):
        ctx.move_to(*pts[0])
        ctx.curve_to(*pts[1], *pts[2], *pts[2])
        ctx.curve_to(*pts[3], *pts[3], *pts[4])
        ctx.set_line_width(w)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(*c)
        ctx.stroke()
    for i in range(14):
        ctx.arc(-140 + i * 21, -10 + 26 * math.sin(i * 1.7), 5 + (i % 3) * 2, 0, TAU)
        ctx.set_source_rgba(0.75, 0.32, 0.05, 0.6)
        ctx.fill()
    ctx.restore()


def tampinha(ctx, x, y, ang):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ret_arredondado(ctx, -48, -110, 96, 220, 40)
    g = cairo.LinearGradient(-48, 0, 48, 0)
    g.add_color_stop_rgb(0, *hexrgb("#5E9BFF"))
    g.add_color_stop_rgb(0.5, *hexrgb("#2F6FD8"))
    g.add_color_stop_rgb(1, *hexrgb("#1A3F8C"))
    contorno(ctx, g, 8)
    ret_arredondado(ctx, 30, -100, 26, 170, 12)
    contorno(ctx, (0.75, 0.82, 0.95), 6)
    ctx.rectangle(-48, -40, 96, 14)
    ctx.set_source_rgba(0, 0, 0, 0.25)
    ctx.fill()
    ctx.restore()


def mundo_meleca(ctx, s, nv, prof, u):
    x0, y0, r0 = PORTAL_MELECA
    preencher(ctx, grad_radial(x0, y0, 1350, [(0, "#F2FBB8"), (0.22, "#B9DC57"), (0.55, "#7DAB2E"),
                                              (0.85, "#3B6614"), (1, "#1B330A")]))
    ctx.set_line_width(14)                                   # cáusticas ondulando
    for k in range(8):
        ctx.move_to(-100, 0)
        for x in range(-100, W + 120, 30):
            ctx.line_to(x, 80 + k * 135 + 32 * math.sin(x / 170 + s * 0.8 + k) + 18 * math.sin(x / 90 - s * 0.5))
        ctx.set_source_rgba(1, 1, 0.85, 0.07)
        ctx.stroke()
    for i in range(30):                                      # bolhas subindo em onda
        r = 7 + rnd(i, 1) * 22
        x = rnd(i) * W + 30 * math.sin(s * 0.8 + i)
        y = (rnd(i, 2) * (H + 300) - s * (18 + 30 * rnd(i, 3))) % (H + 300) - 150
        ctx.arc(x, y, r, 0, TAU)
        ctx.set_source_rgba(1, 1, 0.9, 0.12)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 0.9, 0.4)
        ctx.set_line_width(3)
        ctx.stroke()
        ctx.arc(x - r * 0.35, y - r * 0.35, r * 0.2, 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.6)
        ctx.fill()
    # fio de cabelo que não é dele
    ctx.move_to(-150, 980)
    ctx.curve_to(300, 700 + 40 * math.sin(s * 0.6), 700, 1080, 1000 + 30 * math.sin(s * 0.5), 860)
    ctx.curve_to(1200, 780, 1400, 1000, 1500, 960)
    ctx.set_source_rgb(*hexrgb("#E8C14A"))
    ctx.set_line_width(12)
    ctx.stroke()
    salgadinho(ctx, 420, 330 + 18 * math.sin(TAU * s / 6), math.radians(-12 + 8 * math.sin(TAU * s / 7)))
    tx, ty = 1530, 380 + 20 * math.sin(TAU * s / 5 + 1)
    tampinha(ctx, tx, ty, math.radians(18 + 10 * math.sin(TAU * s / 6.5)))
    for k in range(2):                                       # pulso quando ele reconhece a tampinha
        f = (s - EV["tampinha_grito"] - k * 0.35) / 1.2
        if 0 < f < 1:
            ctx.arc(tx, ty, 140 + 160 * ease(f), 0, TAU)
            ctx.set_source_rgba(1, 0.92, 0.3, 0.7 * (1 - f))
            ctx.set_line_width(12)
            ctx.stroke()
    # a colônia brilhando lá no fundo (portal)
    acende = 0.55 + 0.45 * ss(EV["brilho"] - 0.3, EV["brilho"] + 1.2, s)
    brilho(ctx, x0, y0, 260, "#FFF6A0", 0.55 * acende * (0.85 + 0.15 * math.sin(TAU * s / 1.6)))
    caminho_suave(ctx, blob_pts(x0, y0, r0, r0, lambda a: 1 + 0.05 * math.sin(4 * a + s), 40))
    contorno(ctx, radial(x0, y0, r0, "#FFFDE0", "#D5F08A", "#7FB43A"), 6)
    abrir_portal(ctx, s, nv, prof, u, geo_meleca(s, nv))
    for i in range(12):
        a = TAU * i / 12 + s * 0.4
        rr = r0 + 26 + 6 * math.sin(s * 2 + i)
        ctx.arc(x0 + rr * math.cos(a), y0 + rr * math.sin(a), 8, 0, TAU)
        ctx.set_source_rgba(0.37, 0.76, 0.52, 0.9 * (1 - ss(0, 0.4, u)))
        ctx.fill()
    etiqueta(ctx, "SALGADINHO (1998)", 430, 500, EV["salgadinho"], s)
    etiqueta(ctx, "CABELO (NÃO É DELE)", 560, 900, EV["cabelo"], s, ang=0.04)
    etiqueta(ctx, "TAMPINHA (SUMIDA HÁ 2 ANOS)", 1430, 175, EV["tampinha"], s)
    vinheta(ctx, forca=0.5)


# ================================================================== N3: Aranhópolis
CIDADE_FRENTE = (960, 1085, 0.30)
ORG = (640, 1560)


def xf_bacteria(x, y, esc, espelho=False):
    m = cairo.Matrix()
    m.translate(x, y)
    m.scale(-esc if espelho else esc, esc)
    m.translate(-540, -2120)
    return m


def pose_bacteria(s, i, cutuca_t):
    fase = i * 37.0
    if cutuca_t is None:
        t_m = 0.0
    else:
        t_m = clamp((s - cutuca_t - (i % 5) * 0.22) * 26, 0, 92)
    p, tau = pose_aranhudo(s, t_m, 0.0, falando=False, fase=fase, humor=False)
    p["sorriso"] = lerp(p["sorriso"], 1.0, 0.5) if t_m == 0 else p["sorriso"]
    return p, t_m


def geo_cidade(s, nv):
    x, y, esc = CIDADE_FRENTE
    p, _ = pose_bacteria(s, 0, EV["cutucam"])
    tau = 200 + s * FPS
    m = cairo.Matrix()
    m.translate(540, 1950)
    m.rotate(p["sway"])
    m.scale(1, p["respira"])
    m.translate(-540, -1950)
    ox, oy = ORG[0], ORG[1] + 8 * math.sin(tau * 0.2 + ORG[0])
    tot = m.multiply(xf_bacteria(x, y, esc))
    cx, cy = tot.transform_point(ox, oy)
    r = 22 * esc * 0.82
    return (cx, cy, r, r * 0.8, 0.0)


def predio(ctx, x, base, w, h, cor, s, i):
    pts = [(x - w / 2, base), (x - w / 2 - 6, base - h * 0.5), (x - w * 0.42, base - h * 0.92),
           (x, base - h - 10 * math.sin(s * 0.6 + i)), (x + w * 0.42, base - h * 0.92),
           (x + w / 2 + 6, base - h * 0.5), (x + w / 2, base)]
    caminho_suave(ctx, pts)
    contorno(ctx, hexrgb(cor), 7)
    for r_ in range(int(h // 70)):
        for c_ in (-1, 1):
            if rnd(i * 13 + r_ * 2 + c_) > 0.3:
                ctx.arc(x + c_ * w * 0.2, base - 50 - r_ * 66, 14, 0, TAU)
                ctx.set_source_rgba(1, 0.9, 0.5, 0.65 + 0.3 * math.sin(s * 1.3 + i + r_))
                ctx.fill_preserve()
                ctx.set_source_rgb(*PRETO)
                ctx.set_line_width(4)
                ctx.stroke()


def mundo_cidade(ctx, s, nv, prof, u):
    preencher(ctx, grad_radial(960, 460, 1250, [(0, "#58AE8C"), (0.6, "#1D4A3B"), (1, "#0A1C16")]))
    for i in range(14):                                      # células flutuando no céu
        x = rnd(i) * W + 40 * math.sin(TAU * s / 11 + i)
        y = rnd(i, 1) * 420 + 30 * math.cos(TAU * s / 9 + i)
        r = 20 + rnd(i, 2) * 40
        caminho_suave(ctx, blob_pts(x, y, r, r * 0.8, lambda a, i=i: 1 + 0.08 * math.sin(3 * a + s * 0.8 + i)))
        ctx.set_source_rgba(0.6, 1, 0.8, 0.10)
        ctx.fill()
    for i, (x, w, h, cor) in enumerate([(90, 150, 300, "#8FD3A0"), (260, 130, 410, "#C7E89A"),
                                        (430, 170, 250, "#7CC6B0"), (640, 140, 360, "#A9DDB0"),
                                        (1290, 160, 330, "#C7E89A"), (1470, 130, 430, "#8FD3A0"),
                                        (1650, 180, 280, "#7CC6B0"), (1840, 150, 380, "#A9DDB0")]):
        predio(ctx, x, 800, w, h, cor, s, i)
    # letreiro da cidade
    ctx.save()
    ctx.translate(1000, 300 + 8 * math.sin(TAU * s / 5))
    ctx.rotate(math.radians(-3 + 1.5 * math.sin(TAU * s / 6)))
    for px in (-170, 170):
        ctx.rectangle(px - 8, 40, 16, 420)
        ctx.set_source_rgb(*hexrgb("#5A3A28"))
        ctx.fill()
    ret_arredondado(ctx, -280, -70, 560, 130, 20)
    contorno(ctx, hexrgb("#FFF1C9"), 8)
    texto(ctx, "ARANHÓPOLIS", 0, 30, 84, hexrgb("#D7262E"), 6)
    ctx.restore()
    # chão
    ctx.move_to(-300, 800)
    for x in range(-300, W + 320, 40):
        ctx.line_to(x, 790 + 18 * math.sin(x / 210 + 1))
    ctx.line_to(W + 300, 3000)
    ctx.line_to(-300, 3000)
    ctx.close_path()
    g = cairo.LinearGradient(0, 780, 0, 1080)
    g.add_color_stop_rgb(0, *hexrgb("#2E7356"))
    g.add_color_stop_rgb(1, *hexrgb("#14382A"))
    contorno(ctx, g, 8)
    ev = EV["cutucam"]
    turma = [(150, 815, 0.085, False), (430, 812, 0.085, True), (700, 818, 0.085, False),
             (1230, 816, 0.085, True), (1530, 812, 0.085, False), (1800, 818, 0.085, True),
             (300, 905, 0.13, True), (640, 915, 0.13, False), (1300, 915, 0.13, True), (1640, 905, 0.13, False)]
    for i, (x, y, esc, esp) in enumerate(turma, start=1):
        p, t_m = pose_bacteria(s, i, ev)
        ctx.save()
        ctx.transform(xf_bacteria(x, y, esc, esp))
        desenhar_aranhudo(ctx, "B", s, t_m, p=p, fase=i * 37.0)
        ctx.restore()
    x, y, esc = CIDADE_FRENTE
    p, t_m = pose_bacteria(s, 0, ev)
    ctx.save()
    ctx.transform(xf_bacteria(x, y, esc))
    desenhar_aranhudo(ctx, "B", s, t_m, p=p)
    ctx.restore()
    geo = geo_cidade(s, nv)
    acende = ss(nv["t1"] - 2.5, nv["t1"], s)                 # a organela brilha: é para lá que vamos
    if acende > 0:
        brilho(ctx, geo[0], geo[1], 60, "#FFF6A0", 0.7 * acende)
    abrir_portal(ctx, s, nv, prof, u, geo)
    etiqueta(ctx, "MESMA CARA", 1500, 560, EV["mesma_cara"], s, 40, "#D7262E", "#FFFFFF")
    vinheta(ctx, forca=0.5)


# ================================================================== N4: célula
NUCLEOLO = (900, 520, 78)


def geo_celula(s, nv):
    x, y, r = NUCLEOLO
    return (x, y, r * 0.8, r * 0.8, 0.0)


def mitocondria(ctx, x, y, ang, s, i, dormindo, greve):
    resp = 1 + 0.045 * math.sin(TAU * s / 3.2 + i)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(resp, resp)
    # alça da pochete
    ctx.move_to(-190, 10)
    ctx.curve_to(-140, 70 + 10 * math.sin(s + i), 140, 70 + 10 * math.sin(s + i + 1), 190, 10)
    ctx.set_source_rgb(*hexrgb("#4A3326"))
    ctx.set_line_width(14)
    ctx.stroke()
    caminho_suave(ctx, blob_pts(0, 0, 125, 62, lambda a: 1 + 0.05 * math.sin(2 * a + s * 0.7 + i), 40))
    contorno(ctx, radial(0, 0, 130, "#FFD199", "#F3A65A", "#B9621F"), 8)
    ctx.move_to(-95, 0)                                      # cristas em onda
    for k in range(40):
        xx = -95 + k * 4.8
        ctx.line_to(xx, 22 * math.sin(xx / 9 + s * 1.5) * math.sin(math.pi * k / 39))
    ctx.set_source_rgba(0.55, 0.27, 0.08, 0.7)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.set_dash([10, 8])                                    # zíper
    ctx.move_to(-100, -36)
    ctx.curve_to(-40, -54, 40, -54, 100, -36)
    ctx.set_source_rgb(*hexrgb("#7A4A22"))
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.set_dash([])
    for lado in (-1, 1):                                     # olhos fechados
        ctx.arc(lado * 34, -8, 15, 0.2, math.pi - 0.2)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(5)
        ctx.stroke()
    ab = 6 + 5 * (0.5 + 0.5 * math.sin(TAU * s / 3.2 + i))
    ctx.arc(0, 24, ab, 0, TAU)
    ctx.set_source_rgb(*hexrgb("#5A1E12"))
    ctx.fill()
    ctx.restore()
    if dormindo > 0:                                         # Zzz subindo em onda
        for k in range(3):
            f = (s * 0.45 + k / 3 + i * 0.17) % 1
            zx = x + 60 + 28 * math.sin(TAU * f + i)
            zy = y - 70 - 170 * f
            texto(ctx, "Z", zx, zy, 34 + 34 * f, (1, 1, 1), 5, PRETO, alpha=dormindo * math.sin(math.pi * f))
    if greve is not None:
        k = back_out((s - greve) / 0.5)
        if s > greve:
            ctx.save()
            ctx.translate(x + 120, y - 60)
            ctx.rotate(0.12 + 0.06 * math.sin(TAU * s / 1.8))
            ctx.scale(k, k)
            ctx.rectangle(-7, -20, 14, 190)
            ctx.set_source_rgb(*hexrgb("#7A4E32"))
            ctx.fill()
            ret_arredondado(ctx, -110, -130, 220, 110, 10)
            contorno(ctx, (1, 1, 1), 6)
            texto(ctx, "GREVE!", 0, -50, 62, hexrgb("#D7262E"), 0)
            ctx.restore()


def mundo_celula(ctx, s, nv, prof, u):
    preencher(ctx, grad_radial(900, 520, 1250, [(0, "#FFF2F7"), (0.35, "#F4BCD3"), (0.72, "#D58DB4"),
                                                (1, "#7A3A6E")]))
    caminho_suave(ctx, blob_pts(960, 540, 1080, 700, lambda a: 1 + 0.025 * math.sin(5 * a + s * 0.5), 64))
    ctx.set_source_rgba(0.55, 0.22, 0.48, 0.75)
    ctx.set_line_width(70)
    ctx.stroke()
    for k in range(5):                                       # retículo em ondas
        ctx.move_to(1180, 300 + k * 70)
        for x in range(1180, 1900, 20):
            ctx.line_to(x, 300 + k * 70 + 24 * math.sin(x / 70 + s * 1.2 + k))
        ctx.set_source_rgba(0.75, 0.38, 0.6, 0.55)
        ctx.set_line_width(16)
        ctx.stroke()
        for x in range(1200, 1880, 60):
            ctx.arc(x, 300 + k * 70 + 24 * math.sin(x / 70 + s * 1.2 + k) - 16, 5, 0, TAU)
            ctx.set_source_rgba(0.5, 0.2, 0.45, 0.8)
            ctx.fill()
    for i in range(18):                                      # vesículas
        x = rnd(i) * W + 25 * math.sin(s * 0.5 + i)
        y = rnd(i, 1) * H + 25 * math.cos(s * 0.4 + i)
        ctx.arc(x, y, 8 + rnd(i, 2) * 16, 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.25)
        ctx.fill()
    # núcleo
    x, y, r = NUCLEOLO
    caminho_suave(ctx, blob_pts(x, y, 260, 235, lambda a: 1 + 0.03 * math.sin(3 * a + s * 0.6), 56))
    contorno(ctx, radial(x, y, 260, "#C9A6EE", "#8E5AC8", "#4F2A86"), 10)
    caminho_suave(ctx, blob_pts(x, y, 236, 212, lambda a: 1 + 0.03 * math.sin(3 * a + s * 0.6), 56))
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.set_line_width(4)
    ctx.stroke()
    for k in range(14):
        a = TAU * k / 14
        ctx.arc(x + 248 * math.cos(a), y + 224 * math.sin(a), 7, 0, TAU)
        ctx.set_source_rgba(1, 0.9, 1, 0.8)
        ctx.fill()
    ctx.set_line_width(5)
    for k in range(9):                                       # cromatina
        a0 = k * 0.7
        ctx.move_to(x + 150 * math.cos(a0), y + 130 * math.sin(a0))
        ctx.curve_to(x + 100 * math.cos(a0 + 0.8 + 0.1 * math.sin(s)), y + 120 * math.sin(a0 + 1),
                     x + 180 * math.cos(a0 + 1.5), y + 90 * math.sin(a0 + 1.4 + 0.1 * math.cos(s)),
                     x + 120 * math.cos(a0 + 2), y + 140 * math.sin(a0 + 2))
        ctx.set_source_rgba(0.3, 0.12, 0.5, 0.45)
        ctx.stroke()
    brilho(ctx, x, y, r * 1.8, "#E4C8FF", 0.4)
    caminho_suave(ctx, blob_pts(x, y, r, r, lambda a: 1 + 0.05 * math.sin(4 * a + s), 40))
    contorno(ctx, radial(x, y, r, "#6A3AA8", "#3A1A66", "#1E0B3A"), 6)
    abrir_portal(ctx, s, nv, prof, u, geo_celula(s, nv))
    dorm = ss(EV["dormem"] - 0.5, EV["dormem"] + 0.5, s)
    for i, (mx, my, a) in enumerate([(330, 260, -0.3), (360, 820, 0.25), (1430, 300, 0.2), (1520, 830, -0.2)]):
        mitocondria(ctx, mx, my, a, s, i, dorm, EV["greve"] if i == 1 else None)
    etiqueta(ctx, "NÚCLEO", 900, 830, EV["nucleo"], s)
    etiqueta(ctx, "MITOCÔNDRIAS", 360, 560, EV["mitocondrias"], s, ang=0.05)
    vinheta(ctx, forca=0.45)


# ================================================================== N5: DNA
DNA_Y = 590


def fase_dna(s, nv):
    a = nv["t1"] - 2.2
    return 0.9 * (s - nv["t0"]) - 0.9 * integra_ease(s, a, 1.7)


def geo_dna(s, nv):
    return (960, DNA_Y, 19, 19, 0.0)


def mundo_dna(ctx, s, nv, prof, u):
    preencher(ctx, grad_radial(960, 540, 1250, [(0, "#24477F"), (0.6, "#0D1B3A"), (1, "#040915")]))
    ctx.set_source_rgba(0.5, 0.7, 1, 0.06)
    ctx.set_line_width(2)
    for x in range(0, W + 1, 80):
        ctx.move_to(x, -100)
        ctx.line_to(x, H + 100)
    for y in range(0, H + 1, 80):
        ctx.move_to(-100, y)
        ctx.line_to(W + 100, y)
    ctx.stroke()
    sy = 540 + 480 * math.sin(TAU * s / 7)                    # varredura do scanner
    g = cairo.LinearGradient(0, sy - 60, 0, sy + 60)
    g.add_color_stop_rgba(0, 0.4, 0.8, 1, 0)
    g.add_color_stop_rgba(0.5, 0.4, 0.8, 1, 0.10)
    g.add_color_stop_rgba(1, 0.4, 0.8, 1, 0)
    ctx.rectangle(-200, sy - 60, W + 400, 120)
    ctx.set_source(g)
    ctx.fill()
    for i in range(40):
        ctx.arc(rnd(i) * W + 20 * math.sin(s * 0.3 + i), (rnd(i, 1) * H - s * 12 * (1 + rnd(i, 2))) % H, 2.5, 0, TAU)
        ctx.set_source_rgba(0.7, 0.85, 1, 0.3)
        ctx.fill()
    fi = fase_dna(s, nv)
    k = TAU / 560
    A = 165
    cores = [("#F6C343", "#57C27A"), ("#57C27A", "#F6C343"), ("#F2729B", "#8C7BE0"), ("#8C7BE0", "#F2729B")]

    def fita(prof_sinal):
        for fase_f, cor in ((0.0, "#E8394A"), (math.pi, "#3D8BFF")):
            for x in range(-120, W + 140, 10):
                a1, a2 = k * x + fi + fase_f, k * (x + 10) + fi + fase_f
                d = math.cos((a1 + a2) / 2)
                if (d >= 0) != prof_sinal:
                    continue
                ctx.move_to(x, DNA_Y + A * math.sin(a1))
                ctx.line_to(x + 10, DNA_Y + A * math.sin(a2))
                br = 0.55 + 0.45 * d
                c = hexrgb(cor)
                ctx.set_source_rgb(c[0] * br, c[1] * br, c[2] * br)
                ctx.set_line_width(30 + 12 * d)
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.stroke()

    fita(False)
    for j, x in enumerate(range(960 - 40 * 26, W + 100, 40)):     # degraus (pares de bases)
        y1 = DNA_Y + A * math.sin(k * x + fi)
        y2 = DNA_Y + A * math.sin(k * x + fi + math.pi)
        c1, c2 = cores[(j * 7 + j // 3) % 4]
        for (ya, yb, c) in ((y1, DNA_Y, c1), (DNA_Y, y2, c2)):
            ctx.move_to(x, ya)
            ctx.line_to(x, yb)
            ctx.set_source_rgb(*hexrgb(c))
            ctx.set_line_width(13)
            ctx.stroke()
    fita(True)
    GM.aranha_desenhada(ctx, 1560, DNA_Y, 0.32)
    # bolinha da ligação no centro (portal)
    brilho(ctx, 960, DNA_Y, 70, "#FFF6C0", 0.6)
    ctx.arc(960, DNA_Y, 24, 0, TAU)
    contorno(ctx, radial(960, DNA_Y, 24, "#FFFFFF", "#FFE58A", "#E0A030"), 5)
    abrir_portal(ctx, s, nv, prof, u, geo_dna(s, nv))
    # genes: colchete + carimbo
    for (x0, x1, nome, ev, carimbo) in ((60, 500, "GENE DA BARRIGA DE CHOPP", "gene1", "DOMINANTE"),
                                        (560, 980, "GENE DA PREGUIÇA", "gene2", "DOMINANTE"),
                                        (1030, 1450, "GENE DO HEROÍSMO", "gene3", None)):
        t = EV[ev]
        if s < t:
            continue
        k_in = ease((s - t) / 0.5)
        ctx.move_to(x0, 352)
        ctx.line_to(x0, 330)
        ctx.line_to(x0 + (x1 - x0) * k_in, 330)
        if k_in > 0.99:
            ctx.line_to(x1, 352)
        ctx.set_source_rgba(1, 1, 1, 0.9)
        ctx.set_line_width(6)
        ctx.stroke()
        texto(ctx, nome, (x0 + x1) / 2, 305, 42, (1, 1, 1), 7, alpha=k_in)
        if carimbo:
            kc = (s - t - 0.9) / 0.35
            if kc > 0:
                e = 1.6 - 0.6 * ease(kc)
                ctx.save()
                ctx.translate((x0 + x1) / 2, 850)
                ctx.rotate(-0.12)
                ctx.scale(e, e)
                w = largura_texto(ctx, carimbo, 70) + 40
                ret_arredondado(ctx, -w / 2, -62, w, 84, 10)
                ctx.set_source_rgba(0.85, 0.15, 0.2, min(1, kc))
                ctx.set_line_width(8)
                ctx.stroke()
                texto(ctx, carimbo, 0, 0, 70, hexrgb("#E8394A"), 0, alpha=min(1, kc))
                ctx.restore()
        else:
            kb = clamp((s - t - 0.6) / 0.4)
            cx = (x0 + x1) / 2
            ret_arredondado(ctx, cx - 190, 795, 380, 46, 12)
            ctx.set_source_rgba(0, 0, 0, 0.5 * kb)
            ctx.fill_preserve()
            ctx.set_source_rgba(1, 1, 1, kb)
            ctx.set_line_width(5)
            ctx.stroke()
            prog = 0.08 + 0.10 * (0.5 - 0.5 * math.cos(TAU * (s - t) / 2.6))   # vai e volta, nunca termina
            ret_arredondado(ctx, cx - 182, 803, 364 * prog, 30, 8)
            ctx.set_source_rgba(0.35, 0.9, 0.5, kb)
            ctx.fill()
            pts = "." * (1 + int((s * 2.5) % 3))
            texto(ctx, f"CARREGANDO{pts}", cx - 180, 885, 40, (1, 1, 1), 6, anc="l", alpha=kb)
            if s > EV["carregando"]:
                texto(ctx, "0,3%", cx + 182, 885, 40, hexrgb("#FED643"), 6, anc="r",
                      alpha=ease((s - EV["carregando"]) / 0.4))
    vinheta(ctx, forca=0.5)


# ================================================================== N6: átomo
NUCLEO_AT = [(55 * math.sqrt((k + 0.5) / 14) * math.cos(k * 2.4), 55 * math.sqrt((k + 0.5) / 14) * math.sin(k * 2.4))
             for k in range(14)]


def angulo_eletron(s, i):
    e = EV["chinelo"]
    w0, w1 = 5.5 + i * 0.6, 0.8
    return i * 2.1 + w0 * s + (w1 - w0) * integra_ease(s, e - 0.3, 1.4)


def chinelo(ctx, x, y, ang, esc, alpha):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(esc, esc)
    ctx.push_group()
    caminho_suave(ctx, blob_pts(0, 0, 30, 13, lambda a: 1 + 0.12 * math.cos(a), 30))
    contorno(ctx, radial(0, 0, 32, "#7FA8FF", "#3D6FD0", "#21458F"), 3)
    ctx.move_to(14, 0)
    ctx.line_to(-6, -12)
    ctx.move_to(14, 0)
    ctx.line_to(-6, 12)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(4.5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def geo_atomo(s, nv):
    return (960, 540, 58, 58, 0.0)


def mundo_atomo(ctx, s, nv, prof, u):
    preencher(ctx, grad_radial(960, 540, 1250, [(0, "#2C1854"), (0.5, "#120A26"), (1, "#05020C")]))
    for i in range(160):
        ctx.arc(rnd(i) * W, rnd(i, 1) * H, 1 + rnd(i, 2) * 1.6, 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.25 + 0.3 * math.sin(s * (0.5 + rnd(i, 3)) + i) ** 2)
        ctx.fill()
    brilho(ctx, 960, 540, 330, "#FFE9A8", 0.35)
    b = ss(EV["chinelo"] - 0.2, EV["chinelo"] + 1.0, s)
    orbitas = []
    for i in range(3):
        rot = math.radians(i * 60 + 8)
        th = angulo_eletron(s, i)
        orbitas.append((rot, th, i))

    def orbita_e_eletron(rot, th, i, frente):
        if not frente:
            ctx.save()
            ctx.translate(960, 540)
            ctx.rotate(rot)
            ctx.scale(1, 0.31)
            ctx.arc(0, 0, 640, 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(0.62, 0.72, 1, 0.35)
            ctx.set_line_width(5)
            ctx.stroke()
        if (math.sin(th) >= 0) != frente:
            return
        w = 5.5 + i * 0.6
        for k in range(10, -1, -1):                          # rastro
            t2 = th - k * 0.05 * (1 - 0.85 * b) * w / 5.5
            lx, ly = 640 * math.cos(t2), 198 * math.sin(t2)
            x = 960 + lx * math.cos(rot) - ly * math.sin(rot)
            y = 540 + lx * math.sin(rot) + ly * math.cos(rot)
            if k == 0:
                brilho(ctx, x, y, 60 + 40 * b, "#7FB2FF", 0.5)
                ctx.arc(x, y, 16 * (1 - b), 0, TAU)
                ctx.set_source_rgba(0.75, 0.88, 1, 1 - b)
                ctx.fill()
                tx = -640 * math.sin(th) * math.cos(rot) - 198 * math.cos(th) * math.sin(rot)
                ty = -640 * math.sin(th) * math.sin(rot) + 198 * math.cos(th) * math.cos(rot)
                if b > 0:
                    chinelo(ctx, x, y, math.atan2(ty, tx), 0.6 + 2.0 * b, b)
            else:
                ctx.arc(x, y, 12 * (1 - k / 11), 0, TAU)
                ctx.set_source_rgba(0.6, 0.8, 1, 0.35 * (1 - k / 11))
                ctx.fill()

    for rot, th, i in orbitas:
        orbita_e_eletron(rot, th, i, False)
    for k, (nx, ny) in sorted(enumerate(NUCLEO_AT), key=lambda e: e[1][1]):
        jx = 3 * math.sin(s * 3.1 + k)
        jy = 3 * math.cos(s * 2.7 + k * 1.7)
        cor = ("#FF8A96", "#E84A5F", "#9E1F33") if k % 2 == 0 else ("#E4EAF5", "#9AA5B8", "#5A6478")
        ctx.arc(960 + nx + jx, 540 + ny + jy, 30, 0, TAU)
        contorno(ctx, radial(960 + nx + jx, 540 + ny + jy, 30, *cor), 4)
    abrir_portal(ctx, s, nv, prof, u, geo_atomo(s, nv))
    for rot, th, i in orbitas:
        orbita_e_eletron(rot, th, i, True)
    vinheta(ctx, forca=0.5)


# ================================================================== N7: quarks
def quark(ctx, x, y, r, cor, s, i, sono=0.0, achata=1.0, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(1, achata)
    caminho_suave(ctx, blob_pts(0, 0, r, r, lambda a: 1 + 0.05 * math.sin(3 * a + s * 1.3 + i), 44))
    c = hexrgb(cor)
    g = cairo.RadialGradient(-r * 0.3, -r * 0.35, r * 0.05, 0, 0, r * 1.05)
    g.add_color_stop_rgb(0, min(1, c[0] + 0.35), min(1, c[1] + 0.35), min(1, c[2] + 0.35))
    g.add_color_stop_rgb(0.6, *c)
    g.add_color_stop_rgb(1, c[0] * 0.55, c[1] * 0.55, c[2] * 0.55)
    contorno(ctx, g, 9)
    for lado in (-1, 1):
        ctx.save()
        ctx.translate(lado * r * 0.33, -r * 0.12)
        ctx.scale(1, clamp(1 - sono, 0.12, 1))
        ctx.arc(0, 0, r * 0.2, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(5)
        ctx.stroke()
        if sono < 0.7:
            ctx.arc(lado * r * 0.33 + 4 * math.sin(s * 0.9 + i), -r * 0.12, r * 0.08, 0, TAU)
            ctx.set_source_rgb(*PRETO)
            ctx.fill()
    ctx.move_to(-r * 0.25, r * 0.3)
    ctx.curve_to(-r * 0.1, r * (0.42 - 0.2 * sono), r * 0.1, r * (0.42 - 0.2 * sono), r * 0.25, r * 0.3)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.restore()


def seta(ctx, x, y, ang, tam, alpha):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.move_to(-tam, 0)
    ctx.line_to(tam * 0.4, 0)
    ctx.move_to(tam, 0)
    ctx.line_to(tam * 0.2, -tam * 0.55)
    ctx.line_to(tam * 0.2, tam * 0.55)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, alpha)
    ctx.set_line_width(14)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke_preserve()
    ctx.fill()
    ctx.restore()


def geo_quarks(s, nv):
    return (960, 560, 26, 26, 0.0)


def mundo_quarks(ctx, s, nv, prof, u):
    preencher(ctx, grad_radial(960, 540, 1250, [(0, "#FFD48A"), (0.3, "#F0782E"), (0.65, "#A8300F"),
                                                (1, "#3A0A04")]))
    for k in range(10):                                      # plasma girando
        a0 = k * TAU / 10 + s * 0.12
        ctx.move_to(960 + 120 * math.cos(a0), 540 + 120 * math.sin(a0))
        ctx.curve_to(960 + 600 * math.cos(a0 + 0.6), 540 + 400 * math.sin(a0 + 0.6),
                     960 + 900 * math.cos(a0 + 1.3), 540 + 700 * math.sin(a0 + 1.1),
                     960 + 1300 * math.cos(a0 + 1.8), 540 + 900 * math.sin(a0 + 1.7))
        ctx.set_source_rgba(1, 0.95, 0.7, 0.10)
        ctx.set_line_width(40)
        ctx.stroke()
    up = (600, 400 - 26 * math.sin(TAU * s / 1.7))
    dn = (1320, 400 + 26 * math.sin(TAU * s / 1.7))
    pg = (960, 790 + 6 * math.sin(TAU * s / 4))
    for (a, b) in ((up, dn), (up, pg), (dn, pg)):            # glúons: molas em onda
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L
        ctx.move_to(*a)
        for k in range(1, 81):
            t = k / 80
            o = 20 * math.sin(t * 15 * math.pi - s * 6) * math.sin(math.pi * t)
            ctx.line_to(a[0] + dx * t + nx * o, a[1] + dy * t + ny * o)
        ctx.set_source_rgba(1, 1, 0.8, 0.85)
        ctx.set_line_width(8)
        ctx.stroke()
    # o vazio no centro (portal)
    v = ss(EV["vazio"] - 1.0, EV["vazio"] + 1.0, s)
    if v > 0:
        for k in range(10):
            a = TAU * k / 10 + s * 0.8
            rr = 60 + 10 * math.sin(s * 3 + k)
            ctx.move_to(960 + rr * math.cos(a), 560 + rr * math.sin(a))
            ctx.line_to(960 + (rr + 34) * math.cos(a), 560 + (rr + 34) * math.sin(a))
            ctx.set_source_rgba(1, 1, 1, 0.8 * v)
            ctx.set_line_width(5)
            ctx.stroke()
        brilho(ctx, 960, 560, 110 * v, "#FFFFFF", 0.7)
        ctx.arc(960, 560, 34 * v, 0, TAU)
        ctx.set_source_rgb(0.02, 0.01, 0.05)
        ctx.fill()
    abrir_portal(ctx, s, nv, prof, u, geo_quarks(s, nv))
    quark(ctx, *up, 140, "#E8394A", s, 0)
    quark(ctx, *dn, 140, "#3FBF6A", s, 1)
    quark(ctx, pg[0], pg[1], 150, "#8C7BE0", s, 2, sono=0.8, achata=0.72, rot=0.1 * math.sin(TAU * s / 6))
    ka = clamp((s - EV["up"]) / 0.4)
    if ka > 0:
        seta(ctx, up[0] - 230, up[1], -math.pi / 2, 50, ka)
        texto(ctx, "UP", up[0] - 230, up[1] + 110, 60, (1, 1, 1), 8, alpha=ka)
    kd = clamp((s - EV["down"]) / 0.4)
    if kd > 0:
        seta(ctx, dn[0] + 230, dn[1], math.pi / 2, 50, kd)
        texto(ctx, "DOWN", dn[0] + 230, dn[1] - 80, 60, (1, 1, 1), 8, alpha=kd)
    kp = clamp((s - EV["preguica"]) / 0.4)
    if kp > 0:
        seta(ctx, pg[0] + 300 + 12 * math.sin(TAU * s / 3), pg[1] + 40, 0.0, 40, kp * 0.9)
        texto(ctx, "PREGUIÇA", pg[0] + 310, pg[1] - 30, 60, hexrgb("#FED643"), 8, alpha=kp)
        for k in range(3):
            f = (s * 0.4 + k / 3) % 1
            texto(ctx, "z", pg[0] + 120 + 30 * math.sin(TAU * f), pg[1] - 90 - 120 * f, 30 + 30 * f, (1, 1, 1), 5,
                  alpha=kp * math.sin(math.pi * f))
    vinheta(ctx, forca=0.45)


# ================================================================== N8: universo
PLANETA = (1560, 800, 38)


def geo_universo(s, nv):
    x, y, r = PLANETA
    return (x, y, r * 0.8, r * 0.8, 0.0)


def perna_galaxia(ctx, i, L, s):
    lado = -1 if i < 4 else 1
    k = i % 4
    a0 = math.radians(-50 + k * 32)
    y0 = -8 + k * 9
    mx = lado * L * 0.55 * math.cos(a0)
    my = y0 + L * 0.5 * math.sin(a0) - 10
    pts = [(0, y0), (mx, my - 8), (mx * 1.3, my), (lado * L * math.cos(a0 * 0.6), my + 22 + k * 4)]
    return pts


def mundo_universo(ctx, s, nv, prof, u):
    preencher(ctx, cairo.SolidPattern(*hexrgb("#06050F")))
    for i, (x, y, r, cor) in enumerate([(300, 250, 600, "#5B2A86"), (1500, 300, 700, "#1F4F8A"),
                                        (1100, 900, 650, "#8A2A5B"), (200, 900, 500, "#2A7A7A"),
                                        (900, 450, 520, "#3A2A8A")]):
        brilho(ctx, x + 40 * math.sin(s * 0.1 + i), y + 30 * math.cos(s * 0.08 + i), r, cor, 0.35)
    for i in range(480):
        x = rnd(i) * (W + 400) - 200
        y = rnd(i, 1) * (H + 400) - 200
        ctx.arc(x, y, 0.8 + rnd(i, 2) ** 3 * 3, 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.35 + 0.6 * (0.5 + 0.5 * math.sin(s * (0.6 + 2 * rnd(i, 3)) + i)))
        ctx.fill()
    for i, (x, y, r, a) in enumerate([(220, 160, 70, 0.4), (1750, 180, 90, -0.3), (1700, 520, 50, 0.9),
                                      (240, 760, 80, -0.6), (620, 960, 55, 0.2), (1250, 140, 45, 1.2)]):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(a + s * 0.03)
        ctx.scale(1, 0.45)
        brilho(ctx, 0, 0, r, "#C9D6FF", 0.6)
        ctx.restore()
    # a galáxia em forma de aranha torta
    acende = 1 + 0.5 * ss(EV["aranha_galaxia"], EV["aranha_galaxia"] + 1.5, s)
    ctx.save()
    ctx.translate(860, 500)
    ctx.rotate(0.08 * math.sin(TAU * s / 14))
    esc = 5.0
    comp = [62, 70, 55, 30, 66, 74, 58, 50]
    for i, L in enumerate(comp):
        pts = [(x * esc, y * esc) for x, y in perna_galaxia(ctx, i, L, s)]
        for w, a in ((60, 0.06), (26, 0.14), (8, 0.5)):
            ctx.move_to(*pts[0])
            ctx.curve_to(*pts[1], *pts[2], *pts[3])
            ctx.set_source_rgba(0.85, 0.8, 1, a * acende)
            ctx.set_line_width(w)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        for j in range(26):
            t = j / 25
            a_, b_, c_, d_ = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
            x = a_ * pts[0][0] + b_ * pts[1][0] + c_ * pts[2][0] + d_ * pts[3][0] + 14 * (rnd(i * 40 + j) - 0.5)
            y = a_ * pts[0][1] + b_ * pts[1][1] + c_ * pts[2][1] + d_ * pts[3][1] + 14 * (rnd(i * 40 + j, 1) - 0.5)
            ctx.arc(x, y, 2 + 2.5 * rnd(i * 40 + j, 2), 0, TAU)
            ctx.set_source_rgba(1, 0.97, 0.85, 0.85)
            ctx.fill()
    brilho(ctx, 0, 50, 300 * acende, "#FFE7B0", 0.55)
    for (bx, by, brx, bry) in ((0, 50, 110, 160), (10, -150, 70, 70)):
        caminho_suave(ctx, blob_pts(bx, by, brx, bry, lambda a: 1 + 0.07 * math.sin(3 * a + 1), 40))
        g = cairo.RadialGradient(bx - brx * 0.3, by - bry * 0.3, 5, bx, by, max(brx, bry))
        g.add_color_stop_rgba(0, 1, 1, 0.95, 0.95)
        g.add_color_stop_rgba(0.6, 1, 0.88, 0.6, 0.75)
        g.add_color_stop_rgba(1, 0.9, 0.6, 0.9, 0.25)
        ctx.set_source(g)
        ctx.fill()
    for j in range(60):
        a, rr = rnd(j, 7) * TAU, rnd(j, 8) ** 0.5
        ctx.arc(rr * 100 * math.cos(a), 50 + rr * 150 * math.sin(a), 1.5 + 2 * rnd(j, 9), 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.9)
        ctx.fill()
    ctx.move_to(20, 200)                                     # escorrido de tinta (de estrelas)
    ctx.curve_to(30, 300, 10, 350, 25, 440)
    ctx.set_source_rgba(1, 0.95, 0.85, 0.35 * acende)
    ctx.set_line_width(12)
    ctx.stroke()
    brilho(ctx, 25, 445, 40, "#FFE7B0", 0.6)
    ctx.restore()
    # planetinha vermelho com anel (portal)
    x, y, r = PLANETA
    brilho(ctx, x, y, r * 3, "#FF6A4A", 0.3)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.35)
    ctx.scale(1, 0.32)
    ctx.arc(0, 0, r * 1.9, math.pi, TAU)
    ctx.restore()
    ctx.set_source_rgba(1, 0.85, 0.7, 0.8)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.arc(x, y, r, 0, TAU)
    contorno(ctx, radial(x, y, r, "#FF9A7A", "#E0533C", "#7E2219"), 4)
    abrir_portal(ctx, s, nv, prof, u, geo_universo(s, nv))
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.35)
    ctx.scale(1, 0.32)
    ctx.arc(0, 0, r * 1.9, 0, math.pi)
    ctx.restore()
    ctx.set_source_rgba(1, 0.85, 0.7, 0.8 * (1 - ss(0, 0.3, u)))
    ctx.set_line_width(5)
    ctx.stroke()
    vinheta(ctx, forca=0.35)


# ================================================================== N9: rua no planeta vermelho
JANELA = (960, 596, 30, 24)


def geo_planeta(s, nv):
    x, y, rx, ry = JANELA
    return (x, y, rx, ry, 0.0)


def casinha(ctx, x, base, w, h, telhado, cor, s, i, janelas=True):
    ctx.move_to(x - w / 2, base)
    ctx.line_to(x - w / 2, base - h)
    ctx.curve_to(x - w * 0.2, base - h - telhado * 0.6, x - w * 0.05, base - h - telhado + 6 * math.sin(i),
                 x + 4 * math.sin(i * 2), base - h - telhado)
    ctx.curve_to(x + w * 0.1, base - h - telhado * 0.8, x + w * 0.3, base - h - telhado * 0.4, x + w / 2 + 10,
                 base - h + 4)
    ctx.line_to(x + w / 2, base)
    ctx.close_path()
    contorno(ctx, hexrgb(cor), 5)
    if janelas:
        for k in range(2):
            ctx.rectangle(x - w * 0.3 + k * w * 0.4, base - h * 0.7, w * 0.18, h * 0.22)
            ctx.set_source_rgba(0.55, 0.35, 0.6, 0.9)
            ctx.fill()


def mundo_planeta(ctx, s, nv, prof, u):
    g = cairo.LinearGradient(0, 0, 0, 760)
    for o, c in ((0, "#120D33"), (0.45, "#3B2160"), (0.75, "#A2405A"), (1, "#F08A4B")):
        g.add_color_stop_rgb(o, *hexrgb(c))
    preencher(ctx, g)
    for i in range(140):
        y = rnd(i, 1) * 480 - 100
        ctx.arc(rnd(i) * W, y, 0.8 + rnd(i, 2) * 1.8, 0, TAU)
        ctx.set_source_rgba(1, 1, 1, (0.3 + 0.5 * math.sin(s * (0.7 + rnd(i, 3)) + i) ** 2) * (1 - clamp(y / 480)))
        ctx.fill()
    brilho(ctx, 1500, 170, 160, "#E8E4FF", 0.25)
    ctx.arc(1500, 170, 58, 0, TAU)
    ctx.set_source_rgb(*hexrgb("#E8E4FF"))
    ctx.fill()
    ctx.arc(1665, 255, 22, 0, TAU)
    ctx.set_source_rgb(*hexrgb("#C9B8FF"))
    ctx.fill()
    brilho(ctx, 360, 720, 520, "#FF7A3A", 0.55)
    ctx.arc(360, 720, 150, 0, TAU)
    ctx.set_source(radial(360, 720, 150, "#FFF0B0", "#FFB24A", "#E0532A", 0, 0))
    ctx.fill()
    # chão com curvatura do planeta
    ctx.arc(960, 708 + 5200, 5200, 0, TAU)
    gg = cairo.LinearGradient(0, 700, 0, 1080)
    gg.add_color_stop_rgb(0, *hexrgb("#A63A2A"))
    gg.add_color_stop_rgb(1, *hexrgb("#4A120D"))
    ctx.set_source(gg)
    ctx.fill()
    for i, (x, w, h, t) in enumerate([(120, 150, 110, 70), (300, 120, 140, 60), (470, 170, 100, 80),
                                      (640, 130, 150, 60), (1290, 150, 130, 70), (1460, 120, 100, 60),
                                      (1640, 170, 150, 80), (1820, 140, 110, 60)]):
        casinha(ctx, x, 712, w, h, t, "#2B1838", s, i)
    # a casa da luz acesa
    casinha(ctx, 960, 714, 240, 190, 110, "#3A2048", s, 99, janelas=False)
    x, y, rx, ry = JANELA
    luz = 0.85 + 0.15 * math.sin(TAU * s / 2.2) * math.sin(TAU * s / 3.7)
    brilho(ctx, x, y, 170, "#FFD27A", 0.45 * luz)
    ret_arredondado(ctx, x - 44, y - 38, 88, 76, 6)
    contorno(ctx, radial(x, y, 60, "#FFF4C8", "#FFD27A", "#E8A040", 0, 0), 6)
    abrir_portal(ctx, s, nv, prof, u, geo_planeta(s, nv))
    ctx.set_source_rgba(0.2, 0.1, 0.25, 1 - ss(0, 0.3, u))
    ctx.set_line_width(5)
    ctx.move_to(x, y - 38)
    ctx.line_to(x, y + 38)
    ctx.move_to(x - 44, y)
    ctx.line_to(x + 44, y)
    ctx.stroke()
    ctx.rectangle(1010, 640, 34, 74)                          # porta
    ctx.set_source_rgb(*hexrgb("#1E0E24"))
    ctx.fill()
    # rua em perspectiva
    ctx.move_to(1010, 714)
    ctx.line_to(1044, 714)
    ctx.line_to(1500, 1200)
    ctx.line_to(560, 1200)
    ctx.close_path()
    ctx.set_source_rgb(*hexrgb("#2A0E0A"))
    ctx.fill()
    for k in range(7):
        t0 = (k / 7 + s * 0.02) % 1
        t1 = t0 + 0.05
        for t in (t0,):
            ya, yb = 714 + (486 * t ** 1.6), 714 + (486 * t1 ** 1.6)
            xa = 1027 + (1030 - 1027) * t
            ctx.move_to(xa, ya)
            ctx.line_to(xa + 2, yb)
            ctx.set_source_rgba(1, 0.85, 0.3, 0.8)
            ctx.set_line_width(3 + 12 * t)
            ctx.stroke()
    for lx in (700, 1300):                                    # postes com fios balançando
        ctx.rectangle(lx - 6, 520, 12, 200)
        ctx.set_source_rgb(*hexrgb("#1A0E1E"))
        ctx.fill()
        brilho(ctx, lx, 520, 80, "#FFE0A0", 0.5)
    ctx.move_to(706, 525)
    ctx.curve_to(900, 600 + 12 * math.sin(TAU * s / 3), 1100, 600 + 12 * math.sin(TAU * s / 3 + 0.5), 1294, 525)
    ctx.set_source_rgba(0.1, 0.05, 0.12, 0.9)
    ctx.set_line_width(3)
    ctx.stroke()
    vinheta(ctx, forca=0.4)


# ================================================================== registro dos mundos
MUNDOS = {"quarto": mundo_quarto, "nariz": mundo_nariz, "meleca": mundo_meleca, "cidade": mundo_cidade,
          "celula": mundo_celula, "dna": mundo_dna, "atomo": mundo_atomo, "quarks": mundo_quarks,
          "universo": mundo_universo, "planeta": mundo_planeta, "quarto_fim": mundo_quarto}
GEOS = {"quarto": geo_quarto, "nariz": geo_nariz, "meleca": geo_meleca, "cidade": geo_cidade, "celula": geo_celula,
        "dna": geo_dna, "atomo": geo_atomo, "quarks": geo_quarks, "universo": geo_universo,
        "planeta": geo_planeta, "quarto_fim": geo_quarto}
PROXIMO = {i: i + 1 for i in range(len(NIVEIS) - 1)}
PROXIMO[len(NIVEIS) - 1] = next(i for i, n in enumerate(NIVEIS) if n["id"] == "meleca")
FALAS_POR_ID = {f["id"]: f for f in FALAS}


def calc_K(nv):
    _, _, rx, ry, _ = GEOS[nv["id"]](nv["t1"], nv)
    return 1.18 * math.hypot(W / 2 / rx, H / 2 / ry)


K_DE = {nv["n"]: calc_K(nv) for nv in NIVEIS}
ZOOM_ACUM = [1.0]
for _nv in NIVEIS:
    ZOOM_ACUM.append(ZOOM_ACUM[-1] * K_DE[_nv["n"]])


# ================================================================== câmera
def nivel_em(s):
    for nv in NIVEIS:
        if s < nv["zoom"][1]:
            return nv
    return None


def camera(s, nv):
    """Creep suave até o portal durante o nível; depois zoom exponencial K^u em espiral até o mundo de dentro."""
    K = K_DE[nv["n"]]
    cx, cy, _, _, _ = GEOS[nv["id"]](s, nv)
    lt = s - nv["t0"]
    dur = nv["t1"] - nv["t0"]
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
    m.translate(14 * math.sin(TAU * s / 9) * d, 10 * math.sin(TAU * s / 7 + 0.7) * d)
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
    destaque = hexrgb("#FED643") if f["quem"] == "N" else hexrgb("#FF7A7A")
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
    ids_quarto = {"quarto", "quarto_fim"}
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
        sup, nome = "UM DOCUMENTÁRIO", "VIAGEM AO CENTRO DO HOMEM-ARANHUDO"
    elif nv["id"] == "quarto_fim":
        sup, nome = "NÍVEL 10", "UM QUARTO BAGUNÇADO... DE NOVO?"
    else:
        sup, nome = f"NÍVEL {nv['n']}", nv["nome"]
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
    texto(ctx, "HOMEM-ARANHUDO", 0, 0, 150, hexrgb("#D7262E"), 16, hexrgb("#FED643"))
    ctx.restore()
    texto(ctx, "INSCREVA-SE PRA DESCER MAIS FUNDO", 960, 920, 60, (1, 1, 1), 9,
          alpha=ss(c0 + 1.0, c0 + 1.6, s))
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()


# ================================================================== render
def render_tempo(ctx, s):
    """Desenha o mundo no tempo s (sem as camadas de tela)."""
    nv = nivel_em(s)
    if nv is None:                                            # cartão final por cima do mundo da meleca
        m_nv = next(n for n in NIVEIS if n["id"] == "meleca")
        MUNDOS["meleca"](ctx, s, m_nv, 1, 0.0)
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
    em_zoom = nv is not None and s >= nv["t1"]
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
    ap.add_argument("--saida", default=str(AQUI / "viagem_ao_centro_do_aranhudo.mp4"))
    ap.add_argument("--previa", default=None, help="tempos em segundos separados por vírgula: salva PNGs e sai")
    ap.add_argument("--processos", type=int, default=4)
    ap.add_argument("--de", type=float, default=0.0)
    ap.add_argument("--ate", type=float, default=None)
    ap.add_argument("--pasta_tmp", default=str(AQUI / "_partes"))
    ap.add_argument("--sem_audio", action="store_true")
    args = ap.parse_args()
    print("K de cada nível:", {NIVEIS[i]["id"]: round(k, 1) for i, k in K_DE.items()})
    if args.previa:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        for t in [float(x) for x in args.previa.split(",")]:
            render_frame(surf, int(round(t * FPS)))
            nome = f"previa_{t:07.2f}.png"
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
        cmd += ["-ss", f"{args.de:.3f}", "-i", str(AQUI / "trilha.wav"), "-map", "0:v", "-map", "1:a",
                "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", args.saida]
    subprocess.run(cmd, check=True)
    for p in partes:
        Path(p).unlink()
    lista.unlink()
    print("OK:", args.saida)


if __name__ == "__main__":
    main()

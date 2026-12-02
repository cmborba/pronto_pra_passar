#!/usr/bin/env python3
"""Meleca infinita: Aranhudo tira meleca -> superzoom -> a bactéria dentro é o Aranhudo tirando meleca -> loop.

Tudo desenhado em vetor (pycairo), então o zoom pode ir a qualquer profundidade sem perder nitidez.
Movimento 100% em curvas: ease-in-out senoidal, ondas (seno), molas amortecidas. Nada de pose "pulando".

Uso:
    pip install pycairo numpy
    python3 gerar_meleca.py --saida meleca.mp4 [--audio sfx.wav] [--previa 0,40,80,120]
"""
import argparse
import math
import subprocess

import cairo

W, H, FPS = 1080, 1920, 24
T = 144            # duração de cada "mundo" (6 s); o loop completo = 2T = 12 s
Z0 = 88            # quando começa o superzoom dentro do ciclo
K = 40.0           # quanto o mundo de dentro é menor que o de fora
ROT_ZOOM = math.radians(14)   # giro em espiral durante o zoom (volta a 0 no fim)
SUB = 6            # sub-amostras por frame no zoom (motion blur suave)
BLUR = 0.5         # fração do frame coberta pelo motion blur
FR_S = 1.4         # enquadramento: personagem 40% maior (plano médio)
FR = cairo.Matrix()
FR.translate(540, 560)
FR.scale(FR_S, FR_S)
FR.translate(-540, -560)

TAU = 2 * math.pi


# ---------------------------------------------------------------- curvas de movimento
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):                      # ease-in-out senoidal
    x = clamp(x)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ss(a, b, x):                  # smoothstep entre a e b
    return ease((x - a) / (b - a)) if b != a else float(x >= b)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))


def mola(t, freq=3.0, amort=4.0):  # oscilação amortecida (t em segundos depois do evento)
    return math.exp(-amort * t) * math.sin(TAU * freq * t) if t > 0 else 0.0


def bez(p0, p1, p2, t):
    a = lerp2(p0, p1, t)
    b = lerp2(p1, p2, t)
    return lerp2(a, b, t)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ---------------------------------------------------------------- primitivas de desenho
def caminho_suave(ctx, pts):
    n = len(pts)
    ctx.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        ctx.curve_to(*c1, *c2, *p2)
    ctx.close_path()


def blob_pts(cx, cy, rx, ry, raio_fn=None, n=56):
    pts = []
    for i in range(n):
        a = TAU * i / n
        k = raio_fn(a) if raio_fn else 1.0
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    return pts


def contorno(ctx, preench, lw=14, cor_linha=(0.07, 0.04, 0.03)):
    ctx.set_source(preench) if isinstance(preench, cairo.Pattern) else ctx.set_source_rgb(*preench)
    ctx.fill_preserve()
    ctx.set_source_rgb(*cor_linha)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def radial(cx, cy, r, c_luz, c_meio, c_borda, dx=-0.3, dy=-0.35):
    g = cairo.RadialGradient(cx + dx * r, cy + dy * r, r * 0.05, cx, cy, r * 1.05)
    g.add_color_stop_rgb(0, *hexrgb(c_luz))
    g.add_color_stop_rgb(0.55, *hexrgb(c_meio))
    g.add_color_stop_rgb(1, *hexrgb(c_borda))
    return g


def tubo(ctx, pts, largura, cor, lw=12):
    """Braço 'rubber hose': curva suave grossa com contorno."""
    for w, c in ((largura + 2 * lw, (0.07, 0.04, 0.03)), (largura, cor)):
        ctx.move_to(*pts[0])
        ctx.curve_to(*pts[1], *pts[2], *pts[3])
        ctx.set_line_width(w)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(*c)
        ctx.stroke()


# ---------------------------------------------------------------- pose (tudo função contínua de tau)
def pose(tau):
    t = tau / FPS
    p = {}
    p["bob"] = 7 * math.sin(TAU * tau / 48)
    p["sway"] = math.radians(1.6) * math.sin(TAU * tau / 72 + 0.6)
    dig = ss(36, 46, tau) * (1 - ss(62, 72, tau))
    p["dig"] = dig
    p["tilt"] = math.radians(2.2) * math.sin(TAU * tau / 72 + 1.4) + math.radians(-6) * dig
    p["respira"] = 1 + 0.012 * math.sin(TAU * tau / 48 + 0.3)
    # expressões (todas misturadas suavemente)
    maravilha = ss(80, 94, tau)
    p["olho_e"] = lerp(1.0, 0.45, dig) + 0.18 * maravilha
    p["olho_d"] = lerp(1.0, 0.18, dig) + 0.25 * maravilha
    p["sorriso"] = 0.6 + 0.4 * dig - 0.9 * maravilha + 0.5 * ss(104, 120, tau)
    p["abre"] = 0.15 + 0.85 * maravilha * (1 - 0.6 * ss(104, 120, tau))
    p["lingua"] = dig
    p["nariz"] = 1 + 0.22 * dig + 0.08 * mola(t - 80 / FPS, 3.5, 5) * (tau > 80)
    # para onde as pupilas olham (unidades da cabeça)
    olhar_idle = (16 * math.sin(TAU * tau / 30), 4 * math.sin(TAU * tau / 21))
    p["olhar_idle"] = olhar_idle
    p["olhar_mao"] = ss(18, 34, tau)
    return p


SHOULDER_D = (775, 1245)
REPOUSO = (905, 1560)
P_FINAL = (735, 1040)     # ponta do dedo segurando a meleca durante o zoom (fixo!)
ANG_FINAL = math.radians(-120)


def cabeca_xf(p):
    m = cairo.Matrix()
    m.translate(540 + 4 * math.sin(p["sway"] * 20), 760 + p["bob"])
    m.rotate(p["tilt"] + p["sway"])
    return m


def narina_mundo(p):
    return cabeca_xf(p).transform_point(30, 92 + 8 * (p["nariz"] - 1))


def mao(tau, p):
    """Posição da ponta do dedo, ângulo do dedo e quanto o dedo está enfiado."""
    n = narina_mundo(p)
    sobe = ss(14, 40, tau)
    dedo = bez(REPOUSO, (960, 880), n, sobe)
    ang = lerp(math.radians(-80), math.radians(-128), sobe)
    if tau >= 40:
        w = ss(40, 46, tau) * (1 - ss(62, 66, tau))
        dedo = (n[0] + 7 * w * math.sin(TAU * (tau - 40) / 9), n[1] + 5 * w * math.cos(TAU * (tau - 40) / 7))
    puxa = ss(64, 80, tau)
    fora = (n[0] + 95, n[1] + 75)
    if tau >= 64:
        dedo = lerp2(dedo, fora, puxa)
    apresenta = ss(78, 92, tau)
    if tau >= 78:
        dedo = lerp2(dedo, P_FINAL, apresenta)
        ang = lerp(ang, ANG_FINAL, apresenta)
    enfiado = 34 * ss(36, 44, tau) * (1 - ss(62, 70, tau))
    return dedo, ang, enfiado


def meleca_info(tau, p):
    """Centro, raio e visibilidade da meleca (e se o fio ainda está grudado)."""
    if tau < 62:
        return None
    dedo, ang, _ = mao(tau, p)
    d = (math.cos(ang), math.sin(ang))
    r = 46 * ss(62, 74, tau)
    c = (dedo[0] + d[0] * r * 0.55, dedo[1] + d[1] * r * 0.55)
    tw = (tau - 80) / FPS
    wob = 0.10 * mola(tw, 2.6, 2.5) if tau > 80 else 0.0
    return {"c": c, "r": r, "fio": tau < 80, "wob": wob, "fio_t": ss(66, 80, tau)}


# ---------------------------------------------------------------- cenários
def fundo(ctx, var, tau):
    ctx.rectangle(-4 * W, -4 * H, 9 * W, 9 * H)
    if var == "A":
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, *hexrgb("#4A3024"))
        g.add_color_stop_rgb(0.55, *hexrgb("#2E2019"))
        g.add_color_stop_rgb(1, *hexrgb("#1E1511"))
    else:
        g = cairo.RadialGradient(540, 900, 80, 540, 960, 1200)
        g.add_color_stop_rgb(0, *hexrgb("#3F8F72"))
        g.add_color_stop_rgb(0.6, *hexrgb("#1D4A3B"))
        g.add_color_stop_rgb(1, *hexrgb("#0A1C16"))
    ctx.set_source(g)
    ctx.fill()
    # partículas flutuando em ondas (poeira no quarto / células no micro-mundo)
    for i in range(16):
        fase = i * 2.39
        x = (i * 173) % W + 40 * math.sin(TAU * tau / 144 * (1 + i % 3) + fase)
        y = (i * 311) % H + 55 * math.cos(TAU * tau / 144 * (1 + i % 2) + fase)
        if var == "A":
            ctx.arc(x, y, 6 + i % 5 * 3, 0, TAU)
            ctx.set_source_rgba(1, 0.75, 0.45, 0.06)
            ctx.fill()
        else:
            r = 22 + (i % 4) * 14
            caminho_suave(ctx, blob_pts(x, y, r, r * 0.8, lambda a, i=i: 1 + 0.08 * math.sin(3 * a + tau * 0.15 + i)))
            ctx.set_source_rgba(0.6, 1, 0.8, 0.10)
            ctx.fill_preserve()
            ctx.set_source_rgba(0.75, 1, 0.85, 0.25)
            ctx.set_line_width(4)
            ctx.stroke()
            ctx.arc(x + r * 0.2, y - r * 0.1, r * 0.25, 0, TAU)
            ctx.set_source_rgba(0.4, 0.8, 0.5, 0.25)
            ctx.fill()
    # vinheta
    ctx.rectangle(-4 * W, -4 * H, 9 * W, 9 * H)
    v = cairo.RadialGradient(540, 900, 500, 540, 960, 1250)
    v.add_color_stop_rgba(0, 0, 0, 0, 0)
    v.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    ctx.set_source(v)
    ctx.fill()


# ---------------------------------------------------------------- personagem
def aranha_desenhada(ctx, cx, cy, s=1.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(s, s)
    ctx.set_source_rgb(0.07, 0.05, 0.05)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(9)
    comp = [62, 70, 55, 30, 66, 74, 58, 50]       # patas tortas de tamanhos diferentes
    for i, L in enumerate(comp):
        lado = -1 if i < 4 else 1
        k = i % 4
        a0 = math.radians(-50 + k * 32)
        ctx.move_to(0, -8 + k * 9)
        mx = lado * L * 0.55 * math.cos(a0)
        my = -8 + k * 9 + L * 0.5 * math.sin(a0) - 10
        ctx.curve_to(mx, my - 8, mx * 1.3, my, lado * L * math.cos(a0 * 0.6), my + 22 + k * 4)
        ctx.stroke()
    caminho_suave(ctx, blob_pts(0, 10, 22, 32, lambda a: 1 + 0.07 * math.sin(3 * a + 1)))
    ctx.fill()
    ctx.arc(2, -30, 14, 0, TAU)
    ctx.fill()
    ctx.set_line_width(5)                         # escorrido de tinta
    ctx.move_to(4, 40)
    ctx.curve_to(6, 60, 2, 70, 5, 88)
    ctx.stroke()
    ctx.arc(5, 90, 5, 0, TAU)
    ctx.fill()
    ctx.restore()


def corpo(ctx, var, tau, p):
    ctx.save()
    ctx.translate(540, 1950)
    ctx.rotate(p["sway"])
    ctx.scale(1, p["respira"])
    ctx.translate(-540, -1950)
    if var == "A":
        pts = [(540, 1050), (640, 1085), (760, 1160), (840, 1320), (900, 1560), (930, 1800), (930, 2100),
               (150, 2100), (150, 1800), (180, 1560), (240, 1320), (320, 1160), (440, 1085)]
        caminho_suave(ctx, pts)
        contorno(ctx, radial(520, 1450, 650, "#EE5A5F", "#D7262E", "#8E161D", -0.25, -0.4), 16)
        # dobras/rugas do pano
        ctx.set_source_rgba(0.45, 0.05, 0.08, 0.6)
        ctx.set_line_width(6)
        for (x0, y0, x1, y1, x2, y2) in [(300, 1500, 330, 1530, 320, 1570), (760, 1480, 735, 1520, 750, 1560),
                                         (420, 1700, 470, 1690, 520, 1710)]:
            ctx.move_to(x0, y0)
            ctx.curve_to(x1, y1, x1, y1, x2, y2)
            ctx.stroke()
        aranha_desenhada(ctx, 470, 1330)
        # barriga escapando
        caminho_suave(ctx, blob_pts(560, 1905, 150, 52, lambda a: 1 + 0.04 * math.sin(2 * a)))
        contorno(ctx, radial(560, 1890, 160, "#FFE0CB", "#F4C1A7", "#D99A80"), 12)
        ctx.set_source_rgb(0.35, 0.22, 0.18)
        ctx.arc(565, 1898, 7, 0, TAU)
        ctx.fill()
    else:
        def raio(a):
            return 1 + 0.035 * math.sin(5 * a + tau * 0.25) + 0.025 * math.sin(9 * a - tau * 0.18)
        pts = blob_pts(540, 1600, 380, 520, raio, 64)
        # cílios ondulando
        ctx.set_source_rgb(0.07, 0.04, 0.03)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i, (x, y) in enumerate(pts):
            a = TAU * i / len(pts)
            onda = 0.5 * math.sin(tau * 0.35 + i * 0.7)
            nx, ny = math.cos(a + onda * 0.5), math.sin(a + onda * 0.5)
            ctx.set_line_width(7)
            ctx.move_to(x, y)
            ctx.curve_to(x + nx * 22, y + ny * 22, x + (nx + onda) * 34, y + (ny - onda) * 34,
                         x + nx * 48, y + ny * 48)
            ctx.stroke()
        caminho_suave(ctx, pts)
        contorno(ctx, radial(520, 1450, 600, "#A6EDB4", "#5FC184", "#2F7F57", -0.25, -0.4), 16)
        # organelas
        for (x, y, r) in [(380, 1720, 40), (700, 1800, 32), (640, 1560, 22)]:
            caminho_suave(ctx, blob_pts(x, y + 8 * math.sin(tau * 0.2 + x), r, r * 0.8,
                                        lambda a: 1 + 0.1 * math.sin(3 * a + tau * 0.2)))
            ctx.set_source_rgba(0.15, 0.45, 0.3, 0.55)
            ctx.fill()
        aranha_desenhada(ctx, 470, 1420)
    ctx.restore()


def braco_esq(ctx, var, tau, p):
    s = (320, 1235)
    m = (230 + 15 * math.sin(TAU * tau / 72), 1450)
    h = (250 + 20 * math.sin(TAU * tau / 72 + 0.8), 1700 + 10 * math.sin(TAU * tau / 48))
    cor = hexrgb("#D7262E") if var == "A" else hexrgb("#5FC184")
    tubo(ctx, [s, m, (m[0] - 10, m[1] + 120), h], 62, cor)
    caminho_suave(ctx, blob_pts(h[0], h[1] + 10, 46, 42))
    contorno(ctx, radial(h[0], h[1], 50, "#F06A6F", "#D7262E", "#9E1A22"), 12)


def cabeca(ctx, var, tau, p):
    ctx.save()
    ctx.transform(cabeca_xf(p))
    # antenas de bactéria
    if var == "B":
        ctx.set_source_rgb(0.07, 0.04, 0.03)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for lado in (-1, 1):
            ctx.set_line_width(10)
            ctx.move_to(lado * 90, -270)
            o = 40 * math.sin(tau * 0.28 + lado)
            ctx.curve_to(lado * 120 + o, -360, lado * 60 - o, -430, lado * 130 + o * 0.6, -500)
            ctx.stroke()
            ctx.arc(lado * 130 + o * 0.6, -505, 18, 0, TAU)
            ctx.set_source_rgb(*hexrgb("#E5D44A"))
            ctx.fill_preserve()
            ctx.set_source_rgb(0.07, 0.04, 0.03)
            ctx.set_line_width(8)
            ctx.stroke()

    def raio(a):
        r = 1 + 0.03 * math.sin(3 * a + 1) + 0.02 * math.sin(5 * a)
        if math.sin(a) > 0:
            r *= 1 - 0.13 * math.sin(a) ** 2 * abs(math.cos(a))
        return r
    caminho_suave(ctx, blob_pts(0, 0, 268, 305, raio, 64))
    contorno(ctx, radial(0, 0, 320, "#F27479", "#D7262E", "#8E161D"), 16)
    # rugas no pescoço
    ctx.set_source_rgba(0.4, 0.04, 0.07, 0.8)
    ctx.set_line_width(6)
    for dx in (-60, 0, 55):
        ctx.move_to(dx - 25, 262)
        ctx.curve_to(dx - 5, 280, dx + 10, 275, dx + 25, 262)
        ctx.stroke()
    # lentes desiguais
    ox, oy = p["olhar_idle"]
    for (cx, cy, rx, ry, rot, abre) in [(-108, -55, 92, 92, 0.0, p["olho_e"]),
                                        (115, -35, 60, 46, -0.18, p["olho_d"])]:
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(rot)
        ry2 = ry * clamp(abre, 0.14, 1.4)
        rx2 = rx * (1 + 0.1 * max(0, abre - 1))
        caminho_suave(ctx, blob_pts(0, 0, rx2 + 15, ry2 + 15, lambda a: 1 + 0.06 * math.sin(4 * a + cx)))
        ctx.set_source_rgb(0.07, 0.04, 0.03)
        ctx.fill()
        caminho_suave(ctx, blob_pts(0, 0, rx2, ry2))
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill_preserve()
        ctx.clip()
        alvo_mao = p.get("alvo_local", (0, 0))
        k = p["olhar_mao"]
        px = lerp(ox, clamp(alvo_mao[0] - cx, -1e9, 1e9) * 0.12, k)
        py = lerp(oy, (alvo_mao[1] - cy) * 0.12, k)
        px, py = clamp(px, -rx * 0.45, rx * 0.45), clamp(py, -ry * 0.4, ry * 0.4)
        ctx.arc(px, py, rx * 0.2, 0, TAU)
        ctx.set_source_rgb(0.07, 0.04, 0.03)
        ctx.fill()
        ctx.arc(px - rx * 0.07, py - rx * 0.07, rx * 0.06, 0, TAU)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        ctx.restore()
    # nariz batatudo com narinas
    ctx.save()
    ctx.translate(12, 78)
    ctx.scale(p["nariz"], p["nariz"])
    caminho_suave(ctx, blob_pts(0, 0, 50, 42, lambda a: 1 + 0.05 * math.sin(2 * a)))
    contorno(ctx, radial(0, 0, 55, "#F68A8E", "#DE3A40", "#A11E25"), 11)
    for nx in (-16, 18):
        ctx.save()
        ctx.translate(nx, 15)
        ctx.scale(1, 0.62)
        ctx.arc(0, 0, 11 + 4 * p["dig"], 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(0.18, 0.03, 0.04)
        ctx.fill()
    ctx.restore()
    # buraco da boca recortado com tesoura
    abre = p["abre"]
    hw, hh = 95, 52 + 30 * abre
    def zig(a):
        return 1 + 0.06 * math.sin(11 * a) + 0.04 * math.sin(7 * a + 1)
    boca = blob_pts(5, 182, hw, hh, zig, 40)
    caminho_suave(ctx, boca)
    ctx.save()
    contorno(ctx, radial(5, 182, 110, "#FFE0CB", "#F4C1A7", "#D3967B"), 13)
    caminho_suave(ctx, boca)
    ctx.clip()
    ctx.set_source_rgba(0.4, 0.28, 0.24, 0.55)     # barba por fazer
    for i in range(26):
        x = 5 - hw + (i * 37) % (2 * hw)
        y = 182 - hh * 0.1 + (i * 53) % int(hh * 1.1)
        ctx.arc(x, y, 3, 0, TAU)
        ctx.fill()
    sor = p["sorriso"]
    my = 172
    if abre > 0.25:                                  # boca aberta ("oooh")
        ctx.save()
        ctx.translate(5, my + 10)
        ctx.scale(1, 1)
        caminho_suave(ctx, blob_pts(0, 0, 34 + 10 * (1 - abre), 14 + 34 * abre))
        ctx.restore()
        ctx.set_source_rgb(0.18, 0.04, 0.05)
        ctx.fill()
    # dentes tortos com janelinha
    if sor > 0.2 or abre <= 0.25:
        for i, (x, ang, h) in enumerate([(-40, -0.1, 24), (-15, 0.08, 28), (28, -0.05, 26), (52, 0.15, 20)]):
            ctx.save()
            ctx.translate(x, my - 2 - 8 * clamp(sor))
            ctx.rotate(ang)
            ctx.rectangle(-10, 0, 20, h * clamp(0.4 + sor * 0.6, 0.4, 1))
            ctx.set_source_rgb(0.99, 0.97, 0.9)
            ctx.fill_preserve()
            ctx.set_source_rgb(0.07, 0.04, 0.03)
            ctx.set_line_width(4)
            ctx.stroke()
            ctx.restore()
    if abre <= 0.25:                                 # linha do sorriso
        ctx.move_to(-62, my + 8)
        ctx.curve_to(-25, my + 8 + 30 * sor, 35, my + 8 + 30 * sor, 70, my + 2)
        ctx.set_source_rgb(0.07, 0.04, 0.03)
        ctx.set_line_width(7)
        ctx.stroke()
    if p["lingua"] > 0.02:                           # língua de concentração
        L = p["lingua"]
        caminho_suave(ctx, blob_pts(48, my + 30 + 12 * L, 22, 26 * L + 2))
        contorno(ctx, (0.95, 0.45, 0.55), 6)
    ctx.restore()
    ctx.restore()


def mao_direita(ctx, var, tau, p):
    dedo, ang, enfiado = mao(tau, p)
    d = (math.cos(ang), math.sin(ang))
    perp = (-d[1], d[0])
    hc = (dedo[0] - d[0] * 96, dedo[1] - d[1] * 96)
    ombro = SHOULDER_D
    onda = 30 * math.sin(TAU * tau / 48 + 0.5)
    c1 = (ombro[0] + 120, ombro[1] + 90 + onda)
    c2 = (hc[0] - d[0] * 170 + perp[0] * onda, hc[1] - d[1] * 170 + perp[1] * onda + 60)
    cor = hexrgb("#D7262E") if var == "A" else hexrgb("#5FC184")
    tubo(ctx, [ombro, c1, c2, hc], 64, cor)
    # dedo indicador (encurta quando está enfiado na narina)
    L = 92 - enfiado
    ponta = (hc[0] + d[0] * L, hc[1] + d[1] * L)
    for w, c in ((52, (0.07, 0.04, 0.03)), (30, hexrgb("#D7262E"))):
        ctx.move_to(*hc)
        ctx.line_to(*ponta)
        ctx.set_line_width(w)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(*c)
        ctx.stroke()
    # punho
    caminho_suave(ctx, blob_pts(hc[0], hc[1], 52, 46, lambda a: 1 + 0.06 * math.sin(4 * a)))
    contorno(ctx, radial(hc[0], hc[1], 56, "#F06A6F", "#D7262E", "#9E1A22"), 12)
    # dedão furando a luva
    tx, ty = hc[0] + perp[0] * 40 + d[0] * 10, hc[1] + perp[1] * 40 + d[1] * 10
    caminho_suave(ctx, blob_pts(tx, ty, 17, 15))
    contorno(ctx, radial(tx, ty, 18, "#FFE0CB", "#F4C1A7", "#D3967B"), 8)


def meleca(ctx, var, tau, p, profundidade, cam_u):
    info = meleca_info(tau, p)
    if not info or info["r"] < 1:
        return
    c, r = info["c"], info["r"]
    n = narina_mundo(p)
    cor = ("#D9F07A", "#9BC53D", "#4F7A1E") if var == "A" else ("#FFF3A0", "#E5D44A", "#9C8A1E")
    if info["fio"]:                                  # fio esticando antes de soltar
        ft = info["fio_t"]
        ctx.move_to(*n)
        meio = ((n[0] + c[0]) / 2, (n[1] + c[1]) / 2 + 30 * ft)
        ctx.curve_to(meio[0], meio[1], meio[0], meio[1], *c)
        ctx.set_line_width(max(2.0, 16 * (1 - ft) + 3))
        ctx.set_source_rgb(*hexrgb(cor[1]))
        ctx.stroke()
    wob = info["wob"]

    def raio(a):
        return 1 + 0.07 * math.sin(3 * a + tau * 0.3) + 0.04 * math.sin(5 * a - tau * 0.2) + wob * math.sin(2 * a)
    pts = blob_pts(c[0], c[1], r, r * 0.92, raio, 48)
    caminho_suave(ctx, pts)
    contorno(ctx, radial(c[0], c[1], r, *cor), max(4, r * 0.16))

    # janela para o mundo de dentro (só durante o zoom)
    revela = ss(0.0, 0.35, cam_u)
    if revela > 0 and profundidade < 2:
        rw = r * 0.78

        def jr(a):
            return 1 + 0.06 * math.sin(4 * a + tau * 0.25) + 0.03 * math.sin(7 * a - tau * 0.3)
        ctx.save()
        caminho_suave(ctx, blob_pts(c[0], c[1], rw, rw, jr, 48))
        ctx.clip()
        ctx.push_group()
        ctx.translate(c[0], c[1])
        s = 1.0 / (K * FR_S)
        ctx.scale(s, s)
        ctx.translate(-W / 2, -H / 2)
        outro = "B" if var == "A" else "A"
        desenhar_mundo(ctx, outro, tau - T, profundidade + 1, 0.0)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(revela)
        ctx.restore()
        # brilho de lente gelatinosa por cima, sumindo
        caminho_suave(ctx, blob_pts(c[0], c[1], rw, rw, jr, 48))
        ctx.set_source_rgba(*hexrgb(cor[1]), 0.35 * (1 - revela))
        ctx.fill()
    # reflexo
    ctx.save()
    ctx.translate(c[0] - r * 0.35, c[1] - r * 0.4)
    ctx.rotate(-0.6)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, r * 0.22, 0, TAU)
    ctx.restore()
    ctx.set_source_rgba(1, 1, 1, 0.75 * (1 - 0.8 * revela))
    ctx.fill()


def desenhar_mundo(ctx, var, tau, profundidade=0, cam_u=0.0):
    p = pose(tau)
    # alvo do olhar: a mão/meleca, em coordenadas da cabeça
    dedo, _, _ = mao(tau, p)
    inv = cabeca_xf(p)
    inv.invert()
    p["alvo_local"] = inv.transform_point(*dedo)
    fundo(ctx, var, tau)
    ctx.save()
    ctx.transform(FR)
    corpo(ctx, var, tau, p)
    braco_esq(ctx, var, tau, p)
    cabeca(ctx, var, tau, p)
    mao_direita(ctx, var, tau, p)
    meleca(ctx, var, tau, p, profundidade, cam_u)
    ctx.restore()


# ---------------------------------------------------------------- câmera e render
def camera(tau):
    """Matriz da câmera. Fora do zoom: deriva suave em onda. No zoom: espiral exponencial até o mundo de dentro."""
    m = cairo.Matrix()
    deriva = ss(0, 24, tau) * (1 - ss(Z0 - 24, Z0, tau))
    dx = 10 * math.sin(TAU * tau / 72) * deriva
    dy = 8 * math.sin(TAU * tau / 48 + 0.7) * deriva
    if tau < Z0:
        m.translate(dx, dy)
        return m, 0.0
    u = ease((tau - Z0) / (T - Z0))
    z = K ** u
    p = pose(tau)
    c = FR.transform_point(*meleca_info(Z0 + 20, p)["c"])   # meleca está parada nessa fase
    ox, oy = c[0] - W / (2 * K), c[1] - H / (2 * K)  # onde o quadro de dentro começa
    fx, fy = ox * K / (K - 1), oy * K / (K - 1)      # ponto fixo do zoom
    th = ROT_ZOOM * math.sin(math.pi * u)
    m.translate(fx, fy)
    m.rotate(th)
    m.scale(z, z)
    m.translate(-fx, -fy)
    return m, u


def render_frame(surface, frame):
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    var = "A" if frame < T else "B"
    tau = frame % T
    amostras = SUB if tau >= Z0 else 1
    ctx.set_operator(cairo.OPERATOR_SOURCE)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    for k in range(amostras):
        t = tau + (k - (amostras - 1) / 2) / amostras * BLUR if amostras > 1 else tau
        t = clamp(t, Z0, T - 1e-3) if tau >= Z0 else t
        ctx.save()
        ctx.push_group()
        m, u = camera(t)
        ctx.transform(m)
        desenhar_mundo(ctx, var, t, 0, u)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1.0 / (k + 1))         # média progressiva = motion blur
        ctx.restore()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default="meleca_infinita.mp4")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--previa", default=None, help="frames separados por vírgula: salva PNGs e sai")
    ap.add_argument("--voltas", type=int, default=1, help="quantas vezes repetir o loop no arquivo")
    args = ap.parse_args()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if args.previa:
        for f in [int(x) for x in args.previa.split(",")]:
            render_frame(surf, f)
            surf.write_to_png(f"previa_{f:03d}.png")
        return
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    if args.audio:
        cmd += ["-stream_loop", str(args.voltas - 1), "-i", args.audio, "-map", "0:v", "-map", "1:a",
                "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow",
            "-movflags", "+faststart", args.saida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames = []
    for f in range(2 * T):
        render_frame(surf, f)
        surf.flush()
        frames.append(bytes(surf.get_data()))
    for _ in range(args.voltas):
        for b in frames:
            proc.stdin.write(b)
    proc.stdin.close()
    proc.wait()
    print("OK:", args.saida)


if __name__ == "__main__":
    main()

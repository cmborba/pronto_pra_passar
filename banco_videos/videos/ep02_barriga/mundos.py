"""Episódio 2: Viagem ao centro da BARRIGA do Homem-Aranhudo. Mundos desenhados em vetor para o motor_longo.

quarto (sofá, comendo coxinha) -> umbigo -> estômago -> dentro da coxinha -> fábrica de gases ->
dentro de um pum -> o vazio (a porta) -> o estúdio do narrador (reviravolta: ele mora na barriga).
Tudo se move em curvas e ondas (seno, ease, mola), regra do banco.
"""
import math

import cairo

import motor as M
from motor import GM, PRETO, TAU, blob_pts, caminho_suave, clamp, contorno, ease, hexrgb, lerp, radial, rnd, ss

EV = M.EV


def calma(s, nv):
    return ss(nv["t1"] - 1.2, nv["t1"] + 0.4, s)


def apos(ev, s, dur=0.5):
    return M.back_out((s - EV[ev]) / dur) if s > EV[ev] else 0.0


# ================================================================== objetos que se repetem
def coxinha(ctx, x, y, esc=1.0, ang=0.0, mordida=False):
    R = 95
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(esc, esc)
    ctx.move_to(0, -1.75 * R)
    ctx.curve_to(0.25 * R, -1.5 * R, 1.0 * R, -0.8 * R, 1.0 * R, 0)
    ctx.arc(0, 0, R, 0, math.pi)
    ctx.curve_to(-1.0 * R, -0.8 * R, -0.25 * R, -1.5 * R, 0, -1.75 * R)
    ctx.close_path()
    contorno(ctx, radial(0, -0.3 * R, 1.7 * R, "#F9CF7A", "#DA8B2E", "#8E4C14", -0.3, -0.2), 7)
    for i in range(34):
        a, d = rnd(i, 3) * TAU, rnd(i, 4) ** 0.5
        ctx.arc(d * 0.85 * R * math.cos(a), -0.35 * R + d * 1.1 * R * math.sin(a), 3 + 3 * rnd(i, 5), 0, TAU)
        ctx.set_source_rgba(0.55, 0.28, 0.05, 0.45)
        ctx.fill()
    if mordida:
        for k in range(3):
            ctx.arc(-0.55 * R + k * 0.32 * R, -1.15 * R, 0.24 * R, 0, TAU)
        ctx.set_source_rgb(*hexrgb("#FFF0C8"))
        ctx.fill()
    ctx.restore()


def tampinha(ctx, x, y, ang, esc=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(esc, esc)
    M.ret_arredondado(ctx, -48, -110, 96, 220, 40)
    g = cairo.LinearGradient(-48, 0, 48, 0)
    g.add_color_stop_rgb(0, *hexrgb("#5E9BFF"))
    g.add_color_stop_rgb(0.5, *hexrgb("#2F6FD8"))
    g.add_color_stop_rgb(1, *hexrgb("#1A3F8C"))
    contorno(ctx, g, 8)
    M.ret_arredondado(ctx, 30, -100, 26, 170, 12)
    contorno(ctx, (0.75, 0.82, 0.95), 6)
    ctx.restore()


def carimbo(ctx, txt, x, y, t_ev, s, tam=64, cor="#E8394A", ang=-0.12):
    kc = (s - t_ev) / 0.35
    if kc <= 0:
        return
    e = 1.6 - 0.6 * ease(kc)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(e, e)
    w = M.largura_texto(ctx, txt, tam) + 40
    M.ret_arredondado(ctx, -w / 2, -tam * 0.9, w, tam * 1.2, 10)
    ctx.set_source_rgba(*hexrgb(cor), min(1, kc))
    ctx.set_line_width(8)
    ctx.stroke()
    M.texto(ctx, txt, 0, 0, tam, hexrgb(cor), 0, alpha=min(1, kc))
    ctx.restore()


def mat_corpo(p):
    m = cairo.Matrix()
    m.translate(540, 1950)
    m.rotate(p["sway"])
    m.scale(1, p["respira"])
    m.translate(-540, -1950)
    return m


# ================================================================== N0: no sofá, comendo coxinha
XF = M.xf_personagem(960, 330, 0.42)
UMBIGO = (565, 1898, 17, 12)


def pose_quarto(s, nv):
    p, _ = M.pose_aranhudo(s, 0.0, calma(s, nv))
    return p


def geo_quarto(s, nv):
    p = pose_quarto(s, nv)
    tot = mat_corpo(p).multiply(XF)
    x, y, rx, ry = UMBIGO
    cx, cy = tot.transform_point(x, y)
    return (cx, cy, rx * 0.42 * 0.75, ry * 0.42 * 0.75, 0.0)


def sofa(ctx, frente):
    if not frente:
        M.ret_arredondado(ctx, 500, 470, 920, 420, 60)
        contorno(ctx, radial(960, 560, 600, "#8A9A5A", "#5C6E3A", "#36431F", 0, -0.4), 9)
        for x in (810, 1110):
            ctx.move_to(x, 500)
            ctx.curve_to(x + 8, 600, x - 8, 700, x, 820)
            ctx.set_source_rgba(0.15, 0.2, 0.08, 0.6)
            ctx.set_line_width(6)
            ctx.stroke()
        return
    M.ret_arredondado(ctx, 470, 830, 980, 300, 40)
    contorno(ctx, radial(960, 840, 700, "#93A462", "#5C6E3A", "#2E3A18", 0, -0.5), 9)
    for x0 in (420, 1400):
        M.ret_arredondado(ctx, x0, 640, 120, 420, 50)
        contorno(ctx, radial(x0 + 60, 660, 300, "#93A462", "#5C6E3A", "#2E3A18", 0, -0.6), 9)


def mundo_quarto(ctx, s, nv, prof, u):
    M.cenario_quarto(ctx, s)
    sofa(ctx, False)
    p = pose_quarto(s, nv)
    ctx.save()
    ctx.transform(XF)
    M.desenhar_aranhudo(ctx, "A", s, 0.0, p=p)
    ctx.save()                                              # umbigo maior (é o portal)
    ctx.transform(mat_corpo(p))
    x, y, rx, ry = UMBIGO
    caminho_suave(ctx, blob_pts(x, y, rx, ry, lambda a: 1 + 0.08 * math.sin(3 * a), 24))
    contorno(ctx, radial(x, y, rx, "#3A1810", "#5A2A20", "#7A4030"), 4)
    ctx.restore()
    coxinha(ctx, 905, 1440, 0.62, 0.2 + 0.05 * math.sin(TAU * s / 3), mordida=True)
    ctx.restore()
    M.abrir_portal(ctx, s, nv, prof, u, geo_quarto(s, nv))
    sofa(ctx, True)
    tv = 0.10 + 0.05 * math.sin(TAU * s / 0.9) * math.sin(TAU * s / 2.3)   # luz da TV piscando em onda
    M.brilho(ctx, 960, 1300, 900, "#7FB2FF", tv)
    M.vinheta(ctx, forca=0.45)


# ================================================================== N1: o umbigo
PORTAL_UMB = (960, 560, 72)


def geo_umbigo(s, nv):
    x, y, r = PORTAL_UMB
    return (x, y, r * 0.78, r * 0.78, 0.0)


def fiapo(ctx, x, y, r, s, sem):
    caminho_suave(ctx, blob_pts(x, y, r * 0.8, r * 0.65, lambda a: 1 + 0.15 * math.sin(5 * a + sem), 30))
    ctx.set_source_rgba(0.55, 0.63, 0.82, 0.55)
    ctx.fill()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(48):
        a, d = rnd(sem * 50 + i) * TAU, rnd(sem * 50 + i, 1) ** 0.5 * r
        px, py = x + d * math.cos(a), y + d * math.sin(a) * 0.8
        o = 0.3 * math.sin(s * 0.9 + i)
        L = r * (0.3 + 0.4 * rnd(i, 2))
        ctx.move_to(px, py)
        ctx.curve_to(px + L * math.cos(a + 1 + o), py + L * math.sin(a + 1 + o),
                     px + L * math.cos(a - 1), py + L * math.sin(a - 1),
                     px + L * math.cos(a + o), py + L * math.sin(a + o))
        c = ("#7F95C2", "#A9B9D9", "#5D6F98")[i % 3]
        ctx.set_source_rgba(*hexrgb(c), 0.9)
        ctx.set_line_width(4 + 3 * rnd(i, 3))
        ctx.stroke()


def mundo_umbigo(ctx, s, nv, prof, u):
    resp = math.sin(TAU * s / 4.5)
    M.preencher(ctx, M.grad_radial(960, 560, 1250, [(0, "#2A0E0A"), (0.25, "#6B3328"), (0.6, "#C98A6E"),
                                                    (1, "#F2C3A6")]))
    for k in range(7):                                       # dobras da pele formando o túnel
        r = 980 * (0.8 ** k) * (1 + 0.025 * resp)
        caminho_suave(ctx, blob_pts(960, 560, r * 1.3, r * 0.85,
                                    lambda a, k=k: 1 + 0.05 * math.sin(3 * a + k + s * 0.4) + 0.03 * math.sin(7 * a - k), 56))
        c0, c1 = hexrgb("#EBB091"), hexrgb("#5A2A20")
        t = k / 6
        ctx.set_source_rgba(*(lerp(c0[i], c1[i], t) for i in range(3)), 0.45)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.3, 0.12, 0.08, 0.35)
        ctx.set_line_width(6)
        ctx.stroke()
    x, y, r = PORTAL_UMB
    luz = ss(EV["passagem"] - 0.3, EV["passagem"] + 0.8, s)
    ctx.arc(x, y, r, 0, TAU)
    ctx.set_source(radial(x, y, r, "#2A0A06", "#120504", "#070202", 0, 0))
    ctx.fill()
    if luz > 0:
        M.brilho(ctx, x, y, r * 1.2, "#FFB8C8", 0.6 * luz * (0.8 + 0.2 * math.sin(TAU * s / 1.4)))
    M.abrir_portal(ctx, s, nv, prof, u, geo_umbigo(s, nv))
    for i, (fx, fy, fr) in enumerate([(300, 820, 190), (1650, 250, 160), (1640, 880, 120), (250, 220, 120),
                                      (1180, 990, 90)]):
        fiapo(ctx, fx + 10 * math.sin(s * 0.5 + i), fy + 8 * math.cos(s * 0.4 + i), fr, s, i + 1)
    # moeda
    ctx.save()
    ctx.translate(1380, 690 + 8 * math.sin(TAU * s / 5))
    ctx.rotate(-0.3)
    ctx.scale(1, 0.72)
    ctx.arc(0, 0, 85, 0, TAU)
    contorno(ctx, radial(0, 0, 90, "#FFF0A8", "#E0B23A", "#9C7414"), 7)
    ctx.arc(0, 0, 66, 0, TAU)
    ctx.set_source_rgba(0.55, 0.4, 0.05, 0.6)
    ctx.set_line_width(4)
    ctx.stroke()
    M.texto(ctx, "25", 0, 22, 64, hexrgb("#9C7414"), 0)
    ctx.restore()
    # grão de areia
    ctx.save()
    ctx.translate(640, 330)
    ctx.rotate(0.2 * math.sin(TAU * s / 8))
    pts = [(-52, -10), (-20, -50), (30, -44), (58, 0), (36, 42), (-18, 50), (-50, 28)]
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.close_path()
    contorno(ctx, radial(0, 0, 60, "#FFF3D0", "#E9D3A0", "#B59A60"), 6)
    for q in pts[1::2]:
        ctx.move_to(0, 0)
        ctx.line_to(*q)
    ctx.set_source_rgba(1, 1, 1, 0.5)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.restore()
    # batata palha
    for i in range(14):
        ctx.save()
        ctx.translate(560 + 50 * (rnd(i, 1) - 0.5), 790 + 40 * (rnd(i, 2) - 0.5))
        ctx.rotate(rnd(i, 3) * math.pi + 0.08 * math.sin(s + i))
        M.ret_arredondado(ctx, -45, -6, 90, 12, 5)
        contorno(ctx, hexrgb("#F2C35A"), 3)
        ctx.restore()
    M.etiqueta(ctx, "FIAPO (DA CAMISETA?)", 330, 610, EV["fiapo"], s)
    M.etiqueta(ctx, "MOEDA DE 25 CENTAVOS", 1380, 820, EV["moeda"], s)
    M.etiqueta(ctx, "AREIA (PRAIA, 2015)", 640, 450, EV["areia"], s, ang=0.04)
    M.etiqueta(ctx, "BATATA PALHA (CONSERVADA)", 600, 900, EV["batata"], s)
    M.vinheta(ctx, forca=0.45)


# ================================================================== N2: o estômago
def superficie(x, s):
    return 650 + 14 * math.sin(x / 120 + s * 1.6) + 8 * math.sin(x / 53 - s * 2.3)


COX_G = (960, 600)


def pos_coxinha_grande(s, nv):
    c = 1 - calma(s, nv)
    return COX_G[0], COX_G[1] + 10 * math.sin(TAU * s / 2.6) * c, 0.06 * math.sin(TAU * s / 3.1) * c


def geo_estomago(s, nv):
    x, y, _ = pos_coxinha_grande(s, nv)
    return (x, y, 58, 58, 0.0)


def mundo_estomago(ctx, s, nv, prof, u):
    M.preencher(ctx, M.grad_radial(960, 420, 1250, [(0, "#E8798A"), (0.55, "#A8344A"), (1, "#4A0F1C")]))
    for k in range(9):                                       # dobras do estômago em onda
        y0 = 70 + k * 58
        ctx.move_to(-100, y0)
        for x in range(-100, 2040, 30):
            ctx.line_to(x, y0 + 18 * math.sin(x / 160 + k * 0.9 + s * 0.5))
        ctx.set_source_rgba(0.45, 0.06, 0.14, 0.32)
        ctx.set_line_width(12)
        ctx.stroke()
    # placa
    ctx.save()
    ctx.translate(170, 470)
    ctx.rotate(-0.08 + 0.03 * math.sin(TAU * s / 4))
    ctx.rectangle(-8, 0, 16, 300)
    ctx.set_source_rgb(*hexrgb("#6A4026"))
    ctx.fill()
    M.ret_arredondado(ctx, -120, -90, 240, 100, 12)
    contorno(ctx, (1, 0.97, 0.88), 6)
    M.texto(ctx, "PROIBIDO", 0, -48, 40, hexrgb("#D7262E"), 0)
    M.texto(ctx, "NADAR", 0, -4, 40, hexrgb("#D7262E"), 0)
    ctx.restore()
    # lago de ácido
    ctx.move_to(-300, 3000)
    for x in range(-300, 2240, 20):
        ctx.line_to(x, superficie(x, s))
    ctx.line_to(2240, 3000)
    ctx.close_path()
    g = cairo.LinearGradient(0, 620, 0, 1080)
    g.add_color_stop_rgba(0, *hexrgb("#E6F26E"), 0.96)
    g.add_color_stop_rgba(0.5, *hexrgb("#9DBB2C"), 0.96)
    g.add_color_stop_rgba(1, *hexrgb("#4F6A12"), 0.98)
    contorno(ctx, g, 6, hexrgb("#4F6A12"))
    for i in range(26):                                      # bolhas subindo e estourando
        f = (s * 0.32 + rnd(i)) % 1
        x = rnd(i, 1) * 1920
        ys = superficie(x, s)
        y = lerp(1100, ys + 6, f)
        r = 5 + 12 * f
        if f < 0.93:
            ctx.arc(x, y, r, 0, TAU)
            ctx.set_source_rgba(1, 1, 0.8, 0.45)
            ctx.set_line_width(3)
            ctx.stroke()
        else:
            k = (f - 0.93) / 0.07
            ctx.arc(x, ys, r + 22 * k, math.pi, TAU)
            ctx.set_source_rgba(1, 1, 0.8, 0.6 * (1 - k))
            ctx.set_line_width(4)
            ctx.stroke()

    def boia(x, dy=0):
        return superficie(x, s) + dy, math.atan2(superficie(x + 20, s) - superficie(x - 20, s), 40)

    for xx in (330, 1590):
        y, a = boia(xx, -40)
        coxinha(ctx, xx, y, 0.55, a)
    y, a = boia(660, -8)                                     # pastel de 3 dias
    ctx.save()
    ctx.translate(660, y)
    ctx.rotate(a)
    ctx.move_to(-110, 0)
    ctx.curve_to(-100, -95, 100, -95, 110, 0)
    ctx.close_path()
    contorno(ctx, radial(0, -30, 120, "#FFE29A", "#E8B04A", "#A8721E"), 7)
    for k in range(11):
        ctx.arc(-100 + k * 20, -4, 8, math.pi, TAU)
    ctx.set_source_rgba(0.55, 0.35, 0.08, 0.6)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.restore()
    y, a = boia(1290, -12)                                   # chiclete de 2009
    caminho_suave(ctx, blob_pts(1290, y, 46, 30, lambda q: 1 + 0.12 * math.sin(4 * q + s), 30))
    contorno(ctx, radial(1290, y, 46, "#FFC2DA", "#F27BAA", "#B2416E"), 6)
    y, a = boia(1440, -50)
    tampinha(ctx, 1440, y, 1.2 + a, 0.6)
    x, y, ang = pos_coxinha_grande(s, nv)
    coxinha(ctx, x, y, 1.0, ang)
    M.abrir_portal(ctx, s, nv, prof, u, geo_estomago(s, nv))
    k = apos("alvo", s)
    if k > 0:                                                # mira no alvo
        ctx.save()
        ctx.translate(x, y - 40)
        ctx.rotate(s * 0.6)
        ctx.scale(k, k)
        ctx.arc(0, 0, 190, 0, TAU)
        for q in range(4):
            a = q * math.pi / 2
            ctx.move_to(160 * math.cos(a), 160 * math.sin(a))
            ctx.line_to(225 * math.cos(a), 225 * math.sin(a))
        ctx.set_source_rgba(1, 0.2, 0.25, 0.85 * (1 - ss(0, 0.3, u)))
        ctx.set_line_width(8)
        ctx.stroke()
        ctx.restore()
    M.etiqueta(ctx, "3 COXINHAS INTEIRAS", 330, 500, EV["coxinhas"], s)
    M.etiqueta(ctx, "PASTEL (3 DIAS)", 660, 560, EV["pastel"], s, ang=0.05)
    M.etiqueta(ctx, "CHICLETE (2009)", 1290, 560, EV["chiclete"], s)
    M.etiqueta(ctx, "TAMPINHA (DE NOVO?!)", 1500, 430, EV["tampinha"], s, ang=0.05)
    M.vinheta(ctx, forca=0.5)


# ================================================================== N3: dentro da coxinha
TUNEL = (960, 470, 64)


def geo_coxinha(s, nv):
    x, y, r = TUNEL
    return (x, y, r * 0.8, r * 0.8, 0.0)


def rio_y(x):
    return 800 + 30 * math.sin(x / 260 + 0.5)


def fibra(ctx, pts, w):
    for lw, c in ((w + 9, "#B98E5A"), (w, "#F6E6C8"), (max(2, w * 0.25), "#FFFBF0")):
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.set_source_rgb(*hexrgb(c))
        ctx.set_line_width(lw)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()


def mundo_coxinha(ctx, s, nv, prof, u):
    M.preencher(ctx, M.grad_radial(960, 500, 1200, [(0, "#FFF1CF"), (0.45, "#F3CF8A"), (0.8, "#C98A3A"),
                                                    (1, "#6A3A12")]))
    caminho_suave(ctx, blob_pts(960, 540, 1150, 720, lambda a: 1 + 0.03 * math.sin(6 * a + s * 0.3), 64))
    ctx.set_source_rgba(0.55, 0.28, 0.08, 0.85)                # casca frita nas bordas
    ctx.set_line_width(140)
    ctx.stroke()
    for i in range(21):                                      # floresta de frango desfiado, em onda
        x0 = -40 + i * 98 + 30 * rnd(i)
        topo = -80
        base = rio_y(x0) - 50
        pts = []
        for k in range(19):
            t = k / 18
            y = lerp(topo, base, t)
            pts.append((x0 + 36 * math.sin(y / 140 + i * 1.3 + s * 0.9) * (0.3 + t), y))
        fibra(ctx, pts, 16 + 12 * rnd(i, 2))
    x, y, r = TUNEL
    ctx.arc(x, y, r * 1.25, 0, TAU)
    ctx.set_source(radial(x, y, r * 1.25, "#2A1404", "#5A3410", "#9A6A30", 0, 0))
    ctx.fill()
    M.brilho(ctx, x, y, r * 2.2, "#FFE7B0", 0.3)
    M.abrir_portal(ctx, s, nv, prof, u, geo_coxinha(s, nv))
    # rio de catupiry (o tracejado anda = correnteza)
    ctx.move_to(-200, rio_y(-200) - 70)
    for xx in range(-200, 2140, 30):
        ctx.line_to(xx, rio_y(xx) - 70)
    for xx in range(2140, -230, -30):
        ctx.line_to(xx, rio_y(xx) + 80)
    ctx.close_path()
    contorno(ctx, radial(960, 780, 1000, "#FFFFFF", "#FFF8EC", "#EADCC0", 0, 0), 7, hexrgb("#B99E70"))
    for k in range(4):
        ctx.move_to(-200, rio_y(-200) - 40 + k * 36)
        for xx in range(-200, 2140, 30):
            ctx.line_to(xx, rio_y(xx) - 40 + k * 36 + 6 * math.sin(xx / 90 + s * 2 + k))
        ctx.set_dash([60, 50], -s * (90 + 15 * k))
        ctx.set_source_rgba(0.85, 0.78, 0.62, 0.7)
        ctx.set_line_width(5)
        ctx.stroke()
    ctx.set_dash([])
    for i in range(8):                                       # fibras curtas embaixo do rio
        x0 = 60 + i * 250
        pts = [(x0 + 25 * math.sin(k * 0.6 + s + i), 1100 - k * 18) for k in range(8)]
        fibra(ctx, pts, 18)
    M.etiqueta(ctx, "RIO DE CATUPIRY", 1480, 720, EV["catupiry"], s)
    carimbo(ctx, "É REQUEIJÃO", 1480, 880, EV["requeijao"], s, 56)
    k = apos("placa", s)
    if k > 0:
        ctx.save()
        ctx.translate(330, 330 + 6 * math.sin(TAU * s / 3))
        ctx.rotate(-0.06)
        ctx.scale(k, k)
        M.ret_arredondado(ctx, -190, -70, 380, 120, 14)
        contorno(ctx, (1, 0.98, 0.9), 7)
        M.texto(ctx, "COXINHA FRESCA", 0, 14, 52, hexrgb("#D7262E"), 0)
        ctx.restore()
        carimbo(ctx, "MENTIRA", 340, 430, EV["placa"] + 1.6, s, 50)
    M.vinheta(ctx, forca=0.45)


# ================================================================== N4: a fábrica de gases
TANQUE = (960, 470, 95)


def geo_fabrica(s, nv):
    x, y, r = TANQUE
    return (x, y, r * 0.8, r * 0.8, 0.0)


def capacete(ctx, p):
    ctx.save()
    ctx.transform(GM.cabeca_xf(p))
    ctx.move_to(-300, -150)
    ctx.curve_to(-290, -420, 290, -420, 300, -150)
    ctx.close_path()
    contorno(ctx, radial(-60, -300, 330, "#FFE58A", "#F6C343", "#B8861A"), 14)
    caminho_suave(ctx, blob_pts(0, -150, 340, 40, None, 30))
    contorno(ctx, hexrgb("#E0A82A"), 12)
    ctx.restore()


def tubo_cano(ctx, pts, w):
    for lw, c in ((w + 14, PRETO), (w, hexrgb("#6F7A5A")), (w * 0.25, hexrgb("#A8B48A"))):
        ctx.move_to(*pts[0])
        ctx.curve_to(*pts[1], *pts[2], *pts[3])
        ctx.set_line_width(lw)
        ctx.set_source_rgb(*c)
        ctx.stroke()


def mundo_fabrica(ctx, s, nv, prof, u):
    g = cairo.LinearGradient(0, 0, 0, 1080)
    g.add_color_stop_rgb(0, *hexrgb("#4A4824"))
    g.add_color_stop_rgb(0.75, *hexrgb("#26240F"))
    g.add_color_stop_rgb(1, *hexrgb("#14140A"))
    M.preencher(ctx, g)
    ctx.set_source_rgba(0, 0, 0, 0.15)
    for x in range(0, 1960, 160):
        ctx.rectangle(x, -100, 6, 1000)
        ctx.fill()
    for pts in ([(-100, 150), (500, 60), (900, 260), (2050, 120)], [(-100, 420), (300, 380), (500, 200), (700, 230)],
                [(2050, 420), (1600, 380), (1450, 200), (1250, 230)]):
        tubo_cano(ctx, pts, 46)
    for i in range(10):                                      # vapor subindo em onda
        f = (s * 0.35 + rnd(i)) % 1
        x = 200 + i * 170 + 30 * math.sin(TAU * f + i)
        y = 300 - 260 * f
        ctx.arc(x, y, 20 + 50 * f, 0, TAU)
        ctx.set_source_rgba(1, 1, 0.9, 0.18 * math.sin(math.pi * f))
        ctx.fill()
    # letreiros
    M.ret_arredondado(ctx, 50, 210, 600, 160, 14)
    contorno(ctx, hexrgb("#24402A"), 7)
    M.texto(ctx, "FÁBRICA DE GASES", 350, 280, 56, hexrgb("#FED643"), 0)
    M.texto(ctx, "ARANHUDO LTDA.", 350, 340, 44, (1, 1, 1), 0)
    M.ret_arredondado(ctx, 50, 390, 420, 110, 12)
    contorno(ctx, (0.95, 0.95, 0.9), 6)
    M.texto(ctx, "DIAS SEM ACIDENTE:", 180, 458, 32, PRETO, 0)
    pisca = 0.5 + 0.5 * math.sin(TAU * s / 0.8) if s > EV["zero"] else 1.0
    M.texto(ctx, "0", 410, 468, 70, (0.85 * pisca + 0.1, 0.1, 0.12), 0)
    # chão e esteira
    ctx.rectangle(-500, 880, 3000, 800)
    ctx.set_source_rgb(*hexrgb("#1A1A0C"))
    ctx.fill()
    ctx.rectangle(-100, 790, 2120, 44)
    ctx.set_source_rgb(*hexrgb("#2E2E2A"))
    ctx.fill()
    ctx.move_to(-100, 812)
    ctx.line_to(2020, 812)
    ctx.set_dash([40, 30], -s * 120)
    ctx.set_source_rgba(1, 1, 1, 0.25)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.set_dash([])
    for x in range(0, 1960, 120):                            # roletes girando
        ctx.arc(x, 852, 20, 0, TAU)
        contorno(ctx, hexrgb("#5A5A52"), 4)
        a = s * 6
        ctx.move_to(x + 16 * math.cos(a), 852 + 16 * math.sin(a))
        ctx.line_to(x - 16 * math.cos(a), 852 - 16 * math.sin(a))
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(3)
        ctx.stroke()
    for i in range(8):                                       # bolhas de gás na esteira
        r = 30 + 12 * rnd(i, 1)
        x = (i * 290 + 120 * s) % 2300 - 200
        y = 790 - r + 4 * math.sin(TAU * s / 0.7 + i)
        caminho_suave(ctx, blob_pts(x, y, r, r * 0.95, lambda a, i=i: 1 + 0.05 * math.sin(3 * a + s * 2 + i), 24))
        contorno(ctx, radial(x, y, r, "#E6FF9A", "#8BD13A", "#3F7A12"), 4)
    # tanque do lote premium (portal)
    x, y, r = TANQUE
    brilho_t = 0.55 + 0.25 * math.sin(TAU * s / 1.5) + 0.3 * ss(EV["premium"], EV["premium"] + 1, s)
    M.brilho(ctx, x, y, 320, "#C8FF6A", 0.35 * brilho_t)
    M.ret_arredondado(ctx, x - 150, y - 175, 300, 350, 40)
    ctx.set_source_rgba(0.75, 0.95, 1, 0.15)
    ctx.fill()
    caminho_suave(ctx, blob_pts(x, y, r, r, lambda a: 1 + 0.05 * math.sin(4 * a + s * 1.5), 40))
    contorno(ctx, radial(x, y, r, "#F2FFB8", "#8BD13A", "#3F7A12"), 6)
    M.abrir_portal(ctx, s, nv, prof, u, geo_fabrica(s, nv))
    M.ret_arredondado(ctx, x - 150, y - 175, 300, 350, 40)
    ctx.set_source_rgba(0.85, 0.95, 1, 0.85 * (1 - ss(0, 0.25, u)))
    ctx.set_line_width(8)
    ctx.stroke()
    for (yy, h) in ((y - 200, 34), (y + 170, 40)):
        M.ret_arredondado(ctx, x - 175, yy, 350, h, 10)
        contorno(ctx, radial(x, yy, 300, "#C9CED6", "#8A9098", "#50565E"), 6)
    ctx.rectangle(x - 10, y - 240, 20, 40)                   # sirene em cima do tanque
    ctx.set_source_rgb(*hexrgb("#50565E"))
    ctx.fill()
    ctx.arc(x, y - 250, 26, math.pi, TAU)
    ctx.set_source_rgb(*hexrgb("#E8394A"))
    ctx.fill()
    forte = 1 + 1.5 * ss(EV["zero"], EV["zero"] + 0.3, s) * (1 - ss(EV["zero"] + 2.5, EV["zero"] + 3.5, s))
    for k in range(2):
        a = s * 3.0 + k * math.pi
        ctx.move_to(x, y - 255)
        ctx.arc(x, y - 255, 700, a - 0.18, a + 0.18)
        ctx.close_path()
        ctx.set_source_rgba(1, 0.2, 0.2, 0.06 * forte)
        ctx.fill()
    k = apos("premium", s)
    if k > 0:
        ctx.save()
        ctx.translate(x, y + 260)
        ctx.scale(k, k)
        M.ret_arredondado(ctx, -230, -46, 460, 92, 12)
        contorno(ctx, hexrgb("#FED643"), 6)
        M.texto(ctx, "LOTE PREMIUM", 0, 0, 44, hexrgb("#7A1E10"), 0)
        M.texto(ctx, "FEIJOADA DE DOMINGO", 0, 34, 26, hexrgb("#7A1E10"), 0)
        ctx.restore()
    # bactérias operárias de capacete
    for i, (bx, esc, esp) in enumerate([(180, 0.15, False), (420, 0.15, True), (650, 0.14, False),
                                        (1280, 0.14, True), (1510, 0.15, False), (1750, 0.15, True)]):
        p, _ = M.pose_aranhudo(s, 0.0, 0.0, falando=False, fase=i * 41.0, humor=False)
        p["bob"] += 14 * math.sin(TAU * s / 0.8 + i)          # trabalhando no ritmo da máquina
        m = cairo.Matrix()
        m.translate(bx, 915)
        m.scale(-esc if esp else esc, esc)
        m.translate(-540, -2120)
        ctx.save()
        ctx.transform(m)
        M.desenhar_aranhudo(ctx, "B", s, 0.0, p=p, fase=i * 41.0)
        capacete(ctx, p)
        ctx.restore()
    M.etiqueta(ctx, "OPERÁRIAS (3 TURNOS)", 420, 600, EV["operarias"], s)
    M.vinheta(ctx, forca=0.5)


# ================================================================== N5: dentro de um pum
def metano(ctx, x, y, esc, ang, s, i, chapeu=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(esc, esc)
    hs = []
    for k in range(4):
        a = ang + k * math.pi / 2 + 0.25 * math.sin(s * 2 + k + i)
        hs.append((95 * math.cos(a), 95 * math.sin(a) * 0.85))
    for hx, hy in hs:
        ctx.move_to(0, 0)
        ctx.line_to(hx, hy)
        ctx.set_source_rgb(*hexrgb("#9A9A90"))
        ctx.set_line_width(14)
        ctx.stroke()
    for hx, hy in hs:
        ctx.arc(hx, hy, 34, 0, TAU)
        contorno(ctx, radial(hx, hy, 34, "#FFFFFF", "#E8E8E0", "#A8A89C"), 5)
    ctx.arc(0, 0, 52, 0, TAU)
    contorno(ctx, radial(0, 0, 55, "#8A8A8A", "#3A3A3A", "#111111"), 6)
    for lado in (-1, 1):
        ctx.arc(lado * 18, -10, 11, 0, TAU)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        ctx.arc(lado * 18 + 2, -9, 5, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.fill()
    ctx.arc(0, 8, 22, 0.15 * math.pi, 0.85 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.set_line_width(5)
    ctx.stroke()
    if chapeu > 0:                                           # chapéu de festa
        ctx.save()
        ctx.translate(0, -48)
        ctx.rotate(0.25)
        ctx.scale(chapeu, chapeu)
        ctx.move_to(-26, 0)
        ctx.line_to(0, -70)
        ctx.line_to(26, 0)
        ctx.close_path()
        contorno(ctx, hexrgb(("#F2729B", "#FED643", "#57C27A", "#5E9BFF")[i % 4]), 4)
        ctx.arc(0, -72, 9, 0, TAU)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        ctx.restore()
    ctx.restore()


def geo_pum(s, nv):
    return (960, 540, 58, 58, 0.0)


def mundo_pum(ctx, s, nv, prof, u):
    M.preencher(ctx, M.grad_radial(960, 540, 1250, [(0, "#DDF29A"), (0.4, "#9CC64E"), (0.8, "#4C6E1E"),
                                                    (1, "#1C2A0A")]))
    for i in range(10):                                      # névoa
        x = rnd(i) * 1920 + 60 * math.sin(TAU * s / 13 + i)
        y = rnd(i, 1) * 1080 + 40 * math.cos(TAU * s / 11 + i)
        M.brilho(ctx, x, y, 260 + 120 * rnd(i, 2), "#F4FFD0", 0.22)
    for i in range(16):                                      # linhas de cheiro subindo em onda
        f = (s * 0.25 + rnd(i, 3)) % 1
        x0, y0 = rnd(i, 4) * 1920, 1150 - f * 1300
        ctx.move_to(x0, y0)
        for k in range(1, 25):
            t = k / 24
            ctx.line_to(x0 + 20 * math.sin(t * 4 * math.pi + s * 3 + i), y0 - t * 170)
        ctx.set_source_rgba(0.22, 0.38, 0.08, 0.35 * math.sin(math.pi * f))
        ctx.set_line_width(7)
        ctx.stroke()
    danca = 0.3 + 0.7 * ss(EV["dancando"] - 0.5, EV["dancando"] + 0.5, s)
    chapeu = M.back_out((s - EV["reuniao"] + 2.0) / 0.5) if s > EV["reuniao"] - 2.0 else 0.0
    for i, (x, y, e) in enumerate([(300, 300, 0.9), (640, 840, 0.8), (1480, 280, 0.95), (1300, 820, 0.8),
                                   (180, 700, 0.7), (780, 210, 0.7), (1150, 190, 0.65), (1760, 560, 0.75)]):
        metano(ctx, x + 18 * danca * math.sin(TAU * s / 1.1 + i), y + 25 * danca * math.sin(TAU * s / 0.9 + i),
               e, 0.5 * danca * math.sin(TAU * s / 1.3 + i), s, i, chapeu)
    c = 1 - calma(s, nv)
    metano(ctx, 960, 540, 1.5, 0.5 * danca * math.sin(TAU * s / 1.3) * c, s, 9, chapeu * c)
    M.abrir_portal(ctx, s, nv, prof, u, geo_pum(s, nv))
    M.etiqueta(ctx, "METANO (CH4)", 960, 330, EV["metano"], s, 40)
    M.vinheta(ctx, forca=0.45)


# ================================================================== N6: o vazio e a porta
PORTA = (960, 560)


def geo_vazio(s, nv):
    return (PORTA[0], PORTA[1], 40, 72, 0.0)


def mundo_vazio(ctx, s, nv, prof, u):
    M.preencher(ctx, M.grad_radial(960, 560, 1200, [(0, "#17142E"), (0.5, "#07061A"), (1, "#020208")]))
    for i in range(90):
        x = rnd(i) * 1920 + 15 * math.sin(s * 0.2 + i)
        y = rnd(i, 1) * 1080 + 15 * math.cos(s * 0.17 + i)
        ctx.arc(x, y, 1 + 1.5 * rnd(i, 2), 0, TAU)
        ctx.set_source_rgba(0.8, 0.85, 1, 0.2 + 0.4 * math.sin(s * (0.4 + rnd(i, 3)) + i) ** 2)
        ctx.fill()
    k = apos("porta", s, 0.7)
    if k > 0:
        x, y = PORTA
        abre = ease((s - EV["abre"] - 0.2) / 1.0) if s > EV["abre"] else 0.0
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(k, k)
        M.brilho(ctx, 0, 95, 220, "#FFD27A", 0.25 + 0.5 * abre)
        ctx.rectangle(-45, -80, 90, 165)                      # vão da porta: luz quente lá dentro
        ctx.set_source(radial(0, 0, 120, "#FFF6D8", "#FFD27A", "#E8A040", 0, 0))
        ctx.fill()
        ctx.restore()
        ctx.save()
        M.abrir_portal(ctx, s, nv, prof, u, geo_vazio(s, nv))
        ctx.restore()
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(k, k)
        ctx.rectangle(-55, -90, 110, 180)
        ctx.set_source_rgb(*hexrgb("#6A4026"))
        ctx.set_line_width(14)
        ctx.stroke()
        larg = 90 * (1 - 0.85 * abre)                         # folha abrindo na dobradiça
        ctx.rectangle(-45, -80, larg, 165)
        contorno(ctx, radial(-20, -20, 140, "#B5773F", "#8A5530", "#5A3418"), 5)
        if larg > 30:
            for yy in (-62, 8):
                ctx.rectangle(-45 + larg * 0.15, yy, larg * 0.7, 56)
                ctx.set_source_rgba(0, 0, 0, 0.2)
                ctx.set_line_width(4)
                ctx.stroke()
            ctx.arc(-45 + larg * 0.82, 6, 6, 0, TAU)
            ctx.set_source_rgb(*hexrgb("#F2C94A"))
            ctx.fill()
            M.ret_arredondado(ctx, -45 + larg * 0.12, -40, larg * 0.76, 30, 4)
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill()
            M.texto(ctx, "NARRADOR", -45 + larg / 2, -19, 15, PRETO, 0)
        ctx.rectangle(-45, 84, 90, 4)                         # luz por baixo da porta
        ctx.set_source_rgba(1, 0.85, 0.5, 0.9 * (1 - abre))
        ctx.fill()
        kt = apos("tapete", s)
        if kt > 0:
            ctx.save()
            ctx.translate(0, 112)
            ctx.scale(kt, kt)
            M.ret_arredondado(ctx, -80, -16, 160, 34, 8)
            contorno(ctx, hexrgb("#8E2A2A"), 4)
            M.texto(ctx, "BEM-VINDO", 0, 10, 24, hexrgb("#FFE2A0"), 0)
            ctx.restore()
        ctx.restore()
    # falso final: "FIM" entra... e cai quando ele pede para abrir
    if s > EV["obrigado"]:
        kf = M.back_out((s - EV["obrigado"]) / 0.6)
        cai = ease((s - EV["abre"]) / 1.2) if s > EV["abre"] else 0.0
        ctx.save()
        ctx.translate(960, 300 + 900 * cai ** 2)
        ctx.rotate(0.7 * cai)
        ctx.scale(kf, kf)
        M.texto(ctx, "FIM", 0, 0, 200, (1, 1, 1), 14, alpha=1 - cai)
        M.texto(ctx, "OBRIGADO POR ASSISTIR", 0, 70, 46, hexrgb("#FED643"), 8, alpha=1 - cai)
        ctx.restore()
    M.vinheta(ctx, forca=0.5)


# ================================================================== N7: o estúdio do narrador
def humor_narrador(s):
    peso, alvo = 0.0, "neutro"
    for f in M.FALAS:
        if f["quem"] != "N" or f["nivel"] != "estudio":
            continue
        w = ss(f["t0"] - 0.3, f["t0"] + 0.2, s) * (1 - ss(f["t1"] + 0.3, f["t1"] + 0.9, s))
        if w > peso:
            peso, alvo = w, f["humor"]
    palpebra = {"sighs": 0.55, "dry": 0.4, "proud": 0.75}.get(alvo, 0.0) * peso
    return palpebra, alvo


def narrador(ctx, s):
    x, y = 840, 640
    resp = 1 + 0.02 * math.sin(TAU * s / 3.5)
    vira = ss(EV["descobriram"] - 0.2, EV["descobriram"] + 0.6, s)
    pal, humor = humor_narrador(s)
    ctx.save()
    ctx.translate(x, y + 6 * math.sin(TAU * s / 3.5))
    ctx.scale(resp, 1 / resp)
    pts = blob_pts(0, 40, 240, 270, lambda a: 1 + 0.03 * math.sin(5 * a + s * 0.8) + 0.02 * math.sin(9 * a - s), 60)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (px, py) in enumerate(pts):                       # cílios ondulando
        a = TAU * i / len(pts)
        o = 0.5 * math.sin(s * 2.2 + i * 0.7)
        ctx.move_to(px, py)
        ctx.curve_to(px + math.cos(a + o * 0.4) * 22, py + math.sin(a + o * 0.4) * 22,
                     px + math.cos(a - o * 0.3) * 32, py + math.sin(a - o * 0.3) * 32,
                     px + math.cos(a) * 44, py + math.sin(a) * 44)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(6)
        ctx.stroke()
    caminho_suave(ctx, pts)
    contorno(ctx, radial(-40, -60, 300, "#B8F0DA", "#7CC6B0", "#3E8A72", -0.3, -0.4), 12)
    ctx.move_to(-250, -40)                                   # fone de ouvido
    ctx.curve_to(-250, -360, 250, -360, 250, -40)
    ctx.set_source_rgb(*hexrgb("#2A2A30"))
    ctx.set_line_width(26)
    ctx.stroke()
    for lado in (-1, 1):
        M.ret_arredondado(ctx, lado * 250 - 34, -80, 68, 120, 26)
        contorno(ctx, radial(lado * 250, -20, 70, "#5A5A66", "#2A2A30", "#111111"), 6)
        ctx.rectangle(lado * 250 - 34 * (lado < 0) - 0 * (lado > 0), -40, 8 * lado, 40)
    olhar = (lerp(26, 0, vira), lerp(10, 0, vira))
    piscada = math.exp(-((s % 5.1) - 4.95) ** 2 / 0.003)
    for lado in (-1, 1):                                     # óculos
        cx = lado * 75
        ctx.arc(cx, -30, 54, 0, TAU)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        ctx.arc(cx + olhar[0], -30 + olhar[1], 15, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.fill()
        fecha = max(pal, piscada)
        if fecha > 0.02:
            ctx.save()
            ctx.arc(cx, -30, 54, 0, TAU)
            ctx.clip()
            ctx.rectangle(cx - 60, -90, 120, 120 * fecha)
            ctx.set_source_rgb(*hexrgb("#7CC6B0"))
            ctx.fill()
            ctx.restore()
        ctx.arc(cx, -30, 54, 0, TAU)
        ctx.set_source_rgba(0.6, 0.85, 1, 0.18)
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(11)
        ctx.stroke()
        sob = -110 - 12 * vira * (1 - ss(EV["descobriram"] + 3, EV["descobriram"] + 4, s)) + 6 * pal
        ctx.move_to(cx - 40, sob + lado * 3 * (humor == "dry"))
        ctx.curve_to(cx - 15, sob - 12, cx + 15, sob - 12, cx + 40, sob - lado * 3 * (humor == "dry"))
        ctx.set_line_width(9)
        ctx.stroke()
    ctx.move_to(-22, -30)
    ctx.line_to(22, -30)
    ctx.set_line_width(9)
    ctx.stroke()
    if vira > 0:                                             # bochecha corada ao ser descoberto
        for lado in (-1, 1):
            ctx.save()
            ctx.translate(lado * 135, 45)
            ctx.scale(1, 0.55)
            ctx.arc(0, 0, 36, 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(1, 0.45, 0.55, 0.45 * vira)
            ctx.fill()
    b = M.boca_em(s, "N")
    ctx.save()
    ctx.translate(0, 132)
    ctx.scale(1, 0.2 + 0.9 * b)
    ctx.arc(0, 0, 46, 0, TAU)
    ctx.restore()
    ctx.set_source_rgb(*hexrgb("#5A1418"))
    ctx.fill()
    onda = 4 * b * math.sin(TAU * s * 3)
    for lado in (-1, 1):                                     # bigode
        caminho_suave(ctx, blob_pts(lado * 45, 52 + onda * lado, 62, 26,
                                    lambda a, l=lado: 1 + 0.12 * math.sin(6 * a + l), 30))
        contorno(ctx, radial(lado * 45, 55, 66, "#7A4A2A", "#4A2A18", "#2A160A"), 5)
    ctx.restore()


def mundo_estudio(ctx, s, nv, prof, u):
    M.preencher(ctx, cairo.SolidPattern(*hexrgb("#2C3048")))
    for i in range(-1, 26):                                  # espuma acústica
        for j in range(-1, 15):
            x, y = i * 80, j * 80
            ctx.arc(x + 28, y + 28, 22, 0, TAU)
            ctx.set_source_rgba(1, 1, 1, 0.06)
            ctx.fill()
            ctx.arc(x + 52, y + 52, 22, 0, TAU)
            ctx.set_source_rgba(0, 0, 0, 0.14)
            ctx.fill()
    M.brilho(ctx, 1500, 250, 700, "#FFB45A", 0.25)
    M.ret_arredondado(ctx, 180, 90, 300, 110, 16)              # NO AR
    luz = 0.75 + 0.25 * math.sin(TAU * s / 1.6)
    ctx.set_source_rgb(0.85 * luz, 0.12, 0.12)
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(6)
    ctx.stroke()
    M.brilho(ctx, 330, 145, 260, "#FF4A4A", 0.25 * luz)
    M.texto(ctx, "NO AR", 330, 170, 70, (1, 1, 1), 0)
    ctx.save()                                               # quadro: o narrador é fã
    ctx.translate(1520, 330)
    ctx.rotate(0.05)
    ctx.rectangle(-120, -140, 240, 280)
    contorno(ctx, radial(0, 0, 200, "#FFE7A0", "#D9A23A", "#8A5A14"), 6)
    ctx.rectangle(-95, -115, 190, 230)
    ctx.set_source(M.grad_radial(0, 0, 160, [(0, "#FFC46B"), (1, "#E8632B")]))
    ctx.fill()
    ctx.save()
    ctx.rectangle(-95, -115, 190, 230)
    ctx.clip()
    ctx.scale(0.26, 0.26)
    ctx.translate(-540, -700)
    p, tau = M.pose_aranhudo(s, humor=False, falando=False)
    p.update({"olho_d": 0.2, "sorriso": 1.0, "olhar_mao": 0.0, "alvo_local": (0, 0)})
    GM.corpo(ctx, "A", tau, p)
    GM.cabeca(ctx, "A", tau, p)
    ctx.restore()
    M.texto(ctx, "MEU ÍDOLO", 0, 182, 40, (1, 1, 1), 7)
    ctx.restore()
    narrador(ctx, s)
    # mesa, microfone, café, roteiro
    ctx.move_to(-200, 790)
    ctx.line_to(2120, 790)
    ctx.line_to(2120, 1300)
    ctx.line_to(-200, 1300)
    ctx.close_path()
    g = cairo.LinearGradient(0, 790, 0, 1080)
    g.add_color_stop_rgb(0, *hexrgb("#8A5530"))
    g.add_color_stop_rgb(1, *hexrgb("#4A2A14"))
    contorno(ctx, g, 8)
    ctx.move_to(-200, 800)
    ctx.line_to(2120, 800)
    ctx.set_source_rgba(1, 0.85, 0.6, 0.35)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.save()
    ctx.translate(470, 770)
    ctx.rotate(-0.08)
    for k in range(4):
        ctx.rectangle(-110 + k * 3, -k * 9, 220, 70)
        contorno(ctx, (0.97, 0.96, 0.92), 4)
    M.texto(ctx, "ROTEIRO", 10, -2, 40, hexrgb("#D7262E"), 0)
    ctx.restore()
    ctx.move_to(1700, 800)                                   # braço do microfone
    ctx.curve_to(1700, 520, 1300, 420, 1250, 520)
    ctx.set_source_rgb(*hexrgb("#1E1E24"))
    ctx.set_line_width(16)
    ctx.stroke()
    ctx.save()
    ctx.translate(1250, 560)
    ctx.rotate(0.5)
    M.ret_arredondado(ctx, -38, -75, 76, 150, 36)
    contorno(ctx, radial(-10, -30, 90, "#D0D4DC", "#8A9098", "#4A4E56"), 6)
    for k in range(6):
        ctx.move_to(-30, -50 + k * 16)
        ctx.line_to(30, -50 + k * 16)
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.restore()
    ctx.arc(1170, 600, 75, 0, TAU)                           # pop filter
    ctx.set_source_rgba(0.1, 0.1, 0.12, 0.35)
    ctx.fill_preserve()
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.save()                                               # caneca com vapor em onda
    ctx.translate(1420, 760)
    M.ret_arredondado(ctx, -45, -70, 90, 100, 14)
    contorno(ctx, hexrgb("#D7262E"), 6)
    ctx.arc(55, -20, 24, -math.pi / 2, math.pi / 2)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(9)
    ctx.stroke()
    GM.aranha_desenhada(ctx, 0, -22, 0.3)
    for k in range(3):
        f = (s * 0.5 + k / 3) % 1
        ctx.move_to(-20 + k * 20, -80 - 80 * f)
        ctx.curve_to(-5 + k * 20, -100 - 80 * f, -35 + k * 20, -120 - 80 * f, -20 + k * 20, -140 - 80 * f)
        ctx.set_source_rgba(1, 1, 1, 0.35 * math.sin(math.pi * f))
        ctx.set_line_width(6)
        ctx.stroke()
    ctx.restore()
    M.vinheta(ctx, forca=0.4)


MUNDOS = {"quarto": mundo_quarto, "umbigo": mundo_umbigo, "estomago": mundo_estomago, "coxinha": mundo_coxinha,
          "fabrica": mundo_fabrica, "pum": mundo_pum, "vazio": mundo_vazio, "estudio": mundo_estudio}
GEOS = {"quarto": geo_quarto, "umbigo": geo_umbigo, "estomago": geo_estomago, "coxinha": geo_coxinha,
        "fabrica": geo_fabrica, "pum": geo_pum, "vazio": geo_vazio}

"""Episódio 3: O ritual do acasalamento. O Homem-Aranhudo se apaixona pela Kelly, a moça do caixa 3.

mercado (plano geral) -> caixa 3 (a fila) -> balcão (a cantada) -> o suvaco (a floresta) -> a tatuagem
(Jeferson) -> o coração dela -> o desfecho de volta no balcão (o número é do mercado).
HUD próprio: PAIXÔMETRO. Tudo em curvas e ondas (seno, ease, mola), regra do banco.
"""
import math

import cairo

import motor as M
from motor import PRETO, TAU, blob_pts, caminho_suave, clamp, contorno, ease, hexrgb, lerp, radial, rnd, ss

EV = M.EV
M.EXPR.update({
    "flirty": (0.75, 0.30, 0.95, 0.10, -6, (10, 0), 0),
    "gasps": (1.5, 1.5, 0.15, 0.70, 0, None, 0.2),
    "sad": (0.7, 0.7, -0.8, 0.10, 6, (0, 10), 0),
})


def ev(nome, s, dur=0.5):
    return M.back_out((s - EV[nome]) / dur) if s > EV[nome] else 0.0


def janela(s, a, b, sobe=0.4, desce=0.5):
    return ss(a - sobe, a, s) * (1 - ss(b, b + desce, s))


def calma(s, nv):
    return ss(nv["t1"] - 1.2, nv["t1"] + 0.4, s)


def tubo(ctx, pts, w, cor, lw=8):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for larg, c in ((w + 2 * lw, PRETO), (w, cor)):
        ctx.move_to(*pts[0])
        if len(pts) == 3:
            ctx.curve_to(*pts[1], *pts[1], *pts[2])
        else:
            for q in pts[1:]:
                ctx.line_to(*q)
        ctx.set_source_rgb(*c)
        ctx.set_line_width(larg)
        ctx.stroke()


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


def coracao_path(ctx, x, y, r):
    ctx.move_to(x, y + r * 0.95)
    ctx.curve_to(x - r * 1.5, y - r * 0.1, x - r * 0.75, y - r * 1.25, x, y - r * 0.45)
    ctx.curve_to(x + r * 0.75, y - r * 1.25, x + r * 1.5, y - r * 0.1, x, y + r * 0.95)
    ctx.close_path()


def coracoes_subindo(ctx, x, y, t0, s, n=6, esc=1.0):
    if s < t0:
        return
    for i in range(n):
        f = (s - t0) * 0.6 - i * 0.18
        if not 0 < f < 1.4:
            continue
        hx = x + esc * (40 * math.sin(f * 5 + i * 2) + (i - n / 2) * 18)
        hy = y - esc * 260 * f
        coracao_path(ctx, hx, hy, esc * (16 + 6 * rnd(i)))
        ctx.set_source_rgba(1, 0.3, 0.45, max(0, 1 - f / 1.4))
        ctx.fill()


# ================================================================== a Kelly
KELLY_HUMOR = {"bored": (0.52, 0, 0, 0), "suspicious": (0.62, 1, 0, 0), "annoyed": (0.6, -1, 0, 0),
               "shy": (0.35, 0.3, 1, 0.8), "dry": (0.6, 0, 0, 0), "shouting": (0.05, 0.6, 0, 0),
               "sighs": (0.75, 0, 0, 0), "chewing gum": (0.5, 0, 0.2, 0)}


def humor_kelly(s):
    """(pálpebra 0-1, sobrancelha -1..1, sorriso, rubor) misturados pela fala da Kelly."""
    base = [0.5, 0.0, 0.0, 0.0]
    peso, alvo = 0.0, None
    for f in M.FALAS:
        if f["quem"] != "K":
            continue
        w = ss(f["t0"] - 0.3, f["t0"] + 0.2, s) * (1 - ss(f["t1"] + 0.3, f["t1"] + 1.0, s))
        if w > peso:
            peso, alvo = w, KELLY_HUMOR.get(f["humor"], base)
    if alvo is None:
        return base
    return [lerp(base[i], alvo[i], peso) for i in range(4)]


def kelly(ctx, s, x, y, esc, braco=0.0, bola=0.0, olhar=(0.0, 0.0), extra=None, falando=True):
    """Kelly com o pescoço em (x, y). braco: 0 apoiado, 1 levantado (mostra o suvaco). bola: raio do chiclete."""
    extra = extra or {}
    pal, sob, sorri, rubor = humor_kelly(s) if falando else (0.5, 0, 0, 0)
    b = M.boca_em(s, "K") if falando else 0.0
    masca = 0.0 if b > 0.05 or bola > 5 else 0.5 + 0.5 * math.sin(TAU * s * 1.7)
    resp = 1 + 0.012 * math.sin(TAU * s / 3.8)
    ctx.save()
    ctx.translate(x, y + 4 * math.sin(TAU * s / 3.8))
    ctx.scale(esc, esc * resp)
    ctx.rotate(0.03 * math.sin(TAU * s / 5.3))
    pele, pele_s = "#F3C6A2", "#C98C66"
    # cabelo de trás (volume platinado)
    caminho_suave(ctx, blob_pts(0, -240, 235, 235, lambda a: 1 + 0.06 * math.sin(5 * a + s * 0.8), 50))
    contorno(ctx, radial(-40, -300, 260, "#FFF8DC", "#F0E2A8", "#C9B26A"), 9)
    # tronco com a camisa do mercado
    ctx.move_to(-215, 40)
    ctx.curve_to(-250, 200, -240, 380, -230, 470)
    ctx.line_to(230, 470)
    ctx.curve_to(240, 380, 250, 200, 215, 40)
    ctx.curve_to(120, -10, -120, -10, -215, 40)
    ctx.close_path()
    contorno(ctx, radial(-60, 80, 400, "#4FBF7A", "#2E8B57", "#1C5A38"), 9)
    for lado in (-1, 1):                                          # gola polo
        ctx.move_to(0, 18)
        ctx.line_to(lado * 70, -10)
        ctx.line_to(lado * 58, 60)
        ctx.close_path()
        contorno(ctx, hexrgb("#24704A"), 6)
    M.ret_arredondado(ctx, -175, 120, 120, 54, 10)                # crachá
    contorno(ctx, (1, 1, 1), 5)
    M.texto(ctx, "KELLY", -115, 158, 34, hexrgb("#2E8B57"), 0)
    # pescoço e cabeça
    ctx.rectangle(-42, -70, 84, 90)
    contorno(ctx, hexrgb(pele), 6)
    caminho_suave(ctx, blob_pts(0, -190, 145, 165, lambda a: 1 + 0.03 * math.sin(3 * a + 1), 50))
    contorno(ctx, radial(-40, -240, 200, "#FFE0C4", pele, pele_s), 9)
    # franja platinada com 3 dedos de raiz preta
    ctx.save()
    caminho_suave(ctx, blob_pts(0, -300, 175, 110, lambda a: 1 + 0.08 * math.sin(4 * a), 40))
    ctx.clip_preserve()
    g = cairo.LinearGradient(0, -410, 0, -230)
    g.add_color_stop_rgb(0, *hexrgb("#3A2618"))
    g.add_color_stop_rgb(0.42, *hexrgb("#5A3E26"))
    g.add_color_stop_rgb(0.55, *hexrgb("#F4E9B8"))
    g.add_color_stop_rgb(1, *hexrgb("#E8D592"))
    ctx.set_source(g)
    ctx.fill()
    ctx.restore()
    caminho_suave(ctx, blob_pts(0, -300, 175, 110, lambda a: 1 + 0.08 * math.sin(4 * a), 40))
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(9)
    ctx.stroke()
    if extra.get("raiz", 0) > 0:
        M.brilho(ctx, 0, -360, 120, "#FFE36A", 0.5 * extra["raiz"])
    # argolas
    for lado in (-1, 1):
        ctx.arc(lado * 140, -130 + 6 * math.sin(TAU * s / 1.3 + lado), 30, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(12)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*hexrgb("#F2C94A"))
        ctx.set_line_width(6)
        ctx.stroke()
    # olhos entediados (pálpebra pesada + delineado gatinho)
    ox, oy = olhar
    piscada = M.piscar(s, 7, M.TROCAS.get("K", ()) if falando else ())
    for lado in (-1, 1):
        cx, cy = lado * 55, -200
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1, 0.85)
        ctx.arc(0, 0, 36, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        ctx.arc(cx + ox * 14, cy + 4 + oy * 8, 15, 0, TAU)
        ctx.set_source_rgb(*hexrgb("#3A6A4A"))
        ctx.fill()
        ctx.arc(cx + ox * 14, cy + 4 + oy * 8, 8, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.fill()
        fecha = max(pal, piscada)
        lid_y = cy - 32 + 62 * fecha
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1, 0.85)
        ctx.arc(0, 0, 37, 0, TAU)
        ctx.restore()
        ctx.clip()
        ctx.rectangle(cx - 45, cy - 50, 90, lid_y - (cy - 50))
        ctx.set_source_rgb(*hexrgb("#C9A0E0"))                     # sombra lilás
        ctx.fill()
        ctx.reset_clip()
        ctx.move_to(cx - 38, lid_y)
        ctx.line_to(cx + 38, lid_y)
        ctx.line_to(cx + lado * 52, lid_y - 14)                    # gatinho
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(7)
        ctx.stroke()
        for k in range(4):                                         # cílios
            px = cx - 26 + k * 17
            ctx.move_to(px, lid_y)
            ctx.line_to(px + lado * 4 - 3, lid_y - 16)
            ctx.set_line_width(4)
            ctx.stroke()
        sy = cy - 58 - 14 * sob * (lado > 0) + 6 * (sob < 0)
        ctx.move_to(cx - 30, sy + 6 * (sob < 0) * lado)
        ctx.curve_to(cx - 10, sy - 10, cx + 10, sy - 10, cx + 32, sy - 6 * (sob < 0) * lado)
        ctx.set_line_width(7)
        ctx.stroke()
    if rubor > 0.02:
        for lado in (-1, 1):
            ctx.save()
            ctx.translate(lado * 85, -140)
            ctx.scale(1, 0.55)
            ctx.arc(0, 0, 34, 0, TAU)
            ctx.restore()
            ctx.set_source_rgba(1, 0.4, 0.5, 0.5 * rubor)
            ctx.fill()
    ctx.move_to(-8, -180)                                          # nariz
    ctx.curve_to(-14, -150, 0, -140, 12, -146)
    ctx.set_source_rgb(*hexrgb(pele_s))
    ctx.set_line_width(5)
    ctx.stroke()
    # boca mascando (desliza de lado em onda) ou falando
    mx = 10 * masca * math.sin(TAU * s * 0.85)
    abre = max(0.08 + 0.85 * b, 0.10 + 0.18 * masca)
    ctx.save()
    ctx.translate(mx, -105)
    ctx.scale(1, abre)
    ctx.arc(0, 0, 34, 0, TAU)
    ctx.restore()
    ctx.set_source_rgb(*hexrgb("#6A1426"))
    ctx.fill()
    ctx.move_to(mx - 40, -105 - 3)
    ctx.curve_to(mx - 15, -105 - 36 * abre - 6, mx + 15, -105 - 36 * abre - 6, mx + 40, -105 - 3)
    ctx.curve_to(mx + 15, -105 + 36 * abre + 6 + 8 * sorri, mx - 15, -105 + 36 * abre + 6 + 8 * sorri, mx - 40, -105 - 3)
    ctx.set_source_rgb(*hexrgb("#E0607E"))
    ctx.set_line_width(9)
    ctx.stroke()
    if bola > 3:                                                   # bola de chiclete
        r = bola
        ctx.arc(mx, -105 + r * 0.15, r, 0, TAU)
        ctx.set_source(radial(mx - r * 0.3, -105 - r * 0.2, r * 1.1, "#FFD6EA", "#FF8AC2", "#E0559A"))
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(6)
        ctx.stroke()
        ctx.arc(mx - r * 0.35, -105 - r * 0.25, r * 0.18, 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.7)
        ctx.fill()
    if extra.get("estouro", 0) > 0:                                # pedaços de chiclete na cara
        k = extra["estouro"]
        for i in range(7):
            a = i / 7 * TAU
            caminho_suave(ctx, blob_pts(mx + 70 * math.cos(a) * k, -110 + 50 * math.sin(a) * k, 20, 12, None, 14))
            ctx.set_source_rgba(1, 0.55, 0.76, 1 - 0.5 * k)
            ctx.fill()
    # braço esquerdo (da tela): apoiado no balcão, com tatuagens
    ombro_e = (-205, 60)
    mao_e = extra.get("mao_e", (-110, 330))
    cot_e = (-290, 250)
    tubo(ctx, [ombro_e, cot_e, mao_e], 62, hexrgb(pele))
    ctx.move_to(-205, 60)
    ctx.curve_to(-250, 70, -265, 120, -262, 150)
    ctx.line_to(-200, 150)
    ctx.close_path()
    contorno(ctx, hexrgb("#2E8B57"), 6)
    tx, ty = lerp(cot_e[0], mao_e[0], 0.55), lerp(cot_e[1], mao_e[1], 0.55)
    M.texto(ctx, "MÃE", tx, ty + 10, 30, hexrgb("#1A3050"), 0)
    estrela(ctx, lerp(ombro_e[0], cot_e[0], 0.65) - 6, lerp(ombro_e[1], cot_e[1], 0.65) + 8, 18)
    ctx.arc(mao_e[0], mao_e[1], 36, 0, TAU)
    contorno(ctx, hexrgb(pele), 7)
    # braço direito: apoiado (0) ou levantado (1) mostrando o suvaco
    ombro = (205, 60)
    mao_d = (lerp(150, 330, braco), lerp(330, -420, braco))
    cot = (lerp(300, 420, braco), lerp(250, -120, braco))
    if braco > 0.4:                                                # o suvaco e a floresta
        k = ss(0.4, 0.9, braco)
        caminho_suave(ctx, blob_pts(232, 70, 48 * k, 40 * k, None, 24))
        ctx.set_source_rgb(*hexrgb(pele_s))
        ctx.fill()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(26):
            a0 = rnd(i, 7) * TAU
            px, py = 232 + 30 * k * math.cos(a0), 70 + 22 * k * math.sin(a0)
            o = 0.6 * math.sin(s * 3 + i)
            L = 26 * k
            ctx.move_to(px, py)
            ctx.curve_to(px + L * math.cos(a0 + 1 + o), py + L * math.sin(a0 + 1 + o),
                         px + L * math.cos(a0 - 1), py + L * math.sin(a0 - 1), px + L * math.cos(a0 + o) * 1.3,
                         py + L * math.sin(a0 + o) * 1.3)
            ctx.set_source_rgb(*hexrgb("#4A3020"))
            ctx.set_line_width(4)
            ctx.stroke()
    tubo(ctx, [ombro, cot, mao_d], 62, hexrgb(pele))
    ctx.move_to(205, 60)
    ctx.curve_to(250, 70, 265, 120, 262, 150)
    ctx.line_to(200, 150)
    ctx.close_path()
    contorno(ctx, hexrgb("#2E8B57"), 6)
    hx, hy = lerp(ombro[0], cot[0], 0.55), lerp(ombro[1], cot[1], 0.55)
    tatuagem_coracao(ctx, hx, hy, 24, s, nome=True, mini=True)
    abano = 0.35 * braco * math.sin(TAU * s * 2.2)
    ctx.save()
    ctx.translate(*mao_d)
    ctx.rotate(abano)
    caminho_suave(ctx, blob_pts(0, 0, 38, 42, None, 24))
    contorno(ctx, hexrgb(pele), 7)
    for k in range(4):
        ctx.move_to(-24 + k * 16, -30)
        ctx.line_to(-30 + k * 18, -62)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(20)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*hexrgb(pele))
        ctx.set_line_width(10)
        ctx.stroke()
    ctx.restore()
    obj = extra.get("na_mao_e")
    if obj:
        obj(ctx, mao_e)
    ctx.restore()


def kelly_ponto(x, y, esc, s, lx, ly):
    """Ponto local da Kelly -> tela (mesma transformação de kelly())."""
    resp = 1 + 0.012 * math.sin(TAU * s / 3.8)
    m = cairo.Matrix()
    m.translate(x, y + 4 * math.sin(TAU * s / 3.8))
    m.scale(esc, esc * resp)
    m.rotate(0.03 * math.sin(TAU * s / 5.3))
    return m.transform_point(lx, ly)


def estrela(ctx, x, y, r):
    ctx.move_to(x, y - r)
    for k in range(1, 10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        ctx.line_to(x + rr * math.cos(a), y + rr * math.sin(a))
    ctx.close_path()
    ctx.set_source_rgb(*hexrgb("#1A3050"))
    ctx.set_line_width(3)
    ctx.stroke()


def tatuagem_coracao(ctx, x, y, r, s, nome=True, mini=False, riscado=0.0, brilho=0.0):
    ctx.save()
    ctx.translate(x, y)
    if brilho > 0:
        M.brilho(ctx, 0, 0, r * 4, "#FF6A8A", 0.6 * brilho)
    coracao_path(ctx, 0, 0, r)
    ctx.set_source_rgba(*hexrgb("#D7263E"), 0.9)
    ctx.fill_preserve()
    ctx.set_source_rgba(*hexrgb("#1A1A30"), 0.95)
    ctx.set_line_width(max(2, r * 0.12))
    ctx.stroke()
    if nome:
        ctx.move_to(-r * 1.4, r * 0.05)                            # faixa
        ctx.curve_to(-r * 0.5, -r * 0.2, r * 0.5, r * 0.3, r * 1.4, r * 0.05)
        ctx.line_to(r * 1.4, r * 0.45)
        ctx.curve_to(r * 0.5, r * 0.7, -r * 0.5, r * 0.2, -r * 1.4, r * 0.45)
        ctx.close_path()
        ctx.set_source_rgba(0.97, 0.93, 0.8, 0.95)
        ctx.fill_preserve()
        ctx.set_source_rgba(*hexrgb("#1A1A30"), 0.95)
        ctx.set_line_width(max(2, r * 0.08))
        ctx.stroke()
        if not mini:
            M.texto(ctx, "JEFERSON", 0, r * 0.38, r * 0.34, hexrgb("#1A1A30"), 0)
    if riscado > 0:                                                # rabisco cortando o nome
        ctx.move_to(-r * 1.3, r * 0.25)
        n = 9
        for k in range(1, int(n * riscado) + 1):
            ctx.line_to(-r * 1.3 + k * (2.6 * r / n), r * (0.08 if k % 2 else 0.42))
        ctx.set_source_rgb(*hexrgb("#1A1A30"))
        ctx.set_line_width(r * 0.07)
        ctx.stroke()
    ctx.restore()


# ================================================================== o Aranhudo
def aranhudo(ctx, s, cx, cy, esc, olhar=(26, 0), calma_=0.0, objeto=None):
    p, _ = M.pose_aranhudo(s, 0.0, calma_)
    ox, oy = p["olhar_idle"]
    p["olhar_idle"] = (lerp(ox, olhar[0], 0.75), lerp(oy, olhar[1], 0.75))
    xf = M.xf_personagem(cx, cy, esc)
    ctx.save()
    ctx.transform(xf)
    M.desenhar_aranhudo(ctx, "A", s, 0.0, p=p, com_meleca=False)
    if objeto:
        objeto(ctx, p)
    ctx.restore()
    return xf


# ================================================================== cenário: o mercado
CORES_PROD = ["#E8394A", "#F2C94A", "#4FA3E0", "#57C27A", "#F28A2E", "#B05ED0", "#FFFFFF", "#2E6BD8"]


def prateleira(ctx, x, y, w, h, linhas, sem, s, esc=1.0):
    ctx.rectangle(x, y, w, h)
    contorno(ctx, hexrgb("#E9E4DA"), 5)
    hl = h / linhas
    for j in range(linhas):
        yy = y + (j + 1) * hl
        ctx.rectangle(x, yy - 10 * esc, w, 10 * esc)
        ctx.set_source_rgb(*hexrgb("#B9B2A6"))
        ctx.fill()
        cx = x + 6
        i = 0
        while cx < x + w - 10:
            pw = (22 + 26 * rnd(sem + j * 31 + i, 1)) * esc
            ph = hl * (0.5 + 0.35 * rnd(sem + j * 31 + i, 2))
            if cx + pw > x + w - 6:
                break
            c = CORES_PROD[int(rnd(sem + j * 31 + i, 3) * len(CORES_PROD))]
            M.ret_arredondado(ctx, cx, yy - 10 * esc - ph, pw, ph, 4 * esc)
            ctx.set_source_rgb(*hexrgb(c))
            ctx.fill_preserve()
            ctx.set_source_rgba(0, 0, 0, 0.5)
            ctx.set_line_width(2 * esc)
            ctx.stroke()
            ctx.rectangle(cx + pw * 0.15, yy - 10 * esc - ph * 0.6, pw * 0.7, ph * 0.18)
            ctx.set_source_rgba(1, 1, 1, 0.55)
            ctx.fill()
            cx += pw + 4 * esc
            i += 1


def placa_pendurada(ctx, txt, x, y, s, tam=40, cor="#D7262E", cor_txt=(1, 1, 1), fase=0.0):
    ang = 0.04 * math.sin(TAU * s / 3.1 + fase)
    w = M.largura_texto(ctx, txt, tam) + 40
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    for dx in (-w / 2 + 20, w / 2 - 20):
        ctx.move_to(dx, -200)
        ctx.line_to(dx, -tam * 0.6)
        ctx.set_source_rgba(0.2, 0.2, 0.2, 0.8)
        ctx.set_line_width(3)
        ctx.stroke()
    M.ret_arredondado(ctx, -w / 2, -tam * 0.75, w, tam * 1.3, 10)
    contorno(ctx, hexrgb(cor), 5)
    M.texto(ctx, txt, 0, tam * 0.32, tam, cor_txt, 0)
    ctx.restore()


def teto_luzes(ctx, s, y0=0):
    for i in range(6):
        x = 120 + i * 340
        pisca = 1.0 if i != 4 else 0.6 + 0.4 * (math.sin(TAU * s * 2.3) * math.sin(TAU * s * 0.7) > -0.3)
        M.ret_arredondado(ctx, x - 110, y0 + 18, 220, 22, 10)
        ctx.set_source_rgba(1, 1, 0.95, pisca)
        ctx.fill_preserve()
        ctx.set_source_rgba(0, 0, 0, 0.4)
        ctx.set_line_width(3)
        ctx.stroke()
        M.brilho(ctx, x, y0 + 30, 240, "#FFFFF0", 0.12 * pisca)


def balcao_caixa(ctx, x, y, w, esc, s, numero="3", tela=None):
    """Balcão do caixa visto de frente: esteira, scanner e a torre com o número."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(esc, esc)
    ctx.rectangle(-w / 2 + 200, -330, 22, 300)                     # torre com o número
    ctx.set_source_rgb(*hexrgb("#7A7A80"))
    ctx.fill()
    luz = 0.75 + 0.25 * math.sin(TAU * s / 1.6)
    M.ret_arredondado(ctx, -w / 2 + 150, -420, 122, 100, 14)
    contorno(ctx, (0.15 * luz + 0.85, 0.2, 0.2), 6)
    M.texto(ctx, numero, -w / 2 + 211, -340, 80, (1, 1, 1), 0)
    M.ret_arredondado(ctx, -w / 2, 0, w, 120, 18)
    g = cairo.LinearGradient(0, 0, 0, 120)
    g.add_color_stop_rgb(0, *hexrgb("#5A5E66"))
    g.add_color_stop_rgb(1, *hexrgb("#2E3036"))
    contorno(ctx, g, 7)
    ctx.rectangle(-w / 2 + 20, -14, w - 260, 26)                   # esteira
    ctx.set_source_rgb(*hexrgb("#1E1E22"))
    ctx.fill()
    ctx.move_to(-w / 2 + 20, -1)
    ctx.line_to(w / 2 - 240, -1)
    ctx.set_dash([30, 24], -s * 60)
    ctx.set_source_rgba(1, 1, 1, 0.18)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.set_dash([])
    ctx.rectangle(w / 2 - 220, -24, 160, 30)                       # scanner
    contorno(ctx, hexrgb("#3A3A42"), 5)
    ctx.rectangle(w / 2 - 200, -20, 120, 18)
    ctx.set_source_rgba(1, 0.2, 0.2, 0.55 + 0.25 * math.sin(TAU * s * 3))
    ctx.fill()
    ctx.restore()


def gente(ctx, x, y, esc, s, i, olha=1.0):
    """Cliente simples da fila (bolha com cabelo e cesta), balançando em onda."""
    cores = ["#5E9BFF", "#F28A2E", "#B05ED0", "#57C27A", "#E8394A", "#F2C94A", "#3FC1C9", "#9A6A40"]
    pele = ["#F3C6A2", "#C98C66", "#8A5A3A", "#FFE0C4"][i % 4]
    cab = ["#2A1A10", "#F2E29A", "#7A4A2A", "#CFCFCF", "#111111"][i % 5]
    bob = 5 * math.sin(TAU * s / (2.2 + 0.3 * (i % 3)) + i)
    ctx.save()
    ctx.translate(x, y + bob)
    ctx.scale(esc, esc)
    M.ret_arredondado(ctx, -70, -10, 140, 230, 60)
    contorno(ctx, hexrgb(cores[i % len(cores)]), 6)
    caminho_suave(ctx, blob_pts(0, -80, 62, 70, None, 30))
    contorno(ctx, hexrgb(pele), 6)
    caminho_suave(ctx, blob_pts(-6, -122, 60, 34, lambda a: 1 + 0.1 * math.sin(5 * a + i), 24))
    contorno(ctx, hexrgb(cab), 5)
    for lado in (-1, 1):
        ctx.arc(lado * 20 + 14 * olha, -80, 8, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.fill()
    if i % 2 == 0:                                                 # cesta vermelha
        M.ret_arredondado(ctx, 30, 60, 90, 60, 8)
        contorno(ctx, hexrgb("#D7262E"), 5)
        ctx.arc(75, 60, 34, math.pi, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(5)
        ctx.stroke()
    ctx.restore()


def fundo_loja(ctx, s, claro=1.0):
    g = cairo.LinearGradient(0, 0, 0, 1080)
    g.add_color_stop_rgb(0, *hexrgb("#F4EEDF"))
    g.add_color_stop_rgb(0.6, *hexrgb("#E2D8C2"))
    g.add_color_stop_rgb(1, *hexrgb("#C8BBA0"))
    M.preencher(ctx, g)
    ctx.rectangle(-200, -200, 2400, 260)
    ctx.set_source_rgb(*hexrgb("#DCD6C8"))
    ctx.fill()
    teto_luzes(ctx, s)


def piso(ctx, y0):
    ctx.rectangle(-300, y0, 2600, 900)
    ctx.set_source_rgb(*hexrgb("#D8D2C4"))
    ctx.fill()
    for i in range(-14, 15):                                       # piso quadriculado em perspectiva
        ctx.move_to(960 + i * 60, y0)
        ctx.line_to(960 + i * 260, 1300)
    for j in range(8):
        yy = y0 + (1300 - y0) * (j / 8) ** 1.6
        ctx.move_to(-300, yy)
        ctx.line_to(2300, yy)
    ctx.set_source_rgba(0.55, 0.5, 0.42, 0.35)
    ctx.set_line_width(3)
    ctx.stroke()


# ================================================================== N0: o mercado (plano geral)
CAIXA3_WIDE = (1180, 470)


def geo_mercado(s, nv):
    return (CAIXA3_WIDE[0], CAIXA3_WIDE[1] - 10, 150, 95, 0.0)


def mundo_mercado(ctx, s, nv, prof, u):
    fundo_loja(ctx, s)
    piso(ctx, 560)
    prateleira(ctx, 40, 150, 420, 420, 5, 1, s, 0.8)                # corredores do fundo
    prateleira(ctx, 1500, 150, 400, 420, 5, 7, s, 0.8)
    for i, xx in enumerate((680, 930, 1180, 1430)):                 # caixas lá no fundo
        if i == 2:
            kelly(ctx, s, xx + 40, 440, 0.16)
        else:
            gente(ctx, xx + 40, 455, 0.22, s, i + 3, olha=-1)
        balcao_caixa(ctx, xx, 520, 330, 0.55, s, numero=str(i + 1))
    placa_pendurada(ctx, "CAIXA RÁPIDO", 1430, 250, s, 26, "#2E6BD8", fase=1)
    placa_pendurada(ctx, "HORTIFRUTI", 250, 110, s, 34, "#57C27A", fase=2)
    placa_pendurada(ctx, "PADARIA", 1700, 260, s, 34, "#F28A2E", fase=3)
    placa_pendurada(ctx, "OFERTA: COXINHA R$ 7,98", 820, 150, s, 34, "#D7262E", fase=0.5)
    M.abrir_portal(ctx, s, nv, prof, u, geo_mercado(s, nv))
    k = ev("caixa3", s)
    if k > 0:                                                      # seta e coração em cima do caixa 3
        x, y = CAIXA3_WIDE
        ctx.save()
        ctx.translate(x + 40, y - 190 + 12 * math.sin(TAU * s * 1.2))
        ctx.scale(k, k)
        coracao_path(ctx, 0, 0, 34)
        contorno(ctx, hexrgb("#FF4A6A"), 6)
        ctx.restore()
    # Aranhudo em primeiro plano com a cestinha
    def cesta(ctx, p):
        x, y = 905, 1500
        M.ret_arredondado(ctx, x - 150, y, 300, 190, 24)
        contorno(ctx, hexrgb("#D7262E"), 14)
        for k2 in range(4):
            ctx.move_to(x - 130 + k2 * 85, y + 20)
            ctx.line_to(x - 130 + k2 * 85, y + 170)
        ctx.set_source_rgba(0, 0, 0, 0.35)
        ctx.set_line_width(8)
        ctx.stroke()
        ctx.arc(x, y, 120, math.pi, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(16)
        ctx.stroke()
    olhar_cx = 26 * ss(EV["caixa3"] - 0.5, EV["caixa3"] + 0.3, s)
    aranhudo(ctx, s, 430, 470, 0.40, olhar=(olhar_cx, -6), calma_=calma(s, nv), objeto=cesta)
    M.vinheta(ctx, forca=0.35)


# ================================================================== N1: a avistagem (a fila do caixa 3)
KX1, KY1, KE1 = 1230, 420, 0.5


def geo_caixa(s, nv):
    return (1190, 470, 330, 205, 0.0)


def bola_chiclete(s, t_bola, t_estoura, rmax=95):
    if s < t_bola:
        return 0.0, 0.0
    if s < t_estoura:
        return rmax * ease((s - t_bola) / (t_estoura - t_bola)), 0.0
    return 0.0, clamp((s - t_estoura) / 0.35) * (1 - ss(t_estoura + 2, t_estoura + 3, s))


def mundo_caixa(ctx, s, nv, prof, u):
    fundo_loja(ctx, s)
    piso(ctx, 600)
    prateleira(ctx, -40, 130, 560, 470, 5, 11, s, 0.9)
    prateleira(ctx, 1640, 130, 360, 470, 5, 13, s, 0.9)
    placa_pendurada(ctx, "CAIXA 3", 1240, 120, s, 44, "#D7262E", fase=0.3)
    rap = ev("rapido", s)
    pisca = 1.0 if rap == 0 else 0.6 + 0.4 * math.sin(TAU * s * 2)
    placa_pendurada(ctx, "CAIXA RÁPIDO", 1760, 300, s, 36, "#2E6BD8" if pisca > 0.8 else "#5E9BFF", fase=1.3)
    bola, estouro = bola_chiclete(s, EV["bola"], EV["estoura"])
    raiz = janela(s, EV["loiro"], EV["loiro"] + 2.5)
    kelly(ctx, s, KX1, KY1, KE1, bola=bola, olhar=(-0.6, 0.3), extra={"estouro": estouro, "raiz": raiz})
    balcao_caixa(ctx, 1120, 600, 760, 0.9, s, numero="3")
    balcao_caixa(ctx, 1840, 610, 500, 0.75, s, numero="4")         # o caixa rápido, vazio
    M.abrir_portal(ctx, s, nv, prof, u, geo_caixa(s, nv))
    for i in range(10):                                            # a fila de onze (contando ele)
        x = 1000 - i * 92 - 8 * (i % 2)
        gente(ctx, x, 690 + 14 * (i % 3), 0.62 - 0.01 * i, s, i)
    xf = aranhudo(ctx, s, 215, 560, 0.42, olhar=(30, -8), calma_=calma(s, nv))
    coracoes_subindo(ctx, 300, 420, EV["casaria"] - 0.2, s)
    M.etiqueta(ctx, "LOIRO PLATINADO (RAIZ: 3 DEDOS)", 1230, 160 + 80, EV["loiro"], s)
    M.etiqueta(ctx, "TATUAGENS", 1430, 470, EV["tatuagens"], s, ang=0.05)
    M.etiqueta(ctx, "CHICLETE (40 MIN)", 1040, 350, EV["chiclete1"], s)
    M.etiqueta(ctx, "FILA: 11 PESSOAS", 620, 560, EV["fila"], s)
    M.etiqueta(ctx, "VAZIO", 1790, 470, EV["rapido"], s, ang=0.06)
    M.vinheta(ctx, forca=0.35)


# ================================================================== N2 e N6: o balcão (duas pessoas)
KX2, KY2, KE2 = 1390, 545, 0.62
AX2, AY2, AE2 = 560, 360, 0.47


def braco_levantado(s):
    if "levanta" not in EV:
        return 0.0
    return ease((s - EV["levanta"] + 0.3) / 0.7) if s > EV["levanta"] - 0.3 else 0.0


def geo_balcao(s, nv):
    x, y = kelly_ponto(KX2, KY2, KE2, s, 232, 70)
    return (x, y, 70, 56, 0.0)


def item_coxinhas(ctx, x, y, esc):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(esc, esc)
    M.ret_arredondado(ctx, -130, -20, 260, 40, 10)
    contorno(ctx, (1, 1, 1), 5)
    for i in range(12):
        cx = -110 + (i % 6) * 44
        cy = -30 - 34 * (i // 6)
        ctx.move_to(cx, cy - 40)
        ctx.curve_to(cx + 6, cy - 34, cx + 22, cy - 20, cx + 22, cy)
        ctx.arc(cx, cy, 22, 0, math.pi)
        ctx.curve_to(cx - 22, cy - 20, cx - 6, cy - 34, cx, cy - 40)
        contorno(ctx, radial(cx, cy - 10, 30, "#F9CF7A", "#DA8B2E", "#8E4C14"), 4)
    ctx.restore()


def item_desodorante(ctx, x, y, esc, s):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(esc, esc)
    M.ret_arredondado(ctx, -30, -150, 60, 150, 20)
    contorno(ctx, radial(-10, -80, 90, "#B8E0FF", "#4FA3E0", "#1A5A9A"), 5)
    M.texto(ctx, "FRESH", 0, -70, 22, (1, 1, 1), 0)
    ctx.save()                                                     # tampa caída do lado (já aberto)
    ctx.translate(52, -10)
    ctx.rotate(1.3)
    M.ret_arredondado(ctx, -26, -24, 52, 40, 10)
    contorno(ctx, hexrgb("#E9E4DA"), 4)
    ctx.restore()
    for k in range(3):                                             # cheirinho em onda
        f = (s * 0.6 + k / 3) % 1
        ctx.move_to(-10 + k * 10, -160 - 60 * f)
        ctx.curve_to(5 + k * 10, -175 - 60 * f, -25 + k * 10, -190 - 60 * f, -10 + k * 10, -205 - 60 * f)
        ctx.set_source_rgba(0.6, 0.85, 1, 0.5 * math.sin(math.pi * f))
        ctx.set_line_width(4)
        ctx.stroke()
    ctx.restore()


def item_rosa(ctx, x, y, esc, ang=-0.3):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(esc, esc)
    ctx.move_to(0, 0)
    ctx.curve_to(10, -60, -10, -110, 0, -170)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(14)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*hexrgb("#3A9A4A"))
    ctx.set_line_width(7)
    ctx.stroke()
    caminho_suave(ctx, blob_pts(14, -90, 26, 12, None, 16))
    contorno(ctx, hexrgb("#3A9A4A"), 4)
    for k in range(3):
        caminho_suave(ctx, blob_pts(0, -185 + k * 6, 40 - k * 10, 34 - k * 8,
                                    lambda a, k=k: 1 + 0.12 * math.sin(5 * a + k), 24))
        contorno(ctx, hexrgb(("#E8394A", "#F25A6A", "#FF8090")[k]), 4)
    ctx.restore()


def telefone_mesa(ctx, x, y, esc, s, toca=0.0, fora=0.0):
    tremor = toca * 6 * math.sin(TAU * s * 18)
    ctx.save()
    ctx.translate(x + tremor, y)
    ctx.scale(esc, esc)
    M.ret_arredondado(ctx, -90, -60, 180, 80, 20)
    contorno(ctx, radial(-30, -40, 160, "#FFF3D6", "#E9D8B0", "#B9A57A"), 6)
    for k in range(9):
        ctx.arc(-36 + (k % 3) * 36, -34 + (k // 3) * 18, 6, 0, TAU)
    ctx.set_source_rgba(0, 0, 0, 0.5)
    ctx.fill()
    if fora < 0.5:                                                 # fone no gancho
        ctx.save()
        ctx.translate(0, -78 - 30 * toca * abs(math.sin(TAU * s * 9)))
        M.ret_arredondado(ctx, -110, -22, 220, 44, 22)
        contorno(ctx, radial(-30, -10, 160, "#FFF3D6", "#E9D8B0", "#B9A57A"), 6)
        ctx.restore()
    if toca > 0:
        for lado in (-1, 1):
            for k in range(2):
                ctx.arc(0, -80, 140 + k * 40, -math.pi / 2 + lado * 0.6 - 0.3, -math.pi / 2 + lado * 0.6 + 0.3)
                ctx.set_source_rgba(0.1, 0.1, 0.1, toca * (0.8 - 0.3 * k))
                ctx.set_line_width(8)
                ctx.stroke()
    ctx.restore()


def cupom(ctx, x, y, esc, ang, escrito=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(esc, esc)
    ctx.move_to(-60, -110)
    ctx.line_to(60, -110)
    ctx.line_to(60, 110)
    for k in range(8):
        ctx.line_to(60 - (k + 0.5) * 15, 110 + (8 if k % 2 == 0 else 0))
    ctx.line_to(-60, 110)
    ctx.close_path()
    contorno(ctx, (0.99, 0.99, 0.96), 4)
    for k in range(6):
        ctx.move_to(-45, -85 + k * 16)
        ctx.line_to(45 - 30 * rnd(k), -85 + k * 16)
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.set_line_width(4)
    ctx.stroke()
    if escrito > 0:
        txt = "ME LIGA ♥"[:max(1, int(9 * escrito))]
        M.texto(ctx, txt.replace("♥", ""), 0, 40, 32, hexrgb("#D7263E"), 0)
        if escrito >= 1:
            coracao_path(ctx, 0, 80, 14)
            ctx.set_source_rgb(*hexrgb("#D7263E"))
            ctx.fill()
    ctx.restore()


def cena_balcao(ctx, s, nv, final=False):
    fundo_loja(ctx, s)
    prateleira(ctx, -40, 110, 760, 560, 5, 21, s, 1.0)
    prateleira(ctx, 1080, 110, 900, 560, 5, 23, s, 1.0)
    M.ret_arredondado(ctx, 880, 120, 160, 70, 12)
    contorno(ctx, hexrgb("#D7262E"), 5)
    M.texto(ctx, "CAIXA 3", 960, 172, 44, (1, 1, 1), 0)
    braco = braco_levantado(s) if not final else 0.0
    olhar_k = (-0.9, 0.4)
    extra = {}
    if final:
        bola = 0.0
        if s > EV["oferece"] - 0.3:                               # oferece o chiclete
            k = ease((s - EV["oferece"] + 0.3) / 0.6) * (1 - ss(EV["bafo"] + 1.5, EV["bafo"] + 2.2, s))
            extra["mao_e"] = (lerp(-110, -420, k), lerp(330, 200, k))
            if k > 0.05:
                extra["na_mao_e"] = lambda c, m: pacote_chiclete(c, m[0], m[1] - 30)
        if s > EV["cupom"]:                                       # escreve no cupom e entrega
            olhar_k = (-0.2, 1.0) if s < EV["me_liga"] else (-0.9, 0.4)
        atende = ss(EV["atende"] - 0.5, EV["atende"] - 0.1, s)
        if atende > 0:
            extra["mao_e"] = (lerp(-110, -190, atende), lerp(330, -150, atende))
            extra["na_mao_e"] = lambda c, m: fone_na_mao(c, m[0], m[1])
            olhar_k = (-0.3, 0.0)
    else:
        bola = 0.0
    kelly(ctx, s, KX2, KY2, KE2, braco=braco, bola=bola, olhar=olhar_k, extra=extra)
    if not final:
        coracoes_subindo(ctx, 640, 300, EV["princesa"], s, n=4)
    aranhudo(ctx, s, AX2, AY2, AE2, olhar=(30, -4), objeto=objeto_aranhudo_final if final else None)
    # o balcão na frente dos dois
    ctx.rectangle(-200, 760, 2400, 400)
    g = cairo.LinearGradient(0, 760, 0, 1080)
    g.add_color_stop_rgb(0, *hexrgb("#6A6E78"))
    g.add_color_stop_rgb(1, *hexrgb("#2A2C32"))
    contorno(ctx, g, 8)
    ctx.rectangle(-200, 770, 1420, 60)                             # esteira andando
    ctx.set_source_rgb(*hexrgb("#1E1E22"))
    ctx.fill()
    ctx.move_to(-200, 800)
    ctx.line_to(1220, 800)
    ctx.set_dash([50, 40], -s * (70 if not final else 0))
    ctx.set_source_rgba(1, 1, 1, 0.15)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.set_dash([])
    ctx.rectangle(1240, 760, 300, 40)                              # scanner
    contorno(ctx, hexrgb("#3A3A42"), 6)
    ctx.rectangle(1270, 768, 240, 22)
    ctx.set_source_rgba(1, 0.2, 0.2, 0.5 + 0.3 * math.sin(TAU * s * 3))
    ctx.fill()
    # visor virado pro cliente
    M.ret_arredondado(ctx, 1600, 600, 260, 150, 16)
    contorno(ctx, hexrgb("#2A2C32"), 7)
    ctx.rectangle(1622, 622, 216, 90)
    ctx.set_source_rgb(*hexrgb("#0E2A1A"))
    ctx.fill()
    valor = "R$ 63,90" if s > EV["valor"] else "R$ 0,00"
    M.texto(ctx, valor, 1730, 684, 46, hexrgb("#6CFF9A"), 0)
    ctx.rectangle(1710, 750, 40, 20)
    ctx.set_source_rgb(*hexrgb("#2A2C32"))
    ctx.fill()
    if not final:
        andou = lambda t: 0 if s < t - 1.5 else 260 * ease((s - t + 1.5) / 1.5)
        item_coxinhas(ctx, 760 + andou(EV["coxinhas"]), 790, 0.9)
        item_desodorante(ctx, 360 + andou(EV["desodorante"]), 795, 0.8, s)
        item_rosa(ctx, 140 + andou(EV["rosa"]), 800, 0.75)
        M.etiqueta(ctx, "12 COXINHAS", 990, 650, EV["coxinhas"], s)
        M.etiqueta(ctx, "DESODORANTE (TESTADO)", 700, 690, EV["desodorante"], s, ang=0.04)
        M.etiqueta(ctx, "ROSA DE PLÁSTICO", 400, 610, EV["rosa"], s)
        carimbo(ctx, "TENTATIVA 1: FRACASSO", 960, 470, EV["fracasso"], s, 58)
    else:
        item_coxinhas(ctx, 1020, 790, 0.9)
        toca = janela(s, EV["liga"] + 0.4, EV["atende"] - 0.5, 0.2, 0.2)
        telefone_mesa(ctx, 1380, 820, 0.8, s, toca=toca, fora=ss(EV["atende"] - 0.5, EV["atende"] - 0.1, s))
        if s > EV["cupom"] and s < EV["me_liga"] + 0.6:            # Kelly escrevendo no cupom
            esc_ = ss(EV["escreve"], EV["escreve"] + 2.0, s)
            cupom(ctx, 1180, 700, 0.9, -0.15, esc_)
        coracoes_subindo(ctx, 640, 300, EV["no_coracao"], s, n=6)
        coracoes_subindo(ctx, 1400, 300, EV["me_liga"] - 0.6, s, n=5)
        coracoes_subindo(ctx, 640, 300, EV["atendeu"], s, n=8)
        if EV["bafo"] < s < EV["bafo"] + 3:                        # bafo de coxinha
            k = janela(s, EV["bafo"], EV["bafo"] + 2.4, 0.3, 0.6)
            for i in range(4):
                f = ((s - EV["bafo"]) * 0.7 + i / 4) % 1
                ctx.move_to(700 + 200 * f, 400 - 20 * i)
                ctx.curve_to(740 + 200 * f, 370 - 20 * i, 760 + 200 * f, 430 - 20 * i, 800 + 200 * f, 400 - 20 * i)
                ctx.set_source_rgba(0.6, 0.7, 0.2, 0.7 * k * math.sin(math.pi * f))
                ctx.set_line_width(8)
                ctx.stroke()
    M.vinheta(ctx, forca=0.3)


def pacote_chiclete(ctx, x, y):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.2)
    M.ret_arredondado(ctx, -50, -24, 100, 48, 8)
    contorno(ctx, hexrgb("#FF8AC2"), 5)
    M.texto(ctx, "CHICLE", 0, 10, 26, (1, 1, 1), 0)
    ctx.restore()


def fone_na_mao(ctx, x, y):
    ctx.save()
    ctx.translate(x + 20, y - 10)
    ctx.rotate(1.25)
    M.ret_arredondado(ctx, -120, -26, 240, 52, 24)
    contorno(ctx, radial(-30, -10, 160, "#FFF3D6", "#E9D8B0", "#B9A57A"), 6)
    ctx.restore()


def objeto_aranhudo_final(ctx, p):
    s = p.get("_s", 0)
    x, y = 905, 1440
    if EV["me_liga"] - 0.2 < S_ATUAL[0]:                          # o cupom e depois o celular
        if S_ATUAL[0] < EV["liga"]:
            cupom(ctx, x, y - 80, 2.0, 0.15, 1.0)
        else:
            ctx.save()
            ctx.translate(x, y - 120)
            ctx.rotate(0.15)
            M.ret_arredondado(ctx, -70, -130, 140, 260, 26)
            contorno(ctx, hexrgb("#2A2C32"), 10)
            ctx.rectangle(-55, -105, 110, 200)
            ctx.set_source_rgb(*hexrgb("#7FD0FF"))
            ctx.fill()
            M.texto(ctx, "LIGANDO", 0, 0, 30, (1, 1, 1), 5)
            ctx.restore()


S_ATUAL = [0.0]


def mundo_balcao(ctx, s, nv, prof, u):
    S_ATUAL[0] = s
    cena_balcao(ctx, s, nv)
    M.abrir_portal(ctx, s, nv, prof, u, geo_balcao(s, nv))


def mundo_final(ctx, s, nv, prof, u):
    S_ATUAL[0] = s
    cena_balcao(ctx, s, nv, final=True)
    k = ev("atende", s)
    if k > 0:
        ctx.save()
        ctx.translate(1000, 560)
        ctx.rotate(-0.04)
        ctx.scale(k, k)
        M.ret_arredondado(ctx, -230, -50, 460, 100, 14)
        contorno(ctx, (1, 0.98, 0.9), 6)
        M.texto(ctx, "MERCADO DO SEU ZÉ", 0, 18, 48, hexrgb("#2E8B57"), 0)
        ctx.restore()


# ================================================================== N3: o suvaco (a floresta)
TAT_SUV = (1390, 340)


def geo_suvaco(s, nv):
    return (TAT_SUV[0], TAT_SUV[1], 52, 52, 0.0)


def mundo_suvaco(ctx, s, nv, prof, u):
    M.preencher(ctx, M.grad_radial(900, 560, 1300, [(0, "#E8B892"), (0.6, "#F3C6A2"), (1, "#C98C66")]))
    # braço levantado atravessando a tela (de baixo-esquerda pra cima-direita)
    ctx.move_to(700, 1300)
    ctx.curve_to(900, 700, 1300, 300, 2200, -300)
    ctx.line_to(2200, 1300)
    ctx.close_path()
    ctx.set_source_rgba(1, 0.9, 0.8, 0.25)
    ctx.fill()
    ctx.move_to(520, 1300)
    ctx.curve_to(560, 700, 900, 260, 1500, -200)
    ctx.set_source_rgba(0.55, 0.32, 0.2, 0.5)
    ctx.set_line_width(10)
    ctx.stroke()
    ctx.move_to(-200, 820)                                          # manga verde da camisa embaixo
    ctx.curve_to(300, 760, 700, 900, 1000, 1300)
    ctx.line_to(-200, 1300)
    ctx.close_path()
    contorno(ctx, radial(200, 900, 700, "#4FBF7A", "#2E8B57", "#1C5A38"), 10)
    # a dobra do suvaco
    caminho_suave(ctx, blob_pts(860, 560, 360, 250, lambda a: 1 + 0.05 * math.sin(3 * a + 1), 50))
    ctx.set_source(radial(860, 560, 380, "#B07A58", "#D49E7C", "#F3C6A2", 0, 0))
    ctx.fill()
    # ar-condicionado soprando (vento em onda)
    M.ret_arredondado(ctx, 600, 40, 380, 120, 16)
    contorno(ctx, hexrgb("#E9EEF2"), 7)
    for k in range(5):
        ctx.move_to(630, 80 + k * 14)
        ctx.line_to(950, 80 + k * 14)
    ctx.set_source_rgba(0, 0, 0, 0.3)
    ctx.set_line_width(4)
    ctx.stroke()
    vento = 0.6 + 0.4 * ss(EV["vento"] - 0.5, EV["vento"] + 0.5, s)
    for k in range(6):
        f = (s * 0.5 + k / 6) % 1
        y = 190 + k * 50
        ctx.move_to(500 + 700 * f, y)
        for j in range(1, 12):
            ctx.line_to(500 + 700 * f + j * 30, y + 14 * math.sin(j * 0.8 + s * 4 + k))
        ctx.set_source_rgba(0.85, 0.95, 1, 0.5 * math.sin(math.pi * f) * vento)
        ctx.set_line_width(6)
        ctx.stroke()
    # a floresta: pelos cacheados balançando com o vento
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(220):
        a0 = rnd(i, 11) * TAU
        d = rnd(i, 12) ** 0.5
        px, py = 860 + 300 * d * math.cos(a0), 560 + 200 * d * math.sin(a0)
        L = 60 + 60 * rnd(i, 13)
        o = (0.35 + 0.35 * vento) * math.sin(s * 2.4 + i * 0.37) + 0.5 * vento
        ctx.move_to(px, py)
        ctx.curve_to(px + L * 0.6 * math.cos(-1.6 + o), py + L * 0.6 * math.sin(-1.6 + o) - 10,
                     px + L * math.cos(-1.1 + o) + 18, py + L * math.sin(-1.1 + o),
                     px + L * math.cos(-1.4 + o * 1.3), py + L * math.sin(-1.4 + o * 1.3))
        ctx.set_source_rgb(*hexrgb(("#3A2416", "#4A3020", "#2A1A10")[i % 3]))
        ctx.set_line_width(6 + 3 * rnd(i, 14))
        ctx.stroke()
    # ninho e passarinho
    kp = ev("passaro", s, 0.6)
    if kp > 0:
        x, y = 980, 470
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(kp, kp)
        caminho_suave(ctx, blob_pts(0, 30, 110, 46, lambda a: 1 + 0.08 * math.sin(9 * a), 40))
        contorno(ctx, radial(0, 20, 120, "#C9955A", "#8A5A2A", "#5A3418"), 7)
        pulo = 12 * abs(math.sin(TAU * s * 1.4))
        caminho_suave(ctx, blob_pts(10, -30 - pulo, 56, 48, None, 30))
        contorno(ctx, radial(0, -40, 60, "#FFE58A", "#F6C343", "#C9861A"), 7)
        ctx.arc(30, -45 - pulo, 9, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.fill()
        bico = 1 + 0.5 * max(0, math.sin(TAU * s * 3))
        ctx.move_to(58, -36 - pulo)
        ctx.line_to(58 + 30 * bico, -28 - pulo)
        ctx.line_to(58, -20 - pulo)
        ctx.close_path()
        contorno(ctx, hexrgb("#F28A2E"), 4)
        ctx.restore()
    # tatuagem no braço (o próximo portal)
    tatuagem_coracao(ctx, TAT_SUV[0], TAT_SUV[1], 60, s, nome=True, brilho=ss(EV["perfeita"], EV["perfeita"] + 3, s) * 0.3)
    M.abrir_portal(ctx, s, nv, prof, u, geo_suvaco(s, nv))
    M.etiqueta(ctx, "VEGETAÇÃO NATIVA", 560, 330, EV["floresta"], s)
    M.etiqueta(ctx, "AR-CONDICIONADO", 790, 220, EV["vento"], s, ang=0.03)
    M.etiqueta(ctx, "PASSARINHO (MORADOR)", 980, 360, EV["passaro"], s)
    carimbo(ctx, "MATCH!", 600, 820, EV["combina"], s, 70, "#FF4A8A")
    M.vinheta(ctx, forca=0.45)


# ================================================================== N4: a tatuagem
TAT = (960, 470)


def geo_tatuagem(s, nv):
    return (TAT[0], TAT[1] - 30, 70, 70, 0.0)


def mundo_tatuagem(ctx, s, nv, prof, u):
    M.preencher(ctx, M.grad_radial(960, 500, 1200, [(0, "#FAD2B2"), (0.7, "#F3C6A2"), (1, "#C98C66")]))
    for i in range(140):                                           # poros e pelinhos
        x, y = rnd(i, 21) * 1920, rnd(i, 22) * 1080
        ctx.arc(x, y, 3 + 2 * rnd(i, 23), 0, TAU)
        ctx.set_source_rgba(0.7, 0.45, 0.32, 0.25)
        ctx.fill()
        if i % 4 == 0:
            ctx.move_to(x, y)
            ctx.curve_to(x + 10, y - 20, x + 26, y - 26, x + 34 + 6 * math.sin(s + i), y - 42)
            ctx.set_source_rgba(0.45, 0.3, 0.2, 0.45)
            ctx.set_line_width(3)
            ctx.stroke()
    pulso = 1 + 0.03 * math.sin(TAU * s * 1.1)
    risca = ss(EV["ex"], EV["ex"] + 1.2, s)
    brilho = ss(EV["coracao"] - 0.3, EV["coracao"] + 1.0, s)
    ctx.save()
    ctx.translate(TAT[0], TAT[1])
    ctx.scale(pulso, pulso)
    tatuagem_coracao(ctx, 0, 0, 230, s, nome=True, riscado=risca, brilho=brilho)
    ctx.restore()
    for k, (x, y, r) in enumerate([(520, 260, 50), (1420, 300, 40), (1450, 760, 60), (470, 760, 36)]):
        estrela(ctx, x + 6 * math.sin(s + k), y, r)
    k = ev("ex", s, 0.6)
    if k > 0:
        ctx.save()
        ctx.translate(960, 830)
        ctx.scale(k, k)
        M.texto(ctx, "NUNCA MAIS", 0, 0, 78, hexrgb("#1A1A30"), 0)
        ctx.restore()
    M.abrir_portal(ctx, s, nv, prof, u, geo_tatuagem(s, nv))
    carimbo(ctx, "EX", 1430, 470, EV["ex"], s, 90)
    carimbo(ctx, "MESMO PERFIL DO EX", 960, 230, EV["descrever"], s, 60, "#E8394A", 0.04)
    M.vinheta(ctx, forca=0.45)


# ================================================================== N5: o coração dela
JAN = (960, 470, 80)


def geo_coracao(s, nv):
    x, y, r = JAN
    return (x, y, r * 0.82, r * 0.82, 0.0)


def batida(s):
    f = (s * 1.05) % 1
    return math.exp(-((f - 0.1) ** 2) / 0.004) + 0.6 * math.exp(-((f - 0.3) ** 2) / 0.004)


def mundo_coracao(ctx, s, nv, prof, u):
    b = batida(s)
    M.preencher(ctx, M.grad_radial(960, 500, 1200 + 30 * b, [(0, "#C2344E"), (0.55, "#8A1A30"), (1, "#3A0612")]))
    for k in range(8):                                             # veias pulsando nas paredes
        y0 = 80 + k * 130
        ctx.move_to(-100, y0)
        for x in range(-100, 2040, 40):
            ctx.line_to(x, y0 + 26 * math.sin(x / 200 + k * 1.3) * (1 + 0.15 * b))
        ctx.set_source_rgba(0.35, 0.02, 0.1, 0.35)
        ctx.set_line_width(14)
        ctx.stroke()
    # porta com a placa
    ctx.save()
    ctx.translate(300, 560)
    ctx.rectangle(-120, -260, 240, 420)
    contorno(ctx, radial(-30, -100, 300, "#C98A5A", "#8A5530", "#5A3418"), 8)
    ctx.arc(80, -40, 12, 0, TAU)
    ctx.set_source_rgb(*hexrgb("#F2C94A"))
    ctx.fill()
    kf = ev("fechado", s)
    ctx.translate(0, -120)
    ctx.rotate(0.06 * math.sin(TAU * s / 2.5))
    ctx.scale(max(kf, 0.001), max(kf, 0.001))
    M.ret_arredondado(ctx, -150, -60, 300, 120, 12)
    contorno(ctx, (1, 0.97, 0.9), 6)
    M.texto(ctx, "FECHADO PARA", 0, -10, 40, hexrgb("#D7262E"), 0)
    M.texto(ctx, "BALANÇO", 0, 38, 40, hexrgb("#D7262E"), 0)
    ctx.restore()
    # a janelinha com luz no fundo (o portal)
    x, y, r = JAN
    luz = ss(EV["luz"] - 0.3, EV["luz"] + 1.0, s)
    ctx.arc(x, y, r * 1.25, 0, TAU)
    contorno(ctx, radial(x, y, r * 1.3, "#8A5530", "#6A4026", "#3A2010", 0, 0), 8)
    ctx.arc(x, y, r, 0, TAU)
    ctx.set_source(radial(x, y, r, "#FFF6D8" if luz > 0.5 else "#2A0A10", "#FFD27A" if luz > 0.5 else "#1A0408",
                          "#E8A040" if luz > 0.5 else "#100204", 0, 0))
    ctx.fill()
    if luz > 0:
        M.brilho(ctx, x, y, 380, "#FFD27A", 0.55 * luz * (0.85 + 0.15 * math.sin(TAU * s / 1.3)))
    M.abrir_portal(ctx, s, nv, prof, u, geo_coracao(s, nv))
    # lixeira com a foto rasgada do Jeferson
    kl = ev("lixo", s)
    ctx.save()
    ctx.translate(1560, 760)
    M.ret_arredondado(ctx, -110, -150, 220, 230, 20)
    contorno(ctx, radial(-30, -60, 220, "#9AA0A8", "#6A7078", "#3A4048"), 7)
    for i in range(5):
        if kl <= 0:
            break
        ctx.save()
        ctx.translate(-70 + i * 34, -170 - 18 * (i % 2) + 4 * math.sin(s * 2 + i))
        ctx.rotate(-0.4 + 0.2 * i)
        ctx.scale(kl, kl)
        ctx.rectangle(-26, -30, 52, 60)
        contorno(ctx, (0.97, 0.95, 0.9), 4)
        if i in (1, 3):
            caminho_suave(ctx, blob_pts(0, -2, 16, 18, None, 16))
            contorno(ctx, hexrgb("#2E6BD8"), 3)                    # o Jeferson (máscara azul)
        ctx.restore()
    ctx.restore()
    # caixa de bombom de 2018 com teia de aranha
    kb = ev("bombom", s)
    ctx.save()
    ctx.translate(1380, 380)
    ctx.scale(max(kb, 0.001), max(kb, 0.001))
    coracao_path(ctx, 0, 0, 90)
    contorno(ctx, radial(-20, -30, 120, "#FF8AA0", "#E8394A", "#9A1A2A"), 7)
    M.texto(ctx, "2018", 0, 20, 44, (1, 1, 1), 6)
    for k in range(5):
        a = -0.2 + k * 0.4
        ctx.move_to(70, -80)
        ctx.line_to(70 + 90 * math.cos(a + 1.2), -80 + 90 * math.sin(a + 1.2))
    for rr in (30, 55, 80):
        ctx.arc(70, -80, rr, 1.0, 2.6)
    ctx.set_source_rgba(1, 1, 1, 0.55)
    ctx.set_line_width(2)
    ctx.stroke()
    ctx.restore()
    M.etiqueta(ctx, "FOTO DO JEFERSON (14 PEDAÇOS)", 1560, 520, EV["lixo"], s)
    M.etiqueta(ctx, "BOMBOM (NINGUÉM DEU)", 1380, 250, EV["bombom"], s, ang=0.04)
    M.etiqueta(ctx, "ALGO NOVO", 960, 640, EV["luz"], s)
    M.vinheta(ctx, forca=0.5)


# ================================================================== HUD: o paixômetro
PAIXAO = [(0, 5), ("caixa3", 25), ("loiro", 40), ("casaria", 62), ("princesa", 66), ("fracasso", 40),
          ("perfeita", 90), ("olhando", 72), ("jeferson", 68), ("ex", 40), ("descrever", 28), ("coracao", 45),
          ("fechado", 32), ("luz", 80), ("no_coracao", 100), ("bafo", 84), ("me_liga", 115), ("atende", 160)]


def paixao_em(s):
    v = 0.0
    for chave, alvo in PAIXAO:
        t = 0.0 if chave == 0 else EV[chave]
        if s >= t:
            v = lerp(v, alvo, ease((s - t) / 0.9))
    return v


def HUD(ctx, s, nv, z):
    v = paixao_em(s)
    trem = 3 * math.sin(TAU * s * 9) * ss(100, 140, v)
    ctx.save()
    ctx.translate(trem, 0)
    M.ret_arredondado(ctx, W_ - 470, 44, 430, 126, 18)
    ctx.set_source_rgba(0.05, 0.03, 0.03, 0.55)
    ctx.fill()
    M.texto(ctx, "PAIXÔMETRO", W_ - 440, 92, 36, hexrgb("#FF8AD8"), 0, anc="l")
    b = 1 + 0.12 * batida(s) * (0.5 + v / 100)
    ctx.save()
    ctx.translate(W_ - 90, 92)
    ctx.scale(b, b)
    coracao_path(ctx, 0, 0, 26)
    contorno(ctx, hexrgb("#FF3A5A"), 4)
    ctx.restore()
    M.ret_arredondado(ctx, W_ - 440, 116, 370, 34, 17)
    ctx.set_source_rgba(1, 1, 1, 0.15)
    ctx.fill()
    frac = min(v, 100) / 100
    if frac > 0.01:
        M.ret_arredondado(ctx, W_ - 440, 116, max(34, 370 * frac), 34, 17)
        g = cairo.LinearGradient(W_ - 440, 0, W_ - 70, 0)
        g.add_color_stop_rgb(0, *hexrgb("#FF8AD8"))
        g.add_color_stop_rgb(1, *hexrgb("#FF2A4A"))
        ctx.set_source(g)
        ctx.fill()
    txt = f"{v:.0f}%" if v <= 100 else "TRANSBORDOU!"
    M.texto(ctx, txt, W_ - 255, 144, 30, (1, 1, 1), 5)
    ctx.restore()


W_ = 1920

MUNDOS = {"mercado": mundo_mercado, "caixa": mundo_caixa, "balcao": mundo_balcao, "suvaco": mundo_suvaco,
          "tatuagem": mundo_tatuagem, "coracao": mundo_coracao, "final": mundo_final}
GEOS = {"mercado": geo_mercado, "caixa": geo_caixa, "balcao": geo_balcao, "suvaco": geo_suvaco,
        "tatuagem": geo_tatuagem, "coracao": geo_coracao}

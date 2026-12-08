"""Cenários e elenco do EP04 (zumbi no mercado) para o motor_cena.

Cada cenário é um mundo mais largo que a tela, desenhado em CAMADAS com profundidade (parallax `p`):
  p < 1  fundo (anda menos quando a câmera anda), p = 1 plano dos atores, p > 1 primeiro plano (passa rápido).
Os desenhos aqui são o RASCUNHO (estilo storyboard). Para trocar uma camada por FOTO de verdade, ponha
fotos/<cenario>_<camada>.jpg nesta pasta: a foto ocupa a camada inteira (ver motor_cena.foto_camada).

Coordenadas: mundo 1920x1080 na posição "em casa" da câmera; os cenários vão de X0 a X1 na horizontal.
"""
import math

import cairo

import motor as M
from motor import PRETO, TAU, blob_pts, caminho_suave, contorno, hexrgb, lerp, rnd, ss

E = None   # o motor_cena injeta o estado (atores, eventos, tempo) aqui
L = None   # e o mundos.py do ep03 (mercado: prateleira, balcão, placas, luzes, gente)


def _ev(nome, s, dur=0.5):
    t = E.evento(nome)
    return 0.0 if t is None or s < t else M.back_out((s - t) / dur)


def _depois(nome, s, folga=0.0):
    t = E.evento(nome)
    return t is not None and s >= t - folga


# ================================================================== peças de desenho
def caixa_papelao(ctx, x, y, w, h, sem=0, txt=None):
    M.ret_arredondado(ctx, x, y, w, h, 6)
    contorno(ctx, hexrgb(["#C9965A", "#B98446", "#D7A86A"][sem % 3]), 5)
    ctx.move_to(x + w * 0.5, y)
    ctx.line_to(x + w * 0.5, y + h * 0.35)
    ctx.set_source_rgba(0, 0, 0, 0.25)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.rectangle(x + w * 0.35, y, w * 0.3, 14)
    ctx.set_source_rgba(0.85, 0.75, 0.55, 0.9)
    ctx.fill()
    if txt:
        M.texto(ctx, txt, x + w / 2, y + h * 0.7, min(40, h * 0.25), hexrgb("#5A3A1A"), 0)


def carrinho(ctx, x, y, esc=1.0, ang=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(esc, esc)
    ctx.set_line_width(7)
    ctx.set_source_rgb(*hexrgb("#9AA3AD"))
    ctx.move_to(-150, -170)
    ctx.line_to(130, -170)
    ctx.line_to(100, -30)
    ctx.line_to(-120, -30)
    ctx.close_path()
    ctx.stroke()
    for i in range(1, 7):
        ctx.move_to(-150 + i * 40, -170)
        ctx.line_to(-120 + i * 32, -30)
    for j in range(1, 3):
        ctx.move_to(-150 + j * 10, -170 + j * 46)
        ctx.line_to(130 - j * 10, -170 + j * 46)
    ctx.stroke()
    ctx.move_to(130, -170)
    ctx.line_to(190, -220)
    ctx.set_source_rgb(*hexrgb("#D7262E"))
    ctx.set_line_width(12)
    ctx.stroke()
    for rx in (-110, 80):
        ctx.arc(rx, 0, 18, 0, TAU)
        contorno(ctx, hexrgb("#333333"), 4)
    ctx.restore()


def gato(ctx, x, y, esc, s, bravo=0.0):
    """O Bolacha: gato laranja gordo do mercado (rabo em onda)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(esc, esc)
    r = 0.3 * math.sin(TAU * s / 1.7)
    ctx.move_to(70, 10)
    ctx.curve_to(140, -10, 130 + 20 * r, -90, 160, -120 + 30 * r)
    ctx.set_source_rgb(*hexrgb("#E8892E"))
    ctx.set_line_width(22)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    caminho_suave(ctx, blob_pts(0, 0, 95, 62, None, 30))
    contorno(ctx, hexrgb("#F29A3A"), 6)
    caminho_suave(ctx, blob_pts(-70, -55, 55, 50, None, 30))
    contorno(ctx, hexrgb("#F29A3A"), 6)
    for lado in (-1, 1):
        ctx.move_to(-70 + lado * 18, -95)
        ctx.line_to(-70 + lado * 42, -130 - 10 * bravo)
        ctx.line_to(-70 + lado * 48, -80)
        contorno(ctx, hexrgb("#F29A3A"), 5)
        ctx.save()
        ctx.translate(-70 + lado * 22, -60)
        ctx.scale(1, 0.55 if bravo > 0.5 else 1)
        ctx.arc(0, 0, 11, 0, TAU)
        ctx.restore()
        ctx.set_source_rgb(*hexrgb("#2A8A2A"))
        ctx.fill()
    ctx.move_to(-82, -38)
    ctx.line_to(-70, -32)
    ctx.line_to(-58, -38)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.restore()


def radinho(ctx, x, y, esc, s, ligado=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(esc, esc)
    M.ret_arredondado(ctx, -90, -70, 180, 100, 14)
    contorno(ctx, hexrgb("#6B4A2E"), 5)
    ctx.arc(-35, -20, 30, 0, TAU)
    contorno(ctx, hexrgb("#2E2E2E"), 4)
    M.ret_arredondado(ctx, 15, -50, 60, 26, 5)
    contorno(ctx, hexrgb("#F2E29A"), 3)
    ctx.move_to(60, -70)
    ctx.line_to(110, -170)
    ctx.set_source_rgb(*hexrgb("#BBBBBB"))
    ctx.set_line_width(4)
    ctx.stroke()
    if ligado > 0:
        for k in range(3):
            a = (s * 1.5 + k / 3) % 1
            ctx.arc(-35, -20, 40 + 70 * a, -0.9, 0.9)
            ctx.set_source_rgba(1, 1, 1, ligado * (1 - a) * 0.8)
            ctx.set_line_width(4)
            ctx.stroke()
    ctx.restore()


def zumbi(ctx, x, y, esc, s, i, cracha=None, morde=0.0, dente_torto=0.0, olha=1.0, verde=1.0):
    """Zumbi de desenho: o 'gente' do ep3, esverdeado, braços para a frente, balançando devagar em onda."""
    roupas = ["#5E7BA8", "#8A5A9A", "#6A8A4A", "#A0503A", "#4A7A7A", "#9A8A4A"]
    peles = ["#9CC48A", "#8DB57A", "#A8C99A", "#7FA86E"]
    cab = ["#3A2A1A", "#C8B870", "#6A3A2A", "#9A9A9A", "#B05ED0"][i % 5]
    if cracha == "VALDIRENE":
        cab = "#B05ED0"
    pele = peles[i % len(peles)]
    bal = math.sin(TAU * s / (2.6 + 0.4 * (i % 3)) + i * 1.7)
    ctx.save()
    ctx.translate(x + 10 * bal, y)
    ctx.scale(esc, esc)
    ctx.rotate(0.06 * bal + 0.25 * morde)
    # braços estendidos (atrás do corpo)
    for lado in (-1, 1):
        ctx.move_to(lado * 55, -10)
        ctx.curve_to(lado * 60 + 60 * olha, -20, lado * 40 + 140 * olha, -30 + 8 * bal * lado, lado * 30 + 170 * olha, -40)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(34)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*hexrgb(pele))
        ctx.set_line_width(22)
        ctx.stroke()
    M.ret_arredondado(ctx, -72, -20, 144, 250, 58)
    contorno(ctx, hexrgb(roupas[i % len(roupas)]), 6)
    for k in range(3):                                            # roupa rasgada
        ctx.move_to(-50 + 40 * k, 230)
        ctx.line_to(-30 + 40 * k, 200)
        ctx.line_to(-10 + 40 * k, 230)
        ctx.set_source_rgb(*hexrgb("#F4EEDF"))
        ctx.fill()
    if cracha:
        M.ret_arredondado(ctx, -60, 30, 120, 40, 6)
        contorno(ctx, (1, 1, 1), 3)
        M.texto(ctx, cracha, 0, 58, 18 if len(cracha) > 6 else 24, hexrgb("#2E8B57"), 0)
    # cabeça caída para o lado
    ctx.save()
    ctx.translate(0, -85)
    ctx.rotate(0.18 * math.sin(TAU * s / 3.3 + i))
    caminho_suave(ctx, blob_pts(0, 0, 66, 74, lambda a: 1 + 0.04 * math.sin(3 * a + i), 30))
    contorno(ctx, hexrgb(pele), 6)
    caminho_suave(ctx, blob_pts(-4, -44, 64, 36, lambda a: 1 + 0.14 * math.sin(6 * a + i), 24))
    contorno(ctx, hexrgb(cab), 5)
    for lado, r in ((-1, 13), (1, 9)):                            # olhos desiguais, vazios
        ctx.arc(lado * 24 + 8 * olha, -4, r, 0, TAU)
        contorno(ctx, hexrgb("#F4F4D0"), 4)
        ctx.arc(lado * 24 + 8 * olha + 2, -2, 3, 0, TAU)
        ctx.set_source_rgb(*PRETO)
        ctx.fill()
    abre = 0.35 + 0.25 * (0.5 + 0.5 * math.sin(TAU * s * 0.9 + i)) + 0.8 * morde
    M.ret_arredondado(ctx, -26, 26, 52, 14 + 30 * abre, 10)
    contorno(ctx, hexrgb("#3A1A1A"), 4)
    for k in range(3):                                            # dentes (entortam no dia 29)
        dx = -16 + 16 * k
        ctx.save()
        ctx.translate(dx, 28)
        ctx.rotate(dente_torto * (0.9 + 0.3 * k) * math.sin(TAU * 3 * dente_torto + k))
        ctx.rectangle(-5, 0, 10, 12 + 8 * dente_torto)
        ctx.set_source_rgb(*hexrgb("#F4F0D8"))
        ctx.fill()
        ctx.restore()
    ctx.move_to(14, 40 + 30 * abre)                               # baba
    ctx.curve_to(16, 60 + 30 * abre, 10, 70, 14, 82 + 6 * math.sin(TAU * s * 0.7 + i))
    ctx.set_source_rgba(0.75, 0.95, 0.75, 0.8)
    ctx.set_line_width(5)
    ctx.stroke()
    ctx.restore()
    ctx.restore()


def horda(ctx, s, pts, valdi=None, olha=1.0, morde=0.0, torto=0.0):
    """pts: [(x, y, esc)] do fundo para a frente; valdi: índice da Valdirene (crachá)."""
    for k, (x, y, e) in enumerate(pts):
        zumbi(ctx, x, y, e, s, k + 1, "VALDIRENE" if k == valdi else None,
              morde if k == valdi else 0.0, torto if k == valdi else 0.0, olha)


def onda_luz(ctx, s, w, h, cor=(1, 1, 0.95), a=0.10):
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgba(0, *cor, a)
    g.add_color_stop_rgba(1, *cor, 0)
    ctx.rectangle(-2000, 0, w + 4000, h)
    ctx.set_source(g)
    ctx.fill()


# ================================================================== LOJA (porta · caixas · prateleiras)
# esquerda: porta de vidro da entrada | centro: caixa 3 com a Kelly | direita: prateleira da ração (gato)
LOJA_A = (1450, 1000)          # pés do Aranhudo
LOJA_K = (1110, 565, 0.42)     # pescoço da Kelly (atrás do balcão)
PORTA = (-260, 260, 560, 680)  # x, y, w, h (vidro)


def loja_fundo(ctx, s, nv):
    L.fundo_loja(ctx, s)
    ctx.save()
    ctx.translate(-900, 0)
    for k in range(3):
        ctx.save()
        ctx.translate(k * 1500, 0)
        L.teto_luzes(ctx, s)
        ctx.restore()
    ctx.restore()
    L.piso(ctx, 640)
    L.prateleira(ctx, 1500, 170, 520, 470, 5, 11, s, 0.8)
    L.prateleira(ctx, 2100, 170, 520, 470, 5, 17, s, 0.8)
    luz = E.luz(s)
    if luz < 1:
        ctx.rectangle(-3000, -2000, 9000, 6000)
        ctx.set_source_rgba(0.02, 0.03, 0.08, 0.75 * (1 - luz))
        ctx.fill()


def loja_meio(ctx, s, nv):
    x, y, w, h = PORTA
    # lá fora (a rua clara) e os zumbis grudados no vidro
    ctx.rectangle(x, y, w, h)
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, *hexrgb("#BFD8E8"))
    g.add_color_stop_rgb(1, *hexrgb("#E8E2D0"))
    ctx.set_source(g)
    ctx.fill()
    if E.tem_zumbis_porta(s):
        ctx.save()
        ctx.rectangle(x, y, w, h)
        ctx.clip()
        pts = [(x + 80 + 110 * k, y + 330 + 30 * (k % 2), 0.95) for k in range(5)]
        horda(ctx, s, pts, valdi=2 if nv["id"] in ("dia10",) else None, olha=0.6)
        ctx.restore()
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgba(0.85, 0.95, 1.0, 0.22)
    ctx.fill()
    for k in range(3):
        ctx.move_to(x + 60 + 170 * k, y + 40)
        ctx.line_to(x + 140 + 170 * k, y + 160)
        ctx.set_source_rgba(1, 1, 1, 0.35)
        ctx.set_line_width(10)
        ctx.stroke()
    ctx.rectangle(x, y, w, h)
    ctx.set_source_rgb(*hexrgb("#7A7F88"))
    ctx.set_line_width(22)
    ctx.stroke()
    ctx.move_to(x + w / 2, y)
    ctx.line_to(x + w / 2, y + h)
    ctx.stroke()
    L.placa_pendurada(ctx, "ENTRADA", x + w / 2, y - 40, s, 34, "#2E6BD8", fase=1.3)
    if E.trancado(s):
        ctx.save()
        ctx.translate(x + w / 2, y + h * 0.55)
        M.ret_arredondado(ctx, -40, -26, 80, 70, 10)
        contorno(ctx, hexrgb("#C9A227"), 5)
        ctx.arc(0, -26, 26, math.pi, TAU)
        ctx.set_line_width(9)
        ctx.set_source_rgb(*hexrgb("#8A8A8A"))
        ctx.stroke()
        ctx.restore()
    for i, xx in enumerate((520, 820)):                            # caixas 2 e 3 (balcão atrás)
        L.balcao_caixa(ctx, xx + 60, 690, 380, 0.75, s, numero=str(i + 2))
    L.placa_pendurada(ctx, "OFERTA: COXINHA R$ 7,98", 960, 150, s, 34, "#D7262E", fase=0.5)
    L.placa_pendurada(ctx, "RAÇÃO", 1900, 120, s, 34, "#57C27A", fase=2)
    # o Bolacha no alto da prateleira (dia 1) ou no balcão
    if nv["id"] == "dia1" and not _depois("dia1.arranhao", s, 1.5):
        gato(ctx, 2050, 200, 0.7, s, bravo=ss(0, 1, _ev("dia1.gato", s)))


def loja_atores(ctx, s, nv):
    E.kelly(ctx, s, *LOJA_K)
    L.balcao_caixa(ctx, 1000, 760, 520, 1.0, s, numero="3")
    if nv["id"] in ("dia1", "dia3"):
        k = ss(0, 1, _ev(f"{nv['id']}.radio", s, 1.0))
        radinho(ctx, 800, 748, 0.7, s, ligado=k)
    zs = E.zumbis_dentro(s)
    if zs:
        horda(ctx, s, zs, olha=1.0)
    E.aranhudo(ctx, s, *LOJA_A)
    if nv["id"] in ("dia15",):
        gato(ctx, 1560, 960, 0.6, s, bravo=ss(0, 1, _ev("dia15.gato", s)))
    if nv["id"] == "dia1" and _depois("dia1.arranhao", s, 1.5):
        gato(ctx, 1600, 960, 0.6, s, bravo=1 - ss(1, 3, s - (E.evento("dia1.arranhao") or 0)))


def loja_frente(ctx, s, nv):
    ctx.save()                                                     # ponta de gôndola desfocada à direita
    L.prateleira(ctx, 2450, 60, 420, 1100, 6, 23, s, 1.4)
    ctx.restore()
    if nv["id"] == "dia2":
        k = _ev("dia2.rodinha", s, 3.0)
        for j in range(3):
            carrinho(ctx, -150 + 900 * ss(0, 1, k) + 160 * j, 1080 - 20 * j, 1.25, 0.05 * math.sin(TAU * s + j))
    carrinho(ctx, 2250, 1120, 1.5)


ALVOS_LOJA = {"porta": (-30, 600, 1.7), "gato": (2050, 230, 2.4), "radio": (800, 690, 2.6),
              "tranca": (-30, 640, 2.0), "cliente": (-30, 620, 1.6), "rodinha": (500, 940, 1.6),
              "isqueiro": (1450, 640, 2.6), "alarme": (960, 180, 1.6), "deposito": (2200, 500, 1.6),
              "valdi": (-30, 600, 1.8), "ketchup": (1100, 980, 1.6), "grade": (1500, 120, 1.9),
              "fita": (1450, 560, 2.0), "etiqueta": (1500, 700, 1.8)}


# ================================================================== CORREDOR (olhando o corredor no sentido do fundo)
COR_A = (1180, 1000)
COR_K = (720, 700, 0.42)


def corredor_fundo(ctx, s, nv):
    g = cairo.LinearGradient(0, 0, 0, 1080)
    g.add_color_stop_rgb(0, *hexrgb("#EDE7D6"))
    g.add_color_stop_rgb(1, *hexrgb("#C9BEA6"))
    ctx.rectangle(-1500, -500, 5000, 2200)
    ctx.set_source(g)
    ctx.fill()
    # parede do fim do corredor + porta do depósito
    ctx.rectangle(760, 300, 400, 320)
    ctx.set_source_rgb(*hexrgb("#D9D2C2"))
    ctx.fill()
    M.ret_arredondado(ctx, 880, 400, 160, 220, 8)
    contorno(ctx, hexrgb("#7A6A5A"), 4)
    M.texto(ctx, "DEPÓSITO", 960, 390, 26, hexrgb("#D7262E"), 0)
    if nv["id"] == "dia7" and _depois("dia7.disfarce", s, 0.5):
        horda(ctx, s, [(820 + 60 * k, 590, 0.26) for k in range(5)], olha=0.0)
    luz = E.luz(s)
    if luz < 1:
        ctx.rectangle(-3000, -2000, 9000, 6000)
        ctx.set_source_rgba(0.02, 0.03, 0.08, 0.7 * (1 - luz))
        ctx.fill()


def corredor_meio(ctx, s, nv):
    # piso em perspectiva até o fundo
    ctx.move_to(760, 620)
    ctx.line_to(1160, 620)
    ctx.line_to(2600, 1200)
    ctx.line_to(-700, 1200)
    ctx.close_path()
    ctx.set_source_rgb(*hexrgb("#D8D2C4"))
    ctx.fill()
    for i in range(-8, 9):
        ctx.move_to(960 + i * 25, 620)
        ctx.line_to(960 + i * 210, 1200)
    ctx.set_source_rgba(0.55, 0.5, 0.42, 0.3)
    ctx.set_line_width(3)
    ctx.stroke()
    # as duas gôndolas fugindo para o fundo (faixas de produto)
    for lado in (-1, 1):
        x_perto, x_longe = 960 + lado * 1400, 960 + lado * 200
        for j in range(6):
            y_p, y_l = 1100 - j * 190, 600 - j * 52
            cor = L.CORES_PROD[(j * 3 + (lado > 0)) % len(L.CORES_PROD)]
            ctx.move_to(x_perto, y_p)
            ctx.line_to(x_longe, y_l)
            ctx.line_to(x_longe, y_l - 40)
            ctx.line_to(x_perto, y_p - 150)
            ctx.close_path()
            ctx.set_source_rgb(*hexrgb(cor))
            ctx.fill()
            ctx.move_to(x_perto, y_p)
            ctx.line_to(x_longe, y_l)
            ctx.set_source_rgb(*hexrgb("#B9B2A6"))
            ctx.set_line_width(12)
            ctx.stroke()
    L.placa_pendurada(ctx, "CORREDOR 7: VELAS E BISCOITOS", 960, 170, s, 30, "#B05ED0", fase=0.8)
    if nv["id"] == "dia11":                                        # trinta velas acesas no chão
        for k in range(16):
            x = 600 + 50 * k + 30 * rnd(k, 1)
            y = 900 + 60 * rnd(k, 2)
            ctx.rectangle(x - 8, y - 30, 16, 30)
            ctx.set_source_rgb(*hexrgb("#E8D8F0"))
            ctx.fill()
            M.brilho(ctx, x, y - 40, 40 + 6 * math.sin(TAU * s * 3 + k), "#FFC860", 0.5)


def corredor_atores(ctx, s, nv):
    E.kelly(ctx, s, *COR_K)
    carrinho(ctx, 720, 1080, 1.2)
    E.aranhudo(ctx, s, *COR_A)
    if nv["id"] == "dia11":
        k = _ev("dia11.extintor", s, 0.6)
        if k > 0:                                                   # nuvem de pó branco
            t = s - E.evento("dia11.extintor")
            for j in range(14):
                a = rnd(j, 1) * TAU
                r = 80 + 260 * ss(0, 1.2, t) * rnd(j, 2)
                ctx.arc(760 + r * math.cos(a), 380 + 0.6 * r * math.sin(a), 70 + 60 * rnd(j, 3), 0, TAU)
                ctx.set_source_rgba(1, 1, 1, 0.75 * (1 - ss(2.5, 6.0, t)))
                ctx.fill()


def corredor_frente(ctx, s, nv):
    for lado in (-1, 1):                                            # quina das gôndolas bem perto da lente
        x = 960 + lado * 1500
        M.ret_arredondado(ctx, x - 160, -100, 320, 1300, 20)
        contorno(ctx, hexrgb("#E9E4DA"), 6)
        for j in range(5):
            ctx.rectangle(x - 150, 120 + j * 220, 300, 18)
            ctx.set_source_rgb(*hexrgb("#B9B2A6"))
            ctx.fill()


ALVOS_COR = {"disfarce": (1180, 560, 2.4), "viram": (960, 520, 2.6), "cheiram": (960, 520, 3.0),
             "deposito": (960, 480, 2.4), "coxinha": (300, 700, 1.8), "velas": (900, 900, 1.6),
             "extintor": (760, 420, 2.0), "luz": (960, 200, 1.4), "supino": (1180, 700, 1.6),
             "corrida": (960, 700, 1.2), "laranja": (1180, 560, 2.2)}


# ================================================================== DEPÓSITO (caixas, prateleiras de metal, zumbis)
DEP_A = (1400, 900)
DEP_K = (1900, 640, 0.38)


def deposito_fundo(ctx, s, nv):
    ctx.rectangle(-1500, -500, 5000, 2200)
    ctx.set_source_rgb(*hexrgb("#5E5A54"))
    ctx.fill()
    for k in range(-6, 14):                                         # blocos de concreto
        for j in range(8):
            ctx.rectangle(k * 200 + (j % 2) * 100, j * 90, 196, 86)
            ctx.set_source_rgba(1, 1, 1, 0.04 + 0.03 * rnd(k * 13 + j, 1))
            ctx.fill()
    for xx in (-500, 300, 2200):                                    # estantes de metal com caixas
        for j in range(4):
            ctx.rectangle(xx, 180 + j * 170, 520, 12)
            ctx.set_source_rgb(*hexrgb("#8A8E94"))
            ctx.fill()
            for c in range(4):
                caixa_papelao(ctx, xx + 10 + c * 128, 180 + j * 170 - 110, 118, 108, c + j)
    lamp = 0.5 + 0.5 * math.sin(TAU * s / 2.7)
    ctx.move_to(1000, -50)
    ctx.line_to(1000 + 30 * math.sin(TAU * s / 2.7), 160)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(3)
    ctx.stroke()
    M.brilho(ctx, 1000 + 30 * math.sin(TAU * s / 2.7), 180, 700, "#FFE8A0", 0.25 + 0.05 * lamp)


def deposito_meio(ctx, s, nv):
    ctx.rectangle(-1500, 860, 5000, 600)
    ctx.set_source_rgb(*hexrgb("#4A4640"))
    ctx.fill()
    for c in range(5):                                              # pilha onde o Aranhudo está encurralado
        caixa_papelao(ctx, 1220 + (c % 3) * 130, 900 - (c // 3) * 120 - 120, 125, 118, c, "FRÁGIL" if c == 1 else None)


def deposito_atores(ctx, s, nv):
    morde = _ev(f"{nv['id']}.mordida", s, 0.25) if nv["id"] == "dia29" else 0.0
    torto = ss(0, 1, _ev("dia29.entortou", s, 1.2)) if nv["id"] == "dia29" else 0.0
    perto = 0.0 if nv["id"] == "dia25" and not _depois("dia25.destrava", s) else 1.0
    if perto:
        avanco = ss(nv["t0"], nv["t1"], s)
        pts = [(300 + 140 * k + 120 * avanco, 760 + 40 * (k % 2), 0.9 + 0.05 * (k % 3)) for k in range(6)]
        horda(ctx, s, pts, valdi=5 if nv["id"] in ("abertura", "dia29") else None, morde=morde, torto=torto)
    if nv["id"] in ("dia25", "dia29"):
        E.kelly(ctx, s, *DEP_K)
        caixa_papelao(ctx, 1700, 760, 400, 320, 2, "ARROZ 5KG")
    E.aranhudo(ctx, s, *DEP_A)


def deposito_frente(ctx, s, nv):
    for x in (-700, 2500):
        for j in range(3):
            caixa_papelao(ctx, x + (j % 2) * 60, 900 - j * 260, 380, 260, j)
    ctx.move_to(-200, -100)                                         # corrente pendurada balançando
    ctx.curve_to(-160, 200, -220 + 30 * math.sin(TAU * s / 3.1), 380, -190, 520)
    ctx.set_source_rgb(*hexrgb("#3A3A3A"))
    ctx.set_line_width(14)
    ctx.stroke()


ALVOS_DEP = {"valdi": (900, 640, 2.2), "mordida": (1150, 560, 2.8), "entortou": (1100, 600, 3.2),
             "destrava": (500, 600, 1.4), "tropeca": (1500, 900, 1.6), "carrega": (1600, 560, 1.4),
             "apagou": (960, 400, 1.0)}


# ================================================================== RUA (fachada do mercado do Seu Zé)
RUA_A = (1180, 1010)


def rua_fundo(ctx, s, nv):
    g = cairo.LinearGradient(0, -400, 0, 700)
    g.add_color_stop_rgb(0, *hexrgb("#6FB3E8"))
    g.add_color_stop_rgb(1, *hexrgb("#DDEFFA"))
    ctx.rectangle(-2000, -800, 6000, 2000)
    ctx.set_source(g)
    ctx.fill()
    for k in range(-5, 12):                                         # prédios
        h = 380 + 260 * rnd(k, 1)
        x = k * 260
        ctx.rectangle(x, 700 - h, 240, h + 200)
        contorno(ctx, hexrgb(["#E8D8C0", "#D0B8A0", "#C8D0D8", "#E0C8B0"][k % 4]), 4)
        for jj in range(int(h // 90)):
            for ii in range(3):
                ctx.rectangle(x + 30 + ii * 70, 700 - h + 30 + jj * 90, 40, 50)
                ctx.set_source_rgba(0.3, 0.5, 0.7, 0.45)
                ctx.fill()


def rua_meio(ctx, s, nv):
    ctx.rectangle(-2000, 760, 6000, 600)                            # calçada e rua
    ctx.set_source_rgb(*hexrgb("#BDB6A8"))
    ctx.fill()
    ctx.rectangle(-2000, 1040, 6000, 400)
    ctx.set_source_rgb(*hexrgb("#55565A"))
    ctx.fill()
    ctx.rectangle(300, 260, 1500, 520)                              # fachada
    contorno(ctx, hexrgb("#F2E8D0"), 6)
    M.ret_arredondado(ctx, 380, 200, 1340, 120, 16)
    contorno(ctx, hexrgb("#D7262E"), 6)
    M.texto(ctx, "MERCADO DO SEU ZÉ", 1050, 285, 78, (1, 1, 1), 8)
    for k in range(2):
        ctx.rectangle(420 + k * 900, 400, 480, 380)
        ctx.set_source_rgba(0.75, 0.88, 0.95, 0.9)
        ctx.fill_preserve()
        ctx.set_source_rgb(*hexrgb("#7A7F88"))
        ctx.set_line_width(12)
        ctx.stroke()
    M.texto(ctx, "COXINHA R$ 7,98", 660, 520, 44, hexrgb("#D7262E"), 0)
    # gente de desenho passando (sem olhar para ele)
    for i in range(4):
        x = (-400 + ((s * (60 + 15 * i) + 700 * i) % 2800))
        L.gente(ctx, x, 830, 0.85, s, i + 2, olha=1.0 if i % 2 else -1.0)


def rua_atores(ctx, s, nv):
    E.aranhudo(ctx, s, *RUA_A)


def rua_frente(ctx, s, nv):
    ctx.rectangle(2300, -200, 40, 1400)                             # poste
    ctx.set_source_rgb(*hexrgb("#3A3E44"))
    ctx.fill()
    M.ret_arredondado(ctx, -500, 880, 200, 300, 20)                 # lixeira
    contorno(ctx, hexrgb("#2E8B57"), 6)


ALVOS_RUA = {"fachada": (1050, 400, 1.3)}


# ================================================================== TELHADO (noite, cidade, sinal de fogo)
TEL_A = (1120, 990)
TEL_K = (1480, 600, 0.4)


def telhado_fundo(ctx, s, nv):
    g = cairo.LinearGradient(0, -400, 0, 800)
    g.add_color_stop_rgb(0, *hexrgb("#0B1030"))
    g.add_color_stop_rgb(1, *hexrgb("#2A2350"))
    ctx.rectangle(-2000, -800, 6000, 2200)
    ctx.set_source(g)
    ctx.fill()
    for k in range(80):
        ctx.arc(-1500 + 5000 * rnd(k, 1), -300 + 800 * rnd(k, 2), 2 + 2 * rnd(k, 3), 0, TAU)
        ctx.set_source_rgba(1, 1, 1, 0.4 + 0.4 * math.sin(TAU * s * 0.5 + k))
        ctx.fill()
    ctx.arc(1600, 120, 80, 0, TAU)
    ctx.set_source_rgb(*hexrgb("#F4F0D0"))
    ctx.fill()
    for k in range(-8, 16):
        h = 200 + 300 * rnd(k, 4)
        ctx.rectangle(k * 220, 760 - h, 200, h + 100)
        ctx.set_source_rgb(*hexrgb("#141830"))
        ctx.fill()
        for jj in range(int(h // 60)):
            for ii in range(3):
                if rnd(k * 31 + jj * 7 + ii, 5) > 0.55:
                    ctx.rectangle(k * 220 + 30 + ii * 55, 760 - h + 20 + jj * 60, 26, 30)
                    ctx.set_source_rgba(1, 0.85, 0.4, 0.7)
                    ctx.fill()


def telhado_meio(ctx, s, nv):
    ctx.rectangle(-2000, 820, 6000, 600)
    ctx.set_source_rgb(*hexrgb("#3A3A44"))
    ctx.fill()
    M.ret_arredondado(ctx, 100, 420, 340, 400, 30)                  # caixa d'água
    contorno(ctx, hexrgb("#5A6A7A"), 6)
    M.texto(ctx, "SEU ZÉ", 270, 640, 44, (1, 1, 1), 5)
    k = _ev("dia30.heli", s, 3.0) if nv["id"] in ("dia30", "final") else 0.0
    if nv["id"] == "final":
        k = 1.0
    if k > 0:                                                       # helicóptero de desenho com holofote
        x, y = 1500 + 120 * math.sin(TAU * s / 4), lerp(-300, 180, ss(0, 1, k))
        ctx.move_to(x - 40, y + 60)
        ctx.line_to(x - 300, 1000)
        ctx.line_to(x + 300, 1000)
        ctx.line_to(x + 40, y + 60)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 0.8, 0.18)
        ctx.fill()
        M.ret_arredondado(ctx, x - 170, y - 70, 340, 140, 70)
        contorno(ctx, hexrgb("#E8C030"), 7)
        ctx.arc(x + 80, y - 10, 46, 0, TAU)
        contorno(ctx, hexrgb("#9AD0F0"), 5)
        ctx.move_to(x - 320 * math.cos(TAU * s * 4), y - 100)
        ctx.line_to(x + 320 * math.cos(TAU * s * 4), y - 100)
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(10)
        ctx.stroke()


def telhado_atores(ctx, s, nv):
    fogo = _ev("dia30.fogo", s, 0.8) if nv["id"] == "dia30" else (1.0 if nv["id"] == "final" else 0.0)
    ctx.save()                                                      # barril do sinal de fogo
    ctx.translate(700, 880)
    M.ret_arredondado(ctx, -90, -160, 180, 200, 16)
    contorno(ctx, hexrgb("#5A4A3A"), 6)
    if fogo > 0:
        for j in range(7):
            a = TAU * j / 7
            h = 160 + 90 * math.sin(TAU * s * 3 + j)
            ctx.move_to(-70 + 20 * j, -160)
            ctx.curve_to(-80 + 20 * j, -160 - h * 0.6, -50 + 20 * j + 20 * math.sin(a + s * 5), -160 - h, -60 + 20 * j, -160 - h * fogo)
            ctx.curve_to(-40 + 20 * j, -160 - h * 0.5, -50 + 20 * j, -170, -50 + 20 * j, -160)
            ctx.set_source_rgba(1, 0.5 + 0.3 * rnd(j, 1), 0.1, 0.85)
            ctx.fill()
        M.brilho(ctx, 0, -260, 500 * fogo, "#FF8A2A", 0.5)
    ctx.restore()
    if nv["id"] == "dia30" and not _depois("dia30.telhado", s):
        horda(ctx, s, [(200 + 160 * k, 840, 0.75) for k in range(4)], olha=1.0)
    E.kelly(ctx, s, *TEL_K)
    caixa_papelao(ctx, 1290, 760, 380, 320, 1, "TELHADO")
    E.aranhudo(ctx, s, *TEL_A)


def telhado_frente(ctx, s, nv):
    ctx.rectangle(-2000, 1010, 6000, 200)                           # mureta
    contorno(ctx, hexrgb("#6A6A74"), 6)


ALVOS_TEL = {"fogo": (700, 600, 1.8), "heli": (1500, 200, 1.4), "telhado": (960, 500, 1.0),
             "caminha": (700, 600, 1.3), "telefone": (960, 540, 1.0), "capacete": (1500, 200, 2.2)}


# ================================================================== registro
CENARIOS = {
    "loja": dict(camadas=[(0.45, loja_fundo), (0.82, loja_meio), (1.0, loja_atores), (1.45, loja_frente)],
                 A=LOJA_A, K=LOJA_K, Z=(-30, 600), alvos=ALVOS_LOJA, geral=(960, 560, 1.0), x0=-700, x1=2700),
    "corredor": dict(camadas=[(0.35, corredor_fundo), (0.8, corredor_meio), (1.0, corredor_atores),
                              (1.6, corredor_frente)],
                     A=COR_A, K=COR_K, Z=(960, 560), alvos=ALVOS_COR, geral=(960, 560, 1.0), x0=-600, x1=2500),
    "deposito": dict(camadas=[(0.4, deposito_fundo), (0.8, deposito_meio), (1.0, deposito_atores),
                              (1.5, deposito_frente)],
                     A=DEP_A, K=DEP_K, Z=(800, 560), alvos=ALVOS_DEP, geral=(1000, 560, 1.0), x0=-600, x1=2600),
    "rua": dict(camadas=[(0.3, rua_fundo), (0.75, rua_meio), (1.0, rua_atores), (1.5, rua_frente)],
                A=RUA_A, K=None, Z=(960, 600), alvos=ALVOS_RUA, geral=(1000, 540, 1.0), x0=-700, x1=2700),
    "telhado": dict(camadas=[(0.2, telhado_fundo), (0.65, telhado_meio), (1.0, telhado_atores), (1.4, telhado_frente)],
                    A=TEL_A, K=TEL_K, Z=(500, 640), alvos=ALVOS_TEL, geral=(960, 540, 1.0), x0=-700, x1=2700),
}
# nomes do roteiro.txt -> cenário
APELIDO = {"caixa": "loja", "porta": "loja", "loja": "loja", "corredor": "corredor", "deposito": "deposito",
           "rua": "rua", "telhado": "telhado"}
# o dia 1 começa na rua e entra na loja na fala "Para ver ela"
TROCAS = {"dia1": {7: "loja"}}
# quem está em cena (além do Aranhudo)
SEM_KELLY = {"abertura", "rua"}

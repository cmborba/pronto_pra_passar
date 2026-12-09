"""Cenários e elenco do EP04 (zumbi no mercado) para o motor_cena.

Cada cenário é um mundo mais largo que a tela, desenhado em CAMADAS com profundidade (parallax `p`):
  p < 1  fundo (anda menos quando a câmera anda), p = 1 plano dos atores, p > 1 primeiro plano (passa rápido).
Os desenhos aqui são o RASCUNHO (estilo storyboard). Para trocar uma camada por FOTO de verdade, ponha
fotos/<cenario>_<camada>.jpg nesta pasta: a foto ocupa a camada inteira (ver motor_cena.foto_camada).

Coordenadas: mundo 1920x1080 na posição "em casa" da câmera; os cenários vão de X0 a X1 na horizontal.
"""
import math
from pathlib import Path

import cairo
import cv2
import numpy as np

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


# ================================================================== FOTOS REAIS (fundo de cada cenário)
# Cada cenário tem uma foto de banco grátis (ver fotos/banco/CREDITOS.md) presa ao mundo: o ponto (px, py) da foto
# vai para (ox + k*px, oy + k*py). As placas em inglês/russo/marca são cobertas por placas em português
# desenhadas na própria foto; pessoas reais são apagadas (inpaint). Atores e objetos de desenho entram por cima.
BANCO = Path(__file__).resolve().parent / "fotos" / "banco"
MARGEM = 300            # px da foto espelhados em volta (cobre o respiro/tremor da câmera nas bordas)
FONTE_PLACA = "Inter Display"


def _placa(ctx, q, txt, fundo="#2E6BD8", cor="#FFFFFF", oval=False):
    """Placa plana (ou oval) no quadrilátero q = (x0, y0, x1, y1) ou [TL, TR, BR, BL] em px da foto."""
    if len(q) == 4 and not isinstance(q[0], (tuple, list)):
        x0, y0, x1, y1 = q
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    (ax, ay), (bx, by), _, (dx, dy) = q
    w, h = math.hypot(bx - ax, by - ay), math.hypot(dx - ax, dy - ay)
    ctx.save()
    ctx.transform(cairo.Matrix(xx=(bx - ax) / w, yx=(by - ay) / w, xy=(dx - ax) / h, yy=(dy - ay) / h, x0=ax, y0=ay))
    if oval:
        ctx.save()
        ctx.translate(w / 2, h / 2)
        ctx.scale(w / 2, h / 2)
        ctx.arc(0, 0, 1, 0, TAU)
        ctx.restore()
    else:
        ctx.rectangle(0, 0, w, h)
    g = cairo.LinearGradient(0, 0, 0, h)
    r, gg, b = hexrgb(fundo)
    g.add_color_stop_rgb(0, min(1, r * 1.12), min(1, gg * 1.12), min(1, b * 1.12))
    g.add_color_stop_rgb(1, r * 0.86, gg * 0.86, b * 0.86)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.set_line_width(max(1.5, h * 0.03))
    ctx.stroke()
    linhas = txt.split("\n")
    ctx.select_font_face(FONTE_PLACA, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    tam = h * (0.62 if len(linhas) == 1 else 0.78 / len(linhas))
    ctx.set_font_size(tam)
    larg = max(ctx.text_extents(l).width for l in linhas)
    lim = w * (0.70 if oval else 0.88)
    if larg > lim:
        tam *= lim / larg
        ctx.set_font_size(tam)
    ctx.set_source_rgb(*hexrgb(cor))
    for i, l in enumerate(linhas):
        e = ctx.text_extents(l)
        ctx.move_to(w / 2 - e.width / 2 - e.x_bearing, h * (i + 0.5) / len(linhas) + tam * 0.36)
        ctx.show_text(l)
    ctx.restore()


class Foto:
    def __init__(self, arquivo, fv=0.5, k=None, px_centro=None, oy=None, apaga=(), placas=(), satur=0.85,
                 brilho=1.0, desfoca=0.9):
        self.arquivo, self.apaga, self.placas = arquivo, apaga, placas
        self.satur, self.brilho, self.desfoca = satur, brilho, desfoca
        img = cv2.imread(str(BANCO / arquivo))
        self.h, self.w = img.shape[:2]
        self.k = k or 2520 / self.w
        self.ox = 960 - self.k * (self.w / 2 if px_centro is None else px_centro)
        self.oy = (-60 - (self.h * self.k - 1200) * fv) if oy is None else oy
        self._sf = None

    def m(self, px, py):
        """px da foto -> mundo."""
        return self.ox + self.k * px, self.oy + self.k * py

    def limites(self, folga=0):
        return self.ox + folga, self.ox + self.k * self.w - folga

    def superficie(self):
        if self._sf is None:
            img = cv2.imread(str(BANCO / self.arquivo))
            if self.apaga:
                masc = np.zeros(img.shape[:2], np.uint8)
                for x0, y0, x1, y1 in self.apaga:
                    masc[y0:y1, x0:x1] = 255
                img = cv2.inpaint(img, masc, 9, cv2.INPAINT_TELEA)
            bgra = np.ascontiguousarray(cv2.cvtColor(img, cv2.COLOR_BGR2BGRA))
            sf = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, self.w, self.h, self.w * 4)
            c = cairo.Context(sf)
            for pl in self.placas:
                _placa(c, *pl[:2], **(pl[2] if len(pl) > 2 else {}))
            sf.flush()
            f = bgra[..., :3].astype(np.float32)
            cinza = f.mean(axis=2, keepdims=True)
            f = (cinza + (f - cinza) * self.satur) * self.brilho
            f = cv2.GaussianBlur(f, (0, 0), self.desfoca)
            f = cv2.copyMakeBorder(np.clip(f, 0, 255).astype(np.uint8), MARGEM, MARGEM, MARGEM, MARGEM,
                                   cv2.BORDER_REFLECT)
            self._px = np.ascontiguousarray(cv2.cvtColor(f, cv2.COLOR_BGR2BGRA))
            hh, ww = self._px.shape[:2]
            self._sf = cairo.ImageSurface.create_for_data(memoryview(self._px), cairo.FORMAT_ARGB32, ww, hh, ww * 4)
        return self._sf

    def pinta(self, ctx, recorte=None):
        """Pinta a foto no mundo; recorte = polígono em px da foto (para pôr um pedaço da foto NA FRENTE de algo)."""
        sf = self.superficie()
        ctx.save()
        ctx.translate(self.ox, self.oy)
        ctx.scale(self.k, self.k)
        if recorte:
            ctx.move_to(*recorte[0])
            for p in recorte[1:]:
                ctx.line_to(*p)
            ctx.close_path()
            ctx.clip()
        ctx.set_source_surface(sf, -MARGEM, -MARGEM)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.restore()


def escuro(ctx, s, forca=0.75):
    luz = E.luz(s)
    if luz < 1:
        ctx.rectangle(-3000, -2000, 9000, 6000)
        ctx.set_source_rgba(0.02, 0.03, 0.08, forca * (1 - luz))
        ctx.fill()


def _pes(foto, px, py, e):
    """Zumbi com os pés no ponto (px, py) da foto: devolve (x, y, esc) no mundo (y do zumbi = pés - 230*esc)."""
    x, y = foto.m(px, py)
    return x, y - 230 * e, e


# ================================================================== LOJA (porta · caixas · Kelly no caixa 3)
F_LOJA = Foto("caixa_vazio.jpg", fv=0.9, brilho=0.93, apaga=[(655, 545, 745, 690)], placas=[
    ([(802, 342), (908, 292), (908, 393), (802, 428)], "CAIXA\n3", {"fundo": "#1F5FAF"}),
    ([(1328, 177), (1425, 158), (1425, 398), (1328, 420)], "OFERTA\nDO\nDIA", {"fundo": "#C8202A"}),
    ([(1432, 150), (1538, 117), (1538, 375), (1432, 398)], "COXINHA\nR$\n7,98", {"fundo": "#F2C230", "cor": "#B01818"}),
    ((248, 360, 420, 393), "VOLTE SEMPRE", {"fundo": "#2E6BD8"}),
    ((705, 470, 935, 540), "MERCADO DO\nSEU ZÉ", {"fundo": "#2E8B3A"}),
    ((1305, 555, 1400, 630), "PROMO\nÇÃO", {"fundo": "#D7262E"}),
    ((1010, 498, 1105, 526), "HORTIFRUTI", {"fundo": "#2E8B3A"}),
    ((425, 480, 495, 600), "PÃO\nR$1", {"fundo": "#D7262E"}),
    ((652, 552, 750, 688), "CAIXA\nFECHADO", {"fundo": "#F2C230", "cor": "#2A2A2A"}),
])
LOJA_A = F_LOJA.m(470, 950)                 # pés do Aranhudo (chão livre, perto da porta)
LOJA_K = (*F_LOJA.m(1262, 592), 0.42)       # pescoço da Kelly (atrás do balcão do caixa 3)
BALCAO = [(1165, 728), (1585, 728), (1600, 1110), (1165, 1110)]     # frente do balcão (na frente da Kelly)
VIDRO = (20, 505, 326, 676)                 # porta de vidro do fundo (zumbis lá fora)
PORTA_C = F_LOJA.m(228, 590)


def loja_fundo(ctx, s, nv):
    F_LOJA.pinta(ctx)
    if E.tem_zumbis_porta(s):                                      # zumbis grudados no vidro da entrada
        x0, y0 = F_LOJA.m(*VIDRO[:2])
        x1, y1 = F_LOJA.m(*VIDRO[2:])
        ctx.save()
        ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
        ctx.clip()
        pts = [_pes(F_LOJA, 70 + 52 * k, 668 + 6 * (k % 2), 0.43) for k in range(5)]
        horda(ctx, s, pts, valdi=2 if nv["id"] in ("dia10",) else None, olha=0.6)
        ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
        ctx.set_source_rgba(0.85, 0.95, 1.0, 0.18)
        ctx.fill()
        ctx.restore()
    if E.trancado(s):                                              # cadeado na porta
        ctx.save()
        ctx.translate(*F_LOJA.m(228, 600))
        ctx.scale(0.42, 0.42)
        M.ret_arredondado(ctx, -40, -26, 80, 70, 10)
        contorno(ctx, hexrgb("#C9A227"), 5)
        ctx.arc(0, -26, 26, math.pi, TAU)
        ctx.set_line_width(9)
        ctx.set_source_rgb(*hexrgb("#8A8A8A"))
        ctx.stroke()
        ctx.restore()
    if nv["id"] == "dia1" and not _depois("dia1.arranhao", s, 1.5):  # o Bolacha em cima da caixa de papelão
        gato(ctx, *GATO_CAIXA, 0.55, s, bravo=ss(0, 1, _ev("dia1.gato", s)))
    E.kelly(ctx, s, *LOJA_K)
    F_LOJA.pinta(ctx, recorte=BALCAO)                              # o balcão de verdade na frente da Kelly
    if nv["id"] in ("dia1", "dia3"):
        k = ss(0, 1, _ev(f"{nv['id']}.radio", s, 1.0))
        radinho(ctx, *RADIO, 0.5, s, ligado=k)
    escuro(ctx, s)


GATO_CAIXA = F_LOJA.m(1800, 600)
RADIO = (F_LOJA.m(1215, 732)[0], F_LOJA.m(1215, 732)[1] - 15)


def loja_atores(ctx, s, nv):
    zs = E.zumbis_dentro(s)
    if zs:
        horda(ctx, s, zs, olha=1.0)
    E.aranhudo(ctx, s, *LOJA_A)
    if nv["id"] in ("dia15",):
        gato(ctx, *F_LOJA.m(700, 985), 1.0, s, bravo=ss(0, 1, _ev("dia15.gato", s)))
    if nv["id"] == "dia1" and _depois("dia1.arranhao", s, 1.5):
        gato(ctx, *F_LOJA.m(680, 985), 1.0, s, bravo=1 - ss(1, 3, s - (E.evento("dia1.arranhao") or 0)))


def loja_frente(ctx, s, nv):
    if nv["id"] == "dia2":
        k = _ev("dia2.rodinha", s, 3.0)
        for j in range(3):
            carrinho(ctx, -150 + 900 * ss(0, 1, k) + 160 * j, 1080 - 20 * j, 1.25, 0.05 * math.sin(TAU * s + j))
    carrinho(ctx, 2300, 1130, 1.6)


_LA = LOJA_A
ALVOS_LOJA = {"porta": (PORTA_C[0], PORTA_C[1] - 20, 2.6), "tranca": (PORTA_C[0], PORTA_C[1], 2.8),
              "cliente": (PORTA_C[0] + 60, PORTA_C[1], 2.0), "valdi": (PORTA_C[0], PORTA_C[1] - 30, 2.6),
              "gato": (GATO_CAIXA[0], GATO_CAIXA[1] - 40, 2.6), "radio": (RADIO[0], RADIO[1] - 40, 2.8),
              "rodinha": (500, 900, 1.6), "isqueiro": (_LA[0], _LA[1] - 440, 2.4), "fita": (_LA[0], _LA[1] - 400, 2.2),
              "alarme": (960, 150, 1.5), "deposito": (*F_LOJA.m(1700, 470), 1.6),
              "ketchup": (LOJA_K[0], LOJA_K[1] + 160, 1.8), "grade": (*F_LOJA.m(760, 180), 1.9),
              "etiqueta": (*F_LOJA.m(760, 560), 1.8)}
CAMINHO_Z = {"dia1": (_pes(F_LOJA, 228, 672, 0.43), _pes(F_LOJA, 380, 860, 1.3)),
             "dia15": ((F_LOJA.m(760, 0)[0], -500, 1.35), _pes(F_LOJA, 760, 940, 1.35))}


# ================================================================== CORREDOR (olhando o corredor no sentido do fundo)
F_COR = Foto("corredor_estreito.jpg", fv=0.42, satur=0.8, brilho=0.95, placas=[
    ((560, 300, 860, 372), "CORREDOR 7\nVELAS E BISCOITOS", {"fundo": "#7E3FA8"}),
    ((818, 418, 962, 452), "DEPÓSITO", {"fundo": "#F2EEE4", "cor": "#C81E1E"}),
])
COR_A = F_COR.m(900, 1080)
COR_K = (*F_COR.m(690, 560), 0.28)
COR_CARRO = F_COR.m(700, 840)
COR_FIM = F_COR.m(880, 520)


def corredor_fundo(ctx, s, nv):
    F_COR.pinta(ctx)
    if nv["id"] == "dia7" and _depois("dia7.disfarce", s, 0.5):     # zumbis lá no fim do corredor
        horda(ctx, s, [_pes(F_COR, 800 + 42 * k, 600 + 5 * (k % 2), 0.42) for k in range(5)], olha=0.0)
    E.kelly(ctx, s, *COR_K)
    carrinho(ctx, *COR_CARRO, 1.05)
    if nv["id"] == "dia11":                                        # trinta velas acesas no chão
        for k in range(16):
            x = COR_A[0] - 420 + 52 * k + 30 * rnd(k, 1)
            y = COR_A[1] - 150 + 80 * rnd(k, 2)
            ctx.rectangle(x - 8, y - 30, 16, 30)
            ctx.set_source_rgb(*hexrgb("#E8D8F0"))
            ctx.fill()
            M.brilho(ctx, x, y - 40, 40 + 6 * math.sin(TAU * s * 3 + k), "#FFC860", 0.5)
    escuro(ctx, s, 0.7)


def corredor_atores(ctx, s, nv):
    E.aranhudo(ctx, s, *COR_A)
    if nv["id"] == "dia11":
        k = _ev("dia11.extintor", s, 0.6)
        if k > 0:                                                   # nuvem de pó branco
            t = s - E.evento("dia11.extintor")
            kx, ky = COR_K[0], COR_K[1] - 60
            for j in range(14):
                a = rnd(j, 1) * TAU
                r = 60 + 220 * ss(0, 1.2, t) * rnd(j, 2)
                ctx.arc(kx + r * math.cos(a), ky + 0.6 * r * math.sin(a), 55 + 50 * rnd(j, 3), 0, TAU)
                ctx.set_source_rgba(1, 1, 1, 0.75 * (1 - ss(2.5, 6.0, t)))
                ctx.fill()


def corredor_frente(ctx, s, nv):
    for lado in (-1, 1):                                            # quina das gôndolas bem perto da lente
        x = 960 + lado * 1560
        M.ret_arredondado(ctx, x - 160, -100, 320, 1300, 20)
        contorno(ctx, hexrgb("#E9E4DA"), 6)
        for j in range(5):
            ctx.rectangle(x - 150, 120 + j * 220, 300, 18)
            ctx.set_source_rgb(*hexrgb("#B9B2A6"))
            ctx.fill()


def _alvos_corredor(A, K, fim):
    return {"disfarce": (A[0], A[1] - 560, 2.4), "viram": (fim[0], fim[1] - 60, 2.8),
            "cheiram": (fim[0], fim[1] - 60, 3.2), "deposito": (fim[0], fim[1] - 120, 2.6),
            "coxinha": (A[0] - 600, A[1] - 450, 1.8), "velas": (A[0] - 200, A[1] - 100, 1.6),
            "extintor": (K[0], K[1] - 40, 2.0), "luz": (960, 150, 1.4), "supino": (A[0], A[1] - 380, 1.6),
            "corrida": (A[0], A[1] - 420, 1.2), "laranja": (A[0], A[1] - 560, 2.2), "desviou": (A[0], A[1] - 420, 1.4),
            "quase": (fim[0], fim[1] - 60, 2.4), "sorriu": (K[0], K[1] - 40, 2.4)}


ALVOS_COR = _alvos_corredor(COR_A, COR_K, COR_FIM)


# ================================================================== CORREDOR VAZIO (dia 21: prateleiras saqueadas, treino)
F_VAZ = Foto("prateleiras_vazias.jpg", fv=1.0, satur=0.85, brilho=0.95, apaga=[(1700, 430, 1905, 705)], placas=[
    ((1575, 186, 1697, 219), "PÃES", {"fundo": "#2A2E33"}),
    ((1678, 276, 1772, 301), "BISNAGAS", {"fundo": "#2A2E33"}),
    ((1738, 328, 1810, 349), "BOLOS", {"fundo": "#2A2E33"}),
    ((1350, 0, 1515, 20), "PADARIA", {"fundo": "#2A2E33"}),
])
VAZ_A = F_VAZ.m(1250, 1030)
VAZ_K = (*F_VAZ.m(1540, 600), 0.26)
VAZ_CARRO = F_VAZ.m(1560, 772)


def vazio_fundo(ctx, s, nv):
    F_VAZ.pinta(ctx)
    E.kelly(ctx, s, *VAZ_K)
    if nv["id"] not in SEM_KELLY:
        carrinho(ctx, *VAZ_CARRO, 1.0)
    escuro(ctx, s, 0.7)


def vazio_atores(ctx, s, nv):
    E.aranhudo(ctx, s, *VAZ_A)


def vazio_frente(ctx, s, nv):
    carrinho(ctx, -200, 1150, 1.7, 0.08)


ALVOS_VAZ = _alvos_corredor(VAZ_A, VAZ_K, F_VAZ.m(1300, 460))


# ================================================================== DEPÓSITO (mercado abandonado lá atrás, zumbis)
F_DEP = Foto("loja_abandonada.jpg", fv=0.7, satur=0.8, brilho=0.9, placas=[
    ((222, 135, 585, 285), "ESTOQUE", {"fundo": "#5B8EC0"}),
    ((723, 83, 1118, 248), "SÓ\nFUNCIONÁRIOS", {"fundo": "#5B8EC0"}),
    ((468, 323, 675, 398), "ARROZ", {"fundo": "#2F6FB0"}),
    ((738, 308, 953, 383), "FEIJÃO", {"fundo": "#2F6FB0"}),
    ((730, 387, 888, 435), "PÃO", {"fundo": "#2F6FB0"}),
])
DEP_A = F_DEP.m(1180, 1120)
DEP_K = (1800, 640, 0.4)


def deposito_fundo(ctx, s, nv):
    F_DEP.pinta(ctx)
    lamp = math.sin(TAU * s / 2.7)                                  # lâmpada pendurada balançando
    lx, ly = 960 + 30 * lamp, 40
    ctx.move_to(960, -200)
    ctx.line_to(lx, ly)
    ctx.set_source_rgb(*PRETO)
    ctx.set_line_width(3)
    ctx.stroke()
    M.brilho(ctx, lx, ly + 20, 700, "#FFE8A0", 0.18 + 0.04 * lamp)
    escuro(ctx, s)


def deposito_atores(ctx, s, nv):
    morde = _ev(f"{nv['id']}.mordida", s, 0.25) if nv["id"] == "dia29" else 0.0
    torto = ss(0, 1, _ev("dia29.entortou", s, 1.2)) if nv["id"] == "dia29" else 0.0
    perto = 0.0 if nv["id"] == "dia25" and not _depois("dia25.destrava", s) else 1.0
    if perto:
        avanco = ss(nv["t0"], nv["t1"], s)
        pts = []
        for k in range(6):
            e = 0.95 + 0.2 * (k % 2)
            x, y, e = _pes(F_DEP, 120 + 140 * k, 1000 + 35 * (k % 2), e)
            pts.append((x + 120 * avanco, y, e))
        horda(ctx, s, pts, valdi=5 if nv["id"] in ("abertura", "dia29") else None, morde=morde, torto=torto)
    if nv["id"] in ("dia25", "dia29"):
        E.kelly(ctx, s, *DEP_K)
        caixa_papelao(ctx, 1590, 760, 420, 330, 2, "ARROZ 5KG")
    E.aranhudo(ctx, s, *DEP_A)


def deposito_frente(ctx, s, nv):
    ctx.move_to(-200, -100)                                         # corrente pendurada balançando
    ctx.curve_to(-160, 200, -220 + 30 * math.sin(TAU * s / 3.1), 380, -190, 520)
    ctx.set_source_rgb(*hexrgb("#3A3A3A"))
    ctx.set_line_width(14)
    ctx.stroke()
    for x in (-760, 2560):
        for j in range(3):
            caixa_papelao(ctx, x + (j % 2) * 60, 900 - j * 260, 380, 260, j)


_V = _pes(F_DEP, 120 + 700, 1035, 1.15)
ALVOS_DEP = {"valdi": (_V[0] + 60, _V[1] - 40, 2.2), "mordida": (DEP_A[0] - 120, DEP_A[1] - 520, 2.6),
             "entortou": (_V[0] + 80, _V[1] - 60, 3.0), "destrava": (500, 600, 1.4),
             "tropeca": (DEP_A[0], DEP_A[1] - 200, 1.6), "carrega": (1700, 560, 1.4), "apagou": (960, 400, 1.0)}


# ================================================================== RUA (fachada do mercado do Seu Zé, de dia)
F_RUA = Foto("rua_supernobre.jpg", oy=1067 - 1.3125 * 1255, satur=0.9, placas=[
    ((867, 497, 1103, 645), "MERCADO\nDO SEU ZÉ", {"fundo": "#E8F2E0", "cor": "#D7262E", "oval": True}),
    ((270, 588, 362, 718), "SEU\nZÉ", {"fundo": "#9ACD32", "cor": "#D7262E"}),
    ((1455, 482, 1605, 648), "SEU ZÉ", {"fundo": "#9ACD32", "cor": "#D7262E"}),
    ((768, 712, 1228, 758), "MERCADO DO SEU ZÉ", {"fundo": "#2E8B3A"}),
])
RUA_A = F_RUA.m(820, 1255)
RUA_HA = 450


def rua_fundo(ctx, s, nv):
    F_RUA.pinta(ctx)


def rua_atores(ctx, s, nv):
    E.aranhudo(ctx, s, *RUA_A)


def rua_frente(ctx, s, nv):
    pass


ALVOS_RUA = {"fachada": (*F_RUA.m(985, 600), 1.3)}


# ================================================================== TELHADO (noite, cidade de verdade lá longe, sinal de fogo)
F_TEL = Foto("telhado_cidade.jpg", fv=0.42, satur=0.9, brilho=0.85, desfoca=1.2)
TEL_A = (1120, 990)
TEL_K = (1480, 600, 0.4)


def telhado_fundo(ctx, s, nv):
    F_TEL.pinta(ctx)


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
def _cena(foto, camadas, A, K, Z, alvos, hA=720, x0=None, x1=None, geral=(960, 540, 1.0)):
    a, b = foto.limites(20)
    return dict(camadas=camadas, A=A, K=K, Z=Z, alvos=alvos, geral=geral, hA=hA,
                x0=a if x0 is None else x0, x1=b if x1 is None else x1)


CENARIOS = {
    "loja": _cena(F_LOJA, [(1.0, loja_fundo), (1.0, loja_atores), (1.45, loja_frente)],
                  LOJA_A, LOJA_K, (PORTA_C[0] + 150, PORTA_C[1]), ALVOS_LOJA, hA=740),
    "corredor": _cena(F_COR, [(1.0, corredor_fundo), (1.0, corredor_atores), (1.6, corredor_frente)],
                      COR_A, COR_K, (COR_FIM[0], COR_FIM[1] - 60), ALVOS_COR, hA=720),
    "corredor_vazio": _cena(F_VAZ, [(1.0, vazio_fundo), (1.0, vazio_atores), (1.5, vazio_frente)],
                            VAZ_A, VAZ_K, (VAZ_K[0], VAZ_K[1]), ALVOS_VAZ, hA=720, x1=1880),
    "deposito": _cena(F_DEP, [(1.0, deposito_fundo), (1.0, deposito_atores), (1.5, deposito_frente)],
                      DEP_A, DEP_K, (_V[0], _V[1]), ALVOS_DEP, hA=720),
    "rua": _cena(F_RUA, [(1.0, rua_fundo), (1.0, rua_atores), (1.5, rua_frente)],
                 RUA_A, None, (960, 600), ALVOS_RUA, hA=RUA_HA),
    "telhado": dict(camadas=[(0.35, telhado_fundo), (0.65, telhado_meio), (1.0, telhado_atores),
                             (1.4, telhado_frente)],
                    A=TEL_A, K=TEL_K, Z=(500, 640), alvos=ALVOS_TEL, geral=(960, 540, 1.0), x0=-300, x1=2220),
}
# nomes do roteiro.txt -> cenário
APELIDO = {"caixa": "loja", "porta": "loja", "loja": "loja", "corredor": "corredor", "deposito": "deposito",
           "rua": "rua", "telhado": "telhado"}
# o dia 1 começa na rua e entra na loja na fala "Para ver ela"; o dia 21 (treino) é no corredor saqueado
TROCAS = {"dia1": {7: "loja"}, "dia21": {0: "corredor_vazio"}}
# quem está em cena (além do Aranhudo)
SEM_KELLY = {"abertura", "rua"}

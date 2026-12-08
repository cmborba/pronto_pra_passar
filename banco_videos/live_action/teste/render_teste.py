#!/usr/bin/env python3
"""Teste live action do Aranhudo em COLAGEM (recortes de revista com borda de papel), 1920x1080, 24 fps.

- rosto: olhos (abertos / esq / dir / fechados) e boca (fechada / entre / aberta / o / sorriso) trocados por região
  (rosto.py); piscadas de 4 quadros (meio, fechado, fechado, meio); boca pelas letras da fala (tempo de cada
  caractere do ElevenLabs), com meia-mistura de 1 quadro em cada troca;
- corpo e cabeça são recortes separados, a cabeça presa no pescoço como um fantoche de papel (balança em curva);
- fundo de papel kraft, raios de papel girando devagar, letras de bilhete recortado, adesivos que entram com mola;
- câmera: aproximação lenta + empurrão na fala sussurrada; som: voz + música baixa + efeitos nas trocas.

    python3 render_teste.py            # vídeo
    python3 render_teste.py --previa 1,4.8,7.5,9.2,13   # PNGs
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo
import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import rosto as R  # noqa: E402
from alinhar_rosto import matte  # noqa: E402

W, H, FPS = 1920, 1080, 24
DUR = 15.2
N = int(DUR * FPS)
TAU = 2 * math.pi
rng = np.random.default_rng(7)


# ------------------------------------------------------------------ curvas
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ss(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def back_out(x, c=1.9):
    x = clamp(x)
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def mola(t, f=2.2, am=5.0):
    return 0.0 if t < 0 else math.exp(-am * t) * math.sin(TAU * f * t)


# ------------------------------------------------------------------ fala: palavras e letras
VJ = json.loads((AQUI / "audio" / "voz.json").read_text(encoding="utf-8"))["alinhamento"]
LETRAS = []           # (t0, t1, letra) fora das [tags]
_dentro = False
for c, a, b in zip(VJ["characters"], VJ["character_start_times_seconds"], VJ["character_end_times_seconds"]):
    if c == "[":
        _dentro = True
    elif c == "]":
        _dentro = False
    elif not _dentro:
        LETRAS.append((a, b, c))
PALAVRAS = []
_cur, _a, _b = "", 0, 0
for a, b, c in LETRAS:
    if c.isalpha() or c == "-":
        if not _cur:
            _a = a
        _cur, _b = _cur + c, b
    elif _cur:
        PALAVRAS.append((_a, _b, _cur))
        _cur = ""
if _cur:
    PALAVRAS.append((_a, _b, _cur))
T = {p[2].lower(): p[0] for p in PALAVRAS}          # primeira ocorrência de cada palavra
FIM_FALA = PALAVRAS[-1][1]

VOGAL = {**{c: "aberta" for c in "aáàãâ"}, **{c: "o" for c in "oóôõuú"}, **{c: "entre" for c in "eéêií"}}
FECHA = set("mbp")


def boca_letra(s):
    """Formato da boca no tempo s pela letra que está sendo dita (+ ajustes de cena)."""
    if T["meia"] + 0.45 < s:                              # sorriso final (com "ting")
        return "sorriso"
    if T["verdade"] - 0.05 < s < T["verdade"] + 0.62:      # "DE VERDADE!" gritado
        return "aberta"
    for a, b, c in LETRAS:
        if a - 0.02 <= s < b + 0.03 and c.strip():
            k = c.lower()
            if k in FECHA:
                return "fechada"
            v = VOGAL.get(k)
            if v is None:                                  # consoante: mantém a vogal vizinha, meio aberta
                return "entre"
            if v == "aberta" and s > T["não"] - 0.05:       # sussurro: boca menor
                return "entre"
            return v
    return "fechada"


def boca_em(f):
    """Boca do quadro + mistura de meio quadro quando o formato muda (troca sem estalo)."""
    s, ant = f / FPS, (f - 1) / FPS
    b, b0 = boca_letra(s), boca_letra(ant)
    return (b0, b, 0.5) if b != b0 else (b, None, 0.0)


# ------------------------------------------------------------------ olhos
LID = (0.5, 1.0, 1.0, 0.5)
PISCA = [0.9, 3.35, 5.45, 10.9, 12.45, 14.6]          # piscadas normais (os dois olhos, 4 quadros)
FECHA_ORGULHO = (T["costurei"] - 0.08, T["sozinho"] + 0.55)   # olhos fechados, todo orgulhoso
PISCADELA = (T["valdirene"] + 0.05, T["valdirene"] + 0.75)    # piscadela de charme (olho esquerdo)
PISCADELA_FIM = (T["meia"] + 0.75, T["meia"] + 1.35)


def janela(s, a, b, entra=2, sai=2):
    """0..1 com meio-fechamento nos quadros de entrada/saída (pálpebra de pano descendo e subindo)."""
    f, fa, fb = s * FPS, a * FPS, b * FPS
    if f < fa or f >= fb + sai:
        return 0.0
    if f < fa + entra:
        return 0.5
    if f >= fb:
        return 0.5
    return 1.0


def olhos_em(f):
    s = f / FPS
    for a, b in (PISCADELA, PISCADELA_FIM):
        k = janela(s, a, b)
        if k:
            return "esq", k
    k = janela(s, *FECHA_ORGULHO)
    if k:
        return "fechados", k
    for t0 in PISCA:
        n = math.floor((s - t0) * FPS + 1e-6)
        if 0 <= n < 4:
            return "fechados", LID[n]
    return "abertos", 0.0


# ------------------------------------------------------------------ recortes (corpo e cabeça) com borda de papel
POSE = cv2.imread(str(AQUI.parent / "originais" / "poses" / "frente_falando.png"))
PA = matte(POSE)
_red = (POSE[..., 2] > 120) & (POSE[..., 1] < 90) & (POSE[..., 0] < 90) & (PA > 128)
_red[:, :300] = False
_red[:, 720:] = False
_ys, _xs = np.nonzero(_red[:420])
PH_X0, PH_X1, PH_Y0 = _xs.min(), _xs.max(), _ys.min()          # cabeça da pose
CORTE_PESCOCO = 392                                            # some a cabeça original acima disto
PA2 = PA.copy()
PA2[:CORTE_PESCOCO] = 0
PA2[CORTE_PESCOCO:CORTE_PESCOCO + 30] = (PA2[CORTE_PESCOCO:CORTE_PESCOCO + 30].astype(np.float32) *
                                         np.linspace(0, 1, 30)[:, None]).astype(np.uint8)

ESC = 1.12                                                      # escala da pose na tela
CX_PERS, TOPO_PERS = 1330, 96                                   # centro x da cabeça e topo dela na tela
BORDA = 9


def com_borda(rgba):
    """Recorte de papel: borda branca em volta + alfa da borda (para a sombra)."""
    a = rgba[..., 3]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * BORDA + 1,) * 2)
    ab = cv2.GaussianBlur(cv2.dilate((a > 0.5).astype(np.float32), k), (0, 0), 1.2)
    papel = np.array([0.97, 0.96, 0.93], np.float32)
    rgb = rgba[..., :3] * a[..., None] + papel * (1 - a[..., None])
    return np.dstack([rgb, ab])


def pad(img, p):
    return cv2.copyMakeBorder(img, p, p, p, p, cv2.BORDER_CONSTANT, value=0)


_body = np.dstack([POSE[..., ::-1].astype(np.float32) / 255, PA2.astype(np.float32) / 255])   # BGR -> RGB
_body = cv2.resize(_body, None, fx=ESC, fy=ESC, interpolation=cv2.INTER_AREA)
CORPO = com_borda(pad(_body, 30))
# posição do canto do recorte do corpo na tela
CORPO_X = CX_PERS - ((PH_X0 + PH_X1) / 2 * ESC + 30)
CORPO_Y = TOPO_PERS - (PH_Y0 * ESC + 30)
PESCOCO = (CX_PERS, TOPO_PERS + (CORTE_PESCOCO + 10 - PH_Y0) * ESC)   # pino do fantoche

_ra = R.BASE[..., 3]
_rys, _rxs = np.nonzero(_ra > 0.5)
RH_W, RH_Y0, RH_CX = _rxs.max() - _rxs.min(), _rys.min(), (_rxs.max() + _rxs.min()) / 2
ESC_CAB = (PH_X1 - PH_X0) * ESC * 1.07 / RH_W
_CAB = {}


def cabeca(olhos, k_olho, boca, boca2, k_boca):
    chave = (olhos, k_olho, boca, boca2, k_boca)
    if chave not in _CAB:
        img = R.compor("abertos", boca, boca2, k_boca)
        if k_olho > 0:
            img = img * (1 - k_olho) + R.compor(olhos, boca, boca2, k_boca) * k_olho
        img = cv2.resize(img[..., [2, 1, 0, 3]], None, fx=ESC_CAB, fy=ESC_CAB, interpolation=cv2.INTER_AREA)
        _CAB[chave] = com_borda(pad(img, 30))
    return _CAB[chave]


def _nariz():
    """Nariz na tela: o ponto mais vermelho e redondo entre os olhos e a boca da cabeca_base."""
    b = R.BASE
    y0, y1 = int(R.Y_NARIZ - 200), int(R.Y_NARIZ + 60)
    reg = b[y0:y1, :, :3]
    m = (reg[..., 2] > 0.55) & (reg[..., 1] < 0.25)
    sc = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 25)
    yy, xx = np.unravel_index(np.argmax(sc[:, int(W_R * 0.3):int(W_R * 0.7)]), sc[:, int(W_R * 0.3):int(W_R * 0.7)].shape)
    return xx + int(W_R * 0.3), yy + y0


W_R = R.BASE.shape[1]


# a cabeça desenhada: canto do recorte para que o topo/centro batam com a cabeça da pose
CAB_DX = CX_PERS - (RH_CX * ESC_CAB + 30)
CAB_DY = TOPO_PERS - 6 - (RH_Y0 * ESC_CAB + 30)
_nx, _ny = _nariz()
NARIZ = (CAB_DX + 30 + _nx * ESC_CAB, CAB_DY + 30 + _ny * ESC_CAB)


# ------------------------------------------------------------------ composição numpy
def cola(dst, spr, M, sombra=(14, 18, 0.38)):
    """Cola o recorte RGBA `spr` em `dst` (RGB float) com a matriz afim M (2x3), mais a sombra de papel."""
    h, w = dst.shape[:2]
    out = cv2.warpAffine(spr, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = out[..., 3:4]
    if sombra:
        dx, dy, op = sombra
        sm = cv2.GaussianBlur(a[..., 0], (0, 0), 9)
        sm = np.roll(np.roll(sm, dy, 0), dx, 1)[..., None] * op
        dst *= 1 - sm * np.array([0.85, 0.9, 1.0], np.float32)          # sombra levemente azulada
    dst[:] = dst * (1 - a) + out[..., :3] * a
    return dst


def afim(px, py, ang, esc, tx, ty):
    """Gira/escala em volta de (px, py) e põe esse ponto em (tx, ty)."""
    c, s = math.cos(ang) * esc, math.sin(ang) * esc
    return np.float32([[c, -s, tx - c * px + s * py], [s, c, ty - s * px - c * py]])


# ------------------------------------------------------------------ cairo: fundo e adesivos de papel
def surf_np(sf):
    a = np.ndarray((H, W, 4), np.uint8, sf.get_data()).astype(np.float32) / 255
    return a[..., [2, 1, 0]], a[..., 3:4]


def kraft():
    g = rng.normal(0, 1, (H // 3, W // 3)).astype(np.float32)
    g = cv2.resize(cv2.GaussianBlur(g, (0, 0), 1.2), (W, H))
    fib = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.6)
    base = np.array([0.74, 0.60, 0.44], np.float32)
    img = base * (1 + 0.05 * g[..., None] + 0.06 * fib[..., None])
    yy, xx = np.mgrid[0:H, 0:W]
    vin = 1 - 0.35 * (((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
    return np.clip(img * vin[..., None], 0, 1)


KRAFT = kraft()
GRAO = [rng.normal(0, 1, (H, W)).astype(np.float32) for _ in range(3)]


def rasgado(ctx, pts, amp=7, seed=0):
    """Contorno de papel rasgado entre os pontos (borda irregular)."""
    r = np.random.default_rng(seed)
    ctx.new_path()
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 14))
        for j in range(n):
            t = j / n
            nx, ny = -(y1 - y0), x1 - x0
            L = math.hypot(nx, ny) or 1
            d = r.uniform(-amp, amp)
            ctx.line_to(x0 + (x1 - x0) * t + nx / L * d, y0 + (y1 - y0) * t + ny / L * d)
    ctx.close_path()


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def meio_tom(ctx, x, y, w, h, cor, passo=16, r0=6.5):
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    ctx.set_source_rgba(*cor, 0.55)
    for j, yy in enumerate(range(int(y), int(y + h), passo)):
        for xx in range(int(x) + (j % 2) * passo // 2, int(x + w), passo):
            rr = r0 * (0.35 + 0.65 * (yy - y) / h)
            ctx.arc(xx, yy, rr, 0, TAU)
            ctx.fill()
    ctx.restore()


FONTES = [("Bangers", 0), ("DejaVu Serif", 1), ("Liberation Serif", 1), ("Courier 10 Pitch", 1),
          ("Inter Black", 0), ("Bitstream Charter", 1), ("Liberation Sans", 1)]
PAPEIS = ["#F4EBD0", "#F7C948", "#1E6FD9", "#E23B3B", "#FFFFFF", "#111111", "#3FA34D", "#F28AB2"]


def letra_recortada(ctx, ch, x, y, tam, i, esc=1.0):
    """Uma letra de bilhete recortado: papel colorido rasgado + letra em fonte diferente."""
    r = np.random.default_rng(100 + i)
    fam, bold = FONTES[r.integers(len(FONTES))]
    fundo = PAPEIS[r.integers(len(PAPEIS))]
    cor_l = "#111111" if fundo in ("#F4EBD0", "#F7C948", "#FFFFFF", "#F28AB2") else "#FFFFFF"
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.radians(r.uniform(-9, 9)))
    ctx.scale(esc, esc)
    ctx.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    t = tam * r.uniform(0.85, 1.12)
    ctx.set_font_size(t)
    e = ctx.text_extents(ch)
    w, h = e.x_advance + t * 0.22, t * 1.05
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    ctx.save()
    ctx.translate(5, 7)
    rasgado(ctx, pts, 3, 100 + i)
    ctx.set_source_rgba(0, 0, 0.05, 0.35)
    ctx.fill()
    ctx.restore()
    rasgado(ctx, pts, 3, 100 + i)
    ctx.set_source_rgb(*hexrgb(fundo))
    ctx.fill()
    ctx.set_source_rgb(*hexrgb(cor_l))
    ctx.move_to(-e.x_advance / 2, e.height / 2 - (e.height + e.y_bearing) * 0.5)
    ctx.show_text(ch)
    ctx.restore()
    return w


def bilhete(ctx, texto, x, y, tam, t_ini, s, passo=0.07, semente=0):
    """Palavra em letras recortadas, cada letra entrando com mola (escala back_out)."""
    larg = 0
    ws = []
    for i, ch in enumerate(texto):
        ws.append(0 if ch == " " else tam * 0.78)
    xx = x
    for i, ch in enumerate(texto):
        if ch == " ":
            xx += tam * 0.4
            continue
        k = back_out((s - (t_ini + i * passo)) / 0.35)
        if k > 0.001:
            letra_recortada(ctx, ch, xx + ws[i] / 2, y, tam, semente + i, k)
        xx += ws[i] + tam * 0.06
    return xx - x


def raios(ctx, cx, cy, s):
    """Raios de papel amarelo/laranja recortados, girando devagar atrás do personagem."""
    n = 18
    giro = math.radians(4) * s
    for i in range(0, n, 2):
        a0 = giro + TAU * i / n
        a1 = a0 + TAU / n
        R0 = 1500
        pts = [(cx, cy), (cx + R0 * math.cos(a0), cy + R0 * math.sin(a0)), (cx + R0 * math.cos(a1), cy + R0 * math.sin(a1))]
        rasgado(ctx, pts, 5, 300 + i)
        ctx.set_source_rgba(*hexrgb("#F7C948" if i % 4 else "#F29E38"), 0.92)
        ctx.fill()


def adesivo_coracao(ctx, x, y, esc, s):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.radians(-12 + 5 * math.sin(TAU * s / 2.2)))
    ctx.scale(esc, esc)
    def cor(c, d=0):
        ctx.new_path()
        ctx.move_to(0, 70 + d)
        ctx.curve_to(-120 - d, -10, -70 - d, -110 - d, 0, -45)
        ctx.curve_to(70 + d, -110 - d, 120 + d, -10, 0, 70 + d)
        ctx.close_path()
        ctx.set_source_rgb(*c)
        ctx.fill()
    ctx.save()
    ctx.translate(8, 10)
    cor((0.25, 0.1, 0.12), 10)
    ctx.restore()
    cor((1, 1, 1), 10)
    cor(hexrgb("#E23B3B"))
    ctx.restore()


def seta_recortada(ctx, x0, y0, x1, y1, k):
    """Seta de papel azul apontando (cresce com k)."""
    if k <= 0:
        return
    ang = math.atan2(y1 - y0, x1 - x0)
    L = math.hypot(x1 - x0, y1 - y0) * k
    ctx.save()
    ctx.translate(x0, y0)
    ctx.rotate(ang)
    pts = [(0, -16), (L - 46, -16), (L - 46, -38), (L, 0), (L - 46, 38), (L - 46, 16), (0, 16)]
    for dx, dy, c, g in ((6, 8, (0.1, 0.05, 0.1), 0), (0, 0, (1, 1, 1), 7), (0, 0, hexrgb("#1E6FD9"), 0)):
        ctx.save()
        ctx.translate(dx, dy)
        ctx.new_path()
        for (px, py) in pts:
            sx = 1 if px == 0 else 1
            ctx.line_to(px - g * (px == 0), py + g * (1 if py > 0 else -1 if py < 0 else 0))
        ctx.close_path()
        ctx.set_source_rgba(*c, 0.35 if dx else 1)
        ctx.fill()
        ctx.restore()
    ctx.restore()


def fundo_e_papeis(s):
    """Camada de trás (kraft + raios + faixa meio-tom) e camada da frente (letras, adesivos)."""
    tras = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(tras)
    raios(c, CX_PERS + 20, 330, s)
    # faixa azul rasgada com meio-tom, embaixo à esquerda
    c.save()
    c.translate(0, 0)
    rasgado(c, [(-40, 760), (880, 700), (920, 900), (-40, 980)], 9, 11)
    c.set_source_rgb(*hexrgb("#2B5FB8"))
    c.fill_preserve()
    c.clip()
    meio_tom(c, -40, 690, 980, 300, (0.08, 0.2, 0.5), 18, 7)
    c.restore()
    frente = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    f = cairo.Context(frente)
    bilhete(f, "HOMEM-", 120, 230, 92, 0.15, s, semente=0)
    bilhete(f, "ARANHUDO", 120, 350, 104, 0.45, s, semente=20)
    # "AGORA DE VERDADE!" sincronizado com a fala
    bilhete(f, "AGORA", 150, 520, 70, T["agora"] - 0.04, s, 0.05, semente=40)
    bilhete(f, "DE VERDADE!", 150, 615, 80, T["de"] - 0.06, s, 0.04, semente=60)
    # coração da Valdirene
    kc = back_out((s - (T["valdirene"] - 0.05)) / 0.45) * (1 - ss(T["meia"] + 0.2, T["meia"] + 0.7, s))
    if kc > 0.001:
        adesivo_coracao(f, CX_PERS + 370, 190, 0.8 * kc, s)
        bilhete(f, "VALDIRENE?", CX_PERS + 215, 320, 30, T["valdirene"] + 0.05, s, 0.03, semente=80)
    # seta "MEIA" apontando pro nariz
    ks = ss(T["nariz"] - 0.1, T["nariz"] + 0.3, s)
    if ks > 0:
        seta_recortada(f, NARIZ[0] - 400, NARIZ[1] + 150, NARIZ[0] - 60, NARIZ[1] + 15, ks)
        bilhete(f, "MEIA", NARIZ[0] - 540, NARIZ[1] + 95, 54, T["nariz"] + 0.1, s, 0.05, semente=90)
    # "PSST..." no sussurro
    kp = back_out((s - (T["não"] - 0.1)) / 0.4) * (1 - ss(T["nariz"] - 0.3, T["nariz"], s))
    if kp > 0.001:
        bilhete(f, "PSST...", CX_PERS - 520, 470, 44, T["não"] - 0.1, s, 0.04, semente=95)
    tras.flush()
    frente.flush()
    return surf_np(tras), surf_np(frente)


# ------------------------------------------------------------------ movimento do fantoche e câmera
def palavra_forte(s):
    """Aceno de cabeça (mola suave) no começo de cada palavra comprida."""
    a = 0.0
    for t0, t1, p in PALAVRAS:
        if len(p) >= 4:
            a += mola(s - t0 + 0.05, 2.0, 6.0) * 0.6
    return a


def pose_fantoche(s):
    orgulho = ss(T["olha"] - 0.2, T["olha"] + 0.3, s) * (1 - ss(T["sozinho"] + 0.3, T["e"] + 0.1, s))
    charme = ss(T["e"] - 0.1, T["e"] + 0.4, s) * (1 - ss(T["visual"] + 0.3, T["não"], s))
    cochicho = ss(T["não"] - 0.25, T["não"] + 0.3, s) * (1 - ss(FIM_FALA + 0.2, FIM_FALA + 0.8, s))
    grito = math.exp(-((s - T["verdade"] - 0.2) / 0.35) ** 2)
    ang = (math.radians(2.2) * math.sin(TAU * s / 3.1) + math.radians(-5) * orgulho + math.radians(8) * charme
           + math.radians(-3) * cochicho + math.radians(2.5) * palavra_forte(s))
    dy = -14 * orgulho + 22 * cochicho - 10 * grito + 6 * math.sin(TAU * s / 1.9)
    esc = 1 + 0.06 * grito + 0.04 * cochicho
    corpo_ang = math.radians(0.8) * math.sin(TAU * s / 3.1 + 0.6) + math.radians(1.5) * charme
    respira = 1 + 0.006 * math.sin(TAU * s / 2.4)
    return ang, dy, esc, corpo_ang, respira


def camera(s):
    z = 1 + 0.05 * ss(0, DUR, s)                                     # aproximação lenta
    z += 0.07 * ss(T["não"] - 0.5, T["não"] + 1.0, s) * (1 - ss(FIM_FALA + 0.3, DUR, s))   # empurrão no cochicho
    z += 0.025 * math.exp(-((s - T["verdade"] - 0.15) / 0.3) ** 2)                       # pulinho no grito
    fx, fy = CX_PERS - 80, 360
    return z, fx, fy


# ------------------------------------------------------------------ quadro
def quadro(f):
    s = f / FPS
    (tr_rgb, tr_a), (fr_rgb, fr_a) = fundo_e_papeis(s)
    z, fx, fy = camera(s)
    # fundo com paralaxe (anda metade da câmera)
    zb = 1 + (z - 1) * 0.5
    Mb = afim(fx, fy, 0, zb, fx, fy)
    img = cv2.warpAffine(KRAFT, Mb, (W, H), borderMode=cv2.BORDER_REFLECT)
    tr = cv2.warpAffine(np.dstack([tr_rgb, tr_a]), Mb, (W, H))
    img = img * (1 - tr[..., 3:]) + tr[..., :3]                          # cairo é pré-multiplicado
    # personagem (camada própria, depois câmera)
    ang, dy, esc, c_ang, resp = pose_fantoche(s)
    pes_x, pes_y = CX_PERS, 1500
    Mc = afim(pes_x - CORPO_X, pes_y - CORPO_Y, c_ang, 1.0, pes_x, pes_y)
    Mc = np.vstack([Mc, [0, 0, 1]]) @ np.array([[1, 0, 0], [0, resp, (1 - resp) * (pes_y - CORPO_Y)], [0, 0, 1]], np.float32)
    cam = np.vstack([afim(fx, fy, 0, z, fx, fy), [0, 0, 1]])
    img = cola(img, CORPO, (cam @ Mc)[:2].astype(np.float32))
    # pino do pescoço acompanha o giro do corpo
    pin = (np.vstack([afim(pes_x, pes_y, c_ang, 1.0, pes_x, pes_y), [0, 0, 1]]) @ [PESCOCO[0], PESCOCO[1], 1])[:2]
    olhos, k_olho = olhos_em(f)
    b, b2, kb = boca_em(f)
    spr = cabeca(olhos, k_olho, b, b2, kb)
    Mh = afim(PESCOCO[0] - CAB_DX, PESCOCO[1] - CAB_DY, ang + c_ang, esc, pin[0], pin[1] + dy)
    img = cola(img, spr, (cam @ np.vstack([Mh, [0, 0, 1]]))[:2].astype(np.float32))
    # papéis da frente (sem paralaxe extra: andam com a câmera)
    Mf = afim(fx, fy, 0, z, fx, fy)
    fr = cv2.warpAffine(np.dstack([fr_rgb, fr_a]), Mf, (W, H))
    img = img * (1 - fr[..., 3:]) + fr[..., :3]
    # acabamento: tom quente nas luzes, sombra levemente azul, grão de papel (troca a cada 2 quadros)
    lum = img.mean(2, keepdims=True)
    img = img + (lum - 0.5) * np.array([0.04, 0.0, -0.05], np.float32)
    img = img + GRAO[(f // 2) % 3][..., None] * 0.018
    return np.clip(img, 0, 1)


# ------------------------------------------------------------------ som
def mixar(saida_wav):
    ef = [("pop", T["verdade"] - 0.02, 0.5), ("flap", FECHA_ORGULHO[0] - 0.02, 0.55), ("plim", PISCADELA[0], 0.55),
          ("plim", PISCADELA_FIM[0], 0.45), ("ting", T["meia"] + 0.45, 0.5)]
    ef += [("tic", t0, 0.18) for t0 in PISCA]
    ins, filt = ["-i", str(AQUI / "audio" / "voz.mp3"), "-i", str(AQUI / "audio" / "musica_fundo.mp3")], []
    rot = ["[0:a]adelay=300|300,volume=1.0[v]", f"[1:a]volume=0.16,afade=t=out:st={DUR - 1.2}:d=1.2[m]"]
    nomes = ["[v]", "[m]"]
    for i, (nome, t, vol) in enumerate(ef):
        ins += ["-i", str(AQUI / "audio" / f"{nome}.mp3")]
        ms = int((t + 0.3) * 1000)
        rot.append(f"[{i + 2}:a]volume={vol},adelay={ms}|{ms}[e{i}]")
        nomes.append(f"[e{i}]")
    rot.append("".join(nomes) + f"amix=inputs={len(nomes)}:normalize=0,loudnorm=I=-14:TP=-1.5,atrim=0:{DUR}[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(rot), "-map", "[out]",
                    "-ar", "48000", str(saida_wav)], check=True)


ATRASO = 0.3    # a fala começa 0,3 s depois do primeiro quadro (as letras do título entram antes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--previa", default=None)
    ap.add_argument("--saida", default=str(AQUI / "teste_live_action.mp4"))
    args = ap.parse_args()
    if args.previa:
        for t in [float(x) for x in args.previa.split(",")]:
            img = quadro(int(round((t - ATRASO) * FPS)))
            cv2.imwrite(str(AQUI / f"previa_{t:05.2f}.jpg"), (img[..., ::-1] * 255).astype(np.uint8),
                        [cv2.IMWRITE_JPEG_QUALITY, 88])
            print("ok", t)
        return
    wav = AQUI / "audio" / "mix.wav"
    mixar(wav)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", args.saida],
                         stdin=subprocess.PIPE)
    n0 = int(ATRASO * FPS)
    for f in range(-n0, N - n0):
        p.stdin.write((quadro(f) * 255).astype(np.uint8).tobytes())
        if f % 48 == 0:
            print("quadro", f + n0, "/", N, flush=True)
    p.stdin.close()
    p.wait()
    print("OK:", args.saida)


if __name__ == "__main__":
    main()

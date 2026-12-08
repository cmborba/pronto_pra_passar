#!/usr/bin/env python3
"""Teste do BONECO DE RECORTE do Aranhudo (live action) num cenário REALISTA, 1920x1080, 24 fps.

Peças (recortar.py, da folha gerada por IA): corpo sem braços, dois braços (cortados em braço + antebraço no
cotovelo) e a cabeça com o rosto do rig (olhos e boca trocados por região, rosto.py). Cada peça gira em volta da
sua junta (ombro, cotovelo, pescoço), como um fantoche de papel; os gestos seguem as palavras da fala, com
chegada em mola (passa um pouco e assenta) e respiração/balanço contínuos, então ele nunca fica parado.
A boca sempre segue as letras da fala.

    python3 boneco_teste.py              # vídeo
    python3 boneco_teste.py --previa 1,5,8,9.5,13.8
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
TESTE = AQUI.parent / "teste"
sys.path.insert(0, str(TESTE))
import rosto as R  # noqa: E402

W, H, FPS = 1920, 1080, 24
DUR = 15.4
ATRASO = 0.4
TAU = 2 * math.pi


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ss(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def back_out(x, c=1.6):
    x = clamp(x)
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


# ------------------------------------------------------------------ fala
VJ = json.loads((TESTE / "audio" / "voz.json").read_text(encoding="utf-8"))["alinhamento"]
LETRAS, dentro = [], False
for c, a, b in zip(VJ["characters"], VJ["character_start_times_seconds"], VJ["character_end_times_seconds"]):
    if c == "[":
        dentro = True
    elif c == "]":
        dentro = False
    elif not dentro and c.strip():
        LETRAS.append((a + ATRASO, b + ATRASO, c.lower()))
PAL, cur, t0 = [], "", 0
_todas, dentro = [], False
for c, a, b in zip(VJ["characters"], VJ["character_start_times_seconds"], VJ["character_end_times_seconds"]):
    if c == "[":
        dentro = True
    elif c == "]":
        dentro = False
    elif not dentro:
        _todas.append((a + ATRASO, b + ATRASO, c.lower()))
for a, b, c in _todas:
    if c.isalpha():
        if not cur:
            t0 = a
        cur += c
    elif cur:
        PAL.append((t0, cur))
        cur = ""
if cur:
    PAL.append((t0, cur))
T = {}
for t, w in PAL:
    T.setdefault(w, t)
FIM = LETRAS[-1][1]
VOGAL = {**{c: "aberta" for c in "aáàãâ"}, **{c: "o" for c in "oóôõuú"}, **{c: "entre" for c in "eéêií"}}


def boca_letra(s):
    if s > T["meia"] + 0.5:
        return "sorriso"
    for a, b, c in LETRAS:
        if a - 0.02 <= s < b + 0.03:
            if c in "mbp":
                return "fechada"
            v = VOGAL.get(c, "entre")
            if v == "aberta" and s > T["não"] - 0.05:
                return "entre"                                   # sussurro: boca menor
            return v
    return "fechada"


def boca(s):
    b, b0 = boca_letra(s), boca_letra(s - 1 / FPS)
    return (b0, b, 0.5) if b != b0 else (b, None, 0.0)


LID = (0.5, 1.0, 1.0, 0.5)
PISCA = [1.2, 3.7, 6.4, 10.2, 12.0, 14.9]


def olhos(s):
    for a, b in ((T["valdirene"] + 0.1, T["valdirene"] + 0.7), (T["meia"] + 0.7, T["meia"] + 1.3)):
        if a <= s < b:
            return "esq", (0.5 if s < a + 2 / FPS or s > b - 2 / FPS else 1.0)
    if T["costurei"] <= s < T["sozinho"] + 0.5:
        return "fechados", 1.0
    for t0 in PISCA:
        n = math.floor((s - t0) * FPS)
        if 0 <= n < 4:
            return "fechados", LID[n]
    return "abertos", 0.0


# ------------------------------------------------------------------ peças
def ler(n):
    img = cv2.imread(str(AQUI / f"{n}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    return img[..., [2, 1, 0, 3]]                                   # RGBA


_VIVOS = []


def superficie(rgba):
    h, w = rgba.shape[:2]
    a = rgba[..., 3:4]
    bgra = np.empty((h, w, 4), np.uint8)
    bgra[..., :3] = np.clip(rgba[..., 2::-1] * a * 255 + 0.5, 0, 255)
    bgra[..., 3] = np.clip(a[..., 0] * 255 + 0.5, 0, 255)
    sf = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, w, h, w * 4)
    _VIVOS.append(bgra)
    return sf


def borda_papel(rgba, r=5):
    a = rgba[..., 3]
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    ab = cv2.GaussianBlur(cv2.dilate((a > 0.5).astype(np.float32), k), (0, 0), 1.0)
    papel = np.array([0.97, 0.96, 0.93], np.float32)
    rgb = rgba[..., :3] * a[..., None] + papel * (1 - a[..., None])
    return np.dstack([rgb, ab])


def pad(x, p):
    return np.pad(x, ((p, p), (p, p), (0, 0)))


CORPO = pad(ler("corpo"), 12)
SF_CORPO = superficie(CORPO)
OMBRO_E, OMBRO_D, PESCOCO = (12 + 62, 12 + 112), (12 + 400, 12 + 112), (12 + 232, 12 + 30)

COTOVELO = 0.47                                                     # fração do comprimento do braço


def ssv(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def partes_braco(nome):
    """Braço -> (braço de cima, antebraço) com sobreposição arredondada no cotovelo."""
    b = ler(nome)
    h, w = b.shape[:2]
    ys, xs = np.nonzero(b[..., 3] > 0.5)
    topo = ys.min()
    yc = int(topo + COTOVELO * (ys.max() - topo))
    cx_top = xs[ys < topo + 40].mean()
    cx_cot = xs[(ys > yc - 10) & (ys < yc + 10)].mean()
    yy = np.arange(h)[:, None]
    cima = b.copy()
    cima[..., 3] *= 1 - ssv(yc + 25, yc + 45, yy)                    # termina um pouco depois do cotovelo
    baixo = b.copy()
    d = np.sqrt((np.arange(w)[None, :] - cx_cot) ** 2 + (yy - yc) ** 2)
    baixo[..., 3] *= np.where(yy >= yc, 1.0, 1 - ssv(30, 42, d))      # tampa redonda em cima (junta)
    cima, baixo = pad(cima, 12), pad(baixo, 12)
    return (superficie(cima), (cx_top + 12, topo + 22 + 12)), (superficie(baixo), (cx_cot + 12, yc + 12))


BRACO_E = partes_braco("braco_a")
BRACO_D = partes_braco("braco_b")

RA = R.BASE[..., 3]
_ys, _xs = np.nonzero(RA > 0.5)
ESC_CAB = 340 / (_xs.max() - _xs.min())                            # largura da cabeça ~ largura dos ombros
QUEIXO = ((_xs.max() + _xs.min()) / 2, _ys.max())
_CAB = {}


def cabeca_sf(s):
    o, ko = olhos(s)
    b, b2, kb = boca(s)
    chave = (o, ko, b, b2, kb)
    if chave not in _CAB:
        img = R.compor("abertos", b, b2, kb)
        if ko > 0:
            img = img * (1 - ko) + R.compor(o, b, b2, kb) * ko
        img = cv2.resize(img[..., [2, 1, 0, 3]], None, fx=ESC_CAB, fy=ESC_CAB, interpolation=cv2.INTER_AREA)
        _CAB[chave] = superficie(pad(img, 12))
    return _CAB[chave]


# ------------------------------------------------------------------ gestos (ângulos em graus)
# chave: (tempo, {ombro_e, cotovelo_e, ombro_d, cotovelo_d, inclina, pula})
# ombro: + abre para fora do corpo (os dois lados); cotovelo: + dobra para fora/cima, - dobra para dentro
NEUTRO = dict(oe=8, ce=6, od=8, cd=6, incl=0, pula=0, cab=0)


def P(**kw):
    d = dict(NEUTRO)
    d.update(kw)
    return d


GESTOS = [
    (0.0, P()),
    (T["ô"] - 0.15, P(oe=55, ce=35, od=55, cd=35, pula=1, cab=-4)),              # "Ô, meu povo!" braços abertos
    (T["sou"] - 0.1, P(oe=12, ce=10, od=30, cd=-115, cab=3)),                     # mão no peito
    (T["agora"] - 0.1, P(oe=20, ce=40, od=20, cd=40, incl=3)),
    (T["verdade"] - 0.15, P(oe=150, ce=15, od=150, cd=15, pula=1, cab=-6)),        # DE VERDADE! braços pra cima
    (T["olha"] - 0.1, P(oe=40, ce=70, od=12, cd=10, incl=-2)),                    # mostra a fantasia
    (T["costurei"] - 0.1, P(oe=38, ce=-112, od=38, cd=-112, incl=0, cab=-5)),       # mãos na cintura, orgulhoso
    (T["valdirene"] - 0.2, P(oe=10, ce=8, od=125, cd=40, incl=4, cab=6)),         # tchauzinho pra Valdirene
    (T["gostou"] - 0.1, P(oe=38, ce=-112, od=40, cd=-108, incl=5, cab=8)),          # charme de novo
    (T["não"] - 0.15, P(oe=-8, ce=-150, od=10, cd=8, incl=-4, cab=-3)),           # mão perto da boca (segredo)
    (T["nariz"] - 0.1, P(oe=-14, ce=-160, od=12, cd=10, incl=-2, cab=-6)),        # aponta pro nariz
    (T["meia"] + 0.6, P(oe=25, ce=20, od=45, cd=75, incl=2, cab=4)),              # joinha final
]
TRANS = 0.32


def gesto(s):
    """Mistura em curva entre as chaves, chegando com mola (back_out) e com o balanço por cima."""
    i = max(k for k, (t, _) in enumerate(GESTOS) if t <= s or k == 0)
    t, alvo = GESTOS[i]
    ant = GESTOS[i - 1][1] if i else alvo
    u = back_out((s - t) / TRANS) if i else 1.0
    g = {k: ant[k] + (alvo[k] - ant[k]) * u for k in alvo}
    # balanço contínuo (nunca parado) + batidas nas palavras fortes
    bat = 0.0
    for tp, w in PAL:
        if len(w) >= 4:
            d = s - tp
            if 0 <= d < 0.45:
                bat += math.sin(math.pi * d / 0.45) * 0.5
    g["oe"] += 3 * math.sin(TAU * s / 2.9) + 4 * bat
    g["od"] += 3 * math.sin(TAU * s / 3.3 + 1) + 5 * bat
    g["ce"] += 5 * math.sin(TAU * s / 2.3 + 2) + 10 * bat
    g["cd"] += 5 * math.sin(TAU * s / 2.6) + 12 * bat
    g["cab"] += 2.5 * math.sin(TAU * s / 3.1) + 3 * bat
    g["incl"] += 1.2 * math.sin(TAU * s / 4.2)
    g["pulo_t"] = t if alvo["pula"] else None
    return g


# ------------------------------------------------------------------ cena
FUNDO = cv2.imread(str(AQUI / "fundo_loja_ia.jpg"))
FUNDO = cv2.GaussianBlur(FUNDO, (0, 0), 1.6)                         # profundidade de campo: fundo levemente desfocado
SF_FUNDO = superficie(np.dstack([FUNDO[..., ::-1].astype(np.float32) / 255, np.ones(FUNDO.shape[:2], np.float32)]))
ESC_PERS = 0.60                                                     # escala do boneco (corpo 1119 px -> ~670)
PE = (470, 1015)                                                    # pés na tela (no chão, perto da porta)
BRACO_ESC = 0.84                                                    # braços da folha são compridos demais


def camera(s):
    """Câmera: aproxima em curva, faz um arco lateral (parallax) e respira; empurra no 'DE VERDADE'."""
    z = 1.0 + 0.10 * ss(0, DUR, s) + 0.05 * ss(T["verdade"] - 0.3, T["verdade"] + 0.6, s) * (1 - ss(T["olha"], T["olha"] + 1.2, s))
    z += 0.08 * ss(T["não"] - 0.5, T["não"] + 0.8, s)                # chega perto no segredo
    arco = 120 * math.sin(math.pi * ss(0, DUR, s) - math.pi / 2)
    return z, arco


def desenha_braco(ctx, partes, ombro, a_ombro, a_cot, lado):
    (sf_c, junta_c), (sf_b, junta_b) = partes
    ctx.save()
    ctx.translate(*ombro)
    ctx.rotate(math.radians(a_ombro) * lado)
    ctx.scale(BRACO_ESC, BRACO_ESC)
    ctx.translate(-junta_c[0], -junta_c[1])
    ctx.set_source_surface(sf_c, 0, 0)
    ctx.paint()
    ctx.translate(junta_b[0], junta_b[1])
    ctx.rotate(math.radians(a_cot) * lado)
    ctx.translate(-junta_b[0], -junta_b[1])
    ctx.set_source_surface(sf_b, 0, 0)
    ctx.paint()
    ctx.restore()


BORDA_OFF = [(6 * math.cos(a), 6 * math.sin(a)) for a in np.linspace(0, TAU, 16, endpoint=False)]


def recorte_de_papel(ctx, pat):
    """Sombra azulada + borda de papel em volta do boneco inteiro (não nas juntas) + o boneco."""
    ctx.save()
    ctx.identity_matrix()
    for (dx, dy), cor in [((16, 12), (0.04, 0.05, 0.12, 0.33))] + [(o, (0.97, 0.96, 0.93, 1.0)) for o in BORDA_OFF]:
        pat.set_matrix(cairo.Matrix(x0=-dx, y0=-dy))
        ctx.set_source_rgba(*cor)
        ctx.mask(pat)
    pat.set_matrix(cairo.Matrix())
    ctx.set_source(pat)
    ctx.paint()
    ctx.restore()


def quadro(surf, fr):
    s = fr / FPS
    ctx = cairo.Context(surf)
    z, arco = camera(s)
    # fundo (parallax 0,55)
    ctx.save()
    zf = z ** 0.55
    ctx.translate(W / 2 - arco * 0.45, H / 2)
    ctx.scale(zf * W / FUNDO.shape[1] * 1.08, zf * W / FUNDO.shape[1] * 1.08)
    ctx.translate(-FUNDO.shape[1] / 2, -FUNDO.shape[0] / 2)
    ctx.set_source_surface(SF_FUNDO, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    ctx.restore()
    # boneco
    g = gesto(s)
    pulo = 0.0
    if g["pulo_t"] is not None:
        d = s - g["pulo_t"]
        pulo = 34 * math.sin(math.pi * clamp(d / 0.42)) if d < 0.42 else 0.0
    resp = 1 + 0.008 * math.sin(TAU * s / 3.4)
    ctx.save()
    ctx.translate(W / 2 - arco, H / 2)
    ctx.scale(z, z)
    ctx.translate(-W / 2, -H / 2)
    # sombra no chão
    ctx.save()
    ctx.translate(PE[0], PE[1] + 4)
    ctx.scale(1, 0.16)
    gr = cairo.RadialGradient(0, 0, 10, 0, 0, 230 * (1 - pulo / 120))
    gr.add_color_stop_rgba(0, 0, 0, 0, 0.45)
    gr.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.arc(0, 0, 240, 0, TAU)
    ctx.set_source(gr)
    ctx.fill()
    ctx.restore()
    ctx.push_group()                                                # o boneco montado vira um recorte só
    ctx.translate(PE[0], PE[1] - pulo)
    ctx.scale(ESC_PERS * (2 - resp) ** 0.5, ESC_PERS * resp)
    ctx.rotate(math.radians(g["incl"]))
    ox, oy = CORPO.shape[1] / 2, CORPO.shape[0] - 14
    ctx.translate(-ox, -oy)
    ctx.set_source_surface(SF_CORPO, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    # cabeça presa no pescoço (fantoche): balança em curva
    cab = cabeca_sf(s)
    ctx.save()
    ctx.translate(*PESCOCO)
    ctx.rotate(math.radians(g["cab"]))
    ctx.translate(-(QUEIXO[0] * ESC_CAB + 12), -(QUEIXO[1] * ESC_CAB + 12) + 70)
    ctx.set_source_surface(cab, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    ctx.restore()
    # braços por cima do corpo (esquerda da tela abre para a esquerda: lado +1)
    desenha_braco(ctx, BRACO_E, OMBRO_E, g["oe"], g["ce"], +1)
    desenha_braco(ctx, BRACO_D, OMBRO_D, g["od"], g["cd"], -1)
    ctx.identity_matrix()
    boneco = ctx.pop_group()
    recorte_de_papel(ctx, boneco)
    ctx.restore()
    # cor de cena (puxa para o fluorescente) + vinheta
    gr = cairo.RadialGradient(W / 2, H / 2, 500, W / 2, H / 2, 1250)
    gr.add_color_stop_rgba(0, 0, 0, 0, 0)
    gr.add_color_stop_rgba(1, 0, 0, 0, 0.35)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(gr)
    ctx.fill()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--previa", default=None)
    args = ap.parse_args()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if args.previa:
        for t in [float(x) for x in args.previa.split(",")]:
            quadro(surf, int(round(t * FPS)))
            surf.write_to_png(str(AQUI / f"previa_{t:05.2f}.png"))
        return
    n = int(DUR * FPS)
    sem = AQUI / "_sem_audio.mp4"
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                             "-preset", "medium", str(sem)], stdin=subprocess.PIPE)
    for fr in range(n):
        quadro(surf, fr)
        surf.flush()
        proc.stdin.write(bytes(surf.get_data()))
    proc.stdin.close()
    proc.wait()
    au = TESTE / "audio"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(sem), "-i", str(au / "voz.mp3"), "-i", str(au / "musica_fundo.mp3"),
                    "-filter_complex",
                    f"[1:a]adelay={int(ATRASO * 1000)}|{int(ATRASO * 1000)}[v];[2:a]volume=0.14[m];"
                    "[v][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    str(AQUI / "teste_boneco.mp4")], check=True)
    sem.unlink()
    print("ok teste_boneco.mp4")


if __name__ == "__main__":
    main()

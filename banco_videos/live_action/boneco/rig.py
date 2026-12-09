"""Boneco de RECORTE do Aranhudo (live action) para qualquer motor de vídeo.

Peças (recortar.py): corpo sem braços, dois braços (cortados em braço + antebraço no cotovelo) e a cabeça com o
rosto do rig (olhos e boca trocados por região, live_action/teste/rosto.py). Cada peça gira em volta da sua junta
(ombro, cotovelo, pescoço), como um fantoche de papel.

    rig = Rig()
    chaves = planeja_gestos(falas, impactos)      # falas: [{t0, t1, humor, pose, palavras: [(t, palavra)]}]
    g = gesto(s, chaves, batidas)                 # ângulos do quadro
    rig.desenha(ctx, x, y, altura, g, rig.cabeca(olhos, k, boca, boca2, k_boca))

Gestos sempre em curva: chegam com mola (passa um pouco e assenta), com balanço contínuo e batidas nas palavras
fortes por cima, então ele nunca fica parado.
"""
import math
import sys
import zlib
from pathlib import Path

import cairo
import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "teste"))
import rosto as R  # noqa: E402

TAU = 2 * math.pi


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def back_out(x, c=1.6):
    x = clamp(x)
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def ssv(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ superfícies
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


def _ler(n):
    img = cv2.imread(str(AQUI / f"{n}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    return img[..., [2, 1, 0, 3]]


def _pad(x, p):
    return np.pad(x, ((p, p), (p, p), (0, 0)))


# ------------------------------------------------------------------ gestos (graus)
# ombro: + abre para fora do corpo (os dois lados); cotovelo: + dobra para fora/cima, - dobra para dentro
NEUTRO = dict(oe=8, ce=6, od=8, cd=6, incl=0, pula=0, cab=0)


def P(**kw):
    d = dict(NEUTRO)
    d.update(kw)
    return d


GESTOS = {
    "neutro": P(),
    "ouvindo": P(oe=6, ce=-14, od=10, cd=-20, cab=4),
    "abre": P(oe=55, ce=35, od=55, cd=35, cab=-4),
    "peito": P(oe=12, ce=10, od=30, cd=-115, cab=3),
    "explica": P(oe=20, ce=40, od=20, cd=40, incl=3),
    "explica_d": P(oe=12, ce=8, od=35, cd=70, incl=-2, cab=-3),
    "explica_e": P(oe=35, ce=70, od=12, cd=8, incl=2, cab=3),
    "cima": P(oe=150, ce=15, od=150, cd=15, cab=-6),
    "mostra": P(oe=40, ce=70, od=12, cd=10, incl=-2),
    "cintura": P(oe=38, ce=-112, od=38, cd=-112, cab=-5),
    "tchau": P(oe=10, ce=8, od=125, cd=40, incl=4, cab=6),
    "segredo": P(oe=-8, ce=-150, od=10, cd=8, incl=-4, cab=-3),
    "aponta_e": P(oe=92, ce=2, od=10, cd=8, incl=-3, cab=-5),
    "aponta_d": P(oe=8, ce=6, od=92, cd=2, incl=3, cab=5),
    "joinha": P(oe=25, ce=20, od=45, cd=75, incl=2, cab=4),
    "panico": P(oe=138, ce=-38, od=138, cd=-38, cab=-8),
    "cobre": P(oe=-6, ce=-152, od=-6, cd=-152, cab=7),
    "pensa": P(oe=-8, ce=-150, od=22, cd=-100, incl=-3, cab=9),
    "ombros": P(oe=34, ce=-64, od=34, cd=-64, cab=10),
    "triste": P(oe=2, ce=2, od=2, cd=2, incl=-5, cab=12),
    "luta": P(oe=42, ce=-122, od=62, cd=-132, incl=4, cab=-4),
    "forca": P(oe=88, ce=-95, od=88, cd=-95, cab=-6),
}
PULA = {"cima", "panico", "abre", "forca"}

PALETA = {
    "medo": ["panico", "cobre", "abre", "panico", "aponta_e"],
    "charme": ["cintura", "peito", "tchau", "joinha", "cintura"],
    "animado": ["cima", "aponta_d", "abre", "joinha", "forca"],
    "segredo": ["segredo", "pensa", "segredo"],
    "triste": ["triste", "pensa", "ombros"],
    "ri": ["abre", "cintura", "joinha"],
    "serio": ["explica", "aponta_e", "peito", "explica_d"],
    "bravo": ["aponta_d", "cintura", "luta", "aponta_e"],
    "normal": ["explica", "explica_d", "abre", "mostra", "peito", "explica_e", "ombros", "aponta_d"],
}
HUMOR = {
    **{h: "medo" for h in ("panicking", "screaming", "shocked", "nervous", "gasps", "scared", "terrified", "crying_scared")},
    **{h: "charme" for h in ("flirty", "proud", "smug", "romantic", "hopeful")},
    **{h: "animado" for h in ("excited", "shouting", "determined", "heroic", "triumphant", "epic")},
    **{h: "segredo" for h in ("whispers", "whispering")},
    **{h: "triste" for h in ("sad", "crying", "tired", "sighs", "defeated")},
    **{h: "ri" for h in ("laughs", "laughing", "happy")},
    **{h: "serio" for h in ("serious", "dramatic", "confused", "thinking")},
    **{h: "bravo" for h in ("offended", "angry", "annoyed")},
}
POSE_GESTO = {"apontando": "aponta_d", "assustado": "panico", "charme": "cintura", "frente": None,
              "sentado": "triste", "correndo": "abre"}
TRANS = 0.32


def planeja_gestos(falas, impactos=()):
    """Chaves (t, gesto, pula) para todas as falas do boneco, + reações a impactos quando ele está calado."""
    chaves = [(-1.0, "neutro", False)]
    falas = sorted(falas, key=lambda f: f["t0"])
    for j, f in enumerate(falas):
        grupo = HUMOR.get(f.get("humor") or "", "normal")
        pal = PALETA[grupo]
        sem = zlib.crc32(f.get("id", str(f["t0"])).encode()) % len(pal)
        primeiro = POSE_GESTO.get(f.get("pose") or "") or pal[sem]
        chaves.append((f["t0"] - 0.18, primeiro, primeiro in PULA and grupo in ("medo", "animado")))
        ult, n = f["t0"], 1
        for t, w in f.get("palavras", []):
            if len(w) >= 5 and t - ult >= 1.05 and t < f["t1"] - 0.35:
                g = pal[(sem + n) % len(pal)]
                if g == chaves[-1][1]:
                    g = pal[(sem + n + 1) % len(pal)]
                chaves.append((t - 0.12, g, False))
                ult, n = t, n + 1
        if f["t1"] - ult > 1.6 and f["t1"] - f["t0"] > 2.4:            # fala longa: mais uma no fim
            chaves.append((f["t1"] - 0.9, pal[(sem + n) % len(pal)], False))
        prox = falas[j + 1]["t0"] if j + 1 < len(falas) else 1e9
        if prox - f["t1"] > 1.4:                                           # calado: relaxa ouvindo
            chaves.append((f["t1"] + 0.45, "ouvindo", False))
            for t, forca in impactos:                                      # leva susto com o que acontece
                if f["t1"] + 0.5 < t < prox - 0.8 and forca >= 0.6:
                    chaves.append((t - 0.05, "panico", True))
                    chaves.append((t + 1.1, "ouvindo", False))
    chaves.sort(key=lambda c: c[0])
    return chaves


def gesto(s, chaves, t_chaves, batidas, correndo=False):
    """Ângulos no tempo s: mistura em mola entre as chaves + balanço + batidas das palavras."""
    import bisect
    i = max(0, bisect.bisect_right(t_chaves, s) - 1)
    t, nome, pula = chaves[i]
    alvo = GESTOS[nome]
    ant = GESTOS[chaves[i - 1][1]] if i else alvo
    u = back_out((s - t) / TRANS) if i else 1.0
    g = {k: ant[k] + (alvo[k] - ant[k]) * u for k in alvo}
    bat = 0.0
    k = bisect.bisect_right(batidas, s) - 1
    while k >= 0 and s - batidas[k] < 0.45:
        bat += math.sin(math.pi * (s - batidas[k]) / 0.45) * 0.5
        k -= 1
    g["oe"] += 3 * math.sin(TAU * s / 2.9) + 4 * bat
    g["od"] += 3 * math.sin(TAU * s / 3.3 + 1) + 5 * bat
    g["ce"] += 5 * math.sin(TAU * s / 2.3 + 2) + 10 * bat
    g["cd"] += 5 * math.sin(TAU * s / 2.6) + 12 * bat
    g["cab"] += 2.5 * math.sin(TAU * s / 3.1) + 3 * bat
    g["incl"] += 1.2 * math.sin(TAU * s / 4.2)
    if nome == "panico":                                                   # tremedeira de medo
        g["oe"] += 4 * math.sin(TAU * s * 7)
        g["od"] += 4 * math.sin(TAU * s * 7 + 1)
    g["pulo"] = 0.0
    if pula and 0 <= s - t < 0.42:
        g["pulo"] = 34 * math.sin(math.pi * (s - t) / 0.42)
    if correndo:                                                           # braços de corrida em onda
        f = TAU * s * 2.2
        g.update(oe=40 + 38 * math.sin(f), od=40 - 38 * math.sin(f), ce=-95, cd=-95, incl=6)
        g["pulo"] = 22 * abs(math.sin(f))
    return g


# ------------------------------------------------------------------ o boneco
COTOVELO = 0.47
BRACO_ESC = 0.84
BORDA_OFF = [(math.cos(a), math.sin(a)) for a in np.linspace(0, TAU, 16, endpoint=False)]


class Rig:
    def __init__(self):
        self.corpo = _pad(_ler("corpo"), 12)
        self.sf_corpo = superficie(self.corpo)
        self.ombro_e, self.ombro_d, self.pescoco = (12 + 62, 12 + 112), (12 + 400, 12 + 112), (12 + 232, 12 + 30)
        self.braco_e = self._partes_braco("braco_a")
        self.braco_d = self._partes_braco("braco_b")
        ra = R.BASE[..., 3]
        ys, xs = np.nonzero(ra > 0.5)
        self.esc_cab = 340 / (xs.max() - xs.min())
        self.queixo = ((xs.max() + xs.min()) / 2, ys.max())
        topo_cab = self.pescoco[1] + 70 - (ys.max() - ys.min()) * self.esc_cab
        self.pe_y = self.corpo.shape[0] - 14
        self.altura_px = self.pe_y - topo_cab
        self.largura_px = self.corpo.shape[1]
        self._cab = {}

    def _partes_braco(self, nome):
        b = _ler(nome)
        h, w = b.shape[:2]
        ys, xs = np.nonzero(b[..., 3] > 0.5)
        topo = ys.min()
        yc = int(topo + COTOVELO * (ys.max() - topo))
        cx_top = xs[ys < topo + 40].mean()
        cx_cot = xs[(ys > yc - 10) & (ys < yc + 10)].mean()
        yy = np.arange(h)[:, None]
        cima = b.copy()
        cima[..., 3] *= 1 - ssv(yc + 25, yc + 45, yy)
        baixo = b.copy()
        d = np.sqrt((np.arange(w)[None, :] - cx_cot) ** 2 + (yy - yc) ** 2)
        baixo[..., 3] *= np.where(yy >= yc, 1.0, 1 - ssv(30, 42, d))
        cima, baixo = _pad(cima, 12), _pad(baixo, 12)
        return (superficie(cima), (cx_top + 12, topo + 22 + 12)), (superficie(baixo), (cx_cot + 12, yc + 12))

    def cabeca(self, olhos, k_olho, boca, boca2, k_boca):
        chave = (olhos, round(k_olho, 2), boca, boca2, round(k_boca, 2))
        if chave not in self._cab:
            if len(self._cab) > 400:
                self._cab.clear()
            img = R.compor("abertos", boca, boca2, k_boca)
            if k_olho > 0:
                img = img * (1 - k_olho) + R.compor(olhos, boca, boca2, k_boca) * k_olho
            img = cv2.resize(img[..., [2, 1, 0, 3]], None, fx=self.esc_cab, fy=self.esc_cab,
                             interpolation=cv2.INTER_AREA)
            self._cab[chave] = superficie(_pad(img, 12))
        return self._cab[chave]

    def _braco(self, ctx, partes, ombro, a_ombro, a_cot, lado):
        (sf_c, jc), (sf_b, jb) = partes
        ctx.save()
        ctx.translate(*ombro)
        ctx.rotate(math.radians(a_ombro) * lado)
        ctx.scale(BRACO_ESC, BRACO_ESC)
        ctx.translate(-jc[0], -jc[1])
        ctx.set_source_surface(sf_c, 0, 0)
        ctx.paint()
        ctx.translate(jb[0], jb[1])
        ctx.rotate(math.radians(a_cot) * lado)
        ctx.translate(-jb[0], -jb[1])
        ctx.set_source_surface(sf_b, 0, 0)
        ctx.paint()
        ctx.restore()

    def desenha(self, ctx, x, y, altura, g, cab, s=0.0, alfa=1.0, agacha=0.0, borda=6.0, sombra=True):
        """Boneco com os pés em (x, y) e `altura` em unidades do contexto atual."""
        e = altura / self.altura_px
        resp = 1 + 0.008 * math.sin(TAU * s / 3.4)
        pulo = g.get("pulo", 0.0) * altura / 700
        if sombra:
            ctx.save()
            ctx.translate(x, y + 4)
            ctx.scale(1, 0.16)
            gr = cairo.RadialGradient(0, 0, 10, 0, 0, 0.33 * altura * (1 - pulo / (0.4 * altura)))
            gr.add_color_stop_rgba(0, 0, 0, 0, 0.42 * alfa)
            gr.add_color_stop_rgba(1, 0, 0, 0, 0)
            ctx.arc(0, 0, 0.36 * altura, 0, TAU)
            ctx.set_source(gr)
            ctx.fill()
            ctx.restore()
        # só a área do boneco vira grupo (barato): retângulo em volta, com folga para braços levantados
        ctx.save()
        ctx.rectangle(x - 0.95 * altura, y - 1.45 * altura - pulo, 1.9 * altura, 1.55 * altura + pulo)
        ctx.clip()
        dev = ctx.get_matrix()
        esc_tela = math.hypot(dev.xx, dev.yx)
        ctx.push_group()
        ctx.translate(x, y - pulo)
        sy = resp * (1 - 0.18 * agacha)
        ctx.scale(e * (2 - resp) ** 0.5 * (1 + 0.06 * agacha), e * sy)
        ctx.rotate(math.radians(g["incl"]))
        ctx.translate(-self.corpo.shape[1] / 2, -self.pe_y)
        ctx.set_source_surface(self.sf_corpo, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.save()
        ctx.translate(*self.pescoco)
        ctx.rotate(math.radians(g["cab"]))
        ctx.translate(-(self.queixo[0] * self.esc_cab + 12), -(self.queixo[1] * self.esc_cab + 12) + 70)
        ctx.set_source_surface(cab, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.restore()
        self._braco(ctx, self.braco_e, self.ombro_e, g["oe"], g["ce"], +1)
        self._braco(ctx, self.braco_d, self.ombro_d, g["od"], g["cd"], -1)
        ctx.identity_matrix()
        pat = ctx.pop_group()
        # sombra azulada + borda de papel em volta do boneco inteiro (não nas juntas), em pixels de tela
        base = pat.get_matrix()                                            # inclui o deslocamento do grupo recortado
        ctx.save()
        b = max(1.5, borda * min(1.0, esc_tela * 1.4))
        for (dx, dy), cor in [((16 * b / 6, 12 * b / 6), (0.04, 0.05, 0.12, 0.33))] + \
                             [((b * cx, b * cy), (0.97, 0.96, 0.93, 1.0)) for cx, cy in BORDA_OFF]:
            pat.set_matrix(cairo.Matrix(x0=-dx, y0=-dy).multiply(base))
            ctx.set_source_rgba(cor[0], cor[1], cor[2], cor[3] * alfa)
            ctx.mask(pat)
        pat.set_matrix(base)
        ctx.set_source(pat)
        ctx.paint_with_alpha(alfa)
        ctx.restore()
        ctx.restore()                                                      # volta a matriz e o clip de antes

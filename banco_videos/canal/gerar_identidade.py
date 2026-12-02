#!/usr/bin/env python3
"""Gera a foto de perfil (800x800) e o banner (2560x1440) do canal Homem-Aranhudo.

Reaproveita o desenho vetorial do vídeo (videos/meleca_infinita/gerar_meleca.py), então o personagem
fica idêntico ao dos vídeos. Fonte do título: Bangers (SIL Open Font License), em fontes/.
"""
import math
import sys
from pathlib import Path

import cairo
from PIL import Image, ImageDraw, ImageFont

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "videos" / "meleca_infinita"))
import gerar_meleca as gm  # noqa: E402

FONTE = str(AQUI / "fontes" / "Bangers.ttf")
TAU = 2 * math.pi


def preparar_pose(tau):
    p = gm.pose(tau)
    p["alvo_local"] = (0, 260)
    return p


def personagem(ctx, var, tau, so_cabeca=False):
    p = preparar_pose(tau)
    ctx.save()
    if not so_cabeca:
        gm.corpo(ctx, var, tau, p)
        gm.braco_esq(ctx, var, tau, p)
    gm.cabeca(ctx, var, tau, p)
    ctx.restore()


def fundo_duplo(ctx, w, h):
    g = cairo.LinearGradient(0, 0, w, 0)
    g.add_color_stop_rgb(0, *gm.hexrgb("#4A3024"))
    g.add_color_stop_rgb(0.42, *gm.hexrgb("#2E2019"))
    g.add_color_stop_rgb(0.58, *gm.hexrgb("#1D4A3B"))
    g.add_color_stop_rgb(1, *gm.hexrgb("#3F8F72"))
    ctx.rectangle(0, 0, w, h)
    ctx.set_source(g)
    ctx.fill()
    # anéis de "zoom infinito" saindo do centro
    cx, cy = w / 2, h / 2
    for i in range(14):
        r = 60 * (1.32 ** i)
        ctx.arc(cx, cy, r, 0, TAU)
        ctx.set_source_rgba(1, 0.85, 0.5, 0.05 + 0.01 * (i % 2))
        ctx.set_line_width(6 + i * 2)
        ctx.stroke()
    for i in range(40):
        x = (i * 397) % w
        y = (i * 233) % h
        ctx.arc(x, y, 5 + (i % 6) * 4, 0, TAU)
        ctx.set_source_rgba(1, 0.9, 0.6, 0.07)
        ctx.fill()
    v = cairo.RadialGradient(cx, cy, min(w, h) * 0.35, cx, cy, max(w, h) * 0.75)
    v.add_color_stop_rgba(0, 0, 0, 0, 0)
    v.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    ctx.rectangle(0, 0, w, h)
    ctx.set_source(v)
    ctx.fill()


def avatar(saida):
    S = 800
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    ctx = cairo.Context(surf)
    g = cairo.RadialGradient(400, 380, 40, 400, 400, 560)
    g.add_color_stop_rgb(0, *gm.hexrgb("#F2B33D"))
    g.add_color_stop_rgb(0.5, *gm.hexrgb("#C9632A"))
    g.add_color_stop_rgb(1, *gm.hexrgb("#4A3024"))
    ctx.rectangle(0, 0, S, S)
    ctx.set_source(g)
    ctx.fill()
    for i in range(16):                      # raios de "estrela de desenho"
        a = TAU * i / 16
        ctx.move_to(400, 400)
        ctx.arc(400, 400, 700, a, a + TAU / 32)
        ctx.close_path()
        ctx.set_source_rgba(1, 0.95, 0.7, 0.10)
        ctx.fill()
    ctx.save()
    ctx.translate(400, 430)
    ctx.scale(1.0, 1.0)
    ctx.translate(-540, -760)
    personagem(ctx, "A", 52, so_cabeca=True)   # piscando com a língua de fora
    ctx.restore()
    surf.write_to_png(saida)


def texto_comic(img, xy, txt, tam, cor, contorno=14, anchor="mm", sombra=True):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONTE, tam)
    if sombra:
        d.text((xy[0] + 10, xy[1] + 12), txt, font=f, fill=(20, 10, 8, 200), anchor=anchor,
               stroke_width=contorno, stroke_fill=(20, 10, 8, 200))
    d.text(xy, txt, font=f, fill=cor, anchor=anchor, stroke_width=contorno, stroke_fill=(18, 10, 8))


def banner(saida):
    W, H = 2560, 1440
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    fundo_duplo(ctx, W, H)
    # Aranhudo (esquerda da área segura) e a bactéria-Aranhudo (direita)
    for var, cx, cy, s, tau, flip in (("A", 300, 735, 0.62, 0, False), ("B", 2262, 765, 0.56, 100, True)):
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(-s if flip else s, s)
        ctx.translate(-540, -760)
        personagem(ctx, var, tau)
        ctx.restore()
    surf.write_to_png(saida)
    img = Image.open(saida).convert("RGBA")
    texto_comic(img, (W // 2, 640), "HOMEM-ARANHUDO", 210, (240, 52, 58))
    texto_comic(img, (W // 2, 820), "O HERÓI QUE NINGUÉM PEDIU", 92, (254, 214, 67), contorno=9)
    img.convert("RGB").save(saida)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI
    out.mkdir(parents=True, exist_ok=True)
    avatar(str(out / "foto_perfil.png"))
    banner(str(out / "banner.png"))
    print("OK:", out)

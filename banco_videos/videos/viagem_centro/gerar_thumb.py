#!/usr/bin/env python3
"""Thumbnail 1280x720 do vídeo longo: Aranhudo em choque + lupa mostrando a galáxia-aranha lá dentro."""
import math

import cairo

import gerar_viagem as G
from gerar_meleca import TAU, blob_pts, caminho_suave, hexrgb

W, H = 1920, 1080


def main(saida="thumbnail.png"):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    # fundo: raios laranja (mesma linguagem da foto do canal)
    G.preencher(ctx, G.grad_radial(700, 560, 1300, [(0, "#FFC46B"), (0.55, "#E8632B"), (1, "#7A1E10")]))
    for i in range(18):
        a = TAU * i / 18
        ctx.move_to(700, 560)
        ctx.arc(700, 560, 2000, a, a + TAU / 36)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.10)
        ctx.fill()
    # Aranhudo em choque, enorme, olhando para a lupa
    s = 60.0
    p, tau = G.pose_aranhudo(s, humor=False, falando=False)
    p.update({"olho_e": 1.5, "olho_d": 1.45, "sorriso": -0.3, "abre": 0.85, "tilt": math.radians(-6),
              "bob": 0, "sway": 0, "olhar_idle": (30, -4), "olhar_mao": 0.0, "alvo_local": (0, 0)})
    ctx.save()
    ctx.translate(600, 600)
    ctx.scale(1.25, 1.25)
    ctx.translate(-540, -760)
    G.MAO["tau"] = 0.0
    G.GM.corpo(ctx, "A", tau, p)
    G.GM.cabeca(ctx, "A", tau, p)
    G.MAO["tau"] = None
    ctx.restore()
    # lupa com o universo-aranha lá dentro
    cx, cy, R = 1450, 470, 330
    ctx.save()
    ctx.arc(cx, cy, R, 0, TAU)
    ctx.clip()
    ctx.translate(cx, cy)
    ctx.scale(0.95, 0.95)
    ctx.translate(-860, -500)
    nv = next(n for n in G.NIVEIS if n["id"] == "universo")
    G.mundo_universo(ctx, nv["t0"] + 14, nv, 1, 0.0)
    ctx.restore()
    ctx.move_to(cx + R * 0.72, cy + R * 0.72)                 # cabo da lupa
    ctx.line_to(cx + R * 1.25, cy + R * 1.35)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, c in ((95, G.PRETO), (70, hexrgb("#5A3A28"))):
        ctx.set_line_width(w)
        ctx.set_source_rgb(*c)
        ctx.stroke_preserve()
    ctx.new_path()
    for w, c in ((52, G.PRETO), (34, hexrgb("#C9CED6"))):
        ctx.arc(cx, cy, R, 0, TAU)
        ctx.set_line_width(w)
        ctx.set_source_rgb(*c)
        ctx.stroke()
    caminho_suave(ctx, blob_pts(cx - R * 0.45, cy - R * 0.5, R * 0.25, R * 0.12, None, 24))
    ctx.set_source_rgba(1, 1, 1, 0.25)
    ctx.fill()
    # texto curto e grande
    ctx.save()
    ctx.translate(1430, 960)
    ctx.rotate(-0.04)
    G.texto(ctx, "×1 QUINTILHÃO", 0, 0, 150, hexrgb("#FED643"), 22, G.PRETO)
    ctx.restore()
    ctx.save()
    ctx.translate(560, 150)
    ctx.rotate(-0.05)
    G.texto(ctx, "O QUE TEM DENTRO DELE?", 0, 0, 104, (1, 1, 1), 18, G.PRETO)
    ctx.restore()
    surf.write_to_png(saida)
    from PIL import Image
    Image.open(saida).convert("RGB").resize((1280, 720), Image.LANCZOS).save(saida, optimize=True)
    print("OK:", saida)


if __name__ == "__main__":
    main()

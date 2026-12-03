#!/usr/bin/env python3
"""Thumbnail 1280x720 do episódio 2: Aranhudo em choque olhando a própria barriga + lupa mostrando a fábrica de gases."""
import math
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
os.environ["EPISODIO"] = str(AQUI)
sys.path.insert(0, str(AQUI.parent / "motor_longo"))

import cairo  # noqa: E402

import motor as M  # noqa: E402
from motor import GM, PRETO, TAU, blob_pts, caminho_suave, hexrgb  # noqa: E402


def main(saida=str(AQUI / "thumbnail.png")):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, M.W, M.H)
    ctx = cairo.Context(surf)
    M.preencher(ctx, M.grad_radial(650, 560, 1300, [(0, "#D9FF8A"), (0.5, "#6FA82A"), (1, "#1F3A0A")]))
    for i in range(18):
        a = TAU * i / 18
        ctx.move_to(650, 560)
        ctx.arc(650, 560, 2000, a, a + TAU / 36)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.10)
        ctx.fill()
    s = 60.0
    p, tau = M.pose_aranhudo(s, humor=False, falando=False)
    p.update({"olho_e": 1.55, "olho_d": 1.5, "sorriso": -0.35, "abre": 0.9, "tilt": math.radians(8),
              "bob": 0, "sway": 0, "olhar_idle": (12, 34), "olhar_mao": 0.0, "alvo_local": (0, 0)})
    ctx.save()
    ctx.transform(M.xf_personagem(560, 400, 0.62))
    M.MAO["tau"] = 0.0
    GM.corpo(ctx, "A", tau, p)
    E = M.EPM
    x, y, rx, ry = E.UMBIGO
    ctx.save()
    ctx.transform(E.mat_corpo(p))
    caminho_suave(ctx, blob_pts(x, y, rx * 1.6, ry * 1.6, lambda a: 1 + 0.08 * math.sin(3 * a), 24))
    M.contorno(ctx, M.radial(x, y, rx * 1.6, "#3A1810", "#5A2A20", "#7A4030"), 4)
    ctx.restore()
    GM.cabeca(ctx, "A", tau, p)
    M.MAO["tau"] = None
    ctx.restore()
    cx, cy, R = 1430, 480, 330                               # lupa com a fábrica de gases lá dentro
    ctx.save()
    ctx.arc(cx, cy, R, 0, TAU)
    ctx.clip()
    ctx.translate(cx, cy)
    ctx.scale(0.62, 0.62)
    ctx.translate(-760, -560)
    nv = next(n for n in M.NIVEIS if n["id"] == "fabrica")
    M.MUNDOS["fabrica"](ctx, M.EV["premium"] + 2.0, nv, 1, 0.0)
    ctx.restore()
    ctx.move_to(cx + R * 0.72, cy + R * 0.72)
    ctx.line_to(cx + R * 1.25, cy + R * 1.35)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for w, c in ((95, PRETO), (70, hexrgb("#5A3A28"))):
        ctx.set_line_width(w)
        ctx.set_source_rgb(*c)
        ctx.stroke_preserve()
    ctx.new_path()
    for w, c in ((52, PRETO), (34, hexrgb("#C9CED6"))):
        ctx.arc(cx, cy, R, 0, TAU)
        ctx.set_line_width(w)
        ctx.set_source_rgb(*c)
        ctx.stroke()
    caminho_suave(ctx, blob_pts(cx - R * 0.45, cy - R * 0.5, R * 0.25, R * 0.12, None, 24))
    ctx.set_source_rgba(1, 1, 1, 0.25)
    ctx.fill()
    ctx.save()
    ctx.translate(1400, 965)
    ctx.rotate(-0.04)
    M.texto(ctx, "FÁBRICA DE GASES?!", 0, 0, 120, hexrgb("#FED643"), 22, PRETO)
    ctx.restore()
    ctx.save()
    ctx.translate(620, 140)
    ctx.rotate(-0.05)
    M.texto(ctx, "O QUE TEM NA BARRIGA?", 0, 0, 100, (1, 1, 1), 18, PRETO)
    ctx.restore()
    surf.write_to_png(saida)
    from PIL import Image
    Image.open(saida).convert("RGB").resize((1280, 720), Image.LANCZOS).save(saida, optimize=True)
    print("OK:", saida)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Thumbnail 1280x720 do episódio 3: Aranhudo apaixonado x Kelly do caixa fazendo bola de chiclete."""
import math
import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
os.environ["EPISODIO"] = str(AQUI)
sys.path.insert(0, str(AQUI.parent / "motor_longo"))

import cairo  # noqa: E402

import motor as M  # noqa: E402
from motor import GM, PRETO, TAU, hexrgb  # noqa: E402


def main(saida=str(AQUI / "thumbnail.png")):
    E = M.EPM
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, M.W, M.H)
    ctx = cairo.Context(surf)
    M.preencher(ctx, M.grad_radial(960, 600, 1300, [(0, "#FFB3D9"), (0.5, "#F2508A"), (1, "#7A1040")]))
    for i in range(18):
        a = TAU * i / 18
        ctx.move_to(960, 600)
        ctx.arc(960, 600, 2200, a, a + TAU / 36)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.10)
        ctx.fill()
    s = 60.0
    # Kelly na direita: braço levantado e bola de chiclete enorme
    E.KELLY_HUMOR["bored"] = (0.55, 0, 0, 0)
    E.kelly(ctx, s, 1450, 640, 1.05, braco=1.0, bola=120, olhar=(-0.9, 0.3), falando=False)
    # Aranhudo na esquerda, apaixonado
    p, tau = M.pose_aranhudo(s, humor=False, falando=False)
    p.update({"olho_e": 1.5, "olho_d": 1.5, "sorriso": 1.0, "abre": 0.55, "tilt": math.radians(-8),
              "bob": 0, "sway": 0, "olhar_idle": (34, -6), "olhar_mao": 0.0, "alvo_local": (0, 0)})
    ctx.save()
    ctx.transform(M.xf_personagem(500, 430, 0.72))
    M.MAO["tau"] = 0.0
    GM.corpo(ctx, "A", tau, p)
    GM.cabeca(ctx, "A", tau, p)
    M.MAO["tau"] = None
    ctx.restore()
    for i, (x, y, r) in enumerate([(260, 260, 46), (720, 200, 38), (640, 120, 26), (300, 120, 30), (840, 330, 30)]):
        E.coracao_path(ctx, x, y, r)
        M.contorno(ctx, hexrgb("#FF2A5A"), 7)
    ctx.save()
    ctx.translate(960, 150)
    ctx.rotate(-0.04)
    M.texto(ctx, "ELE SE APAIXONOU", 0, 0, 120, (1, 1, 1), 20, PRETO)
    ctx.restore()
    ctx.save()
    ctx.translate(560, 980)
    ctx.rotate(-0.03)
    M.texto(ctx, "PELA MOÇA DO CAIXA", 0, 0, 104, hexrgb("#FED643"), 20, PRETO)
    ctx.restore()
    surf.write_to_png(saida)
    from PIL import Image
    Image.open(saida).convert("RGB").resize((1280, 720), Image.LANCZOS).save(saida, optimize=True)
    print("OK:", saida)


if __name__ == "__main__":
    main()

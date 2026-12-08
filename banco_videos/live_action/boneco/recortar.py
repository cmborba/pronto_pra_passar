#!/usr/bin/env python3
"""Corta a folha de peças (pecas_ia.jpg, fundo branco) em PNGs RGBA: corpo, braço da esquerda e da direita da
imagem, e cabeça. Usa o mesmo recorte de fundo branco do rosto (flood fill pela borda), separando as peças."""
import cv2
import numpy as np
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def recortes(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    fundo = ((hsv[..., 1] < 40) & (hsv[..., 2] > 200)).astype(np.uint8)
    n, lab = cv2.connectedComponents(fundo)
    borda = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = 1 - np.isin(lab, list(borda)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    pecas = sorted([i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 20000], key=lambda i: st[i, 0])
    out = []
    for i in pecas:
        m = cv2.morphologyEx((lab == i).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        m = cv2.erode(m, np.ones((3, 3), np.uint8))                 # tira o halo branco da borda
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
        x, y, w, h = st[i, :4]
        p = 6
        x0, y0, x1, y1 = max(0, x - p), max(0, y - p), min(img.shape[1], x + w + p), min(img.shape[0], y + h + p)
        rgba = np.dstack([img[y0:y1, x0:x1], (a[y0:y1, x0:x1] * 255).astype(np.uint8)])
        out.append(rgba)
    return out


if __name__ == "__main__":
    img = cv2.imread(str(AQUI / "pecas_ia.jpg"))
    pecas = recortes(img)
    nomes = ["corpo", "braco_a", "braco_b", "cabeca_ia"]
    assert len(pecas) == 4, f"achei {len(pecas)} peças"
    for nome, p in zip(nomes, pecas):
        cv2.imwrite(str(AQUI / f"{nome}.png"), p)
        print(nome, p.shape)

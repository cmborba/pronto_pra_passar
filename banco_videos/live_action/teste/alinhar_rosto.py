#!/usr/bin/env python3
"""Alinha as variações do rosto (olhos/boca) na cabeca_base e recorta o fundo branco.
Saída: rosto_alinhado/<nome>.png (RGBA, mesmo tamanho e posição da base)."""
import cv2, numpy as np
from pathlib import Path
O = Path(__file__).resolve().parent.parent / "originais" / "rosto"
S = Path(__file__).resolve().parent / "rosto_alinhado"; S.mkdir(exist_ok=True)
NOMES = ["cabeca_base", "olho_esq_fechado", "olho_dir_fechado", "olhos_fechados",
         "boca_entreaberta", "boca_aberta", "boca_o", "boca_sorriso"]

def matte(img):
    """alfa: tudo que não é fundo branco (flood fill a partir da borda), bordas suaves."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    fundo = ((hsv[..., 1] < 40) & (hsv[..., 2] > 200)).astype(np.uint8)
    n, lab = cv2.connectedComponents(fundo)
    borda = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(borda)).astype(np.uint8)
    fg = 1 - bg
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg)
    fg = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    a = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.2)
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)

def main():
    base = cv2.imread(str(O / "cabeca_base.png"))
    gb = cv2.cvtColor(base, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    for nome in NOMES:
        img = cv2.imread(str(O / f"{nome}.png"))
        a = matte(img)
        if nome != "cabeca_base":
            # alinhamento pelo contorno da cabeça (máscara) e depois pela textura, ambos em escala reduzida
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
            w = np.eye(2, 3, dtype=np.float32)
            ab = matte(base).astype(np.float32) / 255
            for fonte, alvo, it in ((a.astype(np.float32) / 255, ab, 200), (g, gb, 200)):
                sm = lambda x: cv2.resize(cv2.GaussianBlur(x, (0, 0), 3), None, fx=0.5, fy=0.5)
                w2 = w.copy(); w2[:, 2] *= 0.5
                _, w2 = cv2.findTransformECC(sm(alvo), sm(fonte), w2, cv2.MOTION_AFFINE,
                                             (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, it, 1e-6), None, 5)
                w = w2.copy(); w[:, 2] *= 2
            img = cv2.warpAffine(img, w, (base.shape[1], base.shape[0]), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                                 borderMode=cv2.BORDER_REPLICATE)
            a = cv2.warpAffine(a, w, (base.shape[1], base.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            print(nome, "escala %.3f desloc (%.1f, %.1f)" % (np.sqrt(abs(np.linalg.det(w[:, :2]))), w[0, 2], w[1, 2]))
        rgba = np.dstack([img, a])
        cv2.imwrite(str(S / f"{nome}.png"), rgba)


if __name__ == "__main__":
    main()

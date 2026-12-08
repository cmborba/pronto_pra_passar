"""Rosto live action do Aranhudo: compõe olhos (aberto/esq/dir/fechados) x boca (5 formatos) a partir das
variações alinhadas, trocando só a região de cada parte com máscara suave."""
import cv2, numpy as np
from pathlib import Path
S = Path(__file__).resolve().parent / "rosto_alinhado"
OLHOS = {"abertos": None, "esq": "olho_esq_fechado", "dir": "olho_dir_fechado", "fechados": "olhos_fechados"}
BOCAS = {"fechada": None, "entre": "boca_entreaberta", "aberta": "boca_aberta", "o": "boca_o", "sorriso": "boca_sorriso"}

def ler(n):
    return cv2.imread(str(S / f"{n}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255

BASE = ler("cabeca_base")
H, W = BASE.shape[:2]

def _dif(v):
    return cv2.GaussianBlur(np.abs(v[..., :3] - BASE[..., :3]).mean(2), (0, 0), 5) * 255

def _suave(m, cresce, borra):
    m = cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * cresce + 1,) * 2))
    return np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), borra), 0, 1)

# máscaras dos olhos: as duas lentes (do "olhos_fechados"), separadas em esquerda/direita
_d = _dif(ler("olhos_fechados")) > 60
n, lab, st, cen = cv2.connectedComponentsWithStats(_d.astype(np.uint8))
lentes = sorted([i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 3000], key=lambda i: cen[i][0])[:2]
M_OLHO = {"esq": _suave(lab == lentes[0], 22, 8), "dir": _suave(lab == lentes[1], 22, 8)}
Y_NARIZ = int(max(st[i, cv2.CC_STAT_TOP] + st[i, cv2.CC_STAT_HEIGHT] for i in lentes)) + 40
# máscara da boca: união do que muda em todas as bocas, só abaixo dos olhos
_u = np.zeros((H, W), bool)
for b in BOCAS.values():
    if b:
        _u |= _dif(ler(b)) > 45
_u[:Y_NARIZ] = False
n, lab, st, _ = cv2.connectedComponentsWithStats(_u.astype(np.uint8))
_u = lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))      # só a boca (tira riscos soltos na bochecha)
M_BOCA = _suave(_u, 30, 12)
M_BOCA[:Y_NARIZ - 30] = 0

VAR = {k: ler(v) for k, v in {**OLHOS, **BOCAS}.items() if v}
for k, v in BOCAS.items():
    if v:
        VAR[k] = VAR.pop(v) if v in VAR else ler(v)

def _troca(img, var, m):
    m = m[..., None]
    return img * (1 - m) + var * m

def compor(olhos="abertos", boca="fechada", boca2=None, k=0.0):
    """RGBA float. boca2/k: mistura entre dois formatos de boca (transição suave de 1-2 quadros)."""
    img = BASE.copy()
    if olhos in ("esq", "fechados"):
        img = _troca(img, ler(OLHOS[olhos]), M_OLHO["esq"])
    if olhos in ("dir", "fechados"):
        img = _troca(img, ler(OLHOS[olhos]), M_OLHO["dir"])
    def b(nome):
        return BASE if nome == "fechada" else _CACHE.setdefault(nome, ler(BOCAS[nome]))
    alvo = b(boca)
    if boca2 is not None and k > 0:
        alvo = alvo * (1 - k) + b(boca2) * k
    return _troca(img, alvo, M_BOCA)

_CACHE = {}

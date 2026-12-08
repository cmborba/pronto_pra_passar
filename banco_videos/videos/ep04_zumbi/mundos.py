"""Ponte para o motor_longo: este episódio é desenhado pelo motor_cena (câmera 2.5D), não por mundos de zoom.
O motor_longo só é usado para falas, boca, piscadas e legenda; aqui ficam portais neutros para ele carregar."""
import json
from pathlib import Path

_ROT = json.loads((Path(__file__).resolve().parent / "roteiro.json").read_text(encoding="utf-8"))
MUNDOS = {}
GEOS = {nv["id"]: (lambda s, nv: (960, 540, 960, 540, 0.0)) for nv in _ROT["niveis"]}

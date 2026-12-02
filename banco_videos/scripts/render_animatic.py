#!/usr/bin/env python3
"""Monta o vídeo (animatic) 1080x1920 a 24 fps a partir do shotlist.json.

Cada pose vira um "hold" que começa no frame indicado (como desenho segurado em animação), e a câmera
(pan, zoom, tremor) é aplicada por cima com as curvas medidas no vídeo original.
Se uma imagem ainda não existir, entra um cartão-placeholder com a descrição da pose, para o timing
poder ser revisado antes de gerar as imagens.

Uso:
    python3 banco_videos/scripts/render_animatic.py banco_videos/saida/fosforos/shotlist.json \
        --imagens pasta_com_as_imagens --audio musica.mp3 --saida video.mp4 [--info]

Nome das imagens: <PLANO>_<pose>.png (ex.: S02_c.png). Também aceita .jpg/.webp.
Para o plano S02 use uma imagem panorâmica 2160x1920 (a câmera anda para a direita).
Dependências: numpy, opencv-python-headless, pillow, ffmpeg no PATH.
"""
import argparse
import json
import math
import subprocess
import textwrap
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def ease_in_out_sine(t):
    return -(math.cos(math.pi * t) - 1) / 2


def camera_em(keys, f):
    """Interpola [frame, x, y, zoom] com ease-in-out entre keyframes."""
    keys = sorted(keys)
    if f <= keys[0][0]:
        return keys[0][1:]
    for (f0, *a), (f1, *b) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            t = ease_in_out_sine((f - f0) / max(f1 - f0, 1))
            return [a[i] + (b[i] - a[i]) * t for i in range(3)]
    return keys[-1][1:]


def tremor(shakes, f):
    dx = dy = 0.0
    for f0, amp, dec in shakes:
        t = f - f0
        if 0 <= t < dec * 4:
            # onda senoidal amortecida (mola), em vez de tranco alternado
            k = amp * math.exp(-t / max(dec, 1)) * 0.8
            dx += k * 0.6 * math.sin(2 * math.pi * t / 6.0)
            dy += k * math.sin(2 * math.pi * t / 6.0 + 1.3)
    return dx, dy


def fonte(tam):
    for c in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(c, tam)
        except OSError:
            pass
    return ImageFont.load_default()


def placeholder(w, h, plano, pose):
    im = Image.new("RGB", (w, h), (36, 26, 22))
    d = ImageDraw.Draw(im)
    for x in range(0, w, 120):
        d.line([(x, 0), (x, h)], fill=(69, 45, 33), width=3)
    for y in range(0, h, 120):
        d.line([(0, y), (w, y)], fill=(69, 45, 33), width=3)
    d.rectangle([20, 20, w - 20, h - 20], outline=(245, 112, 122), width=10)
    cx = w // 2
    d.text((cx, 260), f"{plano}  pose {pose['id']}", font=fonte(90), fill=(254, 214, 67), anchor="mm")
    linhas = textwrap.wrap(pose["desc"], 34)[:22]
    for i, ln in enumerate(linhas):
        d.text((cx, 420 + i * 58), ln, font=fonte(40), fill=(243, 190, 127), anchor="mm")
    return np.array(im)[:, :, ::-1]


def carregar_imagem(pasta, plano, pose, canvas):
    w, h = canvas
    if pasta:
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            p = Path(pasta) / f"{plano}_{pose['id']}{ext}"
            if p.exists():
                im = cv2.imread(str(p))
                ih, iw = im.shape[:2]
                s = max(w / iw, h / ih)
                im = cv2.resize(im, (round(iw * s), round(ih * s)), interpolation=cv2.INTER_AREA)
                y0 = (im.shape[0] - h) // 2
                x0 = (im.shape[1] - w) // 2
                return im[y0:y0 + h, x0:x0 + w], True
    return placeholder(w, h, plano, pose), False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shotlist")
    ap.add_argument("--imagens", default=None)
    ap.add_argument("--audio", default=None)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--info", action="store_true", help="carimba plano/frame/tempo no canto (revisão)")
    ap.add_argument("--fusao", type=int, default=5,
                    help="frames de fusão suave entre poses do mesmo plano (0 = troca seca)")
    ap.add_argument("--flutuar", type=float, default=1.0,
                    help="intensidade da câmera flutuando em onda (0 = parada)")
    args = ap.parse_args()

    sl = json.loads(Path(args.shotlist).read_text(encoding="utf-8"))
    W, H, fps = sl["largura"], sl["altura"], sl["fps"]
    saida = args.saida or str(Path(args.shotlist).with_name("animatic.mp4"))

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-"]
    if args.audio:
        cmd += ["-i", args.audio, "-map", "0:v", "-map", "1:a", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
            "-movflags", "+faststart", saida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    reais = faltando = 0
    for plano in sl["planos"]:
        cam = plano["camera"]
        cw, ch = cam["canvas"]
        cache = {}
        for pose in plano["poses"]:
            if pose["id"] not in cache:
                img, ok = carregar_imagem(args.imagens, plano["id"], pose, (cw, ch))
                cache[pose["id"]] = img
                reais += ok
                faltando += not ok
        poses = sorted(plano["poses"], key=lambda p: p["f"])
        for f in range(plano["dur_f"]):
            atual, anterior = poses[0], None
            for p in poses:
                if p["f"] <= f:
                    anterior, atual = (atual if p is not poses[0] else None), p
            src = cache[atual["id"]]
            # fusão suave (ease) da pose anterior para a atual
            if args.fusao > 0 and anterior is not None and anterior["id"] != atual["id"]:
                k = (f - atual["f"]) / args.fusao
                if k < 1:
                    a = 0.5 - 0.5 * math.cos(math.pi * max(k, 0))
                    src = cv2.addWeighted(cache[anterior["id"]], 1 - a, src, a, 0)
            x, y, z = camera_em(cam["keys"], f)
            # respiração da câmera: leve flutuação em onda (curvas, nunca tranco)
            g = plano["inicio_f"] + f
            fl = args.flutuar
            x += fl * 0.004 * math.sin(2 * math.pi * g / 96)
            y += fl * 0.003 * math.sin(2 * math.pi * g / 72 + 0.9)
            z *= 1 + fl * 0.008 * (1 + math.sin(2 * math.pi * g / 120))
            crop_h = ch / z
            crop_w = crop_h * W / H
            cx = min(max(x * cw, crop_w / 2), cw - crop_w / 2)
            cy = min(max(y * ch, crop_h / 2), ch - crop_h / 2)
            s = H / crop_h
            dx, dy = tremor(cam.get("shake", []), f)
            M = np.float32([[s, 0, -(cx - crop_w / 2) * s + dx], [0, s, -(cy - crop_h / 2) * s + dy]])
            frame = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if args.info:
                g = plano["inicio_f"] + f
                txt = f"{plano['id']} {atual['id']}  f{g + 1}  {g / fps:05.2f}s"
                cv2.putText(frame, txt, (30, H - 40), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 0, 0), 8, cv2.LINE_AA)
                cv2.putText(frame, txt, (30, H - 40), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 3, cv2.LINE_AA)
            proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"OK: {saida}  (imagens reais: {reais}, placeholders: {faltando})")


if __name__ == "__main__":
    main()

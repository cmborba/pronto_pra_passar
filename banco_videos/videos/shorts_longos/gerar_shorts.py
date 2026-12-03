#!/usr/bin/env python3
"""Shorts verticais (1080x1920) cortados dos episódios longos, com gancho-bomba.

Estrutura de cada Short:
  1) GANCHO (2-4 s): o momento mais forte do trecho, mostrado ANTES. Estoura com flash, tremida, boom
     e a manchete batendo na tela. Selo "EM X SEGUNDOS..." diz quando esse momento volta.
  2) REBOBINA: flash + "◀◀" + som de fita voltando.
  3) TRECHO: a cena completa, com legenda grande palavra a palavra embaixo do vídeo e barra de progresso.
  4) CTA no fim: "EPISÓDIO COMPLETO NO CANAL".
Tudo entra em mola/onda (back_out, seno amortecido), regra do banco.

    python3 gerar_shorts.py            # todos
    python3 gerar_shorts.py s1_cidade  # só um
    python3 gerar_shorts.py --previa s1_cidade 0.2,3,10   # PNGs para conferir o layout
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo

AQUI = Path(__file__).resolve().parent
CFG = json.loads((AQUI / "shorts.json").read_text(encoding="utf-8"))
W, H, FPS = 1080, 1920, 24
FONTE = "Bangers"
VID_Y, VID_H = 660, 608
PRETO = (0.04, 0.03, 0.03)
AMARELO = (0.996, 0.84, 0.26)
VERMELHO = (1.0, 0.36, 0.36)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def back_out(x, c=1.9):
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + (c + 1) * x ** 3 + c * x ** 2


def ss(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def texto(ctx, s, x, y, tam, cor, lw=10, alpha=1.0, anc="c"):
    ctx.select_font_face(FONTE)
    ctx.set_font_size(tam)
    e = ctx.text_extents(s)
    x0 = {"c": x - e.width / 2 - e.x_bearing, "l": x - e.x_bearing}[anc]
    ctx.new_path()
    ctx.move_to(x0, y)
    ctx.text_path(s)
    if lw:
        ctx.set_source_rgba(*PRETO, alpha)
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*cor, alpha)
    ctx.fill()
    return e.x_advance


def largura(ctx, s, tam):
    ctx.select_font_face(FONTE)
    ctx.set_font_size(tam)
    return ctx.text_extents(s).x_advance


def pilula(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.arc(x + w - r, y + r, r, 1.5 * math.pi, 2 * math.pi)
    ctx.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi)
    ctx.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi)
    ctx.close_path()


# ------------------------------------------------------------------ legenda palavra a palavra
def blocos_legenda(falas):
    """Quebra cada fala em blocos de até 4 palavras (ou até a pontuação)."""
    blocos = []
    for f in falas:
        atual = []
        for p in f["palavras"]:
            atual.append(p)
            if len(atual) >= 4 or p["w"][-1] in ".,!?…:":
                blocos.append((f["quem"], atual))
                atual = []
        if atual:
            blocos.append((f["quem"], atual))
    return blocos


def bloco_em(blocos, s):
    for i, (quem, ps) in enumerate(blocos):
        fim = blocos[i + 1][1][0]["t0"] if i + 1 < len(blocos) else ps[-1]["t1"] + 0.4
        fim = min(fim, ps[-1]["t1"] + 0.6)
        if ps[0]["t0"] - 0.05 <= s < fim:
            return quem, ps
    return None, None


# ------------------------------------------------------------------ overlay de um quadro
class Short:
    def __init__(self, sh):
        self.sh = sh
        ep = CFG["eps"][sh["ep"]]
        self.ep = ep
        tl = json.loads((AQUI / ep["timeline"]).read_text(encoding="utf-8"))
        self.blocos = blocos_legenda(tl["falas"])
        self.g0, self.g1 = sh["gancho"]
        self.a, self.b = sh["trecho"]
        self.tg = self.g1 - self.g0                     # duração do gancho no Short
        self.total = self.tg + (self.b - self.a)
        self.em_seg = round(self.g0 - self.a)

    def fonte(self, t):
        """Tempo do Short -> tempo no episódio."""
        return self.g0 + t if t < self.tg else self.a + (t - self.tg)

    def manchete(self, ctx, t):
        linhas = self.sh["manchete"]
        tam = 104
        for ln in linhas:
            while largura(ctx, ln.replace("*", ""), tam) > 960:
                tam -= 4
        trem = 22 * math.exp(-t * 7) * math.sin(t * 70)          # tremida amortecida do estouro
        for k, ln in enumerate(linhas):
            kk = back_out((t - 0.06 * k) / 0.42)
            pulso = 1 + 0.12 * math.exp(-((t - self.tg - 0.05) ** 2) / 0.01) # batida de novo na rebobinada
            esc = (2.6 - 1.6 * kk) * pulso if kk < 1 else pulso
            a = min(1, max(0, (t - 0.06 * k) / 0.12))
            y = 330 + k * (tam + 14) + 6 * math.sin(t * 2.2 + k)    # flutua em onda
            ctx.save()
            ctx.translate(540 + trem, y + trem * 0.6)
            ctx.rotate(-0.025 + 0.01 * math.sin(t * 1.7 + k))
            ctx.scale(esc, esc)
            partes = ln.split("*")
            tot = sum(largura(ctx, p, tam) for p in partes)
            x = -tot / 2
            for i, p in enumerate(partes):
                cor = AMARELO if i % 2 else (1, 1, 1)
                x += texto(ctx, p, x, 0, tam, cor, 16, a, anc="l")
            ctx.restore()

    def selo_tag(self, ctx, t):
        k = back_out((t - 0.3) / 0.4)
        if k <= 0:
            return
        s = self.ep["tag"]
        w = largura(ctx, s, 40) + 44
        ctx.save()
        ctx.translate(540, 200)
        ctx.scale(k, k)
        pilula(ctx, -w / 2, -34, w, 60, 30)
        ctx.set_source_rgb(*hexrgb("#D7262E"))
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(5)
        ctx.stroke()
        texto(ctx, s, 0, 12, 40, (1, 1, 1), 0)
        ctx.restore()

    def selo_gancho(self, ctx, t):
        if t > self.tg + 0.1:
            return
        k = back_out((t - 0.35) / 0.35) * (1 - ss(self.tg - 0.1, self.tg + 0.1, t))
        if k <= 0:
            return
        s = f"EM {self.em_seg} SEGUNDOS..."
        w = largura(ctx, s, 46) + 50
        ctx.save()
        ctx.translate(40 + w / 2, VID_Y + 60)
        ctx.rotate(-0.06)
        ctx.scale(k, k)
        pilula(ctx, -w / 2, -38, w, 70, 14)
        ctx.set_source_rgb(*hexrgb("#FED643"))
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(6)
        ctx.stroke()
        texto(ctx, s, 0, 14, 46, PRETO, 0)
        ctx.restore()

    def rebobina(self, ctx, t):
        u = (t - self.tg + 0.12) / 0.6
        if not 0 < u < 1:
            return
        a = math.sin(math.pi * u)
        cx, cy = 540, VID_Y + VID_H / 2
        ctx.set_source_rgba(0, 0, 0, 0.35 * a)
        ctx.rectangle(0, VID_Y, W, VID_H)
        ctx.fill()
        for j in range(9):                                      # linhas de fita (VHS) correndo
            yy = VID_Y + ((j * 83 + t * 1900) % VID_H)
            ctx.rectangle(0, yy, W, 6)
            ctx.set_source_rgba(1, 1, 1, 0.25 * a)
            ctx.fill()
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(0.8 + 0.2 * a, 0.8 + 0.2 * a)
        for dx in (-70, 40):
            ctx.move_to(dx + 70, -70)
            ctx.line_to(dx - 20, 0)
            ctx.line_to(dx + 70, 70)
            ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, a)
        ctx.fill_preserve()
        ctx.set_source_rgba(*PRETO, a)
        ctx.set_line_width(8)
        ctx.stroke()
        texto(ctx, "VOLTANDO...", 0, 140, 64, (1, 1, 1), 10, a)
        ctx.restore()

    def legenda(self, ctx, t):
        s = self.fonte(t)
        quem, ps = bloco_em(self.blocos, s)
        ini = self.g0 if t < self.tg else self.a
        if not ps or ps[0]["t0"] < ini - 0.15:
            return
        tam = 92
        palavras = [p["w"].upper() for p in ps]
        esp = 0.42 * tam
        while sum(largura(ctx, w, tam) for w in palavras) + esp * (len(palavras) - 1) > 900:
            tam -= 4
            esp = 0.42 * tam
        tot = sum(largura(ctx, w, tam) for w in palavras) + esp * (len(palavras) - 1)
        destaque = VERMELHO if quem == "A" else AMARELO
        x = 540 - tot / 2
        y = 1450
        for p, w in zip(ps, palavras):
            ativo = p["t0"] - 0.03 <= s < p["t1"] + 0.08
            kin = back_out((s - p["t0"] + 0.05) / 0.22)
            esc = 1 + 0.07 * (1 - abs(kin - 1)) + 0.04 if ativo else 1.0
            lw_ = largura(ctx, w, tam)
            ctx.save()
            ctx.translate(x + lw_ / 2, y)
            ctx.scale(esc, esc)
            dito = s >= p["t0"] - 0.03
            cor = destaque if ativo else ((1, 1, 1) if dito else (0.82, 0.82, 0.82))
            texto(ctx, w, 0, 0, tam, cor, 15, 1.0 if dito else 0.55)
            ctx.restore()
            x += lw_ + esp
        nome = "ARANHUDO" if quem == "A" else "NARRADOR"
        texto(ctx, nome, 540, y - tam - 6, 34, destaque, 7, 0.9)

    def barra(self, ctx, t):
        y = VID_Y + VID_H + 6
        ctx.rectangle(0, y, W, 12)
        ctx.set_source_rgba(0, 0, 0, 0.55)
        ctx.fill()
        ctx.rectangle(0, y, W * t / self.total, 12)
        ctx.set_source_rgb(*AMARELO)
        ctx.fill()

    def cta(self, ctx, t):
        k = back_out((t - (self.total - 3.6)) / 0.5)
        if k <= 0:
            return
        s = "EPISÓDIO COMPLETO NO CANAL"
        w = largura(ctx, s, 52) + 60
        ctx.save()
        ctx.translate(540, 1610 + 6 * math.sin(t * 5))
        ctx.scale(k, k)
        pilula(ctx, -w / 2, -46, w, 84, 42)
        ctx.set_source_rgb(*hexrgb("#D7262E"))
        ctx.fill_preserve()
        ctx.set_source_rgb(*PRETO)
        ctx.set_line_width(6)
        ctx.stroke()
        texto(ctx, s, 0, 16, 52, (1, 1, 1), 0)
        ctx.restore()

    def flash(self, ctx, t):
        a = 0.9 * math.exp(-t / 0.09) + 0.7 * math.exp(-max(0, t - self.tg) / 0.1) * (t >= self.tg)
        if a > 0.01:
            ctx.set_source_rgba(1, 1, 1, min(1, a))
            ctx.paint()

    def quadro(self, surf, t):
        ctx = cairo.Context(surf)
        ctx.set_operator(cairo.OPERATOR_CLEAR)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
        self.selo_tag(ctx, t)
        self.manchete(ctx, t)
        self.barra(ctx, t)
        self.selo_gancho(ctx, t)
        self.rebobina(ctx, t)
        self.legenda(ctx, t)
        self.cta(ctx, t)
        self.flash(ctx, t)

    # -------------------------------------------------------------- ffmpeg
    def render(self, saida):
        src = str(AQUI / self.ep["video"])
        tg_ms = int((self.tg - 0.12) * 1000)
        n = int(round(self.total * FPS))
        fx = "if(lt(t,0.6),24*exp(-t*7)*sin(70*t),0)"
        fy = f"{VID_Y}+if(lt(t,0.6),16*exp(-t*7)*cos(55*t),0)"
        filtro = (
            "[0:v]fps=24,setpts=PTS-STARTPTS[v0];[1:v]fps=24,setpts=PTS-STARTPTS[v1];"
            f"[0:a]asetpts=PTS-STARTPTS,afade=t=out:st={self.tg - 0.06:.3f}:d=0.06[a0];"
            "[1:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.05[a1];"
            "[v0][a0][v1][a1]concat=n=2:v=1:a=1[cv][ca];"
            "[cv]split[c1][c2];"
            "[c1]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:3,"
            "eq=brightness=-0.32:saturation=1.2[bg];"
            f"[c2]scale=1080:{VID_H}[fg];"
            f"[bg][fg]overlay=x='{fx}':y='{fy}':eval=frame[v2];"
            "[v2][2:v]overlay=0:0:alpha=premultiplied,format=yuv420p[v];"
            "[3:a]volume=1.0[bo];"
            f"[4:a]adelay={tg_ms}|{tg_ms},volume=0.8[rb];"
            f"[ca][bo][rb]amix=inputs=3:normalize=0:duration=first,"
            f"afade=t=out:st={self.total - 0.5:.3f}:d=0.5,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
        )
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-ss", f"{self.g0:.3f}", "-to", f"{self.g1:.3f}", "-i", src,
               "-ss", f"{self.a:.3f}", "-to", f"{self.b:.3f}", "-i", src,
               "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-i", str(AQUI / "sfx" / "boom.mp3"), "-i", str(AQUI / "sfx" / "rebobina.mp3"),
               "-filter_complex", filtro, "-map", "[v]", "-map", "[a]", "-frames:v", str(n),
               "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", str(FPS),
               "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(saida)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        try:
            for i in range(n):
                self.quadro(surf, i / FPS)
                surf.flush()
                p.stdin.write(bytes(surf.get_data()))
        except BrokenPipeError:
            pass
        p.stdin.close()
        if p.wait() != 0:
            raise SystemExit(f"ffmpeg falhou em {saida}")
        print(f"OK {saida.name}: {self.total:.1f} s", flush=True)

    def previa(self, tempos, pasta):
        src = str(AQUI / self.ep["video"])
        for t in tempos:
            fundo = pasta / f"_f.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{self.fonte(t):.3f}", "-i", src, "-frames:v", "1",
                            str(fundo)], check=True)
            from PIL import Image, ImageFilter, ImageEnhance
            im = Image.open(fundo).convert("RGB")
            bg = im.resize((int(1920 * 1920 / 1080), 1920)).crop((0, 0, 1080, 1920))
            bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(30))).enhance(0.8)
            bg.paste(im.resize((1080, VID_H)), (0, VID_Y))
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            self.quadro(surf, t)
            surf.write_to_png(str(pasta / "_o.png"))
            ov = Image.open(pasta / "_o.png").convert("RGBA")
            bg = bg.convert("RGBA")
            bg.alpha_composite(ov)
            bg.convert("RGB").save(pasta / f"previa_{self.sh['id']}_{t:05.1f}.png")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--previa":
        sh = next(s for s in CFG["shorts"] if s["id"] == args[1])
        pasta = Path(args[3]) if len(args) > 3 else AQUI
        Short(sh).previa([float(x) for x in args[2].split(",")], pasta)
        return
    ids = set(args)
    (AQUI / "saida").mkdir(exist_ok=True)
    for sh in CFG["shorts"]:
        if ids and sh["id"] not in ids:
            continue
        Short(sh).render(AQUI / "saida" / f"{sh['id']}.mp4")


if __name__ == "__main__":
    main()

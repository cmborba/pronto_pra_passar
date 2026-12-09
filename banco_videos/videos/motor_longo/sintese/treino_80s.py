#!/usr/bin/env python3
"""Trilha de "montagem de treino" anos 80 sintetizada do zero (sem gerador pago): bateria eletrônica,
baixo em oitavas, acordes de sintetizador e melodia heroica. 128 bpm, I-V-vi-IV em Lá.

    python3 treino_80s.py saida.mp3 [segundos]
"""
import subprocess
import sys

import numpy as np

SR = 44100
BPM = 128
BEAT = 60 / BPM
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 120.0
N = int(SR * DUR)
rng = np.random.default_rng(7)
mix = np.zeros((N, 2), np.float32)


def nota(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, d=0.1, s=0.7, r=0.08):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    e = np.where(t > a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)), e)
    rel = int(r * SR)
    if rel and n > rel:
        e[-rel:] *= np.linspace(1, 0, rel)
    return e


def saw(f, n, det=0.0):
    t = np.arange(n) / SR
    x = 2 * ((t * f) % 1) - 1
    if det:
        x = 0.5 * x + 0.5 * (2 * ((t * f * (1 + det)) % 1) - 1)
    return x


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):          # simples, só em trechos curtos
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def soma(sinal, t0, pan=0.0, g=1.0):
    i = int(t0 * SR)
    if i >= N:
        return
    n = min(len(sinal), N - i)
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    mix[i:i + n, 0] += sinal[:n] * g * l * 1.414
    mix[i:i + n, 1] += sinal[:n] * g * r * 1.414


# ---- instrumentos pré-calculados
def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def snare():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    ruido = rng.standard_normal(n) * np.exp(-t * 18)
    corpo = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    rev = np.convolve(ruido, np.exp(-np.arange(4000) / 900) * 0.02)[:n]
    return 0.55 * ruido + 0.5 * corpo + rev


def hat(aberto=False):
    n = int((0.18 if aberto else 0.05) * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = x - np.convolve(x, np.ones(6) / 6, "same")
    return x * np.exp(-t * (14 if aberto else 70))


K, S, HF, HA = kick(), snare(), hat(), hat(True)
ACORDES = [(57, [57, 61, 64]), (64, [56, 59, 64]), (66, [57, 61, 66]), (62, [57, 62, 66])]   # A E F#m D
MELODIA = [(0, 69, 1), (1, 71, .5), (1.5, 73, 1.5), (3, 76, 1), (4, 76, 1), (5, 74, .5), (5.5, 73, .5),
           (6, 71, 2), (8, 73, 1), (9, 74, .5), (9.5, 76, 1.5), (11, 78, 1), (12, 76, 1.5), (13.5, 74, .5),
           (14, 73, 2)]

compasso = 4 * BEAT
n_comp = int(DUR / compasso) + 1
for c in range(n_comp):
    t0 = c * compasso
    raiz, acorde = ACORDES[c % 4]
    secao = (c // 8) % 4            # 0 intro leve, 1 entra tudo, 2 melodia, 3 ponte com tudo
    for b in range(4):
        tb = t0 + b * BEAT
        soma(K, tb, 0, 0.9)
        if b in (1, 3) and secao > 0:
            soma(S, tb, 0.05, 0.55)
        for h in range(2):
            soma(HA if (h == 1 and b == 3) else HF, tb + h * BEAT / 2, 0.3, 0.18)
        for k in range(2):                                          # baixo em oitavas (colcheias)
            n = int(BEAT / 2 * SR)
            f = nota(raiz - 24 + (12 if k else 0))
            x = saw(f, n) * env(n, 0.003, 0.08, 0.5, 0.02)
            soma(lowpass(x, 900), tb + k * BEAT / 2, -0.1, 0.32)
    if secao >= 1:                                                  # acordes de sintetizador (pad com detune)
        n = int(compasso * SR)
        x = sum(saw(nota(m), n, 0.004) for m in acorde) / 3 * env(n, 0.03, 0.4, 0.6, 0.1)
        soma(lowpass(x, 2200), t0, -0.35, 0.16)
        soma(lowpass(x, 2200), t0 + 0.012, 0.35, 0.12)
    if secao >= 2:                                                  # melodia heroica (lead quadrado)
        base = (c % 4) * 4
        for bt, m, d in MELODIA:
            if base <= bt < base + 4:
                n = int(d * BEAT * SR)
                t = np.arange(n) / SR
                vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t * 3)
                fase = np.cumsum(nota(m) * vib) / SR
                x = np.sign(np.sin(2 * np.pi * fase)) * 0.6 + np.sin(2 * np.pi * fase * 2) * 0.2
                x *= env(n, 0.01, 0.2, 0.75, 0.05)
                soma(lowpass(x, 3200), t0 + (bt - base) * BEAT, 0.15, 0.17)
                soma(lowpass(x, 3200), t0 + (bt - base) * BEAT + 0.28, -0.4, 0.05)   # eco

mix /= np.max(np.abs(mix)) + 1e-9
mix *= 0.9
fade = int(2.0 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
pcm = (mix * 32767).astype(np.int16).tobytes()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-",
                "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "192k", sys.argv[1]], input=pcm, check=True)
print("ok", sys.argv[1])

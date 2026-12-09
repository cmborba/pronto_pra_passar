#!/usr/bin/env python3
"""Gera as falas do roteiro.json com o Murf AI (modelo GEN3), no mesmo formato do gerar_vozes.py.

Cada fala vira audio/vozes/<nivel>_<n>_<quem>.mp3 + .json. O Murf não devolve o tempo de cada
palavra, então o alinhamento (tempo de cada caractere, usado na legenda e na boca) é estimado
a partir do próprio áudio: acha os trechos com voz, e as letras são espalhadas só sobre o tempo
falado, com as pausas caindo na pontuação.

As vozes vêm de roteiro.json -> "vozes_murf": {"N": {"voice_id": ..., "estilo": ...}, ...}
As tags de emoção ([panicking], [whispers]...) não são lidas em voz: viram velocidade/tom.

    python3 gerar_vozes_murf.py <pasta_do_episodio> [--refazer nivel_2_A,...] [--todas]
"""
import argparse
import base64
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

API = "https://api.murf.ai/v1/speech/generate"

# tag de emoção -> (rate, pitch) do Murf (-50..50)
TOM = {
    "panicking": (14, 6), "screaming": (14, 8), "shouting": (10, 5), "excited": (10, 4), "shocked": (6, 5),
    "nervous": (8, 3), "laughs": (6, 4), "proud": (-2, 2), "flirty": (-6, -2), "hopeful": (0, 2),
    "whispers": (-10, -4), "sad": (-12, -4), "sighs": (-10, -3), "serious": (-6, -3), "tired": (-12, -5),
    "angry": (6, -2), "dramatic": (-8, -3),
}
TAG = re.compile(r"\[([^\]]*)\]")


def limpa(texto):
    tags = [t.strip().lower() for t in TAG.findall(texto)]
    falado = re.sub(r"\s+", " ", TAG.sub(" ", texto)).strip()
    return falado, tags


def murf(voz, texto, estilo=None, rate=0, pitch=0):
    corpo = {"voiceId": voz, "text": texto, "format": "MP3", "sampleRate": 44100, "encodeAsBase64": True,
             "modelVersion": "GEN3", "multiNativeLocale": "pt-BR", "rate": rate, "pitch": pitch}
    if estilo:
        corpo["style"] = estilo
    for tentativa in range(5):
        try:
            req = urllib.request.Request(API, data=json.dumps(corpo).encode(),
                                         headers={"api-key": "proxy-injected", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read()[:300]
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(5 * (tentativa + 1))
                continue
            raise SystemExit(f"Murf {e.code}: {msg}")
        except (urllib.error.URLError, TimeoutError):
            time.sleep(5 * (tentativa + 1))
    raise SystemExit("Murf não respondeu")


def trechos_de_voz(mp3, passo=0.01, pausa_min=0.12):
    """Lista de (ini, fim) em segundos onde há voz."""
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768
    n = int(16000 * passo)
    q = len(a) // n
    rms = np.sqrt((a[:q * n].reshape(q, n) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    limiar = max(db.max() - 32, -50)
    voz = db > limiar
    # fecha buracos menores que pausa_min (sílabas fracas) e tira estalos curtos
    k = int(pausa_min / passo)
    idx = np.flatnonzero(voz)
    if len(idx) == 0:
        return [(0.0, q * passo)], q * passo
    trechos, ini, ant = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - ant > k:
            trechos.append((ini, ant + 1))
            ini = i
        ant = i
    trechos.append((ini, ant + 1))
    trechos = [(s * passo, e * passo) for s, e in trechos if (e - s) * passo >= 0.05]
    return trechos, q * passo


def alinha(texto, trechos):
    """Tempo de início/fim de cada caractere de `texto` (tags incluídas, com duração zero)."""
    falado_ini = [m.end() for m in TAG.finditer(texto)]
    peso = []
    dentro_tag = False
    for c in texto:
        if c == "[":
            dentro_tag = True
        if dentro_tag:
            peso.append(0.0)
        elif c.isalnum():
            peso.append(1.0)
        elif c == " ":
            peso.append(0.35)
        else:
            peso.append(0.0)
        if c == "]":
            dentro_tag = False
    total = sum(peso) or 1.0
    falado = sum(e - s for s, e in trechos)

    def tempo(acum):  # posição no "tempo falado" -> tempo real, pulando as pausas
        alvo = acum / total * falado
        for s, e in trechos:
            if alvo <= e - s:
                return s + alvo
            alvo -= e - s
        return trechos[-1][1]

    ini, fim, acum = [], [], 0.0
    for p in peso:
        ini.append(round(tempo(acum), 3))
        acum += p
        fim.append(round(tempo(acum), 3))
    return {"characters": list(texto), "character_start_times_seconds": ini, "character_end_times_seconds": fim}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--refazer", default="")
    ap.add_argument("--todas", action="store_true", help="refaz todas as falas")
    args = ap.parse_args()
    aqui = Path(args.episodio).resolve()
    refazer = set(filter(None, args.refazer.split(",")))
    rot = json.loads((aqui / "roteiro.json").read_text(encoding="utf-8"))
    vozes = rot["vozes_murf"]
    pasta = aqui / "audio" / "vozes"
    pasta.mkdir(parents=True, exist_ok=True)
    feitos = 0
    for nv in rot["niveis"]:
        for i, (quem, texto) in enumerate(nv["falas"]):
            nome = f"{nv['id']}_{i}_{quem}"
            mp3, js = pasta / f"{nome}.mp3", pasta / f"{nome}.json"
            if mp3.exists() and js.exists() and not args.todas and nome not in refazer:
                try:
                    if json.loads(js.read_text(encoding="utf-8")).get("motor") == "murf":
                        continue
                except ValueError:
                    pass
            falado, tags = limpa(texto)
            rate = sum(TOM.get(t, (0, 0))[0] for t in tags)
            pitch = sum(TOM.get(t, (0, 0))[1] for t in tags)
            v = vozes[quem]
            d = murf(v["voice_id"], falado, v.get("estilo"), max(-30, min(30, rate)), max(-20, min(20, pitch)))
            mp3.write_bytes(base64.b64decode(d["encodedAudio"]))
            trechos, dur = trechos_de_voz(mp3)
            js.write_text(json.dumps({"texto": texto, "quem": quem, "motor": "murf",
                                      "alinhamento": alinha(texto, trechos)}, ensure_ascii=False),
                          encoding="utf-8")
            feitos += 1
            print("ok", nome, round(dur, 2), "s | restam", d.get("remainingCharacterCount"), flush=True)
    print("FIM", feitos, "falas geradas")


if __name__ == "__main__":
    main()

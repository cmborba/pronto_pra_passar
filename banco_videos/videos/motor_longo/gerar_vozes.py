#!/usr/bin/env python3
"""Gera todas as falas do roteiro.json no ElevenLabs (modelo do roteiro, eleven_v4) com marcação de tempo.

Cada fala vira audio/vozes/<nivel>_<n>_<quem>.mp3 + .json (tempo de cada caractere, usado na
legenda e na sincronia da boca). Falas que já existem são puladas (use --refazer para gerar de novo).

    export ELEVENLABS_API_KEY=...   # nesta sessão o proxy injeta a chave
    python3 gerar_vozes.py <pasta_do_episodio> [--refazer nivel_2_A,...]
"""
import argparse
import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

AQUI = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else Path.cwd()
API = "https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128"


def tts(voice_id, texto, modelo, anterior=None, proximo=None):
    corpo = {"text": texto, "model_id": modelo, "language_code": "pt"}
    if anterior:
        corpo["previous_text"] = anterior
    if proximo:
        corpo["next_text"] = proximo
    req = urllib.request.Request(API.format(vid=voice_id), data=json.dumps(corpo).encode(), method="POST",
                                 headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "dummy"),
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--refazer", default="")
    args = ap.parse_args()
    refazer = set(filter(None, args.refazer.split(",")))
    rot = json.loads((AQUI / "roteiro.json").read_text(encoding="utf-8"))
    pasta = AQUI / "audio" / "vozes"
    pasta.mkdir(parents=True, exist_ok=True)
    for nv in rot["niveis"]:
        falas = nv["falas"]
        for i, (quem, texto) in enumerate(falas):
            nome = f"{nv['id']}_{i}_{quem}"
            mp3, js = pasta / f"{nome}.mp3", pasta / f"{nome}.json"
            if mp3.exists() and js.exists() and nome not in refazer:
                continue
            # contexto do mesmo locutor, para a entonação emendar
            ant = next((t for q, t in reversed(falas[:i]) if q == quem), None)
            prox = next((t for q, t in falas[i + 1:] if q == quem), None)
            d = tts(rot["vozes"][quem]["voice_id"], texto, rot["modelo_tts"], ant, prox)
            mp3.write_bytes(base64.b64decode(d["audio_base64"]))
            js.write_text(json.dumps({"texto": texto, "quem": quem, "alinhamento": d["alignment"]},
                                     ensure_ascii=False), encoding="utf-8")
            print("ok", nome, round(d["alignment"]["character_end_times_seconds"][-1], 2), "s")


if __name__ == "__main__":
    main()

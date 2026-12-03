#!/usr/bin/env python3
"""Gera no ElevenLabs as músicas e os efeitos que o episódio pede no roteiro.json.

    python3 gerar_audio_extra.py <pasta_do_episodio>

roteiro.json -> "gerar_sfx": {nome: [descrição em inglês, segundos]}, "gerar_musicas": {nome: [descrição, ms]}.
Os arquivos vão para <episodio>/audio/sfx e <episodio>/audio/musica (já existentes são pulados).
Música e efeitos comuns da série ficam em motor_longo/audio_comum (doc, cosmos, zoom, ding, boing...).
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

H = {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "dummy"), "Content-Type": "application/json"}


def post(url, corpo, destino):
    if destino.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), headers=H, method="POST")
    with urllib.request.urlopen(req, timeout=600) as r:
        destino.write_bytes(r.read())
    print("ok", destino.name, flush=True)


def main():
    ep = Path(sys.argv[1]).resolve()
    rot = json.loads((ep / "roteiro.json").read_text(encoding="utf-8"))
    for nome, (desc, seg) in rot.get("gerar_sfx", {}).items():
        post("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128",
             {"text": desc, "duration_seconds": seg, "prompt_influence": 0.5}, ep / "audio" / "sfx" / f"{nome}.mp3")
    for nome, (desc, ms) in rot.get("gerar_musicas", {}).items():
        post("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128",
             {"prompt": desc, "music_length_ms": ms}, ep / "audio" / "musica" / f"{nome}.mp3")


if __name__ == "__main__":
    main()

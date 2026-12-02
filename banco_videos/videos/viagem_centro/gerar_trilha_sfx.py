#!/usr/bin/env python3
"""Gera no ElevenLabs a música (/v1/music) e os efeitos (/v1/sound-generation) do vídeo longo."""
import json, os, urllib.request
from pathlib import Path
AQUI = Path(__file__).resolve().parent
H = {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "dummy"), "Content-Type": "application/json"}

def post(url, corpo, destino):
    if destino.exists():
        return
    req = urllib.request.Request(url, data=json.dumps(corpo).encode(), headers=H, method="POST")
    with urllib.request.urlopen(req, timeout=600) as r:
        destino.write_bytes(r.read())
    print("ok", destino.name)

MUSICAS = {
    "doc": ("Quirky comedic nature documentary underscore, pizzicato strings, soft marimba, bassoon and "
            "clarinet, curious and playful, gentle steady groove, instrumental, no vocals", 210000),
    "cosmos": ("Wondrous cosmic orchestral underscore, warm string pads, celesta and harp arpeggios, soft "
               "choir 'aah', slow majestic build, slightly comedic, instrumental, no vocals", 120000),
}
SFX = {
    "zoom": ("Deep cinematic whoosh rising into a soft magical shimmer, zooming through space", 4.5),
    "caverna": ("Inside a giant wet cave: slow heavy breathing wind going in and out, wet drips, comedic", 12),
    "meleca": ("Thick slimy gelatinous bubbles slowly popping, gloopy underwater ambience", 12),
    "cidade": ("Tiny microscopic city ambience: many small squeaky creatures chattering, bubbly traffic", 12),
    "celula": ("Inside a living cell: soft bubbling liquid, gentle low hum and cartoon snoring", 12),
    "dna": ("Sci-fi laboratory computer beeps, soft scanning hum, data processing", 10),
    "atomo": ("Electric energy hum with fast orbiting zips, crackling particles", 10),
    "cosmos": ("Vast outer space ambience, airy shimmering pads, distant twinkles", 12),
    "noite": ("Quiet night street on an alien planet: crickets, distant soft wind, faint dog bark", 12),
    "quarto": ("Small messy bedroom room tone, faint fridge hum, distant city", 10),
    "ding": ("Cartoon bright ding notification", 1.2),
    "carregando": ("Retro computer loading beeps looping, slightly comical", 4),
    "boing": ("Cartoon springy boing", 1.0),
    "cutuca": ("Cartoon squishy finger poking inside a nose, wet squelch", 1.5),
}
if __name__ == "__main__":
    for nome, (p, s) in SFX.items():
        post("https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128",
             {"text": p, "duration_seconds": s, "prompt_influence": 0.5}, AQUI / "audio" / "sfx" / f"{nome}.mp3")
    for nome, (p, ms) in MUSICAS.items():
        post("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128",
             {"prompt": p, "music_length_ms": ms}, AQUI / "audio" / "musica" / f"{nome}.mp3")

#!/usr/bin/env python3
"""Fala do teste live action (VOZ A do Aranhudo, eleven_v4) com tempo de cada caractere."""
import base64, json, os, urllib.request
from pathlib import Path
AQUI = Path(__file__).resolve().parent
TEXTO = ("[excited] Ô, meu povo! Sou eu, o Homem-Aranhudo... só que agora, DE VERDADE! "
         "[proud] Olha essa fantasia. Costurei sozinho. "
         "[flirty] E aí, Valdirene... gostou do novo visual? "
         "[whispers] Não conta pra ninguém... o nariz é uma meia.")
VOZ = "YbsGzT7Y9yH8kUPHtGfw"
req = urllib.request.Request(
    f"https://api.elevenlabs.io/v1/text-to-speech/{VOZ}/with-timestamps?output_format=mp3_44100_128",
    data=json.dumps({"text": TEXTO, "model_id": "eleven_v4", "language_code": "pt"}).encode(), method="POST",
    headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "dummy"), "Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=180) as r:
    d = json.load(r)
(AQUI / "audio" / "voz.mp3").write_bytes(base64.b64decode(d["audio_base64"]))
(AQUI / "audio" / "voz.json").write_text(json.dumps({"texto": TEXTO, "alinhamento": d["alignment"]}, ensure_ascii=False))
print("ok", d["alignment"]["character_end_times_seconds"][-1])

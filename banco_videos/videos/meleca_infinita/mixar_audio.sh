#!/usr/bin/env bash
# Mixa música + efeitos (gerados no ElevenLabs) em trilha.wav de 12 s, sincronizada com o loop.
# Tempos em ms: cutucada 1650/7650, estalo 2650/8650, whoosh do zoom 3600/9600, bolhas 200/6100.
set -e
cd "$(dirname "$0")/audio"
ffmpeg -v error -y -i musica.mp3 -i cutuca.mp3 -i estalo.mp3 -i whoosh.mp3 -i bolha.mp3 -filter_complex "
[0:a]atrim=0:12,asetpts=N/SR/TB,afade=t=in:d=0.04,afade=t=out:st=11.94:d=0.06,volume=0.55[m];
[1:a]asplit[c1][c2];[c1]adelay=1650|1650[c1d];[c2]adelay=7650|7650[c2d];
[2:a]asplit[e1][e2];[e1]adelay=2650|2650[e1d];[e2]adelay=8650|8650[e2d];
[3:a]asplit[w1][w2];[w1]adelay=3600|3600,volume=0.9[w1d];[w2]adelay=9600|9600,volume=0.9[w2d];
[4:a]asplit[b1][b2];[b1]adelay=6100|6100,volume=0.6[b1d];[b2]adelay=200|200,volume=0.6[b2d];
[m][c1d][c2d][e1d][e2d][w1d][w2d][b1d][b2d]amix=inputs=9:normalize=0:duration=first,alimiter=limit=0.95,aresample=44100" \
  -t 12 -c:a pcm_s16le ../trilha.wav
echo "OK: trilha.wav"

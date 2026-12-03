# Episódio 2: Viagem ao centro da barriga do Homem-Aranhudo (vídeo longo, 5:00, 16:9)

Feito com o `motor_longo` (ver `banco_videos/MODELO_VIDEO_LONGO.md`).

Níveis:
1. Quarto, comendo coxinha no sofá
2. Umbigo
3. Estômago
4. Dentro da coxinha
5. Fábrica de gases
6. Dentro de um pum
7. O vazio, com uma porta
8. O estúdio do narrador (reviravolta: o narrador mora na barriga)

| Arquivo | O que é |
|---|---|
| `roteiro.json` | falas (eleven_v4, tags em inglês), eventos, sons e ritmo |
| `mundos.py` | os 8 mundos desenhados em vetor e os portais (`GEOS`) |
| `audio/` | vozes, efeitos e música gerados no ElevenLabs |
| `timeline.json` | tempos de cada fala e nível (ritmo rápido: vão médio de 0,32 s) |
| `gerar_thumb.py` → `thumbnail.png` | thumbnail 1280×720 |
| `POSTAGEM.md` | título, descrição com capítulos, tags e Shorts |

```bash
cd banco_videos/videos
python3 motor_longo/montar_timeline.py ep02_barriga
python3 motor_longo/motor.py ep02_barriga --processos 4 --saida ep02_barriga/viagem_ao_centro_da_barriga.mp4
```

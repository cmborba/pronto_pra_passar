# Episódio 3: O ritual do acasalamento (vídeo longo, 4:23, 16:9)

O Homem-Aranhudo se apaixona pela **Kelly**, a moça do caixa 3: loira com raiz preta, tatuada, masca chiclete e tem pelo no suvaco.
Feito com o `motor_longo` (ver `banco_videos/MODELO_VIDEO_LONGO.md`), agora com 3 vozes e um HUD próprio, o **PAIXÔMETRO**.

**Níveis:**
1. O mercado
2. Fase 1, o caixa 3 e a fila
3. Fase 2, a cantada no balcão
4. Fase 3, o suvaco (a floresta)
5. Fase 4, a tatuagem do Jeferson
6. Fase 5, o coração dela
7. Fase 6, o desfecho: ela dá o número do mercado

| Arquivo | O que é |
|---|---|
| `roteiro.json` | 58 falas (narrador, Aranhudo e Kelly, eleven_v4), eventos, sons e ritmo |
| `mundos.py` | a Kelly, o mercado, os 7 mundos, os portais e o paixômetro (`HUD`) |
| `gerar_thumb.py` → `thumbnail.png` | thumbnail 1280×720 |
| `vozes_teste/` | as 3 opções de voz desenhadas para a Kelly |

**Sobre a voz da Kelly:** a conta do ElevenLabs está no limite de 10 vozes salvas. Por isso a Kelly está com uma voz pronta do ElevenLabs (temporária). Para usar uma das vozes desenhadas:
1. Libere uma vaga.
2. Salve a voz desenhada.
3. Troque o `voice_id` de "K" no roteiro.
4. Rode `gerar_vozes.py ep03_mercado --refazer <falas K>`.
5. Rode `montar_timeline.py` e renderize de novo.

# Meleca infinita (loop de 12 s)

O Aranhudo tira meleca → **superzoom** na meleca → lá dentro, uma **bactéria-Aranhudo** tira meleca →
superzoom na meleca dela → é o **Aranhudo** de novo. O último frame emenda no primeiro: o loop não tem costura.

- `meleca_infinita.mp4`: o vídeo final (1080×1920, 24 fps, 12 s, com trilha).
- `gerar_meleca.py`: gera o vídeo inteiro em vetor (pycairo). Sem imagens externas.
- `audio/`: música e efeitos gerados no ElevenLabs. `mixar_audio.sh` monta a `trilha.wav` sincronizada.

```bash
pip install pycairo numpy
bash mixar_audio.sh                                    # cria trilha.wav
python3 gerar_meleca.py --saida meleca.mp4 --audio trilha.wav
python3 gerar_meleca.py --previa 0,52,96,130          # só PNGs para conferir
```

## Linha do tempo (cada mundo = 6 s; o segundo mundo repete com a bactéria)

| Tempo | Frames | Ação | Curva |
|---|---|---|---|
| 0,0–0,7 s | 0–16 | Olha para os lados, desconfiado | pupilas em seno; corpo respirando (48 f) e balançando (72 f) |
| 0,6–1,7 s | 14–40 | A mão sobe até o nariz | trajetória Bézier com ease-in-out; o braço ondula |
| 1,5–2,8 s | 36–66 | Cava o nariz: lente direita fecha, língua para fora, nariz estica | dedo em órbita senoidal; expressão misturada aos poucos |
| 2,7–3,3 s | 64–80 | Puxa a meleca com um fio grudento | o fio afina e curva |
| 3,3 s | 80 | O fio solta | a meleca balança como mola amortecida |
| 3,3–3,8 s | 78–92 | Mostra a meleca: "oooh" | lentes abrem, boca em "o" |
| 3,7–6,0 s | 88–144 | **Superzoom** na meleca | escala 40^u com ease-in-out, espiral de 14° que volta a 0°, motion blur de 6 amostras; o mundo de dentro aparece em fade |

**Emenda verificada:** a diferença entre os frames 143→144 (troca de mundo) e 287→0 (volta do loop)
é igual à de dois frames vizinhos comuns.

## Para fazer variações
- `K` (tamanho do mundo de dentro), `T` (duração de cada mundo), `Z0` (início do zoom) e `ROT_ZOOM` ficam no topo do script.
- O personagem é desenhado por `corpo()`, `cabeca()`, `mao_direita()` e `braco_esq()`. A variante `"B"` é a bactéria (corpo verde com cílios ondulando e antenas).
- Dá para trocar a ação do nariz por outra; o zoom serve para qualquer objeto que fique parado na fase final (`P_FINAL`).

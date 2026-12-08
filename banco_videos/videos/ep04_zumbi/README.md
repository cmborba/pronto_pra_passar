# Episódio 4: Apocalipse Zumbi, preso no mercado com a moça do caixa (Dia 1 ao Dia 30)

Este é o vídeo longo (16 a 17 min) da fórmula viral "Dia 1 ao Dia 30", escrito com o método de `banco_videos/STORYTELLING.md`.
Nele, o Aranhudo é **live action** (recorte de foto) e a Kelly e os zumbis são **desenho**.

| Arquivo | O que é |
|---|---|
| `roteiro.txt` | Roteiro em formato de roteirista, com falas, planos de câmera (`@`), poses (`%`), eventos (`^`) e notas de storyboard (`#`) |
| `converter.py` | Gera o `roteiro.json` a partir do `roteiro.txt` e guarda a config de vozes, sons e músicas |
| `cenarios.py` | Os 5 cenários em camadas com profundidade (loja, corredor, depósito, rua, telhado) e o elenco de cada dia |
| `mundos.py` | Ponte para o motor_longo, usado para falas, boca e legenda |
| `fotos/` | (opcional) `<cenario>_<camada>.jpg` troca o desenho daquela camada por uma foto real |

## Como gerar
```bash
cd banco_videos/videos/ep04_zumbi
python3 converter.py                                   # roteiro.txt -> roteiro.json
python3 ../motor_longo/gerar_vozes.py .                # vozes ElevenLabs (eleven_v4); pula as que já existem
python3 ../motor_longo/gerar_audio_extra.py .          # efeitos e músicas
python3 ../motor_longo/montar_timeline.py . --so-timeline [--ate dia3]
python3 ../motor_cena/motor_cena.py . --so_efeitos     # whoosh das viradas de câmera
python3 ../motor_longo/montar_timeline.py . [--ate dia3]   # trilha.wav
python3 ../motor_cena/motor_cena.py . --rascunho       # animatic 960x540 com notas de storyboard
python3 ../motor_cena/motor_cena.py .                  # final 1920x1080
```

## Câmera (motor_cena)
Cada fala tem um plano:
- **G**: geral
- **A**: Aranhudo
- **K**: Kelly
- **AK**: os dois
- **Z**: zumbis
- **P**: um ponto do cenário

Modificadores:
- `+` aproxima
- `-` afasta e revela
- `~` gira em volta (órbita com parallax)
- `!` virada rápida (com motion blur e whoosh)

Toda troca de plano é uma virada em curva: a câmera faz um arco e respira para trás no meio do movimento.

## Situação
- Vozes prontas: abertura até o Dia 3 (96 de 247 falas).
- A cota do ElevenLabs acabou no meio da geração. O resto sai com `gerar_vozes.py`, que pula as falas que já existem.
- Músicas que faltam gerar: treino, sombrio e épico (tensão e romance já existem).

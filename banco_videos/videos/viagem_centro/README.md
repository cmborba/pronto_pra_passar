# Viagem ao centro do Homem-Aranhudo (vídeo longo, 5:14, 16:9)

Documentário falso: o narrador leva a câmera para **dentro** do Aranhudo em 10 níveis de zoom
(nariz → meleca → cidade das bactérias → célula → DNA → átomo → quarks → universo → planeta vermelho →
o quarto do Aranhudo de novo). O Aranhudo comenta tudo num balão "ao vivo" com a boca sincronizada.

- **Vozes:** ElevenLabs **eleven_v4**. Narrador = "Narrador Aranhudo BR 2", Aranhudo = voz A, as duas salvas na conta.
- **Música e efeitos:** ElevenLabs (`/v1/music` e `/v1/sound-generation`).
- **Animação:** vetor puro (pycairo), reaproveitando o personagem e as curvas da `meleca_infinita` e as regras de `banco.json → estilo_movimento`.

## Pipeline
```bash
pip install pycairo numpy pillow          # e ffmpeg; fonte Bangers instalada (../../canal/fontes/Bangers.ttf -> ~/.fonts)
python3 gerar_vozes.py                    # roteiro.json -> audio/vozes/*.mp3 + tempos de cada letra
python3 gerar_trilha_sfx.py               # música e efeitos -> audio/musica, audio/sfx
python3 montar_timeline.py                # timeline.json (níveis, falas, palavras, boca) + trilha.wav
python3 gerar_viagem.py --previa 30,120   # PNGs de conferência (tempo em segundos)
python3 gerar_viagem.py --processos 4     # vídeo final: viagem_ao_centro_do_aranhudo.mp4 (~20 min em 4 núcleos)
PYTHONPATH=../meleca_infinita python3 gerar_thumb.py   # thumbnail.png
```
Para trocar uma fala: edite `roteiro.json`, rode `gerar_vozes.py --refazer <nivel>_<n>_<quem>` e depois `montar_timeline.py`.
A linha do tempo inteira se reajusta sozinha ao tamanho das falas novas.

## Como o zoom infinito funciona
- Cada mundo tem um **portal**: narina, meleca no chão, colônia brilhando, organela, nucléolo, ligação do DNA, núcleo do átomo, o vazio entre os quarks, o planetinha e a janela acesa.
- O fator **K** de cada mergulho é calculado do tamanho do portal, para a janela cobrir a tela no fim do zoom (de ×21 a ×256).
- Durante o nível a câmera chega 6% mais perto do portal, em curva (creep). No mergulho a escala é `1,06·(K/1,06)^u`, com ease-in-out, ponto fixo no portal, espiral de 12° que volta a 0° e motion blur de 5 sub-amostras.
- O mundo seguinte já está desenhado em miniatura dentro do portal e aparece em fade. No fim do zoom ele vira o mundo de fora **sem costura**: as emendas medidas ficam iguais à diferença entre dois frames vizinhos.

## Movimento (regra do banco: sempre curvas e ondas)
- **Personagem:** respiração e balanço em seno; expressão de cada fala misturada em fusão de ~0,5 s; piscada em curva gaussiana; tremor de nervoso em onda.
- **Boca:** segue a energia da voz do Aranhudo, abrindo rápido e fechando devagar, sem tranco.
- **Cenário:**
  - pelos do nariz balançando com a respiração;
  - bolhas subindo em onda;
  - hélice do DNA girando e freando em curva antes do zoom;
  - elétrons desacelerando em curva até virarem chinelos;
  - glúons como molas ondulando.
- **Textos:** legendas, etiquetas e carimbos entram com mola (back-out) e saem com ease.

## Arquivos
| Arquivo | O que é |
|---|---|
| `roteiro.json` | Roteiro (50 falas, 11 níveis) com as tags de emoção do v4 ([whispers], [laughs], [yawns]…) |
| `timeline.json` | Gerado: tempos de tudo + boca por frame + eventos visuais ligados a palavras |
| `gerar_viagem.py` | O motor de animação (11 mundos, câmera, portal, legenda, balão ao vivo, contador de zoom, cartão final) |
| `POSTAGEM.md` | Títulos, descrição com capítulos, tags e cortes para Shorts |

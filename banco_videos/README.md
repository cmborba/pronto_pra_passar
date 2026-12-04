# Banco de vídeos: fórmula "O poder de se afastar" + Aranhudo

Banco para produzir vários shorts no formato do vídeo de referência (22 s, 9:16, 24 fps), trocando o tema
e usando sempre o mesmo antagonista: o **Aranhudo**, uma paródia feia do Homem-Aranha.

## Arquivos

| Arquivo | O que é |
|---|---|
| `01_ANALISE_FRAME_A_FRAME.md` | Análise completa do original: ficha técnica, letra × batida × cortes, paleta HEX medida, câmera medida, os 20 planos frame a frame, 20 expressões e as técnicas de animação |
| `02_PERSONAGEM_ARANHUDO.md` | Bíblia do personagem: design, cores, expressões, troca moça → Aranhudo e prompts |
| `banco.json` | O molde em dados: specs, paleta, áudio/sincronia, biblioteca de câmera, regras de timing e os 20 planos (+1 opcional) com poses-chave no frame exato e prompts com `{SLOTS}` |
| `temas.json` | 8 temas prontos: fósforos, bombinhas de festa junina, velas de bolo, pipoca, bexigas, dominós, biscoitos no chocolate quente e cubos de gelo |
| `scripts/gerar_roteiro.py` | Preenche o molde com um tema e gera o roteiro, os prompts de imagem, os prompts de vídeo e o shotlist |
| `scripts/render_animatic.py` | Monta o MP4 1080×1920 com cortes, holds e câmera (pan com ease, zoom, tremor) nos frames exatos, mais a música |
| `saida/<tema>/` | Saídas já geradas para os 8 temas |
| `videos/meleca_infinita/` | Vídeo pronto: Aranhudo tirando meleca em loop infinito com zoom, todo gerado por código |
| `videos/viagem_centro/` | Episódio 1 (5:14, 16:9): documentário de 10 zooms para dentro do Aranhudo, com vozes eleven_v4 do ElevenLabs |
| `videos/motor_longo/` | **Motor da série de vídeos longos** (o nosso modelo): vozes, trilha, timeline com ritmo rápido e render. Ver `MODELO_VIDEO_LONGO.md` |
| `videos/ep03_mercado/` | Episódio 3 (4:23, 16:9): o ritual do acasalamento: o Aranhudo e a Kelly do caixa 3, com 3 vozes e paixômetro |
| `videos/shorts_longos/` | 8 Shorts verticais com gancho-bomba cortados dos episódios 1 e 2 (`gerar_shorts.py`, `SHORTS.md`) |
| `videos/ep02_barriga/` | Episódio 2 (5:00, 16:9): viagem ao centro da barriga, feito com o `motor_longo` |

## Fluxo de produção

```bash
pip install numpy opencv-python-headless pillow    # e ffmpeg instalado

# 1) escolher o tema e gerar o pacote
python3 banco_videos/scripts/gerar_roteiro.py --listar
python3 banco_videos/scripts/gerar_roteiro.py pipoca

# 2) revisar o timing ANTES de gerar imagem (placeholders + música + carimbo de tempo)
python3 banco_videos/scripts/render_animatic.py banco_videos/saida/pipoca/shotlist.json \
    --audio musica.mp3 --info

# 3) gerar as imagens de banco_videos/saida/pipoca/prompts.tsv
#    - primeiro a model sheet do Aranhudo (02_PERSONAGEM_ARANHUDO.md §4.2), usada como referência em tudo
#    - salvar cada imagem como <PLANO>_<pose>.png (ex.: S02_c.png) numa pasta
#    - o S02 é panorâmico: 2160x1920

# 4) montar o vídeo com as imagens reais
python3 banco_videos/scripts/render_animatic.py banco_videos/saida/pipoca/shotlist.json \
    --imagens minhas_imagens/ --audio musica.mp3 --saida pipoca.mp4

# 5) (opcional) animar cada plano num gerador image-to-video com saida/pipoca/prompts_video.md,
#    respeitando a duração de cada plano, e montar no editor seguindo o roteiro.md
```

## Criar um tema novo
Copie um bloco de `temas.json`, troque os campos `*_PT` e `*_EN` e a paleta, e rode o `gerar_roteiro.py`.
A regra para o tema funcionar: **(1)** os objetos ficam em fila, **(2)** a ameaça passa de um para o
vizinho, **(3)** sair da fila quebra a corrente, e **(4)** o idiota consegue religar a corrente de propósito.

## Validação
O `render_animatic.py` foi testado alimentando-o com os próprios frames do vídeo original nas poses-chave
do banco. O animatic resultante bate com o original com **diferença mediana de 7,4/255 por pixel**: o
timing dos cortes, holds e câmera do banco é fiel ao vídeo. A diferença maior fica no S02, porque lá o
banco pede uma imagem panorâmica.

## Movimento: sempre suave
Regra do time (`banco.json → estilo_movimento`): tudo em curvas e ondas, nunca tranco. O `render_animatic.py` agora faz por padrão:
- fusão de 5 frames entre poses (`--fusao 0` volta à troca seca);
- câmera flutuando em onda (`--flutuar 0` desliga);
- tremor em mola amortecida.

## Observações
- **Música:** a original é uma faixa comercial. Use pela biblioteca de sons da plataforma ou troque por outra
  e ajuste os 5 pontos de sincronia (`banco.json → audio`).
- O plano **S21 (pós-créditos do Aranhudo)** é opcional: `--sem-pos-creditos` remove ele e deixa o loop perfeito.
- Não coloque "Spider-Man" nos prompts. Use a descrição do Aranhudo (há um prompt negativo pronto).

# Modelo dos vídeos longos do Homem-Aranhudo

O episódio 1 ("Viagem ao centro do Homem-Aranhudo") virou o modelo oficial da série. Este arquivo explica o formato e como fazer um episódio novo com o `videos/motor_longo/`.

## O formato
- **Duração:** 16:9, 1920×1080, 24 fps, de 4:30 a 5:30.
- **Estrutura:** documentário de zoom infinito.
  - Abre no quarto do Aranhudo.
  - Cada nível entra por um "portal" do mundo anterior (nariz, umbigo, coxinha, porta...).
  - O contador de zoom fica no canto (×1,0 → ×42 BILHÕES).
- **Dupla:**
  - **Narrador**: documentarista sério e seco.
  - **Aranhudo**: reclama, se ofende e se orgulha das coisas erradas. Aparece numa bolha "AO VIVO" no canto inferior direito.
- **Piadas que voltam:**
  - A tampinha de caneta azul aparece em todo episódio.
  - O narrador corta o Aranhudo com um "[dry]".
  - O episódio anterior é citado no começo.
- **Final com reviravolta:**
  - Ep1: dentro do Aranhudo tem outro Aranhudo.
  - Ep2: o narrador mora na barriga dele.
- **Fecho:** o pedido de inscrição vira piada ("senão eu ligo a fábrica de gases").
- **Movimento:** sempre em curvas e ondas (seno, ease, mola). Nunca tranco.

## Vozes (ElevenLabs, sempre `eleven_v4`, `language_code: pt`)
| Papel | Voz | voice_id |
|---|---|---|
| Narrador | Narrador Aranhudo BR 2 | `LTIXAb1ZQ86NtBNBezuN` |
| Aranhudo | Aranhudo (voz A) | `YbsGzT7Y9yH8kUPHtGfw` |

As tags de emoção vão em inglês no começo da fala: `[dry]`, `[sighs]`, `[whispers]`, `[shocked]`, `[proud]`, `[panicking]`...
O v4 interpreta essas tags em vez de lê-las, e elas também mudam a expressão do personagem no desenho.

## Ritmo: rápido, sem espaço vazio (pedido do time)
O `montar_timeline.py` corta o silêncio do começo e do fim de cada fala e encaixa as falas assim:

| Regra | Valor |
|---|---|
| Entre falas da mesma pessoa | 0,15 s |
| Quando troca quem fala | 0,08 s |
| Primeira fala de um nível | começa 1,4 s depois do início do zoom (o zoom dura 3,6 s) |
| Próximo zoom | começa 0,30 s depois da última fala do nível |

Pausa extra só onde uma piada visual precisa de tempo. Ela vai em `ritmo.pausa_extra` no roteiro, por exemplo `{"pum_1_N": 0.4}`.
O vão médio entre falas fica em torno de 0,3 s.

## Como fazer um episódio novo
```bash
cd banco_videos/videos
mkdir ep03_xxx && cp ep02_barriga/roteiro.json ep03_xxx/   # e reescrever
```

**1) `roteiro.json`**
- `niveis`: cada nível tem `id`, `nome` e `falas` (`[quem, texto]`).
- `eventos`: `[nivel, fala, palavra, nome]` marcam o momento de uma etiqueta ou efeito.
- `ambiente`, `musica` e `efeitos`: o som de cada nível.
- `gerar_sfx` e `gerar_musicas`: sons novos do episódio.
- `abertura`, `cartao` e `sem_pip`: textos de abertura, cartão final e níveis sem a bolha do Aranhudo.

**2) Áudio:**
```bash
python3 motor_longo/gerar_vozes.py ep03_xxx
python3 motor_longo/gerar_audio_extra.py ep03_xxx
python3 motor_longo/montar_timeline.py ep03_xxx        # timeline.json + trilha.wav
```

**3) `mundos.py`:**
- `import motor as M`.
- `MUNDOS = {id: f(ctx, s, nv, prof, u)}`.
- `GEOS = {id: f(s, nv) -> (cx, cy, rx, ry, rot)}`: o portal de cada nível, menos o último.
- Use `M.abrir_portal(...)` no ponto onde o próximo mundo aparece.
- Use `M.etiqueta(...)` com os tempos de `M.EV`.
- Para o Aranhudo, use `M.desenhar_aranhudo(...)` e `M.cenario_quarto(...)`.

**4) Prévias e vídeo:**
```bash
python3 motor_longo/motor.py ep03_xxx --previa 10,60,120 --pasta_previa /tmp/prev
python3 motor_longo/motor.py ep03_xxx --processos 4 --saida ep03_xxx/video.mp4
```

**5) Arquivos grandes:**
- Se o vídeo passar de 100 MB, gere a versão leve para o git: `ffmpeg -i video.mp4 -c:v libx264 -crf 24 -preset slow -c:a copy video_leve.mp4`.
- Ponha o arquivo cheio no `.gitignore`.

**6) Publicação:**
- Faça `thumbnail.png` (1280×720), com Aranhudo em choque, uma lupa mostrando o nível mais absurdo e no máximo 4 palavras grandes.
- Escreva `POSTAGEM.md` com títulos, descrição com capítulos (início de cada zoom), tags e ideias de Shorts.

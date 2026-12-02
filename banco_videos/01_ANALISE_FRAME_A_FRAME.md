# Análise completa: "The Power of Stepping Away" (animação meme, Shorts)

> Referência de estudo. Todos os números abaixo foram **medidos** no arquivo original:
> extração dos 534 frames, diferença entre frames para achar cortes, OpenCV (ORB + RANSAC) para
> movimento de câmera, k-means para paleta, librosa para BPM/batidas e ElevenLabs Scribe para a letra.
> Frames numerados de **#1 a #534** (1-indexado). `t` = segundos. 24 fps → 1 frame = 41,7 ms.

---

## 1. Ficha técnica

| Item | Valor |
|---|---|
| Resolução | 1080 × 1920 (9:16, vertical), pixel quadrado |
| FPS | 24 (constante) |
| Duração | 22,25 s = **534 frames** |
| Codec | H.264 High, yuv420p, BT.709, ~1,8 Mbps |
| Áudio | AAC 44,1 kHz estéreo, **só música** (sem SFX audível, sem diálogo) |
| Planos | **20 planos**, todos em **corte seco** (nenhuma transição, nenhum fade) |
| Duração média por plano | 1,11 s (mais curto 0,25 s / mais longo 4,0 s) |
| Texto na tela | Nenhum (sem legenda, sem título) |
| Animação | Mistura de "on 1s" e "on 2s": **257 de 534 frames são repetidos** (48%). Poses seguradas por até 18 frames (0,75 s) |

---

## 2. A história em uma frase

Uma moça acende uma fila de fósforos; o fogo pula de um pro outro em cadeia. O fósforo
protagonista vê a morte chegando, **ganha braços e pernas e sai da fila**: o fogo para no buraco
que ele deixou e os outros comemoram. Aí um fósforo **idiota** copia o poder dele, vai até o
fósforo em chamas e acende o resto de propósito. O protagonista dá um facepalm.

**Estrutura em 4 atos (serve para qualquer tema):**

| Ato | Tempo | O que acontece | Emoção-alvo |
|---|---|---|---|
| 1. Premissa | 0,00–5,12 s | Antagonista inicia a reação em cadeia | Curiosidade, humor sádico |
| 2. Ameaça | 5,12–9,54 s | Medo coletivo, plano geral do estrago, protagonista percebe | Tensão |
| 3. Herói | 9,54–15,79 s | Ganha o poder, sai da fila, quebra a corrente, é celebrado | Alívio, orgulho |
| 4. Twist | 15,79–22,25 s | Idiota copia o poder e reacende tudo; facepalm | Gargalhada (quebra de expectativa) |

---

## 3. Áudio: letra, batida e sincronia

**Música:** trecho de "Play with Fire" (provavelmente Sam Tinnesz feat. Yacht Money), muito usada em trends.
**Tom dominante:** D / G / F (menor, sombrio). **Andamento:** ~75 BPM detectado (ou 150 em tempo dobrado):
**1 batida = 0,80 s = ~19 frames.**

Batidas (s): 0.10 · 0.83 · 1.63 · 2.46 · 3.23 · 4.00 · 4.83 · 5.63 · 6.46 · 7.20 · **8.03** · 8.83 · 9.66 · 10.46 · 11.26 · 12.03 · 12.86 · 13.63 · 14.46 · 15.26 · 16.06 · 16.83 · 17.66 · **18.46** · 19.26 · 20.03 · 20.86

| Letra (palavra) | Início–fim (s) | O que acontece na imagem | Sincronia |
|---|---|---|---|
| "Light the **match**" | 0.08–1.20 | Moça desce o isqueiro até o 1º fósforo | Corte no fim de "match" (1,125 s) |
| "to **taste**" | 1.28–2.00 | Fósforo A pega fogo (#43 = 1,75 s) | Explosão de fogo em "taste" |
| "the **heat**" | 2.08–2.94 | Isqueiro sai e câmera faz pan (#57 = 2,33 s) | Pan começa em "heat" |
| (pausa) | 2.94–5.36 | Corrente continua: B e C pegam fogo | Ignições em ~3,25 s e ~4,67 s |
| "I've always liked to play with" | 5.36–8.00 | Multidão com medo → plano geral do fogo andando | Corte para plano geral em 6,29 s |
| "**fire**" | 8.00–8.74 | **Corte exato** para o close de horror do protagonista (#193 = 8,00 s) | Frame-perfect |
| [instrumental / drop] | 8.74–13.56 | Determinação → braço → sai correndo → pulo → corrente quebrada | Ação no instrumental |
| "Play with fire" | 13.62–15.16 | Comemoração e close orgulhoso (ironia) | |
| (pausa) | 15.16–18.16 | Aparece o idiota tendo a ideia | Tensão cômica no silêncio vocal |
| "**I've** always liked to play with" | 18.16–20.84 | **Corte exato** para o idiota ganhando o braço (#437 = 18,17 s) | Frame-perfect |
| "**fire**" | 20.84–21.56 | Fogo explode nos outros fósforos (#495–497) | Fogo bate na palavra |
| fim | 21.33–22.25 | Facepalm do protagonista | Último plano sem vocal |

**Curva de volume (RMS):** forte no começo (−9 dB), cai para −22/−25 dB entre 3,5 s e 5 s (respiro), volta
a −10 dB a partir de 8,7 s (drop) e fica constante até o fim. **A narrativa usa o "respiro" para a cadeia
lenta em close e o drop para a ação.**

---

## 4. Estilo visual (para replicar o "look")

### 4.1 Traço
- **Contorno preto grosso e uniforme**: ~9–11 px em close (medido em 1080 px de largura) e ~3–4 px nos planos gerais. A espessura **não** escala com a distância: personagens pequenos ficam com traço proporcionalmente mais grosso.
- Linha levemente "tremida" à mão, cantos arredondados, sem hachura.
- Detalhes internos (veio do palito, sobrancelha, rugas) em linha fina ~3 px.

### 4.2 Cor e sombreamento
- Cor chapada + **gradiente aerógrafo suave** (luz no topo-esquerda, borda mais escura). Sem cel shading duro.
- **Fundo sem detalhe**: parede marrom-escura em degradê vertical com uma "faixa de horizonte" mais escura no meio, mais vinheta.
- Mesa: marrom-malva com 2–4 linhas de rachadura de madeira desenhadas à mão.

### 4.3 Paleta medida (HEX)

| Elemento | HEX |
|---|---|
| Fundo topo | `#452D21` |
| Fundo base / sombras | `#241A16` / `#1A0E0A` |
| Mesa | `#775D52` (luz `#AA7C5D`) |
| Cabeça do fósforo (normal) | `#F5707A` (topo claro `#F8787C`) |
| Cabeça do protagonista em contraluz | `#DF3C6F` (magenta) |
| Palito | `#F3BE7F` → `#F9C685` / `#FAD68E` |
| Fogo: núcleo | `#FED643` / `#FDE947` |
| Fogo: meio | `#FF9B35` / `#FB8730` |
| Fogo: borda | `#FA8C44` / `#F67F5F` |
| Brilho do fogo no fundo | `#9A5B29` → `#8F5628` |
| Cabeça carbonizada | `≈#1A0F05` (preto quente) com olhos e boca `#FDE947` (brilho amarelo) |
| Interior da boca / língua | preto + `#8C7BE0` (lilás) |
| Isqueiro com rosto | `#A571C6` (roxo, degradê até rosa `#F0A0D0`) |
| Pele da moça / mão | `#F4C1A7` |
| Top da moça | `#E1916A` |
| Jeans | `#405EB4` |
| Cabelo | amarelo-pálido `#F6E39A` |

### 4.4 Iluminação
- **O fogo é a fonte de luz da cena.** Planos com fogo são mais claros (luma média 95–115) e os sem fogo ficam escuros (63–86).
- O fogo gera um **halo radial laranja** (glow aditivo) que ilumina a mesa e a parede, e esse halo **anda junto com o fogo** no plano geral (S04).
- No final (S19–S20) o canto superior esquerdo do fundo fica laranja: o incêndio fora de quadro.

### 4.5 Linguagem dos personagens (fósforos)
- Cabeça em forma de "gota/feijão" irregular, palito reto com 1–2 linhas internas de veio.
- **Olhos:** ovais pretos grandes com 1 ou 2 brilhos brancos. O tamanho do brilho comunica emoção: brilho grande e duplo = fofo/emocionado; pupila pequena = horror.
- **Sobrancelhas:** só uma linha curta acima do olho. Faz quase toda a expressão.
- **Boca:** linha simples (neutro), "U" (feliz), trapézio aberto preto com língua lilás (grito), dentes retangulares brancos (raiva ou careta), "o" pequeno (surpresa).
- **Membros:** só aparecem quando ganham o "poder". São estilo *rubber hose* (mangueira de borracha, sem cotovelo), mãos de 4 dedos e pés grandes arredondados.
- **Queimado:** cabeça vira mancha preta irregular com "bolhas" na borda, olhos e boca viram buracos amarelos brilhantes, chama 2–3× maior que a cabeça; depois olhos em "xx" e o palito se **enrola** preto como fósforo queimado de verdade.

### 4.6 Ciclo do fogo
- Chama desenhada à mão em **loop de 12 frames (0,5 s)**: #193 = #205 = #217.
- 3 camadas: núcleo amarelo, meio laranja, borda laranja-avermelhada, com glow.
- **Fogo em primeiro plano** passa por cima do personagem (S05): as línguas de fogo cruzam o rosto e criam profundidade.
- Brasas: pequenas vírgulas laranja subindo (#217–223).

---

## 5. Linguagem de câmera (medida)

| Movimento | Onde | Medida |
|---|---|---|
| **Câmera fixa** (locked-off) | 15 de 20 planos | deslocamento < 1 px/frame |
| **Reenquadramento curto** | S01 #13–16 | ~115 px para o lado em 4 frames (acompanha o braço) |
| **Pan / travelling lateral com ease-in-out** nº 1 | S02 #57–63 (2,33–2,62 s) | 372 px em **7 frames**, perfil de velocidade 20-52-73-80-72-53-22 px/frame (curva em sino = ease-in-out) |
| **Pan lateral com ease-in-out** nº 2 | S02 #80–98 (3,29–4,08 s) | 459 px em **19 frames**, pico de 36 px/frame. Mais lento: "seguindo" o fogo |
| **Push-in lento** | S05 (8,0–9,5 s) | zoom ×1,033 em 1,5 s (+3,3%, quase imperceptível, só gera tensão) |
| **Tremor de impacto** | S05 #216, S08 #279–287 | 10–24 px, decai em 3–4 frames |
| **Tilt acompanhando o pulo** | S19 #471–475 | segue o personagem no ar |
| **Zoom-out rápido de revelação** | S19 #486–488 | escala 0,86 → 0,89 → 0,90 por frame (≈ ×0,63 em 3 frames) + deslocamento, revelando o protagonista em primeiro plano |
| **Câmera "na mão" seguindo a cabeça** | S20 #517–523 | 50–230 px/frame enquanto a cabeça gira (animação em 1s, suave) |

**Ângulos usados:** frontal na altura do personagem (maioria), contra-plongée leve (S03: multidão), plongée 3/4 (planos gerais da mesa: S04, S09, S13, S18) e um **dutch angle** (S16).

**Regra do "plano geral repetido":** o mesmo plano geral da mesa (S09 = S13 = S18) volta 3 vezes como "mapa": o
espectador sempre sabe onde está o fogo, o buraco e quem está se mexendo.

---

## 6. Decupagem plano a plano (frame a frame)

Legenda: **P** = protagonista · **I** = fósforo idiota · **A/B/C** = fósforos em sequência · **ISQ** = isqueiro com rosto.

### S01: Abertura com a antagonista · #1–27 · 0,000–1,083 s · 27 f (1,13 s)
- **Plano:** médio frontal, câmera na altura do peito, leve plongée sobre a mesa. Moça centralizada, topo da cabeça cortado. Mesa ocupa 55% inferior, com **duas fileiras de fósforos em arco** (~16 atrás e ~16 na frente) curvando para a direita.
- **#1–12:** segura o ISQ aceso na altura do ombro (lado esquerdo do quadro). Sorriso doce, olhos grandes com cílios, olhando para a câmera. O ISQ tem olhinhos fofos. Leve "respiração" (desenho em 2s).
- **#13:** *smear* (quadro borrado/esticado): braço desce rápido.
- **#15–17:** ISQ chega no 1º fósforo da fileira da frente. A câmera reenquadra ~115 px acompanhando.
- **#17–27:** hold com micro-tremida. O olhar desce para os fósforos.
- **Cor:** quente, luma 120 (plano mais claro do vídeo). Pele, top laranja e jeans azul são o único contraste frio do vídeo.
- **Áudio:** "Light the match". Corte logo após "match".

### S02: Reação em cadeia em close · #28–123 · 1,125–5,083 s · 96 f (4,0 s)
- **Plano:** close, câmera na altura das cabeças, mesa no terço inferior com horizonte curvo. Preparado como **cenário panorâmico** (a câmera anda ~831 px para a direita ao todo).
- **#28–30:** A (esquerda, rosa-pêssego) e B (direita, cortado) **sorrindo**, sem saber de nada.
- **#31–35:** a mão entra pelo canto superior direito com o ISQ (olho arregalado). Chama acesa em #33.
- **#37–39:** ISQ encosta a chama na cabeça de A. A ainda sorri.
- **#41:** **antecipação de dor**: A se curva para trás (palito em arco), olhos fechados apertados, boca de careta com dente. 2 frames.
- **#43:** **EXPLOSÃO**: A vira cabeça carbonizada preta com olhos e boca amarelos (grito "O"), chama enorme. ISQ fica chocado (olhos brancos em linha).
- **#47–55:** ISQ **ri maníaco** (boca aberta, olhos tortos): é o vilão.
- **#57:** ISQ sai por cima e revela B sorrindo. **Pan 1** começa (ease-in-out, 7 f).
- **#61–71:** B sorri inocente, com o fogo de A na borda esquerda.
- **#73–77:** A morre: olhos "xx", cabeça murcha, palito se retorcendo. B ainda sorri.
- **#79:** B pega fogo, com a mesma antecipação de A (careta, corpo arqueado).
- **#81:** B explode carbonizado, chama grande. **Pan 2** (19 f, mais lento) revela C.
- **#85–97:** C aparece **com medo**: sobrancelhas para cima, boca aberta trêmula com dentinhos. B grita.
- **#99–111:** B "morre": cara triste caída, depois "xx".
- **#113:** C pega fogo (careta). **#115:** C carbonizado. Hold até #123.
- **Ritmo da cadeia:** A pega fogo em #41, B em #79 (+38 f = 1,58 s), C em #113 (+34 f = 1,42 s). **A cadeia acelera.**
- **Ciclo por fósforo:** sorriso (≥12 f) → careta de antecipação (2 f) → explosão carbonizada (hold 8–12 f) → cara triste (4 f) → "xx" e se enrola.

### S03: Medo coletivo · #124–151 · 5,125–6,250 s · 28 f (1,17 s)
- **Plano:** médio em contra-plongée leve, fósforos amontoados em 2 fileiras (bem juntos, sobrepostos). Câmera fixa.
- **Expressões variadas** (cada um com uma): dentes cerrados de pavor (frente-esquerda), olhos arregalados, boca aberta lilás, olhar de lado, testa franzida.
- Micro-animação: olhos e bocas trocam em 2s, sem mover o corpo.
- Luz laranja vindo da esquerda (o fogo está fora de quadro).

### S04: Plano geral do estrago · #152–192 · 6,292–7,958 s · 41 f (1,71 s)
- **Plano:** geral em plongée 3/4 da borda redonda da mesa, com as duas fileiras em arco. Câmera fixa.
- O fogo anda pela fileira da frente da esquerda para a direita: **um fósforo a cada ~12 frames (0,5 s)**. Ciclo: brilho → chama com cara vermelha gritando → carbonizado → cai e se enrola em "toco" preto.
- **Iluminação dinâmica:** halo laranja na mesa acompanha o fósforo que está queimando.
- Os da fila de trás ficam com expressão de medo fixa.

### S05: O protagonista percebe · #193–229 · 8,000–9,542 s · 37 f (1,54 s)
- **Corte exato na palavra "fire".**
- **Plano:** close frontal de P, cabeça ocupando ~45% da largura, um pouco à direita.
- **Fogo em primeiro plano** (loop de 12 f) subindo pela esquerda e cruzando o rosto.
- **#193–216 (24 f): HORROR.** Olhos enormes com brilho pequeno, sobrancelhas arqueadas de preocupação, boca trapézio enorme com língua lilás.
- **Câmera:** push-in lento (+3,3%) e tremor em #216.
- **#217:** última língua de fogo passa, brasas sobem. **Virada de expressão em 1 frame.**
- **#219–229 (11 f hold): DETERMINAÇÃO.** Sobrancelhas em "V", pálpebra superior baixa, boca fechada num pequeno "n". Sem som de efeito: o drop da música faz o papel.

### S06: Ganha o poder · #230–243 · 9,583–10,125 s · 14 f (0,58 s)
- **Plano:** médio lateral do corpo de P (palito na borda esquerda, cabeça cortada no topo). Fundo vazio. Câmera fixa.
- **#231–233:** um **calombo** cresce na lateral do palito (o braço "brotando").
- **#235:** o braço estica na horizontal com a mão aberta (gesto de "pare").
- **#239–243:** a mão gira um pouco e aparecem **3 risquinhos de vibração** acima dela, sinal de "funcionou!".

### S07: A fuga · #244–278 · 10,167–11,583 s · 35 f (1,46 s)
- **Plano:** médio frontal na altura dos fósforos. P no centro, já com **braços e pernas de borracha**. Vizinho E (esquerda, neutro preocupado) e D (direita, neutro). Câmera fixa.
- **#245–253:** P empurra a cara de D com a mão, boca aberta falando.
- **#255:** o fogo chega em E pela esquerda. P recua com cara de "—_—".
- **#257–267:** E queimando e gritando. P em pânico: sobrancelhas para cima, boca pequena aberta, braços abertos com dedos espalhados.
- **#269:** **antecipação**: P se curva em "C" para trás e aperta os olhos.
- **#271–273:** agacha com punhos fechados e cara de raiva com dentes cerrados.
- **#275:** **impulso**: estica para a frente e para a câmera, cara de raiva enorme, **linhas de velocidade e poeira** no pé.
- **#277:** P sai correndo na direção da câmera, pernas chutando.

### S08: Aterrissagem · #279–296 · 11,625–12,333 s · 18 f (0,75 s)
- **Plano:** médio de uma área vazia da mesa.
- **#279–281:** pernas e corpo entram em *smear* esticado pelo canto superior esquerdo.
- **#283–285:** **aterrissagem agachada**: cabeça para baixo, olhos apertados, braços para cima, joelhos dobrados (squash). Tremor de câmera de 10 px.
- **#287:** levanta. **#289–291:** de pé, olha para a direita com boca aberta ("ufa!").
- **#293:** vira a cabeça para trás com careta de raiva. **#295:** "oh?" neutro.

### S09: O resultado (mapa) · #297–313 · 12,375–13,000 s · 17 f (0,71 s)
- **Plano geral** em plongée com a mesa na diagonal (linha de fuga do canto superior esquerdo para o inferior direito).
- Inferior esquerdo: tocos queimados e enrolados. No buraco: o **último fósforo ainda queimando**. Logo abaixo, **P de pé fora da fila**. A fileira da frente continua intacta para a direita.
- Câmera fixa. Leitura imediata: **o fogo não tem para onde ir.**

### S10: Silhueta do herói · #314–337 · 13,083–14,000 s · 24 f (1,0 s)
- **Plano:** médio, P em perfil 3/4 de costas, grande no centro. A cabeça fica **magenta escuro `#DF3C6F`** (contraluz, efeito de silhueta heroica).
- Esquerda ao fundo: mortos com "xx" soltando **fumaça ondulada**. Direita: sobreviventes **comemorando** (sorrisos, bocas abertas).
- P pisca e o olho vira para a direita. A cabeça gira levemente para o perfil (#323–325).

### S11: Os salvos · #338–355 · 14,042–14,750 s · 18 f (0,75 s)
- **Plano:** close tipo "por cima do ombro": a cabeça de P enorme em perfil, cortada à esquerda, e os sobreviventes vibrando à direita (bocas abrindo e fechando, pulinhos, animados em 2s).

### S12: Orgulho · #356–379 · 14,792–15,792 s · 24 f (1,0 s)
- **Plano:** close frontal centralizado, fundo com a faixa de horizonte escura.
- **#357–361:** surpresa, boca "o" lilás, olhos brilhantes com 2 brilhos.
- **#363:** convencido: pálpebras a meio mastro, boca pequena.
- **#365:** olhos fechados em arco e sorriso pequeno: orgulho.
- **#367–379 (hold 12 f):** olhos abertos marejados com brilho grande, sobrancelhas "emocionadas", sorriso. Efeito "aww".
- Leve squash & stretch na cabeça (escala 0,97 → 1,01).

### S13: Mapa, com algo mexendo · #380–393 · 15,833–16,375 s · 14 f (0,58 s)
- Mesmo plano geral de S09. Na fileira de trás, **um fósforo (I) se contorce** (#385–389) e solta **risquinhos amarelos de "!"** (#389–391). O olho do espectador vai direto nele porque é o único movimento.

### S14: O idiota tem uma ideia · #394–417 · 16,417–17,375 s · 24 f (1,0 s)
- **Plano:** médio da fileira de trás em diagonal. Câmera fixa.
- **#397–401:** I se inclina para o lado, sorrateiro, com **sorriso malandro de dentes**.
- **#403–415:** I estica para cima, empolgado, boca aberta, e **3 traços amarelos** de "tive uma ideia" piscam em volta da cabeça. Os vizinhos ficam desconfiados.

### S15: Reação dos vizinhos 1 · #418–423 · 17,417–17,625 s · 6 f (0,25 s)
- Close de 2–3 cabeças; uma olha de lado, desconfiada (sobrancelha baixa, boca torta). **É o plano mais curto do vídeo: um "flash".**

### S16: Reação dos vizinhos 2 · #424–436 · 17,667–18,125 s · 13 f (0,54 s)
- Close inclinado (**dutch angle**) de 3 cabeças preocupadas: boca de "ué" lilás, olhar para I. Câmera sobe ~50 px.

### S17: O idiota copia o poder · #437–449 · 18,167–18,708 s · 13 f (0,54 s)
- **Corte exato em "I've".**
- **Espelho de S06:** calombo (#439), braço com **punho fechado** (#441), mão aberta (#443) e risquinhos de vibração (#447–449). Mesmo enquadramento, mesmo timing: a **repetição** é a piada.

### S18: Mapa: ele vai até o fogo · #450–470 · 18,750–19,583 s · 21 f (0,88 s)
- Mesmo plano geral. I **desce da fileira de trás andando** pela mesa (#451–463) e **para ao lado do fósforo em chamas** no buraco (#465–467).

### S19: O desastre · #471–512 · 19,625–21,333 s · 42 f (1,75 s)
- **#471–473:** I **pula de alegria** (punho para cima, pernas dobradas no ar) ao lado do fósforo morto em chamas ("xx"). Vizinho à direita grita.
- **#474–475:** I agarra o fósforo em chamas.
- **#476–485:** câmera mais próxima. I agachado com pernas em mola, **sorriso maligno de olhos fechados** e dentes. Vizinho atrás em pânico.
- **#486–488:** **zoom-out rápido** (3 frames) que **revela P em primeiro plano** à esquerda, de perfil, **gritando** (boca lilás enorme).
- **#489–493:** I segura o fósforo em chamas como tocha e encosta nos vizinhos, **fazendo joinha** com a outra mão.
- **#495–497:** os vizinhos **pegam fogo** (2 cabeças carbonizadas: uma sorrindo de dentes, outra triste), com um muro de chamas e o fundo ficando laranja. Bate com "fire" (20,84 s).
- **#497–512:** hold com o fogo em loop.

### S20: Facepalm · #513–534 · 21,375–22,250 s · 22 f (0,92 s)
- **Plano:** close de P em 3/4, um pouco de baixo, corpo inclinado. Fundo com **glow laranja** no canto superior esquerdo (o incêndio).
- **#513–517:** raiva contida: olhos franzidos, dentes cerrados retangulares.
- **#519–521:** os olhos abrem de fúria, os dentes ficam maiores e a mão começa a subir.
- **#523:** olhos semicerrados, cabeça inclinando.
- **#525–534 (hold 10 f):** **FACEPALM**: mão na cara, olhos fechados, careta de dentes. Fim seco, sem fade.
- Animação em 1s (suave). A câmera acompanha o giro da cabeça.

---

## 7. Biblioteca de expressões encontradas

| Código | Expressão | Olhos | Sobrancelha | Boca | Onde |
|---|---|---|---|---|---|
| E01 | Inocente feliz | ovais, 2 brilhos | nenhuma | "U" | S02 A/B |
| E02 | Antecipação de dor | fechados apertados (><) | franzida | careta com dente | S02 #41, #79 |
| E03 | Carbonizado gritando | buracos amarelos | nenhuma | buraco amarelo "O" | S02, S04, S19 |
| E04 | Morto | "xx" | nenhuma | linha caída | S02, S10 |
| E05 | Medo | ovais, brilho pequeno | arqueadas para cima | aberta trêmula com dentinhos | S02 C, S03 |
| E06 | Horror | enormes, pupila mínima | arqueadas | trapézio enorme + língua lilás | S05 |
| E07 | Determinação | semicerrados | "V" | "n" pequeno | S05 #219 |
| E08 | Pânico | ovais | para cima | "o" lilás | S07 |
| E09 | Raiva / esforço | ovais | "V" forte | dentes cerrados | S07, S20 |
| E10 | Surpresa | 2 brilhos grandes | levantadas | "o" lilás | S12 |
| E11 | Convencido | meia pálpebra | retas | ponto | S12 #363 |
| E12 | Orgulho | fechados em arco | — | sorriso curto | S12 #365 |
| E13 | Emocionado "aww" | marejados, brilho grande | tristes-felizes | sorriso | S12 #367+ |
| E14 | Malandro | estreitos | uma levantada | sorriso de dentes | S14 |
| E15 | Ideia | arregalados | levantadas | aberta + traços amarelos | S14 |
| E16 | Desconfiado | olhar de lado | baixa | torta | S15 |
| E17 | Maligno feliz | fechados em "^^" | — | sorrisão de dentes | S19 |
| E18 | Grito em perfil | 1 olho | — | enorme lilás | S19 P |
| E19 | Facepalm | fechados (mão) | — | dentes cerrados | S20 |
| E20 | Isqueiro maníaco | tortos, um maior | — | gargalhada aberta | S02 #47 |

---

## 8. Técnicas de animação identificadas

1. **Antecipação → ação → hold:** toda ação grande tem 1–2 frames de antecipação (corpo arqueado para trás, olhos fechados) e termina numa pose segurada por 8–18 frames para leitura.
2. **Smear frames:** quadros únicos borrados/esticados nas ações rápidas (#13 braço da moça, #279 pulo de P).
3. **Squash & stretch:** palitos se curvam em arco (dor, impulso) e a cabeça achata na aterrissagem e no orgulho.
4. **Animação em 2s** nas cenas de diálogo e reação; **em 1s** nas ações rápidas e no facepalm final.
5. **Loops:** fogo em 12 frames, multidão em 2s alternando 2 desenhos.
6. **Símbolos gráficos de mangá/cartoon:** risquinhos de vibração (poder), traços amarelos (ideia), linhas de velocidade + poeira (impulso), fumaça ondulada (mortos), brasas.
7. **Repetição como piada:** S17 copia S06 quadro a quadro; o idiota usa o mesmo poder do herói.
8. **Plano-mapa recorrente:** o mesmo plano geral volta 3× (S09, S13, S18).
9. **Corte na palavra:** cortes e explosões batem em sílabas da letra ("match", "taste", "fire", "I've", "fire").
10. **Luz narrativa:** a cor do fundo diz onde está o perigo (laranja = fogo perto, marrom = seguro).
11. **Contraluz heroico:** a cabeça do herói fica escura/magenta quando ele é "o salvador" (S10).
12. **Fogo em primeiro plano:** camada de efeito na frente do personagem para dar profundidade e ameaça.

---

## 9. Por que viraliza (fórmula)

- **Gancho no frame 1:** já começa com a ferramenta acesa e a fileira pronta. A premissa é entendida em menos de 1 s, sem texto.
- **Moral clara** ("afaste-se do que te destrói") **sabotada** por um personagem burro, um twist que vira meme.
- **22 s** com **final seco**: o facepalm fecha e o vídeo recomeça no loop sem a pessoa perceber.
- **Zero diálogo:** funciona em qualquer idioma.
- **Música de trend** com letra que **descreve** a ação ("light the match", "play with fire").

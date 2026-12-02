# Personagem fixo: **ARANHUDO** (paródia feia do Homem-Aranha)

> Nome provisório; troque à vontade (`banco.json → personagem.nome`).
> **Função em todos os vídeos:** é o **ANTAGONISTA**, no lugar da moça. Ele começa a reação em cadeia.
> É um herói de fantasia caseira, fora de forma e convencido. A graça é ele ser um "Homem-Aranha de
> Shopee": **a mesma roupa vermelha com uma aranha desenhada**, só que tudo errado.

---

## 1. Design (bíblia visual)

| Parte | Descrição | Cor |
|---|---|---|
| **Roupa** | Macacão vermelho inteiro, **desbotado e amassado**, frouxo nos joelhos e cotovelos, apertado na barriga | `#D7262E` (sombra `#9E1A22`, desbotado `#E8565B`) |
| **Aranha no peito** | **Desenhada à mão com canetão preto**, torta e fora do centro (mais para a esquerda). Corpo oval, **8 patas de tamanhos diferentes** (uma bem mais curta) e 2 escorridos de tinta | `#111111` |
| **"Teia"** | Linhas de teia desenhadas à mão **só no braço direito**, e elas **param pela metade**, como se ele tivesse desistido | `#111111`, traço fino |
| **Máscara** | Vermelha, de tecido mole, enrugada no pescoço, com o **nariz batatudo marcado** no pano | `#D7262E` |
| **Olhos da máscara** | Duas lentes brancas **desiguais**: a esquerda grande e redonda, a direita pequena e caída. Contorno preto grosso e irregular. **As lentes mudam de forma para fazer expressão** (como os olhos dos fósforos) | branco `#FFFFFF`, contorno `#111111` |
| **Boca** | **Buraco recortado com tesoura** na máscara: aparece o queixo com barba por fazer e dentes tortos com uma janelinha | pele `#F4C1A7`, barba `#8A6A5A` |
| **Corpo** | Formato de pera: ombros estreitos, **barriga de chopp**, braços finos de macarrão, joelhos ossudos | — |
| **Detalhes "feios"** | Remendo de **fita silver tape** no joelho esquerdo; a barriga escapa um pouco entre a roupa e o cinto; **pochete** bege na cintura (onde guarda o isqueiro) | silver `#B8B8B8`, pochete `#C9A47A` |
| **Pés** | **Chinelo de dedo** azul gasto por cima da roupa | `#3D6FD0` |
| **Mão / luva** | Luva vermelha com **o dedão furado** (o dedão de pele aparece) | `#D7262E` + `#F4C1A7` |
| **Traço** | **Igual ao do vídeo**: contorno preto grosso (9–11 px em close a 1080 px), gradiente aerógrafo suave, sem textura realista | — |

**Silhueta-teste:** de sombra preta, ele tem que ser reconhecível pela **barriga + máscara + chinelo**.

### Personalidade
- Se acha o máximo. Faz pose de herói em momentos ridículos.
- É **sádico de um jeito infantil**: acha graça na destruição, ri com a língua para fora.
- Nunca fala. Toda a comunicação é pela expressão das lentes, pela boca e pelos gestos.
- Bordão visual: **joinha + piscadinha** (a lente pequena fecha).

---

## 2. Folha de expressões (para gerar referências)

| Código | Expressão | Lentes | Boca (buraco) | Corpo |
|---|---|---|---|---|
| A01 | Sorriso convencido (abertura) | grande normal, pequena meio fechada | sorriso torto com janelinha | segura a ferramenta na altura do ombro, mindinho levantado |
| A02 | Concentrado sapeca | as duas estreitas | língua para fora no canto | inclinado para a mesa |
| A03 | Gargalhada maligna | grande arregalada, pequena fechada | aberta, dentes tortos | barriga balançando |
| A04 | Susto | as duas redondas e enormes | "O" | ombros sobem |
| A05 | Tédio | as duas em meia-lua para baixo | linha reta | apoiado na mesa |
| A06 | Joinha + piscadinha (bordão) | pequena fechada | sorriso | dedão furado para cima |

---

## 3. Mapeamento: moça → Aranhudo (plano a plano)

| Plano original | Moça fazia | Aranhudo faz |
|---|---|---|
| S01 #1–12 | Segura o isqueiro aceso no ombro, sorriso doce | **A01**: segura a ferramenta com rosto no ombro, mindinho levantado, sorriso torto com a janelinha à mostra, barriga escapando |
| S01 #13 | Smear do braço descendo | Smear do braço de macarrão (o braço estica 1,5×) |
| S01 #15–27 | Encosta no 1º fósforo, olhar desce | **A02**: língua para fora, lentes estreitas, se inclina e a barriga encosta na mesa |
| S02 #31–55 | Só a mão entra em quadro | **Luva vermelha com o dedão furado** entra pelo canto superior direito |
| (opcional) S20+ | — | **Cena pós-créditos de 12 f**: Aranhudo aparece no canto fazendo **A06** (joinha + piscadinha). Ótimo para criar série/marca |

---

## 4. Prompts prontos

### 4.1 Estilo base (colar em TODOS os prompts de imagem)
```
2D cartoon meme animation frame, vertical 9:16, thick uniform black outlines, flat colors with soft airbrushed gradient shading, simple rounded shapes, big glossy black oval eyes with white highlights, single-line eyebrows, dark warm brown background gradient (#452D21 to #241A16) with soft vignette, warm orange glow lighting, minimal background detail, no text, no watermark
```

### 4.2 Aranhudo: model sheet / referência
```
character model sheet, front view, 3/4 view and side view, of ARANHUDO: an ugly out-of-shape parody superhero in a cheap homemade red costume, faded wrinkled red bodysuit (#D7262E) baggy at the knees and elbows, beer belly stretching the fabric, narrow shoulders, skinny noodle arms, knobby knees, a crude black spider hand-drawn with marker on the chest, off-center, with uneven wobbly legs of different lengths and ink drips, half-finished hand-drawn web lines only on the right arm that stop midway, saggy red fabric mask wrinkled at the neck with a bulbous nose shape, two mismatched white eye lenses (left big and round, right small and droopy) with thick uneven black borders, a crudely scissor-cut mouth hole showing a stubbly chin and crooked teeth with a gap, gray duct tape patch on the left knee, beige fanny pack, worn blue flip-flops over the suit, red glove with the thumb poking through a hole, smug proud pose, + [ESTILO BASE]
```

### 4.3 Negativo (para modelos que aceitam)
```
official Marvel design, Spider-Man logo, blue suit panels, muscular body, realistic, 3D render, photorealistic, anime, text, watermark, extra fingers
```

### 4.4 Dicas de consistência
1. Gere **uma** model sheet boa, salve como `ref_aranhudo.png` e use **sempre** como imagem de referência (character reference, image prompt ou "ingredients").
2. Repita **sempre** os 5 traços-âncora: *barriga de chopp, aranha torta desenhada à mão, lentes desiguais, boca recortada com dentes tortos, chinelo azul*.
3. Em vídeo (image-to-video), descreva **só o movimento** e mantenha a aparência pela imagem inicial.
4. Evite "Spider-Man" no prompt (alguns geradores bloqueiam ou puxam o design oficial). Use as descrições acima.

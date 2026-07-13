# Biblioteca de prompts

Os prompts das seções 1 e 2 já estão embutidos no `novo_video.py` — estão
aqui para você entender, ajustar e usar manualmente quando quiser (por
exemplo, colando direto no Gemini ou em outra IA).

---

## 1. Prompt de roteiro (usado pelo script)

O prompt vive no `novo_video.py` (`gerar_roteiro`). Registro do canal:
**histórias da Bíblia e ensinamentos de Jesus**, em linguagem SIMPLES,
REVERENTE e esperançosa, fiel à Escritura, com um GANCHO forte na 1ª
frase e uma VIRADA que revela o coração de Deus. Curto: 90-140 palavras
(30-60s). Sem jargão de autoajuda/"nova era", sem pregação dura. Cada
vídeo sorteia uma HISTÓRIA/LENTE (a passagem por onde entrar) e uma
ESTRUTURA (história+lição / versículo que abre / a pergunta do coração /
o que Jesus fez / convite e oração).

## 1.1. Repertório rotativo (variedade automática)

Para os vídeos não saírem parecidos, o `novo_video.py` sorteia a cada
vídeo (de forma estável por tema):

- **Roteiro:** uma *história/lente* (a passagem bíblica por onde entrar:
  a tempestade acalmada, o filho pródigo, o bom pastor, a mulher no
  poço, a cruz, o túmulo vazio…) e um *formato* (história+lição,
  versículo que abre, a pergunta do coração, o que Jesus fez, convite e
  oração). As *ideias-fonte* vêm de **temas da fé diferentes**
  (`IDEIAS_POR_TEMA`: fé, graça, perdão, esperança, amor de Deus,
  provação, humildade, oração, salvação, gratidão, serviço) — cada vídeo
  puxa 1 ideia de **3 temas distintos**. E a *virada* (a frase-chave que
  toca o coração) é sorteada de um banco rotativo (`VIRADAS_MODELO`),
  para não repetir de vídeo pra vídeo. Bancos: `ABORDAGENS`,
  `ESTRUTURAS`, `IDEIAS_POR_TEMA`, `VIRADAS_MODELO` no topo do
  `novo_video.py` — acrescente itens à vontade, o sorteio usa todos.
- **Imagens:** cada vídeo sorteia **um olhar de um mestre da pintura
  sacra** (`REFERENCIAS_ARTISTICAS` — Carl Bloch, James Tissot,
  Rembrandt, Caravaggio, Murillo, Doré…) que dá a luz/composição daquele
  vídeo, mais alguns *planos* (`PLANOS_EMOTIVOS` — rosto sereno de Jesus,
  cura, oração, perdão, multidão ouvindo), 1-2 *animais bíblicos*
  (`ANIMAIS` — cordeiro, ovelhas, pomba, jumento), um leque de *cenários*
  da Terra Santa (`CENARIOS_VISUAIS` — Galileia, Jerusalém, deserto,
  oliveiras) e de *climas/luz divina* (`MOMENTOS_VISUAIS`), um diferente
  por cena. A regra é **MESCLA** (cenas de perto e emoção sagrada +
  planos abertos reverentes + símbolos + animais), alternando sem nenhum
  dominar — e **NUNCA caveiras/esqueletos**.

Para dar MAIS repertório, é só engordar essas listas (quanto mais itens,
mais variados os vídeos). A saída do script mostra a lente sorteada.

## 2. Estilos visuais (escolha com `--estilo`)

Todas as imagens de um vídeo usam o mesmo "DNA visual". Para mudar em
definitivo, edite o dicionário `ESTILOS` no topo do `novo_video.py`.

**`biblico` (padrão — arte sacra clássica das histórias de Jesus):**

```
Classical sacred oil painting of a biblical scene from the life of Jesus
Christ, in the reverent style of Carl Bloch, James Tissot and Rembrandt.
Rich warm earthy palette, glowing golden divine light, soft volumetric
rays, deep tender shadows. People in ancient Middle-Eastern robes in the
Holy Land (Galilee, Jerusalem, desert, olive groves). Faces and hands
painted with dignity and gentleness. Absolutely no text, no letters, no
writing, no watermark, no logos.
```

O estilo fixa só o "DNA" (óleo sacro, paleta, luz divina, Terra Santa).
O enquadramento e QUEM aparece variam cena a cena numa **mescla**: o
rosto sereno de Jesus e cenas de perto (cura, oração, perdão, multidão
ouvindo) somados a planos abertos reverentes, símbolos (pães e peixes,
a pedra do túmulo, um raio de luz) e animais bíblicos — com um toque da
luz/composição do mestre sorteado para aquele vídeo. **NUNCA caveiras ou
esqueletos** (é canal de fé e luz). **NUNCA texto dentro da imagem** (a
IA escreve letras tortas — por isso o estilo pede "Absolutely no text").

**`mistico` (alternativo — ilustração etérea):**

```
Ethereal spiritual digital illustration. Deep midnight blue and warm golden
light palette, soft volumetric glow, floating light particles, subtle
sacred geometry. A silhouetted human figure (face never visible) in a vast
mystical landscape. Painterly, cinematic, serene. No text, no watermark,
no logos.
```

## 3. Animação

Não há mais etapa de animação manual: o **Remotion** anima tudo na
montagem (movimento de câmera lento alternando a cada cena + legendas
palavra a palavra + música). Ajustes visuais: `remotion/src/theme.ts`
(cores, fonte, posição da legenda) e `remotion/src/SceneLayer.tsx`
(intensidade do movimento de câmera).

## 4. Música (trilha do canal)

**VARIAR as trilhas (recomendado):** coloque VÁRIAS músicas na pasta
`assets/trilhas/` — cada vídeo escolhe uma diferente sozinho (escolha
fixa por vídeo, então o mesmo vídeo sempre usa a mesma). Duas formas de
encher essa pasta:

- **Grátis:** baixe faixas "Meditation"/"Calm piano" na Biblioteca de
  Áudio do YouTube (studio.youtube.com) ou no Pixabay Music e jogue os
  arquivos em `assets/trilhas/`.
- **Gerar com IA (ElevenLabs):** `python3 criar_trilha.py --varias` cria
  um repertório de 6 climas sacros (piano, cordas, violão, coro, harpa,
  órgão) em `assets/trilhas/`. Custo ~US$ 0,15/min por trilha.

Ordem que a montagem segue: (1) áudio na pasta do próprio vídeo; senão
(2) uma trilha sorteada de `assets/trilhas/`; senão (3) a única
`assets/musica.mp3`.

**Trilha única (mais simples):** `python3 criar_trilha.py` gera uma só em
`assets/musica.mp3`, usada em todos. `--refazer` troca; `--segundos 120`
faz mais longa. Ajuste os prompts (`PROMPT_TRILHA`/`CLIMAS`) para outro
clima.

## 5. Thumbnails

O `PUBLICAR.md` de cada vídeo já sai com 5 prompts de thumbnail gerados
para aquele tema — de cena **limpa e emocional, SEM texto** (a IA erra
as letras). Gere em https://pollinations.ai (grátis, sem conta) em
**9:16** ou **16:9**, escolha a mais forte e **escreva a frase-gancho
por cima no Canva** (letra grande, alto contraste). Assim a imagem sai
bonita e o texto sai perfeito.

## 6. Capa/avatar do canal

Não precisa de prompt manual: rode `python3 criar_identidade.py` — ele
gera `assets/avatar.png` e `assets/capa-youtube.png` no DNA do canal
(sem texto) e grava a vinheta falada. Nome/@/frase ficam no `canal.json`.

---

## 30 temas para começar (histórias e ensinamentos de Jesus)

Temas bíblicos, diretos e cheios de esperança. São títulos: você pode
passar como o `"tema"` do `novo_video.py`. (O banco completo com 100
temas está no `TEMAS.md`.)

### Histórias e milagres de Jesus
1. Jesus acalma a tempestade no mar da Galileia
2. Pedro anda sobre as águas e Jesus o segura
3. A multiplicação dos pães e dos peixes
4. Jesus cura o cego de nascença
5. A ressurreição de Lázaro
6. Jesus e a mulher samaritana no poço
7. Zaqueu desce da árvore para receber Jesus
8. Jesus lava os pés dos discípulos
9. A mulher pega em adultério e a graça de Jesus
10. A manhã do domingo e o túmulo vazio

### Parábolas de Jesus
11. A parábola do filho pródigo
12. A parábola do bom samaritano
13. A ovelha perdida e o pastor que a busca
14. A parábola do semeador
15. A parábola dos talentos
16. O bom pastor conhece as suas ovelhas
17. A casa construída sobre a rocha
18. A parábola do grão de mostarda
19. O fariseu e o publicano no templo
20. O servo que não quis perdoar

### Fé, graça e esperança
21. A fé do tamanho de um grão de mostarda
22. Não tenha medo, apenas creia
23. Deus caminha com você no vale mais escuro
24. A graça alcança quem se sente indigno
25. O caminho de volta para casa é mais curto do que você pensa
26. Nada pode te separar do amor de Deus
27. Perdoar setenta vezes sete
28. Deus te amou primeiro
29. A esperança que não decepciona
30. Deus está escrevendo o seu recomeço

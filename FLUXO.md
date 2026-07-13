# Fluxo de trabalho — do tema ao vídeo postado

O fluxo segue o método "locução primeiro, cena depois": as cenas nascem
das **pausas naturais da voz**, e é isso que cria o ritmo que segura o
espectador. Quase tudo é automático — o ElevenLabs devolve o áudio com o
timestamp de cada palavra, então cortes e legendas saem calculados, e o
**Remotion** anima e monta o vídeo final sozinho (sem Flow, sem CapCut).

O estilo é **arte sacra clássica** (Carl Bloch, Tissot, Rembrandt,
Doré): pintura a óleo reverente das cenas bíblicas, luz dourada e divina,
cenário da Terra Santa — e legenda grande em português no meio da tela.
Sem caveiras, sem texto dentro das imagens.

```mermaid
flowchart TD
    A["1. ROTEIRO<br>Groq escreve a história bíblica<br>+ título, hashtags, thumbnails"] --> B["2. LOCUÇÃO + TIMESTAMPS<br>ElevenLabs gera o áudio já<br>com o tempo de cada palavra"]
    B --> C["3. CORTES AUTOMÁTICOS<br>o script divide em cenas<br>nas pausas + gera legendas"]
    C --> D["4. PROMPTS POR CENA<br>Groq cria o prompt de imagem<br>+ a frase do céu de cada cena"]
    D --> E["5. IMAGENS<br>Pollinations.ai pinta as cenas<br>com o timestamp no nome"]
    E --> E2["5½. ANIMAR QUADROS (opcional)<br>animar_cenas.py: prompts de movimento<br>+ apps grátis (Kling/Hailuo/Luma)"]
    E2 --> F["6. MONTAGEM (REMOTION)<br>anima as imagens + legendas<br>palavra a palavra + música → final.mp4"]
    F --> G["7. POSTAGEM<br>TikTok · Reels ·<br>Facebook · YouTube"]
```

**Etapas 1 a 5:** um comando (`novo_video.py`).
**Etapa 6:** um comando (`montar_remotion.sh`).
**Etapa 7:** manual (a automação da postagem fica para uma próxima fase).

---

## Etapas 1-5 — Geração (automática)

```bash
python3 novo_video.py "O que é a Sombra, segundo Jung"
```

O que acontece por dentro:

1. **Roteiro:** o Groq escreve a locução em estilo de **poesia falada**
   — frases curtas, reticências e vírgulas marcando as pausas e
   respirações (é essa pontuação que faz a voz soar humana). Junto vêm
   título, descrição, hashtags e 5 prompts de thumbnail.
2. **Locução com timestamps:** o ElevenLabs narra com ajuste expressivo
   (calibrado para leitura calma e sentida) e devolve o instante exato de
   cada caractere falado.
3. **Cortes de cena:** o script agrupa as frases em cenas de ~4s (curto)
   ou ~8s (longo). Cada corte cai numa pausa da voz — nunca no meio de
   uma frase. As legendas `.srt` saem de graça no processo.
4. **Prompts por cena:** para cada cena, o Groq cria o prompt da imagem
   (mesmo personagem e mesmo mundo do início ao fim) e a **frase do céu**
   — aquela frasezinha manuscrita em inglês que aparece na paisagem.
5. **Imagens:** o Pollinations.ai pinta cada cena no estilo de arte sacra. O nome
   do arquivo já diz onde ela entra: `cena-07-0m32s.png` = cena 7, aos 32s.

5½. **Animar quadros (opcional):** `python3 animar_cenas.py pasta --abrir`
   cria o ANIMAR.md com um prompt de movimento por cena; você anima nos
   apps de créditos grátis (Kling/Hailuo/Luma) e salva os clipes em
   `cenas/` com o nome indicado — a montagem usa os clipes sozinha.

Sai tudo numa pasta em `videos/`: `roteiro.md` (com o mapa de cenas),
`locucao.mp3`, `legendas.srt`, `cenas/*.png` e `PUBLICAR.md`.

> **Revisar antes de gastar áudio:** rode com `--so-roteiro`, leia a
> locução, ajuste se quiser (no campo `"locucao"` do `roteiro.json`) e
> rode de novo sem a opção. O script continua de onde parou.
>
> **Imagem veio ruim?** Apague só aquele arquivo `.png` e rode o comando
> de novo — ele regenera apenas o que falta.

## Etapa 6 — Montagem e animação com Remotion (automática)

```bash
./montar_remotion.sh 2026-07-09-nome-da-pasta
```

O Remotion faz a animação e a montagem de uma vez:

- corta cada cena no timestamp exato da locução;
- anima as imagens com movimento de câmera lento (aproxima, afasta,
  desliza — alternando a cada cena para o vídeo respirar);
- sincroniza **legendas palavra a palavra** com a voz, no estilo da
  referência: brancas, arredondadas, contorno preto, no meio da tela;
- mixa a música de fundo, se você deixar um `musica.mp3` na pasta do
  vídeo (volume já calibrado para não brigar com a voz);
- exporta o **`final.mp4`** pronto para postar.

Precisa do **Node** (uma vez só): `brew install node`. A primeira
execução instala o Remotion sozinha. Para ver o vídeo ao vivo enquanto
mexe (cores, fonte, posição), abra o estúdio visual:
`cd remotion && npx remotion studio`. Personalização em `remotion/README.md`
(as cores e a fonte das legendas ficam em `remotion/src/theme.ts`).

## Etapa 7 — Postagem (manual, ~10 min)

1. Assista o `final.mp4` inteiro sentindo o ritmo.
2. Poste com título, descrição e hashtags do `PUBLICAR.md`:

| Rede | Onde postar | Observação |
|---|---|---|
| TikTok | app | postar direto no app conta pontos no alcance |
| Instagram Reels | app | usar as hashtags do `PUBLICAR.md` |
| Facebook Reels | app/página | criar uma Página para o canal |
| YouTube Shorts | app/studio | para vídeo longo, gerar a thumbnail com os prompts do `PUBLICAR.md` |

**Agendamento:** Metricool (grátis) agenda nas 4 redes de uma vez.
A automação da postagem fica para uma próxima fase, como combinado.

**Cadência para começar:** 1 vídeo curto por dia (mínimo 3/semana), no
mesmo horário. Depois de ~30 curtos, 1 vídeo longo/semana no YouTube —
é o que monetiza melhor.

---

## Rotina semanal em lote (~2h para 7 vídeos)

- **Dia 1:** `--so-roteiro` para 7 temas, revisar os textos, rodar o
  pipeline completo dos 7 (o computador trabalha sozinho).
- **Dia 2:** `./montar_remotion.sh` nos 7 e conferir cada um.
- **Dia 3:** agendar a semana no Metricool.

## Ideias de temas

30 temas prontos no fim do `PROMPTS.md` e 100 no `TEMAS.md` (histórias
de Jesus, parábolas, fé, graça, esperança…).

# Contexto do projeto — leia antes de qualquer tarefa

## O que é isto

Kit de produção de vídeos para o canal faceless **"A Bíblia de Cristo"**
em pt-BR (TikTok, Instagram Reels, Facebook Reels, YouTube): **histórias
da Bíblia e ensinamentos de Jesus Cristo**, narradas de forma simples,
reverente e esperançosa. É um IRMÃO GÊMEO do canal "O Céu Escreve"
(`canal-mentoria-espiritual`): mesmo motor de produção (locução →
cortes → imagens → Remotion), muda o CONTEÚDO (roteiros bíblicos) e o
VISUAL (arte sacra, sem caveirinhas). O dono é Daniel (não programador)
— explique decisões técnicas em linguagem simples e em português.
Projeto separado do GastroCuida (`Refluxo-app`), outro negócio do Daniel.

## Método (proposital — não inverter)

**Locução primeiro, cena depois.** O ElevenLabs devolve o áudio com
timestamps por caractere; os cortes de cena caem nas pausas entre frases
e as legendas saem do mesmo dado. É isso que cria o ritmo dos vídeos.

**Estilo visual: ARTE SACRA CLÁSSICA (sem caveirinhas).** Pintura a óleo
reverente de cenas bíblicas, na linha de Carl Bloch, James Tissot,
Rembrandt e Gustave Doré: luz dourada e divina, túnicas antigas, cenário
da Terra Santa (Galileia, Jerusalém, deserto, oliveiras). Estilo padrão
`biblico` (era `caveirinha`). NUNCA usar esqueletos/caveiras nem imagens
sombrias de morte — é canal de fé, luz e esperança; até a cruz é sóbria e
reverente. Protagonistas e planos VARIAM cena a cena (mescla): rosto
sereno de Jesus e cenas de perto (cura, oração, perdão, multidão ouvindo)
somadas a planos abertos reverentes, símbolos (pães e peixes, pedra do
túmulo, raio de luz) e animais bíblicos (cordeiro, ovelhas, pomba,
jumento). SEM texto dentro das imagens (IA deforma letras). Legenda
grande branca com contorno no MEIO da tela. Vinheta sem frase na tela
(frase_tela: "" no canal.json) — avatar, nome, @, botão Seguir; o convite
fica por conta da voz. Roteiro FIEL À BÍBLIA, reverente e esperançoso,
com gancho forte na 1ª frase. Não trocar sem o Daniel pedir.

**Identidade:** nome/@/frase da vinheta em `canal.json` (nome:
"A Bíblia de Cristo", @abibliadecristo). `criar_identidade.py`
gera assets/ (avatar, capa, vinheta.mp3 falada + vinheta-timestamps.json).
A vinheta (OutroCard.tsx: avatar, nome, @, botão Seguir + a voz) é
montada DENTRO do vídeo pelo Remotion, no fim. IMPORTANTE (Mac do
Daniel NÃO tem ffmpeg/ffprobe — só Homebrew ausente): a duração da voz
da vinheta é medida pelos TIMESTAMPS do ElevenLabs
(preparar_props.duracao_por_timestamps lê assets/vinheta-timestamps.json,
instante do último caractere), NÃO por ffmpeg — por isso a fala nunca é
cortada. montar_remotion.sh é um único `npx remotion render` (sem
ffmpeg, sem colagem). A composição Remotion "Vinheta"/VinhetaStandalone
existe no projeto mas está fora do fluxo (tentativa de clipe colado com
ffmpeg, abandonada porque o Mac não tem ffmpeg). NÃO reintroduzir
dependência de ffmpeg no fluxo do Daniel.

## Ambiente do Daniel

MacBook Pro M1 Pro, 16 GB, macOS Tahoe 26.x. **É Mac — nunca dar
instruções de Windows** (usar `export`, `brew`, Terminal/zsh, `python3`,
`./script.sh`). Daniel não é programador: comandos prontos para colar.

## Arquitetura

- **Python 3 puro, sem dependências** nos scripts de geração (só urllib da
  biblioteca padrão) — manter assim. A montagem final usa Remotion (Node).
- `novo_video.py` — etapas 1-5: roteiro (Groq, modelo escolhido
  automaticamente da conta) → locução com timestamps (ElevenLabs) →
  cortes + legendas (cálculo local) → prompts por cena (Groq, em lotes)
  → imagens (Pollinations.ai, grátis e sem chave, semente fixa por
  vídeo). Tudo retomável: nunca regenera arquivo que já existe.
  **Google/Gemini só como fallback** — Daniel não quer cadastrar cartão
  no Google (teve problemas com cobranças); não voltar o pipeline para
  o Gemini sem ele pedir.
- `remotion/` — etapa 7 (motor principal): projeto Remotion (React/TS) que
  monta o `final.mp4`. `preparar_props.py` lê cenas.json + timestamps +
  clipes da pasta e escreve `remotion-props.json`; `montar_remotion.sh`
  faz npm install (1ª vez) e `npx remotion render`. Legendas animadas
  palavra a palavra vêm dos timestamps do ElevenLabs; música opcional via
  `musica.mp3` na pasta do vídeo.
- `montar_video.py` — fallback rápido sem Node: monta `rascunho.mp4` com
  ffmpeg (legendas simples). Corta no timestamp, zoom em imagem parada,
  prefere clipe `cena-NN-*.mp4` quando existir.
- Grão pincelado (efeito "boil") em remotion/src/Grain.tsx: overlay de
  feTurbulence com semente trocando a cada 3 frames (mixBlendMode
  overlay, opacity 0.13, meia-res). Pedido do Daniel (2026-07-10) —
  dá flicker de gouache à mão sem animar conteúdo. Intensidade/velocidade
  nas props opacity/step do <Grain/> em MentoriaVideo.tsx.
- Legenda (Captions.tsx): ênfase da palavra falada é uma respiração
  eased (slow in/out, Easing.inOut cubic, sobe 0.3s desce 0.42s, ±5.5%),
  não mais um 'pop' seco.
- Animação de câmera, transições, partículas e vinheta são do Remotion.
  Animação REAL dos quadros: padrão é o caminho GRÁTIS
  (`animar_cenas.py` → ANIMAR.md + apps Kling/Hailuo/Luma; animar só
  gancho + cenas-chave). O `animar_auto.py` (API paga do Grok,
  ~US$0,35/clipe) existe mas NUNCA roda sozinho — decisão do Daniel
  ("animar somente se for de graça"). Clipes `cena-NN-*-anim.mp4` em
  cenas/ são detectados e preferidos na montagem.
- Formato padrão "curto": 1:30-2:00, cenas de ~2,5s (pedido do Daniel —
  antes era 30-60s/4s). Legendas: peso 700, contorno fino, sombra 50%
  suave; nunca aparecem sobre a vinheta. A duração do vídeo cobre a
  vinheta inteira + 1s de trilha caindo (fim medido por ffprobe do
  locucao.mp3, não só pelos timestamps). Trilha: qualquer áudio na
  pasta do vídeo; sem ele, cai na padrão do canal (assets/musica.* ou
  trilha.*).
- `referencia/`: pasta versionada para Daniel subir vídeos de
  referência reais; usar para calibrar traço e animação quando houver
  arquivo lá.
- Chaves via variáveis de ambiente (`GROQ_API_KEY`, `ELEVENLABS_API_KEY`,
  `ELEVENLABS_VOICE_ID`; `GEMINI_API_KEY` opcional, só fallback).
  **Nunca gravar chaves em arquivos do repositório.**
- `videos/` está no .gitignore — conteúdo gerado fica só local.
- Estilos visuais no dicionário `ESTILOS` do `novo_video.py`
  (`biblico` = padrão, arte sacra clássica das histórias de Jesus;
  `mistico` = alternativo etéreo). Tema visual das legendas em
  `remotion/src/theme.ts`.
- Render do Remotion em sessão remota: usar
  `--browser-executable=/opt/pw-browsers/chromium_headless_shell-*/chrome-linux/headless_shell`
  (o download do navegador do Remotion é bloqueado pela rede) e
  `REMOTION_SEM_WEBFONT=1` (o headless não confia no CA do proxy para
  baixar a fonte Nunito). No Mac do Daniel nada disso é preciso.

## Direção editorial (canal bíblico)

O roteirista conta **histórias da Bíblia e ensinamentos de Jesus**, no
registro devocional que viraliza: SIMPLES, REVERENTE e que TOCA O
CORAÇÃO. Narra a passagem de forma viva (como um bom contador de
histórias / pastor querido), acolhe a dor de quem ouve e conduz até um
consolo ou convite de fé. FIEL À BÍBLIA (personagens, lugares e falas
coerentes com a Escritura). Sem jargão de autoajuda/"nova era"
("energia", "universo", "vibração", "manifeste"); sem pregação dura,
culpa ou ameaça de inferno — é evangelho de amor e esperança. Duração
padrão: CURTA (30-60s, 90-140 palavras). Bancos IDEIAS_POR_TEMA /
ABORDAGENS / ESTRUTURAS / VIRADAS_MODELO reescritos para esse registro.

## Repertório (anti-repetição)

Bancos rotativos no `novo_video.py`, sorteados de forma estável por tema
(`_sorteio` = random.Random com semente do tema):
- `IDEIAS_POR_TEMA` (11 temas: fé, graça, perdão, esperança, amor de
  Deus, provação, humildade, oração, salvação, gratidão, serviço) —
  cada vídeo puxa 1 ideia de 3 temas DIFERENTES; `ABORDAGENS` (a
  história/momento bíblico por onde entrar); `ESTRUTURAS` (o molde);
  `VIRADAS_MODELO` (frase-chave rotativa, sorteada por vídeo).
- `CENARIOS_VISUAIS` (Terra Santa) + `MOMENTOS_VISUAIS` (luz divina) +
  `REFERENCIAS_ARTISTICAS` (mestres da pintura sacra, 1 por vídeo) +
  `PLANOS_EMOTIVOS` + `ANIMAIS` (bíblicos): o diretor de arte recebe um
  leque sorteado, um diferente por cena. NUNCA caveiras/esqueletos.
Para mais variedade: engordar esses bancos (o sorteio usa todos).

## Qualidade do roteiro (2 passadas)

- EXEMPLOS_REFERENCIA (reflexões bíblicas modelo, originais) entram no
  prompt como PADRÃO DE OURO a imitar em ritmo/reverência/clareza
  (few-shot).
- REGISTRO ALVO: SIMPLES, REVERENTE, com GANCHO na 1ª frase (entra na
  cena) e uma VIRADA que revela o coração de Deus. Fiel à Bíblia. Sem
  prosa rebuscada, sem jargão místico, sem dureza.
- polir_locucao(): 2ª passada (agente editor) reescreve a locução no
  nível das referências. Não fatal (se falhar, mantém a 1ª passada).

## Regras de conteúdo

- Roteiros **fiéis à Bíblia**, texto sempre original — narrar as
  passagens sem contradizer a Escritura; sem copiar traduções bíblicas
  protegidas literalmente (parafrasear).
- Retratar Jesus e figuras sagradas com REVERÊNCIA (imagem e texto).
- Nunca prometer cura, milagre ou resultado garantido a quem assiste; é
  conteúdo devocional/reflexivo, não promessa de prosperidade.

## Painel (mini-SaaS local) — painel.py

Servidor http.server puro (porta 8765, 127.0.0.1) com UI embutida:
lista TEMAS.md com status, cria vídeo com 1 clique (fila de 1 trabalhador,
jobs encadeados com so_se_ok), log ao vivo por polling (/api/estado a cada
2s), roteiro editável (salvar_roteiro / regravar_locucao apaga
locucao+cenas e reroda com --pasta), refazer imagem por cena (apaga o png
e reroda --refazer-imagens --pasta), players via /files/. novo_video.py
ganhou --pasta (operar em pasta existente) e grava "tema" no roteiro.json
para o painel. Manter zero dependências.

## Como testar (antes de push)

```bash
python3 -m py_compile novo_video.py montar_video.py wayin_clips.py preparar_props.py
# teste de ponta a ponta com APIs simuladas (mock de http_json) e
# ffmpeg real — ver histórico: gerar png/mp3 com ffmpeg, rodar main(),
# conferir cenas.json/legendas.srt/remotion-props.json/rascunho.mp4
# Remotion: cd remotion && npm ci && npx remotion render (browser headless)
```

## Fases combinadas

- Postagem automática nas redes: **fica para depois** (por ora, Metricool).
- WayinVideo: **arquivado a pedido do Daniel** ("esquecer o Wayin, focar
  neste processo"). O `wayin_clips.py` fica no repositório, fora do fluxo
  documentado. Só reativar se ele pedir.
- Palmier Pro (editor de vídeo com MCP para IA, macOS): avaliado e NÃO
  adotado — é para edição manual assistida, não para produção em lote
  automática. Daniel escolheu Remotion como motor. Deixar como nota; só
  reconsiderar se o objetivo mudar para edição manual.

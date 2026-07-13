# A Bíblia de Cristo — Kit de Produção

Kit completo para produzir vídeos de um canal *faceless* (sem aparecer o
rosto) de **histórias da Bíblia e ensinamentos de Jesus Cristo** — vídeos
curtos, reverentes e esperançosos, que tocam o coração com a Palavra.

**O método:** locução primeiro, cena depois. As cenas são cortadas nas
pausas naturais da voz — é isso que cria o ritmo que prende o espectador.

**O estilo:** **arte sacra clássica** (na linha de Carl Bloch, James
Tissot, Rembrandt e Gustave Doré) — pintura a óleo reverente das cenas
bíblicas, luz dourada e divina, cenário da Terra Santa, túnicas antigas.
Sem nenhum texto dentro das imagens (IA deforma letras); locução em
pt-BR e legendas grandes no meio da tela, sincronizadas palavra a
palavra. As cenas são uma **mescla**: o rosto sereno de Jesus e cenas de
perto (cura, oração, perdão, a multidão ouvindo) somadas a planos
abertos reverentes, símbolos (pães e peixes, a pedra do túmulo, um raio
de luz) e animais bíblicos (cordeiro, ovelhas, pomba). **Nunca
caveirinhas** — é canal de fé e luz. E **cada vídeo ganha um toque de
olhar de um mestre da pintura sacra**, sorteado por vídeo, para a luz e
a composição não saírem iguais. Há também o estilo alternativo `mistico`
(ilustração etérea).

## O que tem nesta pasta

| Arquivo | Para que serve |
|---|---|
| `FLUXO.md` | O fluxo completo das 7 etapas, do tema até a postagem |
| `PROMPTS.md` | Biblioteca de prompts (estilos visuais, música) |
| `TEMAS.md` + `proximos_temas.py` | 100 temas prontos + helper que mostra os próximos 2 a gravar |
| `painel.py` | **O PAINEL**: mini-SaaS local no navegador — clica no tema, acompanha ao vivo, edita e refaz por partes |
| `novo_video.py` | Etapas 1-5: roteiro bíblico → locução com timestamps → cortes → legendas → imagens |
| `canal.json` + `criar_identidade.py` | Identidade: nome/@ do canal, avatar, capa e a voz da vinheta final |
| `criar_trilha.py` | Gera trilha(s) do canal (Eleven Music). `--varias` = repertório em `assets/trilhas/` (cada vídeo pega uma) |
| `animar_cenas.py` | Anima os quadros DE GRAÇA: prompts de movimento + passo a passo nos apps (Kling/Hailuo/Luma) |
| `animar_auto.py` | Opcional PAGO (desligado por padrão): anima via API do Grok, só se você rodar à mão |
| `montar_remotion.sh` | Etapa 6 (o motor de montagem): anima e monta o `final.mp4` com Remotion |
| `remotion/` | O projeto Remotion do canal (React/TS) — cores e fonte em `remotion/src/theme.ts` |
| `preparar_props.py` | Bastidor: converte os dados do vídeo no formato que o Remotion lê |
| `montar_video.py` | Alternativa rápida sem Node: `rascunho.mp4` só com ffmpeg (para conferir cortes) |
| `wayin_clips.py` | Arquivado por ora (integração WayinVideo — não faz parte do fluxo atual) |
| `videos/` | Criada automaticamente — cada vídeo ganha uma subpasta com tudo dentro |

## O que você precisa (uma vez só)

1. **Chave do Groq** (roteiro + prompts de cena): grátis e **sem cartão**.
   Crie a conta e a chave em https://console.groq.com/keys
   (as **imagens** vêm do Pollinations.ai — grátis e nem chave precisa).
2. **Chave do ElevenLabs** (locução com timestamps): https://elevenlabs.io
   → Profile → API Keys. Grátis dá ~10 min de áudio/mês; Starter
   (US$ 5/mês) dá ~30 min.
3. **Homebrew** (gerenciador de programas do Mac): cole no Terminal a linha
   de https://brew.sh (uma vez só). Com ele você instala o resto num comando.
4. **Python 3, ffmpeg e Node** (o Node é para o Remotion):
   `brew install python ffmpeg node`
5. **Remotion** (monta e anima o vídeo final): não precisa instalar nada à
   parte — o `montar_remotion.sh` cuida disso na primeira execução.

## O jeito mais fácil: o Painel ✝️

**Atalho de dois cliques (recomendado):** na pasta do projeto há o
arquivo **`Abrir Painel.command`**. Arraste-o para a Área de Trabalho e
dê **dois cliques** — ele atualiza, fecha painel antigo e abre o painel
no navegador sozinho. (1ª vez: clique com o botão direito → **Abrir** →
**Abrir**, para o Mac liberar.)

Ou pelo Terminal:

```bash
python3 painel.py
```

Abre `http://localhost:8765` no navegador (no Mac abre sozinho). Nele você:

- vê os **100 temas** (verdinho = já feito) e cria um vídeo com **um clique**
  (roteiro → voz → imagens → montagem, com o **log ao vivo** na lateral);
- **edita o roteiro** na tela e manda **regravar a locução** com o novo texto;
- ouve a locução, assiste o `final.mp4` e vê a **grade das imagens** —
  cada uma com um botão 🔁 que refaz **só aquela cena** (sai diferente);
- botão **Montar vídeo** para fechar o final.mp4 quando quiser.

O painel roda 100% no seu Mac e usa os mesmos scripts abaixo — o Terminal
continua funcionando igual, para quem preferir.

## Como usar (toda vez que for criar um vídeo)

Abra o **Terminal** na pasta do projeto (`abibliadecristo`):

```bash
export GROQ_API_KEY=sua_chave_aqui
export ELEVENLABS_API_KEY=sua_chave_aqui
export ELEVENLABS_VOICE_ID=id_da_voz          # sem ele o script lista as vozes

python3 novo_video.py "Jesus acalma a tempestade no mar da Galileia"
./montar_remotion.sh 2026-07-12-jesus-acalma-a-tempestade-no-mar-da-galileia
```

> Dica: para as chaves não sumirem quando você fechar o Terminal, cole as
> três linhas `export ...` no fim do arquivo `~/.zshrc` (uma vez só).
> Depois, todo Terminal já abre com elas.

O `novo_video.py` cria a pasta do vídeo em `videos/` com:

- `roteiro.md` — locução (história bíblica) + mapa de cenas
- `locucao.mp3` — narração pronta (e `locucao-timestamps.json` com os tempos)
- `legendas.srt` — legendas sincronizadas, geradas de graça dos timestamps
- `cenas/cena-01-0m00s.png`, `cena-02-0m04s.png`… — as pinturas, com o
  momento de entrada no próprio nome do arquivo
- `PUBLICAR.md` — título, descrição, hashtags e 5 prompts de thumbnail
- `cenas.json` — os dados dos cortes (usado pela montagem)

E o `./montar_remotion.sh pasta` entrega o **`final.mp4`**: cada cena
cortada no timestamp exato, movimento de câmera vivo nas imagens (zoom
com deriva diagonal, rotação sutil e "respiração" contínua, alternando
a direção a cada cena), transição em fade entre cenas, partículas de
luz flutuando, **legendas animadas palavra a palavra** no estilo da
referência e música de fundo com fade — basta deixar **qualquer arquivo
de áudio** (mp3, m4a, wav…) na pasta do vídeo, com qualquer nome.
Detalhes em `remotion/README.md`.

### Opções

```bash
python3 novo_video.py "tema"                    # padrão (1:30-2:00, 9:16, cenas de 2,5s)
python3 novo_video.py "tema" --formato longo    # longo (~8-10 min, 16:9, YouTube)
python3 novo_video.py "tema" --estilo mistico   # ilustração etérea em vez da arte sacra
python3 novo_video.py "tema" --so-roteiro       # só o roteiro, para revisar antes
./montar_remotion.sh pasta                       # vídeo final (Remotion)
cd remotion && npx remotion studio               # estúdio visual: ver e ajustar ao vivo
```

### Animar os quadros de verdade (de graça)

```bash
python3 animar_cenas.py 2026-07-10-tema --abrir
```

Cria o `ANIMAR.md` na pasta do vídeo com um prompt de movimento por cena
e o passo a passo nos apps com créditos grátis diários (Kling ~66/dia,
Hailuo, Luma — login por e-mail, sem cartão). Não precisa animar tudo:
o gancho + 3-4 cenas-chave já transformam o vídeo; o resto segue com o
movimento de câmera do Remotion. Cena com clipe em `cenas/` usa o clipe
na montagem automaticamente.

(Existe também o `animar_auto.py`, que anima TUDO pela API paga do Grok
— ~US$ 0,35 por clipe. Fica desligado; só roda se você chamar à mão.)

**Refazer só as imagens ruins** (olhos tortos, bicho sem perna, membro
cortado): apague em `videos/DATA-tema/cenas/` só os `.png` que ficaram
ruins e rode de novo com `--refazer-imagens` — as que faltarem saem com
um visual NOVO (semente diferente), com reforço de anatomia:

```bash
python3 novo_video.py "mesmo tema de antes" --refazer-imagens
```

(Para trocar TODAS, apague a pasta `cenas/` inteira antes.) O roteiro, a
locução e os cortes NÃO são refeitos — só as imagens que faltam.

**Economia e retomada:** rode primeiro com `--so-roteiro`, revise o texto
(campo `"locucao"` do `roteiro.json`) e rode de novo. O script nunca
regenera o que já existe — se quiser refazer os cortes, apague o
`cenas.json`.

## Identidade do canal (uma vez só)

O nome, o @ e a frase da vinheta ficam no **`canal.json`** — edite lá e
pronto, vale para todos os vídeos. Depois rode:

```bash
python3 criar_identidade.py
```

Ele cria em `assets/`: **avatar.png** (foto de perfil), **capa-youtube.png**
(banner, sem texto — escreva o nome por cima no Canva se quiser) e
**vinheta.mp3** (a frase "curta e siga…" gravada UMA vez com a voz do
canal). A partir daí, todo `./montar_remotion.sh` fecha o vídeo com a
vinheta: avatar, nome do canal, botão Seguir e a voz. O tempo da fala é
medido pelos próprios timestamps da gravação, então ela **nunca é
cortada** — e não precisa de nenhum programa extra. (Trocou a voz, o
nome ou o avatar? Rode `python3 criar_identidade.py --refazer`.)

## Custo estimado por vídeo curto

| Item | Custo |
|---|---|
| Roteiro + prompts (Groq) | grátis (sem cartão) |
| Imagens (Pollinations.ai) | grátis (sem chave) |
| Locução (ElevenLabs) | ~1 min da cota mensal |
| Montagem + animação (Remotion) | grátis (roda no seu Mac; licença livre até 3 pessoas) |
| Música | grátis (biblioteca do YouTube/Pixabay) |

## Cuidado importante com direitos autorais

As referências (canais de reflexão bíblica que você admira) servem só
de **inspiração de formato** — ritmo, jeito de contar, legenda, clima.
**Roteiro, imagens e locução são 100% gerados para o seu canal:** narre
as passagens da Bíblia com suas próprias palavras (parafraseando), nunca
copie o texto de outro criador nem reposte o vídeo dele.

O roteiro sai original por padrão, mas **revise sempre** antes de postar.
Isso também protege a monetização no YouTube (política de conteúdo
reutilizado): locução própria + imagens próprias + texto original =
canal monetizável.

## Próximas fases (combinadas)

- **Postagem automática:** fica para depois — por ora, Metricool (grátis)
  agenda nas 4 redes de uma vez.
- **WayinVideo:** arquivado por enquanto (o `wayin_clips.py` fica no
  repositório caso volte ao plano).

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
novo_video.py — pipeline automático do canal de reflexões (vida, amor, pessoas).

MÉTODO (locução primeiro, cena depois):
  1. A IA de texto (Groq, grátis e sem cartão) escreve o roteiro curto e
     direto — reflexões humanas no registro das referências (as pausas
     ficam marcadas na pontuação) + título/hashtags/thumbnails
  2. ElevenLabs gera a locução JÁ COM TIMESTAMPS de cada caractere
  3. O script calcula os cortes de cena sozinho, a partir das pausas
     entre frases (é isso que cria o ritmo do vídeo) + gera legendas .srt
  4. A IA de texto cria, para cada cena, o prompt de imagem (protagonista
     e enquadramento variados, nunca repetidos, sem texto na imagem)
  5. Pollinations.ai (grátis, sem chave) gera as imagens, com o timestamp
     no nome do arquivo

Depois, a montagem (animação + legendas + música) é feita no Remotion:
    ./montar_remotion.sh <pasta-do-video>

Uso (no Terminal do Mac):
    python3 novo_video.py "Tema do vídeo"
    python3 novo_video.py "Tema do vídeo" --formato longo
    python3 novo_video.py "Tema do vídeo" --so-roteiro
    python3 novo_video.py "Tema do vídeo" --estilo mistico

Chaves (variáveis de ambiente):
    export GROQ_API_KEY=...          texto — grátis, sem cartão (console.groq.com/keys)
    export ELEVENLABS_API_KEY=...    obrigatória (exceto com --so-roteiro)
    export ELEVENLABS_VOICE_ID=...   opcional — sem ela o script lista as vozes

As imagens vêm do Pollinations.ai: grátis, sem cadastro e sem chave.
GEMINI_API_KEY é opcional (alternativa ao Groq para texto e ao
Pollinations para imagem, se um dia quiser voltar ao Google).
"""

import base64
import datetime
import json
import os
import random
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

# ---------------------------------------------------------------- ajustes ---

# Texto (roteiro + prompts de cena): Groq, grátis e sem cartão. O script
# escolhe sozinho o melhor modelo disponível na conta, nesta ordem de
# preferência (o Groq aposenta modelos de tempos em tempos — por isso a
# escolha é automática, para nunca mais travar por modelo descontinuado).
GROQ_PREFERIDOS = ["kimi-k2", "llama-4-maverick", "gpt-oss-120b",
                   "llama-3.3-70b", "qwen", "deepseek", "gpt-oss-20b",
                   "llama-4-scout", "llama-3.1-8b"]
GROQ_IGNORAR = ("whisper", "tts", "guard", "playai", "embed", "moderation",
                "compound", "safety", "allam")

# Imagens: Pollinations.ai (grátis, sem chave). "flux" é o modelo padrão.
MODELO_IMAGEM_POLLINATIONS = "flux"

# Alternativas Google (só usadas se GEMINI_API_KEY estiver definida e o
# caminho principal não estiver disponível).
MODELO_ROTEIRO_GEMINI = "gemini-2.0-flash"
MODELO_IMAGEM_GEMINI = "gemini-2.0-flash"
MODELO_VOZ = "eleven_multilingual_v2"

# Identidades visuais do canal (escolha com --estilo).
# "biblico" é o padrão — arte sacra clássica de histórias bíblicas: pintura
# a óleo reverente, luz dourada da Terra Santa, Jesus e figuras em túnicas.
ESTILOS = {
    # O estilo fixa só o "DNA" (técnica, paleta, clima). QUEM aparece e o
    # enquadramento variam cena a cena — isso vem do prompt da etapa 4.
    # Sem texto nas imagens: IA deforma letras (pedido do Daniel).
    # DNA de pintura sacra clássica (Carl Bloch, Tissot, Rembrandt):
    # óleo com pincelada visível, luz dourada e volumétrica, cenário da
    # Terra Santa (Galileia, Jerusalém, deserto), clima reverente.
    "biblico": (
        "Classical sacred oil painting of a biblical scene from the life "
        "of Jesus Christ, in the reverent style of Carl Bloch, James "
        "Tissot and Rembrandt. Rich warm earthy palette, glowing golden "
        "divine light, soft volumetric rays, deep tender shadows. People "
        "in ancient Middle-Eastern robes in the Holy Land (Galilee, "
        "Jerusalem, desert, olive groves). Faces and hands painted with "
        "dignity and gentleness, serene and hopeful, correct anatomy but "
        "not hyperrealistic. Cinematic, devotional, timeless. Absolutely "
        "no text, no letters, no writing, no watermark, no logos."
    ),
    "mistico": (
        "Ethereal spiritual digital illustration. Deep midnight blue and "
        "warm golden light palette, soft volumetric glow, floating light "
        "particles, gentle rays from heaven. A robed human figure in a "
        "vast holy landscape. Painterly, cinematic, serene and reverent. "
        "No text, no watermark, no logos."
    ),
}

FORMATOS = {
    # Cenas de no máx. ~2,5s = ritmo dinâmico; o "curto" é curtinho
    # (30-60s) no registro das referências — direto e certeiro.
    "curto": {"palavras": "90 a 140", "seg_por_cena": 2.5, "proporcao": "9:16",
              "descricao": "vídeo curto de 30-60s (Reels/TikTok/Shorts)"},
    "longo": {"palavras": "1200 a 1400", "seg_por_cena": 5, "proporcao": "16:9",
              "descricao": "vídeo longo de 8-10 min (YouTube)"},
}

CENAS_POR_LOTE = 20          # cenas por chamada à IA de texto na etapa 4

# ------------------------------------------------- repertório do roteirista ---
# Bancos que dão VARIEDADE: a cada vídeo o script sorteia uma abordagem e
# uma estrutura diferentes, para os roteiros não saírem todos iguais.

# As ideias-fonte: verdades da fé cristã — organizadas por TEMA. Assim
# cada vídeo mistura temas DIFERENTES e os roteiros não saem todos iguais.
# Registro do canal: reverente, esperançoso e acolhedor, fiel à Bíblia,
# centrado em Jesus. Engorde qualquer lista à vontade; o sorteio usa todas.
IDEIAS_POR_TEMA = {
    "fe": [
        "a fé não é a ausência do medo — é confiar em Deus apesar dele",
        "Pedro só afundou quando tirou os olhos de Jesus para olhar as ondas",
        "às vezes Deus acalma a tempestade; às vezes Ele acalma você dentro dela",
        "a semente pequena da fé move o que parece impossível",
    ],
    "graca": [
        "a graça é receber o que você não merecia e não conseguia comprar",
        "no filho pródigo, o pai já corria antes mesmo do pedido de perdão",
        "Jesus não esperou você melhorar para te amar — te amou primeiro",
        "não é o justo que Ele veio buscar, mas quem sabe que precisa d'Ele",
    ],
    "perdao": [
        "perdoar setenta vezes sete é escolher a liberdade em vez da mágoa",
        "na cruz, Jesus perdoou quem O feria: 'Pai, eles não sabem o que fazem'",
        "quem foi perdoado de muito também aprende a perdoar muito",
        "a mesma pedra que você levantaria contra o outro, largue no chão",
    ],
    "esperanca": [
        "a sexta-feira parecia o fim, mas o domingo estava a caminho",
        "o túmulo vazio é a promessa de que a morte não tem a palavra final",
        "quando tudo parece perdido, Deus está escrevendo o recomeço",
        "há esperança até no vale mais escuro, porque Ele caminha com você",
    ],
    "amor_de_deus": [
        "o Bom Pastor deixa as noventa e nove para buscar a que se perdeu",
        "nada — nem a morte, nem o erro — pode te separar do amor de Deus",
        "você foi criado de propósito, com nome e com amor",
        "Deus te conhece pelo nome e conta cada um dos seus cabelos",
    ],
    "provacao": [
        "no deserto, Jesus também teve fome e venceu com a Palavra",
        "a provação não veio pra te quebrar, mas pra revelar a quem você confia",
        "Deus não promete um caminho sem tempestade, mas promete ir junto no barco",
        "o ouro só brilha depois de passar pelo fogo",
    ],
    "humildade": [
        "o maior no Reino é o que serve, não o que é servido",
        "Jesus, sendo Senhor, se ajoelhou e lavou os pés dos seus",
        "quem se humilha será exaltado; quem se exalta será humilhado",
        "a viúva pobre deu duas moedinhas e ofertou mais que todos os ricos",
    ],
    "oracao": [
        "orar não é mudar a vontade de Deus — é alinhar o coração à d'Ele",
        "no Getsêmani, Jesus orou 'não a minha, mas a tua vontade'",
        "peça, e vos será dado; batei, e a porta se abrirá",
        "onde dois ou três se reúnem em Seu nome, Ele está no meio",
    ],
    "salvacao": [
        "Jesus disse ao ladrão na cruz: 'hoje estarás comigo no paraíso'",
        "não há erro tão grande que a cruz não alcance",
        "Ele carregou a sua conta para que você pudesse recomeçar limpo",
        "basta crer de coração e confessar — a porta está aberta",
    ],
    "gratidao": [
        "dos dez leprosos curados, só um voltou para agradecer",
        "gratidão é enxergar a mão de Deus até no pão de cada dia",
        "conte as bênçãos e a queixa perde a voz",
        "todo bom presente vem do alto, do Pai das luzes",
    ],
    "servico": [
        "amar ao próximo é o segundo maior mandamento, irmão do primeiro",
        "o bom samaritano parou onde os religiosos passaram direto",
        "o que você fez ao menor dos irmãos, a Cristo você fez",
        "há mais alegria em dar do que em receber",
    ],
}
# Lista plana (compatibilidade + sorteio geral). Cada vídeo, porém, puxa
# ideias de TEMAS diferentes — ver gerar_roteiro.
IDEIAS_FONTE = [i for lista in IDEIAS_POR_TEMA.values() for i in lista]

# A "lente": a HISTÓRIA ou momento bíblico por onde o vídeo entra
# (sorteada por vídeo). Variada de propósito — para não contar sempre a
# mesma passagem.
ABORDAGENS = [
    "Jesus acalmando a tempestade no mar da Galileia",
    "Pedro andando sobre as águas e começando a afundar",
    "a parábola do filho pródigo e o pai que corre ao seu encontro",
    "o Bom Pastor que busca a ovelha perdida",
    "a mulher samaritana no poço de Jacó",
    "Zaqueu, o publicano, descendo da árvore para receber Jesus",
    "a cura do cego de nascença em Betsaida",
    "a ressurreição de Lázaro depois de quatro dias",
    "a multiplicação dos pães e dos peixes para a multidão",
    "o bom samaritano socorrendo o ferido à beira da estrada",
    "Jesus lavando os pés dos discípulos na última ceia",
    "a mulher pega em adultério e a frase 'quem não tem pecado atire a primeira pedra'",
    "os dez leprosos curados e o único que voltou para agradecer",
    "a oração de Jesus no jardim do Getsêmani",
    "a crucificação e o perdão dado do alto da cruz",
    "a manhã do domingo e o túmulo vazio",
    "os discípulos a caminho de Emaús reconhecendo Jesus ao partir o pão",
    "a viúva que ofertou duas pequenas moedas no templo",
    "a tentação de Jesus no deserto por quarenta dias",
    "o Sermão do Monte e as bem-aventuranças",
]

# O formato narrativo — os moldes de uma reflexão bíblica que emociona.
ESTRUTURAS = [
    "HISTÓRIA + LIÇÃO: conte a passagem bíblica de forma viva e simples, "
    "como quem narra à beira do fogo, e feche com a lição para hoje",
    "VERSÍCULO QUE ABRE: comece com uma verdade bíblica curta e forte, "
    "depois desdobre o que ela significa na vida de quem ouve",
    "A PERGUNTA DO CORAÇÃO: abra com a dor de quem assiste ('Você já se "
    "sentiu perdido?') e leve até o consolo que Jesus oferece",
    "O QUE JESUS FEZ: mostre um gesto concreto de Cristo (parou, tocou, "
    "chorou, perdoou) e revele o Deus que esse gesto mostra",
    "CONVITE E ORAÇÃO: conduza a reflexão até um convite manso de "
    "entrega e feche com uma oração curta em primeira pessoa",
]

# EXEMPLOS DE OURO — reflexões bíblicas modelo (originais). Entram no
# prompt como PADRÃO DE QUALIDADE a imitar no RITMO, na REVERÊNCIA e na
# CLAREZA (nunca copiar — o texto sai sempre novo).
EXEMPLOS_REFERENCIA = [
    "Estavam no meio do mar quando a tempestade veio. E os discípulos, "
    "cheios de medo, correram até Jesus, que dormia. 'Não te importas "
    "que pereçamos?' Ele se levantou, olhou o vento e disse: 'Cala-te, "
    "aquieta-te.' E fez-se grande bonança. Às vezes Deus não tira você da "
    "tempestade — Ele entra nela com você. Se Cristo está no seu barco, o "
    "vento pode rugir, mas ele não manda mais.",
    "Havia um filho que pediu a herança, gastou tudo longe de casa e "
    "acabou entre os porcos, com fome. Quando decidiu voltar, ensaiando o "
    "pedido de perdão, o pai o viu de longe. E o pai correu. Não esperou "
    "a explicação, não cobrou a conta — abraçou. É assim que Deus espera "
    "por você: não com um dedo em riste, mas com os braços abertos. Não "
    "importa quão longe você foi. O caminho de volta para casa é mais "
    "curto do que você pensa.",
    "Dez homens foram curados da lepra. Dez voltaram a ter pele nova, dez "
    "recuperaram a vida. Mas só um voltou para agradecer. Jesus perguntou: "
    "'E os outros nove?' Quantas vezes recebemos o milagre e esquecemos "
    "de quem o deu? Hoje, antes de pedir mais uma coisa, pare. Respire. E "
    "agradeça pelo que já está de pé na sua vida.",
    "Quando prenderam a mulher e a jogaram no chão, já tinham as pedras "
    "na mão. 'A lei manda apedrejar. E tu, o que dizes?' Jesus se abaixou, "
    "escreveu na terra e disse: 'Quem não tiver pecado atire a primeira "
    "pedra.' Um a um, todos foram embora. Ficaram só ela e Ele. 'Ninguém "
    "te condenou? Nem eu te condeno. Vai e não peques mais.' A graça não "
    "fecha os olhos para o erro — ela abre a porta para o recomeço.",
]

# VIRADAS — modelos de "frase-chave que toca o coração", sorteados por
# vídeo. Cada vídeo recebe um punhado DIFERENTE, cobrindo vários temas da
# fé — para a mesma frase não repetir de vídeo pra vídeo. São só MODELOS
# de formato; a IA cria a própria virada, fiel à Bíblia, nunca copia.
VIRADAS_MODELO = [
    "Às vezes Deus não tira você da tempestade — Ele entra nela com você.",
    "O pai não esperou o pedido de perdão. Ele já estava correndo.",
    "Jesus não veio buscar os perfeitos. Veio buscar quem sabe que precisa d'Ele.",
    "A cruz não foi o fim da história. Foi a véspera do domingo.",
    "Deus não te amou depois que você mudou. Te amou primeiro, e por isso você muda.",
    "Pedro só afundou quando trocou o olhar de Jesus pelo tamanho das ondas.",
    "A graça não fecha os olhos ao erro — ela abre a porta ao recomeço.",
    "Ele deixou as noventa e nove para ir atrás de você.",
    "O túmulo vazio é a prova de que a morte não tem a palavra final.",
    "Não há erro tão grande que a cruz não alcance.",
    "Ao ladrão na cruz bastou um pedido sincero para ouvir 'hoje estarás comigo'.",
    "Deus conhece o seu nome e conta cada um dos seus cabelos.",
    "A viúva deu duas moedinhas e ofertou mais que todos os ricos juntos.",
    "O maior no Reino não é o que é servido, é o que serve.",
    "Nem a morte, nem o seu passado, pode te separar do amor de Deus.",
    "Dos dez curados, só um voltou. Não seja os nove.",
    "Orar não é mudar a vontade de Deus — é acalmar o seu coração na d'Ele.",
    "O caminho de volta para casa é mais curto do que você pensa.",
]

# ---------------------------------------------------- repertório visual ------
# O diretor de arte sorteia, por vídeo, um punhado de cenários e climas
# diferentes — para as imagens não caírem sempre no mesmo campo de flores.
CENARIOS_VISUAIS = [
    # Cenários da Terra Santa e do tempo de Jesus.
    "the shore of the Sea of Galilee at dawn",
    "a wooden fishing boat on calm waters",
    "the narrow stone streets of ancient Jerusalem",
    "an olive grove in the garden of Gethsemane",
    "a rocky desert wilderness under a vast sky",
    "the steps of the Jerusalem temple",
    "a golden wheat field in Galilee",
    "an ancient stone well at midday",
    "a humble stable lit by a single warm light",
    "a hillside overlooking a valley at golden hour",
    "a dusty road winding through the hills of Judea",
    "the upper room set for a shared meal",
    "a vineyard on a terraced hillside",
    "a shepherd's field with distant flocks",
    "the entrance of a rock-hewn tomb with the stone rolled away",
    "a small synagogue of warm stone",
    "a courtyard with palm trees and soft shade",
    "a market street of the ancient city at dusk",
    "the river Jordan among green banks",
    "a simple carpenter's workshop with warm light",
    "a mountainside where a crowd gathers to listen",
    "a starlit night sky over the hills of Bethlehem",
    "a stormy sky breaking with light over the sea",
    "a quiet garden at first light of morning",
]
MOMENTOS_VISUAIS = [
    "warm golden divine light", "soft rays of light through clouds",
    "misty dawn", "starry night", "dramatic stormy light breaking",
    "warm sunset over the hills", "gentle morning light",
    "candlelight and lamplight glow", "sunbeams through an open door",
    "radiant backlight like a halo of light",
]

# REFERÊNCIAS ARTÍSTICAS — mestres da PINTURA SACRA e da luz, famosos por
# retratar histórias bíblicas com reverência. Uma é sorteada por vídeo e
# entra como "clima/composição/luz" — dá a CADA vídeo um olhar diferente.
# NÃO é cópia: guia a luz, o enquadramento e a emoção; o meio continua
# sendo a pintura sacra original do canal.
REFERENCIAS_ARTISTICAS = [
    "the reverent, luminous biblical scenes of Carl Bloch",
    "the detailed Holy Land realism of James Tissot",
    "the warm chiaroscuro and tender faces of Rembrandt",
    "the dramatic divine light and deep shadow of Caravaggio",
    "the glowing devotional tenderness of Bartolomé Esteban Murillo",
    "the serene, gentle Christ figures of Heinrich Hofmann",
    "the epic engraved grandeur of Gustave Doré's Bible",
    "the soft sacred sweetness of Raphael",
    "the radiant heavenly light of Rembrandt's biblical etchings",
    "the tender Madonna-and-child gaze of Sandro Botticelli",
    "the calm luminous piety of Fra Angelico",
    "the warm, humble peasant reverence of Jean-François Millet",
    "the golden mosaic-like glow of Byzantine sacred art",
    "the dramatic cinematic light of Rembrandt's night scenes",
    "the gentle pastoral holiness of William-Adolphe Bouguereau",
    "the shining resurrection light of Eugène Burnand",
]

# PLANOS EMOTIVOS — tipos de enquadramento puxando para o PERTO e para o
# GESTO SAGRADO. O diretor de arte recebe alguns por vídeo para alternar.
PLANOS_EMOTIVOS = [
    "an emotional close-up of a softly painted reverent face",
    "a tender medium shot of Jesus reaching out to touch someone",
    "an intimate close-up of two hands meeting (a healing touch)",
    "an over-the-shoulder shot of someone kneeling before Jesus",
    "a warm medium shot of an embrace of forgiveness",
    "a close detail of hands folded in prayer",
    "an intimate scene lit by a single beam of divine light",
    "a medium shot of a crowd gathered to listen, faces full of hope",
    "a close-up of tears turning to peace on a face",
    "a wide reverent shot of a lone figure against a glowing sky",
]

# ANIMAIS — sorteados por vídeo. Animais das histórias bíblicas, no
# máximo um ou dois por vídeo, cada espécie uma vez só.
ANIMAIS = [
    "a gentle lamb", "a small flock of sheep", "a white dove in flight",
    "a humble donkey", "fish in a net by the shore",
    "an ox resting in a stable", "sparrows on a branch",
    "a shepherd's dog beside the flock", "doves resting on a stone wall",
    "a single lamb carried on the shoulders",
]


def _sorteio(semente, banco, n=1):
    """Sorteia n itens de um banco de forma estável para uma semente
    (mesmo tema+data → mesma escolha; temas diferentes → escolhas
    diferentes). Assim cada vídeo varia, mas é reproduzível."""
    r = random.Random(semente)
    return r.sample(banco, min(n, len(banco)))

# O Groq (e outros serviços atrás do Cloudflare) bloqueia a assinatura
# padrão do Python ("Python-urllib") com o erro 1010. Nos apresentamos
# como um navegador comum em todas as chamadas.
USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
              "AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/126.0.0.0 Safari/537.36")

# ------------------------------------------------------------- utilidades ---


def falha(msg):
    print(f"\n[ERRO] {msg}")
    sys.exit(1)


def slug(texto, max_len=48):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^a-zA-Z0-9]+", "-", texto).strip("-").lower()
    return texto[:max_len].rstrip("-") or "video"


def _requisicao(url, corpo, cabecalhos):
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    req = urllib.request.Request(url, data=dados)
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", USER_AGENT)
    for chave, valor in (cabecalhos or {}).items():
        req.add_header(chave, valor)
    return req


def http_json(url, corpo=None, cabecalhos=None):
    """Chama a API e devolve o JSON. Em erro 429 (limite de uso), espera e
    tenta de novo algumas vezes antes de desistir."""
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(_requisicao(url, corpo, cabecalhos),
                                        timeout=600) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and tentativa < 3:
                print(f"    (limite de uso da API atingido — aguardando 30s, "
                      f"tentativa {tentativa + 2}/4)")
                time.sleep(30)
                continue
            detalhe = e.read().decode("utf-8", "replace")[:800]
            if e.code == 402 and "elevenlabs" in url:
                falha("O ElevenLabs recusou: no plano grátis, a API só aceita "
                      "as vozes 'premade' (as que já vêm com a conta).\n"
                      "Rode  unset ELEVENLABS_VOICE_ID && python3 novo_video.py "
                      "\"tema\"  para listar as vozes que funcionam,\n"
                      "ou assine o Starter (~US$ 5/mês) para usar a voz da "
                      f"biblioteca que você escolheu.\n{detalhe}")
            falha(f"A API respondeu {e.code} em {url.split('?')[0]}\n{detalhe}")
        except urllib.error.URLError as e:
            falha(f"Sem conexão com {url.split('/')[2]}: {e.reason}")


def http_bytes(url, cabecalhos=None):
    """Baixa o conteúdo bruto de uma URL (usado para as imagens).
    Em erro temporário, espera e tenta de novo; se não der, devolve None
    (o fluxo segue e você pode rodar de novo só para as que faltaram)."""
    for tentativa in range(4):
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", USER_AGENT)
            for chave, valor in (cabecalhos or {}).items():
                req.add_header(chave, valor)
            with urllib.request.urlopen(req, timeout=600) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and tentativa < 3:
                print(f"    (servidor de imagens ocupado — aguardando 20s, "
                      f"tentativa {tentativa + 2}/4)")
                time.sleep(20)
                continue
            print(f"    (a imagem falhou: HTTP {e.code})")
            return None
        except urllib.error.URLError as e:
            if tentativa < 3:
                time.sleep(10)
                continue
            print(f"    (sem conexão com o servidor de imagens: {e.reason})")
            return None


# --------------------------------------------- IA de texto (Groq ou Gemini) -

_modelo_groq_escolhido = None


def modelo_groq(chave):
    """Pergunta ao Groq quais modelos a conta tem e escolhe o melhor da
    lista de preferência — assim o script não quebra quando o Groq
    aposenta um modelo."""
    global _modelo_groq_escolhido
    if _modelo_groq_escolhido:
        return _modelo_groq_escolhido
    resposta = http_json("https://api.groq.com/openai/v1/models",
                         cabecalhos={"Authorization": f"Bearer {chave}"})
    ids = [m.get("id", "") for m in resposta.get("data", [])]
    uteis = [i for i in ids if i and not any(p in i.lower() for p in GROQ_IGNORAR)]
    escolhido = None
    for preferido in GROQ_PREFERIDOS:
        candidatos = [i for i in uteis if preferido in i.lower()]
        if candidatos:
            escolhido = sorted(candidatos)[0]
            break
    if not escolhido and uteis:
        escolhido = uteis[0]
    if not escolhido:
        falha("Nenhum modelo de texto disponível na sua conta Groq.")
    print(f"    (modelo de texto: {escolhido} no Groq)")
    _modelo_groq_escolhido = escolhido
    return escolhido


def groq_json(prompt, chave):
    corpo = {"model": modelo_groq(chave),
             "messages": [{"role": "user", "content": prompt}],
             "temperature": 0.9,
             "response_format": {"type": "json_object"}}
    resposta = http_json("https://api.groq.com/openai/v1/chat/completions",
                         corpo=corpo,
                         cabecalhos={"Authorization": f"Bearer {chave}"})
    try:
        return json.loads(resposta["choices"][0]["message"]["content"])
    except (KeyError, IndexError, json.JSONDecodeError):
        falha("O Groq não devolveu um JSON válido. Rode de novo.")


def ia_json(prompt, chaves):
    """Gera JSON com a IA de texto disponível: Groq (padrão, grátis) ou
    Gemini (se só houver GEMINI_API_KEY)."""
    if chaves.get("groq"):
        return groq_json(prompt, chaves["groq"])
    return gemini_json(prompt, chaves["gemini"])


def gemini(prompt, chave, quer_json=True, modelo=MODELO_ROTEIRO_GEMINI, extras=None):
    corpo = {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"temperature": 0.9}}
    if quer_json:
        corpo["generationConfig"]["responseMimeType"] = "application/json"
    if extras:
        corpo["generationConfig"].update(extras)
    resposta = http_json(
        f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
        corpo=corpo, cabecalhos={"x-goog-api-key": chave})
    try:
        return resposta["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        falha("O Gemini respondeu num formato inesperado. Rode de novo.\n"
              + json.dumps(resposta, ensure_ascii=False)[:800])


def gemini_json(prompt, chave):
    partes = gemini(prompt, chave)
    try:
        return json.loads(partes[0]["text"])
    except (KeyError, json.JSONDecodeError):
        falha("O Gemini não devolveu um JSON válido. Rode de novo.")


# ---------------------------------------------------------- etapa 1: roteiro


def gerar_roteiro(tema, formato, chaves):
    cfg = FORMATOS[formato]
    semente = zlib.crc32((tema + datetime.date.today().isoformat()).encode())
    abordagem = _sorteio(semente, ABORDAGENS)[0]
    estrutura = _sorteio(semente + 1, ESTRUTURAS)[0]
    # As ideias vêm de TEMAS DE VIDA DIFERENTES (amor, amizade, luto,
    # perdão, propósito…) — assim o texto não gravita sempre pro mesmo
    # assunto romântico. Sorteia 3 temas distintos e puxa 1 ideia de cada.
    temas = _sorteio(semente + 2, list(IDEIAS_POR_TEMA.keys()), 3)
    ideias = [_sorteio(semente + 20 + i, IDEIAS_POR_TEMA[t])[0]
              for i, t in enumerate(temas)]
    ideias_txt = "\n".join(f"  - {i}" for i in ideias)
    # Viradas rotativas: um punhado diferente a cada vídeo (a mesma frase
    # não repete de vídeo pra vídeo).
    viradas = _sorteio(semente + 4, VIRADAS_MODELO, 4)
    viradas_txt = "\n".join(f"    · {v}" for v in viradas)
    print(f"    (lente sorteada: {abordagem}\n"
          f"     temas: {', '.join(temas)}\n"
          f"     formato: {estrutura})")
    exemplos = _sorteio(semente + 3, EXEMPLOS_REFERENCIA, 2)
    exemplos_txt = "\n\n".join(f'  «{e}»' for e in exemplos)
    prompt = f"""Você é roteirista de um canal cristão que conta HISTÓRIAS DA BÍBLIA
e ensinamentos de JESUS CRISTO, em português do Brasil, no estilo dos
vídeos devocionais que VIRALIZAM: SIMPLES, REVERENTES e que TOCAM O
CORAÇÃO. Você soa como um bom contador de histórias e pastor querido —
narra a passagem de forma viva e emocionante e conduz até um consolo ou
convite de fé. Nem sermão pesado, nem prosa rebuscada: fé de verdade,
com ternura e esperança.

ESTE É O PADRÃO (escreva NO MESMO NÍVEL — mas 100% original, JAMAIS
copie frases):
{exemplos_txt}

REPARE COMO ESSES TEXTOS SÃO (copie o MÉTODO):
- SIMPLES e CLAROS. Frases curtas, palavras do dia a dia. Uma criança
  entende. Se uma frase soar "bonita demais" ou floreada, corte.
- REVERENTES e ESPERANÇOSOS. Falam com FÉ e CARINHO. Acolhem a dor de
  quem ouve antes de trazer o consolo ("Eu sei que você está cansado...",
  "Talvez você se sinta perdido..."). É colo e esperança, não é ameaça.
- FIÉIS À BÍBLIA. Conte a passagem com fidelidade (personagens, lugares
  e falas coerentes com a Escritura). Pode narrar diálogos de Jesus.
- GANCHO na 1ª frase: entre na cena ou na verdade mais forte, com
  confiança ("Estavam no meio do mar quando a tempestade veio.").
- A VIRADA (o MAIS IMPORTANTE — a chave que TOCA O CORAÇÃO): todo texto
  precisa de UMA frase-chave que revela o coração de Deus e faz a pessoa
  pensar "nossa... é verdade". Construa o texto INTEIRO para chegar nela.
  Modelos do TIPO de virada (inspiração de FORMATO — crie a SUA, fiel à
  Bíblia, puxando pro tema deste vídeo):
{viradas_txt}
  A virada é curta, certeira e quotável — dá vontade de printar.
- Estrutura: conta a história / abre a verdade → acolhe a dor de hoje →
  entrega A VIRADA (a chave) → fecha com esperança curta (pode ser um
  convite manso ou uma frase de fé). NÃO termine em conselho vago.

NUNCA FAÇA:
- Não pregue com dureza, culpa ou ameaça de inferno. É evangelho de
  amor e esperança. Guie com carinho, não com medo.
- NADA de prosa poética / devaneio rebuscado. Simples, mas com alma.
- Sem vocabulário de autoajuda/coach nem "nova era". PROIBIDAS estas
  palavras e parecidas: "energia", "vibração", "vibrar", "universo"
  (no sentido místico), "abundância" (jargão), "manifeste". A fonte é a
  Bíblia e Jesus, não misticismo genérico.
- Não invente fatos que contrariem a Bíblia. Sem citar teólogos ou
  autores modernos; sem prometer curas/milagres a quem assiste; sem
  pedir curtida/seguir (a vinheta já faz isso).
- Pode citar a referência do versículo de leve no texto, se couber
  ("como está em João..."), mas sem exagero — a história é o centro.

IDEIAS-FONTE (escolha UMA como coração e desenvolva com clareza; as
outras podem só temperar):
{ideias_txt}

HISTÓRIA/LENTE (por onde entrar): {abordagem}
FORMA (o molde): {estrutura}

TEMA DO VÍDEO: {tema}
TAMANHO: {cfg['palavras']} palavras ({cfg['descricao']}). Curto e
certeiro, reverente e original.

Responda APENAS com um JSON válido neste formato:
{{
  "titulo": "título interno curto do vídeo",
  "locucao": "o texto completo da narração",
  "titulo_youtube": "título chamativo com palavra-chave cristã (máx 90 caracteres)",
  "descricao": "descrição de 2-3 frases para YouTube/redes, terminando com um versículo curto entre parênteses (ex.: '(João 3:16)') OU um aviso de que é conteúdo devocional/reflexivo",
  "hashtags": ["#jesus", "#biblia", "#fe", "... 10 a 14 hashtags cristãs em pt-BR"],
  "thumbnails": ["... 5 prompts EM INGLÊS de thumbnail para este vídeo: cena bíblica simples, reverente e de alto contraste, SEM NENHUM TEXTO na imagem (a frase-gancho o Daniel escreve depois no Canva). Sempre termine cada prompt com 'Absolutely no text, no letters, no words.'"]
}}"""
    roteiro = ia_json(prompt, chaves)
    # Agente editor: uma 2ª passada refina o texto no nível das
    # referências (Groq é grátis, então vale o custo).
    if roteiro.get("locucao"):
        roteiro["locucao"] = polir_locucao(roteiro["locucao"], exemplos,
                                            viradas, chaves)
    return roteiro


def polir_locucao(texto, exemplos, viradas, chaves):
    """Segundo passo (o 'agente editor'): reescreve a locução para soar
    como as referências — mais sensorial, com ritmo que respira e sem os
    vícios de amador. Se algo der errado, devolve o texto original."""
    exemplos_txt = "\n\n".join(f'  «{e}»' for e in exemplos)
    viradas_txt = "\n".join(f"    · {v}" for v in viradas)
    prompt = f"""Você é EDITOR de um canal cristão de histórias bíblicas que
viralizam. Recebe um rascunho de narração e o reescreve para ficar do
nível destes textos de referência — SIMPLES, REVERENTES e que TOCAM O
CORAÇÃO (nunca copie as frases):
{exemplos_txt}

Reescreva o RASCUNHO abaixo deixando-o SIMPLES, CLARO e REVERENTE — como
um bom contador de histórias e pastor querido, com fé e esperança (NÃO
poético/rebuscado, mas também NÃO duro/ameaçador):
- AQUEÇA COM FÉ: troque dureza, culpa e ameaça por carinho, consolo e
  esperança. Acolha a dor de quem ouve antes de trazer a boa nova.
- FIEL À BÍBLIA: mantenha a passagem coerente com a Escritura
  (personagens, lugares, falas de Jesus). Não invente o que contrarie.
- SIMPLIFIQUE: corte floreio e devaneio poético. Conversa direta,
  palavra do dia a dia, mas com alma.
- GANCHO: a 1ª frase entra na cena ou na verdade mais forte, com
  confiança e ternura.
- A VIRADA (o mais importante): garanta UMA frase-chave que revela o
  coração de Deus e toca fundo. Modelos de FORMATO (inspire-se, não
  copie — crie a sua, fiel à Bíblia, no tema do texto):
{viradas_txt}
  Se o rascunho só dá conselho vago, CRIE essa virada e faça o texto
  construir até ela — é o pico.
- Feche com uma esperança CURTA depois da virada (pode ser um convite
  manso ou uma frase de fé). Sem jargão de autoajuda/"nova era"
  ("energia", "universo", "vibração"). Mantenha a MESMA ideia e tamanho
  parecido. Sem pedir curtida.

RASCUNHO:
{texto}

Responda APENAS com um JSON válido: {{"locucao": "o texto reescrito"}}"""
    print("    (agente editor refinando o texto…)")
    try:
        resposta = ia_json(prompt, chaves)
        novo = (resposta or {}).get("locucao", "").strip()
        return novo or texto
    except (Exception, SystemExit):          # noqa: BLE001 — refino é opcional
        # A 1ª passada já validou que a IA responde; se o refino falhar,
        # ficamos com o texto original (válido) em vez de abortar.
        return texto


# ------------------------------------- etapa 2: locução com timestamps ------


def listar_vozes(chave_eleven):
    resposta = http_json("https://api.elevenlabs.io/v1/voices",
                         cabecalhos={"xi-api-key": chave_eleven})
    print("\nVozes disponíveis na sua conta ElevenLabs:")
    for voz in resposta.get("voices", []):
        categoria = voz.get("category", "")
        etiquetas = voz.get("labels") or {}
        extras = " ".join(f"{v}" for v in etiquetas.values())
        aviso = ("  [funciona no plano grátis]" if categoria == "premade"
                 else "  [via API, exige plano pago]")
        print(f"  {voz['voice_id']}  →  {voz['name']}  ({categoria} {extras}){aviso}")
    print("\nEscolha uma e rode de novo com:")
    print("  export ELEVENLABS_VOICE_ID=id_escolhido")
    print("\nATENÇÃO (plano grátis): pela API só funcionam as vozes 'premade'")
    print("(as que já vêm com a conta). Vozes adicionadas da biblioteca do")
    print("site exigem o plano Starter (~US$ 5/mês). Todas falam português")
    print("com o modelo multilingual — teste algumas premade e compare.")


def gerar_locucao_com_tempos(texto, chave_eleven, voz_id):
    """Gera o áudio e recebe, junto, o instante exato de cada caractere
    falado — é daí que saem os cortes de cena e as legendas.
    As voice_settings estão calibradas para leitura expressiva e calma,
    que respeita as pausas e reticências da pontuação."""
    resposta = http_json(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voz_id}/with-timestamps"
        "?output_format=mp3_44100_128",
        corpo={"text": texto, "model_id": MODELO_VOZ,
               "voice_settings": {"stability": 0.38,
                                  "similarity_boost": 0.8, "style": 0.4}},
        cabecalhos={"xi-api-key": chave_eleven})
    alinhamento = resposta.get("alignment") or resposta.get("normalized_alignment")
    if not resposta.get("audio_base64") or not alinhamento:
        falha("O ElevenLabs não devolveu áudio com timestamps. Rode de novo.")
    return base64.b64decode(resposta["audio_base64"]), alinhamento


# --------------------------- etapa 3: cortes de cena + legendas (automático)


def frases_com_tempos(alinhamento):
    """Divide a locução em frases e calcula quando cada uma começa e
    termina no áudio. Reticências também fecham frase (são as respirações
    do texto poético)."""
    texto = "".join(alinhamento["characters"])
    inicios = alinhamento["character_start_times_seconds"]
    fins = alinhamento["character_end_times_seconds"]
    frases = []
    posicao = 0
    for pedaco in re.split(r"(?<=[.!?…])\s+|(?<=\.\.\.)\s+", texto):
        pedaco = (pedaco or "").strip()
        if not pedaco:
            continue
        comeco = texto.find(pedaco, posicao)
        fim_idx = comeco + len(pedaco) - 1
        posicao = fim_idx + 1
        frases.append({"texto": pedaco,
                       "inicio": round(inicios[comeco], 2),
                       "fim": round(fins[fim_idx], 2)})
    return frases


def agrupar_em_cenas(frases, seg_por_cena):
    """Junta frases consecutivas até formar cenas com a duração alvo.
    Cada cena nasce numa pausa entre frases — nunca no meio de uma."""
    cenas, atual = [], []
    for frase in frases:
        atual.append(frase)
        if atual[-1]["fim"] - atual[0]["inicio"] >= seg_por_cena:
            cenas.append(atual)
            atual = []
    if atual:
        if cenas and atual[-1]["fim"] - atual[0]["inicio"] < seg_por_cena / 2:
            cenas[-1].extend(atual)      # sobra curta gruda na cena anterior
        else:
            cenas.append(atual)
    return [{"n": i, "inicio": grupo[0]["inicio"], "fim": grupo[-1]["fim"],
             "texto": " ".join(f["texto"] for f in grupo)}
            for i, grupo in enumerate(cenas, 1)]


def _tempo_srt(segundos):
    ms = int(round(segundos * 1000))
    h, resto = divmod(ms, 3600000)
    m, resto = divmod(resto, 60000)
    s, ms = divmod(resto, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def salvar_legendas(frases, destino):
    blocos = []
    for i, frase in enumerate(frases, 1):
        blocos.append(f"{i}\n{_tempo_srt(frase['inicio'])} --> "
                      f"{_tempo_srt(frase['fim'])}\n{frase['texto']}\n")
    destino.write_text("\n".join(blocos), encoding="utf-8")


def _tempo_nome(segundos):
    return f"{int(segundos // 60)}m{int(segundos % 60):02d}s"


def nome_da_cena(cena):
    return f"cena-{cena['n']:02d}-{_tempo_nome(cena['inicio'])}"


# --------------------------- etapa 4: prompts de imagem por cena -----------


def gerar_prompts_de_cenas(cenas, tema, estilo, chaves):
    """Pede à IA de texto o prompt de imagem de cada cena, com um leque de
    cenários e climas sorteado por vídeo (para as imagens não repetirem)."""
    semente = zlib.crc32(("arte" + tema).encode())
    # Sorteia um punhado generoso de cenários/climas para ESTE vídeo.
    cenarios = _sorteio(semente, CENARIOS_VISUAIS, min(12, len(cenas) + 4))
    momentos = _sorteio(semente + 1, MOMENTOS_VISUAIS, 6)
    # Cada vídeo ganha UM olhar de artista (Hopper, Chagall, McCurry…),
    # alguns planos emotivos para alternar e 1-2 animais próprios — assim
    # dois vídeos nunca saem com a mesma cara.
    referencia = _sorteio(semente + 2, REFERENCIAS_ARTISTICAS)[0]
    planos = _sorteio(semente + 3, PLANOS_EMOTIVOS, 5)
    animais = _sorteio(semente + 4, ANIMAIS, 2)
    cenarios_txt = "; ".join(cenarios)
    momentos_txt = "; ".join(momentos)
    planos_txt = "; ".join(planos)
    animais_txt = " ou ".join(animais)
    print(f"    (olhar de artista deste vídeo: {referencia})")
    for inicio_lote in range(0, len(cenas), CENAS_POR_LOTE):
        lote = cenas[inicio_lote:inicio_lote + CENAS_POR_LOTE]
        lista = "\n".join(f'{c["n"]}: "{c["texto"]}"' for c in lote)
        prompt = f"""Você é o DIRETOR DE ARTE de um vídeo faceless de HISTÓRIAS
BÍBLICAS e da vida de Jesus Cristo (tema: "{tema}"). O vídeo foi dividido
em cenas; abaixo, o número de cada cena e o trecho da narração que ela cobre.

As imagens serão neste estilo fixo (pintura sacra clássica): {ESTILOS[estilo][:190]}...

O OLHAR DESTE VÍDEO (uma inspiração leve de luz e composição): {referencia}.
Deixe as imagens respirarem esse clima — sem imitar, só um toque.

Para CADA cena, crie:
- "prompt_imagem": descrição EM INGLÊS de uma CENA BÍBLICA concreta e
  reverente do trecho narrado, ambientada na Terra Santa no tempo de
  Jesus (túnicas antigas, pedra, deserto, Galileia). Comece SEMPRE pelo
  tipo de plano (ex.: "Reverent close-up of...", "Wide sacred shot of...",
  "Medium shot of Jesus..."). NÃO descreva estilo nem cores (entram
  depois). A imagem NUNCA contém texto, letras ou placas.

MISTURE os tipos de cena — a regra é VARIEDADE, nenhum tipo pode dominar
e nunca repita o mesmo em cenas seguidas. Equilibre entre:
- Cenas de PERTO e de EMOÇÃO SAGRADA (traga BOA PARTE assim): o rosto
  sereno de Jesus, mãos que se tocam numa cura, alguém ajoelhado em
  oração, um abraço de perdão, lágrimas que viram paz, a multidão
  ouvindo com esperança. É pintura sacra digna, não foto — pode chegar
  perto. Alterne estes planos: {planos_txt}.
- Planos abertos reverentes: uma figura de túnica contra o céu dourado,
  a multidão numa encosta, o barco no mar da Galileia, paisagens da
  Terra Santa para o texto respirar.
- Símbolos e objetos com significado, sem ninguém: um raio de luz numa
  porta aberta, pães e peixes, a pedra rolada do túmulo, uma lamparina,
  a cruz ao longe numa colina, um cajado de pastor.
- Animais só quando combinam com a frase, e SÓ estes neste vídeo (no
  máximo uma vez cada): {animais_txt}.
→ Troque QUEM/O QUE aparece e o PLANO a cada cena (perto de rosto →
  figura ao longe → paisagem → símbolo → animal…). Sem repetir a dupla
  protagonista+plano. NUNCA use caveiras, esqueletos ou imagens sombrias
  de morte — este é um canal de fé, luz e esperança.

- CENÁRIOS: um diferente por cena, deste leque da Terra Santa: {cenarios_txt}.
- CLIMA/LUZ: varie, alternando entre: {momentos_txt}.
- REVERÊNCIA: retrate Jesus e as figuras sagradas com dignidade e
  respeito, expressão serena e cheia de graça. Nada de irreverência,
  terror ou violência gráfica (mesmo na cruz, mantenha reverente e sóbrio).
- ANATOMIA: poucas figuras por cena, mãos e rostos com dignidade
  (nunca fotorrealistas), expressão serena, proporções corretas.

CENAS:
{lista}

Responda APENAS com um JSON válido neste formato:
{{"cenas": [{{"n": número, "prompt_imagem": "..."}}, ...]}}
com uma entrada por cena, na mesma ordem."""
        resposta = ia_json(prompt, chaves)
        itens = resposta.get("cenas", []) if isinstance(resposta, dict) else resposta
        respostas = {item["n"]: item for item in itens}
        for cena in lote:
            item = respostas.get(cena["n"], {})
            cena["prompt_imagem"] = item.get("prompt_imagem", cena["texto"])
        print(f"    prompts das cenas {lote[0]['n']}-{lote[-1]['n']} prontos.")
    return cenas


# ------------------------------------- etapa 5: imagens (Pollinations.ai) ---


def gerar_imagem(cena, estilo, proporcao, chaves, destino, semente):
    """Gera a pintura da cena no Pollinations.ai (grátis, sem chave).
    Se falhar e houver GEMINI_API_KEY, tenta o Nano Banana como plano B."""
    estilo_txt = ESTILOS[estilo]
    # Anatomia: cenas bíblicas reverentes, muitas vezes de perto. Como é
    # pintura sacra (não foto), rostos e mãos pintados com dignidade não
    # ficam sinistros — mas pedimos anatomia correta para não deformar.
    anatomia = ("Painted faces and hands rendered with dignity and gentle "
                "reverence (not hyperrealistic), serene hopeful expressions, "
                "a few figures at most, correct human anatomy and "
                "proportions, natural well-formed hands, no duplicated or "
                "extra limbs, no distorted or malformed faces or bodies. "
                "Warm, glowing, cinematic divine light.")
    prompt = f"{cena['prompt_imagem']}. {estilo_txt} {anatomia}"
    largura, altura = (768, 1344) if proporcao == "9:16" else (1344, 768)
    url = ("https://image.pollinations.ai/prompt/"
           + urllib.parse.quote(prompt)
           + f"?width={largura}&height={altura}"
             f"&model={MODELO_IMAGEM_POLLINATIONS}&nologo=true&seed={semente}")
    dados = http_bytes(url)
    if dados:
        destino.write_bytes(dados)
        return True
    if chaves.get("gemini"):
        return gerar_imagem_gemini(cena, estilo, proporcao,
                                   chaves["gemini"], destino)
    return False


def gerar_imagem_gemini(cena, estilo, proporcao, chave_gemini, destino):
    """Plano B: Nano Banana (Gemini), usado só se o Pollinations falhar e
    a GEMINI_API_KEY estiver definida."""
    estilo_txt = ESTILOS[estilo]
    orientacao = "Vertical" if proporcao == "9:16" else "Wide"
    prompt = (f"{cena['prompt_imagem']}. {estilo_txt} "
              f"{orientacao} {proporcao} composition.")
    partes = gemini(prompt, chave_gemini, quer_json=False,
                    modelo=MODELO_IMAGEM_GEMINI,
                    extras={"responseModalities": ["TEXT", "IMAGE"],
                            "imageConfig": {"aspectRatio": proporcao}})
    for parte in partes:
        dados = parte.get("inlineData") or parte.get("inline_data")
        if dados and dados.get("data"):
            destino.write_bytes(base64.b64decode(dados["data"]))
            return True
    return False


# ------------------------------------------------------- arquivos de apoio --


def salvar_arquivos_de_apoio(pasta, tema, formato, estilo, roteiro, cenas):
    cfg = FORMATOS[formato]

    linhas = [f"# {roteiro.get('titulo', tema)}", "",
              f"- **Tema:** {tema}",
              f"- **Formato:** {cfg['descricao']}",
              f"- **Estilo visual:** {estilo}",
              f"- **Cenas:** {len(cenas)} (cortadas nas pausas da locução)",
              f"- **Gerado em:** {datetime.date.today().isoformat()}", "",
              "## Locução (texto narrado)", "", roteiro.get("locucao", ""), "",
              "## Mapa de cenas (cortes automáticos)", "",
              "| Cena | Começa em | Trecho |", "|---|---|---|"]
    for c in cenas:
        linhas.append(f"| {c['n']:02d} | {_tempo_nome(c['inicio'])} | "
                      f"{c['texto'][:60]}… |")
    (pasta / "roteiro.md").write_text("\n".join(linhas), encoding="utf-8")

    thumbs = "\n\n".join(roteiro.get("thumbnails", []))
    publicar = f"""# Publicação — {roteiro.get('titulo', tema)}

## Título (YouTube / capa)
{roteiro.get('titulo_youtube', '')}

## Descrição
{roteiro.get('descricao', '')}

## Hashtags
{' '.join(roteiro.get('hashtags', []))}

## Thumbnails (5 opções — gere em pollinations.ai (16:9) e escolha a mais forte)

{thumbs}

## Checklist de postagem
- [ ] TikTok (postar pelo app)
- [ ] Instagram Reels
- [ ] Facebook Reels (postar como Página)
- [ ] YouTube Shorts
- [ ] Responder os primeiros comentários (ajuda o alcance)
"""
    (pasta / "PUBLICAR.md").write_text(publicar, encoding="utf-8")


# ------------------------------------------------------------------- fluxo --


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Gera roteiro, locução com timestamps, cortes de cena, "
                    "legendas e imagens para um vídeo do canal.")
    parser.add_argument("tema", help="tema do vídeo, entre aspas")
    parser.add_argument("--formato", choices=["curto", "longo"], default="curto",
                        help="curto = 30-60s (padrão); longo = 8-10 min")
    parser.add_argument("--estilo", choices=list(ESTILOS), default="biblico",
                        help="biblico = arte sacra clássica das histórias de "
                             "Jesus (padrão); mistico = ilustração etérea")
    parser.add_argument("--so-roteiro", action="store_true", dest="so_roteiro",
                        help="gera apenas o roteiro, para revisar antes")
    parser.add_argument("--refazer-imagens", action="store_true",
                        dest="refazer_imagens",
                        help="regera as imagens que faltam com um visual NOVO "
                             "(semente diferente) — apague as cenas ruins "
                             "em cenas/ e rode com esta opção")
    parser.add_argument("--pasta", default=None,
                        help="trabalhar numa pasta de vídeo existente "
                             "(ex.: 2026-07-10-tema) em vez de criar pela "
                             "data de hoje — usado pelo painel")
    opcoes = parser.parse_args()
    tema, formato, estilo = opcoes.tema, opcoes.formato, opcoes.estilo

    chaves = {"groq": os.environ.get("GROQ_API_KEY"),
              "gemini": os.environ.get("GEMINI_API_KEY")}
    if not chaves["groq"] and not chaves["gemini"]:
        falha("Defina a chave de texto:  export GROQ_API_KEY=...\n"
              "(grátis e sem cartão — crie a conta e a chave em "
              "console.groq.com/keys)")

    base = Path(__file__).resolve().parent
    nome_pasta = opcoes.pasta or f"{datetime.date.today().isoformat()}-{slug(tema)}"
    pasta = base / "videos" / nome_pasta
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "cenas").mkdir(exist_ok=True)
    print(f"Pasta do vídeo: {pasta}")

    # 1. Roteiro ------------------------------------------------------------
    arquivo_roteiro = pasta / "roteiro.json"
    if arquivo_roteiro.exists():
        print("1/5 Roteiro já existe — mantendo (apague roteiro.json para regenerar).")
        roteiro = json.loads(arquivo_roteiro.read_text(encoding="utf-8"))
    else:
        print(f"1/5 Gerando roteiro ({FORMATOS[formato]['descricao']})…")
        roteiro = gerar_roteiro(tema, formato, chaves)
        roteiro["tema"] = tema           # o painel usa para refazer etapas
        arquivo_roteiro.write_text(json.dumps(roteiro, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
        previa = [f"# {roteiro.get('titulo', tema)}", "",
                  "## Locução (revise antes de gerar o áudio)", "",
                  roteiro.get("locucao", "")]
        (pasta / "roteiro.md").write_text("\n".join(previa), encoding="utf-8")
        print("    → roteiro.md criado.")

    if opcoes.so_roteiro:
        print("\nPronto (--so-roteiro). Revise a locução no roteiro.json (campo")
        print('"locucao") e rode de novo sem a opção para continuar o pipeline.')
        return

    # 2. Locução com timestamps ----------------------------------------------
    arquivo_audio = pasta / "locucao.mp3"
    arquivo_tempos = pasta / "locucao-timestamps.json"
    if arquivo_audio.exists() and arquivo_tempos.exists():
        print("2/5 Locução já existe — mantendo.")
        alinhamento = json.loads(arquivo_tempos.read_text(encoding="utf-8"))
    else:
        chave_eleven = os.environ.get("ELEVENLABS_API_KEY")
        if not chave_eleven:
            falha("Defina a chave:  export ELEVENLABS_API_KEY=...  "
                  "(elevenlabs.io → Profile → API Keys)")
        voz_id = os.environ.get("ELEVENLABS_VOICE_ID")
        if not voz_id:
            listar_vozes(chave_eleven)
            return
        print("2/5 Gerando locução com timestamps no ElevenLabs…")
        audio, alinhamento = gerar_locucao_com_tempos(roteiro["locucao"],
                                                      chave_eleven, voz_id)
        arquivo_audio.write_bytes(audio)
        arquivo_tempos.write_text(json.dumps(alinhamento), encoding="utf-8")
        print("    → locucao.mp3 e locucao-timestamps.json criados.")

    # 3. Cortes de cena + legendas (sem API — matemática pura) ----------------
    arquivo_cenas = pasta / "cenas.json"
    frases = frases_com_tempos(alinhamento)
    salvar_legendas(frases, pasta / "legendas.srt")
    if arquivo_cenas.exists():
        print("3/5 Cortes de cena já existem — mantendo.")
        dados = json.loads(arquivo_cenas.read_text(encoding="utf-8"))
        cenas = dados["cenas"]
    else:
        cenas = agrupar_em_cenas(frases, FORMATOS[formato]["seg_por_cena"])
        duracao = frases[-1]["fim"]
        print(f"3/5 Locução de {_tempo_nome(duracao)} dividida em {len(cenas)} "
              f"cenas, cortadas nas pausas. Legendas .srt geradas.")

        # 4. Prompts de imagem por cena ---------------------------------------
        print("4/5 Gerando os prompts de imagem de cada cena…")
        cenas = gerar_prompts_de_cenas(cenas, tema, estilo, chaves)
        arquivo_cenas.write_text(
            json.dumps({"proporcao": FORMATOS[formato]["proporcao"],
                        "estilo": estilo, "cenas": cenas},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        salvar_arquivos_de_apoio(pasta, tema, formato, estilo, roteiro, cenas)
        print("    → cenas.json, PUBLICAR.md e roteiro.md prontos.")

    dados = json.loads(arquivo_cenas.read_text(encoding="utf-8"))
    cenas, proporcao, estilo = dados["cenas"], dados["proporcao"], dados["estilo"]

    # 5. Imagens (Pollinations.ai) --------------------------------------------
    # Semente derivada da pasta (estável se você rodar de novo) mas
    # diferente por cena, para reforçar a variedade de composição.
    # Com --refazer-imagens, um salto aleatório muda o resultado das que
    # forem regeradas (para trocar uma cena ruim por uma nova, diferente).
    semente_base = zlib.crc32(pasta.name.encode("utf-8")) % 100000
    salto = random.randint(1, 89999) if opcoes.refazer_imagens else 0
    if opcoes.refazer_imagens:
        print("    (--refazer-imagens: as que faltarem saem com um visual novo)")
    print(f"5/5 Gerando {len(cenas)} imagens no Pollinations.ai ({proporcao})…")
    for cena in cenas:
        destino = pasta / "cenas" / f"{nome_da_cena(cena)}.png"
        if destino.exists():
            print(f"    {destino.name} já existe — mantendo.")
            continue
        ok = gerar_imagem(cena, estilo, proporcao, chaves, destino,
                          semente_base + cena["n"] * 97 + salto)
        print(f"    {destino.name} {'criada' if ok else 'FALHOU — rode de novo para tentar essa cena'}.")

    # Animação real dos quadros: SÓ pelo caminho grátis, por decisão do
    # Daniel (o pago via Grok existe no animar_auto.py, mas nunca roda
    # sozinho — com ~45 cenas sairia caro).
    print("\nQuer dar vida aos quadros? De graça, com os créditos diários")
    print("dos apps (anime só o gancho e as cenas-chave):")
    print(f"  python3 animar_cenas.py \"{pasta.name}\" --abrir")

    print("\nGeração concluída! Agora monte o vídeo final com o Remotion:")
    print(f"  ./montar_remotion.sh \"{pasta.name}\"")
    print("(sincroniza as legendas e junta a música — se quiser trilha")
    print(" própria, deixe qualquer áudio na pasta do vídeo antes)")


if __name__ == "__main__":
    main()

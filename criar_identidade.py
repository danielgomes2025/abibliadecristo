#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
criar_identidade.py — cria a identidade do canal, uma vez só:

  assets/avatar.png          foto de perfil (arte sacra, sem texto)
  assets/capa-youtube.png    banner do YouTube (paisagem, sem texto —
                             o nome do canal você escreve no Canva se quiser)
  assets/vinheta.mp3         a frase final falada com a voz do canal
                             (precisa de ELEVENLABS_API_KEY e _VOICE_ID);
                             junto sai o vinheta-timestamps.json, usado
                             para reservar o tempo exato da fala no fim
                             de cada vídeo (a vinheta nunca é cortada).

O nome, o @ e a frase da vinheta vêm do canal.json. A vinheta (avatar +
nome + botão Seguir + a voz) é montada pelo Remotion no fim de cada
vídeo — não precisa de ffmpeg.

Uso:
    python3 criar_identidade.py             # cria o que faltar
    python3 criar_identidade.py --refazer   # recria tudo do zero
"""

import json
import os
import sys
import urllib.parse
from pathlib import Path

import novo_video as nv

AQUI = Path(__file__).resolve().parent
ASSETS = AQUI / "assets"

# Mesmo DNA visual do estilo "biblico" (arte sacra), sempre SEM texto.
IMAGENS = {
    "avatar.png": (1024, 1024, 77, (
        "A radiant open Holy Bible with warm golden divine light and soft "
        "rays glowing from its pages, a gentle dove of peace above it, set "
        "against a serene dark background, classical sacred oil painting "
        "style with visible brush texture, reverent and hopeful mood, "
        "circular centered composition for a profile picture. Absolutely "
        "no text, no letters, no watermark, no logos."
    )),
    "capa-youtube.png": (2048, 1152, 78, (
        "Wide panoramic sacred landscape of the Holy Land at golden hour: "
        "rolling hills of Galilee, distant Jerusalem, an olive grove, warm "
        "divine rays of light breaking through dramatic clouds over the "
        "sea, a lone robed shepherd figure walking a winding path in the "
        "distance, classical sacred oil painting style with visible brush "
        "texture, reverent and hopeful mood, lots of open sky for banner "
        "layout. Absolutely no text, no letters, no watermark, no logos."
    )),
}


def gerar_imagem(nome, largura, altura, semente, prompt):
    url = ("https://image.pollinations.ai/prompt/"
           + urllib.parse.quote(prompt)
           + f"?width={largura}&height={altura}&model=flux&nologo=true"
             f"&seed={semente}")
    dados = nv.http_bytes(url)
    if not dados:
        print(f"  {nome} FALHOU — rode de novo para tentar outra vez.")
        return False
    (ASSETS / nome).write_bytes(dados)
    print(f"  → assets/{nome} criado.")
    return True


def main():
    refazer = "--refazer" in sys.argv
    arquivo_canal = AQUI / "canal.json"
    if not arquivo_canal.exists():
        nv.falha("canal.json não encontrado — ele define o nome do canal.")
    canal = json.loads(arquivo_canal.read_text(encoding="utf-8"))
    ASSETS.mkdir(exist_ok=True)
    print(f"Identidade do canal: {canal['nome']} ({canal.get('arroba', '')})\n")

    print("1/2 Imagens (Pollinations.ai, grátis)…")
    for nome, (largura, altura, semente, prompt) in IMAGENS.items():
        if (ASSETS / nome).exists() and not refazer:
            print(f"  assets/{nome} já existe — mantendo "
                  "(use --refazer para recriar, ou apague o arquivo).")
            continue
        gerar_imagem(nome, largura, altura, semente, prompt)

    print("2/2 Vinheta falada (ElevenLabs)…")
    destino = ASSETS / "vinheta.mp3"
    if destino.exists() and not refazer:
        print("  assets/vinheta.mp3 já existe — mantendo.")
    else:
        chave = os.environ.get("ELEVENLABS_API_KEY")
        voz = os.environ.get("ELEVENLABS_VOICE_ID")
        if not chave or not voz:
            print("  (pulada: defina ELEVENLABS_API_KEY e ELEVENLABS_VOICE_ID "
                  "e rode de novo.\n   Sem ela, a vinheta entra só com texto "
                  "animado na tela — também funciona.)")
        else:
            audio, alinhamento = nv.gerar_locucao_com_tempos(
                canal["vinheta"], chave, voz)
            destino.write_bytes(audio)
            (ASSETS / "vinheta-timestamps.json").write_text(
                json.dumps(alinhamento), encoding="utf-8")
            print("  → assets/vinheta.mp3 criado (gravada uma vez, "
                  "reaproveitada em todos os vídeos).")

    print("\nPronto! A vinheta (voz + avatar + botão Seguir) entra sozinha "
          "no fim de cada vídeo montado pelo ./montar_remotion.sh.")
    print("Use assets/avatar.png e assets/capa-youtube.png ao criar o canal "
          "no YouTube/TikTok/Instagram.")
    print("(Quer o nome escrito na capa? Abra a imagem no Canva e escreva "
          "por cima — fica perfeito, sem letra deformada de IA.)")


if __name__ == "__main__":
    main()

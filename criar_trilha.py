#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
criar_trilha.py — gera a TRILHA do canal com a IA de música do ElevenLabs
(Eleven Music) usando a MESMA chave da locução, e salva em
assets/musica.mp3. A partir daí, todo ./montar_remotion.sh usa essa
trilha automaticamente (é a trilha padrão do canal).

Clima calibrado pelas referências do Daniel: piano suave e emocional,
lento, nostálgico, sem bateria nem voz — trilha de fundo para reflexões.

Custo: ~US$ 0,15 por minuto de música, UMA vez (a trilha é reutilizada em
todos os vídeos). Precisa de plano pago do ElevenLabs (o Starter serve).

Uso (no Terminal do Mac):
    export ELEVENLABS_API_KEY=sua_chave
    python3 criar_trilha.py                 # ~75s de trilha
    python3 criar_trilha.py --segundos 120  # trilha mais longa
    python3 criar_trilha.py --refazer       # gera outra por cima da atual
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

import novo_video as nv

ASSETS = Path(__file__).resolve().parent / "assets"

# Prompt da trilha — o "DNA sonoro" do canal. Ajuste aqui se quiser outro
# clima (mais violão, mais cordas, mais melancólico...).
PROMPT_TRILHA = (
    "Soft, reverent, cinematic sacred ambient background music. Gentle "
    "solo piano with warm, airy string pads and a distant wordless choir "
    "pad underneath, hymn-like and worshipful. Very slow tempo, spacious "
    "and calm, tender, holy and hopeful, like light through a cathedral "
    "window. No drums, no percussion, no beat, no words or lyrics. Smooth, "
    "steady and seamless so it loops well as a background for reflective "
    "Christian biblical spoken-word videos."
)

# Vários climas (para --varias): cada um vira uma trilha em assets/trilhas/,
# e cada vídeo escolhe uma diferente sozinho. Todos no DNA do canal
# (lentos, sem bateria, sem voz, emotivos e loopáveis).
CLIMAS = {
    "piano": "Gentle solo piano, very slow and tender, warm, reverent and "
             "prayerful, spacious reverb.",
    "cordas": "Warm cinematic string ensemble, soft swells, slow and "
              "emotional, hopeful and worshipful.",
    "violao": "Soft fingerpicked acoustic guitar, intimate and calm, "
              "gentle and reverent.",
    "coro": "Distant wordless choir pad and soft strings, holy and "
            "cathedral-like, very slow, awe and peace (no words, no lyrics).",
    "harpa": "Delicate harp and soft glassy pads, serene and heavenly, "
             "slow, tender and healing.",
    "orgao": "Quiet sustained church organ pad with warm strings, sacred "
             "and solemn, spacious and slow.",
}
BASE_CLIMA = (" Very slow tempo, no drums, no percussion, no beat, no "
              "words or lyrics, smooth and seamless loop, sacred background "
              "music for reflective Christian biblical spoken-word videos.")


def compor_musica(chave, prompt, segundos):
    """Chama o Eleven Music e devolve os bytes do MP3 (ou encerra com uma
    mensagem clara se o plano não permitir)."""
    corpo = json.dumps({
        "prompt": prompt,
        "music_length_ms": int(segundos * 1000),
        "model_id": "music_v2",
        "force_instrumental": True,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128",
        data=corpo)
    req.add_header("Content-Type", "application/json")
    req.add_header("xi-api-key", chave)
    req.add_header("User-Agent", nv.USER_AGENT)
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "replace")[:600]
        if e.code in (401, 402, 403):
            nv.falha(
                "O ElevenLabs recusou a geração de música (código "
                f"{e.code}).\nO Eleven Music precisa de um plano pago ativo "
                "e com música liberada.\nAlternativa grátis: baixe uma faixa "
                "'Meditation'/'Calm piano' no Pixabay Music ou na Biblioteca "
                "de Áudio do YouTube e salve como assets/musica.mp3.\n"
                f"{detalhe}")
        nv.falha(f"O ElevenLabs respondeu {e.code}.\n{detalhe}")
    except urllib.error.URLError as e:
        nv.falha(f"Sem conexão com o ElevenLabs: {e.reason}")


def _arg_segundos(argv, padrao=75):
    """Lê --segundos N ou --segundos=N; senão devolve o padrão."""
    for i, a in enumerate(argv):
        if a.startswith("--segundos="):
            try:
                return int(a.split("=", 1)[1])
            except ValueError:
                return padrao
        if a == "--segundos" and i + 1 < len(argv) and argv[i + 1].isdigit():
            return int(argv[i + 1])
    return padrao


def main():
    import os
    refazer = "--refazer" in sys.argv
    varias = "--varias" in sys.argv
    segundos = max(10, min(_arg_segundos(sys.argv), 300))

    chave = os.environ.get("ELEVENLABS_API_KEY")
    if not chave:
        nv.falha("Defina a chave:  export ELEVENLABS_API_KEY=...")

    ASSETS.mkdir(exist_ok=True)

    # --varias: gera um repertório de climas em assets/trilhas/ (cada
    # vídeo escolhe uma diferente sozinho).
    if varias:
        pasta = ASSETS / "trilhas"
        pasta.mkdir(exist_ok=True)
        custo = 0.15 * segundos / 60 * len(CLIMAS)
        print(f"Compondo {len(CLIMAS)} trilhas de climas diferentes em "
              f"assets/trilhas/ (~{segundos}s cada, ~US$ {custo:.2f} no "
              "total)…")
        for nome, desc in CLIMAS.items():
            destino = pasta / f"trilha-{nome}.mp3"
            if destino.exists() and not refazer:
                print(f"  assets/trilhas/{destino.name} já existe — mantendo.")
                continue
            print(f"  compondo {nome}…")
            audio = compor_musica(chave, desc + BASE_CLIMA, segundos)
            destino.write_bytes(audio)
            print(f"  → {destino.name} ({len(audio) // 1024} KB)")
        print("Pronto! Cada vídeo vai escolher uma dessas trilhas sozinho.")
        return

    destino = ASSETS / "musica.mp3"
    if destino.exists() and not refazer:
        print("assets/musica.mp3 já existe — mantendo. Use --refazer para "
              "gerar outra por cima, ou --varias para um repertório inteiro.")
        return

    print(f"Compondo a trilha do canal (~{segundos}s, ~US$ "
          f"{0.15 * segundos / 60:.2f}) no Eleven Music…")
    audio = compor_musica(chave, PROMPT_TRILHA, segundos)
    destino.write_bytes(audio)
    print(f"→ assets/musica.mp3 criada ({len(audio) // 1024} KB).")
    print("Pronto! Ela entra sozinha como trilha de fundo em todo vídeo.")
    print("Dica: rode com --varias para gerar um REPERTÓRIO (cada vídeo "
          "pega uma diferente).")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
animar_auto.py — anima os quadros AUTOMATICAMENTE com o Grok Imagine (xAI):
manda cada pintura para a API de imagem→vídeo e salva o clipe em cenas/,
pronto para o montar_remotion.sh usar no lugar da imagem parada.

O que você precisa (uma vez):
    1. Conta em https://console.x.ai (dá créditos promocionais de US$ 25
       no cadastro — um clipe de 5s custa ~US$ 0,35, ou seja, ~70 clipes)
    2. Criar uma chave de API e exportar:
       export XAI_API_KEY=sua_chave

Uso:
    python3 animar_auto.py 2026-07-10-tema             # anima TODAS as cenas
    python3 animar_auto.py 2026-07-10-tema --cenas 1,3 # só as cenas 1 e 3
    python3 animar_auto.py 2026-07-10-tema --duracao 5 # segundos por clipe

Com a XAI_API_KEY exportada, o novo_video.py chama este script sozinho no
fim da etapa de imagens — o fluxo inteiro vira: tema → vídeo animado.
Retomável: cena que já tem clipe .mp4 é pulada. Sem XAI_API_KEY, use o
caminho grátis manual: python3 animar_cenas.py (apps Kling/Hailuo/Luma).
"""

import base64
import json
import os
import sys
import time
from pathlib import Path

import novo_video as nv
from animar_cenas import achar_pasta, gerar_prompts_de_movimento

MODELO_VIDEO = "grok-imagine-video-1.5"
DURACAO_PADRAO = 5           # segundos por clipe (o Remotion faz loop)


def animar_cena(cena, pasta, chave, duracao):
    nome = nv.nome_da_cena(cena)
    imagem = pasta / "cenas" / f"{nome}.png"
    destino = pasta / "cenas" / f"{nome}-anim.mp4"
    if destino.exists():
        print(f"    {destino.name} já existe — mantendo.")
        return True
    if not imagem.exists():
        print(f"    {imagem.name} não existe — rode o novo_video.py antes.")
        return False

    b64 = base64.b64encode(imagem.read_bytes()).decode()
    corpo = {"model": MODELO_VIDEO,
             "prompt": cena.get("prompt_animacao", "Gentle subtle motion, "
                                "slow clouds, soft breeze, static camera."),
             "image": {"url": f"data:image/png;base64,{b64}"},
             "duration": duracao}
    resposta = nv.http_json("https://api.x.ai/v1/videos/generations",
                            corpo=corpo,
                            cabecalhos={"Authorization": f"Bearer {chave}"})
    pedido = resposta.get("request_id") or resposta.get("id")
    if not pedido:
        print(f"    cena {cena['n']:02d}: resposta inesperada da API: "
              f"{json.dumps(resposta)[:300]}")
        return False

    # A geração leva ~1-2 min; consultamos até ficar pronta.
    for _ in range(90):
        time.sleep(5)
        estado = nv.http_json(f"https://api.x.ai/v1/videos/{pedido}",
                              cabecalhos={"Authorization": f"Bearer {chave}"})
        status = estado.get("status")
        if status in ("done", "succeeded", "completed"):
            video = (estado.get("video") or {})
            url = video.get("url") or estado.get("url")
            b64v = video.get("b64_json")
            dados = (base64.b64decode(b64v) if b64v
                     else nv.http_bytes(url) if url else None)
            if not dados:
                print(f"    cena {cena['n']:02d}: pronta mas sem vídeo na "
                      "resposta — rode de novo.")
                return False
            destino.write_bytes(dados)
            print(f"    {destino.name} criado ({len(dados) // 1024} KB).")
            return True
        if status in ("failed", "expired", "error"):
            print(f"    cena {cena['n']:02d}: a geração falhou ({status}) — "
                  "rode de novo para tentar outra vez.")
            return False
    print(f"    cena {cena['n']:02d}: tempo esgotado — rode de novo.")
    return False


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        nv.falha("Informe a pasta do vídeo. Ex.:\n"
                 "  python3 animar_auto.py 2026-07-10-tema")
    pasta = achar_pasta(args[0])

    chave = os.environ.get("XAI_API_KEY")
    if not chave:
        nv.falha("Defina a chave do Grok:  export XAI_API_KEY=...\n"
                 "(crie em console.x.ai — vem com créditos promocionais.\n"
                 " Sem chave, use o caminho grátis: python3 animar_cenas.py)")

    duracao = DURACAO_PADRAO
    so_cenas = None
    for arg in sys.argv[1:]:
        if arg.startswith("--duracao"):
            duracao = int(arg.split("=")[1]) if "=" in arg else duracao
        if arg.startswith("--cenas="):
            so_cenas = {int(n) for n in arg.split("=")[1].split(",")}

    arquivo_cenas = pasta / "cenas.json"
    if not arquivo_cenas.exists():
        nv.falha("cenas.json não existe — rode o novo_video.py primeiro.")
    dados = json.loads(arquivo_cenas.read_text(encoding="utf-8"))

    chaves_texto = {"groq": os.environ.get("GROQ_API_KEY"),
                    "gemini": os.environ.get("GEMINI_API_KEY")}
    if chaves_texto["groq"] or chaves_texto["gemini"]:
        dados["cenas"] = gerar_prompts_de_movimento(dados["cenas"], chaves_texto)
        arquivo_cenas.write_text(json.dumps(dados, ensure_ascii=False, indent=2),
                                 encoding="utf-8")

    cenas = dados["cenas"]
    if so_cenas:
        cenas = [c for c in cenas if c["n"] in so_cenas]
    print(f"Animando {len(cenas)} cenas no Grok Imagine "
          f"({duracao}s por clipe, ~US$ {0.07 * duracao:.2f} cada)…")
    ok = sum(1 for c in cenas if animar_cena(c, pasta, chave, duracao))
    print(f"\n{ok}/{len(cenas)} clipes prontos. Agora monte o vídeo:")
    print(f"  ./montar_remotion.sh \"{pasta.name}\"")


if __name__ == "__main__":
    main()

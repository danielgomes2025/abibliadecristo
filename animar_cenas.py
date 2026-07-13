#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
animar_cenas.py — etapa opcional entre o novo_video.py e o montar_remotion.sh:
anima os quadros de verdade (a pintura ganha vida, não só movimento de câmera).

Não existe (ainda) serviço de imagem→vídeo grátis e sem cartão com API.
Então o fluxo é semi-automático, usando os créditos GRÁTIS diários dos
apps (Kling ~66 créditos/dia, Hailuo, Luma — login por e-mail, sem cartão):

  1. Este script cria, com o Groq, um PROMPT DE MOVIMENTO sob medida para
     cada cena (brisa, nuvens, o personagem respira…) e escreve o passo a
     passo em  ANIMAR.md  dentro da pasta do vídeo.
  2. Você abre o site (ex.: klingai.com), sobe a imagem da cena, cola o
     prompt, baixa o clipe.
  3. Salva o clipe na pasta cenas/ com o nome que o ANIMAR.md indica
     (ex.: cena-03-anim.mp4).
  4. Roda o ./montar_remotion.sh normalmente: ele DETECTA os clipes e usa
     no lugar das imagens paradas (o que não tiver clipe continua com o
     movimento de câmera do Remotion).

Anime só as cenas que valem a pena (a 1ª do gancho e as mais emocionais):
2-3 clipes já mudam completamente a sensação do vídeo.

Uso:
    python3 animar_cenas.py 2026-07-10-tema-do-video
    python3 animar_cenas.py 2026-07-10-tema-do-video --abrir   # abre as pastas
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import novo_video as nv

AQUI = Path(__file__).resolve().parent

SITES = """- Kling — klingai.com (≈66 créditos grátis/dia ≈ 6 clipes de 5s)
- Hailuo — hailuoai.video (créditos grátis diários)
- Luma — lumalabs.ai/dream-machine (cota grátis)"""


def achar_pasta(alvo):
    caminho = Path(alvo)
    if caminho.is_dir():
        return caminho.resolve()
    caminho = AQUI / "videos" / alvo
    if caminho.is_dir():
        return caminho
    nv.falha(f"Pasta do vídeo não encontrada: {alvo}")


def gerar_prompts_de_movimento(cenas, chaves):
    """Um prompt de animação curto por cena, feito para imagem→vídeo:
    movimento sutil, sem mudar a pintura nem inventar elementos."""
    pendentes = [c for c in cenas if not c.get("prompt_animacao")]
    for inicio in range(0, len(pendentes), nv.CENAS_POR_LOTE):
        lote = pendentes[inicio:inicio + nv.CENAS_POR_LOTE]
        lista = "\n".join(f'{c["n"]}: "{c["prompt_imagem"]}"' for c in lote)
        prompt = f"""Cada linha abaixo descreve uma pintura gouache de livro ilustrado
(cena de um vídeo contemplativo). Para CADA uma, escreva um prompt de
ANIMAÇÃO imagem→vídeo EM INGLÊS, de 1-2 frases, para dar vida sutil à
pintura SEM mudar nada nela:
- movimento delicado e lento (gentle, slow, subtle): brisa nas flores e
  roupas, nuvens deslizando, água ondulando, luz tremulando, pássaros ao
  longe; se houver personagem, micro-movimentos (respira, pisca, vira a
  cabeça devagar, dá um passo calmo).
- a câmera quase parada (static camera ou slow push-in).
- proibido: aparecer coisas novas, mudar o estilo, movimentos rápidos,
  cortes.

CENAS:
{lista}

Responda APENAS com um JSON válido neste formato:
{{"cenas": [{{"n": número, "prompt_animacao": "..."}}, ...]}}"""
        resposta = nv.ia_json(prompt, chaves)
        itens = resposta.get("cenas", []) if isinstance(resposta, dict) else resposta
        por_n = {item["n"]: item for item in itens}
        for cena in lote:
            item = por_n.get(cena["n"], {})
            cena["prompt_animacao"] = item.get(
                "prompt_animacao",
                "Gentle breeze, clouds drifting slowly, soft light "
                "flickering, static camera, subtle painterly motion.")
        print(f"    prompts de movimento das cenas {lote[0]['n']}-{lote[-1]['n']} prontos.")
    return cenas


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        nv.falha("Informe a pasta do vídeo. Ex.:\n"
                 "  python3 animar_cenas.py 2026-07-10-tema")
    pasta = achar_pasta(args[0])
    arquivo_cenas = pasta / "cenas.json"
    if not arquivo_cenas.exists():
        nv.falha("cenas.json não existe — rode o novo_video.py primeiro.")

    chaves = {"groq": os.environ.get("GROQ_API_KEY"),
              "gemini": os.environ.get("GEMINI_API_KEY")}
    if not chaves["groq"] and not chaves["gemini"]:
        nv.falha("Defina a chave de texto:  export GROQ_API_KEY=...")

    dados = json.loads(arquivo_cenas.read_text(encoding="utf-8"))
    cenas = gerar_prompts_de_movimento(dados["cenas"], chaves)
    dados["cenas"] = cenas
    arquivo_cenas.write_text(json.dumps(dados, ensure_ascii=False, indent=2),
                             encoding="utf-8")

    linhas = [f"# Animar os quadros — {pasta.name}", "",
              "Sites com créditos grátis diários (login por e-mail, sem cartão):",
              "", SITES, "",
              "Para cada cena que você quiser animar (2-3 já transformam o vídeo;",
              "comece pela cena 01, que é o gancho):", "",
              "1. Suba a imagem da cena (pasta `cenas/`) no site",
              "2. Cole o prompt de movimento abaixo",
              "3. Baixe o clipe e salve na pasta `cenas/` com o NOME INDICADO",
              "4. Rode `./montar_remotion.sh` — os clipes entram sozinhos", ""]
    for cena in cenas:
        nome = nv.nome_da_cena(cena)
        clipe_existente = sorted((pasta / "cenas").glob(f"cena-{cena['n']:02d}-*.mp4"))
        status = " ✅ (já tem clipe)" if clipe_existente else ""
        linhas += [f"## Cena {cena['n']:02d}{status}",
                   f"- **Imagem:** `cenas/{nome}.png`",
                   f"- **Salvar o clipe como:** `cenas/{nome}-anim.mp4`",
                   f"- **Prompt de movimento:**", "",
                   f"```", cena.get("prompt_animacao", ""), "```", ""]
    destino = pasta / "ANIMAR.md"
    destino.write_text("\n".join(linhas), encoding="utf-8")
    print(f"\n→ {destino.name} criado na pasta do vídeo, com o passo a passo")
    print("  e o prompt de movimento de cada cena.")
    print("Depois de salvar os clipes em cenas/, rode o montar_remotion.sh —")
    print("cena com clipe usa o clipe; cena sem clipe segue com o movimento")
    print("de câmera do Remotion.")

    if "--abrir" in sys.argv:
        subprocess.run(["open", str(pasta / "cenas")], check=False)
        subprocess.run(["open", str(destino)], check=False)


if __name__ == "__main__":
    main()

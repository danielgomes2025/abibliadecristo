#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
montar_video.py — monta o rascunho do vídeo automaticamente com ffmpeg:
corta cada cena exatamente no timestamp calculado pelo novo_video.py,
junta tudo com a locução e (opcional) queima as legendas.

Se existir um clipe animado com o mesmo nome da imagem (ex.:
cenas/cena-03-0m12s.mp4, animado no Google Flow), ele é usado no lugar
da imagem parada. Cenas sem clipe entram como imagem com zoom suave.

Uso (dentro da pasta do projeto):
    python3 montar_video.py 2026-07-09-tema-do-video
    python3 montar_video.py 2026-07-09-tema-do-video --legendas

Precisa do ffmpeg instalado:
    macOS:  brew install ffmpeg
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

FPS = 30
RESOLUCOES = {"9:16": (1080, 1920), "16:9": (1920, 1080)}


def falha(msg):
    print(f"\n[ERRO] {msg}")
    sys.exit(1)


def rodar_ffmpeg(argumentos):
    comando = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + argumentos
    resultado = subprocess.run(comando, capture_output=True, text=True)
    if resultado.returncode != 0:
        falha(f"ffmpeg falhou:\n{' '.join(comando)}\n{resultado.stderr[-800:]}")


def achar_midia(pasta_cenas, cena):
    """Prefere o clipe animado (.mp4); senão usa a imagem (.png)."""
    prefixo = f"cena-{cena['n']:02d}-"
    clipes = sorted(pasta_cenas.glob(prefixo + "*.mp4"))
    if clipes:
        return clipes[0], True
    imagens = sorted(pasta_cenas.glob(prefixo + "*.png"))
    if imagens:
        return imagens[0], False
    return None, False


def segmento_de_imagem(origem, duracao, largura, altura, destino):
    """Imagem parada vira clipe com zoom-in bem suave (efeito Ken Burns)."""
    quadros = max(int(round(duracao * FPS)), 1)
    filtro = (
        f"scale={largura * 2}:{altura * 2}:force_original_aspect_ratio=increase,"
        f"crop={largura * 2}:{altura * 2},"
        f"zoompan=z='1+0.04*on/{quadros}':d={quadros}"
        f":x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':s={largura}x{altura}:fps={FPS},"
        f"format=yuv420p")
    rodar_ffmpeg(["-loop", "1", "-t", f"{duracao:.3f}", "-i", str(origem),
                  "-vf", filtro, "-t", f"{duracao:.3f}",
                  "-c:v", "libx264", "-preset", "fast", "-an", str(destino)])


def segmento_de_clipe(origem, duracao, largura, altura, destino):
    """Clipe animado: ajusta ao tamanho e à duração da cena (repete se
    for mais curto que ela)."""
    filtro = (f"scale={largura}:{altura}:force_original_aspect_ratio=increase,"
              f"crop={largura}:{altura},fps={FPS},format=yuv420p")
    rodar_ffmpeg(["-stream_loop", "-1", "-i", str(origem),
                  "-t", f"{duracao:.3f}", "-vf", filtro,
                  "-c:v", "libx264", "-preset", "fast", "-an", str(destino)])


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Monta o rascunho do vídeo (cenas + locução + legendas).")
    parser.add_argument("video", help="nome (ou caminho) da pasta do vídeo em videos/")
    parser.add_argument("--legendas", action="store_true",
                        help="queima as legendas .srt no vídeo")
    opcoes = parser.parse_args()

    if not shutil.which("ffmpeg"):
        falha("ffmpeg não encontrado. No Mac:  brew install ffmpeg")

    base = Path(__file__).resolve().parent
    pasta = Path(opcoes.video)
    if not pasta.is_dir():
        pasta = base / "videos" / opcoes.video
    if not pasta.is_dir():
        falha(f"Pasta não encontrada: {opcoes.video}")

    arquivo_cenas = pasta / "cenas.json"
    audio = pasta / "locucao.mp3"
    if not arquivo_cenas.exists() or not audio.exists():
        falha("Rode antes o novo_video.py até o fim (preciso de cenas.json e locucao.mp3).")

    dados = json.loads(arquivo_cenas.read_text(encoding="utf-8"))
    cenas = dados["cenas"]
    largura, altura = RESOLUCOES.get(dados.get("proporcao", "9:16"), (1080, 1920))

    oficina = pasta / ".montagem"
    oficina.mkdir(exist_ok=True)

    print(f"Montando {len(cenas)} cenas em {largura}x{altura}…")
    segmentos = []
    animadas = 0
    for cena in cenas:
        origem, animada = achar_midia(pasta / "cenas", cena)
        if not origem:
            falha(f"Não achei imagem nem clipe da cena {cena['n']:02d} na pasta cenas/.\n"
                  "Rode o novo_video.py de novo para gerar as que faltam.")
        proxima = cenas[cena["n"]] if cena["n"] < len(cenas) else None
        fim = proxima["inicio"] if proxima else cena["fim"] + 0.5
        duracao = max(fim - cena["inicio"], 0.5)
        destino = oficina / f"seg-{cena['n']:02d}.mp4"
        if animada:
            segmento_de_clipe(origem, duracao, largura, altura, destino)
            animadas += 1
        else:
            segmento_de_imagem(origem, duracao, largura, altura, destino)
        segmentos.append(destino)
        print(f"    cena {cena['n']:02d} ({'clipe animado' if animada else 'imagem'}, "
              f"{duracao:.1f}s) pronta.")

    lista = oficina / "lista.txt"
    lista.write_text("".join(f"file '{s.name}'\n" for s in segmentos),
                     encoding="utf-8")
    trilha_video = oficina / "video-sem-audio.mp4"
    rodar_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(lista),
                  "-c", "copy", str(trilha_video)])

    saida = pasta / "rascunho.mp4"
    argumentos = ["-i", str(trilha_video), "-i", str(audio)]
    if opcoes.legendas and (pasta / "legendas.srt").exists():
        estilo = ("FontSize=14,Bold=1,PrimaryColour=&H00FFFFFF,"
                  "OutlineColour=&H80000000,Outline=2,MarginV=60")
        srt = str((pasta / "legendas.srt").resolve()).replace("\\", "/").replace(":", "\\:")
        argumentos += ["-vf", f"subtitles='{srt}':force_style='{estilo}'",
                       "-c:v", "libx264", "-preset", "fast"]
    else:
        argumentos += ["-c:v", "copy"]
    argumentos += ["-c:a", "aac", "-b:a", "192k", "-shortest", str(saida)]
    rodar_ffmpeg(argumentos)

    shutil.rmtree(oficina, ignore_errors=True)
    print(f"\nRascunho pronto: {saida}")
    print(f"  {animadas} cena(s) com clipe animado, "
          f"{len(cenas) - animadas} com imagem + zoom suave.")
    print("Falta só o toque final no CapCut: música de fundo (-20 dB) e revisão.")


if __name__ == "__main__":
    main()

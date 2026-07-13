#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
proximos_temas.py — mostra os próximos temas do TEMAS.md que você ainda
NÃO gerou, já com os comandos prontos para colar. Ideal para a rotina de
2 vídeos por dia.

Uso (no Terminal do Mac):
    python3 proximos_temas.py         # os próximos 2 temas
    python3 proximos_temas.py 4       # os próximos 4
"""

import datetime
import re
import sys
from pathlib import Path

import novo_video as nv

AQUI = Path(__file__).resolve().parent


def temas_do_arquivo():
    txt = (AQUI / "TEMAS.md").read_text(encoding="utf-8")
    temas = []
    for linha in txt.splitlines():
        m = re.match(r"\s*\d+\.\s+(.+)", linha)
        if m:
            temas.append(m.group(1).strip())
    return temas


def ja_gerado(tema):
    """Um tema já foi feito se existe uma pasta em videos/ terminando com
    o slug dele (qualquer data)."""
    alvo = nv.slug(tema)
    pasta = AQUI / "videos"
    if not pasta.is_dir():
        return False
    return any(p.is_dir() and p.name.endswith("-" + alvo)
               for p in pasta.iterdir())


def main():
    quantos = 2
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        quantos = int(sys.argv[1])

    temas = temas_do_arquivo()
    pendentes = [t for t in temas if not ja_gerado(t)]
    feitos = len(temas) - len(pendentes)

    print(f"TEMAS.md: {len(temas)} temas | {feitos} já feitos | "
          f"{len(pendentes)} restando.\n")
    if not pendentes:
        print("Você já rodou todos! Acrescente novos no TEMAS.md. 🎉")
        return

    hoje = datetime.date.today().isoformat()
    print(f"Próximos {min(quantos, len(pendentes))} para gravar hoje:\n")
    for tema in pendentes[:quantos]:
        pasta = f"{hoje}-{nv.slug(tema)}"
        print(f'  # {tema}')
        print(f'  python3 novo_video.py "{tema}"')
        print(f'  ./montar_remotion.sh "{pasta}"\n')


if __name__ == "__main__":
    main()

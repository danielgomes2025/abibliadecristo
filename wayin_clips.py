#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wayin_clips.py — corta um vídeo longo em vários clipes curtos com legendas
animadas, usando a API do WayinVideo (wayin.ai).

Uso típico no canal: você publica o vídeo longo no YouTube e passa o link
aqui; o Wayin encontra os melhores momentos, corta em clipes 9:16 com
legendas animadas e devolve os links para baixar — cada clipe já vem com
título, descrição e tags. Um vídeo longo vira uma semana de shorts.

ATENÇÃO — custo: as chamadas de API do Wayin consomem "API Units",
compradas à parte no painel (os créditos do plano do site NÃO valem para
a API). Para não gastar à toa, o script roda primeiro em modo "prévia"
(só analisa e lista os momentos, sem renderizar). Use --exportar para
renderizar de verdade.

Uso:
    export WAYIN_API_KEY=sua_chave_aqui
    python3 wayin_clips.py "https://www.youtube.com/watch?v=SEU_VIDEO"
    python3 wayin_clips.py "https://..." --exportar
    python3 wayin_clips.py --resultado proj_abc123

Documentação: https://wayin.ai/api-docs/
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "https://wayinvideo-api.wayin.ai/api/v2"
ESTILO_LEGENDA = "word-focus"   # outros: smart-bg-focus, box-highlight, underline-focus
                                 # (veja wayin.ai/api-docs/subtitles-style/)


def falha(msg):
    print(f"\n[ERRO] {msg}")
    sys.exit(1)


def chamar(metodo, caminho, corpo=None):
    chave = os.environ.get("WAYIN_API_KEY")
    if not chave:
        falha("Defina a variável WAYIN_API_KEY (painel da API em wayin.ai).")
    req = urllib.request.Request(
        BASE + caminho,
        data=json.dumps(corpo).encode("utf-8") if corpo else None,
        method=metodo)
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {chave}")
    req.add_header("x-wayinvideo-api-version", "v2")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "replace")[:600]
        if e.code == 403:
            falha("Chave recusada (403). Confira a WAYIN_API_KEY no painel "
                  f"da API do Wayin.\n{detalhe}")
        falha(f"A API do Wayin respondeu {e.code}:\n{detalhe}")
    except urllib.error.URLError as e:
        falha(f"Sem conexão com a API do Wayin: {e.reason}")


def mostrar_resultado(dados):
    print(json.dumps(dados, ensure_ascii=False, indent=2))
    clipes = (dados.get("clips") or dados.get("result", {}).get("clips") or [])
    if clipes:
        print(f"\n{len(clipes)} clipe(s):")
        for i, clipe in enumerate(clipes, 1):
            titulo = clipe.get("title", "(sem título)")
            link = clipe.get("download_url") or clipe.get("export_url") or ""
            print(f"  {i}. {titulo}")
            if link:
                print(f"     baixar: {link}")
    uso = dados.get("cost_usage")
    if uso is not None:
        print(f"\nAPI Units consumidas nesta tarefa: {uso}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Corta um vídeo longo em clipes com legendas animadas (WayinVideo).")
    parser.add_argument("video_url", nargs="?",
                        help="link do vídeo (YouTube ou URL pública de arquivo)")
    parser.add_argument("--exportar", action="store_true",
                        help="renderiza os clipes (consome mais API Units); "
                             "sem esta opção só lista os melhores momentos")
    parser.add_argument("--duracao", type=int, default=60,
                        help="duração alvo de cada clipe, em segundos (padrão 60)")
    parser.add_argument("--resultado", metavar="TASK_ID",
                        help="só consulta o resultado de uma tarefa já criada")
    opcoes = parser.parse_args()

    if opcoes.resultado:
        mostrar_resultado(chamar("GET", f"/clips/results/{opcoes.resultado}"))
        return

    if not opcoes.video_url:
        falha('Informe o link do vídeo. Exemplo:\n'
              '  python3 wayin_clips.py "https://www.youtube.com/watch?v=..."')

    corpo = {"video_url": opcoes.video_url,
             "project_name": "abibliadecristo",
             "target_duration": opcoes.duracao,
             "enable_export": opcoes.exportar}
    if opcoes.exportar:
        corpo.update({"ratio": "9:16",
                      "enable_caption": True,
                      "cc_style_tpl": ESTILO_LEGENDA})

    modo = "com exportação (renderiza os clipes)" if opcoes.exportar \
        else "prévia (só encontra os momentos, mais barato)"
    print(f"Criando tarefa de clipping — {modo}…")
    tarefa = chamar("POST", "/clips", corpo)
    task_id = tarefa.get("task_id") or tarefa.get("id") or tarefa.get("project_id")
    print(f"Tarefa criada: {task_id} (status: {tarefa.get('status', '?')})")
    if not task_id:
        falha("Não recebi o ID da tarefa. Resposta completa:\n"
              + json.dumps(tarefa, ensure_ascii=False, indent=2))

    print("Aguardando o processamento (consulta a cada 30s — pode fechar com")
    print(f"Ctrl+C e conferir depois com:  python3 wayin_clips.py --resultado {task_id})")
    while True:
        time.sleep(30)
        dados = chamar("GET", f"/clips/results/{task_id}")
        status = str(dados.get("status", "")).upper()
        print(f"  status: {status}")
        if status in ("SUCCEEDED", "SUCCESS", "COMPLETED"):
            mostrar_resultado(dados)
            return
        if status in ("FAILED", "ERROR", "CANCELLED"):
            falha("A tarefa falhou no Wayin:\n"
                  + json.dumps(dados, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

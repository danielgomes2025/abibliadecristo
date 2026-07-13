#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
preparar_props.py — lê os dados de um vídeo já gerado (cenas.json +
locucao-timestamps.json + imagens/clipes da pasta cenas/) e escreve o
remotion-props.json que o projeto Remotion usa para montar o final.mp4.

Roda automaticamente dentro do montar_remotion.sh; você raramente precisa
chamá-lo à mão.

Uso:
    python3 preparar_props.py caminho/para/videos/2026-07-09-tema
"""

import json
import math
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

FPS = 30
RESOLUCOES = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
MAX_PALAVRAS_LEGENDA = 4      # palavras por "cartão" de legenda na tela
VOLUME_MUSICA = 0.19          # +2 dB em relação a 0.15 (pedido do Daniel)


def falha(msg):
    print(f"\n[ERRO] {msg}")
    sys.exit(1)


def palavras_com_tempos(alinhamento):
    """Reconstrói cada palavra falada e o instante em que começa/termina,
    a partir do alinhamento por caractere que o ElevenLabs devolve."""
    chars = alinhamento["characters"]
    inicios = alinhamento["character_start_times_seconds"]
    fins = alinhamento["character_end_times_seconds"]
    palavras, atual = [], None
    for ch, ini, fim in zip(chars, inicios, fins):
        if ch.isspace():
            if atual:
                palavras.append(atual)
                atual = None
            continue
        if atual is None:
            atual = {"text": ch, "start": round(ini, 3), "end": round(fim, 3)}
        else:
            atual["text"] += ch
            atual["end"] = round(fim, 3)
    if atual:
        palavras.append(atual)
    return palavras


def agrupar_legendas(palavras):
    """Junta as palavras em cartões curtos (até MAX_PALAVRAS_LEGENDA),
    quebrando ao fim de frase para o cartão não misturar duas ideias."""
    cartoes, atual = [], []
    for p in palavras:
        atual.append(p)
        fim_de_frase = p["text"][-1:] in ".!?…:"
        if len(atual) >= MAX_PALAVRAS_LEGENDA or fim_de_frase:
            cartoes.append(atual)
            atual = []
    if atual:
        cartoes.append(atual)

    legendas = []
    for grupo in cartoes:
        legendas.append({
            "start": grupo[0]["start"],
            "end": grupo[-1]["end"],       # ajustado abaixo para não piscar
            "words": grupo,
        })
    # Mantém cada cartão na tela até o próximo começar (some os "buracos"
    # durante pausas curtas da voz).
    for i in range(len(legendas) - 1):
        legendas[i]["end"] = legendas[i + 1]["start"]
    if legendas:
        legendas[-1]["end"] = legendas[-1]["words"][-1]["end"] + 0.5
    return legendas


def duracao_do_clipe(caminho):
    """Duração em segundos de um áudio/vídeo. Tenta o ffprobe; se não
    existir (alguns Macs só têm o ffmpeg), lê a duração da saída do
    próprio ffmpeg. Assim a medição nunca falha e nada é cortado."""
    caminho = Path(caminho)
    if not caminho.exists():
        return None
    if shutil.which("ffprobe"):
        try:
            saida = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", str(caminho)],
                capture_output=True, text=True, timeout=30)
            return round(float(saida.stdout.strip()), 3)
        except (ValueError, subprocess.SubprocessError):
            pass
    if shutil.which("ffmpeg"):
        try:
            saida = subprocess.run(["ffmpeg", "-i", str(caminho)],
                                   capture_output=True, text=True, timeout=30)
            m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", saida.stderr)
            if m:
                h, mi, s = m.groups()
                return round(int(h) * 3600 + int(mi) * 60 + float(s), 3)
        except (ValueError, subprocess.SubprocessError):
            pass
    return None


def achar_midia(pasta_cenas, n):
    """Para a cena n, acha a imagem (.png) e o clipe animado (.mp4), se houver."""
    prefixo = f"cena-{n:02d}-"
    pngs = sorted(pasta_cenas.glob(prefixo + "*.png"))
    mp4s = sorted(pasta_cenas.glob(prefixo + "*.mp4"))
    imagem = f"cenas/{pngs[0].name}" if pngs else None
    clipe = f"cenas/{mp4s[0].name}" if mp4s else None
    dur = duracao_do_clipe(mp4s[0]) if mp4s else None
    return imagem, clipe, dur


def achar_musica(pasta):
    """Acha a trilha na pasta do vídeo: qualquer áudio que não seja a
    locução serve (musica.mp3, trilha.m4a, o-nome-que-vier.wav…).
    Se houver mais de um, prefere os nomes óbvios. Formatos que não são
    .mp3 são convertidos (o navegador do Remotion nem sempre toca .m4a)."""
    extensoes = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac"}
    preferidos = {"musica", "trilha", "music", "soundtrack", "som", "audio"}
    candidatos = [f for f in sorted(pasta.iterdir())
                  if f.suffix.lower() in extensoes
                  and not f.name.startswith("locucao")
                  and f.name not in ("musica-convertida.mp3", "_vinheta.mp3")]
    escolhido = None
    for f in candidatos:
        if f.stem.lower() in preferidos:
            escolhido = f
            break
    if not escolhido:
        escolhido = candidatos[0] if candidatos else None
    if not escolhido:
        return None
    # mp3/wav/ogg o navegador do Remotion toca direto — usa como está,
    # SEM depender do ffmpeg (o Mac do Daniel não tem).
    if escolhido.suffix.lower() in {".mp3", ".wav", ".ogg"}:
        return escolhido.name
    # m4a/aac/flac às vezes não tocam no Chromium: converte se houver
    # ffmpeg; se não houver, tenta usar como está (em vez de travar).
    if not shutil.which("ffmpeg"):
        print(f"    (trilha {escolhido.name}: sem ffmpeg para converter — "
              "usando como está; se ficar muda, prefira .mp3 ou .wav)")
        return escolhido.name
    convertida = pasta / "musica-convertida.mp3"
    if not convertida.exists():
        print(f"    convertendo a trilha {escolhido.name} para .mp3…")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                        "-i", str(escolhido), "-codec:a", "libmp3lame",
                        "-q:a", "3", str(convertida)], check=True)
    return convertida.name


def _trilhas_disponiveis(assets):
    """Todas as trilhas do canal: primeiro as da pasta assets/trilhas/
    (o repertório para variar), depois a única assets/musica.* /trilha.*
    (compatibilidade). Ordenadas por nome, para a escolha ser estável."""
    extensoes = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac"}
    trilhas = []
    pasta_trilhas = assets / "trilhas"
    if pasta_trilhas.is_dir():
        trilhas += [f for f in sorted(pasta_trilhas.iterdir())
                    if f.suffix.lower() in extensoes]
    trilhas += [f for f in sorted(assets.iterdir())
                if f.suffix.lower() in extensoes
                and f.stem.lower() in {"musica", "trilha", "music"}]
    return trilhas


def trilha_padrao(pasta):
    """Sem trilha na pasta do vídeo? Escolhe uma do repertório do canal.
    Coloque VÁRIAS músicas em assets/trilhas/ e cada vídeo pega uma
    diferente (escolha fixa por vídeo — o mesmo vídeo sempre usa a mesma).
    Sem a pasta trilhas/, cai na única assets/musica.* como antes."""
    assets = Path(__file__).resolve().parent / "assets"
    if not assets.is_dir():
        return None
    trilhas = _trilhas_disponiveis(assets)
    if not trilhas:
        return None
    # Escolha estável por vídeo: o mesmo tema sempre recebe a mesma
    # trilha, mas temas diferentes recebem trilhas diferentes.
    escolhida = trilhas[zlib.crc32(pasta.name.encode("utf-8")) % len(trilhas)]
    # Limpa trilha padrão de uma montagem anterior (evita pegar a antiga).
    for velho in pasta.glob("_trilha-padrao.*"):
        velho.unlink(missing_ok=True)
    destino = pasta / f"_trilha-padrao{escolhida.suffix.lower()}"
    shutil.copy2(escolhida, destino)
    print(f"    (trilha do canal: {escolhida.name} — {len(trilhas)} "
          f"disponíveis em assets/)")
    return achar_musica(pasta)             # converte p/ mp3 se preciso


def duracao_por_timestamps(arquivo):
    """Duração de uma fala a partir do JSON de timestamps do ElevenLabs
    (instante do último caractere). Não precisa de ffmpeg."""
    try:
        a = json.loads(Path(arquivo).read_text(encoding="utf-8"))
        fins = (a.get("character_end_times_seconds")
                or a.get("normalized_alignment", {})
                .get("character_end_times_seconds"))
        return round(float(fins[-1]), 3) if fins else None
    except (OSError, ValueError, KeyError, IndexError):
        return None


def montar_outro(pasta, total):
    """Monta a vinheta final ('curta e siga…') a partir do canal.json e
    dos assets/ do kit. Copia avatar e áudio para a pasta do vídeo (o
    Remotion só enxerga arquivos de lá). Sem canal.json, sem vinheta."""
    raiz = Path(__file__).resolve().parent
    arquivo = raiz / "canal.json"
    if not arquivo.exists():
        return None
    canal = json.loads(arquivo.read_text(encoding="utf-8"))
    assets = raiz / "assets"

    audio = None
    # Fallback bem generoso (12s): se a medição falhar, é MUITO melhor
    # sobrar tempo do que cortar a fala da vinheta.
    segundos = float(canal.get("segundos_vinheta", 12.0))
    origem_audio = assets / "vinheta.mp3"
    if origem_audio.exists():
        shutil.copy2(origem_audio, pasta / "_vinheta.mp3")
        audio = "_vinheta.mp3"
        # Mede a duração da voz SEM depender do ffmpeg: usa os timestamps
        # que o ElevenLabs devolveu ao gravar a vinheta (o instante do
        # último caractere = fim da fala). Só cai no ffmpeg se faltar.
        dur = duracao_por_timestamps(assets / "vinheta-timestamps.json")
        if dur is None:
            dur = duracao_do_clipe(origem_audio)
        if dur:
            segundos = dur + 2.0          # respiro largo depois da fala
        print(f"    vinheta: {round(dur, 1) if dur else '?'}s de fala, "
              f"{segundos:.1f}s reservados no vídeo (nunca corta a fala).")

    avatar = None
    origem_avatar = assets / "avatar.png"
    if origem_avatar.exists():
        shutil.copy2(origem_avatar, pasta / "_avatar.png")
        avatar = "_avatar.png"

    return {"from": round(total, 3), "seconds": round(segundos, 3),
            "nome": canal.get("nome", ""), "arroba": canal.get("arroba", ""),
            # frase_tela vazia no canal.json = vinheta sem texto extra
            # (só avatar, nome, @ e o botão Seguir) — pedido do Daniel.
            "frase": canal.get("frase_tela", ""),
            "audio": audio, "avatar": avatar}


def main():
    if len(sys.argv) < 2:
        falha("Informe a pasta do vídeo. Ex.:\n"
              "  python3 preparar_props.py videos/2026-07-09-tema")
    pasta = Path(sys.argv[1]).resolve()
    arquivo_cenas = pasta / "cenas.json"
    arquivo_tempos = pasta / "locucao-timestamps.json"
    if not arquivo_cenas.exists() or not arquivo_tempos.exists():
        falha("Faltam cenas.json ou locucao-timestamps.json — rode antes o "
              "novo_video.py até o fim para esta pasta.")

    dados = json.loads(arquivo_cenas.read_text(encoding="utf-8"))
    alinhamento = json.loads(arquivo_tempos.read_text(encoding="utf-8"))
    proporcao = dados.get("proporcao", "9:16")
    largura, altura = RESOLUCOES.get(proporcao, (1080, 1920))

    palavras = palavras_com_tempos(alinhamento)
    legendas = agrupar_legendas(palavras)

    cenas_ord = sorted(dados["cenas"], key=lambda c: c["inicio"])
    fim_audio = palavras[-1]["end"] if palavras else cenas_ord[-1]["fim"]
    # Os timestamps do ElevenLabs às vezes terminam um pouco ANTES do fim
    # real do mp3 — medimos o arquivo de verdade para nunca cortar a voz.
    dur_locucao = duracao_do_clipe(pasta / "locucao.mp3")
    total = max(cenas_ord[-1]["fim"], fim_audio, dur_locucao or 0)

    # Legenda nunca invade a vinheta: o último cartão morre com a locução.
    for legenda in legendas:
        legenda["end"] = min(legenda["end"], total)

    # Cenas contíguas: cada uma vai até o início da próxima (sem flashes de
    # fundo nas pausas). A última vai até o fim do áudio.
    cenas_out = []
    for i, cena in enumerate(cenas_ord):
        inicio = cena["inicio"]
        fim = cenas_ord[i + 1]["inicio"] if i + 1 < len(cenas_ord) else total
        imagem, clipe, dur = achar_midia(pasta / "cenas", cena["n"])
        if not imagem and not clipe:
            falha(f"Cena {cena['n']:02d} sem imagem nem clipe na pasta cenas/. "
                  "Rode o novo_video.py de novo para gerar as que faltam.")
        cenas_out.append({"from": round(inicio, 3), "to": round(fim, 3),
                          "image": imagem, "clip": clipe, "clipDuration": dur})

    musica = achar_musica(pasta) or trilha_padrao(pasta)
    outro = montar_outro(pasta, total + 0.3)
    # +1s de respiro no final: a trilha desce devagar depois da vinheta.
    fim = total + 0.3 + (outro["seconds"] if outro else 0) + 1.0

    props = {
        "width": largura,
        "height": altura,
        "fps": FPS,
        "durationInFrames": math.ceil(fim * FPS),
        "estilo": dados.get("estilo", "biblico"),
        "audio": "locucao.mp3",
        "music": musica,
        "musicVolume": VOLUME_MUSICA,
        "scenes": cenas_out,
        "captions": legendas,
        "outro": outro,
    }
    destino = pasta / "remotion-props.json"
    destino.write_text(json.dumps(props, ensure_ascii=False, indent=2),
                       encoding="utf-8")

    anim = sum(1 for c in cenas_out if c["clip"])
    txt_outro = (f" + vinheta de {outro['seconds']:.1f}s"
                 f"{' falada' if outro['audio'] else ' (texto)'}" if outro else "")
    print(f"remotion-props.json pronto: {len(cenas_out)} cenas "
          f"({anim} com clipe animado), {len(legendas)} cartões de legenda, "
          f"{total:.1f}s{txt_outro}"
          f"{f' + música ({musica})' if musica else ' — sem música na pasta'}.")


if __name__ == "__main__":
    main()

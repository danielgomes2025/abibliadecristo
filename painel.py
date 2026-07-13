#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
painel.py — o painel de controle do canal (mini-SaaS local, zero
dependências): abre no navegador e comanda toda a produção de vídeos.

  • Lista os 100 temas do TEMAS.md (feitos ✅ e pendentes)
  • Um clique cria o vídeo inteiro e mostra o LOG AO VIVO
  • Roteiro editável na tela (salvar → regravar só a locução)
  • Player da locução e do vídeo final
  • Grade das imagens com "refazer" por cena (sai uma versão nova)
  • Botão de montar o final.mp4 (Remotion)

Uso (no Terminal do Mac, na pasta do projeto, com as chaves no ~/.zshrc):
    python3 painel.py
    → abre http://localhost:8765 no navegador (abre sozinho no Mac)

Tudo roda NO SEU MAC: o painel só chama os mesmos scripts de sempre
(novo_video.py, montar_remotion.sh) e mostra o progresso.
"""

import json
import re
import shutil
import subprocess
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import novo_video as nv

AQUI = Path(__file__).resolve().parent
VIDEOS = AQUI / "videos"
PORTA = 8765

# ------------------------------------------------------------ trabalhos -----
# Uma fila com um trabalhador só: nunca roda duas gerações ao mesmo tempo
# (evita bagunçar arquivos e estourar limites das APIs).

TRAVA = threading.Lock()
FILA = []
TRABALHO = {"ativo": None, "log": [], "historico": [], "ultimo_ok": True}


def _rodar(job):
    # Passo encadeado (ex.: montar depois de criar) só roda se o anterior
    # deu certo — senão o erro real some no meio de erros em cascata.
    if job.get("so_se_ok") and not TRABALHO["ultimo_ok"]:
        TRABALHO["log"].append(f"⏭ pulado (o passo anterior falhou): {job['titulo']}")
        TRABALHO["historico"].insert(0, {"titulo": job["titulo"], "ok": False})
        return
    TRABALHO["ativo"] = job
    TRABALHO["log"] = [f"▶ {job['titulo']}"]
    try:
        proc = subprocess.Popen(
            job["cmd"], cwd=str(AQUI), stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, bufsize=1)
        for linha in proc.stdout:
            TRABALHO["log"].append(linha.rstrip())
            if len(TRABALHO["log"]) > 400:
                del TRABALHO["log"][1:100]
        proc.wait()
        ok = proc.returncode == 0
        TRABALHO["log"].append("✅ concluído" if ok else
                               f"❌ terminou com erro ({proc.returncode})")
    except Exception as e:               # noqa: BLE001 — mostra no painel
        TRABALHO["log"].append(f"❌ erro: {e}")
        ok = False
    TRABALHO["historico"].insert(0, {"titulo": job["titulo"], "ok": ok})
    del TRABALHO["historico"][8:]
    TRABALHO["ultimo_ok"] = ok
    TRABALHO["ativo"] = None


def _trabalhador():
    import time
    while True:
        job = None
        with TRAVA:
            if FILA and not TRABALHO["ativo"]:
                job = FILA.pop(0)
        if job:
            _rodar(job)
        else:
            time.sleep(0.4)


def agendar(titulo, cmd, so_se_ok=False):
    with TRAVA:
        FILA.append({"titulo": titulo, "cmd": cmd, "so_se_ok": so_se_ok})


# --------------------------------------------------------------- estado -----


def listar_temas():
    arquivo = AQUI / "TEMAS.md"
    temas = []
    if arquivo.exists():
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*\d+\.\s+(.+)", linha)
            if m:
                temas.append(m.group(1).strip())
    return temas


def pasta_do_tema(tema):
    alvo = "-" + nv.slug(tema)
    if VIDEOS.is_dir():
        for p in sorted(VIDEOS.iterdir(), reverse=True):
            if p.is_dir() and p.name.endswith(alvo):
                return p.name
    return None


def detalhes_video(nome):
    pasta = VIDEOS / nome
    if not pasta.is_dir():
        return None
    d = {"pasta": nome, "roteiro": None, "tema": None, "titulo": None,
         "locucao": (pasta / "locucao.mp3").exists(),
         "final": (pasta / "final.mp4").exists(),
         "cenas": [], "publicar": (pasta / "PUBLICAR.md").exists()}
    d["legenda"] = ""
    rj = pasta / "roteiro.json"
    if rj.exists():
        try:
            r = json.loads(rj.read_text(encoding="utf-8"))
            d["roteiro"] = r.get("locucao", "")
            d["tema"] = r.get("tema") or r.get("titulo") or nome[11:]
            d["titulo"] = r.get("titulo_youtube") or r.get("titulo") or ""
            # Legenda pronta para colar (ou para o agendador): título +
            # descrição + hashtags.
            tags = " ".join(r.get("hashtags", []))
            partes = [r.get("titulo_youtube") or r.get("titulo") or "",
                      r.get("descricao", ""), tags]
            d["legenda"] = "\n\n".join(p for p in partes if p).strip()
        except json.JSONDecodeError:
            pass
    cj = pasta / "cenas.json"
    esperadas = {}
    if cj.exists():
        try:
            dados = json.loads(cj.read_text(encoding="utf-8"))
            for c in dados.get("cenas", []):
                esperadas[c["n"]] = nv.nome_da_cena(c)
        except json.JSONDecodeError:
            pass
    for n, nome_cena in sorted(esperadas.items()):
        png = pasta / "cenas" / f"{nome_cena}.png"
        d["cenas"].append({"n": n, "nome": nome_cena, "existe": png.exists()})
    return d


def _progresso(log):
    """Lê o progresso da etapa atual a partir das últimas linhas do log:
    a montagem do Remotion imprime 'Rendered X/Y' e 'Encoded X/Y'; a
    geração de imagens imprime 'cena-NN... criada'. Devolve 0..100 e um
    rótulo, ou None quando não dá para medir."""
    for linha in reversed(log[-25:]):
        m = re.search(r"(Rendered|Encoded)\s+(\d+)/(\d+)", linha)
        if m:
            feito, total = int(m.group(2)), int(m.group(3))
            fase = "Renderizando" if m.group(1) == "Rendered" else "Finalizando"
            pct = int(feito * 100 / total) if total else 0
            return {"pct": pct, "rotulo": f"{fase} {feito}/{total}"}
    return None


def estado():
    temas = []
    for t in listar_temas():
        p = pasta_do_tema(t)
        temas.append({"tema": t, "pasta": p})
    return {"temas": temas,
            "trabalho": {"ativo": bool(TRABALHO["ativo"]),
                         "titulo": (TRABALHO["ativo"] or {}).get("titulo"),
                         "fila": [j["titulo"] for j in FILA],
                         "log": TRABALHO["log"][-120:],
                         "progresso": _progresso(TRABALHO["log"]),
                         "historico": TRABALHO["historico"]}}


# ----------------------------------------------------------------- ações ----


def acao(dados):
    tipo = dados.get("tipo")
    tema = (dados.get("tema") or "").strip()
    pasta = (dados.get("pasta") or "").strip()
    if pasta and ("/" in pasta or ".." in pasta):
        return {"erro": "pasta inválida"}
    py = sys.executable

    if tipo == "criar":
        agendar(f"Criar: {tema}", [py, "novo_video.py", tema])
        agendar(f"Montar: {tema}",
                ["bash", "montar_remotion.sh",
                 f"{nv.datetime.date.today().isoformat()}-{nv.slug(tema)}"],
                so_se_ok=True)
        return {"ok": True}

    if tipo == "montar" and pasta:
        agendar(f"Montar: {pasta}", ["bash", "montar_remotion.sh", pasta])
        return {"ok": True}

    if tipo == "abrir_trilhas":
        # Cria (se preciso) e abre no Finder a pasta onde você joga as
        # músicas de fundo. Cada vídeo escolhe uma sozinho.
        pasta_tr = AQUI / "assets" / "trilhas"
        pasta_tr.mkdir(parents=True, exist_ok=True)
        if sys.platform == "darwin":
            subprocess.run(["open", str(pasta_tr)], check=False)
        exts = {".mp3", ".m4a", ".wav", ".aac", ".ogg", ".flac"}
        n = sum(1 for f in pasta_tr.iterdir() if f.suffix.lower() in exts)
        return {"ok": True, "trilhas": n, "caminho": str(pasta_tr)}

    if tipo == "salvar_roteiro" and pasta:
        rj = VIDEOS / pasta / "roteiro.json"
        r = json.loads(rj.read_text(encoding="utf-8"))
        r["locucao"] = dados.get("locucao", r.get("locucao", ""))
        rj.write_text(json.dumps(r, ensure_ascii=False, indent=2),
                      encoding="utf-8")
        return {"ok": True}

    if tipo == "regravar_locucao" and pasta:
        base = VIDEOS / pasta
        for f in ["locucao.mp3", "locucao-timestamps.json", "cenas.json",
                  "legendas.srt"]:
            (base / f).unlink(missing_ok=True)
        shutil.rmtree(base / "cenas", ignore_errors=True)
        agendar(f"Regravar locução: {pasta}",
                [py, "novo_video.py", tema or pasta[11:], "--pasta", pasta])
        agendar(f"Montar: {pasta}", ["bash", "montar_remotion.sh", pasta],
                so_se_ok=True)
        return {"ok": True}

    if tipo == "refazer_cenas" and pasta:
        # Regenera as IDEIAS das cenas (cenas.json) com o diretor de arte
        # atual + todas as imagens. Mantém roteiro e locução.
        base = VIDEOS / pasta
        for f in ["cenas.json", "legendas.srt", "PUBLICAR.md"]:
            (base / f).unlink(missing_ok=True)
        shutil.rmtree(base / "cenas", ignore_errors=True)
        (base / "cenas").mkdir(exist_ok=True)
        agendar(f"Refazer cenas (ideias novas): {pasta}",
                [py, "novo_video.py", tema or pasta[11:], "--pasta", pasta])
        agendar(f"Montar: {pasta}", ["bash", "montar_remotion.sh", pasta],
                so_se_ok=True)
        return {"ok": True}

    if tipo == "refazer_imagem" and pasta:
        nome = dados.get("cena", "")
        if "/" in nome or ".." in nome:
            return {"erro": "cena inválida"}
        (VIDEOS / pasta / "cenas" / f"{nome}.png").unlink(missing_ok=True)
        agendar(f"Refazer imagem {nome}",
                [py, "novo_video.py", tema or pasta[11:], "--pasta", pasta,
                 "--refazer-imagens"])
        return {"ok": True}

    if tipo == "novo_roteiro" and pasta:
        base = VIDEOS / pasta
        for f in ["roteiro.json", "roteiro.md", "locucao.mp3",
                  "locucao-timestamps.json", "cenas.json", "legendas.srt",
                  "PUBLICAR.md"]:
            (base / f).unlink(missing_ok=True)
        shutil.rmtree(base / "cenas", ignore_errors=True)
        agendar(f"Novo roteiro: {pasta}",
                [py, "novo_video.py", tema or pasta[11:], "--pasta", pasta,
                 "--so-roteiro"])
        return {"ok": True}

    return {"erro": f"ação desconhecida: {tipo}"}


# ------------------------------------------------------------- servidor -----

HTML = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>A Bíblia de Cristo — Painel</title><style>
:root{--bg:#12160f;--pane:#1b2117;--pane2:#232b1e;--txt:#efe9da;--sub:#a9a493;
--gold:#e4b96c;--ok:#9dc384;--err:#d98f8f;--line:#333b2c}
*{box-sizing:border-box;margin:0}
body{background:var(--bg);color:var(--txt);font:15px/1.5 -apple-system,'Segoe UI',sans-serif;height:100vh;display:flex;flex-direction:column}
header{padding:14px 22px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:14px}
header h1{font-size:19px;color:var(--gold);font-weight:800}
header .st{color:var(--sub);font-size:13px}
main{flex:1;display:grid;grid-template-columns:320px 1fr 380px;gap:0;min-height:0}
section{overflow:auto;padding:16px;border-right:1px solid var(--line)}
h2{font-size:12px;letter-spacing:1.5px;text-transform:uppercase;color:var(--sub);margin:14px 0 8px}
h2:first-child{margin-top:0}
.tema{padding:8px 10px;border-radius:8px;cursor:pointer;display:flex;gap:8px;align-items:center;font-size:14px}
.tema:hover{background:var(--pane2)}
.tema.sel{background:var(--pane2);outline:1px solid var(--gold)}
.tema .b{width:8px;height:8px;border-radius:50%;background:#555;flex:none}
.tema.done .b{background:var(--ok)}
button{background:var(--gold);color:#211a0c;border:0;border-radius:8px;padding:9px 14px;font-weight:700;cursor:pointer;font-size:14px}
button.sec{background:var(--pane2);color:var(--txt);border:1px solid var(--line)}
button:disabled{opacity:.45;cursor:default}
textarea{width:100%;min-height:150px;background:var(--pane);color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:12px;font:15px/1.6 Georgia,serif;resize:vertical}
.card{background:var(--pane);border:1px solid var(--line);border-radius:12px;padding:14px;margin-bottom:14px}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.cenas{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.cena{position:relative;border-radius:10px;overflow:hidden;background:#000;aspect-ratio:9/16;cursor:zoom-in}
.cena img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .2s}
.cena:hover img{transform:scale(1.04)}
.cena .rf{position:absolute;inset:auto 6px 6px auto;background:rgba(0,0,0,.7);color:#fff;border:0;border-radius:6px;padding:4px 9px;font-size:13px;cursor:pointer}
.cena .n{position:absolute;inset:6px auto auto 6px;background:rgba(0,0,0,.55);color:#fff;border-radius:6px;padding:1px 7px;font-size:12px}
.cena .falta{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--sub);font-size:12px}
audio{width:100%;border-radius:10px;background:#000}
video{width:100%;border-radius:10px;background:#000}
#boxFinal video{max-width:230px}
/* lightbox — imagem grande ao clicar */
#lb{position:fixed;inset:0;background:rgba(0,0,0,.9);display:none;z-index:50;
  align-items:center;justify-content:center;flex-direction:column;gap:14px;padding:24px}
#lb.on{display:flex}
#lb img{max-height:80vh;max-width:92vw;border-radius:12px;box-shadow:0 20px 80px rgba(0,0,0,.7)}
#lb .barra{display:flex;gap:10px}
#lb .fechar{position:absolute;top:18px;right:24px;font-size:30px;color:#fff;cursor:pointer;background:none;border:0}
/* barra de progresso */
.bar{height:12px;border-radius:99px;background:var(--pane2);overflow:hidden;border:1px solid var(--line);margin:6px 0}
.bar > i{display:block;height:100%;background:linear-gradient(90deg,var(--gold),#f2d79a);width:0;transition:width .4s}
.barlbl{font-size:12px;color:var(--gold);margin-bottom:8px}
#log{background:#0c0f0a;border-radius:10px;padding:12px;font:12px/1.55 ui-monospace,Menlo,monospace;color:#b9c8a7;white-space:pre-wrap;min-height:180px;max-height:46vh;overflow:auto}
.pill{background:var(--pane2);border:1px solid var(--line);border-radius:99px;padding:3px 10px;font-size:12px;color:var(--sub)}
.pill.run{color:var(--gold);border-color:var(--gold)}
.hist{font-size:13px;color:var(--sub);margin-top:4px}
.hist .ok{color:var(--ok)}.hist .err{color:var(--err)}
input[type=search]{width:100%;background:var(--pane);border:1px solid var(--line);color:var(--txt);border-radius:8px;padding:8px 10px;margin-bottom:8px}
.mut{color:var(--sub);font-size:13px}
</style></head><body>
<header><h1>✝️ A Bíblia de Cristo</h1><span class="st" id="stTopo">carregando…</span></header>
<main>
<section id="colTemas">
  <h2>Temas (<span id="nFeitos">0</span> feitos / <span id="nTotal">0</span>)</h2>
  <input type="search" id="busca" placeholder="buscar tema…">
  <div id="listaTemas"></div>
</section>
<section id="colVideo">
  <div id="vazio" class="mut">← Escolha um tema. Se ainda não tem vídeo, o botão
  <b>Criar vídeo</b> faz tudo: roteiro → voz → imagens → montagem, com o log ao
  vivo na direita. Depois você revisa e ajusta por partes.</div>
  <div id="painelVideo" style="display:none">
    <div class="card"><div class="row" style="justify-content:space-between">
      <div><div class="mut" id="vPasta"></div><div style="font-size:18px;font-weight:800" id="vTitulo"></div></div>
      <div class="row">
        <button id="btCriar" onclick="criar()">▶ Criar vídeo</button>
        <button class="sec" onclick="acao({tipo:'novo_roteiro'})">🎲 Novo roteiro</button>
        <button class="sec" onclick="acao({tipo:'montar'})">🎬 Montar vídeo</button>
        <button class="sec" onclick="abrirTrilhas()" title="Abrir a pasta onde ficam as músicas de fundo">🎵 Trilhas</button>
      </div></div></div>
    <div class="card"><h2>Roteiro (locução) — edite à vontade</h2>
      <textarea id="txtRoteiro" placeholder="(sem roteiro ainda)"></textarea>
      <div class="row" style="margin-top:8px">
        <button class="sec" onclick="salvarRoteiro()">💾 Salvar texto</button>
        <button class="sec" onclick="regravar()">🎙️ Regravar locução com este texto</button>
      </div></div>
    <div class="card"><h2>Locução</h2><div id="boxAudio" class="mut">ainda não gerada</div></div>
    <div class="card"><div class="row" style="justify-content:space-between">
        <h2 style="margin:0">Imagens das cenas — clique p/ ampliar · 🔁 refaz só aquela</h2>
        <button class="sec" onclick="acao({tipo:'refazer_cenas'})">🎨 Refazer todas (ideias novas)</button>
      </div>
      <div id="boxCenas" class="mut" style="margin-top:10px">ainda não geradas</div></div>
    <div class="card"><h2>Vídeo pronto</h2><div id="boxFinal" class="mut">ainda não montado</div></div>
    <div class="card"><h2>📮 Publicar (TikTok + Facebook)</h2>
      <div id="boxPublicar" class="mut">monte o vídeo primeiro</div></div>
  </div>
</section>
<section id="colLog">
  <h2>Produção <span class="pill" id="pillJob">parado</span></h2>
  <div id="boxProg" style="display:none"><div class="barlbl" id="progLbl"></div>
    <div class="bar"><i id="progBar"></i></div></div>
  <div id="fila" class="mut"></div>
  <div id="log">…</div>
  <h2>Últimos trabalhos</h2><div id="hist" class="hist"></div>
</section>
</main>
<div id="lb" onclick="if(event.target.id==='lb')fecharLb()">
  <button class="fechar" onclick="fecharLb()">×</button>
  <img id="lbImg" src="">
  <div class="barra"><button class="sec" onclick="lbAnt()">← anterior</button>
    <button onclick="lbRefazer()">🔁 Refazer esta imagem</button>
    <button class="sec" onclick="lbProx()">próxima →</button></div>
</div>
<script>
let EST=null, SEL=null, DET=null, LBCENAS=[], LBI=0;
const $=id=>document.getElementById(id);
function abrirLb(i){if(!LBCENAS[i]||!LBCENAS[i].existe)return;LBI=i;$('lbImg').src=LBCENAS[i].url;$('lb').classList.add('on');}
function fecharLb(){$('lb').classList.remove('on');}
function lbAnt(){for(let k=LBI-1;k>=0;k--){if(LBCENAS[k].existe){abrirLb(k);return}}}
function lbProx(){for(let k=LBI+1;k<LBCENAS.length;k++){if(LBCENAS[k].existe){abrirLb(k);return}}}
function lbRefazer(){if(LBCENAS[LBI])refazer(LBCENAS[LBI].nome);}
document.addEventListener('keydown',e=>{if(!$('lb').classList.contains('on'))return;
  if(e.key==='Escape')fecharLb();if(e.key==='ArrowLeft')lbAnt();if(e.key==='ArrowRight')lbProx();});
async function atualizar(){
  try{EST=await (await fetch('/api/estado')).json();}catch(e){return}
  const feitos=EST.temas.filter(t=>t.pasta).length;
  $('nFeitos').textContent=feitos; $('nTotal').textContent=EST.temas.length;
  const q=($('busca').value||'').toLowerCase();
  $('listaTemas').innerHTML=EST.temas.filter(t=>t.tema.toLowerCase().includes(q))
    .map(t=>`<div class="tema ${t.pasta?'done':''} ${SEL===t.tema?'sel':''}"
      onclick="selecionar('${t.tema.replace(/'/g,"\\\\'")}')"><span class="b"></span><span>${t.tema}</span></div>`).join('');
  const j=EST.trabalho;
  $('pillJob').textContent=j.ativo?('rodando: '+j.titulo):'parado';
  $('pillJob').className='pill'+(j.ativo?' run':'');
  if(j.ativo&&j.progresso){$('boxProg').style.display='block';
    $('progBar').style.width=j.progresso.pct+'%';
    $('progLbl').textContent=j.progresso.rotulo+' — '+j.progresso.pct+'%';}
  else{$('boxProg').style.display='none';}
  $('fila').textContent=j.fila.length?('na fila: '+j.fila.join(' · ')):'';
  const lg=$('log'); const noFim=lg.scrollTop+lg.clientHeight>=lg.scrollHeight-30;
  lg.textContent=j.log.join('\\n')||'…'; if(noFim) lg.scrollTop=lg.scrollHeight;
  $('hist').innerHTML=j.historico.map(h=>`<div class="${h.ok?'ok':'err'}">${h.ok?'✅':'❌'} ${h.titulo}</div>`).join('');
  $('stTopo').textContent=j.ativo?'⚙️ produzindo…':(feitos+' vídeos no acervo');
  if(SEL) carregarDetalhes(false);
}
function pastaDoSel(){const t=EST&&EST.temas.find(x=>x.tema===SEL);return t&&t.pasta}
async function selecionar(t){SEL=t;$('vazio').style.display='none';$('painelVideo').style.display='block';await carregarDetalhes(true);atualizar();}
async function carregarDetalhes(forcar){
  const p=pastaDoSel();
  $('vTitulo').textContent=SEL; $('vPasta').textContent=p||'(ainda sem vídeo — clique em Criar vídeo)';
  $('btCriar').disabled=!!p;
  if(!p){DET=null;$('boxAudio').textContent='ainda não gerada';$('boxCenas').textContent='ainda não geradas';$('boxFinal').textContent='ainda não montado';if(forcar)$('txtRoteiro').value='';return}
  const d=await (await fetch('/api/video?pasta='+encodeURIComponent(p))).json();
  const mudou=!DET||JSON.stringify({a:d.cenas,b:d.locucao,c:d.final})!==JSON.stringify({a:DET.cenas,b:DET.locucao,c:DET.final});
  DET=d;
  if(forcar||document.activeElement!==$('txtRoteiro')) $('txtRoteiro').value=d.roteiro||'';
  if(mudou){
    const ts=Date.now();
    $('boxAudio').innerHTML=d.locucao?`<audio controls src="/files/${p}/locucao.mp3?${ts}"></audio>`:'ainda não gerada';
    LBCENAS=d.cenas.map(c=>({nome:c.nome,url:`/files/${p}/cenas/${c.nome}.png?${ts}`,existe:c.existe}));
    $('boxCenas').innerHTML=d.cenas.length?`<div class="cenas">`+d.cenas.map((c,i)=>`<div class="cena" onclick="abrirLb(${i})">${c.existe?`<img src="/files/${p}/cenas/${c.nome}.png?${ts}">`:`<div class="falta">gerando…</div>`}<span class="n">${c.n}</span><button class="rf" title="refazer esta imagem" onclick="event.stopPropagation();refazer('${c.nome}')">🔁</button></div>`).join('')+`</div>`:'ainda não geradas';
    if($('lb').classList.contains('on')&&LBCENAS[LBI]) $('lbImg').src=LBCENAS[LBI].url;
    $('boxFinal').innerHTML=d.final?`<video controls src="/files/${p}/final.mp4?${ts}"></video>`:'ainda não montado';
    if(d.final){
      $('boxPublicar').innerHTML=`<a class="dlbt" href="/files/${p}/final.mp4" download="${p}.mp4"><button>⬇️ Baixar vídeo</button></a>
        <div class="barlbl" style="margin:10px 0 4px">Legenda pronta (título + descrição + hashtags):</div>
        <textarea id="txtLegenda" style="min-height:120px">${(d.legenda||'').replace(/</g,'&lt;')}</textarea>
        <div class="row" style="margin-top:8px"><button class="sec" onclick="copiarLegenda()">📋 Copiar legenda</button></div>
        <div class="mut" style="margin-top:8px">Baixe o vídeo, copie a legenda e agende no Metricool (posta sozinho no TikTok e no Facebook). Passo a passo em <b>POSTAGEM.md</b>.</div>`;
    } else { $('boxPublicar').innerHTML='monte o vídeo primeiro'; }
  }
}
async function acao(x){x.tema=SEL;x.pasta=x.pasta||pastaDoSel();await fetch('/api/acao',{method:'POST',body:JSON.stringify(x)});atualizar();}
function criar(){acao({tipo:'criar',pasta:null})}
function salvarRoteiro(){acao({tipo:'salvar_roteiro',locucao:$('txtRoteiro').value})}
function regravar(){salvarRoteiro();setTimeout(()=>acao({tipo:'regravar_locucao'}),300)}
function refazer(nome){acao({tipo:'refazer_imagem',cena:nome})}
function copiarLegenda(){const t=$('txtLegenda');t.select();navigator.clipboard.writeText(t.value);const b=event.target;const o=b.textContent;b.textContent='✅ copiado!';setTimeout(()=>b.textContent=o,1500);}
async function abrirTrilhas(){const r=await (await fetch('/api/acao',{method:'POST',body:JSON.stringify({tipo:'abrir_trilhas'})})).json();alert('Abri a pasta de trilhas no Finder 🎵\\n\\nArraste suas músicas (mp3) para dentro dela. Cada vídeo escolhe uma sozinho.\\n\\nMúsicas agora: '+(r.trilhas||0));}
$('busca').oninput=()=>atualizar();
atualizar();setInterval(atualizar,2000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):            # silencia o log padrão no terminal
        pass

    def _json(self, dados, codigo=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        rota = urllib.parse.urlparse(self.path)
        if rota.path == "/":
            corpo = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
            return
        if rota.path == "/api/estado":
            return self._json(estado())
        if rota.path == "/api/video":
            q = urllib.parse.parse_qs(rota.query)
            nome = (q.get("pasta") or [""])[0]
            if "/" in nome or ".." in nome:
                return self._json({"erro": "pasta inválida"}, 400)
            d = detalhes_video(nome)
            return self._json(d or {"erro": "não achei"}, 200 if d else 404)
        if rota.path.startswith("/files/"):
            rel = urllib.parse.unquote(rota.path[len("/files/"):])
            alvo = (VIDEOS / rel).resolve()
            if not str(alvo).startswith(str(VIDEOS.resolve())) or not alvo.is_file():
                self.send_response(404); self.end_headers(); return
            tipos = {".png": "image/png", ".mp3": "audio/mpeg",
                     ".mp4": "video/mp4", ".srt": "text/plain"}
            corpo = alvo.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type",
                             tipos.get(alvo.suffix.lower(), "application/octet-stream"))
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
            return
        self.send_response(404); self.end_headers()

    def do_POST(self):
        if self.path != "/api/acao":
            self.send_response(404); self.end_headers(); return
        tamanho = int(self.headers.get("Content-Length") or 0)
        try:
            dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except json.JSONDecodeError:
            return self._json({"erro": "JSON inválido"}, 400)
        try:
            return self._json(acao(dados))
        except Exception as e:            # noqa: BLE001 — devolve pro painel
            return self._json({"erro": str(e)}, 500)


def main():
    url = f"http://localhost:{PORTA}"
    try:
        servidor = ThreadingHTTPServer(("127.0.0.1", PORTA), Handler)
    except OSError as e:
        if e.errno in (48, 98):          # Address already in use (Mac/Linux)
            print("\n" + "=" * 60)
            print(f"⚠️  Já existe um painel rodando na porta {PORTA}.")
            print("    Provavelmente é uma versão ANTIGA ainda aberta.")
            print("    Feche-a assim (cole no Terminal) e rode de novo:\n")
            print(f"        lsof -ti:{PORTA} | xargs kill")
            print(f"        python3 painel.py")
            print("=" * 60 + "\n")
        else:
            print(f"\n[ERRO] Não consegui abrir o painel: {e}")
        sys.exit(1)

    threading.Thread(target=_trabalhador, daemon=True).start()
    print("\n" + "=" * 60)
    print(f"✝️  PAINEL DO CANAL NO AR")
    print(f"    Abra no navegador:  {url}")
    print(f"    (deixe este Terminal aberto — Ctrl+C para parar)")
    print("=" * 60 + "\n")
    if sys.platform == "darwin":
        subprocess.run(["open", url], check=False)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nAté mais!")


if __name__ == "__main__":
    main()

# Postar 2 por dia no TikTok e no Facebook (automático)

O painel já te entrega, para cada vídeo pronto, o **vídeo (mp4)** e a
**legenda pronta** (título + descrição + hashtags). Falta só o "carteiro"
que posta sozinho nas redes no horário. O jeito mais simples e grátis:

## Metricool (recomendado — grátis, posta sozinho nas duas)

**Configurar uma vez:**
1. Crie a conta em https://metricool.com (plano grátis serve).
2. Em **Connect your brand / Conexões**, conecte:
   - **TikTok** (sua conta do canal)
   - **Facebook** → escolha a **Página** do canal (não o perfil).
3. Pronto — a conexão fica salva.

**Todo dia (leva 2 min para os 2 vídeos):**
1. No painel (`python3 painel.py`), abra cada vídeo pronto e clique em
   **⬇️ Baixar vídeo** e **📋 Copiar legenda**.
2. No Metricool → **Planning / Calendário** → **+ criar post**:
   - suba o mp4, cole a legenda, marque **TikTok + Facebook**;
   - escolha o horário (ex.: um às 12h, outro às 19h);
   - **Agendar**. O Metricool posta sozinho na hora.
3. Repita para o segundo vídeo.

> Dica de horários que funcionam no nicho: **12h** e **19h–21h**.
> Agende a semana toda de uma vez no domingo se quiser (14 posts) e
> esqueça — ele publica sozinho.

**Alternativas ao Metricool** (mesma ideia): Publer, Buffer, Later.
Todos têm plano grátis e conectam TikTok + Página do Facebook.

## E a API oficial? (por que não 100% automático ainda)

- **Facebook**: dá para postar **direto pela API** (Graph API) na sua
  Página, sem agendador. Exige criar um "app" no Meta, gerar um token da
  Página e ligar isso no painel. É um passo a mais de configuração —
  quando quiser, a gente liga isso (o poster do Facebook já é viável).
- **TikTok**: a API de postagem só publica direto no público depois que
  o app passa por uma **auditoria da TikTok** (demora e pode ser
  recusada). Sem auditoria, ela só manda o vídeo pros seus **rascunhos**
  — você ainda abre o app e toca "publicar". Por isso o agendador
  (Metricool) é hoje o caminho mais confiável para o TikTok automático.

Resumo: **Metricool agora** = 2/dia nas duas redes, sem programar nada.
Quando quiser tirar o Facebook do agendador e postar direto pelo painel,
me avisa que eu construo o poster da Página via API.

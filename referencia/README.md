# Pasta de referência

Coloque aqui vídeos/imagens de referência REAL do estilo que o canal
persegue (ex.: um vídeo de um canal de reflexão bíblica que você admira,
ou um final.mp4 seu que ficou bom) e suba para o GitHub:

```bash
git add referencia/
git commit -m "Adiciona vídeo de referência"
git push origin main
```

Na sessão seguinte, o assistente extrai os frames, compara com o que o
kit está gerando e calibra o traço (prompts de imagem) e a animação
(prompts de movimento + Remotion) para chegar fiel à referência.

Dica: arquivos até ~25 MB sobem tranquilo. Se o vídeo for maior,
recomprima antes:  ffmpeg -i original.mp4 -vf scale=720:-2 -crf 28 referencia.mp4

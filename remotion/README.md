# Montagem final com Remotion

Este é o motor que transforma os arquivos gerados pelo `novo_video.py`
(imagens, locução, timestamps) no **vídeo final pronto para postar**, com
legendas animadas palavra a palavra, música de fundo e cenas cortadas no
tempo exato da voz.

## Você não precisa mexer aqui

No dia a dia, basta rodar, na pasta do projeto:

```bash
./montar_remotion.sh 2026-07-09-nome-da-pasta-do-video
```

Isso prepara os dados, instala o Remotion na primeira vez e renderiza o
`final.mp4` dentro da pasta do vídeo. Precisa do Node (`brew install node`).

## Música de fundo

Se existir um arquivo **`musica.mp3`** dentro da pasta do vídeo, ele entra
como trilha de fundo em volume baixo. Sem ele, o vídeo sai só com a
locução (você pode adicionar música depois no CapCut). Pegue trilhas
livres na Biblioteca de Áudio do YouTube ou no Pixabay Music (categoria
"Meditation").

## Personalizar o visual do canal

- **Cores e fonte das legendas:** `src/theme.ts`. Cada estilo (`doodle` e
  `mistico`) tem cor de destaque (palavra falada agora), cor das palavras
  já ditas e das que ainda vêm, além da fonte.
- **Posição/tamanho das legendas e "pop" das palavras:** `src/Captions.tsx`.
- **Zoom das imagens e uso dos clipes animados:** `src/SceneLayer.tsx`.

Para ver mudanças ao vivo enquanto ajusta, abra o estúdio do Remotion:

```bash
cd remotion
npm run studio
```

Carregue um `remotion-props.json` de um vídeo já preparado (menu de props
do Studio) para pré-visualizar com conteúdo real.

## Como os dados chegam aqui

O `preparar_props.py` (na pasta do projeto) lê `cenas.json` e
`locucao-timestamps.json`, procura imagens e clipes em `cenas/`, e escreve
um `remotion-props.json` com: dimensões, duração, lista de cenas (imagem ou
clipe + tempos) e as legendas em cartões de até 4 palavras sincronizados
com a voz. O Remotion lê esse arquivo e renderiza.

## Licença

Remotion é gratuito para uso comercial de indivíduos e empresas de até 3
pessoas — inclui este caso. Empresas maiores precisam de licença paga
(veja remotion.dev/docs/license).

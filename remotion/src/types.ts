// Tipos que espelham o remotion-props.json escrito pelo preparar_props.py.

export type Word = {
  text: string;
  start: number; // segundos
  end: number;
};

export type Caption = {
  start: number; // quando a legenda entra na tela (segundos)
  end: number; // quando sai
  words: Word[];
};

export type Scene = {
  from: number; // segundos
  to: number;
  image: string | null; // caminho relativo à pasta do vídeo (public-dir)
  clip: string | null; // clipe .mp4 animado no Flow, se existir
  clipDuration: number | null; // duração do clipe em segundos (ffprobe)
};

export type Outro = {
  from: number; // segundos — começa quando a locução termina
  seconds: number;
  nome: string; // nome do canal (canal.json)
  arroba: string;
  frase: string; // "curta e siga…"
  audio: string | null; // _vinheta.mp3 copiado dos assets, se existir
  avatar: string | null; // _avatar.png copiado dos assets, se existir
};

export type VideoProps = {
  width: number;
  height: number;
  fps: number;
  durationInFrames: number;
  estilo: string;
  audio: string; // locução, relativo à pasta do vídeo
  music: string | null;
  musicVolume: number;
  scenes: Scene[];
  captions: Caption[];
  outro?: Outro | null;
};

// Vinheta pré-renderizada (assets/vinheta.mp4): um clipe curto e
// autossuficiente com avatar + nome + botão Seguir + a voz "curta e
// siga…" embutida. É colada no fim de cada vídeo pelo montar_remotion.sh
// — assim o tempo dela nunca depende do cálculo do vídeo principal.
export type VinhetaProps = {
  width: number;
  height: number;
  fps: number;
  durationInFrames: number;
  estilo: string;
  seconds: number;
  nome: string;
  arroba: string;
  frase: string;
  avatar: string | null; // relativo ao public-dir (assets/)
  audio: string | null; // voz da vinheta (assets/vinheta.mp3)
  music: string | null; // trilha opcional (assets/musica.*)
  musicVolume: number;
};

export const defaultVinhetaProps: VinhetaProps = {
  width: 1080,
  height: 1920,
  fps: 30,
  durationInFrames: 180,
  estilo: 'biblico',
  seconds: 6,
  nome: 'A Bíblia de Cristo',
  arroba: '@abibliadecristo',
  frase: '',
  avatar: null,
  audio: null,
  music: null,
  musicVolume: 0.19,
};

// Valores de fallback para o Remotion Studio abrir sem um vídeo carregado.
export const defaultProps: VideoProps = {
  width: 1080,
  height: 1920,
  fps: 30,
  durationInFrames: 150,
  estilo: 'biblico',
  audio: '',
  music: null,
  musicVolume: 0.15,
  scenes: [],
  captions: [],
  outro: null,
};
